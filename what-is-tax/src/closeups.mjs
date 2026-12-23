// Hero poses drawn for close shots. Units: 1280-wide frame px; origin given per pose.
import * as L from './lib.mjs';
import { G, gEye } from './girl.mjs';
import { MC, blinkAt } from './monster.mjs';
const { Path2D, blob, line, ell, rr, limb, ik, paint, air, glow, stroke, at, lerp, clamp, sin, cos, abs, max, min, PI, TAU, mix, rgba, lin, rad, rpoly, poly, union, cut, xf, curve } = L;

// ---------------------------------------------------------------- girl leaning on a table (origin: 0,0 = frame corner of the pose)
/** o: t, look, lid, lidA, wide, brow:[raise, worry], mouth, open, tilt, hx, hy (head shift), sway, armR:{to,elbow,hand,rot}, breathe, sad, cheek */
export function girlTable(x, o = {}) {
  o = { t: 0, look: [0, 0], lid: 0, lidA: 0, wide: 0, brow: [0, 0], mouth: 'open', open: .6, tilt: 0, hx: 0, hy: 0, sway: 0, press: 0, ...o };
  const t = o.t, br = sin(t * 2) * 1.6, blink = o.noBlink ? 0 : blinkAt(t, o.seed ?? 5, 2.9), sw = sin(t * 1.5) * 3 + o.sway;
  const HX = 430, HY = 420, head = f => { x.save(); x.translate(o.hx, o.hy + br * .8); x.translate(330, 420); x.rotate(o.tilt); x.translate(-330, -420); f(); x.restore(); };
  // ---- hair behind
  head(() => { const h = blob([[400, 86], [447, 92], [487, 110], [517, 136], [560, 164], [590, 202], [605, 250], [607, 300], [598 + sw * .3, 346], [566 + sw * .5, 392], [524 + sw * .4, 418], [470, 430], [380, 432], [270, 420], [190, 402], [142 - sw * .3, 376], [114 - sw * .8, 338], [106 - sw, 298], [119 - sw * .8, 260], [150 - sw * .4, 232], [192, 216], [228, 204], [246, 186], [262, 162], [286, 134], [320, 106], [360, 91]]);
    paint(x, h, lin(x, 120, 90, 600, 420, ['#101a6a', '#0b1560', '#0a1458', '#0c2580']), { rim: o.rimH || [-2, 3, '#1c2f96'], sh: [[250, 170, 190, '#1b2a8c', .4], [585, 390, 130, '#123a9c', .55], [150, 330, 120, '#070d42', .6]] }); });
  // ---- far sleeve and arm
  const ar = o.armR || {}, tR = ar.to || [560, 590], eR = ar.elbow || [540, 470];
  const far = () => { const s = [452, 470], P = limb([s, eR, tR], [35, 33, 26], 22), an = ar.rot ?? Math.atan2(tR[1] - eR[1], tR[0] - eR[0]);
    const H = handShape(ar.hand || 'rest'), hp = xf(H.p, tR[0], tR[1], an, H.k, H.k * (ar.flip ?? 1)); const A = union([P, hp]);
    paint(x, A, lin(x, s[0], s[1], tR[0], tR[1], ['#ea8478', '#fb9f88', '#ffbf9c']), { rim: ar.rim || [0, 4, '#ffd3a8'], lo: [0, -7, '#dd7c78'], sh: [[s[0] + 30, s[1], 66, '#c65a62', .6], [tR[0], tR[1] - 12, 90, '#ffc9a6', .6]] });
    x.save(); x.translate(tR[0], tR[1]); x.rotate(an); x.scale(H.k, H.k * (ar.flip ?? 1)); for (const l of H.l) stroke(x, line(l), rgba('#d9706c', .65), 5); x.restore(); };
  const SL = blob([[356, 462], [372, 418], [424, 400], [476, 420], [497, 466], [482, 508], [430, 531], [376, 512]]), TO = blob([[268, 388], [300, 392], [345, 402], [374, 424], [394, 468], [398, 506], [386, 545], [352, 585], [300, 640], [110, 640], [150, 520], [230, 420]]);
  paint(x, SL, lin(x, 360, 400, 480, 530, ['#d23a3a', '#c93438', '#b52c3c']), { rim: [-3, 3, '#ee5f42'], sh: [[372, 440, 60, '#8f1f3a', .7], [470, 450, 50, '#ea5540', .45]] });
  // ---- torso
  paint(x, TO, lin(x, 230, 420, 390, 560, ['#b92f3c', '#cf3f3a', '#e85f3c']), { rim: [-3, 2, '#ff7c48'], sh: [[250, 470, 90, '#8d2140', .7], [372, 520, 70, '#ff7a45', .55]] });
  // neck and collar
  x.save(); x.translate(o.hx * .35, o.hy * .3); paint(x, blob([[302, 338], [284, 384], [294, 398], [300, 418], [318, 437], [344, 442], [361, 432], [364, 412], [400, 398], [390, 350]]), '#d76a73', { sh: [[335, 372, 60, '#b84e63', .7], [330, 436, 36, '#ee8a7e', .7]] }); x.restore();
  if (o.mid) o.mid(x);
  { const c = new Path2D(); c.rect(-2000, -2000, 5000, 5000); c.addPath(union([SL, TO])); x.save(); x.clip(c, 'evenodd'); if (o.reachShadow) paint(x, ell(tR[0] + 16, tR[1] + 24, 60, 9), rgba('#4a1030', .4)); far(); x.restore(); }
  // ---- near arm: big soft forearm on the table
  const p = o.press; paint(x, blob([[118, 545], [126, 508], [152, 482], [186, 474], [220, 486], [240, 516], [244, 531, 1], [268, 531], [296, 525 + p * 3], [326, 532 + p * 3], [350, 556 + p * 2], [360, 580], [352, 594], [260, 597], [138, 604], [118, 580]]), lin(x, 120, 0, 358, 0, ['#a9547f', '#c46f82', '#f59d8b', '#ffc6a2']), { rim: [-1.4, 2.6, '#f7c3ad'], sh: [[150, 580, 80, '#8a3f78', .5], [330, 545, 60, '#ffd4ac', .6], [236, 560, 50, '#e07e80', .5]] });
  stroke(x, line([[330, 556 + p * 2], [343, 566], [350, 580]]), rgba('#e08476', .5), 3.2); stroke(x, line([[312, 552 + p * 2], [326, 564], [333, 582]]), rgba('#e08476', .4), 3.2);
  // near balloon sleeve
  paint(x, blob([[93, 432 + br * .4], [108, 380], [148, 348], [196, 339 - br], [246, 354], [278, 392], [287, 434], [272, 484], [242, 508], [226, 488], [190, 474], [150, 484], [128, 510], [104, 480]]), rad(x, 225, 400, 10, 190, ['#fb7042', '#f2613c', '#cf443f', '#8f2c48']), { rim: [-4, 4, '#ff9a5a'], sh: [[118, 480, 90, '#7c2450', .75], [232, 392, 80, '#ff8a4c', .5], [250, 500, 50, '#b8323c', .5]] });
  // ---- head
  head(() => {
    const F = blob([[303, 300], [309, 344], [327, 372], [357, 396], [392, 413], [432, 422], [470, 415], [500, 396], [521, 364], [540, 322], [554, 290], [548, 240], [480, 180], [380, 185], [312, 240]]);
    paint(x, F, lin(x, 340, 250, 470, 420, ['#f99680', '#fca188', '#ffb698']), { lo: [-7, -4, '#ee8779'], sh: [[440, 420, 120, '#ffc6a2', .85, 1.2, .6], [500, 270, 80, '#ea7c70', .55], [420, 220, 110, '#ec8072', .5, 1.3, .5], [352, 362, 46, '#ff8478', .3], [518, 366, 30, '#ff8478', .3], [320, 330, 40, '#ef8577', .5], ...(o.faceSh || [])] });
    const E = { look: o.look, lid: o.lid, lidA: o.lidA, wide: o.wide, blink, happy: o.happy, wink: o.wink };
    gEye(x, { cx: 409, cy: 314, rx: 34, ry: 35, wx: 406, wy: 319, ix: 416, iy: 317, irx: 18, iry: 21, hx: 3, hy: -9, hr: 4.6, mx: 9, my: 7, flat: 8, la: .1 }, E, -1);
    gEye(x, { cx: 511, cy: 333, rx: 26, ry: 34, wx: 507.5, wy: 338, ix: 514, iy: 335, irx: 14.5, iry: 21.5, hx: 2, hy: -10, hr: 4, mx: 7.5, my: 7, flat: 1, la: .12 }, E, 1);
    const [r, w] = o.brow; at(x, 415, 268 - r * 14, q => stroke(q, new Path2D('M-22 5 C-12 -2 4 -6 22 1'), G.hair, 13.5), 1, w * -1); at(x, 529, 276 - r * 13, q => stroke(q, new Path2D('M-14 -4 C-4 -4 8 1 14 9'), G.hair, 12), 1, w);
    stroke(x, new Path2D('M463 344 Q480 348 472 361'), '#ee8375', 5.2);
    const m = o.mouth; if (m === 'open') { const h = lerp(14, 34, o.open), q = rpoly([[412, 370, 5], [436, 372, 30], [460, 366, 5], [456, 372 + h * .7, 12], [437, 372 + h, 14], [418, 372 + h * .66, 12]]); paint(x, q, '#a3215f', { draw: c => { c.fillStyle = '#fb6b84'; c.fill(ell(437, 374 + h, 17, h * .44)); c.fillStyle = '#ffeeda'; c.fill(rr(418, 362, 38, 9 + o.open * 3, 4)); } }); }
    else if (m === 'o') paint(x, ell(438, 384, 8 + o.open * 6, 9 + o.open * 10), '#a3215f', { sh: [[438, 396, 16, '#fb6b84', .8]] });
    else stroke(x, line({ smile: [[414, 372], [436, 384], [459, 370]], flat: [[418, 379], [437, 379], [456, 378]], frown: [[418, 388], [437, 376], [457, 385]], smirk: [[416, 379], [440, 383], [461, 366]], wavy: [[416, 380], [428, 375], [440, 381], [456, 376]] }[m]), '#a82f52', 5.6);
    // fringe
    const fr = new Path2D('M332 258 C352 249 374 237 392 226 C404 217 413 206 422 196 C419 206 412 216 407 227 C420 232 432 239 444 244 C458 251 470 256 484 257 C500 257 512 249 520 240 C528 231 531 223 533 215 C537 228 539 244 538 258 C538 264 537 268 537 272 C541 278 544 282 548 285 C552 287 554 288 556 290 C572 292 590 280 600 262 C604 226 596 200 572 176 C552 158 536 152 527 149 C519 140 512 130 500 119 C474 97 440 88 402 86 C362 87 326 100 298 122 C270 146 256 170 246 187 L246 236 Z');
    paint(x, fr, lin(x, 260, 90, 590, 290, ['#121d70', '#0b1560', '#0a1458']), { rim: o.rimH || [-2, 3, '#22369c'], sh: [[330, 130, 110, '#1d2f98', .5], [590, 210, 80, '#143090', .5]] });
    // ear
    paint(x, blob([[249, 268], [258, 240], [286, 226], [316, 232], [334, 256], [330, 296], [304, 316], [268, 306]]), lin(x, 250, 230, 330, 310, ['#ffb094', '#fb9d86', '#f08a7a']), { rim: [3, 3, '#ffc7a6'], sh: [[322, 290, 40, '#ea7f74', .55]] }); stroke(x, line([[276, 252], [294, 262], [298, 284]]), rgba('#e27a70', .55), 5);
    if (o.sweat) { const d = new Path2D('M0 -17 C5 -7 9 -2 9 4 C9 11 4 14 0 14 C-4 14 -9 11 -9 4 C-9 -2 -5 -7 0 -17 Z'); at(x, 348, 292 + ((t * 24) % 20), q => { paint(q, d, '#ffe2d4'); q.fillStyle = '#fff'; q.fill(ell(-3, 5, 2, 3)); }); }
  });
}
/** hand silhouettes for close shots; wrist at 0,0, +x forward */
function handShape(k) {
  if (k === 'reach') return { k: 1, p: union([ell(20, 0, 30, 27), limb([[24, -14], [62, -22], [84, -20]], [13, 11, 9], 8), limb([[30, -4], [70, -5], [94, -1]], [13, 11, 9], 8), limb([[28, 8], [66, 12], [86, 18]], [13, 11, 9], 8), limb([[10, -16], [24, -38], [40, -48]], [13, 11, 9], 8)]), l: [[[48, -12], [64, -13]], [[50, 3], [66, 4]]] };
  if (k === 'fist') return { k: 1, p: union([ell(24, 0, 33, 30), limb([[8, -18], [30, -28]], [12, 10], 5)]), l: [[[36, -10], [54, -9]], [[38, 2], [56, 3]], [[34, 14], [50, 15]]] };
  return { k: 1, p: union([ell(20, 0, 31, 25), limb([[14, 2], [54, 4]], [24, 15], 8), limb([[8, -12], [28, -26]], [12, 10], 6)]), l: [[[44, -4], [62, 0]], [[42, 6], [60, 10]]] };
}

