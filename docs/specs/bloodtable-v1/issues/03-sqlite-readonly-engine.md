# 03: Read-Only Bounded SQLite Engine

**What to build:** Read-only SQLite 3 (including WAL) inspection and query engine using `bsqlite.Database.open_with_key` with a random `SipKey`, sidecar symlink verification, `sqlite_schema` table/view discovery, safe identifier quoting, `Statement.step` paging with hard row and wall-time budgets, and exact SQL column stats.

**Blocked by:** 01: Safety, Root Confinement, and Format Detection

**Status:** ready-for-agent

- [ ] Opens databases exclusively read-only via `bsqlite.Database.open_with_key` with `std.crypto.SipKey.random()`; refuses symlinks on main DB or `-wal`/`-shm`/`-journal` sidecars.
- [ ] Lists tables first and views second from `sqlite_schema`, quoting identifiers safely (`"` → `""`).
- [ ] `sample_rows` and `query_dataset --sql` use `Database.prepare` (single statement) + `Statement.step` enforcing hard row cap (`limit + 1`) and `max_sql_time_ms` deadline, always calling `Statement.cancel` / `Statement.finish`.
- [ ] Allows `SELECT 'drop'` and columns named `update`; rejects `INSERT`/`UPDATE`/`DELETE`/`DROP`/`ATTACH`/`DETACH`/multi-statement `;` and verifies source DB file remains unchanged.
- [ ] Corrupt SQLite files fail closed with typed errors; tests cover WAL, views, quoting, negative SQL controls, and row/time bounds.
