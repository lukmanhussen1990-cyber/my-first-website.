import { drawFrame } from './film.js';
import { DURATION } from './words.js';

const params = new URLSearchParams(location.search);
const SCALE = parseFloat(params.get('scale') || '1');
const out = document.getElementById('out');
out.width = Math.round(1080 * SCALE);
out.height = Math.round(1920 * SCALE);
const ctx = out.getContext('2d');

function frame(t) {
  ctx.save();
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.scale(SCALE, SCALE);
  const base = ctx.getTransform();
  // film.js resets transforms with setTransform(1,0,0,1,0,0); wrap so SCALE still applies
  const st = ctx.setTransform.bind(ctx);
  ctx.setTransform = (a, b, c, d, e, f) => (a === 1 && b === 0 && c === 0 && d === 1 && e === 0 && f === 0 ? st(base) : st(a, b, c, d, e, f));
  drawFrame(ctx, t);
  ctx.setTransform = st;
  ctx.restore();
}

window.renderAt = (t, quality = 0.93) => { frame(t); return out.toDataURL('image/jpeg', quality); };
window.DURATION = DURATION;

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
  document.fonts.ready.then(() => show(parseFloat(params.get('t') || '0')));
}
document.fonts.ready.then(() => { window.ready = true; });
