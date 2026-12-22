// Skeleton, clips (resampled) and near mesh of an existing figure as plain JSON/PNG for the Python steps.
//   node scripts/asset-gen/sculpt/extract.mjs <Model> <outDir>
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dequantize } from '@gltf-transform/functions';
import { MeshoptDecoder } from 'meshoptimizer';
import sharp from 'sharp';
import fs from 'node:fs';

const [model, out] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true });
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const read = async (f) => { const d = await io.read(f); await d.transform(dequantize()); return d; };
const arr = (a) => { const o = [], t = []; for (let i = 0; i < a.getCount(); i++) { a.getElement(i, t); o.push(...t); } return o; };
const doc = await read(`public/models/characters/${model}.lod1.glb`), root = doc.getRoot();
const nodes = root.listNodes().filter((n) => !n.getMesh()).map((n) => ({ name: n.getName(), parent: n.getParentNode()?.getName() ?? null, t: n.getTranslation(), r: n.getRotation(), s: n.getScale(), world: n.getWorldMatrix() }));
const joints = root.listSkins()[0].listJoints().map((n) => n.getName());
const clips = {};
for (const a of root.listAnimations()) {
  clips[a.getName()] = a.listChannels().map((c) => ({ node: c.getTargetNode().getName(), path: c.getTargetPath(), times: arr(c.getSampler().getInput()), values: arr(c.getSampler().getOutput()) }));
}
const pos = Object.fromEntries(nodes.map((n) => [n.name, n.world.slice(12, 15)]));
fs.writeFileSync(`${out}/${model}.skel.json`, JSON.stringify({ joints, pos, parent: Object.fromEntries(nodes.map((n) => [n.name, n.parent])), nodes, clips }));
const near = await read(`public/models/characters/${model}.glb`), nn = near.getRoot().listNodes().find((n) => n.getMesh() && n.getSkin()), p = nn.getMesh().listPrimitives()[0];
const J0 = nn.getSkin().listJoints()[0].getWorldMatrix(), I0 = nn.getSkin().getInverseBindMatrices().getElement(0, []);
const mul = (a, b) => { const o = new Array(16).fill(0); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) for (let k = 0; k < 4; k++) o[c * 4 + r] += a[k * 4 + r] * b[c * 4 + k]; return o; };
const toWorld = mul(J0, I0); // mesh space -> rest pose in metres
const nj = nn.getSkin().listJoints().map((n) => n.getName());
fs.writeFileSync(`${out}/${model}.near.json`, JSON.stringify({ joints: nj, toWorld, idx: [...p.getIndices().getArray()], ...Object.fromEntries(p.listSemantics().map((s) => [s, arr(p.getAttribute(s))])) }));
for (const [k, t] of [['color', p.getMaterial().getBaseColorTexture()], ['normal', p.getMaterial().getNormalTexture()]]) if (t) await sharp(Buffer.from(t.getImage())).png().toFile(`${out}/${model}.${k}.png`);
console.log(model, Object.entries(clips).map(([k, v]) => `${k}:${v[0].times.length}/${v[0].times.at(-1).toFixed(2)}`).join(' '));
