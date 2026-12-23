// The gas mask wears out while it protects.
import { EquipmentSlot } from "@minecraft/server";
import { TOOL } from "../config.js";
import { sound } from "./fx.js";
import { masked, mortal } from "./people.js";
import { safe } from "./util.js";

/** @type {Map<string, number>} */
const used = new Map();
/** Counts ticks of protection. Returns true while a mask is worn. */
export function wearMask(player, points = 0, ticks = 0) {
  if (!masked(player)) return false;
  if (!mortal(player)) return true;
  let n = points;
  if (ticks) {
    const t = (used.get(player.id) ?? 0) + ticks;
    n += Math.floor(t / TOOL.maskWear);
    used.set(player.id, t % TOOL.maskWear);
  }
  if (n) safe(() => {
    const gear = player.getComponent("minecraft:equippable"), mask = gear.getEquipment(EquipmentSlot.Head), d = mask?.getComponent("minecraft:durability");
    if (!d) return;
    if (d.damage + n >= d.maxDurability) {
      gear.setEquipment(EquipmentSlot.Head, undefined);
      sound(player.dimension, "random.break", player.location, 1, 0.9);
      return;
    }
    d.damage += n;
    gear.setEquipment(EquipmentSlot.Head, mask);
  });
  return true;
}
