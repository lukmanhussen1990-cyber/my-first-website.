// Sets (environments). Each returns { group, env, update(t), ...handles }.
import * as THREE from 'three';
import { mat, glow, PAL } from './materials.js';
import { canvasTex, signTex, tileTex, noiseTex, fitFont } from './textures.js';
import { box, rbox, cyl, bar, quad, sign, instanced, shadowy, makeLane, makeGumRack, makeGondola, makeShelfFace, makeFreezerFace,
  makeCar, makeTree, makePalm, makeCloud, makeLampPost, makeBassinet, productMat } from './props.js';
import { rng, range, pick, TAU, clamp, smooth } from './util.js';

const segs = (n, len = 30, cap = 90) => Math.max(1, Math.min(cap, Math.ceil(n / len)));
function ground(w, d, m, x = 0, y = 0, z = 0) {
  const p = new THREE.Mesh(new THREE.PlaneGeometry(w, d, segs(w), segs(d)), m);
  p.rotation.x = -Math.PI / 2; p.position.set(x, y, z); p.receiveShadow = true; return p;
}
function noShadow(o) { o.traverse((m) => { if (m.isMesh) m.castShadow = false; }); return o; }

// ============================== SUPERMARKET ==============================
export const STORE = {
  laneX: (i) => 3 * (i - 1),             // customer walkway x for lane i (1..5); lane 1 is dead center
  aisleX: [-8.0, -4.8, -1.6, 1.6, 4.8, 8.0], // aisle walkway centers (3 = frozen, 4 = cereal)
  aisleFront: -7.2, aisleBack: -31, doorX: 0, doorZ: 7,
};
export function makeStore() {
  const g = new THREE.Group();
  const env = {
    sunDir: [0.18, 1, 0.3], sunIntensity: 1.55, sun: 0xfffaf0, hemi: 1.15, hemiSky: 0xfffcf4, hemiGround: 0xd6cfc0,
    envIntensity: 0.8, fog: 0xf2eee6, fogNear: 25, fogFar: 85, skyTop: 0x6aa6e6, skyHorizon: 0xd9ebfb, exposure: 1.02,
  };
  const floorTex = tileTex({ n: 4, base: [234, 232, 226], vary: 7, repeat: [22, 23], checker: null });
  g.add(ground(44, 46, new THREE.MeshStandardMaterial({ map: floorTex, roughness: 0.32, metalness: 0.0 }), 0, 0, -12));
  // ceiling + light panels
  const ceil = ground(44, 46, mat(0xf4f4f2, { rough: 0.9 }), 0, 5.2, -12); ceil.rotation.x = Math.PI / 2; ceil.receiveShadow = false; g.add(ceil);
  const panelM = glow(0xfdfdf8);
  const panels = [];
  for (let x = -16; x <= 16; x += 3.2) for (let z = -32; z <= 4; z += 2.6) panels.push({ x, y: 5.17, z, w: 0.32, h: 0.04, d: 1.3, color: 0xffffff });
  const pm = instanced(new THREE.BoxGeometry(1, 1, 1), panelM, panels); pm.castShadow = false; g.add(pm);
  // walls
  const wallM = mat(0xece5d6, { rough: 0.9 });
  const back = box(44, 5.2, 0.3, wallM, 0, 2.6, -34); back.castShadow = false; g.add(back);
  for (const s of [-1, 1]) { const w = box(0.3, 5.2, 46, wallM, s * 21, 2.6, -12); w.castShadow = false; g.add(w); }
  g.add(box(44, 0.5, 0.32, mat(0x2f8f57), 0, 4.4, -33.8));
  for (const [txt, x] of [['PRODUCE', -12], ['DAIRY', 0], ['BAKERY', 12]]) { const s = sign(txt, 5, 1, { bg: '#2f8f57', fg: '#ffffff' }); s.position.set(x, 3.4, -33.82); g.add(s); }
  // front wall: glass + frames + automatic doors
  const frame = mat(0x8a9097, { metal: 0.6, rough: 0.35 });
  const glassM = new THREE.MeshStandardMaterial({ color: 0xcfe9ff, roughness: 0.05, metalness: 0.1, transparent: true, opacity: 0.18, depthWrite: false });
  const fz = STORE.doorZ;
  g.add(noShadow(box(44, 1.4, 0.3, wallM, 0, 4.5, fz)));
  for (let x = -21; x <= 21; x += 2.4) if (Math.abs(x - STORE.doorX) > 1.4) g.add(noShadow(box(0.12, 3.8, 0.14, frame, x, 1.9, fz)));
  const gl = new THREE.Mesh(new THREE.PlaneGeometry(44, 3.8), glassM); gl.position.set(0, 1.9, fz); gl.userData.noAO = true; g.add(gl);
  const doors = [];
  for (const s of [-1, 1]) {
    const d = new THREE.Group();
    d.add(new THREE.Mesh(new THREE.PlaneGeometry(1.2, 2.6), glassM));
    d.add(noShadow(box(1.2, 0.08, 0.06, frame, 0, 1.3, 0)), noShadow(box(1.2, 0.08, 0.06, frame, 0, -1.3, 0)), noShadow(box(0.08, 2.6, 0.06, frame, s * 0.6, 0, 0)));
    d.position.set(STORE.doorX + s * 0.6, 1.3, fz - 0.15); d.userData.side = s; g.add(d); doors.push(d);
  }
  const ds = sign('AUTOMATIC DOOR', 1.4, 0.18, { bg: '#ffffff', fg: '#333333' }); ds.position.set(STORE.doorX, 2.85, fz - 0.17); ds.rotation.y = Math.PI; g.add(ds);
  // outside: bright lot
  g.add(ground(80, 60, mat(0x8a8d91, { map: noiseTex({ base: [128, 130, 134], amp: 22, repeat: [20, 15] }), flat: false }), 0, -0.01, 38));
  for (let i = 0; i < 6; i++) { const c = makeCar(pick(rng(i + 9), [0xd84343, 0x3f7fd9, 0xf2f2f2, 0x333333, 0x2e7d4f]), i); c.position.set(-16 + i * 6.5, 0, 18 + (i % 2) * 7); c.rotation.y = Math.PI / 2; g.add(c); }
  for (let i = 0; i < 8; i++) { const t = makeTree(i + 3, 1.3); t.position.set(-24 + i * 7, 0, 32); g.add(t); }

  // aisles
  const len = STORE.aisleFront - STORE.aisleBack, zc = (STORE.aisleFront + STORE.aisleBack) / 2;
  const kinds = ['snacks', 'mixed', 'frozen', 'cereal', 'mixed', 'snacks'];
  const face = (kind, dir, x, seed) => {
    const f = kind === 'frozen' ? makeFreezerFace(len, seed) : makeShelfFace(len, kind === 'snacks' ? 'mixed' : kind, seed);
    if (dir < 0) f.rotation.y = Math.PI;
    f.position.set(x + dir * (kind === 'frozen' ? 0.0 : 0.06), 0, zc); g.add(f);
  };
  const gx = [-9.6, -6.4, -3.2, 0, 3.2, 6.4, 9.6];
  gx.forEach((x, i) => {
    const left = kinds[i - 1], right = kinds[i];
    g.add(box(0.12, 2.05, len, mat(0xd9d4c8, { rough: 0.7 }), x, 1.02, zc));
    g.add(box(1.0, 0.12, len, mat(0xbfbab0), x, 0.06, zc));
    if (left) face(left, -1, x, 40 + i * 7);
    if (right) face(right, 1, x, 140 + i * 7);
    if (i === 0 || i === gx.length - 1) return;
    // end cap display facing the front walkway
    const ec = new THREE.Group(); ec.position.set(x, 0, STORE.aisleFront - 0.2); g.add(ec);
    ec.add(box(1.1, 0.35, 0.7, mat(0xc0392b), 0, 0.17, 0));
    const r = rng(77 + i), items = [];
    for (let lv = 0; lv < 4; lv++) for (let k = 0; k < 4 - lv; k++) items.push({ x: -0.36 + k * 0.24 + lv * 0.12, y: 0.47 + lv * 0.25, z: 0, w: 0.22, h: 0.24, d: 0.3, color: pick(r, [0xffc107, 0xe53935, 0x1e88e5, 0x43a047]) });
    ec.add(instanced(new THREE.BoxGeometry(1, 1, 1), productMat(), items));
    const sale = sign('SALE', 0.8, 0.3, { bg: '#ffeb3b', fg: '#d32f2f' }); sale.position.set(0, 1.75, 0.2); ec.add(sale);
  });
  // hanging aisle signs
  const names = [['1', 'SNACKS'], ['2', 'CANNED GOODS'], ['3', 'FROZEN FOODS'], ['4', 'CEREAL'], ['5', 'PASTA • RICE'], ['6', 'DRINKS']];
  STORE.aisleX.forEach((x, i) => {
    const tex = canvasTex(512, 256, (c, w, h) => {
      c.fillStyle = '#1f6f45'; c.fillRect(0, 0, w, h); c.fillStyle = '#ffffff'; c.fillRect(0, 0, h * 0.85, h);
      c.fillStyle = '#1f6f45'; c.textAlign = 'center'; c.textBaseline = 'middle'; fitFont(c, names[i][0], h * 0.7, h * 0.7); c.fillText(names[i][0], h * 0.42, h * 0.53);
      c.fillStyle = '#ffffff'; fitFont(c, names[i][1], w - h * 1.0, h * 0.3); c.fillText(names[i][1], h * 0.85 + (w - h * 0.85) / 2, h * 0.53);
    });
    const s = new THREE.Mesh(new THREE.BoxGeometry(2.0, 1.0, 0.04), [mat(0x1f6f45), mat(0x1f6f45), mat(0x1f6f45), mat(0x1f6f45), glow(0xffffff, { map: tex }), glow(0xffffff, { map: tex })]);
    s.position.set(x, 3.75, STORE.aisleFront - 1.2); g.add(noShadow(s));
    g.add(noShadow(bar(new THREE.Vector3(x - 0.8, 4.25, STORE.aisleFront - 1.2), new THREE.Vector3(x - 0.8, 5.2, STORE.aisleFront - 1.2), 0.01, mat(0x666666))));
    g.add(noShadow(bar(new THREE.Vector3(x + 0.8, 4.25, STORE.aisleFront - 1.2), new THREE.Vector3(x + 0.8, 5.2, STORE.aisleFront - 1.2), 0.01, mat(0x666666))));
  });
  // checkout lanes
  const lanes = [];
  for (let i = 1; i <= 5; i++) {
    const L = makeLane(i, { open: i === 1, screen: 'WELCOME' });
    L.position.set(STORE.laneX(i) + 0.95, 0, 0); g.add(L); lanes.push(L);
    const gr = makeGumRack(i); gr.position.set(STORE.laneX(i) - 0.74, 0, -1.75); gr.rotation.y = Math.PI; g.add(gr);
  }
  const co = sign('CHECKOUT', 3.2, 0.7, { bg: '#d32f2f', fg: '#ffffff' }); co.position.set(4.5, 4.0, -3.2); g.add(noShadow(co));
  const bn = co.clone(); bn.rotation.y = Math.PI; bn.position.z -= 0.01; g.add(bn);
  const lane2Banner = sign('LANE 2 NOW OPEN!', 2.4, 0.5, { bg: '#2e7d32', fg: '#ffffff', glow: true }); lane2Banner.position.set(STORE.laneX(2) + 0.4, 3.25, -1.34); lane2Banner.rotation.y = Math.PI; lane2Banner.visible = false; g.add(lane2Banner);
  const aloha = new THREE.Group(); aloha.visible = false; g.add(aloha);
  const al = sign('ALOHA MARKET', 4.2, 0.9, { bg: '#ff7043', fg: '#ffffff' }); al.position.set(2.2, 3.7, -2.6); aloha.add(al);
  for (const x of [-1.6, 6.2]) { const lei = new THREE.Mesh(new THREE.TorusGeometry(0.5, 0.08, 6, 16), mat(0xff4f9a)); lei.position.set(x, 3.6, -2.55); aloha.add(lei); }

  const set = {
    group: g, env, lanes, doors, doorOpen: 0, lane2: false, belt: 0.0, checkoutSign: [co, bn], aloha,
    setAloha(on) { aloha.visible = on; co.visible = bn.visible = !on; },
    setLane2(on) { this.lane2 = on; lanes[1].userData.setOpen(on); lane2Banner.visible = on; },
    update(t) {
      for (const d of doors) d.position.x = STORE.doorX + d.userData.side * (0.6 + 1.15 * smooth(this.doorOpen));
      for (const L of lanes) L.userData.beltTex.offset.y = -t * 0.35;
    },
  };
  return set;
}

