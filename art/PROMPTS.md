# Image prompts for the realm art

The owner generates the sprite sheets with ChatGPT image generation, then crops and packs them. Use one chat per sheet, attach the existing reference sheet (the tileset and buildings) to **every** prompt, and paste the STYLE block first, then one SHEET block.

## Before you start

- Logical grid: a tile is 32 x 32 logical pixels, a villager is about 24 logical pixels tall. The image model does not draw a true pixel grid, so generate at chunky "4x" scale (one logical pixel is a 4 x 4 block) and downscale with nearest-neighbour by 4 afterwards. Crop on the regular grid each prompt asks for.
- Every sprite sits on flat magenta `#FF00FF`, so it can be keyed to transparency.
- If a sheet drifts from the reference, say "same palette, outline and shading as the attached reference sheet; redo only row N" and attach the sheet you are fixing. Keep characters consistent by attaching the previous villager sheet when asking for a new row.
- Name sliced files `<id>_<frame>.png` using the ids below (frame numbers start at 1). They match `art/manifest.json`.

## STYLE (paste first, every time)

> Create game sprites in the exact style of the attached reference sheet. High-quality 16-bit era pixel art for a cozy fantasy village game, top-down three-quarter view, light from the top left, soft shadows falling to the bottom right. Chunky, clearly visible pixels. A 1-pixel dark brown near-black outline around every object. A limited palette of about 32 colours taken from the reference: saturated greens, warm browns, grey-blue stone, deep blue roof tiles, warm orange window glow, cream highlights. Only hand-placed dithering: no gradients, no anti-aliasing, no blur, no photographic texture, no glow or bloom effects unless the sprite is a light. Every sprite sits on a perfectly flat solid magenta background (#FF00FF) with no shadow baked into the background, and with a margin of at least 8 pixels inside its cell. The sheet is an even grid of equal square cells; each sprite is centred in its cell with its feet or base resting on the bottom edge of its cell, and never crosses a cell border. Absolutely no text, letters, numbers, labels, grid lines, borders, watermarks or UI. Same viewpoint, scale and palette for every sprite on the sheet.

## SHEET A: villagers (6 columns x 6 rows, square cells)

> Sheet of animated villager characters, 6 columns by 6 rows, one animation frame per cell, reading left to right. Every character is a grown peasant about 24 logical pixels tall (96 pixels at 4x), facing the viewer and slightly down-right, with the same body proportions and head size in every frame so the frames can be played as an animation. The only thing that changes between frames of a row is the pose. One role per row, each with its own flat tunic colour:
> Row 1, FARMER (gold-brown tunic, straw hat): cells 1-2 idle standing (tiny breathing change); cells 3-6 working with a hoe, a full swing cycle.
> Row 2, COOK (red tunic, white apron, white cap): cells 1-2 idle; cells 3-6 stirring a big wooden spoon, a full cycle, arm moving in a circle.
> Row 3, FISHERMAN (blue tunic, wide-brim hat, fishing rod): cells 1-2 sitting on the ground holding the rod; cells 3-4 casting the line out; cells 5-6 reeling in with a bent rod.
> Row 4, TOWN CRIER (purple tunic, tricorn hat, brass handbell): cells 1-2 idle holding the bell down; cells 3-6 ringing the bell, arm raised and swinging.
> Row 5, GUARD (grey-blue tabard, iron helmet, spear): cells 1-2 standing at attention; cells 3-6 a four-frame patrol walk cycle.
> Row 6, RESTING VILLAGER (olive tunic, bare head): cells 1-2 sitting on the ground; cells 3-4 raising a mug to drink; cells 5-6 asleep sitting with the head down.

## SHEET B: stations and buildings (6 columns x 5 rows, large square cells; cell 30 is left empty magenta)

> Sheet of village buildings and stations, 6 columns by 5 rows, one sprite per cell, reading left to right, top to bottom. The cell size is large because the buildings are big. Match the timber-frame house in the reference.
> Cells 1-4: a WATER MILL with a wooden wheel, the same building drawn four times with the wheel turned a quarter step further each time (the building does not change, only the paddles).
> Cells 5-6: the mill's row of four small hanging lanterns, once all unlit (cell 5) and once all lit warm orange (cell 6), as a separate small sprite centred in the cell.
> Cells 7-11: a GRANARY, a round stone-and-timber storehouse with a visible grain level, drawn five times: empty, one quarter full, half full, three quarters full, full to the brim.
> Cells 12-16: a COOKING CAULDRON on a tripod over a fire: cell 12 cold and unlit (waiting); cells 13-15 boiling with a different arrangement of steam puffs and flames each cell; cell 16 finished, fire low, a steaming bowl beside the pot.
> Cell 17: a wooden QUEST NOTICE BOARD on two posts, empty, with a small roof.
> Cells 18-20: three small pinned paper notes on their own, centred: cell 18 plain cream paper (waiting), cell 19 cream paper with a blue ribbon (in progress), cell 20 cream paper with a green wax seal (done).
> Cell 21: a TAVERN, a two-storey timber building with a hanging sign showing a plain mug shape and warm lit windows.
> Cells 22-24: three different small village HOUSES in the same family as the reference house, each with a different roof colour and door, with a blank wooden plaque on the front for a name.
> Cell 25: a stone GATEHOUSE with the portcullis raised and the gate open; cell 26: the same gatehouse with the portcullis lowered and the gate shut.
> Cells 27-29: a BRONZE CURFEW BELL hanging in a small wooden frame, three frames: at rest, swung left, swung right.
> Cell 30: leave empty magenta.

## SHEET C: roads, rivers, fog (6 columns x 5 rows, tile cells; each cell is a seamless 32-logical-pixel tile)

> Sheet of seamless top-down terrain tiles, 6 columns by 5 rows, each cell a square tile whose edges match its neighbours of the same kind, filling the whole cell edge to edge (no margin and no magenta inside a tile, because tiles tile). Grass around the pieces matches the grass in the reference.
> Cells 1-15: a packed-dirt ROAD in a worn path style: 1 straight horizontal, 2 straight vertical, 3-6 corners (north-east, north-west, south-east, south-west), 7-10 T-junctions (open to north, east, south, west), 11 four-way crossing, 12-15 dead ends (open to north, east, south, west).
> Cells 16-23: a blue RIVER with white foam at the banks: 16 straight horizontal, 17 straight vertical, 18-21 bends (north-east, north-west, south-east, south-west), 22 source (a small spring, water starts here), 23 mouth (opens into a wider pool).
> Cells 24-26: a river LEVEL GAUGE, a wooden post standing in water with painted marks: 24 low water, 25 middle, 26 high water (water reaching the top mark). These three are sprites on magenta, not tiles.
> Cells 27-29: three FOG tiles, soft translucent grey-white mist drifting over a grass tile, hand-dithered not blurry, each with a different cloud shape.
> Cell 30: a stone-grey question mark symbol drawn as a pixel sprite on magenta (the only symbol allowed on this sheet).

## SHEET D: farm, pond and props (5 columns x 3 rows, square cells)

> Sheet of farm and pond props, 5 columns by 3 rows, one sprite per cell. Match the rock pond and fence in the reference.
> Cells 1-5: a FARM FIELD patch, a square of tilled brown soil drawn at tile size, in five growth states: 1 bare furrows, 2 tiny green sprouts, 3 half-grown green crop, 4 tall golden wheat ready to harvest, 5 blighted: grey-brown withered stalks with dark spots.
> Cell 6: a SCARECROW on a pole; cell 7: a tied SHEAF of golden wheat; cell 8: a WATERING CAN.
> Cell 9: a short wooden PIER running into water, straight section; cell 10: the end of the pier with a post.
> Cell 11: a red-and-white fishing BOBBER floating on the water, calm; cell 12: the same bobber pulled under with ripples (a bite); cell 13: a single silver FISH.
> Cells 14-15: a small rock POND from the reference, two frames of surface ripples, one with ripples centred and one with ripples spread out.

## SHEET E: icons, banners and effects (6 columns x 5 rows, square cells)

> Sheet of small interface icons and effects, 6 columns by 5 rows, one sprite per cell. Match the blue fleur-de-lis banner in the reference.
> Cells 1-4: a rolled paper SCROLL tied with string, in four states, differing only by a small stamp on it: 1 a green check, 2 a red cross, 3 an amber hourglass, 4 a grey dash.
> Cell 5: a SEALED LETTER, a folded letter with a red wax seal.
> Cells 6-9: the hanging BANNER from the reference in four colours with the same fleur-de-lis: green, red, amber, grey.
> Cells 10-12: three small round heraldic EMBLEMS on shields: 10 an eye (observe), 11 a merged pair of arrows (merge), 12 the same arrows with a running boot (merge and run).
> Cells 13-16: a SMOKE puff rising from a chimney, four frames, growing and fading.
> Cells 17-20: a gold SPARKLE burst for success, four frames.
> Cells 21-24: a dark red-grey FAILURE puff of smoke with a small spark, four frames.
> Cells 25-27: concentric sound WAVES from a ringing bell, three frames of increasing size.
> Cell 28: a hand-drawn SELECTION RING, a pale gold ellipse drawn on the ground as seen from above at a three-quarter angle; cell 29: a soft blue RUNNING GLOW ring of the same shape; cell 30: leave empty magenta.

## What came out of the first run (2026-12-06)

The image model kept the style and the reading order but not the exact grid, so `tools/pack_atlas.py` finds each sprite by connected components and names it from the layout, not from fixed cells. Differences from the prompts above, all handled by the packer:

- Stations: the notice board and the three notes share one row with the cauldron frames (the packer reads them in order).
- Terrain: 12 road tiles instead of 15 (road_end_n, road_end_e and road_end_w, and one T orientation, are derived by rotating a tile that exists) and 3 river bends plus an S-curve (`river_wiggle`) and a pool (`river_mouth`); 7 fog tiles instead of 3 (all kept as frames of `fog`); the river_bend_ne and river_bend_nw tiles are derived.
- Icons: `bell_waves` has 4 frames instead of 3.
- Villagers, farm and icons matched the prompts.

To change a sheet, regenerate it, save it over the file in your sheets folder and run `python3 tools/pack_atlas.py --sheets <folder>` (needs Pillow). The packer stops with a message when a sheet has the wrong number of sprites.
