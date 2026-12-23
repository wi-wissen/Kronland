// Water maps for the rendering (pure computation, without Three.js – testable under Node).
//
// The simulation knows water only per tile. Drawn from that, a bank has tile steps. Here the heights around the water
// line turn into a smooth field: signed distance to the bank in tiles (positive = water), rounded at the corners.
// Foam, colour and the drawn edge all follow it, at every graphics level. Plus the direction in which rivers flow
// and a tileable texture with wave patterns (cheaper than noise computed per pixel). Nothing here feeds back into the
// simulation.

import { WATER } from '../sim/map.js';

/** Farthest distance to the bank that is told apart (tiles). */
export const MAX_SHORE = 8;

/** Blur 1-2-1 in both directions, in place. @param {Float32Array} a @param {number} w @param {number} h @param {number} [times] */
export function blur121(a, w, h, times = 1) {
  const t = new Float32Array(a.length);
  for (let n = 0; n < times; n++) {
    for (let y = 0; y < h; y++) for (let x = 0, r = y * w; x < w; x++) t[r + x] = (a[r + Math.max(0, x - 1)] + 2 * a[r + x] + a[r + Math.min(w - 1, x + 1)]) / 4;
    for (let y = 0; y < h; y++) {
      const u = Math.max(0, y - 1) * w, r = y * w, d = Math.min(h - 1, y + 1) * w;
      for (let x = 0; x < w; x++) a[r + x] = (t[u + x] + 2 * t[r + x] + t[d + x]) / 4;
    }
  }
  return a;
}

/**
 * Signed distance to the zero line of a level field (positive where the level is negative, i.e. under water).
 * @param {Float32Array} level @param {number} w @param {number} h @param {number} cell tiles per grid step @param {number} [max] tiles
 */
export function signedDistance(level, w, h, cell, max = MAX_SHORE) {
  const d = new Float32Array(w * h).fill(1e6);
  const seed = (a, b) => {
    const la = level[a], lb = level[b];
    if ((la < 0) === (lb < 0)) return;
    const t = Math.abs(la) / (Math.abs(la) + Math.abs(lb) || 1);
    d[a] = Math.min(d[a], t); d[b] = Math.min(d[b], 1 - t);
  };
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const k = y * w + x;
    if (x + 1 < w) seed(k, k + 1);
    if (y + 1 < h) seed(k, k + w);
  }
  // two chamfer passes; the small blur afterwards takes the facets out
  const D = Math.SQRT2;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const k = y * w + x; let v = d[k];
    if (x > 0) v = Math.min(v, d[k - 1] + 1);
    if (y > 0) { v = Math.min(v, d[k - w] + 1); if (x > 0) v = Math.min(v, d[k - w - 1] + D); if (x + 1 < w) v = Math.min(v, d[k - w + 1] + D); }
    d[k] = v;
  }
  for (let y = h - 1; y >= 0; y--) for (let x = w - 1; x >= 0; x--) {
    const k = y * w + x; let v = d[k];
    if (x + 1 < w) v = Math.min(v, d[k + 1] + 1);
    if (y + 1 < h) { v = Math.min(v, d[k + w] + 1); if (x > 0) v = Math.min(v, d[k + w - 1] + D); if (x + 1 < w) v = Math.min(v, d[k + w + 1] + D); }
    d[k] = v;
  }
  for (let k = 0; k < d.length; k++) d[k] = Math.min(max, d[k] * cell) * (level[k] < 0 ? 1 : -1);
  const raw = d.slice();
  blur121(d, w, h);
  // a channel of a single tile must not vanish in the blur
  for (let k = 0; k < d.length; k++) if (raw[k] > 0) d[k] = Math.max(d[k], raw[k] * 0.5);
  return d;
}

/**
 * Distance to the bank from the terrain heights relative to the water. Corners get round, but the line never leaves the
 * geometric water (max with the real level): the terrain must not cut a hard edge through it.
 * @param {Float32Array} level height above the water per cell @param {number} w @param {number} h @param {number} cell tiles per cell
 */
export function shoreDistance(level, w, h, cell) {
  const soft = new Float32Array(level.length);
  // low land and deeper water limited: narrow channels must not close when blurred
  for (let k = 0; k < level.length; k++) soft[k] = Math.max(-0.5, Math.min(0.1, level[k]));
  blur121(soft, w, h, 3);
  for (let k = 0; k < level.length; k++) soft[k] = Math.max(soft[k], level[k]);
  return signedDistance(soft, w, h, cell);
}

