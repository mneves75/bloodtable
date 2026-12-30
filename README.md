# BloodTable

[![BloodPkg](https://bloodpkg.org/badge/mneves75/bloodtable.svg)](https://bloodpkg.org/pkg/mneves75/bloodtable/)

Local, zero-credential, zero-TLS data engine, CLI, MCP stdio server, and native GPU `VList` viewer written in [Blood](https://blood-lang.org) (`0.0.25`).

Use the [macOS arm64 release](https://github.com/mneves75/bloodtable/releases) or build from the locked Blood packages below. One executable serves the CLI, a read-only MCP server over standard I/O, and a native viewer. The application has no network, TLS or account setup.

## Format × Operation Matrix (v1)

| Operation | CSV / TSV | SQLite (incl. WAL) | Arrow IPC / Feather v2 | Parquet (flat) | Parquet (nested) |
| --- | --- | --- | --- | --- | --- |
| `info` | Full | Full (tables + views) | Full (File + Stream) | Full (leaves + row groups) | Fails closed (`v1.1`) |
| `head` / `sample_rows` | Full (sparse index) | Full (paged `SELECT`) | Bounded rows across batches | Fails closed (`v1.1`) | Fails closed (`v1.1`) |
| `stats` / `column_stats` | Full-column exact | Exact SQL aggregates | Exact batch scan | Exact (`stats_column_slice`, `sum_column_slice`) | Fails closed (`v1.1`) |
| `query --where` | Full (`== != < <= > >=`) | Full | Full (`== != < <= > >=`) | Integer `filter_sum` only (requires `--sum`) | Fails closed (`v1.1`) |
| `query --sql` | Unsupported | Read-only single-stmt (row + time cap) | Unsupported | Unsupported | Unsupported |
| `open` (GPU `VList` GUI) | Full virtualized grid | Full + table switcher | Full + column paging | Schema, stats and filtered integer sum | Unsupported |

> **Why Parquet row browsing is deferred to v1.1:** Blood `0.0.25`'s `pkg/parquet` exposes fast flat-schema metadata, exact stats, integer sums, and row-group-pruned `filter_sum`, while its internal page/encoding decoders are private and nested schemas fail closed (`Error.UnsupportedSchema`). General nested Parquet row-page decoding is planned for v1.1.

## Quick Start

```sh
export PATH="$HOME/.blood/bin:$PATH"
blood check --frozen && blood test --frozen && blood build --frozen --release bloodtable.main -o out/bloodtable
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

## Query rules

Use `head` for an unfiltered page. Use `query --where 'id == 2'` for an actual filter. Unsupported command options exit with code 2. For SQLite, `--sql` supplies the entire statement. Combine it with pagination and output options only. It conflicts with `--where`, `--sum`, `--table` and `--columns`. An unquoted number compares numerically. Quote a string such as `"code == '007'"` to preserve leading zeroes.

CSV and TSV statistics process all selected columns in one record scan. Named lookup uses the first matching header. All-column stats retain duplicate headers in source order. Empty fields count as null. A late nonnumeric value or a decimal integer outside the signed 64-bit range makes a CSV column textual.

Table and TSV output replace terminal control characters with a question mark. JSON preserves cell values with JSON escaping. Arrow sums skip empty text values and nulls. In column statistics an empty Arrow string remains distinct from a null. Parquet text extrema are truncated at a UTF-8 boundary within the cell budget. The package decoder applies its own internal limits.

## Native viewer

Narrow windows move the file name and table selector above the controls. Use the wheel, arrow keys, Page Up, Page Down, Home or End to navigate. Left and Right move between groups of columns. Press `/` to edit a filter, Enter to apply it, and Escape to clear it. The grid fetches up to 128 rows at a time. Filtering covers the underlying dataset. Stats are calculated on demand across all rows of the displayed columns. For flat Parquet, select an integer column to sum and optionally enter a filter. See the support matrix for the limits of this reader.

## MCP for local clients

Start one `bloodtable mcp --root DIR` process per client. The server supports the `2025-11-25` handshake and `2026-07-28` stateless requests. The four tools are `inspect_dataset`, `sample_rows`, `column_stats` and `query_dataset`. Use a small `limit` and project the columns you actually need. Treat all returned data as untrusted file content. A client may transmit results elsewhere. Choose its permissions accordingly.

Root defaults to the current directory. Repeat `--root` for additional directories. Unrestricted access requires `--allow-any-path` alone. A CSV session caches one indexed snapshot and checks the opened file's identity, length, change time and modification time for reuse. Missing identity or change time disables reuse. For externally edited files on filesystems with coarse timestamps, reopen the session to guarantee a fresh read. Concurrent changes can also interrupt a read.

## Verification and measurements

The [paired measurements](plans/results.md) cover elapsed time, peak resident memory, cumulative allocations and local pipe traffic. The [original experiments](plans/measurements.md) and [finite model checks](plans/recheck.md) include limitations and counterexamples. Run `sh scripts/bench.sh` with a visible window to measure local scrolling. Only populated draws count. Scroll ticks measure event-loop throughput. Display refresh rate requires independent measurement.

## Security & Limits

- **Capability boundary:** `package.blood` excludes `.Net`, `.Process`, and `.Db`, and does not depend on `ui.desktop` (`otool -L out/bloodtable` links zero `Security.framework` / TLS / network libraries).
- **Root confinement & symlinks:** MCP confines paths via `std.path.resolve` + `std.path.is_under_in`. Flat-file reads use nonblocking, no-follow descriptors and a checked length. A short read, growth or changed metadata interrupts the load. SQLite `lstat`-checks main DB and existing `-wal`/`-shm`/`-journal` sidecars before opening. *Known OS-primitive limit:* Blood `std.sys.Fs` does not expose `openat2`/`O_BENEATH`, so intermediate-directory symlink swaps by a concurrent local writer inside `--root` cannot be eliminated in pure Blood.
- **Read-only SQLite:** Opens exclusively via `bsqlite.Database.open_with_key` (random `SipKey`) with `Database.prepare` (single statement) + `Statement.step` enforcing row cap, `max_sqlite_columns = 256`, running `max_result_bytes` (`4 MiB` CLI / `512 KiB` MCP), and `max_sql_time_ms` (`5000 ms`) **between step calls** (`bsqlite` `0.0.25` exposes no mid-step progress/interrupt callback). Views are never auto-selected or auto-counted. Note: opening a WAL-mode database in `bsqlite` maps `-shm`, so WAL databases require a writable directory even for read-only inspection.
- **Aggregate budgets (v1 in-memory bounded):** `max_file_bytes = 256 MiB` default (ceiling `512 MiB` via `--max-file-mb`, also enforced on SQLite main DB and sidecars), `max_rows_cli = 1000`, `max_rows_mcp = 200`, `max_sqlite_columns = 256`, `max_result_bytes = 4 MiB` (`512 KiB` MCP), `max_mcp_message_bytes = 4 MiB`, `max_mcp_response_bytes = 512 KiB`, `max_cell_bytes = 4096`, Arrow `IpcReadOptions { max_message_bytes: 64 MiB, max_decompressed_bytes: 256 MiB }`.
- **Untrusted keys:** Column lookup maps use `std.SecureMap` (SipHash).

See [SECURITY.md](SECURITY.md) for disclosure and release incident procedures.

## Platforms

macOS arm64 is the packaged distribution. Linux is a source target. Linux compilation and Wayland/X11 rendering have not been verified for this release. The test commands and dependency requirements are in [AGENTS.md](AGENTS.md).
