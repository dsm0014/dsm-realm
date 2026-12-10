# Spec 19 — Frontend Structure

**Status:** DONE (2026-12-09: the frontend is real ES modules under `web/js/` with one entry point, `js/main.js`; the earlier steps: 2026-12-07 `index.html` loaded every file as `<script type="module">` with `globalThis.X = X`, 2026-12-06 the first split into plain scripts)

## Purpose

Split the browser code into small modules with no build step, so each file fits a swarm worker's view, pure logic can be tested under Node, and a change to one concern does not touch the others.

## Behavior

**Rules**
- Native ES modules loaded with `<script type="module">`; no bundler, no transpiler, no dependency. The server already serves them with a JavaScript content type, and the CSP (`default-src 'self'`) allows them.
- **No file under `web/` or `realm/` exceeds 24000 characters** (the swarm worker's limit, `SWARM_MAX_FILE_CHARS`). A file approaching 20000 is split before it grows.
- Pure logic (layout, board layout, step inference for replay, tooltip text, the List view rows, key handlers) lives in modules that touch neither the DOM nor the canvas, so Node can import and test them. Drawing and DOM code are thin.
- One responsibility per module, one exported object or a few named functions. No module reads another's private state; shared state is passed in.

**Layout**
```
web/
  index.html  style.css
  js/main.js            start-up and wiring
  js/net.js             SSE, polling, session, command sending
  js/world.js           snapshot helpers (repos, halted, haiku left, unknown checks)
  js/layout.js          map layout (ring, hamlets), hit regions
  js/board-layout.js    quest board layering (spec 10)
  js/replay.js          replay state from step times (spec 11)
  js/tooltips.js        tooltip text
  js/panel.js           details panel, roster, command log
  js/listview.js        the accessible List view (spec 14)
  js/input.js           pointer, zoom, keyboard (specs 13, 14)
  js/effects.js         event effects from snapshot changes (spec 09)
  js/art/core.js        shared drawing helpers, palette, fog, tick
  js/art/villagers.js  js/art/stations.js  js/art/terrain.js  js/art/icons.js
  js/atlas.js           the loader (spec 06)
  js/demo.js            sample worlds (spec 21)
```
- `art/` modules each register their draw functions on one `art` object, so `app` code keeps calling `art.drawX`.
- Moving code between files changes no behaviour: screenshots of every demo scenario are identical before and after each step (spec 18).

## Acceptance Criteria

- [x] Every file under `web/` and `realm/` is at most 24000 characters (`tools/check_repo.py`, run by `make check` and `make test`; `app.js` has about 4.5 KB of room after `panel.js`).
- [x] The listed modules exist, `index.html` loads one module entry point, and no inline script remains. Verified 2026-12-09: `tests/test_module_scripts.py` (every listed module is a file under `web/js/`, `index.html` has exactly one `<script type="module" src="js/main.js">` and no inline script, no `globalThis.` registration, every relative import resolves, no `.js` is left directly in `web/`); `RealWebTests` in `tests/test_server.py` follows every import from `main.js` through `realm.server` and gets 200 with a JavaScript type, `nosniff` and the CSP; `make visual` renders were byte-identical before and after (see below). `js/art/` holds `core.js` (shared helpers and the `art` object), `villagers.js`, `stations.js`, `terrain.js` (the old `scenery.js`) and `icons.js`, each registering its draw functions on `art`; `board-layout.js` came out of `layout.js` and `world.js` out of `app.js`, which is now `main.js` (22.9 KB). The other files (`format.js`, `metrics.js`, `village.js`, `parts.js`, `health.js`, `announce.js`, `planview.js`, `heartbeat.js`, `scenarios.js`) moved to `js/` unchanged apart from `import` and `export`.
- [x] The pure modules load under Node and have tests (layout, board layout, replay, tooltips, list view, key handlers: `tests/test_layout.py`, `test_board_layout.py`, `test_replay.py`, `test_tooltips.py`, `test_listview.py`, `test_input.py`, plus `test_effects.py`, `test_health.py`, `test_planview.py`, `test_net.py`, `test_announce.py`, `test_metrics.py`). They load the real ES modules under Node with `import()` and fake globals.
- [x] The visual baselines are identical before and after the split (six scenarios rendered before and after with `tools/screenshots.py` and compared with `tools/pngdiff.py`: two byte-identical, four differ only in one footer pixel row, the same row that varies between two renders of unchanged code; the details panel was checked by eye with `?select=`, not by a baseline).
- [x] The CSP is unchanged and the page works served by `realm` (not from `file://`): `tests/test_server.py` (`RealWebTests`) serves the real `web/` through `realm.server`, finds no inline script, and checks that every script and stylesheet the page names returns 200 with a JavaScript or CSS type, `nosniff` and the CSP; `python3 -m realm demo` was opened in Chrome and the page showed live data (`docs/screenshots/served-by-realm.png`).
- [x] `tests/test_art_sprites.py` and every check that reads `web/art.js` (the sprite id check, spec 07) read the new module files, and the sprite id check covers `web/js/art/*.js`. Verified 2026-12-09: `tools/check_sprite_ids.py` reads `web/js/art/*.js` plus `village.js`, `effects.js` and `parts.js` (`make check`: OK sprite ids); `tools/check_contrast.py` reads `art.COL` from `web/js/art/core.js`; `tools/check_repo.py` walks `web/js/` for the 24000-character limit and the page weight; `tests/test_art_sprites.py` and the other Node harnesses (`test_net`, `test_layout`, `test_board_layout`, `test_panel`, ... and `tools/export_fixtures.py`) now `import()` the real ES modules with fake globals instead of loading plain scripts into a `vm` context; `make test` passes (237 tests, 1 skipped).
- [x] Page weight stays within the budget: HTML, CSS and JS were 150746 bytes before and are 150469 bytes after, against the 200000-byte budget of spec 20, so the budget was not raised (the earlier note that the page had about 1 KB left was out of date). The page-weight check now walks `web/js/` too; before, it only listed `web/` itself and would have counted nothing once the code moved.
- [x] `make visual` renders of the 24 scenarios (three sizes) are byte-identical before and after the conversion (`cmp` of each render from the unchanged code against the one from the converted code). The committed baselines were already out of date on `main` before this work (20 of 24 differ by the river caption added in commit 5046d3a, `GPU memory: unknown`, which the baselines show as a plain `?`); the orchestrating session looked at the difference (only the river caption replaces the `?`, as #129 intended) and refreshed the 24 baselines on 2026-12-09; `make visual` then reports 0 differing pixels in all 24. `make a11y` and `make layout` pass.
