// The seven realistic weapons.
// use(player) runs from the touch button or right click. Return false to cancel (no cooldown, no wear).
// hit(player, mob) runs after a normal melee hit.
import { system } from "@minecraft/server";
import * as u from "./util.js";

/** Ids of mobs that are bleeding now, so the effect does not stack. */
const bleeding = new Set();

/** @param {import("./util.js").Player} player @param {import("./util.js").Entity} mob */
function bleed(player, mob) {
  if (bleeding.has(mob.id)) return;
  const id = mob.id;
  bleeding.add(id);
  // The first pulse waits a second, so it lands after the mob's short immunity from the axe hit.
  for (const ticks of [20, 40, 60]) {
    u.later(ticks, () => {
      if (!u.canHurt(mob)) return;
      u.particle(mob.dimension, "arsenal:blood_drop", u.centre(mob));
      u.hurt(mob, 1, player);
    });
  }
  system.runTimeout(() => bleeding.delete(id), 61);
}

/** @type {import("./util.js").Ability} */
const longsword = {
  use(player) {
    player.addEffect("resistance", 60, { amplifier: 2, showParticles: false });
    const chest = u.centre(player);
    u.ring(player.dimension, "arsenal:steel_spark", chest, 1, 10);
    u.sound(player.dimension, "item.shield.block", chest, 1, 0.9);
    for (const mob of u.mobsNear(player.dimension, player.location, 2.5)) {
      u.push(mob, player.location, 0.8, 0.2);
    }
  },
};

/** @type {import("./util.js").Ability} */
const katana = {
  use(player) {
    const { x, z } = u.flatFacing(player);
    player.applyKnockback(x, z, 2.2, 0.2);
    u.sound(player.dimension, "item.trident.throw", player.location, 1, 1.4);
    const cut = new Set();
    for (let ticks = 1; ticks <= 7; ticks++) {
      u.later(ticks, () => {
        const chest = u.centre(player);
        u.particle(player.dimension, "arsenal:steel_spark", chest);
        for (const mob of u.mobsNear(player.dimension, player.location, 2.4)) {
          if (cut.has(mob.id)) continue;
          cut.add(mob.id);
          u.particle(player.dimension, "arsenal:blood_drop", u.centre(mob));
          u.hurt(mob, 9, player);
        }
      });
    }
  },
};

/** @type {import("./util.js").Ability} */
const battleAxe = {
  hit: bleed,
  use(player) {
    const waist = u.centre(player);
    u.ring(player.dimension, "arsenal:steel_spark", waist, 2.6, 16);
    u.sound(player.dimension, "item.trident.riptide_1", waist, 0.8, 1.3);
    for (const mob of u.mobsNear(player.dimension, player.location, 3.8)) {
      u.hurt(mob, 10, player);
      u.push(mob, player.location, 0.9, 0.25);
      bleed(player, mob);
    }
  },
};

/** @type {import("./util.js").Ability} */
const warHammer = {
  hit(player, mob) {
    u.push(mob, player.location, 1.4, 0.35);
    mob.addEffect("slowness", 40, { amplifier: 1 });
  },
  use(player) {
    const { x, z } = u.flatFacing(player);
    const ground = u.add(player.location, { x: x * 1.5, y: 0.2, z: z * 1.5 });
    u.particle(player.dimension, "arsenal:smoke_puff", ground);
    for (const [ticks, radius] of [[1, 1.5], [3, 3], [5, 4.5]]) {
      u.later(ticks, () => u.ring(player.dimension, "arsenal:smoke_puff", ground, radius, 6 + radius * 2));
    }
    u.sound(player.dimension, "random.anvil_land", ground, 0.7, 0.6);
    u.sound(player.dimension, "random.explode", ground, 0.5, 0.7);
    for (const mob of u.mobsNear(player.dimension, ground, 5)) {
      const nearness = 1 - u.distance(mob.location, ground) / 5;
      u.hurt(mob, Math.round(6 + 6 * nearness), player);
      u.push(mob, ground, 0.6, 0.65);
      u.attempt(() => mob.addEffect("slowness", 60, { amplifier: 1 }));
    }
  },
};

/** @type {import("./util.js").Ability} */
const spear = {
  use(player) {
    const { eye, direction, mobs, end } = u.aim(player, 7);
    u.line(player.dimension, "arsenal:steel_spark", u.add(eye, u.scale(direction, 1.5)), end, 0.8);
    u.sound(player.dimension, "item.trident.throw", eye, 1, 0.9);
    for (const mob of mobs) {
      u.particle(player.dimension, "arsenal:blood_drop", u.centre(mob));
      u.hurt(mob, 10, player);
    }
  },
};

/** @type {import("./util.js").Ability} */
const dagger = {
  hit(_player, mob) {
    mob.addEffect("poison", 80, { amplifier: 1 });
  },
  use(player) {
    player.addEffect("invisibility", 80, { showParticles: false });
    player.addEffect("speed", 80, { amplifier: 1, showParticles: false });
    player.addEffect("strength", 80, { amplifier: 1, showParticles: false });
    u.ring(player.dimension, "arsenal:smoke_puff", u.centre(player), 0.6, 6);
    u.sound(player.dimension, "mob.endermen.portal", player.location, 0.6, 1.5);
  },
};

/** @type {import("./util.js").Ability} */
const flintlock = {
  use(player) {
    if (!u.takeOne(player, "arsenal:musket_ball")) {
      player.onScreenDisplay.setActionBar("§cNo Musket Balls!§r Craft: 4 iron nuggets around 1 gunpowder");
      u.sound(player.dimension, "random.click", player.location, 1, 1.4);
      return false;
    }
    const { eye, direction, mobs, end } = u.aim(player, 40);
    const target = mobs[0];
    const muzzle = u.add(eye, u.add(u.scale(direction, 1.2), { x: 0, y: -0.25, z: 0 }));
    u.particle(player.dimension, "arsenal:ember_trail", muzzle);
    u.particle(player.dimension, "arsenal:smoke_puff", muzzle);
    u.sound(player.dimension, "random.explode", eye, 0.8, 1.9);
    u.line(player.dimension, "arsenal:steel_spark", muzzle, target ? u.centre(target) : end, 2);
    if (target) {
      u.particle(player.dimension, "arsenal:blood_drop", u.centre(target));
      u.hurt(target, 16, player);
    } else {
      u.particle(player.dimension, "arsenal:smoke_puff", end);
    }
    u.later(40, () => u.sound(player.dimension, "random.click", player.location, 0.8, 0.8));
  },
};

export const REALISTIC = {
  "arsenal:longsword": { ability: longsword, cooldown: 160, wear: 1 },
  "arsenal:katana": { ability: katana, cooldown: 80, wear: 2 },
  "arsenal:battle_axe": { ability: battleAxe, cooldown: 120, wear: 3 },
  "arsenal:war_hammer": { ability: warHammer, cooldown: 160, wear: 3 },
  "arsenal:spear": { ability: spear, cooldown: 60, wear: 1 },
  "arsenal:dagger": { ability: dagger, cooldown: 240, wear: 1 },
  "arsenal:flintlock": { ability: flintlock, cooldown: 50, wear: 1 },
};
