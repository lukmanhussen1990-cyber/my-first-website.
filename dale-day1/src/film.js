// Day 1 episode: every shot keyed to the voiceover word timings.
import { OL, shape, ell, rr, poly, line, heart, sparkle, txt, pop, FONT } from './draw.js';
import { drawPerson, POSES, DALE, NEIGHBOR, HEAD_Y, HEAD_W } from './people.js';
import * as PR from './props.js';
import { WORDS } from './words.js';
import { clamp, k, ease, lerp, rng } from './util.js';

const { W, H } = PR;

// ---------- helpers ----------
function person(ctx, S, x, y, s, pose, t, rot = 0) {
  ctx.save();
  ctx.translate(x, y);
  if (rot) ctx.rotate(rot);
  ctx.scale(s, s);
  const o = drawPerson(ctx, S, pose, t);
  ctx.restore();
  const tf = ([hx, hy]) => {
    const c = Math.cos(rot), sn = Math.sin(rot);
    return [x + (hx * c - hy * sn) * s, y + (hx * sn + hy * c) * s];
  };
  return { handL: tf(o.handL), handR: tf(o.handR), head: tf(o.head) };
}

/** Close-up framing: head centre at (cx, headY), head drawn headW pixels wide. */
function bust(ctx, S, pose, t, cx, headY, headW) {
  const sc = headW / HEAD_W;
  return person(ctx, S, cx, headY - HEAD_Y * sc, sc, pose, t);
}

function vignette(ctx) {
  const g = ctx.createRadialGradient(W / 2, H * 0.45, H * 0.3, W / 2, H * 0.5, H * 0.75);
  g.addColorStop(0, 'rgba(0,0,0,0)');
  g.addColorStop(1, 'rgba(8,6,20,0.38)');
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
}

function cam(ctx, cx, cy, z) {
  ctx.translate(W / 2, H / 2);
  ctx.scale(z, z);
  ctx.translate(-cx, -cy);
}

/** Red label that pops in like a sticker. */
function stamp(ctx, text, x, y, t, t0, { bg = '#e8393f', fg = '#ffffff', rot = -0.06, size = 84, t1 = 1e9 } = {}) {
  if (t < t0 || t > t1) return;
  const s = pop(k(t, t0, t0 + 0.22)) * (1 - 0.0 * k(t, t1 - 0.1, t1));
  if (s <= 0) return;
  ctx.save();
  ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s);
  ctx.font = FONT(size);
  const w = ctx.measureText(text).width + size * 0.7, h = size * 1.25;
  rr(ctx, -w / 2 + 8, -h / 2 + 10, w, h, 18, 'rgba(0,0,0,0.3)', 0);
  rr(ctx, -w / 2, -h / 2, w, h, 18, bg, 7);
  txt(ctx, text, 0, 4, { size, color: fg });
  ctx.restore();
}

function floatHearts(ctx, x, y, t, n = 5, spread = 140, seed = 1) {
  const r = rng(seed);
  for (let i = 0; i < n; i++) {
    const ph = (t * 0.8 + r()) % 1;
    const hx = x + (r() - 0.5) * spread + Math.sin(t * 3 + i) * 14;
    const hy = y - ph * 260;
    const s = (14 + r() * 14) * Math.sin(ph * Math.PI);
    if (s > 1) heart(ctx, hx, hy, s, '#ff3d6e', 4);
  }
}

function stink(ctx, x, y, t, w = 260) {
  for (let i = 0; i < 5; i++) {
    const ph = (t * 0.7 + i / 5) % 1;
    const bx = x - w / 2 + (i / 4) * w;
    ctx.globalAlpha = Math.sin(ph * Math.PI) * 0.9;
    ctx.beginPath();
    for (let j = 0; j <= 10; j++) {
      const yy = y - ph * 160 - j * 14;
      const xx = bx + Math.sin(j * 0.9 + t * 6 + i) * 12;
      j ? ctx.lineTo(xx, yy) : ctx.moveTo(xx, yy);
    }
    ctx.lineWidth = 9; ctx.strokeStyle = '#7fcf3a'; ctx.lineCap = 'round'; ctx.stroke();
    ctx.globalAlpha = 1;
  }
}

