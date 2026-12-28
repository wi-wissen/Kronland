// Campaign with the test bot (tests/sim/missionBot.js): every mission must be winnable on two maps within the
// time limit; a passive bot (economy only) must lose missions 5 and 6.
// The full matrix (4 maps, table) is delivered by `node scripts/campaign-matrix.js`.

import { describe, it, expect } from 'vitest';
import { playMission, TIME_LIMITS, gatherWood, ref, refIds, objective, until, py, stepWithEvent, takeOut, heroOf } from './missionBot.js';
import { meetOrrin } from './playthroughs.js';
import { getMission } from '../../src/sim/missions/registry.js';
import { createMissionSim } from '../../src/sim/missions/runtime.js';
import { WATER } from '../../src/sim/map.js';
import { Sim } from '../../src/sim/sim.js';
import { saveGame, loadGame } from '../../src/sim/serialize.js';

const CASES = ['c1', 'c2', 'c3', 'c4', 'c5', 'c6'].flatMap((id) => [[id, getMission(id).seed], [id, 7]]);

describe('Campaign: weather', () => {
  it('Malvor\'s winter: missions 1 to 3 do not switch to summer or rain on their own', () => {
    for (const id of ['c1', 'c2', 'c3']) {
      const cycle = getMission(id).weatherCycle;
      expect(cycle.every(([w]) => w === 'winter'), id).toBe(true);
    }
  });
});

