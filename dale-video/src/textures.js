// Procedural canvas textures. No image files: everything is painted in code.
import * as THREE from 'three';
import { rng } from './util.js';

function canvas(w, h) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  return [c, c.getContext('2d')];
}

function tex(c, repeat = true) {
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  if (repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.anisotropy = 4;
  return t;
}

const hsl = (h, s, l, a = 1) => `hsla(${h},${s}%,${l}%,${a})`;

export function grassTexture() {
  const [c, g] = canvas(512, 512);
  const r = rng(11);
  g.fillStyle = '#5aae3c';
  g.fillRect(0, 0, 512, 512);
  // soft patches
  for (let i = 0; i < 70; i++) {
    g.fillStyle = hsl(100 + r() * 14, 62, 40 + r() * 14, 0.18);
    g.beginPath();
    g.ellipse(r() * 512, r() * 512, 20 + r() * 60, 14 + r() * 40, r() * 3, 0, 7);
    g.fill();
  }
  // blades / specks
  for (let i = 0; i < 9000; i++) {
    const x = r() * 512, y = r() * 512;
    g.strokeStyle = hsl(92 + r() * 22, 45 + r() * 20, 28 + r() * 28, 0.6);
    g.lineWidth = 1 + r() * 1.2;
    g.beginPath();
    g.moveTo(x, y);
    g.lineTo(x + (r() - 0.5) * 3, y - 2 - r() * 4);
    g.stroke();
  }
  return tex(c);
}

export function dirtTexture() {
  const [c, g] = canvas(512, 512);
  const r = rng(22);
  g.fillStyle = '#a07a52';
  g.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 160; i++) {
    g.fillStyle = hsl(28 + r() * 10, 35, 30 + r() * 25, 0.25);
    g.beginPath();
    g.ellipse(r() * 512, r() * 512, 10 + r() * 40, 6 + r() * 25, r() * 3, 0, 7);
    g.fill();
  }
  for (let i = 0; i < 2600; i++) {
    g.fillStyle = hsl(25 + r() * 15, 25 + r() * 20, 20 + r() * 50, 0.8);
    const s = 1 + r() * 3.5;
    g.beginPath();
    g.ellipse(r() * 512, r() * 512, s, s * (0.6 + r() * 0.4), r() * 3, 0, 7);
    g.fill();
  }
  // pebbles
  for (let i = 0; i < 70; i++) {
    const x = r() * 512, y = r() * 512, s = 3 + r() * 6;
    g.fillStyle = hsl(30, 8, 55 + r() * 25);
    g.beginPath(); g.ellipse(x, y, s, s * 0.75, r() * 3, 0, 7); g.fill();
    g.fillStyle = 'rgba(0,0,0,0.25)';
    g.beginPath(); g.ellipse(x + 1, y + 1.5, s, s * 0.5, 0, 0, Math.PI); g.fill();
  }
  return tex(c);
}

export function concreteTexture() {
  const [c, g] = canvas(256, 256);
  const r = rng(33);
  g.fillStyle = '#cfcfca';
  g.fillRect(0, 0, 256, 256);
  for (let i = 0; i < 4000; i++) {
    g.fillStyle = `rgba(${r() < 0.5 ? '0,0,0' : '255,255,255'},${0.04 + r() * 0.06})`;
    g.fillRect(r() * 256, r() * 256, 1 + r() * 2, 1 + r() * 2);
  }
  g.strokeStyle = 'rgba(0,0,0,0.12)';
  g.lineWidth = 2;
  g.beginPath(); g.moveTo(0, 1); g.lineTo(256, 1); g.stroke();
  return tex(c);
}

function liquid(seed, base, light, dark) {
  const [c, g] = canvas(512, 512);
  const r = rng(seed);
  g.fillStyle = base;
  g.fillRect(0, 0, 512, 512);
  const blob = (color, n, smin, smax, a) => {
    for (let i = 0; i < n; i++) {
      const x = r() * 512, y = r() * 512, w = smin + r() * (smax - smin), h = w * (0.5 + r() * 0.5), rot = r() * 3;
      g.fillStyle = color.replace('A', a);
      for (const ox of [-512, 0, 512]) for (const oy of [-512, 0, 512]) {
        g.beginPath(); g.ellipse(x + ox, y + oy, w, h, rot, 0, 7); g.fill();
      }
    }
  };
  blob(dark, 60, 18, 50, 0.35);
  blob(light, 140, 8, 30, 0.45);
  blob('rgba(255,255,255,A)', 90, 3, 10, 0.35);
  return tex(c);
}