/**
 * Distance to the tile border between water and land (positive = water), one value per tile corner region at `res` values
 * per tile. Comes from the flags alone and therefore never changes when the ground is levelled (sand on the bank).
 * @param {{ width: number, height: number, flags: ArrayLike<number> }} map
 */
export function tileShoreDistance(map, res = 2) {
  const w = map.width * res, h = map.height * res;
  const level = new Float32Array(w * h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) level[y * w + x] = map.flags[((y / res) | 0) * map.width + ((x / res) | 0)] & WATER ? -1 : 1;
  blur121(level, w, h, 2);
  return { data: signedDistance(level, w, h, 1 / res, 5), w, h, res };
}

/** Bilinear value of a tile field at a world position (clamped at the edge). */
export function sampleField(f, x, z) {
  const u = Math.max(0, Math.min(f.w - 1.001, x * f.res - 0.5)), v = Math.max(0, Math.min(f.h - 1.001, z * f.res - 0.5));
  const i = Math.floor(u), j = Math.floor(v), a = u - i, b = v - j, k = j * f.w + i, d = f.data;
  return (d[k] * (1 - a) + d[k + 1] * a) * (1 - b) + (d[k + f.w] * (1 - a) + d[k + f.w + 1] * a) * b;
}

/**
 * Flow per tile: rivers run towards the water at the map edge (over fords as well), fast where they are narrow, hardly
 * at all in lakes; waters without a way to the edge stand still.
 * @param {{ width: number, height: number, flags: ArrayLike<number> }} map
 * @returns {Float32Array} x, z per tile, length 0…1
 */
export function flowField(map) {
  const W = map.width, H = map.height, n = W * H, wet = (k) => !!(map.flags[k] & WATER);
  const out = new Float32Array(n * 2), way = new Float32Array(n).fill(1e6);
  // width of the water: farthest distance to the bank nearby
  const wide = new Float32Array(n);
  const level = new Float32Array(n);
  for (let k = 0; k < n; k++) level[k] = wet(k) ? -1 : 1;
  const shore = signedDistance(level, W, H, 1);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const k = y * W + x;
    if (!wet(k)) continue;
    if (x === 0 || y === 0 || x === W - 1 || y === H - 1) way[k] = 0;
    for (let j = Math.max(0, y - 4); j <= Math.min(H - 1, y + 4); j++) for (let i = Math.max(0, x - 4); i <= Math.min(W - 1, x + 4); i++) wide[k] = Math.max(wide[k], shore[j * W + i]);
  }
  // way to the edge: sweeps until nothing changes; land costs a lot, so only short fords are crossed
  const cost = (k) => (wet(k) ? 1 : 8);
  for (let pass = 0, moved = true; moved && pass < 60; pass++) {
    moved = false;
    const fwd = pass % 2 === 0, s = fwd ? -1 : 1;
    for (let c = 0; c < n; c++) {
      const k = fwd ? c : n - 1 - c, x = k % W, y = (k / W) | 0, c0 = cost(k);
      let v = way[k];
      for (const [dx, dy, l] of [[s, 0, 1], [0, s, 1], [s, s, Math.SQRT2], [-s, s, Math.SQRT2]]) {
        const i = x + dx, j = y + dy;
        if (i >= 0 && j >= 0 && i < W && j < H) v = Math.min(v, way[j * W + i] + c0 * l);
      }
      if (v < way[k] - 1e-4) { way[k] = v; moved = true; }
    }
  }
  const at = (x, y, own) => { const k = Math.max(0, Math.min(H - 1, y)) * W + Math.max(0, Math.min(W - 1, x)); return wet(k) ? way[k] : own; };
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const k = y * W + x;
    if (!wet(k) || way[k] > 1e5) continue;
    const gx = at(x - 2, y, way[k]) - at(x + 2, y, way[k]), gz = at(x, y - 2, way[k]) - at(x, y + 2, way[k]);
    const l = Math.sqrt(gx * gx + gz * gz);
    if (l < 0.5) continue;
    const speed = Math.max(0.12, Math.min(1, (6.5 - wide[k]) / 3.5));
    out[k * 2] = (gx / l) * speed; out[k * 2 + 1] = (gz / l) * speed;
  }
  // soften bends; dry tiles take over the neighbouring water
  const c = new Float32Array(n);
  for (let ch = 0; ch < 2; ch++) {
    for (let k = 0; k < n; k++) c[k] = out[k * 2 + ch];
    blur121(c, W, H, 2);
    for (let k = 0; k < n; k++) out[k * 2 + ch] = c[k];
  }
  return out;
}

