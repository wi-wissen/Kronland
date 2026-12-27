// Terrain mesh from the simulation's height map. 1 tile = 1 world unit.
// One draw call: smooth mesh (optionally subdivided more finely), texture blending in the shader from
// grass, meadow, earth, sand, rock (triplanar) and snow via weights per corner.
// Tracks (paths, footprints in the snow) come from a data texture with one texel per tile (ground.js). The levelling under buildings
// is computed by the simulation (sim/systems/terrain.js); updateArea() takes changed heights into the mesh.

import * as THREE from 'three';
import { WATER, CLIFF, OCCUPIED } from '../sim/map.js';
import { terrainTextures, TEX_REPEAT, ROCK_REPEAT } from './textures.js';
import { getQuality } from './quality.js';
import { smooth, vnoise } from './noise.js';
import { tileShoreDistance, sampleField } from './waterField.js';
import { BLOOM_GLSL, CALM_GLSL, GRASS_PICTURE, GRASS_TONE_GLSL, ZONE_GLSL } from './meadow.js';
import { CliffForm, rockGlsl } from './cliff.js';
import { GROUND_WATER, GROUND_WATER_PARS, GROUND_WATER_ROUGH, GROUND_WATER_SKY, groundWaterUniforms } from './puddles.js';

/** Centimetres per world unit in height. */
export const HEIGHT_SCALE = 360;

const fbm2 = (x, y, seed) => vnoise(x, y, seed) * 0.6 + vnoise(x * 2.1, y * 2.1, seed + 1) * 0.3 + vnoise(x * 4.3, y * 4.3, seed + 2) * 0.1;

/**
 * How deep in the woods a tile lies (0 open … 1 dense): share of trees within two tiles. Buildings occupy several tiles with
 * the same owner and do not count.
 * @param {import('../sim/map.js').TileMap} map @returns {Float32Array}
 */
export function forestCover(map) {
  const { width: W, height: H, flags, owner } = map;
  const tree = new Uint8Array(W * H), out = new Float32Array(W * H);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const k = y * W + x, o = owner?.[k];
    if (!(flags[k] & OCCUPIED) || (flags[k] & WATER)) continue;
    const same = o && ((x > 0 && owner[k - 1] === o) || (x < W - 1 && owner[k + 1] === o) || (y > 0 && owner[k - W] === o) || (y < H - 1 && owner[k + W] === o));
    if (!same) tree[k] = 1;
  }
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    let n = 0;
    for (let j = Math.max(0, y - 2); j <= Math.min(H - 1, y + 2); j++) for (let i = Math.max(0, x - 2); i <= Math.min(W - 1, x + 2); i++) n += tree[j * W + i];
    out[y * W + x] = smooth(2, 9, n);
  }
  return out;
}

export class Terrain {
  /**
   * @param {import('../sim/map.js').TileMap} map
   * @param {number} waterLevel
   * @param {import('./quality.js').QualitySettings} [quality]
   */
  constructor(map, waterLevel, quality = getQuality()) {
    this.map = map;
    this.q = quality;
    const W = map.width, H = map.height;
    this.W = W; this.H = H;
    this.R = quality.terrainDetail;          // mesh points per tile
    this.M = quality.margin;                 // border terrain in tiles
    this.waterY = waterLevel / HEIGHT_SCALE - 0.12;
    this.waterLevelY = waterLevel / HEIGHT_SCALE;
    /** Height of the drawn water surface: a little above the water line, the water shader draws the bank (water.js) */
    this.surfaceY = this.waterY + 0.08;

    /** Called after updateArea() with the affected world area @type {((a: any) => void)|null} */
    this.onArea = null;
    /** Building surfaces whose edge corners lie exactly on the plane (id → rectangle, y0: fixed height instead of that of the map) */
    this.pads = new Map();
    // corner heights = mean of the adjacent tiles
    this.corners = new Float32Array((W + 1) * (H + 1));
    this.computeCorners(0, 0, W, H);
    this.buildGrid();
    this.uniforms = {
      uSnow: { value: 0 }, uWet: { value: 0 },
      uMapSize: { value: new THREE.Vector2(W, H) }, uWaterY: { value: this.waterY },
      // Tracks (ground.js): one texel per tile, R = strength in the picture, G = axis of the footprints
      tTrack: { value: /** @type {THREE.Texture|null} */ (null) }, uTrackOn: { value: 0 },
      // Lawn (sward.js): its map with zones of short and tall grass (uZones 1: there is one), reach of the blades around the camera (0: none)
      tLawn: { value: /** @type {THREE.Texture|null} */ (null) }, tBloom: { value: /** @type {THREE.Texture|null} */ (null) }, uZones: { value: 0 }, uLawn: { value: 0 },
      // Puddles and the run-up of the waves (puddles.js)
      ...groundWaterUniforms(),
    };
    this.mesh = this.buildMesh();
  }

