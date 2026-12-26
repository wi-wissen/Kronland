// Cloth in the wind: flags, pennants, laundry. A node of a building model with `extras.wave = { dir, amount, when? }` has its
// origin at the pole; `dir` points to the free end (own space of the node), `amount` is the swing in tiles. The motion
// happens in the vertex shader (also in the shadow), so it costs nothing on the CPU and stops with the game time.
// All cloth hangs in the one wind of wind.js: flags (nodes named flag…, banner…) fly from their pole with the wind however the
// house is turned, laundry and awnings are pushed to its side; both stronger in a gust.

import * as THREE from 'three';
import { WIND_GLSL, windUniforms } from './wind.js';

/** Shared clock (seconds of animation time, set once per frame by the renderer). */
export const waveUniforms = { uWaveTime: { value: 0 } };

/** Waves along the cloth (radians per length) and their speed (radians per second): a slow one and a faster ripple. */
export const WAVE = { k1: 5.2, w1: 4.6, k2: 9.7, w2: 7.3, ripple: 0.3 };

/**
 * Sideways offset of the cloth in units of `amount` (the shader computes the same).
 * @param {number} t place along the cloth: 0 = at the pole (fixed), 1 = free end @param {number} time seconds @param {number} [phase]
 */
export function waveOffset(t, time, phase = 0) {
  const e = t * (1.6 - 0.6 * t);
  return e * (Math.sin(WAVE.k1 * t - WAVE.w1 * time + phase) + WAVE.ripple * Math.sin(WAVE.k2 * t - WAVE.w2 * time + phase * 1.7)) / (1 + WAVE.ripple);
}

/** Cloth on a pole that turns with the wind, by the name of its node; everything else is tied at both ends or hangs. */
export const flies = (name) => /^(flag|banner)/.test(name ?? '');
/** The same for a node: a banner that hangs down from a bar does not turn. @param {THREE.Object3D} node with world matrix */
export const flyingNode = (node) => flies(node.name) && Math.abs(new THREE.Vector3().copy(node.userData.wave.dir).transformDirection(node.matrixWorld).y) < 0.5;

const UP = new THREE.Vector3(0, 1, 0);

/**
 * Give the meshes below every wave node the attribute aWave (xyz = full sideways swing in mesh space, w = place along the
 * cloth 0…1), and aFly: length of a flying cloth as a multiple of that swing (0: does not turn). Once per loaded model. @param {THREE.Object3D} root @returns {number} number of meshes
 */
export function prepareWaves(root) {
  let n = 0;
  root.updateMatrixWorld(true);
  root.traverse((node) => {
    const w = node.userData.wave;
    if (!w) return;
    const dir = new THREE.Vector3().copy(w.dir).normalize(), side = new THREE.Vector3().crossVectors(dir, UP).normalize();
    const inv = node.matrixWorld.clone().invert(), p = new THREE.Vector3(), list = [];
    let len = 1e-6;
    node.traverse((m) => {
      if (!m.isMesh) return;
      const pos = m.geometry.attributes.position, toNode = new THREE.Matrix4().multiplyMatrices(inv, m.matrixWorld), t = new Float32Array(pos.count);
      for (let i = 0; i < pos.count; i++) len = Math.max(len, t[i] = p.fromBufferAttribute(pos, i).applyMatrix4(toNode).dot(dir));
      list.push({ m, t, toNode });
    });
    for (const { m, t, toNode } of list) {
      // full swing: tiles → node → mesh (compressed meshes carry a scale)
      const s = side.clone().transformDirection(toNode.clone().invert()).multiplyScalar(w.amount / m.matrixWorld.getMaxScaleOnAxis());
      const fly = flyingNode(node) ? (len * node.matrixWorld.getMaxScaleOnAxis()) / w.amount : 0;
      const a = new Float32Array(t.length * 4);
      for (let i = 0; i < t.length; i++) a.set([s.x, s.y, s.z, Math.max(0, t[i] / len)], i * 4);
      m.geometry.setAttribute('aWave', new THREE.BufferAttribute(a, 4));
      m.geometry.setAttribute('aFly', new THREE.BufferAttribute(new Float32Array(t.length).fill(fly), 1));
      m.geometry.computeBoundingSphere();
      m.geometry.boundingSphere.radius += s.length() * (1 + fly); // in sight at the edge of the screen, whichever way it flies
      n++;
    }
  });
  return n;
}

/** Slack around the box of a flag when it is looked for in the far model (tiles). */
const NEARBY = 0.03;
/**
 * The far model of a building is one piece, its flag stands still in it. Find that flag by the one of the near model – the
 * same cloth in the same place – and give its corners the same motion, so that it does not turn when the levels change.
 * Only patches of the mesh that lie in the box of the flag altogether count; walls and gables stay out.
 * @param {THREE.Object3D} near model with wave nodes @param {THREE.Object3D} far model in one piece, same space
 * @returns {number} corners that fly
 */
