// The worm inside a player: five stages, eaten hearts, signs, and the way out. Every player has an own one.
import { EntityDamageCause, InputPermissionCategory, system, world } from "@minecraft/server";
import { DEFAULTS, INFECTION } from "../config.js";
import { settings } from "../core/settings.js";
import { HUD, hide, show } from "../core/hud.js";
import { hear, sound, spark } from "../core/fx.js";
import { alive, hurt, living, mortal, push } from "../core/people.js";
import { clearSenses, flash, wantFog } from "../core/senses.js";
import { lock, unlock, unlockAll } from "../core/cleanup.js";
import { blockAt, isLava, isOpen, isWater, topOf } from "../core/blocks.js";
import { TAU, chance, clamp, floor, pick, rnd, safe, toward, tr } from "../core/util.js";
import { releaseLarvae, tearOffAll } from "./larva.js";
import { hatchAdult } from "./adult.js";

const PLACE = "rdp:infection";
/**
 * t: age of the worm in worm seconds (0 to 720), -1 without a worm. A worm second is a real second when the total is 12 minutes.
 * eaten: hearts that stay empty. bite: worm seconds until the next one. sleep: seconds of Bitter Tea.
 * regrow: seconds until a heart grows back. immune: seconds without a new infection. since: real seconds since it got in. how: the way it got in.
 * @typedef {{t: number, eaten: number, bite: number, sleep: number, regrow: number, immune: number, since: number, tried: boolean, how?: string}} State
 * @typedef {{itch: number, cramp: number, chew: number, control: number, fancy: number, beat: number, thin: boolean, hunger: number, saturation: number, was: [number, number], fedAt: number,
 *   lead?: {until: number, x: number, z: number}, saveAt: number, ending: boolean}} Now
 */
/** @type {Map<string, State>} */
const states = new Map();
/** Things that do not have to be saved. @type {Map<string, Now>} */
const moments = new Map();

const [, , , , TOTAL] = INFECTION.stageEnds;
const ends = INFECTION.stageEnds;
/** Stage 1 to 5 for an age of the worm, 0 without one. */
export const stageAt = (t) => (t < 0 ? 0 : Math.min(5, ends.filter((e) => t >= e).length + 1));
const pace = () => DEFAULTS.deathMinutes / settings.deathMinutes;

export const stateOf = (player) => states.get(player.id);
export const stageOf = (player) => stageAt(states.get(player.id)?.t ?? -1);
export const immune = (player) => (states.get(player.id)?.immune ?? 0) > 0;
/** Real seconds until death if nothing is done. */
export const timeLeft = (player) => { const s = states.get(player.id); return s && s.t >= 0 ? Math.max(0, Math.round((TOTAL - s.t) / pace() + s.sleep)) : 0; };

function momentOf(player) {
  let m = moments.get(player.id);
  if (!m) moments.set(player.id, (m = { itch: rnd(8, 20), cramp: 12, chew: 20, control: INFECTION.controlEvery, fancy: 10, beat: 0, thin: false, hunger: 20, saturation: 5, was: [20, 5], fedAt: -1, saveAt: 0, ending: false }));
  return m;
}

// ---------------------------------------------------------------- saving
export function saveInfection(player) {
  const s = states.get(player.id);
  safe(() => player.setDynamicProperty(PLACE, s ? JSON.stringify(s) : undefined));
}
export function loadInfection(player) {
  const s = safe(() => JSON.parse(String(player.getDynamicProperty(PLACE) ?? "null")));
  moments.delete(player.id);
  if (s && typeof s.t === "number") states.set(player.id, { t: -1, eaten: 0, bite: 60, sleep: 0, regrow: INFECTION.regrow, immune: 0, since: 999, tried: false, ...s });
  else states.delete(player.id);
}
export const forgetInfection = (id) => { states.delete(id); moments.delete(id); };

