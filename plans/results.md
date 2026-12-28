# BloodTable 0.2.0 performance and correctness

28 December 2026 · macOS arm64 on Apple M4 · Blood 0.0.25 · [raw samples](tests.json) · [finite models](recheck.md).

## How to reproduce

Use a local 0.1.0 executable and a release build of the candidate. The format and comparison scripts use Python 3 with PyArrow 27. The core replay uses the standard library. Inputs are generated in an isolated temporary directory. Run the CLI from the repository root.

```sh
blood build --frozen --release bloodtable.main -o out/bloodtable
python3 scripts/verify.py out/bloodtable
python3 scripts/verify_formats.py out/bloodtable
python3 scripts/compare.py /path/to/0.1.0 out/bloodtable
```

The [comparison](../scripts/compare.py) alternates order, excludes one warmup for each executable, and records seven samples per side and workload. Wall time includes spawning and fetching output. Peak resident memory uses the child process's high-water mark from `wait4`. File caches were warm. Times vary under load. The two binaries must return identical JSON bytes on every timed pair or the comparison stops. The path in Arrow metadata can vary between runs. Wrong results from 0.1.0 are checked separately against independent expected values.

## Paired release builds

| Workload | 0.1.0 ms | Candidate ms | Time ratio | 0.1.0 MiB | Candidate MiB | Output bytes |
|---|---:|---:|---:|---:|---:|---:|
| CSV stats, 30k × 8 | 40.32 | 16.72 | 2.41× | 6.66 | 6.94 | 795 |
| CSV stats, 30k × 64 | 621.56 | 53.30 | 11.66× | 14.58 | 14.83 | 6,225 |
| CSV stats, 30k × 128 | 1745.70 | 89.09 | 19.60× | 39.64 | 23.84 | 12,461 |
| CSV stats, 1k × 2,048 | 9294.39 | 64.69 | 143.68× | 16.36 | 16.70 | 200,057 |
| CSV filter and sum, 500k × 8 | 46.62 | 33.69 | 1.38× | 40.23 | 24.56 | 325 |
| CSV head, 2M × 8 | 45.83 | 27.58 | 1.66× | 192.22 | 80.36 | 739 |
| CSV query page, 2M × 8 | 94.64 | 27.25 | 3.47× | 192.27 | 80.41 | 848 |
| SQLite stats, 10k × 24 | 80.99 | 50.84 | 1.59× | 9.94 | 9.72 | 2,420 |
| IPC info, 100 ZSTD batches | 84.53 | 72.46 | 1.17× | 89.89 | 15.59 | 633 |
| IPC late page, 100 ZSTD batches | 66.24 | 64.76 | 1.02× | 15.50 | 15.75 | 1,209 |
| IPC stats, 100 ZSTD batches | 864.87 | 126.72 | 6.83× | 89.94 | 15.64 | 826 |

Each row reports medians. The ratio is old time divided by candidate time. Values below one mean a slowdown. The very wide file is a scaling experiment. Its shape amplifies the cost of the old full-file pass per column. It does not predict the experience on a typical eight-column file.

## Experiments retained and rejected

- Borrowing bytes in comparisons alone cut the 64-column median from 297.300 to 217.035 ms. The first single-pass version reduced it further. The instrumented 30k × 64 run then reported 284 allocations and 9.0 MiB cumulatively. The [baseline](measurements.md) reported 243.7 MiB, including 7,679,744 copies at one call site. Cumulative allocation differs from peak RSS.
- Reading the validated descriptor length into a single allocation reduced median peak RSS on the two-million-row page from 192.20 to 80.34 MiB in the first scan trial. CSV remains an in-memory reader. A file can change after a read. The [cache model](recheck.md) describes the timestamp assumption.
- Reusing SQLite setup alone provided little benefit on 24 columns. Grouping aggregates cut a separate paired median from 53.534 to 34.446 ms. Each group reserves one result field for COUNT and four per source column. The oracle covers both sides of the 63-column boundary.
- The first Arrow cursor trial cut peak RSS for metadata from 89.89 to 15.61 MiB. A late page regressed from 73.781 to 91.882 ms. The candidate stops rendering a page once full, and still decodes later batches to verify them and count rows. Retaining one decoded batch bounds storage relative to the largest batch, while the entire file still occupies memory.
- The compiler and test-engine comparisons are in the [baseline experiments](measurements.md). Full LTO, narrow profile training and a VM that refused three tests were excluded. There is no configured CI workflow, browser page or mobile client. A native test run with changed coverage does not establish a suite-wide speedup.

## What the numbers cannot establish

The application sends no network requests. The timed results above have identical output sizes. [MCP column projection](measurements.md#local-transport) reduces local pipe bytes when the caller needs fewer columns. Those requests ask for different results. No 50% reduction in equivalent response sizes was established.

The build machine was locked. The signing machine reported 180 draws at scale 2 in two runs. A separate window observer could not confirm on-screen visibility in either run. The native runner rejected header-only input and completed populated draws. Scene tests exercise navigation and control positions at 600 and 1,280 points. No display FPS, visible interaction latency, Linux runtime or system-wide 100× improvement is claimed.
