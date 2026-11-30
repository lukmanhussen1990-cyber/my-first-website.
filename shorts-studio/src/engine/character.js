// Low-poly character rig built from chamfered boxes + a faceted head, with expressive faces.
// Joint convention: limbs hang along -Y. Character faces +Z; its LEFT side is +X.
//   hip/shoulder .x < 0  -> swing limb forward      knee .x > 0 -> bend      elbow .x < 0 -> bend
//   spine .x > 0 -> lean forward    head .y > 0 -> turn to its left    lShoulder .z > 0 -> arm out
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { mat, PAL } from './materials.js';
import { TAU, clamp, lerp } from './util.js';

function mesh(geo, m, x = 0, y = 0, z = 0) {
  const o = new THREE.Mesh(geo, m);
  o.position.set(x, y, z); o.castShadow = true; o.receiveShadow = true;
  return o;
}
function rbox(w, h, d, m, x = 0, y = 0, z = 0, r = 0.018) {
  return mesh(new RoundedBoxGeometry(w, h, d, 1, Math.min(r, w / 2.2, h / 2.2, d / 2.2)), m, x, y, z);
}
function taperBox(w, h, d, botX, botZ, m, r = 0.035) {
  const g = new RoundedBoxGeometry(w, h, d, 1, r);
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const k = lerp(1, 0, (p.getY(i) + h / 2) / h); // 1 at bottom, 0 at top
    p.setX(i, p.getX(i) * lerp(1, botX, k));
    p.setZ(i, p.getZ(i) * lerp(1, botZ, k));
  }
  g.computeVertexNormals();
  return mesh(g, m);
}

// Head ellipsoid
const HR = 0.13, SX = 0.93, SY = 1.13, SZ = 1.0;
const EA = HR * SX, EB = HR * SY, EC = HR * SZ;
const surfZ = (x, y) => EC * Math.sqrt(Math.max(0, 1 - (x / EA) ** 2 - (y / EB) ** 2));
function onHead(x, y, lift = 0) {
  // Group placed on the head surface, +Z along the surface normal.
  const g = new THREE.Group();
  const z = surfZ(x, y);
  const n = new THREE.Vector3(x / (EA * EA), y / (EB * EB), z / (EC * EC)).normalize();
  g.position.set(x, y, z).addScaledVector(n, lift);
  g.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), n);
  return g;
}

const e = (x = 0, y = 0, z = 0) => ({ x, y, z });
export function basePose() {
  return {
    hipsY: 0, hipsX: 0, hipsZ: 0,
    hips: e(), spine: e(), neck: e(), head: e(),
    lShoulder: e(0, 0, 0.07), lElbow: e(-0.14), lWrist: e(),
    rShoulder: e(0, 0, -0.07), rElbow: e(-0.14), rWrist: e(),
    lHip: e(), lKnee: e(0.03), lAnkle: e(), rHip: e(), rKnee: e(0.03), rAnkle: e(),
  };
}
const JOINTS = Object.keys(basePose()).filter((k) => typeof basePose()[k] === 'object');

export function blendPose(a, b, w) {
  const p = basePose();
  for (const k of ['hipsY', 'hipsX', 'hipsZ']) p[k] = lerp(a[k], b[k], w);
  for (const j of JOINTS) for (const ax of ['x', 'y', 'z']) p[j][ax] = lerp(a[j][ax], b[j][ax], w);
  return p;
}

