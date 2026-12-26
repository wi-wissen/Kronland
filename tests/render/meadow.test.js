// Meadow: patches of tufts, drifts of flowers and the plants themselves (soft tufts within a small triangle budget).
import { describe, it, expect } from 'vitest';
import { grassPatch, flowerDrift, DRIFT_KINDS } from '../../src/render/meadow.js';
import { grassTuft, flowerPatch, cloverPatch } from '../../src/render/nature.js';

const tris = (g) => g.attributes.position.count / 3;

describe('patches of the meadow', () => {
  it('leaves short lawn and forms thick patches instead of an even spread', () => {
    let open = 0, thick = 0, n = 0;
    for (let z = 0; z < 60; z++) for (let x = 0; x < 60; x++) { const g = grassPatch(x + 0.3, z + 0.7); n++; if (g < 0.1) open++; if (g > 0.9) thick++; }
    expect(open / n).toBeGreaterThan(0.2);
    expect(thick / n).toBeGreaterThan(0.2);
  });

  it('neighbouring flowers share a kind, every kind occurs', () => {
    const seen = new Set();
    let same = 0, n = 0;
    for (let z = 0; z < 120; z += 2) for (let x = 0; x < 120; x += 2) {
      const a = flowerDrift(x, z);
      seen.add(a.kind); n++;
      if (a.kind === flowerDrift(x + 0.6, z).kind) same++;
    }
    expect([...seen].sort()).toEqual([...DRIFT_KINDS].sort());
    expect(same / n).toBeGreaterThan(0.75);
  });
});

describe('plants', () => {
  it('stay cheap: on "low" and in the distance no more triangles than the earlier spiky tufts', () => {
    expect(tris(grassTuft(3, { lite: true }))).toBeLessThanOrEqual(7);
    expect(tris(flowerPatch(7, 0xffffff, { lite: true }))).toBeLessThanOrEqual(30);
    expect(tris(grassTuft(3))).toBeLessThanOrEqual(36);
    expect(tris(cloverPatch(15))).toBeLessThanOrEqual(130);
    expect(tris(cloverPatch(15, true))).toBeLessThanOrEqual(60);
  });

  it('stand on the ground, are low and lit like it (normals up)', () => {
    for (const g of [grassTuft(3), grassTuft(3, { lite: true }), flowerPatch(9, 0xffcc00), cloverPatch(15)]) {
      g.computeBoundingBox();
      expect(g.boundingBox.min.y).toBeGreaterThanOrEqual(-0.001);
      expect(g.boundingBox.max.y).toBeLessThan(0.35);
      const n = g.attributes.normal;
      for (let i = 0; i < n.count; i++) expect(n.getY(i)).toBe(1);
    }
  });
});
