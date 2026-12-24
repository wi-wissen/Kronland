// Strike clips of the melee fighters: the moment of the blow per figure, written into the manifest (`shots`, `release`).
// The game plays one clip cycle per strike and puts this moment on the hit (syncShot in src/render/characters.js).
// The blow is where the weapon reaches farthest forward for the first time (without a weapon of its own: the right hand).
//   node scripts/asset-gen/strikes.mjs            # all models with a strike clip and no measured shot
//   node scripts/asset-gen/strikes.mjs Swordsman …
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import * as THREE from 'three';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';

const DIR = fileURLToPath(new URL('../../public/models/characters/', import.meta.url));
const FPS = 40;

/** Scene graph of a document as three.js objects. @returns {Map<any, THREE.Object3D>} */
function graph(nodes) {
  const o = new Map(nodes.map((n) => [n, new THREE.Object3D()])), root = new THREE.Object3D();
  for (const n of nodes) {
    const k = o.get(n);
    k.position.fromArray(n.getTranslation()); k.quaternion.fromArray(n.getRotation()); k.scale.fromArray(n.getScale());
    for (const c of n.listChildren()) k.add(o.get(c));
  }
  for (const k of o.values()) if (!k.parent) root.add(k);
  return { o, root };
}

/** Vertices that hang on one bone, in its own space. */
function pointsOf(nodes, bone) {
  const out = [];
  for (const n of nodes) {
    const skin = n.getSkin();
    const at = skin && n.getMesh() ? skin.listJoints().indexOf(bone) : -1;
    if (at < 0) continue;
    const inv = new THREE.Matrix4().fromArray(skin.getInverseBindMatrices().getElement(at, []));
    for (const p of n.getMesh().listPrimitives()) {
      const P = p.getAttribute('POSITION'), J = p.getAttribute('JOINTS_0'), W = p.getAttribute('WEIGHTS_0');
      for (let i = 0; i < P.getCount(); i++) {
        const w = W.getElement(i, []);
        if (J.getElement(i, []).some((j, k) => j === at && w[k] > 0.5)) out.push(new THREE.Vector3().fromArray(P.getElement(i, [])).applyMatrix4(inv));
      }
    }
  }
  return out;
}

/** Share of the clip (0…1) at which the blow lands. @param {any} doc glTF document @param {string} anim @param {string[]} tools */
export function measureStrike(doc, anim, tools) {
  const nodes = doc.getRoot().listNodes(), clip = doc.getRoot().listAnimations().find((a) => a.getName() === anim);
  const bone = nodes.find((n) => tools.includes(n.getName())) ?? nodes.find((n) => /^stick$|RightHand$/i.test(n.getName()));
  if (!clip || !bone) return null;
  const { o, root } = graph(nodes), pts = pointsOf(nodes, bone), v = new THREE.Vector3();
  let end = 0;
  const tracks = clip.listChannels().map((c) => {
    const s = c.getSampler(), out = s.getOutput(), n = out.getElementSize(), vals = [];
    for (let i = 0; i < out.getCount(); i++) vals.push(...out.getElement(i, []).slice(0, n));
    const times = [...s.getInput().getArray()], kind = c.getTargetPath();
    end = Math.max(end, times[times.length - 1]);
    const Track = kind === 'rotation' ? THREE.QuaternionKeyframeTrack : THREE.VectorKeyframeTrack;
    return { k: o.get(c.getTargetNode()), kind, at: new Track('n.p', times, vals).createInterpolant() };
  });
  const reach = [];
  for (let i = 0; i < Math.round(end * FPS); i++) {
    for (const t of tracks) {
      const q = t.at.evaluate(i / FPS);
      if (t.kind === 'rotation') t.k.quaternion.fromArray(q).normalize();
      else if (t.kind === 'translation') t.k.position.fromArray(q);
      else t.k.scale.fromArray(q);
    }
    root.updateMatrixWorld(true);
    const m = o.get(bone).matrixWorld;
    reach.push(Math.max(...(pts.length ? pts : [new THREE.Vector3()]).map((p) => v.copy(p).applyMatrix4(m).z)));
  }
  const lo = Math.min(...reach), hi = Math.max(...reach);
  return { release: +(reach.findIndex((z) => z > hi - (hi - lo) * 0.04) / reach.length).toFixed(3), reach: hi - lo };
}

/** Models with a strike clip: model → animations. */
export function strikeClips(manifest) {
  const out = new Map();
  for (const [k, d] of Object.entries(manifest.models)) {
    const list = ['attack', 'rideAttack'].filter((c) => d.clips?.[c]).map((c) => d.clips[c]);
    if (list.length && !d.shots?.attack?.yaw && !d.props?.Bow && !d.props?.Crossbow) out.set(k, list);
  }
  return out;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  await MeshoptDecoder.ready;
  const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
  const file = path.join(DIR, 'manifest.json'), manifest = JSON.parse(fs.readFileSync(file, 'utf8')), only = process.argv.slice(2);
  for (const [m, anims] of strikeClips(manifest)) {
    if (only.length && !only.includes(m)) continue;
    const doc = await io.read(path.join(DIR, `${m}.lod1.glb`)), tools = Object.keys(manifest.models[m].props ?? {}).filter((t) => t !== 'Shield');
    for (const a of anims) {
      const s = measureStrike(doc, a, tools);
      if (!s) { console.log(`${m}: no strike in ${a}`); continue; }
      (manifest.models[m].shots ??= {})[a] = { release: s.release };
      console.log(`${m}: ${a} blow at ${s.release}, reach ${s.reach.toFixed(2)}`);
    }
  }
  fs.writeFileSync(file, JSON.stringify(manifest, null, 2) + '\n');
}
