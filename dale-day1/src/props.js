// Backgrounds and props, all drawn with canvas paths.
import { OL, shape, ell, rr, poly, limb, line, heart, sparkle, txt } from './draw.js';
import { rng, lerp } from './util.js';

export const W = 1080, H = 1920;

function mixColor(a, b, u) {
  const pa = a.match(/\w\w/g).map((h) => parseInt(h, 16)), pb = b.match(/\w\w/g).map((h) => parseInt(h, 16));
  return '#' + pa.map((v, i) => Math.round(lerp(v, pb[i], u)).toString(16).padStart(2, '0')).join('');
}

// ---------------- Dale's bedroom ----------------
export function bedroom(ctx, t) {
  ctx.fillStyle = '#2c3160'; ctx.fillRect(-200, -200, W + 400, 1560);
  ctx.fillStyle = '#343b74';
  for (let x = -200; x < W + 200; x += 64) ctx.fillRect(x, -200, 30, 1560);
  // window (night)
  rr(ctx, 80, 300, 340, 380, 12, '#efe9dd');
  const g = ctx.createLinearGradient(0, 320, 0, 660); g.addColorStop(0, '#0f153a'); g.addColorStop(1, '#2b3672');
  rr(ctx, 102, 322, 296, 336, 6, g, 5);
  shape(ctx, (c) => { c.arc(320, 410, 38, 0, Math.PI * 2); }, '#fff3c4', 0);
  shape(ctx, (c) => { c.arc(338, 398, 34, 0, Math.PI * 2); }, '#18205a', 0);
  const r = rng(5);
  for (let i = 0; i < 14; i++) ell(ctx, 115 + r() * 270, 335 + r() * 300, 3, 3, '#ffffff', 0);
  line(ctx, [[250, 322], [250, 658]], 10, '#efe9dd');
  line(ctx, [[102, 490], [398, 490]], 10, '#efe9dd');
  // obsession corkboard: photos of the house next door + red string
  rr(ctx, 540, 290, 470, 440, 14, '#c58e55');
  rr(ctx, 556, 306, 438, 408, 8, '#d9a46b', 0);
  const pins = [];
  const photos = [[600, 340, -0.12], [760, 330, 0.1], [900, 360, -0.06], [610, 520, 0.08], [770, 500, -0.1], [905, 545, 0.12]];
  photos.forEach(([x, y, a], i) => {
    ctx.save(); ctx.translate(x + 45, y + 55); ctx.rotate(a);
    rr(ctx, -50, -60, 100, 120, 4, '#fbfaf3', 4);
    ctx.fillStyle = i % 3 === 1 ? '#ffd9e4' : '#bfe3ff'; ctx.fillRect(-40, -50, 80, 78);
    if (i % 3 === 1) heart(ctx, 0, -12, 18, '#ff3d6e', 3);
    else {
      poly(ctx, [[-26, -6], [0, -32], [26, -6]], '#7a3b2e', 3);
      rr(ctx, -20, -6, 40, 30, 2, '#f2c75c', 3);
    }
    ctx.restore();
    pins.push([x + 45, y + 2]);
  });
  line(ctx, [pins[0], pins[1], pins[2], pins[5], pins[4], pins[3], pins[0]], 4, '#d4202c');
  line(ctx, [pins[1], pins[4]], 4, '#d4202c');
  for (const p of pins) ell(ctx, p[0], p[1], 10, 10, '#e23a3a', 3);
  // floor
  ctx.fillStyle = '#5b3d2c'; ctx.fillRect(-200, 1340, W + 400, 800);
  ctx.strokeStyle = 'rgba(0,0,0,0.18)'; ctx.lineWidth = 4;
  for (let y = 1400; y < H + 200; y += 90) { ctx.beginPath(); ctx.moveTo(-200, y); ctx.lineTo(W + 200, y); ctx.stroke(); }
  ctx.fillStyle = '#1f2448'; ctx.fillRect(-200, 1322, W + 400, 24);
  // bed
  rr(ctx, -80, 1150, 360, 90, 20, '#e9e4f2');
  rr(ctx, -80, 1210, 380, 230, 26, '#7a5cc4');
  rr(ctx, 120, 1110, 140, 70, 30, '#f7f5ff');
  // desk + monitor
  rr(ctx, 770, 1140, 330, 34, 6, '#8a5a3a');
  line(ctx, [[800, 1174], [800, 1340]], 16, '#6b4329');
  line(ctx, [[1060, 1174], [1060, 1340]], 16, '#6b4329');
  rr(ctx, 810, 960, 240, 160, 12, '#1d1b2a');
  rr(ctx, 826, 976, 208, 128, 6, '#ff9cc2', 0);
  heart(ctx, 930, 1040, 30, '#ff3d6e', 4);
  rr(ctx, 905, 1120, 50, 22, 4, '#1d1b2a');
}

