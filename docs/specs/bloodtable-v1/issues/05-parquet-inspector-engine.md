# 05: Parquet Flat Inspector and Filter-Sum Engine

**What to build:** Read-only Apache Parquet flat-schema metadata, row-group summary, exact column stats, exact integer sum, and row-group-pruned integer `filter_sum` wrapper over `pkg/parquet`, failing closed with crisp v1.1 messages on nested schemas, unsupported encodings/types, and row-slice requests.

**Blocked by:** 01: Safety, Root Confinement, and Format Detection

**Status:** ready-for-agent

- [ ] `inspect_dataset` returns row count, leaf column schema, physical/repetition types, and row-group count/sizes for flat Parquet files (Snappy, ZSTD, GZIP, uncompressed).
- [ ] `column_stats` delegates to `stats_column_slice` (plus `sum_column_slice` for `INT32`/`INT64`), formatting exact `I128` sums.
- [ ] `query_dataset` supports `--where` + `--sum` via `filter_sum_slice` with row-group min/max pruning.
- [ ] `sample_rows`, non-integer `query --where` without `--sum`, and nested schemas fail closed with typed errors explaining v1 flat-stats scope and v1.1 row-page decoding roadmap.
- [ ] Tests verify Snappy/ZSTD metadata/stats/filter-sum and corrupt/nested negative controls.