// ============================== PARKING LOT (downhill) ==============================
export const LOT = { slope: 0.231, top: 2, bottom: 52 };
export const lotY = (z) => (z <= LOT.top ? 0 : z >= LOT.bottom ? -(LOT.bottom - LOT.top) * LOT.slope : -(z - LOT.top) * LOT.slope);
export function makeLot() {
  const g = new THREE.Group();
  const env = { sunDir: [-0.5, 1, 0.55], sunIntensity: 2.8, hemi: 1.0, envIntensity: 0.5, fogNear: 60, fogFar: 260 };
  const yb = lotY(LOT.bottom);
  const lotTex = canvasTex(1024, 2048, (c, w, h) => {
    const r = rng(4);
    c.fillStyle = '#5d6066'; c.fillRect(0, 0, w, h);
    for (let i = 0; i < 9000; i++) { const v = 80 + r() * 40; c.fillStyle = `rgba(${v},${v},${v + 4},0.35)`; c.fillRect(r() * w, r() * h, 3, 3); }
    c.strokeStyle = '#f4f4f4'; c.lineWidth = 7;
    const px = (x) => ((x + 15) / 30) * w, pz = (z) => ((z - LOT.top) / (LOT.bottom - LOT.top)) * h;
    for (let z = LOT.top + 1; z < LOT.bottom - 2; z += 2.7) for (const [x0, x1] of [[-11, -4.5], [4.5, 11]]) { c.beginPath(); c.moveTo(px(x0), pz(z)); c.lineTo(px(x1), pz(z)); c.stroke(); }
    c.setLineDash([40, 40]); c.strokeStyle = '#f2c94c'; c.lineWidth = 9; c.beginPath(); c.moveTo(px(0), 0); c.lineTo(px(0), h); c.stroke();
  });
  g.add(quad(new THREE.Vector3(-15, 0, LOT.top), new THREE.Vector3(15, 0, LOT.top), new THREE.Vector3(15, yb, LOT.bottom), new THREE.Vector3(-15, yb, LOT.bottom),
    new THREE.MeshStandardMaterial({ map: lotTex, roughness: 0.9 }), null, { flip: true, uvs: [0, 1, 1, 1, 1, 0, 0, 0] }));
  g.add(ground(30, 12, mat(0xb8b8b2, { map: tileTex({ n: 4, base: [190, 190, 184], vary: 8, repeat: [8, 3] }) }), 0, 0, -4));
  // curb + speed bump at bottom, road beyond
  const bump = cyl(0.25, 0.25, 30, mat(0xf2c230), 0, yb - 0.05, LOT.bottom - 1.0, 10); bump.rotation.z = Math.PI / 2; g.add(bump);
  for (let x = -14; x < 15; x += 2) { const k = box(1, 0.02, 0.5, mat(0x222222), x, yb + 0.2, LOT.bottom - 1.0); k.rotation.x = -0.4; g.add(k); }
  g.add(ground(200, 60, mat(0x4c4f55, { map: noiseTex({ base: [76, 79, 85], repeat: [40, 12] }), flat: false }), 0, yb, LOT.bottom + 30));
  g.add(ground(400, 400, mat(0x6fae4a), 0, yb - 0.05, 0));
  // grass banks along the slope
  for (const s of [-1, 1]) g.add(quad(new THREE.Vector3(s * 15, 0, LOT.top), new THREE.Vector3(s * 15, yb, LOT.bottom), new THREE.Vector3(s * 60, yb, LOT.bottom), new THREE.Vector3(s * 60, 0, LOT.top), mat(0x76b351, { side: THREE.DoubleSide }), null));
  // store facade
  const fac = new THREE.Group(); fac.position.set(0, 0, -7); g.add(fac);
  fac.add(box(40, 7, 4, mat(0xe9e1cf), 0, 3.5, -2));
  fac.add(box(40, 0.6, 4.2, mat(0x2f8f57), 0, 6.9, -2));
  const nm = sign('FRESHWAY MARKET', 14, 1.8, { bg: '#2f8f57', fg: '#ffffff' }); nm.position.set(0, 5.6, 0.02); fac.add(nm);
  const glassStrip = box(30, 3.2, 0.1, mat(0x9fc6e0, { rough: 0.1, metal: 0.3 }), 0, 1.7, 0.01); fac.add(glassStrip);
  fac.add(box(2.6, 2.8, 0.12, mat(0x2a3b4a, { rough: 0.1, metal: 0.4 }), 0, 1.4, 0.05));
  // parked cars on slope
  const tilt = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), Math.atan(LOT.slope));
  const r = rng(12);
  for (let z = LOT.top + 2.4; z < LOT.bottom - 4; z += 2.7) for (const sx of [-1, 1]) {
    if (r() < 0.38) continue;
    const c = makeCar(pick(r, [0xd84343, 0x3f7fd9, 0xf2f2f2, 0x333333, 0x2e7d4f, 0xf2b134, 0x8e8e8e]), Math.floor(r() * 100));
    c.scale.setScalar(0.92);
    const yaw = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), sx > 0 ? -Math.PI / 2 : Math.PI / 2);
    c.quaternion.copy(tilt).multiply(yaw);
    c.position.set(sx * 7.8, lotY(z), z); g.add(c);
  }
  for (let z = 6; z < LOT.bottom; z += 14) for (const sx of [-1, 1]) { const l = makeLampPost(6); l.position.set(sx * 12.5, lotY(z), z); l.rotation.y = sx > 0 ? Math.PI / 2 : -Math.PI / 2; g.add(l); }
  for (let i = 0; i < 18; i++) { const t = makeTree(i + 40, range(r, 1.2, 1.8)); const z = range(r, 0, 70), sx = r() < 0.5 ? -1 : 1; t.position.set(sx * range(r, 17, 30), lotY(Math.min(z, LOT.bottom)), z); g.add(t); }
  for (let i = 0; i < 6; i++) { const c = makeCloud(i + 3, range(r, 1.5, 2.5)); c.position.set(range(r, -120, 120), range(r, 40, 70), range(r, 60, 260)); g.add(c); }
  return { group: g, env };
}

