// Small vector helpers.
/** @typedef {import('@minecraft/server').Vector3} Vec */

/** @param {Vec} a @param {Vec} b @returns {Vec} */
export const add = (a, b) => ({ x: a.x + b.x, y: a.y + b.y, z: a.z + b.z });
/** @param {Vec} a @param {Vec} b @returns {Vec} */
export const sub = (a, b) => ({ x: a.x - b.x, y: a.y - b.y, z: a.z - b.z });
/** @param {Vec} a @param {number} k @returns {Vec} */
export const mul = (a, k) => ({ x: a.x * k, y: a.y * k, z: a.z * k });
/** @param {Vec} a @param {Vec} b */
export const dot = (a, b) => a.x * b.x + a.y * b.y + a.z * b.z;
/** @param {Vec} a */
export const len = (a) => Math.sqrt(dot(a, a));
/** @param {Vec} a @returns {Vec} */
export const unit = (a) => { const l = len(a); return l > 1e-6 ? mul(a, 1 / l) : { x: 0, y: 0, z: 1 }; };
/** @param {Vec} a @param {number} x @param {number} y @param {number} z @returns {Vec} */
export const shift = (a, x, y, z) => ({ x: a.x + x, y: a.y + y, z: a.z + z });
/** a + b*k @param {Vec} a @param {Vec} b @param {number} k @returns {Vec} */
export const along = (a, b, k) => ({ x: a.x + b.x * k, y: a.y + b.y * k, z: a.z + b.z * k });
/** The same direction without its up/down part. @param {Vec} a @returns {Vec} */
export const flat = (a) => unit({ x: a.x, y: 0, z: a.z });
/** To the right of a horizontal direction. @param {Vec} f @returns {Vec} */
export const rightOf = (f) => ({ x: -f.z, y: 0, z: f.x });
/** @param {Vec} a @param {Vec} b */
export const cross = (a, b) => ({ x: a.y * b.z - a.z * b.y, y: a.z * b.x - a.x * b.z, z: a.x * b.y - a.y * b.x });
export const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
export const rand = (lo, hi) => lo + Math.random() * (hi - lo);
