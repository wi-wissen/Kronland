// node rocks.mjs: out/rocks.* -> out/rocks.glb: one mesh per model and level, all on one atlas (meshopt, WebP)
import { createRequire } from 'module'; import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const R = createRequire((process.env.REPO || process.cwd()) + '/x.js'), imp = (m) => import(R.resolve(m)), D = path.join(path.dirname(fileURLToPath(import.meta.url)), 'out');
const { Document, NodeIO } = await imp('@gltf-transform/core'), { ALL_EXTENSIONS, EXTTextureWebP } = await imp('@gltf-transform/extensions'), { meshopt } = await imp('@gltf-transform/functions'), { MeshoptEncoder } = await imp('meshoptimizer'), sharp = (await imp('sharp')).default;
await MeshoptEncoder.ready; const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder });
const d = new Document(), bf = d.createBuffer(), sc = d.createScene(), b = fs.readFileSync(`${D}/rocks.bin`), A = (t, a) => d.createAccessor().setType(t).setArray(a).setBuffer(bf);
d.createExtension(EXTTextureWebP).setRequired(true);
const tex = async (k, q, w = 1024) => d.createTexture(k).setMimeType('image/webp').setImage(new Uint8Array(await sharp(`${D}/rocks_${k}.png`).resize(w, w, { kernel: 'lanczos3' }).webp({ quality: q, effort: 6, smartSubsample: true }).toBuffer()));
const mat = d.createMaterial('rocks').setMetallicFactor(0).setRoughnessFactor(0.9).setBaseColorTexture(await tex('color', +(process.env.QC || 85))).setNormalTexture(await tex('normal', +(process.env.QN || 74), +(process.env.WN || 512)));
for (const i of [mat.getNormalTextureInfo(), mat.getBaseColorTextureInfo()]) i.setMagFilter(9729).setMinFilter(9987);
for (const m of JSON.parse(fs.readFileSync(`${D}/rocks.json`))) {
  let at = m.at; const f = (n, T = Float32Array) => { const v = new T(b.buffer.slice(b.byteOffset + at, b.byteOffset + at + n * 4)); at += n * 4; return v; };
  const p = d.createPrimitive().setAttribute('POSITION', A('VEC3', f(m.n * 3))).setAttribute('NORMAL', A('VEC3', f(m.n * 3))).setAttribute('TEXCOORD_0', A('VEC2', f(m.n * 2))).setIndices(A('SCALAR', new Uint16Array(f(m.tris * 3, Uint32Array)))).setMaterial(mat);
  sc.addChild(d.createNode(m.name).setMesh(d.createMesh(m.name).addPrimitive(p)));
}
await d.transform(meshopt({ encoder: MeshoptEncoder, level: 'medium' })); await io.write(`${D}/rocks.glb`, d);
console.log('rocks.glb', fs.statSync(`${D}/rocks.glb`).size, 'bytes, textures', mat.getBaseColorTexture().getImage().length, mat.getNormalTexture().getImage().length);
