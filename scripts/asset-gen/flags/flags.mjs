// Flags that are part of the building mesh → the cloth of all other houses on a node of its own, so that src/render/wave.js can
// turn it into the wind (docs/MODELLE.md#fahnen-heraustrennen-flags).
//   node scripts/asset-gen/flags/flags.mjs [name…] [--in public/models/buildings] [--out public/models/buildings] [--check]
// Place, size and direction come from the old cloth (the player colour in the texture), so do the texels. Near model and lod1 get the nodes
// flag_mount › flag (extras.wave) › flag_mesh; the far model stays one piece, its cloth is a loose patch there. Models done before are skipped.
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
import sharp from 'sharp';

/** Models with a flag in the mesh. pole: radius of the mast (model units) and at: its place, where the cloth is welded to it; otherwise the cloth is loose. */
export const WELDED = {
  castle: {}, castle2: {}, castle3: {}, tower3: {}, clay_mine: {}, clay_mine2: {}, clay_mine3: {},
  tower: { pole: 0.022, at: [0, 0] }, tower2: { pole: 0.022, at: [0, 0] },
};
const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf(k); return i < 0 ? d : args.splice(i, 2)[1]; };
const src = opt('--in', 'public/models/buildings'), out = opt('--out', src), check = args.includes('--check');
const names = args.filter((a) => a !== '--check');
await MeshoptDecoder.ready; await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const sub = (a, b) => a.map((v, i) => v - b[i]), dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const len = (a) => Math.hypot(...a), unit = (a) => a.map((v) => v / (len(a) || 1));

/** The common cloth: t along (0 at the pole), h up (−½…½), d sideways, normal in the same axes */
async function commonCloth() {
  const root = (await io.read('public/models/buildings/house.glb')).getRoot(), n = root.listNodes().find((x) => x.getName() === 'flag_mesh'), p = n.getMesh().listPrimitives()[0];
  const m = n.getMatrix(), pos = p.getAttribute('POSITION'), nor = p.getAttribute('NORMAL'), v = [], q = [];
  for (let i = 0; i < pos.getCount(); i++) { const a = pos.getElement(i, []); v.push([0, 1, 2].map((c) => m[c * 5] * a[c] + m[12 + c])); q.push(unit(nor.getElement(i, []))); }
  const lo = [0, 1, 2].map((c) => Math.min(...v.map((a) => a[c]))), hi = [0, 1, 2].map((c) => Math.max(...v.map((a) => a[c])));
  const L = hi[0] - lo[0], H = hi[1] - lo[1];
  return { v: v.map((a) => ({ t: (a[0] - lo[0]) / L, h: (a[1] - (lo[1] + hi[1]) / 2) / H, d: a[2] / L })), n: q, index: [...p.getIndices().getArray()] };
}

/** Largest upright rectangle of true cells that is no narrow strip: [x0, y0, x1, y1] (inclusive) */
function largestRect(mask, w, h) {
  const up = new Int32Array(w); let best = [0, 0, 0, 0], area = 0;
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) up[x] = mask[y * w + x] ? up[x] + 1 : 0;
    for (let x = 0; x < w; x++) {
      if (!up[x] || up[x] * w <= area) continue;
      let low = up[x];
      for (let e = x; e < w && up[e]; e++) { low = Math.min(low, up[e]); const wide = e - x + 1, worth = low * wide * Math.min(1, wide / low, (3 * low) / wide); if (worth > area) { area = worth; best = [x, y - low + 1, e, y]; } }
    }
  }
  return best;
}

