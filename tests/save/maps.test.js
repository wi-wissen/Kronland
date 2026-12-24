// Own maps in the browser (src/save/maps.js) and as files (src/levels/package.js): the world survives both unchanged.

import { describe, it, expect } from 'vitest';
import { MapStore } from '../../src/save/maps.js';
import { MemoryBackend } from '../../src/save/backends.js';
import { PACKAGE_LIMITS, readLevelFile, writeLevelZip } from '../../src/levels/package.js';
import { emptyMap, randomMap } from '../../src/sim/editor/starts.js';
import { editorSim, withTerrain } from '../../src/sim/editor/edit.js';
import { applyThing } from '../../src/sim/editor/things.js';
import { ownMapOptions } from '../../src/sim/ownMap.js';
import { Sim } from '../../src/sim/sim.js';

const json = (v) => JSON.parse(JSON.stringify(v));
const hashOf = (map) => new Sim(ownMapOptions(json(map), { players: 2, heroes: ['nelia', 'malvor'], seed: 1 })).hash();

function mapWithThings() {
  const s = emptyMap({ size: 64, players: 2 }), sim = editorSim(s);
  for (const thing of [{ kind: 'building', type: 'tower', x: 30, y: 30, owner: 0, name: 'gate' }, { kind: 'troop', def: 'sword1', x: 40, y: 20, owner: 'bandits' }]) expect(applyThing(sim, { op: 'add', thing }).error).toBeNull();
  return withTerrain(s, sim);
}

describe('own maps', () => {
  it('saved, listed, replaced, deleted; the opened map is the same world', async () => {
    const store = new MapStore(new MemoryBackend()), map = mapWithThings();
    const a = await store.save(map);
    expect(await store.list()).toMatchObject([{ id: a.id, size: 64, seats: 2, kind: 'map' }]);
    const back = await store.open(a.id);
    expect(back).toEqual(json(map));
    expect(hashOf(back)).toBe(hashOf(map));
    await store.save({ ...map, title: { de: 'Neu', en: 'New' } }, a.id);
    const b = await store.save(map);
    expect((await store.list()).map((m) => m.id).sort()).toEqual([a.id, b.id].sort());
    expect((await store.open(a.id)).title.de).toBe('Neu');
    await store.delete(a.id);
    expect((await store.list()).map((m) => m.id)).toEqual([b.id]);
    await expect(store.open(a.id)).rejects.toMatchObject({ code: 'editor.err.mapMissing' });
  });

  it('as .zip and as .json file', async () => {
    const map = mapWithThings();
    const zip = await readLevelFile(new File([await writeLevelZip(map)], 'my.zip'));
    expect(zip.problems).toEqual([]);
    expect(zip.scenario.world).toEqual(json(map).world);
    expect(hashOf(zip.scenario)).toBe(hashOf(map));
    const plain = await readLevelFile(new File([JSON.stringify(map)], 'my.json'));
    expect(plain.scenario).toEqual(json(map));
    expect((await readLevelFile(new File(['{"world":{}}'], 'x.json'))).scenario).toBeNull();
  });

  it('a full 128 map stays inside the package limits', async () => {
    const s = randomMap({ size: 128, players: 4, seed: 7 }), map = withTerrain(s, editorSim(s));
    const back = await readLevelFile(new File([await writeLevelZip(map)], 'big.zip'));
    expect(back.problems).toEqual([]);
    expect(JSON.stringify(map).length).toBeLessThan(PACKAGE_LIMITS.json / 2);
  });
});
