// Own maps in the browser: list, save, open, delete. Same storage as save games (backends.js, own database), so maps
// survive closing the page; files for passing them on come from src/levels/package.js.
//   'index' → JSON list of the entries, 'map:<id>' → compressed scenario

import { IdbBackend, LocalStorageBackend, MemoryBackend } from './backends.js';
import { encode, decode } from './codec.js';
import { SaveError } from './format.js';
import { mapSeats } from '../sim/ownMap.js';
import { validateScenario } from '../sim/scripting/scenario.js';

const newId = () => 'm' + Date.now().toString(36) + Math.random().toString(36).slice(2, 7);

/**
 * @typedef {Object} MapEntry
 * @property {string} id @property {any} title { de, en } @property {number} size longer side in tiles
 * @property {number} seats players a free game can have @property {string} savedAt ISO time @property {string} kind
 */

const parseIndex = (raw) => { try { const l = JSON.parse(raw ?? '[]'); return Array.isArray(l) ? l.filter((e) => typeof e?.id === 'string') : []; } catch { return []; } };

export class MapStore {
  constructor(backend) { this.backend = backend; }

  /** Newest first. @returns {Promise<MapEntry[]>} */
  async list() { return parseIndex(await this.backend.get('index')).sort((a, b) => (a.savedAt < b.savedAt ? 1 : -1)); }

  /** @returns {Promise<any>} scenario */
  async open(id) {
    const raw = await this.backend.get(`map:${id}`);
    if (raw === null) throw new SaveError('editor.err.mapMissing');
    let s;
    try { s = JSON.parse(await decode(raw)); } catch (e) { throw new SaveError('editor.err.mapBroken', {}, e); }
    if (validateScenario(s).length) throw new SaveError('editor.err.mapBroken');
    return s;
  }

  /** Save under an id (same id = replace). @returns {Promise<MapEntry>} */
  async save(scenario, id = null) {
    const t = scenario.world?.terrain, entry = {
      id: id ?? newId(), title: scenario.title, kind: scenario.kind ?? 'mission', savedAt: new Date().toISOString(),
      size: t ? Math.max(t.w, t.h) : scenario.world?.size ?? 96, seats: mapSeats(scenario),
    };
    const text = await encode(JSON.stringify(scenario));
    await this.backend.atomic('index', (raw) => ({ value: JSON.stringify([entry, ...parseIndex(raw).filter((e) => e.id !== entry.id)]), set: [[`map:${entry.id}`, text]] }));
    return entry;
  }

  async delete(id) { await this.backend.atomic('index', (raw) => ({ value: JSON.stringify(parseIndex(raw).filter((e) => e.id !== id)), del: [`map:${id}`] })); }
}

let store = null;
/** Shared store, opened once: IndexedDB, else localStorage, else memory. @returns {Promise<MapStore>} */
export function getMapStore() {
  store ??= (async () => {
    let b = null;
    try { b = await IdbBackend.open('kronland-maps'); } catch { /* blocked */ }
    b ??= LocalStorageBackend.usable() ? new LocalStorageBackend(globalThis.localStorage, 'kronland-maps:') : new MemoryBackend();
    return new MapStore(b);
  })();
  return store;
}
