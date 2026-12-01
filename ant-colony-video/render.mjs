// Renders the scene frame-by-frame in headless Chromium and encodes an MP4 with ffmpeg.
//   node render.mjs                         -> out/ant-colony.mp4 (full video)
//   node render.mjs --stills=1,6,12 --out=DIR  -> PNG stills at those seconds (for quick checks)
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright'); // works with a global or local install

const root = path.dirname(fileURLToPath(import.meta.url));
const arg = (name, def) => { const a = process.argv.find((x) => x.startsWith(`--${name}=`)); return a ? a.slice(name.length + 3) : def; };
const FPS = Number(arg('fps', 30));
const stills = arg('stills', null);
const outDir = path.resolve(arg('out', path.join(root, 'out')));
fs.mkdirSync(outDir, { recursive: true });

const types = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.woff2': 'font/woff2', '.json': 'application/json' };
const server = http.createServer((req, res) => {
  const p = path.join(root, decodeURIComponent(req.url.split('?')[0]));
  if (!p.startsWith(root) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'content-type': types[path.extname(p)] || 'application/octet-stream' });
  fs.createReadStream(p).pipe(res);
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const url = `http://127.0.0.1:${server.address().port}/index.html`;

const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 720, height: 1280 }, deviceScaleFactor: 1 });
page.on('console', (m) => { if (m.type() === 'error') console.error('[page]', m.text()); });
page.on('pageerror', (e) => console.error('[page error]', e.message));
await page.goto(url);
await page.waitForFunction(() => window.READY === true, null, { timeout: 60000 });

if (stills) {
  for (const t of stills.split(',').map(Number)) {
    await page.evaluate((tt) => window.renderAt(tt), t);
    await page.screenshot({ path: path.join(outDir, `still_${String(t).padStart(5, '0')}.png`) });
  }
  console.log('stills written to', outDir);
} else {
  const duration = await page.evaluate(() => window.DURATION);
  const frames = Math.round(duration * FPS);
  const frameDir = fs.mkdtempSync(path.join(os.tmpdir(), 'antframes-'));
  const t0 = Date.now();
  for (let f = 0; f < frames; f++) {
    await page.evaluate((tt) => window.renderAt(tt), f / FPS);
    await page.screenshot({ path: path.join(frameDir, `${String(f).padStart(5, '0')}.jpg`), type: 'jpeg', quality: 94 });
    if (f % 60 === 0) console.log(`frame ${f}/${frames}  (${((Date.now() - t0) / 1000).toFixed(0)}s)`);
  }
  const out = path.join(outDir, 'ant-colony.mp4');
  execFileSync('ffmpeg', ['-y', '-v', 'error', '-framerate', String(FPS), '-i', path.join(frameDir, '%05d.jpg'),
    '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], { stdio: 'inherit' });
  fs.rmSync(frameDir, { recursive: true, force: true });
  console.log('video written to', out);
}
await browser.close();
server.close();
