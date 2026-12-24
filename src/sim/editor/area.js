// World editor: copy an area and paste it elsewhere (also turned or mirrored), and mirror or rotate a whole map so that
// every player gets the same ground. An area holds everything on its tiles except start spots; positions are relative.

import { WATER, CLIFF, OCCUPIED, RESERVED, TileMap } from '../map.js';
import { BUILDINGS } from '../data/buildings.js';
import { fromB64, toB64 } from '../world.js';
import { addItem, clearGround, itemList, setTrack } from '../systems/ground.js';
import { bridgeheads, setupBridges } from '../systems/bridges.js';
import { MAX_THINGS, thingSize } from '../things.js';
import { deriveFlags, findBridgeSite } from './edit.js';
import { applyThing, bridgeSiteOk } from './things.js';
import { isReal } from './starts.js';

/** Ways to turn an area or a map: mirrored left-right, top-bottom, half turn, quarter turn clockwise. */
export const TURNS = ['x', 'y', 'half', 'quarter'];
/** Tiles over which the edge of a pasted area runs into its surroundings */
const EDGE = 3;
/** Tiles on both sides of the middle line over which a rotated map is evened out */
const SEAM = 8;

/** Rectangle after turning an area of size W×H. swap: a quarter turn swaps its sides (bridge sites), otherwise it keeps its shape. */
function turnRect(r, W, H, how, swap = false) {
  const w = r.w ?? 1, h = r.h ?? 1, cx = 2 * r.x + w, cy = 2 * r.y + h;
  const [nx, ny] = how === 'x' ? [2 * W - cx, cy] : how === 'y' ? [cx, 2 * H - cy] : how === 'half' ? [2 * W - cx, 2 * H - cy] : [2 * H - cy, cx];
  const [nw, nh] = how === 'quarter' && swap ? [h, w] : [w, h];
  return { x: Math.floor((nx - nw) / 2), y: Math.floor((ny - nh) / 2), w: nw, h: nh };
}

const sizeOfThing = (t, spots) => (t.kind !== 'building' ? { w: 1, h: 1 } : t.type === 'bridge' ? null
  : t.type === 'villageCenter' ? spots.find((s) => s.x === t.x && s.y === t.y) ?? BUILDINGS.villageCenter : BUILDINGS[t.type]);

/**
 * Everything on an area. @param {import('../sim.js').Sim} sim @param {{ x: number, y: number, w: number, h: number }} r
 */
export function readArea(sim, r) {
  const m = sim.map, x0 = Math.max(0, r.x), y0 = Math.max(0, r.y), w = Math.min(m.width, r.x + r.w) - x0, h = Math.min(m.height, r.y + r.h) - y0;
  const inside = (x, y, ww = 1, hh = 1) => x >= x0 && y >= y0 && x + ww <= x0 + w && y + hh <= y0 + h;
  const heights = [], nodes = [], tracks = [];
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const k = m.idx(x0 + x, y0 + y);
    heights.push(m.heights[k]);
    if (m.tracks[k]) tracks.push({ x, y, strength: m.tracks[k] });
  }
  for (const e of sim.entities.values()) if ((e.kind === 'tree' || e.kind === 'pile') && inside(e.x, e.y)) nodes.push({ kind: e.kind, x: e.x - x0, y: e.y - y0, res: e.res, amount: e.amount });
  const rel = (s) => ({ ...s, x: s.x - x0, y: s.y - y0 });
  return {
    w, h, heights, nodes, tracks,
    items: itemList(m).filter((i) => inside(i.x, i.y)).map((i) => ({ kind: i.kind, x: i.x - x0, y: i.y - y0 })),
    spots: sim.spots.filter((s) => inside(s.x, s.y, s.w, s.h)).map(rel),
    shafts: sim.shafts.filter((s) => inside(s.x, s.y, 3, 3)).map(rel),
    bridges: (sim.bridgeSites ?? []).filter((s) => inside(s.x, s.y, s.w, s.h)).map(rel),
    things: (sim.things ?? []).filter((t) => { const s = thingSize(sim, t); return inside(t.x, t.y, s.w, s.h); }).map(rel),
  };
}

