// Procedural low-poly props. Everything faces +Z unless noted.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { mat, glow, PAL } from './materials.js';
import { canvasTex, signTex, wireTex, labelTex, screenTex, fitFont, FONT } from './textures.js';
import { rng, pick, range, TAU } from './util.js';

export function shadowy(o, cast = true, recv = true) { o.traverse((m) => { if (m.isMesh) { m.castShadow = cast; m.receiveShadow = recv; } }); return o; }
const segs = (n, len = 30, cap = 90) => Math.max(1, Math.min(cap, Math.ceil(n / len)));
// Long boxes are split into segments: SwiftShader mis-clips huge triangles that pass behind the camera.
export function box(w, h, d, m, x = 0, y = 0, z = 0) { const o = new THREE.Mesh(new THREE.BoxGeometry(w, h, d, segs(w), 1, segs(d)), m); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; return o; }
export function rbox(w, h, d, m, x = 0, y = 0, z = 0, r = 0.02) { const o = new THREE.Mesh(new RoundedBoxGeometry(w, h, d, 1, Math.min(r, w / 2.1, h / 2.1, d / 2.1)), m); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; return o; }
export function cyl(rt, rb, h, m, x = 0, y = 0, z = 0, seg = 10) { const o = new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, h, seg), m); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; return o; }
export function bar(a, b, r, m, seg = 6) {
  const d = new THREE.Vector3().subVectors(b, a); const len = d.length();
  const o = new THREE.Mesh(new THREE.CylinderGeometry(r, r, len, seg), m);
  o.position.copy(a).addScaledVector(d, 0.5);
  o.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize());
  o.castShadow = o.receiveShadow = true; return o;
}
export function quad(a, b, c, d, m, cell = 1, opt = {}) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute([...a.toArray(), ...b.toArray(), ...c.toArray(), ...d.toArray()], 3));
  const u = cell ? a.distanceTo(b) / cell : 1, v = cell ? a.distanceTo(d) / cell : 1;
  g.setAttribute('uv', new THREE.Float32BufferAttribute(opt.uvs || [0, 0, u, 0, u, v, 0, v], 2));
  g.setIndex(opt.flip ? [0, 2, 1, 0, 3, 2] : [0, 1, 2, 0, 2, 3]); g.computeVertexNormals();
  const o = new THREE.Mesh(g, m); o.castShadow = o.receiveShadow = true; return o;
}
export function sign(text, w, h, o = {}) {
  const tex = signTex(text, { w: Math.round(512 * Math.max(1, w / h)), h: 512 / Math.max(1, w / h) > 256 ? 256 : Math.round(512 / Math.max(1, w / h)), ...o });
  const m = o.glow ? glow(0xffffff, { map: tex }) : new THREE.MeshStandardMaterial({ map: tex, roughness: 0.7 });
  const p = new THREE.Mesh(new THREE.PlaneGeometry(w, h), m);
  if (o.double) p.material.side = THREE.DoubleSide;
  return p;
}
export function instanced(geo, material, items) {
  const im = new THREE.InstancedMesh(geo, material, items.length);
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), p = new THREE.Vector3(), c = new THREE.Color(), eu = new THREE.Euler();
  items.forEach((it, i) => {
    p.set(it.x, it.y, it.z); q.setFromEuler(eu.set(it.rx || 0, it.ry || 0, it.rz || 0)); s.set(it.w, it.h, it.d);
    im.setMatrixAt(i, m4.compose(p, q, s)); im.setColorAt(i, c.set(it.color));
  });
  im.castShadow = true; im.receiveShadow = true;
  return im;
}

const PRODUCT_COLORS = [0xe53935, 0xfb8c00, 0xfdd835, 0x43a047, 0x1e88e5, 0x8e24aa, 0xd81b60, 0xf4f4f4, 0x00897b, 0x6d4c41, 0xffb300, 0x3949ab];
let LABEL = null, WIRE = null;
const label = () => (LABEL ||= labelTex());
const wire = () => (WIRE ||= wireTex());
export const productMat = () => new THREE.MeshStandardMaterial({ map: label(), roughness: 0.55 });

