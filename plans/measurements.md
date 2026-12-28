# Measured behavior of 0.1.0

28 December 2026 · macOS arm64 · Blood 0.0.25 · source `8ced2b9` · [individual samples](tests.json).

## Repeated paging is a different workload

For 200 ten-row pages of an immutable 78,224,024-byte CSV, five full runs alternated the order of two consumers. The first launched 200 CLI processes. The second launched one MCP server and ran 200 serial calls, including initialization and shutdown. Both used the installed release and a root restricted to the fixture directory. All 2,000 returned rows per run agreed with independent arithmetic. SHA-256 of canonicalized complete results matched across all ten runs.

| Existing path | Median wall time | Median per-run peak RSS | Bytes out | Bytes in |
|---|---:|---:|---:|---:|
| Repeated CLI | 4,361.54 ms | 192.25 MiB | 146,371 | Arguments excluded |
| One MCP session | 36.73 ms | 192.83 MiB | 200,613 | 29,407 |

**118.76×** is the ratio of medians for this reuse pattern on identical content. This comparison changes process lifetime, index reuse and transport together. It cannot isolate any single cause. No application code changed. Use a persistent session for repeated inspection only when the file is stable. A cold single request or a changed file can invalidate the benefit. RSS stayed essentially flat.

## Native builds on frozen cases

The installed executable is `/opt/homebrew/bin/bloodtable` reporting 0.1.0. Fresh ad-hoc signed builds use `blood build --frozen --read-only-store --release --lto MODE bloodtable.main -o PATH` for off, thin and full. Local release settings may differ from the packaged binary. Use off as the compiler comparison control.

Each cell below is a median in milliseconds except memory, which is the median of per-process high-water marks. The command timer runs from just before spawning the executable through reading stdout and stderr and collecting the exit status with macOS wait4. Filesystem caches were warm. Every invocation was a fresh process. One warmup per binary per case was excluded. Five measured rounds for full 64- and 128-column stats, 11 for each other case. Python randomized variant order per round with seed 231. Every command used JSON. Require the expected row, count or aggregate and a byte-for-byte output match across variants.

| Case | Installed | RSS MiB | Off | Thin | Full |
|---|---:|---:|---:|---:|---:|
| Tiny CSV, one row | 3.65 | 5.39 | 3.51 | 3.63 | 3.60 |
| CSV 500k, first row | 7.94 | 40.17 | 7.94 | 7.99 | 7.93 |
| CSV 500k, last row | 8.03 | 40.19 | 8.08 | 8.16 | 8.06 |
| CSV 30k × 64, c0 stats | 9.61 | 14.48 | 9.58 | 9.34 | 9.66 |
| CSV 30k × 8, all stats | 20.78 | 6.66 | 19.58 | 18.65 | 19.59 |
| CSV 30k × 64, all stats | 287.21 | 14.56 | 284.26 | 271.07 | 288.88 |
| CSV 30k × 128, all stats | 878.77 | 39.62 | 897.86 | 852.56 | 934.81 |
| Arrow first row, one batch | 4.08 | 6.45 | 4.00 | 4.07 | 4.01 |
| Arrow first row, 100 batches | 41.42 | 14.72 | 39.52 | 39.30 | 39.83 |
| Arrow info, 100 batches | 45.30 | 89.86 | 43.36 | 43.07 | 43.57 |
| SQLite offset 1,000 | 3.88 | 8.20 | 3.93 | 3.83 | 3.82 |
| Flat Parquet c0 stats | 3.79 | 6.25 | 3.78 | 3.74 | 3.71 |

The 480 measured runs matched. The 100-batch file also has 100× more rows than the one-batch file. This does not isolate per-batch overhead. It tests whether reading a single row scales with total work. The installed 64-column all-stats median was 29.9 times the single-column median on the same file. The answer contains more statistics, so this is diagnostic, not a speedup.

