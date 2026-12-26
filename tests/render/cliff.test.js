// Broken rock on cliff tiles (cliff.js): only the picture changes, and only on blocked tiles.
import { describe, it, expect, vi } from 'vitest';
import * as THREE from 'three';

vi.mock('../../src/render/textures.js', () => ({
  TEX_REPEAT: 6, ROCK_REPEAT: 9,
  terrainTextures: () => new Proxy({}, { get: () => new THREE.Texture() }),
}));

const { Terrain } = await import('../../src/render/terrain.js');
const { bedOf, benchProfile, brokenHeight, rubble } = await import('../../src/render/cliff.js');
const { QUALITY_PRESETS } = await import('../../src/render/quality.js');
const { Sim } = await import('../../src/sim/sim.js');
const { CLIFF } = await import('../../src/sim/map.js');

const sim = new Sim({ seed: 4 }), map = sim.map, W = map.width;
const make = (tier) => new Terrain(map, sim.waterLevel, { ...QUALITY_PRESETS[tier], margin: 4 });
const terrain = make('medium');
const cliff = (x, y) => (map.flags[y * W + x] & CLIFF) !== 0;

describe('broken rock', () => {
  it('leaves every walkable tile exactly on the ground, edges included', () => {
    for (let y = 0; y < map.height; y++) for (let x = 0; x < W; x++) {
      if (cliff(x, y)) continue;
      for (const [u, v] of [[0, 0], [0.5, 0.5], [0.25, 0], [0, 0.7], [0.999, 0.3], [0.4, 0.999]]) {
        expect(Math.abs(terrain.surfaceAt(x + u, y + v) - terrain.heightAt(x + u, y + v))).toBeLessThan(1e-5);
      }
    }
  });

  it('continues without a step from the ground into the rock', () => {
    const e = 1e-4;
    let n = 0;
    for (let y = 1; y < map.height - 1; y++) for (let x = 1; x < W - 1; x++) {
      if (!cliff(x, y) || cliff(x - 1, y)) continue;
      n++;
      for (const v of [0.1, 0.5, 0.8]) expect(Math.abs(terrain.surfaceAt(x + e, y + v) - terrain.heightAt(x, y + v))).toBeLessThan(0.02);
    }
    expect(n).toBeGreaterThan(50);
  });

  it('really breaks the mountain, within bounds', () => {
    let most = 0;
    for (let y = 0; y < map.height; y++) for (let x = 0; x < W; x++) if (cliff(x, y)) most = Math.max(most, Math.abs(terrain.surfaceAt(x + 0.5, y + 0.5) - terrain.heightAt(x + 0.5, y + 0.5)));
    expect(most).toBeGreaterThan(0.6);
    expect(most).toBeLessThan(5);
  });

  it('draws a closed mesh whose points lie on surfaceAt', () => {
    const g = terrain.geometry, p = g.attributes.position.array, idx = g.index.array, open = new Map();
    for (let k = 0; k < p.length; k += 3) expect(Math.abs(p[k + 1] - terrain.surfaceAt(p[k], p[k + 2]))).toBeLessThan(1e-4);
    for (let t = 0; t < idx.length; t += 3) for (const [a, b] of [[idx[t], idx[t + 1]], [idx[t + 1], idx[t + 2]], [idx[t + 2], idx[t]]]) {
      if (open.get(b * 1e6 + a)) open.delete(b * 1e6 + a); else open.set(a * 1e6 + b, true);
    }
    // the only open edges are those of the whole terrain
    expect(open.size).toBe(2 * (terrain.GW - 1) + 2 * (terrain.GH - 1));
  });

  it('adds no triangles on the low level', () => {
    const t = make('low');
    expect(t.geometry.index.count).toBe((t.GW - 1) * (t.GH - 1) * 6);
    expect(t.cliff.points).toHaveLength(0);
  });

  it('turns an even slope into ledge and wall; beds follow each other upwards', () => {
    expect(benchProfile(0)).toBe(0);
    expect(benchProfile(1)).toBeCloseTo(1);
    expect(benchProfile(0.4)).toBeLessThan(0.1);
    for (let y = 0; y < 15; y += 0.1) expect(bedOf(3, y + 0.1, 5)).toBeGreaterThan(bedOf(3, y, 5));
    expect(brokenHeight(5.3, 7.1, 4, 2, 1, 0)).toBe(4);
  });

  it('keeps loose stones on the blocked tile, large ones clear of its walkable neighbours', () => {
    let s = 1, blocks = 0;
    const rnd = () => { s = (s * 48271) % 2147483647; return s / 2147483647; };
    for (let y = 0; y < map.height; y++) for (let x = 0; x < W; x++) if (cliff(x, y)) for (const it of rubble(terrain.cliff, x, y, 1, rnd)) {
      expect([Math.floor(it.x), Math.floor(it.z)]).toEqual([x, y]);
      if (it.kind === 'block') { blocks++; expect(it.s * 0.5).toBeLessThan(terrain.cliff.inside(it.x, it.z) + 0.121); }
    }
    expect(blocks).toBeGreaterThan(20);
  });
});
