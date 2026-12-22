# mock-reaper

![mock-reaper banner](mock-reaper.jpg)

**Zero-dependency scanner for leftover mocks, stubs, and dummy data in pure Python.**  
Part of the **Reaper Suite** — fast, stdlib-only CLI guardrails for developers and AI coding agents.

## Why `mock-reaper`?
AI coding agents and fast prototypes constantly leave behind `mockUsers = [...]`, `USE_MOCK_DATA = true`, `jsonplaceholder.typicode.com`, `lorem ipsum`, and `NotImplementedError` stubs. `mock-reaper` sweeps production source files in milliseconds using only the Python standard library.

## Features
- **Zero Dependencies:** Pure Python 3.9+ standard library.
- **Test-Aware by Default:** Automatically skips `tests/`, `__tests__/`, `__mocks__/`, `fixtures/`, `*.test.*`, and `test_*.py` so legitimate test data stays quiet.
- **High-Signal Rules:** Flags fake API endpoints, mock/dummy data identifiers, `USE_MOCK_*` flags, `lorem ipsum`, placeholder emails, `NotImplementedError` stubs, and mock-related `TODO`/`FIXME` comments.
- **Inline Suppressions:** Supports `# mock-reaper: ignore` and `// mock-reaper: ignore`.
- **CI Ready:** `--strict`, `--json`, `--include-tests`, `--ignore`, and `--demo`.

## Quick Start

```bash
# Try it safely on synthetic files (no files left behind)
python3 mock-reaper.py --demo

# Scan your production code
python3 mock-reaper.py .

# Fail CI on any leftover mock or stub
python3 mock-reaper.py . --strict
```
Part of the Reaper Suite
- [`bloat-reaper`](https://github.com/720-AB/bloat-reaper) — Anti-bloat diff guardrail
- [`quota-reaper`](https://github.com/720-AB/quota-reaper) — Free-tier LLM swarm & 429 hot-swapper
- [`ghost-reaper`](https://github.com/720-AB/ghost-reaper) — Orphaned module detector
- [`secret-reaper`](https://github.com/720-AB/secret-reaper) — Dual-engine secret scanner
- [`dep-reaper`](https://github.com/720-AB/dep-reaper) — Stdlib-replaceable & duplicate dependency auditor
- [`mock-reaper`](https://github.com/720-AB/mock-reaper) — Leftover mock/stub/lorem ipsum scanner