// ---------------------------------------------------------------- in and out
/** Lets a worm in. Returns false for people who are immune, infected already or protected by the creative mode. */
export function infect(player, how = "food") {
  if (!alive(player) || (!mortal(player) && !settings.creativeInfection)) return false;
  const old = states.get(player.id);
  if (old && (old.t >= 0 || old.immune > 0)) return false;
  states.set(player.id, { t: 0, eaten: old?.eaten ?? 0, bite: INFECTION.firstBite, sleep: 0, regrow: INFECTION.regrow, immune: 0, since: 0, tried: false, how });
  moments.delete(player.id);
  saveInfection(player);
  return true;
}
/** Takes the worm out. Eaten hearts grow back one after the other. */
export function cure(player) {
  const s = states.get(player.id);
  if (!s || s.t < 0) return false;
  s.t = -1;
  s.sleep = 0;
  s.regrow = INFECTION.regrow;
  s.immune = INFECTION.immune;
  calmBody(player);
  saveInfection(player);
  return true;
}
/** Sets the worm back to an age, or some real seconds back when "seconds" is given. Eaten hearts beyond the stage come back slowly after the cure. */
export function setBack(player, { stage = 0, seconds = 0 }) {
  const s = states.get(player.id);
  if (!s || s.t < 0) return;
  if (stage) {
    s.t = stage === 1 ? 0 : ends[stage - 2] + 0.01;
    s.bite = INFECTION.biteEvery[stage - 1] || INFECTION.firstBite;
  } else s.t = Math.max(stageAt(s.t) >= 4 ? ends[2] + 0.01 : 0, s.t - seconds * pace());
  const m = momentOf(player);
  m.ending = false;
  if (stageAt(s.t) < 3) thin(player, m, false);
  saveInfection(player);
}
/** Ends every sign on the body and on the screen. */
function calmBody(player) {
  const m = moments.get(player.id);
  if (m) { thin(player, m, false); if (m.lead) letGo(player, m); }
  moments.delete(player.id);
  if (!player.isValid) return;
  hide(player, "body");
  clearSenses(player, ["p"]);
}
/** A dead player: the infection is over, and from stage 3 on something crawls out. */
export function playerDied(player) {
  const s = states.get(player.id), m = moments.get(player.id);
  const { location: at, dimension: dim } = player;
  tearOffAll(player);
  unlockAll(player);
  if (s && s.t >= 0 && stageAt(s.t) >= 3 && !m?.ending) releaseLarvae(dim, { x: at.x, y: at.y + 0.6, z: at.z }, 1);
  states.delete(player.id);
  calmBody(player);
  saveInfection(player);
}

/**
 * Kills a player with an own message. Returns false when a totem of undying has saved them.
 */
export function killBy(player, key) {
  const rules = world.gameRules, loud = rules.showDeathMessages;
  const totems = () => ["Mainhand", "Offhand"].filter((h) => safe(() => player.getComponent("minecraft:equippable").getEquipment(h)?.typeId) === "minecraft:totem_of_undying").length;
  const had = totems(), name = player.name;
  if (loud) rules.showDeathMessages = false;
  try {
    safe(() => player.applyDamage(20000, { cause: EntityDamageCause.override }));
    if (alive(player) && totems() === had) safe(() => player.kill());
  } finally {
    if (loud) rules.showDeathMessages = true;
  }
  if (alive(player)) return false;
  if (loud) world.sendMessage(tr(key, name));
  return true;
}

