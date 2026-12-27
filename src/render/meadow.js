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
 * GLSL: the map of the lawn (sward.js) at a place – r: may grass grow, g: 0 short … 1 tall, b: 0.5, more in the shade of tall grass, less on its sunny rim – and the colour of
 * its zones: short lawn sunny and yellowish, tall grass deep green. Read by the ground and by the cover below, so blades and ground agree.
 */
export const ZONE_GLSL = /* glsl */`
vec4 kLawnAt(sampler2D t, vec2 p, vec2 mapSize) {
  vec2 o = max(-p, p - mapSize);
  return mix(texture2D(t, p / mapSize), vec4(1.0, 0.35, 0.5, 0.0), smoothstep(-0.5, 1.5, max(o.x, o.y)));
}
vec3 kZoneColour(vec3 c, vec4 lawn) {
  float tall = smoothstep(0.25, 0.65, lawn.g), rim = lawn.b * 2.0 - 1.0;
  c *= mix(vec3(1.24, 1.13, 0.8), vec3(0.6, 0.79, 0.7), tall);
  // tall grass catches the light on the side of the sun and throws a shade on the other
  return c * (rim > 0.0 ? 1.0 - 0.55 * rim : 1.0 - 0.6 * rim);
}
// Grass beside worn paths: short, sunny. track: strength of the path
vec3 kHemColour(vec3 c, float track) { return c * mix(vec3(1.0), vec3(1.26, 1.13, 0.78), smoothstep(0.01, 0.12, track) * (1.0 - smoothstep(0.3, 0.55, track))); }`;

/**
 * GLSL for the ground (fragment shader): blossoms painted in the islands of flowers, so that they read as patches of colour from game height. Fewer
 * towards the rim, a few white ones among them. Close to the camera they make way for the real flowers (nature.js); on "low" they stay, as there are
 * models of only two colours. Placed by a hash: nothing repeats.
 */
export const BLOOM_GLSL = /* glsl */`
vec3 kBloomHash(vec2 p) { vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.103, 0.0973)); q += dot(q, q.yxz + 33.33); return fract((q.xxy + q.yzz) * q.zyx); }
// bloom: colour times amount, its largest part is the amount
// eye: distance to the camera, clump and group: coarse and fine noise of the place, 0 … 1: they stand in clusters of small groups with grass
// between them, shown: 0 … 1
vec3 kBloomColour(vec3 c, vec3 bloom, vec2 p, float eye, float clump, float group, float shown) {
  float amount = max(bloom.r, max(bloom.g, bloom.b));
  if (amount < 0.04 || shown <= 0.0) return c;
  // white stands out most: smaller and creamier
  float white = smoothstep(0.4, 0.6, min(bloom.r, min(bloom.g, bloom.b)) / amount);
  vec2 q = mat2(0.8, 0.6, -0.6, 0.8) * p * 3.2, i = floor(q);
  vec3 h = kBloomHash(i);
  // larger from afar, or they would be lost; soft over about a pixel
  float r = (0.17 + 0.24 * h.z * h.z) * (1.0 - 0.15 * white) * (0.5 + 0.5 * smoothstep(5.0, 22.0, eye)), soft = clamp(eye * 0.005, 0.03, 0.11) + max(0.0, eye - 32.0) * 0.003;
  float dot1 = 1.0 - smoothstep(r - soft, r + soft, length(q - i - 0.5 - (h.xy - 0.5) * 0.66));
  float near = 0.22 + 0.9 * smoothstep(0.4, 0.54, group);
  float on = step(fract(h.x * 7.0 + h.y * 3.0), amount * (0.6 + 0.4 * amount) * (0.5 + 0.5 * smoothstep(0.38, 0.6, clump)) * near);
  float light = 0.74 + 0.4 * fract(h.y * 5.0);
  vec3 blossom = mix(bloom / amount * mix(0.8, 0.7, white), vec3(0.68, 0.65, 0.5), step(0.88, fract(h.z * 9.0))) * light;
  // a breath of their colour below the groups holds the island together from afar
  c = mix(c, bloom / amount * vec3(0.6, 0.6, 0.6 - 0.35 * white), 0.13 * amount * near * shown);
  return mix(c, blossom, dot1 * on * (0.86 - 0.14 * white) * shown);
}`;

/**
 * Fragment shader that draws the cover: for every place the colour of the grass (as its root, 8 bit are enough then) and how high it grows.
 * Nothing in it changes from frame to frame, so it is drawn once instead of being worked out at every corner of every blade. The colour comes from
 * the lines of the ground above and from the same picture: dabs and patches of the painted ground live on in the blades.
 */
