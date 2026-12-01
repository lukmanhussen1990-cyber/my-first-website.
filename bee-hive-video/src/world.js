// Renderer, ink-line helpers, the backyard, the hive (with cutaway front) and season changes.
import * as THREE from 'three';
import { LineSegments2 } from 'three/addons/lines/LineSegments2.js';
import { LineSegmentsGeometry } from 'three/addons/lines/LineSegmentsGeometry.js';
import { LineMaterial } from 'three/addons/lines/LineMaterial.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { clamp, lerp, smooth, easeOut, easeIn, easeOutBack, prog, rng, INK, ellipse, canvasTex } from './util.js';

export const VW = 720, VH = 1280;
export const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1);
renderer.setSize(VW, VH);
renderer.outputColorSpace = THREE.SRGBColorSpace;
document.getElementById('stage').appendChild(renderer.domElement);

export const scene = new THREE.Scene();
scene.background = new THREE.Color('#bfe3f7');
export const camera = new THREE.PerspectiveCamera(50, VW / VH, 0.01, 80);
scene.add(new THREE.AmbientLight(0xffffff, 1.9));
const sun = new THREE.DirectionalLight(0xfff2dc, 1.6);
sun.position.set(-2.5, 4, 3.5);
scene.add(sun);

// ---------------------------------------------------------------- materials + ink
const gm = new THREE.DataTexture(new Uint8Array([165, 165, 165, 255, 215, 215, 215, 255, 255, 255, 255, 255]), 3, 1, THREE.RGBAFormat);
gm.minFilter = gm.magFilter = THREE.NearestFilter; gm.needsUpdate = true;
export const toon = (c, extra = {}) => new THREE.MeshToonMaterial({ color: c, gradientMap: gm, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1, ...extra });
export const basic = (o) => new THREE.MeshBasicMaterial(o);

export function inkLine(width = 2.4, opacity = 1) {
  const m = new LineMaterial({ color: 0x1b130c, linewidth: width, transparent: opacity < 1, opacity });
  m.resolution.set(VW, VH);
  return m;
}
const INK_LINE = inkLine(2.4);
export function edges(mesh, mat = INK_LINE, threshold = 25) {
  const g = new LineSegmentsGeometry().fromEdgesGeometry(new THREE.EdgesGeometry(mesh.geometry, threshold));
  const l = new LineSegments2(g, mat);
  mesh.add(l);
  return l;
}
// screen-space inverted hull: constant-width silhouette lines for round objects
const hullMat = new THREE.ShaderMaterial({
  uniforms: { uThick: { value: 2.4 }, uRes: { value: new THREE.Vector2(VW, VH) } },
  vertexShader: `uniform float uThick; uniform vec2 uRes;
    void main(){
      vec4 p = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      vec3 n = normalize(normalMatrix * normal);
      vec2 d = (projectionMatrix * vec4(n, 0.0)).xy;
      d = length(d) > 1e-5 ? normalize(d) : vec2(0.0);
      p.xy += d * uThick * 2.0 / uRes * p.w;
      gl_Position = p;
    }`,
  fragmentShader: `void main(){ gl_FragColor = vec4(0.106, 0.075, 0.047, 1.0); }`,
  side: THREE.BackSide,
});
export function hull(mesh) { const h = new THREE.Mesh(mesh.geometry, hullMat); mesh.add(h); return h; }
export function box(w, h, d, mat, x, y, z, parent = scene, ink = INK_LINE) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
  m.position.set(x, y, z); parent.add(m);
  if (ink) edges(m, ink);
  return m;
}

