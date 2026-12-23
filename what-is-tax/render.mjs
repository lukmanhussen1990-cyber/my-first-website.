// node render.mjs out.mp4 [from=0] [to=108] [fps=30] [crf=17]   (seconds of video time; narration starts at .4)
import { spawn, fork } from 'child_process'; import fs from 'fs'; import os from 'os'; import path from 'path';
const [out, from = '0', to = '108', fps = '30', crf = '17', part] = process.argv.slice(2), F = +fps, a = Math.round(+from * F), b = Math.round(+to * F);
if (part) { const { createCanvas } = await import('./src/lib.mjs'), { frame, LEAD } = await import('./src/timeline.mjs'), c = createCanvas(1920, 1080), x = c.getContext('2d');
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', '1920x1080', '-r', fps, '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-threads', '2', '-crf', crf, '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let i = a; i < b; i++) { frame(x, c, i / F - LEAD); const d = x.getImageData(0, 0, 1920, 1080).data; if (!ff.stdin.write(Buffer.from(d.buffer, d.byteOffset, d.byteLength))) await new Promise(r => ff.stdin.once('drain', r)); }
  ff.stdin.end(); await new Promise(r => ff.on('close', r)); process.exit(0); }
const N = os.cpus().length, K = N * 4, dir = fs.mkdtempSync(path.join(path.dirname(path.resolve(out)), 'seg-')), jobs = Array.from({ length: K }, (_, i) => [a + Math.round((b - a) * i / K), a + Math.round((b - a) * (i + 1) / K), path.join(dir, String(i).padStart(3, '0') + '.mp4')]); let n = 0; const t0 = Date.now();
await Promise.all(Array.from({ length: N }, async () => { while (n < jobs.length) { const [p, q, f] = jobs[n++]; if (q > p) await new Promise((r, j) => fork(process.argv[1], [f, p / F, q / F, fps, crf, 'part']).on('exit', c => c ? j(new Error('segment failed ' + f)) : r())); } }));
const list = path.join(dir, 'list.txt'); fs.writeFileSync(list, jobs.filter(j => j[1] > j[0]).map(j => `file '${j[2]}'`).join('\n'));
await new Promise((r, j) => spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', list, '-c', 'copy', '-movflags', '+faststart', out], { stdio: 'inherit' }).on('exit', c => c ? j(new Error('concat failed')) : r()));
fs.rmSync(dir, { recursive: true }); console.log(out, b - a, 'frames in', ((Date.now() - t0) / 1000).toFixed(0), 's');