// ---------------------------------------------------------------- the clock
/** Called every tick. */
export function tickInfection(tick) {
  for (const player of world.getAllPlayers()) {
    const s = states.get(player.id);
    if (!s || !alive(player)) continue;
    if (s.eaten > 0) holdHearts(player, s.eaten);
    if (s.t >= 0) {
      const m = momentOf(player);
      if (m.lead) lead(player, m, tick);
      if (active(player) && !s.sleep) screen(player, s, m, tick);
      feel(player, m, tick);
    }
    if (tick % 20 === 0) second(player, s, tick);
  }
}
/** Remembers how full the hunger bar was before it changed: the eating event comes after the change. */
function feel(player, m, tick) {
  const food = safe(() => player.getComponent("minecraft:player.hunger").currentValue), sat = safe(() => player.getComponent("minecraft:player.saturation").currentValue);
  if (food === undefined || sat === undefined || (food === m.hunger && sat === m.saturation)) return;
  m.was = [m.hunger, m.saturation];
  m.fedAt = tick;
  m.hunger = food;
  m.saturation = sat;
}
const active = (player) => mortal(player) || settings.creativeInfection;

/** Eaten hearts stay empty. */
function holdHearts(player, eaten) {
  const h = player.getComponent("minecraft:health"), limit = Math.max(2, h.effectiveMax - eaten * 2);
  if (h.currentValue > limit) h.setCurrentValue(limit);
}

function second(player, s, tick) {
  if (s.immune > 0) s.immune--;
  if (s.t < 0) {
    if (s.eaten > 0 && --s.regrow <= 0) {
      s.eaten--;
      s.regrow = INFECTION.regrow;
      hear(player, "random.orb", undefined, 0.4, 0.7);
    }
    if (s.eaten <= 0 && s.immune <= 0) { states.delete(player.id); saveInfection(player); return; }
    if (tick % 100 === 0) saveInfection(player);
    return;
  }
  if (!active(player)) return;
  s.since++;
  if (tick % 100 === 0) saveInfection(player);
  if (s.sleep > 0) {
    if (--s.sleep === 0) { show(player, "body", tr("rdp.body.wakes"), HUD.body, 3); hear(player, "rdp.worm.chew", undefined, 0.5); }
    return;
  }
  const m = momentOf(player), dt = pace(), before = stageAt(s.t);
  s.t += dt;
  const stage = stageAt(s.t);
  if (stage !== before && stage >= 3) s.bite = Math.min(s.bite, stage === 5 ? 1 : INFECTION.biteEvery[stage - 1]);
  if (stage === 3 && before < 3) show(player, "body", tr("rdp.body.weak"), HUD.body, 4);
  signs(player, s, m, stage, dt, tick);
  if (s.t >= TOTAL && alive(player)) hatch(player, s, m);
}

// ---------------------------------------------------------------- signs
const mouth = (player) => { const h = player.getHeadLocation(), v = player.getViewDirection(); return { x: h.x + v.x * 0.45, y: h.y - 0.15 + v.y * 0.3, z: h.z + v.z * 0.45 }; };
const tire = (player, n) => safe(() => { const c = player.getComponent("minecraft:player.exhaustion"); c.setCurrentValue(Math.min(c.effectiveMax, c.currentValue + n)); });

