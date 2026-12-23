// Shape of the ground around a mine (pure computation, without Three.js – testable under Node).
//
// Quarry and iron mine are rock faces. On their own on a meadow they look like a cut-out piece of cake, therefore the
// rendering raises a hill behind and beside every such shaft: highest at the back edge of the plot, falling off softly
// outwards, open towards the front (+z, where the models have their open side and the workers come from). The hill is
// the same for the empty shaft, the construction site and every level, so nothing jumps; higher levels rise out of it.
// The simulation knows nothing about it.

/** Small rendering noise 0…1 (not used in the simulation). */
export function vnoise(x, y, seed) {
  const h = (i, j) => {
    let n = (Math.imul(i, 374761393) + Math.imul(j, 668265263) + Math.imul(seed, 1442695041)) | 0;
    n = Math.imul(n ^ (n >>> 13), 1274126177);
    return ((n ^ (n >>> 16)) >>> 0) / 4294967296;
  };
  const xi = Math.floor(x), yi = Math.floor(y), fx = x - xi, fy = y - yi;
  const sx = fx * fx * (3 - 2 * fx), sy = fy * fy * (3 - 2 * fy);
  const a = h(xi, yi) + (h(xi + 1, yi) - h(xi, yi)) * sx;
  const b = h(xi, yi + 1) + (h(xi + 1, yi + 1) - h(xi, yi + 1)) * sx;
  return a + (b - a) * sy;
}

export const smooth = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

/** Plot of a mine in tiles. */
export const SHAFT = 3;
/** Half the edge of the rock in the models (tiles); the hill touches it there. */
const HALF = 1.32;

/**
 * Hill per shaft resource. top: height at the back edge; left/right: share of it at the sides (−x, +x) and the
 * place (z from the centre) up to which the side reaches; wall: depth behind which the ground inside the plot is level again.
 * @type {Record<string, { top: number, left: { k: number, end: number }, right: { k: number, end: number }, wall: number }>}
 */
export const HILLS = {
  stone: { top: 1.8, left: { k: 0.8, end: 0.75 }, right: { k: 0.7, end: -0.1 }, wall: 0.5 },
  iron: { top: 1.85, left: { k: 0.9, end: 0.7 }, right: { k: 0.62, end: 0.6 }, wall: 0.5 },
};
/** Tiles around the plot a hill reaches at most. */
export const HILL_REACH = 5;

/**
 * Height of the hill above the level of the plot.
 * @param {typeof HILLS[string]} o @param {number} u x from the centre @param {number} v z from the centre (+ = front)
 * @param {number} x world position (noise) @param {number} z
 */
export function hillHeight(o, u, v, x, z) {
  if (v > 1.6) return 0;
  const side = u < 0 ? o.left : o.right;
  const au = Math.abs(u);
  // height where the hill touches the rock: full at the back edge, running out along the side; away from the plot
  // the hill may come a little further forward, so that its front face is not a wall
  const vs = v - 0.5 * smooth(0, 1.2, au - HALF);
  const flank = Math.min(o.top, o.top * side.k * (1 - smooth(-2.8, side.end, vs)));
  // behind the plot the full height, beside it that of the flank
  const along = smooth(-HALF, -0.4, v);
  if (au < HALF && v > -HALF) {
    // inside the plot: a short wall behind the rock of the model (a rock niche while the shaft is empty)
    const b = o.top * (1 - smooth(0.02, o.wall, v + HALF));
    const s = (o.top + (flank - o.top) * along) * (1 - smooth(0.02, o.wall * 0.9, HALF - au));
    return Math.max(b, s);
  }
  const du = Math.max(0, au - HALF), dv = Math.max(0, -HALF - v);
  const d = Math.sqrt(du * du + dv * dv);
  const w = Math.max(along, smooth(0, 1.6, du - 0.6 * dv));
  const k = o.top + (flank - o.top) * w;
  if (k <= 0) return 0;
  const n = vnoise(x * 0.55, z * 0.55, 31), m = vnoise(x * 1.5, z * 1.5, 32);
  const len = Math.min(HILL_REACH - 0.3, 1.0 + k * (1.7 + 0.9 * n));
  if (d >= len) return 0;
  const f = 0.5 + 0.5 * Math.cos((Math.PI * d) / len);
  // summit a little behind the rock, uneven slope
  const hump = 0.3 * Math.min(1, k) * Math.exp(-(((d - 1) / 0.65) ** 2)) * smooth(0, 0.6, d) * (1 - w * 0.7);
  return Math.max(0, k * f * (1 + 0.3 * (n - 0.5) * smooth(0, 1, d)) + hump + 0.22 * (m - 0.5) * f * smooth(0, 0.6, d));
}

