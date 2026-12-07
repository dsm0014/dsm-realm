# Spec 20 — Performance Budgets

**Status:** TODO (nothing is measured yet; the numbers below are the targets)

## Purpose

Keep the realm light: it is a monitoring page that stays open all day on a laptop or a phone, next to a GPU-bound workload. Fix budgets and how they are measured.

## Behavior

**Budgets**

| What | Budget |
|---|---|
| Page weight (HTML, CSS, JS) uncompressed | at most 150 KB |
| `web/assets/` (atlas and index) | at most 1 MB (spec 06) |
| Decoded atlas in memory | at most 24 MB (2048 x 1536 x 4 bytes is 12 MB) |
| Draw time of one frame, 8 villages, running, on a mid laptop | at most 8 ms (median), 16 ms (95th percentile) |
| Idle CPU with the tab hidden, the realm halted, or reduced motion | about zero: no animation frames are requested |
| Snapshot build for 50 repositories | at most 100 ms |
| SSE traffic | only on change plus a 15 s keep-alive; at most one `world` event a second |
| Server memory | at most 128 MiB (the pod limit) |

**Techniques**
- Static layers (ground, scenery, the river band, village backdrops) are drawn once into offscreen canvases per village and reused until the world changes the thing they depend on.
- The frame loop requests a frame only when something animates or the world changed (spec 09), not on every vsync.
- The canvas pixel ratio is capped at 3; at integer scales smoothing is off and sprites are blitted without resampling.
- The snapshot is built at most once a second however many clients are connected.

**Measurement**
- `tools/bench_draw.js` (run through headless Chrome by `make visual`) draws the 8-village scenario 300 times and reports median and 95th percentile frame time and the idle frame count over 10 seconds with the tab hidden.
- The snapshot build time is tested on a synthetic 50-repository spool.

## Acceptance Criteria

- [ ] Page weight and `web/assets/` are checked by `make check` against the budgets.
- [ ] The draw benchmark reports a median at most 8 ms and a 95th percentile at most 16 ms on the owner's laptop, and the numbers are recorded here.
- [ ] A hidden tab, a halted realm and reduced motion request no animation frames over 10 seconds.
- [ ] A 50-repository snapshot builds in at most 100 ms (state test).
- [ ] Ten connected clients cause one snapshot build a second, not ten (server test).
- [ ] Static layers are cached: redrawing an unchanged village does not redraw its ground (a counter in the Node test).
