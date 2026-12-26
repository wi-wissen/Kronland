import { describe, it, expect, vi } from 'vitest';
import * as THREE from 'three';
import { readFileSync } from 'node:fs';
import { easeOn, findParts, moveParts } from '../../src/render/movingParts.js';
import { flies, injectWave, prepareWaves, setWave, waveObject, waveOffset, waveUniforms } from '../../src/render/wave.js';
import { Particles } from '../../src/render/effects.js';
import { USUAL_WIND, blow } from '../../src/render/wind.js';
import { EFFECT_KINDS, GRAVITY, buildingEffects, emitEffects, jetOf, modelEffects, runEffects, strikerOf, times } from '../../src/render/buildingEffects.js';
import { EFFECTS } from '../../src/render/buildingData.js';
import { OWN_BUILDING_ASSETS, ownBuildingPit } from '../../src/render/assets.js';
import { CAMPFIRE_ASSET, RUIN_ASSETS } from '../../src/render/models.js';
import { BUILDINGS } from '../../src/sim/data/buildings.js';
import { workSpots } from '../../src/render/workSpots.js';

const Z = { x: 0, y: 0, z: 1 };
const node = (extras) => { const g = new THREE.Group(); Object.assign(g.userData, extras); return g; };
const angle = (g) => 2 * Math.atan2(g.quaternion.z, g.quaternion.w);
/** Header of a GLB. */
const gltf = (file) => { const b = readFileSync(file); return JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)).toString()); };

describe('Moving nodes of a building model', () => {
  it('turn keeps turning, swing goes to and fro, both still without time passing', () => {
    const t = node({ turn: { axis: Z, speed: 2 } }), s = node({ swing: { axis: Z, angle: 0.2, speed: 1 } }), root = new THREE.Group().add(t, s);
    const parts = findParts(root);
    expect(parts).toEqual([t, s]);
    moveParts(parts, { time: Math.PI / 4 });
    expect(angle(t)).toBeCloseTo(Math.PI / 2); expect(angle(s)).toBeCloseTo(0.2 * Math.sin(Math.PI / 4));
    for (let i = 0; i < 200; i++) { moveParts(parts, { time: i * 0.1, seed: 12345 }); expect(Math.abs(angle(s))).toBeLessThanOrEqual(0.2001); }
  });

  it('when work: starts and stops softly, holds still at rest and while paused', () => {
    const s = node({ swing: { axis: Z, angle: 0.2, speed: 3, when: 'work' } }), run = (work, dt, n) => { for (let i = 0; i < n; i++) moveParts([s], { time: 1e4 + i, dt, work }); };
    run(false, 0.05, 40); expect(angle(s)).toBeCloseTo(0);
    let last = 0, step = 0;
    for (let i = 0; i < 100; i++) { run(true, 1 / 60, 1); step = Math.max(step, Math.abs(angle(s) - last)); last = angle(s); }
    expect(step).toBeLessThan(0.2 * 3 / 60 + 0.004); // no jump
    run(true, 0, 5); expect(angle(s)).toBeCloseTo(last); // paused
    run(false, 0.05, 20); expect(angle(s)).toBeCloseTo(0);
    expect(easeOn(0.9, true, 1)).toBe(1); expect(easeOn(0.1, false, 1)).toBe(0);
  });

  it('windmills, wheels, vanes and clock hands are nodes of their own, near and middle level', () => {
    const want = { farm2: 1, farm3: 1, windwheel: 2, weather_tower: 2, clock: 11 };
    for (const [n, turns] of Object.entries(want)) for (const lod of ['', '.lod1']) {
      expect(gltf(`public/models/buildings/${n}${lod}.glb`).nodes.filter((o) => o.extras?.turn).length, n + lod).toBe(turns);
    }
  });
});

