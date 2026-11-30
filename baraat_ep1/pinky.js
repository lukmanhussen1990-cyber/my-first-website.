// =====================================================================
//  PINKY — the cute cousin sitting next to Golu (Baraat Ep 1)
//  This file is loaded by scene.html. Edit freely, then re-render.
//
//  HOW IT WORKS
//   - PINKY_SETTINGS: all colours / sizes / pose numbers in one place.
//   - makePinky(K):   builds her body + cute face + hair + jewellery.
//   - animatePinky(p,t,ctx): laughs, claps, blinks, reacts after the brake.
//
//  Units are metres. Her head is a sphere of radius 0.15 (scaled by headScale).
//  Face features sit on the front of that sphere (z ≈ 0.13–0.15).
//
//  v3 (your edit + fixes): pupils/iris-glow brought in front of the iris (were hidden),
//  eyes track the camera, 'hehe' hand-over-mouth giggles, brows lift when laughing,
//  slightly bigger head.
// =====================================================================

window.PINKY_SETTINGS = {
  // ---- colours ----
  skin:         0xa86f4c,  // warm brown skin
  noseShade:    0x93603f,  // slightly darker than skin
  noseGlow:     0xc48b66,  // soft nose tip highlight
  kurti:        0xff5fa2,  // pink kurti
  kurtiTrim:    0xffd23b,  // gold neckline & beadwork
  dupatta:      0xffd23b,  // yellow dupatta across the chest
  hair:         0x1a0f0b,  // very dark brown hair
  hairShine:    0x3b241c,  // subtle silky hair sheen
  scrunchie:    0xff3d8b,  // pink scrunchie
  gajra:        0xfffbea,  // white jasmine flowers
  leaf:         0x3f8f4e,  // tiny green leaves in gajra & clip
  hairFlower:   0xff6fa8,  // small flower clip
  iris:         0x4a2310,  // deep warm brown outer iris
  irisLight:    0x8b4c24,  // warm amber lower-iris glow
  eyeshadow:    0x8c4e42,  // soft warm eyelid tint
  lash:         0x1a0d08,  // lashes / brows / smile line
  blush:        0xff7f9a,  // cheek blush
  blushOpacity: 0.55,
  lips:         0x7a1828,  // smile + lip rim
  tongue:       0xff7a8a,
  bindi:        0xd0102a,  // festive red bindi
  gold:         0xe6b835,  // jhumkas, choker, bangles
  pearl:        0xfff8ec,  // jhumka drops & choker pearls

  // ---- face proportions ----
  headScale:    1.16,      // overall head size (bigger = cuter)
  eyeSize:      1.0,       // 1.0 = default big eyes; try 1.1 for even bigger
  eyeSpacing:   0.056,     // distance of each eye from centre
  eyeHeight:    0.0,       // move eyes up (+) / down (-)
  blushSize:    1.0,

  // ---- seat & pose ----
  position:     [0.52, 0.60, -1.0], // aisle seat next to Golu (y raised so her face clears the seat back)
  bodyTurn:     -0.95,              // radians; turns her toward you
  headTilt:     0.14,               // cute sideways head tilt
  watchChachaAt: 7.0,               // seconds: when she turns to watch Chacha dance
};

