// Renders the inventory icons and the pack image from the finished models.
import fs from 'fs';import path from 'path';import {open,write} from './serve.mjs';
const root=path.resolve(import.meta.dirname,'..');const {p,close}=await open();
const guns=['glock17','deagle','mp5','ak47','m4a1','r870','awm','m249','rpg7'];
const geo=id=>({geo:`/RP/models/entity/guns/${id}.geo.json`,tex:`/RP/textures/guns/entity/${id}.png`});
// supersampled render -> clean small icon
const small=(url,n)=>p.evaluate(async([url,n])=>{const m=new Image();m.src=url;await m.decode();let w=m.width,src=m;while(w>n){w=Math.max(n,w/2);const c=document.createElement('canvas');c.width=c.height=w;const x=c.getContext('2d');x.imageSmoothingQuality='high';x.filter=w===n?'brightness(1.18) contrast(1.06)':'none';x.drawImage(src,0,0,w,w);src=c}return src.toDataURL()},[url,n]);
const hide=id=>id==='r870'?'flash|arm|glow|mag':'flash|arm|glow';
for(const id of guns)write(`${root}/RP/textures/guns/items/${id}.png`,await small(await p.evaluate(o=>{o.hide=new RegExp(o.hide);return icon(o)},{...geo(id),size:64,ss:8,hide:hide(id),yaw:78,roll:-36,pitch:14}),64));
for(const f of fs.readdirSync(`${root}/tools/.cache`).filter(f=>f.endsWith('.geo.json'))){const id=f.replace('.geo.json','');
 write(`${root}/RP/textures/guns/items/${id}.png`,await small(await p.evaluate(o=>icon(o),{geo:`/tools/.cache/${id}.geo.json`,tex:`/tools/.cache/${id}.png`,size:64,ss:8,yaw:35,roll:id==='ammo_rpg'?-40:0,pitch:24}),64))}
// pack image: three guns on a dark plate
const art=[];for(const [id,y,s] of [['m4a1',10,1],['ak47',88,1],['rpg7',160,1]])art.push({url:await p.evaluate(o=>{o.hide=new RegExp(o.hide);return icon(o)},{...geo(id),size:232,ss:4,hide:hide(id),yaw:80,roll:0,pitch:10}),y,s});
const png=await p.evaluate(async art=>{const c=document.createElement('canvas');c.width=c.height=256;const x=c.getContext('2d');
 const g=x.createRadialGradient(128,110,20,128,128,190);g.addColorStop(0,'#59636b');g.addColorStop(1,'#15191d');x.fillStyle=g;x.fillRect(0,0,256,256);
 for(let i=0;i<256;i+=8){x.fillStyle=`rgba(255,255,255,${i%16?0.012:0.03})`;x.fillRect(0,i,256,8)}
 for(const a of art){const m=new Image();m.src=a.url;await m.decode();x.shadowColor='rgba(0,0,0,.65)';x.shadowBlur=9;x.shadowOffsetY=5;x.imageSmoothingQuality='high';x.drawImage(m,12,a.y-72,232,232)}
 x.shadowColor='transparent';x.strokeStyle='#e0a63a';x.lineWidth=6;x.strokeRect(3,3,250,250);return c.toDataURL()},art);
for(const k of ['RP','BP'])write(`${root}/${k}/pack_icon.png`,png);
await close();console.log('icons done');
