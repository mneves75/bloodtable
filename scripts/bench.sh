#!/bin/sh
set -eu

export PATH="$HOME/.blood/bin:$HOME/.local/bin:$HOME/bin:$PATH"
FIX_DIR="${1:-.scratch/bench}"
BIN="${2:-out/bloodtable}"

mkdir -p "$FIX_DIR"
if [ ! -x "$BIN" ]; then
  blood build --frozen --release bloodtable.main -o "$BIN"
  codesign --force --options runtime --sign - "$BIN"
fi

echo "Generating synthetic fixtures in $FIX_DIR (bounded <= 100 MB)..."
UV_CACHE_DIR="$FIX_DIR/uv-cache" uv run --with pyarrow==27.0.0 python3 - "$FIX_DIR" <<'PY'
import csv, os, sqlite3, sys
import pyarrow as pa
import pyarrow.feather as feather
import pyarrow.parquet as pq

out = sys.argv[1]
cats = ["alpha", "beta", "gamma", "delta", "epsilon", "zeta"]

# Parquet 1M rows (4 row groups x 250k) - Snappy & ZSTD
schema_flat = pa.schema([
    ("id", pa.int64()), ("region", pa.int32()), ("price", pa.float64()),
    ("category", pa.string()), ("note", pa.string()),
])
for codec, name in [("snappy", "bench_flat_snappy.parquet"), ("zstd", "bench_flat_zstd.parquet")]:
    with pq.ParquetWriter(os.path.join(out, name), schema_flat, compression=codec, write_statistics=True) as w:
        for rg in range(4):
            s = rg * 250_000
            w.write_table(pa.table([
                pa.array([s + i for i in range(250_000)], type=pa.int64()),
                pa.array([rg * 10 + (i % 10) for i in range(250_000)], type=pa.int32()),
                pa.array([round(((s + i) % 10000) * 0.25 + 1.5, 2) for i in range(250_000)], type=pa.float64()),
                pa.array([cats[(s + i) % 6] for i in range(250_000)], type=pa.string()),
                pa.array([None if (i % 10 == 0) else f"note-{rg}-{i % 97}" for i in range(250_000)], type=pa.string()),
            ], schema=schema_flat))

# CSV 500k rows x 8 cols
with open(os.path.join(out, "bench_500k.csv"), "w", newline="", encoding="utf-8") as f:
    cw = csv.writer(f)
    cw.writerow(["id", "region", "country", "category", "quantity", "price", "active", "note"])
    countries = ["BR", "US", "DE", "JP", "GB", "FR"]
    for i in range(500_000):
        cw.writerow([i, i % 40, countries[i % 6], cats[i % 6], (i % 25) + 1, f"{((i % 10000) * 0.25 + 1.5):.2f}", "true" if i % 3 else "false", "" if i % 10 == 0 else f"row-{i}"])

# Feather v2 500k rows
fe_tbl = pa.table({
    "id": pa.array(range(500_000), type=pa.int64()),
    "region": pa.array([i % 40 for i in range(500_000)], type=pa.int32()),
    "price": pa.array([round((i % 10000) * 0.25 + 1.5, 2) for i in range(500_000)], type=pa.float64()),
    "active": pa.array([i % 3 != 0 for i in range(500_000)], type=pa.bool_()),
    "category": pa.array([cats[i % 6] for i in range(500_000)], type=pa.string()),
    "note": pa.array([None if (i % 10 == 0) else f"item-{i % 500}" for i in range(500_000)], type=pa.string()),
})
feather.write_feather(fe_tbl, os.path.join(out, "bench_500k_raw.feather"), compression="uncompressed", chunksize=65536)
feather.write_feather(fe_tbl, os.path.join(out, "bench_500k.feather"), compression="zstd", chunksize=65536)

# SQLite 200k rows
db = os.path.join(out, "bench_200k.sqlite")
if os.path.exists(db):
    os.remove(db)
