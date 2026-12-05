// 2D character rig (front view) in the style of the reference episode:
// adult proportions, small detailed face, cel shading, thin dark outlines.
// Origin = between the feet; y up is negative; full height ~1000 units.
import { shape, ell, rr, poly, heart, line } from './draw.js';

const OL = '#25232c';
const LW = 4.5;

export const DALE = {
  skin: '#7a4630', shade: '#5e321f', light: '#8f583d', hair: '#17110e', hairHi: '#3b2d26',
  eye: '#b98a45', coat: '#2a2b31', coatShade: '#1d1e23', lapel: '#383942', pants: '#26272d', pantsShade: '#1b1c21',
  shoes: '#141416', top: 'coat', hairStyle: 'cornrows', braids: true,
};
export const NEIGHBOR = {
  skin: '#f0c49c', shade: '#d7a27b', light: '#f7d4b2', hair: '#7a4a24', hairHi: '#a4693a',
  eye: '#4a2c16', coat: '#3f9b5c', coatShade: '#2f7c47', lapel: '#2f7c47', pants: '#3b5f9e', pantsShade: '#2e4c80',
  shoes: '#f2f2f2', top: 'hoodie', hairStyle: 'short', braids: false,
};

export const HEAD_Y = -885; // head centre
export const HEAD_W = 160; // head width (for framing close-ups)

export const POSES = {
  idle: (t) => ({ aL: 0.1 + Math.sin(t * 2) * 0.015, eL: -0.1, aR: 0.1 + Math.sin(t * 2 + 1) * 0.015, eR: -0.1, lL: 0.04, lR: 0.04, bob: Math.sin(t * 2.2) * 3 }),
  wave: (t) => ({ aL: 0.1, eL: -0.1, aR: 2.45, eR: 0.5 + Math.sin(t * 15) * 0.38, lL: 0.04, lR: 0.04, bob: -Math.abs(Math.sin(t * 7.5)) * 8 }),
  waveBoth: (t) => ({ aL: 2.6, eL: Math.sin(t * 16) * 0.45, aR: 2.6, eR: -Math.sin(t * 16) * 0.45, lL: 0.1, lR: 0.1, bob: -Math.abs(Math.sin(t * 8)) * 20 }),
  binoculars: (t) => ({ ikL: [-36, -890], ikR: [36, -890], lL: 0.04, lR: 0.04, bob: Math.sin(t * 3) * 2 }),
  hold: (t) => ({ ikL: [-60, -560], ikR: [60, -560], lL: 0.04, lR: 0.04, bob: Math.sin(t * 2.4) * 3 }),
  shrug: (t) => ({ aL: 0.55, eL: 1.45, aR: 0.55, eR: 1.45, lL: 0.06, lR: 0.06, headTilt: 0.07 }),
  point: (t) => ({ aL: 0.1, eL: -0.1, aR: 1.45, eR: 0.05, lL: 0.04, lR: 0.06 }),
  push: (t) => ({ ikL: [-95, -600], ikR: [95, -600], lL: -0.1, lR: 0.22 }),
  walk: (t) => ({ aL: 0.1 + Math.sin(t * 9) * 0.3, eL: -0.2, aR: 0.1 - Math.sin(t * 9) * 0.3, eR: -0.2, lL: Math.sin(t * 9) * 0.22, lR: -Math.sin(t * 9) * 0.22, bob: -Math.abs(Math.cos(t * 9)) * 8 }),
  cheer: (t) => ({ aL: 2.75, eL: 0.2, aR: 2.75, eR: -0.2, lL: 0.12, lR: 0.12, bob: -Math.abs(Math.sin(t * 9)) * 22 }),
  coffee: (t) => ({ aL: 0.1, eL: -0.1, ikR: [70, -650], lL: 0.04, lR: 0.04 }),
};

function ik(sh, target, l1, l2, s) {
  const dx = target[0] - sh[0], dy = target[1] - sh[1];
  const d = Math.min(Math.hypot(dx, dy), l1 + l2 - 0.5);
  const base = Math.atan2(dy, dx);
  const off = Math.acos(Math.max(-1, Math.min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))));
  const c1 = [sh[0] + Math.cos(base + off) * l1, sh[1] + Math.sin(base + off) * l1];
  const c2 = [sh[0] + Math.cos(base - off) * l1, sh[1] + Math.sin(base - off) * l1];
  const el = (c1[0] * s > c2[0] * s) ? c1 : c2;
  const a2 = Math.atan2(target[1] - el[1], target[0] - el[0]);
  return [el, [el[0] + Math.cos(a2) * l2, el[1] + Math.sin(a2) * l2]];
}

