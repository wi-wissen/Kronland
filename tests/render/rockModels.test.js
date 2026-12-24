// Own rocks and resource piles: the file holds every model, small enough and with few triangles; seat in the ground.
import { readFileSync, statSync } from 'node:fs';
import { describe, it, expect } from 'vitest';
import { ROCK_FILE, BOULDERS, PEAKS, SMALL_ROCKS, PEBBLES, PILE_RES, PEAK_FOOT, peakSeat, pileName, rockSeat, swatchUv } from '../../src/render/rockModels.js';
import { LOD_PROFILES } from '../../src/render/lod.js';

const path = `public/models/buildings/${ROCK_FILE}.glb`;
const buf = readFileSync(path);
const json = JSON.parse(buf.subarray(20, 20 + buf.readUInt32LE(12)).toString());
/** Triangles and size (tiles) of a model of the file. */
const model = (name) => {
  const node = json.nodes.find((n) => n.name === name);
  if (!node) return null;
  const p = json.meshes[node.mesh].primitives[0], a = json.accessors[p.attributes.POSITION], s = node.scale ?? [1, 1, 1], t = node.translation ?? [0, 0, 0];
  const at = (v, i) => (a.normalized ? Math.max(-1, v[i] / 32767) : v[i]) * s[i] + t[i];
  return { tris: json.accessors[p.indices].count / 3, min: [0, 1, 2].map((i) => at(a.min, i)), max: [0, 1, 2].map((i) => at(a.max, i)) };
};

describe('rock file', () => {
  it('is one small file with one shared material and atlas', () => {
    expect(statSync(path).size).toBeLessThan(250_000);
    expect(json.materials).toHaveLength(1);
    expect(json.images).toHaveLength(2);
  });

  it('holds every model; stones have a coarser level', () => {
    for (const n of [...BOULDERS, ...PEAKS, ...SMALL_ROCKS]) expect(model(`${n}_far`).tris, n).toBeLessThan(model(n).tris * 0.65);
    for (const n of [PEBBLES, ...PILE_RES.map(pileName)]) expect(model(n), n).not.toBeNull();
  });

  it('stays within the triangle budget', () => {
    for (const n of [...BOULDERS, ...SMALL_ROCKS]) expect(model(n).tris, n).toBeLessThanOrEqual(80);
    for (const n of PEAKS) expect(model(n).tris, n).toBeLessThanOrEqual(120);
    expect(model(PEBBLES).tris).toBeLessThanOrEqual(24);
    for (const r of PILE_RES) expect(model(pileName(r)).tris, r).toBeLessThanOrEqual(260);
  });

  it('every stone reaches into the ground, piles keep their footprint', () => {
    for (const n of [...BOULDERS, ...PEAKS, ...SMALL_ROCKS, PEBBLES, ...PILE_RES.map(pileName)]) expect(model(n).min[1], n).toBeLessThan(-0.02);
    for (const r of PILE_RES) {
      const { min, max } = model(pileName(r));
      for (const i of [0, 2]) { expect(max[i] - min[i], r).toBeGreaterThan(1.1); expect(max[i] - min[i], r).toBeLessThan(1.5); }
    }
  });
});

describe('rock data', () => {
  it('peaks stand upright and deep, boulders lie on the slope', () => {
    expect(rockSeat('peak_tooth').lean).toBeLessThan(rockSeat('boulder_slab').lean);
    expect(rockSeat('peak_tooth').sink).toBeGreaterThan(rockSeat('rock').sink);
  });
  it('a peak stands on a crest with its foot in the ground, never on a flank', () => {
    const crest = (u, v) => 9 - 0.5 * v * v, seat = peakSeat(crest, 1, 0);
    expect(seat.y).toBeLessThan(crest(0, 0));
    for (let a = 0; a < 6.3; a += 0.3) expect(seat.y - PEAK_FOOT.deep).toBeLessThan(crest(Math.cos(a) * PEAK_FOOT.x, Math.sin(a) * PEAK_FOOT.z));
    expect(peakSeat(crest, 1, Math.PI / 2)).toBeNull(); // across the crest its ends would hang over the slopes
    expect(peakSeat((u) => 9 - u, 1, 0)).toBeNull(); // flank
    expect(peakSeat((u, v) => 9 - 2 * (u * u + v * v), 1, 0)).toBeNull(); // needle too narrow
    expect(model(PEAKS[0]).min[1]).toBeLessThan(-PEAK_FOOT.deep + 0.1);
  });
  it('unknown resources fall back to stone; plain colours lie in the bottom strip', () => {
    expect(pileName('sulfur')).toBe('pile_sulfur');
    expect(pileName('silver')).toBe('pile_stone');
    for (const r of PILE_RES) { const [u, v] = swatchUv(r); expect(u).toBeLessThan(0.12); expect(v).toBeGreaterThan(1 - 24 / 1024); }
  });
  it('one step for rocks: coarser and without shadow', () => { expect(LOD_PROFILES.rock.thresholds).toHaveLength(1); });
});