async function split(name, lv, cloth, known) {
  const file = `${src}/${name}${lv}.glb`, doc = await io.read(file), root = doc.getRoot();
  if (root.listNodes().some((n) => n.getName() === 'flag') || root.getAsset().extras?.flag) { console.log(name + lv, 'done before'); return known; }
  const tex = root.listMaterials()[0].getBaseColorTexture() ?? (await io.read(`${src}/${name}.glb`)).getRoot().listMaterials()[0].getBaseColorTexture();
  const { data, info: { width: W, height: H } } = await sharp(tex.getImage()).removeAlpha().raw().toBuffer({ resolveWithObject: true });
  const team = (k) => data[k] > 1.6 * data[k + 1] && data[k + 2] > 1.4 * data[k + 1] && data[k] > 90;
  const node = root.listNodes().find((n) => n.getMesh()), prim = node.getMesh().listPrimitives()[0], m = node.getWorldMatrix();
  const P = prim.getAttribute('POSITION'), N = prim.getAttribute('NORMAL'), T = prim.getAttribute('TEXCOORD_0'), idx = prim.getIndices().getArray(), tris = idx.length / 3;
  const at = (i) => { const a = P.getElement(i, []); return [0, 1, 2].map((c) => m[c] * a[0] + m[4 + c] * a[1] + m[8 + c] * a[2] + m[12 + c]); };
  // back into the mesh: the matrices hold a turn and one scale
  const s2 = m[0] ** 2 + m[1] ** 2 + m[2] ** 2, back = (v) => [0, 1, 2].map((c) => (m[c * 4] * v[0] + m[c * 4 + 1] * v[1] + m[c * 4 + 2] * v[2]) / s2);
  const inMesh = (v) => back(v.map((x, c) => x - m[12 + c]));
  const texel = (u, v) => (Math.min(H - 1, Math.max(0, Math.floor(v * H))) * W + Math.min(W - 1, Math.max(0, Math.floor(u * W)))) * 3;
  // share of the player colour per triangle; tinted: its shimmer on the mast
  const share = new Float32Array(tris), tinted = new Uint8Array(tris), mid = [];
  for (let t = 0; t < tris; t++) {
    const uv = [0, 1, 2].map((c) => T.getElement(idx[t * 3 + c], [])), v = [0, 1, 2].map((c) => at(idx[t * 3 + c]));
    mid.push([0, 1, 2].map((c) => (v[0][c] + v[1][c] + v[2][c]) / 3));
    for (const w of [[1 / 3, 1 / 3, 1 / 3], [0.7, 0.15, 0.15], [0.15, 0.7, 0.15], [0.15, 0.15, 0.7]]) {
      const k = texel(dot(w, uv.map((a) => a[0])), dot(w, uv.map((a) => a[1])));
      if (team(k)) share[t] += 0.25;
      if (data[k + 2] > data[k + 1] * 0.8 && data[k] > data[k + 1] * 1.75) tinted[t] = 1;
    }
  }
  // the mast: whatever else stands at the height of the cloth, close to one of its ends
  const near = Array.from({ length: tris }, (_, t) => t).filter((t) => share[t] >= 0.75);
  let pole = known?.pole ?? WELDED[name].at;
  if (!pole) {
    const c = [0, 1, 2].map((k) => near.reduce((s, t) => s + mid[t][k], 0) / near.length), y = near.map((t) => mid[t][1]), lo = Math.min(...y), hi = Math.max(...y), size = Math.max(...near.map((t) => Math.hypot(mid[t][0] - c[0], mid[t][2] - c[2])));
    const other = Array.from({ length: P.getCount() }, (_, i) => i).filter((i) => !team(texel(...T.getElement(i, [])))).map(at).filter((v) => v[1] > lo && v[1] < hi + (hi - lo) * 0.3 && Math.hypot(v[0] - c[0], v[2] - c[2]) < size * 1.25);
    const mean = (k) => (Math.min(...other.map((v) => v[k])) + Math.max(...other.map((v) => v[k]))) / 2;
    pole = [mean(0), mean(2)];
  }
  const away = (t) => Math.hypot(mid[t][0] - pole[0], mid[t][2] - pole[1]), welded = WELDED[name].pole;
  const old = new Set(near.filter((t) => !welded || away(t) > welded)), stain = welded ? new Set(Array.from({ length: tris }, (_, t) => t).filter((t) => (share[t] > 0 || tinted[t]) && !old.has(t) && away(t) < welded * 4 && mid[t][1] > 0.5)) : new Set();
  let info = known;
  if (!info) {
    let area = 0, reach = 0, lo = Infinity, hi = -Infinity; const d = [0, 0, 0];
    for (const t of old) {
      const v = [0, 1, 2].map((c) => at(idx[t * 3 + c])), a = len(cross(sub(v[1], v[0]), sub(v[2], v[0]))) / 2; area += a;
      d[0] += (mid[t][0] - pole[0]) * a; d[2] += (mid[t][2] - pole[1]) * a;
    }
    const dir = unit(d);
    for (const t of old) for (let c = 0; c < 3; c++) reach = Math.max(reach, dot(sub(at(idx[t * 3 + c]), [pole[0], 0, pole[1]]), dir));
    for (const t of old) for (let c = 0; c < 3; c++) { const v = at(idx[t * 3 + c]); if (dot(sub(v, [pole[0], 0, pole[1]]), dir) < reach * 0.35) { lo = Math.min(lo, v[1]); hi = Math.max(hi, v[1]); } }
    // two faces and thin rims: half the area is the cloth
    const height = Math.min(hi - lo, (area / 2 / reach) * 1.05);
    info = { pole, dir, reach, height, y: hi - height / 2 };
  }
  // rectangle of clean player colour that the old cloth used
  const used = new Uint8Array(W * H), clean = new Uint8Array(W * H);
  for (const t of old) { const uv = [0, 1, 2].map((c) => T.getElement(idx[t * 3 + c], [])); for (let i = 0; i <= 12; i++) for (let j = 0; j <= 12 - i; j++) { const w = [i / 12, j / 12, (12 - i - j) / 12], k = texel(dot(w, uv.map((a) => a[0])), dot(w, uv.map((a) => a[1]))) / 3; for (let y = -2; y <= 2; y++) for (let x = -2; x <= 2; x++) if (used[k + y * W + x] !== undefined) used[k + y * W + x] = 1; } }
  for (let k = 0; k < W * H; k++) clean[k] = +(used[k] && team(k * 3));
  let [x0, y0, x1, y1] = largestRect(clean, W, H);
  const rim = Math.min(4, (Math.min(x1 - x0, y1 - y0) - 1) / 2); x0 += rim; y0 += rim; x1 -= rim; y1 -= rim;
  const uvAt = (t, h) => [(x0 + 0.5 + t * (x1 - x0)) / W, (y0 + 0.5 + (0.5 - h) * (y1 - y0)) / H];
  const side = cross(info.dir, [0, 1, 0]);
  const V = cloth.v.map((a) => [0, 1, 2].map((c) => info.dir[c] * a.t * info.reach + side[c] * a.d * info.reach + (c === 1 ? a.h * info.height : 0)));
  const NN = cloth.n.map((a) => unit([0, 1, 2].map((c) => info.dir[c] * a[0] + side[c] * a[2] + (c === 1 ? a[1] : 0)))), UV = cloth.v.map((a) => uvAt(a.t, a.h));
  console.log(name + lv, 'old', old.size, 'stained', stain.size, 'pole', info.pole.map((v) => v.toFixed(3)).join(), 'dir', info.dir.map((v) => v.toFixed(2)).join(), 'reach', info.reach.toFixed(3), 'height', info.height.toFixed(3), 'texels', `${Math.round(x1 - x0)}x${Math.round(y1 - y0)}`);
  if (check) return info;

  // the rest of the mesh: same corners as before; stained triangles of the mast get a spot of its wood, the cut is closed with it
  const pos = [], nor = [], uvs = [], index = [], PA = P.getArray(), NA = N.getArray(), TA = T.getArray(), ns = N.getElementSize(), map = new Map();
  const keep = (i) => { if (!map.has(i)) { map.set(i, pos.length / 3); pos.push(...PA.slice(i * 3, i * 3 + 3)); nor.push(...NA.slice(i * ns, i * ns + ns)); uvs.push(...TA.slice(i * 2, i * 2 + 2)); } return map.get(i); };
  const raw = (acc, v) => { const A = acc.getArray(); return acc.getNormalized() ? Math.round(v * (A instanceof Int8Array ? 127 : A instanceof Int16Array ? 32767 : A instanceof Uint16Array ? 65535 : 255)) : v; };
  const add = (p, n, uv) => { pos.push(...p); nor.push(...n.map((v) => raw(N, v)), ...Array(ns - 3).fill(0)); uvs.push(...uv.map((v) => raw(T, v))); return pos.length / 3 - 1; };
  let wood = null;
  if (welded) {
    // most common brown of the mast right below the cloth
    const spots = Array.from({ length: tris }, (_, t) => t).filter((t) => !share[t] && !tinted[t] && away(t) < welded * 1.3 && mid[t][1] < info.y - info.height * 0.55 && mid[t][1] > info.y - info.height * 1.4).map((t) => { const uv = [0, 1, 2].map((c) => T.getElement(idx[t * 3 + c], [])); const u = [0, 1].map((k) => (uv[0][k] + uv[1][k] + uv[2][k]) / 3), k = texel(...u); return { u, l: data[k] + data[k + 1] + data[k + 2] }; }).sort((a, b) => a.l - b.l);
    wood = spots[spots.length >> 1].u;
  }
  for (let t = 0; t < tris; t++) {
    if (old.has(t)) continue;
    const c = [idx[t * 3], idx[t * 3 + 1], idx[t * 3 + 2]];
    if (stain.has(t)) index.push(...c.map((i) => add(PA.slice(i * 3, i * 3 + 3), N.getElement(i, []), wood)));
    else index.push(...c.map(keep));
  }
  if (welded) {
    // edges between cloth and mast form loops: a fan over each
    const key = (i) => PA.slice(i * 3, i * 3 + 3).join(), edges = new Map(), next = new Map(), where = new Map();
    for (let t = 0; t < tris; t++) if (!old.has(t)) for (let c = 0; c < 3; c++) edges.set(`${key(idx[t * 3 + c])}|${key(idx[t * 3 + ((c + 1) % 3)])}`, 1);
    for (const t of old) for (let c = 0; c < 3; c++) { const a = idx[t * 3 + c], b = idx[t * 3 + ((c + 1) % 3)], ka = key(a), kb = key(b); where.set(ka, a); where.set(kb, b); if (edges.has(`${kb}|${ka}`)) next.set(ka, kb); }
    let fans = 0;
    while (next.size) {
      const start = next.keys().next().value, loop = []; let k = start;
      while (next.has(k)) { loop.push(k); const n = next.get(k); next.delete(k); k = n; }
      if (loop.length < 3) continue;
      const pts = loop.map((q) => PA.slice(where.get(q) * 3, where.get(q) * 3 + 3)), c = [0, 1, 2].map((q) => Math.round(pts.reduce((s, p) => s + p[q], 0) / pts.length)), out3 = unit(back(info.dir)), i0 = add(c, out3, wood), ring = pts.map((p) => add(p, out3, wood));
      for (let i = 0; i < ring.length; i++) index.push(i0, ring[i], ring[(i + 1) % ring.length]);
      fans++;
    }
    console.log('  closed', fans, 'cuts');
  }
  const bufferOf = root.listBuffers()[0], acc = (like, type, a) => doc.createAccessor().setType(type).setArray(a).setNormalized(like.getNormalized()).setBuffer(bufferOf);
  const fill = (A, a) => { const o = new A.constructor(a.length); o.set(a); return o; };
  const ints = (a, count) => (count > 65535 ? new Uint32Array(a) : new Uint16Array(a));
  const far = lv === '.lod2', mount = [info.pole[0], info.y, info.pole[1]];
  if (far) {
    const base = pos.length / 3;
    V.forEach((v, i) => { const p = inMesh(v.map((x, c) => x + mount[c])).map((x) => raw(P, x)); if (p.some((x) => Math.abs(x) > 32767)) throw new Error(`${name}${lv}: the cloth leaves the box of the mesh`); add(p, unit(back(NN[i])), UV[i]); });
    index.push(...cloth.index.map((i) => i + base));
    root.getAsset().extras = { ...root.getAsset().extras, flag: 1 };
  }
  prim.setAttribute('POSITION', acc(P, 'VEC3', fill(PA, pos))).setAttribute('NORMAL', acc(N, N.getType(), fill(NA, nor))).setAttribute('TEXCOORD_0', acc(T, 'VEC2', fill(TA, uvs))).setIndices(doc.createAccessor().setType('SCALAR').setArray(ints(index, pos.length / 3)).setBuffer(bufferOf));
  if (!far) {
    const lo = [0, 1, 2].map((c) => Math.min(...V.map((v) => v[c]))), hi = [0, 1, 2].map((c) => Math.max(...V.map((v) => v[c]))), c = lo.map((v, i) => (v + hi[i]) / 2), s = Math.max(...hi.map((v, i) => v - lo[i])) / 2;
    const p = doc.createPrimitive().setMaterial(prim.getMaterial())
      .setAttribute('POSITION', acc(P, 'VEC3', fill(PA, V.flatMap((v) => v.map((x, i) => raw(P, (x - c[i]) / s))))))
      .setAttribute('NORMAL', acc(N, N.getType(), fill(NA, NN.flatMap((v) => [...v.map((x) => raw(N, x)), ...Array(ns - 3).fill(0)]))))
      .setAttribute('TEXCOORD_0', acc(T, 'VEC2', fill(TA, UV.flat().map((x) => raw(T, x)))))
      .setIndices(doc.createAccessor().setType('SCALAR').setArray(ints(cloth.index, V.length)).setBuffer(bufferOf));
    const mesh = doc.createNode('flag_mesh').setMesh(doc.createMesh('flag_mesh').addPrimitive(p)).setTranslation(c).setScale([s, s, s]);
    // swing as on all flags: 0.05 on 0.36 tiles
    const flag = doc.createNode('flag').setExtras({ wave: { dir: { x: info.dir[0], y: 0, z: info.dir[2] }, amount: +(info.reach * 0.14).toFixed(4) } }).addChild(mesh);
    root.listScenes()[0].addChild(doc.createNode('flag_mount').setTranslation(mount).addChild(flag));
  }
  for (const a of [P, N, T]) a.dispose();
  root.listAccessors().filter((a) => a.listParents().every((q) => q === root)).forEach((a) => a.dispose());
  const before = fs.statSync(file).size;
  await io.write(`${out}/${name}${lv}.glb`, doc);
  console.log('  ', before, '→', fs.statSync(`${out}/${name}${lv}.glb`).size, 'triangles', tris, '→', index.length / 3 + (far ? 0 : cloth.index.length / 3));
  return info;
}

if (process.argv[1] && fs.realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const cloth = await commonCloth();
  for (const n of names.length ? names : Object.keys(WELDED)) {
    if (!WELDED[n]) throw new Error(`${n} is not in the table WELDED`);
    let info = null;
    for (const lv of ['', '.lod1', '.lod2']) if (fs.existsSync(`${src}/${n}${lv}.glb`)) info = await split(n, lv, cloth, info);
  }
}