function signs(player, s, m, stage, dt, tick) {
  const at = player.location, { dimension: dim } = player;
  // Hunger drops a little faster in every stage.
  tire(player, 0.03 + stage * 0.012);
  if ((m.itch -= dt) <= 0 && stage <= 2) {
    m.itch = rnd(...INFECTION.itchEvery);
    hear(player, "rdp.body.scratch", undefined, 0.45, rnd(0.9, 1.1));
    if (stage === 1 && s.t > 8) show(player, "body", tr("rdp.body.itch"), HUD.body, 2.5);
  }
  if (stage < 2) return;

  // Hearts are eaten. An empty hunger bar makes it eat twice as fast.
  const empty = m.hunger < 1, cap = Math.min(9, INFECTION.hearts[stage - 1] + (empty ? 1 : 0));
  s.bite -= dt * (empty ? INFECTION.starving : 1);
  if (s.bite <= 0 && s.eaten < cap) {
    s.bite = INFECTION.biteEvery[stage - 1] || 45;
    eatHeart(player, s, stage);
    if (!alive(player)) return;
  } else if (s.bite < 0) s.bite = 0;

  if ((m.cramp -= dt) <= 0 && stage <= 4) {
    m.cramp = INFECTION.cramps;
    sound(dim, "rdp.body.cramp", at, 0.8, rnd(0.92, 1.08));
    safe(() => player.addEffect("slowness", 12, { amplifier: 2, showParticles: false }));
    show(player, "body", tr(pick(["rdp.body.cramp1", "rdp.body.cramp2"])), HUD.body, 2);
  }
  if ((m.chew -= dt) <= 0) {
    m.chew = stage >= 5 ? 3 : rnd(14, 26) / Math.max(1, stage - 1);
    hear(player, stage >= 5 ? "rdp.worm.tear" : "rdp.worm.chew", undefined, 0.2 + stage * 0.15, rnd(0.85, 1.1));
  }
  if (stage < 3) return;

  if (tick % 100 === 0 || !m.thin) thin(player, m, true);
  if (tick % 40 === 0) villagers(player);
  if (stage === 3 && chance(0.03)) cough(player);
  if (stage === 4) {
    if ((m.control -= dt) <= 0 && !m.lead) { m.control = INFECTION.controlEvery; takeLegs(player, m, tick); }
    if ((m.fancy -= dt) <= 0) { m.fancy = rnd(9, 18); imagine(player); }
  }
  if (stage === 5) {
    safe(() => player.addEffect("slowness", 40, { amplifier: 3, showParticles: false }));
    if (chance(0.25)) cough(player);
    if (s.t > TOTAL - 8 && tick % 40 === 0) flash(player, [0.45, 0, 0], 0.08, 0, 0.5);
  }
}

function eatHeart(player, s, stage) {
  const at = player.location, { dimension: dim } = player;
  s.eaten++;
  sound(dim, "rdp.worm.bite", at, 0.9, 0.8);
  hear(player, "rdp.worm.chew", undefined, 0.9);
  const h = player.getComponent("minecraft:health");
  if (h.currentValue > 3) hurt(player, 1);
  holdHearts(player, s.eaten);
  if (stage < 3) { show(player, "body", tr("rdp.body.heart"), HUD.body, 2.5); return; }
  cough(player);
  safe(() => player.addEffect("weakness", 100, { amplifier: 0, showParticles: false }));
  show(player, "body", tr(pick(["rdp.body.eat1", "rdp.body.eat2", "rdp.body.eat3"])), HUD.body, 2.5);
  if (stage === 3 && chance(INFECTION.dropChance)) dropHeld(player);
}
function cough(player) {
  const p = mouth(player);
  sound(player.dimension, "rdp.body.cough", p, 0.8, rnd(0.9, 1.1));
  if (settings.horror > 1) spark(player.dimension, "rdp:blood", p, { n: settings.horror === 3 ? 10 : 5 });
}
/** The hand opens. The item falls at the feet and is never lost: not above lava, fire or a drop. */
function dropHeld(player) {
  const box = player.getComponent("minecraft:inventory")?.container, slot = player.selectedSlotIndex, item = box?.getItem(slot);
  if (!item || !player.isOnGround) return;
  const v = player.getViewDirection(), l = player.location, to = { x: l.x + v.x * 0.8, y: l.y + 1, z: l.z + v.z * 0.8 };
  for (let y = 1; y > -2; y--) if (/lava|fire|campfire|cactus/.test(blockAt(player.dimension, Math.floor(to.x), Math.floor(l.y + y), Math.floor(to.z))?.typeId ?? "lava")) return;
  const e = safe(() => player.dimension.spawnItem(item, to));
  if (!e) return;
  box.setItem(slot, undefined);
  show(player, "body", tr("rdp.body.drop"), HUD.body, 2.5);
}
/** In third person the body gets visibly thinner. */
function thin(player, m, on) {
  if (!on && !m.thin) return;
  m.thin = on;
  safe(() => player.playAnimation(on ? "animation.rdp.player.thin" : "animation.rdp.player.normal", { controller: "rdp_body", blendOutTime: 0.4 }));
}
/** Villagers notice that something is wrong and step back. */
function villagers(player) {
  for (const v of safe(() => player.dimension.getEntities({ location: player.location, maxDistance: 6, families: ["villager"] }), [])) {
    const a = toward(player.location, v.location);
    push(v, a.x * 0.32, 0.05, a.z * 0.32);
    if (chance(0.3)) sound(player.dimension, "mob.villager.no", v.location, 1, 0.9);
  }
}

