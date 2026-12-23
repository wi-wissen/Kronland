// Water in the painted look of the buildings: colour from shallow turquoise to deep blue-green, drawn waves, foam that laps
// at the bank, sparkles in the sun, rivers that flow, rings in the rain. In winter ice: motionless, clear blue with cracks
// and frost, snow drifted onto its edge (easy to tell from snow, see iceColour).
//
// One flat plane, one draw call per visible tile chunk. Everything about the bank comes from two small maps computed at
// the start (waterField.js): a field map (depth, rounded distance to the bank, flow) and a tileable pattern texture. The
// plane lies a little above the geometric water line of the terrain, and the shader decides by the distance to the bank
// where the water ends: a round, frayed edge without tile steps, also on the coarse terrain mesh of the low level.

import * as THREE from 'three';
import { shoreDistance, flowField, wavePattern, MAX_SHORE } from './waterField.js';
import { vnoise } from './noise.js';
import { WaterDecor } from './waterDecor.js';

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
  const half = THREE.DataUtils.toHalfFloat, data = new Uint16Array(w * h * 4);
  const mw = terrain.W, mh = terrain.H;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const k = y * w + x;
    const tx = Math.max(0, Math.min(mw - 1, Math.floor((x + 0.5) / RES - M))), tz = Math.max(0, Math.min(mh - 1, Math.floor((y + 0.5) / RES - M)));
    data[k * 4] = half(Math.max(0, Math.min(6, -level[k])));
    data[k * 4 + 1] = half(shore[k]);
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
// Rings of falling drops: one drop per cell and period
float wRings(vec2 p, float t) {
  vec2 c = floor(p);
  float h = wHash(c), k = t * 0.9 + h * 7.0, n = floor(k), a = k - n;
  vec2 o = vec2(wHash(c + n), wHash(c + n + 5.7)) * 0.5 + 0.25;
  float d = length(fract(p) - o) - a * 0.24;
  return (1.0 - smoothstep(0.012, 0.035 + a * 0.02, abs(d))) * (1.0 - a) * step(0.35, h);
}
// Ice in winter: clear and blue, clearly darker than snow – where the ice ends one must be able to see (thaw drowns
// whoever stands on it). All without time: ice does not move. Colours linear (screen colour in the comment).
vec3 iceColour(vec2 q, float depth, float d) {
  // Depth shines through: shallow light turquoise, deep dark blue
  vec3 ice = mix(vec3(0.15, 0.36, 0.55), vec3(0.03, 0.12, 0.30), smoothstep(0.05, 1.6, depth)); // #6ba1c4 → #30628f
  ice = mix(ice, vec3(0.015, 0.06, 0.18), smoothstep(2.0, 5.0, depth));                          // #1f4676
  // matte, frosted patches next to clear spots
  float frost = smoothstep(0.5, 0.85, wNoise(q * 0.22 + 3.7)) * 0.45 + smoothstep(0.6, 0.9, wNoise(q * 0.9)) * 0.15;
  ice = mix(ice, vec3(0.5, 0.68, 0.8), frost);                                                  // #bcd8e7
  // Cracks: white fracture lines between large floes, finer ones only in places; next to them a dark edge
  vec2 qw = q + (vec2(wNoise(q * 0.8), wNoise(q * 0.8 + 4.2)) - 0.5) * 0.6; // fracture edges slightly bent
  float big = iCell(qw * 0.3), fine = iCell(qw * 1.1 + 5.0);
  float cr = max((1.0 - smoothstep(0.0, 0.032, big)) * (0.55 + 0.45 * wNoise(q * 0.5 + 2.0)),
                 (1.0 - smoothstep(0.0, 0.035, fine)) * smoothstep(0.55, 0.75, wNoise(q * 0.4 + 9.0)) * 0.55);
  float crDark = (1.0 - smoothstep(0.04, 0.16, big)) * 0.2;
  ice = mix(ice * (1.0 - crDark), vec3(0.85, 0.93, 1.0), cr * 0.85);
  // trapped air bubbles (round, scattered, only visible up close)
  vec2 bc = fract(q * 6.0) - 0.5;
  float bub = step(0.97, wHash(floor(q * 6.0))) * (1.0 - smoothstep(0.12, 0.22, length(bc))) * smoothstep(0.3, 0.6, depth);
  ice = mix(ice, vec3(0.8, 0.9, 1.0), bub * 0.5);
  // snow drifted from the bank onto the edge of the ice
  float drift = d - 0.12 - 0.34 * wNoise(q * 0.7 + 1.3) - 0.12 * wNoise(q * 3.1);
  ice = mix(ice, vec3(0.62, 0.8, 0.9), (1.0 - smoothstep(0.05, 0.45, drift)) * 0.45);
  return mix(vec3(0.8, 0.85, 0.92), ice, smoothstep(-0.04, 0.08, drift));
}`;

const COLOUR = `
vec4 field = texture2D(uField, (vWPos.xz - uOrigin) / uSize);
float depth = field.r, shoreD = field.g;
vec2 P = vWPos.xz;
float wSpark = 0.0;
vec3 col;
float alpha;
if (uIce > 0.5) {
  col = iceColour(P, depth, shoreD);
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
  vec4 near = texture2D(uWaves, vec2(P.x * 0.8 - P.y * 0.6, P.y * 0.8 + P.x * 0.6) * vec2(0.1, 0.14) + (slow.gg - 0.5) * 0.15 + uTime * vec2(0.004, 0.011));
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
  col += (uFoam - col) * net * 0.27 * mix(1.0, 0.14, smoothstep(0.2, 0.62, body)) * smoothstep(0.02, 0.35, edge);
  // Drawn crests: short light strokes on open water, each with a dark stroke below
#if WATER_DETAIL
  vec2 cuv = vec2(P.x * 0.8 - P.y * 0.6, P.y * 0.8 + P.x * 0.6); // across the view of the start camera
  cuv += (near.gg - 0.5) * 0.35;
  vec2 cs = vec2(0.085, 0.13), cm = uTime * vec2(0.004, 0.011);
  float swell = 0.5 + 0.5 * sin(cuv.y * 0.9 + uTime * 0.7 + patchN * 9.0);
  float crest = texture2D(uWaves, cuv * cs + cm).b;
  float crestLow = texture2D(uWaves, cuv * cs + cm - vec2(0.0, 0.016)).b;
  // in groups with calm water between them, so that the repetition of the pattern does not show
  float crestOn = smoothstep(0.5, 1.4, shoreD) * (0.25 + 0.75 * swell) * smoothstep(0.36, 0.6, cross2.g * 0.6 + slow.g * 0.4);
  col = mix(col, uDeep * 0.8, crestLow * crestOn * 0.28);
  col = mix(col, mix(uShallow, uFoam, 0.55), crest * crestOn * 0.55);
#else
  col = mix(col, uShallow, near.b * smoothstep(0.5, 1.4, shoreD) * smoothstep(0.36, 0.56, slow.g) * 0.8);
#endif
  // Foam: a seam at the bank, behind it lines that roll towards it and break up
  float bubble = near.a;
  float seamW = 0.13 + patchN * 0.16 + 0.03 * breathe;
  float foam = 1.0 - smoothstep(seamW * 0.45, seamW, edge + (0.5 - bubble) * 0.12);
  float roll = fract(edge * 1.05 + uTime * 0.13 + patchN * 1.3);
  float line = smoothstep(0.0, 0.05, roll) * (1.0 - smoothstep(0.05, 0.19, roll));
#if WATER_DETAIL
  float gaps = smoothstep(0.42, 0.62, cross2.g + (bubble - 0.5) * 0.35);
#else
  float gaps = smoothstep(0.4, 0.62, near.g + (bubble - 0.5) * 0.35);
#endif
  foam = max(foam, line * gaps * (1.0 - smoothstep(0.35, 1.35, edge)) * smoothstep(0.06, 0.2, edge) * 0.8);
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
  if (uRain > 0.5) col += (uFoam - col) * 0.55 * smoothstep(0.0, 0.3, edge) * max(wRings(P * 1.3, uTime), wRings(P * 1.9 + 3.3, uTime * 1.13));
  col = mix(col, uFoam, clamp(foam, 0.0, 1.0));
  // the sky at a flat viewing angle
  float flatView = 1.0 - normalize(cameraPosition - vWPos).y;
  col = mix(col, uSky, flatView * flatView * flatView * 0.45 * (1.0 - foam));
  float opaque = mix(0.42, 0.95, smoothstep(0.0, 0.6, depth * 0.6 + shoreD * 0.14));
  opaque = max(opaque, foam * 0.95);
  // Wet sand where the water has just been
  float inWater = smoothstep(-0.015, 0.035, edge);
  float wet = 0.3 * smoothstep(-0.4, -0.02, edge);
  alpha = max(opaque * inWater, wet);
  col = mix(vec3(0.17, 0.11, 0.055), col, inWater);
}
diffuseColor.rgb = col;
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
    this.material.dispose();
    this.fieldTex.dispose();
    this.waveTex.dispose();
    this.decor.dispose();
  }
}
