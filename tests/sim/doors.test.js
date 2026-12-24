import { describe, it, expect } from 'vitest';
import { newSim, quickBuild, workersOfPlayer } from './helpers.js';
import { DOORS, doorOf } from '../../src/sim/data/doors.js';
import { BUILDINGS } from '../../src/sim/data/buildings.js';
import { doorTile, reachableDoor, exitTile } from '../../src/sim/systems/doors.js';
import { toTile, tileCenter } from '../../src/sim/fixed.js';

const tileOf = (sim, e) => sim.map.idx(toTile(e.px), toTile(e.py));

describe('Doors', () => {
  it('every door lies on its side of the plot, for every level', () => {
    for (const [type, levels] of Object.entries(DOORS)) {
      const d = BUILDINGS[type];
      expect(d, type).toBeDefined();
      expect(levels.length, type).toBeLessThanOrEqual(d.levels.length);
      for (const [side, along, depth] of levels) {
        expect(['s', 'e']).toContain(side);
        expect(along).toBeGreaterThan(0); expect(along).toBeLessThan((side === 's' ? d.w : d.h) * 1000);
        expect(depth).toBeGreaterThanOrEqual(0); expect(depth).toBeLessThan((side === 's' ? d.h : d.w) * 1000);
        expect(Number.isInteger(along) && Number.isInteger(depth)).toBe(true);
      }
    }
    expect(doorOf('headquarters')).toBeNull();
  });

  it('workers enter workplace, farm and house in front of the door', () => {
    const sim = newSim();
    for (const t of ['residence', 'farm', 'stonemason']) quickBuild(sim, t);
    sim.players[0].raw.stone = 1e5;
    const seen = new Set(), was = new Map();
    for (let t = 0; t < 3000; t++) {
      sim.step();
      for (const w of workersOfPlayer(sim)) {
        if (w.inside && !was.get(w.id)) {
          const b = sim.entities.get(w.state === 'working' ? w.workplace : w.target);
          if (reachableDoor(sim, w, b) >= 0) { expect(tileOf(sim, w), b.type).toBe(doorTile(sim.map, b)); seen.add(b.type); }
        }
        was.set(w.id, w.inside);
      }
    }
    expect([...seen].sort()).toEqual(['farm', 'residence', 'stonemason']);
  });

  it('a built-up door locks nobody out: they use another side', () => {
    const sim = newSim();
    const wp = quickBuild(sim, 'stonemason'), k = doorTile(sim.map, wp);
    sim.map.occupy(k % sim.map.width, (k / sim.map.width) | 0, 1, 1, 999999);
    sim.players[0].raw.stone = 1e5;
    let worked = false;
    for (let t = 0; t < 1500 && !worked; t++) { sim.step(); worked = workersOfPlayer(sim).some((w) => w.state === 'working'); }
    expect(worked).toBe(true);
  });

  it('recruits step out at the door, the next one beside the first', () => {
    const sim = newSim();
    const b = quickBuild(sim, 'barracks'), first = exitTile(sim, b);
    expect(first).toBe(doorTile(sim.map, b));
    const L = sim.spawnLeader(0, 'sword1', first % sim.map.width, (first / sim.map.width) | 0, 0);
    expect(tileOf(sim, L)).toBe(first);
    const second = exitTile(sim, b);
    expect(second).not.toBe(first);
    expect(Math.abs(second % sim.map.width - first % sim.map.width)).toBe(1);
    expect(tileCenter(1)).toBeGreaterThan(0);
  });
});
