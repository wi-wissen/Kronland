// World editor: shows a preview simulation with the game renderer and applies tools.
// The simulation never runs (no tick); changes go through src/sim/editor/edit.js and report the same
// events to the renderer as in the game. Changing start spots and size: rebuild the world.
//
// Input:    mouse left = tool (with the "Kamera" tool: pan), right drag = rotate,
//           middle drag = pan, wheel = zoom, WASD/arrows, Q/E.
//           Touch: 1 finger = tool (or pan), 2 fingers = zoom, rotate, pan.
//           "Auswahl" tool: click selects, dragging moves a building, figure, tree or site; Del removes it.
//           Double-click (touch: long press) = code for what is there (onCode), the tool's clicks are undone.

import { longPress } from './longPress.js';
import * as THREE from 'three';
import { Renderer } from '../render/Renderer.js';
import { applyEdit, editorSim, withTerrain, tileInfo, deriveFlags, groundSnapshot, restoreGround } from '../sim/editor/edit.js';
import { applyThing, buildingAt, checkThing, dropThings, loadThings, pickTarget, targetRect } from '../sim/editor/things.js';
import { bakeWorld } from '../sim/editor/bake.js';
import { moveStart } from '../sim/editor/starts.js';
import { pasteArea, readArea, turnArea } from '../sim/editor/area.js';
import { Water } from '../render/water.js';
import { splitGridMesh } from '../render/lod.js';
import { patchFog } from '../render/fog.js';
import { Engine } from './Engine.js';
import { createScenarioSim } from '../sim/missions/runtime.js';
import { fromB64 } from '../sim/world.js';
import { OCCUPIED, RESERVED } from '../sim/map.js';
import { BALANCE } from '../sim/data/balance.js';
import { BUILDINGS } from '../sim/data/buildings.js';

/** Pause after an edit until the water follows the new ground (ms) */
const WATER_DELAY = 250;
const PAINT_TOOLS = new Set(['raise', 'lower', 'flatten', 'smooth', 'water', 'land', 'forest', 'erase', 'item', 'track', 'shore', 'river', 'ridge']);
/** Tools that work on exactly the tile under the pointer (brush size does not apply) */
const ONE_TILE = new Set(['item']);
const CLICK_TOOLS = new Set(['pile', 'shaft', 'spot', 'start', 'place', 'building', 'figure', 'tree', 'bridge']);
/** Tools that take hold of the ground themselves instead of painting: a frame (copy area), a line (ramp) */
const DRAG_TOOLS = new Set(['area', 'ramp']);
/** Largest area to copy (tiles per side) */
const AREA_MAX = 64;
/** Outline colours: brush, allowed place, forbidden place, selection */
const GOLD = 0xffe08a, GREEN = 0x4cd964, RED = 0xe5484d, SELECTED = 0xfff2b0;
const UNDO_MAX = 30;
/** Holding these keeps working on touch: no long press for code with them */
const REPEAT_TOOLS = new Set(['raise', 'lower', 'smooth', 'flatten']);
/** Long press on touch (ms) and allowed finger movement (px), as in the code editor */
const PRESS_MS = 550;
const PRESS_SLOP = 10;
/** Strokes this young (ms) belong to a double-click and are undone by it */
const DOUBLE_MS = 800;

export class EditorView {
  /**
   * @param {HTMLCanvasElement} canvas
   * @param {any} scenario
   * @param {{ onUi?: (ui: any) => void, onPick?: (tool: string, x: number, y: number) => void,
   *   onCode?: (target: any, client: { x: number, y: number }) => void, onError?: (code: string) => void, onChange?: () => void,
   *   onScenario?: (scenario: any) => void, onPlaces?: (places: any) => void }} [opts]
   *   onCode: double-click/long press on the map, target see targetAt(); onError: why something cannot stand there;
   *   onScenario: start spots or the whole map were replaced (start moved, undo); onPlaces: places moved;
   *   onChange: the map changed
   */
  constructor(canvas, scenario, opts = {}) {
    this.canvas = canvas;
    this.onUi = opts.onUi ?? (() => {});
    this.onPick = opts.onPick ?? (() => {});
    this.onCode = opts.onCode ?? (() => {});
    this.onError = opts.onError ?? (() => {});
    this.onChange = opts.onChange ?? (() => {});
    this.onScenario = opts.onScenario ?? (() => {});
    this.onPlaces = opts.onPlaces ?? (() => {});
    /** Selected target (pickTarget() of the simulation or { type: 'place', name }) and the running drag */
    this.selected = null;
    this.drag = null;
    /** Things the tools "Gebäude" and "Figur" place (without position) */
    this.thing = { building: { kind: 'building', type: 'residence', owner: 0 }, figure: { kind: 'troop', def: 'sword1', owner: 0 } };
    /** Recent strokes { t, snap, moved } – a double-click undoes its own clicks */
    this.recent = [];
    this.tool = { tool: 'raise', r: 2, strength: 60, res: 'stone', amount: BALANCE.pile.amount, player: 0, item: 'coin', level: BALANCE.ground.tracks.max };
    this.undoStack = [];
    this.redoStack = [];
    this.preview = false;
    /** Copied area (src/sim/editor/area.js) and the frame or line being drawn { from, to } */
    this.clip = null;
    this.span = null;
    this.hoverTile = null;
    this.pointers = new Map();
    this.load(scenario);
    this.resize = () => this.renderer.setSize(canvas.clientWidth || 1, canvas.clientHeight || 1);
    this.ro = new ResizeObserver(this.resize);
    this.ro.observe(canvas);
    this.resize();
    this.bindInput();
    this.running = true;
    this.last = performance.now();
    const loop = (now) => {
      if (!this.running) return;
      this.frame(now);
      this.raf = requestAnimationFrame(loop);
    };
    this.raf = requestAnimationFrame(loop);
  }

