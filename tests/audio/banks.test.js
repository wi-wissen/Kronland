import { afterEach, describe, expect, it, vi } from 'vitest';
import { readFileSync, mkdtempSync, mkdirSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { tmpdir } from 'node:os';
import { packAudio } from '../../scripts/audio-banks.js';
import { buildAssetMap } from '../../scripts/vite-hashed-assets.js';
import { SoundBanks } from '../../src/audio/banks.js';
import { AudioEngine } from '../../src/audio/AudioEngine.js';
import { parseManifest, MANIFEST_URL } from '../../src/audio/manifest.js';

afterEach(() => vi.unstubAllGlobals());

describe('Sound banks', () => {
  it('recovers every shipped clip byte for byte with one request per bank, keeping beds out of the menu', async () => {
    const dir = resolve(__dirname, '../../public');
    const { generated, packed } = packAudio(dir);
    const raw = JSON.parse(generated.get(MANIFEST_URL));
    const a = new AudioEngine();
    a.manifest = parseManifest(raw);
    a.banks = new SoundBanks(raw.banks);
    const get = vi.fn(async url => new Response(generated.get(url)));
    vi.stubGlobal('fetch', get);
    // Transfer the input just like a real decoder. A shared, unsliced buffer would detach.
    a.ctx = { decodeAudioData: async bytes => Buffer.from(structuredClone(bytes, { transfer: [bytes] })) };
    await a.preloadEffects();
    expect(get).toHaveBeenCalledTimes(9);
    expect(get.mock.calls[0][0]).toBe('audio/banks/start.bank');
    expect(a.sfxFiles.size).toBe(101);
    await Promise.all(Object.keys(a.manifest.ambient).map(key => a.loadEntryBuffer('ambient', key)));
    expect(get).toHaveBeenCalledTimes(11);
    expect(a.buffers.size).toBe(107);
    expect(new Set(a.buffers.keys())).toEqual(packed);
    for (const [file, promise] of a.buffers) {
      expect((await promise).equals(readFileSync(join(dir, file))), file).toBe(true);
      expect(a.banks.clips.get(file).bank.pending).toBeNull();
    }
  });

  it('serves hashed banks instead of duplicates and only invalidates the changed bank for a same-length edit', () => {
    const dir = mkdtempSync(join(tmpdir(), 'kronland-banks-'));
    mkdirSync(join(dir, 'audio/sfx'), { recursive: true });
    writeFileSync(join(dir, MANIFEST_URL), JSON.stringify({ sfx: { click: 'sfx/a.mp3', extra: 'sfx/b.mp3' } }));
    writeFileSync(join(dir, 'audio/sfx/a.mp3'), 'A');
    writeFileSync(join(dir, 'audio/sfx/b.mp3'), 'B');
    const map = buildAssetMap(dir);
    expect(Object.keys(map).sort()).toEqual(['audio/banks/other-variants.bank', 'audio/banks/start.bank', MANIFEST_URL]);
    writeFileSync(join(dir, 'audio/sfx/a.mp3'), 'C');
    const next = buildAssetMap(dir);
    expect(Object.keys(map).filter(f => map[f] !== next[f])).toEqual(['audio/banks/start.bank']);
  });

  it('isolates truncated banks, bad decodes and failed requests while keeping other takes playable', async () => {
    const a = new AudioEngine();
    a.manifest = parseManifest({ sfx: { clash: ['1.mp3', '2.mp3', '3.mp3', '4.mp3'] } });
    a.banks = new SoundBanks({
      'banks/a.bank': [['1.mp3', 1], ['2.mp3', 1]],
      'banks/b.bank': [['3.mp3', 10]],
      'banks/c.bank': [['4.mp3', 1]],
    });
    vi.stubGlobal('fetch', async url => new Response('AB', { status: url.endsWith('c.bank') ? 404 : 200 }));
    a.ctx = { decodeAudioData: async bytes => {
      if (new Uint8Array(bytes)[0] === 65) throw new Error('Bad clip');
      return { duration: 1 };
    } };
    await a.preloadEffects();
    expect([...a.sfxFiles.keys()]).toEqual(['audio/2.mp3']);
  });

  it('rejects invalid ranges and bank paths before using the index', () => {
    const banks = new SoundBanks({
      '../outside.bank': [['a.mp3', 1]],
      'banks/bad.bank': [['b.mp3', 1], ['c.mp3', -1]],
      'banks/invalid.bank': [['../bad.mp3', 2]],
      'banks/good.bank': [['d.mp3', 1]],
    }, '../audio/');
    expect([...banks.clips.keys()]).toEqual(['../audio/d.mp3']);
  });
});
