// Mission runtime: hooks into the simulation via three small hooks (setup, update, command). Every mission is a
// level folder (scenario.json + Python, docs/SKRIPTE.md): the data say what there is, the mission program (ScriptHost)
// says when what happens. The runtime keeps what the program calls on – objectives and their end rule, bandit
// camps, villages, talk figures, tributes, unlocks, guided steps, dialogue and camera.
// Only the developer maps (showcase.js, stress.js) stay JS with a small hook: setup(ctx) and tick(sim, m).
//
// The mission state (this.state) is pure JSON and is saved with the save game (the scenario with all code too).
//
// Deterministic: integers only, fixed orders, no Math.random/Date.

import { Sim } from '../sim.js';
import { BUILDINGS } from '../data/buildings.js';
import { emptyStock } from '../data/resources.js';
import { BANDIT_TEAM, addSideSlot, placeThings, ownerResolver, campsOf } from '../things.js';
import { TICKS_PER_SECOND, UNIT, tileCenter } from '../fixed.js';
import * as api from './setupApi.js';
import { getMission } from './registry.js';
import { ScriptHost } from '../scripting/host.js';
import { scenarioToDef, playerSetupOf, SCENARIO_VERSION } from '../scripting/scenario.js';
import { WEATHER_EFFECTS } from '../data/weather.js';

const T = TICKS_PER_SECOND;
const MAX_MESSAGES = 30;
/** A hero this close to a talk figure (milli-tiles, per axis) talks to it: two tiles and a half. */
const TALK_REACH = 2 * UNIT + 500;
export { BANDIT_TEAM };

/**
 * Start options of a mission game besides the definition (part of the mission state, saved and hashed).
 * `past`: what the player did in earlier campaign chapters (chapter id → keys of remember(), src/ui/mission/progress.js).
 * @typedef {{ seed?: number, world?: string|null, stage?: string|null, check?: boolean, ai?: boolean, tracks?: string, past?: Record<string, string[]> }} StartOptions
 */

/** Text of a table for a reason ('hq', 'gold' …), only own entries. */
const byReason = (table, reason) => (table && Object.hasOwn(table, reason) ? table[reason] : undefined);

/** Start option `past` as plain data: chapter id → list of short keys, everything else is dropped. */
export function cleanPast(past) {
  const out = {};
  for (const id of Object.keys(past && typeof past === 'object' ? past : {}).sort()) {
    if (Array.isArray(past[id])) out[id] = past[id].filter((k) => typeof k === 'string' && k.length <= 40).slice(0, 40);
  }
  return out;
}

/** Longest wait for a running conversation once all objectives are done (ticks). */
const END_WAIT = 60 * T;

export class MissionRuntime {
  /**
   * @param {any} def mission definition @param {any} [state] saved state
   * @param {StartOptions} [start] start options of a new game (world, stage, check)
   */
  constructor(def, state = null, start = {}) {
    this.def = def;
    const worlds = def.worlds ?? [];
    this.state = state ?? {
      id: def.id,
      // Worlds (docs/SKRIPTE.md#welten): the world this game runs in (world.id in Python), null for a level with one
      world: worlds.length ? (worlds.some((w) => w.id === start.world) ? start.world : worlds[0].id) : null,
      // Stage the switcher or the check started this world at (world.stage in Python), null = from the beginning
      startStage: worlds.length && typeof start.stage === 'string' && start.stage ? start.stage : null,
      // Headless check of a program („Prüfen“, src/sim/check.js): no dialogue pauses, all_worlds goals count here
      check: !!start.check,
      // Seed given at the start (link, switcher keeps it); null = seed of the level or the world
      startSeed: Number.isInteger(start.seed) ? start.seed : null,
      // Goals with all_worlds=True whose stage passed „Prüfen“ in every world: id → true
      checked: {},
      human: 0,
      bandits: -1,
      result: null,              // { won, tick, reason }
      /** Decisions of this chapter that later chapters ask for: remember(key) in Python */
      deeds: [],
      /** Decisions of earlier chapters: chapter id → keys; a chapter without an entry is unknown (remembered()) */
      past: cleanPast(start.past),
      // Signposts of the developer maps; levels add theirs with objective() in the mission program
      objectives: (def.objectives ?? []).map((o) => ({
        id: o.id, status: o.hidden ? 'hidden' : 'active', since: 0, count: 0, progress: null,
      })),
      refs: {},                  // developer maps: name → entity ID, ID list or point/circle (devContext)
      ai: {},                    // player → { difficulty, aggression, startTick, forbid }
      camps: [],                 // bandit camps { id, guards[], x, y, r, alarm }
      messages: [],              // { seq, tick, speaker, text }
      seq: 0,
      camera: null,              // { seq, x, y }
      /** Guided steps (step() in Python): { index, ui: {check: tick}, since, step } – created by the first step */
      tutorial: null,
      warnings: [],
      /** Goals that a script creates at runtime: ID → { id, type: 'script', text, primary } */
      extraObjectives: {},
      /** Villages (neutral player slots without a castle): name → player */
      villages: {},
      /** Tributes: ID → 'open' | 'paid' | 'closed' (order = order of offering) */
      tributes: {},
      /** Tributes a script offers (offer()): ID → { cost, text, group } */
      tributeDefs: {},
      /** Talk figures: ID → { entity, state: 'open' | 'talked', hint } */
      npcs: {},
      /**
       * Campaign unlocks for the human: { buildings: [], techs: [] } or null (everything). Whatever is missing is
       * shown greyed out ("not available in this mission") and rejected by the simulation; action `unlock` adds to it.
       */
      available: def.available ? { buildings: [...(def.available.buildings ?? [])], techs: [...(def.available.techs ?? [])] } : null,
      /** Scenario with all code: part of the save game, so that corrections to a level never break old saves */
      scenario: def.scenario ?? null,
      /** Own level (editor, file, link) – not in the directory, no campaign progress */
      custom: !!def.custom,
    };
    this.census = null;
    /** Python scripts of the scenario (src/sim/scripting/host.js) or null */
    this.script = def.scenario ? new ScriptHost(this, def.scenario) : null;
    /** Saved script state that is applied after loading (afterLoad) */
    this.pendingScript = null;
  }

