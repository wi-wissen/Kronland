// World editor tools as operations on a (non-running) simulation.
// Deterministic and without rendering: the UI calls applyEdit() and passes the returned
// events (terrainChanged, natureChanged, nodeDepleted) on to the renderer – as in the game.
//
// Water and rocks follow from the height (as in the map generator): below the water level there is water,
// very steep slopes are rocks. Hence raise/lower instead of "paint water".

import { WATER, CLIFF, OCCUPIED, RESERVED } from '../map.js';
import { CLIFF_SLOPE, PEAK_HEIGHT } from '../mapgen.js';
import { BALANCE } from '../data/balance.js';
import { BUILDINGS } from '../data/buildings.js';
import { RESOURCES } from '../data/resources.js';
import { isqrt } from '../fixed.js';
import { Sim } from '../sim.js';
import { terrainOf, newSpot } from '../world.js';
import { playerSetupOf, scenarioToDef } from '../scripting/scenario.js';
import { sidesOf, thingsOf } from '../things.js';
import { setupThings, pruneBridgeSites, bridgeSiteOk } from './things.js';
import { bridgeheads, setupBridges } from '../systems/bridges.js';
import { BRIDGE_SITES } from '../data/bridges.js';
import { addItem, removeItem, itemAt, setTrack, clearGround, ITEM_KINDS } from '../systems/ground.js';

export const TOOLS = ['raise', 'lower', 'flatten', 'smooth', 'water', 'land', 'forest', 'tree', 'erase', 'pile', 'shaft', 'spot', 'item', 'track',
  'shore', 'river', 'ridge', 'ramp', 'bridge'];
/** Tiles a river or shore brush reaches beyond its radius: the gentle bank */
const BANK = 4;
/** Steepest ramp per tile (cm): figures walk on it and it never counts as rock */
export const RAMP_MAX = 200;
export const MIN_H = -1500, MAX_H = 6000;

const hash = (x, y, s) => {
  let h = (Math.imul(x, 374761393) + Math.imul(y, 668265263) + Math.imul(s, 1442695041)) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return (h ^ (h >>> 16)) >>> 0;
};

/**
 * Apply a tool.
 * @param {import('../sim.js').Sim} sim
 * @param {{ tool: string, x: number, y: number, r?: number, strength?: number, res?: string, amount?: number, seed?: number,
 *   item?: string, level?: number, base?: number, x2?: number, y2?: number }} op item: 'coin' | 'flower' (tool item),
 *   level: track strength 1…max (tool track), base: height at the beginning of the stroke (tool ridge),
 *   x2/y2: other end of a ramp
 * @returns {{ events: any[], changed: boolean, error?: string }}
 */
