// S5 lights out · S6 fire · S7 too big for one
import * as L from '../lib.mjs';
import * as P from '../props.mjs';
import * as K from '../kit.mjs';
import { actor, swing, taper, GIRL, CAST } from '../cast.mjs';
const { W, H, PI, TAU, Path2D, blob, line, ell, rr, poly, rpoly, limb, paint, air, glow, add, stroke, at, alpha, layer, cam, lerp, clamp, seg, ez, E, pop, wob, pulse, sin, cos, abs, max, min, mix, rgba, lin, rad, hash, rng, noise, cached, img, union } = L;
const { kf, dim, shakeAt, neon } = K;

// ---------------------------------------------------------------- shared
/** flat licking flames with round bellies: outer red, orange, yellow, hot core. w wide, h tall, origin bottom centre */
export function fire(x, w, h, t, { n = 5, seed = 1, a = 1, glowA = .8 } = {}) {
  if (h < 4) return; if (glowA) glow(x, 0, -h * .35, max(w, h) * 1.25, '#ff7a2a', glowA * a);
  const lay = [['#f5302f', '#ff5a2c', 1], ['#ff6a26', '#ff9a2c', .76], ['#ffa52b', '#ffd048', .52], ['#ffe078', '#fff6cc', .29]], wd = w / n;
  x.save(); x.globalAlpha *= a;
  for (const [c1, c2, k] of lay) { const p = new Path2D();
    for (let i = 0; i < n; i++) { const u = n === 1 ? .5 : i / (n - 1), q = hash(i * 3.3 + seed), cx = lerp(-w / 2 + wd * .55, w / 2 - wd * .55, n === 1 ? .5 : u) * (.8 + .2 * k), hh = h * k * (.5 + .5 * Math.pow(sin((.12 + u * .76) * PI), .8) + (q - .5) * .34) * (1 + .11 * sin(t * (7 + q * 4) + i * 2 + seed)), r = wd * (.66 + q * .2) * (.36 + k * .64), s = r * (.75 * sin(t * 5.2 + i * 1.7 + seed) + .4 * sin(t * 9.3 + i * 2.4)), m = r * .3 * sin(t * 6.1 + i * 2.9 + seed), by = r * .46;
      p.moveTo(cx + s, -hh); p.bezierCurveTo(cx + s * .4 + r * .1, -hh * .76, cx + r * 1.2 + m, -hh * .56, cx + r * 1.02, -hh * .2); p.bezierCurveTo(cx + r * .96, by, cx - r * .96, by, cx - r * 1.02, -hh * .2); p.bezierCurveTo(cx - r * 1.16 + m, -hh * .5, cx - r * .36 + s * .3, -hh * .62, cx + s, -hh); p.closePath(); }
    if (n > 2) p.addPath(ell(0, -h * k * .08, w * .4 * (.6 + .4 * k), h * k * .16)); x.fillStyle = lin(x, 0, h * .05, 0, -h * k, [c2, mix(c1, c2, .4), c1]); x.fill(p, 'nonzero'); }
  // loose tongues breaking away
  for (let i = 0; i < n; i++) { const f = (t * (.9 + hash(i + seed) * .5) + hash(i * 5 + seed)) % 1, X = (hash(i * 2.1 + seed) - .5) * w * .8 + sin(f * 6 + i) * 14, Y = -h * (.66 + f * .72), r = min(h * .05, 26) * (1 - f) * (1 + hash(i)); x.fillStyle = i % 2 ? '#ff6a26' : '#ffb52e'; x.fill(blob([[X - r, Y], [X - r * .2, Y - r * 1.1], [X + sin(t * 8 + i) * r * .5, Y - r * 2.6, 1], [X + r, Y - r * .3], [X, Y + r * .9]])); }
  x.restore();
}
export function embers(x, cx, cy, w, h, t, n = 26, seed = 1) { x.save(); x.globalCompositeOperation = 'screen'; for (let i = 0; i < n; i++) { const f = (t * (.35 + hash(i + seed) * .4) + hash(i * 3.1 + seed)) % 1, X = cx + (hash(i * 1.9 + seed) - .5) * w + sin(f * 7 + i) * 34, Y = cy - f * h, r = (1.6 + hash(i * 7) * 3.4) * (1 - f * .6); x.fillStyle = rgba(i % 3 ? '#ffb84a' : '#ff7a3a', sin(min(1, f * 6) * PI / 2) * (1 - f)); x.beginPath(); x.arc(X, Y, r, 0, TAU); x.fill(); } x.restore(); }
/** big soft smoke column */
export function plume(x, px, py, s, t, { n = 11, c1 = '#3a1f5e', c2 = '#6a2f5e', a = .9, lean = 90, h = 620 } = {}) { for (let i = n - 1; i >= 0; i--) { const f = ((t * .16 + i / n) % 1), r = (44 + f * 130) * s, X = px + (sin(f * 6 + i * 2) * 26 + f * f * lean) * s, Y = py - f * h * s; x.fillStyle = rad(x, X - r * .2, Y + r * .35, r * .1, r * 1.05, [[0, mix(c2, '#ff8a4a', (1 - f) * .6), a * (1 - f)], [1, c1, a * (1 - f)]]); x.beginPath(); x.arc(X, Y, r, 0, TAU); x.fill(); } }
/** thin parallax skyline with windows. lit(i) 0..1 */
export function skyline(x, y, { n = 22, seed = 1, h = 190, col = '#2a1a6a', win = '#ffcf6a', lit = 1, x0 = -100, x1 = W + 100, wa = .8 } = {}) { const st = (x1 - x0) / n; for (let i = 0; i < n; i++) { const q = hash(i * 1.7 + seed), hh = h * (.35 + q * .8), X = x0 + i * st, w = st * (.8 + hash(i + seed) * .35); x.fillStyle = col; x.fillRect(X, y - hh, w, hh + 400); if (q > .6) x.fillRect(X + w * .3, y - hh - 22, w * .16, 30); if (lit > .01) for (let r = 0; r < hh / 26 - 1; r++) for (let c = 0; c < 3; c++) if (hash(i * 13 + r * 3.1 + c * 7.7 + seed) > .55) { x.fillStyle = rgba(win, wa * lit * (.4 + .6 * hash(i + r + c))); x.fillRect(X + w * (.16 + c * .27), y - hh + 14 + r * 26, w * .14, 10); } } }

