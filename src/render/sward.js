// The lawn. Two parts, both from one map of the land with zones of short and tall grass (Sward.refresh):
// 1. The cover: colour and growth of the grass at every place, drawn once into a texture (coverShader in meadow.js) and read by everything that
//    grows. The painted ground takes its zones from the same map, so blades and ground agree. On every graphics level.
// 2. Blades around the camera (not on "low"): bundles of opaque blades that close the ground. Nothing is stored per plant: every cell of two
//    tiles draws the same geometry, turned and with its place as the only attribute; the vertex shader puts each bundle on the ground and lets it
//    end at its own distance. The meadow thus runs out softly into the painted ground, without an edge and without popping.
// Rendering only. Like ChunkedInstances (lod.js) the object lies in Renderer.scatter and Renderer.chunked.

import * as THREE from 'three';
import { CALM_GLSL, DRIFT_COLOURS, DRIFT_KINDS, GRASS_TONE_GLSL, GROUND_GLSL, ZONE_GLSL, coverShader, grassPatch, flowerDrift } from './meadow.js';
import { sampleField } from './waterField.js';
import { WIND_GLSL, windUniforms } from './wind.js';
import { TEX_REPEAT } from './textures.js';
import { smooth, vnoise } from './noise.js';
import { SUN_DIR } from './environment.js';
import { OCCUPIED, RESERVED, WATER, CLIFF } from '../sim/map.js';

/** Edge length of a cell in tiles */
export const CELL = 2;
/**
 * Per graphics level: distance in tiles at which the last bundles end (0: no blades), bundles per tile next to the camera, blades per bundle,
 * width of a bundle in tiles, and the shares of the bundles that are left in the distance (one draw call each).
 */
export const SWARD = {
  low: { reach: 0, dense: 0, blades: 0, wide: 0, shares: [] },
  medium: { reach: 28, dense: 19, blades: 6, wide: 0.38, shares: [1, 0.74, 0.32] },
  high: { reach: 32, dense: 34, blades: 7, wide: 0.38, shares: [1, 0.74, 0.32] },
};
/** Height of a blade of tall grass in tiles (a figure is about 0.9 tall, its knee 0.25). */
export const BLADE = 0.155;
/** The first bundles end at this share of the reach, the last at the full reach. */
const FIRST = 0.3;
/** How quickly they become fewer: 1 evenly, more: quickly at first. */
const FALL = 1.35;

/**
 * Share of the bundles still seen at a distance, 1 … 0: what the shader does, for tests and for the choice of cells. The bundles
 * that are left grow wider and close the gaps.
 */
export const shareAt = (dist, reach) => Math.max(0, Math.min(1, 1 - (dist / reach - FIRST) / (1 - FIRST))) ** FALL;
/** Which share of the bundles a cell needs whose nearest point is this far away: index in `shares`, −1 for none. */
export function levelAt(dist, reach, shares) {
  const need = shareAt(dist, reach);
  if (need <= 0) return -1;
  let l = 0;
  while (l + 1 < shares.length && shares[l + 1] >= need) l++;
  return l;
}

const hash = (n) => { const s = Math.sin(n * 127.1) * 43758.5453; return s - Math.floor(s); };

/**
 * One cell of lawn. aFoot: place of the bundle in the cell and its share (0 the last to end … 1 the first), sorted so that any beginning of
 * the index is an evenly spread, thinner lawn. position: way from the foot (already turned) and height (1 = average); aBlade: 0 foot … 1 tip, light.
 * The index holds bent blades (3 triangles each), userData.far the same blades as single triangles.
 * @param {{ dense: number, blades: number, wide: number }} o
 */
