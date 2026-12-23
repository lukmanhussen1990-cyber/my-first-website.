// Infected animals, villagers and zombies. They are marked with a tag and dynamic properties; their files stay untouched.
import { EntityDamageCause, ItemStack, world } from "@minecraft/server";
import { HOST, LIMIT } from "../config.js";
import { settings } from "../core/settings.js";
import { sound, spark } from "../core/fx.js";
import { hurt, push } from "../core/people.js";
import { TAU, chance, dist, irnd, rnd, safe, toward } from "../core/util.js";
import { releaseLarvae } from "./larva.js";

const TAG = "rdp_host", SEEN = "rdp_seen", LEFT = "rdp:host_left";
/** Animals and people that can carry a worm. */
const KINDS = new Set(["minecraft:cow", "minecraft:pig", "minecraft:sheep", "minecraft:villager", "minecraft:villager_v2", "minecraft:zombie"]);
const MEAT = new Set(["minecraft:cow", "minecraft:pig", "minecraft:sheep"]);
/** @type {Map<string, {e: any, left: number, sign: number}>} */
const hosts = new Map();

export const canHost = (e) => KINDS.has(e.typeId) && !e.hasTag(TAG);
export const isHost = (e) => safe(() => e.isValid && e.hasTag(TAG), false);
export const hostCount = () => hosts.size;
/** Seconds until a host dies, or undefined for a healthy animal. */
export const hostLeft = (e) => (isHost(e) ? hosts.get(e.id)?.left ?? Number(e.getDynamicProperty(LEFT) ?? 0) : undefined);

export function infectHost(e, left = irnd(HOST.dies[0], HOST.dies[1])) {
  if (!e.isValid || !canHost(e) || hosts.size >= LIMIT.hosts) return false;
  e.addTag(TAG);
  e.addTag(SEEN);
  e.setDynamicProperty(LEFT, left);
  hosts.set(e.id, { e, left, sign: 0 });
  return true;
}
function free(e) {
  hosts.delete(e.id);
  if (!e.isValid) return;
  e.removeTag(TAG);
  safe(() => e.setDynamicProperty(LEFT, undefined));
}

/** Called every 20 ticks. */
export function tickHosts(tick) {
  if (tick % 40 === 0) meet();
  for (const [id, h] of hosts) {
    const { e } = h;
    if (!e.isValid) { hosts.delete(id); continue; }
    if (e.hasComponent("minecraft:onfire")) {
      // Fire kills the worm inside.
      free(e);
      spark(e.dimension, "rdp:smoke", { x: e.location.x, y: e.location.y + 0.8, z: e.location.z }, { size: 0.4 });
      sound(e.dimension, "rdp.worm.die", e.location, 0.8, 1.4);
      continue;
    }
    h.left--;
    if (h.left % 10 === 0) safe(() => e.setDynamicProperty(LEFT, h.left));
    if (h.left <= 0) { burst(e); continue; }
    if (--h.sign <= 0) { h.sign = irnd(3, 7); sign(e, h.left); }
  }
}

/** Twitching, dripping, groaning, slow walking and keeping away from the others. */
function sign(e, left) {
  const p = e.location, { dimension: dim } = e, late = left < 120;
  safe(() => e.addEffect("slowness", 200, { amplifier: late ? 1 : 0, showParticles: false }));
  const a = rnd(TAU);
  push(e, Math.cos(a) * 0.12, e.isOnGround ? 0.12 : 0, Math.sin(a) * 0.12);
  spark(dim, "rdp:slime", { x: p.x, y: p.y + 0.7, z: p.z }, { n: late ? 6 : 3 });
  if (chance(late ? 0.7 : 0.4)) sound(dim, "rdp.host.groan", p, 0.9, rnd(0.85, 1.1));
  for (const o of safe(() => dim.getEntities({ type: e.typeId, location: p, maxDistance: 4, closest: 3 }), [])) {
    if (o.id === e.id || isHost(o)) continue;
    const w = toward(o.location, p);
    push(e, w.x * 0.2, 0, w.z * 0.2);
    break;
  }
}

function burst(e) {
  const p = e.location, { dimension: dim } = e, at = { x: p.x, y: p.y + 0.7, z: p.z };
  sound(dim, "rdp.worm.burst", p, 1, 1.05);
  spark(dim, "rdp:slime", at, { n: 14 });
  if (settings.horror > 1) spark(dim, "rdp:blood", at, { n: 12 });
  if (!hurt(e, 1000, EntityDamageCause.override)) safe(() => e.kill());
  releaseLarvae(dim, at, irnd(HOST.larvae[0], HOST.larvae[1]));
}

/** An infected animal died, of its worm or of something else: the meat is infected, too. */
export function hostDied(e, burnt) {
  if (!isHost(e)) return;
  hosts.delete(e.id);
  if (burnt || !MEAT.has(e.typeId)) return;
  const p = e.location;
  safe(() => e.dimension.spawnItem(new ItemStack("rdp:infected_meat", irnd(HOST.meat[0], HOST.meat[1])), { x: p.x, y: p.y + 0.4, z: p.z }));
}

/** One in fifty animals is infected already when a player meets it for the first time. */
function meet() {
  for (const player of world.getAllPlayers()) {
    for (const e of safe(() => player.dimension.getEntities({ location: player.location, maxDistance: HOST.reach, closest: 60 }), [])) {
      if (!e.isValid || !KINDS.has(e.typeId)) continue;
      if (e.hasTag(TAG)) {
        if (!hosts.has(e.id)) hosts.set(e.id, { e, left: Number(e.getDynamicProperty(LEFT) ?? HOST.dies[0]), sign: 0 });
        continue;
      }
      if (e.hasTag(SEEN)) continue;
      e.addTag(SEEN);
      if (settings.parasites && chance(HOST.seen) && dist(e.location, player.location) > 6) infectHost(e);
    }
  }
}
export const forgetHosts = () => hosts.clear();
