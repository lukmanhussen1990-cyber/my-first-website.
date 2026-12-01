// "You just need 1 queen ant" — a hand-drawn-look explainer built entirely in code.
// Three.js toon scene + outline pass + canvas-drawn ant farm + DOM captions.
// window.renderAt(t) draws the exact frame for time t (seconds), so rendering is deterministic.
import * as THREE from 'three';
import { OutlineEffect } from 'three/addons/effects/OutlineEffect.js';

// ---------------------------------------------------------------- helpers
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const lerp = (a, b, u) => a + (b - a) * u;
const smooth = (u) => u * u * (3 - 2 * u);
const easeOut = (u) => 1 - Math.pow(1 - u, 3);
const easeIn = (u) => u * u * u;
const easeOutBack = (u) => { const c1 = 1.9, c3 = c1 + 1; return 1 + c3 * Math.pow(u - 1, 3) + c1 * Math.pow(u - 1, 2); };
const prog = (t, a, b) => clamp((t - a) / (b - a));
function rng(seed) {
  return function () {
    seed |= 0; seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
function canvasTex(w, h, draw, repeat) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  if (repeat) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(repeat[0], repeat[1]); }
  return t;
}
const ellipse = (c, x, y, rx, ry, rot = 0) => { c.beginPath(); c.ellipse(x, y, Math.max(0.1, rx), Math.max(0.1, ry), rot, 0, Math.PI * 2); };
const INK = '#16110d';

// ---------------------------------------------------------------- renderer
const VW = 720, VH = 1280;
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1);
renderer.setSize(VW, VH);
renderer.outputColorSpace = THREE.SRGBColorSpace;
document.getElementById('stage').appendChild(renderer.domElement);
const effect = new OutlineEffect(renderer, { defaultThickness: 0.0042, defaultColor: [0.07, 0.05, 0.04], defaultAlpha: 1 });

const scene = new THREE.Scene();
scene.background = new THREE.Color('#f4ead6');
const camera = new THREE.PerspectiveCamera(50, VW / VH, 0.03, 60);

scene.add(new THREE.AmbientLight(0xffffff, 1.9));
const sun = new THREE.DirectionalLight(0xfff4e0, 1.6);
sun.position.set(-2.5, 4, 3.5);
scene.add(sun);

const gm = new THREE.DataTexture(new Uint8Array([165, 165, 165, 255, 215, 215, 215, 255, 255, 255, 255, 255]), 3, 1, THREE.RGBAFormat);
gm.minFilter = gm.magFilter = THREE.NearestFilter; gm.needsUpdate = true;
const toon = (c) => new THREE.MeshToonMaterial({ color: c, gradientMap: gm });
const noOutline = (m) => { m.userData.outlineParameters = { visible: false }; return m; };
const basic = (opts) => noOutline(new THREE.MeshBasicMaterial(opts));
function box(w, h, d, mat, x, y, z, parent = scene) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
  m.position.set(x, y, z); parent.add(m); return m;
}

// ---------------------------------------------------------------- room textures
function drawWood(c, w, h) {
  const r = rng(7), rows = 8, rh = h / rows;
  const tones = ['#dca468', '#d69b5e', '#e1ad74', '#d19457', '#dba166', '#e3b07a'];
  for (let i = 0; i < rows; i++) {
    let x = -r() * 300;
    while (x < w) {
      const len = 280 + r() * 420;
      c.fillStyle = tones[Math.floor(r() * tones.length)];
      c.fillRect(x, i * rh, len, rh);
      c.strokeStyle = 'rgba(120,68,28,0.20)'; c.lineWidth = 2.5;
      for (let g = 0; g < 3; g++) {
        const gy = i * rh + 14 + r() * (rh - 28); c.beginPath(); c.moveTo(x + 12, gy);
        for (let k = x + 12; k < x + len - 12; k += 30) c.lineTo(k, gy + Math.sin(k * 0.018 + g * 2) * 3);
        c.stroke();
      }
      c.fillStyle = '#8a5328'; c.fillRect(x, i * rh, 3, rh);
      x += len;
    }
    c.fillStyle = '#8a5328'; c.fillRect(0, i * rh, w, 3.5); c.fillRect(0, i * rh, 3, rh);
  }
}
function drawBrick(c, w, h) {
  const r = rng(3), bh = 32, bw = 96;
  c.fillStyle = '#f0b39a'; c.fillRect(0, 0, w, h);
  const tones = ['#d8664c', '#de7055', '#d15d45', '#e07a5c', '#cc5a43', '#e3806a'];
  for (let row = 0; row < h / bh; row++) {
    const off = (row % 2) * bw / 2;
    for (let x = -off; x < w; x += bw) {
      c.fillStyle = tones[Math.floor(r() * tones.length)];
      c.fillRect(x + 3, row * bh + 3, bw - 6, bh - 6);
      c.fillStyle = 'rgba(255,255,255,0.13)'; c.fillRect(x + 7, row * bh + 6, bw - 16, 4);
      c.strokeStyle = 'rgba(70,25,15,0.35)'; c.lineWidth = 1.5; c.strokeRect(x + 3, row * bh + 3, bw - 6, bh - 6);
    }
  }
}
function drawSky(c, w, h) {
  const g = c.createLinearGradient(0, 0, 0, h); g.addColorStop(0, '#9fcff0'); g.addColorStop(1, '#d6eefb');
  c.fillStyle = g; c.fillRect(0, 0, w, h);
  c.fillStyle = 'rgba(255,255,255,0.85)';
  for (const [x, y, s] of [[180, 160, 1], [700, 110, 0.8], [520, 300, 0.6]]) {
    ellipse(c, x, y, 90 * s, 30 * s); c.fill(); ellipse(c, x + 50 * s, y - 18 * s, 60 * s, 34 * s); c.fill(); ellipse(c, x - 55 * s, y - 6 * s, 50 * s, 24 * s); c.fill();
  }
  // bushes along the bottom of the window
  const r = rng(5);
  for (let i = 0; i < 14; i++) {
    const x = i * 75 + r() * 30, y = h - 30 - r() * 40, rad = 60 + r() * 40;
    c.fillStyle = i % 2 ? '#86bf7c' : '#93c98a'; ellipse(c, x, y + 40, rad, rad * 0.8); c.fill();
    c.strokeStyle = 'rgba(40,70,40,0.5)'; c.lineWidth = 3; c.stroke();
  }
}