  static fromState(state) {
    // Older saves carried the scenario only for own levels
    const custom = state.custom ?? !!state.scenario;
    const base = custom ? null : getMission(state.id);
    // A mission that moved from a mission file into a level folder: its old saves carry no scenario and cannot go on
    // … as do saves of a level in an older scenario format (version 1: text table)
    if ((!custom && !state.scenario && base?.scenario) || (state.scenario && state.scenario.version !== SCENARIO_VERSION)) {
      throw Object.assign(new Error(`Mission ${state.id} was rewritten, the save game is too old`), { code: 'saves.err.missionChanged' });
    }
    const def = state.scenario ? { ...scenarioToDef(state.scenario), next: base?.next ?? null, custom } : base;
    if (!def) throw new Error(`Unknown mission: ${state.id}`);
    const st = structuredClone(state);
    const script = st.script ?? null;
    delete st.script;
    const rt = new MissionRuntime(def, st);
    rt.pendingScript = script;
    return rt;
  }

  /** After loading a save game (serialize.js): restore scripts. */
  afterLoad(sim) {
    if (this.script && this.pendingScript) this.script.load(this.pendingScript, sim);
    this.pendingScript = null;
  }

  getState() {
    const s = structuredClone(this.state);
    if (this.script) s.script = this.script.save();
    return s;
  }

  get human() { return this.state.human; }

  /** Is a building or tech ('buildings' | 'techs') still locked for this player by the campaign? */
  locked(player, kind, id) {
    const a = this.state.available;
    return !!a && player === this.state.human && !a[kind].includes(id);
  }

  // ---------- Hook 1: setup ----------

  /** @param {Sim} sim */
  setup(sim) {
    const def = this.def, st = this.state;
    // Player data: resources, techs, serfs, teams
    def.players.forEach((p, i) => {
      if (p.kind === 'bandits' || p.kind === 'village') return;
      const pl = sim.players[i];
      if (!pl) return;
      if (p.stock) { pl.stock = { ...emptyStock(), ...p.stock }; }
      // Levels without a castle (coding adventures) start with an empty stock: stock("gold") counts the coins picked up
      else if (p.hq === false && def.scenario) pl.stock = emptyStock();
      if (p.techs) api.giveTechs(sim, i, p.techs);
      if (p.serfs !== undefined) api.setSerfs(sim, i, p.serfs);
      if (p.team !== undefined) pl.team = p.team;
      if (p.kind === 'ai') {
        st.ai[i] = {
          difficulty: p.difficulty ?? 'normal', aggression: p.aggression ?? 'normal',
          startTick: (p.startDelay ?? 0) * T, forbid: p.forbid ?? [],
          ...(p.aiSerfs !== undefined ? { serfs: p.aiSerfs } : {}),
          ...(p.militia === false ? { militia: false } : {}),
        };
      }
    });
    // Bandits: own player slot without a castle, never builds
    const start = sim.players.length, things = def.scenario?.world?.things ?? [];
    const bandits = def.players.find((q) => q.kind === 'bandits') ?? (things.some((t) => t.owner === 'bandits') ? { kind: 'bandits' } : null);
    if (bandits) st.bandits = addSideSlot(sim, bandits);
    // Villages: own player slots without a castle and without AI, neutral to everyone by default (as in the model)
    for (const p of def.players.filter((q) => q.kind === 'village')) {
      const id = addSideSlot(sim, p);
      st.villages[p.name] = id;
      for (const [other, state] of Object.entries(p.diplomacy ?? {})) sim.setDiplomacy(id, this.playerOf(other), state);
    }
    if (def.weatherCycle) {
      sim.weatherCycle = def.weatherCycle;
      sim.weather = { state: def.weatherCycle[0][0], index: 0, until: def.weatherCycle[0][1] };
      sim.map.frozen = !!WEATHER_EFFECTS[sim.weather.state]?.freezesWater;
    }
    if (things.length) this.placeMapThings(sim, things, start);
    // Shaft sites only for the raw materials the mission needs (shafts: ['clay', 'stone'] …)
    if (def.shafts) api.keepShafts(sim, def.shafts);
    // Developer maps (JS in the repo only): their own setup
    def.setup?.(this.devContext(sim));
    // Python mission program: world building, register handlers
    this.script?.setup(sim);
  }

  /**
   * Things of the map (world.things, src/sim/things.js), before the mission program runs: it finds them by name –
   * thing("gate"), place("gate"), talk figures by @on_talk("elder").
   */
  placeMapThings(sim, things, start) {
    const st = this.state;
    const npc = (t) => this.addNpc(sim, t.name, { at: t, exact: true, look: t.look, talk: false, name: t.title ?? null, speaker: t.speaker ?? null });
    const placed = placeThings(sim, things, { ownerOf: ownerResolver(sim, start), npc });
    st.camps.push(...campsOf(things, placed));
    const named = {};
    things.forEach((t, i) => { if (t.name && placed[i]) named[t.name] = placed[i].id; });
    if (Object.keys(named).length) st.named = named;
  }

