// Hills around mines and holes of the pits (rendering only): shape, one common height, mesh pieces, clean way back.
import { describe, it, expect, vi } from 'vitest';
import * as THREE from 'three';

vi.mock('../../src/render/textures.js', () => ({
  TEX_REPEAT: 6, ROCK_REPEAT: 9,
  terrainTextures: () => new Proxy({}, { get: () => new THREE.Texture() }),
}));

const { HILLS, hillHeight, hillLift, hillProps, rectDistance, HILL_REACH } = await import('../../src/render/hillShape.js');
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

describe('Hill shape', () => {
  it('is highest behind the mine, runs out in the distance and leaves the front open', () => {
    for (const o of Object.values(HILLS)) {
      expect(hillHeight(o, 0, -1.6, 0, 0)).toBeGreaterThan(o.top * 0.7);
      for (let a = 0; a < 64; a++) expect(hillHeight(o, Math.cos(a) * (HILL_REACH + 1.5), Math.sin(a) * (HILL_REACH + 1.5), a, 3)).toBeLessThan(0.001);
      for (let u = -1.2; u <= 1.2; u += 0.2) for (let v = 0.9; v < 6; v += 0.3) expect(hillHeight(o, u, v, u, v)).toBeLessThan(0.02);
      for (let u = -0.6; u <= 0.6; u += 0.2) for (let v = -0.7; v < 1.5; v += 0.2) expect(hillHeight(o, u, v, u, v)).toBeLessThan(0.02);
    }
  });
  it('has no jumps', () => {
    for (const o of Object.values(HILLS)) for (let v = -5; v < 2; v += 0.05) for (let u = -5; u < 5; u += 0.05) {
      const h = hillHeight(o, u, v, u, v), inside = Math.abs(u) < 1.4 && v > -1.4;
      expect(Math.abs(h - hillHeight(o, u + 0.02, v, u + 0.02, v))).toBeLessThan(inside ? 0.16 : 0.08);
      expect(Math.abs(h - hillHeight(o, u, v + 0.02, u, v + 0.02))).toBeLessThan(inside ? 0.16 : 0.08);
    }
  });
  it('gives way to neighbours and does not stand on top of higher ground', () => {
    const s = { x: 10, y: 10, res: 'iron', level: 2, blockers: [{ x: 8, y: 6, w: 3, h: 2 }] };
    for (let x = 8; x <= 11; x += 0.25) for (let z = 6; z <= 8; z += 0.25) expect(hillLift(s, x, z, 2)).toBe(0);
    expect(hillLift(s, 11.5, 9.5, 2)).toBeGreaterThan(1);
    expect(hillLift(s, 11.5, 9.5, 9)).toBe(0);
    expect(hillLift({ ...s, res: 'clay' }, 11.5, 9.5, 2)).toBe(0);
    expect(rectDistance(0, 0, { x: 3, y: 4, w: 1, h: 1 })).toBe(5);
  });
  it('rocks and bushes: the same every time, never on the way in front of the mine', () => {
    const s = { x: 40, y: 20, res: 'stone' }, p = hillProps(s);
    expect(hillProps(s)).toEqual(p);
    expect(p.length).toBeGreaterThan(10);
    for (const q of p) expect(q.z < 21.7 || q.x < 40.1 || q.x > 42.9).toBe(true);
  });
});

describe('Hole of a pit', () => {
  it('ground of the plot minus the hole, for all pit models', () => {
    for (const n of [...OWN_BUILDING_ASSETS.clayMine, ...OWN_BUILDING_ASSETS.sulfurMine]) {
      const o = ownBuildingPit(`buildings/${n}.lod1`);
      expect(o.length, n).toBeGreaterThan(20);
      for (const [x, z] of o) expect(Math.max(Math.abs(x), Math.abs(z)), n).toBeLessThan(1.45);
      const { points, faces } = holeTriangles(o);
      const sum = faces.reduce((s, f) => s + polygon(f.map((k) => points[k])), 0);
      expect(sum, n).toBeCloseTo(9 - polygon(o), 4);
    }
    expect(ownBuildingPit('buildings/iron_mine')).toBe(null);
    expect(ownBuildingPit(null)).toBe(null);
  });
});

