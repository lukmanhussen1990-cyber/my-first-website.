// Small math + animation helpers. Everything in the engine is a pure function of time,
// so any frame can be rendered in any order (needed for parallel rendering).
import * as THREE from 'three';

export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, t) => a + (b - a) * t;
export const ramp = (t, a, b) => clamp((t - a) / (b - a));
export const smooth = (t) => { t = clamp(t); return t * t * (3 - 2 * t); };
export const easeInOut = (t) => { t = clamp(t); return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; };
export const easeOut = (t) => 1 - Math.pow(1 - clamp(t), 3);
export const easeIn = (t) => Math.pow(clamp(t), 3);
export const easeOutBack = (t, s = 1.70158) => { t = clamp(t); const c = s + 1; return 1 + c * Math.pow(t - 1, 3) + s * Math.pow(t - 1, 2); };
export const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export const lerpV = (a, b, t) => a.clone().lerp(b, t);
export const TAU = Math.PI * 2;

// Deterministic PRNG (mulberry32).
export function rng(seed = 1) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
export const pick = (r, arr) => arr[Math.floor(r() * arr.length) % arr.length];
export const range = (r, a, b) => a + (b - a) * r();

// Smooth pseudo-noise in [-1, 1] (sum of sines; deterministic, cheap).
export const wobble = (t, seed = 0) =>
  Math.sin(t * 1.31 + seed) * 0.5 + Math.sin(t * 2.97 + seed * 1.7) * 0.3 + Math.sin(t * 5.13 + seed * 2.9) * 0.2;

// Ballistic arc between two points with a peak height (for jumps / flying carts).
export function arc(a, b, t, height) {
  const p = lerpV(a, b, t);
  p.y += height * 4 * t * (1 - t);
  return p;
}
