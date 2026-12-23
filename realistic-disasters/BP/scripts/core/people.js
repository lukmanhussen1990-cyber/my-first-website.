// Players and mobs: who is near, who can be hurt, what is above and around them.
import { EntityDamageCause, GameMode } from "@minecraft/server";
import { blockAt, isLeaves, isOpen, isWater, topOf } from "./blocks.js";
import { safe } from "./util.js";
import { speed } from "./speed.js";

export const alive = (e) => e.isValid && (e.getComponent("minecraft:health")?.currentValue ?? 1) > 0;
/** Survival and adventure players can be hurt and infected. */
export const mortal = (player) => {
  const mode = safe(() => player.getGameMode());
  return mode === GameMode.Survival || mode === GameMode.Adventure;
};
export const ghost = (player) => safe(() => player.getGameMode()) === GameMode.Spectator;

/** Living things around a place. Effect entities of this add-on are left out. */
export function living(dim, location, maxDistance) {
  return safe(() => dim.getEntities({ location, maxDistance, excludeFamilies: ["rdp_effect", "inanimate"], excludeTypes: ["minecraft:item", "minecraft:xp_orb", "minecraft:arrow", "minecraft:painting", "minecraft:leash_knot"] }), []);
}
/** Everything a wind or a wave can carry: mobs, players, dropped items, boats. */
export function movable(dim, location, maxDistance) {
  return safe(() => dim.getEntities({ location, maxDistance, excludeTypes: ["minecraft:painting", "minecraft:leash_knot", "minecraft:ender_crystal", "minecraft:lightning_bolt"] }), []).filter((e) => e.isValid && !fixed(e));
}
const fixed = (e) => {
  if (e.typeId.startsWith("rdp:")) return !/debris|larva|adult|hail/.test(e.typeId);
  return e.typeId === "minecraft:player" && ghost(e);
};

export function hurt(e, amount, cause = EntityDamageCause.override, by = undefined) {
  if (!e.isValid || amount <= 0) return false;
  return safe(() => e.applyDamage(amount, by ? { cause, damagingEntity: by } : { cause }), false);
}
/** A push that works for mobs and players alike. */
export const push = (e, x, y, z) => safe(() => e.applyImpulse({ x, y, z }));

/** Is there no wall between two living things? */
export function open(a, b) {
  const p = a.location, q = b.location, d = Math.hypot(q.x - p.x, q.z - p.z, q.y - p.y);
  if (d < 1) return true;
  for (const h of [0.9, 1.6]) {
    const dir = { x: (q.x - p.x) / d, y: (q.y - p.y) / d, z: (q.z - p.z) / d };
    if (!safe(() => a.dimension.getBlockFromRay({ x: p.x, y: p.y + h, z: p.z }, dir, { maxDistance: d - 0.4, includePassableBlocks: false }))) return true;
  }
  return false;
}

// ---------------------------------------------------------------- shelter
/** @type {Map<string, {at: number, x: number, y: number, z: number, cover: number}>} */
const seen = new Map();
/** What is above somebody: 0 open sky, 1 only leaves, 2 a roof, 3 deep under the ground. */
export function coverOf(e) {
  const p = e.location, x = Math.floor(p.x), y = Math.floor(p.y), z = Math.floor(p.z);
  const old = seen.get(e.id);
  if (old && speed.tick - old.at < 10 && old.x === x && old.y === y && old.z === z) return old.cover;
  if (seen.size > 300) seen.clear();
  const cover = look(e.dimension, x, y, z);
  seen.set(e.id, { at: speed.tick, x, y, z, cover });
  return cover;
}
function look(dim, x, y, z) {
  const top = topOf(dim, x, z);
  if (!top || top.y <= y + 1) return 0;
  let leaves = false, solid = 0;
  for (let i = y + 2; i <= Math.min(top.y, y + 40); i++) {
    const id = blockAt(dim, x, i, z)?.typeId;
    if (!id) break;
    if (isOpen(id) || isWater(id)) continue;
    if (isLeaves(id)) { leaves = true; continue; }
    if (++solid > 4) return 3;
  }
  return solid ? 2 : leaves ? 1 : 0;
}
export const indoors = (e) => coverOf(e) >= 2;

const SIDES = [[1, 0], [0.7, 0.7], [0, 1], [-0.7, 0.7], [-1, 0], [-0.7, -0.7], [0, -1], [0.7, -0.7]];
/** Part of the horizon that is closed by walls within "reach" blocks, 0 to 1. Includes the roof. */
export function closed(e, reach = 9) {
  if (!indoors(e)) return 0;
  const h = e.getHeadLocation();
  let n = 0;
  for (const [x, z] of SIDES) if (safe(() => e.dimension.getBlockFromRay(h, { x, y: 0, z }, { maxDistance: reach, includePassableBlocks: false }))) n++;
  return n / SIDES.length;
}
/** Is there a wall between somebody and the wind? "from" is the direction the wind blows to. */
export function sheltered(e, dir) {
  const p = e.location;
  return !!safe(() => e.dimension.getBlockFromRay({ x: p.x, y: p.y + 0.6, z: p.z }, { x: -dir.x, y: 0, z: -dir.z }, { maxDistance: 4, includePassableBlocks: false }));
}
/** How much of a storm somebody feels: 1 outside, little behind a wall or under a roof, nothing under the ground. */
export function exposure(e, dir = undefined) {
  const cover = coverOf(e);
  if (cover === 3) return 0;
  let k = cover === 2 ? 0.25 : cover === 1 ? 0.8 : 1;
  if (dir && sheltered(e, dir)) k *= 0.35;
  return k;
}

/** Wind: pushes everything loose in one direction. Call it every "every" ticks. */
export function blow(dim, center, radius, dir, force, every = 4) {
  for (const e of movable(dim, center, radius)) {
    let k = exposure(e, dir);
    if (!k) continue;
    if (e.typeId === "minecraft:player") {
      if (e.isSneaking) k *= 0.45;
      if (e.isFlying) k *= 0.5;
    } else if (e.typeId === "minecraft:item") k *= 1.6;
    push(e, dir.x * force * every * k, 0, dir.z * force * every * k);
  }
}

/** What somebody wears on the head. */
export const headgear = (player) => safe(() => player.getComponent("minecraft:equippable")?.getEquipment("Head")?.typeId);
export const masked = (player) => headgear(player) === "rdp:gas_mask";
/** Pieces of leather clothing, 0 to 4. */
export function leatherOf(player) {
  const gear = safe(() => player.getComponent("minecraft:equippable"));
  let n = 0;
  if (gear) for (const slot of ["Head", "Chest", "Legs", "Feet"]) if (safe(() => gear.getEquipment(slot))?.typeId.startsWith("minecraft:leather_")) n++;
  return n;
}
/** Pieces of armour, 0 to 4. */
export function armourOf(player) {
  const gear = safe(() => player.getComponent("minecraft:equippable"));
  let n = 0;
  if (gear) for (const slot of ["Head", "Chest", "Legs", "Feet"]) if (safe(() => gear.getEquipment(slot))) n++;
  return n;
}
