# Bounded verification after the eight counterexamples

On 2026-12-28, EveryState 0.4.14 and TLA-ts 0.0.24 reproduced all eight named violations (exit 12) and all four passing controls (exit 0) in the [original models](verification.md). Each checker then exhausted **1,172 distinct states across five revised models**, with all 16 invariants passing. Each run exited 0 with an empty queue. The two checkers explored the same models, so their state counts are reported once.

| Model | Invariants | Generated | Distinct | Depth | Corresponding decision in Blood |
|---|---:|---:|---:|---:|---|
| [Requests](models/Requests.tla) | 4 | 165 | 117 | 3 | [CLI option validation](../src/cli/args.blood) and [SQL mode guard](../src/engine/safety.blood) distinguish rejected calls from accepted structured filters. |
| [Unsigned](models/Unsigned.tla) | 2 | 1,080 | 864 | 4 | [Arrow](../src/engine/arrow_engine.blood) must compare unsigned data without signed narrowing and retain carries in the sum. |
| [Grid](models/Grid.tla) | 4 | 652 | 136 | 3 | [Page fetch and commit](../src/gui/state.blood) and [selection](../src/gui/update.blood) separate loaded rows from the logical count. |
| [Bench](models/Bench.tla) | 3 | 35 | 19 | 5 | [Benchmark](../src/gui/bench.blood) rejects empty input and counts only populated draws. |
| [Reuse](models/Reuse.tla) | 3 | 57 | 36 | 4 | [CSV session cache](../src/engine/dataset.blood) must invalidate on changed metadata and avoid hits when identity or change time is unavailable. |

## How to falsify the result

For each row below I changed just one rule in a disposable copy, checking the listed property alone. Both checkers exited 12 and identified that property.

| Change | Witness | Violated property |
|---|---|---|
| Let head accept a predicate | Request filtered head → accept | HeadHonorsFilter |
| Skip the SQL guard | Request SQL with a structured option → accept | SqlHonorsFilter |
| Drop numbers above signed maximum | Compare unsigned 8 with 2 → no match | GreaterThanTwo |
| Lose the carry | Add 0, 2 and 15 → get 1 in place of 17 | ExactTotal |
| Cap initial count at 1,000 | Load 1,001 rows → End selects index 999 | EndReachesLast |
| Search the loaded page only | Load 1,001 rows → filter for ID 1,001 → zero matches | FilterReachesLast |
| Count a draw with no visible rows | Open one row → count an empty scene → report success | SuccessHasData |
| Allow a completed rewrite that preserves every usable key field | Read 1 → replace contents with 2 → hit the old entry → return 1 | FreshRead |

**Cache limit.** The last witness is a real limit of a metadata-only design. Add `Original` to the `Changes` set in a scratch copy of Reuse to reproduce it. The passing model assumes each completed change either alters a key field or leaves the key unusable. It includes in-place edits with a changed ctime, replacement with a new file ID, changed length or mtime, and missing identity or ctime. A filesystem whose timestamps are too coarse to distinguish successive writes can defeat this assumption. The witness is conditional. The original binary replay preserved mtime and size only.

## Scope of the evidence

These finite, handwritten TLA+ models describe contracts. BloodTable contains no TypeScript application source. Neither checker runs Blood, inspects rendered frames or proves the implementation equivalent to these transitions.

- Requests enumerates all subsets of four structured options across head, query and SQL. Returned IDs abstract away projection and aggregates. Invalid argument strings and protocol error encoding need consumer tests.
- Unsigned models every ordered triple drawn from 0, 2, 7, 8, 15 and null. A four-bit limb places the signed boundary at 8 and forces carries. The accumulator starts at zero even for an all-null input. Output formatting, null-only sum policy, decoder behavior and actual 64-bit limits require [real IPC fixtures](../scripts/verify_formats.py).
- Grid uses known sizes 0, 1, 127, 128, 129, 1,000 and 1,001 with capacities 1 and 128. It covers End, a last-row filter on sequential IDs, an empty match, an invalid edit and clearing. Invalid edits leave committed data unchanged by construction. Unknown counts, wheel motion and live file changes are outside this model.
- Bench explores one or two requested draws, an empty or populated source, visible and empty draws, and a reduced idle limit of two ticks. No claim of progress without timer delivery, display visibility or refresh rate follows.
- Reuse covers two successful serial reads of the same path and format. It excludes concurrent mutation during indexing, I/O failures and path resolution.

## Repeat on macOS

From the repository root with EveryState on PATH, use a new disposable directory. The run used Node 26.15.0 and npm 11.21.3. The exact npm pin matters because an unversioned `tla` can resolve to an unrelated package.

```sh
(
  set -eu
  root=$PWD
  mkdir -p .scratch
  cd "$(mktemp -d "$root/.scratch/modelcheck.XXXXXX")"
  npm install --prefix "$PWD" --cache "$PWD/cache" --no-save --no-package-lock \
    --ignore-scripts --no-audit --no-fund tla@0.0.24
  node -e 'if (require("./node_modules/tla/package.json").repository.url !== "git+https://github.com/aidenybai/tla-ts.git") process.exit(1)'
  export TMPDIR="$PWD" HOME="$PWD" NO_COLOR=1
  profile="(version 1) (allow default) (deny network*) (deny file-write*) (allow file-write* (subpath \"$PWD\"))"
  for m in "$root"/plans/models/*.tla; do
    sandbox-exec -p "$profile" everystate -workers 1 -json "$m"
    sandbox-exec -p "$profile" "$PWD/node_modules/.bin/tla" "$m" > "$(basename "$m").log"
    grep 'distinct states found' "$(basename "$m").log"
  done
  printf 'Disposable directory: %s\n' "$PWD"
)
```

Each module has an adjacent `.cfg` with the initial state, transition relation and all checked invariants. Require successful exits and the counts above. Dispose of the printed scratch directory after inspecting the logs.
