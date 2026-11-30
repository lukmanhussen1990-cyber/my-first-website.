const { chromium } = require('playwright');const path=require('path');
(async()=>{const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const p=await b.newPage({viewport:{width:720,height:1280}});await p.goto('file://'+path.resolve('scene.html'));await p.waitForFunction('window.ready');
if(process.env.FAST)await p.evaluate('window.FAST=1');const el=await p.$('#wrap');
await p.evaluate(()=>renderAt(9.0));const t0=Date.now();for(let i=0;i<4;i++){await p.evaluate(t=>renderAt(t),9+i/30);await el.screenshot({path:'build/qa/fast_test.jpg',type:'jpeg',quality:94});}
console.log((process.env.FAST?'FAST':'NORMAL')+' s/frame:',((Date.now()-t0)/4000).toFixed(2));await b.close();})();
