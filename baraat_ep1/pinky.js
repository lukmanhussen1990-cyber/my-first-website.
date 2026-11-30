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
// =====================================================================

window.PINKY_SETTINGS = {
  // ---- colours ----
  skin:        0xa86f4c,   // warm brown skin
  noseShade:   0x93603f,   // slightly darker than skin
  kurti:       0xff5fa2,   // pink kurti
  kurtiTrim:   0xffd23b,   // gold neckline
  dupatta:     0xffd23b,   // yellow dupatta across the chest
  hair:        0x1a0f0b,   // very dark brown hair
  scrunchie:   0xff3d8b,   // pink scrunchie
  gajra:       0xfffbea,   // white jasmine flowers
  hairFlower:  0xff6fa8,   // small flower clip
  iris:        0x5a2e16,   // brown eyes
  lash:        0x1a0d08,   // lashes / brows / smile line
  blush:       0xff7f9a,   // cheek blush
  blushOpacity: 0.55,
  lips:        0x6a1420,   // smile + open mouth
  tongue:      0xff7a8a,
  gold:        0xe0b030,   // jhumkas, bangles

  // ---- face proportions ----
  headScale:   1.12,       // overall head size
  eyeSize:     1.0,        // 1.0 = default big eyes; try 1.1 for even bigger
  eyeSpacing:  0.056,      // distance of each eye from centre
  eyeHeight:   0.0,        // move eyes up (+) / down (-)
  blushSize:   1.0,

  // ---- seat & pose ----
  position:  [0.52, 0.60, -1.0],   // aisle seat next to Golu (y raised so her face clears the seat back)
  bodyTurn:  -0.95,                // radians; turns her toward you
  headTilt:   0.14,                // cute sideways head tilt
  watchChachaAt: 7.0,              // seconds: when she turns to watch Chacha dance
};

