// Water in the painted look of the buildings: colour from shallow turquoise to deep blue-green, drawn waves, foam that laps
// at the bank, sparkles in the sun, rivers that flow, rings in the rain. In winter ice: motionless, clear blue with cracks
// and frost, snow drifted onto its edge (easy to tell from snow, see iceColour).
//
// One flat plane, one draw call per visible tile chunk. Everything about the bank comes from two small maps computed at
// the start (waterField.js): a field map (depth, rounded distance to the bank, flow) and a tileable pattern texture. The
// plane lies a little above the geometric water line of the terrain, and the shader decides by the distance to the bank
// where the water ends: a round, frayed edge without tile steps, also on the coarse terrain mesh of the low level.

import * as THREE from 'three';
import { blur121, shoreDistance, flowField, wavePattern, MAX_SHORE } from './waterField.js';
import { smooth, vnoise } from './noise.js';
import { WaterDecor } from './waterDecor.js';
import { FarSea } from './horizon.js';
import './cloudShadow.js'; // kCloudSun()
import { BEAT_S, RINGS_GLSL, SHORE_GLSL, SHORE_TURN, WAVE_GAP, landStretch } from './shore.js';

/** Field values per tile. */
const RES = 2;

/** Colours of the water (screen colours); sky = tint at a flat viewing angle. */
export const WATER_LOOK = {
  summer: { shallow: 0x62bfa9, mid: 0x348f94, deep: 0x1f6478, foam: 0xfbf6e6, sky: 0xbfe0e6 },
  rain: { shallow: 0x6fa89d, mid: 0x447f85, deep: 0x2a5b69, foam: 0xe4e6de, sky: 0xaab8bf },
  winter: { shallow: 0x62bfa9, mid: 0x348f94, deep: 0x1f6478, foam: 0xf6f9fc, sky: 0xdfeaf2 },
};

/**
 * Field map of the water: R = depth (tiles), G = distance to the bank (tiles, negative on land), BA = flow.
 * Half floats: linear filtering of full floats is an extension that many phones lack.
 * @param {import('./terrain.js').Terrain} terrain
 */
export function buildField(terrain) {
  const M = terrain.M + 30, W = terrain.W + 2 * M, H = terrain.H + 2 * M, w = W * RES, h = H * RES;
  const level = new Float32Array(w * h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const wx = (x + 0.5) / RES - M, wz = (y + 0.5) / RES - M;
    const inside = wx >= -terrain.M && wz >= -terrain.M && wx <= terrain.W + terrain.M && wz <= terrain.H + terrain.M;
    level[y * w + x] = inside ? terrain.heightAt(wx, wz) - terrain.surfaceY + 0.03 : -3;
  }
  const shore = shoreDistance(level, w, h, 1 / RES);
  // small bays and tongues along straight banks (only inwards: outside the ground covers the water)
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const k = y * w + x;
    if (Math.abs(shore[k]) < 1.5) shore[k] -= 0.45 * Math.max(0, vnoise(x * 0.24, y * 0.24, 61) * 0.7 + vnoise(x * 0.55, y * 0.55, 62) * 0.3 - 0.25) * (1 - Math.abs(shore[k]) / 1.5);
  }
  const flow = flowField(terrain.map);
  // how wide the water is around a place: farthest distance to the bank within five tiles
  const open = new Float32Array(w * h), reach = 5 * RES;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    if (shore[y * w + x] > 0.5 || shore[y * w + x] < -2) continue;
    let far = 0;
    for (let j = Math.max(0, y - reach); j <= Math.min(h - 1, y + reach); j += 2) for (let i = Math.max(0, x - reach); i <= Math.min(w - 1, x + reach); i += 2) far = Math.max(far, shore[j * w + i]);
    open[y * w + x] = far;
  }
  blur121(open, w, h, 3);
  const half = THREE.DataUtils.toHalfFloat, data = new Uint16Array(w * h * 4);
  const mw = terrain.W, mh = terrain.H;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const k = y * w + x;
    const tx = Math.max(0, Math.min(mw - 1, Math.floor((x + 0.5) / RES - M))), tz = Math.max(0, Math.min(mh - 1, Math.floor((y + 0.5) / RES - M)));
    // Towards the open sea the drawn depth grows before the border of the map, along a winding line: the ground falls away exactly
    // there, and that straight fold would show in the colour. Only the picture; bays and lakes near land keep theirs.
    const wx = (x + 0.5) / RES - M, wz = (y + 0.5) / RES - M, out = Math.max(-wx, -wz, wx - mw, wz - mh);
    const seaward = out > -16 ? 2.2 * smooth(-9, 7, out + (vnoise(wx * 0.11, wz * 0.11, 64) - 0.5) * 12 + (vnoise(wx * 0.3, wz * 0.3, 65) - 0.5) * 4) * smooth(1.5, 7, shore[k]) : 0;
    data[k * 4] = half(Math.max(0, Math.min(6, Math.max(-level[k], Math.min(3, seaward - level[k])))));
    // small waters hardly run up their bank: land lies farther away for them
    data[k * 4 + 1] = half(shore[k] < 0 ? Math.max(-12, shore[k] * landStretch(open[k])) : shore[k]);
    data[k * 4 + 2] = half(flow[(tz * mw + tx) * 2]);
    data[k * 4 + 3] = half(flow[(tz * mw + tx) * 2 + 1]);
  }
  return { M, W, H, w, h, data, shore, flow };
}