  /** Corner heights in the corner region [i0..i1]×[j0..j1] from the simulation's tile heights (building surfaces exactly flat). */
  computeCorners(i0, j0, i1, j1) {
    const { W, H, map } = this;
    i0 = Math.max(0, i0); j0 = Math.max(0, j0); i1 = Math.min(W, i1); j1 = Math.min(H, j1);
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
      let sum = 0, n = 0;
      for (let y = j - 1; y <= j; y++) for (let x = i - 1; x <= i; x++) {
        if (x < 0 || y < 0 || x >= W || y >= H) continue;
        sum += map.heights[map.idx(x, y)]; n++;
      }
      this.corners[j * (W + 1) + i] = sum / n / HEIGHT_SCALE;
    }
    // corners on the edge of a building surface lie on its plane (mean if two surfaces touch)
    let acc = null;
    for (const r of this.pads.values()) {
      if (r.x > i1 || r.x + r.w < i0 || r.y > j1 || r.y + r.h < j0) continue;
      const v = r.y0 ?? map.heights[map.idx(r.x, r.y)] / HEIGHT_SCALE;
      for (let j = Math.max(j0, r.y); j <= Math.min(j1, r.y + r.h); j++) for (let i = Math.max(i0, r.x); i <= Math.min(i1, r.x + r.w); i++) {
        const k = j * (W + 1) + i;
        acc ??= new Map();
        const a = acc.get(k);
        if (a) { a[0] += v; a[1]++; } else acc.set(k, [v, 1]);
      }
    }
    if (acc) for (const [k, [sum, n]] of acc) this.corners[k] = sum / n;
  }

  // ---------- Height grid ----------

  /** Fine height grid including border terrain; intermediate points via Catmull-Rom (smooth hills). */
  buildGrid() {
    const { W, H, R, M } = this;
    const GW = (W + 2 * M) * R + 1, GH = (H + 2 * M) * R + 1;
    this.GW = GW; this.GH = GH;
    const g = new Float32Array(GW * GH);
    const cw = W + 1;
    // corner height at any (also outer) corner: outside it is continued
    const edgeLand = (i, j) => this.corners[Math.max(0, Math.min(H, j)) * cw + Math.max(0, Math.min(W, i))];
    const outer = (i, j) => {
      const ci = Math.max(0, Math.min(W, i)), cj = Math.max(0, Math.min(H, j));
      const base = edgeLand(ci, cj);
      const d = Math.max(Math.abs(i - ci), Math.abs(j - cj));
      if (d === 0) return base;
      const n = fbm2(i * 0.11, j * 0.11, 9);
      if (base < this.waterLevelY + 0.2) return Math.min(base, this.waterLevelY - 0.3) - 2.5 * smooth(0, M, d); // sea continues, down to the depth of the open sea (water.js)
      // land: gently rising, wooded hills as a map frame (below the snow line)
      const v = base + Math.min(1, d / 10) * (1.2 + n * 3.5) * smooth(0, 14, d) + (n - 0.5) * 0.4 * Math.min(1, d / 3);
      const hill = Math.min(v, Math.max(base, this.waterLevelY + 6.5));
      // at its end the land goes down to the sea in a round, ragged coast (it used to be cut off in the air)
      const round = M - Math.hypot(i - ci, j - cj) + (n - 0.5) * M * 0.35;
      // small bays and noses, none at the very end: the sea has to be deep there
      const left = round + (fbm2(i * 0.34, j * 0.34, 15) - 0.5) * 5 * smooth(M * 0.12, M * 0.4, round), coast = smooth(M * 0.04, M * 0.5, left), sea = this.waterLevelY - 2.9;
      // cliffs take turns with low stretches where the land runs out in a beach
      const low = smooth(0.42, 0.56, fbm2(i * 0.085, j * 0.085, 13)) * (1 - smooth(M * 0.35, M * 0.95, left)), top = hill + (Math.min(hill, this.waterLevelY + 0.75) - hill) * low;
      return sea + (top - sea) * coast;
    };
    this.outer = outer;
    // compute the extended corner grid once (edge + 2 for the Catmull-Rom neighbours)
    const E = M + 2, EW = W + 2 * E + 1;
    this.E = E; this.EW = EW;
    this.ext = new Float32Array(EW * (H + 2 * E + 1));
    for (let j = -E; j <= H + E; j++) for (let i = -E; i <= W + E; i++) this.ext[(j + E) * EW + i + E] = outer(i, j);
    this.grid = g;
    this.fillGrid(0, 0, GW - 1, GH - 1);
  }

  /** Fine mesh points in the area [gx0..gx1]×[gy0..gy1] from the extended corner grid (Catmull-Rom). */
  fillGrid(gx0, gy0, gx1, gy1) {
    const { W, H, R, M, E, EW, GW, ext, grid: g } = this;
    const C = (i, j) => ext[(Math.max(-E, Math.min(H + E, j)) + E) * EW + Math.max(-E, Math.min(W + E, i)) + E];
    const cr = (p0, p1, p2, p3, t) => {
      const t2 = t * t, t3 = t2 * t;
      return 0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3);
    };
    for (let gy = gy0; gy <= gy1; gy++) for (let gx = gx0; gx <= gx1; gx++) {
      const fx = gx / R - M, fz = gy / R - M;
      const i = Math.floor(fx), j = Math.floor(fz), tx = fx - i, tz = fz - j;
      let v;
      if (tx === 0 && tz === 0) v = C(i, j);
      else {
        const rows = [];
        for (let k = -1; k <= 2; k++) rows.push(cr(C(i - 1, j + k), C(i, j + k), C(i + 1, j + k), C(i + 2, j + k), tx));
        v = cr(rows[0], rows[1], rows[2], rows[3], tz);
        // limit overshoot so that shores do not bulge beyond the neighbours
        // points on a cell edge depend only on its two corners
        const i1 = tx === 0 ? i : i + 1, j1 = tz === 0 ? j : j + 1;
        const lo = Math.min(C(i, j), C(i1, j), C(i, j1), C(i1, j1));
        const hi = Math.max(C(i, j), C(i1, j), C(i, j1), C(i1, j1));
        // flat cells and edges (e.g. building surfaces) stay exactly flat
        v = lo === hi ? lo : Math.max(lo - 0.15, Math.min(hi + 0.15, v));
      }
      g[gy * GW + gx] = v;
    }
  }

  gridY(gx, gy) {
    gx = Math.max(0, Math.min(this.GW - 1, gx)); gy = Math.max(0, Math.min(this.GH - 1, gy));
    return this.grid[gy * this.GW + gx];
  }

  cornerY(i, j) {
    return this.gridY((i + this.M) * this.R, (j + this.M) * this.R);
  }

  /** Values of a mesh attribute (`size` per point) between the points, split into triangles like the mesh. @returns {number[]} */
  sample(x, z, data, size) {
    const { GW, GH, R, M } = this;
    const fx = Math.max(0, Math.min(GW - 1, (x + M) * R)), fz = Math.max(0, Math.min(GH - 1, (z + M) * R));
    const i = Math.min(GW - 2, Math.floor(fx)), j = Math.min(GH - 2, Math.floor(fz)), u = fx - i, v = fz - j, k = j * GW + i;
    const lower = u + v <= 1, out = [];
    for (let q = 0; q < size; q++) {
      const a = data[k * size + q], b = data[(k + 1) * size + q], c = data[(k + GW) * size + q], d = data[(k + GW + 1) * size + q];
      out.push(lower ? a + (b - a) * u + (c - a) * v : d + (c - d) * (1 - u) + (b - d) * (1 - v));
    }
    return out;
  }

  /** Height at any world position (matches the triangles of the mesh): the one height for everything that stands on the ground. */
  heightAt(x, z) {
    const fx = (x + this.M) * this.R, fz = (z + this.M) * this.R;
    const i = Math.floor(fx), j = Math.floor(fz);
    const tx = fx - i, tz = fz - j;
    const a = this.gridY(i, j), b = this.gridY(i + 1, j), c = this.gridY(i, j + 1), d = this.gridY(i + 1, j + 1);
    // same triangle split as in the mesh
    if (tx + tz <= 1) return a + (b - a) * tx + (c - a) * tz;
    return d + (c - d) * (1 - tx) + (b - d) * (1 - tz);
  }

  /** Height of what is drawn: like heightAt(), but on cliff tiles the broken rock. For picking, camera and stones on the rock. */
  surfaceAt(x, z) { return this.cliff.heightAt(x, z); }

  /** Build height of a surface (for buildings). */
  rectHeight(x, y, w, h) {
    let max = -Infinity, sum = 0, n = 0;
    for (let j = y; j <= y + h; j++) for (let i = x; i <= x + w; i++) {
      const v = this.cornerY(i, j);
      max = Math.max(max, v); sum += v; n++;
    }
    return Math.min(max, sum / n + 0.15);
  }

  // ---------- Mesh ----------

  buildMesh() {
    const { GW, GH, R, M } = this;
    // blocked cliff tiles are drawn as broken rock: finer cells, points appended after those of the grid (cliff.js)
    this.cliff = new CliffForm(this, this.q.cliffDetail ?? 1);
    this.cliff.shape(0, 0, this.W - 1, this.H - 1);
    const idx = this.cliff.index(), extra = this.cliff.points, count = GW * GH + extra.length;
    const pos = new Float32Array(count * 3);
    for (let gy = 0; gy < GH; gy++) for (let gx = 0; gx < GW; gx++) {
      this.cliff.placeOf(gx / R - M, gy / R - M, pos, (gy * GW + gx) * 3);
    }
    extra.forEach(([x, z], i) => this.cliff.placeOf(x, z, pos, (GW * GH + i) * 3));
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setIndex(new THREE.BufferAttribute(idx, 1));
    g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(count * 3), 3));
    this.splatA = new Float32Array(count * 4);
    this.splatB = new Float32Array(count * 4);
    g.setAttribute('splatA', new THREE.BufferAttribute(this.splatA, 4));
    g.setAttribute('splatB', new THREE.BufferAttribute(this.splatB, 4));
    // Zones of the meadow on "low" (Sward.zonesToMesh); elsewhere the shader reads the map of the lawn. rgb: islands of flowers, a: 1 − height
    // of the grass – meshes without it (pits of the mines) get 0, 0, 0, 1: short grass without flowers
    if (this.q.tier === 'low') g.setAttribute('aTall', new THREE.BufferAttribute(Float32Array.from({ length: count * 4 }, (_, i) => (i % 4 < 3 ? 0 : 0.65)), 4));
    this.geometry = g;
    this.computeNormals(0, 0, GW - 1, GH - 1);
    this.computeSplat(0, 0, GW - 1, GH - 1);
    this.dressCliff();
    g.computeBoundingSphere();
    g.computeBoundingBox();

    const mat = this.material();
    const m = new THREE.Mesh(g, mat);
    m.receiveShadow = true;
    m.name = 'terrain';
    return m;
  }

  /** Blend weights per mesh point in the area [gx0..gx1]×[gy0..gy1]. */
  computeSplat(gx0, gy0, gx1, gy1) {
    const { GW, R, M } = this;
    for (let gy = gy0; gy <= gy1; gy++) for (let gx = gx0; gx <= gx1; gx++) this.splatPoint(gy * GW + gx, gx / R - M, gy / R - M, this.grid[gy * GW + gx]);
    this.geometry.attributes.splatA.needsUpdate = true;
    this.geometry.attributes.splatB.needsUpdate = true;
  }

  /** Blend weights of one mesh point k at a place; its normal must be up to date. broken: rock of cliff.js, there the shader decides where snow lies */
  splatPoint(k, x, z, y, broken = false) {
    const { map, W, H } = this;
    const nrm = this.geometry.attributes.normal.array;
    const wl = this.waterLevelY;
    const snowLine = wl + 9.2;
    // distance to the water border, once and from the flags: stays the same when the ground is levelled
    this.shore ??= tileShoreDistance(map);
    this.forest ??= forestCover(map); // as at the start: felled woods keep their floor
    const cliffAt = (x, z) => {
      const tx = Math.max(0, Math.min(W - 1, Math.floor(x))), tz = Math.max(0, Math.min(H - 1, Math.floor(z)));
      return map.flags[tz * W + tx] & CLIFF ? 1 : 0;
    };
    const ny = nrm[k * 3 + 1];
    const slope = 1 - ny; // 0 = eben
    const n1 = fbm2(x * 0.09, z * 0.09, 3), n2 = fbm2(x * 0.23, z * 0.23, 5), n3 = fbm2(x * 0.5, z * 0.5, 7);
    // cliff proximity from the tiles of the corner
    let cliff = 0;
    for (const [dx, dz] of [[-0.5, -0.5], [0.5, -0.5], [-0.5, 0.5], [0.5, 0.5]]) cliff += cliffAt(x + dx, z + dz);
    cliff /= 4;
    let forest = 0;
    if (x > -0.5 && z > -0.5 && x < W + 0.5 && z < H + 0.5) for (const [dx, dz] of [[-0.5, -0.5], [0.5, -0.5], [-0.5, 0.5], [0.5, 0.5]]) {
      forest += this.forest[Math.max(0, Math.min(H - 1, Math.floor(z + dz))) * W + Math.max(0, Math.min(W - 1, Math.floor(x + dx)))] / 4;
    }
    const above = y - wl;
    const outside = Math.max(-x, -z, x - W, z - H);
    // bare rock only where the map has a cliff (and beyond its edge); short steep steps in the meadow – the edge of a
    // levelled plot – are banks of earth and grass instead of strips of asphalt
    const steep = outside > 0 || cliff > 0 ? 0 : 0.16;
    let rock = Math.max(smooth(0.2 + steep, 0.4 + steep, slope + (n3 - 0.5) * 0.12), cliff * smooth(0.08, 0.2, slope) * 0.95);
    let snow = smooth(snowLine - 1.2, snowLine + 1.0, y + (n2 - 0.5) * 2.5) * (broken ? 1 : 1 - smooth(0.38, 0.6, slope) * 0.75);
    let sand = 0;
    // sand only on the shore: strip along the rounded bank (no tile steps), its width varies with noise – in places the
    // grass comes down to the water, in bays there is a small beach
    const inland = -sampleField(this.shore, x, z), width = 0.1 + 1.5 * smooth(0.35, 0.75, n2);
    // (the coast beyond the map is unknown to it: there the height tells)
    const land = outside > 1 ? Math.min(3, above * 2.4) : inland;
    if (land < 2) sand = smooth(width + 0.55, width - 0.5, land) * smooth(0.55, 0.25, above);
    // earth: scattered patches, slope feet, scree below cliffs
    let dirt = smooth(0.66, 0.8, n1 * 0.6 + n3 * 0.4) * 0.7 + smooth(0.12, 0.26, slope) * (1 - rock) * 0.42;
    const meadow = smooth(0.48, 0.66, n2 * 0.7 + n1 * 0.3);
    // outside the map: more rock/forest ground so the edge stays readable
    if (outside > 0) dirt = Math.max(dirt, smooth(0, 6, outside) * 0.25);
    snow = Math.min(snow, 1);
    if (!broken) rock = Math.min(rock, 1 - snow * 0.6);
    sand *= 1 - rock;
    this.splatA[k * 4] = meadow;
    this.splatA[k * 4 + 1] = Math.min(1, dirt);
    this.splatA[k * 4 + 2] = sand;
    this.splatA[k * 4 + 3] = rock;
    this.splatB[k * 4] = snow;
    this.splatB[k * 4 + 1] = Math.max(0, Math.min(1, -above * 1.2 + 0.1)); // wet/under water
    this.splatB[k * 4 + 2] = forest;
    this.splatB[k * 4 + 3] = 0;
  }

  /**
   * Normals, weights and bend of the broken rock in an area of tiles (all without one).
   * @param {{x0:number,z0:number,x1:number,z1:number}} [a] @returns {[number, number]|null} first and last appended point touched
   */
  dressCliff(a) {
    const { GW, GH, R, M, cliff } = this, pos = this.geometry.attributes.position.array, nrm = this.geometry.attributes.normal.array;
    const point = (k, x, z) => {
      cliff.placeOf(x, z, pos, k * 3);
      const bend = cliff.normalAt(x, z, nrm, k * 3);
      this.splatPoint(k, pos[k * 3], pos[k * 3 + 2], pos[k * 3 + 1], true);
      this.splatB[k * 4 + 3] = bend;
    };
    // points of the grid inside the rock; those on its edge keep the normal of the ground, so that no seam shows
    for (const key of cliff.tiles.keys()) {
      const tx = key % this.W, tz = (key / this.W) | 0;
      if (a && (tx > a.x1 || tx + 1 < a.x0 || tz > a.z1 || tz + 1 < a.z0)) continue;
      for (let j = 0; j <= R; j++) for (let i = 0; i <= R; i++) if (cliff.inside(tx + i / R, tz + j / R) > 0) point((((tz + M) * R + j) * GW) + (tx + M) * R + i, tx + i / R, tz + j / R);
    }
    let first = Infinity, last = -1;
    cliff.points.forEach(([x, z], i) => {
      if (a && (x < a.x0 || x > a.x1 || z < a.z0 || z > a.z1)) return;
      point(GW * GH + i, x, z);
      first = Math.min(first, i); last = i;
    });
    return last < 0 ? null : [GW * GH + first, GW * GH + last];
  }

  // ---------- Height changes from the simulation ----------

  /**
   * Remember a building surface: its edge corners lie exactly on the plane. Returns true if new.
   */
  setPad(id, x, y, w, h) {
    if (this.pads.has(id)) return false;
    this.pads.set(id, { x, y, w, h });
    this.updateArea(x, y, w, h);
    return true;
  }

  /** Forget a building surface (demolition); the ground stays flat in the simulation, only the corners smooth out. */
  clearPad(id) {
    const r = this.pads.get(id);
    if (!r) return;
    this.pads.delete(id);
    this.updateArea(r.x, r.y, r.w, r.h);
  }

  /**
   * Take changed tile heights (rectangle in tiles) into the mesh: corners, fine grid (Catmull-Rom
   * reaches two corners far), positions, normals and texture weights (rock by steepness) in the area.
   * @returns {{x0:number,z0:number,x1:number,z1:number}} affected world area
   */
  updateArea(x, y, w, h) {
    const { W, H, R, M, E, EW, GW, GH } = this;
    // corners of the tiles in the rectangle
    const i0 = Math.max(0, x), j0 = Math.max(0, y), i1 = Math.min(W, x + w), j1 = Math.min(H, y + h);
    this.computeCorners(i0, j0, i1, j1);
    // extended grid: at the map edge also the outer corners (they continue the edge)
    const ei0 = i0 === 0 ? -E : i0, ej0 = j0 === 0 ? -E : j0, ei1 = i1 === W ? W + E : i1, ej1 = j1 === H ? H + E : j1;
    for (let j = ej0; j <= ej1; j++) for (let i = ei0; i <= ei1; i++) this.ext[(j + E) * EW + i + E] = this.outer(i, j);
    // fine points that depend on these corners (Catmull-Rom: ±2 corners)
    const clampX = (v) => Math.max(0, Math.min(GW - 1, v)), clampY = (v) => Math.max(0, Math.min(GH - 1, v));
    const gx0 = clampX((ei0 - 2 + M) * R), gx1 = clampX((ei1 + 2 + M) * R);
    const gy0 = clampY((ej0 - 2 + M) * R), gy1 = clampY((ej1 + 2 + M) * R);
    this.fillGrid(gx0, gy0, gx1, gy1);
    // broken rock looks at the slope of its wider surroundings: two tiles more
    const rock = { x0: gx0 / R - M - 2, z0: gy0 / R - M - 2, x1: gx1 / R - M + 2, z1: gy1 / R - M + 2 };
    this.cliff.shape(Math.floor(rock.x0), Math.floor(rock.z0), Math.floor(rock.x1), Math.floor(rock.z1));
    const pos = this.geometry.attributes.position;
    // normals further out (neighbouring surfaces), texture weights in the same area
    const nx0 = clampX(gx0 - 3 * R), nx1 = clampX(gx1 + 3 * R), ny0 = clampY(gy0 - 3 * R), ny1 = clampY(gy1 + 3 * R);
    for (let gy = ny0; gy <= ny1; gy++) for (let gx = nx0; gx <= nx1; gx++) this.cliff.placeOf(gx / R - M, gy / R - M, pos.array, (gy * GW + gx) * 3);
    this.computeNormals(nx0, ny0, nx1, ny1);
    this.computeSplat(nx0, ny0, nx1, ny1);
    const fine = this.dressCliff({ x0: rock.x0 - 1, z0: rock.z0 - 1, x1: rock.x1 + 1, z1: rock.z1 + 1 });
    const start = ny0 * GW, count = (ny1 - ny0 + 1) * GW;
    for (const [attr, n] of [[pos, 3], [this.geometry.attributes.normal, 3], [this.geometry.attributes.splatA, 4], [this.geometry.attributes.splatB, 4]]) {
      // several areas can change in one frame: three.js drops the ranges after the upload
      attr.addUpdateRange?.(start * n, count * n);
      if (fine) attr.addUpdateRange?.(fine[0] * n, (fine[1] - fine[0] + 1) * n);
      attr.needsUpdate = true;
    }
    if (this.ground) this.fillGround(nx0, ny0, nx1, ny1);
    this.version = (this.version ?? 0) + 1;
    const area = { x0: gx0 / R - M, z0: gy0 / R - M, x1: gx1 / R - M, z1: gy1 / R - M };
    this.onArea?.(area);
    return area;
  }

  /**
   * Recompute normals of the mesh points in the area – same weighting as
   * BufferGeometry.computeVertexNormals (face normals weighted by area), so that no seams appear.
   */
  computeNormals(gx0, gy0, gx1, gy1) {
    const { GW, GH } = this;
    const p = this.geometry.attributes.position.array, n = this.geometry.attributes.normal.array;
    for (let gy = gy0; gy <= gy1; gy++) for (let gx = gx0; gx <= gx1; gx++) { const k = (gy * GW + gx) * 3; n[k] = n[k + 1] = n[k + 2] = 0; }
    const inside = (v) => { const gx = v % GW, gy = (v / GW) | 0; return gx >= gx0 && gx <= gx1 && gy >= gy0 && gy <= gy1; };
    const tri = (a, b, c) => {
      const cbx = p[c * 3] - p[b * 3], cby = p[c * 3 + 1] - p[b * 3 + 1], cbz = p[c * 3 + 2] - p[b * 3 + 2];
      const abx = p[a * 3] - p[b * 3], aby = p[a * 3 + 1] - p[b * 3 + 1], abz = p[a * 3 + 2] - p[b * 3 + 2];
      const x = cby * abz - cbz * aby, y = cbz * abx - cbx * abz, z = cbx * aby - cby * abx;
      for (const v of [a, b, c]) if (inside(v)) { n[v * 3] += x; n[v * 3 + 1] += y; n[v * 3 + 2] += z; }
    };
    for (let qy = Math.max(0, gy0 - 1); qy <= Math.min(GH - 2, gy1); qy++) for (let qx = Math.max(0, gx0 - 1); qx <= Math.min(GW - 2, gx1); qx++) {
      const a = qy * GW + qx, b = a + 1, c = a + GW, d = c + 1;
      tri(a, c, b); tri(b, c, d);
    }
    for (let gy = gy0; gy <= gy1; gy++) for (let gx = gx0; gx <= gx1; gx++) {
      const k = (gy * GW + gx) * 3, l = Math.hypot(n[k], n[k + 1], n[k + 2]) || 1;
      n[k] /= l; n[k + 1] /= l; n[k + 2] /= l;
    }
  }

  // ---------- Ground for the plants ----------

  /**
   * The ground as textures with one texel per mesh point, for the vertex shaders of grass and flowers (GROUND_GLSL in meadow.js):
   * tGround = height, normal x and z; tSplat = painted meadow, earth, where nothing grows (sand, rock, snow, water), woods.
   * Built on first use, kept up to date by updateArea().
   */
  groundTextures() {
    if (!this.ground) {
      const { GW, GH } = this, make = (data, type, filter) => {
        const t = new THREE.DataTexture(data, GW, GH, THREE.RGBAFormat, type);
        t.minFilter = t.magFilter = filter;
        // three.js honours update ranges even for the first upload, everything else would stay zero: rows only after it
        t.onUpdate = () => { t.userData.sent = true; };
        return t;
      };
      this.ground = {
        tGround: make(new Float32Array(GW * GH * 4), THREE.FloatType, THREE.NearestFilter),
        tSplat: make(new Uint8Array(GW * GH * 4), THREE.UnsignedByteType, THREE.LinearFilter),
        size: new THREE.Vector4(this.M, this.R, GW, GH),
      };
      this.fillGround(0, 0, GW - 1, GH - 1);
    }
    return this.ground;
  }

  /** Copy the mesh points in the area into the textures of groundTextures(). */
  fillGround(gx0, gy0, gx1, gy1) {
    const { GW, grid, splatA: a, splatB: b } = this, n = this.geometry.attributes.normal.array, { tGround, tSplat } = this.ground;
    const h = tGround.image.data, s = tSplat.image.data;
    for (let gy = gy0; gy <= gy1; gy++) {
      for (let gx = gx0; gx <= gx1; gx++) {
        const k = gy * GW + gx, o = k * 4;
        h[o] = grid[k]; h[o + 1] = n[k * 3]; h[o + 2] = n[k * 3 + 2];
        s[o] = a[o] * 255; s[o + 1] = a[o + 1] * 255; s[o + 2] = Math.min(1, Math.max(a[o + 2], a[o + 3], b[o], b[o + 1])) * 255; s[o + 3] = b[o + 2] * 255;
      }
      for (const t of [tGround, tSplat]) if (t.userData.sent) t.addUpdateRange((gy * GW + gx0) * 4, (gx1 - gx0 + 1) * 4);
    }
    tGround.needsUpdate = tSplat.needsUpdate = true;
  }

  /** Build height of a surface according to the simulation (plane after levelling), in world units. */
  padY(height) { return height / HEIGHT_SCALE; }

  // ---------- Material ----------

  material() {
    const q = this.q;
    const tex = terrainTextures(q.textureSize, q.anisotropy);
    const mat = new THREE.MeshStandardMaterial({ roughness: 0.92, metalness: 0, color: 0xffffff });
    const u = this.uniforms;
    Object.assign(u, {
      tGrass: { value: tex.grass }, tMeadow: { value: tex.meadow }, tDirt: { value: tex.dirt }, tSand: { value: tex.sand },
      tRock: { value: tex.rock }, tSnow: { value: tex.snow }, tMacro: { value: tex.macro },
      uRep: { value: 1 / TEX_REPEAT }, uRockRep: { value: 1 / ROCK_REPEAT },
    });
    const bump = q.terrainBump ? 1 : 0;
    const lite = q.tier === 'low' ? 1 : 0; // fewer texture samples for weak devices
    const beach = !!q.waterDetail;
    mat.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, u);
      shader.vertexShader = shader.vertexShader
        .replace('#include <common>', `#include <common>
attribute vec4 splatA;
attribute vec4 splatB;
#if ${lite}
attribute vec4 aTall;
varying vec4 vTall;
#endif
varying vec4 vSplatA;
varying vec4 vSplatB;
varying vec3 vWPos;
varying vec3 vWNrm;`)
        .replace('#include <worldpos_vertex>', `#include <worldpos_vertex>
vSplatA = splatA; vSplatB = splatB;
#if ${lite}
vTall = aTall;
#endif
vWPos = (modelMatrix * vec4(transformed, 1.0)).xyz;
vWNrm = normalize(mat3(modelMatrix) * objectNormal);`);
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', `#include <common>
uniform sampler2D tGrass, tMeadow, tDirt, tSand, tRock, tSnow, tMacro, tTrack, tLawn, tBloom;
uniform float uLawn, uZones;
uniform float uRep, uRockRep, uSnow, uWet, uWaterY, uTrackOn;
uniform vec2 uMapSize;
varying vec4 vSplatA;
varying vec4 vSplatB;
#if ${lite}
varying vec4 vTall;
#endif
varying vec3 vWPos;
varying vec3 vWNrm;
${GROUND_WATER_PARS(beach)}
float kH = 0.0;
// Two counter-rotated samples against visible tile repetition
vec3 kSample(sampler2D t, vec2 uv, float m) {
#if ${lite}
  return texture2D(t, uv).rgb;
#else
  vec3 a = texture2D(t, uv).rgb;
  vec2 uv2 = mat2(0.8, -0.6, 0.6, 0.8) * uv * 0.43 + vec2(0.31, 0.17);
  vec3 b = texture2D(t, uv2).rgb;
  return mix(a, b, smoothstep(0.35, 0.65, m));
#endif
}
${GRASS_TONE_GLSL}
${CALM_GLSL}
${ZONE_GLSL}
${BLOOM_GLSL}
${rockGlsl(!!lite)}
float kHash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
// Walking direction from the track texture (G/A = cos 2θ, sin 2θ, see ground.js packTracks); east without one
vec2 kDirOf(vec4 t) {
  vec2 cs = t.ga * 2.0 - 1.0;
  if (dot(cs, cs) < 0.004) return vec2(1.0, 0.0);
  float th = 0.5 * atan(cs.y, cs.x);
  return vec2(cos(th), sin(th));
}
// Bicubic (B-spline) lookup from four linear taps: round bends instead of tile corners. p in texels (= tiles)
vec4 kCubicW(float v) {
  vec4 n = vec4(1.0, 2.0, 3.0, 4.0) - v;
  vec4 c = n * n * n;
  float x = c.x, y = c.y - 4.0 * c.x, z = c.z - 4.0 * c.y + 6.0 * c.x;
  return vec4(x, y, z, 6.0 - x - y - z) * (1.0 / 6.0);
}
vec4 kBicubic(sampler2D t, vec2 p, vec2 size) {
  p -= 0.5;
  vec2 f = fract(p);
  p -= f;
  vec4 xc = kCubicW(f.x), yc = kCubicW(f.y);
  vec4 c = p.xxyy + vec2(-0.5, 1.5).xyxy;
  vec4 sw = vec4(xc.xz + xc.yw, yc.xz + yc.yw);
  vec4 o = (c + vec4(xc.yw, yc.yw) / sw) / size.xxyy;
  vec4 s0 = texture2D(t, o.xz), s1 = texture2D(t, o.yz), s2 = texture2D(t, o.xw), s3 = texture2D(t, o.yw);
  float sx = sw.x / (sw.x + sw.y), sy = sw.z / (sw.z + sw.w);
  return mix(mix(s3, s2, sx), mix(s1, s0, sx), sy);
}
// One walker's trail: oval prints in left/right pairs along the walking direction d, near the middle of the path
// (w relative to the tile centre, three prints per tile so neighbouring tiles continue the row; spread = how far the
// walker strays from the middle). x = print, y = its shaded side (light from one side: a shallow hollow).
vec2 kTrail(vec2 w, vec2 d, float layer, vec2 size, float spread) {
  float ang = (kHash(vec2(layer, 1.7)) - 0.5) * 0.35;
  float ca = cos(ang), sa = sin(ang);
  vec2 dd = vec2(d.x * ca - d.y * sa, d.x * sa + d.y * ca);
  float u = dot(w, dd) + layer * 0.137;
  float v = dot(w, vec2(-dd.y, dd.x)) - (kHash(vec2(layer, 9.1)) - 0.5) * spread;
  float i = floor(u * 3.0 + 0.5);
  float j = kHash(vec2(i, layer + 3.3)) - 0.5;
  float side = mod(i, 2.0) * 2.0 - 1.0;
  vec2 q = vec2((u - i / 3.0 - j * 0.05) / size.x, (v - side * 0.07 - j * 0.03) / size.y);
  float m = 1.0 - smoothstep(0.5, 1.0, dot(q, q));
  vec2 q2 = q + vec2(0.25, 0.3);
  float m2 = 1.0 - smoothstep(0.5, 1.0, dot(q2, q2));
  return vec2(m, max(m - m2, 0.0));
}
// Several walkers: one more layer per step of strength above 'from', each straying a little further from the middle –
// overlapping until they merge into a lane
vec2 kTrails(vec2 w, vec2 d, float st, float from, float stepW, vec2 size, float spread) {
  vec2 acc = vec2(0.0);
  for (int l = 0; l < 5; l++) {
    float on = clamp((st - from - float(l) * stepW) / 0.05, 0.0, 1.0);
    if (on <= 0.0) break;
    acc = max(acc, kTrail(w, d, float(l), size, spread * (0.4 + 0.3 * float(l))) * on);
  }
  return acc;
}
vec3 kPerturb(vec3 surf_pos, vec3 surf_norm, vec2 dHdxy, float faceDirection) {
  vec3 vSigmaX = normalize(dFdx(surf_pos.xyz));
  vec3 vSigmaY = normalize(dFdy(surf_pos.xyz));
  vec3 vN = surf_norm;
  vec3 R1 = cross(vSigmaY, vN);
  vec3 R2 = cross(vN, vSigmaX);
  float fDet = dot(vSigmaX, R1) * faceDirection;
  vec3 vGrad = sign(fDet) * (dHdxy.x * R1 + dHdxy.y * R2);
  return normalize(abs(fDet) * surf_norm - vGrad);
}`)
        .replace('#include <map_fragment>', `
