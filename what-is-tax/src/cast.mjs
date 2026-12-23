// The cast, drawn flat: one solid hair shape, cream eyes with a plain navy pupil, balloon sleeves, tube arms, mitten hands.
// Every head is described in the pixel space it was measured in (VIEWS) and mapped to a face 251 units wide with the neck pivot at 0,0.
// Body units: pelvis at 0,0, ground +214, head drawn at .7.
import * as L from './lib.mjs';
const { Path2D, blob, line, ell, rr, limb, ik, paint, air, stroke, at, lerp, clamp, seg, sin, cos, abs, max, min, PI, TAU, E, mix, rgba, lin, rad, rpoly, poly, union, xf, spline, hash } = L;
export const GROUND = 214, HS = .7;

/** blink curve: 0 open .. 1 shut */
export const blink = (t, seed = 1, gap = 3) => { const k = Math.floor(t / gap + seed * .37), at_ = (k - seed * .37 + .2 + hash(k * 3.1 + seed) * .6) * gap, d = t - at_, two = hash(k + seed * 7) > .72 ? .26 : 9; const b = q => q < 0 || q > .2 ? 0 : q < .07 ? q / .07 : q < .1 ? 1 : 1 - (q - .1) / .1; return max(b(d), b(d - two)); };
/** brush-like stroke: full width w in the middle, e0/e1 = share of width left at the ends */
export function taper(pts, w, e0 = 0, e1 = 0, n = 24, pw = .62) { const s = spline(pts, n), A = [], B = [], p = new Path2D(); for (let i = 0; i <= n; i++) { const u = i / n, a = s[max(i - 1, 0)], b = s[min(i + 1, n)], d = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, k = w / 2 * max(Math.pow(sin(PI * clamp(u, .001, .999)), pw), lerp(e0, e1, u) * (u < .5 ? 1 - u * .2 : 1)), nx = -(b[1] - a[1]) / d * k, ny = (b[0] - a[0]) / d * k; A.push([s[i][0] + nx, s[i][1] + ny]); B.push([s[i][0] - nx, s[i][1] - ny]); }
  p.moveTo(...A[0]); for (const q of A) p.lineTo(...q);
  if (e1 > .1) { const c = s[n], q = s[n - 1], an = Math.atan2(c[1] - q[1], c[0] - q[0]); p.arc(c[0], c[1], w / 2 * e1 * .8, an + PI / 2, an - PI / 2, true); }
  for (let i = n; i >= 0; i--) p.lineTo(...B[i]);
  if (e0 > .1) { const c = s[0], q = s[1], an = Math.atan2(q[1] - c[1], q[0] - c[0]); p.arc(c[0], c[1], w / 2 * e0, an - PI / 2, an + PI / 2, true); } p.closePath(); return p; }

// ---------------------------------------------------------------- colours. skin [base, light, shade, line] · hair [base, far side] · cloth [base, lit, shade]
const SKN = { peach: ['#ff9b87', '#ffd3b0', '#ee8781', '#e77f74'], tan: ['#ee9862', '#ffc88e', '#d47a50', '#c66d48'], brown: ['#bd6f49', '#e09a68', '#9c563f', '#8c4b38'], deep: ['#925040', '#b87552', '#733d33', '#66352e'], pale: ['#ffb397', '#ffdcc0', '#f0967f', '#e68a76'], gold: ['#f5a86f', '#ffd39c', '#da8853', '#cc7a4a'] };
const HAR = { navy: ['#08125a', '#0a2a88'], plum: ['#4b1c56', '#652a6c'], brown: ['#5e2c32', '#7a3a3a'], black: ['#1f1444', '#33235f'], ginger: ['#e35c26', '#f0762b'], grey: ['#b3aad2', '#d3ccea'], blond: ['#f0a632', '#ffc455'], teal: ['#12707e', '#1c949c'] };
const CLO = { orange: ['#f4573a', '#ff6a38', '#b4244c'], navy: ['#0b1560', '#121f74', '#080e48'], teal: ['#1c8791', '#2fa7a6', '#14607c'], yellow: ['#f8a92c', '#ffc348', '#d8772c'], pink: ['#ee5f8b', '#ff849e', '#ad3870'], violet: ['#7b46bd', '#9760d4', '#502a92'], green: ['#2f986d', '#4ab87c', '#1c6a66'], red: ['#df4040', '#f45f48', '#9c2248'], white: ['#f5e4df', '#fff4e8', '#c8aaca'], brown: ['#7c4338', '#98553f', '#522936'], grey: ['#4f4a88', '#666098', '#37336c'], sky: ['#3f8de0', '#60aff4', '#2a5cb8'] };
const FEET = { navy: ['#141b58', '#232d7c'], pale: ['#d8bfc4', '#f3e2dc'], brown: ['#4a2434', '#6b3844'] };
export const mk = (skin, hair, do_, top, pants, o = {}) => ({ skin: SKN[skin], hair: HAR[hair], do: do_, top: CLO[top], pants: CLO[pants], shoe: FEET.pale, view: 'pal', sleeve: 'long', ...o });
export const GIRL = mk('peach', 'navy', 'bob', 'orange', 'navy', { view: 'up', sleeve: 'puff', shoe: FEET.navy });
export const CAST = {
  girl: GIRL, dad: mk('tan', 'brown', 'short', 'teal', 'navy', { hood: 1 }), nurse: mk('brown', 'black', 'bun', 'white', 'sky'), gran: mk('pale', 'grey', 'bun', 'violet', 'navy', { glasses: 1 }), boy: mk('gold', 'black', 'short', 'yellow', 'navy', { hood: 1 }), curly: mk('brown', 'black', 'curly', 'pink', 'navy'), red: mk('pale', 'ginger', 'curly', 'violet', 'navy', { glasses: 1 }), old: mk('pale', 'grey', 'bald', 'brown', 'grey', { stache: 1, glasses: 1, shoe: FEET.brown }), hij: mk('tan', 'teal', 'hijab', 'pink', 'violet'), boss: mk('gold', 'black', 'short', 'navy', 'navy', { suit: 1, stache: 1, shoe: FEET.navy }), build: mk('brown', 'black', 'capped', 'orange', 'navy', { hat: 'hard', vest: 1, shoe: FEET.brown }), fire: mk('tan', 'brown', 'capped', 'yellow', 'brown', { hat: 'fire', stripes: 1, shoe: FEET.navy }), teach: mk('gold', 'plum', 'long', 'red', 'navy', { glasses: 1 }), kid: mk('deep', 'black', 'curly', 'sky', 'navy') };

