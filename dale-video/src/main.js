import * as THREE from 'three';
import { buildWorld } from './world.js';
import { Director } from './timeline.js';
import { drawCaption } from './captions.js';
import { DURATION } from './words.js';

const params = new URLSearchParams(location.search);
const SCALE = parseFloat(params.get('scale') || '1');
const W = Math.round(1080 * SCALE), H = Math.round(1920 * SCALE);
const CAPTIONS = params.get('captions') !== '0';

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1);
renderer.setSize(W, H, false);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.NeutralToneMapping;
renderer.toneMappingExposure = 1.0;

const out = document.getElementById('out');
out.width = W; out.height = H;
const ctx = out.getContext('2d');

const camera = new THREE.PerspectiveCamera(46, W / H, 0.1, 400);
const world = buildWorld();
const director = new Director(world, camera);

const CAM = params.get('cam') ? params.get('cam').split(',').map(Number) : null;
function frame(t) {
  director.update(t);
  if (CAM) { camera.position.set(CAM[0], CAM[1], CAM[2]); camera.fov = CAM[6] || 30; camera.updateProjectionMatrix(); camera.lookAt(CAM[3], CAM[4], CAM[5]); }
  renderer.render(world.scene, camera);
  ctx.drawImage(renderer.domElement, 0, 0);
  if (CAPTIONS) drawCaption(ctx, t, W, H);
}

// Used by render.mjs: draw time t and return the frame as a JPEG data URL.
window.renderAt = (t, quality = 0.93) => {
  frame(t);
  return out.toDataURL('image/jpeg', quality);
};
window.DURATION = DURATION;

// ---------- preview UI (open index.html in a browser) ----------
const audio = document.getElementById('vo');
const bar = document.getElementById('bar');
const btn = document.getElementById('play');
const label = document.getElementById('time');
if (bar) {
  bar.max = DURATION;
  let playing = false;
  const show = (t) => { frame(t); bar.value = t; label.textContent = t.toFixed(2) + 's'; };
  btn.onclick = () => {
    playing = !playing;
    btn.textContent = playing ? 'Pause' : 'Play';
    if (playing) { audio.currentTime = parseFloat(bar.value) || 0; audio.play(); loop(); } else audio.pause();
  };
  bar.oninput = () => { audio.currentTime = parseFloat(bar.value); show(parseFloat(bar.value)); };
  audio.onended = () => { playing = false; btn.textContent = 'Play'; };
  function loop() { if (!playing) return; show(audio.currentTime); requestAnimationFrame(loop); }
  show(parseFloat(params.get('t') || '0'));
}
window.ready = true;
