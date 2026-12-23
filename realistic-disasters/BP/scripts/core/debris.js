// Flying blocks: an entity that holds the real block. It hurts by speed and lands as a block or shatters.
import { EntityDamageCause } from "@minecraft/server";
import { LIMIT, RULES } from "../config.js";
import { blockAt, classOf, isOpen, isWater, put } from "./blocks.js";
import { dustOf, sound, spark } from "./fx.js";
import { hurt, living } from "./people.js";
import { chance, floor, rnd, safe } from "./util.js";
import { speed } from "./speed.js";

/** What flies instead of blocks that look odd in a hand. */
const LOOKS = [
  [/dirt_path|farmland|grass_path/, "minecraft:dirt"],
  [/leaves|planks|_log$|_wood$|glass$|wool$|concrete|terracotta|stone$|bricks$|hay_block|bookshelf|gravel$|sand$|dirt$|snow$|ice$|_block$|andesite$|diorite$|granite$|tuff$|basalt$|calcite$/, ""],
  [/oak|wooden|spruce|birch|jungle|acacia|mangrove|cherry|bamboo|crimson|warped|ladder|scaffolding|chest|sign/, "minecraft:oak_planks"],
  [/glass/, "minecraft:glass"],
];
const shape = new Map();
const lookOf = (id) => {
  let v = shape.get(id);
  if (v === undefined) {
    const hit = LOOKS.find(([test]) => /** @type {RegExp} */ (test).test(id));
    v = hit ? String(hit[1]) || id : ["", "", "minecraft:dirt", "minecraft:oak_planks", "minecraft:cobblestone", "minecraft:iron_block"][classOf(id)] ?? "";
    shape.set(id, v);
  }
  return v;
};

/** @typedef {{e: any, id: string, born: number, still: number, d: any, lands: boolean, vx: number, vy: number, vz: number}} Piece */
/** @type {Piece[]} */
const pieces = [];
export const debrisCount = () => pieces.length;
export const debrisRoom = () => pieces.length < LIMIT.debris * speed.quality;

/**
 * Throws a block of a type from a place. "d" is the disaster it belongs to: it stays inside its area.
 * @returns {any} the entity, or undefined when there are enough already
 */
export function fly(d, x, y, z, id, vx, vy, vz, lands = true) {
  const look = lookOf(id);
  if (!look || !debrisRoom()) return undefined;
  const e = safe(() => d.dim.spawnEntity("rdp:debris", { x: x + 0.5, y: y + 0.1, z: z + 0.5 }));
  if (!e) return undefined;
  safe(() => e.runCommand(`replaceitem entity @s slot.weapon.mainhand 0 ${look} 1`));
  safe(() => e.setProperty("rdp:spin", rnd(0.4, 1.6)));
  safe(() => e.applyImpulse({ x: vx, y: vy, z: vz }));
  pieces.push({ e, id: look, born: speed.tick, still: 0, d, lands, vx, vy, vz });
  return e;
}

/** Dust and chips where a block breaks to pieces. */
export function shatter(dim, p, id) {
  const [r, g, b] = dustOf(id);
  spark(dim, "rdp:chips", p, { r, g, b, n: 10 });
  if (chance(0.5)) sound(dim, /glass/.test(id) ? "random.glass" : classOf(id) >= 4 ? "dig.stone" : classOf(id) === 3 ? "dig.wood" : "dig.gravel", p, 0.7, rnd(0.7, 1));
}

/** Called every tick: hits, landing and the edge of the area. */
export function tickDebris(tick) {
  if (!pieces.length) return;
  /** @type {any[] | undefined} */
  let near;
  for (let i = pieces.length - 1; i >= 0; i--) {
    const p = pieces[i], { e, d } = p;
    if (!e.isValid) { pieces.splice(i, 1); continue; }
    if ((tick + i) % 2) continue;
    const at = e.location, v = safe(() => e.getVelocity(), { x: 0, y: 0, z: 0 });
    const quick = Math.hypot(v.x, v.y, v.z);
    // Hits
    if (quick > 0.3) {
      near ??= living(d.dim, d.at, d.radius + 24);
      for (const who of near) {
        if (!who.isValid) continue;
        const l = who.location;
        if (Math.abs(l.x - at.x) > 0.95 || Math.abs(l.z - at.z) > 0.95 || at.y < l.y - 0.9 || at.y > l.y + 2) continue;
        hurt(who, Math.min(RULES.debrisDamage, Math.ceil(quick * 5.5 * (classOf(p.id) >= 3 ? 1.3 : 0.6))), EntityDamageCause.entityAttack, e);
        safe(() => who.applyKnockback({ x: v.x * 0.8, z: v.z * 0.8 }, 0.25));
        shatter(d.dim, at, p.id);
        p.born = -9999;
        break;
      }
    }
    // The edge of the area: it bounces back instead of flying out.
    const dx = at.x - d.at.x, dz = at.z - d.at.z, far = Math.hypot(dx, dz);
    if (far > d.radius - 1 && v.x * dx + v.z * dz > 0) safe(() => e.applyImpulse({ x: -v.x - (dx / far) * 0.15, y: 0, z: -v.z - (dz / far) * 0.15 }));
    p.still = e.isOnGround || quick < 0.04 ? p.still + 1 : 0;
    // When the disaster is over, whatever still flies comes down soon.
    if (d.done && tick - p.born < 220) p.born = tick - 220;
    const age = tick - p.born;
    if (p.still < 3 && age < 260) continue;
    if (p.still >= 3 && age > 0 && p.lands && chance(0.55) && far < d.radius) land(p, at);
    else shatter(d.dim, at, p.id);
    safe(() => e.remove());
    pieces.splice(i, 1);
  }
}

function land(p, at) {
  const { x, y, z } = floor({ x: at.x, y: at.y + 0.3, z: at.z }), { d } = p;
  const b = blockAt(d.dim, x, y, z), below = blockAt(d.dim, x, y - 1, z);
  if (d.breaking && b && below && isOpen(b.typeId) && !isWater(b.typeId) && !isOpen(below.typeId) && classOf(p.id) > 0 && put(d.dim, x, y, z, p.id, d.touch, b)) {
    sound(d.dim, classOf(p.id) === 3 ? "dig.wood" : "dig.stone", at, 0.8, 0.8);
    const [r, g, bl] = dustOf(p.id);
    spark(d.dim, "rdp:puff", { x: at.x, y: y + 0.2, z: at.z }, { r, g, b: bl, size: 0.7 });
  } else shatter(d.dim, at, p.id);
}

/** Removes flying blocks, all of them or those of one disaster. */
export function clearDebris(d = undefined) {
  for (let i = pieces.length - 1; i >= 0; i--) if (!d || pieces[i].d === d) {
    const { e } = pieces[i];
    pieces.splice(i, 1);
    safe(() => e.remove());
  }
}
