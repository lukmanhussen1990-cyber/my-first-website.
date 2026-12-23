// The girl. Geometry measured from the reference: 3/4 head in "z" px (2x crop, K=.544), front head in own units.
// Origin: pelvis. Neck base (0,-158). Ground (standing) y=+214.
import * as L from './lib.mjs';
import { blinkAt } from './monster.mjs';
const { Path2D, blob, line, ell, rr, limb, ik, paint, air, stroke, at, lerp, clamp, sin, cos, abs, max, min, PI, mix, rgba, lin, rpoly, union, xf } = L;
export const G = { skin: '#fd9c84', lite: '#ffc9ae', skin2: '#ee877b', skin3: '#ea7a70', hair: '#0b1560', hairB: '#0a2788', hairHi: '#16247e', top: '#fb5f38', top2: '#c42d4c', topHi: '#ff7c45', topF: '#ee5238', pants: '#0f1a68', pants2: '#0a0f45', shoe: '#0c1048', ink: '#0c1a72', white: '#fdecd6', mouth: '#bd285b', tongue: '#fb6f76' };
export const K = .544, GROUND = 214;
const at2 = (pts, cx, cy, a, dy) => line(pts.map(([px, py]) => [cx + (px - cx) * cos(a) - (py - cy) * sin(a), cy + dy + (px - cx) * sin(a) + (py - cy) * cos(a)]));

// ---------- hands: wrist at 0,0, +x forward, unit = 40 wide wrist
const HANDS = {
  open: { p: () => union([blob([[-16, -27], [12, -31], [42, -27], [72, -25], [100, -27], [116, -16], [114, 2], [94, 19], [58, 31], [18, 32], [-16, 27]]), limb([[-4, -14], [18, -34], [40, -46]], [20, 17, 13], 12)]), l: [[[62, -4], [94, -14], .4], [[66, 8], [94, -1], .4]] },
  relax: { p: () => union([ell(34, 0, 46, 43), limb([[24, -26], [46, -46]], [17, 14], 6)]), l: [] },
  point: { p: () => union([ell(30, 4, 42, 39), limb([[36, -16], [78, -20], [108, -20]], [15, 14, 12.5], 12), limb([[10, -22], [30, -44]], [14, 12], 6)]), l: [[[40, 4], [66, 2], .5], [[38, 20], [60, 19], .5]] },
  hold: { p: () => union([ell(30, 0, 44, 41), limb([[16, -26], [48, -36]], [15, 13], 6)]), l: [[[44, -8], [70, -8], .5], [[46, 6], [72, 6], .5], [[42, 20], [66, 21], .5]] },
  fist: { p: () => ell(32, 0, 44, 42), l: [[[48, -14], [72, -12], .5], [[50, 2], [75, 3], .5], [[46, 18], [68, 19], .5]] },
  flat: { p: () => union([blob([[-16, -22], [16, -30], [48, -26], [78, -12], [84, 6], [70, 16], [20, 18], [-16, 20]]), limb([[10, 4], [30, 16]], [14, 11], 6)]), l: [[[48, -8], [72, 2], .4], [[36, 0], [58, 9], .4]] },
};
/** arm + hand as one seamless shape. s shoulder, j elbow, h wrist, an hand angle */
function armShape(s, j, h, an, type, flip, ar, hr) {
  const H = HANDS[type] || HANDS.relax, k = hr / 40;
  const hand = xf(H.p(), h[0], h[1], an, k, k * flip);
  return { p: union([limb([s, j, h], [ar, ar * .97, ar * .84], 20), hand]), hand, lines: q => at(q, h[0], h[1], z => { z.scale(1, flip); for (const [a, b, o] of H.l) stroke(z, line([[a[0] * k, a[1] * k], [(a[0] + b[0]) / 2 * k, (a[1] + b[1]) / 2 * k - 1.5], [b[0] * k, b[1] * k]]), rgba(G.skin3, o), 4 * k); }, 1, an) };
}