export function applyEdit(sim, op) {
  const m = sim.map;
  if (op.tool === 'ramp') return ramp(sim, op);
  if (op.tool === 'bridge') return bridgeSite(sim, op);
  const wide = op.tool === 'river' ? BANK : 0;
  const size = Math.max(0, Math.min(12, Math.trunc(op.r ?? 2)));
  const r = wide + Math.max(0, Math.min(12, Math.trunc(op.r ?? 2)));
  const cx = Math.trunc(op.x), cy = Math.trunc(op.y);
  const strength = Math.max(1, Math.min(400, Math.trunc(op.strength ?? 60)));
  const events = [];
  let changed = false;
  const tiles = [];
  for (let y = cy - r; y <= cy + r; y++) for (let x = cx - r; x <= cx + r; x++) {
    if (!m.inBounds(x, y)) continue;
    const d2 = (x - cx) ** 2 + (y - cy) ** 2;
    if (d2 > r * r + r) continue;
    // Falloff towards the edge: centre 1024, edge ~0 (integers)
    const fall = r === 0 ? 1024 : Math.max(0, 1024 - Math.trunc(isqrt(d2 * 1048576) / (r + 1)));
    tiles.push({ x, y, k: m.idx(x, y), fall });
  }
  const building = (k) => { if (!(m.flags[k] & OCCUPIED)) return false; const e = sim.entities.get(m.owner[k]); return e?.kind === 'building' || e?.kind === 'ruin'; };
  const H = m.heights;

  switch (op.tool) {
    case 'raise': case 'lower': case 'water': case 'land': {
      for (const t of tiles) {
        if (building(t.k)) continue;
        let h = H[t.k];
        if (op.tool === 'raise') h += Math.trunc((strength * t.fall) / 1024);
        else if (op.tool === 'lower') h -= Math.trunc((strength * t.fall) / 1024);
        else if (op.tool === 'water') h = Math.min(h, sim.waterLevel - 160 - Math.trunc((120 * t.fall) / 1024));
        else h = Math.max(h, sim.waterLevel + 120);
        h = Math.max(MIN_H, Math.min(MAX_H, h));
        if (h !== H[t.k]) { H[t.k] = h; changed = true; }
      }
      break;
    }
    // Gentle bank: land close to water rises slowly from the water line, the water is shallow there – steep edges disappear
    case 'shore': {
      const water = tiles.filter((t) => !building(t.k)).map((t) => {
        let d = BANK + 1;
        for (let dy = -BANK; dy <= BANK; dy++) for (let dx = -BANK; dx <= BANK; dx++) {
          const w = Math.max(Math.abs(dx), Math.abs(dy));
          if (w < d && m.inBounds(t.x + dx, t.y + dy) && H[m.idx(t.x + dx, t.y + dy)] < sim.waterLevel) d = w;
        }
        const land = d === 0 && [[1, 0], [-1, 0], [0, 1], [0, -1]].some(([dx, dy]) => m.inBounds(t.x + dx, t.y + dy) && H[m.idx(t.x + dx, t.y + dy)] >= sim.waterLevel);
        return { k: t.k, d, land };
      });
      for (const { k, d, land } of water) if (land && H[k] < sim.waterLevel - 140) { H[k] = sim.waterLevel - 140; changed = true; }
      else if (d > 0 && d <= BANK && H[k] > sim.waterLevel + BANK_RISE * d) { H[k] = sim.waterLevel + BANK_RISE * d; changed = true; }
      break;
    }
    // River bed as wide as the brush, on both sides a gentle bank
    case 'river': {
      for (const t of tiles) {
        if (building(t.k)) continue;
        const d = Math.max(0, isqrt(((t.x - cx) ** 2 + (t.y - cy) ** 2) * 10000) - size * 100 - 50); // 1/100 tiles beyond the bed
        const h = d === 0 ? Math.min(H[t.k], sim.waterLevel - 150) : Math.min(H[t.k], sim.waterLevel + 30 + Math.trunc((BANK_RISE * d) / 100));
        if (h !== H[t.k]) { H[t.k] = h; changed = true; }
      }
      break;
    }
    // Mountain ridge: a rocky crest nobody crosses; going over it again does not raise it further
    case 'ridge': {
      const base = Math.trunc(op.base ?? H[m.idx(Math.max(0, Math.min(m.width - 1, cx)), Math.max(0, Math.min(m.height - 1, cy)))]);
      for (const t of tiles) {
        if (building(t.k)) continue;
        const crest = 700 + strength * 10 + (hash(t.x, t.y, op.seed ?? 7) % 180);
        const h = Math.max(H[t.k], Math.min(MAX_H, base + Math.trunc((crest * Math.min(1024, t.fall + 200)) / 1024)));
        if (h !== H[t.k]) { H[t.k] = h; changed = true; }
      }
      break;
    }
    case 'flatten': {
      const target = H[m.idx(Math.max(0, Math.min(m.width - 1, cx)), Math.max(0, Math.min(m.height - 1, cy)))];
      for (const t of tiles) {
        if (building(t.k)) continue;
        const h = H[t.k] + Math.trunc(((target - H[t.k]) * Math.min(1024, t.fall * 2)) / 1024);
        if (h !== H[t.k]) { H[t.k] = h; changed = true; }
      }
      break;
    }
    case 'smooth': {
      const next = tiles.map((t) => {
        let sum = 0, n = 0;
        for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
          if (!m.inBounds(t.x + dx, t.y + dy)) continue;
          sum += H[m.idx(t.x + dx, t.y + dy)]; n++;
        }
        const avg = Math.trunc(sum / n);
        return H[t.k] + Math.trunc(((avg - H[t.k]) * t.fall) / 1024);
      });
      tiles.forEach((t, i) => { if (!building(t.k) && next[i] !== H[t.k]) { H[t.k] = next[i]; changed = true; } });
      break;
    }
    case 'forest': {
      // Sparse forest: deterministically thinned, paths stay free
      const seed = op.seed ?? 7;
      for (const t of tiles) {
        if ((hash(t.x, t.y, seed) & 1023) > 300 + Math.trunc(t.fall / 3)) continue;
        if (!m.rectFree(t.x, t.y, 1, 1)) continue;
        if (sim.addNode('tree', t.x, t.y, 'wood', BALANCE.tree.wood)) changed = true;
      }
      if (changed) events.push({ type: 'natureChanged' });
      return { events, changed };
    }
    case 'tree': {
      // one tree on the tile under the pointer
      if (!m.rectFree(cx, cy, 1, 1) || !sim.addNode('tree', cx, cy, 'wood', BALANCE.tree.wood)) return { events, changed };
      events.push({ type: 'natureChanged' });
      return { events, changed: true };
    }
    case 'erase': {
      for (const t of tiles) {
        // items and tracks under the brush
        if (removeItem(sim, t.x, t.y)) changed = true;
        if (m.tracks[t.k]) { setTrack(m, t.x, t.y, 0); changed = true; }
        const e = sim.entities.get(m.owner[t.k]);
        if (e && (e.kind === 'tree' || e.kind === 'pile')) {
          sim.removeEntity(e);
          if (e.kind === 'pile') m.flags[t.k] &= ~RESERVED;
          events.push({ type: 'nodeDepleted', node: e.id, res: e.res });
          changed = true;
        }
      }
      // Settlement spots and shafts under the brush
      const hit = (s, w, h) => tiles.some((t) => t.x >= s.x && t.x < s.x + w && t.y >= s.y && t.y < s.y + h);
      const drop = (list, w, h) => {
        for (const s of list.filter((q) => hit(q, q.w ?? w, q.h ?? h) && !building(m.idx(q.x, q.y)))) {
          for (let y = s.y; y < s.y + (s.h ?? h); y++) for (let x = s.x; x < s.x + (s.w ?? w); x++) m.flags[m.idx(x, y)] &= ~RESERVED;
          list.splice(list.indexOf(s), 1);
          changed = true;
          events.push({ type: 'natureChanged' });
        }
      };
      drop(sim.spots, BUILDINGS.villageCenter.w, BUILDINGS.villageCenter.h);
      drop(sim.shafts, 3, 3);
      if (changed) m.version++;
      return { events, changed };
    }
    case 'pile': {
      const res = RESOURCES.includes(op.res) ? op.res : 'stone';
      if (!m.walkable(cx, cy) || (m.flags[m.idx(cx, cy)] & RESERVED)) return { events, changed };
      const n = sim.addNode('pile', cx, cy, res, Math.max(1, Math.min(5000, Math.trunc(op.amount ?? BALANCE.pile.amount))));
      if (n) { m.reserve(cx, cy, 1, 1); events.push({ type: 'natureChanged' }); changed = true; }
      return { events, changed };
    }
    case 'item': {
      // one item on the tile under the pointer (dragging lays a row); replaces another item there
      const kind = ITEM_KINDS.includes(op.item) ? op.item : 'coin';
      if (itemAt(m, cx, cy) === kind) return { events, changed };
      if (itemAt(m, cx, cy)) removeItem(sim, cx, cy);
      return { events, changed: addItem(sim, cx, cy, kind) };
    }
    case 'track': {
      // track strength on walkable tiles under the brush (stages in BALANCE.ground.tracks: from 16 footprints in
      // snow, from 48 trodden grass, from 128 an earth path)
      const level = Math.max(1, Math.min(BALANCE.ground.tracks.max, Math.trunc(op.level ?? BALANCE.ground.tracks.max)));
      for (const t of tiles) {
        if (!m.walkable(t.x, t.y) || m.tracks[t.k] === level) continue;
        setTrack(m, t.x, t.y, level);
        changed = true;
      }
      return { events, changed };
    }
    case 'shaft': case 'spot': {
      const w = op.tool === 'shaft' ? 3 : BUILDINGS.villageCenter.w;
      const x = cx - (w >> 1), y = cy - (w >> 1);
      if (!m.rectFree(x - 1, y - 1, w + 2, w + 2)) return { events, changed };
      if (op.tool === 'spot' && m.slope(x, y, w, w) > BALANCE.maxSlope) return { events, changed };
      m.reserve(x, y, w, w);
      if (op.tool === 'shaft') sim.shafts.push({ x, y, res: ['stone', 'iron', 'clay', 'sulfur'].includes(op.res) ? op.res : 'stone' });
      else sim.spots.push(newSpot(x, y));
      events.push({ type: 'natureChanged' });
      return { events, changed: true };
    }
    default: return { events, changed };
  }

  if (changed) {
    const x0 = cx - r - 1, y0 = cy - r - 1, w = 2 * r + 3;
    deriveFlags(sim, x0, y0, w, w, events);
    if (pruneBridgeSites(sim)) events.push({ type: 'natureChanged' });
    m.heightVersion++;
    m.version++;
    events.push({ type: 'terrainChanged', x: x0 - 1, y: y0 - 1, w: w + 2, h: w + 2 });
  }
  return { events, changed };
}

