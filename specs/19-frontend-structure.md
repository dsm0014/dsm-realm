# Spec 19 — Frontend Structure

**Status:** TODO (`web/app.js` is 750 lines and 33 KB, `web/art.js` 572 lines and 21 KB; neither is split)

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

- [ ] Every file under `web/` and `realm/` is at most 24000 characters (a `make check` script).
- [ ] The listed modules exist, `index.html` loads one module entry point, and no inline script remains.
- [ ] The pure modules import under Node and have tests (layout, board layout, replay, tooltips, list view, key handlers).
- [ ] The visual baselines are identical before and after the split.
- [ ] The CSP is unchanged and the page works served by `realm` (not from `file://`).
- [ ] `tests/test_art_sprites.py` and every check that reads `web/art.js` (the sprite id check, spec 07) read the new module files, and the sprite id check covers `web/js/art/*.js`.