  /** Load a scenario (anew): build the preview simulation and renderer. */
  load(scenario, keepCamera = false) {
    const cam = keepCamera && this.renderer ? { x: this.renderer.rig.target.x, z: this.renderer.rig.target.z, yaw: this.renderer.rig.yaw, dist: this.renderer.rig.dist } : null;
    this.disposeRenderer();
    this.scenario = scenario;
    // Preview runs the mission sections in the world chosen in the panel (world.id, docs/SKRIPTE.md#welten)
    this.onChange();
    this.sim = this.preview ? createScenarioSim(scenario, this.world ? { world: this.world } : {}) : editorSim(scenario);
    this.renderer = new Renderer(this.canvas, this.sim, { player: 0 });
    if (cam) { this.renderer.rig.lookAt(cam.x, cam.z); this.renderer.rig.yaw = cam.yaw; this.renderer.rig.dist = cam.dist; }
    // Maps for free games open at the first castle, everything else in the middle
    else if (scenario.kind === 'map' && this.sim.starts[0]) this.renderer.rig.lookAt(this.sim.starts[0].x + 2, this.sim.starts[0].y + 2);
    else this.renderer.rig.lookAt(this.sim.map.width / 2, this.sim.map.height / 2);
    this.brush = this.makeBrush();
    this.frameLine = this.makeBrush();
    this.renderer.scene.add(this.brush, this.frameLine);
    this.selected = null;
    this.drag = null;
    this.span = null;
    this.mmCache = null;
    if (this.gridOn) this.renderer.setGrid(true);
    this.resize?.();
  }

  /** Tile grid on/off (kept when the world is rebuilt). */
  setGrid(on) {
    this.gridOn = !!on;
    this.renderer?.setGrid(this.gridOn);
  }

  disposeRenderer() {
    if (!this.renderer) return;
    try { this.renderer.dispose(); } catch { /* disposal must never prevent switching */ }
    this.renderer = null;
  }

  dispose() {
    this.running = false;
    cancelAnimationFrame(this.raf);
    this.cancelPress?.();
    this.ro?.disconnect();
    for (const f of this.off ?? []) f();
    this.disposeRenderer();
  }

  // ---------- Szenario ----------

  /** Scenario with the edited map (for saving and test playing). */
  scenarioWithTerrain(meta = this.scenario) {
    if (this.preview) return meta;
    return withTerrain(meta, this.sim);
  }

  /** Run the world-building script as a preview (view only) or back to editing. */
  setPreview(on, meta) {
    if (on === this.preview) return;
    const sc = on ? this.scenarioWithTerrain(meta) : this.editScenario ?? meta;
    if (on) this.editScenario = sc;
    this.preview = on;
    this.load(sc, true);
    this.emit();
  }

  /** Adopt the result of the preview as the new basis for editing ("burn in" the script world). */
  bakePreview(meta) {
    if (!this.preview) return null;
    const baked = bakeWorld(meta, { world: this.world });
    this.preview = false;
    this.editScenario = null;
    this.load(baked, true);
    this.emit();
    return baked;
  }

  // ---------- Werkzeuge ----------

  setTool(patch) {
    if (patch.tool && patch.tool !== this.tool.tool) this.span = null;
    if (patch.tool && patch.tool !== this.tool.tool) this.selected = null;
    Object.assign(this.tool, patch);
    this.updateBrush();
    this.emit();
  }

  /** What the tool "Gebäude"/"Figur" places next; fields with `undefined` disappear. @param {'building'|'figure'} tool */
  setThing(tool, patch) {
    const t = { ...this.thing[tool], ...patch };
    for (const k of Object.keys(t)) if (t[k] === undefined) delete t[k];
    this.thing[tool] = t;
    this.updateBrush();
    this.emit();
  }

  /** The thing the current tool would place on a tile, or null. */
  thingAt(x, y) {
    const t = this.thing[this.tool.tool];
    if (!t) return null;
    return { ...t, ...(t.kind === 'building' ? buildingAt(this.sim, t.type, x, y) : { x, y }) };
  }

  snapshot() {
    const m = this.sim.map;
    return {
      heights: m.heights.slice(), flags: m.flags.slice(),
      nodes: [...this.sim.entities.values()].filter((e) => e.kind === 'tree' || e.kind === 'pile').map((e) => ({ kind: e.kind, x: e.x, y: e.y, res: e.res, amount: e.amount })),
      spots: this.sim.spots.map((s) => ({ ...s })), shafts: this.sim.shafts.map((s) => ({ ...s })),
      ground: groundSnapshot(m),
      bridges: (this.sim.bridgeSites ?? []).map((s) => ({ ...s })),
      things: (this.sim.things ?? []).map((t) => ({ ...t })),
      starts: this.sim.starts.map((s) => ({ ...s })),
      places: JSON.stringify(this.scenario.world?.places ?? {}),
    };
  }

