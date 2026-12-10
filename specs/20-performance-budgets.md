# Spec 20 — Performance Budgets

**Status:** DONE (every criterion verified by 2026-12-09: the draw benchmark within budget on this machine, page weight and asset budgets in `make check`, the 50-repository and ten-client tests, the static-layer cache counter (`tests/test_static_cache.py`), and no frames over 10 s for a hidden tab, a halted realm and reduced motion (`tests/test_motion.py`, `tools/perf_check.py --mode hidden`))

## Purpose

Keep the realm light: it is a monitoring page that stays open all day on a laptop or a phone, next to a GPU-bound workload. Fix budgets and how they are measured.

## Behavior

**Budgets**

| What | Budget |
|---|---|
| Page weight (HTML, CSS, JS) uncompressed | at most 200 KB (unchanged by spec 19's conversion to ES modules: 150746 bytes before, 150469 after, so the budget was not raised) |
| `web/assets/` (atlas and index) | at most 1 MB (spec 06) |
| Decoded atlas in memory | at most 24 MB (2048 x 1536 x 4 bytes is 12 MB) |
| Draw time of one frame, 8 villages, running, on the owner's machine (Chrome on the Windows PC, run from WSL) | at most 8 ms (median), 16 ms (95th percentile) |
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
- [x] The draw benchmark reports a median at most 8 ms and a 95th percentile at most 16 ms on the owner's laptop, and the numbers are recorded here. Owner decision 2026-12-09: "the owner's laptop" means this machine's Chrome (the Windows PC, driven from WSL), and the existing headless measurement counts. Verified by re-running `python3 tools/perf_check.py` on 2026-12-09: `many` median 4.80 ms, p95 6.50 ms; `running` median 3.20 ms, p95 4.50 ms (budget 8 / 16, both ok). Earlier run, 2026-12-06 in headless Chrome on the owner's Windows machine (software rendering, 1400 x 900, 300 draws each, a pixel read-back after every draw so buffered canvas work is included): `running` (3 villages) median 3.0 ms, p95 3.3 ms; `many` (8 villages and 12 hamlets) median 4.7 ms, p95 5.2 ms; `fleet` (8 villages and 42 hamlets) median 4.8 ms, p95 5.3 ms. Before the caching, `many` was 7.4 ms and 8.2 ms, only 0.6 ms under the budget; the grass and soil textures (about 900 and 330 small rectangles per village, every frame) were the cost.
- [x] A hidden tab, a halted realm and reduced motion request no animation frames over 10 seconds. Re-measured 2026-12-09 over the full 10 seconds (`python3 tools/perf_check.py --scenarios sample,halted,idle --frames --seconds 10`, a `--seconds` flag added for this): the animated sample requests 602 frames, a halted realm 0, an idle realm 0, and the sample with `--reduced-motion` 0. Earlier, 2026-12-06, over 3 seconds: the animated sample world requests 181 frames, a halted realm 0, an idle realm 0, and the animated sample with Chrome's forced reduced-motion 0 (`--reduced-motion`); the frame loop now reschedules itself only while a run is in progress and motion is allowed, and a quiet page draws once per change. The hidden tab, measured 2026-12-10: headless Chrome cannot hide a tab, so `python3 tools/perf_check.py --mode hidden --seconds 10` defines `document.hidden` in the page and dispatches `visibilitychange` (62 frames in the visible second, 0 over 10 hidden seconds, one synchronous redraw on return), and `tests/test_motion.py` runs the same rules in Node with a fake document (0 frame requests over 10 hidden seconds; reduced motion, a still view and a halted realm 0 as well). Since spec 23 the idle visible page requests one frame per 125 ms (8 fps ambient clock, owner decision 2026-12-09) unless reduced, still or halted; `--frames` for `idle` (a still scenario) stays at 0. A bug found on the way by `make visual`: with the loop stopped, nothing redrew the map when the sprite atlas finished loading, so the phone-size renders showed procedural shapes; the page now renders when the atlas resolves.
- [x] A 50-repository snapshot builds in at most 100 ms (`tests/test_snapshot_budget.py`: 50 repositories, 150 tasks, 600 audit lines, ten runs in progress; best of five, about 2 ms here).
- [x] Ten connected clients cause one snapshot build a second, not ten (`tests/test_server.py`: ten threads call `Realm.world()` at once and one build runs; none inside the one-second window; one more after it).
- [x] Static layers are cached: redrawing an unchanged village does not redraw its ground. Verified 2026-12-09 by `tests/test_static_cache.py` (Node, counting texture draws on fake offscreen canvases: the first `art.ground` paints the soil texture once into one canvas; 50 more draws, selected or not, paint nothing and create no canvas and only blit the cached bitmap; another size or pixel scale draws again; `art.background` is cached the same way).
