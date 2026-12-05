// The director: given a time t (seconds into the voiceover), pose every object.
// All beats are keyed to the word timings in words.js.
import * as THREE from 'three';
import { makePerson, applyPose, mix, P, makeEmote, showEmote } from './characters.js';
import { rr, ditchY, reveal, MOAT } from './world.js';
import { clamp, lerp, k, ease, track, smooth } from './util.js';

const V = new THREE.Vector3();
const M4 = new THREE.Matrix4();
const Q = new THREE.Quaternion();
const S3 = new THREE.Vector3();
const UP = new THREE.Vector3(0, 1, 0);

// ---------- camera shots: [t0, t1, fromPos, fromLook, toPos, toLook, fov] ----------
const SHOTS = [
  [0.0, 3.4, [0, 18, 23], [0, 0, 1.5], [1, 13.5, 20], [0.5, -0.5, 4.5], 48],
  [3.4, 6.05, [1, 13.5, 20], [0.5, -0.5, 4.5], [3.4, 5.4, 16.8], [1.4, 0.0, 8.4], 48],
  [6.05, 10.75, [-0.6, 7.2, 13.6], [-2.6, -0.9, 7.9], [-1.3, 6.2, 12.4], [-2.6, -0.7, 7.1], 46],
  [10.75, 16.75, [-15, 19, 21], [0, -0.6, 1], [-5, 22, 25], [0, -0.6, 1.5], 50],
  [16.75, 19.95, [-0.4, 4.2, 13.6], [-1.9, -0.2, 7.2], [-0.8, 3.8, 12.6], [-1.8, 0.0, 6.6], 46],
  [19.95, 23.2, [8.4, 3.8, 13.2], [3.4, -0.3, 6.4], [7.4, 3.3, 12.2], [3.5, -0.1, 6.3], 46],
  [23.2, 28.0, [0.9, 2.3, 10.6], [0.5, 1.1, 4.6], [2.6, 3.9, 15.8], [0.2, 0.5, 6.4], 46],
  [28.0, 31.95, [5.4, 4.6, 13.4], [-0.2, 0.2, 7.8], [4.8, 4.2, 12.6], [-0.3, 0.4, 7.4], 46],
  [31.95, 36.4, [-6.2, 5.2, 14.4], [0.8, 0.2, 9.0], [-5.0, 4.6, 12.6], [0.4, 0.4, 7.6], 48],
  [36.4, 43.0, [6.2, 5.8, 15.2], [0, 1.6, 7.0], [5.0, 4.8, 14.0], [0, 1.8, 7.2], 48],
  [43.0, 47.3, [7.8, 2.6, 12.8], [5.0, 0.0, 7.2], [3.8, 2.6, 12.4], [2.0, 0.2, 7.1], 46],
  [47.3, 51.0, [0, 16, 25], [0, 1, 2], [3, 9, 18], [1.5, 1.2, 5.0], 48],
  [51.0, 52.9, [3, 9, 18], [1.5, 1.2, 5.0], [5.4, 4.6, 13.2], [2.4, 1.0, 6.5], 48],
  [52.9, 56.15, [4.6, 2.2, 10.8], [2.3, 1.2, 6.0], [4.1, 3.0, 10.0], [2.3, 2.1, 5.9], 46],
  [56.15, 59.5, [6.2, 6.0, 10.2], [1.6, 2.9, 5.6], [5.3, 5.4, 9.9], [1.9, 2.8, 5.7], 46],
  [59.5, 64.2, [5.4, 3.5, 11.8], [2.3, 1.7, 6.5], [5.6, 2.6, 12.4], [2.4, 0.2, 7.3], 46],
  [64.2, 67.2, [5.0, 9.5, 6.6], [4.1, 0.6, 3.1], [0, 27, 32], [0, 0, 1], 48],
];

// ---------- state curves ----------
const digP = (t) => k(t, 0.15, 2.3);
function waterLevel(t) {
  if (t < 6.5) return lerp(-1.95, -0.38, ease.inOut(k(t, 2.4, 3.5)));
  if (t < 10.75) return lerp(-0.38, -1.95, ease.inOut(k(t, 6.5, 8.3)));
  return lerp(-1.95, -0.32, ease.inOut(k(t, 13.6, 15.6)));
}
const LEVEL = -0.32;
const acidAmt = (t) => (t < 19.95 ? 0 : ease.inOut(k(t, 20.7, 22.0)));
function bridgeAngle(t) {
  if (t < 39.6) return 0;
  if (t < 40.3) return 1.25 * ease.inOut(k(t, 39.6, 40.3));
  if (t < 41.15) return 1.25 * (1 - ease.inOut(k(t, 40.3, 40.95)));
  return 1.43 * ease.inOut(k(t, 41.15, 41.8));
}
const SPLASHES = [
  { t: 17.62, x: -2.0, z: 8.5, green: false },
  { t: 63.25, x: 2.3, z: 7.6, green: true },
];
const D0 = 2.4; // x where Dale attacks the wall
const S0 = D0 / rr(0).P; // wall param at that point

