"""Public CLI and JSON-RPC regression checks. Usage: python3 scripts/verify.py out/bloodtable."""

import csv
import json
import os
import select
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

BIN = Path(sys.argv[1]).resolve()


def run(*args, status=0):
    p = subprocess.run([BIN, *args], capture_output=True, text=True, timeout=10)
    assert p.returncode == status, (args, p.returncode, p.stderr, p.stdout[:120])
    if status:
        assert not p.stdout and "error [" in p.stderr, (args, p)
        return p.stderr
    return json.loads(p.stdout) if args[-1] == "json" else p.stdout


def pages(root):
    for delimiter, ext in [(",", "csv"), ("\t", "tsv")]:
        file = root / f"pages.{ext}"
        data = [[str(i), f'cell"{i}{delimiter}\nline', f"{i:04}", str(i + 5)] for i in range(2051)]
        with file.open("w", newline="") as stream:
            writer = csv.writer(stream, delimiter=delimiter)
            writer.writerow(["id", "name", "code", "id"])
            writer.writerows(data)
        for start in (0, 1023, 1024, 1025, 2047, 2051, 2052):
            args = ["--offset", str(start), "--limit", "5", "--format", "json"]
            page = run("head", file, *args)
            assert page["rows"] == data[start:start + 5]
            assert page["truncated"] == (start + 5 < len(data))
            assert page == run("query", file, *args)["slice"]
        stats = run("stats", file, "--format", "json")["stats"]
        for i in (0, 2, 3):
            assert stats[i]["sum"] == str(sum(int(row[i]) for row in data))
        assert stats[:1] == run("stats", file, "--column", "id", "--format", "json")["stats"]
        args = ["query", file, "--where", "code == '0007'", "--sum", "id", "--columns", "name"]
        q = run(*args, "--format", "json")
        assert q["slice"]["rows"] == [[data[7][1]]] and q["sum_value"] == "7"
        assert "meta\tsum(id)\t7" in run(*args, "--format", "tsv")
    for lines in (["1.5", "9223372036854775808"], ["4", "NaN"], ["1", "oops"]):
        for values in (lines, lines[::-1]):
            file.write_text("v\tw\n" + "\n".join(values) + "\n")
            v, w = run("stats", file, "--format", "json")["stats"]
            assert (v["type"], v["sum"], w["nulls"]) == ("text", None, 2)
    large = root / "large.csv"
    large.write_text("a,b\n" + ("a" * 4096 + "," + "b" * 4096 + "\n") * 550)
    assert "[budget]" in run("info", large, "--max-file-mb", "1", status=1)
    for command in ("head", "query"):
        assert "[budget]" in run(command, large, "--limit", "550", status=1)
    file.write_text('v\n1\n"unfinished')
    run("head", file, "--limit", "1", status=1)


