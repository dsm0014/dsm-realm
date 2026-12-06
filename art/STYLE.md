# STYLE.md — Shared art style bible

Every art prompt in this project must follow this file. Values marked (proposal) are starting values to confirm.

## 1. Camera (fixed)
- Top-down three-quarter view.
- Camera pitched 35° above horizontal (proposal), yaw 45°, no roll.
- Orthographic: no vanishing points, no foreshortening beyond the fixed angle.

## 2. Palette (fixed, 24 colours)
Use only these colours. (The count of 24 is a proposal.)

| Hex | Role | Name |
|---|---|---|
| #1A1420 | outline | Ink black |
| #2E2433 | outline | Deep plum ink |
| #6B4F3A | base | Oak brown |
| #8C6A45 | base | Warm oak |
| #B08A56 | base | Straw |
| #6E6A78 | base | Stone grey |
| #5E7F45 | base | Meadow green |
| #4F7A8C | base | Slate blue |
| #7A3B3B | base | Roof red |
| #C8B38E | base | Pale plaster |
| #3C3848 | shadow | Stone shadow |
| #4A3B3A | shadow | Wood shadow |
| #2F4A5C | shadow | Water shadow |
| #3E5A3A | shadow | Grass shadow |
| #8A5A3C | shadow | Timber shadow |
| #D9B77E | highlight | Straw light |
| #F2E3C2 | highlight | Parchment |
| #8DAA5C | highlight | Meadow light |
| #9C98A6 | highlight | Stone light |
| #8FB8C2 | highlight | Sky light |
| #F5D76E | highlight | Gold light |
| #A8525A | accent | Banner red |
| #E0B040 | accent | Gold |
| #C97B4A | accent | Ember orange |

No other colours are used. Pure black, pure white, and any hex not in this table are forbidden.

## 3. Line and shading
- Outline: 1 px, colour #1A1420, around the full silhouette of every sprite and building (proposal).
- Interior lines: none. Separate form with shading, not line.
- Light source: top-left (north-west).
- Shading: 3 steps only, shadow → base → highlight. No dithering.

## 4. Scale and grid
- Tile: 32×32 px on a 32 px grid (proposal).
- Villager sprite: 24 px tall, feet on the bottom grid line, 2 px margin (proposal).
- All objects snap to the 32 px grid. Sprites may overhang by up to 8 px.

## 5. Background and framing
- Sprites: transparent background, no ground shadow outside the sprite's own pixels.
- Tiles: fill all 32×32 px, no borders, no frame.
- Framing: subject centred horizontally, feet at the bottom margin.

## 6. Shared prompt prefix
Every art prompt must begin with this exact text:

"Top-down three-quarter view, fixed 35-degree camera, orthographic. Warm fantasy village mood. Pixel art on a 32x32 grid. Use only the STYLE.md palette. Outline 1 px #1A1420, light from top-left, 3-step flat shading. Transparent background for sprites."

## 7. Do not use
- Perspective: no vanishing points, no isometric-only tilts, no first-person or side-on views.
- Photorealism: no realistic textures, lighting, or anatomy.
- Off-palette colours: anything not in section 2.
- Subjects: no wizards, no castles, no real people, no existing characters or franchises.
