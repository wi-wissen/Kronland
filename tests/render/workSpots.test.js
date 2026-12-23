import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import { WorkPlaces, placeSpot, workSpots, worksIn } from '../../src/render/workSpots.js';
import { BUILDINGS } from '../../src/sim/data/buildings.js';
import { OWN_BUILDING_ASSETS, ownBuildingPit, ownBuildingZero } from '../../src/render/assets.js';
import { SPOTS } from '../../src/render/buildingData.js';
import { CLIP_KEYS, clipSource, resolveClip } from '../../src/render/characters.js';

const B = (id = 1, level = 0) => ({ id, kind: 'building', type: 'smithy', level, done: true });
const W = (id, o = {}) => ({ id, kind: 'worker', state: 'working', inside: true, workplace: 1, ...o });
/** Small world with the frame loop of the renderer: places of all workers in map order. */
function world(b, workers) {
  const ents = new Map([b, ...workers].map((e) => [e.id, e])), wp = new WorkPlaces();
  const list = () => workSpots(b.type, b.level);
  return { ents, wp, frame: () => Object.fromEntries([...ents.values()].filter((e) => e.kind === 'worker').map((w) => {
    const s = wp.spotFor(w, b, (id) => ents.get(id));
    return [w.id, s ? list().indexOf(s) : null];
  })) };
}

/** Building types whose models have places. */
const TYPES = Object.keys(OWN_BUILDING_ASSETS).filter((t) => OWN_BUILDING_ASSETS[t].some((n) => SPOTS[n]));