// ---------------- Shopping cart ----------------
export function makeCart(o = {}) {
  const g = new THREE.Group();
  const metal = mat(0xd5d9de, { rough: 0.32, metal: 0.8 });
  const wm = new THREE.MeshStandardMaterial({ color: 0xe2e6ea, map: wire(), alphaTest: 0.5, side: THREE.DoubleSide, metalness: 0.75, roughness: 0.32 });
  const P = (x, y, z) => new THREE.Vector3(x, y, z);
  const BTL = P(0.29, 0.96, -0.42), BTR = P(-0.29, 0.96, -0.42), FTL = P(0.25, 0.96, 0.48), FTR = P(-0.25, 0.96, 0.48);
  const BBL = P(0.26, 0.52, -0.4), BBR = P(-0.26, 0.52, -0.4), FBL = P(0.19, 0.58, 0.38), FBR = P(-0.19, 0.58, 0.38);
  const cell = 0.36;
  const basket = new THREE.Group();
  for (const qd of [[BBL, FBL, FTL, BTL], [FBR, BBR, BTR, FTR], [FBL, FBR, FTR, FTL], [BBR, FBR, FBL, BBL], [BBR, BBL, BTL, BTR]]) {
    const m = quad(...qd, wm, cell); m.userData.noAO = true; basket.add(m);
  }
  g.add(basket);
  for (const [a, b] of [[BTL, FTL], [BTR, FTR], [FTL, FTR], [BTL, BTR], [BBL, FBL], [BBR, FBR], [FBL, FBR], [FBL, FTL], [FBR, FTR]]) g.add(bar(a, b, 0.012, metal));
  // frame + wheels
  const wl = [P(0.25, 0.1, -0.42), P(-0.25, 0.1, -0.42), P(0.2, 0.1, 0.42), P(-0.2, 0.1, 0.42)];
  g.add(bar(BBL, wl[0], 0.014, metal), bar(BBR, wl[1], 0.014, metal), bar(FBL, wl[2], 0.014, metal), bar(FBR, wl[3], 0.014, metal));
  g.add(bar(wl[0], wl[2], 0.014, metal), bar(wl[1], wl[3], 0.014, metal));
  const tray = quad(P(0.22, 0.17, -0.38), P(0.19, 0.17, 0.36), P(-0.19, 0.17, 0.36), P(-0.22, 0.17, -0.38), wm, cell); tray.userData.noAO = true; g.add(tray);
  const tire = mat(0x1d1d1d, { rough: 0.7 });
  const wheels = [];
  for (const w of wl) {
    const wh = cyl(0.055, 0.055, 0.04, tire, w.x, 0.055, w.z, 12); wh.rotation.z = Math.PI / 2; g.add(wh); wheels.push(wh);
    g.add(cyl(0.012, 0.012, 0.06, metal, w.x, 0.085, w.z, 6));
  }
  // handle
  const red = mat(o.handle ?? 0xd62d2d, { rough: 0.45 });
  const hl = P(0.3, 1.02, -0.52), hr = P(-0.3, 1.02, -0.52);
  g.add(bar(hl, hr, 0.022, red, 8), bar(BTL, hl, 0.012, metal), bar(BTR, hr, 0.012, metal));
  g.add(box(0.12, 0.05, 0.004, mat(o.handle ?? 0xd62d2d), 0, 0.88, -0.425)); // logo plate
  g.userData = { handle: P(0, 1.02, -0.52), wheels, basket };
  return g;
}

