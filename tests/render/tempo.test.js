// Pace of the figures: gait on foot, brisk walk, walking with a load, strikes of the work clips.
import { describe, it, expect } from 'vitest';
import * as THREE from 'three';
import { BALANCE } from '../../src/sim/data/balance.js';
import { WORKER } from '../../src/sim/data/professions.js';
import { UNITS, HEROES } from '../../src/sim/data/units.js';
import { footGait, FOOT_WALK_MAX, FOOT_STRIDE_MIN, FOOT_RUN_MIN, FOOT_RUN_KEEP, STRIDE, strideClip, haulClip, HAUL, workRate, WORK_PERIOD, clipNamesFor, strideRate, RUN_RATE_MAX, CharacterSystem } from '../../src/render/characters.js';
import { STRIKE_PERIOD } from '../../src/audio/workbeat.js';

const HERO_SPEED = HEROES.nelia.speed;
const quat = (name, xs) => new THREE.QuaternionKeyframeTrack(`${name}.quaternion`, xs.map((_, i) => i * 0.35), xs.flatMap((x) => new THREE.Quaternion(x, 0, 0, 1).normalize().toArray()));
const clip = (name, dur, bones) => new THREE.AnimationClip(name, dur, Object.entries(bones).map(([b, xs]) => quat(b, xs)));

describe('Gait on foot', () => {
  const everyday = [BALANCE.serf.speed, WORKER.speed, UNITS.sword1.speed, UNITS.bow1.speed, HERO_SPEED].map((v) => v / 100);
  it('everyday ways are walked briskly, running only in a hurry or at double game speed, whoever creeps strolls', () => {
    for (const g of everyday) {
      expect(footGait(g, null)).toBe(STRIDE);
      expect(footGait(g * 1.2, STRIDE)).toBe(STRIDE); // with shoes
      expect(footGait(g * 0.75, STRIDE)).toBe(STRIDE); // in the snow
      expect(footGait(g, null, true)).toBe(HAUL);
      expect(footGait(g, STRIDE, false, true)).toBe('run');
      expect(footGait(g * 2, STRIDE)).toBe('run');
    }
    expect(footGait(0.4, 'run')).toBe('walk');
    expect(footGait(0.4, HAUL, true)).toBe('carry');
  });
  it('keeps the gait between the limits, also when a load is picked up', () => {
    const mid = (FOOT_WALK_MAX + FOOT_STRIDE_MIN) / 2, fast = (FOOT_RUN_MIN + FOOT_RUN_KEEP) / 2;
    expect(footGait(mid, 'walk')).toBe('walk');
    expect(footGait(mid, STRIDE)).toBe(STRIDE);
    expect(footGait(mid, 'walk', true)).toBe('carry');
    expect(footGait(mid, STRIDE, true)).toBe(HAUL);
    expect(footGait(fast, STRIDE)).toBe(STRIDE);
    expect(footGait(fast, 'run')).toBe('run');
  });
  it('legs do not whirl: the run has a lower limit than the walk', () => {
    expect(strideRate(0.5, 2, 1, RUN_RATE_MAX)).toBe(RUN_RATE_MAX);
    expect(strideRate(1.44, 2, 1, RUN_RATE_MAX)).toBeCloseTo(2 / 1.44);
  });
});

describe('Brisk walk', () => {
  const swing = (t) => { const q = [], a = new THREE.Quaternion(); for (let i = 0; i < t.values.length; i += 4) q.push(a.clone().fromArray(t.values, i)); return Math.max(...q.flatMap((x) => q.map((y) => x.angleTo(y)))); };
  const of = (c, b) => c.tracks.find((t) => t.name === `${b}.quaternion`);
  const run = clip('run', 0.7, { thigh_L: [0.5, -0.5, 0.5], upperarm_L: [0.9, -0.9, 0.9] });
  const walk = clip('walk', 4, { thigh_L: [0.1, -0.1, 0.1], upperarm_L: [0.05, -0.05, 0.05], hat: [0.2, 0.2, 0.2] });
  const s = strideClip(walk, run);
  it('long steps in the time of the run, arms much quieter', () => {
    expect(s.duration).toBe(0.7);
    expect(swing(of(s, 'thigh_L'))).toBeGreaterThan(3 * swing(of(walk, 'thigh_L')));
    expect(swing(of(s, 'thigh_L'))).toBeLessThan(swing(of(run, 'thigh_L')));
    expect(swing(of(s, 'upperarm_L'))).toBeLessThan(0.5 * swing(of(run, 'upperarm_L')));
  });
  it('bones only the walk moves keep their pose; nothing without run, walk or legs', () => {
    expect(of(s, 'hat').values).toHaveLength(4);
    expect(strideClip(walk, undefined)).toBeNull();
    expect(strideClip(undefined, run)).toBeNull();
    expect(strideClip(walk, clip('run', 0.7, { bone1: [0, 1] }))).toBeNull();
  });
});

