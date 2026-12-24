// Building icons rendered from the game models: replaces the b-* cells of the atlas and the single images b-*.webp.
//   node scripts/icons/building-icons.mjs [--preview out.png] [--dry]
// Needs the atlas from slice.mjs. Run it again after slice.mjs or when a building gets a new model.
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import sharp from 'sharp';
import { createRequire } from 'node:module';
import { ATLAS, ATLAS_INDEX } from '../../src/ui/icons/atlas.js';
import { IMAGE_ICONS } from '../../src/ui/icons/index.js';

const { chromium } = createRequire(import.meta.url)('playwright');
const ROOT = path.resolve(import.meta.dirname, '../..'), CELL = 128, SS = 4;
/** Icon → model, turn in degrees */
const ICON = {
  headquarters: ['castle2', 35], villageCenter: ['village2', 35], residence: ['house2', 35], farm: ['farm2', 35], university: ['university2', 35],
  chapel: ['chapel2', 40], storehouse: ['storehouse2', 35], clock: ['clock', 35], windwheel: ['windwheel', 30], tower: ['tower3', 35],
  barracks: ['barracks2', 35], archery: ['archery2', 35], stable: ['stable2', 35], foundry: ['foundry2', 35], weatherTower: ['weather_tower', 35],
  weatherPlant: ['weather_plant', 35], banditCamp: ['bandit_camp', 35], clayMine: ['clay_mine2', 35], stoneMine: ['stone_mine2', 35],
  ironMine: ['iron_mine2', 15], sulfurMine: ['sulfur_mine2', 35], brickworks: ['brickworks', 35], sawmill: ['sawmill2', 35],
  stonemason: ['stonemason2', 35], smithy: ['smithy2', 35], alchemist: ['alchemist2', 35], bank: ['bank2', 35],
  fountain: ['fountain', 35], statue: ['statue', 50], bridge: ['bridge', 25],
};

const page = (jobs) => `<script type="importmap">{"imports":{"three":"/node_modules/three/build/three.module.js"}}</script><script type="module">
import * as T from 'three';
import { GLTFLoader } from '/node_modules/three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from '/node_modules/three/examples/jsm/libs/meshopt_decoder.module.js';
const size = ${CELL * SS}, r = new T.WebGLRenderer({ alpha: true, antialias: true, preserveDrawingBuffer: true }); r.setSize(size, size, false); r.setClearColor(0, 0);
r.toneMapping = T.NeutralToneMapping; r.toneMappingExposure = 1.3; r.shadowMap.enabled = true;
const L = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), team = new T.Color('#2f6fd6'), out = {};
const paint = (m) => { m.onBeforeCompile = (s) => { s.uniforms.team = { value: team }; s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\\nuniform vec3 team;').replace('#include <map_fragment>', \`#include <map_fragment>
  { vec3 g = pow(max(diffuseColor.rgb, 0.), vec3(1. / 2.2)); float m = min(g.r, g.b), w = clamp((m - g.g - .157) / .235, 0., 1.);
    diffuseColor.rgb = mix(diffuseColor.rgb, pow(min(pow(team, vec3(1. / 2.2)) * m / .843, 1.), vec3(2.2)), w); }\`); }; };
for (const [name, file, turn, outline] of ${JSON.stringify(jobs)}) {
  const o = (await L.loadAsync('/public/models/buildings/' + file + '.glb')).scene, scene = new T.Scene(); scene.add(o);
  o.traverse((n) => { if (n.isMesh) { n.castShadow = n.receiveShadow = true; paint(n.material); } });
  if (outline) { // ground that hides the shaft of a mine from outside, without being visible itself
    const s = new T.Shape([[-9, -9], [9, -9], [9, 9], [-9, 9]].map((p) => new T.Vector2(...p))); s.holes.push(new T.Path(outline.map(([x, z]) => new T.Vector2(x, -z))));
    const g = new T.Mesh(new T.ShapeGeometry(s), new T.MeshBasicMaterial({ colorWrite: false })); g.rotation.x = -Math.PI / 2; g.renderOrder = -1; scene.add(g);
  }
  const box = new T.Box3().setFromObject(o); if (outline) box.min.y = Math.max(box.min.y, -.1);
  const c = box.getCenter(new T.Vector3()), R = box.getSize(new T.Vector3()).length();
  const cam = new T.OrthographicCamera(-R, R, R, -R, .1, 60), a = turn * Math.PI / 180, e = .5;
  cam.position.set(c.x + Math.sin(a) * Math.cos(e) * 20, c.y + Math.sin(e) * 20, c.z + Math.cos(a) * Math.cos(e) * 20); cam.lookAt(c); cam.updateMatrixWorld();
  const sun = new T.DirectionalLight(0xfff1dc, 3.3); sun.position.set(c.x - 6 + Math.sin(a) * 6, c.y + 12, c.z + 9); sun.target.position.copy(c); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.normalBias = .03;
  Object.assign(sun.shadow.camera, { left: -R, right: R, top: R, bottom: -R, far: 60 }); scene.add(sun, sun.target, new T.HemisphereLight(0xeaf2ff, 0xb59a78, 2.2));
  r.render(scene, cam); // first pass finds the visible extent
  const gl = r.getContext(), px = new Uint8Array(size * size * 4); gl.readPixels(0, 0, size, size, gl.RGBA, gl.UNSIGNED_BYTE, px);
  let x0 = size, x1 = 0, y0 = size, y1 = 0; for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) if (px[(y * size + x) * 4 + 3] > 60) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
  const u = (v) => (v / size * 2 - 1) * R, h = (u(Math.max(x1 - x0, y1 - y0)) + R) / 2 * 1.06, cx = (u(x0) + u(x1)) / 2, cy = (u(y0) + u(y1)) / 2;
  Object.assign(cam, { left: cx - h, right: cx + h, bottom: cy - h, top: cy + h }); cam.updateProjectionMatrix(); r.render(scene, cam); out[name] = r.domElement.toDataURL('image/png');
}
window.out = out;
</script>`;

