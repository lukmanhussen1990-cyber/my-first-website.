// The two magical weapons.
import { EntityDamageCause, system } from "@minecraft/server";
import * as u from "./util.js";

// ---------------------------------------------------------------- Inferno Staff

const FIREBALL_RANGE = 36;
const FIREBALL_STEP = 0.8; // blocks per check
const FIREBALL_CHECKS_PER_TICK = 2;
const BLAST_RADIUS = 3.5;

/** @param {import("./util.js").Entity} mob @param {import("./util.js").Vector3} point */
function touches(mob, point) {
  return (
    u.attempt(() => {
      const feet = mob.location;
      const eyes = mob.getHeadLocation().y;
      const halfWidth = Math.max(1.1, (eyes - feet.y) * 0.8); // tall mobs are wide too
      const near = Math.hypot(feet.x - point.x, feet.z - point.z) <= halfWidth;
      return near && point.y >= feet.y - 0.4 && point.y <= eyes + 0.6;
    }) === true
  );
}

/** @param {import("./util.js").Player} player @param {import("./util.js").Dimension} dimension @param {import("./util.js").Vector3} point */
function burst(player, dimension, point) {
  u.particle(dimension, "arsenal:fire_burst", point);
  u.particle(dimension, "arsenal:smoke_puff", point);
  u.sound(dimension, "random.explode", point, 1, 1.2);
  for (const mob of u.mobsNear(dimension, point, BLAST_RADIUS)) {
    const nearness = 1 - Math.min(1, u.distance(mob.location, point) / BLAST_RADIUS);
    u.hurt(mob, Math.round(8 + 6 * nearness), player, EntityDamageCause.magic);
    u.attempt(() => mob.setOnFire(5, true));
    u.push(mob, point, 0.5, 0.3);
  }
}

/** @type {import("./util.js").Ability} */
const infernoStaff = {
  hit(_player, mob) {
    mob.setOnFire(4, true);
  },
  use(player) {
    const { eye, direction, reach } = u.aim(player, FIREBALL_RANGE, true);
    const dimension = player.dimension;
    u.sound(dimension, "mob.blaze.shoot", eye);

    let travelled = Math.min(1, reach);
    const flight = system.runInterval(() => {
      for (let i = 0; i < FIREBALL_CHECKS_PER_TICK; i++) {
        const point = u.add(eye, u.scale(direction, travelled));
        const struck = u.mobsNear(dimension, point, 4).some((mob) => touches(mob, point));
        if (struck || travelled >= reach) {
          system.clearRun(flight);
          burst(player, dimension, point);
          return;
        }
        u.particle(dimension, "arsenal:ember_trail", point);
        travelled = Math.min(reach, travelled + FIREBALL_STEP);
      }
    }, 1);
  },
};

// ------------------------------------------------------------ Stormcaller Blade

const STORM_RANGE = 40;
const CHAIN_RADIUS = 7;
const CHAIN_TARGETS = 3;

/** @param {import("./util.js").Dimension} dimension @param {import("./util.js").Vector3} middle */
function firesAround(dimension, middle) {
  const fires = new Map();
  for (let x = -3; x <= 3; x++) {
    for (let y = -1; y <= 2; y++) {
      for (let z = -3; z <= 3; z++) {
        const block = u.attempt(() => dimension.getBlock(u.add(middle, { x, y, z })));
        if (block?.typeId === "minecraft:fire") {
          const at = block.location;
          fires.set(`${at.x},${at.y},${at.z}`, block);
        }
      }
    }
  }
  return fires;
}

/**
 * A real lightning bolt whose fires are put out, so it does not burn houses or forests.
 * @param {import("./util.js").Dimension} dimension @param {import("./util.js").Vector3} point
 */
function realBolt(dimension, point) {
  const before = firesAround(dimension, point);
  u.attempt(() => dimension.spawnEntity("minecraft:lightning_bolt", point));
  for (const ticks of [2, 6, 12]) {
    u.later(ticks, () => {
      for (const [key, block] of firesAround(dimension, point)) {
        if (!before.has(key)) u.attempt(() => block.setType("minecraft:air"));
      }
    });
  }
}

/**
 * Arcs from one mob to the next nearest ones and adds them to `already`.
 * @param {import("./util.js").Player} player @param {import("./util.js").Entity} from @param {Set<string>} already
 * @param {number} count @param {number} damage
 */
function chain(player, from, already, count, damage) {
  const start = u.centre(from);
  const dimension = from.dimension;
  const next = u
    .mobsNear(dimension, from.location, CHAIN_RADIUS)
    .filter((mob) => !already.has(mob.id))
    .slice(0, count);
  for (const mob of next) {
    already.add(mob.id);
    u.line(dimension, "arsenal:spark_point", start, u.centre(mob), 0.5);
    u.hurt(mob, damage, player, EntityDamageCause.magic);
  }
}

/** @type {import("./util.js").Ability} */
const stormBlade = {
  hit(player, mob) {
    u.particle(mob.dimension, "arsenal:spark_burst", u.centre(mob));
    if (Math.random() < 0.3) chain(player, mob, new Set([mob.id]), 1, 5);
  },
  use(player) {
    const { eye, mobs, hitWall, end } = u.aim(player, STORM_RANGE);
    const target = mobs[0];
    if (!target && !hitWall) {
      player.onScreenDisplay.setActionBar("§bAim at a mob or a block to call lightning");
      return false;
    }
    const dimension = player.dimension;
    const point = target ? { ...target.location } : end;

    u.line(dimension, "arsenal:spark_point", u.add(point, { x: 0, y: 12, z: 0 }), point, 0.6);
    u.particle(dimension, "arsenal:spark_burst", point);
    u.sound(dimension, "item.trident.thunder", point, 2, 1);
    u.sound(dimension, "random.explode", eye, 0.3, 1.6);

    // Damage first: a creeper dies from this instead of being charged by the bolt.
    const already = new Set();
    if (target) {
      already.add(target.id);
      chain(player, target, already, CHAIN_TARGETS, 9);
      u.hurt(target, 20, player, EntityDamageCause.magic);
    } else {
      for (const mob of u.mobsNear(dimension, point, 3)) {
        u.hurt(mob, 12, player, EntityDamageCause.magic);
      }
    }
    if (!u.bystanderNear(dimension, point, 6)) realBolt(dimension, point);
  },
};

export const MAGICAL = {
  "arsenal:inferno_staff": { ability: infernoStaff, cooldown: 30, wear: 1 },
  "arsenal:storm_blade": { ability: stormBlade, cooldown: 100, wear: 2 },
};
