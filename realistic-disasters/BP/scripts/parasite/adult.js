// The adult worm: hears steps, digs through soft ground as a moving mound, bursts out, swallows, grows and builds nests.
import { EntityDamageCause, InputMode, InputPermissionCategory, system, world } from "@minecraft/server";
import { ADULT, INFECTION, LIMIT } from "../config.js";
import { HUD, bar, hide, show } from "../core/hud.js";
import { dustOf, sound, spark } from "../core/fx.js";
import { alive, coverOf, hurt, living, mortal, open, push } from "../core/people.js";
import { flash, jolt, wantFog, wantShake } from "../core/senses.js";
import { drop, effect, lock, unlock } from "../core/cleanup.js";
import { pressesSince } from "../core/presses.js";
import { blockAt, isOpen, isSoft } from "../core/blocks.js";
import { fly } from "../core/debris.js";
import { groundOf } from "../core/ground.js";
import { TAU, chance, clamp, dist, flat, irnd, rnd, safe, toward, tr } from "../core/util.js";
import { mayBreak } from "../core/settings.js";
import { raining, running } from "../core/disaster.js";
import { fightForm } from "../ui/fight.js";
import { daylight } from "./larva.js";
import { infect, killBy } from "./infection.js";
import { startNest } from "./nest.js";

export const ADULT_ID = "rdp:adult_worm";
/**
 * @typedef {{e: any, state: string, since: number, target: any, place: any, heard: number, mound: any, size: number, age: number, home: any, homeFor: number,
 *   meal: number, next: number, stuck: number, spot: any, up: number, away?: {x: number, z: number, until: number}, snapped?: boolean, cold?: boolean, prey?: {player: any, since: number, last: number, hits: number, taps: number, form: boolean, slips: number}}} Worm
 */
/** @type {Map<string, Worm>} */
const worms = new Map();
export const wormOf = (e) => worms.get(e.id);
export const adultCount = () => worms.size;

// ---------------------------------------------------------------- noise
/** Loud things a player did: until when they are felt and where. @type {Map<string, {until: number, at: any, last: any, moved: number}>} */
const noises = new Map();
function noiseOf(player) {
  let n = noises.get(player.id);
  if (!n) noises.set(player.id, (n = { until: 0, at: player.location, last: player.location, moved: 0 }));
  return n;
}
/** Digging, placing blocks and fighting can be felt far away. */
export function loud(player) { noiseOf(player).until = system.currentTick + ADULT.loudTicks; }
/** How far away somebody can be felt right now. */
export function loudness(player, tick) {
  const n = noiseOf(player), step = n.moved;
  if (n.until > tick) return ADULT.loud;
  if (step < 0.02) return player.isSneaking ? 0 : 2;
  if (player.isSneaking) return ADULT.sneak;
  return player.isSprinting || player.isJumping || step > 0.24 ? ADULT.loud : ADULT.walk;
}
function listen(tick) {
  for (const p of world.getAllPlayers()) {
    const n = noiseOf(p), l = p.location;
    n.moved = Math.hypot(l.x - n.last.x, l.z - n.last.z) / 5;
    n.last = l;
    if (p.isJumping) n.until = Math.max(n.until, tick + 20);
  }
}
export const forgetNoise = (id) => { noises.delete(id); };

// ---------------------------------------------------------------- birth and growth
/** The worm that leaves a dead host: half grown, full size after three minutes. */
export function hatchAdult(dim, at) {
  const near = safe(() => dim.getEntities({ type: ADULT_ID, location: at, maxDistance: 64 }).length, 0);
  if (near >= LIMIT.adults) return undefined;
  const e = safe(() => dim.spawnEntity(ADULT_ID, { x: at.x, y: at.y + 0.1, z: at.z }));
  if (!e) return undefined;
  e.setDynamicProperty("rdp:size", 0.5);
  const w = adopt(e);
  grow(w, 0.5);
  setState(w, "burst");
  w.up = system.currentTick + 120;
  sound(dim, "rdp.worm.scream", at, 1, 1.2);
  return e;
}
function adopt(e) {
  let w = worms.get(e.id);
  if (w) return w;
  const size = Number(e.getDynamicProperty("rdp:size") ?? 1);
  w = { e, state: "above", since: system.currentTick, target: undefined, place: undefined, heard: -999, mound: undefined, size, age: Number(e.getDynamicProperty("rdp:age") ?? (size < 1 ? 0 : 999)),
    home: e.location, homeFor: Number(e.getDynamicProperty("rdp:home") ?? 0), meal: 0, next: 0, stuck: 0, spot: undefined, up: system.currentTick + 60, prey: undefined };
  worms.set(e.id, w);
  safe(() => e.triggerEvent("rdp:surface"));
  safe(() => e.setProperty("rdp:state", "idle"));
  if (size !== 1) grow(w, size);
  return w;
}
function grow(w, size) {
  w.size = clamp(Math.round(size * 10) / 10, 0.5, ADULT.maxSize);
  safe(() => w.e.triggerEvent(`rdp:size_${Math.round(w.size * 100)}`));
  safe(() => w.e.setDynamicProperty("rdp:size", w.size));
}