export class Character {
  constructor(spec = {}) {
    this.spec = spec;
    const root = (this.root = new THREE.Group());
    const J = (this.j = {});
    const skin = mat(spec.skin ?? PAL.skin);
    const shirt = mat(spec.shirt ?? PAL.red);
    const pants = mat(spec.pants ?? PAL.jeans);
    const shoes = mat(spec.shoes ?? PAL.white, { rough: 0.6 });
    const sole = mat(spec.sole ?? 0xdddddd);
    const hairM = mat(spec.hairColor ?? 0x4b2e1c);
    const ink = mat(0x141414, { rough: 0.5 });
    const stripe = spec.stripes != null ? mat(spec.stripes) : null;
    const longSleeves = spec.sleeves === 'long';

    const hips = (J.hips = new THREE.Group());
    hips.position.y = 0.93; root.add(hips);
    hips.add(rbox(0.33, 0.19, 0.21, pants, 0, 0.0, 0, 0.03));

    const spine = (J.spine = new THREE.Group());
    spine.position.y = 0.07; hips.add(spine);
    const torso = taperBox(0.4, 0.5, 0.23, 0.84, 0.92, shirt);
    torso.position.y = 0.25; spine.add(torso);
    if (spec.zip) spine.add(rbox(0.012, 0.46, 0.01, mat(PAL.white), 0, 0.25, 0.112, 0.004));
    if (spec.buttons) for (let i = 0; i < 4; i++) spine.add(rbox(0.018, 0.018, 0.01, mat(0xf0e6d0), 0, 0.1 + i * 0.1, 0.113, 0.005));
    if (spec.collar) spine.add(rbox(0.2, 0.05, 0.16, mat(spec.collar), 0, 0.49, 0.0, 0.015));
    if (spec.apron) {
      const ap = mat(spec.apron);
      spine.add(rbox(0.3, 0.42, 0.02, ap, 0, 0.22, 0.118, 0.006));
      hips.add(rbox(0.31, 0.36, 0.02, ap, 0, -0.12, 0.112, 0.006));
      spine.add(rbox(0.07, 0.04, 0.012, mat(PAL.white), 0.08, 0.36, 0.13, 0.004)); // name tag
    }
    if (spec.lei) {
      const lei = mesh(new THREE.TorusGeometry(0.135, 0.032, 5, 14), mat(spec.lei));
      lei.rotation.x = Math.PI / 2 + 0.25; lei.position.set(0, 0.47, 0.02); lei.scale.set(1, 0.85, 1); spine.add(lei);
    }

    const neck = (J.neck = new THREE.Group());
    neck.position.y = 0.5; spine.add(neck);
    neck.add(mesh(new THREE.CylinderGeometry(0.05, 0.056, 0.1, 8), skin, 0, 0.025, 0));
    const head = (J.head = new THREE.Group());
    head.position.y = 0.065; neck.add(head);
    const face = (this.faceRoot = new THREE.Group());
    face.position.y = 0.135; head.add(face);
    const hm = mesh(new THREE.SphereGeometry(HR, 11, 8), skin); hm.scale.set(SX, SY, SZ); face.add(hm);
    for (const sx of [1, -1]) face.add(rbox(0.022, 0.05, 0.036, skin, sx * EA * 0.98, -0.005, -0.005, 0.008));

    // Hair
    const hs = spec.hair ?? 'short';
    if (hs !== 'none') {
      if (hs === 'bald') {
        const band = mesh(new THREE.SphereGeometry(HR * 1.05, 12, 4, Math.PI / 2 + 0.95, TAU - 1.9, 1.0, 0.72), hairM);
        band.scale.set(SX * 1.02, SY, SZ * 1.03); face.add(band);
      } else {
        const cap = mesh(new THREE.SphereGeometry(HR * 1.06, 12, 7, 0, TAU, 0, hs === 'buzz' ? 1.2 : 1.32), hairM);
        cap.scale.set(SX * 1.03, SY * 1.01, SZ * 1.05); cap.rotation.x = -0.3; cap.position.set(0, 0.008, -0.008); face.add(cap);
        if (hs === 'slick') {
          const q = rbox(0.17, 0.05, 0.1, hairM, 0, 0.135, 0.05, 0.02); q.rotation.x = -0.35; face.add(q);
        }
      }
    }

    // Face features
    this.eyes = [];
    for (const sx of [1, -1]) {
      const g = onHead(sx * 0.043, 0.014, -0.004);
      const m = rbox(0.023, 0.034, 0.02, ink, 0, 0, 0, 0.005);
      g.add(m); face.add(g); this.eyes.push(m);
    }
    this.brows = [];
    for (const sx of [1, -1]) {
      const g = onHead(sx * 0.047, 0.056, -0.004);
      const m = rbox(0.058, 0.013, 0.02, mat(spec.browColor ?? 0x2a1a10), 0, 0, 0, 0.005);
      g.add(m); face.add(g); this.brows.push(m);
    }
    const mouthG = onHead(0, -0.062, -0.004); face.add(mouthG);
    this.mouth = {
      line: rbox(0.052, 0.01, 0.02, ink, 0, 0, 0, 0.004),
      smile: mesh(new THREE.TorusGeometry(0.03, 0.006, 4, 10, Math.PI), ink, 0, 0.016, 0),
      frown: mesh(new THREE.TorusGeometry(0.026, 0.006, 4, 10, Math.PI), ink, 0, -0.02, 0),
      open: mesh(new THREE.CircleGeometry(0.02, 10), ink, 0, -0.004, 0.006),
      grin: new THREE.Group(),
      teeth: new THREE.Group(),
    };
    this.mouth.smile.rotation.z = Math.PI;
    this.mouth.open.scale.set(1, 1.25, 1);
    {
      const d = mesh(new THREE.CircleGeometry(0.036, 12, Math.PI, Math.PI), ink, 0, 0.008, 0.006);
      const t = rbox(0.06, 0.012, 0.012, mat(PAL.white), 0, 0.002, 0.008, 0.003);
      this.mouth.grin.add(d, t);
      const tw = rbox(0.06, 0.024, 0.012, mat(PAL.white), 0, 0, 0.004, 0.004);
      const tl = rbox(0.064, 0.004, 0.014, ink, 0, 0, 0.006, 0.001);
      this.mouth.teeth.add(tw, tl);
    }
    for (const k in this.mouth) mouthG.add(this.mouth[k]);

    if (spec.mustache) {
      const g = onHead(0, -0.036, 0.002); face.add(g);
      const mm = mat(spec.mustache);
      g.add(rbox(0.078, 0.02, 0.02, mm, 0, 0, 0, 0.008));
      for (const sx of [1, -1]) { const t = rbox(0.022, 0.03, 0.018, mm, sx * 0.04, -0.012, -0.003, 0.007); t.rotation.z = sx * 0.3; g.add(t); }
    }
    if (spec.sunglasses) {
      const g = onHead(0, 0.112, 0.012); face.add(g);
      for (const sx of [1, -1]) g.add(rbox(0.052, 0.032, 0.012, ink, sx * 0.034, 0, 0, 0.006));
      g.add(rbox(0.02, 0.008, 0.01, ink, 0, 0.006, 0, 0.003));
    }
    if (spec.glasses) {
      const fm = mat(spec.glasses === true ? 0x2a2a2a : spec.glasses, { rough: 0.4 });
      for (const sx of [1, -1]) {
        const g = onHead(sx * 0.043, 0.014, 0.012); face.add(g);
        g.add(mesh(new THREE.TorusGeometry(0.024, 0.0035, 4, 12), fm));
      }
      const b = onHead(0, 0.02, 0.012); face.add(b); b.add(rbox(0.035, 0.006, 0.006, fm, 0, 0, 0, 0.002));
    }

    // Arms
    for (const s of ['l', 'r']) {
      const sx = s === 'l' ? 1 : -1;
      const sh = (J[s + 'Shoulder'] = new THREE.Group());
      sh.position.set(sx * 0.238, 0.445, 0); spine.add(sh);
      if (longSleeves) sh.add(rbox(0.1, 0.31, 0.105, shirt, 0, -0.145, 0, 0.022));
      else { sh.add(rbox(0.112, 0.14, 0.118, shirt, 0, -0.05, 0, 0.022)); sh.add(rbox(0.085, 0.3, 0.09, skin, 0, -0.15, 0, 0.02)); }
      if (stripe) sh.add(rbox(0.012, 0.3, 0.03, stripe, sx * 0.051, -0.15, 0, 0.004));
      const el = (J[s + 'Elbow'] = new THREE.Group());
      el.position.y = -0.3; sh.add(el);
      el.add(rbox(longSleeves ? 0.088 : 0.078, 0.27, longSleeves ? 0.094 : 0.084, longSleeves ? shirt : skin, 0, -0.135, 0, 0.02));
      if (stripe) el.add(rbox(0.012, 0.25, 0.03, stripe, sx * 0.045, -0.13, 0, 0.004));
      const wr = (J[s + 'Wrist'] = new THREE.Group());
      wr.position.y = -0.27; el.add(wr);
      wr.add(rbox(0.07, 0.095, 0.04, skin, 0, -0.045, 0, 0.012));
      wr.add(rbox(0.022, 0.045, 0.026, skin, -sx * 0.034, -0.03, 0.012, 0.008));
      this[s + 'Hand'] = wr;
    }
    // Legs
    for (const s of ['l', 'r']) {
      const sx = s === 'l' ? 1 : -1;
      const hp = (J[s + 'Hip'] = new THREE.Group());
      hp.position.set(sx * 0.093, -0.04, 0); hips.add(hp);
      hp.add(rbox(0.138, 0.44, 0.148, pants, 0, -0.205, 0, 0.025));
      if (stripe) hp.add(rbox(0.012, 0.42, 0.03, stripe, sx * 0.07, -0.2, 0, 0.004));
      const kn = (J[s + 'Knee'] = new THREE.Group());
      kn.position.y = -0.43; hp.add(kn);
      kn.add(rbox(0.118, 0.44, 0.128, pants, 0, -0.2, 0, 0.022));
      if (stripe) kn.add(rbox(0.012, 0.4, 0.03, stripe, sx * 0.06, -0.2, 0, 0.004));
      const an = (J[s + 'Ankle'] = new THREE.Group());
      an.position.y = -0.43; kn.add(an);
      an.add(rbox(0.118, 0.075, 0.26, shoes, 0, -0.03, 0.045, 0.028));
      an.add(rbox(0.124, 0.022, 0.27, sole, 0, -0.064, 0.045, 0.008));
    }

    this.setPose(basePose());
    this.setFace({});
    root.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
  }