/** Area mirrored or turned. @param {ReturnType<typeof readArea>} a @param {string} how one of TURNS */
export function turnArea(a, how) {
  const W = a.w, H = a.h, w = how === 'quarter' ? H : W, h = how === 'quarter' ? W : H;
  const heights = new Array(w * h);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const p = turnRect({ x, y }, W, H, how); heights[p.y * w + p.x] = a.heights[y * W + x]; }
  const at = (o, size, swap = false) => { const p = turnRect({ x: o.x, y: o.y, ...size }, W, H, how, swap); return { ...o, x: p.x, y: p.y, ...(swap ? { w: p.w, h: p.h } : {}) }; };
  const one = { w: 1, h: 1 };
  const bridges = a.bridges.map((b) => at(b, { w: b.w, h: b.h }, true));
  return {
    w, h, heights, bridges,
    nodes: a.nodes.map((n) => at(n, one)), tracks: a.tracks.map((n) => at(n, one)), items: a.items.map((n) => at(n, one)),
    spots: a.spots.map((s) => at(s, { w: s.w, h: s.h })), shafts: a.shafts.map((s) => at(s, { w: 3, h: 3 })),
    things: a.things.map((t) => {
      const size = sizeOfThing(t, a.spots);
      if (size) return at(t, { w: size.w, h: size.h });
      const i = a.bridges.findIndex((b) => b.x === t.x && b.y === t.y); // a bridge goes with its site
      return i < 0 ? { ...t, x: -1, y: -1 } : { ...t, x: bridges[i].x, y: bridges[i].y };
    }),
  };
}

const overlap = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;

/** Name that is still free: gate → gate_2. */
function otherName(name, taken) {
  if (!taken.has(name)) return name;
  const base = name.replace(/_\d+$/, '').slice(0, 58);
  let n = 2;
  while (taken.has(`${base}_${n}`)) n++;
  return `${base}_${n}`;
}

/** Give copied things free names; troops guard the copy of their camp. @param {Set<string>} taken is extended */
function renameThings(list, taken) {
  const names = new Map();
  for (const t of list) if (t.name) { const n = otherName(t.name, taken); names.set(t.name, n); taken.add(n); }
  return list.map((t) => ({ ...t, ...(t.name ? { name: names.get(t.name) } : {}), ...(t.guards ? { guards: names.get(t.guards) ?? t.guards } : {}) }));
}

/**
 * Paste an area with its top-left corner at (x,y). What was there goes, castles of the start and what belongs to them stay.
 * @returns {{ events: any[], changed: boolean, skipped: number }} skipped: things without room
 */
