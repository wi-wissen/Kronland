// Relief, corner shade and light mask for finished buildings (docs/MODELLE.md#relief-und-lichtmaske-relief): unpack → relief.py → pack.
//   PY=<python of sculpt/kit/setup.sh> node scripts/asset-gen/relief/relief.mjs house farm castle… | all  [--out public/models/buildings] [--ref <commit>] [--jobs 4]
// Always starts from the models without relief: from the folder itself, or, once they carry the mark, from git (--ref, default below).
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync, spawn } from 'node:child_process';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import { createServer } from 'vite';

// assets.js needs Vite (import.meta.glob)
const vite = await createServer({ server: { middlewareMode: true }, appType: 'custom', logLevel: 'error' });
const { BUILDINGS } = await vite.ssrLoadModule('/src/sim/data/buildings.js');
const { OWN_BUILDING_ASSETS, ownBuildingZero } = await vite.ssrLoadModule('/src/render/assets.js');
await vite.close();

/** Last state of the models without relief */
const SOURCE = '1b7da87';
const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf(k); return i < 0 ? d : args.splice(i, 2)[1]; };
const models = 'public/models/buildings', here = 'scripts/asset-gen/relief';
const out = opt('--out', models), ref = opt('--ref', SOURCE), jobs = Number(opt('--jobs', 4)), py = process.env.PY ?? 'python3';
/** Other models of buildings and their plot; they are drawn without the building material, so no mask */
const EXTRA = { house_ruin: 'residence', village_ruin: 'villageCenter', bridge: 'bridge' };
const names = args[0] === 'all' ? [...new Set(Object.values(OWN_BUILDING_ASSETS).flat()), ...Object.keys(EXTRA)] : args;
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'relief-')), src = path.join(tmp, 'src'), work = path.join(tmp, 'work');
fs.mkdirSync(src);

await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
/** Game size of one model unit in tiles, as buildingModel() fits it (src/render/models.js) */
async function tiles(name) {
  const type = EXTRA[name] ?? Object.keys(OWN_BUILDING_ASSETS).find((t) => OWN_BUILDING_ASSETS[t].includes(name));
  if (!type || !BUILDINGS[type] || ownBuildingZero(`buildings/${name}`)) return 1;
  const { min, max } = (await import('@gltf-transform/functions')).getBounds((await io.read(`${src}/${name}.glb`)).getRoot().listScenes()[0]);
  const fill = type === 'headquarters' ? 1.05 : type === 'tower' ? 1 : 0.92, b = BUILDINGS[type];
  return Math.min(b.w * fill / (max[0] - min[0]), b.h * fill / (max[2] - min[2]));
}

const work1 = async (name) => {
  for (const lv of ['', '.lod1', '.lod2']) {
    const file = `${models}/${name}${lv}.glb`;
    if (!fs.existsSync(file)) continue;
    const marked = (await io.read(`${models}/${name}.glb`)).getRoot().getAsset().extras?.relief;
    fs.writeFileSync(`${src}/${name}${lv}.glb`, marked ? execFileSync('git', ['show', `${ref}:${file}`], { maxBuffer: 1 << 26 }) : fs.readFileSync(file));
  }
  const run = (cmd, a) => new Promise((ok, no) => spawn(cmd, a, { stdio: 'inherit', env: { ...process.env, OPENBLAS_NUM_THREADS: '1' } }).on('exit', (c) => (c ? no(new Error(`${name}: ${cmd} ${c}`)) : ok())));
  await run('node', [`${here}/unpack.mjs`, src, work, name]);
  await run(py, [`${here}/relief.py`, work, `${name}:${await tiles(name)}`]);
  await run('node', [`${here}/pack.mjs`, src, work, out, name, ...(EXTRA[name] ? ['--no-mask'] : [])]);
};
const queue = [...names];
await Promise.all(Array.from({ length: jobs }, async () => { while (queue.length) await work1(queue.shift()); }));
// models from before the flags had a node of their own (scripts/asset-gen/flags); finished ones are skipped there
const { WELDED } = await import('../flags/flags.mjs');
const flags = names.filter((n) => WELDED[n]);
if (flags.length) execFileSync('node', ['scripts/asset-gen/flags/flags.mjs', ...flags, '--in', out], { stdio: 'inherit' });
fs.rmSync(tmp, { recursive: true, force: true });