function fly(ctx, x, y, t, ph) {
  const fx = x + Math.cos(t * 5 + ph) * 120, fy = y + Math.sin(t * 7 + ph) * 50;
  ell(ctx, fx - 9, fy - 12, 10, 7, 'rgba(220,240,255,0.9)', 3, -0.5 + Math.sin(t * 60) * 0.4);
  ell(ctx, fx + 9, fy - 12, 10, 7, 'rgba(220,240,255,0.9)', 3, 0.5 - Math.sin(t * 60) * 0.4);
  ell(ctx, fx, fy, 10, 8, '#1b1726', 0);
}

function tear(ctx, x, y, s) {
  shape(ctx, (c) => { c.moveTo(x, y - 18 * s); c.quadraticCurveTo(x + 14 * s, y, x, y + 10 * s); c.quadraticCurveTo(x - 14 * s, y, x, y - 18 * s); }, '#7fd0ff', 4);
}

function arrow(ctx, x1, y1, x2, y2, color = '#ffd23f') {
  const a = Math.atan2(y2 - y1, x2 - x1);
  line(ctx, [[x1, y1], [x2, y2]], 26, OL);
  line(ctx, [[x1, y1], [x2, y2]], 14, color);
  ctx.save(); ctx.translate(x2, y2); ctx.rotate(a);
  poly(ctx, [[30, 0], [-26, -34], [-26, 34]], color, 6);
  ctx.restore();
}

// ---------- HUD ----------
const HUD = [
  { label: 'DAY', value: () => '1', color: '#ffa63f' },
  { label: 'SANITY', value: () => '3%', color: '#ff4a4a' },
  { label: 'GLOW-UP', value: () => '0%', color: '#5fd35a' },
  { label: 'AURA', value: () => '8', sub: '/100', color: '#ff6fae' },
];
function hud(ctx, t) {
  const show = k(t, 4.35, 4.6) * (1 - k(t, 46.0, 46.2));
  if (show <= 0) return;
  ctx.save();
  ctx.globalAlpha = show;
  ctx.translate(0, (1 - show) * -40);
  const pulse = (i) => {
    const hits = [[33.0, 1], [34.1, 2], [35.4, 3], [44.5, 2]];
    let p = 0;
    for (const [tt, idx] of hits) if (idx === i) p = Math.max(p, Math.max(0, 1 - Math.abs(t - tt - 0.15) / 0.3));
    return 1 + p * 0.25;
  };
  const widths = [130, 190, 210, 190];
  let x = 70;
  HUD.forEach((b, i) => {
    const w = widths[i], y = 200, h = 104;
    ctx.save(); ctx.translate(x + w / 2, y + h / 2); ctx.scale(pulse(i), pulse(i)); ctx.translate(-x - w / 2, -y - h / 2);
    rr(ctx, x, y, w, h, 12, '#1c1d31', 0);
    txt(ctx, b.label, x + w / 2, y + 26, { size: 20, color: '#c9cad8', weight: 800, spacing: 0.5 });
    if (b.sub) {
      ctx.font = FONT(46);
      const vw = ctx.measureText(b.value()).width;
      ctx.font = FONT(20, 800);
      const sw = ctx.measureText(b.sub).width;
      const x0 = x + w / 2 - (vw + sw) / 2;
      txt(ctx, b.value(), x0, y + 70, { size: 46, color: b.color, align: 'left' });
      txt(ctx, b.sub, x0 + vw + 2, y + 78, { size: 20, color: '#c9cad8', weight: 800, align: 'left' });
    } else txt(ctx, b.value(), x + w / 2, y + 70, { size: 46, color: b.color });
    ctx.restore();
    x += w + 10;
  });
  ctx.restore();
}

