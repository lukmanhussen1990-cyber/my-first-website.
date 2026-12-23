// Finding the ground, sea and biome of a place.
import { BlockVolume, system } from "@minecraft/server";
import { blockAt, classOf, isGround, isLeaves, isLog, isOpen, isRock, isWater, topOf } from "./blocks.js";
import { key2, ringOf, safe } from "./util.js";

/** Plants and trees that stand on the ground but are not ground. */
const standing = [];
for (const w of ["oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "cherry", "mangrove", "pale_oak"]) standing.push(`minecraft:${w}_log`, `minecraft:${w}_leaves`);
standing.push("minecraft:azalea_leaves", "minecraft:azalea_leaves_flowered", "minecraft:snow_layer", "minecraft:bamboo", "minecraft:brown_mushroom_block", "minecraft:red_mushroom_block", "minecraft:mushroom_stem", "minecraft:leaf_litter", "rdp:charred_log", "rdp:ash_layer", "rdp:sand_layer");

/** The ground block of a column, below trees and plants. With "wet" the surface of water counts as ground. */
export function groundOf(dim, x, z, wet = false, top = topOf(dim, x, z)) {
  if (!top) return undefined;
  const id = top.typeId;
  if (isWater(id) ? wet : !isOpen(id) && !isLeaves(id) && !isLog(id) && !standing.includes(id)) return top;
  const g = safe(() => dim.getBlockBelow({ x, y: top.y, z }, { includeLiquidBlocks: false, includePassableBlocks: false, excludeTypes: standing, maxDistance: 90 })) ?? undefined;
  if (!wet || !g || !isWater(blockAt(dim, x, g.y + 1, z)?.typeId ?? "")) return g;
  // Trees or plants over water: look for its surface.
  let w = blockAt(dim, x, g.y + 1, z);
  for (let y = g.y + 2; y < top.y; y++) { const b = blockAt(dim, x, y, z); if (!b || !isWater(b.typeId)) break; w = b; }
  return w;
}
/** Height of the ground, or undefined when it is not loaded. */
export const groundY = (dim, x, z) => groundOf(dim, x, z)?.y;

/** Heights of the land inside a circle: ground, water surface, highest block, and what stands there. */
export class HeightMap {
  constructor(dim, cx, cz, r, square = false) {
    this.square = square;
    this.dim = dim; this.cx = cx; this.cz = cz; this.r = r; this.w = r * 2 + 1;
    const n = this.w * this.w;
    this.y = new Int16Array(n).fill(-999); // ground, or the roof of a building
    this.sea = new Int16Array(n).fill(-999); // water surface
    this.top = new Int16Array(n).fill(-999); // highest block
    this.house = new Uint8Array(n); // 1 where something is built: "y" is its roof then
    /** Columns with something built, and columns with trees. @type {[number, number][]} */
    this.built = [];
    /** @type {[number, number][]} */
    this.trees = [];
    /** Columns under the open sky by the height of their ground. @type {Map<number, [number, number][]>} */
    this.heights = new Map();
    /** Number of measured columns, of them covered by water. */
    this.count = 0;
    this.wet = 0;
    this.ready = false;
  }
  index(x, z) {
    const i = x - this.cx + this.r, j = z - this.cz + this.r;
    return i < 0 || j < 0 || i >= this.w || j >= this.w ? -1 : j * this.w + i;
  }
  ground(x, z) { const i = this.index(x, z); return i < 0 ? -999 : this.y[i]; }
  water(x, z) { const i = this.index(x, z); return i < 0 ? -999 : this.sea[i]; }
  highest(x, z) { const i = this.index(x, z); return i < 0 ? -999 : this.top[i]; }
  /** Job: measures every column, from the centre outwards. "box" [x1, z1, x2, z2] leaves out everything outside of it. */
  *measure(box = undefined) {
    let n = 0;
    for (let ring = 0; ring <= this.r; ring++) {
      for (const [dx, dz] of ringOf(ring)) {
        if (!this.square && dx * dx + dz * dz > (this.r + 0.5) * (this.r + 0.5)) continue;
        const x = this.cx + dx, z = this.cz + dz;
        if (box && (x < box[0] || z < box[1] || x > box[2] || z > box[3])) continue;
        this.look(x, z);
        if (++n % 12 === 0) yield;
      }
    }
    this.ready = true;
  }
  look(x, z) {
    this.see(x, z);
    const i = this.index(x, z), y = this.y[i];
    if (y === -999 || this.top[i] > Math.max(y, this.sea[i]) + 4) return;
    const l = this.heights.get(y);
    if (l) l.push([x, z]); else this.heights.set(y, [[x, z]]);
  }
  see(x, z) {
    const { dim } = this, i = this.index(x, z), top = topOf(dim, x, z);
    if (!top) return;
    this.count++;
    this.top[i] = top.y;
    const g = groundOf(dim, x, z, true, top);
    if (!g) return;
    if (isWater(g.typeId)) {
      this.wet++;
      this.sea[i] = g.y;
      this.y[i] = safe(() => dim.getBlockBelow({ x, y: g.y, z }, { includeLiquidBlocks: false, includePassableBlocks: false, maxDistance: 60 })?.y) ?? g.y - 1;
      return;
    }
    this.y[i] = g.y;
    const id = g.typeId;
    if (!isGround(id) && !isRock(id) && classOf(id) && !id.startsWith("rdp:")) { this.built.push([x, z]); this.house[i] = 1; }
    else if (top.y > g.y + 1 && (isLeaves(top.typeId) || isLog(top.typeId))) this.trees.push([x, z]);
  }
  /** Edges where the land falls by at least "min" blocks: [x, z, direction x, direction z]. */
  cliffs(min = 3) {
    /** @type {[number, number, number, number][]} */
    const out = [];
    const house = new Set(this.built.map(([x, z]) => key2(x, z)));
    for (let z = this.cz - this.r + 1; z < this.cz + this.r; z++) for (let x = this.cx - this.r + 1; x < this.cx + this.r; x++) {
      const y = this.ground(x, z);
      if (y === -999 || house.has(key2(x, z))) continue;
      for (const [i, k] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const o = this.ground(x + i, z + k); if (o !== -999 && y - o >= min) { out.push([x, z, i, k]); break; } }
    }
    return out;
  }
  /** Height below which the given part (0 to 1) of the dry land lies, within "reach" of the middle. */
  low(part, reach = this.r) {
    const list = new Int16Array((reach * 2 + 1) ** 2);
    let n = 0;
    for (let z = -reach; z <= reach; z++) for (let x = -reach; x <= reach; x++) {
      if (!this.square && x * x + z * z > reach * reach) continue;
      const i = this.index(this.cx + x, this.cz + z);
      if (i >= 0 && this.y[i] !== -999 && this.sea[i] === -999) list[n++] = this.y[i];
    }
    return n ? list.subarray(0, n).sort()[Math.floor(n * part)] : undefined;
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
  const heights = new Map(), step = reach > 24 ? 6 : 4;
  for (let dx = -reach; dx <= reach; dx += step) for (let dz = -reach; dz <= reach; dz += step) {
    const d = Math.hypot(dx, dz);
    if (d > reach) continue;
    const top = groundOf(dim, c.x + dx, c.z + dz, true);
    if (!top || !isWater(top.typeId)) continue;
    const below = blockAt(dim, c.x + dx, top.y - 1, c.z + dz);
    if (!below || !isWater(below.typeId)) continue; // puddles and rivers of one block do not count
    n++; sx += dx; sz += dz; near = Math.min(near, d);
    heights.set(top.y, (heights.get(top.y) ?? 0) + 1);
  }
  if (!n) return undefined;
  const y = [...heights].sort((a, b) => b[1] - a[1])[0][0];
  return { columns: n * step * step, x: c.x + sx / n, z: c.z + sz / n, y, near };
}

/** Number of blocks of some types in a box. */
export const countBlocks = (dim, a, b, types) => safe(() => dim.getBlocks(new BlockVolume(a, b), { includeTypes: types }, true).getCapacity(), 0);

/** Remembers columns, for example how often a storm has scraped them. */
export class Columns {
  constructor() { this.map = new Map(); }
  get(x, z) { return this.map.get(key2(x, z)) ?? 0; }
  add(x, z, n = 1) { const k = key2(x, z), v = (this.map.get(k) ?? 0) + n; this.map.set(k, v); return v; }
}