describe('Cloth in the wind', () => {
  /** Node like in the compressed files: mount turned, mesh scaled below the wave node. */
  const flag = (extra = {}) => {
    const n = node({ wave: { dir: { x: 1, y: 0, z: 0 }, amount: 0.05, ...extra } }), m = new THREE.Mesh(new THREE.PlaneGeometry(2, 1, 6, 2).translate(1, 0, 0), new THREE.MeshStandardMaterial());
    m.scale.setScalar(0.2); n.add(m);
    const mount = new THREE.Group(); mount.rotation.y = 0.9; mount.position.set(1, 2, 3); mount.add(n);
    return { root: new THREE.Group().add(mount), n, m };
  };

  it('is fixed at the pole and stays within its amount', () => {
    let max = 0;
    for (let k = 0; k < 400; k++) { expect(Math.abs(waveOffset(0, k * 0.07))).toBe(0); for (const t of [0.3, 0.7, 1]) max = Math.max(max, Math.abs(waveOffset(t, k * 0.07, k))); }
    expect(max).toBeLessThanOrEqual(1); expect(max).toBeGreaterThan(0.8);
  });

  it('attribute: place along the cloth and swing in tiles, whatever the scale of the mesh', () => {
    const { root, m } = flag();
    expect(prepareWaves(root)).toBe(1);
    const a = m.geometry.attributes.aWave, p = m.geometry.attributes.position;
    for (let i = 0; i < p.count; i++) {
      expect(a.getW(i)).toBeCloseTo(p.getX(i) / 2);
      expect(Math.abs(a.getZ(i)) * 0.2).toBeCloseTo(0.05); expect(a.getX(i)).toBeCloseTo(0); expect(a.getY(i)).toBeCloseTo(0);
    }
  });

  it('flags fly with the wind, laundry stays on its line: the length of the cloth goes along with every scale', () => {
    const { root, n, m } = flag();
    prepareWaves(root);
    expect(m.geometry.attributes.aFly.getX(0)).toBe(0); // a node without the name of a flag
    n.name = 'flag2'; prepareWaves(root);
    const a = m.geometry.attributes.aWave, swing = new THREE.Vector3().fromBufferAttribute(a, 0).length();
    expect(m.geometry.attributes.aFly.getX(0) * swing).toBeCloseTo(2, 4); // the plane is 2 long in its own space
    expect(['flag', 'flag2', 'banner', 'wash1', 'sheet', 'valance3', undefined].map(flies)).toEqual([true, true, true, false, false, false, false]);
    // the sphere for the check of the view holds the cloth in any direction
    const ball = m.geometry.boundingSphere, p = m.geometry.attributes.position;
    for (let i = 0; i < p.count; i++) for (let k = 0; k < 16; k++) {
      const turned = new THREE.Vector3(p.getX(i) * Math.cos(k * 0.4), p.getY(i), p.getX(i) * Math.sin(k * 0.4));
      expect(turned.distanceTo(ball.center) + swing).toBeLessThanOrEqual(ball.radius + 1e-4);
    }
  });

  it('shader: picture and shadow wave together, game time drives both, buildings share the material', () => {
    const a = flag(), b = flag();
    b.m.material = a.m.material;
    for (const f of [a, b]) { prepareWaves(f.root); waveObject(f.root); }
    expect(a.m.material).toBe(b.m.material);
    expect(a.m.customDepthMaterial).toBe(b.m.customDepthMaterial);
    for (const [mat, lib] of [[a.m.material, 'standard'], [a.m.customDepthMaterial, 'depth']]) {
      const s = { uniforms: {}, vertexShader: THREE.ShaderLib[lib].vertexShader, fragmentShader: '' };
      mat.onBeforeCompile(s, null);
      expect(s.uniforms.uWaveTime).toBe(waveUniforms.uWaveTime);
      expect(s.vertexShader).toContain('transformed += aWave.xyz * swing');
    }
    const s = { uniforms: {}, vertexShader: '', fragmentShader: '' };
    injectWave(s, new THREE.MeshStandardMaterial()); expect(s.uniforms.uWaveOn.value).toBe(1);
  });

  it('cloth that only moves at work has a strength of its own per building', () => {
    const a = flag({ when: 'work' }), b = flag({ when: 'work' });
    b.m.material = a.m.material;
    for (const f of [a, b]) { prepareWaves(f.root); waveObject(f.root); }
    expect(a.m.material).not.toBe(b.m.material);
    setWave(a.n, 0); setWave(b.n, 1);
    expect(a.m.material.userData.waveOn.value).toBe(0); expect(b.m.material.userData.waveOn.value).toBe(1);
  });
});

