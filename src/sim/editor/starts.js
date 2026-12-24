// World editor: start spots and players in the data of a map (empty map, move, add and remove a start). The castle, its
// village centre and the serfs come from the start spot when the world is built, so the editor builds the world anew
// afterwards (EditorView.replaceWorld).

import { WATER, CLIFF, OCCUPIED, RESERVED } from '../map.js';
import { BUILDINGS } from '../data/buildings.js';
import { BALANCE } from '../data/balance.js';
import { emptyScenario } from '../scripting/scenario.js';
import { flatWorld, toB64 } from '../world.js';

/** Is the area free for a castle or village centre? Trees and piles are cleared, buildings of the same start do not count. */
function siteFree(sim, p, x, y, w, h) {
  const m = sim.map;
  if (x < 1 || y < 1 || x + w > m.width - 1 || y + h > m.height - 1) return false;
  for (let j = y; j < y + h; j++) for (let i = x; i < x + w; i++) {
    const k = m.idx(i, j);
    if (m.flags[k] & (WATER | CLIFF)) return false;
    const e = (m.flags[k] & OCCUPIED) ? sim.entities.get(m.owner[k]) : null;
    if (e && e.kind !== 'tree' && e.kind !== 'pile' && (e.owner !== p || sim.thingIds.includes(e.id))) return false;
  }
  return true;
}

/**
 * Start spot of player p to tile (x,y), the middle of the castle. Its settlement spot goes along if it fits there.
 * @param {any} scenario scenario with the current terrain (withTerrain) @param {import('../sim.js').Sim} sim its simulation
 * @returns {{ scenario?: any, error?: string }}
 */
export function moveStart(scenario, sim, p, x, y) {
  const old = sim.starts[p];
  if (!siteFree(sim, p, x - 2, y - 2, 5, 5)) return { error: 'err.notFree' };
  const s = JSON.parse(JSON.stringify(scenario)), t = s.world.terrain, vc = BUILDINGS.villageCenter;
  if (sim.map.slope(x - 2, y - 2, 5, 5) > 2 * BALANCE.maxSlope) return { error: 'err.tooSteep' };
  const cleared = [{ x: x - 3, y: y - 3, w: 7, h: 7 }];
  const spot = old && t.features.find((f) => f.kind === 'spot' && sim.isOwnStartSpot(f, old));
  if (spot) {
    const nx = spot.x + x - old.x, ny = spot.y + y - old.y, w = spot.w ?? vc.w, h = spot.h ?? vc.h;
    const taken = t.features.some((f) => (f.kind === 'spot' || f.kind === 'shaft') && f !== spot && nx < f.x + (f.w ?? 3) && f.x < nx + w && ny < f.y + (f.h ?? 3) && f.y < ny + h);
    if (!taken && siteFree(sim, p, nx, ny, w, h) && sim.map.slope(nx, ny, w, h) <= BALANCE.maxSlope) { spot.x = nx; spot.y = ny; cleared.push({ x: nx, y: ny, w, h }); }
  }
  const inside = (f) => cleared.some((r) => f.x >= r.x && f.x < r.x + r.w && f.y >= r.y && f.y < r.y + r.h);
  t.features = t.features.filter((f) => f === spot || f.kind === 'shaft' || f.kind === 'spot' || !inside(f));
  while (t.starts.length <= p) t.starts.push({ x: 8, y: 8 });
  t.starts[p] = { x, y };
  s.world.starts = t.starts.map((q) => ({ x: q.x, y: q.y }));
  return { scenario: s };
}

/** Settlement spot next to a castle (as on random maps): beside it, on the side with more room. */
const spotBeside = (p, w) => ({ kind: 'spot', x: p.x < w / 2 ? p.x + 4 : p.x - 8, y: p.y - 2, w: BUILDINGS.villageCenter.w, h: BUILDINGS.villageCenter.h });

/**
 * Empty map for free games: flat meadow, per player a castle with its village centre, a wood and the first deposits,
 * the same distances for everybody.
 * @param {{ size?: number, players?: number }} [o]
 */
export function emptyMap(o = {}) {
  const size = o.size ?? 64, n = Math.max(2, Math.min(4, o.players ?? 2)), world = flatWorld(size, size, n);
  const features = [], middle = size >> 1;
  world.starts.forEach((p) => {
    features.push(spotBeside(p, size));
    // towards the middle of the map: trees and piles, for every corner at the same place
    const sx = p.x < middle ? 1 : -1, sy = p.y < middle ? 1 : -1;
    for (let j = 0; j < 4; j++) for (let i = 0; i < 6; i++) if ((i * 7 + j * 5) % 3) features.push({ kind: 'tree', x: p.x + sx * (i - 3), y: p.y + sy * (7 + j) });
    ['clay', 'stone', 'iron', 'sulfur'].forEach((res, i) => features.push({ kind: 'pile', x: p.x + sx * (4 + i * 2), y: p.y + sy * 7, res, amount: BALANCE.pile.amount }));
  });
  const T = { w: size, h: size, waterLevel: world.waterLevel, heights: toB64(world.map.heights), flags: toB64(world.map.flags), features, starts: world.starts.map((s) => ({ x: s.x, y: s.y })), leveled: true };
  return mapScenario({ base: 'terrain', size, fog: true, places: {}, terrain: T }, n);
}

