// World editor: adopting worlds built by code – buildings, figures, camps and deposits stay, for every bundled level.

import { describe, it, expect } from 'vitest';
import { bakeWorld, isWorldSection, levelAsMap } from '../../src/sim/editor/bake.js';
import { editorSim, withTerrain } from '../../src/sim/editor/edit.js';
import { LEVELS } from '../../src/sim/missions/levels/index.js';
import { createScenarioSim } from '../../src/sim/missions/runtime.js';
import { validateScenario } from '../../src/sim/scripting/scenario.js';
import { checkMap } from '../../src/sim/editor/check.js';
import { mapSeats, ownMapOptions } from '../../src/sim/ownMap.js';
import { Sim } from '../../src/sim/sim.js';

const json = (v) => JSON.parse(JSON.stringify(v));
/** What stands on the map: kind, type, owner, place. Workers come by themselves. */
const list = (sim) => [...sim.entities.values()].filter((e) => !['soldier', 'worker'].includes(e.kind))
  .map((e) => [e.kind, e.type ?? e.def ?? e.hero ?? e.npc ?? e.res ?? '', e.owner ?? -1, e.level ?? e.amount ?? 0, e.x ?? Math.trunc(e.px / 1000), e.y ?? Math.trunc(e.py / 1000), e.soldiers?.length ?? 0].join()).sort();

describe('adopting a world built by code', () => {
  it.each(LEVELS.map((l) => [l.id, l]))('%s', (_id, level) => {
    const onlyWorld = { ...json(level), sections: level.sections.map((s) => (isWorldSection(s) || !level.sections.some(isWorldSection) ? s : { ...s, code: '' })) };
    const before = createScenarioSim(onlyWorld), baked = bakeWorld(level);
    expect(validateScenario(baked)).toEqual([]);
    const after = createScenarioSim({ ...json(baked), sections: onlyWorld.sections.map((s) => ({ ...s, code: '' })) });
    expect(list(after)).toEqual(list(before));
    expect(after.map.heights).toEqual(before.map.heights);
    expect(after.spots).toHaveLength(before.spots.length);
    expect(after.bridgeSites).toEqual(before.bridgeSites);
    expect(after.players.slice(0, 2).map((p) => p.stock)).toEqual(before.players.slice(0, 2).map((p) => p.stock));
    const guards = (s) => s.mission.state.camps.map((c) => [c.x, c.y, c.r, c.guards.length]).sort();
    // A bandit camp with troops beside it guards itself, also where the code did not call camp()
    expect(guards(after)).toEqual(expect.arrayContaining(guards(before)));
    // Opened in the editor and saved again nothing changes
    expect(json(withTerrain(json(baked), editorSim(json(baked))))).toEqual(baked);
  }, 30_000);

  it('a campaign world becomes a map; with castles for both sides a free game starts on it', () => {
    let played = 0;
    for (const level of LEVELS.filter((l) => l.kind === 'campaign')) {
      const map = levelAsMap(level);
      expect(validateScenario(map)).toEqual([]);
      checkMap(editorSim(map), { free: true });
      const seats = mapSeats(map);
      if (seats < 2) continue;
      const sim = new Sim(ownMapOptions(map, { players: 2, heroes: ['orrin', 'malvor'] }));
      sim.run(20);
      expect(sim.winner).toBeNull();
      expect([...sim.entities.values()].filter((e) => e.kind === 'hero' && e.owner === 0).map((e) => e.hero)).toEqual(['orrin']);
      played++;
    }
    expect(played).toBeGreaterThan(0);
  }, 60_000);
});
