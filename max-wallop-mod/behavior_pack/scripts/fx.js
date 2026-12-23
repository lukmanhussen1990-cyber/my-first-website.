// Particles, sounds and screen shake.
import { MolangVariableMap } from '@minecraft/server';
import { settings } from './settings.js';
import { shift } from './vec.js';

/** @typedef {import('@minecraft/server').Vector3} Vec */
/** @typedef {import('@minecraft/server').Dimension} Dimension */
/** @typedef {[number, number, number]} Tint */

/**
 * Spawn one of the add-on's particles.
 * @param {Dimension} dim @param {string} name @param {Vec} at
 * @param {{size?: number, count?: number, life?: number, dir?: Vec, tint?: Tint}} [o]
 */
export function fx(dim, name, at, o = {}) {
  const m = new MolangVariableMap();
  if (o.size !== undefined) m.setFloat('variable.size', o.size);
  if (o.count !== undefined) m.setFloat('variable.count', o.count);
  if (o.life !== undefined) m.setFloat('variable.life', o.life);
  if (o.dir) {
    m.setFloat('variable.dx', o.dir.x);
    m.setFloat('variable.dy', o.dir.y);
    m.setFloat('variable.dz', o.dir.z);
  }
  if (o.tint) {
    m.setFloat('variable.r', o.tint[0]);
    m.setFloat('variable.g', o.tint[1]);
    m.setFloat('variable.b', o.tint[2]);
  }
  try {
    dim.spawnParticle(`wallop:${name}`, at, m);
  } catch {
    // The spot is outside the loaded world: nobody can see it.
  }
}

/** @param {Dimension} dim @param {string} name @param {Vec} at @param {number} [pitch] @param {number} [volume] */
export function sound(dim, name, at, pitch = 1, volume = 1) {
  try {
    dim.playSound(`wallop.${name}`, at, { pitch: pitch * (0.95 + Math.random() * 0.1), volume });
  } catch {
    // Same as above: too far away to hear.
  }
}

/** @param {Dimension} dim @param {Vec} at @param {number} radius @param {number} strength @param {number} seconds */
export function shake(dim, at, radius, strength, seconds) {
  if (!settings().shake) return;
  for (const p of dim.getPlayers({ location: at, maxDistance: radius })) {
    p.runCommand(`camerashake add @s ${strength.toFixed(2)} ${seconds.toFixed(2)} positional`);
  }
}

/** @param {import('@minecraft/server').Player} player @param {number} [hold] */
export function whiteFlash(player, hold = 0.03) {
  if (!settings().shake) return;
  player.camera.fade({
    fadeColor: { red: 0.92, green: 0.98, blue: 1 },
    fadeTime: { fadeInTime: 0, holdTime: hold, fadeOutTime: 0.3 },
  });
}

/** The bright part of a hit. @param {Dimension} dim @param {Vec} at @param {Vec} dir @param {number} size */
export function burst(dim, at, dir, size) {
  fx(dim, 'flash', at, { size });
  fx(dim, 'ring', at, { size: size * 0.95, dir, life: 0.24 + size * 0.04 });
  fx(dim, 'sparks', at, { size: 0.5 + size * 0.25, count: Math.round(5 + size * 5), dir });
}

/** Dust and rubble thrown up from the ground. @param {Dimension} dim @param {Vec} at @param {number} size @param {Tint} tint */
export function groundBurst(dim, at, size, tint) {
  const up = shift(at, 0, 0.08, 0);
  fx(dim, 'ground_ring', up, { size: size * 1.05, life: 0.3 + size * 0.045, tint: [0.9, 0.93, 0.95] });
  fx(dim, 'dust_ring', shift(at, 0, 0.25, 0), { size, count: Math.min(34, Math.round(10 + size * 3)), tint });
  fx(dim, 'debris', shift(at, 0, 0.2, 0), { size, count: Math.min(30, Math.round(6 + size * 3)), dir: { x: 0, y: 0.7, z: 0 }, tint });
}

/** @type {[RegExp, Tint][]} */
const TINTS = [
  [/red_sand|terracotta|red_sandstone|copper/, [0.72, 0.42, 0.26]],
  [/sand|sandstone|end_stone|birch|bone|hay/, [0.84, 0.77, 0.56]],
  [/snow|ice|quartz|calcite|white|wool/, [0.93, 0.95, 0.98]],
  [/netherrack|crimson|nether_brick|magma|redstone|red_/, [0.45, 0.17, 0.16]],
  [/deepslate|blackstone|basalt|obsidian|coal|black|sculk/, [0.27, 0.27, 0.30]],
  [/grass_block|dirt|podzol|mycelium|farmland|mud|roots|soul/, [0.47, 0.34, 0.23]],
  [/leaves|moss|grass|fern|vine|azalea|cactus|bamboo|lime|green/, [0.33, 0.46, 0.20]],
  [/log|wood|planks|oak|spruce|jungle|acacia|mangrove|barrel|bookshelf/, [0.50, 0.36, 0.22]],
];
/** @type {Map<string, Tint>} */
const tintCache = new Map();

/** Dust colour for a kind of block. @param {string | undefined} id @returns {Tint} */
export function tintOf(id) {
  if (!id) return [0.60, 0.58, 0.54];
  let t = tintCache.get(id);
  if (!t) tintCache.set(id, t = TINTS.find(([re]) => re.test(id))?.[1] ?? [0.54, 0.54, 0.55]);
  return t;
}

/** Dust colour of the ground under a point. @param {Dimension} dim @param {Vec} at */
export function groundTint(dim, at) {
  try {
    return tintOf(dim.getBlockBelow(shift(at, 0, 0.3, 0), { maxDistance: 8 })?.typeId);
  } catch {
    return tintOf(undefined);
  }
}
