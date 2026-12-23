// Max Wallop himself: he follows the player who called him and fights monsters.
import { ItemStack, system, world } from '@minecraft/server';
import { ActionFormData } from '@minecraft/server-ui';
import { burst, fx, groundBurst, groundTint, shake, sound } from './fx.js';
import { hurt, isFlying, push, strike } from './launch.js';
import { windUp, wave, STRIKE } from './moves.js';
import { foesAhead, foesNear, isFriend, isMob, isMonster, isTough, MAX, middle } from './targets.js';
import { health, timeline } from './tasks.js';
import { add, along, clamp, dot, flat, len, mul, rand, rightOf, shift, sub, unit } from './vec.js';

/** @typedef {import('@minecraft/server').Player} Player */
/** @typedef {import('@minecraft/server').Entity} Entity */
/** @typedef {import('@minecraft/server').Vector3} Vec */

export const EGG = 'wallop:max_wallop_spawn_egg';

/** Every Max in the loaded world. @type {Set<Entity>} */
const everyMax = new Set();
/** @type {Map<string, number>} */
const nextSpecial = new Map();
/** @type {Set<string>} */
const acting = new Set();

/** @param {Entity} max @returns {Player | undefined} */
const ownerOf = (max) => max.getComponent('minecraft:tameable')?.tamedToPlayer;

/** A new Max belongs to the closest player. @param {Entity} max */
export function meet(max) {
  everyMax.add(max);
  system.runTimeout(() => {
    if (!max.isValid || max.getComponent('minecraft:tameable')?.isTamed) return;
    const [player] = max.dimension.getPlayers({ location: max.location, maxDistance: 16, closest: 1 });
    if (!player || !max.getComponent('minecraft:tameable')?.tame(player)) return;
    sound(max.dimension, 'equip', max.location);
    player.sendMessage('§b<Max Wallop>§r I am with you! Tap me to talk.');
    perform(max, 'cheer', player.getHeadLocation());
  }, 6);
}
/** @param {Entity} max */
export const remember = (max) => everyMax.add(max);

// ------------------------------------------------------------------ his punches
const LENGTH = { punch: 13, uppercut: 20, storm: 52, rush: 20, slam: 38, all_effort: 64, cheer: 44 };

/**
 * Play one of his moves. With `foes` false it is only a show.
 * @param {Entity} max @param {keyof typeof LENGTH} move @param {Vec} towards @param {{show?: boolean, then?: () => void}} [o]
 */
