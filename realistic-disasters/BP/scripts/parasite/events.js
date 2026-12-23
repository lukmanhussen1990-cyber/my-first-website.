// Everything the parasite listens to: hits, deaths, eating places, beds, villagers, and the slow checks of the world.
import { EntityInitializationCause, system, world } from "@minecraft/server";
import { CATCH } from "../config.js";
import { settings } from "../core/settings.js";
import { HUD, show } from "../core/hud.js";
import { armourOf, mortal } from "../core/people.js";
import { biomeAt } from "../core/ground.js";
import { chance, safe, tr } from "../core/util.js";
import { sound } from "../core/fx.js";
import { running } from "../core/disaster.js";
import { ADULT_ID, forgetNoise, hitInside, loud, releasePrey, tickAdults } from "./adult.js";
import { hostDied, isHost, tickHosts } from "./hosts.js";
import { infect, playerDied, stageOf, tickInfection } from "./infection.js";
import { LARVA_ID, larvaDied, releaseLarvae, tickLarvae } from "./larva.js";
import { tickSurgery } from "./cures.js";
import { EGGS, FLESH, THREADS, burnNest, tickSpores, tickWildNests } from "./nest.js";

const FIRE = /^(fire|fireTick|lava|campfire|soulCampfire|magma)$/;
const NEST = [FLESH, EGGS, THREADS];

export function watchParasite() {
  const { afterEvents: after, beforeEvents: before } = world;
  after.entityDie.subscribe(({ deadEntity: e, damageSource }) => {
    if (e.typeId === "minecraft:player") { releasePrey(e); safe(() => playerDied(/** @type {any} */ (e))); }
    else if (e.typeId === LARVA_ID) larvaDied(e);
    else if (e.isValid) safe(() => hostDied(e, FIRE.test(damageSource.cause) || e.hasComponent("minecraft:onfire")));
  });
  after.entityHitEntity.subscribe(({ damagingEntity: a, hitEntity: b }) => {
    if (!a.isValid || !b.isValid) return;
    if (a.typeId === "minecraft:player") {
      loud(a);
      if (b.typeId === ADULT_ID) hitInside(b, a);
      return;
    }
    // A bite or a blow of an infected animal can pass the worm on.
    if (b.typeId === "minecraft:player" && isHost(a) && chance(CATCH.mobHit * (armourOf(b) === 4 ? CATCH.armourFactor : 1))) infect(/** @type {any} */ (b), "host");
  });
  after.entityHitBlock.subscribe(({ damagingEntity: a }) => { if (a.typeId === "minecraft:player") loud(a); });
  after.playerPlaceBlock.subscribe(({ player }) => loud(player));
  after.playerBreakBlock.subscribe(({ player, block, brokenBlockPermutation }) => {
    loud(player);
    const id = brokenBlockPermutation.type.id;
    if (id === EGGS && chance(0.4)) releaseLarvae(block.dimension, { x: block.x + 0.5, y: block.y + 0.2, z: block.z + 0.5 }, 1);
    if (NEST.includes(id)) sound(block.dimension, "rdp.worm.squish", block.location, 0.8, 0.9);
  });
  after.playerInteractWithBlock.subscribe(({ block, itemStack }) => {
    if (itemStack && /flint_and_steel|fire_charge/.test(itemStack.typeId) && NEST.includes(block.typeId)) burnNest(block.dimension, block.location);
  });
  // From stage 3 on villagers refuse to trade, from stage 4 on there is no sleep.
  before.playerInteractWithEntity.subscribe((e) => {
    if (!/villager|wandering_trader/.test(e.target.typeId) || stageOf(e.player) < 3) return;
    e.cancel = true;
    const { player, target } = e;
    system.run(() => { show(player, "note", tr("rdp.body.villager"), HUD.body, 2.5); sound(player.dimension, "mob.villager.no", target.location, 1, 0.9); });
  });
  before.playerInteractWithBlock.subscribe((e) => {
    if (!/bed$/.test(e.block.typeId) || stageOf(e.player) < 4 || e.player.isSneaking) return;
    e.cancel = true;
    if (e.isFirstEvent) { const { player } = e; system.run(() => show(player, "note", tr("rdp.body.sleep"), HUD.body, 3)); }
  });
  // Larvae that nature has made disappear again when the parasites are switched off.
  after.entitySpawn.subscribe(({ entity, cause }) => {
    if (settings.parasites || cause !== EntityInitializationCause.Spawned || !entity.isValid || entity.typeId !== LARVA_ID) return;
    if (safe(() => entity.dimension.getPlayers({ location: entity.location, maxDistance: 8 }).length)) return; // somebody used a spawn item
    safe(() => entity.remove());
  });
}

/** Swimming in a swamp or in flood water with less than half of the health. */
function dirtyWater() {
  for (const p of world.getAllPlayers()) {
    if (!p.isInWater || !(mortal(p) || settings.creativeInfection)) continue;
    const h = p.getComponent("minecraft:health");
    if (!h || h.currentValue >= h.effectiveMax / 2) continue;
    if (running.some((d) => /** @type {any} */ (d).flooded?.(p.location))) { if (chance(CATCH.water)) infect(p, "water"); continue; }
    if (!chance(CATCH.water)) continue;
    biomeAt(p.dimension, p.location, (land) => { if (land === "swamp" && p.isValid) infect(p, "water"); });
  }
}

export function tickParasite(tick) {
  tickLarvae(tick);
  tickInfection(tick);
  tickSurgery(tick);
  tickAdults(tick);
  if (tick % 20 === 0) tickHosts(tick);
  if (tick % (CATCH.sporesEvery * 20) === 100) tickSpores();
  if (tick % (CATCH.waterEvery * 20) === 0) dirtyWater();
  if (tick % 600 === 300) tickWildNests();
}
export { forgetNoise };
