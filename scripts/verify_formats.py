"""Run with python3 scripts/verify_formats.py <executable> and PyArrow installed."""

import json
import sqlite3
import subprocess
import sys
from contextlib import closing
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

import pyarrow as pa
import pyarrow.parquet as pq


def cli(cmd, file, *args, reject=None, timeout=15):
    result = subprocess.run([sys.argv[1], cmd, file, *args, "--format", "json"],
                            capture_output=True, text=True, timeout=timeout)
    if reject:
        if result.returncode <= 0 or result.stdout or f"[{reject}]" not in result.stderr:
            raise AssertionError((result.args, result.returncode, result.stderr, result.stdout[:200]))
        return
    result.check_returncode()
    return json.loads(result.stdout)


def check(label, actual, expected):
    if actual != expected:
        raise AssertionError(f"{label}: got {actual!r}, expected {expected!r}")


def sqlite_cases(root):
    path = root / "table.db"
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("CREATE TABLE data (id INTEGER PRIMARY KEY, amount INTEGER)")
        db.executemany("INSERT INTO data VALUES (?, ?)",
                       ((i, None if i % 7 == 0 else i - 512) for i in range(1, 1028)))
        sql = "SELECT id FROM data WHERE id > 1024 ORDER BY id"
        expected = [[str(x)] for x, in db.execute(sql)]
        aggregates = db.execute("SELECT count(*),count(*)-count(amount),min(amount),"
                                "max(amount),sum(amount) FROM data").fetchone()
    original = path.read_bytes()
    stats = cli("stats", path)["stats"]
    check("SQLite ordinal", [s["column"] for s in stats], ["id", "amount"])
    check("SQLite single", cli("stats", path, "--column", "amount")["stats"], stats[1:])
    count, nulls, low, high, total = aggregates
    check("SQLite stats", [stats[1][k] for k in ("count", "nulls", "min", "max", "sum")],
          [count, nulls, str(low), str(high), str(total)])
    query = cli("query", path, "--sql", sql, "--offset", "1", "--limit", "1")
    check("SQLite page", query["slice"]["rows"], expected[1:2])
    check("SQLite more rows", query["slice"]["truncated"], True)
    filtered = cli("query", path, "--where", "id > 1024", "--columns", "id", "--sum", "id")
    check("SQLite rows", filtered["slice"]["rows"], expected)
    check("SQLite sum", filtered["sum_value"], str(sum(int(x) for x, in expected)))
    cli("query", path, "--sql", "DELETE FROM data", reject="invalid_query")
    cli("query", path, "--sql", sql + "; SELECT 1", reject="invalid_query")
    cli("query", path, "--sql", "SELECT " + ",".join(["1"] * 257), reject="budget")
    check("SQLite unchanged", path.read_bytes() == original, True)
    view = root / "view.db"
    with closing(sqlite3.connect(view)) as db, db:
        db.execute("CREATE VIEW explicit_view AS SELECT 42 AS answer")
    cli("head", view, reject="invalid_query")
    page = cli("head", view, "--table", "explicit_view")
    check("explicit view", (page["rows"], page["total_rows"]), ([["42"]], None))


def wal_case(root):
    path = root / "live.db"
    with closing(sqlite3.connect(path)) as db:
        check("journal mode", db.execute("PRAGMA journal_mode=WAL").fetchone()[0], "wal")
        db.executescript("CREATE TABLE data (n INTEGER); INSERT INTO data VALUES (5), (7);")
        files = path, Path(str(path) + "-wal")
        before = [f.read_bytes() for f in files]
        check("committed WAL data", cli("stats", path)["stats"][0]["sum"], "12")
        check("database and WAL unchanged", [f.read_bytes() for f in files] == before, True)


