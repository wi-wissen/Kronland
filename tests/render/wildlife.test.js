import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import { Wildlife, findHomes, KINDS, BUILDING_QUIET, centre } from '../../src/render/wildlife.js';
import { makeRig, poseQuad, apply, bend } from '../../src/render/wildlifePose.js';

// Ambient animals: decoration without any effect on the game. Behaviour and poses without WebGL.

/** Model data (skeletons, triangles) straight from the GLB. */
const glb = (() => {
  const b = readFileSync(new URL('../../public/models/nature/wildlife.glb', import.meta.url));
  return JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)).toString());
})();
const meshes = Object.fromEntries(glb.meshes.map((m) => [m.name, m]));
const triangles = (n) => glb.accessors[meshes[n].primitives[0].indices].count / 3;
const rigs = Object.fromEntries(['deer', 'hare', 'bird', 'duck', 'butterfly'].map((k) => [k, makeRig(meshes[k].extras.bones, meshes[k].extras.feet)]));

/**
 * Test world, 78×78 tiles: meadow with small woods, a cliff band on the left and a lake at the lower edge.
 * @param {any} [o] seed, houses, figures, winter, tier
 */
function world(o = {}) {
  const W = 78, tile = (x, y) => {
    if (x < 0 || y < 0 || x >= W || y >= W) return 'x';
    if (y >= 60) return 'w';
    if (x < 6) return 'c';
    return (x % 13 < 5 && y % 13 < 5 && (x + y) % 2 === 0) ? 't' : '.';
  };
  const w = {
    width: W, height: W, seed: o.seed ?? 7, houses: o.houses ?? [], figs: o.figures ?? [], winter: !!o.winter, tier: o.tier ?? 'high', waterY: -0.2, tile,
    felled: false,
    free: (x, y) => tile(x, y) === '.' && !w.houses.some((b) => x >= b.x && x < b.x + b.w && y >= b.z && y < b.z + b.h),
    tree: (x, y) => tile(x, y) === 't', shore: (x, z) => (tile(Math.floor(x), Math.floor(z)) === 'w' ? Math.min(z - 60, 8) : -1),
    ground: (x, z) => 0.25 * Math.sin(x * 0.4) + 0.2 * Math.cos(z * 0.3),
    buildings: () => w.houses, figures: () => w.figs,
  };
  return w;
}
const run = (life, s, view, f = () => {}, seen) => { for (let i = 0; i < s * 20; i++) { life.update(0.05, view, seen); f(i); } };
/** World with one group of a kind next to the camera. */
function one(kind, o = {}) {
  for (let seed = 1; seed < 60; seed++) {
    const w = world({ ...o, seed }), life = new Wildlife(w, rigs), h = life.homes.find((q) => q.kind === kind && (o.where?.(q) ?? true));
    if (!h) continue;
    life.homes = [h];
    const view = { x: h.x, z: h.z, r: 14 };
    life.update(0.05, view);
    if (life.groups.length) return { w, life, h, view, g: life.groups[0] };
  }
  throw new Error('no place for ' + kind);
}