describe('Campaign: setup and texts', () => {
  it('camps and troops never start on frozen water (except the gorge outpost in mission 3)', () => {
    for (const id of ['c1', 'c2', 'c4', 'c5', 'c6']) {
      for (const seed of [getMission(id).seed, 7]) {
        const sim = createMissionSim(id, { seed });
        const onIce = [...sim.entities.values()].filter((e) => ['leader', 'soldier', 'hero', 'npc'].includes(e.kind)
          && (sim.map.flags[sim.map.idx(Math.floor(e.px / 1000), Math.floor(e.py / 1000))] & WATER));
        expect(onIce.length, `${id}/${seed}`).toBe(0);
      }
    }
  });

  it('mission 1: Orrin answers, joins and walks to the lime tree, but only Nelia can trigger the find', () => {
    const sim = createMissionSim('c1');
    const { state } = sim.mission;
    sim.run(200);
    expect(state.messages.map((m) => m.speaker)).toEqual(['nelia', 'orrin']);
    meetOrrin(sim);
    expect(objective(sim, 'root').status).toBe('active');
    const market = state.messages.slice(2);
    expect(market.map((m) => m.speaker)).toEqual(Array(6).fill(['orrin', 'nelia']).flat());
    expect(market[0].text.de).toContain('Wagen');
    expect(market[2].text.de).toContain('Rad gebrochen');
    expect(market[5].text.de).toContain('Vater und ich sind geblieben');
    expect(market[7].text.de).toContain('Statthalters Malvor');
    expect(market[9].text.de).toContain('Vorräte kaufen');
    expect(market[11].text.de).toContain('alten Linde');
    for (const { text } of state.messages) {
      expect(text.de).not.toMatch(/Krone|Zacke|Steinbruch|Prinzessin/);
      expect(text.en).not.toMatch(/crown|shard|quarry|princess/i);
    }
    const last = state.seq;
    sim.run(900);
    expect(state.seq).toBe(last);
    const tree = ref(sim, 'oldRoot'), orrin = heroOf(sim, 'orrin');
    expect(Math.hypot(Math.floor(orrin.px / 1000) - tree.x, Math.floor(orrin.py / 1000) - tree.y)).toBeLessThanOrEqual(2);
    expect(objective(sim, 'root').status).toBe('active');
  });

  it('mission 1: Orrin and Nelia talk privately before the three newcomers call from the castle', () => {
    const sim = createMissionSim('c1');
    meetOrrin(sim);
    const r = ref(sim, 'oldRoot'), nelia = heroOf(sim, 'nelia');
    nelia.px = r.x * 1000 + 500; nelia.py = r.y * 1000 + 500; nelia.path = [];
    expect(until(sim, () => objective(sim, 'root').status === 'done', 50)).toBe(true);
    const serfs = () => [...sim.entities.values()].filter((e) => e.kind === 'unit' && e.owner === 0).length;
    expect(serfs()).toBe(0);
    expect(until(sim, () => serfs() === 3, 2000)).toBe(true);
    const arrival = sim.mission.state.messages.at(-1);
    expect(arrival.speaker).toBe('villager');
    expect(arrival.text.de).toContain('Burg');
    const castle = sim.findBuilding(0, 'headquarters');
    expect(arrival.look).toMatchObject({ x: castle.x + Math.floor(castle.w / 2), y: castle.y + Math.floor(castle.h / 2) });
    expect(until(sim, () => objective(sim, 'wood').status === 'active', 1000)).toBe(true);
    const messages = sim.mission.uiState(sim).messages;
    const find = messages.findIndex((m) => m.text.de.startsWith('Da ist es.'));
    expect(find).toBeGreaterThanOrEqual(0);
    const talk = messages.slice(find);
    const strangers = talk.findIndex((m) => m.seq === arrival.seq);
    expect(strangers).toBeGreaterThan(0);
    expect(talk.slice(0, strangers).every((m) => ['nelia', 'orrin'].includes(m.speaker))).toBe(true);
    expect(talk.slice(strangers).map((m) => m.speaker)).toEqual(['villager', 'nelia', 'villager', 'nelia']);
    expect(talk[strangers + 1].text.de).toContain('Linde');
    expect(talk.at(-1).text.de).toContain('Häuser');
    expect(talk.every((m) => m.dur > 0)).toBe(true);
    expect(talk.map((m) => m.text.de).join(' ')).not.toMatch(/Steinbruch|Prinzessin/);
  });

  it('mission 1: the quarry workers know the father before the bluff and question it afterwards', async () => {
    const { MissionBot } = await import('./missionBot.js');
    const sim = createMissionSim('c1');
    const bot = new MissionBot(sim, {});
    const lines = new Map();
    for (let i = 0; i < 20000 && !sim.mission.state.messages.some((m) => m.text.de === 'Fürs Erste, ja.'); i++) {
      bot.update();
      sim.step();
      for (const m of sim.mission.state.messages) lines.set(m.seq, m);
    }
    const dialogue = [...lines.values()].filter((m) => m.speaker);
    const at = (phrase) => dialogue.findIndex((m) => m.text.de.includes(phrase));
    expect(dialogue.some((m) => m.speaker === 'narrator')).toBe(false);
    const order = ['Statthalters Malvor', 'alten Linde', 'Zacke von König Edrians Krone', 'nach seiner Tochter',
      'Statthalter Malvor lässt', 'Was will Malvor', 'Anspruch auf den Thron', 'auf der Burg', 'Steinbruch',
      'seiner Tochter Nelia', 'Fuhrleute haben', 'verteidigen könnt', 'Drei Arbeiter', 'König Edrians Tochter',
      'Die Prinzessin?', 'Ihr habt doch selbst nach Eurem Vater gefragt', 'Gerücht stehen lassen', 'Fürs Erste, ja.'];
    let last = -1;
    for (const phrase of order) {
      expect(at(phrase), phrase).toBeGreaterThan(last);
      last = at(phrase);
    }
    expect(dialogue[at('Statthalters Malvor')].speaker).toBe('nelia');
    expect(dialogue[at('Statthalters Malvor')].text.en).toContain('Governor Malvor');
    expect(dialogue[at('Statthalter Malvor lässt')].speaker).toBe('orrin');
    expect(dialogue[at('seiner Tochter Nelia')].speaker).toBe('villager');
    expect(dialogue[at('König Edrians Tochter')].speaker).toBe('orrin');
    expect(dialogue[at('Ihr habt doch selbst')].speaker).toBe('villager');
    expect(refIds(sim, 'collectors')).toHaveLength(2);
  });

  it('mission 1: a late start on wood cannot bring the collectors before the promise, even without a ruins marker', () => {
    const sim = createMissionSim('c1');
    meetOrrin(sim);
    delete sim.mission.script.state.places.ruins;
    const r = ref(sim, 'oldRoot'), nelia = heroOf(sim, 'nelia');
    nelia.px = r.x * 1000 + 500; nelia.py = r.y * 1000 + 500; nelia.path = [];
    expect(until(sim, () => objective(sim, 'wood').status === 'active', 2000)).toBe(true);
    sim.tick = 15500; // past the 25-minute fallback for the attack
    gatherWood(sim);
    expect(until(sim, () => sim.mission.state.messages.at(-1)?.speaker === 'collector', 2000)).toBe(true);
    const messages = sim.mission.state.messages;
    expect(messages.at(-2).text.de).toContain('verteidigen könnt');
    // their leader stands in front of Nelia for the talk
    expect(sim.entities.has(sim.mission.state.npcs.collector.entity)).toBe(true);
    expect(objective(sim, 'farms').status).toBe('hidden');
  });

  it('the guard at the weatherworks speaks with the collector\'s voice and portrait', async () => {
    const { speakerVoice } = await import('../../src/audio/voiceLines.js');
    const { speakerPortrait } = await import('../../src/ui/icons/index.js');
    expect(speakerVoice('guard')).toBe('collector');
    expect(speakerPortrait('guard')).toBe('portraits/sp-collector.webp');
  });

  it('mission 2: the debrief follows the path taken (bought or stormed)', () => {
    const debrief = (storm) => {
      const sim = createMissionSim('c2');
      // storming: the camp guards are gone – the script picks the ending "stormed"
      if (storm) takeOut(sim, refIds(sim, 'robber_guards'));
      sim.run(5);
      for (const o of sim.mission.state.objectives) if (sim.mission.objectiveDef(o.id).primary) o.status = 'done';
      until(sim, () => sim.mission.state.result, 1000);
      return sim.mission.uiState(sim).result.debrief.de;
    };
    expect(debrief(false)).toMatch(/Räuberhauptmann hat/);
    expect(debrief(true)).toMatch(/Spur der Brennholzwagen/);
  });
});

