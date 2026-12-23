// The tax monster. Geometry measured in "z units" around the midpoint between the eyes;
// the public origin is the bottom centre of the body (about 760 wide, 650 tall).
import * as L from './lib.mjs';
const { Path2D, blob, line, ell, rr, limb, ik, union, cut, xf, paint, air, stroke, at, lerp, clamp, sin, cos, abs, max, min, PI, TAU, mix, rgba, lin, poly, rpoly, curve } = L;
export const K = .66, EY = 817;
export const MC = { top: '#9f2a92', mid: '#b32a8c', low: '#e2398a', side: '#8c2a8b', belly: '#fc7288', belly2: '#ff9a8c', bs: '#e06ba8', bs2: '#b8559f', lid: '#8b2b95', brow: '#3f1b78', eye: '#fae0b3', eyeD: '#deb495', ink: '#15185e', mouth: '#1d1a5a', horn: '#ecc9a4', hornHi: '#fbe8c6', crown: '#fdca33', crown2: '#ee7a26', dark: '#7a1868', back: '#8c1e78', hand: '#c42a8a', palm: '#8f1f7c', hi: '#dc52a4', hug: '#bb286f' };
const C = MC;
export function blinkAt(t, seed = 0, every = 3.1) { const k = t / every + seed * .37, i = Math.floor(k), f = (k - i) * every, o = .4 + L.hash(i + seed * 9) * (every - 1), d = f - o; return d < 0 || d > .2 ? 0 : sin(d / .2 * PI); }

