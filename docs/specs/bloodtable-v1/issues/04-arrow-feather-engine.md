# 04: Arrow IPC / Feather v2 Engine

**What to build:** Bounded Arrow IPC File (Feather v2) and Stream reader using `arrow.FileReader.with_options` / `StreamReader.with_options` with lazy batch-sliced paging, formatting across primitive/boolean/UTF-8/binary/temporal/decimal128/dictionary/nested summaries, exact column stats, and predicate filtering.

**Blocked by:** 01: Safety, Root Confinement, and Format Detection

**Status:** ready-for-agent

- [ ] Enforces `IpcReadOptions { max_message_bytes: 64 MiB, max_decompressed_bytes: 256 MiB }`.
- [ ] Supports both Feather v2 random-access files (uncompressed, LZ4_FRAME, ZSTD) and Arrow IPC Streams.
- [ ] `sample_rows` slices only the batch(es) overlapping `(offset, limit)`.
- [ ] `column_stats` and `query_dataset --where` operate across all batches with exact counts, nulls, min/max, and numeric sums using `std.SecureMap` column lookup.
- [ ] Corrupt/truncated IPC buffers fail closed with typed `BloodTableError`.
