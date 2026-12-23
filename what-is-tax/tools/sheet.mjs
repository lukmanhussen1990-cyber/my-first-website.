// node tools/sheet.mjs out.png cols width t1 t2 ... ("a:b:step" expands)
import * as L from '../src/lib.mjs'; import { frame } from '../src/timeline.mjs'; import fs from 'fs';
const [out, cols, w, ...ts] = process.argv.slice(2), n = [].concat(...ts.map(t => { if (!t.includes(':')) return +t; const [a, b, s] = t.split(':').map(Number), r = []; for (let q = a; q < b - 1e-6; q += s) r.push(q); return r; }));
const C = +cols, w0 = +w, h0 = Math.round(w0 * 9 / 16), o = L.createCanvas(C * w0, Math.ceil(n.length / C) * h0), q = o.getContext('2d'), c = L.createCanvas(L.W, L.H), x = c.getContext('2d'); let T = 0;
n.forEach((v, i) => { const s = performance.now(); frame(x, c, v); T += performance.now() - s; q.imageSmoothingQuality = 'high'; q.drawImage(c, (i % C) * w0, Math.floor(i / C) * h0, w0, h0); });
fs.writeFileSync(out, o.toBuffer('image/png')); console.log(out, n.length, 'frames', (T / n.length).toFixed(0), 'ms/frame');
