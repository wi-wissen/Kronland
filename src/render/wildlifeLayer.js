// Draws the ambient animals of wildlife.js. All kinds share one material, one texture (models/nature/wildlife.glb, built by
// scripts/asset-gen/sculpt/animals.py) and one small bone texture that is refilled for the animals in the picture only: one
// draw call per kind and detail level that is visible, none at all where no animal is in view. Loads after the start of the game.

import * as THREE from 'three';
import { Wildlife } from './wildlife.js';
import { makeRig, poseQuad, poseBird, poseDuck, poseButterfly } from './wildlifePose.js';
import { patchFog } from './fog.js';
import { screenHeightPx, sphereVisible } from './lod.js';
import { loadModel } from './assets.js';
import { UNIT } from '../sim/fixed.js';
import { WATER, CLIFF, OCCUPIED, RESERVED, BRIDGE } from '../sim/map.js';

/** Size of the bone texture (RGBA float): 3 texels per bone. */
const TEX_W = 96, TEX_H = 24;
/** Most animals drawn per kind. */
const CAP = 24;
/** Height of a deer in rendered pixels below which the light version is drawn, and height below which a kind is left out. */
const FAR_PX = 46, MIN_PX = { deer: 9, hare: 7, bird: 5, duck: 6, butterfly: 3.2 };
const HEIGHT = { deer: 0.95, hare: 0.3, bird: 0.16, duck: 0.25, butterfly: 0.11 };
/** Blob shadow (level "low") per kind: diameter in tiles. */
const BLOB = { deer: 0.62, hare: 0.26, bird: 0.17, duck: 0, butterfly: 0 };
/** Maps smaller than this (learning adventures) have no animals: nothing may distract from the exercise. */
const MIN_MAP = 48;
/** Seconds after the first picture before the model is requested. */
const LOAD_AFTER = 1.5;

const SKIN = /* glsl */`
attribute vec4 skinIndex;
attribute vec4 skinWeight;
attribute float aBase;
uniform highp sampler2D uWild;
vec4 wildRow(float i) { int k = int(i + 0.5); return texelFetch(uWild, ivec2(k % ${TEX_W}, k / ${TEX_W}), 0); }
mat4 wildBone(float b) { float i = aBase + b * 3.0; return transpose(mat4(wildRow(i), wildRow(i + 1.0), wildRow(i + 2.0), vec4(0.0, 0.0, 0.0, 1.0))); }
mat4 wildSkin() {
  mat4 m = wildBone(skinIndex.x) * skinWeight.x;
  if (skinWeight.y > 0.0) m += wildBone(skinIndex.y) * skinWeight.y;
  if (skinWeight.z > 0.0) m += wildBone(skinIndex.z) * skinWeight.z;
  if (skinWeight.w > 0.0) m += wildBone(skinIndex.w) * skinWeight.w;
  return m;
}`;

/** Bones from the texture; `lit` also turns the normals and shifts the texture to the coat. */
function patchSkin(m, tex, lit) {
  m.onBeforeCompile = (s) => {
    s.uniforms.uWild = { value: tex };
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${SKIN}${lit ? '\nattribute vec2 aCoat;' : ''}`)
      .replace('#include <begin_vertex>', 'vec3 transformed = (wildSkin() * vec4(position, 1.0)).xyz;');
    if (lit) {
      s.vertexShader = s.vertexShader.replace('#include <beginnormal_vertex>', 'vec3 objectNormal = normalize((wildSkin() * vec4(normal, 0.0)).xyz);')
        .replace('#include <uv_vertex>', '#include <uv_vertex>\nvMapUv += aCoat;');
      // a little light along the edge, as on the figures (characters.js)
      s.fragmentShader = s.fragmentShader.replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
totalEmissiveRadiance += diffuseColor.rgb * (0.06 + 0.22 * pow(1.0 - saturate(dot(normal, normalize(vViewPosition))), 2.5));`);
    }
  };
  m.customProgramCacheKey = () => `wildlife-${lit ? 'lit' : 'depth'}`;
  return m;
}