export function swardGeometry({ dense, blades, wide }) {
  const strips = Math.round(dense * CELL * CELL), foot = [], pos = [], blade = [], index = [], far = [];
  // low-discrepancy places: every beginning of the list is spread evenly
  const place = (s) => [((s + 0.5) * 0.7548776662) % 1 * CELL, ((s + 0.5) * 0.5698402910) % 1 * CELL];
  const hubs = Array.from({ length: Math.ceil(strips / 4) }, (_, s) => place(s + 0.37));
  for (let s = 0; s < strips; s++) {
    let [fx, fz] = place(s);
    // neighbours lean together to a tussock
    const hub = hubs.reduce((a, b) => ((a[0] - fx) ** 2 + (a[1] - fz) ** 2 < (b[0] - fx) ** 2 + (b[1] - fz) ** 2 ? a : b));
    fx += (hub[0] - fx) * 0.35; fz += (hub[1] - fz) * 0.35;
    const share = (s + 0.5) / strips, turn = ((s * 0.618034) % 1) * Math.PI * 2, cx = Math.cos(turn), cz = Math.sin(turn);
    const long = 0.6 + 0.85 * hash(s + 0.3) ** 1.4, tone = 0.86 + 0.28 * hash(s + 0.7), step = wide / blades;
    const put = (u, v, h, t, light) => { foot.push(fx, fz, share); pos.push(cx * u - cz * v, h, cz * u + cx * v); blade.push(t, light); return foot.length / 3 - 1; };
    // blades stand side by side and share their feet; the row is bent, so that it is never seen edge on
    const bow = (u) => 0.65 * u * u / wide;
    const rim = Array.from({ length: blades + 1 }, (_, i) => { const u = (i - blades / 2) * step; return put(u * 0.85, bow(u), 0, 0, tone); });
    for (let i = 0; i < blades; i++) {
      const u = (i + 0.5 - blades / 2) * step, side = (2 * u) / wide, r = hash(s * 13 + i * 3.7);
      // round outline, the outer blades fan out
      const h = long * (0.7 + 0.5 * r) * (1 - 0.5 * side * side), lean = (0.04 + 0.07 * r) * long, out = u * 0.85 + side * 0.05 * long + (r - 0.5) * step;
      const light = tone * (0.88 + 0.2 * hash(s + i * 5.1)) * (hash(s * 3 + i * 1.3) > 0.9 ? 1.3 : 1);
      const m = u * 0.85 + (out - u * 0.85) * 0.4, v = bow(u) + lean * 0.35;
      const a = put(m - step * 0.33, v, h * 0.55, 0.5, light), b = put(m + step * 0.33, v, h * 0.55, 0.5, light), tip = put(out, bow(u) + lean * 1.25, h, 1, light);
      index.push(rim[i], rim[i + 1], b, rim[i], b, a, a, b, tip);
      far.push(rim[i], rim[i + 1], tip);
    }
  }
  const g = new THREE.InstancedBufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  // only there so that three.js shades smoothly, the shader takes the normal of the ground
  g.setAttribute('normal', new THREE.Float32BufferAttribute(new Float32Array(pos.length).fill(1), 3));
  g.setAttribute('aFoot', new THREE.Float32BufferAttribute(foot, 3));
  g.setAttribute('aBlade', new THREE.Float32BufferAttribute(blade, 2));
  g.setIndex(index);
  Object.assign(g.userData, { blades, strips, far: new THREE.BufferAttribute(new Uint16Array(far), 1) });
  return g;
}