export function fillCart(cart, o = {}) {
  const r = rng(o.seed ?? 5);
  const g = new THREE.Group();
  const items = [];
  const n = o.count ?? 10;
  for (let i = 0; i < n; i++) {
    const w = range(r, 0.14, 0.24), h = range(r, 0.16, 0.34), d = range(r, 0.08, 0.18);
    const x = range(r, -0.15, 0.15), z = range(r, -0.3, 0.32);
    const layer = o.pile ? Math.floor(i / 7) : 0;
    const y = 0.56 + h / 2 + layer * 0.22 + (o.pile && layer > 1 ? 0.05 : 0);
    const shrink = o.pile ? Math.max(0.35, 1 - layer * 0.18) : 1;
    items.push({ x: x * shrink, y, z: z * shrink, w, h, d, ry: range(r, -0.4, 0.4), rz: o.pile && layer > 1 ? range(r, -0.2, 0.2) : 0, color: pick(r, PRODUCT_COLORS) });
  }
  g.add(instanced(new THREE.BoxGeometry(1, 1, 1), productMat(), items));
  // a couple of cans / jugs
  const cans = [];
  for (let i = 0; i < Math.ceil(n / 4); i++) cans.push({ x: range(r, -0.15, 0.15), y: 0.62, z: range(r, -0.3, 0.3), w: 0.1, h: 0.14, d: 0.1, color: pick(r, PRODUCT_COLORS) });
  g.add(instanced(new THREE.CylinderGeometry(0.5, 0.5, 1, 10), productMat(), cans));
  if (o.jug) { const j = rbox(0.16, 0.26, 0.12, mat(0xf7f7f2), -0.1, 0.7, 0.18, 0.03); j.add(cyl(0.025, 0.025, 0.04, mat(0x2e7dd1), 0, 0.15, 0)); g.add(j); }
  cart.add(g);
  return g;
}

export function makeBaguette() {
  const g = new THREE.Group();
  const b = new THREE.Mesh(new THREE.CapsuleGeometry(0.036, 0.6, 3, 7), mat(0xd29a4c));
  b.castShadow = true; g.add(b);
  for (let i = 0; i < 4; i++) { const s = box(0.03, 0.06, 0.012, mat(0xf0d6a4), 0, -0.21 + i * 0.14, 0.031); s.rotation.z = 0.6; g.add(s); }
  return g;
}

export function makePizzaBox() {
  const top = canvasTex(512, 512, (g, w, h) => {
    g.fillStyle = '#1f4fa8'; g.fillRect(0, 0, w, h);
    g.fillStyle = '#f2c13a'; g.fillRect(0, h * 0.78, w, h * 0.22);
    g.fillStyle = '#e8b25c'; g.beginPath(); g.arc(w * 0.5, h * 0.45, w * 0.33, 0, TAU); g.fill();
    g.fillStyle = '#d63a22'; g.beginPath(); g.arc(w * 0.5, h * 0.45, w * 0.28, 0, TAU); g.fill();
    g.fillStyle = '#f7e3a1';
    for (const [x, y] of [[0.4, 0.35], [0.6, 0.4], [0.45, 0.55], [0.58, 0.58], [0.33, 0.48], [0.66, 0.3]]) { g.beginPath(); g.arc(w * x, h * y, w * 0.035, 0, TAU); g.fill(); }
    g.fillStyle = '#8f1d14';
    for (const [x, y] of [[0.5, 0.3], [0.38, 0.6], [0.63, 0.5], [0.5, 0.47]]) { g.beginPath(); g.arc(w * x, h * y, w * 0.04, 0, TAU); g.fill(); }
    g.fillStyle = '#ffffff'; g.textAlign = 'center'; g.textBaseline = 'middle';
    fitFont(g, 'FROZEN PIZZA', w * 0.86, 70); g.fillText('FROZEN PIZZA', w / 2, h * 0.89);
  });
  const side = mat(0x1f4fa8);
  const ms = [side, side, new THREE.MeshStandardMaterial({ map: top, roughness: 0.6 }), side, side, side];
  const m = new THREE.Mesh(new THREE.BoxGeometry(0.4, 0.045, 0.4), ms);
  m.castShadow = m.receiveShadow = true;
  return m;
}

export function makeChicken() {
  const g = new THREE.Group();
  const brown = mat(0xb5652a, { rough: 0.5 });
  const body = new THREE.Mesh(new THREE.SphereGeometry(0.12, 9, 7), brown); body.scale.set(1, 0.75, 1.25); g.add(body);
  for (const s of [1, -1]) { const l = bar(new THREE.Vector3(s * 0.06, 0, 0.08), new THREE.Vector3(s * 0.11, 0.08, 0.2), 0.032, brown); g.add(l); g.add(cyl(0.012, 0.012, 0.05, mat(0xf3ead8), s * 0.12, 0.1, 0.22)); }
  const belt = box(0.3, 0.02, 0.05, mat(0x222222), 0, 0.06, 0.02); g.add(belt);
  return shadowy(g);
}

