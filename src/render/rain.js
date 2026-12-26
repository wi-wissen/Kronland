// Rain and snowfall around the camera: one instanced draw call, all movement in the vertex shader. Drops stay in the world
// while the box around them moves on with the view. The box grows with the distance of the camera in steps of two, two
// steps at a time that fade into each other: near and from high up there is the same amount of rain in the picture.
// Plus small splashes on the ground, close up only.

import * as THREE from 'three';
import { fowUniforms } from './fog.js';
import { gustAt, windVelocity } from './wind.js';

/** Drops, flakes and splashes per graphics level. */
export const FALL = { low: { drops: 420, flakes: 200, splashes: 0 }, medium: { drops: 1300, flakes: 900, splashes: 90 }, high: { drops: 1900, flakes: 1300, splashes: 150 } };
/** Edges of the box at scale 1 (tiles), camera distance that goes with it, farthest distance with splashes. */
const BOX = [26, 20, 26], BASE = 13, SPLASH_FAR = 24;

/**
 * Two steps of size for a camera distance: one always even, the other odd powers of two. A step only changes while its
 * share is 0, so nothing jumps while zooming.
 * @param {number} dist @returns {{ scale: number, share: number }[]}
 */
export function fallSteps(dist) {
  const level = Math.log2(Math.max(3, dist) / BASE);
  return [0, 1].map((odd) => {
    const k = 2 * Math.round((level - odd) / 2) + odd;
    return { scale: 2 ** k, share: Math.max(0, 1 - Math.abs(level - k)) };
  });
}

/** Fall of rain and flakes at scale 1 (tiles per second), the share of the wind that carries them along, and the speeds that occur. */
const FALLS = { rain: { down: -17, wind: 0.6 }, snow: { down: -1.5, wind: 0.2 } }, SPEEDS = [0.85, 0.95, 1.05, 1.15];
/** After this time (s) both sways of the flakes (0.9 and 0.7 per second) are where they began. */
export const SWAY_TURN = 20 * Math.PI;
/** Splashes per second at one place. */
const SPLASH_RATE = 1.9;

/**
 * Way that drops have come, folded into their box: the shader never sees large numbers, however long the game runs.
 * @param {number[]} way one coordinate per axis, changed in place @param {number[]} fall tiles per second @param {number} scale of the box @param {number} dt seconds
 */
export function foldWay(way, fall, scale, dt) {
  // from far away the same speed over the picture would look like a storm of needles, hence the root
  for (let i = 0; i < 3; i++) way[i] = (way[i] + fall[i] * Math.sqrt(scale) * dt) % (BOX[i] * scale);
  return way;
}

const FOW = `
uniform sampler2D kFowTex; uniform vec2 kFowSize; uniform float kFowOn;
float fowAt(vec2 p) {
  if (kFowOn < 0.5) return 1.0;
  vec2 o = max(-p, p - kFowSize), v = texture2D(kFowTex, p / kFowSize).rg;
  return v.g * (0.35 + 0.65 * v.r) * (1.0 - smoothstep(1.5, 9.0, max(o.x, o.y)));
}`;
const VERT = `
attribute vec4 aDrop;
uniform vec3 uCenter, uFall, uWay[${2 * SPEEDS.length}]; uniform vec4 uSteps; uniform float uSway, uSnow;
varying float vShow, vFar; varying vec2 vAt;
${FOW}
const vec3 BOX = vec3(${BOX.map((v) => v.toFixed(1)).join(', ')});
void main() {
  int odd = gl_InstanceID % 2;
  vec2 st = odd == 0 ? uSteps.xy : uSteps.zw;
  float s = st.x;
  vAt = position.xy * 2.0;
  vec3 p = aDrop.xyz * BOX * s + uWay[odd * ${SPEEDS.length} + min(int(aDrop.w * ${SPEEDS.length}.0), ${SPEEDS.length - 1})];
  p.xz += uSnow * 0.35 * s * sin(vec2(uSway * 0.9, uSway * 0.7) + aDrop.wx * 40.0);
  p = mod(p - uCenter, BOX * s) - BOX * s * 0.5;
  vec3 edge = abs(p) / (BOX * s * 0.5);
  p += uCenter;
  float dist = distance(p, cameraPosition);
  vShow = smoothstep(0.0, 0.5, st.y) * (1.0 - smoothstep(0.7, 1.0, max(edge.x, max(edge.y, edge.z)))) * smoothstep(1.0, 4.0, dist / max(s, 1.0)); // no huge streaks right in front of the eye
  if (vShow > 0.01) vShow *= fowAt(p.xz);
  if (vShow < 0.01) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
  vFar = 1.0 + 0.55 * smoothstep(20.0, 60.0, dist); // over the pattern of woods and roofs it has to be stronger
  vec3 dir = normalize(uFall), side = normalize(cross(dir, p - cameraPosition) + vec3(0.0001));
  float len = mix(0.5 * s * (0.7 + 0.6 * aDrop.w), 0.03 + dist * 0.0034, uSnow);
  float wide = mix(0.008 + dist * mix(0.001, 0.0014, smoothstep(20.0, 60.0, dist)), 0.03 + dist * 0.0034, uSnow);
  if (uSnow > 0.5) dir = normalize(cross(side, p - cameraPosition));
  p += dir * position.y * len * mix(1.0, 0.6 + 0.8 * aDrop.w, uSnow) + side * position.x * wide * mix(1.0, 0.6 + 0.8 * aDrop.w, uSnow);
  gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
}`;
const FRAG = `
uniform vec3 uColour; uniform float uSnow;
varying float vShow, vFar; varying vec2 vAt;
void main() {
  // drops: pointed at the top, soft at the sides; flakes: soft dots
  float drop = (1.0 - vAt.x * vAt.x) * smoothstep(-1.0, 0.6, -vAt.y) * 0.62, flake = 1.0 - smoothstep(0.35, 1.0, length(vAt));
  gl_FragColor = vec4(uColour, vShow * mix(drop * vFar, flake * 0.9, uSnow));
  #include <colorspace_fragment>
}`;

