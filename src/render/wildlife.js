// Ambient animals: deer, hares, pigeons, ducks, butterflies. Pure decoration – they read the simulation and never change it,
// block nothing, cannot be clicked and leave no trace in saves or the state hash. This module holds the behaviour without
// WebGL (tests/render/wildlife.test.js): where animals live (the same places for the same map), when it is quiet enough, how they graze,
// wander, flee and come back. Poses: wildlifePose.js, drawing: wildlifeLayer.js. Docs: docs/ARCHITEKTUR.md.

import { rng } from './nature.js';
import { flowerDrift } from './meadow.js';
import { plantFeet, stepFeet, easePosture, wrap } from './wildlifePose.js';

const { sin, cos, min, max, abs, hypot, floor, PI, atan2, exp } = Math;
const TAU = PI * 2;
const near2 = (ax, az, bx, bz) => (ax - bx) * (ax - bx) + (az - bz) * (az - bz);

/** Edge length of the squares that hold at most one group each (tiles). */
export const CELL = 13;
/** Share of the squares with a group, per graphics level; butterflies extra. */
export const DENSITY = { low: 0.24, medium: 0.36, high: 0.4 };
export const BUTTERFLIES = { low: 0, medium: 0.4, high: 0.5 };
/** No animals within this distance of a building (tiles). */
export const BUILDING_QUIET = 5;
/**
 * Behaviour per kind: `n` animals per group, `r` body radius (tiles), `roam` radius around the home place, `notice`/`flee` distance to
 * a figure, speeds in tiles/s, `turn` rad/s [calm, fleeing], `run` tiles per flight.
 */
export const KINDS = {
  deer: { n: [2, 4], r: 0.34, roam: 2.6, notice: 6.8, flee: 4.3, walk: 0.42, speed: 3.6, turn: [1.5, 5.5], run: [8, 5.5, 3.5], accel: [0.9, 9] },
  hare: { n: [1, 3], r: 0.14, roam: 2.2, notice: 4.6, flee: 3.1, walk: 1.0, speed: 3.5, turn: [3.5, 9], run: [6, 4, 2.5], accel: [9, 14] },
  bird: { n: [5, 8], r: 0.1, roam: 0.9, notice: 4.2, flee: 3.2, walk: 0.28, speed: 3.1, turn: [3, 3.4], run: [], accel: [3, 5] },
  duck: { n: [2, 4], r: 0.16, roam: 1.5, notice: 3.6, flee: 2.6, walk: 0.2, speed: 0.75, turn: [0.9, 1.8], run: [3, 2, 1.2], accel: [0.3, 0.9] },
  butterfly: { n: [3, 5], r: 0, roam: 1.8, notice: 0, flee: 0, walk: 0.5, speed: 0.5, turn: [5, 5], run: [], accel: [2, 2] },
};

/**
 * What the animals need to know about the world (the renderer supplies it, tests use a plain object).
 * @typedef {Object} WildWorld
 * @property {number} width @property {number} height tiles
 * @property {number} seed map seed
 * @property {(x: number, y: number) => boolean} free tile: dry land without building, tree, pile, cliff, bridge or marker
 * @property {(x: number, y: number) => boolean} tree tile with a tree
 * @property {(x: number, z: number) => number} shore distance to the bank in tiles (positive = water)
 * @property {(x: number, z: number) => number} ground height of the land @property {number} waterY height of the water surface
 * @property {() => { x: number, z: number, w: number, h: number }[]} buildings footprints known to the player
 * @property {() => { x: number, z: number }[]} figures positions of all figures the player can see
 * @property {boolean} winter @property {'low'|'medium'|'high'} tier
 */

/** Distance from a point to a footprint (0 inside). */
const rectDist = (b, x, z) => hypot(max(b.x - x, 0, x - b.x - b.w), max(b.z - z, 0, z - b.z - b.h));

/** Room for a body of radius r at (x, z)? @param {WildWorld} w */
export function roomAt(w, x, z, r, kind) {
  if (kind === 'duck') return !w.winter && w.shore(x, z) > 0.45 + r && x > 1 && z > 1 && x < w.width - 1 && z < w.height - 1;
  return w.free(floor(x - r), floor(z - r)) && w.free(floor(x + r), floor(z - r)) && w.free(floor(x - r), floor(z + r)) && w.free(floor(x + r), floor(z + r));
}
/** Straight way with room for the body? @param {WildWorld} w */
export function wayClear(w, x0, z0, x1, z1, r, kind) {
  const d = hypot(x1 - x0, z1 - z0), n = max(1, Math.ceil(d / 0.3));
  for (let i = 1; i <= n; i++) if (!roomAt(w, x0 + ((x1 - x0) * i) / n, z0 + ((z1 - z0) * i) / n, r, kind)) return false;
  return true;
}

