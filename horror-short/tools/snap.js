// usage: node tools/snap.js <html> <out.png> <width> <height> [scale]
const { chromium } = require('playwright');
(async () => {
  const [html, out, w, h, sc] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: +(sc || 1) });
  const errs = [];
  p.on('pageerror', e => errs.push(e.message));
  p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto('file://' + require('path').resolve(html));
  await p.waitForTimeout(300);
  await p.screenshot({ path: out, fullPage: true });
  if (errs.length) console.log('ERRORS:', errs.join('\n'));
  await b.close();
})();