// ---------------------------------------------------------------- heads as measured
const pathOf = d => { let p; return () => (p ||= new Path2D(d)); };
const VIEWS = {
  // looking up and ahead (standing, walking)
  up: { k: 1.57, p: [279, 409], u: 1, hg: [170, 180, 440, 400], fg: [300, 292, 326, 394],
    face: blob([[340, 196], [362, 235, 1], [371, 238, 1], [381, 257], [388, 283], [391, 306], [396, 325], [392, 346], [382, 363], [366, 377], [344, 386.5], [318, 390], [292, 387], [269, 378], [252, 364], [240, 349], [230, 330], [228, 300], [244, 250], [280, 206]]),
    ear: ell(212.5, 322.5, 34.6, 35), flush: [[384, 250, 40, .5], [296, 330, 30, .3]],
    eyes: [{ w: [308, 297, 25, 24.6, 0], l: [307.4, 295, 26, 25.6, 0], p: [12.3, 21.4, -.13], c: [3.5, 0], m: [9.8, 7], h: [-2.6, -8.5, 3.6, 4.7], out: -1 }, { w: [372, 288.6, 12.8, 21.6, -.16], l: [370.8, 286.6, 13.2, 22.4, -.16], p: [7.8, 19.4, -.15], c: [1.2, 0], m: [4.4, 6], h: [-1.2, -7.4, 2.5, 4.3], out: 1 }],
    brows: [[[290.5, 257], [300, 250], [312.5, 252.4], 12.3], [[361.5, 246.8], [369, 245], [375.5, 252], 11.8]],
    nose: 'M357 308 C361 303 368 305 367.4 310 C367 313 365 314.6 363.6 316', mouth: [353, 326, 1, 0] },
  // bent over a table
  down: { k: .826, p: [397, 578], u: 1.9, hg: [250, 180, 690, 470], fg: [430, 380, 480, 556],
    face: blob([[560, 262], [596, 300], [597, 348, 1], [620, 374, 1], [616, 398], [610, 419], [602, 443], [594, 466], [582, 488], [565, 508], [545, 523], [520, 534], [495, 540], [470, 542], [441, 538], [416, 530], [394, 520.5], [370, 506], [350, 489], [334, 469], [323, 448], [317, 425], [312, 380], [350, 330], [440, 268]]),
    ear: ell(300.4, 367, 53, 54), flush: [[604, 350, 70, .5], [388, 470, 60, .22]],
    eyes: [{ w: [441.5, 416, 38, 39.2, 0], l: [442, 412, 40.6, 43.4, 0], p: [22, 31, 0], c: [4, 2], m: [14, 9], h: [1, -14, 5.6, 6.5], out: -1 }, { w: [568, 435, 30.6, 36.4, 0], l: [568.4, 429, 31.6, 38, 0], p: [17.2, 28.6, .04], c: [2.4, 3], m: [8, 9], h: [2.6, -13, 4.5, 6.2], out: 1 }],
    brows: [[[423, 363.5], [443, 347], [472, 349.5], 17], [[572, 354], [588, 356], [601.5, 370], 16]],
    nose: 'M505 445 C512 440 528 441 528 452 C528 457 525 460 521 461', mouth: [484, 474, 1.86, .06] },
  // the friends: round open eyes, a proper nose, heavier brows
  pal: { k: 1.52, p: [299, 430], u: 1.03, hg: [200, 140, 430, 300], fg: [300, 300, 340, 416],
    face: blob([[380, 200], [408, 238], [412, 262], [413, 290], [409.5, 328], [402, 360], [390, 384], [374, 399], [355, 407.6], [336, 410], [314, 407], [295, 400], [277, 387], [263, 368], [253, 345], [249, 318], [250, 270], [300, 206]]),
    ear: blob([[180, 317], [186, 294], [203, 281], [222, 281], [238, 291], [252, 310], [250, 345], [230, 360], [206, 351], [188, 336]]), flush: [[404, 330, 50, .25], [280, 350, 44, .2]],
    eyes: [{ w: [320, 307, 28, 34.4, 0], p: [12.6, 21, .1], c: [3, 2], m: [12, 9], out: -1 }, { w: [384.5, 303, 22, 32, 0], p: [10.2, 19, .1], c: [2.4, 1], m: [9.6, 9], out: 1 }],
    brows: [[[304.5, 253.5], [318, 244.5], [340, 248.5], 18.6], [[375.5, 247], [392, 244.5], [401, 253], 17.6]],
    nose: 0, mouth: [346, 357, 1.32, .04] },
  // facing us
  front: { k: 2.98, p: [411, 398], u: .56, hg: [370, 290, 470, 390], fg: [400, 340, 420, 392],
    face: blob([[411, 300], [440, 306], [452, 328], [453, 345], [449, 361], [440, 376], [427, 386], [411, 390.5], [395, 387], [382, 377], [373, 362], [369, 345], [370, 326], [382, 306]]),
    ear: union([blob([[372, 338], [364, 339], [357, 343], [352, 352], [354, 362], [361, 367.5], [370, 368], [378, 352]]), blob([[449, 341], [460, 340.5], [467, 345], [471, 355], [471.5, 363], [467.5, 370], [459, 369.5], [446, 366]])]), flush: [[390, 358, 13, .5], [437, 358, 13, .5]],
    eyes: [{ w: [389, 345.6, 11.6, 11.4, 0], l: [389, 344.4, 12.6, 12.2, 0], p: [5.8, 8.8, 0], c: [.5, .4], m: [4.6, 3], h: [-.4, -3.4, 2.2, 2.4], out: -1 }, { w: [433, 346, 11, 10.8, 0], l: [433.2, 344.8, 12.2, 11.8, 0], p: [6.6, 8.8, 0], c: [.5, .4], m: [4, 3], h: [-2.4, -3.8, 2.2, 2.4], out: 1 }],
    brows: [[[384, 325.6], [390, 324], [395.6, 324.6], 6], [[426, 325.4], [432, 325.4], [438.6, 327], 6]],
    nose: 'M407 355.6 C409 353.4 413 353.4 414.6 355.6', mouth: [411, 364, .52, 0] },
};

