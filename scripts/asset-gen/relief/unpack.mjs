// Finished building GLB → raw arrays and pictures for relief.py.  usage: node unpack.mjs <folder of the GLB files> <work folder> name…
import fs from 'node:fs';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';

const [src, work, ...names] = process.argv.slice(2);
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
fs.mkdirSync(work, { recursive: true });
for (const n of names) for (const lv of ['', '.lod1', '.lod2']) {
  const file = `${src}/${n}${lv}.glb`;
  if (!fs.existsSync(file)) continue;
  const root = (await io.read(file)).getRoot(), k = `${work}/${n}${lv}`, meshes = [];
  const out = [];
  for (const node of root.listNodes()) for (const p of node.getMesh()?.listPrimitives() ?? []) {
    const m = node.getWorldMatrix(), pos = p.getAttribute('POSITION'), nor = p.getAttribute('NORMAL'), uv = p.getAttribute('TEXCOORD_0'), ix = p.getIndices();
    if (!uv || !nor) continue;
    const count = ix ? ix.getCount() : pos.getCount(), a = new Float32Array(count * 8), v = [], w = [], t = [];
    // normals: inverse scale (the matrices hold uniform scales and turns only)
    for (let i = 0; i < count; i++) {
      const j = ix ? ix.getScalar(i) : i;
      pos.getElement(j, v); nor.getElement(j, w); uv.getElement(j, t);
      for (let r = 0; r < 3; r++) {
        a[i * 8 + r] = m[r] * v[0] + m[4 + r] * v[1] + m[8 + r] * v[2] + m[12 + r];
        a[i * 8 + 3 + r] = m[r] * w[0] + m[4 + r] * w[1] + m[8 + r] * w[2];
      }
      a[i * 8 + 6] = t[0]; a[i * 8 + 7] = t[1];
    }
    meshes.push({ node: node.getName(), count });
    out.push(Buffer.from(a.buffer));
  }
  fs.writeFileSync(`${k}.bin`, Buffer.concat(out));
  const mat = root.listMaterials()[0], color = mat?.getBaseColorTexture(), normal = mat?.getNormalTexture();
  if (color) fs.writeFileSync(`${k}_color.jpg`, color.getImage());
  if (normal) fs.writeFileSync(`${k}_normal.jpg`, normal.getImage());
  fs.writeFileSync(`${k}.json`, JSON.stringify({ meshes, color: !!color, normal: !!normal }));
}
