// The player's punches.
import { system } from '@minecraft/server';
import { crumble, mayBreak, newCrater, smashSpot } from './blocks.js';
import { burst, fx, groundBurst, groundTint, shake, sound, whiteFlash } from './fx.js';
import { hurt, isFlying, launch, push, strike } from './launch.js';
import { settings } from './settings.js';
import { foesAhead, foesNear, isFriend, isMob, middle, PLAYER } from './targets.js';
import { timeline } from './tasks.js';
import { add, along, clamp, cross, dot, flat, len, mul, rand, rightOf, shift, sub, unit } from './vec.js';

/** @typedef {import('@minecraft/server').Player} Player */
/** @typedef {import('@minecraft/server').Entity} Entity */
/** @typedef {import('@minecraft/server').Dimension} Dimension */
/** @typedef {import('@minecraft/server').Vector3} Vec */

export const GLOVES = 'wallop:power_gloves';
const COOLDOWN = 'wallop_gloves';           // the grey sweep over the hotbar icon
const RECHARGE = 160;                       // ticks between All-Effort punches (8 seconds)

/** @type {Map<string, {until: number, move: string}>} */
const busy = new Map();
/** @type {Map<string, number>} */
const recharge = new Map();
/** @type {Map<string, boolean>} */
const leftNext = new Map();

export const busyWith = (/** @type {Entity} */ p) => {
  const b = busy.get(p.id);
  return b && b.until > system.currentTick ? b.move : undefined;
};
export const rechargeLeft = (/** @type {Entity} */ p) => Math.max(0, (recharge.get(p.id) ?? 0) - system.currentTick);
/** True once, when the All-Effort Punch can be used again. */
export function rechargeDone(/** @type {Entity} */ p) {
  return recharge.has(p.id) && rechargeLeft(p) === 0 && recharge.delete(p.id);
}
export function forget(/** @type {string} */ id) {
  busy.delete(id);
  recharge.delete(id);
  leftNext.delete(id);
}

/** @param {Player} player @param {string} name @param {number} ticks */
function begin(player, name, ticks) {
  busy.set(player.id, { until: system.currentTick + ticks, move: name });
  player.startItemCooldown(COOLDOWN, ticks);
}
/** @param {Player} player @param {string} clip */
const act = (player, clip) => player.playAnimation(`animation.wallop.player.${clip}`, { controller: 'wallop_player', blendOutTime: 0.15 });
/** @param {Player} player @param {number} ticks */
const noFallDamage = (player, ticks) => player.addEffect('resistance', ticks, { amplifier: 4, showParticles: false });

// ------------------------------------------------------------------ tap: KO Punch and Rocket Uppercut
/** @param {Player} player @param {Entity} target */
export function tap(player, target) {
  if (busyWith(player) || !isMob(target) || isFlying(target)) return;
  const dir = player.getViewDirection();
  if (target.typeId === PLAYER) {
    act(player, 'ko_right');
    push(target, { x: dir.x * 1.6, y: 0.45, z: dir.z * 1.6 });
    burst(target.dimension, middle(target), dir, 1.1);
    sound(target.dimension, 'punch', target.location);
  } else if (isFriend(target)) {
    const hp = target.getComponent('minecraft:health');
    hp?.setCurrentValue(Math.min(hp.effectiveMax, hp.currentValue + 1));
    target.clearVelocity();
    player.onScreenDisplay.setActionBar('§aThat is a friend, so the gloves held back.');
  } else if (player.isSneaking) {
    uppercut(player, target);
  } else {
    knockout(player, target, dir);
  }
}

/** @param {Player} player @param {Entity} target @param {Vec} dir */
function knockout(player, target, dir) {
  const left = leftNext.get(player.id) ?? false;
  leftNext.set(player.id, !left);
  act(player, left ? 'ko_left' : 'ko_right');
  const dim = target.dimension, at = middle(target), f = flat(dir);
  burst(dim, along(at, f, -0.35), dir, 1.5);
  sound(dim, 'punch', at);
  shake(dim, at, 12, 0.22, 0.18);
  fx(dim, 'dust_ring', shift(target.location, 0, 0.15, 0), { size: 1.4, count: 9, tint: groundTint(dim, target.location) });
  strike(target, { x: f.x * 1.75, y: clamp(0.42 + dir.y * 0.8, 0.30, 1.1), z: f.z * 1.75 }, 45, { by: player, maxTicks: 18 });
}