const crease = (x, pts, w = 10, a = .85) => stroke(x, line(pts), rgba(C.dark, a), w);
/** soft dark wedge between two fingers: starts at p (deep) and fades out at q */
const wedge = (x, p, q, w = 20, col = C.dark, a = .9) => { const g = lin(x, p[0], p[1], q[0], q[1], [[0, col, a], [.55, col, a * .75], [1, col, 0]]); x.strokeStyle = g; x.lineWidth = w; x.lineCap = 'round'; x.beginPath(); x.moveTo(p[0], p[1]); x.quadraticCurveTo((p[0] + q[0]) / 2 + (p[1] - q[1]) * .12, (p[1] + q[1]) / 2 - (p[0] - q[0]) * .12, q[0], q[1]); x.stroke(); };
/** hands: wrist at origin, +x forward, z units. col = lit colour, dk = shadow colour */
export function hand(x, type, { col = C.hand, dk, flip = 1, t = 0, rim, rimD = [-9, 5], lit } = {}) {
  dk = dk || mix(col, C.dark, .62); const s = k => sin(t * 5 + k), R = rim ? { rim: [rimD[0], rimD[1] * flip, rim] } : {};
  x.save(); x.scale(1, flip);
  if (type === 'open') { // palm to camera: round lit fingertips, shadowed palm
    const w = s(0) * .03, F = [[[40, -70], [122, -236], 56, 46], [[90, -60], [268, -156], 55, 46], [[80, -10], [276, 8], 55, 46]].map(([a, b, r, q], i) => { const an = s(i) * .05 + w, c = cos(an), d = sin(an), B = [b[0] * c - b[1] * d, b[0] * d + b[1] * c]; return { a, b: B, r, q }; });
    const palm = blob([[-46, -46], [-20, -110], [60, -168], [150, -150], [208, -84], [206, 0], [150, 46], [50, 62], [-30, 46]]), stems = F.map(f => limb([f.a, f.b], [70, f.q], 8)), balls = F.map(f => ell(f.b[0], f.b[1], f.r, f.r));
    const th = limb([[104, 34], [6, 0], [-34, -84], [-60 + s(4) * 4, -158]], [44, 56, 48, 52], 22), all = union([palm, ...stems, ...balls, th]);
    paint(x, all, col, { ...R, draw: q => { q.fillStyle = dk; q.fill(union([blob([[24, -120], [70, -170], [150, -150], [214, -84], [210, 10], [150, 60], [96, 40], [50, 0], [26, -50]]), ...stems])); air(q, 120, -90, 130, C.dark, .35); F.forEach(f => { q.fillStyle = col; q.fill(ell(f.b[0], f.b[1], f.r, f.r)); air(q, f.b[0] - 10, f.b[1] - 16, f.r * 1.2, C.hi, .24); }); q.fillStyle = col; q.fill(th); air(q, -50, -160, 80, C.hi, .22); } });
  } else if (type === 'fist') { // curled around a coin
    const p = blob([[-30, -58], [12, -80], [66, -76], [126, -54], [172, -12], [196, 50], [178, 100], [146, 112], [126, 92], [108, 126], [68, 142], [24, 130], [2, 94], [-24, 58], [-40, 6]]);
    paint(x, p, col, { ...R, sh: [[-30, 10, 110, dk, .5], [130, -10, 120, C.hi, .24]] });
    wedge(x, [98, 14], [138, 116], 19); paint(x, ell(28, 92, 24, 42, .1), dk, { sh: [[10, 70, 40, C.dark, .4]] });
  } else if (type === 'hug') { // back of the hand, three fat fingers + thumb
    const w = s(0) * 4, p = union([ell(46, 0, 122, 90), limb([[0, -40], [84, -102 + w]], [52, 45], 6), limb([[40, -28], [178, -64 + w]], [52, 45], 6), limb([[40, 12], [214, 28 + w * .6]], [54, 46], 6), limb([[20, 48], [160, 108 + w * .4]], [50, 43], 6)]);
    paint(x, p, col, { ...R, sh: [[190, 0, 150, lit || '#e8577e', .55], [0, 90, 130, dk, .5]] }); wedge(x, [122, -8], [196, -32], 20); wedge(x, [124, 76], [190, 74], 19); wedge(x, [86, -62], [126, -96], 15, C.dark, .6);
  } else if (type === 'point') {
    const f = limb([[150, -12], [258, -42], [384, -66 + s(1) * 3]], [40, 36, 33], 16), p = union([ell(104, -26, 112, 108), ell(203, -100, 48, 46), ell(138, -138, 46, 46), ell(76, -118, 44, 42), ell(182, 8, 58, 54), f]);
    paint(x, p, col, { ...R, sh: [[60, 60, 150, dk, .4], [180, -90, 130, C.hi, .35]] });
    crease(x, [[226, -30], [176, -66], [138, -36], [146, 18], [158, 34]], 11, .9); crease(x, [[190, -150], [144, -128], [116, -76], [128, -34]], 11, .9); crease(x, [[112, -82], [78, -92], [62, -140]], 11, .9); crease(x, [[120, -26], [92, -34], [66, -28]], 11, .8);
  } else if (type === 'grip') { // fingers over an edge, +y down
    const F = [[-80, 0], [2, 1], [82, 2]].map(([a, i]) => limb([[a, -6], [a + (i - 1) * 4, 104 + (i === 1 ? 10 : 0)]], [45, 42], 8)), p = union([rr(-124, -48, 250, 76, 38), ...F]);
    paint(x, xf(p, 12, 16), rgba('#120a3c', .45)); paint(x, ell(-138, 22, 30, 24, -.4), C.dark);
    paint(x, p, col, { rim2: rim && [0, 6, '#ffd27a'], rim: rim && [0, 9, rim], sh: [[0, 130, 170, dk, .4], [-60, 0, 110, C.hi, .3]] });
    wedge(x, [-40, 116], [-36, 6], 15, C.dark, .95); wedge(x, [43, 116], [44, 6], 15, C.dark, .95);
  } else if (type === 'rest') { // seated, fingers hanging over the ledge
    const F = [[-84, 0], [-18, 1], [50, 2]].map(([a, i]) => limb([[a, 10], [a - 2 + i * 2, 88 + (i === 1 ? 12 : 0)]], [43, 39], 8)), p = union([ell(-8, 14, 116, 78), ...F, ell(98, 40, 50, 33, .3)]);
    paint(x, xf(p, 14, 12), rgba('#140a3c', .35)); paint(x, p, col, { ...R, sh: [[70, 100, 130, dk, .5], [-60, -30, 130, C.hi, .4]] });
    wedge(x, [-52, 106], [-50, 34], 13); wedge(x, [16, 112], [16, 36], 13);
  } else if (type === 'paw') { // flat on a table
    const p = union([blob([[-150, 40], [-120, -50], [0, -92], [120, -60], [170, 20], [150, 60], [-120, 70]]), ell(-88, 40, 66, 56), ell(24, 44, 64, 58), ell(122, 32, 56, 50), ell(190, 30, 40, 38)]);
    paint(x, ell(10, 84, 200, 20), rgba('#1c0730', .5)); paint(x, p, col, { ...R, sh: [[0, -80, 170, C.hi, .35], [180, 60, 120, dk, .6]] }); wedge(x, [-30, 84], [-62, -6], 19); wedge(x, [80, 78], [52, -10], 18);
  } else if (type === 'pinch') {
    paint(x, limb([[40, 34], [130, 66], [214, 10]], [50, 44, 34], 16), dk); const p = union([ell(40, 0, 110, 98), limb([[30, -30], [124, -96], [218, -34]], [52, 46, 36], 16)]);
    paint(x, p, col, { ...R, sh: [[30, 90, 150, dk, .5], [90, -80, 130, C.hi, .45]] }); paint(x, limb([[60, 58], [136, 98], [170, 66]], [44, 40, 34], 14), col, { sh: [[150, 90, 70, dk, .4]] }); wedge(x, [66, 20], [128, 44], 15);
  }
  x.restore();
}
/** draw in the monster's z space (same origin as monster()) */
export const inZ = (x, fn) => { x.save(); x.scale(K, K); x.translate(0, -EY); fn(x); x.restore(); };
/** o.to/from in z units (eye midpoint origin). back = behind the body (dark upper arm, lit hand) */
export function arm(x, a, side, o) {
  const sh = a.from || [side * 440, 210], h = a.to, l = a.len || 260, e = a.elbow || ik(sh, h, l, l, a.bend ?? side), w = a.w || 1, col = a.col || (a.back ? C.back : C.mid);
  const p = limb([sh, e, h], (a.rad || [98, 96, 84]).map(q => q * w), 24), hc = a.hcol || (a.back ? C.hand : mix(col, C.hand, .6));
  paint(x, p, a.back ? lin(x, sh[0], sh[1], h[0], h[1], [mix(col, C.dark, .25), col, mix(col, C.hand, .25)]) : lin(x, sh[0], sh[1], h[0], h[1], [side > 0 ? mix(col, C.side, .5) : col, mix(col, C.hand, .5)]), { rim2: a.rim2, rim: a.rim || (a.back ? [0, 7, '#c23a92'] : 0), lo: a.lo, sh: a.noSh ? [] : [[e[0], e[1] + 100, 230, C.dark, .4], [e[0] - side * 30, e[1] - 80, 170, C.hi, a.back ? .12 : .2]] });
  const an = a.rot ?? Math.atan2(h[1] - e[1], h[0] - e[0]);
  at(x, h[0], h[1], q => { q.rotate(an); if (a.under) a.under(q); hand(q, a.hand || 'open', { col: hc, dk: a.dk, flip: a.flip ?? 1, t: o.t, rim: a.handRim, rimD: a.rimD, lit: a.lit }); if (a.item) a.item(q); }, a.hs || 1);
}
function eye(x, cx, cy, s, o) { const { look, lid, lidA, blink, pup, squint = 0 } = o, rx = 90, ry = 86 * (1 + o.wide * .1), cl = max(lid, blink), e = ell(cx, cy, rx, ry), bl = blink > .5; x.save(); x.clip(e); x.fillStyle = lin(x, 0, cy - ry, 0, cy + ry, ['#852c98', '#8f2c92']); x.fillRect(cx - 100, cy - 110, 200, 220);
  const ly = cy - ry + cl * ry * 2.04, a = lidA * (1 - blink) * -s; x.save(); x.translate(cx, ly); x.rotate(a); x.beginPath(); x.rect(-200, 0, 400, 400); x.clip(); x.rotate(-a); x.translate(-cx, -ly); x.fillStyle = C.eye; x.fillRect(cx - 100, cy - 110, 200, 220);
  const pw = 41, ph = lerp(46, 98, pup), px = cx + look[0] * 34, py = cy + 4 + look[1] * 30; x.fillStyle = C.ink; x.fill(rr(px - pw / 2, py - ph / 2, pw, ph, pw / 2)); air(x, cx, ly - 10, 84, '#c98a86', .22, 1.2, .3, a); x.restore();
  if (squint > 0) { x.fillStyle = '#8f2c92'; x.fill(ell(cx - s * 6, cy + ry + 40 - squint * 74, 120, 74)); }
  x.restore(); if (bl || lid > .97) stroke(x, line([[cx - 74, cy + 42], [cx, cy + 78], [cx + 74, cy + 42]]), C.brow, 9); }
