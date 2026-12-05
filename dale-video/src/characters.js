// Low-poly jointed characters + pose library.
import * as THREE from 'three';
import { stripeTexture, emoteTexture } from './textures.js';
import { clamp } from './util.js';

export const LEG = 0.91; // pelvis height when standing

const std = (color, extra = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.8, metalness: 0, ...extra });

function mesh(geo, mat, parent, pos = [0, 0, 0], shadow = true) {
  const m = new THREE.Mesh(geo, mat);
  m.position.set(...pos);
  m.castShadow = shadow;
  m.receiveShadow = false;
  parent.add(m);
  return m;
}

function group(parent, pos = [0, 0, 0]) {
  const g = new THREE.Group();
  g.position.set(...pos);
  parent.add(g);
  return g;
}

const capsule = (r, len) => new THREE.CapsuleGeometry(r, len, 4, 10);

/**
 * spec: { skin, shirt, pants, shoes, hair: 'cornrows'|'short'|'cap', hairColor,
 *         coat: bool, coatColor, capColor, grin: bool }
 */
export function makePerson(spec) {
  const M = {
    skin: std(spec.skin, { roughness: 0.6 }),
    shirt: std(spec.shirt),
    pants: std(spec.pants),
    shoes: std(spec.shoes, { roughness: 0.5 }),
    hair: std(spec.hairColor || '#151515', { roughness: 0.7 }),
    white: std('#ffffff', { roughness: 0.3 }),
    dark: std('#1a1210', { roughness: 0.4 }),
  };
  const coat = spec.coat ? std(spec.coatColor || '#121214', { roughness: 0.5, metalness: 0.05 }) : null;
  const torsoMat = coat || M.shirt;

  const root = new THREE.Group();
  const pelvis = group(root, [0, LEG, 0]);

  // hips
  mesh(capsule(0.13, 0.12), M.pants, pelvis, [0, 0.02, 0]).rotation.z = Math.PI / 2;

  const torso = group(pelvis, [0, 0, 0]);
  const chest = mesh(capsule(0.16, 0.3), torsoMat, torso, [0, 0.3, 0]);
  chest.scale.set(1.25, 1, 0.78);
  mesh(new THREE.CylinderGeometry(0.055, 0.06, 0.1, 10), M.skin, torso, [0, 0.58, 0]);

  if (spec.coat) {
    // striped shirt showing in the open V of the coat
    const stripes = std('#ffffff', { map: stripeTexture() });
    const v = mesh(new THREE.PlaneGeometry(0.13, 0.3), stripes, torso, [0, 0.38, 0.128], false);
    v.rotation.x = -0.12;
    // lapels
    const lapel = std('#26262b', { roughness: 0.6 });
    for (const s of [-1, 1]) {
      const l = mesh(new THREE.BoxGeometry(0.06, 0.3, 0.02), lapel, torso, [s * 0.075, 0.4, 0.13], false);
      l.rotation.z = s * 0.28;
      l.rotation.x = -0.12;
    }
    // coat skirt hanging over the hips
    const skirt = new THREE.CylinderGeometry(0.21, 0.255, 0.42, 16, 1, true);
    const sk = mesh(skirt, new THREE.MeshStandardMaterial({ color: spec.coatColor || '#121214', roughness: 0.75, side: THREE.DoubleSide }), pelvis, [0, -0.13, 0]);
    sk.scale.z = 0.85;
    // collar
    const col = mesh(new THREE.TorusGeometry(0.085, 0.03, 6, 14, Math.PI * 1.3), coat, torso, [0, 0.56, -0.01]);
    col.rotation.x = Math.PI / 2 + 0.2;
    col.rotation.z = -Math.PI * 0.15 - Math.PI / 2 + Math.PI;
  }

  // head
  const neck = group(torso, [0, 0.6, 0]);
  const head = group(neck, [0, 0.15, 0]);
  const skull = mesh(new THREE.SphereGeometry(0.15, 18, 14), M.skin, head);
  skull.scale.set(0.95, 1.08, 1);
  // ears + nose
  for (const s of [-1, 1]) mesh(new THREE.SphereGeometry(0.035, 8, 6), M.skin, head, [s * 0.142, 0, 0.0]).scale.set(0.5, 1, 0.8);
  mesh(new THREE.SphereGeometry(0.03, 8, 6), M.skin, head, [0, -0.01, 0.15]).scale.set(1, 0.9, 1.1);
  // eyes
  for (const s of [-1, 1]) {
    mesh(new THREE.SphereGeometry(0.03, 10, 8), M.white, head, [s * 0.055, 0.03, 0.128], false).scale.set(1, 1.15, 0.6);
    mesh(new THREE.SphereGeometry(0.016, 8, 6), std(spec.eyeColor || '#5a3a1c', { roughness: 0.2 }), head, [s * 0.055, 0.03, 0.145], false);
    const brow = mesh(new THREE.BoxGeometry(0.055, 0.012, 0.012), M.hair, head, [s * 0.056, 0.075, 0.135], false);
    brow.rotation.z = s * -0.12;
  }
  // mouth
  if (spec.grin) {
    // big open grin: dark half-disc mouth with a row of teeth
    const mouthM = new THREE.MeshStandardMaterial({ color: '#3a0f0c', roughness: 0.5, side: THREE.DoubleSide });
    const mouth = mesh(new THREE.CircleGeometry(0.055, 16, Math.PI, Math.PI), mouthM, head, [0, -0.04, 0.142], false);
    mouth.scale.set(1, 0.8, 1);
    mouth.rotation.x = -0.25;
    const teeth = mesh(new THREE.BoxGeometry(0.096, 0.017, 0.01), M.white, head, [0, -0.047, 0.146], false);
    teeth.rotation.x = -0.25;
  } else {
    const m = mesh(new THREE.TorusGeometry(0.04, 0.008, 6, 12, Math.PI), M.dark, head, [0, -0.045, 0.136], false);
    m.rotation.z = Math.PI;
  }

  // hair
  if (spec.hair === 'cornrows') {
    // scalp cap, tilted back so the hairline sits high on the forehead
    const capG = new THREE.Group();
    capG.scale.set(0.95, 1.08, 1.0);
    head.add(capG);
    const cap = mesh(new THREE.SphereGeometry(0.152, 18, 12, 0, Math.PI * 2, 0, Math.PI * 0.52), M.hair, capG, [0, 0, 0]);
    cap.rotation.x = -0.6;
    // braided rows running from the hairline (front, ~40deg up) over the top to the nape
    for (let i = -3; i <= 3; i++) {
      const x = i * 0.037;
      const R = Math.sqrt(0.156 * 0.156 - x * x);
      const geo = new THREE.TorusGeometry(R, 0.018, 6, 22, Math.PI * 0.95);
      geo.rotateZ(-0.5);
      geo.rotateY(Math.PI / 2);
      mesh(geo, M.hair, capG, [x, 0, 0]);
    }
    // two hanging braids beside the ears (as in the reference photo)
    for (const s of [-1, 1]) {
      for (let j = 0; j < 6; j++) {
        mesh(new THREE.SphereGeometry(0.022 - j * 0.0015, 8, 6), M.hair, head, [s * (0.122 + j * 0.004), -0.03 - j * 0.042, -0.02 - j * 0.012]);
      }
    }
  } else if (spec.hair === 'short') {
    const cap = mesh(new THREE.SphereGeometry(0.162, 18, 12, 0, Math.PI * 2, 0, Math.PI * 0.5), M.hair, head, [0, 0.015, -0.01]);
    cap.scale.set(1, 1.12, 1.05);
    cap.rotation.x = -0.2;
    const fringe = mesh(new THREE.SphereGeometry(0.08, 10, 6), M.hair, head, [0.03, 0.12, 0.09]);
    fringe.scale.set(1.5, 0.5, 0.7);
  } else if (spec.hair === 'cap') {
    const cm = std(spec.capColor || '#d32f2f');
    const cap = mesh(new THREE.SphereGeometry(0.162, 18, 12, 0, Math.PI * 2, 0, Math.PI * 0.5), cm, head, [0, 0.02, 0]);
    cap.scale.set(1, 0.95, 1.05);
    const bill = mesh(new THREE.CylinderGeometry(0.12, 0.12, 0.015, 16, 1, false, -Math.PI / 2, Math.PI), cm, head, [0, 0.03, 0.1]);
    bill.scale.set(1, 1, 0.9);
  }

  // arms
  const arm = (s) => {
    const sh = group(torso, [s * 0.235, 0.49, 0]);
    const sleeve = coat || M.shirt;
    mesh(new THREE.SphereGeometry(0.075, 10, 8), sleeve, sh, [0, 0, 0]);
    mesh(capsule(0.056, 0.2), sleeve, sh, [0, -0.14, 0]);
    const el = group(sh, [0, -0.29, 0]);
    mesh(capsule(0.05, 0.19), spec.coat ? coat : (spec.longSleeves ? M.shirt : M.skin), el, [0, -0.12, 0]);
    const hand = group(el, [0, -0.28, 0]);
    mesh(new THREE.SphereGeometry(0.055, 10, 8), M.skin, hand).scale.set(0.8, 1, 0.9);
    return { sh, el, hand };
  };
  const A = arm(1), B = arm(-1);

  // legs
  const leg = (s) => {
    const hip = group(pelvis, [s * 0.095, 0, 0]);
    mesh(capsule(0.08, 0.3), M.pants, hip, [0, -0.2, 0]);
    const kn = group(hip, [0, -0.43, 0]);
    mesh(capsule(0.066, 0.3), M.pants, kn, [0, -0.2, 0]);
    const foot = mesh(new THREE.BoxGeometry(0.11, 0.08, 0.25), M.shoes, kn, [0, -0.42, 0.05]);
    foot.geometry.translate(0, 0, 0);
    return { hip, kn };
  };
  const LA = leg(1), LB = leg(-1);

  root.traverse((o) => { if (o.isMesh) o.castShadow = true; });

  return {
    root, pelvis, torso, neck, head,
    shA: A.sh, elA: A.el, handA: A.hand,
    shB: B.sh, elB: B.el, handB: B.hand,
    hipA: LA.hip, knA: LA.kn, hipB: LB.hip, knB: LB.kn,
  };
}