// ---------------------------------------------------------------- room
const floor = new THREE.Mesh(new THREE.PlaneGeometry(16, 16), basic({ map: canvasTex(1024, 1024, drawWood, [8, 8]) }));
floor.rotation.x = -Math.PI / 2; floor.position.set(0, 0, 7.1); scene.add(floor);

const WALL_Z = -0.9;
const brick = new THREE.Mesh(new THREE.PlaneGeometry(16, 0.8), basic({ map: canvasTex(576, 256, drawBrick, [16 / 1.32, 0.8 / 0.6]) }));
brick.position.set(0, 0.4, WALL_Z); scene.add(brick);
const wallMat = basic({ color: '#f4ead6' });
const WX = 1.55, WY0 = 0.86, WY1 = 3.0;
for (const [w, h, x, y] of [[8, 4, -WX - 4, WY0 + 2], [8, 4, WX + 4, WY0 + 2], [2 * WX, 2, 0, WY1 + 1]]) {
  const p = new THREE.Mesh(new THREE.PlaneGeometry(w, h), wallMat); p.position.set(x, y, WALL_Z); scene.add(p);
}
const sky = new THREE.Mesh(new THREE.PlaneGeometry(2 * WX, WY1 - WY0), basic({ map: canvasTex(1024, 720, drawSky) }));
sky.position.set(0, (WY0 + WY1) / 2, WALL_Z - 0.05); scene.add(sky);
const woodDark = toon('#8e5a2e');
box(16, 0.05, 0.24, toon('#a86b38'), 0, 0.83, WALL_Z + 0.1);              // sill
box(0.1, WY1 - WY0 + 0.1, 0.12, woodDark, -WX, (WY0 + WY1) / 2, WALL_Z + 0.02);
box(0.1, WY1 - WY0 + 0.1, 0.12, woodDark, WX, (WY0 + WY1) / 2, WALL_Z + 0.02);
box(2 * WX + 0.1, 0.1, 0.12, woodDark, 0, WY1, WALL_Z + 0.02);
box(2 * WX, 0.07, 0.1, woodDark, 0, WY0 + 0.02, WALL_Z + 0.02);
box(0.07, WY1 - WY0, 0.08, woodDark, 0, (WY0 + WY1) / 2, WALL_Z + 0.01);  // mullion
box(2 * WX, 0.06, 0.08, woodDark, 0, 2.25, WALL_Z + 0.01);                 // transom

// warm window light on the floor
const lightPatch = new THREE.Mesh(new THREE.PlaneGeometry(2.6, 1.5), basic({
  map: canvasTex(512, 300, (c, w, h) => { c.filter = 'blur(28px)'; c.fillStyle = 'rgba(255,240,190,0.55)'; c.beginPath(); c.moveTo(90, 50); c.lineTo(400, 50); c.lineTo(460, 250); c.lineTo(50, 250); c.fill(); }),
  transparent: true, depthWrite: false,
}));
lightPatch.rotation.x = -Math.PI / 2; lightPatch.position.set(-0.3, 0.003, 0.65); scene.add(lightPatch);

// props: plant pot (left) and books (right)
const pot = new THREE.Group(); pot.position.set(-1.32, 0, 0.32); scene.add(pot);
const potBody = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.1, 0.24, 28), toon('#d4703f')); potBody.position.y = 0.12; pot.add(potBody);
const potRim = new THREE.Mesh(new THREE.CylinderGeometry(0.158, 0.158, 0.055, 28), toon('#c9653a')); potRim.position.y = 0.235; pot.add(potRim);
const leafMats = [toon('#5fae5a'), toon('#4e9a4d'), toon('#6dbb63')];
for (let i = 0; i < 9; i++) {
  const leaf = new THREE.Mesh(new THREE.SphereGeometry(0.1, 18, 12), leafMats[i % 3]);
  const a = (i / 9) * Math.PI * 2;
  leaf.scale.set(0.55, 1.7, 0.22);
  leaf.position.set(Math.cos(a) * 0.07, 0.4 + (i % 3) * 0.04, Math.sin(a) * 0.07);
  leaf.rotation.set(Math.sin(a) * 0.5, -a, Math.cos(a) * 0.5);
  pot.add(leaf);
}
const books = new THREE.Group(); books.position.set(1.32, 0, 0.3); books.rotation.y = -0.25; scene.add(books);
box(0.44, 0.08, 0.3, toon('#3f7fd0'), 0, 0.04, 0, books);
box(0.4, 0.07, 0.28, toon('#f2c14e'), 0.02, 0.115, 0, books);
box(0.36, 0.06, 0.26, toon('#57b087'), -0.01, 0.18, 0, books);

