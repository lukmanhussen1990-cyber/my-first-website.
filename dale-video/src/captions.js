// One-word-at-a-time captions, drawn on the 2D compositing canvas.
import { WORDS } from './words.js';

const HIGHLIGHT = /^(dale|crazy)/i;

function activeWord(t) {
  for (let i = 0; i < WORDS.length; i++) {
    const [w, s, e] = WORDS[i];
    const next = WORDS[i + 1] ? WORDS[i + 1][1] : e + 0.6;
    const end = next - e > 0.45 ? e + 0.3 : next;
    if (t >= s && t < end) return { w, s, i };
  }
  return null;
}

export function drawCaption(ctx, t, W, H) {
  const a = activeWord(t);
  if (!a) return;
  const u = Math.min(1, (t - a.s) / 0.09);
  const scale = 1.22 - 0.22 * (1 - Math.pow(1 - u, 2));
  const size = Math.round(W * 0.088);
  ctx.save();
  ctx.translate(W / 2, H * 0.47);
  ctx.scale(scale, scale);
  ctx.font = `900 ${size}px Inter, "Arial Black", Arial, sans-serif`;
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.lineJoin = 'round';
  ctx.miterLimit = 2;
  ctx.shadowColor = 'rgba(0,0,0,0.45)';
  ctx.shadowBlur = size * 0.18;
  ctx.shadowOffsetY = size * 0.06;
  ctx.lineWidth = size * 0.2;
  ctx.strokeStyle = '#000';
  ctx.strokeText(a.w, 0, 0);
  ctx.shadowColor = 'transparent';
  ctx.fillStyle = HIGHLIGHT.test(a.w) ? '#ffd23f' : '#ffffff';
  ctx.fillText(a.w, 0, 0);
  ctx.restore();
}