/** Does a place suit a kind (ground only, not whether it is quiet)? @param {WildWorld} w */
export function suits(w, kind, x, z) {
  if (kind === 'duck') return roomAt(w, x, z, 0.9, kind) && w.shore(x, z) < 6;
  if (!roomAt(w, x, z, 0.45, kind)) return false;
  if (kind === 'butterfly') return flowerDrift(x, z).amount > 0.55;
  const cx = floor(x), cz = floor(z);
  let open = 0, trees = 0, lo = Infinity, hi = -Infinity;
  for (let j = -5; j <= 5; j++) for (let i = -5; i <= 5; i++) {
    const inner = max(abs(i), abs(j)) <= 2;
    if (inner && w.free(cx + i, cz + j)) { open++; const g = w.ground(cx + i + 0.5, cz + j + 0.5); lo = min(lo, g); hi = max(hi, g); }
    if (w.tree(cx + i, cz + j)) trees++;
  }
  if (hi - lo > 1.3) return false; // steep slope
  if (kind === 'deer') return open >= 17 && trees >= 5; // clearing or edge of a wood
  return open >= 23 && trees <= 14;
}

/**
 * Homes of the animals of a map: the same for the same seed and world.
 * @param {WildWorld} w @returns {{ kind: string, x: number, z: number, seed: number, n: number }[]}
 */
export function findHomes(w) {
  const out = [], nx = Math.ceil(w.width / CELL), nz = Math.ceil(w.height / CELL), houses = w.buildings();
  const quiet = (x, z, d) => houses.every((b) => rectDist(b, x, z) >= d);
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
    const seed = (Math.imul(w.seed | 0, 2654435761) ^ Math.imul(i + 1, 73856093) ^ Math.imul(j + 1, 19349663)) >>> 0;
    const r = rng(seed), some = r(), pick = r(), fly = r();
    const place = (kind, tries, d) => {
      for (let k = 0; k < tries; k++) {
        const x = (i + r()) * CELL, z = (j + r()) * CELL;
        if (x < 3 || z < 3 || x > w.width - 3 || z > w.height - 3) continue;
        if (!suits(w, kind, x, z) || !quiet(x, z, d)) continue;
        // groups keep apart, even across the squares
        if (kind !== 'butterfly' && out.some((o) => o.kind !== 'butterfly' && near2(o.x, o.z, x, z) < 64)) continue;
        const [a, b] = KINDS[kind].n;
        out.push({ kind, x, z, seed: (seed ^ (k * 7919)) >>> 0, n: a + floor(r() * (b - a + 1)) });
        return true;
      }
      return false;
    };
    // the first kind that finds a suitable place; water squares take ducks
    if (some < DENSITY[w.tier]) {
      const order = pick < 0.42 ? ['deer', 'duck', 'hare', 'bird'] : pick < 0.74 ? ['hare', 'duck', 'deer', 'bird'] : ['bird', 'duck', 'deer', 'hare'];
      for (const kind of order) if (place(kind, kind === 'duck' ? 10 : 16, BUILDING_QUIET + 2)) break;
    }
    if (fly < BUTTERFLIES[w.tier]) place('butterfly', 12, 2);
  }
  return out;
}

/** Is it quiet at a place: no known building close by, no visible figure within d tiles? @param {WildWorld} w */
export function isQuiet(w, x, z, d) {
  for (const b of w.buildings()) if (rectDist(b, x, z) < BUILDING_QUIET) return false;
  for (const f of w.figures()) if (near2(f.x, f.z, x, z) < d * d) return false;
  return true;
}

let nextId = 1;

export class Wildlife {
  /** @param {WildWorld} world @param {Record<string, any>} [rigs] skeletons of the four-legged kinds (wildlifePose.js) */
  constructor(world, rigs = {}) {
    this.w = world;
    this.rigs = rigs;
    this.homes = findHomes(world);
    /** Living groups near the camera @type {any[]} */
    this.groups = [];
    this.time = 0;
    this.check = 0;
    this.winter = world.winter;
    /** Places whose animals have left for a while: index of the home → time until which it stays empty */
    this.empty = new Map();
  }

  /** @param {string} kind lives in this season? */
  lives(kind) { return !this.w.winter || (kind !== 'duck' && kind !== 'butterfly'); }

  /**
   * One step of all groups near the camera. Costs nothing where no group is near.
   * @param {number} dt seconds of world time (0 while paused) @param {{ x: number, z: number, r: number }} view centre and radius of the picture
   * @param {(x: number, z: number, r: number) => boolean} [seen] is a place in the picture? Groups come and go only outside of it
   */
  update(dt, view, seen = () => false) {
    if (dt <= 0 && this.started) return;
    this.started = true;
    dt = min(dt, 0.1);
    this.time += dt;
    this.check -= dt;
    if (this.check <= 0) { this.check = 0.25; this.manage(view, seen); }
    for (const g of this.groups) this.stepGroup(g, dt);
  }

