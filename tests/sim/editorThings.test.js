// World editor: buildings and figures as data of the map – place, select, move, change, remove, save and find by name.

import { describe, it, expect } from 'vitest';
import { applyEdit, editorSim, withTerrain } from '../../src/sim/editor/edit.js';
import { applyThing, buildingAt, checkThing, dropThings, loadThings, pickTarget, targetRect } from '../../src/sim/editor/things.js';
import { emptyScenario, validateScenario } from '../../src/sim/scripting/scenario.js';
import { createScenarioSim } from '../../src/sim/missions/runtime.js';
import { loadGame, saveGame } from '../../src/sim/serialize.js';
import { Sim } from '../../src/sim/sim.js';
import { validateThings } from '../../src/sim/things.js';
import { BUILDINGS } from '../../src/sim/data/buildings.js';

const json = (v) => JSON.parse(JSON.stringify(v));
function scenario(o = {}) {
  const s = emptyScenario({ size: 48 });
  s.players = [{ kind: 'human', hero: 'nelia', hq: true }, { kind: 'ai', hero: 'malvor', hq: true, difficulty: 'easy' }, { kind: 'bandits' }];
  s.sections = [{ id: 'mission', level: 'mission', code: o.code ?? '' }];
  return s;
}
const add = (sim, thing) => { const r = applyThing(sim, { op: 'add', thing }); expect(r.error).toBeNull(); return r.target; };
const kinds = (sim, kind) => [...sim.entities.values()].filter((e) => e.kind === kind);

describe('things: placing', () => {
  it('the rules of the simulation decide: water, slope, occupied ground and sites', () => {
    const sim = editorSim(scenario());
    applyEdit(sim, { tool: 'water', x: 30, y: 10, r: 3 });
    expect(checkThing(sim, { kind: 'building', type: 'residence', x: 29, y: 9, owner: 0 })).toBe('err.notFree');
    expect(checkThing(sim, { kind: 'serf', x: 30, y: 10, owner: 0 })).toBe('err.notFree');
    expect(checkThing(sim, { kind: 'building', type: 'residence', x: sim.starts[0].x, y: sim.starts[0].y, owner: 0 })).toBe('err.notFree');
    expect(checkThing(sim, { kind: 'building', type: 'clayMine', x: 20, y: 20, owner: 0 })).toBe('err.shaftOnly');
    expect(checkThing(sim, { kind: 'building', type: 'villageCenter', x: 20, y: 20, owner: 0 })).toBe('err.settlementOnly');
    applyEdit(sim, { tool: 'raise', x: 20, y: 30, r: 3, strength: 400 });
    applyEdit(sim, { tool: 'raise', x: 20, y: 30, r: 3, strength: 400 });
    expect(checkThing(sim, { kind: 'building', type: 'residence', x: 20, y: 30, owner: 0 })).toBe('err.tooSteep');
    const n = sim.entities.size, r = applyThing(sim, { op: 'add', thing: { kind: 'building', type: 'residence', x: 29, y: 9, owner: 0 } });
    expect(r).toMatchObject({ changed: false, error: 'err.notFree' });
    expect(sim.entities.size).toBe(n);
  });

  it('mines and village centres snap to their site', () => {
    const sim = editorSim(scenario());
    applyEdit(sim, { tool: 'shaft', x: 24, y: 24, res: 'clay' });
    applyEdit(sim, { tool: 'spot', x: 34, y: 24 });
    const mine = buildingAt(sim, 'clayMine', 26, 25), vc = buildingAt(sim, 'villageCenter', 33, 23);
    expect(mine).toEqual({ x: 23, y: 23 });
    add(sim, { kind: 'building', type: 'clayMine', ...mine, owner: 0 });
    add(sim, { kind: 'building', type: 'villageCenter', ...vc, owner: 1, level: 2 });
    expect(kinds(sim, 'building').find((b) => b.type === 'villageCenter' && b.owner === 1)).toMatchObject({ level: 2, done: true, hp: BUILDINGS.villageCenter.levels[2].hp });
    expect(checkThing(sim, { kind: 'building', type: 'clayMine', ...mine, owner: 0 })).toBe('err.spotTaken');
  });

  it('building site, ruin, hero, serf, troop, bandits, talk figure', () => {
    const sim = editorSim(scenario());
    add(sim, { kind: 'building', type: 'farm', x: 20, y: 5, owner: 0, state: 'site' });
    add(sim, { kind: 'building', type: 'villageCenter', x: 25, y: 5, owner: 0, state: 'ruin' });
    const serfs = kinds(sim, 'unit').length;
    add(sim, { kind: 'serf', x: 20, y: 12, owner: 0 });
    add(sim, { kind: 'troop', def: 'bow2', soldiers: 3, x: 22, y: 12, owner: 1 });
    add(sim, { kind: 'troop', def: 'sword1', x: 24, y: 12, owner: 'bandits' });
    add(sim, { kind: 'npc', look: 'hero.orrin', x: 26, y: 12 });
    add(sim, { kind: 'hero', hero: 'orrin', x: 28, y: 12, owner: 0 });
    expect(kinds(sim, 'building').find((b) => b.type === 'farm').done).toBe(false);
    expect(kinds(sim, 'ruin')).toHaveLength(1);
    expect(kinds(sim, 'unit')).toHaveLength(serfs + 1);
    expect(kinds(sim, 'leader').map((l) => l.soldiers.length)).toEqual([3, 4]);
    expect(sim.things.find((t) => t.kind === 'npc').name).toBe('figure1');
    // Two figures never share a tile
    expect(checkThing(sim, { kind: 'serf', x: 26, y: 12, owner: 0 })).toBe('err.notFree');
    // The hero the player has anyway only moves – and goes home when the thing is removed
    const heroes = kinds(sim, 'hero').length;
    const t = add(sim, { kind: 'hero', hero: 'nelia', x: 30, y: 12, owner: 0 });
    expect(kinds(sim, 'hero')).toHaveLength(heroes);
    applyThing(sim, { op: 'remove', target: t });
    const nelia = kinds(sim, 'hero').find((h) => h.hero === 'nelia');
    expect(Math.trunc(nelia.px / 1000)).toBeLessThan(16);
  });
});

