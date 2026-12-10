# Spec 18 — Testing and CI

**Status:** DONE (re-verified 2026-12-09: 235 offline tests run by `make test` in about 8 s and pass; `make check` runs the repo, sprite-id, contrast and spec-consistency checks; `make visual`, `make screenshots`, `make a11y`, `make layout` and `make perf` exist)

## Purpose

Keep the realm changeable by an autonomous swarm and by the owner with confidence: every behaviour that matters has an offline test, every pull request is tested the same way, and the screen itself is checked, not only the code behind it.

## Behavior

**Layers**
- **Unit and contract tests** (`python3 -m unittest`, no network, temporary directories, under 60 seconds in total): the state builder, the server, the executor, plus a contract test that builds a full snapshot and checks every field documented in `docs/contract.md`.
- **Browser logic tests under Node** (`tests/test_art_sprites.py` today, and one test module per pure function once the frontend is modular, spec 19): sprite requests and fallbacks, the loader, board layout, replay state, tooltip text, the List view, key handlers. Skipped, not failed, when `node` is absent.
- **Packer tests** with synthetic sheets, skipped without Pillow (spec 06).
- **Consistency checks** (`make check`): no third-party imports (spec 01), every file under `web/` and `realm/` at most 24000 characters (spec 19), every sprite id used in `web/art.js` is in `art/manifest.json` (spec 07), every spec's index row matches its Status line and a DONE spec has no unchecked box, the executor copy matches dsm-shai's.
- **Visual tests** (`make visual`, local only because they need Chrome): drive headless Chrome over the demo scenarios (spec 21) at 1400 x 900, 768 x 1024 and 390 x 844, write screenshots under `tests/visual/out/` and compare them with the committed baselines in `tests/visual/baseline/` with a small tolerance; a difference writes a side-by-side image. `make screenshots` refreshes `docs/screenshots/`. From WSL the owner's Windows Chrome does the rendering: `chrome.exe --headless=new --disable-gpu --hide-scrollbars --no-first-run --user-data-dir=<a fresh temp profile> --window-size=W,H --force-device-scale-factor=2 --timeout=5000 --screenshot=<Windows path> http://127.0.0.1:8080/?demo=1`. The page keeps an event stream open, so a virtual-time budget hangs; use the plain `--timeout`. The temp profile is deleted afterwards.

**CI**
- The repository has no hosted CI. The dsm-shai repo maintainer runs `make test` on a fresh clone of every pull request head, so `make test` must run in the pod: no Chrome, no Pillow, no network. `make visual` and the packer tests are the owner's.
- A pull request that touches `web/` attaches the visual output it was checked with when the owner ran it; the maintainer does not need it.

**Rules**
- `make test` prints no `ResourceWarning` noise: the swarm and the maintainer keep only the last lines of a failing test run as the lesson for the next attempt, and 250 warning lines at the end (as before 2026-12-07) hid every real failure. A leak (an `open()` or a server socket that is not closed) is fixed, not filtered.
- A test that needs an external service uses a fake; no test calls an image API, a model or the network.
- A failing test is never skipped to make a build pass; a skip names its reason and the condition.

## Acceptance Criteria

- [x] `make test` runs the offline suite and passes (48 tests, 2026-12-06), and the maintainer runs it on each pull request head.
- [x] Node tests cover the sprite requests, fallbacks and loader (`tests/test_art_sprites.py`).
- [x] A contract test fails when a field documented in `docs/contract.md` is missing from a built snapshot, or the reverse (`tests/test_contract.py`; it found five undocumented fields, now documented).
- [x] `make check` includes the no-third-party, file-size, sprite-id, spec-consistency and executor-copy checks (no-third-party, file-size, executor copy and no Kubernetes API use in `tools/check_repo.py`, sprite ids in `tools/check_sprite_ids.py`, and spec consistency in `tools/check_specs.py`, all run by `make check`).
- [x] `make visual` renders the demo scenarios at three sizes and fails on a difference above tolerance, writing a side-by-side image (`tools/visual.py`: running, halted, unknown and many at 1400 x 900, 768 x 1024 and 390 x 844, device scale 1, 12 baselines in `tests/visual/baseline/` (2.2 MB); channel tolerance 8 and at most 0.02% of pixels different; a second run matched all 12 exactly; proven to fail by recolouring the title (845 pixels, reported with its bounding box, exit 1, `-diff.png` written) before restoring the CSS; `make visual-update` replaces the baselines; the 390 px renders include the 500 px wrapper strip).
- [x] `make screenshots` refreshes `docs/screenshots/` from the demo scenarios (`tools/screenshots.py`; four scenarios by default; run for real against the owner's Windows Chrome from WSL on 2026-12-06 and tested with a fake Chrome in `tests/test_screenshots.py`).
- [x] The full offline suite runs in under 60 seconds in the Hermes pod (2026-12-06: 134 tests in 2.8 s inside the pod, Python 3.14.9, Node present so the Node tests ran and none were skipped; run from a temporary `git archive` copy, removed afterwards).