export function perform(max, move, towards, o = {}) {
  if (acting.has(max.id) || !max.isValid) return;
  acting.add(max.id);
  max.triggerEvent('wallop:start_move');
  max.setProperty('wallop:move', move);
  max.lookAt(towards);
  const owner = ownerOf(max) ?? max;
  const f = flat(sub(towards, max.getHeadLocation())), r = rightOf(f);
  /** @param {Entity} e @param {Vec} v @param {number} tough @param {number} [size] */
  const hit = (e, v, tough, size = 1.7) => { if (!o.show && !isFlying(e) && isMonster(e)) strike(e, v, tough, { by: owner, size }); };
  timeline(max, LENGTH[move], (t) => {
    const dim = max.dimension, p = max.location, eye = max.getHeadLocation(), chest = shift(p, 0, 1.35, 0);
    if (t < 3) max.setRotation({ x: 0, y: Math.atan2(-f.x, f.z) * 180 / Math.PI });
    if (move === 'punch' && t === 5) {
      burst(dim, along(chest, f, 1.2), f, 1.5);
      sound(dim, 'punch', p);
    } else if (move === 'uppercut' && t === 6) {
      burst(dim, along(shift(p, 0, 2.3, 0), f, 0.6), { x: 0, y: 1, z: 0 }, 2);
      groundBurst(dim, p, 2.2, groundTint(dim, p));
      sound(dim, 'heavy', p, 1.1);
      for (const e of foesAhead(max, f, 3.2, 0.5)) hit(e, { x: f.x * 0.15, y: 1.6, z: f.z * 0.15 }, 60, 2.2);
    } else if (move === 'storm') {
      if (t >= 1 && t <= 35) {
        const side = t % 4 < 2 ? 1 : -1;
        fx(dim, 'storm_fist', add(along(shift(chest, 0, rand(-0.45, 0.4), 0), f, 1), mul(r, side * rand(0.1, 0.6))), { dir: f, size: rand(1, 1.35) });
        if (t % 2) sound(dim, 'whoosh', eye, rand(1, 1.3), 0.5);
        if (t % 2) for (const e of foesAhead(max, f, 5.5, 0.6)) {
          if (o.show || isFlying(e) || !isMonster(e)) continue;
          fx(dim, 'flash', shift(middle(e), rand(-0.3, 0.3), rand(-0.3, 0.4), rand(-0.3, 0.3)), { size: 0.9 });
          if (t % 6 === 1) sound(dim, 'jab', e.location);
          if (t % 10 === 1) hurt(e, 1, owner);
          if (e.isValid) push(e, { x: f.x * 0.1, y: 0.05, z: f.z * 0.1 });
        }
      } else if (t === 42) {
        burst(dim, along(chest, f, 1.7), f, 2.6);
        sound(dim, 'heavy', p);
        shake(dim, p, 16, 0.4, 0.3);
        for (const e of foesAhead(max, f, 7, 0.5)) hit(e, { x: f.x * 2, y: 0.55, z: f.z * 2 }, 90);
      }
    } else if (move === 'rush') {
      if (t === 4) sound(dim, 'dash', p);
      if (t >= 4 && t < 11) {
        max.applyImpulse({ x: f.x * (o.show ? 0.14 : 0.30), y: t === 4 ? 0.16 : 0, z: f.z * (o.show ? 0.14 : 0.30) });
        for (let i = 0; i < 2; i++) fx(dim, 'speed_line', shift(chest, rand(-0.8, 0.8), rand(-0.8, 0.8), rand(-0.8, 0.8)), { dir: mul(f, -1), size: 1.3 });
        for (const e of foesNear(dim, along(chest, f, 1.2), 2.2)) hit(e, { x: f.x * 2, y: 0.6, z: f.z * 2 }, 70);
      }
      if (t === 11) {
        burst(dim, along(chest, f, 1.2), f, 2);
        sound(dim, 'heavy', p, 1.05);
      }
    } else if (move === 'slam') {
      if (t === 5) sound(dim, 'whoosh', p, 0.6);
      if (t === 19) {
        const front = along(p, f, 0.9), radius = 6;
        burst(dim, shift(front, 0, 0.4, 0), { x: 0, y: 1, z: 0 }, 2.4);
        groundBurst(dim, front, radius, groundTint(dim, p));
        fx(dim, 'crack', shift(front, 0, 0.05, 0), { size: 2.8, life: 3 });
        sound(dim, 'slam', p);
        shake(dim, p, 22, 0.7, 0.4);
        for (const e of foesNear(dim, p, radius)) {
          const out = flat(sub(e.location, p));
          hit(e, { x: out.x * 1.1, y: 1, z: out.z * 1.1 }, 80);
        }
      }
    } else if (move === 'all_effort') {
      if (t === 0) sound(dim, 'charge', p);
      if (t < STRIKE) windUp(dim, p, f, r, t);
      if (t === STRIKE) {
        const dir = o.show ? f : unit({ ...f, y: clamp(unit(sub(towards, chest)).y, -0.3, 0.5) }), fist = along(chest, dir, 1.3);
        burst(dim, fist, dir, 3.8);
        groundBurst(dim, p, 4.5, groundTint(dim, p));
        fx(dim, 'crack', shift(p, 0, 0.05, 0), { size: 3.2, life: 3.5 });
        sound(dim, 'blast', p);
        shake(dim, p, 40, 0.9, 0.6);
        // Max is careful: his blast never breaks blocks, and a show does not hit anyone.
        if (o.show) for (let i = 1; i < 6; i++) fx(dim, 'wave_ring', along(fist, dir, i * 1.6), { dir, size: 1.6 + i * 0.35 });
        else wave(dim, fist, dir, { by: owner, breaks: false, length: 26, power: 0.8, only: isMonster });
      }
    }
    return false;
  }, () => {
    acting.delete(max.id);
    if (!max.isValid) return;
    max.triggerEvent('wallop:end_move');
    o.then?.();
  });
}

