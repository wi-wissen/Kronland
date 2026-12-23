import { describe, it, expect } from 'vitest';
import { existsSync, readdirSync, readFileSync } from 'node:fs';

/** JSON part of a GLB file. */
const gltf = (path) => { const b = readFileSync(path); return JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)).toString('utf8')); };
const joints = (g) => new Set((g.skins ?? []).flatMap((s) => s.joints.map((j) => g.nodes[j].name)));

describe('Figure models', () => {
  // The game bakes skeleton and clips from the first loaded file, the far version. A bone of the near version that is
  // missing there would fall onto bone 0: long spikes at fingers, face or cloth.
  it('the far version has every bone of the near version', () => {
    const dir = 'public/models/characters/';
    const near = readdirSync(dir).filter((f) => f.endsWith('.glb') && !/\.lod\d\.glb$/.test(f) && existsSync(dir + f.replace('.glb', '.lod1.glb')));
    expect(near.length).toBeGreaterThan(20);
    for (const f of near) {
      const far = joints(gltf(dir + f.replace('.glb', '.lod1.glb')));
      expect([...joints(gltf(dir + f))].filter((n) => !far.has(n)), f).toEqual([]);
    }
  });
});