describe('Walking with a load', () => {
  for (const [scheme, leg, arm] of [['thigh_L', 'thigh_L', 'upperarm_L'], ['LeftUpLeg', 'LeftUpLeg', 'LeftArm']]) {
    it(`legs of the run, arms of carrying (${scheme})`, () => {
      const run = clip('run', 0.7, { hips: [0, 0.1, 0], [leg]: [0.5, -0.5, 0.5], [arm]: [0.9, -0.9, 0.9] });
      const carry = clip('carry', 4, { hips: [0, 0, 0], [leg]: [0.1, 0, 0.1], [arm]: [0.3, 0.4, 0.3] });
      const h = haulClip(run, carry);
      expect(h.duration).toBe(0.7);
      const track = (b) => h.tracks.filter((t) => t.name === `${b}.quaternion`);
      expect(track(leg)).toHaveLength(1);
      expect(track(leg)[0].values[0]).toBeCloseTo(run.tracks[1].values[0]);
      expect(track(arm)).toHaveLength(1);
      expect([...track(arm)[0].values]).toEqual([...carry.tracks[2].values.slice(0, 4)]); // held still
    });
  }
  it('the load stays level although the hip leans with the run', () => {
    const lean = (a) => [Math.sin(a / 2), 0, 0, Math.cos(a / 2)];
    const tr = (b, ...as) => new THREE.QuaternionKeyframeTrack(`${b}.quaternion`, as.map((_, i) => i * 0.35), as.flatMap(lean));
    const run = new THREE.AnimationClip('run', 0.7, [tr('hips', 0.4, 0.6, 0.4), tr('thigh_L', 1, -1, 1), tr('spine', 0.2, 0.2, 0.2)]);
    const carry = new THREE.AnimationClip('carry', 4, [tr('hips', 0.05, 0.05, 0.05), tr('thigh_L', 0, 0, 0), tr('spine', -0.1, 0, -0.1)]);
    const h = haulClip(run, carry), at = (b, i) => new THREE.Quaternion().fromArray(h.tracks.find((t) => t.name === `${b}.quaternion`).values, i * 4);
    for (let i = 0; i < 3; i++) expect(at('hips', i).multiply(at('spine', i)).angleTo(new THREE.Quaternion(...lean(-0.05)))).toBeLessThan(1e-3);
  });
  it('nothing without both clips or without legs; the name is baked only with both', () => {
    const run = clip('run', 0.7, { thigh_L: [0, 1, 0] });
    expect(haulClip(run, undefined)).toBeNull();
    expect(haulClip(clip('run', 0.7, { bone1: [0, 1] }), run)).toBeNull();
    expect(clipNamesFor({ models: { A: { clips: { walk: 'walk', run: 'run', carry: 'carry' } } } }, 'A')).toEqual(expect.arrayContaining([STRIDE, HAUL]));
    expect(clipNamesFor({ models: { A: { clips: { run: 'run' } } } }, 'A')).not.toContain(HAUL);
  });
});

describe('Work pace', () => {
  it('one strike per WORK_PERIOD, whatever the clip length; long clips stay', () => {
    for (const [key, d] of [['hammer', 1.87], ['build', 1.4], ['hammer', 1.53], ['chop', 2.53], ['chop', 2], ['mine', 2.53]]) expect(d / workRate({ key, duration: d })).toBeCloseTo(WORK_PERIOD[key]);
    expect(STRIKE_PERIOD).toEqual({ build: WORK_PERIOD.hammer, chop: WORK_PERIOD.chop, mine: WORK_PERIOD.mine }); // sound without a figure
    expect(workRate({ key: 'hammer', duration: 5.2 })).toBe(1); // writing, blessing
    expect(workRate({ key: 'idle', duration: 2 })).toBe(1);
    expect(workRate({ key: 'attack', duration: 1.5 })).toBe(1);
  });
  it('follows the game speed up to one and a half times', () => {
    const c = { key: 'chop', duration: 2 }, one = workRate(c);
    expect(workRate(c, 1.2)).toBeCloseTo(one * 1.2);
    expect(workRate(c, 3)).toBeCloseTo(one * 1.5);
    expect(workRate(c, 0.5)).toBe(one);
  });
  it('sound beat: the same share of the cycle as the picture, no jump when the game speed changes', () => {
    const variant = { clip: (k) => (k === 'chop' ? { key: 'chop', duration: 2 } : { key: 'idle', duration: 3 }), moveSpeed: () => null, attach: [], names: {} };
    const cs = Object.assign(Object.create(CharacterSystem.prototype), { records: new Map(), variants: new Map(), variantKey: (r) => r, variantFor: () => variant });
    const s = { x: 0, y: 0, z: 0, yaw: 0, clip: 'chop', team: 0 };
    const share = () => { const b = cs.beat(1); return (b.t / b.period) % 1; };
    cs.gameSpeed = 1; cs.begin(10); cs.set(1, 'serf', s);
    expect(cs.beat(1).period).toBeCloseTo(WORK_PERIOD.chop);
    cs.begin(10.5); cs.set(1, 'serf', s);
    const before = share();
    cs.gameSpeed = 2; cs.set(1, 'serf', s);
    expect(cs.beat(1).period).toBeCloseTo(WORK_PERIOD.chop / 1.5);
    expect(share()).toBeCloseTo(before, 5);
  });
});
