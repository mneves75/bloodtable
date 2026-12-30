# Changelog

All notable changes to BloodTable are documented in this file.

## [Unreleased]

- Migrated toolchain and locked packages (`20` dependencies) from Blood `0.0.25` to `0.0.27` (`#fcb6d629`, store vintage `#b6a0044a`) on branch `feat/blood-0.0.27`: added required `.Random` capability to `bsqlite` in `package.blood` and replaced removed `arrow.UInt64Builder`/`Int64Builder` test constructors with `arrow.PrimitiveBuilder.with_capacity<u64|i64>` in `src/engine/arrow_tests.blood`. Verified locked on macOS 27.3.1 arm64: `blood check --frozen` ok, `blood lint --frozen` exit `0` (`1` advice: `large_copy_struct` on `SafetyBudget`), `26/26` native Blood tests passing, hardened-runtime release binary (`7,776,391 B`) built and signed, and `python3 scripts/verify.py` passing CLI, CSV/TSV, and MCP (`2025-11-25` and `2026-07-28`). `verify_formats.py` (requires PyArrow 27), GUI Retina benchmark, and Linux build were not re-run.

## [0.2.1] - 2026-12-29

- Escape terminal control sequences on `open` and `bench-ui` stderr errors (`F-01`).
- Sanitize `table_name` in TSV `info` output and names/extrema in `table` output against raw newlines/tabs (`F-02`).
- Escape DEL (`0x7F`) and UTF-8 C1 controls (`U+0080`–`U+009F`) in JSON output while preserving exact decoded values (`N-01`).
- Handle Arrow `Null` columns in O(1) inside `IpcCursor.stats` and `IpcCursor.query` so tiny crafted files with huge Null-column lengths cannot stall processing (`N-02`).

## [0.2.0] - 2026-12-28

- CLI options now fail explicitly on commands that cannot honor them. SQL is exclusive with structured query options in both CLI and MCP.
- CSV and TSV use one scan for column statistics, bounded reads sized to the open file, indexed unfiltered queries and stronger cache invalidation across rewrites.
- Arrow IPC files and streams release decoded batches as they advance. UInt64 predicates, extrema and wide sums preserve the full unsigned range.
- SQLite groups aggregate expressions, shares one bounded statement reader and preserves metadata and count errors.
- The native grid loads pages beyond row 1,000, applies filters across the dataset, adapts column widths and computes stats on demand. Flat Parquet supports filtered integer sums in the viewer.
- The benchmark requires CSV or TSV data, rejects empty datasets and counts populated draws. Consumer regression checks and bounded TLA+ models accompany the release.
- The viewer projects columns by position, so repeated headers no longer stall wheel scrolling. Completed SQLite aggregates are retained even if a single blocking step outlasts the streaming deadline.
- Table and TSV output neutralize terminal controls. Parquet statistics share one metadata read and cap text extrema at UTF-8 boundaries.

## [0.1.0] - 2026-12-28

Initial public release of BloodTable, built with Blood `0.0.25` (`store vintage #e480e909`).

### Added
- **Local-only data engine** (`caps: [.Fs, .Stdio, .Env, .Clock, .Random]`, zero network, zero TLS, zero credentials):
  - **CSV / TSV:** sparse-indexed `info`, `head`, exact column `stats`, and filtered `query --where`.
  - **SQLite (incl. WAL):** read-only single-statement `info`, `head`, exact `stats`, `query --where`, and bounded `query --sql` with column (`256`), byte (`4 MiB` CLI / `512 KiB` MCP), file (`256 MiB` default / `512 MiB` ceiling), and step-boundary time (`5000 ms`) limits. Views are never auto-selected or auto-counted.
  - **Arrow IPC / Feather v2:** File and Stream `info`, lazy `head`, exact `stats`, and `query --where`.
  - **Parquet (flat schemas):** fast `info`, exact column `stats`/`sum`, and row-group-pruned integer `filter_sum`. Nested schemas and row-page browsing fail closed cleanly (`v1.1`).
- **Unified CLI:** `info`, `head`, `stats`, `query`, and `open` with structured output formats.
- **Dual-era read-only MCP stdio server** (`2025-11-25` + `2026-07-28`): root-confined (`--root`) tools `inspect_dataset`, `sample_rows`, `column_stats`, and `query_dataset` with `512 KiB` response cap and 1-slot CSV index cache.
- **Native GPU `VList` GUI (`open`):** virtualized table grid for CSV, SQLite (with table switcher), and Arrow/Feather; Parquet summary/stats view with explicit `v1.1` banner.

### Security & Verification
- `mneves-security`: `PASS` on `770fab2` (plus unified root-scope denial message in `3f8ffa1`).
- `mneves-verify` r2 (independent source-blind verification on `770fab2`): Criteria 1–4 `PASS`; Criterion 5 (GUI Retina) verified outside sandbox on macOS arm64 Retina `2.0x`.
- Hardened-runtime signed native macOS arm64 binary (`7.4 MB`).

### Known Limits
- General nested Parquet row-page decoding is deferred to `v1.1`.
- Linux build and Wayland/X11+wgpu runtime smoke tests have not been executed on macOS.
