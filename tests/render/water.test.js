// Water: smooth bank, flow, pattern texture, places of lilies and stones, foam around bridge piers.
import { describe, it, expect, vi } from 'vitest';
import * as THREE from 'three';

vi.mock('../../src/render/textures.js', () => ({
  TEX_REPEAT: 6, ROCK_REPEAT: 9,
  terrainTextures: () => new Proxy({}, { get: () => new THREE.Texture() }),
}));

const { Terrain } = await import('../../src/render/terrain.js');
const { Water } = await import('../../src/render/water.js');
const { signedDistance, shoreDistance, flowField, wavePattern, tileShoreDistance, sampleField } = await import('../../src/render/waterField.js');
const { contactBoxes, decorPlaces } = await import('../../src/render/waterDecor.js');
const { QUALITY_PRESETS } = await import('../../src/render/quality.js');
const { Sim } = await import('../../src/sim/sim.js');
const { WATER } = await import('../../src/sim/map.js');

/** Map from rows of characters: ~ = water. */
const drawn = (rows) => ({ width: rows[0].length, height: rows.length, flags: Uint8Array.from(rows.join(''), (c) => (c === '~' ? WATER : 0)) });

describe('waterField', () => {
  it('measures the distance to the bank in tiles, positive in the water', () => {
    const w = 24, h = 8, level = new Float32Array(w * h);
    for (let k = 0; k < level.length; k++) level[k] = k % w < 12 ? 1 : -1;
    const d = signedDistance(level, w, h, 0.5);
    expect(d[4 * w + 16]).toBeCloseTo(2.25, 1); // cell middles at 11 and 12: the border lies between them
    expect(d[4 * w + 7]).toBeCloseTo(-2.25, 1);
  });

  it('rounds corners inwards: the drawn water never reaches over higher ground', () => {
    const w = 32, h = 32, level = new Float32Array(w * h).fill(0.4);
    for (let y = 8; y < 24; y++) for (let x = 8; x < 24; x++) level[y * w + x] = -0.4;
    const d = shoreDistance(level, w, h, 0.5);
    expect(d[8 * w + 8]).toBeLessThan(0.1); // corner cut off
    expect(d[16 * w + 9]).toBeGreaterThan(0.2); // the middle of the side stays
    for (let k = 0; k < level.length; k++) if (level[k] > 0) expect(d[k]).toBeLessThan(0.15);
  });

  it('narrow channels stay open', () => {
    const w = 32, h = 32, level = new Float32Array(w * h).fill(1.5);
    for (let x = 0; x < w; x++) for (const y of [15, 16]) level[y * w + x] = -0.4; // one tile wide
    const d = shoreDistance(level, w, h, 0.5);
    expect(Math.max(d[15 * w + 16], d[16 * w + 16])).toBeGreaterThan(0);
  });

  it('rivers flow to the map edge, also behind a ford, ponds stand still', () => {
    const m = drawn([
      '....................', '....................', '..~~~~~~~~.~~~~~~~~~', '..~~~~~~~~.~~~~~~~~~',
      '....................', '....................', '....................', '....................',
      '...~~~~.............', '...~~~~.............', '....................', '....................',
    ]);
    const f = flowField(m), at = (x, y) => [f[(y * m.width + x) * 2], f[(y * m.width + x) * 2 + 1]];
    expect(at(14, 2)[0]).toBeGreaterThan(0.2);
    expect(at(5, 3)[0]).toBeGreaterThan(0.2);
    expect(Math.abs(at(5, 3)[1])).toBeLessThan(0.1);
    for (let k = 0; k < f.length; k += 2) expect(f[k] * f[k] + f[k + 1] * f[k + 1]).toBeLessThanOrEqual(1.0001);
    const pond = flowField(drawn(Array.from({ length: 12 }, (_, y) => (y > 3 && y < 8 ? '...~~~~~....' : '............'))));
    expect(pond.every((v) => v === 0)).toBe(true);
  });

  it('the pattern texture repeats without a seam', () => {
    const n = 64, p = wavePattern(n);
    // the step over the edge is no larger than the largest step inside
    for (const c of [1, 3]) {
      let inside = 0, seam = 0;
      for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
        const d = Math.abs(p[(y * n + x) * 4 + c] - p[(y * n + ((x + 1) % n)) * 4 + c]);
        if (x === n - 1) seam = Math.max(seam, d); else inside = Math.max(inside, d);
      }
      expect(seam).toBeLessThanOrEqual(inside);
    }
  });

  it('distance to the tile border comes from the flags', () => {
    const f = tileShoreDistance(drawn(Array.from({ length: 12 }, () => '......~~~~~~')));
    expect(sampleField(f, 6, 6)).toBeCloseTo(0, 1);
    expect(sampleField(f, 9, 6)).toBeCloseTo(3, 0);
    expect(sampleField(f, 3, 6)).toBeCloseTo(-3, 0);
  });
});

