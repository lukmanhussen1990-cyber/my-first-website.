// Sends mobs flying and finishes them off where they land.
import { system, world } from '@minecraft/server';
import { burst, fx, shake, sound, tintOf } from './fx.js';
import { smashSpot } from './blocks.js';
import { settings } from './settings.js';
import { health } from './tasks.js';
import { isTough, middle, PLAYER } from './targets.js';
import { along, clamp, len, shift, unit } from './vec.js';

/** @typedef {import('@minecraft/server').Entity} Entity */
/** @typedef {import('@minecraft/server').Vector3} Vec */
/** @typedef {{e: Entity, by?: Entity, dir: Vec, t: number, speed: number, maxTicks: number, apex: boolean, size: number}} Flight */

/** @type {Map<string, Flight>} */
const flights = new Map();
export const isFlying = (/** @type {Entity} */ e) => flights.has(e.id);

/** Damage that counts as the attacker's, so loot and XP drop. @param {Entity} e @param {number} amount @param {Entity} [by] */
export function hurt(e, amount, by) {
  if (!e.isValid) return;
  /** @type {any} */
  const how = by?.isValid ? { cause: 'entityAttack', damagingEntity: by } : { cause: 'entityAttack' };
  e.applyDamage(amount, how);
}

/** Throw a mob without hurting it. @param {Entity} e @param {Vec} velocity blocks per tick */
export function push(e, velocity) {
  if (e.typeId === PLAYER) {
    e.applyKnockback({ x: velocity.x, z: velocity.z }, clamp(velocity.y, 0, 1));
  } else {
    e.clearVelocity();
    e.applyImpulse(velocity);
  }
}

/**
 * One punch: the mob flies off and is knocked out at the end of the flight.
 * @param {Entity} e @param {Vec} velocity @param {{by?: Entity, maxTicks?: number, apex?: boolean, size?: number}} [o]
 */
export function launch(e, velocity, o = {}) {
  push(e, velocity);
  flights.set(e.id, { e, by: o.by, dir: unit(velocity), t: 0, speed: len(velocity), maxTicks: o.maxTicks ?? 22, apex: !!o.apex, size: o.size ?? 1.6 });
}

/** A solid hit that a boss survives. @param {Entity} e @param {Vec} velocity @param {number} damage @param {Entity} [by] */
export function wound(e, velocity, damage, by) {
  hurt(e, damage, by);
  if (e.isValid) push(e, velocity);
}

/** Launch normal mobs, wound tough ones. @param {Entity} e @param {Vec} velocity @param {number} toughDamage @param {any} o */
export function strike(e, velocity, toughDamage, o = {}) {
  if (isTough(e)) wound(e, { x: velocity.x * 0.35, y: velocity.y * 0.4, z: velocity.z * 0.35 }, toughDamage, o.by);
  else launch(e, velocity, o);
}

/** @param {Entity} e @param {Vec} dir @param {Entity} [by] @param {number} [size] */
export function knockOut(e, dir, by, size = 1.6) {
  flights.delete(e.id);
  if (!e.isValid) return;
  const at = middle(e), dim = e.dimension;
  burst(dim, at, dir, size);
  fx(dim, 'puffs', at, { size: size * 0.8, count: 8, tint: [0.92, 0.94, 0.96] });
  hurt(e, 4000, by);
  // Anything that shrugs that off (a totem, armour) is finished here.
  system.runTimeout(() => {
    if (health(e) > 0) e.kill();
  }, 3);
  if (by?.typeId === PLAYER && settings().loot) sendLoot(dim, at, by);
}

/** Bring the drops to the player who threw the punch. @param {import('@minecraft/server').Dimension} dim @param {Vec} at @param {Entity} by */
function sendLoot(dim, at, by) {
  const before = new Set(dim.getEntities({ location: at, maxDistance: 5, type: 'minecraft:item' }).map((i) => i.id));
  for (const wait of [2, 5, 24]) {
    system.runTimeout(() => {
      if (!by.isValid || by.dimension.id !== dim.id) return;
      for (const type of ['minecraft:item', 'minecraft:xp_orb']) {
        for (const drop of dim.getEntities({ location: at, maxDistance: 5, type })) {
          if (!before.has(drop.id)) drop.teleport(shift(by.location, 0, 0.4, 0));
        }
      }
    }, wait);
  }
}

/** Move every flight on by one tick. */
export function stepFlights() {
  for (const [id, f] of flights) {
    try {
      if (health(f.e) > 0) stepFlight(f);
      else flights.delete(id);
    } catch (e) {
      flights.delete(id);                      // never let one mob stop the others
      console.error(`[Max Wallop] ${e}`);
    }
  }
}

/** @param {Flight} f */
function stepFlight(f) {
  const { e } = f;
  f.t++;
  const v = e.getVelocity(), speed = len(v), at = middle(e), dim = e.dimension;
  if (speed > 0.3) fx(dim, 'trail', at, { size: 1 + f.size * 0.25 });
  const crashed = f.t > 2 && !f.apex && speed < f.speed * 0.45 && !e.isOnGround;
  const landed = f.t > 5 && e.isOnGround;
  if (crashed || landed) hitSomething(f, at, landed);
  if (crashed || landed || f.t >= f.maxTicks || (f.apex && f.t > 4 && v.y <= 0.08)) {
    sound(dim, 'heavy', at, 1.05, 0.9);
    knockOut(e, f.dir, f.by, f.size);
  }
  f.speed = speed;
}

/** The mob slams into a wall or the floor. @param {Flight} f @param {Vec} at @param {boolean} floor */
function hitSomething(f, at, floor) {
  const dim = f.e.dimension, dir = floor ? { x: 0, y: -1, z: 0 } : f.dir;
  const block = dim.getBlockFromRay(at, dir, { maxDistance: 3 })?.block;
  if (!block) return;
  const tint = tintOf(block.typeId), spot = along(at, dir, 0.7);
  fx(dim, 'debris', spot, { size: 1.6, count: 14, dir: { x: -dir.x * 0.6, y: 0.5, z: -dir.z * 0.6 }, tint });
  fx(dim, 'puffs', spot, { size: 1.5, count: 9, tint });
  sound(dim, 'smash', at, 1, 0.8);
  shake(dim, at, 14, 0.18, 0.2);
  if (settings().smallBreak && f.by?.typeId === PLAYER) smashSpot(dim, block.location, 1.3, f.by);
}

world.afterEvents.entityRemove.subscribe((ev) => flights.delete(ev.removedEntityId));
