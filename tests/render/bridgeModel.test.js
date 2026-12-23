import { describe, it, expect } from 'vitest';
import * as THREE from 'three';
import { bridgeAssetModel } from '../../src/render/models.js';
import { findParts } from '../../src/render/movingParts.js';
import { prepareWaves } from '../../src/render/wave.js';

/** Substitute model: long box along z (like the Meshy bridge after building). */
function fakeBridge() {
  const root = new THREE.Group();
  root.add(new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.5, 1.9), new THREE.MeshStandardMaterial()));
  return root;
}
const extent = (g) => { g.updateMatrixWorld(true); return new THREE.Box3().setFromObject(g).getSize(new THREE.Vector3()); };

describe('Own bridge model', () => {
  it('stretches to the length of the bridge site and fits across', () => {
    const along = extent(bridgeAssetModel(fakeBridge(), 7, 2, 0));
    expect(along.x).toBeCloseTo(7.6, 1); // length + 0.3 overhang each
    expect(along.z).toBeCloseTo(1.9, 1);
    const across = extent(bridgeAssetModel(fakeBridge(), 2, 4, 1));
    expect(across.z).toBeCloseTo(4.6, 1);
    expect(across.x).toBeCloseTo(1.9, 1);
  });
  it('sets the deck top edge to y = 0 (rest below)', () => {
    const g = bridgeAssetModel(fakeBridge(), 3, 2, 0);
    g.updateMatrixWorld(true);
    const b = new THREE.Box3().setFromObject(g);
    expect(b.min.y).toBeLessThan(0);
    expect(b.max.y).toBeGreaterThan(0);
  });
  it('compressed positions (normalised Int16) do not clip on the longest site', () => {
    const src = fakeBridge(), geo = src.children[0].geometry, p = geo.attributes.position, q = new Int16Array(p.count * 3);
    for (let i = 0; i < q.length; i++) q[i] = Math.round(p.array[i] * 32767);
    geo.setAttribute('position', new THREE.BufferAttribute(q, 3, true));
    expect(extent(bridgeAssetModel(src, 9, 2, 0)).x).toBeCloseTo(9.6, 1);
    expect(geo.attributes.position.array).toBe(q); // the loaded model stays as it is
  });
  it('flags keep waving: across the bridge, the swing in tiles, in both directions', () => {
    const flagged = () => {
      const src = fakeBridge(), n = new THREE.Group(), m = new THREE.Mesh(new THREE.PlaneGeometry(0.1, 0.06, 4, 1).translate(0.05, 0, 0), new THREE.MeshStandardMaterial());
      n.userData.wave = { dir: { x: 1, y: 0, z: 0 }, amount: 0.05 }; n.position.set(0.1, 0.2, 0.85); n.rotation.y = Math.PI / 2; n.add(m); src.add(n);
      prepareWaves(src);
      return src;
    };
    for (const [w, d] of [[7, 2], [2, 7]]) {
      const g = bridgeAssetModel(flagged(), w, d, 0), [flag] = findParts(g);
      expect(findParts(g)).toHaveLength(1);
      g.updateMatrixWorld(true);
      const a = flag.geometry.attributes.aWave;
      expect(new THREE.Vector3().fromBufferAttribute(a, 1).applyMatrix3(new THREE.Matrix3().setFromMatrix4(flag.matrixWorld)).length()).toBeCloseTo(0.05);
      expect(Math.max(...Array.from({ length: a.count }, (_, i) => a.getW(i)))).toBeCloseTo(1);
    }
  });
});
