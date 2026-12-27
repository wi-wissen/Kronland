// Order of drawing among solid things: what covers the ground and the sky comes before them (environment.js DRAW_ORDER).
import { describe, it, expect } from 'vitest';
import * as THREE from 'three';
import { DRAW_ORDER } from '../../src/render/environment.js';
import { splitGridMesh } from '../../src/render/lod.js';

describe('order of drawing', () => {
  it('ground after houses, trees and figures (0), sky last', () => {
    expect(DRAW_ORDER.ground).toBeGreaterThan(0);
    expect(DRAW_ORDER.sky).toBeGreaterThan(DRAW_ORDER.ground);
  });

  it('the tiles of the ground keep the order of the whole mesh', () => {
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(40, 40, 8, 8).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial());
    mesh.renderOrder = DRAW_ORDER.ground;
    const tiles = splitGridMesh(mesh, 16).children;
    expect(tiles.length).toBeGreaterThan(1);
    for (const m of tiles) expect(m.renderOrder).toBe(DRAW_ORDER.ground);
  });
});
