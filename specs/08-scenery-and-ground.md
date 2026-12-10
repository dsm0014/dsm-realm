# Spec 08 — Scenery and Ground

**Status:** IN PROGRESS (packing done 2026-12-09; open: the drawing criteria)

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
- The castle and the wizard tower are fixed landmarks on the map's edge. They carry no meaning (spec 05 does not list them) and are never given a tooltip or a hit region.

**Optional Decor**
- The following decoration ids are optional and may be placed anywhere valid: `mushroom_red`, `mushroom_brown`, `reeds`, `lily_pad`, `pond_rocks`, `skull_bones`, `dead_tree`, `torch`, `table`, `bridge_wood`, `wall_arch`, `rune_pillar`, `banner_gold`, `crystal_small`. Each has no tooltip and no hit region.

**Rules**
- Decoration is drawn behind every element of spec 05 and is slightly desaturated so a status sprite is always the most prominent thing in its area.
- A query parameter `?scenery=0` and a "Scenery" toggle in the header hide decoration and ground; reduced-motion and the accessibility mode (spec 14) default it off.
- No decoration animates, except a campfire or lamp that may flicker when animation is enabled (spec 09).
- The ground and decoration are part of the 1 MB atlas budget (spec 06); if the budget is exceeded the scale is reduced, not the budget raised.

## Acceptance Criteria

- [x] `art/layouts/scenery.json` and a packer run produce the scenery ids and the packer reports the count it expected (2026-12-09: `scenery.png` packs to 111 sprites, "scenery: found 111 sprites, as expected"; the labelled contact sheet of every cell was read by eye and each id sits on its cell; `tests/test_pack_atlas.py` checks the layout against the manifest).
- [ ] A village's ground and decoration are identical across reloads and across machines (seeded layout test with fixed seeds).
- [ ] No decoration overlaps a station, sprite or hit region (a layout test over the demo scenario and a 20-repository snapshot).
- [ ] Decoration has no tooltip and no hit region; clicking it does nothing.
- [ ] `?scenery=0` and the toggle remove ground and decoration and leave the status picture unchanged.
- [x] The atlas with scenery is at most 1 MB (2026-12-09: the scenery has its own atlas, `scenery.png` 177 KB plus `scenery.json` 9 KB; with `atlas.png` 476 KB and `atlas.json` 7 KB, `web/assets/` is 661 KB; `tests/test_pack_atlas.py` and `make check`'s asset budget enforce it).
