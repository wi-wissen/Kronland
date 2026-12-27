// Lawn: bundles that end one by one, zones of short and tall grass, nothing under houses. Without WebGL (nothing is painted).
import { describe, expect, it, vi } from 'vitest';
import * as THREE from 'three';

vi.mock('../../src/render/textures.js', () => ({
  TEX_REPEAT: 6, ROCK_REPEAT: 9,
  terrainTextures: () => new Proxy({}, { get: () => new THREE.Texture() }),
}));

const { BLADE, CELL, SWARD, Sward, levelAt, shareAt, swardGeometry, tallField } = await import('../../src/render/sward.js');
const { DRIFT_COLOURS, DRIFT_KINDS, flowerDrift } = await import('../../src/render/meadow.js');
const { TileMap, CLIFF, OCCUPIED, WATER } = await import('../../src/sim/map.js');
const { Terrain } = await import('../../src/render/terrain.js');
const { QUALITY_PRESETS } = await import('../../src/render/quality.js');

function world(tier = 'high') {
  const map = new TileMap(32, 32);
  map.heights.fill(720);
  for (let x = 0; x < 32; x++) map.flags[map.idx(x, 0)] |= CLIFF;
  const terrain = new Terrain(map, 0, { ...QUALITY_PRESETS[tier], margin: 4 });
  const field = tallField(map, terrain), set = SWARD[tier], shared = {};
  const geometry = set.reach ? swardGeometry(set) : null, material = set.reach ? new THREE.MeshBasicMaterial() : null;
  const lawn = new Sward({ renderer: null, map, terrain, shared, tier, geometry, material, macro: new THREE.Texture(), grass: new THREE.Texture(), field, rects: () => terrain.pads.values() });
  return { map, terrain, field, lawn, shared };
}
const texel = (lawn, x, z) => { const o = (Math.floor(z * 4) * lawn.field.w + Math.floor(x * 4)) * 4; return [...lawn.data.slice(o, o + 3)]; };
/** Camera above a place, sees everything */
const all = { intersectsSphere: () => true };

describe('lawn around the camera', () => {
  it('thins out with the distance and no cell drops a bundle that is still seen', () => {
    const { reach, shares } = SWARD.high;
    expect(shareAt(0, reach)).toBe(1);
    expect(shareAt(reach, reach)).toBe(0);
    for (let d = 0; d < reach; d += 0.25) {
      const l = levelAt(d, reach, shares);
      expect(shares[l]).toBeGreaterThanOrEqual(shareAt(d, reach));
    }
    expect(levelAt(reach + 1, reach, shares)).toBe(-1);
  });

  it('bundles lie in their cell, evenly for every beginning of the list, and stay below the knee', () => {
    const g = swardGeometry(SWARD.high), { strips } = g.userData, foot = g.attributes.aFoot;
    const quarter = [0, 0, 0, 0], first = strips * 0.3;
    for (let s = 0, per = foot.count / strips; s < first; s++) {
      const x = foot.getX(s * per), z = foot.getY(s * per);
      expect(Math.min(x, z)).toBeGreaterThan(-0.2);
      expect(Math.max(x, z)).toBeLessThan(CELL + 0.2);
      quarter[(x > CELL / 2 ? 1 : 0) + (z > CELL / 2 ? 2 : 0)]++;
    }
    expect(Math.min(...quarter)).toBeGreaterThan(first / 8);
    g.computeBoundingBox();
    expect(g.boundingBox.max.y * BLADE).toBeLessThan(0.36);
    expect(g.index.count).toBe(g.userData.far.count * 3);
  });

  it('draws cells near the camera only, each once', () => {
    const { lawn, shared } = world();
    lawn.update(all, new THREE.Vector3(16, 8, 16), 0.3);
    expect(shared.uLawn.value).toBeCloseTo(SWARD.high.reach * 0.3);
    const seen = new Set();
    let n = 0;
    for (const m of lawn.meshes) for (let i = 0; i < m.geometry.instanceCount; i++, n++) seen.add(`${m.geometry.attributes.aCell.getX(i)}:${m.geometry.attributes.aCell.getY(i)}`);
    expect(n).toBeGreaterThan(5);
    expect(seen.size).toBe(n);
    lawn.update(all, new THREE.Vector3(16, 90, 16));
    expect(lawn.meshes.every((m) => m.geometry.instanceCount === 0)).toBe(true);
  });

  it('"low" has the map for the ground, but no blades', () => {
    const { lawn, terrain } = world('low');
    expect(lawn.meshes).toEqual([]);
    expect(lawn.data.some((v) => v > 0)).toBe(true);
    // the zones reach every corner of the mesh: on "low" the rocks append none of their own (cliffDetail 1)
    const { aTall, position } = terrain.geometry.attributes;
    expect(terrain.cliff.points.length).toBe(0);
    expect(aTall.count).toBe(position.count);
    const k = Math.round((12 + terrain.M) * terrain.R) * terrain.GW + Math.round((12 + terrain.M) * terrain.R);
    // height upside down: a mesh without the attribute gets a = 1, short grass
    expect(1 - aTall.getW(k)).toBeCloseTo(texel(lawn, 12, 12)[1] / 255, 5);
    lawn.update(all, new THREE.Vector3(16, 8, 16));
  });
});

