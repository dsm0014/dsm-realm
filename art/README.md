# Art Assets

The art is hand-made. The owner generates each image with ChatGPT image generation, using the prompts in `art/PROMPTS.md`, then processes it into sprite frames that are committed to the repository.

## Workflow

1. Generate the image with ChatGPT image generation from the prompt in `art/PROMPTS.md`.
2. Crop the generated image on a regular grid, one cell per frame.
3. Downscale each cell by 4 using nearest-neighbour resampling.
4. Key the magenta background (#FF00FF) to transparency.
5. Save each frame as `<id>_<frame>.png`, where `<id>` is an id listed in `art/manifest.json`.

## Sheets

- **Villagers**
- **Stations**
- **Roads and fog**
- **Farm and pond**
- **Icons and effects**

## Folder Layout

- **manifest.json**: Lists each id with its sheet, frames and status.
- **raw_images/**: Contains the original generated images (no subfolders).

## Rules

- Generated files are committed to the repository and **never regenerated implicitly**. Regeneration requires explicit execution.
- CI and tests **never call the image API**; they only read committed files.
- The app falls back to its procedural drawing for any sprite that is missing.

## Licence

The licence for the art is separate from the MIT licence covering the code. The art licence is **"to be decided by the owner"**.