/** Plane whose cells without any water are left out: they would only cost draw calls. */
function waterPlane(f, cell = 8) {
  const nx = Math.ceil(f.W / cell), nz = Math.ceil(f.H / cell);
  const g = new THREE.PlaneGeometry(f.W, f.H, nx, nz);
  g.rotateX(-Math.PI / 2);
  const idx = [], src = g.index.array, sx = f.w / nx, sz = f.h / nz;
  for (let z = 0; z < nz; z++) for (let x = 0; x < nx; x++) {
    let wet = false;
    for (let j = Math.floor(z * sz) - 1; j <= Math.ceil((z + 1) * sz) && !wet; j++) for (let i = Math.floor(x * sx) - 1; i <= Math.ceil((x + 1) * sx); i++) {
      if (i >= 0 && j >= 0 && i < f.w && j < f.h && f.shore[j * f.w + i] > -0.6) { wet = true; break; }
    }
    if (wet) for (let q = 0; q < 6; q++) idx.push(src[(z * nx + x) * 6 + q]);
  }
  g.setIndex(idx);
  return g;
}

/**
 * Way of the swell (length 1): roughly with the usual wind (wind.js), but turned so that its strokes lie level in the view of
 * the start camera. Upright in the picture they look like scratches.
 */
const SWELL = { x: 0.6, z: 0.8 };
const VERT_PARS = 'varying vec3 vWPos;';

