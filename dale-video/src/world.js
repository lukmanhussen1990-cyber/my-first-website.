// Builds the whole suburban set in code: lawn, house, moat, bridge, wall, props.
import * as THREE from 'three';
import * as TX from './textures.js';
import { rng } from './util.js';

// ---------- the moat path: a rounded rectangle around the house ----------
export const MOAT = { a: 8.5, b: 7.5, r: 4, hw: 1.5, depth: 1.8, N: 260 };
const PROFILE = [[-1.5, 0], [-1.28, -1.25], [-1.02, -1.8], [1.02, -1.8], [1.28, -1.25], [1.5, 0]];

/** Point on the moat centre line at param s (0..1), pushed outward by d. Starts front-centre, heads +x. */
export function rr(s, d = 0, a = MOAT.a, b = MOAT.b, r = MOAT.r) {
  const sx = a - r, sz = b - r, q = Math.PI * r / 2;
  const segs = [sx, q, 2 * sz, q, 2 * sx, q, 2 * sz, q, sx];
  const P = segs.reduce((x, y) => x + y, 0);
  let L = (((s % 1) + 1) % 1) * P;
  let i = 0;
  while (i < segs.length - 1 && L > segs[i]) { L -= segs[i]; i++; }
  let x, z, nx, nz;
  const arc = (cx, cz, a0) => { const ang = a0 - L / r; nx = Math.cos(ang); nz = Math.sin(ang); x = cx + nx * r; z = cz + nz * r; };
  switch (i) {
    case 0: x = L; z = b; nx = 0; nz = 1; break;
    case 1: arc(sx, sz, Math.PI / 2); break;
    case 2: x = a; z = sz - L; nx = 1; nz = 0; break;
    case 3: arc(sx, -sz, 0); break;
    case 4: x = sx - L; z = -b; nx = 0; nz = -1; break;
    case 5: arc(-sx, -sz, -Math.PI / 2); break;
    case 6: x = -a; z = -sz + L; nx = -1; nz = 0; break;
    case 7: arc(-sx, sz, -Math.PI); break;
    default: x = -sx + L; z = b; nx = 0; nz = 1;
  }
  return { x: x + nx * d, z: z + nz * d, nx, nz, tx: -nz, tz: nx, P };
}

/** Ground height inside the ditch at outward offset n from the centre line. */
export function ditchY(n) {
  const m = Math.abs(n);
  if (m >= 1.5) return 0;
  if (m >= 1.28) return -1.25 * (1.5 - m) / 0.22;
  if (m >= 1.02) return -1.25 - 0.55 * (1.28 - m) / 0.26;
  return -1.8;
}

function stripGeometry(profile, N, uvScale = 1, pathUV = false) {
  const segs = profile.length - 1;
  const pos = [], uv = [], idx = [];
  const samples = [];
  for (let i = 0; i <= N; i++) samples.push(rr(i / N));
  const P = samples[0].P;
  for (let j = 0; j < segs; j++) {
    let v0 = 0;
    for (let jj = 0; jj < j; jj++) v0 += Math.hypot(profile[jj + 1][0] - profile[jj][0], profile[jj + 1][1] - profile[jj][1]);
    const v1 = v0 + Math.hypot(profile[j + 1][0] - profile[j][0], profile[j + 1][1] - profile[j][1]);
    for (let i = 0; i <= N; i++) {
      const p = samples[i];
      for (let e = 0; e < 2; e++) {
        const [n, y] = profile[j + e];
        const x = p.x + p.nx * n, z = p.z + p.nz * n;
        pos.push(x, y, z);
        if (pathUV) uv.push((i / N) * P * uvScale, (e ? v1 : v0) * uvScale);
        else uv.push(x * uvScale, -z * uvScale);
      }
    }
  }
  const vi = (j, i, e) => (j * (N + 1) + i) * 2 + e;
  for (let i = 0; i < N; i++) for (let j = 0; j < segs; j++) {
    const a = vi(j, i, 0), b = vi(j, i, 1), c = vi(j, i + 1, 0), d = vi(j, i + 1, 1);
    idx.push(a, b, c, b, d, c);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  g.computeVertexNormals();
  g.userData.per = segs * 6;
  g.userData.N = N;
  return g;
}

/** Show only the part of a strip between params s0..s1 (0..1). */
export function reveal(mesh, s0, s1) {
  const { per, N } = mesh.geometry.userData;
  const i0 = Math.floor(Math.max(0, Math.min(1, s0)) * N), i1 = Math.ceil(Math.max(0, Math.min(1, s1)) * N);
  mesh.visible = i1 > i0;
  mesh.geometry.setDrawRange(i0 * per, Math.max(0, i1 - i0) * per);
}

// ---------- helpers ----------
const std = (color, extra = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.85, metalness: 0, ...extra });