describe('things: select, move, change, remove', () => {
  it('a building moves with its footprint and may overlap its old place', () => {
    const sim = editorSim(scenario());
    const t = add(sim, { kind: 'building', type: 'barracks', x: 20, y: 20, owner: 0 });
    expect(pickTarget(sim, 22, 22)).toEqual(t);
    expect(targetRect(sim, t)).toEqual({ x: 20, y: 20, w: 4, h: 4 });
    expect(applyThing(sim, { op: 'move', target: t, x: 21, y: 20 }).error).toBeNull();
    expect(pickTarget(sim, 20, 20)).toBeNull();
    expect(pickTarget(sim, 24, 22)).toEqual(t);
    // invalid place: nothing changes
    const s = sim.starts[0];
    expect(applyThing(sim, { op: 'move', target: t, x: s.x, y: s.y }).error).toBe('err.notFree');
    expect(sim.things[0]).toMatchObject({ x: 21, y: 20 });
    expect(applyThing(sim, { op: 'change', target: t, patch: { level: 1, owner: 1, name: 'fort' } }).error).toBeNull();
    expect(kinds(sim, 'building').find((b) => b.type === 'barracks')).toMatchObject({ level: 1, owner: 1 });
    applyThing(sim, { op: 'remove', target: t });
    expect(pickTarget(sim, 22, 22)).toBeNull();
    expect(sim.map.rectFree(20, 20, 5, 4)).toBe(true);
  });

  it('trees, piles, shafts and settlement spots move and go', () => {
    const sim = editorSim(scenario());
    applyEdit(sim, { tool: 'tree', x: 20, y: 20 });
    applyEdit(sim, { tool: 'pile', x: 22, y: 20, res: 'iron', amount: 77 });
    applyEdit(sim, { tool: 'shaft', x: 30, y: 20, res: 'iron' });
    applyEdit(sim, { tool: 'spot', x: 30, y: 30 });
    let r = applyThing(sim, { op: 'move', target: pickTarget(sim, 20, 20), x: 21, y: 21 });
    expect(r.target).toEqual({ type: 'node', x: 21, y: 21 });
    r = applyThing(sim, { op: 'move', target: pickTarget(sim, 22, 20), x: 23, y: 20 });
    expect([...sim.entities.values()].find((e) => e.kind === 'pile')).toMatchObject({ x: 23, amount: 77, res: 'iron' });
    r = applyThing(sim, { op: 'move', target: pickTarget(sim, 30, 20), x: 31, y: 20 });
    expect(sim.shafts[0]).toMatchObject({ x: 31, y: 20 });
    r = applyThing(sim, { op: 'move', target: pickTarget(sim, 30, 30), x: 29, y: 30 });
    expect(r.error).toBeNull();
    applyThing(sim, { op: 'remove', target: r.target });
    expect(sim.spots).toHaveLength(0);
    expect(sim.map.rectFree(28, 27, 8, 8)).toBe(true);
    expect(pickTarget(sim, sim.starts[1].x, sim.starts[1].y)).toEqual({ type: 'start', p: 1 });
  });

  it('names are unique and valid; guards follow a renamed camp', () => {
    const sim = editorSim(scenario());
    const camp = add(sim, { kind: 'building', type: 'banditCamp', x: 20, y: 20, owner: 'bandits', name: 'lair' });
    const troop = add(sim, { kind: 'troop', def: 'spear1', x: 30, y: 30, owner: 'bandits', guards: 'lair' });
    expect(applyThing(sim, { op: 'change', target: troop, patch: { name: 'lair' } }).error).toBe('editor.err.nameTaken');
    expect(applyThing(sim, { op: 'change', target: troop, patch: { name: '1 x' } }).error).toBe('editor.err.name');
    applyThing(sim, { op: 'change', target: camp, patch: { name: 'den' } });
    expect(sim.things[1].guards).toBe('den');
  });

  it('undo: things can be dropped and loaded again without a trace', () => {
    const sim = editorSim(scenario());
    add(sim, { kind: 'building', type: 'tower', x: 20, y: 20, owner: 0 });
    add(sim, { kind: 'troop', def: 'sword1', x: 24, y: 24, owner: 1 });
    const list = json(sim.things), n = sim.entities.size, flags = sim.map.flags.slice();
    dropThings(sim);
    expect(sim.entities.size).toBe(n - 1 - 5);
    loadThings(sim, list);
    expect(sim.entities.size).toBe(n);
    expect(sim.map.flags).toEqual(flags);
  });
});