/** Random map as a starting point for an own one. */
export const randomMap = ({ size = 96, players = 2, seed = 1 } = {}) => mapScenario({ base: 'generate', seed, size, fog: true, places: {} }, players);

const HEROES = ['nelia', 'malvor', 'taran', 'orrin'];
/** Scenario of kind "map": no code, only the map; played as a free game (src/sim/ownMap.js). */
function mapScenario(world, n) {
  const s = emptyScenario();
  const players = [{ kind: 'human', hero: 'nelia', hq: true }];
  for (let p = 1; p < n; p++) players.push({ kind: 'ai', hero: HEROES[p % 4], hq: true, difficulty: 'normal' });
  return { ...s, id: 'my-map', kind: 'map', title: { de: 'Meine Karte', en: 'My map' }, world, players, sections: [] };
}

/** Real players (with a start spot) of a scenario. */
export const isReal = (p) => p.kind !== 'bandits' && p.kind !== 'village';

/**
 * One more player with a start spot: as far away from the others as possible, on level ground, with a settlement spot.
 * @param {any} scenario scenario with the current terrain @param {import('../sim.js').Sim} sim
 * @returns {{ scenario?: any, error?: string }}
 */
export function addStart(scenario, sim, player) {
  const m = sim.map, vc = BUILDINGS.villageCenter;
  let best = null, bd = -1;
  const level = (x, y, w, h) => m.rectFree(x, y, w, h, WATER | CLIFF | RESERVED) && m.slope(x, y, w, h) <= BALANCE.maxSlope;
  const things = sim.things ?? [];
  for (let y = 8; y < m.height - 8; y += 2) for (let x = 8; x < m.width - 8; x += 2) {
    let d = Math.min(x, y, m.width - 1 - x, m.height - 1 - y) < 8 ? 0 : 1;
    let far = 1e9;
    for (const s of sim.starts) far = Math.min(far, (s.x - x) ** 2 + (s.y - y) ** 2);
    d += far;
    if (d <= bd || !level(x - 3, y - 3, 7, 7) || !siteFree(sim, -1, x - 3, y - 3, 7, 7)) continue;
    const spot = spotBeside({ x, y }, m.width);
    if (!level(spot.x, spot.y, vc.w, vc.h) || !siteFree(sim, -1, spot.x, spot.y, vc.w, vc.h)) continue;
    if (things.some((t) => Math.abs(t.x - x) < 9 && Math.abs(t.y - y) < 9)) continue;
    best = { x, y, spot }; bd = d;
  }
  if (!best || bd < 400) return { error: 'editor.err.noRoom' };
  const s = JSON.parse(JSON.stringify(scenario)), t = s.world.terrain;
  const hit = (f, r) => f.x >= r.x && f.x < r.x + r.w && f.y >= r.y && f.y < r.y + r.h;
  const sites = [{ x: best.x - 3, y: best.y - 3, w: 7, h: 7 }, best.spot];
  t.features = t.features.filter((f) => f.kind === 'shaft' || f.kind === 'spot' || !sites.some((r) => hit(f, r)));
  t.features.push(best.spot);
  const n = s.players.filter(isReal).length;
  t.starts = t.starts.slice(0, n);
  while (t.starts.length < n) t.starts.push({ ...(sim.starts[t.starts.length] ?? { x: 8, y: 8 }) });
  t.starts.push({ x: best.x, y: best.y });
  s.world.starts = t.starts.map((q) => ({ x: q.x, y: q.y }));
  // Players with a start come before bandits and villages
  s.players = [...s.players.filter(isReal), player, ...s.players.filter((p) => !isReal(p))];
  if (s.world.startLayout === 'things') s.world.things = [...(s.world.things ?? []), { kind: 'building', type: 'headquarters', x: best.x - 2, y: best.y - 2, owner: n }];
  return { scenario: s };
}

/**
 * Remove player i of the list: the start spot and everything that belongs to the player go too, the others move up.
 * @param {any} scenario scenario with the current terrain @param {number} i index in scenario.players
 */
export function dropPlayer(scenario, i) {
  const s = JSON.parse(JSON.stringify(scenario)), gone = s.players[i], n = s.players.slice(0, i).filter(isReal).length;
  s.players.splice(i, 1);
  const things = (s.world.things ?? []).filter((t) => t.owner !== (gone.kind === 'bandits' ? 'bandits' : gone.kind === 'village' ? gone.name : n));
  if (isReal(gone)) {
    for (const t of things) if (Number.isInteger(t.owner) && t.owner > n) t.owner--;
    s.world.terrain?.starts.splice(n, 1);
    s.world.terrain?.hqs?.splice(n, 1);
    if (s.world.starts) s.world.starts.splice(n, 1);
  }
  if (things.length) s.world.things = things; else delete s.world.things;
  return s;
}