function mouth(x, o) {
  const m = o.mouth, w = o.mw;
  if (m === 'o') { const r = lerp(22, 40, o.open); paint(x, ell(0, lerp(150, 172, o.open), r, r * 1.25), C.mouth); return; }
  if (m === 'flat' || m === 'smile') { const c = lerp(150, 230, w), d = m === 'smile' ? 44 : 4; stroke(x, line([[-c, 118], [-c * .5, 118 + d * .8], [0, 118 + d], [c * .5, 118 + d * .8], [c, 118]]), C.mouth, 18); if (m === 'smile') [[-c * .45, 30], [c * .36, 26]].forEach(([tx, h]) => paint(x, rpoly([[tx - 20, 118 + d * .84, 2], [tx + 20, 118 + d * .84, 2], [tx + 17, 126 + d + h, 16], [tx - 17, 126 + d + h, 16]]), C.eye)); return; }
  if (m === 'worry') { const c = lerp(130, 190, w), up = [], lo = []; for (let i = 0; i <= 10; i++) { const u = i / 10, X = lerp(-c, c, u); up.push([X, 122 + sin(u * 14 + o.t * 8) * 7 - sin(u * PI) * 12]); lo.push([X, 172 + sin(u * 14 + o.t * 8 + .6) * 7 - sin(u * PI) * 6]); } const p = blob([...up, ...lo.slice().reverse()], .8); paint(x, p, C.mouth); x.save(); x.clip(p); for (let i = 0; i < 8; i++) { const X = lerp(-c, c, (i + .5) / 8); x.fillStyle = i % 3 === 1 ? C.eyeD : C.eye; x.fill(rr(X - c * .105, 96, c * .21, 52, 12)); x.fill(rr(X - c * .09, 152, c * .19, 50, 12)); } x.restore(); stroke(x, p, C.mouth, 11); return; }
  const cx = lerp(159, 302, w), cy = lerp(98, 38, w), up = lerp(138, 125, w), lo = up + lerp(.35, 1, o.open) * lerp(62, 150, w), n = 26, a = [], b = [];
  for (let i = 0; i <= n; i++) { const q = i / n * 2 - 1; a.push([q * cx, cy + (up - cy) * (1 - q * q)]); b.push([q * cx * (1 + .02 * (1 - abs(q))), cy + (lo - cy) * Math.pow(max(0, 1 - Math.pow(abs(q), 2.2)), .62)]); }
  const p = new Path2D(); a.forEach((q, i) => i ? p.lineTo(...q) : p.moveTo(...q)); b.slice().reverse().forEach(q => p.lineTo(...q)); p.closePath();
  stroke(x, p, C.mouth, lerp(8, 14, w)); paint(x, p, C.mouth, { draw: q => {
    const k = lerp(.56, 1, w), hk = clamp((lo - up) / lerp(62, 133, w), .45, 1.1), U = X => cy + (up - cy) * (1 - (X / cx) ** 2), D = X => cy + (lo - cy) * Math.pow(max(0, 1 - Math.pow(abs(X / cx), 2.2)), .62);
    const T = (X, tw, th, col, bot, rot = 0) => { X *= cx / 302; q.save(); q.translate(X, bot ? D(X) : U(X)); q.rotate(rot); q.fillStyle = col; const h = th * hk * k; q.fill(rr(-tw * k / 2, bot ? -h : -30, tw * k, h + 30, tw * k * .48)); q.restore(); };
    T(-228, 70, 56, C.eye, 0, .12); T(-108, 90, 92, C.eye, 0, .03); T(128, 72, 62, C.eyeD, 0, -.04); T(222, 66, 40, C.eye, 0, -.1); T(22, 84, 66, C.eye, 1); T(206, 62, 40, C.eye, 1, -.42);
  } });
}
export function crown(x, rot = 0) { x.save(); x.rotate(rot); x.fillStyle = '#d9621f'; x.fill(rpoly([[-34, 22, 3], [-50, -40, 4], [-30, -88, 7], [-4, -58, 3], [40, -20, 3]], 4)); x.fillStyle = C.crown2; x.fill(rpoly([[-58, 24, 3], [-98, -44, 7], [-58, -30, 3], [-44, -52, 3], [-34, 22, 3]], 4)); paint(x, rpoly([[-38, 20, 4], [-78, -84, 8], [-12, -58, 4], [9, -122, 8], [58, -24, 6]], 5), lin(x, -60, -60, 50, 20, ['#ffd84a', '#fdc52f', '#f9a826'])); x.fillStyle = 'rgba(255,240,170,.55)'; x.fill(poly([[-70, -72], [-40, 14], [-26, 9], [-52, -66]])); x.restore(); }
export function hardHat(x, rot = 0) { x.save(); x.rotate(rot); const d = new Path2D(); d.moveTo(-172, 10); d.bezierCurveTo(-172, -142, 172, -142, 172, 10); d.closePath(); paint(x, d, '#fdbe32', { sh: [[140, 0, 190, '#ee7f1c', .7], [-80, -90, 110, '#ffe07a', .7]] }); paint(x, rr(-28, -122, 56, 130, 22), '#ffd45a', { sh: [[24, -20, 90, '#f39a22', .6]] }); paint(x, rr(-212, 0, 424, 36, 18), '#ffae22', { sh: [[150, 20, 190, '#e06f16', .7]] }); x.restore(); }

