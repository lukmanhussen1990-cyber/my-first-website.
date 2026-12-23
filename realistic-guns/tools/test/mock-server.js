// Behavioural stand-in for the parts of @minecraft/server the pack touches.
export const EquipmentSlot={Mainhand:'Mainhand'},EntityDamageCause={entityAttack:'entityAttack'},GameMode={Creative:'Creative',Survival:'Survival',Spectator:'Spectator'};
export const HudElement={Crosshair:'Crosshair'},HudVisibility={Hide:'Hide',Reset:'Reset'},InputButton={Jump:'Jump'},ButtonState={Pressed:'Pressed'},InputMode={Touch:'Touch'};
export const log={particles:{},sounds:{},cmds:[],explosions:[],bar:'',warn:[]};
export class MolangVariableMap{setVector3(k,v){for(const a of 'xyz')if(!Number.isFinite(v[a]))throw Error('nan '+k)}setFloat(k,v){if(!Number.isFinite(v))throw Error('nan '+k)}}
export const blocks=new Map();export const K=(x,y,z)=>`${x},${y},${z}`;
const hooks={};const ev=n=>({subscribe:f=>{(hooks[n]??=[]).push(f)}});export const emit=(n,e)=>hooks[n]?.forEach(f=>f(e));
export const entities=[];let intervals=[],timeouts=[];
export const system={currentTick:0,runInterval:(f)=>intervals.push(f),runTimeout:(f,t)=>timeouts.push([system.currentTick+t,f]),run:f=>f()};
export const step=()=>{system.currentTick++;for(const t of timeouts.filter(t=>t[0]<=system.currentTick))t[1]();timeouts=timeouts.filter(t=>t[0]>system.currentTick);intervals.forEach(f=>f());entities.forEach(e=>e.iframe>0&&e.iframe--)};
class Dim{id='minecraft:overworld';heightRange={min:-64,max:320};
 getBlockFromRay(o,d,{maxDistance:m}){let[x,y,z]=[o.x,o.y,o.z].map(Math.floor);const S=[d.x,d.y,d.z].map(Math.sign);const O=[o.x,o.y,o.z],D=[d.x,d.y,d.z],c=[x,y,z];const T=O.map((v,i)=>D[i]?((S[i]>0?c[i]+1-v:v-c[i])/Math.abs(D[i])):Infinity),dt=D.map(v=>v?1/Math.abs(v):Infinity);let t=0,ax=1;
  for(let n=0;n<400;n++){const id=blocks.get(K(...c));if(id){const p=O.map((v,i)=>v+D[i]*t);return{block:mk(c,id),face:[['East','West'],['Up','Down'],['South','North']][ax][S[ax]>0?1:0],faceLocation:{x:p[0]-c[0],y:p[1]-c[1],z:p[2]-c[2]}}}
   ax=T.indexOf(Math.min(...T));t=T[ax];if(t>m)return;c[ax]+=S[ax];T[ax]+=dt[ax]}}
 getEntitiesFromRay(o,d,{maxDistance:m,ignoreBlockCollision:ig}){let lim=m;if(!ig){const b=this.getBlockFromRay(o,d,{maxDistance:m});if(b)lim=Math.hypot(...['x','y','z'].map(a=>b.block.location[a]+b.faceLocation[a]-o[a]))}
  const r=[];for(const e of entities){if(!e.isValid)continue;const lo=[e.location.x-.3,e.location.y,e.location.z-.3],hi=[e.location.x+.3,e.location.y+1.9,e.location.z+.3];let a=0,b=lim;['x','y','z'].forEach((k,i)=>{const t1=(lo[i]-o[k])/d[k],t2=(hi[i]-o[k])/d[k];a=Math.max(a,Math.min(t1,t2));b=Math.min(b,Math.max(t1,t2))});if(a<=b)r.push({entity:e,distance:a})}return r}
 runCommand(c){log.cmds.push(c);const m=c.match(/^setblock (-?\d+) (-?\d+) (-?\d+) air destroy$/);if(!m)throw Error('bad command '+c);const k=K(m[1],m[2],m[3]);if(!blocks.has(k))throw Error('nothing');log.broken=(log.broken||0)+1;blocks.delete(k);return{successCount:1}}
 spawnParticle(n,p){for(const a of 'xyz')if(!Number.isFinite(p[a]))throw Error('nan');log.particles[n]=(log.particles[n]||0)+1}
 playSound(n){log.sounds[n]=(log.sounds[n]||0)+1}
 createExplosion(p,r,o){log.explosions.push({p,r,o:{...o,source:o.source?.id}});if(o.breaksBlocks)for(const k of[...blocks.keys()]){const[x,y,z]=k.split(',').map(Number);if(Math.hypot(x+.5-p.x,y+.5-p.y,z+.5-p.z)<r*.7)blocks.delete(k)}return true}
 spawnEntity(id,l){log.spawned=id;return{id}}
 getPlayers(){return entities.filter(e=>e instanceof Player)}}
