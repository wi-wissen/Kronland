// Check the baked figure animation against three.js: the game bakes the bone texture from the file with the
// animations (game model, older files: near model) and combines the geometry of every level with it via the
// bone names (mergeCharacterGeometry). The result must match three.js CPU skinning,
// which applies the same clips directly to the near model – then the figure looks exactly like before.

import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder as MD, MeshoptEncoder as ME } from 'meshoptimizer';
import { bakeGltfAnimations, HAUL, STRIDE, mergeCharacterGeometry, propClipNames, clipNamesFor } from '../../src/render/characters.js';

const DIR = new URL('../../public/models/characters/', import.meta.url);
const manifest = JSON.parse(readFileSync(new URL('manifest.json', DIR), 'utf8'));

/** Load GLB without textures (Node cannot decode images). */
async function loadGlb(file) {
  await Promise.all([MD.ready, ME.ready]);
  const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MD, 'meshopt.encoder': ME });
  const doc = await io.read(new URL(file, DIR).pathname);
  for (const m of doc.getRoot().listMaterials()) m.setBaseColorTexture(null).setNormalTexture(null).setMetallicRoughnessTexture(null).setEmissiveTexture(null).setOcclusionTexture(null);
  for (const t of doc.getRoot().listTextures()) t.dispose();
  const bin = await io.writeBinary(doc);
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  return loader.parseAsync(bin.buffer.slice(bin.byteOffset, bin.byteOffset + bin.byteLength), '');
}

/** Baked position of a vertex (as in the shader: sum of the weighted bone matrices). */
function bakedPosition(geo, bake, frame, i) {
  const tex = bake.texture.image, W = tex.width, d = tex.data;
  const v = new THREE.Vector3(), acc = new THREE.Vector3(), m = new THREE.Matrix4();
  for (let c = 0; c < 4; c++) {
    const w = geo.attributes.aBoneW.getComponent(i, c);
    if (!w) continue;
    m.fromArray(d, (frame * W + geo.attributes.aBoneIdx.getComponent(i, c) * 4) * 4);
    acc.addScaledVector(v.fromBufferAttribute(geo.attributes.position, i).applyMatrix4(m), w);
  }
  return acc;
}

describe('Figures: no bone blows up', () => {
  // A bone bound while shrunk (eyelids are hidden by scale) grows a thousandfold as soon as its clip shows it.
  for (const [model, def] of Object.entries(manifest.models)) {
    it(model, async () => {
      const game = def.lods ? await loadGlb(`${model}.lod1.glb`) : null;
      const anim = game?.animations.length ? game : await loadGlb(`${model}.glb`);
      const bake = bakeGltfAnimations(anim, clipNamesFor(manifest, model), 12, propClipNames(def.props, def.clips));
      const { data, width, height } = bake.texture.image, W = width / 4, m = new THREE.Matrix4();
      const size = (row, bone) => m.fromArray(data, (row * width + bone * 4) * 4).getMaxScaleOnAxis();
      const body = size(0, 0);
      const grown = new Set();
      for (let row = 0; row < height; row++) for (let b = 0; b < Math.min(W, bake.bones.length); b++) if (size(row, b) > body * 4) grown.add(bake.bones[b].name);
      expect([...grown]).toEqual([]);
      // whoever walks and runs has the brisk walk (mixed on loading), whoever carries also with a load; steps long enough
      // for the everyday pace, i.e. the legs keep up with the ground
      if (def.clips?.walk && def.clips?.run && model !== 'Horse') {
        for (const k of def.clips.carry ? [STRIDE, HAUL] : [STRIDE]) {
          expect(bake.clips[k]?.frames, k).toBe(bake.clips[def.clips.run].frames);
          expect(bake.clips[k].natural, k).toBeGreaterThan(0);
        }
      }
    });
  }
});

