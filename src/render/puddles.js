// What water does to the ground (part of the terrain shader): puddles in trodden earth and hollows while it rains, with the
// sky in them and rings of drops; and the beach, where the waves run up, leave a seam of foam and a strip of wet sand.

import * as THREE from 'three';
import { RINGS_GLSL, SHORE_GLSL, BEAT_S } from './shore.js';

/** Seconds until the ground is soaked, and until it has dried. */
export const SOAK_S = 8, DRY_S = 25;

/** Next wetness on the way to the target. @param {number} value @param {number} target @param {number} dt seconds */
export const settleWet = (value, target, dt) => (value < target ? Math.min(target, value + dt / SOAK_S) : Math.max(target, value - dt / DRY_S));

/** Uniforms of the terrain for both. Field map and clock come from the water (water.js). */
export const groundWaterUniforms = () => ({
  uField: { value: /** @type {THREE.Texture|null} */ (null) }, uFieldAt: { value: new THREE.Vector2() }, uFieldSize: { value: new THREE.Vector2(1, 1) },
  uShoreOn: { value: 0 }, uShoreTime: { value: 0 }, uFlash: { value: 0 },
  uSkyHi: { value: new THREE.Color(0x6a7c8c) }, uSkyLo: { value: new THREE.Color(0xa9b4bc) },
});

/** @param {boolean} detail beach and rings (not on the low level) */
export const GROUND_WATER_PARS = (detail) => `
uniform float uShoreTime, uFlash;
uniform vec3 uSkyHi, uSkyLo;
float kPool = 0.0, kFilm = 0.0, kDamp = 0.0;
vec2 kRing = vec2(0.0);
${detail ? `uniform sampler2D uField;
uniform vec2 uFieldAt, uFieldSize;
uniform float uShoreOn;
${SHORE_GLSL}
${RINGS_GLSL}` : ''}`;

/** After the colour of the ground is mixed (terrain.js: albedo, kH, kN1, kN2, kNh, kSteep, wDirt, wRock, sMask). */
export const GROUND_WATER = (detail) => `
if (uWet > 0.0 && kSteep < 0.12) {
  // hollows of the noise; on trodden earth the water stands early, in the meadow only in the deepest ones
  float kTrod = clamp(wDirt * 1.25, 0.0, 1.0) * (1.0 - wRock);
  float kDeep = kN2.g * 0.5 + kN1.r * 0.28 + (kNh + 0.5) * 0.22;
  float kLine = mix(0.7, 0.565, kTrod) + (1.0 - uWet) * 0.14 + kSteep * 0.5 + wSand;
  float kSoftE = max(0.012, fwidth(kDeep));
  kPool = smoothstep(kLine, kLine + kSoftE, kDeep) * (1.0 - sMask);
  // the ground around a puddle is soaked
  kDamp = smoothstep(kLine - 0.075, kLine, kDeep) * (1.0 - sMask) * (0.35 + 0.65 * kTrod);
  albedo *= 1.0 - 0.38 * kDamp;
  albedo = mix(albedo, albedo * 0.5 + vec3(0.012, 0.014, 0.016), kPool);
  kH = mix(kH, 0.3, kPool);
#if ${detail ? 1 : 0}
  float kEye = distance(cameraPosition, vWPos);
  if (kPool > 0.01 && kEye < 42.0) kRing = (dropRing(vWPos.xz * 1.7, uShoreTime) + dropRing(vWPos.zx * 2.6 + 0.4, uShoreTime)) * kPool * smoothstep(0.6, 1.0, uWet) * (1.0 - smoothstep(20.0, 42.0, kEye));
#endif
}
#if ${detail ? 1 : 0}
if (uShoreOn > 0.5 && uSnow < 0.5 && abs(vWPos.y - uWaterY) < 0.7) {
  float s = textureLod(uField, (vWPos.xz - uFieldAt) / uFieldSize, 0.0).g;
  if (s > -1.4 && s < 0.6) {
    // ragged in two sizes
    float land = -s + (kN2.g - 0.5) * 0.34 + kNh * 0.16;
    vec2 run = shoreRun(uShoreTime / ${BEAT_S.toFixed(1)} + shoreOwn(vWPos.xz));
    // water climbs no wall: on steep and higher ground it only darkens the foot
    float kLow = (1.0 - smoothstep(0.2, 0.42, kSteep)) * (1.0 - smoothstep(0.3, 0.5, vWPos.y - uWaterY));
    float ahead = run.x - land;
    // wet ground: dark where the last wave has been, the edge dries softly
    float wetOn = smoothstep(-0.02, 0.16, run.y - land);
    kFilm = smoothstep(0.0, 0.05, ahead) * kLow;
    albedo *= mix(vec3(1.0), vec3(0.6, 0.57, 0.56), wetOn * (1.0 - kFilm));
    // the sheet: a breath of turquoise, clear enough for the sand
    albedo = mix(albedo, albedo * vec3(0.64, 0.82, 0.76) + vec3(0.0, 0.03, 0.03), kFilm);
    // foam: a thin torn seam in front, a few scraps left behind it that dissolve as the water falls back
    float frayed = kNh + (kN2.b - 0.5) * 0.7, far = clamp(distance(cameraPosition, vWPos) / 40.0, 0.0, 1.0);
    float wide = (0.05 + 0.1 * smoothstep(-0.12, 0.25, frayed)) * (1.0 + 1.6 * far); // from high up a thin seam would be lost
    float seam = kLow * smoothstep(-0.015, 0.02, ahead) * (1.0 - smoothstep(wide * 0.4, wide, ahead)) * (0.55 + 0.45 * smoothstep(-0.25, 0.05, frayed));
    float scraps = kFilm * smoothstep(0.1, 0.22, frayed + 0.1 * (1.0 - smoothstep(0.0, 0.4, ahead))) * (1.0 - smoothstep(0.1, 0.4, ahead)) * 0.3;
    albedo = mix(albedo, vec3(0.93, 0.92, 0.86), clamp(max(seam, scraps), 0.0, 1.0) * 0.9);
    kDamp = max(kDamp, wetOn);
    kFilm *= 1.0 - max(seam, scraps);
    kH = mix(kH, 0.35, kFilm * 0.8);
  }
}
#endif
`;

/** Roughness after that of the ground. */
export const GROUND_WATER_ROUGH = `
roughnessFactor = mix(roughnessFactor, 0.5, kDamp * 0.7);
roughnessFactor = mix(roughnessFactor, 0.32, max(kPool, kFilm * 0.8));`;

/** The sky in puddles and in the sheet on the sand; painted, so a little more of it than a real mirror would show. */
export const GROUND_WATER_SKY = `
if (max(kPool, kFilm) > 0.0) {
  vec3 kView = normalize(cameraPosition - vWPos);
  float kFace = clamp(kView.y + dot(kRing, vec2(0.55, 0.35)), 0.0, 1.0), kGrey = pow(1.0 - kFace, 3.0);
  vec3 kSky = mix(uSkyHi, uSkyLo, smoothstep(0.1, 0.9, 1.0 - kFace + (kN1.g - 0.5) * 0.9)) * (1.0 + uFlash);
  totalEmissiveRadiance += kSky * (kPool * (0.36 + 0.62 * kGrey + dot(kRing, vec2(0.34, 0.22))) + kFilm * (0.02 + 0.22 * kGrey));
}`;
