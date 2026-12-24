// World editor: adopt a world built by code ("Ins Gelände übernehmen", campaign maps as a template). Only the world
// sections run: what they build – terrain, sites, buildings, figures, camps – becomes data of the map (world.terrain,
// world.things); the figures the mission itself brings along stay its own.

import { createScenarioSim } from '../missions/runtime.js';
import { RESOURCES, START_RESOURCES } from '../data/resources.js';
import { withTerrain } from './edit.js';
import { isReal } from './starts.js';

/** Section that builds the world: called "world" or kept in a file world….py. */
export const isWorldSection = (s) => s.level !== 'player' && (s.id === 'world' || /^world/.test(s.file ?? ''));

/** Comment out code that has done its job. */
const commented = (code) => code.split('\n').map((l) => (l.trim() ? `# ${l}` : l)).join('\n');

/**
 * @param {any} scenario @param {{ world?: string|null }} [o] world: which world of a level with several
 * @returns {any} scenario whose map holds everything; the world sections are commented out
 */
export function bakeWorld(scenario, { world = null } = {}) {
  const src = JSON.parse(JSON.stringify(scenario)), any = src.sections.some(isWorldSection);
  // Without a world section every mission section counts (old behaviour of the editor)
  const run = { ...src, sections: src.sections.map((s) => (!any || isWorldSection(s) ? s : { ...s, code: '' })) };
  const sim = createScenarioSim(run, world ? { world } : {});
  const st = sim.mission.script?.state;
  const baked = withTerrain({ ...src, world: { ...src.world, places: { ...(src.world.places ?? {}), ...JSON.parse(JSON.stringify(st?.places ?? {})) } } }, sim);
  // Goods the world code gave the players
  const real = baked.players.filter(isReal);
  real.forEach((p, i) => {
    const now = sim.players[i]?.stock;
    if (now && RESOURCES.some((r) => now[r] !== (p.stock?.[r] ?? START_RESOURCES[r]))) p.stock = Object.fromEntries(RESOURCES.map((r) => [r, now[r]]));
  });
  baked.sections = src.sections.map((s) => (isWorldSection(s) ? { ...s, code: commented(s.code) } : s));
  return JSON.parse(JSON.stringify(baked));
}

/** World of a level as a map for free games: without its story and code. */
export function levelAsMap(scenario, o) {
  const b = bakeWorld(scenario, o), n = Math.min(4, b.world.terrain.starts.length);
  const players = b.players.filter(isReal).slice(0, n).map((p, i) => ({ kind: i ? 'ai' : 'human', hero: [].concat(p.heroes ?? p.hero ?? null)[0], hq: true, ...(i ? { difficulty: 'normal' } : {}) }));
  const sides = b.players.filter((p) => !isReal(p));
  // Talk figures have nothing to say without the story, but the scenery keeps its people
  return {
    format: b.format, version: b.version, id: `${b.id}-map`, kind: 'map', end: 'objectives', title: b.title, summary: { de: '', en: '' },
    world: { ...b.world, fog: true, places: {} }, players: [...players, ...sides], sections: [],
  };
}