/** Rise of a bank per tile (cm): below the limit for rocks */
const BANK_RISE = 150;

/** Even way between two points: the height runs evenly from one end to the other, `r` tiles to each side. */
function ramp(sim, op) {
  const m = sim.map, H = m.heights, events = [], r = Math.max(1, Math.min(8, Math.trunc(op.r ?? 1)));
  const ax = Math.trunc(op.x), ay = Math.trunc(op.y), bx = Math.trunc(op.x2 ?? op.x), by = Math.trunc(op.y2 ?? op.y);
  const none = (error) => ({ events, changed: false, error });
  if (!m.inBounds(ax, ay) || !m.inBounds(bx, by)) return none('editor.err.ramp');
  const dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy;
  if (l2 < 4) return none('editor.err.ramp');
  const ha = Math.max(sim.waterLevel + 60, H[m.idx(ax, ay)]), hb = Math.max(sim.waterLevel + 60, H[m.idx(bx, by)]);
  if (Math.abs(hb - ha) > RAMP_MAX * isqrt(l2)) return none('editor.err.rampSteep');
  // the even way plus two tiles in which its sides run out
  const reach = r + 2, x0 = Math.min(ax, bx) - reach, y0 = Math.min(ay, by) - reach, x1 = Math.max(ax, bx) + reach, y1 = Math.max(ay, by) + reach;
  let changed = false;
  for (let y = Math.max(0, y0); y <= Math.min(m.height - 1, y1); y++) for (let x = Math.max(0, x0); x <= Math.min(m.width - 1, x1); x++) {
    const k = m.idx(x, y);
    if (m.flags[k] & OCCUPIED) { const e = sim.entities.get(m.owner[k]); if (e?.kind === 'building' || e?.kind === 'ruin') continue; }
    const t = Math.max(0, Math.min(1024, Math.trunc((((x - ax) * dx + (y - ay) * dy) * 1024) / l2)));
    const ox = x * 1024 - (ax * 1024 + t * dx), oy = y * 1024 - (ay * 1024 + t * dy);
    const d = isqrt(Math.trunc((ox * ox + oy * oy) / 1024)); // distance to the line, 32 = 1 tile
    if (d > reach * 32) continue;
    const want = ha + Math.trunc(((hb - ha) * t) / 1024), side = Math.min(64, Math.max(0, d - r * 32));
    const h = want + Math.trunc(((H[k] - want) * side) / 96);
    if (h !== H[k]) { H[k] = h; changed = true; }
  }
  if (changed) {
    deriveFlags(sim, x0 - 1, y0 - 1, x1 - x0 + 3, y1 - y0 + 3, events);
    if (pruneBridgeSites(sim)) events.push({ type: 'natureChanged' });
    m.heightVersion++;
    m.version++;
    events.push({ type: 'terrainChanged', x: x0 - 2, y: y0 - 2, w: x1 - x0 + 5, h: y1 - y0 + 5 });
  }
  return { events, changed };
}

