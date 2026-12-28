// The story moments that are played, not told: Taran's change of sides in mission 5, Orrin on the ice and Nelia's
// father in mission 6, and what the finale makes of the decisions in the earlier missions (remember / remembered).

import { describe, it, expect } from 'vitest';
import { until, py, ref, refIds, act, objective, heroOf, talkTo, takeOut, stepWithEvent, leaders, tileOf } from './missionBot.js';
import { createMissionSim } from '../../src/sim/missions/runtime.js';
import { saveGame, loadGame } from '../../src/sim/serialize.js';

const said = (sim, start) => sim.mission.state.messages.findIndex((m) => m.text.de.startsWith(start));
const put = (h, p, dx = 0) => { h.px = p.x * 1000 + 500 + dx; h.py = p.y * 1000 + 500; h.path = []; h.order = { type: 'idle' }; };
const NOBODY = { c1: [], c2: [], c3: [], c4: [], c5: [] };

describe('Mission 2: the carters’ lead', () => {
  it('Nelia wants the second shard to ransom her father after hearing the letter and the price', () => {
    const sim = createMissionSim('c2', { ai: false });
    stepWithEvent(sim, { type: 'tradeDone', give: 'wood', take: 'gold', amount: 100 });
    expect(until(sim, () => said(sim, 'Dann müssen wir mit ihm reden.') >= 0, 1300)).toBe(true);
    const letter = said(sim, 'Nelia aus Lindgrund.');
    const offer = said(sim, 'Und er bietet');
    expect(letter).toBeGreaterThan(-1);
    expect(offer).toBeGreaterThan(letter);
    expect(sim.mission.state.messages[offer + 1]).toMatchObject({
      speaker: 'nelia',
      text: { de: 'Dann müssen wir mit ihm reden. Wenn wir seine Zacke bekommen, könnten wir damit Vater freikaufen und unsere behalten.' },
    });
    expect(sim.mission.script.state.errors).toEqual([]);
  });

  it('the last guard falls on the tick of the purchase: one handover and the gold is returned', () => {
    const sim = createMissionSim('c2', { ai: false });
    stepWithEvent(sim, { type: 'tradeDone', give: 'wood', take: 'gold', amount: 100 });
    sim.players[0].stock.gold = 4000;
    takeOut(sim, refIds(sim, 'robber_guards'));
    act(sim, { type: 'mission', action: 'tribute', id: 'buyShard' });
    sim.run(3);
    expect(sim.players[0].stock.gold).toBe(4000);
    sim.run(1300);
    expect(said(sim, 'Genug!')).toBeGreaterThan(-1);
    expect(said(sim, 'Zwölfhundert')).toBe(-1);
    expect(sim.mission.state.deeds).not.toContain('bought');
    expect(sim.mission.script.state.errors).toEqual([]);
  });

  it.each(['buy', 'storm', 'both'])('survives an early acquisition of the shard (%s)', (route) => {
    const sim = createMissionSim('c2', { ai: false });
    if (route === 'storm') {
      takeOut(sim, refIds(sim, 'robber_guards'));
      sim.run(4);
    }
    stepWithEvent(sim, { type: 'tradeDone', give: 'wood', take: 'gold', amount: 100 });
    if (route !== 'storm') {
      sim.players[0].stock.gold = 2000;
      act(sim, { type: 'mission', action: 'tribute', id: 'buyShard' });
      if (route === 'both') takeOut(sim, refIds(sim, 'robber_guards'));
    }
    sim.run(1300);
    expect(py(sim, 'shard')).toBe(true);
    expect(said(sim, 'Ich habe mit den Fuhrleuten')).toBeGreaterThan(-1);
    expect(said(sim, 'Wohin?')).toBe(said(sim, 'Ich habe mit den Fuhrleuten') + 1);
    expect(said(sim, 'Und er bietet')).toBe(-1);
    expect(said(sim, 'Dann müssen wir mit ihm reden.')).toBe(-1);
    const letter = sim.mission.state.messages.find((m) => m.text.de.includes('Meine Eintreiber'));
    expect(letter.speaker).toBe('herald');
    expect(py(sim, 'trail_known')).toBe(true);
    const trail = sim.mission.state.messages.filter((m) => m.text.de.startsWith('Nach Hagenfurt.'));
    expect(trail.map((m) => m.speaker)).toEqual([route === 'buy' ? 'bandit' : 'robber']);
    expect(said(sim, 'Dann müssen wir nach Hagenfurt')).toBeGreaterThan(said(sim, 'Ich habe mit den Fuhrleuten'));
    expect(sim.mission.state.deeds.includes('stormedAfterPurchase')).toBe(route === 'both');
    expect(sim.mission.script.state.errors).toEqual([]);
  });
});