  setPose(p) {
    this.pose = p;
    this.j.hips.position.set(p.hipsX, 0.93 + p.hipsY, p.hipsZ);
    for (const k of JOINTS) { const r = p[k]; this.j[k].rotation.set(r.x, r.y, r.z); }
    return this;
  }

  // face: { brow: -1 angry .. +1 worried, browY, mouth: line|smile|frown|open|grin|teeth, eyes: open|closed|wide|squint, look: -1..1 }
  setFace(f) {
    const brow = f.brow ?? 0, eyes = f.eyes ?? 'open', look = f.look ?? 0;
    this.brows.forEach((b, i) => {
      const sx = i === 0 ? 1 : -1;
      b.rotation.z = -sx * brow * 0.45;
      b.position.y = (f.browY ?? 0) * 0.02 + (brow > 0 ? 0.004 : -0.002 * Math.abs(brow));
    });
    const sy = { open: 1, closed: 0.16, wide: 1.3, squint: 0.45 }[eyes] ?? 1;
    this.eyes.forEach((m) => { m.scale.set(eyes === 'wide' ? 1.2 : 1, sy, 1); m.position.x = look * 0.011; });
    const mo = f.mouth ?? 'line';
    for (const k in this.mouth) this.mouth[k].visible = k === mo;
    return this;
  }

