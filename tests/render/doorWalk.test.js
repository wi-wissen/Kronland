import { describe, it, expect } from 'vitest';
import { DoorWalks, doorstep, tracksToDoors, SPEED } from '../../src/render/doorWalk.js';

const map = { width: 12, inBounds: (x, y) => x >= 0 && y >= 0 && x < 12 && y < 12, idx: (x, y) => y * 12 + x };
const farm = { kind: 'building', done: true, type: 'farm', level: 0, x: 3, y: 3, w: 4, h: 3 };
const at = (a, x, y) => a[y * 12 + x];
const run = (b, wear) => { const t = new Uint8Array(144); for (const [x, y, v] of wear) t[y * 12 + x] = v; return [t, tracksToDoors(t, new Uint8Array(144), [b], map)]; };

describe('Worn path to the door', () => {
  it('goes on from the tile in front of the door to the doorstep, nowhere else', () => {
    const [t, out] = run(farm, [[4, 6, 200]]);
    expect(at(out, 4, 5)).toBeGreaterThan(100);
    expect(at(out, 4, 4)).toBe(0);
    expect(at(out, 6, 5)).toBe(0);
    expect(at(out, 4, 6)).toBe(200);
    expect(at(t, 4, 5)).toBe(0); // the simulation keeps its tracks
  });

  it('a door nobody uses and a building site stay green', () => {
    expect([...run(farm, [])[1]].every((v) => v === 0)).toBe(true);
    // worn ground on another side does not count
    expect(at(run(farm, [[2, 4, 255]])[1], 4, 5)).toBe(0);
    expect(at(run({ ...farm, done: false }, [[4, 6, 200]])[1], 4, 5)).toBe(0);
  });

  it('works for a door on the right side', () => {
    const house = { ...farm, type: 'residence', w: 3 };
    expect(at(run(house, [[6, 5, 255]])[1], 5, 5)).toBeGreaterThan(20);
    expect(doorstep(house)).toEqual({ x: 5.75, z: 5.02 });
  });
});

describe('Walking through the door', () => {
  const door = () => ({ x: 0, z: -1 }), out = { x: 0, z: 0 };
  it('walks in to the doorstep, then on to the work place, and is gone afterwards', () => {
    const d = new DoorWalks(), spot = { x: 2, z: -1 };
    expect(d.update(1, false, out, door, null, 0)).toBeNull();
    const half = d.update(1, true, out, door, spot, 0.5 / SPEED);
    expect(half.z).toBeCloseTo(-0.5); expect(half.inside).toBe(true);
    const later = d.update(1, true, out, door, spot, 1.5 / SPEED);
    expect(later.x).toBeCloseTo(1); expect(later.z).toBeCloseTo(-1);
    expect(d.update(1, true, out, door, spot, 5)).toBeNull();
    // out again: starts at the work place and catches up with the simulation
    const o = d.update(1, false, out, door, null, 0);
    expect(o.x).toBeCloseTo(2);
    expect(d.update(1, false, out, door, null, 5)).toBeNull();
  });

  it('someone first seen inside does not walk in again, and without a door nothing changes', () => {
    const d = new DoorWalks();
    expect(d.update(1, true, out, door, null, 0.1)).toBeNull();
    expect(d.update(1, true, out, door, null, 0.1)).toBeNull();
    expect(d.update(1, false, out, () => null, null, 0.1)).toBeNull();
  });
});