const LOOK = { above: "idle", burst: "ambush", dig: "burrow", rest: "burrow", warn: "burrow", dive: "dive", swallow: "swallow", bite: "bite" };
function setState(w, state) {
  w.state = state;
  w.since = system.currentTick;
  safe(() => w.e.setProperty("rdp:state", LOOK[state] ?? "idle"));
}

// ---------------------------------------------------------------- every tick
export function tickAdults(tick) {
  if (tick % 5 === 0) listen(tick);
  if (tick % 20 === 0) find();
  for (const [id, w] of worms) {
    if (!w.e.isValid || !alive(w.e)) { worms.delete(id); drop(w.mound); if (w.prey) letGo(w, false); continue; }
    try {
      step(w, tick);
    } catch (e) {
      console.warn(`[RDP] adult worm: ${e}\n${e?.stack ?? ""}`);
      if (w.prey) letGo(w, false);
      setState(w, "above");
    }
  }
}
function find() {
  for (const id of new Set(world.getAllPlayers().map((p) => p.dimension.id))) for (const e of safe(() => world.getDimension(id).getEntities({ type: ADULT_ID }), [])) if (e.isValid && alive(e)) adopt(e);
}

function step(w, tick) {
  const { e } = w, p = e.location, { dimension: dim } = e, age = tick - w.since;
  if (tick % 20 === 0) slow(w, p, dim, tick);
  if (!e.isValid) return;
  switch (w.state) {
    case "swallow": digest(w, tick); return;
    case "burst":
      // It snaps at whoever it has thrown up, on the way down.
      if (age >= 12 && !w.snapped && w.target?.isValid && safe(() => w.target.getVelocity().y < 0.05, true)) { w.snapped = true; maybeSwallow(w, true); }
      if (w.state === "burst" && age > 34) setState(w, "above");
      return;
    case "bite": if (age > 12) setState(w, "above"); return;
    case "above": above(w, p, dim, tick); return;
    case "dive":
      if (age < 16) return;
      safe(() => e.triggerEvent("rdp:burrow"));
      safe(() => e.teleport({ x: p.x, y: p.y - ADULT.depth, z: p.z }));
      // Too near for a good attack: it goes away first and comes back.
      if (w.target?.isValid && w.place && flat(w.target.location, p) < ADULT.runUp) {
        const a = toward(w.target.location, p), k = ADULT.runUp + 2;
        w.away = { x: w.target.location.x + a.x * k, z: w.target.location.z + a.z * k, until: tick + 70 };
      }
      setState(w, w.place ? "dig" : "rest");
      return;
    case "warn": warn(w, dim, age); return;
    default: under(w, p, dim, tick);
  }
}