export function makeCoupons() {
  const tex = canvasTex(256, 128, (g, w, h) => {
    g.fillStyle = '#fff6b8'; g.fillRect(0, 0, w, h);
    g.setLineDash([8, 6]); g.strokeStyle = '#555'; g.lineWidth = 4; g.strokeRect(6, 6, w - 12, h - 12);
    g.fillStyle = '#d32f2f'; g.textAlign = 'center'; g.textBaseline = 'middle'; fitFont(g, '12% OFF', w * 0.8, 64); g.fillText('12% OFF', w / 2, h / 2);
  });
  const g = new THREE.Group();
  for (let i = 0; i < 3; i++) {
    const p = new THREE.Mesh(new THREE.PlaneGeometry(0.16, 0.08), new THREE.MeshStandardMaterial({ map: tex, side: THREE.DoubleSide, roughness: 0.8 }));
    p.position.set(i * 0.012, i * 0.004, -i * 0.01); p.rotation.z = (i - 1) * 0.12; p.castShadow = true; g.add(p);
  }
  return g;
}

// ---------------- Mobility scooter ----------------
export function makeScooter(color = 0xc62828) {
  const g = new THREE.Group();
  const body = mat(color, { rough: 0.35, metal: 0.2 });
  const dark = mat(0x222222, { rough: 0.6 });
  g.add(rbox(0.52, 0.1, 1.05, body, 0, 0.17, 0, 0.04));
  g.add(rbox(0.5, 0.26, 0.34, body, 0, 0.3, 0.42, 0.06));
  for (const [x, z] of [[0.24, -0.38], [-0.24, -0.38], [0.2, 0.42], [-0.2, 0.42]]) { const w = cyl(0.1, 0.1, 0.07, dark, x, 0.1, z, 12); w.rotation.z = Math.PI / 2; g.add(w); }
  g.add(cyl(0.035, 0.035, 0.32, mat(0x8a8a8a, { metal: 0.6, rough: 0.3 }), 0, 0.36, -0.15));
  g.add(rbox(0.5, 0.12, 0.46, dark, 0, 0.56, -0.15, 0.05));
  g.add(rbox(0.46, 0.42, 0.1, dark, 0, 0.8, -0.38, 0.05));
  for (const s of [1, -1]) g.add(rbox(0.06, 0.05, 0.36, dark, s * 0.26, 0.72, -0.15, 0.02));
  const tiller = bar(new THREE.Vector3(0, 0.36, 0.5), new THREE.Vector3(0, 0.95, 0.32), 0.035, body);
  g.add(tiller);
  g.add(bar(new THREE.Vector3(0.24, 0.97, 0.3), new THREE.Vector3(-0.24, 0.97, 0.3), 0.022, dark));
  const basket = rbox(0.34, 0.2, 0.24, mat(0x9a9a9a, { metal: 0.5, rough: 0.4 }), 0, 0.84, 0.5, 0.02); g.add(basket);
  const lamp = cyl(0.04, 0.04, 0.02, glow(0xfff6cc), 0, 0.45, 0.6, 10); lamp.rotation.x = Math.PI / 2; g.add(lamp);
  g.userData = { seatY: 0.62, basket };
  return shadowy(g);
}

