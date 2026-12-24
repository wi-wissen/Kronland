// writes jobs for game scale, small and spots pictures; node spots.mjs <dir of the GLB files>
import fs from 'fs'; const S=process.env.BWORK, d=process.argv[2], B='/@fs'+d+'/', P='/public/models/buildings/', L=['archery','archery2'];
const it=(f,o={})=>({url:B+f+'.glb',w:4,d:3,tiles:1,...o}), h=(n)=>({url:P+n+'.glb',w:3,d:3,fill:.92});
const ok=(f)=>fs.existsSync(`${S}/out/${f}.glb`)&&fs.existsSync(`${S}/final/${f}.spots.json`); for(let i=L.length-1;i>=0;i--) if(!ok(L[i])) L.splice(i,1);
const sp=(f)=>JSON.parse(fs.readFileSync(`${S}/final/${f}.spots.json`));
fs.writeFileSync(S+'/jobs.json',JSON.stringify([
 {name:'game_scale',plain:1,az:40,el:54,ppt:110,gap:.5,items:L.map((f)=>it(f))},
 {name:'small',plain:1,az:40,el:54,ppt:27,gap:.5,items:[h('house'),it('archery'),h('house2'),...(ok("archery2")?[it("archery2")]:[]),h('house3')]},
 {name:'row',plain:1,az:40,el:54,ppt:75,gap:.3,items:[h('house'),it('archery'),h('house2'),...(ok("archery2")?[it("archery2")]:[]),h('house3')]},
 {name:'spots',plain:1,az:40,el:54,ppt:110,gap:.5,items:L.map((f)=>it(f,{spots:sp(f)}))},
 {name:'lods',plain:1,az:40,el:54,ppt:55,gap:.3,items:L.flatMap((f)=>[it(f),it(f+'.lod2')])}]));