/** @param {Player} player @param {Entity} target */
function uppercut(player, target) {
  begin(player, 'uppercut', 12);
  act(player, 'uppercut');
  const dim = target.dimension, at = middle(target), up = { x: 0, y: 1, z: 0 }, f = flat(player.getViewDirection());
  burst(dim, at, up, 1.8);
  groundBurst(dim, target.location, 2.2, groundTint(dim, target.location));
  sound(dim, 'heavy', at, 1.12);
  shake(dim, at, 14, 0.32, 0.25);
  strike(target, { x: f.x * 0.12, y: 1.75, z: f.z * 0.12 }, 55, { by: player, apex: true, maxTicks: 40, size: 2.4 });
}

// ------------------------------------------------------------------ the Punch button
/** Which punch the button will do right now. @param {Player} player */
export function buttonMove(player) {
  if (player.hasComponent('minecraft:riding')) return 'storm';
  if (player.isSneaking) return 'all_effort';
  if (!player.isOnGround && !player.isInWater && !player.isClimbing) return 'slam';
  if (player.isSprinting) return 'rush';
  return 'storm';
}

/** @param {Player} player */
export function press(player) {
  if (busyWith(player)) return;
  const move = buttonMove(player);
  if (move === 'all_effort') {
    const wait = rechargeLeft(player);
    if (wait > 0) {
      player.onScreenDisplay.setActionBar(`§7All-Effort Punch is recharging: §f${Math.ceil(wait / 20)} s`);
      return;
    }
    allEffort(player);
  } else if (move === 'slam') {
    slam(player);
  } else if (move === 'rush') {
    rush(player);
  } else {
    storm(player);
  }
}

// ------------------------------------------------------------------ Punch Storm: 18 punches in 1.8 seconds, then a big one
/** @param {Player} player */
function storm(player) {
  begin(player, 'storm', 54);
  act(player, 'storm');
  player.addEffect('slowness', 48, { amplifier: 1, showParticles: false });
  const mayDig = settings().smallBreak && mayBreak(player);
  timeline(player, 46, (t) => {
    const dim = player.dimension, dir = player.getViewDirection(), eye = player.getHeadLocation();
    const r = rightOf(flat(dir)), u = cross(r, dir);
    if (t >= 1 && t <= 35) {
      const side = t % 4 < 2 ? 1 : -1;
      const from = add(along(along(eye, dir, 0.9), r, side * rand(0.15, 0.75)), mul(u, rand(-0.75, 0.30)));
      fx(dim, 'storm_fist', from, { dir: unit(along(dir, r, -side * 0.05)), size: rand(0.9, 1.3) });
      if (t % 2) stormHit(player, dim, dir, eye, t);
      if (mayDig && t % 6 === 5) dig(player, dim, eye, dir, 6, 1.35);
    } else if (t === 38) {
      sound(dim, 'whoosh', eye, 0.7);
    } else if (t === 42) {
      const at = along(eye, dir, 1.6);
      burst(dim, at, dir, 2.6);
      fx(dim, 'wave_line', at, { dir, size: 1.6, count: 10 });
      sound(dim, 'heavy', at, 0.95);
      shake(dim, eye, 16, 0.5, 0.3);
      for (const e of foesAhead(player, dir, 7, 0.72)) {
        if (isFlying(e)) continue;
        burst(dim, middle(e), dir, 1.4);
        strike(e, { x: dir.x * 2.1, y: clamp(dir.y * 1.6 + 0.5, 0.35, 1.4), z: dir.z * 2.1 }, 90, { by: player });
      }
      if (mayDig) dig(player, dim, eye, dir, 7, 2.3);
      return true;
    }
    return false;
  });
}

