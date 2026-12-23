// Realistic Guns - shooting, reloading, aiming and damage.
// Uses only the stable @minecraft/server 2.0.0 API, so no experimental toggles are needed.
import {
  world, system, EquipmentSlot, EntityDamageCause, GameMode, HudElement, HudVisibility,
  InputButton, ButtonState, InputMode, MolangVariableMap, Player,
} from "@minecraft/server";
import { GUNS } from "./guns.js";
import { toughness } from "./blocks.js";

const SCOPE_KEY = "\u00a71\u00a72\u00a73\u00a7r"; // invisible title text -> ui/hud_screen.json shows the scope
const CLEAR_KEY = "\u00a7r";
const GUN_IDS = Object.keys(GUNS);
const NOT_HOLDING = `!q.is_item_name_any('slot.weapon.mainhand',${GUN_IDS.map((g) => `'${g}'`).join(",")})`;
const IGNORED = new Set([
  "minecraft:item", "minecraft:xp_orb", "minecraft:arrow", "minecraft:thrown_trident", "minecraft:painting",
  "minecraft:leash_knot", "minecraft:area_effect_cloud", "minecraft:lightning_bolt", "minecraft:fishing_hook",
  "minecraft:falling_block", "minecraft:snowball", "minecraft:egg", "minecraft:ender_pearl",
  "minecraft:npc", "minecraft:agent", "minecraft:tripod_camera",
]);
const SOFT = /(^|[_:])(grass|sand|gravel|dirt|clay|wool|snow|leaves|log|wood|planks|mud|moss|farmland|soul_sand|hay_block)/;

/** @type {Map<string, any>} per-player state */
const players = new Map();
/** magazine contents, keyed by the unique id stamped on each gun */
const mags = new Map();
const dirty = new Set();

// ------------------------------------------------------------------ helpers
const add = (a, b, k = 1) => ({ x: a.x + b.x * k, y: a.y + b.y * k, z: a.z + b.z * k });
const sub = (a, b) => ({ x: a.x - b.x, y: a.y - b.y, z: a.z - b.z });
const len = (a) => Math.sqrt(a.x * a.x + a.y * a.y + a.z * a.z);
const norm = (a) => { const l = len(a) || 1; return { x: a.x / l, y: a.y / l, z: a.z / l }; };
const cross = (a, b) => ({ x: a.y * b.z - a.z * b.y, y: a.z * b.x - a.x * b.z, z: a.x * b.y - a.y * b.x });
const quiet = (fn) => { try { return fn(); } catch { return undefined; } };
const isCreative = (p) => quiet(() => p.getGameMode()) === GameMode.Creative;

/** forward / right / up vectors of the player's view */
function basis(dir) {
  const flat = Math.hypot(dir.x, dir.z);
  const right = flat < 1e-4 ? { x: 1, y: 0, z: 0 } : { x: -dir.z / flat, y: 0, z: dir.x / flat };
  return { right, up: cross(right, dir) };
}

function molang(vec, dist) {
  const m = new MolangVariableMap();
  m.setVector3("variable.dir", vec);
  if (dist !== undefined) m.setFloat("variable.dist", dist);
  return m;
}

function sound(dim, id, location, volume = 1, spread = 0.05) {
  quiet(() => dim.playSound(id, location, { volume, pitch: 1 + (Math.random() - 0.5) * 2 * spread }));
}

// ------------------------------------------------------------------ magazines
function loaded(uid) {
  if (!mags.has(uid)) mags.set(uid, Number(world.getDynamicProperty(`mag:${uid}`) ?? 0));
  return mags.get(uid);
}
function setLoaded(uid, n) { mags.set(uid, n); dirty.add(uid); }
function flush() {
  for (const uid of dirty) quiet(() => world.setDynamicProperty(`mag:${uid}`, mags.get(uid)));
  dirty.clear();
}