/** o: t, look[-1..1], lid 0..1, lidA, wide, pup, brow:[raise,angle], mouth, mw 0..1 (mouth width), open, belly 'warm'|'soft', armL/armR, crown, hat, rim:[dx,dy,col], legs, seed */
export function monster(x, o = {}) {
  o = { t: 0, look: [0, 0], lid: .4, lidA: .28, wide: 0, pup: 1, brow: [0, 0], mouth: 'grin', mw: 1, open: .85, belly: 'warm', crown: true, seed: 0, sq: 0, faceY: 0, faceR: 0, squint: 0, ...o };
  const t = o.t, br = sin(t * 2.2) * .008 + o.sq, blink = o.noBlink ? 0 : blinkAt(t, o.seed); o.blink = blink;
  x.save(); x.scale(K * (1 - br * .8), K * (1 + br)); x.translate(0, -EY);
  if (o.only === 'eyes') { x.translate((o.faceX || 0) + o.look[0] * 7, o.faceY + o.look[1] * 6); eye(x, -118, 0, -1, o); eye(x, 119, -6, 1, o); if (o.onlyMouth) mouth(x, o); x.restore(); return; }
  for (const [a, s] of [[o.armL, -1], [o.armR, 1]]) if (a && a.back) arm(x, a, s, o);
  // horns
  for (const s of [-1, 1]) { const dy = s > 0 ? 0 : 6; const p = s < 0 ? 'M-295 -168 C-322 -140 -338 -100 -322 -72 C-316 -58 -308 -48 -300 -34 L-218 -84 C-262 -100 -282 -130 -290 -164 Z' : 'M226 -220 C262 -196 282 -160 278 -118 C276 -100 268 -88 262 -72 L172 -124 C206 -146 222 -178 220 -214 Z'; const q = new Path2D(p); x.save(); x.translate(0, dy); paint(x, q, C.horn, { sh: [[s < 0 ? -312 : 256, s < 0 ? -110 : -160, 80, C.hornHi, .55], [s < 0 ? -240 : 200, s < 0 ? -80 : -110, 70, '#cf9f8e', .55]] }); stroke(x, q, C.horn, 5); x.restore(); }
  // body
  const hw = [[-160, 110], [-125, 185], [-75, 250], [15, 335], [95, 405], [190, 462], [300, 515], [430, 552], [540, 560], [660, 540], [760, 470], [812, 330]];
  const B = blob([[0, -178], ...hw.map(([y, w]) => [w, y]), [0, 824], ...hw.slice().reverse().map(([y, w]) => [-w, y])]);
  const warm = o.belly === 'warm';
  // chin line follows the mouth so the muzzle overlaps the belly like a soft jowl
  const mw = o.mw, chin = (o.mouth === 'grin' ? lerp(138, 125, mw) + lerp(.35, 1, o.open) * lerp(62, 150, mw) + lerp(26, 1, mw) : o.mouth === 'o' ? 252 : 226) + o.faceY;
  paint(x, B, lin(x, 0, -178, 0, 620, [[0, warm ? C.top : '#a62d92'], [.4, C.mid], [1, warm ? C.low : '#b32c88']]), { rim2: o.rim2, rim: o.rim, sh: [[640, 420, 560, C.side, warm ? .4 : .85, .8, 1.5], [-600, 260, 380, '#dd4a9c', warm ? .5 : .35, .8, 1.5], [0, -210, 300, '#8a2a9a', .4, 1.4, .6], [-60, 40, 300, '#c93c98', .35, 1.3, .7]], draw: q => {
    if (warm) { const bp = blob([[0, 176], [190, 198], [320, 256], [420, 340], [492, 436], [535, 535], [545, 700], [430, 900], [-430, 900], [-545, 700], [-535, 535], [-492, 436], [-420, 340], [-320, 256], [-190, 198]]); paint(q, bp, lin(q, 0, 190, 0, 640, ['#f0608e', C.belly, '#fd7a88', '#f2608c']), { sh: [[-430, 470, 220, C.belly2, .75, .7, 1.2, .6], [430, 470, 220, C.belly2, .6, .7, 1.2, -.6], [0, 200, 330, '#d9408c', .5, 1.5, .35]] }); }
    else paint(q, ell(0, 462, 392, 292), lin(q, 0, 170, 0, 760, [C.bs, C.bs2]), { sh: [[-170, 290, 280, '#f292bd', .5], [240, 640, 260, '#9a4a9a', .5]] });
    if (warm && o.muzzle !== 0) { const wz = lerp(300, 372, mw), mz = new Path2D(); mz.moveTo(-wz, 40); mz.bezierCurveTo(-wz * .96, chin * .8, -wz * .5, chin + 2, 0, chin + 2); mz.bezierCurveTo(wz * .5, chin + 2, wz * .96, chin * .8, wz, 40); mz.closePath(); paint(q, mz, lin(q, 0, 40, 0, chin, [[0, C.mid, 0], [.45, '#b92c8b', .9], [1, '#c62f8a', 1]])); }
    if (o.under) { q.fillStyle = lin(q, 0, o.under, 0, o.under + 120, [[0, '#7a1a62', 0], [1, '#6a1458', .95]]); q.fillRect(-700, o.under, 1400, 700); }
  } });
  if (o.zipDraw) o.zipDraw(x);
  if (o.legs) for (const s of [-1, 1]) { const k = o.kick ? o.kick(s) * 14 : 0; x.save(); x.scale(s, 1); x.translate(k, 0); const lg = blob([[-438, 770], [-392, 668], [-296, 634], [-196, 676], [-160, 764], [-176, 900], [-210, 1010], [-232, 1112], [-300, 1166], [-392, 1166], [-440, 1118], [-424, 1056], [-398, 1000], [-430, 884]]); paint(x, lg, lin(x, 0, 640, 0, 1160, [s < 0 ? C.mid : mix(C.mid, C.side, .55), s < 0 ? '#9a3088' : C.side]), { sh: [[-180, 760, 170, C.dark, .4], [-400, 700, 160, '#cf4a98', .35]] }); crease(x, [[-388, 1104], [-384, 1136], [-392, 1160]], 9); crease(x, [[-330, 1108], [-328, 1140], [-336, 1164]], 9); x.restore(); }
  // face
  x.save(); x.translate((o.faceX || 0) + o.look[0] * 7, o.faceY + o.look[1] * 6); if (o.faceR) x.rotate(o.faceR);
  eye(x, -118, 0, -1, o); eye(x, 119, -6, 1, o);
  for (const s of [-1, 1]) { const [r, a] = o.brow; x.save(); x.translate(s * 90, -103 - r * 46); x.rotate(s * a); stroke(x, line([[s * 36, -16], [s * 4, -22], [s * -20, -4], [s * -36, 30]]), C.brow, 39); x.restore(); }
  mouth(x, o); x.restore();
  if (o.crown) { const c = o.crown === true ? {} : o.crown; at(x, -130 + (c.dx || 0), -143 + (c.dy || 0), q => crown(q, sin(t * 2.2 + .6) * .025 + (c.rot || 0)), c.s || 1); }
  if (o.hat) at(x, 0, -150 + (o.hat.dy || 0), q => hardHat(q, o.hat.rot || 0));
  for (const [a, s] of [[o.armL, -1], [o.armR, 1]]) if (a && !a.back) arm(x, a, s, o);
  if (o.over) o.over(x);
  x.restore();
}
/** big arm looping round from behind and hugging something in front (z units) */
export function hugArm(x, side, { t = 0, dx = 0, dy = 0, spread = 0 } = {}) {
  x.save(); x.scale(-side, 1); const w = k => sin(t * 2.4 + k) * 4, X = -434 + dx, Y = 527 + dy;
  const loop = blob([[-527, 338, 1], [-610, 346], [-700, 374], [-762, 426], [-786, 490], [-774, 556], [-720, 598], [-620, 618], [-500, 616 + dy * .5], [X + 60, Y + 82], [X + 70, Y - 60], [-480 + dx * .5, 460 + dy * .5], [-556, 452, 1]]);
  const F = [limb([[X, Y - 30], [X + 82, Y - 98 + w(0)]], [56, 46], 6), limb([[X + 40, Y - 20], [X + 172, Y - 62 + w(1) - spread * 14]], [54, 45], 6), limb([[X + 40, Y + 16], [X + 210, Y + 28 + w(2) * .6]], [56, 46], 6), limb([[X + 20, Y + 50], [X + 156, Y + 106 + w(3) * .4 + spread * 12]], [52, 43], 6), ell(X + 44, Y + 2, 110, 86)];
  const p = union([loop, ...F]);
  paint(x, xf(p, 0, 26), rgba('#4a0f48', .55)); // contact shadow
  paint(x, p, lin(x, -780, 0, -200, 0, ['#ad2470', '#bb2a72', '#c03072']), { rim: [0, 6, '#d8508c'], lo: [0, -24, '#7d1a63'], sh: [[-200, 520, 190, '#f0705e', .4], [-700, 380, 200, '#8c1e70', .5], [-560, 610, 220, '#8c1e64', .45]] });
  paint(x, blob([[-529, 350, 1], [-594, 358], [-642, 380], [-652, 408], [-618, 434], [-556, 453, 1], [-546, 400]]), lin(x, -650, 0, -530, 0, ['#8a1c68', '#701456']));
  wedge(x, [X + 122, Y - 8], [X + 192, Y - 32], 19); wedge(x, [X + 122, Y + 74], [X + 186, Y + 72], 18); wedge(x, [X + 82, Y - 60], [X + 122, Y - 92], 14, C.dark, .55); x.restore();
}
/** arms resting on a ledge, seated pose */
export const restArms = { armL: { from: [-430, 270], to: [-640, 780], elbow: [-585, 520], hand: 'rest', rot: 0, rad: [104, 92, 76], lo: [-20, 0, '#8c2682'], noSh: 1 }, armR: { from: [430, 270], to: [640, 780], elbow: [585, 520], hand: 'rest', rot: 0, rad: [104, 92, 76], lo: [22, 0, '#842a86'], noSh: 1 } };

