// Distance: haze in all shaders, the sea beyond the terrain, coast instead of a cut edge. Without WebGL.
import { describe, expect, it, vi } from 'vitest';
import * as THREE from 'three';

vi.mock('../../src/render/textures.js', () => ({
  TEX_REPEAT: 6, ROCK_REPEAT: 9,
  terrainTextures: () => new Proxy({}, { get: () => new THREE.Texture() }),
}));

const { hazeAt, installHaze, FarSea, SEA_REACH, skyInView } = await import('../../src/render/horizon.js');
const { MOODS } = await import('../../src/render/environment.js');
const { Terrain } = await import('../../src/render/terrain.js');
const { buildField } = await import('../../src/render/water.js');
const { TileMap, WATER } = await import('../../src/sim/map.js');
const { QUALITY_PRESETS } = await import('../../src/render/quality.js');
const { PITCH_MIN, MAX_DIST } = await import('../../src/render/CameraRig.js');

/** Island map: land up to every border but the western one. */
function world(tier) {
  const map = new TileMap(40, 40);
  map.heights.fill(900);
  for (let y = 0; y < 40; y++) for (let x = 0; x < 4; x++) { map.heights[map.idx(x, y)] = 200; map.flags[map.idx(x, y)] |= WATER; }
  return new Terrain(map, 540, { ...QUALITY_PRESETS[tier] });
}

describe('haze', () => {
  it('grows steadily from none to all', () => {
    expect(hazeAt(-1)).toBe(0);
    expect(hazeAt(1)).toBeCloseTo(1, 6);
    for (let t = 0, last = 0; t <= 1; t += 0.01) { const v = hazeAt(t); expect(v).toBeGreaterThanOrEqual(last - 1e-9); expect(v - last).toBeLessThan(0.05); last = v; }
  });

  it('is in the chunk of three.js, once', () => {
    const { fog_fragment: f } = THREE.ShaderChunk;
    expect(f).toContain('kHazeT');
    expect(installHaze()).toBe(true);
    expect(THREE.ShaderChunk.fog_fragment).toBe(f);
    expect(installHaze(/** @type {any} */ ({ fog_fragment: 'something else' }))).toBe(false);
  });

  it('is complete where the sea ends, in every weather', () => {
    for (const m of Object.values(MOODS)) { expect(m.fogFar).toBeLessThan(SEA_REACH); expect(m.fogNear).toBeGreaterThan(MAX_DIST * 0.75); }
  });
});

describe('sea beyond the terrain', () => {
  it('closes the ring around the water plane without a gap and only counts while it is in the picture', () => {
    const sea = new FarSea(new THREE.MeshBasicMaterial(), { M: 40, W: 120, H: 100 }, 1);
    const inside = (x, z) => sea.strips.some(([a, b, c, d]) => x >= a && x <= c && z >= b && z <= d);
    for (let x = -200; x <= 300; x += 7) for (let z = -200; z <= 300; z += 7) expect(inside(x, z)).toBe(!(x > -39.5 && x < 79.5 && z > -39.5 && z < 59.5));
    // seen from above
    const p = sea.mesh.geometry.attributes.position, idx = sea.mesh.geometry.index.array, v = [0, 1, 2].map((i) => new THREE.Vector3().fromBufferAttribute(p, idx[i]));
    expect(v[1].sub(v[0]).cross(v[2].sub(v[0])).y).toBeGreaterThan(0);
    sea.update(/** @type {any} */ ({ intersectsBox: () => false }));
    expect(sea.mesh.visible).toBe(false);
  });

  it('the sky is drawn only when it can be seen', () => {
    const cam = new THREE.PerspectiveCamera(40, 1.6, 0.3, 700);
    const look = (pitch, dist) => { cam.position.set(0, Math.sin(pitch) * dist, Math.cos(pitch) * dist); cam.lookAt(0, 0, 0); cam.updateMatrixWorld(); return skyInView(cam, 0); };
    expect(look(0.95, 68)).toBe(false);
    expect(look(0.3, 6)).toBe(true);
    expect(look(PITCH_MIN - 0.1, 68)).toBe(true);
  });
});

describe('edge of the land', () => {
  it.each(['low', 'high'])('land goes down to the sea before the terrain ends (%s)', (tier) => {
    const t = world(tier), { M, W, H } = t;
    let lowest = Infinity, highest = -Infinity;
    for (let i = -M; i <= W + M; i++) for (const [x, z] of [[i, -M], [i, H + M], [W + M, Math.min(H + M, i)]]) { const y = t.heightAt(x, z) - t.surfaceY; lowest = Math.min(lowest, y); highest = Math.max(highest, y); }
    expect(highest).toBeLessThan(-1.5);
    // the map itself keeps its land up to the border, and right behind it nothing drops
    for (let y = 5; y < 35; y++) { expect(t.heightAt(39.5, y)).toBeGreaterThan(t.surfaceY + 0.5); expect(t.heightAt(41, y)).toBeGreaterThan(t.surfaceY + 0.5); }
  });

  it('the field map of the water is deep all along its edge, so the sea beyond goes on in the same colour', () => {
    const f = buildField(world('low')), depth = (x, y) => THREE.DataUtils.fromHalfFloat(f.data[(y * f.w + x) * 4]);
    for (let x = 0; x < f.w; x += 5) for (const y of [0, f.h - 1]) expect(depth(x, y)).toBeGreaterThan(2.9);
  });

  it('open water shows no fold along the border of the map: its drawn depth grows before it, the terrain stays as it is', () => {
    const map = new TileMap(40, 40);
    map.heights.fill(200); map.flags.fill(WATER);
    const t = new Terrain(map, 540, { ...QUALITY_PRESETS.low }), f = buildField(t);
    const depth = (x, z) => THREE.DataUtils.fromHalfFloat(f.data[(Math.floor((z + f.M) * 2) * f.w + Math.floor((x + f.M) * 2)) * 4]);
    const real = t.surfaceY - t.heightAt(20, 20);
    expect(depth(20, 20)).toBeCloseTo(real, 1);
    // where the sea gets half a tile deeper than the ground of the map: inside its border, and on a winding line, not a straight one
    const line = [];
    for (let z = 4; z < 36; z += 2) { let x = 12; while (x > -12 && depth(x, z) < real + 0.5) x -= 0.5; line.push(x); }
    expect(line.reduce((a, b) => a + b) / line.length).toBeGreaterThan(0);
    expect(Math.max(...line) - Math.min(...line)).toBeGreaterThan(2);
  });
});
