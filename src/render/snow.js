// Weather on buildings. Snow cover in winter: surfaces facing up (roofs, wall tops, scaffolding boards) turn white, walls stay
// free. Shader addition on a copy of the material (the shared model materials are also used by things that must not
// get snow: resource piles, figures). One shared uniform (`snowUniforms.uBldSnow`, 0…1) lets the snow settle and
// thaw; charred buildings lose it (`userData.snowMelt`, set by the renderer), the player colour stays free.
// Same shader: wet roofs in the rain (uBldWet) and light in the windows when the day is dark (uLamp).

import * as THREE from 'three';

/** Amount of snow on all buildings, 0 (none) … 1 (winter). */
export const snowUniforms = {
  uBldSnow: { value: 0 },
  /** Wetness of roofs and wall tops, 0…1 (rain) */
  uBldWet: { value: 0 },
  /** Light in the windows, 0…1 */
  uLamp: { value: 0.25 },
};
/** Light in the windows per weather. */
export const LAMPS = { summer: 0.25, rain: 1, winter: 0.7 };

/** Seconds until the snow has settled or thawed after a change of weather. */
export const SNOW_SETTLE_S = 5;

const mats = new WeakMap();
const snowy = new WeakSet();
/** Copies of the materials with snow (for Renderer.dispose). */
export const snowMaterials = [];

const PARS = '\nattribute float aFoot; varying vec3 vSnowP; varying vec3 vSnowN; varying float vSnowH;';
const VERT = `
vSnowP = (modelMatrix * vec4(transformed, 1.0)).xyz;
vSnowH = vSnowP.y - modelMatrix[3].y + aFoot * length(modelMatrix[1].xyz); // height above the ground of the building
{
  // normal to world space; divided by the squared scale so that squashed models (house growing on the site) keep their slope
  mat3 sm = mat3(modelMatrix);
  vSnowN = sm * (objectNormal / max(vec3(dot(sm[0], sm[0]), dot(sm[1], sm[1]), dot(sm[2], sm[2])), 1e-6));
}`;
const FRAG_PARS = `
uniform float uBldSnow; uniform float uSnowMelt; uniform float uBldWet; uniform float uLamp;
varying vec3 vSnowP; varying vec3 vSnowN; varying float vSnowH;
float kSnowHash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float kSnowNoise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(kSnowHash(i), kSnowHash(i + vec2(1.0, 0.0)), f.x), mix(kSnowHash(i + vec2(0.0, 1.0)), kSnowHash(i + vec2(1.0, 1.0)), f.x), f.y);
}`;
/** @param {boolean} team material with player colour (models.js teamMaterial sets kTeamW) */
const frag = (team) => `
if (uBldSnow > 0.001) {
  float up = normalize(vSnowN).y, melt = (1.0 - uSnowMelt)${team ? ' * (1.0 - kTeamW)' : ''}, straw = 0.0, leaf = 0.0, tile = 0.0, cloth = 0.0, foot = step(-0.02, vSnowH) * step(vSnowH, 0.25);
  // By the painted colour: straw is rough and holds a little more snow on slopes; leaves in gardens and on trees at the house
  // are frosted, no summer green in the snow
  vec3 sc = diffuseColor.rgb;
  if (sc.g > sc.r * 1.05) {
    leaf = smoothstep(1.05, 1.4, sc.g / max(sc.r, 0.01)) * smoothstep(1.3, 2.2, sc.g / max(sc.b, 0.01)) * uBldSnow * melt;
    diffuseColor.rgb = mix(sc, vec3(dot(sc, vec3(0.3, 0.6, 0.1))) * vec3(1.25, 1.1, 0.95) + 0.06, leaf * 0.9);
  } else if (up > 0.1) {
    // r: green and blue against red. Awnings are a pure yellow without any blue: cloth sheds the snow, the stall stays yellow
    // and white. Red tiles let it slide in patches, so that the village keeps its warm roofs
    vec2 r = sc.gb / max(sc.r, 0.01);
    cloth = (1.0 - smoothstep(0.025, 0.045, r.y)) * smoothstep(0.5, 0.75, sc.r) * smoothstep(0.35, 0.45, r.x);
    straw = smoothstep(0.55, 0.8, 1.0 - r.y) * smoothstep(0.42, 0.58, r.x) * smoothstep(0.1, 0.3, sc.r);
    tile = (1.0 - smoothstep(0.18, 0.28, r.x)) * smoothstep(0.1, 0.25, sc.r);
  }
  // nothing lies on a wall: no noise for it
  if (up > 0.06 || leaf + foot > 0.0) {
    // ragged edge: coarse and fine patches in world space
    float coarse = kSnowNoise(vSnowP.xz * 3.1 + vSnowP.y * 1.7), n = coarse * 0.65 + kSnowNoise(vSnowP.xz * 9.7 - vSnowP.y * 4.3) * 0.35;
    // settles on the flattest spots first
    float k = smoothstep(0.38, 0.62, up + (n - 0.5) * 0.4 + 0.14 * straw - 0.13 * tile + 0.4 * leaf - (1.0 - uBldSnow) * 0.9) * melt;
    k *= 1.0 - 0.9 * cloth;
    // hardly any down in a pit, otherwise the hole disappears in the white
    k *= mix(0.12, 1.0, smoothstep(-0.55, -0.05, vSnowH));
    // thin where people live and work: goods on the stalls, benches and steps keep their colour
    k *= mix(mix(0.45, 1.0, leaf), 1.0, smoothstep(0.45, 0.85, vSnowH));
    // blown against the foot of the walls, higher here, lower there
    float heap = 0.05 + 0.18 * smoothstep(0.35, 0.8, coarse);
    k = max(k, foot * (1.0 - smoothstep(heap * 0.7, heap, vSnowH)) * smoothstep(-0.3, 0.0, up) * uBldSnow * melt);
    // thinner on slopes: tiles and thatch still show through
    diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.93, 0.96, 1.0), k * mix(0.72, 0.95, smoothstep(0.7, 0.95, up)));
  }
}`;