export function prepareFarFlags(near, far) {
  const boxes = [], p = new THREE.Vector3(), o = new THREE.Vector3();
  near.updateMatrixWorld(true); far.updateMatrixWorld(true);
  near.traverse((node) => {
    const w = node.userData.wave;
    if (!w || !flyingNode(node)) return;
    const dir = new THREE.Vector3().copy(w.dir).transformDirection(node.matrixWorld), side = new THREE.Vector3().crossVectors(dir, UP).normalize();
    const b = { at: new THREE.Vector3().setFromMatrixPosition(node.matrixWorld), dir, side, amount: w.amount, len: 0, lo: Infinity, hi: -Infinity, thick: 0 };
    node.traverse((m) => {
      if (!m.isMesh) return;
      const pos = m.geometry.attributes.position;
      for (let i = 0; i < pos.count; i++) {
        p.fromBufferAttribute(pos, i).applyMatrix4(m.matrixWorld).sub(b.at);
        b.len = Math.max(b.len, p.dot(dir)); b.lo = Math.min(b.lo, p.y); b.hi = Math.max(b.hi, p.y); b.thick = Math.max(b.thick, Math.abs(p.dot(side)));
      }
    });
    if (b.len > 0) boxes.push(b);
  });
  let n = 0;
  if (boxes.length) far.traverse((m) => {
    if (!m.isMesh || m.geometry.attributes.aWave || !m.geometry.index) return;
    const pos = m.geometry.attributes.position, idx = m.geometry.index, patch = Int32Array.from({ length: pos.count }, (_, i) => i);
    const root = (i) => { while (patch[i] !== i) i = patch[i] = patch[patch[i]]; return i; };
    for (let i = 0; i < idx.count; i += 3) { const a = root(idx.getX(i)); patch[root(idx.getX(i + 1))] = a; patch[root(idx.getX(i + 2))] = a; }
    const a = new Float32Array(pos.count * 4), fly = new Float32Array(pos.count), scale = m.matrixWorld.getMaxScaleOnAxis(), inv = m.matrixWorld.clone().invert();
    let found = 0, longest = 0;
    for (const b of boxes) {
      const out = new Set(), reach = new Map(), t = new Float32Array(pos.count);
      for (let i = 0; i < pos.count; i++) {
        o.fromBufferAttribute(pos, i).applyMatrix4(m.matrixWorld).sub(b.at);
        const r = root(i); t[i] = o.dot(b.dir) / b.len;
        if (t[i] < -0.1 || t[i] > 1.1 || o.y < b.lo - NEARBY || o.y > b.hi + NEARBY || Math.abs(o.dot(b.side)) > b.thick + NEARBY) out.add(r);
        reach.set(r, Math.max(reach.get(r) ?? 0, t[i]));
      }
      const s = b.side.clone().transformDirection(inv).multiplyScalar(b.amount / scale);
      for (let i = 0; i < pos.count; i++) {
        const r = root(i);
        if (out.has(r) || reach.get(r) < 0.2) continue; // knobs and rings of the pole stay
        a.set([s.x, s.y, s.z, Math.min(1, Math.max(0, t[i]))], i * 4); fly[i] = b.len / b.amount;
        found++; longest = Math.max(longest, (b.len + b.amount) / scale);
      }
    }
    if (!found) return;
    m.geometry.setAttribute('aWave', new THREE.BufferAttribute(a, 4));
    m.geometry.setAttribute('aFly', new THREE.BufferAttribute(fly, 1));
    m.geometry.computeBoundingSphere();
    m.geometry.boundingSphere.radius += longest;
    m.userData.farFlag = true;
    n += found;
  });
  return n;
}

