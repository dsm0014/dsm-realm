# Spec 07 — Sprite Integration (the rest of the picture)

**Status:** DONE (villagers, fields, cauldron, pond, scrolls, mill, granary, tavern, houses, the castle gate, banners, board notes, emblems, the curfew bell, the question mark, `select_ring`, `gate_open`, the river gauges and `run_glow` by 2026-12-07; the metrics table and spacing pass the same day; the tavern chimney with `smoke`, the water tiles in the river, the smoothing rule and the fallback tests on 2026-12-10; owner decisions 2026-12-09: keep the grey procedural fog, `smoke` on the tavern roof)

## Purpose

Finish replacing the procedural drawing with the owner's sprites, element by element and with the fallback kept, and fix the scale and spacing so the picture reads well. The meaning of each element is spec 05; the loader is spec 06.

## Behavior

**Still to wire** (each keeps its procedural drawing as the fallback)
- **Gate** (`drawGate`): a closed village draws `gate_closed` with the two guards in front; `gate_open` is used where a gate is drawn for a village that is allowed but halted.
- **Curfew** (`drawCurfew`): the `bell` hangs at the map's top edge when paused or a kill switch is set; its `bell_waves` animate (spec 09); the map dims and the reasons are written in words.
- **Quest board** (`drawBoard`): `board` is the backdrop; each step is a `note_queued`, `note_running` or `note_passed` pinned at its node; dependency lines stay procedural (twine). Unknown stays fogged (spec 10).
- **Banner and emblem** (`drawBanner`): `banner_ok`, `banner_failed`, `banner_capped` or `banner_skipped` by the last status, with a small plaque below carrying the mode text (the sprites carry no text); the `emblem_*` for the mode sits beside the crier.
- **River** (`drawRiver`): a band of `river_h` tiles across the map, `gauge_low`, `gauge_mid` or `gauge_high` at the bank by level (thirds), fog tiles over it when the level is unknown.
- **Fog**: the grey procedural fog rectangle over a covered element, a `question_mark` on top. Owner decision 2026-12-09: there are no `fog` tiles; the `fog` sprite is not used.
- **Smoke** (`smoke`): drawn from a chimney on the tavern roof (owner decision 2026-12-09). It is ambient decoration (spec 23): no tooltip, no hit region, and it never implies state.
- **Hamlet house** (`drawHouse`): the three `house` variants by repository name, larger than today.

**Scale and spacing pass**
- One table of sprite metrics in `art.js` (height or box per element) replaces the numbers scattered in the draw functions.
- A cook stands clear of the next cauldron, a farmer clear of its field, the fisherman beside the pond and not behind it, and no two sprites in a village overlap except by design (a villager in front of a building).
- Villagers are sized from the village, not from the old stick figure; the village area is used, not mostly empty (spec 04).
- Pixel art is drawn with smoothing on only when it is scaled down; an integer-scaled draw uses no smoothing (spec 20).

**Rules**
- A sprite never draws for an unknown value. The fog path comes first.
- Adding a sprite means a row in spec 05 and a manifest entry (spec 06).

## Acceptance Criteria

- [x] The gate, bell, board and notes, banner and emblems, river, fog and question mark, and hamlet houses use sprites, each with a fallback (`tests/test_art_sprites.py` asks for every id, now including `smoke` and the scenery tiles; 2026-12-10: the tavern draws `smoke` from a chimney on its roof when the tavern sprite is there, animated by `tick` and still when the clock is 0, with no region or tooltip; the river's water is drawn with `tile_water_1` and `tile_water_2` tiles, the scenery tile that reads well at the band's height, and `river_h` is not used; a missing scenery atlas falls back to the gradient water, tested). Done: `gate_closed` (with the two guards in front), `banner_ok`, `banner_failed`, `banner_capped` and `banner_skipped` by the last status (a plaque carries the mode text; an unknown status draws the plain label), `note_queued`, `note_running` and `note_passed` at the board nodes (an unknown state stays a hollow circle), each tested for its request, its fallback when the sprite is missing, and the unknown rule; hamlet houses were already sprites. Also done: `emblem_observe`, `emblem_merge` and `emblem_merge_run` beside the crier by the maintainer's mode (no fallback: the plaque already says the mode), the `bell` on the curfew banner (a gold disc without the atlas) and `question_mark` in place of the "?" text on fogged elements (the grey fog rectangle stays). Also done: `select_ring` under the selected village, `gate_open` in the corner of every allowed village while the realm is halted, `gauge_low`, `gauge_mid` and `gauge_high` at the river bank by thirds of a known level (nothing for an unknown level; `?gpu=0.7` in the demo gives the river a level), and `run_glow` under a running note. Not done, on purpose: **`fog` tiles**: tried over the grey fog rectangle on 2026-12-07 and rejected, they show as seamed green grass patches that read as fields, while the grey cloud with the stone question mark reads clearly as unknown; **`river_h`**: it is a grass-and-river terrain tile (a 101 x 92 tile; at the river's 26-unit height it would shrink to a thin strip), so it belongs to the scenery work of spec 08; **`smoke`**: the sprite is a chimney with its smoke and no village building carries a chimney, so it needs a place in the layout. Owner decisions, 2026-12-09: keep the grey fog (no `fog` tiles, final), and the chimney for `smoke` goes on the tavern roof. The drawing is still to do (another agent); no drawing criterion is ticked here.
- [x] The metrics table exists and no draw function contains a bare sprite size (`web/metrics.js`, checked by `tests/test_metrics.py`).
- [x] No overlap that is not by design (`tests/test_village_layout.py` checks sprite boxes, from the atlas aspect ratios, in four village configurations; it found and fixed farmer/field, cook/next cauldron and fisher/next pond overlaps). Baselines reviewed by eye after `make visual`.
- [x] An integer-scale draw sets smoothing off and a downscale sets it on (2026-12-10: `atlas.js` computes the device scale from the transform and the draw size and smooths only below 1; `tests/test_scenery.py` `SmoothingTests` checks 1x, 2x and 3x off, 0.5x on, an enlargement off).
- [x] With the atlas missing the screen is identical to the procedural version (`tests/test_art_sprites.py` fallback cases now also run the ground, road, scenery and tavern with and without the scenery sprites; `tests/test_scenery.py` compares the recorded canvas operations with no atlas with and without `ground.js`, and with the scenery off against no `ground.js`: identical).
- [x] Every id used in `web/art.js` exists in `art/manifest.json` (a check, spec 18; 2026-12-10: `tools/check_sprite_ids.py` also scans `web/js/scenery-layout.js` (ids quoted) and `web/js/art/ground.js`, and `tests/test_check_sprite_ids.py` asserts that and that scenery ids pass and an unknown tile id fails; `make check` passes).