export function pasteArea(sim, area, x, y) {
  const m = sim.map, rect = { x, y, w: area.w, h: area.h }, events = [];
  if (!overlap(rect, { x: 0, y: 0, w: m.width, h: m.height })) return { events, changed: false, skipped: 0 };
  for (let i = sim.things.length - 1; i >= 0; i--) if (overlap(rect, { ...sim.things[i], ...thingSize(sim, sim.things[i]) })) events.push(...applyThing(sim, { op: 'remove', target: { type: 'thing', i } }).events);
  const used = (s) => m.flags[m.idx(s.x, s.y)] & OCCUPIED;
  for (const type of ['spot', 'shaft', 'bridge']) {
    const list = type === 'spot' ? sim.spots : type === 'shaft' ? sim.shafts : sim.bridgeSites ?? [];
    for (const s of [...list]) if (overlap(rect, { w: 3, h: 3, ...s }) && (type === 'bridge' || !used(s))) applyThing(sim, { op: 'remove', target: { type, x: s.x, y: s.y } });
  }
  const tiles = [];
  for (let j = 0; j < area.h; j++) for (let i = 0; i < area.w; i++) {
    if (!m.inBounds(x + i, y + j)) continue;
    const k = m.idx(x + i, y + j), e = sim.entities.get(m.owner[k]);
    if (e?.kind === 'tree' || e?.kind === 'pile') events.push(...applyThing(sim, { op: 'remove', target: { type: 'node', x: x + i, y: y + j } }).events);
    else if (e) continue;
    clearGround(m, k);
    // The outermost tiles run into the surroundings, except at the edge of the map
    const d = Math.min(i + (x <= 0 ? EDGE : 0), j + (y <= 0 ? EDGE : 0), area.w - 1 - i + (x + area.w >= m.width ? EDGE : 0), area.h - 1 - j + (y + area.h >= m.height ? EDGE : 0), EDGE - 1) + 1;
    const h = area.heights[j * area.w + i];
    tiles.push([k, m.heights[k] + Math.trunc(((h - m.heights[k]) * d) / EDGE)]);
  }
  for (const [k, h] of tiles) m.heights[k] = h;
  deriveFlags(sim, x - 1, y - 1, area.w + 2, area.h + 2, events);
  let skipped = 0;
  const abs = (o) => ({ ...o, x: o.x + x, y: o.y + y });
  for (const s of area.bridges.map(abs)) {
    if (bridgeSiteOk(m, s) && !(sim.bridgeSites ?? []).some((q) => overlap(s, q)) && !bridgeheads(s).some(([bx, by]) => m.flags[m.idx(bx, by)] & RESERVED)) setupBridges(sim, [...(sim.bridgeSites ?? []), s]); else skipped++;
  }
  for (const s of area.spots.map(abs)) if (m.rectFree(s.x, s.y, s.w, s.h)) { m.reserve(s.x, s.y, s.w, s.h); sim.spots.push(s); } else skipped++;
  for (const s of area.shafts.map(abs)) if (m.rectFree(s.x, s.y, 3, 3)) { m.reserve(s.x, s.y, 3, 3); sim.shafts.push(s); } else skipped++;
  for (const n of area.nodes.map(abs)) if (m.rectFree(n.x, n.y, 1, 1) && sim.addNode(n.kind, n.x, n.y, n.res, n.amount) && n.kind === 'pile') m.reserve(n.x, n.y, 1, 1);
  for (const n of area.items.map(abs)) addItem(sim, n.x, n.y, n.kind);
  for (const n of area.tracks.map(abs)) if (m.walkable(n.x, n.y)) setTrack(m, n.x, n.y, n.strength);
  for (const t of renameThings(area.things.map(abs), new Set(sim.things.map((q) => q.name).filter(Boolean)))) {
    if (applyThing(sim, { op: 'add', thing: t, level: false }).error) skipped++;
  }
  m.heightVersion++;
  m.version++;
  events.push({ type: 'natureChanged' }, { type: 'terrainChanged', x: x - 2, y: y - 2, w: area.w + 4, h: area.h + 4 });
  return { events, changed: true, skipped };
}

/**
 * Fair map: one part of it (left or upper half, for a quarter turn the upper left quarter) with its start spots, things
 * and deposits also makes up the rest – mirrored or rotated. Missing computer opponents are added.
 * @param {any} scenario scenario with the current terrain (withTerrain) @param {string} how one of TURNS
 * @returns {{ scenario?: any, error?: string }}
 */