// ---------------------------------------------------------------- textures
const grassTex = canvasTex(512, 512, (c, w, h) => {
  const r = rng(4);
  c.fillStyle = '#8fca6c'; c.fillRect(0, 0, w, h);
  for (let i = 0; i < 26; i++) { c.fillStyle = i % 2 ? 'rgba(120,185,90,0.5)' : 'rgba(165,215,120,0.45)'; ellipse(c, r() * w, r() * h, 40 + r() * 60, 20 + r() * 30); c.fill(); }
  c.strokeStyle = 'rgba(70,130,55,0.75)'; c.lineWidth = 3; c.lineCap = 'round';
  for (let i = 0; i < 160; i++) {
    const x = r() * w, y = r() * h, s = 6 + r() * 8;
    c.beginPath(); c.moveTo(x - s * 0.6, y - s); c.lineTo(x, y); c.lineTo(x + s * 0.5, y - s * 1.1); c.stroke();
  }
}, [16, 16]);
const snowTex = canvasTex(512, 512, (c, w, h) => {
  const r = rng(8);
  c.fillStyle = '#f6f9fc'; c.fillRect(0, 0, w, h);
  for (let i = 0; i < 30; i++) { c.fillStyle = 'rgba(205,222,240,0.5)'; ellipse(c, r() * w, r() * h, 50 + r() * 70, 18 + r() * 20); c.fill(); }
  c.fillStyle = 'rgba(180,200,225,0.6)';
  for (let i = 0; i < 120; i++) { ellipse(c, r() * w, r() * h, 2 + r() * 2, 1 + r()); c.fill(); }
}, [12, 12]);
const skyTex = canvasTex(2048, 512, (c, w, h) => {
  const g = c.createLinearGradient(0, 0, 0, h); g.addColorStop(0, '#8ccbf0'); g.addColorStop(0.75, '#cdeafa'); g.addColorStop(1, '#e6f5fc');
  c.fillStyle = g; c.fillRect(0, 0, w, h);
  const r = rng(12);
  for (let i = 0; i < 9; i++) {
    const x = r() * w, y = 90 + r() * 170, s = 0.6 + r() * 0.8;
    c.fillStyle = 'rgba(255,255,255,0.95)';
    ellipse(c, x, y, 110 * s, 34 * s); c.fill(); ellipse(c, x + 55 * s, y - 22 * s, 70 * s, 40 * s); c.fill(); ellipse(c, x - 60 * s, y - 8 * s, 56 * s, 28 * s); c.fill();
  }
  for (let i = 0; i < 22; i++) { // distant tree line
    const x = i * 100 + r() * 40, rad = 70 + r() * 50;
    c.fillStyle = i % 2 ? '#7fb98a' : '#8cc493'; ellipse(c, x, h - 30, rad, rad * 0.7); c.fill();
  }
});
const woodTex = canvasTex(512, 256, (c, w, h) => {
  c.fillStyle = '#ffffff'; c.fillRect(0, 0, w, h);
  const r = rng(21);
  c.strokeStyle = 'rgba(150,95,40,0.28)'; c.lineWidth = 2.5;
  for (let i = 0; i < 14; i++) {
    const y = 10 + r() * (h - 20); c.beginPath(); c.moveTo(0, y);
    for (let x = 0; x <= w; x += 32) c.lineTo(x, y + Math.sin(x * 0.02 + i) * 3);
    c.stroke();
  }
  c.strokeStyle = 'rgba(120,70,25,0.5)'; c.lineWidth = 3; c.beginPath(); c.moveTo(0, h / 2); c.lineTo(w, h / 2); c.stroke();
});

// ---------------------------------------------------------------- backyard
const sky = new THREE.Mesh(new THREE.CylinderGeometry(14, 14, 9, 64, 1, true), basic({ map: skyTex, side: THREE.BackSide }));
skyTex.wrapS = THREE.RepeatWrapping; skyTex.repeat.set(3, 1);
sky.position.y = 4.2; scene.add(sky);
const ground = new THREE.Mesh(new THREE.CircleGeometry(14, 64), basic({ map: grassTex }));
ground.rotation.x = -Math.PI / 2; scene.add(ground);
const snowGround = new THREE.Mesh(new THREE.CircleGeometry(14, 64), basic({ map: snowTex, transparent: true, opacity: 0, depthWrite: false }));
snowGround.rotation.x = -Math.PI / 2; snowGround.position.y = 0.004; snowGround.renderOrder = 1; scene.add(snowGround);

// stepping stones toward the hive
{
  const r = rng(31), stoneMat = toon('#b9b3a7');
  for (let i = 0; i < 6; i++) {
    const s = new THREE.Mesh(new THREE.CylinderGeometry(0.15, 0.16, 0.04, 22), stoneMat);
    s.position.set(0.1 + Math.sin(i * 0.9) * 0.12, 0.02, 0.75 + i * 0.42); s.scale.set(1 + r() * 0.3, 1, 0.75 + r() * 0.2); s.rotation.y = r() * 3;
    scene.add(s); hull(s); edges(s, INK_LINE, 50);
  }
}

// back fence
const FENCE_Z = -2.3;
{
  const a = [], b = [];
  let k = 0;
  for (let x = -6; x <= 6; x += 0.17, k++) {
    const g = new THREE.BoxGeometry(0.15, 0.95, 0.03); g.translate(x, 0.475, FENCE_Z);
    (k % 2 ? a : b).push(g);
  }
  for (const [list, col] of [[a, '#dba56c'], [b, '#d39a5f']]) { const m = new THREE.Mesh(mergeGeometries(list), toon(col)); scene.add(m); edges(m); }
  box(12.2, 0.07, 0.03, toon('#b97f45'), 0, 0.25, FENCE_Z - 0.03);
  box(12.2, 0.07, 0.03, toon('#b97f45'), 0, 0.75, FENCE_Z - 0.03);
}

