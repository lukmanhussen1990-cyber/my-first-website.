// Runs the real scripts against a small stand-in for @minecraft/server: node test/simulate.mjs
// It checks the logic (magazines, reloads, damage, block breaking, rockets). It is not the game itself.
import fs from 'fs';import os from 'os';import path from 'path';import {pathToFileURL} from 'url';
const here=import.meta.dirname,src=path.resolve(here,'../../BP/scripts'),tmp=fs.mkdtempSync(path.join(os.tmpdir(),'guns-'));
fs.writeFileSync(path.join(tmp,'package.json'),'{"type":"module"}');fs.copyFileSync(path.join(here,'mock-server.js'),path.join(tmp,'mock.js'));
for(const f of fs.readdirSync(src))fs.writeFileSync(path.join(tmp,f),fs.readFileSync(path.join(src,f),'utf8').replace('"@minecraft/server"','"./mock.js"'));
const load=f=>import(pathToFileURL(path.join(tmp,f)));const M=await load('mock.js');
const {world,log,blocks,K,step,emit,Player,Entity,entities,system}=M;console.warn=(...a)=>log.warn.push(a.join(' '));
await load('main.js');const {GUNS}=await load('guns.js');let failed=0;
const p=new Player('p1',{x:.5,y:64,z:.5});entities.push(p);emit('playerSpawn',{player:p,initialSpawn:true});
const run=n=>{for(let i=0;i<n;i++)step()};
const reset=()=>{blocks.clear();entities.length=1;for(const k of['particles','sounds'])log[k]={};log.broken=0;log.explosions=[];p.dir={x:0,y:0,z:1};p.isSneaking=false};
const wall=(id,z0,n=1,r=3)=>{for(let z=z0;z<z0+n;z++)for(let x=-r;x<=r;x++)for(let y=62;y<=68;y++)blocks.set(K(x,y,z),'minecraft:'+id)};
const hold=g=>{p.held={typeId:'guns:'+g};run(10)};const start=()=>emit('itemStartUse',{source:p,itemStack:p.held});const stop=()=>emit('itemStopUse',{source:p});
const tap=(g)=>{start();run(1);stop();run(GUNS['guns:'+g].interval)};
// shots needed per block (each gun aims down sights at one block, wall of depth 1)
const rows=[];for(const id in GUNS){const g=id.slice(5);if(GUNS[id].blast)continue;const row={gun:g};for(const b of['glass','dirt','oak_planks','stone','deepslate','iron_block','obsidian']){reset();hold('');run(2);blocks.set(K(0,65,6),'minecraft:'+b);blocks.set(K(-1,65,6),'minecraft:bedrock');p.location={x:.5,y:64,z:.5};p.isSneaking=true;p.gm='Creative';hold(g);
  let n=0;while(blocks.has(K(0,65,6))&&n<60){const bar=log.bar;tap(g);if(!/RELOAD/.test(log.bar))n++;}row[b]=n>=60?'-':n}rows.push(row)}
