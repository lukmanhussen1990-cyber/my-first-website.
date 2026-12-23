// S1 table · S2 three bites · S3 reveal · S4 wall
import * as L from '../lib.mjs';
import * as P from '../props.mjs';
import * as K from '../kit.mjs';
import { monster, inZ, hand as zHand, arm as zArm, hugArm, walkerHand, chomper, MC, K as MK, EY } from '../monster.mjs';
import { actor, GIRL, CAST } from '../cast.mjs';
import { girlTable, wallMonster, wallGrip } from '../closeups.mjs';
const { W, H, PI, TAU, Path2D, blob, line, ell, rr, poly, rpoly, limb, paint, air, glow, add, stroke, at, alpha, layer, cam, lerp, clamp, seg, ez, E, pop, wob, pulse, sin, cos, abs, max, min, mix, rgba, lin, rad, hash, rng, noise, cached, img } = L;
const { kf, inWorld, plain, table, stack, beam, dim, nearCoin, shakeAt, stones, homog } = K;

// ---------------------------------------------------------------- S1
export function s1(x, v) {
  const TY = 872, SX = 1215, R = 80, TH = .3, hit = [-.62, -.2, .2, .55, .86, 1.18, 1.52], N = hit.length;
  const sh = shakeAt(v, 3.74, 10), z = kf(v, [[-.4, 1], [3.6, 1.05], [4.9, 1.1]], t => t);
  cam(x, { x: 960 + kf(v, [[-.4, 0], [1.8, 20], [3.6, 60], [4.9, -10]]) + sh[0], y: 540 + kf(v, [[-.4, 0], [4.9, 16]]) + sh[1], z }, x => {
    plain(x);
    // girl
    const see = kf(v, [[1.75, 0], [2.05, 1]]), gone = v > 3.66, sad = v > 4.35;
    const lastHit = hit.filter(h => h <= v).pop() ?? -9, fall = hit.some(h => v > h - .32 && v < h);
    const look = gone ? kf(v, [[3.66, [.5, .1]], [3.9, [1, -.3]], [4.35, [1, -.2]], [4.55, [.6, .8]]]) : see > .3 ? [1, lerp(.5, .1, see)] : [.7, fall ? -.6 : .7];
    const hop = wob(v, lastHit, 16, 7), reach = pulse(v, 3.7, 3.9, 4.25, 4.6), duck = kf(v, [[1.8, 0], [2.15, 1], [3.3, 1], [3.7, 1], [3.82, -.7, E.o], [4.4, .2], [4.75, 1.5]]);
    x.save(); { const g = lin(x, 1560, 120, 1120, 960, [[0, '#f08058', .86], [.3, '#c2587a', .6], [.65, '#8a3f94', .4], [1, '#6a3398', .22]]); x.fillStyle = g; x.beginPath(); x.moveTo(1398, 118); x.lineTo(1782, 118); x.lineTo(2500, 1100); x.lineTo(420, 1100); x.closePath(); x.fill(); } x.restore();
    at(x, 6, 24 + hop * 3, q => girlTable(q, {
      t: v, look, hx: gone ? kf(v, [[3.7, 0], [3.9, 22], [4.5, 6]]) : see * -8, hy: 5 * duck + (sad ? 5 : 0), tilt: kf(v, [[-.4, -.05], [1.0, .03], [1.8, 0], [2.15, .07], [3.6, .09], [3.85, -.1, E.o], [4.4, .02], [4.8, .12]]) + hop * .012,
      mouth: gone ? (sad ? 'frown' : 'o') : see > .5 ? (v > 3.0 ? 'o' : 'wavy') : 'open', mo: gone ? 1 : see > .5 ? .2 : .5 + abs(hop) * .6, brow: gone ? (sad ? [.1, .32] : [1, .1]) : see > .5 ? [.6, .12] : [.35, 0], eyes: gone ? (sad ? .72 : 1.2) : see > .5 ? 1 : .92, lidA: sad ? .16 : 0, press: hop, seed: 5, noBlink: gone && !sad, sway: gone ? kf(v, [[3.7, 0], [3.86, -26], [4.2, 14], [4.6, 0]]) : hop * 5,
      reachShadow: reach < .4,
      armR: { to: [lerp(664, 742, reach), lerp(570, 500, reach) - see * 3 * (1 - reach)], elbow: [lerp(600, 640, reach), lerp(562, 520, reach)], hand: reach > .4 ? 'open' : 'flat', rot: lerp(.02, -.24, reach), s: 1.05 },
      mid: q => at(q, 0, 0, w => { w.scale(1 / 1.5, 1 / 1.5); w.translate(-6, -24 - hop * 3); table(w, { y: TY + 30, lx: SX }); }) }), 1.5);
    at(x, 1655, TY + 14, q => K.piggy(q, { t: v, look: v < 1.7 ? [-.8, .2] : kf(v, [[1.7, [1, 0]], [2.6, [0, .8]], [3.4, [-.9, .4]], [4.0, [1, -.2]], [4.6, [-.7, .3]]]), scared: v > 1.8 && v < 4.4 ? 1 : 0, bl: v > .9 && v < 1.02 ? 1 : 0 }), 1.12);
    // stack
    const grab = v > 3.62, HX = kf(v, [[3.28, 1370], [3.5, 1262], [3.66, 1256], [3.78, 1240], [4.18, 2500, E.iq]]), HY = kf(v, [[3.28, 0], [3.5, -N * R * TH + 8], [3.66, -N * R * TH + 8], [3.78, -N * R * TH - 70], [4.18, -N * R * TH - 260]]);
    P.shadow(x, SX, TY + 4, 150, 26, .5, '#4a1030');
    const n = hit.filter(h => h <= v).length, keep = 3;
    stack(x, SX, TY, grab ? keep : n, R, i => { const d = v - hit[i]; const sq = i >= n - 1 && d < .4 ? wob(v, hit[i], 30, 14) * 5 : 0; return [grab ? wob(v, 3.7 + i * .02, 15, 4) * (4 + i * 7) : 0, sq, grab ? wob(v, 3.7, 13, 4.5) * .05 * i : 0]; }, TH);
    // falling coins
    hit.forEach((h, i) => { const f = (v - h + .42) / .42; if (f <= 0 || f >= 1) return; const Y = lerp(-240, TY - i * R * TH - R * .18, f * f), a = (1 - f) * 6 + .0; P.flat(x, SX + (1 - f) * (hash(i) - .5) * 120, Y, R, max(.36, abs(cos(a * .7)) * .9 * (1 - f) + .36 * f), (1 - f) * (hash(i + 4) - .5) * 2.4, TH); });
    hit.forEach((h, i) => { const d = v - h; if (d > 0 && d < .5) { for (let k = 0; k < 7; k++) { const a = -PI * (k + .5) / 7; P.spark(x, SX + cos(a) * (90 + d * 240), TY - i * R * TH + sin(a) * (30 + d * 170), 15 * (1 - d * 2), 1 - d * 2, '#ffe9a8'); } glow(x, SX, TY - i * R * TH, 200, '#ffc04a', .5 * (1 - d * 2)); } });
    // the walking hand
    if (v > 1.7 && v < 4.25) {
      const T0 = 1.76, D = .253, S = 148, k = (v - T0) / D, st = clamp(Math.floor(k), 0, 5), f = clamp(k - st, 0, 1), e = E.s(f), X0 = 2258;
      const foot = (par) => { let p = X0 + (par ? S / 2 : -S / 2); for (let i = 0; i < st; i++) if (i % 2 === par) p -= 2 * S; let y = 0; if (st % 2 === par && k < 6) { p -= 2 * S * e; y = -sin(f * PI) * 62; } if (k >= 6) { p = X0 + (par ? S / 2 : -S / 2) - 6 * S; } return [p, y]; };
      let A = foot(0), B = foot(1), bx = (A[0] + B[0]) / 2 + 6, by = -abs(sin(k * PI)) * 12;
      if (v > 3.28) { const g = ez(v, 3.28, 3.5, E.io), arc = -sin(g * PI) * 60, top = -N * R * TH; bx = HX + 20; by = 0; A = [lerp(A[0], SX - R - 14, g), lerp(0, top + 34, g) + arc]; B = [lerp(B[0], SX + R + 10, g), lerp(0, top + 34, g) + arc]; if (v > 3.62) { const c = ez(v, 3.62, 3.68); A = [HX - 1256 + SX - R + 6 * c, HY + 34 + N * R * TH - 8 + top]; B = [HX - 1256 + SX + R - 4 * c, A[1]]; } by = v > 3.5 ? HY + N * R * TH - 8 + top + N * R * TH * .16 + 128 * 0 : lerp(0, top * .84, g); }
      if (v < 3.4) P.shadow(x, bx + 60, TY + 16, 280, 34, .45, '#2a0830');
      if (grab) { x.save(); x.translate(HX - 1256, HY + N * R * TH - 8); stack(x, SX, TY - keep * R * TH, N - keep, R, i => [0, 0, 0], TH); x.restore(); }
      at(x, bx, TY + by, q => walkerHand(q, { t: v, a: [A[0] - bx, A[1] - by], b: [B[0] - bx, B[1] - by], hy: -206, arm: [960, -360], grip: grab ? 1 : 0 }));
    }
    // a dropped coin rolls back
    if (v > 3.86) { const f = v - 3.86, X = kf(v, [[3.86, 1500], [4.12, 1440], [4.75, 1056, E.oq]]), Yb = f < .26 ? lerp(520, TY - 40, (f / .26) ** 2) : TY - 40 - abs(sin((f - .26) * 11)) * 60 * Math.exp(-(f - .26) * 7), fl = ez(v, 4.6, 4.86, E.iq); P.shadow(x, X, TY + 6, 60, 12, .4, '#4a1030'); P.coin(x, X, Yb + fl * 12, 46, .5 + fl * .0, -(1500 - X) / 46 * .8); }
    glow(x, 1590, 190, 300, '#ff8a4a', .5, 1.2, .7); P.hangLamp(x, 1590, 122, 1.12, sin(v * .9) * .012, 1);
    P.dust(x, v, 26, 3, '#ffcf9a', .5);
  });
  // lens coins drifting through
  if (v < 1.6) nearCoin(x, 260 + v * 30, kf(v, [[-.4, -200], [1.2, 1400]], t => t), 120, v * 3, .4, .95);
  if (v < 1.9) nearCoin(x, 1770 - v * 20, kf(v, [[.3, -260], [1.7, 1400]], t => t), 150, 1 + v * 2.4, -.5, .95);
}