const PARS = `
uniform float uTime, uIce, uRain;
uniform sampler2D uField, uWaves;
uniform vec2 uOrigin, uSize;
uniform vec3 uShallow, uMid, uDeep, uFoam, uSky, uSunDir, uSunColor;
varying vec3 vWPos;
float wHash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float wNoise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  vec2 u = f * f * (3.0 - 2.0 * f);
  return mix(mix(wHash(i), wHash(i + vec2(1, 0)), u.x), mix(wHash(i + vec2(0, 1)), wHash(i + vec2(1, 1)), u.x), u.y);
}
// Fracture lines like ice floes: distance to the nearest cell border (Worley F2 − F1), straight edges
float iCell(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  float d1 = 8.0, d2 = 8.0;
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
    vec2 g = vec2(float(x), float(y));
    vec2 o = vec2(wHash(i + g), wHash(i + g + 17.3)) * 0.8 + 0.1;
    float d = length(g + o - f);
    if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) d2 = d;
  }
  return d2 - d1;
}
// Pattern carried along by the current: two copies half a period apart, each fades out before it is stretched too far
vec4 wFlow(vec2 p, vec2 v, float scale, float jump) {
  float a = fract(uTime * 0.16), b = fract(uTime * 0.16 + 0.5);
  vec4 s = texture2D(uWaves, (p - v * a * 4.0) * scale + jump);
  vec4 t = texture2D(uWaves, (p - v * b * 4.0) * scale + jump + 0.37);
  return mix(s, t, abs(a * 2.0 - 1.0));
}
#if WATER_DETAIL
${SHORE_GLSL}
${RINGS_GLSL}
#endif
// Place with y along the swell and x across it: strokes lie across it and run with it. Fixed on purpose: a pattern that
// turned with the wind would swing around the corner of the map
vec2 wAcross(vec2 p) { return vec2(dot(p, vec2(${SWELL.z}, ${-SWELL.x})), dot(p, vec2(${SWELL.x}, ${SWELL.z}))); }
#if WATER_DETAIL
// Drawn crests: x light stroke, y the dark one below it. w: noise of the place (near, near, cross2, slow)
vec2 wStrokes(vec2 cuv, vec4 w, float patchN) {
  cuv += (w.xy - 0.5) * 0.35;
  cuv.y += 1.5 * sin(cuv.x * 0.13 + 2.0 * sin(cuv.y * 0.05)); // the strokes do not all lie the same way
  vec2 cs = vec2(0.085, 0.13), cm = uTime * vec2(0.004, 0.011);
  float swell = 0.5 + 0.5 * sin(cuv.y * 0.9 - uTime * 0.7 + patchN * 9.0);
  float crest = texture2D(uWaves, cuv * cs - cm).b;
  float crestLow = texture2D(uWaves, cuv * cs - cm - vec2(0.0, 0.016)).b;
  // in groups with calm water between them, so that the repetition of the pattern does not show
  float on = (0.12 + 0.88 * swell) * smoothstep(0.4, 0.61, w.z * 0.6 + w.w * 0.4);
  // some are cut short, some are faint
  on *= smoothstep(0.34, 0.5, w.x) * (0.45 + 0.55 * smoothstep(0.35, 0.65, w.w * 0.5 + w.x * 0.5));
  return vec2(crest, crestLow) * on;
}
#endif
// Rings of falling drops: one drop per cell and period
float wRings(vec2 p, float t) {
  vec2 c = floor(p);
  float h = wHash(c), k = t * 0.9 + h * 7.0, n = floor(k), a = k - n;
  vec2 o = vec2(wHash(c + n), wHash(c + n + 5.7)) * 0.5 + 0.25;
  float d = length(fract(p) - o) - a * 0.24;
  return (1.0 - smoothstep(0.012, 0.035 + a * 0.02, abs(d))) * (1.0 - a) * step(0.35, h);
}
// Ice in winter: calm, painted, pale blue over the depth, clearly darker than snow – where the ice ends one must be able to
// see (thaw drowns whoever stands on it). All without time: ice does not move. Colours linear.
// n: large soft fields, the only pattern that reaches into the distance (see calm below)
vec3 iceBody(float depth, float n) {
  vec3 ice = mix(vec3(0.27, 0.46, 0.57), vec3(0.13, 0.285, 0.41), smoothstep(0.1, 2.6, depth));
  return mix(ice * (0.9 + 0.2 * n), vec3(0.46, 0.62, 0.71), smoothstep(0.42, 0.85, n) * 0.4);
}
float iceFields(vec2 q) { return wNoise(q * 0.05 + 3.7) * 0.6 + wNoise(q * 0.13 + 9.1) * 0.4; }
vec3 iceColour(vec2 q, float depth, float d, float eye) {
  vec3 ice = iceBody(depth, iceFields(q));
  // a few long cracks that run out into nothing, finer towards the distance, with a soft shine of white beside them
  float there = smoothstep(0.42, 0.62, wNoise(q * 0.17 + 21.0)) * (1.0 - smoothstep(32.0, 70.0, eye));
  if (there > 0.0) {
    float big = iCell((q + (vec2(wNoise(q * 0.8), wNoise(q * 0.8 + 4.2)) - 0.5) * 0.7) * 0.2);
    ice = mix(ice, vec3(0.7, 0.82, 0.88), max((1.0 - smoothstep(0.004, 0.016, big)) * 0.7, (1.0 - smoothstep(0.0, 0.09, big)) * 0.16) * there);
  }
  // powder snow blown into streaks along the wind
  float blown = wNoise(q * vec2(0.17, 0.42) + 40.0) * 0.6 + wNoise(q * vec2(0.6, 1.1) + 7.0) * 0.4;
  ice = mix(ice, vec3(0.72, 0.81, 0.88), smoothstep(0.5, 0.9, blown) * 0.42 * (1.0 - smoothstep(60.0, 110.0, eye)));
  // snow drifted from the bank onto the edge of the ice
  float drift = d - 0.12 - 0.34 * wNoise(q * 0.7 + 1.3) - 0.12 * wNoise(q * 3.1);
  ice = mix(ice, vec3(0.6, 0.75, 0.83), (1.0 - smoothstep(0.05, 0.7, drift)) * 0.5);
  return mix(vec3(0.8, 0.85, 0.92), ice, smoothstep(-0.04, 0.1, drift));
}`;

