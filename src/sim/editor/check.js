// World editor: look for problems of a map that only show while playing – starts without room, sites nobody reaches,
// starts cut off from each other, unfair deposits, blocked doors. Reads the preview simulation, changes nothing.

import { WATER, CLIFF, OCCUPIED, RESERVED } from '../map.js';
import { BALANCE } from '../data/balance.js';
import { bridgeheads } from '../systems/bridges.js';
import { doorTile } from '../systems/doors.js';
import { thingSize } from '../things.js';

/** Around a castle: radius (tiles) and number of 3×3 building sites that should fit there */
export const LAND = { radius: 16, sites: 12 };
/** Deposits are uneven when the richest start has more than this share of the poorest (per cent) */
export const UNEVEN = 160;
/** Trees a start needs around it in a free game */
const WOODS = 50;
/** Reach of a start for counting deposits when nobody is nearer (steps) */
const FAR = 1e9;

/**
 * Labels of connected land; trees and piles do not separate (they can be cleared). bridged: bridge sites count as crossed.
 * @returns {{ label: Int32Array, open: (k: number) => boolean }}
 */
function regions(sim, bridged) {
  const m = sim.map, n = m.width * m.height, label = new Int32Array(n), deck = new Uint8Array(n);
  if (bridged) for (const s of sim.bridgeSites ?? []) for (let y = s.y; y < s.y + s.h; y++) for (let x = s.x; x < s.x + s.w; x++) deck[m.idx(x, y)] = 1;
  const open = (k) => deck[k] === 1 || openTile(sim, k);
  const queue = new Int32Array(n);
  let next = 0;
  for (let s = 0; s < n; s++) {
    if (label[s] || !open(s)) continue;
    label[s] = ++next;
    let a = 0, b = 0;
    queue[b++] = s;
    while (a < b) {
      const k = queue[a++], x = k % m.width;
      for (const q of [x > 0 ? k - 1 : -1, x < m.width - 1 ? k + 1 : -1, k - m.width, k + m.width]) if (q >= 0 && q < n && !label[q] && open(q)) { label[q] = next; queue[b++] = q; }
    }
  }
  return { label, open };
}

function openTile(sim, k) {
  const m = sim.map, f = m.flags[k];
  if (f & CLIFF) return false;
  if (f & OCCUPIED) { const e = sim.entities.get(m.owner[k]); return e?.kind === 'tree' || e?.kind === 'pile'; }
  return m.walkable(k % m.width, (k / m.width) | 0) || !(f & WATER);
}

/** Labels of the tiles around a rectangle. */
function around(m, label, r) {
  const out = new Set();
  for (let y = r.y - 1; y <= r.y + r.h; y++) for (let x = r.x - 1; x <= r.x + r.w; x++) if (m.inBounds(x, y) && label[m.idx(x, y)] && !(x >= r.x && x < r.x + r.w && y >= r.y && y < r.y + r.h && (m.flags[m.idx(x, y)] & OCCUPIED))) out.add(label[m.idx(x, y)]);
  return out;
}
const meets = (a, b) => { for (const v of a) if (b.has(v)) return true; return false; };

/** Steps from an area over open land to every tile (−1 = never). */
function distances(sim, r, open) {
  const m = sim.map, n = m.width * m.height, d = new Int32Array(n).fill(-1), queue = new Int32Array(n);
  let a = 0, b = 0;
  for (let y = r.y - 1; y <= r.y + r.h; y++) for (let x = r.x - 1; x <= r.x + r.w; x++) if (m.inBounds(x, y) && open(m.idx(x, y)) && d[m.idx(x, y)] < 0) { d[m.idx(x, y)] = 0; queue[b++] = m.idx(x, y); }
  while (a < b) {
    const k = queue[a++], x = k % m.width;
    for (const q of [x > 0 ? k - 1 : -1, x < m.width - 1 ? k + 1 : -1, k - m.width, k + m.width]) if (q >= 0 && q < n && d[q] < 0 && open(q)) { d[q] = d[k] + 1; queue[b++] = q; }
  }
  return d;
}

