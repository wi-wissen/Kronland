// Broken rock on the blocked cliff tiles (rendering only). The simulation knows one height per tile, which alone would look
// like dough. Here the cells of the terrain mesh on cliff tiles are divided more finely and their points are moved: ribs and
// gullies running down the slope, benches along tilted beds, saddles between the peaks.
//
// - Walls are cut back sideways, into the mountain: the points stay evenly spread over the wall (moved up and down they would
//   be stretched into folds), and the rock hardly rises above the ground of the simulation (at most CREST), so that it hides
//   nothing that was visible before.
// - The displacement is exactly 0 on every edge towards a tile that is not a cliff and never leaves the cliff tiles. Figures,
//   buildings and trees therefore always stand on the unchanged ground.
// - The new points are appended to the vertices of the terrain mesh: same material, no further draw calls.
// - The shader finds the same beds again (rockGlsl) and gets the bend of the surface per point (splatB.w: > 0 edge, < 0
//   gully, 0 only outside the rock).

import { CLIFF } from '../sim/map.js';
import { facetNoise, smooth, vnoise } from './noise.js';

/** Height of one bed of rock in tiles. */
export const BED = 1.9;
/** Share of the height of a bed that is ledge, and how much of its width the ledge takes: the rest is a steep wall. */
const TREAD = 0.14, TREAD_WIDE = 0.68;
/** Distance to walkable ground (tiles) from which the rock is fully broken. */
const FULL = 0.85;
/** How far a point may move sideways, as a share of its distance to walkable ground, and in tiles. */
const SIDE = 0.6, SIDE_MAX = 1.1;
/** How far the peaks may rise above the ground of the simulation (tiles). */
export const CREST = 0.3;
/** Cliff tiles that differ less than this from the undivided mesh (tiles) are not divided. */
const EVEN = 0.16;
/** Farthest distance to walkable ground that is looked at (tiles). */
const REACH = 3;
/** Points per tile and side in the table of drawn heights. */
const TABLE = 6;

/** Number of the bed (whole part) and place in it: tilted and wavy, so that beds are no contour lines. Same formula as BED_GLSL. */
export function bedOf(x, y, z) {
  const b = (y + x * 0.23 - z * 0.16 + 0.55 * Math.sin(x * 0.47 + z * 0.29) + 0.3 * Math.sin(z * 1.13 - x * 0.71 + 1.3)) / BED;
  return b + 0.3 * Math.sin(b * 2.3); // thick and thin beds, still rising everywhere
}
export const BED_GLSL = /* glsl */`
float kBedOf(vec3 p) { float b = (p.y + p.x * 0.23 - p.z * 0.16 + 0.55 * sin(p.x * 0.47 + p.z * 0.29) + 0.3 * sin(p.z * 1.13 - p.x * 0.71 + 1.3)) * ${(1 / BED).toFixed(5)}; return b + 0.3 * sin(b * 2.3); }`;

/**
 * GLSL functions of the rock for the terrain shader, which only calls them. Large shapes come from the mesh (bend: light
 * edges, dark gullies), the beds carry on in the colour. n1, n2: noise of the meadow (kMacro1, kMacro2). Needs kLum.
 * @param {boolean} lite one lookup instead of three (low level)
 */