const COLOUR = `
vec4 field = texture2D(uField, (vWPos.xz - uOrigin) / uSize);
float depth = field.r, shoreD = field.g;
vec2 P = vWPos.xz;
float wSpark = 0.0, wEye = distance(cameraPosition, vWPos);
vec3 col;
float alpha;
if (uIce > 0.5) {
  // Cracks and frost are finer than a pixel far away and would only flicker: there large pale fields on the mean blue of the ice
  float calm = smoothstep(75.0, 150.0, wEye) * smoothstep(0.5, 2.0, shoreD);
  col = vec3(0.0);
  if (calm < 1.0) col = iceColour(P, depth, shoreD, wEye);
  if (calm > 0.0) col = mix(col, iceBody(depth, iceFields(P)), calm);
  alpha = mix(0.86, 0.98, smoothstep(0.0, 1.2, depth));
  alpha = mix(1.0, alpha, smoothstep(0.1, 0.5, shoreD)) * smoothstep(-0.8, -0.5, shoreD);
} else {
  vec4 slow = texture2D(uWaves, P * 0.021 + uTime * vec2(0.0016, 0.0011)); // large patches (G), slow drift
  float patchN = slow.g - 0.5;
  // The bank: frayed by the pattern, the water breathes a little up and down the sand
  float breathe = sin(uTime * 0.8 + patchN * 14.0 + P.x * 0.23 - P.y * 0.17);
  float edge = shoreD + patchN * 0.3 - 0.055 * breathe;
  // Colour: shallow turquoise, blue-green, deep; soft patches with a painted border instead of an even gradient
  float body = smoothstep(0.0, 1.0, clamp(depth * 0.55 + shoreD * 0.13, 0.0, 1.0) + patchN * 0.55);
  float abyss = smoothstep(1.1, 3.4, depth + patchN * 1.6);
#if WATER_DETAIL
  vec2 drift = vec2(0.10, 0.07);
  vec2 v = field.ba * 0.9 * smoothstep(0.0, 1.2, shoreD) + drift;
  vec4 near = wFlow(P, v, 0.17, 0.0);
  vec4 cross2 = texture2D(uWaves, P.yx * vec2(-0.105, 0.12) + uTime * vec2(0.006, -0.004));
#else
  vec4 near = texture2D(uWaves, wAcross(P) * vec2(0.1, 0.14) + (slow.gg - 0.5) * 0.15 - uTime * vec2(0.004, 0.011));
  vec4 cross2 = slow;
#endif
  col = mix(uShallow, uMid, smoothstep(0.12, 0.55, body));
  col = mix(col, uDeep, smoothstep(0.5, 1.0, body) * 0.8 + abyss * 0.2);
  col = mix(col, uDeep * vec3(0.62, 0.72, 0.8), abyss * 0.75);
  col *= 1.0 + patchN * 0.22;
  // Light on the ground of the shallows: a net of soft lines
  float net = near.r * smoothstep(0.35, 0.65, slow.g + near.g * 0.3 - 0.1) * (1.0 - body * 0.8);
#if WATER_DETAIL
  net = min(near.r * 0.45 + cross2.r * 0.35 + near.r * cross2.r * 1.5, 1.0) * smoothstep(0.3, 0.6, near.g * 0.6 + slow.g * 0.5);
#endif
#if WATER_DETAIL
  // only where the ground is seen: on deep water it would lie there like a net
  col += (uFoam - col) * net * net * 0.2 * mix(1.0, 0.0, smoothstep(0.05, 0.4, body)) * smoothstep(0.02, 0.35, edge);
#else
  col += (uFoam - col) * net * 0.27 * mix(1.0, 0.14, smoothstep(0.2, 0.62, body)) * smoothstep(0.02, 0.35, edge);
#endif
  // Drawn crests: short light strokes on open water, each with a dark stroke below
#if WATER_DETAIL
  // Strokes lie across the picture. The pattern itself stays where it is: there are two, at right angles, and the one that
  // stands upright in the picture fades out; seen aslant both are faint, so that they never cross
  float across = abs(viewMatrix[0][0] * ${SWELL.z} + viewMatrix[2][0] * ${-SWELL.x});
  vec4 w1 = vec4(near.gg, cross2.g, slow.g);
  vec2 strokes = vec2(0.0);
  float lie = smoothstep(0.68, 0.94, across), stand = smoothstep(0.68, 0.94, sqrt(max(1.0 - across * across, 0.0)));
  if (lie > 0.0) strokes = wStrokes(wAcross(P), w1, patchN) * lie;
  if (stand > 0.0) strokes = max(strokes, wStrokes(wAcross(P).yx * vec2(1.0, -1.0) + 11.0, w1, patchN) * stand);
  strokes *= smoothstep(0.5, 1.4, shoreD);
  col = mix(col, uDeep * 0.8, strokes.y * 0.28);
  col = mix(col, mix(uShallow, uFoam, 0.55), strokes.x * 0.55);
#else
  col = mix(col, uShallow, near.b * smoothstep(0.5, 1.4, shoreD) * smoothstep(0.36, 0.56, slow.g) * 0.8
    * mix(0.3, 1.0, smoothstep(0.5, 0.85, abs(viewMatrix[0][0] * ${SWELL.z} + viewMatrix[2][0] * ${-SWELL.x})))); // pale where they stand upright in the picture
#endif
  float bubble = near.a;
#if WATER_DETAIL
  // Lines of foam roll in, sharp in front and torn behind; one that arrives runs up the bank as a thin sheet (puddles.js)
  float turn = fract((edge + (bubble - 0.5) * 0.05 + (near.g - 0.5) * 0.3) / ${WAVE_GAP.toFixed(2)} + uTime / ${BEAT_S.toFixed(1)} + shoreOwn(P));
  float line = smoothstep(0.0, 0.035, turn) * (1.0 - smoothstep(0.035, 0.24, turn));
  float torn = smoothstep(0.36, 0.6, cross2.g * 0.8 + slow.g * 0.2) * (0.55 + 0.45 * smoothstep(0.25, 0.6, bubble + 0.5 * near.r));
  float foam = line * torn * (1.0 - smoothstep(0.5, 2.3, edge)) * smoothstep(-0.02, 0.1, edge) * smoothstep(0.7, 2.2, depth + shoreD) * 0.85;
  // the wave itself: a little lighter just before the foam
  col = mix(col, uShallow, (1.0 - smoothstep(0.0, 0.3, 1.0 - turn)) * (1.0 - smoothstep(0.4, 1.8, edge)) * 0.3);
#else
  // Foam: a seam at the bank, behind it lines that roll towards it and break up
  float seamW = 0.13 + patchN * 0.16 + 0.03 * breathe;
  float foam = 1.0 - smoothstep(seamW * 0.45, seamW, edge + (0.5 - bubble) * 0.12);
  float roll = fract(edge * 1.05 + uTime * 0.13 + patchN * 1.3);
  float line = smoothstep(0.0, 0.05, roll) * (1.0 - smoothstep(0.05, 0.19, roll));
  float gaps = smoothstep(0.4, 0.62, near.g + (bubble - 0.5) * 0.35);
  foam = max(foam, line * gaps * (1.0 - smoothstep(0.35, 1.35, edge)) * smoothstep(0.06, 0.2, edge) * 0.8);
#endif
#if WATER_DETAIL
  // fast water: torn white streaks
  float fast = smoothstep(0.55, 0.95, length(field.ba)) * smoothstep(0.3, 1.0, shoreD);
  foam = max(foam, fast * smoothstep(0.62, 0.85, near.r * 0.5 + near.g * 0.6 + cross2.g * 0.25 - 0.1) * 0.35);
  // Sparkles: small stars that light up and go out where the sun is reflected
  if (uRain < 0.5) {
    vec2 sc = P * 0.95, si = floor(sc);
    float sh = wHash(si);
    vec2 so = fract(sc) - 0.5 - (vec2(sh, wHash(si + 9.0)) - 0.5) * 0.55;
    float tw = max(0.0, sin(uTime * (0.9 + sh) + sh * 40.0));
    float r = 0.04 + 0.11 * tw;
    float star = max(0.0, 1.0 - (abs(so.x) + abs(so.y)) / (r * 0.55)) + max(0.0, 1.0 - (abs(so.x) * 7.0 + abs(so.y)) / r) + max(0.0, 1.0 - (abs(so.x) + abs(so.y) * 7.0) / r);
    wSpark = min(star, 1.0) * smoothstep(0.72, 0.95, tw) * step(0.6, wHash(si + 3.0)) * smoothstep(0.35, 0.8, shoreD);
  }
#endif
#if WATER_DETAIL
  if (uRain > 0.5) {
    // drops draw rings, seen as a light and a dark side; from far away only a slight roughness remains
    float eye = distance(cameraPosition, vWPos), fine = 1.0 - smoothstep(16.0, 34.0, eye);
    vec2 ring = dropRing(P.yx * 0.95 + 0.4, uTime) * (1.0 - smoothstep(30.0, 60.0, eye));
    if (fine > 0.0) ring += (dropRing(P * 1.7, uTime) + dropRing(P.yx * 2.7 + 7.7, uTime * 1.1)) * fine;
    float k = dot(ring, vec2(0.75, 0.55)) * smoothstep(-0.05, 0.25, edge);
    col = k > 0.0 ? mix(col, uSky, min(k * 0.75, 0.8)) : col * (1.0 + k * 0.4);
  }
#else
  if (uRain > 0.5) col += (uFoam - col) * 0.55 * smoothstep(0.0, 0.3, edge) * max(wRings(P * 1.3, uTime), wRings(P * 1.9 + 3.3, uTime * 1.13));
#endif
  col = mix(col, uFoam, clamp(foam, 0.0, 1.0));
  // the sky at a flat viewing angle
  float flatView = 1.0 - normalize(cameraPosition - vWPos).y;
  col = mix(col, uSky, flatView * flatView * flatView * 0.45 * (1.0 - foam));
#if WATER_DETAIL
  // Clear at the bank: the ground shows until the water is deep enough. It begins with nothing, the sheet on the sand goes on
  float way = max(depth, 0.0) * 1.5 + max(edge, 0.0) * 0.42;
  float opaque = (1.0 - exp(-way * 1.6)) * mix(1.0, 1.25, flatView * flatView);
  alpha = max(min(opaque, 0.96), foam * 0.95) * smoothstep(-0.02, 0.12, edge) * smoothstep(0.02, 0.16, depth);
#else
  float opaque = mix(0.42, 0.95, smoothstep(0.0, 0.6, depth * 0.6 + shoreD * 0.14));
  opaque = max(opaque, foam * 0.95);
  // Wet sand where the water has just been
  float inWater = smoothstep(-0.015, 0.035, edge);
  float wet = 0.3 * smoothstep(-0.4, -0.02, edge);
  alpha = max(opaque * inWater, wet);
  col = mix(vec3(0.17, 0.11, 0.055), col, inWater);
#endif
}
diffuseColor.rgb = col;
// beyond the terrain there is no ground under the sea
alpha = max(alpha, smoothstep(2.2, 2.9, depth));
// far away the glitter would only flicker, and the shadows of the clouds lie there like a pattern: the sea calms down
wSpark *= 1.0 - smoothstep(70.0, 150.0, wEye);
if (wEye > 100.0) diffuseColor.rgb /= mix(1.0, mix(1.0, kCloudSun(), 0.6), smoothstep(100.0, 210.0, wEye));
diffuseColor.a = alpha;
if (alpha < 0.004) discard;
`;