export class Director {
  constructor(world, camera) {
    this.w = world;
    this.cam = camera;
    const scene = world.scene;
    this.dale = makePerson({ skin: '#8a5434', shirt: '#16161a', pants: '#24252b', shoes: '#0d0d0f', hair: 'cornrows', hairColor: '#141210', coat: true, coatColor: '#202126', grin: true, eyeColor: '#7a5a2a' });
    this.you = makePerson({ skin: '#f1c49c', shirt: '#f27a22', pants: '#2f4f8f', shoes: '#f2f2f2', hair: 'short', hairColor: '#5a3a1e' });
    this.pizzaGuy = makePerson({ skin: '#c98d60', shirt: '#d7262b', pants: '#202024', shoes: '#111', hair: 'cap', capColor: '#d7262b' });
    for (const p of [this.dale, this.you, this.pizzaGuy]) { p.root.rotation.order = 'YXZ'; scene.add(p.root); }
    this.emotes = {};
    // acid barrel
    const barrel = new THREE.Group();
    const bm = new THREE.MeshStandardMaterial({ color: '#2e9e3a', roughness: 0.5, metalness: 0.2 });
    const body = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.42, 1.15, 18), bm);
    body.position.set(0, 0.575, -0.42);
    body.castShadow = true;
    barrel.add(body);
    for (const y of [0.25, 0.9]) {
      const band = new THREE.Mesh(new THREE.TorusGeometry(0.43, 0.035, 6, 20), new THREE.MeshStandardMaterial({ color: '#f5d10f' }));
      band.rotation.x = Math.PI / 2; band.position.set(0, y, -0.42); barrel.add(band);
    }
    const skull = new THREE.Mesh(new THREE.CircleGeometry(0.16, 14), new THREE.MeshStandardMaterial({ color: '#f5d10f', side: THREE.DoubleSide }));
    skull.position.set(0, 0.6, 0.005); barrel.add(skull);
    barrel.position.set(3.6, 0, 5.75);
    scene.add(barrel);
    this.barrel = barrel;
    const stream = new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.18, 1, 10), world.moat.acidMat.clone());
    stream.material.opacity = 1; stream.material.transparent = false;
    scene.add(stream);
    this.stream = stream;
  }

  emote(who, type, t, t0, t1, size = 0.8) {
    const key = who + type;
    if (!this.emotes[key]) this.emotes[key] = makeEmote(this.w.scene, type);
    this.activeEmotes.push([this.emotes[key], t0, t1, who, size]);
  }

  update(t) {
    const w = this.w;
    this.activeEmotes = [];
    this.camera(t);

    // ----- moat -----
    const dp = digP(t);
    reveal(w.moat.ditch, 0, dp);
    reveal(w.moat.cover, dp, 1);
    const cp = k(t, 11.0, 13.2);
    for (const m of [w.moat.concrete, w.moat.rimIn, w.moat.rimOut]) reveal(m, 0, cp);
    const wet = t < 10.75 ? k(t, 6.6, 8.6) : 0;
    w.moat.dirtMat.color.setScalar(1 - wet * 0.35);
    const lvl = waterLevel(t);
    const acid = acidAmt(t);
    w.moat.water.position.y = lvl;
    w.moat.water.visible = lvl > -1.8 && acid < 1;
    w.moat.waterMat.opacity = 0.9;
    w.moat.acid.position.y = lvl;
    w.moat.acid.visible = acid > 0;
    w.moat.acidMat.opacity = acid;
    w.moat.waterTex.offset.set(t * 0.025, t * 0.018);
    w.moat.acidTex.offset.set(-t * 0.02, t * 0.03);
    this.dirt(t);
    this.bubbles(t, acid, lvl);
    this.splashes(t);
    this.barrelPour(t, lvl);

    // ----- bridge / drawbridge -----
    this.bridge(t);
    // ----- wall + spikes -----
    this.wall(t);
    this.spikes(t);
    // ----- boat -----
    this.boatState = this.boat(t);

    // ----- characters -----
    this.setChar(this.dale, this.daleState(t), t);
    this.setChar(this.you, this.youState(t), t);
    this.setChar(this.pizzaGuy, this.pizzaState(t), t);
    this.pizzaBox(t);

    // ----- emotes (need world matrices of heads) -----
    w.scene.updateMatrixWorld(true);
    const used = new Set();
    for (const [sprite, t0, t1, who, size] of this.activeEmotes) {
      const ch = this[who];
      ch.head.getWorldPosition(V);
      V.y += 0.62;
      showEmote(sprite, t, t0, t1, V, size);
      if (sprite.visible) used.add(sprite);
    }
    for (const s of Object.values(this.emotes)) if (!used.has(s)) s.visible = false;
  }

  camera(t) {
    let s = SHOTS[SHOTS.length - 1];
    for (const sh of SHOTS) if (t >= sh[0] && t < sh[1]) { s = sh; break; }
    const u = ease.inOut(k(t, s[0], s[1]));
    const p = s[2].map((v, i) => lerp(v, s[4][i], u));
    const l = s[3].map((v, i) => lerp(v, s[5][i], u));
    this.cam.position.set(...p);
    this.cam.fov = s[6];
    this.cam.updateProjectionMatrix();
    this.cam.lookAt(...l);
  }

  // ---------- characters ----------
  setChar(p, st, t) {
    if (!st) { p.root.visible = false; return; }
    p.root.visible = true;
    p.root.position.set(st.x, st.y, st.z);
    p.root.rotation.set(st.rx || 0, st.h || 0, st.rz || 0);
    applyPose(p, st.pose);
  }

  /** Walk along keys; idle pose when stopped. */
  walker(keys, t, { run = false, idle = null, face = null, rate = null } = {}) {
    const tr = track(keys, t);
    let h = face;
    if (tr.heading !== null && tr.moving) h = tr.heading;
    else if (h === null) {
      // last heading travelled
      h = 0;
      for (let i = 0; i < keys.length - 1; i++) {
        if (keys[i][0] > t) break;
        const dx = keys[i + 1][1] - keys[i][1], dz = keys[i + 1][3] - keys[i][3];
        if (Math.hypot(dx, dz) > 1e-4) h = Math.atan2(dx, dz);
      }
    }
    const ph = t * (rate || (run ? 15 : 7.5));
    const pose = tr.moving ? (run ? P.run(ph) : P.walk(ph)) : (idle ? idle(t) : P.idle(t));
    return { x: tr.x, y: tr.y, z: tr.z, h, pose };
  }

  daleState(t) {
    const face = (x, z, tx, tz) => Math.atan2(tx - x, tz - z);
    if (t < 6.05) {
      if (t < 2.6) return null;
      this.emote('dale', 'crazy', t, 3.7, 5.95, 0.85);
      const st = this.walker([[2.6, 6.2, 0, 13.8], [4.3, 2.6, 0, 9.85]], t, { idle: (tt) => (tt > 4.9 ? P.shrug(tt) : P.idle(tt)) });
      if (t > 4.3) st.h = Math.PI;
      return st;
    }
    if (t < 10.75) {
      const keys = [[6.05, -2.6, 0, 10.3], [8.45, -2.6, 0, 10.3], [8.9, -2.6, 0, 9.2], [9.3, -2.6, 0, 8.45], [9.85, -2.6, 0, 6.55], [10.25, -2.6, 0, 5.95], [10.75, -2.5, 0, 5.1]];
      const st = this.walker(keys, t, { face: Math.PI });
      st.y = (st.z > 6 && st.z < 9) ? ditchY(st.z - 7.5) : 0;
      if (t < 8.45) st.h = Math.PI;
      this.emote('dale', 'crazy', t, 9.95, 10.75, 0.8);
      return st;
    }
    if (t < 16.75) return null;
    if (t < 19.95) {
      const x = -2.0;
      this.emote('dale', 'crazy', t, 19.45, 19.95, 0.8);
      if (t < 16.95) return { x, y: 0, z: 9.45, h: Math.PI, pose: P.idle(t) };
      if (t < 17.25) return { x, y: 0, z: 9.45, h: Math.PI, pose: mix(P.idle(t), { py: -0.25, hipAX: -0.6, hipBX: -0.6, knAX: 1.0, knBX: 1.0, torX: 0.5, shAX: 0.6, shBX: 0.6 }, k(t, 16.95, 17.15)) };
      if (t < 17.65) {
        const u = k(t, 17.25, 17.65);
        return { x, y: lerp(0, LEVEL - 0.25, u) + Math.sin(u * Math.PI) * 0.9, z: lerp(9.45, 8.55, u), h: Math.PI, rx: 0, pose: mix(P.dive(t), P.swim(0), u) };
      }
      if (t < 19.35) {
        const u = k(t, 17.65, 19.35);
        return { x, y: LEVEL - 0.21 + Math.sin(t * 7) * 0.03, z: lerp(8.55, 6.5, u), h: Math.PI, pose: P.swim(t * 7) };
      }
      const u = ease.inOut(k(t, 19.35, 19.8));
      return { x, y: lerp(LEVEL - 0.21, 0, u), z: lerp(6.5, 5.55, u), h: Math.PI, pose: mix(P.swim(19.35 * 7), P.cheer(t), u) };
    }
    if (t < 31.95) return null;
    if (t < 36.4) {
      this.emote('dale', 'excl', t, 32.2, 33.5, 0.85);
      this.emote('dale', 'crazy', t, 35.6, 36.4, 0.85);
      const keys = [[31.95, 4.6, 0, 14.0], [33.55, 4.6, 0, 14.0], [34.0, 2.2, 0, 11.6], [34.35, 0.55, 0.2, 10.05], [35.15, 0.55, 0.2, 5.75], [35.6, 0.9, 0, 3.9]];
      const st = this.walker(keys, t, { run: true, idle: (tt) => (tt > 35.6 ? P.cheer(tt) : P.idle(tt)) });
      if (t < 33.55) st.h = face(4.6, 14.0, 0.5, 9.8);
      if (t > 35.6) st.h = 0.4;
      return st;
    }
    if (t < 43.0) {
      if (t < 40.4) return null;
      this.emote('dale', 'shock', t, 41.6, 42.95, 0.85);
      const keys = [[40.4, 3.9, 0, 13.6], [41.55, 0.25, 0, 9.35]];
      const st = this.walker(keys, t, { run: true, idle: (tt) => P.windmill(tt) });
      if (t > 41.55) { st.h = Math.PI; if (t > 42.6) st.pose = mix(P.windmill(42.6), P.idle(t), k(t, 42.6, 42.9)); }
      return st;
    }
    const b = this.boatState;
    if (t < 47.3) {
      // rowing (rowers face backwards)
      return { x: b.x + 0.35, y: b.y - 0.37, z: b.z, h: Math.PI / 2, pose: P.row(b.rowPh) };
    }
    if (t < 52.9) {
      if (t < 51.2) return { x: b.x + 0.35, y: b.y - 0.37, z: b.z, h: Math.PI / 2, pose: P.row(b.rowPh) };
      this.emote('dale', 'angry', t, 51.5, 52.85, 0.85);
      const u = ease.inOut(k(t, 51.2, 51.6));
      return { x: lerp(b.x + 0.35, D0, u), y: b.y - lerp(0.37, 0.3, u), z: lerp(b.z, 6.72, u), h: lerp(Math.PI / 2, Math.PI, u), pose: mix(P.row(b.rowPh), P.angry(t), u) };
    }
    if (t < 59.5) {
      if (t > 57.95) this.emote('dale', 'shock', t, 57.95, 59.45, 0.8);
      let y, ph;
      if (t < 56.0) { const u = k(t, 53.15, 56.0); y = lerp(-0.08, 1.05, u); ph = t * 6.5; }
      else { const u = k(t, 56.0, 59.5); y = lerp(1.05, 1.22, u); ph = 56 * 6.5 + (t - 56) * 2.5; }
      const z = lerp(6.72, 6.27, k(t, 52.9, 53.2));
      const st = { x: D0, y, z, h: Math.PI, pose: P.climb(ph) };
      if (t > 58.0) st.pose.headX = lerp(st.pose.headX, -0.85, k(t, 58.0, 58.3));
      return st;
    }
    if (t < 64.2) {
      if (t < 61.8) {
        this.emote('dale', 'shock', t, 60.55, 61.85, 0.85);
        const u = ease.inOut(k(t, 59.6, 60.5));
        const jerk = t > 60.55 ? Math.sin((t - 60.55) * 40) * 0.12 * (1 - k(t, 60.55, 61.2)) : 0;
        const pose = mix(P.climb(56 * 6.5 + 3.5 * 2.5), P.reach(t), u);
        pose.shAX += jerk; pose.elAX -= Math.abs(jerk) * 2;
        if (t > 61.55) { const g = k(t, 61.55, 61.8); pose.shAX = lerp(pose.shAX, -1.6, g); pose.shBX = lerp(pose.shBX, -1.4, g); }
        return { x: D0, y: lerp(1.22, 1.38, u), z: 6.27, h: Math.PI, pose };
      }
      if (t < 63.25) {
        const u = k(t, 61.8, 63.25);
        const y = lerp(1.38, LEVEL - 0.12, u * u) + Math.sin(u * Math.PI) * 0.35;
        return { x: lerp(D0, 2.3, u), y, z: lerp(6.27, 7.6, u), h: Math.PI, rx: -1.35 * ease.inOut(u), pose: P.fall(t) };
      }
      this.emote('dale', 'dizzy', t, 63.4, 64.2, 0.85);
      const u = k(t, 63.25, 63.6);
      return { x: 2.3, y: LEVEL - 0.12 + (1 - u) * -0.25 + Math.sin(t * 2.5) * 0.03, z: 7.6, h: Math.PI, pose: P.float(t) };
    }
    this.emote('dale', 'dizzy', t, 64.2, 67.5, 0.85);
    return { x: 2.3 + (t - 64.2) * 0.12, y: LEVEL - 0.12 + Math.sin(t * 2.5) * 0.03, z: 7.6, h: Math.PI + (t - 64.2) * 0.15, pose: P.float(t) };
  }

  youState(t) {
    const face = (x, z, tx, tz) => Math.atan2(tx - x, tz - z);
    if (t < 6.05) {
      this.emote('you', 'cool', t, 4.95, 6.0, 0.8);
      return { x: -1.8, y: 0, z: 4.2, h: 0.15, pose: t < 2.4 ? P.point(t) : mix(P.point(t), P.crossArms(t), k(t, 2.4, 2.8)) };
    }
    if (t < 10.75) {
      this.emote('you', 'shock', t, 9.9, 10.75, 0.8);
      const h = face(-0.6, 3.6, -2.6, 7.5);
      return { x: -0.6, y: 0, z: 3.6, h, pose: t > 9.9 ? mix(P.crossArms(t), P.shrug(t), k(t, 9.9, 10.1)) : P.crossArms(t) };
    }
    if (t < 16.75) {
      this.emote('you', 'happy', t, 15.4, 16.7, 0.8);
      return { x: 1.6, y: 0, z: 4.4, h: 0.3, pose: t > 15.4 ? mix(P.crossArms(t), P.cheer(t), k(t, 15.4, 15.6)) : P.crossArms(t) };
    }
    if (t < 19.95) {
      this.emote('you', 'angry', t, 17.3, 19.75, 0.85);
      const h = face(-0.5, 4.5, -2.0, 7.4);
      return { x: -0.5, y: 0, z: 4.5, h, pose: t > 17.2 ? mix(P.idle(t), P.angry(t), k(t, 17.2, 17.4)) : P.idle(t) };
    }
    if (t < 23.2) {
      this.emote('you', 'cool', t, 21.9, 23.1, 0.8);
      const push = k(t, 20.15, 20.45);
      const pose = t < 21.6 ? mix(P.idle(t), { shAX: -1.5, shBX: -1.5, elAX: -0.3, elBX: -0.3, torX: 0.3, hipAX: -0.4, knAX: 0.4, hipBX: 0.3 }, push) : mix({ shAX: -1.5, shBX: -1.5, torX: 0.3 }, P.crossArms(t), k(t, 21.6, 21.9));
      return { x: 3.6, y: 0, z: lerp(4.35, 4.6, push), h: 0, pose };
    }
    if (t < 28.0) {
      this.emote('you', 'sad', t, 23.5, 25.4, 0.8);
      return { x: 0.6, y: 0, z: 5.3, h: 0, pose: t < 25.4 ? P.shrug(t) : P.idle(t) };
    }
    if (t < 31.95) {
      this.emote('you', 'happy', t, 30.0, 31.2, 0.75);
      const st = this.walker([[28.0, -1.1, 0, 5.2], [30.4, -1.1, 0, 5.2], [31.2, -0.35, 0, 5.75], [31.6, -0.35, 0.2, 6.85]], t, { idle: (tt) => (tt < 30.4 ? P.point(tt) : P.idle(tt)), face: 0.2 });
      if (t < 30.4) st.h = 0.2;
      return st;
    }
    if (t < 36.4) {
      this.emote('you', 'shock', t, 35.0, 36.3, 0.8);
      const reach = k(t, 34.6, 35.0);
      const pose = t < 35.2 ? mix(P.idle(t), P.hold(t), reach) : P.hold(t);
      if (t > 34.9) pose.headY = lerp(0, 0.9, k(t, 34.9, 35.15)) * (1 - k(t, 35.5, 35.9)) + lerp(0, -0.6, k(t, 35.5, 35.9));
      return { x: -0.35, y: 0.2, z: 6.85, h: 0, pose };
    }
    if (t < 43.0) {
      this.emote('you', 'cool', t, 42.05, 42.95, 0.8);
      const pulling = (t > 39.55 && t < 40.95) || (t > 41.1 && t < 41.85);
      return { x: -1.85, y: 0, z: 4.55, h: 0.2, pose: pulling ? P.pull(t * 12) : (t > 42.0 ? P.crossArms(t) : P.idle(t)) };
    }
    if (t < 47.3) return null;
    if (t < 52.9) return { x: -1.2, y: 0, z: 3.2, h: 0.2, pose: t > 49.4 && t < 50.9 ? P.cheer(t) : P.crossArms(t) };
    if (t < 64.2) return { x: 0.9, y: 0, z: 3.6, h: 0.3, pose: P.crossArms(t) };
    this.emote('you', 'cool', t, 64.6, 67.5, 0.8);
    return { x: 4.2 - Math.sin(-0.5) * 0.05, y: 0.06, z: 3.4, h: -0.5, pose: P.lounge(t) };
  }

  pizzaState(t) {
    if (t < 25.3 || t > 36.4) return null;
    const hold = (tt) => P.hold(tt);
    if (t < 28.0) {
      this.emote('pizzaGuy', 'sad', t, 26.7, 27.95, 0.75);
      const st = this.walker([[25.3, 0.3, 0, 13.6], [26.5, 0.3, 0, 9.8]], t, { idle: (tt) => (tt > 26.7 ? P.shrug(tt) : hold(tt)) });
      if (t < 26.5) { const q = P.walk(t * 7.5); st.pose = { ...q, ...P.hold(t) }; }
      st.h = Math.PI;
      return st;
    }
    if (t < 31.95) {
      const st = this.walker([[28.0, 0.3, 0, 9.8], [30.4, 0.3, 0, 9.8], [31.2, -0.35, 0.2, 8.6], [31.6, -0.35, 0.2, 7.9]], t, { idle: hold });
      if (track([[28.0, 0.3, 0, 9.8], [30.4, 0.3, 0, 9.8], [31.2, -0.35, 0.2, 8.6], [31.6, -0.35, 0.2, 7.9]], t).moving) { const q = P.walk(t * 7.5); st.pose = { ...q, ...P.hold(t) }; }
      st.h = Math.PI;
      return st;
    }
    const pose = t < 35.2 ? P.hold(t) : mix(P.hold(t), P.idle(t), k(t, 35.2, 35.5));
    if (t > 34.9) pose.headY = -0.8 * k(t, 34.9, 35.2);
    return { x: -0.35, y: 0.2, z: 7.9, h: Math.PI, pose };
  }

  pizzaBox(t) {
    const pz = this.w.pizza;
    const carry = (p, st, fwd = 0.42, up = 1.1) => {
      p.root.updateMatrixWorld(true);
      V.set(0, up, fwd).applyMatrix4(p.root.matrixWorld);
      return V.clone();
    };
    if (t >= 25.3 && t < 35.0 && this.pizzaGuy.root.visible) {
      pz.visible = true;
      pz.position.copy(carry(this.pizzaGuy));
      pz.rotation.set(0, this.pizzaGuy.root.rotation.y, 0);
    } else if (t >= 35.0 && t < 36.4) {
      pz.visible = true;
      const a = carry(this.pizzaGuy), b = carry(this.you);
      const u = ease.inOut(k(t, 35.0, 35.3));
      pz.position.lerpVectors(a, b, u);
      pz.rotation.set(0, 0, 0);
    } else if (t >= 64.2) {
      pz.visible = true;
      this.you.root.updateMatrixWorld(true);
      V.set(0, 0.66, 0.22).applyMatrix4(this.you.root.matrixWorld);
      pz.position.copy(V);
      pz.rotation.set(-0.2, -0.5, 0);
    } else pz.visible = false;
  }

  // ---------- props ----------
  dirt(t) {
    const dc = this.w.dirtChunks, data = dc.userData.data;
    let n = 0;
    for (let i = 0; i < data.length; i++) {
      const d = data[i];
      const per = 0.55;
      const u = ((t / per + d.ph) % 1 + 1) % 1;
      const tl = t - u * per;
      const s = digP(tl);
      if (s <= 0 || s >= 1 || tl < 0.15) { M4.makeScale(0, 0, 0); dc.setMatrixAt(i, M4); continue; }
      const p = rr(s, d.side * 0.4);
      const dt = u * per;
      const x = p.x + p.nx * d.side * d.v * dt, z = p.z + p.nz * d.side * d.v * dt;
      const y = -0.6 + d.up * dt - 4.9 * dt * dt * 2.2;
      const sc = y < -0.3 ? 0 : d.sz;
      M4.compose(V.set(x, y, z), Q.setFromAxisAngle(UP, t * 5 + i), S3.setScalar(sc));
      dc.setMatrixAt(i, M4);
      n++;
    }
    dc.instanceMatrix.needsUpdate = true;
    dc.visible = n > 0;
  }

  bubbles(t, amt, lvl) {
    const b = this.w.bubbles, data = b.userData.data;
    b.visible = amt > 0.01;
    if (!b.visible) return;
    for (let i = 0; i < data.length; i++) {
      const d = data[i];
      const u = ((t / d.per + d.ph) % 1 + 1) % 1;
      const p = rr(d.s, d.n);
      const sc = d.sz * Math.pow(Math.sin(u * Math.PI), 0.6) * amt * (u > 0.92 ? 1.5 : 1);
      M4.compose(V.set(p.x, lvl + 0.02 + u * 0.06, p.z), Q.identity(), S3.set(sc, sc * 0.75, sc));
      b.setMatrixAt(i, M4);
    }
    b.instanceMatrix.needsUpdate = true;
  }

  splashes(t) {
    const w = this.w;
    let ringOn = false;
    for (const sp of [w.splashBlue, w.splashGreen]) sp.visible = false;
    for (const s of SPLASHES) {
      const dt = t - s.t;
      if (dt < 0 || dt > 1.1) continue;
      const mesh = s.green ? w.splashGreen : w.splashBlue;
      mesh.visible = true;
      const data = mesh.userData.data;
      for (let i = 0; i < data.length; i++) {
        const d = data[i];
        const y = LEVEL + d.up * dt - 9.8 * dt * dt * 0.6;
        const sc = y < LEVEL ? 0 : d.s * (1 - dt / 1.1) * 1.4;
        M4.compose(V.set(s.x + Math.cos(d.a) * d.v * dt * 0.6, y, s.z + Math.sin(d.a) * d.v * dt * 0.45), Q.identity(), S3.setScalar(sc));
        mesh.setMatrixAt(i, M4);
      }
      mesh.instanceMatrix.needsUpdate = true;
      ringOn = true;
      w.ring.position.set(s.x, LEVEL + 0.03, s.z);
      const r = 0.3 + dt * 1.6;
      w.ring.scale.set(r, r * 0.8, r);
      w.ringM.opacity = 0.85 * (1 - dt / 1.1);
      w.ringM.color.set(s.green ? '#d6ffb8' : '#ffffff');
    }
    w.ring.visible = ringOn;
  }

  barrelPour(t, lvl) {
    const b = this.barrel, s = this.stream;
    b.visible = t > 19.95 && t < 23.2;
    if (!b.visible) { s.visible = false; return; }
    const tip = 1.75 * ease.inOut(k(t, 20.3, 20.9));
    b.rotation.set(tip, 0, 0);
    // mouth of the barrel in world space
    b.updateMatrixWorld(true);
    V.set(0, 1.15, -0.42).applyMatrix4(b.matrixWorld);
    const on = t > 20.75 && t < 22.25;
    s.visible = on;
    if (on) {
      const top = V.clone();
      const bot = new THREE.Vector3(top.x, lvl, top.z + 0.25);
      const len = top.distanceTo(bot);
      const wob = 1 + Math.sin(t * 30) * 0.08;
      s.position.lerpVectors(top, bot, 0.5);
      s.scale.set(wob * (1 - k(t, 21.9, 22.25)), len, wob * (1 - k(t, 21.9, 22.25)));
      s.quaternion.setFromUnitVectors(UP, bot.clone().sub(top).normalize().negate());
    }
  }

  bridge(t) {
    const w = this.w;
    w.hinge.visible = t > 28.4;
    if (!w.hinge.visible) { w.dbParts.visible = false; for (const r of w.ropes) r.visible = false; return; }
    const NP = w.planks.length;
    w.planks.forEach((p, i) => {
      const t0 = 28.5 + i * (1.4 / NP);
      const u = k(t, t0, t0 + 0.28);
      p.visible = t > t0;
      p.position.y = 0.08 + (1 - ease.out(u)) * 1.4;
      p.rotation.z = (1 - u) * 0.4 * (i % 2 ? 1 : -1);
    });
    for (const b of w.beams) b.scale.z = Math.max(0.001, k(t, 28.4, 29.9));
    const ru = ease.back(k(t, 29.9, 30.4));
    w.rails.visible = t > 29.9;
    w.rails.scale.y = Math.max(0.001, ru);
    w.hinge.rotation.x = -bridgeAngle(t);

    // drawbridge hardware
    w.dbParts.visible = t > 36.9;
    const pu = ease.back(k(t, 36.9, 37.6));
    for (const p of w.posts) { p.scale.y = Math.max(0.001, pu); p.position.y = 2.6 * pu; }
    w.cross.visible = t > 37.5;
    w.cross.position.y = 5.1 + (1 - ease.out(k(t, 37.5, 37.85))) * 2.5;
    const hu = ease.back(k(t, 37.8, 38.2));
    w.pin.scale.setScalar(Math.max(0.001, hu));
    w.crank.scale.setScalar(Math.max(0.001, hu));
    w.crank.rotation.x = -bridgeAngle(t) * 4;
    const ropeU = k(t, 38.5, 39.2);
    w.hinge.updateMatrixWorld(true);
    w.ropes.forEach((r, i) => {
      const sx = i ? 1 : -1;
      r.visible = ropeU > 0;
      if (!r.visible) return;
      const a = new THREE.Vector3(sx * 1.25, 4.95, 5.45);
      const b = new THREE.Vector3(sx * 1.0, 0.15, 4.25).applyMatrix4(w.hinge.matrixWorld);
      const end = a.clone().lerp(b, ropeU);
      r.position.lerpVectors(a, end, 0.5);
      r.scale.set(1, Math.max(0.001, a.distanceTo(end)), 1);
      r.quaternion.setFromUnitVectors(UP, end.clone().sub(a).normalize());
    });
  }

  wall(t) {
    const WH = 3.1;
    for (const m of this.w.wallSegs) {
      const s = m.userData.s;
      const d = Math.min(s, 1 - s) * 2;
      const t0 = 47.8 + d * 1.9;
      const u = k(t, t0, t0 + 0.8);
      m.visible = u > 0;
      m.position.y = lerp(-WH / 2 - 0.05, WH / 2, ease.back(u));
    }
  }

  spikes(t) {
    const sp = this.w.spikes, data = sp.userData.data;
    sp.visible = t > 56.9;
    if (!sp.visible) return;
    let i = 0;
    for (const d of data) {
      let ds = Math.abs(d.s - S0); ds = Math.min(ds, 1 - ds) * 2;
      const t0 = 56.9 + ds * 2.6;
      const u = ease.back(k(t, t0, t0 + 0.35));
      const nx = d.tz, nz = -d.tx;
      for (const off of [-0.2, 0.2]) {
        M4.compose(V.set(d.x + nx * off, 3.1, d.z + nz * off), Q.identity(), S3.set(1, Math.max(0.001, u), 1));
        sp.setMatrixAt(i++, M4);
      }
    }
    sp.instanceMatrix.needsUpdate = true;
  }

  boat(t) {
    const w = this.w;
    const b = w.boat;
    b.visible = t > 43.0;
    let x = 5.6, z = 7.05, yaw = -Math.PI / 2, rowPh = 0, rowing = false;
    if (t < 47.3) {
      const u = k(t, 43.0, 46.9);
      x = lerp(5.6, 2.4, ease.out(u) * 0.3 + u * 0.7);
      rowPh = t * 5.5; rowing = u < 1;
    } else if (t < 60.0) {
      x = 2.4; rowPh = 46.9 * 5.5;
    } else {
      const u = ease.inOut(k(t, 60.0, 64.0));
      x = lerp(2.4, 4.7, u); z = lerp(7.05, 7.45, u); yaw = -Math.PI / 2 + u * 0.35;
      rowPh = 46.9 * 5.5;
    }
    const y = LEVEL + 0.24 + Math.sin(t * 3) * 0.03;
    b.position.set(x, y, z);
    b.rotation.set(Math.sin(t * 2.3) * 0.03, yaw, Math.sin(t * 2.7) * 0.04);
    w.oars.forEach((o, i) => {
      const s = i ? 1 : -1;
      o.rotation.y = rowing ? Math.sin(rowPh) * 0.5 * s : 0.2 * s;
      o.rotation.z = rowing ? (Math.cos(rowPh) * 0.25 - 0.1) * s : -0.15 * s;
    });
    return { x, y, z, rowPh };
  }
}

export { MOAT };
