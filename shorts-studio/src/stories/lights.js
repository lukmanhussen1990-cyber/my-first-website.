// "THE CHRISTMAS LIGHT WAR" — 31 shots anchored to the narration.
import * as THREE from 'three';
import { Character, basePose, push, POWER, idle, sit, armsUp, slump, lookAt } from '../engine/character.js';
import { makeLot, LOT, lotY } from '../engine/sets.js';
import { makeCart, sign, box, instanced } from '../engine/props.js';
import { canvasTex, fitFont } from '../engine/textures.js';
import { mat } from '../engine/materials.js';
import { makeSuburb, makeSpace, SUB, makeBeanie, makeDog, makeLadder, makeBalloon, makeRocket, makePhone, makePlug, makeSparks, makeBeam } from '../engine/xmas.js';
import { V, lerp, clamp, ramp, smooth, easeInOut, easeOut, easeIn, TAU } from '../engine/util.js';

export const WORDS = '/assets/lights/words.json';

const YOU = { shirt: 0xc62828, sleeves: 'long', zip: true, pants: 0x2f3b55, shoes: 0x3a2a1a, sole: 0x221a12, hair: 'short', hairColor: 0x5a3820 };
const RIVAL = { shirt: 0x6a3fa6, pants: 0x6a3fa6, sleeves: 'long', stripes: 0xffffff, zip: true, collar: 0x6a3fa6,
  hair: 'slick', hairColor: 0x1d1714, mustache: 0x2b1b12, sunglasses: true, browColor: 0x1d1714 };
const OLD_YOU = { shirt: 0x8e2f2a, sleeves: 'long', buttons: true, collar: 0xf2efe6, pants: 0xb9a780, hair: 'short', hairColor: 0xeeeeee, browColor: 0xcfcfcf, glasses: true, skin: 0xebc29f };
const OLD_RIVAL = { ...RIVAL, hair: 'bald', hairColor: 0xf0f0f0, mustache: 0xf2f2f2, browColor: 0xdddddd, skin: 0xebc29f };
const ASTRO = { shirt: 0xeef1f5, pants: 0xeef1f5, sleeves: 'long', zip: true, hair: 'buzz', hairColor: 0x2b2018, shoes: 0xcfd6de };

const e3 = (x = 0, y = 0, z = 0) => ({ x, y, z });
const put = (o, p) => { if (o.parent !== p) p.add(o); };
const TREE = V(0, 0, -0.4);
const punch = (lt, t0, amt = 0.14, d = 0.28) => (lt < t0 ? 1 : 1 - amt * Math.sin(Math.PI * clamp((lt - t0) / d)) * Math.exp(-(lt - t0) * 2));

function wavePose(t, side = 'r', ph = 0) {
  const p = idle(t);
  const S = side + 'Shoulder', E = side + 'Elbow', sx = side === 'l' ? 1 : -1;
  p[S] = e3(-0.25, 0, sx * (2.55 + Math.sin(t * 9 + ph) * 0.3)); p[E] = e3(-0.5);
  return p;
}
function crouchPose(t) {
  const p = basePose();
  p.lHip.x = p.rHip.x = -1.6; p.lKnee.x = p.rKnee.x = 2.2; p.lAnkle.x = p.rAnkle.x = -0.6; p.hipsY = -0.45; p.spine.x = 0.35;
  p.rShoulder = e3(-1.1, 0, -0.1); p.rElbow = e3(-0.6); p.lShoulder = e3(-0.6, 0, 0.2); p.lElbow = e3(-0.8);
  return p;
}
function climbPose(t, reach = 0) {
  const p = basePose();
  p.lHip.x = -0.7; p.lKnee.x = 0.8; p.rHip.x = -0.15; p.rKnee.x = 0.2; p.spine.x = 0.15;
  p.lShoulder = e3(-2.2 - 0.6 * reach, 0, 0.2); p.lElbow = e3(-0.4 + 0.3 * reach);
  p.rShoulder = e3(-1.6 - 1.2 * reach, 0, -0.2); p.rElbow = e3(-0.5 + 0.4 * reach);
  p.neck.x = -0.35 - 0.25 * reach;
  return p;
}
function old(p) { p.spine.x += 0.16; p.neck.x -= 0.1; return p; }

