// How disasters break things. All functions respect the strength table, protected blocks and the block budget.
import { BlockVolume, EntityDamageCause } from "@minecraft/server";
import { RULES } from "../config.js";
import { AIR, NEVER, blockAt, breakable, breaks, classOf, fill, isContent, isGlass, isGround, isLeaves, isLog, isOpen, isWater, put, topOf } from "./blocks.js";
import { fly, shatter } from "./debris.js";
import { sound } from "./fx.js";
import { hurt } from "./people.js";
import { chance, rnd, safe } from "./util.js";
import { hasTime, speed } from "./speed.js";

/** Breaks one block. Every tenth one becomes flying debris, thrown with "force" ({x, y, z}). */
export function smash(d, block, force = undefined, share = RULES.debrisShare) {
  const { x, y, z } = block, id = block.typeId;
  if (!put(d.dim, x, y, z, AIR, d.touch, block)) return false;
  d.broken++;
  if (chance(share)) {
    const f = force ?? { x: rnd(-0.2, 0.2), y: rnd(0.2, 0.4), z: rnd(-0.2, 0.2) };
    if (fly(d, x, y, z, id, f.x + rnd(-0.1, 0.1), f.y + rnd(0, 0.1), f.z + rnd(-0.1, 0.1))) return true;
  }
  if (chance(0.06)) shatter(d.dim, { x: x + 0.5, y: y + 0.5, z: z + 0.5 }, id);
  return true;
}

/** Tests one block against a strength and breaks it. */
export const tryBreak = (d, block, power, force, share) => breaks(power, classOf(block.typeId)) && smash(d, block, force, share);

/**
 * Wind tears at a column from above: leaves and roofs first, then what is below. "scrape" turns grass into bare earth.
 * "equal" makes it rarer that something breaks that is as strong as the storm; a long storm tests every block many times.
 * Returns the highest block it left alone.
 */
export function tear(d, x, z, power, force, { depth = 3, scrape = 0, share = RULES.debrisShare, equal = 1 } = {}) {
  let b = topOf(d.dim, x, z);
  for (let i = 0; b && i < depth && speed.blocks > 0; i++) {
    const id = b.typeId, cls = classOf(id);
    if (isWater(id)) return b;
    if (isGround(id)) {
      if (scrape && chance(scrape)) skin(d, b);
      return b;
    }
    if (!cls) { b = below(d, b); continue; } // fire and the like
    // A piece that hangs in the air because its walls are gone is always taken.
    const loose = cls <= power && i === 0 && !held(d.dim, b.x, b.y, b.z);
    if (cls === NEVER || !(loose || (breaks(power, cls) && (cls < power || equal === 1 || chance(equal)))) || !smash(d, b, force, isLog(id) ? Math.max(share, 0.35) : share)) return b;
    b = below(d, b);
  }
  return b;
}
const below = (d, b) => blockAt(d.dim, b.x, b.y - 1, b.z);

/** Grass is scraped off to bare earth. */
export function skin(d, b) {
  if (!/grass_block|podzol|mycelium|farmland|dirt_path|grass_path|moss/.test(b.typeId)) return false;
  return put(d.dim, b.x, b.y, b.z, chance(0.3) ? "minecraft:coarse_dirt" : "minecraft:dirt", d.touch, b);
}

/** @type {string[] | undefined} */
let glass;
/** Breaks some of the glass in a box. "share" is the part that breaks. */
export function breakGlass(d, a, b, share = 1, most = 40) {
  if (!d.breaking || !hasTime()) return 0;
  glass ??= glassTypes();
  const list = safe(() => d.dim.getBlocks(new BlockVolume(a, b), { includeTypes: glass }, true));
  if (!list?.getCapacity()) return 0;
  let n = 0;
  for (const p of list.getBlockLocationIterator()) {
    if (!chance(share)) continue;
    const pane = blockAt(d.dim, p.x, p.y, p.z);
    if (!pane || !put(d.dim, p.x, p.y, p.z, AIR, d.touch, pane)) break;
    d.broken++;
    if (n < 3) shatter(d.dim, { x: p.x + 0.5, y: p.y + 0.5, z: p.z + 0.5 }, "minecraft:glass");
    if (++n >= most) break;
  }
  if (n) sound(d.dim, "random.glass", { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2, z: (a.z + b.z) / 2 }, 1, rnd(0.8, 1.1));
  return n;
}
const COLOURS = "white orange magenta light_blue yellow lime pink gray light_gray cyan purple blue brown green red black".split(" ");
const glassTypes = () => ["glass", "glass_pane", "tinted_glass", ...COLOURS.flatMap((c) => [`${c}_stained_glass`, `${c}_stained_glass_pane`])].map((n) => "minecraft:" + n);