vec2 uv = vWPos.xz * uRep;
// Three scales of the same noise: landscape (~80 tiles), patches (~16), edges (~5). Everything below shares these lookups.
vec4 macro = kMacro0(tMacro, vWPos.xz), kN1 = kMacro1(tMacro, vWPos.xz), kN2 = kMacro2(tMacro, vWPos.xz);
float m = macro.g;
float kSteep = 1.0 - normalize(vWNrm).y;
float kWinter = step(0.5, uSnow);
#if ${lite}
// second lookup, turned and coarser, only as light and shade: hides the repetition of the single tile
vec3 cGrass = texture2D(tGrass, uv).rgb * (0.55 + 1.7 * texture2D(tGrass, mat2(0.8, -0.6, 0.6, 0.8) * uv * 0.37).g);
#else
vec3 cGrass = kSample(tGrass, uv, m);
#endif
// Painted meadow in two large tones with straw-coloured dabs (meadow.js, shared with the tufts of grass)
float kSun;
vec3 kTone = kGrassTone(macro, kN1, kN2, kSun);
#if !${lite}
// flowers of the painted meadow only in drifts, and small enough not to outgrow the figures
vec3 cMeadow = texture2D(tMeadow, uv * 1.7 + 0.5).rgb;
cMeadow = kMeadowColour(cMeadow, kTone);
#endif
// less speckle and a touch less green than the picture file: soft strokes instead of noise
cGrass = mix(vec3(0.138, 0.3, 0.045), cGrass, 0.72);
// (tone, floor of the woods, winter: meadow.js, the same lines for the blades of grass)
float kWood = kWoodOf(vSplatB.z, kN2);
// Below the lawn around the camera: in the shade of the blades, without strokes larger than they are
float kUnder = 0.0, kClose = 0.0;
vec4 kLawn = vec4(0.0, 0.4, 0.5, 0.0);
#if ${lite}
kLawn.g = clamp((0.6 - vTall.a) * 1.5 + 0.4 + (kN2.g - 0.5) * 0.8, 0.0, 1.0); // from the corners of the mesh (Sward.zonesToMesh)
#else
if (uZones > 0.5 && kWinter < 0.5) kLawn = kLawnAt(tLawn, vWPos.xz, uMapSize);
if (uLawn > 0.0 && kWinter < 0.5) {
  float far = distance(cameraPosition, vWPos) / uLawn;
  if (far < 1.0) kUnder = (1.0 - kCalmAt(far)) * smoothstep(0.3, 0.7, kLawn.r) * (1.0 - 0.45 * kWood);
  kClose = kUnder * (1.0 - smoothstep(0.14, 0.34, far));
}
#endif
cGrass = kGrassColour(mix(cGrass, vec3(${GRASS_PICTURE.join(', ')}), kUnder * 0.3), kTone, kWood, kWinter) * (1.0 - 0.32 * kUnder);
if (uZones > 0.5 && kWinter < 0.5) {
  cGrass = kZoneColour(cGrass, kLawn);
#if ${lite}
  if (vTall.r + vTall.g + vTall.b > 0.04) cGrass = kBloomColour(cGrass, vTall.rgb, vWPos.xz, distance(cameraPosition, vWPos), kN2.g, 1.0);
#else
  if (kLawn.a > 0.0) {
    float eye = distance(cameraPosition, vWPos);
    cGrass = kBloomColour(cGrass, texture2D(tBloom, vWPos.xz / uMapSize).rgb, vWPos.xz, eye, kN2.g, smoothstep(9.0, 17.0, eye));
  }
#endif
}
#if ${lite}
vec3 cMeadow = cGrass * vec3(1.12, 1.06, 0.9);
#else
// real flowers stand in islands (Renderer.buildScatter): the painted ones stay a hint and make way close by
if (kWinter < 0.5) cMeadow = mix(cMeadow, cGrass * vec3(1.12, 1.06, 0.95), max(0.55, kClose * 0.9));
#endif
vec3 cDirt = kSample(tDirt, uv, m) * vec3(1.05, 1.13, 1.24);
// sand and rock (below) are only looked up where there are some, see there
vec3 cSand = vec3(0.0);
if (vSplatA.z > 0.001) cSand = kSample(tSand, uv * 0.8, m);
#if ${lite}
// soft blue hollows instead of one flat white
vec3 cSnow = mix(vec3(0.76, 0.84, 0.95), vec3(0.96, 0.97, 0.99), smoothstep(0.3, 0.58, kN2.g * 0.5 + kN1.b * 0.5));
#else
vec3 cSnow = texture2D(tSnow, uv * 0.7).rgb;
#endif
cSnow *= mix(vec3(0.94, 0.965, 1.0), vec3(1.02, 1.0, 0.985), kSun);
// Rock (cliff.js) only where there is some: meadows save its pictures. On the border of the branch its weight is 0, so a
// wrong mip level there is never seen (textureGrad would be exact, but is slow on weak devices)
KRock kRock = kNoRock();
if (vSplatA.w > 0.001) kRock = kRockAt(tRock, tMacro, vWPos, normalize(vWNrm), uRockRep, vSplatB.w, kWinter, kN1, kN2);
vec3 cRock = kRock.c;
// Weights: grass is the rest. The weights are only known at the mesh points: noise breaks their straight edges.
float wMeadow = vSplatA.x * smoothstep(0.42, 0.66, kN1.b), wDirt = vSplatA.y, wSand = vSplatA.z, wRock = vSplatA.w;
float kEdge = kEdgeOf(kN2);
wDirt = kDirtOf(wDirt, kEdge);
if (wRock > 0.001) wRock = kRockShare(kRock, wRock, kEdge, kSteep, kN1, kN2);
// Bare spots in the woods
wDirt = max(wDirt, kWood * smoothstep(0.5, 0.75, kN2.r) * 0.6);
// Winter: snow on flat ground, rock on steep slopes and cliffs stays visible, paths shimmer through
float flatness = 1.0 - smoothstep(0.18, 0.42, 1.0 - normalize(vWNrm).y);
// bare rock keeps snow on its gentle parts; here and there dead grass looks out
float kThin = smoothstep(0.66, 0.84, kN2.g * 0.6 + kN1.r * 0.4) * 0.32;
float wSnow = max(vSplatB.x, uSnow * flatness * (1.0 - wRock * mix(0.3, 0.6, smoothstep(0.06, 0.2, kSteep))) * (1.0 - kThin) * smoothstep(0.0, 0.1, vWPos.y - uWaterY));
if (vSplatB.w != 0.0) wSnow = kRockSnow(kRock, max(vSplatB.x, kWinter), kSteep, kN2);
// grass and sand hold snow on steeper ground than bare stone: no green banks in winter
wSnow = max(wSnow, uSnow * (1.0 - smoothstep(0.25, 0.6, wRock)) * (1.0 - smoothstep(0.42, 0.62, kSteep)) * (1.0 - kThin) * smoothstep(0.0, 0.1, vWPos.y - uWaterY));
// Tracks (stages: ground.js TRACK_SHADE 16/96/176/255 → 0.06/0.38/0.69/1). Organic, never tile-shaped (the simulation
// stays per tile): the smoothed channel B is looked up bicubically (round bends, diagonals as diagonals), shifted by
// low-frequency world-space noise (the path meanders by up to half a tile); finer noise frays the edges, a slow one
// lets the width and wear vary along the path, now and then a trodden spot beside it.
vec2 kIn2 = step(vec2(0.0), vWPos.xz) * step(vWPos.xz, uMapSize);
vec2 kWarp = kWarpOf(kN1);
#if ${lite}
vec4 kTs = texture2D(tTrack, (vWPos.xz + kWarp) / uMapSize);
#else
vec4 kTs = kBicubic(tTrack, vWPos.xz + kWarp, uMapSize);
#endif
float kOn = kIn2.x * kIn2.y * uTrackOn;
float kTr = kTs.b * kOn;
float kN = kN2.b - 0.5;
float kWide = kN1.r - 0.5;
// Beach: frayed towards the grass instead of straight from mesh point to mesh point
wSand *= smoothstep(0.28, 0.62, wSand + (kN * 0.9 + kWide * 0.5) * (1.0 - wSand));
float kTrE = kTr + (kN * 0.22 + kWide * 0.18) * smoothstep(0.0, 0.15, kTr);
float kSide = smoothstep(0.72, 0.86, kN2.g) * smoothstep(0.05, 0.25, kTr) * (1.0 - smoothstep(0.4, 0.6, kTr));
kTrE = max(kTrE, kSide * 0.45);
// Marks (footprints, blades, worn spots): per tile direction, coordinates relative to the tile centre
// (in the same shifted coordinates as the path, so the prints follow its meander)
vec2 kPw = vWPos.xz + kWarp;
vec2 kCell = floor(kPw) + 0.5;
vec2 kRel = kPw - kCell;
vec2 kDir = vec2(1.0, 0.0);
if (kTr > 0.001) kDir = kDirOf(texture2D(tTrack, kCell / uMapSize));
float kSt = kTrE;
// Summer and rain: the same path geometry as the snow lane (one smooth field, the same meander and edges) – only the
// material differs: light = flattened, lighter grass; medium = earth showing through in patches; full = a narrow earth
// core with a soft grass edge, about as wide as the trodden snow lane.
// The summer field is calmer than kTrE (less noise on the strength), so the width stays even along the path.
#if ${lite}
float kNh = kN2.g - 0.5;
#else
float kNh = texture2D(tMacro, vWPos.xz * 0.53 + 0.21).g - 0.5;
#endif
float kTrS = kTr + kN * 0.07 + kWide * 0.05;
float kFlat = 0.0, kSoil = 0.0, kPath = 0.0;
if (uSnow < 0.5 && kTr > 0.05) {
  // light: flattened, lighter grass – a soft band plus blades laid down along the middle (the snow prints' geometry)
  float kBl = kTrails(kRel, kDir, kSt, 0.2, 0.1, vec2(0.16, 0.05), 0.35).x;
  kFlat = max(smoothstep(0.28, 0.44, kTrS) * 0.45, kBl * smoothstep(0.18, 0.32, kTrS));
  // medium: earth showing through as worn spots along the middle, then in patches
  float kW = kTrails(kRel, kDir, kSt, 0.5, 0.06, vec2(0.12, 0.08), 0.3).x;
  kSoil = max(kW * smoothstep(0.44, 0.56, kTrS), smoothstep(0.6, 0.7, kTrS + kNh * 0.3) * smoothstep(0.52, 0.62, kTrS));
  // full: a narrow earth core with a soft grass edge
  kPath = smoothstep(0.76, 0.88, kTrS);
}
// On rock the earth colour fades out with the rock weight of the ground: a track only scuffs and darkens the stone
float kRockK = smoothstep(0.05, 0.4, wRock);
wDirt = max(wDirt, max(kPath * 0.95, kSoil * 0.75) * (1.0 - kRockK));
wMeadow *= 1.0 - max(kPath, kFlat * 0.8);
float wGrass = max(0.0, 1.0 - wMeadow - wDirt - wSand - wRock);
wMeadow *= (1.0 - wDirt) * (1.0 - wSand) * (1.0 - wRock);
// Height-based blending: bright texture spots win first (sharp, natural transitions)
vec4 hA = vec4(kLum(cMeadow), kLum(cDirt), kLum(cSand), kLum(cRock));
float hG = kLum(cGrass);
vec4 aA = vec4(wMeadow, wDirt, wSand, wRock) * 1.6 + hA * 0.5 * step(0.001, vec4(wMeadow, wDirt, wSand, wRock));
float aG = wGrass * 1.6 + hG * 0.5 * step(0.001, wGrass);
float aMax = max(max(max(aA.x, aA.y), max(aA.z, aA.w)), aG) - 0.38;
vec4 bA = max(aA - aMax, 0.0);
float bG = max(aG - aMax, 0.0);
float bSum = bA.x + bA.y + bA.z + bA.w + bG + 1e-4;
vec3 albedo = (cGrass * bG + cMeadow * bA.x + cDirt * bA.y + cSand * bA.z + cRock * bA.w) / bSum;
kH = (hG * bG + dot(hA, bA)) / bSum;
// Grass next to bare earth is short and dry: the edge of a path or yard fades instead of being cut out
float kDry = smoothstep(0.05, 0.45, wDirt) * (bG + bA.x) / bSum * (1.0 - kWinter);
albedo = kDryColour(albedo, kDry);
if (kWinter < 0.5 && kTr > 0.01 && kTr < 0.55) albedo = mix(albedo, kHemColour(albedo, kTr), (bG + bA.x) / bSum * (1.0 - smoothstep(0.1, 0.5, wDirt)));
// Flattened grass: stalks lie down along the path – lighter, straw-coloured streaks, smoother (only on grass/meadow)
float kGr = kFlat * (1.0 - kPath) * (bG + bA.x) / bSum;
albedo = mix(albedo, albedo * vec3(1.25, 1.17, 0.68) + vec3(0.06, 0.05, 0.0), kGr * 0.8);
kH = mix(kH, 0.35 + kH * 0.3, kGr * 0.6);
// Scuffed stone: where the ground is rock, a track makes it darker and dirtier (grey-brown), never earth-brown
float kScuff = max(max(kPath, kSoil), kFlat * 0.35) * (bA.w / bSum);
albedo = mix(albedo, albedo * vec3(0.66, 0.62, 0.58), kScuff * 0.9);
kH = mix(kH, kH * 0.7, kScuff);
// Snow lies on top
float sMask = smoothstep(0.3, 0.6, wSnow + (kLum(cSnow) - 0.8) * 0.6 + (1.0 - kH) * 0.25 * wSnow);
albedo = mix(albedo, cSnow, sMask);
kH = mix(kH, kLum(cSnow) * 0.3, sMask);
// Winter: one walker's footprints from the first step; with more strength more walkers, each a layer of prints
// turned and shifted a little, until they overlap into a trodden lane (packed snow between them, greyer, flat)
if (uSnow > 0.5 && kTr > 0.001) {
  float kLane = smoothstep(0.5, 0.92, kTrE) * (0.8 + kN * 0.5);
  vec2 kPr = kSt > 0.3 ? kTrails(kRel, kDir, kSt, 0.34, 0.12, vec2(0.1, 0.05), 0.35) : vec2(0.0);
  // fainter towards the edge of the path, swallowed by the lane where many layers overlap
  float kPm = smoothstep(0.3, 0.62, kTrE) * sMask * (1.0 - 0.6 * smoothstep(0.3, 0.9, kLane));
  float kSn = sMask * clamp(max(kLane, smoothstep(0.35, 0.65, kTrE) * 0.12), 0.0, 1.0);
  albedo = mix(albedo, mix(cSnow * vec3(0.5, 0.54, 0.62), cDirt, 0.2 * kLane), kSn * 0.8);
  kH = mix(kH, kH * 0.4, kSn);
  albedo = mix(albedo, cSnow * vec3(0.5, 0.56, 0.7), kPr.x * kPm * 0.85);
  albedo = mix(albedo, cSnow * vec3(0.3, 0.35, 0.47), kPr.y * kPm * 0.85);
  kH -= kPr.x * kPm * 0.25;
  // On bare rock (steep ground, no snow cover): packed snow shows up exactly where everyone walks – a light, slightly
  // bluish lane with a ragged edge, footprints in it; the stronger the track, the clearer and wider the lane
  float kRk = (bA.w / bSum) * (1.0 - sMask);
  if (kRk > 0.01) {
    float kRn = (texture2D(tMacro, vWPos.xz * 0.37 + 0.2).g - 0.5) * 0.2 + (texture2D(tMacro, vWPos.xz * 1.1 + 0.6).b - 0.5) * 0.14;
    // dusting along the prints from the first steps, a lane only from medium strength (relative to the ridge of the
    // field, so it stays narrow); the frayed edge comes from the noise
    float kRl = smoothstep(0.4, 0.52, kTrE + kRn) * (0.35 + 0.65 * smoothstep(0.45, 0.85, kTrE));
    float kRd = smoothstep(0.17, 0.3, kTrE + kRn) * 0.16;
    vec2 kRp = kSt > 0.2 ? kTrails(kRel, kDir, kSt, 0.2, 0.14, vec2(0.1, 0.05), 0.3) : vec2(0.0);
    vec3 kPack = cSnow * vec3(0.9, 0.94, 1.0);
    albedo = mix(albedo, kPack, max(kRl, kRd) * kRk * 0.9);
    albedo = mix(albedo, kPack * vec3(0.82, 0.88, 0.98), kRp.x * kRk * smoothstep(0.16, 0.4, kTrE) * (1.0 - 0.7 * kRl));
    albedo = mix(albedo, cSnow * vec3(0.5, 0.56, 0.7), kRp.y * kRk * smoothstep(0.16, 0.4, kTrE) * 0.6);
    kH = mix(kH, kLum(cSnow) * 0.3, kRl * kRk * 0.7);
  }
}
// Summer paths: a little darker where they are well trodden
albedo *= 1.0 - kPath * smoothstep(0.7, 1.0, kTrE) * 0.12;
// Large-scale variation, wet shore, rain, beyond the edge of the map: meadow.js, the same for the blades of grass
float wet = vSplatB.y;
albedo = kGroundShade(albedo, vWPos.xz, macro, wet, uWet * (1.0 - sMask), uMapSize);
${GROUND_WATER}diffuseColor.rgb *= albedo;
`)
        .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
roughnessFactor = mix(0.95, 0.55, wet * 0.8 + uWet * 0.35);${GROUND_WATER_ROUGH}
roughnessFactor = mix(roughnessFactor, 0.6, sMask * 0.5);`)
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
normal = kRockNormal(normal, kRock, bA.w / bSum * (1.0 - sMask), dFdx(vViewPosition), dFdy(vViewPosition));
#if ${bump}
normal = kPerturb(-vViewPosition, normal, vec2(dFdx(kH), dFdy(kH)) * 1.4, faceDirection);
#endif`)
        .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>${GROUND_WATER_SKY}`);
    };
    mat.customProgramCacheKey = () => `kronland-terrain-${bump}-${lite}-${beach ? 1 : 0}`;
    return mat;
  }

  dispose() {
    this.ground?.tGround.dispose(); this.ground?.tSplat.dispose();
    this.geometry.dispose();
    this.mesh.material.dispose();
  }
}
