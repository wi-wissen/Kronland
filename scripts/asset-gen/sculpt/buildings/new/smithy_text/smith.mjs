// REPO cwd; node smith.mjs jobs.json: [{building,spots(json file or list),grey,W,H,cols,cams:[...],out,video:{sec,fps,cam}}]
import fs from 'fs'; import { createRequire } from 'module';
const S=process.env.BWORK; const R=createRequire(process.cwd()+'/x.js'); const {chromium}=R('@playwright/test'); const {createServer}=await import(process.cwd()+'/node_modules/vite/dist/node/index.js');
const jobs=JSON.parse(fs.readFileSync(process.argv[2]));
const s=await createServer({root:process.cwd(),configFile:false,cacheDir:S+'/vc'+process.pid,server:{port:4800+Math.floor(Math.random()*150),fs:{strict:false},watch:null,hmr:false},logLevel:'error',optimizeDeps:{include:['three'],entries:[]},plugins:[{name:'pg',configureServer(sv){sv.middlewares.use(async(q,r,n)=>{if(!q.url.startsWith('/sheetpage'))return n();r.setHeader('content-type','text/html');r.end(await sv.transformIndexHtml('/sheetpage.html',fs.readFileSync(S+'/smith_sheet.html','utf8')));});}}]});
await s.listen(); const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']}); const p=await b.newPage({viewport:{width:2400,height:1200}}); p.on('pageerror',e=>console.log(String(e)));
await p.goto(s.resolvedUrls.local[0]+'sheetpage'); await p.waitForFunction(()=>window.shot,null,{timeout:40000});
const SM='/@fs'+process.env.SMITH, only=process.argv[3];
for(const j of jobs){ if(only&&!j.out.includes(only)) continue; const sp=(typeof j.spots==='string'?JSON.parse(fs.readFileSync(S+'/'+j.spots)):j.spots).filter((q,i)=>(!j.clip||q.clip===j.clip)&&(j.only==null||j.only===i)).map((q,i)=>({...q,off:(j.off||0)*i}));
  await p.evaluate(a=>window.show(...a),[j.building?'/@fs'+S+'/'+j.building:null,sp,SM,!!j.grey,!!j.own]);
  if(j.video){ const d=S+'/view/frames'; fs.rmSync(d,{recursive:true,force:true}); fs.mkdirSync(d,{recursive:true}); const n=Math.round(j.video.sec*j.video.fps); for(let i=0;i<n;i++){ await p.evaluate(a=>window.shot(...a),[j.W,j.H,1,[{...j.video.cam,t:i/j.video.fps}]]); await p.locator('canvas').screenshot({path:`${d}/${String(i).padStart(4,'0')}.png`}); } }
  else { await p.evaluate(a=>window.shot(...a),[j.W,j.H,j.cols||1,j.cams]); await p.locator('canvas').screenshot({path:S+'/'+j.out}); } console.log(j.out); }
await b.close(); await s.close(); process.exit(0);