/** eye: dark almond with an offset white, so the lash line has weight */
export function gEye(x, e, o, s) {
  const { cx, cy, rx, ry, wx, wy, ix, iy, irx, iry, hx, hy, hr, flat } = e, lid = max(o.lid, o.wink && s < 0 ? 1 : 0, o.blink);
  if (lid > .82) { stroke(x, line(o.happy ? [[cx - rx, cy + 9], [cx, cy - 10], [cx + rx, cy + 9]] : [[cx - rx, cy + 5], [cx, cy + 14], [cx + rx, cy + 5]]), G.ink, 6.5); if (!o.happy) stroke(x, line([[cx - s * rx * .98, cy + 5], [cx - s * rx * 1.28, cy + 9]]), G.ink, 4.5); return; }
  const wy_ = 1 + o.wide * .12, top = cy - ry * wy_, y = lerp(top + flat, cy + ry * .9, lid), a = lerp(e.la, 0, o.wide) + o.lidA * -s;
  x.save(); const c = new Path2D(); const X = 60; c.moveTo(cx - X, y - a * X - (o.wide ? 8 * o.wide : 0)); c.lineTo(cx + X, y + a * X - (o.wide ? 8 * o.wide : 0)); c.lineTo(cx + X, cy + 90); c.lineTo(cx - X, cy + 90); c.closePath(); x.clip(c);
  x.save(); x.translate(cx, cy); x.scale(1, wy_); x.translate(-cx, -cy);
  x.fillStyle = G.ink; x.fill(ell(cx, cy, rx, ry)); const W = ell(wx, wy, rx * .955, ry * .945); x.fillStyle = G.white; x.fill(W); x.clip(ell(cx, cy, rx, ry));
  const px = ix + o.look[0] * e.mx, py = iy + o.look[1] * e.my; x.fillStyle = lin(x, 0, py - iry, 0, py + iry, ['#0a1458', '#0b165f', '#1b3196']); x.fill(ell(px, py, irx, iry));
  x.fillStyle = '#fffaf0'; x.fill(ell(px + hx, py + hy, hr, hr * 1.2, .3)); x.fillStyle = 'rgba(120,160,255,.35)'; x.fill(ell(px + irx * .25, py + iry * .5, irx * .42, iry * .26, -.3)); x.restore();
  // heavy lid edge
  x.clip(ell(cx, cy, rx * 1.03, ry * 1.04 * wy_)); stroke(x, line([[cx - X, y - a * X], [cx + X, y + a * X]]), G.ink, lid > .1 || flat > 2 ? 10 : 5); x.restore();
  if (lid > .06) { stroke(x, line([[cx - rx * .9, y - a * rx * .9 - 9], [cx, y - 13], [cx + rx * .86, y + a * rx * .86 - 9]]), rgba('#e47f72', .55 * min(1, lid * 3)), 3); }
}