describe('ambient animals: places', () => {
  it('are the same for the same map and differ between maps', () => {
    const a = findHomes(world({ seed: 5 }));
    expect(findHomes(world({ seed: 5 }))).toEqual(a);
    expect(findHomes(world({ seed: 6 }))).not.toEqual(a);
    expect(a.length).toBeGreaterThan(3);
  });

  it('lie on walkable land (ducks on water), few in number and away from buildings', () => {
    const house = { x: 30, z: 30, w: 4, h: 4 }, kinds = new Set();
    for (let seed = 1; seed < 20; seed++) {
      const w = world({ seed, houses: [house] }), homes = findHomes(w);
      expect(homes.filter((h) => h.kind !== 'butterfly').length).toBeLessThanOrEqual(36 * 0.8);
      for (const h of homes) {
        kinds.add(h.kind);
        expect(w.tile(Math.floor(h.x), Math.floor(h.z))).toBe(h.kind === 'duck' ? 'w' : '.');
        if (h.kind === 'butterfly') continue;
        expect(Math.hypot(Math.max(30 - h.x, 0, h.x - 34), Math.max(30 - h.z, 0, h.z - 34))).toBeGreaterThan(BUILDING_QUIET);
        for (const q of homes) if (q !== h && q.kind !== 'butterfly') expect(Math.hypot(q.x - h.x, q.z - h.z)).toBeGreaterThanOrEqual(8);
      }
    }
    expect([...kinds].sort()).toEqual(Object.keys(KINDS).sort());
  });

  it('level "low": fewer groups, no butterflies', () => {
    const count = (tier) => { let n = 0; for (let seed = 1; seed < 15; seed++) n += findHomes(world({ seed, tier })).length; return n; };
    expect(count('low')).toBeLessThan(count('high') * 0.7);
    for (let seed = 1; seed < 15; seed++) expect(findHomes(world({ seed, tier: 'low' })).some((h) => h.kind === 'butterfly')).toBe(false);
  });

  it('winter: no ducks and butterflies, deer and hares stay', () => {
    const w = world({ winter: true }), life = new Wildlife(w, rigs), kinds = new Set();
    for (const h of life.homes) { life.groups = []; life.empty.clear(); life.check = 0; life.update(0.05, { x: h.x, z: h.z, r: 4 }); for (const g of life.groups) kinds.add(g.kind); }
    expect(kinds.has('duck') || kinds.has('butterfly')).toBe(false);
    expect(kinds.has('deer') || kinds.has('hare')).toBe(true);
    // onset of winter clears the water
    const d = one('duck'); d.w.winter = true; run(d.life, 0.5, d.view);
    expect(d.life.groups).toHaveLength(0);
  });

  it('nothing lives where nobody looks', () => {
    const life = new Wildlife(world(), rigs);
    life.update(0.05, { x: -200, z: -200, r: 10 });
    expect(life.groups).toHaveLength(0);
  });
});

describe('ambient animals: behaviour', () => {
  it('graze, wander a little and never enter trees, cliffs or water', () => {
    for (const kind of ['deer', 'hare', 'bird', 'duck']) {
      const { w, life, g, h, view } = one(kind), modes = new Set(), start = g.members.map((a) => [a.x, a.z]);
      if (kind === 'bird') g.next = Infinity;
      run(life, 90, view, () => {
        for (const a of g.members) {
          modes.add(a.mode);
          expect(w.tile(Math.floor(a.x), Math.floor(a.z))).toBe(kind === 'duck' ? 'w' : '.');
          expect(Math.hypot(a.x - h.x, a.z - h.z)).toBeLessThan(KINDS[kind].roam + 0.8);
        }
      });
      expect(modes.has('walk')).toBe(true);
      expect(modes.has('run')).toBe(false);
      expect(g.members.some((a, i) => Math.hypot(a.x - start[i][0], a.z - start[i][1]) > 0.3)).toBe(true);
    }
  });

  it('flee from a figure, become calm again and return', () => {
    for (const kind of ['deer', 'hare']) {
      const { w, life, g, h, view } = one(kind, { where: (q) => q.x > 18 && q.x < 60 && q.z > 15 && q.z < 45 });
      run(life, 3, view);
      // somebody walks up to the group
      const f = { x: h.x + 7, z: h.z }; w.figs = [f];
      let ran = false;
      run(life, 9, view, () => {
        f.x = Math.max(h.x, f.x - 0.07);
        for (const a of g.members) { ran ||= a.mode === 'run'; expect(w.tile(Math.floor(a.x), Math.floor(a.z))).toBe('.'); }
      });
      expect(ran).toBe(true);
      const c = centre(g);
      expect(Math.hypot(c.x - f.x, c.z - f.z)).toBeGreaterThan(KINDS[kind].flee);
      w.figs = [];
      run(life, 120, view);
      expect(g.state).toBe('calm');
      expect(Math.hypot(g.x - h.x, g.z - h.z)).toBeLessThan(2);
    }
  });

  it('pigeons fly up and land again, ducks swim away', () => {
    const b = one('bird', { where: (q) => q.x > 18 && q.x < 60 && q.z > 15 && q.z < 45 });
    b.w.figs = [{ x: b.g.x + 1, z: b.g.z }];
    let top = 0;
    run(b.life, 6, b.view, () => { for (const a of b.g.members) top = Math.max(top, a.y - b.w.ground(a.x, a.z)); });
    expect(top).toBeGreaterThan(2);
    b.w.figs = []; b.g.next = Infinity;
    run(b.life, 60, b.view);
    expect(b.g.members.every((a) => a.air === 0 && Math.abs(a.y - b.w.ground(a.x, a.z)) < 0.05)).toBe(true);
    const d = one('duck', { where: (q) => q.z < 66 });
    d.w.figs = [{ x: d.g.members[0].x, z: d.g.members[0].z - 1.5 }];
    run(d.life, 8, d.view);
    for (const a of d.g.members) expect(d.w.shore(a.x, a.z)).toBeGreaterThan(0);
    expect(Math.min(...d.g.members.map((a) => Math.hypot(a.x - d.w.figs[0].x, a.z - d.w.figs[0].z)))).toBeGreaterThan(2);
  });

  it('a new building drives them away: gone once nobody looks, not back while it stands', () => {
    const { w, life, g, h, view } = one('deer', { where: (q) => q.x > 18 && q.x < 60 && q.z > 15 && q.z < 45 });
    w.houses = [{ x: Math.floor(h.x) - 1, z: Math.floor(h.z) + 3, w: 3, h: 3 }];
    run(life, 4, view, () => {}, () => true);
    expect(life.groups).toContain(g); // does not vanish before the eyes of the player
    expect(g.leaving).toBe(true);
    run(life, 80, view);
    expect(life.groups).toHaveLength(0);
  });

  it('stand still while the game is paused', () => {
    const { life, g, view } = one('deer');
    run(life, 5, view);
    const at = g.members.map((a) => [a.x, a.z, a.phase, a.yaw]);
    for (let i = 0; i < 50; i++) life.update(0, view);
    expect(g.members.map((a) => [a.x, a.z, a.phase, a.yaw])).toEqual(at);
  });
});