// tree
const foliageMats = [toon('#6cbb5f'), toon('#5aab52'), toon('#7cc76a')];
const FOLIAGE_SUMMER = ['#6cbb5f', '#5aab52', '#7cc76a'].map((c) => new THREE.Color(c));
const FOLIAGE_FALL = ['#ec9a3a', '#e0702f', '#f3b641'].map((c) => new THREE.Color(c));
const foliage = new THREE.Group();
{
  const tree = new THREE.Group(); tree.position.set(-1.75, 0, -1.25); scene.add(tree);
  const bark = toon('#8e5a2c');
  const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.13, 1.35, 14), bark); trunk.position.y = 0.675; tree.add(trunk); hull(trunk);
  for (const [rx, rz, y, len] of [[0, 0.7, 1.15, 0.55], [0, -0.8, 1.25, 0.5], [0.6, 0.2, 1.3, 0.45]]) {
    const br = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.045, len, 10), bark);
    br.position.set(Math.sin(rz) * -len * 0.4, y + 0.15, Math.sin(rx) * len * 0.4); br.rotation.set(rx, 0, rz); tree.add(br); hull(br);
  }
  tree.add(foliage);
  for (const [x, y, z, r, mi] of [[0, 1.75, 0, 0.6, 0], [-0.45, 1.45, 0.15, 0.45, 1], [0.48, 1.5, 0.05, 0.46, 2], [0.1, 1.42, 0.38, 0.42, 1], [-0.1, 2.05, -0.1, 0.42, 2]]) {
    const s = new THREE.Mesh(new THREE.SphereGeometry(r, 22, 16), foliageMats[mi]); s.position.set(x, y, z); foliage.add(s); hull(s);
  }
}

// garden shed
{
  const shed = new THREE.Group(); shed.position.set(2.7, 0, -1.55); shed.rotation.y = -0.35; scene.add(shed);
  box(1.0, 0.9, 0.8, toon('#8fc3da'), 0, 0.45, 0, shed);
  const roof = new THREE.Mesh(new THREE.CylinderGeometry(0.62, 0.62, 1.12, 3), toon('#cf5d4b'));
  roof.rotation.set(0, 0, Math.PI / 2); roof.rotation.order = 'ZYX'; roof.rotateX(Math.PI / 6); roof.position.set(0, 1.2, 0); roof.scale.set(1, 1, 0.78); shed.add(roof); edges(roof);
  box(0.32, 0.6, 0.02, toon('#5f8fa8'), -0.18, 0.3, 0.41, shed);
  box(0.24, 0.2, 0.02, toon('#dff3fb'), 0.26, 0.55, 0.41, shed);
  shed.userData.roofY = 1.2;
}

// bushes along the fence
{
  const r = rng(17), mats = [toon('#5fae55'), toon('#6dbb60')];
  for (let i = 0; i < 9; i++) {
    const x = -4.2 + i * 1.05 + r() * 0.3; if (x > 2.0 && x < 3.5) continue;
    const s = new THREE.Mesh(new THREE.SphereGeometry(0.32 + r() * 0.14, 20, 14), mats[i % 2]);
    s.position.set(x, 0.22, FENCE_Z + 0.35); s.scale.y = 0.8; scene.add(s); hull(s);
  }
}

// flowers (stems + sprite heads)
function flowerTex(petal, center) {
  return canvasTex(256, 256, (c) => {
    c.translate(128, 128); c.lineWidth = 7; c.strokeStyle = INK;
    for (let i = 0; i < 6; i++) { c.save(); c.rotate((i / 6) * Math.PI * 2); ellipse(c, 0, -62, 34, 58); c.fillStyle = petal; c.fill(); c.stroke(); c.restore(); }
    ellipse(c, 0, 0, 40, 40); c.fillStyle = center; c.fill(); c.stroke();
    c.fillStyle = 'rgba(255,255,255,0.35)'; ellipse(c, -12, -12, 14, 9); c.fill();
  });
}
const FLOWER_TEX = [flowerTex('#f590b8', '#ffd34d'), flowerTex('#ffffff', '#ffc531'), flowerTex('#b294ee', '#ffd34d'), flowerTex('#ffd34d', '#c56a28'), flowerTex('#ff9a5c', '#ffe27a')];
export const flowers = [];
{
  const r = rng(55), stems = [];
  const place = (x, z, h) => {
    const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: FLOWER_TEX[Math.floor(r() * FLOWER_TEX.length)] }));
    const size = 0.08 + r() * 0.035; s.scale.set(size, size, 1); s.position.set(x, h, z); scene.add(s);
    flowers.push({ sprite: s, pos: new THREE.Vector3(x, h, z), size });
    const g = new THREE.CylinderGeometry(0.006, 0.009, h, 6); g.translate(x, h / 2, z); stems.push(g);
  };
  for (let i = 0; i < 46; i++) place(0.75 + r() * 1.45, -0.7 + r() * 1.5, 0.22 + r() * 0.22);   // bed right of hive
  for (let i = 0; i < 26; i++) place(-3.6 + r() * 7.2, FENCE_Z + 0.65 + r() * 0.35, 0.25 + r() * 0.25); // along the fence
  for (let i = 0; i < 12; i++) place(-1.3 + r() * 0.8, 0.2 + r() * 0.9, 0.2 + r() * 0.15);       // left patch
  scene.add(new THREE.Mesh(mergeGeometries(stems), toon('#4f9a45')));
}