const EL = { cx: -12.2, cy: -5.4, rx: 34, ry: 34, wx: -14.8, wy: -1.2, ix: -12.2, iy: -4, irx: 17.7, iry: 27, hx: -2.6, hy: -10, hr: 5.6, mx: 16, my: 9, flat: 0, la: 0 }, ER = { cx: 76.2, cy: -15.6, rx: 18.6, ry: 29.3, wx: 74.2, wy: -11.8, ix: 76.2, iy: -14, irx: 11, iry: 25.5, hx: -1.6, hy: -9.3, hr: 4, mx: 7.5, my: 9, flat: 0, la: 0 };
const smudge = (x, list, s = 1) => list.forEach(([a, b, r, q, ro = 0]) => { x.save(); x.translate(a, b); x.rotate(ro); x.fillStyle = rgba('#6b3350', q); x.fill(blob([[-r * 1.2, -r * .1], [-r * .4, -r * .62], [r * .5, -r * .5], [r * 1.3, -r * .15], [r * .7, r * .45], [-r * .2, r * .55]])); x.restore(); });
// ---------- head. part: 'back' (hair behind the body) | 'front' (face, fringe, ear) | undefined both
export function girlHead(x, o = {}, part) {
  o = { t: 0, turn: .6, look: [0, 0], lid: 0, lidA: 0, brow: [0, 0], mouth: 'smile', open: .7, sway: 0, seed: 3, wide: 0, ...o };
  const bl = max(o.lid, o.noBlink ? 0 : blinkAt(o.t, o.seed, 2.9)), sw = o.sway + sin(o.t * 1.6) * 3;
  if (o.back) { if (part !== 'back') backHead(x, sw); return; }
  if (abs(o.turn) < .3) { if (part !== 'front') frontBack(x, o, sw * .6); if (part !== 'back') front(x, o, bl, sw * .6); return; }
  x.save(); if (o.turn < 0) x.scale(-1, 1); x.scale(K, K); const lk = [o.turn < 0 ? -o.look[0] : o.look[0], o.look[1]];
  if (part !== 'front') {
    const hb = blob([[-85, -288], [45, -262], [128, -200], [172, -128], [178, -70], [208, -14], [254 + sw * .4, 36], [254 + sw * .5, 102], [206 + sw * .4, 158], [105, 214], [-60, 222], [-250 + sw * .5, 240], [-385 + sw, 250], [-462 + sw * 1.4, 238], [-532 + sw * 1.8, 196], [-562 + sw * 2, 126], [-534 + sw * 1.8, 56], [-466 + sw * 1.2, -4], [-394 + sw * .5, -52], [-364, -112], [-304, -202], [-214, -266]]);
    paint(x, hb, G.hair, { rim: o.rimH, sh: [[240, 130, 260, G.hairB, .95], [-200, -220, 220, G.hairHi, .3], ...(o.hairSh || [])] });
  }
  if (part === 'back') { x.restore(); return; }
  const F = blob([[-170, -20], [-152, 60], [-98, 140], [-10, 178], [62, 168], [122, 122], [153, 60], [152, 12], [142, -52], [112, -130], [40, -230], [-110, -200]]);
  paint(x, F, G.skin, { sh: [[20, 200, 230, G.lite, .95, 1.2, .75], [-120, -60, 170, G.skin2, .3], [-20, -170, 200, G.skin3, .34, 1.2, .5], [-60, 78, 74, '#ff8a7c', .2], [128, 62, 44, '#ff8a7c', .16], ...(o.faceSh || [])] });
  x.save(); x.scale(1.47, 1.47); { const E = { look: lk, lid: bl > .84 ? 1 : o.lid, blink: bl, lidA: o.lidA, wide: o.wide, happy: o.happy, wink: o.wink }; gEye(x, EL, E, -1); gEye(x, ER, { ...E, wink: 0 }, 1); } x.restore();
  const [br, ba] = o.brow; at(x, -30, -90 - br * 20, q => stroke(q, new Path2D('M-22 4 Q0 -6 22 -3'), G.hair, 23), 1, ba); at(x, 98, -103 - br * 20, q => stroke(q, new Path2D('M-13 2 Q2 -7 14 4'), G.hair, 21), 1, -ba);
  stroke(x, new Path2D('M84 12 Q112 23 90 36'), '#ef8178', 8.5);
  const m = o.mouth; if (m === 'open') { const h = lerp(22, 62, o.open), p = rpoly([[32, 54, 9], [70, 58, 40], [109, 50, 9], [100, 58 + h * .7, 24], [70, 60 + h, 26], [42, 58 + h * .72, 24]]); paint(x, p, G.mouth, { draw: q => { q.fillStyle = G.tongue; q.fill(ell(62, 62 + h * .9, 32, h * .5)); } }); }
  else if (m === 'o') paint(x, ell(74, 80, 12 + o.open * 9, 14 + o.open * 15), G.mouth, { sh: [[74, 100, 24, G.tongue, .8]] });
  else stroke(x, line({ smile: [[40, 70], [72, 84], [102, 66]], flat: [[46, 78], [74, 76], [100, 74]], frown: [[44, 88], [74, 72], [100, 82]], smirk: [[46, 80], [78, 82], [104, 62]] }[m] || [[40, 70], [72, 84], [102, 66]]), '#c0364a', 10);
  const fr = new Path2D('M-170 -4 L-101 -148 C-101 -140 -100 -130 -100 -119 C-60 -112 -10 -112 14 -122 C40 -134 44 -166 33 -206 C62 -182 86 -148 96 -126 L118 -120 C140 -112 160 -100 178 -92 C184 -130 160 -176 128 -200 C104 -240 74 -254 45 -262 C0 -290 -50 -294 -85 -288 C-150 -286 -190 -276 -214 -266 C-262 -244 -290 -222 -304 -202 C-340 -160 -356 -132 -364 -112 C-376 -84 -384 -64 -394 -52 L-300 10 Z');
  const frS = [[-200, -220, 220, G.hairHi, .3], [170, -110, 90, G.hairB, .5], ...(o.hairSh || [])]; paint(x, fr, G.hair, { sh: frS });
  if (o.rimH) { x.save(); const cl = new Path2D(); cl.moveTo(-600, -400); cl.lineTo(600, -400); cl.lineTo(600, -96); cl.lineTo(150, -118); cl.lineTo(60, -200); cl.lineTo(-330, -200); cl.lineTo(-600, -40); cl.closePath(); x.clip(cl); paint(x, fr, G.hair, { rim: o.rimH, sh: frS }); x.restore(); }
  paint(x, ell(-212, 47, 67, 70), G.skin, { sh: [[-200, 90, 80, G.lite, .35], [-160, 40, 60, G.skin2, .3]] });
  if (o.sweat) for (const [a, b, s] of [[-128, -40, 1], [-70, 100, .9]]) at(x, a, b + ((o.t * 40 + a + 400) % 30), q => { const d = new Path2D('M0 -34 C10 -14 18 -4 18 8 C18 22 8 28 0 28 C-8 28 -18 22 -18 8 C-18 -4 -10 -14 0 -34 Z'); paint(q, d, '#ffd9c9'); q.fillStyle = '#fff'; q.fill(ell(-5, 10, 4, 6)); }, s);
  if (o.soot) smudge(x, [[-86, 78, 36, .34, -.3], [-70, 96, 22, .3, .2], [118, 52, 20, .34, .5], [10, 142, 26, .28, .1], [20, -96, 22, .26, -.2], [-212, 62, 26, .26, .4]]);
  x.restore();
}
function backHead(x, sw) { const p = blob([[0, -158], [70, -138], [112, -80], [128, -22], [160 + sw * .3, 22], [158 + sw * .4, 74], [112, 100], [0, 104], [-112, 100], [-158 + sw * .4, 74], [-160 + sw * .3, 22], [-128, -22], [-112, -80], [-70, -138]]); paint(x, p, G.hair, { sh: [[-50, -100, 110, G.hairHi, .4], [90, 60, 130, G.hairB, .6]] }); stroke(x, line([[-10, -140], [-30, -60], [-22, 60]]), rgba('#2136a0', .5), 5); stroke(x, line([[40, -130], [66, -40], [58, 60]]), rgba('#2136a0', .4), 5); }
function frontBack(x, o, sw) { // two flipped lobes each side
  const s = (a, k) => a.map(([px, py, c]) => [k * px + sw * .6, py, c]);
  const inner = blob([[0, -150], [92, -112], [118, -40], [122, 40], [106, 84], [58, 95], [0, 92], [-58, 95], [-106, 84], [-122, 40], [-118, -40], [-92, -112]]);
  const lobe = k => { const p = blob(s([[60, -140], [96, -108], [116, -62], [134, -28], [156, 2], [164, 34], [152, 62], [131, 74, 1], [127, 52], [112, 44], [80, -40]], k)); return p; };
  for (const p of [inner, lobe(-1), lobe(1)]) paint(x, p, G.hair, { rim: p === inner ? 0 : o.rimH, sh: [[90, 60, 120, G.hairB, .55], [-50, -110, 120, G.hairHi, .35]] });
}
function front(x, o, bl, sw) {
  const [br, ba] = o.brow, T = o.turn * 26;
  for (const s of [-1, 1]) paint(x, ell(s * 97, -2, 26, 28), G.skin, { sh: [[s * 82, 4, 30, G.skin2, .5]] });
  paint(x, blob([[0, 76], [-46, 66], [-78, 34], [-88, -12], [-80, -66], [-40, -112], [40, -112], [80, -66], [88, -12], [78, 34], [46, 66]]), G.skin, { sh: [[0, 84, 110, G.lite, .6, 1.2, .7], [0, -80, 100, G.skin3, .4, 1.2, .5], [-43 + T * .5, 15, 27, '#ee7f70', .75, 1, .42], [47 + T * .5, 15, 27, '#ee7f70', .75, 1, .42], ...(o.faceSh || [])] });
  for (const s of [-1, 1]) { const ex = s * 45 + T, ey = -15, rx = 23.5, ry = 24.5 * (1 + o.wide * .1); if (bl > .84) { stroke(x, line(o.happy ? [[ex - 19, ey + 8], [ex - 9, ey - 6], [ex, ey - 9], [ex + 9, ey - 6], [ex + 19, ey + 8]] : [[ex - 21, ey + 4], [ex, ey + 11], [ex + 21, ey + 4]]), G.ink, 5.6); }
    else { x.save(); x.clip(ell(ex, ey, rx, ry)); x.fillStyle = mix(G.skin, G.skin2, .4); x.fillRect(ex - 40, ey - 40, 80, 80); const ly = ey - ry - 3 + bl * ry * 2; x.beginPath(); x.moveTo(ex - 40, ly - s * o.lidA * 40); x.lineTo(ex + 40, ly + s * o.lidA * 40); x.lineTo(ex + 40, ey + 50); x.lineTo(ex - 40, ey + 50); x.closePath(); x.clip(); x.fillStyle = G.white; x.fillRect(ex - 40, ey - 40, 80, 80); const px = ex + o.look[0] * 11, py = ey + 1 + o.look[1] * 7; x.fillStyle = lin(x, 0, py - 20, 0, py + 20, ['#0a1560', '#0a1560', '#152a92']); x.fill(ell(px, py, 16.5, 20)); x.fillStyle = '#fff8ea'; x.fill(ell(px - 3.5, py - 7.5, 4.4, 5)); x.restore(); if (bl < .12) { const a = new Path2D(); a.ellipse(ex, ey, rx * 1.02, ry * 1.03, 0, PI * (s < 0 ? 1.04 : 1.14), PI * (s < 0 ? 1.86 : 1.96)); stroke(x, a, G.ink, 5); } else stroke(x, line([[ex - 25, ey - ry + bl * ry * 2 - s * o.lidA * 25], [ex + 25, ey - ry + bl * ry * 2 + s * o.lidA * 25]]), G.ink, 5); }
    stroke(x, at2([[ex - 13, -54], [ex, -56], [ex + 13, -55]], ex, -55, s * -ba, -br * 10), G.hair, 12.5); }
  stroke(x, line([[T * 1.2 - 7, 7], [T * 1.2 - 1, 3], [T * 1.2 + 7, 7]]), '#ee7d6c', 5); const m = o.mouth, mx = T * 1.1;
  if (m === 'open') { const h = lerp(10, 30, o.open), p = rpoly([[mx - 22, 21, 5], [mx, 24, 20], [mx + 22, 20, 5], [mx + 14, 24 + h * .8, 12], [mx, 26 + h, 12], [mx - 14, 24 + h * .8, 12]]); paint(x, p, '#a83248', { draw: q => { q.fillStyle = G.tongue; q.fill(ell(mx, 27 + h, 13, h * .42)); q.fillStyle = '#fff3e2'; q.fill(rr(mx - 20, 14, 40, 10, 4)); } }); }
  else if (m === 'o') paint(x, ell(mx, 34, 6 + o.open * 4, 7 + o.open * 7), '#a83248'); else stroke(x, line({ smile: [[mx - 19, 22], [mx - 9, 29], [mx + 1, 31], [mx + 11, 29], [mx + 20, 22]], flat: [[mx - 14, 29], [mx, 29], [mx + 14, 29]], frown: [[mx - 14, 34], [mx, 26], [mx + 14, 34]], smirk: [[mx - 14, 29], [mx + 2, 31], [mx + 17, 21]] }[m] || [[mx - 19, 22], [mx, 31], [mx + 20, 22]]), '#9c3340', 4.4);
  const fr = new Path2D('M-89 -27 C-88 -44 -80 -66 -70 -84 C-73 -74 -74 -68 -73 -61 C-50 -66 -24 -67 1 -66 C15 -74 23 -86 27 -104 C31 -92 32 -80 31 -64 L53 -62 C52 -72 53 -80 55 -90 C57 -78 58 -70 60 -61 L88 -52 C90 -44 90 -36 89 -27 C97 -32 106 -30 113 -21 C118 -46 116 -58 114 -66 C108 -92 100 -106 90 -116 C74 -138 60 -148 44 -152 C34 -156 24 -156 16 -152 C0 -160 -30 -160 -48 -150 C-70 -140 -84 -128 -94 -114 C-108 -92 -114 -76 -118 -58 C-120 -44 -118 -30 -113 -21 C-106 -30 -97 -32 -89 -27 Z');
  paint(x, fr, G.hair, { rim: o.rimH, sh: [[-40, -130, 110, G.hairHi, .4]] });
  if (o.soot) smudge(x, [[-50, 38, 18, .34, -.3], [58, 30, 14, .32, .4], [14, 60, 12, .28]]);
}

