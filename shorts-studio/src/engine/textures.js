// Procedural canvas textures: signs, floors, labels, screens. No image files needed.
import * as THREE from 'three';
import { rng } from './util.js';

export const FONT = 'Montserrat, "Arial Black", Arial, sans-serif';

export function canvasTex(w, h, draw, o = {}) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  const g = c.getContext('2d');
  draw(g, w, h);
  const t = new THREE.CanvasTexture(c);
  if (o.srgb !== false) t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  if (o.repeat) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(o.repeat[0], o.repeat[1]); }
  t.userData.canvas = c; t.userData.ctx = g;
  return t;
}

export function fitFont(g, text, maxW, size, weight = 900) {
  let s = size;
  g.font = `${weight} ${s}px ${FONT}`;
  while (g.measureText(text).width > maxW && s > 6) { s -= 1; g.font = `${weight} ${s}px ${FONT}`; }
  return s;
}

// Big readable sign: one or more lines of text on a colored panel.
export function signTex(lines, o = {}) {
  const { w = 1024, h = 256, bg = '#ffffff', fg = '#151515', weight = 900, pad = 0.1, border = null, stripe = null } = o;
  const arr = Array.isArray(lines) ? lines : [lines];
  return canvasTex(w, h, (g) => {
    g.fillStyle = bg; g.fillRect(0, 0, w, h);
    if (stripe) { g.fillStyle = stripe; g.fillRect(0, h * 0.82, w, h * 0.18); }
    if (border) { g.strokeStyle = border; g.lineWidth = h * 0.07; g.strokeRect(g.lineWidth / 2, g.lineWidth / 2, w - g.lineWidth, h - g.lineWidth); }
    const lh = (h * (1 - 2 * pad)) / arr.length;
    g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = fg;
    arr.forEach((ln, i) => {
      fitFont(g, ln, w * (1 - 2 * pad), lh * 0.78, weight);
      g.fillText(ln, w / 2, h * pad + lh * (i + 0.53));
    });
  });
}

// Large floor tiles with subtle grout + per-tile tint variation.
export function tileTex(o = {}) {
  const { n = 4, base = [236, 236, 232], grout = 'rgba(120,120,120,0.55)', vary = 6, seed = 3, checker = null } = o;
  const r = rng(seed);
  return canvasTex(512, 512, (g, w, h) => {
    const s = w / n;
    for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
      const v = (r() - 0.5) * vary;
      let c = base;
      if (checker && (i + j) % 2) c = checker;
      g.fillStyle = `rgb(${c[0] + v},${c[1] + v},${c[2] + v})`;
      g.fillRect(i * s, j * s, s, s);
    }
    g.strokeStyle = grout; g.lineWidth = 3;
    for (let i = 0; i <= n; i++) { g.beginPath(); g.moveTo(i * s, 0); g.lineTo(i * s, h); g.stroke(); g.beginPath(); g.moveTo(0, i * s); g.lineTo(w, i * s); g.stroke(); }
  }, { repeat: o.repeat || [1, 1] });
}

export function noiseTex(o = {}) {
  const { base = [70, 70, 74], amp = 18, seed = 7, size = 256, specks = 0 } = o;
  const r = rng(seed);
  return canvasTex(size, size, (g, w, h) => {
    const img = g.createImageData(w, h);
    for (let i = 0; i < w * h; i++) {
      const v = (r() - 0.5) * amp;
      img.data[i * 4] = base[0] + v; img.data[i * 4 + 1] = base[1] + v; img.data[i * 4 + 2] = base[2] + v; img.data[i * 4 + 3] = 255;
    }
    g.putImageData(img, 0, 0);
    for (let i = 0; i < specks; i++) { g.fillStyle = `rgba(255,255,255,${0.05 + r() * 0.1})`; g.fillRect(r() * w, r() * h, 2, 2); }
  }, { repeat: o.repeat || [1, 1] });
}

// Wire-mesh grid for shopping cart baskets (alpha-tested).
export function wireTex() {
  return canvasTex(256, 256, (g, w) => {
    g.clearRect(0, 0, w, w);
    g.strokeStyle = '#ffffff'; g.lineWidth = 5;
    const n = 8, s = w / n;
    for (let i = 0; i <= n; i++) {
      g.beginPath(); g.moveTo(i * s, 0); g.lineTo(i * s, w); g.stroke();
      g.beginPath(); g.moveTo(0, i * s); g.lineTo(w, i * s); g.stroke();
    }
  }, { repeat: [1, 1] });
}

// Product packaging label: tinted by instance color (white = full tint), with a dark band + logo blob.
export function labelTex() {
  return canvasTex(128, 128, (g, w, h) => {
    g.fillStyle = '#ffffff'; g.fillRect(0, 0, w, h);
    g.fillStyle = 'rgba(0,0,0,0.25)'; g.fillRect(0, 0, w, h * 0.14);
    g.fillStyle = 'rgba(255,255,255,1)'; g.fillRect(w * 0.12, h * 0.3, w * 0.76, h * 0.34);
    g.fillStyle = 'rgba(0,0,0,0.55)'; g.fillRect(w * 0.2, h * 0.38, w * 0.6, h * 0.08); g.fillRect(w * 0.28, h * 0.5, w * 0.44, h * 0.05);
    g.fillStyle = 'rgba(0,0,0,0.18)'; g.fillRect(0, h * 0.86, w, h * 0.14);
  });
}

export function stripeTex(colors, o = {}) {
  const { vertical = true, n = colors.length } = o;
  return canvasTex(256, 256, (g, w, h) => {
    for (let i = 0; i < n; i++) {
      g.fillStyle = colors[i % colors.length];
      if (vertical) g.fillRect((i * w) / n, 0, w / n + 1, h); else g.fillRect(0, (i * h) / n, w, h / n + 1);
    }
  }, { repeat: o.repeat || [1, 1] });
}

// A screen whose text can change per frame (register display etc.).
export function screenTex(o = {}) {
  const { w = 512, h = 256, bg = '#0d2a1c', fg = '#5dff9a' } = o;
  const tex = canvasTex(w, h, () => {});
  let last = null;
  tex.userData.set = (lines, colors = {}) => {
    const key = JSON.stringify([lines, colors]);
    if (key === last) return;
    last = key;
    const g = tex.userData.ctx;
    g.fillStyle = colors.bg || bg; g.fillRect(0, 0, w, h);
    const arr = Array.isArray(lines) ? lines : [lines];
    g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = colors.fg || fg;
    const lh = (h * 0.84) / arr.length;
    arr.forEach((ln, i) => { fitFont(g, ln, w * 0.9, lh * 0.72, 800); g.fillText(ln, w / 2, h * 0.08 + lh * (i + 0.55)); });
    tex.needsUpdate = true;
  };
  tex.userData.set(o.text || '');
  return tex;
}
