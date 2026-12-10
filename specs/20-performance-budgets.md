# Spec 20 — Performance Budgets

**Status:** IN PROGRESS (a draw benchmark, `tools/perf_check.py` / `make perf`, and static-layer caching of the grass and the village soil built 2026-12-06; open: the page-weight check, the hidden-tab and halted frame-loop rules, the 50-repository snapshot timing, and a run on the owner's laptop)

## Purpose

Keep the realm light: it is a monitoring page that stays open all day on a laptop or a phone, next to a GPU-bound workload. Fix budgets and how they are measured.

## Behavior

**Budgets**

| What | Budget |
|---|---|
| Page weight (HTML, CSS, JS) uncompressed | at most 200 KB (unchanged by spec 19's conversion to ES modules: 150746 bytes before, 150469 after, so the budget was not raised) |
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

- [x] Page weight and `web/assets/` are checked by `make check` against the budgets (`tools/check_repo.py`: 200 KB of HTML, CSS and JS, 1 MB of assets; at the time of writing 147 KB and 505 KB, so the page had about 3 KB left before spec 19 added 17 registration lines (148.8 KB now, about 1.2 KB left); `tests/test_check_repo.py`).
- [ ] The draw benchmark reports a median at most 8 ms and a 95th percentile at most 16 ms on the owner's laptop, and the numbers are recorded here. Measured 2026-12-06 in headless Chrome on the owner's Windows machine (software rendering, 1400 x 900, 300 draws each, a pixel read-back after every draw so buffered canvas work is included): `running` (3 villages) median 3.0 ms, p95 3.3 ms; `many` (8 villages and 12 hamlets) median 4.7 ms, p95 5.2 ms; `fleet` (8 villages and 42 hamlets) median 4.8 ms, p95 5.3 ms. Before the caching, `many` was 7.4 ms and 8.2 ms, only 0.6 ms under the budget; the grass and soil textures (about 900 and 330 small rectangles per village, every frame) were the cost. The criterion stays open because the numbers are not from a laptop with a real GPU and the 8-village scenario has one running village.
- [ ] A hidden tab, a halted realm and reduced motion request no animation frames over 10 seconds. Measured 2026-12-06 with `tools/perf_check.py --frames` in headless Chrome over 3 seconds (not 10): the animated sample world requests 181 frames, a halted realm 0, an idle realm 0, and the animated sample with Chrome's forced reduced-motion 0 (`--reduced-motion`); the frame loop now reschedules itself only while a run is in progress and motion is allowed, and a quiet page draws once per change. Not measured: a hidden tab (headless cannot hide a tab; the code returns before scheduling). A bug found on the way by `make visual`: with the loop stopped, nothing redrew the map when the sprite atlas finished loading, so the phone-size renders showed procedural shapes; the page now renders when the atlas resolves.
- [x] A 50-repository snapshot builds in at most 100 ms (`tests/test_snapshot_budget.py`: 50 repositories, 150 tasks, 600 audit lines, ten runs in progress; best of five, about 2 ms here).
- [x] Ten connected clients cause one snapshot build a second, not ten (`tests/test_server.py`: ten threads call `Realm.world()` at once and one build runs; none inside the one-second window; one more after it).
- [ ] Static layers are cached: redrawing an unchanged village does not redraw its ground (a counter in the Node test).