/** Draw a straight tapered segment (sleeve / pant leg) from a to b. */
function seg(ctx, a, b, w0, w1, fill, shadeFill) {
  const ang = Math.atan2(b[1] - a[1], b[0] - a[0]);
  const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
  ctx.save();
  ctx.translate(a[0], a[1]);
  ctx.rotate(ang - Math.PI / 2);
  const path = (c) => {
    c.moveTo(-w0 / 2, 0);
    c.lineTo(-w1 / 2, len);
    c.quadraticCurveTo(0, len + w1 * 0.35, w1 / 2, len);
    c.lineTo(w0 / 2, 0);
    c.quadraticCurveTo(0, -w0 * 0.35, -w0 / 2, 0);
    c.closePath();
  };
  shape(ctx, path, fill, 0);
  if (shadeFill) {
    ctx.save(); ctx.beginPath(); path(ctx); ctx.clip();
    ctx.fillStyle = shadeFill; ctx.fillRect(w0 * 0.18, -w0, w0, len + w0 * 2);
    ctx.restore();
  }
  shape(ctx, path, null, LW, OL);
  ctx.restore();
}

/**
 * pose: {aL,eL,aR,eR | ikL,ikR, lL,lR, bob, headTilt, expr, look:[x,y]}
 * returns {handL, handR, head} in local units.
 */