/** @param {Player} player @param {Dimension} dim @param {Vec} dir @param {Vec} eye @param {number} t */
function stormHit(player, dim, dir, eye, t) {
  sound(dim, 'whoosh', eye, rand(1.0, 1.35), 0.55);
  let heard = 0;
  for (const e of foesAhead(player, dir, 6).slice(0, 10)) {
    if (isFlying(e)) continue;
    const at = shift(middle(e), rand(-0.3, 0.3), rand(-0.35, 0.45), rand(-0.3, 0.3));
    fx(dim, 'flash', at, { size: rand(0.7, 1.1) });
    fx(dim, 'sparks', at, { size: 0.7, count: 4, dir });
    if (heard++ < 2) sound(dim, 'jab', at, rand(0.92, 1.2));
    if (t % 10 === 1) hurt(e, 1, player);
    if (e.isValid) push(e, { x: dir.x * 0.10, y: 0.05, z: dir.z * 0.10 });   // held in place by the hail of fists
  }
}

/** Break the first thing in the way. @param {Player} player @param {Dimension} dim @param {Vec} eye @param {Vec} dir @param {number} reach @param {number} radius */
function dig(player, dim, eye, dir, reach, radius) {
  const hit = dim.getBlockFromRay(eye, dir, { maxDistance: reach });
  if (hit && smashSpot(dim, hit.block.location, radius, player)) sound(dim, 'smash', hit.block.location, 1.1, 0.7);
}

// ------------------------------------------------------------------ Rush Punch: a flying dash that ends on the first target
/** @param {Player} player */
function rush(player) {
  begin(player, 'rush', 22);
  act(player, 'rush');
  noFallDamage(player, 50);
  const f = flat(player.getViewDirection()), start = player.location;
  sound(player.dimension, 'dash', start);
  fx(player.dimension, 'dust_ring', shift(start, 0, 0.15, 0), { size: 2, count: 12, tint: groundTint(player.dimension, start) });
  let last = start;
  timeline(player, 11, (t) => {
    const dim = player.dimension, p = player.location, chest = shift(p, 0, 1.2, 0);
    for (let i = 0; i < 3; i++) fx(dim, 'speed_line', shift(chest, rand(-0.9, 0.9), rand(-0.9, 0.9), rand(-0.9, 0.9)), { dir: mul(f, -1), size: 1.4 });
    const foes = foesNear(dim, along(chest, f, 1.3), 2.5).filter((e) => !isFlying(e));
    const stuck = t > 2 && len(sub(p, last)) < 0.25;
    last = p;
    if (foes.length || stuck) {
      const at = along(chest, f, 1.2);
      burst(dim, at, f, 2.2);
      sound(dim, 'heavy', at, 1.05);
      shake(dim, at, 16, 0.4, 0.25);
      for (const e of new Set([...foes, ...foesNear(dim, along(chest, f, 2.4), 3.2)])) {
        const out = flat(along(sub(e.location, p), f, 2));
        strike(e, { x: out.x * 2.1, y: 0.62, z: out.z * 2.1 }, 65, { by: player, size: 1.9 });
      }
      if (stuck && settings().smallBreak) dig(player, dim, chest, f, 2.5, 1.7);
      push(player, { x: -f.x * 0.25, y: 0.12, z: -f.z * 0.25 });
      return true;
    }
    if (t < 9) player.applyKnockback({ x: f.x * 1.5, z: f.z * 1.5 }, t === 0 ? 0.30 : 0.02);
    return false;
  });
}

// ------------------------------------------------------------------ Meteor Slam: hop up, hang, then crash down
/** @param {Player} player */
function slam(player) {
  begin(player, 'slam', 100);
  noFallDamage(player, 140);
  act(player, 'meteor_fall');
  const f = flat(player.getViewDirection()), dive = 9, top = player.location.y;
  sound(player.dimension, 'whoosh', player.location, 0.6);
  player.applyKnockback({ x: f.x * 0.35, z: f.z * 0.35 }, 0.95);
  let highest = top;
  timeline(player, 90, (t) => {
    const dim = player.dimension, p = player.location;
    highest = Math.max(highest, p.y);
    if (t < dive) return false;
    if (t === dive) sound(dim, 'dash', p, 0.8);
    const under = dim.getBlockBelow(shift(p, 0, 0.1, 0), { maxDistance: 3 });
    const landed = player.isOnGround || player.isInWater || (t > dive + 2 && Math.abs(player.getVelocity().y) < 0.05 && !!under);
    if (!landed) {
      player.applyKnockback({ x: f.x * 0.30, z: f.z * 0.30 }, -1.9);
      for (let i = 0; i < 2; i++) fx(dim, 'speed_line', shift(p, rand(-0.7, 0.7), rand(0.4, 2), rand(-0.7, 0.7)), { dir: { x: 0, y: 1, z: 0 }, size: 1.6 });
      return false;
    }
    slamLand(player, dim, p, clamp((highest - p.y) / 14, 0, 1));
    return true;
  }, () => {
    busy.set(player.id, { until: system.currentTick + 14, move: 'slam' });
    if (!player.isValid) return;
    player.startItemCooldown(COOLDOWN, 14);
    system.runTimeout(() => { if (player.isValid) player.removeEffect('resistance'); }, 10);
  });
}

