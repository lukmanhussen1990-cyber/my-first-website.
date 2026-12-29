// Small helpers shared by every weapon.
import { EntityDamageCause, EquipmentSlot, GameMode, system } from "@minecraft/server";

/**
 * @typedef {import("@minecraft/server").Vector3} Vector3
 * @typedef {import("@minecraft/server").Entity} Entity
 * @typedef {import("@minecraft/server").Player} Player
 * @typedef {import("@minecraft/server").Dimension} Dimension
 * @typedef {{
 *   use(player: Player): boolean | void,
 *   hit?(player: Player, mob: Entity): void,
 * }} Ability
 */

// Never hurt by an ability, even when the player aims straight at them.
const NEVER = new Set(["minecraft:player", "minecraft:armor_stand", "minecraft:npc"]);

// Also spared by abilities that hit an area, so a village survives a fireball.
const FRIENDLY = new Set([
  "minecraft:villager_v2",
  "minecraft:villager",
  "minecraft:wandering_trader",
  "minecraft:iron_golem",
  "minecraft:snow_golem",
  "minecraft:allay",
]);

/** @type {(a: Vector3, b: Vector3) => Vector3} */
export const add = (a, b) => ({ x: a.x + b.x, y: a.y + b.y, z: a.z + b.z });
/** @type {(a: Vector3, b: Vector3) => Vector3} */
export const sub = (a, b) => ({ x: a.x - b.x, y: a.y - b.y, z: a.z - b.z });
/** @type {(a: Vector3, n: number) => Vector3} */
export const scale = (a, n) => ({ x: a.x * n, y: a.y * n, z: a.z * n });
/** @type {(a: Vector3) => number} */
export const length = (a) => Math.hypot(a.x, a.y, a.z);
/** @type {(a: Vector3, b: Vector3) => number} */
export const distance = (a, b) => length(sub(a, b));

/**
 * Runs `fn`, ignoring errors from mobs that died or chunks that unloaded meanwhile.
 * @template T
 * @param {() => T} fn
 * @returns {T | undefined}
 */
export function attempt(fn) {
  try {
    return fn();
  } catch {
    return undefined;
  }
}

/**
 * Direction the player faces, flattened to the ground and always of length 1.
 * @param {Player} player
 */
export function flatFacing(player) {
  const view = player.getViewDirection();
  const len = Math.hypot(view.x, view.z);
  if (len > 0.001) return { x: view.x / len, z: view.z / len };
  const yaw = (player.getRotation().y * Math.PI) / 180;
  return { x: -Math.sin(yaw), z: Math.cos(yaw) };
}

/** @param {Entity} entity */
export function centre(entity) {
  const feet = entity.location;
  return { x: feet.x, y: (feet.y + entity.getHeadLocation().y) / 2, z: feet.z };
}

/** @param {Entity} entity */
export function canHurt(entity) {
  return (
    attempt(
      () =>
        entity.isValid() &&
        !NEVER.has(entity.typeId) &&
        entity.getComponent("minecraft:health") !== undefined &&
        entity.getComponent("minecraft:is_tamed") === undefined
    ) === true
  );
}

/**
 * Mobs an area ability may hit, nearest first.
 * @param {Dimension} dimension @param {Vector3} location @param {number} radius
 */
export function mobsNear(dimension, location, radius) {
  const found = attempt(() => dimension.getEntities({ location, maxDistance: radius })) ?? [];
  return found
    .filter((entity) => canHurt(entity) && !FRIENDLY.has(entity.typeId))
    .sort((a, b) => distance(a.location, location) - distance(b.location, location));
}

/**
 * True when someone a real lightning bolt must not hit is near `location`.
 * @param {Dimension} dimension @param {Vector3} location @param {number} radius
 */
export function bystanderNear(dimension, location, radius) {
  const found = attempt(() => dimension.getEntities({ location, maxDistance: radius })) ?? [];
  return found.some(
    (entity) =>
      entity.typeId === "minecraft:player" ||
      FRIENDLY.has(entity.typeId) ||
      attempt(() => entity.getComponent("minecraft:is_tamed")) !== undefined
  );
}

/** @param {Entity} entity @param {number} amount @param {Player} player */
export function hurt(entity, amount, player, cause = EntityDamageCause.entityAttack) {
  return attempt(() => entity.applyDamage(amount, { cause, damagingEntity: player })) === true;
}

/**
 * Pushes `entity` away from `from`.
 * @param {Entity} entity @param {Vector3} from @param {number} strength @param {number} lift
 */
export function push(entity, from, strength, lift) {
  attempt(() => {
    const dx = entity.location.x - from.x;
    const dz = entity.location.z - from.z;
    const len = Math.hypot(dx, dz) || 1;
    entity.applyKnockback(dx / len, dz / len, strength, lift);
  });
}