export const rockGlsl = (lite) => /* glsl */`${BED_GLSL}
struct KRock { vec3 c; float face, bend, bed; }; // colour, how steep (0…1), bend of the surface, place in the bed (0…1)
KRock kNoRock() { return KRock(vec3(0.0), 0.0, 0.0, 0.5); }
KRock kRockAt(sampler2D t, sampler2D noise, vec3 p, vec3 n, float rep, float bend, float winter, vec4 n1, vec4 n2) {
  KRock r = kNoRock();
  vec3 q = p * rep, a = abs(n);
${lite ? `  // one sample along the dominant axis
  vec3 c = texture2D(t, a.y > max(a.x, a.z) ? q.xz : (a.x > a.z ? q.zy : q.xy)).rgb;` : `  // triplanar so that cliffs are not distorted; sides that hardly count are left out
  vec3 c = vec3(0.0), w = max(pow(a, vec3(4.0)) - 0.02, 0.0);
  w /= w.x + w.y + w.z;
  if (w.x > 0.0) c += texture2D(t, q.zy).rgb * w.x;
  if (w.y > 0.0) c += texture2D(t, q.xz).rgb * w.y;
  if (w.z > 0.0) c += texture2D(t, q.xy).rgb * w.z;`}
  r.face = smoothstep(0.16, 0.42, 1.0 - n.y);
  r.bend = bend;
  float bed = kBedOf(p) + (n2.b - 0.5) * 0.22;
  r.bed = fract(bed);
  // every bed has a tone of its own, warm and cool in turn
  float hue = fract(floor(bed) * 0.618 + 0.2) - 0.5;
  c = mix(c, vec3(kLum(c)), 0.25) * mix(vec3(1.02, 1.0, 0.97), vec3(1.24, 1.08, 0.9), hue + 0.5) * (1.0 + hue * 0.42 * r.face);
${lite ? `  // clear painted beds: the mesh is too coarse here to show them
  c *= 1.0 - r.face * 0.44 * smoothstep(0.32, 0.5, abs(fract(bed * 2.9 + n1.g * 1.6) - 0.5));` : `  // joints: a broad one at the foot of each wall, two thin ones in it; the noise tears them open
  float torn = smoothstep(0.36, 0.6, n1.b * 0.55 + n2.r * 0.45);
  float foot = smoothstep(0.02, 0.09, r.bed) * (1.0 - smoothstep(0.1, 0.24, r.bed));
  float thin = smoothstep(0.43, 0.5, abs(fract(bed * 3.0 + n1.g * 0.8) - 0.5)) * (1.0 - smoothstep(0.06, 0.2, fwidth(bed)));
  c *= 1.0 - r.face * (foot * 0.42 * (0.4 + 0.6 * torn) + thin * 0.24 * torn);
  // a few clear cracks from above to below, painted: a dark line with a light edge, bent and broken off here and there
  float along = (a.x > a.z ? p.z : p.x) * 0.42 + p.y * 0.05 + (n2.g - 0.5) * 0.9 + (n1.r - 0.5) * 1.2, line = floor(along), v = along - line - 0.5;
  float thick = max(0.022 * (0.5 + fract(line * 0.37)), fwidth(along)), there = r.face * smoothstep(0.46, 0.56, texture2D(noise, vec2(line * 0.31, p.y * 0.055)).b) * (1.0 - smoothstep(0.012, 0.03, fwidth(along)));
  float crack = (1.0 - smoothstep(0.4, 1.0, abs(v) / thick)) * there, lit = smoothstep(0.8, 1.3, v / thick) * (1.0 - smoothstep(1.6, 2.6, v / thick)) * there;
  c *= 1.0 - 0.55 * crack;
  c += c * 0.28 * lit;`}
  // gullies dark and a little cooler, edges and ribs light as if worn by the weather
  c *= mix(vec3(1.0), vec3(0.46, 0.45, 0.48), smoothstep(0.08, 0.7, -bend));
  c = mix(c, c * 1.38 + vec3(0.07, 0.063, 0.05), smoothstep(0.06, 0.5, bend));
  // Winter: the walls stand out dark against the snow
  r.c = c * mix(vec3(1.0), vec3(0.66, 0.67, 0.72), winter);
  return r;
}
// 1 on the ledge of a bed and on its upper edge
float kLedgeOf(float bed, float wide) { return max(1.0 - smoothstep(0.08, wide, bed), smoothstep(0.92, 1.0, bed)); }
// Share of rock at a place from the weight of the mesh points (w): grass in patches on gentle rock and on the ledges, a narrow
// edge torn by the grain of the stone, in tongues gravel of the same stone in the grass
float kRockShare(KRock r, float w, float edge, float steep, vec4 n1, vec4 n2) {
  w = clamp(w + edge * 3.2 * w * (1.0 - w), 0.0, 1.0);
  w *= 1.0 - (1.0 - smoothstep(0.1, 0.24, steep)) * smoothstep(0.5, 0.66, n2.g * 0.6 + n1.b * 0.4) * 0.9;
  float grain = kLum(r.c) * 1.6 - 0.45;
  float gravel = smoothstep(0.02, 0.2, w) * smoothstep(0.5, 0.66, n1.r * 0.5 + n2.g * 0.5 + grain * 0.12);
  w *= 1.0 - (1.0 - smoothstep(0.2, 0.4, steep + (n2.r - 0.5) * 0.25)) * kLedgeOf(r.bed, 0.2) * 0.95;
  return max(smoothstep(0.34, 0.74, w + grain * 0.25), gravel * 0.5 * smoothstep(0.0, 0.35, grain));
}
// Snow on rock (cover: how much there would be on flat ground): only where it can lie, with a clear edge, never in veils down a wall
float kRockSnow(KRock r, float cover, float steep, vec4 n2) {
  // bands along the ledges, torn off here and there
  steep += (n2.g - 0.5) * 0.16 - 0.2 * kLedgeOf(r.bed, 0.24) * smoothstep(0.4, 0.55, n2.r * 0.6 + n2.b * 0.4) * smoothstep(0.2, 0.3, steep);
  float soft = min(0.08, fwidth(steep) * 0.7); // no hard edge that jumps from pixel to pixel far away
  return cover * (1.0 - smoothstep(0.25 - soft, 0.33 + soft, steep));
}
// Rock is lit by its broken faces, not rounded; fades out before the faces get as small as pixels. dx, dy: slopes of vViewPosition
vec3 kRockNormal(vec3 n, KRock r, float share, vec3 dx, vec3 dy) {
  float k = share * r.face * (1.0 - smoothstep(0.035, 0.08, length(abs(dx) + abs(dy)) * 0.6));
  return k > 0.0 ? normalize(mix(n, normalize(cross(dx, dy)), 0.6 * k)) : n;
}`;

