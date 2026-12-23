// The add-on's own fire. It never spreads by itself like the fire of the game: every flame is counted and goes out again.
import { BlockVolume, EntityDamageCause, world } from "@minecraft/server";
import { blockAt, burns, isGround, isOpen, isWater, put } from "./blocks.js";
import { hurt, living } from "./people.js";
import { safe } from "./util.js";

export const FLAME = "rdp:wildfire";

/** Puts a flame on a block. (x, y, z) is the place of the flame. Returns true if it burns. */
export function ignite(d, x, y, z) {
  const b = blockAt(d.dim, x, y, z), under = b && blockAt(d.dim, x, y - 1, z);
  if (!b || !under || isWater(b.typeId) || b.typeId === FLAME || !isOpen(b.typeId) || isOpen(under.typeId)) return false;
  return put(d.dim, x, y, z, FLAME, d.touch, b);
}
/** Can a flame live on this block for a while? */
export const feeds = (id) => burns(id) || isGround(id);

/** Whoever stands in a flame catches fire. Called every 10 ticks. */
export function tickFlames() {
  for (const p of world.getAllPlayers()) {
    const { dimension: dim, location: l } = p;
    if (!safe(() => dim.containsBlock(boxAround(l), { includeTypes: [FLAME] }, true), false)) continue;
    for (const e of living(dim, l, 12)) {
      const q = e.location;
      if (blockAt(dim, Math.floor(q.x), Math.floor(q.y + 0.2), Math.floor(q.z))?.typeId !== FLAME) continue;
      safe(() => e.setOnFire(4, true));
      hurt(e, 1, EntityDamageCause.fire);
    }
  }
}
const boxAround = (l) => new BlockVolume({ x: Math.floor(l.x) - 12, y: Math.floor(l.y) - 6, z: Math.floor(l.z) - 12 }, { x: Math.floor(l.x) + 12, y: Math.floor(l.y) + 6, z: Math.floor(l.z) + 12 });
