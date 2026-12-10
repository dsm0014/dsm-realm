# Spec 08 — Scenery and Ground

**Status:** DONE (packing done 2026-12-09; ground, paths, decoration, landmarks, water tiles and the Scenery toggle drawn 2026-12-10)

## Purpose

Use the owner's first tileset sheet (grass, dirt, stone and water tiles, cliffs, trees, bushes, flowers, rocks, fences, wells, lamp posts, signposts, crates, barrels, benches, a campfire, a chest, a crystal, a statue, ruins, a rune circle, a market stall, a wizard tower and a castle) to give each village and the map a ground and decoration, without ever mistaking decoration for state.

## Behavior

**Packing**
- The sheet is the owner's first tileset, saved as `scenery.png` in the sheets folder (spec 06). It is packed as `scenery` by `tools/pack_atlas.py`, into its own atlas (`web/assets/scenery.png` and `scenery.json`, loaded after the sprite atlas and optional), using a layout file listing the ids in reading order (`art/layouts/scenery.json`), because its contents are irregular. Ids are short and stable (the packed sheet has 111 sprites, listed in `art/layouts/scenery.json`; the decor the sheet lacks, such as `mushroom_brown`, is simply absent): `tile_grass_*`, `tile_dirt_*`, `tile_stone_*`, `tile_water_*`, `cliff_*`, `tree_*`, `bush_*`, `flower_*`, `rock_*`, `fence_*`, `well`, `lamp_post`, `signpost`, `crate`, `barrel`, `bench`, `campfire`, `chest`, `crystal`, `statue`, `ruins_*`, `rune_circle`, `market_stall`, `tower_wizard`, `castle`, `banner_blue`.

**Ground**
- Each village panel is floored with grass tiles chosen from the `tile_grass_*` set, seeded by the repository name so a village never changes between visits. Paths between stations use `tile_dirt_*`. The map outside the villages stays the dark procedural background, with the river from spec 07.
- A village that is not allowed (closed) is drawn with stone tiles and no flowers.

**Decoration**
- Trees, bushes, flowers, rocks, fences, lamp posts and the like are scattered at positions derived from the repository name, outside the boxes of the stations and sprites, never over a hit region.
- The castle and the wizard tower are fixed landmarks on the map's edge. Reviewed 2026-12-10 against the packed sheet and the renders (contact sheet, running and many at 1400x900): they stay in the top corners, clear of every hit region. They carry no meaning (spec 05 does not list them) and are never given a tooltip or a hit region.

**Optional Decor**
- The following decoration ids are optional and may be placed anywhere valid: `mushroom_red`, `mushroom_brown`, `reeds`, `lily_pad`, `pond_rocks`, `skull_bones`, `dead_tree`, `torch`, `table`, `bridge_wood`, `wall_arch`, `rune_pillar`, `banner_gold`, `crystal_small`. Each has no tooltip and no hit region.

**Rules**
- Decoration is drawn behind every element of spec 05 and is slightly desaturated so a status sprite is always the most prominent thing in its area.
- A query parameter `?scenery=0` and a "Scenery" toggle in the header hide decoration and ground; reduced-motion and the accessibility mode (spec 14) default it off.
- No decoration animates, except a campfire or lamp that may flicker when animation is enabled (spec 09).
- The ground and decoration are part of the 1 MB atlas budget (spec 06); if the budget is exceeded the scale is reduced, not the budget raised.

## Acceptance Criteria

- [x] `art/layouts/scenery.json` and a packer run produce the scenery ids and the packer reports the count it expected (2026-12-09: `scenery.png` packs to 111 sprites, "scenery: found 111 sprites, as expected"; the labelled contact sheet of every cell was read by eye and each id sits on its cell; `tests/test_pack_atlas.py` checks the layout against the manifest).
- [x] A village's ground and decoration are identical across reloads and across machines (2026-12-10: `web/js/scenery-layout.js` uses FNV-1a and mulberry32 (integer arithmetic) seeded by the repository name; `tests/test_scenery.py` pins the hash, generator and flip values for fixed seeds, runs the layout twice and compares it with a golden digest for the demo scenario, 20 repositories, 1 and 8).
- [x] No decoration overlaps a station, sprite or hit region (2026-12-10: `tests/test_scenery.py` rebuilds the hit rectangles (village panels, hamlets, mill, granary, river and gauge, the curfew strip) and checks every decoration box and the two landmarks against them and against each other, for the demo scenario, a 20-repository snapshot and every fleet size 1 to 30; decoration stands outside the village panels, whose whole area is a hit region; roads are kept clear too).
- [x] Decoration has no tooltip and no hit region; clicking it does nothing (2026-12-10: decoration is drawn by `drawMapGround` in `web/js/art/ground.js`, which has no transform for regions and never calls `reg`; `tests/test_scenery.py` fails if that file or the layout module mentions a region, tooltip or click, and the regions of a village draw are identical with the scenery on and off).
- [x] `?scenery=0` and the toggle remove ground and decoration and leave the status picture unchanged (2026-12-10: `tests/test_scenery.py` draws three villages and the map with the scenery on and off: no scenery sprite is requested when off, the status sprites and the hit regions are identical, and the off picture is operation for operation the procedural one; the query and reduced-motion default is tested; the header button is `#btn-scenery`, checked by `make layout` and `make a11y`).
- [x] The atlas with scenery is at most 1 MB (2026-12-09: the scenery has its own atlas, `scenery.png` 177 KB plus `scenery.json` 9 KB; with `atlas.png` 476 KB and `atlas.json` 7 KB, `web/assets/` is 661 KB; `tests/test_pack_atlas.py` and `make check`'s asset budget enforce it).

## Notes (2026-12-10)

- Ground: each village floor is `tile_grass_1` tiles (mirrored by a seeded flip, 4 atlas pixels cut from each edge to drop the outline) dimmed under a dark wash so status sprites stay brightest; a closed village is `tile_stone_1` darker with no flowers (dead trees, rocks and props around it). Roads are `tile_dirt_1` tiles over a dark edge. Both are cached bitmaps. The map outside stays the procedural background.
- River: `river_h` is a grass-and-river tile that would shrink to a strip at 26 units, so the water is `tile_water_1` and `tile_water_2` tiles under the level line; the level still reads from the fill height, the bed and the unknown mist stay procedural.
- Decoration: seven items around each ring village and twelve across the map, from its name and the fixed seed `realm`, drawn at 86 percent opacity behind everything. The castle (top left) and the wizard tower (top right) are fixed landmarks just inside the map's top corners, below the curfew strip.
- Default: on, off under reduced motion, `?scenery=0` / `?scenery=1` override, the button toggles (kept in memory only).