export function drawPerson(ctx, S, pose, t = 0) {
  const p = { aL: 0.1, eL: -0.1, aR: 0.1, eR: -0.1, lL: 0.04, lR: 0.04, bob: 0, headTilt: 0, expr: 'grin', look: [0, 0], ...pose };
  const out = {};
  // contact shadow
  ell(ctx, 0, 0, 170, 22, 'rgba(10,8,20,0.22)', 0);
  ctx.save();
  ctx.translate(0, p.bob || 0);

  // ---- legs ----
  for (const s of [-1, 1]) {
    const a = s < 0 ? p.lL : p.lR;
    const hip = [s * 50, -440];
    const foot = [hip[0] + s * Math.sin(a) * 420, hip[1] + Math.cos(a) * 420];
    seg(ctx, hip, foot, 86, 66, S.pants, S.pantsShade);
    shape(ctx, (c) => {
      c.ellipse(foot[0] + s * 16, foot[1] + 2, 56, 24, 0, Math.PI, 0);
      c.lineTo(foot[0] + s * 16 + 56, foot[1] + 10);
      c.quadraticCurveTo(foot[0] + s * 16, foot[1] + 20, foot[0] + s * 16 - 56, foot[1] + 10);
      c.closePath();
    }, S.shoes, LW, OL);
    ell(ctx, foot[0] + s * 16 - 14, foot[1] - 8, 16, 6, 'rgba(255,255,255,0.18)', 0);
  }

  // ---- neck ----
  shape(ctx, (c) => c.roundRect(-30, -812, 60, 90, 14), S.skin, LW, OL);
  shape(ctx, (c) => { c.moveTo(-30, -790); c.quadraticCurveTo(0, -770, 30, -790); c.lineTo(30, -812); c.lineTo(-30, -812); c.closePath(); }, S.shade, 0);

  // ---- torso ----
  const torso = (c) => {
    c.moveTo(-122, -748);
    c.quadraticCurveTo(-172, -742, -172, -690);
    c.lineTo(-150, -560);
    c.lineTo(-136, -470);
    c.lineTo(-146, -386);
    c.quadraticCurveTo(0, -370, 146, -386);
    c.lineTo(136, -470);
    c.lineTo(150, -560);
    c.lineTo(172, -690);
    c.quadraticCurveTo(172, -742, 122, -748);
    c.quadraticCurveTo(0, -770, -122, -748);
    c.closePath();
  };
  shape(ctx, torso, S.coat, 0);
  ctx.save(); ctx.beginPath(); torso(ctx); ctx.clip();
  ctx.fillStyle = S.coatShade;
  ctx.beginPath(); ctx.moveTo(70, -780); ctx.quadraticCurveTo(150, -560, 110, -360); ctx.lineTo(220, -360); ctx.lineTo(220, -780); ctx.closePath(); ctx.fill();
  ctx.restore();
  if (S.top === 'coat') {
    ctx.save();
    ctx.beginPath(); ctx.moveTo(-44, -752); ctx.lineTo(44, -752); ctx.lineTo(0, -572); ctx.closePath(); ctx.clip();
    ctx.fillStyle = '#17171b'; ctx.fillRect(-60, -770, 120, 220);
    for (let x = -60; x < 60; x += 19) {
      ctx.fillStyle = '#c42a3c'; ctx.fillRect(x + 3, -770, 5, 220);
      ctx.fillStyle = '#e9e8ee'; ctx.fillRect(x + 11, -770, 2, 220);
    }
    ctx.restore();
    shape(ctx, (c) => { c.moveTo(-44, -752); c.lineTo(0, -572); c.lineTo(44, -752); }, null, LW, OL);
    for (const s of [-1, 1]) poly(ctx, [[s * 44, -752], [s * 80, -722], [s * 52, -676], [s * 4, -570]], S.lapel, LW);
    // collar of the shirt
    for (const s of [-1, 1]) poly(ctx, [[s * 6, -760], [s * 42, -760], [s * 26, -730]], '#17171b', 3.5);
    line(ctx, [[0, -570], [0, -380]], 3.5, OL);
    for (const y of [-520, -460]) ell(ctx, -12, y, 6, 6, '#121216', 3);
    line(ctx, [[-118, -470], [-70, -470]], 3.5, OL); // pocket
    line(ctx, [[72, -470], [116, -470]], 3.5, OL);
  } else {
    shape(ctx, (c) => c.ellipse(0, -752, 70, 24, 0, 0, Math.PI * 2), S.coatShade, LW, OL);
    for (const s of [-1, 1]) { line(ctx, [[s * 18, -738], [s * 22, -660]], 5, '#f2f2f2'); }
    shape(ctx, (c) => c.roundRect(-80, -520, 160, 80, 24), S.coatShade, LW, OL);
  }
  shape(ctx, torso, null, LW, OL);

  // ---- braids hanging down beside the face ----
  if (S.braids) {
    for (const s of [-1, 1]) {
      for (let i = 0; i < 8; i++) {
        const sway = Math.sin(t * 2 + i * 0.5) * i * 0.5;
        ell(ctx, s * (74 + i * 2.2) + sway, -872 + i * 17, 7.5, 10.5, S.hair, 3);
      }
    }
  }

  // ---- arms ----
  for (const s of [-1, 1]) {
    const sh = [s * 140, -712];
    let el, hd;
    const target = s < 0 ? p.ikL : p.ikR;
    if (target) [el, hd] = ik(sh, target, 165, 155, s);
    else {
      const a = s < 0 ? p.aL : p.aR, e = s < 0 ? p.eL : p.eR;
      el = [sh[0] + s * Math.sin(a) * 165, sh[1] + Math.cos(a) * 165];
      const b = a + e;
      hd = [el[0] + s * Math.sin(b) * 155, el[1] + Math.cos(b) * 155];
    }
    seg(ctx, sh, el, 66, 58, S.coat, S.coatShade);
    seg(ctx, el, hd, 58, 52, S.coat, S.coatShade);
    ell(ctx, hd[0], hd[1] + 8, 27, 29, S.skin, LW);
    ell(ctx, hd[0] + 8, hd[1] + 14, 12, 12, S.shade, 0);
    out[s < 0 ? 'handL' : 'handR'] = [hd[0], hd[1] + 8 + (p.bob || 0)];
  }

  // ---- head ----
  ctx.save();
  ctx.translate(0, -790); ctx.rotate(p.headTilt || 0); ctx.translate(0, 790);
  drawHead(ctx, S, p, t);
  ctx.restore();
  ctx.restore();
  out.head = [0, HEAD_Y + (p.bob || 0)];
  return out;
}

const headPath = (c) => {
  c.moveTo(-80, -895);
  c.bezierCurveTo(-80, -962, -44, -988, 0, -988);
  c.bezierCurveTo(44, -988, 80, -962, 80, -895);
  c.bezierCurveTo(80, -848, 66, -812, 40, -796);
  c.quadraticCurveTo(0, -776, -40, -796);
  c.bezierCurveTo(-66, -812, -80, -848, -80, -895);
  c.closePath();
};

