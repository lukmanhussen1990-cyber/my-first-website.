// Christmas props + sets: houses, glowing bulb strings, dog, tree, ladder, power plant, jet, balloon,
// rocket, phone, outlet, snow, heavenly beam, night suburb and outer space.
import * as THREE from 'three';
import { mat, glow, PAL } from './materials.js';
import { canvasTex, signTex, noiseTex, fitFont } from './textures.js';
import { box, rbox, cyl, bar, sign, instanced, shadowy, makeTree as makeLeafTree, makeCloud } from './props.js';
import { rng, range, pick, TAU, clamp, smooth, lerp } from './util.js';

const BULB_COLORS = [0xff2a2a, 0x2aff4a, 0x2a7bff, 0xffd02a, 0xff7a1a, 0xff4adf, 0xffffff];
const BULB_GEO = new THREE.IcosahedronGeometry(1, 0);

// ---------- glowing bulbs (instanced, HDR colors so bloom picks them up) ----------
export function makeBulbs(points, o = {}) {
  const r = rng(o.seed ?? 3);
  const size = o.size ?? 0.06;
  const m = new THREE.MeshBasicMaterial({ color: 0xffffff, toneMapped: false });
  const im = new THREE.InstancedMesh(BULB_GEO, m, Math.max(1, points.length));
  const m4 = new THREE.Matrix4(), c = new THREE.Color();
  const base = [], phase = [];
  points.forEach((p, i) => {
    im.setMatrixAt(i, m4.makeScale(size, size, size).setPosition(p));
    const col = new THREE.Color(o.color ?? pick(r, o.colors ?? BULB_COLORS));
    base.push(col); phase.push(r() * TAU);
    im.setColorAt(i, col);
  });
  if (!points.length) im.count = 0;
  im.castShadow = false; im.receiveShadow = false; im.userData.noAO = true;
  // level: 0 off .. 1 on (>1 = extra bright). sweep: 0..1 fraction lit in order. twinkle at time t.
  im.userData.set = (level = 1, t = 0, sweep = 1, twinkle = 0.25) => {
    const n = points.length;
    for (let i = 0; i < n; i++) {
      const lit = i / n <= sweep ? 1 : 0;
      const tw = 1 - twinkle + twinkle * (0.5 + 0.5 * Math.sin(t * 6 + phase[i]));
      const k = lit ? level * 1.35 * tw : 0.1;
      im.setColorAt(i, c.copy(base[i]).multiplyScalar(k));
    }
    im.instanceColor.needsUpdate = true;
  };
  im.userData.set(1);
  return im;
}

// Points along a polyline, every `step` metres.
export function alongPath(pts, step = 0.3) {
  const out = [];
  for (let i = 0; i < pts.length - 1; i++) {
    const a = pts[i], b = pts[i + 1], len = a.distanceTo(b), n = Math.max(1, Math.round(len / step));
    for (let k = 0; k < n; k++) out.push(a.clone().lerp(b, k / n));
  }
  out.push(pts[pts.length - 1].clone());
  return out;
}
// Grid of points on a quad a-b-c-d.
export function onQuad(a, b, c, d, step = 0.35, lift = 0.05, normal = null) {
  const out = [];
  const nu = Math.max(1, Math.round(a.distanceTo(b) / step)), nv = Math.max(1, Math.round(a.distanceTo(d) / step));
  const n = normal ?? new THREE.Vector3().subVectors(b, a).cross(new THREE.Vector3().subVectors(d, a)).normalize();
  for (let i = 0; i <= nu; i++) for (let j = 0; j <= nv; j++) {
    const u = i / nu, v = j / nv;
    const p = a.clone().lerp(b, u).lerp(d.clone().lerp(c, u), v).addScaledVector(n, lift);
    out.push(p);
  }
  return out;
}

