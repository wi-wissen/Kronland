// Holes of the mines in the ground (rendering only): outline, piece of ground, upgrade, clean way back.
import { describe, it, expect, vi } from 'vitest';
import * as THREE from 'three';

vi.mock('../../src/render/textures.js', () => ({
  TEX_REPEAT: 6, ROCK_REPEAT: 9,
  terrainTextures: () => new Proxy({}, { get: () => new THREE.Texture() }),
}));

const { MineGround, holeTriangles } = await import('../../src/render/mineGround.js');
const { Terrain } = await import('../../src/render/terrain.js');
const { QUALITY_PRESETS } = await import('../../src/render/quality.js');
const { splitGridMesh } = await import('../../src/render/lod.js');
const { ownBuildingPit, OWN_BUILDING_ASSETS } = await import('../../src/render/assets.js');
const { Sim } = await import('../../src/sim/sim.js');

/** What MineGround needs of the renderer. */
function world(seed = 42, tier = 'medium') {
  const sim = new Sim({ seed }), q = { ...QUALITY_PRESETS[tier], margin: 4 };
  const terrain = new Terrain(sim.map, sim.waterLevel, q);
  const r = { sim, terrain, quality: q, buildings: new Map(), scene: new THREE.Scene(), terrainChunks: splitGridMesh(terrain.mesh, 24), reshapeGround: (_, f) => f() };
  const mines = new MineGround(r);
  return { sim, terrain, r, mines };
}
const building = (x, y, w, h, extra = {}) => {
  const g = new THREE.Group(), body = new THREE.Group();
  body.name = 'body'; g.add(body); g.userData.rect = { x, y, w, h };
  return Object.assign(g, { userData: { ...g.userData, ...extra } });
};
const indices = (chunks) => chunks.children.map((m) => Array.from(m.geometry.index.array));
const area = (g) => {
  const p = g.attributes.position.array, i = g.index.array;
  let sum = 0;
  for (let k = 0; k < i.length; k += 3) {
    const [a, b, c] = [i[k] * 3, i[k + 1] * 3, i[k + 2] * 3];
    sum += ((p[b + 2] - p[a + 2]) * (p[c] - p[a]) - (p[b] - p[a]) * (p[c + 2] - p[a + 2])) / 2; // > 0: seen from above
  }
  return sum;
};
const polygon = (o) => Math.abs(o.reduce((s, p, k) => { const q = o[(k + 1) % o.length]; return s + p[0] * q[1] - q[0] * p[1]; }, 0) / 2);

const MINES = { clay: 'clay_mine', sulfur: 'sulfur_mine', stone: 'stone_mine', iron: 'iron_mine' };
const pitOf = (res, level = '') => ownBuildingPit(`buildings/${MINES[res]}${level}`);

describe('Hole of a pit', () => {
  it('ground of the plot minus the hole, for all levels of the four mines', () => {
    for (const n of ['clayMine', 'sulfurMine', 'stoneMine', 'ironMine'].flatMap((t) => OWN_BUILDING_ASSETS[t])) {
      const o = ownBuildingPit(`buildings/${n}.lod1`);
      expect(o.length, n).toBeGreaterThan(20);
      for (const [x, z] of o) expect(Math.max(Math.abs(x), Math.abs(z)), n).toBeLessThan(1.45);
      for (const step of [1, 0.5]) { // mesh points per tile of the graphics levels
        const { points, faces } = holeTriangles(o, step);
        const sum = faces.reduce((s, f) => s + polygon(f.map((k) => points[k])), 0);
        expect(sum, n).toBeCloseTo(9 - polygon(o), 4);
      }
    }
    expect(ownBuildingPit('buildings/house')).toBe(null);
    expect(ownBuildingPit(null)).toBe(null);
  });
});

