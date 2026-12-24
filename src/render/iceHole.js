// Hole in the ice around a figure that has broken through (npc(…, in_water=True), mission 6): dark water with a ragged
// edge, lifted plates and splinters around it. The figure itself stands lower (SUNK) and is covered by the water.
import * as THREE from 'three';
import { patchFogTree } from './fog.js';

/** How far the figure stands below the surface (tiles). */
export const SUNK = 0.4;
const N = 11, R = 0.52;

/** Deterministic value 0..1 per corner: the hole looks the same in every frame and after loading. */
const rnd = (i) => { const s = (i * 7919 + 1231) % 997; return s / 997; };

/** Corner of the hole: radius varies, so that it is no circle. @param {number} i */
export function holeCorner(i) {
  const a = ((i % N) / N) * Math.PI * 2, r = R * (0.82 + 0.36 * rnd(i % N));
  return { x: Math.cos(a) * r, z: Math.sin(a) * r, a };
}

/** @returns {THREE.Group} origin on the surface of the ice */
export function iceHole() {
  const g = new THREE.Group(), pos = [], idx = [];
  pos.push(0, 0, 0);
  for (let i = 0; i < N; i++) { const c = holeCorner(i); pos.push(c.x, 0, c.z); idx.push(0, 1 + ((i + 1) % N), 1 + i); }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.setIndex(idx); geo.computeVertexNormals();
  const water = new THREE.Mesh(geo, new THREE.MeshLambertMaterial({ color: 0x0f3346 }));
  water.position.y = 0.015; water.receiveShadow = true; g.add(water);
  // Plates along the edge: tilted up, as if pushed up from below
  const ice = new THREE.MeshLambertMaterial({ color: 0xcfe6f0, flatShading: true });
  for (let i = 0; i < N; i++) {
    const c = holeCorner(i), w = 0.2 + 0.14 * rnd(i + 20);
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, 0.045, 0.13 + 0.1 * rnd(i + 40)), ice);
    m.position.set(c.x * 1.1, 0.04 + 0.04 * rnd(i + 60), c.z * 1.1);
    m.rotation.set(0.35 * (rnd(i + 80) - 0.5), Math.PI / 2 - c.a + 0.8 * (rnd(i + 100) - 0.5), 0.5 * (rnd(i + 120) - 0.3));
    m.castShadow = m.receiveShadow = true; g.add(m);
  }
  patchFogTree(g);
  g.name = 'iceHole';
  return g;
}
