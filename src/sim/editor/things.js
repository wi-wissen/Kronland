// World editor: place, select, move, change and remove buildings, figures, trees, piles and sites on the preview
// simulation. The data of the map are `sim.things` (src/sim/things.js); `sim.thingIds` holds the entity of each one.
// applyThing() is the counterpart of applyEdit(): it checks the place, changes the simulation and returns the events.

import { WATER, CLIFF, OCCUPIED, RESERVED } from '../map.js';
import { BUILDINGS } from '../data/buildings.js';
import { BALANCE } from '../data/balance.js';
import { toTile } from '../fixed.js';
import { bridgeheads, checkBridgeSite, setupBridges } from '../systems/bridges.js';
import { MAX_THINGS, addSideSlot, ownerResolver, placeThing, thingSize } from '../things.js';
import { itemAt } from '../systems/ground.js';

/**
 * Give the preview simulation its things: slots for bandits and villages, then the entities.
 * @param {import('../sim.js').Sim} sim
 * @param {any[]} things @param {{ real: number, heroes: any[], ownStart: boolean, sides: any[] }} o
 */
export function setupThings(sim, things, o) {
  sim.editor = { real: o.real, heroes: o.heroes.map((h) => [].concat(h ?? [])), ownStart: o.ownStart };
  for (const s of o.sides) addSideSlot(sim, s);
  loadThings(sim, things);
}

const ctxOf = (sim, level = false) => ({ ownerOf: ownerResolver(sim, sim.editor.real), level });

/** Place a list anew (loading, undo): the old entities are gone already. */
export function loadThings(sim, things) {
  sim.things = things.map((t) => ({ ...t }));
  sim.thingIds = sim.things.map((t) => placeThing(sim, t, ctxOf(sim))?.id ?? 0);
}

/** Remove the entities of all things (before undo restores terrain and things). */
export function dropThings(sim) {
  for (let i = sim.things.length - 1; i >= 0; i--) dropEntity(sim, i);
  sim.things = [];
  sim.thingIds = [];
}

/** Remove the entity of a thing; a hero the player has anyway goes back to the castle. */
function dropEntity(sim, i) {
  const t = sim.things[i], e = sim.entities.get(sim.thingIds[i]);
  sim.thingIds[i] = 0;
  if (!e) return;
  if (e.kind === 'leader') for (const s of e.soldiers) sim.entities.delete(s);
  sim.removeEntity(e);
  if (t.kind === 'hero' && sim.editor.heroes[e.owner]?.includes(t.hero)) sim.spawnHero(e.owner, t.hero);
}

/** Top-left tile for a building whose middle is under the pointer; mines, village centres and bridges snap to their site. */
export function buildingAt(sim, type, x, y) {
  const def = BUILDINGS[type];
  const list = def.placement === 'settlement' ? sim.spots.map((s) => ({ x: s.x, y: s.y, w: s.w, h: s.h }))
    : def.placement === 'shaft' ? sim.shafts.filter((s) => s.res === def.shaftResource).map((s) => ({ x: s.x, y: s.y, w: 3, h: 3 }))
      : def.placement === 'bridge' ? sim.bridgeSites ?? [] : [];
  let best = null, bd = 9;
  for (const s of list) {
    const dx = Math.max(s.x - x, 0, x - (s.x + s.w - 1)), dy = Math.max(s.y - y, 0, y - (s.y + s.h - 1)), d = dx * dx + dy * dy;
    if (d < bd) { bd = d; best = s; }
  }
  return best ? { x: best.x, y: best.y } : { x: x - (def.w >> 1), y: y - (def.h >> 1) };
}

/**
 * May the thing stand there? The rules of the simulation without cost, technology and campaign locks.
 * @param {number} [self] index of the thing itself when it moves (its own area counts as free)
 * @returns {string|null} code err.* or null
 */
