# Spec 19 — Frontend Structure

**Status:** IN PROGRESS (2026-12-07: `index.html` now loads every file as `<script type="module">` and each file registers its global name with `globalThis.X = X`, which keeps the plain-script Node tests unchanged; all 24 visual baselines stayed identical, and `make a11y` and `make layout` pass. The real conversion (a `js/` tree, `import`/`export`, one entry point) is still not done: it rewrites every file and test and the page has about 1 KB of its 150 KB budget left; the sprite id check now also reads `village.js`, `effects.js` and `parts.js`; first step done 2026-12-06: no file is over 24000 characters; the split used plain scripts, not yet ES modules: `web/format.js`, `tooltips.js`, `layout.js`, `scenery.js`, `village.js`, `parts.js` came out of `app.js` and `art.js`; `app.js` is 19.5 KB (the details panel builder moved to `panel.js`), `art.js` 20.4 KB, and the `js/` layout and ES modules below are still the target)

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
- [ ] The listed modules exist, `index.html` loads one module entry point, and no inline script remains.
- [x] The pure modules load under Node and have tests (layout, board layout, replay, tooltips, list view, key handlers: `tests/test_layout.py`, `test_board_layout.py`, `test_replay.py`, `test_tooltips.py`, `test_listview.py`, `test_input.py`, plus `test_effects.py`, `test_health.py`, `test_planview.py`, `test_net.py`, `test_announce.py`, `test_metrics.py`). They are plain scripts loaded into a `vm` context, not ES modules, until the conversion in the next criterion is done.
- [x] The visual baselines are identical before and after the split (six scenarios rendered before and after with `tools/screenshots.py` and compared with `tools/pngdiff.py`: two byte-identical, four differ only in one footer pixel row, the same row that varies between two renders of unchanged code; the details panel was checked by eye with `?select=`, not by a baseline).
- [x] The CSP is unchanged and the page works served by `realm` (not from `file://`): `tests/test_server.py` (`RealWebTests`) serves the real `web/` through `realm.server`, finds no inline script, and checks that every script and stylesheet the page names returns 200 with a JavaScript or CSS type, `nosniff` and the CSP; `python3 -m realm demo` was opened in Chrome and the page showed live data (`docs/screenshots/served-by-realm.png`).
- [ ] `tests/test_art_sprites.py` and every check that reads `web/art.js` (the sprite id check, spec 07) read the new module files, and the sprite id check covers `web/js/art/*.js`.
