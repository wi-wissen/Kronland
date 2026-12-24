import {createRequire} from 'module';const r=createRequire('/home/user/Kronland/package.json');
const {NodeIO}=r('@gltf-transform/core');const {ALL_EXTENSIONS}=r('@gltf-transform/extensions');const {MeshoptDecoder}=r('meshoptimizer');
import fs from 'fs';await MeshoptDecoder.ready;const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.decoder':MeshoptDecoder});
const d='public/models/characters/';for(const f of fs.readdirSync(d).filter(f=>/^[^.]+(\.lod1)?\.glb$/.test(f))){const g=(await io.read(d+f)).getRoot();const a=g.listAnimations().map(a=>a.getName()+':'+Math.max(...a.listSamplers().map(s=>s.getInput().getMax([])[0])).toFixed(2));if(a.length)console.log(f,g.listSkins()[0]?.listJoints().length,a.join(' '))}