export function checkThing(sim, t, self = -1) {
  const m = sim.map, mine = self >= 0 ? sim.thingIds[self] : 0;
  if (t.kind !== 'building') {
    if (!m.walkable(t.x, t.y) || (m.flags[m.idx(t.x, t.y)] & WATER)) return 'err.notFree';
    return sim.things.some((q, i) => i !== self && q.kind !== 'building' && q.x === t.x && q.y === t.y) ? 'err.notFree' : null;
  }
  const def = BUILDINGS[t.type], { w, h } = thingSize(sim, t);
  if (def.placement === 'bridge') { if (t.state) return 'err.bridgeSiteOnly'; const e = checkBridgeSite(sim, t.x, t.y); if (e) return e; return null; }
  const site = def.placement === 'settlement' ? sim.spots.some((s) => s.x === t.x && s.y === t.y)
    : def.placement === 'shaft' ? sim.shafts.some((s) => s.x === t.x && s.y === t.y && s.res === def.shaftResource) : false;
  // Ruins are scenery: they need no site
  if (!site && def.placement !== 'free' && t.state !== 'ruin') return def.placement === 'shaft' ? 'err.shaftOnly' : 'err.settlementOnly';
  if (t.x < 1 || t.y < 1 || t.x + w > m.width - 1 || t.y + h > m.height - 1) return 'err.notFree';
  for (let j = t.y; j < t.y + h; j++) for (let i = t.x; i < t.x + w; i++) {
    const k = m.idx(i, j), f = m.flags[k];
    if (f & (WATER | CLIFF)) return 'err.notFree';
    if ((f & OCCUPIED) && !(mine && m.owner[k] === mine)) return site ? 'err.spotTaken' : 'err.notFree';
    if ((f & RESERVED) && !site) return 'err.notFree';
  }
  return !site && m.slope(t.x, t.y, w, h) > BALANCE.maxSlope ? 'err.tooSteep' : null;
}

/** Free name for a new thing: figure1, figure2 … */
export function freeName(sim, base) {
  let n = 1;
  while (sim.things.some((t) => t.name === `${base}${n}`)) n++;
  return `${base}${n}`;
}

/**
 * What is on a tile, for selecting: a thing, a node (tree, pile), an item, a castle of the automatic start, a site – or null.
 * @param {number} [entity] entity under the pointer (renderer), wins over the tile
 * @returns {{ type: 'thing', i: number } | { type: 'node', x: number, y: number } | { type: 'start', p: number }
 *   | { type: 'spot'|'shaft'|'bridge'|'item', x: number, y: number } | null}
 */
export function pickTarget(sim, x, y, entity = 0) {
  const m = sim.map;
  const byId = entity ? sim.thingIds.indexOf(entity) : -1;
  if (byId >= 0) return { type: 'thing', i: byId };
  if (!m.inBounds(x, y)) return null;
  const inRect = (s, w, h) => x >= s.x && x < s.x + w && y >= s.y && y < s.y + h;
  const figure = sim.things.findIndex((t) => t.kind !== 'building' && t.x === x && t.y === y);
  if (figure >= 0) return { type: 'thing', i: figure };
  const house = sim.things.findIndex((t) => { if (t.kind !== 'building') return false; const s = thingSize(sim, t); return inRect(t, s.w, s.h); });
  if (house >= 0) return { type: 'thing', i: house };
  const e = sim.entities.get(m.owner[m.idx(x, y)]) ?? (entity ? sim.entities.get(entity) : null);
  if (e?.kind === 'tree' || e?.kind === 'pile') return { type: 'node', x: e.x, y: e.y };
  if (e && e.owner >= 0 && e.owner < sim.editor.real) return e.kind === 'hero' ? { type: 'hero', owner: e.owner, hero: e.hero, x: toTile(e.px), y: toTile(e.py) } : { type: 'start', p: e.owner };
  if (itemAt(m, x, y)) return { type: 'item', x, y };
  const spot = sim.spots.find((s) => inRect(s, s.w, s.h));
  if (spot) return { type: 'spot', x: spot.x, y: spot.y };
  const shaft = sim.shafts.find((s) => inRect(s, 3, 3));
  if (shaft) return { type: 'shaft', x: shaft.x, y: shaft.y };
  const bridge = (sim.bridgeSites ?? []).find((s) => inRect(s, s.w, s.h));
  return bridge ? { type: 'bridge', x: bridge.x, y: bridge.y } : null;
}

/** Area of a target in tiles (selection frame), null when it is gone. */
export function targetRect(sim, target) {
  if (!target) return null;
  if (target.type === 'thing') { const t = sim.things[target.i]; return t ? { x: t.x, y: t.y, ...thingSize(sim, t) } : null; }
  if (target.type === 'start') { const s = sim.starts[target.p]; return s ? { x: s.x - 2, y: s.y - 2, w: 5, h: 5 } : null; }
  if (target.type === 'node' || target.type === 'hero' || target.type === 'item') return { x: target.x, y: target.y, w: 1, h: 1 };
  const s = siteOf(sim, target);
  return s ? { x: s.x, y: s.y, w: s.w ?? 3, h: s.h ?? 3 } : null;
}

