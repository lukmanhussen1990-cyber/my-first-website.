// Entry point loaded by page/index.html. Exposes window.renderFrame(t) for the frame renderer.
import { Raycaster, Vector2 } from 'three';
import { Stage } from './engine/core.js';
import { Captions } from './engine/captions.js';
import { resolveShots } from './engine/timeline.js';
import * as checkout from './stories/checkout.js';

const STORIES = { checkout };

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

  window.renderFrame = (t) => {
    let i = 0;
    while (i + 1 < shots.length && shots[i + 1].start <= t) i++;
    const s = shots[i];
    const end = i + 1 < shots.length ? shots[i + 1].start : duration;
    stage.useSet(s.set);
    stage.dof(null);
    fx.flash(0);
    const lt = t - s.start, dur = end - s.start;
    s.run({ t, lt, dur, p: Math.min(1, lt / dur), stage, fx, shot: s, at: (ph, w) => s.timeOf(ph, w) - s.start });
    if (s.set.update) s.set.update(t);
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
