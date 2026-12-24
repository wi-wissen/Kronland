// Doors: workers enter and leave a building in front of its door (data/doors.js), so the ground gets trodden where the
// entrance is. A blocked or unreachable door never stops anybody: then any tile next to the building does, as before.

import { doorOf } from '../data/doors.js';
import { toTile } from '../fixed.js';
import { takenTiles } from './movement.js';

const NOBODY = new Set();

/** Tile in front of the door (index), walkable or not; -1 without a door or off the map. */
export function doorTile(map, b) {
  const d = doorOf(b.type, b.level);
  if (!d) return -1;
  const along = toTile(d[1]);
  const x = d[0] === 'e' ? b.x + b.w : b.x + Math.min(b.w - 1, along);
  const y = d[0] === 'e' ? b.y + Math.min(b.h - 1, along) : b.y + b.h;
  return map.inBounds(x, y) ? map.idx(x, y) : -1;
}

/** Door tile of `b` that figure `e` can walk to, or -1 (built up, cut off). */
export function reachableDoor(sim, e, b) {
  const m = sim.map, k = doorTile(m, b);
  if (k < 0 || !m.walkable(k % m.width, (k / m.width) | 0)) return -1;
  return m.regionAt(k) === m.regionAt(m.idx(toTile(e.px), toTile(e.py))) ? k : -1;
}

/**
 * Tile on which somebody new steps out of the building: the free one nearest to the door (ties: tile index), the
 * nearest at all when everything is taken; -1 when the building is walled in.
 */
export function exitTile(sim, b) {
  const m = sim.map, ring = m.ring(b.x, b.y, b.w, b.h);
  if (!ring.length) return -1;
  const door = doorTile(m, b);
  if (door < 0) return ring[(sim.tick + b.id) % ring.length];
  const dx = door % m.width, dy = (door / m.width) | 0, taken = takenTiles(sim, NOBODY);
  let best = -1, bd = Infinity;
  for (const k of ring) {
    const d = (k % m.width - dx) ** 2 + (((k / m.width) | 0) - dy) ** 2 + (taken.has(k) ? 1e6 : 0);
    if (d < bd) { bd = d; best = k; }
  }
  return best;
}