// ---------------------------------------------------------------- S2
function note(x, w = 300, h = 160, c = '#35b38c') { paint(x, rr(-w / 2, -h / 2, w, h, 8), c, { rim: [0, 5, '#7fe0b4'], sh: [[w / 2, h / 2, w * .7, '#146a70', .7]] }); stroke(x, rr(-w / 2 + 12, -h / 2 + 12, w - 24, h - 24, 6), '#1c7f74', 4); paint(x, ell(0, 0, 44, 44), '#c9f0c4'); P.coin(x, 0, 0, 24, 0, 0); }
export function envelope(x, { open = 1, notes = 1, t = 0 } = {}) {
  if (open) { paint(x, poly([[-320, -170], [0, -360], [320, -170]]), lin(x, 0, -360, 0, -170, ['#ffcf5a', '#f29a2a'])); paint(x, rr(-320, -180, 640, 120, 6), '#6a1f4a', { sh: [[0, -120, 300, '#ff9a3a', .8, 1, .4]] }); }
  if (notes) [[-150, -250, -.12], [130, -262, .1], [-10, -292, -.02]].forEach(([a, b, r], i) => at(x, a, b + sin(t * 2 + i) * 5, q => note(q), 1, r + sin(t * 1.6 + i * 2) * .02));
  paint(x, rpoly([[-320, -180, 14], [320, -180, 14], [320, 210, 20], [-320, 210, 20]], 14), lin(x, 0, -180, 0, 210, ['#ffc840', '#f8a72c']), { sh: [[320, 210, 420, '#ea7f22', .6]] });
  paint(x, rpoly([[-316, -176, 8], [0, 52, 40], [316, -176, 8], [316, -166, 6], [0, 84, 44], [-316, -166, 6]], 10), '#e98a22');
  stroke(x, line([[-300, 196], [-70, 14]]), rgba('#e98a22', .8), 7); stroke(x, line([[300, 196], [70, 14]]), rgba('#e98a22', .8), 7);
  paint(x, ell(0, 36, 62, 62), '#f0604d', { rim: [0, 5, '#ff9a7a'], sh: [[30, 80, 70, '#b8303f', .7]] }); P.coin(x, 0, 36, 30, 0, 0, { face: '#ff8266', edge: '#c23a44' });
}
function shopping(x, t) {
  // goods
  paint(x, limb([[-150, -100], [-190, -300], [-160, -430]], [44, 48, 36]), '#f3a64c', { sh: [[-130, -260, 160, '#c4582c', .7]] }); [[-190, -390], [-196, -310], [-184, -230]].forEach(([a, b]) => stroke(x, line([[a - 20, b + 10], [a + 24, b - 16]]), '#ffd28a', 11));
  for (const [a, r] of [[-20, -.25], [20, .1], [64, .4]]) at(x, a * .4 - 20, -180, q => { stroke(q, line([[0, 0], [6, -120], [a * .2, -200]]), '#8fd46a', 18); paint(q, blob([[-34, -190], [0, -330], [46, -200], [10, -150]]), '#2fa46a', { sh: [[20, -180, 70, '#13645e', .7]] }); }, 1, r);
  at(x, 118, -196, q => { paint(q, poly([[-70, -130], [70, -130], [50, -190], [-50, -190]]), '#ffe9cf'); paint(q, rr(-52, -214, 104, 28, 4), '#ff8fb0'); paint(q, rr(-70, -132, 140, 260, 4), '#fff3e0', { sh: [[70, 0, 130, '#c8a2d8', .7]] }); paint(q, rr(-70, -76, 140, 74, 0), '#4aa3f0', { sh: [[70, -30, 90, '#2a5cc0', .7]] }); paint(q, ell(0, -40, 22, 26), '#fff3e0'); }, 1, .07);
  paint(x, ell(24, -190, 62, 58), '#ff5a4a', { sh: [[50, -160, 60, '#b3203f', .8], [4, -214, 30, '#ffb09a', .8]] }); stroke(x, line([[24, -246], [32, -272]]), '#3a7a4a', 8);
  // bag
  paint(x, poly([[-230, -150], [230, -150], [206, 270], [-206, 270]]), lin(x, 0, -150, 0, 270, ['#ff7a68', '#ea4c5a']), { sh: [[230, 120, 330, '#a3214f', .85], [-200, -100, 200, '#ffb08a', .55]] });
  paint(x, poly([[-230, -150], [230, -150], [226, -112], [-226, -112]]), '#d23f56'); stroke(x, line([[-110, -128], [-104, 10], [0, 62], [104, 10], [110, -128]]), '#ffe3b8', 14);
  at(x, 0, 150, q => { q.fillStyle = '#ffd9a8'; const s = new Path2D(); s.moveTo(0, 52); s.bezierCurveTo(-92, -10, -52, -74, 0, -30); s.bezierCurveTo(52, -74, 92, -10, 0, 52); q.fill(s); });
}
function choco(x) {
  paint(x, rpoly([[-170, -360, 16], [170, -360, 16], [170, 200, 6], [-170, 200, 6]], 14), '#6b2f2a', { sh: [[170, 0, 330, '#3a1230', .8]] });
  for (let r = 0; r < 5; r++) for (let c = 0; c < 3; c++) { const X = -158 + c * 107, Y = -348 + r * 108; paint(x, rpoly([[X, Y], [X + 101, Y], [X + 101, Y + 101], [X, Y + 101]], 12), '#8f4632', { rim: [0, 6, '#d07a4c'], sh: [[X + 100, Y + 100, 100, '#4a1a2c', .85]] }); paint(x, rpoly([[X + 20, Y + 20], [X + 81, Y + 20], [X + 81, Y + 81], [X + 20, Y + 81]], 8), '#a3553a', { sh: [[X + 20, Y + 20, 60, '#d58a58', .5]] }); }
  // foil + wrapper
  const z = []; for (let i = 0; i <= 12; i++) z.push([-186 + i * 31, 30 + (i % 2 ? -26 : 14) + sin(i * 2) * 8]); paint(x, poly([...z, [186, 120], [-186, 120]]), '#ffe2a0', { sh: [[150, 60, 200, '#d98a3a', .8]] });
  paint(x, rpoly([[-188, 66, 8], [-60, 82, 20], [80, 62, 20], [188, 78, 8], [188, 400, 14], [-188, 400, 14]], 12), lin(x, -188, 0, 188, 0, ['#ff5f9a', '#e23a86', '#a3226e']), { sh: [[-140, 120, 160, '#ff9ac0', .6]] });
  paint(x, poly([[-188, 190], [188, 170], [188, 290], [-188, 310]]), '#ffc93f', { sh: [[180, 240, 220, '#ee8a22', .8]] }); P.coin(x, 0, 240, 40, 0, 0, { face: '#fff0d0', edge: '#e2741c' });
}
const scallop = (l, pts) => { l.globalCompositeOperation = 'destination-out'; l.fillStyle = '#000'; for (const [a, b, r] of pts) { l.beginPath(); l.arc(a, b, r, 0, TAU); l.fill(); } l.globalCompositeOperation = 'source-over'; };
export function s2(x, v) {
  const X = t => kf(t, [[7.0, 0], [7.3, 2600, E.io], [8.42, 2600], [8.7, 5200, E.io]]);
  const ST = [
    { bg: ['#150c4a', '#2b1470', '#4c1f86'], ray: '#ffb03a', bites: [6.1], cr: ['#ffc840', '#35b38c', '#ffe9b0'], sc: [[[300, -70, 92], [262, 36, 84], [312, 130, 90], [350, 30, 120], [330, -230, 100]]], s: 1.02, y: 610, draw: q => envelope(q, { t: v }) },
    { bg: ['#2a0f58', '#5a1a78', '#a02a80'], ray: '#ff7ab0', bites: [8.06], cr: ['#ff7a68', '#2fa46a', '#fff3e0'], sc: [[[212, -330, 96], [150, -240, 86], [196, -130, 92], [180, -30, 78], [290, -190, 130]]], s: 1.06, y: 640, draw: q => shopping(q, v) },
    { bg: ['#0b2a66', '#124a86', '#1f8a9a'], ray: '#7fe6e0', bites: [9.3, 9.74], cr: ['#8f4632', '#6b2f2a', '#ffe2a0'], sc: [[[176, -330, 92], [118, -246, 78], [168, -150, 84], [250, -250, 120]], [[60, -372, 92], [10, -280, 84], [66, -176, 90], [140, -90, 80], [160, -260, 120]]], s: 1.0, y: 590, rot: -.16, draw: q => choco(q) }];
  const one = (x, tv) => { const cx = X(tv); ST.forEach((S, i) => { const ox = i * 2600 - cx; if (ox < -2400 || ox > 2400) return; x.save(); x.translate(ox, 0);
    x.fillStyle = lin(x, 0, 0, 0, H, S.bg); x.fillRect(-360, 0, 2660, H); air(x, 960, S.y - 40, 900, S.bg[2], .8); P.rays(x, 960, S.y - 60, 1300, { n: 15, col: S.ray, a: .3, rot: v * .05, seed: i + 2 }); glow(x, 960, S.y - 60, 560, S.ray, .35); P.stars(x, v, 40, i + 3); P.twinkle(x, v, 420, 120, 1080, 800, 7, i + 5, 24);
    const [b0] = S.bites, dt = v - b0, r = (S.rot || 0) + sin(v * 1.7 + i) * .025 + S.bites.reduce((a, b) => a + wob(v, b, 15, 4) * .13, 0), y = S.y + sin(v * 2.1 + i) * 12, ent = i ? 1 : pop(v, 4.86, .5, 1.5), kick = S.bites.reduce((a, b) => a - pulse(v, b, b + .06, b + .1, b + .5) * 46, 0);
    air(x, 960, S.y + 330 * S.s, 420, '#0a0430', .5, 1, .16);
    layer(x, l => at(l, 960 + kick, y, q => { S.draw(q); S.bites.forEach((b, j) => { if (v >= b) scallop(q, S.sc[j]); }); }, S.s * ent, r));
    S.bites.forEach((b, j) => { const bx = 960 + kick + S.sc[j][1][0] * S.s * .95, by = y + S.sc[j][1][1] * S.s; P.burst(x, bx, by, v - b, { n: 20, sp: 760, g: 1500, life: 1, r: 19, kind: 'crumb', col: S.cr, a0: -PI * 1.1, a1: PI * .4, seed: j + i * 3 + 2 }); if (v > b && v < b + .22) { const f = (v - b) / .22; for (let k = 0; k < 9; k++) { const a = k / 9 * TAU + .3; stroke(x, line([[bx + cos(a) * (150 + f * 200), by + sin(a) * (150 + f * 200)], [bx + cos(a) * (200 + f * 330), by + sin(a) * (200 + f * 330)]]), rgba('#fff3cf', 1 - f), 12 * (1 - f) + 2); } }
      const mid = S.bites.length > 1 ? (S.bites[0] + S.bites[1]) / 2 + .03 : 0, last = !S.bites[j + 1]; if (v > (j ? mid : b - .5) && v < (last ? b + .62 : mid)) { const u = v - b, far = j ? 230 : 1250, dx = u < -.1 ? lerp(far, 40, E.o(seg(u, j ? mid - b : -.5, -.1))) : u < 0 ? lerp(40, -10, seg(u, -.1, 0)) : last ? lerp(-10, 1500, E.iq(seg(u, .13, .6))) : lerp(-10, 230, E.io(seg(u, .07, mid - b))), o = u < -.07 ? E.o(seg(u, -.48, -.14)) : u < 0 ? 1 - seg(u, -.07, 0) : u < .13 ? 0 : abs(sin((u - .13) * 26)) * .16; at(x, bx + 330 + dx, by + 6 + (u > 0 && u < .13 ? noise(v * 60) * 9 : 0), q => chomper(q, { open: o, t: v, look: [-.6, .3] }), 1, -.03); } });
    x.restore(); }); };
  const sp = abs(X(v + .017) - X(v - .017)) / 34; // px per ms
  if (sp > 1.5) { const n = 15; for (let i = 0; i < n; i++) { x.save(); x.globalAlpha = 1 / (i + 1); layer(x, l => { l.setTransform(1, 0, 0, 1, 0, 0); one(l, v + (i / n - .5) * .03); }, { a: 1 / (i + 1) }); x.restore(); } }
  else { const s = ST.flatMap(S => S.bites).filter(b => b <= v).pop() ?? -9, q = shakeAt(v, s, 24, 8); cam(x, { x: 960 + q[0], y: 540 + q[1], z: 1.03 + pulse(v, s, s + .05, s + .06, s + .4) * .03 }, y => one(y, v)); }
}

