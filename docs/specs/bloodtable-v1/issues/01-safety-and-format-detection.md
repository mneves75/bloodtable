# 01: Safety, Root Confinement, and Format Detection

**What to build:** Shared domain types, SafetyBudget defaults/bounds, root-confined path validation with mandatory no-follow bounded reads and SQLite sidecar symlink rejection, leading-token SQL defense-in-depth check, UTF-8 truncation, and magic-byte dataset format detection that never masks corrupt structured files as CSV.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] `RootScope` resolves allowed roots and target paths via `std.path.resolve` + `std.path.is_under_in`, rejecting escapes and relative `..` traversals.
- [ ] Flat-file reads use `std.sys.Fs.read_regular_bounded_nofollow` by default, refusing symlinks at the final component, directories/FIFOs, and files exceeding `SafetyBudget.max_file_bytes`.
- [ ] SQLite sidecar check calls `std.sys.Fs.lstat` on existing `-wal`, `-shm`, and `-journal` siblings, rejecting symlinks or non-regular files.
- [ ] Magic-byte detection distinguishes SQLite, Parquet, Arrow IPC File, Arrow IPC Stream, and CSV/TSV fallback without silently falling back to CSV for corrupt `.parquet`, `.sqlite`, `.feather`, `.arrow`, or `.ipc` extensions.
- [ ] Leading-token SQL guard accepts `SELECT`/`WITH`/`VALUES` (skipping whitespace and `--` comments, allowing `SELECT 'drop'` or column named `update`) and rejects mutating/administrative statements and multi-statement `;` batches.
- [ ] Unit tests cover positive controls and negative controls (escape, symlink, oversized file, corrupt extension, SQL guard).
