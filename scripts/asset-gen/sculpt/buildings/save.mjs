// save.mjs src.glb prefix out.glb : replaces geometry (prefix.v/.i/.c) and textures (prefix.tex.png/.nrm.png when present)
import fs from 'fs'; import { io, fn, ext, mo } from './io.mjs'; import { createRequire } from 'module'; const sharp = createRequire(process.cwd() + '/x.js')('sharp');
const a = process.argv.slice(2);
for (let q = 0; q < a.length; q += 3) { const [src, p, out] = a.slice(q, q + 3);
  const d = await io.read(src); await d.transform(fn.dequantize()); const nd = d.getRoot().listNodes().find((x) => x.getMesh()), pr = nd.getMesh().listPrimitives()[0];
  const rd = (f, T) => { const b = fs.readFileSync(f); return new T(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)); };
  const v = rd(p + '.v', Float32Array), I = rd(p + '.i', Uint32Array), N = v.length / 8, w = nd.getWorldMatrix(), s0 = Math.hypot(w[0], w[1], w[2]);
  const inv = (x, y, z) => [0, 1, 2].map((k) => (w[k * 4] * x + w[k * 4 + 1] * y + w[k * 4 + 2] * z) / (s0 * s0));
  const P = new Float32Array(N * 3), M = new Float32Array(N * 3), U = new Float32Array(N * 2);
  for (let i = 0; i < N; i++) { P.set(inv(v[i * 8] - w[12], v[i * 8 + 1] - w[13], v[i * 8 + 2] - w[14]), i * 3); const n = inv(v[i * 8 + 3], v[i * 8 + 4], v[i * 8 + 5]), l = Math.hypot(...n) || 1; M.set(n.map((x) => x / l), i * 3); U.set([v[i * 8 + 6], v[i * 8 + 7]], i * 2); }
  const buf = d.getRoot().listBuffers()[0], set = (s, A, t) => pr.getAttribute(s) && pr.setAttribute(s, d.createAccessor().setType(t).setArray(A).setBuffer(buf));
  set('POSITION', P, 'VEC3'); set('NORMAL', M, 'VEC3'); set('TEXCOORD_0', U, 'VEC2'); if (fs.existsSync(p + '.c') && pr.getAttribute('COLOR_0')) set('COLOR_0', rd(p + '.c', Float32Array), 'VEC4');
  pr.setIndices(d.createAccessor().setType('SCALAR').setArray(N < 65536 ? Uint16Array.from(I) : I).setBuffer(buf));
  const mt = pr.getMaterial(); for (const [e, t] of [['tex', mt.getBaseColorTexture()], ['nrm', mt.getNormalTexture()]]) if (t && fs.existsSync(`${p}.${e}.png`)) { const mime = t.getMimeType(), im = sharp(`${p}.${e}.png`); t.setImage(await (mime === 'image/webp' ? im.webp({ quality: 90 }) : im.jpeg({ quality: 90, chromaSubsampling: '4:4:4', mozjpeg: true })).toBuffer()); }
  await d.transform(fn.prune({ keepAttributes: true, keepLeaves: true, keepSolidTextures: true }), fn.reorder({ encoder: mo.MeshoptEncoder }), fn.quantize({ quantizePosition: 16, quantizeNormal: 12, quantizeTexcoord: 16 }));
  d.createExtension(ext.EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: ext.EXTMeshoptCompression.EncoderMethod.QUANTIZE });
  await io.write(out, d); console.log(out.split('/').pop(), pr.getIndices().getCount() / 3, fs.statSync(src).size, '->', fs.statSync(out).size); }