const SPLASH_VERT = `
attribute vec4 aPlace; // x, y, z, own time
uniform float uBeat; varying vec2 vAt; varying float vAge, vShow, vOwn;
${FOW}
void main() {
  vAge = fract(uBeat + aPlace.w); vOwn = aPlace.w; vAt = vec2(position.x * 2.0, position.y + 0.5);
  float dist = distance(aPlace.xyz, cameraPosition);
  vShow = (1.0 - smoothstep(${(SPLASH_FAR * 0.6).toFixed(1)}, ${SPLASH_FAR.toFixed(1)}, dist)) * fowAt(aPlace.xz);
  // upright, turned to the eye
  vec3 side = vec3(viewMatrix[0][0], viewMatrix[1][0], viewMatrix[2][0]);
  vec3 p = aPlace.xyz + side * position.x * 0.3 + vec3(0.0, (position.y + 0.42) * 0.24, 0.0);
  gl_Position = vShow < 0.01 ? vec4(2.0, 2.0, 2.0, 1.0) : projectionMatrix * viewMatrix * vec4(p, 1.0);
}`;
const SPLASH_FRAG = `
uniform vec3 uColour; varying vec2 vAt; varying float vAge, vShow, vOwn;
void main() {
  // four beads thrown out of a small crown, up and down again
  float a = 0.0, k = min(vAge * 1.6, 1.0);
  if (k < 1.0) {
    for (int i = 0; i < 4; i++) {
      float o = float(i) / 3.0 * 2.0 - 1.0, h = 0.55 + 0.4 * fract(vOwn * 7.3 + float(i) * 0.37);
      vec2 b = vec2(o * (0.18 + 0.62 * k), 0.08 + h * 4.0 * k * (1.0 - k) * 0.85);
      a = max(a, 1.0 - smoothstep(0.05, 0.15, length((vAt - b) * vec2(1.0, 0.85))));
    }
    a = max(a, (1.0 - smoothstep(0.0, 0.1, abs(vAt.y - 0.07))) * (1.0 - smoothstep(0.0, 0.25 + 0.5 * k, abs(vAt.x))) * (1.0 - k) * 0.7);
  }
  gl_FragColor = vec4(uColour, a * (1.0 - k * k) * vShow * 0.8);
  if (gl_FragColor.a < 0.01) discard;
  #include <colorspace_fragment>
}`;

const quads = (count, name, data, dynamic = false) => {
  const g = new THREE.InstancedBufferGeometry(), q = new THREE.PlaneGeometry(1, 1);
  g.setIndex(q.index); g.setAttribute('position', q.attributes.position);
  const a = new THREE.InstancedBufferAttribute(data, 4);
  if (dynamic) a.setUsage(THREE.DynamicDrawUsage);
  g.setAttribute(name, a);
  g.instanceCount = count;
  return g;
};

