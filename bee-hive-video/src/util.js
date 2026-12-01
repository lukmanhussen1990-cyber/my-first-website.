import * as THREE from 'three';

export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, u) => a + (b - a) * u;
export const smooth = (u) => u * u * (3 - 2 * u);
export const easeOut = (u) => 1 - Math.pow(1 - u, 3);
export const easeIn = (u) => u * u * u;
export const easeInOut = (u) => (u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2);
export const easeOutBack = (u) => { const c1 = 1.9, c3 = c1 + 1; return 1 + c3 * Math.pow(u - 1, 3) + c1 * Math.pow(u - 1, 2); };
export const prog = (t, a, b) => clamp((t - a) / (b - a));
/** 0→1 fade in at a, 1→0 fade out at b */
export const win = (t, a, b, fin = 0.3, fout = 0.3) => Math.min(prog(t, a, a + fin), 1 - prog(t, b - fout, b));
export const INK = '#1b130c';

export function rng(seed) {
  return function () {
    seed |= 0; seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
export const ellipse = (c, x, y, rx, ry, rot = 0) => { c.beginPath(); c.ellipse(x, y, Math.max(0.1, rx), Math.max(0.1, ry), rot, 0, Math.PI * 2); };

export function canvasTex(w, h, draw, repeat) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  if (repeat) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(repeat[0], repeat[1]); }
  return t;
}

/** Top-down cartoon bee, head pointing +x. s = body length in px. */
export function drawBee(c, x, y, ang, s, t, o = {}) {
  const q = o.queen, young = o.young;
  c.save(); c.translate(x, y); c.rotate(ang); c.globalAlpha = o.alpha ?? 1;
  const lw = Math.max(1.4, s * 0.034);
  c.lineCap = 'round'; c.lineJoin = 'round'; c.strokeStyle = INK;
  // legs
  const walk = o.walk ? Math.sin(t * 17 + (o.phase || 0)) : 0;
  c.lineWidth = lw;
  for (let i = 0; i < 3; i++) for (const sd of [-1, 1]) {
    const ax = (0.07 - i * 0.075) * s, sw = walk * 0.05 * s * (i === 1 ? -1 : 1) * sd;
    c.beginPath(); c.moveTo(ax, 0);
    c.lineTo(ax + 0.08 * (1 - i) * s + sw, sd * 0.19 * s);
    c.lineTo(ax + 0.15 * (1 - i) * s + sw, sd * 0.26 * s);
    c.stroke();
  }
  // abdomen
  const ax0 = q ? -0.3 * s : -0.22 * s, arx = (q ? 0.34 : 0.24) * s, ary = (q ? 0.14 : 0.16) * s;
  c.save();
  ellipse(c, ax0, 0, arx, ary);
  c.fillStyle = q ? '#e8a23a' : young ? '#efd79a' : '#f7c843'; c.fill();
  c.clip();
  c.fillStyle = young ? '#7a6648' : '#2b1d10';
  const nStripes = q ? 3 : 3;
  for (let k = 0; k < nStripes; k++) {
    const sx = ax0 + arx * (0.45 - k * 0.42);
    c.fillRect(sx - 0.035 * s, -s, (q ? 0.05 : 0.065) * s, 2 * s);
  }
  c.fillStyle = 'rgba(255,255,255,0.28)'; ellipse(c, ax0 + arx * 0.1, -ary * 0.45, arx * 0.55, ary * 0.25); c.fill();
  c.restore();
  ellipse(c, ax0, 0, arx, ary); c.lineWidth = lw * 1.25; c.stroke();
  // thorax (fuzzy)
  ellipse(c, 0.05 * s, 0, 0.12 * s, 0.115 * s);
  c.fillStyle = young ? '#c9b07a' : '#c88a2c'; c.fill(); c.lineWidth = lw * 1.15; c.stroke();
  c.fillStyle = 'rgba(255,230,170,0.45)'; ellipse(c, 0.03 * s, -0.04 * s, 0.06 * s, 0.035 * s); c.fill();
  // head
  ellipse(c, 0.22 * s, 0, 0.085 * s, 0.09 * s); c.fillStyle = '#2b1d10'; c.fill(); c.stroke();
  c.fillStyle = '#6b5236';
  for (const sd of [-1, 1]) { ellipse(c, 0.225 * s, sd * 0.055 * s, 0.045 * s, 0.025 * s); c.fill(); }
  // antennae
  c.lineWidth = lw * 0.9;
  for (const sd of [-1, 1]) { c.beginPath(); c.moveTo(0.28 * s, sd * 0.03 * s); c.quadraticCurveTo(0.37 * s, sd * 0.05 * s, 0.41 * s, sd * 0.13 * s); c.stroke(); }
  // wings
  const fan = o.fan, spread = o.spread ?? 0.5;
  const wingSets = fan ? [0.15, 0.55, 0.95] : [spread];
  for (const sp of wingSets) {
    for (const sd of [-1, 1]) {
      c.save(); c.translate(0.02 * s, sd * 0.06 * s); c.rotate(Math.PI + sd * -sp);
      const fa = fan ? 0.28 : 0.42;
      c.fillStyle = `rgba(232,244,255,${fa})`; ellipse(c, 0.2 * s, 0, (q ? 0.18 : 0.21) * s, 0.07 * s); c.fill();
      c.lineWidth = lw * 0.8; c.strokeStyle = fan ? 'rgba(27,19,12,0.45)' : INK; c.stroke();
      c.fillStyle = `rgba(232,244,255,${fa * 0.8})`; ellipse(c, 0.14 * s, sd * 0.05 * s, 0.13 * s, 0.05 * s); c.fill(); c.stroke();
      c.restore();
    }
  }
  c.restore();
}