// ---------------- Checkout lane ----------------
export function makeLane(num, o = {}) {
  const g = new THREE.Group();
  const counterM = mat(o.counter ?? 0x3c6e8f, { rough: 0.5 });
  const topM = mat(0xd8d8d0, { rough: 0.4 });
  // counter runs along z from -1.4 to +1.2 at x=0 (customer walkway is at x = -0.95)
  g.add(rbox(0.78, 0.86, 2.6, counterM, 0, 0.43, -0.1, 0.03));
  g.add(box(0.82, 0.04, 2.64, topM, 0, 0.88, -0.1));
  const beltTex = canvasTex(64, 256, (c, w, h) => { c.fillStyle = '#222'; c.fillRect(0, 0, w, h); c.fillStyle = '#3a3a3a'; for (let i = 0; i < 16; i++) c.fillRect(0, i * 16, w, 6); }, { repeat: [1, 6] });
  const belt = new THREE.Mesh(new THREE.PlaneGeometry(0.56, 1.7), new THREE.MeshStandardMaterial({ map: beltTex, roughness: 0.9 }));
  belt.rotation.x = -Math.PI / 2; belt.position.set(0, 0.905, -0.55); belt.receiveShadow = true; g.add(belt);
  // scanner
  g.add(box(0.5, 0.012, 0.36, mat(0x111111, { rough: 0.15, metal: 0.4 }), 0, 0.906, 0.55));
  const laserM = glow(0xff2a2a);
  const laser = new THREE.Mesh(new THREE.PlaneGeometry(0.4, 0.02), laserM); laser.rotation.x = -Math.PI / 2; laser.position.set(0, 0.914, 0.55); g.add(laser);
  // register
  const reg = new THREE.Group(); reg.position.set(0.18, 0.9, 0.95); g.add(reg);
  reg.add(rbox(0.36, 0.14, 0.32, mat(0x2b2b2b), 0, 0.07, 0, 0.02));
  reg.add(cyl(0.025, 0.025, 0.3, mat(0x555555), 0, 0.29, 0));
  const scr = screenTex({ text: o.screen ?? 'WELCOME' });
  const screenMesh = new THREE.Mesh(new THREE.PlaneGeometry(0.34, 0.2), glow(0xffffff, { map: scr }));
  const screenBox = rbox(0.38, 0.24, 0.05, mat(0x1e1e1e), 0, 0.5, 0, 0.015); reg.add(screenBox);
  screenMesh.position.set(0, 0.5, -0.027); screenMesh.rotation.y = Math.PI; reg.add(screenMesh); // faces the customer walkway side (-z)
  reg.rotation.y = Math.PI / 2;
  // lane light pole + number sign
  const pole = cyl(0.035, 0.035, 2.3, mat(0x9a9a9a, { metal: 0.6, rough: 0.35 }), -0.3, 1.15, -1.3); g.add(pole);
  const onTex = signTex(String(num), { w: 256, h: 256, bg: '#e8262b', fg: '#ffffff' });
  const offTex = signTex(String(num), { w: 256, h: 256, bg: '#3a3a3a', fg: '#6b6b6b' });
  const onMat = glow(0xffffff, { map: onTex }), offMat = new THREE.MeshStandardMaterial({ map: offTex, roughness: 0.6 });
  const light = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.42, 0.42), offMat); light.position.set(-0.3, 2.45, -1.3); g.add(light);
  const setOpen = (on) => { light.material = on ? onMat : offMat; };
  setOpen(!!o.open);
  if (!o.open && o.closedSign !== false) {
    const cs = sign('CLOSED', 0.42, 0.18, { bg: '#ffffff', fg: '#d32f2f', border: '#d32f2f', w: 512, h: 220 });
    cs.position.set(0, 1.0, -0.6); cs.rotation.y = -Math.PI / 2; g.add(cs);
    const back = cs.clone(); back.rotation.y = Math.PI / 2; back.position.x += 0.002; g.add(back);
  }
  g.userData = { beltTex, laserM, screen: scr, setOpen, light };
  return shadowy(g);
}

// Small candy/gum rack (faces -x toward the walkway when placed with rotation.y = -PI/2)
export function makeGumRack(seed = 1) {
  const g = new THREE.Group();
  const r = rng(seed);
  g.add(rbox(0.6, 1.25, 0.32, mat(0x2d2d2d), 0, 0.62, 0, 0.02));
  const items = [];
  for (let lv = 0; lv < 5; lv++) for (let i = 0; i < 6; i++) {
    items.push({ x: -0.24 + i * 0.096, y: 0.3 + lv * 0.21, z: 0.17, w: 0.08, h: 0.12, d: 0.04, color: pick(r, [0x00c853, 0xff1744, 0xffea00, 0x2979ff, 0xff9100, 0xd500f9, 0x00e5ff, 0xffffff]) });
  }
  g.add(instanced(new THREE.BoxGeometry(1, 1, 1), productMat(), items));
  const s = sign('GUM', 0.5, 0.16, { bg: '#ffeb3b', fg: '#c2185b' }); s.position.set(0, 1.36, 0.0); g.add(s);
  const b = s.clone(); b.rotation.y = Math.PI; g.add(b);
  return shadowy(g);
}

