// Terrain mesh: apply sim height changes region by region (building on a slope).
import { describe, it, expect, vi } from 'vitest';
import * as THREE from 'three';

vi.mock('../../src/render/textures.js', () => ({
  TEX_REPEAT: 6, ROCK_REPEAT: 9,
  terrainTextures: () => new Proxy({}, { get: () => new THREE.Texture() }),
}));

const { Terrain, forestCover } = await import('../../src/render/terrain.js');
const { QUALITY_PRESETS } = await import('../../src/render/quality.js');
const { ChunkedInstances } = await import('../../src/render/lod.js');
const { Sim } = await import('../../src/sim/sim.js');
const { levelSite } = await import('../../src/sim/systems/terrain.js');
const { WATER, OCCUPIED, RESERVED, CLIFF } = await import('../../src/sim/map.js');

const Q = { ...QUALITY_PRESETS.medium, tier: 'medium', margin: 4 };

/** Find a 3×3 slope area. */
function slopeSite(sim) {
  const m = sim.map;
  for (let y = 4; y < m.height - 8; y++) for (let x = 4; x < m.width - 8; x++) {
    if (!m.rectFree(x - 1, y - 1, 5, 5, WATER | OCCUPIED | RESERVED | CLIFF)) continue;
    if (m.slope(x, y, 3, 3) >= 150) return { x, y };
  }
  return null;
}

const maxDiff = (a, b) => { let d = 0; for (let i = 0; i < a.length; i++) d = Math.max(d, Math.abs(a[i] - b[i])); return d; };

describe('Terrain.updateArea', () => {
  it('yields the same mesh after levelling as a rebuild', () => {
    const sim = new Sim({ seed: 42 });
    const t = new Terrain(sim.map, sim.waterLevel, Q);
    const site = slopeSite(sim);
    // Creating the game already levels under the start buildings; those events are in the mesh of `t` and must not be
    // taken for the one of this site
    sim.events = [];
    expect(levelSite(sim, site.x, site.y, 3, 3)).toBe(true);
    const ev = sim.events.find((e) => e.type === 'terrainChanged');
    t.updateArea(ev.x, ev.y, ev.w, ev.h);
    const fresh = new Terrain(sim.map, sim.waterLevel, Q);
    expect(maxDiff(t.grid, fresh.grid)).toBeLessThan(1e-6);
    expect(maxDiff(t.geometry.attributes.position.array, fresh.geometry.attributes.position.array)).toBeLessThan(1e-6);
    expect(maxDiff(t.geometry.attributes.normal.array, fresh.geometry.attributes.normal.array)).toBeLessThan(1e-4);
    expect(maxDiff(t.splatA, fresh.splatA)).toBeLessThan(1e-4);
  });

  it('stays equal to a rebuild after many sites, also at the map edges', () => {
    const sim = new Sim({ seed: 7 }), m = sim.map;
    const t = new Terrain(m, sim.waterLevel, Q);
    const sites = [[0, 0], [m.width - 5, m.height - 5], [0, 40], [40, m.height - 5]];
    for (let i = 0; i < 24; i++) sites.push([1 + ((i * 37) % 90), 1 + ((i * 53) % 90)]);
    let levelled = 0;
    sites.forEach(([x, y], i) => {
      sim.events = [];
      const w = 3 + (i % 3);
      if (levelSite(sim, x, y, w, w)) levelled++;
      for (const e of sim.events) t.updateArea(e.x, e.y, e.w, e.h);
    });
    expect(levelled).toBeGreaterThan(15);
    const fresh = new Terrain(m, sim.waterLevel, Q);
    expect(maxDiff(t.grid, fresh.grid)).toBeLessThan(1e-6);
    // Which cliff tiles are divided is decided when the mesh is built: compare the points by their place, not by their number
    const n = fresh.GW * fresh.GH, at = new Map(fresh.cliff.points.map(([x, z], i) => [`${x},${z}`, n + i]));
    const pairs = Array.from({ length: n }, (_, k) => [k, k]);
    t.cliff.points.forEach(([x, z], i) => { const k = at.get(`${x},${z}`); if (k !== undefined) pairs.push([n + i, k]); });
    expect(pairs.length - n).toBeGreaterThan(t.cliff.points.length * 0.95);
    for (const [size, a, b] of [[3, t.geometry.attributes.position.array, fresh.geometry.attributes.position.array], [3, t.geometry.attributes.normal.array, fresh.geometry.attributes.normal.array], [4, t.splatA, fresh.splatA], [4, t.splatB, fresh.splatB]]) {
      let d = 0;
      for (const [k, l] of pairs) for (let c = 0; c < size; c++) d = Math.max(d, Math.abs(a[k * size + c] - b[l * size + c]));
      expect(d).toBeLessThan(1e-4);
    }
  });

  it('building area (setPad) is exactly flat in the mesh at the sim height', () => {
    const sim = new Sim({ seed: 42 });
    const site = slopeSite(sim);
    levelSite(sim, site.x, site.y, 3, 3);
    const t = new Terrain(sim.map, sim.waterLevel, Q);
    t.setPad(1, site.x, site.y, 3, 3);
    const y = t.padY(sim.map.heights[sim.map.idx(site.x, site.y)]);
    for (let j = 0; j <= 12; j++) for (let i = 0; i <= 12; i++) {
      expect(Math.abs(t.heightAt(site.x + i / 4, site.y + j / 4) - y)).toBeLessThan(1e-5);
    }
    // demolition: pad gone, mesh as without pad
    t.clearPad(1);
    const fresh = new Terrain(sim.map, sim.waterLevel, Q);
    expect(maxDiff(t.grid, fresh.grid)).toBeLessThan(1e-6);
  });
});

