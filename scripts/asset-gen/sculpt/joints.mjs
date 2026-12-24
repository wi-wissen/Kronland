// How far do the joints of the figures sit beside the body? Prints the offset in cm per joint, worst elbow first.
// Knees are only a hint: long skirts and tunics hang on the leg bones and shift the middle.
//   node scripts/asset-gen/sculpt/joints.mjs [Model ...]
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dequantize } from '@gltf-transform/functions';
import { MeshoptDecoder } from 'meshoptimizer';
import fs from 'node:fs';

const DIR = 'public/models/characters/';
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const names = process.argv.slice(2).length ? process.argv.slice(2) : fs.readdirSync(DIR).filter((f) => /^[^.]+\.glb$/.test(f) && f !== 'Horse.glb').map((f) => f.slice(0, -4));
const sub = (a, b) => a.map((x, i) => x - b[i]), dot = (a, b) => a.reduce((s, x, i) => s + x * b[i], 0), len = (a) => Math.sqrt(dot(a, a));
const mul = (a, b) => { const o = new Array(16).fill(0); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) for (let k = 0; k < 4; k++) o[c * 4 + r] += a[k * 4 + r] * b[c * 4 + k]; return o; };
const LIMBS = [['ForeArm', 'Arm', 'Hand'], ['Leg', 'UpLeg', 'Foot']];
const rows = [];
for (const name of names) {
  const doc = await io.read(`${DIR}${name}.glb`); await doc.transform(dequantize());
  const node = doc.getRoot().listNodes().find((n) => n.getMesh() && n.getSkin()), prim = node.getMesh().listPrimitives()[0], joints = node.getSkin().listJoints();
  const M = mul(joints[0].getWorldMatrix(), node.getSkin().getInverseBindMatrices().getElement(0, [])), P = prim.getAttribute('POSITION'), W = prim.getAttribute('WEIGHTS_0'), Q = prim.getAttribute('JOINTS_0');
  const at = Object.fromEntries(joints.map((j) => [j.getName(), j.getWorldMatrix().slice(12, 15)])), idx = Object.fromEntries(joints.map((j, i) => [j.getName(), i]));
  const verts = Array.from({ length: P.getCount() }, (_, i) => { const p = P.getElement(i, []); return { p: [0, 1, 2].map((r) => M[r] * p[0] + M[4 + r] * p[1] + M[8 + r] * p[2] + M[12 + r]), w: W.getElement(i, []), j: Q.getElement(i, []) }; });
  const row = { name };
  for (const [mid, up, low] of LIMBS) for (const side of ['Left', 'Right']) {
    const c = at[side + mid], d = sub(at[side + low], at[side + up]), l = len(d), u = d.map((x) => x / l), own = [idx[side + mid], idx[side + up]];
    const ring = verts.filter((v) => Math.abs(dot(sub(v.p, c), u)) < .03 && v.w.reduce((s, w, k) => s + (own.includes(v.j[k]) ? w : 0), 0) > .8);
    if (ring.length < 8) { row[side[0] + mid] = null; continue; }
    const lo = [9, 9, 9], hi = [-9, -9, -9]; for (const v of ring) for (let k = 0; k < 3; k++) { lo[k] = Math.min(lo[k], v.p[k]); hi[k] = Math.max(hi[k], v.p[k]); }
    const off = sub(lo.map((x, k) => (x + hi[k]) / 2), c), along = dot(off, u); row[side[0] + mid] = len(off.map((x, k) => x - along * u[k])) * 100;
  }
  row.elbow = Math.max(row.LForeArm ?? 0, row.RForeArm ?? 0); rows.push(row);
}
rows.sort((a, b) => b.elbow - a.elbow);
console.log('figure'.padEnd(16), ['elbow', 'LForeArm', 'RForeArm', 'LLeg', 'RLeg'].map((k) => k.padStart(9)).join(''));
for (const r of rows) console.log(r.name.padEnd(16), ['elbow', 'LForeArm', 'RForeArm', 'LLeg', 'RLeg'].map((k) => (r[k] == null ? '-' : r[k].toFixed(1)).padStart(9)).join(''));
