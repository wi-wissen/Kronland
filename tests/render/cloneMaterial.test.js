import { describe, expect, it } from 'vitest';
import * as THREE from 'three';
import { cloneMaterial, teamMaterial } from '../../src/render/models.js';

describe('Copy of a building material (placement preview, burning building)', () => {
  it('keeps the team colour instead of showing the magenta of the texture', () => {
    const team = teamMaterial(new THREE.MeshStandardMaterial(), 0), copy = cloneMaterial(team);
    expect(copy).not.toBe(team);
    const sh = { uniforms: {}, fragmentShader: '#include <common>\n#include <color_fragment>' };
    copy.onBeforeCompile(sh);
    expect(sh.uniforms.uTeam).toBeTruthy();
    expect(sh.fragmentShader).toContain('charMarker');
    expect(copy.customProgramCacheKey()).toBe(team.customProgramCacheKey());
  });
});
