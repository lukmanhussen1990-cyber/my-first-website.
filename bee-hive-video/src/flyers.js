// Bees flying in 3D (one GPU point-sprite system), plus falling leaves and snow.
import * as THREE from 'three';
import { clamp, lerp, smooth, easeOut, easeIn, prog, win, rng, INK, drawBee, ellipse, canvasTex } from './util.js';
import { scene, camera, VW, VH, ENTRANCE, flowers } from './world.js';

// atlas frames: 0 worker resting, 1 worker flying, 2 queen resting, 3 queen flying, 4 trail dot
const FR = 5;
const atlas = (() => {
  const c = document.createElement('canvas'); c.width = 128 * FR; c.height = 128; const x = c.getContext('2d');
  drawBee(x, 64, 64, 0, 100, 0, { spread: 0.45 });
  drawBee(x, 192, 64, 0, 100, 0, { spread: 0.95 });
  drawBee(x, 320, 64, 0, 106, 0, { queen: true, spread: 0.4 });
  drawBee(x, 448, 64, 0, 106, 0, { queen: true, spread: 0.95 });
  ellipse(x, 576, 64, 26, 26); x.fillStyle = '#fff6c9'; x.fill(); x.lineWidth = 8; x.strokeStyle = INK; x.stroke();
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
})();

const N = 1000;
const geo = new THREE.BufferGeometry();
const A = {
  position: new Float32Array(N * 3), aSize: new Float32Array(N), aAngle: new Float32Array(N),
  aPhase: new Float32Array(N), aAlpha: new Float32Array(N), aKind: new Float32Array(N), aFlap: new Float32Array(N),
};
for (const [k, arr] of Object.entries(A)) geo.setAttribute(k, new THREE.BufferAttribute(arr, k === 'position' ? 3 : 1));
const mat = new THREE.ShaderMaterial({
  uniforms: { uTex: { value: atlas }, uTime: { value: 0 }, uScale: { value: VH / (2 * Math.tan(THREE.MathUtils.degToRad(25))) } },
  vertexShader: `
    attribute float aSize; attribute float aAngle; attribute float aPhase; attribute float aAlpha; attribute float aKind; attribute float aFlap;
    uniform float uScale; varying float vAngle; varying float vPhase; varying float vAlpha; varying float vKind; varying float vFlap;
    void main(){
      vec4 mv = modelViewMatrix * vec4(position, 1.0);
      gl_Position = projectionMatrix * mv;
      gl_PointSize = aAlpha > 0.001 ? aSize * uScale / -mv.z : 0.0;
      vAngle = aAngle; vPhase = aPhase; vAlpha = aAlpha; vKind = aKind; vFlap = aFlap;
    }`,
  fragmentShader: `
    uniform sampler2D uTex; uniform float uTime;
    varying float vAngle; varying float vPhase; varying float vAlpha; varying float vKind; varying float vFlap;
    void main(){
      vec2 p = gl_PointCoord - 0.5; p.y = -p.y;
      float c = cos(vAngle), s = sin(vAngle);
      vec2 q = vec2(c * p.x + s * p.y, -s * p.x + c * p.y) + 0.5;
      if (q.x < 0.0 || q.x > 1.0 || q.y < 0.0 || q.y > 1.0) discard;
      float frame = vKind + (vFlap > 0.5 ? mod(floor(uTime * 30.0 + vPhase), 2.0) : 0.0);
      vec4 col = texture2D(uTex, vec2((q.x + frame) / ${FR}.0, q.y));
      if (col.a < 0.05) discard;
      gl_FragColor = vec4(col.rgb, col.a * vAlpha);
      #include <colorspace_fragment>
    }`,
  transparent: true, depthWrite: false,
});
const points = new THREE.Points(geo, mat); points.frustumCulled = false; points.renderOrder = 10; scene.add(points);