  /** Entity of a named thing of the map, null once it is gone. */
  namedThing(sim, name) {
    const id = Object.hasOwn(this.state.named ?? {}, name) ? this.state.named[name] : 0;
    return id ? sim.entities.get(id) ?? null : null;
  }

  /**
   * Toolbox for the developer maps (showcase.js, stress.js – JS in the repo, never reachable from a level file):
   * setup(ctx) builds the map, ctx.ref() keeps their places and figures in state.refs.
   */
  devContext(sim) {
    const m = this;
    return {
      sim, api, m,
      human: this.state.human,
      bandits: this.state.bandits,
      hq: (p = m.human) => sim.findBuilding(p, 'headquarters'),
      hqCenter: (p = m.human) => { const b = sim.findBuilding(p, 'headquarters'); return b ? api.centerOf(b) : sim.starts[p]; },
      mapCenter: () => ({ x: sim.map.width >> 1, y: sim.map.height >> 1 }),
      ref: (name, value) => { if (value !== undefined) m.state.refs[name] = value; return m.state.refs[name]; },
      warn: (msg) => m.state.warnings.push(msg),
      /** Bandit camp with guards; its hut, guards and area become references `name`, `nameGuards`, `nameArea`. */
      camp: (name, near, units, o = {}) => {
        const c = m.addCamp(sim, name, near, units, o);
        if (c) { m.state.refs[name] = c.id; m.state.refs[`${name}Guards`] = c.guards; m.state.refs[`${name}Area`] = { x: c.x, y: c.y, r: c.r }; }
        return c;
      },
      /** Talk figure at a reference; a hero sent to it calls def.talk(sim, m, id, hero). */
      npc: (id, o) => { const at = m.pointOf(sim, o.at); return at ? m.addNpc(sim, id, { ...o, at }) : null; },
    };
  }

  /**
   * Create a bandit camp: clearing, camp buildings, guard squads. With `o.anchor` (building ID) the squads guard
   * an existing building of the bandits instead of a new camp hut. Camps and guards stay off frozen water unless
   * `o.onIce` (an outpost guarding the river itself).
   */
  addCamp(sim, name, near, units, o = {}) {
    const st = this.state;
    if (st.bandits < 0) { st.warnings.push('No bandits in this mission'); return null; }
    let b = o.anchor !== undefined && o.anchor !== null ? sim.entities.get(o.anchor) : null;
    if (!b) {
      const from = o.from ?? null;
      const allowWater = !!o.onIce;
      const p = api.findOpen(sim, near.x, near.y, { maxR: o.maxR ?? 14, clear: 3, from, avoid: o.avoid ?? [], allowWater })
        ?? api.findOpen(sim, near.x, near.y, { maxR: (o.maxR ?? 14) + 10, clear: 2, allowWater });
      if (!p) { st.warnings.push(`No space for camp ${name}`); return null; }
      api.clearNodes(sim, p.x, p.y, 3);
      b = api.placeBuilding(sim, st.bandits, 'banditCamp', p, { radius: 6, margin: 0 });
      if (!b) { st.warnings.push(`Camp ${name} cannot be placed`); return null; }
    }
    const c = api.centerOf(b);
    const guards = [];
    for (const u of units) {
      for (let i = 0; i < (u.count ?? 1); i++) {
        const L = api.spawnTroop(sim, st.bandits, u.def, { x: c.x + (guards.length % 2 ? 3 : -3), y: c.y + 3 }, u.soldiers, { allowWater: o.onIce });
        if (L) guards.push(L.id);
      }
    }
    const camp = { name, id: b.id, guards, x: c.x, y: c.y, r: o.r ?? 7, alarm: 0 };
    st.camps.push(camp);
    return { id: b.id, x: c.x, y: c.y, r: camp.r, guards };
  }

  // ---------- Hook 2: commands ----------

  /** Commands of type 'mission': next, skip, ui. */
  command(sim, cmd) {
    const st = this.state;
    if (cmd.player !== st.human) return sim.reject(cmd, 'err.missionHumanOnly');
    const tut = st.tutorial;
    switch (cmd.action) {
      // The step that step() waits for ends with "Weiter" (reading steps and next=True) or "Überspringen" (always)
      case 'next': case 'skip': {
        const step = this.currentStep();
        if (!step || step.result) return sim.reject(cmd, 'err.noTutorial');
        if (cmd.action === 'next' && !step.canNext) return sim.reject(cmd, 'err.stepByAction');
        step.result = cmd.action;
        return true;
      }
      case 'ui':
        if (!tut || typeof cmd.check !== 'string') return sim.reject(cmd, 'err.noTutorial');
        tut.ui[cmd.check] = sim.tick;
        return true;
      case 'tribute': return this.payTribute(sim, cmd);
      default:
        return sim.reject(cmd, 'err.unknownMissionAction');
    }
  }

  // ---------- Hook 3: tick ----------

  /** @param {Sim} sim */
  update(sim) {
    const st = this.state;
    if (st.result) return;
    this.census = null;
    this.script?.beginTick();
    this.updateCamps(sim);
    this.updateTalks(sim);
    if (st.result) return;
    this.updateObjectives(sim);
    // Developer maps: their own tick (e.g. reinforcements in the stress test)
    this.def.tick?.(sim, this);
    if (!st.result) this.script?.update(sim);
    this.checkEnd(sim);
  }

  // ---------- Counting (once per tick, only when needed) ----------