/** Profile of a bed: how far into the slope (0 lower edge … 1 upper edge) at a place f of its height, 0…1. */
export const benchProfile = (f) => (f < TREAD ? (f / TREAD) * TREAD_WIDE : TREAD_WIDE + ((f - TREAD) / (1 - TREAD)) * (1 - TREAD_WIDE));

/** 1 on the sharp crest between two hollows of the noise, 0 in the hollows. */
const crest = (x, z, seed) => 1 - Math.abs(facetNoise(x, z, seed) * 2 - 1);

/**
 * Where a point of the even ground lies on the broken rock.
 * @param {number} x @param {number} y height @param {number} z
 * @param {number} gx slope of the wider surroundings along x @param {number} gz and z @param {number} d distance to walkable ground in tiles
 * @param {number} room how far the point may move into the mountain without crossing the crest
 * @param {ArrayLike<number> & { [i: number]: number }} out receives x, y, z @param {number} o at this place
 */
export function breakPoint(x, y, z, gx, gz, d, room, out, o) {
  out[o] = x; out[o + 1] = y; out[o + 2] = z;
  const mask = smooth(0, FULL, d);
  if (mask === 0) return;
  const slope = Math.hypot(gx, gz), steep = smooth(0.35, 1.3, slope);
  // Peaks and saddles where the rock is wide and high: mostly notches, only the tips a little higher
  const top = smooth(1.2, REACH, d);
  let up = top > 0 ? top * (CREST - (1 - crest(x * 0.27 + 3, z * 0.27, 34)) * 2.7 - (1 - crest(x * 0.62, z * 0.62 + 5, 35)) * 1.5) : 0;
  // Gentle ground is a little uneven, always downwards
  up -= mask * (1 - steep) * facetNoise(x * 0.9, z * 0.9, 37) * 0.35 * smooth(0.1, 0.5, slope);
  y += up;
  if (steep > 0) {
    // Ribs run down the slope: every place looks up the noise where its line of fall comes out at the foot
    const k = (y * 0.3 * steep) / slope, u = x - gx * k, v = z - gz * k;
    const big = crest(u * 0.31, v * 0.31, 31), mid = crest(u * 0.74 + 7, v * 0.74, 32);
    let into = (1 - big) * 0.6 + (1 - mid) * 0.2 + facetNoise(x * 1.7, z * 1.7 + y * 0.6, 33) * 0.1;
    // Benches: in some places clear, in others the wall goes through
    const wide = BED / Math.max(slope, 0.5), clear = smooth(0.3, 0.44, vnoise(x * 0.4, z * 0.4 + y * 0.13, 36)) * Math.min(1, 0.7 / wide);
    if (clear > 0) { const b = bedOf(x, y, z), f = b - Math.floor(b); into += Math.max(0, benchProfile(f) - f) * wide * clear * 1.3; }
    into = Math.min(into, SIDE_MAX, d * SIDE, room) * steep * mask;
    out[o] = x + (gx / slope) * into; out[o + 2] = z + (gz / slope) * into;
  }
  out[o + 1] = y;
}