// ---------- captions (2-word chunks, keyword colours) ----------
const COLORS = [
  [/^DALE/, '#ffd23f'], [/^NEIGHBOR/, '#ff6fae'], [/^FIX/, '#ff4a4a'], [/^ROOF/, '#ffa63f'], [/^MORNING/, '#ffa63f'],
  [/^(CAR|DRIVEWAY)/, '#4fc3ff'], [/^(CAKE|NINE)/, '#ff6fae'], [/^TRASH/, '#7ee36b'], [/^(LOOKS|COAT|BRAIDS|WEEKS)/, '#ffa63f'],
  [/^HELP/, '#ff4a4a'], [/^(THERAPIST|DOCTOR)/, '#7ee36b'], [/^COMMENT/, '#7ee36b'], [/^(BRAIN|FACE|LIFE)/, '#ffd23f'],
  [/^GLOW/, '#7ee36b'], [/^VIDEO/, '#4fc3ff'], [/^(ONE\.?|DAY)$/, '#ffa63f'],
];
const CHUNKS = (() => {
  const out = [];
  let cur = null;
  WORDS.forEach(([w, s, e], i) => {
    const prev = WORDS[i - 1];
    const gap = prev ? s - prev[2] : 0;
    const word = w.toUpperCase();
    const brk = !cur || cur.words.length >= 2 || /[.,?!]$/.test(cur.words[cur.words.length - 1].w) || gap > 0.35 || (cur.text + ' ' + word).length > 16;
    if (brk) { cur = { s, e, words: [], text: '' }; out.push(cur); }
    const next = WORDS[i + 1];
    const isChoice = /^[AB]\.?$/.test(word) && (word.endsWith('.') || (next && /^or$/i.test(next[0])) || (WORDS[i - 1] && /^or$/i.test(WORDS[i - 1][0])));
    cur.words.push({ w: word, color: isChoice ? '#ffd23f' : (COLORS.find(([re]) => re.test(word)) || [0, '#ffffff'])[1] });
    cur.text = (cur.text + ' ' + word).trim();
    cur.e = e;
  });
  out.forEach((c, i) => { const n = out[i + 1]; c.end = n ? (n.s - c.e > 0.5 ? c.e + 0.35 : n.s) : c.e + 0.8; });
  return out;
})();

function captions(ctx, t) {
  const c = CHUNKS.find((ch) => t >= ch.s && t < ch.end);
  if (!c) return;
  const size = 70;
  ctx.font = FONT(size);
  const space = ctx.measureText(' ').width;
  const widths = c.words.map((w) => ctx.measureText(w.w).width);
  const total = widths.reduce((a, b) => a + b, 0) + space * (c.words.length - 1);
  const u = k(t, c.s, c.s + 0.08);
  const sc = 1.12 - 0.12 * u;
  ctx.save();
  ctx.translate(W / 2, H * 0.835);
  ctx.scale(sc, sc);
  let x = -total / 2;
  c.words.forEach((w, i) => {
    ctx.lineJoin = 'round';
    txt(ctx, w.w, x, 0, { size, color: w.color, sw: 13, align: 'left' });
    x += widths[i] + space;
  });
  ctx.restore();
}

