// 2D cartoon character rig (front view). Origin = between the feet, y up is negative.
// Head centre is at (0,-845); full height ~1000 units.
import { OL, shape, ell, rr, poly, limb, heart, line } from './draw.js';

export const DALE = {
  skin: '#7d4a32', shade: '#5f3520', hair: '#191411', hairLine: '#3e3029',
  eye: '#c08a3e', coat: '#2b2c33', lapel: '#3d3e47', pants: '#24252b', shoes: '#111114',
  top: 'coat', hairStyle: 'cornrows', braids: true, lips: '#5b2c22',
};
export const NEIGHBOR = {
  skin: '#f0c49c', shade: '#d9a37a', hair: '#7a4a24', hairLine: '#9a6234',
  eye: '#4a2c16', coat: '#3f9b5c', lapel: '#2f7c47', pants: '#3b5f9e', shoes: '#f4f4f4',
  top: 'hoodie', hairStyle: 'short', braids: false, lips: '#b5625a',
};

export const POSES = {
  idle: (t) => ({ aL: 0.13 + Math.sin(t * 2) * 0.02, eL: -0.12, aR: 0.13 + Math.sin(t * 2 + 1) * 0.02, eR: -0.12, lL: 0.06, lR: 0.06, bob: Math.sin(t * 2.2) * 4 }),
  wave: (t) => ({ aL: 0.13, eL: -0.12, aR: 2.55, eR: 0.45 + Math.sin(t * 15) * 0.4, lL: 0.06, lR: 0.06, bob: Math.abs(Math.sin(t * 7.5)) * -10 }),
  waveBoth: (t) => ({ aL: 2.7, eL: Math.sin(t * 16) * 0.45, aR: 2.7, eR: -Math.sin(t * 16) * 0.45, lL: 0.12, lR: 0.12, bob: Math.abs(Math.sin(t * 8)) * -22 }),
  binoculars: (t) => ({ aL: 2.6, eL: 1.52, aR: 2.6, eR: 1.52, lL: 0.06, lR: 0.06, bob: Math.sin(t * 3) * 3 }),
  hold: (t) => ({ aL: 0.25, eL: -1.94, aR: 0.25, eR: -1.94, lL: 0.06, lR: 0.06, bob: Math.sin(t * 2.4) * 4 }),
  shrug: (t) => ({ aL: 0.5, eL: 1.5, aR: 0.5, eR: 1.5, lL: 0.08, lR: 0.08, bob: 0, headTilt: 0.08 }),
  point: (t) => ({ aL: 0.13, eL: -0.12, aR: 1.45, eR: 0.05, lL: 0.06, lR: 0.08, bob: 0 }),
  push: (t) => ({ aL: 1.1, eL: -1.1, aR: 1.1, eR: -1.1, lL: -0.12, lR: 0.3, bob: 0 }),
  walk: (t) => ({ aL: 0.13 + Math.sin(t * 9) * 0.35, eL: -0.2, aR: 0.13 - Math.sin(t * 9) * 0.35, eR: -0.2, lL: Math.sin(t * 9) * 0.28, lR: -Math.sin(t * 9) * 0.28, bob: -Math.abs(Math.cos(t * 9)) * 10 }),
  cheer: (t) => ({ aL: 2.8, eL: 0.2, aR: 2.8, eR: -0.2, lL: 0.15, lR: 0.15, bob: -Math.abs(Math.sin(t * 9)) * 26 }),
  coffee: (t) => ({ aL: 0.13, eL: -0.12, aR: 0.35, eR: -1.6, lL: 0.06, lR: 0.06, bob: 0 }),
};

/**
 * Draw a person. pose: {aL,eL,aR,eR,lL,lR,bob,headTilt,expr,look:[x,y]}
 * Returns hand + head positions in local units for attaching props.
 */
