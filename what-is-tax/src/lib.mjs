// Drawing engine: easing, noise, colour, organic paths, airbrush shading, camera, layers.
import { createCanvas, Path2D, PathOp, DOMMatrix } from '@napi-rs/canvas';
export { createCanvas, Path2D };
export const W = 1920, H = 1080, FPS = 30, TAU = Math.PI * 2, PI = Math.PI;

export const clamp = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x);
export const lerp = (a, b, t) => a + (b - a) * t;
export const seg = (t, a, b) => clamp((t - a) / (b - a));
export const sin = Math.sin, cos = Math.cos, abs = Math.abs, max = Math.max, min = Math.min;
export const E = {
  io: t => (t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2),
  ioq: t => (t < .5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2),
  o: t => 1 - Math.pow(1 - t, 3), i: t => t * t * t,
  oq: t => 1 - (1 - t) * (1 - t), iq: t => t * t,
  oe: t => (t >= 1 ? 1 : 1 - Math.pow(2, -10 * t)),
  s: t => .5 - .5 * Math.cos(PI * t),
  back: (t, s = 1.70158) => 1 + (s + 1) * Math.pow(t - 1, 3) + s * Math.pow(t - 1, 2),
  bounce: t => { const n = 7.5625, d = 2.75;
    if (t < 1 / d) return n * t * t; if (t < 2 / d) return n * (t -= 1.5 / d) * t + .75;
    if (t < 2.5 / d) return n * (t -= 2.25 / d) * t + .9375; return n * (t -= 2.625 / d) * t + .984375; },
};
export const ez = (t, a, b, f = E.io) => f(seg(t, a, b));
export const pop = (t, a, d = .45, s = 1.9) => (t <= a ? 0 : E.back(clamp((t - a) / d), s));
/** decaying wobble starting at time a (0 before) */
export const wob = (t, a, f = 14, d = 5) => (t <= a ? 0 : sin((t - a) * f) * Math.exp(-(t - a) * d));
export const pulse = (t, a, b, c, d) => seg(t, a, b) * (1 - seg(t, c, d));
export const hash = n => { const s = sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };
export const rng = seed => { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; };
export const noise = (t, s = 0) => { const i = Math.floor(t), f = t - i, u = f * f * (3 - 2 * f); return lerp(hash(i + s * 57.3), hash(i + 1 + s * 57.3), u) * 2 - 1; };

// ---------- colour
const cc = new Map();
export const rgb = h => { let v = cc.get(h); if (!v) { const s = h.replace('#', ''); const n = parseInt(s.length === 3 ? s.split('').map(c => c + c).join('') : s, 16); v = [n >> 16 & 255, n >> 8 & 255, n & 255]; cc.set(h, v); } return v; };
export const rgba = (h, a = 1) => { const c = rgb(h); return `rgba(${c[0]},${c[1]},${c[2]},${a})`; };
export const mix = (a, b, t) => { const x = rgb(a), y = rgb(b); t = clamp(t); return '#' + [0, 1, 2].map(i => Math.round(lerp(x[i], y[i], t)).toString(16).padStart(2, '0')).join(''); };

