// Entry point: loads the voiceover word timings, derives scene cues from the spoken phrases,
// drives the camera, and exposes window.renderAt(t) for frame-exact rendering.
import * as THREE from 'three';
import { clamp, lerp, smooth, prog, win } from './util.js';
import { renderer, scene, camera, updateWorld, ENTRANCE, HIVE_TOP } from './world.js';
import { initComb } from './comb.js';
import { initFlyers } from './flyers.js';
import { initOverlay } from './overlay.js';

const TL = await (await fetch('./timeline.json')).json();
const W = TL.words;
const normTok = (s) => s.toLowerCase().replace(/[^a-z0-9]/g, '');
function find(phrase, after) {
  const toks = phrase.split(/\s+/).map(normTok).filter(Boolean);
  for (let i = 0; i < W.length; i++) {
    if (W[i].s < after - 0.001) continue;
    if (toks.every((tk, k) => W[i + k] && W[i + k].n === tk)) return W[i].s;
  }
  throw new Error(`cue not found: "${phrase}"`);
}
// cue name -> phrase (chronological order)
const CUES = [
  ['put', 'you put an empty'], ['noBees', 'no bees'], ['noHoney', 'no honey'], ['nothing', 'nothing'],
  ['swarm', 'then one day'], ['tenK', '10,000'], ['movesIn', 'and moves in'], ['scouts', 'scout bees picked'],
  ['follow', 'now the whole swarm'], ['queenIn', 'their queen inside'], ['empty', 'but the box is empty'], ['walls', 'they need walls'],
  ['chains', 'young worker bees'], ['flakes', 'and tiny flakes'], ['bellies', 'on their bellies'], ['chew', 'they chew each'],
  ['shape', 'and shape it'], ['hexagons', 'perfect hexagons'], ['whyHex', 'why hexagons'], ['because', "because it's"],
  ['expensive', 'and wax is expensive'], ['eat', 'bees eat up to'], ['eight', '8 pounds'], ['onePound', '1 pound'],
  ['week', 'within a week'], ['combs', 'the first combs'], ['queenWork', 'now the queen'], ['checks', 'she checks every'],
  ['lays', 'and lays one egg'], ['twoK', 'up to 2,000'], ['body', "that's about her"], ['day3', 'three days later'],
  ['larvae', 'into larvae'], ['nurse', 'and nurse bees'], ['clock', 'around the clock'], ['day9', 'on day 9'],
  ['sealBrood', 'the workers seal'], ['day21', 'and on day 21'], ['newBee', 'a brand new bee'], ['chews', 'chews her way out'],
  ['foragers', 'meanwhile'], ['fly', 'foragers fly out'], ['trip', 'on every trip'], ['hundred', '100 of them'],
  ['carries', 'and carries the nectar'], ['stomach', 'second stomach'], ['inside', 'back inside'], ['pass', 'they pass it'],
  ['fan', 'then fan their wings'], ['night', 'all night'], ['thick', 'until it turns'], ['sealHoney', 'then they seal it'],
  ['twelfth', 'in her whole life'], ['tsp', 'one twelfth'], ['summer', 'but by summer'], ['sixtyK', '60,000'],
  ['warm', 'to keep the babies'], ['deg', '95 degrees'], ['outside', "no matter what's"], ['fall', 'and by fall'],
  ['packed', 'packed with honey'], ['sixtyLb', 'around 60 pounds'], ['exactly', 'exactly what the colony'], ['cold', 'so when the cold'],
  ['huddle', 'they huddle into'], ['shiver', 'shivering their wing'], ['eating', 'and eating the honey'], ['end', 'all from one empty box'],
];
const C = {};
{ let after = 0; for (const [k, p] of CUES) { C[k] = find(p, after); after = C[k]; } }
export const DURATION = Math.ceil((TL.duration + 1.4) * 30) / 30;

const comb = initComb(C);
const flyers = initFlyers(C);
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const overlay = initOverlay(C, TL, {
  swarm: (t) => flyers.swarmCenter(t),
  queen3D: (t) => flyers.queen3D(t),
  queenComb: (t) => comb.queenWorld(t) || comb.broodWorld,
  nurse: () => comb.nurseWorld(),
  heroCell: () => comb.heroCellWorld,
  heroBee: (t) => flyers.heroBee(t),
  heroCount: (t) => flyers.heroCount(t),
  brood: () => comb.broodWorld,
  hiveTop: () => HIVE_TOP,
  noLeft: () => V(-0.36, 0.86, 0.1),
  noRight: () => V(0.36, 0.86, 0.1),
});