describe('Campaign: step-by-step unlocks and pointers', () => {
  const hq = (sim) => sim.findBuilding(0, 'headquarters');

  it('mission 1: only the basics can be built, the rest is "not available in this mission"; only clay shafts', () => {
    const sim = createMissionSim('c1');
    const h = hq(sim);
    expect(sim.checkPlacement(0, 'storehouse', h.x, h.y)).toBe('err.notInMission');
    expect(sim.checkPlacement(0, 'barracks', h.x, h.y)).toBe('err.notInMission');
    expect(sim.findPlacement(0, 'residence', h.x, h.y, 20)).not.toBeNull();
    expect(new Set(sim.shafts.map((s) => s.res))).toEqual(new Set(['clay']));
    // Command is rejected as well
    const p = sim.findPlacement(0, 'residence', h.x, h.y, 20);
    const ev = sim.step([{ player: 0, type: 'placeBuilding', building: 'storehouse', x: p.x, y: p.y, units: [] }]);
    expect(ev.find((e) => e.type === 'rejected')?.reason).toBe('err.notInMission');
  });

  it('mission 2: the barracks unlocks with the first trade and stays unlocked after loading', () => {
    const sim = createMissionSim('c2');
    const h = hq(sim);
    expect(sim.checkPlacement(0, 'barracks', h.x, h.y)).toBe('err.notInMission');
    expect(new Set(sim.shafts.map((s) => s.res))).toEqual(new Set(['clay', 'stone']));
    const before = sim.hash();
    stepWithEvent(sim, { type: 'tradeDone', give: 'wood', take: 'gold', amount: 100 });
    expect(sim.mission.state.available.buildings).toContain('barracks');
    expect(sim.mission.state.tributes.buyShard).toBe('open');
    expect(sim.hash()).not.toBe(before);
    const loaded = loadGame(saveGame(sim));
    expect(loaded.mission.locked(0, 'buildings', 'barracks')).toBe(false);
    expect(loaded.mission.locked(0, 'buildings', 'smithy')).toBe(true);
    expect(loaded.hash()).toBe(sim.hash());
  });

  it('mission 2: no raids and no offer before the milestone (first trade)', () => {
    const sim = createMissionSim('c2');
    const bandits = () => [...sim.entities.values()].filter((e) => e.kind === 'leader' && e.owner === sim.mission.state.bandits).length;
    const guards = bandits();
    for (let i = 0; i < 20 * 60 * 10; i++) sim.step();
    expect(py(sim, 'offered_at')).toBeNull();
    expect(bandits()).toBe(guards);
    expect(sim.mission.state.tributes.buyShard).toBeUndefined();
  });

  it('research outside the mission list is locked (mission 4: only "Standing Army")', () => {
    const sim = createMissionSim('c4');
    const uni = sim.createBuilding(0, 'university', hq(sim).x + 8, hq(sim).y + 8, true);
    sim.players[0].stock.gold = 5000;
    expect(sim.checkResearch(0, uni, 'gears')).toBe('err.notInMission');
    expect(sim.checkResearch(0, uni, 'standingArmy')).not.toBe('err.notInMission');
  });

  it('free play and the AI are not restricted', () => {
    const sim = new Sim({ seed: 3, players: 2 });
    expect(sim.mission).toBeNull();
    const c6 = createMissionSim('c6');
    expect(c6.mission.state.available).toBeNull();
    const c1 = createMissionSim('c1');
    expect(c1.mission.locked(1, 'buildings', 'barracks')).toBe(false);
  });

  it('objective pointer: the clay pit is pointed at until it is placed', () => {
    const sim = createMissionSim('c1');
    const st = sim.mission.state;
    st.objectives.find((o) => o.id === 'workers').status = 'active';
    const hint = () => sim.mission.uiState(sim).objectives.find((o) => o.id === 'workers').hint;
    sim.step();
    expect(hint().ui).toEqual(['build-clayMine', 'quick-all']);
    expect(hint().area).toBeTruthy();
    const s = sim.shafts.find((q) => q.res === 'clay');
    sim.createBuilding(0, 'clayMine', s.x, s.y, false);
    // checked in the next tick (hint(…, ui_until=…) in the mission program); then for good
    sim.step();
    expect(hint().ui).toBeUndefined();
    expect(hint().area).toBeTruthy();
    expect(st.objectives.find((o) => o.id === 'workers').uiOff).toBe(true);
  });
});