/** @param {Dimension} dimension @param {string} id @param {Vector3} location */
export function particle(dimension, id, location) {
  attempt(() => dimension.spawnParticle(id, location));
}

/** @param {Dimension} dimension @param {string} id @param {Vector3} from @param {Vector3} to @param {number} step */
export function line(dimension, id, from, to, step) {
  const gap = sub(to, from);
  const count = Math.max(1, Math.ceil(length(gap) / step));
  for (let i = 0; i <= count; i++) particle(dimension, id, add(from, scale(gap, i / count)));
}

/** @param {Dimension} dimension @param {string} id @param {Vector3} middle @param {number} radius @param {number} points */
export function ring(dimension, id, middle, radius, points) {
  for (let i = 0; i < points; i++) {
    const angle = (i / points) * Math.PI * 2;
    particle(dimension, id, {
      x: middle.x + Math.cos(angle) * radius,
      y: middle.y,
      z: middle.z + Math.sin(angle) * radius,
    });
  }
}

/** @param {Dimension} dimension @param {string} id @param {Vector3} location */
export function sound(dimension, id, location, volume = 1, pitch = 1) {
  attempt(() => dimension.playSound(id, location, { volume, pitch }));
}

/**
 * What the player is aiming at: the first wall and every hurtable mob in front of it.
 * @param {Player} player @param {number} range
 */
export function aim(player, range, includeLiquidBlocks = false) {
  const eye = player.getHeadLocation();
  const direction = player.getViewDirection();
  const wall = attempt(() =>
    player.getBlockFromViewDirection({ maxDistance: range, includePassableBlocks: false, includeLiquidBlocks })
  );
  const wallPoint = wall ? add(wall.block.location, wall.faceLocation) : undefined;
  const reach = wallPoint ? Math.min(range, distance(eye, wallPoint)) : range;
  const seen = attempt(() => player.getEntitiesFromViewDirection({ maxDistance: range })) ?? [];
  const mobs = seen
    .filter((hit) => hit.distance <= reach && canHurt(hit.entity))
    .sort((a, b) => a.distance - b.distance)
    .map((hit) => hit.entity);
  return { eye, direction, reach, mobs, hitWall: wallPoint !== undefined, end: add(eye, scale(direction, reach)) };
}

/** @param {Player} player */
export function isCreative(player) {
  return player.matches({ gameMode: GameMode.creative });
}

/**
 * The component that reads and changes what the player holds.
 * @param {Player} player
 */
export function hands(player) {
  return /** @type {import("@minecraft/server").EntityEquippableComponent | undefined} */ (
    player.getComponent("minecraft:equippable")
  );
}

/**
 * Wears the weapon in the main hand, respecting Unbreaking, and breaks it at zero.
 * @param {Player} player @param {string} typeId @param {number} cost
 */
export function wear(player, typeId, cost) {
  if (cost <= 0 || isCreative(player)) return;
  const equipment = hands(player);
  const item = equipment?.getEquipment(EquipmentSlot.Mainhand);
  if (!equipment || !item || item.typeId !== typeId) return;
  const durability = /** @type {import("@minecraft/server").ItemDurabilityComponent | undefined} */ (
    item.getComponent("minecraft:durability")
  );
  if (!durability) return;

  const enchants = /** @type {import("@minecraft/server").ItemEnchantableComponent | undefined} */ (
    item.getComponent("minecraft:enchantable")
  );
  const unbreaking = attempt(() => enchants?.getEnchantment("unbreaking")?.level) ?? 0;
  if (Math.random() > 1 / (unbreaking + 1)) return;

  const damage = durability.damage + cost;
  if (damage >= durability.maxDurability) {
    equipment.setEquipment(EquipmentSlot.Mainhand, undefined);
    sound(player.dimension, "random.break", player.location);
    return;
  }
  durability.damage = damage;
  equipment.setEquipment(EquipmentSlot.Mainhand, item);
}

/**
 * Takes one `typeId` from the inventory. Returns false when there is none.
 * @param {Player} player @param {string} typeId
 */
export function takeOne(player, typeId) {
  if (isCreative(player)) return true;
  const inventory = /** @type {import("@minecraft/server").EntityInventoryComponent | undefined} */ (
    player.getComponent("minecraft:inventory")
  );
  const bag = inventory?.container;
  if (!bag) return false;
  for (let slot = 0; slot < bag.size; slot++) {
    const stack = bag.getItem(slot);
    if (stack?.typeId !== typeId) continue;
    if (stack.amount > 1) {
      stack.amount -= 1;
      bag.setItem(slot, stack);
    } else {
      bag.setItem(slot, undefined);
    }
    return true;
  }
  return false;
}

/** @param {number} ticks @param {() => void} fn */
export function later(ticks, fn) {
  system.runTimeout(() => attempt(fn), ticks);
}
