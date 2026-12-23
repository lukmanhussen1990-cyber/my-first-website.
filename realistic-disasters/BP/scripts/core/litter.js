// Broken blocks drop nothing. Torches, plants and rails that lose their support would still pop off as items: those are removed.
// Items of players are never touched.
import { system, world } from "@minecraft/server";
import { changedNear, popsOff } from "./blocks.js";
import { safe } from "./util.js";
import { running } from "./disaster.js";

/** Places where somebody died a moment ago: everything there belongs to a player. @type {{x: number, y: number, z: number, until: number}[]} */
let graves = [];
export function noteDeath(p) {
  graves = graves.filter((g) => g.until > system.currentTick);
  graves.push({ x: p.x, y: p.y, z: p.z, until: system.currentTick + 60 });
}
const near = (a, b, r) => Math.abs(a.x - b.x) < r && Math.abs(a.y - b.y) < r && Math.abs(a.z - b.z) < r;

export function watchLitter() {
  world.afterEvents.entitySpawn.subscribe(({ entity }) => {
    if (!running.length || !entity.isValid || entity.typeId !== "minecraft:item") return;
    const p = entity.location;
    if (!changedNear(p)) return;
    const id = safe(() => entity.getComponent("minecraft:item")?.itemStack.typeId);
    if (!id || !popsOff(id)) return;
    if (graves.some((g) => g.until > system.currentTick && near(g, p, 3))) return;
    if (entity.dimension.getPlayers({ location: p, maxDistance: 2.4 }).length) return;
    safe(() => entity.remove());
  });
}