  /** Snapshot for steps that rebuild the world (start moved, map mirrored): the whole scenario. */
  fullSnapshot() { return { full: this.scenarioWithTerrain() }; }

  /** Restore the saved map state (undo/redo) – in the same simulation. */
  restore(snap) {
    this.selected = null;
    this.drag = null;
    this.onChange();
    if (snap.full) { this.load(snap.full, true); this.onScenario(snap.full); return; }
    const sim = this.sim, m = sim.map;
    dropThings(sim);
    for (const e of [...sim.entities.values()]) if (e.kind === 'tree' || e.kind === 'pile') sim.removeEntity(e);
    m.heights.set(snap.heights);
    // occupancy by buildings stays; trees and piles come anew
    for (let k = 0; k < m.flags.length; k++) m.flags[k] = (snap.flags[k] & ~OCCUPIED) | (m.flags[k] & OCCUPIED);
    for (const n of snap.nodes) {
      const e = sim.addNode(n.kind, n.x, n.y, n.res, n.amount);
      if (e && n.kind === 'pile') m.reserve(n.x, n.y, 1, 1);
    }
    restoreGround(m, snap.ground);
    sim.spots = snap.spots.map((s) => ({ ...s }));
    sim.shafts = snap.shafts.map((s) => ({ ...s }));
    sim.bridgeSites = snap.bridges.map((s) => ({ ...s }));
    sim.starts = snap.starts.map((s) => ({ ...s }));
    loadThings(sim, snap.things);
    sim.events.length = 0;
    if (snap.places !== JSON.stringify(this.scenario.world?.places ?? {})) this.onPlaces(JSON.parse(snap.places));
    m.heightVersion++;
    m.version++;
    this.show([{ type: 'terrainChanged', x: 0, y: 0, w: m.width, h: m.height }, { type: 'natureChanged' }]);
  }

  undo() {
    const s = this.undoStack.pop();
    if (!s) return;
    this.redoStack.push(s.full ? this.fullSnapshot() : this.snapshot());
    this.restore(s);
    this.emit();
  }

  redo() {
    const s = this.redoStack.pop();
    if (!s) return;
    this.undoStack.push(s.full ? this.fullSnapshot() : this.snapshot());
    this.restore(s);
    this.emit();
  }

  beginStroke(full = false) {
    const snap = full ? this.fullSnapshot() : this.snapshot();
    this.undoStack.push(snap);
    if (this.undoStack.length > UNDO_MAX) this.undoStack.shift();
    this.redoStack = [];
    this.recent = [...this.recent.slice(-2), { t: performance.now(), snap, moved: false }];
  }

  /** Undo the strokes of the last `ms` milliseconds (the clicks of a double-click, a long press). */
  undoRecent(ms = DOUBLE_MS) {
    const now = performance.now();
    const young = this.recent.filter((r) => now - r.t < ms);
    this.recent = [];
    if (!young.length || young.some((r) => r.moved)) return;
    const k = this.undoStack.indexOf(young[0].snap);
    if (k < 0) return;
    this.undoStack.length = k;
    this.restore(young[0].snap);
    this.emit();
  }

  /**
   * What is at a screen point / tile, for code: a figure, a place, the own castle, a building, a start spot, a
   * settlement spot, a shaft, a tree, a pile, an item, a track – or a free tile.
   * @returns {{ kind: string, x: number, y: number, name?: string, hero?: string, npc?: string }|null}
   */
  targetAt(clientX, clientY, g) {
    const sim = this.sim, x = g.x, y = g.y;
    if (!sim.map.inBounds(x, y)) return null;
    let e = null;
    try { e = sim.entities.get(this.renderer.pickEntity(clientX, clientY)) ?? null; } catch { /* no picking (tests) */ }
    // A named thing of the map: thing("gate")
    const at = this.sim.things ? pickTarget(sim, x, y, e?.id ?? 0) : null, thing = at?.type === 'thing' ? sim.things[at.i] : null;
    if (thing?.name && thing.kind !== 'npc') return { kind: 'thing', name: thing.name, x, y };
    if (e?.kind === 'hero') return { kind: 'hero', hero: e.hero, x, y };
    if (e?.kind === 'npc') return { kind: 'npc', npc: e.npc, x, y };
    const d2 = (p) => (p.x - x) * (p.x - x) + (p.y - y) * (p.y - y);
    const places = Object.entries(this.preview ? sim.mission?.script?.state.places ?? {} : this.scenario.world?.places ?? {})
      .map(([name, p]) => ({ name, ...p })).filter((p) => d2(p) <= Math.max(1, p.r ?? 0) ** 2).sort((a, b) => d2(a) - d2(b));
    if (places.length) return { kind: 'place', name: places[0].name, x, y };
    if (e?.kind === 'building') return { kind: e.type === 'headquarters' && e.owner === 0 ? 'hq' : 'building', x, y };
    if (e && e.kind !== 'tree' && e.kind !== 'pile') return { kind: 'unit', x, y };
    if (sim.starts.some((s) => s.x === x && s.y === y)) return { kind: 'start', x, y };
    const info = tileInfo(sim, x, y);
    if (info.kind === 'building') {
      const b = sim.entities.get(sim.map.owner[sim.map.idx(x, y)]);
      return { kind: b?.type === 'headquarters' && b.owner === 0 ? 'hq' : 'building', x, y };
    }
    if (sim.spots.some((s) => x >= s.x && x < s.x + s.w && y >= s.y && y < s.y + s.h)) return { kind: 'spot', x, y };
    if (sim.shafts.some((s) => d2(s) <= 2)) return { kind: 'shaft', x, y };
    if (['tree', 'pile', 'coin', 'flower', 'track'].includes(info.kind)) return { kind: info.kind, x, y };
    return { kind: 'free', x, y };
  }

