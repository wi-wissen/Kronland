import { describe, it, expect } from 'vitest';
import * as THREE from 'three';
import { FINISH_MOODS, finishParts, markMaterial, THIN } from '../../src/render/finish.js';
import { QUALITY_PRESETS } from '../../src/render/quality.js';
import { MOODS } from '../../src/render/environment.js';
import { LAMPS } from '../../src/render/snow.js';

describe('finish of the picture', () => {
  it('is off on the low level, whatever the address says', () => {
    expect(finishParts(QUALITY_PRESETS.low, null)).toBe(null);
    expect(finishParts(QUALITY_PRESETS.low, 'shade,glow,tone')).toBe(null);
  });
  it('draws all parts on medium and high; the address switches parts off', () => {
    expect(finishParts(QUALITY_PRESETS.medium, null)).toEqual({ shade: 0.5, glow: 1, tone: 1 });
    expect(finishParts(QUALITY_PRESETS.high, 'glow')).toEqual({ shade: 0, glow: 1, tone: 0 });
    expect(finishParts(QUALITY_PRESETS.high, '0')).toBe(null);
  });
  it('has a mood for every weather', () => {
    for (const k of Object.keys(MOODS)) { expect(FINISH_MOODS[k]).toBeTruthy(); expect(LAMPS[k]).toBeGreaterThan(0); }
  });
  it('smoke and markers cover the shade, fire too, without changing the colours', () => {
    const smoke = new THREE.MeshBasicMaterial({ transparent: true });
    expect(markMaterial(smoke)).toBe(true);
    expect([smoke.blendSrc, smoke.blendDst]).toEqual([THREE.SrcAlphaFactor, THREE.OneMinusSrcAlphaFactor]);
    expect([smoke.blendSrcAlpha, smoke.blendDstAlpha]).toEqual([THREE.ZeroFactor, THREE.OneMinusSrcAlphaFactor]);
    const fire = new THREE.MeshBasicMaterial({ transparent: true, blending: THREE.AdditiveBlending });
    expect(markMaterial(fire)).toBe(true);
    expect([fire.blendSrc, fire.blendDst, fire.blendSrcAlpha]).toEqual([THREE.SrcAlphaFactor, THREE.OneFactor, THREE.ZeroFactor]);
    expect(markMaterial(smoke)).toBe(false); // once
  });
  it('thin things count half, solid ones stay untouched', () => {
    const grass = new THREE.MeshStandardMaterial();
    grass.userData.thin = true;
    expect(markMaterial(grass)).toBe(true);
    expect([grass.blendSrc, grass.blendDst, grass.blendAlpha]).toEqual([THREE.OneFactor, THREE.ZeroFactor, THIN]);
    const wall = new THREE.MeshStandardMaterial();
    expect(markMaterial(wall)).toBe(false);
    expect(wall.blending).toBe(THREE.NormalBlending);
  });
});