// soft blob shadows
const blobTex = canvasTex(256, 128, (c, w, h) => { const g = c.createRadialGradient(w / 2, h / 2, 4, w / 2, h / 2, w / 2); g.addColorStop(0, 'rgba(70,40,15,0.34)'); g.addColorStop(1, 'rgba(70,40,15,0)'); c.fillStyle = g; c.fillRect(0, 0, w, h); });
for (const [w, d, x, z] of [[2.4, 0.75, 0, 0.03], [0.6, 0.4, -1.32, 0.32], [0.75, 0.5, 1.32, 0.3]]) {
  const s = new THREE.Mesh(new THREE.PlaneGeometry(w, d), basic({ map: blobTex, transparent: true, depthWrite: false }));
  s.rotation.x = -Math.PI / 2; s.position.set(x, 0.004, z); scene.add(s);
}

// ---------------------------------------------------------------- the ant farm
const RED = '#ec5a3c';
const farm = new THREE.Group(); scene.add(farm);
box(1.78, 0.12, 0.27, toon(RED), 0, 0.06, 0, farm);
for (const sx of [-1, 1]) box(0.075, 0.95, 0.18, toon(RED), sx * 0.7875, 0.12 + 0.475, 0, farm);
box(1.5, 0.62, 0.11, toon('#d4b083'), 0, 0.12 + 0.31, -0.01, farm);

// farm interior canvas: 1500 x 930 px  <->  1.5 x 0.93 world units (1000 px / unit)
const FCW = 1500, FCH = 930, SAND_TOP = 310, TOP_Y = 1.05, PLANE_Z = 0.0455;
const fc = document.createElement('canvas'); fc.width = FCW; fc.height = FCH;
const fctx = fc.getContext('2d');
const farmTex = new THREE.CanvasTexture(fc); farmTex.colorSpace = THREE.SRGBColorSpace; farmTex.anisotropy = 8;
const farmPlane = new THREE.Mesh(new THREE.PlaneGeometry(1.5, 0.93), basic({ map: farmTex, transparent: true }));
farmPlane.position.set(0, TOP_Y - 0.465, PLANE_Z); farm.add(farmPlane);
const c2w = (x, y) => new THREE.Vector3((x - 750) / 1000, TOP_Y - y / 1000, PLANE_Z);

// glass panes with diagonal glare
const glareTex = canvasTex(600, 372, (c, w, h) => {
  c.fillStyle = 'rgba(205,232,255,0.10)'; c.fillRect(0, 0, w, h);
  c.strokeStyle = 'rgba(255,255,255,0.33)';
  for (const [x0, x1, lw] of [[0.16, 0.40, 30], [0.30, 0.54, 12], [0.70, 0.92, 22]]) { c.lineWidth = lw; c.beginPath(); c.moveTo(w * x0, 0); c.lineTo(w * x1, h); c.stroke(); }
});
const glass = new THREE.Mesh(new THREE.PlaneGeometry(1.5, 0.93), basic({ map: glareTex, transparent: true, depthWrite: false }));
glass.position.set(0, TOP_Y - 0.465, 0.07); farm.add(glass);
const backGlass = new THREE.Mesh(new THREE.PlaneGeometry(1.5, 0.93), basic({ color: '#cfe6ff', transparent: true, opacity: 0.12, depthWrite: false }));
backGlass.position.set(0, TOP_Y - 0.465, -0.07); farm.add(backGlass);
for (const z of [0.07, -0.07]) box(1.5, 0.007, 0.007, basic({ color: '#5c6f7a' }), 0, TOP_Y, z, farm);

// sand base layer (pre-rendered once)
const sandBase = document.createElement('canvas'); sandBase.width = FCW; sandBase.height = FCH;
{
  const c = sandBase.getContext('2d'), r = rng(42);
  c.fillStyle = '#d6b384'; c.fillRect(0, SAND_TOP, FCW, FCH - SAND_TOP);
  for (let i = 0; i < 6; i++) {  // faint strata
    const y = SAND_TOP + 60 + i * 95 + r() * 30;
    c.fillStyle = i % 2 ? 'rgba(150,110,60,0.07)' : 'rgba(255,240,210,0.08)';
    c.beginPath(); c.moveTo(0, y);
    for (let x = 0; x <= FCW; x += 50) c.lineTo(x, y + Math.sin(x * 0.006 + i) * 10);
    c.lineTo(FCW, y + 40); c.lineTo(0, y + 40); c.fill();
  }
  const specks = ['#b8925f', '#e8cc9f', '#a88152', '#c9a370', '#8f7a68', '#f0dcb5'];
  for (let i = 0; i < 14000; i++) {
    c.fillStyle = specks[Math.floor(r() * specks.length)]; c.globalAlpha = 0.5 + r() * 0.5;
    ellipse(c, r() * FCW, SAND_TOP + 4 + r() * (FCH - SAND_TOP), 0.8 + r() * 1.6, 0.8 + r() * 1.4); c.fill();
  }
  c.globalAlpha = 1;
  for (let i = 0; i < 70; i++) {
    const x = r() * FCW, y = SAND_TOP + 20 + r() * (FCH - SAND_TOP - 30), rr = 3 + r() * 5;
    c.fillStyle = r() < 0.5 ? '#a49d93' : '#8e877d'; ellipse(c, x, y, rr * 1.3, rr, r() * 3); c.fill();
    c.strokeStyle = 'rgba(40,30,20,0.6)'; c.lineWidth = 1.2; c.stroke();
  }
  c.strokeStyle = INK; c.lineWidth = 3.5; c.beginPath();
  for (let x = 0; x <= FCW; x += 10) { const y = SAND_TOP + Math.sin(x * 0.011) * 2; x ? c.lineTo(x, y) : c.moveTo(x, y); }
  c.stroke();
}

