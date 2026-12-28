import { describe, it, expect } from 'vitest';
import { existsSync, readFileSync, statSync } from 'node:fs';
import * as THREE from 'three';
import { CART_ASSET, cartGeometry, cartModel, dryPieces, sheltered } from '../../src/render/cart.js';

const file = (level) => `public/models/buildings/${CART_ASSET}${level}.glb`;
/** JSON part of a GLB */
const gltf = (path) => { const b = readFileSync(path); return JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)).toString()); };
const levels = ['', '.lod1', '.lod2'];

describe("Orrin's cart (own model)", () => {
  it('has all levels, each lighter than the one before, one draw call each', () => {
    const tris = [], sizes = [];
    for (const l of levels) {
      expect(existsSync(file(l)), file(l)).toBe(true);
      const j = gltf(file(l)), prims = j.meshes.flatMap((m) => m.primitives);
      expect(prims).toHaveLength(1);
      tris.push(j.accessors[prims[0].indices].count / 3);
      sizes.push(statSync(file(l)).size);
    }
    expect(tris[0]).toBeLessThan(10000);
    expect(tris[1]).toBeLessThan(tris[0] * 0.6);
    expect(tris[2]).toBeLessThan(tris[1] * 0.6);
    expect(sizes[0]).toBeLessThan(450e3);
    expect(sizes[1]).toBeLessThan(sizes[0] / 3);
    expect(sizes[2]).toBeLessThan(sizes[1]);
  });

  it('lod1 borrows the texture, lod2 brings its own', () => {
    expect(gltf(file('')).images.length).toBe(3);
    expect(gltf(file('.lod1')).images ?? []).toHaveLength(0);
    expect(gltf(file('.lod2')).images).toHaveLength(1);
  });

  it('shows the stand-in until the model has arrived, standing on the ground', () => {
    const m = cartModel();
    expect(m).toBeInstanceOf(THREE.Mesh);
    expect(m.userData.lods).toBeUndefined();
    const g = cartGeometry();
    g.computeBoundingBox();
    expect(g.boundingBox.min.y).toBeGreaterThan(-0.1);
    expect(g.boundingBox.max.y).toBeLessThan(1.4);
  });

  it('keeps snow off the load and the counter, not off the cover and the barrel', () => {
    expect(sheltered(0, 0.6, 0.1)).toBe(true); // sacks
    expect(sheltered(-0.75, 0.45, 0)).toBe(true); // buttons
    expect(sheltered(0, 1.14, 0)).toBe(false); // top of the cover
    expect(sheltered(0.3, 0.2, 0.7)).toBe(false); // barrel
  });

  it('decides per connected piece, never within one', () => {
    // two triangles sharing an edge, one on its own
    const dry = dryPieces([0, 1, 2, 2, 1, 3, 4, 5, 6], 7, (i) => i < 3 || i === 6);
    expect(dry).toEqual([true, true, true, true, false, false, false]);
  });
});
