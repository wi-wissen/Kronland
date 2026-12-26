// One wind for everything that moves in it. Direction, strength and the travelling gust exist once, as uniforms with GLSL for
// shaders and as functions for everything placed by JavaScript (flags, smoke). Lengths in tiles, times in seconds.
//
//   shader:  Object.assign(shader.uniforms, windUniforms), WIND_GLSL before main();
//            windAt(place, phase): way of a tip that swings by 1, in world axes (x, z) · windGust(place): the gust itself, 0 … 1
//   others:  gustAt(x, z) the same gust · windVelocity(share) drift of light things such as smoke
//   blow():  once per frame (Renderer.updateLod)
//
// The gusts are a fixed pattern of soft hills that travels with the wind, so changing the wind never makes anything jump.
// The pattern lies along the axes of the world and is moved by the way the wind has come, not by time × direction.

import { Vector2, Vector3 } from 'three';

/** The pattern repeats after so many tiles; the way stays a small number. */
export const WIND_SPAN = 256;
/** Waves per span: whole numbers, otherwise the pattern would jump when the way starts again. */
const WAVES = [13, 9, 15, 8];
/**
 * Usual wind (tiles per second), from the west with a touch of south. It crosses the view of the start camera at a slant: blowing towards the
 * camera, every flag would show only its edge and hide the colour of its player.
 */
export const USUAL_WIND = { x: 2.85, z: -0.5 };
/** Strength for players who asked for a quiet picture. */
const CALM = 0.12;

/** uWind: direction x, z (length 1) and strength (1 = usual wind) · uWindWay: tiles the gusts have come · uWindTime: seconds */
export const windUniforms = {
  uWind: { value: new Vector3(0.985, -0.173, 1) },
  uWindWay: { value: new Vector2() },
  uWindTime: { value: 0 },
};
const velocity = { x: USUAL_WIND.x, z: USUAL_WIND.z };

const f = (v) => v.toFixed(1), TURN = (Math.PI * 2) / WIND_SPAN;
export const WIND_GLSL = /* glsl */`
uniform vec3 uWind;
uniform vec2 uWindWay;
uniform float uWindTime;
float windGust(vec2 p) {
  vec2 q = (p - uWindWay) * ${TURN.toFixed(8)};
  return smoothstep(0.22, 0.86, 0.5 + 0.25 * (sin(q.x * ${f(WAVES[0])} + 1.7 * sin(q.y * ${f(WAVES[1])})) + sin(q.y * ${f(WAVES[2])} + 1.9 * sin(q.x * ${f(WAVES[3])} + 2.0))));
}
vec2 windAt(vec2 p, float phase) {
  float gust = windGust(p), a = phase + p.x * 0.6 + p.y * 0.45;
  float shake = sin(uWindTime * 1.5 + a) + 0.4 * sin(uWindTime * 3.3 + a * 2.3);
  return uWind.z * (uWind.xy * (0.15 + 1.1 * gust + shake * (0.2 + 0.25 * gust)) + vec2(-uWind.y, uWind.x) * 0.25 * sin(uWindTime * 2.1 + a * 1.7));
}
`;

const ramp = (a, b, v) => { const t = Math.min(1, Math.max(0, (v - a) / (b - a))); return t * t * (3 - 2 * t); };

/** The gust at a place, 0 … 1, the same as windGust in the shader. @param {number} x @param {number} z tiles */
export function gustAt(x, z) {
  const way = windUniforms.uWindWay.value, u = (x - way.x) * TURN, v = (z - way.y) * TURN, [a, b, c, d] = WAVES;
  return ramp(0.22, 0.86, 0.5 + 0.25 * (Math.sin(u * a + 1.7 * Math.sin(v * b)) + Math.sin(v * c + 1.9 * Math.sin(u * d + 2))));
}

/** Drift of light things in the wind (tiles per second). @param {number} [share] of the speed of the wind */
export const windVelocity = (share = 1) => ({ x: velocity.x * share, z: velocity.z * share });

/** Reduced motion asked for by the system settings? */
const quiet = globalThis.matchMedia?.('(prefers-reduced-motion: reduce)');
export const reducedMotion = () => !!quiet?.matches;

const wrap = (v) => ((v % WIND_SPAN) + WIND_SPAN) % WIND_SPAN;

/**
 * One frame of wind.
 * @param {number} dt seconds since the last frame (0 while paused)
 * @param {{ x: number, z: number }} [wind] tiles per second @param {boolean} [calm] reduced motion: hardly a sway, no gusts travel
 */
export function blow(dt, wind = USUAL_WIND, calm = reducedMotion()) {
  const w = windUniforms.uWind.value, way = windUniforms.uWindWay.value, speed = Math.hypot(wind.x, wind.z);
  velocity.x = wind.x; velocity.z = wind.z;
  // a lull keeps the last direction
  if (speed > 0.01) { w.x = wind.x / speed; w.y = wind.z / speed; }
  w.z = calm ? CALM : 0.4 + 0.6 * Math.min(3, speed / Math.hypot(USUAL_WIND.x, USUAL_WIND.z));
  windUniforms.uWindTime.value += dt;
  if (!calm) way.set(wrap(way.x + wind.x * dt), wrap(way.y + wind.z * dt));
}
