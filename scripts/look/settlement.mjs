// The same settlement in summer, rain and winter for comparison pictures: a computer player builds it without
// graphics, the three saves are written as JSON.
//   node scripts/look/settlement.mjs <folder> [seed] [minutes]
import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { Sim } from '../../src/sim/sim.js';
import { saveGame, loadGame } from '../../src/sim/serialize.js';

const [dir = 'test-results/look', seed = '3', minutes = '30'] = process.argv.slice(2);
mkdirSync(dir, { recursive: true });
const sim = new Sim({ seed: Number(seed), players: 2, ai: ['hard', 'easy'], fog: false });
for (let t = 0; t < Number(minutes) * 600; t++) sim.step();
const own = [...sim.entities.values()].filter((e) => e.owner === 0 && e.kind === 'building');
const count = {};
for (const e of own) count[e.type] = (count[e.type] ?? 0) + 1;
const state = JSON.stringify(saveGame(sim));
for (const weather of ['summer', 'rain', 'winter']) {
  const s = loadGame(JSON.parse(state));
  s.setWeather(weather, 36000);
  for (let t = 0; t < 50; t++) s.step();
  s.ai = s.ai.filter((a) => a.player !== 0 && a.id !== 0); // from here on player 0 stands still
  writeFileSync(join(dir, `${weather}.json`), JSON.stringify(saveGame(s)));
}
console.log(`${own.length} buildings`, count);
