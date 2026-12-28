# 08: Native GPU VList GUI and Honest Benchmark Driver

**What to build:** `bloodtable open <file>` native `pkg/ui` + `pkg/ui.app` viewer using `ui.VList` + `v.list` sticky headers, dark slate palette, hoisted styles outside row loops, horizontal column paging, SQLite Table Target switcher, filter input, row/cell inspector bar, keyboard navigation, and Parquet summary/stats view with v1.1 notice — plus `bloodtable bench-ui <csv> [--frames N]` reporting `.Draw` render latency, cold start to first `.Draw`, non-vsynced scroll-tick rate, and Retina scale.

**Blocked by:** 06: Unified CLI Surface

**Status:** ready-for-agent

- [ ] Depends on `ui` and `ui.app` only (never `ui.desktop` — zero `Security.framework`/Keychain linkage).
- [ ] Hoists `v.style(...)` outside `v.list` row loops and formats only visible rows `at.first..at.end`.
- [ ] Supports horizontal column paging (`←`/`→` + buttons), SQLite table/view switcher, filter input (`/` focus, `Esc` clear), row selection inspector bar, and `Up`/`Down`/`PageUp`/`PageDown`/`Home`/`End`.
- [ ] Displays flat Parquet metadata, row-group counts, column stats, and honest v1.1 row-browsing notice.
- [ ] Headless `ui.Scene.open` + `ui.FakeShell` + `ui.OutlineText` tests cover windowing, paging, table switch, filter submit, keyboard nav, and Parquet view.
- [ ] `bench-ui` reports real macOS arm64 Retina backing scale, cold start to first `.Draw`, `.Draw` latency (`min`/`med`/`p95`/`avg` ms), and non-vsynced `ticks/s` (never claiming fake FPS).
