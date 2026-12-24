// World editor: brushes for big maps, copy and paste, mirrored and rotated maps, start spots, the map check and the
// free game on an own map.

import { describe, it, expect } from 'vitest';
import { applyEdit, editorSim, withTerrain } from '../../src/sim/editor/edit.js';
import { applyThing, bridgeSiteOk, checkThing } from '../../src/sim/editor/things.js';
import { mirrorMap, pasteArea, readArea, turnArea } from '../../src/sim/editor/area.js';
import { addStart, dropPlayer, emptyMap, moveStart, randomMap } from '../../src/sim/editor/starts.js';
import { checkMap } from '../../src/sim/editor/check.js';
import { mapProblem, mapSeats, ownMapOptions } from '../../src/sim/ownMap.js';
import { validateScenario } from '../../src/sim/scripting/scenario.js';
import { loadGame, saveGame } from '../../src/sim/serialize.js';
import { addAi } from '../../src/ai/runner.js';
import { Sim } from '../../src/sim/sim.js';
import { BUILDINGS } from '../../src/sim/data/buildings.js';
import { WATER, CLIFF, BRIDGE } from '../../src/sim/map.js';
import { terrainOf } from '../../src/sim/world.js';

const json = (v) => JSON.parse(JSON.stringify(v));
const flag = (sim, x, y, f) => !!(sim.map.flags[sim.map.idx(x, y)] & f);
const line = (sim, tool, x, y0, y1, o = {}) => { for (let y = y0; y <= y1; y++) applyEdit(sim, { tool, x, y, ...o }); };
const codes = (sim, o = { free: true }) => checkMap(sim, o).map((p) => p.code);

/** 96×96, two starts, a river from north to south with a bridge site, deposits and a bandit camp on both banks. */
export function builtMap() {
  let s = emptyMap({ size: 96, players: 2 });
  const sim = editorSim(s);
  line(sim, 'river', 48, 0, 95, { r: 1 });
  expect(applyEdit(sim, { tool: 'bridge', x: 48, y: 48 })).toMatchObject({ changed: true });
  for (const [x, y, res] of [[30, 12, 'clay'], [30, 20, 'stone'], [12, 30, 'iron'], [20, 30, 'sulfur']]) {
    expect(applyEdit(sim, { tool: 'shaft', x, y, res }).changed).toBe(true);
    expect(applyEdit(sim, { tool: 'shaft', x: 95 - x, y: 95 - y, res }).changed).toBe(true);
  }
  expect(applyEdit(sim, { tool: 'spot', x: 30, y: 34 }).changed).toBe(true);
  expect(applyEdit(sim, { tool: 'spot', x: 65, y: 61 }).changed).toBe(true);
  const add = (thing) => expect(applyThing(sim, { op: 'add', thing }).error).toBeNull();
  add({ kind: 'building', type: 'banditCamp', x: 36, y: 50, owner: 'bandits', name: 'lair' });
  add({ kind: 'troop', def: 'sword1', x: 38, y: 55, owner: 'bandits', guards: 'lair' });
  add({ kind: 'building', type: 'tower', x: 20, y: 20, owner: 0 });
  s = withTerrain(s, sim);
  return { scenario: s, sim };
}