def large_aggregate(root):
    # A generated aggregate can spend longer than the step budget producing its only row.
    path = root / "large.db"
    n, width = 700_000, 60
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("CREATE TABLE data (" + ",".join(f"c{i} INTEGER" for i in range(width)) + ")")
        db.execute("WITH RECURSIVE r(i) AS (VALUES (1) UNION ALL SELECT i+1 FROM r WHERE i<?) "
                   "INSERT INTO data SELECT " + ",".join(f"i+{i}" for i in range(width)) + " FROM r", (n,))
    check("large SQLite totals", [c["sum"] for c in cli("stats", path, timeout=90)["stats"]],
          [str(n * (n + 1) // 2 + i * n) for i in range(width)])


def group_cases(root):
    for width in (63, 64, 127):
        file = root / f"groups-{width}.db"
        with closing(sqlite3.connect(file)) as db, db:
            db.execute("CREATE TABLE data (" + ",".join(f'"col {i}"' for i in range(width)) + ")")
            db.executemany("INSERT INTO data VALUES (" + ",".join("?" * width) + ")",
                           ([i + n if n % 3 else None for i in range(width)] for n in range(9)))
        stats = cli("stats", file)["stats"]
        check("SQLite group boundaries", [(s["nulls"], s["sum"]) for s in stats],
              [(3, str(6 * i + 27)) for i in range(width)])


def parquet_cases(root):
    flat, nested = root / "flat.parquet", root / "nested.parquet"
    numbers = list(range(10000))
    pq.write_table(pa.table({"id": numbers}), flat, compression="zstd", row_group_size=2500)
    q = cli("query", flat, "--where", "id >= 9876", "--sum", "id")
    check("Parquet filtered sum", (q["matched_count"], q["sum_value"]),
          (124, str(sum(numbers[9876:]))))
    cli("head", flat, reject="unsupported")
    wide = root / "text.parquet"
    pq.write_table(pa.table({"label": ["é" * 3000]}), wide, compression=None, use_dictionary=False)
    text = cli("stats", wide)["stats"][0]
    check("bounded UTF-8 extrema", [text["min"], text["max"]], ["é" * 2048] * 2)
    pq.write_table(pa.table({"id": [[i] for i in numbers]}), nested, compression="zstd")
    cli("info", nested, reject="unsupported")


def arrow_cases(root, writer, reverse):
    file = root / f"{writer.__name__}-{reverse}.arrow"
    values = [2, 2**63, None, 0, 2**63 - 1, 2**64 - 1, 2**64 - 1]
    if reverse:
        values.reverse()
    signed = [0, -2**63, -3, 2**63 - 1, None, -12, 7]
    text = ["02", "2", None, "x", "", "02", "3"]
    decimal = [Decimal(x) for x in ("0.00", "-0.01", "0.01", "42.00", "-1.10", "2.34", "8.76")]
    hundreds = [Decimal(i * 100) for i in range(-3, 4)]
    table = pa.table({"id": pa.array(values, pa.uint64()), "s": signed, "t": text,
                      "d": pa.array(decimal, pa.decimal128(12, 2)),
                      "h": pa.array(hundreds, pa.decimal128(12, -2))})
    with writer(str(file), table.schema, options=pa.ipc.IpcWriteOptions(compression="zstd")) as out:
        out.write_table(table, max_chunksize=3)
    rows = [["" if x is None else str(x) for x in row]
            for row in zip(values, signed, text, decimal, hundreds)]
    check("IPC rendering", cli("head", file)["rows"], rows)
    quoted = cli("query", file, "--where", "t == '02'")
    check("quoted text", quoted["slice"]["rows"], [row for row in rows if row[2] == "02"])
    stats = cli("stats", file)["stats"]
    check("IPC empty string differs from null", stats[2]["nulls"], 1)
    for index, data in ((1, signed), (0, values)):
        numbers = [n for n in data if n is not None]
        check("IPC stats", [stats[index][k] for k in ("count", "nulls", "min", "max", "sum")],
              [len(data), data.count(None), str(min(numbers)), str(max(numbers)), str(sum(numbers))])
    blanks = root / "numeric-text.arrow"
    data = pa.table({"text": ["1", "", None, "2"], "empty": ["", "", "", None]})
    with writer(str(blanks), data.schema) as out:
        out.write_table(data)
    for name, expected in (("text", "3"), ("empty", None)):
        check("IPC empty text in numeric sum", cli("query", blanks, "--sum", name)["sum_value"], expected)
    for op, threshold in ((">", 2), (">", 2**63 - 1), ("==", 2**64 - 1)):
        matches = [n for n in values if n is not None and (n > threshold if op == ">" else n == threshold)]
        query = cli("query", file, "--where", f"id {op} {threshold}", "--sum", "id",
                    "--columns", "id", "--limit", "1")
        check("IPC matched", query["matched_count"], len(matches))
        check("IPC sum", query["sum_value"], str(sum(matches)))
        check("IPC projection", query["slice"]["rows"], [[str(matches[0])]])


if __name__ == "__main__":
    scratch = Path(__file__).resolve().parents[1] / ".scratch/run/format-check"
    scratch.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=scratch) as directory:
        root = Path(directory)
        sqlite_cases(root)
        wal_case(root)
        group_cases(root)
        if "--large" in sys.argv[2:]:
            large_aggregate(root)
            print("SQLite large aggregate passed")
        print("SQLite passed")
        parquet_cases(root)
        print("Parquet passed")
        for writer in (pa.ipc.new_file, pa.ipc.new_stream):
            for reverse in (False, True):
                arrow_cases(root, writer, reverse)
            print(f"{writer.__name__} passed in both orders")
        # N-02: tiny Arrow IPC file with huge Null-column length must finish quickly in O(1)
        import struct
        null_base = root / "null_5.arrow"
        tbl = pa.table({"n": pa.nulls(5)})
        with pa.ipc.new_file(str(null_base), tbl.schema) as out:
            out.write_table(tbl)
        raw = bytearray(null_base.read_bytes())
        pat = struct.pack("<q", 5)
        for i in range(100, len(raw) - 8):
            if raw[i:i + 8] == pat:
                raw[i:i + 8] = struct.pack("<q", 1_000_000_000)
        null_huge = root / "null_1e9.arrow"
        null_huge.write_bytes(raw)
        ns = cli("stats", null_huge)["stats"][0]
        check("N-02 null stats count", ns["count"], 1_000_000_000)
        check("N-02 null stats nulls", ns["nulls"], 1_000_000_000)
        nq = cli("query", null_huge, "--where", "n == 1", "--sum", "n")
        check("N-02 null query matched", nq["matched_count"], 0)
        nsum = cli("query", null_huge, "--sum", "n", "--limit", "1")
        check("N-02 null sum matched", nsum["matched_count"], 1_000_000_000)
        check("N-02 null sum value", nsum["sum_value"], None)
        print("Arrow N-02 Null column O(1) passed")