/** Which way a square is cut into two triangles: along the smaller difference, so that edges run on instead of forming teeth. */
const flipped = (a, b, c, d) => Math.abs(a - d) < Math.abs(b - c);

/** The broken rock of a terrain mesh. Knows the places of the fine points of every cliff tile. */
export class CliffForm {
  /** @param {any} terrain @param {number} split how many parts a cell of the mesh is divided into along each side */
  constructor(terrain, split) {
    this.t = terrain;
    this.split = split;
    /** fine cells per tile */
    this.n = terrain.R * split;
    /** Fine points per cliff tile ((n + 1)² times x, y, z) @type {Map<number, Float32Array>} */
    this.tiles = new Map();
    /** Drawn heights per cliff tile ((TABLE + 1)² values) @type {Map<number, Float32Array>} */
    this.tables = new Map();
    /** Appended points: their places on the even ground; their numbers start after the grid. */
    this.points = [];
    this.pointAt = new Map();
    /** tiles divided in the mesh (fixed when it is built) */
    this.divided = new Set();
    this.near = new Float64Array(15);
  }

  isCliff(tx, tz) {
    const { W, H, map } = this.t;
    return tx >= 0 && tz >= 0 && tx < W && tz < H && (map.flags[tz * W + tx] & CLIFF) !== 0;
  }

  /** Distance to the nearest tile that is not a cliff (up to REACH). */
  inside(x, z) {
    const tx = Math.floor(x), tz = Math.floor(z);
    let best = REACH * REACH;
    for (let j = tz - REACH; j <= tz + REACH; j++) for (let i = tx - REACH; i <= tx + REACH; i++) {
      if (this.isCliff(i, j)) continue;
      const dx = Math.max(i - x, 0, x - i - 1), dz = Math.max(j - z, 0, z - j - 1), q = dx * dx + dz * dz;
      if (q < best) best = q;
    }
    return Math.sqrt(best);
  }

  /** Compute the fine points of the cliff tiles in a rectangle of tiles. */
  shape(x0, z0, x1, z1) {
    const { t, n } = this, { W, H } = t, w = n + 1;
    x0 = Math.max(0, x0); z0 = Math.max(0, z0); x1 = Math.min(W - 1, x1); z1 = Math.min(H - 1, z1);
    for (let tz = z0; tz <= z1; tz++) for (let tx = x0; tx <= x1; tx++) {
      const key = tz * W + tx;
      if (!this.isCliff(tx, tz)) { this.tiles.delete(key); this.tables.delete(key); continue; }
      const a = this.tiles.get(key) ?? new Float32Array(w * w * 3);
      for (let j = 0; j <= n; j++) for (let i = 0; i <= n; i++) this.breakAt(tx + i / n, tz + j / n, a, (j * w + i) * 3);
      this.tiles.set(key, a);
    }
    // points move by less than a tile: the tables of the neighbours change as well
    for (let tz = Math.max(0, z0 - 1); tz <= Math.min(H - 1, z1 + 1); tz++) for (let tx = Math.max(0, x0 - 1); tx <= Math.min(W - 1, x1 + 1); tx++) if (this.tiles.has(tz * W + tx)) this.tabulate(tx, tz);
  }

  breakAt(x, z, out, o) {
    const t = this.t, y = t.heightAt(x, z), d = this.inside(x, z), e = 1.25;
    if (d === 0) { out[o] = x; out[o + 1] = y; out[o + 2] = z; return; }
    const gx = (t.heightAt(x + e, z) - t.heightAt(x - e, z)) / (2 * e), gz = (t.heightAt(x, z + e) - t.heightAt(x, z - e)) / (2 * e), l = Math.hypot(gx, gz) || 1;
    // how much higher the ground is further in tells how far away the crest is
    const room = Math.max(0, ((t.heightAt(x + (gx / l) * 1.2, z + (gz / l) * 1.2) - y) / Math.max(l, 0.5)) * 0.75);
    breakPoint(x, y, z, gx, gz, d, room, out, o);
  }