export const coverShader = (lite) => /* glsl */`
precision highp float;
varying vec2 vPlace;
uniform sampler2D tSplat, tMacro, tGrass, tLawn;
uniform vec4 uGround; uniform vec2 uMapSize; uniform float uRep, uLod;
${GRASS_TONE_GLSL}
${ZONE_GLSL}
vec3 picture(vec2 uv) { return textureLod(tGrass, uv, uLod).rgb; }
void main() {
  vec2 p = vPlace;
  // r: painted meadow, g: earth, b: nothing grows (sand, rock, snow, water), a: woods
  vec4 s = texture2D(tSplat, ((p + uGround.x) * uGround.y + 0.5) / uGround.zw), lawn = kLawnAt(tLawn, p, uMapSize);
  vec4 n0 = kMacro0(tMacro, p), n1 = kMacro1(tMacro, p), n2 = kMacro2(tMacro, p);
  float sun, wood = kWoodOf(s.a, n2), dirt = kDirtOf(s.g, kEdgeOf(n2));
  vec3 tone = kGrassTone(n0, n1, n2, sun), base = vec3(${GRASS_PICTURE.join(', ')});
  vec2 uv = p * uRep;
  ${lite ? 'vec3 c = picture(uv) * (0.55 + 1.7 * picture(mat2(0.8, -0.6, 0.6, 0.8) * uv * 0.37).g);' : 'vec3 c = mix(picture(uv), picture(mat2(0.8, -0.6, 0.6, 0.8) * uv * 0.43 + vec2(0.31, 0.17)), smoothstep(0.35, 0.65, n0.g));'}
  // a strip of blades covers many strokes of the picture: more contrast makes up for the mean
  c = max(base * 0.4, base + (c - base) * 1.6);
  c = kGrassColour(c, tone, wood, 0.0);
  c = mix(c, c * vec3(1.12, 1.06, 0.95), smoothstep(0.25, 0.65, s.r * smoothstep(0.42, 0.66, n1.b)));
  c = kDryColour(c, smoothstep(0.05, 0.45, dirt));
  c = kZoneColour(c, lawn);
  c = kGroundShade(c, p, n0, 0.0, 0.0, uMapSize);
  float grow = (1.0 - smoothstep(0.42, 0.62, dirt)) * (1.0 - smoothstep(0.15, 0.5, s.b)) * (1.0 - 0.45 * wood) * smoothstep(0.3, 0.7, lawn.r);
  gl_FragColor = vec4(sqrt(clamp(c, 0.0, 1.0)), grow * mix(0.3, 1.0, lawn.g));
}`;

/** GLSL for the vertex shader of everything that grows: height and normal of the ground (Terrain.groundTextures), colour and growth (cover above). */
export const GROUND_GLSL = /* glsl */`
uniform highp sampler2D tGround; uniform sampler2D tCover, tMacro, tTrack;
uniform vec4 uGround; // border in tiles, points per tile, size of the texture
uniform vec2 uTrackSize; uniform float uTrackOn, uRain;
struct KGround { float y; vec3 n; };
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
  return g;
}
// rgb: colour of the grass, a: how high it grows
vec4 kCoverAt(vec2 p) {
  vec4 c = texture2D(tCover, (p + uGround.x) / (uTrackSize + 2.0 * uGround.x));
  return vec4(c.rgb * c.rgb * (1.0 - 0.18 * uRain), c.a);
}
// Worn paths: 0 none
float kTrackAt(vec2 p) { return texture2D(tTrack, (p + kWarpOf(kMacro1(tMacro, p))) / uTrackSize).b * uTrackOn; }`;

const ramp = (a, b, v) => { const t = Math.max(0, Math.min(1, (v - a) / (b - a))); return t * t * (3 - 2 * t); };

/** Zones of tall grass, 0 short lawn … 1 tall: large shapes of three to eight tiles with ragged edges, to be read from game height. */
export function grassPatch(x, z) {
  return ramp(0.485, 0.545, valueNoise(x / 7, z / 7, 51) * 0.8 + valueNoise(x / 2.1, z / 2.1, 52) * 0.14 + valueNoise(x / 0.6, z / 0.6, 53) * 0.06);
}

/** Flowers of the drifts, in the order of flowerDrift().kind. */
export const DRIFT_KINDS = ['flowerW', 'flowerY', 'flowerP', 'flowerR', 'clover'];

/** Colour of the blossoms painted in the ground (linear, largest part 1; clover: none), in the order of DRIFT_KINDS. */
export const DRIFT_COLOURS = [[1, 0.93, 0.64], [1, 0.62, 0.03], [0.5, 0.24, 1], [1, 0.3, 0.52], [0, 0, 0]];

/**
 * Drift of flowers at a place: neighbouring plants share a kind instead of a random mix.
 * @returns {{ amount: number, kind: string }} amount 0…1
 */
export function flowerDrift(x, z) {
  // winding outlines: the noise lies along the axes of the map and would show straight edges
  const wx = x + (valueNoise(x / 2.7, z / 2.7, 64) - 0.5) * 5, wz = z + (valueNoise(x / 2.7, z / 2.7, 65) - 0.5) * 5;
  const amount = ramp(0.545, 0.635, valueNoise(wx / 5.2, wz / 5.2, 61) * 0.76 + valueNoise(x / 1.5, z / 1.5, 62) * 0.24);
  // value noise crowds around the middle: stretch it so that every kind gets its share
  const v = Math.max(0, Math.min(0.999, (valueNoise(wx / 9, wz / 9, 63) - 0.5) * 1.5 + 0.5));
  return { amount, kind: DRIFT_KINDS[Math.min(4, Math.floor(v * 4.2 + 0.15))] };
}
