# Spec 13 — Responsive Layout and Browser Support

**Status:** TODO (the page is built for a desktop browser; one breakpoint at 760 px exists; Chrome was checked 2026-12-06 by headless screenshot)

## Purpose

Make the realm usable on a phone and on the browsers the owner uses, so the picture can be checked from anywhere on the LAN or through a port-forward.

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
- Current and previous major versions of Chrome, Edge, Firefox and Safari (macOS and iOS). Features used: `fetch`, `Promise`, `EventSource` (polling is the fallback), `ResizeObserver` (the window resize event is the fallback), `URLSearchParams`, Canvas 2D with `imageSmoothingQuality`. No other feature is used without a fallback.
- The page works with the atlas missing and with JavaScript errors in optional features (scenery, effects) isolated so the map still draws.

## Acceptance Criteria

- [x] The page renders in current Chrome at 1400 x 900 and at 2x pixel ratio (headless screenshots 2026-12-06).
- [ ] At 360, 390, 768 and 1920 px wide the page does not scroll horizontally and every control is at least 44 x 44 px (a script drives headless Chrome at those sizes and checks the layout).
- [ ] Pinch-zoom, pan, double-tap-to-zoom and "Fit" work with pointer events (a pointer-event test under Node plus a manual check on a phone).
- [ ] Hit regions are padded to 44 px for pointing at every zoom level.
- [ ] Firefox and Safari (macOS and iOS) show the map, the panel and the log; the owner records the versions checked here.
- [ ] With `EventSource` or `ResizeObserver` removed (a test stub), the page falls back to polling and to the resize event.
- [ ] An exception thrown by scenery or effects code leaves the status picture drawn.