  /** Table of the drawn heights of a tile: the highest of all triangles above each of its points. */
  tabulate(tx, tz) {
    const { n, t: { W } } = this, w = n + 1, m = TABLE + 1, out = new Float32Array(m * m).fill(-Infinity), eps = 1e-4;
    const tri = (h, a, b, c) => {
      const ax = h[a], az = h[a + 2], bx = h[b], bz = h[b + 2], cx = h[c], cz = h[c + 2], area = (bx - ax) * (cz - az) - (cx - ax) * (bz - az);
      if (Math.abs(area) < 1e-9) return;
      const i0 = Math.max(0, Math.ceil((Math.min(ax, bx, cx) - tx - eps) * TABLE)), i1 = Math.min(TABLE, Math.floor((Math.max(ax, bx, cx) - tx + eps) * TABLE));
      const j0 = Math.max(0, Math.ceil((Math.min(az, bz, cz) - tz - eps) * TABLE)), j1 = Math.min(TABLE, Math.floor((Math.max(az, bz, cz) - tz + eps) * TABLE));
      for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
        const x = tx + i / TABLE, z = tz + j / TABLE, u = ((x - ax) * (cz - az) - (cx - ax) * (z - az)) / area, v = ((bx - ax) * (z - az) - (x - ax) * (bz - az)) / area;
        if (u < -eps || v < -eps || u + v > 1 + eps) continue;
        out[j * m + i] = Math.max(out[j * m + i], h[a + 1] + (h[b + 1] - h[a + 1]) * u + (h[c + 1] - h[a + 1]) * v);
      }
    };
    for (let dz = -1; dz <= 1; dz++) for (let dx = -1; dx <= 1; dx++) {
      const h = this.isCliff(tx + dx, tz + dz) ? this.tiles.get((tz + dz) * W + tx + dx) : undefined;
      if (!h) continue;
      for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
        const a = (j * w + i) * 3, b = a + 3, c = a + w * 3, d = c + 3;
        if (flipped(h[a + 1], h[b + 1], h[c + 1], h[d + 1])) { tri(h, a, c, d); tri(h, a, d, b); } else { tri(h, a, c, b); tri(h, b, c, d); }
      }
    }
    for (let j = 0; j < m; j++) for (let i = 0; i < m; i++) if (out[j * m + i] === -Infinity) out[j * m + i] = this.t.heightAt(tx + i / TABLE, tz + j / TABLE);
    this.tables.set(tz * W + tx, out);
  }

  /** Drawn height at any place; outside the rock the height of the ground. */
  heightAt(x, z) {
    const tx = Math.floor(x), tz = Math.floor(z), a = tx >= 0 && tz >= 0 && tx < this.t.W ? this.tables.get(tz * this.t.W + tx) : undefined;
    if (!a) return this.t.heightAt(x, z);
    const fx = (x - tx) * TABLE, fz = (z - tz) * TABLE, i = Math.min(TABLE - 1, Math.floor(fx)), j = Math.min(TABLE - 1, Math.floor(fz)), u = fx - i, v = fz - j, k = j * (TABLE + 1) + i;
    return (a[k] * (1 - u) + a[k + 1] * u) * (1 - v) + (a[k + TABLE + 1] * (1 - u) + a[k + TABLE + 2] * u) * v;
  }

  /** Drawn place of the fine point that lies at x, z on the even ground (written into out at o). */
  placeOf(x, z, out, o = 0) {
    const n = this.n, fx = Math.round(x * n), fz = Math.round(z * n);
    let tx = Math.floor(fx / n), tz = Math.floor(fz / n), i = fx - tx * n, j = fz - tz * n;
    // a point on an edge belongs to up to four tiles, any cliff among them knows it
    if (!this.isCliff(tx, tz) && i === 0 && this.isCliff(tx - 1, tz)) { tx--; i = n; }
    if (!this.isCliff(tx, tz) && j === 0 && this.isCliff(tx, tz - 1)) { tz--; j = n; }
    const a = this.isCliff(tx, tz) ? this.tiles.get(tz * this.t.W + tx) : undefined;
    if (!a) { out[o] = x; out[o + 1] = this.t.heightAt(x, z); out[o + 2] = z; return; }
    const k = (j * (n + 1) + i) * 3;
    out[o] = a[k]; out[o + 1] = a[k + 1]; out[o + 2] = a[k + 2];
  }

  /** Largest distance between the fine points of a tile and the undivided cells of the mesh. @param {Float32Array} a */
  unevenness(a) {
    const n = this.n, S = this.split, w = n + 1;
    let most = 0;
    for (let j = 0; j <= n; j++) for (let i = 0; i <= n; i++) {
      const ci = Math.min(n - S, i - (i % S)), cj = Math.min(n - S, j - (j % S)), u = (i - ci) / S, v = (j - cj) / S, k = cj * w + ci;
      let far = 0;
      for (let c = 0; c < 3; c++) {
        const p = a[k * 3 + c], q = a[(k + S) * 3 + c], r = a[(k + S * w) * 3 + c], s = a[(k + S * w + S) * 3 + c];
        far += (a[(j * w + i) * 3 + c] - (u + v <= 1 ? p + (q - p) * u + (r - p) * v : s + (r - s) * (1 - u) + (q - s) * (1 - v))) ** 2;
      }
      most = Math.max(most, Math.sqrt(far));
    }
    return most;
  }

  /**
   * Index of the whole mesh: coarse cells as they are, cells on cliff tiles divided. Fine points on an edge towards a coarse
   * cell are merged into its ends, so that no gap can open there.
   * @returns {Uint32Array}
   */
  index() {
    const { t, split: S, n } = this, { GW, GH, R, M, W, H } = t, base = GW * GH, out = [];
    if (S > 1) for (const [key, a] of this.tiles) if (this.unevenness(a) > EVEN) this.divided.add(key);
    const fineCell = (gx, gy) => { const tx = Math.floor(gx / R) - M, tz = Math.floor(gy / R) - M; return tx >= 0 && tz >= 0 && tx < W && tz < H && this.divided.has(tz * W + tx); };
    const FW = (GW - 1) * S + 1;
    const vertex = (fx, fy) => {
      const rx = fx % S, ry = fy % S;
      if (rx === 0 && ry === 0) return (fy / S) * GW + fx / S;
      const gx = (fx - rx) / S, gy = (fy - ry) / S;
      // on an edge of the coarse grid with a coarse cell on one side: take the nearer end
      if (ry === 0 && !(fineCell(gx, gy - 1) && fineCell(gx, gy))) return gy * GW + gx + (rx * 2 >= S ? 1 : 0);
      if (rx === 0 && !(fineCell(gx - 1, gy) && fineCell(gx, gy))) return (gy + (ry * 2 >= S ? 1 : 0)) * GW + gx;
      const k = fy * FW + fx;
      let v = this.pointAt.get(k);
      if (v === undefined) { v = base + this.points.length; this.pointAt.set(k, v); this.points.push([fx / n - M, fy / n - M]); }
      return v;
    };
    const tri = (a, b, c) => { if (a !== b && b !== c && a !== c) out.push(a, b, c); };
    for (let gy = 0; gy < GH - 1; gy++) for (let gx = 0; gx < GW - 1; gx++) {
      if (!fineCell(gx, gy)) { const a = gy * GW + gx, c = a + GW; out.push(a, c, a + 1, a + 1, c, c + 1); continue; }
      for (let j = 0; j < S; j++) for (let i = 0; i < S; i++) {
        const fx = gx * S + i, fy = gy * S + j, a = vertex(fx, fy), b = vertex(fx + 1, fy), c = vertex(fx, fy + 1), d = vertex(fx + 1, fy + 1);
        const x = fx / n - M, z = fy / n - M, h = this.tiles.get(Math.floor(z + 1e-6) * W + Math.floor(x + 1e-6)), q = Math.round((z - Math.floor(z + 1e-6)) * n) * (n + 1) + Math.round((x - Math.floor(x + 1e-6)) * n);
        if (h && flipped(h[q * 3 + 1], h[q * 3 + 4], h[(q + n + 1) * 3 + 1], h[(q + n + 2) * 3 + 1])) { tri(a, c, d); tri(a, d, b); } else { tri(a, c, b); tri(b, c, d); }
      }
    }
    return Uint32Array.from(out);
  }

  /**
   * Normal of the drawn rock at a fine point, and how it bends there: > 0 on edges and ribs, < 0 in gullies and at the foot of
   * a wall (about −1 … 1, never 0). @returns {number} bend; the normal is written into out at o
   */
  normalAt(x, z, out, o) {
    const P = this.near, far = Math.max(1, Math.round(this.n * 0.25)) / this.n;
    this.placeOf(x, z, P, 0);
    let nx = 0, ny = 1, nz = 0;
    // twice: the direct neighbours give the normal, those a quarter of a tile away the bend
    for (const e of [1 / this.n, far]) {
      this.placeOf(x - e, z, P, 3); this.placeOf(x + e, z, P, 6); this.placeOf(x, z - e, P, 9); this.placeOf(x, z + e, P, 12);
      if (ny === 1) {
        const ax = P[6] - P[3], ay = P[7] - P[4], az = P[8] - P[5], bx = P[12] - P[9], by = P[13] - P[10], bz = P[14] - P[11];
        nx = by * az - bz * ay; ny = bz * ax - bx * az; nz = bx * ay - by * ax;
        const l = Math.hypot(nx, ny, nz) || 1;
        nx /= l; ny /= l; nz /= l;
      }
    }
    out[o] = nx; out[o + 1] = ny; out[o + 2] = nz;
    let sum = 0, len = 0;
    for (let k = 3; k < 15; k += 3) { const dx = P[0] - P[k], dy = P[1] - P[k + 1], dz = P[2] - P[k + 2]; sum += dx * nx + dy * ny + dz * nz; len += Math.hypot(dx, dy, dz); }
    const bend = Math.max(-1, Math.min(1, (sum / (len || 1)) * 2.4 * smooth(0, 0.4, this.inside(x, z))));
    return Math.abs(bend) < 0.004 ? 0.004 : bend;
  }
}