// ---------------- street: two houses side by side ----------------
export function house(ctx, x, base, w, h, body, roof, door) {
  const roofH = 170;
  poly(ctx, [[x - 30, base - h], [x + w / 2, base - h - roofH], [x + w + 30, base - h]], roof);
  rr(ctx, x, base - h, w, h, 0, body);
  ctx.fillStyle = 'rgba(0,0,0,0.07)';
  for (let y = base - h + 30; y < base; y += 30) ctx.fillRect(x + 4, y, w - 8, 4);
  // windows
  for (const wx of [x + 50, x + w - 150]) {
    rr(ctx, wx, base - h + 60, 100, 110, 6, '#f7f3ea');
    rr(ctx, wx + 10, base - h + 70, 80, 90, 4, '#9fd2f2', 4);
    line(ctx, [[wx + 50, base - h + 70], [wx + 50, base - h + 160]], 6, '#f7f3ea');
  }
  rr(ctx, x + w / 2 - 55, base - 190, 110, 190, 8, door);
  ell(ctx, x + w / 2 + 30, base - 95, 8, 8, '#e8c25a', 3);
  rr(ctx, x + w / 2 - 75, base - 12, 150, 16, 4, '#c9c4b8', 4);
}

export function street(ctx, t, u = 1) {
  const g = ctx.createLinearGradient(0, 0, 0, 1180);
  g.addColorStop(0, mixColor('#ff8f5a', '#6fc0ff', u));
  g.addColorStop(1, mixColor('#ffd59a', '#d9f0ff', u));
  ctx.fillStyle = g; ctx.fillRect(-400, -400, W + 800, 1600);
  // sun
  const sy = lerp(1000, 330, u);
  ell(ctx, 540, sy, 110, 110, 'rgba(255,230,120,0.35)', 0);
  ell(ctx, 540, sy, 80, 80, '#ffd84a', 0);
  // clouds
  for (const [cx, cy, s] of [[180 + t * 6, 260, 1], [820 - t * 4, 180, 0.8], [600 + t * 5, 420, 0.6]]) {
    for (const [dx, dy, r] of [[0, 0, 60], [55, -20, 50], [105, 0, 55], [50, 18, 55]]) ell(ctx, cx + dx * s, cy + dy * s, r * s, r * 0.8 * s, '#ffffff', 0);
  }
  // back trees
  for (const [tx, s] of [[-30, 1.1], [520, 0.9], [1080, 1.2]]) {
    limb(ctx, [[tx, 1180], [tx, 1000 * 1 + 40]], 26 * s, '#7a5232', 5);
    ell(ctx, tx, 920, 110 * s, 120 * s, '#3d9a3f');
  }
  house(ctx, 30, 1180, 470, 430, '#5c8fcc', '#2e3456', '#2a3d6a');
  house(ctx, 580, 1180, 470, 430, '#f2c75c', '#7a3b2e', '#8a3b2e');
  // lawn
  ctx.fillStyle = '#5cbf4a'; ctx.fillRect(-400, 1180, W + 800, 230);
  // driveways
  poly(ctx, [[175, 1180], [325, 1180], [365, 1405], [135, 1405]], '#bdb8b0', 5);
  poly(ctx, [[755, 1180], [905, 1180], [945, 1405], [715, 1405]], '#bdb8b0', 5);
  // little picket fence between the yards
  for (let x = 515; x <= 565; x += 25) { rr(ctx, x - 8, 1120, 16, 90, 4, '#fbfbf6', 4); }
  line(ctx, [[505, 1150], [575, 1150]], 8, '#fbfbf6');
  // sidewalk + road
  ctx.fillStyle = '#d8d4cc'; ctx.fillRect(-400, 1405, W + 800, 70);
  ctx.fillStyle = 'rgba(0,0,0,0.12)';
  for (let x = -400; x < W + 400; x += 120) ctx.fillRect(x, 1405, 5, 70);
  ctx.fillStyle = '#9e9a93'; ctx.fillRect(-400, 1475, W + 800, 14);
  ctx.fillStyle = '#4a4d55'; ctx.fillRect(-400, 1489, W + 800, 1000);
  ctx.fillStyle = '#f2c94c';
  for (let x = -400; x < W + 400; x += 160) ctx.fillRect(x, 1745, 90, 14);
}