describe('Mission 3: scouting', () => {
  it.each([true, false])('only describes guards and a working machine while they are there (intact: %s)', (intact) => {
    const sim = createMissionSim('c3', { ai: false });
    if (!intact) takeOut(sim, [...refIds(sim, 'gate_guards'), ...refIds(sim, 'ford_guards'), ref(sim, 'works')]);
    for (const place of ['gate', 'gorge', 'valley']) {
      put(heroOf(sim, 'nelia'), ref(sim, place));
      expect(until(sim, () => py(sim, 'seen').includes(place), 30)).toBe(true);
    }
    sim.run(1100);
    const lines = sim.mission.state.messages.map((m) => m.text.de);
    for (const phrase of ['fünf Trupps', 'Zwei Trupps.', 'Brummen']) {
      expect(lines.some((line) => line.includes(phrase)), phrase).toBe(intact);
    }
    expect(sim.mission.script.state.errors).toEqual([]);
  });
});

describe('Mission 4: news of the woodcutter', () => {
  it('Taran retreats once even when the guards fall before him', () => {
    const sim = createMissionSim('c4', { ai: false });
    takeOut(sim, refIds(sim, 'siege_guards'));
    sim.run(1000);
    expect(py(sim, 'taran_gone')).toBe(true);
    expect(sim.mission.state.messages.filter((m) => m.text.de === 'Rückzug!')).toHaveLength(1);
    expect(sim.mission.script.state.errors).toEqual([]);
  });

  it.each([true, false])('the news reaches Nelia exactly once (visited roadblock: %s)', (visit) => {
    const sim = createMissionSim('c4', { ai: false });
    const nelia = heroOf(sim, 'nelia');
    if (visit) {
      put(nelia, ref(sim, 'siegeA'));
      expect(until(sim, () => py(sim, 'met_taran'), 30)).toBe(true);
      put(nelia, ref(sim, 'town'));
      expect(until(sim, () => said(sim, 'Wie komme ich zum Schloss') >= 0, 900)).toBe(true);
      const question = said(sim, 'Seid Ihr Hauptmann Taran?');
      expect(question).toBeGreaterThanOrEqual(0);
      expect(said(sim, 'Als ich ihn zum Schloss')).toBe(question + 1);
    }
    const taran = sim.entities.get(py(sim, 'taran_foe'));
    taran.hp = 0; taran.down = true;
    sim.run(2);
    takeOut(sim, refIds(sim, 'siege_guards'));
    expect(until(sim, () => said(sim, 'Die Straße ist frei!') >= 0, 1000)).toBe(true);
    expect(said(sim, 'Wo ist der Holzfäller') >= 0).toBe(!visit);
    expect(sim.mission.state.messages.filter((m) => /Als ich ihn zum Schloss brachte|Der Hauptmann hat ihn zum Schloss gebracht/.test(m.text.de))).toHaveLength(1);
    expect(sim.mission.script.state.errors).toEqual([]);
  });
});