function reserve(player, ammo) {
  const inv = player.getComponent("minecraft:inventory")?.container;
  let n = 0;
  for (let i = 0; inv && i < inv.size; i++) {
    const it = inv.getItem(i);
    if (it?.typeId === ammo) n += it.amount;
  }
  return n;
}

function takeAmmo(player, ammo, want) {
  const inv = player.getComponent("minecraft:inventory")?.container;
  let got = 0;
  for (let i = 0; inv && i < inv.size && got < want; i++) {
    const it = inv.getItem(i);
    if (it?.typeId !== ammo) continue;
    const use = Math.min(it.amount, want - got);
    got += use;
    if (use === it.amount) inv.setItem(i, undefined);
    else { it.amount -= use; inv.setItem(i, it); }
  }
  return got;
}

// ------------------------------------------------------------------ player state
function stateOf(player) {
  let s = players.get(player.id);
  if (!s) {
    s = {
      gun: undefined, uid: undefined, slot: -1, held: false, press: false, next: 0, shots: 0, lastShot: -99,
      reload: undefined, aiming: false, scoped: false, zoomed: false, fovOk: true, hud: "", hudAt: 0, pose: "",
      poseAt: 0, dryAt: -99, marker: 0, head: false,
    };
    players.set(player.id, s);
  }
  return s;
}

function heldGun(player) {
  const slot = player.getComponent("minecraft:equippable")?.getEquipmentSlot(EquipmentSlot.Mainhand);
  const id = slot && quiet(() => slot.typeId);
  return { slot, gun: id ? GUNS[id] : undefined };
}

/** every gun carries its own magazine, so each one gets a unique id the first time it is held */
function identify(slot, gun) {
  let uid = slot.getDynamicProperty("guns:uid");
  if (!uid) {
    uid = `${Date.now().toString(36)}${Math.floor(Math.random() * 1e6).toString(36)}`;
    slot.setDynamicProperty("guns:uid", uid);
    setLoaded(uid, gun.mag); // a new gun comes with a full magazine
  }
  return uid;
}

function setZoom(player, s, fov) {
  if (fov) {
    s.zoomed = true;
    if (s.fovOk) {
      try { player.runCommand(`camera @s fov_set ${fov} 0.12 linear`); return; } catch { s.fovOk = false; }
    }
    // fallback: slowness narrows the field of view on every version
    quiet(() => player.addEffect("slowness", 12, { amplifier: fov < 25 ? 6 : 1, showParticles: false }));
  } else if (s.zoomed) {
    s.zoomed = false;
    if (s.fovOk) quiet(() => player.runCommand("camera @s fov_clear 0.1 linear"));
    else quiet(() => player.removeEffect("slowness"));
  }
}

function setScope(player, s, on) {
  if (on === s.scoped) return;
  s.scoped = on;
  quiet(() => player.onScreenDisplay.setTitle(on ? SCOPE_KEY : CLEAR_KEY,
    { fadeInDuration: 0, stayDuration: on ? 72000 : 1, fadeOutDuration: 0 }));
  quiet(() => player.onScreenDisplay.setHudVisibility(on ? HudVisibility.Hide : HudVisibility.Reset, [HudElement.Crosshair]));
}

function pose(player, s, name, force = false) {
  const now = system.currentTick;
  if (!force && s.pose === name && now - s.poseAt < 60) return; // refreshed so late joiners see it too
  s.pose = name;
  s.poseAt = now;
  quiet(() => player.playAnimation(`animation.guns.player.${name}`,
    { controller: "guns_pose", blendOutTime: 0.15, stopExpression: NOT_HOLDING }));
}

function putAway(player, s) {
  s.gun = s.uid = undefined;
  s.held = s.press = s.aiming = false;
  s.reload = undefined;
  s.pose = "";
  setZoom(player, s, 0);
  setScope(player, s, false);
  if (s.hud) { s.hud = ""; quiet(() => player.onScreenDisplay.setActionBar(" ")); }
}