export function car(ctx, x, y, s, color, { flip = false, driver = null } = {}) {
  ctx.save(); ctx.translate(x, y); ctx.scale(flip ? -s : s, s);
  shape(ctx, (c) => { c.moveTo(-125, -95); c.lineTo(-80, -175); c.lineTo(85, -175); c.lineTo(145, -95); c.closePath(); }, color);
  rr(ctx, -210, -100, 420, 92, 34, color);
  shape(ctx, (c) => { c.moveTo(-105, -100); c.lineTo(-72, -158); c.lineTo(-5, -158); c.lineTo(-5, -100); c.closePath(); }, '#bfe6ff', 5);
  shape(ctx, (c) => { c.moveTo(10, -100); c.lineTo(10, -158); c.lineTo(78, -158); c.lineTo(120, -100); c.closePath(); }, '#bfe6ff', 5);
  if (driver) driver(ctx);
  rr(ctx, 180, -80, 30, 22, 8, '#ffe58a', 4);
  rr(ctx, -212, -82, 22, 22, 6, '#ff4d4d', 4);
  line(ctx, [[-20, -60], [20, -60]], 6, OL);
  for (const wx of [-120, 120]) { ell(ctx, wx, -6, 44, 44, '#22232a'); ell(ctx, wx, -6, 18, 18, '#c9ccd4', 4); }
  ctx.restore();
}

/** Tiny Dale head for car windows / icons. */
export function daleHeadSmall(ctx, x, y, r) {
  ell(ctx, x, y, r, r * 1.15, '#7d4a32', 4);
  shape(ctx, (c) => { c.ellipse(x, y, r * 1.03, r * 1.18, 0, Math.PI * 1.08, Math.PI * 1.92); c.quadraticCurveTo(x, y - r * 0.85, x - r * 0.95, y - r * 0.35); c.closePath(); }, '#191411', 4);
  ell(ctx, x - r * 0.35, y, r * 0.16, r * 0.12, '#fff', 0);
  ell(ctx, x + r * 0.35, y, r * 0.16, r * 0.12, '#fff', 0);
  shape(ctx, (c) => { c.moveTo(x - r * 0.4, y + r * 0.4); c.quadraticCurveTo(x, y + r * 0.7, x + r * 0.4, y + r * 0.4); }, '#fbfaf5', 3);
}

export function trashCan(ctx, x, y, s, body = '#3d8b4f', lid = '#2f6f3e') {
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
  poly(ctx, [[-70, -230], [70, -230], [58, 0], [-58, 0]], body);
  rr(ctx, -82, -262, 164, 36, 10, lid);
  rr(ctx, -20, -280, 40, 20, 6, lid, 4);
  ell(ctx, -40, 4, 18, 18, '#22232a', 4);
  ell(ctx, 40, 4, 18, 18, '#22232a', 4);
  for (let i = 0; i < 3; i++) line(ctx, [[-30 + i * 30, -190], [-26 + i * 26, -40]], 5, 'rgba(0,0,0,0.18)');
  ctx.restore();
}

export function cake(ctx, x, y, s) {
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
  ell(ctx, 0, 6, 120, 22, '#f7f7f7');
  rr(ctx, -95, -70, 190, 72, 14, '#fff1d6');
  rr(ctx, -80, -130, 160, 62, 14, '#ff9cc2');
  shape(ctx, (c) => { c.moveTo(-80, -112); for (let i = 0; i <= 8; i++) c.quadraticCurveTo(-80 + i * 20 - 10, -90 + (i % 2) * 14, -80 + i * 20, -110); c.lineTo(80, -130); c.lineTo(-80, -130); c.closePath(); }, '#ffffff', 4);
  for (const cx of [-30, 30]) { rr(ctx, cx - 7, -180, 14, 52, 4, '#ff4d4d', 4); ell(ctx, cx, -192, 9, 14, '#ffcf3a', 3); }
  heart(ctx, 0, -42, 18, '#ff3d6e', 3);
  ctx.restore();
}

