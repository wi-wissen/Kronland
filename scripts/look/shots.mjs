// Comparison pictures and costs: the settlement of settlement.mjs from fixed viewpoints, in every weather.
//   node scripts/look/settlement.mjs test-results/look 4 30
//   node scripts/look/shots.mjs <build folder> <saves> <output> [--tier high] [--views far,play,near,flat,meadow] [--weather summer,rain,winter]
//        [--size 1440x900] [--query finish=0] [--port 4350]
// Writes <weather>-<view>.png and costs.json (draw calls, triangles). The picture is driven frame by frame with a seeded
// Math.random, so that two builds show the same smoke and the same poses. SwiftShader has no meaningful frame times;
// --time measures them anyway (median, only the ratio of two builds counts).
import { chromium } from '@playwright/test';
import { spawn } from 'node:child_process';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';

const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf(k); if (i < 0) return d; const v = args[i + 1]; args.splice(i, 2); return v; };
const flag = (k) => { const i = args.indexOf(k); if (i < 0) return false; args.splice(i, 1); return true; };
const tier = opt('--tier', 'high'), port = Number(opt('--port', 4350)), query = opt('--query', '');
const [w, h] = opt('--size', '1440x900').split('x').map(Number);
const weathers = opt('--weather', 'summer,rain,winter').split(',');
const timed = flag('--time');
/** Viewpoints relative to the castle: offset (tiles), distance, rotation */
const VIEWS = {
  far: { x: 0, z: 2, dist: 68, yaw: 0.7 },
  play: { x: 2, z: 5, dist: 28, yaw: 0.7 },
  near: { x: 1, z: 7, dist: 11, yaw: 0.7 },
  flat: { x: -16, z: 2, dist: 6, yaw: -0.9 },
  meadow: { x: -14, z: 10, dist: 6, yaw: -0.4 },
  ...JSON.parse(opt('--more', '{}')),
};
const views = opt('--views', 'far,play,near,flat,meadow').split(',');
const [build = 'dist', saves = 'test-results/look', out = 'test-results/look/out'] = args;
mkdirSync(out, { recursive: true });

const base = `http://localhost:${port}`;
const server = spawn('npx', ['vite', 'preview', '--port', String(port), '--strictPort', '--outDir', resolve(build)], { stdio: 'ignore', detached: true });
const up = async () => { try { return (await fetch(`${base}/play/`)).ok; } catch { return false; } };
for (let i = 0; i < 60 && !(await up()); i++) await new Promise((r) => setTimeout(r, 500));

