// tiny static server + headless Chromium used by render_icons.mjs / preview.mjs
import http from 'http';import fs from 'fs';import path from 'path';import {createRequire} from 'module';
const root=path.resolve(import.meta.dirname,'..');const require=createRequire('/');
const THREE_DIR=process.env.THREE_DIR;const REF=process.env.REF_DIR||'';
const T={'.js':'text/javascript','.html':'text/html','.png':'image/png','.json':'application/json'};
export async function open(){
 const srv=http.createServer((q,r)=>{const u=decodeURIComponent(q.url.split('?')[0]);let f=u.startsWith('/three.')?path.join(THREE_DIR,u):u.startsWith('/ref/')?path.join(REF,u.slice(5)):path.join(root,u);
  fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);r.end();return}r.writeHead(200,{'content-type':T[path.extname(f)]||'text/plain'});r.end(d)})}).listen(0,'127.0.0.1');
 await new Promise(r=>srv.on('listening',r));const base=`http://127.0.0.1:${srv.address().port}`;
 const {chromium}=require('playwright');const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});const p=await b.newPage({viewport:{width:1300,height:700}});
 p.on('pageerror',e=>console.error('PAGE',e.message));p.on('console',m=>{if(m.type()=='error')console.error('CONSOLE',m.text(),m.location().url)});
 await p.goto(base+'/tools/viewer.html');await p.waitForFunction('window.ready===true');
 return{p,close:async()=>{await b.close();srv.close()}}}
export const write=(f,url)=>{fs.mkdirSync(path.dirname(f),{recursive:true});fs.writeFileSync(f,Buffer.from(url.split(',')[1],'base64'))};
