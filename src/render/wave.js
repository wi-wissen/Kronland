// Cloth in the wind: flags, pennants, laundry. A node of a building model with `extras.wave = { dir, amount, when? }` has its
// origin at the pole; `dir` points to the free end (own space of the node), `amount` is the swing in tiles. The motion
// happens in the vertex shader (also in the shadow), so it costs nothing on the CPU and stops with the game time.

import * as THREE from 'three';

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

const UP = new THREE.Vector3(0, 1, 0);

/**
 * Give the meshes below every wave node the attribute aWave (xyz = full sideways swing in mesh space, w = place along the
 * cloth 0…1). Once per loaded model. @param {THREE.Object3D} root @returns {number} number of meshes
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
      const a = new Float32Array(t.length * 4);
      for (let i = 0; i < t.length; i++) a.set([s.x, s.y, s.z, Math.max(0, t[i] / len)], i * 4);
      m.geometry.setAttribute('aWave', new THREE.BufferAttribute(a, 4));
      m.geometry.computeBoundingSphere();
      m.geometry.boundingSphere.radius += s.length(); // stays visible at the edge of the screen
      n++;
    }
  });
  return n;
}

const f = (x) => x.toFixed(3);
const PARS = `
attribute vec4 aWave; uniform float uWaveTime; uniform float uWaveOn;
float kWave(out float slope) {
  float t = aWave.w, ph = modelMatrix[3].x * 1.7 + modelMatrix[3].z * 2.3;
  float a = ${f(WAVE.k1)} * t - ${f(WAVE.w1)} * uWaveTime + ph, b = ${f(WAVE.k2)} * t - ${f(WAVE.w2)} * uWaveTime + ph * 1.7;
  float e = t * (1.6 - 0.6 * t) * uWaveOn / ${f(1 + WAVE.ripple)};
  slope = e * (cos(a) + ${f(WAVE.ripple * WAVE.k2 / WAVE.k1)} * cos(b));
  return e * (sin(a) + ${f(WAVE.ripple)} * sin(b));
}`;
const NORMAL = `#include <beginnormal_vertex>
{
  // light runs over the folds
  float sl; kWave(sl);
  vec3 sd = normalize(aWave.xyz);
  objectNormal = normalize(objectNormal - cross(vec3(0.0, 1.0, 0.0), sd) * dot(objectNormal, sd) * sl * 0.75);
}`;
const POSITION = `#include <begin_vertex>
{ float sl; transformed += aWave.xyz * kWave(sl); }`;

/** Add the motion to a compiled shader (exported for tests). */
export function injectWave(shader, material) {
  shader.uniforms.uWaveTime = waveUniforms.uWaveTime;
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
  m.customProgramCacheKey = () => `${key}|kwave1`;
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
    const w = node.userData.wave;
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