describe('brushes for big maps', () => {
  it('river: water in the bed, a gentle bank without rocks; shore flattens a cliff at the water', () => {
    const sim = editorSim(emptyMap({ size: 64 }));
    applyEdit(sim, { tool: 'raise', x: 32, y: 32, r: 8, strength: 400 });
    line(sim, 'river', 32, 10, 54, { r: 1 });
    for (let y = 12; y < 52; y++) { expect(flag(sim, 32, y, WATER)).toBe(true); for (const dx of [-3, 3]) expect(flag(sim, 32 + dx, y, WATER | CLIFF)).toBe(false); }
    const b = editorSim(emptyMap({ size: 64 }));
    applyEdit(b, { tool: 'raise', x: 32, y: 32, r: 6, strength: 400 });
    applyEdit(b, { tool: 'raise', x: 32, y: 32, r: 6, strength: 400 });
    applyEdit(b, { tool: 'water', x: 32, y: 32, r: 2 });
    const rocks = () => { let n = 0; for (let y = 27; y < 38; y++) for (let x = 27; x < 38; x++) if (flag(b, x, y, CLIFF)) n++; return n; };
    expect(rocks()).toBeGreaterThan(0);
    applyEdit(b, { tool: 'shore', x: 32, y: 32, r: 7 });
    applyEdit(b, { tool: 'shore', x: 32, y: 32, r: 7 });
    let steep = 0;
    for (let y = 29; y < 36; y++) for (let x = 29; x < 36; x++) if (flag(b, x, y, CLIFF)) steep++;
    expect(steep).toBe(0);
  });

  it('ridge blocks, repeating it does not raise it; a ramp leads over it and refuses too steep a way', () => {
    const sim = editorSim(emptyMap({ size: 64 }));
    const base = sim.map.heights[sim.map.idx(32, 20)];
    line(sim, 'ridge', 32, 0, 63, { r: 2, strength: 60, base });
    const label = (x, y) => sim.map.regionAt(sim.map.idx(x, y));
    expect(label(20, 32)).not.toBe(label(44, 32));
    const h = sim.map.heights.slice();
    line(sim, 'ridge', 32, 0, 63, { r: 2, strength: 60, base });
    expect(sim.map.heights).toEqual(h);
    expect(applyEdit(sim, { tool: 'ramp', x: 30, y: 32, x2: 32, y2: 32 })).toMatchObject({ changed: false, error: 'editor.err.rampSteep' });
    expect(applyEdit(sim, { tool: 'ramp', x: 24, y: 32, x2: 40, y2: 32, r: 1 }).changed).toBe(true);
    expect(label(20, 32)).toBe(label(44, 32));
  });

  it('bridge site: shortest crossing at the river, none on land or over a lake; it goes when the river goes', () => {
    const sim = editorSim(emptyMap({ size: 64 }));
    line(sim, 'river', 32, 0, 63, { r: 1 });
    applyEdit(sim, { tool: 'water', x: 32, y: 50, r: 8 });
    expect(applyEdit(sim, { tool: 'bridge', x: 12, y: 40 })).toMatchObject({ changed: false, error: 'editor.err.bridge' });
    expect(applyEdit(sim, { tool: 'bridge', x: 32, y: 50 }).changed).toBe(false);
    expect(applyEdit(sim, { tool: 'bridge', x: 32, y: 24 }).changed).toBe(true);
    expect(sim.bridgeSites).toHaveLength(1);
    expect(bridgeSiteOk(sim.map, sim.bridgeSites[0])).toBe(true);
    expect(applyEdit(sim, { tool: 'bridge', x: 32, y: 25 }).error).toBe('err.spotTaken');
    const again = editorSim(withTerrain(emptyMap({ size: 64 }), sim));
    expect(again.bridgeSites).toEqual(sim.bridgeSites);
    const s = sim.bridgeSites[0];
    expect(applyThing(sim, { op: 'add', thing: { kind: 'building', type: 'bridge', x: s.x, y: s.y, owner: 0 } }).error).toBeNull();
    expect(flag(sim, s.x, s.y, BRIDGE)).toBe(true);
    applyThing(sim, { op: 'remove', target: { type: 'thing', i: 0 } });
    expect(flag(sim, s.x, s.y, BRIDGE)).toBe(false);
    applyEdit(sim, { tool: 'land', x: 32, y: 24, r: 4 });
    expect(sim.bridgeSites).toHaveLength(0);
  });
});

