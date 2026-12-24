// Moving parts of building models (windmill sails, water wheels, weather vanes): every part is a node of its own, its glTF
// `extras` say how it moves. The renderer moves them (Renderer.syncBuilding).

import * as THREE from 'three';
import { setWave } from './wave.js';

const v = new THREE.Vector3();

/**
 * What a node of a model may carry in its glTF `extras` (docs/MODELLE.md): `turn` {axis, speed} keeps turning, `swing`
 * {axis, angle, speed} goes to and fro, `wave` {dir, amount} is cloth (vertex shader, wave.js). With `when: 'work'`
 * a part only moves while somebody works in the building; it starts and stops softly.
 */
const EASE_S = 0.6; // seconds from standstill to full motion

/** Share of the full motion (0…1) after `dt` seconds. */
export const easeOn = (on, active, dt) => (active ? Math.min(1, on + dt / EASE_S) : Math.max(0, on - dt / EASE_S));

/**
 * Moves the parts of one building.
 * @param {THREE.Object3D[]} parts from findParts
 * @param {{ time: number, dt?: number, work?: boolean, seed?: number, places?: Map<string, boolean>|null }} o animation time and step in seconds (0 while paused),
 *   is the building at work, seed: swinging parts of several buildings do not run in step; places: tools of a work place
 *   (Renderer.busyParts), they only move while somebody stands there
 */
export function moveParts(parts, { time, dt = 0, work = false, seed = 0, places = null }) {
  for (const g of parts) {
    const u = g.userData, def = u.turn ?? u.swing ?? u.wave;
    let on = 1, t = time;
    if (def.when === 'work') {
      const active = places?.get(g.name) ?? work;
      // own clock that only runs while working: no jump when the work starts
      const st = (u.motion ??= { on: active ? 1 : 0, t: 0 });
      on = st.on = easeOn(st.on, active, dt);
      t = st.t += dt * on;
    }
    if (u.wave) { if (def.when === 'work') setWave(g, on); continue; }
    const angle = u.turn ? t * def.speed : def.angle * on * Math.sin(t * def.speed + (seed % 7));
    g.quaternion.setFromAxisAngle(v.copy(def.axis).normalize(), angle);
  }
}

/** Moving nodes below an object (nodes with extras, procedural placeholders). @param {THREE.Object3D} root */
export function findParts(root) {
  const out = [];
  root.traverse((o) => { if (o.userData.turn || o.userData.swing || o.userData.wave) out.push(o); });
  return out;
}
