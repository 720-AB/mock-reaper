---
name: mock-reaper
description: Catch leftover mock data, fake API endpoints, lorem ipsum, and unimplemented stubs before shipping to production.
---

# mock-reaper Guardrail

Before finishing any feature, API integration, or UI task, run `mock-reaper` to make sure no temporary mock payloads, fake endpoints, or `NotImplementedError` stubs remain in production code.

## When to Run
- After replacing mock UI data with real API calls.
- Before opening a pull request or pushing to `main`.

## Commands
```bash
# Scan production source files (skips tests/ and *.test.* by default)
python3 mock-reaper.py .

# Fail CI on any leftover mock or stub
python3 mock-reaper.py . --strict

# JSON output for pipelines
python3 mock-reaper.py . --json
