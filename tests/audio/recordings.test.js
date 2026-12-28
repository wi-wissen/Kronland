import fs from 'node:fs';
import { describe, expect, it, vi } from 'vitest';
import { AudioEngine } from '../../src/audio/AudioEngine.js';
import { GameAudio, WORKSHOP_SOUND, ABILITY_SOUND } from '../../src/audio/GameAudio.js';
import { parseManifest } from '../../src/audio/manifest.js';
import { SFX_NAMES } from '../../src/audio/sfx.js';
import { AMBIENT_LAYERS } from '../../src/audio/ambient.js';
import { HEROES } from '../../src/sim/data/units.js';
import { PROFESSIONS } from '../../src/sim/data/professions.js';

const manifest = parseManifest(JSON.parse(fs.readFileSync(new URL('../../public/audio/manifest.json', import.meta.url), 'utf8')));

describe('Kronland sound library', () => {
  it('covers all cues, professions and hero actions with local files', () => {
    expect(Object.keys(manifest.sfx).sort()).toEqual([...SFX_NAMES].sort());
    expect(Object.keys(manifest.ambient).sort()).toEqual([...AMBIENT_LAYERS].sort());
    for (const { building } of Object.values(PROFESSIONS)) {
      if (building) expect(manifest.sfx[WORKSHOP_SOUND[building]], building).toBeDefined();
    }
    for (const hero of Object.values(HEROES)) {
      for (const ability of Object.keys(hero.abilities)) expect(manifest.sfx[ABILITY_SOUND[ability]], ability).toBeDefined();
    }
    for (const group of [manifest.sfx, manifest.ambient]) {
      for (const { files } of Object.values(group)) {
        expect(new Set(files).size).toBe(files.length);
        for (const url of files) expect(fs.existsSync(new URL('../../public/' + url, import.meta.url)), url).toBe(true);
      }
    }
  });

  it('loads one of each kind first and uses available variants if another fails', async () => {
    const a = new AudioEngine();
    a.lite = true;
    a.manifest = parseManifest({ sfx: { clash: ['1.mp3', '2.mp3'], saw: '3.mp3', chop: '4.mp3' } });
    const load = vi.fn(async url => url === 'audio/1.mp3' ? null : { duration: 1.4 });
    a.loadBuffer = load;
    await a.preloadEffects();
    expect(load.mock.calls.map(([url]) => url)).toEqual(['audio/1.mp3', 'audio/3.mp3', 'audio/4.mp3', 'audio/2.mp3']);
    const start = vi.fn();
    a.ctx = { currentTime: 0, state: 'running', createGain: () => ({ gain: {}, connect() {}, disconnect() {} }),
      createBufferSource: () => ({ playbackRate: {}, connect() {}, start }) };
    a.rnd = () => 0;
    expect(a.play('clash')).toBe(true);
    expect(start).toHaveBeenCalledOnce();
    expect(a.lastFile.get('clash')).toBe('audio/2.mp3');
    expect(a.voices.active('clash', 1)).toBe(1);
    expect(a.voices.active('clash', 1.5)).toBe(0);
  });

  it('only plays yard details once per occupied, visible, nearby workplace', () => {
    const farm = { id: 1, kind: 'building', type: 'farm', x: 4, y: 4, w: 2, h: 2 };
    const people = [2, 3, 4].map(id => ({ id, kind: 'worker', state: 'working', workplace: 1 }));
    const sim = { tick: 306, entities: new Map([farm, ...people].map(e => [e.id, e])) };
    const g = new GameAudio({ sim, player: 0 });
    g.audio = { ctx: { state: 'running' }, listener: { x: 5, z: 5, dist: 20 } };
    g.strike = vi.fn();
    g.onTick();
    expect(g.strike).toHaveBeenCalledExactlyOnceWith('hen', 5, 5, 0.36);
    g.audio.listener.x = 100;
    g.onTick();
    g.audio.listener.x = 5;
    g.hidden = () => true;
    g.onTick();
    g.hidden = () => false;
    for (const p of people) p.state = 'resting';
    g.onTick();
    expect(g.strike).toHaveBeenCalledOnce();
  });

  it('keeps the cannon impact separate from arrows and schedules it after flight', () => {
    const g = new GameAudio({ sim: { entities: new Map() }, player: 0 });
    g.at = vi.fn();
    g.onEvents([{ type: 'shot', kind: 'ball', from: { x: 0, y: 0 }, to: { x: 11000, y: 0 } }]);
    expect(g.at.mock.calls.map(([name]) => name)).toEqual(['cannon', 'cannonHit']);
    expect(g.at.mock.calls[1][2].delay).toBeCloseTo(0.5);
  });
});