export function drawPerson(ctx, S, pose, t = 0) {
  const p = { aL: 0.13, eL: -0.12, aR: 0.13, eR: -0.12, lL: 0.06, lR: 0.06, bob: 0, headTilt: 0, expr: 'grin', look: [0, 0], ...pose };
  ctx.save();
  ctx.translate(0, p.bob || 0);
  const out = {};

  // ---- legs ----
  for (const s of [-1, 1]) {
    const a = s < 0 ? p.lL : p.lR;
    const hip = [s * 54, -330];
    const foot = [hip[0] + s * Math.sin(a) * 315, hip[1] + Math.cos(a) * 315];
    limb(ctx, [hip, foot], 84, S.pants);
    ell(ctx, foot[0] + s * 20, foot[1] + 6, 60, 27, S.shoes);
  }

  // ---- neck ----
  rr(ctx, -36, -715, 72, 80, 20, S.skin);

  // ---- torso ----
  const torsoPath = (c) => {
    c.moveTo(-150, -652);
    c.quadraticCurveTo(-182, -640, -180, -596);
    c.lineTo(-152, -420);
    c.lineTo(-160, -290);
    c.quadraticCurveTo(0, -270, 160, -290);
    c.lineTo(152, -420);
    c.lineTo(180, -596);
    c.quadraticCurveTo(182, -640, 150, -652);
    c.quadraticCurveTo(0, -684, -150, -652);
    c.closePath();
  };
  shape(ctx, torsoPath, S.coat);
  if (S.top === 'coat') {
    // striped shirt in the V
    ctx.save();
    ctx.beginPath(); ctx.moveTo(-60, -676); ctx.lineTo(60, -676); ctx.lineTo(0, -468); ctx.closePath(); ctx.clip();
    ctx.fillStyle = '#18181c'; ctx.fillRect(-70, -690, 140, 230);
    for (let x = -70; x < 70; x += 26) {
      ctx.fillStyle = '#c42a3c'; ctx.fillRect(x + 4, -690, 7, 230);
      ctx.fillStyle = '#ecebf0'; ctx.fillRect(x + 14, -690, 3, 230);
    }
    ctx.restore();
    shape(ctx, (c) => { c.moveTo(-60, -676); c.lineTo(0, -468); c.lineTo(60, -676); }, null, 5);
    for (const s of [-1, 1]) poly(ctx, [[s * 60, -676], [s * 108, -640], [s * 70, -575], [s * 4, -466]], S.lapel, 5);
    line(ctx, [[0, -466], [0, -282]], 5, OL);
    for (const y of [-425, -360]) ell(ctx, -16, y, 9, 9, '#15151a', 4);
    // two-week stink is drawn by scenes
  } else {
    // hoodie: hood ring, strings, pocket
    ell(ctx, 0, -664, 98, 34, S.lapel, 5);
    for (const s of [-1, 1]) { line(ctx, [[s * 26, -650], [s * 30, -560]], 6, '#f2f2f2'); ell(ctx, s * 30, -556, 7, 9, '#f2f2f2', 3); }
    rr(ctx, -95, -430, 190, 90, 30, S.lapel, 5);
  }

  // ---- braids hanging beside the face ----
  if (S.braids) {
    for (const s of [-1, 1]) {
      for (let i = 0; i < 7; i++) {
        const sway = Math.sin(t * 2 + i * 0.5) * i * 0.8;
        ell(ctx, s * (116 + i * 3.5) + sway, -805 + i * 25, 13, 18, S.hair, 4);
      }
    }
  }

  // ---- arms ----
  for (const s of [-1, 1]) {
    const a = s < 0 ? p.aL : p.aR, e = s < 0 ? p.eL : p.eR;
    const sh = [s * 150, -612];
    const el = [sh[0] + s * Math.sin(a) * 165, sh[1] + Math.cos(a) * 165];
    const b = a + e;
    const hd = [el[0] + s * Math.sin(b) * 150, el[1] + Math.cos(b) * 150];
    limb(ctx, [sh, el, hd], 64, S.coat);
    ell(ctx, hd[0], hd[1], 31, 31, S.skin, 5);
    out[s < 0 ? 'handL' : 'handR'] = hd;
  }

  // ---- head ----
  ctx.save();
  ctx.translate(0, -700);
  ctx.rotate(p.headTilt || 0);
  ctx.translate(0, 700);
  drawHead(ctx, S, p, t);
  ctx.restore();
  out.head = [0, -845 + (p.bob || 0)];
  ctx.restore();
  out.handL[1] += p.bob || 0; out.handR[1] += p.bob || 0;
  return out;
}