/** Things that need a look only once per second: sun, cold, growing up, the home. */
function slow(w, p, dim, tick) {
  const { e } = w, outside = w.state === "above" || w.state === "burst" || w.state === "bite";
  if (outside && dim.id === "minecraft:overworld" && daylight() && !raining() && !e.isInWater && coverOf(e) === 0) {
    hurt(e, ADULT.sunDamage, EntityDamageCause.temperature);
    spark(dim, "rdp:steam", { x: p.x, y: p.y + 0.9, z: p.z }, { size: 0.5 });
    if (!e.isValid) return;
  }
  const cold = /snow|ice/.test(blockAt(dim, Math.floor(p.x), Math.floor(p.y - 0.3), Math.floor(p.z))?.typeId ?? "") || running.some((d) => d.kind === "blizzard" && d.part === "peak");
  w.cold = cold;
  if (cold) safe(() => e.addEffect("slowness", 40, { amplifier: 1, showParticles: false }));
  if (w.age < INFECTION.halfGrown) {
    w.age++;
    const size = Math.max(w.size, Math.floor((0.5 + (w.age / INFECTION.halfGrown) * 0.5) * 10) / 10);
    if (size > w.size) grow(w, size);
    if (w.age % 10 === 0) safe(() => e.setDynamicProperty("rdp:age", w.age));
  }
  if (tick % 200 === 0) {
    if (flat(w.home, p) > 24) { w.home = p; w.homeFor = 0; } else w.homeFor += 10;
    safe(() => e.setDynamicProperty("rdp:home", w.homeFor));
    if (w.homeFor >= ADULT.nestAfter && mayBreak()) { w.homeFor = 0; startNest(dim, w.home, 14); }
  }
}

/** The loudest player near enough to be felt. */
function sense(w, p, dim, tick) {
  let best, most = 0;
  for (const pl of dim.getPlayers()) {
    if (!mortal(pl) || !alive(pl)) continue;
    const d = dist(pl.location, p), r = loudness(pl, tick);
    if (d < r && r - d + 1 > most) { most = r - d + 1; best = pl; }
  }
  if (best) { w.target = best; w.place = { ...best.location }; w.heard = tick; }
  return best;
}
/** Can it go through the ground of this column? Gives the height of the surface. */
function soil(dim, x, z) {
  const g = groundOf(dim, Math.floor(x), Math.floor(z));
  if (!g || !isSoft(g.typeId)) return undefined;
  const above = blockAt(dim, g.x, g.y + 1, g.z);
  return above && (isOpen(above.typeId) || isSoft(above.typeId)) ? g.y : undefined;
}

// ---------------------------------------------------------------- under the ground
function under(w, p, dim, tick) {
  const { e } = w;
  if (tick % 5 === 0) sense(w, { x: p.x, y: p.y + ADULT.depth, z: p.z }, dim, tick);
  if (w.state === "rest") {
    if (w.place && tick - w.heard < 200) setState(w, "dig");
    else {
      drop(w.mound);
      w.mound = undefined;
      // Nobody to hear: at night it comes up by itself now and then to look for animals.
      if (tick - w.since > 500 && !daylight() && tick % 100 === 0 && soil(dim, p.x, p.z) !== undefined && living(dim, { x: p.x, y: p.y + 4, z: p.z }, 14).some((m) => edible(m))) burst(w, { x: p.x, y: p.y + ADULT.depth, z: p.z }, dim);
    }
    return;
  }
  const { place } = w;
  if (!place || tick - w.heard > 260) { w.place = undefined; setState(w, "rest"); return; }
  if (w.away && (tick > w.away.until || flat(w.away, p) < 1.5)) w.away = undefined;
  const hunt = tick - w.heard < 40, d = toward(p, w.away ?? place), v = ADULT.digSpeed[hunt ? 1 : 0] * (w.cold ? 0.5 : 1);
  // Steer around everything that is not soft ground.
  const a = Math.atan2(d.z, d.x);
  let to;
  for (const turn of [0, 0.5, -0.5, 1, -1, 1.5, -1.5]) {
    const x = p.x + Math.cos(a + turn) * v, z = p.z + Math.sin(a + turn) * v, y = soil(dim, x + Math.cos(a + turn) * 0.6, z + Math.sin(a + turn) * 0.6);
    if (y !== undefined) { to = { x, y: y + 1, z }; break; }
  }
  if (d.d < 1.3 && !w.away) {
    const t = w.target;
    if (t?.isValid && alive(t) && flat(t.location, p) < 2.4 && w.next < tick) { w.spot = { ...t.location }; prepare(w, dim); return; }
    if (hunt) return;
    // It lost the sound: search around the last place.
    const r = rnd(TAU);
    w.place = { x: place.x + Math.cos(r) * 5, y: place.y, z: place.z + Math.sin(r) * 5 };
    return;
  }
  if (!to) {
    w.away = undefined;
    // Stone, wood or metal ahead. After a while it comes up here and crawls on, but never through the floor.
    if (++w.stuck > 60 && !(daylight() && !raining())) { w.stuck = 0; const y = soil(dim, p.x, p.z); if (y !== undefined) burst(w, { x: p.x, y: y + 1, z: p.z }, dim); }
    return;
  }
  w.stuck = Math.max(0, w.stuck - 1);
  safe(() => e.teleport({ x: to.x, y: to.y - ADULT.depth, z: to.z }, { rotation: { x: 0, y: (Math.atan2(to.z - p.z, to.x - p.x) * 360) / TAU - 90 } }));
  mound(w, dim, to, tick);
}
/** The heap of earth that moves over the ground. */
function mound(w, dim, to, tick) {
  if (!w.mound?.isValid) w.mound = effect(dim, "rdp:mound", to);
  if (!w.mound) return;
  const m = w.mound, l = m.location;
  if (dist(l, to) > 2.5) safe(() => m.teleport(to));
  else {
    const v = safe(() => m.getVelocity(), { x: 0, y: 0, z: 0 });
    push(m, to.x - l.x - v.x, clamp(to.y - l.y, -0.5, 0.5) - v.y, to.z - l.z - v.z);
  }
  if (tick % 5 === 0) {
    const [r, g, b] = dustOf(blockAt(dim, Math.floor(to.x), Math.floor(to.y - 0.5), Math.floor(to.z))?.typeId ?? "minecraft:dirt");
    spark(dim, "rdp:puff", { x: to.x, y: to.y + 0.3, z: to.z }, { r, g, b, size: 0.5 });
  }
  if (tick % 14 === 0) sound(dim, "rdp.worm.dig", to, 1, rnd(0.85, 1.05));
}

