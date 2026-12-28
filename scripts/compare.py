"""Compare two local release binaries. Requires PyArrow. Writes measurements to stdout."""

import hashlib
import json
import os
from pathlib import Path
import sqlite3
import statistics
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

import pyarrow as pa


def workloads(root):
    for rows, width in [(30000, 8), (30000, 64), (30000, 128), (1000, 2048),
                        (500000, 8), (2000000, 8)]:
        file = root / f"n{rows}w{width}.csv"
        period = min(rows, 10000)
        block = "".join(",".join(str((r + c) % 10000) for c in range(width)) + "\n"
                        for r in range(period))
        with file.open("w") as f:
            f.write(",".join(f"c{i}" for i in range(width)) + "\n")
            for _ in range(rows // period):
                f.write(block)
        if rows <= 30000:
            yield f"csv{width}", ["stats", file]
        elif rows == 500000:
            yield "query", ["query", file, "--where", "c0 > 1200", "--sum", "c3", "--limit", "1"]
        else:
            for command in ("head", "query"):
                yield command + "Page", [command, file, "--offset", "1865432", "--limit", "10"]

    file = root / "wide.db"
    db = sqlite3.connect(file)
    db.execute("CREATE TABLE data (" + ",".join(f"c{i} integer" for i in range(24)) + ")")
    db.executemany("INSERT INTO data VALUES (" + ",".join("?" * 24) + ")",
                   (tuple((r + c) % 10000 if r % 17 else None for c in range(24)) for r in range(10000)))
    db.commit()
    db.close()
    yield "sqlite", ["stats", file]

    file = root / "b100.arrow"
    batch = pa.record_batch([pa.array(range(10000)) for _ in range(8)], names=[f"c{i}" for i in range(8)])
    opts = pa.ipc.IpcWriteOptions(compression="zstd")
    with pa.ipc.new_file(file, batch.schema, options=opts) as writer:
        for _ in range(100):
            writer.write_batch(batch)
    yield "arrow", ["info", file]
    yield "arrowPage", ["head", file, "--offset", "999980", "--limit", "18"]
    yield "arrowStats", ["stats", file]


def measure(binary, args, errors):
    start = perf_counter_ns()
    with subprocess.Popen([binary, *args, "--format", "json"], stdout=subprocess.PIPE, stderr=errors) as p:
        raw = p.stdout.read()
        _, status, usage = os.wait4(p.pid, 0)
        p.returncode = os.waitstatus_to_exitcode(status)
        elapsed = (perf_counter_ns() - start) / 1e6
    if status:
        errors.seek(0)
        raise RuntimeError((args, p.returncode, errors.read(512)))
    rss = usage.ru_maxrss * (1 if sys.platform == "darwin" else 1024)
    return raw, round(elapsed, 3), rss


def compare(pair, args, errors):
    samples = {label: {"ms": [], "rss_bytes": []} for label, _ in pair}
    expected = None
    for i in range(-1, 7):
        for label, binary in (pair if i % 2 == 0 else reversed(pair)):
            raw, elapsed, peak = measure(binary, args, errors)
            if expected is None:
                expected = raw
            if raw != expected:
                raise AssertionError(f"Output changed for {args}")
            if i >= 0:
                samples[label]["ms"].append(elapsed)
                samples[label]["rss_bytes"].append(peak)
    for run in samples.values():
        run["median_ms"] = statistics.median(run["ms"])
        run["median_rss_bytes"] = statistics.median(run["rss_bytes"])
    return dict(samples=samples, stdout_bytes=len(expected), sha256=hashlib.sha256(expected).hexdigest())


if __name__ == "__main__":
    old, new = map(Path, sys.argv[1:])
    pair = [("baseline", old.resolve()), ("candidate", new.resolve())]
    scratch = Path(__file__).resolve().parents[1] / ".scratch"
    scratch.mkdir(exist_ok=True)
    report = {}
    with TemporaryDirectory(dir=scratch) as directory:
        root = Path(directory)
        with (root / "errors").open("w+b") as errors:
            for name, args in workloads(root):
                report[name] = compare(pair, args, errors)
                print(name, [v["median_ms"] for v in report[name]["samples"].values()], file=sys.stderr)
    print(json.dumps(report, indent=2))
