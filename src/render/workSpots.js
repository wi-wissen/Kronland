// Work places at buildings: workers who are working inside are drawn at fixed places of their building (at the anvil,
// at the fire) instead of disappearing. Rendering only – the simulation knows nothing about it.
//
// The places come from src/render/buildingData/<model>.spots.json, one file per model (level), most important place first:
//   x, z  tiles from the centre of the footprint (building not rotated), y above its ground
//   yaw   facing direction (0 = +z, towards the viewer), clip = animation key (characters.js), what = note only
//   drives  moving part(s) of the model that the figure works from here (crank, frame saw): still while nobody is there
// Clips with a tool that the building brings itself (anvil) have their own key: 'forge' is 'hammer' without the
// anvil of the figure (manifest `clipHide`). Such a place is only for figures that have the clip: the others would strike
// next to the anvil. They take the remaining places.

import { ownModelName } from './assets.js';
import { SPOTS } from './buildingData.js';

/** @typedef {{ x: number, z: number, y: number, yaw: number, clip: string, drives?: string|string[] }} WorkSpot */

const NONE = [];
/** Work places of a building at a level (empty: workers stay invisible inside). @returns {WorkSpot[]} */
export const workSpots = (type, level) => SPOTS[ownModelName(type, level)] ?? NONE;

/** Is this worker really working in building `b` right now (not eating, sleeping, fetching, on the way)? */
export const worksIn = (w, b) => !!w && !!b && w.kind === 'worker' && !!w.inside && w.state === 'working' && w.workplace === b.id && !!b.done;

/**
 * World position of a place: rotated with the building around its centre.
 * @param {WorkSpot} s @param {{x:number,y:number,z:number}} at centre of the building on the ground @param {number} [rot] its rotation around y
 */
export function placeSpot(s, at, rot = 0) {
  const c = Math.cos(rot), n = Math.sin(rot);
  return { x: at.x + s.x * c + s.z * n, y: at.y + s.y, z: at.z - s.x * n + s.z * c, yaw: s.yaw + rot };
}

/**
 * Who stands where. A worker keeps the place as long as the work lasts; a new one takes the first free place. With more
 * workers than places the others get none (they stay inside, invisible) until one becomes free.
 */
export class WorkPlaces {
  constructor() {
    /** @type {Map<number, { level: number, who: number[] }>} building → worker id per place (0 = free) */
    this.held = new Map();
  }

  /**
   * Place of worker `w` in building `b`, or null.
   * @param {any} w @param {any} b @param {(id: number) => any} get entity by id
   * @param {(s: WorkSpot) => boolean} [can] can this figure do the work of the place? (asked once, when taking it)
   * @returns {WorkSpot|null}
   */
  spotFor(w, b, get, can = () => true) {
    if (!worksIn(w, b)) return null;
    const spots = workSpots(b.type, b.level);
    if (!spots.length) return null;
    let h = this.held.get(b.id);
    if (!h || h.level !== b.level) this.held.set(b.id, h = { level: b.level, who: spots.map(() => 0) });
    let i = h.who.indexOf(w.id);
    if (i < 0) {
      i = h.who.findIndex((id, k) => (!id || !worksIn(get(id), b)) && can(spots[k]));
      if (i < 0) return null;
      h.who[i] = w.id;
    }
    return spots[i];
  }

  /** Forget buildings that are gone. @param {(id: number) => boolean} exists */
  prune(exists) { for (const id of this.held.keys()) if (!exists(id)) this.held.delete(id); }
}