export function waterTexture() {
  return liquid(44, '#2f8ee6', 'rgba(140,210,255,A)', 'rgba(20,90,190,A)');
}

export function acidTexture() {
  return liquid(55, '#43d62a', 'rgba(150,250,90,A)', 'rgba(20,160,30,A)');
}

/** Stone block wall. Painted for a face that is `cols` blocks wide and `rows` tall. */
export function stoneTexture(rows = 5, cols = 2) {
  const W = 256 * cols, H = 128 * rows * 1.0;
  const [c, g] = canvas(W, H);
  const r = rng(66);
  g.fillStyle = '#3d3f45';
  g.fillRect(0, 0, W, H);
  const bh = H / rows, bw = W / cols;
  for (let row = 0; row < rows; row++) {
    const off = row % 2 ? bw / 2 : 0;
    for (let col = -1; col <= cols; col++) {
      const x = col * bw + off, y = row * bh;
      const l = 45 + r() * 14;
      g.fillStyle = hsl(225, 5, l);
      roundRect(g, x + 5, y + 5, bw - 10, bh - 10, 10);
      g.fill();
      g.fillStyle = 'rgba(255,255,255,0.10)';
      roundRect(g, x + 8, y + 7, bw - 16, 10, 5); g.fill();
      for (let i = 0; i < 120; i++) {
        g.fillStyle = `rgba(0,0,0,${r() * 0.12})`;
        g.fillRect(x + 6 + r() * (bw - 12), y + 6 + r() * (bh - 12), 2, 2);
      }
    }
  }
  return tex(c);
}

function roundRect(g, x, y, w, h, rad) {
  g.beginPath();
  g.moveTo(x + rad, y);
  g.arcTo(x + w, y, x + w, y + h, rad);
  g.arcTo(x + w, y + h, x, y + h, rad);
  g.arcTo(x, y + h, x, y, rad);
  g.arcTo(x, y, x + w, y, rad);
  g.closePath();
}

export function woodTexture(seed = 77, base = 34) {
  const [c, g] = canvas(256, 256);
  const r = rng(seed);
  g.fillStyle = hsl(base, 55, 52);
  g.fillRect(0, 0, 256, 256);
  for (let i = 0; i < 60; i++) {
    g.strokeStyle = hsl(base - 4 + r() * 8, 50, 35 + r() * 20, 0.35);
    g.lineWidth = 1 + r() * 2;
    const y = r() * 256;
    g.beginPath();
    g.moveTo(0, y);
    for (let x = 0; x <= 256; x += 32) g.lineTo(x, y + Math.sin(x * 0.03 + i) * 3);
    g.stroke();
  }
  return tex(c);
}

export function sidingTexture(color = '#efe2b4') {
  const [c, g] = canvas(256, 256);
  g.fillStyle = color;
  g.fillRect(0, 0, 256, 256);
  for (let y = 0; y < 256; y += 16) {
    g.fillStyle = 'rgba(0,0,0,0.10)';
    g.fillRect(0, y + 13, 256, 3);
    g.fillStyle = 'rgba(255,255,255,0.15)';
    g.fillRect(0, y, 256, 2);
  }
  return tex(c);
}

export function shingleTexture(color = '#2d3148') {
  const [c, g] = canvas(256, 256);
  const r = rng(88);
  g.fillStyle = color;
  g.fillRect(0, 0, 256, 256);
  for (let y = 0; y < 256; y += 21) {
    const off = (y / 21) % 2 ? 16 : 0;
    g.fillStyle = 'rgba(0,0,0,0.25)';
    g.fillRect(0, y + 18, 256, 3);
    for (let x = -off; x < 256; x += 32) {
      g.fillStyle = `rgba(255,255,255,${0.02 + r() * 0.05})`;
      g.fillRect(x + 1, y, 30, 18);
      g.fillStyle = 'rgba(0,0,0,0.2)';
      g.fillRect(x, y, 2, 18);
    }
  }
  return tex(c);
}