// ---------------------------------------------------------------- hair: back(sway) goes behind the body, front() over the face; same flat colour so they read as one shape
const B = (pts, k) => pathOf0(() => blob(pts, k)), pathOf0 = f => { let p; return () => (p ||= f()); };
const balls = list => union(list.map(([a, b, r, q]) => ell(a, b, r, q || r)));
const HAIR = {
  'bob:up': { back: s => blob([[275, 156], [303, 158], [330, 167], [356, 181], [376, 198], [391, 218], [400, 237], [404.5, 252, 1], [390, 253], [396, 270], [405, 285], [421, 297], [436 + s * .4, 312], [443.5 + s * .7, 330], [443 + s * .8, 347], [434 + s * .8, 363], [418 + s * .6, 373], [402 + s * .4, 379], [390, 390], [372, 400], [348, 404.5], [310, 404], [250, 406], [200, 424], [150 + s * .4, 424], [112 + s * .7, 421], [78 + s, 414], [54 + s * 1.2, 398], [43 + s * 1.3, 376], [43 + s * 1.3, 352], [51 + s * 1.2, 334], [66 + s, 316], [86 + s * .7, 300], [106 + s * .4, 284], [120 + s * .2, 264], [130, 244], [142, 226], [158, 206], [180, 186], [206, 169], [240, 159]]),
    front: pathOf('M267 226 L268 241 C290 243.4 306 243.4 320 239.6 C334 235 338.6 226 338 214 C337.6 207 336 202 333.4 197.6 C346 206.6 355.6 221 362 235 L371 238 C376 246 380 252 384 253 L404.5 252 C402 240 397 229 391 218 C383 206 368 189 356 181 C340 171 318 160 303 158 C284 154.6 258 156 240 159 C210 165 184 183 158 206 C146 220 134 238 128 254 C124 282 150 312 190 322 C214 326 230 314 235 298 Z') },
  'bob:down': { back: s => blob([[430, 142], [462, 143.4], [484, 149.6], [504, 160], [524, 172], [545, 183], [566, 196.6], [588, 209.6], [608, 225], [628, 243], [646, 264], [661, 286], [673, 311], [680.4, 336], [683, 358], [681, 377], [677, 391, 1], [656, 388.6], [636, 383, 1], [632, 401], [634, 421], [639 + s * .3, 446], [636 + s * .5, 467], [624 + s * .5, 491], [604 + s * .3, 511], [580, 528], [555, 539], [528, 546], [470, 552], [380, 520], [290, 470], [220, 470], [150 + s * .4, 480], [105 + s, 470], [80 + s * 1.2, 436], [80 + s * 1.2, 400], [94 + s, 376], [112 + s * .8, 348], [138 + s * .5, 322], [168 + s * .3, 307], [196, 298], [216, 285], [233, 269], [246, 253], [258, 234], [271, 214], [286, 197], [302, 184], [322, 171], [346, 159.6], [372, 150], [400, 144]]),
    front: pathOf('M352 348 C376 336 404 319 426 300 C437 291 446 281 452 269.6 C450 282 442 292 436.6 306 C452 313.6 476 326 502 335 C520 341 536 341 552 336 C574 328 584 306 586.6 284.6 C593 302 598 322 597 348 L620 374 C626 380 630 382 636 383 L677 391 C684 364 684 348 680.4 336 C676 310 662 284 646 264 C628 242 610 224 588 209.6 C566 196 546 184 524 172 C500 156 482 148 462 143.4 C446 141.6 424 141.4 400 144 C364 150 330 166 302 184 C280 202 268 218 258 234 C246 254 234 270 216 285 C230 330 250 360 280 380 C320 390 344 370 352 348 Z') },
  'bob:front': { back: s => blob([[402, 271], [418, 273], [424, 278.4], [438, 279], [449, 286], [458, 298], [462, 314], [466, 328], [476, 344], [486 + s * .2, 357], [490.6 + s * .4, 375], [488 + s * .6, 390], [480 + s * .8, 400, 1], [474 + s * .6, 398], [474.4, 391.6], [462, 394], [448, 399], [411, 402], [372, 398], [358, 392], [346.6, 388], [345 + s * .5, 396], [340 + s * .8, 395.6, 1], [330 + s * .5, 386], [325.6 + s * .4, 370], [330 + s * .2, 354], [342, 340], [352, 326], [357, 308], [364, 292], [374, 280], [388, 273]]),
    front: pathOf('M369.6 345 C370 333 372 325 375.6 309.6 L377 319.6 C390 318 402 317.6 412 317.4 C417 311 420 305 420.6 298.4 C423.6 305 425.4 312 425.6 319 L434.6 320 C434.6 316 435 311.6 436 308 C438.4 312.6 439.6 317 439.8 321.2 L452 325.6 C453.6 332 454 338 453 343 C458 340 463 340 468 344 C470 338 468 334 466 328 C464 318 461 306 458 298 C454 290 448 282 438 279 C432 277.6 428 278 424 278.4 C418 270 408 270 402 271 C390 271 380 275 374 280 C366 288 361 296 357 308 C355 316 354 324 352 332 C352 338 353 342 354.6 344.6 C360 338 366 340 369.6 345 Z') },
  short: { back: () => blob([[216, 186], [300, 160], [400, 200], [421, 250], [421, 263], [410, 268], [330, 330], [240, 330], [196, 292], [182, 262], [177, 236], [180, 212], [194, 196]]),
    front: pathOf('M249 309 C262 292 272 268 273 238 C281 246 296 252 306 244 C312 236 312 226 310 216 C330 230 352 240 378 242 C386 240 390 237 391 232 C398 238 406 243 414 245 C430 243 443 230 443 214 C441 200 424 188 405 184 C414 182 420 176 419 171 C414 158 376 144 340 155 C348 150 353 146 354 141 C346 135 312 130 272 156 C273 149 274 143 273 139 C258 136 242 152 240 173 C228 164 210 162 202 179 C206 183 211 185 216 186 C190 190 176 214 177 242 C178 256 182 268 190 280 C204 276 232 280 249 309 Z') },
  curly: { back: B0(() => balls([[240, 220, 36], [222, 254, 43], [228, 290, 38], [290, 200, 60], [370, 200, 56]])),
    front: B0(() => balls([[289, 205, 44], [342, 179, 34], [398, 202, 37], [302, 226, 34], [371, 219, 37], [424, 232, 26], [420, 262, 12], [340, 205, 40], [250, 262, 26]])) },
  bun: { back: B0(() => balls([[289, 152, 36], [238, 161, 33], [218, 196, 30], [230, 227, 26], [314, 172, 24], [262, 190, 46]])),
    front: pathOf('M264 303 C274 293 286 284 291 270 C300 268 308 262 314 258 C330 263 348 260 360 248 C372 264 386 277 401 276 C408 288 412 308 413 329 C425 312 432 292 430 274 C428 236 396 200 344 192 C300 188 258 206 240 240 C236 252 233 264 233 277 C246 278 258 288 264 303 Z') },
  long: { back: s => blob([[330, 176], [390, 190], [424, 226], [432, 280], [430, 340], [436 + s * .4, 400], [430 + s * .7, 450], [400 + s * .6, 462], [340, 440], [270 + s * .3, 452], [214 + s * .7, 470], [176 + s, 452], [170 + s * .9, 400], [182 + s * .4, 340], [180, 280], [196, 226], [250, 188]]),
    front: pathOf('M254 340 C262 312 264 286 276 262 C296 262 330 252 352 230 C366 250 388 262 404 266 C410 282 413 300 414 318 C430 300 434 276 430 254 C424 216 388 180 330 176 C268 174 208 208 192 262 C184 294 184 330 190 366 C216 372 244 362 254 340 Z') },
  capped: { back: () => blob([[230, 250], [300, 230], [330, 260], [280, 330], [220, 320], [198, 286]]), front: pathOf('M250 306 C262 290 272 270 274 250 L200 244 C190 262 192 280 206 288 C224 278 242 288 250 306 Z') },
  bald: { back: () => blob([[214, 250], [260, 236], [300, 260], [270, 330], [214, 330], [190, 296]]), front: pathOf('M250 308 C262 290 268 268 264 244 C250 226 218 230 204 252 C196 268 196 280 204 290 C222 276 242 288 250 308 Z') },
  hijab: { back: s => blob([[320, 168], [384, 184], [426, 226], [438, 290], [430, 350], [440 + s * .3, 410], [420 + s * .5, 460], [340, 480], [240 + s * .3, 476], [184 + s * .5, 446], [176 + s * .3, 390], [190, 330], [190, 270], [212, 214], [260, 178]]), front: 0 },
};
function B0(f) { return pathOf0(f); }
const hood = B0(() => { const p = new Path2D(); p.addPath(blob([[320, 168], [384, 184], [426, 226], [436, 290], [424, 350], [398, 396], [360, 424], [310, 430], [250, 414], [206, 376], [188, 320], [192, 262], [214, 212], [260, 178]])); p.addPath(blob([[272, 300], [276, 346], [296, 384], [330, 402], [364, 396], [392, 368], [406, 324], [408, 280], [392, 240], [356, 222], [312, 226], [284, 256]].reverse())); return p; });

