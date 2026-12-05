// Flat cartoon drawing helpers: every shape gets a thick dark outline.
export const OL = '#1b1726';
export const LW = 6;

export function shape(ctx, build, fill, lw = LW, stroke = OL) {
  ctx.beginPath();
  build(ctx);
  if (fill) { ctx.fillStyle = fill; ctx.fill(); }
  if (lw) { ctx.lineWidth = lw; ctx.strokeStyle = stroke; ctx.lineJoin = 'round'; ctx.lineCap = 'round'; ctx.stroke(); }
}

export function ell(ctx, x, y, rx, ry, fill, lw = LW, rot = 0) {
  shape(ctx, (c) => c.ellipse(x, y, Math.abs(rx), Math.abs(ry), rot, 0, Math.PI * 2), fill, lw);
}

export function rr(ctx, x, y, w, h, r, fill, lw = LW, stroke = OL) {
  shape(ctx, (c) => c.roundRect(x, y, w, h, r), fill, lw, stroke);
}

export function poly(ctx, pts, fill, lw = LW) {
  shape(ctx, (c) => { c.moveTo(pts[0][0], pts[0][1]); for (const p of pts.slice(1)) c.lineTo(p[0], p[1]); c.closePath(); }, fill, lw);
}

/** Outlined thick stroke along points (limbs, ropes, braids). */
export function limb(ctx, pts, w, color, lw = LW) {
  const run = (width, col) => {
    ctx.beginPath();
    ctx.moveTo(pts[0][0], pts[0][1]);
    for (const p of pts.slice(1)) ctx.lineTo(p[0], p[1]);
    ctx.lineWidth = width; ctx.strokeStyle = col; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    ctx.stroke();
  };
  run(w + lw * 2, OL);
  run(w, color);
}

export function line(ctx, pts, w, color) {
  ctx.beginPath();
  ctx.moveTo(pts[0][0], pts[0][1]);
  for (const p of pts.slice(1)) ctx.lineTo(p[0], p[1]);
  ctx.lineWidth = w; ctx.strokeStyle = color; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  ctx.stroke();
}

export function heart(ctx, x, y, s, fill = '#ff4f7a', lw = LW) {
  shape(ctx, (c) => {
    c.moveTo(x, y + s * 0.9);
    c.bezierCurveTo(x - s * 1.4, y - s * 0.1, x - s * 0.7, y - s * 1.1, x, y - s * 0.45);
    c.bezierCurveTo(x + s * 0.7, y - s * 1.1, x + s * 1.4, y - s * 0.1, x, y + s * 0.9);
  }, fill, lw);
}

export function sparkle(ctx, x, y, s, fill = '#fff6c8', lw = 0) {
  shape(ctx, (c) => {
    c.moveTo(x, y - s);
    c.quadraticCurveTo(x + s * 0.15, y - s * 0.15, x + s, y);
    c.quadraticCurveTo(x + s * 0.15, y + s * 0.15, x, y + s);
    c.quadraticCurveTo(x - s * 0.15, y + s * 0.15, x - s, y);
    c.quadraticCurveTo(x - s * 0.15, y - s * 0.15, x, y - s);
  }, fill, lw);
}

export const FONT = (size, weight = 900) => `${weight} ${size}px "Inter Display", Inter, "Arial Black", Arial, sans-serif`;

export function txt(ctx, s, x, y, { size = 60, color = '#fff', stroke = OL, sw = 0, align = 'center', base = 'middle', weight = 900, spacing = 0 } = {}) {
  ctx.font = FONT(size, weight);
  ctx.textAlign = align;
  ctx.textBaseline = base;
  if ('letterSpacing' in ctx) ctx.letterSpacing = spacing + 'px';
  if (sw) { ctx.lineWidth = sw; ctx.strokeStyle = stroke; ctx.lineJoin = 'round'; ctx.strokeText(s, x, y); }
  ctx.fillStyle = color;
  ctx.fillText(s, x, y);
  if ('letterSpacing' in ctx) ctx.letterSpacing = '0px';
}

/** Pop-in scale: overshoots then settles. */
export function pop(u) {
  if (u <= 0) return 0;
  if (u >= 1) return 1;
  const c1 = 2.2, c3 = c1 + 1;
  return 1 + c3 * Math.pow(u - 1, 3) + c1 * Math.pow(u - 1, 2);
}
