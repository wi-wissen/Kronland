// The short lawn around the camera: wide, leaning strips of opaque blades that close the ground. Nothing is stored per plant: every
// cell of two tiles draws the same geometry, turned and with its place as the only attribute; the vertex shader puts each strip on
// the ground (Terrain.groundTextures), gives it colour and light of the ground below (meadow.js) and lets it end at its own distance.
// The meadow thus runs out softly into the painted ground, without an edge and without popping. Rendering only.
//
// Like ChunkedInstances (lod.js) the object lies in Renderer.scatter and Renderer.chunked.

import * as THREE from 'three';
import { CALM_GLSL, GRASS_TONE_GLSL, GROUND_GLSL, grassPatch, flowerDrift } from './meadow.js';
import { WIND_GLSL, windUniforms } from './wind.js';
import { vnoise, smooth } from './noise.js';
import { OCCUPIED, RESERVED, WATER } from '../sim/map.js';

/** Edge length of a cell in tiles */
export const CELL = 2;
/**
 * Per graphics level: distance in tiles at which the last strips end, strips per tile next to the camera, blades per strip, width of a strip in tiles, and the shares of the strips
 * that are left in the distance (one draw call each).
 */
export const SWARD = {
  low: { reach: 12, dense: 8, blades: 5, wide: 0.44, shares: [1, 0.5] },
  medium: { reach: 24, dense: 26, blades: 7, wide: 0.48, shares: [1, 0.62, 0.3] },
  high: { reach: 30, dense: 44, blades: 7, wide: 0.44, shares: [1, 0.62, 0.3] },
};
/** Height of an average blade in tiles (a figure is about 0.9 tall, its boots 0.15). */
export const BLADE = 0.115;
/** The first strips end at this share of the reach, the last at the full reach. */
const FIRST = 0.3;

/** Share of the strips still seen at a distance, 1 … 0: what the shader does, for tests and for the choice of cells. */
export const shareAt = (dist, reach) => Math.max(0, Math.min(1, 1 - (dist / reach - FIRST) / (1 - FIRST)));
/** Which share of the strips a cell needs whose nearest point is this far away: index in `shares`, −1 for none. */
export function levelAt(dist, reach, shares) {
  const need = shareAt(dist, reach);
  if (need <= 0) return -1;
  let l = 0;
  while (l + 1 < shares.length && shares[l + 1] >= need) l++;
  return l;
}

const hash = (n) => { const s = Math.sin(n * 127.1) * 43758.5453; return s - Math.floor(s); };

/**
 * One cell of lawn. aFoot: place of the strip in the cell and its share (1 the first to end … 0 the last), sorted so that any beginning of
 * the index is an evenly spread, thinner lawn. aBlade: across the strip, along the lean (both already turned), height (1 = average), light.
 * @param {{ dense: number, blades: number, wide: number }} o
 */
export function swardGeometry({ dense, blades, wide }) {
  const strips = Math.round(dense * CELL * CELL), foot = [], blade = [], index = [];
  for (let s = 0; s < strips; s++) {
    // low-discrepancy places: every beginning of the list is spread evenly
    const fx = ((s + 0.5) * 0.7548776662) % 1 * CELL, fz = ((s + 0.5) * 0.5698402910) % 1 * CELL, share = (s + 0.5) / strips;
    const turn = ((s * 0.618034) % 1) * Math.PI * 2, cx = Math.cos(turn), cz = Math.sin(turn), lean = 0.045 + 0.05 * hash(s + 0.3);
    const put = (u, v, h, light) => { foot.push(fx, fz, share); blade.push(cx * u - cz * v, cz * u + cx * v, h, light); return foot.length / 3 - 1; };
    const step = wide / blades, tone = 0.9 + 0.2 * hash(s + 0.7);
    // blades stand side by side and share their feet: a closed comb with a ragged rim, slightly bent so that it is never seen edge on
    const rim = Array.from({ length: blades + 1 }, (_, i) => { const u = (i - blades / 2) * step; return put(u, 0.16 * (u / wide) * u * 4 - 0.02 * hash(s * 7 + i), 0, 0); });
    for (let i = 0; i < blades; i++) {
      const u = (i + 0.5 - blades / 2) * step, r = hash(s * 13 + i * 3.7), h = (0.7 + 0.6 * r) * (1 - 0.35 * (2 * u / wide) ** 2);
      const tip = put(u + (hash(s * 5 + i * 1.9) - 0.5) * step * 1.7, lean * (0.6 + r) + 0.05 * r, h, tone * (0.92 + 0.16 * hash(s + i * 5.1)));
      index.push(rim[i], rim[i + 1], tip);
    }
  }
  const g = new THREE.InstancedBufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(blade.filter((_, i) => i % 4 !== 3), 3));
  // only there so that three.js shades smoothly, the shader takes the normal of the ground
  g.setAttribute('normal', new THREE.Float32BufferAttribute(new Float32Array((foot.length / 3) * 3).fill(1), 3));
  g.setAttribute('aFoot', new THREE.Float32BufferAttribute(foot, 3));
  g.setAttribute('aLight', new THREE.Float32BufferAttribute(blade.filter((_, i) => i % 4 === 3), 1));
  g.setIndex(index);
  g.userData.blades = blades; g.userData.strips = strips;
  return g;
}

