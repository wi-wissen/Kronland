// node shot.mjs out.png  glb:clip:t:az:el:ty:dist[:jaw:lids]  ...   (tiles)
import { chromium } from '@playwright/test'; import { createServer } from 'vite'; import fs from 'fs';
const [out, ...tiles] = process.argv.slice(2); const W = Number(process.env.TW || 560), H = Number(process.env.TH || 640);
const s = await createServer({ root: '/home/user/Kronland', server: { port: 4500 + Math.floor(Math.random()*300), fs: { strict: false } }, logLevel: 'error' }); await s.listen();
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const p = await b.newPage({ viewport: { width: W * tiles.length, height: H } }); p.on('console', (m) => m.type() === 'error' && console.log(m.text())); p.on('pageerror', (e) => console.log(String(e)));
await p.goto(s.resolvedUrls.local[0] + 'review/sculpt/shot.html?t=' + encodeURIComponent(tiles.join('|')) + `&w=${W}&h=${H}&team=${process.env.TEAM || ''}&ray=${process.env.RAY || ''}`);
await p.waitForFunction(() => document.title === 'ready', null, { timeout: 90000 }); await p.screenshot({ path: out }); await b.close(); await s.close();