export class Rain {
  /** @param {THREE.Scene} scene @param {{ tier: string }} quality @param {boolean} snow @param {(x: number, z: number) => number} groundAt height of open ground, far below where no splash belongs */
  constructor(scene, quality, snow, groundAt) {
    this.scene = scene;
    this.groundAt = groundAt;
    const n = FALL[quality.tier] ?? FALL.high, count = snow ? n.flakes : n.drops;
    /** Seconds of falling; the shaders only get folded values */
    this.time = 0;
    this.kind = snow ? FALLS.snow : FALLS.rain;
    /** Speed now (x, y, z) and the gust in it, which swells and fades softly */
    this.fall = [0, this.kind.down, 0];
    /** @type {number|null} */
    this.gust = null;
    this.ways = Array.from({ length: 2 * SPEEDS.length }, () => [0, 0, 0]);
    this.uBeat = { value: 0 };
    const colour = { value: new THREE.Color(snow ? 0xffffff : 0xd6e2ec) };
    this.uniforms = { uCenter: { value: new THREE.Vector3() }, uSteps: { value: new THREE.Vector4(1, 1, 2, 0) }, uSway: { value: 0 }, uFall: { value: new THREE.Vector3(...this.fall) }, uWay: { value: this.ways.map(() => new THREE.Vector3()) }, uSnow: { value: snow ? 1 : 0 }, uColour: colour, ...fowUniforms };
    const add = (g, vertexShader, fragmentShader, uniforms, name) => {
      const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ vertexShader, fragmentShader, uniforms, transparent: true, depthWrite: false, fog: false, toneMapped: false, side: THREE.DoubleSide }));
      m.name = name; m.frustumCulled = false; m.renderOrder = 6;
      scene.add(m);
      return m;
    };
    this.mesh = add(quads(count, 'aDrop', Float32Array.from({ length: count * 4 }, Math.random)), VERT, FRAG, this.uniforms, 'rain');
    /** @type {THREE.Mesh|null} */
    this.splashes = null;
    if (!snow && n.splashes) {
      this.places = new Float32Array(n.splashes * 4);
      for (let i = 0; i < n.splashes; i++) this.places[i * 4 + 3] = Math.random();
      this.turns = new Float64Array(n.splashes).fill(-1);
      this.splashes = add(quads(n.splashes, 'aPlace', this.places, true), SPLASH_VERT, SPLASH_FRAG, { uBeat: this.uBeat, uColour: colour, ...fowUniforms }, 'splashes');
    }
  }

  /** @param {number} dt seconds @param {THREE.Vector3} eye @param {THREE.Vector3} target @param {number} dist camera distance */
  update(dt, eye, target, dist) {
    this.time += dt;
    this.uniforms.uSway.value = this.time % SWAY_TURN;
    this.uBeat.value = (this.time * SPLASH_RATE) % 1;
    // the wind leans the fall. Only the speed changes, the way so far stays: nothing jumps
    const gust = gustAt(target.x, target.z), v = windVelocity(this.kind.wind);
    this.gust = this.gust === null ? gust : this.gust + (gust - this.gust) * Math.min(1, dt * 0.8);
    this.fall[0] = v.x * (0.7 + 0.9 * this.gust); this.fall[2] = v.z * (0.7 + 0.9 * this.gust);
    this.uniforms.uFall.value.fromArray(this.fall);
    const steps = fallSteps(dist), [a, b] = steps;
    this.ways.forEach((way, i) => {
      const share = SPEEDS[i % SPEEDS.length];
      this.uniforms.uWay.value[i].fromArray(foldWay(way, this.fall, steps[i < SPEEDS.length ? 0 : 1].scale, dt * share));
    });
    this.uniforms.uSteps.value.set(a.scale, a.share, b.scale, b.share);
    this.uniforms.uCenter.value.copy(eye).lerp(target, 0.6);
    if (!this.splashes) return;
    this.splashes.visible = dist < SPLASH_FAR;
    if (!this.splashes.visible) return;
    // each time a splash starts anew it moves to another place
    const p = this.places, r = Math.min(13, dist * 0.8);
    for (let i = 0; i < this.turns.length; i++) {
      const turn = Math.floor(this.time * SPLASH_RATE + p[i * 4 + 3]);
      if (turn === this.turns[i]) continue;
      this.turns[i] = turn;
      const x = target.x + (Math.random() * 2 - 1) * r, z = target.z + (Math.random() * 2 - 1) * r;
      p[i * 4] = x; p[i * 4 + 1] = this.groundAt(x, z); p[i * 4 + 2] = z;
      this.splashes.geometry.attributes.aPlace.needsUpdate = true;
    }
  }

  dispose() {
    for (const m of [this.mesh, this.splashes]) if (m) { this.scene.remove(m); m.geometry.dispose(); /** @type {any} */ (m.material).dispose(); }
  }
}