/** Material of the lawn: lit exactly like the ground below. @param {Record<string, {value: any}>} shared uniforms of nature and terrain */
export function swardMaterial(shared, macro) {
  const m = new THREE.MeshStandardMaterial({ roughness: 0.95, metalness: 0, side: THREE.DoubleSide });
  m.userData.thin = true; // no corner shadows between blades
  m.onBeforeCompile = (s) => {
    for (const k of ['tGround', 'tSplat', 'uGround', 'tTrack', 'uTrackSize', 'uTrackOn', 'uRain', 'tLawn', 'uLawn']) s.uniforms[k] = shared[k];
    s.uniforms.tMacro = { value: macro };
    Object.assign(s.uniforms, windUniforms);
    s.vertexShader = s.vertexShader
      .replace('#include <common>', `#include <common>
attribute vec3 aFoot; attribute float aLight; attribute vec3 aCell;
uniform sampler2D tLawn; uniform float uLawn;
varying vec3 vBlade;
${GRASS_TONE_GLSL}
${GROUND_GLSL}
${CALM_GLSL}
${WIND_GLSL}`)
      .replace('#include <beginnormal_vertex>', `
// the cell is turned by quarters
vec2 kT = vec2(cos(aCell.z), sin(aCell.z));
mat2 kTurn = mat2(kT.x, kT.y, -kT.y, kT.x);
vec2 kFoot = aCell.xy + kTurn * (aFoot.xy - ${(CELL / 2).toFixed(1)});
KGround kG = kGroundAt(kFoot);
// r: may grass grow, g: how tall (lower beside houses and among flowers)
vec4 kL = texture2D(tLawn, kFoot / uTrackSize);
float kFar = distance(cameraPosition, vec3(kFoot.x, kG.y, kFoot.y)) / uLawn;
float kEnd = ${FIRST.toFixed(2)} + ${(1 - FIRST).toFixed(2)} * (1.0 - aFoot.z);
float kSize = kG.grow * smoothstep(0.3, 0.7, kL.r) * (1.0 - smoothstep(kEnd * 0.72, kEnd, kFar));
// what is left grows wider and closes the gaps
vec2 kOut = kTurn * position.xy * kSize * (1.0 + 0.5 * smoothstep(${FIRST.toFixed(2)}, 0.9, kFar));
float kHigh = position.z * ${BLADE} * kSize * mix(0.65, 1.6, kL.g);
vec3 objectNormal = kG.n;`)
      .replace('#include <begin_vertex>', `
vec2 kSway = windAt(kFoot, aFoot.z * 9.0) * position.z * kHigh * 0.38;
vec3 transformed = vec3(kFoot.x + kOut.x + kSway.x, kG.y - 0.004 + kHigh, kFoot.y + kOut.y + kSway.y);
// foot in the shade of the others, sunny tip; both fade with the distance until only the colour of the ground is left
float kCalm = kCalmAt(kFar), kTall = kL.g * 0.25;
vec3 kLit = position.z > 0.0 ? vec3(1.4, 1.28, 0.95) * aLight * (1.0 + 0.16 * (windGust(kFoot) - 0.4) * uWind.z) : vec3(0.62, 0.7, 0.72) - kTall * 0.4;
vBlade = kG.c * mix(kLit, vec3(1.0), kCalm);`)
      // For the depth test the blades lie almost flat: rings, coins, bundles and pebbles on the ground are never covered by the lawn
      .replace('#include <project_vertex>', `#include <project_vertex>
{ vec3 ray = normalize(transformed - cameraPosition);
vec4 flat4 = projectionMatrix * viewMatrix * vec4(transformed + ray * (max(0.0, kHigh - 0.045) * kG.n.y / max(0.25, -dot(ray, kG.n))), 1.0);
gl_Position.z = flat4.z / flat4.w * gl_Position.w; }`);
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vBlade;')
      .replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb = vBlade;')
      // both sides are lit like the ground
      .replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\nnormal = normalize(vNormal);');
  };
  m.customProgramCacheKey = () => 'kr-sward';
  return m;
}