/**
 * Lit panes, lanterns and fire. The mask of the model (red in the roughness picture, scripts/asset-gen/relief) says where. Models
 * without a mask: only panes are both exactly upright and evenly painted in this warm yellow (thatch leans, sunflowers have less
 * blue). Before the snow, on the painted colour.
 */
const LAMP = `
float kLamp = 0.0;
if (uLamp > 0.0) {
#ifndef USE_ROUGHNESSMAP
  vec3 c = sqrt(diffuseColor.rgb);
  kLamp = smoothstep(0.74, 0.9, c.r) * smoothstep(0.42, 0.6, c.g) * (1.0 - smoothstep(0.88, 0.94, c.g)) * smoothstep(0.26, 0.4, c.r - c.b)
    * smoothstep(0.14, 0.26, c.b) * (1.0 - smoothstep(0.05, 0.14, abs(normalize(vSnowN).y))) * uLamp * (1.0 - uSnowMelt);
#endif
}`;
/** The same from the mask, after the roughness was read: one look at the picture serves light, roughness and metal. */
const MASK = `
#ifdef USE_ROUGHNESSMAP
kLamp = smoothstep(0.08, 0.8, texelRoughness.r) * uLamp * (1.0 - uSnowMelt);
#endif`;
const METAL = `
#ifdef USE_ROUGHNESSMAP
float metalnessFactor = metalness * texelRoughness.b;
#else
#include <metalnessmap_fragment>
#endif`;
/** Rain: darker and smooth where water lies, so that roofs mirror the sky. */
const WET = `
if (uBldWet > 0.0) {
  float kWet = uBldWet * smoothstep(0.1, 0.55, normalize(vSnowN).y);
  roughnessFactor = mix(roughnessFactor, 0.3, kWet * 0.85);
  diffuseColor.rgb *= 1.0 - 0.18 * kWet;
}`;