// ------------------------------------------------------------------ HUD
function drawHud(player, s, gun) {
  const now = system.currentTick;
  let text;
  if (s.reload) {
    const t = Math.min(1, (now - s.reload.start) / s.reload.total);
    const n = Math.round(t * 12);
    text = `\u00a7l\u00a7eRELOADING \u00a7a${"|".repeat(n)}\u00a78${"|".repeat(12 - n)}`;
  } else {
    const n = loaded(s.uid);
    const spare = isCreative(player) ? "\u221e" : reserve(player, gun.ammo);
    const col = n === 0 ? "\u00a7c" : n <= gun.mag * 0.25 ? "\u00a76" : "\u00a7f";
    const mark = now < s.marker ? (s.head ? " \u00a7c\u00a7lHEADSHOT" : " \u00a7f\u00a7lx") : "";
    text = `\u00a7l\u00a77${gun.name}  ${col}${n}\u00a78/\u00a77${spare}${mark}`;
    if (n === 0 && spare === 0) text = `\u00a7l\u00a7c${gun.name}  NO AMMO`;
  }
  if (text !== s.hud || now - s.hudAt > 30) {
    s.hud = text;
    s.hudAt = now;
    quiet(() => player.onScreenDisplay.setActionBar(text));
  }
}

// ------------------------------------------------------------------ reloading
function startReload(player, s, gun) {
  if (s.reload) return;
  const have = loaded(s.uid);
  const creative = isCreative(player);
  const spare = creative ? gun.mag : reserve(player, gun.ammo);
  const want = Math.min(gun.mag - have, spare);
  if (want <= 0) return;
  const now = system.currentTick;
  const steps = [];
  let total;
  if (gun.shells) { // tube magazine: one shell every half second, then rack the pump
    for (let i = 0; i < want; i++) steps.push({ at: 4 + i * 10 + 8, snd: "guns.shell", give: 1 });
    total = 4 + want * 10 + 10;
    steps.push({ at: total - 9, snd: "guns.pump" });
  } else {
    total = gun.reload;
    if (!gun.blast) steps.push({ at: Math.round(total * 0.16), snd: gun.kind === "rifle" && gun.mag > 50 ? "guns.belt" : "guns.mag_out" });
    steps.push({ at: Math.round(total * 0.6), snd: gun.blast ? "guns.rocket_load" : "guns.mag_in", give: want });
    if (!gun.blast) steps.push({ at: Math.round(total * 0.8), snd: gun.scoped ? "guns.bolt" : "guns.charge" });
  }
  s.reload = { start: now, total, steps, uid: s.uid, creative };
  s.shots = 0;
  // the cooldown blocks firing on the client and drives the reload animation in the attachable
  quiet(() => player.startItemCooldown(`guns_${gun.id}`, total));
  pose(player, s, `reload_${gun.id}`, true);
}

function tickReload(player, s, gun) {
  const r = s.reload;
  const t = system.currentTick - r.start;
  while (r.steps.length && t >= r.steps[0].at) {
    const st = r.steps.shift();
    sound(player.dimension, st.snd, player.getHeadLocation());
    if (st.give) {
      const got = r.creative ? st.give : takeAmmo(player, gun.ammo, st.give);
      setLoaded(s.uid, Math.min(gun.mag, loaded(s.uid) + got));
    }
  }
  if (t >= r.total) {
    s.reload = undefined;
    s.press = false;
    pose(player, s, `hold_${gun.id}`, true);
  }
}

// ------------------------------------------------------------------ damage
/** entity id -> how much of a hit armour let through recently (used during hurt-immunity) */
const armour = new Map();

