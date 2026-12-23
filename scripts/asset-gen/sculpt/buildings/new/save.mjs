// node save.mjs out/farm2 … : raw arrays + PNGs -> GLB like the game files (weld, meshopt medium, mozjpeg)
import { createRequire } from 'module'; import fs from 'fs'; const R = createRequire((process.env.REPO || process.cwd()) + '/x.js'); const imp = (m) => import(R.resolve(m));
const { Document, NodeIO } = await imp('@gltf-transform/core'), { ALL_EXTENSIONS } = await imp('@gltf-transform/extensions'), { weld, meshopt } = await imp('@gltf-transform/functions'), { MeshoptEncoder, MeshoptDecoder } = await imp('meshoptimizer'), sharp = (await imp('sharp')).default;
await MeshoptEncoder.ready; const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
for (const s of process.argv.slice(2)) {
  const m = JSON.parse(fs.readFileSync(s + '.json')), b = fs.readFileSync(s + '.bin'), f = new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)), n = m.n;
  const d = new Document(), bf = d.createBuffer(), A = (t, a) => d.createAccessor().setType(t).setArray(a).setBuffer(bf);
  const mat = d.createMaterial(m.material).setDoubleSided(true).setMetallicFactor(0).setRoughnessFactor(0.85); const tex = async (k, q, ch) => { const t = d.createTexture(m.names?.[k] ?? k).setMimeType('image/jpeg').setImage(new Uint8Array(await sharp(`${s}_${k}.png`).jpeg({ quality: q, mozjpeg: true, chromaSubsampling: ch }).toBuffer())); return t; };
  if (m.normal) mat.setNormalTexture(await tex('normal', m.qn ?? 85, '4:2:0')); if (m.color) mat.setBaseColorTexture(await tex('color', m.q ?? 85, m.chroma ?? '4:2:0'));
  for (const i of [mat.getNormalTextureInfo(), mat.getBaseColorTextureInfo()]) i?.setMagFilter(9729).setMinFilter(9987);
  const p = d.createPrimitive().setAttribute('POSITION', A('VEC3', f.slice(0, n * 3))).setAttribute('NORMAL', A('VEC3', f.slice(n * 3, n * 6))).setAttribute('TEXCOORD_0', A('VEC2', f.slice(n * 6, n * 8))).setIndices(A('SCALAR', new Uint32Array(n).map((_, i) => i))).setMaterial(mat);
  d.createScene().addChild(d.createNode(m.node).setMesh(d.createMesh(m.node).addPrimitive(p)));
  await d.transform(weld(), meshopt({ encoder: MeshoptEncoder, level: 'medium' })); await io.write(s + '.glb', d); console.log(s.split('/').pop(), fs.statSync(s + '.glb').size, 'bytes, tris', p.getIndices().getCount() / 3, 'verts', p.getAttribute('POSITION').getCount());
}