/** One second of warning: the ground shakes and dust rises in a circle. */
function prepare(w, dim) {
  setState(w, "warn");
  sound(dim, "rdp.worm.dig", w.spot, 1, 0.6);
}
function warn(w, dim, age) {
  const s = w.spot;
  if (age % 5 === 0) spark(dim, "rdp:dust_ring", { x: s.x, y: s.y + 0.1, z: s.z }, { r: 0.5, g: 0.38, b: 0.25, size: 2 });
  for (const p of dim.getPlayers({ location: s, maxDistance: 12 })) wantShake(p, 0.5 * (1 - dist(p.location, s) / 14));
  if (age < ADULT.warn) return;
  const y = soil(dim, s.x, s.z);
  if (y === undefined || Math.abs(y + 1 - s.y) > 3) { w.next = system.currentTick + 40; setState(w, "dig"); return; } // the floor is too hard here
  burst(w, { x: s.x, y: y + 1, z: s.z }, dim);
}
/** Out of the ground, right under its prey. */
function burst(w, at, dim) {
  const { e } = w, tick = system.currentTick;
  drop(w.mound);
  w.mound = undefined;
  safe(() => e.teleport(at));
  safe(() => e.triggerEvent("rdp:surface"));
  setState(w, "burst");
  w.snapped = false;
  w.up = tick + irnd(ADULT.surfaceTicks[0], ADULT.surfaceTicks[1]);
  w.next = tick + 60;
  sound(dim, "rdp.worm.scream", at, 1, 1.1 - w.size * 0.15);
  sound(dim, "rdp.worm.burst", at, 1, 0.75);
  const id = blockAt(dim, Math.floor(at.x), Math.floor(at.y - 0.5), Math.floor(at.z))?.typeId ?? "minecraft:dirt", [r, g, b] = dustOf(id);
  spark(dim, "rdp:chips", { x: at.x, y: at.y + 0.4, z: at.z }, { r, g, b, n: 24 });
  spark(dim, "rdp:puff", { x: at.x, y: at.y + 0.5, z: at.z }, { r, g, b, size: 1.6 });
  const area = { dim, at, radius: 14, breaking: false, touch: undefined };
  for (let i = 0; i < 4; i++) { const a = rnd(TAU); fly(area, Math.floor(at.x), Math.floor(at.y), Math.floor(at.z), id, Math.cos(a) * 0.22, 0.45, Math.sin(a) * 0.22, false); }
  for (const p of dim.getPlayers({ location: at, maxDistance: 14 })) jolt(p, 1.4 * (1 - dist(p.location, at) / 16), 0.5);
  for (const m of living(dim, at, ADULT.burstReach + 0.6)) {
    if (m.id === e.id || m.typeId.startsWith("rdp:") || !open(e, m)) continue;
    hurt(m, ADULT.burstDamage * clamp(w.size, 0.6, 1.4), EntityDamageCause.entityAttack, e);
    const a = toward(at, m.location);
    if (m.typeId === "minecraft:player") safe(() => /** @type {any} */ (m).applyKnockback({ x: a.x * 0.35, z: a.z * 0.35 }, ADULT.burstLift));
    else push(m, a.x * 0.2, ADULT.burstLift * 0.8, a.z * 0.2);
  }
}

