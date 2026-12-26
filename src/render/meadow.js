// The meadow, shared by ground (terrain.js, per pixel), lawn (sward.js) and plants (nature.js, Renderer.buildScatter): colour and
// light of the grass as one set of shader functions, so that blades take on exactly the green they grow out of and no edge shows
// where they end, and the patches in which tufts, clover and flowers stand. Rendering only; the patch functions are pure
// (tests/render/meadow.test.js).

import { valueNoise } from './treeModels.js';

/** Colour of the grass before the tone (linear), middle of the ground texture as the terrain shader grades it. */
export const GRASS_BASE = [0.149, 0.29, 0.068];
/** Middle of the pictures of grass and of the painted meadow (linear), before kGrassColour and kMeadowColour grade them. */
export const GRASS_PICTURE = [0.143, 0.312, 0.0425];
const MEADOW_PICTURE = [0.24, 0.383, 0.071];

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
}
float kLum(vec3 c) { return dot(c, vec3(0.299, 0.587, 0.114)); }
// How much a place belongs to the woods. n2: noise of the place, see above
float kWoodOf(float forest, vec4 n2) { return smoothstep(0.2, 0.75, forest + (n2.g - 0.5) * 0.5); }
// Grass in its tone; under trees a darker, brownish-green floor; in winter dead grass shows through the snow
vec3 kGrassColour(vec3 c, vec3 tone, float wood, float winter) {
  c = mix(vec3(kLum(c)), c, 0.87) * tone;
  c = mix(c, c * vec3(0.86, 0.66, 0.8), wood);
  return mix(c, vec3(kLum(c)) * vec3(1.22, 1.07, 0.78), winter * 0.85);
}
// The painted meadow follows the tone only partly
vec3 kMeadowColour(vec3 c, vec3 tone) { return mix(vec3(kLum(c)), c, 0.85) * mix(tone, vec3(1.0), 0.4); }
// Noise that breaks the straight edges between the points of the terrain mesh; share of bare earth with it
float kEdgeOf(vec4 n2) { return (n2.g - 0.5) * 1.1 + (n2.b - 0.5) * 0.7; }
float kDirtOf(float dirt, float edge) { return clamp(dirt + edge * 2.6 * dirt * (1.0 - dirt), 0.0, 1.0); }
// Grass next to bare earth is short and dry
vec3 kDryColour(vec3 c, float dry) { return mix(c, c * vec3(1.4, 1.04, 1.0), dry * 0.65); }
// Paths meander: shift of the lookup in the track texture (tiles)
vec2 kWarpOf(vec4 n1) { return (n1.gb - 0.5) * 1.3; }
// Large sun patches and richer hollows, wet ground at the shore, rain, darker beyond the edge of the map
vec3 kGroundShade(vec3 c, vec2 p, vec4 n0, float wet, float rain, vec2 mapSize) {
  c *= 0.88 + n0.r * 0.24;
  c *= mix(1.0, 0.62, wet);
  c = mix(c, c * vec3(0.78, 0.9, 0.86), wet);
  c *= 1.0 - rain * 0.18;
  vec2 o = max(-p, p - mapSize);
  return mix(c, c * vec3(0.72, 0.76, 0.8), smoothstep(0.0, 10.0, max(o.x, o.y)));
}`;

/**
 * GLSL: how much of the lawn is left at a distance as a share of its reach (sward.js): 0 close to the camera, all blades with light and shade …
 * 1 only the colour of the ground. The ground uses it, too: it lies in the shade of the blades and keeps its brush strokes to itself there.
 */
export const CALM_GLSL = /* glsl */`
float kCalmAt(float far) { return smoothstep(0.25, 0.9, far); }`;

/**
 * GLSL for the vertex shader of everything that grows: ground below a place from two textures of the terrain (Terrain.groundTextures)
 * and the colour of the grass there – the lines of the ground above, with the middle of the picture in place of its pixel.
 */
export const GROUND_GLSL = /* glsl */`
uniform highp sampler2D tGround; uniform sampler2D tSplat, tMacro, tTrack;
uniform vec4 uGround; // border in tiles, points per tile, size of the textures
uniform vec2 uTrackSize; uniform float uTrackOn, uRain;
struct KGround { float y; vec3 n; vec3 c; float grow; };
KGround kGroundAt(vec2 p) {
  KGround g;
  // the same two triangles per field as the mesh
  vec2 f = clamp((p + uGround.x) * uGround.y, vec2(0.0), uGround.zw - 1.001), i = floor(f), t = f - i;
  ivec2 k = ivec2(i);
  vec4 b = texelFetch(tGround, k + ivec2(1, 0), 0), c = texelFetch(tGround, k + ivec2(0, 1), 0), e;
  if (t.x + t.y <= 1.0) { e = texelFetch(tGround, k, 0); e += (b - e) * t.x + (c - e) * t.y; }
  else { e = texelFetch(tGround, k + ivec2(1, 1), 0); e += (c - e) * (1.0 - t.x) + (b - e) * (1.0 - t.y); }
  g.y = e.x;
  g.n = normalize(vec3(e.y, sqrt(max(0.05, 1.0 - dot(e.yz, e.yz))), e.z));
  // r: painted meadow, g: earth, b: nothing grows (sand, rock, snow, water), a: woods
  vec4 s = textureLod(tSplat, (f + 0.5) / uGround.zw, 0.0);
  vec4 n0 = kMacro0(tMacro, p), n1 = kMacro1(tMacro, p), n2 = kMacro2(tMacro, p);
  float sun, wood = kWoodOf(s.a, n2), dirt = kDirtOf(s.g, kEdgeOf(n2));
  vec3 tone = kGrassTone(n0, n1, n2, sun);
  g.c = kGrassColour(vec3(${GRASS_PICTURE.join(', ')}), tone, wood, 0.0);
  g.c = mix(g.c, kMeadowColour(vec3(${MEADOW_PICTURE.join(', ')}), tone), smoothstep(0.25, 0.65, s.r * smoothstep(0.42, 0.66, n1.b)));
  g.c = kDryColour(g.c, smoothstep(0.05, 0.45, dirt));
  g.c = kGroundShade(g.c, p, n0, 0.0, uRain, uTrackSize);
  float track = texture2D(tTrack, (p + kWarpOf(n1)) / uTrackSize).b * uTrackOn;
  g.grow = (1.0 - smoothstep(0.42, 0.62, dirt)) * (1.0 - smoothstep(0.15, 0.5, s.b)) * (1.0 - smoothstep(0.24, 0.5, track)) * (1.0 - 0.45 * wood);
  return g;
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