export function mirrorMap(scenario, how) {
  const s = JSON.parse(JSON.stringify(scenario)), t = s.world.terrain, W = t.w, H = t.h;
  if (how === 'quarter' && W !== H) return { error: 'editor.err.square' };
  const src = fromB64(t.heights, Int32Array), copies = how === 'quarter' ? 3 : 1;
  // Which part is kept: centre of a rectangle in half tiles
  const kept = (r) => { const cx = 2 * r.x + (r.w ?? 1), cy = 2 * r.y + (r.h ?? 1); return how === 'y' ? cy < H : how === 'quarter' ? cx < W && cy < H : cx < W; };
  const whole = (r) => kept(r) && kept({ x: r.x + (r.w ?? 1) - 1, y: r.y + (r.h ?? 1) - 1 });
  const starts = t.starts.filter((p) => kept(p)), from = t.starts.map((p, i) => (kept(p) ? i : -1)).filter((i) => i >= 0 && i < s.players.filter(isReal).length);
  if (!from.length || starts.length !== from.length) return { error: 'editor.err.noStartHalf' };
  if (from.length * (copies + 1) > 8) return { error: 'editor.err.tooManyStarts' };

  // Ground: along the middle line a rotated map does not match itself – blend it with its counterpart there
  const map = new TileMap(W, H), at = (x, y) => src[y * W + x];
  const value = (x, y) => {
    if (how === 'x' || how === 'y') return at(x, y);
    const d = how === 'half' ? (W >> 1) - 1 - x : Math.min((W >> 1) - 1 - x, (H >> 1) - 1 - y);
    if (d >= SEAM) return at(x, y);
    const other = how === 'half' ? at(x, H - 1 - y) : at(y, x), near = SEAM - Math.max(0, d);
    return Math.trunc((at(x, y) * (2 * SEAM - near) + other * near) / (2 * SEAM));
  };
  map.heights.set(src);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    if (!kept({ x, y })) continue;
    const v = value(x, y);
    map.heights[y * W + x] = v;
    let p = { x, y };
    for (let c = 0; c < copies; c++) { p = turnRect(p, W, H, how); map.heights[p.y * W + p.x] = v; }
  }
  const flat = { map, waterLevel: t.waterLevel ?? 0, entities: new Map() };
  deriveFlags(flat, 0, 0, W, H);

  // Everything on it: the kept part and its copies, as far as there is ground for it
  const used = new Uint8Array(W * H);
  const free = (r, take = true) => {
    const w = r.w ?? 1, h = r.h ?? 1;
    if (r.x < 0 || r.y < 0 || r.x + w > W || r.y + h > H) return false;
    for (let j = r.y; j < r.y + h; j++) for (let i = r.x; i < r.x + w; i++) if (used[j * W + i] || (map.flags[j * W + i] & (WATER | CLIFF))) return false;
    if (take) for (let j = r.y; j < r.y + h; j++) for (let i = r.x; i < r.x + w; i++) used[j * W + i] = 1;
    return true;
  };
  const spread = (list, size, swap = false) => {
    const rounds = [list.map((o) => ({ ...o, ...(swap ? size(o) : {}) }))];
    for (let c = 0; c < copies; c++) rounds.push(rounds[c].map((o) => { const p = turnRect({ ...size(o), x: o.x, y: o.y }, W, H, how, swap); return { ...o, x: p.x, y: p.y, ...(swap ? { w: p.w, h: p.h } : {}) }; }));
    return rounds;
  };
  const castle = { w: 5, h: 5 }, corners = spread(starts.map((p) => ({ x: p.x - 2, y: p.y - 2 })), () => castle).flat();
  t.starts = corners.map((p) => ({ x: p.x + 2, y: p.y + 2 }));
  for (const p of t.starts) for (let j = -3; j <= 3; j++) for (let i = -3; i <= 3; i++) if (map.inBounds(p.x + i, p.y + j)) used[(p.y + j) * W + p.x + i] = 1;
  if (s.world.starts) s.world.starts = t.starts.map((p) => ({ ...p }));
  delete t.hqs;

  const things = s.world.things ?? [], spots = t.features.filter((f) => f.kind === 'spot'), bridgesOld = t.bridges ?? [];
  const thingBox = (o) => { const z = sizeOfThing(o, spots) ?? bridgesOld.find((b) => b.x === o.x && b.y === o.y) ?? { w: 2, h: 2 }; return { w: z.w, h: z.h }; };
  const bridges = spread(bridgesOld.filter((b) => whole(b)), (b) => ({ w: b.w, h: b.h }), true).flat().filter((b) => bridgeSiteOk(map, b));
  // A crossing on the middle line: the river there got a new shape, find the site again next to the old one
  const apart = (a) => bridges.every((b) => a.x >= b.x + b.w + 1 || b.x >= a.x + a.w + 1 || a.y >= b.y + b.h + 1 || b.y >= a.y + a.h + 1);
  for (const b of bridgesOld.filter((q) => !whole(q))) {
    let p = { x: b.x + (b.w >> 1), y: b.y + (b.h >> 1) };
    for (let c = 0; c <= copies; c++) {
      if (c) p = turnRect(p, W, H, how);
      let site = null;
      for (let r = 0; r <= 3 && !site; r++) for (let j = -r; j <= r && !site; j++) for (let i = -r; i <= r && !site; i++) if (map.inBounds(p.x + i, p.y + j)) site = findBridgeSite(map, p.x + i, p.y + j);
      if (site && apart(site)) bridges.push(site);
    }
  }
  const sizes = { spot: (f) => ({ w: f.w ?? 4, h: f.h ?? 4 }), shaft: () => ({ w: 3, h: 3 }) };
  const features = [];
  for (const kind of ['spot', 'shaft']) for (const f of spread(t.features.filter((q) => q.kind === kind && whole({ ...q, ...sizes[kind](q) })), sizes[kind]).flat()) if (free({ x: f.x, y: f.y, ...sizes[kind](f) })) features.push(f);
  // Things belong to the copy of their player and get their own names
  const taken = new Set(), kept0 = things.filter((o) => whole({ ...thingBox(o), x: o.x, y: o.y }) && (!Number.isInteger(o.owner) || from.includes(o.owner))), list = [];
  let round = kept0.map((o) => ({ ...o, box: o.type === 'bridge' ? null : thingBox(o), ...(Number.isInteger(o.owner) ? { owner: from.indexOf(o.owner) } : {}) }));
  for (let c = 0; c <= copies; c++) {
    if (c) round = round.map((o) => { const box = o.box ?? { w: 1, h: 1 }, p = turnRect({ ...box, x: o.x, y: o.y }, W, H, how); return { ...o, x: p.x, y: p.y, ...(Number.isInteger(o.owner) ? { owner: o.owner + from.length } : {}) }; });
    const siteOf = (o) => features.some((f) => f.x === o.x && f.y === o.y && (f.kind === 'spot' || f.kind === 'shaft'));
    list.push(...renameThings(round.filter((o) => o.box && (o.type === 'headquarters' || siteOf(o) || free({ x: o.x, y: o.y, ...o.box }))), taken).map(({ box, ...o }) => { void box; return o; }));
  }
  const nodes = t.features.filter((f) => f.kind !== 'spot' && f.kind !== 'shaft' && kept(f));
  for (const b of bridges) for (const [x, y] of bridgeheads(b)) used[y * W + x] = 1;
  for (const f of spread(nodes, () => ({ w: 1, h: 1 })).flat()) if (free(f, f.kind === 'tree' || f.kind === 'pile')) features.push(f);
  features.sort((a, b) => (a.y - b.y) || (a.x - b.x) || (a.kind < b.kind ? -1 : a.kind > b.kind ? 1 : 0));

  const places = {}, names = new Set();
  let ring = Object.entries(s.world.places ?? {}).filter(([, p]) => kept(p)).map(([name, p]) => ({ name, p }));
  for (let c = 0; c <= copies; c++) {
    if (c) ring = ring.map(({ name, p }) => ({ name, p: { ...p, ...(({ x, y }) => ({ x, y }))(turnRect({ x: p.x, y: p.y }, W, H, how)) } }));
    for (const { name, p } of ring) { const n = otherName(name, names); names.add(n); places[n] = p; }
  }

  const real = s.players.filter(isReal), total = from.length * (copies + 1), rest = real.filter((_, i) => !from.includes(i) && i > 0);
  const players = from.map((i) => real[i]);
  while (players.length < total) players.push(rest.shift() ?? { ...(real[1] ?? { kind: 'ai', hero: 'malvor', difficulty: 'normal' }), kind: 'ai', hq: true });
  // The first one is always the human
  s.players = [...players.map((p, i) => ({ ...p, kind: i ? 'ai' : 'human', ...(i && !p.difficulty ? { difficulty: 'normal' } : {}) })), ...s.players.filter((p) => !isReal(p))];

  Object.assign(t, { heights: toB64(map.heights), flags: toB64(map.flags), features, leveled: true });
  if (bridges.length) t.bridges = bridges.map((b) => ({ x: b.x, y: b.y, w: b.w, h: b.h })); else delete t.bridges;
  s.world.places = places;
  if (list.length) s.world.things = list.slice(0, MAX_THINGS); else delete s.world.things;
  return { scenario: s };
}
