import { test, expect } from './fixtures.js';
import { playUrl } from './paths.js';

// Finish of the picture (src/render/finish.js): drawn on medium, gone after switching to low, back on medium.

/** Mean brightness and share of bright pixels of the canvas right after a frame. */
const look = (page) => page.evaluate(() => new Promise((res) => requestAnimationFrame(() => {
  const e = window.__kronland, r = e.renderer;
  r.frame(1, 0, e.prev, { selected: new Set(), ghost: null, hint: null, landmarks: null, revealAll: e.fogLifted(), paused: true, speed: 1 });
  const c = document.createElement('canvas'); c.width = 64; c.height = 36;
  const ctx = c.getContext('2d'); ctx.drawImage(r.renderer.domElement, 0, 0, 64, 36);
  const d = ctx.getImageData(0, 0, 64, 36).data;
  let sum = 0;
  for (let i = 0; i < d.length; i += 4) sum += d[i] + d[i + 1] + d[i + 2];
  res({ mean: sum / (d.length / 4) / 3, finish: !!r.finish, target: r.renderer.getRenderTarget() });
})));

test('Finish: a picture on medium, straight to the screen on low, and back', async ({ page }) => {
  test.setTimeout(180_000);
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  page.on('console', (m) => { if (m.type() === 'error' && /THREE|WebGL/.test(m.text())) errors.push(m.text()); });
  await page.setViewportSize({ width: 640, height: 360 });
  await page.goto(playUrl('?seed=42&quality=medium&no-models'));
  await page.waitForFunction(() => window.__kronland?.renderer?.frameNo > 2, null, { timeout: 120_000 });
  await page.evaluate(() => { window.__kronland.paused = true; });
  const quality = (tier) => page.evaluate(async (t) => {
    const r = window.__kronland.renderer;
    r.applyQuality({ ...r.quality, tier: t, finish: t === 'low' ? null : { shade: 0.5, glow: 1, tone: 1 } });
  }, tier);
  const a = await look(page);
  expect(a.finish).toBe(true);
  expect(a.target).toBeNull();
  expect(a.mean).toBeGreaterThan(20);
  await quality('low');
  const b = await look(page);
  expect(b.finish).toBe(false);
  // the finish shades and tints, it does not turn day into night
  expect(Math.abs(a.mean - b.mean)).toBeLessThan(30);
  await quality('medium');
  const c = await look(page);
  expect(c.finish).toBe(true);
  expect(Math.abs(a.mean - c.mean)).toBeLessThan(6);
  expect(errors).toEqual([]);
});

test('Finish: a plain slope gets no shade of its own (half size, even and odd windows)', async ({ page }) => {
  test.setTimeout(180_000);
  await page.setViewportSize({ width: 640, height: 360 });
  await page.goto(playUrl('?seed=42&quality=medium&no-models'));
  await page.waitForFunction(() => window.__kronland?.renderer?.frameNo > 2, null, { timeout: 120_000 });
  const darkest = await page.evaluate(() => {
    const e = window.__kronland, r = e.renderer, f = r.finish;
    e.paused = true;
    const { quad, flat, last } = f;
    const scene = new flat.constructor();
    const plain = new last.constructor({ vertexShader: 'void main() { gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }', fragmentShader: 'void main() { gl_FragColor = vec4(1.0); }' });
    scene.add(new quad.constructor(new quad.geometry.constructor(400, 400), plain));
    const eye = r.rig.camera.clone();
    eye.position.set(1, -9, 11); eye.lookAt(0, 0, 0); eye.updateMatrixWorld();
    const out = [];
    for (const [w, h] of [[640, 360], [641, 359]]) {
      r.setSize(w, h);
      f.render(scene, eye);
      const { width, height } = f.soft, px = new Uint8Array(width * height * 4);
      r.renderer.readRenderTargetPixels(f.soft, 0, 0, width, height, px);
      let min = 255;
      // without the outermost points: there the picture ends
      for (let y = 2; y < height - 2; y++) for (let x = 2; x < width - 2; x++) min = Math.min(min, px[(y * width + x) * 4]);
      out.push(min);
    }
    return out;
  });
  for (const min of darkest) expect(min).toBeGreaterThan(252);
});
