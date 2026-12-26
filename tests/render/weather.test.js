// Shore, rain, puddles, cloud shadows, far lightning: the parts that work without WebGL.
import { afterEach, describe, it, expect, vi } from 'vitest';
import * as THREE from 'three';
import { runUp, landStretch, ownTime, SHORE_GLSL } from '../../src/render/shore.js';
import { FALL, fallSteps, Rain } from '../../src/render/rain.js';
import { DRY_S, SOAK_S, settleWet } from '../../src/render/puddles.js';
import { cloud, CLOUDS, installClouds, moveClouds, setClouds } from '../../src/render/cloudShadow.js';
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
