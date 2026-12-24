// What floats and stands in the water: water lilies in calm bays, stones in the shallows, and foam rings around everything
// that sticks out (stones, bridge piers). Pure decoration, nobody can click it. Merged into one mesh per area, so it costs
// one draw call per visible area however many lilies there are; the foam rings are a second one (not on the low level).

import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { WATER, CLIFF } from '../sim/map.js';

/** Edge length of an area (tiles). */
const AREA = 40;
const C = (h) => new THREE.Color(h);

/** Small seeded random source 0…1 (rendering only). */
function rng(seed) {
  let a = seed | 0;
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Colour per vertex and kind (0 = stone, 1 = plant, gone in winter; the fraction is the phase of the rocking). */
function paint(g, kind, colour) {
  if (g.index) g = g.toNonIndexed();
  g.deleteAttribute('uv');
  const p = g.attributes.position, c = new Float32Array(p.count * 3), k = new Float32Array(p.count).fill(kind), t = new THREE.Color();
  for (let i = 0; i < p.count; i++) { colour(t, p.getX(i), p.getY(i), p.getZ(i), i); t.toArray(c, i * 3); }
  g.setAttribute('color', new THREE.BufferAttribute(c, 3));
  g.setAttribute('aKind', new THREE.BufferAttribute(k, 1));
  return g;
}

/** Floating leaf: round with a notch, the rim slightly raised. @param {number} n corners */
function padGeometry(r, kind, tone, n) {
  const pos = [], cut = 0.35;
  for (let i = 0; i < n; i++) {
    const a = cut + (i / n) * (6.283 - 2 * cut), b = cut + ((i + 1) / n) * (6.283 - 2 * cut);
    pos.push(0, 0, 0, Math.cos(b) * r, 0.018, Math.sin(b) * r, Math.cos(a) * r, 0.018, Math.sin(a) * r);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.computeVertexNormals();
  const inner = C(0x35703a).lerp(C(0x5c8f3a), tone), rim = C(0x6fa84a).lerp(C(0xa3a848), tone * 0.6);
  return paint(g, kind, (c, x, y, z) => c.copy(x * x + z * z < r * r * 0.2 ? inner : rim));
}

/** Blossom: two rings of pointed petals around a yellow heart. */
function blossomGeometry(r, kind, pink) {
  const pos = [];
  const ring = (n, len, up, w, turn) => {
    for (let i = 0; i < n; i++) {
      const a = turn + (i / n) * 6.283, ca = Math.cos(a), sa = Math.sin(a);
      const at = (l, s, y) => pos.push(ca * l - sa * s, y, sa * l + ca * s);
      at(0.1 * r, 0, 0.02); at(len * 0.55, w, up * 0.6); at(len, 0, up);
      at(0.1 * r, 0, 0.02); at(len, 0, up); at(len * 0.55, -w, up * 0.6);
    }
  };
  ring(7, r, r * 0.35, r * 0.27, 0); ring(5, r * 0.65, r * 0.75, r * 0.22, 0.4);
  const n = pos.length / 3;
  for (let i = 0; i < 5; i++) { // heart
    const a = (i / 5) * 6.283, b = ((i + 1) / 5) * 6.283, q = r * 0.2;
    pos.push(0, r * 0.55, 0, Math.cos(b) * q, r * 0.35, Math.sin(b) * q, Math.cos(a) * q, r * 0.35, Math.sin(a) * q);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(pos.map((_, i) => (i % 3 === 1 ? 1 : 0)), 3)); // lit evenly from above
  const tip = pink ? C(0xf08fb0) : C(0xfff8ec), base = pink ? C(0xffdfe6) : C(0xf3e6c4), heart = C(0xf2b92e);
  return paint(g, kind, (c, x, y, z, i) => (i >= n ? c.copy(heart) : c.copy(base).lerp(tip, Math.min(1, Math.sqrt(x * x + z * z) / r))));
}

/** Rounded stone, warm grey, mossy and dark at the water line (y = 0). */
function stoneGeometry(r, seed) {
  const R = rng(seed), g = new THREE.IcosahedronGeometry(1, 1);
  const p = g.attributes.position, seen = new Map();
  const tone = R() * 0.5;
  for (let i = 0; i < p.count; i++) {
    const key = `${p.getX(i).toFixed(2)},${p.getY(i).toFixed(2)},${p.getZ(i).toFixed(2)}`;
    if (!seen.has(key)) seen.set(key, 0.8 + R() * 0.35);
    const s = seen.get(key) * r;
    p.setXYZ(i, p.getX(i) * s * 1.15, p.getY(i) * s * 0.75, p.getZ(i) * s * 0.95);
  }
  g.computeVertexNormals();
  const top = C(0xb9ae9c).lerp(C(0x9a9d9f), tone), low = C(0x5c5a45);
  return paint(g, 0, (c, x, y) => c.copy(low).lerp(top, Math.max(0, Math.min(1, (y - 0.02) / (r * 0.4)))));
}

/**
 * Places of lilies and stones from the shape of the water (deterministic per map).
 * @param {{ width: number, height: number, flags: ArrayLike<number> }} map
 * @param {(x: number, z: number) => { shore: number, depth: number, speed: number }} at
 * @param {{ x: number, y: number, w: number, h: number }[]} [keepOut] bridge sites
 * @param {number} [density] 0…1
 */
export function decorPlaces(map, at, keepOut = [], density = 1) {
  const r = rng(map.width * 31 + map.height * 17 + 5), out = [];
  const free = (x, z) => !keepOut.some((s) => x > s.x - 1.2 && x < s.x + s.w + 1.2 && z > s.y - 1.2 && z < s.y + s.h + 1.2);
  const rocky = (x, y) => {
    for (let j = y - 2; j <= y + 2; j++) for (let i = x - 2; i <= x + 2; i++) if (i >= 0 && j >= 0 && i < map.width && j < map.height && map.flags[j * map.width + i] & CLIFF) return true;
    return false;
  };
  for (let y = 0; y < map.height; y++) for (let x = 0; x < map.width; x++) {
    if (!(map.flags[y * map.width + x] & WATER)) continue;
    const px = x + r(), pz = y + r(), roll = r(), s = r();
    if (!free(px, pz)) continue;
    const w = at(px, pz);
    if (w.shore > 0.75 && w.shore < 2.6 && w.depth > 0.12 && w.speed < 0.45) {
      // lilies keep together: a bay either has some or none
      const bay = Math.sin(px * 0.33 + 1.7) * Math.sin(pz * 0.29 + 0.6) + 0.35 * Math.sin(px * 0.11 - pz * 0.13);
      if (bay > 0.25 && roll < 0.3 * density) { out.push({ kind: 'lily', x: px, z: pz, s: 0.8 + s * 0.5 }); continue; }
    }
    if (w.shore > 0.3 && w.shore < 1.3 && roll < (rocky(x, y) ? 0.2 : 0.035) * density) out.push({ kind: 'stone', x: px, z: pz, s: 0.16 + s * s * 0.24 });
  }
  return out;
}

/**
 * Where triangles pass through the height y: groups of points close together become one box each (bridge piers).
 * @param {Iterable<number[]>} tris nine world coordinates per triangle @param {number} y
 * @returns {{ x: number, z: number, hx: number, hz: number }[]}
 */
export function contactBoxes(tris, y, cell = 0.22) {
  /** @type {Map<string, { i: number, j: number, x0: number, x1: number, z0: number, z1: number }>} */
  const cells = new Map();
  const put = (x, z) => {
    const i = Math.floor(x / cell), j = Math.floor(z / cell), key = `${i},${j}`, c = cells.get(key);
    if (!c) cells.set(key, { i, j, x0: x, x1: x, z0: z, z1: z });
    else { c.x0 = Math.min(c.x0, x); c.x1 = Math.max(c.x1, x); c.z0 = Math.min(c.z0, z); c.z1 = Math.max(c.z1, z); }
  };
  for (const t of tris) {
    const p = [];
    for (let e = 0; e < 3; e++) {
      const a = e * 3, b = ((e + 1) % 3) * 3;
      if ((t[a + 1] < y) === (t[b + 1] < y)) continue;
      const k = (y - t[a + 1]) / (t[b + 1] - t[a + 1]);
      p.push([t[a] + (t[b] - t[a]) * k, t[a + 2] + (t[b + 2] - t[a + 2]) * k]);
    }
    if (p.length < 2) continue;
    // the whole cut line, not only its ends: long faces must not fall apart
    const n = Math.max(1, Math.ceil(Math.max(Math.abs(p[1][0] - p[0][0]), Math.abs(p[1][1] - p[0][1])) / (cell * 0.8)));
    for (let q = 0; q <= n; q++) put(p[0][0] + ((p[1][0] - p[0][0]) * q) / n, p[0][1] + ((p[1][1] - p[0][1]) * q) / n);
  }
  const out = [];
  while (cells.size) {
    const [key, first] = cells.entries().next().value;
    cells.delete(key);
    const box = { ...first }, open = [first];
    while (open.length) {
      const c = open.pop();
      for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) {
        const k = `${c.i + di},${c.j + dj}`, n = cells.get(k);
        if (!n) continue;
        cells.delete(k); open.push(n);
        box.x0 = Math.min(box.x0, n.x0); box.x1 = Math.max(box.x1, n.x1); box.z0 = Math.min(box.z0, n.z0); box.z1 = Math.max(box.z1, n.z1);
      }
    }
    out.push({ x: (box.x0 + box.x1) / 2, z: (box.z0 + box.z1) / 2, hx: (box.x1 - box.x0) / 2, hz: (box.z1 - box.z0) / 2 });
  }
  return out;
}

/** World triangles of the visible meshes below an object. */
function* worldTriangles(root) {
  const v = new THREE.Vector3(), t = new Array(9);
  const meshes = [];
  root.updateWorldMatrix(true, true);
  root.traverseVisible((m) => { if (m.isMesh && m.geometry?.attributes.position) meshes.push(m); });
  for (const m of meshes) {
    const p = m.geometry.attributes.position, idx = m.geometry.index, n = idx ? idx.count : p.count;
    for (let i = 0; i + 2 < n; i += 3) {
      for (let q = 0; q < 3; q++) v.fromBufferAttribute(p, idx ? idx.getX(i + q) : i + q).applyMatrix4(m.matrixWorld).toArray(t, q * 3);
      yield t;
    }
  }
}

/** How far a foam ring reaches beyond its box (tiles). */
const RING = 0.3;

/** Flat quads for foam rings around boxes; box = half size of the body, aLocal = place relative to its middle. */
function ringGeometry(boxes) {
  const pos = [], nor = [], local = [], size = [];
  for (const b of boxes) {
    const X = b.hx + RING, Z = b.hz + RING;
    for (const [i, j] of [[-1, -1], [-1, 1], [1, 1], [-1, -1], [1, 1], [1, -1]]) {
      pos.push(b.x + i * X, 0, b.z + j * Z); nor.push(0, 1, 0); local.push(i * X, j * Z); size.push(b.hx, b.hz);
    }
  }
  const g = new THREE.BufferGeometry();
  for (const [name, a, n] of [['position', pos, 3], ['normal', nor, 3], ['aLocal', local, 2], ['aBox', size, 2]]) g.setAttribute(name, new THREE.Float32BufferAttribute(a, n));
  return g;
}

export class WaterDecor {
  /** @param {import('./water.js').Water} water @param {import('./quality.js').QualitySettings} quality */
  constructor(water, quality) {
    this.water = water;
    this.detail = quality.waterDetail;
    this.density = quality.waterDetail ? 1 : 0.6;
    this.group = new THREE.Group();
    this.group.name = 'water-decor';
    /** Foam rings of bridges per building id: { source, mesh } */
    this.contacts = new Map();
    this.uWinter = { value: 0 };
    const u = { uWinter: this.uWinter, uTime: water.uniforms.uTime };
    this.material = new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide });
    this.material.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, u);
      s.vertexShader = s.vertexShader
        .replace('#include <common>', '#include <common>\nattribute float aKind;\nuniform float uTime, uWinter;\nvarying float vSnow;')
        .replace('#include <begin_vertex>', `#include <begin_vertex>
// plants rock on the waves and are gone under the ice in winter; stones wear a cap of snow
float kPlant = step(0.5, aKind), kPh = fract(aKind) * 40.0;
transformed.y += kPlant * (0.012 * sin(uTime * 1.1 + kPh + position.x * 2.0) - uWinter * 2.0);
transformed.xz += kPlant * 0.03 * vec2(sin(uTime * 0.5 + kPh), cos(uTime * 0.43 + kPh));
vSnow = uWinter * (1.0 - kPlant) * smoothstep(0.35, 0.7, normal.y);`);
      s.fragmentShader = s.fragmentShader
        .replace('#include <common>', '#include <common>\nvarying float vSnow;')
        .replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.86, 0.9, 0.95), vSnow);');
    };
    this.material.customProgramCacheKey = () => 'kronland-water-decor';
    const w = water.uniforms;
    this.ringMaterial = new THREE.MeshLambertMaterial({ transparent: true, depthWrite: false });
    this.ringMaterial.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, { uTime: w.uTime, uField: w.uField, uWaves: w.uWaves, uOrigin: w.uOrigin, uSize: w.uSize, uFoam: w.uFoam });
      s.vertexShader = s.vertexShader
        .replace('#include <common>', '#include <common>\nattribute vec2 aLocal, aBox;\nvarying vec2 vLocal, vBox, vRP;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\nvLocal = aLocal; vBox = aBox; vRP = (modelMatrix * vec4(position, 1.0)).xz;');
      s.fragmentShader = s.fragmentShader
        .replace('#include <common>', '#include <common>\nvarying vec2 vLocal, vBox, vRP;\nuniform float uTime;\nuniform sampler2D uField, uWaves;\nuniform vec2 uOrigin, uSize;\nuniform vec3 uFoam;')
        .replace('#include <map_fragment>', `
// distance to the body (rounded box)
float rr = min(min(vBox.x, vBox.y), 0.16);
vec2 q = abs(vLocal) - vBox + rr;
float d = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - rr;
vec4 n = texture2D(uWaves, vRP * 0.33 + uTime * vec2(0.012, -0.009));
d += (n.g - 0.5) * 0.12 + (n.a - 0.5) * 0.04;
float seam = 1.0 - smoothstep(0.05, 0.11, d);
float roll = fract(uTime * 0.3 + n.g);
float ripple = (1.0 - smoothstep(0.0, 0.035, abs(d - 0.05 - roll * 0.2))) * (1.0 - roll) * 0.7;
diffuseColor.rgb = uFoam;
diffuseColor.a = max(seam * 0.85, ripple) * smoothstep(0.05, 0.25, texture2D(uField, (vRP - uOrigin) / uSize).g);`);
    };
    this.ringMaterial.customProgramCacheKey = () => 'kronland-water-rings';
  }

  /** Values of the field map at a place. */
  at(x, z) {
    const w = this.water, f = w.field, t = w.terrain, k = Math.max(0, Math.min(t.H - 1, Math.floor(z))) * t.W + Math.max(0, Math.min(t.W - 1, Math.floor(x)));
    return { shore: w.shoreAt(x, z), depth: t.waterY - t.heightAt(x, z), speed: Math.hypot(f.flow[k * 2], f.flow[k * 2 + 1]) };
  }

  /** Build lilies and stones. @param {{ x: number, y: number, w: number, h: number }[]} [bridgeSites] @returns {THREE.Group} */
  build(bridgeSites = []) {
    const { terrain } = this.water, y0 = terrain.surfaceY;
    const areas = new Map();
    const area = (x, z) => {
      const key = `${Math.floor(x / AREA)},${Math.floor(z / AREA)}`;
      if (!areas.has(key)) areas.set(key, { parts: [], rings: [] });
      return areas.get(key);
    };
    const r = rng(977);
    for (const p of decorPlaces(terrain.map, (x, z) => this.at(x, z), bridgeSites, this.density)) {
      const a = area(p.x, p.z);
      if (p.kind === 'stone') {
        const g = stoneGeometry(p.s, (r() * 1e6) | 0);
        g.rotateY(r() * 6.283);
        // stands on the ground, its head just above the water
        g.translate(p.x, y0 + p.s * (0.05 + r() * 0.3), p.z);
        a.parts.push(g);
        a.rings.push({ x: p.x, z: p.z, hx: p.s * 0.85, hz: p.s * 0.85 });
        continue;
      }
      const n = 4 + ((r() * 4) | 0), kind = 1 + r() * 0.95, pink = r() < 0.45;
      for (let i = 0; i < n; i++) {
        const turn = i * 2.4 + r(), far = 0.27 * Math.sqrt(i) * p.s, size = (0.11 + r() * 0.09) * p.s;
        const x = p.x + Math.cos(turn) * far, z = p.z + Math.sin(turn) * far;
        if (this.water.shoreAt(x, z) < 0.45) continue;
        const pad = padGeometry(size, kind, r(), this.detail ? 11 : 7);
        pad.rotateY(r() * 6.283); pad.translate(x, y0 + 0.022 + i * 0.002, z);
        a.parts.push(pad);
        if (i === 0 || r() < 0.18) {
          const b = blossomGeometry(0.1 * p.s, kind, pink);
          b.translate(x + 0.04, y0 + 0.035, z); a.parts.push(b);
        }
      }
    }
    for (const a of areas.values()) {
      const add = (g, material, order) => {
        g.computeBoundingSphere();
        const m = new THREE.Mesh(g, material);
        m.name = 'water-decor'; m.renderOrder = order;
        this.group.add(m);
        return m;
      };
      if (a.parts.length) { add(mergeGeometries(a.parts), this.material, 0); for (const g of a.parts) g.dispose(); }
      if (this.detail && a.rings.length) { const m = add(ringGeometry(a.rings), this.ringMaterial, 3); m.position.y = y0 + 0.006; m.userData.ring = true; }
    }
    this.setWinter(this.uWinter.value > 0);
    return this.group;
  }

  /**
   * Foam around the piers of bridges: found where the model passes through the surface, once per model.
   * @param {Map<number, THREE.Object3D>} buildings
   */
  syncBridges(buildings) {
    if (!this.detail) return;
    for (const [id, c] of this.contacts) if (buildings.get(id) !== c.source) { this.group.remove(c.mesh); c.mesh.geometry.dispose(); this.contacts.delete(id); }
    for (const [id, g] of buildings) {
      // noPad: only bridges stand in the water without a level plot
      if (!g.userData.noPad || this.contacts.has(id) || !g.userData.body?.visible) continue;
      const y = this.water.terrain.surfaceY;
      const boxes = contactBoxes(worldTriangles(g.userData.body), y).filter((b) => b.hx < 2 && b.hz < 2);
      const mesh = new THREE.Mesh(ringGeometry(boxes), this.ringMaterial);
      mesh.name = 'water-decor'; mesh.renderOrder = 3; mesh.position.y = y + 0.006; mesh.userData.ring = true;
      mesh.visible = this.uWinter.value === 0;
      this.contacts.set(id, { source: g, mesh });
      this.group.add(mesh);
    }
  }

  /** @param {boolean} on */
  setWinter(on) {
    this.uWinter.value = on ? 1 : 0;
    for (const m of this.group.children) if (m.userData.ring) m.visible = !on;
  }

  dispose() {
    for (const m of this.group.children) m.geometry.dispose();
    this.contacts.clear();
    this.material.dispose();
    this.ringMaterial.dispose();
  }
}