export class Water {
  /**
   * @param {import('./terrain.js').Terrain} terrain
   * @param {import('./quality.js').QualitySettings} quality
   */
  constructor(terrain, quality) {
    this.terrain = terrain;
    const f = buildField(terrain);
    this.field = f;
    const fieldTex = new THREE.DataTexture(f.data, f.w, f.h, THREE.RGBAFormat, THREE.HalfFloatType);
    fieldTex.magFilter = fieldTex.minFilter = THREE.LinearFilter;
    fieldTex.needsUpdate = true;
    this.fieldTex = fieldTex;
    const size = quality.waterDetail ? 256 : 128;
    const waves = new THREE.DataTexture(wavePattern(size), size, size, THREE.RGBAFormat);
    waves.wrapS = waves.wrapT = THREE.RepeatWrapping;
    waves.magFilter = THREE.LinearFilter; waves.minFilter = THREE.LinearMipmapLinearFilter;
    waves.generateMipmaps = true;
    waves.anisotropy = quality.waterDetail ? 4 : 1;
    waves.needsUpdate = true;
    this.waveTex = waves;

    const color = () => ({ value: new THREE.Color() });
    // the ground draws the run-up of the waves from the same map and clock (puddles.js)
    const g = terrain.uniforms;
    g.uField.value = fieldTex; g.uFieldAt.value.set(-f.M, -f.M); g.uFieldSize.value.set(f.W, f.H); g.uShoreOn.value = quality.waterDetail ? 1 : 0;
    this.uniforms = {
      uTime: { value: 0 }, uIce: { value: 0 }, uRain: { value: 0 },
      uField: { value: fieldTex }, uWaves: { value: waves },
      uOrigin: { value: new THREE.Vector2(-f.M, -f.M) }, uSize: { value: new THREE.Vector2(f.W, f.H) },
      uShallow: color(), uMid: color(), uDeep: color(), uFoam: color(), uSky: color(),
      uSunDir: { value: new THREE.Vector3(0.55, 0.72, 0.42).normalize() }, uSunColor: { value: new THREE.Color(0xfff2d6) },
    };
    // Lambert: the painted colours carry the look, reflections of the sky only made grey smudges – and it is cheaper
    const mat = new THREE.MeshLambertMaterial({ color: 0xffffff, transparent: true, depthWrite: false });
    const detail = quality.waterDetail ? 1 : 0;
    mat.defines = { WATER_DETAIL: detail };
    const u = this.uniforms;
    mat.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, u);
      shader.vertexShader = shader.vertexShader
        .replace('#include <common>', `#include <common>\n${VERT_PARS}`)
        .replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\nvWPos = (modelMatrix * vec4(transformed, 1.0)).xyz;');
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', `#include <common>\n${PARS}`)
        .replace('#include <map_fragment>', COLOUR)
        .replace('#include <dithering_fragment>', `#include <dithering_fragment>
#ifdef KFOW
wSpark *= kFowShade; // no glitter in the fog of war
#endif
gl_FragColor = vec4(gl_FragColor.rgb + uSunColor * wSpark, max(gl_FragColor.a, wSpark));`);
    };
    mat.customProgramCacheKey = () => `kronland-water-${detail}`;
    this.material = mat;
    const m = new THREE.Mesh(waterPlane(f), mat);
    m.position.set(terrain.W / 2, terrain.surfaceY, terrain.H / 2);
    m.renderOrder = 2;
    m.name = 'water';
    this.mesh = m;
    /** The sea beyond this plane */
    this.far = new FarSea(mat, f, terrain.surfaceY);
    /** Water lilies, stones and foam rings */
    this.decor = new WaterDecor(this, quality);
    this.setWeather('summer');
  }

  /** Distance to the bank in tiles at a world position (positive = water). */
  shoreAt(x, z) {
    const f = this.field;
    const i = Math.max(0, Math.min(f.w - 1, Math.floor((x + f.M) * RES))), j = Math.max(0, Math.min(f.h - 1, Math.floor((z + f.M) * RES)));
    return Math.min(MAX_SHORE, f.shore[j * f.w + i]);
  }

  /** @param {number} t seconds @param {Map<number, THREE.Object3D>} [buildings] drawn buildings (foam around bridge piers) */
  update(t, buildings) {
    this.uniforms.uTime.value = t;
    this.terrain.uniforms.uShoreTime.value = t % SHORE_TURN;
    if (buildings) this.decor.syncBridges(buildings);
  }

  /** @param {'summer'|'winter'|'rain'} state */
  setWeather(state) {
    const u = this.uniforms, look = WATER_LOOK[state] ?? WATER_LOOK.summer;
    u.uIce.value = state === 'winter' ? 1 : 0;
    u.uRain.value = state === 'rain' ? 1 : 0;
    u.uShallow.value.setHex(look.shallow); u.uMid.value.setHex(look.mid); u.uDeep.value.setHex(look.deep);
    u.uFoam.value.setHex(look.foam); u.uSky.value.setHex(look.sky);
    this.decor.setWinter(state === 'winter');
  }

  dispose() {
    this.mesh.geometry.dispose();
    this.far.dispose();
    this.material.dispose();
    this.fieldTex.dispose();
    if (this.terrain.uniforms.uField.value === this.fieldTex) { this.terrain.uniforms.uField.value = null; this.terrain.uniforms.uShoreOn.value = 0; }
    this.waveTex.dispose();
    this.decor.dispose();
  }
}
