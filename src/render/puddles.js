// What water does to the ground (part of the terrain shader): puddles in trodden earth and hollows while it rains, with the
// sky in them and rings of drops; and the beach, where the waves run up, leave a seam of foam and a strip of wet sand.

import * as THREE from 'three';
import { RINGS_GLSL, SHORE_GLSL, BEAT_S, RUN_UP } from './shore.js';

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
${RINGS_GLSL}` : ''}
#if ${detail ? 1 : 0}
// The run-up of the waves: needs only the place, its steepness and two readings of the noise
void kBeach(inout vec3 colour, inout float height, vec3 p, float steep, vec4 n2, float n3) {
  if (uShoreOn > 0.5 && uSnow < 0.5 && abs(p.y - uWaterY) < 0.7) {
    float s = textureLod(uField, (p.xz - uFieldAt) / uFieldSize, 0.0).g;
    if (s > -1.4 && s < 0.6) {
      // ragged in two sizes
      float land = -s + (n2.g - 0.5) * 0.34 + n3 * 0.16;
      vec2 run = shoreRun(uShoreTime / ${BEAT_S.toFixed(1)} + shoreOwn(p.xz));
      // water climbs no wall: on steep and higher ground it only darkens the foot
      float kLow = (1.0 - smoothstep(0.2, 0.42, steep)) * (1.0 - smoothstep(0.3, 0.5, p.y - uWaterY));
      float ahead = run.x - land;
      // wet ground: dark where the last wave has been, the edge dries softly
      float wetOn = smoothstep(-0.02, 0.16, run.y - land);
      kFilm = smoothstep(0.0, 0.05, ahead) * kLow;
      colour *= mix(vec3(1.0), vec3(0.6, 0.57, 0.56), wetOn * (1.0 - kFilm));
      // the sheet: a breath of turquoise, clear enough for the sand
      colour = mix(colour, colour * vec3(0.64, 0.82, 0.76) + vec3(0.0, 0.03, 0.03), kFilm);
      // foam: a thin torn seam in front, a few scraps left behind it that dissolve as the water falls back
      float frayed = n3 + (n2.b - 0.5) * 0.7, far = clamp(distance(cameraPosition, p) / 40.0, 0.0, 1.0);
      float wide = (0.05 + 0.1 * smoothstep(-0.12, 0.25, frayed)) * (1.0 + 1.6 * far); // from high up a thin seam would be lost
      float seam = kLow * smoothstep(-0.015, 0.02, ahead) * (1.0 - smoothstep(wide * 0.4, wide, ahead)) * (0.55 + 0.45 * smoothstep(-0.25, 0.05, frayed));
      float scraps = kFilm * smoothstep(0.1, 0.22, frayed + 0.1 * (1.0 - smoothstep(0.0, 0.4, ahead))) * (1.0 - smoothstep(0.1, 0.4, ahead)) * 0.3;
      colour = mix(colour, vec3(0.93, 0.92, 0.86), clamp(max(seam, scraps), 0.0, 1.0) * 0.9);
      // a wall gets no sheet, only a narrow restless foot of foam that rises and falls with the waves
      float up = p.y - uWaterY - 0.08, foot = 0.03 + 0.09 * run.x / ${RUN_UP.toFixed(2)} * smoothstep(-0.3, 0.25, frayed) + 0.05 * frayed;
      float splash = (1.0 - kLow) * (1.0 - smoothstep(foot * 0.5, max(foot, 0.012), up)) * smoothstep(-0.3, 0.05, frayed);
      colour = mix(colour, vec3(0.9, 0.91, 0.87), clamp(splash, 0.0, 1.0) * 0.75);
      kDamp = max(kDamp, wetOn);
      kFilm *= 1.0 - max(seam, scraps);
      height = mix(height, 0.35, kFilm * 0.8);
    }
  }
}
#endif
// All of it in one call after the colour of the ground is mixed. p: place in the world; steep: 0 level ... 1 wall; n1, n2, n3:
// the noise of the ground there (tMacro, read by the caller already; n3 around 0); shares of bare earth, rock, sand and snow.
// Changes colour and height of the surface and leaves kPool, kFilm, kDamp and kRing for the light.
void kGroundWater(inout vec3 colour, inout float height, vec3 p, float steep, vec4 n1, vec4 n2, float n3, float dirt, float rock, float sand, float snow) {
  if (uWet > 0.0 && steep < 0.12) {
    // water stands in the hollows of trodden earth; grass only shows dark wet hollows
    float trod = smoothstep(0.3, 0.75, dirt) * (1.0 - rock) * (1.0 - snow) * (1.0 - smoothstep(0.1, 0.4, sand));
    float deep = n2.g * 0.5 + n1.r * 0.28 + (n3 + 0.5) * 0.22 - (1.0 - uWet) * 0.14 - steep * 0.5;
    // the earth darkens far around, more and more towards the water
    float wet = smoothstep(0.44, 0.575, deep);
    kDamp = wet * mix(0.3 * (1.0 - rock) * (1.0 - snow), 1.0, trod);
    colour *= mix(vec3(1.0), vec3(0.47, 0.46, 0.48), kDamp);
    // kPool: how much the sky covers the ground, hardly at the rim, most in the middle
    kPool = smoothstep(0.565, 0.64, deep) * trod;
    colour *= 1.0 - 0.35 * kPool;
    height = mix(height, 0.3, smoothstep(0.0, 0.25, kPool));
#if ${detail ? 1 : 0}
    float kEye = distance(cameraPosition, p);
    if (kPool > 0.01 && kEye < 42.0) kRing = 1.7 * (dropRing(p.xz * 1.7, uShoreTime) + dropRing(p.zx * 2.6 + 0.4, uShoreTime)) * smoothstep(0.0, 0.3, kPool) * smoothstep(0.6, 1.0, uWet) * (1.0 - smoothstep(20.0, 42.0, kEye));
#endif
  }
#if ${detail ? 1 : 0}
  kBeach(colour, height, p, steep, n2, n3);
#endif
}`;