export function asphaltTexture() {
  const [c, g] = canvas(256, 256);
  const r = rng(99);
  g.fillStyle = '#3e4148';
  g.fillRect(0, 0, 256, 256);
  for (let i = 0; i < 5000; i++) {
    g.fillStyle = `rgba(255,255,255,${r() * 0.06})`;
    g.fillRect(r() * 256, r() * 256, 1.5, 1.5);
  }
  return tex(c);
}

/** Dale's shirt: black with red and white pinstripes (like the reference photo). */
export function stripeTexture() {
  const [c, g] = canvas(128, 128);
  g.fillStyle = '#16161a';
  g.fillRect(0, 0, 128, 128);
  for (let x = 0; x < 128; x += 32) {
    g.fillStyle = '#c4243a'; g.fillRect(x + 4, 0, 6, 128);
    g.fillStyle = '#e8e8ea'; g.fillRect(x + 12, 0, 2, 128);
    g.fillStyle = '#c4243a'; g.fillRect(x + 20, 0, 3, 128);
  }
  return tex(c);
}

export function pizzaBoxTexture() {
  const [c, g] = canvas(256, 256);
  g.fillStyle = '#e9d3a6';
  g.fillRect(0, 0, 256, 256);
  g.fillStyle = '#d32f2f';
  g.beginPath(); g.arc(128, 128, 70, 0, 7); g.fill();
  g.fillStyle = '#fff';
  g.font = '900 54px Inter, Arial Black, Arial, sans-serif';
  g.textAlign = 'center'; g.textBaseline = 'middle';
  g.fillText('PIZZA', 128, 130);
  return tex(c, false);
}

export function skyTexture() {
  const [c, g] = canvas(16, 512);
  const grd = g.createLinearGradient(0, 0, 0, 512);
  grd.addColorStop(0, '#5ea7ec');
  grd.addColorStop(0.55, '#a9d3f7');
  grd.addColorStop(1, '#e3f1fc');
  g.fillStyle = grd;
  g.fillRect(0, 0, 16, 512);
  const t = tex(c, false);
  return t;
}