export function binoculars(ctx, x, y, s) {
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
  for (const dx of [-46, 46]) { rr(ctx, dx - 34, -40, 68, 90, 18, '#25262d'); ell(ctx, dx, 50, 30, 12, '#8fd3ff', 4); }
  rr(ctx, -14, -20, 28, 30, 6, '#3a3b44', 4);
  ctx.restore();
}

export function mug(ctx, x, y, s) {
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
  shape(ctx, (c) => { c.arc(34, 0, 18, -Math.PI / 2, Math.PI / 2); }, null, 9);
  rr(ctx, -30, -34, 60, 70, 10, '#ffffff');
  for (let i = 0; i < 2; i++) line(ctx, [[-10 + i * 18, -50], [-4 + i * 18, -70], [-10 + i * 18, -90]], 5, 'rgba(255,255,255,0.8)');
  ctx.restore();
}

// ---------------- neighbour's front door (porch) ----------------
export function porch(ctx) {
  ctx.fillStyle = '#f2c75c'; ctx.fillRect(-200, -200, W + 400, 1500);
  ctx.fillStyle = 'rgba(0,0,0,0.08)';
  for (let y = 0; y < 1300; y += 46) ctx.fillRect(-200, y, W + 400, 6);
  rr(ctx, 350, 560, 380, 760, 6, '#fbfbf6');
  rr(ctx, 385, 600, 310, 720, 6, '#8a3b2e');
  rr(ctx, 420, 650, 240, 260, 8, '#7a3226', 5);
  rr(ctx, 420, 950, 240, 320, 8, '#7a3226', 5);
  ell(ctx, 650, 960, 14, 14, '#e8c25a', 4);
  ell(ctx, 540, 720, 12, 12, '#1d1b2a', 4);
  // lamp
  rr(ctx, 790, 760, 60, 90, 14, '#ffe89a');
  rr(ctx, 780, 740, 80, 24, 6, '#2b2c33');
  // porch floor
  ctx.fillStyle = '#9a6a48'; ctx.fillRect(-200, 1300, W + 400, 800);
  ctx.strokeStyle = 'rgba(0,0,0,0.2)'; ctx.lineWidth = 4;
  for (let y = 1360; y < H + 200; y += 70) { ctx.beginPath(); ctx.moveTo(-200, y); ctx.lineTo(W + 200, y); ctx.stroke(); }
  rr(ctx, 380, 1320, 320, 80, 10, '#c9a46a');
  txt(ctx, 'WELCOME', 540, 1361, { size: 34, color: '#7a5a2e' });
  // plant pots
  for (const px of [230, 860]) {
    poly(ctx, [[px - 50, 1150], [px + 50, 1150], [px + 38, 1290], [px - 38, 1290]], '#c2643c');
    for (const [dx, dy, a] of [[-30, 1100, -0.5], [0, 1080, 0], [30, 1100, 0.5]]) ell(ctx, px + dx, dy, 26, 60, '#3e9b4a', 5, a);
  }
}

// ---------------- curb with trash cans ----------------
export function curb(ctx) {
  ctx.fillStyle = '#5c8fcc'; ctx.fillRect(-200, -200, 740, 1150);
  ctx.fillStyle = '#f2c75c'; ctx.fillRect(540, -200, 740, 1150);
  ctx.fillStyle = 'rgba(0,0,0,0.07)';
  for (let y = 0; y < 950; y += 36) ctx.fillRect(-200, y, W + 400, 5);
  for (const wx of [120, 680]) { rr(ctx, wx, 380, 280, 300, 8, '#f7f3ea'); rr(ctx, wx + 18, 398, 244, 264, 6, '#9fd2f2', 5); line(ctx, [[wx + 140, 398], [wx + 140, 662]], 8, '#f7f3ea'); }
  ctx.fillStyle = '#5cbf4a'; ctx.fillRect(-200, 950, W + 400, 360);
  for (let x = 500; x <= 580; x += 40) rr(ctx, x - 10, 830, 20, 150, 5, '#fbfbf6', 4);
  line(ctx, [[480, 880], [600, 880]], 10, '#fbfbf6');
  ctx.fillStyle = '#d8d4cc'; ctx.fillRect(-200, 1310, W + 400, 210);
  ctx.fillStyle = 'rgba(0,0,0,0.12)';
  for (let x = -200; x < W + 200; x += 180) ctx.fillRect(x, 1310, 6, 210);
  ctx.fillStyle = '#9e9a93'; ctx.fillRect(-200, 1520, W + 400, 22);
  ctx.fillStyle = '#4a4d55'; ctx.fillRect(-200, 1542, W + 400, 600);
}

