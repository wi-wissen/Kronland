// node pack.mjs [cart|cart_broken]: out/<model>{,.lod1,.lod2}.* -> out/*.glb (weld, meshopt, WebP). lod1 takes the material of the original in the game.
import { createRequire } from 'module'; import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const R = createRequire((process.env.REPO || process.cwd()) + '/x.js'), imp = (m) => import(R.resolve(m)), D = path.join(path.dirname(fileURLToPath(import.meta.url)), 'out');
const { Document, NodeIO } = await imp('@gltf-transform/core'), { ALL_EXTENSIONS, EXTTextureWebP } = await imp('@gltf-transform/extensions'), { weld, meshopt } = await imp('@gltf-transform/functions'), { MeshoptEncoder } = await imp('meshoptimizer'), sharp = (await imp('sharp')).default;
await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder });
/** picture -> [WebP quality, edge length] */
const MODEL = process.argv[2] ?? 'cart', PICTURES = { [MODEL]: { color: [82, 1024], normal: [70, 1024], mask: [70, 256] }, [`${MODEL}.lod1`]: {}, [`${MODEL}.lod2`]: { color: [84, 256] } };
for (const [name, pics] of Object.entries(PICTURES)) {
  const m = JSON.parse(fs.readFileSync(`${D}/${name}.json`)), b = fs.readFileSync(`${D}/${name}.bin`), f = new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)), n = m.n;
  const d = new Document(), bf = d.createBuffer(), A = (t, a) => d.createAccessor().setType(t).setArray(a).setBuffer(bf), mat = d.createMaterial('cart').setDoubleSided(true).setMetallicFactor(0).setRoughnessFactor(0.86);
  const tex = async (k) => { const [q, w] = pics[k]; return d.createTexture(k).setMimeType('image/webp').setImage(new Uint8Array(await sharp(`${D}/${name}_${k}.png`).resize(w, w, { kernel: 'lanczos3' }).webp({ quality: q, effort: 6, smartSubsample: true }).toBuffer())); };
  if (pics.color) { d.createExtension(EXTTextureWebP).setRequired(true); mat.setBaseColorTexture(await tex('color')); }
  if (pics.normal) mat.setNormalTexture(await tex('normal'));
  // red: gives light (src/render/snow.js), green: roughness, blue: metal
  if (pics.mask) mat.setMetallicRoughnessTexture(await tex('mask')).setMetallicFactor(1).setRoughnessFactor(1);
  for (const i of [mat.getNormalTextureInfo(), mat.getBaseColorTextureInfo(), mat.getMetallicRoughnessTextureInfo()]) i?.setMagFilter(9729).setMinFilter(9987);
  const p = d.createPrimitive().setAttribute('POSITION', A('VEC3', f.slice(0, n * 3))).setAttribute('NORMAL', A('VEC3', f.slice(n * 3, n * 6))).setAttribute('TEXCOORD_0', A('VEC2', f.slice(n * 6, n * 8))).setIndices(A('SCALAR', new Uint32Array(n).map((_, i) => i))).setMaterial(mat);
  d.createScene().addChild(d.createNode('cart').setMesh(d.createMesh('cart').addPrimitive(p)));
  await d.transform(weld(), meshopt({ encoder: MeshoptEncoder, level: 'medium' }));
  await io.write(`${D}/${name}.glb`, d);
  console.log(name, fs.statSync(`${D}/${name}.glb`).size, 'bytes,', p.getIndices().getCount() / 3, 'triangles,', d.getRoot().listTextures().map((t) => `${t.getName()} ${t.getImage().length}`).join(', '));
}