  /** Numbers per player from a single pass over all entities. */
  count(sim) {
    if (this.census) return this.census;
    const per = sim.players.map(() => ({ placed: {}, done: {}, level: {}, workers: 0, serfs: 0, leaders: 0, soldiers: 0, gather: {}, heroes: [] }));
    for (const e of sim.entities.values()) {
      const c = per[e.owner];
      if (!c) continue;
      if (e.kind === 'building') {
        c.placed[e.type] = (c.placed[e.type] ?? 0) + 1;
        if (e.done) c.done[e.type] = (c.done[e.type] ?? 0) + 1;
        const lv = e.done ? e.level : e.level - 1;
        if (lv >= 0) c.level[`${e.type}:${lv}`] = (c.level[`${e.type}:${lv}`] ?? 0) + 1;
      } else if (e.kind === 'worker') c.workers++;
      else if (e.kind === 'unit') {
        c.serfs++;
        if (e.job?.kind === 'gather') c.gather[e.job.res] = (c.gather[e.job.res] ?? 0) + 1;
      } else if (e.kind === 'leader') c.leaders++;
      else if (e.kind === 'soldier') c.soldiers++;
      else if (e.kind === 'hero') c.heroes.push(e);
    }
    this.census = per;
    return per;
  }

  /** Buildings of a type with at least level `level` (0-based), finished. */
  builtCount(sim, player, type, level = 0, placed = false) {
    const c = this.count(sim)[player];
    if (placed) return c.placed[type] ?? 0;
    if (!level) return c.done[type] ?? 0;
    let n = 0;
    for (let l = level; l < (BUILDINGS[type]?.levels.length ?? 0); l++) n += c.level[`${type}:${l}`] ?? 0;
    return n;
  }

  // ---------- References ----------

  /** Resolve player identifier: number, 'human', 'bandits', 'enemy' (first AI opponent). */
  playerOf(p) {
    if (p === undefined || p === 'human') return this.state.human;
    if (p === 'bandits') return this.state.bandits;
    if (p === 'enemy') return this.def.players.findIndex((q) => q.kind === 'ai');
    if (typeof p === 'string' && this.state.villages?.[p] !== undefined) return this.state.villages[p];
    return p;
  }

  /** Point or circle for a reference: {x,y,r}, 'humanHq', 'enemyHq', a place of the level or of a developer map. */
  pointOf(sim, ref) {
    if (ref && typeof ref === 'object' && !Array.isArray(ref)) return ref;
    if (ref === 'humanHq' || ref === 'enemyHq') {
      const p = ref === 'humanHq' ? this.state.human : this.playerOf('enemy');
      const hq = p >= 0 ? sim.findBuilding(p, 'headquarters') : null;
      return hq ? { ...api.centerOf(hq), r: 4 } : null;
    }
    if (typeof ref !== 'string') return null;
    // Places of a scenario (scenario.json and make_place) – one table, kept by the script host
    const place = this.script && Object.hasOwn(this.script.places, ref) ? this.script.places[ref] : null;
    if (place) return { x: place.x, y: place.y, r: place.r ?? 2 };
    // Developer maps: circles and figures in state.refs
    const v = Object.hasOwn(this.state.refs, ref) ? this.state.refs[ref] : undefined;
    if (v && typeof v === 'object' && !Array.isArray(v)) return v;
    const e = typeof v === 'number' ? sim.entities.get(v) : this.namedThing(sim, ref);
    return e ? { ...api.tileOf(e), r: e.kind === 'building' ? Math.max(e.w, e.h) : 2 } : null;
  }

  // ---------- Conditions ----------

  // ---------- Goals ----------

  /** Declaration of an objective: objective() of the mission program, or a signpost of a developer map. */
  objectiveDef(id) {
    return (Object.hasOwn(this.state.extraObjectives ?? {}, id) ? this.state.extraObjectives[id] : null) ?? (this.def.objectives ?? []).find((o) => o.id === id);
  }

  /** Progress of an objective: { cur, target, done?, failed?, hold? } from its condition in the mission program. */
  evaluate(sim, def, o = null) {
    // Signposts of the developer maps have no condition: never met
    let r = this.script && def.type === 'script' ? this.script.objectiveProgress(def.id) : { cur: 0, target: 1, none: true };
    // after_run=True: the player's program must have been run since the objective became active and ended normally
    if (def.afterRun) {
      const p = this.script?.state.player;
      const ran = !!p && p.runs > (o?.base ?? 0) && p.status === 'done';
      r = !ran ? { cur: 0, target: 1 } : r.none ? { cur: 1, target: 1 } : r;
    }
    // hold=True: met as long as the condition holds, failed once it does not (without condition: until fail())
    if (def.hold) return r.none ? { cur: 1, target: 1, hold: true } : { ...r, failed: r.cur < r.target, hold: true };
    return r;
  }

  updateObjectives(sim) {
    const st = this.state;
    for (const o of st.objectives) {
      if (o.status !== 'active') continue;
      const d = this.objectiveDef(o.id);
      // all_worlds=True: done once „Prüfen“ solved its stage in every world (the check also covers this world)
      const gated = d.allWorlds && this.worldsToCheck();
      if (gated && st.checked?.[o.id]) { this.setObjective(sim, o, 'done'); continue; }
      const r = this.evaluate(sim, d, o);
      o.progress = [Math.min(r.cur, r.target), r.target];
      if (r.failed) this.setObjective(sim, o, 'failed');
      else if (!r.hold && (r.done ?? r.cur >= r.target)) {
        // Solved in this world only: the code panel asks for „Prüfen“
        if (gated) o.here = true;
        else this.setObjective(sim, o, 'done');
      }
    }
    this.script?.checkHints();
  }

  /** Key of the current stage: the active sub-goals (src/sim/stage.js). */
  stageKey() { return this.state.objectives.filter((o) => o.status === 'active').map((o) => o.id).join(','); }

  /** Must all_worlds goals pass „Prüfen“? Only with two worlds or more, never in a check game itself. */
  worldsToCheck() { return (this.def.worlds?.length ?? 0) > 1 && !this.state.check; }