const listOf = (sim, type) => (type === 'spot' ? sim.spots : type === 'shaft' ? sim.shafts : sim.bridgeSites ?? []);
const siteOf = (sim, t) => listOf(sim, t.type).find((s) => s.x === t.x && s.y === t.y) ?? null;
const nodeAt = (sim, x, y) => { const e = sim.entities.get(sim.map.owner[sim.map.idx(x, y)]); return e && (e.kind === 'tree' || e.kind === 'pile') ? e : null; };

function setReserved(m, s, w, h, on) {
  for (let y = s.y; y < s.y + h; y++) for (let x = s.x; x < s.x + w; x++) { const k = m.idx(x, y); if (on) m.flags[k] |= RESERVED; else m.flags[k] &= ~RESERVED; }
}

/** Remove a bridge site: its bridgeheads become normal ground again. */
function dropBridgeSite(sim, s) {
  sim.bridgeSites = sim.bridgeSites.filter((q) => q !== s);
  for (const [x, y] of bridgeheads(s)) if (sim.map.inBounds(x, y)) sim.map.flags[sim.map.idx(x, y)] &= ~RESERVED;
  // Heads shared with another site stay reserved
  setupBridges(sim, sim.bridgeSites);
}

/** Straight crossing over water with solid ground at both ends. */
export function bridgeSiteOk(m, s) {
  if (s.x < 1 || s.y < 1 || s.x + s.w > m.width - 1 || s.y + s.h > m.height - 1) return false;
  for (let y = s.y; y < s.y + s.h; y++) for (let x = s.x; x < s.x + s.w; x++) if (!(m.flags[m.idx(x, y)] & WATER)) return false;
  return bridgeheads(s).every(([x, y]) => m.inBounds(x, y) && !(m.flags[m.idx(x, y)] & (WATER | CLIFF)));
}

/** Bridge sites that are no longer over water (terrain changed) disappear. @returns {boolean} */
export function pruneBridgeSites(sim) {
  const bad = (sim.bridgeSites ?? []).filter((s) => !bridgeSiteOk(sim.map, s));
  for (const s of bad) dropBridgeSite(sim, s);
  return bad.length > 0;
}

/**
 * Apply an operation to things, trees, piles and sites.
 *   { op: 'add', thing, level? }              a new thing; level: false leaves the ground as it is (pasting)
 *   { op: 'move', target, x, y }              x/y: new tile (building: top-left)
 *   { op: 'change', target, patch }           properties; a value `undefined` removes the field
 *   { op: 'remove', target }
 * @returns {{ events: any[], changed: boolean, error: string|null, target: any }} target: the thing afterwards
 */
export function applyThing(sim, op) {
  const before = sim.events.length, r = run(sim, op);
  const events = sim.events.splice(before);
  if (r.error) return { events, changed: false, error: r.error, target: op.target ?? null };
  sim.map.version++;
  return { events: [...events, ...(r.events ?? [])], changed: true, error: null, target: r.target ?? null };
}

const fail = (error) => ({ error });

