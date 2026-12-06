# Art Style Bible

## Purpose
This document defines the fixed visual style for all art assets in the project. It ensures consistency across all generated images by standardizing camera angles, color palettes, lighting, and proportions.

## Camera and View
- **Perspective**: Top-down three-quarter view (45° from the vertical axis, 30° tilt from the horizontal plane).
- **Assumption**: Camera height is set to ensure all assets fit within a 1024x1024px canvas without cropping.

## Palette
The following colors form the shared palette for all assets. Each hex value is paired with its primary role:

| Hex Value | Role                          |
|-----------|-------------------------------|
| `#5A3D2B` | Base shadow (ground/background) |
| `#8B6B4A` | Midtone (primary object base) |
| `#B89A72` | Highlight (primary object)     |
| `#D4C4A8` | Secondary highlight (rim)    |
| `#F5E6D3` | Lightest accent (details)     |
| `#3A2E22` | Deep shadow (depth)           |
| `#6D5A48` | Secondary shadow (subtle depth) |
| Assumption: Palette may include 1-2 additional accent colors (e.g., `#4A7C59` for foliage) if contextually required. |

## Lighting
- **Direction**: Top-left (45° azimuth, 60° elevation).
- **Assumption**: Soft diffuse lighting with no harsh shadows; rim lighting is excluded.

## Line and Shading
- **Outline**: No visible outlines; edges are implied by color transitions.
- **Shading**: Smooth gradients with 3-5 tonal steps per object.
- **Assumption**: Line weight for details is 0.5px (subtle, non-distracting).

## Proportions and Scale
- **Assumption**: Standardized scale: 1 unit = 16px (e.g., a villager is 128px tall).
- **Assumption**: All assets are designed for a 16x16 grid tile system.

## Prompt Boilerplate
Every art prompt must include the following verbatim:
*"Render in a top-down three-quarter view using the shared palette defined in `art/STYLE.md`. No text or UI elements are permitted. Lighting follows the top-left direction with soft gradients."*

## Open Questions
- Exact hex values for additional accent colors (if any).
- Resolution requirements beyond canvas size.
- Naming conventions for asset files.
