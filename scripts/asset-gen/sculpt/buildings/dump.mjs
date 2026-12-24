// dump.mjs outdir files...  world-space float arrays + textures (tc missing -> colour)
import fs from 'fs'; import path from 'path'; import { io, fn } from './io.mjs';
const [o, ...fs_] = process.argv.slice(2);
for (const f of fs_) { const n = path.basename(f, '.glb'); const d = await io.read(f); await d.transform(fn.dequantize());
  const nd = d.getRoot().listNodes().find((x) => x.getMesh()), pr = nd.getMesh().listPrimitives()[0];
  const w = nd.getWorldMatrix(), s0 = Math.hypot(w[0], w[1], w[2]), g = (s) => pr.getAttribute(s), pos = g('POSITION'), N = pos.getCount(), out = new Float32Array(N * 8), e = [];
  const rot = (x, y, z) => [0, 1, 2].map((k) => (w[k] * x + w[4 + k] * y + w[8 + k] * z));
  for (let i = 0; i < N; i++) { pos.getElement(i, e); const a = rot(e[0], e[1], e[2]); for (let k = 0; k < 3; k++) out[i * 8 + k] = a[k] + w[12 + k]; g('NORMAL').getElement(i, e); out.set(rot(e[0], e[1], e[2]).map((x) => x / s0), i * 8 + 3); if (g('TEXCOORD_0')) { g('TEXCOORD_0').getElement(i, e); out.set(e.slice(0, 2), i * 8 + 6); } }
  fs.writeFileSync(`${o}/${n}.v`, Buffer.from(out.buffer)); fs.writeFileSync(`${o}/${n}.i`, Buffer.from(Uint32Array.from(pr.getIndices().getArray()).buffer));
  if (g('COLOR_0')) { const c = new Float32Array(N * 4); for (let i = 0; i < N; i++) { g('COLOR_0').getElement(i, e); c.set([e[0], e[1], e[2], e[3] ?? 1], i * 4); } fs.writeFileSync(`${o}/${n}.c`, Buffer.from(c.buffer)); }
  const m = pr.getMaterial(); if (m.getBaseColorTexture()) fs.writeFileSync(`${o}/${n}.tex`, m.getBaseColorTexture().getImage()); if (m.getNormalTexture()) fs.writeFileSync(`${o}/${n}.nrm`, m.getNormalTexture().getImage()); }
