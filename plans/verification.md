# BloodTable state transitions and bounded checks

Snapshot `8ced2b9` on 28 December 2026. These are human-written TLA+ abstractions of selected Blood paths. The repository contains no TypeScript files. The checks search the reachable states of each finite model independently. Neither checker analyzes the Blood executable. Two checkers agreeing can still miss a modeling error.

## How to falsify the findings

The two solvers returned the same result for every row. The eight failed properties represent five mechanisms. Each invariant was run separately so an earlier failure could not hide another. The count for an interrupted run includes only states reached before the first counterexample. The [raw traces](tests.json) give every variable at every step under `checks`.

| Property | Shortest trace in this model | Independent check on installed 0.1.0 |
|---|---|---|
| HeadHonorsFilter | Parse head with filter for 2 → accept → return {1,2} | CSV of IDs 1 and 2, `head --where 'id == 2'` exited 0 with both rows. Structured query returned just 2. |
| SqlHonorsFilter | Parse SQL with filter for 2 → accept → return {1,2} | CLI and MCP returned IDs 1 and 2 for `SELECT id FROM data WHERE id <= 2` plus that filter. |
| GreaterThanTwo | Scan unsigned [2, 2⁶³] → signed parse drops the second value → {} | Arrow `query --where 'id > 2'` returned zero. Integer comparison requires one. |
| ExactTotal | Scan the same two values → signed conversion fails → sum absent | Arrow `stats` reported uint64 with sum null. The integer sum is 9223372036854775810. |
| EndReachesLast | Open 1,001 rows → load 1,000 → End selects index 999 | The SQLite window displayed the 1,000 of 1,001 notice. End itself was blocked by the locked screen. |
| FilterReachesLast | Open same grid → filter for ID 1,001 → zero visible | The reducer reads only the loaded rows. CLI retrieved row 1,001 in both SQLite and Arrow. GUI interaction unverified. |
| SuccessHasData | Open zero rows → tick → draw empty grid → tick reports success | Header-only CSV with `--frames 1` exited 0 with 2 draws. Extra draws can arrive between ticks in the real app. |
| FreshRead | Read 1 → write 2 with same key → read 1 | One MCP session, same path, length and nanosecond mtime. Advancing mtime by two seconds returned 2. |

The filter properties require that a successful request honor supplied filters. Rejection with a clear error is an acceptable design. The current models contain no rejection transition because both combinations succeeded. A revision should model rejection and keep valid requests live. Grid filtering across the full dataset is a proposed product requirement derived from the promised full browser. Current UI copy explicitly labels filtering as limited. Cache freshness assumes a completed local rewrite between calls. The documented key alone does not guarantee that stronger behavior.

| Passing control | Exhausted states | Scope |
|---|---:|---|
| StructuredQuery | 18 | Filtered structured queries select 2 in a two-row dataset. |
| SelectionSafe | 16 | Selection stays in range, including an empty sentinel. |
| SuccessHasDraw | 8 | The one-draw target is met before success. |
| FirstRead | 4 | The initial cold read reflects disk. |

## State map beyond the five executable models

