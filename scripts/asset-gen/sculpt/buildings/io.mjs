import { createRequire } from 'module'; const R = createRequire(process.cwd() + '/x.js');
export const ext = R('@gltf-transform/extensions'), fn = R('@gltf-transform/functions'), mo = R('meshoptimizer');
await mo.MeshoptDecoder.ready; await mo.MeshoptEncoder.ready;
const C = R('@gltf-transform/core');
export const io = new C.NodeIO().registerExtensions(ext.ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': mo.MeshoptDecoder, 'meshopt.encoder': mo.MeshoptEncoder });