// ============================== FREEWAY ==============================
export const FWY = { lanes: [7.2, 3.6, 0, -3.6, -7.2], carpool: 7.2 };
export function makeFreeway() {
  const g = new THREE.Group();
  const env = { sunDir: [0.6, 1, -0.2], sunIntensity: 2.9, hemi: 1.0, envIntensity: 0.45, fogNear: 80, fogFar: 420, skyTop: 0x4f92dc };
  const L = 1400, z0 = -100, zc = z0 + L / 2;
  g.add(ground(18.4, L, mat(0x8a8d94, { map: noiseTex({ base: [118, 120, 126], amp: 24, repeat: [4, 300] }), flat: false, rough: 0.92 }), 0, 0, zc));
  g.add(ground(3, L, mat(0x8f9297), 10.7, -0.01, zc), ground(3, L, mat(0x8f9297), -10.7, -0.01, zc));
  const white = mat(0xf6f6f6, { rough: 0.6 }), yellow = mat(0xf2c230, { rough: 0.6 });
  const dashes = [];
  for (let z = z0; z < z0 + L; z += 12) for (const x of [1.8, -1.8, -5.4]) dashes.push({ x, y: 0.012, z, w: 0.16, h: 0.01, d: 3.2, color: 0xffffff });
  g.add(noShadow(instanced(new THREE.BoxGeometry(1, 1, 1), white, dashes)));
  for (const x of [5.25, 5.55]) g.add(noShadow(box(0.14, 0.01, L, white, x, 0.012, zc)));
  g.add(noShadow(box(0.16, 0.01, L, yellow, 8.95, 0.012, zc)), noShadow(box(0.16, 0.01, L, white, -8.95, 0.012, zc)));
  const dia = canvasTex(256, 512, (c, w, h) => { c.clearRect(0, 0, w, h); c.strokeStyle = '#ffffff'; c.lineWidth = 16; c.beginPath(); c.moveTo(w / 2, 10); c.lineTo(w - 20, h / 2); c.lineTo(w / 2, h - 10); c.lineTo(20, h / 2); c.closePath(); c.stroke(); });
  const word = canvasTex(256, 1024, (c, w, h) => { c.clearRect(0, 0, w, h); c.fillStyle = '#ffffff'; c.save(); c.translate(w / 2, h / 2); c.rotate(-Math.PI / 2); c.textAlign = 'center'; c.textBaseline = 'middle'; fitFont(c, 'CARPOOL', h * 0.9, w * 0.8); c.scale(1, 1); c.fillText('CARPOOL', 0, 0); c.restore(); });
  for (let z = z0 + 30; z < z0 + L; z += 70) {
    const d = ground(1.6, 4.5, new THREE.MeshStandardMaterial({ map: dia, transparent: true, alphaTest: 0.4, roughness: 0.7 }), FWY.carpool, 0.014, z); d.receiveShadow = true; g.add(d);
    const wd = ground(2.4, 6.5, new THREE.MeshStandardMaterial({ map: word, transparent: true, alphaTest: 0.4, roughness: 0.7 }), FWY.carpool, 0.014, z + 12); wd.rotation.z = Math.PI; g.add(wd);
  }
  // median barrier + opposite carriageway
  const jersey = new THREE.Shape(); jersey.moveTo(-0.3, 0); jersey.lineTo(0.3, 0); jersey.lineTo(0.12, 0.3); jersey.lineTo(0.08, 0.85); jersey.lineTo(-0.08, 0.85); jersey.lineTo(-0.12, 0.3); jersey.closePath();
  const jg = new THREE.ExtrudeGeometry(jersey, { depth: L, steps: segs(L), bevelEnabled: false }); jg.translate(0, 0, z0);
  const jm = new THREE.Mesh(jg, mat(0xc9c6bf)); jm.position.x = 12.4; jm.castShadow = jm.receiveShadow = true; g.add(jm);
  g.add(ground(18.4, L, mat(0x55585e, { map: noiseTex({ base: [86, 88, 94], amp: 26, repeat: [4, 300] }), flat: false }), 22, 0, zc));
  // right guardrail
  const posts = [];
  for (let z = z0; z < z0 + L; z += 4) posts.push({ x: -12.4, y: 0.4, z, w: 0.1, h: 0.8, d: 0.1, color: 0x9a9a9a });
  g.add(instanced(new THREE.BoxGeometry(1, 1, 1), mat(0x9a9a9a, { metal: 0.5, rough: 0.4 }), posts));
  g.add(box(0.08, 0.3, L, mat(0xc4c8cc, { metal: 0.6, rough: 0.3 }), -12.35, 0.7, zc));
  // terrain
  g.add(ground(2000, 3000, mat(0x77b04f), 0, -0.05, zc));
  const r = rng(31);
  const hillM = mat(0x6aa548), hillM2 = mat(0x5e9a42);
  for (let i = 0; i < 40; i++) {
    const h = new THREE.Mesh(new THREE.IcosahedronGeometry(range(r, 18, 40), 1), r() < 0.5 ? hillM : hillM2);
    const side = r() < 0.5 ? -1 : 1;
    h.position.set(side * range(r, 45, 160), -range(r, 8, 18), range(r, z0, z0 + L)); h.scale.y = range(r, 0.35, 0.6); h.receiveShadow = true; g.add(h);
  }
  for (let i = 0; i < 70; i++) { const t = makeTree(i + 200, range(r, 1.2, 2.0)); const side = r() < 0.5 ? -1 : 1; t.position.set(side * range(r, 16, 60), 0, range(r, z0, z0 + L)); g.add(t); }
  for (let i = 0; i < 9; i++) { const m = new THREE.Mesh(new THREE.ConeGeometry(range(r, 90, 160), range(r, 70, 130), 5), mat(0x8fa9bf)); m.position.set(range(r, -500, 500), 0, z0 + L + range(r, 100, 400)); g.add(m); }
  for (let i = 0; i < 10; i++) { const c = makeCloud(i + 50, range(r, 2, 3.5)); c.position.set(range(r, -200, 200), range(r, 55, 90), range(r, z0, z0 + L + 200)); g.add(c); }
  // overhead sign gantries
  for (const zz of [180, 520, 900]) {
    const gy = new THREE.Group(); gy.position.z = zz; g.add(gy);
    for (const x of [-11.5, 11.5]) gy.add(cyl(0.18, 0.18, 7.5, mat(0x8a8a8a, { metal: 0.5 }), x, 3.75, 0, 8));
    gy.add(box(23.5, 0.5, 0.5, mat(0x8a8a8a, { metal: 0.5 }), 0, 7.2, 0));
    const s1 = sign(['CARPOOL ONLY', '2+ PERSONS'], 5.6, 2.4, { bg: '#ffffff', fg: '#111111', border: '#111111' }); s1.position.set(FWY.carpool, 5.8, -0.28); s1.rotation.y = Math.PI; gy.add(s1);
    const s2 = sign(['PACIFIC COAST', 'NEXT EXIT'], 7, 2.4, { bg: '#11753f', fg: '#ffffff', border: '#ffffff' }); s2.position.set(-3.6, 5.8, -0.28); s2.rotation.y = Math.PI; gy.add(s2);
  }
  // traffic
  const cars = [];
  const cr = rng(8);
  for (let i = 0; i < 18; i++) {
    const lane = [1, 3, 4, 2][i % 4];
    const c = makeCar(pick(cr, [0xd84343, 0x3f7fd9, 0xf2f2f2, 0x333333, 0x2e7d4f, 0xf2b134, 0x8e8e8e, 0x7b3fb0]), i);
    c.userData = { x: FWY.lanes[lane], z: range(cr, -60, 140), v: range(cr, 21, 26) };
    g.add(c); cars.push(c);
  }
  const oncoming = [];
  for (let i = 0; i < 8; i++) { const c = makeCar(pick(cr, [0xf2f2f2, 0x333333, 0xd84343]), i + 50); c.rotation.y = Math.PI; c.userData = { x: 22 - (i % 3) * 3.6, z: range(cr, 0, 300), v: -28 }; g.add(c); oncoming.push(c); }
  return {
    group: g, env, cars,
    update(t) {
      const tt = t - 20.6;
      for (const c of [...cars, ...oncoming]) { c.position.set(c.userData.x, 0, c.userData.z + 40 + c.userData.v * tt); }
    },
  };
}
export const fwyCartZ = (t) => 40 + 27 * (t - 20.6);

