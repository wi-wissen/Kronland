// Broken rock on the blocked cliff tiles (rendering only). The simulation knows one height per tile, which alone would look
// like dough. Here the cells of the terrain mesh on cliff tiles are divided more finely, and their points are moved up and
// down: ribs and gullies running down the slope, benches along tilted beds, peaks and saddles on the crests.
//
// - Only the drawn height changes, x and z stay: the rock remains a height field (`CliffForm.heightAt`, also for picking).
// - The displacement is exactly 0 on every edge towards a tile that is not a cliff. Figures, buildings and trees therefore
//   always stand on the unchanged ground.
// - The new points are appended to the vertices of the terrain mesh: same material, no further draw calls.
// - The shader finds the same beds again (rockGlsl) and gets the bend of the surface per point (splatB.w: > 0 edge, < 0 gully).

import { CLIFF } from '../sim/map.js';
import { facetNoise, smooth, vnoise } from './noise.js';

/** Height of one bed of rock in tiles. */
export const BED = 1.9;
/** Share of a bed that is ledge (measured on the even slope), and how much of the height of the bed it takes. */
const TREAD = 0.5, TREAD_RISE = 0.06;
/** Distance to walkable ground (tiles) from which the rock is fully broken. */
const FULL = 0.85;
/** Cliff tiles that differ less than this from the undivided mesh (tiles) are not divided. */
const EVEN = 0.1;
/** Farthest distance to walkable ground that is looked at (tiles). */
const REACH = 3;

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
KRock kRockAt(sampler2D t, vec3 p, vec3 n, float rep, float bend, float winter, vec4 n1, vec4 n2) {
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
  // joints: a broad one at the foot of each wall, two thin ones in it; the noise tears them open
  float torn = smoothstep(0.36, 0.6, n1.b * 0.55 + n2.r * 0.45);
  float foot = smoothstep(0.02, 0.09, r.bed) * (1.0 - smoothstep(0.1, 0.24, r.bed));
  float thin = smoothstep(0.43, 0.5, abs(fract(bed * 3.0 + n1.g * 0.8) - 0.5));
  c *= 1.0 - r.face * (foot * 0.42 * (0.4 + 0.6 * torn) + thin * 0.24 * torn);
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
// Winter: snow lies on the ledges of steep rock too
float kRockSnow(KRock r, float steep, vec4 n2) {
  return r.bend == 0.0 ? 0.0 : (1.0 - smoothstep(0.3, 0.52, steep + (n2.g - 0.5) * 0.2)) * kLedgeOf(r.bed, 0.26) * 0.9;
}
// Rock is lit by its broken faces, not rounded; fades out before the faces get as small as pixels. dx, dy: slopes of vViewPosition
vec3 kRockNormal(vec3 n, KRock r, float share, vec3 dx, vec3 dy) {
  float k = share * r.face * (1.0 - smoothstep(0.035, 0.08, length(abs(dx) + abs(dy)) * 0.6));
  return k > 0.0 ? normalize(mix(n, normalize(cross(dx, dy)), 0.6 * k)) : n;
}`;

/** Even slope → ledge and wall: place in the bed 0…1 before and after. */
export const benchProfile = (f) => (f < TREAD ? (f / TREAD) * TREAD_RISE : TREAD_RISE + ((f - TREAD) / (1 - TREAD)) * (1 - TREAD_RISE));

/** 1 on the sharp crest between two hollows of the noise, 0 in the hollows. */
const crest = (x, z, seed) => 1 - Math.abs(facetNoise(x, z, seed) * 2 - 1);

/**
 * Drawn height of the rock at a place.
 * @param {number} x @param {number} z @param {number} y even height @param {number} gx slope of the wider surroundings along x @param {number} gz and z
 * @param {number} d distance to walkable ground in tiles
 */
export function brokenHeight(x, z, y, gx, gz, d) {
  const mask = smooth(0, FULL, d);
  if (mask === 0) return y;
  const slope = Math.hypot(gx, gz), steep = smooth(0.35, 1.3, slope);
  // Ribs run down the slope: every place looks up the noise where its line of fall comes out at the foot
  const k = slope > 1e-4 ? (y * 0.3 * steep) / slope : 0, u = x - gx * k, v = z - gz * k;
  const big = crest(u * 0.31, v * 0.31, 31), mid = crest(u * 0.74 + 7, v * 0.74, 32), fine = facetNoise(x * 1.7, z * 1.7, 33);
  const rib = (big - 0.55) * 1.0 + (mid - 0.5) * 0.42 * (0.3 + big) + (fine - 0.5) * 0.3;
  let out = y + rib * (0.25 + Math.min(slope, 3.6) * 0.62);
  // Peaks and saddles where the rock is wide and high
  const top = smooth(1.2, REACH, d);
  if (top > 0) out += top * ((crest(x * 0.27 + 3, z * 0.27, 34) - 0.6) * 2.8 + (crest(x * 0.62, z * 0.62 + 5, 35) - 0.5) * 1.5);
  // Benches: in some places clear, in others the wall goes through
  const clear = steep * smooth(0.38, 0.56, vnoise(x * 0.52, z * 0.52 + out * 0.17, 36)) * 0.9;
  if (clear > 0) {
    const b = bedOf(x, out, z), f = b - Math.floor(b), rate = bedOf(x, out + 0.05, z) - bedOf(x, out - 0.05, z);
    out += ((benchProfile(f) - f) * 0.1 * clear) / rate;
  }
  return y + (out - y) * mask;
}

/** Which way a square is cut into two triangles: along the smaller difference, so that edges run on instead of forming teeth. */
const flipped = (a, b, c, d) => Math.abs(a - d) < Math.abs(b - c);

/** The broken rock of a terrain mesh. Knows the fine heights of every cliff tile. */
export class CliffForm {
  /** @param {any} terrain @param {number} split how many parts a cell of the mesh is divided into along each side */
  constructor(terrain, split) {
    this.t = terrain;
    this.split = split;
    /** fine cells per tile */
    this.n = terrain.R * split;
    /** Fine heights per cliff tile ((n + 1)² points) @type {Map<number, Float32Array>} */
    this.tiles = new Map();
    /** Appended points: fine coordinates, by tile; their numbers start after the grid. */
    this.points = [];
    this.pointAt = new Map();
    /** tiles divided in the mesh (fixed when it is built) */
    this.divided = new Set();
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

  /** Compute the fine heights of the cliff tiles in a rectangle of tiles. */
  shape(x0, z0, x1, z1) {
    const { t, n } = this, { W, H } = t;
    for (let tz = Math.max(0, z0); tz <= Math.min(H - 1, z1); tz++) for (let tx = Math.max(0, x0); tx <= Math.min(W - 1, x1); tx++) {
      const key = tz * W + tx;
      if (!this.isCliff(tx, tz)) { this.tiles.delete(key); continue; }
      const a = this.tiles.get(key) ?? new Float32Array((n + 1) * (n + 1));
      for (let j = 0; j <= n; j++) for (let i = 0; i <= n; i++) a[j * (n + 1) + i] = this.pointHeight(tx + i / n, tz + j / n);
      this.tiles.set(key, a);
    }
  }

  pointHeight(x, z) {
    const t = this.t, y = t.heightAt(x, z), d = this.inside(x, z);
    if (d === 0) return y;
    const e = 1.25, gx = (t.heightAt(x + e, z) - t.heightAt(x - e, z)) / (2 * e), gz = (t.heightAt(x, z + e) - t.heightAt(x, z - e)) / (2 * e);
    return brokenHeight(x, z, y, gx, gz, d);
  }

  /** Drawn height at any place; outside the rock the height of the ground. */
  heightAt(x, z) {
    const tx = Math.floor(x), tz = Math.floor(z), a = tx >= 0 && tz >= 0 && tx < this.t.W ? this.tiles.get(tz * this.t.W + tx) : undefined;
    if (!a) return this.t.heightAt(x, z);
    const n = this.n, fx = (x - tx) * n, fz = (z - tz) * n, i = Math.min(n - 1, Math.floor(fx)), j = Math.min(n - 1, Math.floor(fz)), u = fx - i, v = fz - j, k = j * (n + 1) + i;
    const p = a[k], q = a[k + 1], r = a[k + n + 1], s = a[k + n + 2];
    if (flipped(p, q, r, s)) return u >= v ? p + (q - p) * u + (s - q) * v : p + (s - r) * u + (r - p) * v;
    if (u + v <= 1) return p + (q - p) * u + (r - p) * v;
    return s + (r - s) * (1 - u) + (q - s) * (1 - v);
  }

  /** Largest distance between the fine heights of a tile and the undivided cells of the mesh. @param {Float32Array} a */
  unevenness(a) {
    const n = this.n, S = this.split, w = n + 1;
    let most = 0;
    for (let j = 0; j <= n; j++) for (let i = 0; i <= n; i++) {
      const ci = Math.min(n - S, i - (i % S)), cj = Math.min(n - S, j - (j % S)), u = (i - ci) / S, v = (j - cj) / S, k = cj * w + ci;
      const p = a[k], q = a[k + S], r = a[k + S * w], s = a[k + S * w + S];
      most = Math.max(most, Math.abs(a[j * w + i] - (u + v <= 1 ? p + (q - p) * u + (r - p) * v : s + (r - s) * (1 - u) + (q - s) * (1 - v))));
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
        if (h && flipped(h[q], h[q + 1], h[q + n + 1], h[q + n + 2])) { tri(a, c, d); tri(a, d, b); } else { tri(a, c, b); tri(b, c, d); }
      }
    }
    return Uint32Array.from(out);
  }

  /** Normal of the drawn rock (written into out at o). */
  normalAt(x, z, out, o) {
    const e = 1 / this.n, nx = this.heightAt(x - e, z) - this.heightAt(x + e, z), nz = this.heightAt(x, z - e) - this.heightAt(x, z + e), l = Math.hypot(nx, 2 * e, nz);
    out[o] = nx / l; out[o + 1] = (2 * e) / l; out[o + 2] = nz / l;
  }

  /** How the drawn rock bends at a place: > 0 on edges and ribs, < 0 in gullies and at the foot of a wall (about −1 … 1). */
  bendAt(x, z) {
    let sum = 0;
    const e = 0.25, y = this.heightAt(x, z), a = this.heightAt(x - e, z), b = this.heightAt(x + e, z), c = this.heightAt(x, z - e), d = this.heightAt(x, z + e);
    sum = y - (a + b + c + d) / 4;
    const s = Math.hypot(b - a, d - c) / (2 * e);
    return Math.max(-1, Math.min(1, (sum / (e * Math.sqrt(1 + s * s))) * 2.4 * smooth(0, 0.4, this.inside(x, z))));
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
    if (slope < 1.5 && over > 0.7 && roll < 0.5) {
      const s = 0.35 + size * size * 0.75;
      if (s * 0.5 < d + 0.12) out.push({ kind: s > 0.5 ? 'block' : size > 0.3 ? 'rock' : 'rockB', x, z, s: s > 0.5 ? s : s * 1.3, rot, pick });
    } else if (slope < 0.7 && roll > 0.35) out.push({ kind: roll > 0.8 ? 'grassDry' : 'grass', x, z, s: 0.6 + size * 0.45, rot, pick });
  }
  return out;
}