/** Map with everything on it, on the hills of a random map. */
function fullMap(code) {
  const s = scenario({ code });
  s.world = { base: 'generate', seed: 11, size: 96, fog: true, places: {} };
  const sim = editorSim(s);
  const free = (type) => { for (let y = 30; y < 80; y++) for (let x = 30; x < 80; x++) { const t = { kind: 'building', type, x, y, owner: 0 }; if (!checkThing(sim, t)) return { x, y }; } return null; };
  add(sim, { kind: 'building', type: 'banditCamp', ...free('banditCamp'), owner: 'bandits', name: 'lair' });
  const lair = sim.things[0];
  add(sim, { kind: 'building', type: 'university', ...free('university'), owner: 0, level: 1, name: 'school' });
  add(sim, { kind: 'building', type: 'chapel', ...free('chapel'), owner: 1, state: 'ruin' });
  add(sim, { kind: 'building', type: 'farm', ...free('farm'), owner: 1, state: 'site' });
  const spot = (n) => { for (let r = 2; r < 9; r++) for (let x = lair.x - r; x <= lair.x + r; x++) if (!checkThing(sim, { kind: 'serf', x, y: lair.y + r, owner: 0 }) && n-- <= 0) return { x, y: lair.y + r }; return null; };
  add(sim, { kind: 'troop', def: 'spear1', soldiers: 2, ...spot(0), owner: 'bandits' });
  add(sim, { kind: 'npc', look: 'serf', ...spot(1), name: 'elder', title: { de: 'Alte', en: 'Elder' } });
  add(sim, { kind: 'hero', hero: 'nelia', ...spot(2), owner: 0 });
  return { scenario: withTerrain(s, sim), sim };
}

