// Pictures of relief.py → GLB: only the pictures change, shapes, nodes and moving parts stay.  usage: node pack.mjs <folder of the GLB files> <work folder> <output folder> name…
import fs from 'node:fs';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTTextureWebP } from '@gltf-transform/extensions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
import sharp from 'sharp';

/** WebP quality per picture */
const Q = { color: 90, normal: 82, mask: 72 };
const plain = process.argv.includes('--no-mask');
const [src, work, out, ...names] = process.argv.slice(2).filter((a) => a !== '--no-mask');
await MeshoptDecoder.ready; await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
fs.mkdirSync(out, { recursive: true });
const webp = async (file, quality) => new Uint8Array(await sharp(file).webp({ quality, smartSubsample: true, effort: 6 }).toBuffer());
const set = async (tex, file, quality) => tex.setMimeType('image/webp').setImage(await webp(file, quality));
for (const n of names) for (const lv of ['', '.lod1', '.lod2']) {
  const file = `${src}/${n}${lv}.glb`, k = `${work}/${n}${lv}`;
  if (!fs.existsSync(file)) continue;
  const doc = await io.read(file), root = doc.getRoot(), mat = root.listMaterials()[0];
  if (fs.existsSync(`${k}_color.png`)) await set(mat.getBaseColorTexture(), `${k}_color.png`, Q.color);
  if (fs.existsSync(`${k}_normal.png`)) {
    mat.setNormalTexture(await set(mat.getNormalTexture() ?? doc.createTexture('normal'), `${k}_normal.png`, Q.normal));
  }
  if (!plain && fs.existsSync(`${k}_mask.png`)) {
    // red: gives light (read by src/render/snow.js), green: roughness, blue: metal as usual in glTF
    mat.setMetallicRoughnessTexture(await set(doc.createTexture('mask'), `${k}_mask.png`, Q.mask)).setRoughnessFactor(1).setMetallicFactor(1);
  }
  doc.createExtension(EXTTextureWebP).setRequired(true);
  for (const i of [mat.getNormalTextureInfo(), mat.getMetallicRoughnessTextureInfo()]) i?.setMagFilter(9729).setMinFilter(9987);
  root.getAsset().extras = { ...root.getAsset().extras, relief: 1 }; // relief.mjs then takes the source from git
  await io.write(`${out}/${n}${lv}.glb`, doc);
  console.log(n + lv, fs.statSync(file).size, '→', fs.statSync(`${out}/${n}${lv}.glb`).size, root.listTextures().map((t) => `${t.getName()} ${t.getImage().length}`).join(', '));
}