window.makePinky = function (K) {
  const { THREE, add, sph, cap, rbox, box, BASIC, L, NOEDGE, makeChar, scene } = K;
  const S = window.PINKY_SETTINGS;

  // Body from the shared character builder; we skip its generic face + hair and build our own.
  const p = makeChar({
    shirt: S.kurti, pants: S.kurti, hair: 'none', skin: S.skin, noFace: true, noLegs: true,
    bangles: true, dupatta: S.dupatta, hs: S.headScale
  });
  // lehenga drape over her lap (instead of legs hanging into the aisle)
  rbox(0.4, 0.13, 0.36, 0.06, S.kurti, 0, 0.03, 0.13, p.g);
  rbox(0.4, 0.2, 0.09, 0.04, S.kurti, 0, -0.07, 0.29, p.g);
  add(new THREE.TorusGeometry(0.2, 0.008, 6, 24, Math.PI), L(S.kurtiTrim), 0, -0.17, 0.335, p.g).rotation.z = Math.PI;
  p.g.position.set(...S.position);
  p.g.rotation.y = S.bodyTurn;
  scene.add(p.g);
  const h = p.head;

  // ---------------- KURTI NECKLINE & CHOKER ----------------
  const GOLD = L(S.gold), PEARL = L(S.pearl), TRIM = L(S.kurtiTrim);
  add(new THREE.TorusGeometry(0.075, 0.011, 8, 28), TRIM, 0, 0.49, 0.0, p.g).rotation.x = Math.PI / 2;
  // beaded gold embroidery dots along the front neckline
  for (let i = -4; i <= 4; i++) {
    const a = i * 0.24;
    const dot = sph(0.0055, TRIM, Math.sin(a) * 0.086, 0.483, Math.cos(a) * 0.086, p.g);
    NOEDGE.push(dot);
  }
  // delicate gold & pearl choker above the neckline
  add(new THREE.TorusGeometry(0.062, 0.005, 8, 24), GOLD, 0, 0.514, 0.0, p.g).rotation.x = Math.PI / 2;
  for (let i = -3; i <= 3; i++) {
    const a = i * 0.28;
    const pr = sph(0.0042, PEARL, Math.sin(a) * 0.065, 0.508, Math.cos(a) * 0.065, p.g);
    NOEDGE.push(pr);
  }
  const pend = sph(0.0085, GOLD, 0, 0.501, 0.067, p.g); pend.scale.set(1, 1.2, 0.55); NOEDGE.push(pend);
  const pendGem = sph(0.005, BASIC(S.kurti), 0, 0.501, 0.071, p.g); NOEDGE.push(pendGem);

  // ---------------- EYES (big, glossy, two-tone iris, lashes) ----------------
  const W = BASIC(0xffffff), IR = BASIC(S.iris), IRL = BASIC(S.irisLight);
  const PU = BASIC(0x0d0604), LA = BASIC(S.lash);
  const shadowMat = new THREE.MeshBasicMaterial({ color: S.eyeshadow, transparent: true, opacity: 0.26, depthWrite: false });
  const blushOuterMat = new THREE.MeshBasicMaterial({ color: S.blush, transparent: true, opacity: S.blushOpacity * 0.55, depthWrite: false });
  const blushInnerMat = new THREE.MeshBasicMaterial({ color: S.blush, transparent: true, opacity: S.blushOpacity * 0.75, depthWrite: false });

  p.eyeOpen = []; p.eyeHappy = []; p.pupils = []; p.brows = [];
  [-1, 1].forEach(s => {
    const e = new THREE.Group();
    e.position.set(s * S.eyeSpacing, S.eyeHeight, 0.125);
    e.rotation.y = s * 0.32;
    e.scale.setScalar(S.eyeSize);
    h.add(e);

    // soft warm eyelid tint behind the upper lash
    const sh = add(new THREE.SphereGeometry(0.048, 16, 10), shadowMat, 0, 0.011, -0.004, e);
    sh.scale.set(0.95, 0.85, 0.35); NOEDGE.push(sh);

    // sclera (eye white)
    const scl = sph(0.046, W, 0, 0, 0, e); scl.scale.set(0.88, 1.12, 0.4);

    // iris + warm lower glow + pupil + 3 catchlight sparkles (move together)
    const look = new THREE.Group(); e.add(look); p.pupils.push(look);
    const irOuter = sph(0.032, IR, 0, -0.005, 0.011, look); irOuter.scale.set(0.92, 1.06, 0.4); NOEDGE.push(irOuter);
    const irGlow = sph(0.023, IRL, 0, -0.013, 0.0172, look); irGlow.scale.set(0.88, 0.72, 0.35); NOEDGE.push(irGlow);
    const pu = sph(0.0165, PU, 0, -0.005, 0.0205, look); pu.scale.set(1, 1.05, 0.36); NOEDGE.push(pu);
    const sp1 = sph(0.0115, W, 0.010, 0.014, 0.0262, look); sp1.scale.set(1.05, 0.95, 0.35); NOEDGE.push(sp1);
    const sp2 = sph(0.0055, W, -0.011, -0.019, 0.0262, look); NOEDGE.push(sp2);
    const sp3 = sph(0.0032, W, 0.016, -0.003, 0.0262, look); NOEDGE.push(sp3);

    // sculpted upper lash line + subtle lower lash curve
    const lid = add(new THREE.TorusGeometry(0.044, 0.0074, 8, 22, Math.PI * 0.96), LA, 0, 0.003, 0.006, e);
    lid.rotation.z = Math.PI * 0.02; lid.scale.set(0.91, 1.13, 1);
    const lowLid = add(new THREE.TorusGeometry(0.043, 0.0028, 6, 16, Math.PI * 0.62), LA, 0, -0.003, 0.006, e);
    lowLid.rotation.z = Math.PI + Math.PI * 0.19; lowLid.scale.set(0.88, 1.05, 1); NOEDGE.push(lowLid);

    // winged outer lash flicks (3 tapered lashes)
    [0, 1, 2].forEach(k => {
      const l = cap(0.0042 - k * 0.0005, 0.018 - k * 0.003, LA, s * (0.036 + k * 0.005), 0.035 - k * 0.011, 0.008, e);
      l.rotation.z = -s * (0.78 + k * 0.44);
    });
    p.eyeOpen.push(e);

    // happy closed eyes  ∩ ∩  with tiny outer lash flicks (shown while she laughs hard)
    const hp = new THREE.Group();
    hp.position.set(s * S.eyeSpacing, S.eyeHeight - 0.004, 0.138);
    hp.rotation.y = s * 0.28;
    add(new THREE.TorusGeometry(0.031, 0.0082, 8, 18, Math.PI), LA, 0, 0, 0, hp);
    const hpLash = cap(0.0038, 0.012, LA, s * 0.034, 0.006, 0.002, hp);
    hpLash.rotation.z = -s * 1.05;
    hp.visible = false;
    h.add(hp);
    p.eyeHappy.push(hp);

    // thin arched brows
    const br = add(new THREE.TorusGeometry(0.048, 0.0052, 6, 18, Math.PI * 0.62), LA, s * 0.058, 0.066 + S.eyeHeight, 0.127, h);
    br.rotation.z = Math.PI * 0.2; br.rotation.y = s * 0.24; br.scale.y = 0.68;
    p.brows.push(br);

    // soft double-layered rosy blush
    const blOut = add(new THREE.SphereGeometry(0.034, 16, 10), blushOuterMat, s * 0.088, -0.048, 0.111, h);
    blOut.scale.set(1.32 * S.blushSize, 0.68 * S.blushSize, 0.38); NOEDGE.push(blOut);
    const blIn = add(new THREE.SphereGeometry(0.022, 14, 10), blushInnerMat, s * 0.088, -0.048, 0.114, h);
    blIn.scale.set(1.18 * S.blushSize, 0.56 * S.blushSize, 0.35); NOEDGE.push(blIn);
  });

  // ---------------- NOSE + MOUTH ----------------
  const nose = sph(0.0115, L(S.noseShade), 0, -0.027, 0.146, h); nose.scale.set(1.08, 0.88, 0.85);
  const noseHi = sph(0.0045, BASIC(S.noseGlow), 0.002, -0.024, 0.154, h); NOEDGE.push(noseHi);

  // cute closed smile with subtle corner upturns
  p.smile = new THREE.Group(); p.smile.position.set(0, -0.064, 0.134); h.add(p.smile);
  const smArc = add(new THREE.TorusGeometry(0.026, 0.0056, 8, 18, Math.PI * 0.82), BASIC(S.lips), 0, 0, 0, p.smile);
  smArc.rotation.z = Math.PI + Math.PI * 0.09;
  [-1, 1].forEach(s => {
    const dimp = sph(0.0042, BASIC(S.lips), s * 0.025, -0.004, 0.001, p.smile); NOEDGE.push(dimp);
  });

  // open laughing mouth with rounded upper lip, teeth, and tongue
  p.mouth = new THREE.Group(); p.mouth.position.set(0, -0.072, 0.132); h.add(p.mouth); p.mouth.visible = false;
  sph(0.027, BASIC(0x4a0a10), 0, 0, 0, p.mouth).scale.set(1.22, 0.88, 0.35);
  const lipTop = add(new THREE.TorusGeometry(0.028, 0.0042, 6, 16, Math.PI * 0.85), BASIC(S.lips), 0, 0.002, 0.004, p.mouth);
  lipTop.rotation.z = Math.PI * 0.075; lipTop.scale.set(1.12, 0.72, 1); NOEDGE.push(lipTop);
  const teeth = cap(0.0048, 0.028, BASIC(0xffffff), 0, 0.014, 0.006, p.mouth); teeth.rotation.z = Math.PI / 2; NOEDGE.push(teeth);
  const tng = sph(0.016, BASIC(S.tongue), 0, -0.011, 0.005, p.mouth); tng.scale.set(1.18, 0.62, 0.3); NOEDGE.push(tng);

  // surprised / scared "o" mouth with soft lip ring
  p.ohMouth = new THREE.Group(); p.ohMouth.position.set(0, -0.070, 0.134); h.add(p.ohMouth); p.ohMouth.visible = false;
  sph(0.015, BASIC(0x4a0a10), 0, 0, 0, p.ohMouth).scale.set(0.82, 1.02, 0.35);
  const ohRim = add(new THREE.TorusGeometry(0.015, 0.0036, 8, 16), BASIC(S.lips), 0, 0, 0.003, p.ohMouth);
  ohRim.scale.set(0.84, 1.04, 1); NOEDGE.push(ohRim);

  // ---------------- HAIR (silky sheen, layered bangs, curved locks, lush ponytail, gajra) ----------------
  const HR = L(S.hair);
  const sheenMat = new THREE.MeshBasicMaterial({ color: S.hairShine, transparent: true, opacity: 0.45, depthWrite: false });

  // crown & back volume
  add(new THREE.SphereGeometry(0.163, 32, 18, 0, Math.PI * 2, 0, Math.PI * 0.54), HR, 0, 0.008, -0.012, h).rotation.x = -0.32;
  sph(0.152, HR, 0, 0.0, -0.052, h).scale.set(1.03, 1.01, 0.96);

  // subtle silky crown highlight arc
  const sheen = add(new THREE.TorusGeometry(0.125, 0.012, 8, 22, Math.PI * 0.62), sheenMat, 0, 0.088, 0.028, h);
  sheen.rotation.set(Math.PI * 0.36, 0, Math.PI * 0.19); NOEDGE.push(sheen);

  // layered side-swept bangs
  [
    [-0.095, 0.084,  0.72, 1.15, 0.52],
    [-0.052, 0.098,  0.46, 1.28, 0.56],
    [-0.004, 0.102,  0.22, 1.32, 0.56],
    [ 0.044, 0.095,  0.02, 1.22, 0.52],
    [ 0.088, 0.080, -0.25, 1.08, 0.48],
  ].forEach(([x, y, rz, sx, sy]) => {
    const b = sph(0.049, HR, x, y, 0.114 - Math.abs(x) * 0.26, h);
    b.scale.set(sx, sy, 0.54); b.rotation.z = rz;
  });
  // wispy little forehead strands
  [-1, 1].forEach(s => {
    const wisp = cap(0.012, 0.036, HR, s * 0.118, 0.045, 0.072, h);
    wisp.rotation.z = s * 0.32; wisp.rotation.x = 0.25;
  });

  // curved two-segment face-framing locks
  [-1, 1].forEach(s => {
    const lkTop = cap(0.027, 0.095, HR, s * 0.138, -0.015, 0.036, h);
    lkTop.rotation.z = s * 0.14; lkTop.rotation.x = 0.08;
    const lkTip = cap(0.019, 0.068, HR, s * 0.134, -0.098, 0.044, h);
    lkTip.rotation.z = -s * 0.16; lkTip.rotation.x = -0.14;
  });

  // high ponytail base, ruffled scrunchie & festive jasmine gajra
  const pony = new THREE.Group(); pony.position.set(0, 0.13, -0.1); h.add(pony); p.pony = pony;
  const SCR = L(S.scrunchie);
  add(new THREE.TorusGeometry(0.041, 0.015, 8, 20), SCR, 0, 0, 0, pony).rotation.x = Math.PI / 2 - 0.6;
  for (let i = 0; i < 8; i++) {
    const a = i / 8 * Math.PI * 2;
    sph(0.014, SCR, Math.cos(a) * 0.043, Math.sin(a) * 0.022, Math.sin(a) * 0.035, pony);
  }

  // jasmine gajra with tiny green leaves & pink flower buds
  const GAJ = L(S.gajra), LEAF = L(S.leaf), FLW = L(S.hairFlower);
  for (let i = 0; i < 16; i++) {
    const a = i / 16 * Math.PI * 2;
    const gx = Math.cos(a) * 0.057, gz = Math.sin(a) * 0.057 - 0.01;
    sph(0.0125, GAJ, gx, -0.01, gz, pony);
    if (i % 4 === 0) {
      const lf = sph(0.0085, LEAF, gx * 1.12, -0.018, gz * 1.08, pony);
      lf.scale.set(1.3, 0.45, 0.8); NOEDGE.push(lf);
    }
    if (i % 8 === 2) {
      const bud = sph(0.009, FLW, gx * 1.05, -0.002, gz * 1.04, pony);
      NOEDGE.push(bud);
    }
  }

  // fuller layered S-curved ponytail (animated via p.tail)
  const tail = new THREE.Group(); tail.position.set(0, 0, -0.03); pony.add(tail); p.tail = tail;
  cap(0.046, 0.095, HR, 0, -0.055, -0.042, tail).rotation.x = 0.56;
  cap(0.040, 0.105, HR, 0, -0.145, -0.075, tail).rotation.x = 0.22;
  cap(0.028, 0.085, HR, 0, -0.225, -0.082, tail).rotation.x = -0.15;
  sph(0.020, HR, 0, -0.272, -0.074, tail).scale.set(0.9, 1.3, 0.9);
  // side volume puffs on the ponytail for a lush silhouette
  [-1, 1].forEach(s => {
    const pv = cap(0.024, 0.08, HR, s * 0.026, -0.125, -0.068, tail);
    pv.rotation.z = s * 0.22; pv.rotation.x = 0.25;
  });

  // detailed flower clip above her left ear (with tiny leaves & golden center)
  const fl = new THREE.Group(); fl.position.set(0.122, 0.082, 0.062); fl.rotation.y = 0.45; h.add(fl);
  [-1, 1].forEach(s => {
    const lf = sph(0.011, LEAF, s * 0.016, -0.012, -0.005, fl);
    lf.scale.set(1.4, 0.55, 0.5); lf.rotation.z = s * 0.4; NOEDGE.push(lf);
  });
  for (let i = 0; i < 5; i++) {
    const a = i / 5 * Math.PI * 2;
    const pt = sph(0.0115, FLW, Math.cos(a) * 0.014, Math.sin(a) * 0.014, 0.0, fl);
    pt.scale.set(1.0, 1.0, 0.65);
  }
  sph(0.008, L(0xffe14a), 0, 0, 0.006, fl);

  // ---------------- JEWELLERY (festive bindi & ornate jhumkas) ----------------
  const bnd = sph(0.011, BASIC(S.bindi), 0, 0.056, 0.147, h); bnd.scale.set(0.92, 1.12, 0.45);
  const bndTop = sph(0.0038, BASIC(S.kurtiTrim), 0, 0.069, 0.147, h); NOEDGE.push(bndTop);

  [-1, 1].forEach(s => {
    const jg = new THREE.Group();
    jg.position.set(s * 0.152, -0.052, 0.0);
    h.add(jg);
    // gold stud with pink stone center
    sph(0.0085, GOLD, 0, 0, 0, jg);
    const studGem = sph(0.0045, BASIC(S.kurti), s * 0.006, 0, 0.002, jg); NOEDGE.push(studGem);
    // bell dome + flared rim
    add(new THREE.SphereGeometry(0.012, 12, 8, 0, Math.PI * 2, 0, Math.PI * 0.55), GOLD, 0, -0.018, 0, jg);
    add(new THREE.ConeGeometry(0.017, 0.016, 14), GOLD, 0, -0.022, 0, jg);
    // ring of tiny white pearl ghungroo drops
    for (let i = 0; i < 7; i++) {
      const a = i / 7 * Math.PI * 2;
      const pr = sph(0.0032, PEARL, Math.cos(a) * 0.0155, -0.031, Math.sin(a) * 0.0155, jg);
      NOEDGE.push(pr);
    }
    // central hanging pearl drop
    sph(0.0052, PEARL, 0, -0.037, 0, jg);
  });

  // ---------------- "HEHE" ARM (two-bone IK: hand reaches her mouth wherever her head is) ----------------
  const SKM = L(S.skin);
  p.hh = { up: cap(0.043, 0.16, SKM, 0, 0, 0, p.g), fo: cap(0.04, 0.13, SKM, 0, 0, 0, p.g),
           sl: rbox(0.12, 0.15, 0.13, 0.055, S.kurti, 0, 0, 0, p.g),
           hand: new THREE.Group() };
  p.g.add(p.hh.hand);
  rbox(0.068, 0.088, 0.034, 0.016, SKM, 0, 0, 0, p.hh.hand);                              // palm (faces you)
  for (let i = 0; i < 4; i++) cap(0.0095, 0.026, SKM, -0.024 + i * 0.016, 0.056, 0.004, p.hh.hand);   // fingers up
  add(new THREE.TorusGeometry(0.04, 0.009, 6, 16), L(S.gold), 0, -0.058, 0, p.hh.hand).rotation.x = Math.PI / 2; // bangle
  Object.values(p.hh).forEach(o => o.visible = false);
  return p;
};