// ---------------------------------------------------------------- S5
const LAMPS = [[-.47, 20.5], [-.305, 20.68], [-.115, 20.92], [.09, 21.18], [.285, 21.42], [.46, 21.62]];
function s5a(x, v) {
  const off = ez(v, 21.62, 21.78, t => t), night = 1 - off, on = T => v < T - .16 ? 1 : v < T ? (sin(v * 90) > 0 ? .9 : .15) : 0;
  const z = kf(v, [[17.75, 1.32], [20.4, 1.08], [22.15, 1.0]], E.ioq), CX = 960, CY = 2720, R = 1950;
  cam(x, { x: 960 + kf(v, [[17.75, 60], [22.15, 0]]), y: kf(v, [[17.75, 600], [20.6, 548], [22.15, 540]]), z }, x => {
    P.fillSky(x, [mix('#140c48', '#080520', off * .7), mix('#2a1464', '#100a38', off * .7), mix('#8a2a86', '#2a1258', off * .75)], 0, 900); P.stars(x, v, 120, 4, W, 760, .75 + off * .4);
    air(x, 960, 860, 1150, mix('#c0308e', '#3a1c74', off), .75, 1, .42);
    P.pills(x, 90 + v * 5, 120, 1, '#33217c', .75, 0); P.pills(x, 1480 - v * 4, 210, 1.05, '#33217c', .7, 1);
    P.bank(x, 850, 120, mix('#5a2590', '#22145a', off), mix('#3a1c78', '#160e44', off), 3, 12, -100, W + 100, 1.2);
    const on_ = fn => (th, s, r = R) => { x.save(); x.translate(CX, CY); x.rotate(th); x.translate(0, -r); x.scale(s, s); fn(x); x.restore(); }, put = (th, s, r, fn) => { x.save(); x.translate(CX, CY); x.rotate(th); x.translate(0, -r); x.scale(s, s); fn(x); x.restore(); };
    // hill
    x.fillStyle = rad(x, CX, CY, R - 420, R, [mix('#160d48', '#0a0628', off * .6), mix('#201458', '#100a3a', off * .6), mix('#3a2486', '#1a1050', off * .7)]); x.beginPath(); x.arc(CX, CY, R, 0, TAU); x.fill(); x.strokeStyle = mix('#7a3aa0', '#2c1c6a', off); x.lineWidth = 5; x.beginPath(); x.arc(CX, CY, R - 2, -PI * .75, -PI * .25); x.stroke();
    // bushes, houses
    [[-.52, 1.3], [-.36, 1], [-.16, .9], [.05, 1], [.145, .85], [.33, 1.1], [.5, 1.3]].forEach(([a, s], i) => put(a, s, R - 6, q => P.bush(q, 0, 0, 1, mix('#1f6a78', '#0f1f4a', off * .8), mix('#0f2f5a', '#0a0d34', off * .8))));
    const wl = c => mix(c, '#1a1250', off * .62), HS = [[-.395, 1.5, 1, ['#e8567a', '#ff8a8c', '#8a2a5e'], ['#5a3ad0', '#3a2496'], 1], [-.205, 1.34, 2, ['#21a0ac', '#56d0c4', '#14567e'], ['#ef6a3c', '#b32f45'], 2], [-.012, 1.72, 1, ['#f7a530', '#ffc95a', '#a8304a'], ['#ef4a3c', '#b32345'], 3], [.19, 1.36, 2, ['#c05ad0', '#e08ae0', '#5a2a8e'], ['#ffb13a', '#d9642a'], 4], [.385, 1.5, 1, ['#f2784a', '#ffa86a', '#8f2f4e'], ['#2aa5a0', '#155f7e'], 5]];
    HS.forEach(([a, s, f, c, r, id], i) => put(a, s, R - 4, q => { const lit = (fl, k) => { const T = 21.64 + hash(id * 3 + fl + k) * .1; return v < T ? 1 : 0; }; if (night > .02) glow(q, -20, -70, 210, '#ffae4a', .55 * night); P.house(q, { lit, t: v, floors: f, col: c.map(wl), roof: r.map(wl), smokeOn: 1 });
      if (i === 2 && v > 21.8) { const b = v > 22.0 && v < 22.07 ? .1 : 1; for (const e of [-11, 11]) { x.fillStyle = '#fff3df'; x.fill(ell(e, -56, 7.5, 9 * b)); x.fillStyle = '#0c1a5c'; x.fill(ell(e + kf(v, [[21.8, -3], [21.95, 3], [22.1, 0]]), -56, 3.4, 5 * b)); } } }));
    // road ring
    for (const [w, c] of [[118, mix('#0f0838', '#070420', off * .6)], [104, mix('#35236e', '#150d44', off * .7)]]) { x.strokeStyle = c; x.lineWidth = w; x.beginPath(); x.arc(CX, CY, R - 98, -PI * .75, -PI * .25); x.stroke(); }
    for (let i = -14; i < 15; i++) put(i * .04 + .02, 1, R - 98, q => { q.fillStyle = mix('#e8c06a', '#3a2c74', off * .85); q.fill(rr(-22, -3, 44, 6, 3)); });
    // walkers + car
    const stroll = (st, ph, o = {}) => q => at(q, 0, -214 * .34, w => actor(w, { style: st, t: v + ph, legs: 'walk', ph: v * 6.4 + ph, bob: -abs(sin(v * 6.4 + ph)) * 7, ...swing(v * 6.4 + ph, 1, .8), head: { look: [.7, -.1], seed: ph, mouth: 'smile', ...o } }), .34);
    put(-.262 + (v - 17.75) * .011, 1, R - 34, q => { at(q, -78, 0, stroll(CAST.gran, 2.2)); stroll(CAST.boy, 0, { mouth: 'talk' })(q); });
    put(.27 - (v - 17.75) * .012, 1, R - 34, q => { q.scale(-1, 1); stroll(CAST.curly, 4.1)(q); });
    LAMPS.forEach(([a, T]) => put(a, 1.12, R - 40, q => { q.save(); if (on(T) < .02 && v > T) glow(q, 62, -303, 26, '#ff9a4a', .5 * max(0, 1 - (v - T) * 4)); q.restore(); P.streetLamp(q, 0, 0, 1, on(T), a > 0 ? -1 : 1); }));
    { const c = kf(v, [[17.75, -.36], [20.3, .1], [22.15, .62]], t => t); put(c, 1.0, R - 128, q => { x.save(); x.globalCompositeOperation = 'screen'; x.fillStyle = lin(x, 100, 0, 560, 0, [[0, '#ffe9a8', .62], [1, '#ffe9a8', 0]]); x.beginPath(); x.moveTo(100, -46); x.lineTo(560, -110); x.lineTo(560, 40); x.lineTo(100, -26); x.fill(); x.restore();
      paint(q, rpoly([[-104, -58, 16], [-60, -62, 10], [-34, -106, 18], [44, -106, 18], [72, -60, 14], [108, -52, 18], [112, -12, 10], [-110, -12, 10]], 12), wl('#ff5a50'), { rim: [0, 5, wl('#ff9a7a')], sh: [[0, 0, 130, wl('#a3244e'), .7, 1.2, .5]] }); paint(q, rpoly([[-28, -96, 8], [2, -96, 4], [2, -62, 3], [-50, -62, 4]], 5), mix('#ffd98a', '#2a2070', off)); paint(q, rpoly([[12, -96, 4], [40, -96, 10], [58, -62, 5], [12, -62, 3]], 5), mix('#ffd98a', '#2a2070', off)); for (const a of [-62, 62]) { q.fillStyle = '#120a3a'; q.fill(ell(a, -10, 24, 24)); q.fillStyle = '#8f86c8'; q.fill(ell(a, -10, 10, 10)); } q.fillStyle = '#fff6cf'; q.fill(ell(106, -38, 8, 10)); }); }
    // near dark foliage
    x.drawImage(K.fore('s5', (() => { const p = new Path2D(); p.addPath(ell(120, 1130, 420, 170)); p.addPath(ell(1840, 1140, 460, 190)); p.addPath(ell(-20, 1010, 210, 150)); p.addPath(ell(1960, 1000, 220, 160)); return p; })(), '#0a0630', 10), 0, 0);
    P.dust(x, v, 18, 6, '#ffcf9a', .35 * night);
  });
  dim(x, '#05031c', .3 * off);
}
function s5b(x, v) { // the road stops at the front door
  const N = 13, X0 = 836, SW = 92, T = i => 22.24 + (N - 1 - i) * .072, open = ez(v, 23.08, 23.32, E.o), sh = shakeAt(v, 22.3, 7, 1.6), fall = v > T(0);
  const step = ez(v, 23.42, 23.66, E.ioq), tee = v > 23.62 ? sin((v - 23.62) * 17) * Math.exp(-(v - 23.62) * 1.6) : 0;
  cam(x, { x: 960 + kf(v, [[22.15, 60], [24.2, -40]]) + sh[0], y: 540 + sh[1], z: kf(v, [[22.15, 1.02], [24.2, 1.12]], t => t) }, x => {
    P.fillSky(x, ['#080626', '#130c44', '#2c1660']); P.stars(x, v, 110, 9, W, 800, .95); air(x, 1350, 760, 900, '#4a2090', .7, 1, .6); P.pills(x, 1180 + v * 4, 200, 1.05, '#241868', .7, 1); P.pills(x, 1560 - v * 4, 330, .8, '#241868', .6, 0);
    P.bank(x, 860, 150, '#33207a', '#1a1050', 8, 9, 700, W + 200, 1.2);
    // abyss
    x.fillStyle = lin(x, 0, 800, 0, 1080, [[0, '#120a44', 0], [.35, '#0c0838', .9], [1, '#04021a', 1]]); x.fillRect(780, 800, 1500, 500); P.bank(x, 1010, 90, '#241664', '#0e0838', 4, 12, 700, W + 200, .8);
    // ground under the house
    paint(x, rpoly([[-300, 760], [840, 760], [848, 800], [806, 900], [830, 980], [770, 1240], [-300, 1240]], 10), lin(x, 0, 760, 0, 1100, ['#3a2478', '#22145a', '#0e0838']), { rim: [-5, 7, '#6a3fa8'], sh: [[820, 820, 260, '#120a40', .7]] });
    for (let i = 0; i < 9; i++) paint(x, ell(90 + i * 88 + hash(i) * 40, 850 + hash(i * 3) * 190, 26 + hash(i * 5) * 26, 15 + hash(i * 7) * 14), '#2c1a68', { sh: [[90 + i * 88, 840, 40, '#4a3192', .5]] });
    // road slabs
    for (let i = N - 1; i >= 0; i--) { const d = v - T(i), px = X0 + i * SW; let y = 0, r = 0, dx = 0; if (d > 0) { y = 1500 * d * d + 20 * d; r = d * (hash(i) - .35) * 2.6; dx = d * 40 * (hash(i * 2) - .3); } else if (d > -.12) y = noise(v * 50, i) * 3; if (y > 700) continue;
      x.save(); x.translate(px + SW / 2 + dx, 790 + y); x.rotate(r); paint(x, rpoly([[-SW / 2, -30, 2], [SW / 2 + 1, -30, 2], [SW / 2 - 4 + hash(i) * 8, 30, 8], [6, 52 + hash(i) * 22, 8], [-SW / 2 + 5, 26, 8]], 4), '#2a1a66', { sh: [[0, 40, 60, '#120a40', .8]] }); paint(x, rr(-SW / 2, -32, SW + 1, 22, 2), '#4a3590'); if (i % 2) { x.fillStyle = '#f2c66a'; x.fillRect(-26, -28, 52, 6); }
      if (i === 6) { x.translate(0, -30); P.streetLamp(x, 0, 0, 1.75, 0, -1); } x.restore(); if (d > 0 && d < .5) P.burst(x, px + SW / 2, 800, d, { n: 7, sp: 230, g: 420, life: .5, r: 20, kind: 'dust', col: '#7a63c0', seed: i, a0: -PI, a1: 0 }); }
    // house front
    paint(x, rpoly([[-260, 60, 4], [700, 60, 4], [700, 764, 2], [-260, 764, 2]], 4), lin(x, -260, 0, 700, 0, ['#8a3a5a', '#c25a48', '#e07a3e']), { sh: [[700, 700, 420, '#8a2f56', .6], [420, 300, 380, '#ffb35a', .3]] });
    for (let j = 0; j < 9; j++) { x.strokeStyle = 'rgba(110,30,70,.35)'; x.lineWidth = 4; x.beginPath(); x.moveTo(-260, 130 + j * 76); x.lineTo(700, 130 + j * 76); x.stroke(); }
    paint(x, rpoly([[-300, 20], [760, 20], [740, 96], [-300, 96]], 10), '#c2304a', { rim: [0, 8, '#ff7a5c'], sh: [[700, 90, 300, '#6a1444', .7]] }); paint(x, rr(-260, 700, 962, 64, 2), '#7a2f5c');
    // window with a cat
    { const f = rr(60, 300, 230, 230, 18); paint(x, rr(40, 280, 270, 270, 24), '#8f2f4e'); paint(x, f, lin(x, 0, 300, 0, 530, ['#ffe08a', '#ffb84e']), { sh: [[175, 420, 130, '#fff3c0', .7]] }); x.save(); x.clip(f); at(x, 196, 534, q => { q.fillStyle = '#2a1450'; q.fill(blob([[-52, 0], [-46, -62], [-16, -92], [22, -86], [48, -44], [54, 0]])); q.fill(ell(-2, -112, 38, 32)); q.fill(poly([[-36, -124], [-32, -160], [-10, -138]])); q.fill(poly([[34, -124], [30, -160], [8, -138]])); const lk = fall ? .9 : .4; for (const e of [-14, 14]) { q.fillStyle = '#c9f07a'; q.fill(ell(e, -114, 9, v > 23.9 && v < 24 ? 1 : 10)); q.fillStyle = '#14082e'; q.fill(ell(e + lk * 4, -112, 3.4, 7)); } }); x.restore(); x.strokeStyle = '#8f2f4e'; x.lineWidth = 11; x.beginPath(); x.moveTo(175, 300); x.lineTo(175, 530); x.moveTo(60, 415); x.lineTo(290, 415); x.stroke(); paint(x, rr(26, 540, 298, 26, 8), '#e0704a'); }
    // doorway
    paint(x, rr(444, 312, 244, 452, 14), '#7a2450'); paint(x, rpoly([[466, 336, 16], [666, 336, 16], [666, 764, 0], [466, 764, 0]], 12), lin(x, 0, 336, 0, 764, ['#ffd06a', '#ffab4a']), { sh: [[566, 500, 220, '#fff0b8', .8]] });
    if (open > .02) { x.save(); x.globalCompositeOperation = 'screen'; x.fillStyle = lin(x, 640, 0, 1300, 0, [[0, '#ffc25a', .62 * open], [1, '#ffc25a', 0]]); x.beginPath(); x.moveTo(666, 340); x.lineTo(1330, 452); x.lineTo(1330, 800); x.lineTo(666, 760); x.fill(); x.restore(); }
    // girl steps out
    if (open > .15) { const gx = lerp(560, 786, step), back = ez(v, 23.95, 24.15, E.ioq); at(x, gx - back * 40, 762 - 214 * .7, q => actor(q, { t: v, footL: [-26, 199], footR: step > .1 ? [lerp(32, 112, step), lerp(199, 186 + tee * 20, step)] : [32, 199], toeR: step * .16, lean: .02 + step * .12 + tee * .2 - back * .2, rim: [4.5, 3.5, '#ffd08a'], head: { look: [.6, step > .2 ? .95 : .2], mouth: step > .5 ? 'o' : 'smile', mo: .9, open: step > .5 ? 1.2 : .9, brow: [step > .5 ? 1 : .3, 0], tilt: step * .1 + tee * .1, sway: tee * 34, seed: 7, noBlink: 1 },
        near: { to: step > .5 ? [-128 + cos(v * 19) * 34, -166 + sin(v * 19) * 46] : [-68, 24], elbow: step > .5 ? [-108, -106] : [-70, -46], hand: step > .5 ? 'open' : 'relax', rot: step > .5 ? -2.2 : 1.4 }, far: { to: step > .5 ? [146 + cos(v * 19 + 2) * 34, -172 + sin(v * 19 + 2) * 46] : [70, 24], elbow: step > .5 ? [112, -106] : [70, -46], hand: step > .5 ? 'open' : 'relax', rot: step > .5 ? -.9 : 1.3 } }), .7); }
    // the door leaf
    { const wd = lerp(200, -46, open), sk = open * 34; paint(x, rpoly([[466, 336, 10], [466 + wd, 336 - sk * (wd < 0 ? -1 : 1) * .4, 8], [466 + wd, 764 + sk * .5, 2], [466, 764, 2]], 8), lin(x, 466, 0, 666, 0, ['#1f8f9c', '#27a9ac', '#167088']), { rim: [0, 6, '#7ce0cf'], sh: [[466 + wd, 764, 240, '#0d4a70', .6]] }); if (wd > 60) { paint(x, rr(466 + wd * .16, 372, wd * .68, 130, 10), '#17788e'); paint(x, rr(466 + wd * .16, 540, wd * .68, 180, 10), '#17788e'); x.fillStyle = '#ffd05a'; x.fill(ell(466 + wd * .88, 560, 12 * wd / 200 + 2, 13)); } }
    paint(x, rr(430, 758, 412, 34, 8), '#8f5aa8', { rim: [0, 7, '#d9a0c8'], sh: [[820, 790, 180, '#3a1c70', .7]] });
    paint(x, blob([[470, 760], [480, 748], [650, 748], [664, 760], [650, 766], [486, 766]]), '#ff8a5a');
    if (v > 23.66 && v < 24.2) for (let i = 0; i < 3; i++) { const f = (v - 23.66 - i * .09); if (f > 0) paint(x, ell(850 + i * 14, 800 + f * f * 900, 9 - i * 2, 7), '#6a4fb0'); }
    P.dust(x, v, 20, 12, '#ffd9a0', .4);
  });
}
export const s5 = (x, v) => v < 22.15 ? s5a(x, v) : s5b(x, v);