export function build(stage) {
  const scene = stage.scene;
  const sub = stage.addSet(makeSuburb());
  const subDay = stage.addSet(sub.day);
  const space = stage.addSet(makeSpace());
  const lot = stage.addSet(makeLot());
  sub.fence.visible = false;
  sub.tree.position.copy(TREE); sub.tree.scale.setScalar(0.85);
  sub.outlet.position.set(0.55, 0.62, 4.75); sub.outlet.rotation.set(0, 0, 0);
  const post = box(0.12, 0.75, 0.12, mat(0x5a3a22), 0.55, 0.37, 4.68); sub.group.add(post);
  const existing = makePlug(0x1f7a3a, 1.2); existing.position.set(0.55, 0.73, 4.85); sub.group.add(existing);

  // HARDWARE sign over the store facade (lot set is daytime)
  const hw = sign('HARDWARE', 14, 1.8, { bg: '#c62828', fg: '#ffffff' }); hw.position.set(0, 5.6, -6.94); lot.group.add(hw);

  const you = new Character(YOU), rival = new Character(RIVAL), oldYou = new Character(OLD_YOU), oldRival = new Character(OLD_RIVAL), astro = new Character(ASTRO);
  makeBeanie(you, 0x2e7d32); makeBeanie(oldYou, 0x2e7d32);
  const mask = box(0.25, 0.05, 0.27, mat(0x1d3f8a), 0, 0.09, 0.0); astro.faceRoot.add(mask);
  const dog = makeDog();
  const ladderY = makeLadder(5.5), ladderR = makeLadder(9);
  ladderY.rotation.order = 'YXZ'; ladderR.rotation.order = 'YXZ';
  // lean ladders against the tree: local +z points at the trunk, lean = pitch
  const lean = (lad, side, pitch) => { lad.position.set(side * 2.9, 0, TREE.z); lad.rotation.set(pitch, side < 0 ? Math.PI / 2 : -Math.PI / 2, 0); };
  const climb = (ch, lad, h) => { put(ch.root, lad); ch.root.position.set(0, h, -0.32); ch.root.rotation.set(0, 0, 0); };
  const balloon = makeBalloon(), rocket = makeRocket(), phone = makePhone('NASA');
  const plugY = makePlug(0xc62828, 1.4), plugR = makePlug(0x6a3fa6, 1.4);
  const sparks = makeSparks(40, 3), beam = makeBeam();
  const cart = makeCart();
  const boxTex = canvasTex(256, 256, (c, w, h) => { c.fillStyle = '#ffffff'; c.fillRect(0, 0, w, h); c.fillStyle = 'rgba(0,0,0,0.25)'; c.fillRect(0, h * 0.78, w, h * 0.22); c.fillStyle = '#ffffff'; c.textAlign = 'center'; fitFont(c, 'LIGHTS', w * 0.8, 60); c.fillText('LIGHTS', w / 2, h * 0.92); for (let i = 0; i < 5; i++) { c.beginPath(); c.arc(w * (0.2 + i * 0.15), h * 0.4 + (i % 2) * 18, 16, 0, TAU); c.fillStyle = ['#ffd02a', '#ff2a2a', '#2aff4a', '#2a7bff', '#ff7a1a'][i]; c.fill(); } });
  const pile = [];
  for (let i = 0; i < 46; i++) { const lv = Math.floor(i / 6), k = i % 6; pile.push({ x: -0.16 + (k % 2) * 0.32 + (lv % 2) * 0.05, y: 0.62 + lv * 0.21, z: -0.3 + Math.floor(k / 2) * 0.3, w: 0.3, h: 0.2, d: 0.28, ry: (i * 0.37) % 0.3 - 0.15, color: [0x2e7d32, 0xc62828, 0x1e88e5, 0xf9a825][i % 4] }); }
  cart.add(instanced(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshStandardMaterial({ map: boxTex, roughness: 0.6 }), pile));

  const ACT = [you.root, rival.root, oldYou.root, oldRival.root, astro.root, dog, ladderY, ladderR, balloon, rocket, phone, plugY, plugR, sparks, beam, cart];
  ACT.forEach((o) => scene.add(o));
  const only = (...objs) => { for (const o of ACT) { put(o, scene); o.visible = objs.includes(o); } };
  const S = (st, t) => sub.setState(st, t);
  const snowAt = (c, t, fall, wind) => sub.snow.userData.update(t, c, fall, wind);
  const yYard = V(-2.4, 0, 4.0), hYard = V(2.4, 0, 4.0);

  const shots = [
    // 1 — Your neighbor puts up Christmas lights,
    { at: 'Your neighbor puts', set: sub, run: ({ t, lt, at, stage }) => {
      only(you.root);
      const sw = ramp(lt, at('Christmas'), at('Christmas') + 0.45);
      S({ yBasic: 0.32, hBasic: sw > 0 ? 1 : 0, hBasicSweep: 1, hWin: true, tree: 0, star: true }, t);
      sub.hl.basic.userData.set(1, t, sw);
      you.place(-1.6, 0, 4.6, Math.PI / 2 + 0.2).setPose(idle(t)).setFace({ brow: -0.3, mouth: 'line', look: 0.4 });
      stage.cam(V(-4.0, 1.75, 6.3), V(6.0, 3.0, 0.2), { fov: 40, t, shake: 0.006, dof: 0.6, focusAt: V(6.5, 3, 0) });
      stage.shadowAt(V(2, 0, 2), 12);
    } },
    // 2 — and his are brighter than yours.
    { at: 'and his are', set: sub, run: ({ t, lt, at, stage }) => {
      only(you.root);
      const k = ramp(lt, at('brighter'), at('brighter') + 0.3);
      S({ yBasic: 0.28 + 0.1 * Math.sin(t * 23), hBasic: 1 + 0.5 * k, hOutline: k, tree: 0 }, t);
      sub.hl.outline.userData.set(1.3, t, k);
      you.place(-1.6, 0, 4.6, Math.PI / 2 + 0.2).setPose(idle(t)).setFace({ brow: -0.8, mouth: 'frown', eyes: 'squint', look: 0.5 });
      stage.cam(V(-14, 1.7, 13.5), V(3.5, 2.6, -0.5), { fov: 42, t, shake: 0.005 });
      stage.shadowAt(V(0, 0, 2), 14);
    } },
    // 3 — So you, being a genius,
    { at: 'So you being', set: sub, run: ({ t, lt, dur, stage }) => {
      only(you.root);
      S({ yBasic: 0.3, hBasic: 1.5, hOutline: 1.3, tree: 0.8 }, t);
      you.place(-1.6, 0, 4.6, Math.PI / 2 - 0.6).setPose(idle(t));
      const smug = lt > dur * 0.35;
      you.setFace({ brow: smug ? 0.7 : 0, eyes: smug ? 'squint' : 'open', mouth: smug ? 'smile' : 'line', look: smug ? -0.5 : 0 });
      const h = you.headPos(), yaw = Math.PI / 2 - 0.6, d = 0.85 - 0.15 * easeInOut(lt / dur);
      stage.cam(V(h.x + Math.sin(yaw) * d + 0.15, h.y - 0.02, h.z + Math.cos(yaw) * d - 0.2), V(h.x, h.y - 0.07, h.z), { fov: 32, t, shake: 0.004, dof: 0.8, focusAt: h });
      stage.shadowAt(V(-1.6, 0, 4.6), 5);
    } },
    // 4 — buy every light at the hardware store
    { at: 'buy every light', set: lot, whip: 0.14, run: ({ t, lt, stage }) => {
      only(you.root, cart);
      const z = -5.6 + 1.6 * lt;
      you.place(0.1, 0, z, 0).setPose(push(t, { freq: 1.0, stride: 0.3, lean: 0.4 }));
      cart.position.set(0.1, 0, z + 1.1); cart.rotation.set(0, Math.sin(t * 3) * 0.04, 0);
      you.setFace({ brow: 0.6, mouth: 'grin', eyes: 'squint' });
      stage.cam(V(1.6, 1.0, z + 5.6), V(0.1, 2.1, z + 0.4), { fov: 48, t, shake: 0.01, dof: 0.4, focusAt: V(0, 1.5, z + 0.8) });
      stage.shadowAt(V(0, 0, z), 7);
    } },
    // 5 — and staple them to the dog.
    { at: 'and staple them', set: sub, run: ({ t, lt, at, stage }) => {
      only(you.root, dog, sparks);
      S({ yBasic: 0.3, hBasic: 1.5, hOutline: 1.3, tree: 0.8 }, t);
      dog.position.set(-3.6, 0, 5.2); dog.rotation.y = 0.5; dog.userData.lights.userData.set(1.2, t);
      dog.userData.head.rotation.set(0.15, -0.3, 0.1 * Math.sin(t * 2));
      you.place(-4.35, 0, 5.0, 0.9).setPose(crouchPose(t)).setFace({ brow: 0.5, mouth: 'grin', eyes: 'squint' });
      const st = at('staple');
      sparks.position.copy(dog.position).add(V(-0.15, 0.55, 0.05)); sparks.userData.update(lt - st - 0.05);
      stage.cam(V(-3.0, 0.75, 7.0), V(-3.75, 0.6, 5.1), { fov: 40 * punch(lt, st), t, shake: 0.006, dof: 0.9, focusAt: V(-3.6, 0.6, 5.2) });
      stage.shadowAt(V(-3.6, 0, 5), 5);
    } },
    // 6 — He does his whole fucking roof.
    { at: 'He does his whole', set: sub, run: ({ t, lt, at, stage }) => {
      only(rival.root);
      const sw = ramp(lt, at('whole') - 0.05, at('whole') + 0.55);
      S({ yBasic: 0.3, hBasic: 1.5, hOutline: 1.5, hFull: sw > 0 ? 1.3 : 0, hFullSweep: sw, tree: 0.8 }, t);
      rival.place(SUB.himX - 1.2, 0, 3.6, Math.PI + 0.3).setPose(lookAt(rival, idle(t), V(SUB.himX, 5, -1.5))).setFace({ brow: 0.6, mouth: 'grin', eyes: 'squint' });
      stage.cam(V(SUB.himX - 3.4, 0.9, 8.6 - 0.5 * easeOut(lt / 1.3)), V(SUB.himX + 0.3, 4.4, -1.0), { fov: 46, t, shake: 0.006 });
      stage.shadowAt(V(SUB.himX, 0, 2), 9);
    } },
    // 7 — You do the street.
    { at: 'You do the street', set: sub, run: ({ t, lt, dur, stage }) => {
      only();
      const sw = ramp(lt, 0.05, dur * 0.75);
      S({ yBasic: 1.3, yOutline: 1.3, yFull: 1.3, hBasic: 1.5, hOutline: 1.5, hFull: 1.3, street: 1.3, streetSweep: sw, tree: 1 }, t);
      stage.cam(V(-26, 8.5, 17), V(-4, 0, 8), { fov: 50, t, shake: 0.004 });
      stage.shadowAt(V(-6, 0, 6), 16);
    } },
    // 8 — You can't say anything.
    { at: "You can't say", set: subDay, run: ({ t, lt, stage }) => {
      only(you.root, rival.root);
      S({ day: true, yBasic: 0.6, yOutline: 0.6, yFull: 0.5, hBasic: 0.6, hOutline: 0.6, hFull: 0.5, street: 0.4, tree: 0.6 }, t);
      you.place(-0.62, 0, 5.0, Math.PI / 2 - 0.35).setPose(idle(t)).setFace({ brow: -0.2, mouth: 'smile', eyes: 'squint', look: 0.6 * Math.sign(Math.sin(t * 7)) });
      rival.place(0.62, 0, 5.0, -Math.PI / 2 + 0.35).setPose(idle(t, { phase: 1 })).setFace({ brow: -0.2, mouth: 'smile', eyes: 'squint', look: 0.6 * Math.sign(Math.sin(t * 6 + 1)) });
      stage.cam(V(0.1, 1.6, 8.6), V(0, 1.45, 5.0), { fov: 46, t, shake: 0.005, dof: 0.6, focusAt: V(0, 1.6, 5) });
      stage.shadowAt(V(0, 0, 5), 6);
    } },
    // 9 — Saying something makes it a competition.
    { at: 'Saying something', set: subDay, run: ({ t, lt, dur, stage }) => {
      only(you.root, rival.root);
      S({ day: true, yBasic: 0.6, yOutline: 0.6, yFull: 0.5, hBasic: 0.6, hOutline: 0.6, hFull: 0.5, street: 0.4, tree: 0.6 }, t);
      you.place(-0.62, 0, 5.0, Math.PI / 2 - 0.35).setPose(idle(t)).setFace({ brow: -0.9, mouth: 'teeth', eyes: 'squint', look: 1 });
      rival.place(0.62, 0, 5.0, -Math.PI / 2 + 0.35).setPose(idle(t, { phase: 1 })).setFace({ brow: -0.9, mouth: 'teeth', eyes: 'squint', look: -1 });
      const k = easeInOut(lt / dur), hr = rival.headPos();
      stage.cam(V(-1.3 + 0.15 * k, 1.78, 4.62 + 0.05 * k), V(hr.x, hr.y - 0.1, hr.z), { fov: 36, t, shake: 0.004, dof: 0.8, focusAt: hr });
      stage.shadowAt(V(0, 0, 5), 5);
    } },
    // 10 — So you both wave every morning like you're just really fucking festive.
    { at: 'So you both wave', set: subDay, run: ({ t, lt, at, stage }) => {
      only(you.root, rival.root);
      S({ day: true, yBasic: 0.6, yOutline: 0.6, yFull: 0.5, hBasic: 0.6, hOutline: 0.6, hFull: 0.5, street: 0.4, tree: 0.6 }, t);
      you.place(-0.62, 0, 5.0, 0.5).setPose(wavePose(t, 'r')).setFace({ brow: 0.6, mouth: 'teeth', eyes: 'squint' });
      rival.place(0.62, 0, 5.0, -0.5).setPose(wavePose(t, 'l', 1.3)).setFace({ brow: 0.6, mouth: 'teeth', eyes: 'squint' });
      stage.cam(V(0.0, 1.5, 8.8), V(0, 1.55, 5.0), { fov: 50 * punch(lt, at('festive')), t, shake: 0.005, dof: 0.5, focusAt: V(0, 1.6, 5) });
      stage.shadowAt(V(0, 0, 5), 6);
    } },
    // 11 — You plug everything in.
    { at: 'You plug everything', set: sub, run: ({ t, lt, at, stage, fx }) => {
      only(plugY, sparks);
      const tin = at('in') + 0.05, k = smooth(lt / tin);
      S({ yBasic: 0.4, hBasic: 1.5, hOutline: 1.5, hFull: 1.3, street: 0, tree: 1 }, t);
      plugY.position.set(0.48 + 0.0, 0.73 + 0.0, 4.82 + 0.35 * (1 - k)); plugY.rotation.set(0, Math.PI, 0);
      plugY.position.set(0.62, 0.51, 4.82 + 0.35 * (1 - k));
      sparks.position.set(0.62, 0.51, 4.85); sparks.userData.update(lt - tin);
      fx.flash(lt > tin ? 0.5 * Math.exp(-(lt - tin) * 12) : 0, '#fff4c2');
      stage.cam(V(1.15, 0.85, 5.75), V(0.58, 0.58, 4.75), { fov: 34 * punch(lt, tin, 0.1), t, shake: 0.004 + (lt > tin ? 0.02 * Math.exp(-(lt - tin) * 8) : 0), dof: 1.2, focusAt: V(0.58, 0.6, 4.8) });
      stage.shadowAt(V(0.5, 0, 4.7), 3);
    } },
    // 12 — The whole city goes dark.
    { at: 'The whole city', set: sub, run: ({ t, lt, dur, stage }) => {
      only();
      const k = ramp(lt, 0.1, dur * 0.85);
      S({ yBasic: 1.5, yOutline: 1.5, yFull: 1.5, street: 1.4, hWin: k < 0.5, tree: k < 0.6 ? 1 : 0, city: 1 - k, bg: true, bgK: 1 - k, lamps: k < 0.7, star: k < 0.6 }, t);
      stage.cam(V(-11, 1.6, 15), V(-17, 10, -80), { fov: 52, t, shake: 0.004 });
      stage.shadowAt(V(-4, 0, 3), 14);
    } },
    // 13 — Except your house.
    { at: 'Except your house', set: sub, run: ({ t, lt, dur, stage }) => {
      only();
      S({ yBasic: 1.6, yOutline: 1.6, yFull: 1.6, street: 1.4, hWin: false, tree: 0, star: false, city: 0, bg: false, lamps: false }, t);
      const k = easeOut(lt / dur);
      stage.cam(V(SUB.youX + 2.6, 1.1, 11.5 - 1.2 * k), V(SUB.youX + 0.4, 3.0, -0.5), { fov: 46, t, shake: 0.004 });
      stage.shadowAt(V(SUB.youX, 0, 2), 10);
    } },
    // 14 — Genius.
    { at: 'Genius', set: sub, run: ({ t, lt, stage }) => {
      only(you.root);
      S({ yBasic: 1.6, yOutline: 1.6, yFull: 1.6, street: 1.4, hWin: false, tree: 0, star: false, city: 0, bg: false, lamps: false }, t);
      you.place(-2.8, 0, 6.2, Math.PI - 0.5).setPose(idle(t)).setFace({ brow: 0.8, mouth: 'grin', eyes: 'squint' });
      const h = you.headPos();
      stage.cam(V(h.x + 0.35, h.y - 0.02, h.z - 0.8), V(h.x, h.y - 0.07, h.z), { fov: 32 * punch(lt, 0.05, 0.1), t, shake: 0.004, dof: 0.8, focusAt: h });
      stage.shadowAt(V(-2.8, 0, 6), 5);
    } },
    // 15 — Wait.
    { at: 'Wait', set: sub, run: ({ t, lt, dur, stage }) => {
      only(you.root);
      const k = smooth(lt / dur);
      S({ yBasic: 1.6, yOutline: 1.6, yFull: 1.6, street: 1.4, hWin: true, hBasic: 0.8 * k, tree: 0, star: false, city: 0, bg: false, lamps: false }, t);
      you.place(-2.8, 0, 6.2, Math.PI - 0.5);
      const p = idle(t); p.neck.y = 0.5 * k; p.head.y = 0.4 * k; you.setPose(p).setFace({ brow: 1, mouth: 'line', eyes: 'wide', look: k });
      const h = you.headPos();
      stage.cam(V(h.x + 0.35, h.y - 0.02, h.z - 0.8), V(h.x, h.y - 0.07, h.z), { fov: 32, t, shake: 0.004, dof: 0.8, focusAt: h });
      stage.shadowAt(V(-2.8, 0, 6), 5);
    } },
    // 16 — He built a fucking power plant.
    { at: 'He built a', set: sub, whip: 0.14, whipDir: -1, run: ({ t, lt, dur, stage }) => {
      only();
      S({ yBasic: 1.2, yOutline: 1.2, yFull: 1.2, street: 1.2, hBasic: 2.2, hOutline: 2.2, hFull: 2.2, plant: true, tree: 0, star: false, city: 0, bg: false, lamps: false }, t);
      const k = easeInOut(lt / dur);
      stage.cam(V(SUB.himX - 4.5, 1.0 + 1.2 * k, 11.5), V(SUB.himX + 6, 11 + 4 * k, -32), { fov: 50, t, shake: 0.005 });
      stage.shadowAt(V(SUB.himX, 0, -6), 20);
    } },
    // 17 — His house is so bright planes start landing on it.
    { at: 'His house is', set: sub, run: ({ t, lt, dur, stage }) => {
      only();
      S({ yBasic: 1.2, yOutline: 1.2, yFull: 1.2, street: 1.2, hBasic: 2.6, hOutline: 2.6, hFull: 2.6, plant: true, jet: true, tree: 0, star: false, city: 0, bg: false, lamps: false }, t);
      const k = easeOut(lt / dur);
      sub.jet.position.set(lerp(42, SUB.himX + 3, k), lerp(42, 11, k), lerp(-62, -4, k));
      sub.jet.lookAt(SUB.himX, 6, -1.5); sub.jet.rotateX(0.18);
      stage.cam(V(-3.5, 1.5, 9.5), V(5, 8, -6), { fov: 54, t, shake: 0.008 + 0.01 * k });
      stage.shadowAt(V(SUB.himX, 0, 0), 14);
    } },
    // 18 — You wrap a hot air balloon in lights.
    { at: 'You wrap a', set: sub, run: ({ t, lt, dur, stage }) => {
      only(balloon, you.root);
      S({ yBasic: 1.2, yOutline: 1.2, yFull: 1.2, street: 1.2, hBasic: 2, hOutline: 2, hFull: 2, tree: 0, star: false, city: 0, bg: false, lamps: false }, t);
      const y = 1.0 + 4.5 * easeIn(lt / dur);
      balloon.position.set(-4.6, y - 1.0, 5.2); balloon.userData.lights.userData.set(1.5, t); balloon.userData.flame.scale.setScalar(0.8 + 0.3 * Math.sin(t * 20));
      put(you.root, balloon); you.root.position.set(0, 0.0, 0); you.root.rotation.set(0, 0.4, 0);
      you.setPose(wavePose(t, 'r')).setFace({ brow: 0.6, mouth: 'grin', eyes: 'squint' });
      stage.cam(V(-1.8, 1.0, 12.5), V(-4.6, 5.0 + y * 0.5, 5), { fov: 50, t, shake: 0.005 });
      stage.shadowAt(V(-4.6, 0, 5), 10);
    } },
    // 19 — He launches his into orbit.
    { at: 'He launches his', set: sub, whip: 0.14, run: ({ t, lt, dur, stage }) => {
      only(rocket);
      S({ yBasic: 1.2, yOutline: 1.2, yFull: 1.2, street: 1.2, hBasic: 2, hOutline: 2, hFull: 2, tree: 0, star: false, city: 0, bg: false, lamps: false }, t);
      const y = 1.5 + 18 * easeIn(clamp(lt / dur));
      rocket.position.set(SUB.himX + 2.0, y, -7); rocket.rotation.set(0, t, 0); rocket.userData.lights.userData.set(1.6, t); rocket.userData.flame.scale.set(1, 0.8 + 0.4 * Math.sin(t * 30), 1);
      stage.cam(V(SUB.himX - 2.5, 0.9, 11), V(SUB.himX + 2, 5 + y * 0.6, -7), { fov: 54, t, shake: 0.02 });
      stage.shadowAt(V(SUB.himX, 0, -4), 14);
    } },
    // 20 — NASA calls.
    { at: 'NASA calls', set: sub, run: ({ t, lt, stage }) => {
      only(you.root, phone);
      S({ yBasic: 1.2, yOutline: 1.2, yFull: 1.2, street: 1.2, hBasic: 2, hOutline: 2, hFull: 2, tree: 0, star: false, city: 0, bg: false, lamps: false }, t);
      you.place(-2.8, 0, 6.2, Math.PI - 0.3);
      const p = idle(t); p.rShoulder = e3(-1.1, 0, -0.15); p.rElbow = e3(-1.2); you.setPose(p).setFace({ brow: 1, mouth: 'open', eyes: 'wide' });
      const hp = you.world('rWrist', [0, -0.12, 0.02]);
      phone.position.copy(hp); phone.lookAt(hp.clone().add(V(0.15, 0.25, -1))); phone.rotateZ(Math.sin(t * 60) * 0.04);
      stage.cam(hp.clone().add(V(0.12, 0.2, -0.75)), hp.clone().add(V(0, 0.02, 0)), { fov: 36, t, shake: 0.004, dof: 1.4, focusAt: hp });
      stage.shadowAt(V(-2.8, 0, 6), 4);
    } },
    // 21 — The astronauts can't sleep.
    { at: 'The astronauts', set: space, run: ({ t, lt, dur, stage }) => {
      only(astro.root);
      space.setState({ moonString: 0, moonWrap: 0, mars: 0, station: true, speck: 1.6 }, t);
      astro.place(18, 26.6 + Math.sin(t * 1.3) * 0.05, 33.4, 0.2);
      const pa = idle(t); pa.lShoulder = e3(-2.4, 0, 0.5); pa.lElbow = e3(-1.6); pa.rShoulder = e3(-0.4, 0, -0.6); pa.rElbow = e3(-0.3); pa.lHip.x = -0.3; pa.rKnee.x = 0.5;
      astro.setPose(pa).setFace({ brow: -1, eyes: 'squint', mouth: 'teeth' });
      const ha = astro.headPos();
      stage.cam(V(ha.x + 0.5, ha.y + 0.15, ha.z + 1.9 - 0.2 * easeOut(lt / dur)), V(ha.x, ha.y - 0.35, ha.z), { fov: 40, t, shake: 0.004, dof: 0.6, focusAt: ha });
      stage.shadowAt(V(18, 28, 30), 6);
    } },
    // 22 — You string lights to the moon.
    { at: 'You string lights', set: space, run: ({ t, lt, dur, stage }) => {
      only();
      space.setState({ moonString: 1.4, moonSweep: ramp(lt, 0.05, dur * 0.8), moonWrap: lt > dur * 0.75 ? 1.4 : 0, mars: 0, speck: 1.6 }, t);
      const k = easeInOut(lt / dur);
      stage.cam(V(40 - 8 * k, 66, 95 - 8 * k), V(-28, 32, -25), { fov: 48, t, shake: 0.003 });
    } },
    // 23 — He does fucking Mars.
    { at: 'He does fucking Mars', set: space, whip: 0.14, run: ({ t, lt, dur, stage }) => {
      only();
      space.setState({ moonString: 1.4, moonWrap: 1.4, mars: 1.6, marsSweep: ramp(lt, at2(lt), 0.75), speck: 1.6 }, t);
      const k = easeOut(lt / dur);
      stage.cam(V(90 + 14 - 3 * k, -6, -120 + 22 - 4 * k), V(90, -10, -120), { fov: 40 * punch(lt, 0.42, 0.1), t, shake: 0.004 });
    } },
    // 24 — Fifty years later,
    { at: 'Fifty years later', set: sub, run: ({ t, lt, dur, stage, fx }) => {
      only(oldYou.root, oldRival.root);
      S({ yBasic: 1, yOutline: 1, yFull: 1, hBasic: 1, hOutline: 1, hFull: 1, street: 0, tree: 1, star: true, snow: true }, t);
      oldYou.place(-0.75, 0, 5.4, Math.PI / 2 - 0.35).setPose(old(idle(t))).setFace({ brow: -0.7, mouth: 'line', eyes: 'squint' });
      oldRival.place(0.75, 0, 5.4, -Math.PI / 2 + 0.35).setPose(old(idle(t, { phase: 1 }))).setFace({ brow: -0.7, mouth: 'line', eyes: 'squint' });
      snowAt(V(0, 1, 7), t, 2.6, 2.4);
      fx.flash(1 - smooth(lt / 0.4));
      stage.cam(V(0.1, 1.65, 9.6 - 0.6 * easeOut(lt / dur)), V(0, 1.75, 4.8), { fov: 48, t, shake: 0.006 });
      stage.shadowAt(V(0, 0, 4), 8);
    } },
    // 25 — you're both ninety, on ladders, in a blizzard,
    { at: "you're both ninety", set: sub, run: ({ t, lt, stage }) => {
      only(oldYou.root, oldRival.root, ladderY, ladderR);
      S({ yBasic: 1, yOutline: 1, yFull: 1, hBasic: 1, hOutline: 1, hFull: 1, street: 0, tree: 1, star: true, snow: true }, t);
      lean(ladderY, -1, 0.36); lean(ladderR, 1, 0.3);
      climb(oldYou, ladderY, 1.4); climb(oldRival, ladderR, 1.9);
      oldYou.setPose(old(climbPose(t, 0.2))).setFace({ brow: -1, mouth: 'teeth', eyes: 'squint' });
      oldRival.setPose(old(climbPose(t + 1, 0.3))).setFace({ brow: -1, mouth: 'teeth', eyes: 'squint' });
      snowAt(V(0, 2, 7), t, 2.8, 3.0);
      stage.cam(V(0.2, 2.9, 10.8), V(0, 2.9, -0.4), { fov: 54, t, shake: 0.008 });
      stage.shadowAt(V(0, 0, 4), 8);
    } },
    // 26 — fighting over the last outlet.
    { at: 'fighting over', set: sub, run: ({ t, lt, dur, stage }) => {
      only(plugY, plugR);
      S({ yBasic: 1, yOutline: 1, yFull: 1, hBasic: 1, hOutline: 1, hFull: 1, street: 0, tree: 1, star: true, snow: true }, t);
      const j = Math.sin(t * 18) * 0.02;
      plugY.position.set(0.47 + j, 0.51 + Math.abs(j), 4.95 + 0.05 * Math.sin(t * 11)); plugY.rotation.set(0.2, Math.PI - 0.5, 0);
      plugR.position.set(0.69 - j, 0.5, 4.95 + 0.05 * Math.sin(t * 13 + 1)); plugR.rotation.set(0.2, Math.PI + 0.5, 0);
      snowAt(V(0.6, 1, 5.5), t, 2.4, 2.4);
      stage.cam(V(0.62, 0.78, 5.85), V(0.56, 0.57, 4.75), { fov: 36, t, shake: 0.008, dof: 1.2, focusAt: V(0.56, 0.55, 4.85) });
      stage.shadowAt(V(0.5, 0, 4.8), 3);
    } },
    // 27 — He reaches for the star.
    { at: 'He reaches for', set: sub, run: ({ t, lt, dur, stage }) => {
      only(oldRival.root, ladderR);
      S({ yBasic: 1, yOutline: 1, yFull: 1, hBasic: 1, hOutline: 1, hFull: 1, street: 0, tree: 1, star: true, snow: true }, t);
      lean(ladderR, 1, 0.3);
      climb(oldRival, ladderR, 5.6 + 0.4 * smooth(lt / dur));
      oldRival.setPose(old(climbPose(t, smooth(lt / dur)))).setFace({ brow: 0.4, mouth: 'teeth', eyes: 'squint' });
      snowAt(V(0.8, 6, 5), t, 3, 3);
      stage.cam(V(6.6, 3.4, 4.8), V(2.1, 6.6, -0.4), { fov: 50, t, shake: 0.006 });
      stage.shadowAt(V(0.5, 3, 3), 9);
    } },
    // 28 — The ladder slips.
    { at: 'The ladder slips', set: sub, run: ({ t, lt, dur, stage }) => {
      only(oldRival.root, ladderR);
      S({ yBasic: 1, yOutline: 1, yFull: 1, hBasic: 1, hOutline: 1, hFull: 1, street: 0, tree: 1, star: true, snow: true }, t);
      const k = easeIn(clamp(lt / (dur * 1.1)));
      lean(ladderR, 1, 0.3 - 1.0 * k);
      climb(oldRival, ladderR, 6.0);
      const p = old(climbPose(t, 1)); armsUp(p, t, 1.2); oldRival.setPose(p).setFace({ brow: 1, mouth: 'open', eyes: 'wide' });
      snowAt(V(1, 4, 6), t, 3, 3);
      stage.cam(V(4.8, 3.6, 11.0), V(2.0, 4.8, -0.4), { fov: 54, t, shake: 0.01 });
      stage.shadowAt(V(1, 2, 4), 9);
    } },
    // 29 — He finally fucking saw the light.
    { at: 'He finally fucking', set: sub, run: ({ t, lt, at, dur, stage }) => {
      only(oldRival.root, beam);
      S({ yBasic: 1, yOutline: 1, yFull: 1, hBasic: 1, hOutline: 1, hFull: 1, street: 0, tree: 1, star: true, snow: true }, t);
      oldRival.place(3.1, 0.13, 5.6, 0); oldRival.root.rotation.set(-Math.PI / 2, 0, 0.4);
      const p = basePose(); p.lShoulder = e3(0, 0, 0.5); p.rShoulder = e3(0, 0, -0.5); p.lHip.z = 0.1; p.rHip.z = -0.1; oldRival.setPose(p).setFace({ eyes: 'closed', mouth: 'smile', brow: 0.3 });
      beam.position.set(3.1, 0, 4.7); beam.userData.setLevel(smooth((lt - at('saw') + 0.35) / 0.4));
      snowAt(V(3, 1, 6), t, 1.4, 1.0);
      stage.cam(V(4.7, 3.0, 7.6), V(3.1, 0.35, 4.7), { fov: 46, t, shake: 0.003 });
      stage.shadowAt(V(3, 0, 6), 6);
    } },
    // 30 — You plug your lights into his outlet.
    { at: 'You plug your lights', set: sub, run: ({ t, lt, at, stage, fx }) => {
      only(plugY);
      const tin = at('outlet') - 0.05, k = smooth(lt / tin);
      const swapped = lt > tin + 0.08;
      S({ yBasic: swapped ? 2 : 1, yOutline: swapped ? 2 : 1, yFull: swapped ? 2 : 1, hBasic: swapped ? 0 : 1, hOutline: swapped ? 0 : 1, hFull: swapped ? 0 : 1, hWin: !swapped, street: 0, tree: 1, star: true, snow: true }, t);
      plugY.position.set(0.62, 0.51, 4.82 + 0.4 * (1 - k)); plugY.rotation.set(0, Math.PI, 0);
      snowAt(V(0.6, 1, 5.5), t, 2.2, 2.0);
      fx.flash(swapped ? 0.35 * Math.exp(-(lt - tin) * 10) : 0, '#fff4c2');
      stage.cam(V(1.25, 0.95, 6.1), V(0.4, 0.75, 3.5), { fov: 40, t, shake: 0.004, dof: 1.0, focusAt: V(0.58, 0.58, 4.85) });
      stage.shadowAt(V(0.5, 0, 4.8), 4);
    } },
    // 31 — Merry fucking Christmas.
    { at: 'Merry fucking Christmas', set: sub, run: ({ t, lt, at, stage }) => {
      only(oldYou.root);
      S({ yBasic: 2, yOutline: 2, yFull: 2, hBasic: 0, hOutline: 0, hFull: 0, hWin: false, street: 0, tree: 1, star: true, snow: true }, t);
      oldYou.place(-2.6, 0, 6.6, 0.25).setPose(old(idle(t))).setFace({ brow: 0.7, mouth: 'grin', eyes: 'squint' });
      snowAt(V(-2.6, 1, 7.5), t, 2.2, 2.0);
      const h = oldYou.headPos();
      stage.cam(V(h.x + 0.25, h.y + 0.05, h.z + 1.05), V(h.x, h.y - 0.12, h.z), { fov: 38 * punch(lt, at('Christmas'), 0.12, 0.35), t, shake: 0.004, dof: 0.7, focusAt: h });
      stage.shadowAt(V(-2.6, 0, 6.6), 5);
    } },
  ];
  function at2() { return 0.05; }
  return { shots, duration: 39.6 };
}