// ---------------------------------------------------------------- eye
/** cream ellipse, solid pupil, one dot. The lid is a plain bar that slides down over it. o: open 0..1.2, look, lidA (>0 sad, <0 angry), happy */
function eye(x, e, o, u) {
  const [cx, cy, rx, ry, ro] = e.w, ink = o.ink; let k = o.open;
  if (o.happy || k < .13) { const h = o.happy, q = h ? [[-rx * .92, ry * .28], [-rx * .5, -ry * .2], [0, -ry * .36], [rx * .5, -ry * .2], [rx * .92, ry * .28]] : [[-rx * .92, -ry * .02], [-rx * .46, ry * .24], [0, ry * .32], [rx * .46, ry * .24], [rx * .92, -ry * .02]]; at(x, cx, cy + (h ? 0 : ry * .1), z => stroke(z, line(q), ink, 3.9 * u)); return; }
  const big = max(0, k - 1); k = min(k, 1); x.save(); if (big) { x.translate(cx, cy); x.scale(1 + big * .35, 1 + big * .7); x.translate(-cx, -cy); }
  const m = (o.lidA || 0) * -e.out * -1, yl = lerp(cy + ry * .5, cy - ry * 1.12, k), W = ell(cx, cy, rx, ry, ro);
  x.save(); if (k < .999 || m) { const F = rx * 4; x.beginPath(); x.moveTo(cx - F, yl - m * F); x.lineTo(cx + F, yl + m * F); x.lineTo(cx + F, cy + F * 3); x.lineTo(cx - F, cy + F * 3); x.closePath(); x.clip(); }
  if (e.l) { x.fillStyle = ink; x.fill(ell(...e.l)); } x.fillStyle = o.white; x.fill(W); x.clip(W);
  const X = cx + e.c[0] + o.look[0] * e.m[0], Y = cy + e.c[1] + o.look[1] * e.m[1] + (1 - k) * ry * .34, s = 1 - big * .5; x.fillStyle = ink; x.fill(ell(X, Y, e.p[0] * s, e.p[1] * s, e.p[2]));
  if (e.h && !o.noDot) { x.fillStyle = '#fffdf6'; x.fill(ell(X + e.h[0], max(Y + e.h[1], yl + e.h[3] * 2), e.h[2], e.h[3], .1)); }
  x.restore();
  // lid bar across the chord
  { const a = 1 / rx / rx + m * m / ry / ry, b = 2 * m * (yl - cy) / ry / ry, c = (yl - cy) ** 2 / ry / ry - 1, D = b * b - 4 * a * c; if (D > 0) { const q = Math.sqrt(D), u0 = (-b - q) / 2 / a, u1 = (-b + q) / 2 / a, ex = 3.2 * u * min(1, (u1 - u0) / rx); stroke(x, line([[cx + u0 - ex, yl + m * (u0 - ex)], [cx + u1 + ex, yl + m * (u1 + ex)]]), ink, 3.5 * u); } }
  x.restore();
}