  /** Groups come to life near the camera and rest again far away. */
  manage(view, seen) {
    const w = this.w, near = view.r + 7;
    if (this.winter !== w.winter) { this.winter = w.winter; this.groups = this.groups.filter((g) => this.lives(g.kind)); }
    this.homes.forEach((h, i) => {
      if (near2(h.x, h.z, view.x, view.z) > near * near || !this.lives(h.kind)) return;
      if (this.groups.some((g) => g.home === h) || (this.empty.get(i) ?? 0) > this.time) return;
      // back home only unseen – except in the very first moment (camera jump, start of the game)
      const first = !this.empty.has(i);
      if (!first && seen(h.x, h.z, KINDS[h.kind].roam + 1)) return;
      if (!suits(w, h.kind, h.x, h.z) || !isQuiet(w, h.x, h.z, KINDS[h.kind].notice)) { this.empty.set(i, this.time + 5); return; }
      this.groups.push(this.makeGroup(h, i));
    });
    const out = near + 6;
    this.groups = this.groups.filter((g) => {
      const c = centre(g);
      if (near2(c.x, c.z, view.x, view.z) > out * out) { if (g.state !== 'calm') this.empty.set(g.index, this.time + 20); return false; }
      // driven away for good: vanishes as soon as nobody looks
      if (g.leaving && !g.members.some((a) => seen(a.x, a.z, 1))) { this.empty.set(g.index, this.time + 60); return false; }
      return true;
    });
  }

  /** @param {any} h home */
  makeGroup(h, index) {
    const r = rng(h.seed), K = KINDS[h.kind], g = { id: nextId++, kind: h.kind, home: h, index, x: h.x, z: h.z, rnd: r, state: 'calm', t: 0, members: [], look: 0, alarm: 0, leaving: false };
    for (let i = 0; i < h.n; i++) {
      let x = h.x, z = h.z;
      for (let k = 0; k < 14; k++) {
        const a = r() * TAU, d = K.roam * (0.25 + 0.6 * r()), px = h.x + cos(a) * d, pz = h.z + sin(a) * d;
        const gap = h.kind === 'deer' ? 0.95 : h.kind === 'hare' ? 0.6 : h.kind === 'duck' ? 0.75 : 0.34;
        if (h.kind !== 'butterfly' && (!wayClear(this.w, h.x, h.z, px, pz, K.r, h.kind) || g.members.some((m) => near2(m.x, m.z, px, pz) < gap * gap))) continue;
        x = px; z = pz; break;
      }
      const a = {
        kind: h.kind, group: g, x, z, y: 0, yaw: r() * TAU, v: 0, seed: r() * 100, size: 1, skin: 0, mode: 'stand', wait: r() * 3, tx: x, tz: z, delay: 0, dist: 0,
        gait: null, feet: null, pose: null, look: 0,
      };
      if (h.kind === 'deer') { const buck = i === 0 && r() < 0.8, fawn = i === 3; a.sex = buck ? 'stag' : 'hind'; a.skin = buck ? 0 : 1; a.size = buck ? 1.04 : fawn ? 0.62 : 0.86 + r() * 0.07; if (fawn) a.headSize = 1.16; }
      if (h.kind === 'hare') a.size = 0.98 + r() * 0.14;
      if (h.kind === 'bird') { a.skin = r() < 0.22 ? 1 : 0; a.size = 1.06 + r() * 0.12; Object.assign(a, { air: 0, h: 0, peck: 0, flap: 0, flap1: 0, pitch: 0, bank: 0, ox: 0, oz: 0, oy: 0 }); }
      if (h.kind === 'duck') { a.skin = i % 2; a.size = 1.25 + r() * 0.1; Object.assign(a, { dip: 0, dipT: 0 }); }
      if (h.kind === 'butterfly') { a.skin = floor(r() * 4); a.size = 0.9 + r() * 0.35; a.flap = 0; }
      if (this.rigs[h.kind]?.feet.FL) plantFeet(a, this.rigs[h.kind]);
      g.members.push(a);
    }
    if (h.kind === 'bird') g.next = 25 + r() * 60;
    return g;
  }

  // ---------- Groups ----------

  stepGroup(g, dt) {
    const w = this.w, K = KINDS[g.kind];
    g.t += dt;
    g.alarm -= dt;
    if (g.kind === 'butterfly') { for (const a of g.members) this.stepButterfly(a, dt); return; }
    // look around a few times per second
    if (g.alarm <= 0) {
      g.alarm = 0.2;
      const c = centre(g);
      let best = null, bd = Infinity;
      if (K.notice) for (const f of w.figures()) {
        if (near2(f.x, f.z, c.x, c.z) > (K.notice + K.roam + 3) ** 2) continue;
        for (const a of g.members) { const d = near2(a.x, a.z, f.x, f.z); if (d < bd) { bd = d; best = f; } }
      }
      g.threat = best && bd < K.notice * K.notice ? best : null;
      const close = best && bd < K.flee * K.flee;
      const disturbed = w.buildings().some((b) => rectDist(b, g.x, g.z) < BUILDING_QUIET);
      if (g.kind === 'bird') this.birdState(g, close || disturbed, disturbed);
      else if (close || (disturbed && g.state !== 'flee')) { if (g.state !== 'flee' || g.members.every((a) => a.mode !== 'run')) this.flee(g, best ?? middle(w.buildings(), g), disturbed); }
      else if (g.state === 'flee' && g.members.every((a) => a.mode !== 'run')) { g.state = 'alert'; g.t = 0; }
      else if (g.threat && g.state === 'calm') { g.state = 'alert'; g.t = 0; }
      else if (g.state === 'alert' && !g.threat && g.t > 3.5 + (g.home.seed % 30) / 10) { g.state = 'calm'; g.t = 0; }
      // calm again: slowly back home, a few tiles at a time
      else if (g.state === 'calm' && g.t > 9 && near2(g.x, g.z, g.home.x, g.home.z) > 1) this.homeward(g);
    }
    for (const a of g.members) {
      if (g.kind === 'bird') this.stepBird(a, dt); else if (g.kind === 'duck') this.stepDuck(a, dt); else this.stepWalker(a, dt);
    }
  }