// ============================== OCEAN ==============================
export function waveH(x, z, t, amp = 1) {
  return amp * (0.35 * Math.sin(x * 0.18 + t * 1.3) + 0.25 * Math.sin(z * 0.23 - t * 1.1 + x * 0.05) + 0.12 * Math.sin((x + z) * 0.5 + t * 2.1));
}
function makeWater(size, seg, color, amp) {
  const geo = new THREE.PlaneGeometry(size, size, seg, seg);
  geo.rotateX(-Math.PI / 2);
  const m = new THREE.MeshStandardMaterial({ color, roughness: 0.3, metalness: 0.05, flatShading: true, envMapIntensity: 0.18 });
  const water = new THREE.Mesh(geo, m); water.receiveShadow = true;
  const base = geo.attributes.position.array.slice();
  water.userData.update = (t, ox = 0, oz = 0) => {
    const p = geo.attributes.position;
    for (let i = 0; i < p.count; i++) p.setY(i, waveH(base[i * 3] + ox, base[i * 3 + 2] + oz, t, amp));
    p.needsUpdate = true; geo.computeVertexNormals();
  };
  return water;
}
export function makeOcean() {
  const g = new THREE.Group();
  const env = { sunDir: [0.4, 0.8, -0.6], sunIntensity: 3.0, hemi: 0.9, envIntensity: 0.4, fog: 0xbfdcf2, fogNear: 60, fogFar: 330, skyHorizon: 0xd4ebfb, skyTop: 0x3f86d6 };
  const water = makeWater(240, 90, 0x1d7fc0, 1.0); g.add(water);
  const far = ground(4000, 4000, mat(0x2a86c4, { rough: 0.3 }), 0, -0.6, 0); far.receiveShadow = false; g.add(far);
  const r = rng(5);
  for (let i = 0; i < 5; i++) { const isl = new THREE.Mesh(new THREE.ConeGeometry(range(r, 30, 60), range(r, 20, 45), 6), mat(0x4f8f4a)); isl.position.set(range(r, -400, 400), 0, range(r, 280, 420)); g.add(isl); }
  for (let i = 0; i < 8; i++) { const c = makeCloud(i + 90, range(r, 2, 3)); c.position.set(range(r, -250, 250), range(r, 45, 80), range(r, 60, 380)); g.add(c); }
  return { group: g, env, water, update(t) { water.userData.update(t); } };
}

