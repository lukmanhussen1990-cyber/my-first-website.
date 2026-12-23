// The nest: flesh, slime threads and pulsing eggs in dark caves and swamps. It grows slowly, and fire destroys it.
import { BlockVolume, EntityDamageCause, ItemStack, world } from "@minecraft/server";
import { CATCH, NEST } from "../config.js";
import { settings, mayBreak } from "../core/settings.js";
import { sound, spark } from "../core/fx.js";
import { alive, hurt, masked, mortal } from "../core/people.js";
import { AIR, blockAt, classOf, isGround, isOpen, isRock, isWater, perm, topOf } from "../core/blocks.js";
import { take } from "../core/speed.js";
import { job, WAIT } from "../core/jobs.js";
import { biomeAt } from "../core/ground.js";
import { TAU, chance, irnd, key, rnd, safe, shuffle } from "../core/util.js";
import { LARVA_ID, releaseLarvae } from "./larva.js";
import { infect } from "./infection.js";
import { wearMask } from "../core/mask.js";

export const FLESH = "rdp:nest_flesh", EGGS = "rdp:egg_cluster", THREADS = "rdp:slime_threads";
const PARTS = [FLESH, EGGS, THREADS];
const isPart = (id) => PARTS.includes(id);
const SIX = [[1, 0, 0], [-1, 0, 0], [0, 0, 1], [0, 0, -1], [0, 1, 0], [0, -1, 0]];
/** The nest eats into soil and stone, never into anything somebody has built. */
const eatable = (id) => isGround(id) || (isRock(id) && classOf(id) <= 5 && id !== "minecraft:bedrock" && !/_ore$/.test(id));

const box = (p, r, h = r) => new BlockVolume({ x: Math.floor(p.x) - r, y: Math.floor(p.y) - h, z: Math.floor(p.z) - r }, { x: Math.floor(p.x) + r, y: Math.floor(p.y) + h, z: Math.floor(p.z) + r });
export const partsNear = (dim, p, r = 8, h = 5) => safe(() => dim.getBlocks(box(p, r, h), { includeTypes: PARTS }, true).getCapacity(), 0);

// ---------------------------------------------------------------- growing
function place(dim, x, y, z, what) {
  if (!take(1)) return false;
  return !!safe(() => { dim.setBlockPermutation({ x, y, z }, perm(what)); return true; });
}
/** One step of growth next to a flesh block. */
export function growNest(block, limit) {
  const { dimension: dim, x, y, z } = block;
  if (!settings.parasites || !mayBreak() || partsNear(dim, block) >= limit) return;
  for (const [i, j, k] of shuffle([...SIX])) {
    const b = blockAt(dim, x + i, y + j, z + k);
    if (!b) return;
    const id = b.typeId;
    if (id === AIR || /cave_vines|glow_lichen|vine$/.test(id)) {
      // Eggs stand on flesh, threads hang below it.
      if (j === 1 && chance(0.3)) place(dim, b.x, b.y, b.z, EGGS);
      else if (j === -1 && chance(0.6)) place(dim, b.x, b.y, b.z, THREADS);
      else continue;
      return;
    }
    if (!eatable(id)) continue;
    // Only where it touches the air: the nest is a skin on the walls of the cave.
    if (!SIX.some(([a, c, e]) => blockAt(dim, b.x + a, b.y + c, b.z + e)?.typeId === AIR)) continue;
    if (place(dim, b.x, b.y, b.z, FLESH)) sound(dim, "rdp.worm.squish", b.location, 0.5, 0.7);
    return;
  }
}

