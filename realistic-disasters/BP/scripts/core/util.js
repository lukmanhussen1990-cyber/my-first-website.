// Small helpers that everything else uses.

export const rnd = (a = 1, b) => (b === undefined ? Math.random() * a : a + Math.random() * (b - a));
export const irnd = (a, b) => Math.floor(rnd(a, b + 1));
export const chance = (p) => Math.random() < p;
/** @template T @param {T[]} list @returns {T} */
export const pick = (list) => list[Math.floor(Math.random() * list.length)];
export const clamp = (v, a = 0, b = 1) => (v < a ? a : v > b ? b : v);
export const lerp = (a, b, t) => a + (b - a) * t;
/** 0 below a, 1 above b, smooth in between. */
export const smooth = (a, b, v) => {
  const t = clamp((v - a) / (b - a));
  return t * t * (3 - 2 * t);
};
export const TAU = Math.PI * 2;

export const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
export const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
export const add = (a, x, y, z) => ({ x: a.x + x, y: a.y + y, z: a.z + z });
export const floor = (p) => ({ x: Math.floor(p.x), y: Math.floor(p.y), z: Math.floor(p.z) });
/** Unit vector on the ground from a to b. */
export const toward = (a, b) => {
  const x = b.x - a.x, z = b.z - a.z, l = Math.hypot(x, z) || 1;
  return { x: x / l, z: z / l, d: l };
};
export const angle = (a) => ({ x: Math.cos(a), z: Math.sin(a) });
export const around = (c, r0, r1) => {
  const a = Math.random() * TAU, r = Math.sqrt(rnd(r0 * r0, r1 * r1));
  return { x: c.x + Math.cos(a) * r, z: c.z + Math.sin(a) * r };
};

/** One number for a block position; unique inside any window of two million blocks. */
export const key = (x, y, z) => ((x & 0x1fffff) * 0x200000 + (z & 0x1fffff)) * 512 + (y + 64);
export const key2 = (x, z) => (x & 0x1fffff) * 0x200000 + (z & 0x1fffff);

/** Fisher-Yates. */
export function shuffle(list) {
  for (let i = list.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    const t = list[i];
    list[i] = list[j];
    list[j] = t;
  }
  return list;
}

const hash = (x, y, s) => {
  let h = Math.imul(x, 374761393) ^ Math.imul(y, 668265263) ^ Math.imul(s, 1274126177);
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
};
/** Smooth noise between 0 and 1. */
export function noise(x, y, seed = 1) {
  const i = Math.floor(x), j = Math.floor(y), u = x - i, v = y - j;
  const a = u * u * (3 - 2 * u), b = v * v * (3 - 2 * v);
  return lerp(lerp(hash(i, j, seed), hash(i + 1, j, seed), a), lerp(hash(i, j + 1, seed), hash(i + 1, j + 1, seed), a), b);
}

/** Runs something that may hit an unloaded chunk or a removed entity. */
export function safe(fn, other) {
  try {
    return fn();
  } catch {
    return other;
  }
}

/** Text from the language file, with values. */
export const tr = (id, ...values) =>
  values.length ? { translate: id, with: { rawtext: values.map((v) => (typeof v === "object" ? v : { text: String(v) })) } } : { translate: id };

const WINDS = ["e", "se", "s", "sw", "w", "nw", "n", "ne"];
/** Language key of the compass direction from a to b (positive x is east, positive z is south). */
export const compass = (a, b) => `rdp.dir.${WINDS[Math.round((Math.atan2(b.z - a.z, b.x - a.x) / TAU) * 8 + 8) % 8]}`;

/** The outline of a square ring around the middle, step by step. */
export function ringOf(r) {
  if (!r) return [[0, 0]];
  const out = [];
  for (let i = -r; i < r; i++) out.push([i, -r], [r, i], [-i, r], [-r, -i]);
  return out;
}