// ---------------------------------------------------------------- tunnel network
const tunnels = [], chambers = [];
function addTunnel(points, t0, t1, w = 24) {
  const cum = [0]; let L = 0;
  for (let i = 1; i < points.length; i++) { L += Math.hypot(points[i].x - points[i - 1].x, points[i].y - points[i - 1].y); cum.push(L); }
  const tu = { points, cum, L, t0, t1, w }; tunnels.push(tu); return tu;
}
function addChamber(x, y, rx, ry, t0, t1, brood = 0, seed = 1) {
  const r = rng(seed), eggs = [];
  for (let i = 0; i < brood; i++) eggs.push({ x: x + (r() - 0.5) * rx * 1.1, y: y + ry * 0.35 + (r() - 0.5) * ry * 0.45, a: r() * 3, at: t1 + 0.1 + i * 0.07 });
  const ch = { x, y, rx, ry, t0, t1, eggs }; chambers.push(ch); return ch;
}
function pointAt(tu, s) {
  s = clamp(s, 0, tu.L); let i = 1;
  while (i < tu.cum.length - 1 && tu.cum[i] < s) i++;
  const a = tu.points[i - 1], b = tu.points[i], segL = (tu.cum[i] - tu.cum[i - 1]) || 1, u = (s - tu.cum[i - 1]) / segL;
  return { x: lerp(a.x, b.x, u), y: lerp(a.y, b.y, u), ang: Math.atan2(b.y - a.y, b.x - a.x) };
}
const dug = (tu, t) => tu.L * prog(t, tu.t0, tu.t1);
function walk(r, start, ang, steps, step = 20) {
  const pts = [{ ...start }]; let p = { ...start }, a = ang;
  for (let i = 0; i < steps; i++) {
    a += (r() - 0.5) * 0.7;
    let nx = p.x + Math.cos(a) * step, ny = p.y + Math.sin(a) * step;
    if (nx < 50 || nx > FCW - 50) { a = Math.PI - a; nx = p.x + Math.cos(a) * step; }
    if (ny < SAND_TOP + 50 || ny > FCH - 40) { a = -a; ny = p.y + Math.sin(a) * step; }
    p = { x: nx, y: ny }; pts.push(p);
  }
  return pts;
}

// Phase 1 — the queen's founding tunnel + chamber
const ENTRANCE_X = 450;
const T0 = addTunnel([{ x: 450, y: 300 }, { x: 456, y: 350 }, { x: 451, y: 392 }, { x: 437, y: 430 }, { x: 431, y: 470 }, { x: 440, y: 510 }, { x: 431, y: 548 }], 9.9, 12.6, 26);
const C0 = addChamber(420, 574, 66, 36, 12.3, 13.4, 0);
const QUEEN_HOME = { x: 392, y: 578 };
const EGGS0 = []; { const r = rng(9); for (let i = 0; i < 20; i++) EGGS0.push({ x: 436 + (r() - 0.5) * 62, y: 590 + (r() - 0.5) * 16, a: r() * 3, at: 14.2 + i * 0.13 }); }

// Phase 2 — first workers dig (week 8 → month 6)
{
  const r = rng(11);
  const A = addTunnel(walk(r, { x: 482, y: 580 }, 0.35, 15), 18.3, 20.7);
  addChamber(A.points.at(-1).x, A.points.at(-1).y, 48, 26, 20.7, 21.5, 6, 21);
  const B = addTunnel(walk(r, { x: 360, y: 582 }, Math.PI - 0.45, 13), 18.9, 21.3);
  addChamber(B.points.at(-1).x, B.points.at(-1).y, 44, 25, 21.3, 22.0, 5, 22);
  addTunnel(walk(r, { x: 438, y: 470 }, -0.12, 17), 19.7, 22.5);
  const D = addTunnel([{ x: 1000, y: 300 }, { x: 1006, y: 345 }, { x: 996, y: 390 }, { x: 1008, y: 436 }, { x: 1020, y: 480 }, { x: 1012, y: 520 }], 20.3, 23.0);
  addChamber(1010, 545, 52, 28, 23.0, 23.8, 7, 23);
  const E = addTunnel(walk(r, A.points.at(-1), 1.25, 12), 21.5, 23.9);
  addChamber(E.points.at(-1).x, E.points.at(-1).y, 40, 24, 23.9, 24.5, 4, 24);
}
// Phase 3 — year 3: the colony explodes
{
  const r = rng(99);
  addTunnel([{ x: 210, y: 300 }, { x: 214, y: 350 }, { x: 205, y: 400 }, { x: 214, y: 450 }], 24.9, 25.9);
  addTunnel([{ x: 1290, y: 300 }, { x: 1284, y: 350 }, { x: 1295, y: 410 }, { x: 1286, y: 470 }], 25.1, 26.1);
  for (let i = 0; i < 20; i++) {
    const existing = tunnels.filter((tu) => tu.t1 < 24.9 + i * 0.13 + 0.01);
    const src = existing[Math.floor(r() * existing.length)];
    const p = pointAt(src, src.L * (0.3 + r() * 0.7));
    const t0 = 24.9 + i * 0.13, t1 = t0 + 0.9 + r() * 0.6;
    const tu = addTunnel(walk(r, { x: p.x, y: p.y }, 0.2 + r() * (Math.PI - 0.4), 8 + Math.floor(r() * 13)), t0, t1, 22);
    if (r() < 0.6) { const e = tu.points.at(-1); addChamber(e.x, e.y, 34 + r() * 20, 20 + r() * 10, t1, t1 + 0.6, 4 + Math.floor(r() * 6), 100 + i); }
  }
}
const chScale = (ch, t) => easeOut(prog(t, ch.t0, ch.t1));