/** Starts a nest around a place in a cave or a swamp. */
export function startNest(dim, at, size = 16, loot = false) {
  const x0 = Math.floor(at.x), z0 = Math.floor(at.z);
  let y0 = Math.floor(at.y);
  for (let i = 0; i < 12 && isOpen(blockAt(dim, x0, y0 - 1, z0)?.typeId ?? "x"); i++) y0--;
  if (partsNear(dim, { x: x0, y: y0, z: z0 }, 12, 6)) return false;
  const floors = [];
  for (let i = -4; i <= 4; i++) for (let k = -4; k <= 4; k++) for (let j = -3; j <= 4; j++) {
    const b = blockAt(dim, x0 + i, y0 + j, z0 + k), up = b && blockAt(dim, x0 + i, y0 + j + 1, z0 + k);
    if (b && up && eatable(b.typeId) && up.typeId === AIR) floors.push({ x: b.x, y: b.y, z: b.z, d: Math.hypot(i, j, k) + rnd(1.5) });
  }
  if (floors.length < 6) return false;
  floors.sort((a, b) => a.d - b.d);
  job((function* () {
    const list = floors.slice(0, size);
    for (const [n, f] of list.entries()) {
      while (!place(dim, f.x, f.y, f.z, FLESH)) yield WAIT;
      if (n === 0 && loot) { chest(dim, f.x, f.y + 1, f.z); continue; }
      if (chance(0.34)) place(dim, f.x, f.y + 1, f.z, EGGS);
      // Threads from the ceiling.
      const roof = safe(() => dim.getBlockAbove({ x: f.x, y: f.y + 1, z: f.z }, { maxDistance: 7, includePassableBlocks: false }));
      if (roof && roof.y > f.y + 2 && chance(0.4) && eatable(roof.typeId) && blockAt(dim, f.x, roof.y - 1, f.z)?.typeId === AIR) place(dim, f.x, roof.y - 1, f.z, THREADS);
      yield;
    }
    sound(dim, "rdp.worm.squish", at, 1, 0.6);
  })(), "nest");
  return true;
}
/** What the worms have left of their victims. */
const LEFT = [["minecraft:bone", 2, 6], ["minecraft:string", 2, 5], ["minecraft:leather", 1, 4], ["minecraft:iron_nugget", 4, 12], ["minecraft:gold_nugget", 3, 10], ["minecraft:arrow", 3, 9], ["minecraft:rotten_flesh", 1, 3], ["rdp:infected_meat", 1, 3]];
const TREASURE = [["minecraft:emerald", 1, 4], ["minecraft:iron_ingot", 2, 5], ["minecraft:gold_ingot", 1, 4], ["minecraft:diamond", 1, 2], ["minecraft:golden_apple", 1, 1], ["minecraft:experience_bottle", 2, 5], ["rdp:worm_teeth", 1, 3], ["rdp:worm_gland", 1, 1]];
function chest(dim, x, y, z) {
  if (!place(dim, x, y, z, "minecraft:chest")) return;
  const c = blockAt(dim, x, y, z)?.getComponent("minecraft:inventory")?.container;
  if (!c) return;
  const slots = shuffle([...Array(c.size).keys()]);
  for (const [id, a, b] of [...shuffle([...LEFT]).slice(0, irnd(4, 5)), ...shuffle([...TREASURE]).slice(0, irnd(1, 2))]) c.setItem(slots.pop(), new ItemStack(String(id), irnd(Number(a), Number(b))));
}

// ---------------------------------------------------------------- eggs
/** Hatches a cluster: 1 to 3 larvae come out. */
export function hatchEggs(dim, p, count = irnd(NEST.larvae[0], NEST.larvae[1])) {
  if (!take(1)) return false;
  safe(() => dim.setBlockType(p, AIR));
  const at = { x: Math.floor(p.x) + 0.5, y: Math.floor(p.y) + 0.3, z: Math.floor(p.z) + 0.5 };
  sound(dim, "rdp.worm.hatch", at, 1, rnd(0.9, 1.1));
  spark(dim, "rdp:slime", at, { n: 12 });
  releaseLarvae(dim, at, count);
  return true;
}
/** Eggs feel steps nearby. Sneaking people do not wake them. */
export function eggTick(block) {
  const { dimension: dim } = block, c = { x: block.x + 0.5, y: block.y + 0.5, z: block.z + 0.5 };
  if (fireNear(block)) { burnNest(dim, block); return; }
  for (const p of dim.getPlayers({ location: c, maxDistance: NEST.hatch })) {
    if (p.isSneaking || !mortal(p) || !alive(p)) continue;
    hatchEggs(dim, block);
    return;
  }
}

// ---------------------------------------------------------------- fire
const HOT = /fire$|lava$|^rdp:(wildfire|lava_crust)$|^minecraft:(magma|lit_)/;
export function fireNear(block) {
  const { dimension: dim, x, y, z } = block;
  return SIX.some(([i, j, k]) => HOT.test(blockAt(dim, x + i, y + j, z + k)?.typeId ?? ""));
}
/** The whole nest burns, not only the block that caught fire. The flames run from there to its last thread. */
export function burnNest(dim, from) {
  const at = { x: Math.floor(from.x), y: Math.floor(from.y), z: Math.floor(from.z) }, name = key(at.x, at.y, at.z);
  if (burning.has(name)) return;
  const found = safe(() => dim.getBlocks(box(at, 16, 10), { includeTypes: PARTS }, true)), list = [];
  if (!found?.getCapacity()) return;
  for (const p of found.getBlockLocationIterator()) { list.push({ x: p.x, y: p.y, z: p.z, d: Math.hypot(p.x - at.x, p.y - at.y, p.z - at.z) }); burning.add(key(p.x, p.y, p.z)); }
  list.sort((a, b) => a.d - b.d);
  job((function* () {
    try {
      for (const [i, p] of list.entries()) {
        const id = blockAt(dim, p.x, p.y, p.z)?.typeId;
        if (!id || !isPart(id)) continue;
        while (!place(dim, p.x, p.y, p.z, id === FLESH ? "minecraft:coarse_dirt" : "rdp:wildfire")) yield WAIT;
        if (id === FLESH && blockAt(dim, p.x, p.y + 1, p.z)?.typeId === AIR) place(dim, p.x, p.y + 1, p.z, "rdp:wildfire");
        if (i % 4 === 0) { sound(dim, "random.fizz", p, 0.8, rnd(0.7, 1)); spark(dim, "rdp:smoke", { x: p.x + 0.5, y: p.y + 0.7, z: p.z + 0.5 }, { size: 0.6 }); }
        // One block per tick near the start, so that the fire can be seen running.
        yield WAIT;
      }
      for (const e of safe(() => dim.getEntities({ type: LARVA_ID, location: at, maxDistance: 9 }), [])) { hurt(e, 3, EntityDamageCause.fire); safe(() => e.setOnFire(6)); }
    } finally {
      for (const p of list) burning.delete(key(p.x, p.y, p.z));
    }
  })(), "nest");
}
const burning = new Set();

