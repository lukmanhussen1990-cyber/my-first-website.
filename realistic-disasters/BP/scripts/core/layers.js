// Snow, ash and sand that pile up layer by layer, higher where the wind stops at a wall.
import { blockAt, isLeaves, isWeak, perm, put, topOf } from "./blocks.js";

/** @typedef {{id: string, state: string, low: number, high: number, full: string}} Kind */
/** @type {Kind} */
export const SNOW = { id: "minecraft:snow_layer", state: "height", low: 0, high: 6, full: "minecraft:snow" };
/** @type {Kind} */
export const ASH = { id: "rdp:ash_layer", state: "rdp:layers", low: 1, high: 7, full: "" };
/** @type {Kind} */
export const SAND = { id: "rdp:sand_layer", state: "rdp:layers", low: 1, high: 7, full: "minecraft:sand" };

/** Shapes on which a layer would hang in the air. */
const NARROW = /fence|_wall$|pane|bars$|chain|door|torch|rail|sign|banner|lantern|ladder|slab|stairs|_head$|skull|cactus|bamboo|reeds|anvil|hopper|cauldron|chest|bed$|campfire|grindstone|lectern|rod$|bell|candle|cake|_layer|carpet|snow_layer|scaffolding|brewing|frame|dripstone|amethyst_cluster|_bud$|coral|web$|chorus|egg|farmland|path|conduit|decorated_pot|azalea$|composter|stonecutter|enchanting|daylight|seaweed|threads|wildfire|magma|lava|water|ice$|bubble|fire$/;
const held = new Map();
/** Can a layer lie on this block? */
export function carries(id) {
  let v = held.get(id);
  if (v === undefined) held.set(id, (v = isLeaves(id) || (!NARROW.test(id) && !isWeak(id) && id !== "minecraft:air")));
  return v;
}

/**
 * Puts one more layer on a column. "max" (1 to 7) is as high as it gets on open ground; "blocks" is the number of
 * whole blocks that may pile up in a drift. Returns true if something was added.
 * @param {any} d the disaster @param {Kind} kind
 */
export function pile(d, x, z, kind, max, blocks = 0) {
  let top = topOf(d.dim, x, z);
  if (!top) return false;
  if (isWeak(top.typeId) && top.typeId !== kind.id) { // grass and flowers disappear under it
    const under = blockAt(d.dim, x, top.y - 1, z);
    if (!under || !carries(under.typeId)) return false;
    return put(d.dim, x, top.y, z, layer(kind, kind.low), d.touch, top);
  }
  if (top.typeId === kind.id) {
    const h = /** @type {number} */ (/** @type {any} */ (top.permutation).getState(kind.state) ?? kind.low);
    if (h - kind.low + 1 < Math.min(max, kind.high - kind.low + 1)) return put(d.dim, x, top.y, z, layer(kind, h + 1), d.touch, top);
    if (blocks < 1 || !kind.full || h < kind.high) return false;
    // A drift: the layer becomes a whole block, and the next layers lie on top of it.
    let n = 0;
    while (n < blocks && blockAt(d.dim, x, top.y - 1 - n, z)?.typeId === kind.full) n++;
    return n < blocks && put(d.dim, x, top.y, z, kind.full, d.touch, top);
  }
  if (!carries(top.typeId)) return false;
  return put(d.dim, x, top.y + 1, z, layer(kind, kind.low), d.touch);
}
const layer = (kind, n) => perm(kind.id, { [kind.state]: n });
/** Does the wind stop at this column, because the land or a wall next to it is higher? Then a drift grows. */
export function windStops(map, x, z, wind) {
  const y = map.ground(x, z);
  if (y === -999) return false;
  for (const s of [1, 2, -1]) { const h = map.highest(x + Math.round(wind.x * s), z + Math.round(wind.z * s)); if (h !== -999 && h - y >= 2) return true; }
  return false;
}
