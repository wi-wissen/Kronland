// Shore, rain, puddles, cloud shadows, far lightning: the parts that work without WebGL.
import { afterEach, describe, it, expect, vi } from 'vitest';
import * as THREE from 'three';
import { BEAT_S, runUp, landStretch, ownTime, SHORE_GLSL, SHORE_TURN } from '../../src/render/shore.js';
import { FALL, fallSteps, foldWay, Rain, SWAY_TURN } from '../../src/render/rain.js';
import { DRY_S, SOAK_S, settleWet } from '../../src/render/puddles.js';
import { cloud, CLOUDS, CLOUD_SPEED, installClouds, moveClouds, REPEAT, setClouds } from '../../src/render/cloudShadow.js';
import { blow, USUAL_WIND, windUniforms } from '../../src/render/wind.js';
import { flashAt, LENGTH, Lightning, PAUSE } from '../../src/render/lightning.js';

describe('run-up of the waves', () => {
  it('goes up and back without a jump, the wet strip always reaches at least as far', () => {
    let last = runUp(0);
    expect(last.reach).toBe(0);
    let most = 0;
    for (let i = 1; i <= 2000; i++) {
      const now = runUp(i / 1000);
      expect(Math.abs(now.reach - last.reach)).toBeLessThan(0.01);
      expect(Math.abs(now.wet - last.wet)).toBeLessThan(0.01);
      expect(now.wet).toBeGreaterThanOrEqual(now.reach);
      most = Math.max(most, now.reach);
      last = now;
    }
    expect(most).toBeCloseTo(1, 2);
  });
  it('small waters only lick at their bank', () => {
    expect(landStretch(0.5)).toBeCloseTo(3.2);
    expect(landStretch(6)).toBeCloseTo(1);
    expect(Math.abs(ownTime(40, 12) - ownTime(40.1, 12))).toBeLessThan(0.05);
    expect(SHORE_GLSL).not.toMatch(/undefined|NaN/);
  });
});

describe('rain', () => {
  it('keeps the same amount at every camera distance; a step only changes while it is invisible', () => {
    let last = fallSteps(3);
    for (let d = 3; d < 76; d += 0.05) {
      const now = fallSteps(d);
      expect(now[0].share + now[1].share).toBeCloseTo(1, 5);
      now.forEach((s, i) => { if (s.scale !== last[i].scale) expect(Math.max(s.share, last[i].share)).toBeLessThan(0.05); });
      last = now;
    }
  });
  it('costs one draw call, close up a second one for splashes, and leaves nothing behind', () => {
    const scene = new THREE.Scene(), at = new THREE.Vector3(5, 0, 5), eye = new THREE.Vector3(5, 9, 12);
    const rain = new Rain(scene, { tier: 'high' }, false, () => 0.5);
    rain.update(0.1, eye, at, 10);
    expect(scene.children.filter((m) => m.visible)).toHaveLength(2);
    expect(rain.places[1]).toBe(0.5);
    rain.update(0.1, eye, at, 60);
    expect(scene.children.filter((m) => m.visible)).toHaveLength(1);
    rain.dispose();
    expect(scene.children).toHaveLength(0);
    const low = new Rain(scene, { tier: 'low' }, true, () => 0);
    expect(low.splashes).toBeNull();
    expect(/** @type {any} */ (low.mesh.geometry).instanceCount).toBe(FALL.low.flakes);
  });
});

describe('after ten hours of play', () => {
  const HOURS = 36_000;
  /** Largest step between neighbouring floats the shader can see at this size. */
  const step = (v) => Math.max(Math.abs(Math.fround(v) - v), 2 ** (Math.floor(Math.log2(Math.max(Math.abs(v), 1e-6))) - 23));

  it('rain and flakes still move evenly: the shader only gets small numbers', () => {
    for (const snow of [false, true]) {
      const rain = new Rain(new THREE.Scene(), { tier: 'high' }, snow, () => 0), eye = new THREE.Vector3(5, 9, 12), at = new THREE.Vector3(5, 0, 5);
      rain.update(HOURS, eye, at, 13);
      const ways = () => rain.uniforms.uWay.value.map((v) => v.clone()), u = rain.uniforms;
      let last = ways();
      for (let f = 0; f < 240; f++) {
        rain.update(1 / 60, eye, at, 13);
        const now = ways();
        now.forEach((v, i) => {
          const box = 20 * (i < 4 ? u.uSteps.value.x : u.uSteps.value.z), want = rain.fall[1] * Math.sqrt(box / 20) * [0.85, 0.95, 1.05, 1.15][i % 4] / 60;
          const came = Math.fround(v.y) - Math.fround(last[i].y);
          // the same step in every frame, or a whole box more, which looks the same
          expect(Math.min(Math.abs(came - want), Math.abs(came - box - want))).toBeLessThan(1e-4);
          expect(step(v.y)).toBeLessThan(1e-4);
        });
        last = now;
      }
      expect(u.uSway.value).toBeLessThan(SWAY_TURN);
      expect(rain.uBeat.value).toBeLessThan(1);
      rain.dispose();
    }
    expect(foldWay([0, -19.9, 0], [0, -17, 0], 1, 0.1)[1]).toBeCloseTo(-1.6);
  });

  it('starting over is never seen: sway, waves, rings and clouds are back where they began', () => {
    for (const [turn, rates] of [[SWAY_TURN / (2 * Math.PI), [0.9, 0.7]], [SHORE_TURN, [1 / BEAT_S, 0.9]]]) {
      for (const r of rates) expect(Math.abs(turn * r - Math.round(turn * r))).toBeLessThan(1e-9);
    }
    const shade = (x, z) => {
      const a = x * 0.105, b = z * 0.118, qx = a + 1.15 * Math.sin(b * 0.83 + 1.3), qz = b + 1.15 * Math.sin(a * 0.83 + 4.1);
      return Math.sin(qx) * Math.sin(qz + 0.6) + 0.3 * Math.sin(qx * 2.3 - qz * 1.7);
    };
    for (const [x, z] of [[3, 7], [40, 12], [88, 61]]) {
      const from = [cloud[0], cloud[1]];
      moveClouds(HOURS);
      expect(Math.abs(cloud[0])).toBeLessThanOrEqual(REPEAT.x);
      expect(Math.abs(cloud[1])).toBeLessThanOrEqual(REPEAT.z);
      expect(shade(x + cloud[0], z + cloud[1])).toBeCloseTo(shade(x + from[0] - HOURS * USUAL_WIND.x * CLOUD_SPEED, z + from[1] - HOURS * USUAL_WIND.z * CLOUD_SPEED), 2);
    }
  });
});

