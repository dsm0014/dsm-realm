# Art Assets

## Workflow

1. The owner generates the art with ChatGPT image generation, using the prompts in `art/PROMPTS.md`.
2. Crop the output on a regular grid.
3. Downscale each sprite by 4 with nearest-neighbour resampling.
4. Key the magenta background (`#FF00FF`) to transparency.
5. Save each sprite as `<id>_<frame>.png`, where `<id>` is an id listed in `art/manifest.json`. Output frames go in `art/sprites/`.

## Folder Layout

- **manifest.json**: Lists all generated images with metadata (filenames, dimensions, etc.). The sprite ids come from this file.
- **raw_images/**: Contains the original generated images (no subfolders).
- **sprites/**: Contains the processed frames (`<id>_<frame>.png`) that the app loads. `tools/check_art.py` expects this path.

## Sheets

- **Villagers**
- **Stations**
- **Roads and fog**
- **Farm and pond**
- **Icons and effects**

## Rules

- Generated files are committed to the repository and **never regenerated implicitly**. Regeneration requires explicit execution.
- CI and tests **never call the image API**; they only read committed files.
- The app falls back to its procedural drawing for any sprite that is missing.

## Licence

The licence for the art is separate from the MIT licence covering the code. The art licence is **"to be decided by the owner"**.
