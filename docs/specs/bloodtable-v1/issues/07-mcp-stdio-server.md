# 07: Read-Only MCP Stdio Server

**What to build:** `bloodtable mcp` server built on `pkg/mcp` + `pkg/mcp/stdio` supporting both Handshake `2025-11-25` and Modern stateless `2026-07-28`, enforcing repeatable `--root` (default CWD) or `--allow-any-path`, `@std.Json(deny_unknown_fields)` schemas, a 1-slot `(resolved_path, len, modified_ns)` CSV index cache, a 512 KiB response cap, and 4 read-only tools (`inspect_dataset`, `sample_rows`, `column_stats`, `query_dataset`).

**Blocked by:** 02, 03, 04, 05

**Status:** ready-for-agent

- [ ] Exposes `inspect_dataset`, `sample_rows`, `column_stats`, and `query_dataset` with strict `additionalProperties: false` and `@std.Json(deny_unknown_fields)`.
- [ ] Rejects `..` traversals, symlinks targeting outside `--root`, SQLite sidecar symlinks, unknown fields, and corrupt files with `isError: true`.
- [ ] Enforces `max_mcp_message_bytes = 4 MiB`, `max_rows_mcp = 200`, `max_mcp_response_bytes = 512 KiB`.
- [ ] Reuses the 1-slot cached `CsvDataset` when `(resolved_path, len, modified_ns)` matches, invalidating cleanly on file change.
- [ ] Verified through an independent Python consumer speaking both `2025-11-25` and `2026-07-28`.