// ---------------------------------------------------------------- ants
function drawAnt(c, x, y, ang, size, t, o = {}) {
  const s = size, moving = o.moving ?? true, ph = t * (o.legSpeed ?? 22) + (o.phase ?? 0);
  c.save(); c.translate(x, y); c.rotate(ang); c.globalAlpha = o.alpha ?? 1;
  c.strokeStyle = INK; c.lineCap = 'round'; c.lineJoin = 'round'; c.lineWidth = Math.max(1.6, s * 0.05);
  for (let i = 0; i < 3; i++) for (const side of [-1, 1]) {
    const sw = Math.sin(ph + i * 2.1 + (side > 0 ? Math.PI : 0)) * 0.1 * (moving ? 1 : 0.12);
    const ax = (0.06 - i * 0.07) * s, dir = 1 - i;
    c.beginPath(); c.moveTo(ax, 0);
    c.lineTo(ax + (0.09 * dir + sw) * s, side * 0.17 * s);
    c.lineTo(ax + (0.2 * dir + sw * 1.5) * s, side * 0.3 * s);
    c.stroke();
  }
  // antennae
  c.lineWidth = Math.max(1.2, s * 0.035);
  for (const side of [-1, 1]) { c.beginPath(); c.moveTo(0.3 * s, side * 0.03 * s); c.lineTo(0.41 * s, side * 0.11 * s); c.lineTo(0.52 * s, side * 0.07 * s); c.stroke(); }
  const q = o.queen;
  c.fillStyle = '#1f1612';
  ellipse(c, (q ? -0.33 : -0.27) * s, 0, (q ? 0.3 : 0.2) * s, (q ? 0.17 : 0.14) * s); c.fill();
  ellipse(c, -0.1 * s, 0, 0.045 * s, 0.04 * s); c.fill();
  ellipse(c, 0.03 * s, 0, (q ? 0.15 : 0.12) * s, (q ? 0.09 : 0.07) * s); c.fill();
  ellipse(c, 0.24 * s, 0, 0.1 * s, 0.09 * s); c.fill();
  c.fillStyle = 'rgba(255,235,210,0.22)';
  ellipse(c, (q ? -0.38 : -0.3) * s, -0.05 * s, (q ? 0.13 : 0.08) * s, 0.04 * s); c.fill();
  if (o.wings) {
    for (const side of [-1, 1]) {
      c.save(); c.translate(-0.05 * s, side * 0.04 * s); c.rotate(side * (0.22 + (o.flap ?? 0)));
      c.fillStyle = 'rgba(228,240,255,0.62)'; ellipse(c, -0.32 * s, 0, 0.4 * s, 0.11 * s * (o.wingScale ?? 1)); c.fill();
      c.strokeStyle = INK; c.lineWidth = Math.max(1.2, s * 0.025); c.stroke();
      c.beginPath(); c.moveTo(-0.02 * s, 0); c.lineTo(-0.6 * s, 0); c.stroke();
      c.restore();
    }
  }
  c.restore();
}

// workers: spawn schedule + routes
const ants = [];
{
  const r = rng(77), total = 130;
  for (let i = 0; i < total; i++) {
    const spawn = i < 6 ? 17.6 + i * 0.18 : i < 40 ? 18.7 + ((i - 6) / 34) * 5.3 : 24.9 + ((i - 40) / 90) * 2.6;
    const kind = i >= 6 && r() < 0.13 ? 'surface' : i >= 6 && r() < 0.15 ? 'idle' : 'tunnel';
    const pool = tunnels.filter((tu) => tu.t0 < spawn);
    const done = chambers.filter((ch) => ch.t1 < spawn);
    ants.push({
      spawn, kind,
      tunnel: pool[pool.length - 1 - Math.floor(Math.pow(r(), 1.6) * pool.length)],
      chamber: done[Math.floor(r() * done.length)] || C0,
      ox: (r() - 0.5) * 0.9, oy: (r() - 0.5) * 0.5,
      speed: 45 + r() * 40, phase: r() * 400, legPhase: r() * 6,
      sx0: 80 + r() * 1340,
    });
  }
}
const pingpong = (v, L) => { if (L <= 0) return [0, 1]; const m = v % (2 * L); return m < L ? [m, 1] : [2 * L - m, -1]; };

