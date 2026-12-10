# Spec 13 — Responsive Layout and Browser Support

**Status:** DONE (zoom, pan, pinch, double-tap and Fit built 2026-12-06 in `web/js/input.js`; owner decision 2026-12-09: only Chrome on this machine is supported, so the phone check is replaced by `make layout`, `tests/test_input.py` and the touch walk in `tools/walk_check.py`)

## Purpose

Make the realm usable on a phone and in Chrome, the only supported browser, so the picture can be checked from anywhere on the LAN or through a port-forward.

## Behavior

**Viewports**
- Supported widths: 360 to 2560 CSS pixels. Reference sizes: 390 x 844 (phone), 768 x 1024 (tablet), 1400 x 900 (laptop), 1920 x 1080.
- Below 760 px the details panel moves under the map and collapses by default; the roster becomes a horizontally scrolling strip; the header wraps into two rows. Nothing causes horizontal scrolling of the page at any supported width.

**Phone interaction**
- Controls (buttons, roster chips, the token field, the panel toggle) are at least 44 x 44 CSS pixels.
- The map accepts pinch-zoom (1x to 4x) and one-finger pan while zoomed, using pointer events; a double tap on a village zooms to it and selects it. Zoom resets with a "Fit" button. Tooltips on touch show on tap and hide on the next tap elsewhere.
- Hit regions smaller than 44 CSS pixels at the current zoom are padded to 44 for pointing only, never drawn larger.
- The canvas is drawn at the device pixel ratio (up to 3) so sprites stay sharp.

**Browsers**
- Only Chrome is supported, and only on one machine: the owner's Windows PC, driven from WSL (owner decision, 2026-12-09). Firefox, Safari, Edge and iOS are out of scope and not tested. Features used: `fetch`, `Promise`, `EventSource` (polling is the fallback), `ResizeObserver` (the window resize event is the fallback), `URLSearchParams`, Canvas 2D with `imageSmoothingQuality`. No other feature is used without a fallback.
- The page works with the atlas missing and with JavaScript errors in optional features (scenery, effects) isolated so the map still draws.

## Acceptance Criteria

- [x] The page renders in current Chrome at 1400 x 900 and at 2x pixel ratio (headless screenshots 2026-12-06).
- [x] At 360, 390, 768 and 1920 px wide the page does not scroll horizontally and every control is at least 44 x 44 px below 761 px (`tools/layout_check.py`, `make layout`: loads the demo in an iframe of each width in real Chrome and measures every visible button, chip, input and select; all four widths pass; it was shown to fail, naming the controls, with the 44 px rule removed; on desktop widths the controls keep their smaller mouse size, which is how this criterion is read). Between 761 and 1100 px the panel sits under the map so the map keeps the full width.
- [x] Pinch-zoom, pan, double-tap-to-zoom and "Fit" work with pointer events. Owner decision 2026-12-09: only Chrome on this one machine is supported and there is no phone, so the manual phone check is replaced by automated evidence. `tests/test_input.py` covers Ctrl+wheel, pinch, drag-pan with click suppression, double tap, Fit, limits 1x to 4x and hit-testing under zoom (Node, fake canvas); `tools/walk_check.py` (`make a11y`) dispatches real touch-type PointerEvents in headless Chrome against the real page: Ctrl+wheel, a two-finger pinch to about 3x, a one-finger drag pan whose click selects nothing, a double tap in and out (2.5x and back), a mouse double click, and Fit, and checks `touch-action` is `pan-y` at Fit and `none` when zoomed. A zoomed phone-width screenshot looks right. Plain wheel still scrolls the page.
- [x] Hit regions are padded to 44 px for pointing at every zoom level (`hitAt` in `web/input.js`: when nothing is exactly under the pointer, the nearest clickable region within 44 CSS pixels of its centre answers; exact hits win; checked in `tests/test_input.py`).
- [x] Chrome is the only supported browser, on the owner's PC (owner decision 2026-12-09; the Firefox, Safari and iOS criterion is withdrawn, not met). The Chrome checks above are the evidence.
- [x] With `EventSource` or `ResizeObserver` removed (a test stub), the page falls back to polling and to the resize event. Verified 2026-12-09: `tests/test_net.py` (Node, no `EventSource`: badge `polling` and a 3 s timer); `tools/walk_check.py` `nofeat` walk (`make a11y`, headless Chrome, the real page with both deleted before it loads and `fetch` stubbed): `/api/world` is fetched at least three times in seven seconds, the badge reads `polling`, and the map width follows the window `resize` event.
- [x] An exception thrown by scenery or effects code leaves the status picture drawn (roads and effects run inside `safely()` in `web/app.js`; `background`, `ground`, `road` and `drawProps` are guarded in `web/scenery.js`; `tests/test_scenery_guard.py` throws inside them under Node. The river carries the water level, so it is not guarded).