/** One of his normal punches connected. @param {Entity} max @param {Entity} target */
export function landed(max, target) {
  if (!isMob(target) || isFlying(target) || isFriend(target)) return;
  const f = flat(sub(target.location, max.location)), dim = target.dimension, at = middle(target);
  burst(dim, along(at, f, -0.3), f, 1.5);
  sound(dim, 'punch', at);
  shake(dim, at, 10, 0.15, 0.15);
  strike(target, { x: f.x * 1.6, y: 0.5, z: f.z * 1.6 }, 40, { by: ownerOf(max) ?? max, maxTicks: 16 });
}

const POST = 'wallop:post';
/** He was told to stay: this is the place he guards. @param {Entity} max */
export const setPost = (max) => max.setDynamicProperty(POST, max.location);

/** After a fight he dashes back to the place he guards. @param {Entity} max */
function backToPost(max) {
  const post = max.getProperty('wallop:mode') === 'stay' ? max.getDynamicProperty(POST) : undefined;
  if (typeof post !== 'object') return;
  const away = len(sub(max.location, post)), from = middle(max), dim = max.dimension;
  if (away < 3.5) return;
  const fighting = max.getProperty('wallop:fights') && foesNear(dim, max.location, 16).some((e) => isMonster(e) && sees(max, e));
  if (fighting && away < 24) return;
  if (!max.tryTeleport(post, { checkForBlocks: true })) {
    setPost(max);                              // something was built there, so he guards this place instead
    return;
  }
  for (const at of [from, shift(post, 0, 1, 0)]) fx(dim, 'puffs', at, { size: 1.4, count: 10, tint: [0.9, 0.95, 1] });
  sound(dim, 'dash', post, 1.2, 0.6);
}

/** Called twice a second: pick a special move when it makes sense, and heal between fights. */
export function think() {
  for (const max of everyMax) {
    if (!max.isValid) {
      everyMax.delete(max);
      continue;
    }
    const hp = max.getComponent('minecraft:health');
    if (hp && hp.currentValue > 0 && hp.currentValue < hp.effectiveMax) hp.setCurrentValue(Math.min(hp.effectiveMax, hp.currentValue + 1));
    if (!acting.has(max.id)) backToPost(max);
    if (acting.has(max.id) || !max.getProperty('wallop:fights') || (nextSpecial.get(max.id) ?? 0) > system.currentTick) continue;
    const foes = foesNear(max.dimension, max.location, 10).filter((e) => !isFlying(e) && isMonster(e));
    if (!foes.length) continue;
    const near = foes.map((e) => ({ e, d: len(sub(e.location, max.location)) })).sort((a, b) => a.d - b.d);
    const boss = near.find((n) => isTough(n.e)), first = near[0];
    /** @type {keyof typeof LENGTH | undefined} */
    let move;
    if (boss && sees(max, boss.e)) move = 'all_effort';
    else if (near.filter((n) => n.d < 5.5).length >= 4) move = 'slam';
    else if (near.filter((n) => n.d < 6).length >= 2 && sees(max, first.e)) move = Math.random() < 0.5 ? 'storm' : 'uppercut';
    else if (first.d > 4 && first.d < 8 && sees(max, first.e)) move = 'rush';
    if (!move) continue;
    nextSpecial.set(max.id, system.currentTick + LENGTH[move] + 100);
    perform(max, move, middle(move === 'all_effort' && boss ? boss.e : first.e));
  }
}

