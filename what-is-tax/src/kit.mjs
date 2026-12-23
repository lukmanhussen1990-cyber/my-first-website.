// Shared staging: keyframes, camera helpers, stone walls, rooms.
import * as L from './lib.mjs';
import * as P from './props.mjs';
const { W, H, PI, TAU, Path2D, blob, line, ell, rr, poly, rpoly, limb, paint, air, glow, add, stroke, at, alpha, layer, lerp, clamp, seg, ez, E, sin, cos, abs, max, min, mix, rgba, lin, rad, hash, rng, noise, cached, img, createCanvas } = L;
/** keyframes: [[t,value|[values],ease?],...] */
export const kf = (t, ks, e = E.ioq) => { if (t <= ks[0][0]) return ks[0][1]; for (let i = 1; i < ks.length; i++) if (t < ks[i][0]) { const a = ks[i - 1], b = ks[i], f = (b[2] || e)(seg(t, a[0], b[0])); return Array.isArray(a[1]) ? a[1].map((q, j) => lerp(q, b[1][j], f)) : lerp(a[1], b[1], f); } return ks[ks.length - 1][1]; };
export const shakeAt = (t, a, amp = 12, d = 7) => t < a ? [0, 0] : [noise(t * 26, 1) * amp * Math.exp(-(t - a) * d), noise(t * 26, 2) * amp * Math.exp(-(t - a) * d)];
/** run fn with the world transform while inside a nested one */
export const inWorld = (x, M, fn) => { x.save(); x.setTransform(M.a, M.b, M.c, M.d, M.e, M.f); fn(x); x.restore(); };
/** unit square -> quad homography. q = [tl,tr,br,bl] */
export function homog(q) { const [p0, p1, p2, p3] = q, sx = p0[0] - p1[0] + p2[0] - p3[0], sy = p0[1] - p1[1] + p2[1] - p3[1], dx1 = p1[0] - p2[0], dx2 = p3[0] - p2[0], dy1 = p1[1] - p2[1], dy2 = p3[1] - p2[1], den = dx1 * dy2 - dx2 * dy1, g = (sx * dy2 - dx2 * sy) / den, h = (dx1 * sy - sx * dy1) / den, a = p1[0] - p0[0] + g * p1[0], b = p3[0] - p0[0] + h * p3[0], d = p1[1] - p0[1] + g * p1[1], e = p3[1] - p0[1] + h * p3[1]; return (u, v) => { const w = g * u + h * v + 1; return [(a * u + b * v + p0[0]) / w, (d * u + e * v + p0[1]) / w]; }; }
/** stone blocks filling a quad; rows of varying blocks with bevel + soft light. drawn in a cached full-frame canvas */
export function stones(x, quad, { rows = 7, cols = 7, seed = 1, base = '#1d1452', pal = ['#2c1f6e', '#33237a', '#271b63', '#3a2678'], hi = '#4a35a0', gap = .06, wob = .25, r = 18 } = {}) {
  const h = homog(quad), R = rng(seed); x.fillStyle = base; x.fill(poly([h(0, 0), h(1, 0), h(1, 1), h(0, 1)]));
  for (let j = 0; j < rows; j++) { let u = -(R() * .8 + (j % 2) * .5) / cols; const v0 = (j + gap / 2) / rows, v1 = (j + 1 - gap / 2) / rows; while (u < 1) { const w = (.75 + R() * wob * 2) / cols, a = max(u + gap / cols / 2, 0), b = min(u + w - gap / cols / 2, 1); u += w; if (b - a < .02) continue; const c = pal[Math.floor(R() * pal.length)], pts = [h(a, v0), h(b, v0), h(b, v1), h(a, v1)], sz = Math.hypot(pts[0][0] - pts[2][0], pts[0][1] - pts[2][1]); const p = rpoly(pts, min(r, sz * .16)); paint(x, p, c, { rim: [0, max(1.5, sz * .012), mix(c, hi, .42)], sh: [[pts[0][0], pts[0][1], sz * .6, hi, .16], [pts[2][0], pts[2][1], sz * .7, base, .5]] }); } }
}
/** dark purple room with shelf silhouettes */
export function room(x) { const c = cached('room', W, H, l => { l.fillStyle = lin(l, 0, 0, W, H, ['#1a0c62', '#2a1272', '#3a1a78']); l.fillRect(0, 0, W, H); air(l, 1150, 520, 900, '#5a2a8e', .6); const s = '#1b0c5a';
    const shelf = (X, Y, w) => { l.fillStyle = s; l.fillRect(X, Y, w, 26); };
    shelf(0, 250, 330); shelf(0, 560, 330); shelf(1760, 470, 200); l.fillStyle = s; for (const [a, b, w, h] of [[14, 250, 34, 170], [54, 250, 40, 190], [100, 250, 28, 150], [10, 560, 40, 180], [58, 560, 30, 160], [96, 560, 44, 200], [148, 560, 26, 150]]) l.fillRect(a, b - h, w, h);
    l.fill(ell(236, 178, 60, 62)); l.fill(rr(208, 100, 56, 30, 8)); l.fill(ell(250, 500, 46, 56)); l.fill(rr(1800, 380, 70, 92, 14)); l.fill(ell(1835, 360, 44, 40)); }); img(x, c, -120, -70, W * 1.13, H * 1.13); }
