// "THE CHECKOUT RACE" — shot list. Every shot is anchored to a phrase in the narration,
// so cuts land on the words. Each run() is a pure function of time.
import { Character, basePose, push, POWER, idle, sit, armsUp, slump, lookAt, makeBaby } from '../engine/character.js';
import { makeStore, makeLot, makeFreeway, makeCliff, makeOcean, makeBeach, makeNursery, STORE, LOT, lotY, FWY, fwyCartZ, waveH } from '../engine/sets.js';
import { makeCart, fillCart, makeBaguette, makePizzaBox, makeChicken, makeCoupons, makeScooter, makeSplash, sign } from '../engine/props.js';
import { V, lerp, clamp, ramp, smooth, easeInOut, easeOut, easeIn, TAU } from '../engine/util.js';

export const WORDS = '/assets/checkout/words.json';

// ---------- cast ----------
const YOU = { shirt: 0xd8433a, pants: 0x3a5f9e, hair: 'short', hairColor: 0x5a3820 };
const RIVAL = { shirt: 0x6a3fa6, pants: 0x6a3fa6, sleeves: 'long', stripes: 0xffffff, zip: true, collar: 0x6a3fa6,
  hair: 'slick', hairColor: 0x1d1714, mustache: 0x2b1b12, sunglasses: true, browColor: 0x1d1714 };
const OLD_YOU = { shirt: 0x8e2f2a, sleeves: 'long', buttons: true, collar: 0xf2efe6, pants: 0xb9a780, hair: 'short',
  hairColor: 0xeeeeee, browColor: 0xcfcfcf, glasses: true, skin: 0xebc29f };
const OLD_RIVAL = { ...RIVAL, hair: 'bald', hairColor: 0xf0f0f0, mustache: 0xf2f2f2, browColor: 0xdddddd, skin: 0xebc29f };
const CASHIER = { shirt: 0xf2f2f2, pants: 0x333333, apron: 0x2f8f57, hair: 'short', hairColor: 0xd8b25a };

const CART_OFF = 1.1;
const fwd = (yaw) => V(Math.sin(yaw), 0, Math.cos(yaw));
const e3 = (x = 0, y = 0, z = 0) => ({ x, y, z });
let SCENE = null;
const put = (obj, parent) => { if (obj.parent !== parent) parent.add(obj); };

// ---------- poses ----------
function pushCart(ch, cart, x, z, yaw, t, o = {}) {
  ch.place(x, 0, z, yaw).setPose(push(t, o));
  const f = fwd(yaw);
  cart.position.set(x + f.x * CART_OFF, 0, z + f.z * CART_OFF);
  cart.rotation.set(0, yaw + (o.cartYaw ?? 0), 0);
}
// Place the cart, derive the pusher behind it.
function cartFirst(ch, cart, cx, cz, yaw, t, o = {}) {
  const f = fwd(yaw);
  pushCart(ch, cart, cx - f.x * CART_OFF, cz - f.z * CART_OFF, yaw, t, o);
}
function ridePose(t) {
  const p = basePose();
  p.lHip.x = -0.55; p.rHip.x = -0.35; p.lKnee.x = 0.75; p.rKnee.x = 0.55; p.lAnkle.x = -0.2; p.rAnkle.x = -0.2;
  p.spine.x = 0.42; p.neck.x = -0.35; p.head.x = -0.12;
  for (const s of ['l', 'r']) { const sx = s === 'l' ? 1 : -1; p[s + 'Shoulder'] = e3(-0.95, 0, sx * 0.12); p[s + 'Elbow'] = e3(-0.62); }
  p.hipsY = -0.12 + Math.sin(t * 31) * 0.006;
  return p;
}
function ride(ch, cart) { put(ch.root, cart); ch.root.position.set(0, 0.1, -0.98); ch.root.rotation.set(0, 0, 0); }
function sitCartPose(t) {
  const p = sit({ thigh: 1.75, knee: 1.95, lean: 0.12 });
  for (const s of ['l', 'r']) { const sx = s === 'l' ? 1 : -1; p[s + 'Shoulder'] = e3(-0.45, 0, sx * 0.42); p[s + 'Elbow'] = e3(-0.75); }
  p.spine.x = 0.08 + Math.sin(t * 1.3) * 0.02;
  return p;
}
function sitIn(ch, cart) { put(ch.root, cart); ch.root.position.set(0, -0.22, -0.02); ch.root.rotation.set(0, 0, 0); }
function paddlePose(t, side = -1, rate = 1.5) {
  const p = sit({ thigh: 1.75, knee: 1.95 });
  const s = Math.sin(t * TAU * rate);
  const A = side < 0 ? 'r' : 'l', B = side < 0 ? 'l' : 'r', m = side < 0 ? 1 : -1;
  p.spine.y = m * (-0.35 + 0.28 * s); p.spine.x = 0.25 + 0.15 * Math.max(0, s);
  p[A + 'Shoulder'] = e3(-0.55 + 0.95 * s, 0, m * -0.32); p[A + 'Elbow'] = e3(-0.45);
  p[B + 'Shoulder'] = e3(-1.25 + 0.6 * s, 0, m * -0.62); p[B + 'Elbow'] = e3(-1.05);
  return p;
}
function scooterPose(t) {
  const p = sit({ thigh: 1.45, knee: 1.45, lean: 0.2 });
  for (const s of ['l', 'r']) { const sx = s === 'l' ? 1 : -1; p[s + 'Shoulder'] = e3(-0.95, 0, sx * 0.16); p[s + 'Elbow'] = e3(-0.5); }
  p.neck.x = -0.25; p.head.x = -0.05;
  p.spine.x += Math.sin(t * 7) * 0.006;
  return p;
}
function onScooter(ch, sc) { put(ch.root, sc); ch.root.position.set(0, -0.2, -0.16); ch.root.rotation.set(0, 0, 0); }
function cashierPose(t) {
  const p = idle(t, { phase: 2 });
  for (const s of ['l', 'r']) { const sx = s === 'l' ? 1 : -1; p[s + 'Shoulder'] = e3(-0.5, 0, sx * 0.1); p[s + 'Elbow'] = e3(-0.75); }
  return p;
}
function startledPose(t, k) {
  const p = cashierPose(t);
  for (const s of ['l', 'r']) { const sx = s === 'l' ? 1 : -1; p[s + 'Shoulder'] = e3(lerp(-0.5, -0.6, k), 0, sx * lerp(0.1, 1.9, k)); p[s + 'Elbow'] = e3(lerp(-0.75, -1.0, k)); }
  p.spine.x = lerp(0.02, -0.25, k); p.head.x = lerp(0, -0.15, k);
  return p;
}
function wave(p, t) { p.rShoulder = e3(-0.35, 0, -2.45 + Math.sin(t * 11) * 0.28); p.rElbow = e3(-0.45); return p; }
function proudPose(t) {
  const p = idle(t);
  p.spine.x = -0.06;
  for (const s of ['l', 'r']) { const sx = s === 'l' ? 1 : -1; p[s + 'Shoulder'] = e3(0.15, 0, sx * 0.55); p[s + 'Elbow'] = e3(-1.75, sx * 0.4, 0); }
  return p;
}
function old(p) { p.spine.x += 0.18; p.neck.x -= 0.1; return p; }
function liftPose(t, k = 1) {
  const p = idle(t);
  const b = Math.sin(t * 5) * 0.04;
  for (const s of ['l', 'r']) { const sx = s === 'l' ? 1 : -1; p[s + 'Shoulder'] = e3(lerp(-0.5, -2.8, k) + b, 0, sx * lerp(0.2, -0.06, k)); p[s + 'Elbow'] = e3(lerp(-1.4, -0.45, k)); }
  p.spine.x = -0.12 * k; p.neck.x = -0.3 * k;
  return p;
}
function holdBaby(ch, baby) {
  const a = ch.world('lWrist', [0, -0.08, 0]), b = ch.world('rWrist', [0, -0.08, 0]);
  baby.position.copy(a).add(b).multiplyScalar(0.5); baby.position.y -= 0.05; baby.scale.setScalar(1.35);
  baby.rotation.set(0, ch.root.rotation.y, 0);
}