/** the walking hand: two fingers as legs. origin on the table, facing left. a/b = foot positions */
export function walkerHand(x, { t = 0, a = [-60, 0], b = [40, 0], hx = 0, hy = -196, arm: A = [900, -330], grip = 0, rim = '#ff8a5e' } = {}) {
  const foot = r => f => [f[0], f[1] - r], L1 = 96, L2 = 92, LIT = '#c02f8c', DK = '#861c78', DD = '#6a1464';
  const legP = (h, f, r0, r1) => { const g = foot(r1)(f), j = ik(h, g, L1, L2, 1); return { j, g, p: limb([h, j, g], [r0, (r0 + r1) / 2 - 1, r1], 26) }; };
  // far finger
  const F = legP([hx + 52, hy + 36], b, 44, 38); paint(x, F.p, DK, { sh: [[F.g[0] - 6, F.g[1] + 14, 60, '#b32a88', .75], [hx + 52, hy + 40, 90, DD, .8]] });
  // curled ring finger and pinky
  const c1 = ell(hx + 118, hy + 66, 50, 46, .2), c2 = ell(hx + 176, hy + 48, 45, 42, .2); paint(x, c2, DK, { sh: [[hx + 160, hy + 30, 50, '#a3258a', .6]] }); paint(x, c1, mix(DK, LIT, .4), { sh: [[hx + 106, hy + 50, 46, LIT, .8], [hx + 130, hy + 100, 50, DD, .6]] });
  // back of the hand + forearm in one mass, near finger grows out of it
  const w = [hx + 196, hy - 34], N = legP([hx - 34, hy + 22], a, 47, 39), M = union([limb([[hx + 60, hy - 14], w, [lerp(w[0], A[0], .5), lerp(w[1], A[1], .5) + 34], A], [92, 84, 104, 132], 34), blob([[hx - 92, hy + 6], [hx - 74, hy - 62], [hx - 8, hy - 108], [hx + 84, hy - 122], [hx + 172, hy - 108], [hx + 206, hy - 20], [hx + 150, hy + 44], [hx + 60, hy + 66], [hx - 40, hy + 62]]), N.p]);
  paint(x, M, lin(x, 0, hy - 120, 0, hy + 120, ['#cb3a96', LIT, '#a82784']), { rim: [0, 8, rim], draw: q => {
    q.fillStyle = DK; q.fill(cut(blob([[hx + 14, hy + 90], [hx + 40, hy + 24], [hx + 120, hy + 6], [hx + 230, hy + 22], [A[0] * .55, lerp(hy, A[1], .4) + 66], [A[0], A[1] + 40], [A[0] + 60, A[1] + 260], [hx + 260, hy + 190], [hx + 60, hy + 150]]), xf(N.p, 0, 0))); // crisp underside shadow
    air(q, hx - 10, hy - 70, 130, '#e257a6', .45); air(q, N.g[0] - 8, N.g[1] + 6, 60, '#e04a9c', .5); } });
  wedge(x, [hx + 6, hy + 74], [hx + 22, hy + 2], 15, DD, .95); // root of the near finger
  for (const [k, l] of [[-34, 30], [40, 34], [108, 30]]) { const g = new Path2D(); g.moveTo(hx + k, hy - 74); g.quadraticCurveTo(hx + k + 18, hy - 74 + l * .6, hx + k + 8, hy - 74 + l * 1.5); stroke(x, g, rgba(DD, .42), 8); }
  // knee crease + nail
  { const g = new Path2D(); g.moveTo(N.j[0] + 26, N.j[1] - 14); g.quadraticCurveTo(N.j[0] + 8, N.j[1] - 6, N.j[0] - 4, N.j[1] + 8); stroke(x, g, rgba(DD, .5), 7); }
  // thumb, swings like a little arm
  const sw = sin((a[0] - b[0]) * .012) * 26, T = limb([[hx - 34, hy - 26], [hx - 112, hy - 18 + grip * 16], [hx - 128 + sw * .5 + grip * 30, hy + 46 + grip * 26]], [42, 38, 32], 22);
  paint(x, xf(T, 8, 12), rgba(DD, .5)); paint(x, T, lin(x, hx - 150, hy - 50, hx - 60, hy + 70, ['#d8469c', LIT, '#a02480']), { rim: [2, 7, rim], sh: [[hx - 96, hy + 50, 60, DK, .55]] });
}
/** side-on shadow head that chomps things. origin = jaw hinge, faces left. open 0..1 */
export function chomper(x, { open = 0, t = 0, look = [-.5, .2], lid = .3 } = {}) {
  const a = open * .62, body = '#3a0f58', R = 380;
  const jaw = (s, ang) => { x.save(); x.rotate(ang); const p = s < 0 ? blob([[40, 6, 1], [-120, 0], [-352, -10, 1], [-404, -60], [-392, -190], [-300, -330], [-130, -412], [60, -404], [230, -330], [300, -160], [250, 20], [120, 60]]) : blob([[40, -6, 1], [-120, 2], [-330, 6, 1], [-372, 50], [-340, 150], [-220, 240], [-20, 280], [180, 250], [250, 90], [160, -20]]);
    // teeth behind the lip
    const T = (px, w, h, c = C.eye) => paint(x, rpoly([[px - w / 2, s < 0 ? -24 : 24, 4], [px + w / 2, s < 0 ? -24 : 24, 4], [px + w * .44, s < 0 ? h : -h, w * .42], [px - w * .44, s < 0 ? h : -h, w * .42]], 6), c, { sh: [[px + w * .3, 0, w * .9, '#cf9a86', .45]] });
    if (s < 0) { T(-318, 74, 62); T(-222, 92, 92); T(-118, 76, 56, C.eyeD); T(-40, 60, 40); } else { T(-288, 80, 66); T(-176, 70, 52); T(-84, 76, 58, C.eyeD); }
    paint(x, p, lin(x, 0, s < 0 ? -400 : 0, 0, s < 0 ? 0 : 300, s < 0 ? ['#8f2586', '#5a1a6e', body] : [body, '#4b1566', '#2f0c4c']), { rim: s < 0 ? [8, 10, '#f04a9c'] : [6, -6, '#7a2080'], sh: [[s < 0 ? 240 : 260, s < 0 ? 40 : 60, 360, '#2a0c48', .95]] }); x.restore(); };
  x.save(); paint(x, blob([[-40, -330], [120, -402], [420, -470], [1700, -560, 1], [1700, 560, 1], [380, 420], [80, 300], [-60, 160], [-90, -60]]), lin(x, 0, -420, 0, 380, ['#7a2080', '#4b1666', '#2a0c48']), { rim: [0, 9, '#d43a92'], sh: [[500, 60, 620, '#22093e', .85]] });
  jaw(1, -a * .8);
  x.save(); x.rotate(a); const h1 = new Path2D('M-70 -396 C-120 -470 -110 -560 -40 -600 C-50 -530 -10 -490 60 -470 L70 -380 Z'); paint(x, h1, '#caa195', { rim: [6, 6, '#fbe6c4'], sh: [[20, -400, 110, '#6a3a6a', .7]] });
  x.restore(); jaw(-1, a);
  x.save(); x.rotate(a); x.translate(-196, -214); const e = ell(0, 0, 78, 74); x.save(); x.clip(e); x.fillStyle = '#7a2088'; x.fillRect(-90, -90, 180, 180); x.save(); x.translate(0, -74 + lid * 150); x.rotate(-.3); x.fillStyle = C.eye; x.fillRect(-150, 0, 300, 300); x.restore(); x.restore(); x.save(); x.clip(e); x.translate(0, -74 + lid * 150); x.rotate(-.3); x.beginPath(); x.rect(-150, 0, 300, 300); x.clip(); x.rotate(.3); x.translate(0, 74 - lid * 150); x.fillStyle = C.ink; x.fill(rr(-18 + look[0] * 32, -44 + look[1] * 30, 36, 88, 18)); x.restore();
  stroke(x, line([[-92, -96], [-20, -108], [54, -66]]), '#2a0f50', 32); x.restore(); x.restore();
}