/** @param {Player} player @param {Dimension} dim @param {Vec} p @param {number} power 0 to 1, from the height of the fall */
function slamLand(player, dim, p, power) {
  act(player, 'meteor_land');
  const radius = 6.5 + 3 * power, tint = groundTint(dim, p), digs = settings().bigBreak && mayBreak(player);
  const front = along(p, flat(player.getViewDirection()), 0.9);
  burst(dim, shift(front, 0, 0.4, 0), { x: 0, y: 1, z: 0 }, 2.4 + power);
  groundBurst(dim, front, radius, tint);
  if (!digs) fx(dim, 'crack', shift(front, 0, 0.05, 0), { size: 2.6 + power * 1.6, life: 3.5 });
  sound(dim, 'slam', p);
  shake(dim, p, 26, 0.75 + 0.35 * power, 0.45);
  for (const e of foesNear(dim, p, radius)) {
    const away = sub(e.location, p), near = 1 - clamp(len(away) / radius, 0, 1), out = flat(away);
    strike(e, { x: out.x * (0.7 + near * 0.8), y: 0.75 + near * 0.55, z: out.z * (0.7 + near * 0.8) }, 80, { by: player, size: 1.8 });
  }
  if (!digs) return;
  const wide = 2.4 + power * 1.8, deep = 1.5 + power * 1.3, crater = newCrater(dim);
  const c = { x: Math.floor(front.x), y: Math.floor(p.y - 0.3), z: Math.floor(front.z) }, r = Math.ceil(wide);
  for (let y = 2; y >= -Math.ceil(deep); y--) for (let x = -r; x <= r; x++) for (let z = -r; z <= r; z++) {
    const side = (x * x + z * z) / (wide * wide), rough = 1 + 0.22 * Math.sin(x * 12.9 + z * 78.2);
    if (side + (y < 0 ? (y * y) / (deep * deep) : 0) <= rough && (y < 0 || side < 0.8)) crumble(crater, shift(c, x, y, z));
  }
  const floor = dim.getBlockBelow(shift(front, 0, 0.5, 0), { maxDistance: 8 });
  if (floor) fx(dim, 'crack', { x: front.x, y: floor.location.y + 1.05, z: front.z }, { size: wide * 0.8, life: 3.5 });
}

// ------------------------------------------------------------------ All-Effort Punch
export const STRIKE = 32;                   // the tick the fist lands (1.6 s into the animation)
const FINISH = 60;

/** @param {Player} player */
function allEffort(player) {
  begin(player, 'all_effort', FINISH);
  recharge.set(player.id, system.currentTick + FINISH + RECHARGE);
  act(player, 'all_effort');
  player.addEffect('slowness', FINISH - 8, { amplifier: 6, showParticles: false });
  noFallDamage(player, FINISH + 20);
  const f = flat(player.getViewDirection()), r = rightOf(f), { dir, length } = blastAim(player);
  const film = settings().cinematic;
  sound(player.dimension, 'charge', player.location);
  if (film) shoot(player, f, r, dir, 0);
  timeline(player, FINISH, (t) => {
    const dim = player.dimension, p = player.location;
    if (t < STRIKE) windUp(dim, p, f, r, t);
    if (t === STRIKE) {
      const fist = along(shift(p, 0, 1.35, 0), dir, 1.1);
      burst(dim, fist, dir, 4.2);
      fx(dim, 'glow', fist, { size: 5 });
      groundBurst(dim, p, 5, groundTint(dim, p));
      fx(dim, 'crack', shift(p, 0, 0.05, 0), { size: 3.4, life: 4 });
      sound(dim, 'blast', p, 1, 1);
      shake(dim, p, 48, 1.1, 0.7);
      whiteFlash(player);
      player.onScreenDisplay.setTitle(' ', { subtitle: '§l§bALL-EFFORT §6PUNCH', fadeInDuration: 0, stayDuration: 22, fadeOutDuration: 12 });
      wave(dim, fist, dir, { by: player, breaks: settings().bigBreak && mayBreak(player), length });
    }
    if (film && t > 0) shoot(player, f, r, dir, t);
    return false;
  }, () => {
    if (player.isValid && film) player.camera.clear();
  });
}

