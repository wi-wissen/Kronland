// View through the forest: in programming missions the player steers one figure by code and follows every step with the
// eyes. Trees, bushes and boulders between camera and figure open up around it (dither, no transparency sorting).
//
// The hole is a circle on the screen: gl_FragCoord needs no extra varying, so the addition fits every nature shader,
// impostors included. Only colour passes know it, the shadow of a tree stays complete.

import * as THREE from 'three';

/** Shared uniform: x, y centre and z radius in pixels of the canvas (0 = off), w depth – only what lies in front opens. */
export const peekUniforms = { uPeek: { value: new THREE.Vector4(0, 0, 0, 0) } };

/** Radius in tiles, how far in front of the figure it begins, part of the pixels that stay in the middle. */
export const PEEK = { radius: 1.7, front: 0.45, keep: 0.14 };

const PARS = /* glsl */`
uniform vec4 uPeek;
float kPeekBayer(vec2 p) {
  ivec2 q = ivec2(mod(p, 4.0));
  int m[16] = int[16](0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5);
  return (float(m[q.x + q.y * 4]) + 0.5) / 16.0;
}`;
const MAIN = /* glsl */`
if (uPeek.z > 0.0 && gl_FragCoord.z < uPeek.w
  && mix(${PEEK.keep}, 1.0, smoothstep(0.55, 1.0, distance(gl_FragCoord.xy, uPeek.xy) / uPeek.z)) < kPeekBayer(gl_FragCoord.xy)) discard;`;

/** Add the hole to a shader (in onBeforeCompile). @param {{ uniforms: any, fragmentShader: string }} s */
export function injectPeek(s) {
  s.uniforms.uPeek = peekUniforms.uPeek;
  s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>${PARS}`)
    .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>${MAIN}`);
}

const a = new THREE.Vector3(), b = new THREE.Vector3(), dir = new THREE.Vector3();
/**
 * Hole around a figure for this camera.
 * @param {{ x: number, y: number, z: number } | null} at middle of the figure in the world, null = none
 * @param {THREE.PerspectiveCamera} camera (matrices up to date) @param {number} w @param {number} h canvas in pixels
 * @param {THREE.Vector4} [out]
 */
export function setPeek(at, camera, w, h, out = peekUniforms.uPeek.value) {
  if (!at) return out.set(0, 0, 0, 0);
  a.set(at.x, at.y, at.z).project(camera);
  if (Math.abs(a.x) > 1.2 || Math.abs(a.y) > 1.2 || Math.abs(a.z) > 1) return out.set(0, 0, 0, 0);
  // one radius to the right on the screen
  dir.setFromMatrixColumn(camera.matrixWorld, 0);
  b.set(at.x, at.y, at.z).addScaledVector(dir, PEEK.radius).project(camera);
  const r = (Math.abs(b.x - a.x) / 2) * w;
  // depth a little in front of the figure, so that it never opens what stands beside or behind it
  dir.setFromMatrixPosition(camera.matrixWorld).sub(b.set(at.x, at.y, at.z)).normalize();
  b.addScaledVector(dir, PEEK.front).project(camera);
  return out.set(((a.x + 1) / 2) * w, ((a.y + 1) / 2) * h, r, (b.z + 1) / 2);
}
