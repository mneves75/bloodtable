# BloodTable 0.2.0 performance and correctness

28 December 2026 · macOS arm64 on Apple M4 · Blood 0.0.25 · [raw samples](tests.json) · [finite models](recheck.md).

## How to reproduce

Use a local 0.1.0 executable and a release build of the candidate. The format and comparison scripts use Python 3 with PyArrow 27. The core replay uses the standard library. Inputs are generated in an isolated temporary directory. Run the CLI from the repository root.

```sh
blood build --frozen --release bloodtable.main -o out/bloodtable
python3 scripts/verify.py out/bloodtable
python3 scripts/verify_formats.py out/bloodtable --large
python3 scripts/compare.py /path/to/0.1.0 out/bloodtable
```

The [comparison](../scripts/compare.py) alternates order, excludes one warmup for each executable, and records seven samples per side and workload. Wall time includes spawning and fetching output. Peak resident memory uses the child process's high-water mark from `wait4`. File caches were warm. Times vary under load. The two binaries must return identical JSON bytes on every timed pair or the comparison stops. The path in Arrow metadata can vary between runs. Wrong results from 0.1.0 are checked separately against independent expected values.

The optional `--large` check generates a 169 MiB database with 700,000 rows and validates all 60 column sums. Omit the flag for the quick smoke test. The [execution record](progress.md) separates this regression check from the timing comparisons.

## Paired release builds

| Workload | 0.1.0 ms | Candidate ms | Time ratio | 0.1.0 MiB | Candidate MiB | Output bytes |
|---|---:|---:|---:|---:|---:|---:|
| CSV stats, 30k × 8 | 35.12 | 12.69 | 2.77× | 6.66 | 6.98 | 795 |
| CSV stats, 30k × 64 | 454.13 | 40.69 | 11.16× | 14.56 | 14.80 | 6,225 |
| CSV stats, 30k × 128 | 1407.35 | 71.20 | 19.76× | 39.62 | 23.84 | 12,461 |
| CSV stats, 1k × 2,048 | 7463.68 | 53.06 | 140.68× | 16.38 | 16.70 | 200,057 |
| CSV filter and sum, 500k × 8 | 29.58 | 23.55 | 1.26× | 40.23 | 24.61 | 325 |
| CSV head, 2M × 8 | 31.05 | 19.78 | 1.57× | 192.20 | 80.33 | 739 |
| CSV query page, 2M × 8 | 55.76 | 18.60 | 3.00× | 192.23 | 80.38 | 848 |
| SQLite stats, 10k × 24 | 45.35 | 31.42 | 1.44× | 9.78 | 9.69 | 2,420 |
| IPC info, 100 ZSTD batches | 75.81 | 63.31 | 1.20× | 89.91 | 15.62 | 633 |
| IPC late page, 100 ZSTD batches | 74.27 | 71.39 | 1.04× | 15.53 | 15.73 | 1,209 |
| IPC stats, 100 ZSTD batches | 1022.07 | 156.69 | 6.52× | 89.95 | 15.70 | 826 |

Each row reports medians. The ratio is old time divided by candidate time. Values below one mean a slowdown. The very wide file is a scaling experiment. Its shape amplifies the cost of the old full-file pass per column. It does not predict the experience on a typical eight-column file.

## Experiments retained and rejected

- Borrowing bytes in comparisons alone cut the 64-column median from 297.300 to 217.035 ms. The first single-pass version reduced it further. The instrumented 30k × 64 run then reported 284 allocations and 9.0 MiB cumulatively. The [baseline](measurements.md) reported 243.7 MiB, including 7,679,744 copies at one call site. Cumulative allocation differs from peak RSS.
- Reading the validated descriptor length into a single allocation reduced median peak RSS on the two-million-row page from 192.20 to 80.34 MiB in the first scan trial. CSV remains an in-memory reader. A file can change after a read. The [cache model](recheck.md) describes the timestamp assumption.
- Reusing SQLite setup alone provided little benefit on 24 columns. Grouping aggregates cut a separate paired median from 53.534 to 34.446 ms. Each group reserves one result field for COUNT and four per source column. The oracle covers both sides of the 63-column boundary.
- The first Arrow cursor trial cut peak RSS for metadata from 89.89 to 15.61 MiB. A late page regressed from 73.781 to 91.882 ms. The candidate stops rendering a page once full, and still decodes later batches to verify them and count rows. Retaining one decoded batch bounds storage relative to the largest batch, while the entire file still occupies memory.
- The compiler and test-engine comparisons are in the [baseline experiments](measurements.md). Full LTO, narrow profile training and a VM that refused three tests were excluded. There is no configured CI workflow, browser page or mobile client. A native test run with changed coverage does not establish a suite-wide speedup.

## What the numbers cannot establish

The application sends no network requests. The timed results above have identical output sizes. [MCP column projection](measurements.md#local-transport) reduces local pipe bytes when the caller needs fewer columns. Those requests ask for different results. No 50% reduction in equivalent response sizes was established.

The macOS screen was locked. The native runner rejected header-only input and completed populated draws. Scene tests exercise navigation and control positions at 375, 600 and 1,280 points. No display FPS, visible interaction latency, Linux runtime or system-wide 100× improvement is claimed.
