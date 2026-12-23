// The larva: crawls fast, jumps at people, clings to them and burrows in. It fears fire and dries out in the sun.
import { EntityDamageCause, InputMode, system, world } from "@minecraft/server";
import { CATCH, HOST, LARVA, LIMIT } from "../config.js";
import { settings } from "../core/settings.js";
import { HUD, bar, hide, show } from "../core/hud.js";
import { sound, spark } from "../core/fx.js";
import { armourOf, coverOf, hurt, living, mortal, push } from "../core/people.js";
import { pressesSince } from "../core/presses.js";
import { TAU, chance, dist, rnd, safe, tr } from "../core/util.js";
import { gloomy, raining } from "../core/disaster.js";
import { immune, infect } from "./infection.js";
import { canHost, infectHost } from "./hosts.js";

export const LARVA_ID = "rdp:larva";
/** Larvae on a body, by their id. @type {Map<string, {e: any, player: any, since: number, need: number, on: boolean, slips: number}>} */
const clinging = new Map();
export const clingers = (player) => [...clinging.values()].filter((c) => c.player.id === player.id);

/** Puts larvae into the world. "thrown" lets them fly, "scatter" lets them run apart. */
export function releaseLarvae(dim, at, count, { thrown = false, scatter = 0.25 } = {}) {
  const near = safe(() => dim.getEntities({ type: LARVA_ID, location: at, maxDistance: 64 }).length, 0), out = [];
  for (let i = 0; i < Math.min(count, LIMIT.larvae - near); i++) {
    const a = rnd(TAU), e = safe(() => dim.spawnEntity(LARVA_ID, { x: at.x + Math.cos(a) * 0.4, y: at.y + 0.1, z: at.z + Math.sin(a) * 0.4 }));
    if (!e) continue;
    push(e, Math.cos(a) * scatter * (thrown ? 3 : 1), thrown ? 0.5 : 0.28, Math.sin(a) * scatter * (thrown ? 3 : 1));
    out.push(e);
  }
  if (out.length) sound(dim, "rdp.worm.burst", at, 0.7, 1.4);
  return out;
}

// ---------------------------------------------------------------- clinging
function grab(larva, player, tick) {
  if (clinging.has(larva.id) || clingers(player).length >= 2) return;
  const seats = player.getComponent("minecraft:rideable");
  if (!seats || seats.getRiders().length >= 2) return;
  const c = { e: larva, player, since: tick, need: (armourOf(player) === 4 ? CATCH.clingArmour : CATCH.cling) * 20, on: false, slips: 0 };
  clinging.set(larva.id, c);
  safe(() => larva.triggerEvent("rdp:grab"));
  safe(() => larva.setProperty("rdp:clinging", true));
  sound(player.dimension, "rdp.worm.bite", player.location, 1, 1.1);
  // The grip event needs two ticks before the larva can get on.
  system.runTimeout(() => {
    if (!larva.isValid || !player.isValid) { clinging.delete(larva.id); return; }
    if (!seats.getRiders().some((r) => r.id === larva.id)) safe(() => seats.addRider(larva));
    c.on = true;
  }, 2);
}
/** Takes the grip away first, or it climbs straight back. */
export function tearOff(c, damage = 0) {
  const { e, player } = c;
  clinging.delete(e.id);
  if (!e.isValid) return;
  safe(() => e.triggerEvent("rdp:let_go"));
  safe(() => e.setProperty("rdp:clinging", false));
  safe(() => player.isValid && player.getComponent("minecraft:rideable").ejectRider(e));
  safe(() => e.addTag("rdp_off"));
  system.runTimeout(() => safe(() => e.isValid && e.removeTag("rdp_off")), 50);
  if (damage) hurt(e, damage, EntityDamageCause.entityAttack, player.isValid ? player : undefined);
  const a = rnd(TAU);
  push(e, Math.cos(a) * 0.45, 0.35, Math.sin(a) * 0.45);
}
/** The player is dead, gone or healthy: everything on the body lets go. */
export function tearOffAll(player, damage = 0) {
  const l = clingers(player);
  for (const c of l) tearOff(c, damage);
  if (player.isValid) hide(player, "cling");
  return l.length;
}

