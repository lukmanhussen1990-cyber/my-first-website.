// Hero poses drawn for close shots. Units: 1280-wide frame px; origin given per pose.
import * as L from './lib.mjs';
import { G } from './girl.mjs';
import { headQ, handPath, GIRL, taper } from './cast.mjs';
import { MC, blinkAt } from './monster.mjs';
const { Path2D, blob, line, ell, rr, limb, ik, paint, air, glow, stroke, at, lerp, clamp, sin, cos, abs, max, min, PI, TAU, mix, rgba, lin, rad, rpoly, poly, union, cut, xf, curve } = L;

// ---------------------------------------------------------------- girl leaning on a table (origin: 0,0 = frame corner of the pose; table edge at y 585)
const LEAN = { ...GIRL, view: 'down' };
/** o: t, look, eyes (0..1.2), brow:[raise, worry], mouth, mo, tilt, hx, hy, sway, press, armR:{to,elbow,hand,rot,s,item}, faceSh, mid */
export function girlTable(x, o = {}) {
  o = { t: 0, look: [0, 0], eyes: 1, brow: [0, 0], mouth: 'open', mo: .6, tilt: 0, hx: 0, hy: 0, sway: 0, press: 0, ...o };
  const t = o.t, sk = GIRL.skin, T = GIRL.top, br = sin(t * 2) * 1.6;
  const H = part => { x.save(); x.translate(397 + o.hx, 578 + o.hy + br * .8); x.rotate(o.tilt); x.scale(1 / .826, 1 / .826); headQ(x, { t, look: o.look, open: o.eyes, lidA: o.lidA, happy: o.happy, brow: o.brow, mouth: o.mouth, mo: o.mo, sway: o.sway, seed: o.seed ?? 5, noBlink: o.noBlink, sweat: o.sweat, sh: o.faceSh, blush: o.blush }, LEAN, part); x.restore(); };
  H('back');
  const ar = o.armR || {}, tR = ar.to || [672, 566], eR = ar.elbow || [622, 560], an = ar.rot ?? 0, hk = ar.s || 1.05;
  const FS = blob([[420, 470], [470, 440], [520, 470], [538, 524], [528, 566], [506, 600], [420, 610]]), TO = blob([[250, 420], [320, 440], [376, 498], [402, 526], [409, 558], [402, 600], [380, 660], [60, 660], [90, 520]]);
  const far = () => { const HP = handPath(ar.hand || 'flat'); paint(x, union([limb([[500, 520], eR, tR], [36, 34, 30], 24), xf(HP.p, tR[0], tR[1], an, hk, hk)]), lin(x, 500, 520, tR[0] + 70, tR[1], [sk[2], sk[0], sk[1]])); x.save(); x.translate(tR[0], tR[1]); x.rotate(an); x.scale(hk, hk); for (const l of HP.l) stroke(x, line(l), rgba(sk[3], .72), 4.4); if (ar.item) ar.item(x); x.restore(); };
  paint(x, FS, lin(x, 420, 560, 536, 470, [mix(T[2], T[0], .35), mix(T[2], T[0], .7)]));
  paint(x, TO, lin(x, 230, 590, 410, 520, [T[2], mix(T[2], T[0], .6), T[0]]));
  x.save(); x.translate(o.hx * .35, o.hy * .3); paint(x, blob([[258, 390], [282, 416], [274, 436], [292, 446], [298, 466], [312, 486], [334, 498], [358, 501], [384, 496], [420, 520], [440, 440], [360, 380]]), lin(x, 300, 420, 340, 500, ['#c9606f', '#df7a7c'])); x.restore();
  // near balloon sleeve, then the table, then the forearms laid on it
  const p = o.press * 4; paint(x, ell(170, 474 + br * .5, 108, 101), lin(x, 66, 560, 262, 440, ['#8c2348', T[2], T[0], T[1]]));
  if (o.mid) o.mid(x);
  { const c = new Path2D(); c.rect(-3000, -3000, 6000, 6000); c.addPath(FS); x.save(); x.clip(c, 'evenodd'); far(); x.restore(); }
  paint(x, blob([[97, 552], [102, 525], [113, 500], [131, 480], [155, 468], [180, 465], [205, 469], [229, 481.6], [246, 500], [255, 519], [258.6, 529, 1], [280, 527 + p], [297, 529.6 + p], [315, 524.6 + p], [336, 523.6 + p], [360, 531 + p], [381, 546 + p * .8], [396, 566 + p * .5], [404, 586], [402, 597], [395, 601.6], [300, 604], [200, 608.6], [129, 615], [115, 600], [103, 576]]), lin(x, 110, 0, 402, 0, ['#a55f86', '#c9778a', sk[0], mix(sk[0], sk[1], .6), sk[1]]));
  H('front');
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
