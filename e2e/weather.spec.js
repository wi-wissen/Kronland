import { test, expect } from './fixtures.js';
import { playUrl } from './paths.js';

// Weather in the picture (docs/ARCHITEKTUR.md#ufer-und-wetter): rain and snowfall follow the camera, the ground soaks and
// dries, nothing piles up when the weather or the world changes. The numbers behind it: tests/render/weather.test.js.

/** Names of the falling things in the scene and the wetness of the ground. */
const state = (page) => page.evaluate(() => {
  const r = window.__kronland.renderer, names = [];
  r.scene.traverse((o) => { if (o.name === 'rain' || o.name === 'splashes') names.push(o.name); });
  return { names, wet: r.terrain.uniforms.uWet.value, snow: r.rain?.uniforms.uSnow.value ?? null };
});

test('Rain follows the camera and soaks the ground, snow falls in winter, summer is dry', async ({ page }, info) => {
  test.setTimeout(120_000);
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  page.on('console', (m) => { if (m.type() === 'error' && /shader|WebGL/i.test(m.text())) errors.push(m.text()); });
  await page.goto(playUrl('?seed=42&fog=off'));
  await page.waitForFunction(() => window.__kronland?.renderer?.warmed, null, { timeout: 60_000 });
  expect((await state(page)).names).toEqual([]);

  // a change in the running game: the ground gets wet slowly
  await page.evaluate(() => window.__kronland.renderer.applyWeather('rain', true));
  expect((await state(page)).wet).toBeLessThan(0.9);
  await page.waitForFunction(() => window.__kronland.renderer.terrain.uniforms.uWet.value === 1, null, { timeout: 60_000 });
  expect((await state(page)).names).toEqual(['rain']);
  // far away from the start and from high up it rains there as well
  await page.evaluate(() => { const r = window.__kronland.renderer; r.rig.lookAt(70, 60); r.rig.dist = 60; });
  await page.waitForFunction(() => {
    const u = window.__kronland.renderer.rain.uniforms, c = u.uCenter.value;
    return Math.hypot(c.x - 70, c.z - 60) < 30 && Math.max(u.uSteps.value.x * u.uSteps.value.y, u.uSteps.value.z * u.uSteps.value.w) > 1.5;
  }, null, { timeout: 30_000 });
  await page.screenshot({ path: `test-results/weather-rain-${info.project.name}.png` });

  await page.evaluate(() => window.__kronland.renderer.applyWeather('winter', true));
  await page.waitForTimeout(300);
  expect(await state(page)).toEqual({ names: ['rain'], wet: 0, snow: 1 });
  await page.evaluate(() => window.__kronland.renderer.applyWeather('summer'));
  await page.waitForTimeout(300);
  expect(await state(page)).toEqual({ names: [], wet: 0, snow: null });
  expect(errors).toEqual([]);
});

test('Change of the world in winter: snowfall starts over, nothing is left behind', async ({ page }) => {
  test.setTimeout(120_000);
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await page.goto(playUrl('?mission=r1-4&no-models'));
  await page.waitForFunction(() => window.__kronland?.renderer?.warmed && window.__kronland.sim.mission, null, { timeout: 60_000 });
  const seen = [];
  for (const id of ['near', 'normal', 'near', 'normal', 'near', 'normal']) {
    await page.evaluate((w) => { window.__old = window.__kronland.renderer; window.__kronland.switchWorld(w); }, id);
    // the old world is let go a few seconds later
    await page.waitForFunction(() => window.__old !== window.__kronland.renderer && window.__old.disposed && window.__kronland.renderer.warmed, null, { timeout: 30_000 });
    expect(await page.evaluate(() => window.__old.rain)).toBeNull();
    expect(await state(page)).toMatchObject({ names: ['rain'], snow: 1 });
    seen.push(await page.evaluate(() => { const i = window.__kronland.renderer.renderer.info; return { g: i.memory.geometries, p: i.programs.length }; }));
  }
  expect(seen[5].g).toBeLessThanOrEqual(seen[1].g + 2);
  expect(seen[5].p).toBeLessThanOrEqual(seen[1].p);
  expect(errors).toEqual([]);
});
