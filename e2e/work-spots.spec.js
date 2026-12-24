import { test, expect } from './fixtures.js';
import { playUrl } from './paths.js';

// Visible workers (src/render/workSpots.js): smiths stand at the anvil and at the fire of their smithy instead of
// disappearing inside. Checked in the state of the renderer, desktop only (playwright.config.js).

test('Smiths work visibly at their smithy', async ({ page }) => {
  test.setTimeout(180_000);
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await page.setViewportSize({ width: 800, height: 600 });
  await page.goto(playUrl('?seed=42&fog=off&quality=medium'));
  await page.waitForFunction(() => !!window.__kronland && window.__kronland.renderer.frameNo > 2, null, { timeout: 90_000 });

  // a finished smithy near the castle with three smiths at work (long cycle: nothing changes by itself)
  await page.evaluate(() => {
    const k = window.__kronland, s = k.sim, m = s.map, hq = [...s.entities.values()].find((e) => e.type === 'headquarters' && e.owner === 0);
    let at = null;
    for (let y = 2; y < m.height - 6; y++) for (let x = 2; x < m.width - 6; x++) {
      if (!m.rectFree(x - 1, y - 1, 5, 6, 0xff) || m.slope(x, y, 3, 3) !== 0 && Math.abs(m.slope(x, y, 3, 3)) > 150) continue;
      const d = (x - hq.x) ** 2 + (y - hq.y - 6) ** 2;
      if (!at || d < at.d) at = { x, y, d };
    }
    const b = s.createBuilding(0, 'smithy', at.x, at.y, true);
    const add = (variant) => {
      while (!k.renderer.chars.variantKey('worker.smith', s.nextId).endsWith(variant)) s.nextId++;
      const w = { id: s.nextId++, kind: 'worker', prof: 'smith', owner: 0, px: b.x * 1000 + 500, py: b.y * 1000 + 3500, path: [], workplace: b.id, home: 0, farm: 0, state: 'working', intent: 'work', target: b.id, timer: 1e6, stamina: 500, motivation: 100, carry: 5, resting: false, ate: false, inside: true };
      s.entities.set(w.id, w); b.workers.push(w.id);
      return w.id;
    };
    window.t = { b: b.id, w: [add('#0'), add('#1'), add('#1')] };
    const r = k.renderer.rig;
    r.dist = 9; r.lookAt(b.x + 1.5, b.y + 2); r.update(0);
  });
  const shown = () => page.evaluate(() => {
    const k = window.__kronland, b = k.sim.entities.get(window.t.b);
    return window.t.w.map((id) => {
      const r = k.renderer.chars.records.get(id);
      return r?.visible && r.workplace === b.id ? `${r.clip} ${(r.position.x - b.x - 1.5).toFixed(2)} ${(r.position.z - b.y - 1.5).toFixed(2)}` : null;
    });
  });
  // the man at the anvil, a woman at the fire, the third stays inside
  await expect.poll(shown, { timeout: 60_000 }).toEqual(['forge 0.02 0.91', 'idle -1.20 0.97', null]);
  // his own anvil is collapsed there: the smithy has one
  await expect.poll(() => page.evaluate(() => {
    const v = window.__kronland.renderer.chars.records.get(window.t.w[0]).variant;
    if (v.model !== 'Smith') return null;
    const T = v.bake.texture.image, size = (clip, bone) => { const o = (v.clip(clip).start * T.width + v.bake.boneIndex.get(bone) * 4) * 4; return Math.hypot(T.data[o], T.data[o + 1], T.data[o + 2]) > 0.01; };
    return [size('hammer', 'anvil'), size('forge', 'anvil'), size('forge', 'hammer'), size('forge', 'tongs')];
  }), { timeout: 60_000 }).toEqual([true, false, true, true]);
  await page.screenshot({ path: 'test-results/work-spots/smithy.png' });

  // the fire burns while somebody works, the flag waves (buildingEffects.js, wave.js)
  await expect.poll(() => page.evaluate(() => window.__kronland.renderer.fx.tongues.alive), { timeout: 30_000 }).toBeGreaterThan(0);
  // (the far level, loaded first, has no moving parts: wait for the full model)
  await expect.poll(() => page.evaluate(() => window.__kronland.renderer.buildings.get(window.t.b).userData.parts.some((g) => g.userData.wave)), { timeout: 60_000 }).toBe(true);

  // a click on the smith means the smithy
  const picked = await page.evaluate(() => {
    const R = window.__kronland.renderer, p = R.chars.records.get(window.t.w[0]).position, q = R.project(p.x, p.y + 0.4, p.z);
    return R.pickEntity(q.x, q.y) === window.t.b;
  });
  expect(picked).toBe(true);

  // he goes to eat: the third smith comes out and takes over the anvil, the one at the fire stays
  await page.evaluate(() => { window.__kronland.sim.entities.get(window.t.w[0]).state = 'eating'; window.__kronland.sim.entities.get(window.t.w[0]).timer = 1e6; });
  await expect.poll(shown).toEqual([null, 'idle -1.20 0.97', 'forge 0.02 0.91']);
  // nobody works any more: the fire goes out
  await page.evaluate(() => { const s = window.__kronland.sim; for (const i of window.t.w) { s.entities.get(i).state = 'eating'; s.entities.get(i).timer = 1e6; } });
  await expect.poll(() => page.evaluate(() => window.__kronland.renderer.fx.tongues.alive), { timeout: 30_000 }).toBe(0);
  // smithy destroyed: nobody is left standing there
  await page.evaluate(() => { const s = window.__kronland.sim; s.removeEntity(s.entities.get(window.t.b)); });
  await expect.poll(shown).toEqual([null, null, null]);
  expect(errors).toEqual([]);
});