// ---------- scenes ----------
const SCENES = [
  // Day one. This is Dale.
  [0.0, 2.24, (ctx, t) => {
    const z = 1 + k(t, 0, 2.24) * 0.08;
    cam(ctx, 540, 1040 - k(t, 1.2, 2.24) * 60, z);
    PR.bedroom(ctx, t);
    person(ctx, DALE, 540, 1690, 1.0, { ...(t > 1.25 ? POSES.wave(t) : POSES.idle(t)), expr: 'grin' }, t);
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    stamp(ctx, 'DAY 1', 250, 300, t, 0.05, { size: 96, rot: -0.08 });
    if (t > 1.3) stamp(ctx, 'DALE', 820, 1050, t, 1.4, { bg: '#ffd23f', fg: '#1b1726', rot: 0.08, size: 70 });
  }],
  // He's obsessed with his neighbor... (seen from the neighbour's side: Dale in his window with binoculars)
  [2.24, 4.0, (ctx, t) => {
    cam(ctx, 540, 960, 1 + k(t, 2.24, 4.0) * 0.06);
    ctx.fillStyle = '#5c8fcc'; ctx.fillRect(-100, -100, W + 200, H + 200);
    ctx.fillStyle = 'rgba(0,0,0,0.07)';
    for (let y = 0; y < H; y += 40) ctx.fillRect(-100, y, W + 200, 6);
    rr(ctx, 110, 380, 860, 1000, 14, '#f7f3ea');
    ctx.save();
    ctx.beginPath(); ctx.roundRect(140, 410, 800, 940, 8); ctx.clip();
    PR.bedroom(ctx, t);
    const ob = person(ctx, DALE, 540, 1640, 1.0, { ...POSES.binoculars(t), expr: 'love' }, t);
    PR.binoculars(ctx, ob.head[0], ob.head[1] - 22, 0.62);
    ctx.restore();
    line(ctx, [[540, 410], [540, 440]], 12, '#f7f3ea');
    rr(ctx, 80, 1360, 920, 50, 10, '#f7f3ea');
    floatHearts(ctx, 540, 720, t, 7, 520, 2);
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    stamp(ctx, 'OBSESSED', 540, 420, t, 2.5, { size: 90, rot: -0.05 });
  }],
  // ...and we need to fix him.
  [4.0, 5.98, (ctx, t) => {
    cam(ctx, 540, 960, 1 + k(t, 4.0, 5.98) * 0.05);
    PR.mintBg(ctx, t);
    bust(ctx, DALE, { ...POSES.idle(t), expr: 'love', look: [0, 0] }, t, 540, 860, 600);
    floatHearts(ctx, 540, 700, t, 6, 600, 4);
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    stamp(ctx, 'FIX HIM', 540, 1250, t, 4.72, { size: 110, rot: -0.05 });
  }],
  // He waves at his neighbor every morning.
  [5.98, 8.38, (ctx, t) => {
    const u = ease.out(k(t, 5.98, 7.8));
    cam(ctx, 540, 1080, 1.05);
    PR.street(ctx, t, u);
    person(ctx, NEIGHBOR, 815, 1172, 0.27, { ...POSES.coffee(t), expr: t > 6.8 ? 'shock' : 'grin' }, t);
    PR.mug(ctx, 815 + 40, 1172 - 470 * 0.27 + 10, 0.4);
    person(ctx, DALE, 300, 1395, 0.36, { ...POSES.wave(t * 1.3), expr: 'love' }, t);
    floatHearts(ctx, 300, 1000, t, 4, 160, 6);
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    stamp(ctx, '6:00 AM', 790, 430, t, 7.0, { bg: '#ffd23f', fg: '#1b1726', rot: 0.07, size: 76 });
  }],
  // From the roof.
  [8.38, 9.68, (ctx, t) => {
    const z = lerp(1.9, 1.6, ease.out(k(t, 8.38, 9.6)));
    cam(ctx, 330, 640, z);
    PR.street(ctx, t, 1);
    person(ctx, NEIGHBOR, 815, 1172, 0.27, { ...POSES.coffee(t), expr: 'shock', look: [-1, -1] }, t);
    person(ctx, DALE, 265, 600, 0.3, { ...POSES.waveBoth(t), expr: 'love' }, t);
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    stamp(ctx, 'FROM THE ROOF', 540, 1180, t, 8.5, { size: 80, rot: -0.05 });
  }],
  // He bought the same car as him, then parked it in his driveway.
  [9.68, 13.44, (ctx, t) => {
    cam(ctx, 560, 1260, 1.25);
    PR.street(ctx, t, 1);
    const shock = t > 11.9;
    person(ctx, NEIGHBOR, 815, 1172, 0.27, { ...(shock ? POSES.shrug(t) : POSES.coffee(t)), expr: shock ? 'shock' : 'grin', look: [-1, 0] }, t);
    // neighbour's car parked in his driveway
    PR.car(ctx, 860, 1390, 0.62, '#e8393f', { flip: true });
    // Dale's identical car: drives in along the road, then pulls into the same driveway
    let cx, cy, sc = 0.62, shake = 0;
    if (t < 11.46) { cx = lerp(-300, 380, ease.out(k(t, 9.7, 10.9))); cy = 1640; }
    else { const u = ease.inOut(k(t, 11.5, 12.35)); cx = lerp(380, 640, u); cy = lerp(1640, 1395, u); }
    if (t > 12.35) shake = Math.sin(t * 60) * 6 * (1 - k(t, 12.35, 12.8));
    PR.car(ctx, cx + shake, cy, sc, '#e8393f', { driver: (c) => PR.daleHeadSmall(c, 45, -122, 30) });
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    stamp(ctx, 'SAME CAR', 540, 450, t, 10.3, { bg: '#4fc3ff', fg: '#1b1726', size: 84, rot: -0.05 });
    stamp(ctx, 'HIS DRIVEWAY', 540, 600, t, 12.3, { size: 76, rot: 0.04 });
  }],
  // He brought him a cake every day for nine days.
  [13.44, 17.66, (ctx, t) => {
    cam(ctx, 540, 1000, 1);
    PR.porch(ctx);
    const n = t < 14.36 ? 0 : 1 + Math.min(8, Math.floor(k(t, 14.36, 16.3) * 9));
    const spots = [[880, 1520], [990, 1520], [770, 1520], [935, 1440], [825, 1440], [1045, 1440], [880, 1360], [990, 1360], [935, 1280]];
    for (let i = 0; i < n; i++) PR.cake(ctx, spots[i][0], spots[i][1], 0.5);
    const o = person(ctx, DALE, 250, 1720, 0.62, { ...POSES.hold(t), expr: 'love', look: [1, 0] }, t);
    PR.cake(ctx, (o.handL[0] + o.handR[0]) / 2, (o.handL[1] + o.handR[1]) / 2 + 10, 0.62);
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    if (t > 14.36) stamp(ctx, 'DAY ' + Math.max(1, n), 540, 420, t, 14.36, { bg: '#ffa63f', fg: '#1b1726', size: 92, rot: -0.04 });
    stamp(ctx, '9 CAKES', 540, 570, t, 16.5, { bg: '#ff6fae', size: 84, rot: 0.05 });
  }],
  // His neighbor moved his trash cans, Dale moved his too.
  [17.66, 21.36, (ctx, t) => {
    cam(ctx, 540, 1060, 1.05);
    PR.curb(ctx);
    const nu = ease.inOut(k(t, 17.9, 19.1)), du = ease.inOut(k(t, 19.95, 20.7));
    const nOff = nu * 110, dOff = du * 110;
    // neighbour pushing his cans
    if (t < 19.6) person(ctx, NEIGHBOR, 690 + nOff - 70, 1430, 0.3, { ...(nu > 0 && nu < 1 ? POSES.push(t) : POSES.idle(t)), expr: 'grin' }, t);
    PR.trashCan(ctx, 730 + nOff, 1470, 0.8);
    PR.trashCan(ctx, 880 + nOff, 1470, 0.8, '#3a6fb0', '#2c5690');
    // Dale copies exactly
    person(ctx, DALE, 120 + dOff - 40, 1430, 0.3, { ...(du > 0 && du < 1 ? POSES.push(t) : POSES.idle(t)), expr: t > 20.6 ? 'smug' : 'grin', look: [1, 0] }, t);
    PR.trashCan(ctx, 170 + dOff, 1470, 0.8);
    PR.trashCan(ctx, 320 + dOff, 1470, 0.8, '#3a6fb0', '#2c5690');
    if (t > 19.2 && t < 19.9) { arrow(ctx, 730, 1120, 860, 1120); }
    if (t > 20.0) { arrow(ctx, 170, 1120, 300, 1120, '#ff6fae'); }
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    stamp(ctx, 'COPYCAT', 540, 450, t, 20.55, { bg: '#ffd23f', fg: '#1b1726', size: 92, rot: -0.06 });
  }],
  // And his looks? Same coat for two weeks, braids crying for help.
  [21.36, 25.82, (ctx, t) => {
    cam(ctx, 540, 960, 1 + k(t, 21.36, 25.8) * 0.12);
    PR.mintBg(ctx, t);
    const expr = t < 22.4 ? 'grin' : t < 24.3 ? 'tired' : 'sad';
    bust(ctx, DALE, { ...POSES.idle(t), expr }, t, 540, 860, 600);
    if (t > 22.5) { stink(ctx, 300, 1250, t); stink(ctx, 780, 1250, t + 0.3); fly(ctx, 540, 1150, t, 0); fly(ctx, 540, 1250, t, 2); }
    if (t > 24.4) {
      const r = rng(9);
      for (let i = 0; i < 10; i++) {
        const ph = (t * 1.2 + r()) % 1;
        const side = i % 2 ? 1 : -1;
        tear(ctx, 540 + side * (330 + ph * 90 + r() * 20), 980 + r() * 200 + ph * 140, 1.3);
      }
      // frizz on the braids
      for (const s of [-1, 1]) for (let i = 0; i < 7; i++) line(ctx, [[540 + s * (290 + i * 8), 930 + i * 60], [540 + s * (330 + i * 8 + (i % 2) * 16), 912 + i * 60]], 5, '#191411');
    }
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    if (t > 21.4 && t < 22.4) stamp(ctx, 'HIS LOOKS?', 540, 420, t, 21.45, { bg: '#ffd23f', fg: '#1b1726', size: 84 });
    stamp(ctx, '14 DAYS', 540, 420, t, 23.2, { bg: '#7fcf3a', fg: '#1b1726', size: 96, rot: -0.05, t1: 24.35 });
    stamp(ctx, 'HELP!', 540, 420, t, 25.1, { size: 110, rot: 0.06 });
  }],
  // That's where you come in. You're Dale's therapist now.
  [25.82, 29.48, (ctx, t) => {
    cam(ctx, 540, 1000, 1);
    PR.office(ctx, t);
    PR.diploma(ctx, 800, 520, pop(k(t, 27.8, 28.1)));
    PR.couch(ctx);
    person(ctx, DALE, 655, 1105, 0.52, { aL: 2.9, eL: 0.6, aR: 2.9, eR: -0.6, lL: 0.05, lR: 0.12, expr: 'love' }, t, -Math.PI / 2);
    PR.armchair(ctx);
    if (t > 26.6) arrow(ctx, 880, 700 + Math.sin(t * 8) * 10, 880, 880 + Math.sin(t * 8) * 10);
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    stamp(ctx, 'YOU', 880, 620, t, 26.65, { bg: '#ffd23f', fg: '#1b1726', size: 80, rot: 0.06, t1: 27.7 });
    stamp(ctx, "DALE'S THERAPIST", 540, 400, t, 28.1, { bg: '#5fd35a', fg: '#1b1726', size: 70, rot: -0.04 });
  }],
  // Whatever you comment, Dale has to do it in the next video.
  [29.48, 33.0, (ctx, t) => {
    cam(ctx, 540, 1000, 1);
    PR.office(ctx, t);
    PR.couch(ctx);
    person(ctx, DALE, 655, 1105, 0.52, { aL: 2.9, eL: 0.6, aR: 2.9, eR: -0.6, lL: 0.05, lR: 0.12, expr: 'shock' }, t, -Math.PI / 2);
    PR.armchair(ctx);
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.fillStyle = 'rgba(16,12,36,0.62)'; ctx.fillRect(0, 0, W, H);
    const cards = [
      [29.6, '@couch_doctor', 'make him touch grass', '2.1K', '#7d5bc7'],
      [30.15, '@dr.feelgood', 'haircut. immediately.', '1.4K', '#ff8a3d'],
      [30.7, '@brain_fixer', 'one day no neighbor', '980', '#3aa6e0'],
    ];
    cards.forEach(([t0, u, s, l, c], i) => {
      if (t < t0) return;
      const p = ease.back(k(t, t0, t0 + 0.3));
      PR.commentCard(ctx, lerp(-900, 70, p), 330 + i * 190, 940, u, s, l, c);
    });
    if (t > 31.7) {
      const p = pop(k(t, 31.7, 31.95));
      ctx.save(); ctx.translate(540, 1080); ctx.scale(p, p);
      rr(ctx, -330, -110, 660, 220, 40, '#e8393f', 7);
      poly(ctx, [[-250, -55], [-250, 55], [-160, 0]], '#ffffff', 6);
      txt(ctx, 'NEXT VIDEO', 60, 6, { size: 74, color: '#fff' });
      ctx.restore();
    }
  }],
  // Fix his brain. Fix his face. Fix his life.
  [33.0, 37.14, (ctx, t) => {
    cam(ctx, 540, 960, 1);
    PR.mintBg(ctx, t);
    const expr = t < 34.1 ? 'love' : t < 35.4 ? 'shock' : 'sweat';
    bust(ctx, DALE, { ...POSES.idle(t), expr }, t, 540, 900, 540);
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    if (t > 33.0) { const p = pop(k(t, 33.0, 33.25)); ctx.save(); ctx.translate(200, 440); ctx.scale(p, p); PR.brainIcon(ctx, 0, 0, 0.95); ctx.restore(); }
    if (t > 34.1) { const p = pop(k(t, 34.1, 34.35)); ctx.save(); ctx.translate(540, 430); ctx.scale(p, p); for (const [dx, dy, s] of [[0, 0, 56], [-60, 45, 28], [55, 50, 22]]) sparkle(ctx, dx, dy, s, '#ffe066', 5); ctx.restore(); }
    if (t > 35.4) { const p = pop(k(t, 35.4, 35.65)); ctx.save(); ctx.translate(880, 440); ctx.scale(p, p); heart(ctx, 0, 0, 62, '#ff3d6e', 7); ctx.restore(); }
    stamp(ctx, 'BRAIN', 200, 580, t, 33.05, { size: 60, rot: -0.08 });
    stamp(ctx, 'FACE', 540, 580, t, 34.15, { size: 60, rot: 0.08, bg: '#ffd23f', fg: '#1b1726' });
    stamp(ctx, 'LIFE', 880, 580, t, 35.45, { size: 60, rot: -0.04, bg: '#ff6fae' });
  }],
  // So, doctor, where do we start?
  [37.14, 39.64, (ctx, t) => {
    cam(ctx, 540, 960, 1 + k(t, 37.14, 39.6) * 0.05);
    ctx.fillStyle = '#9c6b47'; ctx.fillRect(-100, -100, W + 200, H + 200);
    ctx.strokeStyle = 'rgba(0,0,0,0.12)'; ctx.lineWidth = 6;
    for (let y = -100; y < H + 100; y += 110) { ctx.beginPath(); ctx.moveTo(-100, y); ctx.bezierCurveTo(300, y + 30, 700, y - 30, W + 100, y + 10); ctx.stroke(); }
    ctx.save(); ctx.translate(540, 900); ctx.rotate(-0.04);
    rr(ctx, -360, -560, 720, 1080, 34, '#a8743f');
    rr(ctx, -320, -480, 640, 960, 10, '#fffdf6', 5);
    rr(ctx, -110, -600, 220, 90, 18, '#b8bcc6', 6);
    txt(ctx, 'TREATMENT PLAN', 0, -380, { size: 54, color: '#1b1726' });
    txt(ctx, 'PATIENT: DALE', -260, -290, { size: 36, color: '#5b5868', align: 'left', weight: 800 });
    txt(ctx, 'DAY 1', 260, -290, { size: 36, color: '#e8393f', align: 'right', weight: 900 });
    line(ctx, [[-260, -240], [260, -240]], 4, '#d8d3c4');
    for (const [i, L, t0] of [[0, 'A', 37.6], [1, 'B', 38.1]]) {
      if (t < t0) continue;
      const p = pop(k(t, t0, t0 + 0.25));
      ctx.save(); ctx.translate(-200, -110 + i * 200); ctx.scale(p, p);
      rr(ctx, -50, -50, 100, 100, 14, '#ffffff', 6);
      txt(ctx, L, 120, 4, { size: 80, color: L === 'A' ? '#e8393f' : '#3aa65a' });
      line(ctx, [[200, 30], [440, 30]], 5, '#d8d3c4');
      ctx.restore();
    }
    txt(ctx, '?', 0, 360, { size: 200, color: '#ffd23f', sw: 14 });
    ctx.restore();
    // pen
    ctx.save(); ctx.translate(930, 1300); ctx.rotate(0.6);
    rr(ctx, -20, -260, 40, 300, 14, '#3a6fb0'); poly(ctx, [[-20, 40], [20, 40], [0, 90]], '#f2d29a'); ctx.restore();
  }],
  // A. Dale goes one whole day without talking to his neighbor.
  [39.64, 43.68, (ctx, t) => {
    PR.spotlights(ctx, t);
    const p = ease.back(k(t, 39.64, 39.95));
    ctx.save(); ctx.translate(540, 960); ctx.scale(p, p); ctx.translate(-540, -960);
    rr(ctx, 80, 300, 920, 1180, 54, '#ffffff', 8);
    ctx.save(); ctx.beginPath(); ctx.roundRect(84, 304, 912, 1172, 50); ctx.clip();
    PR.mintBg(ctx, t);
    bust(ctx, DALE, { ...POSES.idle(t), expr: 'tape' }, t, 540, 840, 400);
    // sweat drops
    for (let i = 0; i < 3; i++) tear(ctx, 540 + (i - 1) * 230, 720 + ((t * 1.5 + i * 0.33) % 1) * 120, 1.3);
    ctx.restore();
    rr(ctx, 80, 300, 920, 1180, 54, null, 8);
    ell(ctx, 170, 380, 70, 70, '#e8393f', 7);
    txt(ctx, 'A', 170, 386, { size: 90, color: '#fff' });
    const left = Math.max(0, 24 * 3600 - (t - 40.2) * 9000);
    const hh = String(Math.floor(left / 3600)).padStart(2, '0'), mm = String(Math.floor((left % 3600) / 60)).padStart(2, '0'), ss = String(Math.floor(left % 60)).padStart(2, '0');
    rr(ctx, 300, 340, 600, 110, 24, '#1b1726', 0);
    txt(ctx, `${hh}:${mm}:${ss}`, 600, 398, { size: 74, color: '#ff4a4a' });
    ctx.restore();
    stamp(ctx, 'NO NEIGHBOR', 540, 1300, t, 41.6, { size: 82, rot: -0.05 });
  }],
  // B. A full glow-up.
  [43.68, 46.16, (ctx, t) => {
    PR.spotlights(ctx, t);
    const p = ease.back(k(t, 43.68, 43.98));
    ctx.save(); ctx.translate(540, 960); ctx.scale(p, p); ctx.translate(-540, -960);
    rr(ctx, 80, 300, 920, 1180, 54, '#ffffff', 8);
    ctx.save(); ctx.beginPath(); ctx.roundRect(84, 304, 912, 1172, 50); ctx.clip();
    PR.mintBg(ctx, t);
    bust(ctx, DALE, { ...POSES.idle(t), expr: t > 44.9 ? 'happy' : 'grin' }, t, 540, 840, 400);
    const r = rng(12);
    for (let i = 0; i < 9; i++) {
      const tw = Math.max(0, Math.sin(t * 5 + i * 1.7));
      sparkle(ctx, 140 + r() * 800, 420 + r() * 900, 20 + tw * 34, '#ffe066', 4);
    }
    ctx.restore();
    rr(ctx, 80, 300, 920, 1180, 54, null, 8);
    ell(ctx, 170, 380, 70, 70, '#3aa65a', 7);
    txt(ctx, 'B', 170, 386, { size: 90, color: '#fff' });
    ctx.restore();
    stamp(ctx, 'FULL GLOW-UP', 540, 1300, t, 44.5, { bg: '#5fd35a', fg: '#1b1726', size: 82, rot: 0.04 });
  }],
  // Comment A or B.
  [46.16, 99, (ctx, t) => {
    PR.spotlights(ctx, t);
    const cardIn = (x, L, label, color, t0, rot) => {
      const p = ease.back(k(t, t0, t0 + 0.3));
      ctx.save(); ctx.translate(x, 900 + Math.sin(t * 3 + x) * 10); ctx.rotate(rot); ctx.scale(p, p);
      rr(ctx, -220, -330, 440, 660, 40, '#ffffff', 8);
      ctx.save(); ctx.beginPath(); ctx.roundRect(-216, -326, 432, 652, 36); ctx.clip();
      ctx.fillStyle = '#dff3ec'; ctx.fillRect(-220, -330, 440, 660);
      bust(ctx, DALE, { ...POSES.idle(t), expr: L === 'A' ? 'tape' : 'happy' }, t, 0, -40, 230);
      ctx.restore();
      rr(ctx, -220, -330, 440, 660, 40, null, 8);
      ell(ctx, -150, -260, 58, 58, color, 7);
      txt(ctx, L, -150, -255, { size: 76, color: '#fff' });
      rr(ctx, -200, 210, 400, 90, 20, color, 6);
      txt(ctx, label, 0, 257, { size: 44, color: '#fff' });
      ctx.restore();
    };
    cardIn(285, 'A', 'NO NEIGHBOR', '#e8393f', 46.16, -0.05);
    cardIn(795, 'B', 'GLOW-UP', '#3aa65a', 46.3, 0.05);
    const p = pop(k(t, 46.2, 46.45));
    const pul = 1 + Math.sin(t * 8) * 0.04;
    ctx.save(); ctx.translate(540, 1420); ctx.scale(p * pul, p * pul);
    rr(ctx, -440, -95, 880, 190, 44, '#ffd23f', 8);
    txt(ctx, 'COMMENT A OR B', 50, 6, { size: 70, color: '#1b1726' });
    // comment bubble icon
    shape(ctx, (c) => { c.ellipse(-350, -4, 48, 40, 0, 0, Math.PI * 2); c.moveTo(-380, 26); c.lineTo(-390, 60); c.lineTo(-356, 34); }, '#ffffff', 6);
    for (const dx of [-370, -350, -330]) ell(ctx, dx, -4, 6, 6, '#1b1726', 0);
    ctx.restore();
  }],
];

export function drawFrame(ctx, t) {
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H);
  const sc = SCENES.find(([a, b]) => t >= a && t < b) || SCENES[SCENES.length - 1];
  ctx.save();
  sc[2](ctx, t);
  ctx.restore();
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  vignette(ctx);
  hud(ctx, t);
  captions(ctx, t);
}