function box(parent, size, mat, pos, rot = [0, 0, 0], cast = true, recv = true) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(...size), mat);
  m.position.set(...pos);
  m.rotation.set(...rot);
  m.castShadow = cast; m.receiveShadow = recv;
  parent.add(m);
  return m;
}

function add(parent, geo, mat, pos = [0, 0, 0], cast = true, recv = true) {
  const m = new THREE.Mesh(geo, mat);
  m.position.set(...pos);
  m.castShadow = cast; m.receiveShadow = recv;
  parent.add(m);
  return m;
}

function grp(parent, pos = [0, 0, 0], rotY = 0) {
  const g = new THREE.Group();
  g.position.set(...pos);
  g.rotation.y = rotY;
  parent.add(g);
  return g;
}

// ---------- house ----------
function makeHouse(parent, pos, rotY, o = {}) {
  const w = o.w || 7, d = o.d || 4.6, h = o.h || 5.2;
  const g = grp(parent, pos, rotY);
  const siding = std('#ffffff', { map: TX.sidingTexture(o.siding || '#efe2b4') });
  const trim = std('#fbfbf6', { roughness: 0.6 });
  const roofM = std('#ffffff', { map: TX.shingleTexture(o.roof || '#2d3148') });
  const glass = std('#33516f', { roughness: 0.15, metalness: 0.2 });
  const shutterM = std(o.shutter || '#23443a');
  box(g, [w + 0.12, 0.4, d + 0.12], std('#b9b3a8'), [0, 0.2, 0]);
  box(g, [w, h - 0.4, d], siding, [0, 0.4 + (h - 0.4) / 2, 0]);
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) box(g, [0.18, h - 0.4, 0.18], trim, [sx * w / 2, 0.4 + (h - 0.4) / 2, sz * d / 2]);
  box(g, [w + 0.06, 0.14, d + 0.06], trim, [0, 2.75, 0]);
  box(g, [w + 0.1, 0.16, d + 0.1], trim, [0, h, 0]);
  // gable roof
  const over = 0.45, rise = 2.1, half = d / 2 + over;
  const slope = Math.hypot(half, rise), ang = Math.atan2(rise, half);
  for (const s of [-1, 1]) {
    box(g, [w + 0.9, 0.16, slope], roofM, [0, h + rise / 2, s * half / 2], [s * ang, 0, 0]);
  }
  const tri = new THREE.Shape();
  tri.moveTo(-d / 2, 0); tri.lineTo(d / 2, 0); tri.lineTo(0, rise * (d / 2) / half); tri.closePath();
  for (const s of [-1, 1]) {
    const m = add(g, new THREE.ShapeGeometry(tri), siding, [s * (w / 2), h, 0]);
    m.rotation.y = s * Math.PI / 2;
  }
  const win = (x, y, z, ry, wide = 0.95) => {
    const wg = grp(g, [x, y, z], ry);
    box(wg, [wide, 1.25, 0.1], trim, [0, 0, 0]);
    box(wg, [wide - 0.18, 1.07, 0.12], glass, [0, 0, 0.01]);
    box(wg, [wide - 0.18, 0.06, 0.14], trim, [0, 0, 0.02]);
    box(wg, [0.06, 1.07, 0.14], trim, [0, 0, 0.02]);
    for (const s of [-1, 1]) box(wg, [0.32, 1.25, 0.06], shutterM, [s * (wide / 2 + 0.2), 0, 0.0]);
    box(wg, [wide + 0.15, 0.1, 0.2], trim, [0, -0.66, 0.05]);
  };
  const f = d / 2 + 0.04;
  for (const x of [-2.25, 2.25]) win(x, 1.6, f, 0);
  for (const x of [-2.25, 0, 2.25]) win(x, 3.95, f, 0);
  for (const x of [-2.25, 0, 2.25]) { win(x, 1.6, -f, Math.PI); win(x, 3.95, -f, Math.PI); }
  for (const s of [-1, 1]) for (const z of [-1.0, 1.0]) { win(s * (w / 2 + 0.04), 1.6, z, s * Math.PI / 2); win(s * (w / 2 + 0.04), 3.95, z, s * Math.PI / 2); }
  // door + porch
  box(g, [1.25, 2.25, 0.1], trim, [0, 1.5, f]);
  box(g, [1.0, 2.0, 0.14], std(o.door || '#1f8088'), [0, 1.4, f + 0.02]);
  add(g, new THREE.SphereGeometry(0.05, 8, 6), std('#d9b24a', { metalness: 0.6, roughness: 0.3 }), [0.35, 1.35, f + 0.12]);
  box(g, [2.8, 0.14, 1.5], roofM, [0, 2.6, f + 0.72], [0.12, 0, 0]);
  for (const s of [-1, 1]) add(g, new THREE.CylinderGeometry(0.08, 0.08, 2.2, 10), trim, [s * 1.2, 1.5, f + 1.3]);
  box(g, [2.8, 0.25, 1.6], std('#9c6a45', { map: TX.woodTexture(5, 28) }), [0, 0.42, f + 0.75]);
  box(g, [1.6, 0.2, 0.45], std('#c9c4b8'), [0, 0.18, f + 1.75]);
  // chimney
  box(g, [0.8, 2.8, 0.8], std('#8d4f3f'), [w / 2 - 1.1, h + 1.2, -0.6]);
  // bushes along the front
  if (!o.noBushes) {
    const bush = std('#2f8a2c', { flatShading: true });
    for (const x of [-3, -2.2, -1.4, 1.4, 2.2, 3]) {
      const b = add(g, new THREE.IcosahedronGeometry(0.42, 1), bush, [x, 0.38, f + 0.45]);
      b.scale.set(1, 0.85, 1);
    }
  }
  return g;
}