// ---------------------------------------------------------------- farm drawing per frame
function strokePartial(c, tu, L) {
  c.beginPath(); c.moveTo(tu.points[0].x, tu.points[0].y);
  for (let i = 1; i < tu.points.length; i++) {
    if (tu.cum[i] <= L) c.lineTo(tu.points[i].x, tu.points[i].y);
    else { const p = pointAt(tu, L); c.lineTo(p.x, p.y); break; }
  }
  c.stroke();
}
function drawTunnels(c, t) {
  c.save(); c.beginPath(); c.rect(0, SAND_TOP + 1, FCW, FCH); c.clip();
  c.lineCap = 'round'; c.lineJoin = 'round';
  for (const [col, extra] of [['#3a2a1e', 6], ['#8b705c', 0]]) {
    c.strokeStyle = col; c.fillStyle = col;
    for (const tu of tunnels) { const L = dug(tu, t); if (L > 0.5) { c.lineWidth = tu.w + extra; strokePartial(c, tu, L); } }
    for (const ch of chambers) { const k = chScale(ch, t); if (k > 0) { ellipse(c, ch.x, ch.y, ch.rx * k + extra / 2, ch.ry * k + extra / 2); c.fill(); } }
  }
  c.fillStyle = 'rgba(55,35,22,0.16)';   // floor shading inside chambers
  for (const ch of chambers) { const k = chScale(ch, t); if (k > 0) { ellipse(c, ch.x, ch.y + ch.ry * 0.45 * k, ch.rx * 0.85 * k, ch.ry * 0.4 * k); c.fill(); } }
  c.restore();
}
function drawMounds(c, t) {
  // excavated sand piles up beside each entrance
  const total = tunnels.reduce((acc, tu) => acc + dug(tu, t), 0);
  const ents = [[ENTRANCE_X, total], [1000, total * 0.45], [210, total * 0.25], [1290, total * 0.25]];
  c.save(); c.beginPath(); c.rect(0, 0, FCW, SAND_TOP + 2); c.clip();
  for (const [ex, amt] of ents) {
    const h = Math.min(30, amt / 260); if (h < 1) continue;
    for (const side of [-1, 1]) {
      ellipse(c, ex + side * (20 + h * 1.1), SAND_TOP + 2, 12 + h * 1.4, h);
      c.fillStyle = '#cfa978'; c.fill(); c.strokeStyle = INK; c.lineWidth = 3; c.stroke();
    }
  }
  c.restore();
}
function drawEgg(c, e, t) {
  const k = easeOutBack(prog(t, e.at, e.at + 0.25)); if (k <= 0) return;
  c.save(); c.translate(e.x, e.y); c.rotate(e.a); c.scale(k, k);
  ellipse(c, 0, 0, 6.5, 4.5); c.fillStyle = '#f8f3e6'; c.fill(); c.strokeStyle = '#4e3f31'; c.lineWidth = 1.4; c.stroke();
  c.restore();
}
function queenState(t) {
  // returns {x,y,ang,moving,wings}
  if (t < 8.5) return { x: 380, y: 302, ang: t > 7.0 && t < 7.4 ? Math.sin((t - 7) * 60) * 0.14 : 0, moving: t > 7 && t < 7.4, wings: t < 7.25 };
  if (t < 9.9) {
    const u = prog(t, 8.5, 9.55);
    const turn = smooth(prog(t, 9.4, 9.9));
    return { x: lerp(380, ENTRANCE_X - 6, smooth(u)), y: 302 + turn * 8, ang: turn * 1.45, moving: true };
  }
  if (t < 12.6) { const p = pointAt(T0, dug(T0, t)); return { x: p.x, y: p.y, ang: p.ang, moving: true }; }
  if (t < 13.8) {
    const u = smooth(prog(t, 12.6, 13.8)), end = T0.points.at(-1);
    return { x: lerp(end.x, QUEEN_HOME.x, u), y: lerp(end.y, QUEEN_HOME.y, u), ang: lerp(1.5, 0.05, u), moving: true };
  }
  return { x: QUEEN_HOME.x, y: QUEEN_HOME.y, ang: 0.05 + Math.sin(t * 1.7) * 0.05, moving: false };
}
function drawWings(c, t) {
  if (t < 7.25) return;
  const u = prog(t, 7.25, 8.3), e = easeIn(u);
  const items = [
    { x0: 380 - 20, y0: 297, x1: 318, y1: 300, r0: -0.4, r1: -0.06 },
    { x0: 380 - 20, y0: 306, x1: 344, y1: 303, r0: 0.45, r1: 0.1 },
  ];
  for (const w of items) {
    const x = lerp(w.x0, w.x1, easeOut(u)), y = lerp(w.y0 - 18 * Math.sin(u * Math.PI), w.y1, e);
    c.save(); c.translate(x, y); c.rotate(lerp(w.r0, w.r1, easeOut(u)));
    c.fillStyle = 'rgba(228,240,255,0.75)'; ellipse(c, 0, 0, 25, lerp(7, 4, u)); c.fill();
    c.strokeStyle = INK; c.lineWidth = 1.6; c.stroke(); c.beginPath(); c.moveTo(-22, 0); c.lineTo(22, 0); c.stroke();
    c.restore();
  }
}
function drawSnap(c, t) {
  const u = prog(t, 7.25, 7.65); if (u <= 0 || u >= 1) return;
  const cx = 362, cy = 290;
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * Math.PI * 2 + 0.3, r0 = 22 + u * 26, r1 = r0 + 20 * (1 - u);
    for (const [col, lw] of [[INK, 7], ['#ffffff', 3.5]]) {
      c.strokeStyle = col; c.lineWidth = lw; c.lineCap = 'round';
      c.beginPath(); c.moveTo(cx + Math.cos(a) * r0, cy + Math.sin(a) * r0); c.lineTo(cx + Math.cos(a) * r1, cy + Math.sin(a) * r1); c.stroke();
    }
  }
}
function drawFarm(t) {
  const c = fctx;
  c.clearRect(0, 0, FCW, FCH);
  c.drawImage(sandBase, 0, 0);
  drawTunnels(c, t);
  drawMounds(c, t);
  for (const e of EGGS0) drawEgg(c, e, t);
  for (const ch of chambers) for (const e of ch.eggs) drawEgg(c, e, t);
  drawWings(c, t);
  // diggers at the head of tunnels being dug (the queen digs T0 herself)
  for (const tu of tunnels) {
    if (tu === T0 || t < tu.t0 || t > tu.t1) continue;
    const p = pointAt(tu, dug(tu, t)); drawAnt(c, p.x, p.y, p.ang, 36, t, { phase: tu.t0 * 7 });
  }
  for (const a of ants) {
    if (t < a.spawn) continue;
    const alpha = prog(t, a.spawn, a.spawn + 0.35), lt = t - a.spawn;
    if (a.kind === 'surface') {
      const [s, dir] = pingpong(a.sx0 + a.phase + lt * a.speed, 1340);
      drawAnt(c, 80 + s, SAND_TOP - 10, dir > 0 ? 0 : Math.PI, 36, t, { alpha, phase: a.legPhase });
    } else if (a.kind === 'idle') {
      const ch = a.chamber, k = chScale(ch, t);
      drawAnt(c, ch.x + a.ox * ch.rx * k, ch.y + a.oy * ch.ry * k, a.phase + Math.sin(t * 1.3 + a.phase) * 0.4, 34, t, { alpha, moving: false });
    } else {
      const tu = a.tunnel, L = dug(tu, t);
      const [s, dir] = pingpong(a.phase + lt * a.speed, Math.max(1, L - 6));
      const p = pointAt(tu, s);
      drawAnt(c, p.x, p.y, dir > 0 ? p.ang : p.ang + Math.PI, 36, t, { alpha, phase: a.legPhase });
    }
  }
  if (t >= 6.2) {
    const q = queenState(t);
    drawAnt(c, q.x, q.y, q.ang, 64, t, { queen: true, wings: q.wings, moving: q.moving, legSpeed: 18 });
  }
  drawSnap(c, t);
  farmTex.needsUpdate = true;
}