function hurt(target, amount, shooter) {
  const health = target.getComponent("minecraft:health");
  if (!health) return quiet(() => target.applyDamage(amount, { cause: EntityDamageCause.entityAttack, damagingEntity: shooter })) ?? false;
  if (target.typeId === "minecraft:player") {
    if (!world.gameRules.pvp) return false;
    const gm = target.getGameMode();
    if (gm === GameMode.Creative || gm === GameMode.Spectator) return false;
  }
  const before = health.currentValue;
  if (before <= 0) return false;
  const opts = { cause: EntityDamageCause.entityAttack, damagingEntity: shooter };
  const ok = quiet(() => target.applyDamage(amount, opts));
  const after = quiet(() => health.currentValue) ?? 0;
  if (ok && after < before) {
    armour.set(target.id, { k: Math.min(1, (before - after) / amount), t: system.currentTick });
    return true;
  }
  // Mobs ignore hits for half a second after being hurt. Automatic fire has to get through that,
  // but only when we know this mob really was hurt by a bullet a moment ago.
  const a = armour.get(target.id);
  if (!a || system.currentTick - a.t > 12) return false;
  const left = after - amount * a.k;
  if (left > 0) { quiet(() => health.setCurrentValue(left)); return true; }
  quiet(() => health.setCurrentValue(0.5));
  if (!quiet(() => target.applyDamage(1000, opts))) quiet(() => target.kill());
  return true;
}

function falloff(gun, d) {
  const [near, far, min] = gun.falloff;
  if (d <= near) return 1;
  if (d >= far) return min;
  return 1 - (1 - min) * ((d - near) / (far - near));
}

const HUMANOID = /player|zombie|husk|drowned|skeleton|stray|bogged|wither_skeleton|piglin|villager|pillager|vindicator|evocation|witch|wandering_trader|creeper|enderman|iron_golem/;

function isHeadshot(target, point) {
  const head = quiet(() => target.getHeadLocation());
  if (!head) return false;
  if (HUMANOID.test(target.typeId)) return point.y > head.y - 0.28;
  return len(sub(point, head)) < 0.45;
}

// ------------------------------------------------------------------ ballistics
const NORMALS = {
  Up: { x: 0, y: 1, z: 0 }, Down: { x: 0, y: -1, z: 0 }, North: { x: 0, y: 0, z: -1 },
  South: { x: 0, y: 0, z: 1 }, East: { x: 1, y: 0, z: 0 }, West: { x: -1, y: 0, z: 0 },
};

/** "dimension|x|y|z" -> damage a half-broken block has taken */
const cracked = new Map();
const MAX_BREAKS_PER_TICK = 24;
let breaks = 0, breakTick = -1;

/**
 * Spends the bullet's remaining breach points on a block.
 * Returns what is left once it is through, or 0 when the block held.
 */
function breach(dim, block, power) {
  const id = block.typeId;
  const need = toughness(id);
  if (need === Infinity || power <= 0 || !world.gameRules.mobGriefing) return 0;
  const { x, y, z } = block.location;
  const key = `${dim.id}|${x}|${y}|${z}`;
  const now = system.currentTick;
  const old = cracked.get(key);
  const taken = old && old.id === id && now - old.t < 200 ? old.n : 0;
  if (taken + power < need) {
    cracked.set(key, { id, n: taken + power, t: now });
    return 0;
  }
  if (breakTick !== now) { breakTick = now; breaks = 0; }
  if (++breaks > MAX_BREAKS_PER_TICK) return 0;
  cracked.delete(key);
  if (id === "minecraft:tnt" && world.gameRules.tntExplodes) {
    quiet(() => { block.setType("minecraft:air"); dim.spawnEntity("minecraft:tnt", { x: x + 0.5, y, z: z + 0.5 }); });
    return 0;
  }
  // "destroy" gives the vanilla break sound, particles and item drop
  const done = quiet(() => dim.runCommand(`setblock ${x} ${y} ${z} air destroy`));
  if (!done?.successCount) return 0;
  return Math.max(0.01, taken + power - need);
}

