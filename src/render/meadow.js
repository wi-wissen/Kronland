// The meadow, shared by ground (terrain.js) and plants (nature.js, Renderer.buildScatter): the colour tones of the grass as
// one shader function, so that blades take on exactly the green they grow out of, and the patches in which tufts, clover and
// flowers stand. Rendering only; the patch functions are pure (tests/render/meadow.test.js).

import { valueNoise } from './treeModels.js';

/** Colour of the grass before the tone (linear), middle of the ground texture as the terrain shader grades it. */
export const GRASS_BASE = [0.149, 0.29, 0.068];

/**
 * GLSL: tone of the grass at a place from the noise texture (textures.js makeMacro) – two large tones, cool and lush against
 * sunny and dry, with a brushed border, plus straw-coloured dabs. kSun returns the share of the sunny tone.
 */
export const GRASS_TONE_GLSL = /* glsl */`
vec4 kMacro0(sampler2D t, vec2 p) { return texture2D(t, p * 0.012); }
vec4 kMacro1(sampler2D t, vec2 p) { return texture2D(t, p * 0.061 + 0.37); }
vec4 kMacro2(sampler2D t, vec2 p) { return texture2D(t, p * 0.21 + 0.11); }
vec3 kGrassTone(vec4 n0, vec4 n1, vec4 n2, out float kSun) {
  kSun = smoothstep(0.36, 0.64, n0.b * 0.4 + n1.g * 0.45 + n2.r * 0.3 - 0.075);
  float straw = smoothstep(0.6, 0.82, n2.b * 0.55 + n1.r * 0.45) * (0.35 + 0.65 * kSun);
  vec3 tone = mix(vec3(0.76, 0.8, 0.72), vec3(1.36, 1.04, 0.76), kSun);
  return mix(tone, vec3(1.85, 1.1, 1.0), straw * 0.55);
}`;

const ramp = (a, b, v) => { const t = Math.max(0, Math.min(1, (v - a) / (b - a))); return t * t * (3 - 2 * t); };

/** How densely tufts stand at a place, 0 (short lawn) … 1 (thick patch): patches of about three tiles with ragged edges. */
export function grassPatch(x, z) {
  return ramp(0.38, 0.62, valueNoise(x / 3.3, z / 3.3, 51) * 0.68 + valueNoise(x / 1.1, z / 1.1, 52) * 0.32);
}

/** Flowers of the drifts, in the order of flowerDrift().kind. */
export const DRIFT_KINDS = ['flowerW', 'flowerY', 'flowerP', 'flowerR', 'clover'];

/**
 * Drift of flowers at a place: neighbouring plants share a kind instead of a random mix.
 * @returns {{ amount: number, kind: string }} amount 0…1
 */
export function flowerDrift(x, z) {
  const amount = ramp(0.46, 0.68, valueNoise(x / 4.2, z / 4.2, 61) * 0.7 + valueNoise(x / 1.4, z / 1.4, 62) * 0.3);
  // value noise crowds around the middle: stretch it so that every kind gets its share
  const v = Math.max(0, Math.min(0.999, (valueNoise(x / 9, z / 9, 63) - 0.5) * 1.5 + 0.5));
  return { amount, kind: DRIFT_KINDS[Math.floor(v * DRIFT_KINDS.length)] };
}
