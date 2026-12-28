# Preserve behavior during simplification

Priority P1 · tests and maintenance · medium effort and risk · planned at `8ced2b9` on 2026-12-28. Characterize each path before its corresponding change. Repeat the full native gate at the end.

## Fixed point

`git rev-list --count HEAD` returned 12. The reachable post-feature fixes are `5b2998f`, `770fab2` and the denial-message change in `3f8ffa1`. Use `git show <commit> -- src` to verify the history when implementing. This is a mapping of regression families to property checks. No generated test was added. Never claim historical coverage from a passing example suite.

| Historical source | Property to exercise at public boundaries | Countercheck |
|---|---|---|
| 5b2998f CSV and Arrow | Row permutation preserves integer sums, nulls and extrema. Oversized integer plus float remains text in either order. Quoted literals keep leading zeroes. A non-numeric or empty cell fails numeric predicates. | Include both valid and late text, NaN and oversized values, numeric and quoted strings. Compare records and totals with independent parsing. |
| 5b2998f paging and projection | Concatenating bounded pages reproduces whole rows in order for offsets on both sides of 1,024. Projection by ordinal preserves duplicate headers. | Quoted line breaks, escaped quotes, short rows and offsets beyond the end. Check malformed input cannot return a plausible empty page. |
| 5b2998f CLI, MCP, TSV | Unsupported flags, ranges or commands produce explicit errors. TSV query metadata agrees with JSON. The two protocol versions agree on tool results. | Pair each rejection with a neighboring valid input. Capture complete frames, including escapes. |
| 5b2998f GUI | Navigation clamps, selection survives invalid edits, filter clearing restores the base count and drawing never turns an incomplete benchmark into success. | Use empty, one-row, deep-page and failed-switch cases. Verify populated windows separately from message counts. |
| 770fab2 numeric cases | Decimal128 output preserves sign, scale and zero. Out-of-range signed CSV literal cannot spuriously equal the largest i64. | Compare decimal strings with exact decimal arithmetic. Include opposite signs and negative scales. |
| 770fab2 SQLite | Numeric and row budgets are cumulative, the target is read-only and selecting a view requires explicit intent. | Use controlled local fixtures on both sides of declared limits. Compare the source contents before and after. Include a normal table and a view-only database. |
| 770fab2 and 3f8ffa1 file boundaries | Authorized regular files read successfully. Denied paths yield the same public denial independent of existence. | Use only disposable fixtures within an isolated test root and an adjacent fixture directory. Check the genuine filesystem as well as the in-memory provider. |

## Guardrails for implementation

- `cccc --no-cache --min 0 src` had no matches. `cccc --lang blood src` reported unsupported. Never route Blood through an unrelated grammar or assign a zero score. Apply the requested threshold only to actual scores. Until a supported measurement exists, avoid adding isolated function tests. Prefer real CLI/MCP scenario checks on these end-to-end behaviors with seeded data and explicit work counts. Keep the original examples until equivalent coverage is demonstrated.
- Eighteen current tests cover distinct assertions. `src/engine/safety_tests.blood:59–90` uses MemFs and accepts an error for the tiny budget. It cannot alone establish the reason or real filesystem behavior. Pair it with a valid regular file and the precise typed budget error. `src/gui/gui_tests.blood` uses a three-row CSV. `src/engine/arrow_tests.blood` uses a single signed batch. Both should stay until a demonstrated replacement exists. No redundant test was established, so remove none.
- Use `BLOOD_NO_VERDICT_CACHE=1 blood test --frozen --read-only-store --engine native`. Require 18 or more executed cases, zero refusals, zero failures and no missing existing behavior. VM-only refused three host cases. Keep speed comparisons matched for cache state, actual test count and build profile. Measure compiler time separately. There is no current Actions workflow to accelerate.
- Resolve 13 baseline warnings at their causes. Relevant locations include `src/gui/state.blood:88`, `src/engine/csv_engine.blood:180,255`, `src/engine/sqlite_engine.blood:107–146,393–394`, `src/main.blood:5` and `src/engine/safety_tests.blood:64`. Make optional parsing explicit, propagate unexpected failures and avoid interpreting errors as valid zeroes. Check test-only `CsvDataset.open_bytes` callers before changing visibility.
- The engine and transport must be deterministic. No inference call or model runtime was found. Keep parsing, arithmetic, limits, path selection and protocol decisions in code. A caller may propose a query, but BloodTable must validate and execute it locally. An embedded generative replacement would change output reproducibility, capability needs and latency without evidence of a benefit.

Run [verification and delivery](README.md#verification-and-delivery) before changing release state. No destructive pruning for a line-count target. Record coverage lost and gained in any subsequent pruning review.
