// Water that comes and goes: it rises layer by layer, reaches only connected places, pushes, drains and leaves mud.
// Every changed cell is written down with the world, so that a world that was closed in the middle of a flood dries up by itself.
import { BlockVolume, world } from "@minecraft/server";
import { AIR, blockAt, isDoor, isOpen, isWater, isWeak, noteBox, put } from "../core/blocks.js";
import { sound, spark } from "../core/fx.js";
import { job, WAIT } from "../core/jobs.js";
import { refund, speed, take } from "../core/speed.js";
import { shatter } from "../core/debris.js";
import { chance, key, noise, rnd, safe } from "../core/util.js";

const WATER = "minecraft:water";
const WET = "rdp:wet_", DRY = "rdp:dry_";
const FOUR = [[1, 0], [-1, 0], [0, 1], [0, -1]];
/** Water runs through these without filling them. */
const leaky = (b) => /fence(?!_gate)|bars$|chain$|scaffolding/.test(b.typeId) || (/door$|fence_gate$/.test(b.typeId) && !!safe(() => b.permutation.getState("open_bit")));
const closedDoor = (b) => isDoor(b.typeId) || /fence_gate$|trapdoor$/.test(b.typeId);

/** Rows of cells as text: "z,x,length;..." in base 36. */
function pack(cells) {
  const rows = new Map();
  for (const [x, z] of cells) {
    let r = rows.get(z);
    if (!r) rows.set(z, (r = []));
    r.push(x);
  }
  const out = [];
  for (const [z, xs] of rows) {
    xs.sort((a, b) => a - b);
    for (let i = 0; i < xs.length;) {
      let n = 1;
      while (xs[i + n] === xs[i] + n) n++;
      out.push(`${z.toString(36)},${xs[i].toString(36)},${n.toString(36)}`);
      i += n;
    }
  }
  return out.join(";");
}
const unpack = (text) => text.split(";").filter(Boolean).map((r) => r.split(",").map((v) => parseInt(v, 36)));

export class Water {
  /** @param {any} d the disaster @param {number} reach how far from the centre water may stand */
  constructor(d, reach) {
    this.d = d;
    this.dim = d.dim;
    this.reach = reach;
    /** Cells that were filled, by height. @type {Map<number, Map<number, number[]>>} */
    this.layers = new Map();
    /** Cells of the sea that were taken away, by height. @type {Map<number, Map<number, number[]>>} */
    this.taken = new Map();
    this.count = 0;
    this.level = -999;
    /** Everything that has been looked at. */
    this.known = new Set();
    /** @type {{x: number, y: number, z: number}[]} */
    this.again = [];
    /** Closed doors with water in front of them. @type {Map<number, {x: number, y: number, z: number, since: number}>} */
    this.doors = new Map();
    this.waiting = false;
    /** Heights that are written down already. */
    this.saved = new Set();
  }
  has(x, y, z) { return !!this.layers.get(y)?.has(key(x, 0, z)); }
  at(p) { return this.has(Math.floor(p.x), Math.floor(p.y + 0.2), Math.floor(p.z)) || this.has(Math.floor(p.x), Math.floor(p.y + 1), Math.floor(p.z)); }
  get wet() { return this.layers.size > 0; }

  record(x, y, z) {
    let l = this.layers.get(y);
    if (!l) this.layers.set(y, (l = new Map()));
    const k = key(x, 0, z);
    if (l.has(k)) return;
    l.set(k, [x, z]);
    this.count++;
  }
  /** Puts water into one cell and washes away what is weak. */
  add(x, y, z, block = undefined) {
    const b = block ?? blockAt(this.dim, x, y, z);
    if (!b || isWater(b.typeId)) return false;
    if (!put(this.dim, x, y, z, WATER, this.d.touch, b)) return false;
    this.record(x, y, z);
    return true;
  }