describe('MineGround', () => {
  it('raises the ground at quarries and iron shafts only, without touching the simulation', () => {
    const { sim, terrain, mines } = world();
    const heights = Array.from(sim.map.heights), hash = sim.hash?.();
    mines.sync();
    for (const s of sim.shafts) {
      const lift = terrain.heightAt(s.x + 1.5, s.y - 0.1) - terrain.baseHeightAt(s.x + 1.5, s.y - 0.1);
      if (HILLS[s.res]) expect(lift, s.res).toBeGreaterThanOrEqual(0); else expect(lift, s.res).toBeLessThan(1);
    }
    expect(mines.relief.tiles.size).toBeGreaterThan(50);
    expect(Array.from(sim.map.heights)).toEqual(heights);
    expect(sim.hash?.()).toBe(hash);
    // unchanged state: nothing is computed again
    const spy = vi.spyOn(mines, 'build');
    mines.sync();
    expect(spy).not.toHaveBeenCalled();
  });

  it('the drawn ground covers the same area as before and has the height of heightAt', () => {
    const { terrain, mines } = world();
    mines.sync();
    const tiles = new Set(mines.relief.tiles.keys());
    expect(mines.cut.size).toBe(tiles.size);
    let sum = 0;
    for (const m of mines.meshes.values()) {
      sum += area(m.geometry);
      const p = m.geometry.attributes.position.array, n = m.geometry.attributes.normal.array;
      for (let k = 0; k < p.length; k += 3) {
        expect(Math.abs(p[k + 1] - terrain.heightAt(p[k], p[k + 2]))).toBeLessThan(0.01);
        expect(n[k + 1]).toBeGreaterThan(0);
      }
    }
    expect(sum).toBeCloseTo(tiles.size, 2);
  });

  it('opens a pit when the model stands there, new outline on upgrade, closed again after demolition', () => {
    const { sim, r, mines } = world();
    mines.sync();
    const before = indices(r.terrainChunks), s = sim.shafts.find((q) => q.res === 'sulfur'), key = `${s.x}:${s.y}`;
    const pit = (n) => ownBuildingPit(`buildings/sulfur_mine${n}`);
    r.buildings.set(1, building(s.x, s.y, 3, 3, { pit: pit('') }));
    mines.sync();
    expect(area(mines.meshes.get(key).geometry)).toBeCloseTo(9 - polygon(pit('')), 3);
    expect(indices(r.terrainChunks)).not.toEqual(before);
    r.buildings.set(1, building(s.x, s.y, 3, 3, { pit: pit('3') }));
    mines.sync();
    expect(area(mines.meshes.get(key).geometry)).toBeCloseTo(9 - polygon(pit('3')), 3);
    // construction site without visible model: ground closed
    const site = building(s.x, s.y, 3, 3, { pit: pit('3') });
    site.getObjectByName('body').visible = false;
    r.buildings.set(1, site);
    mines.sync();
    expect(mines.meshes.has(key)).toBe(false);
    expect(indices(r.terrainChunks)).toEqual(before);
  });

  it('a building or preview on the hill gets level ground, afterwards the hill is back', () => {
    const { sim, terrain, r, mines } = world(7);
    mines.sync();
    const t = [...mines.relief.tiles.values()].sort((a, b) => Math.max(...b.h) - Math.max(...a.h)).find((q) => q.x < q.site.x || q.x > q.site.x + 2 || q.z < q.site.y);
    const x = t.x + 0.5, z = t.z + 0.5, high = terrain.heightAt(x, z);
    expect(high).toBeGreaterThan(terrain.baseHeightAt(x, z) + 0.4);
    r.buildings.set(5, building(t.x, t.z, 1, 1));
    mines.sync();
    expect(terrain.heightAt(x, z)).toBe(terrain.baseHeightAt(x, z));
    r.buildings.clear();
    mines.sync();
    expect(terrain.heightAt(x, z)).toBe(high);
    mines.sync({ type: 'residence', x: t.x, y: t.z, w: 1, h: 1 });
    expect(terrain.heightAt(x, z)).toBe(terrain.baseHeightAt(x, z));
    mines.sync();
    expect(terrain.heightAt(x, z)).toBe(high);
    expect(sim.shafts.length).toBeGreaterThan(0);
  });

  it('shafts added or removed later (scripts, editor): hill follows, coarse mesh comes back', () => {
    const { sim, terrain, r, mines } = world(42, 'low');
    const shafts = sim.shafts, before = indices(r.terrainChunks);
    sim.shafts = [];
    mines.sync();
    expect(mines.meshes.size).toBe(0);
    sim.shafts = [shafts.find((s) => s.res === 'iron')];
    mines.sync();
    expect(mines.meshes.size).toBe(1);
    sim.shafts = [];
    mines.sync();
    expect(mines.meshes.size).toBe(0);
    expect(mines.relief.tiles.size).toBe(0);
    expect(indices(r.terrainChunks)).toEqual(before);
    expect([...terrain.pads.keys()]).toEqual([]);
  });
});