  /** Code for the point: undo the tool's clicks, report the target. */
  codeAt(clientX, clientY) {
    const g = this.renderer.pickGround(clientX, clientY);
    if (!g) return;
    const t = this.targetAt(clientX, clientY, { x: Math.floor(g.x), y: Math.floor(g.z) });
    if (t) this.onCode(t, { x: clientX, y: clientY });
  }

  /** Apply a tool to a tile. */
  applyAt(x, y) {
    if (this.preview) return;
    const t = this.tool;
    if (CLICK_TOOLS.has(t.tool) && (t.tool === 'start' || t.tool === 'place')) { this.onPick(t.tool, x, y); return; }
    if (t.tool === 'building' || t.tool === 'figure') { this.applyOp({ op: 'add', thing: this.thingAt(x, y) }, false); return; }
    this.edit({ tool: t.tool, x, y, r: t.r, strength: t.strength, res: t.res, amount: t.amount, seed: (x * 31 + y) | 0, item: t.item, level: t.level, base: this.stroke?.base });
  }

  /** One operation of the terrain tools; refused ones say why. */
  edit(op) {
    const r = applyEdit(this.sim, op);
    this.show(r.events);
    if (r.changed) this.onChange();
    if (r.error) this.onError(r.error);
    // A click that did nothing leaves no undo step
    if (!r.changed && !this.stroke) { this.undoStack.pop(); this.recent.pop(); }
    return r;
  }

  // ---------- Copy an area, ramp ----------

  /** Frame of the area tool in tiles, at most AREA_MAX per side. */
  spanRect(s = this.span) {
    const lim = (a, b) => Math.max(a - AREA_MAX + 1, Math.min(a + AREA_MAX - 1, b));
    const x2 = lim(s.from.x, s.to.x), y2 = lim(s.from.y, s.to.y);
    return { x: Math.min(s.from.x, x2), y: Math.min(s.from.y, y2), w: Math.abs(x2 - s.from.x) + 1, h: Math.abs(y2 - s.from.y) + 1 };
  }

  /** Where the copied area would land: its middle under the pointer. */
  clipRect(g = this.hoverTile) { return g && this.clip ? { x: g.x - (this.clip.w >> 1), y: g.y - (this.clip.h >> 1), w: this.clip.w, h: this.clip.h } : null; }

  /** Turn or mirror the copied area. @param {'x'|'y'|'half'|'quarter'} how */
  turnClip(how) { if (this.clip) { this.clip = turnArea(this.clip, how); this.updateBrush(); this.emit(); } }
  dropClip() { this.clip = null; this.span = null; this.updateBrush(); this.emit(); }

  endSpan() {
    const s = this.span;
    this.span = null;
    if (!s) return;
    if (this.tool.tool === 'ramp') {
      if (s.from.x === s.to.x && s.from.y === s.to.y) { this.onError('editor.err.ramp'); return; }
      this.beginStroke();
      this.edit({ tool: 'ramp', x: s.from.x, y: s.from.y, x2: s.to.x, y2: s.to.y, r: this.tool.r });
      return;
    }
    const r = this.spanRect(s);
    if (r.w > 1 || r.h > 1) this.clip = readArea(this.sim, r);
  }

  paste(g) {
    const r = this.clipRect(g);
    if (!r) return;
    this.beginStroke();
    const out = pasteArea(this.sim, this.clip, r.x, r.y);
    this.show(out.events);
    this.onChange();
    if (out.skipped) this.onError('editor.err.pasted');
  }

  // ---------- Overview map (src/ui/editor/OverviewMap.vue) ----------

  minimapTerrain() { return Engine.prototype.minimapTerrain.call(this); }
  cameraFootprint() { return Engine.prototype.cameraFootprint.call(this); }
  jumpTo(x, y) { this.renderer.rig.lookAt(x, y); }

  // ---------- Things: select, move, change, remove ----------

  /**
   * Apply an operation of src/sim/editor/things.js; what it touched is selected afterwards. A refused one reports why.
   * @param {any} op @param {boolean} [stroke] own undo step (false: the caller began one)
   */
  applyOp(op, stroke = true) {
    if (stroke) this.beginStroke();
    const r = applyThing(this.sim, op);
    this.show(r.events);
    if (r.error) {
      // nothing happened: no empty undo step
      this.undoStack.pop();
      this.recent.pop();
      this.onError(r.error);
    } else {
      // A placing tool goes on with its next thing, the card keeps showing what it places
      this.selected = this.tool.tool === 'select' ? r.target : null;
      this.onChange();
    }
    this.updateBrush();
    this.emit();
    return r;
  }

  select(target) { this.selected = target; this.updateBrush(); this.emit(); }

  changeSelected(patch) { return this.selected ? this.applyOp({ op: 'change', target: this.selected, patch }) : null; }