// ---------- paths
/** smooth closed/open curve through points; a point [x,y,1] is a sharp corner */
export function curve(p, pts, closed = true, k = 1, move = true) {
  const n = pts.length, g = i => closed ? pts[(i + n) % n] : pts[clamp(i, 0, n - 1)];
  if (move) p.moveTo(pts[0][0], pts[0][1]);
  const m = closed ? n : n - 1;
  for (let i = 0; i < m; i++) {
    const a = g(i - 1), b = g(i), c = g(i + 1), d = g(i + 2), kb = b[2] ? 0 : k / 6, kc = c[2] ? 0 : k / 6;
    p.bezierCurveTo(b[0] + (c[0] - a[0]) * kb, b[1] + (c[1] - a[1]) * kb, c[0] - (d[0] - b[0]) * kc, c[1] - (d[1] - b[1]) * kc, c[0], c[1]);
  }
  if (closed) p.closePath();
  return p;
}
export const blob = (pts, k = 1) => curve(new Path2D(), pts, true, k);
export const line = (pts, k = 1) => curve(new Path2D(), pts, false, k);
export const poly = pts => { const p = new Path2D(); pts.forEach((q, i) => i ? p.lineTo(q[0], q[1]) : p.moveTo(q[0], q[1])); p.closePath(); return p; };
export const ell = (cx, cy, rx, ry = rx, rot = 0, a0 = 0, a1 = TAU) => { const p = new Path2D(); p.ellipse(cx, cy, max(rx, .01), max(ry, .01), rot, a0, a1); p.closePath(); return p; };
export const rr = (x, y, w, h, r = 10) => { const p = new Path2D(); addRR(p, x, y, w, h, r); return p; };
export function addRR(p, x, y, w, h, r) { r = min(r, abs(w) / 2, abs(h) / 2); p.moveTo(x + r, y); p.lineTo(x + w - r, y); p.quadraticCurveTo(x + w, y, x + w, y + r); p.lineTo(x + w, y + h - r); p.quadraticCurveTo(x + w, y + h, x + w - r, y + h); p.lineTo(x + r, y + h); p.quadraticCurveTo(x, y + h, x, y + h - r); p.lineTo(x, y + r); p.quadraticCurveTo(x, y, x + r, y); p.closePath(); }
/** rounded-corner polygon */
export function rpoly(pts, r = 10) { const p = new Path2D(), n = pts.length; for (let i = 0; i < n; i++) { const a = pts[(i + n - 1) % n], b = pts[i], c = pts[(i + 1) % n]; const l1 = Math.hypot(a[0] - b[0], a[1] - b[1]), l2 = Math.hypot(c[0] - b[0], c[1] - b[1]), q = min(b[2] ?? r, l1 / 2, l2 / 2); const p1 = [b[0] + (a[0] - b[0]) / l1 * q, b[1] + (a[1] - b[1]) / l1 * q], p2 = [b[0] + (c[0] - b[0]) / l2 * q, b[1] + (c[1] - b[1]) / l2 * q]; i ? p.lineTo(...p1) : p.moveTo(...p1); p.quadraticCurveTo(b[0], b[1], ...p2); } p.closePath(); return p; }

export function spline(ctrl, n) { const out = [], m = ctrl.length - 1; const g = i => ctrl[clamp(i, 0, m)]; for (let i = 0; i <= n; i++) { const u = i / n * m, j = min(Math.floor(u), m - 1), f = u - j, a = g(j - 1), b = g(j), c = g(j + 1), d = g(j + 2); const h = k => .5 * (2 * b[k] + (c[k] - a[k]) * f + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * f * f + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * f * f * f); out.push([h(0), h(1)]); } return out; }
/** tapered tube along control points with radii (rounded caps) */
export function limb(ctrl, rad, n = 18) {
  if (ctrl.length === 3 && n > 9) { const [a, e, b] = ctrl, m = (p, q, t) => [lerp(p[0], q[0], t), lerp(p[1], q[1], t)]; ctrl = [a, m(a, e, .36), m(m(a, e, .72), m(e, b, .28), .5), m(e, b, .64), b]; if (rad.length === 3) rad = [rad[0], lerp(rad[0], rad[1], .5), rad[1], lerp(rad[1], rad[2], .5), rad[2]]; n = 40; }
  const c = spline(ctrl, n), p = new Path2D(), L = [], R = [], m = rad.length - 1;
  const rr_ = i => { const u = i / n * m, j = min(Math.floor(u), m - 1); return lerp(rad[j], rad[j + 1], E.s(u - j)); };
  let a0, a1;
  for (let i = 0; i <= n; i++) { const a = c[max(i - 1, 0)], b = c[min(i + 1, n)], an = Math.atan2(b[1] - a[1], b[0] - a[0]), r = rr_(i); if (!i) a0 = an; if (i === n) a1 = an; L.push([c[i][0] + cos(an - PI / 2) * r, c[i][1] + sin(an - PI / 2) * r]); R.push([c[i][0] + cos(an + PI / 2) * r, c[i][1] + sin(an + PI / 2) * r]); }
  p.moveTo(...L[0]); for (let i = 1; i <= n; i++) p.lineTo(...L[i]);
  p.arc(c[n][0], c[n][1], rr_(n), a1 - PI / 2, a1 + PI / 2);
  for (let i = n; i >= 0; i--) p.lineTo(...R[i]);
  p.arc(c[0][0], c[0][1], rr_(0), a0 + PI / 2, a0 + PI * 1.5); p.closePath();
  return p;
}
/** two-bone IK; returns joint */
export function ik(a, b, l1, l2, flip = 1) { let dx = b[0] - a[0], dy = b[1] - a[1], d = Math.hypot(dx, dy) || .001; const D = min(d, (l1 + l2) * .999); const k = (l1 * l1 - l2 * l2 + D * D) / (2 * D), h = Math.sqrt(max(l1 * l1 - k * k, 0)); dx /= d; dy /= d; return [a[0] + dx * k - dy * h * flip, a[1] + dy * k + dx * h * flip]; }