describe('Smoke in the wind', () => {
  it('drifts where the wind goes, a dust cloud does not; paused it stands', () => {
    blow(0, { x: -2, z: 1 }, false);
    const p = new Particles(new THREE.Scene(), { max: 8 });
    p.emit({ x: 5, y: 0, z: 5, size: 1, life: 9, color: 0xffffff, drag: 0.35, wind: 0.3 });
    p.emit({ x: 5, y: 0, z: 5, size: 1, life: 9, color: 0xffffff });
    p.update(0); expect(p.px[0]).toBe(5);
    let last = 0;
    for (let i = 0; i < 120; i++) { p.update(1 / 60); const v = Math.hypot(p.vx[0], p.vz[0]); expect(Math.abs(v - last)).toBeLessThan(0.05); last = v; }
    const dx = p.px[0] - 5, dz = p.pz[0] - 5;
    expect(dx).toBeLessThan(-0.1); expect(dz / dx).toBeCloseTo(-0.5, 3);
    expect(p.px[1]).toBe(5);
    blow(0, USUAL_WIND, false);
  });
});

describe('Fire, smoke and sparks at a building', () => {
  const fx = () => ({ density: 1, hearth: vi.fn(), smokePuff: vi.fn(), steam: vi.fn(), glow: vi.fn(), strikeSparks: vi.fn() });
  const b = { type: 'smithy', level: 1 }, at = { x: 10, y: 2, z: 20 };

  it('files fit the models: known kinds, inside the plot, above the ground (steam also out of a pit)', () => {
    const extra = [CAMPFIRE_ASSET, 'destroyed']; // no building type of their own: inside one tile
    for (const [n, list] of Object.entries(EFFECTS)) {
      const type = Object.keys(OWN_BUILDING_ASSETS).find((t) => OWN_BUILDING_ASSETS[t].includes(n)) ?? Object.keys(RUIN_ASSETS).find((t) => RUIN_ASSETS[t] === n);
      expect(type || extra.includes(n), n).toBeTruthy();
      for (const e of list) {
        expect(EFFECT_KINDS).toContain(e.kind); expect([undefined, 'work']).toContain(e.when);
        const { w, h } = BUILDINGS[type] ?? { w: 1, h: 1 };
        expect(Math.abs(e.x)).toBeLessThan(w / 2); expect(Math.abs(e.z)).toBeLessThan(h / 2); expect(e.y).toBeGreaterThan(ownBuildingPit(n) ? -1.5 : 0);
      }
    }
    expect(buildingEffects('smithy', 0).map((e) => e.kind).sort()).toEqual(['fire', 'smoke', 'sparks']);
    // People live here: smoke and lit windows at all times, not only during work
    for (const l of [0, 1, 2]) { const e = buildingEffects('residence', l); expect(e.map((x) => x.kind)).toEqual(expect.arrayContaining(['smoke', 'glow'])); expect(e.every((x) => !x.when)).toBe(true); }
    expect(buildingEffects('headquarters', 0)).toEqual([]);
  });

  it('burns only while working, not while paused, far away only the smoke', () => {
    // fixed random numbers: smoke is rare enough that two seconds without any do happen
    let seed = 1; const rnd = vi.spyOn(Math, 'random').mockImplementation(() => (seed = (seed * 16807) % 2147483647) / 2147483647);
    const run = (o) => { const f = fx(); for (let i = 0; i < 120; i++) runEffects(f, b, at, 0, { dt: 1 / 60, work: true, beat: () => null, ...o }); return f; };
    const on = run({});
    expect(on.hearth.mock.calls.length).toBeGreaterThan(40); expect(on.smokePuff).toHaveBeenCalled(); expect(on.strikeSparks).not.toHaveBeenCalled(); // nobody at the anvil
    for (const o of [{ work: false }, { dt: 0 }]) { const f = run(o); expect(f.hearth).not.toHaveBeenCalled(); expect(f.smokePuff).not.toHaveBeenCalled(); }
    const far = run({ far: true }); expect(far.hearth).not.toHaveBeenCalled(); expect(far.smokePuff).toHaveBeenCalled();
    const [x, y, z] = on.hearth.mock.calls[0]; expect(Math.hypot(x - at.x, z - at.z)).toBeLessThan(1.5); expect(y).toBeGreaterThan(at.y);
    rnd.mockRestore();
  });

  it('sparks fly once per strike of the smith who stands at that anvil', () => {
    const spots = workSpots('smithy', 1), list = buildingEffects('smithy', 1).filter((e) => e.kind === 'sparks');
    expect(list.map((e) => strikerOf(e, spots))).toEqual([0, 1]);
    const f = fx(), dt = 1 / 60, period = 1.4;
    for (let t = 0; t < period * 5; t += dt) runEffects(f, b, at, 0, { dt, work: true, beat: (i) => (i === 1 ? { t, period, anim: 'forge' } : null) });
    expect(f.strikeSparks).toHaveBeenCalledTimes(5);
    expect(f.strikeSparks.mock.calls[0][0]).toBeCloseTo(at.x + list[1].x);
  });

  it('fountain: every jet leaves in its direction and comes down where the water ripples, also turned', () => {
    const jets = buildingEffects('fountain', 0);
    expect(jets.map((e) => e.kind)).toEqual(['water', 'water', 'water', 'water']);
    for (const e of jets) {
      const j = jetOf(e);
      expect(e.x + j.vx * j.t).toBeCloseTo(e.to[0]); expect(e.y + j.vy * j.t - (GRAVITY / 2) * j.t ** 2).toBeCloseTo(e.to[1]); expect(e.z + j.vz * j.t).toBeCloseTo(e.to[2]);
      expect(j.vx * e.dir[0] + j.vy * e.dir[1] + j.vz * e.dir[2]).toBeGreaterThan(0);
    }
    const f = { ...fx(), water: vi.fn() };
    emitEffects(f, [jets[0]], [], at, Math.PI / 2, { dt: 1, work: false }); // like rotation.y in three.js: +x → −z, +z → +x
    const [x, , z, j] = f.water.mock.calls[0];
    expect(x + j.vx * j.t).toBeCloseTo(at.x + jets[0].to[2]); expect(z + j.vz * j.t).toBeCloseTo(at.z - jets[0].to[0]);
    expect(f.strikeSparks).not.toHaveBeenCalled();
  });

  it('light of the weather machine is cool white, everywhere else warm', () => {
    const f = fx(), run = (list) => emitEffects(f, list.filter((e) => e.kind === 'glow'), [], at, 0, { dt: 1, work: true });
    run(buildingEffects('weatherPlant', 0)); run(modelEffects('house_ruin'));
    expect(f.glow.mock.calls[0][4]).toBe(0xeaf7fa); expect(f.glow.mock.calls.at(-1)[4]).toBeUndefined();
  });

  it('emission keeps its rate at any frame rate', () => {
    let n = 0; for (let i = 0; i < 6000; i++) n += times(26, 1 / 60, (i * 0.618) % 1);
    expect(n / 100).toBeCloseTo(26, 0);
  });
});

describe('Smithy models', () => {
  it('flag (and the bellows of level 2) are nodes of their own, near and middle level; no fixed flames needed', () => {
    for (const [n, want] of [['smithy', ['flag']], ['smithy2', ['bellows', 'flag']]]) for (const lod of ['', '.lod1']) {
      const nodes = gltf(`public/models/buildings/${n}${lod}.glb`).nodes, own = nodes.filter((o) => o.extras);
      expect(own.map((o) => o.name).sort()).toEqual(want);
      for (const o of own) expect(['wave', 'swing', 'turn']).toContain(Object.keys(o.extras)[0]);
    }
  });
});
