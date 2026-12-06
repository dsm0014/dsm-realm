# Art Pipeline Overview

```mermaid
flowchart TD
    A[Pipeline Spike] --> B[Style Bible]
    B --> C[Manifest]
    C --> D[Generator]
    D --> E[Post-Processing]
    E --> F[Contact Sheet & Approval]
    F --> G[Atlas]
    G --> H[Loader]
```

- **Pipeline Spike**: Input: Art direction requirements; Output: Initial technical feasibility and style exploration.
- **Style Bible**: Input: Spike results; Output: Formalized design rules, color palettes, and asset templates.
- **Manifest**: Input: Style Bible; Output: Structured metadata defining all art assets and their properties.
- **Generator**: Input: Manifest; Output: Raw generated art assets (e.g., sprites, textures).
- **Post-Processing**: Input: Generated assets; Output: Optimized and finalized assets ready for integration.
- **Contact Sheet & Approval**: Input: Post-processed assets; Output: Approved assets with visual documentation.
- **Atlas**: Input: Approved assets; Output: Packed texture atlases for runtime efficiency.
- **Loader**: Input: Atlas; Output: Runtime-ready art resources for the application.

## Rules
- The app **must** build and run even when no generated art is present (fallback to placeholders or minimal assets).
- **CI and tests never call the image API**—all generated assets are pre-computed.
- Generated files are **committed to the repository** and **never regenerated implicitly** (manual triggers only).