/** merge paths into one outline (no seams, one rim) */
export const union = ps => { const u = new Path2D(ps[0]); for (let i = 1; i < ps.length; i++) u.op(ps[i], PathOp.Union); return u; };
export const cut = (a, b) => new Path2D(a).op(b, PathOp.Difference);
/** move/rotate/scale a path */
export const xf = (p, dx, dy, rot = 0, sx = 1, sy = sx) => { const c = cos(rot), s = sin(rot); return new Path2D(p).transform(new DOMMatrix([c * sx, s * sx, -s * sy, c * sy, dx, dy])); };

// ---------- paint
export function air(x, cx, cy, r, col, a = 1, sx = 1, sy = 1, rot = 0, op) {
  if (a <= .003 || r <= 0) return;
  x.save(); if (op) x.globalCompositeOperation = op; x.translate(cx, cy); if (rot) x.rotate(rot); x.scale(sx, sy);
  const g = x.createRadialGradient(0, 0, 0, 0, 0, r); g.addColorStop(0, rgba(col, a)); g.addColorStop(.3, rgba(col, a * .78)); g.addColorStop(.62, rgba(col, a * .3)); g.addColorStop(.85, rgba(col, a * .06)); g.addColorStop(1, rgba(col, 0));
  x.fillStyle = g; x.fillRect(-r, -r, 2 * r, 2 * r); x.restore();
}
export const glow = (x, cx, cy, r, col, a = 1, sx = 1, sy = 1, rot = 0) => air(x, cx, cy, r, col, a, sx, sy, rot, 'screen');
export const add = (x, cx, cy, r, col, a = 1, sx = 1, sy = 1, rot = 0) => air(x, cx, cy, r, col, a, sx, sy, rot, 'lighter');
export function lin(x, x0, y0, x1, y1, stops) { const g = x.createLinearGradient(x0, y0, x1, y1); stops.forEach((s, i) => Array.isArray(s) ? g.addColorStop(s[0], s[2] === undefined ? s[1] : rgba(s[1], s[2])) : g.addColorStop(i / (stops.length - 1), s)); return g; }
export function rad(x, cx, cy, r0, r1, stops) { const g = x.createRadialGradient(cx, cy, r0, cx, cy, r1); stops.forEach((s, i) => Array.isArray(s) ? g.addColorStop(s[0], s[2] === undefined ? s[1] : rgba(s[1], s[2])) : g.addColorStop(i / (stops.length - 1), s)); return g; }
/** fill a path with airbrush shading inside it.
 * o.lo:[dx,dy,col] cel shadow band on the far side, o.rim:[dx,dy,col] light edge, o.rim2 second brighter edge, o.sh:[[cx,cy,r,col,a,sx,sy,rot]], o.draw(ctx) */
export function paint(x, path, fill, o) {
  if (!o) { x.fillStyle = fill; x.fill(path); return; }
  const bands = [o.rim2, o.rim, o.lo].filter(Boolean);
  x.fillStyle = bands.length ? bands[0][2] : fill; x.fill(path); x.save(); x.clip(path);
  bands.forEach((q, i) => { x.translate(q[0], q[1]); x.clip(path); x.translate(-q[0], -q[1]); x.fillStyle = i + 1 < bands.length ? bands[i + 1][2] : fill; x.fillRect(-6000, -6000, 12000, 12000); });
  if (o.sh) for (const s of o.sh) air(x, ...s);
  if (o.draw) o.draw(x);
  x.restore();
}
export function stroke(x, path, col, w, cap = 'round') { x.strokeStyle = col; x.lineWidth = w; x.lineCap = cap; x.lineJoin = 'round'; x.stroke(path); }
export const at = (x, px, py, fn, s = 1, r = 0, sy) => { x.save(); x.translate(px, py); if (r) x.rotate(r); if (s !== 1 || sy !== undefined) x.scale(s, sy ?? s); fn(x); x.restore(); };
export const alpha = (x, a, fn) => { if (a <= .004) return; x.save(); x.globalAlpha *= clamp(a); fn(x); x.restore(); };
export const op = (x, mode, fn) => { x.save(); x.globalCompositeOperation = mode; fn(x); x.restore(); };