/** Heartbeat and the red screen, every tick. */
function screen(player, s, m, tick) {
  const stage = stageAt(s.t);
  if (stage < 3) return;
  const every = [36, 30, 22][stage - 3], late = clamp((s.t - ends[stage - 2]) / (ends[stage - 1] - ends[stage - 2]));
  if (tick - m.beat >= every) {
    m.beat = tick;
    hear(player, "rdp.body.heartbeat", undefined, 0.18 + (stage - 3) * 0.25 + late * 0.25, 1 + (stage - 3) * 0.04);
  }
  if (stage === 5) wantFog(player, "blood", tick - m.beat < 9 ? 0.55 + late * 0.45 : 0.3 + late * 0.3, "p");
  else if (stage === 4) wantFog(player, "blood", 0.1 + late * 0.12, "p");
}

// ---------------------------------------------------------------- stage 4: it steers
/** It takes over the legs and walks towards water, darkness or something alive. */
function takeLegs(player, m, tick) {
  if (!player.isOnGround || safe(() => player.isSleeping) || safe(() => player.isFlying)) return;
  const p = player.location, { dimension: dim } = player;
  let to;
  if (chance(0.45)) to = pick(living(dim, p, 13).filter((e) => e.id !== player.id && Math.abs(e.location.y - p.y) < 3))?.location;
  for (let i = 0; !to && i < 30; i++) {
    const a = rnd(TAU), r = rnd(3, 13), x = Math.floor(p.x + Math.cos(a) * r), z = Math.floor(p.z + Math.sin(a) * r), top = topOf(dim, x, z);
    if (top && Math.abs(top.y - p.y) < 4 && isWater(top.typeId)) to = { x, z };
    else if (top && i > 18 && top.y > p.y + 3) to = { x, z };
  }
  const a = rnd(TAU), d = to ? toward(p, to) : { x: Math.cos(a), z: Math.sin(a) };
  m.lead = { until: tick + Math.round(rnd(...INFECTION.controlTicks)), x: d.x, z: d.z };
  lock(player, InputPermissionCategory.LateralMovement);
  hear(player, "rdp.worm.chew", undefined, 0.6, 0.7);
  show(player, "body", tr("rdp.body.legs"), HUD.body, 2);
}
function letGo(player, m) {
  m.lead = undefined;
  if (player.isValid) unlock(player, InputPermissionCategory.LateralMovement);
}
function lead(player, m, tick) {
  const l = m.lead;
  if (tick >= l.until || !alive(player)) { letGo(player, m); return; }
  if (tick % 2) return;
  const p = player.location, { dimension: dim } = player, ahead = floor({ x: p.x + l.x * 1.3, y: p.y, z: p.z + l.z * 1.3 });
  // It wants to live as well: no lava and no deep fall.
  let safeStep = false;
  for (let y = 0; y > -4; y--) {
    const id = blockAt(dim, ahead.x, ahead.y + y, ahead.z)?.typeId;
    if (!id || isLava(id) || /fire|magma|lava_crust|cactus/.test(id)) break;
    if (!isOpen(id) || isWater(id)) { safeStep = true; break; }
  }
  if (!safeStep) { letGo(player, m); return; }
  const wall = !isOpen(blockAt(dim, ahead.x, ahead.y, ahead.z)?.typeId ?? "minecraft:air");
  push(player, l.x * 0.17, wall && player.isOnGround ? 0.42 : 0, l.z * 0.17);
}
/** Things that are not there. Only this player hears and sees them. */
function imagine(player) {
  const p = player.location, v = player.getViewDirection(), a = Math.atan2(v.z, v.x);
  if (chance(0.5)) {
    const b = a + Math.PI + rnd(-0.7, 0.7), from = { x: p.x + Math.cos(b) * 5, y: p.y, z: p.z + Math.sin(b) * 5 };
    for (let i = 0; i < 5; i++) system.runTimeout(() => hear(player, pick(["step.gravel", "rdp.worm.crawl"]), from, 0.6, rnd(0.7, 0.9)), 1 + i * 8);
    return;
  }
  for (let i = 0; i < 3; i++) {
    const b = a + rnd(-0.6, 0.6), r = rnd(3, 6), x = p.x + Math.cos(b) * r, z = p.z + Math.sin(b) * r;
    const g = safe(() => player.dimension.getBlockBelow({ x, y: p.y + 1.5, z }, { includePassableBlocks: false, maxDistance: 5 }));
    if (g) spark(player, "rdp:ghost_larva", { x, y: g.y + 1.05, z }, { dx: rnd(-1, 1), dz: rnd(-1, 1) });
  }
  hear(player, "rdp.worm.crawl", { x: p.x + v.x * 4, y: p.y, z: p.z + v.z * 4 }, 0.4, 1.2);
}

