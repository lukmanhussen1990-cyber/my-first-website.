// Renders the film to MP4: headless Chromium draws each frame from index.html,
// then ffmpeg joins the frames with the voiceover.
//
//   node render.mjs                       full video -> out/crazy-dale.mp4
//   node render.mjs --snap 4,18.5,42      stills -> out/snap-<t>.jpg (for checking shots)
//   options: --fps 30 --workers 3 --scale 1 --from 0 --to 67.08 --out out/crazy-dale.mp4
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
const ROOT = path.dirname(fileURLToPath(import.meta.url));

const argv = process.argv.slice(2);
const opt = (name, def) => { const i = argv.indexOf('--' + name); return i >= 0 ? argv[i + 1] : def; };
const FPS = +opt('fps', 30);
const WORKERS = +opt('workers', 3);
const SCALE = +opt('scale', 1);
const OUT = path.resolve(ROOT, opt('out', 'out/crazy-dale.mp4'));
const SNAP = opt('snap', null);
const CAMQ = opt('cam', null) ? `&cam=${opt('cam')}` : '';

const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mp3': 'audio/mpeg', '.json': 'application/json' };
const server = http.createServer((req, res) => {
  const p = path.join(ROOT, decodeURIComponent(new URL(req.url, 'http://x').pathname));
  if (!p.startsWith(ROOT) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': TYPES[path.extname(p)] || 'application/octet-stream' });
  fs.createReadStream(p).pipe(res);
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const URL_ = `http://127.0.0.1:${server.address().port}/index.html?render=1&scale=${SCALE}${CAMQ}`;

async function openPage() {
  const browser = await chromium.launch({
    args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
  });
  const page = await browser.newPage();
  page.on('pageerror', (e) => console.error('page error:', e.message));
  page.on('console', (m) => { if (m.type() === 'error') console.error('console:', m.text()); });
  await page.goto(URL_);
  await page.waitForFunction(() => window.ready === true, null, { timeout: 120000 });
  return { browser, page };
}

const save = (dataUrl, file) => fs.writeFileSync(file, Buffer.from(dataUrl.split(',')[1], 'base64'));

fs.mkdirSync(path.dirname(OUT), { recursive: true });

if (SNAP) {
  const { browser, page } = await openPage();
  for (const t of SNAP.split(',').map(Number)) {
    const file = path.join(path.dirname(OUT), `snap-${t.toFixed(2)}.jpg`);
    save(await page.evaluate((tt) => window.renderAt(tt, 0.9), t), file);
    console.log(file);
  }
  await browser.close();
  server.close();
  process.exit(0);
}

const probe = await openPage();
const DURATION = await probe.page.evaluate(() => window.DURATION);
await probe.browser.close();
const from = +opt('from', 0), to = +opt('to', DURATION);
const total = Math.ceil((to - from) * FPS);
const frameDir = path.join(path.dirname(OUT), 'frames');
fs.rmSync(frameDir, { recursive: true, force: true });
fs.mkdirSync(frameDir, { recursive: true });

let next = 0, done = 0;
const t0 = Date.now();
async function worker() {
  const { browser, page } = await openPage();
  while (next < total) {
    const f = next++;
    const t = from + f / FPS;
    save(await page.evaluate((tt) => window.renderAt(tt, 0.93), t), path.join(frameDir, `${String(f).padStart(5, '0')}.jpg`));
    done++;
    if (done % 30 === 0 || done === total) {
      const el = (Date.now() - t0) / 1000;
      process.stdout.write(`\rframes ${done}/${total}  ${(done / el).toFixed(2)} fps  eta ${Math.round((total - done) / (done / el))}s   `);
    }
  }
  await browser.close();
}
await Promise.all(Array.from({ length: WORKERS }, worker));
server.close();
console.log('\nencoding…');

const ff = spawnSync('ffmpeg', [
  '-y', '-v', 'error',
  '-framerate', String(FPS), '-i', path.join(frameDir, '%05d.jpg'),
  '-ss', String(from), '-i', path.join(ROOT, 'audio/voiceover.mp3'),
  '-map', '0:v', '-map', '1:a',
  '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
  '-c:a', 'aac', '-b:a', '192k', '-shortest', OUT,
], { stdio: 'inherit' });
if (ff.status !== 0) process.exit(ff.status || 1);
console.log('wrote', OUT);
