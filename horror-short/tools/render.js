// usage: node tools/render.js <outDir> [scale=0.5] [t0=0] [t1=END] [step=1]
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const [outDir, scaleArg, t0Arg, t1Arg, stepArg] = process.argv.slice(2);
  const scale = +(scaleArg || 0.5);
  fs.mkdirSync(outDir, { recursive: true });
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: scale });
  const errs = [];
  p.on('pageerror', e => errs.push(e.message));
  await p.goto('file://' + path.resolve('scene.html'));
  await p.evaluate(() => window.READY);
  const { END, FPS } = await p.evaluate(() => window.FILM);
  const t0 = +(t0Arg || 0), t1 = +(t1Arg || END), step = +(stepArg || 1);
  const f0 = Math.round(t0 * FPS), f1 = Math.round(t1 * FPS);
  const stage = await p.$('#stage');
  const start = Date.now();
  let lastBg = null;
  for (let fr = f0; fr < f1; fr += step) {
    const bgName = await p.evaluate(t => window.renderFrame(t), fr / FPS);
    if (bgName !== lastBg) { await p.evaluate(() => new Promise(r => { const i = document.getElementById('bg'); if (i.complete) r(); else i.onload = r; })); lastBg = bgName; }
    await stage.screenshot({ path: path.join(outDir, `f${String(fr).padStart(5, '0')}.jpg`), type: 'jpeg', quality: 93 });
    if (errs.length) { console.log('ERR', errs); errs.length = 0; }
  }
  console.log(`rendered ${Math.ceil((f1 - f0) / step)} frames in ${((Date.now() - start) / 1000).toFixed(1)}s`);
  await b.close();
})();
