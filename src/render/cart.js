// Orrin's merchant cart: a bowed canvas cover, ribbons, a tray of buttons and his goods. Two landmarks of a mission:
// `cartBroken` with a broken wheel (chapter 1) and `cart`, repaired, with two sound wheels (chapter 5). The models are
// public/models/buildings/cart_broken.glb and cart.glb (built by scripts/asset-gen/sculpt/cart), each loaded only where a
// mission has it; until then a simple stand-in of the same size, one mesh with vertex colours. Decoration only.

import * as THREE from 'three';
import { mergeGeometries, mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';
import { rng } from './nature.js';
import { assetLods, fittedModel, ownAsset } from './assets.js';
import { teamMaterial } from './models.js';
import { measureFoot } from './snow.js';

/** Landmark name -> file of the model below public/models/buildings */
export const CART_ASSETS = { cart: 'cart', cartBroken: 'cart_broken' };
/** The cart is much smaller than a house: its LOD levels count as this many times farther away (levels from ~24 and ~45 tiles) */
export const CART_LOD_SCALE = 1.6;
/** Top of the floor boards (tiles); how far below the ground sheltered places pretend to be for the snow */
const BED_TOP = 0.38, DEEP = 3;
/** The broken cart leans towards +z around the foot of its sound wheel (LEAN and WZ in cart.py) */
const LEAN = (3.5 * Math.PI) / 180, FOOT_Y = -0.008, FOOT_Z = -0.432;

const WOOD = 0x8a5f3a, WOOD_DARK = 0x5c3d25, IRON = 0x4a4744, CANVAS = 0xd9c7a0, SACK = 0xb89a68, RUST = 0xb0512c, GOLD = 0xd9a441;
const RIBBONS = [0xb83a36, 0x2f6f8f, 0xd9a441, 0x5b7d3a];
/** Radius of the wheels, half width and half length of the bed, height of the bed (tiles) */
const R = 0.3, HW = 0.33, HL = 0.6, BED = 0.36;

/** @param {boolean} [broken] @returns {THREE.BufferGeometry} length along x, shafts towards +x, standing on y = 0 */
export function cartGeometry(broken = false, seed = 7) {
  const r = rng(seed), parts = [], c = new THREE.Color();
  /** Add a part in one colour, a little lighter or darker per part and darker towards the ground. */
  const add = (g, color, { at = [0, 0, 0], rot = [0, 0, 0], vary = 0.12, own = null } = {}) => {
    g = g.index ? g.toNonIndexed() : g;
    g.applyMatrix4(new THREE.Matrix4().compose(new THREE.Vector3(...at), new THREE.Quaternion().setFromEuler(new THREE.Euler(...rot)), new THREE.Vector3(1, 1, 1)));
    for (const k of Object.keys(g.attributes)) if (!['position', 'normal'].includes(k)) g.deleteAttribute(k);
    const p = g.attributes.position, col = new Float32Array(p.count * 3), k = 1 - vary / 2 + r() * vary;
    for (let i = 0; i < p.count; i++) {
      c.set(own ? own(p.getX(i), p.getY(i), p.getZ(i)) : color).multiplyScalar(k * (0.78 + 0.22 * Math.min(1, p.getY(i) / 0.5)));
      col.set([c.r, c.g, c.b], i * 3);
    }
    g.setAttribute('color', new THREE.BufferAttribute(col, 3));
    parts.push(g);
  };
  const box = (w, h, d, color, x, y, z, rot) => add(new THREE.BoxGeometry(w, h, d), color, { at: [x, y, z], rot });

  // bed: floor boards, side boards with gaps, corner posts, beams underneath
  for (let i = 0; i < 5; i++) box(HL * 2, 0.035, (HW * 2) / 5 - 0.012, WOOD, 0, BED, -HW + (i + 0.5) * ((HW * 2) / 5));
  for (const s of [-1, 1]) {
    for (let j = 0; j < 2; j++) box(HL * 2, 0.095, 0.03, WOOD, 0, BED + 0.08 + j * 0.108, s * HW);
    for (const x of [-HL + 0.03, 0, HL - 0.03]) box(0.045, 0.27, 0.05, WOOD_DARK, x, BED + 0.12, s * (HW + 0.018));
    box(HL * 2 - 0.06, 0.06, 0.05, WOOD_DARK, 0, BED - 0.045, s * HW * 0.62);
    // shafts, resting on the ground
    box(0.86, 0.045, 0.045, WOOD_DARK, HL + 0.33, BED - 0.16, s * 0.2, [0, 0, -0.37]);
  }
  for (let j = 0; j < 2; j++) box(0.03, 0.095, HW * 2, WOOD, HL, BED + 0.08 + j * 0.108, 0);
  // tail board let down as a counter
  box(0.22, 0.025, HW * 2 - 0.04, WOOD, -HL - 0.11, BED + 0.02, 0, [0, 0, 0.08]);
  box(0.03, 0.4, 0.03, WOOD_DARK, -HL - 0.17, BED - 0.18, 0); // prop

  // wheels: rim, iron tyre, eight spokes, hub; the broken one has a gap at the bottom and lacks spokes
  for (const s of [-1, 1]) {
    const z = s * (HW + 0.085), gone = broken && s > 0, arc = gone ? Math.PI * 1.42 : Math.PI * 2;
    add(new THREE.TorusGeometry(R - 0.035, 0.032, 6, 28, arc), WOOD, { at: [-0.04, R, z], rot: [0, 0, gone ? -0.93 : 0] });
    if (!gone) add(new THREE.CylinderGeometry(R, R, 0.045, 28, 1, true), IRON, { at: [-0.04, R, z], rot: [Math.PI / 2, 0, 0], vary: 0 });
    for (let i = 0; i < (gone ? 2 : 4); i++) add(new THREE.BoxGeometry(0.032, (R - 0.03) * 2, 0.028), WOOD, { at: [-0.04, R, z], rot: [0, 0, (i * Math.PI) / 4 + 0.2] });
    add(new THREE.CylinderGeometry(0.05, 0.06, 0.1, 10), WOOD_DARK, { at: [-0.04, R, z + s * 0.01], rot: [Math.PI / 2, 0, 0] });
  }
  add(new THREE.CylinderGeometry(0.028, 0.028, HW * 2 + 0.2, 8), IRON, { at: [-0.04, R, 0], rot: [Math.PI / 2, 0, 0], vary: 0 });

  // canvas on three bows: slightly slack between them, rust-red stripes at the hems
  const L = 0.5, N = 24, M = 14, pos = [], y0 = BED + 0.25, top = 0.52;
  const at = (i, j) => {
    const u = i / N, w = (j / M) * Math.PI, slack = 1 - 0.05 * Math.sin(u * Math.PI * 2) ** 2;
    return [-L + u * 2 * L, y0 + Math.sin(w) ** 0.8 * top * slack, -Math.cos(w) * (HW + 0.03) * slack];
  };
  for (let i = 0; i < N; i++) for (let j = 0; j < M; j++) pos.push(...at(i, j), ...at(i, j + 1), ...at(i + 1, j), ...at(i + 1, j), ...at(i, j + 1), ...at(i + 1, j + 1));
  const flat = new THREE.BufferGeometry();
  flat.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  const cloth = mergeVertices(flat); // shared corners: smooth cloth instead of facets
  cloth.computeVertexNormals();
  add(cloth, CANVAS, { vary: 0, own: (x) => (Math.abs(x) > L - 0.09 ? RUST : Math.abs(((x + 2) % 0.33) - 0.165) < 0.012 ? 0xc4b088 : CANVAS) });
  for (const x of [-L, 0, L]) add(new THREE.TorusGeometry(HW + 0.03, 0.016, 5, 16, Math.PI), WOOD_DARK, { at: [x, y0, 0], rot: [0, Math.PI / 2, 0] });

  // ribbons on a cord across the open back, buttons on the counter
  for (let i = 0; i < 7; i++) {
    const h = 0.16 + r() * 0.08;
    box(0.008, h, 0.035, RIBBONS[i % RIBBONS.length], -L - 0.02, y0 + 0.3 - h / 2, -0.21 + i * 0.07, [r() * 0.2 - 0.1, 0, 0.08]);
  }
  box(0.012, 0.012, 0.5, WOOD_DARK, -L - 0.02, y0 + 0.31, 0);
  for (let i = 0; i < 9; i++) add(new THREE.CylinderGeometry(0.018, 0.018, 0.01, 8), i % 3 ? GOLD : 0xe9e2d0, { at: [-HL - 0.05 - (i % 3) * 0.055, BED + 0.045 - (i % 3) * 0.005, 0.06 + Math.floor(i / 3) * 0.07] });

  // goods: sacks inside and next to the wheel, a barrel, a crate
  const sack = (x, y, z, k) => {
    const g = new THREE.SphereGeometry(0.13 * k, 10, 8);
    g.scale(1, 1.15, 0.85);
    add(g, SACK, { at: [x, y + 0.13 * k, z], rot: [0, r() * 3, 0.08] });
    add(new THREE.ConeGeometry(0.05 * k, 0.09 * k, 7), SACK, { at: [x, y + 0.3 * k, z], rot: [Math.PI, 0, 0] });
  };
  sack(-0.36, BED + 0.02, -0.15, 1); sack(-0.2, BED + 0.02, 0.1, 1.05); sack(0.3, 0, HW + 0.32, 1.1);
  add(new THREE.CylinderGeometry(0.11, 0.11, 0.3, 14), WOOD, { at: [0.58, 0.15, HW + 0.27] });
  for (const y of [0.06, 0.24]) add(new THREE.CylinderGeometry(0.115, 0.115, 0.025, 14), IRON, { at: [0.58, y, HW + 0.27], vary: 0 });
  return mergeGeometries(parts);
}

/** Is a place (tiles, model coordinates) under the cover or on the counter? No snow lies on ribbons, buttons and load. */
export function sheltered(x, y, z, broken = false) {
  if (broken) {
    // the wheel has only just broken: no snow on it nor on the pieces beside it, otherwise they would vanish in the white
    if (z > 0.37 && y < 0.62 && x > -0.8 && x < 0.32) return true;
    const dy = y - FOOT_Y, dz = z - FOOT_Z, c = Math.cos(LEAN), s = Math.sin(LEAN);
    y = dy * c + dz * s + FOOT_Y; z = dz * c - dy * s + FOOT_Z;
  }
  if (y < BED_TOP || x > 0.6 || x < -0.92) return false;
  if (x < -0.61 && y < 0.6) return true; // counter: swept
  if (x < -0.68) return false;
  const h = Math.max(0, y - 0.69) / 0.45, w = z / (y < 0.69 ? 0.34 : 0.37);
  return h * h + w * w < 0.92;
}

/**
 * Connected pieces of surface that lie for the most part in the shelter. Always whole pieces: a height that changes within
 * a triangle would pass through the band where the snow shader heaps snow against walls (white lines).
 * @param {ArrayLike<number>} index @param {number} count vertices @param {(i:number)=>boolean} dry @returns {boolean[]} per vertex
 */
export function dryPieces(index, count, dry) {
  const up = Array.from({ length: count }, (_, i) => i);
  const find = (i) => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; };
  for (let t = 0; t + 2 < index.length; t += 3) { up[find(index[t])] = find(index[t + 1]); up[find(index[t + 1])] = find(index[t + 2]); }
  const votes = new Int32Array(count);
  for (let i = 0; i < count; i++) votes[find(i)] += dry(i) ? 1 : -1;
  return up.map((_, i) => votes[find(i)] > 0);
}