  place(x, y, z, yaw = 0) { this.root.position.set(x, y, z); this.root.rotation.set(0, yaw, 0); return this; }

  world(name = 'head', off = [0, 0, 0]) {
    this.root.updateWorldMatrix(true, true);
    const target = name === 'face' ? this.faceRoot : this.j[name];
    return target.localToWorld(new THREE.Vector3(...off));
  }
  headPos() { return this.world('face'); }
}

// Turn head toward a world point (sets neck/head yaw + pitch on a pose).
export function lookAt(ch, pose, target, amount = 1) {
  ch.root.updateWorldMatrix(true, false);
  const local = ch.root.worldToLocal(target.clone());
  const dy = local.y - 1.65;
  const yaw = clamp(Math.atan2(local.x, local.z), -1.3, 1.3) * amount;
  const pitch = clamp(-Math.atan2(dy, Math.hypot(local.x, local.z)), -0.6, 0.6) * amount;
  pose.neck.y += yaw * 0.45; pose.head.y += yaw * 0.55;
  pose.neck.x += pitch * 0.4; pose.head.x += pitch * 0.6;
  return pose;
}

// ---------- Procedural animation ----------
export function walk(t, o = {}) {
  const p = basePose();
  const f = o.freq ?? 1.0, A = o.stride ?? 0.38, ph = TAU * f * t + (o.phase ?? 0);
  const s = Math.sin(ph), c = Math.cos(ph);
  p.lHip.x = -A * s; p.rHip.x = A * s;
  const kb = o.knee ?? 0.85;
  p.lKnee.x = 0.05 + kb * Math.pow(Math.max(0, c), 1.4);
  p.rKnee.x = 0.05 + kb * Math.pow(Math.max(0, -c), 1.4);
  p.lAnkle.x = -(p.lHip.x + p.lKnee.x) * 0.8 - 0.05;
  p.rAnkle.x = -(p.rHip.x + p.rKnee.x) * 0.8 - 0.05;
  const arm = o.arm ?? 0.45, elb = o.elbow ?? 0.25;
  p.rShoulder.x = -arm * s; p.lShoulder.x = arm * s;
  p.lElbow.x = -elb - 0.18 * Math.max(0, -s); p.rElbow.x = -elb - 0.18 * Math.max(0, s);
  const b = o.bounce ?? 0.03;
  p.hipsY = b * 0.5 - b * s * s - (o.crouch ?? 0);
  const sway = o.sway ?? 0.03, tw = o.twist ?? 0.08;
  p.hips.z = sway * s; p.spine.z = -sway * s * 0.85;
  p.hips.y = -tw * s; p.spine.y = tw * 1.25 * s;
  p.spine.x = o.lean ?? 0.04;
  p.neck.x = -(o.lean ?? 0.04) * 0.6;
  return p;
}
export const walkSpeed = (o) => 3.4 * Math.sin(o.stride ?? 0.38) * (o.freq ?? 1.0);