// ---------- house ----------
export function makeHouse(o = {}) {
  const g = new THREE.Group();
  const w = o.w ?? 7, d = o.d ?? 6, h = o.h ?? 3.2, rh = o.rh ?? 2.2;
  const wall = mat(o.wall ?? 0xd8c7a3), trim = mat(o.trim ?? 0xf3efe6), roofM = mat(o.roof ?? 0x5b4a43);
  g.add(box(w, h, d, wall, 0, h / 2, 0));
  const tri = new THREE.Shape(); tri.moveTo(-d / 2, 0); tri.lineTo(d / 2, 0); tri.lineTo(0, rh); tri.closePath();
  const gg = new THREE.ExtrudeGeometry(tri, { depth: w, bevelEnabled: false }); gg.rotateY(Math.PI / 2); gg.translate(-w / 2, h, 0);
  const gable = new THREE.Mesh(gg, wall); gable.castShadow = gable.receiveShadow = true; g.add(gable);
  const slope = Math.atan2(rh, d / 2), sl = Math.hypot(rh, d / 2) + 0.45;
  for (const s of [1, -1]) {
    const r = box(w + 0.5, 0.16, sl, roofM, 0, h + rh / 2 + 0.08, s * (d / 4 + 0.1));
    r.rotation.x = s * slope; g.add(r);
  }
  g.add(box(w + 0.55, 0.14, 0.22, trim, 0, h + rh + 0.05, 0));
  g.add(box(0.7, 1.6, 0.7, mat(0x8a4a3a), w * 0.28, h + rh * 0.7, -d * 0.18));
  // windows (front) + door
  const winOn = glow(0xffd28a), winOff = mat(0x1d2433, { rough: 0.2, metal: 0.3 });
  const wins = [];
  for (const [x, y] of [[-w * 0.3, h * 0.55], [w * 0.3, h * 0.55], [0, h + rh * 0.38]]) {
    const wm = new THREE.Mesh(new THREE.PlaneGeometry(1.1, 1.0), winOff); wm.position.set(x, y, d / 2 + 0.02); g.add(wm); wins.push(wm);
    g.add(box(1.3, 0.1, 0.1, trim, x, y - 0.55, d / 2 + 0.05), box(1.3, 0.1, 0.1, trim, x, y + 0.55, d / 2 + 0.05), box(0.08, 1.1, 0.08, trim, x, y, d / 2 + 0.05));
  }
  g.add(box(1.1, 2.1, 0.12, mat(o.door ?? 0x7a2e2e), 0, 1.05, d / 2 + 0.02));
  g.add(box(1.8, 0.2, 1.0, mat(0x9a9a96), 0, 0.1, d / 2 + 0.5));
  // light paths (front eave, ridge, rakes, corners, door frame)
  const P = (x, y, z) => new THREE.Vector3(x, y, z);
  const eave = [P(-w / 2 - 0.2, h + 0.05, d / 2 + 0.25), P(w / 2 + 0.2, h + 0.05, d / 2 + 0.25)];
  const rakeL = [P(-w / 2 - 0.25, h + 0.1, d / 2 + 0.3), P(-w / 2 - 0.25, h + rh + 0.1, 0), P(-w / 2 - 0.25, h + 0.1, -d / 2 - 0.3)];
  const rakeR = rakeL.map((p) => P(-p.x, p.y, p.z));
  const ridge = [P(-w / 2 - 0.2, h + rh + 0.2, 0), P(w / 2 + 0.2, h + rh + 0.2, 0)];
  const corners = [[P(-w / 2 - 0.03, 0.1, d / 2 + 0.03), P(-w / 2 - 0.03, h, d / 2 + 0.03)], [P(w / 2 + 0.03, 0.1, d / 2 + 0.03), P(w / 2 + 0.03, h, d / 2 + 0.03)]];
  const doorF = [P(-0.65, 0.1, d / 2 + 0.1), P(-0.65, 2.25, d / 2 + 0.1), P(0.65, 2.25, d / 2 + 0.1), P(0.65, 0.1, d / 2 + 0.1)];
  // front roof slope quad (for full coverage)
  const roofQuad = [P(-w / 2 - 0.2, h + 0.08, d / 2 + 0.3), P(w / 2 + 0.2, h + 0.08, d / 2 + 0.3), P(w / 2 + 0.2, h + rh + 0.12, 0), P(-w / 2 - 0.2, h + rh + 0.12, 0)];
  g.userData = { w, d, h, rh, wins, winOn, winOff, eave, rakeL, rakeR, ridge, corners, doorF, roofQuad,
    setWindows(on) { for (const m of wins) m.material = on ? winOn : winOff; } };
  return shadowy(g);
}

// Decorate a house: returns { basic, full, outline } bulb meshes (children of the house).
export function decorate(house, seed = 1) {
  const u = house.userData;
  const basic = makeBulbs([...alongPath(u.eave, 0.32)], { seed, size: 0.055 });
  const outline = makeBulbs([...alongPath(u.rakeL, 0.32), ...alongPath(u.rakeR, 0.32), ...alongPath(u.ridge, 0.32),
    ...u.corners.flatMap((c) => alongPath(c, 0.3)), ...alongPath(u.doorF, 0.25)], { seed: seed + 1, size: 0.055 });
  const [a, b, c, d] = u.roofQuad;
  const full = makeBulbs(onQuad(a, b, c, d, 0.32, 0.12), { seed: seed + 2, size: 0.07 });
  house.add(basic, outline, full);
  return { basic, outline, full };
}

// ---------- characters' extras ----------
export function makeBeanie(ch, color = 0xc62828) {
  const g = new THREE.Group();
  const cap = new THREE.Mesh(new THREE.SphereGeometry(0.142, 11, 7, 0, TAU, 0, 1.45), mat(color)); cap.scale.set(0.95, 1.05, 1.05); cap.position.y = 0.025;
  const band = new THREE.Mesh(new THREE.CylinderGeometry(0.138, 0.138, 0.06, 12), mat(0xf3efe6)); band.position.y = 0.0; band.scale.set(0.95, 1, 1.05);
  const pom = new THREE.Mesh(new THREE.IcosahedronGeometry(0.045, 0), mat(0xf3efe6)); pom.position.y = 0.175;
  g.add(cap, band, pom); g.position.y = 0.095; g.rotation.x = -0.1;
  ch.faceRoot.add(shadowy(g));
  return g;
}

export function makeDog() {
  const g = new THREE.Group();
  const fur = mat(0xc08a4e), dark = mat(0x3a2414), ink = mat(0x111111);
  const body = rbox(0.34, 0.3, 0.55, fur, 0, 0.42, 0, 0.06); body.rotation.x = -0.5; g.add(body);
  const head = new THREE.Group(); head.position.set(0, 0.78, 0.18); g.add(head);
  head.add(rbox(0.28, 0.26, 0.28, fur, 0, 0, 0, 0.06), rbox(0.15, 0.12, 0.16, fur, 0, -0.05, 0.18, 0.04), rbox(0.06, 0.05, 0.04, ink, 0, -0.01, 0.27, 0.02));
  for (const s of [1, -1]) {
    const ear = rbox(0.08, 0.16, 0.05, dark, s * 0.13, 0.08, -0.02, 0.02); ear.rotation.z = s * 0.35; head.add(ear);
    head.add(rbox(0.035, 0.035, 0.02, ink, s * 0.06, 0.04, 0.142, 0.01));
    const brow = rbox(0.06, 0.012, 0.012, dark, s * 0.06, 0.085, 0.142, 0.004); brow.rotation.z = -s * 0.35; head.add(brow); // worried brows
    g.add(rbox(0.08, 0.32, 0.08, fur, s * 0.1, 0.16, 0.2, 0.03));
    const hind = rbox(0.12, 0.16, 0.26, fur, s * 0.13, 0.1, -0.12, 0.04); g.add(hind);
  }
  const tail = rbox(0.05, 0.05, 0.22, fur, 0, 0.18, -0.36, 0.02); tail.rotation.x = 0.3; g.add(tail);
  // wrapped in lights
  const pts = [];
  for (let i = 0; i < 70; i++) { const a = i * 0.9, y = 0.2 + (i / 70) * 0.62; pts.push(new THREE.Vector3(Math.cos(a) * 0.21, y, Math.sin(a) * 0.3 - 0.02 + (y - 0.2) * 0.25)); }
  const lights = makeBulbs(pts, { seed: 9, size: 0.03 }); g.add(lights);
  g.userData = { head, lights };
  return shadowy(g);
}

