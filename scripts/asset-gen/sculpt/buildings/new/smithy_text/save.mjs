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
  const prim = (a, e) => d.createPrimitive().setAttribute('POSITION', A('VEC3', f.slice(a * 3, e * 3))).setAttribute('NORMAL', A('VEC3', f.slice((n + a) * 3, (n + e) * 3))).setAttribute('TEXCOORD_0', A('VEC2', f.slice(n * 6 + a * 2, n * 6 + e * 2))).setIndices(A('SCALAR', new Uint32Array(e - a).map((_, i) => i))).setMaterial(mat);
  const mv = m.moves ?? [], scene = d.createScene(), P = [prim(0, mv[0]?.start ?? n)]; scene.addChild(d.createNode(m.node).setMesh(d.createMesh(m.node).addPrimitive(P[0])));
  // moving parts: <name>_mount (fixed place and direction) > <name> (extras.wave/turn/swing, moved by the game) > <name>_mesh
  for (const w of mv) { const p = prim(w.start, w.end); P.push(p); scene.addChild(d.createNode(w.name + '_mount').setTranslation(w.pos).setRotation([0, Math.sin(w.yaw / 2), 0, Math.cos(w.yaw / 2)]).addChild(d.createNode(w.name).setExtras(w.extras).addChild(d.createNode(w.name + '_mesh').setMesh(d.createMesh(w.name).addPrimitive(p))))); }
  await d.transform(weld(), meshopt({ encoder: MeshoptEncoder, level: 'medium' })); await io.write(s + '.glb', d); console.log(s.split('/').pop(), fs.statSync(s + '.glb').size, 'bytes, tris', P.map((p) => p.getIndices().getCount() / 3).join('+'), 'verts', P.map((p) => p.getAttribute('POSITION').getCount()).join('+'));
}
