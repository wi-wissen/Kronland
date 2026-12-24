// Doors in the picture (rendering only, places from src/sim/data/doors.js): the worn path runs on from the tile in front
// of a door to the doorstep, and workers walk these last steps instead of vanishing outside on the lawn.

import { doorOf } from '../sim/data/doors.js';
import { doorTile } from '../sim/systems/doors.js';
import { UNIT } from '../sim/fixed.js';
import { WORKER } from '../sim/data/professions.js';

/**
 * Doorstep of a building in world tiles, or null.
 * @param {{type:string, level:number, x:number, y:number, w:number, h:number}} b @returns {{x:number, z:number}|null}
 */
export function doorstep(b) {
  const d = doorOf(b.type, b.level);
  if (!d) return null;
  const along = d[1] / UNIT, depth = d[2] / UNIT;
  return d[0] === 'e' ? { x: b.x + b.w - depth, z: b.y + Math.min(b.h, along) } : { x: b.x + Math.min(b.w, along), z: b.y + b.h - depth };
}

/** A door between two tile centres is shared by both columns; each gets a little more than its share (soft thresholds). */
const SHARE = 1.6;

/**
 * Track strengths with the paths to the doors: the strength of the tile in front of a door goes on inside the plot up to
 * the doorstep, across two tiles where the door does not sit in the middle of one. Never invents wear: no steps in front
 * of the door, no path.
 * @param {Uint8Array} tracks @param {Uint8Array} out same size, filled here @param {Iterable<any>} entities
 * @param {any} map @returns {Uint8Array} out
 */
export function tracksToDoors(tracks, out, entities, map) {
  out.set(tracks);
  for (const b of entities) {
    if (b.kind !== 'building' || !b.done) continue;
    const d = doorOf(b.type, b.level), k = d ? doorTile(map, b) : -1;
    if (k < 0 || !tracks[k]) continue;
    const east = d[0] === 'e', depth = d[2] / UNIT, n = east ? b.h : b.w;
    const along = Math.max(0, Math.min(n - 1, d[1] / UNIT - 0.5)), a0 = Math.floor(along), f = along - a0;
    for (let r = 0; r < depth; r++) {
      const reach = Math.min(1, depth - r);
      for (const [a, share] of [[a0, 1 - f], [a0 + 1, f]]) {
        if (!share || a >= n) continue;
        const x = east ? b.x + b.w - 1 - r : b.x + a, y = east ? b.y + a : b.y + b.h - 1 - r;
        if (x < b.x || y < b.y) continue;
        const i = y * map.width + x;
        out[i] = Math.max(out[i], Math.round(tracks[k] * reach * Math.min(1, share * SHARE)));
      }
    }
  }
  return out;
}

/** Walking speed of the last steps in tiles per simulated second (as in the simulation, without techs). */
export const SPEED = WORKER.speed * 10 / UNIT;

/**
 * Last and first steps between the tile in front of the door and the doorstep (and on to the work place). The simulation
 * switches a worker from outside to inside at once; the picture catches up.
 */
export class DoorWalks {
  constructor() {
    /** @type {Map<number, { inside: boolean, walk: null|{ from: {x:number,z:number}, to: {x:number,z:number}[], t: number, out: boolean }, spot: any }>} */
    this.state = new Map();
  }

  /**
   * Position of a worker while walking through the door, or null (then draw as usual).
   * @param {number} id @param {boolean} inside inside according to the simulation @param {{x:number,z:number}} at position
   *   in the simulation (tiles, with offset) @param {() => ({x:number,z:number}|null)} step doorstep of the building
   * @param {{x:number,z:number}|null} spot work place in the plot @param {number} dt simulated seconds
   * @returns {{x:number, z:number, yaw:number, inside:boolean}|null}
   */
  update(id, inside, at, step, spot, dt) {
    let s = this.state.get(id);
    if (!s) { this.state.set(id, s = { inside, walk: null, spot }); return null; }
    if (s.inside !== inside) {
      s.inside = inside;
      const door = step();
      if (!door) s.walk = null;
      else if (inside) s.walk = { from: { x: at.x, z: at.z }, to: spot ? [door, spot] : [door], t: 0, out: false };
      else { const p = s.spot ?? door; s.walk = { from: { x: p.x - at.x, z: p.z - at.z }, to: [], t: 0, out: true }; }
    }
    s.spot = inside ? spot : null;
    const w = s.walk;
    if (!w) return null;
    w.t += dt;
    if (w.out) {
      // The figure already walks away in the simulation: the lead over the picture melts at half its speed
      const len = Math.hypot(w.from.x, w.from.z), left = len - w.t * SPEED / 2;
      if (left <= 0) { s.walk = null; return null; }
      return { x: at.x + w.from.x * left / len, z: at.z + w.from.z * left / len, yaw: Math.atan2(-w.from.x, -w.from.z), inside: false };
    }
    let rest = w.t * SPEED, a = w.from;
    for (const b of w.to) {
      const len = Math.hypot(b.x - a.x, b.z - a.z);
      if (rest < len) { const f = rest / len; return { x: a.x + (b.x - a.x) * f, z: a.z + (b.z - a.z) * f, yaw: Math.atan2(b.x - a.x, b.z - a.z), inside: true }; }
      rest -= len; a = b;
    }
    s.walk = null;
    return null;
  }

  /** Forget figures that are gone. @param {(id: number) => boolean} exists */
  prune(exists) { for (const id of this.state.keys()) if (!exists(id)) this.state.delete(id); }
}