// ---------------------------------------------------------------- above the ground
const pet = (m) => !!m.nameTag || m.hasComponent("minecraft:is_tamed");
const edible = (m) => m.isValid && m.typeId !== "minecraft:player" && !m.typeId.startsWith("rdp:") && !pet(m) && /cow|pig$|sheep|chicken|goat|villager|rabbit|mooshroom|wolf|fox|llama|horse|donkey|zombie$|husk/.test(m.typeId);

function above(w, p, dim, tick) {
  if (tick % 10 === 0) {
    sense(w, p, dim, tick);
    if (maybeSwallow(w, false)) return;
    if (w.meal < tick) {
      const m = living(dim, p, 2.2 + w.size).find((o) => o.id !== w.e.id && edible(o) && open(w.e, o));
      if (m) { gulp(w, m, dim, tick); return; }
    }
    if (chance(0.05)) sound(dim, "rdp.worm.breathe", p, 0.9, 1.1 - w.size * 0.15);
  }
  const burning = daylight() && !raining() && coverOf(w.e) === 0;
  if (tick < w.up && !(burning && tick - w.since > 50)) return;
  if (tick % 10) return;
  // Back into the ground where it is soft.
  if (w.e.isOnGround && soil(dim, p.x, p.z) !== undefined) {
    sound(dim, "rdp.worm.dig", p, 1, 0.8);
    spark(dim, "rdp:puff", { x: p.x, y: p.y + 0.4, z: p.z }, { r: 0.5, g: 0.38, b: 0.25, size: 1.3 });
    setState(w, "dive");
  }
}
/** It swallows animals and grows with every meal. Named and tamed animals are left alone. */
function gulp(w, m, dim, tick) {
  const at = m.location;
  w.meal = tick + 160;
  setState(w, "bite");
  safe(() => w.e.setProperty("rdp:fed", true));
  sound(dim, "rdp.worm.swallow", at, 1, 0.9);
  spark(dim, "rdp:slime", { x: at.x, y: at.y + 0.6, z: at.z }, { n: 10 });
  safe(() => m.remove());
  if (w.size >= 1) grow(w, w.size + ADULT.growPerMeal);
  system.runTimeout(() => safe(() => w.e.isValid && w.e.setProperty("rdp:fed", false)), 1200);
}

// ---------------------------------------------------------------- swallowing a player
function maybeSwallow(w, ambush) {
  const t = w.target, tick = system.currentTick;
  if (!t?.isValid || w.prey || !alive(t) || !mortal(t) || w.meal > tick || w.size < 0.8) return false;
  if (dist(t.location, w.e.location) > (ambush ? 6 : 2.4 + w.size) || !open(w.e, t)) return false; // never through a wall
  const weak = t.getComponent("minecraft:health").currentValue <= ADULT.swallowBelow;
  if (!weak && !(ambush && chance(ADULT.swallowChance))) return false;
  return swallow(w, t);
}
export function swallow(w, player) {
  const tick = system.currentTick;
  lock(player, InputPermissionCategory.Dismount);
  if (!safe(() => w.e.getComponent("minecraft:rideable").addRider(player), false)) { unlock(player, InputPermissionCategory.Dismount); return false; }
  w.prey = { player, since: tick, last: tick, hits: 0, taps: 0, form: false, slips: 0 };
  setState(w, "swallow");
  sound(w.e.dimension, "rdp.worm.swallow", w.e.location, 1, 0.8);
  flash(player, [0.35, 0, 0], 0.15, 0.4, 0.5);
  jolt(player, 0.9, 1);
  show(player, "gut", tr("rdp.gut.start"), HUD.urgent + 1, 1.5);
  return true;
}
/** Hits from inside reach the worm. */
export function hitInside(worm, player) {
  const w = worms.get(worm.id);
  if (w?.prey?.player.id === player.id) w.prey.hits++;
}
export const swallowed = (player) => [...worms.values()].some((w) => w.prey?.player.id === player.id);

