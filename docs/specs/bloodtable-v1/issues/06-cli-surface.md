# 06: Unified CLI Surface

**What to build:** Complete `bloodtable` CLI (`info`, `head`, `stats`, `query`, `open`, `mcp`, `bench-ui`, `--help`, `--version`) supporting `--table`, `--offset`, `--limit`, `--columns`, `--where`, `--sum`, `--sql`, `--root`, `--allow-any-path`, `--max-file-mb`, and `--format table|tsv|json`, with deterministic escaping, Format × Operation matrix in `--help`, and strict exit codes (`0`/`1`/`2`).

**Blocked by:** 02, 03, 04, 05

**Status:** ready-for-agent

- [ ] Parses flags strictly (rejects unknown flags, invalid numbers, `--limit` above `max_rows_cli`, `--max-file-mb` above `512`).
- [ ] Formats valid strict JSON (escaping quotes, backslashes, control bytes), TSV, and aligned plain-text tables.
- [ ] `--help` documents the Format × Operation support matrix and Parquet v1 limits clearly.
- [ ] Unit tests cover argument parsing, JSON escaping, predicate parsing, and error exit codes.