/** Emote bubbles painted as vector shapes (no emoji font needed). */
export function emoteTexture(type) {
  const [c, g] = canvas(256, 256);
  const cx = 128, cy = 128, R = 100;
  const face = (fill) => {
    const grd = g.createRadialGradient(cx - 30, cy - 40, 10, cx, cy, R);
    grd.addColorStop(0, fill[0]); grd.addColorStop(1, fill[1]);
    g.fillStyle = grd;
    g.beginPath(); g.arc(cx, cy, R, 0, 7); g.fill();
    g.lineWidth = 6; g.strokeStyle = 'rgba(0,0,0,0.25)'; g.stroke();
  };
  const eye = (x, y, rx, ry) => { g.fillStyle = '#3a2412'; g.beginPath(); g.ellipse(x, y, rx, ry, 0, 0, 7); g.fill(); };
  g.lineCap = 'round';
  if (type === 'angry') {
    face(['#ff8a6a', '#e0261c']);
    g.strokeStyle = '#3a1208'; g.lineWidth = 12;
    g.beginPath(); g.moveTo(62, 78); g.lineTo(110, 102); g.stroke();
    g.beginPath(); g.moveTo(194, 78); g.lineTo(146, 102); g.stroke();
    eye(92, 122, 12, 15); eye(164, 122, 12, 15);
    g.lineWidth = 12; g.beginPath(); g.arc(cx, 205, 48, -Math.PI * 0.8, -Math.PI * 0.2); g.stroke();
  } else if (type === 'shock') {
    face(['#ffe680', '#f5b81c']);
    g.fillStyle = '#fff';
    g.beginPath(); g.ellipse(92, 110, 22, 28, 0, 0, 7); g.fill();
    g.beginPath(); g.ellipse(164, 110, 22, 28, 0, 0, 7); g.fill();
    eye(92, 112, 10, 12); eye(164, 112, 10, 12);
    g.fillStyle = '#5a2a10'; g.beginPath(); g.ellipse(cx, 182, 22, 28, 0, 0, 7); g.fill();
  } else if (type === 'happy') {
    face(['#ffe680', '#f5b81c']);
    g.strokeStyle = '#3a2412'; g.lineWidth = 12;
    g.beginPath(); g.arc(92, 118, 18, Math.PI * 1.1, Math.PI * 1.9); g.stroke();
    g.beginPath(); g.arc(164, 118, 18, Math.PI * 1.1, Math.PI * 1.9); g.stroke();
    g.fillStyle = '#5a2a10';
    g.beginPath(); g.arc(cx, 150, 52, 0.1, Math.PI - 0.1); g.closePath(); g.fill();
    g.fillStyle = '#fff'; g.fillRect(cx - 40, 152, 80, 12);
  } else if (type === 'crazy') {
    face(['#ffe680', '#f5b81c']);
    g.fillStyle = '#fff';
    g.beginPath(); g.arc(88, 108, 30, 0, 7); g.fill();
    g.beginPath(); g.arc(168, 100, 22, 0, 7); g.fill();
    eye(96, 112, 9, 9); eye(160, 96, 7, 7);
    g.fillStyle = '#5a2a10';
    g.beginPath(); g.arc(cx, 158, 56, 0.05, Math.PI - 0.05); g.closePath(); g.fill();
    g.fillStyle = '#fff'; g.fillRect(cx - 48, 160, 96, 14);
    g.fillStyle = '#ff6f8a'; g.beginPath(); g.ellipse(cx + 10, 200, 18, 12, 0, 0, 7); g.fill();
  } else if (type === 'dizzy') {
    face(['#ffe680', '#f5b81c']);
    g.strokeStyle = '#3a2412'; g.lineWidth = 9;
    for (const ex of [92, 164]) {
      g.beginPath();
      for (let a = 0; a < Math.PI * 5; a += 0.2) {
        const rr = a * 2.6;
        const x = ex + Math.cos(a) * rr, y = 112 + Math.sin(a) * rr;
        a === 0 ? g.moveTo(x, y) : g.lineTo(x, y);
      }
      g.stroke();
    }
    g.beginPath(); g.moveTo(90, 182); g.quadraticCurveTo(110, 165, 128, 182); g.quadraticCurveTo(146, 199, 166, 182); g.stroke();
  } else if (type === 'excl') {
    g.fillStyle = '#ffffff';
    g.beginPath(); g.arc(cx, cy, R, 0, 7); g.fill();
    g.lineWidth = 8; g.strokeStyle = '#e0261c'; g.stroke();
    g.fillStyle = '#e0261c';
    g.font = '900 170px Inter, Arial Black, Arial, sans-serif';
    g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText('!', cx, cy + 8);
  } else if (type === 'sad') {
    face(['#ffe680', '#f5b81c']);
    g.strokeStyle = '#3a2412'; g.lineWidth = 10;
    g.beginPath(); g.moveTo(70, 92); g.lineTo(108, 82); g.stroke();
    g.beginPath(); g.moveTo(186, 92); g.lineTo(148, 82); g.stroke();
    eye(92, 120, 11, 14); eye(164, 120, 11, 14);
    g.lineWidth = 11; g.beginPath(); g.arc(cx, 200, 40, -Math.PI * 0.8, -Math.PI * 0.2); g.stroke();
    g.fillStyle = '#5bb8ff';
    g.beginPath(); g.moveTo(196, 70); g.quadraticCurveTo(222, 110, 206, 124); g.quadraticCurveTo(186, 126, 188, 104); g.closePath(); g.fill();
  } else if (type === 'cool') {
    face(['#ffe680', '#f5b81c']);
    g.fillStyle = '#141414';
    roundRect(g, 46, 90, 76, 46, 18); g.fill();
    roundRect(g, 134, 90, 76, 46, 18); g.fill();
    g.fillRect(110, 98, 36, 10);
    g.strokeStyle = '#3a2412'; g.lineWidth = 11;
    g.beginPath(); g.arc(cx + 10, 150, 42, 0.25, Math.PI - 0.6); g.stroke();
  } else if (type === 'pizza') {
    g.fillStyle = '#ffffff';
    g.beginPath(); g.arc(cx, cy, R, 0, 7); g.fill();
    g.fillStyle = '#f2b544';
    g.beginPath(); g.moveTo(cx, 50); g.lineTo(cx - 60, 200); g.lineTo(cx + 60, 200); g.closePath(); g.fill();
    g.fillStyle = '#c47a2c'; g.fillRect(cx - 64, 192, 128, 18);
    g.fillStyle = '#d0342c';
    for (const [x, y] of [[cx, 110], [cx - 22, 160], [cx + 24, 165]]) { g.beginPath(); g.arc(x, y, 12, 0, 7); g.fill(); }
  }
  return tex(c, false);
}