export const POWER = { freq: 1.55, stride: 0.42, arm: 0.8, elbow: 1.45, sway: 0.09, twist: 0.16, lean: 0.12, bounce: 0.022, knee: 0.7 };

// Walking while pushing a cart: legs walk, arms hold the handle.
export function push(t, o = {}) {
  const p = walk(t, { twist: 0.03, sway: 0.04, arm: 0, ...o });
  p.spine.x = o.lean ?? 0.3;
  p.neck.x = -0.25; p.head.x = -0.08;
  for (const s of ['l', 'r']) {
    const sx = s === 'l' ? 1 : -1;
    p[s + 'Shoulder'] = e(-(o.reach ?? 0.62), 0, sx * 0.1);
    p[s + 'Elbow'] = e(-(o.bend ?? 0.5), 0, 0);
    p[s + 'Wrist'] = e(0.15, 0, 0);
  }
  return p;
}

export function sit(o = {}) {
  const p = basePose();
  p.lHip.x = p.rHip.x = -(o.thigh ?? 1.5);
  p.lHip.z = 0.08; p.rHip.z = -0.08;
  p.lKnee.x = p.rKnee.x = o.knee ?? 1.5;
  p.lAnkle.x = p.rAnkle.x = o.ankle ?? 0;
  p.spine.x = o.lean ?? 0.05;
  return p;
}

export function armsUp(p, t, amp = 1) {
  const w = Math.sin(t * 14) * 0.35 * amp;
  p.lShoulder = e(-0.4 + w, 0, 2.2 + w * 0.6); p.rShoulder = e(-0.4 - w, 0, -2.2 + w * 0.6);
  p.lElbow = e(-0.5); p.rElbow = e(-0.5);
  return p;
}

export function slump(p, k = 1) {
  p.spine.x += 0.55 * k; p.neck.x += 0.55 * k; p.head.x += 0.35 * k; p.head.z += 0.22 * k;
  for (const s of ['l', 'r']) {
    const sx = s === 'l' ? 1 : -1;
    p[s + 'Shoulder'] = { x: lerp(p[s + 'Shoulder'].x, 0.2, k), y: 0, z: lerp(p[s + 'Shoulder'].z, sx * 0.04, k) };
    p[s + 'Elbow'] = { x: lerp(p[s + 'Elbow'].x, -0.1, k), y: 0, z: 0 };
  }
  return p;
}

export function idle(t, o = {}) {
  const p = basePose();
  const br = Math.sin(t * 2.1 + (o.phase ?? 0));
  p.spine.x = 0.02 + br * 0.012; p.hipsY = br * 0.004;
  p.lShoulder.z = 0.08 + br * 0.01; p.rShoulder.z = -0.08 - br * 0.01;
  p.lHip.z = 0.03; p.rHip.z = -0.03;
  return p;
}

// Swaddled baby (for the nursery scene).
export function makeBaby(color = 0x9cc9f2) {
  const g = new THREE.Group();
  const sw = mesh(new THREE.CapsuleGeometry(0.085, 0.2, 3, 8), mat(color));
  sw.rotation.z = Math.PI / 2; g.add(sw);
  const head = mesh(new THREE.SphereGeometry(0.075, 9, 7), mat(PAL.skin), 0.2, 0.02, 0);
  g.add(head);
  const cap = mesh(new THREE.SphereGeometry(0.079, 9, 5, 0, TAU, 0, 1.3), mat(color)); cap.position.set(0.215, 0.025, 0); cap.rotation.z = -1.2; g.add(cap);
  const ink = mat(0x141414);
  for (const sz of [1, -1]) g.add(rbox(0.006, 0.004, 0.022, ink, 0.255, 0.035, sz * 0.026, 0.001));
  g.add(rbox(0.006, 0.005, 0.016, ink, 0.262, -0.005, 0, 0.001));
  g.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
  return g;
}
