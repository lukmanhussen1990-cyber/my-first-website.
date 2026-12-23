// Realistic Disasters and Parasite. This file only starts things.
import { CommandPermissionLevel, system, world } from "@minecraft/server";
import { NEST } from "./config.js";
import { beginTick, speed } from "./core/speed.js";
import { loadSettings } from "./core/settings.js";
import { prepareBlocks } from "./core/blocks.js";
import { job, pumpJobs } from "./core/jobs.js";
import { forget as forgetHud, tickHud } from "./core/hud.js";
import { cleanPlayer, sweep, unlockAll, watchLeftovers } from "./core/cleanup.js";
import { calm, tickDisasters, watchWeather } from "./core/disaster.js";
import { tickDebris } from "./core/debris.js";
import { tickFlames } from "./core/flames.js";
import { clearSenses, forgetSenses, tickSenses } from "./core/senses.js";
import { forgetPresses, tickPresses } from "./core/presses.js";
import { noteDeath, watchLitter } from "./core/litter.js";
import { safe } from "./core/util.js";
import { tickNatural, tickRadio } from "./disasters/nature.js";
import "./disasters/index.js";
import { registerBlocks } from "./world/blocks.js";
import { repairWater } from "./disasters/water.js";
import { watchItems } from "./items.js";
import { forgetNoise, tickParasite, watchParasite } from "./parasite/events.js";
import { forgetInfection, loadInfection, saveInfection } from "./parasite/infection.js";

system.beforeEvents.startup.subscribe((start) => {
  registerBlocks(start.blockComponentRegistry, NEST);
  start.customCommandRegistry.registerCommand(
    { name: "rdp:calm", description: "Stops every disaster and clears weather, fog and shaking", permissionLevel: CommandPermissionLevel.GameDirectors, cheatsRequired: false },
    () => { system.run(() => calm()); return { status: 0 }; },
  );
});

/** A part of the tick that fails must not stop the others. */
function part(name, run, tick) {
  const start = Date.now();
  try {
    run(tick);
  } catch (e) {
    console.warn(`[RDP] ${name}: ${e}\n${e?.stack ?? ""}`);
  }
  const ms = Date.now() - start;
  if (ms > (speed.parts[name] ?? 0)) speed.parts[name] = ms;
}
function everyTick() {
  const tick = system.currentTick;
  beginTick(tick);
  part("presses", tickPresses, tick);
  part("disasters", tickDisasters, tick);
  part("debris", tickDebris, tick);
  part("parasite", tickParasite, tick);
  if (tick % 10 === 0) part("radio", tickRadio, tick);
  if (tick % 10 === 5) part("flames", tickFlames, tick);
  if (tick % 100 === 50) part("nature", tickNatural, tick);
  part("senses", tickSenses, tick);
  part("hud", tickHud, tick);
  speed.used = Date.now() - speed.start;
  part("jobs", pumpJobs, tick);
  speed.most.ms = Math.max(speed.most.ms, Date.now() - speed.start);
}

world.afterEvents.worldLoad.subscribe(() => {
  loadSettings();
  sweep(); // leftovers of a visit that ended in the middle of something
  repairWater();
  watchLeftovers();
  watchWeather();
  watchLitter();
  watchItems();
  watchParasite();
  for (const p of world.getAllPlayers()) enter(p);
  job(prepareBlocks(), "start");
  system.runInterval(everyTick, 1);
});

function enter(player) {
  cleanPlayer(player);
  loadInfection(player);
}
world.afterEvents.playerSpawn.subscribe(({ player, initialSpawn }) => {
  if (initialSpawn) enter(player);
  else { unlockAll(player); clearSenses(player); }
});
world.afterEvents.entityDie.subscribe(({ deadEntity }) => {
  if (deadEntity.typeId !== "minecraft:player") return;
  noteDeath(deadEntity.location);
  clearSenses(/** @type {any} */ (deadEntity));
}, { entityTypes: ["minecraft:player"] });
world.beforeEvents.playerLeave.subscribe(({ player }) => { safe(() => saveInfection(player)); });
world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  forgetHud(playerId);
  forgetSenses(playerId);
  forgetPresses(playerId);
  forgetNoise(playerId);
  forgetInfection(playerId);
});