export const dim=new Dim();const mk=(c,id)=>({location:{x:c[0],y:c[1],z:c[2]},typeId:id,setType(t){blocks.delete(K(...c))}});
class Dyn{d=new Map();getDynamicProperty(k){return this.d.get(k)}setDynamicProperty(k,v){this.d.set(k,v)}}
export const world=Object.assign(new Dyn(),{gameRules:{mobGriefing:true,pvp:true,tntExplodes:true},getAllPlayers:()=>entities.filter(e=>e instanceof Player&&e.isValid),afterEvents:new Proxy({},{get:(_,n)=>ev(n)})});
export class Entity extends Dyn{constructor(id,type,loc,hp){super();Object.assign(this,{id,typeId:type,location:loc,isValid:true,dimension:dim,iframe:0,last:0,armor:1});const e=this;this.health={currentValue:hp,setCurrentValue(v){this.currentValue=v;if(v<=0)e.die()}}}
 die(){this.isValid=false;this.dead=true}
 getComponent(c){return c=='minecraft:health'?this.health:undefined}
 applyDamage(a){if(!this.isValid)throw Error('dead');if(this.iframe>0)return false;this.iframe=10;this.health.currentValue=Math.max(0,this.health.currentValue-a*this.armor);if(this.health.currentValue<=0)this.die();return true}
 kill(){this.die();return true}applyKnockback(){}getHeadLocation(){return{...this.location,y:this.location.y+1.62}}}
export class Player extends Entity{constructor(id,loc){super(id,'minecraft:player',loc,20);const inv=[];this.isOnGround=true;this.isInWater=false;this.isSneaking=false;this.dir={x:0,y:0,z:1};this.gm='Survival';this.inputInfo={lastInputModeUsed:'Touch'};
  this.inv={size:36,getItem:i=>inv[i]&&{...inv[i]},setItem:(i,v)=>{inv[i]=v}};this.held=undefined;const p=this;this.slot={get typeId(){return p.held?.typeId},getDynamicProperty:k=>p.held.dp?.[k],setDynamicProperty:(k,v)=>{(p.held.dp??={})[k]=v}};
  this.onScreenDisplay={setActionBar:t=>{log.bar=t},setTitle:t=>{log.title=t},setHudVisibility:()=>{}}}
 getComponent(c){return c=='minecraft:inventory'?{container:this.inv}:c=='minecraft:equippable'?{getEquipmentSlot:()=>this.slot}:super.getComponent(c)}
 getGameMode(){return this.gm}getViewDirection(){return this.dir}getVelocity(){return{x:0,y:0,z:0}}
 runCommand(c){log.pcmd=c;(log.pcmds??=[]).push(c);return{successCount:1}}startItemCooldown(c,t){log.cd=[c,t]}playAnimation(a,o){log.anim=a}playSound(s){log.sounds[s]=(log.sounds[s]||0)+1}sendMessage(m){log.msg=m}spawnParticle(){}}