export function makeXmasTree(height = 8) {
  const g = new THREE.Group();
  g.add(cyl(0.25, 0.32, 1.0, mat(0x5a3a22), 0, 0.5, 0, 8));
  const green = mat(0x1f6b3a), green2 = mat(0x25803f);
  const tiers = 5;
  for (let i = 0; i < tiers; i++) {
    const k = i / tiers, r = lerp(2.4, 0.6, k) * height / 8, hh = height * 0.32;
    const c = new THREE.Mesh(new THREE.ConeGeometry(r, hh, 8), i % 2 ? green : green2); c.position.y = 0.9 + k * height * 0.82 + hh / 2; c.castShadow = c.receiveShadow = true; g.add(c);
  }
  const pts = [];
  for (let i = 0; i < 160; i++) { const k = i / 160, a = i * 0.55, r = lerp(2.3, 0.3, k) * height / 8; pts.push(new THREE.Vector3(Math.cos(a) * r, 1.1 + k * height * 0.95, Math.sin(a) * r)); }
  const lights = makeBulbs(pts, { seed: 4, size: 0.07 }); g.add(lights);
  const sh = new THREE.Shape();
  for (let i = 0; i < 10; i++) { const a = (i / 10) * TAU + Math.PI / 2, r = i % 2 ? 0.22 : 0.5; i ? sh.lineTo(Math.cos(a) * r, Math.sin(a) * r) : sh.moveTo(Math.cos(a) * r, Math.sin(a) * r); }
  const star = new THREE.Mesh(new THREE.ExtrudeGeometry(sh, { depth: 0.12, bevelEnabled: false }), new THREE.MeshBasicMaterial({ color: new THREE.Color(1.6, 1.3, 0.35), toneMapped: false }));
  star.position.set(0, height + 1.25, -0.06); g.add(star);
  g.userData = { lights, star, top: height + 1.25 };
  return shadowy(g);
}

export function makeLadder(h = 5) {
  const g = new THREE.Group();
  const al = mat(0xc9ced4, { metal: 0.6, rough: 0.35 });
  for (const s of [1, -1]) g.add(box(0.07, h, 0.07, al, s * 0.24, h / 2, 0));
  for (let y = 0.3; y < h; y += 0.32) g.add(box(0.48, 0.05, 0.05, al, 0, y, 0));
  return shadowy(g);
}

export function makeCoolingTower() {
  const g = new THREE.Group();
  const pts = [];
  for (let i = 0; i <= 12; i++) { const y = (i / 12) * 26; const r = 9 - 3.6 * Math.sin((i / 12) * Math.PI * 0.85); pts.push(new THREE.Vector2(r, y)); }
  const t = new THREE.Mesh(new THREE.LatheGeometry(pts, 16), mat(0xb9b6ae, { side: THREE.DoubleSide })); t.castShadow = t.receiveShadow = true; g.add(t);
  const red = new THREE.Mesh(new THREE.IcosahedronGeometry(0.35, 0), new THREE.MeshBasicMaterial({ color: new THREE.Color(2, 0.15, 0.15), toneMapped: false })); red.position.set(7.0, 26.3, 0); g.add(red);
  const steam = [];
  const r = rng(5);
  for (let i = 0; i < 9; i++) { const s = new THREE.Mesh(new THREE.IcosahedronGeometry(range(r, 3.5, 6), 1), mat(0xe8eef6, { rough: 1 })); s.userData = { ph: r() * 4, x: range(r, -3, 3), z: range(r, -3, 3) }; g.add(s); steam.push(s); }
  g.userData = { red, update(t) { for (const s of steam) { const k = ((t * 0.25 + s.userData.ph) % 4) / 4; s.position.set(s.userData.x * (1 + k), 27 + k * 22, s.userData.z * (1 + k)); s.scale.setScalar(0.6 + k * 1.2); } red.visible = Math.sin(t * 5) > 0; } };
  return g;
}

export function makeJet() {
  const g = new THREE.Group();
  const white = mat(0xf2f4f7, { rough: 0.4, metal: 0.2 }), blue = mat(0x1f4fa8);
  const f = new THREE.Mesh(new THREE.CapsuleGeometry(1.4, 14, 4, 12), white); f.rotation.x = Math.PI / 2; f.castShadow = true; g.add(f);
  for (const s of [1, -1]) {
    const w = box(9, 0.3, 2.6, white, s * 5, -0.4, 0.8); w.rotation.y = s * 0.25; g.add(w);
    const e = cyl(0.6, 0.6, 2.2, mat(0x9aa3ad, { metal: 0.6 }), s * 3.8, -1.0, 1.6, 12); e.rotation.x = Math.PI / 2; g.add(e);
    const ht = box(3.2, 0.2, 1.4, white, s * 1.8, 0.6, -7.2); g.add(ht);
    const ll = new THREE.Mesh(new THREE.IcosahedronGeometry(0.25, 0), new THREE.MeshBasicMaterial({ color: new THREE.Color(1.8, 1.8, 1.5), toneMapped: false })); ll.position.set(s * 2.4, -0.6, 2.2); g.add(ll);
    g.add(cyl(0.12, 0.12, 1.4, mat(0x333333), s * 1.2, -2.1, 0.4, 6));
  }
  g.add(box(0.3, 3.2, 2.4, blue, 0, 2.2, -7.4));
  const stripe = new THREE.Mesh(new THREE.CylinderGeometry(1.42, 1.42, 12, 12, 1, true, -0.6, 1.2), blue); stripe.rotation.x = Math.PI / 2; stripe.rotation.y = Math.PI / 2; g.add(stripe);
  return shadowy(g);
}