describe('Campaign with bot', () => {
  it.each(CASES)('%s is winnable on map %i within the time limit', (id, seed) => {
    const { report } = playMission(id, seed);
    expect(report.warnings).toEqual([]);
    expect(report.won, `${id}/${seed}: ${report.reason} after ${report.minutes} min`).toBe(true);
    expect(report.minutes).toBeLessThanOrEqual(TIME_LIMITS[id]);
    // all main objectives fulfilled
    const def = getMission(id);
    for (const o of def.goals.filter((x) => x.primary)) expect(report.objectives[o.id]?.status, `${id}/${o.id}`).toBe('done');
  }, 120000);

  it('Mission 5: without deliveries and troops Morvale stays lost (the villages do not return)', () => {
    const { report } = playMission('c5', undefined, { passive: true, maxMinutes: 30 });
    expect(report.won).toBe(false);
    expect(report.objectives.regain?.status).not.toBe('done');
  }, 120000);

  it('Mission 5: who does nothing at all loses the farms of Moorbrook, no objective solves itself', () => {
    const { report } = playMission('c5', undefined, { idle: true, maxMinutes: 30 });
    expect(report.won).toBe(false);
    expect(report.reason).toBe('granaries');
    for (const [id, o] of Object.entries(report.objectives)) expect(o.status, id).not.toBe('done');
  }, 120000);

  it('Mission 6 is winnable without a single friend from the earlier missions', () => {
    const { report } = playMission('c6', undefined, { past: { c1: [], c2: [], c3: [], c4: [], c5: [] } });
    expect(report.won, `${report.reason} after ${report.minutes} min`).toBe(true);
    expect(report.minutes).toBeLessThanOrEqual(TIME_LIMITS.c6);
  }, 180000);

  it('Mission 6: without an army and without friends from earlier missions Malvor conquers the Ufersiedlung', () => {
    const { report } = playMission('c6', undefined, { passive: true, maxMinutes: 45, past: { c1: [], c2: [], c3: [], c4: [], c5: [] } });
    expect(report.won).toBe(false);
    expect(report.reason).toBe('hq');
  }, 180000);
});

describe('Mission 3: the escape from the thaw is not a coin toss', () => {
  // The interceptors used to cross the lake; heroes waiting safely on the bank walked towards them on their own,
  // back onto the ice, and the mission was lost with "ice" although the player had done everything right. A bot
  // that starts a few seconds late lost two of six games that way.
  it('the interceptors come from the land side and the bot wins whenever it starts', async () => {
    const { MissionBot } = await import('./missionBot.js');
    for (const delay of [0, 37, 100]) {
      const sim = createMissionSim('c3');
      for (let i = 0; i < delay; i++) sim.step();
      const bot = new MissionBot(sim, {});
      for (let i = 0; i < 12000 && !sim.mission.state.result; i++) { bot.update(); sim.step(); }
      expect(sim.mission.state.result, `start after ${delay} ticks`).toMatchObject({ won: true });
    }
    // The spawn spot of the interceptors is firm ground beyond the landing, seen from the island
    const sim = createMissionSim('c3');
    const places = sim.mission.script.state.places;
    const d2 = (a, b) => (a.x - b.x) ** 2 + (a.y - b.y) ** 2;
    expect(d2(places.ruinsArea, places.isle)).toBeGreaterThan(d2(places.landing, places.isle));
  });
});