// ---------------- mint close-up background with lamp ----------------
export function mintBg(ctx, t) {
  ctx.fillStyle = '#dff3ec'; ctx.fillRect(-300, -300, W + 600, H + 600);
  ctx.fillStyle = '#d2ebe2';
  for (let x = -300; x < W + 300; x += 120) ctx.fillRect(x, -300, 60, H + 600);
  // big round lamp, top right (therapist office lamp)
  ctx.save(); ctx.translate(980, 120); ctx.rotate(0.6);
  shape(ctx, (c) => { c.ellipse(0, 0, 200, 120, 0, 0, Math.PI); c.closePath(); }, '#fff6cf');
  shape(ctx, (c) => { c.ellipse(0, 0, 200, 40, 0, 0, Math.PI * 2); }, '#fffbe6', 5);
  ctx.restore();
}

// ---------------- therapist office ----------------
export function office(ctx, t) {
  ctx.fillStyle = '#d6efe5'; ctx.fillRect(-300, -300, W + 600, 1600);
  ctx.fillStyle = '#c3e3d6'; ctx.fillRect(-300, 950, W + 600, 330);
  line(ctx, [[-300, 950], [W + 300, 950]], 8, '#a9d1c1');
  ctx.fillStyle = '#c4ab8a'; ctx.fillRect(-300, 1280, W + 600, 900);
  ctx.strokeStyle = 'rgba(0,0,0,0.12)'; ctx.lineWidth = 4;
  for (let y = 1340; y < H + 200; y += 80) { ctx.beginPath(); ctx.moveTo(-300, y); ctx.lineTo(W + 300, y); ctx.stroke(); }
  // rug
  ell(ctx, 520, 1520, 470, 120, '#e3b7a0');
  ell(ctx, 520, 1520, 400, 90, '#eccbb8', 0);
  // plant
  poly(ctx, [[40, 1150], [150, 1150], [135, 1290], [55, 1290]], '#c2643c');
  for (const [dx, dy, a] of [[-40, 1060, -0.6], [0, 1020, 0], [40, 1060, 0.6], [-20, 1100, -0.3], [25, 1100, 0.3]]) ell(ctx, 95 + dx, dy, 30, 80, '#3e9b4a', 5, a);
  // floor lamp
  line(ctx, [[1000, 1290], [1000, 760]], 14, '#2b2c33');
  poly(ctx, [[935, 760], [1065, 760], [1030, 660], [970, 660]], '#fff3c4');
  ell(ctx, 1000, 1290, 60, 14, '#2b2c33', 4);
}

export function couch(ctx) {
  rr(ctx, 40, 1010, 640, 200, 40, '#7d5bc7');
  rr(ctx, 40, 1150, 640, 150, 30, '#6a49b3');
  rr(ctx, 10, 1060, 90, 230, 40, '#6a49b3');
  rr(ctx, 620, 1060, 90, 230, 40, '#6a49b3');
  for (const x of [80, 640]) line(ctx, [[x, 1300], [x, 1330]], 18, '#3b2a6a');
}

export function armchair(ctx) {
  rr(ctx, 730, 930, 300, 260, 50, '#e07b5a');
  rr(ctx, 720, 1120, 320, 170, 40, '#c9654a');
  rr(ctx, 700, 1060, 70, 200, 30, '#c9654a');
  rr(ctx, 990, 1060, 70, 200, 30, '#c9654a');
  for (const x of [760, 1000]) line(ctx, [[x, 1290], [x, 1325]], 18, '#5a2e22');
  // clipboard on the seat
  ctx.save(); ctx.translate(880, 1100); ctx.rotate(-0.15);
  rr(ctx, -70, -90, 140, 180, 10, '#a8743f');
  rr(ctx, -56, -70, 112, 150, 6, '#fffdf6', 4);
  rr(ctx, -26, -100, 52, 26, 6, '#b8bcc6', 4);
  for (let i = 0; i < 4; i++) line(ctx, [[-40, -40 + i * 28], [40, -40 + i * 28]], 5, '#c9c4b8');
  ctx.restore();
}