describe('ChunkedInstances.shiftY', () => {
  it('shifts only visible instances in the range', () => {
    const geo = new THREE.BoxGeometry(1, 1, 1);
    const ci = new ChunkedInstances({ name: 't', chunkSize: 4, levels: [{ geometry: geo, material: new THREE.MeshBasicMaterial() }] });
    const m = new THREE.Matrix4();
    const a = ci.add(1, 1, m.clone().setPosition(1, 0, 1));
    ci.add(10, 10, m.clone().setPosition(10, 0, 10));
    const c = ci.add(2, 2, m.clone().setPosition(2, 0, 2));
    ci.finalize(new THREE.Group());
    ci.hide(c);
    ci.shiftY(0, 0, 5, 5, () => 0.5);
    const chunk = ci.chunks[ci.keyToChunk.get(a.key)];
    expect(chunk.matrices[a.index * 16 + 13]).toBeCloseTo(0.5);
    expect(chunk.matrices[c.index * 16 + 13]).toBe(0); // hidden stays hidden
    const far = ci.chunks.find((ch) => ch !== chunk);
    expect(far.matrices[13]).toBe(0);
  });
});

describe('Ground around buildings and in the woods', () => {
  it('a building does not change the ground around it: bare earth comes from the tracks only', () => {
    const sim = new Sim({ seed: 42 });
    const t = new Terrain(sim.map, sim.waterLevel, Q);
    const hq = sim.findBuilding(0, 'headquarters');
    const a = t.splatA.slice(), b = t.splatB.slice();
    t.setPad(7, hq.x, hq.y, hq.w, hq.h);
    // the castle stands on level ground: same weights with and without its plot
    let diff = 0;
    for (let i = 0; i < a.length; i++) diff = Math.max(diff, Math.abs(a[i] - t.splatA[i]), Math.abs(b[i] - t.splatB[i]));
    expect(diff).toBeLessThan(0.05);
  });

  it('forest cover counts trees, not the tiles of a building', () => {
    const W = 12, H = 12, flags = new Uint8Array(W * H), owner = new Int32Array(W * H);
    let id = 1;
    for (let y = 1; y < 5; y++) for (let x = 1; x < 5; x++) { flags[y * W + x] = OCCUPIED; owner[y * W + x] = id++; }
    for (let y = 7; y < 11; y++) for (let x = 7; x < 11; x++) { flags[y * W + x] = OCCUPIED; owner[y * W + x] = 99; }
    const f = forestCover({ width: W, height: H, flags, owner });
    expect(f[3 * W + 3]).toBe(1);
    expect(f[9 * W + 9]).toBe(0);
  });
});
