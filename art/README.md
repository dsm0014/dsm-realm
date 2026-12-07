# Art Assets

Art is made by hand. The owner generates each image with ChatGPT image generation, using the prompts in `art/PROMPTS.md`. The generated images are then processed into game sprites.

## Workflow

1. **Generate:** Create each image with ChatGPT image generation from the matching entry in `art/PROMPTS.md`.
2. **Crop:** Crop the generated image on a regular grid so each cell holds one frame.
3. **Downscale:** Reduce each frame by a factor of 4 using nearest-neighbour resampling, so pixel edges stay sharp.
4. **Key:** Replace the magenta background (`#FF00FF`) with transparency.
5. **Name:** Save each frame as `<id>_<frame>.png`, where `<id>` is one of the ids listed in `art/manifest.json` and `<frame>` is the frame index.

## Folder Layout

- **PROMPTS.md**: The generation prompts for each sheet.
- **manifest.json**: The list of sprite ids. Every output frame uses one of these ids.
- **Output frames**: The processed PNG files, named `<id>_<frame>.png`.

## Sheets

The art is organised into five sheets:

1. **Villagers**: Villager characters and their animation frames.
2. **Stations**: Workstations and buildings.
3. **Roads and fog**: Road tiles and fog-of-war tiles.
4. **Farm and pond**: Farm plots, crops, and pond tiles.
5. **Icons and effects**: UI icons and visual effects.

## Rules

- Generated files are committed to the repository and are **never regenerated implicitly**. Regeneration requires an explicit, deliberate run by the owner.
- CI and tests **never call an image API**; they only read committed files.
- The app falls back to its procedural drawing for any sprite that is missing. A missing file is not an error.

## Licence

The code is licensed under MIT. The licence for the art is separate from the MIT licence covering the code. The art licence is **"to be decided by the owner"**.
