// Max Wallop - connects the game's events to the add-on.
import { EntityInitializationCause, EquipmentSlot, system, world } from '@minecraft/server';
import { HANDBOOK, openHandbook, welcome } from './handbook.js';
import { stepFlights } from './launch.js';
import { landed, meet, remember, talk, think } from './max.js';
import { busyWith, buttonMove, forget, GLOVES, press, rechargeLeft, tap } from './moves.js';
import { settings } from './settings.js';
import { refreshSuit, watchFall } from './suit.js';
import { MAX, PLAYER } from './targets.js';
import { runTasks } from './tasks.js';

/** @typedef {import('@minecraft/server').Player} Player */

/** @param {Player} player */
const holdsGloves = (player) => player.getComponent('minecraft:equippable')?.getEquipment(EquipmentSlot.Mainhand)?.typeId === GLOVES;

world.afterEvents.entityHitEntity.subscribe(({ damagingEntity: who, hitEntity: target }) => {
  if (!who.isValid || !target.isValid) return;
  if (who.typeId === PLAYER) {
    if (holdsGloves(/** @type {Player} */ (who))) tap(/** @type {Player} */ (who), target);
  } else if (who.typeId === MAX) {
    landed(who, target);
  }
});

world.afterEvents.itemUse.subscribe(({ source, itemStack }) => {
  if (itemStack.typeId === GLOVES) press(source);
  else if (itemStack.typeId === HANDBOOK) openHandbook(source);
});

world.afterEvents.playerInteractWithEntity.subscribe(({ player, target }) => {
  if (target.typeId === MAX) talk(player, target);
});

world.afterEvents.entitySpawn.subscribe(({ entity, cause }) => {
  if (!entity.isValid || entity.typeId !== MAX) return;
  if (cause === EntityInitializationCause.Loaded) remember(entity);
  else meet(entity);
});
world.afterEvents.entityLoad.subscribe(({ entity }) => {
  if (entity.isValid && entity.typeId === MAX) remember(entity);
});

world.afterEvents.playerSpawn.subscribe(({ player, initialSpawn }) => {
  if (!initialSpawn) return;
  player.camera.clear();                       // in case the game closed during the movie camera
  system.runTimeout(() => { if (player.isValid) welcome(player); }, 40);
});
world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  forget(playerId);
  shown.delete(playerId);
});

const NAMES = {
  storm: '§fPunch button: §bPUNCH STORM', rush: '§fPunch button: §bRUSH PUNCH', slam: '§fPunch button: §bMETEOR SLAM',
  all_effort: '§fPunch button: §6§lALL-EFFORT PUNCH',
};
/** @type {Map<string, string>} */
const shown = new Map();

/** Say which punch the button will do, but only when that changes. @param {Player} player */
function hint(player) {
  const move = holdsGloves(player) ? buttonMove(player) : '';
  if (busyWith(player) || move === 'slam' || shown.get(player.id) === move) return;
  shown.set(player.id, move);
  if (!move || !settings().hints) return;
  const wait = move === 'all_effort' ? rechargeLeft(player) : 0;
  player.onScreenDisplay.setActionBar(wait ? `§7All-Effort Punch is recharging: §f${Math.ceil(wait / 20)} s` : NAMES[move]);
}

world.afterEvents.worldLoad.subscribe(() => {
  for (const id of ['overworld', 'nether', 'the_end']) {
    for (const max of world.getDimension(id).getEntities({ type: MAX })) remember(max);
  }
  system.runInterval(() => {
    runTasks();
    stepFlights();
    const tick = system.currentTick, players = world.getAllPlayers();
    for (const player of players) {
      watchFall(player);
      if (tick % 10 === 0) refreshSuit(player);
      if (tick % 5 === 0) hint(player);
    }
    if (tick % 10 === 5) think();
  }, 1);
});
