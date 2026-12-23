# Brief for one building (all upgrade levels), designed and built straight from a written description

Browser strategy game (Three.js), repository /home/user/Kronland, warm, chunky, hand-painted storybook style.
The smithy was built this way and the project owner called it perfect. Do the same for your building.

## What you may look at
Only the pictures in <work>/next/style/ : the dwelling house (style: materials, beam thickness, bevels, painted shading, scale) and the accepted
smithy (quality bar and design freedom, not something to copy). NOT: today's model or old rebuilds of your building, concept images, folders
ideas/ cloud/ over/ keep*/ blind*/, review/, docs/img, web images. No image or model generation services, no uploads.

## Design
- You are the designer: have one strong idea of your own, and let the first level survive visibly in the next one.
- Recognisable at ONE glance from the steep game camera (yaw 40, pitch 54, about 110 px wide, phone too): own roof shape and outline, one signature part.
- Levels: each clearly bigger, taller and richer than the one before, in outline and not only in details.
- First sketch all levels as grey blocks (example/sketch.py), look, change the composition, then detail and paint.
- No base plate, slab or paved plot tile: walls, posts and props stand on the grass, walls go about 0.1 tile into the ground. Loose flagstones or
  gravel only where the description asks for it, thin, with a ragged edge.
- Keep the yard readable: few, large props with free space between them (the smithy's level 2 yard was too crowded). Stones, slates and beams as big
  and chunky as on the dwelling house, rather bigger than on the smithy. Give the back and sides something to look at too.
- One small cloth flag per level in pure magenta (#FF00FF; recoloured to the player colour), as its own node so that it can wave; moving parts and
  fire places: section "Leben im Gebäude" of docs/AUFTRAG-GEBAEUDE.md. No other magenta, pink, purple or blue texels.
  Signature colours below belong to one building only, do not borrow them.
- Everything original: no names, emblems or designs of other games.

Signatures of all buildings, stay clear of the others:
house: bright red tiles, flower boxes | village centre: red tiles, bell, well, clock tower | castle: grey stone keep | farm: golden thatch, windmill |
chapel: light grey slate, pointed bell tower | university: green copper dome | storehouse: silvery wooden shingles, yellow-striped stalls |
bank: white stone cube, golden dome | brickworks: raw red brick, beehive kiln, very tall chimney | sawmill: honey-coloured wood, water wheel, logs |
stonemason: pale cloth tent, treadwheel crane, white blocks | smithy: black slate roof, big chimney, open fire | alchemist: copper roof, green glowing glass |
barracks: palisade, battlements, square drill yard | archery: long lane with round targets | stable: U-shape around sand paddock, horses |
foundry: two stout smelting towers with embers, cannons | clay pit: orange hole | quarry: pale stepped rock face | iron mine: tunnel in rust-red slope |
sulphur mine: yellow crater in bleached ground

## Technique
- Your folder: <work>/next/<id>/ . `source env.sh` in every command. Python mesh and per-texel baking library in blib/, the accepted smithy as code in
  example/ (read, reuse, extend blib in your own folder). run.sh builds a level, k.sh makes close-ups, r.sh rows in true game scale
  (jobs format: example/jobs.json), chk.py checks texels, save.mjs packs GLB.
- These scripts wait for a free slot on the shared 4-core machine: call them with a tool timeout of 300000 ms, use $N/heavy for any other heavy command.
- Triangles, hard limits (today's counts, browser performance): full level 1 10,000, level 2 12,000, level 3 14,000; lod1 at most 60 %, lod2 at most 30 %.
  Texture 1024 px, lod1 shares it, lod2 own 256 px. Fewer is better where it does not show.
- Front +z, y up, building centred on its plot, plot size as given, node/material naming as in the smithy example.
- Work ONLY in your folder. No writes to the repository, no git.

## Finish
Judge harshly by eye: close up from all sides, at game size next to house.glb, each level against the previous. Fix what you see before you report.
Put in final/: the GLB files, game_scale.png (all levels, yaw 40, pitch 54, 110 px per tile, on plain grass, no plot marking), small.png (between dwelling
houses at 27 px per tile), close_l1.jpg, close_l2.jpg (close_l3.jpg). Copy your source files (your .py plus changed or new blib files) to final/src/.
Report briefly: design idea in two sentences, triangles per file, height per level in tiles, what is still weak, any deviation from this brief.

## Common measures (1 tile = 1 unit in the game) - every building must follow them so that all fit each other and the people
Build in tiles from the start, so that the model needs no guessing: final size = plot width x 0.92 at most, report the fill factor if the model is smaller.
| Thing | Tiles |
|---|---|
| person | 0.81 high, 0.36 wide at the shoulders, arm reach 0.3 |
| door | 1.0 high, 0.5 wide (gates for carts 1.3 high, 1.1 wide) |
| storey | 1.0-1.1 high; window 0.35 wide |
| corner posts / main beams | 0.20-0.24 / 0.17-0.20 thick |
| corner stones / wall stones | 0.35 / 0.25-0.4 wide, 0.17-0.2 high |
| roof tiles, shingles, slates | 0.40-0.45 wide, 0.22-0.28 visible |
| table, workbench, anvil top | 0.34 high |
| barrel / crate / basket | 0.38 / 0.32 / 0.24 high |
| fence, railing | 0.42 high; ladder rungs 0.15 apart |
| horse | 1.1 high at the head, 1.2 long |
| flag cloth | 0.38 x 0.24 |
Total height incl. flag, level 1 / 2 / 3: house 3.1 / 4.0 / 5.9 (exists) | village centre 3.0 / 4.6 / 6.4 | farm 2.0 / 3.8 / 5.0 | chapel 3.2 / 5.4 / 7.2 | university 3.4 / 5.2 |
storehouse 2.6 / 3.6 | bank 3.0 / 4.6 | brickworks 2.6 / 5.5 (chimney) | sawmill 2.2 / 3.8 | stonemason 2.4 / 4.0 | smithy 2.2 / 3.9 | alchemist 2.4 / 4.2 |
barracks 2.6 / 4.2 | archery 2.2 / 3.8 | stable 2.4 / 3.6 | foundry 2.8 / 4.4 | quarry 2.0 / 3.0 / 4.0 | iron mine 2.0 / 3.2 / 4.2 | sulphur mine 2.0 / 3.0 / 3.8 |
castle 6.5 / 8.5 / 10.5. Deviate by at most 10 %.

## Work places for people
The game will show the workers of a building at work in it (today they simply vanish inside). Plan 2 (level 1) and 3 (level 2 and 3) work places into the design:
open to the sky or under an open front, well visible from the game camera, each with the thing the person works on in front of them and free ground of
at least 0.55 x 0.55 tiles to stand on, reachable from the plot edge without walking through props. Flat ground at y = 0, or a flat platform.
Existing motions: attack (soldiers, archers: use it at targets and dummies); of every worker: hammer (its trade's working motion, hands meet the work at about 0.3 in front, 0.34-0.45 high), carry, idle.
Write final/<name>.spots.json: [{"x","z","y","yaw" (radians, 0 = facing +z), "clip", "what"}] in tiles from the plot centre, one file per level.
For the check put a plain grey stand-in person (0.81 high) on every spot in one extra picture final/spots.png. The stand-in never goes into the GLB.