export function makeBalloon() {
  const g = new THREE.Group();
  const prof = [];
  for (let i = 0; i <= 16; i++) { const k = i / 16; const y = k * 9; const r = Math.sin(k * Math.PI * 0.92 + 0.15) * 4.2 * (k < 0.15 ? 0.6 + k * 2.6 : 1); prof.push(new THREE.Vector2(Math.max(0.6, r), y)); }
  const tex = canvasTex(512, 256, (c, w, h) => { const cols = ['#d62828', '#f7c948', '#2a9d8f', '#ffffff']; for (let i = 0; i < 16; i++) { c.fillStyle = cols[i % 4]; c.fillRect((i * w) / 16, 0, w / 16 + 1, h); } });
  const env = new THREE.Mesh(new THREE.LatheGeometry(prof, 16), new THREE.MeshStandardMaterial({ map: tex, roughness: 0.6, flatShading: true }));
  env.position.y = 3.2; env.castShadow = true; g.add(env);
  g.add(rbox(1.4, 1.0, 1.4, mat(0x8a5a2b), 0, 0.5, 0, 0.08));
  for (const [x, z] of [[0.6, 0.6], [-0.6, 0.6], [0.6, -0.6], [-0.6, -0.6]]) g.add(bar(new THREE.Vector3(x, 1.0, z), new THREE.Vector3(x * 1.4, 3.4, z * 1.4), 0.02, mat(0x5a4632)));
  const flame = new THREE.Mesh(new THREE.ConeGeometry(0.25, 0.9, 8), new THREE.MeshBasicMaterial({ color: new THREE.Color(1.8, 1.0, 0.3), toneMapped: false })); flame.position.y = 2.3; g.add(flame);
  const pts = [];
  for (let i = 0; i < 360; i++) { const k = (i + 0.5) / 360, y = 3.2 + 0.6 + k * 8.2; const a = i * 2.39996; const p = prof[Math.min(16, Math.round(((y - 3.2) / 9) * 16))]; pts.push(new THREE.Vector3(Math.cos(a) * (p.x + 0.08), y, Math.sin(a) * (p.x + 0.08))); }
  const lights = makeBulbs(pts, { seed: 11, size: 0.12 }); g.add(lights);
  g.userData = { lights, flame };
  return shadowy(g);
}

export function makeRocket() {
  const g = new THREE.Group();
  const w = mat(0xf1f1f1, { rough: 0.4 }), red = mat(0xc62828);
  g.add(cyl(0.9, 0.9, 7, w, 0, 4.5, 0, 14));
  const nose = new THREE.Mesh(new THREE.ConeGeometry(0.9, 2.2, 14), red); nose.position.y = 9.1; g.add(nose);
  for (let i = 0; i < 4; i++) { const f = box(0.12, 1.6, 1.2, red, Math.cos((i * TAU) / 4) * 1.0, 1.6, Math.sin((i * TAU) / 4) * 1.0); f.rotation.y = -(i * TAU) / 4; g.add(f); }
  const flame = new THREE.Mesh(new THREE.ConeGeometry(0.85, 4.5, 12), new THREE.MeshBasicMaterial({ color: new THREE.Color(2.0, 1.1, 0.25), toneMapped: false })); flame.rotation.x = Math.PI; flame.position.y = -1.3; g.add(flame);
  const pts = [];
  for (let i = 0; i < 180; i++) { const k = i / 180; pts.push(new THREE.Vector3(Math.cos(i * 0.7) * 0.97, 1.2 + k * 7, Math.sin(i * 0.7) * 0.97)); }
  const lights = makeBulbs(pts, { seed: 13, size: 0.08 }); g.add(lights);
  g.userData = { flame, lights };
  return shadowy(g);
}

export function makePhone(caller = 'NASA') {
  const g = new THREE.Group();
  g.add(rbox(0.38, 0.78, 0.04, mat(0x111111, { rough: 0.3 }), 0, 0, 0, 0.04));
  const tex = canvasTex(380, 780, (c, w, h) => {
    const gr = c.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#1b2a4a'); gr.addColorStop(1, '#0b1020'); c.fillStyle = gr; c.fillRect(0, 0, w, h);
    c.fillStyle = '#9fb3d9'; c.textAlign = 'center'; c.font = '700 34px Montserrat'; c.fillText('incoming call', w / 2, 150);
    c.fillStyle = '#ffffff'; fitFont(c, caller, w * 0.8, 110); c.fillText(caller, w / 2, 270);
    c.beginPath(); c.arc(w / 2, 420, 70, 0, TAU); c.fillStyle = '#0b3d91'; c.fill(); c.fillStyle = '#ffffff'; c.font = '900 44px Montserrat'; c.fillText('NASA', w / 2, 436);
    for (const [x, col] of [[w * 0.27, '#e53935'], [w * 0.73, '#43a047']]) { c.beginPath(); c.arc(x, 650, 52, 0, TAU); c.fillStyle = col; c.fill(); }
  });
  const scr = new THREE.Mesh(new THREE.PlaneGeometry(0.34, 0.72), glow(0xbfbfbf, { map: tex, toneMapped: true })); scr.position.z = 0.022; g.add(scr);
  return g;
}

