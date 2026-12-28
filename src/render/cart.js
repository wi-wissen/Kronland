// Orrin's merchant cart (landmark `cart` of a mission): two sound wheels, a bowed canvas cover, ribbons, a tray of
// buttons and his goods. Built in code, one mesh with vertex colours, so it costs one draw call. Decoration only.
// Story: in chapter 1 Orrin claims a wheel is broken; it never was (chapter 5). Both wheels must look sound.

import * as THREE from 'three';
import { mergeGeometries, mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';
import { rng } from './nature.js';

const WOOD = 0x8a5f3a, WOOD_DARK = 0x5c3d25, IRON = 0x4a4744, CANVAS = 0xd9c7a0, SACK = 0xb89a68, RUST = 0xb0512c, GOLD = 0xd9a441;
const RIBBONS = [0xb83a36, 0x2f6f8f, 0xd9a441, 0x5b7d3a];
/** Radius of the wheels, half width and half length of the bed, height of the bed (tiles) */
const R = 0.3, HW = 0.33, HL = 0.6, BED = 0.36;

/** @returns {THREE.BufferGeometry} length along x, shafts towards +x, standing on y = 0 */
export function cartGeometry(seed = 7) {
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

  // wheels: rim, iron tyre, eight spokes, hub – both sound
  for (const s of [-1, 1]) {
    const z = s * (HW + 0.085);
    add(new THREE.TorusGeometry(R - 0.035, 0.032, 6, 28), WOOD, { at: [-0.04, R, z] });
    add(new THREE.CylinderGeometry(R, R, 0.045, 28, 1, true), IRON, { at: [-0.04, R, z], rot: [Math.PI / 2, 0, 0], vary: 0 });
    for (let i = 0; i < 4; i++) add(new THREE.BoxGeometry(0.032, (R - 0.03) * 2, 0.028), WOOD, { at: [-0.04, R, z], rot: [0, 0, (i * Math.PI) / 4 + 0.2] });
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

/** @returns {THREE.Mesh} */
export function cartModel() {
  const m = new THREE.Mesh(cartGeometry(), new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.9, side: THREE.DoubleSide }));
  m.castShadow = m.receiveShadow = true;
  return m;
}