  /**
   * Result of „Prüfen“ (command { type: 'script', action: 'check', stage, passed }): a passed check of the current
   * stage marks its all_worlds goals; they are done in the next tick. The check itself ran outside the simulation
   * (src/sim/check.js) – like the code of a run, its result is an input of the player.
   */
  applyCheck(sim, cmd) {
    const st = this.state, key = this.stageKey();
    // Right after the switcher the mission may not have reached its start stage yet: that stage counts then
    const ok = typeof cmd.stage === 'string' && !!cmd.stage && (cmd.stage === key || (!key && cmd.stage === st.startStage));
    if (!ok) return sim.reject(cmd, 'err.stageChanged');
    if (cmd.passed !== true) return true;
    for (const id of cmd.stage.split(',')) {
      const o = st.objectives.find((x) => x.id === id);
      if (!o || o.status === 'active') (st.checked ??= {})[id] = true;
    }
    sim.events.push({ type: 'checkPassed', stage: key, player: st.human });
    return true;
  }

  setObjective(sim, o, status) {
    if (o.status === status) return;
    o.status = status;
    if (status === 'active') {
      o.since = sim.tick; o.count = 0;
      // after_run goals count the runs from here on (a goal revealed later does not count earlier runs)
      if (this.objectiveDef(o.id)?.afterRun) o.base = this.script?.state.player.runs ?? 0;
    }
    sim.events.push({ type: 'objective', id: o.id, status, player: this.state.human });
  }

  /**
   * show_objective / complete / fail of the mission program: 'reveal' shows a hidden objective, 'complete' and
   * 'fail' end an active one.
   */
  objectiveAction(sim, action, id) {
    const o = this.state.objectives.find((x) => x.id === id);
    if (!o) return false;
    if (action === 'reveal' ? o.status !== 'hidden' : o.status !== 'active') return false;
    this.setObjective(sim, o, { reveal: 'active', complete: 'done', fail: 'failed' }[action]);
    return true;
  }

  /** Campaign unlock (unlock() in Python): buildings and technologies the human may use from now on. */
  unlock(sim, buildings = [], techs = []) {
    const st = this.state;
    if (!st.available) return;
    for (const [kind, ids] of [['buildings', buildings], ['techs', techs]]) for (const id of ids) if (!st.available[kind].includes(id)) st.available[kind].push(id);
    sim.events.push({ type: 'unlocked', buildings, techs, player: st.human });
  }

  /** Settings of a computer opponent (ai() in Python): difficulty, aggression, start, forbidden buildings, attack now. */
  setAi(sim, player, o) {
    const c = this.state.ai[player] ?? (this.state.ai[player] = { difficulty: 'normal', aggression: 'normal', startTick: 0, forbid: [] });
    if (o.difficulty) c.difficulty = o.difficulty;
    if (o.aggression) c.aggression = o.aggression;
    if (o.startIn !== undefined) c.startTick = sim.tick + Math.round(o.startIn * T);
    if (o.forbid) c.forbid = o.forbid;
    if (o.attackNow) c.attackNow = sim.tick;
  }

  // ---------- Triggers ----------

  /** Message of a figure (bilingual text). */
  say(sim, speaker, text) {
    const st = this.state;
    st.messages.push({ seq: ++st.seq, tick: sim.tick, speaker, text });
    if (st.messages.length > MAX_MESSAGES) st.messages.shift();
    sim.events.push({ type: 'dialog', seq: st.seq, player: st.human });
  }

  // ---------- Tributes ----------

  /**
   * Pay tribute (command { type: 'mission', action: 'tribute', id }): deduct cost, close offer, withdraw offers of
   * the same group (choice between two ways); the mission program hears it (@on_event("tribute")).
   */
  payTribute(sim, cmd) {
    const st = this.state;
    const d = typeof cmd.id === 'string' ? this.tributeDef(cmd.id) : null;
    if (!d || st.tributes[cmd.id] !== 'open') return sim.reject(cmd, 'err.noTribute');
    if (!sim.pay(st.human, d.cost)) return sim.reject(cmd, 'err.notEnoughResources');
    st.tributes[cmd.id] = 'paid';
    if (d.group) {
      for (const id of Object.keys(st.tributes)) if (id !== cmd.id && this.tributeDef(id)?.group === d.group && st.tributes[id] === 'open') st.tributes[id] = 'closed';
    }
    sim.events.push({ type: 'tributePaid', id: cmd.id, player: st.human });
    return true;
  }

  /** Definition of a tribute offered by the mission program (offer()). */
  tributeDef(id) {
    return Object.hasOwn(this.state.tributeDefs ?? {}, id) ? this.state.tributeDefs[id] : null;
  }

  // ---------- Talk figures ----------

  /**
   * Talk figure of a script (npc() in Python): stands like decoration and carries an exclamation mark. A hero
   * sent to it (order 'talk') starts the talk on arrival; @on_talk in the mission program decides what happens.
   * @returns {any|null} the figure, null if the name is taken
   */
  addNpc(sim, id, o) {
    const st = this.state;
    if (Object.hasOwn(st.npcs, id) && st.npcs[id].state !== 'gone') return null;
    // exact: a figure of the map (world.things) stands on its own tile
    const q = (o.exact ? o.at : null) ?? api.findOpen(sim, o.at.x, o.at.y, { maxR: 6, ...(o.onIce ? { clear: 0, allowWater: true } : {}) }) ?? o.at;
    const e = { id: sim.nextId++, kind: 'npc', npc: id, look: o.look, owner: o.owner ?? -1, px: tileCenter(q.x), py: tileCenter(q.y), path: [], talk: o.talk !== false, hp: 1, ...(o.sunk ? { sunk: true } : {}) };
    sim.entities.set(e.id, e);
    // speaker: who speaks for the figure (the dialogue camera looks at it when that speaker talks)
    st.npcs[id] = { entity: e.id, state: e.talk ? 'open' : 'closed', hint: -1000, script: true, ...(e.talk ? {} : { auto: true }), ...(o.name ? { name: o.name } : {}), ...(o.speaker ? { speaker: o.speaker } : {}) };
    return e;
  }

