// Small math + timeline helpers. Every animated value in the film is a pure
// function of time, so any frame can be rendered on its own (and in parallel).

export const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
export const lerp = (a, b, t) => a + (b - a) * t;
/** Progress 0..1 of t between a and b. */
export const k = (t, a, b) => clamp((t - a) / (b - a));
export const smooth = (x) => x * x * (3 - 2 * x);

export const ease = {
  linear: (x) => x,
  inOut: (x) => (x < 0.5 ? 2 * x * x : 1 - Math.pow(-2 * x + 2, 2) / 2),
  in: (x) => x * x * x,
  out: (x) => 1 - Math.pow(1 - x, 3),
  back: (x) => {
    const c1 = 1.9, c3 = c1 + 1;
    return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2);
  },
  elastic: (x) => {
    if (x === 0 || x === 1) return x;
    return Math.pow(2, -10 * x) * Math.sin((x * 10 - 0.75) * ((2 * Math.PI) / 3)) + 1;
  },
};

/** Seeded PRNG (mulberry32) so every worker builds identical textures/props. */
export function rng(seed) {
  let a = seed >>> 0;
  return function () {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/**
 * Keyframed position track. keys: [[time, x, y, z], ...] sorted by time.
 * Linear between keys (constant speed walking looks right for characters).
 * Returns position plus the heading of travel and whether it is moving.
 */
export function track(keys, t) {
  if (t <= keys[0][0]) return { x: keys[0][1], y: keys[0][2], z: keys[0][3], moving: false, heading: null, seg: -1 };
  for (let i = 0; i < keys.length - 1; i++) {
    const a = keys[i], b = keys[i + 1];
    if (t < b[0]) {
      const u = (t - a[0]) / (b[0] - a[0]);
      const dx = b[1] - a[1], dz = b[3] - a[3];
      const moving = Math.hypot(dx, dz) > 1e-4;
      return {
        x: lerp(a[1], b[1], u), y: lerp(a[2], b[2], u), z: lerp(a[3], b[3], u),
        moving, heading: moving ? Math.atan2(dx, dz) : null, seg: i,
        speed: Math.hypot(dx, dz) / (b[0] - a[0]),
      };
    }
  }
  const l = keys[keys.length - 1];
  return { x: l[1], y: l[2], z: l[3], moving: false, heading: null, seg: keys.length - 1 };
}

/** Heading that persists: last heading of travel at or before t. */
export function lastHeading(keys, t, fallback = 0) {
  let h = fallback;
  for (let i = 0; i < keys.length - 1; i++) {
    const a = keys[i], b = keys[i + 1];
    if (a[0] > t) break;
    const dx = b[1] - a[1], dz = b[3] - a[3];
    if (Math.hypot(dx, dz) > 1e-4) h = Math.atan2(dx, dz);
  }
  return h;
}

export function angleLerp(a, b, t) {
  let d = ((b - a + Math.PI) % (Math.PI * 2)) - Math.PI;
  if (d < -Math.PI) d += Math.PI * 2;
  return a + d * t;
}

/** Step through ranges: returns value from the last [time, value] whose time <= t. */
export function stepper(list, t) {
  let v = list[0][1];
  for (const [tt, vv] of list) if (t >= tt) v = vv;
  return v;
}