function digest(w, tick) {
  const { prey: q, e } = w, { player } = q, { dimension: dim } = e, age = tick - q.since;
  if (!player.isValid || !alive(player)) { letGo(w, false); return; }
  if (!mortal(player)) { letGo(w, false); return; }
  // Put back whoever slips out too early.
  if (tick % 3 === 0 && !safe(() => e.getComponent("minecraft:rideable").getRiders().some((r) => r.id === player.id), false)) {
    if (++q.slips > 12) { letGo(w, true); return; }
    safe(() => e.getComponent("minecraft:rideable").addRider(player));
  }
  wantFog(player, "gut", 1, "p");
  if (tick % 22 === 0) { sound(dim, "rdp.worm.chew", player.location, 1, 0.8); jolt(player, 0.35, 0.4); }
  const presses = pressesSince(player, q.since), won = Math.max(q.hits / ADULT.hits, presses / ADULT.presses, q.taps / ADULT.taps);
  if (tick % 4 === 0) show(player, "gut", tr("rdp.gut.fight", bar(won), Math.max(0, Math.ceil(ADULT.swallowSeconds - age / 20))), HUD.urgent + 1, 1);
  if (!q.form && age > 45 && !presses && !q.hits && safe(() => player.inputInfo.lastInputModeUsed) === InputMode.Touch) {
    q.form = true;
    fightForm(player, () => { q.taps++; sound(dim, "rdp.worm.squish", player.location, 1); }, () => w.prey === q);
  }
  if (won >= 1) { letGo(w, true); return; }
  if (age >= ADULT.swallowSeconds * 20) { finish(w, player); return; }
  if (age && age % ADULT.swallowHurt === 0) {
    if (player.getComponent("minecraft:health").currentValue <= 2) finish(w, player);
    else hurt(player, 2, EntityDamageCause.override);
  }
}
function finish(w, player) {
  if (!killBy(player, "rdp.death.swallowed")) { letGo(w, true); return; }
  if (w.size >= 1) grow(w, w.size + ADULT.growPerMeal);
  letGo(w, false);
}
/** Ends the swallowing in every case: the controls are unlocked, and whoever lives is spat out. */
function letGo(w, won) {
  const q = w.prey;
  w.prey = undefined;
  if (!q) return;
  const { player } = q, tick = system.currentTick;
  w.meal = tick + 240;
  if (w.e.isValid) { safe(() => w.e.getComponent("minecraft:rideable").ejectRiders()); setState(w, "bite"); w.up = tick + 40; w.next = tick + 100; }
  if (!player.isValid) return;
  unlock(player, InputPermissionCategory.Dismount);
  hide(player, "gut");
  if (!won || !alive(player)) return;
  const p = player.location, dir = w.e.isValid ? safe(() => w.e.getViewDirection(), { x: 1, z: 0 }) : { x: 1, z: 0 };
  sound(player.dimension, "rdp.worm.spit", p, 1, 1);
  spark(player.dimension, "rdp:slime", { x: p.x, y: p.y + 1, z: p.z }, { n: 20 });
  system.runTimeout(() => safe(() => player.isValid && player.applyKnockback({ x: dir.x * 1.6, z: dir.z * 1.6 }, 0.5)), 1);
  safe(() => player.addEffect("slowness", 60, { amplifier: 1, showParticles: false }));
  if (w.e.isValid) hurt(w.e, 8, EntityDamageCause.entityAttack, player);
  show(player, "gut_end", tr("rdp.gut.free"), HUD.urgent, 3);
  if (chance(ADULT.infect)) infect(player, "swallowed");
}
export function releasePrey(player) { for (const w of worms.values()) if (w.prey?.player.id === player.id) letGo(w, false); }

/** Shaking ground wakes the worms and draws them in. */
export function lure(dim, at, reach = 96) {
  let n = 0;
  for (const w of worms.values()) {
    if (!w.e.isValid || w.e.dimension.id !== dim.id || w.prey || dist(w.e.location, at) > reach) continue;
    w.place = { ...at };
    w.heard = system.currentTick + 200;
    if (w.state === "rest") setState(w, "dig");
    n++;
  }
  return n;
}