// ---------------------------------------------------------------- monster peering over a wall (origin = frame corner; wall edge passes (588,395)-(1150,305))
const WB = 'M588 397 C585 372 585 346 586 326 C587 296 592 262 601 228 C608 204 620 182 640 162 C662 138 684 118 706 108 C728 94 758 87 786 87 C806 87 822 90 838 95 C856 100 876 107 892 114 C914 127 936 146 960 170 C986 161 1012 158 1036 158 C1066 159 1094 170 1115 187 C1138 206 1152 234 1155 262 C1156 280 1152 296 1149 308 L1150 330 L590 420 Z';
/** o: t, wag (finger angle), look, lid (0..1 extra), open, bob, nod, squint */
export function wallMonster(x, o = {}) {
  o = { t: 0, wag: 0, look: [0, 0], lid: 0, open: 1, nod: 0, blinkOn: 1, brow: 0, ...o };
  const t = o.t, C = MC, bl = o.blinkOn ? blinkAt(t, 6, 2.6) : 0, br = sin(t * 2.2) * 2.4, body = xf(new Path2D(WB), 0, 0);
  // ---- raised arm (behind the body)
  const H = q => { // hand group, pivot at the wrist
    x.save(); x.translate(520, 350 + br * .6); x.rotate(o.wag); x.translate(-520, -350); q(); x.restore(); };
  const armP = blob([[700, 300], [640, 292], [590, 297], [566, 316], [540, 327], [512, 324], [440, 360], [448, 392], [474, 414], [520, 440], [700, 420]]);
  paint(x, armP, lin(x, 460, 0, 620, 0, ['#7a1f78', '#6d1a6e', '#59145f']), { sh: [[600, 330, 60, '#4a0f55', .7]] });
  H(() => {
    const fing = limb([[452, 268], [440, 214], [425, 164]], [22, 19, 17], 14), palm = blob([[470, 237], [492, 247], [502, 268], [498, 290], [497, 306], [510, 322], [534, 329], [552, 326], [551, 344], [541, 362], [522, 378], [488, 390], [452, 389], [434, 372], [418, 350], [396, 332], [378, 312], [364, 288], [368, 262], [388, 236], [410, 228]]);
    const all = union([palm, fing, ell(392, 252, 27, 24), ell(388, 284, 25, 24), ell(400, 312, 24, 20), ell(468, 268, 33, 30)]);
    paint(x, all, lin(x, 380, 160, 520, 390, ['#b62c92', '#a92a88', '#98247f']), { sh: [[470, 380, 110, '#7d1c74', .6], [410, 250, 70, '#c843a2', .4]] });
    const edge = (pts, w, c) => { const n = 24, s = L.spline(pts, n), p = new Path2D(); s.forEach((q, i) => i ? p.lineTo(q[0], q[1]) : p.moveTo(q[0], q[1])); for (let i = n; i >= 0; i--) { const a = s[max(i - 1, 0)], b = s[min(i + 1, n)], d = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, k = w * Math.pow(sin(PI * lerp(.08, .97, i / n)), .55); p.lineTo(s[i][0] - (b[1] - a[1]) / d * k, s[i][1] + (b[0] - a[0]) / d * k); } p.closePath(); x.fillStyle = c; x.fill(p); };
    edge([[412, 150], [424, 145], [436, 151], [444, 172], [454, 206], [468, 240]], 9, lin(x, 420, 145, 465, 240, ['#ffb366', '#fb8a5a', '#fb7f56'])); edge([[452, 243], [470, 236], [490, 244], [503, 264], [501, 288], [498, 304], [506, 318], [524, 328], [548, 327]], 9, lin(x, 450, 236, 545, 330, ['#ffb366', '#fb8058', '#f27458', '#d2538a']));
    const c = (p, w = 6.5) => stroke(x, line(p), '#7a1a72', w); c([[418, 240], [424, 250], [434, 254]]); c([[466, 238], [434, 248], [418, 268], [424, 290], [446, 296], [468, 278]]); c([[382, 262], [394, 288], [416, 298], [432, 294]]); c([[416, 300], [410, 316], [384, 320]]); c([[444, 298], [440, 306], [446, 320]]);
  });
  // ---- left horn, behind the head
  const hd = f => { x.save(); x.translate(740, 300 + br); x.rotate(o.nod); x.translate(-740, -300); f(); x.restore(); };
  hd(() => { const p = new Path2D('M583 141 C570 148 571 178 577 196 C583 210 594 220 606 224 L640 200 L630 172 C612 174 592 160 583 141 Z'); paint(x, p, '#dcae9f', { sh: [[620, 210, 50, '#b77f92', .5]] }); x.save(); x.clip(p); x.fillStyle = '#fbe7b8'; x.fill(new Path2D('M583 136 C566 150 568 176 580 186 C600 188 612 180 636 172 C612 168 596 158 583 136 Z')); x.restore(); });
  // ---- body
  x.save(); x.translate(0, br * .5); x.translate(740, 420); x.scale(1 - br * .0008, 1 + br * .0022); x.translate(-740, -420);
  paint(x, body, lin(x, 600, 120, 1120, 320, ['#b82e92', '#ae2a8a', '#a02888']), { rim2: [-6, 4, '#ffd884'], rim: [-13, 10, lin(x, 700, 90, 1150, 260, ['#f0625e', '#f9775a', '#ff9c56', '#ffb25e'])], sh: [[1130, 300, 120, '#ff8a5a', .28], [620, 380, 130, '#8c2280', .5], [900, 230, 150, '#96257f', .35], [760, 130, 130, '#c640a0', .35]], draw: q => {
    paint(q, blob([[616, 420, 1], [634, 372], [660, 346], [700, 330], [780, 322], [842, 276], [880, 272], [918, 284], [966, 309, 1], [938, 322], [926, 345, 1], [820, 420, 1]]), lin(q, 640, 0, 960, 0, ['#e8628f', '#dd5c94', '#cf5699']), { sh: [[860, 285, 70, '#f07aa0', .5]] });
    q.fillStyle = '#6a1868'; q.fill(blob([[922, 346, 1], [929, 325], [945, 315], [966, 309, 1], [972, 340, 1]])); } }); x.restore();
  // shade under the chest arm
  // ---- face
  hd(() => {
    // right horn
    const h = new Path2D('M851 36 C843 38 846 60 843 80 C838 92 826 102 826 116 C828 130 846 139 864 139 C882 138 893 120 893 96 C891 70 874 44 851 36 Z'); paint(x, h, '#e9c9ae', { sh: [[840, 120, 40, '#cf9f92', .55]] }); x.save(); x.clip(h); x.fillStyle = '#fdeab6'; x.fill(new Path2D('M851 30 C872 60 880 96 878 142 L904 130 L900 60 Z')); x.restore();
    const k = max(bl, 0), eye = (cx, cy, rx, ry, la, base, px, py) => { const e = ell(cx, cy, rx, ry); x.save(); x.clip(e); x.fillStyle = lin(x, 0, cy - ry, 0, cy + ry, ['#86299a', '#7d2690']); x.fillRect(cx - 60, cy - 60, 120, 120); const y = lerp(base - o.lid * 14, cy + ry + 6, k); x.save(); x.translate(cx, y); x.rotate(la * (1 - k)); x.beginPath(); x.rect(-90, 0, 180, 160); x.clip(); x.rotate(-la * (1 - k)); x.translate(-cx, -y); x.fillStyle = '#fbe0b2'; x.fillRect(cx - 60, cy - 60, 120, 120); air(x, cx, y - 2, 50, '#c78a7c', .4, 1.2, .3); const X = px + o.look[0] * 14, Y = py + o.look[1] * 9; x.fillStyle = C.ink; x.fill(rr(X - 11.5, Y - 15, 23, 30, 11)); x.fillStyle = 'rgba(255,255,255,.85)'; x.fill(ell(X - 3.5, Y - 7, 2.8, 3.4)); x.restore(); x.restore(); if (k > .7) stroke(x, line([[cx - rx * .8, cy + ry * .5], [cx, cy + ry * .86], [cx + rx * .8, cy + ry * .5]]), '#4d1766', 4.5); };
    eye(676, 230, 42.5, 40, 0, 230, 680, 253); eye(783, 190, 46, 46, -.63, 190, 776, 218);
    { const b = o.brow, p = new Path2D(), q = new Path2D(); p.moveTo(654, 179 - b * 8); p.bezierCurveTo(666, 172 - b * 13, 682, 173 - b * 14, 694, 185 - b * 9); q.moveTo(738, 173 - b * 5); q.bezierCurveTo(745, 152 - b * 12, 760, 137 - b * 16, 777, 133 - b * 13); stroke(x, p, C.brow, 23); stroke(x, q, C.brow, 22); }
    // grin
    const op = o.open, lo = (px, py) => { const ux = clamp((px - 622) / 250), uy = lerp(276, 186, ux) + sin(ux * PI) * 26; return [px, lerp(uy, py, op)]; };
    const M = blob([[619, 274, 1], [640, 280], [668, 283], [702, 280], [752, 266], [800, 242], [840, 212], [860, 184], [867, 171], [875, 170], [881, 196], lo(879, 224), lo(866, 258), lo(838, 289), lo(800, 311), lo(760, 326), lo(718, 333), lo(680, 328), lo(650, 312), lo(630, 292)], .95);
    stroke(x, M, C.mouth, 3); paint(x, M, C.mouth, { sh: [[760, 320, 90, '#2c2478', .6]], draw: q => { const T = (d, c) => { q.fillStyle = c; q.fill(new Path2D(d)); };
      T('M640 272 L677 276 C678 288 670 301 656 301 C644 300 642 288 640 272 Z', '#fbe2b5'); T('M694 270 L735 262 C742 280 742 304 727 312 C708 318 698 296 694 270 Z', '#fbe2b5'); T('M799 236 L826 216 C834 230 835 250 822 258 C808 262 802 250 799 236 Z', '#dcb193'); T('M836 212 L860 180 C866 196 864 214 846 219 C840 219 838 217 836 212 Z', '#fbe2b5');
      const sh = (1 - op) * -34; q.save(); q.translate(0, sh); T('M775 326 C766 306 770 288 786 286 C802 286 806 296 809 312 Z', '#fbe2b5'); T('M862 262 C850 250 852 230 880 224 L890 240 Z', '#fbe2b5'); q.restore(); } });
  });
  // crown
  hd(() => at(x, 672, 140, q => { q.rotate(sin(t * 2.2 + .6) * .03 + (o.crownRot || 0)); q.translate(-672, -140); q.fillStyle = '#e8641f'; q.fill(poly([[645, 79], [647, 100], [664, 102], [664, 87]])); q.fillStyle = lin(q, 610, 118, 660, 150, ['#f5882b', '#e9701f']); q.fill(rpoly([[610, 118, 3], [645, 157, 3], [672, 148, 3], [634, 122, 3]], 3)); paint(q, rpoly([[625, 87, 3], [671, 148, 3], [690, 128, 3], [700, 110, 2], [667, 61, 3], [662, 99, 3]], 3), lin(q, 625, 90, 690, 130, ['#ffcb2e', '#ffc42c', '#fdb528'])); q.fillStyle = '#ffe98f'; q.fill(poly([[667, 62], [700, 110], [693, 122], [671, 78]])); }));
}
/** the hand holding on to the wall; draw after the wall */
export function wallGrip(x, o = {}) {
  const C = MC, br = sin((o.t || 0) * 2.2) * 2.4;
  x.save(); x.translate(0, br * .25); const F = [[985, 1], [1032, 2], [1077, 0]].map(([a, i]) => limb([[a + 4, 300], [a, 342 + [ -4, 0, 2][i]]], [23.5, 21], 8)), top = blob([[962, 312], [983, 291], [1000, 285], [1017, 291, 1], [1040, 276], [1064, 288, 1], [1086, 278], [1110, 289], [1129, 308], [1098, 316], [1090, 340], [970, 340]]), hnd = union([top, ...F]);
  paint(x, xf(hnd, 13, 12), rgba('#150b44', .5)); paint(x, hnd, lin(x, 960, 280, 1090, 370, ['#b02d8c', '#a62a88', '#94257c']), { rim2: [1, 4, '#ffd27a'], rim: [1, 6, '#fb8058'], sh: [[1030, 370, 80, '#7a1b70', .55]] });
  for (const a of [1008, 1055]) { const g = new Path2D(); g.moveTo(a + 8, 303); g.quadraticCurveTo(a - 5, 322, a + 1, 352); stroke(x, g, '#7a1a72', 7); } x.restore();
}