const LOOSE = /^minecraft:(sand|red_sand|gravel|.*concrete_powder|suspicious_.*)$/;
/**
 * Something without support falls down: a block with air below drops to the ground. Returns true if it moved.
 * Loose sand is left to the game itself; it falls as soon as a neighbour changes.
 */
export function drop(d, block) {
  const { x, y, z } = block, id = block.typeId;
  if (LOOSE.test(id) || isContent(id) || classOf(id) === NEVER) return false;
  let y2 = y;
  for (let i = 1; i < 40; i++) {
    const b = blockAt(d.dim, x, y - i, z);
    if (!b || !isOpen(b.typeId)) break;
    y2 = y - i;
  }
  if (y2 === y) return false;
  const { permutation } = block;
  if (speed.blocks < 2 || !put(d.dim, x, y, z, AIR, d.touch, block)) return false;
  if (!isLeaves(id) && !isGlass(id) && chance(0.5) && fly(d, x, y, z, id, rnd(-0.04, 0.04), -0.05, rnd(-0.04, 0.04))) { d.broken++; return true; }
  if (!isLeaves(id)) crush(d, x, y2, y, z);
  if (chance(0.7) && !isLeaves(id) && !isGlass(id)) put(d.dim, x, y2, z, permutation, d.touch);
  else shatter(d.dim, { x: x + 0.5, y: y2 + 0.5, z: z + 0.5 }, id);
  d.broken++;
  return true;
}
/** Whoever stands below a falling block is hit by it. */
export function crush(d, x, low, high, z) {
  for (const p of d.crowd) {
    const l = p.location;
    if (Math.abs(l.x - x - 0.5) < 0.8 && Math.abs(l.z - z - 0.5) < 0.8 && l.y >= low - 0.5 && l.y < high) hurt(p, Math.min(8, 2 + (high - l.y) * 0.8), EntityDamageCause.fallingBlock);
  }
}
/** Is a block held by something: from below or from the side? */
export function held(dim, x, y, z) {
  const under = blockAt(dim, x, y - 1, z);
  if (!under || !isOpen(under.typeId)) return true;
  let sides = 0;
  for (const [i, k] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
    const s = blockAt(dim, x + i, y, z + k), u = s && !isOpen(s.typeId) ? blockAt(dim, x + i, y - 1, z + k) : undefined;
    if (u && !isOpen(u.typeId)) return true;
    if (s && !isOpen(s.typeId)) sides++;
  }
  return sides >= 3;
}

/**
 * Digs out a column from "low" to "high". Containers and protected blocks stay (containers sink by themselves).
 * This is for craters, cracks and pits, which ignore the strength table. Returns false when the block budget is used up.
 */
export function dig(d, x, z, low, high) {
  if (low < -60) low = -60;
  return high < low || fill(d.dim, { x, y: low, z }, { x, y: high, z }, AIR, d.touch, breakable()) >= 0;
}
/** A block at an edge breaks loose and falls down. (dx, dz) points over the edge. */
export function tumble(d, b, dx, dz, flies = 0.4) {
  const id = b.typeId, cls = classOf(id), { x, y, z, permutation } = b;
  if (!cls || cls === NEVER) return false;
  let to;
  for (let i = 0; i <= 30; i++) {
    const q = blockAt(d.dim, x + dx, y - i, z + dz);
    if (!q) return false;
    if (!isOpen(q.typeId)) { to = y - i + 1; break; }
  }
  if (to === undefined || to > y || speed.blocks < 2 || !put(d.dim, x, y, z, AIR, d.touch, b)) return false;
  d.broken++;
  if (chance(flies) && fly(d, x + dx * 0.7, y, z + dz * 0.7, id, dx * 0.16 + rnd(-0.06, 0.06), 0.14, dz * 0.16 + rnd(-0.06, 0.06))) return true;
  if (chance(0.75)) put(d.dim, x + dx, to, z + dz, permutation, d.touch);
  shatter(d.dim, { x: x + dx + 0.5, y: to + 0.3, z: z + dz + 0.5 }, id);
  return true;
}

/** Throws people and animals away from a point. */
export function shockWave(d, at, reach, force, lift, who) {
  for (const e of who) {
    const l = e.location, dx = l.x - at.x, dz = l.z - at.z, r = Math.hypot(dx, dz) || 1;
    if (r > reach) continue;
    const k = 1 - r / reach;
    if (e.typeId === "minecraft:player") safe(() => e.applyKnockback({ x: (dx / r) * force * 2 * k, z: (dz / r) * force * 2 * k }, lift * k));
    else safe(() => e.applyImpulse({ x: (dx / r) * force * k, y: lift * k, z: (dz / r) * force * k }));
  }
}