export function diploma(ctx, x, y, s) {
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
  rr(ctx, -190, -130, 380, 260, 10, '#c99a3c');
  rr(ctx, -165, -105, 330, 210, 6, '#fffdf2', 5);
  txt(ctx, 'DIPLOMA', 0, -60, { size: 30, color: '#8a6a2a', weight: 800, spacing: 4 });
  txt(ctx, 'DR. YOU', 0, -5, { size: 56, color: '#1b1726' });
  line(ctx, [[-110, 45], [40, 45]], 5, '#c9c4b8');
  ell(ctx, 110, 55, 30, 30, '#e8393f', 4);
  ctx.restore();
}

// ---------------- comments ----------------
export function commentCard(ctx, x, y, w, user, text, likes, avatar) {
  rr(ctx, x + 6, y + 10, w, 150, 36, 'rgba(0,0,0,0.25)', 0);
  rr(ctx, x, y, w, 150, 36, '#ffffff', 5);
  ell(ctx, x + 75, y + 75, 42, 42, avatar, 4);
  ell(ctx, x + 75, y + 64, 16, 16, 'rgba(255,255,255,0.85)', 0);
  shape(ctx, (c) => { c.ellipse(x + 75, y + 104, 26, 18, 0, Math.PI, 0); }, 'rgba(255,255,255,0.85)', 0);
  txt(ctx, user, x + 140, y + 50, { size: 30, color: '#8b8798', align: 'left', weight: 700 });
  txt(ctx, text, x + 140, y + 98, { size: 42, color: '#1b1726', align: 'left', weight: 800 });
  heart(ctx, x + w - 60, y + 60, 18, '#ff3d6e', 0);
  txt(ctx, likes, x + w - 60, y + 108, { size: 26, color: '#8b8798', weight: 700 });
}

export function brainIcon(ctx, x, y, s) {
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
  shape(ctx, (c) => {
    c.moveTo(-60, 30);
    c.bezierCurveTo(-110, 30, -110, -40, -70, -50);
    c.bezierCurveTo(-70, -95, -10, -100, 0, -70);
    c.bezierCurveTo(10, -100, 70, -95, 70, -50);
    c.bezierCurveTo(110, -40, 110, 30, 60, 30);
    c.closePath();
  }, '#ff9cc2');
  line(ctx, [[0, -70], [0, 25]], 5, OL);
  line(ctx, [[-60, -10], [-30, -20], [-40, 10]], 5, OL);
  line(ctx, [[60, -10], [30, -20], [40, 10]], 5, OL);
  ctx.restore();
}

export function spotlights(ctx, t) {
  const g = ctx.createLinearGradient(0, 0, 0, H);
  g.addColorStop(0, '#2b1f57'); g.addColorStop(1, '#170f33');
  ctx.fillStyle = g; ctx.fillRect(-300, -300, W + 600, H + 600);
  for (const [x, a] of [[160, 0.25], [540, 0], [920, -0.25]]) {
    ctx.save(); ctx.translate(x, -60); ctx.rotate(a + Math.sin(t * 1.5 + x) * 0.08);
    const lg = ctx.createLinearGradient(0, 0, 0, 1600);
    lg.addColorStop(0, 'rgba(255,240,200,0.30)'); lg.addColorStop(1, 'rgba(255,240,200,0)');
    ctx.fillStyle = lg;
    ctx.beginPath(); ctx.moveTo(-40, 0); ctx.lineTo(40, 0); ctx.lineTo(260, 1600); ctx.lineTo(-260, 1600); ctx.closePath(); ctx.fill();
    ctx.restore();
  }
  const r = rng(3);
  for (let i = 0; i < 30; i++) {
    const tw = 0.5 + 0.5 * Math.sin(t * 3 + i);
    ell(ctx, r() * W, r() * H * 0.7, 3 + tw * 2, 3 + tw * 2, `rgba(255,255,255,${0.3 + tw * 0.5})`, 0);
  }
}

export { sparkle, heart };
