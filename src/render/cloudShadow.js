// Shadows of clouds that drift over the land. They dim the sun in the one place where every lit material takes its light
// (shader chunk lights_fragment_begin), so ground, grass, trees, houses, figures and water get exactly the same shadow.
// The place in the world follows from the view position; no texture, no varying, no draw call.

import * as THREE from 'three';
import { windVelocity } from './wind.js';

/**
 * Shared by all lit materials: way of the clouds (x, z in tiles), share of the sun they take (0: off), unused.
 * A plain typed array: three.js clones vectors per material but passes this on as it is.
 */
export const cloud = new Float32Array(4);

/** Share of the sun taken in the middle of a shadow. In winter none: ice must not change (docs/SPIELREGELN.md). */
export const CLOUDS = { summer: 0.5, rain: 0.85, winter: 0 };
/** Clouds go where the wind goes; seen from here they cross the land at this share of its speed. */
export const CLOUD_SPEED = 0.34;

/** Waves per tile. The pattern repeats after 100 turns of both: there the way starts over unseen and stays small enough for floats. */
const FREQ = { x: 0.105, z: 0.118 };
export const REPEAT = { x: (200 * Math.PI) / FREQ.x, z: (200 * Math.PI) / FREQ.z };

const PARS = `
uniform vec4 kCloud;
float kCloudSun() {
  if (kCloud.z <= 0.0) return 1.0;
  // view space → world: the view matrix only turns and shifts
  vec2 p = ((-vViewPosition) * mat3(viewMatrix) + cameraPosition).xz + kCloud.xy;
  vec2 q = p * vec2(${FREQ.x}, ${FREQ.z});
  q += 1.15 * sin(q.yx * 0.83 + vec2(1.3, 4.1));
  float n = sin(q.x) * sin(q.y + 0.6) + 0.3 * sin(q.x * 2.3 - q.y * 1.7);
  return 1.0 - kCloud.z * smoothstep(0.0, 0.55, n);
}`;
const SUN = 'getDirectionalLightInfo( directionalLight, directLight );';

/** Put the shadows into the chunks of three.js, once, before any material is compiled. @returns {boolean} found the place */
export function installClouds(chunks = THREE.ShaderChunk, lib = THREE.ShaderLib) {
  if (chunks.lights_fragment_begin.includes('kCloudSun')) return true;
  if (!chunks.lights_fragment_begin.includes(SUN)) return false;
  // in front of the code of main(), where the varying is known
  for (const k of ['lambert', 'phong', 'physical', 'standard', 'toon']) {
    const s = lib[k];
    s.fragmentShader = s.fragmentShader.replace('void main() {', `${PARS}\nvoid main() {`);
    s.uniforms.kCloud = { value: cloud };
  }
  chunks.lights_fragment_begin = chunks.lights_fragment_begin.replace(SUN, `${SUN}\n\t\tdirectLight.color *= kCloudSun();`);
  return true;
}
installClouds();

/** @param {string} weather @param {{ tier: string }} quality */
export function setClouds(weather, quality) { cloud[2] = quality.tier === 'low' ? 0 : CLOUDS[weather] ?? CLOUDS.summer; }

/** Way so far (tiles), kept apart from the uniform: that one only holds floats. */
const way = { x: 0, z: 0 };
/** One frame; step by step, so that a turning wind bends the way instead of throwing the clouds about. @param {number} dt seconds of the running world */
export function moveClouds(dt) {
  const v = windVelocity(CLOUD_SPEED);
  for (const k of ['x', 'z']) way[k] = (way[k] + v[k] * dt) % REPEAT[k];
  cloud[0] = -way.x; cloud[1] = -way.z;
}