/** Add the snow to a compiled shader (exported for tests). */
export function injectSnow(shader, material) {
  shader.uniforms.uBldSnow = snowUniforms.uBldSnow;
  shader.uniforms.uBldWet = snowUniforms.uBldWet;
  shader.uniforms.uLamp = snowUniforms.uLamp;
  shader.uniforms.uSnowMelt = (material.userData.snowMelt ??= { value: 0 });
  shader.vertexShader = shader.vertexShader
    .replace('#include <common>', `#include <common>${PARS}`)
    .replace('#include <project_vertex>', `#include <project_vertex>${VERT}`);
  // after map, vertex colour and player colour, before lighting
  shader.fragmentShader = shader.fragmentShader
    .replace('#include <common>', `#include <common>${FRAG_PARS}`)
    .replace('#include <alphatest_fragment>', `${LAMP}${frag(shader.fragmentShader.includes('kTeamW'))}\n#include <alphatest_fragment>`)
    .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>${MASK}${WET}`)
    .replace('#include <metalnessmap_fragment>', METAL)
    .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance += diffuseColor.rgb * vec3(3.0, 1.55, 0.42) * kLamp;');
}

/**
 * Material with snow cover (cached per source material), or the original where snow is not possible.
 * @param {THREE.Material} src
 */
export function snowMaterial(src) {
  if (!src || snowy.has(src)) return src;
  if (!(src.isMeshStandardMaterial || src.isMeshLambertMaterial || src.isMeshPhongMaterial)) return src;
  if (mats.has(src)) return mats.get(src);
  const m = src.clone();
  const prev = src.onBeforeCompile;
  const prevKey = src.customProgramCacheKey();
  // `this`: also copies of this material (damage, fading ruins) get their own melt value
  m.onBeforeCompile = function (s, r) {
    prev.call(this, s, r);
    injectSnow(s, this);
  };
  m.customProgramCacheKey = () => `${prevKey}|ksnow7`;
  mats.set(src, m);
  snowy.add(m);
  snowMaterials.push(m);
  return m;
}

/**
 * Compressed meshes have their origin in their middle, not on the ground: tell the shader how far above the foot of the object it
 * lies (attribute aFoot, in units of the mesh; missing = 0). Once per geometry, copies of a model share it.
 * @param {THREE.Object3D} obj
 */
export function measureFoot(obj) {
  obj?.updateWorldMatrix?.(true, true);
  const inv = obj?.matrixWorld?.clone().invert(), m4 = new THREE.Matrix4();
  obj?.traverse?.((o) => {
    const g = o.geometry;
    if (!o.isMesh || !g?.attributes.position || g.attributes.aFoot) return;
    m4.multiplyMatrices(inv, o.matrixWorld);
    const e = m4.elements, up = Math.hypot(e[4], e[5], e[6]);
    if (Math.abs(e[13]) < 0.01 || up < 1e-9) return;
    g.setAttribute('aFoot', new THREE.BufferAttribute(new Float32Array(g.attributes.position.count).fill(e[13] / up), 1));
  });
}

/** Replace all materials of an object with the snowy ones (geometry stays shared). */
export function snowObject(obj) {
  measureFoot(obj);
  obj?.traverse?.((o) => {
    if (!o.isMesh || o.userData.noSnow) return;
    o.material = Array.isArray(o.material) ? o.material.map(snowMaterial) : snowMaterial(o.material);
  });
  return obj;
}

/** Let a copy of a snowy material lose its snow (0 = full snow … 1 = none), e.g. charred buildings. */
export function setSnowMelt(material, melt) {
  (material.userData.snowMelt ??= { value: 0 }).value = THREE.MathUtils.clamp(melt, 0, 1);
}

/**
 * Next amount of snow on the way to the target (linear, SNOW_SETTLE_S for the whole way).
 * @param {number} value @param {number} target @param {number} dt seconds
 */
export function settleSnow(value, target, dt) {
  const step = dt / SNOW_SETTLE_S;
  return value < target ? Math.min(target, value + step) : Math.max(target, value - step);
}