/** Tells the snow shader (attribute aFoot of snow.js: height above the ground) that sheltered pieces lie deep down, where hardly any snow falls. */
function keepDry(root, broken) {
  root.updateWorldMatrix(true, true);
  measureFoot(root);
  const p = new THREE.Vector3();
  root.traverse((o) => {
    const g = o.geometry;
    if (!o.isMesh || !g.index || g.userData.dry) return;
    const pos = g.attributes.position, foot = g.attributes.aFoot ?? new THREE.BufferAttribute(new Float32Array(pos.count), 1);
    const deep = DEEP / o.matrixWorld.getMaxScaleOnAxis();
    dryPieces(g.index.array, pos.count, (i) => { p.fromBufferAttribute(pos, i).applyMatrix4(o.matrixWorld); return sheltered(p.x, p.y, p.z, broken); })
      .forEach((d, i) => { if (d) foot.setX(i, foot.getX(i) - deep); });
    g.setAttribute('aFoot', foot);
    g.userData.dry = true;
  });
}

/**
 * The cart with its LOD levels (userData.lods, like buildingModel), or the stand-in while it loads (the renderer then builds it again).
 * @param {keyof typeof CART_ASSETS} [landmark] @returns {THREE.Object3D}
 */
export function cartModel(landmark = 'cart') {
  const file = CART_ASSETS[landmark], broken = landmark === 'cartBroken';
  if (ownAsset(file, true)) {
    const g = new THREE.Group(), name = `buildings/${file}`;
    g.userData.lods = assetLods(name).map((n, i) => {
      const m = fittedModel(n, 1, 1, 1, name, true);
      // same material as the houses: one shader for both, and "low" does without the mask
      m.traverse((o) => { if (o.isMesh) o.material = teamMaterial(o.material, -1); });
      keepDry(m, broken);
      m.visible = i === 0;
      g.add(m);
      return m;
    });
    return g;
  }
  const m = new THREE.Mesh(cartGeometry(broken), new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.9, side: THREE.DoubleSide }));
  m.castShadow = m.receiveShadow = true;
  return m;
}
