// Arsenal: Weapons & Magic. Connects game events to the weapon abilities.
import { EquipmentSlot, Player, system, world } from "@minecraft/server";
import { REALISTIC } from "./realistic.js";
import { MAGICAL } from "./magical.js";
import { attempt, canHurt, hands, wear } from "./util.js";

/** @type {Record<string, { ability: import("./util.js").Ability, cooldown: number, wear: number }>} */
const WEAPONS = { ...REALISTIC, ...MAGICAL };

// "playerId weaponId" -> tick when the ability is ready again. The item's own cooldown component
// starts before this script runs, so it cannot tell a fresh use from a blocked one.
const readyAt = new Map();

/** @param {string} weaponId @param {unknown} error */
function report(weaponId, error) {
  console.warn(`[Arsenal] ${weaponId}: ${error}`);
}

world.afterEvents.itemUse.subscribe(({ source: player, itemStack }) => {
  const weapon = WEAPONS[itemStack.typeId];
  if (!weapon) return;

  const key = `${player.id} ${itemStack.typeId}`;
  const wait = (readyAt.get(key) ?? 0) - system.currentTick;
  if (wait > 0) {
    player.onScreenDisplay.setActionBar(`§7Ready in ${(wait / 20).toFixed(1)}s`);
    return;
  }
  try {
    if (weapon.ability.use(player) === false) return;
    readyAt.set(key, system.currentTick + weapon.cooldown);
    player.startItemCooldown(itemStack.typeId.replace(":", "_"), weapon.cooldown);
    wear(player, itemStack.typeId, weapon.wear);
  } catch (error) {
    report(itemStack.typeId, error);
  }
});

world.afterEvents.entityHitEntity.subscribe(({ damagingEntity, hitEntity }) => {
  if (!(damagingEntity instanceof Player)) return;
  const held = attempt(() => hands(damagingEntity)?.getEquipment(EquipmentSlot.Mainhand));
  const hit = held && WEAPONS[held.typeId]?.ability.hit;
  if (!hit || !canHurt(hitEntity)) return;
  try {
    hit(damagingEntity, hitEntity);
  } catch (error) {
    report(held.typeId, error);
  }
});

world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  for (const key of readyAt.keys()) {
    if (key.startsWith(`${playerId} `)) readyAt.delete(key);
  }
});