describe('in the one wind', () => {
  const eye = new THREE.Vector3(5, 9, 12), at = new THREE.Vector3(5, 0, 5);
  afterEach(() => blow(0, USUAL_WIND, false));

  it('rain, flakes and clouds go where the wind goes', () => {
    for (const w of [{ x: 2, z: -3 }, { x: -1, z: 0.5 }]) {
      blow(0, w, false);
      for (const snow of [false, true]) {
        const rain = new Rain(new THREE.Scene(), { tier: 'low' }, snow, () => 0);
        rain.update(0.1, eye, at, 13);
        const f = rain.uniforms.uFall.value;
        expect(f.x * w.z - f.z * w.x).toBeCloseTo(0, 6); // same line …
        expect(f.x * w.x + f.z * w.z).toBeGreaterThan(0); // … same way
        expect(f.y).toBeLessThan(0);
      }
      const a = [...cloud];
      moveClouds(1);
      // the pattern is read at place + way: a shrinking way moves the shadows on
      const dx = a[0] - cloud[0], dz = a[1] - cloud[1];
      expect(Math.abs(dx * w.z - dz * w.x)).toBeLessThan(0.01); // floats
      expect(dx * w.x + dz * w.z).toBeGreaterThan(0);
    }
  });

  it('nothing jumps when gusts come, the wind turns or the camera leaps: drops keep their way', () => {
    const rain = new Rain(new THREE.Scene(), { tier: 'low' }, true, () => 0), far = new THREE.Vector3(80, 0, 70);
    rain.update(1, eye, at, 13);
    let last = rain.uniforms.uWay.value.map((v) => v.clone());
    for (let f = 0; f < 600; f++) {
      blow(1 / 60, f < 300 ? USUAL_WIND : { x: -2, z: 4 }, false);
      rain.update(1 / 60, eye, f % 200 < 100 ? at : far, 13);
      rain.uniforms.uWay.value.forEach((v, i) => {
        const s = i < 4 ? rain.uniforms.uSteps.value.x : rain.uniforms.uSteps.value.z;
        for (const [k, edge] of [['x', 26 * s], ['z', 26 * s], ['y', 20 * s]]) {
          const d = Math.abs(v[k] - last[i][k]);
          expect(Math.min(d, Math.abs(d - edge))).toBeLessThan(0.1);
        }
      });
      last = rain.uniforms.uWay.value.map((v) => v.clone());
    }
    expect(windUniforms.uWind.value.x).toBeLessThan(0);
  });
});

it('the ground soaks and dries over some seconds', () => {
  expect(settleWet(0, 1, SOAK_S / 2)).toBeCloseTo(0.5);
  expect(settleWet(1, 0, DRY_S / 2)).toBeCloseTo(0.5);
  expect(settleWet(0.99, 1, 5)).toBe(1);
});

describe('shadows of clouds', () => {
  it('sit in the sunlight of every lit material and share one value', () => {
    expect(installClouds()).toBe(true);
    expect(THREE.ShaderChunk.lights_fragment_begin.match(/kCloudSun/g)).toHaveLength(1);
    for (const k of ['lambert', 'phong', 'physical', 'toon']) {
      expect(THREE.ShaderLib[k].fragmentShader).toContain('uniform vec4 kCloud');
      expect(THREE.UniformsUtils.clone(THREE.ShaderLib[k].uniforms).kCloud.value).toBe(cloud);
    }
  });
  it('are off on the low level and over ice', () => {
    setClouds('summer', { tier: 'high' });
    expect(cloud[2]).toBeCloseTo(CLOUDS.summer);
    setClouds('winter', { tier: 'high' });
    expect(cloud[2]).toBe(0);
    setClouds('rain', { tier: 'low' });
    expect(cloud[2]).toBe(0);
    moveClouds(10);
    expect(cloud[0]).not.toBe(0);
  });
});

describe('far lightning', () => {
  afterEach(() => vi.unstubAllGlobals());
  const flashes = (on) => {
    const l = new Lightning(() => 0.5);
    let n = 0, was = 0;
    for (let t = 0; t < 600; t += 0.05) { const v = l.update(0.05, on); if (v > 0 && was === 0) n++; was = v; }
    return n;
  };
  it('is rare, one soft swell, and only in the rain', () => {
    expect(flashAt(0)).toBe(0); expect(flashAt(LENGTH)).toBe(0); expect(flashAt(0.12)).toBeCloseTo(1);
    const n = flashes(true);
    expect(n).toBeGreaterThan(5);
    expect(n).toBeLessThan(600 / PAUSE[0]);
    expect(flashes(false)).toBe(0);
  });
  it('stays away with reduced motion', () => {
    vi.stubGlobal('matchMedia', () => ({ matches: true }));
    expect(flashes(true)).toBe(0);
  });
});
