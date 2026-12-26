// One wind for everything: gusts travel with it, start again without a jump, and stand still for reduced motion.
import { beforeEach, describe, expect, it } from 'vitest';
import { USUAL_WIND, WIND_SPAN, blow, gustAt, windUniforms, windVelocity } from '../../src/render/wind.js';

const way = windUniforms.uWindWay.value, wind = windUniforms.uWind.value;
beforeEach(() => { way.set(0, 0); blow(0, USUAL_WIND, false); });

describe('wind', () => {
  it('gusts travel with the wind, as fast as it blows', () => {
    const before = gustAt(40, 30);
    blow(2, { x: 3, z: -1 }, false);
    expect(gustAt(46, 28)).toBeCloseTo(before, 6);
  });

  it('the pattern repeats, so the way starts again without a jump', () => {
    way.set(WIND_SPAN - 0.1, 5);
    const before = gustAt(10, 10);
    blow(0.1, { x: 2, z: 0 }, false);
    expect(way.x).toBeLessThan(1);
    expect(Math.abs(gustAt(10, 10) - before)).toBeLessThan(0.1);
  });

  it('is full of calm places and gusts, softly passing into each other', () => {
    let lo = 1, hi = 0, step = 0;
    for (let x = 0; x < WIND_SPAN; x++) for (let z = 0; z < WIND_SPAN; z += 16) {
      const g = gustAt(x, z);
      lo = Math.min(lo, g); hi = Math.max(hi, g); step = Math.max(step, Math.abs(g - gustAt(x + 1, z)));
    }
    expect([lo, hi]).toEqual([0, 1]);
    expect(step).toBeLessThan(0.7);
  });

  it('a lull keeps the last direction; smoke gets a share of the speed', () => {
    blow(0.1, { x: 0, z: -4 }, false);
    expect([wind.x, wind.y]).toEqual([0, -1]);
    expect(windVelocity(0.5).z).toBe(-2);
    blow(0.1, { x: 0, z: 0 }, false);
    expect(wind.y).toBe(-1);
  });

  it('reduced motion: hardly a sway, no gust travels', () => {
    blow(1, { x: 5, z: 0 }, true);
    expect(wind.z).toBeLessThan(0.2);
    expect(way.x).toBe(0);
  });
});
