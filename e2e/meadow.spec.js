import { test, expect } from './fixtures.js';
import { playUrl } from './paths.js';

// Lawn around the camera (src/render/sward.js): grows on medium close by, ends far away, stays out of the snow and is replaced by the
// painted ground on "low"; a restart takes it over without a new shader.

/** Draw one frame and count the bundles; colour: middle of the picture. */
const look = (page, dist) => page.evaluate((dist) => new Promise((res) => requestAnimationFrame(() => {
  const e = window.__kronland, r = e.renderer;
  e.paused = true;
  if (dist) { r.rig.dist = dist; r.rig.lookAt(...window.meadow); }
  r.frame(1, 0, e.prev, { selected: new Set(), ghost: null, hint: null, landmarks: null, revealAll: true, paused: true, speed: 1 });
  const c = document.createElement('canvas'); c.width = c.height = 16;
  const ctx = c.getContext('2d'), s = r.renderer.domElement;
  ctx.drawImage(s, s.width * 0.4, s.height * 0.4, s.width * 0.2, s.height * 0.2, 0, 0, 16, 16);
  const d = ctx.getImageData(0, 0, 16, 16).data, mean = [0, 0, 0];
  for (let i = 0; i < d.length; i++) if (i % 4 < 3) mean[i % 4] += d[i] / 256;
  const visible = r.lawn.meshes.filter((m) => m.visible);
  res({ cells: visible.reduce((n, m) => n + m.geometry.instanceCount, 0), mean, programs: r.renderer.info.programs.length });
})), dist);

test('Lawn: closes the ground close by, is gone from afar, in winter and on low, and survives a restart', async ({ page }) => {
  test.setTimeout(480_000); // two restarts and several quality and weather changes: over 4 minutes on a slow CI machine
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  page.on('console', (m) => { if (m.type() === 'error' && /THREE|WebGL/.test(m.text())) errors.push(m.text()); });
  await page.setViewportSize({ width: 400, height: 225 });
  await page.goto(playUrl('?seed=42&quality=medium&no-models'));
  await page.waitForFunction(() => window.__kronland?.renderer?.frameNo > 2, null, { timeout: 120_000 });
  // an open place where grass stands: free tiles all around, no earth, no slope
  await page.evaluate(() => {
    const r = window.__kronland.renderer, { map } = window.__kronland.sim, hq = window.__kronland.sim.findBuilding(0, 'headquarters');
    let best = null;
    for (let y = 6; y < map.height - 6; y++) for (let x = 6; x < map.width - 6; x++) {
      let free = true;
      for (let j = -4; j <= 4 && free; j++) for (let i = -4; i <= 4 && free; i++) free = map.flags[map.idx(x + i, y + j)] === 0;
      if (!free) continue;
      const k = (Math.round((y + r.terrain.M) * r.terrain.R) * r.terrain.GW + Math.round((x + r.terrain.M) * r.terrain.R)) * 4;
      const d = (x - hq.x) ** 2 + (y - hq.y) ** 2 + (r.terrain.splatA[k + 1] + r.terrain.splatA[k + 2]) * 1e4;
      if (!best || d < best.d) best = { d, x, y };
    }
    window.meadow = [best.x, best.y];
  });
  const near = await look(page, 7);
  expect(near.cells).toBeGreaterThan(10);
  // green, not black (a missing cover texture) and not white
  expect(near.mean[1]).toBeGreaterThan(near.mean[2] + 20);
  expect(near.mean[1]).toBeGreaterThan(60);
  const far = await look(page, 60);
  expect(far.cells).toBe(0);

  await page.evaluate(() => window.__kronland.renderer.applyWeather('winter'));
  expect((await look(page, 7)).cells).toBe(0);
  await page.evaluate(() => window.__kronland.renderer.applyWeather('summer'));
  const back = await look(page, 7);
  expect(back.cells).toBe(near.cells);

  // The blades darken with the ground, step by step while it soaks, and take the shadows of the clouds
  const wet = await page.evaluate(() => {
    const e = window.__kronland, r = e.renderer, out = [];
    r.applyWeather('rain', true);
    for (let i = 0; i < 3; i++) {
      r.frame(1, 1.5, e.prev, { selected: new Set(), ghost: null, hint: null, landmarks: null, revealAll: true, paused: false, speed: 1 });
      out.push([r.terrain.uniforms.uWet.value, r.natureUniforms.uRain.value]);
    }
    const gl = r.renderer.getContext(), shader = r.renderer.properties.get(r.lawn.meshes[0].material).currentProgram.fragmentShader;
    const clouds = gl.getShaderSource(shader).includes('directLight.color *= kCloudSun()');
    r.applyWeather('summer');
    return { out, clouds };
  });
  for (const [ground, blades] of wet.out) expect(blades).toBeCloseTo(ground, 5);
  expect(wet.out[0][0]).toBeLessThan(1);
  expect(wet.out[1][0]).toBeGreaterThan(wet.out[0][0]);
  expect(wet.clouds).toBe(true);
  await look(page, 7);

  // The next world takes over the shaders, and the old one gives its textures back
  await page.evaluate(() => { const e = window.__kronland; e.restart(e.sim); });
  const again = await look(page, 7);
  expect(again.cells).toBe(near.cells);
  expect(again.programs).toBeLessThanOrEqual(back.programs);
  const freed = await page.evaluate(() => {
    const e = window.__kronland, { lawn, terrain } = e.renderer, out = [];
    const { tGround, tSplat } = terrain.groundTextures();
    for (const [k, t] of Object.entries({ map: lawn.tex, cover: lawn.cover, tGround, tSplat })) t.addEventListener('dispose', () => out.push(k));
    e.restart(e.sim); e.flushRetired();
    return out.sort();
  });
  expect(freed).toEqual(['cover', 'map', 'tGround', 'tSplat']);
  expect((await look(page, 7)).cells).toBe(near.cells);

  await page.evaluate(() => { const r = window.__kronland.renderer; r.applyQuality({ ...r.quality, tier: 'low', scatter: 0.25 }); });
  const low = await look(page, 7);
  expect(low.cells).toBe(0);
  expect(low.mean[1]).toBeGreaterThan(low.mean[2] + 20);
  expect(errors).toEqual([]);
});