/** How many 3×3 building sites fit around the castle, one next to the other. */
function buildingSites(sim, home, label, mine) {
  const m = sim.map, used = new Set();
  let n = 0;
  const cx = home.x + (home.w >> 1), cy = home.y + (home.h >> 1);
  for (let y = Math.max(1, cy - LAND.radius); y <= Math.min(m.height - 4, cy + LAND.radius); y++) for (let x = Math.max(1, cx - LAND.radius); x <= Math.min(m.width - 4, cx + LAND.radius); x++) {
    let ok = m.slope(x, y, 3, 3) <= BALANCE.maxSlope;
    for (let j = y; ok && j < y + 3; j++) for (let i = x; ok && i < x + 3; i++) {
      const k = m.idx(i, j);
      ok = mine.has(label[k]) && !(m.flags[k] & (RESERVED | WATER | CLIFF)) && !used.has(k);
    }
    if (!ok) continue;
    n++;
    for (let j = y; j < y + 3; j++) for (let i = x; i < x + 3; i++) used.add(m.idx(i, j));
  }
  return n;
}

/**
 * Check the map.
 * @param {import('../sim.js').Sim} sim preview simulation of the editor @param {{ free?: boolean }} [o] free: map for free games
 * @returns {{ code: string, params: any, x: number, y: number, level: 'error'|'warn' }[]} texts: editor.check.<code>
 */
