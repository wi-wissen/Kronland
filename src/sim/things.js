// Things of a map: buildings, ruins, heroes, serfs, troops and talk figures placed in the world editor. They are plain
// data in the scenario (`world.things`, next to `world.terrain`, docs/SKRIPTE.md#dinge), never generated code:
//
//   { kind: 'building', type, x, y, owner, level?, state?: 'site'|'ruin', r? }   x/y: top-left tile; r: guarded radius of a camp
//   { kind: 'hero', hero, x, y, owner }
//   { kind: 'serf', x, y, owner }
//   { kind: 'troop', def, soldiers?, x, y, owner, guards? }                      guards: name of the building they guard
//   { kind: 'npc', look, x, y, name, title?: {de,en}, speaker? }                 talk figure, name = id for @on_talk
//
// `name` (optional, unique) lets a mission script find a thing: thing("gate"), place("gate").
// `owner`: number of a player with a start spot, 'bandits' or the name of a village.
// World field `startLayout: 'things'`: the list is the whole start layout – no automatic castle, village centre, serfs
// and heroes (worlds adopted from code). Otherwise the things come on top of the automatic start.

import { BUILDINGS } from './data/buildings.js';
import { UNITS, HERO_IDS } from './data/units.js';
import { emptyStock } from './data/resources.js';
import { OCCUPIED } from './map.js';
import { tileCenter } from './fixed.js';
import { buildingMaxHp } from './systems/techs.js';

export const THING_KINDS = ['building', 'hero', 'serf', 'troop', 'npc'];
export const THING_STATES = ['site', 'ruin'];
/** Most things of one map (also a limit for files from other people). */
export const MAX_THINGS = 1000;
/** Ruins of a map are scenery: they never decay. */
export const RUIN_FOREVER = 0x7fffffff;
export const BANDIT_TEAM = 99;
const VILLAGE_TEAM = 100;
/** Bandit troops this close (tiles, per axis) to a camp guard it without saying so. */
const CAMP_GUARDS = 8;
/** Radius of a bandit camp: guards attack whoever comes closer than r + 3 (as camp() in Python). */
const CAMP_R = 7;

const NAME_RE = /^[A-Za-z][\w-]{0,63}$/;
const LOOK_RE = /^[a-z][\w.-]{0,63}$|^assets\/[\w./-]{1,120}\.glb$/;
const own = (table, key) => typeof key === 'string' && Object.hasOwn(table, key);
const isText = (v) => typeof v === 'string' || (v && typeof v === 'object' && Object.values(v).every((x) => typeof x === 'string'));

/** Slot of a player without castle and computer opponent: bandits or a village. */
export function addSideSlot(sim, p) {
  const id = sim.players.length;
  sim.players.push({
    id, stock: emptyStock(), raw: emptyStock(), taxLevel: 0, techs: new Set(), defeated: false, faith: 0, weatherEnergy: 0, weatherReadyAt: 0,
    unitTier: { sword: 1, spear: 1, bow: 1, lightCav: 1, heavyCav: 1, cannon: 1 }, team: p.kind === 'village' ? VILLAGE_TEAM + id : BANDIT_TEAM, neutral: true,
    // look: 'soldiers' – troops of an opponent without own castle (e.g. outposts), look like soldiers
    ...(p.kind === 'village' ? { village: p.name } : p.look === 'soldiers' ? { soldierLook: true } : {}),
  });
  if (p.kind === 'village') for (const q of sim.players) if (q.id !== id) sim.setDiplomacy(id, q.id, 'neutral');
  return id;
}

/**
 * Problems of a list of things from a file (empty = fine). Positions are checked against the map when placing.
 * @param {any} list @returns {string[]}
 */