describe('map of the lawn', () => {
  it('nothing grows under a house, short grass beside it, as soon as it stands', () => {
    const { terrain, lawn } = world();
    expect(texel(lawn, 12.5, 12.5)[0]).toBe(255);
    const beside = texel(lawn, 9.6, 12.5)[1];
    terrain.setPad(1, 10, 10, 4, 4);
    lawn.update(all, new THREE.Vector3(16, 8, 16));
    expect(texel(lawn, 12.5, 12.5).slice(0, 2)).toEqual([0, 0]);
    expect(texel(lawn, 9.6, 12.5)[0]).toBe(255);
    expect(texel(lawn, 9.6, 12.5)[1]).toBeLessThanOrEqual(beside * 0.2);
    terrain.clearPad(1);
    lawn.update(all, new THREE.Vector3(16, 8, 16));
    expect(texel(lawn, 12.5, 12.5)[0]).toBe(255);
  });

  it('no blade on cliffs: they are drawn as broken rock, not where heightAt() says', () => {
    expect(texel(world().lawn, 12.5, 0.5)[0]).toBe(0);
  });

  it('grass is tall at the foot of rocks and low among flowers', () => {
    const { field } = world();
    let foot = 0, n = 0;
    for (let x = 1; x < 31; x += 0.25) if (flowerDrift(x, 1.2).amount === 0) { foot += field.at(x, 1.2); n++; }
    expect(foot / n).toBeGreaterThan(0.6);
    for (let z = 3; z < 31; z++) for (let x = 0; x < 31; x++) if (flowerDrift(x + 0.125, z + 0.125).amount > 0.95) expect(field.at(x + 0.125, z + 0.125)).toBeLessThan(0.25);
  });
});

describe('ground for the plants', () => {
  it('the ground paints islands of flowers in their own colour, none under a house', () => {
    const { map, terrain, lawn } = world('low');
    let x = 0, z = 0, d;
    do { x += 0.5; if (x >= 30) { x = 0.5; z += 0.5; } d = flowerDrift(x + 0.125, z + 0.125); } while (z < 2 || d.amount < 0.7 || d.kind === 'clover');
    const o = (Math.floor(z * 4) * lawn.field.w + Math.floor(x * 4)) * 4, colour = DRIFT_COLOURS[DRIFT_KINDS.indexOf(d.kind)];
    for (let q = 0; q < 3; q++) expect(lawn.bloom[o + q] / 255).toBeCloseTo(colour[q] * d.amount, 1);
    expect(lawn.data[o + 3]).toBe(255);
    expect(terrain.geometry.attributes.aTall.array.some((v, i) => i % 4 < 3 && v > 0.3)).toBe(true);
    map.flags[map.idx(x | 0, z | 0)] |= OCCUPIED;
    lawn.refresh();
    expect([...lawn.bloom.slice(o, o + 3)]).toEqual([0, 0, 0]);
  });

  it('a hem of tall grass runs along the shore, behind the sand', () => {
    const map = new TileMap(32, 32);
    map.heights.fill(720);
    for (let y = 0; y < 32; y++) for (let x = 0; x < 8; x++) { map.heights[map.idx(x, y)] = 200; map.flags[map.idx(x, y)] |= WATER; }
    const terrain = new Terrain(map, 540, { ...QUALITY_PRESETS.high, margin: 4 }), field = tallField(map, terrain), bare = tallField(map, { forest: terrain.forest });
    const mean = (f, x) => { let s = 0; for (let z = 0; z < 32; z += 0.25) s += f.at(x, z); return s / 128; };
    expect(mean(field, 10.2)).toBeGreaterThan(mean(bare, 10.2) + 0.15);
    expect(mean(field, 20)).toBe(mean(bare, 20));
  });

  it('textures repeat height and normals of the mesh, also after levelling', () => {
    const { map, terrain } = world(), { tGround } = terrain.groundTextures();
    map.heights.fill(1080, map.idx(0, 20));
    terrain.updateArea(0, 20, 32, 12);
    for (const k of [0, 500, terrain.grid.length - 1]) expect(tGround.image.data[k * 4]).toBeCloseTo(terrain.grid[k], 5);
    const n = terrain.geometry.attributes.normal.array, k = Math.round((20 + terrain.M) * terrain.R) * terrain.GW + 30;
    expect(tGround.image.data[k * 4 + 2]).toBeCloseTo(n[k * 3 + 2], 5);
  });

  it('is uploaded whole the first time and by rows after that', () => {
    const { terrain } = world(), { tGround } = terrain.groundTextures();
    terrain.updateArea(3, 3, 2, 2);
    expect(tGround.updateRanges).toEqual([]);
    tGround.onUpdate(tGround);
    terrain.updateArea(3, 3, 2, 2);
    expect(tGround.updateRanges.length).toBeGreaterThan(0);
  });
});
