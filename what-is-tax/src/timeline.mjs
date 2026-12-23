import * as L from './lib.mjs';
import * as A from './scenes/a.mjs';
import * as B from './scenes/b.mjs';
export const SCENES = [[-.4, 4.9, A.s1], [4.9, 10.25, A.s2], [10.25, 13.2, A.s3], [13.2, 17.75, A.s4], [17.75, 24.2, B.s5], [24.2, 28.75, B.s6], [28.75, 32.55, B.s7]];
export const LEAD = .4, DUR = 108;
/** draw the frame at narration time v */
export function frame(x, c, v) {
  const s = SCENES.find(([a, b]) => v >= a - 1e-6 && v < b - 1e-6) || SCENES[SCENES.length - 1];
  x.setTransform(1, 0, 0, 1, 0, 0); x.globalAlpha = 1; x.globalCompositeOperation = 'source-over'; x.fillStyle = '#05021c'; x.fillRect(0, 0, L.W, L.H);
  const o = s[2](x, v) || {}; L.finish(x, c, o);
}
