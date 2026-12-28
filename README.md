# BloodTable

Local, zero-credential, zero-TLS data engine, CLI, MCP stdio server, and native GPU `VList` viewer written in [Blood](https://blood-lang.org) (`0.0.25`).

- **Single 7.4 MB native binary** (macOS arm64 `--release`, zero `Security.framework`, zero Keychain, zero TLS/network libraries).
- **100% local-file-only in v1:** `package.blood` `caps` is strictly `[.Fs, .Stdio, .Env, .Clock, .Random]` — no `.Net`, no `.Process`, no `ui.desktop`.
- **Same binary for humans and agents:** CLI (`info`, `head`, `stats`, `query`), read-only MCP stdio server (`mcp`, dual-era `2025-11-25` + `2026-07-28`), and GPU virtualized viewer (`open`).

## Format × Operation Matrix (v1)

| Operation | CSV / TSV | SQLite (incl. WAL) | Arrow IPC / Feather v2 | Parquet (flat) | Parquet (nested) |
| --- | --- | --- | --- | --- | --- |
| `info` | Full | Full (tables + views) | Full (File + Stream) | Full (leaves + row groups) | Fails closed (`v1.1`) |
| `head` / `sample_rows` | Full (sparse index) | Full (paged `SELECT`) | Full (lazy batch slice) | Fails closed (`v1.1`) | Fails closed (`v1.1`) |
| `stats` / `column_stats` | Full-column exact | Exact SQL aggregates | Exact batch scan | Exact (`stats_column_slice`, `sum_column_slice`) | Fails closed (`v1.1`) |
| `query --where` | Full (`== != < <= > >=`) | Full | Full (`== != < <= > >=`) | Integer `filter_sum` only (requires `--sum`) | Fails closed (`v1.1`) |
| `query --sql` | Unsupported | Read-only single-stmt (row + time cap) | Unsupported | Unsupported | Unsupported |
| `open` (GPU `VList` GUI) | Full virtualized grid | Full + table switcher | Full + column paging | Summary / stats view + `v1.1` banner | Error view (`v1.1`) |

> **Why Parquet row browsing is deferred to v1.1:** Blood `0.0.25`'s `pkg/parquet` exposes fast flat-schema metadata, exact stats, integer sums, and row-group-pruned `filter_sum`, while its internal page/encoding decoders are private and nested schemas fail closed (`Error.UnsupportedSchema`). General nested Parquet row-page decoding is planned for v1.1.

## Quick Start

```sh
export PATH="$HOME/.blood/bin:$PATH"
blood check && blood test && blood build --release bloodtable.main -o out/bloodtable
codesign --force --options runtime --sign - out/bloodtable

# CLI
./out/bloodtable info data.parquet --format json
./out/bloodtable head data.csv --offset 1000 --limit 25 --columns id,category
./out/bloodtable stats data.csv --column price
./out/bloodtable query sales.sqlite --sql "SELECT region, COUNT(*) FROM sales GROUP BY region" --limit 20
./out/bloodtable query data.parquet --where "region == 5" --sum id --format json

# Native GPU viewer
./out/bloodtable open data.csv

# Read-only MCP stdio server (defaults to --root <cwd>, repeatable)
./out/bloodtable mcp --root /path/to/datasets
```

MCP exposes 4 read-only tools with `@std.Json(deny_unknown_fields)` schemas, a 1-slot `(path, len, modified_ns)` CSV index cache, and a `512 KiB` response cap: `inspect_dataset`, `sample_rows`, `column_stats`, `query_dataset`.

## Measured Benchmarks (macOS arm64, Retina 2.0x)

Measured on 2026-12-28 with `blood 0.0.25 (store vintage #e480e909)`, hardened-runtime ad-hoc signed `out/bloodtable` (**7.4 MB**), visible `1280×800` Retina window (`scale=2.0`). Reproduce locally with `sh scripts/bench.sh`.

### Visible Retina `VList` Viewer (`bench_500k.csv`, 500,000 rows × 8 cols, 22.43 MB)

| Run | Read + Index | Cold start to first scene + `after_draw` | `scene_build_and_after_draw_ms` (min / med / p95 / avg) | Scroll-tick rate (non-vsynced) | Max RSS | Peak footprint |
| --- | --- | --- | --- | --- | --- | --- |
| Cold | 4.98 ms + 4.57 ms | 291.66 ms | 0.01 / 0.05 / 0.13 / 0.61 ms | 110.46 ticks/s | 152.31 MB | 256.98 MB |
| Warm | 5.19 ms + 3.07 ms | 154.77 ms | 0.02 / 0.10 / 0.28 / 0.26 ms | 115.81 ticks/s | 152.91 MB | 240.88 MB |

*Note on measurement honesty:* `bench-ui` shares the viewer's batched `gui_window_rows` path and drives scrolling via a non-vsynced `cmds.after(1ms)` update loop, so throughput is reported as **UI scroll-tick rate (`ticks/s`) and `scene_build_and_after_draw_ms`**, never display-refresh FPS.

### CLI Wall-Clock Time (median of 3 full-process runs, JSON output)

| Workload | File size | Median time |
| --- | --- | --- |
| Parquet 1M ZSTD `info` | 3.38 MB | 4.25 ms |
| Parquet 1M Snappy `info` | 7.42 MB | 4.80 ms |
| Parquet 1M ZSTD `filter_sum(region==5, id)` | 3.38 MB | 5.84 ms |
| Parquet 1M Snappy `stats(price)` | 7.42 MB | 6.05 ms |
| Parquet 1M Snappy `filter_sum(region==5, id)` | 7.42 MB | 6.11 ms |
| SQLite 200k `info` | 8.54 MB | 6.28 ms |
| SQLite 200k `query(region==5, sum=id)` | 8.54 MB | 7.79 ms |
| SQLite 200k `head(50@100k)` | 8.54 MB | 7.97 ms |
| Feather v2 500k uncompressed `info` | 20.13 MB | 9.95 ms |
| CSV 500k `head(50@250k)` | 22.43 MB | 10.40 ms |
| Feather v2 500k ZSTD `head(50@250k)` | 3.29 MB | 10.92 ms |
| CSV 500k `info` | 22.43 MB | 11.26 ms |
| Feather v2 500k ZSTD `info` | 3.29 MB | 11.84 ms |
| Parquet 1M Snappy `stats(id)` | 7.42 MB | 12.95 ms |
| CSV 500k `query(region==5, sum=quantity)` | 22.43 MB | 30.46 ms |
| SQLite 200k `stats(price)` | 8.54 MB | 33.89 ms |
| Feather v2 500k ZSTD `stats(id)` | 3.29 MB | 48.79 ms |
| CSV 500k `stats(id)` (full-column exact) | 22.43 MB | 54.97 ms |

## Security & Limits

- **Capability boundary:** `package.blood` excludes `.Net`, `.Process`, and `.Db`, and does not depend on `ui.desktop` (`otool -L out/bloodtable` links zero `Security.framework` / TLS / network libraries).
- **Root confinement & symlinks:** MCP confines paths via `std.path.resolve` + `std.path.is_under_in`. Flat-file reads always use `std.sys.Fs.read_regular_bounded_nofollow` (blocks final-component symlink swaps and FIFOs). SQLite `lstat`-checks main DB and existing `-wal`/`-shm`/`-journal` sidecars before opening. *Known OS-primitive limit:* Blood `std.sys.Fs` does not expose `openat2`/`O_BENEATH`, so intermediate-directory symlink swaps by a concurrent local writer inside `--root` cannot be eliminated in pure Blood.
- **Read-only SQLite:** Opens exclusively via `bsqlite.Database.open_with_key` (random `SipKey`) with `Database.prepare` (single statement) + `Statement.step` enforcing row cap, `max_sqlite_columns = 256`, running `max_result_bytes` (`4 MiB` CLI / `512 KiB` MCP), and `max_sql_time_ms` (`5000 ms`) **between step calls** (`bsqlite` `0.0.25` exposes no mid-step progress/interrupt callback). Views are never auto-selected or auto-counted. Note: opening a WAL-mode database in `bsqlite` maps `-shm`, so WAL databases require a writable directory even for read-only inspection.
- **Aggregate budgets (v1 in-memory bounded):** `max_file_bytes = 256 MiB` default (ceiling `512 MiB` via `--max-file-mb`, also enforced on SQLite main DB and sidecars), `max_rows_cli = 1000`, `max_rows_mcp = 200`, `max_sqlite_columns = 256`, `max_result_bytes = 4 MiB` (`512 KiB` MCP), `max_mcp_message_bytes = 4 MiB`, `max_mcp_response_bytes = 512 KiB`, `max_cell_bytes = 4096`, Arrow `IpcReadOptions { max_message_bytes: 64 MiB, max_decompressed_bytes: 256 MiB }`.
- **Untrusted keys:** Column lookup maps use `std.SecureMap` (SipHash).

## Platform & Release Status

- **macOS arm64:** Built, tested, hardened-runtime ad-hoc signed (`flags=0x10002(adhoc,runtime)`), and benchmarked on a visible Retina `2.0x` display.
- **Linux (x86-64 / arm64):** Blood code uses zero macOS-only imports, so the engine/CLI/MCP are portable; however, **Linux compilation and Wayland/X11+wgpu runtime smoke tests have NOT been executed on this macOS host**.
- **Code signing handoff:** `security find-identity -v -p codesigning` reports `0 valid identities found` on this machine. Apple Developer ID signing, notarization, GitHub release publishing, and Homebrew cask setup are pending owner handoff.
