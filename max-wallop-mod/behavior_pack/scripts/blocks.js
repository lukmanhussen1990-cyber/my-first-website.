// Breaking blocks, with a list of things that are never broken, and undo.
import { BlockPermutation, GameMode, system } from '@minecraft/server';
import { fx, tintOf } from './fx.js';
import { shift } from './vec.js';

/** @typedef {import('@minecraft/server').Dimension} Dimension */
/** @typedef {import('@minecraft/server').Vector3} Vec */
/** @typedef {{dim: Dimension, when: number, blocks: [Vec, BlockPermutation][]}} Crater */

// Storage, machines, beds, signs, portals and creative-only blocks always survive.
const SAFE = new RegExp(['chest', 'shulker', 'barrel', 'furnace', 'smoker', 'hopper', 'dispenser', 'dropper', 'crafter', 'brewing',
  'jukebox', 'noteblock', 'lectern', 'bookshelf$', 'pot$', 'bed$', 'sign', 'banner', 'skull', '_head$', 'frame', 'beacon', 'conduit', 'anvil',
  'enchanting', 'lodestone', 'respawn', 'spawner', 'vault', 'portal', 'gateway', 'obsidian', 'reinforced', 'bedrock', 'barrier', 'command',
  'structure', 'jigsaw', 'light_block', 'allow', 'deny', 'border', 'dragon_egg', 'campfire', 'beehive', 'bee_nest', 'bell',
  'door', 'cauldron', 'grindstone', 'smithing', 'crafting', 'loom', 'stonecutter', 'cartography', 'composter', 'piston', 'moving',
  'shelf', 'heart', 'heavy_core', 'camera', 'chalkboard', 'info_update', 'unknown', 'netherreactor'].join('|'));
/** @type {Map<string, boolean>} */
const safeCache = new Map();
/** @param {string} id */
export function isBreakable(id) {
  let ok = safeCache.get(id);
  if (ok === undefined) safeCache.set(id, ok = !SAFE.test(id.slice(id.indexOf(':') + 1)));
  return ok;
}

const KEEP_CRATERS = 5;
/** @type {Crater[]} */
const craters = [];
/** Start recording a crater so it can be undone. @param {Dimension} dim @returns {Crater} */
export function newCrater(dim) {
  const crater = { dim, when: Date.now(), blocks: [] };
  craters.push(crater);
  if (craters.length > KEEP_CRATERS) craters.shift();
  return crater;
}
export const lastCrater = () => craters.findLast((c) => c.blocks.length > 0);

/** @param {import('@minecraft/server').Player} player */
export const mayBreak = (player) => [GameMode.Survival, GameMode.Creative].includes(player.getGameMode());

/** The block at a place, or nothing if that place is not loaded or outside the world. @param {Dimension} dim @param {Vec} at */
function blockAt(dim, at) {
  try {
    return dim.getBlock(at);
  } catch {
    return undefined;
  }
}

/** Remove one block if that is allowed. @param {Crater} crater @param {Vec} at @returns {string | undefined} what broke */
export function crumble(crater, at) {
  const block = blockAt(crater.dim, at);
  if (!block || block.isAir || block.isLiquid || !isBreakable(block.typeId)) return undefined;
  const id = block.typeId;
  crater.blocks.push([block.location, block.permutation]);
  block.setType('minecraft:air');
  return id;
}

const AIR = 'minecraft:air';
/** Punch a hole that drops items, like mining. Not part of undo, or the drops could be copied.
 * @param {Dimension} dim @param {Vec} at @param {number} radius @param {import('@minecraft/server').Entity} by */
export function smashSpot(dim, at, radius, by) {
  if (by.typeId === 'minecraft:player' && !mayBreak(/** @type {any} */ (by))) return 0;
  const drops = /** @type {any} */ (by).getGameMode?.() !== GameMode.Creative;
  const r = Math.ceil(radius);
  let broken = 0;
  for (let x = -r; x <= r; x++) for (let y = -r; y <= r; y++) for (let z = -r; z <= r; z++) {
    if (x * x + y * y + z * z > radius * radius) continue;
    const spot = shift(at, x, y, z), block = blockAt(dim, spot);
    if (!block || block.isAir || block.isLiquid || !isBreakable(block.typeId)) continue;
    if (!broken++) fx(dim, 'debris', shift(spot, 0.5, 0.5, 0.5), { size: radius, count: 12, tint: tintOf(block.typeId) });
    const { x: bx, y: by_, z: bz } = block.location;
    if (drops) dim.runCommand(`setblock ${bx} ${by_} ${bz} air destroy`);
    else block.setType(AIR);
  }
  return broken;
}

/** Put the newest crater back. Only fills places that are still empty, so later builds are never overwritten.
 * Blocks that are too far away to be loaded stay on the list for another try.
 * @param {(restored: number, skipped: number, far: number) => void} report */
export function undoCrater(report) {
  const crater = lastCrater();
  if (!crater) return false;
  craters.splice(craters.indexOf(crater), 1);
  const todo = crater.blocks.slice().sort((a, b) => a[0].y - b[0].y);
  system.runJob((function* () {
    let restored = 0, skipped = 0;
    /** @type {Crater['blocks']} */
    const far = [];
    for (const [at, was] of todo) {
      const block = blockAt(crater.dim, at);
      if (!block) {
        far.push([at, was]);
      } else if (block.isAir || block.isLiquid) {
        block.setPermutation(was);
        restored++;
      } else {
        skipped++;
      }
      yield;
    }
    if (far.length) craters.push({ ...crater, blocks: far });
    report(restored, skipped, far.length);
  })());
  return true;
}