| Trial | Measured result | Decision |
|---|---|---|
| ThinLTO | 128-column stats 897.86 → 852.56 ms, build 24.25 → 29.06 s | Recheck after removing wasted work. First-row cases did not show a consistent win. |
| Full LTO | 897.86 → 934.81 ms. Local binary 7,731,584 → 7,414,656 bytes. Single build took 49.96 s. | Reject for this latency target. |
| Profile-guided optimization | Separate 240-run comparison, identical output. Off 896.76 → PGO 842.34 ms. Training build 30.72 s, optimized build 23.96 s. | Hold. Four stale entries and 6,081 unprofiled functions. A CSV-focused profile cannot justify shipping a GUI and multi-format release. |
| VM tests | 4.047 and 4.078 s, 15 ran and 3 refused. Native ran all 18 in 3.297 and 2.804 s. | Reject. Same frozen store and verdict cache disabled. No speedup from running less coverage. |

Build times are individual samples. The executable, raw measurements and fixtures are identified by digests in the evidence JSON. No install or release was changed. The target of 100× across memory, elapsed time and test duration remains unmet.

## Allocation evidence

`blood profile bloodtable.main --frozen --read-only-store --release --alloc --runs 1 --limit 8 -- COMMAND --format json` performed a warmup and one instrumented sample per case. The following figures are cumulative allocation, which can exceed the maximum live memory.

- CSV 2M × 8, `head --limit 10` allocated 240.0 MiB. The profiler attributed 224.0 MiB to growing the input byte buffer and 16.0 MiB to initial capacity. `blood show std.sys.Fs.read_regular_bounded_fd` confirms the initial hint ceiling. The sparse checkpoints took about 32 KiB.
- CSV 30k × 64, all stats allocated 243.7 MiB. Of that, 234.4 MiB came from 7,679,744 calls attributed to `std.bytes.of_str`. Two extrema comparisons each convert two strings per noninitial value. The prediction for eight columns was 4 × 29,999 × 8 = 959,968 calls. The separate profile reported exactly that, with 29.3 MiB at this site. The proposed borrow is unmeasured.
- Arrow info for 100 ZSTD batches allocated 158.8 MiB including 100 MiB at frame decoding. The profile counted 100 buffer copies. `read_arrow_batches` holds all batches to compute metadata.

## Local transport

The app uses [MCP stdio](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports). Measurements count complete newline-delimited UTF-8 JSON-RPC records for one call after initialization, with two-digit request IDs. They do not measure network traffic. The separate 200-page workload includes initialization.

| Columns available | All, request + reply | Project c0,c1 | Reduction |
|---:|---:|---:|---:|
| 8 | 128 + 3,110 B | 150 + 1,001 B | 64.45% |
| 64 | 128 + 23,243 B | 150 + 1,000 B | 95.08% |
| 128 | 129 + 48,717 B | 151 + 1,000 B | 97.64% |

The projected values matched the corresponding fields of the original 50 rows. Projection changes what was requested. Retain the complete result when the caller needs every column. A 50% same-output reduction was not shown. Separately, `limit=201` yielded a tool error. The response text cap is distinct from the bytes required by the enclosing JSON-RPC record.

## Fixture recipes

Use a new private fixture directory. The JSON contains the exact filenames, input hashes, command arguments and output hashes. Absolute paths in info output must be normalized when moving the fixture directory.

- UTF-8 CSV, LF after every row, header c0 through c(W−1), zero-based value at row r and column c = (r+c) modulo 10,000 as decimal text. Sizes are in filenames. Random page offsets use Python 3.15 `random.Random(231).sample(range(0, 1999991), 200)`. Canonicalize by sorting JSON keys with compact separators. For PGO training only use 12,500 rows, 24 columns named val0 to val23 and values (7r+c) modulo 600. Train stats, head with limit 10 and a query for val4 greater than 20 summing val1.
- PyArrow 27.0.0 on Python 3.14, eight signed 64-bit columns c0 to c7, each containing 0 to 9,999 in order. Write one or 100 identical record batches with IPC file writer and ZSTD. Write one batch as ZSTD Parquet. Expected c0 sum for that batch is 49,995,000. Thirty-thousand-row CSV columns each sum to 149,985,000.
- Python sqlite3, table `data(id integer primary key,name text)`, 1 to 1,001 with names name1 to name1001. For the tiny CSV use id,name with 1,Ann and 2,Bob. The unsigned Arrow case uses one uint64 id column with 2 and 2⁶³.
- GUI timing is excluded. A locked-screen run is useful to test exit status but cannot substantiate visible-window performance. No benchmark figure here was copied to the product README.
