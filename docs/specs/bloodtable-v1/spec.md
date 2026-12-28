# BloodTable v1 Specification

**Status:** ready-for-agent  
**Tier:** Feature — new behavior (`to-spec` → `to-tickets` → `implement`)  
**Mode:** Autonomous (no interactive grill stop; all open decisions recorded below as explicit assumptions)

## Implementation notes for 0.2.0

The [inspection plan](../../../plans/README.md) extends acceptance to conflicting options, unsigned IPC boundaries, file replacement, deep paging, deferred statistics and meaningful benchmark draws. The original spike below describes 0.1.0. The current [measurements](../../../plans/results.md) and [model checks](../../../plans/recheck.md) identify their respective scopes.

## Autonomous Assumptions

1. **Parquet v1 scope (evidence-based from Spike 1; owner sign-off item):** Blood `v0.0.25` `pkg/parquet` exposes only flat-schema metadata, exact `stats_column_slice`, `sum_column_slice`, and row-group-pruned `filter_sum_slice` (internal page/encoding decoders are `priv`, and nested schemas fail closed with `Error.UnsupportedSchema`). Therefore v1 ships **full table row browsing for CSV/TSV, SQLite, and Arrow IPC/Feather v2**, plus **Parquet flat schema/row-group inspection, exact column stats, integer sums, and predicate-pruned filter-sum**, returning a clear typed message in CLI/MCP/GUI that nested schemas and row-page browsing ship in v1.1.
2. **100% local-file-only invariant:** Zero network, zero TLS, zero accounts/credentials, zero `ui.desktop` (avoids linking `Security.framework`/Keychain). `package.blood` `caps` stays strictly `[.Fs, .Stdio, .Env, .Clock, .Random]`.
3. **MCP root confinement:** `bloodtable mcp` confines all file access (including symlink resolution via `std.path.resolve` + `std.path.is_under_in`) to `--root <dir>` (defaulting to current working directory when omitted, repeatable for multiple roots). Flat-file reads ALWAYS use `std.sys.Fs.read_regular_bounded_nofollow` by default to prevent final-component symlink swap TOCTOU and FIFO hangs. For SQLite, BloodTable `lstat`-checks the DB and any existing `-wal`, `-shm`, `-journal` sidecars for symlinks or non-regular files before opening. `--allow-any-path` explicitly opts out of root confinement for trusted local sessions. *Known OS-primitive boundary:* `std.sys.Fs` does not expose `openat2`/`O_BENEATH`, so intermediate-directory symlink swaps by a concurrent local writer inside `--root` cannot be eliminated in pure Blood.
4. **Engine-level read-only SQLite + bounded execution:** SQLite databases open exclusively via `bsqlite.Database.open_with_key(resolved_path, std.crypto.SipKey.random()?)` (read-only + HashDoS-safe SipKey on plaintext DBs). Custom SQL executes via `bsqlite.Database.prepare` (single statement enforced by engine) + `bsqlite.Statement.step` with a **hard row cap (`limit + 1`) AND wall-time deadline (`max_sql_time_ms = 5000`) enforced between `Statement.step` calls** (`bsqlite` `0.0.25` exposes no mid-step progress/interrupt callback, so a single blocking aggregate/sort runs to completion inside `bsqlite`), calling `Statement.cancel` + `Statement.finish` on cap/timeout/error. A leading-token check (skipping whitespace and `--` comments; requiring `SELECT`, `WITH`, or `VALUES`) serves strictly as defense-in-depth (no brittle substring denylist).
5. **Aggregate SafetyBudget:** Default caps: `max_file_bytes = 256 MiB` (configurable via `--max-file-mb`, hard ceiling `512 MiB` — v1 is in-memory bounded), `max_rows_cli = 1000`, `max_rows_mcp = 200`, `max_sql_time_ms = 5000`, `max_mcp_message_bytes = 4 MiB`, `max_mcp_response_bytes = 512 KiB`, `max_cell_bytes = 4096`, Arrow `IpcReadOptions { max_message_bytes: 64 MiB, max_decompressed_bytes: 256 MiB }`, CSV `Options` limits (`16 MiB` field, `65,536` fields/row).
6. **Sparse-indexed CSV + 1-slot MCP cache:** CSV/TSV builds a quote-aware sparse byte-offset index (1 entry per `1,024` data rows) via `pkg/csv` (`csv.index_rows_prefix` / `csv.Cursor`). MCP maintains a 1-slot `(resolved_path, len, modified_ns)` CSV index cache so repeated `sample_rows`/`column_stats` calls avoid re-reading/re-indexing the same file.
7. **Exact full-column CSV stats:** `column_stats` scans the entire column via quote-aware `csv.Cursor` (no sampled type guessing). It tracks `count`, `nulls`, lexical `min`/`max`, `all_int` (exact `i64` parse with `parquet.I128` sum), and `all_float` (finite `f64` parse; rejects `NaN`/`Inf`). Any late non-numeric, overflow, or non-finite cell cleanly downgrades the column to `text`.
8. **Honest benchmark metrics:** `bench-ui` counts actual `.Draw` passes and scroll ticks, recording `.Draw` render latency (`min`/`med`/`p95`/`avg` ms), cold start to first `.Draw`, non-vsynced scroll-tick rate (`ticks/s`), Retina backing scale (`WindowInfo.scale`), and peak RSS (`/usr/bin/time -l`). All metrics are explicitly labeled **macOS arm64 Retina 2.0x**; non-vsynced timer loops are never called "FPS".
9. **Cross-platform honesty & signing handoff:** Zero macOS-only Blood imports exist, keeping Linux portable, but runtime verification in this session runs on macOS arm64 only (Linux Wayland/X11 build & smoke test are explicitly unverified). Local macOS signing uses `codesign --force --options runtime --sign -`; Apple Developer ID signing, notarization, GitHub release publishing, and Homebrew cask creation remain owner handoff actions.