/** walks the ray through every block the bullet manages to break, up to the one that stops it */
function traceBlocks(dim, origin, dir, range, power) {
  let from = origin, travelled = 0;
  for (let i = 0; i < 6; i++) {
    const left = range - travelled;
    if (left <= 0.1) break;
    const hit = quiet(() => dim.getBlockFromRay(from, dir, {
      maxDistance: left, includePassableBlocks: false, includeLiquidBlocks: false }));
    if (!hit) break;
    const p = add(hit.block.location, hit.faceLocation);
    const at = travelled + len(sub(p, from));
    const stop = { distance: at, point: p, normal: NORMALS[hit.face] ?? NORMALS.Up, id: hit.block.typeId, broke: i > 0 };
    // only blocks in front of the nearest target matter, so the caller limits `range`
    power = breach(dim, hit.block, power * (1 - 0.3 * Math.min(1, at / 80)));
    if (power <= 0) return stop;
    from = add(p, dir, 0.02);
    travelled = at + 0.02;
  }
  return { distance: range, broke: travelled > 0 };
}

function targetsOnRay(dim, player, origin, dir, range, throughBlocks) {
  return (quiet(() => dim.getEntitiesFromRay(origin, dir, {
    maxDistance: range, ignoreBlockCollision: throughBlocks, includePassableBlocks: false, includeLiquidBlocks: false })) ?? [])
    .filter((h) => h.entity.id !== player.id && !IGNORED.has(h.entity.typeId))
    .sort((a, b) => a.distance - b.distance);
}

function shootRay(player, s, gun, origin, dir, muzzle, first) {
  const dim = player.dimension;
  // entities the bullet could reach without breaking anything come first: they shield the wall behind them
  const clear = targetsOnRay(dim, player, origin, dir, gun.range, false);
  const reach = clear.length > gun.pierce ? clear[gun.pierce].distance : gun.range;
  const wall = traceBlocks(dim, origin, dir, reach, gun.breach);
  const hits = wall.broke ? targetsOnRay(dim, player, origin, dir, Math.max(0.5, wall.distance), true) : clear;
  let end = wall.distance, pierce = gun.pierce, power = 1;
  let result = 0; // 1 = body, 2 = head
  for (const h of hits) {
    const e = h.entity;
    if (h.distance > wall.distance || !quiet(() => e.isValid)) continue;
    const point = add(origin, dir, h.distance);
    const head = isHeadshot(e, add(point, dir, 0.05));
    const dmg = gun.damage * falloff(gun, h.distance) * power * (head ? gun.head : 1);
    if (hurt(e, dmg, player)) {
      result = Math.max(result, head ? 2 : 1);
      quiet(() => dim.spawnParticle("minecraft:critical_hit_emitter", point));
      if (gun.knock && first) {
        quiet(() => e.applyKnockback({ x: dir.x * gun.knock, z: dir.z * gun.knock }, gun.knock * 0.35));
      }
    }
    if (pierce-- <= 0) { end = h.distance; break; }
    power *= 0.65;
  }
  if (end === wall.distance && wall.point) {
    const n = wall.normal, at = add(wall.point, n, 0.01);
    // holes linger only where the block cannot be shot away from behind them
    const solid = !world.gameRules.mobGriefing || toughness(wall.id) === Infinity;
    const mv = molang(n, solid ? 9 : 0.7);
    quiet(() => dim.spawnParticle("guns:bullet_hole", at, mv));
    if (first) {
      quiet(() => dim.spawnParticle(SOFT.test(wall.id) ? "guns:impact" : "guns:spark", at, mv));
      quiet(() => dim.spawnParticle("guns:impact", at, mv));
      if (Math.random() < 0.35 && !SOFT.test(wall.id)) sound(dim, "guns.ricochet", at, 0.7, 0.12);
    }
  }
  const stop = add(origin, dir, end), path = sub(stop, muzzle), d = len(path);
  if (d > 4) quiet(() => dim.spawnParticle("guns:tracer", add(muzzle, norm(path), 1.2), molang(norm(path), d - 1.2)));
  return result;
}

// ------------------------------------------------------------------ rockets
const rockets = [];
const ROCKET_SPEED = 2.5; // blocks per tick = 50 m/s

function launch(player, gun, muzzle, dir) {
  rockets.push({ dim: player.dimension, owner: player, self: { id: player.id }, gun, pos: muzzle, dir, flown: 0 });
}