// ---------------------------------------------------------------- camera path (keyed to the voice)
const hc = comb.heroCellWorld, cl = comb.clusterWorld, ts = comb.tspWorld;
const KEYS = [
  [0.0, [1.7, 1.6, 4.4], [0, 0.5, 0]],
  [C.noBees - 0.2, [1.05, 1.15, 2.95], [0, 0.5, 0]],
  [C.swarm - 0.3, [0.55, 0.95, 2.3], [-0.25, 0.75, 0]],
  [C.tenK + 0.3, [-0.15, 1.05, 2.5], [-0.45, 1.0, 0.3]],
  [C.movesIn + 0.4, [0.2, 0.75, 1.45], [0, 0.55, 0.3]],
  [C.scouts + 0.1, [0.42, 0.55, 0.98], [0, 0.42, 0.2]],
  [C.follow, [0.17, 0.43, 0.74], [0.04, 0.35, 0.235]],
  [C.empty, [0.06, 0.5, 0.8], [0, 0.45, 0.15]],
  [C.walls, [0.0, 0.47, 0.52], [0, 0.455, 0.15]],
  [C.chains + 0.4, [-0.02, 0.472, 0.37], [0, 0.465, 0.15]],
  [C.chew, [0.03, 0.476, 0.355], [0.0, 0.47, 0.15]],
  [C.whyHex, [0.0, 0.472, 0.38], [0, 0.466, 0.15]],
  [C.week, [0.0, 0.456, 0.45], [0, 0.452, 0.15]],
  [C.queenWork, [-0.05, 0.452, 0.37], [-0.05, 0.452, 0.15]],
  [C.twoK, [0.06, 0.45, 0.39], [0.04, 0.45, 0.15]],
  [C.day3, [hc.x - 0.02, 0.447, 0.36], [hc.x - 0.02, 0.447, 0.15]],
  [C.day9, [hc.x + 0.015, 0.447, 0.355], [hc.x + 0.01, 0.447, 0.15]],
  [C.day21, [hc.x, hc.y + 0.003, 0.35], [hc.x, hc.y, 0.15]],
  [C.foragers - 0.3, [hc.x, hc.y + 0.008, 0.38], [hc.x, hc.y, 0.15]],
  [C.fly, [0.5, 0.58, 1.25], [0.2, 0.42, 0.2]],
  [C.trip, [1.15, 0.6, 1.25], [1.4, 0.32, 0.0]],
  [C.carries, [1.2, 0.58, 1.15], [1.3, 0.35, 0.0]],
  [C.stomach, [0.75, 0.62, 1.25], [0.4, 0.4, 0.15]],
  [C.inside, [0.08, 0.475, 0.37], [0.06, 0.475, 0.15]],
  [C.fan, [0.07, 0.488, 0.36], [0.05, 0.488, 0.15]],
  [C.thick, [-0.05, 0.48, 0.355], [-0.04, 0.48, 0.15]],
  [C.sealHoney, [0.0, 0.47, 0.4], [0, 0.468, 0.15]],
  [C.twelfth, [ts.x, ts.y, 0.355], [ts.x, ts.y, 0.15]],
  [C.summer - 0.5, [ts.x + 0.012, ts.y, 0.37], [ts.x + 0.01, ts.y, 0.15]],
  [C.summer + 0.2, [1.0, 1.0, 2.5], [0, 0.5, 0]],
  [C.warm + 0.2, [0.22, 0.55, 0.86], [0, 0.45, 0.15]],
  [C.outside, [-0.65, 0.85, 1.85], [0, 0.5, 0]],
  [C.fall + 0.3, [-1.25, 1.1, 2.7], [-0.4, 0.65, 0]],
  [C.sixtyLb, [0.32, 0.62, 1.05], [0, 0.45, 0.12]],
  [C.exactly, [0.85, 0.9, 2.2], [0, 0.5, 0]],
  [C.cold, [1.3, 1.15, 3.0], [0, 0.55, 0]],
  [C.huddle, [0.22, 0.56, 0.8], [0, 0.45, 0.15]],
  [C.shiver, [cl.x, cl.y, 0.4], [cl.x, cl.y, 0.15]],
  [C.eating, [cl.x + 0.02, cl.y, 0.44], [cl.x, cl.y, 0.15]],
  [C.end, [0.6, 0.8, 1.9], [0, 0.45, 0]],
  [DURATION, [1.75, 1.6, 4.4], [0, 0.5, 0]],
];
// monotone cubic Hermite per component: smooth, but never overshoots a keyframe (no swinging past targets)
const SLOPES = KEYS.map((k, i) => [1, 2].map((idx) => [0, 1, 2].map((j) => {
  if (i === 0 || i === KEYS.length - 1) return 0;
  const a = (k[idx][j] - KEYS[i - 1][idx][j]) / (k[0] - KEYS[i - 1][0]);
  const b = (KEYS[i + 1][idx][j] - k[idx][j]) / (KEYS[i + 1][0] - k[0]);
  return a * b <= 0 ? 0 : (2 * a * b) / (a + b);
})));
const P = new THREE.Vector3(), T = new THREE.Vector3();
function hermite(i, idx, t) {
  const t0 = KEYS[i][0], h = KEYS[i + 1][0] - t0, u = clamp((t - t0) / h);
  const u2 = u * u, u3 = u2 * u, h00 = 2 * u3 - 3 * u2 + 1, h10 = u3 - 2 * u2 + u, h01 = -2 * u3 + 3 * u2, h11 = u3 - u2;
  return [0, 1, 2].map((j) => h00 * KEYS[i][idx][j] + h10 * h * SLOPES[i][idx - 1][j] + h01 * KEYS[i + 1][idx][j] + h11 * h * SLOPES[i + 1][idx - 1][j]);
}
function camAt(t) {
  let i = 0; while (i < KEYS.length - 2 && t > KEYS[i + 1][0]) i++;
  P.set(...hermite(i, 1, t));
  T.set(...hermite(i, 2, t));
  // follow the queen while she lays eggs
  const wq = win(t, C.queenWork - 0.2, C.body + 0.3, 1.0, 1.2);
  if (wq > 0) { const q = comb.queenWorld(t); if (q) { T.lerp(q, wq); P.lerp(q.clone().add(V(0, 0.004, 0.25)), wq); } }
  // follow the forager from flower to flower
  const wf = win(t, C.trip - 0.6, C.stomach + 0.6, 0.9, 1.0) * 0.85;
  if (wf > 0) { const b = flyers.heroBee(t); T.lerp(b, wf); P.lerp(b.clone().add(V(-0.2, 0.32, 0.72)), wf); }
  // close to the comb: keep the frame filled with comb (no strip of frame bars at the bottom)
  if (P.z < 0.42) { const k = clamp((0.42 - P.z) / 0.04); T.y = lerp(T.y, clamp(T.y, 0.43, 0.49), k); P.y = lerp(P.y, clamp(P.y, 0.43, 0.495), k); }
  // gentle handheld drift (smaller when close to the comb)
  const amp = clamp(P.distanceTo(T) / 2, 0.15, 1);
  P.x += Math.sin(t * 0.7) * 0.012 * amp; P.y += Math.sin(t * 0.9 + 1) * 0.008 * amp;
  return { P, T };
}

// ---------------------------------------------------------------- frame entry point
window.DURATION = DURATION;
window.CUES = C;
window.renderAt = (t) => {
  updateWorld(t, C);
  const { P: pos, T: tgt } = camAt(t);
  camera.position.copy(pos); camera.lookAt(tgt); camera.updateMatrixWorld();
  comb.draw(t);
  flyers.update(t);
  renderer.render(scene, camera);
  overlay.update(t);
};
// sound design events (used by tools/audio.py)
window.AUDIO = {
  duration: DURATION,
  pops: overlay.pops.filter((x) => Number.isFinite(x)).sort((a, b) => a - b),
  ticks: overlay.ticks,
  buzz: [[C.swarm, C.movesIn + 1.5, 1.0], [C.follow, C.empty + 0.6, 0.8], [C.fly, C.inside, 0.45], [C.summer, C.warm + 0.4, 0.55], [C.outside, C.sixtyLb, 0.35], [C.exactly, C.cold + 1.2, 0.3]],
  flashes: [C.scouts, C.follow],
  winter: C.cold, end: C.end,
};
await document.fonts.load('800 60px Poppins'); await document.fonts.load('700 30px Poppins');
window.renderAt(0);
window.READY = true;