/** Cells a level can hold */
const MOST = 2048;
/** Texels per tile of the map of the lawn */
const FINE = 2;

export class Sward {
  /**
   * @param {{ map: import('../sim/map.js').TileMap, terrain: import('./terrain.js').Terrain, shared: Record<string, {value: any}>,
   *   geometry: THREE.InstancedBufferGeometry, material: THREE.Material, tier: 'low'|'medium'|'high', rects?: () => Iterable<{x:number,y:number,w:number,h:number}> }} o
   *   rects: things on which nothing grows
   */
  constructor({ map, terrain, shared, geometry, material, tier, rects = () => [] }) {
    Object.assign(this, { map, terrain, shared, tier, rects });
    this.kind = /** @type {const} */ ('sward');
    this.name = 'sward';
    this.chunks = [];
    this.shares = SWARD[tier].shares;
    this.reach = SWARD[tier].reach;
    this.userData = { winter: false };
    const M = terrain.M;
    this.x0 = -Math.ceil(M / CELL); this.z0 = this.x0;
    this.nx = Math.ceil((map.width + M) / CELL) - this.x0; this.nz = Math.ceil((map.height + M) / CELL) - this.z0;
    /** Cells in which something grows, their middle heights */
    this.live = new Uint8Array(this.nx * this.nz);
    this.midY = new Float32Array(this.nx * this.nz);
    this.data = new Uint8Array(map.width * FINE * map.height * FINE * 4);
    this.tex = new THREE.DataTexture(this.data, map.width * FINE, map.height * FINE, THREE.RGBAFormat);
    this.tex.minFilter = this.tex.magFilter = THREE.LinearFilter;
    this.tall = new Uint8Array(this.data.length / 4);
    for (let j = 0, k = 0; j < map.height * FINE; j++) for (let i = 0; i < map.width * FINE; i++, k++) this.tall[k] = 255 * tallAt((i + 0.5) / FINE, (j + 0.5) / FINE);
    const per = geometry.userData.blades * 3, strips = geometry.userData.strips;
    // own copies: the buffers go with this world, a successor on the same graphics context has its own
    const own = Object.fromEntries(Object.entries(geometry.attributes).map(([k, a]) => [k, a.clone()])), index = geometry.index.clone();
    this.meshes = this.shares.map((share, i) => {
      const g = new THREE.InstancedBufferGeometry();
      for (const [k, a] of Object.entries(own)) g.setAttribute(k, a);
      g.setIndex(index);
      g.setDrawRange(0, Math.round(strips * share) * per);
      g.setAttribute('aCell', new THREE.InstancedBufferAttribute(new Float32Array(MOST * 3), 3).setUsage(THREE.DynamicDrawUsage));
      g.instanceCount = 0;
      const m = new THREE.Mesh(g, material);
      m.name = `sward-${i}`;
      m.frustumCulled = false; m.receiveShadow = true; m.castShadow = false;
      return m;
    });
    /** Strips of the whole land, for the counters */
    this.count = 0;
    this.strips = strips;
    this.refresh();
  }

  /** Where may the lawn grow and how tall; called when houses come or go. */
  refresh() {
    const { map, data, tall } = this, W = map.width * FINE, H = map.height * FINE;
    this.version = this.terrain.version;
    for (let j = 0, k = 0; j < H; j++) for (let i = 0; i < W; i++, k++) {
      const f = map.flags[map.idx(i >> 1, j >> 1)];
      data[k * 4] = f & WATER ? 0 : 255;
      data[k * 4 + 1] = f & (OCCUPIED | RESERVED) ? tall[k] * 0.6 : tall[k];
    }
    // nothing under houses, short beside them
    const spot = (x, y, w, h, ring, fn) => {
      for (let j = Math.max(0, (y - ring) * FINE); j < Math.min(H, (y + h + ring) * FINE); j++) for (let i = Math.max(0, (x - ring) * FINE); i < Math.min(W, (x + w + ring) * FINE); i++) fn((j * W + i) * 4);
    };
    const all = [...this.rects()];
    for (const r of all) spot(r.x, r.y, r.w, r.h, 1, (o) => { data[o + 1] *= 0.45; });
    for (const r of all) spot(r.x, r.y, r.w, r.h, 0, (o) => { data[o] = data[o + 1] = 0; });
    this.tex.needsUpdate = true;
    // cells in which nothing grows are not drawn at all
    const t = this.terrain, bare = (x, z) => {
      const gx = Math.max(0, Math.min(t.GW - 1, Math.round((x + t.M) * t.R))), gz = Math.max(0, Math.min(t.GH - 1, Math.round((z + t.M) * t.R))), k = (gz * t.GW + gx) * 4;
      if (Math.max(t.splatA[k + 2], t.splatA[k + 3], t.splatB[k], t.splatB[k + 1]) > 0.55) return true;
      const i = Math.floor(x), j = Math.floor(z);
      return i >= 0 && j >= 0 && i < map.width && j < map.height && data[((j * FINE) * W + i * FINE) * 4] === 0;
    };
    this.count = 0;
    for (let j = 0, c = 0; j < this.nz; j++) for (let i = 0; i < this.nx; i++, c++) {
      const x = (this.x0 + i) * CELL, z = (this.z0 + j) * CELL;
      this.live[c] = 0;
      for (let q = 0; q < 9 && !this.live[c]; q++) if (!bare(x + (q % 3) * CELL * 0.499, z + ((q / 3) | 0) * CELL * 0.499)) this.live[c] = 1;
      this.midY[c] = t.heightAt(x + CELL / 2, z + CELL / 2);
      if (this.live[c]) this.count += this.strips;
    }
  }