function drawHead(ctx, S, p, t) {
  // ears
  for (const s of [-1, 1]) {
    ell(ctx, s * 79, -885, 13, 22, S.skin, LW);
    shape(ctx, (c) => { c.arc(s * 79, -885, 8, s < 0 ? Math.PI * 0.6 : -Math.PI * 0.4, s < 0 ? Math.PI * 1.4 : Math.PI * 0.4); }, null, 3, S.shade);
  }
  shape(ctx, headPath, S.skin, 0);
  // cel shading on the right side of the face + under the hairline
  ctx.save(); ctx.beginPath(); headPath(ctx); ctx.clip();
  ctx.fillStyle = S.shade;
  ctx.beginPath(); ctx.ellipse(-26, -890, 98, 112, 0, 0, Math.PI * 2); ctx.rect(-200, -1100, 400, 400); ctx.fill('evenodd');
  ctx.fillStyle = S.light; ctx.beginPath(); ctx.ellipse(-30, -935, 26, 10, -0.2, 0, Math.PI * 2); ctx.fill();
  ctx.restore();
  shape(ctx, headPath, null, LW, OL);

  // ---- hair ----
  if (S.hairStyle === 'cornrows') {
    const cap = (c) => {
      c.moveTo(-82, -902);
      c.bezierCurveTo(-83, -966, -46, -992, 0, -992);
      c.bezierCurveTo(46, -992, 83, -966, 82, -902);
      c.bezierCurveTo(72, -930, 42, -945, 0, -946);
      c.bezierCurveTo(-42, -945, -72, -930, -82, -902);
      c.closePath();
    };
    shape(ctx, cap, S.hair, LW, OL);
    ctx.save(); ctx.beginPath(); cap(ctx); ctx.clip();
    for (let i = -3; i <= 3; i++) {
      const x0 = i * 21, y0 = -945 + Math.abs(i) * Math.abs(i) * 1.8;
      line(ctx, [[x0, y0], [x0 * 0.7, -975], [x0 * 0.45, -995]], 3.2, S.hairHi);
    }
    ctx.restore();
  } else {
    const cap = (c) => {
      c.moveTo(-84, -888);
      c.bezierCurveTo(-88, -970, -46, -1000, 0, -998);
      c.bezierCurveTo(50, -998, 88, -970, 84, -888);
      c.quadraticCurveTo(70, -930, 30, -936);
      c.quadraticCurveTo(0, -915, -24, -940);
      c.quadraticCurveTo(-60, -928, -84, -888);
      c.closePath();
    };
    shape(ctx, cap, S.hair, LW, OL);
    line(ctx, [[-40, -975], [10, -985]], 4, S.hairHi);
  }

  const ex = p.expr;
  const blink = ex !== 'shock' && ex !== 'love' && (t % 3.7) < 0.12;

  // brows
  const bdy = ex === 'shock' ? -9 : ex === 'sad' || ex === 'sweat' ? -3 : 0;
  const tilt = ex === 'sad' || ex === 'sweat' ? -5 : ex === 'angry' ? 6 : 0;
  for (const s of [-1, 1]) {
    shape(ctx, (c) => { c.moveTo(s * 12, -910 + bdy + tilt); c.quadraticCurveTo(s * 30, -922 + bdy, s * 52, -910 + bdy - tilt * 0.3); }, null, 8.5, '#100c0a');
  }

  // eyes
  for (const s of [-1, 1]) {
    const x = s * 31, y = -889;
    if (ex === 'love') { heart(ctx, x, y + 2, 14, '#ff3d6e', 3.5); continue; }
    if (blink || ex === 'happy') { shape(ctx, (c) => { c.moveTo(x - 18, y + 2); c.quadraticCurveTo(x, y - 10, x + 18, y + 2); }, null, 5, OL); continue; }
    const big = ex === 'shock' ? 1.3 : 1;
    const eye = (c) => {
      c.moveTo(x - 19 * big, y + 1);
      c.quadraticCurveTo(x, y - 14 * big, x + 19 * big, y + 1);
      c.quadraticCurveTo(x, y + 11 * big, x - 19 * big, y + 1);
      c.closePath();
    };
    shape(ctx, eye, '#f8f6ef', 0);
    ctx.save(); ctx.beginPath(); eye(ctx); ctx.clip();
    const lx = x + p.look[0] * 6, ly = y + p.look[1] * 3;
    const ir = ex === 'shock' ? 6 : 8.5;
    ell(ctx, lx, ly, ir, ir, S.eye, 0);
    ell(ctx, lx, ly, ir * 0.5, ir * 0.5, '#0c0907', 0);
    ell(ctx, lx + 3, ly - 3, 2.2, 2.2, '#ffffff', 0);
    if (ex === 'smug' || ex === 'tired') { ctx.fillStyle = S.skin; ctx.fillRect(x - 25, y - 20, 50, ex === 'tired' ? 19 : 15); }
    ctx.restore();
    shape(ctx, eye, null, 2.5, OL);
    // heavy upper lid + lash flick
    const lidY = ex === 'smug' ? y - 4 : ex === 'tired' ? y - 1 : null;
    if (lidY !== null) line(ctx, [[x - 20, lidY], [x + 20, lidY]], 4.5, OL);
    else shape(ctx, (c) => { c.moveTo(x - 20 * big, y + 1); c.quadraticCurveTo(x, y - 15 * big, x + 20 * big, y); c.lineTo(x + s * 0 + 23 * big * (s > 0 ? 1 : 1), y - 3); }, null, 4.5, OL);
    if (ex === 'tired') { shape(ctx, (c) => { c.moveTo(x - 15, y + 13); c.quadraticCurveTo(x, y + 20, x + 15, y + 13); }, null, 3, '#3c1f18'); }
  }

  // nose
  shape(ctx, (c) => { c.moveTo(-4, -886); c.quadraticCurveTo(-8, -872, -10, -864); }, null, 3, S.shade);
  shape(ctx, (c) => {
    c.moveTo(-18, -851);
    c.quadraticCurveTo(-25, -864, -11, -866);
    c.moveTo(11, -866);
    c.quadraticCurveTo(25, -864, 18, -851);
    c.quadraticCurveTo(0, -843, -18, -851);
  }, null, 3.5, OL);
  for (const s of [-1, 1]) ell(ctx, s * 8, -853, 4, 2.6, '#2a140e', 0);

  // mouth
  if (ex === 'shock') {
    ell(ctx, 0, -820, 15, 18, '#4a1414', LW);
  } else if (ex === 'sad') {
    shape(ctx, (c) => { c.moveTo(-26, -814); c.quadraticCurveTo(0, -834, 26, -814); }, null, 5, OL);
  } else if (ex === 'smug') {
    shape(ctx, (c) => { c.moveTo(-24, -828); c.quadraticCurveTo(8, -818, 32, -838); }, null, 5, OL);
  } else if (ex === 'tape') {
    for (const r of [-0.3, 0.3]) { ctx.save(); ctx.translate(0, -826); ctx.rotate(r); shape(ctx, (c) => c.roundRect(-52, -10, 104, 20, 3), '#dcd6c6', 3.5, OL); ctx.restore(); }
  } else {
    const mouth = (c) => {
      c.moveTo(-40, -836);
      c.quadraticCurveTo(0, -826, 40, -836);
      c.quadraticCurveTo(31, -806, 0, -803);
      c.quadraticCurveTo(-31, -806, -40, -836);
      c.closePath();
    };
    shape(ctx, mouth, '#5a1616', 0);
    ctx.save(); ctx.beginPath(); mouth(ctx); ctx.clip();
    ctx.fillStyle = '#fbfaf4'; ctx.fillRect(-44, -840, 88, 16);
    ctx.strokeStyle = 'rgba(0,0,0,0.25)'; ctx.lineWidth = 1.5;
    for (let x = -33; x <= 33; x += 9.5) { ctx.beginPath(); ctx.moveTo(x, -840); ctx.lineTo(x, -825); ctx.stroke(); }
    ell(ctx, 0, -803, 18, 8, '#b9485a', 0);
    ctx.restore();
    shape(ctx, mouth, null, 3.5, OL);
    for (const s of [-1, 1]) shape(ctx, (c) => { c.moveTo(s * 42, -842); c.quadraticCurveTo(s * 47, -836, s * 44, -828); }, null, 2.5, S.shade);
  }
  if (ex === 'sweat') shape(ctx, (c) => { c.moveTo(70, -940); c.quadraticCurveTo(84, -918, 75, -910); c.quadraticCurveTo(62, -910, 66, -925); c.closePath(); }, '#8ad4ff', 3);
}