## Format × Operation Support Matrix (v1)

| Operation | CSV / TSV | SQLite (incl. WAL) | Arrow IPC / Feather v2 | Parquet (flat) | Parquet (nested) |
| --- | --- | --- | --- | --- | --- |
| `info` (schema, counts) | Full | Full (tables + views) | Full (File + Stream) | Full (leaves + row groups) | Fails closed (`UnsupportedSchema`, v1.1) |
| `head` / `sample_rows` | Full (sparse-indexed) | Full (paged `SELECT`) | Full (lazy batch slice) | Fails closed (`Unsupported`, v1.1) | Fails closed (v1.1) |
| `stats` / `column_stats` | Full-column exact | Exact SQL aggregates | Exact batch scan | Exact (`stats_column_slice`, `sum_column_slice`) | Fails closed (v1.1) |
| `query --where` | Full (eq/ne/lt/le/gt/ge) | Full | Full (eq/ne/lt/le/gt/ge) | Integer `filter_sum` only (requires `--sum`) | Fails closed (v1.1) |
| `query --sql` | Unsupported (fails closed) | Read-only single-stmt (row + time cap) | Unsupported (fails closed) | Unsupported (fails closed) | Unsupported (fails closed) |
| `open` (GPU `VList` GUI) | Full virtualized grid | Full + table switcher | Full + column paging | Metadata / stats / filter-sum view + v1.1 banner | Error view (v1.1 notice) |

## Problem Statement

Developers and coding agents routinely need to inspect, sample, compute stats over, and filter large local CSV, TSV, SQLite, Arrow/Feather v2, and Parquet files. Today that requires either launching heavy Electron/JVM GUIs that freeze or consume gigabytes of RAM, or assembling ad-hoc Python/DuckDB scripts. Coding agents lack a zero-setup, zero-credential, read-only local MCP server that enforces directory boundaries, query time/row budgets, and payload limits in a single native binary.

## Solution

BloodTable is a single cross-platform (macOS + Linux) native binary written in Blood `0.0.25` (~7 MB release binary, zero TLS/network/Keychain linkage) providing:

1. **Unified Local Data Engine** over `pkg/csv`, `pkg/bsqlite`, `pkg/arrow`, and `pkg/parquet` with magic-byte format detection, nofollow bounded reads, SQLite sidecar validation, aggregate Safety Budget enforcement, Root Scope confinement, and fail-closed typed errors.
2. **Headless CLI** (`bloodtable info | head | stats | query | open | mcp | bench-ui`) emitting deterministic table, TSV, or JSON output with strict exit codes.
3. **Read-only MCP Stdio Server** (`bloodtable mcp`) built on `pkg/mcp` + `pkg/mcp/stdio`, supporting both Handshake `2025-11-25` and Modern stateless `2026-07-28`, exposing 4 bounded read-only tools (`inspect_dataset`, `sample_rows`, `column_stats`, `query_dataset`) with a 1-slot CSV index cache.
4. **Native GPU `VList` Viewer** (`bloodtable open <file>`) built on `pkg/ui` + `pkg/ui.app` (`ui.VList` + sticky header row, column paging, filter input, table switcher for SQLite, row/cell inspector bar, keyboard navigation, and Parquet summary/stats view).

## User Stories

1. As a developer, I want to run `bloodtable info <file>` on any local CSV, TSV, SQLite, Arrow/Feather v2, or flat Parquet file, so that I immediately see format, row/column counts, table/batch/row-group structure, and Schema.
2. As a developer, I want `bloodtable head <file> --offset N --limit M --columns a,b`, so that I can inspect any bounded Row Slice quickly.
3. As a developer, I want `bloodtable stats <file> [--column name]`, so that I get exact row count, null count, min/max, and numeric sums — with late non-numeric/overflow/NaN CSV cells handled accurately.
4. As a developer, I want `bloodtable query <file> --where "col op val" [--sum col]`, so that I can filter CSV, Arrow/Feather v2, SQLite, and Parquet (integer `filter_sum`) from the terminal.
5. As a developer, I want `bloodtable query <file.sqlite> --sql "SELECT ..."`, so that I can run bounded, read-only SQL queries against local SQLite and WAL databases without risking mutation or hangs.
6. As a developer, I want `bloodtable query --sql` to enforce engine-level read-only opening, single-statement preparation, a row cap, and a wall-time deadline, while still allowing valid expressions like `SELECT 'drop'`.
7. As a developer, I want `--format json|tsv|table` on CLI inspection commands, so that output composes cleanly in pipelines and agent workflows.
8. As a developer, I want `bloodtable open <file>` to open a native GPU window with a pinned header row, alternating rows, row-number gutter, and virtualized scrolling over hundreds of thousands of rows.
9. As a developer inspecting wide datasets, I want horizontal column paging (`←`/`→` or prev/next controls) in the GUI.
10. As a developer inspecting a SQLite database in the GUI, I want a Table Target switcher for tables and views.
11. As a developer inspecting a Parquet file in the GUI, I want Schema, row-group counts, column stats, and predicate-pruned integer sums with an honest notice that row-page browsing arrives in v1.1.
12. As a developer, I want a filter input and row/cell detail bar in the GUI to locate matching rows and inspect truncated cells.
13. As a developer, I want keyboard navigation (`Up`/`Down`/`PageUp`/`PageDown`/`Home`/`End`/`Left`/`Right`/`/`/`Esc`) in the GUI.
14. As a coding agent, I want `bloodtable mcp --root <dir>` speaking newline-delimited JSON-RPC over stdio (supporting both `2025-11-25` and `2026-07-28`) with a 1-slot CSV index cache for fast repeated queries.
15. As a security-conscious operator, I want MCP file access confined strictly to resolved `--root` directories with default no-follow reads and SQLite sidecar symlink rejection.
16. As a security-conscious operator, I want corrupt, truncated, oversized, or unsupported files to fail closed with non-zero CLI exit codes and `isError: true` MCP responses.
17. As a security-conscious operator, I want zero network, zero TLS, zero Keychain/`Security.framework`, and zero subprocess execution capabilities in `package.blood`.
18. As a developer evaluating performance claims, I want `bloodtable bench-ui <csv> [--frames N]` and `scripts/bench.sh` to measure cold start to first `.Draw`, `.Draw` render latency, non-vsynced scroll-tick rate, Retina scale, and peak RSS.

