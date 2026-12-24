// Melee strikes: one clip cycle per attack with the blow on the hit; hand-driven parts of buildings only move while
// somebody stands at their work place.
import { describe, it, expect } from 'vitest';
import { existsSync, readFileSync } from 'node:fs';
import * as THREE from 'three';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import { noteStrike, shotCycle, Renderer } from '../../src/render/Renderer.js';
import { syncShot } from '../../src/render/characters.js';
import { moveParts } from '../../src/render/movingParts.js';
import { SPOTS } from '../../src/render/buildingData.js';
import { UNITS } from '../../src/sim/data/units.js';
import { strikeClips, measureStrike } from '../../scripts/asset-gen/strikes.mjs';

const MODELS = new URL('../../public/models/', import.meta.url);
const manifest = JSON.parse(readFileSync(new URL('characters/manifest.json', MODELS), 'utf8'));
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });

describe('Melee strikes', () => {
  it('the gap between two hits is remembered, a long break is none', () => {
    const m = new Map();
    noteStrike(m, 7, 10); expect(m.get(7)).toEqual({ at: 10, gap: 0 });
    noteStrike(m, 7, 11.5); expect(m.get(7)).toEqual({ at: 11.5, gap: 1.5 });
    noteStrike(m, 7, 40); expect(m.get(7)).toEqual({ at: 40, gap: 1.5 });
  });

  it('every hit of a spearman shows the thrust', () => {
    const clip = { duration: 3, shot: manifest.models.Spearman.shots.attack }, r = { clipT0: -1.234 }, m = new Map();
    for (let at = 5; at < 20; at += UNITS.spear1.cooldown / 10) {
      noteStrike(m, 1, at);
      syncShot(r, clip, at, shotCycle(m.get(1), UNITS.spear1.cooldown));
      expect((((at - r.clipT0) * r.shotRate) / clip.duration) % 1).toBeCloseTo(clip.shot.release, 5);
    }
  });

  const clips = [...strikeClips(manifest)];
  it('covers all melee fighters', () => {
    for (const m of ['Swordsman', 'SwordsmanF', 'Spearman', 'SpearmanF', 'HeavyRider', 'HeavyRiderF', 'Bandit', 'BanditF', 'Nelia', 'Orrin', 'Taran', 'Malvor']) expect(clips.map((c) => c[0])).toContain(m);
  });
  it.each(clips)('%s: the blow in the manifest is where the weapon reaches farthest', async (m, anims) => {
    const doc = await io.read(new URL(`characters/${m}.lod1.glb`, MODELS).pathname), tools = Object.keys(manifest.models[m].props ?? {}).filter((t) => t !== 'Shield');
    for (const a of anims) {
      const s = measureStrike(doc, a, tools);
      expect(s.reach).toBeGreaterThan(0.3);
      expect(Math.abs(s.release - manifest.models[m].shots[a].release), 'run scripts/asset-gen/strikes.mjs').toBeLessThan(0.03);
    }
  });
});

describe('Hand-driven parts of buildings', () => {
  const saw = () => { const g = new THREE.Object3D(); g.name = 'gatesaw'; g.userData.swing = { axis: { x: 0, y: 0, z: 1 }, angle: 0.1, speed: 5, when: 'work' }; return g; };
  const run = (g, places) => { let max = 0; for (let i = 0; i < 40; i++) { moveParts([g], { time: i / 20, dt: 0.05, work: true, places }); max = Math.max(max, Math.abs(g.quaternion.z)); } return max; };
  it('stand still while nobody is at their place, even if others work in the building', () => {
    expect(run(saw(), new Map([['gatesaw', false]]))).toBe(0);
    expect(run(saw(), new Map([['gatesaw', true]]))).toBeGreaterThan(0.01);
    expect(run(saw(), null)).toBeGreaterThan(0.01); // not tied to a place
  });

  it('a part is worked when its figure is drawn at the place', () => {
    const at = SPOTS.sawmill2.findIndex((s) => s.drives === 'gatesaw'), who = SPOTS.sawmill2.map(() => 0), records = new Map();
    const r = { workPlaces: { held: new Map([[1, { level: 1, who }]]) }, chars: { records } }, b = { id: 1, type: 'sawmill', level: 1 };
    const busy = () => Renderer.prototype.busyParts.call(r, b).get('gatesaw');
    expect(busy()).toBe(false);
    who[at] = 9; expect(busy()).toBe(false);
    records.set(9, { workplace: 0 }); expect(busy()).toBe(false); // still on the way
    records.set(9, { workplace: 1 }); expect(busy()).toBe(true);
  });

  it('every driven part exists in the model and moves only for work', async () => {
    for (const [name, spots] of Object.entries(SPOTS)) {
      const parts = spots.flatMap((s) => s.drives ?? []);
      if (!parts.length) continue;
      const file = new URL(`buildings/${name}.glb`, MODELS);
      expect(existsSync(file)).toBe(true);
      const nodes = (await io.read(file.pathname)).getRoot().listNodes();
      for (const p of parts) {
        const x = nodes.find((n) => n.getName() === p)?.getExtras() ?? {};
        expect((x.swing ?? x.turn)?.when, `${name}: ${p}`).toBe('work');
      }
    }
  });
});
