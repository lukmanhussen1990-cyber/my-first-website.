// Bonus for wearing the whole suit: faster, higher jumps, and hero landings instead of fall damage.
import { EquipmentSlot, world } from '@minecraft/server';
import { fx, groundTint, shake, sound } from './fx.js';
import { flat, shift } from './vec.js';

/** @typedef {import('@minecraft/server').Player} Player */
const SUIT = { [EquipmentSlot.Head]: 'hero_hair', [EquipmentSlot.Chest]: 'hero_jacket', [EquipmentSlot.Legs]: 'hero_pants', [EquipmentSlot.Feet]: 'hero_boots' };
/** @type {Map<string, {y: number, ready: boolean}>} */
const falls = new Map();
/** @type {Set<string>} */
const wearing = new Set();

/** @param {Player} player */
export function wearsSuit(player) {
  const worn = player.getComponent('minecraft:equippable');
  return !!worn && Object.entries(SUIT).every(([slot, id]) => worn.getEquipment(/** @type {EquipmentSlot} */ (slot))?.typeId === `wallop:${id}`);
}

/** Twice a second. @param {Player} player */
export function refreshSuit(player) {
  if (!wearsSuit(player)) {
    wearing.delete(player.id);
    return;
  }
  if (!wearing.has(player.id)) {
    wearing.add(player.id);
    sound(player.dimension, 'equip', player.location);
    player.onScreenDisplay.setActionBar('§bHero suit complete! §fFaster, higher jumps, no fall damage.');
  }
  player.addEffect('speed', 40, { amplifier: 0, showParticles: false });
  player.addEffect('jump_boost', 40, { amplifier: 1, showParticles: false });
}

/** Every tick. @param {Player} player */
export function watchFall(player) {
  if (!wearing.has(player.id)) return;
  const fall = falls.get(player.id), y = player.location.y;
  if (player.isOnGround || player.isInWater || player.isFlying || player.isGliding) {
    if (fall && player.isOnGround && fall.y - y > 5) land(player, Math.min(2, (fall.y - y) / 14));
    falls.delete(player.id);
    return;
  }
  const top = Math.max(fall?.y ?? y, y);
  falls.set(player.id, { y: top, ready: true });
  if (top - y > 2.5) player.addEffect('resistance', 12, { amplifier: 4, showParticles: false });
}

/** @param {Player} player @param {number} power */
function land(player, power) {
  const dim = player.dimension, p = player.location, tint = groundTint(dim, p);
  fx(dim, 'dust_ring', shift(p, 0, 0.15, 0), { size: 1.6 + power * 1.6, count: 12, tint });
  fx(dim, 'debris', p, { size: 1 + power, count: 6, dir: flat(player.getViewDirection()), tint });
  sound(dim, 'slam', p, 1.35, 0.4 + power * 0.25);
  shake(dim, p, 8, 0.12 + power * 0.12, 0.2);
}

world.afterEvents.playerLeave.subscribe((ev) => {
  falls.delete(ev.playerId);
  wearing.delete(ev.playerId);
});