/** round lamp-lit table with a thick rounded edge and legs */
export function table(x, { cx = 970, y = 905, rx = 940, ry = 50, th = 86, lx = 1180, a = 1 } = {}) {
  for (const s of [-1, 1]) { x.fillStyle = '#1c0d4a'; x.fill(rpoly([[cx + s * rx * .86 - 44, y + th], [cx + s * rx * .86 + 44, y + th], [cx + s * rx * .9 + 34, y + th + 300], [cx + s * rx * .9 - 34, y + th + 300]], 8)); }
  x.fillStyle = '#1a0c46'; x.fillRect(cx - rx * .68, y + th + 20, rx * 1.36, 40);
  const f = new Path2D(); f.moveTo(cx - rx, y); f.lineTo(cx - rx + 2, y + th - 26); f.quadraticCurveTo(cx - rx + 6, y + th + 6, cx - rx + 70, y + th + 14); f.quadraticCurveTo(cx, y + th + 54, cx + rx - 70, y + th + 14); f.quadraticCurveTo(cx + rx - 6, y + th + 6, cx + rx - 2, y + th - 26); f.lineTo(cx + rx, y); f.closePath();
  paint(x, f, lin(x, cx - rx, 0, cx + rx, 0, ['#2c1450', '#43205c', '#5a2a5e', '#4a2258', '#2c1450']), { sh: [[lx, y + 60, 560, '#8a3a56', .55 * a, 1, .4], [cx, y + th + 70, 900, '#170a3e', .85, 1, .13]] });
  paint(x, ell(cx, y, rx, ry), lin(x, cx - rx, 0, cx + rx, 0, ['#4a2350', '#7c3550', '#b8573f', '#b0503e', '#6c2f4c']), { rim: [0, 4, '#d9805a'], sh: [[lx, y - 4, 760, '#ff9d50', .95 * a, 1, .085], [lx, y - 4, 360, '#ffcf7c', .85 * a, 1, .11], [cx - rx, y, 420, '#33164a', .75, 1, .2]] });
}
/** a nervous little piggy bank. origin: feet, ~210 wide */
export function piggy(x, { t = 0, look = [0, 0], scared = 0, bl = 0 } = {}) {
  const j = scared ? sin(t * 46) * 1.6 * scared : 0; x.save(); x.translate(j, 0);
  for (const [a, c] of [[-46, '#0f6f8a'], [40, '#0f6f8a'], [-66, '#1690a0'], [60, '#1690a0']]) paint(x, rr(a - 15, -34, 30, 36, 9), c);
  stroke(x, new Path2D('M92 -86 C116 -92 120 -112 104 -114 C92 -114 94 -98 110 -96'), '#1690a0', 8);
  const B = blob([[-104, -84], [-86, -132], [-30, -158], [36, -152], [88, -118], [98, -72], [70, -28], [0, -16], [-66, -26]]); paint(x, B, lin(x, -90, -150, 90, -20, ['#3fd0c4', '#1fa8b0', '#12768f']), { rim: [-4, 5, '#9ff0d8'], sh: [[-40, -128, 70, '#7ce8d6', .55], [70, -40, 110, '#0c5a7c', .7]] });
  paint(x, rpoly([[-68, -138, 8], [-78, -182, 10], [-36, -158, 8]], 8), '#27b5b6', { sh: [[-60, -150, 30, '#0f7d92', .7]] }); paint(x, rr(4, -158, 46, 9, 4), '#0b4e6c');
  paint(x, ell(-94, -82, 25, 29), '#5fe0d0', { rim: [2, 3, '#b8f7e2'], sh: [[-84, -66, 30, '#1a9aa6', .6]] }); x.fillStyle = '#0c5a76'; x.fill(ell(-101, -84, 4, 8)); x.fill(ell(-88, -84, 4, 8));
  const e = 1 + scared * .3; for (const a of [-52, -20]) { x.fillStyle = '#fff3e0'; x.save(); x.beginPath(); x.ellipse(a, -106, 13 * e, max(1, 14 * e * (1 - bl)), 0, 0, TAU); x.fill(); x.clip(); x.fillStyle = '#0c1a5c'; x.beginPath(); x.ellipse(a + look[0] * 6, -106 + look[1] * 6, 6.5, 8, 0, 0, TAU); x.fill(); x.restore(); } if (scared) { x.fillStyle = '#c9f7ff'; x.fill(ell(22, -120 + (t * 40 % 26), 5, 8)); } x.restore();
}
/** stacked flat coins; n may be fractional; off(i) → [dx,dy,rot] */
export const stack = (x, px, py, n, r = 70, off = () => [0, 0, 0], th = .3, sq = .36) => { for (let i = 0; i < n; i++) { const [dx, dy, ro] = off(i), j = hash(i * 2.7 + 3) - .5; P.flat(x, px + j * r * .12 + dx, py - i * r * th - r * th * .6 + dy, r, sq, ro || 0, th); } };
/** soft light column (lamp) */
export const beam = (x, ax, ay, aw, bx, by, bw, col = '#ff9c5a', a = .42) => { x.save(); x.globalCompositeOperation = 'screen'; const g = lin(x, ax, ay, bx, by, [[0, col, a], [.55, col, a * .5], [1, col, a * .12]]); x.fillStyle = g; x.beginPath(); x.moveTo(ax - aw, ay); x.lineTo(ax + aw, ay); x.lineTo(bx + bw, by); x.lineTo(bx - bw, by); x.closePath(); x.fill(); x.restore(); };
/** darken the whole frame */
export const dim = (x, col, a) => { if (a <= .003) return; x.save(); x.setTransform(1, 0, 0, 1, 0, 0); x.fillStyle = rgba(col, a); x.fillRect(0, 0, W, H); x.restore(); };
/** out-of-focus dark foreground shape */
export const fore = (key, path, col, r = 16) => cached('fore' + key, W, H, l => { l.filter = `blur(${r}px)`; l.fillStyle = col; l.fill(path); l.filter = 'none'; });
/** blurred coin close to the lens */
export const nearCoin = (x, px, py, r, spin, tilt, a = 1) => { const k = Math.round(abs(cos(spin)) * 6), c = cached('nc' + k + (sin(spin) > 0 ? 'a' : 'b'), 400, 400, l => { l.filter = 'blur(12px)'; P.coin(l, 200, 200, 130, (k === 6 ? 0 : Math.acos(max(k, .5) / 6)) * (sin(spin) > 0 ? 1 : -1), 0); l.filter = 'none'; }); x.save(); x.globalAlpha *= a; x.translate(px, py); x.rotate(tilt); x.drawImage(c, -r * 1.54, -r * 1.54, r * 3.08, r * 3.08); x.restore(); };
/** neon outline: glow + core */
export const neon = (x, path, col, w, a = 1, core = '#eaffff') => { x.save(); x.globalCompositeOperation = 'screen'; stroke(x, path, rgba(col, .16 * a), w * 5); stroke(x, path, rgba(col, .3 * a), w * 2.6); stroke(x, path, rgba(col, .9 * a), w * 1.2); stroke(x, path, rgba(core, .9 * a), w * .5); x.restore(); };
/** sky with pill clouds and stars, reference night */
export const night = (x, t, { top = '#120b45', mid = '#1f1259', low = '#4a1c7c', starsN = 80, clouds = 1, seed = 4 } = {}) => { P.fillSky(x, [top, mid, low]); if (starsN) P.stars(x, t, starsN, seed, W, H * .8, .9); if (clouds) { P.pills(x, 90 + t * 5, 130, 1, '#33217c', .75, 0); P.pills(x, 1480 - t * 4, 210, 1.05, '#33217c', .7, 1); P.pills(x, 1180 + t * 6, 60, .7, '#2c1c70', .7, 2); P.pills(x, 330 - t * 3, 420, .85, '#33217c', .55, 1); P.pills(x, 1560 + t * 3, 520, .8, '#3b2486', .5, 2); } };