// ---------------- Shelving ----------------
// One face of a gondola, length along z, facing +x. kind: mixed | cereal | snacks
export function makeShelfFace(length, kind = 'mixed', seed = 1) {
  const g = new THREE.Group();
  const r = rng(seed);
  const shelfM = mat(0xeeeeea, { rough: 0.5 });
  const levels = [0.12, 0.52, 0.92, 1.32, 1.72];
  const boxes = [], cans = [];
  const colors = kind === 'cereal' ? [0xffc107, 0xe53935, 0x1e88e5, 0xff7043, 0x7cb342, 0xab47bc, 0xfdd835, 0x26c6da] : PRODUCT_COLORS;
  for (const ly of levels) {
    g.add(box(0.5, 0.03, length, shelfM, 0.25, ly, 0));
    const strip = box(0.01, 0.05, length, mat(0xfff59d), 0.505, ly + 0.01, 0); strip.castShadow = false; g.add(strip);
    let z = -length / 2 + 0.05;
    while (z < length / 2 - 0.1) {
      const isCan = kind === 'mixed' && r() < 0.3;
      const w = kind === 'cereal' ? range(r, 0.2, 0.28) : isCan ? 0.1 : range(r, 0.1, 0.24);
      const h = kind === 'cereal' ? range(r, 0.3, 0.36) : isCan ? range(r, 0.12, 0.18) : range(r, 0.14, 0.32);
      const color = pick(r, colors);
      const run = Math.floor(range(r, 2, 6));
      for (let k = 0; k < run && z < length / 2 - 0.1; k++) {
        const item = { x: 0.3, y: ly + 0.015 + h / 2, z: z + w / 2, w: kind === 'cereal' ? 0.09 : 0.3, h, d: w, color };
        if (isCan) cans.push({ ...item, w: 0.1, d: 0.1 }); else boxes.push(item);
        z += w + 0.012;
      }
      z += range(r, 0.0, 0.05);
    }
  }
  if (boxes.length) g.add(instanced(new THREE.BoxGeometry(1, 1, 1), productMat(), boxes));
  if (cans.length) g.add(instanced(new THREE.CylinderGeometry(0.5, 0.5, 1, 10), productMat(), cans));
  return g;
}
export function makeGondola(length, kindL, kindR, seed) {
  const g = new THREE.Group();
  g.add(box(0.12, 2.05, length, mat(0xd9d4c8, { rough: 0.7 }), 0, 1.02, 0));
  g.add(box(1.0, 0.12, length, mat(0xbfbab0), 0, 0.06, 0));
  for (const s of [-1, 1]) g.add(box(1.02, 2.1, 0.06, mat(0xcfcac0), 0, 1.05, s * length / 2));
  const a = makeShelfFace(length, kindR, seed); g.add(a);
  const b = makeShelfFace(length, kindL, seed + 101); b.rotation.y = Math.PI; g.add(b);
  return g;
}
export function makeFreezerFace(length, seed = 1) {
  const g = new THREE.Group();
  const r = rng(seed);
  const frame = mat(0xcfd6dc, { metal: 0.6, rough: 0.3 });
  g.add(box(0.7, 2.3, length, mat(0xe9eef2), 0.15, 1.15, 0));
  const inner = new THREE.Mesh(new THREE.PlaneGeometry(length, 2.0), glow(0xdff3ff)); inner.rotation.y = Math.PI / 2; inner.position.set(0.32, 1.15, 0); g.add(inner);
  const items = [];
  for (let lv = 0; lv < 5; lv++) {
    g.add(box(0.36, 0.02, length, mat(0xbfd0dd, { metal: 0.4, rough: 0.4 }), 0.52, 0.3 + lv * 0.38, 0));
    for (let z = -length / 2 + 0.1; z < length / 2 - 0.15; z += 0.24) items.push({ x: 0.5, y: 0.38 + lv * 0.38, z, w: 0.26, h: range(r, 0.1, 0.24), d: 0.2, color: pick(r, [0x1565c0, 0x42a5f5, 0xe53935, 0xffffff, 0x00acc1, 0xfdd835, 0x7e57c2]) });
  }
  g.add(instanced(new THREE.BoxGeometry(1, 1, 1), productMat(), items));
  const doors = Math.round(length / 0.8);
  for (let i = 0; i <= doors; i++) g.add(box(0.05, 2.1, 0.05, frame, 0.7, 1.15, -length / 2 + (i * length) / doors));
  g.add(box(0.06, 0.08, length, frame, 0.7, 0.12, 0), box(0.06, 0.08, length, frame, 0.7, 2.2, 0));
  const glass = new THREE.Mesh(new THREE.PlaneGeometry(length, 2.06), new THREE.MeshStandardMaterial({ color: 0xbfe3ff, roughness: 0.05, metalness: 0.1, transparent: true, opacity: 0.22, depthWrite: false }));
  glass.rotation.y = Math.PI / 2; glass.position.set(0.71, 1.15, 0); glass.userData.noAO = true; glass.castShadow = false; g.add(glass);
  return g;
}