function tree(parent, x, z, s = 1, kind = 0, r = Math.random) {
  const g = grp(parent, [x, 0, z]);
  const trunk = std('#7a5232');
  if (kind === 0) {
    add(g, new THREE.CylinderGeometry(0.16 * s, 0.24 * s, 2.4 * s, 7), trunk, [0, 1.2 * s, 0]);
    const leaf = std(['#3c9a2e', '#46a834', '#358f2a'][Math.floor(r() * 3)], { flatShading: true });
    for (let i = 0; i < 3; i++) {
      const c = add(g, new THREE.IcosahedronGeometry((1.1 + r() * 0.5) * s, 1), leaf, [(r() - 0.5) * 1.1 * s, (2.8 + r() * 0.9) * s, (r() - 0.5) * 1.1 * s]);
      c.rotation.set(r() * 3, r() * 3, 0);
    }
  } else {
    add(g, new THREE.CylinderGeometry(0.13 * s, 0.18 * s, 1.4 * s, 6), trunk, [0, 0.7 * s, 0]);
    const leaf = std('#2c7a3a', { flatShading: true });
    for (let i = 0; i < 3; i++) add(g, new THREE.ConeGeometry((1.3 - i * 0.32) * s, 1.6 * s, 7), leaf, [0, (1.6 + i * 0.85) * s, 0]);
  }
  return g;
}

