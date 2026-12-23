// Small background people. Origin: ground between the feet, ~205 units tall.
import * as L from './lib.mjs';
const { Path2D, blob, line, ell, rr, limb, ik, paint, air, stroke, at, lerp, clamp, sin, cos, abs, max, min, PI, mix, rpoly } = L;
export const SK = ['#ffc3a0', '#f0a07c', '#c9764f', '#9a5236', '#6f3a2c', '#ffd5b8'];
export const HR = ['#1b1550', '#3a1c33', '#5c2a2a', '#e8662a', '#f2b13c', '#24123f', '#d9d2f0'];
export const TP = ['#ff5f57', '#ffb52e', '#21a8b8', '#8b3fd0', '#ff8a3c', '#3f7df0', '#fff0da', '#e8479a', '#2fbf8a'];
export const PN = ['#1c1f66', '#2a1a5e', '#3b2170', '#142a5e', '#4a2347'];
/** o: dir, skin, hair:[style,col], top, pants, shoe, ph (walk) | feet:[[x,y],[x,y]] | sit, armN/armF:{to|ang}, item, lean, robe, mouth, look, face(0 side,1 front), t */
export function person(x, o = {}) {
  o = { dir: 1, skin: SK[1], hair: ['short', HR[0]], top: TP[0], pants: PN[0], shoe: '#120f3f', lean: 0, t: 0, bob: 0, mouth: 'smile', face: 0, arm: 34, fat: 1, ...o };
  const { skin, top, pants } = o, dk = mix(skin, '#a03a5a', .38), tdk = mix(top, '#3a0f5c', .34), pdk = mix(pants, '#07062e', .45), t = o.t;
  x.save(); if (o.dir < 0) x.scale(-1, 1);
  let bob = o.bob; if (o.ph !== undefined) bob -= abs(sin(o.ph)) * 4 - 2;
  const hip = [0, -92 + bob], F = q => { const s = sin(q), c = cos(q); return [s * 30, -max(0, c) * 16, max(0, c) * .5 - max(0, -s) * .35]; };
  const leg = (h, f, near) => { const j = ik(h, f, 47, 47, -1); paint(x, limb([h, j, [f[0], f[1] - 7]], [13, 10.5, 7.5], 12), near ? pants : pdk); at(x, f[0], f[1], q => paint(q, rpoly([[-8, -11, 5], [5, -11, 4], [19, -1, 5], [19, 3, 3], [-9, 3, 3]], 4), o.shoe), 1, f[2] || 0); };
  const sh = [3 + o.lean * 60, -148 + bob], legs = o.sit ? [[34, o.sit === true ? 0 : o.sit], [26, o.sit === true ? 0 : o.sit]] : o.ph !== undefined ? [F(o.ph), F(o.ph + PI)] : (o.feet || [[8, 0], [-9, 0]]);
  const arm = (a, near) => { if (!a) return; const s0 = [sh[0] + (near ? 2 : -2), sh[1] + 10], h = a.to ? [a.to[0], a.to[1] + bob] : [s0[0] + sin(a.ang) * o.arm * 1.75, s0[1] + cos(a.ang) * o.arm * 1.75]; const j = ik(s0, h, o.arm, o.arm, a.bend ?? 1); const c = near ? top : tdk; if (a.bare) paint(x, limb([s0, j, h], [9, 8, 6.5], 12), near ? skin : dk); else paint(x, limb([s0, j, h], [10.5, 9, 7.5], 12), c, near ? { sh: [[j[0], j[1] + 8, 20, tdk, .5]] } : 0); if (a.item && a.under !== 0) at(x, h[0], h[1], a.item, 1, a.rot || 0); x.fillStyle = near ? skin : dk; x.fill(ell(h[0] + 2, h[1] + 1, 8.2, 7.8)); if (a.over) at(x, h[0], h[1], a.over, 1, a.rot || 0); };
  arm(o.armF || { ang: o.ph !== undefined ? sin(o.ph) * .7 : -.12 }, false);
  if (!o.robe) { leg([hip[0] - 2, hip[1]], legs[1], false); leg([hip[0] + 2, hip[1]], legs[0], true); } else { leg([hip[0] - 2, hip[1]], legs[1], false); leg([hip[0] + 2, hip[1]], legs[0], true); }
  paint(x, limb([[sh[0] + 1, sh[1] - 2], [sh[0] + 4, sh[1] - 18]], [7.5, 7], 5), dk);
  const f = o.fat; const T = blob([[sh[0] - 12, sh[1] - 1], [sh[0] + 13, sh[1] - 1], [sh[0] + 20 * f, sh[1] + 24], [hip[0] + 17 * f, hip[1] + 6, 1], [hip[0] - 16 * f, hip[1] + 6, 1], [sh[0] - 18 * f, sh[1] + 22]]);
  paint(x, T, top, { sh: [[-16, -100 + bob, 44, tdk, .7], [16, -140 + bob, 30, mix(top, '#fff2c8', .55), .5]] });
  if (o.robe) { const w = sin(o.ph || 0) * 6; paint(x, blob([[hip[0] - 16 * f, hip[1] - 4, 1], [hip[0] + 17 * f, hip[1] - 4, 1], [hip[0] + 24 + w, hip[1] + o.robe, 1], [hip[0] - 22 + w, hip[1] + o.robe, 1]], .4), o.robeCol || top, { sh: [[-18, hip[1] + 30, 40, tdk, .6]] }); paint(x, rr(hip[0] - 17 * f, hip[1] - 9, 34 * f, 8, 3), o.belt || '#ffb52e'); }
  if (o.vest) { paint(x, T, 'rgba(0,0,0,0)', { draw: q => { q.fillStyle = '#ffc02b'; q.fillRect(-40, -160 + bob, 80, 20); q.fillStyle = '#fff3c8'; q.fillRect(-40, -122 + bob, 80, 7); } }); }
  // head
  at(x, sh[0] + 6 + (o.look || 0) * 2, sh[1] - 34, q => {
    const [hs, hc] = o.hair, hd = mix(hc, '#05042a', .35);
    if (hs === 'long') q.fillStyle = hd, q.fill(blob([[-20, -18], [2, -25], [6, 10], [-6, 34], [-30, 36], [-27, 6]]));
    if (hs === 'afro') paint(q, ell(-5, -8, 33, 31), hc, { sh: [[-14, -22, 28, mix(hc, '#7b54c8', .4), .6]] });
    if (hs === 'bun') paint(q, ell(-20, -24, 12, 11), hc); if (hs === 'pony') q.fillStyle = hd, q.fill(blob([[-14, -14], [-34, -10], [-42, 14 + sin(t * 6) * 3], [-30, 20], [-22, 2]]));
    if (hs === 'hijab') paint(q, blob([[-22, -14], [0, -27], [21, -14], [20, 12], [16, 34], [-20, 38], [-26, 10]]), hc, { sh: [[-16, 20, 34, hd, .7]] });
    paint(q, ell(0, 0, 20.5, 21.5), skin, { sh: [[-14, 12, 24, dk, .55], [10, -6, 20, mix(skin, '#fff3d0', .5), .5]] });
    if (!o.face) { q.fillStyle = skin; q.fill(ell(19.5, 3, 4.6, 4)); } if (hs !== 'hijab') { q.fillStyle = dk; q.fill(ell(o.face ? -19 : -5, 3, 5, 6)); }
    const e = o.face ? [[-5, 0], [9, 0]] : [[11, -1]]; const bl = L.hash(Math.floor(t * 1.1 + (o.seed || 0) * 7)) > .93; for (const [a, b] of e) { q.fillStyle = '#15103f'; q.fill(ell(a, b, 2.6, bl ? .7 : 3.6)); q.strokeStyle = hd; q.lineWidth = 2.4; q.lineCap = 'round'; q.beginPath(); q.moveTo(a - 4, b - 8 + (o.angry ? -2 : 0)); q.lineTo(a + 4, b - 8 + (o.angry ? 2 : 0)); q.stroke(); }
    const mx = o.face ? 3 : 12; if (o.mouth === 'talk') { const op = 2 + abs(sin(t * 13 + (o.seed || 0))) * 5; q.fillStyle = '#6a1440'; q.fill(ell(mx, 11, 4.4, op)); } else if (o.mouth === 'o') { q.fillStyle = '#6a1440'; q.fill(ell(mx, 11, 3, 4)); } else if (o.mouth) { const u = o.mouth === 'sad' ? -1 : 1; stroke(q, line([[mx - 5, 10 - u], [mx, 11 + u * 1.6], [mx + 4.5, 9 - u]]), '#9c2f44', 2.4); }
    if (hs === 'short' || hs === 'long' || hs === 'bun' || hs === 'pony') paint(q, blob([[17, -10], [14, -22], [-2, -28], [-19, -21], [-24, -4], [-17, 8], [-11, 2], [-9, -8], [4, -11]]), hc, { sh: [[-6, -24, 22, mix(hc, '#8a6cf0', .4), .5]] });
    if (hs === 'curly') { [[-17, 2, 9], [-21, -9, 10], [-14, -20, 11], [0, -24, 11], [12, -18, 9]].forEach(c => { q.fillStyle = hc; q.fill(ell(...c)); }); } if (hs === 'afro') { q.fillStyle = hc; q.fill(blob([[17, -9], [12, -20], [-10, -24], [-22, -6], [-12, 2], [-8, -8]])); }
    if (hs === 'hijab') { stroke(q, line([[16, -13], [2, -20], [-12, -10], [-13, 8], [-2, 21], [10, 22]]), hc, 9); }
    if (o.beard) { q.fillStyle = hc; q.fill(blob([[-9, 6], [8, 14], [17, 9], [15, 24], [0, 29], [-12, 18]])); }
    if (o.hat === 'hard') { const d = new Path2D(); d.moveTo(-23, -8); d.bezierCurveTo(-23, -36, 23, -36, 22, -8); d.closePath(); paint(q, d, '#ffc02b', { sh: [[-14, -12, 26, '#ee7f1c', .6]] }); paint(q, rr(-24, -11, 54, 6, 3), '#ffb01f'); }
    if (o.hat === 'fire') { const d = new Path2D(); d.moveTo(-22, -6); d.bezierCurveTo(-24, -40, 22, -40, 20, -6); d.closePath(); paint(q, d, '#e8342f', { sh: [[-14, -10, 26, '#8f1430', .7]] }); paint(q, blob([[-38, 0], [-20, -10], [22, -10], [32, -4], [20, -3], [-20, -2]]), '#c9252f'); paint(q, rr(6, -30, 11, 15, 4), '#ffc93a'); }
    if (o.hat === 'top') { paint(q, rpoly([[-18, -62, 3], [20, -62, 3], [17, -18, 2], [-15, -18, 2]], 3), '#1a1246', { sh: [[-10, -40, 30, '#4a3aa8', .5]] }); paint(q, rr(-16, -28, 34, 8, 1), '#e8479a'); paint(q, rr(-29, -20, 60, 7, 3), '#140d3a'); }
    if (o.hat === 'nemes') { paint(q, blob([[17, -12], [8, -26], [-12, -25], [-25, -10], [-32, 22, 1], [-10, 24, 1], [-11, 0], [2, -11]]), '#ffc93a', { draw: z => { z.fillStyle = '#2b6fd0'; for (let i = 0; i < 5; i++) z.fillRect(-40, -22 + i * 11, 60, 4.5); } }); }
    if (o.hat === 'cap') { paint(q, blob([[18, -11], [10, -26], [-10, -27], [-23, -10], [-20, -6]]), o.capCol || '#3f7df0'); paint(q, rr(10, -13, 24, 5, 2), mix(o.capCol || '#3f7df0', '#0a0a3a', .3)); }
    if (o.phones) { stroke(q, line([[-6, -2], [-10, -22], [2, -30]]), '#fff0da', 4); paint(q, ell(-6, 2, 6, 8), '#fff0da'); }
  }, 1, (o.nod || 0) + o.lean * .4);
  if (o.pre) o.pre(x);
  arm(o.armN || { ang: o.ph !== undefined ? -sin(o.ph) * .7 : .1 }, true);
  x.restore();
}
/** quick deterministic look from a seed */
export const look = i => { const h = k => L.hash(i * 3.17 + k * 11.3); const st = ['short', 'bun', 'curly', 'long', 'afro', 'pony', 'hijab', 'short'][Math.floor(h(1) * 8)]; return { seed: i, skin: SK[Math.floor(h(2) * 5)], hair: [st, st === 'hijab' ? TP[Math.floor(h(5) * 9)] : HR[Math.floor(h(3) * 4)]], top: TP[Math.floor(h(4) * 9)], pants: PN[Math.floor(h(6) * 5)] }; };
