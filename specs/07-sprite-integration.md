# Spec 07 — Sprite Integration (the rest of the picture)

**Status:** IN PROGRESS (villagers, fields, cauldron, pond, scrolls, mill, granary, tavern, houses, and since 2026-12-07 the castle gate, the status banners, the board notes, the mode emblems, the curfew bell and the question mark are sprites; still procedural: the river and its gauges, the fog tiles, `select_ring`, `run_glow`, `smoke` and the scale and spacing pass)

## Purpose

Finish replacing the procedural drawing with the owner's sprites, element by element and with the fallback kept, and fix the scale and spacing so the picture reads well. The meaning of each element is spec 05; the loader is spec 06.

## Behavior

**Still to wire** (each keeps its procedural drawing as the fallback)
- **Gate** (`drawGate`): a closed village draws `gate_closed` with the two guards in front; `gate_open` is used where a gate is drawn for a village that is allowed but halted.
- **Curfew** (`drawCurfew`): the `bell` hangs at the map's top edge when paused or a kill switch is set; its `bell_waves` animate (spec 09); the map dims and the reasons are written in words.
- **Quest board** (`drawBoard`): `board` is the backdrop; each step is a `note_queued`, `note_running` or `note_passed` pinned at its node; dependency lines stay procedural (twine). Unknown stays fogged (spec 10).
- **Banner and emblem** (`drawBanner`): `banner_ok`, `banner_failed`, `banner_capped` or `banner_skipped` by the last status, with a small plaque below carrying the mode text (the sprites carry no text); the `emblem_*` for the mode sits beside the crier.
- **River** (`drawRiver`): a band of `river_h` tiles across the map, `gauge_low`, `gauge_mid` or `gauge_high` at the bank by level (thirds), fog tiles over it when the level is unknown.
- **Fog** (`fog`): `fog` tiles over a covered element, a `question_mark` on top.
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

- [ ] The gate, bell, board and notes, banner and emblems, river, fog and question mark, and hamlet houses use sprites, each with a fallback (`tests/test_art_sprites.py` asks for every id). Done: `gate_closed` (with the two guards in front), `banner_ok`, `banner_failed`, `banner_capped` and `banner_skipped` by the last status (a plaque carries the mode text; an unknown status draws the plain label), `note_queued`, `note_running` and `note_passed` at the board nodes (an unknown state stays a hollow circle), each tested for its request, its fallback when the sprite is missing, and the unknown rule; hamlet houses were already sprites. Also done: `emblem_observe`, `emblem_merge` and `emblem_merge_run` beside the crier by the maintainer's mode (no fallback: the plaque already says the mode), the `bell` on the curfew banner (a gold disc without the atlas) and `question_mark` in place of the "?" text on fogged elements (the grey fog rectangle stays). Open: `gate_open`, `river_h` and the `gauge_*` sprites, the `fog` tiles, `select_ring`, `run_glow`, `smoke`.
- [ ] The metrics table exists and no draw function contains a bare sprite size.
- [ ] A screenshot of the demo scenario shows no overlap that is not by design (checked by eye and by a layout test of the sprite boxes in a village).
- [ ] An integer-scale draw sets smoothing off and a downscale sets it on.
- [ ] With the atlas missing the screen is identical to the procedural version (`tests/test_art_sprites.py`, fallback cases, extended to every function).
- [ ] Every id used in `web/art.js` exists in `art/manifest.json` (a check, spec 18).
