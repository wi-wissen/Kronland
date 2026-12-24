// writes jobs for game scale, small and spots pictures; node spots.mjs <dir of the GLB files>
import fs from 'fs'; const S=process.env.BWORK, d=process.argv[2], B='/@fs'+d+'/', P='/public/models/buildings/', L=['farm','farm2','farm3'];
const it=(f,o={})=>({url:B+f+'.glb',w:4,d:3,tiles:1,...o}), h=(n)=>({url:P+n+'.glb',w:3,d:3,fill:.92});
const sp=(f)=>JSON.parse(fs.readFileSync(`${S}/final/${f}.spots.json`));
fs.writeFileSync(S+'/jobs.json',JSON.stringify([
 {name:'game_scale',plain:1,az:40,el:54,ppt:110,gap:.5,items:L.map((f)=>it(f))},
 {name:'small',plain:1,az:40,el:54,ppt:27,gap:.5,items:[h('house'),it('farm'),h('house2'),it('farm2'),h('house3'),it('farm3')]},
 {name:'row',plain:1,az:40,el:54,ppt:75,gap:.3,items:[h('house'),it('farm'),h('house2'),it('farm2'),h('house3'),it('farm3')]},
 {name:'spots',plain:1,az:40,el:54,ppt:110,gap:.5,items:L.map((f)=>it(f,{spots:sp(f)}))},
 {name:'lods',plain:1,az:40,el:54,ppt:55,gap:.3,items:L.flatMap((f)=>[it(f),it(f+'.lod2')])},
 {name:'turned',plain:1,az:40,el:54,ppt:70,gap:.5,items:[it('farm2',{turn:.75}),it('farm3',{turn:.65}),it('farm3',{turn:1.2})]}]));