export function makeOutlet() {
  const g = new THREE.Group();
  g.add(rbox(0.32, 0.5, 0.08, mat(0xe9e6df), 0, 0, 0, 0.02));
  for (const y of [0.11, -0.11]) { g.add(rbox(0.2, 0.17, 0.02, mat(0xd5d1c8), 0, y, 0.045, 0.02)); for (const x of [-0.04, 0.04]) g.add(box(0.016, 0.05, 0.01, mat(0x111111), x, y + 0.01, 0.056)); }
  return shadowy(g);
}
export function makePlug(color = 0x1f7a3a, cordLen = 1.6) {
  const g = new THREE.Group();
  g.add(rbox(0.1, 0.12, 0.14, mat(color), 0, 0, 0, 0.02));
  for (const x of [-0.035, 0.035]) g.add(box(0.012, 0.035, 0.06, mat(0xd4af37, { metal: 0.8, rough: 0.3 }), x, 0, 0.09));
  const pts = [];
  for (let i = 0; i <= 12; i++) { const k = i / 12; pts.push(new THREE.Vector3(Math.sin(k * 3) * 0.08, -k * cordLen * 0.4, -0.07 - k * cordLen * 0.9)); }
  const cord = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 24, 0.016, 5), mat(color)); g.add(cord);
  return shadowy(g);
}

export function makeSparks(n = 40, seed = 2) {
  const g = new THREE.Group(), r = rng(seed);
  const m = new THREE.MeshBasicMaterial({ color: new THREE.Color(2, 1.6, 0.6), toneMapped: false });
  const parts = [];
  for (let i = 0; i < n; i++) { const s = new THREE.Mesh(new THREE.BoxGeometry(0.012, 0.012, 0.06), m); const a = r() * TAU, e = range(r, 0.2, 1.3); s.userData.v = new THREE.Vector3(Math.cos(a) * Math.cos(e), Math.sin(e), Math.sin(a) * Math.cos(e)).multiplyScalar(range(r, 1.2, 3)); g.add(s); parts.push(s); }
  g.userData.update = (dt) => { g.visible = dt >= 0 && dt < 0.6; for (const s of parts) { const v = s.userData.v; s.position.set(v.x * dt, v.y * dt - 4.9 * dt * dt, v.z * dt); s.lookAt(s.position.clone().add(v)); } };
  return g;
}

// Falling snow around a moving centre (deterministic).
export function makeSnow(n = 5000, size = 0.05, box3 = [16, 10, 16]) {
  const r = rng(21);
  const base = new Float32Array(n * 3), pos = new Float32Array(n * 3), sp = new Float32Array(n);
  for (let i = 0; i < n; i++) { base[i * 3] = r() * box3[0]; base[i * 3 + 1] = r() * box3[1]; base[i * 3 + 2] = r() * box3[2]; sp[i] = range(r, 0.7, 1.4); }
  const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  const tex = canvasTex(32, 32, (c) => { const gr = c.createRadialGradient(16, 16, 0, 16, 16, 16); gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); c.fillStyle = gr; c.fillRect(0, 0, 32, 32); });
  const m = new THREE.PointsMaterial({ size, map: tex, transparent: true, depthWrite: false, color: 0xffffff, sizeAttenuation: true });
  const pts = new THREE.Points(geo, m); pts.frustumCulled = false; pts.userData.noAO = true;
  pts.userData.update = (t, c, fall = 2.2, wind = 1.6) => {
    for (let i = 0; i < n; i++) {
      const y = ((base[i * 3 + 1] - t * fall * sp[i]) % box3[1] + box3[1]) % box3[1];
      const x = ((base[i * 3] + t * wind * sp[i] + Math.sin(t * 2 + i) * 0.1) % box3[0] + box3[0]) % box3[0];
      pos[i * 3] = c.x - box3[0] / 2 + x; pos[i * 3 + 1] = c.y - 2 + y; pos[i * 3 + 2] = c.z - box3[2] / 2 + base[i * 3 + 2];
    }
    geo.attributes.position.needsUpdate = true;
  };
  return pts;
}

export function makeBeam() {
  const g = new THREE.Group();
  const m = new THREE.MeshBasicMaterial({ color: new THREE.Color(1.15, 1.1, 0.9), transparent: true, opacity: 0.22, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, toneMapped: false });
  const cone = new THREE.Mesh(new THREE.CylinderGeometry(0.45, 1.5, 40, 24, 1, true), m); cone.position.y = 20; g.add(cone);
  const inner = new THREE.Mesh(new THREE.CylinderGeometry(0.15, 0.7, 40, 16, 1, true), m.clone()); inner.material.opacity = 0.45; inner.position.y = 20; g.add(inner);
  const disc = new THREE.Mesh(new THREE.CircleGeometry(1.6, 24), m.clone()); disc.rotation.x = -Math.PI / 2; disc.position.y = 0.03; disc.material.opacity = 0.4; g.add(disc);
  g.traverse((o) => { o.userData.noAO = true; });
  g.userData.setLevel = (k) => { g.visible = k > 0.01; cone.material.opacity = 0.11 * k; inner.material.opacity = 0.16 * k; disc.material.opacity = 0.22 * k; };
  return g;
}

