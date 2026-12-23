import { test, expect } from './fixtures.js';
import { playUrl, SHOT_QUALITY } from './paths.js';

// Moving building parts (src/render/movingParts.js): on the showcase the sails, wheels, clock hands and the weather vane turn while the game runs. Photos under test-results/moving-parts/. Desktop only, heavy group (playwright.config.js).

test.describe.configure({ timeout: 300_000 });

const DIR = 'test-results/moving-parts';
/** type, level (0 = level 1) → model with moving parts */
const TARGETS = [['windwheel', 0], ['weatherTower', 0], ['clock', 0], ['farm', 1], ['farm', 2], ['sawmill', 1], ['stonemason', 1]];

test('Sails, water wheel and weather vane turn', async ({ page }) => {
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(playUrl(`?mission=showcase&quality=${SHOT_QUALITY}`));
  await page.waitForFunction(() => !!window.__kronland && window.__kronland.renderer.frameNo > 2, null, { timeout: 180_000 });

  // Building ids of the targets; the models load on demand: look at each one until its parts are there
  const ids = await page.evaluate((targets) => {
    const s = window.__kronland.sim;
    return targets.map(([type, level]) => [...s.entities.values()].find((b) => b.kind === 'building' && b.type === type && b.level === level && b.done)?.id);
  }, TARGETS);
  expect(ids.every(Boolean)).toBe(true);
  const angles = (id) => page.evaluate((id) => window.__kronland.renderer.buildings.get(id).userData.parts.filter((g) => g.userData.turn).map((g) => g.quaternion.toArray()), id);
  for (const [k, id] of ids.entries()) {
    await page.evaluate((id) => {
      const e = window.__kronland, b = e.sim.entities.get(id), r = e.renderer.rig;
      r.dist = 14; r.lookAt(b.x + b.w / 2, b.y + b.h / 2); r.update(0);
    }, id);
    await page.waitForFunction((id) => (window.__kronland.renderer.buildings.get(id)?.userData.parts?.length ?? 0) > 0, id, { timeout: 60_000 });
    await page.waitForTimeout(600);
    await page.screenshot({ path: `${DIR}/${String(k + 1).padStart(2, '0')}-${TARGETS[k][0]}${TARGETS[k][1] + 1}.png` });
    // every part turns while in the picture (out of sight they rest): the angle differs between two moments
    // (the treadwheel of the stonemason only turns while somebody works there: nobody does on the showcase)
    if (TARGETS[k][0] === 'stonemason') {
      const still = await angles(id);
      await page.waitForTimeout(1500);
      expect(await angles(id)).toEqual(still);
      await page.evaluate(() => { window.__kronland.renderer.atWork = () => true; });
    }
    const a = await angles(id);
    expect(a.length, TARGETS[k].join(' ')).toBeGreaterThan(0);
    await expect.poll(async () => (await angles(id)).every((q, i) => q.some((v, c) => Math.abs(v - a[i][c]) > 1e-3)), { message: TARGETS[k].join(' '), timeout: 20_000 }).toBe(true);
  }
  expect(errors).toEqual([]);
});