function detonate(r, at) {
  const { dim, gun, owner } = r;
  const opts = { breaksBlocks: world.gameRules.mobGriefing, causesFire: false, allowUnderwater: true };
  const src = quiet(() => owner.isValid) ? owner : undefined;
  if (!quiet(() => dim.createExplosion(at, gun.blast, src ? { ...opts, source: src } : opts) || true)) {
    quiet(() => dim.createExplosion(at, gun.blast, opts));
  }
  sound(dim, "guns.explosion", at, 1.4);
  for (const p of quiet(() => dim.getPlayers({ location: at, maxDistance: 40 })) ?? []) {
    const d = len(sub(p.location, at));
    quiet(() => p.runCommand(`camerashake add @s ${Math.max(0.1, 1.2 - d * 0.03).toFixed(2)} 0.6 positional`));
  }
}

function tickRockets() {
  for (let i = rockets.length - 1; i >= 0; i--) {
    const r = rockets[i];
    const { dim, dir } = r;
    const block = quiet(() => dim.getBlockFromRay(r.pos, dir, {
      maxDistance: ROCKET_SPEED, includePassableBlocks: false, includeLiquidBlocks: false }));
    let hitAt = block ? len(sub(add(block.block.location, block.faceLocation), r.pos)) : Infinity;
    const target = targetsOnRay(dim, r.self, r.pos, dir, Math.min(ROCKET_SPEED, hitAt), true)[0];
    if (target && target.distance <= hitAt) {
      hitAt = target.distance;
      hurt(target.entity, r.gun.damage, r.owner);
    }
    if (hitAt < Infinity) {
      rockets.splice(i, 1);
      detonate(r, add(r.pos, dir, Math.max(0, hitAt - 0.15)));
      continue;
    }
    const mv = molang(dir, ROCKET_SPEED);
    if (r.flown) { // the first step starts at the shooter's eyes, so a wall right in front is never skipped
      quiet(() => dim.spawnParticle("guns:rocket_flame", add(r.pos, dir, -0.8), mv));
      quiet(() => dim.spawnParticle("guns:rocket", r.pos, mv));
      quiet(() => dim.spawnParticle("guns:rocket_trail", add(r.pos, dir, -1), mv));
    }
    if (r.flown % 4 === 0) sound(dim, "guns.rocket", r.pos, 0.8);
    r.pos = add(r.pos, dir, ROCKET_SPEED);
    r.dir = norm({ x: dir.x, y: dir.y - 0.0035, z: dir.z }); // the grenade drops a little at long range
    const y = r.pos.y, range = quiet(() => dim.heightRange);
    if (++r.flown > r.gun.range / ROCKET_SPEED || (range && (y < range.min || y > range.max + 40))) rockets.splice(i, 1);
  }
}