function tickCling(c, tick) {
  const { e, player } = c, id = e.id;
  if (!e.isValid || !player.isValid) {
    clinging.delete(id);
    if (player.isValid) hide(player, "cling");
    return;
  }
  if (!mortal(player) && !settings.creativeInfection) { tearOff(c); hide(player, "cling"); return; }
  if (!c.on) return;
  const age = tick - c.since, body = player.location;
  // It slipped off, for example because the player went through a portal: it holds on again or gives up.
  if (tick % 5 === 0 && !safe(() => player.getComponent("minecraft:rideable").getRiders().some((r) => r.id === id), false)) {
    if (++c.slips > 6 || dist(e.location, body) > 6) { tearOff(c); hide(player, "cling"); return; }
    safe(() => player.getComponent("minecraft:rideable").addRider(e));
  }
  if (player.hasComponent("minecraft:onfire")) {
    tearOff(c, 100);
    hide(player, "cling");
    show(player, "cling_end", tr("rdp.cling.burnt"), HUD.urgent, 2.5);
    return;
  }
  const n = pressesSince(player, Math.max(c.since, tick - CATCH.pressWindow));
  if (n >= CATCH.presses) {
    tearOff(c, 1);
    hide(player, "cling");
    show(player, "cling_end", tr("rdp.cling.off"), HUD.urgent, 2.5);
    sound(player.dimension, "rdp.worm.squish", body, 1, 1.2);
    spark(player.dimension, "rdp:slime", { x: body.x, y: body.y + 1.3, z: body.z }, { n: 8 });
    return;
  }
  if (age % 10 === 0) {
    const touch = safe(() => player.inputInfo.lastInputModeUsed) === InputMode.Touch;
    show(player, "cling", tr(touch ? "rdp.cling.touch" : "rdp.cling.on", bar(age / c.need)), HUD.urgent, 1.2);
  }
  if (age % 24 === 0) sound(player.dimension, "rdp.worm.crawl", { x: body.x, y: body.y + 1.5, z: body.z }, 0.8, rnd(0.9, 1.15));
  if (age % CATCH.biteTicks === 0) {
    // With an attacker the game throws me into the air at every bite, so it is only named for the last one.
    const last = player.getComponent("minecraft:health").currentValue <= CATCH.biteDamage;
    hurt(player, CATCH.biteDamage, EntityDamageCause.entityAttack, last ? e : undefined);
    sound(player.dimension, "rdp.worm.bite", body, 0.7, rnd(1, 1.3));
    if (settings.horror > 1) spark(player.dimension, "rdp:blood", { x: body.x, y: body.y + 1.35, z: body.z }, { n: 3 });
  }
  if (age === c.need - 22) safe(() => e.playAnimation("animation.rdp.larva.burrow", { blendOutTime: 0.1 }));
  if (age < c.need) return;
  // Too late: it is inside.
  clinging.delete(id);
  hide(player, "cling");
  sound(player.dimension, "rdp.worm.burrow", body, 1, 1);
  if (settings.horror > 1) spark(player.dimension, "rdp:blood", { x: body.x, y: body.y + 1.3, z: body.z }, { n: 8 });
  safe(() => player.getComponent("minecraft:rideable").ejectRider(e));
  safe(() => e.remove());
  infect(player, "larva");
  show(player, "cling_end", tr("rdp.cling.in"), HUD.urgent, 3);
}

// ---------------------------------------------------------------- free larvae
export const daylight = () => { const t = world.getTimeOfDay(); return t < 12300 || t > 23700; };
/** Does the sun shine on it? */
export const sunny = (e) => e.dimension.id === "minecraft:overworld" && daylight() && !raining() && !e.isInWater && coverOf(e) === 0 && !gloomy(e.location);

function tickFree(e, tick, players) {
  const p = e.location, { dimension: dim } = e;
  if (tick % 40 < 10) {
    // Sun dries it out, water and darkness make it strong.
    const wetPlace = e.isInWater;
    if (sunny(e)) {
      hurt(e, LARVA.sunDamage, EntityDamageCause.fire);
      spark(dim, "rdp:steam", { x: p.x, y: p.y + 0.2, z: p.z }, { size: 0.25 });
      if (!e.isValid) return;
    } else safe(() => e.addEffect("speed", 60, { amplifier: wetPlace ? 2 : 0, showParticles: false }));
    if (wetPlace) safe(() => e.addEffect("strength", 60, { amplifier: 0, showParticles: false }));
  }
  if (e.hasTag("rdp_off")) return;
  let near, best = 1.5;
  for (const pl of players) {
    if (pl.dimension.id !== dim.id) continue;
    const l = pl.location, d = Math.hypot(l.x - p.x, l.z - p.z) + Math.max(0, Math.abs(l.y + 0.9 - p.y) - 1.2);
    if (d < best && (mortal(pl) || settings.creativeInfection)) { best = d; near = pl; }
  }
  if (near) {
    if (!immune(near) && !near.hasComponent("minecraft:onfire")) grab(e, near, tick);
    return;
  }
  // Nobody to jump at: animals next to it are good enough.
  if (tick % 20 >= 10 || !chance(HOST.attack * 1.5)) return;
  if (players.some((pl) => pl.dimension.id === dim.id && dist(pl.location, p) < 14 && mortal(pl))) return;
  for (const m of living(dim, p, 2.4)) {
    if (!canHost(m) || !infectHost(m)) continue;
    sound(dim, "rdp.worm.burrow", p, 0.8, 1.2);
    safe(() => e.remove());
    return;
  }
}

/** Called every tick. */
export function tickLarvae(tick) {
  for (const c of [...clinging.values()]) tickCling(c, tick);
  if (tick % 10) return;
  const players = world.getAllPlayers(), dims = new Set(players.map((p) => p.dimension.id));
  for (const id of dims) {
    const dim = world.getDimension(id), list = safe(() => dim.getEntities({ type: LARVA_ID }), []);
    for (const e of list) if (e.isValid && !clinging.has(e.id)) safe(() => tickFree(e, tick, players));
    if (list.length > LIMIT.larvae) thin(list, players);
  }
}
/** Never more larvae than allowed: the ones furthest away go first. */
function thin(list, players) {
  const far = (e) => Math.min(...players.map((p) => (p.dimension.id === e.dimension.id ? dist(p.location, e.location) : 999)));
  const sorted = list.filter((e) => e.isValid && !clinging.has(e.id)).map((e) => ({ e, d: far(e) })).sort((a, b) => b.d - a.d);
  for (const { e } of sorted.slice(0, list.length - LIMIT.larvae)) safe(() => e.remove());
}
export function larvaDied(e) {
  const c = clinging.get(e.id);
  if (!c) return;
  clinging.delete(e.id);
  if (c.player.isValid) { hide(c.player, "cling"); show(c.player, "cling_end", tr("rdp.cling.dead"), HUD.urgent, 2); }
}
