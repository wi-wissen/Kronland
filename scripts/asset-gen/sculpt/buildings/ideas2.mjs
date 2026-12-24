// One concept image (all levels of a building) with a given image model:
// IDEAS=<folder> NODE_USE_ENV_PROXY=1 node ideas2.mjs <model> <smithy|claypit> <output name>
import fs from 'fs'; import { createRequire } from 'module';
const S=process.env.IDEAS+'/'; // folder with cloud/ (unpacked concept images) and ideas/ (output) const R=createRequire(process.cwd()+'/x.js'); const sharp=R('sharp');
const T={
smithy:`A BLACKSMITH'S FORGE, two upgrade levels side by side, level 1 left, level 2 right, same scale.
Signature, readable at one glance from high above among many other buildings: soot-black slate roof patched with iron plates, a massive chimney, glowing orange fire open to the front.
Level 1: a half open timber shed with a low black roof beside a round stone forge with glowing coals under a stone hood; one big anvil on a tree stump; water trough; coal heap; tongs and hammers hanging on a beam.
Level 2: clearly wider, taller and mightier: a stone smithy with a steep, slightly sagging soot-black roof, heavy oak beams, a big square chimney that widens at the bottom into a huge open hearth with glowing fire facing the front yard, large leather bellows worked by a wooden beam, two anvils, a rack with finished swords, shields and horseshoes, coal bunker, quenching barrel. Something of level 1 stays recognisable in level 2.`,
claypit:`A CLAY PIT, three upgrade levels side by side, level 1 left, level 3 right, same scale. Clay is dug DOWNWARDS out of a flat green meadow. It must read as a real HOLE in the grass with depth, never as a block of clay standing on the ground: the meadow surface runs flat right up to the irregular organic rim, turf breaks off over orange-brown clay, walls with spade marks, darker wet shiny clay towards the bottom, a puddle at the lowest point.
Level 1: a round, shallow pit, one tripod winch of rough poles with rope and bucket over it, a short ladder, two baskets of clay, a spade stuck in the rim.
Level 2: wider and deeper with one terrace, plank ramp, sturdier winch with crank and a small wooden shingle roof, wheelbarrow, a row of clay lumps drying on a board.
Level 3: big, two terraces spiralling down with plank ramps, a big timber treadwheel hoist spanning the pit as the landmark, hanging clay tub, small open drying shed with silvery wooden shingles at the rim with stacked clay blocks.`};
const [model,k,out]=process.argv.slice(2);
const bg=k==='claypit'?'The whole image is one continuous flat green meadow seen from above, the pits are cut into it; no frame, no tiles, no diorama edges.':'Plain light grey background, no base plate, no ground slab, no plot tile: walls, posts and props stand directly on the background with only a soft contact shadow.';
const p=`${T[k]}
One small cloth flag per level in pure magenta (#FF00FF); no other magenta, pink, purple or blue.
${bg}
Style: the attached image shows a house of the same game. Take ONLY the general style from it (hand-painted storybook 3D game asset, chunky beams with rounded ends, bevels, painted shading, warm natural colours, level of detail), not its design or its red roof. Isometric three-quarter view from above (about 40 degrees). No people, no smoke, no text, no labels.`;
const ref=await sharp(S+'cloud/buildings/house2/concept.jpg').resize(768).png().toBuffer();
const r=await fetch('https://openrouter.ai/api/v1/images',{method:'POST',headers:{'Content-Type':'application/json',Authorization:'Bearer '+(process.env.OPENROUTER_API_KEY||'sk-or-v1-dummy')},body:JSON.stringify({model,prompt:p,n:1,aspect_ratio:k==='claypit'?'21:9':'16:9',input_references:[{type:'image_url',image_url:{url:'data:image/png;base64,'+ref.toString('base64')}}]})});
const t=await r.text(); if(!r.ok){console.log(model,k,r.status,t.slice(0,300));process.exit(1);} const j=JSON.parse(t); fs.writeFileSync(`${S}ideas/${out}.png`,Buffer.from(j.data[0].b64_json,'base64')); console.log(model,k,j.usage?.cost);
