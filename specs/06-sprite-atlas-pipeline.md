# Spec 06 — Sprite Atlas Pipeline

**Status:** IN PROGRESS (built and used 2026-12-06; open: the art check script and its make target, a packer test, deterministic output, magenta clean-up)

## Purpose

Turn the owner's hand-made sprite sheets into one small atlas the browser can draw from, reproducibly, with a safe fallback when any sprite is missing. The sheets come from ChatGPT image generation using the prompts in `art/PROMPTS.md`; no image API is called by this repository, its tests or its CI.

## Behavior

**Inputs and outputs**
- Input: a folder holding `villagers.png`, `stations.png`, `terrain.png`, `farm.png`, `icons.png` and, after spec 08, `scenery.png`. Sprites sit on flat magenta `#FF00FF`. The folder is kept outside the repository (the owner's copy is `C:\Users\danth\Code\realm-art-sheets`, in WSL `/mnt/c/Users/danth/Code/realm-art-sheets`, holding the six sheet PNGs); only the outputs are committed.
- `python3 tools/pack_atlas.py --sheets DIR [--scale 0.5] [--colors 255]` writes `art/sprites/<id>_<frame>.png` (frames from 1), `art/manifest.json` (`{"assets": [{id, sheet, frames, status}]}`), `web/assets/atlas.png` and `web/assets/atlas.json` (`{id: {x, y, w, h, frames}}`; frames run left to right, each `w` wide).
- Pillow is needed to run the packer and nowhere else.

**Packing rules**
- Sprites are found by connected-component detection, not a fixed grid, because the image model does not keep to the grid it is given. The merge distance is tried at 1, 2, 3 and 0 cells until the count matches the layout.
- Sprites are read in reading order (rows by vertical position, then left to right) and named from `LAYOUT` in the packer. A sheet with the wrong number of sprites stops the run with a message naming the sheet and both counts.
- Terrain tiles are named from the edges they open to (road or river along the edge line); an orientation the sheet lacks is derived by rotating one that exists and reported as a note. Unrecognised river tiles are named by role (`river_source`, `river_mouth`, `river_wiggle`).
- All frames of one sprite share one canvas, anchored at the bottom centre. Villagers share one cell; tiles share one size.
- Magenta and its anti-aliased fringe become transparent; sprites are downscaled by `--scale` with premultiplied alpha and quantised to `--colors` (default 255) so the atlas stays under the budget.
- The atlas is packed in shelves, 2048 pixels wide. **Budget: `web/assets/` at most 1 MB.**

**Loader** (`web/atlas.js`)
- `atlas.load(imageUrl, jsonUrl)` returns a Promise that never rejects; on any failure `atlas.ready` stays false.
- `has`, `frames`, `size`, and the drawing calls `draw` (scale), `drawH` (height), `fit` (inside a box, aspect kept, sitting on the box's bottom edge) and `rect` (stretched). A sprite's anchor is its bottom centre. Every drawing call returns true when it drew and false when the sprite is missing, so the caller falls back to its procedural drawing. Frame numbers wrap.

**Maintenance**
- To change a sheet: regenerate it, save it over the file in the sheets folder, re-run the packer, review the contact sheet and the notes, commit the outputs.
- `tools/check_art.py` (queued for the swarm) checks the committed sprites against the manifest; `make art-check` runs it.

## Acceptance Criteria

- [x] All five sheets slice into 91 sprites and 145 frames with the expected names (verified 2026-12-06 from the owner's first sheets).
- [x] A sheet with the wrong sprite count stops the run with a clear message (observed 2026-12-06: stations found 24, expected 29).
- [x] `web/assets/` is 496 KB, under the 1 MB budget (2026-12-06).
- [x] The loader never rejects, reports missing sprites as false and wraps frames (`tests/test_art_sprites.py`, `AtlasLoader`).
- [x] Every draw function falls back to its procedural drawing when the atlas is not ready, a sprite is missing, or there is no atlas at all (`tests/test_art_sprites.py`, `ArtSprites`).
- [ ] `tools/check_art.py` exits 0 on the repository, reports missing frames as todo and a corrupt PNG as an error; `make art-check` runs it.
- [ ] The packer is deterministic: two runs on the same sheets produce byte-identical outputs.
- [ ] No opaque pixel in the atlas is magenta or pink-fringed (red and blue high, green low); the packer removes the spill that shows at the mill's left window.
- [ ] A packer test builds small synthetic sheets, packs them and checks names, counts, anchors and the wrong-count failure; it is skipped when Pillow is absent.
- [ ] The packer handles the scenery sheet (spec 08) through a layout file, not code changes.
