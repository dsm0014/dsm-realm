# Spec 22 — Local Tools

**Status:** DONE (four tools built and checked 2026-12-06)

## Purpose

Four tools that need Chrome are run by the owner on demand and never by make test or by the maintainer, so the swarm's checks stay offline.

## Behavior

- `make screenshots` (tools/screenshots.py) renders demo scenarios to docs/screenshots with headless Chrome, from WSL through the owner's Windows Chrome.
- `make visual` (tools/visual.py) renders running, halted, unknown and many at 1400 x 900, 768 x 1024 and 390 x 844 and compares them with the 12 committed baselines in tests/visual/baseline, failing when more than 0.02 percent of pixels differ and writing a side-by-side diff image.
- `make layout` (tools/layout_check.py) loads the demo at 360, 390, 768 and 1920 px and fails on horizontal scrolling or, below 761 px, on a control under 44 px.
- `make perf` (tools/perf_check.py) times map drawing against a budget of 8 ms median and 16 ms at the 95th percentile, and with --frames counts animation frames requested in 3 seconds.
- Every tool uses a fresh temporary Chrome profile that it deletes, and retries because WSL forwards a new port to Windows after a moment.

## Acceptance Criteria

- [x] tools/screenshots.py (make screenshots) exists and was run for real on 2026-12-06
- [x] tools/visual.py (make visual) exists and was run for real on 2026-12-06
- [x] tools/layout_check.py (make layout) exists and was run for real on 2026-12-06
- [x] tools/perf_check.py (make perf) exists and was run for real on 2026-12-06
- [x] make test does not run any of them