/**
 * Tileable wave patterns, RGBA per texel: R = net of light lines (light on the ground of shallow water), G = soft blobs
 * (colour patches), B = brush strokes along x (crests), A = small bubbles (foam edge).
 * @param {number} size edge length (power of two)
 */
export function wavePattern(size = 256) {
  const hash = (i, j, s) => {
    let n = (Math.imul(i, 374761393) + Math.imul(j, 668265263) + Math.imul(s, 1442695041)) | 0;
    n = Math.imul(n ^ (n >>> 13), 1274126177);
    return ((n ^ (n >>> 16)) >>> 0) / 4294967296;
  };
  const mod = (a, n) => ((a % n) + n) % n;
  const noise = (u, v, px, py, s) => { // period px × py cells over 0…1
    const x = u * px, y = v * py, i = Math.floor(x), j = Math.floor(y);
    const f = x - i, g = y - j, a = f * f * (3 - 2 * f), b = g * g * (3 - 2 * g);
    const h = (p, q) => hash(mod(p, px), mod(q, py), s);
    return (h(i, j) * (1 - a) + h(i + 1, j) * a) * (1 - b) + (h(i, j + 1) * (1 - a) + h(i + 1, j + 1) * a) * b;
  };
  const cells = (u, v, p, s) => { // Worley: nearest and second nearest distance
    const x = u * p, y = v * p, i = Math.floor(x), j = Math.floor(y);
    let d1 = 9, d2 = 9;
    for (let q = -1; q <= 1; q++) for (let r = -1; r <= 1; r++) {
      const a = mod(i + r, p), b = mod(j + q, p);
      const dx = i + r + 0.12 + 0.76 * hash(a, b, s) - x, dy = j + q + 0.12 + 0.76 * hash(a, b, s + 1) - y;
      const d = Math.sqrt(dx * dx + dy * dy);
      if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) d2 = d;
    }
    return [d1, d2];
  };
  const step = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  const strokes = [];
  for (let i = 0; i < 26; i++) {
    const g = i % 5, q = (i / 5) | 0; // loosely on a grid: no heaps, no large gaps
    strokes.push({ x: (g + 0.2 + 0.8 * hash(i, 1, 41)) / 5, y: (q + 0.1 + 0.8 * hash(i, 2, 41)) / 5.2, l: 0.045 + 0.06 * hash(i, 3, 41), sag: 0.012 + 0.016 * hash(i, 4, 41), w: 0.006 + 0.006 * hash(i, 5, 41), a: 0.6 + 0.4 * hash(i, 6, 41) });
  }
  const out = new Uint8Array(size * size * 4);
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const u = x / size, v = y / size, k = (y * size + x) * 4;
    const wx = (noise(u, v, 6, 6, 11) - 0.5) * 0.07, wy = (noise(u, v, 6, 6, 12) - 0.5) * 0.07;
    const [c1, c2] = cells(u + wx, v + wy, 7, 21);
    const soft = noise(u, v, 4, 4, 31) * 0.55 + noise(u, v, 9, 9, 32) * 0.3 + noise(u, v, 21, 21, 33) * 0.15;
    // strokes: flat arcs, thick in the middle and tapering out, like laid down with a brush
    let stroke = 0;
    for (const q of strokes) {
      let dx = u - q.x, dy = v - q.y;
      dx -= Math.round(dx); dy -= Math.round(dy);
      const t = dx / q.l;
      if (t <= -1 || t >= 1) continue;
      const w = q.w * (1 - t * t), e = Math.abs(dy - q.sag * t * t) / w;
      if (e < 1) stroke = Math.max(stroke, (1 - step(0.45, 1, e)) * q.a);
    }
    const [b1] = cells(u, v, 22, 51);
    out[k] = 255 * (1 - step(0, 0.2, c2 - c1)) * (0.55 + 0.45 * noise(u, v, 11, 11, 22));
    out[k + 1] = 255 * soft;
    out[k + 2] = 255 * stroke;
    out[k + 3] = 255 * (0.62 * (1 - step(0.12, 0.62, b1)) + 0.38 * noise(u, v, 30, 30, 52));
  }
  return out;
}