export function validateThings(list) {
  if (list === undefined || list === null) return [];
  if (!Array.isArray(list)) return ['world.things must be a list'];
  if (list.length > MAX_THINGS) return [`at most ${MAX_THINGS} things`];
  const out = [], names = new Set();
  for (const [i, t] of list.entries()) {
    const bad = (why) => out.push(`world.things[${i}]: ${why}`);
    if (!t || typeof t !== 'object' || !THING_KINDS.includes(t.kind)) { bad('unknown kind'); continue; }
    if (!Number.isInteger(t.x) || !Number.isInteger(t.y) || t.x < 0 || t.y < 0 || t.x > 4096 || t.y > 4096) bad('x and y must be tiles');
    if (t.name !== undefined && !(typeof t.name === 'string' && NAME_RE.test(t.name))) bad('invalid name');
    else if (t.name !== undefined) { if (names.has(t.name)) bad(`name "${t.name}" twice`); names.add(t.name); }
    if (t.kind !== 'npc' && !(Number.isInteger(t.owner) && t.owner >= 0 && t.owner < 8) && !(typeof t.owner === 'string' && t.owner.length <= 64)) bad('owner missing');
    if (t.kind === 'building') {
      if (!own(BUILDINGS, t.type)) { bad('unknown building'); continue; }
      if (t.level !== undefined && !(Number.isInteger(t.level) && t.level >= 0 && t.level < BUILDINGS[t.type].levels.length)) bad('invalid level');
      if (t.state !== undefined && !THING_STATES.includes(t.state)) bad('invalid state');
      if (t.r !== undefined && !(Number.isInteger(t.r) && t.r >= 0 && t.r <= 64)) bad('invalid radius');
    } else if (t.kind === 'hero') { if (!HERO_IDS.includes(t.hero)) bad('unknown hero'); }
    else if (t.kind === 'troop') {
      if (!own(UNITS, t.def)) { bad('unknown unit'); continue; }
      if (t.soldiers !== undefined && !(Number.isInteger(t.soldiers) && t.soldiers >= 0 && t.soldiers <= 20)) bad('invalid number of soldiers');
      if (t.guards !== undefined && !(typeof t.guards === 'string' && NAME_RE.test(t.guards))) bad('invalid guards');
    } else if (t.kind === 'npc') {
      if (typeof t.name !== 'string') bad('a talk figure needs a name');
      if (typeof t.look !== 'string' || !LOOK_RE.test(t.look) || t.look.includes('..')) bad('invalid look');
      if (t.title !== undefined && !isText(t.title)) bad('title must be a text');
      if (t.speaker !== undefined && !(typeof t.speaker === 'string' && NAME_RE.test(t.speaker))) bad('invalid speaker');
    }
  }
  return out;
}

/** Size of a thing on the map (figures: one tile). */
export function thingSize(sim, t) {
  if (t.kind !== 'building') return { w: 1, h: 1 };
  if (t.state === 'ruin') { const s = t.type === 'villageCenter' ? sim.spots.find((q) => q.x === t.x && q.y === t.y) : null; return { w: s?.w ?? BUILDINGS[t.type].w, h: s?.h ?? BUILDINGS[t.type].h }; }
  return sim.siteSize(t.type, t.x, t.y);
}

/**
 * Create the entity of one thing exactly where it stands. Without `level` the terrain under a building stays as it is
 * (the saved heights are levelled already). What cannot stand there (outside, on another building) is left out.
 * @param {import('./sim.js').Sim} sim @param {any} t
 * @param {{ ownerOf: (o: any) => number, npc?: (t: any) => any, level?: boolean }} ctx ownerOf: −1 = player not in this game
 * @returns {any|null} entity
 */
export function placeThing(sim, t, ctx) {
  const m = sim.map;
  if (!m.inBounds(t.x, t.y)) return null;
  if (t.kind === 'npc') return ctx.npc ? ctx.npc(t) : standNpc(sim, t);
  const owner = ctx.ownerOf(t.owner);
  const ruin = t.kind === 'building' && t.state === 'ruin';
  if (owner < 0 && !ruin) return null;
  const px = tileCenter(t.x), py = tileCenter(t.y);
  if (t.kind === 'building') {
    const { w, h } = thingSize(sim, t);
    if (!m.inBounds(t.x + w - 1, t.y + h - 1)) return null;
    for (let j = t.y; j < t.y + h; j++) for (let i = t.x; i < t.x + w; i++) if (m.flags[m.idx(i, j)] & OCCUPIED) return null;
    if (ruin) {
      const r = { id: sim.nextId++, kind: 'ruin', type: t.type, level: t.level ?? 0, owner: -1, formerOwner: owner, x: t.x, y: t.y, w, h, until: RUIN_FOREVER };
      sim.entities.set(r.id, r);
      m.occupy(r.x, r.y, r.w, r.h, r.id);
      return r;
    }
    const b = sim.createBuilding(owner, t.type, t.x, t.y, t.state !== 'site', { level: ctx.level ? 'always' : 'never' });
    if (b.done && t.level) { b.level = t.level; b.hp = buildingMaxHp(sim, b); }
    return b;
  }
  if (t.kind === 'hero') {
    // A hero the player has anyway moves here, any other one joins
    let h = null;
    for (const e of sim.entities.values()) if (e.kind === 'hero' && e.owner === owner && e.hero === t.hero) { h = e; break; }
    h ??= sim.spawnHero(owner, t.hero);
    h.px = px; h.py = py;
    return h;
  }
  if (t.kind === 'troop') return sim.spawnLeader(owner, t.def, t.x, t.y, t.soldiers ?? UNITS[t.def].soldiers);
  return sim.addSerf(owner, t.x, t.y);
}

/** Talk figure as mere scenery (editor, free game: nobody listens to it there). */
function standNpc(sim, t) {
  const e = { id: sim.nextId++, kind: 'npc', npc: t.name, look: t.look, owner: -1, px: tileCenter(t.x), py: tileCenter(t.y), path: [], talk: false, hp: 1 };
  sim.entities.set(e.id, e);
  return e;
}

/** @returns {(any|null)[]} the entity of every thing (null = not placed) */
export const placeThings = (sim, things, ctx) => things.map((t) => placeThing(sim, t, ctx));

