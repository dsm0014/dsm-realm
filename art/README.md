# Art

The realm's art is hand-made: the owner generates sprite sheets with ChatGPT image generation from the prompts in [`PROMPTS.md`](PROMPTS.md), and `tools/pack_atlas.py` turns them into the atlas the browser draws from. Nothing in this repository, its tests or its CI calls an image API.

## What is here

- **`PROMPTS.md`**: the shared style block and the sheet prompts, and what the first run actually produced.
- **`sprites/`**: one PNG per frame, named `<id>_<frame>.png` (frames from 1), made by the packer.
- **`layouts/`**: one JSON file per irregular sheet (ids in reading order and how to find them); see the packer's docstring.
- **`manifest.json`**: every sprite id with its sheet and frame count, written by the packer.
- **`../web/assets/atlas.png` and `atlas.json`**: the packed atlas the browser loads (budget: 1 MB).

The original sheets (`villagers`, `stations`, `terrain`, `farm`, `icons`, and the `scenery` tileset) are kept outside the repository, in the owner's `C:\Users\danth\Code\realm-art-sheets`.

## Workflow

1. Generate or fix a sheet with the prompts in `PROMPTS.md`; sprites sit on flat magenta (`#FF00FF`).
2. Save it over the file in the sheets folder.
3. Run `python3 tools/pack_atlas.py --sheets <sheets folder>` (needs Pillow, from a checksum-verified wheel unpacked in a scratch directory and put on `PYTHONPATH`; the server and the browser need nothing). The sheets listed in `layouts/` (the scenery tileset, `layouts/scenery.json`) are packed from their layout file; add `--contact FILE` to write a labelled contact sheet of them. Two runs give identical files. It finds each sprite, names it from the layout, keys the magenta to transparency, downscales, packs the atlas and rewrites the manifest. It stops with a message if a sheet has the wrong number of sprites.
4. Review the notes it prints (derived orientations, counts), look at the result in the demo (`make demo`, then `?demo=1`) and commit the outputs.

## Rules

- Generated files are committed and never regenerated implicitly.
- CI and tests never call an image API; they read the committed files only.
- The app works with no art: every sprite has a procedural drawing that is used when the atlas or a sprite is missing.
- The specs for the pipeline and for using the art are `specs/06-sprite-atlas-pipeline.md`, `specs/07-sprite-integration.md` and `specs/08-scenery-and-ground.md`.

## Licence

The licence for the art is separate from the MIT licence covering the code. It is to be decided by the owner, who should also check the image provider's current terms on commercial use before the art is published.