conn = sqlite3.connect(db)
conn.execute("CREATE TABLE sales (id INTEGER PRIMARY KEY, region INTEGER NOT NULL, category TEXT NOT NULL, price REAL NOT NULL, note TEXT)")
conn.execute("CREATE INDEX idx_sales_region ON sales(region)")
conn.executemany("INSERT INTO sales VALUES (?, ?, ?, ?, ?)", [
    (i, i % 40, cats[i % 6], round((i % 10000) * 0.25 + 1.5, 2), None if i % 10 == 0 else f"sale-{i % 250}")
    for i in range(200_000)
])
conn.commit()
conn.close()
PY

echo "Running visible Retina bench-ui..."
/usr/bin/time -l "$BIN" bench-ui "$FIX_DIR/bench_500k.csv" --frames 180

echo "Running CLI wall-clock medians (3 runs each)..."
python3 - "$BIN" "$FIX_DIR" <<'PY'
import statistics, subprocess, sys, time
bin_p, fix = sys.argv[1], sys.argv[2]
cases = [
    ("csv_500k info", ["info", f"{fix}/bench_500k.csv", "--format", "json"]),
    ("csv_500k head(50@250k)", ["head", f"{fix}/bench_500k.csv", "--offset", "250000", "--limit", "50", "--format", "json"]),
    ("csv_500k stats(id)", ["stats", f"{fix}/bench_500k.csv", "--column", "id", "--format", "json"]),
    ("csv_500k query(region==5,sum=qty)", ["query", f"{fix}/bench_500k.csv", "--where", "region == 5", "--sum", "quantity", "--limit", "10", "--format", "json"]),
    ("sqlite_200k info", ["info", f"{fix}/bench_200k.sqlite", "--format", "json"]),
    ("sqlite_200k head(50@100k)", ["head", f"{fix}/bench_200k.sqlite", "--offset", "100000", "--limit", "50", "--format", "json"]),
    ("sqlite_200k stats(price)", ["stats", f"{fix}/bench_200k.sqlite", "--column", "price", "--format", "json"]),
    ("sqlite_200k query(region==5,sum=id)", ["query", f"{fix}/bench_200k.sqlite", "--where", "region == 5", "--sum", "id", "--limit", "10", "--format", "json"]),
    ("feather_zstd_500k info", ["info", f"{fix}/bench_500k.feather", "--format", "json"]),
    ("feather_zstd_500k head(50@250k)", ["head", f"{fix}/bench_500k.feather", "--offset", "250000", "--limit", "50", "--format", "json"]),
    ("feather_zstd_500k stats(id)", ["stats", f"{fix}/bench_500k.feather", "--column", "id", "--format", "json"]),
    ("feather_raw_500k info", ["info", f"{fix}/bench_500k_raw.feather", "--format", "json"]),
    ("parquet_snappy_1m info", ["info", f"{fix}/bench_flat_snappy.parquet", "--format", "json"]),
    ("parquet_snappy_1m stats(price)", ["stats", f"{fix}/bench_flat_snappy.parquet", "--column", "price", "--format", "json"]),
    ("parquet_snappy_1m stats(id)", ["stats", f"{fix}/bench_flat_snappy.parquet", "--column", "id", "--format", "json"]),
    ("parquet_snappy_1m filter_sum(region==5)", ["query", f"{fix}/bench_flat_snappy.parquet", "--where", "region == 5", "--sum", "id", "--format", "json"]),
    ("parquet_zstd_1m info", ["info", f"{fix}/bench_flat_zstd.parquet", "--format", "json"]),
    ("parquet_zstd_1m filter_sum(region==5)", ["query", f"{fix}/bench_flat_zstd.parquet", "--where", "region == 5", "--sum", "id", "--format", "json"]),
]
for label, args in cases:
    times = []
    for _ in range(3):
        t0 = time.perf_counter()
        p = subprocess.run([bin_p] + args, capture_output=True, text=True, timeout=30)
        times.append((time.perf_counter() - t0) * 1000.0)
        assert p.returncode == 0, f"{label} failed: {p.stderr}"
    print(f"{label:42s} med={statistics.median(times):6.2f} ms")
PY