/** Material of the lawn: lit exactly like the ground below. @param {Record<string, {value: any}>} shared uniforms of nature and terrain */
export function swardMaterial(shared, macro) {
  shared.uLawn ??= { value: 24 }; shared.tCover ??= { value: null };
  const m = new THREE.MeshStandardMaterial({ roughness: 0.95, metalness: 0, side: THREE.DoubleSide });
  m.userData.thin = true; // no corner shadows between blades
  m.onBeforeCompile = (s) => {
    for (const k of ['tGround', 'tCover', 'uGround', 'tTrack', 'uTrackSize', 'uTrackOn', 'uRain', 'uLawn']) s.uniforms[k] = shared[k];
    s.uniforms.tMacro = { value: macro };
    Object.assign(s.uniforms, windUniforms);
    s.vertexShader = s.vertexShader
      .replace('#include <common>', `#include <common>
attribute vec3 aFoot, aCell; attribute vec2 aBlade;
uniform float uLawn;
varying vec3 vBlade;
${GRASS_TONE_GLSL}
${GROUND_GLSL}
${CALM_GLSL}
${ZONE_GLSL}
${WIND_GLSL}`)
      .replace('#include <beginnormal_vertex>', `
// the cell is turned by quarters
vec2 kT = vec2(cos(aCell.z), sin(aCell.z));
mat2 kTurn = mat2(kT.x, kT.y, -kT.y, kT.x);
vec2 kFoot = aCell.xy + kTurn * (aFoot.xy - ${(CELL / 2).toFixed(1)});
KGround kG = kGroundAt(kFoot);
vec4 kCover = kCoverAt(kFoot);
float kTrack = kTrackAt(kFoot);
kCover.rgb = kHemColour(kCover.rgb, kTrack);
float kFar = distance(cameraPosition, vec3(kFoot.x, kG.y, kFoot.y)) / uLawn;
float kEnd = ${FIRST.toFixed(2)} + ${(1 - FIRST).toFixed(2)} * (1.0 - pow(aFoot.z, ${(1 / FALL).toFixed(4)}));
float kSize = smoothstep(0.04, 0.24, kCover.a) * (1.0 - smoothstep(0.24, 0.5, kTrack)) * (1.0 - smoothstep(kEnd * 0.72, kEnd, kFar));
// what is left grows wider and closes the gaps
vec2 kOut = kTurn * position.xz * kSize * (1.0 + 0.6 * smoothstep(${(FIRST * 0.8).toFixed(2)}, 0.8, kFar));
float kTall = (0.05 + kCover.a * ${(BLADE - 0.05).toFixed(3)}) * kSize, kHigh = position.y * kTall;
vec3 objectNormal = kG.n;`)
      .replace('#include <begin_vertex>', `
vec2 kSway = windAt(kFoot, aFoot.z * 9.0) * aBlade.x * kHigh * 0.38;
vec3 transformed = vec3(kFoot.x + kOut.x + kSway.x, kG.y - 0.004 + kHigh, kFoot.y + kOut.y + kSway.y);
// foot in the shade of the others, warm sunny tip; both fade with the distance until only the colour of the ground is left
float kCalm = kCalmAt(kFar);
vec3 kLit = mix(vec3(0.48, 0.57, 0.58), vec3(1.72, 1.5, 0.95), aBlade.x) * aBlade.y * (1.0 + aBlade.x * 0.2 * (windGust(kFoot) - 0.4) * uWind.z);
vBlade = kCover.rgb * mix(kLit, vec3(1.0), kCalm);`)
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
/** Texels per tile of the map of the lawn and of the cover */
const FINE = 4;

/**
 * Where grass stands tall (0 … 255 per texel): in the zones of grassPatch and in hems along the woods, the foot of rocks and, behind the
 * sand, the shore; but low among flowers, or it would hide them.
 * bloom: colour of the islands of flowers in the ground times their amount (RGBA per texel).
 * @param {import('../sim/map.js').TileMap} map
 * @param {{ forest: Float32Array, shore?: any }} terrain forest: cover per tile (forestCover), shore: distance to the bank (tileShoreDistance)
 */
export function tallField(map, { forest, shore }) {
  const { width: W, height: H } = map, edge = new Float32Array(W * H);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    let rock = 0;
    for (let j = Math.max(0, y - 1); j <= Math.min(H - 1, y + 1); j++) for (let i = Math.max(0, x - 1); i <= Math.min(W - 1, x + 1); i++) if (map.flags[j * W + i] & CLIFF) rock = 1;
    const f = forest[y * W + x];
    edge[y * W + x] = Math.max(rock, Math.min(1, Math.max(0, f - 0.01) * 12) * Math.min(1, Math.max(0, 0.9 - f) * 4));
  }
  const w = W * FINE, h = H * FINE, data = new Uint8Array(w * h), bloom = new Uint8Array(w * h * 4);
  // between the middles of the tiles
  const edgeAt = (x, z) => {
    const i = Math.max(0, Math.min(W - 2, Math.floor(x - 0.5))), j = Math.max(0, Math.min(H - 2, Math.floor(z - 0.5)));
    const u = Math.max(0, Math.min(1, x - 0.5 - i)), v = Math.max(0, Math.min(1, z - 0.5 - j)), k = j * W + i;
    return (edge[k] * (1 - u) + edge[k + 1] * u) * (1 - v) + (edge[k + W] * (1 - u) + edge[k + W + 1] * u) * v;
  };
  for (let j = 0, k = 0; j < h; j++) for (let i = 0; i < w; i++, k++) {
    const x = (i + 0.5) / FINE, z = (j + 0.5) / FINE, e = edgeAt(x, z);
    const rag = vnoise(x * 0.8, z * 0.8, 73) * 0.7 + vnoise(x * 2.4, z * 2.4, 74) * 0.3;
    const land = shore ? -sampleField(shore, x, z) : 99, bank = land < 5 ? smooth(1, 1.6, land + (rag - 0.5)) * smooth(3.6, 2.6, land + (rag - 0.5) * 2.4) : 0;
    const zone = Math.max(grassPatch(x, z), bank, e > 0.05 ? smooth(0.42, 0.62, e + (rag - 0.5) * 0.9) : 0);
    const { amount, kind } = flowerDrift(x, z);
    data[k] = 255 * zone * (1 - 0.85 * amount);
    if (amount > 0) { const c = DRIFT_COLOURS[DRIFT_KINDS.indexOf(kind)]; for (let q = 0; q < 3; q++) bloom[k * 4 + q] = 255 * amount * c[q]; }
  }
  return { data, bloom, w, h, at: (x, z) => data[Math.max(0, Math.min(h - 1, Math.floor(z * FINE))) * w + Math.max(0, Math.min(w - 1, Math.floor(x * FINE)))] / 255 };
}

export class Sward {
  /**
   * @param {{ renderer: THREE.WebGLRenderer, map: import('../sim/map.js').TileMap, terrain: import('./terrain.js').Terrain, shared: Record<string, {value: any}>,
   *   geometry: THREE.InstancedBufferGeometry|null, material: THREE.Material|null, tier: 'low'|'medium'|'high', macro: THREE.Texture, grass: THREE.Texture,
   *   field: ReturnType<typeof tallField>, tufts?: {x:number,z:number,s:number}[], rects?: () => Iterable<{x:number,y:number,w:number,h:number}> }} o
   *   tufts: throw a shade into the lawn; rects: things on which nothing grows
   */
  constructor({ renderer, map, terrain, shared, geometry, material, tier, macro, grass, field, tufts = [], rects = () => [] }) {
    Object.assign(this, { renderer, map, terrain, shared, tier, field, tufts, rects });
    this.kind = /** @type {const} */ ('sward');
    this.name = 'sward';
    this.chunks = [];
    this.shares = SWARD[tier].shares;
    this.reach = SWARD[tier].reach;
    this.userData = { winter: false };
    const M = terrain.M, linear = (t) => { t.minFilter = t.magFilter = THREE.LinearFilter; return t; };
    this.x0 = -Math.ceil(M / CELL); this.z0 = this.x0;
    this.nx = Math.ceil((map.width + M) / CELL) - this.x0; this.nz = Math.ceil((map.height + M) / CELL) - this.z0;
    /** Cells in which something grows, their middle heights */
    this.live = new Uint8Array(this.nx * this.nz);
    this.midY = new Float32Array(this.nx * this.nz);
    this.data = new Uint8Array(field.data.length * 4);
    this.tex = linear(new THREE.DataTexture(this.data, field.w, field.h, THREE.RGBAFormat));
    /** Colour of the islands of flowers; nothing blooms under houses and trees */
    this.bloom = new Uint8Array(field.bloom.length);
    this.bloomTex = linear(new THREE.DataTexture(this.bloom, field.w, field.h, THREE.RGBAFormat));
    // the cover, with the border around the map
    const wide = map.width + 2 * M, deep = map.height + 2 * M, ground = terrain.groundTextures();
    this.cover = new THREE.WebGLRenderTarget(wide * FINE, deep * FINE, { depthBuffer: false });
    linear(this.cover.texture);
    (shared.tCover ??= { value: null }).value = this.cover.texture;
    this.painter = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
      uniforms: {
        tSplat: { value: ground.tSplat }, uGround: { value: ground.size }, tMacro: { value: macro }, tGrass: { value: grass }, tLawn: { value: this.tex },
        uMapSize: { value: new THREE.Vector2(map.width, map.height) }, uRep: { value: 1 / TEX_REPEAT },
        // about one stroke of the picture per texel
        uLod: { value: Math.max(0, Math.log2((grass.image?.width ?? 512) / TEX_REPEAT / FINE) - 0.8) },
      },
      vertexShader: `varying vec2 vPlace;\nvoid main() { vPlace = uv * vec2(${wide.toFixed(1)}, ${deep.toFixed(1)}) - ${M.toFixed(1)}; gl_Position = vec4(position.xy, 0.0, 1.0); }`,
      fragmentShader: coverShader(tier === 'low'), depthTest: false, depthWrite: false, toneMapped: false,
    }));
    this.painter.frustumCulled = false;
    /** Bundles of the whole land, for the counters */
    this.count = 0;
    /** @type {THREE.Mesh[]} */
    this.meshes = [];
    if (geometry && material) {
      const { blades, strips, far } = geometry.userData;
      this.strips = strips;
      // own copies: the buffers go with this world, a successor on the same graphics context has its own
      const own = Object.fromEntries(Object.entries(geometry.attributes).map(([k, a]) => [k, a.clone()])), bent = geometry.index.clone(), flat = far.clone();
      this.meshes = this.shares.map((share, i) => {
        const g = new THREE.InstancedBufferGeometry();
        for (const [k, a] of Object.entries(own)) g.setAttribute(k, a);
        g.setIndex(i ? flat : bent);
        g.setDrawRange(0, Math.round(strips * share) * blades * (i ? 3 : 9));
        g.setAttribute('aCell', new THREE.InstancedBufferAttribute(new Float32Array(MOST * 3), 3).setUsage(THREE.DynamicDrawUsage));
        g.instanceCount = 0;
        const m = new THREE.Mesh(g, material);
        m.name = `sward-${i}`;
        m.frustumCulled = false; m.receiveShadow = true; m.castShadow = false;
        // before the ground: what the blades cover then costs the ground nothing, and its shader is the most expensive of all
        m.renderOrder = i - 10;
        return m;
      });
    }
    this.shown = true;
    this.refresh();
  }

  /** Where may the lawn grow and how tall, then the cover from it; called when houses come or go. */
  refresh() {
    const { map, data, field: { data: tall, w: W, h: H } } = this;
    this.version = this.terrain.version;
    for (let j = 0, k = 0; j < H; j++) for (let i = 0; i < W; i++, k++) {
      const f = map.flags[map.idx((i / FINE) | 0, (j / FINE) | 0)];
      // (cliffs are drawn as broken rock, not where heightAt() says: no blade there)
      data[k * 4] = f & (WATER | CLIFF) ? 0 : 255;
      data[k * 4 + 3] = this.field.bloom[k * 4] | this.field.bloom[k * 4 + 1] ? 255 : 0; // flowers here: the ground looks up their colour
      data[k * 4 + 1] = f & RESERVED ? tall[k] * 0.3 : f & OCCUPIED ? tall[k] * 0.7 : tall[k];
    }
    // nothing under houses, short beside them
    const spot = (x, y, w, h, ring, fn) => {
      for (let j = Math.max(0, (y - ring) * FINE); j < Math.min(H, (y + h + ring) * FINE); j++) for (let i = Math.max(0, (x - ring) * FINE); i < Math.min(W, (x + w + ring) * FINE); i++) fn((j * W + i) * 4);
    };
    const all = [...this.rects()];
    // (the short strip has a ragged rim: grass does not know the corners of a plot)
    for (const r of all) spot(r.x, r.y, r.w, r.h, 3, (o) => {
      const k = o / 4, x = ((k % W) + 0.5) / FINE, z = (Math.floor(k / W) + 0.5) / FINE;
      const far = Math.hypot(Math.max(r.x - x, 0, x - r.x - r.w), Math.max(r.y - z, 0, z - r.y - r.h));
      data[o + 1] *= 0.15 + 0.85 * smooth(0.3, 2.3, far + (vnoise(x * 0.9, z * 0.9, 77) - 0.5) * 2.2 + (vnoise(x * 2.7, z * 2.7, 78) - 0.5) * 0.7);
    });
    for (const r of all) spot(r.x, r.y, r.w, r.h, 0, (o) => { data[o] = data[o + 1] = 0; });
    // tall grass and tufts throw a shade away from the sun: that is what shows the zones from above
    const len = Math.hypot(SUN_DIR.x, SUN_DIR.z), sx = Math.round((SUN_DIR.x / len) * FINE * 0.45), sz = Math.round((SUN_DIR.z / len) * FINE * 0.45);
    for (let j = 0, k = 0; j < H; j++) for (let i = 0; i < W; i++, k++) {
      const o = Math.min(H - 1, j + sz) * W + Math.min(W - 1, i + sx);
      // the other way round towards the sun: its rim is lit
      const q = Math.max(0, j - sz) * W + Math.max(0, i - sx), dark = Math.max(0, data[o * 4 + 1] - data[k * 4 + 1]), light = Math.max(0, data[k * 4 + 1] - data[o * 4 + 1]);
      data[k * 4 + 2] = 128 + 0.5 * (dark - light * (data[q * 4 + 1] > 100 ? 1 : 0.5));
    }
    for (const t of this.tufts) {
      const x = Math.floor((t.x - (SUN_DIR.x / len) * 0.36) * FINE), z = Math.floor((t.z - (SUN_DIR.z / len) * 0.36) * FINE);
      if (x < 0 || z < 0 || x >= W || z >= H) continue;
      const o = (z * W + x) * 4;
      if (data[o + 1] > 100) data[o + 2] = Math.min(255, data[o + 2] + 45 * t.s);
    }
    const { bloom } = this.field;
    for (let k = 0; k < W * H; k++) {
      const f = map.flags[map.idx(((k % W) / FINE) | 0, ((k / W) / FINE) | 0)], on = data[k * 4] && !(f & (OCCUPIED | RESERVED)) ? 1 : 0;
      for (let q = 0; q < 3; q++) this.bloom[k * 4 + q] = bloom[k * 4 + q] * on;
    }
    this.bloomTex.needsUpdate = true;
    this.tex.needsUpdate = true;
    this.paint();
    if (this.tier === 'low') this.zonesToMesh();
    // cells in which nothing grows are not drawn at all
    if (!this.meshes.length) return;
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

  /** "low": the zones go into the corners of the terrain mesh (aTall), so that the ground needs no further texture for them. */
  zonesToMesh() {
    const { terrain: t, map, data, field: { w: W } } = this, attr = t.geometry.attributes.aTall;
    if (!attr) return;
    for (let gy = 0, k = 0; gy < t.GH; gy++) for (let gx = 0; gx < t.GW; gx++, k++) {
      const x = gx / t.R - t.M, z = gy / t.R - t.M;
      if (x < 0 || z < 0 || x >= map.width || z >= map.height) { attr.setXYZW(k, 0, 0, 0, 0.65); continue; }
      const o = (Math.floor(z * FINE) * W + Math.floor(x * FINE)) * 4;
      attr.setXYZW(k, this.bloom[o] / 255, this.bloom[o + 1] / 255, this.bloom[o + 2] / 255, 1 - data[o + 1] / 255);
    }
    attr.needsUpdate = true;
  }

  /** Draw the cover. */
  paint() {
    const r = this.renderer;
    if (!r) return;
    const target = r.getRenderTarget(), shadows = r.shadowMap.autoUpdate;
    r.shadowMap.autoUpdate = false;
    r.setRenderTarget(this.cover);
    r.render(this.painter, eye);
    r.setRenderTarget(target);
    r.shadowMap.autoUpdate = shadows;
  }

  /** Free what belongs to this world; geometries and material of the blades go with the scene. */
  dispose() { this.tex.dispose(); this.bloomTex.dispose(); this.cover.dispose(); this.painter.geometry.dispose(); this.painter.material.dispose(); }

  finalize(parent) { for (const m of this.meshes) parent.add(m); }
  hide() { /* the lawn follows the map of the land, see refresh() */ }
  /** Heights come from the terrain. */
  shiftY() { /* nothing stored here */ }
  set visible(v) { this.shown = v; for (const m of this.meshes) m.visible = v; }
  get visible() { return this.shown; }

  /**
   * Choose the cells around the camera.
   * @param {THREE.Frustum} frustum @param {THREE.Vector3} cam
   * @param {number} [zoom] shorter reach with a wide field of view (1 = 40°), where everything is smaller; phone upright: about 0.75
   * @param {import('./lod.js').LodCounter} [counter]
   */
  update(frustum, cam, zoom = 1, counter) {
    const reach = this.reach * zoom;
    if (!this.meshes.length) return;
    if (this.terrain.version !== this.version) this.refresh();
    (this.shared.uLawn ??= { value: 0 }).value = reach;
    const lists = this.shares.map(() => /** @type {number[][]} */ ([])), far = reach + 0.3;
    if (cam.y - far < this.terrain.waterY + 40) {
      const a = Math.max(0, Math.floor((cam.x - far) / CELL) - this.x0), b = Math.min(this.nx - 1, Math.floor((cam.x + far) / CELL) - this.x0);
      const c = Math.max(0, Math.floor((cam.z - far) / CELL) - this.z0), d = Math.min(this.nz - 1, Math.floor((cam.z + far) / CELL) - this.z0);
      for (let j = c; j <= d; j++) for (let i = a; i <= b; i++) {
        const k = j * this.nx + i;
        if (!this.live[k]) continue;
        const x = (this.x0 + i + 0.5) * CELL, z = (this.z0 + j + 0.5) * CELL, y = this.midY[k];
        // radius of a cell on a slope; the camera may move a little before the cells are chosen again
        const r = CELL * 0.8 + 0.3, l = levelAt(Math.hypot(x - cam.x, y - cam.y, z - cam.z) - r, reach, this.shares);
        if (l < 0 || lists[l].length >= MOST) continue;
        sphere.center.set(x, y, z); sphere.radius = r;
        if (!frustum.intersectsSphere(sphere)) continue;
        lists[l].push([x, z, (((i * 7 + j * 13 + ((i * j) % 3)) % 4) * Math.PI) / 2, (x - cam.x) ** 2 + (z - cam.z) ** 2]);
      }
    }
    this.meshes.forEach((m, i) => {
      const n = lists[i].length, g = /** @type {THREE.InstancedBufferGeometry} */ (m.geometry);
      const at = g.attributes.aCell;
      // near ones first, they cover the others
      lists[i].sort((a, b) => a[3] - b[3]).forEach((c, q) => { at.array[q * 3] = c[0]; at.array[q * 3 + 1] = c[1]; at.array[q * 3 + 2] = c[2]; });
      at.clearUpdateRanges(); at.addUpdateRange(0, Math.max(1, n) * 3); at.needsUpdate = true;
      g.instanceCount = n;
      counter?.add('sward', i, n);
    });
  }
}
const sphere = new THREE.Sphere(), eye = new THREE.Camera();