function run(sim, op) {
  const m = sim.map, t = op.target;
  if (op.op === 'add') {
    if (sim.things.length >= MAX_THINGS) return fail('editor.err.tooMany');
    const thing = clean(op.thing);
    if (thing.kind === 'npc' && !thing.name) thing.name = freeName(sim, 'figure');
    if (thing.name && sim.things.some((q) => q.name === thing.name)) return fail('editor.err.nameTaken');
    const err = checkThing(sim, thing);
    if (err) return fail(err);
    const e = placeThing(sim, thing, ctxOf(sim, op.level !== false));
    if (!e) return fail('err.notFree');
    sim.things.push(thing);
    sim.thingIds.push(e.id);
    return { target: { type: 'thing', i: sim.things.length - 1 } };
  }
  if (!t) return fail('err.notFree');
  if (t.type === 'hero' && op.op === 'move') return run(sim, { op: 'add', thing: { kind: 'hero', hero: t.hero, x: op.x, y: op.y, owner: t.owner } });
  if (t.type === 'thing') {
    const old = sim.things[t.i];
    if (!old) return fail('err.notFree');
    if (op.op === 'remove') {
      dropEntity(sim, t.i);
      sim.things.splice(t.i, 1);
      sim.thingIds.splice(t.i, 1);
      return { target: null };
    }
    const next = clean(op.op === 'move' ? { ...old, x: op.x, y: op.y } : { ...old, ...op.patch });
    if (next.kind === 'npc' && !next.name) return fail('editor.err.name');
    if (next.name && !/^[A-Za-z][\w-]{0,63}$/.test(next.name)) return fail('editor.err.name');
    if (next.name && sim.things.some((q, i) => i !== t.i && q.name === next.name)) return fail('editor.err.nameTaken');
    const err = checkThing(sim, next, t.i);
    if (err) return fail(err);
    dropEntity(sim, t.i);
    const e = placeThing(sim, next, ctxOf(sim, next.x !== old.x || next.y !== old.y));
    if (!e) { sim.thingIds[t.i] = placeThing(sim, old, ctxOf(sim))?.id ?? 0; return fail('err.notFree'); }
    sim.things[t.i] = next;
    sim.thingIds[t.i] = e.id;
    if (next.name !== old.name && old.name) for (const q of sim.things) if (q.guards === old.name) { if (next.name) q.guards = next.name; else delete q.guards; }
    // Castle of a map whose things are the whole start: the start spot goes with it
    if (next.type === 'headquarters' && Number.isInteger(next.owner)) sim.starts[next.owner] = { x: next.x + 2, y: next.y + 2 };
    return { target: t };
  }
  if (t.type === 'node') {
    const e = nodeAt(sim, t.x, t.y);
    if (!e) return fail('err.notFree');
    if (op.op === 'change') { e.amount = Math.max(1, Math.min(5000, Math.trunc(op.patch.amount ?? e.amount))); if (op.patch.res && e.kind === 'pile') e.res = op.patch.res; return { target: t, events: [{ type: 'natureChanged' }] }; }
    if (op.op === 'move' && (!m.rectFree(op.x, op.y, 1, 1))) return fail('err.notFree');
    sim.removeEntity(e);
    if (e.kind === 'pile') m.flags[m.idx(t.x, t.y)] &= ~RESERVED;
    const events = [{ type: 'nodeDepleted', node: e.id, res: e.res }];
    if (op.op === 'remove') return { target: null, events };
    sim.addNode(e.kind, op.x, op.y, e.res, e.amount);
    if (e.kind === 'pile') m.reserve(op.x, op.y, 1, 1);
    return { target: { type: 'node', x: op.x, y: op.y }, events: [...events, { type: 'natureChanged' }] };
  }
  if (t.type === 'item' && op.op === 'remove') { m.items.delete(m.idx(t.x, t.y)); m.groundVersion++; return { target: null }; }
  const s = siteOf(sim, t);
  if (!s) return fail('err.notFree');
  const events = [{ type: 'natureChanged' }];
  if (t.type === 'bridge') {
    if (op.op !== 'remove') return fail('err.bridgeSiteOnly');
    if (sim.things.some((q) => q.type === 'bridge' && q.x === s.x && q.y === s.y)) return fail('err.spotTaken');
    dropBridgeSite(sim, s);
    return { target: null, events };
  }
  const w = s.w ?? 3, h = s.h ?? 3;
  if (op.op === 'change') { if (t.type === 'shaft' && op.patch.res) s.res = op.patch.res; return { target: t, events }; }
  if (m.flags[m.idx(s.x, s.y)] & OCCUPIED) return fail('err.spotTaken');
  setReserved(m, s, w, h, false);
  if (op.op === 'remove') { const l = listOf(sim, t.type); l.splice(l.indexOf(s), 1); return { target: null, events }; }
  const ok = m.rectFree(op.x, op.y, w, h) && (t.type === 'shaft' || m.slope(op.x, op.y, w, h) <= BALANCE.maxSlope);
  if (ok) { s.x = op.x; s.y = op.y; }
  setReserved(m, s, w, h, true);
  return ok ? { target: { type: t.type, x: s.x, y: s.y }, events } : fail('err.notFree');
}

/** Copy without empty fields (they would only bloat the file). */
function clean(t) {
  const o = {};
  for (const [k, v] of Object.entries(t)) if (v !== undefined && v !== null && v !== '') o[k] = v;
  if (o.level === 0) delete o.level;
  return o;
}