/**
 * Where the big punch goes. Players mostly look a little down at mobs, so on level ground the blast goes straight ahead,
 * unless the aim is clearly up or down. In the air or on a hill it goes exactly where they look.
 * @param {Player} player @returns {{dir: Vec, length: number}}
 */
function blastAim(player) {
  const look = player.getViewDirection(), f = flat(look), FAR = 46;
  if (look.y < 0) {
    const eye = player.getHeadLocation();
    const seen = player.dimension.getBlockFromRay(eye, look, { maxDistance: 60, includePassableBlocks: false })?.block.location;
    if (!seen) return { dir: look, length: FAR };
    if (player.location.y - seen.y > 3) return { dir: look, length: Math.min(FAR, len(sub(seen, eye)) + 14) };
  }
  const tilt = look.y > 0.14 ? look.y : look.y < -0.45 ? look.y + 0.45 : 0;
  return { dir: unit({ x: f.x, y: clamp(tilt, -0.42, 0.9), z: f.z }), length: FAR };
}

/** Energy streams into the fist while dust and pebbles lift off the ground.
 * @param {Dimension} dim @param {Vec} p @param {Vec} f @param {Vec} r @param {number} t */
export function windUp(dim, p, f, r, t) {
  const k = t / STRIKE;
  const fist = add(along(shift(p, 0, 1.32, 0), f, -0.55), mul(r, 0.62));
  if (t > 4) fx(dim, 'charge', fist, { size: 0.7 + k * 0.7 });
  if (t > 6 && t % 2 === 0) fx(dim, 'aura', shift(p, 0, 0.1, 0), { size: 0.9 + k * 0.4 });
  if (t > 6 && t % 3 === 0) fx(dim, 'glow', fist, { size: 0.5 + k * 1.5 });
  if (t > 8 && t % 2 === 1) fx(dim, 'lift', shift(p, 0, 0.1, 0), { size: 0.7 + k * 0.7, tint: groundTint(dim, p) });
  if (t === 12 || t === 21 || t === 28) {
    fx(dim, 'ground_ring', shift(p, 0, 0.1, 0), { size: 2 + t * 0.09, life: 0.4, tint: [0.7, 0.9, 1] });
    fx(dim, 'dust_ring', shift(p, 0, 0.2, 0), { size: 1.4 + k * 1.4, count: 10, tint: groundTint(dim, p) });
    shake(dim, p, 10, 0.08 + k * 0.12, 0.3);
  }
}

/** The movie camera: watch the wind-up from the front, then jump behind for the blast.
 * @param {Player} player @param {Vec} f @param {Vec} r @param {Vec} dir @param {number} t */
function shoot(player, f, r, dir, t) {
  const p = player.location;
  /** @param {Vec} from @param {Vec} to @param {number} [time] @param {any} [easeType] */
  const aim = (from, to, time, easeType = 'InOutSine') => player.camera.setCamera('minecraft:free', {
    location: clearView(player.dimension, shift(p, 0, 1.5, 0), from), facingLocation: to,
    ...(time ? { easeOptions: { easeTime: time, easeType } } : {}),
  });
  const spot = (/** @type {number} */ ahead, /** @type {number} */ side, /** @type {number} */ up) => add(along(shift(p, 0, up, 0), f, ahead), mul(r, side));
  if (t === 0) aim(spot(3.0, 2.3, 0.75), spot(0, 0, 1.25));
  else if (t === 1) aim(spot(2.0, 1.75, 1.05), spot(0, 0.1, 1.4), 1.5);
  else if (t === STRIKE + 2) aim(spot(-3.3, 1.7, 2.1), along(spot(0, -0.6, 1.1), dir, 8));
  else if (t === STRIKE + 3) aim(spot(-5.4, 2.0, 4.3), along(spot(0, -0.2, -1), dir, 17), 1.15, 'OutQuad');
}

