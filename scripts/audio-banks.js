// Production only. Preserve complete encoded clips (including gapless metadata) and index
// their byte lengths in the manifest. No transcoder, padding or second copy in dist/.
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { parseManifest, MANIFEST_URL } from '../src/audio/manifest.js';

// Order also determines preload priority. Put extra takes in separate, lower priority banks.
const GROUPS = {
  start: ['click', 'hover', 'chop', 'clash'],
  tools: ['anvil', 'hammer', 'pickaxe', 'saw', 'chisel', 'bubble', 'confirm', 'error', 'open', 'place'],
  weapons: ['arrowShot', 'arrowHit', 'death', 'ballista', 'cannon', 'cannonHit', 'explosion', 'buildingCrash', 'fuse'],
  town: ['hen', 'cart', 'ledger', 'gear', 'count', 'kiln', 'bird', 'thunder'],
  notices: ['coin', 'buildingDone', 'serfBought', 'research', 'workerArrived', 'upgrade', 'blessing', 'recruited', 'heroDown', 'notify', 'alarm'],
  heroes: ['whirl', 'trap', 'turret', 'heal', 'might', 'rout', 'scout', 'bribe'],
};
const BEDS = { landscape: ['summer', 'wind', 'water'], weather: ['winter', 'rain', 'battle'] };

export function packAudio(publicDir) {
  const generated = new Map(), packed = new Set();
  const path = join(publicDir, MANIFEST_URL);
  if (!existsSync(path)) return { generated, packed };
  const raw = JSON.parse(readFileSync(path, 'utf8'));
  const manifest = parseManifest(raw);
  const banks = {};
  function pack(name, files) {
    const chunks = [], index = [];
    for (const file of files) {
      if (packed.has(file) || !/^audio\/(sfx|ambient)\//.test(file)) continue;
      const bytes = readFileSync(join(publicDir, file));
      if (!bytes.length) throw new Error('Empty sound clip: ' + file);
      packed.add(file);
      index.push([file.slice('audio/'.length), bytes.length]);
      chunks.push(bytes);
    }
    if (!chunks.length) return;
    const bank = 'banks/' + name + '.bank';
    banks[bank] = index;
    generated.set('audio/' + bank, Buffer.concat(chunks));
  }
  const effects = keys => keys.flatMap(k => manifest.sfx[k]?.files ?? []);
  for (const [name, keys] of Object.entries(GROUPS)) {
    pack(name, keys.flatMap(k => manifest.sfx[k]?.files.slice(0, 1) ?? []));
  }
  // pack() skips already included files. New cues automatically go into the last group.
  pack('work-variants', effects(['click', 'hover', 'chop', ...GROUPS.tools]));
  pack('combat-variants', effects(['clash', ...GROUPS.weapons]));
  pack('other-variants', effects(Object.keys(manifest.sfx)));
  for (const [name, keys] of Object.entries(BEDS)) {
    pack(name, keys.flatMap(k => manifest.ambient[k]?.files ?? []));
  }
  pack('ambience', Object.values(manifest.ambient).flatMap(e => e.files));
  if (packed.size) generated.set(MANIFEST_URL, Buffer.from(JSON.stringify({ ...raw, banks })));
  return { generated, packed };
}