  /**
   * A talk handler (@on_talk) was registered: script figures that were created without one (npc() shows no mark then)
   * become talkable now. `id` is the figure the handler is for, null for every figure.
   */
  armNpcs(sim, id) {
    for (const [key, n] of Object.entries(this.state.npcs)) if (n.auto && (id === null || id === key)) this.setTalkable(sim, key, true);
  }

  /** Switch talking with a script figure on or off (exclamation mark, tapping). */
  setTalkable(sim, id, on) {
    const n = Object.hasOwn(this.state.npcs, id) ? this.state.npcs[id] : null;
    const e = n && sim.entities.get(n.entity);
    if (!e || n.state === 'gone') return false;
    delete n.auto;
    e.talk = on;
    n.state = on ? 'open' : 'closed';
    return true;
  }

  /** Heroes sent to a talk figure: next to it the talk starts (every 5 ticks, like updateNpcs). */
  updateTalks(sim) {
    if ((sim.tick + 1) % 5 !== 0) return;
    const st = this.state;
    for (const h of sim.entities.values()) {
      if (h.kind !== 'hero' || h.talkTo === undefined) continue;
      const e = sim.entities.get(h.talkTo);
      if (!e || !e.talk || h.down) { delete h.talkTo; continue; }
      if (Math.abs(h.px - e.px) > TALK_REACH || Math.abs(h.py - e.py) > TALK_REACH) {
        // Arrived somewhere else (blocked): give up instead of talking later by chance
        if ((h.order?.type ?? 'idle') === 'idle' && !h.path.length) delete h.talkTo;
        continue;
      }
      delete h.talkTo;
      if (!st.npcs[e.npc]) continue;
      sim.events.push({ type: 'npcTalked', id: e.npc, hero: h.hero, player: h.owner });
      this.script?.talk(e.npc, h);
      this.def.talk?.(sim, this, e.npc, h);
    }
  }

  // ---------- Bandits ----------

  /** Guards defend their camp: if an enemy comes too close, all guards attack. */
  updateCamps(sim) {
    const st = this.state;
    if (st.bandits < 0 || (sim.tick + 3) % 10 !== 0) return;
    for (const camp of st.camps) {
      // fallen and bribed guards no longer belong to the camp
      camp.guards = camp.guards.filter((id) => sim.entities.get(id)?.owner === st.bandits);
      if (!camp.guards.length) continue;
      let foe = null, bd = Infinity;
      const R = (camp.r + 3) * UNIT, cx = tileCenter(camp.x), cy = tileCenter(camp.y);
      for (const e of sim.entities.values()) {
        if (e.px === undefined || e.owner === st.bandits || e.owner === undefined || e.owner < 0) continue;
        if (!(e.kind === 'leader' || e.kind === 'soldier' || e.kind === 'hero' || e.kind === 'unit') || (e.kind === 'hero' && e.down)) continue;
        if (sim.allied(e.owner, st.bandits)) continue;
        const d = Math.abs(e.px - cx) + Math.abs(e.py - cy);
        if (d < R && d < bd) { bd = d; foe = e; }
      }
      if (foe) {
        camp.alarm = sim.tick;
        // Only send guards without an enemy in sight off again – a new command would abort running fights
        const free = camp.guards.filter((id) => { const L = sim.entities.get(id); return !(L.order?.type === 'attackMove' && L.targetId); });
        if (free.length) sim.applyCommand({ type: 'order', player: st.bandits, units: free, order: 'attackMove', x: Math.trunc(foe.px / UNIT), y: Math.trunc(foe.py / UNIT) });
      } else if (camp.alarm && sim.tick - camp.alarm > 150) {
        // Calm: back to the campfire
        camp.alarm = 0;
        sim.applyCommand({ type: 'order', player: st.bandits, units: camp.guards, order: 'move', x: camp.x, y: camp.y + 3 });
      }
    }
  }

  // ---------- Tutorial (step() in Python) ----------

  /** The step that a step() call is waiting for, or null (between two steps, or no tutorial). */
  currentStep() {
    const step = this.state.tutorial?.step;
    return step && !step.finished ? step : null;
  }

  /**
   * step(): show a step card (title, text, touch text, pointer) and remember what ends it – the UI check `watch`
   * ('camera', 'selectSerfs'), "Weiter" (canNext) or "Überspringen". The script waits until then.
   * @param {{ id: string, title: any, text: any, touch: any, hint: any, watch: string|null, canNext: boolean }} o
   */
  enterScriptStep(sim, o) {
    const t = this.state.tutorial ?? (this.state.tutorial = { index: -1, ui: {}, since: 0, step: null });
    t.index++;
    t.since = sim.tick;
    t.step = { ...o, result: null, finished: false };
    sim.events.push({ type: 'tutorialStep', index: t.index, id: o.id, player: this.state.human });
    return t.step;
  }

  /** Has the UI reported the check of the current step since the step began? */
  uiChecked(check) {
    const t = this.state.tutorial;
    return !!t && Object.hasOwn(t.ui, check) && t.ui[check] >= t.since;
  }

  // ---------- End ----------