describe('Mission 5: Taran changes sides', () => {
  /** Up to Taran in front of the camp; keeps every line, the state only holds the latest ones. */
  const toTheGate = () => {
    const sim = createMissionSim('c5');
    const lines = [], seen = new Set();
    const note = () => { for (const m of sim.mission.state.messages) if (!seen.has(m.seq)) { seen.add(m.seq); lines.push(`${m.speaker}: ${m.text.de}`); } };
    let foeAtNo = null;
    until(sim, () => {
      note();
      if (foeAtNo === null && lines.at(-1) === 'taran: Nein.') foeAtNo = [...sim.entities.values()].some((e) => e.kind === 'hero' && e.hero === 'taran' && e.owner === sim.mission.state.bandits);
      return objective(sim, 'taran').status === 'active';
    }, 6000);
    return { sim, lines, foeAtNo };
  };

  it('says no while he is still Malvor\'s captain, leaves, and is ours only after Nelia has talked to him', () => {
    const { sim, lines, foeAtNo } = toTheGate();
    const st = sim.mission.state;
    expect(foeAtNo).toBe(true);
    const at = (s) => lines.findIndex((l) => l.startsWith(s));
    expect(at('herald: Hauptmann Taran!')).toBeLessThan(at('taran: Nein.'));
    expect(at('taran: Nein.')).toBeLessThan(at('orrin: Nelia? Taran steht'));
    // he stands at the camp, but fights for nobody; Moorbrook is under attack
    expect(st.npcs.deserter.state).toBe('open');
    expect([...sim.entities.values()].some((e) => e.kind === 'hero' && e.hero === 'taran')).toBe(false);
    expect(refIds(sim, 'loyalists').length).toBe(3);
    expect(objective(sim, 'granaries').status).toBe('active');
    expect(objective(sim, 'drive').status).toBe('active');
    const n = sim.entities.get(st.npcs.deserter.entity), orrin = heroOf(sim, 'orrin'), nelia = heroOf(sim, 'nelia');
    // Orrin is the wrong one
    put(orrin, tileOf(n), 900);
    talkTo(sim, [orrin.id], 'deserter');
    until(sim, () => st.messages.some((m) => m.text.de === 'Ich muss mit Nelia sprechen.'), 300);
    expect(heroOf(sim, 'taran')).toBeUndefined();
    const before = leaders(sim).length;
    put(nelia, tileOf(n), -900);
    talkTo(sim, [nelia.id], 'deserter');
    until(sim, () => heroOf(sim, 'taran'), 800);
    expect(heroOf(sim, 'taran').owner).toBe(0);
    expect(leaders(sim).length).toBe(before + 2);
    sim.run(2);
    expect(objective(sim, 'taran').status).toBe('done');
  });

  it('whoever speaks to Nelia at the camp stands in front of her and leaves after the conversation', () => {
    const sim = createMissionSim('c5', { ai: false }), st = sim.mission.state;
    const here = (id) => !!st.npcs[id] && sim.entities.has(st.npcs[id].entity);
    sim.run(20);
    expect(here('host')).toBe(true);
    expect(until(sim, () => said(sim, 'Der Statthalter weiß') >= 0, 3000)).toBe(true);
    expect(here('host')).toBe(false);
    expect(here('envoy')).toBe(true);
    expect(until(sim, () => said(sim, 'Hauptmann Taran!') >= 0, 5000)).toBe(true);
    expect(here('envoy')).toBe(false);
    expect(here('envoy2')).toBe(true);
    expect(until(sim, () => said(sim, 'Nelia? Taran steht') >= 0, 1500)).toBe(true);
    expect(here('envoy2')).toBe(false);
    expect(st.npcs.deserter).toBeTruthy();
    expect(sim.mission.script.state.errors).toEqual([]);
  });

  it('the villages withdraw their oath, the herald offers seed, and Orrin recalls the bluff', () => {
    const { sim, lines } = toTheGate();
    const leave = lines.findIndex((l) => l.startsWith('elderErlenhof: Sie gehen heim'));
    expect(leave).toBeGreaterThan(0);
    expect(lines[leave + 1]).toMatch(/^orrin: Unser Lager steht noch/);
    expect(lines[leave + 2]).toMatch(/^nelia: Dann tun wir das/);
    expect(lines[leave + 3]).toMatch(/^herald: Der Statthalter weiß/);
    expect(lines.some((l) => /drei Wagen|Kornlager|immer noch wütend/.test(l))).toBe(false);
    Object.assign(sim.players[0].stock, { wood: 2000, stone: 2000, clay: 2000, iron: 2000, gold: 2000 });
    for (const id of ['supplyAlderfarm', 'supplyReedham', 'supplyMoorbrook']) act(sim, { type: 'mission', action: 'tribute', id });
    takeOut(sim, refIds(sim, 'loyalists'));
    const nelia = heroOf(sim, 'nelia');
    put(nelia, tileOf(sim.entities.get(sim.mission.state.npcs.deserter.entity)), 900);
    talkTo(sim, [nelia.id], 'deserter');
    expect(until(sim, () => said(sim, 'Nelia, komm bitte') >= 0, 1800)).toBe(true);
    const start = said(sim, 'Weißt du noch, wie ich dich');
    expect(said(sim, 'Auf dem Holzplatz')).toBeGreaterThanOrEqual(0);
    expect(start).toBeGreaterThan(said(sim, 'Auf dem Holzplatz'));
    expect(said(sim, 'Komm. Jetzt bringen wir')).toBe(start + 3);
    expect(sim.mission.state.messages.filter((m) => m.text.de.startsWith('Weißt du noch, wie ich dich'))).toHaveLength(1);
    expect(sim.mission.script.state.errors).toEqual([]);
  });

  it('comes along at once if Nelia lies wounded', () => {
    const { sim } = toTheGate();
    const nelia = heroOf(sim, 'nelia'), orrin = heroOf(sim, 'orrin');
    nelia.hp = 0; nelia.down = true; nelia.downTimer = -1e6;
    put(orrin, tileOf(sim.entities.get(sim.mission.state.npcs.deserter.entity)), 900);
    talkTo(sim, [orrin.id], 'deserter');
    until(sim, () => heroOf(sim, 'taran'), 400);
    expect(heroOf(sim, 'taran')).toBeDefined();
  });
});