/** View of the world for the behaviour: reads simulation and renderer, changes nothing. @param {any} r Renderer */
export function wildWorld(r) {
  const { sim, terrain, water, fog } = r, map = sim.map;
  const flags = (x, y) => (x < 0 || y < 0 || x >= map.width || y >= map.height ? OCCUPIED : map.flags[map.idx(x, y)]);
  let bulky = null, src = null;
  /** Bushes and boulders of the decoration stand in the way as well. */
  const inWay = (x, y) => {
    if (src !== r.scatterByTile) {
      src = r.scatterByTile; bulky = new Set();
      for (const [k, list] of src ?? []) {
        if (!list.some(([ci]) => /bush|rock|-kk|-mt/.test(ci.name))) continue;
        bulky.add(k);
        // bushes are wider than their tile
        if (list.some(([ci]) => /bush/.test(ci.name))) for (const d of [1, -1, map.width, -map.width]) bulky.add(k + d);
      }
    }
    return bulky?.has(map.idx(x, y)) ?? false;
  };
  let at = -1, houses = [], figures = [];
  /** Lists for this moment (at most five times per second of world time). */
  const refresh = () => {
    if (at === r.time || (at >= 0 && r.time - at < 0.2 && r.time > at)) return;
    at = r.time;
    // buildings as drawn, thus only those the player knows; figures only where the player sees them: an animal that
    // runs from something invisible would give away a hidden enemy
    houses = [...r.buildings.values()].map((g) => g.userData.rect).filter(Boolean).map((b) => ({ x: b.x, z: b.y, w: b.w, h: b.h }));
    figures = [];
    for (const e of sim.entities.values()) {
      if (e.px === undefined || e.inside || e.kind === 'trap') continue;
      const x = e.px / UNIT, z = e.py / UNIT;
      if (fog.visibleAt(x, z)) figures.push({ x, z });
    }
  };
  return {
    width: map.width, height: map.height, seed: sim.seed,
    free: (x, y) => !(flags(x, y) & (WATER | CLIFF | OCCUPIED | RESERVED | BRIDGE)) && !inWay(x, y),
    tree: (x, y) => !!(flags(x, y) & OCCUPIED) && map.inBounds(x, y) && sim.entities.get(map.owner[map.idx(x, y)])?.kind === 'tree',
    shore: (x, z) => (flags(Math.floor(x), Math.floor(z)) & WATER ? water.shoreAt(x, z) : -1),
    ground: (x, z) => terrain.heightAt(x, z), waterY: terrain.surfaceY,
    buildings: () => { refresh(); return houses; }, figures: () => { refresh(); return figures; },
    get winter() { return r.weather === 'winter'; },
    get tier() { return r.quality.tier; },
  };
}

export class WildlifeLayer {
  /** @param {any} r Renderer */
  constructor(r) {
    this.r = r;
    this.enabled = Math.min(r.sim.map.width, r.sim.map.height) >= MIN_MAP;
    this.age = 0;
    /** @type {Wildlife|null} */
    this.life = null;
    /** Animals drawn in this picture per kind (tests, measurements) */
    this.drawn = {};
  }