export function build(stage) {
  SCENE = stage.scene;
  const store = stage.addSet(makeStore());
  const lot = stage.addSet(makeLot());
  const fwy = stage.addSet(makeFreeway());
  const cliff = stage.addSet(makeCliff());
  const ocean = stage.addSet(makeOcean());
  const beach = stage.addSet(makeBeach());
  const nursery = stage.addSet(makeNursery());
  const lane1 = store.lanes[0];

  const you = new Character(YOU), rival = new Character(RIVAL);
  const youA = new Character({ ...YOU, apron: 0x2f8f57, lei: 0xff5fa2 }), rivalA = new Character({ ...RIVAL, apron: 0x2f8f57, lei: 0xffd54f });
  const oldYou = new Character(OLD_YOU), oldRival = new Character(OLD_RIVAL);
  const cash1 = new Character(CASHIER), cash2 = new Character({ ...CASHIER, hairColor: 0x9a9a9a, shirt: 0xe9eef5 });

  const cartY = makeCart(); fillCart(cartY, { count: 6, seed: 3, jug: true });
  const cartR = makeCart(); fillCart(cartR, { count: 24, seed: 8, pile: true });
  const chicken = makeChicken(); chicken.position.set(0, 1.0, -0.33); cartR.add(chicken);
  const bagIn = makeBaguette(); bagIn.position.set(0.13, 1.02, 0.12); bagIn.rotation.set(0.55, 0, -0.3); cartY.add(bagIn);
  const pizIn = makePizzaBox(); pizIn.position.set(0.0, 1.42, -0.02); pizIn.rotation.set(0.12, 0.3, 0.06); cartR.add(pizIn);
  const paddleB = makeBaguette(), paddleP = makePizzaBox();
  const scY = makeScooter(0xc62828), scR = makeScooter(0x6a3fa6);
  const coupons = makeCoupons();
  const splashA = makeSplash(46, 3), splashB = makeSplash(40, 9);
  const scanItem = makePizzaBox();
  const babyY = makeBaby(0x9cc9f2), babyR = makeBaby(0xb7e3b1);
  babyY.position.set(-0.05, 0.9, 0); babyR.position.set(-0.05, 0.9, 0);
  const liftY = makeBaby(0x9cc9f2), liftR = makeBaby(0xb7e3b1);
  const alohaSign = sign('ALOHA MARKET', 2.6, 0.62, { bg: '#ff7043', fg: '#ffffff' });
  alohaSign.position.set(3.4, 2.75, 0.3); alohaSign.rotation.y = -Math.PI / 2; alohaSign.visible = false; store.group.add(alohaSign);

  const ACTORS = [you.root, rival.root, youA.root, rivalA.root, oldYou.root, oldRival.root, cash1.root, cash2.root,
    cartY, cartR, scY, scR, coupons, paddleB, paddleP, splashA, splashB, scanItem, liftY, liftR];
  ACTORS.forEach((o) => SCENE.add(o));
  const only = (...objs) => {
    for (const o of ACTORS) { put(o, SCENE); o.visible = objs.includes(o); }
    bagIn.visible = true; pizIn.visible = true;
  };
  const storeState = (o = {}) => {
    store.setLane2(!!o.lane2); store.setAloha(false); alohaSign.visible = !!o.aloha; store.doorOpen = o.door ?? 0;
    lane1.userData.screen.userData.set(o.screen ?? 'WELCOME', o.screenColors ?? {});
    lane1.userData.laserM.color.setRGB(1, 0.16, 0.16);
  };
  const cashAt = (ch, lane, t, pose) => { ch.place(STORE.laneX(lane) + 1.75, 0, 0.35, -Math.PI / 2).setPose(pose ?? cashierPose(t)).setFace({ mouth: 'line' }); };
  const shake = (t0, amt, t) => (t >= t0 ? amt * Math.exp(-(t - t0) * 7) : 0);
  const bob = (cart, x, z, t, yaw = 0, sink = 0.5) => {
    const h = waveH(x, z, t), hx = waveH(x + 0.6, z, t), hz = waveH(x, z + 0.6, t);
    cart.position.set(x, h - sink, z);
    cart.rotation.set(-(hz - h) * 1.2, yaw, (hx - h) * 1.2);
  };

  const shots = [
    // 1 — You just want to check out.
    { at: 'You just want', set: store, run: ({ t, lt, stage }) => {
      only(you.root, cartY); storeState();
      const x = -4.8, z = -21.6 + 1.0 * lt;
      pushCart(you, cartY, x, z, 0, t, { freq: 0.9, stride: 0.33 });
      you.setFace({ mouth: 'smile', brow: 0.15 });
      stage.cam(V(x + 0.85, 1.5, z + CART_OFF + 2.6), V(x + 0.05, 1.28, z + 0.3), { fov: 40, t, shake: 0.008, dof: 0.55, focusAt: you.headPos() });
      stage.shadowAt(V(x, 0, z), 7);
    } },
    // 2 — One lane's open,
    { at: "One lane's", set: store, run: ({ t, lt, dur, stage }) => {
      only(cash1.root); storeState(); cashAt(cash1, 1, t);
      const k = easeInOut(lt / dur);
      stage.cam(V(-8.6 + 0.5 * k, 2.05, -3.35), V(4.0, 2.42, -1.15), { fov: 20, dof: 0.6, focusAt: V(0.65, 2.45, -1.3) });
      stage.shadowAt(V(3, 0, 0), 9);
    } },
    // 3 — and some guy with a full cart
    { at: 'and some guy', set: store, run: ({ t, lt, dur, stage }) => {
      only(rival.root, cartR); storeState();
      const x = 4.8, z = -18;
      pushCart(rival, cartR, x, z, 0, t, { freq: 0, stride: 0, lean: 0.22 });
      const glance = lt > dur * 0.5;
      const p = rival.pose; if (glance) { p.neck.y = -0.35; p.head.y = -0.25; } rival.setPose(p);
      rival.setFace({ brow: glance ? -1 : -0.3, eyes: glance ? 'squint' : 'open', mouth: 'line', look: glance ? -1 : 0 });
      const k = easeOut(lt / dur);
      stage.cam(V(x - 1.35 + 0.15 * k, 1.2, z + 3.6 - 0.4 * k), V(x - 0.1, 1.45, z + 0.4), { fov: 40, t, shake: 0.006, dof: 0.6, focusAt: rival.headPos() });
      stage.shadowAt(V(x, 0, z), 7);
    } },
    // 4 — starts fucking power-walking.
    { at: 'starts fucking power-walking', set: store, run: ({ t, lt, stage }) => {
      only(rival.root, cartR); storeState();
      const x = 4.8, z = -17.6 + 2.6 * lt;
      pushCart(rival, cartR, x, z, 0, t, { ...POWER, freq: 1.7, stride: 0.44, sway: 0.16, twist: 0.06, lean: 0.32 });
      rival.setFace({ brow: -1, mouth: 'teeth', eyes: 'squint' });
      stage.cam(V(x + 0.45, 0.8, z - 2.5), V(x, 1.0, z + 0.4), { fov: 44, t, shake: 0.012, dof: 0.5, focusAt: V(x, 1, z) });
      stage.shadowAt(V(x, 0, z), 7);
    } },
    // 5 — So you, being a genius,
    { at: 'So you being', set: store, run: ({ t, lt, dur, stage }) => {
      only(you.root, cartY); storeState();
      const x = -4.8, z = -19.0;
      pushCart(you, cartY, x, z, 0, t, { freq: 0, stride: 0, lean: 0.2 });
      const smug = lt > dur * 0.4;
      you.setFace({ brow: smug ? 0.7 : 0.1, eyes: smug ? 'squint' : 'open', mouth: smug ? 'smile' : 'line', look: smug ? 0.6 : 0 });
      const h = you.headPos();
      const d = lerp(1.25, 0.95, easeInOut(lt / dur));
      stage.cam(V(h.x + 0.32, h.y - 0.02, h.z + d), V(h.x, h.y - 0.08, h.z), { fov: 32, t, shake: 0.005, dof: 1.5, focusAt: h });
      stage.shadowAt(V(x, 0, z), 6);
    } },
    // 6 — cut through frozen foods like a fucking getaway driver.
    { at: 'cut through frozen', set: store, run: ({ t, lt, stage }) => {
      only(you.root, cartY); storeState();
      const z = -26 + 4.3 * lt, sw = Math.sin(lt * 3.0);
      const x = -1.6 + sw * 0.22, yaw = sw * 0.22;
      pushCart(you, cartY, x, z, yaw, t, { ...POWER, freq: 1.9, stride: 0.5, lean: 0.45, reach: 0.7, cartYaw: sw * 0.12 });
      you.setFace({ brow: -1, mouth: 'teeth', eyes: 'squint' });
      stage.cam(V(-1.6 + sw * 0.1 - 0.55, 0.78, z + CART_OFF + 3.0), V(x, 1.2, z + 0.4), { fov: 46, t, shake: 0.02, roll: sw * 0.07, dof: 0.5, focusAt: you.headPos() });
      stage.shadowAt(V(x, 0, z), 7);
    } },
    // 7 — He cuts through cereal.
    { at: 'He cuts through', set: store, run: ({ t, lt, stage }) => {
      only(rival.root, cartR); storeState();
      const z = -24 + 4.1 * lt, x = 1.6 + Math.sin(lt * 2.4) * 0.1;
      pushCart(rival, cartR, x, z, 0, t, { ...POWER, freq: 1.85, stride: 0.48, sway: 0.15, twist: 0.05, lean: 0.4 });
      rival.setFace({ brow: -1, mouth: 'teeth', eyes: 'squint' });
      stage.cam(V(x + 0.75, 0.85, z + CART_OFF + 2.9), V(x - 0.05, 1.3, z + 0.3), { fov: 46, t, shake: 0.02, roll: -0.05, dof: 0.5, focusAt: rival.headPos() });
      stage.shadowAt(V(x, 0, z), 7);
    } },
    // 8 — You both come out of the aisles at the same fucking time.
    { at: 'You both come out', set: store, run: ({ t, lt, at, stage }) => {
      only(you.root, cartY, rival.root, cartR); storeState();
      const tE = at('same');
      for (const [ch, cart, x] of [[you, cartY, -1.6], [rival, cartR, 1.6]]) {
        const z = lt < tE ? -7.7 - 3.6 * (tE - lt) : -7.7 + 0.35 * smooth((lt - tE) / 0.5);
        const moving = lt < tE + 0.25;
        pushCart(ch, cart, x, z, 0, t, moving ? { ...POWER, freq: 1.8, stride: 0.46, lean: 0.38 } : { freq: 0, stride: 0, lean: 0.25 });
      }
      if (lt > tE) {
        const k = smooth((lt - tE) / 0.25);
        you.setPose(lookAt(you, you.pose, rival.headPos(), k));
        rival.setPose(lookAt(rival, rival.pose, you.headPos(), k));
      }
      const late = lt > tE + 0.15;
      you.setFace({ brow: late ? -1 : -0.6, eyes: late ? 'squint' : 'open', mouth: late ? 'line' : 'teeth' });
      rival.setFace({ brow: late ? -1 : -0.6, eyes: late ? 'squint' : 'open', mouth: late ? 'line' : 'teeth' });
      stage.cam(V(0.0, 4.3, -0.9), V(0, 0.65, -8.4), { fov: 56, t, shake: 0.006 });
      stage.shadowAt(V(0, 0, -6), 9);
    } },
    // 9 — You can't make eye contact.
    { at: "You can't make", set: store, run: ({ t, lt, stage }) => {
      only(you.root, cartY, rival.root, cartR); storeState();
      const z = -6.2 + 0.95 * lt;
      pushCart(you, cartY, -0.66, z, 0, t, { freq: 0.95, stride: 0.3, lean: 0.25 });
      pushCart(rival, cartR, 0.7, z, 0, t + 0.31, { freq: 0.95, stride: 0.3, lean: 0.25 });
      const dart = (ph) => (Math.sin(lt * 9 + ph) > 0.35 ? 1 : 0);
      you.setFace({ brow: -0.6, mouth: 'line', look: dart(0) });
      rival.setFace({ brow: -0.6, mouth: 'line', look: -dart(1.6) });
      const mid = you.headPos().add(rival.headPos()).multiplyScalar(0.5);
      stage.cam(V(0.02, 1.62, z + CART_OFF + 3.1), V(0.02, mid.y - 0.12, z), { fov: 50, t, shake: 0.006, dof: 0.9, focusAt: mid });
      stage.shadowAt(V(0, 0, z), 7);
    } },
    // 10 — Eye contact makes it official.
    { at: 'Eye contact makes', set: store, run: ({ t, lt, at, stage }) => {
      only(you.root, cartY, rival.root, cartR); storeState();
      const z = -5.25 + 0.85 * lt;
      pushCart(you, cartY, -0.66, z, 0, t, { freq: 0.9, stride: 0.28, lean: 0.25 });
      pushCart(rival, cartR, 0.7, z, 0, t + 0.31, { freq: 0.9, stride: 0.28, lean: 0.25 });
      const snap = lt > at('official');
      const slide = snap ? 0 : smooth(lt / at('official'));
      you.setFace({ brow: snap ? -1 : -0.4, eyes: snap ? 'squint' : 'open', mouth: 'line', look: slide });
      rival.setFace({ brow: -0.8, mouth: 'line', look: snap ? 0 : -slide });
      const h = you.headPos();
      stage.cam(V(h.x - 0.5, h.y + 0.02, h.z + 0.95), V(h.x + 0.3, h.y - 0.06, h.z - 0.1), { fov: 34, t, shake: 0.006, dof: 1.3, focusAt: h });
      stage.shadowAt(V(0, 0, z), 6);
    } },
    // 11 — So you both stare at the gum like it owes you money.
    { at: 'So you both stare', set: store, run: ({ t, lt, stage }) => {
      only(you.root, cartY, rival.root, cartR); storeState();
      const z = -4.9 + 0.5 * lt;
      pushCart(you, cartY, -0.62, z, 0, t, { freq: 0.6, stride: 0.22, lean: 0.25 });
      pushCart(rival, cartR, 0.66, z, 0, t + 0.31, { freq: 0.6, stride: 0.22, lean: 0.25 });
      const gum = V(-0.74, 0.95, -1.75);
      you.setPose(lookAt(you, you.pose, gum)); rival.setPose(lookAt(rival, rival.pose, gum));
      you.setFace({ brow: -1, eyes: 'squint', mouth: 'frown' }); rival.setFace({ brow: -1, eyes: 'squint', mouth: 'line' });
      const mid = you.headPos().add(rival.headPos()).multiplyScalar(0.5);
      stage.cam(V(-0.35, 1.5, -1.25), V(0.0, mid.y - 0.3, mid.z), { fov: 54, t, shake: 0.005, dof: 0.9, focusAt: mid });
      stage.shadowAt(V(0, 0, -3), 6);
    } },
    // 12 — Your carts lock together.
    { at: 'Your carts lock', set: store, run: ({ t, lt, at, stage }) => {
      only(you.root, cartY, rival.root, cartR); storeState();
      const tl = at('lock');
      const k = Math.min(lt, tl);
      const cz = -3.9 + 1.4 * k + (lt > tl ? -0.05 * Math.exp(-(lt - tl) * 9) * Math.sin((lt - tl) * 40) : 0);
      const sep = lerp(0.62, 0.36, clamp(k / tl));
      cartFirst(you, cartY, -sep, cz, 0.28, t, { freq: lt < tl ? 1.1 : 0, stride: 0.3, lean: 0.3 });
      cartFirst(rival, cartR, sep, cz, -0.28, t + 0.3, { freq: lt < tl ? 1.1 : 0, stride: 0.3, lean: 0.3 });
      you.setFace({ brow: -1, mouth: lt > tl ? 'open' : 'line', eyes: lt > tl ? 'wide' : 'squint' });
      rival.setFace({ brow: -1, mouth: lt > tl ? 'open' : 'line', eyes: lt > tl ? 'wide' : 'squint' });
      const s = shake(tl, 0.06, lt);
      stage.cam(V(0.25 + s, 0.62, -1.1), V(0, 0.75 + s, -3.4), { fov: 44, t, shake: 0.006 + s, dof: 0.6, focusAt: V(0, 0.8, cz + 0.5) });
      stage.shadowAt(V(0, 0, -3), 6);
    } },
    // 13 — Nobody lets go.
    { at: 'Nobody lets go', set: store, run: ({ t, lt, stage }) => {
      only(you.root, cartY, rival.root, cartR); storeState();
      const cz = -2.5 + 0.12 * lt + Math.sin(t * 40) * 0.006;
      cartFirst(you, cartY, -0.36, cz, 0.28, t, { freq: 2.6, stride: 0.16, lean: 0.62, reach: 0.75 });
      cartFirst(rival, cartR, 0.36, cz, -0.28, t + 0.2, { freq: 2.6, stride: 0.16, lean: 0.62, reach: 0.75 });
      you.setFace({ brow: -1, mouth: 'teeth', eyes: 'squint' }); rival.setFace({ brow: -1, mouth: 'teeth', eyes: 'squint' });
      stage.cam(V(0.05, 1.35, 0.35), V(0, 1.25, -3.6), { fov: 42, t, shake: 0.012, dof: 0.6, focusAt: V(0, 1.4, -3.4) });
      stage.shadowAt(V(0, 0, -2.5), 6);
    } },
    // 14 — You blow right past the register
    { at: 'You blow right', set: store, run: ({ t, lt, dur, stage }) => {
      only(you.root, cartY, rival.root, cartR, cash1.root); storeState();
      const cz = -2.4 + 7.5 * easeIn(clamp(lt / dur) * 0.75 + 0.25);
      cartFirst(you, cartY, -0.34, cz, 0.1, t, { freq: 2.3, stride: 0.6, lean: 0.5 });
      cartFirst(rival, cartR, 0.34, cz, -0.1, t + 0.2, { freq: 2.3, stride: 0.6, lean: 0.5 });
      you.setFace({ brow: -1, mouth: 'teeth', eyes: 'squint' }); rival.setFace({ brow: -1, mouth: 'teeth', eyes: 'squint' });
      const k = smooth(ramp(cz, -1.5, 0.3));
      cashAt(cash1, 1, t, startledPose(t, k)); cash1.setFace({ mouth: k > 0.3 ? 'open' : 'line', eyes: k > 0.3 ? 'wide' : 'open', brow: k });
      stage.cam(V(-1.15, 1.05, 3.4), V(0, 1.0, clamp(cz, -2.5, 2.6)), { fov: 46, t, shake: 0.018, dof: 0.4, focusAt: V(0, 1, cz) });
      stage.shadowAt(V(0.5, 0, 0.5), 7);
    } },
    // 15 — and out the automatic doors.
    { at: 'and out the automatic', set: store, run: ({ t, lt, dur, stage }) => {
      only(you.root, cartY, rival.root, cartR);
      storeState({ door: ramp(lt, 0.05, 0.32) });
      const cz = 3.6 + 9.5 * ramp(lt, 0.15, dur);
      cartFirst(you, cartY, -0.38, cz, 0.08, t, { freq: 2.4, stride: 0.62, lean: 0.5 });
      cartFirst(rival, cartR, 0.38, cz, -0.08, t + 0.2, { freq: 2.4, stride: 0.62, lean: 0.5 });
      you.setFace({ brow: -1, mouth: 'teeth', eyes: 'squint' }); rival.setFace({ brow: -1, mouth: 'teeth', eyes: 'squint' });
      stage.cam(V(2.0, 1.15, 12.2), V(lerp(0, 0.4, ramp(cz, 7, 12)), 1.2, Math.min(cz, 11.2)), { fov: 44, t, shake: 0.015 });
      stage.shadowAt(V(0, 0, 9), 8);
    } },
    // 16 — The parking lot is downhill.
    { at: 'The parking lot', set: lot, run: ({ t, lt, stage }) => {
      only(you.root, cartY, rival.root, cartR);
      for (const [ch, cart, x] of [[you, cartY, -0.45], [rival, cartR, 0.45]]) {
        const cz = -1.6 + 2.6 * lt + 4.6 * lt * lt;
        cart.position.set(x, lotY(cz), cz);
        cart.rotation.set(cz > LOT.top ? Math.atan(LOT.slope) * smooth((cz - LOT.top) / 1.2) : 0, 0, 0);
        ride(ch, cart); ch.setPose(ridePose(t));
      }
      you.setFace({ brow: 0.6, eyes: 'wide', mouth: 'open' }); rival.setFace({ brow: 0.6, eyes: 'wide', mouth: 'open' });
      stage.cam(V(1.0, lotY(10.5) + 1.25, 10.5), V(0, 0.6, -1.0), { fov: 48, t, shake: 0.012, dof: 0.4, focusAt: V(0, 0.4, 4) });
      stage.shadowAt(V(0, -1, 6), 12);
    } },
    // 17 — Boom.
    { at: 'Boom', set: lot, run: ({ t, lt, stage, fx }) => {
      only(you.root, cartY, rival.root, cartR);
      const th = 0.06, zb = LOT.bottom - 1.0, yb = lotY(zb);
      for (const [ch, cart, x, ph] of [[you, cartY, -0.5, 0], [rival, cartR, 0.5, 0.05]]) {
        if (lt < th + ph) {
          const cz = zb - 14 * (th + ph - lt);
          cart.position.set(x, lotY(cz), cz); cart.rotation.set(Math.atan(LOT.slope), 0, 0);
        } else {
          const tau = (lt - th - ph) * 0.42;
          cart.position.set(x, yb + 0.25 + 5.5 * tau - 4.9 * tau * tau, zb + 14 * tau);
          cart.rotation.set(Math.atan(LOT.slope) - 1.1 * tau, 0, (ph ? -1 : 1) * 0.4 * tau);
        }
        ride(ch, cart);
        const p = ridePose(t); if (lt > th) armsUp(p, t, 0.8); ch.setPose(p);
      }
      you.setFace({ brow: 1, eyes: 'wide', mouth: 'open' }); rival.setFace({ brow: 1, eyes: 'wide', mouth: 'open' });
      fx.flash(lt > th ? 0.55 * Math.exp(-(lt - th) * 14) : 0);
      const s = shake(th, 0.12, lt);
      stage.cam(V(3.4, yb + 0.45 + s, zb + 5.5), V(0, yb + 1.3, zb - 0.5), { fov: 50, t, shake: 0.01 + s });
      stage.shadowAt(V(0, yb, zb), 9);
    } },
    // 18 — Sixty on the fucking freeway.
    { at: 'Sixty on the', set: fwy, run: ({ t, stage }) => {
      only(you.root, cartY, rival.root, cartR);
      const cz = fwyCartZ(t);
      for (const [ch, cart, x, ph] of [[you, cartY, 0, 0], [rival, cartR, 3.6, 1.3]]) {
        cart.position.set(x, 0, cz + (ph ? 1.4 : 0));
        cart.rotation.set(Math.sin(t * 23 + ph) * 0.012, 0, Math.sin(t * 17 + ph) * 0.02);
        ride(ch, cart); ch.setPose(ridePose(t + ph));
      }
      you.setFace({ brow: -0.8, eyes: 'squint', mouth: 'teeth' }); rival.setFace({ brow: -0.8, eyes: 'squint', mouth: 'teeth' });
      stage.cam(V(-5.2, 1.7, cz - 4.2), V(1.6, 1.1, cz + 1.6), { fov: 44, t, shake: 0.02 });
      stage.shadowAt(V(1.5, 0, cz), 9);
    } },
    // 19 — Genius.
    { at: 'Genius', set: fwy, run: ({ t, stage }) => {
      only(you.root, cartY, rival.root, cartR);
      const cz = fwyCartZ(t);
      cartY.position.set(0, 0, cz); cartY.rotation.set(Math.sin(t * 23) * 0.012, 0, Math.sin(t * 17) * 0.02);
      ride(you, cartY); you.setPose(ridePose(t)); you.setFace({ brow: 0.7, eyes: 'squint', mouth: 'grin' });
      cartR.position.set(3.6, 0, cz - 9); ride(rival, cartR); rival.setPose(ridePose(t));
      const h = you.headPos();
      stage.cam(V(h.x + 0.62, h.y + 0.05, h.z + 0.85), V(h.x, h.y - 0.05, h.z), { fov: 34, t, shake: 0.018, dof: 1.6, focusAt: h });
      stage.shadowAt(V(0, 0, cz), 6);
    } },
    // 20 — Wait.
    { at: 'Wait', set: fwy, run: ({ t, lt, dur, stage }) => {
      only(you.root, cartY, rival.root, cartR);
      const cz = fwyCartZ(t);
      cartY.position.set(0, 0, cz); cartY.rotation.set(Math.sin(t * 23) * 0.012, 0, Math.sin(t * 17) * 0.02);
      ride(you, cartY);
      const p = ridePose(t); const k = smooth(lt / (dur * 0.6)); p.neck.y = 0.45 * k; p.head.y = 0.5 * k; you.setPose(p);
      you.setFace({ brow: 1, eyes: 'wide', mouth: 'line', look: k });
      cartR.position.set(3.6, 0, cz - 9); ride(rival, cartR); rival.setPose(ridePose(t));
      const h = you.headPos();
      stage.cam(V(h.x + 0.62, h.y + 0.05, h.z + 0.85), V(h.x, h.y - 0.05, h.z), { fov: 33, t, shake: 0.018, dof: 1.6, focusAt: h });
      stage.shadowAt(V(0, 0, cz), 6);
    } },
    // 21 — He took the carpool lane.
    { at: 'He took the carpool', set: fwy, run: ({ t, lt, dur, stage }) => {
      only(you.root, cartY, rival.root, cartR);
      const cz = fwyCartZ(t);
      cartY.position.set(0, 0, cz); ride(you, cartY); you.setPose(ridePose(t));
      const rz = cz - 5.5 + 9.5 * (lt / dur);
      cartR.position.set(FWY.carpool, 0, rz); cartR.rotation.set(Math.sin(t * 25) * 0.012, 0, Math.sin(t * 19) * 0.02);
      ride(rival, cartR);
      const p = wave(ridePose(t), t); p.neck.y = -0.5; p.head.y = -0.4; rival.setPose(p);
      rival.setFace({ brow: 0.6, eyes: 'squint', mouth: 'grin' });
      stage.cam(V(1.6, 1.65, cz - 1.2), V(FWY.carpool, 1.15, cz + 0.2), { fov: 50, t, shake: 0.02, dof: 0.5, focusAt: V(FWY.carpool, 1.2, rz) });
      stage.shadowAt(V(3.6, 0, cz + 2), 9);
    } },
    // 22 — Fuck.
    { at: 'Fuck', set: fwy, run: ({ t, lt, dur, stage }) => {
      only(you.root, cartY, rival.root, cartR);
      const cz = fwyCartZ(t);
      cartY.position.set(0, 0, cz); cartY.rotation.set(Math.sin(t * 23) * 0.012, 0, Math.sin(t * 17) * 0.02);
      ride(you, cartY); const p = ridePose(t); p.neck.y = 0.25; p.head.y = 0.2; you.setPose(p);
      you.setFace({ brow: 1, eyes: 'open', mouth: 'frown', look: 0.8 });
      cartR.position.set(FWY.carpool, 0, cz + 14); ride(rival, cartR); rival.setPose(ridePose(t));
      const h = you.headPos();
      const d = lerp(0.9, 0.72, lt / dur);
      stage.cam(V(h.x + 0.55, h.y + 0.04, h.z + d), V(h.x, h.y - 0.05, h.z), { fov: 33, t, shake: 0.02, dof: 1.6, focusAt: h });
      stage.shadowAt(V(0, 0, cz), 6);
    } },
    // 23 — You both fly off a cliff
    { at: 'You both fly off', set: cliff, run: ({ t, lt, stage }) => {
      only(you.root, cartY, rival.root, cartR);
      const te = 0.34, v = 19;
      for (const [ch, cart, x, ph] of [[you, cartY, -1.8, 0], [rival, cartR, 1.8, 0.04]]) {
        const tau = lt - te - ph;
        if (tau < 0) { cart.position.set(x, 0, v * tau); cart.rotation.set(0, 0, 0); }
        else { cart.position.set(x, 2.2 * tau - 4.9 * tau * tau, v * tau); cart.rotation.set(0.5 * tau, 0, (ph ? -1 : 1) * 0.3 * tau); }
        ride(ch, cart); const p = ridePose(t + ph); if (tau > 0) armsUp(p, t + ph, 1); ch.setPose(p);
      }
      you.setFace({ brow: 1, eyes: 'wide', mouth: 'open' }); rival.setFace({ brow: 1, eyes: 'wide', mouth: 'open' });
      stage.cam(V(0.6, 3.1, -8.8), V(0, -7, 18), { fov: 52, t, shake: 0.015 });
      stage.shadowAt(V(0, 0, 4), 12);
    } },
    // 24 — into the fucking ocean.
    { at: 'into the fucking ocean', set: cliff, run: ({ t, lt, at, stage }) => {
      only(you.root, cartY, rival.root, cartR, splashA, splashB);
      const ts = at('ocean') - 0.08, wy = -44;
      for (const [ch, cart, x, z, sp, ph] of [[you, cartY, -1.8, 30, splashA, 0], [rival, cartR, 1.8, 31.5, splashB, 0.07]]) {
        const tt = lt - ph;
        if (tt < ts) { const k = tt / ts; cart.position.set(x, wy + 18 * (1 - k * k), z - 4 * (1 - k)); cart.rotation.set(0.9 - 0.3 * k, 0, 0.3); }
        else { bob(cart, x, z, t, 0, 0.55); cart.position.y += wy; }
        sp.position.set(x, wy, z); sp.userData.update(tt - ts);
        ride(ch, cart); const p = ridePose(t + ph); armsUp(p, t + ph, 1); ch.setPose(p);
      }
      you.setFace({ brow: 1, eyes: 'wide', mouth: 'open' }); rival.setFace({ brow: 1, eyes: 'wide', mouth: 'open' });
      const s = shake(ts, 0.08, lt);
      stage.cam(V(11, wy + 1.8 + s, 19), V(0, wy + 5.5, 30.5), { fov: 48, t, shake: 0.01 + s });
      stage.shadowAt(V(0, wy, 30), 12);
    } },
    // 25 — Carts float, apparently.
    { at: 'Carts float', set: ocean, run: ({ t, lt, at, stage }) => {
      only(you.root, cartY, rival.root, cartR);
      bob(cartY, -0.72, 0, t, 0.15); bob(cartR, 0.78, 0.35, t, -0.15);
      sitIn(you, cartY); sitIn(rival, cartR);
      const look = lt > at('apparently');
      const py = sitCartPose(t), pr = sitCartPose(t + 1);
      if (look) { lookAt(you, py, V(0.78, 1.0, 0.35)); lookAt(rival, pr, V(-0.72, 1.0, 0)); }
      you.setPose(py); rival.setPose(pr);
      you.setFace({ brow: 0, mouth: 'line', eyes: 'open' }); rival.setFace({ brow: 0, mouth: 'line', eyes: 'open' });
      stage.cam(V(0.2, 1.05 + Math.sin(t * 1.2) * 0.1, -4.6), V(0.03, 0.95, 0.2), { fov: 46, t, shake: 0.01, dof: 0.5, focusAt: V(0, 1, 0.2) });
      stage.shadowAt(V(0, 0, 0), 6);
    } },
    // 26 — You paddle with a baguette.
    { at: 'You paddle with', set: ocean, run: ({ t, lt, stage }) => {
      only(you.root, cartY, rival.root, cartR, paddleB);
      const z = 0.6 * lt;
      bob(cartY, -0.95, z, t, 0.05); bob(cartR, 1.05, 0.5 + 0.9 * lt, t, -0.1);
      sitIn(you, cartY); sitIn(rival, cartR); bagIn.visible = false;
      you.setPose(paddlePose(t, -1, 2.0)); rival.setPose(sitCartPose(t));
      put(paddleB, you.rHand); paddleB.position.set(0, -0.32, 0.03); paddleB.rotation.set(0, 0, 0);
      you.setFace({ brow: -1, eyes: 'squint', mouth: 'teeth' });
      const h = you.headPos();
      stage.cam(V(h.x - 2.0, 1.15, h.z + 1.9), V(h.x - 0.35, 0.9, h.z), { fov: 40, t, shake: 0.012, dof: 0.6, focusAt: h });
      stage.shadowAt(V(-1, 0, z), 6);
    } },
    // 27 — He paddles with a frozen fucking pizza.
    { at: 'He paddles with', set: ocean, run: ({ t, lt, stage }) => {
      only(you.root, cartY, rival.root, cartR, paddleP);
      const zr = 0.9 + 1.5 * lt;
      bob(cartR, 1.05, zr, t, -0.05); bob(cartY, -0.95, 0.6 + 0.4 * lt, t, 0.05);
      sitIn(rival, cartR); sitIn(you, cartY); pizIn.visible = false;
      rival.setPose(paddlePose(t, 1, 1.25)); you.setPose(sitCartPose(t));
      put(paddleP, rival.lHand); paddleP.position.set(0, -0.26, 0.02); paddleP.rotation.set(Math.PI / 2, 0, 0);
      rival.setFace({ brow: 0.4, eyes: 'squint', mouth: 'smile' });
      const h = rival.headPos();
      stage.cam(V(h.x + 2.1, 1.2, h.z + 1.6), V(h.x + 0.3, 0.95, h.z), { fov: 40, t, shake: 0.012, dof: 0.6, focusAt: h });
      stage.shadowAt(V(1, 0, zr), 6);
    } },
    // 28 — It's faster.
    { at: "It's faster", set: ocean, run: ({ t, lt, stage }) => {
      only(you.root, cartY, rival.root, cartR, paddleB, paddleP);
      const zr = 3.5 + 2.6 * lt, zy = 1.0 + 0.5 * lt;
      bob(cartR, 1.2, zr, t, -0.05); bob(cartY, -0.95, zy, t, 0.05);
      sitIn(rival, cartR); sitIn(you, cartY); pizIn.visible = false; bagIn.visible = false;
      rival.setPose(paddlePose(t, 1, 1.25)); you.setPose(paddlePose(t, -1, 2.2));
      put(paddleP, rival.lHand); paddleP.position.set(0, -0.26, 0.02); paddleP.rotation.set(Math.PI / 2, 0, 0);
      put(paddleB, you.rHand); paddleB.position.set(0, -0.32, 0.03); paddleB.rotation.set(0, 0, 0);
      rival.setFace({ brow: 0.5, eyes: 'squint', mouth: 'grin' }); you.setFace({ brow: -1, eyes: 'squint', mouth: 'teeth' });
      stage.cam(V(-1.4, 3.4, zy - 6.0), V(0.3, 0.4, zy + 3.2), { fov: 44, t, shake: 0.008 });
      stage.shadowAt(V(0, 0, zy + 2), 8);
    } },
    // 29 — I know.
    { at: 'I know', set: ocean, run: ({ t, stage }) => {
      only(you.root, cartY);
      bob(cartY, -0.95, 1.3, t, 0.05); sitIn(you, cartY);
      you.setPose(sitCartPose(t)); you.setFace({ brow: -0.35, eyes: 'squint', mouth: 'line' });
      const h = you.headPos();
      stage.cam(V(h.x + 0.28, h.y + 0.02, h.z + 0.85), V(h.x, h.y - 0.06, h.z), { fov: 32, t, shake: 0.008, dof: 1.5, focusAt: h });
      stage.shadowAt(V(-1, 0, 1), 5);
    } },
    // 30 — You both wash up in Hawaii
    { at: 'You both wash up', set: beach, run: ({ t, lt, at, stage }) => {
      only(you.root, cartY, rival.root, cartR);
      const lift = smooth((lt - at('Hawaii') + 0.1) / 0.3);
      for (const [ch, x, z, ph] of [[you, -0.75, 8.6, 0], [rival, 0.95, 8.9, 0.12]]) {
        ch.place(x, 0, z, 0); ch.root.rotation.set(Math.PI / 2, 0, 0); ch.root.position.y = -(z + 1.6 - 4) * 0.08 + 0.12;
        const p = basePose(); p.lShoulder = e3(0, 0, 0.25); p.rShoulder = e3(0, 0, -0.25);
        const l = clamp(lift - ph); p.neck.x = -0.75 * l; p.head.x = -0.35 * l; p.spine.x = -0.12 * l; ch.setPose(p);
      }
      you.setFace({ eyes: lift > 0.5 ? 'open' : 'closed', mouth: 'line', brow: -0.4 }); rival.setFace({ eyes: lift > 0.6 ? 'open' : 'closed', mouth: 'line', brow: -0.4 });
      cartY.position.set(-2.4, -0.55, 11.5); cartY.rotation.set(0.2, 0.6, 1.35);
      cartR.position.set(2.9, -0.62, 12.2); cartR.rotation.set(-0.1, -0.5, -1.4);
      stage.cam(V(0.45, 0.35, 14.3), V(0.1, -0.12, 9.6), { fov: 46, t, shake: 0.006, dof: 0.5, focusAt: V(0, 0, 10.3) });
      stage.shadowAt(V(0, 0, 10), 8);
    } },
    // 31 — and work at the same grocery store.
    { at: 'and work at', set: store, run: ({ t, lt, stage }) => {
      only(youA.root, rivalA.root); storeState({ aloha: true });
      const scan = (ph) => { const p = cashierPose(t); p.rShoulder = e3(-0.7 + 0.25 * Math.sin(t * 6 + ph), 0, -0.25); p.rElbow = e3(-0.8); return p; };
      youA.place(1.75, 0, -0.35, -Math.PI / 2); rivalA.place(1.75, 0, 0.95, -Math.PI / 2);
      youA.setPose(lookAt(youA, scan(0), V(1.75, 1.7, 0.95))); rivalA.setPose(lookAt(rivalA, scan(1.5), V(1.75, 1.7, -0.35)));
      youA.setFace({ brow: -1, eyes: 'squint', mouth: 'line' }); rivalA.setFace({ brow: -1, eyes: 'squint', mouth: 'line' });
      stage.cam(V(-3.3, 1.6, 0.3 + lt * 0.1), V(1.75, 1.55, 0.3), { fov: 44, t, shake: 0.006, dof: 0.5, focusAt: V(1.75, 1.6, 0.3) });
      stage.shadowAt(V(1.5, 0, 0.3), 6);
    } },
    // 32 — You name your son Express Lane.
    { at: 'You name your son', set: nursery, run: ({ t, lt, dur, stage }) => {
      only(you.root, rival.root, liftY);
      const k = smooth(lt / 0.35);
      you.place(-0.85, 0, -0.62, 0).setPose(liftPose(t, k)).setFace({ brow: 0.6, mouth: 'grin', eyes: 'squint' });
      holdBaby(you, liftY);
      rival.place(0.85, 0, -0.62, 0); rival.setPose(lookAt(rival, idle(t, { phase: 1 }), you.headPos())).setFace({ brow: -0.8, mouth: 'line' });
      const e = easeInOut(lt / dur);
      stage.cam(V(-0.85 - 0.15 * e, 1.3, 3.9 - 0.3 * e), V(-0.85, 1.0, 0), { fov: 50, t, shake: 0.005, dof: 0.4, focusAt: V(-0.85, 1.4, -0.3) });
      stage.shadowAt(V(0, 0, 0), 5);
    } },
    // 33 — He names his Self-Checkout.
    { at: 'He names his', set: nursery, run: ({ t, lt, dur, stage }) => {
      only(you.root, rival.root, liftY, liftR);
      const k = smooth(lt / 0.35), glare = lt > dur * 0.6;
      rival.place(0.85, 0, -0.62, 0);
      const pr = liftPose(t, k); rival.setPose(glare ? lookAt(rival, pr, you.headPos()) : pr);
      rival.setFace({ brow: glare ? -1 : 0.6, mouth: glare ? 'teeth' : 'grin', eyes: 'squint' });
      holdBaby(rival, liftR);
      you.place(-0.85, 0, -0.62, 0); const py = liftPose(t + 0.4, 1); you.setPose(lookAt(you, py, rival.headPos()));
      you.setFace({ brow: -1, mouth: 'teeth', eyes: 'squint' }); holdBaby(you, liftY);
      const e = easeInOut(lt / dur);
      const w2 = smooth((lt - dur * 0.55) / 0.3);
      stage.cam(V(0.85 + 0.15 * e - 0.85 * w2, 1.3, 3.9 - 0.3 * e + 0.9 * w2), V(0.85 - 0.85 * w2, 1.0, 0), { fov: 50, t, shake: 0.005, dof: 0.4, focusAt: V(0.4, 1.4, -0.3) });
      stage.shadowAt(V(0, 0, 0), 5);
    } },
    // 34 — Fifty years later,
    { at: 'Fifty years later', set: store, run: ({ t, lt, dur, stage, fx }) => {
      only(oldYou.root, oldRival.root, scY, scR); storeState();
      scY.position.set(1.0, 0, -5.1); scY.rotation.set(0, 0, 0); scR.position.set(2.25, 0, -5.1); scR.rotation.set(0, 0, 0);
      onScooter(oldYou, scY); onScooter(oldRival, scR);
      oldYou.setPose(old(scooterPose(t))).setFace({ brow: -0.6, mouth: 'line', eyes: 'squint' });
      oldRival.setPose(old(scooterPose(t + 1))).setFace({ brow: -0.6, mouth: 'line', eyes: 'squint' });
      fx.flash(1 - smooth(lt / 0.4));
      const k = easeOut(lt / dur);
      stage.cam(V(1.62, 1.45, -1.5 - 0.5 * k), V(1.62, 1.12, -5.3), { fov: 46, t, shake: 0.005, dof: 0.5, focusAt: V(1.62, 1.3, -5.2) });
      stage.shadowAt(V(0, 0, -5), 6);
    } },
    // 35 — they finally open a second lane.
    { at: 'they finally open', set: store, run: ({ t, lt, at, stage }) => {
      const on = lt >= at('open');
      only(cash2.root); storeState({ lane2: on });
      const p = cashierPose(t);
      cash2.place(STORE.laneX(2) + 1.75, 0, 0.35, -Math.PI / 2).setPose(on ? wave(p, t) : p).setFace({ mouth: on ? 'smile' : 'line', brow: on ? 0.4 : 0 });
      stage.cam(V(1.6, 2.0, -5.2), V(3.5, 2.75, -1.3), { fov: 42, t, shake: 0.005, dof: 0.6, focusAt: V(3.6, 2.6, -1.3) });
      stage.shadowAt(V(3, 0, 0), 7);
    } },
    // 36 — You both still pick lane one.
    { at: 'You both still pick', set: store, run: ({ t, lt, stage }) => {
      only(oldYou.root, oldRival.root, scY, scR, cash2.root, cash1.root); storeState({ lane2: true });
      scR.position.set(0, 0, -2.2); scR.rotation.set(0, 0, 0); scY.position.set(0, 0, -4.0); scY.rotation.set(0, 0, 0);
      onScooter(oldYou, scY); onScooter(oldRival, scR);
      oldYou.setPose(old(scooterPose(t))).setFace({ brow: -0.8, mouth: 'line', eyes: 'squint' });
      oldRival.setPose(old(scooterPose(t + 1))).setFace({ brow: -0.8, mouth: 'line', eyes: 'squint' });
      cash2.place(STORE.laneX(2) + 1.75, 0, 0.35, -Math.PI / 2).setPose(wave(cashierPose(t), t)).setFace({ mouth: 'smile', brow: 0.6 });
      cashAt(cash1, 1, t);
      stage.cam(V(1.5, 3.6, 4.3 - 0.2 * lt), V(1.5, 0.55, -3.4), { fov: 60, t, shake: 0.005 });
      stage.shadowAt(V(1.5, 0, -1), 8);
    } },
    // 37 — Now you're racing mobility scooters
    { at: "Now you're racing", set: store, run: ({ t, lt, stage }) => {
      only(oldYou.root, oldRival.root, scY, scR); storeState({ lane2: true });
      const xs = 5.2 - 0.9 * lt;
      scY.position.set(xs, 0, -4.1); scY.rotation.set(0, -Math.PI / 2, 0);
      scR.position.set(xs + 0.12, 0, -5.15); scR.rotation.set(0, -Math.PI / 2, 0);
      onScooter(oldYou, scY); onScooter(oldRival, scR);
      oldYou.setPose(old(scooterPose(t))).setFace({ brow: -1, mouth: 'teeth', eyes: 'squint' });
      oldRival.setPose(old(scooterPose(t + 0.5))).setFace({ brow: -1, mouth: 'teeth', eyes: 'squint' });
      stage.cam(V(xs - 3.1, 0.55, -4.6), V(xs, 0.95, -4.6), { fov: 44, t, shake: 0.008, dof: 0.5, focusAt: V(xs, 1.2, -4.6) });
      stage.shadowAt(V(xs, 0, -4.6), 6);
    } },
    // 38 — at two fucking miles an hour.
    { at: 'at two fucking', set: store, run: ({ t, lt, stage }) => {
      only(oldYou.root, oldRival.root, scY, scR); storeState({ lane2: true });
      const xs = 4.1 - 0.9 * lt;
      scY.position.set(xs, 0, -4.1); scY.rotation.set(0, -Math.PI / 2, 0);
      scR.position.set(xs + 0.12 - 0.1 * lt, 0, -5.15); scR.rotation.set(0, -Math.PI / 2, 0);
      onScooter(oldYou, scY); onScooter(oldRival, scR);
      oldYou.setPose(old(scooterPose(t))).setFace({ brow: -1, mouth: 'teeth', eyes: 'squint' });
      oldRival.setPose(old(scooterPose(t + 0.5))).setFace({ brow: -1, mouth: 'teeth', eyes: 'squint' });
      stage.cam(V(xs - 0.4, 1.25, -1.9), V(xs - 0.1, 1.05, -4.6), { fov: 40, t, shake: 0.006, dof: 0.8, focusAt: V(xs, 1.3, -4.1) });
      stage.shadowAt(V(xs, 0, -4.6), 6);
    } },
    // 39 — He gets there first.
    { at: 'He gets there first', set: store, run: ({ t, lt, dur, stage }) => {
      only(oldYou.root, oldRival.root, scY, scR, scanItem); storeState({ lane2: true });
      const zr = -1.3 + 1.3 * smooth(lt / (dur * 0.7));
      scR.position.set(0.02, 0, zr); scR.rotation.set(0, 0, 0); scY.position.set(-0.05, 0, -2.9 + 0.3 * lt); scY.rotation.set(0, 0, 0);
      onScooter(oldYou, scY); onScooter(oldRival, scR);
      const turn = smooth((lt - dur * 0.55) / 0.2);
      const pr = old(scooterPose(t)); pr.neck.y = 0.6 * turn; pr.head.y = 0.6 * turn; oldRival.setPose(pr);
      oldRival.setFace({ brow: 0.5, mouth: turn > 0.5 ? 'grin' : 'teeth', eyes: 'squint' });
      oldYou.setPose(old(scooterPose(t + 1))).setFace({ brow: -1, mouth: 'frown', eyes: 'squint' });
      scanItem.position.set(0.95, 0.93, 0.25); scanItem.rotation.set(0, 0.2, 0);
      stage.cam(V(-1.05, 1.45, 1.75), V(0.05, 1.15, -0.7), { fov: 42, t, shake: 0.006, dof: 0.5, focusAt: V(0, 1.3, -0.2) });
      stage.shadowAt(V(0, 0, -0.5), 6);
    } },
    // 40 — The scanner beeps.
    { at: 'The scanner beeps', set: store, run: ({ t, lt, dur, at, stage }) => {
      only(oldRival.root, scR, scanItem);
      const beep = at('beeps'), lit = lt > beep && lt < beep + 0.2;
      storeState({ lane2: true, screen: lt > beep ? ['FROZEN PIZZA', '$4.99'] : 'WELCOME' });
      if (lit) lane1.userData.laserM.color.setRGB(4, 0.6, 0.6);
      scR.position.set(0.02, 0, 0); scR.rotation.set(0, 0, 0); onScooter(oldRival, scR);
      oldRival.setPose(old(scooterPose(t)));
      scanItem.position.set(0.95, 0.935, 0.2 + 0.4 * smooth(lt / dur)); scanItem.rotation.set(0, 0.2, 0);
      stage.cam(V(0.42, 1.3, 0.05), V(0.95, 0.93, 0.6), { fov: 34, t, shake: 0.004, dof: 1.4, focusAt: V(0.95, 0.94, 0.55) });
      stage.shadowAt(V(0.9, 0, 0.5), 4);
    } },
    // 41 — His heart doesn't.
    { at: "His heart doesn't", set: store, run: ({ t, lt, at, stage }) => {
      only(oldRival.root, scR, oldYou.root, scY); storeState({ lane2: true, screen: ['FROZEN PIZZA', '$4.99'] });
      scR.position.set(0.02, 0, 0); scR.rotation.set(0, 0, 0); onScooter(oldRival, scR);
      scY.position.set(-0.05, 0, -2.6); scY.rotation.set(0, 0, 0); onScooter(oldYou, scY); oldYou.setPose(old(scooterPose(t)));
      const k = smooth((lt - at("doesn't")) / 0.35);
      const p = old(scooterPose(t)); p.neck.y = 0.6 * (1 - k); p.head.y = 0.6 * (1 - k); oldRival.setPose(slump(p, k));
      oldRival.setFace({ brow: 0.5 * (1 - k), mouth: k > 0.2 ? 'line' : 'grin', eyes: k > 0.15 ? 'closed' : 'squint' });
      const h = oldRival.headPos();
      stage.cam(V(h.x + 0.66, h.y + 0.04 - 0.14 * k, h.z + 0.5), V(h.x, h.y - 0.06 - 0.12 * k, h.z), { fov: 34, t, shake: 0.004, dof: 1.5, focusAt: h });
      stage.shadowAt(V(0, 0, 0), 5);
    } },
    // 42 — He finally fucking checked out.
    { at: 'He finally fucking', set: store, run: ({ t, lt, dur, stage }) => {
      only(oldRival.root, scR, oldYou.root, scY, scanItem);
      storeState({ lane2: true, screen: ['CHECKED OUT', 'THANK YOU!'], screenColors: { bg: '#0d2a1c', fg: '#ffffff' } });
      scR.position.set(0.02, 0, 0); scR.rotation.set(0, 0, 0); onScooter(oldRival, scR); oldRival.setPose(slump(old(scooterPose(0)), 1.15)).setFace({ eyes: 'closed', mouth: 'line' });
      scY.position.set(-0.05, 0, -2.0); scY.rotation.set(0, 0, 0); onScooter(oldYou, scY);
      oldYou.setPose(lookAt(oldYou, old(scooterPose(t)), oldRival.headPos())).setFace({ brow: 0.2, mouth: 'line', eyes: 'open' });
      scanItem.position.set(0.95, 0.935, 0.6); scanItem.rotation.set(0, 0.2, 0);
      const k = easeInOut(lt / dur);
      stage.cam(V(-3.2 + 0.4 * k, 1.8, 2.6 - 0.25 * k), V(0.55, 1.1, 0.55), { fov: 48, t, shake: 0.004, dof: 0.3, focusAt: V(0.3, 1.1, 0.4) });
      stage.shadowAt(V(0, 0, -0.5), 6);
    } },
    // 43 — You use his coupons.
    { at: 'You use his coupons', set: store, run: ({ t, lt, at, stage }) => {
      only(oldRival.root, scR, oldYou.root, scY, coupons);
      storeState({ lane2: true, screen: ['CHECKED OUT', 'THANK YOU!'], screenColors: { bg: '#0d2a1c', fg: '#ffffff' } });
      scR.position.set(0.02, 0, 0); scR.rotation.set(0, 0, 0); onScooter(oldRival, scR); oldRival.setPose(slump(old(scooterPose(0)), 1.15)).setFace({ eyes: 'closed', mouth: 'line' });
      scY.position.set(-0.72, 0, -0.45); scY.rotation.set(0, 0, 0); onScooter(oldYou, scY);
      const grab = at('coupons') + 0.05;
      const reach = smooth(lt / grab), lift = smooth((lt - grab) / 0.35);
      const p = old(scooterPose(t));
      p.lShoulder = e3(lerp(-0.95, -0.35, reach) - 0.9 * lift, 0, lerp(0.16, 0.55, reach) - 0.35 * lift); p.lElbow = e3(lerp(-0.5, -0.1, reach) - 1.0 * lift);
      oldYou.setPose(lookAt(oldYou, p, oldRival.world('rWrist'), 0.7)).setFace({ brow: 0.3, mouth: lift > 0.3 ? 'smile' : 'line', eyes: 'squint' });
      if (lt < grab) { put(coupons, oldRival.rHand); coupons.position.set(0, -0.1, 0.03); coupons.rotation.set(0, 0, 0); }
      else { put(coupons, oldYou.lHand); coupons.position.set(0, -0.1, 0.03); coupons.rotation.set(0, 0, 0); }
      stage.cam(V(-1.6, 1.45, 1.55), V(-0.35, 0.95, 0.0), { fov: 46, t, shake: 0.005, dof: 0.6, focusAt: V(-0.3, 0.9, 0.0) });
      stage.shadowAt(V(-0.3, 0, 0), 5);
    } },
    // 44 — Twelve percent off.
    { at: 'Twelve percent off', set: store, run: ({ t, lt, dur, stage }) => {
      only(oldRival.root, scR);
      storeState({ lane2: true, screen: ['YOU SAVED', '12%!'], screenColors: { bg: '#0b3d1f', fg: '#7dff9e' } });
      scR.position.set(0.02, 0, 0); scR.rotation.set(0, 0, 0); onScooter(oldRival, scR); oldRival.setPose(slump(old(scooterPose(0)), 1.15));
      const scr = V(1.105, 1.4, 0.95), n = V(-1, 0, 0);
      const d = lerp(1.25, 1.05, easeOut(lt / dur));
      stage.cam(scr.clone().addScaledVector(n, d).add(V(0, 0.02, 0)), scr.clone().add(V(0, -0.13, 0)), { fov: 34, t, shake: 0.004, dof: 1.0, focusAt: scr });
      stage.shadowAt(V(1, 0, 0.8), 4);
    } },
    // 45 — Fucking genius.
    { at: 'Fucking genius', set: store, run: ({ t, lt, dur, stage }) => {
      only(oldYou.root, scY, coupons, oldRival.root, scR);
      storeState({ lane2: true, screen: ['YOU SAVED', '12%!'], screenColors: { bg: '#0b3d1f', fg: '#7dff9e' } });
      scR.position.set(0.02, 0, 0); scR.rotation.set(0, 0, 0); onScooter(oldRival, scR); oldRival.setPose(slump(old(scooterPose(0)), 1.15)).setFace({ eyes: 'closed', mouth: 'line' });
      scY.position.set(-0.72, 0, -0.45); scY.rotation.set(0, 0, 0); onScooter(oldYou, scY);
      const p = old(scooterPose(t)); p.lShoulder = e3(-1.55, 0, 0.35); p.lElbow = e3(-1.05);
      oldYou.setPose(p);
      const h0 = oldYou.headPos();
      const camPos = V(h0.x - 0.15, h0.y, h0.z + 0.95 - 0.15 * easeOut(lt / dur));
      oldYou.setPose(lookAt(oldYou, p, camPos, 0.9)).setFace({ brow: 0.6, mouth: 'grin', eyes: 'squint' });
      put(coupons, oldYou.lHand); coupons.position.set(0, -0.1, 0.03); coupons.rotation.set(0, 0, 0);
      const h = oldYou.headPos();
      stage.cam(camPos, V(h.x, h.y - 0.1, h.z), { fov: 36, t, shake: 0.004, dof: 1.3, focusAt: h });
      stage.shadowAt(V(-0.5, 0, -0.3), 5);
    } },
  ];
  return { shots, duration: 49.6 };
}
