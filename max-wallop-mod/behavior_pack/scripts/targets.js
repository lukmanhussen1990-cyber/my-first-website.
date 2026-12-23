// Who can be hit, who is a friend.
import { settings } from './settings.js';
import { health } from './tasks.js';
import { dot, len, shift, sub, unit } from './vec.js';

/** @typedef {import('@minecraft/server').Entity} Entity */
/** @typedef {import('@minecraft/server').Vector3} Vec */

export const PLAYER = 'minecraft:player';
export const MAX = 'wallop:max_wallop';

const FRIENDS = new Set(['villager', 'villager_v2', 'wandering_trader', 'trader_llama', 'npc', 'iron_golem', 'snow_golem', 'allay']
  .map((id) => `minecraft:${id}`));
const SCENERY = new Set(['armor_stand', 'item', 'xp_orb', 'painting', 'ender_crystal', 'fishing_hook', 'agent', 'tripod_camera']
  .map((id) => `minecraft:${id}`));

/** Something alive that a punch can send flying. @param {Entity} e */
export const isMob = (e) => e.isValid && !SCENERY.has(e.typeId) && health(e) > 0;

/** Pets are always safe. Villagers, golems and named mobs are safe unless that option is off. @param {Entity} e */
export function isFriend(e) {
  if (e.typeId === PLAYER || e.typeId === MAX) return true;
  if (e.hasComponent('minecraft:is_tamed') || e.getComponent('minecraft:tameable')?.isTamed) return true;
  return settings().protect && (FRIENDS.has(e.typeId) || e.nameTag !== '');
}

/** Bosses and other giants shrug off a normal punch. @param {Entity} e */
export const isTough = (e) => (e.getComponent('minecraft:health')?.effectiveMax ?? 0) > 100;

/** @param {Entity} e */
export const isMonster = (e) => !!e.getComponent('minecraft:type_family')?.hasTypeFamily('monster');

/** Middle of the body. @param {Entity} e @returns {Vec} */
export function middle(e) {
  const p = e.location;
  return shift(p, 0, Math.max(0.35, (e.getHeadLocation().y - p.y) * 0.6), 0);
}

/** Mobs that an area move may hit. @param {import('@minecraft/server').Dimension} dim @param {Vec} at @param {number} radius */
export function foesNear(dim, at, radius) {
  return dim.getEntities({ location: at, maxDistance: radius, excludeTypes: [PLAYER, MAX, ...SCENERY] })
    .filter((e) => isMob(e) && !isFriend(e));
}

/** Mobs in front of someone. @param {Entity} who @param {Vec} dir @param {number} range @param {number} [spread] smallest cosine */
export function foesAhead(who, dir, range, spread = 0.80) {
  const eye = who.getHeadLocation();
  return foesNear(who.dimension, eye, range + 1).filter((e) => {
    const to = sub(middle(e), eye);
    const d = len(to);
    return d <= range && (d < 1.4 ? dot(to, dir) > -0.2 : dot(unit(to), dir) > spread);
  });
}
