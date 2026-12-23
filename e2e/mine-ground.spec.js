import { test, expect } from './fixtures.js';
import { playUrl } from './paths.js';

// Ground around mines (src/render/mineGround.js): hill behind the quarry, real hole below the sulphur pit, both drawn
// without errors; closed ground after the pit is gone. Checked in the state of the renderer.

test('Mines sit in the landscape: hill behind the quarry, hole of the pit', async ({ page }) => {
  test.setTimeout(180_000);
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await page.goto(playUrl('?seed=42&fog=off&quality=low'));
  await page.waitForFunction(() => !!window.__kronland && window.__kronland.renderer.frameNo > 2, null, { timeout: 90_000 });
  const at = await page.evaluate(() => {
    const k = window.__kronland, s = k.sim, stone = s.shafts.find((q) => q.res === 'stone'), pit = s.shafts.find((q) => q.res === 'sulfur');
    s.createBuilding(0, 'stoneMine', stone.x, stone.y, true);
    window.t = { pit: s.createBuilding(0, 'sulfurMine', pit.x, pit.y, true).id };
    const r = k.renderer.rig;
    r.dist = 14; r.lookAt((stone.x + pit.x) / 2 + 1.5, (stone.y + pit.y) / 2 + 1.5); r.update(0);
    return { stone, pit };
  });
  const state = () => page.evaluate(({ stone, pit }) => {
    const r = window.__kronland.renderer, t = r.terrain, x = stone.x + 1.5, z = stone.y - 0.2;
    const m = r.mineGround.meshes.get(`${pit.x}:${pit.y}`);
    return { hill: t.heightAt(x, z) - t.baseHeightAt(x, z) > 0.5, pit: !!m && m.geometry.index.count > 0 };
  }, at);
  await expect.poll(state, { timeout: 60_000 }).toEqual({ hill: true, pit: true });
  await page.screenshot({ path: 'test-results/mine-ground/mines.png' });
  await page.evaluate(() => { const s = window.__kronland.sim; s.removeEntity(s.entities.get(window.t.pit)); });
  await expect.poll(state, { timeout: 60_000 }).toEqual({ hill: true, pit: false });
  expect(errors).toEqual([]);
});