// ============================== CLIFF ==============================
export function makeCliff() {
  const g = new THREE.Group();
  const env = { sunDir: [0.5, 0.9, -0.4], sunIntensity: 2.9, hemi: 1.0, envIntensity: 0.45, fog: 0xc3def3, fogNear: 90, fogFar: 520 };
  // road on the cliff top, ending at z = 0; ocean far below
  g.add(ground(18.4, 120, mat(0x8a8d94, { map: noiseTex({ base: [118, 120, 126], amp: 24, repeat: [4, 30] }), flat: false }), 0, 0, -60));
  g.add(ground(160, 140, mat(0x7cb553), 0, -0.03, -70));
  const rockM = mat(0x9b8a76), rockM2 = mat(0x857562);
  const r = rng(9);
  for (let i = 0; i < 70; i++) {
    const s = range(r, 2.5, 6);
    const m = new THREE.Mesh(new THREE.IcosahedronGeometry(s, 0), r() < 0.5 ? rockM : rockM2);
    m.position.set(range(r, -60, 60), -range(r, 1, 44), range(r, -6, 1)); m.rotation.set(r() * 3, r() * 3, r() * 3); m.castShadow = m.receiveShadow = true; g.add(m);
  }
  const faceGeo = new THREE.PlaneGeometry(220, 48, 44, 12); const fp = faceGeo.attributes.position;
  for (let i = 0; i < fp.count; i++) { const y = fp.getY(i); fp.setZ(i, (r() - 0.5) * 4.5 - Math.max(0, -y - 10) * 0.12); }
  faceGeo.computeVertexNormals();
  const face = new THREE.Mesh(faceGeo, mat(0x8f7f6b)); face.position.set(0, -23.5, -1.5); face.castShadow = face.receiveShadow = true; g.add(face);
  // broken guardrail
  const rail = mat(0xc4c8cc, { metal: 0.6, rough: 0.3 });
  for (const s of [-1, 1]) { g.add(box(5, 0.3, 0.08, rail, s * 7, 0.7, -0.6)); g.add(cyl(0.05, 0.05, 0.8, mat(0x9a9a9a), s * 5, 0.4, -0.6, 6)); }
  const bent = box(2.2, 0.3, 0.08, rail, 2.5, 0.5, 0.2); bent.rotation.set(0.4, 0.6, 0.3); g.add(bent);
  const warn = sign(['DANGER', 'CLIFF AHEAD'], 1.6, 1.0, { bg: '#ffd600', fg: '#111111', border: '#111111' }); warn.position.set(7.5, 1.6, -9); g.add(warn);
  g.add(cyl(0.05, 0.05, 1.2, mat(0x8a8a8a), 7.5, 0.6, -9.05, 6));
  const water = makeWater(500, 70, 0x1d7fc0, 1.0); water.position.y = -44; g.add(water);
  const far = ground(4000, 4000, mat(0x2a86c4, { rough: 0.3 }), 0, -44.6, 0); g.add(far);
  for (let i = 0; i < 8; i++) { const c = makeCloud(i + 120, range(r, 2.5, 3.5)); c.position.set(range(r, -260, 260), range(r, 30, 70), range(r, 80, 400)); g.add(c); }
  const head = new THREE.Mesh(new THREE.IcosahedronGeometry(80, 1), mat(0x6f9e52)); head.position.set(-180, -60, 260); head.scale.y = 0.8; g.add(head);
  return { group: g, env, water, update(t) { water.userData.update(t); } };
}