/**
 * Shortest straight crossing next to the tile, null without one.
 * @param {import('../map.js').TileMap} m @param {number} cx @param {number} cy
 * @returns {{ x: number, y: number, w: number, h: number }|null}
 */
export function findBridgeSite(m, cx, cy) {
  const water = (x, y) => m.inBounds(x, y) && !!(m.flags[m.idx(x, y)] & WATER);
  let best = null;
  for (const across of [0, -1]) for (const flip of [false, true]) {
    // both lanes of the crossing, from bank to bank
    const at = (k, lane) => (flip ? water(cx + across + lane, k) : water(k, cy + across + lane));
    const c = flip ? cy : cx;
    if (!at(c, 0) && !at(c, 1)) continue;
    let a = c, b = c;
    while (c - a <= BRIDGE_SITES.maxLen && (at(a - 1, 0) || at(a - 1, 1))) a--;
    while (b - c <= BRIDGE_SITES.maxLen && (at(b + 1, 0) || at(b + 1, 1))) b++;
    const len = b - a + 1, s = flip ? { x: cx + across, y: a, w: 2, h: len } : { x: a, y: cy + across, w: len, h: 2 };
    if (len < BRIDGE_SITES.minLen || len > BRIDGE_SITES.maxLen || (best && best.len <= len) || !bridgeSiteOk(m, s)) continue;
    best = { s, len };
  }
  return best?.s ?? null;
}