  finalize(parent) { for (const m of this.meshes) parent.add(m); }
  hide() { /* the lawn follows the map of the land, see refresh() */ }
  /** Heights come from the terrain. */
  shiftY() { /* nothing stored here */ }
  set visible(v) { for (const m of this.meshes) m.visible = v; }
  get visible() { return this.meshes[0].visible; }

  /**
   * Choose the cells around the camera.
   * @param {THREE.Frustum} frustum @param {THREE.Vector3} cam
   * @param {number} [zoom] shorter reach with a wide field of view (1 = 40°), where everything is smaller
   * @param {import('./lod.js').LodCounter} [counter]
   */
  update(frustum, cam, zoom = 1, counter) {
    const reach = this.reach * zoom;
    if (this.terrain.version !== this.version) this.refresh();
    this.shared.uLawn.value = reach;
    const lists = this.shares.map(() => /** @type {number[]} */ ([])), far = reach + 0.3;
    if (this.visible && cam.y - far < this.terrain.waterY + 40) {
      const a = Math.max(0, Math.floor((cam.x - far) / CELL) - this.x0), b = Math.min(this.nx - 1, Math.floor((cam.x + far) / CELL) - this.x0);
      const c = Math.max(0, Math.floor((cam.z - far) / CELL) - this.z0), d = Math.min(this.nz - 1, Math.floor((cam.z + far) / CELL) - this.z0);
      for (let j = c; j <= d; j++) for (let i = a; i <= b; i++) {
        const k = j * this.nx + i;
        if (!this.live[k]) continue;
        const x = (this.x0 + i + 0.5) * CELL, z = (this.z0 + j + 0.5) * CELL, y = this.midY[k];
        // radius of a cell on a slope; the camera may move a little before the cells are chosen again
        const r = CELL * 0.8 + 0.3, l = levelAt(Math.hypot(x - cam.x, y - cam.y, z - cam.z) - r, reach, this.shares);
        if (l < 0 || lists[l].length >= MOST * 3) continue;
        sphere.center.set(x, y, z); sphere.radius = r;
        if (!frustum.intersectsSphere(sphere)) continue;
        lists[l].push(x, z, (((i * 7 + j * 13 + ((i * j) % 3)) % 4) * Math.PI) / 2);
      }
    }
    this.meshes.forEach((m, i) => {
      const n = lists[i].length / 3, g = /** @type {THREE.InstancedBufferGeometry} */ (m.geometry);
      const at = g.attributes.aCell;
      at.array.set(lists[i]);
      at.clearUpdateRanges(); at.addUpdateRange(0, Math.max(1, n) * 3); at.needsUpdate = true;
      g.instanceCount = n;
      counter?.add('sward', i, n);
    });
  }
}
const sphere = new THREE.Sphere();

/** How tall the lawn is at a place, 0 low … 1 tall: large soft patches, taller where tufts stand, low among flowers so that they are seen. */
export function tallAt(x, z) {
  const soft = smooth(0.3, 0.72, vnoise(x / 7, z / 7, 71) * 0.7 + vnoise(x / 2.6, z / 2.6, 72) * 0.3);
  return Math.min(1, soft * 0.7 + 0.3 * grassPatch(x, z)) * (1 - 0.6 * flowerDrift(x, z).amount);
}