console.table(rows);p.gm='Survival';
const T=(n,c,x='')=>{if(!c)failed++;console.log(c?'PASS':'FAIL',n,x)};
// auto fire + magazine + reload
reset();const add=(id,n)=>p.inv.setItem(0,{typeId:id,amount:n});for(let i=0;i<36;i++)p.inv.setItem(i,undefined);add('guns:ammo_762',64);hold('ak47');const m0=log.bar;start();run(60);const mid=log.bar;stop();run(1);T('AK full auto empties 30 rounds in 3 s',(log.sounds['guns.shot.ak47']||0)===30,`${log.sounds['guns.shot.ak47']} shots; ${m0.replace(/§./g,'')} -> ${mid.replace(/§./g,'')}`);
run(100);T('auto reload takes ammo from the inventory',/30\/34/.test(log.bar.replace(/§./g,'')),log.bar.replace(/§./g,''));
start();run(2);stop();run(20);const q=log.sounds['guns.shot.ak47'];run(20);T('stops on release',log.sounds['guns.shot.ak47']===q,q);
// switching keeps magazine
const ak=p.held;hold('glock17');p.held=ak;run(3);T('magazine survives a weapon swap',/2[89]\/34/.test(log.bar.replace(/§./g,'')),log.bar.replace(/§./g,''));
// mob kill times
for(const[g,hp] of[['glock17',20],['ak47',20],['r870',20],['awm',20],['mp5',20]]){reset();p.gm='Creative';p.isSneaking=true;hold('');hold(g);const z=new Entity('z'+g,'minecraft:zombie',{x:.5,y:64,z:12.5},hp);entities.push(z);let t=0;while(z.isValid&&t<200){if(GUNS['guns:'+g].auto){if(t==0)start()}else if(t%GUNS['guns:'+g].interval==0)start(),stop();step();t++}stop();run(12);console.log('  zombie 20hp vs',g,z.isValid?'ALIVE':`dead in ${t} ticks`)}
// target behind a wall
reset();p.isSneaking=true;hold('');hold('awm');wall('oak_planks',5);const z=new Entity('zz','minecraft:zombie',{x:.5,y:64,z:12.5},20);entities.push(z);tap('awm');T('AWM shoots through planks and hits the mob behind',!z.isValid||z.health.currentValue<20,z.health.currentValue);
reset();hold('');hold('glock17');wall('stone',5);const y=new Entity('yy','minecraft:zombie',{x:.5,y:64,z:12.5},20);entities.push(y);tap('glock17');T('one pistol shot does not go through stone',y.health.currentValue===20&&!log.broken);
// mob in front shields wall
reset();hold('');hold('ak47');wall('dirt',8);const w=new Entity('ww','minecraft:iron_golem',{x:.5,y:64,z:4.5},900);entities.push(w);start();run(20);stop();T('mob in front shields the wall',!log.broken,log.broken);
// game rule
world.gameRules.mobGriefing=false;reset();hold('');hold('ak47');wall('glass',5);start();run(40);stop();T('mobGriefing false = nothing breaks',!log.broken&&log.particles['guns:bullet_hole']>0,JSON.stringify(log.particles));
hold('');hold('rpg7');tap('rpg7');run(10);T('RPG with mobGriefing off',log.explosions[0]?.o.breaksBlocks===false);world.gameRules.mobGriefing=true;
// rpg
reset();run(80);hold('');hold('rpg7');wall('stone',40,4,8);const n0=blocks.size;tap('rpg7');run(30);T('RPG crater at 40 blocks',log.explosions.length===1&&blocks.size<n0,JSON.stringify(log.explosions)+` removed ${n0-blocks.size}`);T('rocket trail',log.particles['guns:rocket']>10,JSON.stringify(log.particles));run(100);T('RPG reloads',/1\/∞/.test(log.bar.replace(/§./g,'')),log.bar.replace(/§./g,''));
reset();wall('stone',1);tap('rpg7');run(5);T('RPG point blank does not skip the wall',log.explosions[0]?.p.z<1.01,JSON.stringify(log.explosions[0]?.p));
reset();run(100);const c=new Entity('cc','minecraft:creeper',{x:.5,y:64,z:20.5},20);entities.push(c);tap('rpg7');run(20);T('RPG direct hit',!c.isValid&&log.explosions.length==1);
reset();run(100);p.dir={x:0,y:1,z:0};tap('rpg7');run(200);T('RPG into the sky is cleaned up',log.explosions.length==0);
// empty
p.gm='Survival';for(let i=0;i<36;i++)p.inv.setItem(i,undefined);reset();hold('');hold('deagle');for(let i=0;i<9;i++)tap('deagle');T('no ammo message',/NO AMMO/.test(log.bar),log.sounds['guns.dry']+' dry clicks');
p.held={typeId:'guns:r870'};run(9);p.inv.setItem(3,{typeId:'guns:ammo_12g',amount:5});for(let i=0;i<8;i++){start();stop();run(17)}run(80);T('shotgun loads shell by shell',(log.sounds['guns.shell']||0)===5,log.bar.replace(/§./g,''));
console.log('script warnings:',log.warn.slice(0,3),log.warn.length);fs.rmSync(tmp,{recursive:true});process.exit(failed?1:0);