  checkEnd(sim) {
    const st = this.state;
    if (st.result) return;
    // Scenarios with the end rule 'script' end solely via victory() and defeat()
    if (this.def.scenario && this.def.end !== 'objectives') return;
    if (!this.def.noDefeat) {
      if (sim.players[st.human].defeated) { this.finish(sim, false, 'hq'); return; }
      for (const o of st.objectives) {
        if (o.status === 'failed' && this.objectiveDef(o.id).primary) { this.finish(sim, false, o.id); return; }
      }
    }
    const prim = st.objectives.filter((o) => this.objectiveDef(o.id).primary);
    if (!prim.length) return;
    const ok = prim.every((o) => o.status === 'done' || (o.status === 'active' && this.objectiveDef(o.id).hold));
    if (!ok || !prim.some((o) => o.status === 'done')) return;
    // An optional objective may decide the epilogue. Either outcome permits victory.
    const pending = this.def.scenario?.victoryAfter;
    if (pending && st.objectives.some((o) => o.id === pending && o.status === 'active')) return;
    // A conversation of the script still running (e.g. the lines after the last objective) is heard to its end
    // first – at most END_WAIT ticks
    if (this.script?.talking()) {
      st.endWait ??= sim.tick;
      if (sim.tick - st.endWait < END_WAIT) return;
    }
    // ending(reason) of the script picks the texts of the way taken
    this.finish(sim, true, st.endReason ?? 'objectives');
  }

  /** @param {string} reason picks the texts (victoryTexts/defeatTexts/debriefs) @param {any} [text] own text instead */
  finish(sim, won, reason, text = null) {
    const st = this.state;
    if (st.result) return;
    st.result = { won, tick: sim.tick, reason, ...(text ? { text } : {}) };
    // Objectives to keep (hold=True) count as met on victory
    if (won) for (const o of st.objectives) if (o.status === 'active' && this.objectiveDef(o.id).hold) o.status = 'done';
    sim.events.push({ type: won ? 'missionWon' : 'missionLost', reason, player: st.human });
  }

  // ---------- Output ----------

  /** Mix into the state hash of the simulation. */
  hash(h) {
    const st = this.state;
    h.str('m').str(st.id).int(st.seq).int(st.result ? (st.result.won ? 2 : 1) : 0);
    for (const o of st.objectives) { h.str(o.status).int(o.count); if (o.uiOff) h.int(1); if (o.here) h.int(2); if (o.base) h.int(o.base); }
    if (st.world) h.str('w').str(st.world);
    if (st.startStage) h.str('s').str(st.startStage);
    if (st.check) h.int(3);
    if (st.startSeed !== null && st.startSeed !== undefined) h.int(st.startSeed);
    for (const k of Object.keys(st.checked ?? {})) h.str(k);
    if (st.endWait !== undefined) h.int(st.endWait);
    if (st.endReason) h.str(st.endReason);
    for (const k of st.deeds ?? []) h.str(k);
    for (const id of Object.keys(st.past ?? {})) h.str(id).str(st.past[id].join(','));
    if (st.tutorial) h.int(st.tutorial.index).str(st.tutorial.step?.result ?? '');
    for (const k of Object.keys(st.tributes ?? {})) h.str(k).str(st.tributes[k]);
    if (st.named) h.str(JSON.stringify(st.named));
    if (Object.keys(st.tributeDefs ?? {}).length) h.str(JSON.stringify(st.tributeDefs));
    for (const k of Object.keys(st.npcs ?? {})) h.str(k).str(st.npcs[k].state);
    if (st.available) for (const kind of ['buildings', 'techs']) h.int(st.available[kind].length).str(st.available[kind].join(','));
    this.script?.hash(h);
  }

  /** Data for the UI (texts stay bilingual objects; translation happens in Vue). */
  uiState(sim) {
    const st = this.state, def = this.def;
    const objectives = st.objectives
      .filter((o) => o.status !== 'hidden')
      .map((o) => {
        const d = this.objectiveDef(o.id);
        return {
          id: o.id, text: d.text, primary: !!d.primary, status: o.status,
          progress: d.showProgress === false || !o.progress || o.progress[1] <= 1 ? null : o.progress,
          time: !!d.clock,
          // all_worlds goal solved in this world, waiting for „Prüfen“
          ...(d.allWorlds ? { allWorlds: true, here: !!o.here && o.status === 'active' } : {}),
          // Where to? hint: { area } | { entity } | { ui }
          hint: o.status === 'active' ? this.resolveHint(sim, this.objectiveHint(sim, d, o)) : null,
        };
      });
    let tutorial = null;
    const step = this.currentStep();
    if (step) {
      tutorial = {
        // Number of steps: read from the code (scenarioSteps), at least up to the current one
        index: st.tutorial.index, total: Math.max(def.steps?.length ?? 0, st.tutorial.index + 1), id: step.id,
        title: step.title ?? null, text: step.text, touch: step.touch ?? null,
        canNext: !!step.canNext, hint: this.resolveHint(sim, step.hint),
        // UI check the engine watches for this step ('camera', 'selectSerfs'), see Engine.missionUi
        watch: step.watch ?? null,
      };
    }
    return {
      id: st.id, title: def.title, objectives, tutorial, kind: def.kind ?? 'mission',
      // Worlds of the level and the current one (switcher in the code panel)
      worlds: (def.worlds ?? []).map((w) => ({ id: w.id, title: w.title ?? null })), world: st.world ?? null,
      // all kept messages (at most MAX_MESSAGES): a conversation of many lines in one tick must not lose its start.
      // A copy: the UI compares snapshots – the live array would change under its feet and a new line go unseen.
      messages: st.messages.slice(),
      tributes: Object.entries(st.tributes ?? {}).filter(([id, v]) => v === 'open' && this.tributeDef(id)).map(([id]) => {
        const d = this.tributeDef(id);
        return { id, text: d.text, cost: d.cost, affordable: sim.canPay(st.human, d.cost) };
      }),
      dialogSkip: st.dialogSkip ?? 0,
      // Own speakers of a level (scenario.json "speakers", names of npc()): name, colour, portrait
      speakers: this.speakerTable(),
      // Landmark (rendering only): { at, model } → location and model, e.g. the foundations of the village centre in mission 1
      landmarks: (def.landmarks ?? []).map((l) => ({ model: l.model, building: l.building ?? null, at: this.pointOf(sim, l.at) })).filter((l) => l.at),
      camera: st.camera,
      script: this.script ? this.script.uiState() : null,
      result: st.result ? {
        ...st.result, title: def.title, deeds: [...(st.deeds ?? [])],
        text: st.result.text ?? (st.result.won ? byReason(def.victoryTexts, st.result.reason) ?? def.victoryText : byReason(def.defeatTexts, st.result.reason) ?? def.defeatText),
        debrief: st.result.won ? byReason(def.debriefs, st.result.reason) ?? def.debrief ?? null : null,
        next: st.result.won ? def.next ?? null : null,
      } : null,
    };
  }