/** The call in terrain.js. */
export const GROUND_WATER = 'kGroundWater(albedo, kH, vWPos, kSteep, kN1, kN2, kNh, wDirt, wRock, wSand, sMask);\n';

/** Roughness after that of the ground. */
export const GROUND_WATER_ROUGH = `
roughnessFactor = mix(roughnessFactor, 0.5, kDamp * 0.7);
roughnessFactor = mix(roughnessFactor, 0.32, max(smoothstep(0.0, 0.4, kPool), kFilm * 0.8));`;

/** The sky in puddles and in the sheet on the sand; painted, so a little more of it than a real mirror would show. */
export const GROUND_WATER_SKY = `
if (max(kPool, kFilm) > 0.0) {
  vec3 kView = normalize(cameraPosition - vWPos);
  float kFace = clamp(kView.y + dot(kRing, vec2(0.55, 0.35)), 0.0, 1.0), kGrey = pow(1.0 - kFace, 3.0);
  vec3 kSky = mix(uSkyHi, uSkyLo, smoothstep(0.1, 0.9, 1.0 - kFace + (kN1.g - 0.5) * 0.9)) * (1.0 + uFlash);
  // clouds in it: less blue than the open sky, with one soft gleam that belongs to the place
  kSky = mix(kSky, vec3(dot(kSky, vec3(0.3, 0.6, 0.1))) * vec3(0.94, 1.02, 1.0), 0.6);
  float kGleam = smoothstep(0.5, 0.68, kN1.b * 0.35 + kNh * 0.45 + 0.225 + kN2.r * 0.2);
  totalEmissiveRadiance += kSky * (kPool * (0.2 + 0.55 * kGrey + 0.55 * kGleam * kPool) + dot(kRing, vec2(0.5, 0.32)) * (0.35 + 0.65 * kPool) + kFilm * (0.02 + 0.22 * kGrey));
}`;
