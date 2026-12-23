// What happens when an item is used, eaten or drunk.
import { EntityComponentTypes, EquipmentSlot, system, world } from "@minecraft/server";
import { CATCH, RULES } from "./config.js";
import { settings } from "./core/settings.js";
import { KINDS } from "./core/disaster.js";
import { chance, safe } from "./core/util.js";
import { mortal } from "./core/people.js";
import { sound } from "./core/fx.js";
import { launch, openBook, restoreForm, startForm, useCalm } from "./ui/book.js";
import { useRadio } from "./disasters/nature.js";
import { bloodTest, pills, serum, surgery, tea, tweezers } from "./parasite/cures.js";
import { ate, infect } from "./parasite/infection.js";

/** Where a disaster starts: the block somebody looks at, or a place in front of them when they look at the sky. */
export function targetOf(player) {
  const hit = safe(() => player.getBlockFromViewDirection({ maxDistance: RULES.reach, includeLiquidBlocks: true }));
  if (hit) return hit.block.location;
  const from = player.location, look = player.getViewDirection(), l = Math.hypot(look.x, look.z) || 1;
  return { x: Math.floor(from.x + (look.x / l) * RULES.skyReach), y: Math.floor(from.y), z: Math.floor(from.z + (look.z / l) * RULES.skyReach) };
}

/** Takes one item away in survival: from the hand, or from the bag if the player has switched slots. */
export function useUp(player, id) {
  if (!mortal(player)) return true;
  const box = player.getComponent(EntityComponentTypes.Inventory)?.container;
  if (!box) return false;
  for (const i of [player.selectedSlotIndex, ...Array(box.size).keys()]) {
    const item = box.getItem(i);
    if (item?.typeId !== id) continue;
    if (item.amount > 1) { item.amount--; box.setItem(i, item); } else box.setItem(i, undefined);
    return true;
  }
  return false;
}
/** Tools with a limited life. */
function wear(player, id) {
  if (!mortal(player)) return;
  const gear = player.getComponent("minecraft:equippable"), item = gear?.getEquipment(EquipmentSlot.Mainhand), d = item?.getComponent("minecraft:durability");
  if (item?.typeId !== id || !d) return;
  if (d.damage + 1 >= d.maxDurability) { gear.setEquipment(EquipmentSlot.Mainhand, undefined); sound(player.dimension, "random.break", player.location); return; }
  d.damage++;
  gear.setEquipment(EquipmentSlot.Mainhand, item);
}

/** @type {Map<string, number>} */
const cooling = new Map();
const TOOLS = {
  "rdp:control_book": (p) => { openBook(p, targetOf); },
  "rdp:calm_stone": (p) => useCalm(p),
  "rdp:restore_land": (p) => { restoreForm(p); },
  "rdp:weather_radio": (p) => useRadio(p),
  "rdp:tweezers": (p) => { if (tweezers(p)) wear(p, "rdp:tweezers"); },
  "rdp:surgery_kit": (p, tick) => surgery(p, tick, () => useUp(p, "rdp:surgery_kit")),
  "rdp:blood_test": (p) => { if (bloodTest(p)) useUp(p, "rdp:blood_test"); },
};
function use({ source, itemStack }) {
  const id = itemStack.typeId;
  if (!id.startsWith("rdp:")) return;
  const tick = system.currentTick, kind = id.slice(4).replace(/_item$/, "");
  if (KINDS[kind] && id.endsWith("_item")) {
    if ((cooling.get(source.id) ?? 0) > tick) return;
    cooling.set(source.id, tick + RULES.cooldown * 20);
    const at = targetOf(source), paid = () => useUp(source, id);
    if (source.isSneaking) startForm(source, kind, at, paid);
    else launch(source, kind, at, { power: settings.strength, warn: "real", breaking: settings.breakBlocks }, paid);
    return;
  }
  const tool = TOOLS[id];
  if (!tool || (cooling.get(source.id + id) ?? 0) > tick) return;
  cooling.set(source.id + id, tick + 10);
  tool(source, tick);
}

const RAW = /^minecraft:(beef|porkchop|mutton|chicken|rabbit|cod|salmon)$/;
/** Finished eating or drinking: medicine, and food that may carry something. */
function finished({ source, itemStack }) {
  const id = itemStack.typeId;
  if (id === "rdp:bitter_tea") tea(source);
  else if (id === "rdp:worm_pills") pills(source);
  else if (id === "rdp:serum") serum(source);
  const food = itemStack.getComponent("minecraft:food");
  if (food?.nutrition) ate(source, food.nutrition);
  const risk = RAW.test(id) ? CATCH.rawMeat : id === "minecraft:rotten_flesh" ? CATCH.rottenFlesh : id === "rdp:infected_meat" ? CATCH.infectedMeat : 0;
  if (risk && chance(risk)) infect(source, "food");
}

export function watchItems() {
  world.afterEvents.itemUse.subscribe((e) => {
    try {
      use(e);
    } catch (err) {
      console.warn(`[RDP] item ${e.itemStack?.typeId}: ${err}\n${err?.stack ?? ""}`);
    }
  });
  world.afterEvents.itemCompleteUse.subscribe((e) => {
    try {
      finished(e);
    } catch (err) {
      console.warn(`[RDP] eating ${e.itemStack?.typeId}: ${err}\n${err?.stack ?? ""}`);
    }
  });
}