// snow + leaves
const roundTex = canvasTex(64, 64, (c) => { const g = c.createRadialGradient(32, 32, 2, 32, 32, 30); g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.6, 'rgba(255,255,255,0.95)'); g.addColorStop(1, 'rgba(220,235,255,0)'); c.fillStyle = g; c.fillRect(0, 0, 64, 64); });
const leafTex = canvasTex(64, 64, (c) => { c.translate(32, 32); c.rotate(0.6); ellipse(c, 0, 0, 24, 13); c.fillStyle = '#ec8a2f'; c.fill(); c.lineWidth = 4; c.strokeStyle = INK; c.stroke(); c.beginPath(); c.moveTo(-22, 0); c.lineTo(22, 0); c.lineWidth = 2.5; c.stroke(); });
function particleSystem(n, tex, size) {
  const g = new THREE.BufferGeometry(); const p = new Float32Array(n * 3); g.setAttribute('position', new THREE.BufferAttribute(p, 3));
  const m = new THREE.PointsMaterial({ map: tex, size, sizeAttenuation: true, transparent: true, depthWrite: false, opacity: 0 });
  const pts = new THREE.Points(g, m); pts.frustumCulled = false; pts.renderOrder = 11; scene.add(pts);
  return { p, g, m };
}
const snow = particleSystem(900, roundTex, 0.035);
const leaves = particleSystem(70, leafTex, 0.07);

