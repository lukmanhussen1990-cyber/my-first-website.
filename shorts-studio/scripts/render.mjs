// Frame-accurate renderer: headless Chromium (WebGL) -> screenshots -> ffmpeg.
//
//   node scripts/render.mjs --stills 1,4.5,9 [--w 540] [--q draft] [--sheet]   review stills
//   node scripts/render.mjs [--w 1080] [--workers 3] [--from 0] [--to 49.5]    full video
//
// Every frame is a pure function of time, so frame ranges render in parallel browsers.
import { createRequire } from 'module';
import http from 'http';
import fs from 'fs';
import path from 'path';
import { spawn, spawnSync } from 'child_process';
import { fileURLToPath } from 'url';
import { build } from './build.mjs';

const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

const args = Object.fromEntries(process.argv.slice(2).reduce((acc, a, i, arr) => {
  if (a.startsWith('--')) acc.push([a.slice(2), arr[i + 1] && !arr[i + 1].startsWith('--') ? arr[i + 1] : true]);
  return acc;
}, []));
const story = args.story || 'checkout';
const W = +(args.w || 1080), H = Math.round((W * 16) / 9);
const fps = +(args.fps || 30);
const quality = args.q || 'final';
const outDir = path.join(ROOT, 'out');
fs.mkdirSync(outDir, { recursive: true });

const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.woff2': 'font/woff2', '.png': 'image/png', '.wav': 'audio/wav' };
function serve() {
  return new Promise((res) => {
    const srv = http.createServer((req, resp) => {
      const p = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]));
      if (!p.startsWith(ROOT) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { resp.writeHead(404); resp.end(); return; }
      resp.writeHead(200, { 'Content-Type': TYPES[path.extname(p)] || 'application/octet-stream' });
      fs.createReadStream(p).pipe(resp);
    });
    srv.listen(0, '127.0.0.1', () => res(srv));
  });
}

async function openPage(port) {
  const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader', '--use-angle=swiftshader', '--ignore-gpu-blocklist', '--disable-gpu-vsync'] });
  const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
  page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') console.log(`[page ${m.type()}]`, m.text().slice(0, 300)); });
  page.on('pageerror', (e) => console.log('[pageerror]', e.message));
  const q = new URLSearchParams({ w: W, q: quality, story, handle: args.handle || '', captions: args.captions === '0' ? '0' : '1', ...(args.extra ? Object.fromEntries(new URLSearchParams(args.extra)) : {}) });
  await page.goto(`http://127.0.0.1:${port}/page/index.html?${q}`);
  await page.waitForFunction(() => window.ready || window.bootError, null, { timeout: 120000 });
  const err = await page.evaluate(() => window.bootError);
  if (err) throw new Error(err);
  return { browser, page };
}

async function shoot(page, t, type) {
  await page.evaluate((tt) => window.renderFrame(tt), t);
  return page.screenshot({ type, quality: type === 'jpeg' ? 94 : undefined, clip: { x: 0, y: 0, width: W, height: H } });
}

