// node unpack.mjs in.glb out.glb   plain GLB without compression and quantisation (light.py calls it for packed masters)
import { NodeIO } from '@gltf-transform/core'; import { ALL_EXTENSIONS } from '@gltf-transform/extensions'; import { dequantize } from '@gltf-transform/functions'; import { MeshoptDecoder } from 'meshoptimizer';
await MeshoptDecoder.ready; const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const d = await io.read(process.argv[2]); await d.transform(dequantize()); for (const e of d.getRoot().listExtensionsUsed()) if (/meshopt/.test(e.extensionName)) e.dispose(); await io.write(process.argv[3], d);