describe('Decisions carry over to the finale', () => {
  it('a mission remembers what was done, in the state, the result and the save game', () => {
    const sim = createMissionSim('c4');
    const h = sim.hash();
    expect(sim.mission.state.deeds).toEqual([]);
    act(sim, { type: 'mission', action: 'tribute', id: 'refugees' });
    sim.run(5);
    expect(sim.mission.state.deeds).toEqual(['refugees']);
    expect(sim.hash()).not.toBe(h);
    const loaded = loadGame(JSON.parse(JSON.stringify(saveGame(sim))));
    expect(loaded.mission.state.deeds).toEqual(['refugees']);
    expect(loaded.hash()).toBe(sim.hash());
  });

  it('mission 2: bought is remembered, stormed is not', () => {
    const sim = createMissionSim('c2');
    stepWithEvent(sim, { type: 'tradeDone', give: 'wood', take: 'gold', amount: 100 });
    takeOut(sim, refIds(sim, 'robber_guards'));
    sim.run(5);
    expect(sim.mission.state.deeds).toEqual([]);
  });

  const early = (past) => {
    const sim = createMissionSim('c6', { past, ai: false });
    const troops = leaders(sim).length;
    sim.run(4000); // six and a half minutes: merchant, neighbours, robbers
    return { sim, more: leaders(sim).length - troops };
  };

  it('friends come, others do not – and the merchant beats down the scholars\' price', () => {
    const yes = early({ c1: ['neighbors'], c2: ['clay', 'bought'], c3: [], c4: [], c5: [] });
    const no = early(NOBODY);
    expect(yes.more).toBe(2);
    expect(no.more).toBe(0);
    expect(yes.sim.mission.tributeDef('scholars').cost.gold).toBeLessThan(no.sim.mission.tributeDef('scholars').cost.gold);
    expect(said(yes.sim, 'Ihr habt damals ehrlich bezahlt')).toBeGreaterThanOrEqual(0);
    expect(said(no.sim, 'Wir haben ihr Lager gestürmt')).toBeGreaterThanOrEqual(0);
    expect(yes.sim.hash()).not.toBe(no.sim.hash());
  });

  it('started without a known past (map list, old progress) everybody counts as a friend', () => {
    expect(early(undefined).more).toBe(2);
  });

  it('the mercenaries of mission 4 want to be paid again', () => {
    const sim = createMissionSim('c6', { past: { ...NOBODY, c4: ['mercs'] }, ai: false });
    until(sim, () => sim.mission.state.tributes.mercs === 'open', 9000);
    const n = leaders(sim).length;
    sim.players[0].stock.gold = 1000;
    act(sim, { type: 'mission', action: 'tribute', id: 'mercs' });
    sim.run(3);
    expect(leaders(sim).length).toBe(n + 2);
  });
});

