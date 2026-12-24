// Joins the Python output with skeleton and clips of the existing figure into one GLB.
//   node scripts/asset-gen/sculpt/pack.mjs <work/name> <base Model> <out.glb> [jpeg quality: 90 or colour/normal, 88/78]
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dequantize, meshopt, prune } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
import sharp from 'sharp';
import fs from 'node:fs';

const [src, base, out, q = '90'] = process.argv.slice(2);
await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const d = JSON.parse(fs.readFileSync(`${src}.json`)), doc = await io.read(`public/models/characters/${base}.lod1.glb`); await doc.transform(dequantize());
const root = doc.getRoot(), buf = root.listBuffers()[0], skin = root.listSkins()[0], node = root.listNodes().find((n) => n.getMesh() && n.getSkin()), prim = node.getMesh().listPrimitives()[0];
for (const n of root.listNodes()) if (n.getMesh() && n !== node) n.getParentNode().dispose(); // tools of the serf
const byName = Object.fromEntries(root.listNodes().filter((n) => !n.isDisposed()).map((n) => [n.getName(), n]));
const acc = (type, a) => doc.createAccessor().setType(type).setArray(a).setBuffer(buf);
const inv = (m) => { // rotation * uniform scale + translation
  const s2 = m[0] ** 2 + m[1] ** 2 + m[2] ** 2, o = new Array(16).fill(0); o[15] = 1;
  for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) o[j * 4 + i] = m[i * 4 + j] / s2;
  for (let i = 0; i < 3; i++) o[12 + i] = -(o[i] * m[12] + o[4 + i] * m[13] + o[8 + i] * m[14]);
  return o;
};
for (const e of d.extra) {
  const n = doc.createNode(e.name); byName[e.parent].addChild(n); byName[e.name] = n; skin.addJoint(n);
  const S = 0.01, w = [S, 0, 0, 0, 0, S, 0, 0, 0, 0, S, 0, ...e.pos, 1], p = inv(byName[e.parent].getWorldMatrix()), l = new Array(16).fill(0);
  for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) for (let k = 0; k < 4; k++) l[c * 4 + r] += p[k * 4 + r] * w[c * 4 + k];
  n.setMatrix(l);
}
// mesh is stored in metres, so every inverse bind matrix is the inverse rest matrix
const ibm = new Float32Array(16 * d.names.length), joints = d.names.map((k) => byName[k]);
for (const j of skin.listJoints()) skin.removeJoint(j);
joints.forEach((j, i) => { skin.addJoint(j); ibm.set(inv(j.getWorldMatrix()), i * 16); });
skin.setInverseBindMatrices(acc('MAT4', ibm));
if (byName.Lids) byName.Lids.setScale([.001, .001, .001]);              // only shown while blinking
for (const s of prim.listSemantics()) prim.setAttribute(s, null);
prim.setAttribute('POSITION', acc('VEC3', new Float32Array(d.pos))).setAttribute('NORMAL', acc('VEC3', new Float32Array(d.nor))).setAttribute('TEXCOORD_0', acc('VEC2', new Float32Array(d.uv)))
  .setAttribute('JOINTS_0', acc('VEC4', new Uint8Array(d.joints))).setAttribute('WEIGHTS_0', acc('VEC4', new Float32Array(d.weights))).setIndices(acc('SCALAR', new Uint32Array(d.idx)));
if (d.tan) prim.setAttribute('TANGENT', acc('VEC4', new Float32Array(d.tan)));
const mat = prim.getMaterial(); mat.setName(src.split('/').pop());
if (!mat.getNormalTexture()) mat.setNormalTexture(doc.createTexture('normal'));
for (const [t, k] of [[mat.getBaseColorTexture(), 'color'], [mat.getNormalTexture(), 'normal']]) t.setImage(new Uint8Array(await sharp(`${src}.${k}.png`).removeAlpha().jpeg({ quality: Number(q.split('/')[k === 'color' ? 0 : 1] ?? q), mozjpeg: true, chromaSubsampling: '4:4:4' }).toBuffer())).setMimeType('image/jpeg');
const hideable = [...new Set(Object.values(d.clips).flatMap((c) => c.hide ?? []))];
for (const a of root.listAnimations()) if (!d.clips[a.getName()] || d.clips[a.getName()].replace) { for (const c of a.listChannels()) c.dispose(); for (const s of a.listSamplers()) s.dispose(); if (!d.clips[a.getName()]) a.dispose(); }
for (const [name, c] of Object.entries(d.clips)) {
  const a = root.listAnimations().find((x) => x.getName() === name) ?? doc.createAnimation(name), time = acc('SCALAR', new Float32Array(c.times)), ends = acc('SCALAR', new Float32Array([0, c.times.at(-1)]));
  for (const ch of a.listChannels()) if (!ch.getTargetNode() || ch.getTargetNode().isDisposed()) ch.dispose();
  const add = (n, path, input, values, size) => { const s = doc.createAnimationSampler().setInput(input).setOutput(acc(size, new Float32Array(values))).setInterpolation('LINEAR'); a.addSampler(s).addChannel(doc.createAnimationChannel().setTargetNode(byName[n]).setTargetPath(path).setSampler(s)); };
  for (const t of c.tracks) add(t.node, t.path, time, t.values, t.path === 'rotation' ? 'VEC4' : 'VEC3');
  for (const h of hideable) { const s = byName[h].getScale(), v = c.hide?.includes(h) ? [0, 0, 0] : s; add(h, 'scale', ends, [...v, ...v], 'VEC3'); }
}
await doc.transform(prune({ keepAttributes: true, keepLeaves: true }));
for (const a of root.listAccessors()) if (!a.listParents().some((p) => p.propertyType !== 'Root')) a.dispose();
await doc.transform(meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 16 }));
await io.write(out, doc);
console.log(out, d.idx.length / 3, 'triangles', joints.length, 'bones', (fs.statSync(out).size / 1024).toFixed(0), 'KB');