// ============================== NIGHT SUBURB ==============================
export const SUB = { youX: -6.5, himX: 6.5, houseZ: -1.5, streetZ: 10 };
export function makeSuburb() {
  const g = new THREE.Group();
  const night = { skyTop: 0x050a1c, skyHorizon: 0x1b2850, skyBottom: 0x0a0f1e, fog: 0x0f1a36, fogNear: 30, fogFar: 170,
    sun: 0x9fb6ff, sunIntensity: 0.6, sunDir: [-0.4, 1, 0.5], hemi: 0.4, hemiSky: 0x3a4f8a, hemiGround: 0x141a28, envIntensity: 0.14, exposure: 1.0,
    bloom: { strength: 0.42, radius: 0.32, threshold: 0.9 } };
  const day = { skyTop: 0x5d9be0, skyHorizon: 0xdcecfb, fog: 0xdfeaf6, fogNear: 50, fogFar: 260, sun: 0xfff3e2, sunIntensity: 2.6, sunDir: [0.5, 1, 0.6],
    hemi: 1.0, envIntensity: 0.5, exposure: 1.0, bloom: null };
  // snowy ground + street
  const snowM = mat(0xeef3fa, { rough: 0.95 });
  const gr = new THREE.Mesh(new THREE.PlaneGeometry(400, 400, 40, 40), snowM); gr.rotation.x = -Math.PI / 2; gr.receiveShadow = true; g.add(gr);
  const road = new THREE.Mesh(new THREE.PlaneGeometry(400, 8, 40, 1), mat(0x3b3f47, { map: noiseTex({ base: [60, 63, 70], amp: 20, repeat: [60, 2] }), flat: false })); road.rotation.x = -Math.PI / 2; road.position.set(0, 0.01, SUB.streetZ); road.receiveShadow = true; g.add(road);
  for (const z of [SUB.streetZ - 5, SUB.streetZ + 5]) { const sw = box(400, 0.12, 2, mat(0xc9ccd2), 0, 0.06, z); g.add(sw); }
  // houses
  const yours = makeHouse({ wall: 0xc9b38f, roof: 0x4a3f3a, door: 0x2e5e3a }); yours.position.set(SUB.youX, 0, SUB.houseZ); g.add(yours);
  const his = makeHouse({ wall: 0xb8c4d6, roof: 0x3d4250, door: 0x7a2e2e }); his.position.set(SUB.himX, 0, SUB.houseZ); g.add(his);
  const yl = decorate(yours, 31), hl = decorate(his, 41);
  // fence between yards
  const fence = new THREE.Group(); g.add(fence);
  for (let z = SUB.houseZ + 3.2; z <= SUB.streetZ - 6; z += 0.5) fence.add(box(0.09, 1.1, 0.09, mat(0xf3efe6), 0, 0.55, z));
  fence.add(box(0.06, 0.08, SUB.streetZ - 6 - SUB.houseZ - 3.2, mat(0xf3efe6), 0, 0.85, (SUB.houseZ + 3.2 + SUB.streetZ - 6) / 2));
  const outlet = makeOutlet(); outlet.position.set(0.08, 0.75, SUB.streetZ - 6.5); outlet.rotation.y = Math.PI / 2; g.add(outlet);
  // his tree (for the star), street lamps, background houses, skyline
  const tree = makeXmasTree(8); tree.position.set(SUB.himX + 5.4, 0, SUB.houseZ + 4.5); g.add(tree);
  const lamps = [];
  const lampOn = new THREE.MeshBasicMaterial({ color: new THREE.Color(1.4, 1.2, 0.8), toneMapped: false }), lampOff = mat(0x333333);
  for (const x of [-27, -12.5, 12.5, 27]) {
    const p = cyl(0.08, 0.1, 5, mat(0x2b2f36), x, 2.5, SUB.streetZ - 4.4, 8); g.add(p);
    const l = new THREE.Mesh(new THREE.IcosahedronGeometry(0.3, 0), lampOn); l.position.set(x, 5.1, SUB.streetZ - 4.4); g.add(l); lamps.push(l);
  }
  const bgHouses = [], bgLights = [];
  const r = rng(77);
  for (let i = 0; i < 8; i++) {
    const hh = makeHouse({ wall: pick(r, [0xd9c9b0, 0xb7c7b0, 0xc9b0b0, 0xb0bcc9]), roof: pick(r, [0x4a3f3a, 0x3d4250, 0x5a4535]) });
    const x = -42 + i * 12, across = i % 2 === 0;
    hh.position.set(x + (across ? 0 : 6), 0, across ? SUB.streetZ + 11 : SUB.houseZ - 1);
    if (across) hh.rotation.y = Math.PI;
    if (Math.abs(hh.position.x - SUB.youX) < 9 || Math.abs(hh.position.x - SUB.himX) < 9) { if (!across) continue; }
    g.add(hh); bgHouses.push(hh);
    const b = makeBulbs(alongPath(hh.userData.eave, 0.4), { seed: 100 + i, size: 0.05 }); hh.add(b); bgLights.push(b);
  }
  // city skyline far behind the houses
  const city = new THREE.Group(); g.add(city);
  const winTex = canvasTex(64, 128, (c, w, h) => { c.fillStyle = '#05070c'; c.fillRect(0, 0, w, h); const rr = rng(3); for (let y = 4; y < h - 4; y += 8) for (let x = 4; x < w - 4; x += 8) { if (rr() < 0.65) { c.fillStyle = rr() < 0.8 ? '#ffd58a' : '#bfe3ff'; c.fillRect(x, y, 4, 5); } } }, { repeat: [1, 1] });
  winTex.wrapS = winTex.wrapT = THREE.RepeatWrapping;
  const cityOn = new THREE.MeshBasicMaterial({ map: winTex, color: new THREE.Color(1.05, 1.05, 1.05), toneMapped: false, fog: false }), cityOff = mat(0x0b0e16, { fog: false });
  const towers = [];
  for (let i = 0; i < 38; i++) {
    const w = range(r, 6, 14), h = range(r, 18, 70);
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, w), cityOn); m.position.set(-150 + i * 8.5 + range(r, -2, 2), h / 2 - 2, -140 - range(r, 0, 40));
    m.userData.order = (m.position.x + 150) / 330; city.add(m); towers.push(m);
  }
  // power plant (behind his house) + jet + stars + moon
  const plant = new THREE.Group(); plant.position.set(SUB.himX + 6, 0, SUB.houseZ - 34); g.add(plant);
  const ct1 = makeCoolingTower(), ct2 = makeCoolingTower(); ct2.position.set(22, 0, -6); plant.add(ct1, ct2);
  const plantGlow = new THREE.PointLight(0xffc27a, 0, 90, 1.6); plantGlow.position.set(0, 12, 14); plant.add(plantGlow);
  const jet = makeJet(); g.add(jet);
  const starsGeo = new THREE.BufferGeometry(); const sp = []; const sr = rng(8);
  for (let i = 0; i < 1500; i++) { const a = sr() * TAU, e = range(sr, 0.08, 1.4), R = 600; sp.push(Math.cos(a) * Math.cos(e) * R, Math.sin(e) * R, Math.sin(a) * Math.cos(e) * R); }
  starsGeo.setAttribute('position', new THREE.Float32BufferAttribute(sp, 3));
  const stars = new THREE.Points(starsGeo, new THREE.PointsMaterial({ color: 0xffffff, size: 1.6, sizeAttenuation: false, fog: false })); g.add(stars);
  const moon = new THREE.Mesh(new THREE.IcosahedronGeometry(18, 1), new THREE.MeshBasicMaterial({ color: 0xf2f0dc, fog: false })); moon.position.set(-160, 190, -380); g.add(moon);
  // local glow from each house's lights
  const yGlow = new THREE.PointLight(0xffb27a, 0, 30, 1.7); yGlow.position.set(SUB.youX, 3.5, SUB.houseZ + 6); g.add(yGlow);
  const hGlow = new THREE.PointLight(0x9fc4ff, 0, 30, 1.7); hGlow.position.set(SUB.himX, 3.5, SUB.houseZ + 6); g.add(hGlow);
  // street paved with lights
  const streetLights = makeBulbs(onQuad(new THREE.Vector3(-26, 0.06, SUB.streetZ - 3.6), new THREE.Vector3(26, 0.06, SUB.streetZ - 3.6), new THREE.Vector3(26, 0.06, SUB.streetZ + 3.6), new THREE.Vector3(-26, 0.06, SUB.streetZ - 3.6 + 7.2), 0.55, 0.02, new THREE.Vector3(0, 1, 0)), { seed: 55, size: 0.07 });
  g.add(streetLights);
  const snow = makeSnow(5000, 0.06); g.add(snow);

  const set = {
    group: g, env: night, yours, his, yl, hl, tree, outlet, plant, jet, city, snow, fence, lamps, streetLights,
    state: {},
    // Everything is explicit per shot so frames render in any order.
    setState(s, t) {
      const L = (m, level, sweep = 1) => { m.visible = level > 0; if (level > 0) m.userData.set(level, t, sweep); };
      L(yl.basic, s.yBasic ?? 0.6); L(yl.outline, s.yOutline ?? 0); L(yl.full, s.yFull ?? 0, s.yFullSweep ?? 1);
      L(hl.basic, s.hBasic ?? 0); L(hl.outline, s.hOutline ?? 0); L(hl.full, s.hFull ?? 0, s.hFullSweep ?? 1);
      L(streetLights, s.street ?? 0, s.streetSweep ?? 1);
      L(tree.userData.lights, s.tree ?? 1);
      tree.userData.star.visible = s.star !== false;
      yours.userData.setWindows(s.yWin ?? true); his.userData.setWindows(s.hWin ?? true);
      const cityK = s.city ?? 1;
      for (const m of towers) m.material = m.userData.order < cityK ? cityOn : cityOff;
      for (const l of lamps) l.material = (s.lamps ?? true) ? lampOn : lampOff;
      bgLights.forEach((b, i) => { b.visible = (s.bg ?? true) && (i + 1) / bgLights.length <= (s.bgK ?? 1); if (b.visible) b.userData.set(1, t); });
      for (const h of bgHouses) h.userData.setWindows(s.bg ?? true);
      plant.visible = !!s.plant; plantGlow.intensity = s.plant ? 12 : 0; if (s.plant) { ct1.userData.update(t); ct2.userData.update(t); }
      jet.visible = !!s.jet;
      yGlow.intensity = 4 + 14 * Math.max(s.yFull ?? 0, (s.yOutline ?? 0) * 0.5); hGlow.intensity = 14 * Math.max(s.hFull ?? 0, (s.hOutline ?? 0) * 0.5, (s.hBasic ?? 0) * 0.3);
      snow.visible = !!s.snow;
      stars.visible = moon.visible = s.day !== true;
    },
  };
  set.day = { group: g, env: day, update: null };
  return set;
}