describe('copy and paste', () => {
  it('an area with everything on it lands elsewhere, turned areas come back after four quarters', () => {
    const { sim } = builtMap();
    const a = readArea(sim, { x: 30, y: 46, w: 14, h: 12 });
    expect(a.things).toHaveLength(2);
    let q = a;
    for (let i = 0; i < 4; i++) q = turnArea(q, 'quarter');
    expect(q).toEqual(a);
    expect(turnArea(turnArea(a, 'x'), 'x')).toEqual(a);
    const r = pasteArea(sim, turnArea(a, 'x'), 60, 14);
    expect(r).toMatchObject({ changed: true, skipped: 0 });
    expect(sim.things.filter((t) => t.type === 'banditCamp').map((t) => t.name)).toEqual(['lair', 'lair_2']);
    expect(sim.things.at(-1)).toMatchObject({ kind: 'troop', guards: 'lair_2' });
    expect(sim.thingIds.every((id) => sim.entities.has(id))).toBe(true);
  });

  it('castles stay, the river is copied with its bridge site', () => {
    const { sim } = builtMap();
    const s = sim.starts[0], n = [...sim.entities.values()].filter((e) => e.type === 'headquarters').length;
    pasteArea(sim, readArea(sim, { x: 40, y: 40, w: 16, h: 16 }), s.x - 8, s.y - 8);
    expect([...sim.entities.values()].filter((e) => e.type === 'headquarters')).toHaveLength(n);
    const { sim: b } = builtMap();
    const r = pasteArea(b, turnArea(readArea(b, { x: 40, y: 40, w: 16, h: 16 }), 'quarter'), 66, 34);
    expect(r.changed).toBe(true);
    expect(b.bridgeSites).toHaveLength(2);
    expect(b.bridgeSites[1].h).toBeGreaterThan(b.bridgeSites[1].w);
  });
});

describe('fair maps', () => {
  for (const how of ['x', 'y', 'half']) it(`${how}: both halves match and the map plays`, () => {
    const { scenario } = builtMap();
    const { scenario: s } = mirrorMap(scenario, how);
    expect(validateScenario(s)).toEqual([]);
    expect(s.world.terrain.starts).toHaveLength(2);
    const sim = editorSim(s), m = sim.map, W = m.width, H = m.height;
    const other = (x, y) => (how === 'x' ? [W - 1 - x, y] : how === 'y' ? [x, H - 1 - y] : [W - 1 - x, H - 1 - y]);
    let diff = 0;
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const [a, b] = other(x, y); if (m.heights[m.idx(x, y)] !== m.heights[m.idx(a, b)]) diff++; }
    // a building levels its ground, a castle at the edge of its area may differ by a hair
    expect(diff).toBeLessThan(60);
    // the crossing on the middle line stays one
    expect(sim.bridgeSites.length).toBeGreaterThan(0);
    expect(checkMap(sim, { free: true }).filter((p) => p.level === 'error')).toEqual([]);
    const sums = checkMap(sim, { free: true }).filter((p) => p.code.startsWith('uneven'));
    expect(sums).toEqual([]);
    expect(sim.thingIds.every((id) => sim.entities.has(id))).toBe(true);
    expect(sim.things.filter((t) => t.type === 'tower').map((t) => t.owner).sort()).toEqual([0, 1]);
  });

  it('quarter turn makes four players out of one corner; it needs a square and a start in the kept part', () => {
    const { scenario } = builtMap();
    const { scenario: s } = mirrorMap(scenario, 'quarter');
    expect(s.players.filter((p) => p.kind !== 'bandits')).toHaveLength(4);
    expect(s.world.terrain.starts).toHaveLength(4);
    const sim = editorSim(s);
    expect([...sim.entities.values()].filter((e) => e.type === 'headquarters')).toHaveLength(4);
    expect(checkMap(sim, { free: true }).filter((p) => p.code.startsWith('uneven'))).toEqual([]);
    const lone = dropPlayer(scenario, 0);
    expect(mirrorMap(lone, 'x').error).toBe('editor.err.noStartHalf');
  });

  it('a random map mirrors too', () => {
    const r = randomMap({ size: 64, players: 2, seed: 5 }), s0 = withTerrain(r, editorSim(r));
    const { scenario: s, error } = mirrorMap(s0, 'half');
    expect(error).toBeUndefined();
    expect(mapProblem(s)).toBeNull();
    const sim = new Sim(ownMapOptions(s, { players: 2, heroes: ['nelia', 'taran'] }));
    sim.run(50);
    expect(sim.winner).toBeNull();
  });
});