/** Owner resolver: start players by number, bandits and villages by name (−1 = not in this game). */
export const ownerResolver = (sim, players) => (o) => {
  if (Number.isInteger(o)) return o < players ? o : -1;
  if (o === 'bandits') return sim.players.findIndex((p) => p.team === BANDIT_TEAM);
  return sim.players.findIndex((p) => p.village !== undefined && p.village === o);
};

/**
 * Bandit camps among the things: every camp building of the bandits and every other building troops guard by name.
 * @param {any[]} things @param {(any|null)[]} placed entities of placeThings()
 * @returns {{ name: string, id: number, guards: number[], x: number, y: number, r: number, alarm: number }[]}
 */
export function campsOf(things, placed) {
  const camps = [], guarded = new Set(things.filter((t) => t.kind === 'troop' && t.guards).map((t) => t.guards));
  things.forEach((t, i) => {
    const b = placed[i];
    if (b?.kind !== 'building' || t.owner !== 'bandits' || !(t.type === 'banditCamp' || guarded.has(t.name))) return;
    camps.push({ name: t.name ?? `camp${camps.length + 1}`, id: b.id, guards: [], x: b.x + (b.w >> 1), y: b.y + (b.h >> 1), r: t.r ?? CAMP_R, alarm: 0 });
  });
  things.forEach((t, i) => {
    if (t.kind !== 'troop' || t.owner !== 'bandits' || !placed[i]) return;
    let best = t.guards ? camps.find((c) => c.name === t.guards) : null, bd = CAMP_GUARDS + 1;
    if (!t.guards) for (const c of camps) { const d = Math.max(Math.abs(c.x - t.x), Math.abs(c.y - t.y)); if (d < bd) { bd = d; best = c; } }
    if (best) best.guards.push(placed[i].id);
  });
  return camps.filter((c) => c.guards.length);
}

/** Bandits and villages a game without a mission needs for these things: slots like in scenario.players. */
export function sidesOf(things) {
  const out = [];
  if (things.some((t) => t.owner === 'bandits')) out.push({ kind: 'bandits' });
  for (const t of things) if (typeof t.owner === 'string' && t.owner !== 'bandits' && !out.some((s) => s.name === t.owner)) out.push({ kind: 'village', name: t.owner });
  return out;
}

/**
 * Current buildings and figures of a simulation as things (adopting a world built by code). Workers are left out: they
 * come by themselves. Troops of a mission camp keep the building they guard.
 * @param {import('./sim.js').Sim} sim
 */
export function thingsOf(sim) {
  const st = sim.mission?.state, out = [];
  const names = new Map(Object.entries(st?.named ?? {}).map(([n, id]) => [id, n]));
  const ownerName = (o) => { const p = sim.players[o]; return p?.team === BANDIT_TEAM ? 'bandits' : p?.village ?? o; };
  const camps = (st?.camps ?? []).filter((c) => sim.entities.get(c.id)?.kind === 'building');
  for (const c of camps) if (NAME_RE.test(c.name) && !names.has(c.id)) names.set(c.id, c.name);
  const guards = new Map(camps.flatMap((c) => c.guards.map((g) => [g, names.get(c.id)])));
  const tile = (v) => Math.trunc(v / 1000);
  for (const e of sim.entities.values()) {
    const name = names.has(e.id) ? { name: names.get(e.id) } : {};
    if (e.kind === 'building') {
      const camp = camps.find((c) => c.id === e.id);
      out.push({ kind: 'building', type: e.type, x: e.x, y: e.y, owner: ownerName(e.owner), ...(e.level ? { level: e.level } : {}), ...(e.done ? {} : { state: 'site' }), ...(camp ? { r: camp.r } : {}), ...name });
    } else if (e.kind === 'ruin') out.push({ kind: 'building', type: e.type, x: e.x, y: e.y, owner: e.formerOwner >= 0 ? ownerName(e.formerOwner) : 0, state: 'ruin', ...(e.level ? { level: e.level } : {}), ...name });
    else if (e.kind === 'hero') out.push({ kind: 'hero', hero: e.hero, x: tile(e.px), y: tile(e.py), owner: ownerName(e.owner), ...name });
    else if (e.kind === 'unit') out.push({ kind: 'serf', x: tile(e.px), y: tile(e.py), owner: ownerName(e.owner), ...name });
    else if (e.kind === 'leader') out.push({ kind: 'troop', def: e.def, soldiers: e.soldiers.length, x: tile(e.px), y: tile(e.py), owner: ownerName(e.owner), ...(guards.get(e.id) ? { guards: guards.get(e.id) } : {}), ...name });
    else if (e.kind === 'npc') { const n = st?.npcs?.[e.npc]; out.push({ kind: 'npc', look: e.look, x: tile(e.px), y: tile(e.py), name: e.npc, ...(n?.name ? { title: n.name } : {}), ...(n?.speaker ? { speaker: n.speaker } : {}) }); }
  }
  return out;
}