  homeward(g) {
    const dx = g.home.x - g.x, dz = g.home.z - g.z, d = hypot(dx, dz), K = KINDS[g.kind];
    g.t = 0;
    for (const turn of [0, 0.5, -0.5, 1, -1]) {
      const s = min(3, d), a = atan2(dx, dz) + turn, x = g.x + sin(a) * s, z = g.z + cos(a) * s;
      if (!wayClear(this.w, g.x, g.z, x, z, K.r, g.kind) || !isQuiet(this.w, x, z, K.notice)) continue;
      g.x = x; g.z = z;
      for (const m of g.members) m.wait = min(m.wait, g.rnd() * 4);
      return;
    }
  }

  /** The whole group runs off; whoever starts later looks more alive. */
  flee(g, from, disturbed) {
    const K = KINDS[g.kind], lead = g.members[0], figs = this.w.figures();
    g.state = 'flee'; g.t = 0; g.leaving = !!disturbed;
    const to = this.escape(lead, from, K, figs);
    if (!to) { g.state = 'alert'; return; }
    g.x = to.x; g.z = to.z;
    g.members.forEach((a, i) => {
      let t = null;
      if (i === 0) t = to; // the leader is off first
      else for (let k = 0; k < 8 && !t; k++) { // close to the leader, on a clear way of its own
        const b = g.rnd() * TAU, d = 0.7 + g.rnd() * 1.3, x = to.x + cos(b) * d, z = to.z + sin(b) * d;
        if (roomAt(this.w, x, z, K.r, g.kind) && wayClear(this.w, a.x, a.z, x, z, K.r, g.kind)) t = { x, z };
      }
      t ??= this.escape(a, from, K, figs);
      if (!t) return;
      a.tx = t.x; a.tz = t.z; a.delay = i === 0 ? 0 : 0.05 + g.rnd() * 0.3; a.mode = 'run';
    });
  }

  /** Best way out: away from the figure, long and clear. */
  escape(a, from, K, figs) {
    const off = atan2(a.x - from.x, a.z - from.z);
    let best = null, score = -Infinity;
    for (let k = 0; k < 20; k++) {
      const dir = off + (k % 2 ? 1 : -1) * Math.ceil(k / 2) * 0.3;
      for (const d of K.run) {
        const x = a.x + sin(dir) * d, z = a.z + cos(dir) * d;
        if (x < 1.5 || z < 1.5 || x > this.w.width - 1.5 || z > this.w.height - 1.5 || !wayClear(this.w, a.x, a.z, x, z, K.r, a.kind)) continue;
        let clear = Infinity;
        for (const f of figs) clear = min(clear, near2(f.x, f.z, x, z));
        let s = d * 0.5 + min(8, Math.sqrt(clear)) - abs(wrap(dir - off)) * 2.2 - abs(wrap(dir - a.yaw)) * 0.3 + sin(a.seed + k * 2.4) * 0.6;
        if (this.w.buildings().some((b) => rectDist(b, x, z) < BUILDING_QUIET)) s -= 5;
        if (s > score) { score = s; best = { x, z }; }
        break; // the longest clear way in this direction is enough
      }
    }
    return best;
  }

  // ---------- Deer and hares ----------

