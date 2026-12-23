// pack.mjs in.glb out.glb : meshopt + quantisation like the game files; prints counts and checks the result by decoding it again
import { createRequire } from 'module'; const req = createRequire((process.env.REPO||process.cwd())+'/package.json');
const { NodeIO } = req('@gltf-transform/core'), { ALL_EXTENSIONS } = req('@gltf-transform/extensions'), { meshopt, resample, prune, dedup } = req('@gltf-transform/functions');
const { MeshoptEncoder, MeshoptDecoder } = await import((process.env.REPO||process.cwd())+'/node_modules/meshoptimizer/index.js');
import fs from 'fs';
await MeshoptEncoder.ready; await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
const [a, b] = process.argv.slice(2), doc = await io.read(a);
await doc.transform(resample({ tolerance: 1e-4 }), dedup(), prune({ keepLeaves: true, keepAttributes: true }), meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 14, quantizeNormal: 10, quantizeTexcoord: 12 }));
await io.write(b, doc);
const d = await io.read(b), r = d.getRoot(), p = r.listMeshes()[0].listPrimitives()[0];
console.log(b, 'tris', p.getIndices().getCount() / 3, 'verts', p.getAttribute('POSITION').getCount(), 'bones', r.listSkins()[0].listJoints().length, 'clips', r.listAnimations().map((x) => x.getName()).join(' '), 'images', r.listTextures().map((t) => t.getSize().join('x') + ' ' + Math.round(t.getImage().length / 1024) + 'K').join(', '), 'MB', (fs.statSync(b).size / 1e6).toFixed(2));
