// Settlement spots carry their own size: save games and editor maps from the time when the village centre had
// 4×4 tiles (fixtures/village4x4.json) keep their spots and village centres, new spots are as large as today.

import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import { Sim } from '../../src/sim/sim.js';
import { saveGame, loadGame } from '../../src/sim/serialize.js';
import { BUILDINGS } from '../../src/sim/data/buildings.js';
import { RESERVED } from '../../src/sim/map.js';
import { terrainOf } from '../../src/sim/world.js';
import { applyEdit } from '../../src/sim/editor/edit.js';
import { addSpot } from '../../src/sim/missions/setupApi.js';
import { generateMap } from '../../src/sim/mapgen.js';

const old = JSON.parse(readFileSync(new URL('./fixtures/village4x4.json', import.meta.url), 'utf8'));
const VC = BUILDINGS.villageCenter;
const oldMap = () => new Sim({ seed: 5, players: 1, world: { terrain: old.terrain }, heroes: [null], fog: false });
const reserved = (m, s) => { for (let y = s.y; y < s.y + s.h; y++) for (let x = s.x; x < s.x + s.w; x++) if (!(m.flags[m.idx(x, y)] & RESERVED)) return false; return true; };
const centres = (sim) => [...sim.entities.values()].filter((e) => e.type === 'villageCenter');
const overlap = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
const rich = (sim) => { for (const r of Object.keys(sim.players[0].stock)) sim.players[0].stock[r] = 5000; };

/** Every building stands on its own tiles only, and no two spots or shafts share a tile. */
function checkSites(sim) {
  for (const b of centres(sim)) for (let y = b.y; y < b.y + b.h; y++) for (let x = b.x; x < b.x + b.w; x++) expect(sim.map.owner[sim.map.idx(x, y)]).toBe(b.id);
  const sites = [...sim.spots, ...sim.shafts.map((s) => ({ ...s, w: 3, h: 3 }))];
  sites.forEach((a, i) => { for (const b of sites.slice(i + 1)) expect(overlap(a, b), JSON.stringify([a, b])).toBe(false); });
}

describe('Old save game with 4×4 settlement spots', () => {
  it('the fixture really is in the old format', () => {
    expect(old.save.spots).toHaveLength(3);
    for (const s of old.save.spots) expect(Object.keys(s)).toEqual(['x', 'y']);
    for (const f of old.terrain.features.filter((q) => q.kind === 'spot')) expect(f.w).toBeUndefined();
  });

  it('loads, keeps the centres, finishes the construction site and upgrades', () => {
    const sim = loadGame(old.save);
    expect(sim.spots.map((s) => [s.w, s.h])).toEqual([[4, 4], [4, 4], [4, 4]]);
    checkSites(sim);
    const site = centres(sim).find((b) => !b.done);
    for (let i = 0; i < 3000 && !site.done; i++) sim.step();
    expect(site.done).toBe(true);
    expect([site.w, site.h]).toEqual([4, 4]);
    expect(sim.popLimit(0)).toBe(2 * VC.levels[0].population);
    for (const t of ['education', 'trade']) sim.players[0].techs.add(t);
    sim.step([{ type: 'upgradeBuilding', player: 0, building: site.id }]);
    for (let i = 0; i < 1000 && site.level < 1; i++) sim.step();
    expect(site.level).toBe(1);
  });

  it('a free old spot takes a village centre in its own size, also after demolition', () => {
    const sim = loadGame(old.save);
    rich(sim);
    const spot = sim.spots.find((s) => !centres(sim).some((b) => b.x === s.x && b.y === s.y));
    for (let round = 0; round < 2; round++) {
      expect(sim.checkPlacement(0, 'villageCenter', spot.x, spot.y)).toBeNull();
      sim.step([{ type: 'placeBuilding', player: 0, building: 'villageCenter', x: spot.x, y: spot.y, units: [] }]);
      const b = centres(sim).find((q) => q.x === spot.x && q.y === spot.y);
      expect([b.w, b.h]).toEqual([4, 4]);
      checkSites(sim);
      sim.removeEntity(b);
    }
  });

  it('saved again in the new format it continues the same', () => {
    const a = loadGame(old.save), b = loadGame(JSON.parse(JSON.stringify(saveGame(loadGame(old.save)))));
    expect(b.spots).toEqual(a.spots);
    for (let i = 0; i < 500; i++) { a.step(); b.step(); }
    expect(b.hash()).toBe(a.hash());
  });
});

describe('Old editor map with 4×4 settlement spots', () => {
  it('starts with castle and village centre; nothing next to the spots is lost or overlapped', () => {
    const sim = oldMap();
    expect(sim.findBuilding(0, 'headquarters')).toBeTruthy();
    expect(centres(sim).map((b) => [b.w, b.h])).toEqual([[4, 4]]);
    for (const s of sim.spots) expect(reserved(sim.map, s)).toBe(true);
    checkSites(sim);
    const kinds = (list) => ['tree', 'pile', 'shaft', 'spot'].map((k) => list.filter((f) => f.kind === k).length);
    expect(kinds(terrainOf(sim).features)).toEqual(kinds(old.terrain.features));
    // a tree directly beside the second spot would stand inside a 5×5 area
    expect([...sim.entities.values()].some((e) => e.kind === 'tree' && e.x === 28 && e.y === 28)).toBe(true);
  });

  it('exported again the spots keep their size; the editor erases exactly their area', () => {
    const t = terrainOf(oldMap());
    expect(t.features.filter((f) => f.kind === 'spot').map((f) => [f.w, f.h])).toEqual([[4, 4], [4, 4], [4, 4]]);
    const sim = new Sim({ seed: 5, players: 1, world: { terrain: t }, heroes: [null], fog: false });
    const s = sim.spots.find((q) => q.x === 30);
    applyEdit(sim, { tool: 'erase', x: s.x + s.w, y: s.y, r: 0 });
    expect(sim.spots).toContain(s);
    applyEdit(sim, { tool: 'erase', x: s.x + s.w - 1, y: s.y + s.h - 1, r: 0 });
    expect(sim.spots).not.toContain(s);
    for (let y = s.y; y < s.y + s.h; y++) for (let x = s.x; x < s.x + s.w; x++) expect(sim.map.flags[sim.map.idx(x, y)] & RESERVED).toBe(0);
  });
});

describe('New settlement spots', () => {
  it('map generator, editor tool and scripts create them in the size of the village centre', () => {
    expect([VC.w, VC.h]).toEqual([5, 5]);
    for (const [seed, size, players] of [[1, 96, 2], [42, 96, 2], [5, 128, 3], [9, 160, 4]]) {
      const g = generateMap(seed, { size, players });
      for (const f of g.features.filter((q) => q.kind === 'spot')) { expect([f.w, f.h]).toEqual([VC.w, VC.h]); expect(reserved(g.map, f)).toBe(true); }
      const sim = new Sim({ seed, size, players });
      for (let p = 0; p < players; p++) expect(sim.findBuilding(p, 'villageCenter'), `seed ${seed}, player ${p}`).toMatchObject({ w: VC.w, h: VC.h, done: true });
      checkSites(sim);
    }
    const sim = oldMap();
    expect(applyEdit(sim, { tool: 'spot', x: 10, y: 30 }).changed).toBe(true);
    expect(sim.spots.at(-1)).toMatchObject({ x: 8, y: 28, w: VC.w, h: VC.h });
    expect(addSpot(sim, { x: 32, y: 12 })).toMatchObject({ w: VC.w, h: VC.h });
    checkSites(sim);
  });
});
