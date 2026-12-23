import { test, expect } from './fixtures.js';
import { playUrl } from './paths.js';

// Ground at mines (src/render/mineGround.js): a real hole below all four mines, a new outline after the upgrade, closed
// ground after a mine is gone. Checked in the state of the renderer.

test('Mines are pits in the ground: hole per mine, larger after upgrade, closed after demolition', async ({ page }) => {
  test.setTimeout(180_000);
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await page.goto(playUrl('?seed=42&fog=off&quality=low'));
  await page.waitForFunction(() => !!window.__kronland && window.__kronland.renderer.frameNo > 2, null, { timeout: 90_000 });
  await page.evaluate(() => {
    const k = window.__kronland, s = k.sim, TYPES = { clay: 'clayMine', sulfur: 'sulfurMine', stone: 'stoneMine', iron: 'ironMine' };
    window.t = {};
    for (const [res, type] of Object.entries(TYPES)) { const q = s.shafts.find((o) => o.res === res); window.t[res] = s.createBuilding(0, type, q.x, q.y, true).id; }
    const b = s.entities.get(window.t.stone), r = k.renderer.rig;
    r.dist = 12; r.lookAt(b.x + 1.5, b.y + 1.5); r.update(0);
  });
  // area of the ground left around each hole (9 tiles without a hole), null = no hole
  const ground = () => page.evaluate(() => {
    const k = window.__kronland, out = {};
    for (const [res, id] of Object.entries(window.t)) {
      const g = k.renderer.buildings.get(id), at = (window.at ??= {})[res] ??= g?.userData.rect;
      const m = at && k.renderer.mineGround.meshes.get(`${at.x}:${at.y}`);
      if (!m) { out[res] = null; continue; }
      const p = m.geometry.attributes.position.array, i = m.geometry.index.array;
      let sum = 0;
      for (let n = 0; n < i.length; n += 3) { const [a, b, c] = [i[n] * 3, i[n + 1] * 3, i[n + 2] * 3]; sum += Math.abs((p[b] - p[a]) * (p[c + 2] - p[a + 2]) - (p[b + 2] - p[a + 2]) * (p[c] - p[a])) / 2; }
      out[res] = Math.round(sum * 10) / 10;
    }
    return out;
  });
  const open = (g) => Object.values(g).every((a) => a !== null && a > 3 && a < 8.5);
  await expect.poll(async () => open(await ground()), { timeout: 60_000 }).toBe(true);
  const first = await ground();
  await page.screenshot({ path: 'test-results/mine-ground/quarry.png' });

  await page.evaluate(() => { const s = window.__kronland.sim; for (const id of Object.values(window.t)) s.entities.get(id).level = 2; });
  await expect.poll(async () => { const g = await ground(); return Object.keys(g).every((r) => g[r] !== null && g[r] < first[r]); }, { timeout: 60_000 }).toBe(true);
  await page.screenshot({ path: 'test-results/mine-ground/quarry3.png' });

  await page.evaluate(() => { const s = window.__kronland.sim; for (const id of [window.t.stone, window.t.iron]) s.removeEntity(s.entities.get(id)); });
  await expect.poll(async () => { const g = await ground(); return [g.stone, g.iron, g.clay !== null, g.sulfur !== null]; }, { timeout: 60_000 }).toEqual([null, null, true, true]);
  expect(errors).toEqual([]);
});