describe('ambient animals: poses', () => {
  it('planted feet do not slide while walking and running, legs reach the ground', () => {
    for (const [kind, reach] of [['deer', 0.05], ['hare', 0.03]]) {
      const { w, life, g, h, view } = one(kind, { where: (q) => q.x > 18 && q.x < 60 && q.z > 15 && q.z < 45 }), rig = rigs[kind];
      const out = new Float32Array(rig.count * 12), last = new Map();
      let steps = 0, off = 0, n = 0;
      run(life, 40, view, (i) => {
        if (i === 400) w.figs = [{ x: h.x + 1, z: h.z }];
        if (i === 460) w.figs = [];
        for (const a of g.members) {
          const y0 = poseQuad(rig, a, w.ground, out, i / 20);
          expect(out.every(Number.isFinite)).toBe(true);
          for (const f of a.feet) {
            const was = last.get(f);
            if (f.t >= 1 && was?.t >= 1) { expect(Math.hypot(f.x - was.x, f.z - was.z)).toBe(0); steps++; }
            last.set(f, { x: f.x, z: f.z, t: f.t });
            if (f.t < 1) continue;
            // sole of the drawn leg against the footprint
            const b = rig.index.get(f.name + (f.name[0] === 'F' ? 1 : 2)) * 12, r = rig.feet[f.name], p = apply(out.subarray(b, b + 12), r[0], r[1], r[2]);
            off += Math.hypot(p[0] + a.x - f.x, p[1] + y0 - w.ground(f.x, f.z), p[2] + a.z - f.z); n++;
          }
        }
      });
      expect(steps).toBeGreaterThan(1000);
      expect(off / n).toBeLessThan(reach);
    }
  });

  it('two-bone chain keeps its lengths', () => {
    const a = [0, 1, 0], b = [0.1, 0.4, 0.1], k = bend(a, b, 0.4, 0.35, [0, 0, 1]);
    expect(Math.hypot(k[0] - a[0], k[1] - a[1], k[2] - a[2])).toBeCloseTo(0.4, 5);
    expect(Math.hypot(k[0] - b[0], k[1] - b[1], k[2] - b[2])).toBeCloseTo(0.35, 5);
  });

  it('model stays small', () => {
    expect(triangles('deer')).toBeLessThan(1500);
    expect(triangles('deer.far')).toBeLessThan(450);
    for (const k of ['hare', 'bird', 'duck']) expect(triangles(k)).toBeLessThan(600);
  });
});