async function stills(port) {
  const { browser, page } = await openPage(port);
  const info = await page.evaluate(() => window.storyInfo);
  const frac = +(args.frac || 0.6);
  const times = args.stills === 'shots'
    ? info.shots.map((s, i) => +(s.start + Math.min(0.9, ((info.shots[i + 1]?.start ?? info.duration) - s.start) * frac)).toFixed(2))
    : String(args.stills).split(',').map(Number);
  const dir = path.join(outDir, 'stills');
  fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir, { recursive: true });
  const files = [];
  for (const t of times) {
    const f = path.join(dir, `t${t.toFixed(2).padStart(6, '0')}.png`);
    fs.writeFileSync(f, await shoot(page, t, 'png'));
    files.push(f);
  }
  await browser.close();
  if (args.sheet) {
    const per = +(args.per || 15);
    for (let si = 0; si * per < files.length; si++) {
      const fs_ = files.slice(si * per, (si + 1) * per), ts = times.slice(si * per, (si + 1) * per);
      const cols = Math.min(fs_.length, +(args.cols || 5));
      const rows = Math.ceil(fs_.length / cols);
      const sheet = path.join(outDir, `${args.sheetName || 'sheet'}_${si + 1}.png`);
      const tw = Math.round(1500 / cols), th = Math.round((tw * 16) / 9);
      const inputs = fs_.flatMap((f) => ['-i', f]);
      const labels = fs_.map((f, i) => `[${i}:v]scale=${tw}:${th},drawtext=text='${si * per + i + 1}  ${ts[i].toFixed(2)}':x=6:y=6:fontsize=${Math.round(tw / 10)}:fontcolor=yellow:box=1:boxcolor=black@0.6[v${i}]`);
      const pads = [];
      for (let i = fs_.length; i < rows * cols; i++) pads.push(`color=black:s=${tw}x${th}:d=1[v${i}]`);
      const layout = Array.from({ length: rows * cols }, (_, i) => `${(i % cols) * tw}_${Math.floor(i / cols) * th}`).join('|');
      const fc = [...labels, ...pads, `${Array.from({ length: rows * cols }, (_, i) => `[v${i}]`).join('')}xstack=inputs=${rows * cols}:layout=${layout}[out]`].join(';');
      spawnSync('ffmpeg', ['-v', 'error', '-y', ...inputs, '-filter_complex', fc, '-map', '[out]', '-frames:v', '1', sheet], { stdio: 'inherit' });
      console.log('sheet:', sheet);
    }
  }
  console.log(files.length, 'stills in', dir);
}

async function video(port) {
  const probe = await openPage(port);
  const info = await probe.page.evaluate(() => window.storyInfo);
  await probe.browser.close();
  const from = +(args.from || 0), to = +(args.to || info.duration);
  const n = Math.round((to - from) * fps);
  const workers = Math.max(1, +(args.workers || 1));
  const per = Math.ceil(n / workers);
  const img = args.img || (quality === 'draft' ? 'jpeg' : 'png');
  const tag = args.tag || `${story}_${W}`;
  const t0 = Date.now();
  let done = 0;
  const segs = await Promise.all(Array.from({ length: workers }, async (_, wi) => {
    const a = wi * per, b = Math.min(n, a + per);
    if (a >= b) return null;
    const seg = path.join(outDir, `_seg_${tag}_${wi}.mp4`);
    const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(fps), '-i', '-',
      '-c:v', 'libx264', '-preset', args.preset || 'slow', '-crf', String(args.crf || 15), '-pix_fmt', 'yuv420p', seg], { stdio: ['pipe', 'inherit', 'inherit'] });
    const { browser, page } = await openPage(port);
    for (let f = a; f < b; f++) {
      const buf = await shoot(page, from + f / fps, img);
      if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
      done++;
      if (done % 30 === 0) {
        const el = (Date.now() - t0) / 1000;
        console.log(`frames ${done}/${n}  ${(el / done).toFixed(2)}s/frame  eta ${((n - done) * el / done / 60).toFixed(1)} min`);
      }
    }
    await browser.close();
    ff.stdin.end();
    await new Promise((r) => ff.on('close', r));
    return seg;
  }));
  const list = path.join(outDir, `_list_${tag}.txt`);
  fs.writeFileSync(list, segs.filter(Boolean).map((s) => `file '${s}'`).join('\n'));
  const silent = path.join(outDir, `_video_${tag}.mp4`);
  spawnSync('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', list, '-c', 'copy', silent], { stdio: 'inherit' });
  const audio = ['mix.wav', 'mix.m4a', 'vo.wav', 'voiceover-final.mp3'].map((f) => path.join(ROOT, `assets/${story}/${f}`)).find((f) => fs.existsSync(f));
  const out = path.join(outDir, args.out || `${tag}.mp4`);
  spawnSync('ffmpeg', ['-v', 'error', '-y', '-i', silent, '-ss', String(from), '-i', audio, '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
    '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], { stdio: 'inherit' });
  for (const s of segs.filter(Boolean)) fs.rmSync(s, { force: true });
  fs.rmSync(list, { force: true }); fs.rmSync(silent, { force: true });
  console.log(`done: ${out}  (${((Date.now() - t0) / 60000).toFixed(1)} min)`);
}

(async () => {
  await build();
  const srv = await serve();
  const port = srv.address().port;
  try { if (args.stills) await stills(port); else await video(port); } finally { srv.close(); }
})().catch((e) => { console.error(e); process.exit(1); });