/** Nothing solid between him and the mob. @param {Entity} max @param {Entity} e */
function sees(max, e) {
  const from = max.getHeadLocation(), way = sub(middle(e), from);
  return !max.dimension.getBlockFromRay(from, unit(way), { maxDistance: len(way), includePassableBlocks: false });
}

// ------------------------------------------------------------------ talking to him
/** The player close to Max who looks at him most directly. @param {Entity} max @returns {Player | undefined} */
export function lookingAt(max) {
  const facing = (/** @type {Player} */ p) => dot(p.getViewDirection(), unit(sub(middle(max), p.getHeadLocation())));
  return max.dimension.getPlayers({ location: max.location, maxDistance: 8 }).sort((a, b) => facing(b) - facing(a))[0];
}

/** @param {Player} player @param {Entity} max */
export async function talk(player, max) {
  const owner = ownerOf(max);
  if (owner && owner.id !== player.id) {
    player.sendMessage(`§b<Max Wallop>§r I am helping ${owner.name} right now.`);
    return;
  }
  const follows = max.getProperty('wallop:mode') === 'follow', fights = !!max.getProperty('wallop:fights');
  if (!owner) max.getComponent('minecraft:tameable')?.tame(player);
  const answer = await new ActionFormData().title('Max Wallop').body('What should I do?')
    .button(follows ? 'Stay here' : 'Follow me')
    .button(fights ? 'Stop fighting monsters' : 'Fight monsters')
    .button('Show me your punches!')
    .button('Go back into my inventory')
    .show(player);
  if (answer.canceled || !max.isValid) return;
  const say = (/** @type {string} */ text) => player.sendMessage(`§b<Max Wallop>§r ${text}`);
  if (answer.selection === 0) {
    max.triggerEvent(follows ? 'wallop:stay' : 'wallop:follow');
    say(follows ? 'Okay, I will guard this place.' : 'Lead the way!');
  } else if (answer.selection === 1) {
    max.triggerEvent(fights ? 'wallop:fight_off' : 'wallop:fight_on');
    say(fights ? 'Okay, no fighting.' : 'Monsters, watch out!');
  } else if (answer.selection === 2) {
    say('Watch this!');
    show(max, player);
  } else if (answer.selection === 3) {
    fx(max.dimension, 'puffs', middle(max), { size: 1.6, count: 12, tint: [0.9, 0.95, 1] });
    max.remove();
    give(player, new ItemStack(EGG, 1));
  }
}

/** All of his moves in a row, just for show. @param {Entity} max @param {Player} player */
export function show(max, player) {
  /** @type {(keyof typeof LENGTH)[]} */
  const list = ['punch', 'uppercut', 'storm', 'rush', 'slam', 'all_effort', 'cheer'];
  const next = () => {
    const move = list.shift();
    if (!move || !max.isValid || !player.isValid) return;
    // He turns a little sideways, so the player can see the punch and is not in front of it.
    const view = flat(sub(player.location, max.location)), aim = unit(add(mul(view, 0.35), rightOf(view)));
    perform(max, move, along(max.getHeadLocation(), move === 'cheer' ? view : aim, 5), { show: true, then: () => system.runTimeout(next, 6) });
  };
  next();
}

/** @param {Player} player @param {ItemStack} item */
export function give(player, item) {
  const left = player.getComponent('minecraft:inventory')?.container?.addItem(item);
  if (left) player.dimension.spawnItem(left, player.getHeadLocation());
}

/** Bring this player's Max to them; he follows again. @param {Player} player */
export function call(player) {
  const mine = [...everyMax].filter((m) => m.isValid && ownerOf(m)?.id === player.id);
  for (const max of mine) {
    max.triggerEvent('wallop:follow');
    const front = along(player.location, flat(player.getViewDirection()), 2), there = { dimension: player.dimension, checkForBlocks: true };
    if (!max.tryTeleport(front, there)) max.teleport(player.location, { dimension: player.dimension });
  }
  return mine.length;
}

world.afterEvents.entityRemove.subscribe((ev) => {
  acting.delete(ev.removedEntityId);
  nextSpecial.delete(ev.removedEntityId);
});