  stepWalker(a, dt) {
    const g = a.group, K = KINDS[a.kind], w = this.w, hare = a.kind === 'hare';
    let want = 0, gait = null, posture = 'stand', look = 0;
    if (a.mode === 'run') {
      if (a.delay > 0) { a.delay -= dt; posture = 'alert'; }
      else {
        const d = hypot(a.tx - a.x, a.tz - a.z);
        gait = 'run'; posture = 'run';
        // hares run in zigzag
        let to = atan2(a.tx - a.x, a.tz - a.z);
        if (hare && d > 1.6) { const z = to + 0.55 * Math.sign(sin(this.time * 5.2 + a.seed)); if (roomAt(w, a.x + sin(z) * 0.7, a.z + cos(z) * 0.7, K.r)) to = z; }
        const e = this.turn(a, to, K.turn[1], dt);
        want = K.speed * a.size ** 0.4 * max(0.15, cos(min(1.5, abs(e)))) * min(1, 0.35 + d * 0.5);
        if (d < 0.3 || (abs(e) > 1.2 && d < 0.8)) { a.mode = 'stand'; a.wait = 2 + g.rnd() * 4; }
      }
    } else if (g.state !== 'calm') {
      posture = 'alert';
      if (a.mode === 'walk') a.mode = 'stand';
      if (g.threat) look = wrap(atan2(g.threat.x - a.x, g.threat.z - a.z) - a.yaw);
      else look = sin(this.time * 0.5 + a.seed) * 0.8;
      a.wait = max(a.wait, 0.5 + (a.seed % 2));
      // turns round to a figure behind it
      if (abs(look) > 1.3) this.turn(a, a.yaw + look, K.turn[0], dt);
    } else if (a.mode === 'walk') {
      const d = hypot(a.tx - a.x, a.tz - a.z), e = this.turn(a, atan2(a.tx - a.x, a.tz - a.z), K.turn[0], dt);
      posture = 'walk';
      if (hare) this.hop(a, d, e, dt);
      want = hare ? (a.hop > 0 ? K.walk : 0) : abs(e) > 0.7 ? 0 : K.walk * a.size ** 0.4 * min(1, 0.4 + d);
      if (d < (hare ? 0.15 : 0.12) || (abs(e) > 1 && d < 0.4)) { a.mode = 'graze'; a.wait = 4 + g.rnd() * 9; }
    } else {
      posture = a.mode === 'graze' ? 'graze' : 'stand';
      if (a.mode === 'stand') look = sin(this.time * 0.37 + a.seed) * 0.7;
      a.wait -= dt;
      if (a.wait <= 0) this.nextIdle(a);
    }
    want *= this.behind(a);
    const acc = K.accel[a.mode === 'run' ? 1 : 0] * dt;
    a.v += max(-acc * 1.6, min(acc, want - a.v));
    if (a.v < 0.02 && want === 0) a.v = 0;
    let step = a.v * dt;
    if (step > 0) {
      const x = a.x + sin(a.yaw) * step, z = a.z + cos(a.yaw) * step;
      if (roomAt(w, x, z, K.r * 0.7, a.kind) || !roomAt(w, a.x, a.z, K.r * 0.7, a.kind)) { a.x = x; a.z = z; }
      else { step = 0; a.v = 0; this.blocked(a); }
      gait ??= 'walk';
    } else if (a.mode !== 'run') gait = null;
    if (a.v === 0) gait = null;
    a.dist = step;
    a.go = min(1, (a.go ?? 0) + (gait ? dt * 6 : -(a.go ?? 0)));
    stepFeet(a, dt, step, gait);
    easePosture(a, dt, posture, max(-1.1, min(1.1, look)));
  }

  /** Share of the speed left while another animal of the group is right in front (nobody runs through anybody). */
  behind(a) {
    if (a.mode !== 'run' && a.mode !== 'walk') return 1;
    const len = a.kind === 'deer' ? 1.15 : 0.4, s = sin(a.yaw), c = cos(a.yaw);
    let k = 1;
    for (const m of a.group.members) {
      if (m === a) continue;
      const dx = m.x - a.x, dz = m.z - a.z, on = dx * s + dz * c, off = abs(dx * c - dz * s);
      if (on > 0 && on < len && off < len * 0.4) k = min(k, m.v > 0.1 ? 0.45 : 0.6);
    }
    return k;
  }

  /** Hares hop once and pause a moment. */
  hop(a, d, e, dt) {
    a.hop = (a.hop ?? 0) - dt;
    if (a.hop < -0.12 - (a.seed % 1) * 0.5 && abs(e) < 0.5) a.hop = d > 0.5 && sin(a.seed + this.time) > 0 ? 0.68 : 0.34;
  }

  /** An obstacle ahead (just built, a corner): somewhere else. */
  blocked(a) {
    const K = KINDS[a.kind];
    if (a.mode === 'run') {
      const t = this.escape(a, { x: a.x + sin(a.yaw), z: a.z + cos(a.yaw) }, K, this.w.figures());
      if (t) { a.tx = t.x; a.tz = t.z; return; }
    }
    a.mode = 'stand'; a.wait = 1 + a.group.rnd() * 2;
  }

  /** Graze, look up, walk a few steps. */
  nextIdle(a) {
    const g = a.group, K = KINDS[a.kind], r = g.rnd, away = near2(a.x, a.z, g.x, g.z) > (K.roam + 0.6) ** 2;
    if (!away && r() < 0.45) {
      a.mode = a.mode === 'graze' ? 'stand' : 'graze';
      a.wait = a.mode === 'graze' ? 5 + r() * 9 : 1.5 + r() * 3;
      return;
    }
    for (let k = 0; k < 10; k++) {
      const b = r() * TAU, d = K.roam * Math.sqrt(r()), x = g.x + cos(b) * d, z = g.z + sin(b) * d, l = hypot(x - a.x, z - a.z);
      if (l < 0.5 || (l > 2.6 && !away) || !roomAt(this.w, x, z, K.r, a.kind) || !wayClear(this.w, a.x, a.z, x, z, K.r, a.kind)) continue;
      const gap = a.kind === 'deer' ? 0.85 : 0.45;
      if (g.members.some((m) => m !== a && (near2(m.x, m.z, x, z) < gap * gap || lineDist(a.x, a.z, x, z, m.x, m.z) < gap * 0.7 || (m.mode === 'walk' && near2(m.tx, m.tz, x, z) < gap * gap)))) continue;
      a.mode = 'walk'; a.tx = x; a.tz = z;
      return;
    }
    a.mode = 'graze'; a.wait = 3 + r() * 5;
  }

