import { describe, it, expect } from 'vitest';
import { existsSync, readFileSync, statSync } from 'node:fs';
import * as THREE from 'three';
import { CART_ASSETS, cartGeometry, cartModel, dryPieces, sheltered } from '../../src/render/cart.js';

const file = (model, level) => `public/models/buildings/${model}${level}.glb`;
/** JSON part of a GLB */
const gltf = (path) => { const b = readFileSync(path); return JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)).toString()); };
const levels = ['', '.lod1', '.lod2'];

describe.each(Object.values(CART_ASSETS))("Orrin's cart, model %s", (model) => {
  it('has all levels, each lighter than the one before, one draw call each', () => {
    const tris = [], sizes = [];
    for (const l of levels) {
      expect(existsSync(file(model, l)), file(model, l)).toBe(true);
      const j = gltf(file(model, l)), prims = j.meshes.flatMap((m) => m.primitives);
      expect(prims).toHaveLength(1);
      tris.push(j.accessors[prims[0].indices].count / 3);
      sizes.push(statSync(file(model, l)).size);
    }
    expect(tris[0]).toBeLessThan(10000);
    expect(tris[1]).toBeLessThan(tris[0] * 0.6);
    expect(tris[2]).toBeLessThan(tris[1] * 0.6);
    expect(sizes[0]).toBeLessThan(450e3);
    expect(sizes[1]).toBeLessThan(sizes[0] / 3);
    expect(sizes[2]).toBeLessThan(sizes[1]);
  });

  it('lod1 borrows the texture, lod2 brings its own', () => {
    expect(gltf(file(model, '')).images.length).toBe(3);
    expect(gltf(file(model, '.lod1')).images ?? []).toHaveLength(0);
    expect(gltf(file(model, '.lod2')).images).toHaveLength(1);
  });
});

describe("Orrin's cart in the game", () => {
  it('is broken in chapter 1 and repaired in chapter 5', () => {
    const models = (level) => JSON.parse(readFileSync(`src/sim/missions/levels/${level}/scenario.json`, 'utf8')).landmarks.map((l) => l.model);
    expect(models('c1-lindgrund')).toContain('cartBroken');
    expect(models('c1-lindgrund')).not.toContain('cart');
    expect(models('c5-morvale')).toContain('cart');
  });

  it('shows the stand-in until the model has arrived, standing on the ground', () => {
    for (const name of Object.keys(CART_ASSETS)) {
      const m = cartModel(name);
      expect(m).toBeInstanceOf(THREE.Mesh);
      expect(m.userData.lods).toBeUndefined();
      const g = m.geometry;
      g.computeBoundingBox();
      expect(g.boundingBox.min.y).toBeGreaterThan(-0.1);
      expect(g.boundingBox.max.y).toBeLessThan(1.4);
    }
    expect(cartGeometry(true).attributes.position.count).toBeLessThan(cartGeometry().attributes.position.count);
  });

  it('keeps snow off the load and the counter, not off the cover and the barrel', () => {
    expect(sheltered(0, 0.6, 0.1)).toBe(true); // sacks
    expect(sheltered(-0.75, 0.45, 0)).toBe(true); // buttons
    expect(sheltered(0, 1.14, 0)).toBe(false); // top of the cover
    expect(sheltered(0.3, 0.2, 0.7)).toBe(false); // barrel
  });

  it('keeps snow off the broken wheel and its pieces, which would vanish in the white', () => {
    expect(sheltered(-0.2, 0.04, 0.78, true)).toBe(true); // piece of the rim on the ground
    expect(sheltered(-0.2, 0.04, 0.78)).toBe(false);
    expect(sheltered(-0.75, 0.42, 0.05, true)).toBe(true); // buttons, leaning
    expect(sheltered(0.6, 0.2, 0.6, true)).toBe(false); // barrel
    expect(sheltered(0, 1.12, 0.05, true)).toBe(false); // top of the cover
  });

  it('decides per connected piece, never within one', () => {
    // two triangles sharing an edge, one on its own
    const dry = dryPieces([0, 1, 2, 2, 1, 3, 4, 5, 6], 7, (i) => i < 3 || i === 6);
    expect(dry).toEqual([true, true, true, true, false, false, false]);
  });
});
