import {NodeIO} from '@gltf-transform/core';import {ALL_EXTENSIONS} from '@gltf-transform/extensions';import sharp from 'sharp';import {prune,textureCompress} from '@gltf-transform/functions';import {MeshoptDecoder} from 'meshoptimizer';
await MeshoptDecoder.ready;const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.decoder':MeshoptDecoder});
const C='public/models/characters/',R='review/sculpt/',P=R+'page/models/';
for(const [a,b,strip,webp] of [[C+'Nelia.glb','nelia-old'],[C+'Nelia.lod1.glb','nelia-old-clips',1],[C+'Smith.glb','smith-old'],[C+'Smith.lod1.glb','smith-old-clips',1],[R+'NeliaPlus.glb','nelia-plus'],[R+'SmithPlus.glb','smith-plus'],[R+'SmithFresh.glb','smith-fresh'],[R+'SmithThree.glb','smith-three',0,1],[R+'OrrinPlus.glb','orrin-plus'],[C+'Orrin.glb','orrin-old'],[C+'Orrin.lod1.glb','orrin-old-clips',1]]){
 const d=await io.read(a);d.getRoot().listExtensionsUsed().filter(e=>/meshopt/.test(e.extensionName)).forEach(e=>e.dispose());
 if(strip){d.getRoot().listMeshes().forEach(m=>m.dispose());d.getRoot().listMaterials().forEach(m=>m.dispose());d.getRoot().listTextures().forEach(t=>t.dispose());d.getRoot().listSkins().forEach(t=>t.dispose());await d.transform(prune({keepLeaves:true}));}
 if(webp)await d.transform(textureCompress({encoder:sharp,targetFormat:'webp',quality:88}));
 await io.write(P+b+'.glb',d);}