describe('starts and players', () => {
  it('a start moves with its village centre, a new player gets room, a removed one takes his things along', () => {
    const { scenario, sim } = builtMap();
    const moved = moveStart(scenario, sim, 0, 20, 60);
    expect(moved.error).toBeUndefined();
    const a = editorSim(moved.scenario);
    expect([...a.entities.values()].find((e) => e.type === 'headquarters' && e.owner === 0)).toMatchObject({ x: 18, y: 58 });
    expect([...a.entities.values()].some((e) => e.type === 'villageCenter' && e.owner === 0)).toBe(true);
    expect(moveStart(scenario, sim, 0, 48, 20).error).toBe('err.notFree');
    const more = addStart(scenario, sim, { kind: 'ai', hero: 'taran', hq: true });
    expect(more.error).toBeUndefined();
    const b = editorSim(more.scenario);
    expect(b.editor.real).toBe(3);
    expect([...b.entities.values()].filter((e) => e.type === 'villageCenter')).toHaveLength(3);
    const less = dropPlayer(more.scenario, 0);
    expect(less.world.terrain.starts).toHaveLength(2);
    expect(less.world.things.some((t) => t.type === 'tower')).toBe(false);
  });
});

describe('map check', () => {
  it('finds nothing on a sound map', () => {
    const { scenario, sim } = builtMap();
    // only hints: one bridge between the castles and a bare meadow
    expect([...new Set(codes(sim))].sort()).toEqual(['fewTrees', 'onlyBridge']);
    for (const [x, y] of [[8, 40], [16, 40], [24, 40], [32, 40]]) { applyEdit(sim, { tool: 'forest', x, y, r: 3, strength: 400, seed: x }); applyEdit(sim, { tool: 'forest', x: 95 - x, y: 95 - y, r: 3, strength: 400, seed: x }); }
    expect(codes(sim)).not.toContain('fewTrees');
    expect(codes(sim)).toContain('onlyBridge');
    expect(new Set(codes(editorSim(emptyMap({ size: 64, players: 4 }))))).toEqual(new Set(['fewTrees']));
    void scenario;
  });

  it('no building land, starts cut off, lost sites, uneven deposits, blocked door', () => {
    const { sim } = builtMap(), s = sim.starts[0];
    // the bridge site goes: cut off
    applyThing(sim, { op: 'remove', target: { type: 'bridge', x: sim.bridgeSites[0].x, y: sim.bridgeSites[0].y } });
    expect(codes(sim)).toContain('cutOff');
    // iron on an island
    applyEdit(sim, { tool: 'water', x: 70, y: 20, r: 9 });
    applyEdit(sim, { tool: 'land', x: 70, y: 20, r: 3 });
    expect(applyEdit(sim, { tool: 'shaft', x: 70, y: 20, res: 'iron' }).changed).toBe(true);
    const lost = checkMap(sim).find((p) => p.code === 'shaftLost');
    expect(lost).toMatchObject({ x: 70, y: 20, params: { res: 'iron' } });
    for (let i = 0; i < 6; i++) applyEdit(sim, { tool: 'pile', x: 26, y: 14 + i, res: 'clay', amount: 4000 });
    expect(checkMap(sim).find((p) => p.code === 'uneven')).toMatchObject({ params: { res: 'clay', a: 1, b: 2 } });
    // a tower in front of a farm's door
    const add = (t) => { const r = applyThing(sim, { op: 'add', thing: t }); expect(r.error).toBeNull(); };
    add({ kind: 'building', type: 'residence', x: 24, y: 42, owner: 0 });
    let blocked = false;
    for (let x = 22; x <= 28 && !blocked; x++) for (let y = 40; y <= 46 && !blocked; y++) {
      const t = { kind: 'building', type: 'fountain', x, y, owner: 0 };
      if (checkThing(sim, t)) continue;
      add(t);
      blocked = codes(sim).includes('door');
      if (!blocked) applyThing(sim, { op: 'remove', target: { type: 'thing', i: sim.things.length - 1 } });
    }
    expect(blocked).toBe(true);
    // water all around the first castle
    for (let y = -14; y <= 14; y += 2) for (let x = -14; x <= 14; x += 2) if (Math.max(Math.abs(x), Math.abs(y)) > 5) applyEdit(sim, { tool: 'water', x: s.x + x, y: s.y + y, r: 2 });
    expect(checkMap(sim).find((p) => p.code === 'noLand')).toMatchObject({ params: { n: 1 }, level: 'error' });
  });

  it('works on every bundled random map', () => {
    for (const seed of [1, 7, 42]) { const r = randomMap({ size: 96, seed, players: 3 }); expect(checkMap(editorSim(r), { free: true }).filter((p) => p.level === 'error')).toEqual([]); }
  }, 30_000);
});