## Implementation Decisions

### Module Architecture
- `src/engine/types.blood`: `DatasetFormat`, `SafetyBudget`, `RootScope`, `ErrorKind`, `BloodTableError`, `ColumnInfo`, `TableSummary`, `DatasetInfo`, `RowSlice`, `ColumnStats`, `QueryOp`, `QueryPredicate`, `QueryResult`, `I128Text`.
- `src/engine/safety.blood`: Root Scope resolution (`std.path.resolve`, `std.path.is_under_in`), mandatory nofollow regular-file bounded reads (`std.sys.Fs.read_regular_bounded_nofollow`), SQLite sidecar (`-wal`/`-shm`/`-journal`) `lstat` symlink/non-regular check, leading-token SQL defense-in-depth guard, safe UTF-8 truncation (`floor_char_boundary`), numeric parsing helpers.
- `src/engine/detect.blood`: Magic-byte detection (`SQLite format 3\0`, `PAR1`, `ARROW1\0\0`, stream continuation `0xFFFFFFFF`) with extension fallback (`.csv`, `.tsv`, `.tab`, `.sqlite`, `.sqlite3`, `.db`, `.feather`, `.arrow`, `.ipc`, `.parquet`, `.pq`). Corrupt files matching a structured extension MUST route to their strict decoder and fail closed (never fall back to CSV).
- `src/engine/csv_engine.blood`: Quote-aware sparse offset index (`stride = 1024`) via `csv.index_rows_prefix` / `csv.Cursor`, cached `CsvDataset` handle for reuse (GUI + 1-slot MCP cache), bounded Row Slice decoding with `csv.OwnedRecord`, exact full-column `column_stats` (late-type-change safe with exact `parquet.I128` sum for integers), and structured predicate filtering using `std.SecureMap` for column-name lookup.
- `src/engine/sqlite_engine.blood`: Read-only `bsqlite.Database.open_with_key` (`std.crypto.SipKey.random()?`), sidecar validation, `sqlite_schema` table/view discovery, safe double-quote identifier escaping (`"` → `""`), `bsqlite.Database.prepare` + `Statement.step` with hard row cap and `max_sql_time_ms` deadline + `Statement.cancel`/`finish`, and exact SQL column stats.
- `src/engine/arrow_engine.blood`: `arrow.FileReader.with_options` (Feather v2) + `arrow.StreamReader.with_options` with `IpcReadOptions`, lazy batch slicing across batches, cell formatting across primitive/boolean/binary/UTF-8/temporal/decimal128/dictionary/nested summaries, exact column stats, and predicate filtering.
- `src/engine/parquet_engine.blood`: `parquet.read_metadata_slice`, flat Schema + row-group metadata, exact `stats_column_slice`, `sum_column_slice`, and row-group-pruned `filter_sum_slice`; crisp v1.1 `Unsupported` messages on nested schemas, unsupported column types/encodings, and row-slice requests.
- `src/engine/dataset.blood`: Unified facade dispatching `inspect_dataset`, `sample_rows`, `column_stats`, and `query_dataset` (accepting optional `CsvCache`).
- `src/cli/`: `args.blood`, `format.blood` (JSON/TSV/table with strict JSON escaping & truncation), `commands.blood`.
- `src/mcp/`: `server.blood` (`pkg/mcp` + `pkg/mcp/stdio`, `--root` default CWD / repeatable / `--allow-any-path`, 1-slot CSV cache, 512 KiB response cap), `handlers.blood` (`@std.Json(deny_unknown_fields)` tool args).
- `src/gui/`: `state.blood`, `draw.blood` (hoisted styles outside `v.list` loop, `ui.VList` + sticky header), `update.blood`, `bench.blood` (real `.Draw` latency + scroll-tick rate + Retina scale), `app.blood` (`ui.app.Runner`).
- `src/main.blood`: Minimal capability-rooted entrypoint (`provide { ui.WindowHost }`).