// ---------- camera, layers, caches
export function cam(x, { x: cx = W / 2, y: cy = H / 2, z = 1, r = 0 }, fn) { x.save(); x.translate(W / 2, H / 2); if (r) x.rotate(r); x.scale(z, z); x.translate(-cx, -cy); fn(x); x.restore(); }
const pool = [];
/** draw onto a temp layer sharing the current transform, optionally post-process, then composite */
export function layer(x, fn, { a = 1, mode = 'source-over', post, blur = 0 } = {}) {
  const c = pool.pop() || createCanvas(W, H), l = c.getContext('2d'); l.setTransform(1, 0, 0, 1, 0, 0); l.globalAlpha = 1; l.globalCompositeOperation = 'source-over'; l.clearRect(0, 0, W, H);
  const m = x.getTransform(); l.save(); l.setTransform(m.a, m.b, m.c, m.d, m.e, m.f); fn(l); if (post) post(l); l.restore();
  x.save(); x.setTransform(1, 0, 0, 1, 0, 0); x.globalAlpha = a; x.globalCompositeOperation = mode; if (blur) x.filter = `blur(${blur}px)`; x.drawImage(c, 0, 0); x.restore(); pool.push(c);
}
const store = new Map();
/** render once, reuse: returns canvas of w*h logical px at scale s */
export function cached(key, w, h, fn, s = 1) { let c = store.get(key); if (!c) { c = createCanvas(Math.ceil(w * s), Math.ceil(h * s)); const l = c.getContext('2d'); l.scale(s, s); fn(l, w, h); c.lw = w; c.lh = h; store.set(key, c); } return c; }
export const img = (x, c, px = 0, py = 0, w = c.lw, h = c.lh) => x.drawImage(c, px, py, w, h);
export function blurred(key, src, r) { return cached(key, src.lw + r * 6, src.lh + r * 6, l => { l.filter = `blur(${r}px)`; l.drawImage(src, r * 3, r * 3, src.lw, src.lh); l.filter = 'none'; }); }

// ---------- finishing: paper grain, bloom, vignette
function paper() { return cached('paper', W, H, (l) => { const d = l.createImageData(W, H), r = rng(7), o = d.data; const lw = 97, lh = 55, g = Array.from({ length: lw * lh }, () => r()), g2 = Array.from({ length: 385 * 217 }, () => r()); const smp = (G, gw, u, v) => { const i = u | 0, j = v | 0, f = u - i, h = v - j, a = G[j * gw + i], b = G[j * gw + i + 1], c = G[(j + 1) * gw + i], e = G[(j + 1) * gw + i + 1]; return a + (b - a) * f + (c - a) * h + (a - b - c + e) * f * h; };
  let prev = 0; for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const n1 = smp(g, lw, x / 20.2, y / 20.2) - .5, n2 = smp(g2, 385, x / 5.01, y / 5.01) - .5; prev = prev * .45 + (r() - .5) * .8; const v = 128 + n1 * 26 + n2 * 22 + prev * 34; const i = (y * W + x) * 4; o[i] = o[i + 1] = o[i + 2] = v; o[i + 3] = 255; } l.putImageData(d, 0, 0); }); }
function vig() { return cached('vig', W, H, l => { l.fillStyle = rad(l, W / 2, H / 2 - 20, H * .42, H * 1.12, [[0, '#ffffff'], [.55, '#e9e4f6'], [1, '#8d83c4']]); l.fillRect(0, 0, W, H); }); }
const bc = createCanvas(W / 4, H / 4), bx = bc.getContext('2d'), bc2 = createCanvas(W / 4, H / 4), bx2 = bc2.getContext('2d');
export function finish(x, c, { bloom = .13, vignette = 1, grain = .13 } = {}) {
  x.save(); x.setTransform(1, 0, 0, 1, 0, 0);
  if (bloom) { bx.globalCompositeOperation = 'source-over'; bx.drawImage(c, 0, 0, W / 4, H / 4); bx.globalCompositeOperation = 'multiply'; bx.drawImage(c, 0, 0, W / 4, H / 4); bx.drawImage(c, 0, 0, W / 4, H / 4); bx2.clearRect(0, 0, W / 4, H / 4); bx2.filter = 'blur(9px)'; bx2.drawImage(bc, 0, 0); bx2.filter = 'none'; x.globalCompositeOperation = 'screen'; x.globalAlpha = bloom; x.drawImage(bc2, 0, 0, W, H); }
  if (vignette) { x.globalCompositeOperation = 'multiply'; x.globalAlpha = vignette; x.drawImage(vig(), 0, 0); }
  if (grain) { x.globalCompositeOperation = 'overlay'; x.globalAlpha = grain; x.drawImage(paper(), 0, 0); }
  x.restore();
}