function fire(player, s, gun) {
  const dim = player.dimension;
  const origin = player.getHeadLocation();
  const dir = player.getViewDirection();
  const { right, up } = basis(dir);
  const now = system.currentTick;

  // recoil bloom: long bursts, running and jumping all open up the group
  s.shots = now - s.lastShot > gun.interval + 6 ? 0 : s.shots + 1;
  s.lastShot = now;
  const v = player.getVelocity();
  let spread = s.aiming ? gun.ads_spread : gun.spread;
  if (gun.auto) spread *= 0.55 + Math.min(1.1, s.shots * 0.12);
  spread *= 1 + Math.min(1.2, Math.hypot(v.x, v.z) * (s.aiming ? 2 : 4));
  if (!player.isOnGround && !player.isInWater) spread *= 1.7;

  const side = s.aiming ? 0 : 0.2;
  const muzzle = add(add(add(origin, dir, gun.muzzle + 0.35), right, side), up, s.aiming ? -0.08 : -0.2);
  let best = 0;
  if (gun.blast) {
    const r = Math.tan((spread * Math.PI) / 180) * Math.random(), a = Math.random() * Math.PI * 2;
    launch(player, gun, origin, norm(add(add(dir, right, Math.cos(a) * r), up, Math.sin(a) * r)));
    for (let i = 1; i < 4; i++) quiet(() => dim.spawnParticle("guns:rocket_trail", add(origin, dir, -i), molang(dir))); // backblast
  } else for (let i = 0; i < gun.pellets; i++) {
    const a = Math.random() * Math.PI * 2;
    const r = Math.tan((spread * Math.PI) / 180) * Math.sqrt(Math.random());
    const d = norm(add(add(dir, right, Math.cos(a) * r), up, Math.sin(a) * r));
    best = Math.max(best, shootRay(player, s, gun, origin, d, muzzle, i === 0));
  }

  sound(dim, `guns.${gun.sound}`, origin, gun.volume, 0.03);
  quiet(() => player.runCommand(`camerashake add @s ${gun.shake * (s.aiming ? 0.7 : 1)} 0.12 rotational`));
  quiet(() => dim.spawnParticle("guns:muzzle_smoke", muzzle, molang(dir)));
  for (const other of dim.getPlayers({ location: origin, maxDistance: 64 })) {
    if (other.id !== player.id) quiet(() => other.spawnParticle("guns:muzzle_flash", muzzle));
  }
  const port = add(add(add(origin, dir, 0.45), right, side + 0.06), up, -0.14);
  const eject = add(add(right, up, 0.55), dir, -0.15);
  const kick = () => {
    quiet(() => dim.spawnParticle(gun.shells ? "guns:casing_shell" : "guns:casing", port, molang(eject)));
    if (!gun.shells && player.isOnGround && Math.random() < 0.4) { // brass tinkling on the floor
      system.runTimeout(() => sound(dim, "guns.casing", player.isValid ? player.location : origin, 0.5, 0.1), 9);
    }
  };
  if (gun.shells || gun.scoped) { // manual action: cycled a moment later
    system.runTimeout(() => {
      if (!player.isValid || heldGun(player).gun !== gun || s.reload) return;
      sound(player.dimension, gun.shells ? "guns.pump" : "guns.bolt", player.getHeadLocation());
      kick();
    }, gun.shells ? 5 : 9);
  } else if (!gun.blast) kick();

  if (best) {
    s.marker = now + 8;
    s.head = best === 2;
    quiet(() => player.playSound(best === 2 ? "guns.headshot" : "guns.hit", { volume: 0.7 }));
  }
}

// ------------------------------------------------------------------ main loop
function tickPlayer(player) {
  const s = stateOf(player);
  const { slot, gun } = heldGun(player);
  if (!gun || player.getGameMode() === GameMode.Spectator || (player.getComponent("minecraft:health")?.currentValue ?? 1) <= 0) {
    if (s.gun) putAway(player, s);
    return;
  }
  const now = system.currentTick;
  const uid = identify(slot, gun);
  if (uid !== s.uid) { // drew a different gun
    if (s.gun) putAway(player, s);
    s.gun = gun;
    s.uid = uid;
    s.held = s.press = false;
    s.next = now + 6;
    greet(player);
  }

  if (s.reload) tickReload(player, s, gun);

  const aim = player.isSneaking && !s.reload;
  if (aim !== s.aiming) {
    s.aiming = aim;
    if (aim) setZoom(player, s, gun.zoom);
    else setZoom(player, s, 0);
  } else if (aim && !s.fovOk && now % 5 === 0) setZoom(player, s, gun.zoom);
  setScope(player, s, aim && gun.scoped);

  if (!s.reload) {
    pose(player, s, `hold_${gun.id}`);
    const n = loaded(uid);
    if ((s.held && gun.auto) || s.press) {
      if (n <= 0) {
        s.press = false;
        if (reserve(player, gun.ammo) > 0 || isCreative(player)) startReload(player, s, gun);
        else if (now - s.dryAt > 8) { s.dryAt = now; sound(player.dimension, "guns.dry", player.getHeadLocation()); }
      } else if (now >= s.next) {
        s.press = false;
        s.next = now + gun.interval;
        setLoaded(uid, n - 1);
        fire(player, s, gun);
      } else if (gun.auto || s.next - now > 3) s.press = false; // too early: ignore, but buffer quick taps
    } else if (n <= 0 && now - s.lastShot > (gun.blast ? 14 : 8)) startReload(player, s, gun);
    // nothing left at all: keep the gun "cooling down" so the client does not play a firing animation
    if (!s.reload && loaded(uid) <= 0 && !isCreative(player) && reserve(player, gun.ammo) === 0) {
      quiet(() => player.startItemCooldown(`guns_${gun.id}`, 3));
    }
  }
  drawHud(player, s, gun);
}