// ---------------------------------------------------------------- S6
function pail(x, s, { tip = 0, water = 1, col = '#ff5a50' } = {}) { x.save(); x.scale(s, s); x.rotate(tip); stroke(x, line([[-38, -34], [-26, -84], [26, -84], [38, -34]]), '#d9c8f0', 7); paint(x, rpoly([[-42, -40, 4], [42, -40, 4], [30, 40, 8], [-30, 40, 8]], 6), lin(x, -42, 0, 42, 0, ['#ff8a6a', col, '#b3264e']), { rim: [0, 4, '#ffb08a'] }); paint(x, ell(0, -40, 43, 11), '#a3204a'); if (water) paint(x, ell(0, -37, 36, 7.5), '#58c8f0', { sh: [[-10, -39, 20, '#d8fbff', .8]] }); x.restore(); }
function s6a(x, v) {
  const f0 = ez(v, 25.05, 25.75, E.o), roar = ez(v, 26.32, 26.55, E.back), big = f0 * (.75 + .25 * roar + .16 * (roar > 0 ? wob(v, 26.32, 12, 4) : 0)), run = kf(v, [[24.75, -240], [25.72, 600, E.oq]]), stop = v > 25.72, toss = ez(v, 25.98, 26.12, E.o), sh = shakeAt(v, 26.34, 12, 5), day = 1 - f0;
  cam(x, { x: 960 + sh[0], y: 540 + sh[1], z: kf(v, [[24.2, 1.0], [26.45, 1.07]], t => t) }, x => {
    P.fillSky(x, [mix('#120b45', '#1c0b3a', f0), mix('#2a1568', '#5a1c5a', f0), mix('#5a2488', '#c03c4e', f0)], 0, 860); P.stars(x, v, 70, 14, W, 500, .7); air(x, 1330, 520, 1050, '#ff5a2e', .55 * f0); P.pills(x, 120 + v * 5, 170, 1, mix('#33217c', '#5a2468', f0), .7, 0); P.pills(x, 760 - v * 4, 90, .8, mix('#33217c', '#5a2468', f0), .6, 1);
    if (f0 > .05) plume(x, 1420, 330, 1.5, v, { a: .85 * f0, h: 560, lean: 190 });
    P.bank(x, 850, 120, mix('#4a2490', '#7a2a6a', f0), mix('#2c1a6a', '#3a1658', f0), 5, 11, -100, W + 100, 1.1);
    x.fillStyle = lin(x, 0, 800, 0, 1080, [mix('#2c1c74', '#5a2458', f0), '#140b42']); x.beginPath(); x.moveTo(-200, 880); x.quadraticCurveTo(960, 770, 2120, 880); x.lineTo(2120, 1300); x.lineTo(-200, 1300); x.fill(); if (f0) air(x, 1330, 850, 720, '#ff8a3a', .75 * f0, 1, .16);
    P.bush(x, 1010, 832, 1.7, mix('#1f6a78', '#7a3a4e', f0 * .6), '#12305e'); P.bush(x, 1690, 836, 1.9, mix('#1f6a78', '#7a3a4e', f0 * .6), '#12305e');
    // house: 3.1x
    const HX = 1360, HY = 836, S = 3.15; if (big > .05) { const bf = (px, py, w, h, s, n) => at(x, px, py, q => fire(q, w, h, v + s, { n, seed: s, glowA: .35 })); bf(HX + 330, HY - 300, 210, 330 * big, 5, 3); bf(HX + 190, HY - 520, 330, 330 * big, 8, 4); bf(HX - 330, HY - 330, 230, 330 * big, 9, 3); bf(HX - 200, HY - 500, 330, 380 * big, 3, 5); }
    at(x, HX, HY, q => P.house(q, { lit: 1, t: v, smokeOn: v < 25.2, col: ['#f08a30', '#ffbe55', '#93284a'], roof: ['#e8443a', '#9a1f42'] }), S);
    if (big > .05) { // front flames over roof line, windows, door
      const tf = (px, py, w, h, s, n = 3) => at(x, px, py, q => fire(q, w, h, v + s, { n, seed: s, glowA: .25 })); x.save(); x.beginPath(); x.rect(HX - 900, 0, 2400, HY - 68); x.clip(); tf(HX - 200, HY - 66, 124, 270 * big, 2); tf(HX, HY - 66, 124, 300 * big, 7); x.restore(); x.save(); x.beginPath(); x.rect(HX - 900, 0, 2400, HY - 398); x.clip(); tf(HX - 88, HY - 396, 112, 210 * big, 4); x.restore(); tf(HX + 262, HY + 4, 200, 170 * big, 6, 4); tf(HX - 372, HY + 8, 130, 110 * big, 11, 3); embers(x, HX, HY - 200, 760, 760, v, 34, 3); }
    // the girl and her tiny bucket
    const ph = v * 15, sk = stop ? wob(v, 25.72, 18, 7) : 0, px = run, G0 = { t: v, lean: stop ? -.02 + sk * .16 + (toss ? .16 * toss * (1 - ez(v, 26.2, 26.35)) : -.14 * ez(v, 25.84, 25.98)) : .2, legs: stop ? 'stand' : 'walk', ph, bob: stop ? 0 : -abs(sin(ph)) * 12, rim: [-4.5, 3.5, mix('#ff7a4a', '#ffb45a', f0)], head: { look: [.9, v > 25.1 ? -.3 : 0], mouth: v > 26.2 ? 'flat' : v > 25.95 ? 'grit' : 'o', mo: .9, brow: v > 26.2 ? [.4, .1] : v > 25.95 ? [.2, -.25] : [.9, .34], open: v > 25.1 && v < 26.2 ? 1.18 : .9, sway: stop ? sk * 40 : -30 + sin(ph) * 6, seed: 8, tilt: sk * .1, noBlink: v < 26.3, sh: [[540, 330, 170, '#ff9a4a', .5 * f0]] } };
    const pl = tip => w => at(w, 40, 52, q => pail(q, .92, { tip, water: tip < .9 }));
    const A = stop ? { near: { to: [lerp(-20, 96, toss), lerp(-22, -96, toss)], elbow: [lerp(-70, 20, toss), lerp(-56, -66, toss)], hand: 'hold', rot: .1 }, far: { to: [lerp(74, 168, toss), lerp(-26, -128, toss)], elbow: [lerp(96, 116, toss), lerp(-72, -84, toss)], hand: 'hold', rot: -.1, under: pl(toss * 1.35) } } : { ...swing(ph, 1, 1), far: { to: [130, -46 + sin(ph * 2) * 8], elbow: [92, -52], hand: 'hold', rot: 0, under: pl(sin(ph) * .2) } };
    P.shadow(x, px, 912, 130, 18, .6); at(x, px, 908 - 214 * .76, q => actor(q, { ...G0, ...A }), .76);
    if (stop && v < 26) for (let i = 0; i < 4; i++) { const d = v - 25.66; if (d > 0 && d < .5) paint(x, ell(px + 60 + d * 180 + i * 26, 906 - i * 9 - d * 30, 24 * (1 - d * 1.6) + i * 2, 16 * (1 - d * 1.6)), rgba('#c08aa8', .5 * (1 - d * 2))); }
    // a pathetic little splash
    if (v > 26.06 && v < 26.8) { const d = v - 26.06, arc = q => [px + 168 + 1180 * q, 790 - 560 * q + 1500 * q * q], k = min(d, .36); if (d < .42) { const a = max(0, k - .13), n = 8, pts = Array.from({ length: n }, (_, i) => { const q = lerp(a, k, i / (n - 1)), c = arc(q); return [c[0], c[1] + sin(i * 2 + v * 30) * 5]; }); x.fillStyle = '#2f9fe0'; x.fill(taper(pts, 46 * (1 - d), .1, .9)); x.fillStyle = '#7fdcff'; x.fill(taper(pts.map(([X, Y]) => [X + 4, Y - 7]), 24 * (1 - d), .1, .8)); for (let i = 0; i < 9; i++) { const q = max(0, d - hash(i) * .1), c = arc(q); x.fillStyle = i % 3 ? '#4fc3f0' : '#d8f8ff'; x.fill(ell(c[0] + (hash(i * 3) - .5) * 70, c[1] + (hash(i * 5) - .5) * 80 + q * 60, 8 - i * .5, 10 - i * .6)); } } if (d > .32) at(x, px + 545, 740, q => P.smoke(q, 0, 0, v * 2.2, 1.5, '#e8d8ff', .9 * (1 - seg(d, .5, .72)), 6)); }
    P.dust(x, v, 20, 3, '#ffb06a', .5);
  });
  x.save(); x.globalCompositeOperation = 'screen'; dim(x, '#ff5a1e', .1 * f0 * (.8 + .2 * sin(v * 21))); x.restore();
}
function s6b(x, v) { // deadpan close-up, thinking of a bigger bucket
  const fl = .75 + .25 * sin(v * 17) * sin(v * 7.3), th = [pop(v, 26.98, .25), pop(v, 27.1, .25), pop(v, 27.2, .42, 1.5)], sigh = ez(v, 26.55, 26.9) - ez(v, 27.05, 27.4), tip = ez(v, 27.95, 28.25, E.io), wet = ez(v, 28.1, 28.5);
  cam(x, { x: 960 + kf(v, [[26.45, -10], [28.75, 30]]), y: 540, z: kf(v, [[26.45, 1.02], [28.75, 1.1]], t => t) }, x => {
    P.fillSky(x, ['#1c0b3a', '#5a1c5a', '#c23e4c'], 0, 1000); air(x, 300, 700, 900, '#ff7a30', .8 * fl); plume(x, 330, 500, 2.0, v, { a: .7, h: 640, lean: 260 }); P.bank(x, 960, 150, '#6a2464', '#3a1450', 5, 10, -100, W + 100, 1.1); at(x, 150, 1010, q => fire(q, 760, 620, v, { n: 8, seed: 3, glowA: .8 })); embers(x, 420, 1000, 1300, 1000, v, 44, 8);
    at(x, 660, 842 + sigh * -12, q => actor(q, { t: v, lean: -.02, rim: [6, 3, '#ffb45a'], bob: sin(v * 2) * 3, head: { look: v > 27.15 ? [.85, -.75] : v > 26.8 ? [.1, .1] : [-.8, .1], open: v > 27.15 ? .92 : .62, mouth: v > 28.05 ? 'smirk' : 'flat', brow: v > 27.15 ? [.6, 0] : [-.1, 0], tilt: kf(v, [[26.45, .05], [27.1, .02], [27.4, -.07]]), soot: 1, seed: 11, sh: [[300, 330, 170, '#ff9a4a', .5 * fl]] },
      near: { to: [-76, -6], elbow: [-118, -44], hand: 'hold', rot: .1, itemRot: 0, under: w => at(w, 42, 66, e => pail(e, 1.05, { water: 0, tip: sin(v * 2.4) * .05 })) }, far: { to: [122, 24] } }), 1.6);
    // thought bubble
    const bub = (px, py, rx, ry, k) => { if (k <= .01) return; at(x, px, py, q => { q.fillStyle = rgba('#2a0c3a', .35); q.fill(ell(10, 16, rx, ry)); paint(q, ell(0, 0, rx, ry), '#fff1dc', { sh: [[rx * .5, ry * .7, rx, '#f0a8b8', .6]] }); }, k); };
    bub(1010, 660, 22, 20, th[0]); bub(1072, 578, 40, 36, th[1]);
    if (th[2] > .01) at(x, 1400, 330, q => { const c = new Path2D(); for (const [a, b, r] of [[-290, 20, 150], [-190, -120, 160], [10, -160, 180], [220, -110, 160], [320, 30, 150], [220, 150, 150], [10, 190, 160], [-190, 160, 150]]) { c.moveTo(a + r, b); c.arc(a, b, r + sin(v * 2 + a) * 4, 0, TAU); } c.rect(-290, -120, 600, 290); q.save(); q.translate(12, 20); q.fillStyle = 'rgba(42,12,58,.35)'; q.fill(c); q.restore(); q.fillStyle = '#fff1dc'; q.fill(c); q.save(); q.clip(c); air(q, 290, 290, 460, '#f0a8b8', .55); air(q, 0, -60, 420, '#bfeaf5', .55);
      // little burning house
      paint(q, ell(120, 262, 200, 24), '#c89ad0'); at(q, 130, 258, w => { if (wet < .95) at(w, -24, -84, e => fire(e, 200, 190 * (1 - wet), v, { n: 5, seed: 2, glowA: 0 })); P.house(w, { lit: 1, t: v, smokeOn: 0 }); if (wet < .9) at(w, 0, -20, e => fire(e, 60, 74 * (1 - wet), v, { n: 2, seed: 6, glowA: 0 })); if (wet > .5) P.smoke(w, -10, -190, v * 1.4, 1.3, '#a9b8e8', .8, 6); }, .9);
      // colossal bucket, tipped over the roof
      if (tip > .3) { const k = E.ioq(seg(tip, .3, 1)), Y = lerp(-60, 250, k), p = blob([[-20, -150], [40, -176], [96, -150], [120, -60], [136, min(Y, 90)], [150 + k * 60, Y, 1], [40, Y + 14 * k, 1], [0 - k * 30, Y, 1], [10, min(Y, 60)], [-6, -60]]); paint(q, p, lin(q, 0, -170, 0, 250, ['#a4ecff', '#45b8f0', '#2a86de']), { rim: [-7, 5, '#e6fbff'], draw: w => { for (let i = 0; i < 4; i++) { const X = 22 + i * 26; w.fillStyle = 'rgba(230,252,255,.55)'; w.fill(taper([[X - 8, -130 + (v * 700 + i * 90) % 220 - 60], [X, -60 + (v * 700 + i * 90) % 220 - 60], [X + 8, 10 + (v * 700 + i * 90) % 220 - 60]], 7)); } } }); if (k > .8) for (let i = 0; i < 9; i++) { const f = (v * 3 + i / 9) % 1; paint(q, ell(120 + (i - 4) * 44 + (i - 4) * f * 30, 250 - sin(f * PI) * 70, 9 * (1 - f * .4), 11 * (1 - f * .4)), '#8fe0fb'); } }
      at(q, -128, -96 + sin(v * 2.4) * 5, w => { w.rotate(-.06 + tip * 1.2); pail(w, 2.35, { water: 1, col: '#ff5a50' }); }); q.restore(); }, th[2]);
    P.dust(x, v, 24, 3, '#ffb06a', .6);
  });
}
export const s6 = (x, v) => v < 26.45 ? s6a(x, v) : s6b(x, v);

