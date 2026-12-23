// node sheet.mjs outdir job...   job = name=url[=az,el[,tx,ty,tz,dist]][;view...]  default views
const S0 = process.env.BWORK + '/';
import { createRequire } from 'module'; import fs from 'fs';
const R = createRequire((process.env.REPO || process.cwd()) + '/x.js'); const { chromium } = R('@playwright/test'); const { createServer } = await import((process.env.REPO || process.cwd()) + '/node_modules/vite/dist/node/index.js');
const [out0, ...jobs] = process.argv.slice(2); const out = out0.startsWith('/') ? out0 : S0 + out0; const W = +(process.env.TW || 600), H = +(process.env.TH || 520), COLS = +(process.env.COLS || 3);
fs.mkdirSync(out, { recursive: true });
const S = process.env.BWORK;
const s = await createServer({ root: (process.env.REPO || process.cwd()), configFile: false, cacheDir: S + '/vc', server: { port: 4500 + Math.floor(Math.random() * 300), fs: { strict: false }, watch: null, hmr: false }, logLevel: 'error', optimizeDeps: { include: ['three'], entries: [] },
  plugins: [{ name: 'pg', configureServer(sv) { sv.middlewares.use(async (q, r, n) => { if (!q.url.startsWith('/sheetpage')) return n(); r.setHeader('content-type', 'text/html'); r.end(await sv.transformIndexHtml('/sheetpage.html', fs.readFileSync(S + '/sheet.html', 'utf8'))); }); } }] });
await s.listen();
const b = await chromium.launch({ executablePath: process.env.PW_CHROMIUM, args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const p = await b.newPage({ viewport: { width: W * COLS, height: H * 2 } }); p.on('console', (m) => m.type() === 'error' && console.log(m.text())); p.on('pageerror', (e) => console.log(String(e)));
await p.goto(s.resolvedUrls.local[0] + 'sheetpage'); await p.waitForFunction(() => window.draw, null, { timeout: 40000 });
for (const j of jobs) { const [name, url, v] = j.split('='); const rows = await p.evaluate(([u, v, W, H, C, o]) => window.draw(u, v, W, H, C, o), [url, v || '', W, H, COLS, { mag: !!process.env.MAG, flat: !!process.env.FLAT, turn: process.env.TURN ? +process.env.TURN : null }]); await p.setViewportSize({ width: W * COLS, height: H * rows }); await p.screenshot({ path: `${out}/${name}.${process.env.EXT||'jpg'}`, ...(process.env.EXT ? {} : { quality: 88 }) }); }
await b.close(); await s.close(); process.exit(0);
