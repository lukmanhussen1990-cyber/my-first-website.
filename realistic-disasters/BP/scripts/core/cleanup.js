// Leaves nothing behind: effect entities, fog, shaking and input locks, also after the world was closed in the middle of something.
import { InputPermissionCategory, system, world } from "@minecraft/server";
import { clearSenses } from "./senses.js";
import { dist, safe } from "./util.js";

/** Effect entities that belong to something that is running right now. */
const mine = new Set();
/** Spawns an effect entity that is removed for sure, even after a crash of the game. */
export function effect(dim, id, pos) {
  const e = safe(() => dim.spawnEntity(id, pos));
  if (e) mine.add(e.id);
  return e;
}
export function drop(e) {
  if (!e) return;
  mine.delete(e.id);
  safe(() => e.isValid && e.remove());
}
/** Moves an effect entity to a place. It is pushed instead of teleported, so that the phone draws the way in between. */
export function steer(e, to, limit = 4) {
  if (!e?.isValid) return;
  const p = e.location;
  if (dist(p, to) > limit) { safe(() => e.teleport(to)); return; }
  const v = safe(() => e.getVelocity(), { x: 0, y: 0, z: 0 });
  safe(() => e.applyImpulse({ x: to.x - p.x - v.x, y: to.y - p.y - v.y, z: to.z - p.z - v.z }));
}
export const effectCount = () => {
  let n = 0;
  for (const id of ["overworld", "nether", "the_end"]) n += safe(() => world.getDimension(id).getEntities({ families: ["rdp_effect"] }).length, 0);
  return n;
};

/** Removes effect entities that nobody owns: leftovers of an earlier visit. */
export function sweep() {
  for (const id of ["overworld", "nether", "the_end"]) {
    for (const e of safe(() => world.getDimension(id).getEntities({ families: ["rdp_effect"] }), [])) if (!mine.has(e.id) && e.typeId !== "rdp:debris") safe(() => e.remove());
  }
}

// ---------------------------------------------------------------- input locks
const LOCKS = "rdp:locks";
const listOf = (player) => String(safe(() => player.getDynamicProperty(LOCKS)) ?? "").split(",").filter(Boolean);
/** Locks part of the controls. It is written down on the player, so that it is always unlocked again. */
export function lock(player, category) {
  const l = listOf(player), n = String(category);
  if (!l.includes(n)) player.setDynamicProperty(LOCKS, [...l, n].join(","));
  safe(() => player.inputPermissions.setPermissionCategory(category, false));
}
export function unlock(player, category) {
  const l = listOf(player).filter((n) => n !== String(category));
  safe(() => player.setDynamicProperty(LOCKS, l.length ? l.join(",") : undefined));
  safe(() => player.inputPermissions.setPermissionCategory(category, true));
}
export function unlockAll(player) {
  for (const n of listOf(player)) safe(() => player.inputPermissions.setPermissionCategory(Number(n), true));
  safe(() => player.setDynamicProperty(LOCKS, undefined));
}
export { InputPermissionCategory };

/** A player comes into the world: nothing of the last visit may still be on the screen. */
export function cleanPlayer(player) {
  unlockAll(player);
  clearSenses(player);
}

/** Effect entities that come back with a chunk are leftovers, too. */
export function watchLeftovers() {
  world.afterEvents.entityLoad.subscribe(({ entity }) => {
    if (safe(() => entity.isValid && entity.getComponent("minecraft:type_family")?.hasTypeFamily("rdp_effect")) && !mine.has(entity.id)) system.run(() => safe(() => entity.remove()));
  });
}