// ============================== BEACH ==============================
export function makeBeach() {
  const g = new THREE.Group();
  const env = { sunDir: [-0.4, 1, 0.5], sunIntensity: 3.0, sun: 0xfff0d6, hemi: 1.05, envIntensity: 0.45, skyTop: 0x3a8de0, skyHorizon: 0xcfeafc, fog: 0xcde8fa, fogNear: 70, fogFar: 320 };
  const sandGeo = new THREE.PlaneGeometry(160, 120, 60, 40); sandGeo.rotateX(-Math.PI / 2);
  const sp = sandGeo.attributes.position, r = rng(17);
  for (let i = 0; i < sp.count; i++) { const z = sp.getZ(i); sp.setY(i, -Math.max(0, z - 4) * 0.08 + (r() - 0.5) * 0.12); }
  sandGeo.computeVertexNormals();
  const sand = new THREE.Mesh(sandGeo, mat(0xf0d39a, { rough: 0.95 })); sand.receiveShadow = true; g.add(sand);
  const water = makeWater(300, 70, 0x23a3c9, 0.35); water.position.set(0, -1.1, 150); g.add(water);
  const far = ground(4000, 4000, mat(0x2a9ac8, { rough: 0.3 }), 0, -1.4, 0); g.add(far);
  for (let i = 0; i < 9; i++) { const p = makePalm(i + 3, range(r, 5, 7.5)); p.position.set(-26 + i * 6.5 + range(r, -1.5, 1.5), 0, range(r, -14, -6)); g.add(p); }
  // Aloha Market hut
  const hut = new THREE.Group(); hut.position.set(9, 0, -12); g.add(hut);
  hut.add(box(7, 3, 4.5, mat(0xc9935a), 0, 1.5, 0));
  const roof = new THREE.Mesh(new THREE.ConeGeometry(5.4, 2.4, 4), mat(0xd8b46a)); roof.position.y = 4.1; roof.rotation.y = Math.PI / 4; roof.scale.z = 0.75; hut.add(roof);
  const hs = sign('ALOHA MARKET', 5, 0.9, { bg: '#ff7043', fg: '#ffffff' }); hs.position.set(0, 2.5, 2.27); hut.add(hs);
  hut.add(box(1.4, 2.0, 0.1, mat(0x4e342e), -1.5, 1.0, 2.27));
  shadowy(hut);
  const surf = rbox(0.55, 2.2, 0.08, mat(0xff5252), -6, 1.0, -3, 0.04); surf.rotation.z = 0.15; g.add(surf);
  for (let i = 0; i < 7; i++) { const c = makeCloud(i + 140, range(r, 2, 3)); c.position.set(range(r, -220, 220), range(r, 45, 75), range(r, 80, 380)); g.add(c); }
  return { group: g, env, water, update(t) { water.userData.update(t); } };
}