// ---------------------------------------------------------------- the hive
export const hive = new THREE.Group(); scene.add(hive);
const WOOD = toon('#eab36d', { map: woodTex });
const DARK = basic({ color: '#3a2412' });
box(0.12, 0.3, 0.42, toon('#a3a8ad'), -0.17, 0.15, 0, hive);           // stand blocks
box(0.12, 0.3, 0.42, toon('#a3a8ad'), 0.17, 0.15, 0, hive);
box(0.54, 0.03, 0.5, toon('#c98a4b'), 0, 0.315, 0.03, hive);            // bottom board + landing board
box(0.5, 0.24, 0.02, WOOD, 0, 0.45, -0.19, hive);                       // back wall
box(0.02, 0.24, 0.4, WOOD, -0.24, 0.45, 0, hive);                        // left wall
box(0.02, 0.24, 0.4, WOOD, 0.24, 0.45, 0, hive);                         // right wall
box(0.08, 0.02, 0.02, WOOD, -0.21, 0.34, 0.19, hive);                    // entrance reducer blocks
box(0.08, 0.02, 0.02, WOOD, 0.21, 0.34, 0.19, hive);
for (const [w, h, x, y, z, ry] of [[0.46, 0.24, 0, 0.45, -0.179, 0], [0.38, 0.24, -0.229, 0.45, 0, Math.PI / 2], [0.38, 0.24, 0.229, 0.45, 0, -Math.PI / 2]]) {
  const p = new THREE.Mesh(new THREE.PlaneGeometry(w, h), DARK); p.position.set(x, y, z); p.rotation.y = ry; hive.add(p);
}
const inFloor = new THREE.Mesh(new THREE.PlaneGeometry(0.46, 0.38), DARK); inFloor.rotation.x = -Math.PI / 2; inFloor.position.set(0, 0.331, 0); hive.add(inFloor);
const lid = box(0.56, 0.055, 0.46, toon('#f6f2ea'), 0, 0.5975, 0, hive);
box(0.565, 0.01, 0.465, toon('#c4cad0'), 0, 0.63, 0, hive);
// front panel (slides away for the cutaway view)
const frontMat = toon('#eab36d', { map: woodTex, transparent: true });
const frontInk = inkLine(2.4, 1);
const front = box(0.5, 0.22, 0.02, frontMat, 0, 0.46, 0.19, hive, frontInk);
// frames inside (the hero frame is at z = 0.15)
export const FRAME_Z = [0.15, 0.09, 0.03, -0.03, -0.09, -0.15];
const frameWood = toon('#d9a35f'), frameShadow = toon('#7a5532');   // frames further in sit in shadow
for (const z of FRAME_Z) {
  const m = z === FRAME_Z[0] ? frameWood : frameShadow;
  box(0.48, 0.016, 0.022, m, 0, 0.553, z, hive);
  box(0.014, 0.19, 0.02, m, -0.222, 0.455, z, hive);
  box(0.014, 0.19, 0.02, m, 0.222, 0.455, z, hive);
  box(0.43, 0.01, 0.016, m, 0, 0.356, z, hive);
}
export const ENTRANCE = new THREE.Vector3(0, 0.34, 0.2);
export const HIVE_TOP = new THREE.Vector3(0, 0.66, 0);

