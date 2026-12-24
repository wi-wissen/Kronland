import { describe, it, expect } from 'vitest';
import { iceHole, holeCorner } from '../../src/render/iceHole.js';

describe('Hole in the ice', () => {
  it('has a ragged edge, always the same, wide enough for a figure and within one tile and a bit', () => {
    const r = Array.from({ length: 11 }, (_, i) => Math.hypot(holeCorner(i).x, holeCorner(i).z));
    expect(Math.min(...r)).toBeGreaterThan(0.35);
    expect(Math.max(...r)).toBeLessThan(0.7);
    expect(new Set(r.map((v) => v.toFixed(3))).size).toBeGreaterThan(5);
    const g = iceHole();
    expect(g.children.length).toBe(12); // the water and the plates
    // the water lies above the ice, otherwise the lake would cover it
    expect(g.children[0].position.y).toBeGreaterThan(0);
  });
});
