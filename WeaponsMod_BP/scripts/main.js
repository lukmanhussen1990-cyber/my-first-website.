import { world, system, EntityDamageCause } from "@minecraft/server";

const TICKS = 20; // ticks per second

// ---------------------------------------------------------------- helpers
function fx(dimension, particle, sound, location) {
  try {
    if (particle) dimension.spawnParticle(particle, location);
    if (sound) dimension.playSound(sound, location);
  } catch {
    // location is in an unloaded chunk: effects are cosmetic, so skip them
  }
}

// Mobs ignore damage for half a second after a hit, so bonus damage waits.
function delayedDamage(target, amount, source) {
  system.runTimeout(() => {
    if (!target.isValid() || !source.isValid()) return;
    target.applyDamage(amount, {
      cause: EntityDamageCause.magic,
      damagingEntity: source,
    });
  }, 11);
}

// ------------------------------------------------- effects when you hit a mob
const onHit = {
  "weapons:blaze_sword": (target) => {
    target.setOnFire(5, true);
  },
  "weapons:frost_blade": (target) => {
    target.addEffect("slowness", 4 * TICKS, { amplifier: 2 });
  },
  "weapons:thunder_hammer": (target, player) => {
    fx(target.dimension, "minecraft:electric_spark_particle", "item.trident.thunder", target.location);
    delayedDamage(target, 4, player);
  },
  "weapons:venom_dagger": (target) => {
    target.addEffect("poison", 5 * TICKS, { amplifier: 1 });
  },
  "weapons:shadow_scythe": (target) => {
    target.addEffect("wither", 4 * TICKS, { amplifier: 1 });
  },
  "weapons:arcane_blade": (target) => {
    target.addEffect("weakness", 5 * TICKS, { amplifier: 1 });
  },
};

world.afterEvents.entityHitEntity.subscribe(({ damagingEntity, hitEntity }) => {
  if (damagingEntity.typeId !== "minecraft:player" || !hitEntity.isValid()) return;
  const held = damagingEntity
    .getComponent("minecraft:equippable")
    ?.getEquipment("Mainhand");
  const effect = held && onHit[held.typeId];
  if (effect) effect(hitEntity, damagingEntity);
});

// ------------------------------------------- spells when you use the weapon
// Each spell returns true if it was cast (and so should start its cooldown).
const spells = {
  // Blast every hostile mob within 6 blocks
  "weapons:arcane_blade": {
    seconds: 5,
    cast(player) {
      const { dimension, location } = player;
      fx(dimension, "minecraft:knockback_roar_particle", "mob.evocation_illager.cast_spell", location);
      const mobs = dimension.getEntities({ location, maxDistance: 6, families: ["monster"] });
      for (const mob of mobs) {
        mob.applyDamage(8, { cause: EntityDamageCause.magic, damagingEntity: player });
        if (!mob.isValid()) continue;
        const dx = mob.location.x - location.x;
        const dz = mob.location.z - location.z;
        const length = Math.hypot(dx, dz) || 1;
        try {
          mob.applyKnockback(dx / length, dz / length, 1.5, 0.5);
        } catch {
          // some mobs cannot be knocked back
        }
      }
      return true;
    },
  },
  // Call lightning on what you are looking at, and heal yourself
  "weapons:celestial_staff": {
    seconds: 6,
    cast(player) {
      const mob = player.getEntitiesFromViewDirection({ maxDistance: 32 })[0]?.entity;
      const block = player.getBlockFromViewDirection({ maxDistance: 32 })?.block;
      const target = mob?.location ?? block?.location;
      if (!target) {
        player.onScreenDisplay.setActionBar("§eAim at a mob or block");
        return false;
      }
      const from = player.location;
      if (Math.hypot(target.x - from.x, target.y - from.y, target.z - from.z) < 6) {
        player.onScreenDisplay.setActionBar("§eToo close - lightning would hit you");
        return false;
      }
      player.dimension.spawnEntity("minecraft:lightning_bolt", target);
      player.addEffect("regeneration", 5 * TICKS, { amplifier: 1 });
      return true;
    },
  },
};

const readyAt = new Map(); // "playerId:itemId" -> tick when usable again

world.afterEvents.itemUse.subscribe(({ source, itemStack }) => {
  const spell = spells[itemStack.typeId];
  if (!spell) return;
  const key = `${source.id}:${itemStack.typeId}`;
  const wait = (readyAt.get(key) ?? 0) - system.currentTick;
  if (wait > 0) {
    source.onScreenDisplay.setActionBar(`§7Recharging: ${Math.ceil(wait / TICKS)}s`);
    return;
  }
  if (spell.cast(source)) readyAt.set(key, system.currentTick + spell.seconds * TICKS);
});

world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  for (const id of Object.keys(spells)) readyAt.delete(`${playerId}:${id}`);
});