// ---------------------------------------------------------------- flying queen (3D sprite before she lands)
const qc = document.createElement('canvas'); qc.width = qc.height = 256;
const qctx = qc.getContext('2d');
const qTex = new THREE.CanvasTexture(qc); qTex.colorSpace = THREE.SRGBColorSpace;
const qSprite = new THREE.Mesh(new THREE.PlaneGeometry(0.0819, 0.0819), basic({ map: qTex, transparent: true, depthWrite: false }));
qSprite.renderOrder = 5; scene.add(qSprite);
const LAND = c2w(380, 302);
const FLY = [new THREE.Vector3(-1.5, 1.95, 1.3), new THREE.Vector3(-0.9, 1.75, 1.2), new THREE.Vector3(LAND.x, 1.45, PLANE_Z), LAND.clone()];
const flight = new THREE.CubicBezierCurve3(...FLY);
const FLY_T0 = 2.4, FLY_T1 = 6.2;
function updateQueenSprite(t) {
  qSprite.visible = t >= FLY_T0 && t < FLY_T1;
  if (!qSprite.visible) return;
  const u = prog(t, FLY_T0, FLY_T1), uu = 1 - Math.pow(1 - u, 2.2);
  const p = flight.getPoint(uu);
  p.y += Math.sin(t * 9) * 0.012 * (1 - u);
  qSprite.position.copy(p);
  qctx.clearRect(0, 0, 256, 256);
  drawAnt(qctx, 128, 128, Math.sin(t * 3) * 0.12 * (1 - u), 200, t, { queen: true, wings: true, flap: Math.sin(t * 55) * 0.35 * (1 - smooth(prog(t, 5.6, 6.2))), wingScale: 1 + Math.abs(Math.sin(t * 55)) * 0.6, legSpeed: 10 });
  qTex.needsUpdate = true;
}
function queenWorld(t) { return t < FLY_T1 ? qSprite.position.clone() : (() => { const q = queenState(t); return c2w(q.x, q.y); })(); }

// ---------------------------------------------------------------- camera path
const KEYS = [
  [0.0, [1.15, 1.6, 3.9], [0, 0.78, 0]],
  [3.0, [0.45, 1.3, 2.6], [-0.2, 0.92, 0]],
  [6.0, [-0.18, 0.96, 1.15], [-0.36, 0.8, 0]],
  [9.6, [-0.2, 0.86, 1.0], [-0.33, 0.7, 0]],
  [12.8, [-0.38, 0.64, 0.95], [-0.34, 0.52, 0]],
  [16.6, [-0.24, 0.56, 0.86], [-0.33, 0.48, 0]],
  [19.8, [0.15, 0.72, 1.6], [-0.1, 0.5, 0]],
  [23.0, [1.0, 0.95, 1.95], [0.05, 0.52, 0]],
  [26.2, [-0.95, 1.0, 2.15], [0, 0.52, 0]],
  [29.5, [0.2, 1.45, 3.7], [0, 0.66, 0]],
];
function camAt(t) {
  let i = 0; while (i < KEYS.length - 2 && t > KEYS[i + 1][0]) i++;
  const k0 = KEYS[Math.max(0, i - 1)], k1 = KEYS[i], k2 = KEYS[i + 1], k3 = KEYS[Math.min(KEYS.length - 1, i + 2)];
  let u = clamp((t - k1[0]) / (k2[0] - k1[0])); u = 0.45 * u + 0.55 * smooth(u);
  const cr = (a, b, c, d) => { const u2 = u * u, u3 = u2 * u; return 0.5 * (2 * b + (-a + c) * u + (2 * a - 5 * b + 4 * c - d) * u2 + (-a + 3 * b - 3 * c + d) * u3); };
  const pos = [0, 1, 2].map((j) => cr(k0[1][j], k1[1][j], k2[1][j], k3[1][j]));
  const tgt = [0, 1, 2].map((j) => cr(k0[2][j], k1[2][j], k2[2][j], k3[2][j]));
  pos[0] += Math.sin(t * 0.7) * 0.015; pos[1] += Math.sin(t * 0.9 + 1) * 0.01;
  return { pos, tgt };
}