export function initFlyers(C) {
  const r = rng(808);
  const v = new THREE.Vector3(), w = new THREE.Vector3();
  const set = (i, p, o) => {
    A.position[i * 3] = p.x; A.position[i * 3 + 1] = p.y; A.position[i * 3 + 2] = p.z;
    A.aSize[i] = o.size ?? 0.023; A.aAlpha[i] = o.alpha ?? 1; A.aKind[i] = o.kind ?? 0; A.aFlap[i] = o.flap ?? 1; A.aPhase[i] = o.phase ?? 0;
    A.aAngle[i] = o.angle ?? 0;
  };
  const hide = (i) => { A.aAlpha[i] = 0; };
  const screenAngle = (p0, p1, fallback = 0) => {
    v.copy(p0).project(camera); w.copy(p1).project(camera);
    const dx = (w.x - v.x) * VW, dy = (w.y - v.y) * VH;
    return Math.hypot(dx, dy) < 0.05 ? fallback : Math.atan2(dy, dx);
  };
  const bez = (a, b, c, d, u) => {
    const k = 1 - u;
    return new THREE.Vector3(
      k * k * k * a.x + 3 * k * k * u * b.x + 3 * k * u * u * c.x + u * u * u * d.x,
      k * k * k * a.y + 3 * k * k * u * b.y + 3 * k * u * u * c.y + u * u * u * d.y,
      k * k * k * a.z + 3 * k * k * u * b.z + 3 * k * u * u * c.z + u * u * u * d.z);
  };

  // ---------------- swarm (0..649)
  const SW = 650;
  const swarm = [];
  for (let i = 0; i < SW; i++) {
    const land = r() < 0.34;
    const onBoard = r() < 0.45;
    swarm.push({
      rad: 0.1 + 0.5 * Math.sqrt(r()), th: r() * Math.PI * 2, om: (1.6 + r() * 1.8) * (r() < 0.5 ? -1 : 1),
      yo: (r() - 0.5) * 0.5, ph: r() * 10, land,
      landPos: onBoard ? new THREE.Vector3((r() - 0.5) * 0.46, 0.334, 0.205 + r() * 0.065) : new THREE.Vector3((r() - 0.5) * 0.42, 0.355 + Math.pow(r(), 1.8) * 0.18, 0.203),
      tl: C.movesIn + 0.4 + r() * 1.4, tin: C.follow + 0.5 + (i / SW) * 2.3 + r() * 0.25, ex: (r() - 0.5) * 0.28, la: r() * Math.PI * 2,
    });
  }
  const P = [new THREE.Vector3(-4.5, 2.7, -1.6), new THREE.Vector3(-2.3, 2.5, 1.3), new THREE.Vector3(-0.5, 1.45, 1.05), new THREE.Vector3(0, 0.95, 0.65)];
  const DOWN = new THREE.Vector3(0, 0.5, 0.45);
  function swarmCenter(t) {
    const u1 = smooth(prog(t, C.swarm, C.movesIn - 0.2));
    const c = bez(P[0], P[1], P[2], P[3], u1);
    c.x += Math.sin(t * 0.9) * 0.05; c.y += Math.sin(t * 1.3) * 0.04;
    return c.lerp(DOWN, smooth(prog(t, C.movesIn, C.movesIn + 1.7)));
  }
  const swarmScale = (t) => lerp(1.25, 1, prog(t, C.swarm, C.movesIn)) * lerp(1, 0.42, smooth(prog(t, C.movesIn, C.movesIn + 1.7)));
  function swarmBee(b, t) {
    const c = swarmCenter(t), s = swarmScale(t), a = b.th + b.om * t;
    const p = new THREE.Vector3(c.x + Math.cos(a) * b.rad * s, c.y + b.yo * s + Math.sin(b.om * 0.7 * t + b.ph) * 0.06, c.z + Math.sin(a) * b.rad * s * 0.7);
    let flying = true;
    if (b.land) {
      const k = smooth(prog(t, b.tl, b.tl + 0.5));
      if (k > 0) { const lp = b.landPos.clone(); lp.x += Math.sin(t * 0.7 + b.ph) * 0.008; p.lerp(lp, k); flying = k < 0.9; }
    }
    return { p, flying };
  }
  const inFlashback = (t) => t >= C.scouts - 0.05 && t < C.follow;

  // ---------------- foragers
  const bed = flowers.slice(0, 46);
  const FO = 200, foragers = [];
  for (let i = 0; i < FO; i++) {
    const f = r() < 0.8 ? bed[Math.floor(r() * bed.length)] : flowers[Math.floor(r() * flowers.length)];
    foragers.push({
      f, P: 5.5 + r() * 3, start: i < 60 ? C.foragers + (i / 60) * 1.6 : C.summer + ((i - 60) / 140) * 2.2,
      ex: (r() - 0.5) * 0.26, side: (r() - 0.5) * 0.8, ph: r() * 10,
    });
  }
  function foragerPos(b, t) {
    const lt = t - b.start; if (lt < 0) return null;
    const u = (lt % b.P) / b.P;
    const ent = new THREE.Vector3(ENTRANCE.x + b.ex, ENTRANCE.y + 0.01, ENTRANCE.z + 0.02);
    const fl = b.f.pos.clone(); fl.y += 0.035;
    let p, edge = 1;
    if (u < 0.42) { const k = smooth(u / 0.42); const m1 = ent.clone().lerp(fl, 0.33); m1.y += 0.45; m1.x += b.side * 0.3; const m2 = ent.clone().lerp(fl, 0.66); m2.y += 0.35; p = bez(ent, m1, m2, fl, k); edge = clamp(u / 0.04); }
    else if (u < 0.58) { p = fl.clone(); p.x += Math.sin(t * 7 + b.ph) * 0.006; p.y += Math.abs(Math.sin(t * 5 + b.ph)) * 0.01; }
    else { const k = smooth((u - 0.58) / 0.42); const m1 = fl.clone().lerp(ent, 0.33); m1.y += 0.3; m1.x -= b.side * 0.25; const m2 = fl.clone().lerp(ent, 0.66); m2.y += 0.32; p = bez(fl, m1, m2, ent, k); edge = clamp((1 - u) / 0.04); }
    return { p, edge };
  }

  // ---------------- hero forager: hops flower to flower, then flies home
  const heroFlowers = [...bed].sort((a, b) => a.pos.x - b.pos.x).filter((_, i) => i % 6 === 2).slice(0, 7);
  const HOP = 0.62, hT0 = C.trip - 0.25;
  const hopEnd = hT0 + heroFlowers.length * HOP;
  function heroBee(t) {
    if (t < hT0 - 1.2 || t > C.inside + 0.1) return null;
    const start = new THREE.Vector3(0.5, 0.75, 0.5);
    if (t < hT0) { const k = smooth(prog(t, hT0 - 1.2, hT0)); const f0 = heroFlowers[0].pos.clone(); f0.y += 0.035; return { p: start.clone().lerp(f0, k), flying: true, count: 0 }; }
    if (t < hopEnd) {
      const k = Math.floor((t - hT0) / HOP), lt = (t - hT0) - k * HOP;
      const a = heroFlowers[k].pos.clone(), b = heroFlowers[Math.min(k + 1, heroFlowers.length - 1)].pos.clone(); a.y += 0.035; b.y += 0.035;
      const fly = clamp((lt - 0.2) / 0.42);
      const p = a.clone().lerp(b, smooth(fly)); p.y += Math.sin(fly * Math.PI) * 0.12;
      return { p, flying: fly > 0 && fly < 1, count: k + 1 };
    }
    const k = smooth(prog(t, hopEnd, C.inside - 0.1));
    const a = heroFlowers[heroFlowers.length - 1].pos.clone(); a.y += 0.035;
    const m1 = a.clone(); m1.y += 0.5; const m2 = ENTRANCE.clone(); m2.y += 0.35; m2.z += 0.3;
    return { p: bez(a, m1, m2, ENTRANCE.clone().add(new THREE.Vector3(0, 0.01, 0.02)), k), flying: true, count: 7, edge: clamp((1 - k) / 0.05) };
  }
  const heroCount = (t) => {
    const h = heroBee(t); const base = h ? h.count : 0;
    return Math.round(lerp(Math.min(base, 4), 100, smooth(prog(t, C.hundred - 0.15, C.hundred + 0.8))));
  };

  // ---------------- per-frame update
  function update(t) {
    mat.uniforms.uTime.value = t;
    let i = 0;
    // swarm
    for (const b of swarm) {
      const idx = i++;
      if (t < C.swarm || inFlashback(t) || t > b.tin + 0.55) { hide(idx); continue; }
      let { p, flying } = swarmBee(b, t);
      let alpha = prog(t, C.swarm, C.swarm + 0.3);
      const k = prog(t, b.tin, b.tin + 0.55);
      if (k > 0) { p.lerp(new THREE.Vector3(b.ex, 0.338, 0.2), easeIn(k)); alpha *= 1 - prog(k, 0.85, 1); flying = true; }
      const p2 = k > 0 ? p.clone().lerp(new THREE.Vector3(b.ex, 0.338, 0.2), 0.1) : swarmBee(b, t + 0.03).p;
      set(idx, p, { alpha, flap: flying ? 1 : 0, phase: b.ph * 3, angle: flying ? screenAngle(p, p2) : b.la });
    }
    // scouts (flashback only)
    for (let s = 0; s < 3; s++) {
      const idx = i++;
      if (!inFlashback(t)) { hide(idx); continue; }
      if (s < 2) {
        const a = t * (s ? 1.7 : -2.2) + s * 2, rad = s ? 0.2 : 0.28;
        const f = (tt) => new THREE.Vector3(Math.cos(tt * (s ? 1.7 : -2.2) + s * 2) * rad, 0.47 + Math.sin(tt * 2.5 + s) * 0.06, 0.4 + Math.sin(tt * (s ? 1.7 : -2.2) + s * 2) * rad * 0.5);
        set(idx, f(t), { angle: screenAngle(f(t), f(t + 0.03)), phase: s * 7 });
      } else {
        const p = new THREE.Vector3(-0.1 + Math.sin(t * 0.6) * 0.08, 0.334, 0.235);
        set(idx, p, { flap: 0, angle: Math.cos(t * 0.6) > 0 ? 0.2 : Math.PI - 0.2 });
      }
    }
    // queen walking in
    {
      const idx = i++;
      const vis = t >= C.follow && t < C.queenIn + 0.6 && !inFlashback(t);
      if (!vis) hide(idx);
      else {
        const k = smooth(prog(t, C.follow + 0.3, C.queenIn + 0.4));
        const p = new THREE.Vector3(lerp(0.13, 0.0, k), 0.336, lerp(0.262, 0.204, k));
        set(idx, p, { kind: 2, flap: 0, size: 0.03, alpha: 1 - prog(t, C.queenIn + 0.35, C.queenIn + 0.6), angle: screenAngle(new THREE.Vector3(0.13, 0.336, 0.262), new THREE.Vector3(0, 0.336, 0.204)) });
      }
    }
    // foragers
    const outEnd = (t2) => 1 - prog(t2, C.cold + 0.3, C.cold + 1.6);
    for (const b of foragers) {
      const idx = i++;
      const fp = t < C.cold + 1.6 ? foragerPos(b, t) : null;
      if (!fp) { hide(idx); continue; }
      const p2 = foragerPos(b, t + 0.03);
      set(idx, fp.p, { alpha: fp.edge * outEnd(t) * prog(t, b.start, b.start + 0.2), angle: screenAngle(fp.p, p2 ? p2.p : fp.p), phase: b.ph * 3 });
    }
    // hero forager + trail
    {
      const idx = i++;
      const h = heroBee(t);
      if (!h) hide(idx);
      else { const h2 = heroBee(t + 0.03) || h; set(idx, h.p, { size: 0.03, flap: h.flying ? 1 : 0, alpha: h.edge ?? 1, angle: screenAngle(h.p, h2.p, 0.3) }); }
      const trailOn = win(t, C.trip - 0.2, C.carries + 0.6, 0.3, 0.5);
      for (let k = 1; k <= 40; k++) {
        const ti = i++;
        const hp = trailOn > 0 ? heroBee(t - k * 0.07) : null;
        if (!hp || t - k * 0.07 < hT0) { hide(ti); continue; }
        set(ti, hp.p, { kind: 4, flap: 0, size: 0.009, alpha: trailOn * (1 - k / 41) * (k % 2 ? 1 : 0) });
      }
    }
    for (; i < N; i++) hide(i);
    for (const k of Object.keys(A)) geo.attributes[k].needsUpdate = true;

    // falling leaves (fall)
    const la = win(t, C.fall + 0.6, C.cold + 2.8, 0.8, 1.0);
    leaves.m.opacity = la;
    if (la > 0) {
      const rr = rng(3);
      for (let k = 0; k < 70; k++) {
        const per = 3 + rr() * 2.5, ph = rr() * per, x0 = -1.75 + (rr() - 0.5) * 1.2, z0 = -1.25 + (rr() - 0.5) * 1.0;
        const u = ((t + ph) % per) / per;
        leaves.p[k * 3] = x0 + Math.sin(u * 9 + k) * 0.15 + u * 0.4; leaves.p[k * 3 + 1] = lerp(1.7 + rr() * 0.4, 0.02, u); leaves.p[k * 3 + 2] = z0 + Math.cos(u * 7 + k) * 0.12;
      }
      leaves.g.attributes.position.needsUpdate = true;
    }
    // snow (winter)
    const sa = smooth(prog(t, C.cold + 0.2, C.cold + 2.2));
    snow.m.opacity = sa;
    if (sa > 0) {
      const rr = rng(9);
      for (let k = 0; k < 900; k++) {
        const x0 = (rr() - 0.5) * 7, z0 = -2.2 + rr() * 6.6, sp = 0.32 + rr() * 0.3, ph = rr() * 10;
        const y = 3.2 - (((t - C.cold) * sp + ph * 0.32) % 3.2);
        snow.p[k * 3] = x0 + Math.sin(t * 0.8 + ph) * 0.12; snow.p[k * 3 + 1] = y; snow.p[k * 3 + 2] = z0 + Math.cos(t * 0.6 + ph) * 0.08;
      }
      snow.g.attributes.position.needsUpdate = true;
    }
  }

  return {
    update,
    swarmCenter: (t) => swarmCenter(t),
    queen3D: (t) => new THREE.Vector3(lerp(0.13, 0.0, smooth(prog(t, C.follow + 0.3, C.queenIn + 0.4))), 0.336, lerp(0.262, 0.204, smooth(prog(t, C.follow + 0.3, C.queenIn + 0.4)))),
    heroBee: (t) => { const h = heroBee(t); return h ? h.p : heroFlowers[0].pos.clone(); },
    heroCount,
  };
}