describe('Work places at buildings', () => {
  it('only a worker working in his finished building stands there', () => {
    const b = B();
    expect(worksIn(W(5), b)).toBe(true);
    for (const o of [{ state: 'eating' }, { state: 'sleeping' }, { state: 'walk', inside: false }, { state: 'waiting', inside: false }, { workplace: 2 }, { kind: 'unit' }]) expect(worksIn(W(5, o), b)).toBe(false);
    expect(worksIn(W(5), { ...b, done: false })).toBe(false); // upgrade, construction site
    expect(worksIn(W(5), undefined)).toBe(false); // destroyed
    expect(worksIn(undefined, b)).toBe(false);
  });

  it('one worker per place, the rest stays invisible, nobody hops between frames', () => {
    const b = B(), w = [W(5), W(6), W(7)], g = world(b, w);
    const first = g.frame();
    expect(first).toEqual({ 5: 0, 6: 1, 7: null });
    for (let i = 0; i < 5; i++) expect(g.frame()).toEqual(first);
    // the smith at the anvil fetches iron: his place goes to the one waiting inside, the other keeps his
    w[0].inside = false; w[0].state = 'walk';
    expect(g.frame()).toEqual({ 5: null, 6: 1, 7: 0 });
    w[0].inside = true; w[0].state = 'working';
    expect(g.frame()).toEqual({ 5: null, 6: 1, 7: 0 });
    // gone for good (emigrated)
    g.ents.delete(7);
    expect(g.frame()).toEqual({ 5: 0, 6: 1 });
  });

  it('a place with special work only goes to figures that can do it, the others take the next one', () => {
    const b = B(), get = (id) => ({ 5: W(5), 6: W(6), 7: W(7) })[id], wp = new WorkPlaces(), can = (id) => (s) => s.clip === 'idle' || id === 7;
    const at = (id) => { const s = wp.spotFor(get(id), b, get, can(id)); return s ? workSpots('smithy', 0).indexOf(s) : null; };
    expect([at(5), at(6), at(7)]).toEqual([1, null, 0]);
    expect([at(5), at(6), at(7)]).toEqual([1, null, 0]);
  });

  it('upgrade: empty while being built, afterwards the places of the new level', () => {
    const b = B(), g = world(b, [W(5), W(6), W(7), W(8)]);
    g.frame();
    b.level = 1; b.done = false;
    expect(g.frame()).toEqual({ 5: null, 6: null, 7: null, 8: null });
    b.done = true;
    expect(g.frame()).toEqual({ 5: 0, 6: 1, 7: 2, 8: null });
    g.wp.prune(() => false);
    expect(g.wp.held.size).toBe(0);
  });

  it('buildings without an entry have no places', () => {
    const b = { ...B(), type: 'residence' };
    expect(workSpots('residence', 0)).toEqual([]);
    expect(workSpots('smithy', 7)).toBe(workSpots('smithy', 1)); // like the model: the last entry applies to higher levels
    expect(new WorkPlaces().spotFor(W(5), b, () => null)).toBe(null);
  });

  it('places turn with the building', () => {
    const s = { x: 1, z: 0.5, y: 0.1, yaw: 0.2, clip: 'idle' }, at = { x: 10, y: 2, z: 20 };
    expect(placeSpot(s, at)).toEqual({ x: 11, y: 2.1, z: 20.5, yaw: 0.2 });
    const q = placeSpot(s, at, Math.PI / 2); // like rotation.y in three.js: +x → −z
    expect(q.x).toBeCloseTo(10.5); expect(q.z).toBeCloseTo(19); expect(q.yaw).toBeCloseTo(0.2 + Math.PI / 2);
  });

  it('entries fit the game: every level, inside the plot, known clips, not more places than workers', () => {
    expect(Object.keys(SPOTS).filter((n) => !Object.values(OWN_BUILDING_ASSETS).flat().includes(n))).toEqual([]);
    for (const type of TYPES) {
      const def = BUILDINGS[type], levels = OWN_BUILDING_ASSETS[type].map((n) => SPOTS[n] ?? []);
      expect(levels.length, type).toBe(def.levels.length);
      levels.forEach((spots, l) => {
        if (def.levels[l].workers) expect(spots.length, `${type} ${l}`).toBeLessThanOrEqual(def.levels[l].workers); // barracks and village centre have none: places stay empty
        for (const s of spots) {
          expect(Math.abs(s.x), `${type} ${l}`).toBeLessThan(def.w / 2); expect(Math.abs(s.z), `${type} ${l}`).toBeLessThan(def.h / 2);
          expect(CLIP_KEYS, `${type} ${l}`).toContain(s.clip);
        }
        spots.forEach((a, i) => spots.forEach((c, j) => { if (j > i) expect(Math.hypot(a.x - c.x, a.z - c.z), `${type} ${l}`).toBeGreaterThan(0.35); }));
      });
    }
  });

  it('building models with places are built in tiles around the centre of the plot, so the places fit', async () => {
    await MeshoptDecoder.ready;
    const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
    for (const type of TYPES) for (const n of OWN_BUILDING_ASSETS[type]) {
      expect(ownBuildingZero(`buildings/${n}`), n).toBe(true);
      const { getBounds } = await import('@gltf-transform/core');
      const { min, max } = getBounds((await io.read(`public/models/buildings/${n}.glb`)).getRoot().listScenes()[0]);
      const { w, h } = BUILDINGS[type];
      const reach = 0.75; // flags, sails and jibs may reach over the edge of the plot
      expect(min[0], n).toBeGreaterThan(-w / 2 - reach); expect(max[0], n).toBeLessThan(w / 2 + reach);
      expect(min[2], n).toBeGreaterThan(-h / 2 - reach); expect(max[2], n).toBeLessThan(h / 2 + reach);
      expect(max[0] - min[0], n).toBeGreaterThan(w * 0.65); expect(max[2] - min[2], n).toBeGreaterThan(h * 0.65);
      expect(min[1], n).toBeLessThanOrEqual(0.01); expect(min[1], n).toBeGreaterThan(ownBuildingPit(n) ? -2.5 : -0.6);
    }
  });
});

describe('Clip without the tools the building brings', () => {
  const manifest = JSON.parse(readFileSync('public/models/characters/manifest.json', 'utf8'));
  it('is derived from a clip of the file, models without it hammer as before', () => {
    expect(clipSource('forge', { forge: { from: 'hammer', bones: ['anvil'] } })).toEqual({ source: 'hammer', bones: ['anvil'] });
    expect(clipSource('walk', undefined)).toEqual({ source: 'walk', bones: [] });
    expect(resolveClip('forge', (k) => k === 'hammer')).toBe('hammer');
    for (const [name, def] of Object.entries(manifest.models)) for (const [k, h] of Object.entries(def.clipHide ?? {})) {
      expect(Object.values(def.clips), name).toContain(k);
      expect(Object.values(def.clips), name).toContain(h.from);
    }
  });
});
