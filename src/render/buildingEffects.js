// Fire, smoke, steam, sparks and glow at fixed places of a building (src/render/buildingData/<model>.effects.json). The model only
// has embers and logs; flames come from the particle system (effects.js). Rendering only.

import * as THREE from 'three';
import { ownModelName } from './assets.js';
import { EFFECTS } from './buildingData.js';
import { placeSpot, workSpots } from './workSpots.js';
import { strikeIn, strikePhase } from '../audio/workbeat.js';

/**
 * @typedef {object} EffectPlace
 * @property {'fire'|'smoke'|'steam'|'sparks'|'glow'|'water'} kind
 * @property {number} x @property {number} y @property {number} z tiles from the centre of the footprint, y above its ground
 * @property {number} [size] tiles
 * @property {'work'} [when] only while somebody works in the building
 * @property {string} [color] glow only: colour of the light (default: warm orange)
 * @property {number[]} [dir] water only: direction in which the jet leaves
 * @property {number[]} [to] water only: where the jet hits the water below (tiles like x, y, z)
 */
export const EFFECT_KINDS = ['fire', 'smoke', 'steam', 'sparks', 'glow', 'water'];

const NONE = [];
/** @returns {EffectPlace[]} */
export const buildingEffects = (type, level) => modelEffects(ownModelName(type, level));
/** Places of a model that is no building type of its own (campfire, ruins). @returns {EffectPlace[]} */
export const modelEffects = (name) => EFFECTS[name] ?? NONE;

/** Emissions per second at full density. */
const RATE = { fire: 26, smoke: 2.2, steam: 3, glow: 5, sparks: 1.2, water: 55 };
/** Distance (tiles) within which a place of work belongs to a spark place. */
const REACH = 0.8;

/** Index of the work place whose tool strikes at this spark place, or -1 (sparks without a figure: casting). */
export function strikerOf(p, spots) {
  let best = -1, d = REACH * REACH;
  spots.forEach((s, i) => { const q = (s.x - p.x) ** 2 + (s.z - p.z) ** 2; if (s.clip !== 'idle' && q < d) { d = q; best = i; } });
  return best;
}

/** How often something with `rate` per second happens in this frame (random rounding). */
export const times = (rate, dt, rnd = Math.random()) => Math.floor(rate * dt + rnd);

/** Fall of the water (tiles per second²): a tile is about 2.3 m. */
export const GRAVITY = 4.3;
/**
 * Throw of a water jet that leaves (x, y, z) in direction `dir` and comes down at `to`.
 * @param {EffectPlace} e @returns {{ vx: number, vy: number, vz: number, t: number }} speed at the spout, seconds in the air
 */
export function jetOf(e) {
  const dx = e.to[0] - e.x, dy = e.to[1] - e.y, dz = e.to[2] - e.z;
  const rise = e.dir[1] / Math.max(1e-3, Math.hypot(e.dir[0], e.dir[2])) * Math.hypot(dx, dz);
  const t = Math.sqrt(Math.max(1e-3, (2 * (rise - dy)) / GRAVITY));
  return { vx: dx / t, vy: rise / t, vz: dz / t, t };
}
const color = new THREE.Color();

/**
 * One frame of all effects of a building in sight.
 * @param {import('./effects.js').Effects} fx
 * @param {{ type: string, level: number }} b @param {{x:number,y:number,z:number}} at centre on the ground @param {number} rot
 * @param {{ dt: number, work: boolean, far?: boolean, low?: boolean, beat: (spot: number) => ({t:number,period:number,anim:string}|null) }} o
 *   dt 0 while paused; far: only smoke; low: graphics level without glow; beat: animation of the figure at a work place
 */
export const runEffects = (fx, b, at, rot, o) => emitEffects(fx, buildingEffects(b.type, b.level), workSpots(b.type, b.level), at, rot, o);

/**
 * The same for any list of places (campfire, ruins: `spots` empty).
 * @param {EffectPlace[]} list @param {import('./workSpots.js').WorkSpot[]} spots
 */
export function emitEffects(fx, list, spots, at, rot, o) {
  if (!(o.dt > 0)) return;
  for (const e of list) {
    if (e.when === 'work' && !o.work) continue;
    if (o.far && e.kind !== 'smoke') continue;
    if (o.low && e.kind === 'glow') continue;
    let n;
    const i = e.kind === 'sparks' ? strikerOf(e, spots) : -1;
    if (i >= 0) {
      const w = o.beat(i);
      n = w && strikeIn(w.t - o.dt, w.t, w.period, strikePhase(w.anim)) ? 1 : 0;
    } else n = times(RATE[e.kind] * fx.density, o.dt);
    if (!n) continue;
    const p = placeSpot({ x: e.x, y: e.y, z: e.z, yaw: 0 }, at, rot), s = e.size ?? 0.25;
    for (let k = 0; k < n; k++) {
      if (e.kind === 'fire') fx.hearth(p.x, p.y, p.z, s);
      else if (e.kind === 'smoke') fx.smokePuff(p.x, p.y, p.z, 0, s);
      else if (e.kind === 'steam') fx.steam(p.x, p.y, p.z, s);
      else if (e.kind === 'glow') fx.glow(p.x, p.y, p.z, s, e.color && color.set(e.color).getHex());
      else if (e.kind === 'water') { const j = jetOf(e), c = Math.cos(rot), q = Math.sin(rot); fx.water(p.x, p.y, p.z, { ...j, vx: j.vx * c + j.vz * q, vz: j.vz * c - j.vx * q }, s, GRAVITY, ((k + Math.random()) / n) * o.dt); }
      else fx.strikeSparks(p.x, p.y, p.z);
    }
  }
}