  /** Turn towards a direction, at most `rate`. @returns {number} rest of the angle */
  turn(a, to, rate, dt) {
    const e = wrap(to - a.yaw), s = max(-rate * dt, min(rate * dt, e * min(1, dt * 8)));
    a.yaw = wrap(a.yaw + s);
    return e - s;
  }

  // ---------- Pigeons ----------

  birdState(g, alarm, disturbed) {
    if (g.state === 'air') {
      if (disturbed) g.leaving = true;
      return;
    }
    // up when somebody comes – and now and then for a round over the meadow
    if (!alarm && g.t < g.next) { g.state = 'calm'; return; }
    if (g.members.some((a) => a.air > 0)) return;
    g.state = 'air'; g.t = 0; g.leaving = disturbed;
    const c = g.threat ?? { x: g.x + 1, z: g.z };
    g.fly = { x: g.x, z: g.z, y: this.w.ground(g.x, g.z), dir: atan2(g.x - c.x, g.z - c.z), side: g.rnd() < 0.5 ? -1 : 1, v: 1.6, land: null, long: alarm ? 9 + g.rnd() * 5 : 12 + g.rnd() * 6 };
    g.members.forEach((a, i) => { a.delay = i * 0.05 + g.rnd() * 0.16; a.ox = (g.rnd() - 0.5) * 2.4; a.oz = -0.3 - i * 0.34 - g.rnd() * 0.3; a.oy = (g.rnd() - 0.5) * 0.7; a.up = true; a.vx = sin(g.fly.dir); a.vz = cos(g.fly.dir); });
  }

  /** Leading point of the flock: up, round the meadow, down to a quiet place. */
  leadFlight(g, dt) {
    const f = g.fly, w = this.w;
    f.v += (3.1 - f.v) * min(1, dt * 1.5);
    let to = f.dir + f.side * dt * 0.62; // wide circle
    const dx = g.home.x - f.x, dz = g.home.z - f.z, far = hypot(dx, dz);
    if (g.leaving) to = f.dir;
    else if (far > 9) to = f.dir + max(-1, min(1, wrap(atan2(dx, dz) - f.dir))) * dt * 1.1;
    if (f.land) { const e = wrap(atan2(f.land.x - f.x, f.land.z - f.z) - f.dir); to = f.dir + max(-1.7 * dt, min(1.7 * dt, e)); }
    f.dir = wrap(to); f.x += sin(f.dir) * f.v * dt; f.z += cos(f.dir) * f.v * dt;
    let up = 3.9;
    if (f.land) {
      const d = hypot(f.land.x - f.x, f.land.z - f.z);
      up = min(3.9, max(0, d - 0.6) * 0.62); f.v = min(f.v, 0.9 + d * 0.6);
      if (!isQuiet(w, f.land.x, f.land.z, KINDS.bird.notice)) f.land = null;
      else if (d < 0.7) { g.x = f.land.x; g.z = f.land.z; f.down = true; }
    } else if (g.t > f.long && !g.leaving) {
      // land where it is quiet: at home, otherwise on a meadow nearby
      for (let k = 0; k < 6 && !f.land; k++) {
        const b = g.rnd() * TAU, d = k === 0 ? 0 : 2 + g.rnd() * 6, x = g.home.x + cos(b) * d, z = g.home.z + sin(b) * d, l = hypot(x - f.x, z - f.z);
        if (l > 4.5 && abs(wrap(atan2(x - f.x, z - f.z) - f.dir)) < 0.8 && roomAt(w, x, z, 0.7, 'bird') && isQuiet(w, x, z, KINDS.bird.notice + 1.5)) f.land = { x, z };
      }
    }
    // rise in time for a mountain ahead
    let base = -Infinity;
    for (const q of f.land ? [0] : [0, 2.5, 5]) base = max(base, w.ground(max(0, min(w.width, f.x + sin(f.dir) * q)), max(0, min(w.height, f.z + cos(f.dir) * q))));
    f.y += (max(base, w.waterY) + up - f.y) * min(1, dt * (f.land ? 2.2 : 1.1));
  }