const browser = await chromium.launch({
  args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
  ...(process.env.PW_CHROMIUM ? { executablePath: process.env.PW_CHROMIUM } : {}),
});
const costs = {};
try {
  for (const weather of weathers) {
    const page = await browser.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: 1, serviceWorkers: 'block' });
    page.setDefaultTimeout(120_000);
    page.on('pageerror', (e) => console.error('page error:', e.message));
    // files still on their way (models are fetched when they are first needed)
    const open = new Set();
    let last = Date.now();
    page.on('request', (r) => { if (!r.url().startsWith('blob:')) { open.add(r); last = Date.now(); } });
    for (const ev of /** @type {const} */ (['requestfinished', 'requestfailed'])) page.on(ev, (r) => { open.delete(r); last = Date.now(); });
    page.on('console', (m) => { if (m.type() === 'error' || /THREE|shader/i.test(m.text())) console.error('console:', m.text().slice(0, 1500)); });
    await page.addInitScript(() => {
      // Seeded random numbers; a graphics card by name, otherwise "low" is reduced further for software WebGL
      let s = 1;
      Math.random = () => { s = (s * 48271) % 2147483647; return s / 2147483647; };
      const get = WebGL2RenderingContext.prototype.getParameter;
      WebGL2RenderingContext.prototype.getParameter = function (p) { return p === 37446 ? 'Test GPU' : get.call(this, p); };
    });
    await page.goto(`${base}/play/?quality=${tier}${query ? `&${query}` : ''}`);
    const state = readFileSync(join(saves, `${weather}.json`), 'utf8');
    await page.waitForFunction(() => /** @type {any} */ (document.querySelector('#app'))?._vnode?.component?.proxy?.boot, null, { timeout: 30_000 });
    await page.evaluate(async (text) => {
      const app = /** @type {any} */ (document.querySelector('#app'))._vnode.component.proxy;
      await app.boot({ load: JSON.parse(text) });
      const e = /** @type {any} */ (window).__kronland;
      e.paused = true;
      e.start = () => {};
      cancelAnimationFrame(e.raf);
      // own frames from here on
      window.draw = (dt) => e.renderer.frame(1, dt, e.prev, { selected: new Set(), ghost: null, hint: null, landmarks: null, revealAll: true, paused: false, speed: 1 });
    }, state);
    for (const name of views) {
      const v = VIEWS[name];
      if (!v) throw new Error('Unknown view: ' + name);
      await page.evaluate(({ v, w, h }) => {
        const e = /** @type {any} */ (window).__kronland, r = e.renderer, hq = e.sim.findBuilding(0, 'headquarters');
        cancelAnimationFrame(e.raf);
        r.rig.yaw = v.yaw; r.rig.dist = v.dist; if (v.pitch) r.rig.pitch = v.pitch;
        r.rig.lookAt(hq.x + hq.w / 2 + v.x, hq.y + hq.h / 2 + v.z);
        r.setSize(w, h); window.draw(0.05);
        r.setSize(Math.round(w / 8), Math.round(h / 8));
      }, { v, w, h });
      // Small pictures until every model has arrived: one load can trigger the next (far levels first, then the original),
      // and a missing near model would make the comparison unfair. Three quiet rounds in a row count as done.
      let quiet = 0;
      for (const end = Date.now() + 90_000; quiet < 3;) {
        if (Date.now() > end) throw new Error(`${weather} ${name}: models still loading after 90 s`);
        await page.evaluate(() => window.draw(0.0001));
        await new Promise((f) => setTimeout(f, 700));
        quiet = !open.size && Date.now() - last > 600 ? quiet + 1 : 0;
      }
      const res = await page.evaluate(async ({ w, h, timed }) => {
        const e = /** @type {any} */ (window).__kronland, r = e.renderer;
        const sleep = (ms) => new Promise((f) => setTimeout(f, ms));
        for (let i = 0; i < 24; i++) { window.draw(0.15); if (i % 8 === 0) await sleep(300); }
        r.setSize(w, h);
        for (let i = 0; i < 2; i++) { window.draw(0.05); await sleep(700); }
        window.draw(0.0001);
        const canvas = r.renderer.domElement, png = canvas.toDataURL('image/png'), st = r.debugStats();
        const times = [];
        if (timed) {
          const gl = r.renderer.getContext(), px = new Uint8Array(4);
          for (let i = 0; i < 5; i++) { const t = performance.now(); window.draw(0.0001); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); times.push(performance.now() - t); }
          times.sort((a, b) => a - b);
        }
        return { png, calls: st.calls, triangles: st.triangles, ...(timed ? { ms: Math.round(times[2]) } : {}), programs: r.renderer.info.programs.length, textures: r.renderer.info.memory.textures };
      }, { w, h, timed });
      writeFileSync(join(out, `${weather}-${name}.png`), Buffer.from(res.png.split(',')[1], 'base64'));
      const { png: _png, ...cost } = res;
      costs[`${weather}-${name}`] = cost;
      console.log(Math.round(performance.now() / 1000) + ' s', tier, weather, name, JSON.stringify(cost));
    }
    await page.close();
  }
  writeFileSync(join(out, 'costs.json'), JSON.stringify({ tier, size: [w, h], costs }, null, 1));
} finally {
  await browser.close();
  try { process.kill(-(server.pid ?? 0)); } catch { /* already gone */ }
}