### Exit Codes
- `0`: success
- `1`: dataset / IO / query / security / budget error
- `2`: usage / invalid CLI argument / window open failure

## Testing Decisions

Pre-agreed public seams:
1. **Engine seam (`src/engine/*_tests.blood`):** Format detection, symlink escape rejection (incl. SQLite `-wal` symlink), nofollow regular read, Safety Budget bounds, CSV quoted-newline sparse indexing + late-type-change stats (int → text/overflow/NaN), SQLite read-only + `SELECT 'drop'` allowed + `INSERT`/`ATTACH`/multi-stmt rejected + row/time cap, Arrow IPC File + Stream slicing & stats, Parquet flat stats/sum/filter-sum + nested fail-closed.
2. **CLI seam:** Compiled `--release` binary run against real PyArrow/SQLite/CSV fixtures (positive + negative controls).
3. **MCP stdio seam:** Real Python JSON-RPC consumer testing `2025-11-25` and `2026-07-28`, unknown fields rejected, symlink escape rejected, corrupt file `isError: true`, response-size cap, and repeated CSV cache consistency.
4. **Headless GUI seam (`src/gui/*_tests.blood`):** `ui.Scene.open` + `ui.FakeShell` + `ui.OutlineText` covering `VList` windowing, sticky header, column paging, SQLite table switcher, filter submission, keyboard nav, and Parquet v1.1 notice — paired with real visible Retina `bench-ui` run.

## Out of Scope (v1)

- General nested/repeated Parquet row-page decoding (v1.1; owner sign-off item).
- Writing, editing, or mutating any dataset file.
- Network protocols, remote URLs, TLS, cloud credentials, or Keychain/`ui.desktop`.
- External GitHub push, Homebrew cask, or Developer ID notarization (owner handoff).
- Streaming >512 MiB files without loading into memory (v1.1 enhancement).
- Linux runtime/Wayland smoke test (not executed on macOS arm64 host).
- Full SQL engine over CSV/Arrow/Parquet.

## Measured Spike Summary (2026-12-28, macOS arm64)

Verified on `blood 0.0.25 (store vintage #e480e909)`, `--release` spike binary **6.9 MB**, `otool -L` clean (zero `Security.framework`/TLS/network), `codesign --force --options runtime --sign -` PASS (`flags=0x10002(adhoc,runtime)`):
- **Parquet 1M rows (4 RGs × 250k):** Snappy (7.42 MB) metadata 0.48 ms, `stats(price)` 1.74 ms, `sum(id)` 6.86 ms, `filter_sum(region==5, id)` 1.41 ms; ZSTD (3.38 MB) metadata 0.06 ms, `stats(price)` 2.96 ms, `sum(id)` 9.45 ms, `filter_sum(region==5, id)` 2.14 ms; nested schema fails closed with `Error.UnsupportedSchema`.
- **CSV 500k rows × 8 cols (22.43 MB):** CLI info 13.49 ms; visible Retina `2.0x` `VList` (`1280×800`, 179 ticks, non-vsynced `cmds.after(1ms)`): sparse index 3.57–5.58 ms, cold start 808.8 ms (cold) / 97.1 ms (warm), tick latency avg 10.26 ms (cold, 153.2 MB max RSS) / 3.61 ms (warm).
- **Arrow Feather v2 500k rows:** ZSTD (3.29 MB) info 8.15 ms; uncompressed (20.13 MB) info 12.17 ms.
- **SQLite 200k rows (8.54 MB):** CLI info 31.38 ms; WAL fixture info 1.56 ms.
- **MCP stdio:** 10/10 legacy (`2025-11-25`) + modern (`2026-07-28`) assertions passed including corrupt file and symlink escape rejections.