describe('Water on a generated map', () => {
  for (const tier of ['low', 'high']) {
    it(`water tiles look like water, land tiles do not (${tier})`, () => {
      const sim = new Sim({ seed: 42 }), m = sim.map;
      const t = new Terrain(m, sim.waterLevel, QUALITY_PRESETS[tier]);
      const water = new Water(t, QUALITY_PRESETS[tier]);
      let wet = 0, shown = 0, land = 0, flooded = 0;
      for (let y = 0; y < m.height; y++) for (let x = 0; x < m.width; x++) {
        const s = water.shoreAt(x + 0.5, y + 0.5);
        if (m.flags[m.idx(x, y)] & WATER) { wet++; if (s > 0) shown++; } else { land++; if (s > 0.1 && t.heightAt(x + 0.5, y + 0.5) < t.surfaceY) flooded++; }
      }
      expect(shown / wet).toBeGreaterThan(0.9); // the terrain itself covers about 6 %
      expect(flooded / land).toBeLessThan(0.002);
      // lilies and stones stand in the water and leave bridge sites free
      const places = decorPlaces(m, (x, z) => water.decor.at(x, z), sim.bridgeSites);
      expect(places.length).toBeGreaterThan(5);
      expect(places).toEqual(decorPlaces(m, (x, z) => water.decor.at(x, z), sim.bridgeSites));
      for (const p of places) {
        expect(water.shoreAt(p.x, p.z)).toBeGreaterThan(0.2);
        for (const b of sim.bridgeSites) expect(p.x > b.x && p.x < b.x + b.w && p.z > b.y && p.z < b.y + b.h).toBe(false);
      }
      // cells without water are left out of the plane
      const cells = water.mesh.geometry.index.count / 6;
      expect(cells).toBeLessThan(((t.W + 2 * t.M + 60) / 8) ** 2 * 0.95);
      water.decor.build(sim.bridgeSites);
      // the low level has no foam rings (extra draw calls); in winter they are hidden
      const rings = water.decor.group.children.filter((c) => c.userData.ring);
      expect(rings.length > 0).toBe(tier === 'high');
      water.setWeather('winter');
      expect(rings.every((c) => !c.visible)).toBe(true);
      expect(water.uniforms.uIce.value).toBe(1);
      water.dispose();
    });
  }
});

describe('Foam around bridge piers', () => {
  const pier = (x, z) => { const g = new THREE.BoxGeometry(0.2, 2, 0.2).toNonIndexed().translate(x, 0, z).attributes.position.array; return Array.from({ length: g.length / 9 }, (_, i) => Array.from(g.slice(i * 9, i * 9 + 9))); };

  it('finds one box per pier at the height of the water', () => {
    const boxes = contactBoxes([...pier(0, 0), ...pier(2, 1)], 0.3).sort((a, b) => a.x - b.x);
    expect(boxes).toHaveLength(2);
    expect(boxes[1].x).toBeCloseTo(2, 5); expect(boxes[1].z).toBeCloseTo(1, 5);
    expect(boxes[1].hx).toBeCloseTo(0.1, 5);
    expect(contactBoxes(pier(0, 0), 5)).toHaveLength(0);
  });

  it('follows the drawn bridges: once per model, gone with it', () => {
    const sim = new Sim({ seed: 42 }), q = QUALITY_PRESETS.high;
    const water = new Water(new Terrain(sim.map, sim.waterLevel, q), q);
    const g = new THREE.Group(), body = new THREE.Mesh(new THREE.BoxGeometry(0.2, 3, 0.2));
    g.add(body); g.position.y = water.terrain.surfaceY; g.userData.noPad = true; g.userData.body = body;
    const all = new Map([[7, g]]);
    water.update(1, all);
    const { mesh } = water.decor.contacts.get(7);
    water.update(2, all);
    expect(water.decor.contacts.get(7).mesh).toBe(mesh);
    expect(mesh.geometry.attributes.position.count).toBe(6);
    all.delete(7); water.update(3, all);
    expect(water.decor.contacts.size).toBe(0);
    expect(water.decor.group.children).toHaveLength(0);
  });
});

it('the ground reads the field map of the water that is there: rebuilt in the map editor, none after disposal', () => {
  const q = QUALITY_PRESETS.high, sim = new Sim({ seed: 42, players: 2 }), t = new Terrain(sim.map, sim.waterLevel, q), u = t.uniforms;
  const first = new Water(t, q);
  expect(u.uField.value).toBe(first.fieldTex);
  first.update(3);
  expect(u.uShoreTime.value).toBe(3);
  first.dispose();
  expect(u.uField.value).toBeNull();
  const second = new Water(t, q);
  first.dispose(); // late disposal of the old one leaves the new one alone
  expect(u.uField.value).toBe(second.fieldTex);
  expect(u.uShoreOn.value).toBe(1);
  expect(new Water(t, QUALITY_PRESETS.low).terrain.uniforms.uShoreOn.value).toBe(0);
});