/** Shrink, a little more colour and a thin dark rim so the icon stands out at 34 px like the painted ones. */
async function finish(url) {
  const big = Buffer.from(url.split(',')[1], 'base64'), inner = CELL - 6;
  const img = await sharp(big).resize(inner, inner, { kernel: 'lanczos3' }).modulate({ saturation: 1.1 }).sharpen({ sigma: .7 }).extend({ top: 3, bottom: 3, left: 3, right: 3, background: '#0000' }).png().toBuffer();
  const alpha = await sharp(img).extractChannel(3).blur(1.1).linear(2.2, 0).raw().toBuffer(), rim = Buffer.alloc(CELL * CELL * 4);
  for (let i = 0; i < CELL * CELL; i++) { rim[i * 4] = 38; rim[i * 4 + 1] = 24; rim[i * 4 + 2] = 14; rim[i * 4 + 3] = Math.min(255, alpha[i]) * .85; }
  return sharp(rim, { raw: { width: CELL, height: CELL, channels: 4 } }).composite([{ input: img }]).png().toBuffer();
}

const jobs = Object.entries(ICON).map(([type, [file, turn]]) => {
  const pit = path.join(ROOT, `src/render/buildingData/${file}.pit.json`);
  return [type, file, turn, fs.existsSync(pit) ? JSON.parse(fs.readFileSync(pit)).outline : null];
});
const server = http.createServer((q, s) => {
  if (q.url === '/') { s.writeHead(200, { 'content-type': 'text/html' }); return s.end(page(jobs)); }
  const f = path.join(ROOT, decodeURIComponent(q.url.split('?')[0]));
  if (!f.startsWith(ROOT + path.sep) || !fs.existsSync(f)) { s.writeHead(404); return s.end(); }
  s.writeHead(200, { 'content-type': f.endsWith('.js') ? 'text/javascript' : 'application/octet-stream' }); return s.end(fs.readFileSync(f));
}).listen(0, '127.0.0.1');
await new Promise((ok) => { server.once('listening', ok); });
const browser = await chromium.launch({ executablePath: process.env.PW_CHROMIUM || undefined, args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
let shots;
try {
  const p = await browser.newPage(); p.on('pageerror', (e) => console.error(e.message));
  await p.goto(`http://127.0.0.1:${server.address().port}/`); await p.waitForFunction(() => window.out, null, { timeout: 300000 }); shots = await p.evaluate(() => window.out);
} finally { await browser.close(); server.close(); }

const icons = {}; for (const [type, url] of Object.entries(shots)) icons[type] = await finish(url);
const arg = process.argv.indexOf('--preview');
if (arg > 0) {
  const cells = Object.values(icons), rows = Math.ceil(cells.length / 10);
  await sharp({ create: { width: 10 * CELL, height: rows * CELL, channels: 4, background: '#3b291c' } }).composite(cells.map((input, i) => ({ input, left: i % 10 * CELL, top: Math.floor(i / 10) * CELL }))).png().toFile(process.argv[arg + 1]);
}
if (!process.argv.includes('--dry')) {
  const file = path.join(ROOT, 'public', ATLAS.url), { data, info } = await sharp(file).ensureAlpha().raw().toBuffer({ resolveWithObject: true });
  for (const [type, png] of Object.entries(icons)) {
    const i = ATLAS_INDEX[`b-${type}`], single = IMAGE_ICONS[`b-${type}`];
    if (single) await sharp(png).webp({ quality: 90 }).toFile(path.join(ROOT, 'public', single));
    if (i === undefined) continue;
    const cell = await sharp(png).ensureAlpha().raw().toBuffer(), left = i % ATLAS.cols * CELL, top = Math.floor(i / ATLAS.cols) * CELL;
    for (let y = 0; y < CELL; y++) cell.copy(data, ((top + y) * info.width + left) * 4, y * CELL * 4, (y + 1) * CELL * 4);
  }
  await sharp(data, { raw: { width: info.width, height: info.height, channels: 4 } }).webp({ quality: 92, alphaQuality: 100, effort: 6 }).toFile(file);
}
console.log(`${Object.keys(icons).length} building icons`);