export function checkMap(sim, { free = false } = {}) {
  const m = sim.map, out = [], n = sim.editor.real;
  const say = (level, code, at, params = {}) => out.push({ level, code, params, x: Math.max(0, Math.min(m.width - 1, at.x)), y: Math.max(0, Math.min(m.height - 1, at.y)) });
  const middle = (r) => ({ x: r.x + ((r.w ?? 1) >> 1), y: r.y + ((r.h ?? 1) >> 1) });
  if (free && n < 2) say('error', 'onePlayer', { x: m.width >> 1, y: m.height >> 1 });

  const homes = [];
  for (let p = 0; p < n; p++) {
    let hq = null;
    for (const e of sim.entities.values()) if (e.kind === 'building' && e.type === 'headquarters' && e.owner === p) { hq = e; break; }
    if (!hq && free) say('error', 'noCastle', sim.starts[p] ?? { x: 0, y: 0 }, { n: p + 1 });
    if (hq) homes.push({ p, r: { x: hq.x, y: hq.y, w: hq.w, h: hq.h } });
  }

  const land = regions(sim, false), over = regions(sim, true);
  for (const h of homes) { h.land = around(m, land.label, h.r); h.over = around(m, over.label, h.r); }

  for (const h of homes) {
    const sites = buildingSites(sim, h.r, land.label, h.land);
    if (sites < LAND.sites) say(sites < LAND.sites / 2 ? 'error' : 'warn', 'noLand', middle(h.r), { n: h.p + 1, sites, want: LAND.sites });
  }
  // Starts cut off from each other: a bridge site between them is fine, but good to know
  for (const h of homes.slice(1)) {
    if (meets(h.land, homes[0].land)) continue;
    const bridge = meets(h.over, homes[0].over);
    say(bridge ? 'warn' : 'error', bridge ? 'onlyBridge' : 'cutOff', middle(h.r), { a: homes[0].p + 1, b: h.p + 1 });
  }

  // Sites and deposits no start can walk to
  const all = new Set(homes.flatMap((h) => [...h.over]));
  if (homes.length) {
    const lost = (r) => !meets(around(m, over.label, r), all);
    for (const s of sim.spots) if (lost(s)) say('warn', 'spotLost', middle(s));
    for (const s of sim.shafts) if (lost({ x: s.x, y: s.y, w: 3, h: 3 })) say('warn', 'shaftLost', { x: s.x + 1, y: s.y + 1 }, { res: s.res });
    const piles = [...sim.entities.values()].filter((e) => e.kind === 'pile' && lost({ x: e.x, y: e.y, w: 1, h: 1 }));
    if (piles.length) say('warn', 'pilesLost', piles[0], { n: piles.length });
    for (const s of sim.bridgeSites ?? []) if (!bridgeheads(s).every(([x, y]) => all.has(over.label[m.idx(x, y)]))) say('warn', 'bridgeLost', middle(s));
  }

  // Fairness: every deposit belongs to the start with the shortest way; equal ways count for both
  if (homes.length > 1) {
    const ways = homes.map((h) => distances(sim, h.r, over.open)), sums = homes.map(() => ({}));
    const near = (x, y, w, h) => ways.map((d) => { let best = FAR; for (let j = y - 1; j <= y + h; j++) for (let i = x - 1; i <= x + w; i++) if (m.inBounds(i, j)) { const v = d[m.idx(i, j)]; if (v >= 0 && v < best) best = v; } return best; });
    const count = (key, amount, x, y, w = 1, h = 1) => { const d = near(x, y, w, h), min = Math.min(...d); if (min < FAR) d.forEach((v, i) => { if (v <= min + 3) sums[i][key] = (sums[i][key] ?? 0) + amount; }); };
    for (const e of sim.entities.values()) if (e.kind === 'pile') count(e.res, e.amount, e.x, e.y); else if (e.kind === 'tree') count('wood', e.amount, e.x, e.y);
    // A shaft never runs dry: it counts like two and a half piles
    for (const s of sim.shafts) count(s.res, BALANCE.pile.amount * 2.5, s.x, s.y, 3, 3);
    for (const s of sim.spots) count('spots', 1, s.x, s.y, s.w, s.h);
    // Too few trees: castles and opponents run dry long before the end (random maps have about 60 trees per start)
    if (free) sums.forEach((q, i) => { const trees = Math.trunc((q.wood ?? 0) / BALANCE.tree.wood); if (trees < WOODS) say('warn', 'fewTrees', middle(homes[i].r), { n: homes[i].p + 1, trees, want: WOODS }); });
    for (const key of ['clay', 'stone', 'iron', 'sulfur', 'wood', 'spots']) {
      const v = sums.map((q) => q[key] ?? 0), hi = Math.max(...v), lo = Math.min(...v);
      const big = key === 'spots' ? 2 : key === 'wood' ? 40 * BALANCE.tree.wood : BALANCE.pile.amount;
      if (hi - lo < big || hi * 100 <= lo * UNEVEN) continue;
      const rich = v.indexOf(hi), poor = v.indexOf(lo);
      say('warn', key === 'spots' ? 'unevenSpots' : 'uneven', middle(homes[poor].r), { res: key, a: homes[rich].p + 1, b: homes[poor].p + 1, hi, lo });
    }
  }

  // Doors: the tile in front of a finished building is where people go in and out
  for (const e of sim.entities.values()) {
    if (e.kind !== 'building' || e.owner >= n || e.type === 'bridge') continue;
    const k = doorTile(m, e);
    if (k < 0 || m.walkable(k % m.width, (k / m.width) | 0)) continue;
    const by = sim.entities.get(m.owner[k]);
    if (by?.kind === 'tree' || by?.kind === 'pile') continue; // can be cleared
    say('warn', 'door', middle(e), { building: e.type, level: e.level });
  }
  // Things that would sink or stick: the ground under them changed afterwards
  for (const t of sim.things) {
    if (t.kind === 'building') { if (!sim.entities.get(sim.thingIds[sim.things.indexOf(t)])) say('error', 'thingLost', middle({ ...t, ...thingSize(sim, t) }), { building: t.type }); continue; }
    if (!m.walkable(t.x, t.y)) say('error', 'figureStuck', t);
  }
  return out.sort((a, b) => (a.level === b.level ? 0 : a.level === 'error' ? -1 : 1));
}