// ---------- poses ----------
// A pose is a flat object of joint angles (radians). Missing keys = 0.

export function applyPose(p, q) {
  p.pelvis.position.set(q.px || 0, LEG + (q.py || 0), q.pz || 0);
  p.pelvis.rotation.set(q.pelX || 0, q.pelY || 0, q.pelZ || 0);
  p.torso.rotation.set(q.torX || 0, q.torY || 0, q.torZ || 0);
  p.neck.rotation.set(q.headX || 0, q.headY || 0, q.headZ || 0);
  p.shA.rotation.set(q.shAX || 0, q.shAY || 0, q.shAZ || 0);
  p.shB.rotation.set(q.shBX || 0, q.shBY || 0, q.shBZ || 0);
  p.elA.rotation.set(q.elAX || 0, 0, 0);
  p.elB.rotation.set(q.elBX || 0, 0, 0);
  p.hipA.rotation.set(q.hipAX || 0, 0, q.hipAZ || 0);
  p.hipB.rotation.set(q.hipBX || 0, 0, q.hipBZ || 0);
  p.knA.rotation.set(q.knAX || 0, 0, 0);
  p.knB.rotation.set(q.knBX || 0, 0, 0);
}

export function mix(a, b, w) {
  const o = {};
  const keys = new Set([...Object.keys(a), ...Object.keys(b)]);
  for (const key of keys) o[key] = (a[key] || 0) * (1 - w) + (b[key] || 0) * w;
  return o;
}

