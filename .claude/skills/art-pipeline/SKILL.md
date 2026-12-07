---
name: art-pipeline
description: Regenerate, fix and pack the realm's sprite sheets into the atlas (prompts, slicing with pack_atlas.py, wiring, verification). Use when the owner provides new or changed sheets, or asks for sprite prompts or art changes.
---

# Art pipeline

Read `art/README.md`, `art/PROMPTS.md` and `specs/06-sprite-atlas-pipeline.md` first.

## Rules

- Sheets are hand-made (image model) and live outside the repo in `C:\Users\danth\Code\realm-art-sheets` (`villagers`, `stations`, `terrain`, `farm`, `icons`, `scenery`). Save uploads there first; they otherwise exist only in temporary upload folders.
- Nothing in tests or CI calls an image API; generated files are committed, never regenerated implicitly.
- Every sprite keeps a procedural fallback; the app must work with no atlas.

## Steps

1. **Prompts:** use the STYLE block from `art/PROMPTS.md` first, then one SHEET block, one chat per sheet, with the reference sheet attached. Sprites on flat magenta `#FF00FF`. Expect grid drift; the packer does not rely on the grid.
2. **Pack:** `python3 tools/pack_atlas.py --sheets <folder>`. Needs Pillow (not on the owner's machine: run from a checksum-verified copy in a scratch directory, never install over the system). It finds sprites by connected components, names them from `LAYOUT`, keys magenta, packs the atlas (budget 1 MB) and rewrites `art/manifest.json`. A wrong sprite count stops it with a message: fix the sheet or `LAYOUT`.
3. **Review the printed notes** (derived orientations from rotating tiles, extra/missing tiles) and record every deviation from the prompts in `art/PROMPTS.md`.
4. **Wire and verify:** sprite use is spec 07/08; run `make test` and the Node smoke tests; screenshot with a headless browser if one exists (`make demo`, then `?demo=1`). If you cannot render it, say you did not see it render.
5. **Commit outputs** (`art/sprites/`, `manifest.json`, `web/assets/atlas.*`) in a PR; screenshots go in `docs/screenshots/` and are linked from the README.
6. Remove finished art tasks from `.specter/tasklist.md`; the swarm may still own docs/check scripts for art.