  removeSelected() {
    const t = this.selected;
    if (!t || this.preview || t.type === 'start' || t.type === 'hero' || t.type === 'place') return;
    this.applyOp({ op: 'remove', target: t });
  }

  /** What the "Auswahl" tool takes hold of at a screen point. */
  targetUnder(clientX, clientY, g) {
    let id = 0;
    try { id = this.renderer.pickEntity(clientX, clientY) ?? 0; } catch { /* no picking (tests) */ }
    const t = pickTarget(this.sim, g.x, g.y, id);
    if (t) return t;
    const near = Object.entries(this.scenario.world?.places ?? {}).find(([, p]) => (p.x - g.x) ** 2 + (p.y - g.y) ** 2 <= 2);
    return near ? { type: 'place', name: near[0] } : null;
  }

  /** Area (tiles) of a target, places included. */
  rectOf(t) {
    if (t?.type === 'place') { const p = this.scenario.world?.places?.[t.name]; return p ? { x: p.x, y: p.y, w: 1, h: 1 } : null; }
    return targetRect(this.sim, t);
  }

  /** New top-left tile of the dragged target and whether it may stand there. */
  dragTo(g) {
    const d = this.drag, sim = this.sim, t = d.target;
    d.x = d.rect.x + g.x - d.from.x; d.y = d.rect.y + g.y - d.from.y;
    const thing = t.type === 'thing' ? sim.things[t.i] : null;
    if (thing?.kind === 'building' && BUILDINGS[thing.type].placement !== 'free' && thing.state !== 'ruin') Object.assign(d, buildingAt(sim, thing.type, g.x, g.y));
    d.valid = thing ? !checkThing(sim, { ...thing, x: d.x, y: d.y }, t.i)
      : t.type === 'node' ? sim.map.rectFree(d.x, d.y, 1, 1)
        : t.type === 'hero' ? !checkThing(sim, { kind: 'hero', hero: t.hero, x: d.x, y: d.y, owner: t.owner })
          : t.type === 'bridge' || t.type === 'item' ? false : sim.map.inBounds(d.x, d.y);
  }

  dropDrag() {
    const d = this.drag;
    this.drag = null;
    if (!d || (d.x === d.rect.x && d.y === d.rect.y)) return;
    if (d.target.type === 'start') { this.setStart(d.target.p, d.x + 2, d.y + 2); return; }
    if (d.target.type === 'place') {
      if (!d.valid) return;
      this.beginStroke();
      const places = JSON.parse(JSON.stringify(this.scenario.world.places));
      Object.assign(places[d.target.name], { x: d.x, y: d.y });
      this.onPlaces(places);
      return;
    }
    this.applyOp({ op: 'move', target: d.target, x: d.x, y: d.y });
  }

  /** Move the start spot of a player: castle, village centre and serfs are built anew there. */
  setStart(p, x, y) {
    if (this.preview) return;
    const r = moveStart(this.scenarioWithTerrain(), this.sim, p, x, y);
    if (r.error) { this.onError(r.error); return; }
    this.replaceWorld(r.scenario);
    if (this.tool.tool === 'select') this.select({ type: 'start', p });
  }

  /** Go on with another map in one undo step (start moved, mirrored, other players). */
  replaceWorld(scenario) {
    this.beginStroke(true);
    this.load(scenario, true);
    this.onScenario(scenario);
    this.onChange();
    this.emit();
  }

  // ---------- Eingabe ----------