export const P = {
  idle(t) {
    const br = Math.sin(t * 2.2) * 0.02;
    return { shAZ: 0.09 + br, shBZ: -0.09 - br, elAX: -0.15, elBX: -0.15, torX: br * 0.5, headX: -br };
  },
  walk(ph, amp = 1) {
    const s = Math.sin(ph), c = Math.cos(ph);
    return {
      hipAX: -s * 0.5 * amp, hipBX: s * 0.5 * amp,
      knAX: Math.max(0, -c) * 0.7 * amp + 0.05, knBX: Math.max(0, c) * 0.7 * amp + 0.05,
      shAX: s * 0.45 * amp, shBX: -s * 0.45 * amp, shAZ: 0.08, shBZ: -0.08,
      elAX: -0.3, elBX: -0.3,
      py: -Math.abs(c) * 0.03 * amp, torY: s * 0.08 * amp, torX: 0.03,
    };
  },
  sneak(ph) {
    const q = P.walk(ph, 0.8);
    return { ...q, py: q.py - 0.08, torX: 0.35, headX: -0.3, shAX: -0.6 + q.shAX * 0.3, shBX: -0.6 + q.shBX * 0.3, elAX: -1.2, elBX: -1.2, hipAX: q.hipAX - 0.3, hipBX: q.hipBX - 0.3, knAX: q.knAX + 0.5, knBX: q.knBX + 0.5 };
  },
  run(ph) {
    const s = Math.sin(ph), c = Math.cos(ph);
    return {
      hipAX: -s * 1.0 - 0.15, hipBX: s * 1.0 - 0.15,
      knAX: Math.max(0, -c) * 1.6 + 0.2, knBX: Math.max(0, c) * 1.6 + 0.2,
      shAX: s * 1.0, shBX: -s * 1.0, shAZ: 0.15, shBZ: -0.15,
      elAX: -1.5, elBX: -1.5,
      py: -0.06 + Math.abs(c) * 0.08, torX: 0.3, headX: -0.2, torY: s * 0.12,
    };
  },
  swim(ph) {
    return {
      pelX: Math.PI / 2 - 0.15, py: -0.75, headX: -1.0,
      shAX: -ph, shBX: -ph + Math.PI, shAZ: 0.15, shBZ: -0.15, elAX: -0.3, elBX: -0.3,
      hipAX: Math.sin(ph * 2) * 0.35, hipBX: -Math.sin(ph * 2) * 0.35, knAX: 0.2, knBX: 0.2,
      torY: Math.sin(ph) * 0.2,
    };
  },
  dive(t) {
    return { pelX: 0.9, headX: -0.3, shAX: -2.9, shBX: -2.9, hipAX: 0.2, hipBX: 0.2, knAX: 0.1, knBX: 0.1 };
  },
  sit() {
    return { py: -0.42, hipAX: -1.5, hipBX: -1.5, knAX: 1.5, knBX: 1.5, torX: -0.12, shAZ: 0.15, shBZ: -0.15, elAX: -0.6, elBX: -0.6, shAX: -0.25, shBX: -0.25 };
  },
  row(ph) {
    const s = Math.sin(ph);
    return {
      py: -0.5, hipAX: -1.35, hipBX: -1.35, knAX: 1.2, knBX: 1.2,
      torX: 0.15 + s * 0.3, headX: -0.15 - s * 0.25,
      shAX: -1.2 - s * 0.5, shBX: -1.2 - s * 0.5, shAZ: 0.35, shBZ: -0.35,
      elAX: -0.5 + s * 0.45, elBX: -0.5 + s * 0.45,
    };
  },
  climb(ph) {
    const s = Math.sin(ph);
    return {
      shAX: -2.75 + s * 0.35, shBX: -2.75 - s * 0.35, shAZ: 0.25, shBZ: -0.25,
      elAX: -0.45 - Math.max(0, s) * 0.6, elBX: -0.45 - Math.max(0, -s) * 0.6,
      hipAX: -0.7 + s * 0.45, hipBX: -0.7 - s * 0.45, knAX: 1.1 - s * 0.4, knBX: 1.1 + s * 0.4,
      torX: 0.08, headX: -0.45, pz: -0.05,
    };
  },
  reach(t) {
    return { shAX: -3.05, shBX: -2.4, shAZ: 0.12, shBZ: -0.3, elAX: -0.1, elBX: -0.6, hipAX: -0.8, hipBX: -0.3, knAX: 1.2, knBX: 0.6, headX: -0.6, torX: 0.05 };
  },
  fall(t) {
    const w = Math.sin(t * 20);
    return {
      shAZ: 2.3 + w * 0.5, shBZ: -2.3 + w * 0.5, shAX: -0.5, shBX: -0.5, elAX: -0.5, elBX: -0.5,
      hipAX: -0.6 + w * 0.5, hipBX: -0.6 - w * 0.5, knAX: 0.8, knBX: 0.8, headX: 0.4,
    };
  },
  float(t) {
    const w = Math.sin(t * 2) * 0.08;
    return { pelX: -Math.PI / 2 + 0.15, py: -0.82, shAZ: 1.3 + w, shBZ: -1.3 - w, elAX: -0.2, elBX: -0.2, hipAZ: 0.25, hipBZ: -0.25, headX: 0.25 };
  },
  cheer(t) {
    const w = Math.sin(t * 12) * 0.25;
    return { shAZ: 2.7 + w, shBZ: -2.7 - w, elAX: -0.3, elBX: -0.3, py: Math.abs(Math.sin(t * 6)) * 0.12, headX: -0.15 };
  },
  angry(t) {
    const w = Math.sin(t * 22);
    return { shAX: -1.1, shBX: -1.1, shAZ: 0.35, shBZ: -0.35, elAX: -1.5 + w * 0.35, elBX: -1.5 - w * 0.35, torX: 0.18, headY: Math.sin(t * 9) * 0.25, py: -0.03, hipAX: -0.1, knAX: 0.15, knBX: 0.1 };
  },
  crossArms(t) {
    const br = Math.sin(t * 2) * 0.015;
    return { shAX: -0.45, shBX: -0.45, shAY: -1.05, shBY: 1.05, shAZ: 0.12, shBZ: -0.12, elAX: -1.45, elBX: -1.4, torX: -0.06 + br, headX: -0.08 };
  },
  shrug(t) {
    return { shAZ: 0.55, shBZ: -0.55, shAX: -0.25, shBX: -0.25, elAX: -1.3, elBX: -1.3, headZ: 0.18, headX: -0.05 };
  },
  hold(t) {
    return { shAX: -0.85, shBX: -0.85, shAY: -0.25, shBY: 0.25, elAX: -0.65, elBX: -0.65, shAZ: 0.05, shBZ: -0.05 };
  },
  pull(ph) {
    const s = Math.sin(ph);
    return { shAX: -2.0 + s * 0.6, shBX: -2.0 - s * 0.6, elAX: -0.5, elBX: -0.5, torX: -0.25, hipAX: -0.35, knAX: 0.5, hipBX: 0.25, knBX: 0.1, py: -0.06 };
  },
  windmill(t) {
    const a = t * 16;
    return { shAX: -a, shBX: -a + Math.PI, shAZ: 1.2, shBZ: -1.2, torX: -0.35, hipAX: 0.3, hipBX: -0.4, knBX: 0.4, headX: 0.3 };
  },
  point(t) {
    return { shAX: -1.55, shAZ: 0.1, elAX: -0.05, shBZ: -0.12, elBX: -0.2, headX: -0.05 };
  },
  lounge(t) {
    const q = P.sit();
    return { ...q, torX: -0.45, shAX: -2.7, shBX: -2.7, shAZ: 0.6, shBZ: -0.6, elAX: -2.0, elBX: -2.0, headX: 0.25, hipAX: -1.25, hipBX: -1.25, knAX: 0.6, knBX: 0.6 };
  },
};

// ---------- emotes ----------
const emoteCache = {};
export function makeEmote(scene, type) {
  const mat = new THREE.SpriteMaterial({ map: emoteCache[type] || (emoteCache[type] = emoteTexture(type)), depthTest: false, transparent: true });
  const s = new THREE.Sprite(mat);
  s.renderOrder = 999;
  s.visible = false;
  scene.add(s);
  return s;
}

/** Show an emote sprite above a world point between t0..t1 with a pop. */
export function showEmote(sprite, t, t0, t1, pos, size = 0.75) {
  if (t < t0 || t > t1) { sprite.visible = false; return; }
  sprite.visible = true;
  const a = clamp((t - t0) / 0.18), b = clamp((t1 - t) / 0.15);
  const pop = a < 1 ? 1 - Math.pow(1 - a, 3) * Math.cos(a * 6) : 1;
  const s = size * Math.min(pop, b) * (1 + Math.sin(t * 9) * 0.03);
  sprite.scale.set(s, s, s);
  sprite.position.set(pos.x, pos.y + Math.sin(t * 5) * 0.05, pos.z);
}