// ---------------------------------------------------------------- stage 5: it comes out
function hatch(player, s, m) {
  const at = player.location, { dimension: dim } = player;
  m.ending = true; // so that this death does not release another larva
  sound(dim, "rdp.worm.burst", at, 1, 1);
  if (!killBy(player, "rdp.death.eaten")) {
    // A totem of undying: once more back to stage 3.
    m.ending = false;
    s.eaten = Math.min(s.eaten, INFECTION.hearts[2]);
    setBack(player, { stage: 3 });
    show(player, "body", tr("rdp.body.totem"), HUD.urgent, 4);
    return;
  }
  const mid = { x: at.x, y: at.y + 0.9, z: at.z };
  spark(dim, "rdp:slime", mid, { n: 22 });
  if (settings.horror > 1) spark(dim, "rdp:blood", mid, { n: settings.horror === 3 ? 30 : 16 });
  hatchAdult(dim, at);
  releaseLarvae(dim, mid, Math.round(rnd(...INFECTION.larvaeOut)), { scatter: 0.38 });
}

// ---------------------------------------------------------------- eating
/**
 * From stage 2 on the worm takes half of every meal, but a fed worm is a slow worm.
 * The game does not tell scripts how filling most of its own food is, so the change of the hunger bar is measured.
 */
export function ate(player, nutrition = 0) {
  const s = states.get(player.id);
  if (!s || s.t < 0 || s.sleep > 0 || !active(player)) return;
  const m = momentOf(player), hunger = player.getComponent("minecraft:player.hunger"), sat = player.getComponent("minecraft:player.saturation");
  if (!hunger || !sat) return;
  const [food, juice] = m.fedAt === system.currentTick ? m.was : [m.hunger, m.saturation];
  const gain = Math.max(0, hunger.currentValue - food), more = Math.max(0, sat.currentValue - juice);
  if (gain + more <= 0) return;
  if (nutrition >= 4 || gain + more >= 4) s.bite = Math.min(s.bite + INFECTION.mealDelay * pace(), 90);
  if (stageAt(s.t) < 2) return;
  if (gain) hunger.setCurrentValue(food + Math.ceil(gain / 2));
  if (more) sat.setCurrentValue(juice + more / 2);
  hear(player, "rdp.worm.chew", undefined, 0.35, 1.15);
}
