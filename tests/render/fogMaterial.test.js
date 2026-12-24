import { describe, it, expect } from 'vitest';
import * as THREE from 'three';
import { patchFog } from '../../src/render/fog.js';
import { snowMaterial } from '../../src/render/snow.js';

const compile = (m) => {
  const s = { uniforms: {}, vertexShader: THREE.ShaderLib.standard.vertexShader, fragmentShader: THREE.ShaderLib.standard.fragmentShader };
  m.onBeforeCompile.call(m, s, null);
  return s;
};
const count = (src) => src.split('uniform sampler2D kFowTex').length - 1;

describe('Fog of war in materials', () => {
  it('is built in once, also when a copy of a foggy material is patched again', () => {
    const a = new THREE.MeshStandardMaterial();
    patchFog(a);
    const b = snowMaterial(a);
    patchFog(b);
    for (const m of [a, b]) {
      const s = compile(m);
      expect([count(s.vertexShader), count(s.fragmentShader)]).toEqual([1, 1]);
      expect(s.uniforms.kFowTex).toBeDefined();
    }
  });
});
