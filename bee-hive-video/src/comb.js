// The hero honeycomb frame: a canvas texture whose cells build, fill and change over time,
// plus every bee that walks on it (workers, festoon chains, nurses, fanners, the queen...).
import * as THREE from 'three';
import { clamp, lerp, smooth, easeOut, easeIn, easeOutBack, prog, win, rng, INK, ellipse, drawBee } from './util.js';
import { hive, basic, FRAME_Z } from './world.js';

export const CW = 1720, CH = 720, PXU = 4000;           // canvas px  <->  0.43 x 0.18 world units
const X0 = -0.215, Y1 = 0.5425, ZC = FRAME_Z[0] + 0.0006;
export const c2w = (x, y) => new THREE.Vector3(X0 + x / PXU, Y1 - y / PXU, ZC);

const canvas = document.createElement('canvas'); canvas.width = CW; canvas.height = CH;
const ctx = canvas.getContext('2d');
const tex = new THREE.CanvasTexture(canvas); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8;
const heroPlane = new THREE.Mesh(new THREE.PlaneGeometry(CW / PXU, CH / PXU), basic({ map: tex, transparent: true }));
heroPlane.position.set(X0 + CW / PXU / 2, Y1 - CH / PXU / 2, ZC); hive.add(heroPlane);

// ---------------------------------------------------------------- hex grid
const R = 25, HW = Math.sqrt(3) * R, RH = 1.5 * R;
const HEX = new Path2D(), HEX_IN = new Path2D(), HEX_CAP = new Path2D();
for (const [p, s] of [[HEX, 1], [HEX_IN, 0.78], [HEX_CAP, 0.9]]) {
  for (let k = 0; k < 6; k++) { const a = -Math.PI / 2 + (k * Math.PI) / 3; k ? p.lineTo(Math.cos(a) * s, Math.sin(a) * s) : p.moveTo(Math.cos(a) * s, Math.sin(a) * s); }
  p.closePath();
}
const cells = [];
for (let row = 0; ; row++) {
  const y = R * 0.95 + row * RH; if (y > CH + R) break;
  for (let col = -1; ; col++) { const x = col * HW + (row % 2 ? HW / 2 : 0) + HW * 0.5; if (x > CW + HW) break; cells.push({ x, y }); }
}
const BX = CW / 2, BY = 455, BRX = 560, BRY = 245;          // brood nest ellipse
const QX = CW / 2 + 40, QY = 430, CR = 235;                 // winter cluster
const POLLEN = ['#f39a2e', '#f6c12c', '#e2662f', '#f0b13a', '#d9852b'];

function mix(a, b, u) { return [0, 1, 2].map((i) => Math.round(lerp(a[i], b[i], u))); }
const NECTAR = [255, 228, 128], HONEY = [228, 140, 18];