/**
 * Loose stones and tufts on one cliff tile: blocks at the foot of the walls, small ones and grass on the ledges.
 * Everything stays on the blocked tile. pick: 0…1, choice among the models of blocks.
 * @param {CliffForm} form @param {number} tx @param {number} tz @param {number} density 0…1 @param {() => number} rnd
 * @returns {{ kind: 'block'|'rock'|'rockB'|'grass'|'grassDry', x: number, z: number, s: number, rot: number, pick: number }[]}
 */
export function rubble(form, tx, tz, density, rnd) {
  /** @type {ReturnType<typeof rubble>} */
  const out = [];
  const tries = Math.round(6 * density * density), snow = form.t.waterLevelY + 7;
  for (let i = 0; i < tries; i++) {
    const x = tx + rnd(), z = tz + rnd(), size = rnd(), rot = rnd() * 6.283, pick = rnd(), roll = rnd(), d = form.inside(x, z), y = form.heightAt(x, z);
    if (y > snow) continue;
    const e = 0.22, gx = (form.heightAt(x + e, z) - form.heightAt(x - e, z)) / (2 * e), gz = (form.heightAt(x, z + e) - form.heightAt(x, z - e)) / (2 * e), slope = Math.hypot(gx, gz);
    // height of the wall right above: that is where stones come from
    const far = 1.1, over = slope > 0.05 ? form.heightAt(x + (gx / slope) * far, z + (gz / slope) * far) - y - slope * 0.3 : 0;
    if (slope < 1.5 && over > 0.7 && roll < 0.3) {
      const s = 0.35 + size * size * 0.75;
      if (s * 0.5 < d + 0.12) out.push({ kind: s > 0.5 ? 'block' : size > 0.3 ? 'rock' : 'rockB', x, z, s: s > 0.5 ? s : s * 1.3, rot, pick });
    } else if (slope < 0.7 && roll > 0.35) out.push({ kind: roll > 0.8 ? 'grassDry' : 'grass', x, z, s: 0.6 + size * 0.45, rot, pick });
  }
  return out;
}