// ============================== SPACE ==============================
export function makeSpace() {
  const g = new THREE.Group();
  const env = { skyTop: 0x000000, skyHorizon: 0x02030a, skyBottom: 0x000000, fog: 0x000000, fogNear: 5000, fogFar: 9000,
    sun: 0xffffff, sunIntensity: 3.2, sunDir: [1, 0.4, 0.6], hemi: 0.15, hemiSky: 0x6a7aa8, hemiGround: 0x000000, envIntensity: 0.05, exposure: 1.1,
    bloom: { strength: 0.45, radius: 0.35, threshold: 0.9 } };
  const sr = rng(9), sp = [];
  for (let i = 0; i < 3000; i++) { const a = sr() * TAU, e = Math.asin(sr() * 2 - 1), R = 900; sp.push(Math.cos(a) * Math.cos(e) * R, Math.sin(e) * R, Math.sin(a) * Math.cos(e) * R); }
  const sg = new THREE.BufferGeometry(); sg.setAttribute('position', new THREE.Float32BufferAttribute(sp, 3));
  g.add(new THREE.Points(sg, new THREE.PointsMaterial({ color: 0xffffff, size: 1.6, sizeAttenuation: false, fog: false })));
  // Earth: low-poly with vertex-colored land/sea
  const eg = new THREE.IcosahedronGeometry(30, 4).toNonIndexed();
  const cols = [], p = eg.attributes.position, tmp = new THREE.Vector3();
  for (let i = 0; i < p.count; i += 3) {
    tmp.set(p.getX(i), p.getY(i), p.getZ(i)).normalize();
    const n = Math.sin(tmp.x * 4.1) + Math.sin(tmp.y * 3.3 + 1) + Math.sin(tmp.z * 5.2 + 2);
    const c = Math.abs(tmp.y) > 0.86 ? new THREE.Color(0xf3f6fa) : n > 0.6 ? new THREE.Color(0x3f8f3a) : new THREE.Color(0x1d5fb8);
    for (let k = 0; k < 3; k++) cols.push(c.r, c.g, c.b);
  }
  eg.setAttribute('color', new THREE.Float32BufferAttribute(cols, 3));
  const earth = new THREE.Mesh(eg, new THREE.MeshStandardMaterial({ vertexColors: true, flatShading: true, roughness: 0.8 })); g.add(earth);
  const atmo = new THREE.Mesh(new THREE.SphereGeometry(31.2, 32, 16), new THREE.MeshBasicMaterial({ color: 0x5fa8ff, transparent: true, opacity: 0.18, side: THREE.BackSide, depthWrite: false })); g.add(atmo);
  // a bright speck: the two houses
  const speck = makeBulbs([new THREE.Vector3(0, 30.2, 0)], { color: 0xffffff, size: 0.25 }); speck.rotation.set(-0.9, 0, 0.3); g.add(speck);
  const moon = new THREE.Mesh(new THREE.IcosahedronGeometry(8, 2), mat(0xbdbab3)); moon.position.set(-70, 40, -60); g.add(moon);
  const mars = new THREE.Mesh(new THREE.IcosahedronGeometry(7, 2), mat(0xc4562e)); mars.position.set(90, -10, -120); g.add(mars);
  // lights: Earth -> Moon string (catenary-ish curve) and Mars wrapped in rings
  const from = new THREE.Vector3(0, 30, 0).applyEuler(new THREE.Euler(-0.9, 0, 0.3));
  const curve = new THREE.CatmullRomCurve3([from, from.clone().lerp(moon.position, 0.35).add(new THREE.Vector3(0, -6, 6)), from.clone().lerp(moon.position, 0.7).add(new THREE.Vector3(0, -4, 4)), moon.position.clone().add(new THREE.Vector3(6, -3, 3))]);
  const moonString = makeBulbs(curve.getSpacedPoints(420), { seed: 3, size: 0.35 }); g.add(moonString);
  const moonWrap = makeBulbs(Array.from({ length: 160 }, (_, i) => { const a = i * 2.39996, y = 1 - (2 * (i + 0.5)) / 160, rr = Math.sqrt(1 - y * y); return new THREE.Vector3(Math.cos(a) * rr, y, Math.sin(a) * rr).multiplyScalar(8.3).add(moon.position); }), { seed: 4, size: 0.3 });
  g.add(moonWrap);
  const marsPts = [];
  for (let ring = 0; ring < 6; ring++) for (let i = 0; i < 90; i++) { const a = (i / 90) * TAU; const tilt = ring * 0.5; const v = new THREE.Vector3(Math.cos(a) * 7.6, 0, Math.sin(a) * 7.6).applyAxisAngle(new THREE.Vector3(1, 0, 0), tilt).applyAxisAngle(new THREE.Vector3(0, 0, 1), ring * 0.3); marsPts.push(v.add(mars.position)); }
  const marsLights = makeBulbs(marsPts, { seed: 5, size: 0.3 }); g.add(marsLights);
  // station with a porthole
  const station = new THREE.Group(); station.position.set(18, 28, 30); g.add(station);
  const modM = mat(0xdfe3e8, { metal: 0.5, rough: 0.4 });
  const mod = cyl(1.6, 1.6, 6, mat(0xdfe3e8, { metal: 0.5, rough: 0.4, side: THREE.DoubleSide }), 0, 0, 0, 16); mod.rotation.z = Math.PI / 2; station.add(mod);
  for (const s of [1, -1]) { const pnl = box(3.2, 5, 0.06, mat(0x1d3f8a, { metal: 0.4, rough: 0.3 }), s * 5.4, 0, 0); station.add(pnl); const strut = cyl(0.08, 0.08, 1.8, modM, s * 3.9, 0, 0, 6); strut.rotation.z = Math.PI / 2; station.add(strut); }
  const porthole = new THREE.Mesh(new THREE.TorusGeometry(0.62, 0.12, 6, 18), mat(0x9aa3ad, { metal: 0.6 })); porthole.position.set(0, 0, 1.62); station.add(porthole);
  const glassM = new THREE.MeshBasicMaterial({ color: 0x9fc4ff, transparent: true, opacity: 0.12, depthWrite: false }); const glass = new THREE.Mesh(new THREE.CircleGeometry(0.6, 18), glassM); glass.position.set(0, 0, 1.58); station.add(glass);
  const flashL = new THREE.PointLight(0xffffff, 0, 6, 1.5); flashL.position.set(0, 0.2, 2.6); station.add(flashL);
  shadowy(station);
  return {
    group: g, env, earth, moon, mars, moonString, moonWrap, marsLights, station, flashL, from,
    setState(s, t) {
      const L = (m, level, sweep = 1) => { m.visible = level > 0; if (level > 0) m.userData.set(level, t, sweep); };
      L(moonString, s.moonString ?? 0, s.moonSweep ?? 1); L(moonWrap, s.moonWrap ?? 0); L(marsLights, s.mars ?? 0, s.marsSweep ?? 1); L(speck, s.speck ?? 1);
      earth.rotation.y = t * 0.02; station.visible = !!s.station;
      if (s.station) { const k = Math.floor(t * 8) % 4; flashL.color.setHex([0xff3030, 0x30ff60, 0x3080ff, 0xffd030][k]); flashL.intensity = 3.5; }
    },
  };
}