// ---------------------------------------------------------------- spores and wild nests
/** Called every 200 ticks: spores in the air close to a nest. */
export function tickSpores() {
  for (const p of world.getAllPlayers()) {
    if (!mortal(p) && !settings.creativeInfection) continue;
    if (!alive(p) || !partsNear(p.dimension, p.location, CATCH.sporesReach, CATCH.sporesReach)) continue;
    spark(p.dimension, "rdp:spores", { x: p.location.x, y: p.location.y + 1, z: p.location.z }, { size: 4 });
    if (masked(p)) { wearMask(p, 3); continue; }
    sound(p.dimension, "rdp.body.cough", p.location, 0.5, 1.15);
    if (chance(CATCH.spores)) infect(p, "spores");
  }
}
/** Rarely a wild nest shows up in a dark cave or a swamp at some distance. */
export function tickWildNests() {
  if (!settings.parasites || !mayBreak()) return;
  for (const p of world.getAllPlayers()) {
    if (!chance(NEST.tries) || p.dimension.id !== "minecraft:overworld") continue;
    findPlace(p, (at) => {
      if (startNest(p.dimension, at, irnd(12, 20), true) && chance(0.4)) safe(() => p.dimension.spawnEntity("rdp:adult_worm", { x: at.x + 0.5, y: at.y, z: at.z + 0.5 }));
    });
  }
}
/** Looks for a dark cave floor or a swamp around a player. */
export function findPlace(player, found) {
  const { dimension: dim, location: l } = player;
  for (let i = 0; i < 24; i++) {
    const a = rnd(TAU), r = rnd(NEST.distance[0], NEST.distance[1]), x = Math.floor(l.x + Math.cos(a) * r), z = Math.floor(l.z + Math.sin(a) * r), top = topOf(dim, x, z);
    if (!top) continue;
    const y = irnd(Math.max(-56, Math.floor(l.y) - 24), Math.min(top.y - 12, Math.floor(l.y) + 12)), b = blockAt(dim, x, y, z);
    if (!b || b.typeId !== AIR || y > top.y - 12) continue;
    const ground = safe(() => dim.getBlockBelow({ x, y, z }, { maxDistance: 10, includePassableBlocks: false, includeLiquidBlocks: true }));
    if (!ground || isWater(ground.typeId) || !eatable(ground.typeId)) continue;
    if (safe(() => dim.containsBlock(box({ x, y, z }, 6), { includeTypes: ["minecraft:torch", "minecraft:lantern", "minecraft:lava", "minecraft:chest", "minecraft:crafting_table", "minecraft:bed"] }, true), true)) continue;
    found({ x, y: ground.y + 1, z });
    return;
  }
  const a = rnd(TAU), x = Math.floor(l.x + Math.cos(a) * 36), z = Math.floor(l.z + Math.sin(a) * 36), top = topOf(dim, x, z);
  if (!top || !isGround(top.typeId)) return;
  biomeAt(dim, { x: x + 0.5, y: top.y + 2, z: z + 0.5 }, (land) => { if (land === "swamp") found({ x, y: top.y + 1, z }); });
}
/** The nests a quake can break open: eggs near a place hatch. Returns how many clusters opened. */
export function breakOpen(dim, at, reach = 40) {
  const list = safe(() => dim.getBlocks(box(at, reach, 32), { includeTypes: [EGGS] }, true));
  let n = 0;
  if (list?.getCapacity()) for (const p of list.getBlockLocationIterator()) { if (n++ >= 4) break; hatchEggs(dim, p); }
  return n;
}