// ---------------------------------------------------------------- timeline-driven state
export function initComb(C) {
  const r = rng(2024);
  const GK = [[C.chew - 0.3, 0], [C.hexagons + 0.8, 150], [C.week, 215], [C.combs + 1.8, 880], [C.summer, 1120], [C.summer + 2.8, 1650]];
  const G = (t) => {
    if (t <= GK[0][0]) return -1;
    for (let i = 1; i < GK.length; i++) if (t <= GK[i][0]) { const [t0, g0] = GK[i - 1], [t1, g1] = GK[i]; return lerp(g0, g1, smooth((t - t0) / (t1 - t0))); }
    return GK[GK.length - 1][1];
  };
  const buildTime = (d) => {
    if (G(GK[GK.length - 1][0]) < d) return Infinity;
    let lo = GK[0][0], hi = GK[GK.length - 1][0];
    for (let i = 0; i < 32; i++) { const mid = (lo + hi) / 2; if (G(mid) >= d) hi = mid; else lo = mid; }
    return hi;
  };

  // queen path across the brood nest
  const QP = [[-80, 360], [170, 340], [420, 330], [560, 400], [700, 360], [820, 430], [940, 390], [1060, 460], [1180, 420], [1290, 500], [1160, 545]];
  const qT0 = C.queenWork - 0.4, qT1 = C.body + 1.4;
  const catmull = (P, u) => {
    const n = P.length - 1, f = clamp(u) * n, i = Math.min(n - 1, Math.floor(f)), lt = f - i;
    const p0 = P[Math.max(0, i - 1)], p1 = P[i], p2 = P[i + 1], p3 = P[Math.min(n, i + 2)];
    const cr = (a, b, c, d) => 0.5 * (2 * b + (-a + c) * lt + (2 * a - 5 * b + 4 * c - d) * lt * lt + (-a + 3 * b - 3 * c + d) * lt * lt * lt);
    return [cr(p0[0], p1[0], p2[0], p3[0]), cr(p0[1], p1[1], p2[1], p3[1])];
  };
  function queenAt(t) {
    if (t < qT0) return null;
    let p, p2;
    if (t <= qT1) { const u = (t - qT0) / (qT1 - qT0); p = catmull(QP, u); p2 = catmull(QP, u + 0.004); }
    else {
      const e = QP[QP.length - 1], f = (tt) => [e[0] + Math.sin((tt - qT1) * 0.35) * 70, e[1] - Math.sin((tt - qT1) * 0.27) * 35];
      p = f(t); p2 = f(t + 0.1);
    }
    const w = smooth(prog(t, C.huddle - 0.2, C.huddle + 1.8));
    const x = lerp(p[0], QX, w), y = lerp(p[1], QY, w);
    let ang = Math.atan2(p2[1] - p[1], p2[0] - p[0]);
    if (w > 0) ang = lerp(ang, -0.4, w);
    return { x, y, ang, moving: t <= qT1 || w < 1 };
  }

  // per-cell schedule
  for (const cell of cells) {
    cell.d = Math.hypot((cell.x - CW / 2) / 1.25, cell.y) + (r() - 0.5) * 40;
    cell.tb = buildTime(cell.d);
    const e = ((cell.x - BX) / BRX) ** 2 + ((cell.y - BY) / BRY) ** 2;
    cell.zone = e < 1 ? 'brood' : e < 1.22 ** 2 ? 'pollen' : 'honey';
    cell.core = e < 0.42 ** 2;
    cell.te = cell.tl = cell.tc = cell.tp = cell.tn = cell.th = cell.tconv = cell.teat = Infinity;
    cell.pcol = POLLEN[Math.floor(r() * POLLEN.length)];
    cell.eggRot = (r() - 0.5) * 0.5;
  }
  const brood = cells.filter((c) => c.zone === 'brood');
  // eggs: laid where the queen walks, then "2,000 a day" fills the rest
  for (const cell of brood) {
    for (let t = C.checks; t <= C.twoK; t += 0.02) { const q = queenAt(t); if (q && Math.hypot(q.x - cell.x, q.y - cell.y) < 64) { cell.te = t + 0.15; break; } }
  }
  const qk = queenAt(C.twoK), rest = brood.filter((c) => c.te === Infinity).sort((a, b) => Math.hypot(a.x - qk.x, a.y - qk.y) - Math.hypot(b.x - qk.x, b.y - qk.y));
  rest.forEach((c, i) => { c.te = C.twoK + 0.2 + (i / rest.length) * 1.9; });
  const byEgg = [...brood].sort((a, b) => a.te - b.te);
  byEgg.forEach((c, i) => { c.tl = C.day3 + 0.1 + (i / byEgg.length) * 1.6; c.tc = C.sealBrood + r() * 1.7; if (!c.core) c.tconv = C.packed + 0.2 + r() * 2.4; });
  let hero = brood[0];
  for (const c of brood) if (Math.hypot(c.x - (BX + 25), c.y - 470) < Math.hypot(hero.x - (BX + 25), hero.y - 470)) hero = c;
  hero.hero = true; hero.tc = C.sealBrood + 0.35; hero.tconv = Infinity;
  for (const cell of cells) {
    if (cell.zone === 'pollen') cell.tp = C.fly + r() * 9;
    if (cell.zone === 'honey') {
      if (cell.tb < C.inside - 0.5) {
        cell.tn = C.inside + r() * 1.5; cell.dk0 = C.fan + r() * 0.6; cell.dk1 = C.thick + 0.8 + r() * 0.6;
        cell.th = r() < 0.82 ? C.sealHoney + 0.1 + r() * 1.8 : Infinity;
      } else { cell.tn = cell.tb + 0.3; cell.dk0 = cell.tb; cell.dk1 = cell.tb + 0.6; cell.th = cell.tb + 1.2; }
    }
    const dq = Math.hypot(cell.x - QX, (cell.y - QY) / 0.85);
    if (dq > CR * 0.85 && dq < CR * 0.85 + 340 && (cell.zone === 'honey' || cell.tconv < Infinity)) cell.teat = C.eating + 0.2 + ((dq - CR * 0.85) / 340) * 2.5;
  }

  // ---------------------------------------------------------------- bees
  const workers = [];
  for (let i = 0; i < 112; i++) {
    const spawn = i < 26 ? C.week + i * 0.06 : i < 64 ? C.combs + (i - 26) * 0.1 : C.summer + (i - 64) * 0.04;
    const pool = cells.filter((c) => c.tb < spawn - 0.3 && c.x > 70 && c.x < CW - 70 && c.y > 50 && c.y < CH - 50);
    const base = pool[Math.floor(r() * pool.length)] || { x: CW / 2, y: 120 };
    const k = workers.length, N = 112;
    const rad = CR * Math.sqrt((k + 0.5) / N), th = k * 2.39996;
    workers.push({
      spawn, bx: base.x, by: base.y,
      ax: 25 + r() * 60, ay: 18 + r() * 40, f1: 0.25 + r() * 0.35, f2: 0.5 + r() * 0.5, p: [r() * 6, r() * 6, r() * 6, r() * 6],
      slot: [QX + Math.cos(th) * rad, QY + Math.sin(th) * rad * 0.85], ph: r() * 6, s: 90 + r() * 10,
    });
  }
  const wanderAt = (w, t) => [
    w.bx + w.ax * Math.sin(w.f1 * t + w.p[0]) + 0.5 * w.ax * Math.sin(w.f2 * t + w.p[1]),
    w.by + w.ay * Math.cos(w.f1 * 0.8 * t + w.p[2]) + 0.5 * w.ay * Math.sin(w.f2 * 1.3 * t + w.p[3]),
  ];
  const chains = [];
  { const xs = [-430, -290, -150, -10, 130, 270, 410]; xs.forEach((dx, j) => chains.push({ x: CW / 2 + dx + (r() - 0.5) * 30, n: 4 + Math.floor(r() * 4), ph: r() * 6 })); }
  const nurses = [];
  { const cand = brood.filter((c) => Math.hypot(c.x - hero.x, c.y - hero.y) < 330 && c !== hero); for (let i = 0; i < 7; i++) { const c = cand[Math.floor(r() * cand.length)]; nurses.push({ c, ang: r() * Math.PI * 2, ph: r() * 6 }); } }
  const fanners = []; for (let i = 0; i < 6; i++) fanners.push({ x: 760 + i * 95 + (r() - 0.5) * 20, y: 150 + (r() - 0.5) * 40, ph: r() * 6 });
  const heroCellW = c2w(hero.x, hero.y);

  // ---------------------------------------------------------------- drawing
  function drawCell(c, cell, t) {
    if (t < cell.tb) return;
    const k = easeOutBack(prog(t, cell.tb, cell.tb + 0.28));
    if (k < 0.06) return;
    const s = R * k;
    c.setTransform(s, 0, 0, s, cell.x, cell.y);
    c.fillStyle = '#f0c25b'; c.fill(HEX);
    c.lineWidth = 2.6 / s; c.strokeStyle = '#6e4c17'; c.stroke(HEX);
    const empty = () => { c.fillStyle = '#b8822f'; c.fill(HEX_IN); c.fillStyle = 'rgba(120,75,20,0.35)'; ellipse(c, 0.05, 0.12, 0.5, 0.42); c.fill(); };
    const honeyCap = (a = 1) => {
      c.globalAlpha = a; c.fillStyle = '#fff1c8'; c.fill(HEX_CAP);
      c.lineWidth = 1.4 / s; c.strokeStyle = '#d4ad5e'; c.stroke(HEX_CAP);
      c.fillStyle = 'rgba(255,255,255,0.8)'; ellipse(c, -0.3, -0.32, 0.22, 0.1, -0.5); c.fill(); c.globalAlpha = 1;
    };
    const honey = (lv, dk) => {
      empty(); if (lv <= 0) return;
      const col = mix(NECTAR, HONEY, dk);
      c.save(); c.scale(Math.sqrt(lv), Math.sqrt(lv));
      c.fillStyle = `rgba(${col[0]},${col[1]},${col[2]},${lerp(0.75, 0.95, dk)})`; c.fill(HEX_IN); c.restore();
      c.strokeStyle = 'rgba(255,255,255,0.7)'; c.lineWidth = 2.2 / s; c.beginPath(); c.arc(-0.05, -0.05, 0.42 * Math.sqrt(lv), Math.PI * 1.05, Math.PI * 1.45); c.stroke();
    };
    // winter: bees eat the honey around the cluster
    if (t >= cell.teat) {
      const u = prog(t, cell.teat, cell.teat + 1.2);
      honey(u < 0.3 ? 1 : 1 - (u - 0.3) / 0.7, 1);
      if (u < 0.3) honeyCap(1 - u / 0.3);
      return;
    }
    if (cell.zone === 'brood') {
      if (t >= cell.tconv) { honey(1, 1); honeyCap(easeOut(prog(t, cell.tconv, cell.tconv + 0.3))); return; }
      if (cell.hero && t >= C.newBee) {
        const h = prog(t, C.newBee, C.newBee + 0.6), out = prog(t, C.newBee + 1.0, C.chews + 0.7);
        if (out >= 1) { empty(); return; }
        c.fillStyle = '#c58b3f'; c.fill(HEX_CAP);
        c.fillStyle = '#2b1a0c'; c.beginPath();
        for (let i = 0; i < 9; i++) { const a = (i / 9) * Math.PI * 2, rr = 0.62 * h * (0.8 + 0.2 * Math.sin(i * 2.7)); i ? c.lineTo(Math.cos(a) * rr, Math.sin(a) * rr) : c.moveTo(Math.cos(a) * rr, Math.sin(a) * rr); }
        c.closePath(); c.fill();
        return;
      }
      if (t >= cell.tc) {
        const p = easeOut(prog(t, cell.tc, cell.tc + 0.25));
        if (p < 1) { empty(); larva(c, 1, s); }
        c.globalAlpha = p; c.fillStyle = '#c78d40'; c.fill(HEX_CAP);
        c.fillStyle = 'rgba(255,215,140,0.55)'; ellipse(c, -0.22, -0.25, 0.3, 0.16, -0.4); c.fill();
        c.lineWidth = 1.3 / s; c.strokeStyle = '#7a5221'; c.stroke(HEX_CAP); c.globalAlpha = 1;
        return;
      }
      if (t >= cell.tl) { empty(); larva(c, 0.55 + 0.45 * prog(t, cell.tl, C.day9), s); return; }
      if (t >= cell.te) {
        empty(); const p = easeOutBack(prog(t, cell.te, cell.te + 0.2));
        c.save(); c.rotate(cell.eggRot); c.scale(p, p); ellipse(c, 0, 0, 0.1, 0.24); c.fillStyle = '#fffdf3'; c.fill(); c.lineWidth = 1.2 / s; c.strokeStyle = '#6b5a45'; c.stroke(); c.restore();
        return;
      }
      empty(); return;
    }
    if (cell.zone === 'pollen') {
      empty();
      if (t >= cell.tp) {
        const lv = easeOut(prog(t, cell.tp, cell.tp + 0.5));
        c.save(); c.scale(lv, lv); c.fillStyle = cell.pcol; c.fill(HEX_IN);
        c.fillStyle = 'rgba(120,60,10,0.35)'; for (let i = 0; i < 5; i++) { ellipse(c, Math.cos(i * 1.7) * 0.35, Math.sin(i * 2.3) * 0.35, 0.07, 0.07); c.fill(); }
        c.restore();
      }
      return;
    }
    if (t >= cell.th) { honey(1, 1); honeyCap(easeOut(prog(t, cell.th, cell.th + 0.3))); return; }
    if (t >= cell.tn) { honey(easeOut(prog(t, cell.tn, cell.tn + 1.2)), prog(t, cell.dk0, cell.dk1)); return; }
    empty();
  }
  function larva(c, sz, s) {
    c.fillStyle = 'rgba(255,250,235,0.55)'; ellipse(c, 0, 0.08, 0.5, 0.36); c.fill();
    c.lineCap = 'round';
    c.strokeStyle = '#6b5a45'; c.lineWidth = 0.3 * sz; c.beginPath(); c.arc(0, 0, 0.3 * sz, 0.5, Math.PI * 1.75); c.stroke();
    c.strokeStyle = '#fff8e8'; c.lineWidth = 0.22 * sz; c.beginPath(); c.arc(0, 0, 0.3 * sz, 0.5, Math.PI * 1.75); c.stroke();
  }

  function draw(t) {
    const c = ctx;
    c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, CW, CH);
    // dark cavity behind the comb (hides the frames further back)
    const g = c.createLinearGradient(0, 0, 0, CH); g.addColorStop(0, '#3b2512'); g.addColorStop(1, '#24160a');
    c.fillStyle = g; c.fillRect(0, 0, CW, CH);
    for (const cell of cells) drawCell(c, cell, t);
    c.setTransform(1, 0, 0, 1, 0, 0);

    // warm glows (95°F brood nest, winter cluster)
    const g1 = Math.min(prog(t, C.warm, C.warm + 0.8), 1 - prog(t, C.outside + 1.2, C.fall));
    const g2 = Math.min(prog(t, C.shiver - 0.4, C.shiver + 0.6), 1 - prog(t, C.end, C.end + 1.2));
    for (const [gx, gy, gr, ga] of [[BX, BY, 640, g1 * 0.4], [QX, QY, 420, g2 * (0.45 + 0.08 * Math.sin(t * 9))]]) {
      if (ga <= 0) continue;
      const g = c.createRadialGradient(gx, gy, 10, gx, gy, gr);
      g.addColorStop(0, `rgba(255,140,40,${ga})`); g.addColorStop(1, 'rgba(255,120,30,0)');
      c.fillStyle = g; c.fillRect(0, 0, CW, CH);
    }

    // festoon chains + wax flakes
    const chainA = win(t, C.chains - 0.3, C.combs + 1.4, 0.5, 1.2);
    if (chainA > 0) chains.forEach((ch, j) => {
      for (let k = 0; k < ch.n; k++) {
        const pop = easeOutBack(prog(t, C.chains + k * 0.13 + j * 0.06, C.chains + k * 0.13 + j * 0.06 + 0.3));
        if (pop <= 0.02) continue;
        const sway = Math.sin(t * 1.3 + ch.ph) * k * 5;
        const x = ch.x + sway, y = 36 + k * 58;
        drawBee(c, x, y, Math.PI / 2 + (k % 2 ? 0.28 : -0.28), 88 * pop, t, { alpha: chainA, spread: 0.35 });
        const fl = prog(t, C.flakes + (j * 7 + k) * 0.035, C.flakes + (j * 7 + k) * 0.035 + 0.25) * (1 - prog(t, C.combs, C.combs + 0.6));
        if (k >= 1 && fl > 0) {
          c.save(); c.translate(x + 20, y + 12); c.rotate(k + j); c.scale(fl, fl);
          c.fillStyle = `rgba(255,255,250,${0.9 * chainA})`; c.beginPath();
          for (let i = 0; i < 5; i++) { const a = (i / 5) * Math.PI * 2; i ? c.lineTo(Math.cos(a) * 8, Math.sin(a) * 8) : c.moveTo(8, 0); }
          c.closePath(); c.fill(); c.strokeStyle = 'rgba(120,100,60,0.8)'; c.lineWidth = 1.4; c.stroke();
          c.fillStyle = `rgba(255,255,255,${0.6 + 0.4 * Math.sin(t * 8 + k)})`; ellipse(c, -2, -3, 2.5, 1.5); c.fill();
          c.restore();
        }
      }
    });

    // workers
    const huddle = (i) => smooth(prog(t, C.huddle + i * 0.008, C.huddle + i * 0.008 + 1.7));
    const shiver = prog(t, C.shiver - 0.2, C.shiver + 0.3);
    workers.forEach((w, i) => {
      if (t < w.spawn) return;
      const alpha = prog(t, w.spawn, w.spawn + 0.4);
      let [x, y] = wanderAt(w, t); const [x2, y2] = wanderAt(w, t + 0.06);
      let ang = Math.atan2(y2 - y, x2 - x);
      const moving = Math.hypot(x2 - x, y2 - y) > 0.6;
      if (t > C.day21 - 0.5 && t < C.foragers + 0.5) { // keep the emerging cell clear
        const dx = x - hero.x, dy = y - hero.y, d = Math.hypot(dx, dy);
        if (d < 170) { x = hero.x + (dx / (d || 1)) * 170; y = hero.y + (dy / (d || 1)) * 170; }
      }
      const h = huddle(i);
      if (h > 0) {
        x = lerp(x, w.slot[0], h); y = lerp(y, w.slot[1], h);
        if (h > 0.5) ang = Math.atan2(QY - y, QX - x) + Math.sin(w.ph) * 0.3;
        x += Math.sin(t * 61 + w.ph) * 1.8 * shiver; y += Math.cos(t * 57 + w.ph) * 1.8 * shiver;
      }
      drawBee(c, x, y, ang, w.s, t, { alpha, walk: moving && h < 0.9, phase: w.ph, spread: shiver > 0 ? 0.22 + 0.12 * Math.sin(t * 50 + w.ph) : 0.22 });
    });

    // nurse bees feeding larvae
    const na = win(t, C.nurse - 0.5, C.day9 + 0.4, 0.4, 0.4);
    if (na > 0) nurses.forEach((n) => {
      const bob = 10 + Math.sin(t * 6 + n.ph) * 6;
      drawBee(c, n.c.x - Math.cos(n.ang) * (34 + bob), n.c.y - Math.sin(n.ang) * (34 + bob), n.ang, 94, t, { alpha: na });
    });

    // passing nectar bee-to-bee
    const pa = win(t, C.pass - 0.4, C.fan + 0.4, 0.4, 0.4);
    if (pa > 0) {
      const px = 1060, py = 235;
      drawBee(c, px - 46, py, 0, 96, t, { alpha: pa });
      drawBee(c, px + 46, py, Math.PI, 96, t, { alpha: pa });
      const pulse = 0.8 + 0.2 * Math.sin(t * 10);
      c.globalAlpha = pa; ellipse(c, px, py, 9 * pulse, 7 * pulse); c.fillStyle = '#ffcf3a'; c.fill(); c.strokeStyle = INK; c.lineWidth = 2; c.stroke(); c.globalAlpha = 1;
    }

    // fanners + airflow
    const fa = win(t, C.fan - 0.3, C.thick + 1.4, 0.4, 0.5);
    if (fa > 0) {
      fanners.forEach((f) => drawBee(c, f.x, f.y, -Math.PI / 2 + Math.sin(f.ph) * 0.2, 96, t, { alpha: fa, fan: true }));
      c.lineCap = 'round';
      for (let i = 0; i < 9; i++) {
        const y = 90 + i * 34, x = CW - ((t * 260 + i * 197) % (CW + 300));
        c.strokeStyle = `rgba(255,255,255,${0.55 * fa})`; c.lineWidth = 5; c.beginPath();
        for (let k = 0; k <= 12; k++) { const xx = x + k * 14, yy = y + Math.sin(k * 0.8 + t * 6 + i) * 6; k ? c.lineTo(xx, yy) : c.moveTo(xx, yy); }
        c.stroke();
      }
    }

    // the "1/12 teaspoon" bee
    const ta = win(t, C.twelfth - 0.3, C.summer + 0.2, 0.4, 0.4);
    if (ta > 0) { const x = 990 + (t - C.twelfth) * 14, y = 385 + Math.sin(t * 0.9) * 8; drawBee(c, x, y, 0.08, 100, t, { alpha: ta, walk: true }); }

    // emerging bee (day 21)
    if (t >= C.newBee + 0.4 && t < C.foragers + 1.5) {
      const peek = prog(t, C.newBee + 0.4, C.newBee + 1.0), out = easeInOutLocal(prog(t, C.newBee + 1.0, C.chews + 0.7));
      if (out <= 0) {
        c.save(); c.translate(hero.x, hero.y); c.scale(peek, peek);
        ellipse(c, 0, 0, 11, 12); c.fillStyle = '#2b1d10'; c.fill(); c.strokeStyle = INK; c.lineWidth = 2; c.stroke();
        c.lineWidth = 2.6; for (const sd of [-1, 1]) { c.beginPath(); c.moveTo(sd * 4, -9); c.quadraticCurveTo(sd * 8, -20, sd * 15, -24 - Math.sin(t * 9) * 3); c.stroke(); }
        c.restore();
      } else {
        const x = lerp(hero.x, hero.x + 95, out) + Math.max(0, t - C.chews - 0.7) * 20, y = lerp(hero.y, hero.y - 30, out);
        drawBee(c, x, y, -0.3, lerp(55, 92, out), t, { young: true, walk: true, spread: 0.12 + 0.3 * (1 - out) });
      }
    }

    // queen (always on top)
    const q = queenAt(t);
    if (q) drawBee(c, q.x, q.y, q.ang, 128, t, { queen: true, walk: q.moving, phase: 1.3 });

    tex.needsUpdate = true;
  }
  function easeInOutLocal(u) { return u < 0.5 ? 2 * u * u : 1 - Math.pow(-2 * u + 2, 2) / 2; }

  return {
    draw,
    queenWorld: (t) => { const q = queenAt(t); return q ? c2w(q.x, q.y) : null; },
    heroCellWorld: heroCellW,
    broodWorld: c2w(BX, BY),
    clusterWorld: c2w(QX, QY),
    nurseWorld: () => c2w(nurses[0].c.x, nurses[0].c.y),
    passWorld: c2w(1060, 235),
    fanWorld: c2w(1000, 160),
    tspWorld: c2w(1010, 385),
  };
}