// ---------- body
/** legs: 'stand'|'sit'|'walk'|'none'; chub 0..1 (1 = close-up proportions with balloon sleeves); arms {to,hand,rot,elbow,bend,front,over,item,under} in pelvis space */
export function girl(x, o = {}) {
  o = { t: 0, turn: .6, lean: 0, legs: 'stand', ph: 0, head: {}, bob: 0, chub: 1, ...o };
  const t = o.t, d = o.turn < 0 ? -1 : 1, q34 = abs(o.turn) >= .3, c = o.chub, H = o.head;
  const ar = lerp(25, 34, c), hr = lerp(28, 41, c), al = lerp(80, 100, c);
  const head = part => at(x, (q34 ? lerp(30, 62, c) * d : 0) + (H.dx || 0), (q34 ? -294 : -261) + (H.dy || 0), q => girlHead(q, { t, turn: o.turn, ...H }, part), 1, H.tilt || 0);
  x.save(); x.translate(0, o.bob);
  // hair falls behind everything
  x.save(); x.rotate(o.lean); if (!H.back) head('back'); x.restore();
  // legs
  const PL = (near) => near ? G.pants : mix(G.pants, G.pants2, .4);
  const leg = (h, f, near, a = 0) => { const j = ik(h, f, 104, 104, -d), e = [lerp(j[0], f[0], .74), lerp(j[1], f[1], .74)]; paint(x, limb([[lerp(j[0], f[0], .6), lerp(j[1], f[1], .6)], f], [15, 14], 5), G.skin2); at(x, f[0], f[1], q => paint(q, rpoly([[-19, -14, 10], [6, -15, 9], [40, 0, 12], [41, 14, 8], [-21, 14, 9]], 9), near ? '#141a5c' : G.shoe, { sh: [[-2, -12, 26, '#3a48b0', .5]] }), 1, a * d, 1) ; paint(x, limb([h, j, e], [48, 41, 31], 18), PL(near), { sh: [[j[0] + 14 * d, j[1] + 40, 110, G.pants2, .45]] }); };
  let nearLeg = null;
  if (o.legs === 'walk') { const F = q => { const s = sin(q), k = cos(q); return [s * 78 * d, GROUND - 14 - max(0, k) * 40 - o.bob, max(0, k) * .5 - max(0, -s) * .3]; }; const a = F(o.ph + PI), b = F(o.ph); leg([-8 * d, -6], a, false, a[2]); nearLeg = () => leg([8 * d, -6], b, true, b[2]); }
  else if (o.legs === 'stand') { leg([26, -4], o.footR || [34, GROUND - 14 - o.bob], false); nearLeg = () => leg([-24, -4], o.footL || [-32, GROUND - 14 - o.bob], true); }
  else if (o.legs === 'sit') { const k = o.kick || [0, 0]; paint(x, rr(-72, -30, 144, 78, 30), mix(G.pants, G.pants2, .8)); [[-1, 0], [1, 1]].forEach(([s, i]) => { const f = [s * 50 + 4 * s + k[i] * 16, 236 - abs(k[i]) * 6]; paint(x, limb([[s * 52, 190], [f[0], f[1] - 8]], [21, 20], 5), G.skin, { sh: [[s * 52, 196, 30, G.skin2, .8]] }); at(x, f[0], f[1] + 18, q => paint(q, blob([[-24, -20], [-10, -12], [10, -12], [24, -20], [27, 12], [14, 42], [-12, 42], [-27, 12]]), G.shoe, { sh: [[-10, 0, 26, '#2a3790', .5]] })); paint(x, blob([[s * 60 - 44, 40], [s * 60 - 22, 14], [s * 60 + 14, 12], [s * 60 + 42, 40], [s * 58 + 42, 110], [lerp(s * 56, f[0], .8) + 37, 200], [lerp(s * 56, f[0], .8) + 30, 212, 1], [lerp(s * 56, f[0], .8) - 32, 212, 1], [lerp(s * 56, f[0], .8) - 37, 200], [s * 58 - 44, 110]]), '#13204f', { rim: o.rimT ? [o.rimT[0], o.rimT[1], '#34406f'] : 0, sh: [[s * 60 + 30, 120, 90, G.pants2, .6], [s * 60 - 16, 40, 70, '#27357e', .5]] }); }); }
  x.rotate(o.lean);
  // shoulders
  const S = q34 ? { near: [-d * lerp(66, 73, c), lerp(-116, -127, c)], far: [d * lerp(66, 91, c), lerp(-114, -122, c)] } : { near: [-d * 90, -112], far: [d * 90, -112] };
  const R = q34 ? { near: [lerp(48, 82, c), lerp(54, 75, c)], far: [lerp(36, 50, c), lerp(48, 62, c)] } : { near: [lerp(36, 58, c), lerp(52, 62, c)], far: [lerp(36, 58, c), lerp(52, 62, c)] };
  const A = { near: d > 0 ? o.armL : o.armR, far: d > 0 ? o.armR : o.armL };
  const sleeve = k => { if (!q34) return; const p = S[k], n = k === 'near', [rx, ry] = R[k];
    paint(x, blob([[p[0] - rx, p[1] + ry * .05], [p[0] - rx * .7, p[1] - ry * .7], [p[0], p[1] - ry], [p[0] + rx * .7, p[1] - ry * .7], [p[0] + rx, p[1] + ry * .05], [p[0] + rx * .72, p[1] + ry * .7], [p[0], p[1] + ry], [p[0] - rx * .72, p[1] + ry * .7]]), n ? G.top : '#f0553a', { rim: o.rimT, sh: n ? [[p[0] - d * rx * .95, p[1] + ry * .8, rx * 1.3, G.top2, 1], [p[0] + d * rx * .35, p[1] + ry * .1, rx, G.topHi, .55]] : [[p[0] - d * rx * .4, p[1] + ry * 1.1, rx * 1.5, G.top2, .75], [p[0] + d * rx * .3, p[1] - ry * .3, rx, G.topHi, .3]] }); };
  const un = p => p && [p[0] * cos(o.lean) + p[1] * sin(o.lean), -p[0] * sin(o.lean) + p[1] * cos(o.lean)];
  for (const k of ['near', 'far']) { const a = A[k]; if (a && a.world) A[k] = { ...a, to: un(a.to), elbow: un(a.elbow), from: un(a.from), rot: a.rot === undefined ? undefined : a.rot - o.lean }; }
  const arm = k => { const a = A[k]; if (!a) return; const n = k === 'near', side = S[k][0] < 0 ? -1 : 1;
    const s = a.from || (q34 ? (n ? [S[k][0] - d * 16 * c, S[k][1] + R[k][1] * .86] : [S[k][0] + d * 4, S[k][1] + R[k][1] * .12]) : [S[k][0] - side * 8, S[k][1] + R[k][1] * .5]), h = a.to, j = a.elbow || ik(s, h, al, al, a.bend ?? (q34 ? (n ? -d : d) : -side)), an = a.rot ?? Math.atan2(h[1] - j[1], h[0] - j[0]);
    if (a.under) at(x, h[0], h[1], a.under, 1, a.itemRot ?? an);
    const M = armShape(s, j, h, an, a.hand, a.flip ?? (n ? -d : d), ar, hr);
    paint(x, M.p, G.skin, { rim: a.rim, sh: a.sh || [[h[0] + cos(an) * 30, h[1] + sin(an) * 30 - 10, 130, n ? '#e8948b' : G.lite, n ? .75 : .85], [s[0], s[1], 66, G.skin2, .45]] }); M.lines(x);
    if (a.item) at(x, h[0], h[1], a.item, 1, a.itemRot ?? an); };
  const late = k => A[k] && A[k].over;
  const farLate = () => { if (!q34) return arm('far'); const p = S.far, [rx, ry] = R.far, c = new Path2D(); c.rect(-2000, -2000, 4000, 4000); c.addPath(ell(p[0], p[1], rx * .99, ry * .99)); x.save(); x.clip(c, 'evenodd'); arm('far'); x.restore(); };
  if (!late('far')) arm('far'); sleeve('far');
  if (nearLeg) { x.rotate(-o.lean); nearLeg(); x.rotate(o.lean); }
  // hips + top
  if (o.legs !== 'sit') paint(x, blob(q34 ? [[-54 * d, -26, 1], [46 * d, -26, 1], [58 * d, 6], [44 * d, 40], [-20 * d, 60], [-68 * d, 16]] : [[-66, -26, 1], [66, -26, 1], [74, 16], [34, 44], [-34, 44], [-74, 16]]), G.pants);
  if (q34) { const w = lerp(.92, 1, c); paint(x, blob([[-18 * d, -188], [48 * d, -190], [70 * d * w, -122], [62 * d * w, -66], [44 * d * w, -14, 1], [-10 * d, -10], [-66 * d * w, -16, 1], [-62 * d * w, -90], [-52 * d, -150]]), lin(x, 0, -190, 0, -10, [G.topF, '#e94c39', '#d93c41']), { rim: o.rimT, sh: [[-d * 66, -14, 120, G.top2, .85], [d * 30, -130, 80, G.topHi, .4]] }); }
  else { const sl = lerp(0, 1, c), bodyP = blob([[-30, -168], [0, -160], [30, -168], [74, -164], [104 + sl * 24, -138], [126 + sl * 26, -96], [122 + sl * 24, -66], [84 + sl * 4, -56, 1], [76, -78, 1], [76, -40], [72, -8, 1], [0, 2], [-72, -8, 1], [-76, -40], [-76, -78, 1], [-84 - sl * 4, -56, 1], [-122 - sl * 24, -66], [-126 - sl * 26, -96], [-104 - sl * 24, -138], [-74, -164]]);
    if (!late('near')) arm('near');
    paint(x, bodyP, lin(x, 0, -168, 0, 0, ['#f8733a', '#f56a38', '#e0503f']), { rim: o.rimT, sh: [[0, 10, 130, '#d8433f', .6, 1.2, .5], ...[-1, 1].map(s => [s * 82, -62, 50, '#c2362f', .75, .62, 1.05])] }); }
  // neck
  const nx = q34 ? 26 * d : 0; paint(x, q34 ? blob([[-8 * d, -214], [54 * d, -214], [47 * d, -172], [28 * d, -156], [6 * d, -168], [-9 * d, -186]]) : blob([[-26, -200], [26, -200], [27, -170], [0, -152], [-27, -170]]), '#f98d7e', { sh: [[nx - 4 * d, -206, 46, '#e2706a', .75]] });
  if (o.bag) o.bag(x);
  if (o.mid) o.mid(x);
  sleeve('near'); if (q34 && !late('near')) arm('near');
  if (H.back) head(); else head('front');
  if (late('near')) arm('near'); if (late('far')) farLate();
  if (o.after) o.after(x); x.restore();
}
export function girlHand(x, type = 'relax', { flip = 1, r = 40, col = G.skin, hi = mix(col, '#ffe2c8', .45), dk = mix(col, '#8a2a5a', .35), rim, extra } = {}) { const H = HANDS[type] || HANDS.relax; x.save(); x.scale(r / 40, r / 40 * flip); paint(x, extra ? union([H.p(), extra]) : H.p(), col, { rim, sh: [[70, -10, 80, hi, .7]] }); for (const [a, b, o] of H.l) stroke(x, line([a, b]), rgba(dk, o), 4); x.restore(); }

/** arm swing for a walk cycle (chub 0) */
export const swing = (ph, d = 1, k = 1, hands = {}) => { const a = q => { const s = sin(q) * k; return { to: [d * (s * 92 + 6), 6 - abs(s) * 26], elbow: [d * (s * 42 - 14), -38 - abs(s) * 4], hand: 'relax', ...hands }; }; const n = a(ph + PI), f = a(ph); n.to[0] -= d * 62; n.elbow[0] -= d * 74; f.to[0] += d * 52; f.elbow[0] += d * 66; return d > 0 ? { armL: n, armR: f } : { armR: n, armL: f }; };