  /**
   * Job: lets the water rise to a level. It starts at the seeds, falls into every hole first and spreads sideways from there.
   * "perTick" limits how fast it spreads.
   */
  *rise(level, seeds = [], perTick = 70) {
    this.level = level;
    const queue = [...seeds, ...this.again];
    this.again = [];
    for (const [x, z] of this.layers.get(level - 1)?.values() ?? []) queue.push({ x, y: level, z });
    let n = 0, looked = 0;
    for (let i = 0; i < queue.length; i++) {
      const { x, y, z } = queue[i];
      if (y > this.level || y < this.d.at.y - 40) continue;
      const k = key(x, y, z);
      if (this.known.has(k)) continue;
      if ((x - this.d.at.x) ** 2 + (z - this.d.at.z) ** 2 > this.reach ** 2) continue;
      const b = blockAt(this.dim, x, y, z);
      if (++looked % 24 === 0) yield;
      if (!b) continue;
      const id = b.typeId;
      if (!isWater(id)) {
        if (!isOpen(id) && !isWeak(id)) {
          if (leaky(b)) { this.known.add(k); spread(queue, x, y, z); continue; }
          if (closedDoor(b)) { if (!this.doors.has(k)) this.doors.set(k, { x, y, z, since: this.d.t }); continue; }
          this.known.add(k);
          continue;
        }
        while (this.d.breaking && speed.blocks < 1) yield WAIT;
        if (!this.d.breaking || !this.add(x, y, z, b)) { this.known.add(k); continue; }
        if (this.count > 60000) return;
        if (++n % perTick === 0) yield 1;
      }
      this.known.add(k);
      spread(queue, x, y, z);
    }
    this.save(level);
    for (const y of this.layers.keys()) if (y < level && !this.saved.has(y)) this.save(y);
  }

  /** Doors hold for a while, then they give way and the water runs on behind them. */
  tryDoors(seconds) {
    for (const [k, p] of this.doors) {
      if (this.d.t - p.since < seconds * 20) continue;
      this.doors.delete(k);
      const b = blockAt(this.dim, p.x, p.y, p.z);
      if (b && closedDoor(b) && this.d.breaking) {
        const id = b.typeId;
        for (const j of [1, -1]) { const o = blockAt(this.dim, p.x, p.y + j, p.z); if (o && o.typeId === id) { this.doors.delete(key(p.x, p.y + j, p.z)); put(this.dim, p.x, p.y + j, p.z, AIR, this.d.touch, o); this.again.push({ x: p.x, y: p.y + j, z: p.z }); } }
        put(this.dim, p.x, p.y, p.z, AIR, this.d.touch, b);
        shatter(this.dim, { x: p.x + 0.5, y: p.y + 0.5, z: p.z + 0.5 }, "minecraft:oak_planks");
        sound(this.dim, "dig.wood", p, 1, 0.6);
      }
      this.again.push(p);
    }
    if (this.again.length && !this.waiting) {
      this.waiting = true;
      const flow = this.rise(this.level);
      this.d.job((function* (w) { yield* flow; w.waiting = false; })(this));
    }
  }

  /** Takes a piece of the sea away; it comes back with refill(). */
  dryUp(x, y, z) {
    const b = blockAt(this.dim, x, y, z);
    if (!b || !isWater(b.typeId) || !put(this.dim, x, y, z, AIR, this.d.touch, b)) return false;
    let l = this.taken.get(y);
    if (!l) this.taken.set(y, (l = new Map()));
    l.set(key(x, 0, z), [x, z]);
    return true;
  }
  /** Job: the sea comes back, from the bottom to the top. */
  *refill() {
    for (const y of [...this.taken.keys()].sort((a, b) => a - b)) {
      for (const [x, z] of this.taken.get(y).values()) {
        const b = blockAt(this.dim, x, y, z);
        if (!b || !isOpen(b.typeId)) continue;
        while (!take(1)) yield WAIT;
        safe(() => b.setType(WATER));
        if (speed.blocks % 24 === 0) yield;
      }
      this.taken.delete(y);
      safe(() => world.setDynamicProperty(DRY + (y + 64), undefined));
    }
  }

  /** Job: drains from the top. One layer goes quickly, because water between two sources would fill itself up again. */
  *drain(pause, onLayer = undefined) {
    for (const y of [...this.layers.keys()].sort((a, b) => b - a)) {
      const cells = [...this.layers.get(y).values()].sort((a, b) => a[0] - b[0] || a[1] - b[1]);
      yield* clearCells(this.dim, y, cells);
      this.layers.delete(y);
      this.count -= cells.length;
      safe(() => world.setDynamicProperty(WET + (y + 64), undefined));
      onLayer?.(y, cells);
      yield Math.max(6, Math.round(pause));
      // Whatever has filled itself up again goes as well.
      yield* clearCells(this.dim, y, cells, true);
    }
    this.known.clear();
    this.level = -999;
  }