describe('free game on an own map', () => {
  const start = (s, players = 2) => { const sim = new Sim(ownMapOptions(s, { players, heroes: ['taran', 'malvor', 'nelia', 'orrin'], seed: 3, fog: true, tracks: 'off' })); for (let p = 1; p < players; p++) addAi(sim, p, 'easy'); return sim; };

  it('saved and opened again it is the same world (state hash), also after some time and after a save', () => {
    const { scenario } = builtMap(), again = withTerrain(json(scenario), editorSim(json(scenario)));
    expect(again).toEqual(json(scenario));
    const a = start(json(scenario)), b = start(json(again));
    expect(a.hash()).toBe(b.hash());
    a.run(300); b.run(300);
    expect(a.hash()).toBe(b.hash());
    const c = loadGame(json(saveGame(a)));
    a.run(100); c.run(100);
    expect(c.hash()).toBe(a.hash());
    expect(a.players.map((p) => !!p.neutral)).toEqual([false, false, true]);
    expect([...a.entities.values()].find((e) => e.kind === 'hero' && e.owner === 0).hero).toBe('taran');
  }, 30_000);

  it('fewer opponents than starts: the others and their things are not there', () => {
    const { scenario, sim } = builtMap();
    const three = addStart(scenario, sim, { kind: 'ai', hero: 'taran', hq: true }).scenario;
    three.world.things.push({ kind: 'building', type: 'tower', x: three.world.terrain.starts[2].x, y: three.world.terrain.starts[2].y + 6, owner: 2 });
    expect(mapSeats(three)).toBe(3);
    const g = start(three, 2);
    expect(g.players).toHaveLength(3);
    expect([...g.entities.values()].filter((e) => e.type === 'headquarters')).toHaveLength(2);
    expect([...g.entities.values()].filter((e) => e.type === 'tower')).toHaveLength(1);
  });

  it('it can be won: the last castle standing decides, bandits do not count', () => {
    const g = start(builtMap().scenario);
    const hq = [...g.entities.values()].find((e) => e.type === 'headquarters' && e.owner === 1);
    g.removeEntity(hq);
    g.checkDefeat(1);
    expect(g.winner).toBe(g.players[0].team);
  });

  it('a computer opponent behind a river builds the bridge that leads to the others', () => {
    const g = start(builtMap().scenario);
    addAi(g, 1, 'normal');
    const me = g.players[1], hq = g.findBuilding(1, 'headquarters');
    for (const t of ['construction', 'conscription', 'mathematics', BUILDINGS.barracks.requires]) me.techs.add(t);
    for (const r of Object.keys(me.stock)) me.stock[r] = 6000;
    const at = g.findPlacement(1, 'barracks', hq.x, hq.y + 8);
    g.createBuilding(1, 'barracks', at.x, at.y, true);
    g.run(600);
    expect([...g.entities.values()].filter((e) => e.type === 'bridge').map((e) => e.owner)).toEqual([1]);
  });

  it('broken map files are recognised', () => {
    const { scenario } = builtMap();
    expect(mapProblem(scenario)).toBeNull();
    const s = json(scenario);
    s.world.terrain.heights = '%%%';
    expect(mapProblem(s)).toMatch(/broken/);
    s.world.terrain.heights = scenario.world.terrain.flags;
    expect(mapProblem(s)).toMatch(/broken|wrong size/);
    expect(mapProblem(dropPlayer(scenario, 1))).toBe('editor.err.noSeats');
    expect(terrainOf(editorSim(scenario)).leveled).toBe(true);
  });
});