// warm glow (95°F / winter cluster)
const glowTex = canvasTex(256, 256, (c, w, h) => { const g = c.createRadialGradient(w / 2, h / 2, 6, w / 2, h / 2, w / 2); g.addColorStop(0, 'rgba(255,170,60,0.9)'); g.addColorStop(0.5, 'rgba(255,120,40,0.35)'); g.addColorStop(1, 'rgba(255,100,30,0)'); c.fillStyle = g; c.fillRect(0, 0, w, h); });
const glow = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, opacity: 0 }));
glow.position.set(0, 0.44, 0.16); glow.scale.set(0.5, 0.5, 1); scene.add(glow);

// snow caps
const snowMat = toon('#ffffff');
const caps = [
  box(0.58, 0.035, 0.48, snowMat, 0, 0.652, 0, hive),
  box(12.2, 0.03, 0.06, snowMat, 0, 0.965, FENCE_Z),
];
caps.forEach((m) => { m.scale.y = 0.001; m.visible = false; });

// soft blob shadows
const blobTex = canvasTex(256, 128, (c, w, h) => { const g = c.createRadialGradient(w / 2, h / 2, 4, w / 2, h / 2, w / 2); g.addColorStop(0, 'rgba(40,60,20,0.35)'); g.addColorStop(1, 'rgba(40,60,20,0)'); c.fillStyle = g; c.fillRect(0, 0, w, h); });
for (const [w, d, x, z] of [[0.9, 0.75, 0, 0.02], [1.6, 1.0, -1.75, -1.2], [1.6, 1.2, 2.7, -1.5]]) {
  const s = new THREE.Mesh(new THREE.PlaneGeometry(w, d), basic({ map: blobTex, transparent: true, depthWrite: false }));
  s.rotation.x = -Math.PI / 2; s.position.set(x, 0.006, z); s.renderOrder = 2; scene.add(s);
}

// ---------------------------------------------------------------- per-frame updates
export function updateWorld(t, C) {
  // the box drops in at the start
  const u = prog(t, C.put + 0.05, C.put + 0.75);
  hive.position.y = (1 - easeIn(clamp(u * 1.15))) * 1.4;
  const land = prog(t, C.put + 0.7, C.put + 1.05);
  hive.scale.set(1 + Math.sin(land * Math.PI) * 0.08, 1 - Math.sin(land * Math.PI) * 0.1, 1 + Math.sin(land * Math.PI) * 0.08);
  hive.visible = t >= C.put;

  // cutaway: front panel slides off, comes back at the end
  const open = prog(t, C.empty, C.empty + 0.9) * (1 - prog(t, C.end + 0.3, C.end + 1.2));
  front.position.z = 0.19 + easeOut(open) * 0.3;
  front.position.y = 0.46 - easeIn(open) * 0.1;
  frontMat.opacity = 1 - open; frontInk.opacity = 1 - open; frontInk.transparent = true;
  front.visible = open < 0.995;

  // seasons
  const fall = prog(t, C.fall, C.fall + 2.5), winter = prog(t, C.cold, C.cold + 3.5);
  foliageMats.forEach((m, i) => m.color.copy(FOLIAGE_SUMMER[i]).lerp(FOLIAGE_FALL[i], fall));
  const leafLoss = prog(t, C.cold, C.cold + 1.6);
  foliage.scale.setScalar(Math.max(0.001, 1 - easeIn(leafLoss)));
  foliage.visible = leafLoss < 1;
  ground.material.color.setRGB(1, lerp(1, 0.93, fall), lerp(1, 0.78, fall));
  snowGround.material.opacity = smooth(winter) * 0.93;
  sky.material.color.setRGB(lerp(1, 0.86, winter), lerp(1, 0.9, winter), lerp(1, 0.96, winter));
  scene.background.setRGB(0.75, 0.89, 0.97);
  for (const f of flowers) {
    const k = (1 - fall * 0.35) * (1 - smooth(prog(t, C.cold, C.cold + 2)));
    f.sprite.visible = k > 0.01;
    f.sprite.scale.set(f.size * k, f.size * k, 1);
  }
  caps.forEach((m) => { const k = smooth(prog(t, C.cold + 0.8, C.cold + 4)); m.visible = k > 0; m.scale.y = Math.max(0.001, k); });

  // warm glow inside the hive
  const g1 = Math.min(prog(t, C.warm, C.warm + 0.8), 1 - prog(t, C.outside + 1.2, C.fall));
  const g2 = Math.min(prog(t, C.shiver - 0.4, C.shiver + 0.6), 1 - prog(t, C.end, C.end + 1.2));
  glow.material.opacity = Math.max(g1 * 0.75, g2 * (0.65 + 0.1 * Math.sin(t * 9)));
  glow.position.set(g2 > g1 ? 0.01 : 0.0, 0.44, 0.165);
  glow.scale.setScalar(g2 > g1 ? 0.32 : 0.5);
}
