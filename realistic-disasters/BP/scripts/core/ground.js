// Finding the ground, sea and biome of a place.
import { BlockVolume, system } from "@minecraft/server";
import { blockAt, isLeaves, isLog, isOpen, isWater, topOf } from "./blocks.js";
import { key2, ringOf, safe } from "./util.js";

/** Plants and trees that stand on the ground but are not ground. */
const standing = [];
for (const w of ["oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "cherry", "mangrove", "pale_oak"]) standing.push(`minecraft:${w}_log`, `minecraft:${w}_leaves`);
standing.push("minecraft:azalea_leaves", "minecraft:azalea_leaves_flowered", "minecraft:snow_layer", "minecraft:bamboo", "minecraft:brown_mushroom_block", "minecraft:red_mushroom_block", "minecraft:mushroom_stem", "minecraft:leaf_litter", "rdp:charred_log", "rdp:ash_layer", "rdp:sand_layer");

/** The ground block of a column, below trees and plants. Water counts when "wet" is true. */
export function groundOf(dim, x, z, wet = false) {
  const top = topOf(dim, x, z);
  if (!top) return undefined;
  const id = top.typeId;
  if (isWater(id)) return wet ? top : safe(() => dim.getBlockBelow(top.location, { includeLiquidBlocks: false, includePassableBlocks: false, excludeTypes: standing, maxDistance: 80 }));
  if (!isOpen(id) && !isLeaves(id) && !isLog(id) && !standing.includes(id)) return top;
  return safe(() => dim.getBlockBelow({ x, y: top.y, z }, { includeLiquidBlocks: wet, includePassableBlocks: false, excludeTypes: standing, maxDistance: 80 })) ?? undefined;
}
/** Height of the ground, or undefined when it is not loaded. */
export const groundY = (dim, x, z) => groundOf(dim, x, z)?.y;

/** Heights of the land inside a circle: ground, water surface and whether the column is loaded. */
export class HeightMap {
  constructor(dim, cx, cz, r) {
    this.dim = dim; this.cx = cx; this.cz = cz; this.r = r; this.w = r * 2 + 1;
    this.y = new Int16Array(this.w * this.w).fill(-999); // ground
    this.sea = new Int16Array(this.w * this.w).fill(-999); // water surface
    this.ready = false;
  }
  index(x, z) {
    const i = x - this.cx + this.r, j = z - this.cz + this.r;
    return i < 0 || j < 0 || i >= this.w || j >= this.w ? -1 : j * this.w + i;
  }
  ground(x, z) { const i = this.index(x, z); return i < 0 ? -999 : this.y[i]; }
  water(x, z) { const i = this.index(x, z); return i < 0 ? -999 : this.sea[i]; }
  /** Job: measures every column, from the centre outwards. */
  *measure() {
    let n = 0;
    for (let ring = 0; ring <= this.r; ring++) {
      for (const [dx, dz] of ringOf(ring)) {
        if (dx * dx + dz * dz > (this.r + 0.5) * (this.r + 0.5)) continue;
        const x = this.cx + dx, z = this.cz + dz, i = this.index(x, z);
        const top = topOf(this.dim, x, z);
        if (top) {
          if (isWater(top.typeId)) {
            this.sea[i] = top.y;
            this.y[i] = groundY(this.dim, x, z) ?? top.y - 1;
          } else this.y[i] = groundY(this.dim, x, z) ?? -999;
        }
        if (++n % 12 === 0) yield;
      }
    }
    this.ready = true;
  }
}
/** Fraction of a circle that is loaded, tested on a coarse grid. */
export function loadedRadius(dim, c, r) {
  for (; r > 8; r -= 4) {
    let missing = 0;
    for (let a = 0; a < 8; a++) if (!blockAt(dim, Math.round(c.x + Math.cos((a * Math.PI) / 4) * r), 64, Math.round(c.z + Math.sin((a * Math.PI) / 4) * r))) missing++;
    if (missing <= 2) return r; // a corner may be missing: every single block is checked again later
  }
  return r;
}

/** Asks the game which kind of land a place is. There is no script call for it, so a hidden probe entity answers. */
export function biomeAt(dim, pos, answer) {
  const probe = safe(() => dim.spawnEntity("rdp:biome_probe", pos));
  if (!probe) { answer("other"); return; }
  let tries = 0;
  const id = system.runInterval(() => {
    const land = safe(() => String(probe.getProperty("rdp:land")), "other");
    if (land === "unknown" && ++tries < 8) return;
    system.clearRun(id);
    safe(() => probe.remove());
    answer(land === "unknown" ? "other" : land);
  }, 1);
}

/** Water columns around a place: how many, their middle and the surface height. */
export function findSea(dim, c, reach) {
  let n = 0, sx = 0, sz = 0, near = Infinity;
  const heights = new Map();
  for (let dx = -reach; dx <= reach; dx += 4) for (let dz = -reach; dz <= reach; dz += 4) {
    const d = Math.hypot(dx, dz);
    if (d > reach) continue;
    const top = topOf(dim, c.x + dx, c.z + dz);
    if (!top || !isWater(top.typeId)) continue;
    const below = blockAt(dim, c.x + dx, top.y - 1, c.z + dz);
    if (!below || !isWater(below.typeId)) continue; // puddles and rivers of one block do not count
    n++; sx += dx; sz += dz; near = Math.min(near, d);
    heights.set(top.y, (heights.get(top.y) ?? 0) + 1);
  }
  if (!n) return undefined;
  const y = [...heights].sort((a, b) => b[1] - a[1])[0][0];
  return { columns: n * 16, x: c.x + sx / n, z: c.z + sz / n, y, near };
}

/** Number of blocks of some types in a box. */
export const countBlocks = (dim, a, b, types) => safe(() => dim.getBlocks(new BlockVolume(a, b), { includeTypes: types }, true).getCapacity(), 0);

/** Remembers columns, for example how often a storm has scraped them. */
export class Columns {
  constructor() { this.map = new Map(); }
  get(x, z) { return this.map.get(key2(x, z)) ?? 0; }
  add(x, z, n = 1) { const k = key2(x, z), v = (this.map.get(k) ?? 0) + n; this.map.set(k, v); return v; }
}