| Boundary | State and transitions | Required preservation and proof gap |
|---|---|---|
| Arguments and dispatch | Token list → typed command → scope → engine → formatter or typed error. | Track flag presence independently from default values. Exit 2 for invalid usage, exit 1 for data errors. No model of arbitrary strings. |
| Path and data | Scope → resolved regular file → format → budgeted reader → parsed data or typed error. | Keep descriptor checks, byte ceilings, duplicate-column ordinals and valid UTF-8 boundaries. File replacement during a read is outside this model. |
| CSV | Header → quote-aware sparse index → seek to prior checkpoint → skip → emit bounded page. Stats evolve through empty, integer, finite numeric or text. | Page concatenation must equal decoded records. Track integer overflow separately from floating parsing. Preserve column order and empty-field semantics. |
| SQLite | Open read-only → list targets → choose base table or explicit view → prepare → step → finalize or cancel → close. | Explicit views skip automatic counting. Bound rows, bytes, columns and deadlines between steps. No proof of time within a step. |
| Arrow and Parquet | Reader → schema → batches or row groups → page, fold or unsupported result. | Preserve type width, dictionary order, nulls, exact totals and late corruption detection. Check short final batches, empty groups and unsupported nesting. |
| MCP | Session setup → next event → decode one call → reply attempt → queued, cancelled or unknown → next event or EOF. Cache is empty or ready. | One reply attempt per accepted call. Delivery and cancellation belong partly to the SDK. Keep response text and serialized frame lengths separate. |
| GUI | Load → grid or summary → edit, apply, clear, scroll, switch table, inspect stats or close. | Invalid edits preserve committed results. Switching failures preserve the old table. Wheel scrolling need not move selection. Stats and display truncation must not change filter truth. |
| Benchmark | Open → schedule → draw and tick interleavings → target, incomplete or close. | Tick rate is distinct from display FPS. Liveness requires draws or an explicit timeout. |

## Reproduce the checks

Use EveryState 0.4.14 and TLA-ts 0.0.24. Verify `everystate -help` identifies the TLA+ checker and the npm package identifies `aidenybai/tla-ts`. An unversioned npm resolution on this host selected a different tool called `tla` 3.0.0. The analysis used a disposable prefix and disabled package scripts. Put each block in a file named after its module with extension `.tla`. For each property create a matching `.cfg` with three lines. For example, for Requests use the following.

```text
INIT Init
NEXT Next
INVARIANT HeadHonorsFilter
```

Run `everystate -workers 1 -json Requests.tla` and the verified local `tla Requests.tla` in a writable disposable directory. Require matching named violations with exit 12, or exit 0 with a completed search and a nonzero state count. A parse error, access error or missing tool establishes neither. Repeat with each property listed below. TLA-ts writes auxiliary trace files on a failure.

### Requests

CLI flag collection and dispatch in `src/cli/args.blood` lines 148–195 and the SQL branch in `src/engine/sqlite_engine.blood` lines 449–461. The row universe is {1,2}.

Check `HeadHonorsFilter`, `SqlHonorsFilter`, `StructuredQuery`.

```tla
---- MODULE Requests ----
EXTENDS Naturals
VARIABLES mode, filtered, phase, returned
Init == /\ mode \in {"head","query","sql"}
        /\ filtered \in BOOLEAN
        /\ phase = "parsed" /\ returned = {}
Dispatch == /\ phase = "parsed" /\ phase' = "accepted"
            /\ UNCHANGED <<mode, filtered, returned>>
Execute == /\ phase = "accepted"
           /\ returned' = IF mode = "query" /\ filtered THEN {2} ELSE {1,2}
           /\ phase' = "done" /\ UNCHANGED <<mode, filtered>>
Next == Dispatch \/ Execute \/ (phase = "done" /\ UNCHANGED <<mode,filtered,phase,returned>>)
HeadHonorsFilter == (mode = "head" /\ phase = "done" /\ filtered) => returned = {2}
SqlHonorsFilter == (mode = "sql" /\ phase = "done" /\ filtered) => returned = {2}
StructuredQuery == (mode = "query" /\ phase = "done" /\ filtered) => returned = {2}
====
```

### Unsigned

`src/engine/arrow_engine.blood` lines 102, 378–440 and 511–528 plus `src/engine/csv_engine.blood` lines 279–295. The abstraction uses ranks to avoid any checker rounding at 2⁶³. It abstracts the parser outcome, so the binary replay matters.

Check `GreaterThanTwo`, `ExactTotal`.

```tla
---- MODULE Unsigned ----
EXTENDS Naturals
VARIABLES phase, matches, total
\* Ranks 0,1,2 represent 2, 3 and 2^63. Signed parse accepts just ranks 0 and 1.
Init == /\ phase = "start" /\ matches = {} /\ total = "pending"
Scan == /\ phase = "start" /\ phase' = "done"
        /\ matches' = {x \in {0,2}: x > 0 /\ x \in {0,1}}
        /\ total' = IF {0,2} \subseteq {0,1} THEN "exact" ELSE "absent"
Next == Scan \/ (phase = "done" /\ UNCHANGED <<phase, matches, total>>)
GreaterThanTwo == phase = "done" => matches = {2}
ExactTotal == phase = "done" => total = "exact"
====
```