function flowerBed(parent, x, z, rad = 0.8, r = Math.random) {
  const g = grp(parent, [x, 0, z]);
  add(g, new THREE.CylinderGeometry(rad, rad, 0.12, 20), std('#6b4a2e'), [0, 0.06, 0], false, true);
  add(g, new THREE.TorusGeometry(rad, 0.06, 6, 24), std('#8a5a3a'), [0, 0.1, 0]).rotation.x = Math.PI / 2;
  const cols = ['#ff5fa2', '#ffd23f', '#5aa9ff', '#ff4d4d', '#ffffff', '#b06cff', '#ff9f43'];
  for (let i = 0; i < 26; i++) {
    const a = r() * Math.PI * 2, d = Math.sqrt(r()) * (rad - 0.12);
    add(g, new THREE.SphereGeometry(0.09 + r() * 0.04, 7, 5), std(cols[Math.floor(r() * cols.length)], { roughness: 0.5 }), [Math.cos(a) * d, 0.2 + r() * 0.06, Math.sin(a) * d], false, false);
  }
  return g;
}

function lawnChair(parent, x, z, ry) {
  const g = grp(parent, [x, 0, z], ry);
  const m = std('#f4f4f0', { roughness: 0.5 });
  box(g, [0.6, 0.06, 0.6], m, [0, 0.42, 0]);
  box(g, [0.6, 0.6, 0.06], m, [0, 0.75, -0.33], [-0.25, 0, 0]);
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) box(g, [0.05, 0.42, 0.05], m, [sx * 0.26, 0.21, sz * 0.26]);
  for (const sx of [-1, 1]) box(g, [0.05, 0.05, 0.6], m, [sx * 0.3, 0.6, 0]);
  return g;
}