// ---------------------------------------------------------------- head
/** o: look, open(eyes), lid, lidA, happy, wink, brow:[raise, worry], mouth, mo(openness), sway, blush, soot, sweat, tear, tired, rim:[dx,dy,col], sh:[...], noBlink, seed, view */
export function headQ(x, o, C = GIRL, part) {
  o = { ...o }; for (const [k, v] of [['t', 0], ['look', [0, 0]], ['open', 1], ['lidA', 0], ['brow', [0, 0]], ['mouth', 'smile'], ['mo', .6], ['sway', 0], ['seed', 3], ['blush', 1]]) o[k] ??= v;
  const vn = o.view || C.view || 'up', v = VIEWS[vn], { k, p, u } = v, HD = HAIR[C.do + ':' + vn] || HAIR[C.do] || HAIR.bald, sk = C.skin, pal = vn === 'pal', t = o.t, sw = (o.sway + sin(t * 1.6) * 3) / k, bl = o.noBlink ? 0 : blink(t, o.seed), R = o.rim && [o.rim[0] / k, o.rim[1] / k, o.rim[2]], ink = pal ? '#2a1a48' : '#091258', hij = C.do === 'hijab';
  const hf = lin(x, ...v.hg, [C.hair[0], C.hair[0], C.hair[1]]), hr = R ? { rim: [R[0] * .8, R[1] * .8, mix(C.hair[1], R[2], .5)] } : 0, sf = lin(x, ...v.fg, [mix(sk[0], sk[1], .04), mix(sk[0], sk[1], .12), sk[1]]);
  x.save(); x.scale(k, k); x.translate(-p[0], -p[1]);
  if (part !== 'front') paint(x, HD.back(sw), hij ? lin(x, 220, 180, 430, 470, [C.hair[1], C.hair[0]]) : hf, hr);
  if (part === 'back') { x.restore(); return; }
  const old = ([a, b, r, c, al, sx, sy]) => [(a - 372) / k + p[0], (b - 452) / k + p[1], r / k, c, al, sx, sy], fw = 251 / k, eN = v.eyes[0].w, eF = v.eyes[1].w;
  const FACE = C.do === 'bald' ? pathOf0(() => union([v.face, blob([[380, 176], [408, 218], [410, 262], [330, 300], [254, 290], [240, 240], [266, 192], [320, 168]])]))() : v.face;
  paint(x, FACE, sf, { rim: R ? [R[0], R[1], mix(sk[1], R[2], .5)] : 0, sh: [...v.flush.map(([a, b, r, al]) => [a, b, r, sk[3], al * o.blush]), ...(o.sh || []).map(old)], draw: q => {
    if (C.beard) paint(q, blob([[246, 300], [262, 330], [290, 352], [330, 350], [372, 352], [396, 330], [420, 330], [400, 420], [320, 430], [250, 400]]), C.hair[0]);
    if (o.tired) for (const e of [eN, eF]) { q.fillStyle = rgba(sk[3], .55); q.fill(ell(e[0], e[1] + e[3] * .1, e[2] * 1.32, e[3] * 1.28)); }
    if (o.soot) for (const [a, b, r, ro] of [[-.16, .22, .1, -.4], [-.02, .31, .05, .2], [.5, .27, .055, .6], [.16, .44, .06, .1]]) { q.save(); q.translate(eN[0] + a * fw, eN[1] + b * fw); q.rotate(ro); q.fillStyle = rgba('#5b2a4c', .42); const s = r * fw; q.fill(blob([[-s * 1.2, -s * .1], [-s * .4, -s * .6], [s * .6, -s * .44], [s * 1.2, 0], [s * .5, s * .5], [-s * .5, s * .44]])); q.restore(); } } });
  if (hij) { const O = hood(); x.save(); x.clip(O, 'evenodd'); x.fillStyle = lin(x, 220, 180, 430, 470, [C.hair[1], C.hair[0]]); x.fillRect(100, 100, 400, 400); x.restore(); }
  const op = o.open * (1 - bl) * (1 - (o.lid || 0)), Eo = { look: o.look, lidA: o.lidA, happy: o.happy, ink, white: pal ? '#ffeccb' : '#fff0d6' };
  eye(x, v.eyes[0], { ...Eo, open: o.wink ? 0 : op, happy: o.happy || o.wink }, u); eye(x, v.eyes[1], { ...Eo, open: op }, u);
  if (pal) { const n = new Path2D('M356 320 C366 316 380 324 381 337 C381 347 371 353 358 350'); x.fillStyle = sf; x.fill(n); stroke(x, new Path2D('M368 320.6 C376 323 381.4 329 381 337 C381 347 371 353 359 350'), sk[2], 2.6); }
  else stroke(x, new Path2D(v.nose), sk[3], 3.6 * u);
  if (C.glasses) { const g = '#7c3a5c', [a, b, w, h] = eN, [c, d, w2, h2] = eF; for (const e of [ell(a, b, w * 1.2, h * 1.12), ell(c + 1, d, w2 * 1.24, h2 * 1.12)]) stroke(x, e, g, 4.4 * u); stroke(x, line([[a + w * 1.2, b + 2], [(a + w + c - w2) / 2, b - 4], [c - w2 * 1.2, d + 2]]), g, 4.4 * u); stroke(x, line([[a - w * 1.2, b - 4], [250, 294]]), g, 4.4 * u); }
  { const [r, w] = o.brow, bc = pal ? mix(C.hair[0], C.do === 'hijab' ? '#4a2038' : '#3a1830', .35) : C.hair[0]; v.brows.forEach(([a, c, b, th], i) => { const mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2, q = new Path2D(); q.moveTo(a[0] - mx, a[1] - my); q.quadraticCurveTo(c[0] - mx, c[1] - my, b[0] - mx, b[1] - my); at(x, mx, my - r * 11 * u, z => stroke(z, q, bc, th), 1, i ? w : -w); }); }
  mouthQ(x, v, o, sk, t, pal);
  if (C.stache) paint(x, blob([[352, 352], [368, 346], [390, 352], [402, 366], [380, 364], [354, 361], [326, 366], [302, 370], [316, 354], [334, 347]]), C.hair[0]);
  if (o.tear) { const y = eN[1] + eN[3] * 1.1 + (t * 30 % 20) * u; at(x, eN[0] - eN[2] * .3, y, z => paint(z, DROP(), '#a9e4ff'), .62 * u); }
  if (HD.front) paint(x, HD.front(), hf, hr && { rim: hr.rim, draw: q => { q.fillStyle = hf; q.fill(FRONTIN[vn] ||= innerFringe(vn)); } });
  if (!hij && C.do !== 'long') paint(x, v.ear, sf, R ? { rim: [R[0], R[1], mix(sk[1], R[2], .5)] } : 0);
  if (C.hat) hat(x, C.hat);
  if (o.sweat) at(x, eN[0] - fw * .27, eN[1] - fw * .14 + ((t * 22) % 16) * u, z => { paint(z, DROP(), '#d9f4ff'); z.fillStyle = '#fff'; z.fill(ell(-3, 5, 2.4, 4)); }, .8 * u);
  x.restore();
}
const DROP = pathOf('M0 -17 C5 -7 10 -2 10 5 C10 12 5 15 0 15 C-5 15 -10 12 -10 5 C-10 -2 -5 -7 0 -17 Z');
/** keeps a rim light off the lower (fringe) edge */
const FRONTIN = {}, innerFringe = n => { const [a, b, c, d] = { up: [150, 206, 400, 260], down: [230, 262, 690, 400], pal: [180, 214, 440, 340], front: [350, 300, 470, 350] }[n]; return rr(a, b, c - a, d - b, 4); };

function mouthQ(x, v, o, sk, t, pal) {
  let m = o.mouth, op = o.mo; const [mx, my, s, ro] = v.mouth, dark = pal ? '#2b1a44' : '#b3205a', tong = pal ? '#e0524e' : '#ff6f7e', w = 3.1;
  if (m === 'talk') { op = .12 + .6 * abs(sin(t * 11) * sin(t * 4.3 + 1)); m = 'open'; }
  x.save(); x.translate(mx, my); x.rotate(ro); x.scale(s, s);
  if (m === 'open' || m === 'laugh') { const g = m === 'laugh' ? 1.22 : 1, h = lerp(.3, 1, clamp(op)) * (m === 'laugh' ? 1.14 : 1), P = new Path2D(); P.moveTo(-18.6 * g, 3.4); P.bezierCurveTo(-18.8 * g, .2, -16.6 * g, -.8, -13.6 * g, -.4); P.bezierCurveTo(-5, 1.4, 5, 1.2, 14.4 * g, -1.2); P.bezierCurveTo(17.4 * g, -1.8, 18.8 * g, .2, 18.5 * g, 3); P.bezierCurveTo(17.8 * g, 3 + 13 * h, 10.4 * g, 1 + 29.6 * h, 0, 1 + 30 * h); P.bezierCurveTo(-10.6 * g, 1 + 29.6 * h, -18 * g, 3 + 15 * h, -18.6 * g, 3.4); P.closePath(); paint(x, P, dark, { draw: q => { q.fillStyle = tong; q.fill(ell(-7, 3 + 26 * h, 13.4 * g, 13.4 * h, .2)); } }); }
  else if (m === 'o') { const r = 5.4 + op * 3.6; if (!pal) { x.fillStyle = mix(sk[3], '#e2453f', .5); x.fill(ell(0, 9, r * 1.42, r * 1.34)); } x.fillStyle = pal ? dark : '#94194c'; x.fill(ell(0, 9, r * .94, r * .92 + op * 1.6)); }
  else if (m === 'grit') { stroke(x, line([[-13, 12], [0, 9], [14, 4]]), pal ? dark : '#7c1a50', w * 1.25); x.fillStyle = tong; x.fill(blob([[-14, 11.4], [-4.6, 9.6], [-4.8, 17], [-9, 21], [-14, 18.4]])); }
  else if (m === 'gasp') { x.fillStyle = dark; x.fill(ell(0, 5, 9, 4.4, -.05)); x.save(); x.clip(ell(0, 5, 9, 4.4, -.05)); x.fillStyle = tong; x.fill(ell(0, 9, 9, 3.6)); x.restore(); }
  else stroke(x, line({ smile: [[-14, 4], [-6, 10], [4, 10.4], [15, 2.6]], flat: [[-10, 8], [0, 8.4], [11, 7]], frown: [[-11, 13], [-3, 7.4], [5, 7], [12, 11]], smirk: [[-11, 9], [0, 11], [9, 7.6], [15, 1]], wavy: [[-12, 9], [-6, 5.6], [0, 9.4], [6, 5.4], [12, 8.6]] }[m] || [[-14, 4], [-6, 10], [4, 10.4], [15, 2.6]]), pal ? '#5c2440' : '#a62a50', w);
  x.restore();
}
function hat(x, k) { // pal space
  if (k === 'hard' || k === 'fire') { const c = k === 'hard' ? ['#ffb928', '#ffd257', '#e98f20'] : ['#e23a34', '#f55b44', '#a82440'];
    paint(x, pathOf0(() => new Path2D('M196 252 C188 170 250 128 312 130 C380 134 424 178 424 250 Z'))(), lin(x, 210, 140, 420, 250, [c[1], c[0], c[2]])); paint(x, new Path2D('M296 132 C306 122 326 122 336 134 C348 162 352 200 350 238 L308 240 C310 200 306 160 296 132 Z'), c[1]);
    paint(x, new Path2D('M176 262 C170 246 188 238 214 236 C276 226 360 224 418 232 C444 236 458 244 454 256 C448 264 430 260 410 256 C350 248 280 252 214 266 C194 270 180 270 176 262 Z'), c[0]);
    if (k === 'fire') paint(x, rpoly([[312, 166, 6], [346, 164, 6], [354, 192, 8], [331, 218, 10], [306, 194, 8]], 8), '#ffd257'); }
  else if (k === 'top') { paint(x, new Path2D('M232 224 C230 170 214 90 220 34 C278 18 360 16 412 32 C416 92 408 160 414 222 Z'), lin(x, 220, 0, 412, 0, ['#4a2c92', '#33206f', '#231552'])); paint(x, new Path2D('M231 214 C290 196 362 196 413 212 L412 180 C360 166 288 168 230 184 Z'), '#e0405a'); paint(x, blob([[170, 244], [196, 224], [250, 212], [320, 208], [392, 212], [446, 224], [470, 242], [440, 250], [380, 236], [316, 232], [250, 238], [198, 254]]), lin(x, 170, 0, 470, 0, ['#4a2c92', '#33206f', '#231552'])); }
  else if (k === 'chef') { paint(x, union([ell(262, 124, 50, 44), ell(322, 104, 56, 50), ell(382, 126, 47, 42), rr(240, 140, 156, 80, 12)]), '#fff4e8'); paint(x, rr(234, 192, 168, 36, 12), '#ecd6dc'); }
}