window.makePinky = function (K) {
  const { THREE, add, sph, cap, rbox, box, BASIC, L, NOEDGE, makeChar, scene } = K;
  const S = window.PINKY_SETTINGS;

  // Body from the shared character builder; we skip its generic face + hair and build our own.
  const p = makeChar({ shirt: S.kurti, pants: S.kurti, hair: 'none', skin: S.skin, noFace: true,
                       bangles: true, dupatta: S.dupatta, hs: S.headScale });
  p.g.position.set(...S.position); p.g.rotation.y = S.bodyTurn; scene.add(p.g);
  const h = p.head;

  // gold neckline on the kurti
  add(new THREE.TorusGeometry(0.075, 0.012, 8, 28), L(S.kurtiTrim), 0, 0.49, 0.0, p.g).rotation.x = Math.PI / 2;

  // ---------------- EYES (big, shiny, with lashes) ----------------
  const W = BASIC(0xffffff), IR = BASIC(S.iris), PU = BASIC(0x0d0604), LA = BASIC(S.lash);
  p.eyeOpen = []; p.eyeHappy = []; p.pupils = []; p.brows = [];
  [-1, 1].forEach(s => {
    const e = new THREE.Group(); e.position.set(s * S.eyeSpacing, S.eyeHeight, 0.125); e.rotation.y = s * 0.32;
    e.scale.setScalar(S.eyeSize); h.add(e);
    sph(0.046, W, 0, 0, 0, e).scale.set(0.88, 1.12, 0.4);                         // eye white (tall oval)
    const look = new THREE.Group(); e.add(look); p.pupils.push(look);              // iris+pupil+sparkle move together
    sph(0.031, IR, 0, -0.006, 0.012, look).scale.set(0.9, 1.05, 0.4);              // iris
    sph(0.017, PU, 0, -0.006, 0.017, look).scale.set(1, 1.05, 0.4);                // pupil
    sph(0.011, W, 0.009, 0.013, 0.022, look).scale.set(1, 1, 0.4);                 // big sparkle
    sph(0.0055, W, -0.01, -0.02, 0.022, look);                                     // small sparkle
    const lid = add(new THREE.TorusGeometry(0.044, 0.0068, 6, 20, Math.PI * 0.95), LA, 0, 0.002, 0.006, e);
    lid.rotation.z = Math.PI * 0.025; lid.scale.set(0.9, 1.12, 1);                 // upper lash line
    [0, 1, 2].forEach(k => { const l = cap(0.0042, 0.016 - k * 0.002, LA, s * (0.036 + k * 0.005), 0.034 - k * 0.011, 0.008, e);
      l.rotation.z = -s * (0.8 + k * 0.45); });                                    // lash flicks at the outer corner
    p.eyeOpen.push(e);
    // happy closed eyes  ∩ ∩  (shown while she laughs hard)
    const hp = add(new THREE.TorusGeometry(0.03, 0.0078, 6, 16, Math.PI), LA, s * S.eyeSpacing, S.eyeHeight - 0.004, 0.138, h);
    hp.visible = false; p.eyeHappy.push(hp);
    // thin arched brows
    const br = add(new THREE.TorusGeometry(0.05, 0.0056, 6, 16, Math.PI * 0.6), LA, s * 0.058, 0.066 + S.eyeHeight, 0.126, h);
    br.rotation.z = Math.PI * 0.2; br.scale.y = 0.7; p.brows.push(br);
    // rosy blush
    const bl = add(new THREE.SphereGeometry(0.03, 16, 10), new THREE.MeshBasicMaterial({ color: S.blush, transparent: true,
      opacity: S.blushOpacity, depthWrite: false }), s * 0.088, -0.048, 0.112, h);
    bl.scale.set(1.25 * S.blushSize, 0.62 * S.blushSize, 0.4); NOEDGE.push(bl);
  });

  // ---------------- NOSE + MOUTH ----------------
  sph(0.011, L(S.noseShade), 0, -0.028, 0.146, h);                                 // tiny button nose
  p.smile = add(new THREE.TorusGeometry(0.026, 0.0058, 6, 16, Math.PI * 0.8), BASIC(S.lips), 0, -0.064, 0.134, h);
  p.smile.rotation.z = Math.PI + Math.PI * 0.1;                                    // U-shaped closed smile
  p.mouth = new THREE.Group(); p.mouth.position.set(0, -0.072, 0.132); h.add(p.mouth); p.mouth.visible = false;
  sph(0.026, BASIC(0x4a0a10), 0, 0, 0, p.mouth).scale.set(1.2, 0.85, 0.35);         // open laughing mouth
  sph(0.016, BASIC(S.tongue), 0, -0.01, 0.004, p.mouth).scale.set(1.2, 0.6, 0.3);  // tongue
  box(0.036, 0.008, 0.008, BASIC(0xffffff), 0, 0.014, 0.006, p.mouth);             // top teeth
  p.ohMouth = sph(0.016, BASIC(0x4a0a10), 0, -0.07, 0.134, h); p.ohMouth.scale.set(0.8, 1.0, 0.35); p.ohMouth.visible = false;

  // ---------------- HAIR (bangs, side locks, high ponytail, gajra) ----------------
  const HR = L(S.hair);
  add(new THREE.SphereGeometry(0.162, 32, 18, 0, Math.PI * 2, 0, Math.PI * 0.52), HR, 0, 0.008, -0.012, h).rotation.x = -0.32;
  sph(0.15, HR, 0, 0.0, -0.05, h).scale.set(1.02, 1.0, 0.95);                      // back volume
  [[-0.085, 0.092, 0.6], [-0.035, 0.1, 0.35], [0.02, 0.098, 0.15], [0.07, 0.085, -0.1]].forEach(([x, y, rz]) => {
    const b = sph(0.05, HR, x, y, 0.112 - Math.abs(x) * 0.25, h); b.scale.set(1.25, 0.55, 0.55); b.rotation.z = rz; });  // side-swept bangs
  [-1, 1].forEach(s => { const lk = cap(0.028, 0.11, HR, s * 0.137, -0.035, 0.035, h); lk.rotation.z = s * 0.12; });     // face-framing locks
  const pony = new THREE.Group(); pony.position.set(0, 0.13, -0.1); h.add(pony); p.pony = pony;
  add(new THREE.TorusGeometry(0.04, 0.016, 8, 20), L(S.scrunchie), 0, 0, 0, pony).rotation.x = Math.PI / 2 - 0.6;
  for (let i = 0; i < 14; i++) { const a = i / 14 * Math.PI * 2;                   // jasmine gajra ring
    sph(0.012, L(S.gajra), Math.cos(a) * 0.055, -0.01, Math.sin(a) * 0.055 - 0.01, pony); }
  const tail = new THREE.Group(); tail.position.set(0, 0, -0.03); pony.add(tail); p.tail = tail;
  cap(0.04, 0.1, HR, 0, -0.06, -0.04, tail).rotation.x = 0.5;
  cap(0.032, 0.1, HR, 0, -0.15, -0.07, tail).rotation.x = 0.2;
  sph(0.022, HR, 0, -0.22, -0.08, tail);
  // little flower clip above her left ear
  const fl = new THREE.Group(); fl.position.set(0.12, 0.08, 0.06); h.add(fl);
  for (let i = 0; i < 5; i++) { const a = i / 5 * Math.PI * 2; sph(0.012, L(S.hairFlower), Math.cos(a) * 0.014, Math.sin(a) * 0.014, 0.0, fl); }
  sph(0.008, L(0xffe14a), 0, 0, 0.006, fl);

  // ---------------- JEWELLERY ----------------
  sph(0.011, BASIC(0xd0102a), 0, 0.058, 0.146, h);                                 // bindi
  [-1, 1].forEach(s => {                                                           // jhumka earrings
    const j = add(new THREE.ConeGeometry(0.015, 0.022, 12), L(S.gold), s * 0.153, -0.072, 0.0, h);
    sph(0.006, L(S.gold), s * 0.153, -0.088, 0.0, h); sph(0.007, L(S.gold), s * 0.15, -0.052, 0.0, h); });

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
  p.brows.forEach((b, i) => { b.position.y = 0.066 + S.eyeHeight + 0.012 * scared; b.rotation.z = Math.PI * 0.2 + (i ? -1 : 1) * 0.15 * scared; });
  // she looks at you, then turns to watch Chacha, then stares at the window after the stop
  const watch = sm(S.watchChachaAt, S.watchChachaAt + 0.8, t) * dance;
  p.head.rotation.set(0.04 + 0.05 * wave * dance,
    (0.5 + 0.08 * Math.sin(t * 0.7)) * (1 - watch) * dance - 0.75 * watch - 0.8 * sm(T.stop, T.stop + 1.5, t),
    (S.headTilt + 0.05 * Math.sin(t * 1.3)) * dance);
  p.pupils.forEach(q => q.position.set(0.004 * Math.sin(t * 0.8), 0, 0));
  // shoulders bounce with the laugh, ponytail swings
  p.g.position.y = S.position[1] + 0.012 * wave * Math.abs(Math.sin(t * 11)) * dance;
  p.tail.rotation.z = 0.25 * Math.sin(t * 3.1) * dance; p.tail.rotation.x = 0.1 * Math.sin(t * 2.3);
  // clapping near her chin
  p.arms.forEach((a, i) => { const s = i ? 1 : -1; a.rotation.x = -0.85 * dance;
    p['f' + s].rotation.x = -0.55 * dance; p['f' + s].rotation.y = -s * (0.5 + (0.32 + 0.3 * Math.sin(t * w)) * dance); });
};
