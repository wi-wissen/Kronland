// Fire, smoke, steam, sparks and glow at fixed places of a building (src/render/buildingData/<model>.effects.json). The model only
// has embers and logs; flames come from the particle system (effects.js). Rendering only.

import { ownModelName } from './assets.js';
import { EFFECTS } from './buildingData.js';
import { placeSpot, workSpots } from './workSpots.js';
import { strikeIn, strikePhase } from '../audio/workbeat.js';

/**
 * @typedef {object} EffectPlace
 * @property {'fire'|'smoke'|'steam'|'sparks'|'glow'} kind
 * @property {number} x @property {number} y @property {number} z tiles from the centre of the footprint, y above its ground
 * @property {number} [size] tiles
 * @property {'work'} [when] only while somebody works in the building
 */
export const EFFECT_KINDS = ['fire', 'smoke', 'steam', 'sparks', 'glow'];

const NONE = [];
/** @returns {EffectPlace[]} */
export const buildingEffects = (type, level) => EFFECTS[ownModelName(type, level)] ?? NONE;

/** Emissions per second at full density. */
const RATE = { fire: 26, smoke: 2.2, steam: 3, glow: 5, sparks: 1.2 };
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

/**
 * One frame of all effects of a building in sight.
 * @param {import('./effects.js').Effects} fx
 * @param {{ type: string, level: number }} b @param {{x:number,y:number,z:number}} at centre on the ground @param {number} rot
 * @param {{ dt: number, work: boolean, far?: boolean, low?: boolean, beat: (spot: number) => ({t:number,period:number,anim:string}|null) }} o
 *   dt 0 while paused; far: only smoke; low: graphics level without glow; beat: animation of the figure at a work place
 */
export function runEffects(fx, b, at, rot, o) {
  if (!(o.dt > 0)) return;
  for (const e of buildingEffects(b.type, b.level)) {
    if (e.when === 'work' && !o.work) continue;
    if (o.far && e.kind !== 'smoke') continue;
    if (o.low && e.kind === 'glow') continue;
    let n;
    const i = e.kind === 'sparks' ? strikerOf(e, workSpots(b.type, b.level)) : -1;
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
      else if (e.kind === 'glow') fx.glow(p.x, p.y, p.z, s);
      else fx.strikeSparks(p.x, p.y, p.z);
    }
  }
}