system.runInterval(() => {
  for (const player of world.getAllPlayers()) {
    try { tickPlayer(player); } catch (e) { if (system.currentTick % 100 === 0) console.warn(`[guns] ${e}\n${e?.stack ?? ""}`); }
  }
  if (rockets.length) quiet(tickRockets);
  if (system.currentTick % 40 === 0) {
    flush();
    for (const [key, c] of cracked) if (system.currentTick - c.t > 200) cracked.delete(key);
    for (const [id, a] of armour) if (system.currentTick - a.t > 40) armour.delete(id);
  }
}, 1);

// ------------------------------------------------------------------ input
function trigger(player, item, held) {
  const gun = item && GUNS[item.typeId];
  if (!gun) return;
  const s = stateOf(player);
  s.press = true;
  if (held) s.held = true;
}
function release(player) {
  const s = players.get(player.id);
  if (s) s.held = false;
}
world.afterEvents.itemUse.subscribe((e) => trigger(e.source, e.itemStack, false));
world.afterEvents.itemStartUse.subscribe((e) => trigger(e.source, e.itemStack, true));
world.afterEvents.itemStopUse.subscribe((e) => release(e.source));
world.afterEvents.itemReleaseUse.subscribe((e) => release(e.source));

// Touch players tap directly on a mob that is close by: treat that tap as pulling the trigger.
world.afterEvents.entityHitEntity.subscribe((e) => {
  const p = e.damagingEntity;
  if (!(p instanceof Player) || quiet(() => p.inputInfo.lastInputModeUsed) !== InputMode.Touch) return;
  const s = players.get(p.id);
  if (s?.gun) s.press = true;
});

// Crouch + jump = reload early.
world.afterEvents.playerButtonInput.subscribe((e) => {
  const s = players.get(e.player.id);
  if (s?.gun && e.player.isSneaking) startReload(e.player, s, s.gun);
}, { buttons: [InputButton.Jump], state: ButtonState.Pressed });

world.afterEvents.playerLeave.subscribe((e) => { players.delete(e.playerId); flush(); });
world.afterEvents.playerSpawn.subscribe((e) => {
  // a zoom or scope left over from the last session must not stick
  quiet(() => e.player.runCommand("camera @s fov_clear"));
  quiet(() => e.player.onScreenDisplay.setHudVisibility(HudVisibility.Reset, [HudElement.Crosshair]));
  players.delete(e.player.id);
});

function greet(player) {
  if (player.getDynamicProperty("guns:greeted")) return;
  player.setDynamicProperty("guns:greeted", true);
  const touch = quiet(() => player.inputInfo.lastInputModeUsed) === InputMode.Touch;
  player.sendMessage([
    "\u00a7l\u00a76Realistic Guns\u00a7r",
    `\u00a7eFire:\u00a7r ${touch ? "hold the screen, or press the FIRE button" : "hold Use (right click / left trigger)"}`,
    "\u00a7eAim:\u00a7r crouch  \u00a77(AWM opens its scope)",
    "\u00a7eReload:\u00a7r automatic when empty, or crouch + jump",
    "\u00a7eBlocks:\u00a7r keep shooting to break through walls; the RPG-7 blows them up",
    "\u00a7eAmmo:\u00a7r craft it, or take it from the Equipment tab in Creative",
  ].join("\n"));
}