### Grid

`src/gui/state.blood` lines 196–261 and `src/gui/update.blood` lines 41–66 and 85–103. Four table sizes, sequential IDs and one filter value. Scroll animation and operating system events are excluded.

Check `EndReachesLast`, `FilterReachesLast`, `SelectionSafe`.

```tla
---- MODULE Grid ----
EXTENDS Naturals
VARIABLES n, shown, selected, event
Init == /\ n \in {0,1,1000,1001} /\ shown = 0 /\ selected = 0 /\ event = "new"
Load == /\ event = "new" /\ event' = "grid"
        /\ shown' = (IF n > 1000 THEN 1000 ELSE n) /\ UNCHANGED <<n,selected>>
EndKey == /\ event = "grid" /\ event' = "end"
          /\ selected' = (IF shown = 0 THEN 0 ELSE shown - 1) /\ UNCHANGED <<n,shown>>
FindLast == /\ event = "grid" /\ event' = "filtered"
            /\ shown' = IF shown >= 1001 THEN 1 ELSE 0
            /\ selected' = 0 /\ UNCHANGED n
Next == Load \/ EndKey \/ FindLast \/ (event \in {"end","filtered"} /\ UNCHANGED <<n,shown,selected,event>>)
EndReachesLast == (event = "end" /\ n > 0) => selected = n - 1
FilterReachesLast == (event = "filtered" /\ n = 1001) => shown = 1
SelectionSafe == IF shown = 0 THEN selected = 0 ELSE selected < shown
====
```

### Bench

`src/gui/bench.blood` lines 68–82 and 165–199. One permitted scheduling sequence with an available slot, target one and zero or one row. It does not model every interleaving.

Check `SuccessHasData`, `SuccessHasDraw`.

```tla
---- MODULE Bench ----
EXTENDS Naturals
VARIABLES rows, draws, populated, phase
Init == /\ rows \in {0,1} /\ draws = 0 /\ populated = 0 /\ phase = "open"
Tick == /\ phase = "open" /\ phase' = IF draws >= 1 THEN "success" ELSE "scheduled"
        /\ UNCHANGED <<rows,draws,populated>>
Draw == /\ phase = "scheduled" /\ draws' = draws + 1
        /\ populated' = IF rows > 0 THEN populated + 1 ELSE populated
        /\ phase' = "open" /\ UNCHANGED rows
Next == Tick \/ Draw \/ (phase = "success" /\ UNCHANGED <<rows,draws,populated,phase>>)
SuccessHasData == phase = "success" => populated >= 1
SuccessHasDraw == phase = "success" => draws >= 1
====
```

### Reuse

`src/engine/dataset.blood` lines 12–37 and `src/mcp/server.blood` lines 60–78. One stable key, two contents, a successful completed write and serial reads.

Check `FreshRead`, `FirstRead`.

```tla
---- MODULE Reuse ----
EXTENDS Naturals
VARIABLES disk, cached, reply, stage
Init == /\ disk = 1 /\ cached = 0 /\ reply = 0 /\ stage = "cold"
Read == /\ stage \in {"cold","changed"}
        /\ cached' = IF cached = 0 THEN disk ELSE cached
        /\ reply' = cached'
        /\ stage' = (IF stage = "cold" THEN "primed" ELSE "done") /\ UNCHANGED disk
RewriteKeepingKey == /\ stage = "primed" /\ stage' = "changed" /\ disk' = 2
                      /\ UNCHANGED <<reply,cached>>
Next == Read \/ RewriteKeepingKey \/ (stage = "done" /\ UNCHANGED <<disk,cached,reply,stage>>)
FreshRead == stage = "done" => reply = disk
FirstRead == stage = "primed" => reply = disk
====
```