const f = (x) => x.toFixed(3);
const PARS = `
attribute vec4 aWave; attribute float aFly; uniform float uWaveTime; uniform float uWaveOn;
${WIND_GLSL}
// Place on the map that sets the beat: the foot of a flying flag, found from every corner, so that the near model (flag on a node
// of its own) and the far one (whole house in one piece) swing alike; for other cloth its node
vec2 kPlace() {
  float reach = length(aWave.xyz);
  if (aFly <= 0.0 || reach <= 0.0) return modelMatrix[3].xz;
  return (modelMatrix * vec4(position - cross(vec3(0.0, 1.0, 0.0), aWave.xyz) * aWave.w * aFly, 1.0)).xz;
}
float kWave(out float slope) {
  vec2 place = kPlace();
  float t = aWave.w, ph = place.x * 1.7 + place.y * 2.3;
  float a = ${f(WAVE.k1)} * t - ${f(WAVE.w1)} * uWaveTime + ph, b = ${f(WAVE.k2)} * t - ${f(WAVE.w2)} * uWaveTime + ph * 1.7;
  float e = t * (1.6 - 0.6 * t) * uWaveOn * uWind.z * (0.6 + 0.8 * windGust(place)) / ${f(1 + WAVE.ripple)};
  slope = e * (cos(a) + ${f(WAVE.ripple * WAVE.k2 / WAVE.k1)} * cos(b));
  return e * (sin(a) + ${f(WAVE.ripple)} * sin(b));
}
// Wind in the space of the mesh, for flags with a little searching to and fro that a gust pulls straight
vec3 kWindHere(float search) {
  vec2 place = kPlace();
  float a = search * 0.3 * sin(uWindTime * 0.9 + place.x * 1.7 + place.y * 2.3) * (1.0 - 0.7 * windGust(place)) * min(uWind.z, 1.0);
  vec2 w = uWind.xy * cos(a) + vec2(-uWind.y, uWind.x) * sin(a);
  return normalize(vec3(w.x, 0.0, w.y) * mat3(modelMatrix));
}`;
const NORMAL = `#include <beginnormal_vertex>
{
  // light runs over the folds
  float sl; kWave(sl);
  vec3 sd = aWave.xyz / max(length(aWave.xyz), 1e-6); // zero for everything around a flag in the far model
  vec3 up = vec3(0.0, 1.0, 0.0), along = cross(up, sd);
  objectNormal = normalize(objectNormal - along * dot(objectNormal, sd) * sl * 0.75);
  if (aFly > 0.0) {
    vec3 w = kWindHere(1.0);
    float c = dot(along, w), s = dot(cross(up, along), w);
    objectNormal = objectNormal * c + cross(up, objectNormal) * s + up * objectNormal.y * (1.0 - c);
  }
}`;
const POSITION = `#include <begin_vertex>
{
  float sl, swing = kWave(sl); transformed += aWave.xyz * swing;
  float reach = length(aWave.xyz); vec3 sd = aWave.xyz / max(reach, 1e-6), up = vec3(0.0, 1.0, 0.0);
  if (aFly > 0.0) {
    // from the direction in the model to that of the wind; the pole (aWave.w = 0) stays where it is
    vec3 w = kWindHere(1.0);
    transformed += (w - cross(up, sd)) * aWave.w * aFly * reach + (cross(w, up) - sd) * reach * swing;
  } else transformed += aWave.xyz * aWave.w * uWaveOn * dot(sd, kWindHere(0.0)) * uWind.z * (0.35 + 1.3 * windGust(modelMatrix[3].xz));
}`;

/** Add the motion to a compiled shader (exported for tests). */
export function injectWave(shader, material) {
  shader.uniforms.uWaveTime = waveUniforms.uWaveTime;
  Object.assign(shader.uniforms, windUniforms);
  shader.uniforms.uWaveOn = (material.userData.waveOn ??= { value: 1 });
  shader.vertexShader = shader.vertexShader
    .replace('#include <common>', `#include <common>${PARS}`)
    .replace('#include <beginnormal_vertex>', NORMAL)
    .replace('#include <begin_vertex>', POSITION);
}

/** Copy of a material (with its earlier shader additions) that waves. */
function waving(src) {
  const m = src.clone(), prev = src.onBeforeCompile, key = src.customProgramCacheKey();
  // `this`: copies of this material (charred buildings) keep their own strength
  m.onBeforeCompile = function (s, r) { prev.call(this, s, r); injectWave(s, this); };
  m.customProgramCacheKey = () => `${key}|kwave3`;
  return m;
}
const shared = new WeakMap();
let depth = null;

/**
 * Let the cloth of a finished building model wave: call after all other shader additions (team colour, snow, fog).
 * Buildings share the material; only cloth with `when: 'work'` gets its own (each building works on its own).
 * @param {THREE.Object3D} root
 */
export function waveObject(root) {
  root.traverse((node) => {
    const w = node.userData.wave ?? (node.userData.farFlag ? {} : null);
    if (!w) return;
    node.traverse((m) => {
      if (!m.isMesh || !m.geometry.attributes.aWave) return;
      const src = m.material;
      if (w.when) m.material = waving(src);
      else { if (!shared.has(src)) shared.set(src, waving(src)); m.material = shared.get(src); }
      m.customDepthMaterial = w.when ? waving(new THREE.MeshDepthMaterial()) : (depth ??= waving(new THREE.MeshDepthMaterial()));
    });
  });
}

/** Strength of the motion of one cloth (0 = hangs still). @param {THREE.Object3D} node node with `when: 'work'` */
export function setWave(node, on) {
  node.traverse((m) => { if (m.isMesh) for (const x of [m.material, m.customDepthMaterial]) if (x) (x.userData.waveOn ??= { value: 1 }).value = on; });
}
