import { describe, expect, it } from 'vitest';
import * as THREE from 'three';
import { PEEK, injectPeek, peekUniforms, setPeek } from '../../src/render/peek.js';

const camera = () => {
  const c = new THREE.PerspectiveCamera(40, 2, 0.5, 200);
  c.position.set(10, 12, 20); c.lookAt(10, 0, 5); c.updateMatrixWorld(); c.updateProjectionMatrix();
  return c;
};
const depth = (c, x, y, z) => (new THREE.Vector3(x, y, z).project(c).z + 1) / 2;

describe('View through the forest onto the steered figure', () => {
  it('opens a circle around the figure, only in front of it', () => {
    const c = camera(), v = setPeek({ x: 10, y: 0, z: 5 }, c, 1000, 500, new THREE.Vector4());
    expect(v.x).toBeCloseTo(500); expect(v.y).toBeCloseTo(250);
    expect(v.z).toBeGreaterThan(20); expect(v.z).toBeLessThan(200);
    expect(v.w).toBeLessThan(depth(c, 10, 0, 5)); // the figure's own surroundings stay
    const dir = c.position.clone().sub(new THREE.Vector3(10, 0, 5)).normalize().multiplyScalar(PEEK.front * 2);
    expect(v.w).toBeGreaterThan(depth(c, 10 + dir.x, dir.y, 5 + dir.z)); // a tree in front of it opens
  });
  it('is off without a figure and when it is outside the picture', () => {
    expect(setPeek(null, camera(), 1000, 500, new THREE.Vector4(1, 1, 1, 1)).z).toBe(0);
    expect(setPeek({ x: 90, y: 0, z: 5 }, camera(), 1000, 500, new THREE.Vector4(1, 1, 1, 1)).z).toBe(0);
  });
  it('goes into the standard fragment shader', () => {
    const s = { uniforms: {}, fragmentShader: THREE.ShaderLib.standard.fragmentShader };
    injectPeek(s);
    expect(s.uniforms.uPeek).toBe(peekUniforms.uPeek);
    expect(s.fragmentShader).toContain('kPeekBayer(gl_FragCoord.xy)');
  });
});