// ---------------------------------------------------------------- S3 gold pile
export function hoard(x, v, o = {}) { // monster hugging gold; eye midpoint at (960, 280)
  const S = 1.5, oy = 282 + 817 * MK * S, t = v, toss = o.toss || 0;
  if (o.bg !== 0) { P.fillSky(x, ['#04093c', '#0a0f52', '#1c1168', '#2a1268']); air(x, 960, 420, 860, '#4a35d0', .75); P.stars(x, v, 60, 8, W, H * .8, .8); P.bokeh(x, v, 15, 4); }
  if (o.behind) o.behind(x); glow(x, 960, 400, 700, '#5a35f0', .8);
  P.heapAt(x, P.heap('hs1', 1000, 330, 58, 21, u => Math.pow(max(0, cos((u + .1) * 1.35)), 1.1)), 90, 1120, 1080); P.heapAt(x, P.heap('hs2', 1000, 330, 58, 22, u => Math.pow(max(0, cos((u - .1) * 1.35)), 1.1)), 1830, 1118, 1080);
  at(x, 960, oy, q => monster(q, { t, look: o.look || [0, .1], lid: o.lid ?? .32, lidA: .3, mouth: 'grin', mw: 1, open: o.open ?? .9, brow: o.brow || [0, .05], seed: 2, noBlink: o.noBlink, rim: o.rim, wide: o.wide || 0, squint: o.squint || 0, sq: o.sq || 0, under: 560,
    armL: { back: 1, from: [-420, 250], elbow: [-800, 300 + sin(t * 2) * 6], to: [-742, 96 + sin(t * 2) * 9 + (o.fist || 0)], hand: 'fist', rot: -1.52 + sin(t * 2) * .03, rad: [84, 92, 84] },
    armR: { back: 1, from: [420, 250], elbow: [700, 330 + sin(t * 2 + 1) * 5], to: [650, 210 + sin(t * 2 + 1) * 10], hand: 'open', rot: -.12 + sin(t * 2.3) * .08, rad: [84, 92, 84] },
    over: z => { P.heapAt(z, P.heap('hc', 1000, 600, 80, 12, u => abs(u) > .985 ? .5 : 1 - .3 * Math.pow(abs(u), 2.4)), 0, 900, 1150);
      hugArm(z, -1, { t, dx: sin(t * 2.2) * 5, dy: sin(t * 2.2 + .5) * 5 + (o.hug || 0) }); hugArm(z, 1, { t: t + 1, dx: sin(t * 2.2 + 2) * 5, dy: sin(t * 2.2 + 1.6) * 5 + (o.hug || 0) }); } }), S);
  { const ph = (t * .55) % 1, up = toss ? 4 * ph * (1 - ph) : 0, zx = 960 - 700 * MK * S, zy = oy - (817 + 150 + up * 90) * MK * S; P.coin(x, zx + 40, zy + 6, 58, t * 5.5, .5); }
  P.heapAt(x, P.heap('hf', 2200, 230, 64, 31, u => .5 + .5 * abs(sin(u * 4.4 + .8))), 960, 1130, 2300);
  x.fillStyle = lin(x, 0, 860, 0, 1080, [[0, '#2a0a3c', 0], [1, '#2a0a3c', .62]]); x.fillRect(-300, 860, 2600, 500);
}
export function s3(x, v) {
  const on = v >= 12.28 ? ez(v, 12.28, 12.42, E.o) : 0, eyes = ez(v, 10.55, 10.62), sh = shakeAt(v, 12.3, 16, 6), z = kf(v, [[10.25, 1.16], [12.2, 1.2], [12.42, 1.0, E.o], [13.2, 1.045, t => t]]);
  cam(x, { x: 960 + sh[0], y: lerp(400, 540, on) + sh[1], z }, x => {
    hoard(x, v, { behind: y => { if (on > 0) { glow(y, 960, 120, 620, '#ff9a3a', .4 * on * kf(v, [[12.3, 1.6], [12.9, .8]])); { y.save(); y.globalCompositeOperation = 'screen'; y.fillStyle = lin(y, 0, -60, 0, 900, [[0, '#ffb84a', .55 * on * kf(v, [[12.3, 1.5], [12.9, .8]])], [.5, '#c05a6a', .22 * on], [1, '#6a35c0', 0]]); y.beginPath(); y.moveTo(700, -80); y.lineTo(1220, -80); y.lineTo(1840, 1000); y.lineTo(80, 1000); y.fill(); y.restore(); } } }, look: v < 12.3 ? kf(v, [[10.6, [-.9, .1]], [11.0, [-.9, .1]], [11.15, [.9, .1]], [11.6, [.9, .1]], [11.75, [0, .2]]]) : [0, .1], lid: kf(v, [[11.9, .3], [12.25, .42], [12.4, .14, E.o], [13.2, .34]]), open: kf(v, [[12.25, .5], [12.45, 1, E.back]]), brow: [kf(v, [[12.3, 0], [12.45, .35], [12.9, 0]]), .05], noBlink: v < 12.6 });
    if (on < 1) { dim(x, '#04021f', .94 * (1 - on));
      if (eyes > 0) at(x, 960, 282 + 817 * MK * 1.5, q => { q.globalAlpha *= (1 - on); monster(q, { t: v, only: 'eyes', onlyMouth: v > 11.5, mouth: 'grin', open: .55, look: kf(v, [[10.6, [-.9, .1]], [11.0, [-.9, .1]], [11.15, [.9, .1]], [11.6, [.9, .1]], [11.75, [0, .2]]]), lid: kf(v, [[10.5, 1], [10.66, .3], [11.9, .3], [12.25, .42]]), lidA: .3, noBlink: v > 11.4 || v < 10.8, seed: 9 }); }, 1.5); }
    if (on > 0) { P.twinkle(x, v, 200, 620, 1520, 420, 14, 3, 26); P.dust(x, v, 24, 9, '#ffd88a', .5); }
  });
  // coin rain on the reveal
  if (v > 12.3) for (let i = 0; i < 46; i++) { const k = hash(i + 2), f = (v - 12.3 - k * .35) * (1.0 + hash(i * 3) * .5); if (f < 0) continue; const X = hash(i * 1.7) * W, Y = -80 + f * 900 + f * f * 500; if (Y < H + 60) P.coin(x, X, Y, 17 + k * 17, v * (5 + k * 7) + i, k * 3); }
  if (v > 12.3 && v < 12.5) { x.save(); x.globalCompositeOperation = 'screen'; dim(x, '#ff9f4a', .42 * (1 - seg(v, 12.28, 12.5))); x.restore(); }
  if (v > 12.35) { nearCoin(x, 240, kf(v, [[12.35, -240], [13.15, 1400]], t => t), 150, v * 5, .3); nearCoin(x, 1690, kf(v, [[12.5, -260], [13.4, 1500]], t => t), 170, v * 4, -.4); }
}