window.animatePinky = function (p, t, ctx) {
  const { dance, scared, sm, T, w } = ctx; const S = window.PINKY_SETTINGS;
  // laughing comes in waves while the party is on
  const wave = Math.max(0, Math.sin(t * 2.4));
  const laughHard = dance > 0.5 && wave > 0.55;
  const blinkNow = [1.9, 4.4, 6.8, 9.6, 12.7, 16.3, 19.4].some(x => Math.abs(t - x) < 0.06);
  p.eyeOpen.forEach(e => { e.visible = !laughHard; e.scale.y = S.eyeSize * (blinkNow ? 0.12 : 1) * (1 + 0.12 * scared); });
  p.eyeHappy.forEach(e => e.visible = laughHard);
  // mouth: big open laugh -> soft smile -> scared "o" after the brake
  const open = dance * (0.25 + 0.75 * wave * Math.abs(Math.sin(t * 11)));
  p.mouth.visible = dance > 0.5 && open > 0.22; p.mouth.scale.set(1, 0.55 + open * 0.8, 1);
  p.smile.visible = dance > 0.5 && !p.mouth.visible;
  p.ohMouth.visible = dance <= 0.5;
  const lift = 0.006 * wave * dance;                                           // brows lift with the laugh
  p.brows.forEach((b, i) => { b.position.y = 0.066 + S.eyeHeight + 0.012 * scared + lift; b.rotation.z = Math.PI * 0.2 + (i ? -1 : 1) * 0.15 * scared; });
  // she looks at you, then turns to watch Chacha, then stares at the window after the stop
  const watch = sm(S.watchChachaAt, S.watchChachaAt + 0.8, t) * dance;
  p.head.rotation.set(0.04 + 0.05 * wave * dance,
    (0.5 + 0.08 * Math.sin(t * 0.7)) * (1 - watch) * dance - 0.75 * watch - 0.8 * sm(T.stop, T.stop + 1.5, t),
    (S.headTilt + 0.05 * Math.sin(t * 1.3)) * dance);
  // eye contact: pupils follow the camera
  if (ctx.camPos) { p.head.updateWorldMatrix(true, false);
    const c = p.head.worldToLocal(ctx.camPos.clone()); const len = Math.max(0.2, c.length());
    const ex = Math.max(-0.009, Math.min(0.009, c.x / len * 0.02)), ey = Math.max(-0.007, Math.min(0.007, c.y / len * 0.02));
    p.pupils.forEach(q => q.position.set(ex, ey, 0)); }
  // shoulders bounce with the laugh, ponytail swings
  p.g.position.y = S.position[1] + 0.012 * wave * Math.abs(Math.sin(t * 11)) * dance;
  p.tail.rotation.z = 0.25 * Math.sin(t * 3.1) * dance; p.tail.rotation.x = 0.1 * Math.sin(t * 2.3);
  // clapping near her chin; on some laughs her right hand covers her mouth ("hehe")
  const hehe = dance * Math.max(sm(1.7, 2.0, t) * (1 - sm(2.7, 3.0, t)), sm(5.5, 5.8, t) * (1 - sm(6.4, 6.7, t)));
  p.arms.forEach((a, i) => { const s = i ? 1 : -1; const hh = s < 0 ? hehe : 0;
    // upper arm forward/up, forearm vertical and turned inward so the hand lands in front of her mouth
    a.rotation.x = (-0.85 * dance) * (1 - hh) - 1.55 * hh;
    p['f' + s].rotation.x = (-0.55 * dance) * (1 - hh) - 0.02 * hh;
    p['f' + s].rotation.y = (-s * (0.5 + (0.32 + 0.3 * Math.sin(t * w)) * dance)) * (1 - hh) + (-s * 0.8) * hh; });
  if (hehe > 0.5) { p.mouth.visible = false; p.smile.visible = true; p.eyeOpen.forEach(e => e.visible = false); p.eyeHappy.forEach(e => e.visible = true); }
  // --- IK arm for the giggle ---
  const armR = p.arms[0];
  if (hehe > 0.001 && ctx.camPos) {
    const V = p.g.position.constructor;                        // THREE.Vector3
    // clapping pose for reference (where the hand normally is)
    a0: { armR.rotation.set(-0.85 * dance, 0, -0.05); p['f-1'].rotation.set(-0.55 * dance, 0.5 * dance, 0); }
    p.g.updateWorldMatrix(true, true);
    const fR = p['f-1']; const handNormal = p.g.worldToLocal(fR.children[1].getWorldPosition(new V()));
    const mouthW = p.mouth.getWorldPosition(new V());
    const toCam = ctx.camPos.clone().sub(mouthW).normalize();
    const target = p.g.worldToLocal(mouthW.clone().add(toCam.multiplyScalar(0.045)).add(new V(0, -0.012, 0)));
    const k = hehe * hehe * (3 - 2 * hehe);
    const T = handNormal.clone().lerp(target, k);
    const S0 = new V(-0.2, 0.42, 0), Lu = 0.22, Lf = 0.2;
    const dv = T.clone().sub(S0); let d = Math.min(Lu + Lf - 0.002, Math.max(0.06, dv.length())); const u = dv.normalize();
    const cosA = (Lu * Lu + d * d - Lf * Lf) / (2 * Lu * d), sinA = Math.sqrt(Math.max(0, 1 - cosA * cosA));
    const pole = new V(-0.35, -1, 0.15); const n = pole.sub(u.clone().multiplyScalar(pole.dot(u))).normalize();
    const E = S0.clone().add(u.clone().multiplyScalar(Lu * cosA)).add(n.multiplyScalar(Lu * sinA));
    const Tf = S0.clone().add(u.clone().multiplyScalar(d));
    const place = (m, A, B, base) => { const v = B.clone().sub(A); m.position.copy(A).add(B).multiplyScalar(0.5);
      m.quaternion.setFromUnitVectors(new V(0, 1, 0), v.clone().normalize()); m.scale.set(1, v.length() / base, 1); };
    place(p.hh.up, S0, E, 0.246); place(p.hh.fo, E, Tf, 0.21);
    p.hh.sl.position.copy(S0).lerp(E, 0.22); p.hh.sl.quaternion.copy(p.hh.up.quaternion);
    p.hh.hand.position.copy(Tf); p.hh.hand.lookAt(p.g.localToWorld(Tf.clone()).add(toCam.clone().normalize()));
    armR.visible = false; Object.values(p.hh).forEach(o => o.visible = true);
  } else { armR.visible = true; Object.values(p.hh).forEach(o => o.visible = false); }
};