/** Steepest rise (height per tile) next to something that must not be buried. */
const TALUS = 0.9;

/** Distance of a point to a rectangle (0 inside). @param {{x:number,y:number,w:number,h:number}} r */
export function rectDistance(x, z, r) {
  const dx = Math.max(r.x - x, 0, x - r.x - r.w), dz = Math.max(r.y - z, 0, z - r.y - r.h);
  return Math.sqrt(dx * dx + dz * dz);
}

/** Soft maximum with 0: no kink where the hill leaves the ground. */
const soft0 = (x, k = 0.22) => (x >= k ? x : x <= -k ? 0 : ((x + k) * (x + k)) / (4 * k));

/**
 * How much the ground rises at a place through a hill: the hill meets existing slopes instead of standing on top of
 * them, and it falls away in front of blockers (neighbouring buildings, water, other shafts).
 * @param {{ x: number, y: number, res: string, level: number, blockers: {x:number,y:number,w:number,h:number}[] }} site top left
 *   tile of the shaft, height of the plot
 * @param {number} x @param {number} z @param {number} base height of the ground without the hill
 */
export function hillLift(site, x, z, base) {
  const o = HILLS[site.res];
  if (!o) return 0;
  const u = x - site.x - SHAFT / 2, v = z - site.y - SHAFT / 2;
  const h = hillHeight(o, u, v, x, z);
  if (h <= 0.001) return 0;
  // falling ground: the hill does not reach down endlessly; where it ends it always meets the ground
  let lift = Math.min(soft0(site.level + h - base), h * 1.5) * smooth(0, 0.25, h);
  // uneven, so that the foot in front of a neighbour is not a straight ramp
  const steep = site.blockers.length ? TALUS * (0.7 + 0.6 * vnoise(x * 0.8, z * 0.8, 33)) : 0;
  for (const r of site.blockers) {
    const cap = steep * Math.max(0, rectDistance(x, z, r) - 0.12);
    if (cap < lift) lift = cap;
  }
  return lift;
}

/**
 * Loose rocks and bushes on the hill, mostly where it meets the rock. Deterministic per shaft.
 * @param {{ x: number, y: number, res: string }} site @param {number} [density] 0…1
 * @returns {{ kind: 'rock'|'bush', x: number, z: number, s: number, rot: number }[]}
 */
export function hillProps(site, density = 1) {
  const o = HILLS[site.res];
  if (!o) return [];
  let i = 0;
  const r = () => vnoise(site.x * 7 + i++ * 13, site.y * 11 + 3, 77);
  const out = [], cx = site.x + SHAFT / 2, cz = site.y + SHAFT / 2;
  const put = (kind, u, v, s) => out.push({ kind, x: cx + u, z: cz + v, s, rot: r() * 6.283 });
  // along the edge: left side from front to back, back, right side from back to front
  const front = [o.left.end, o.right.end];
  const path = [[-1.45, front[0]], [-1.5, -1.4], [1.5, -1.4], [1.45, front[1]]];
  for (let k = 0; k < 3; k++) {
    const [a, b] = [path[k], path[k + 1]], len = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.round(len * 2.6);
    for (let j = 0; j < n; j++) {
      const t = (j + r()) / n, off = 0.05 + r() * 0.5;
      const u = a[0] + (b[0] - a[0]) * t + (k === 0 ? -off : k === 2 ? off : 0), v = a[1] + (b[1] - a[1]) * t - (k === 1 ? off : 0);
      const roll = r();
      if (roll < 0.62) put('rock', u, v, 0.55 + r() * 0.9); else if (roll < 0.62 + 0.3 * density) put('bush', u, v, 0.55 + r() * 0.45);
    }
  }
  // scattered over the slope
  for (let j = 0; j < 14 * density; j++) {
    const a = Math.PI * (1.02 + r() * 0.96), d = 2.1 + r() * 2.2;
    put(r() < 0.55 ? 'rock' : 'bush', Math.cos(a) * d, Math.sin(a) * d * 0.95 - 0.2, 0.45 + r() * 0.6);
  }
  return out;
}