  /** Writes a layer down with the world. */
  save(y) {
    this.saved.add(y);
    const wet = this.layers.get(y), dry = this.taken.get(y);
    if (wet) safe(() => world.setDynamicProperty(WET + (y + 64), pack(wet.values()).slice(0, 32000)));
    if (dry) safe(() => world.setDynamicProperty(DRY + (y + 64), pack(dry.values()).slice(0, 32000)));
  }
}
function spread(queue, x, y, z) {
  queue.push({ x, y: y - 1, z });
  for (const [i, k] of FOUR) queue.push({ x: x + i, y, z: z + k });
  queue.push({ x, y: y + 1, z });
}

/** Removes water in rows. With "check" only cells that are water again are touched. */
function* clearCells(dim, y, cells, check = false) {
  for (let i = 0; i < cells.length;) {
    // Cells are sorted by x, then z: rows along z.
    const [x, z] = cells[i];
    let n = 1;
    while (n < 60 && cells[i + n] && cells[i + n][0] === x && cells[i + n][1] === z + n) n++;
    i += n;
    while (!take(n)) yield WAIT;
    const a = { x, y, z }, b = { x, y, z: z + n - 1 };
    const done = safe(() => dim.fillBlocks(new BlockVolume(a, b), AIR, { blockFilter: { includeTypes: ["minecraft:water", "minecraft:flowing_water"] }, ignoreChunkBoundErrors: true }).getCapacity(), 0);
    refund(n - done);
    if (done && !check) noteBox(a, b);
    if (i % 5 === 0) yield;
  }
}

/** Job: leaves mud behind. "sea" also leaves wet sand and seaweed. */
export function* leaveMud(d, columns, sea = false) {
  const seed = Math.floor(rnd(1e5));
  let n = 0;
  for (const [x, z] of columns) {
    if (++n % 20 === 0) yield;
    if (!d.breaking) return;
    const v = noise(x / 5, z / 5, seed);
    if (v < 0.42) continue;
    const y = d.groundY(x, z);
    if (y === undefined) continue;
    const b = blockAt(d.dim, x, y, z), up = blockAt(d.dim, x, y + 1, z);
    if (!b || !up) continue;
    while (speed.blocks < 2) yield WAIT;
    if (/^minecraft:(grass_block|dirt|podzol|farmland|dirt_path|grass_path|coarse_dirt|dirt_with_roots)$/.test(b.typeId)) put(d.dim, x, y, z, v > 0.58 || !sea ? "minecraft:mud" : "rdp:wet_sand", d.touch, b);
    else if (sea && /^minecraft:(sand|red_sand|gravel)$/.test(b.typeId)) put(d.dim, x, y, z, "rdp:wet_sand", d.touch, b);
    else continue;
    if (sea && up.typeId === AIR && chance(0.05)) put(d.dim, x, y + 1, z, "rdp:seaweed", d.touch, up);
  }
}

/** Foam and drops where water breaks something or runs fast. */
export function splash(dim, p, size = 1) {
  spark(dim, "rdp:foam", p, { size, power: 0.6 });
}

/** The world was closed in the middle of a flood: takes the water back as soon as the place is loaded again. */
export function repairWater() {
  for (const id of world.getDynamicPropertyIds()) {
    const wet = id.startsWith(WET);
    if (!wet && !id.startsWith(DRY)) continue;
    const y = Number(id.slice(8)) - 64, rows = unpack(String(world.getDynamicProperty(id) ?? ""));
    job((function* () {
      const dim = world.getDimension("overworld");
      yield 40;
      for (const [z, x, n] of rows) {
        while (!blockAt(dim, x, y, z) || !blockAt(dim, x + n - 1, y, z)) yield 100;
        while (!take(n)) yield WAIT;
        const v = new BlockVolume({ x, y, z }, { x: x + n - 1, y, z });
        safe(() => (wet ? dim.fillBlocks(v, AIR, { blockFilter: { includeTypes: ["minecraft:water", "minecraft:flowing_water"] }, ignoreChunkBoundErrors: true })
          : dim.fillBlocks(v, WATER, { blockFilter: { includeTypes: [AIR, "minecraft:flowing_water"] }, ignoreChunkBoundErrors: true })));
        yield;
      }
      world.setDynamicProperty(id, undefined);
    })(), "repair");
  }
}
export const openRepairs = () => world.getDynamicPropertyIds().filter((id) => id.startsWith(WET) || id.startsWith(DRY)).length;
