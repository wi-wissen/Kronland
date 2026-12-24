import { test, expect } from './fixtures.js';
import { playUrl } from './paths.js';

// Ambient animals (src/render/wildlife.js): appear in quiet nature, run from figures, stay hidden in the fog and never touch the
// simulation. Checks the state, not the picture; behaviour in detail: tests/render/wildlife.test.js.
test('Deer graze, flee from a figure, stay hidden in the fog and leave the simulation alone', async ({ page }) => {
  test.setTimeout(120_000);
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await page.goto(playUrl('?seed=42&fog=off'));
  await page.waitForFunction(() => !!window.__kronland?.renderer?.wildlife?.life, null, { timeout: 60_000 });
  // camera to the first herd
  const home = await page.evaluate(() => {
    const e = window.__kronland, r = e.renderer, h = r.wildlife.life.homes.find((q) => q.kind === 'deer');
    r.rig.lookAt(h.x, h.z); r.rig.dist = 12; r.rig.update(0);
    return { x: h.x, z: h.z };
  });
  await page.waitForFunction(() => window.__kronland.renderer.wildlife.drawn.deer > 1, null, { timeout: 30_000 });
  const res = await page.evaluate(({ x, z }) => {
    const e = window.__kronland, r = e.renderer, life = r.wildlife.life, view = { x, z, r: 16 };
    e.paused = true;
    const g = life.groups.find((q) => q.kind === 'deer' && Math.hypot(q.home.x - x, q.home.z - z) < 1);
    const before = JSON.stringify([...e.sim.entities.values()].map((q) => [q.id, q.px, q.py, q.x, q.y])) + e.sim.map.flags.join('');
    const calm = g.state;
    // somebody appears next to the herd (only in the list of the animals)
    life.w = { ...life.w, figures: () => [{ x: g.x + 1, z: g.z }], buildings: () => [], winter: false, tier: 'low' };
    const start = g.members.map((a) => [a.x, a.z]);
    let ran = false;
    for (let i = 0; i < 100; i++) { life.update(0.05, view, () => true); ran ||= g.members.some((a) => a.mode === 'run'); }
    const after = JSON.stringify([...e.sim.entities.values()].map((q) => [q.id, q.px, q.py, q.x, q.y])) + e.sim.map.flags.join('');
    const moved = Math.max(...g.members.map((a, i) => Math.hypot(a.x - start[i][0], a.z - start[i][1])));
    // the same place in the fog: nothing is drawn
    r.wildlife.draw(() => true, r.wildlife.world);
    const shown = { ...r.wildlife.drawn }, see = r.fog.visibleAt;
    r.fog.visibleAt = () => false;
    r.frameDt = 1;
    r.wildlife.draw(() => true, r.wildlife.world);
    const hidden = { ...r.wildlife.drawn };
    r.fog.visibleAt = see;
    return { calm, ran, moved, same: before === after, shown, hidden };
  }, home);
  expect(res.calm).toBe('calm');
  expect(res.ran).toBe(true);
  expect(res.moved).toBeGreaterThan(2);
  expect(res.same).toBe(true);
  expect(res.shown.deer).toBeGreaterThan(0);
  expect(res.hidden).toEqual({});
  expect(errors).toEqual([]);
});
