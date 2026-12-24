// Install a finished figure (near + far file) into the game: animations only stay in the far file, clips and
// tools are entered in the manifest.
//
//   node scripts/asset-gen/install-figure.mjs <folder with <Model>.glb and <Model>.lod1.glb> <Model>
//
// Tools are separate meshes without a skin; each shows only in the clips of TOOL_CLIPS. An unknown tool is an error,
// so that nothing is carried around in every clip by accident.
import fs from 'node:fs';
import path from 'node:path';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { prune } from '@gltf-transform/functions';
import { CLIP_KEYS } from '../../src/render/characters.js';
import sharp from 'sharp';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';

const TOOL_CLIPS = { Axe: ['chop'], Pickaxe: ['mine'], Load: ['carry'], Hammer: ['hammer', 'build'], Hoe: ['hammer'], Soil: ['hammer'], Sword: ['attack'], Hilt: ['cheer', 'die', 'idle', 'run', 'walk'], Saw: ['hammer'], Work: ['hammer', 'build'], Rock: ['hammer'], Chisel: ['hammer'], Tool: ['hammer', 'build'], Quill: ['hammer', 'build'], Book: ['hammer', 'build'], Mast: ['hammer', 'build'], Vane: ['hammer', 'build'], Cups: ['hammer', 'build'], Arrow: ['attack'], Flask: ['idle', 'walk', 'run', 'cheer', 'die'], Spoon: ['hammer', 'build'], Purse: ['idle', 'walk', 'run', 'hammer', 'build', 'cheer', 'die'], Coin: ['hammer', 'build', 'carry'], FlaskLeft: ['idle', 'walk', 'run', 'cheer', 'die'], Bell: ['idle', 'walk', 'run', 'hammer', 'build', 'cheer', 'die'], Scales: ['hammer', 'build'], PanGoods: ['hammer', 'build'], PanWeight: ['hammer', 'build'], Weight: ['hammer', 'build'] };
// Weapons stay in the hand in every clip. A sword with a separate hilt (Nelia: sheathed outside the attack) does not.
const HELD = new Set(['Spear', 'Shield', 'Crossbow', 'Sword', 'Bow', 'Cane']);
const BUDGET = { near: 1.2e6, far: 0.35e6 }; // bytes per texture
const DIR = 'public/models/characters';

const [src, model] = process.argv.slice(2);
if (!src || !model) { console.error('usage: install-figure.mjs <folder> <Model>'); process.exit(1); }
await MeshoptDecoder.ready; await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });

/** Names of the separate tools: the node itself or its parent carries the name, the mesh is called <Tool>_mesh. */
const toolsOf = (doc) => doc.getRoot().listNodes().filter((n) => n.getMesh() && !n.getSkin())
  .map((n) => n.getParentNode()?.getName() && n.getName().startsWith(n.getParentNode().getName()) ? n.getParentNode().getName() : n.getName());

/** Recompress textures that are over the budget, never below quality 80. */
async function fitTextures(doc, budget) {
  for (const t of doc.getRoot().listTextures()) {
    if (t.getImage().length <= budget) continue;
    const src = Buffer.from(t.getImage());
    for (let q = 92; q >= 80; q -= 3) {
      const out = await sharp(src).jpeg({ quality: q, mozjpeg: true, chromaSubsampling: '4:4:4' }).toBuffer();
      if (out.length >= src.length) continue;
      t.setImage(new Uint8Array(out)).setMimeType('image/jpeg');
      if (out.length <= budget) break;
    }
  }
}

const near = await io.read(path.join(src, `${model}.glb`));
const far = await io.read(path.join(src, `${model}.lod1.glb`));
// A leftover bone with the name of a tool would be taken for the tool: the game looks the parts up by name.
for (const doc of [near, far]) {
  const names = new Set(toolsOf(doc));
  for (const n of doc.getRoot().listNodes()) {
    if (names.has(n.getName()) && !n.getMesh() && !n.listChildren().some((c) => c.getMesh())) n.setName(`${n.getName()}Bone`);
  }
}
const clips = far.getRoot().listAnimations().map((a) => a.getName()).sort();
if (!clips.includes('idle') || !clips.includes('walk')) throw new Error(`${model}: far file has no idle/walk`);
const known = new Set([...CLIP_KEYS, ...Object.values(JSON.parse(fs.readFileSync(`${DIR}/manifest.json`, 'utf8')).models).flatMap((m) => Object.keys(m.clips ?? {}))]);
const tools = [...new Set(toolsOf(far))].sort();
const missing = tools.filter((t) => !toolsOf(near).includes(t));
if (missing.length) throw new Error(`${model}: only in the far file: ${missing}`);

for (const a of near.getRoot().listAnimations()) {
  a.listChannels().forEach((c) => c.dispose());
  a.listSamplers().forEach((s) => s.dispose());
  a.dispose();
}
await near.transform(prune({ keepLeaves: true, keepAttributes: true }));

const file = `${DIR}/manifest.json`, manifest = JSON.parse(fs.readFileSync(file, 'utf8'));
const def = manifest.models[model] ??= { lods: 1, height: 0.81, teamMarker: true };
def.clips = Object.fromEntries(clips.filter((c) => known.has(c)).map((c) => [c, c]));
for (const c of Object.keys(def.clipHide ?? {})) def.clips[c] = c; // derived clips are not in the file
delete def.props;
for (const t of tools) {
  // An axe is a tool for the serf and a weapon for the bandit, who has no work clips
  const weapon = HELD.has(t) || (t === 'Axe' && !clips.includes('hammer'));
  let on = weapon && !(t === 'Sword' && tools.includes('Hilt')) ? Object.keys(def.clips) : TOOL_CLIPS[t]?.filter((c) => clips.includes(c) || c === 'build');
  if (on && !on.length) on = ['hammer']; // the miner swings the pickaxe in the common work clip, he has no `mine`
  if (!on) throw new Error(`${model}: unknown tool ${t}, add it to TOOL_CLIPS`);
  (def.props ??= {})[t] = on;
}
// A load that is part of the body mesh (bone prop_*, only grown in `carry`): nothing for `props`, but the game must know of it.
const grown = (clip, bone) => {
  const a = far.getRoot().listAnimations().find((x) => x.getName() === clip);
  const c = a?.listChannels().find((x) => x.getTargetNode() === bone && x.getTargetPath() === 'scale');
  return c ? c.getSampler().getOutput().getElement(0, [])[0] > 0.01 : true;
};
const loads = far.getRoot().listNodes().filter((n) => n.getName().startsWith('prop_') && grown('carry', n) && !grown('walk', n) && clips.includes('carry'));
if (loads.length) def.load = true; else delete def.load;
await fitTextures(near, BUDGET.near);
await fitTextures(far, BUDGET.far);
await io.write(`${DIR}/${model}.glb`, near);
await io.write(`${DIR}/${model}.lod1.glb`, far);
fs.writeFileSync(file, JSON.stringify(manifest, null, 2) + '\n');
console.log(model, `${(fs.statSync(`${DIR}/${model}.glb`).size / 1e6).toFixed(2)} MB near`, 'clips:', clips.join(' '), '| tools:', tools.join(' ') || 'none');