// ---------- build everything ----------
export function buildWorld() {
  const scene = new THREE.Scene();
  const R = rng(1234);
  scene.background = TX.skyTexture();
  scene.fog = new THREE.Fog('#d6ebfb', 55, 140);

  const hemi = new THREE.HemisphereLight('#e3f1ff', '#6d8f4a', 1.9);
  scene.add(hemi);
  const sun = new THREE.DirectionalLight('#fff3dc', 2.7);
  sun.position.set(16, 30, 12);
  sun.castShadow = true;
  sun.shadow.mapSize.set(4096, 4096);
  const sc = sun.shadow.camera;
  sc.left = -26; sc.right = 26; sc.top = 26; sc.bottom = -26; sc.near = 1; sc.far = 90;
  sun.shadow.bias = -0.0004;
  sun.shadow.normalBias = 0.03;
  scene.add(sun);
  scene.add(sun.target);

  // --- ground ---
  const grassTex = TX.grassTexture();
  grassTex.repeat.set(0.28, 0.28);
  const grass = std('#ffffff', { map: grassTex, roughness: 0.95 });
  const N = MOAT.N;
  const outer = new THREE.Shape();
  outer.moveTo(-120, -120); outer.lineTo(120, -120); outer.lineTo(120, 120); outer.lineTo(-120, 120); outer.closePath();
  const hole = new THREE.Path();
  const island = new THREE.Shape();
  for (let i = 0; i < N; i++) {
    const po = rr(i / N, MOAT.hw), pi = rr(i / N, -MOAT.hw);
    i ? hole.lineTo(po.x, -po.z) : hole.moveTo(po.x, -po.z);
    i ? island.lineTo(pi.x, -pi.z) : island.moveTo(pi.x, -pi.z);
  }
  outer.holes.push(hole);
  for (const sh of [outer, island]) {
    const m = add(scene, new THREE.ShapeGeometry(sh), grass, [0, 0, 0], false, true);
    m.rotation.x = -Math.PI / 2;
  }

  // --- moat pieces ---
  const dirtTex = TX.dirtTexture(); dirtTex.repeat.set(0.35, 0.35);
  const dirtMat = std('#ffffff', { map: dirtTex, roughness: 1 });
  const ditch = add(scene, stripGeometry(PROFILE, N, 1), dirtMat, [0, 0, 0], false, true);
  const concTex = TX.concreteTexture(); concTex.repeat.set(0.5, 0.5);
  const concMat = std('#ffffff', { map: concTex, roughness: 0.9, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
  const concrete = add(scene, stripGeometry(PROFILE, N, 1), concMat, [0, 0, 0], false, true);
  const rimMat = std('#e2e0da', { map: concTex, roughness: 0.8 });
  const rimIn = add(scene, stripGeometry([[-1.95, 0.03], [-1.5, 0.03]], N, 1), rimMat, [0, 0, 0], false, true);
  const rimOut = add(scene, stripGeometry([[1.5, 0.03], [1.95, 0.03]], N, 1), rimMat, [0, 0, 0], false, true);
  const coverMat = std('#ffffff', { map: grassTex, roughness: 0.95, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1 });
  const cover = add(scene, stripGeometry([[-1.52, 0.004], [1.52, 0.004]], N, 1), coverMat, [0, 0, 0], false, true);
  const waterTex = TX.waterTexture(); waterTex.repeat.set(0.16, 0.16);
  const acidTex = TX.acidTexture(); acidTex.repeat.set(0.16, 0.16);
  const waterMat = std('#ffffff', { map: waterTex, roughness: 0.15, metalness: 0.05, transparent: true, opacity: 0.9 });
  const acidMat = std('#ffffff', { map: acidTex, roughness: 0.3, emissive: '#1f7a10', emissiveIntensity: 0.25, transparent: true, opacity: 0 });
  const water = add(scene, stripGeometry([[-1.5, 0], [1.5, 0]], N, 1), waterMat, [0, -2, 0], false, true);
  const acid = add(scene, stripGeometry([[-1.5, 0.004], [1.5, 0.004]], N, 1), acidMat, [0, -2, 0], false, true);
  acid.renderOrder = 2;

  // --- island details ---
  const house = makeHouse(scene, [0, 0, -1.9], 0);
  const pathM = std('#d9d6cf', { roughness: 0.9 });
  for (let z = 1.9; z < 5.6; z += 0.75) box(scene, [1.25, 0.06, 0.6], pathM, [0, 0.03, z], [0, 0, 0], false, true);
  for (let z = 10.3; z < 13.6; z += 0.75) box(scene, [1.25, 0.06, 0.6], pathM, [0, 0.03, z], [0, 0, 0], false, true);
  flowerBed(scene, -4.6, 2.6, 0.75, R);
  flowerBed(scene, 4.8, -4.4, 0.7, R);
  flowerBed(scene, -5.0, -4.6, 0.6, R);
  const chair = lawnChair(scene, 4.2, 3.4, -0.5);
  const table = grp(scene, [5.1, 0, 2.5]);
  add(table, new THREE.CylinderGeometry(0.42, 0.42, 0.05, 16), std('#f4f4f0'), [0, 0.7, 0]);
  add(table, new THREE.CylinderGeometry(0.04, 0.04, 0.7, 8), std('#f4f4f0'), [0, 0.35, 0]);
  lawnChair(scene, 5.8, 3.3, 0.6);
  // little grill on the island
  const grill = grp(scene, [-3.6, 0, 4.0]);
  add(grill, new THREE.SphereGeometry(0.32, 14, 8, 0, Math.PI * 2, Math.PI / 2, Math.PI / 2), std('#222', { roughness: 0.4, metalness: 0.4 }), [0, 0.85, 0]);
  for (const a of [0, 2.1, 4.2]) { const l = add(grill, new THREE.CylinderGeometry(0.025, 0.025, 0.9, 6), std('#333'), [Math.cos(a) * 0.18, 0.42, Math.sin(a) * 0.18]); l.rotation.set(Math.sin(a) * 0.2, 0, -Math.cos(a) * 0.2); }

  // --- neighbourhood ---
  const road = add(scene, new THREE.PlaneGeometry(240, 6.5), std('#ffffff', { map: (() => { const t = TX.asphaltTexture(); t.repeat.set(40, 1); return t; })(), roughness: 0.95 }), [0, 0.02, 18.6], false, true);
  road.rotation.x = -Math.PI / 2;
  for (let x = -60; x < 60; x += 3) box(scene, [1.5, 0.02, 0.16], std('#f2c94c'), [x, 0.035, 18.6], [0, 0, 0], false, false);
  box(scene, [240, 0.1, 1.9], std('#cfccc4'), [0, 0.05, 14.6], [0, 0, 0], false, true);
  box(scene, [240, 0.18, 0.2], std('#bdb9b0'), [0, 0.09, 15.35], [0, 0, 0], false, true);
  // mailbox
  const mb = grp(scene, [-2.4, 0, 13.2]);
  add(mb, new THREE.CylinderGeometry(0.05, 0.05, 1.1, 6), std('#eee'), [0, 0.55, 0]);
  box(mb, [0.3, 0.3, 0.55], std('#262a33', { metalness: 0.3, roughness: 0.4 }), [0, 1.2, 0]);
  box(mb, [0.05, 0.22, 0.08], std('#d43a2f'), [0.17, 1.35, 0.1]);

  makeHouse(scene, [-17, 0, -6], Math.PI / 2, { siding: '#9fbfdc', roof: '#3a3a44', door: '#7a2f2f', noBushes: true });
  makeHouse(scene, [17, 0, -5], -Math.PI / 2, { siding: '#a9c6a4', roof: '#383b48', door: '#2f4f7a', noBushes: true });
  makeHouse(scene, [-9, 0, -20], 0, { siding: '#e7b9a5', roof: '#3d3f52', noBushes: true });
  makeHouse(scene, [10, 0, -21], 0, { siding: '#cfd8e3', roof: '#2e3140', noBushes: true });
  makeHouse(scene, [-14, 0, 27], Math.PI, { siding: '#f0d9a0', noBushes: true });
  makeHouse(scene, [9, 0, 27], Math.PI, { siding: '#b9d7e6', noBushes: true });

  // white picket fences along the side lots
  const picket = std('#f7f7f2');
  for (const x of [-12.5, 12.5]) for (let z = -14; z < 13; z += 0.42) box(scene, [0.09, 0.9, 0.12], picket, [x, 0.45, z], [0, 0, 0], true, false);
  for (const x of [-12.5, 12.5]) for (const y of [0.3, 0.7]) box(scene, [0.05, 0.08, 27], picket, [x, y, -0.5]);

  const treeSpots = [
    [-11, -11, 1.1, 0], [-7, -13, 1.2, 1], [-2, -14, 1.3, 0], [4, -13.5, 1.0, 1], [9, -12, 1.25, 0], [12, -9, 1.1, 1],
    [14.5, 2, 1.2, 0], [-14.5, 3, 1.1, 0], [-15, -12, 1.2, 1], [15, -13, 1.3, 0], [-11.5, 9.5, 0.9, 1], [11.5, 9.8, 1.0, 0],
    [-20, 10, 1.3, 0], [21, 9, 1.4, 1], [-24, -16, 1.4, 0], [24, -15, 1.3, 0], [0, -26, 1.5, 0], [-30, 2, 1.5, 1], [30, 0, 1.5, 0],
    [-6, 24, 1.3, 0], [3, 23.5, 1.2, 1], [18, 24, 1.3, 0],
  ];
  for (const [x, z, s, k] of treeSpots) tree(scene, x, z, s, k, R);

  // --- bridge (hinged at the island side so it can become a drawbridge) ---
  const hinge = grp(scene, [0, 0.06, 5.72]);
  const wood = std('#ffffff', { map: TX.woodTexture(7, 32), roughness: 0.8 });
  const darkWood = std('#ffffff', { map: TX.woodTexture(8, 26), roughness: 0.85, color: '#c9a27c' });
  const planks = [];
  const BL = 4.35, NP = 14;
  for (let i = 0; i < NP; i++) {
    const p = box(hinge, [2.3, 0.12, BL / NP - 0.04], wood, [0, 0.08, (i + 0.5) * (BL / NP)]);
    planks.push(p);
  }
  const beams = [box(hinge, [0.16, 0.18, BL], darkWood, [-0.85, -0.06, BL / 2]), box(hinge, [0.16, 0.18, BL], darkWood, [0.85, -0.06, BL / 2])];
  const rails = new THREE.Group();
  hinge.add(rails);
  for (const sx of [-1.08, 1.08]) {
    for (const z of [0.25, 1.5, 2.8, 4.1]) box(rails, [0.12, 0.95, 0.12], darkWood, [sx, 0.55, z]);
    box(rails, [0.1, 0.1, 4.0], darkWood, [sx, 1.0, 2.17]);
    box(rails, [0.07, 0.07, 4.0], darkWood, [sx, 0.6, 2.17]);
  }
  const lampM = std('#ffe9a8', { emissive: '#ffd37a', emissiveIntensity: 0.8 });
  for (const sx of [-1.08, 1.08]) {
    box(rails, [0.16, 0.22, 0.16], lampM, [sx, 1.16, 4.1]);
    box(rails, [0.22, 0.05, 0.22], std('#222'), [sx, 1.29, 4.1]);
  }
  // drawbridge hardware
  const dbParts = new THREE.Group();
  scene.add(dbParts);
  const postM = std('#ffffff', { map: TX.woodTexture(9, 30), color: '#b98d62' });
  const posts = [];
  for (const sx of [-1.45, 1.45]) posts.push(box(dbParts, [0.32, 5.2, 0.32], postM, [sx, 2.6, 5.45]));
  const cross = box(dbParts, [3.3, 0.3, 0.34], postM, [0, 5.1, 5.45]);
  const pin = add(dbParts, new THREE.CylinderGeometry(0.13, 0.13, 2.7, 12), std('#3a3a3e', { metalness: 0.6, roughness: 0.4 }), [0, 0.12, 5.72]);
  pin.rotation.z = Math.PI / 2;
  const ropeM = std('#c9a66b', { roughness: 0.9 });
  const ropes = [0, 1].map(() => add(scene, new THREE.CylinderGeometry(0.035, 0.035, 1, 6), ropeM));
  const crank = add(dbParts, new THREE.CylinderGeometry(0.28, 0.28, 0.18, 14), std('#5a3c22'), [-1.85, 1.1, 5.2]);
  crank.rotation.z = Math.PI / 2;

  // --- stone wall around the inside of the moat ---
  const stoneTex = TX.stoneTexture(5, 1);
  const stoneFace = std('#ffffff', { map: stoneTex, roughness: 0.95 });
  const capM = std('#7d7f86', { roughness: 0.9 });
  const WN = -1.97, WT = 0.72, WH = 3.1;
  const wallSegs = [];
  const SEGS = 58;
  for (let i = 0; i < SEGS; i++) {
    const s = (i + 0.5) / SEGS;
    const p = rr(s, WN);
    if (p.z > 0 && Math.abs(p.x) < 1.75) continue; // gate gap for the drawbridge
    const p0 = rr(i / SEGS, WN), p1 = rr((i + 1) / SEGS, WN);
    const segLen = Math.hypot(p1.x - p0.x, p1.z - p0.z);
    const m = new THREE.Mesh(new THREE.BoxGeometry(segLen + 0.1, WH, WT), [stoneFace, stoneFace, capM, capM, stoneFace, stoneFace]);
    m.castShadow = true; m.receiveShadow = true;
    m.position.set(p.x, -WH, p.z);
    m.rotation.y = Math.atan2(-p.tz, p.tx);
    m.userData = { s, base: [p.x, p.z] };
    scene.add(m);
    wallSegs.push(m);
  }
  // spikes on top
  const spikeGeo = new THREE.ConeGeometry(0.085, 0.6, 6);
  spikeGeo.translate(0, 0.3, 0);
  const spikeM = std('#25272c', { metalness: 0.7, roughness: 0.35 });
  const spikeData = [];
  const SPK = 120;
  for (let i = 0; i < SPK; i++) {
    const s = (i + 0.5) / SPK;
    const p = rr(s, WN);
    if (p.z > 0 && Math.abs(p.x) < 1.75) continue;
    spikeData.push({ s, x: p.x, z: p.z, tx: p.tx, tz: p.tz });
  }
  const spikes = new THREE.InstancedMesh(spikeGeo, spikeM, spikeData.length * 2);
  spikes.castShadow = true;
  spikes.userData.data = spikeData;
  scene.add(spikes);

  // --- rowboat ---
  const boat = new THREE.Group();
  scene.add(boat);
  const hullM = std('#ffffff', { map: TX.woodTexture(10, 30), color: '#d59a5c', side: THREE.DoubleSide });
  const hull = add(boat, new THREE.SphereGeometry(1, 20, 10, 0, Math.PI * 2, Math.PI / 2, Math.PI / 2), hullM, [0, 0, 0]);
  hull.scale.set(0.62, 0.42, 1.3);
  const rim = add(boat, new THREE.TorusGeometry(1, 0.05, 6, 30), std('#8a5a32'), [0, 0, 0]);
  rim.scale.set(0.62, 1.3, 1);
  rim.rotation.x = Math.PI / 2;
  box(boat, [1.0, 0.06, 0.28], darkWood, [0, -0.12, 0.45]);
  box(boat, [1.08, 0.06, 0.28], darkWood, [0, -0.12, -0.35]);
  const oars = [];
  for (const s of [-1, 1]) {
    const og = grp(boat, [s * 0.6, 0.05, 0.05]);
    const shaft = add(og, new THREE.CylinderGeometry(0.03, 0.03, 2.0, 6), darkWood, [s * 0.55, 0, 0]);
    shaft.rotation.z = Math.PI / 2;
    box(og, [0.45, 0.03, 0.18], darkWood, [s * 1.45, 0, 0]);
    oars.push(og);
  }

  // --- acid bubbles ---
  const bubbleGeo = new THREE.SphereGeometry(0.1, 8, 6);
  const bubbles = new THREE.InstancedMesh(bubbleGeo, std('#b8ff8a', { emissive: '#4ccf2a', emissiveIntensity: 0.35, roughness: 0.2 }), 60);
  bubbles.userData.data = Array.from({ length: 60 }, () => ({ s: R(), n: (R() - 0.5) * 2.4, ph: R(), per: 0.8 + R() * 0.9, sz: 0.6 + R() * 0.8 }));
  scene.add(bubbles);

  // --- splashes + dirt chunks ---
  const dropGeo = new THREE.SphereGeometry(0.07, 6, 4);
  const splashBlue = new THREE.InstancedMesh(dropGeo, std('#bfe6ff', { roughness: 0.2 }), 50);
  const splashGreen = new THREE.InstancedMesh(dropGeo, std('#a6ff6e', { emissive: '#3fbf20', emissiveIntensity: 0.3 }), 50);
  for (const sp of [splashBlue, splashGreen]) { sp.userData.data = Array.from({ length: 50 }, () => ({ a: R() * Math.PI * 2, v: 1.5 + R() * 2.5, up: 3 + R() * 4, s: 0.6 + R() })); scene.add(sp); }
  const dirtChunks = new THREE.InstancedMesh(new THREE.DodecahedronGeometry(0.12), std('#7a5636'), 40);
  dirtChunks.castShadow = true;
  dirtChunks.userData.data = Array.from({ length: 40 }, () => ({ ph: R(), side: R() < 0.5 ? -1 : 1, v: 1 + R() * 1.5, up: 3 + R() * 2.5, sz: 0.6 + R() * 0.9 }));
  scene.add(dirtChunks);
  const ringM = new THREE.MeshBasicMaterial({ color: '#ffffff', transparent: true, opacity: 0.8 });
  const ring = add(scene, new THREE.TorusGeometry(1, 0.06, 6, 30), ringM, [0, 0, 0], false, false);
  ring.rotation.x = Math.PI / 2;

  // --- pizza box ---
  const pizzaTop = std('#ffffff', { map: TX.pizzaBoxTexture() });
  const pizzaSide = std('#e2c896');
  const pizza = new THREE.Mesh(new THREE.BoxGeometry(0.52, 0.07, 0.52), [pizzaSide, pizzaSide, pizzaTop, pizzaSide, pizzaSide, pizzaSide]);
  pizza.castShadow = true;
  scene.add(pizza);

  return {
    scene, sun, hemi,
    moat: { ditch, concrete, rimIn, rimOut, cover, water, acid, dirtMat, waterTex, acidTex, waterMat, acidMat },
    house, chair, hinge, planks, beams, rails, dbParts, posts, cross, pin, ropes, crank,
    wallSegs, spikes, boat, oars, bubbles, splashBlue, splashGreen, dirtChunks, ring, ringM, pizza,
  };
}
