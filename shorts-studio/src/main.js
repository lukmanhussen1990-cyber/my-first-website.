// Entry point loaded by page/index.html. Exposes window.renderFrame(t) for the frame renderer.
import { Raycaster, Vector2, Vector3, Matrix4 } from 'three';
import { Stage } from './engine/core.js';
import { Captions } from './engine/captions.js';
import { resolveShots } from './engine/timeline.js';
import * as checkout from './stories/checkout.js';
import * as lights from './stories/lights.js';

const STORIES = { checkout, lights };

async function boot() {
  const qs = new URLSearchParams(location.search);
  const W = +(qs.get('w') || 1080), H = Math.round((W * 16) / 9);
  const story = STORIES[qs.get('story') || 'checkout'];
  const el = document.getElementById('stage');
  el.style.width = `${W}px`; el.style.height = `${H}px`;
  await Promise.all([document.fonts.load('900 50px Montserrat'), document.fonts.load('800 50px Montserrat')]);
  const words = await fetch(story.WORDS).then((r) => r.json());
  const stage = new Stage(el, W, H, qs.get('q') || 'final', { ao: qs.get('noao') !== '1', dof: qs.get('nodof') !== '1', shadow: qs.get('noshadow') !== '1' });
  const built = story.build(stage);
  const shots = resolveShots(built.shots, words.words);
  const caps = qs.get('captions') === '0' ? null : new Captions(el, words.words, W, H, { handle: qs.get('handle') || '' });
  const duration = built.duration ?? words.duration + 0.5;
  const overlay = document.createElement('div');
  Object.assign(overlay.style, { position: 'absolute', inset: '0', background: '#fff', opacity: '0', zIndex: 3, pointerEvents: 'none' });
  el.appendChild(overlay);
  const fx = { flash(op, color = '#ffffff') { overlay.style.background = color; overlay.style.opacity = String(Math.max(0, Math.min(1, op))); } };

  const shotAt = (t) => { let i = 0; while (i + 1 < shots.length && shots[i + 1].start <= t) i++; return i; };
  const evalShot = (t) => {
    const i = shotAt(t), s = shots[i];
    const end = i + 1 < shots.length ? shots[i + 1].start : duration;
    stage.useSet(s.set);
    stage.dof(null);
    fx.flash(0);
    const lt = t - s.start, dur = end - s.start;
    s.run({ t, lt, dur, p: Math.min(1, lt / dur), stage, fx, shot: s, at: (ph, w) => s.timeOf(ph, w) - s.start });
    // whip-in: camera swings into the shot (strong motion blur on the cut, like the reference)
    if (s.whip && lt < s.whip) {
      const k = 1 - lt / s.whip; const a = (s.whipDir ?? 1) * 0.55 * k * k;
      stage.camera.rotateY(a); stage.camera.rotateX(-a * 0.15);
    }
    if (s.set.update) s.set.update(t);
    return i;
  };
  const probe = [[0, 0], [0.6, 0.6], [-0.6, 0.6], [0.6, -0.6], [-0.6, -0.6]];
  window.renderFrame = (t) => {
    // camera at t - shutter: project focus-plane points, then compare with the camera at t
    const dt = 1 / 60;
    const iPrev = shotAt(Math.max(0, t - dt));
    let prevVP = null, focus = 5;
    if (t - dt >= 0) { evalShot(t - dt); stage.camera.updateMatrixWorld(); prevVP = new Matrix4().multiplyMatrices(stage.camera.projectionMatrix, stage.camera.matrixWorldInverse); }
    const i = evalShot(t);
    const cam = stage.camera; cam.updateMatrixWorld();
    focus = stage.bokeh && stage.bokeh.enabled ? stage.bokeh.uniforms.focus.value : 6;
    let blur = null;
    if (prevVP && iPrev === i && !shots[i].noBlur) {
      const sum = new Vector2();
      for (const [x, y] of probe) {
        const wp = new Vector3(x, y, 0.5).unproject(cam); const dir = wp.sub(cam.position).normalize();
        const p = cam.position.clone().addScaledVector(dir, focus);
        const a = p.clone().applyMatrix4(prevVP), b = p.clone().project(cam);
        sum.add(new Vector2((b.x - a.x) * 0.5, (b.y - a.y) * 0.5));
      }
      blur = sum.multiplyScalar(1 / probe.length);
    }
    stage.motionBlur(blur);
    const s = shots[i];
    if (caps) caps.update(t);
    stage.render();
    return i;
  };
  window.__stage = stage;
  window.__pick = (x, y) => {
    const rc = new Raycaster(); rc.setFromCamera(new Vector2(x, y), stage.camera);
    const vis = (o) => { while (o) { if (!o.visible) return false; o = o.parent; } return true; };
    return rc.intersectObjects(stage.scene.children, true).filter((h) => vis(h.object)).slice(0, 3).map((h) => {
      const chain = []; let o = h.object; while (o) { chain.push(o.type + (o.name ? ':' + o.name : '')); o = o.parent; }
      const g = h.object.geometry; g.computeBoundingBox(); const bb = g.boundingBox; return { d: +h.distance.toFixed(3), geo: g.type, size: [bb.max.x - bb.min.x, bb.max.y - bb.min.y, bb.max.z - bb.min.z].map((v) => +v.toFixed(3)), color: h.object.material?.color?.getHexString?.(), inst: !!h.object.isInstancedMesh, depth: chain.length, wp: h.point.toArray().map((v) => +v.toFixed(2)) };
    });
  };
  window.storyInfo = { duration, shots: shots.map((s) => ({ start: +s.start.toFixed(3), at: s.at, name: s.name || '' })) };
  window.ready = true;
}
boot().catch((e) => { window.bootError = String(e && e.stack ? e.stack : e); console.error(e); });