def session(root, modern):
    file = root / "two.csv"
    file.write_text("id\n1\n")
    db = root / "two.db"
    with subprocess.Popen([BIN, "mcp", "--root", root], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, text=True) as p:
        index = 0

        def rpc(method, **params):
            nonlocal index
            index += 1
            request = dict(jsonrpc="2.0", method=method, params=params)
            notify = method.startswith("notifications/")
            if not notify:
                request["id"] = index
            if modern:
                params["_meta"] = {"io.modelcontextprotocol/protocolVersion": "2026-07-28",
                                   "io.modelcontextprotocol/clientCapabilities": {}}
            print(json.dumps(request), file=p.stdin, flush=True)
            if not notify:
                if not select.select([p.stdout], [], [], 10)[0]:
                    p.kill()
                    raise TimeoutError(method)
                reply = json.loads(p.stdout.readline())
                assert reply["id"] == index, reply
                return reply["result"]

        def call(name, path, error=False, **args):
            result = rpc("tools/call", name=name, arguments=dict(path=str(path), **args))
            assert bool(result.get("isError")) == error, result
            text = result["content"][0]["text"]
            return text if error else json.loads(text)

        if not modern:
            init = rpc("initialize", protocolVersion="2025-11-25", capabilities={},
                       clientInfo=dict(name="verify", version="1"))
            assert init["protocolVersion"] == "2025-11-25"
            rpc("notifications/initialized")
        assert len(rpc("tools/list")["tools"]) == 4
        assert call("inspect_dataset", file)["format"] == "csv"
        call("sample_rows", file, True, limit=201)
        call("sample_rows", file, True, unknown=1)
        call("sample_rows", root / "large.csv", True, limit=100)
        stamp = file.stat()
        for value in (1, 1, 2, 3):
            if value > 1:
                source = root / "replacement" if value == 3 else file
                source.write_text(f"id\n{value}\n")
                os.utime(source, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
                if source != file:
                    os.replace(source, file)
            assert call("sample_rows", file)["rows"] == [[str(value)]]
        assert call("column_stats", file)["stats"][0]["sum"] == "3"
        file.write_text('id\n"invalid')
        call("sample_rows", file, True)
        outside = root.parent / "other.csv"
        outside.write_text("id\n9\n")
        link = root / f"link-{modern}.csv"
        link.symlink_to(outside)
        denied = [call("sample_rows", f, True) for f in (outside, link, outside.with_suffix(".x"))]
        assert len(set(denied)) == 1 and "[security]" in denied[0]
        sql = "select id from data order by id"
        for option in [dict(where_expr="id=2"), dict(table="data"), dict(columns=["id"]),
                       dict(sum_column="id"), dict(columns=[])]:
            call("query_dataset", db, True, sql=sql, **option)
        assert call("query_dataset", db, sql=sql, offset=1)["slice"]["rows"] == [["2"]]
        assert call("query_dataset", db, where_expr="id=2")["slice"]["rows"] == [["2"]]
        p.stdin.close()
        assert p.wait(timeout=5) == 0


if __name__ == "__main__":
    scratch = Path(__file__).resolve().parents[1] / ".scratch"
    scratch.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=scratch) as d:
        root = Path(d) / "scope"
        root.mkdir()
        db = root / "two.db"
        with closing(sqlite3.connect(db)) as conn:
            conn.executescript("CREATE TABLE data(id INT); INSERT INTO data VALUES (1), (2);")
        for flag, value in [("--where", "id=2"), ("--sum", "id"), ("--columns", "id"), ("--table", "data")]:
            run("query", db, "--sql", "SELECT id FROM data", flag, value, status=2)
        for command, flag, value in [("head", "--where", "id=2"), ("stats", "--offset", "0"),
                                     ("info", "--limit", "50"), ("head", "--frames", "180"),
                                     ("query", "--column", "id"), ("head", "--columns", "id,")]:
            run(command, db, flag, value, status=2)
        run("mcp", "--root", root, "--allow-any-path", status=2)
        controls = root / "controls.csv"
        controls.write_bytes(b"name\nA\x1bB\x7fC\xc2\x9bD\n")
        for fmt in ("table", "tsv"):
            out = run("head", controls, "--format", fmt)
            assert "\x1b" not in out and "\x7f" not in out and "\x9b" not in out
        raw_json = subprocess.run([BIN, "head", controls, "--format", "json"], capture_output=True, text=True, timeout=10, check=True).stdout
        assert "\x1b" not in raw_json and "\x7f" not in raw_json and "\x9b" not in raw_json
        assert json.loads(raw_json)["rows"] == [["A\x1bB\x7fC\x9bD"]]
        # F-02: SQLite table name with newline/tab must not forge TSV lines
        f02_db = root / "f02.sqlite"
        with closing(sqlite3.connect(f02_db)) as conn:
            conn.execute('CREATE TABLE "bad\nline\ttab" (x TEXT)')
            conn.execute('INSERT INTO "bad\nline\ttab" VALUES ("ok")')
            conn.commit()
        tsv_info = run("info", f02_db, "--format", "tsv")
        assert "\ntable\tbad line tab\n" in tsv_info
        tbl_info = run("info", f02_db, "--format", "table")
        assert "table:      bad\\nline\ttab\n" in tbl_info
        # F-01: bench-ui stderr must escape ESC from path names
        esc_err = subprocess.run([BIN, "bench-ui", root / "missing\x1bname.csv"], capture_output=True, text=True, timeout=10)
        assert esc_err.returncode != 0 and "\x1b" not in esc_err.stderr
        pages(root)
        print("CLI options, CSV and TSV passed")
        for modern in (False, True):
            session(root, modern)
            print("MCP passed", "2026-07-28" if modern else "2025-11-25")