describe('MineGround', () => {
  it('empty shafts: closed, level ground without any hill, simulation untouched', () => {
    const { sim, terrain, r, mines } = world();
    const heights = Array.from(sim.map.heights), hash = sim.hash?.(), before = indices(r.terrainChunks);
    mines.sync();
    expect(new Set(sim.shafts.map((s) => s.res)).size).toBe(4);
    for (const s of sim.shafts) {
      const level = terrain.heightAt(s.x + 1.5, s.y + 1.5);
      for (const [x, z] of [[0, 0], [3, 0], [0, 3], [3, 3], [1.5, 0]]) expect(terrain.heightAt(s.x + x, s.y + z), s.res).toBeCloseTo(level, 5);
    }
    expect(mines.meshes.size).toBe(0);
    expect(indices(r.terrainChunks)).toEqual(before);
    expect(Array.from(sim.map.heights)).toEqual(heights);
    expect(sim.hash?.()).toBe(hash);
    // unchanged state: nothing is computed again
    const spy = vi.spyOn(mines, 'build');
    mines.sync();
    expect(spy).not.toHaveBeenCalled();
  });

  it.each(Object.keys(MINES))('%s: opens with the model, new outline on upgrade, closed again after demolition', (res) => {
    const { sim, terrain, r, mines } = world();
    mines.sync();
    const before = indices(r.terrainChunks), s = sim.shafts.find((q) => q.res === res), key = `${s.x}:${s.y}`;
    for (const level of ['', '2', '3']) {
      r.buildings.set(1, building(s.x, s.y, 3, 3, { pit: pitOf(res, level) }));
      mines.sync();
      const g = mines.meshes.get(key).geometry, p = g.attributes.position.array, n = g.attributes.normal.array;
      expect(area(g)).toBeCloseTo(9 - polygon(pitOf(res, level)), 3);
      for (let k = 0; k < p.length; k += 3) {
        expect(p[k + 1]).toBeCloseTo(terrain.heightAt(p[k], p[k + 2]), 5);
        expect(n[k + 1]).toBeGreaterThan(0);
      }
      expect(mines.cut.size).toBe(9);
      expect(indices(r.terrainChunks)).not.toEqual(before);
    }
    // construction site without visible model: ground closed
    const site = building(s.x, s.y, 3, 3, { pit: pitOf(res, '3') });
    site.getObjectByName('body').visible = false;
    r.buildings.set(1, site);
    mines.sync();
    expect(mines.meshes.has(key)).toBe(false);
    expect(indices(r.terrainChunks)).toEqual(before);
  });

  it('changed ground next to a pit: its piece follows', () => {
    const { sim, terrain, r, mines } = world(7);
    const s = sim.shafts[0], key = `${s.x}:${s.y}`, other = sim.shafts[1];
    for (const q of [s, other]) r.buildings.set(q, building(q.x, q.y, 3, 3, { pit: pitOf(q.res) }));
    mines.sync();
    const mesh = mines.meshes.get(key), far = mines.meshes.get(`${other.x}:${other.y}`), y = terrain.heightAt(s.x, s.y);
    for (let i = -1; i < 4; i++) for (let j = -1; j < 4; j++) sim.map.heights[sim.map.idx(s.x + i, s.y + j)] += 90;
    terrain.updateArea(s.x - 1, s.y - 1, 5, 5);
    mines.sync();
    expect(mines.meshes.get(key)).not.toBe(mesh);
    expect(mines.meshes.get(`${other.x}:${other.y}`)).toBe(far);
    expect(terrain.heightAt(s.x, s.y)).toBeCloseTo(y + 0.25, 5);
    const p = mines.meshes.get(key).geometry.attributes.position.array;
    for (let k = 0; k < p.length; k += 3) expect(p[k + 1]).toBeCloseTo(terrain.heightAt(p[k], p[k + 2]), 5);
  });

  it('a pit near the bank is kept free of ground water, high above the water nothing is needed', () => {
    const { sim, terrain, r, mines } = world(), s = sim.shafts[0], set = (y) => {
      for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) sim.map.heights[sim.map.idx(s.x + i, s.y + j)] = sim.waterLevel + y;
      mines.sync();
      return mines.meshes.get(`${s.x}:${s.y}`).getObjectByName('mine-lid');
    };
    r.buildings.set(1, building(s.x, s.y, 3, 3, { pit: pitOf(s.res, '3') }));
    for (const y of [10, 150]) {
      const lid = set(y);
      expect(lid.position.y).toBeGreaterThan(terrain.waterY + 0.05); // above the waves
      expect(lid.position.y).toBeLessThan(terrain.heightAt(s.x + 1.5, s.y + 1.5));
      expect(lid.renderOrder).toBeLessThan(0); // before the water
    }
    expect(set(1200)).toBeUndefined();
  });

  it('shafts added or removed later (scripts, editor): level ground follows, coarse mesh comes back', () => {
    const { sim, terrain, r, mines } = world(42, 'low');
    const shafts = sim.shafts, before = indices(r.terrainChunks), s = shafts.find((q) => q.res === 'iron');
    sim.shafts = [s];
    r.buildings.set(1, building(s.x, s.y, 3, 3, { pit: pitOf('iron') }));
    mines.sync();
    expect(mines.meshes.size).toBe(1);
    expect([...terrain.pads.keys()]).toEqual([`shaft:${s.x}:${s.y}`]);
    sim.shafts = [];
    r.buildings.clear();
    mines.sync();
    expect(mines.meshes.size).toBe(0);
    expect(indices(r.terrainChunks)).toEqual(before);
    expect([...terrain.pads.keys()]).toEqual([]);
  });
});
