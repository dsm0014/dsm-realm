# Spec 14 — Accessibility

**Status:** DONE (landmarks, labelled canvas, live regions, List view, page title, keyboard access to the map including Shift + arrow panning, announcements, contrast, 200% zoom and `make a11y` with the keyboard-only walk; owner decision 2026-12-09: these replace the manual screen-reader pass)

## Purpose

Everything the picture says must be available without seeing the canvas, without a mouse and without colour or motion. The roster and panel already give much of this in text; this spec closes the rest.

## Behavior

**Structure**
- Landmarks: header with global controls (`role=group`), a navigation for villages (`#roster`), the map (`#stage`, `#map` with `role=img` and a label), the details panel (`aside`, live region) and the command log (`footer`). The connection badge is a polite status.
- The document language is set; the page title carries the live state ("dsm-realm: 1 running").

**Text equivalents**
- A **"List view"** toggle replaces the canvas with a table: one row per village (name, state, running task and step counts, last run status, maintainer mode and last pass) and the shared stations (slots in use, Haiku calls left, GPU memory, kill switches, executor state), each value with "unknown" spelled out. It is the same data as the snapshot and is never behind the canvas.
- The canvas label summarises the world in one sentence and updates with it.

**Keyboard**
- Tab reaches the roster chips, the header controls, the map, the panel and its buttons, in reading order. The map is focusable; arrow keys move a visible focus ring between villages and stations, Enter selects, Escape clears the selection, and the tooltip text is shown for the focused item and announced.
- Every action available with the mouse is available with the keyboard. The token field is reachable and the form submits with Enter.

**Announcements**
- A polite live region announces changes: a run starting, finishing with its status, the realm becoming halted, the executor going offline, a command's result. At most one announcement per second; identical consecutive announcements are dropped.

**Perception**
- Text contrast at least 4.5:1 and graphical elements at least 3:1 against their background.
- Colour is never the only carrier of a state (spec 05): each has a shape, a stamp or a word.
- Reduced motion is honoured (spec 09). The page works at 200% zoom without losing content or controls.
- A disabled button exposes its reason through `aria-describedby`.

## Acceptance Criteria

- [x] Landmarks, a labelled map, a polite connection status and a live details panel are present (read from `web/index.html`, 2026-12-06).
- [x] The List view shows every snapshot field for villages and stations with "unknown" spelled out (`web/listview.js`, `tests/test_listview.py` compares it with the demo scenarios `running`, `halted` and `unknown`, not with a snapshot built by the real state builder; the `?view=list` screenshot is `docs/screenshots/list-view.png`). The canvas label is one sentence that follows the snapshot, and the page title is `dsm-realm: N running`, `idle` or `halted`.
- [x] Arrow keys, Enter and Escape operate the map; the focused item's text is announced (`web/input.js`: villages, hamlets, the mill, granary and river are focusable, `tests/test_input.py` drives the key handlers with a fake canvas, `docs/screenshots/keyboard-focus.png` shows the ring; `+`, `-` and `0` zoom; focus lands on the first village only for keyboard focus (`:focus-visible`); not tried with a real screen reader, which is no longer required).
- [x] Every mouse action has a keyboard equivalent. Owner decision 2026-12-09: the manual screen-reader pass is replaced by the automated `make a11y` rule set plus a keyboard-only walk in headless Chrome. Verified 2026-12-09: select a village or station with arrows and Enter, clear with Escape, zoom with + - 0, pan the zoomed map with Shift + arrows (`web/js/input.js`; `tests/test_input.py` checks the step, the clamp and that Fit does nothing); the roster chips, the zoom bar and the List view buttons are buttons; the checklist is `docs/accessibility.md`; the scripted walk is `tools/walk_check.py` `keyboard` (run by `make a11y`: Tab order, arrows, Enter, Escape, zoom keys, pan keys, zoom bar, roster chip, List view and its buttons, 23 checks).
- [x] The live region announces the listed changes at most once a second and drops duplicates (`web/announce.js`, `tests/test_announce.py` with a fake clock: run started and finished with status, halted and resumed, executor offline and back, command results; unknown is never announced as a change).
- [x] Contrast ratios meet 4.5:1 for text and 3:1 for graphics on the palette (`tools/check_contrast.py`, run by `make check`: 16 pairs from the CSS variables and `art.COL`; the tightest is `art:muted` on `art:ground` at 4.67:1 against 4.5:1; it checks plain hex colours only, so text drawn in `rgba` colours or on sprites is not covered).
- [x] The page is usable at 200% zoom and a disabled button's reason is exposed (`make layout` runs at 640 px, a 1280 px window at 200%, and 320 px, at 400%: no horizontal scroll and every control at least 44 px; each disabled command button carries its reason in `title`, and the page shows the reason in words).
- [x] An automated axe-style audit of the page has no serious findings (`make a11y`, `tools/a11y_check.py`: a small rule set of our own run in headless Chrome over the map, the List view, a selected village and a replay: lang, title, one main landmark, accessible names, labels, duplicate and dangling ids, positive tabindex, heading levels, a live region. All four states pass on 2026-12-07, and planted defects in a copy of the page are caught. axe-core itself is not vendored, so this is a floor; with the keyboard-only walk it replaces the manual screen-reader pass).
