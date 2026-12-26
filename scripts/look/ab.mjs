// Frame times of several builds against each other: all in one browser, frame by frame in turn. Separate runs of the same build
// differ by up to a quarter on a machine without a graphics card; taken in turn, every build meets the same disturbances.
//   node scripts/look/ab.mjs <build>,<build>[,…] <saves> [--tier medium] [--weather summer] [--views far,play] [--rounds 9]
//        [--more '{"x":{"x":0,"z":2,"dist":50,"yaw":0.7}}'] [--size 1440x900] [--port 6400]
// The first build is the reference. Prints per view median and minimum in ms, and their difference in percent. A few percent
// remain uncertain; nothing else may run on the machine meanwhile.
import { chromium } from '@playwright/test';
import { spawn } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { basename, join, resolve } from 'node:path';

const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf(k); if (i < 0) return d; const v = args[i + 1]; args.splice(i, 2); return v; };
const tier = opt('--tier', 'medium'), weather = opt('--weather', 'summer'), rounds = Number(opt('--rounds', 9)), port = Number(opt('--port', 6400));
const [w, h] = opt('--size', '1440x900').split('x').map(Number);
/** Viewpoints relative to the castle, as in shots.mjs */
const VIEWS = {
  far: { x: 0, z: 2, dist: 68, yaw: 0.7 }, play: { x: 2, z: 5, dist: 28, yaw: 0.7 }, near: { x: 1, z: 7, dist: 11, yaw: 0.7 },
  meadow: { x: -14, z: 10, dist: 6, yaw: -0.4 }, ...JSON.parse(opt('--more', '{}')),
};
const views = opt('--views', 'far,play').split(',');
const [list = 'dist', saves = 'test-results/look'] = args, builds = list.split(',');

const servers = builds.map((d, i) => spawn('npx', ['vite', 'preview', '--port', String(port + i), '--strictPort', '--outDir', resolve(d)], { stdio: 'ignore', detached: true }));
const up = async (i) => { try { return (await fetch(`http://localhost:${port + i}/play/`)).ok; } catch { return false; } };
for (const i of builds.keys()) for (let n = 0; n < 60 && !(await up(i)); n++) await new Promise((r) => setTimeout(r, 500));
const browser = await chromium.launch({
  args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
  ...(process.env.PW_CHROMIUM ? { executablePath: process.env.PW_CHROMIUM } : {}),
});
try {
  const state = readFileSync(join(saves, `${weather}.json`), 'utf8');
  const pages = await Promise.all(builds.map(async (_, i) => {
    const page = await (await browser.newContext({ viewport: { width: w, height: h }, serviceWorkers: 'block' })).newPage();
    page.setDefaultTimeout(120_000);
    await page.addInitScript(() => {
      let s = 1;
      Math.random = () => { s = (s * 48271) % 2147483647; return s / 2147483647; };
      const get = WebGL2RenderingContext.prototype.getParameter;
      WebGL2RenderingContext.prototype.getParameter = function (p) { return p === 37446 ? 'Test GPU' : get.call(this, p); };
    });
    await page.goto(`http://localhost:${port + i}/play/?quality=${tier}`);
    await page.waitForFunction(() => /** @type {any} */ (document.querySelector('#app'))?._vnode?.component?.proxy?.boot);
    await page.evaluate(async (text) => {
      await /** @type {any} */ (document.querySelector('#app'))._vnode.component.proxy.boot({ load: JSON.parse(text) });
      const e = /** @type {any} */ (window).__kronland;
      e.paused = true; e.start = () => {}; cancelAnimationFrame(e.raf);
      window.draw = (dt) => e.renderer.frame(1, dt, e.prev, { selected: new Set(), ghost: null, hint: null, landmarks: null, revealAll: true, paused: false, speed: 1 });
    }, state);
    return page;
  }));
  for (const name of views) {
    const v = VIEWS[name];
    if (!v) throw new Error('Unknown view: ' + name);
    for (const page of pages) await page.evaluate(({ v, w, h }) => {
      const e = /** @type {any} */ (window).__kronland, r = e.renderer, hq = e.sim.findBuilding(0, 'headquarters');
      cancelAnimationFrame(e.raf);
      r.rig.yaw = v.yaw; r.rig.dist = v.dist; r.rig.pitch = v.pitch ?? 0.95;
      r.rig.lookAt(hq.x + hq.w / 2 + v.x, hq.y + hq.h / 2 + v.z);
      r.setSize(w, h); window.draw(0.05); r.setSize(Math.round(w / 8), Math.round(h / 8));
    }, { v, w, h });
    // small pictures until the models have arrived
    for (let i = 0; i < 9; i++) { for (const page of pages) await page.evaluate(() => window.draw(0.05)); await new Promise((r) => setTimeout(r, 700)); }
    for (const page of pages) await page.evaluate(({ w, h }) => { /** @type {any} */ (window).__kronland.renderer.setSize(w, h); window.draw(0.05); }, { w, h });
    const times = builds.map(() => /** @type {number[]} */ ([]));
    for (let n = 0; n < rounds; n++) for (let k = 0; k < pages.length; k++) {
      const i = n % 2 ? pages.length - 1 - k : k; // there and back, so that no build always comes first
      times[i].push(await pages[i].evaluate(() => {
        const gl = /** @type {any} */ (window).__kronland.renderer.renderer.getContext(), px = new Uint8Array(4), t = performance.now();
        window.draw(0.0001);
        gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); // waits for the picture
        return performance.now() - t;
      }));
    }
    const mid = times.map((t) => [...t].sort((a, b) => a - b)[t.length >> 1]), min = times.map((t) => Math.min(...t));
    const part = (x, i) => `${Math.round(x[i])} ms${i ? ` (${((x[i] / x[0] - 1) * 100).toFixed(1)} %)` : ''}`;
    console.log(tier, weather, name, builds.map((d, i) => `${basename(d)}: median ${part(mid, i)}, min ${part(min, i)}`).join(' | '));
  }
} finally {
  await browser.close();
  for (const s of servers) try { process.kill(-(s.pid ?? 0)); } catch { /* already gone */ }
}
