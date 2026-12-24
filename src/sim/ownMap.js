// Free game on an own map (world editor, kind "map" or any level with terrain): the map brings ground, sites, buildings
// and bandits, the start menu brings opponents, difficulty and hero – no mission, the usual victory.

import { buildWorld } from './world.js';
import { HERO_IDS } from './data/units.js';
import { BUILDINGS } from './data/buildings.js';

const isReal = (p) => p.kind !== 'bandits' && p.kind !== 'village';

/** Number of players a free game on this map can have: start spots in a row that have a castle. */
export function mapSeats(scenario) {
  const w = scenario?.world ?? {}, listed = (scenario?.players ?? []).filter(isReal).length;
  const n = Math.min(4, listed, w.terrain ? (w.terrain.starts ?? []).length || listed : listed);
  if (w.startLayout !== 'things') return n;
  let seats = 0;
  while (seats < n && (w.things ?? []).some((t) => t.type === 'headquarters' && t.owner === seats && !t.state)) seats++;
  return seats;
}

/**
 * Options for `new Sim` from a map.
 * @param {any} scenario @param {{ players: number, heroes: string[], seed?: number, fog?: boolean, tracks?: string }} o
 *   heroes: one per player (as in the normal free game)
 */
export function ownMapOptions(scenario, o) {
  const w = scenario.world ?? {}, players = Math.max(1, Math.min(o.players, mapSeats(scenario)));
  const terrain = w.terrain ? { ...w.terrain, starts: (w.starts ?? w.terrain.starts ?? []).slice(0, players), ...(w.terrain.hqs ? { hqs: w.terrain.hqs.slice(0, players) } : {}) } : null;
  // Things of players who do not take part stay away; the chosen hero stands where the map puts the player's first one
  const things = [], heroes = new Set();
  for (const t of w.things ?? []) {
    if (Number.isInteger(t.owner) && t.owner >= players && t.state !== 'ruin') continue;
    if (t.kind === 'building' && !Object.hasOwn(BUILDINGS, t.type)) continue;
    if (t.kind !== 'hero' || !Number.isInteger(t.owner)) { things.push(t); continue; }
    if (heroes.has(t.owner)) continue;
    heroes.add(t.owner);
    things.push({ ...t, hero: o.heroes[t.owner] ?? HERO_IDS[t.owner % HERO_IDS.length] });
  }
  const { places: _places, terrain: _terrain, things: _things, starts, ...rest } = w;
  void _places; void _terrain; void _things;
  return {
    seed: o.seed ?? 1, players, heroes: o.heroes, fog: o.fog ?? true, tracks: o.tracks,
    world: { ...rest, ...(terrain ? { terrain } : starts ? { starts: starts.slice(0, players) } : {}), ...(things.length ? { things } : {}) },
    playerSetup: Array.from({ length: players }, () => ({ hq: w.startLayout !== 'things' })),
  };
}

/** Does the world build at all? For files from other people (broken base64, wrong sizes). @returns {string|null} */
export function mapProblem(scenario) {
  const t = scenario?.world?.terrain;
  if (t) {
    try {
      const { map } = buildWorld({ terrain: t }, 1, 1);
      if (map.heights.length !== t.w * t.h || map.flags.length !== t.w * t.h) return 'world.terrain has a wrong size';
    } catch { return 'world.terrain is broken'; }
  }
  return mapSeats(scenario) < 2 ? 'editor.err.noSeats' : null;
}