  /** Model there: meshes per kind and level. @param {any} gltf */
  build(gltf) {
    const data = this.data = new Float32Array(TEX_W * TEX_H * 4);
    const tex = this.tex = new THREE.DataTexture(data, TEX_W, TEX_H, THREE.RGBAFormat, THREE.FloatType);
    tex.needsUpdate = true;
    this.kinds = {};
    this.group = new THREE.Group(); this.group.name = 'wildlife';
    gltf.scene.traverse((o) => {
      if (!o.isMesh) return;
      if (!this.material) {
        this.material = patchSkin(new THREE.MeshStandardMaterial({ map: o.material.map, roughness: 0.85, metalness: 0 }), tex, true);
        patchFog(this.material);
        this.depth = patchSkin(new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }), tex, false);
      }
      const g = o.geometry.clone(), name = o.name, coat = new THREE.InstancedBufferAttribute(new Float32Array(CAP * 2), 2), at = new THREE.InstancedBufferAttribute(new Float32Array(CAP), 1);
      for (const a of [coat, at]) a.setUsage(THREE.DynamicDrawUsage);
      g.setAttribute('aCoat', coat); g.setAttribute('aBase', at);
      const m = new THREE.InstancedMesh(g, this.material, CAP);
      m.name = `wildlife-${name}`; m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); m.frustumCulled = false; m.count = 0; m.visible = false;
      m.customDepthMaterial = this.depth; m.receiveShadow = name !== 'butterfly';
      m.raycast = () => {};
      const [kind, far] = name.replace(/far$/, '.far').replace('..', '.').split('.'), k = (this.kinds[kind] ??= { levels: [] });
      if (!far) k.rig = makeRig(o.userData.bones, o.userData.feet);
      k.levels[far ? 1 : 0] = { mesh: m, coat, at, skins: o.userData.skins };
      this.group.add(m);
    });
    this.r.scene.add(this.group);
  }

  /**
   * Per frame, after the camera and before figures are drawn.
   * @param {number} dt seconds of world time (0 while paused)
   */
  update(dt) {
    if (!this.enabled) return;
    const r = this.r;
    this.age += dt;
    if (!this.kinds) {
      if (this.age > LOAD_AFTER && !this.asked) {
        this.asked = true;
        loadModel('nature/wildlife').then((g) => { if (g && !r.disposed) this.build(g); });
      }
      return;
    }
    const w = this.world ??= wildWorld(r);
    if (!this.life || this.life.tier !== r.quality.tier) { this.life = new Wildlife(w, Object.fromEntries(Object.entries(this.kinds).map(([k, v]) => [k, v.rig]))); this.life.tier = r.quality.tier; }
    const t = r.rig.target, view = { x: t.x, z: t.z, r: Math.min(34, 6 + r.rig.dist * 0.85) }, fr = r.frustum;
    // figures run faster at higher game speed: so do the animals, but never frantically
    let left = Math.min(0.15, dt) * Math.max(1, Math.min(1.8, r.gameSpeed ?? 1));
    const seen = (x, z, rad) => sphereVisible(fr, x, w.ground(Math.max(0, Math.min(w.width, x)), Math.max(0, Math.min(w.height, z))) + 0.4, z, rad + 0.6);
    do { const s = Math.min(0.05, left); this.life.update(s, view, seen); left -= s; } while (left > 1e-4);
    this.draw(seen, w);
  }

  draw(seen, w) {
    const r = this.r, cam = r.camera, vh = (r.viewport?.h ?? 800) * r.renderer.getPixelRatio(), time = this.life.time, fog = r.fog;
    for (const k of Object.values(this.kinds)) for (const l of k.levels) l.n = 0;
    this.drawn = {};
    let used = 0;
    const blob = r.chars.blob;
    const v = this.tmp ??= new THREE.Vector3(), mat = this.mat ??= new THREE.Matrix4();
    for (const g of this.life.groups) {
      const K = this.kinds[g.kind];
      for (const a of g.members) {
        // only where the player looks right now: neither in unexplored land nor in the fog (short fade with the fog itself)
        if (fog.visibleAt(a.x, a.z)) a.lost = 0; else a.lost = (a.lost ?? 1) + (r.frameDt || 0);
        if (a.lost > 0.6 || !seen(a.x, a.z, a.air ? 5 : 0.5)) continue;
        const px = screenHeightPx(HEIGHT[g.kind] * a.size, v.set(a.x, a.y || w.ground(a.x, a.z), a.z).distanceTo(cam.position), cam.fov, vh);
        if (px < MIN_PX[g.kind]) continue;
        a.far = K.levels[1] ? px < FAR_PX * (a.far ? 1.1 : 0.95) : false;
        const l = K.levels[a.far ? 1 : 0], n = K.rig.count * 12;
        if (l.n >= CAP || used + n > this.data.length) continue;
        const out = this.data.subarray(used, used + n);
        let y = a.y;
        if (g.kind === 'deer' || g.kind === 'hare') y = poseQuad(K.rig, a, w.ground, out, time);
        else if (g.kind === 'bird') poseBird(K.rig, a, out);
        else if (g.kind === 'duck') { poseDuck(K.rig, a, out, time); y += 0.008 * Math.sin(time * 1.6 + a.seed); }
        else poseButterfly(K.rig, a, out);
        const skin = g.kind === 'hare' ? (w.winter ? 1 : 0) : a.skin, s = l.skins[skin] ?? l.skins[0];
        l.mesh.setMatrixAt(l.n, mat.makeTranslation(a.x, y, a.z));
        l.coat.setXY(l.n, s[0], s[1]); l.at.setX(l.n, used / 4);
        l.n++; used += n;
        this.drawn[g.kind] = (this.drawn[g.kind] ?? 0) + 1;
        if (blob && BLOB[g.kind] && !a.air) r.chars.addBlob(a.x, y, a.z, BLOB[g.kind] * a.size);
      }
    }
    for (const [name, k] of Object.entries(this.kinds)) k.levels.forEach((l, i) => {
      l.mesh.count = l.n; l.mesh.visible = l.n > 0;
      l.mesh.castShadow = !blob && i === 0 && name !== 'butterfly';
      if (l.n) for (const at of [l.mesh.instanceMatrix, l.coat, l.at]) { at.clearUpdateRanges(); at.addUpdateRange(0, l.n * at.itemSize); at.needsUpdate = true; }
    });
    if (used) this.tex.needsUpdate = true;
  }

  dispose() { this.tex?.dispose(); this.depth?.dispose(); }
}