  bindInput() {
    const c = this.canvas;
    const on = (target, type, fn, o) => { target.addEventListener(type, fn, o); (this.off ??= []).push(() => target.removeEventListener(type, fn, o)); };
    on(c, 'pointerdown', (e) => this.down(e));
    on(window, 'pointermove', (e) => this.move(e));
    on(window, 'pointerup', (e) => this.up(e));
    on(window, 'pointercancel', (e) => this.up(e));
    on(c, 'wheel', (e) => { e.preventDefault(); const d = e.deltaMode === 1 ? e.deltaY * 33 : e.deltaY; this.renderer.rig.zoom(Math.exp(Math.max(-300, Math.min(300, d)) * 0.001)); }, { passive: false });
    on(c, 'contextmenu', (e) => e.preventDefault());
    on(c, 'dblclick', (e) => {
      // Touch has its long press (some browsers turn a double tap into dblclick)
      if (this.lastPointerType === 'touch') return;
      e.preventDefault();
      if (!['start', 'place'].includes(this.tool.tool)) this.undoRecent();
      this.codeAt(e.clientX, e.clientY);
    });
    on(window, 'keydown', (e) => {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement || e.target instanceof HTMLSelectElement) return;
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z') { e.preventDefault(); if (e.shiftKey) this.redo(); else this.undo(); return; }
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'y') { e.preventDefault(); this.redo(); return; }
      if ((e.key === 'Delete' || e.key === 'Backspace') && this.selected) { e.preventDefault(); this.removeSelected(); return; }
      if (e.key === 'Escape' && (this.selected || this.clip)) { if (this.clip && this.tool.tool === 'area') this.dropClip(); else this.select(null); return; }
      this.renderer.rig.keys.add(e.key.toLowerCase());
    });
    on(window, 'keyup', (e) => this.renderer?.rig.keys.delete(e.key.toLowerCase()));
    on(window, 'blur', () => this.renderer?.rig.keys.clear());
  }

  ground(e) {
    const g = this.renderer.pickGround(e.clientX, e.clientY);
    return g ? { x: Math.floor(g.x), y: Math.floor(g.z), fx: g.x, fz: g.z } : null;
  }

  painting(p) { return this.tool.tool !== 'camera' && this.tool.tool !== 'select' && !this.preview && (p.type === 'touch' ? this.pointers.size === 1 : p.button === 0); }

  down(e) {
    this.canvas.setPointerCapture?.(e.pointerId);
    const p = { x: e.clientX, y: e.clientY, sx: e.clientX, sy: e.clientY, button: e.button, type: e.pointerType, moved: false, t: performance.now() };
    this.pointers.set(e.pointerId, p);
    this.lastPointerType = e.pointerType;
    this.cancelPress?.();
    if (e.pointerType !== 'mouse' && this.pointers.size === 1 && (this.preview || !REPEAT_TOOLS.has(this.tool.tool))) {
      // Long press: code for the point (the tool's touch is undone)
      this.cancelPress = longPress(PRESS_MS, () => {
        if (this.pointers.get(e.pointerId) !== p || p.moved || this.pointers.size !== 1) return;
        p.pressed = true;
        if (this.stroke) { clearInterval(this.stroke.timer); this.stroke = null; }
        this.clickTool = null;
        this.drag = null;
        this.span = null;
        if (!['start', 'place'].includes(this.tool.tool)) this.undoRecent(performance.now() - p.t + 1); // everything since the touch, however long it took
        this.codeAt(p.x, p.y);
      });
    }
    if (e.pointerType === 'touch' && this.pointers.size === 2) {
      // second finger: abort the brush, gesture begins
      if (this.stroke) clearInterval(this.stroke.timer);
      this.stroke = null;
      this.clickTool = null;
      this.drag = null;
      this.span = null;
      const [a, b] = [...this.pointers.values()];
      this.pinch = { dist: Math.hypot(a.x - b.x, a.y - b.y), angle: Math.atan2(b.y - a.y, b.x - a.x), mid: { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 } };
      return;
    }
    if (this.tool.tool === 'select' && !this.preview && (p.type === 'touch' ? this.pointers.size === 1 : p.button === 0)) {
      const g = this.ground(e), target = g ? this.targetUnder(e.clientX, e.clientY, g) : null, rect = target && this.rectOf(target);
      this.select(rect ? target : null);
      if (rect) this.drag = { target, rect, from: { x: g.x, y: g.y }, x: rect.x, y: rect.y, valid: true };
      return;
    }
    if (!this.painting(p)) return;
    const g = this.ground(e);
    if (!g) return;
    if (p.type !== 'mouse') this.hover(g);
    if (CLICK_TOOLS.has(this.tool.tool) || (this.tool.tool === 'area' && this.clip)) { this.clickTool = g; return; }
    if (DRAG_TOOLS.has(this.tool.tool)) { this.span = { from: { x: g.x, y: g.y }, to: { x: g.x, y: g.y } }; this.updateBrush(); return; }
    this.beginStroke();
    const m = this.sim.map;
    this.stroke = { last: { x: g.x, y: g.y }, base: m.inBounds(g.x, g.y) ? m.heights[m.idx(g.x, g.y)] : 0, g, timer: setInterval(() => this.repeat(), 90) };
    this.applyAt(g.x, g.y);
  }

  /** Hold pressed: raise/lower/smooth keeps working (like a brush with paint). */
  repeat() {
    const s = this.stroke;
    if (!s || !['raise', 'lower', 'smooth', 'flatten'].includes(this.tool.tool)) return;
    this.applyAt(s.g.x, s.g.y);
  }

  move(e) {
    const p = this.pointers.get(e.pointerId);
    const g = e.target === this.canvas || p ? this.ground(e) : null;
    if (g && e.target === this.canvas) this.hover(g);
    if (!p) return;
    const dx = e.clientX - p.x, dy = e.clientY - p.y;
    p.x = e.clientX; p.y = e.clientY;
    if (Math.hypot(p.x - p.sx, p.y - p.sy) > (p.type === 'mouse' ? 6 : PRESS_SLOP)) p.moved = true;
    const rig = this.renderer.rig, H = this.canvas.clientHeight || 600;
    if (p.type === 'touch' && this.pointers.size >= 2 && this.pinch) {
      const [a, b] = [...this.pointers.values()];
      const dist = Math.hypot(a.x - b.x, a.y - b.y), angle = Math.atan2(b.y - a.y, b.x - a.x);
      const mid = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
      rig.zoom(this.pinch.dist / Math.max(1, dist));
      rig.rotate(angle - this.pinch.angle, 0);
      rig.pan(mid.x - this.pinch.mid.x, mid.y - this.pinch.mid.y, H);
      this.pinch = { dist, angle, mid };
      return;
    }
    if (this.stroke && g) {
      const last = this.stroke.last, dist = Math.max(Math.abs(g.x - last.x), Math.abs(g.y - last.y));
      this.stroke.g = g;
      if (dist) {
        this.stroke.last = { x: g.x, y: g.y };
        if (this.recent.length) this.recent[this.recent.length - 1].moved = true;
        // A fast pointer skips tiles: fill the gap, so that rivers and ridges have no holes
        for (let i = 1; i <= dist; i++) this.applyAt(Math.round(last.x + ((g.x - last.x) * i) / dist), Math.round(last.y + ((g.y - last.y) * i) / dist));
      }
      return;
    }
    if (this.clickTool) return;
    if (this.span) { if (g) { this.span.to = { x: g.x, y: g.y }; this.updateBrush(); } return; }
    if (this.drag) { if (g && p.moved) { this.dragTo(g); this.updateBrush(); } return; }
    if (p.type === 'touch' || p.button === 1 || (p.button === 0 && (this.tool.tool === 'camera' || this.tool.tool === 'select' || this.preview))) rig.pan(dx, dy, H);
    else if (p.button === 2) rig.rotate(-dx * 0.006, dy * 0.004);
  }

  up(e) {
    const p = this.pointers.get(e.pointerId);
    if (!p) return;
    this.pointers.delete(e.pointerId);
    this.cancelPress?.();
    if (this.pointers.size < 2) this.pinch = null;
    if (p.pressed) { this.clickTool = null; return; }
    if (this.drag) { if (p.moved) this.dropDrag(); else this.drag = null; this.updateBrush(); this.emit(); return; }
    if (this.stroke) { clearInterval(this.stroke.timer); this.stroke = null; this.emit(); }
    if (this.span) { this.endSpan(); this.updateBrush(); this.emit(); }
    if (this.clickTool && !p.moved) {
      const g = this.clickTool;
      if (this.tool.tool === 'start' || this.tool.tool === 'place') this.onPick(this.tool.tool, g.x, g.y);
      else if (this.tool.tool === 'area') { this.paste(g); this.emit(); }
      else { this.beginStroke(); this.applyAt(g.x, g.y); this.emit(); }
    }
    this.clickTool = null;
  }

  hover(g) {
    const changed = !this.hoverTile || this.hoverTile.x !== g.x || this.hoverTile.y !== g.y;
    this.hoverTile = { x: g.x, y: g.y };
    this.updateBrush();
    if (changed) this.emit();
  }

  // ---------- Brush display ----------

  makeBrush() {
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(65 * 3), 3));
    const line = new THREE.LineLoop(geo, new THREE.LineBasicMaterial({ color: 0xffe08a, transparent: true, opacity: 0.95, depthTest: false }));
    line.renderOrder = 999;
    line.frustumCulled = false;
    line.visible = false;
    return line;
  }

  updateBrush() {
    const b = this.brush, h = this.hoverTile;
    this.updateFrame();
    this.ghost = null;
    if (!b || !h || this.preview || this.tool.tool === 'camera' || this.tool.tool === 'select' || this.span || (this.tool.tool === 'area' && this.clip)) { if (b) b.visible = false; return; }
    const thing = this.sim.map.inBounds(h.x, h.y) ? this.thingAt(h.x, h.y) : null, valid = !thing || !checkThing(this.sim, thing);
    b.material.color.setHex(!thing ? GOLD : valid ? GREEN : RED);
    if (thing?.kind === 'building') { this.ghost = this.ghostOf(thing, valid); b.visible = false; return; }
    const r = ONE_TILE.has(this.tool.tool) ? 0.5 : PAINT_TOOLS.has(this.tool.tool) ? this.tool.r + 0.5 : this.tool.tool === 'shaft' ? 1.5 : this.tool.tool === 'spot' ? BUILDINGS.villageCenter.w / 2 : 0.5;
    const cx = h.x + 0.5, cz = h.y + 0.5;
    const pos = b.geometry.attributes.position;
    for (let i = 0; i < 65; i++) {
      const a = (i / 64) * Math.PI * 2;
      const x = cx + Math.cos(a) * r, z = cz + Math.sin(a) * r;
      pos.setXYZ(i, x, this.renderer.terrain.surfaceAt(x, z) + 0.08, z);
    }
    pos.needsUpdate = true;
    b.visible = true;
  }

  /** Building preview of the game renderer: green or red area under the model. */
  ghostOf(t, valid) {
    const s = this.sim.siteSize(t.type, t.x, t.y);
    return { type: t.type, x: t.x, y: t.y, w: s.w, h: s.h, valid };
  }

  /** Frame around the selected target, during a drag around its new place (red: it cannot stand there). */
  updateFrame() {
    const f = this.frameLine, d = this.drag;
    if (!f) return;
    const line = !this.preview && this.span && this.tool.tool === 'ramp' ? this.span : null;
    const r = this.preview ? null : line ? { w: 1, h: 1, ...line.from } : this.span ? this.spanRect() : this.tool.tool === 'area' && this.clip ? this.clipRect() : d ? { ...d.rect, x: d.x, y: d.y } : this.rectOf(this.selected);
    f.visible = !!r;
    if (!r) return;
    f.material.color.setHex(d && !d.valid ? RED : SELECTED);
    if (line) {
      // Ramp: narrow loop from one end to the other
      const { from: a, to: b } = line;
      this.outline(f, (t) => { const k = t < 0.5 ? t * 2 : 2 - t * 2; return [a.x + 0.5 + (b.x - a.x) * k, a.y + 0.5 + (b.y - a.y) * k]; });
      return;
    }
    this.outline(f, (t) => {
      const s = t * 4, k = Math.min(3, Math.floor(s)), u = s - k, a = 0.08;
      const x0 = r.x - a, y0 = r.y - a, w = r.w + 2 * a, h = r.h + 2 * a;
      return k === 0 ? [x0 + u * w, y0] : k === 1 ? [x0 + w, y0 + u * h] : k === 2 ? [x0 + w - u * w, y0 + h] : [x0, y0 + h - u * h];
    });
  }

  /** Lay a closed line onto the ground. @param {(t: number) => number[]} at point for 0 … 1 */
  outline(line, at) {
    const pos = line.geometry.attributes.position;
    for (let i = 0; i < 65; i++) { const [x, z] = at(i / 65); pos.setXYZ(i, x, this.renderer.terrain.surfaceAt(x, z) + 0.1, z); }
    pos.needsUpdate = true;
  }

  // ---------- Frame ----------

  frame(now) {
    const dt = Math.min(0.1, (now - this.last) / 1000);
    this.last = now;
    this.renderer.frame(1, dt, new Map(), { selected: new Set(), ghost: this.ghostNow(), hint: null, revealAll: true });
    if (this.waterAt && now > this.waterAt && !this.stroke) this.rebuildWater();
    if (now - (this.lastUi ?? 0) > 120) { this.lastUi = now; this.emit(); }
  }

  /** Events of an edit for the renderer. */
  show(events) {
    if (!events.length) return;
    this.renderer.onEvents(events);
    if (events.some((e) => e.type === 'terrainChanged')) this.waterAt = performance.now() + WATER_DELAY;
  }

  /**
   * Water depends on the ground (depth, distance to the bank) and is computed once per world – the game never changes
   * it. The editor builds it anew after a stroke, with the same parts as the renderer.
   */
  rebuildWater() {
    this.waterAt = 0;
    const r = this.renderer, old = r.water;
    r.scene.remove(r.waterChunks, old.decor.group);
    r.waterChunks.traverse((o) => { if (o.geometry && o.geometry !== old.mesh.geometry) o.geometry.dispose(); });
    old.dispose();
    r.water = new Water(r.terrain, r.quality);
    r.terrain.water = r.water.mesh;
    patchFog(r.water.material);
    r.waterChunks = splitGridMesh(r.water.mesh, 32);
    r.scene.add(r.waterChunks, r.water.decor.build(this.sim.bridgeSites ?? []));
    patchFog(r.water.decor.material);
    patchFog(r.water.decor.ringMaterial);
  }

  /** Ghost of this frame: the building to be placed or the one being dragged. */
  ghostNow() {
    const d = this.drag, t = d?.target.type === 'thing' ? this.sim.things[d.target.i] : null;
    if (t?.kind === 'building' && (d.x !== d.rect.x || d.y !== d.rect.y)) return this.ghostOf({ ...t, x: d.x, y: d.y }, d.valid);
    return this.ghost ?? null;
  }

  /** Selected target with everything the property card shows. */
  selection() {
    const t = this.selected, sim = this.sim, rect = this.preview ? null : this.rectOf(t);
    if (!t || !rect) return null;
    const out = { target: t, rect };
    if (t.type === 'thing') out.thing = { ...sim.things[t.i] };
    if (t.type === 'node') { const e = sim.entities.get(sim.map.owner[sim.map.idx(t.x, t.y)]); if (!e) return null; out.node = { kind: e.kind, res: e.res, amount: e.amount }; }
    if (t.type === 'shaft') out.res = sim.shafts.find((s) => s.x === t.x && s.y === t.y)?.res;
    return out;
  }

  /** Screen position of a tile (labels for places and start spots). */
  screenOf(x, y) {
    const r = this.renderer;
    const p = r.project?.(x + 0.5, r.terrain.surfaceAt(x + 0.5, y + 0.5) + 0.3, y + 0.5);
    return p ?? null;
  }

  emit() {
    const sim = this.sim;
    const h = this.hoverTile;
    this.onUi({
      tool: { ...this.tool },
      hover: h ? tileInfo(sim, h.x, h.y) : null,
      size: { w: sim.map.width, h: sim.map.height },
      thing: { building: { ...this.thing.building }, figure: { ...this.thing.figure } },
      selection: this.selection(),
      clip: this.clip ? { w: this.clip.w, h: this.clip.h } : null,
      // Buildings that figures can guard, names already taken
      camps: (sim.things ?? []).filter((t) => t.kind === 'building' && t.owner === 'bandits' && t.name).map((t) => t.name),
      canUndo: this.undoStack.length > 0, canRedo: this.redoStack.length > 0,
      preview: this.preview,
      errors: this.preview ? sim.mission?.script?.state.errors ?? [] : [],
      console: this.preview ? (sim.mission?.script?.state.console ?? []).slice(-40) : [],
      hints: this.preview ? sim.mission?.script?.state.missionHints ?? [] : [],
      counts: {
        trees: [...sim.entities.values()].filter((e) => e.kind === 'tree').length,
        piles: [...sim.entities.values()].filter((e) => e.kind === 'pile').length,
        items: sim.map.items.size,
        spots: sim.spots.length, shafts: sim.shafts.length, things: sim.things?.length ?? 0,
      },
      starts: sim.starts.map((s, i) => ({ i, x: s.x, y: s.y, screen: this.screenOf(s.x, s.y) })),
      places: Object.entries(this.preview ? sim.mission?.script?.state.places ?? {} : this.scenario.world?.places ?? {})
        .map(([name, p]) => ({ name, ...p, screen: this.screenOf(p.x, p.y) })),
    });
  }
}

export { deriveFlags, fromB64, RESERVED };