// ---------------------------------------------------------------- hands: one mitten silhouette. wrist at 0,0, half-width ~31, +x forward, thumb on -y
const HAND = {
  open: { p: [[-10, -18], [-3, -26], [8.6, -36.5], [19, -41], [32, -43.8], [44, -43.4], [54, -40.4], [60, -34], [61, -26.4], [55.6, -20.8], [49, -18.4, 1], [64, -14], [82, -10.6], [94, -5], [100, 5], [99, 16], [91, 25.6], [75, 34.6], [56, 39], [34, 39], [17, 35.6], [-3, 26], [-10, 18]], l: [[[66, -5.4], [80, -5.4], [89, -3]], [[70, 9.6], [84, 6], [94, 5.4]]] },
  relax: { p: [[-10, -18], [-3, -26], [4, -40], [14.5, -50], [27, -53.4], [38, -51.4], [44, -43.6], [41.6, -34.4, 1], [50, -32], [60, -25], [68, -14], [73, 2], [70.6, 19], [62, 34.6], [49.6, 45], [33, 50], [17.6, 47.6], [6, 40], [-3, 26], [-10, 18]], l: [] },
  hold: { p: [[-10, -18], [-3, -26], [8, -41], [22, -48], [40, -49.4], [55, -44], [64, -34], [66, -24], [62, -16, 1], [70, -11], [72, -1], [67, 6, 1], [72, 12], [70, 23], [62, 28, 1], [64, 35], [56, 43], [40, 47.4], [22, 45], [7, 39], [-3, 26], [-10, 18]], l: [[[62, -16], [52, -16], [44, -18]], [[67, 6], [55, 5], [46, 3]], [[62, 28], [52, 25], [45, 21]]] },
  point: { p: [[-10, -18], [-3, -26], [8, -40], [22, -45], [44, -46], [72, -47], [98, -46], [108, -38], [108, -29], [98, -22.4], [76, -20.6], [60, -19, 1], [69, -11], [70, 1], [64, 8, 1], [70, 15], [67, 27], [57, 33, 1], [55, 41], [42, 46], [22, 45], [7, 39], [-3, 26], [-10, 18]], l: [[[60, -19], [48, -19], [38, -22]], [[64, 8], [52, 7]], [[57, 33], [48, 28]]] },
  flat: { p: [[-10, -18], [-3, -26], [14, -36], [34, -37], [56, -31], [76, -17], [90, 2], [95, 16], [92, 25], [80, 29], [50, 30.6], [20, 31], [-3, 26], [-10, 18]], l: [[[88, 12], [78, 3], [66, -4]], [[76, 22], [66, 12], [54, 5]]] },
  pinch: { p: [[-10, -18], [-3, -26], [10, -42], [28, -50], [50, -51], [72, -45], [88, -34], [92, -24], [84, -18], [70, -21], [56, -20, 1], [70, -13], [79, -3], [75, 7], [64, 9, 1], [70, 17], [66, 29], [54, 39], [36, 45], [17, 43], [5, 38], [-3, 26], [-10, 18]], l: [[[56, -20], [46, -19]], [[64, 9], [52, 7]]] },
  thumb: { p: [[-10, -18], [-3, -26], [9, -44], [15, -62], [19, -80], [30, -89], [43, -84], [48, -70], [44, -54], [41, -46, 1], [55, -42], [66, -32], [67, -22], [62, -15, 1], [70, -9], [71, 2], [66, 8, 1], [71, 15], [68, 26], [58, 34], [40, 46], [20, 45], [6, 39], [-3, 26], [-10, 18]], l: [[[62, -15], [50, -15]], [[66, 8], [53, 7]]] },
};
HAND.fist = HAND.hold; for (const h of Object.values(HAND)) h.b = pathOf0(() => blob(h.p, .92));
export const handPath = type => { const h = HAND[type] || HAND.relax; return { p: h.b(), l: h.l }; };
const creases = (x, H, sk) => { for (const l of H.l) stroke(x, line(l), rgba(sk[3], .72), 4.4); };
export function drawHand(x, type, sk = GIRL.skin, { s = 1, flip = 1, rim } = {}) { const H = handPath(type); x.save(); x.scale(s, s * flip); paint(x, H.p, lin(x, 0, 0, 90, -10, [sk[0], mix(sk[0], sk[1], .7)]), rim ? { rim } : 0); creases(x, H, sk); x.restore(); }