// ---------------- Vehicles / nature ----------------
export function makeCar(color = 0x3f7fd9, seed = 1) {
  const g = new THREE.Group();
  const body = mat(color, { rough: 0.35, metal: 0.25 });
  const glass = mat(0x223344, { rough: 0.15, metal: 0.4 });
  g.add(rbox(1.8, 0.62, 4.2, body, 0, 0.55, 0, 0.12));
  const cab = rbox(1.56, 0.56, 2.2, glass, 0, 1.12, -0.25, 0.14); g.add(cab);
  g.add(rbox(1.6, 0.06, 2.0, body, 0, 1.42, -0.25, 0.03));
  const tire = mat(0x1a1a1a, { rough: 0.8 });
  for (const [x, z] of [[0.86, 1.35], [-0.86, 1.35], [0.86, -1.35], [-0.86, -1.35]]) { const w = cyl(0.36, 0.36, 0.26, tire, x, 0.36, z, 12); w.rotation.z = Math.PI / 2; g.add(w); }
  for (const s of [1, -1]) { g.add(box(0.36, 0.14, 0.04, glow(0xfff8e0), s * 0.6, 0.62, 2.1)); g.add(box(0.36, 0.14, 0.04, glow(0xff3030), s * 0.6, 0.66, -2.1)); }
  return shadowy(g);
}
export function makeTree(seed = 1, scale = 1) {
  const r = rng(seed);
  const g = new THREE.Group();
  g.add(cyl(0.12, 0.16, 1.6, mat(0x7a5232), 0, 0.8, 0, 7));
  const leaf = mat(pick(r, [0x3f9b3f, 0x4caf50, 0x2e7d32, 0x5aa83a]));
  for (let i = 0; i < 4; i++) {
    const m = new THREE.Mesh(new THREE.IcosahedronGeometry(range(r, 0.7, 1.0), 0), leaf);
    m.position.set(range(r, -0.5, 0.5), 2.0 + range(r, 0, 0.8), range(r, -0.5, 0.5)); g.add(m);
  }
  g.scale.setScalar(scale);
  return shadowy(g);
}
export function makePalm(seed = 1, height = 6) {
  const r = rng(seed);
  const g = new THREE.Group();
  const trunkM = mat(0x9c7a4f);
  let p = new THREE.Vector3(0, 0, 0);
  const lean = range(r, 0.05, 0.12), dir = range(r, 0, TAU);
  const segs = 7;
  for (let i = 0; i < segs; i++) {
    const q = p.clone().add(new THREE.Vector3(Math.cos(dir) * lean * (i + 1) * 0.35, height / segs, Math.sin(dir) * lean * (i + 1) * 0.35));
    g.add(bar(p, q, 0.17 - i * 0.012, trunkM, 7));
    p = q;
  }
  const leafM = mat(0x3fa34d, { side: THREE.DoubleSide });
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * TAU + range(r, -0.2, 0.2);
    const f = new THREE.Mesh(new THREE.ConeGeometry(0.35, 2.6, 4, 1), leafM);
    f.scale.set(1, 1, 0.18);
    f.position.copy(p).add(new THREE.Vector3(Math.cos(a) * 1.1, -0.35, Math.sin(a) * 1.1));
    f.rotation.set(0, -a, 0); f.rotateZ(-Math.PI / 2 - 0.35);
    g.add(f);
  }
  g.add(new THREE.Mesh(new THREE.IcosahedronGeometry(0.28, 0), mat(0x6b4a2a))).position.copy(p);
  return shadowy(g);
}
export function makeCloud(seed = 1, scale = 1) {
  const r = rng(seed);
  const g = new THREE.Group();
  const m = mat(0xffffff, { rough: 1 });
  for (let i = 0; i < 5; i++) {
    const s = new THREE.Mesh(new THREE.IcosahedronGeometry(range(r, 1.2, 2.2), 0), m);
    s.position.set(i * 1.6 - 3.2 + range(r, -0.4, 0.4), range(r, -0.3, 0.6), range(r, -0.6, 0.6)); s.scale.y = 0.65; g.add(s);
  }
  g.scale.setScalar(scale);
  return g;
}
export function makeLampPost(h = 6) {
  const g = new THREE.Group();
  const m = mat(0x5f6368, { metal: 0.5, rough: 0.4 });
  g.add(cyl(0.08, 0.1, h, m, 0, h / 2, 0, 8));
  g.add(box(0.12, 0.1, 1.4, m, 0, h, 0.6));
  g.add(box(0.4, 0.12, 0.6, mat(0xeeeeee), 0, h - 0.08, 1.2));
  return shadowy(g);
}
export function makeBassinet(name, blanket = 0x9cc9f2) {
  const g = new THREE.Group();
  const frame = mat(0xe0e0e0, { metal: 0.5, rough: 0.3 });
  g.add(cyl(0.03, 0.03, 0.75, frame, 0, 0.38, 0, 8));
  g.add(rbox(0.6, 0.06, 0.4, frame, 0, 0.08, 0, 0.02));
  g.add(rbox(0.66, 0.04, 0.44, frame, 0, 0.76, 0, 0.02));
  const tub = new THREE.Mesh(new THREE.BoxGeometry(0.64, 0.3, 0.42), new THREE.MeshStandardMaterial({ color: 0xeaf6ff, transparent: true, opacity: 0.45, roughness: 0.1, depthWrite: false }));
  tub.position.y = 0.93; tub.userData.noAO = true; g.add(tub);
  g.add(box(0.6, 0.06, 0.38, mat(blanket), 0, 0.81, 0));
  const card = sign(name, 0.6, 0.16, { bg: '#ffffff', fg: '#1a3d7c', border: '#7fb2f0', w: 768, h: 205 });
  card.position.set(0, 1.0, 0.215); g.add(card);
  g.userData.card = card;
  return shadowy(g);
}

