// Renders the bee video frame-by-frame in headless Chromium, builds the music/SFX bed and muxes it with the voiceover.
//   node render.mjs                              -> out/bee-hive.mp4
//   node render.mjs --stills=3,20,47 --out=DIR   -> PNG stills at those seconds (quick visual checks)
//   node render.mjs --from=40 --to=50            -> render only part of the timeline (silent preview clip)
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');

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

const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 720, height: 1280 }, deviceScaleFactor: 1 });
page.on('console', (m) => { if (m.type() === 'error') console.error('[page]', m.text()); });
page.on('pageerror', (e) => console.error('[page error]', e.message));
await page.goto(`http://127.0.0.1:${server.address().port}/index.html`);
await page.waitForFunction(() => window.READY === true, null, { timeout: 120000 });

if (process.argv.includes('--events')) {
  fs.writeFileSync(path.join(outDir, 'audio_events.json'), JSON.stringify(await page.evaluate(() => window.AUDIO), null, 1));
  console.log('events written to', path.join(outDir, 'audio_events.json'));
} else if (stills) {
  for (const t of stills.split(',').map(Number)) {
    await page.evaluate((tt) => window.renderAt(tt), t);
    await page.screenshot({ path: path.join(outDir, `still_${t.toFixed(2).padStart(7, '0')}.png`) });
  }
  console.log('stills written to', outDir);
} else {
  const duration = await page.evaluate(() => window.DURATION);
  const from = Number(arg('from', 0)), to = Math.min(duration, Number(arg('to', duration)));
  const f0 = Math.round(from * FPS), f1 = Math.round(to * FPS);
  const frameDir = fs.mkdtempSync(path.join(os.tmpdir(), 'beeframes-'));
  const t0 = Date.now();
  for (let f = f0; f < f1; f++) {
    await page.evaluate((tt) => window.renderAt(tt), f / FPS);
    await page.screenshot({ path: path.join(frameDir, `${String(f - f0).padStart(5, '0')}.jpg`), type: 'jpeg', quality: 93 });
    if ((f - f0) % 150 === 0) console.log(`frame ${f - f0}/${f1 - f0}  (${((Date.now() - t0) / 1000).toFixed(0)}s)`);
  }
  const partial = from > 0 || to < duration;
  const silent = path.join(outDir, partial ? `preview_${from}-${to}.mp4` : 'video_silent.mp4');
  execFileSync('ffmpeg', ['-y', '-v', 'error', '-framerate', String(FPS), '-i', path.join(frameDir, '%05d.jpg'),
    '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', silent], { stdio: 'inherit' });
  fs.rmSync(frameDir, { recursive: true, force: true });
  if (!partial) {
    const events = path.join(outDir, 'audio_events.json');
    fs.writeFileSync(events, JSON.stringify(await page.evaluate(() => window.AUDIO), null, 1));
    const bed = path.join(outDir, 'music_sfx.wav');
    execFileSync('python3', ['-I', path.join(root, 'tools', 'audio.py'), events, bed], { stdio: 'inherit' });
    const final = path.join(outDir, 'bee-hive.mp4');
    execFileSync('ffmpeg', ['-y', '-v', 'error', '-i', silent, '-i', path.join(root, 'audio', 'voiceover.mp3'), '-i', bed,
      '-filter_complex', '[1:a]aresample=48000,aformat=channel_layouts=stereo,volume=1.3,apad,asplit=2[vo][vosc];[2:a]aresample=48000,aformat=channel_layouts=stereo[bed];[bed][vosc]sidechaincompress=threshold=0.025:ratio=3:attack=15:release=400[duck];[duck][vo]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000[a]',
      '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', final], { stdio: 'inherit' });
    console.log('video written to', final);
  } else console.log('preview written to', silent);
}
await browser.close();
server.close();
