// REPO cwd; node row.mjs jobs.json
import fs from 'fs'; import { createRequire } from 'module';
const S=process.env.BWORK; const R=createRequire(process.cwd()+'/x.js'); const {chromium}=R('@playwright/test'); const {createServer}=await import(process.cwd()+'/node_modules/vite/dist/node/index.js');
const jobs=JSON.parse(fs.readFileSync(process.argv[2]));
const s=await createServer({root:process.cwd(),configFile:false,cacheDir:S+'/vc'+process.pid,server:{port:4800+Math.floor(Math.random()*150),fs:{strict:false},watch:null,hmr:false},logLevel:'error',optimizeDeps:{include:['three'],entries:[]},plugins:[{name:'pg',configureServer(sv){sv.middlewares.use(async(q,r,n)=>{if(!q.url.startsWith('/sheetpage'))return n();r.setHeader('content-type','text/html');r.end(await sv.transformIndexHtml('/sheetpage.html',fs.readFileSync(S+'/row_sheet.html','utf8')));});}}]});
await s.listen(); const b=await chromium.launch({executablePath:process.env.PW_CHROMIUM,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']}); const p=await b.newPage({viewport:{width:2400,height:1200}}); p.on('pageerror',e=>console.log(String(e)));
await p.goto(s.resolvedUrls.local[0]+'sheetpage'); await p.waitForFunction(()=>window.row,null,{timeout:40000});
const info=fs.existsSync(S+'/info.json')?JSON.parse(fs.readFileSync(S+'/info.json')):{};
for(const j of jobs){ if(j.plain) for(const i of j.items) i.plain=true; info[j.name]=await p.evaluate(j=>window.row(j.items,j.az,j.el,j.ppt,j.gap??.8),j); await p.locator('canvas').screenshot({path:`${S}/out/${j.name}.png`}); }
fs.writeFileSync(S+'/info.json',JSON.stringify(info,null,1)); await b.close(); await s.close(); process.exit(0);
