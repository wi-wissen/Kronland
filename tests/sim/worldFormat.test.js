// Old levels and saves must keep loading unchanged when the map format grows (world.things, bridges, levelled sites).
// The fixtures were written by the editor before these fields existed; the hashes come from that version. They change
// only when rules or start values change on purpose (then read the new value from the failing test).

import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import { createScenarioSim } from '../../src/sim/missions/runtime.js';
import { editorSim } from '../../src/sim/editor/edit.js';
import { loadGame, saveGame } from '../../src/sim/serialize.js';
import { validateScenario } from '../../src/sim/scripting/scenario.js';

const read = (name) => JSON.parse(readFileSync(new URL(`./fixtures/${name}.json`, import.meta.url), 'utf8'));

describe('world format', () => {
  it('a map saved before buildings and figures were part of it starts exactly as before', () => {
    const map = read('old-map');
    expect(map.world.things).toBeUndefined();
    expect(map.world.terrain.leveled).toBeUndefined();
    expect(validateScenario(map)).toEqual([]);
    expect(createScenarioSim(map, { tracks: 'fading' }).hash()).toBe(1974359266);
  });

  it('the editor opens it with the same terrain, occupancy and entities', () => {
    const a = editorSim(read('old-map')), b = createScenarioSim({ ...read('old-map'), sections: [] });
    const nature = (s) => [...s.entities.values()].filter((e) => e.kind === 'tree' || e.kind === 'pile').map((e) => [e.kind, e.x, e.y, e.amount]);
    expect(nature(a)).toEqual(nature(b));
    expect(a.map.heights).toEqual(b.map.heights);
    expect(a.map.flags).toEqual(b.map.flags);
  });

  it('an old save loads with the same state hash and runs on', () => {
    const sim = loadGame(read('old-save'));
    expect(sim.hash()).toBe(3716196027);
    const again = loadGame(JSON.parse(JSON.stringify(saveGame(sim))));
    sim.run(50); again.run(50);
    expect(again.hash()).toBe(sim.hash());
  });
});
