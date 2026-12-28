# BloodTable Agent Guidelines

BloodTable is a cross-platform (macOS + Linux) local data engine, CLI, MCP stdio server, and native GPU `VList` viewer written in Blood (`0.0.25`).

## Non-Negotiable Invariants

- **100% local-file-only in v1:** zero network, zero TLS, zero credentials/accounts. `package.blood` `caps` must NOT include `.Net`, `.Process`, or `.Db`, and must NOT depend on `ui.desktop` (avoids linking `Security.framework`/Keychain).
- **Blood `0.0.25` toolchain:** ensure `export PATH="$HOME/.blood/bin:$PATH"`.
- **Untrusted input safety:** use `std.SecureMap` for untrusted keys, enforce `SafetyBudget` limits on reads/allocations/responses, reject symlink escapes outside `--root`, and fail closed with typed errors on malformed/corrupt inputs.
- **No fabricated metrics:** benchmark numbers in `README.md` must come from measured runs on a visible Retina window (never headless/hidden estimates).
- **No `/* */` comments** in `.blood` files; use `//` or `///`.
- **Local-only boundary:** do not create external GitHub repos, push externally, publish Homebrew taps, or run `htmlgate public` without owner approval.

## Build, Check, Test, and Lint

```sh
export PATH="$HOME/.blood/bin:$PATH"
blood check --frozen
blood lint --frozen
agent-test-lock --lane blood -- blood test --frozen --engine native
blood build --release --frozen bloodtable.main -o out/bloodtable
python3 scripts/verify.py out/bloodtable
# Optional test dependency for IPC and SQLite cross-checks
python3 scripts/verify_formats.py out/bloodtable
```

The format cross-check uses PyArrow 27. The core checks need only Python 3 and its standard library. Run the native checks without the lock wrapper where `agent-test-lock` is unavailable. Re-run the [bounded state checks](plans/recheck.md) when changing query modes, numeric domains, cache behavior, navigation or benchmark conditions. Replay the failing and passing cases against the real binary. Models alone cannot establish the behavior of Blood code.

Local hardened-runtime check for a development build (release archives require Developer ID signing and notarization)

```sh
codesign --force --options runtime --sign - out/bloodtable
codesign --verify --deep --strict --verbose=2 out/bloodtable
```

## Agent skills

- **Issue tracker:** local Markdown files in `docs/specs/<feature>/issues/<NN>-<slug>.md` — see [docs/agents/issue-tracker.md](docs/agents/issue-tracker.md).
- **Domain glossary:** see [docs/agents/domain.md](docs/agents/domain.md) and [GLOSSARY.md](GLOSSARY.md).
- **Workflow:** `Feature — new behavior`, sized `to-spec` → `to-tickets` → `implement` with `tdd` at public seams on a working branch.
- **Commits:** Conventional Commits, no `Co-Authored-By`.