// ---------------------------------------------------------------- S4 wall
/** cap stones along a sloping edge, bevelled, lit from behind. e(u)->[x,y] edge, h thickness */
function caps(l, pts, h, { hi = '#f0a552', c1 = '#54408c', c2 = '#352868', g = 12, b = 9 } = {}) {
  for (let i = 0; i < pts.length - 1; i++) { const a = pts[i], q = pts[i + 1], A = [a[0] + g / 2, a[1]], B = [q[0] - g / 2, q[1]], k = (B[1] - A[1]) / (B[0] - A[0]), hh = lerp(h[0], h[1], (a[0] - pts[0][0]) / (pts[pts.length - 1][0] - pts[0][0]));
    const p = rpoly([[A[0], A[1], 7], [B[0], B[1], 7], [B[0] - hh * .1, B[1] + hh, 9], [A[0] - hh * .14, A[1] + hh, 9]], 7); paint(l, p, lin(l, 0, A[1], 0, A[1] + hh, [c1, c2]), { rim: [0, b, hi], sh: [[B[0], B[1] + hh, hh * 2.4, '#1a1048', .55], [A[0], A[1], hh * 1.5, '#7a5aa8', .35]] }); }
}
export function s4(x, v) {
  if (v < 16.34) { // wide low angle
    const z = kf(v, [[13.2, 1.0], [16.34, 1.075]], t => t);
    cam(x, { x: 960 + kf(v, [[13.2, 0], [16.34, 26]]), y: 540 - kf(v, [[13.2, 0], [16.34, 18]]), z }, x => {
      P.fillSky(x, ['#07063a', '#120a48', '#2c1452']); P.stars(x, v, 70, 12, W, 560, .8); P.pills(x, 120 + v * 4, 150, .9, '#251a68', .7, 0);
      air(x, 1440, 230, 900, '#a85a22', .9); air(x, 120, 200, 700, '#0a0736', .8); P.rays(x, 1420, 230, 1350, { n: 23, col: '#ffb040', a: .8, rot: v * .03, seed: 6 }); glow(x, 1600, 240, 420, '#ffa62e', .9); air(x, 1330, 330, 520, '#c86a1e', .45, 1.4, .6);
      const S = .8475, mo = { t: v, wag: sin(v * 3.1) * .07 + kf(v, [[13.9, 0], [14.1, .1], [14.35, 0]]), look: v < 14.2 ? [-.2, .3] : [-.5, .5], open: .9 + .1 * abs(sin(v * 5)) * seg(v, 15, 15.2), brow: kf(v, [[14.9, 0], [15.05, 1], [15.6, 0]]), nod: sin(v * 2.2) * .012 };
      const pose = f => { x.save(); x.translate(630, 14); x.scale(S, S); f(x); x.restore(); };
      pose(q => wallMonster(q, mo));
      img(x, cached('wallwide', W + 200, H + 200, l => { l.translate(100, 100);
        const Q = [[-200, 560], [2120, 190], [2620, 1180], [-620, 1180]]; stones(l, Q, { rows: 6, cols: 6, seed: 5, base: '#17104a', pal: ['#2b2064', '#31246e', '#271c5c', '#372870'], hi: '#4c3a94', gap: .07 });
        air(l, 300, 1100, 1000, '#100a3a', .85); air(l, 1450, 400, 640, '#6a4a92', .32);
        for (const [a, b, c, d] of [[[430, 452], [590, 426], [330, 1180], [10, 1180]], [[1632, 262], [1862, 226], [2230, 1180], [1800, 1180]]]) { const h = homog([a, b, c, d]); paint(l, poly([b, [b[0] + 30, b[1] - 4], [c[0] + 60, c[1]], c]), '#140d42'); paint(l, poly([a, b, c, d]), lin(l, a[0], 0, b[0], 0, ['#43337c', '#33266c']), { sh: [[d[0], d[1] - 200, 620, '#17104a', .75], [b[0], b[1], 260, '#6a4c96', .4]] }); for (let i = 1; i < 4; i++) stroke(l, line([h(0, i / 4), h(1, i / 4)]), '#1a1048', 9); }
        l.fillStyle = '#140d42'; l.fill(poly([[-200, 590], [2120, 214], [2120, 300], [-200, 676]]));
        const e = X => 560 - (X + 200) * .1595; caps(l, [-200, 60, 250, 450].map(X => [X, e(X) + 4]), [80, 80], { hi: '#8a5a6a', c1: '#3d2e78' }); caps(l, [596, 866, 1214, 1624].map(X => [X, e(X) - 2]), [80, 84]); caps(l, [1872, 2130].map(X => [X, e(X)]), [84, 84], { hi: '#c98a5a' });
        for (const [X, w] of [[430, 176], [1620, 252]]) { const Y = e(X) - 44; paint(l, rpoly([[X - 4, Y + 10, 8], [X + 50, Y - 24, 8], [X + w, Y - 24 - w * .13, 8], [X + w + 24, Y + 66, 8], [X - 10, Y + 104, 8]], 8), lin(l, X, 0, X + w, 0, ['#5a4590', '#3d2d78']), { rim: [0, 9, '#f0a552'], sh: [[X + w, Y + 90, 200, '#1c1250', .7]] }); }
      }), -100, -100);
      pose(q => wallGrip(q, mo));
      // coins spill from the top
      for (let i = 0; i < 9; i++) { const a = 14.9 + i * .13, f = v - a; if (f > 0 && f < 1.4) P.coin(x, 1180 + i * 47 + f * (hash(i) - .5) * 130, 300 - i * 6 + f * f * 690, 18, v * 8 + i, i); }
      paint(x, poly([[-400, 986], [2400, 1012], [2400, 1400], [-400, 1400]]), lin(x, 0, 986, 0, 1100, ['#170d46', '#0a0630'])); air(x, 470, 1000, 620, '#5a3fb0', .5, 1, .1);
      const pt = pop(v, 14.22, .4, 1.4), look = v < 13.6 ? [.6, 0] : [.95, -.8];
      P.shadow(x, 480, 1008, 145, 16, .7);
      at(x, 470, 1006 - 214 * .54, q => actor(q, { t: v, lean: -.03 - pt * .04, rim: [-4.5, 4, '#ffb46a'], head: { look, tilt: -.15 * ez(v, 13.4, 13.8), mouth: v > 14.0 && v < 16 ? 'open' : 'smile', mo: .3 + .5 * abs(sin(v * 9)), brow: [.5, 0], seed: 4, sway: pt * -10 }, near: { to: [-66, 26], hand: 'relax', rot: 1.4 }, far: { to: [lerp(66, 142, pt), lerp(26, -232, pt)], elbow: [lerp(66, 112, pt), lerp(-44, -156, pt)], hand: pt > .4 ? 'point' : 'relax', rot: lerp(1.3, -1.06, pt) } }), .54);
      P.dust(x, v, 20, 6, '#ffcf8a', .4);
    });
    return;
  }
  // close: finger wag
  const z = kf(v, [[16.34, 1.0], [17.75, 1.07]], t => t), w = v - 16.58, wag = w > 0 ? -sin(w * 15) * .3 * seg(w, 0, .06) * (1 - seg(v, 17.32, 17.55)) : 0;
  cam(x, { x: 960 + (v - 16.34) * 14, y: 540 - (v - 16.34) * 10, z }, x => {
    x.save(); x.scale(1.5, 1.5);
    P.fillSky(x, ['#0b0a40', '#2a1640', '#4c2c34'], -100, 600); air(x, 1100, 330, 900, '#a8622a', .9); air(x, 200, 60, 420, '#0a0a44', .8);
    P.rays(x, 1130, 330, 1150, { n: 23, col: '#ffb63e', a: .8, rot: v * .045, seed: 7 }); glow(x, 1170, 300, 420, '#ffd060', .85); P.stars(x, v, 26, 2, 500, 300, .6);
    const m = { t: v, wag, nod: -wag * .1 + sin(v * 2) * .01, look: kf(v, [[16.34, [0, 0]], [16.9, [-.25, .1]], [17.5, [-.1, .1]]]), open: kf(v, [[16.34, .7], [16.6, 1, E.back], [17.75, 1]]), brow: kf(v, [[16.5, 0], [16.65, .8], [17.3, .5], [17.6, 0]]), lid: kf(v, [[16.34, .4], [16.6, 0]]), blinkOn: v > 17.45 };
    wallMonster(x, m);
    x.drawImage(cached('wallclose', 1400, 520, l => { l.translate(60, -260);
      const e = X => 487 - X * .1575; l.fillStyle = '#150e44'; l.fill(poly([[-60, e(-60) + 8], [1340, e(1340) + 8], [1340, 800], [-60, 800]]));
      stones(l, [[20, e(20) + 86], [1340, e(1340) + 74], [1400, 800], [-110, 800]], { rows: 2, cols: 4, seed: 23, base: '#1a1148', pal: ['#392a6e', '#33256a', '#3d2d74', '#2f225f'], hi: '#5f4698', gap: .06, r: 26 }); l.fillStyle = lin(l, 0, 420, 0, 560, [[0, '#120b3c', .75], [1, '#120b3c', 0]]); l.save(); l.beginPath(); l.moveTo(-60, e(-60) + 60); l.lineTo(1340, e(1340) + 58); l.lineTo(1340, e(1340) + 130); l.lineTo(-60, e(-60) + 140); l.closePath(); l.fillStyle = 'rgba(18,11,60,.45)'; l.fill(); l.restore();
      caps(l, [[64, e(64)], [385, e(385)], [809, e(809)], [1360, e(1360)]], [66, 62], { b: 6, hi: '#e9a04c', c1: '#58438a', c2: '#3a2c72' }); paint(l, rpoly([[-70, 456, 5], [54, 436, 5], [102, 476, 4], [68, 484, 6], [22, 523, 6], [-70, 536, 5]], 5), lin(l, 0, 440, 0, 530, ['#57428a', '#362868']), { rim: [0, 6, '#f0a552'] }); paint(l, poly([[56, 438], [102, 476], [68, 484], [24, 520]]), '#e0924a', { sh: [[40, 510, 50, '#6a3a5a', .8]] }); l.globalCompositeOperation = 'source-atop'; air(l, 1180, 330, 360, '#ff9a4a', .4, 1, .4); l.globalCompositeOperation = 'source-over'; }), -60, 260, 1400, 520);
    wallGrip(x, m); x.restore();
    P.dust(x, v, 26, 6, '#ffcf8a', .5);
  });
}
