# Spec 06 — Sprite Atlas Pipeline

**Status:** DONE (built 2026-12-06; check script, deterministic output, fringe removal, packer test and the layout-file sheet added 2026-12-09)

## Purpose

Turn the owner's hand-made sprite sheets into one small atlas the browser can draw from, reproducibly, with a safe fallback when any sprite is missing. The sheets come from ChatGPT image generation using the prompts in `art/PROMPTS.md`; no image API is called by this repository, its tests or its CI.

## Behavior

**Inputs and outputs**
- Input: a folder holding `villagers.png`, `stations.png`, `terrain.png`, `farm.png`, `icons.png` and, after spec 08, `scenery.png`. Sprites sit on flat magenta `#FF00FF`. The folder is kept outside the repository (the owner's copy is `C:\Users\danth\Code\realm-art-sheets`, in WSL `/mnt/c/Users/danth/Code/realm-art-sheets`, holding the six sheet PNGs); only the outputs are committed.
- `python3 tools/pack_atlas.py --sheets DIR [--scale 0.5] [--colors 255] [--contact FILE]` (also `--out ROOT`, `--layouts DIR`, `--only a,b` for tests) writes `art/sprites/<id>_<frame>.png` (frames from 1), `art/manifest.json` (`{"assets": [{id, sheet, frames, status}]}`), `web/assets/atlas.png` and `web/assets/atlas.json` (plus `scenery.png` and `scenery.json` for the scenery tileset) (`{id: {x, y, w, h, frames}}`; frames run left to right, each `w` wide).
- Pillow is needed to run the packer and nowhere else (not on the owner's machine: run it from a checksum-verified wheel unpacked in a scratch directory with `PYTHONPATH`, never installed over the system).
- The output is deterministic: sheets, layouts and sprites are visited in a fixed order, PNGs are saved with fixed options and carry no timestamps, so two runs on the same sheets give byte-identical files.

**Packing rules**
- Sprites are found by connected-component detection, not a fixed grid, because the image model does not keep to the grid it is given. The merge distance is tried at 1, 2, 3 and 0 cells until the count matches the layout.
- Sprites are read in reading order (rows by vertical position, then left to right) and named from `LAYOUT` in the packer. A sheet with the wrong number of sprites stops the run with a message naming the sheet and both counts.
- A sheet with an irregular content is described by a layout file `art/layouts/<sheet>.json` instead of code: `ids` in reading order (a string, or `[id, frames]`), `background` (`"#RRGGBB"`, default magenta) with `tolerance`, `cell`/`grow`/`min_pixels` for the detection, `atlas` (the atlas file to pack it into, default `atlas`; `scenery` gives it `web/assets/scenery.png` and `scenery.json` with a palette of its own, so a new sheet never shifts the colours of another atlas), `bands` (y values that cut the sheet into rows for the reading order), `absorb` (drop a piece lying inside another) and `grids` (explicit column and row bounds for sprites that touch, which come first). A layout sheet is packed whenever its file exists; the same count check applies. `--contact FILE` writes a contact sheet with the id on every cell, for a human to check the layout.
- Terrain tiles are named from the edges they open to (road or river along the edge line); an orientation the sheet lacks is derived by rotating one that exists and reported as a note. Unrecognised river tiles are named by role (`river_source`, `river_mouth`, `river_wiggle`).
- All frames of one sprite share one canvas, anchored at the bottom centre. Villagers share one cell; tiles share one size.
- Magenta and its anti-aliased fringe become transparent; any pink spill that remains (red and blue high, green low) is removed (at the edge it turns transparent, inside a sprite it takes its neighbours' colour); the canvas keeps its size, so no anchor moves; and the packer stops if an opaque fringe pixel is still in the atlas (only sheets on a magenta ground are held to this: pink flowers on another ground are legitimate); sprites are downscaled by `--scale` with premultiplied alpha and quantised to `--colors` (default 255) so the atlas stays under the budget.
- The atlas is packed in shelves, 2048 pixels wide. **Budget: `web/assets/` (both atlases and their indexes) at most 1 MB.**

**Loader** (`web/atlas.js`)
- `atlas.load(imageUrl, jsonUrl)` returns a Promise that never rejects and is called once per atlas (sprites, then scenery); an id resolves to the atlas that holds it. `atlas.ready` is true once any atlas loaded; a failed or missing atlas (such as scenery) leaves its own ids false and changes nothing else.
- `has`, `frames`, `size`, and the drawing calls `draw` (scale), `drawH` (height), `fit` (inside a box, aspect kept, sitting on the box's bottom edge) and `rect` (stretched). A sprite's anchor is its bottom centre. Every drawing call returns true when it drew and false when the sprite is missing, so the caller falls back to its procedural drawing. Frame numbers wrap.

**Maintenance**
- To change a sheet: regenerate it, save it over the file in the sheets folder, re-run the packer, review the contact sheet and the notes, commit the outputs.
- `tools/check_art.py` (standard library) checks the committed sprites against the manifest: a missing frame is `todo`, a corrupt PNG (bad signature, chunk checksum, header, image data or end marker, or over 512 pixels) is an error and exits 1; `make art-check` runs it.

## Acceptance Criteria

- [x] All five sheets slice into 91 sprites and 145 frames with the expected names (verified 2026-12-06 from the owner's first sheets).
- [x] A sheet with the wrong sprite count stops the run with a clear message (observed 2026-12-06: stations found 24, expected 29).
- [x] `web/assets/` is 496 KB, under the 1 MB budget (2026-12-06).
- [x] The loader never rejects, reports missing sprites as false and wraps frames (`tests/test_art_sprites.py`, `AtlasLoader`).
- [x] Every draw function falls back to its procedural drawing when the atlas is not ready, a sprite is missing, or there is no atlas at all (`tests/test_art_sprites.py`, `ArtSprites`).
- [x] `tools/check_art.py` exits 0 on the repository, reports missing frames as todo and a corrupt PNG as an error; `make art-check` runs it (`make art-check` prints "256 of 256 frames present", exit 0; `tests/test_check_art.py` covers todo, truncated and checksum-corrupt PNGs, a non-PNG, an oversize PNG and a bad manifest).
- [x] The packer is deterministic: two runs on the same sheets produce byte-identical outputs (2026-12-09: three runs, two into scratch folders and one into the repository, gave the same sha256 over all 256 sprite PNGs, the manifest, `atlas.png` and `atlas.json`; `tests/test_pack_atlas.py` repeats it on synthetic sheets).
- [x] No opaque pixel in the atlas is magenta or pink-fringed (red and blue high, green low); the packer removes the spill that shows at the mill's left window (the old atlas had 42 such pixels on the magenta-ground sheets, `cookpot_running` 8 and `mill_wheel` 6 among them; the new one has 0, enforced by the packer itself and by `CommittedAtlasTests`, which also checks every sprite PNG).
- [x] A packer test builds small synthetic sheets, packs them and checks names, counts, anchors and the wrong-count failure; it is skipped when Pillow is absent (`tests/test_pack_atlas.py`; 8 tests pass with Pillow; without it they are skipped and `make test` still passes).
- [x] The packer handles the scenery sheet (spec 08) through a layout file, not code changes (`art/layouts/scenery.json` packs `scenery.png` into 111 sprites; the layout mechanism is generic, `tests/test_pack_atlas.py` packs a second dark-ground sheet from a layout file).