// ============================== NURSERY ==============================
export function makeNursery() {
  const g = new THREE.Group();
  const env = { sunDir: [0.3, 1, 0.6], sunIntensity: 1.6, sun: 0xfff6ea, hemi: 1.2, hemiSky: 0xfdfbff, hemiGround: 0xd9d2c7, envIntensity: 0.8, fog: 0xeef3f8, fogNear: 20, fogFar: 60, exposure: 1.02 };
  const plank = canvasTex(512, 512, (c, w, h) => { const r = rng(3); for (let i = 0; i < 8; i++) { const v = 196 + r() * 26; c.fillStyle = `rgb(${v},${v * 0.82},${v * 0.6})`; c.fillRect(0, (i * h) / 8, w, h / 8); c.fillStyle = 'rgba(80,50,30,0.25)'; c.fillRect(0, (i * h) / 8, w, 3); } }, { repeat: [6, 6] });
  g.add(ground(14, 14, new THREE.MeshStandardMaterial({ map: plank, roughness: 0.6 })));
  const wallM = mat(0xcfe6f7, { rough: 0.9 });
  const back = box(14, 4, 0.2, wallM, 0, 2, -3.5); back.castShadow = false; g.add(back);
  for (const s of [-1, 1]) { const w = box(0.2, 4, 14, wallM, s * 7, 2, 0); w.castShadow = false; g.add(w); }
  const win = box(2.6, 1.6, 0.05, glow(0xeaf6ff), -3.2, 2.3, -3.38); g.add(win);
  for (let i = 0; i < 7; i++) g.add(box(2.7, 0.04, 0.03, mat(0xffffff), -3.2, 1.55 + i * 0.25, -3.33));
  const banner = sign("IT'S A BOY!", 3.2, 0.6, { bg: '#ffffff', fg: '#3b7dd8', border: '#9cc9f2' }); banner.position.set(2.6, 3.0, -3.38); g.add(banner);
  const b1 = makeBassinet('EXPRESS LANE', 0x9cc9f2), b2 = makeBassinet('SELF-CHECKOUT', 0xb7e3b1);
  b1.position.set(-0.85, 0, 0); b2.position.set(0.85, 0, 0); g.add(b1, b2);
  for (const [x, c] of [[-2.6, 0x64b5f6], [-2.2, 0xffd54f], [3.4, 0x81c784]]) {
    const bl = new THREE.Mesh(new THREE.SphereGeometry(0.3, 10, 8), mat(c, { rough: 0.3 })); bl.scale.y = 1.15; bl.position.set(x, 2.6 + (x > 0 ? 0.2 : 0), -2.6); g.add(bl);
    g.add(bar(new THREE.Vector3(x, 2.25, -2.6), new THREE.Vector3(x + 0.1, 0.9, -2.4), 0.004, mat(0xffffff)));
  }
  return { group: shadowy(g), env, b1, b2 };
}