/** Pull the camera in front of any wall. @param {Dimension} dim @param {Vec} from @param {Vec} to @returns {Vec} */
function clearView(dim, from, to) {
  const way = sub(to, from), d = len(way), dir = unit(way);
  const hit = dim.getBlockFromRay(from, dir, { maxDistance: d + 0.4, includePassableBlocks: false });
  if (!hit) return to;
  const at = add(hit.block.location, hit.faceLocation);
  return along(from, dir, Math.max(0.6, len(sub(at, from)) - 0.4));
}

/**
 * The shock wave. It runs on its own once the fist has landed.
 * @param {Dimension} dim @param {Vec} from @param {Vec} dir
 * @param {{by: Entity, breaks: boolean, length: number, power?: number, only?: (e: Entity) => boolean}} o
 */
export function wave(dim, from, dir, o) {
  const STEP = 2, hit = new Set(), crater = o.breaks ? newCrater(dim) : undefined, power = o.power ?? 1;
  const r = rightOf(flat(dir)), u = cross(r, dir);
  timeline(undefined, Math.ceil(o.length / STEP), (t) => {
    const d = 1 + t * STEP, k = clamp(d / 26, 0, 1), radius = (1.7 + 3.6 * k * (2 - k)) * power;
    const c = along(from, dir, d);
    if (c.y <= dim.heightRange.min || c.y >= dim.heightRange.max || !dim.getBlock(c)) return true;   // edge of the loaded world
    const tint = groundTint(dim, c);
    fx(dim, 'wave_ring', c, { dir, size: radius * 1.15 });
    fx(dim, 'wave_dust', c, { dir, size: radius, count: 8, tint });
    if (t % 2 === 0) fx(dim, 'wave_line', c, { dir, size: radius, count: 5 });
    if (t % 2 === 1) fx(dim, 'debris', shift(c, 0, -radius * 0.4, 0), { size: 2 + radius * 0.4, count: 9, dir: { x: dir.x, y: 0.9, z: dir.z }, tint });
    if (t % 5 === 2) sound(dim, 'smash', c, 0.8, 1);
    if (t % 4 === 0) shake(dim, c, 30, 0.35, 0.3);
    for (const e of foesNear(dim, c, radius + 1.6)) {
      if (hit.has(e.id) || (o.only && !o.only(e))) continue;
      hit.add(e.id);
      const out = sub(middle(e), c), side = unit(along(out, dir, -dot(out, dir)));
      burst(dim, middle(e), dir, 1.8);
      if (power < 1) strike(e, { x: dir.x * 1.8, y: 0.7, z: dir.z * 1.8 }, 150, { by: o.by, size: 2 });
      else {
        // Nothing survives an all-effort punch, not even a boss.
        launch(e, { x: dir.x * 2.3 + side.x * 0.4, y: 0.85 + dir.y, z: dir.z * 2.3 + side.z * 0.4 }, { by: o.by, maxTicks: 14, size: 2.4 });
      }
    }
    if (crater) carve(crater, from, dir, r, u, d, STEP, radius);
    return false;
  });
}

/** Tear out one slice of the trench. @param {import('./blocks.js').Crater} crater @param {Vec} from @param {Vec} dir @param {Vec} r @param {Vec} u @param {number} d @param {number} step @param {number} radius */
function carve(crater, from, dir, r, u, d, step, radius) {
  const c = along(from, dir, d), n = Math.ceil(radius) + 1;
  const [cx, cy, cz] = [Math.floor(c.x), Math.floor(c.y), Math.floor(c.z)];
  for (let x = cx - n; x <= cx + n; x++) for (let y = cy + n; y >= cy - n; y--) for (let z = cz - n; z <= cz + n; z++) {
    const q = { x: x + 0.5 - from.x, y: y + 0.5 - from.y, z: z + 0.5 - from.z }, a = dot(q, dir);
    if (a < d - step / 2 || a >= d + step / 2) continue;
    const b = dot(q, r), h = dot(q, u) * (y < cy ? 1.12 : 1);     // a little flatter below
    const rough = 0.86 + 0.14 * Math.sin(x * 1.7 + z * 2.3 + y * 1.1);
    if (b * b + h * h <= radius * radius * rough) crumble(crater, { x, y, z });
  }
}