  stepBird(a, dt) {
    const g = a.group, w = this.w, t = this.time;
    if (g.state === 'air' && a === g.members[0]) this.leadFlight(g, dt);
    if (g.state === 'air' && g.fly.down && g.members.every((m) => m.air === 0)) { g.state = 'calm'; g.t = 0; g.next = 40 + g.rnd() * 70; }
    if (g.state === 'air' && a.up) {
      if (a.delay > 0) { a.delay -= dt; a.peck += (0 - a.peck) * min(1, dt * 12); return; }
      const f = g.fly, s = sin(f.dir), c = cos(f.dir);
      if (a.air === 0) { a.air = 0.03; a.h = 0; a.y = w.ground(a.x, a.z); }
      if (f.down) { a.gx ??= g.x + (g.rnd() - 0.5) * 1.5; a.gz ??= g.z + (g.rnd() - 0.5) * 1.5; if (!roomAt(w, a.gx, a.gz, 0.1, 'bird')) { a.gx = g.x; a.gz = g.z; } }
      const px = f.down ? a.gx : f.x + c * a.ox + s * a.oz, pz = f.down ? a.gz : f.z - s * a.ox + c * a.oz;
      const floor0 = w.ground(max(0, min(w.width, a.x)), max(0, min(w.height, a.z)));
      const py = f.down ? floor0 : f.y + a.oy * min(1, max(0, f.y - floor0 - 0.5));
      a.air = min(1, a.air + dt * 3);
      // steer towards the own place in the flock
      const dx = px - a.x, dz = pz - a.z, d = hypot(dx, dz), v = min(f.down ? 1.9 : 4.2, d * 2.4) + (f.down ? 0.15 : 0.6), k = min(1, dt * 3.2);
      a.vx += ((dx / max(d, 1e-3)) * v - a.vx) * k; a.vz += ((dz / max(d, 1e-3)) * v - a.vz) * k;
      a.x += a.vx * dt; a.z += a.vz * dt;
      const vy = max(-1.5, min(2.4, (py - a.y) * 2.6)); a.y += vy * dt;
      if (a.y < floor0) a.y = floor0;
      const sp = hypot(a.vx, a.vz), e = sp > 0.25 ? wrap(atan2(a.vx, a.vz) - a.yaw) : 0;
      a.yaw = wrap(a.yaw + e * min(1, dt * 7)); a.bank += (max(-0.6, min(0.6, -e * 1.4)) - a.bank) * min(1, dt * 5);
      const climb = max(-1, min(1, vy / 2)), brake = f.down || (f.land && f.y - floor0 < 1.2) ? 1 : 0;
      a.pitch += (-0.12 - climb * 0.35 - brake * 0.45 - a.pitch) * min(1, dt * 5);
      // beat, now and then glide
      const glide = !brake && climb < 0.25 && sin(t * 1.1 + a.seed) > 0.35 ? 1 : 0;
      a.beat = (a.beat ?? 0) + dt * TAU * (4.6 + climb * 1.6 + brake * 1.2 + (a.seed % 1) * 0.6);
      a.amp = (a.amp ?? 1) + ((glide ? 0.08 : 1) - (a.amp ?? 1)) * min(1, dt * 7);
      a.flap = 0.22 + sin(a.beat) * 0.85 * a.amp; a.flap1 = 0.05 + sin(a.beat - 0.9) * 0.55 * a.amp;
      if (f.down && d < 0.16 && a.y - floor0 < 0.05) { a.air = 0; a.up = false; a.h = 0; a.bank = 0; a.tx = a.x; a.tz = a.z; a.wait = g.rnd() * 2; a.gx = a.gz = undefined; a.v = 0; }
      return;
    }
    // on the ground: a few steps, peck, look
    a.y = w.ground(a.x, a.z);
    const K = KINDS.bird, d = hypot(a.tx - a.x, a.tz - a.z);
    if (a.mode === 'walk' && d > 0.04) {
      const e = this.turn(a, atan2(a.tx - a.x, a.tz - a.z), K.turn[0], dt), v = abs(e) > 0.8 ? 0 : K.walk * dt, x = a.x + sin(a.yaw) * v, z = a.z + cos(a.yaw) * v;
      if (roomAt(w, x, z, 0.08, 'bird')) { a.x = x; a.z = z; } else a.mode = 'stand';
      a.peck += (0.1 - a.peck) * min(1, dt * 9); a.bobbing = 0.22 * sin(t * 17 + a.seed);
      if (abs(e) > 1 && d < 0.12) a.mode = 'stand';
      return;
    }
    a.bobbing = 0;
    if (a.mode === 'walk') { a.mode = 'stand'; a.wait = 1 + g.rnd() * 3.5; a.pecks = g.rnd() < 0.75; }
    const down = a.pecks && a.wait > 0.35 && sin(t * 9 + a.seed) > -0.25 ? 1 : 0;
    a.peck += (down - a.peck) * min(1, dt * 16); a.look = down ? 0 : sin(t * 1.3 + a.seed) * 0.7;
    a.wait -= dt;
    if (a.wait <= 0) {
      const b = g.rnd() * TAU, q = K.roam * Math.sqrt(g.rnd()), x = g.x + cos(b) * q, z = g.z + sin(b) * q;
      if (near2(a.x, a.z, x, z) < 1.4 && roomAt(w, x, z, 0.1, 'bird') && !g.members.some((m) => m !== a && near2(m.tx, m.tz, x, z) < 0.07)) { a.mode = 'walk'; a.tx = x; a.tz = z; } else a.wait = 0.6;
    }
  }

  // ---------- Ducks ----------