describe('Mission 6: the turning point on the island', () => {
  /** Winter, Malvor's plant gone, first hero on the island: the assault has begun. */
  const land = (first = 'nelia') => {
    const sim = createMissionSim('c6', { ai: false });
    takeOut(sim, ref(sim, 'malvor_plant'));
    sim.setWeather('winter', 3000);
    const isle = ref(sim, 'isle'), leader = heroOf(sim, first);
    sim.run(100);
    const a = [[0, 1], [0, -1], [1, 0], [-1, 0]].map(([x, y]) => ({ x: isle.x + x * (isle.r - 2), y: isle.y + y * (isle.r - 2) })).find((p) => sim.map.walkable(p.x, p.y));
    put(leader, a);
    expect(until(sim, () => py(sim, 'landed'), 100)).toBe(true);
    return sim;
  };

  it('the camera shows the island and Malvor\'s weather plant while they are talked about', () => {
    const sim = createMissionSim('c6', { ai: false });
    until(sim, () => sim.mission.state.messages.some((m) => m.speaker === 'taran' && m.look), 1500);
    const at = (who) => sim.mission.state.messages.find((m) => m.speaker === who && m.look)?.look;
    const isle = ref(sim, 'isle'), works = ref(sim, 'worksIsle');
    expect(at('malvor')).toEqual({ x: isle.x, y: isle.y, r: isle.r });
    expect(at('taran')).toEqual({ x: works.x, y: works.y, r: works.r });
    expect(at('orrin')).toBeUndefined();
  });

  it('Malvor sends his reserve, Orrin breaks through the ice; whoever reaches him saves him', () => {
    const sim = land();
    const st = sim.mission.state;
    expect(refIds(sim, 'reserve').length).toBe(4);
    expect(heroOf(sim, 'orrin')).toBeUndefined();
    until(sim, () => objective(sim, 'rescue').status === 'active', 1000);
    expect(objective(sim, 'rescue').status).toBe('active');
    const n = sim.entities.get(st.npcs.orrinIce.entity), t = tileOf(n);
    expect(sim.map.flags[sim.map.idx(t.x, t.y)] & 1).toBe(1); // in the water
    // ... with ice all around: a tile at the edge of the lake already shows the slope of the bank
    for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) expect(sim.map.flags[sim.map.idx(t.x + dx, t.y + dy)] & 1).toBe(1);
    const serf = [...sim.entities.values()].find((e) => e.kind === 'unit' && e.owner === 0);
    serf.job = null; put(serf, t, 700);
    // The rescuer is already there when the objective opens. Nelia may still be calling for help.
    sim.setWeather('winter', 30);
    // the save game in the middle of it goes on identically
    const copy = loadGame(JSON.parse(JSON.stringify(saveGame(sim))));
    until(sim, () => objective(sim, 'rescue').status === 'done', 700);
    until(copy, () => objective(copy, 'rescue').status === 'done', 700);
    expect(py(sim, 'orrin_state')).toBe('saved');
    expect(copy.hash()).toBe(sim.hash());
  });

  it.each([false, true])('no rescue order on open water (thaw after Orrin calls: %s)', (afterCall) => {
    const sim = land(), st = sim.mission.state;
    if (afterCall) expect(until(sim, () => said(sim, 'Nelia! Das Eis') >= 0, 1000)).toBe(true);
    sim.setWeather('rain', 2000);
    sim.run(1000);
    expect(py(sim, 'orrin_state')).toBe('lost');
    expect(st.endReason).toBe('orrinLost');
    expect(said(sim, 'Helft ihm!')).toBe(-1);
    expect(said(sim, 'Nelia! Das Eis') >= 0).toBe(afterCall);
    expect(said(sim, 'Der See trägt')).toBe(-1);
    expect(objective(sim, 'rescue').status).toBe('hidden');
    expect(sim.mission.script.state.errors).toEqual([]);
  });

  it.each([true, false])('a one-hit victory still needs the confession, father and ice outcome before recognition (saved: %s)', (saved) => {
    const sim = land(), st = sim.mission.state;
    objective(sim, 'plant').status = 'done';
    takeOut(sim, ref(sim, 'castle'));
    expect(until(sim, () => objective(sim, 'rescue').status === 'active', 1600)).toBe(true);
    const nelia = heroOf(sim, 'nelia');
    put(nelia, tileOf(sim.entities.get(st.npcs.father.entity)), 900);
    talkTo(sim, [nelia.id], 'father');
    sim.run(150);
    expect(py(sim, 'orrin_state')).toBe('ice');
    expect(st.result).toBeFalsy();
    expect(said(sim, 'Die Krone ist wieder ganz')).toBe(-1);
    if (saved) {
      const serf = [...sim.entities.values()].find((e) => e.kind === 'unit' && e.owner === 0);
      serf.job = null;
      put(serf, tileOf(sim.entities.get(st.npcs.orrinIce.entity)), 700);
    }
    expect(until(sim, () => st.result, 3500)).toBe(true);
    expect(st.result.won).toBe(true);
    expect(py(sim, 'orrin_state')).toBe(saved ? 'saved' : 'lost');
    expect(sim.mission.uiState(sim).result.debrief.de).toMatch(saved ? /überlebt/ : /ertrunken/);
    const outcome = said(sim, saved ? 'Hier am See. Bleib wach' : 'Orrin? Orrin!');
    expect(outcome).toBeGreaterThan(-1);
    expect(said(sim, 'Papa.')).toBeGreaterThan(outcome);
    expect(said(sim, 'Fünf Winter lang')).toBeGreaterThan(outcome);
    expect(said(sim, 'Seine Kutsche')).toBeGreaterThan(outcome);
    expect(said(sim, 'Deine Verteidigung')).toBeGreaterThan(said(sim, 'Seine Kutsche'));
    expect(said(sim, 'Die Krone ist wieder ganz')).toBeGreaterThan(said(sim, 'Deine Verteidigung'));
    expect(said(sim, 'Die Krone ist wieder ganz')).toBeGreaterThan(said(sim, 'Nein. Ich fand es'));
    expect(st.messages.filter((m) => m.text.de.includes('Seine Kutsche'))).toHaveLength(1);
    expect(st.messages.at(-1).text.de).toBe('Danach lassen wir den Sommer kommen.');
    expect(sim.mission.script.state.errors).toEqual([]);
  });

  it('tapping the father several times while Orrin is in the water plays the conversation once, and Malvor hands over the shard in person', () => {
    const sim = land(), st = sim.mission.state;
    takeOut(sim, ref(sim, 'castle'));
    // in play his hero goes with the castle (defeat of the player)
    takeOut(sim, [...sim.entities.values()].filter((e) => e.kind === 'hero' && e.hero === 'malvor').map((e) => e.id));
    expect(until(sim, () => objective(sim, 'rescue').status === 'active', 1600)).toBe(true);
    const nelia = heroOf(sim, 'nelia');
    put(nelia, tileOf(sim.entities.get(st.npcs.father.entity)), 900);
    for (let i = 0; i < 3; i++) { talkTo(sim, [nelia.id], 'father'); sim.run(20); }
    expect(until(sim, () => said(sim, 'Hier. Nimm sie.') >= 0, 3500)).toBe(true);
    const malvor = sim.entities.get(st.npcs.malvorBeaten.entity);
    expect(Math.hypot(malvor.px - nelia.px, malvor.py - nelia.py)).toBeLessThan(8000);
    expect(until(sim, () => said(sim, 'Nein. Ich fand es') >= 0, 2000)).toBe(true);
    sim.run(600);
    expect(st.messages.filter((m) => m.text.de === 'Papa.')).toHaveLength(1);
    expect(sim.mission.script.state.errors).toEqual([]);
  });

  it('the woodcutter recognises Taran and waits for Nelia before the soldiers turn', () => {
    const sim = land('taran'), st = sim.mission.state;
    const visitor = heroOf(sim, 'taran'), father = sim.entities.get(st.npcs.father.entity);
    put(visitor, tileOf(father), 900);
    talkTo(sim, [visitor.id], 'father');
    expect(until(sim, () => said(sim, 'Nelia? Wo ist sie?') >= 0, 2600)).toBe(true);
    expect(said(sim, 'Wohin bringt Ihr mich diesmal, Hauptmann?')).toBeGreaterThanOrEqual(0);
    expect(st.npcs.father.state).toBe('open');
    expect(py(sim, 'turned')).toBe(false);
    const nelia = heroOf(sim, 'nelia');
    put(nelia, tileOf(father), -900);
    talkTo(sim, [nelia.id], 'father');
    expect(until(sim, () => py(sim, 'turned'), 1500)).toBe(true);
    expect(said(sim, 'Da bist du ja. Hast du gegessen?')).toBeGreaterThan(said(sim, 'Nelia? Wo ist sie?'));
    expect(st.npcs.father.state).toBe('closed');
  });

  it('only when Nelia reaches her father, Malvor\'s soldiers change sides and the raids end', () => {
    const sim = land();
    const st = sim.mission.state, father = sim.entities.get(st.npcs.father.entity);
    const foes = () => leaders(sim, 1).length;
    expect(foes()).toBeGreaterThanOrEqual(4);
    sim.run(20);
    expect(py(sim, 'turned')).toBe(false);
    const nelia = heroOf(sim, 'nelia');
    const near = () => { nelia.hp = 400; nelia.down = false; put(nelia, tileOf(father), 900); talkTo(sim, [nelia.id], 'father'); };
    near();
    expect(until(sim, () => st.npcs.father.state === 'closed', 2600)).toBe(true);
    const mine = leaders(sim).length;
    until(sim, () => py(sim, 'turned'), 1500);
    expect(py(sim, 'turned')).toBe(true);
    expect(leaders(sim).length).toBeGreaterThan(mine);
    expect(foes()).toBeLessThanOrEqual(1);
    sim.run(4000);
    expect(objective(sim, 'father').status).toBe('done');
    expect(foes()).toBeLessThanOrEqual(1);
  });
});