function drawHead(ctx, S, p, t) {
  const cx = 0, cy = -845;
  for (const s of [-1, 1]) {
    ell(ctx, s * 128, cy + 5, 25, 37, S.skin, 5);
    ell(ctx, s * 128, cy + 5, 10, 18, S.shade, 0);
  }
  ell(ctx, cx, cy, 133, 158, S.skin);
  // forehead shine
  ell(ctx, -40, -925, 34, 12, 'rgba(255,255,255,0.12)', 0, -0.2);

  // ---- hair ----
  if (S.hairStyle === 'cornrows') {
    const a0 = Math.asin(20 / 160);
    shape(ctx, (c) => {
      c.ellipse(cx, cy, 136, 162, 0, Math.PI + a0, Math.PI * 2 - a0);
      c.bezierCurveTo(118, -925, 64, -950, 0, -950);
      c.bezierCurveTo(-64, -950, -118, -925, -134, -865);
      c.closePath();
    }, S.hair);
    for (let i = -3; i <= 3; i++) {
      const x0 = i * 34, y0 = -948 + Math.abs(i) * Math.abs(i) * 3.2;
      line(ctx, [[x0, y0 + 2], [x0 * 0.62, -1000]], 4.5, S.hairLine);
    }
    for (const s of [-1, 1]) line(ctx, [[s * 112, -890], [s * 92, -950], [s * 70, -985]], 4.5, S.hairLine);
  } else if (S.hairStyle === 'short') {
    shape(ctx, (c) => {
      c.ellipse(cx, cy - 4, 140, 166, 0, Math.PI + 0.25, Math.PI * 2 - 0.25);
      c.quadraticCurveTo(110, -930, 60, -935);
      c.quadraticCurveTo(20, -905, -10, -935);
      c.quadraticCurveTo(-60, -915, -100, -935);
      c.quadraticCurveTo(-126, -905, -134, -885);
      c.closePath();
    }, S.hair);
    line(ctx, [[-60, -985], [-20, -955]], 4, S.hairLine);
    line(ctx, [[30, -990], [60, -955]], 4, S.hairLine);
  }

  // ---- face ----
  const blink = p.expr !== 'shock' && p.expr !== 'love' && (t % 3.7) < 0.12;
  const brow = (s, dy, tilt) => line(ctx, [[s * 92, -892 + dy + s * 0 - tilt * 6], [s * 52, -902 + dy], [s * 18, -896 + dy + tilt * 10]], 11, S.hair === '#191411' ? '#120e0c' : S.hair);
  const ex = p.expr;
  const browDy = ex === 'shock' ? -18 : ex === 'sad' || ex === 'sweat' ? -6 : 0;
  const browTilt = ex === 'sad' || ex === 'sweat' ? -1.5 : ex === 'angry' ? 1.6 : 0;
  for (const s of [-1, 1]) brow(s, browDy, browTilt);

  for (const s of [-1, 1]) {
    const x = s * 52, y = -850;
    if (ex === 'love') { heart(ctx, x, y, 26, '#ff3d6e', 5); continue; }
    if (blink || ex === 'happy') {
      shape(ctx, (c) => { c.moveTo(x - 28, y + 2); c.quadraticCurveTo(x, y - 18, x + 28, y + 2); }, null, 7);
      continue;
    }
    const big = ex === 'shock' ? 1.25 : 1;
    ell(ctx, x, y, 31 * big, 22 * big, '#fbfaf5', 5);
    const lx = x + p.look[0] * 9, ly = y + p.look[1] * 6;
    const ir = ex === 'shock' ? 10 : 15;
    ctx.save();
    ctx.beginPath(); ctx.ellipse(x, y, 30 * big, 21 * big, 0, 0, Math.PI * 2); ctx.clip();
    ell(ctx, lx, ly, ir, ir, S.eye, 0);
    ell(ctx, lx, ly, ir * 0.48, ir * 0.48, '#0d0a08', 0);
    ell(ctx, lx + 5, ly - 5, 4, 4, '#ffffff', 0);
    if (ex === 'smug' || ex === 'tired') {
      ctx.fillStyle = S.skin;
      ctx.fillRect(x - 40, y - 30, 80, ex === 'tired' ? 27 : 22);
    }
    ctx.restore();
    // upper lid line
    shape(ctx, (c) => { c.ellipse(x, y, 31 * big, 22 * big, 0, Math.PI * 1.05, Math.PI * 1.95); }, null, 8);
    if (ex === 'smug' || ex === 'tired') line(ctx, [[x - 30, y - (ex === 'tired' ? 3 : 8)], [x + 30, y - (ex === 'tired' ? 3 : 8)]], 6, OL);
    if (ex === 'tired') ell(ctx, x, y + 26, 24, 7, 'rgba(60,30,40,0.35)', 0);
  }

  // nose
  shape(ctx, (c) => { c.moveTo(-6, -850); c.quadraticCurveTo(-12, -820, -14, -806); }, null, 4, S.shade);
  shape(ctx, (c) => {
    c.moveTo(-30, -784);
    c.quadraticCurveTo(-40, -800, -20, -806);
    c.moveTo(20, -806);
    c.quadraticCurveTo(40, -800, 30, -784);
    c.quadraticCurveTo(0, -772, -30, -784);
  }, null, 5);
  for (const s of [-1, 1]) ell(ctx, s * 12, -786, 6, 4, S.shade, 0);

  // mouth
  if (ex === 'shock') {
    ell(ctx, 0, -722, 26, 32, '#4a1414', 5);
  } else if (ex === 'sad') {
    shape(ctx, (c) => { c.moveTo(-40, -712); c.quadraticCurveTo(0, -748, 40, -712); }, null, 8);
  } else if (ex === 'tape') {
    shape(ctx, (c) => { c.moveTo(-50, -742); c.quadraticCurveTo(0, -728, 50, -742); }, null, 7);
    for (const r of [-0.35, 0.35]) {
      ctx.save(); ctx.translate(0, -735); ctx.rotate(r);
      rr(ctx, -78, -16, 156, 32, 4, '#d9d4c5', 4);
      ctx.restore();
    }
  } else if (ex === 'smug') {
    shape(ctx, (c) => { c.moveTo(-40, -738); c.quadraticCurveTo(10, -722, 52, -756); }, null, 8);
  } else {
    const open = ex === 'love' || ex === 'happy' || ex === 'sweat' ? 1.1 : 1;
    const mouth = (c) => {
      c.moveTo(-64, -750);
      c.quadraticCurveTo(0, -730, 64, -750);
      c.quadraticCurveTo(50, -700 + (open - 1) * -40, 0, -694 - (open - 1) * 30);
      c.quadraticCurveTo(-50, -700 + (open - 1) * -40, -64, -750);
      c.closePath();
    };
    shape(ctx, mouth, '#4a1414');
    ctx.save();
    ctx.beginPath(); mouth(ctx); ctx.clip();
    ctx.fillStyle = '#fbfaf5'; ctx.fillRect(-70, -760, 140, 32);
    ell(ctx, 0, -690, 32, 16, '#c9566a', 0);
    ctx.restore();
    shape(ctx, mouth, null, 6);
  }
  if (ex === 'sweat') {
    shape(ctx, (c) => { c.moveTo(118, -915); c.quadraticCurveTo(140, -880, 126, -866); c.quadraticCurveTo(106, -866, 112, -890); c.closePath(); }, '#7fd0ff', 4);
  }
}
