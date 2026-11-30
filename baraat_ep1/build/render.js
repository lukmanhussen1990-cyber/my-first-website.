// usage: node build/render.js still 3,10,21   |  node build/render.js video [start] [end]
const { chromium } = require('playwright');const path=require('path'),fs=require('fs');
const [,,mode,a,b]=process.argv;const FPS=30;
(async()=>{
  const br=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
  const p=await br.newPage({viewport:{width:720,height:1280},deviceScaleFactor:1});
  p.on('pageerror',e=>console.log('PAGEERR',e.message));p.on('console',m=>{if(m.type()==='error')console.log('CONERR',m.text())});
  await p.goto('file://'+path.resolve(__dirname,'../scene.html'));if(process.env.HIDE_UI)await p.evaluate('window.HIDE_UI=1');if(process.env.FAST)await p.evaluate('window.FAST=1');if(process.env.PORTRAIT)await p.evaluate('window.PORTRAIT="'+process.env.PORTRAIT+'"');await p.waitForFunction('window.ready',null,{timeout:60000});
  const el=await p.$('#wrap');
  if(mode==='still'){fs.mkdirSync(path.resolve(__dirname,'stills'),{recursive:true});
    for(const t of a.split(',').map(Number)){await p.evaluate(t=>renderAt(t),t);await el.screenshot({path:path.resolve(__dirname,`stills/s_${t}.png`)});}}
  else{const out=path.resolve(__dirname,'frames');fs.mkdirSync(out,{recursive:true});
    const dur=await p.evaluate('DURATION');const f0=Math.round((+a||0)*FPS),f1=Math.round((b?+b:dur)*FPS);const t0=Date.now();
    const STR=+(process.env.STRIDE||1),OFF=+(process.env.OFFSET||0);
    for(let i=f0;i<f1;i++){if(((i-OFF)%STR+STR)%STR!==0)continue;if(process.env.SKIP_EXISTING&&fs.existsSync(`${out}/${String(i).padStart(5,'0')}.jpg`))continue;await p.evaluate(t=>renderAt(t),i/FPS);await el.screenshot({path:`${out}/${String(i).padStart(5,'0')}.jpg`,type:'jpeg',quality:94});
      if(i%150===0)console.log('frame',i,'/',f1,((Date.now()-t0)/1000).toFixed(0)+'s');}
    console.log('done',f1-f0,'frames',((Date.now()-t0)/1000).toFixed(0)+'s');}
  await br.close();})();