/** Bridge site at the crossing next to the tile. */
function bridgeSite(sim, op) {
  const m = sim.map, s = findBridgeSite(m, Math.trunc(op.x), Math.trunc(op.y));
  if (!s) return { events: [], changed: false, error: 'editor.err.bridge' };
  const near = (sim.bridgeSites ?? []).some((q) => s.x < q.x + q.w + 1 && q.x < s.x + s.w + 1 && s.y < q.y + q.h + 1 && q.y < s.y + s.h + 1);
  const taken = bridgeheads(s).some(([x, y]) => { const k = m.idx(x, y), e = sim.entities.get(m.owner[k]); return (m.flags[k] & RESERVED) || e?.kind === 'building' || e?.kind === 'ruin'; });
  if (near || taken) return { events: [], changed: false, error: 'err.spotTaken' };
  setupBridges(sim, [...(sim.bridgeSites ?? []), s]);
  return { events: [{ type: 'natureChanged' }], changed: true };
}

/**
 * Derive water and rocks from the height (as in mapgen). Trees and piles on new water/rocks disappear.
 */
export function deriveFlags(sim, x0, y0, w, h, events = []) {
  const m = sim.map, H = m.heights, S = m.width;
  let nature = false;
  for (let y = Math.max(0, y0); y < Math.min(m.height, y0 + h); y++) {
    for (let x = Math.max(0, x0); x < Math.min(S, x0 + w); x++) {
      const k = y * S + x;
      let f = m.flags[k] & ~(WATER | CLIFF);
      if (H[k] < sim.waterLevel) f |= WATER;
      else {
        const hl = H[y * S + Math.max(0, x - 1)], hr = H[y * S + Math.min(S - 1, x + 1)];
        const hu = H[Math.max(0, y - 1) * S + x], hd = H[Math.min(m.height - 1, y + 1) * S + x];
        const g = Math.max(Math.abs(hr - hl), Math.abs(hd - hu));
        if (g > 2 * CLIFF_SLOPE || H[k] > sim.waterLevel + PEAK_HEIGHT) f |= CLIFF;
      }
      if ((f & (WATER | CLIFF)) && (f & OCCUPIED)) {
        const e = sim.entities.get(m.owner[k]);
        if (e && (e.kind === 'tree' || e.kind === 'pile')) {
          sim.removeEntity(e);
          f = (f & ~OCCUPIED) & ~(e.kind === 'pile' ? RESERVED : 0);
          events.push({ type: 'nodeDepleted', node: e.id, res: e.res });
          nature = true;
        } else continue; // building: area stays as it is
      }
      m.flags[k] = f | (m.flags[k] & OCCUPIED);
      // no items and tracks on water and rocks
      if ((f & (WATER | CLIFF)) && (m.tracks[k] || m.items.has(k))) clearGround(m, k);
    }
  }
  return nature;
}

