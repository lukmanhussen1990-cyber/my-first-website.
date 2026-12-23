// A bolt of lightning: the light at once, the thunder later. Used by the thunderstorm, the volcano and the hurricane.
import { system } from "@minecraft/server";
import { boom, spark } from "./fx.js";
import { coverOf } from "./people.js";
import { jolt, lightUp } from "./senses.js";
import { clamp, dist, rnd, safe } from "./util.js";

/** When a player last saw the sky light up. @type {Map<string, number>} */
const lit = new Map();
/**
 * @param {any} d the disaster it belongs to
 * @param {{x: number, y: number, z: number}} at where it ends
 * @param {{tall?: number, delay?: number, volume?: number, sparks?: number, reach?: number}} o "tall" is its length in 48 blocks, "delay" the ticks of thunder per block
 */
export function bolt(d, at, { tall = 1, delay = 0.2, volume = 1, sparks = 20, reach = 220 } = {}) {
  const e = d.spawn("rdp:bolt", at), now = system.currentTick;
  if (e) {
    safe(() => e.setProperty("rdp:shape", Math.floor(rnd(4))));
    safe(() => e.setProperty("rdp:tall", clamp(tall, 0.3, 3)));
    d.later(9, () => d.drop(e));
  }
  if (sparks) spark(d.dim, "rdp:sparks", at, { n: sparks });
  for (const p of d.crowd) {
    const far = dist(p.location, at);
    if (coverOf(p) === 3 || (lit.get(p.id) ?? -99) + 12 > now) continue; // no strobe light
    lit.set(p.id, now);
    lightUp(p, far < 24 ? 4 : 2);
  }
  boom(d.dim, at, { near: "rdp.thunder.near", far: "rdp.thunder.far", reach, delay, volume, pitch: rnd(0.9, 1.1) });
  for (const p of d.crowd) { const far = dist(p.location, at); if (far < 30) system.runTimeout(() => { if (p.isValid) jolt(p, 1.1 * (1 - far / 32), 0.45); }, 1 + Math.round(far * 0.2)); }
}