// ---------------------------------------------------------------- S7
/** suspension bridge geometry shared by the neon dream (S7) and the finished one (S17) */
export const BR = { l: 560, r: 1420, y0: 742, y1: 700, t1: 700, t2: 1270, top: 230 };
export function bridgePaths() { const { l, r, y0, y1, t1, t2, top } = BR, deck = X => lerp(y0, y1, (X - l) / (r - l)) - sin((X - l) / (r - l) * PI) * 26, cab = X => { if (X < t1) return lerp(y0 - 8, top, Math.pow((X - l + 40) / (t1 - l + 40), 1.15)); if (X > t2) return lerp(y1 - 8, top, Math.pow((r + 40 - X) / (r + 40 - t2), 1.15)); const u = (X - t1) / (t2 - t1) * 2 - 1; return lerp(deck(X) - 46, top, u * u); }; const L_ = []; const seg_ = (f, a, b, n) => { const p = []; for (let i = 0; i <= n; i++) { const X = lerp(a, b, i / n); p.push([X, f(X)]); } return p; };
  L_.push(seg_(deck, l - 30, r + 30, 30), seg_(X => deck(X) + 26, l - 30, r + 30, 30), seg_(cab, l - 40, t1, 12), seg_(cab, t1, t2, 34), seg_(cab, t2, r + 40, 12)); const tw = []; for (const t of [t1, t2]) for (const s of [-1, 1]) tw.push([[t + s * 26, deck(t) + 330], [t + s * 16, top - 24]]); for (const t of [t1, t2]) for (const h of [top + 40, top + 180, deck(t) - 90, deck(t) + 110]) tw.push([[t - 21, h], [t + 21, h]]); const hg = []; for (let X = l + 20; X < r; X += 30) if (abs(X - t1) > 22 && abs(X - t2) > 22) hg.push([[X, cab(X)], [X, deck(X)]]); return { main: L_, tw, hg, deck, cab }; }