  /** Speakers of the level: scenario.json "speakers" plus the names given to npc(). */
  speakerTable() {
    const out = {};
    for (const [id, sp] of Object.entries(this.def.scenario?.speakers ?? {})) out[id] = sp;
    for (const [id, n] of Object.entries(this.state.npcs ?? {})) if (n.name && !Object.hasOwn(out, id)) out[id] = { name: n.name };
    return out;
  }

  /**
   * Hint of an objective (hint() in Python, signposts of the developer maps). A pointer at a control (`ui`, e.g.
   * 'build-clayMine') stays only as long as it helps: it goes once its ui_until condition held (o.uiOff).
   */
  objectiveHint(sim, d, o = null) {
    const h = d.hint ?? null;
    if (!h?.ui || !o?.uiOff) return h;
    const { ui, ...rest } = h;
    return Object.keys(rest).length ? rest : null;
  }

  /** Hint for coach and 3D marker: { ui } | { entity } | { area } → resolved positions. */
  resolveHint(sim, hint) {
    if (!hint) return null;
    const out = {};
    if (hint.ui) out.ui = [].concat(hint.ui);
    if (hint.entity) {
      const e = typeof hint.entity === 'number' ? sim.entities.get(hint.entity) ?? null : null;
      if (e) {
        const p = e.kind === 'building' ? { x: e.x + e.w / 2, y: e.y + e.h / 2 } : e.px !== undefined ? { x: e.px / UNIT, y: e.py / UNIT } : { x: e.x + 0.5, y: e.y + 0.5 };
        out.entity = { id: e.id, ...p, size: e.kind === 'building' ? Math.max(e.w, e.h) / 2 : 0.6 };
      }
    }
    if (hint.area) {
      const a = this.pointOf(sim, hint.area);
      if (a) out.area = { x: a.x + 0.5, y: a.y + 0.5, r: a.r ?? 3 };
    }
    return out;
  }
}

/** Settings of the AI opponents from the mission (read by AiPlayer.applyMission). */
export function missionAiConfig(sim, player) {
  return sim.mission?.state?.ai?.[player] ?? null;
}

/**
 * Create a simulation for a mission. Players of kind 'ai' become computer opponents inside the simulation
 * (`ai: false`: without them, for tests that drive all players themselves).
 * @param {string} id
 * @param {StartOptions} [opts]
 */
export function createMissionSim(id, opts = {}) {
  const def = getMission(id);
  if (!def) throw new Error(`Unknown mission: ${id}`);
  return createDefSim(def, opts);
}

/**
 * Create a simulation for a scenario JSON that is in no directory (world editor, loaded file).
 * @param {any} scenario @param {StartOptions} [opts]
 */
export function createScenarioSim(scenario, opts = {}) {
  return createDefSim({ ...scenarioToDef(scenario), custom: true }, opts);
}

/**
 * Create a simulation for a mission definition (also the one of a running game: world switcher, „Prüfen“).
 * A world may bring its own seed; a seed given here wins.
 * @param {any} def @param {StartOptions} [opts]
 */
export function createDefSim(def, opts = {}) {
  const runtime = new MissionRuntime(def, null, opts);
  const w = (def.worlds ?? []).find((x) => x.id === runtime.state.world);
  const seed = opts.seed ?? w?.seed;
  const real = def.players.filter((p) => p.kind !== 'bandits' && p.kind !== 'village');
  // The things of the map are the whole start layout: castles and heroes come from them (src/sim/things.js)
  const ownStart = def.world?.startLayout === 'things';
  return new Sim({
    seed: seed ?? def.seed ?? 1,
    size: def.size ?? 96,
    players: real.length,
    heroes: real.map((p) => (ownStart ? null : p.heroes ?? p.hero ?? null)),
    teams: real.map((p, i) => p.team ?? i),
    mission: runtime,
    tracks: opts.tracks,
    world: def.world ? { ...def.world, size: def.world.size ?? def.size, seed: seed ?? def.world.seed ?? def.seed } : undefined,
    // Without castle (hq: false): coding adventures and command missions
    playerSetup: def.scenario ? playerSetupOf(def, ownStart) : real.map((p) => ({ hq: p.hq !== false })),
    // Computer opponents (index as in def.players)
    ai: opts.ai === false ? [] : def.players.map((p) => (p.kind === 'ai' ? p.difficulty ?? 'normal' : null)),
  });
}