  stepDuck(a, dt) {
    const g = a.group, K = KINDS.duck, w = this.w;
    a.y = w.waterY;
    const d = hypot(a.tx - a.x, a.tz - a.z);
    let want = 0;
    if (a.mode === 'run' || a.mode === 'walk') {
      const run = a.mode === 'run';
      if (a.delay > 0) a.delay -= dt;
      else {
        const e = this.turn(a, atan2(a.tx - a.x, a.tz - a.z), K.turn[run ? 1 : 0], dt);
        want = (run ? K.speed : K.walk) * max(0.25, cos(min(1.4, abs(e)))) * min(1, 0.3 + d);
        if (d < 0.25) { a.mode = 'stand'; a.wait = 2 + g.rnd() * 6; }
      }
      a.dip += (0 - a.dip) * min(1, dt * 5); a.look = 0;
    } else {
      a.wait -= dt;
      // dabble: head under water, tail in the air
      if (a.dipT > 0) a.dipT -= dt; else if (g.state === 'calm' && a.v < 0.05 && g.rnd() < dt * 0.16) a.dipT = 1.6 + g.rnd() * 1.8;
      a.dip += ((a.dipT > 0 && g.state === 'calm' ? 1 : 0) - a.dip) * min(1, dt * 3.6);
      a.look = g.threat ? max(-1.2, min(1.2, wrap(atan2(g.threat.x - a.x, g.threat.z - a.z) - a.yaw))) : sin(this.time * 0.6 + a.seed) * 0.6;
      if (a.wait <= 0 && a.dip < 0.05) for (let k = 0; k < 8; k++) {
        const b = g.rnd() * TAU, q = K.roam * Math.sqrt(g.rnd()), x = g.x + cos(b) * q, z = g.z + sin(b) * q;
        if (near2(a.x, a.z, x, z) < 0.2 || !wayClear(w, a.x, a.z, x, z, K.r, 'duck') || g.members.some((m) => m !== a && (near2(m.tx, m.tz, x, z) < 0.45 || near2(m.x, m.z, x, z) < 0.45 || lineDist(a.x, a.z, x, z, m.x, m.z) < 0.4))) continue;
        a.mode = 'walk'; a.tx = x; a.tz = z; a.dipT = 0; break;
      }
    }
    a.v += max(-K.accel[1] * dt, min(K.accel[a.mode === 'run' ? 1 : 0] * dt, want - a.v));
    const x = a.x + sin(a.yaw) * a.v * dt, z = a.z + cos(a.yaw) * a.v * dt;
    if (roomAt(w, x, z, K.r * 0.7, 'duck')) { a.x = x; a.z = z; } else { a.v = 0; if (a.mode !== 'stand') { a.mode = 'stand'; a.wait = 0.5; } }
  }

  // ---------- Butterflies ----------

  stepButterfly(a, dt) {
    const g = a.group, t = this.time * 0.55 + a.seed, R = KINDS.butterfly.roam;
    // wandering curve around the flowers, rests now and then
    const sit = sin(this.time * 0.23 + a.seed * 3) > 0.8;
    a.rest = (a.rest ?? 0) + ((sit ? 1 : 0) - (a.rest ?? 0)) * min(1, dt * 1.6);
    a.u = (a.u ?? t) + dt * 0.55 * (1 - a.rest);
    const u = a.u, x = g.x + R * (0.62 * sin(u * 0.9 + a.seed) + 0.38 * sin(u * 2.3 + a.seed * 2)), z = g.z + R * (0.62 * cos(u * 0.7 + a.seed * 3) + 0.38 * sin(u * 1.9 + a.seed));
    const dx = x - a.x, dz = z - a.z;
    if (hypot(dx, dz) > 1e-4) a.yaw = wrap(a.yaw + wrap(atan2(dx, dz) - a.yaw) * min(1, dt * 5));
    a.x = x; a.z = z;
    a.y = this.w.ground(x, z) + 0.17 + (1 - a.rest) * (0.3 + 0.13 * sin(u * 5.1) + 0.07 * sin(this.time * 9 + a.seed));
    a.beat = (a.beat ?? 0) + dt * (a.rest > 0.6 ? 2.4 : 30); a.flap = 0.55 + sin(a.beat) * 0.85;
  }
}

/** Centre of a group (birds in the air: the flock). */
export function centre(g) {
  let x = 0, z = 0;
  for (const a of g.members) { x += a.x; z += a.z; }
  return { x: x / g.members.length, z: z / g.members.length };
}
/** Middle of the building closest to a group. */
function middle(list, g) {
  let best = { x: g.x + 1, z: g.z }, d = Infinity;
  for (const b of list) { const q = rectDist(b, g.x, g.z); if (q < d) { d = q; best = { x: b.x + b.w / 2, z: b.z + b.h / 2 }; } }
  return best;
}
/** Distance of p to the line a–b. */
function lineDist(ax, az, bx, bz, px, pz) {
  const dx = bx - ax, dz = bz - az, t = max(0, min(1, ((px - ax) * dx + (pz - az) * dz) / max(1e-9, dx * dx + dz * dz)));
  return hypot(px - ax - dx * t, pz - az - dz * t);
}