const BP = bridgePaths();
const partial = (pts, k) => { const p = new Path2D(), n = pts.length - 1, m = n * clamp(k); p.moveTo(...pts[0]); for (let i = 1; i <= n; i++) { if (i <= m) p.lineTo(...pts[i]); else { const f = m - (i - 1); if (f > 0) p.lineTo(lerp(pts[i - 1][0], pts[i][0], f), lerp(pts[i - 1][1], pts[i][1], f)); break; } } return p; };
export function canyon(x, v, { sky = ['#0c0a3c', '#1c1260', '#3c1e86', '#7a2f92'], cl = '#2a1b6e', cd = '#0f0a38', rim = '#7a52c8', mist = '#5a3ab0', star = 1 } = {}) {
  P.fillSky(x, sky, 0, 900); if (star) P.stars(x, v, 110, 17, W, 640, star);
  x.fillStyle = mix(sky[2], sky[3], .4); x.fill(blob([[-100, 720, 1], [160, 560], [420, 640], [700, 520], [980, 630], [1260, 500], [1560, 620], [1840, 540], [2050, 700, 1], [2050, 1200, 1], [-100, 1200, 1]])); air(x, 960, 760, 1100, mist, .7, 1, .32);
  const cliff = (pts, s) => paint(x, rpoly(pts, 16), lin(x, 0, 700, 0, 1100, [cl, mix(cl, cd, .55), cd]), { rim: [s * 7, 9, rim], sh: [[pts[2][0], 860, 260, cd, .55]] });
  cliff([[1390, 700], [2200, 676], [2200, 1300], [1500, 1300], [1470, 1010], [1420, 940], [1440, 840], [1384, 790]], 1); cliff([[-200, 748], [610, 742], [622, 812], [566, 880], [590, 960], [520, 1060], [500, 1300], [-200, 1300]], -1);
  for (const [a, b, w] of [[80, 860, 210], [330, 930, 150], [1560, 850, 200], [1700, 960, 180]]) stroke(x, line([[a, b], [a + w * .5, b + 8], [a + w, b - 4]]), rgba(cd, .5), 7); P.bank(x, 1030, 80, rgba(mist, .5), rgba(mist, .1), 3, 12, 420, 1620, .8); }