describe('things: saved with the map', () => {
  it('saving and opening gives the same world (state hash), in the editor and in the game', () => {
    const { scenario: saved, sim } = fullMap('');
    expect(validateScenario(saved)).toEqual([]);
    const a = editorSim(json(saved)), again = withTerrain(json(saved), a), b = editorSim(json(again));
    expect(again).toEqual(saved);
    expect(b.hash()).toBe(a.hash());
    expect(a.map.heights).toEqual(sim.map.heights);
    expect(a.things).toEqual(sim.things);
    expect(a.bridgeSites).toEqual(sim.bridgeSites);
    const g = createScenarioSim(json(saved)), h = createScenarioSim(json(again));
    expect(g.hash()).toBe(h.hash());
    expect(g.map.heights).toEqual(sim.map.heights);
    expect(g.bridgeSites.length).toBeGreaterThan(0);
  });

  it('a mission script finds things by name, camps guard themselves, saves keep the names', () => {
    const { scenario: s } = fullMap([
      'print(thing("lair").owner == BANDITS, thing("school").level, place("lair").x)',
      '@on_talk("elder")', 'def talk():', '    say("elder", "Hi")',
      '@on_start', 'def go():', '    wait(1)', '    remove(thing("school"))', '    wait(1)', '    print(thing("school"))', '    thing("nope")',
    ].join('\n'));
    const sim = createScenarioSim(s), st = sim.mission.state;
    expect(st.camps).toHaveLength(1);
    expect(st.camps[0]).toMatchObject({ name: 'lair', guards: [expect.any(Number)] });
    expect([...sim.entities.values()].find((e) => e.npc === 'elder').talk).toBe(true);
    sim.run(5);
    const copy = loadGame(json(saveGame(sim)));
    expect(copy.hash()).toBe(sim.hash());
    for (const x of [sim, copy]) {
      x.run(40);
      const con = x.mission.script.state;
      expect(con.console.filter((c) => !c.err).map((c) => c.text)).toEqual([expect.stringMatching(/^True 1 \d+$/), 'None']);
      expect(JSON.stringify(con.errors)).toContain('thingUnknown');
    }
    expect(copy.hash()).toBe(sim.hash());
  });

  it('a game without a mission places them too: bandits and villages get their slots', () => {
    const { scenario: s } = fullMap('');
    const sim = new Sim({ seed: 1, players: 2, world: s.world });
    expect(sim.players).toHaveLength(3);
    expect(sim.players[2]).toMatchObject({ neutral: true, team: 99 });
    expect(kinds(sim, 'building').some((b) => b.type === 'banditCamp' && b.owner === 2)).toBe(true);
    expect(kinds(sim, 'npc')).toHaveLength(1);
    sim.run(100);
    const copy = loadGame(json(saveGame(sim)));
    sim.run(50); copy.run(50);
    expect(copy.hash()).toBe(sim.hash());
  });

  it('a world adopted from a simulation keeps buildings, troops, camps, figures and names', () => {
    const { scenario: s } = fullMap('');
    const game = createScenarioSim(s), baked = withTerrain(s, game);
    expect(baked.world.startLayout).toBe('things');
    const again = createScenarioSim(json(baked));
    const list = (x) => [...x.entities.values()].map((e) => [e.kind, e.type ?? e.def ?? e.hero ?? e.npc ?? '', e.owner ?? -1, e.level ?? 0, e.x ?? Math.trunc(e.px / 1000), e.y ?? Math.trunc(e.py / 1000)].join()).sort();
    expect(list(again)).toEqual(list(game));
    expect(again.mission.state.camps[0]).toMatchObject({ name: 'lair', x: game.mission.state.camps[0].x });
    expect(again.map.heights).toEqual(game.map.heights);
    expect(withTerrain(json(baked), editorSim(json(baked)))).toEqual(json(baked));
  });

  it('broken lists from files are refused', () => {
    expect(validateThings([{ kind: 'x', x: 1, y: 1 }])).toHaveLength(1);
    expect(validateThings([{ kind: 'building', type: 'constructor', x: 1, y: 1, owner: 0 }])).toHaveLength(1);
    expect(validateThings([{ kind: 'serf', x: 1.5, y: 1, owner: 0 }, { kind: 'serf', x: 1, y: 1 }])).toHaveLength(2);
    expect(validateThings([{ kind: 'serf', x: 1, y: 1, owner: 0, name: 'a' }, { kind: 'serf', x: 2, y: 1, owner: 0, name: 'a' }])).toHaveLength(1);
    expect(validateThings([{ kind: 'npc', x: 1, y: 1, look: 'assets/../x.glb', name: 'a' }])).toHaveLength(1);
    expect(validateThings({})).toHaveLength(1);
  });
});
