# Art Assets

## Folder Layout

- **STYLE.md**: The style guide for generated art assets.
- **manifest.json**: Index of all generated assets, listing filenames and metadata.
- **provenance.jsonl**: Per-asset record of generation parameters and history.
- **raw images/**: Unprocessed generated images (one subfolder per generation batch).
- **contact sheet.png**: Overview image showing all assets in a grid.

## Rules

- **Commit Rule**: Generated files are committed to the repository and are never regenerated implicitly. Regeneration requires explicit action.
- **Test & CI Rule**: CI and tests never call the image API. They operate only on committed files.

## Licence

The art licence is "to be decided by the owner".
