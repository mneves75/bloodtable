# 02: CSV/TSV Sparse-Indexed Engine

**What to build:** Quote-aware CSV/TSV dataset reader with a sparse byte-offset index (`stride = 1024`) built via `pkg/csv`, bounded `RowSlice` paging, reusable `CsvDataset` handle (for GUI and MCP 1-slot cache), exact full-column `column_stats` handling late type changes, and structured predicate filtering using `std.SecureMap`.

**Blocked by:** 01: Safety, Root Confinement, and Format Detection

**Status:** ready-for-agent

- [ ] Correctly counts and pages CSV and TSV files including BOM stripping, CRLF/LF, and quoted fields with embedded newlines.
- [ ] `sample_rows(offset, limit)` decodes only the requested bounded window and truncates formatted cells to `max_cell_bytes`.
- [ ] `column_stats` scans the entire column (no sampled guess): computes exact count, nulls, lexical min/max, exact `I128` sum if all non-null values fit `i64`, finite `f64` min/max/sum if all non-null values are finite floats, and cleanly downgrades to `text` on any late non-numeric, overflow, or `NaN`/`Inf` cell.
- [ ] `query_dataset` supports `eq`/`ne`/`lt`/`le`/`gt`/`ge` predicates (plus optional `--sum`) with `std.SecureMap` column lookup and bounded returned rows.
- [ ] Tests verify quoted newlines, late-type-change (1000 ints + row 1001 text/overflow/NaN), and missing-column/malformed-input failures.