export function s7(x, v) {
  const d = ez(v, 29.75, 30.95, t => t), gl = .75 + .2 * sin(v * 4) + pulse(v, 30.9, 31, 31.05, 31.5) * .4, tag = ez(v, 31.02, 31.3, E.i), tw = v > 31.3 ? wob(v, 31.3, 8, 2.4) : 0, big = ez(v, 30.2, 31.0);
  cam(x, { x: kf(v, [[28.75, 560], [29.7, 640], [31.0, 960]]), y: kf(v, [[28.75, 660], [29.7, 620], [31.0, 540]]), z: kf(v, [[28.75, 2.0], [29.7, 1.75], [31.0, 1.0], [32.55, 1.04]]) }, x => {
    canyon(x, v); P.pills(x, 1240 + v * 5, 150, 1, '#33217c', .6, 0); P.pills(x, 140 - v * 3, 240, .9, '#33217c', .6, 1);
    // far town
    for (const [a, s, f, r] of [[1560, .62, 2, ['#5a3ad0', '#3a2496']], [1690, .72, 1, ['#ef6a3c', '#b32f45']], [1830, .66, 2, ['#2aa5a0', '#155f7e']]]) at(x, a, 690 - (a - 1390) * .03, q => { glow(q, 0, -80, 200, '#ffb04a', .5); P.house(q, { t: v, floors: f, roof: r }); }, s);
    // the dream bridge
    if (d > 0) { const col = '#38d6ff'; glow(x, 980, 520, 760, '#2a7aff', .5 * d * gl); BP.hg.forEach((h, i) => { const k = seg(d, .35 + i / BP.hg.length * .5, .5 + i / BP.hg.length * .5); if (k > 0) { x.save(); x.globalCompositeOperation = 'screen'; stroke(x, partial(h, k), rgba('#7ae8ff', .55 * gl), 2.4); x.restore(); } }); BP.tw.forEach((h, i) => { const k = seg(d, .1 + i * .02, .42 + i * .02); if (k > 0) neon(x, partial(h, k), col, 5, gl); }); BP.main.forEach((h, i) => { const k = seg(d, i * .1, .55 + i * .1); if (k > 0) { neon(x, partial(h, k), col, 6, gl); if (k < 1) { const p = h[Math.floor(k * (h.length - 1))]; P.spark(x, p[0], p[1], 34, 1, '#e8feff', v * 5); glow(x, p[0], p[1], 90, '#8aefff', .9); } } }); P.twinkle(x, v, 560, 220, 860, 520, 9 * d, 5, 18, '#d6fbff'); }
    // girl on the edge
    const up = ez(v, 29.7, 30.2), sad = ez(v, 31.45, 31.75), GX = 470, S = .44; P.shadow(x, GX, 746, 80, 11, .6); if (d > .2) air(x, GX + 30, 700, 150, '#38a8ff', .25 * d);
    const flip = v < 29.62 ? abs(sin((v - 28.75) * 7.2)) * 150 : 0;
    at(x, GX, 746 - 214 * S, q => actor(q, { t: v, lean: -.05 * up + .02, rim: d > .1 ? [-5, 3.4, mix('#ff8a5a', '#8ae8ff', d)] : 0, head: { look: v < 29.62 ? [.7, .4 - flip / 150] : sad > .4 ? [.35, .9] : [.8, -.85], tilt: -.14 * up + .2 * sad, mouth: v < 29.6 ? 'smile' : sad > .4 ? 'frown' : 'o', mo: .7, brow: sad > .4 ? [.1, .3] : [.8 * up, 0], open: .9 + .3 * up * (1 - sad), lidA: sad * .16, sway: -8 * up, seed: 12 },
      near: { to: [-66, 24], hand: 'relax', rot: 1.4 }, far: { to: [136, -70 + sad * 26], elbow: [98, -40], hand: 'flat', rot: -.2, item: w => at(w, 52, -26, e => P.coin(e, 0, -flip, 30, flip ? v * 16 : .35, 0)) } }), S);
    // price tag: a mountain of gold next to one small person
    if (tag > 0) at(x, 960, -90, q => { q.rotate(tw * .2 + sin(v * 1.6) * .02); q.translate(0, lerp(-620, 0, tag)); stroke(q, line([[0, -300], [0, 250]]), '#ffd27a', 7); q.translate(0, 236); q.save(); q.translate(14, 20); q.fillStyle = 'rgba(8,4,40,.45)'; q.fill(rpoly([[-60, -14], [60, -14], [250, 60], [250, 372], [-250, 372], [-250, 60]], 20)); q.restore(); const T = rpoly([[-60, -14], [60, -14], [250, 60], [250, 372], [-250, 372], [-250, 60]], 20); paint(q, T, lin(q, -250, 0, 250, 372, ['#fff6e2', '#ffe9c6', '#f6cfa6']), { rim: [0, 6, '#fffdf4'], draw: w => { w.fillStyle = 'rgba(240,160,130,.22)'; w.fill(poly([[-250, 372], [-250, 180], [60, 372]])); P.heapAt(w, P.heap('tag', 560, 330, 40, 6, u => Math.pow(max(0, cos(u * 1.5)), 1.25)), 30, 372, 440); at(w, -206, 366, e => { e.fillStyle = '#c0306a'; e.fill(ell(0, -58, 11, 12)); e.fill(blob([[-13, -42], [0, -46], [13, -42], [11, -14], [9, 0], [-9, 0], [-11, -14]])); }); } }); q.fillStyle = '#2a1466'; q.fill(ell(0, 28, 15, 15)); stroke(q, line([[0, 26], [0, 0]]), '#ffd27a', 7); P.twinkle(q, v, -150, 90, 360, 240, 5, 2, 20); });
    P.dust(x, v, 24, 5, '#9fd8ff', .45);
  });
}