describe('Figures: baked animation = three.js skinning', () => {
  for (const model of Object.keys(manifest.models)) {
    it(model, async () => {
      const def = manifest.models[model];
      const near = await loadGlb(`${model}.glb`);
      const game = def.lods ? await loadGlb(`${model}.lod1.glb`) : null;
      const anim = [game, near].find((g) => g?.animations.length);
      expect(anim, 'file with animations').toBeTruthy();
      // animations are in the game model so that the near model only has to be loaded on demand
      if (game) { expect(anim).toBe(game); expect(near.animations).toHaveLength(0); }
      const fps = manifest.fps ?? 24;
      const bake = bakeGltfAnimations(anim, clipNamesFor(manifest, model), fps, propClipNames(def.props, def.clips));
      // body of the near model (first skinned mesh) – order as in mergeCharacterGeometry
      let body = null;
      near.scene.traverse((o) => { if (!body && o.isSkinnedMesh) body = o; });
      const geo = mergeCharacterGeometry(near.scene, bake, { include: [] }, [8, 4]);
      const mixer = new THREE.AnimationMixer(near.scene);
      const box = new THREE.Box3().setFromObject(near.scene);
      const height = box.max.y - box.min.y;
      let worst = 0;
      for (const name of ['idle', 'walk', 'run'].map((k) => def.clips?.[k]).filter((n) => bake.clips[n])) {
        const clip = anim.animations.find((c) => c.name === name);
        const action = mixer.clipAction(clip).play();
        for (const k of [0, 3, 7]) {
          if (k >= bake.clips[name].frames) continue;
          mixer.setTime(Math.min(clip.duration, k / fps));
          near.scene.updateMatrixWorld(true);
          const rootInv = near.scene.matrixWorld.clone().invert();
          const step = Math.max(1, Math.floor(body.geometry.attributes.position.count / 200));
          for (let i = 0; i < body.geometry.attributes.position.count; i += step) {
            const truth = body.getVertexPosition(i, new THREE.Vector3()).applyMatrix4(body.matrixWorld).applyMatrix4(rootInv);
            worst = Math.max(worst, truth.distanceTo(bakedPosition(geo, bake, bake.clips[name].start + k, i)));
          }
        }
        action.stop();
        mixer.uncacheAction(clip);
      }
      // at most 1 % of the figure height deviation (quantisation of the files)
      expect(worst / height).toBeLessThan(0.01);
    }, 60_000);
  }

  it('leaves out the own work piece where the building brings one, the tool stays', async () => {
    const def = manifest.models.Alchemist, anim = await loadGlb('Alchemist.lod1.glb');
    const bake = bakeGltfAnimations(anim, clipNamesFor(manifest, 'Alchemist'), 12, propClipNames(def.props, def.clips), def.clipHide);
    const include = Object.keys(def.props), geo = mergeCharacterGeometry(anim.scene, bake, { include }, [8, 4]);
    // corners per tool in the first frame of a clip: how far they reach from each other
    const size = (clip, part) => {
      const bone = bake.boneIndex.get('@prop:' + part), si = geo.attributes.aBoneIdx, box = new THREE.Box3();
      for (let i = 0; i < si.count; i++) if (si.getX(i) === bone) box.expandByPoint(bakedPosition(geo, bake, bake.clips[clip].start, i));
      return box.getSize(new THREE.Vector3()).length();
    };
    expect(size('hammer', 'Work')).toBeGreaterThan(0.1);
    expect(size('forge', 'Work')).toBeLessThan(1e-3);
    expect(size('forge', 'Spoon')).toBeCloseTo(size('hammer', 'Spoon'), 3);
  }, 60_000);

  for (const model of Object.keys(manifest.models).filter((m) => manifest.models[m].props)) it(`Tools: ${model}`, async () => {
    const def = manifest.models[model];
    const near = await loadGlb(`${model}.glb`);
    const game = def.lods ? await loadGlb(`${model}.lod1.glb`) : null;
    const anim = [game, near].find((g) => g?.animations.length);
    const fps = manifest.fps ?? 24;
    const bake = bakeGltfAnimations(anim, clipNamesFor(manifest, model), fps, propClipNames(def.props, def.clips));
    const include = Object.keys(def.props);
    const geo = mergeCharacterGeometry(near.scene, bake, { include }, [8, 4]);
    // position of each part in the merged geometry (same order as mergeCharacterGeometry)
    // (if not all parts are indexed, all are unrolled: vertex j of a part = index j)
    const meshes = [];
    // part name as there: animated node "Axe" with child mesh "Axe_1" counts as "Axe"
    const partName = (o) => (o.parent && include.includes(o.parent.name) && o.name.startsWith(o.parent.name) ? o.parent.name : o.name);
    near.scene.traverse((o) => { if (o.isMesh && (o.isSkinnedMesh || include.includes(partName(o)))) meshes.push(o); });
    const flat = !meshes.every((o) => o.geometry.index);
    const parts = [];
    let off = 0;
    for (const o of meshes) {
      const g = o.geometry;
      parts.push([o, off, flat && g.index ? (j) => g.index.getX(j) : (j) => j, flat && g.index ? g.index.count : g.attributes.position.count]);
      off += flat && g.index ? g.index.count : g.attributes.position.count;
    }
    expect(off).toBe(geo.attributes.position.count);
    const height = new THREE.Box3().setFromObject(near.scene).getSize(new THREE.Vector3()).y;
    const mixer = new THREE.AnimationMixer(near.scene);
    // per tool the first clip in which it is visible
    for (const [part, keys] of Object.entries(def.props)) {
      const name = def.clips[keys.find((k) => def.clips[k] && bake.clips[def.clips[k]])];
      if (!name) continue;
      const clip = anim.animations.find((c) => c.name === name);
      const action = mixer.clipAction(clip).play();
      const [mesh, start, src, count] = parts.find(([o]) => partName(o) === part);
      let worst = 0;
      for (const k of [0, 4, 9]) {
        mixer.setTime(Math.min(clip.duration, k / fps));
        near.scene.updateMatrixWorld(true);
        const rootInv = near.scene.matrixWorld.clone().invert();
        for (let i = 0; i < count; i += 3) {
          const truth = new THREE.Vector3().fromBufferAttribute(mesh.geometry.attributes.position, src(i)).applyMatrix4(mesh.matrixWorld).applyMatrix4(rootInv);
          worst = Math.max(worst, truth.distanceTo(bakedPosition(geo, bake, bake.clips[name].start + k, start + i)));
        }
      }
      action.stop();
      mixer.uncacheAction(clip);
      expect(worst / height, part).toBeLessThan(0.01);
      // game model: the same tool at the same place (middle of its extent; own, coarser mesh)
      if (game) {
        const gGeo = mergeCharacterGeometry(game.scene, bake, { include }, [8, 4]);
        // Middle of the extent: the centre of area moves with every edge the far shaft has fewer
        const middle = (g, from, n, frame) => {
          const box = new THREE.Box3(), idx = g.index;
          for (let t = 0; t < (idx ? idx.count : g.attributes.position.count); t++) {
            const i = idx ? idx.getX(t) : t;
            if (i >= from && i < from + n) box.expandByPoint(bakedPosition(g, bake, frame, i));
          }
          return box.getCenter(new THREE.Vector3());
        };
        const gm = [];
        game.scene.traverse((o) => { if (o.isMesh && (o.isSkinnedMesh || include.includes(partName(o)))) gm.push(o); });
        const gFlat = !gm.every((o) => o.geometry.index);
        let gOff = 0, gStart = -1, gCount = 0;
        for (const o of gm) {
          const n = gFlat && o.geometry.index ? o.geometry.index.count : o.geometry.attributes.position.count;
          if (partName(o) === part) { gStart = gOff; gCount = n; }
          gOff += n;
        }
        const frame = bake.clips[name].start + 4;
        const d = middle(gGeo, gStart, gCount, frame).distanceTo(middle(geo, start, count, frame));
        // 3 %: a sheaf with fewer ears in the distance has its centre a little elsewhere, a misplaced tool is far beyond
        expect(d / height, `${part} in game model`).toBeLessThan(0.03);
      }
    }
  }, 60_000);
});
