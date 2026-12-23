// node sizes.mjs files...   triangles, corners, bones, KB, texture bytes
import {NodeIO} from '@gltf-transform/core';import {ALL_EXTENSIONS} from '@gltf-transform/extensions';import {MeshoptDecoder} from 'meshoptimizer';import fs from 'fs';
await MeshoptDecoder.ready;const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.decoder':MeshoptDecoder});
for(const f of process.argv.slice(2)){const r=(await io.read(f)).getRoot();let t=0,v=0;for(const m of r.listMeshes())for(const p of m.listPrimitives()){t+=p.getIndices().getCount()/3;v+=p.getAttribute('POSITION').getCount()}
console.log(JSON.stringify({f:f.split('/').slice(-1)[0],t,v,b:r.listSkins()[0]?.listJoints().length,bytes:fs.statSync(f).size,tex:r.listTextures().map(x=>[x.getMimeType().slice(6),x.getSize()?.join('x'),x.getImage().byteLength]),clips:r.listAnimations().map(a=>a.getName()).join(' ')}))}
