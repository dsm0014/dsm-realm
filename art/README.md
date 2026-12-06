# Art Assets

## Folder Layout

- **STYLE.md**: Describes the visual style guidelines for the generated art.
- **manifest.json**: Lists all generated images with metadata (filenames, dimensions, etc.).
- **provenance.jsonl**: Tracks the generation parameters and source data for each image (one JSON object per line).
- **raw_images/**: Contains the original generated images (no subfolders).
- **contact_sheet.png**: A composite image previewing all generated art in a grid.

## Rules

- Generated files are committed to the repository and **never regenerated implicitly**. Regeneration requires explicit execution.
- CI and tests **never call the image API**; they only read committed files.

## Licence

The licence for the art is separate from the MIT licence covering the code. The art licence is **"to be decided by the owner"**.
