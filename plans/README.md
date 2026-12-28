# BloodTable performance and correctness plan

**Original plan, approved after the counterexamples were demonstrated.** Start with wrong answers, then eliminate the measured allocation and scan costs. The highest-leverage immediate workflow for a stable dataset is one MCP session for repeated pages. A local client on a two-million-row CSV returned the same 200 pages 118.76× faster than restarting the CLI per page. Peak memory did not improve. This is an existing capability of 0.1.0.

Baseline on 28 December 2026 was `8ced2b9d24123e74d4f3766281c52d245c945233`, verified at local main, live origin/main and the peeled [v0.1.0 release tag](https://github.com/mneves75/bloodtable/releases/tag/v0.1.0). The source is native Blood. The only release payload discovered was macOS arm64 plus its checksum. The baseline decisions are historical. The [release evidence](results.md) and [model recheck](recheck.md) record the implementation results.

[Progress](progress.md) · [Raw measurements and test states](tests.json) · [Model sources and traces](verification.md) · [Methods and measurements](measurements.md)

## Execution order

| Priority and scope | Impact and evidence | Effort / risk | Status |
|---|---|---|---|
| [Results and freshness](001-results.md) | Successful ignored filters, wrong Arrow uint64 results and stale CSV. Six model failures replayed including the empty benchmark below. | M / medium | Implemented and replayed |
| [Allocations and scans](002-scans.md) | Exactly 7,679,744 temporary byte vectors on 30k × 64. Arrow info reached 89.86 MiB RSS on an 8.7 MB file. | High / high | Implemented and replayed |
| [Native viewer](003-viewer.md) | Full grid advertised, SQLite and Arrow first 1,000 loaded. Empty benchmark succeeds. | High / high | Native and scene checks, locked display |
| [Regression coverage](004-regressions.md) | 18 existing cases pass, 13 lint warnings, VM refuses three host cases. | M / medium | Generated checks added |

Start each unit with the relevant behaviors from 004. Resolve 001 before changing aggregation or paging. Use 002 before taking the viewer beyond the current physical page. Isolate any benchmark-integrity fix first so the optimized path cannot benefit from measuring an empty scene.

## Standards

The baseline has 26 Blood files and 5,156 physical lines including 420 lines of tests. The count excludes the root manifest. A 50% reduction would require removing 2,578 source lines. No evidence establishes that those lines are redundant. Prioritize removal of repeated CSV scans, repeated SQLite setup and Arrow batch retention. Preserve deterministic output, budgets and typed errors. There is no product inference stack to simplify in either direction.

The compiler, all eight direct packages and 12 transitives resolve against the latest tagged [Blood 0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25). `blood pkg update --dry-run` reported unchanged. [The package guide](https://github.com/anomalyco/blood/blob/v0.0.25/docs/guide/packages.md) describes the coupling to the compiler. The app has no JS, TypeScript, HTML, React, Swift or Electron entry point. [Bun AOT](https://bun.com/docs/compiler/aot) does not compile Blood. Keep local-file semantics. [MCP stdio](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports) is the relevant transport. A reduction of local pipe traffic does not imply a network improvement.

## Spec

Use [the original v1 requirements](../docs/specs/bloodtable-v1/spec.md) for acceptance. CLI argument behavior, full table access, numeric accuracy and credible UI measurements have concrete gaps. The query and grid properties added in this plan are explicitly identified in [verification](verification.md). Keep the current boundary on general Parquet row decoding. Resolve the discrepancy between the Parquet banner and the specified GUI filtered sum. Do not silently downgrade user promises to match the implementation.

## Verification and delivery

1. Verify origin and drift against the pinned baseline before edits. Work on a fresh non-default branch after authorization. Use a separate Conventional Commit for each independently proven change. Track files explicitly. Compare each diff against the spec and standards separately.
2. Use `export PATH="$HOME/.blood/bin:$PATH"`, `blood check --frozen`, `blood lint --frozen`, `agent-test-lock -- blood test --frozen` and `blood build --release --frozen bloodtable.main -o out/bloodtable`. Require successful checks, explained coverage and no refused tests. Verify the local artifact with `codesign --force --options runtime --sign - out/bloodtable` and `codesign --verify --deep --strict --verbose=2 out/bloodtable`. Local ad-hoc verification cannot establish Developer ID notarization.
3. Run the [hillclimb](https://github.com/cursor/plugins/blob/main/pstack/skills/poteto-mode/playbooks/hillclimb.md) with a fixed oracle, a single change and a measured keep or reject decision. Preserve both adverse and favorable results. [Blood performance guidance](https://github.com/anomalyco/blood/blob/v0.0.25/docs/guide/perf.md) supports paired runs. Keep stable counts, schema, numeric semantics and safety checks. Limit retries to two failed attempts on the same defect. No external network dependency in the product. No paid or unrelated infrastructure.
4. Recheck [TLA-ts](https://tla-ts.com/llms.txt) and [EveryState](https://github.com/mattzcarey/everystate) against an updated model and executable replay. Verify the genuine file reader. Match the [Arrow columnar format](https://arrow.apache.org/docs/format/Columnar.html) and the pinned decoder. Verify scrolling and changes of data while a window is visible. Benchmark [SQLite's documented offset behavior](https://www.sqlite.org/rowvalue.html#scrolling_window_queries) against the actual embedded engine before a pagination redesign.
5. Require independent review, both MCP protocol versions, native GUI confirmation and a release gate before versioning and deployment. Synchronize `package.blood`, `src/cli/commands.blood` version and help, changelog, README and relevant owner docs. Leave `CLAUDE.md` pointing at the canonical guide. Link the PR, inspect checks, verify the merge SHA before tagging, and verify the signed release download checksum and version. No App Store target or Cloudflare staging configuration was found. No outside repository or infrastructure changes are included.

## Five-year maintenance test

Keep a small set of canonical data and answer pairs independent of the implementation. Reuse the same inputs at engine, CLI, MCP and viewer seams. A future change to the decoder, toolchain or cache should be rejected if it returns faster by truncating answers, reusing stale values, skipping invalid suffixes, or reducing the tested workload. Preserve both a failing and a valid control for every check. Retire a workaround only when a later toolchain demonstrates equivalent behavior.