// Water splash: ballistic droplets + expanding foam ring. update(dt) with dt = seconds since impact.
export function makeSplash(n = 46, seed = 3) {
  const g = new THREE.Group();
  const r = rng(seed);
  const m = mat(0xf4fbff, { rough: 0.25 });
  const drops = [];
  for (let i = 0; i < n; i++) {
    const d = new THREE.Mesh(new THREE.IcosahedronGeometry(range(r, 0.07, 0.24), 0), m);
    const a = r() * TAU, sp = range(r, 1.2, 4.8);
    d.userData.v = new THREE.Vector3(Math.cos(a) * sp, range(r, 4, 10.5), Math.sin(a) * sp);
    d.castShadow = true; g.add(d); drops.push(d);
  }
  const ringM = new THREE.MeshStandardMaterial({ color: 0xeef8ff, roughness: 0.4, transparent: true, opacity: 0.9, side: THREE.DoubleSide, depthWrite: false });
  const ring = new THREE.Mesh(new THREE.RingGeometry(0.7, 1.25, 24), ringM); ring.rotation.x = -Math.PI / 2; ring.position.y = 0.05; g.add(ring);
  g.userData.update = (dt) => {
    g.visible = dt >= 0 && dt < 1.8;
    if (!g.visible) return;
    for (const d of drops) {
      const v = d.userData.v;
      d.position.set(v.x * dt, v.y * dt - 4.9 * dt * dt, v.z * dt);
      d.visible = d.position.y > -0.3;
    }
    ring.scale.setScalar(1 + dt * 2.6); ringM.opacity = Math.max(0, 0.9 - dt * 0.55);
  };
  return g;
}