/** Items and tracks of the map for undo/redo of the editor. */
export function groundSnapshot(map) {
  return { items: [...map.items], tracks: map.tracks.slice() };
}

/** Restore items and tracks (after the trees and piles: a node on a tile would take the item away). */
export function restoreGround(map, snap) {
  map.items = new Map(snap.items);
  map.tracks.set(snap.tracks);
  map.groundVersion++;
}

/** Infos about a tile for the editor's status line. */
export function tileInfo(sim, x, y) {
  const m = sim.map;
  if (!m.inBounds(x, y)) return null;
  const k = m.idx(x, y), f = m.flags[k];
  const e = (f & OCCUPIED) ? sim.entities.get(m.owner[k]) : null;
  return {
    x, y, h: m.heights[k],
    kind: f & CLIFF ? 'cliff' : f & WATER ? 'water' : e ? (e.kind === 'building' ? 'building' : e.kind) : (f & RESERVED ? 'reserved' : m.items.get(k) ?? (m.tracks[k] ? 'track' : 'free')),
    res: e?.res ?? null,
    track: m.tracks[k],
  };
}

/**
 * Preview simulation for the editor: world and players of the scenario, without scripts and without fog.
 * It never runs (no step), it is only edited and drawn.
 * @param {any} scenario
 */
export function editorSim(scenario) {
  const def = scenarioToDef(scenario);
  const real = def.players.filter((p) => p.kind !== 'bandits' && p.kind !== 'village');
  const things = def.world.things ?? [], ownStart = def.world.startLayout === 'things';
  const heroes = real.map((p) => (ownStart ? null : p.heroes ?? p.hero ?? null));
  const sim = new Sim({
    seed: def.seed ?? 1,
    size: def.size,
    players: real.length,
    heroes,
    teams: real.map((p, i) => p.team ?? i),
    world: { ...def.world, things: null, size: def.world.size ?? def.size },
    playerSetup: playerSetupOf(def, ownStart),
    fog: false,
  });
  // Bandits always have their slot here: the first bandit placed adds them to the players of the scenario
  const sides = [def.players.find((p) => p.kind === 'bandits') ?? { kind: 'bandits' }, ...def.players.filter((p) => p.kind === 'village')];
  for (const s of sidesOf(things)) if (s.kind === 'village' && !sides.some((q) => q.name === s.name)) sides.push(s);
  setupThings(sim, things, { real: real.length, heroes, ownStart, sides });
  return sim;
}

/**
 * Apply the edited map to the scenario: world.terrain and world.things. A simulation without editor data (preview of a
 * world built by code) gives all its buildings and figures: they are the whole start layout then.
 * @returns {any} new scenario object
 */
export function withTerrain(scenario, sim) {
  const terrain = terrainOf(sim);
  const { base, seed, size, width, height, things: _things, startLayout: _layout, ...rest } = scenario.world ?? {};
  void base; void width; void height;
  if (rest.starts?.length) rest.starts = terrain.starts.map((p) => ({ x: p.x, y: p.y }));
  const things = sim.things ? sim.things.map((t) => ({ ...t })) : thingsOf(sim);
  const ownStart = sim.things ? sim.editor.ownStart : true;
  return { ...scenario, world: { ...rest, seed, size: size ?? terrain.w, base: 'terrain', terrain, ...(things.length ? { things } : {}), ...(ownStart ? { startLayout: 'things' } : {}) } };
}
