// Flags of the real building models: the far model (one piece) flies the same cloth as the near one, and in the usual wind no
// flag cuts into its house.
import { beforeAll, describe, expect, it } from 'vitest';
import { readFileSync, readdirSync } from 'node:fs';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { flyingNode, prepareFarFlags, prepareWaves } from '../../src/render/wave.js';
import { USUAL_WIND } from '../../src/render/wind.js';

const DIR = 'public/models/buildings/', wind = Math.atan2(USUAL_WIND.z, USUAL_WIND.x);
const names = readdirSync(DIR).filter((n) => /^[a-z0-9_]+\.lod2\.glb$/.test(n)).map((n) => n.slice(0, -9)).filter((n) => /"flag|"banner/.test(readFileSync(`${DIR}${n}.glb`).toString('latin1')));
/** Its banner hangs down from a bar: it neither turns near nor far. */
const HANGING = new Set(['bandit_camp']);
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
/** @param {string} file */
const load = async (file) => {
  const b = readFileSync(DIR + file), g = await loader.parseAsync(b.buffer.slice(b.byteOffset, b.byteOffset + b.length), '');
  g.scene.updateMatrixWorld(true);
  return g.scene;
};
const flagsOf = (root) => { const out = []; root.traverse((n) => { if (n.userData.wave && flyingNode(n)) out.push(n); }); return out; };

describe('flags of the building models', () => {
  beforeAll(async () => {
    globalThis.self ??= /** @type {any} */ (globalThis);
    globalThis.createImageBitmap ??= /** @type {any} */ (async () => ({ width: 1, height: 1, close() {} }));
    await MeshoptDecoder.ready;
  });

  it('far models: the whole cloth is found, from the pole to its end, and nothing else', async () => {
    expect(names.length).toBeGreaterThan(40);
    for (const n of names) {
      const near = await load(`${n}.glb`), far = await load(`${n}.lod2.glb`);
      if (HANGING.has(n)) { expect(flagsOf(near)).toEqual([]); expect(prepareFarFlags(near, far)).toBe(0); continue; }
      prepareWaves(near);
      const found = prepareFarFlags(near, far), v = new THREE.Vector3(), flag = flagsOf(near)[0], at = new THREE.Vector3().setFromMatrixPosition(flag.matrixWorld);
      expect(found, n).toBeGreaterThan(10);
      let tip = 0, all = 0;
      far.traverse((m) => {
        const a = m.geometry?.attributes.aWave, fly = m.geometry?.attributes.aFly;
        if (!a) return;
        for (let i = 0; i < a.count; i++) {
          if (!(fly.getX(i) > 0)) { expect(a.getW(i)).toBe(0); continue; }
          all++; tip = Math.max(tip, a.getW(i));
          v.fromBufferAttribute(m.geometry.attributes.position, i).applyMatrix4(m.matrixWorld).sub(at);
          expect(Math.hypot(v.x, v.z), n).toBeLessThan(0.55);
        }
      });
      expect(all).toBe(found); expect(tip, n).toBeGreaterThan(0.95);
    }
  }, 60_000);

  it('in the usual wind no flag cuts into roof, tower or wall, also while it searches to and fro', async () => {
    for (const n of names) {
      const near = await load(`${n}.glb`), flags = flagsOf(near), solid = [];
      near.traverse((m) => {
        if (!m.isMesh) return;
        for (let p = m; p; p = p.parent) if (flags.includes(p) || p.userData.turn) return;
        m.material = new THREE.MeshBasicMaterial({ side: THREE.DoubleSide }); solid.push(m);
      });
      for (const flag of flags) {
        const o = new THREE.Vector3().setFromMatrixPosition(flag.matrixWorld), own = new THREE.Vector3().copy(flag.userData.wave.dir).transformDirection(flag.matrixWorld);
        const box = new THREE.Box3().setFromObject(flag), len = 0.38, v = new THREE.Vector3();
        /** Heights at which something solid stands in the way of the cloth, beyond the pole and its rings. */
        const blocked = (angle) => {
          v.set(Math.cos(angle), 0, Math.sin(angle));
          let k = 0;
          for (let i = 0; i <= 6; i++) {
            const from = new THREE.Vector3(o.x, box.min.y + ((box.max.y - box.min.y) * i) / 6, o.z).addScaledVector(v, len * 0.3);
            if (new THREE.Raycaster(from, v, 0, len * 0.7).intersectObjects(solid, false).length) k++;
          }
          return k;
        };
        // archery and chapel: the lower edge brushes the knob on the ridge in every direction, as the model was built
        const before = blocked(Math.atan2(own.z, own.x)), least = /^(archery|chapel$)/.test(n) ? 3 : 0;
        for (const turn of [-0.3, 0, 0.3]) expect(blocked(wind + turn), `${n} ${turn}, before ${before}`).toBeLessThanOrEqual(least);
      }
    }
  }, 60_000);
});