// ---------------------------------------------------------------- script, captions, badges, chips, counter
export const DURATION = 30.2;
const PHRASES = [
  [0.3, 2.9, 'you just need one queen ant'],
  [3.0, 6.1, 'to grow a whole colony from scratch'],
  [6.3, 9.6, 'first she snaps off her own wings'],
  [9.8, 13.6, 'then digs a tiny chamber and seals herself in'],
  [13.8, 17.2, 'alone in the dark she lays her first eggs'],
  [17.4, 20.8, 'eight weeks later the first workers hatch'],
  [21.0, 24.6, 'they dig new tunnels while she keeps laying'],
  [24.8, 29.4, 'and one queen can live for up to 28 years'],
];
const CHUNKS = [];
for (const [t0, t1, text] of PHRASES) {
  const words = text.split(' '), groups = [];
  for (let i = 0; i < words.length;) {
    const take = words[i].length > 6 || (words[i + 1] && words[i + 1].length > 6) ? 1 : 2;
    groups.push(words.slice(i, i + take).join(' ')); i += take;
  }
  const weights = groups.map((g) => g.length + 4), total = weights.reduce((a, b) => a + b, 0);
  let acc = t0;
  groups.forEach((g, i) => { const d = ((t1 - t0) * weights[i]) / total; CHUNKS.push({ t0: acc, t1: acc + d, text: g }); acc += d; });
}
const BADGES = [
  { t0: 3.4, t1: 6.6, big: '1 queen', small: "that's all it takes", anchor: (t) => queenWorld(t), dy: -150 },
  { t0: 11.0, t1: 13.8, big: '2 in', small: '5 cm deep', anchor: () => c2w(560, 455), dy: 0, dx: 60 },
  { t0: 14.6, t1: 17.3, big: '~20 eggs', small: 'first batch', anchor: () => c2w(430, 585), dy: -190 },
  { t0: 18.2, t1: 20.9, big: '6 workers', small: 'the first daughters', anchor: () => c2w(430, 570), dy: -200 },
  { t0: 25.8, t1: 30.2, big: '28 years', small: 'queen lifespan record', anchor: () => c2w(QUEEN_HOME.x, QUEEN_HOME.y), dy: -170 },
];
const CHIPS = [[9.8, 'day 1'], [17.4, 'week 8'], [21.0, 'month 6'], [24.8, 'year 3']];
function colonySize(t) {
  if (t < 21) return 6;
  if (t < 24.8) return Math.round(lerp(6, 40, smooth(prog(t, 21, 24.4))));
  return Math.round(Math.pow(10, lerp(Math.log10(40), Math.log10(5000), smooth(prog(t, 24.8, 27.6)))));
}

const ol = (txt) => `<span class="ol"><span class="s">${txt}</span><span class="f">${txt}</span></span>`;
const $ = (id) => document.getElementById(id);
const capEl = $('cap'), chipEl = $('chip'), chipText = $('chiptext'), barEl = $('bar'), barNum = $('barnum'), barFill = $('barfill'), badgeRoot = $('badges');
const badgeEls = BADGES.map((b) => {
  const el = document.createElement('div'); el.className = 'badge';
  el.innerHTML = `<div class="big">${ol(b.big)}</div><div class="small">${ol(b.small)}</div>`;
  badgeRoot.appendChild(el); return el;
});
let lastCap = null, lastChip = null, lastNum = null;
const v3 = new THREE.Vector3();
function updateOverlay(t) {
  // captions (word-by-word with a little pop)
  const ch = CHUNKS.find((c) => t >= c.t0 && t < c.t1);
  const capKey = ch ? ch.text : '';
  if (capKey !== lastCap) { capEl.innerHTML = ch ? ol(ch.text) : ''; lastCap = capKey; }
  if (ch) { const k = prog(t, ch.t0, ch.t0 + 0.13); capEl.firstChild.style.transform = `scale(${0.82 + 0.18 * easeOutBack(k)})`; }

  // fast-forward chip
  const cur = [...CHIPS].reverse().find(([ct]) => t >= ct);
  if (cur) {
    if (cur[1] !== lastChip) { chipText.innerHTML = ol(cur[1]); lastChip = cur[1]; }
    const k = prog(t, cur[0], cur[0] + 0.3);
    chipEl.style.opacity = 1; chipEl.style.transform = `scale(${easeOutBack(k)})`;
  } else chipEl.style.opacity = 0;

  // colony counter bar
  if (t >= 21) {
    const k = prog(t, 21, 21.35), n = colonySize(t);
    barEl.style.opacity = 1; barEl.style.transform = `scale(${easeOutBack(k)})`;
    const label = (n >= 5000 ? '5,000+' : n.toLocaleString('en-US')) + ' ants';
    if (label !== lastNum) { barNum.innerHTML = ol(label); lastNum = label; }
    barFill.style.width = `${(Math.log10(Math.max(1, n)) / Math.log10(5000)) * 100}%`;
  } else barEl.style.opacity = 0;

  // world-anchored badges
  BADGES.forEach((b, i) => {
    const el = badgeEls[i];
    if (t < b.t0 || t > b.t1) { el.style.opacity = 0; return; }
    const kin = easeOutBack(prog(t, b.t0, b.t0 + 0.3)), kout = 1 - easeIn(prog(t, b.t1 - 0.2, b.t1));
    v3.copy(b.anchor(t)).project(camera);
    const x = (v3.x * 0.5 + 0.5) * VW + (b.dx || 0), y = (-v3.y * 0.5 + 0.5) * VH + (b.dy || 0);
    const cx = clamp(x, 150, VW - 150), cy = clamp(y, 330, VH - 520);
    el.style.opacity = 1;
    el.style.left = `${cx}px`; el.style.top = `${cy}px`;
    el.style.transform = `translate(-50%,-50%) scale(${Math.max(0, kin * kout)})`;
  });
}

// ---------------------------------------------------------------- entry point
window.DURATION = DURATION;
window.renderAt = (t) => {
  const { pos, tgt } = camAt(t);
  camera.position.set(...pos); camera.lookAt(...tgt);
  updateQueenSprite(t);
  drawFarm(t);
  effect.render(scene, camera);
  updateOverlay(t);
};
document.fonts.load('800 60px Poppins').then(() => document.fonts.load('700 30px Poppins')).then(() => {
  window.renderAt(0);
  window.READY = true;
});