// ---------------------------------------------------------------- body
/** arm swing for a walk cycle */
export const swing = (ph, d = 1, k = 1, hands = {}) => { const a = (q, sx, n) => { const s = sin(q) * k; return { to: [sx + s * 84 + 8 * k, 22 - abs(s) * 30], elbow: [sx + s * 30 + (n ? -12 : -2), -44 - abs(s) * 4], hand: 'relax', ...hands }; }; return { near: a(ph + PI, -74, 1), far: a(ph, 84) }; };
/** o: style, t, turn(sign = facing), lean, legs:'stand'|'walk'|'none', ph, bob, head, near/far:{to,elbow,bend,hand,rot,flip,item,under,over,from,world,hs}, rim, bag, mid, after, footL/footR, toeL/toeR */
export function actor(x, o = {}) {
  o = { t: 0, turn: 1, lean: 0, legs: 'stand', ph: 0, bob: 0, head: {}, style: GIRL, ...o };
  const C = o.style, t = o.t, d = o.turn < 0 ? -1 : 1, sk = C.skin, R = o.rim ? [abs(o.rim[0]) * -1, o.rim[1], o.rim[2]] : null, H = o.head, puff = C.sleeve === 'puff', T = C.top, PN = C.pants;
  // a rim given for the screen side keeps to that side when the body is mirrored
  if (R) R[0] = o.rim[0] * d; const rim = (c, q = 1) => R ? { rim: [R[0] * q, R[1] * q, mix(c, R[2], .62)] } : 0;
  const near = o.near || { to: [-104, 30], hand: 'relax' }, far = o.far || { to: [120, 26], hand: 'relax' };
  x.save(); if (d < 0) x.scale(-1, 1); x.translate(0, o.bob);
  const br = sin(t * 2.1) * 1.4, lk = H.look ? [H.look[0] * d, H.look[1]] : [.2, 0];
  const head = part => { x.save(); x.translate(20 + (H.dx || 0) * d, -170 - br + (H.dy || 0)); x.rotate((H.tilt || 0) * d); x.scale(HS, HS); headQ(x, { t, ...H, look: lk, sway: (H.sway || 0) - o.lean * 40, rim: H.rim || (R && [R[0] * 1.2, R[1] * 1.2, R[2]]) }, C, part); x.restore(); };
  x.save(); x.rotate(o.lean * d); if (C.hood) paint(x, blob([[-66, -182], [-40, -214], [6, -222], [50, -206], [70, -176], [40, -140], [-40, -140]]), mix(T[0], T[2], .35)); head('back'); x.restore();
  // legs: one straight-cut navy tube each, bare ankle, plain shoe
  const leg = (h, f, n, a = 0) => { const j = ik(h, f, 105, 104, -1), c = [lerp(j[0], f[0], .72), lerp(j[1], f[1], .72)], base = n ? PN[0] : mix(PN[0], PN[2], .7);
    paint(x, limb([[lerp(j[0], f[0], .5), lerp(j[1], f[1], .5)], [f[0], f[1] - 4]], [17, 15.5], 6), n ? mix(sk[0], sk[2], .3) : sk[2]);
    at(x, f[0], f[1], q => paint(q, blob([[-24, -12], [-14, -22], [4, -21], [18, -12], [38, -4], [46, 6], [43, 15, 1], [-24, 15, 1], [-28, 2]]), lin(q, 0, -20, 0, 15, n ? [C.shoe[1], C.shoe[0]] : [C.shoe[0], mix(C.shoe[0], '#1a0f48', .3)])), 1, a);
    const an = Math.atan2(c[1] - j[1], c[0] - j[0]), s = spline([h, [lerp(h[0], j[0], .5), lerp(h[1], j[1], .5)], j, c], 16), A = [], Bb = []; s.forEach((q, i) => { const a_ = s[max(i - 1, 0)], b_ = s[min(i + 1, 16)], g = Math.hypot(b_[0] - a_[0], b_[1] - a_[1]) || 1, w = lerp(41, 36, E.s(i / 16)), nx = -(b_[1] - a_[1]) / g * w, ny = (b_[0] - a_[0]) / g * w; A.push([q[0] + nx, q[1] + ny]); Bb.push([q[0] - nx, q[1] - ny]); });
    const P = blob([...A.filter((_, i) => i % 2 === 0), ...Bb.filter((_, i) => i % 2 === 0).reverse()].map((q, i, l) => i === l.length / 2 - 1 || i === l.length / 2 ? [q[0], q[1], 1] : q), .95); paint(x, P, base, n ? rim(PN[1], .8) : 0); };
  let nl = null;
  if (o.legs === 'walk') { const S = q => { const s = sin(q), k = cos(q); return [s * 80, GROUND - 15 - max(0, k) * 38 - o.bob, max(0, k) * .55 - max(0, -s) * .28 + max(0, s) * -.14]; }, a = S(o.ph + PI), b = S(o.ph); leg([20, -2], a, false, a[2]); nl = () => leg([-14, -2], b, true, b[2]); }
  else if (o.legs === 'stand') { leg([25, -2], o.footR || [32, GROUND - 15 - o.bob], false, o.toeR || 0); nl = () => leg([-25, -2], o.footL || [-30, GROUND - 15 - o.bob], true, o.toeL || 0); }
  x.rotate(o.lean * d);
  const SN = puff ? [-70, -120 - br] : [-62, -126 - br], SF = puff ? [92, -116 - br] : [78, -122 - br], un = p => p && [p[0] * cos(o.lean * d) + p[1] * sin(o.lean * d), -p[0] * sin(o.lean * d) + p[1] * cos(o.lean * d)];
  const limbOf = (a, n) => { if (a.world) a = { ...a, to: un(a.to), elbow: un(a.elbow), rot: a.rot === undefined ? undefined : a.rot - o.lean * d }; const S = a.from || (n ? SN : SF), h = a.to, j = a.elbow || ik(S, h, 98, 84, a.bend ?? (n ? 1 : -1)), l = Math.hypot(j[0] - S[0], j[1] - S[1]) || 1, u = [(j[0] - S[0]) / l, (j[1] - S[1]) / l], an = a.rot ?? Math.atan2(h[1] - j[1], h[0] - j[0]); return { a, S, h, j, l, u, an, fl: a.flip ?? 1 }; };
  const ellP = (c, rx, ry, a) => ell(c[0], c[1], rx, ry, a);
  /** the balloon sleeve leans a little toward the arm */
  const sleeve = (q, n) => { const { S, u } = q, c = n ? [S[0] + u[0] * 6, S[1] + u[1] * 4] : [S[0] + u[0] * 8, S[1] + u[1] * 6], P = n ? ellP(c, 81, 77, 0) : ellP(c, 56, 62, 0); paint(x, P, n ? lin(x, c[0] - 80, c[1] + 46, c[0] + 62, c[1] - 14, [T[2], mix(T[2], T[0], .72), T[0], T[1]]) : lin(x, c[0] - 54, c[1] + 30, c[0] + 40, c[1] - 34, [mix(T[2], T[0], .55), T[0], T[1]]), rim(T[1])); return P; };
  const drawArm = (a0, n, only) => { const q = limbOf(a0, n), { a, S, h, j, l, u, an, fl } = q, hk = 1.1 * (a.hs || 1) * (n ? 1 : .94), HP = handPath(a.hand || 'relax'), hp = xf(HP.p, h[0], h[1], an, hk, hk * fl), s0 = n ? mix(sk[0], sk[2], .5) : sk[0], s1 = n ? mix(sk[0], sk[1], .08) : mix(sk[0], sk[1], .8);
    const finish = () => { x.save(); x.translate(h[0], h[1]); x.rotate(an); x.scale(hk, hk * fl); creases(x, HP, sk); x.restore(); if (a.item) at(x, h[0], h[1], a.item, 1, a.itemRot ?? an); if (a.after) at(x, h[0], h[1], a.after, 1, an); };
    if (puff) { const off = min(n ? 60 : 30, l * .62), c0 = [S[0] + u[0] * off, S[1] + u[1] * off], w = n ? [35, 34, 32.5] : [36, 34, 31.5], P = union([limb([c0, j, h], w, 24), hp]);
      if (n) sleeve(q, 1); if (a.under) at(x, h[0], h[1], a.under, 1, a.itemRot ?? an);
      const fin = Math.atan2(h[1] - S[1], h[0] - S[0]); paint(x, P, lin(x, c0[0], c0[1], h[0] + cos(an) * 80, h[1] + sin(an) * 80, n ? [s1, mix(s0, s1, .4), s0] : [mix(sk[0], sk[2], .12), sk[0], s1]), rim(sk[1])); finish(); if (!n) sleeve(q, 0); return; }
    if (a.under) at(x, h[0], h[1], a.under, 1, a.itemRot ?? an);
    const k = [lerp(j[0], h[0], .86), lerp(j[1], h[1], .86)]; paint(x, union([limb([k, h], [25, 28], 6), hp]), lin(x, h[0], h[1], h[0] + cos(an) * 80, h[1] + sin(an) * 80, n ? [s1, s1] : [sk[0], s1]), rim(sk[1])); finish();
    const e = [lerp(j[0], h[0], .97), lerp(j[1], h[1], .97)], P = limb([[S[0], S[1] + 4], j, e], n ? [47, 40, 32] : [42, 37, 30], 24); paint(x, P, lin(x, S[0] - 50, S[1] + 60, S[0] + 60, S[1] - 40, n ? [mix(T[0], T[2], .55), T[0], T[1]] : [T[2], mix(T[0], T[2], .3), T[0]]), rim(T[1]));
    if (C.stripes) { x.save(); x.clip(P); at(x, lerp(j[0], e[0], .62), lerp(j[1], e[1], .62), z => { z.fillStyle = '#fff0c4'; z.fillRect(-8, -60, 16, 120); }, 1, Math.atan2(e[1] - j[1], e[0] - j[0])); x.restore(); } };
  if (!far.over) drawArm(far, false); else if (puff) sleeve(limbOf(far, false), 0);
  if (nl) { x.rotate(-o.lean * d); nl(); x.rotate(o.lean * d); }
  if (o.legs !== 'none' || o.hips) paint(x, blob([[-58, -26, 1], [56, -22, 1], [66, 14], [52, 40], [0, 46], [-54, 38], [-66, 8]]), PN[0], rim(PN[1], .8));
  // shirt: a short soft wedge
  const w = sin(t * 2.1) * .8, TO = puff ? blob([[-62, -156], [-6, -172], [50, -164], [73, -136], [78 + w, -100], [73, -50], [59, -3, 1], [0, -5], [-60, -13, 1], [-72, -62], [-78, -112]]) : blob([[-66, -152], [-30, -170], [40, -170], [76, -154], [86 + w, -104], [80, -50], [72, 2, 1], [0, 6], [-70, -2, 1], [-80, -56], [-84, -110]]);
  paint(x, TO, lin(x, -64, -34, 62, -104, [T[2], mix(T[2], T[0], .5), mix(T[0], T[2], .18), T[0]]), { ...(rim(T[1]) || {}), draw: q => {
    if (C.suit) { q.fillStyle = '#fff0e2'; q.fill(poly([[-12, -180], [54, -180], [30, -72]])); q.fillStyle = '#e0423f'; q.fill(rpoly([[18, -168, 5], [38, -168, 5], [40, -96, 4], [29, -78, 4], [16, -96, 4]], 4)); q.fillStyle = T[1]; q.fill(poly([[-34, -184], [-12, -180], [30, -70], [-10, -104]])); q.fill(poly([[68, -178], [50, -180], [32, -70], [60, -108]])); }
    if (C.vest) { q.fillStyle = '#ffd24a'; q.fillRect(-60, -190, 22, 220); q.fillRect(38, -190, 22, 220); q.fillRect(-100, -78, 210, 20); }
    if (C.stripes) { q.fillStyle = '#fff0c4'; q.fillRect(-100, -66, 210, 18); } } });
  if (o.bag) o.bag(x);
  // neck: a rounded wedge set into the collar
  if (!(C.do === 'hijab')) paint(x, puff ? blob([[0, -216], [50, -212], [47, -190], [42, -170], [30, -152], [13, -156], [-4, -170], [-14, -184], [-6, -200]]) : blob([[-10, -216], [52, -212], [50, -188], [38, -166], [22, -152], [6, -164], [-10, -186]]), lin(x, 20, -206, 26, -154, [mix(sk[0], sk[2], .9), mix(sk[0], sk[2], .3)]));
  if (o.mid) o.mid(x);
  if (!near.over) drawArm(near, true); head('front');
  if (far.over) { if (puff) { const q = limbOf(far, false), c = new Path2D(); c.rect(-3000, -3000, 6000, 6000); c.addPath(ell(q.S[0] + q.u[0] * 8, q.S[1] + q.u[1] * 6, 55, 61)); x.save(); x.clip(c, 'evenodd'); const s = sleeve; drawFar(far); x.restore(); } else drawArm(far, false); }
  function drawFar(a0) { const q = limbOf(a0, false), { a, S, h, j, l, u, an, fl } = q, hk = 1.1 * (a.hs || 1), HP = handPath(a.hand || 'relax'), off = min(30, l * .62), c0 = [S[0] + u[0] * off, S[1] + u[1] * off]; if (a.under) at(x, h[0], h[1], a.under, 1, a.itemRot ?? an); paint(x, union([limb([c0, j, h], [36, 34, 31.5], 24), xf(HP.p, h[0], h[1], an, hk, hk * fl)]), lin(x, c0[0], c0[1], h[0] + cos(an) * 80, h[1] + sin(an) * 80, [mix(sk[0], sk[2], .12), sk[0], mix(sk[0], sk[1], .8)]), rim(sk[1])); x.save(); x.translate(h[0], h[1]); x.rotate(an); x.scale(hk, hk * fl); creases(x, HP, sk); x.restore(); if (a.item) at(x, h[0], h[1], a.item, 1, a.itemRot ?? an); if (a.after) at(x, h[0], h[1], a.after, 1, an); }
  if (near.over) drawArm(near, true);
  if (o.after) o.after(x); x.restore();
}
