// Water that comes and goes: it rises layer by layer, reaches only connected places, pushes, drains and leaves mud.
// The game lets water multiply wherever two springs meet. So the flood covers a square (no corner where it could grow out of it),
// every layer is looked through once more after it rose, and it drains in whole rows from one side to the other.
// Every layer is written down with the world: a world that was closed in the middle of a flood dries up by itself.
import { BlockVolume, world } from "@minecraft/server";
import { AIR, allowed, blockAt, fill, isDoor, isOpen, isWater, isWeak, noteBox, put } from "../core/blocks.js";
import { sound, spark } from "../core/fx.js";
import { job, WAIT } from "../core/jobs.js";
import { refund, speed, take } from "../core/speed.js";
import { shatter } from "../core/debris.js";
import { chance, irnd, noise, pick, rnd, safe } from "../core/util.js";

const WATER = "minecraft:water", WATERS = ["minecraft:water", "minecraft:flowing_water"];
/** Plants that hold water as long as they stand. */
const SOAKED = [...WATERS, "minecraft:bubble_column", "minecraft:seagrass", "minecraft:kelp", "minecraft:sea_pickle"];
const WET = "rdp:wet_", DRY = "rdp:dry_";
/** What is known about a cell. */
const LOOKED = 1, OURS = 2, NATURAL = 3, TAKEN = 4;
/** Water runs through these without filling them. */
const leaky = (b) => /fence(?!_gate)|bars$|chain$|scaffolding/.test(b.typeId) || (/door$|fence_gate$/.test(b.typeId) && !!safe(() => b.permutation.getState("open_bit")));
const closedDoor = (b) => isDoor(b.typeId) || /fence_gate$|trapdoor$/.test(b.typeId);
const EDGE = 3, LONG = 48;

export class Water {
  /**
   * @param {any} d the disaster
   * @param {any} map heights of the land before the flood
   * @param {(y: number) => number[]} area the box [x1, z1, x2, z2] that may be under water at a height
   * @param {number} floor lowest height that is filled; below it the water runs on by itself
   * @param {number} roof highest level
   */
  constructor(d, map, area, floor, roof) {
    this.d = d;
    this.dim = d.dim;
    this.map = map;
    this.area = area;
    const [x1, z1, x2, z2] = area(floor);
    this.x0 = x1 - EDGE; this.z0 = z1 - EDGE; this.y0 = floor;
    this.wx = x2 - x1 + 1 + EDGE * 2; this.wz = z2 - z1 + 1 + EDGE * 2; this.high = roof - floor + 2;
    this.cells = new Uint8Array(this.wx * this.wz * this.high);
    /** Cells under water, by height. */
    this.sizes = new Int32Array(this.high);
    this.count = 0;
    this.level = -999;
    /** Places to look at again: x, y, z, x, y, z ... @type {number[]} */
    this.again = [];
    /** Closed doors with water in front of them. @type {Map<number, {x: number, y: number, z: number, since: number}>} */
    this.doors = new Map();
    this.waiting = false;
    this.draining = false;
    /** Cells of the sea that lie dry. */
    this.dry = 0;
  }
  index(x, y, z) {
    const i = x - this.x0, j = y - this.y0, k = z - this.z0;
    return i < 0 || j < 0 || k < 0 || i >= this.wx || j >= this.high || k >= this.wz ? -1 : (j * this.wx + i) * this.wz + k;
  }
  has(x, y, z) { const i = this.index(x, y, z); return i >= 0 && this.cells[i] === OURS; }
  /** Is somebody at this place in the flood? */
  at(p) { const x = Math.floor(p.x), z = Math.floor(p.z); return this.has(x, Math.floor(p.y + 0.2), z) || this.has(x, Math.floor(p.y + 1), z); }
  get wet() { return this.count > 0; }
  /** Number of layers with water. */
  get layers() { let n = 0; for (const s of this.sizes) if (s) n++; return n; }
  /** Water of one height in rows: [x, [[z, length], ...]], from the lowest x to the highest. */
  rows(y, kind = OURS) {
    const out = [], j = y - this.y0;
    if (j < 0 || j >= this.high) return out;
    for (let i = 0; i < this.wx; i++) {
      const at = (j * this.wx + i) * this.wz, l = [];
      for (let k = 0; k < this.wz; k++) {
        if (this.cells[at + k] !== kind) continue;
        let n = 1;
        while (k + n < this.wz && this.cells[at + k + n] === kind) n++;
        l.push([this.z0 + k, n]);
        k += n;
      }
      if (l.length) out.push([this.x0 + i, l]);
    }
    return out;
  }
  /** Was there water before the flood? */
  natural(x, y, z) {
    const { map } = this, ground = map.ground(x, z), sea = map.water(x, z);
    if (sea !== -999 && y <= sea && y > ground) return true;
    if (ground !== -999 && y > ground) return false;
    const was = this.d.land.was(x, y, z);
    return was === undefined || isWater(was);
  }
  /** Above everything that stood there: surely nothing but air. */
  sure(x, y, z) { const t = this.map.highest(x, z); return t !== -999 && y > t; }
  mark(i, y) {
    if (this.cells[i] === OURS) return;
    this.cells[i] = OURS;
    this.sizes[y - this.y0]++;
    this.count++;
  }
  /** Puts water into one cell and washes away what is weak. */
  add(x, y, z, block = undefined) {
    const b = block ?? blockAt(this.dim, x, y, z), i = this.index(x, y, z);
    if (!b || i < 0 || isWater(b.typeId) || !this.d.touch(x, y - 1, z) || !put(this.dim, x, y, z, WATER, this.d.touch, b)) return false;
    this.mark(i, y);
    return true;
  }
  /** Puts water into a row of open cells. Returns false without budget. */
  addRow(x, y, a, b) {
    if (speed.blocks < b - a + 1) return false;
    if (!this.d.touch(x, y - 1, a, x, y - 1, b)) return true;
    fill(this.dim, { x, y, z: a }, { x, y, z: b }, WATER, this.d.touch, { includeTypes: [AIR, "minecraft:flowing_water"] });
    for (let z = a, i = this.index(x, y, a); z <= b; z++, i++) this.mark(i, y);
    return true;
  }

  /** Puts the open places of a row into the queue: one for every group that is surely open, and all doubtful ones. */
  offer(queue, x, y, a, b) {
    let i = this.index(x, y, a), group = false;
    for (let z = a; z <= b; z++) {
      if (i < 0 || z - this.z0 >= this.wz) { i = this.index(x, y, z + 1); group = false; continue; }
      const seen = this.cells[i++];
      if (seen || y === this.map.ground(x, z)) { group = false; continue; }
      const sure = this.sure(x, y, z);
      if (!sure || !group) queue.push(x, y, z);
      group = sure;
    }
  }
  spread(queue, x, y, a, b) {
    this.offer(queue, x, y - 1, a, b);
    this.offer(queue, x + 1, y, a, b);
    this.offer(queue, x - 1, y, a, b);
    this.offer(queue, x, y, a - 1, a - 1);
    this.offer(queue, x, y, b + 1, b + 1);
    if (y < this.level) this.offer(queue, x, y + 1, a, b);
  }

  /**
   * Job: lets the water rise to a level. It starts at the seeds, falls into every hole first and spreads sideways from there.
   * "perTick" limits how fast it spreads.
   * @param {number} level @param {Iterable<{x: number, y: number, z: number}>} seeds @param {number} perTick
   */
  *rise(level, seeds = [], perTick = 70) {
    this.level = Math.max(level, this.level);
    const { cells, d } = this, queue = this.again, more = seeds[Symbol.iterator]();
    this.again = [];
    for (const [x, l] of this.rows(level - 1)) for (const [z, n] of l) this.offer(queue, x, level, z, z + n - 1);
    let q = 0, n = 0, looked = 0;
    for (;;) {
      // First everything that is connected, then the next low place.
      let x, y, z;
      if (q < queue.length) { x = queue[q]; y = queue[q + 1]; z = queue[q + 2]; q += 3; } else {
        const s = more.next().value;
        if (!s) break;
        ({ x, y, z } = s);
      }
      if (this.draining || !d.breaking) return;
      if (++looked % 40 === 0) yield;
      const i = this.index(x, y, z);
      if (i < 0 || cells[i] || y > this.level) continue;
      const box = this.area(y);
      if (x < box[0] || z < box[1] || x > box[2] || z > box[3]) continue;
      if (this.sure(x, y, z)) {
        let a = z, b = z, f = i, g = i;
        while (a > box[1] && b - a < LONG && !cells[f - 1] && this.sure(x, y, a - 1)) { a--; f--; }
        while (b < box[3] && b - a < LONG && !cells[g + 1] && this.sure(x, y, b + 1)) { b++; g++; }
        while (!this.addRow(x, y, a, b)) { yield WAIT; if (this.draining || !d.breaking) return; }
        this.spread(queue, x, y, a, b);
        n += b - a + 1;
        looked += 5;
      } else {
        const b = blockAt(this.dim, x, y, z);
        if (!b) continue;
        const id = b.typeId;
        looked += 2;
        if (isWater(id)) {
          if (this.natural(x, y, z)) { cells[i] = NATURAL; continue; }
          this.mark(i, y);
        } else if (!isOpen(id) && !isWeak(id)) {
          if (closedDoor(b) && !leaky(b)) { if (!this.doors.has(i)) this.doors.set(i, { x, y, z, since: d.t }); continue; }
          cells[i] = LOOKED;
          if (!leaky(b)) continue;
        } else {
          while (d.breaking && speed.blocks < 1) yield WAIT;
          if (!d.breaking || !this.add(x, y, z, b)) { cells[i] = LOOKED; continue; }
        }
        this.spread(queue, x, y, z, z);
        n++;
      }
      if (n >= perTick) { n = 0; yield 1; }
    }
    yield* this.sweep(level);
    this.save(level);
  }
  /** Job: finds the water that the game has added by itself. Returns how much it was. */
  *sweep(y) {
    let found = 0, n = 0;
    const j = y - this.y0;
    if (j < 0 || j >= this.high) return 0;
    for (let i = 0; i < this.wx; i++) {
      const x = this.x0 + i, at = (j * this.wx + i) * this.wz;
      const list = safe(() => this.dim.getBlocks(new BlockVolume({ x, y, z: this.z0 }, { x, y, z: this.z0 + this.wz - 1 }), { includeTypes: WATERS }, true));
      const all = list?.getCapacity() ?? 0;
      if (++n % 8 === 0) yield;
      if (!all) continue;
      let mine = 0;
      for (let k = 0; k < this.wz; k++) if (this.cells[at + k] === OURS) mine++;
      if (all <= mine) continue;
      for (const p of list?.getBlockLocationIterator() ?? []) {
        const c = at + p.z - this.z0;
        if (this.cells[c] === OURS || this.cells[c] === NATURAL) continue;
        if (this.natural(p.x, p.y, p.z)) { this.cells[c] = NATURAL; continue; }
        this.mark(c, y);
        found++;
      }
      yield;
    }
    return found;
  }

  /** Doors hold for a while, then they give way and the water runs on behind them. */
  tryDoors(seconds) {
    for (const [k, p] of this.doors) {
      if (this.d.t - p.since < seconds * 20) continue;
      this.doors.delete(k);
      const b = blockAt(this.dim, p.x, p.y, p.z);
      if (b && closedDoor(b) && this.d.breaking) {
        const id = b.typeId;
        for (const j of [1, -1]) {
          const o = blockAt(this.dim, p.x, p.y + j, p.z);
          if (o?.typeId !== id || !isDoor(id)) continue;
          this.doors.delete(this.index(p.x, p.y + j, p.z));
          put(this.dim, p.x, p.y + j, p.z, AIR, this.d.touch, o);
          this.again.push(p.x, p.y + j, p.z);
        }
        put(this.dim, p.x, p.y, p.z, AIR, this.d.touch, b);
        shatter(this.dim, { x: p.x + 0.5, y: p.y + 0.5, z: p.z + 0.5 }, "minecraft:oak_planks");
        sound(this.dim, "dig.wood", p, 1, 0.6);
        splash(this.dim, { x: p.x + 0.5, y: p.y + 0.5, z: p.z + 0.5 }, 1.2);
      }
      this.again.push(p.x, p.y, p.z);
    }
    if (this.again.length && !this.waiting) {
      this.waiting = true;
      const more = this.rise(this.level);
      this.d.job((function* (w) { yield* more; w.waiting = false; })(this));
    }
  }

  /** Takes a row of the sea away; it comes back with refill(). Returns false without budget. */
  dryUp(x, y, a, b) {
    if (speed.blocks < b - a + 1) return false;
    if (!this.d.touch(x, y - 1, a, x, y - 1, b)) return true;
    fill(this.dim, { x, y, z: a }, { x, y, z: b }, AIR, this.d.touch, { includeTypes: SOAKED });
    for (let z = a; z <= b; z++) { const i = this.index(x, y, z); if (i >= 0 && this.cells[i] !== TAKEN) { this.cells[i] = TAKEN; this.dry++; } }
    return true;
  }
  /** Job: the sea comes back, from the bottom to the top. */
  *refill() {
    for (let y = this.y0; y < this.y0 + this.high; y++) {
      const rows = this.rows(y, TAKEN);
      if (!rows.length) continue;
      yield* flow(this.dim, y, rows, true);
      const j = y - this.y0;
      for (let i = j * this.wx * this.wz; i < (j + 1) * this.wx * this.wz; i++) if (this.cells[i] === TAKEN) this.cells[i] = NATURAL;
      safe(() => world.setDynamicProperty(DRY + (y + 64), undefined));
    }
    this.dry = 0;
  }

  /** Is there water at this place, new or old? */
  wetAt(x, y, z) {
    const i = this.index(x, y, z), c = i < 0 ? 0 : this.cells[i];
    if (c === OURS || c === NATURAL) return true;
    return c !== TAKEN && y <= this.map.water(x, z) && y > this.map.ground(x, z);
  }
  /**
   * Job: the front of a wave moves on by one row. It fills everything open that is connected with the water behind it.
   * @param {number[][]} lanes places [x, z] of the row, side by side
   * @param {number} dx @param {number} dz direction of the wave
   * @param {(u: number) => number} level height of the water by lane number
   * @param {(b: any) => boolean} gives does a block that is in the way give in?
   * @param {number} sea height of the sea: above it the wave is as high as it wants, on land it has to come from behind
   */
  *front(lanes, dx, dz, level, gives, sea) {
    const { map, y0, cells } = this, W = lanes.length;
    let top = y0;
    for (let u = 0; u < W; u++) top = Math.max(top, level(u));
    const H = Math.min(top - y0 + 1, this.high);
    if (H <= 0) return;
    while (speed.blocks < 80) yield WAIT;
    /** 1 open, 2 water, 3 to be filled, 4 water runs through without filling it */
    const state = new Uint8Array(W * H), queue = [];
    let looked = 0;
    for (let u = 0; u < W; u++) {
      const [x, z] = lanes[u], g = map.ground(x, z), high = map.highest(x, z), max = Math.min(level(u), y0 + H - 1), open = map.water(x, z) === sea;
      if (g === -999) continue;
      // Under a roof the wave looks at every block.
      for (let y = map.house[map.index(x, z)] ? y0 : Math.max(g + 1, y0); y <= max; y++) {
        const i = this.index(x, y, z), k = (y - y0) * W + u;
        if (i < 0) continue;
        if (this.wetAt(x, y, z)) { state[k] = 2; queue.push(k); continue; }
        if (cells[i] !== TAKEN && y <= high) {
          const b = blockAt(this.dim, x, y, z);
          if (++looked % 24 === 0) { yield; while (speed.blocks < 80) yield WAIT; }
          if (!b) continue;
          const id = b.typeId;
          if (leaky(b)) state[k] = 4;
          else if (isOpen(id) || isWeak(id) || gives(b)) state[k] = 1;
        } else state[k] = 1;
        if (state[k] && ((open && y > sea) || this.wetAt(x - dx, y, z - dz))) queue.push(k);
      }
    }
    // From the water behind into this row, then sideways and down.
    for (let q = 0; q < queue.length; q++) {
      const k = queue[q], u = k % W, j = (k - u) / W;
      if (state[k] === 1) state[k] = 3;
      for (const [i, n] of [[u - 1, j], [u + 1, j], [u, j - 1]]) {
        const m = n * W + i;
        if (i < 0 || i >= W || n < 0 || state[m] !== 1) { if (i >= 0 && i < W && n >= 0 && state[m] === 4) { state[m] = 2; queue.push(m); } continue; }
        state[m] = 3;
        queue.push(m);
      }
    }
    for (let j = 0; j < H; j++) for (let u = 0; u < W; u++) {
      if (state[j * W + u] !== 3) continue;
      let v = u;
      while (v + 1 < W && state[j * W + v + 1] === 3) v++;
      const [ax, az] = lanes[u], [bx, bz] = lanes[v], y = y0 + j, a = { x: Math.min(ax, bx), y, z: Math.min(az, bz) }, b = { x: Math.max(ax, bx), y, z: Math.max(az, bz) };
      this.d.touch(a.x, y - 1, a.z, b.x, y - 1, b.z);
      while (fill(this.dim, a, b, WATER, this.d.touch, allowed()) < 0) yield WAIT;
      for (let w = u; w <= v; w++) {
        const [x, z] = lanes[w], i = this.index(x, y, z);
        if (cells[i] === TAKEN) { cells[i] = NATURAL; this.dry--; } else this.mark(i, y);
      }
      u = v;
    }
    this.level = Math.max(this.level, top);
  }

  /** Job: drains from the top to the bottom. "pause" is the time between two layers in ticks. */
  *drain(pause, onLayer = undefined) {
    this.draining = true;
    const top = this.y0 + this.high - 1;
    for (let y = top; y >= this.y0; y--) {
      if (!this.sizes[y - this.y0] && !(yield* this.sweep(y))) continue;
      yield* this.empty(y);
      onLayer?.(y);
      yield Math.max(4, Math.round(pause));
    }
    // Whatever has filled itself up again goes as well.
    for (let round = 0; round < 5; round++) {
      yield 30;
      let found = 0;
      for (let y = top; y >= this.y0; y--) if (yield* this.sweep(y)) { found++; yield* this.empty(y, false); }
      if (!found) break;
    }
    for (let y = this.y0; y <= top; y++) safe(() => world.setDynamicProperty(WET + (y + 64), undefined));
    this.level = -999;
  }
  *empty(y, look = true) {
    if (look) yield* this.sweep(y);
    const rows = this.rows(y), j = y - this.y0;
    yield* flow(this.dim, y, rows);
    for (let i = j * this.wx * this.wz; i < (j + 1) * this.wx * this.wz; i++) if (this.cells[i] === OURS) this.cells[i] = LOOKED;
    this.count -= this.sizes[j];
    this.sizes[j] = 0;
  }

  /** Writes a layer down with the world. */
  save(y) {
    const wet = this.rows(y), dry = this.rows(y, TAKEN);
    if (wet.length) safe(() => world.setDynamicProperty(WET + (y + 64), pack(wet)));
    if (dry.length) safe(() => world.setDynamicProperty(DRY + (y + 64), pack(dry)));
  }
}

// ---------------------------------------------------------------- whole rows
/** Job: removes the water of a layer (or brings it back), one whole x after the other, so that it cannot fill itself up again. */
function* flow(dim, y, rows, back = false) {
  for (const [x, l] of rows) {
    let n = 0;
    for (const r of l) n += r[1];
    while (!take(n)) yield WAIT;
    let done = 0;
    for (const [z, m] of l) done += turn(dim, x, y, z, m, back);
    refund(Math.max(0, n - done));
    yield;
  }
}
function turn(dim, x, y, z, n, back) {
  const a = { x, y, z }, b = { x, y, z: z + n - 1 };
  const filter = { includeTypes: back ? [AIR, "minecraft:flowing_water"] : WATERS };
  const done = safe(() => dim.fillBlocks(new BlockVolume(a, b), back ? WATER : AIR, { blockFilter: filter, ignoreChunkBoundErrors: true }).getCapacity(), 0);
  if (done) noteBox(a, b);
  return done;
}

/** Rows as text: "x,z,length;..." in base 36. */
const pack = (rows) => rows.flatMap(([x, l]) => l.map(([z, n]) => `${x.toString(36)},${z.toString(36)},${n.toString(36)}`)).join(";").slice(0, 32000);
const unpack = (text) => {
  const by = new Map();
  for (const r of text.split(";")) { const [x, z, n] = r.split(",").map((v) => parseInt(v, 36)); if (n > 0) { const l = by.get(x); if (l) l.push([z, n]); else by.set(x, [[z, n]]); } }
  return [...by.entries()].sort((a, b) => a[0] - b[0]);
};

/** The world was closed in the middle of a flood: takes the water back as soon as the place is loaded again. */
export function repairWater() {
  const ids = world.getDynamicPropertyIds().filter((id) => id.startsWith(WET) || id.startsWith(DRY));
  if (!ids.length) return;
  const at = (id) => Number(id.slice(8)) - 64;
  ids.sort((a, b) => (a.startsWith(WET) ? 0 : 1) - (b.startsWith(WET) ? 0 : 1) || (a.startsWith(WET) ? at(b) - at(a) : at(a) - at(b)));
  job((function* () {
    const dim = world.getDimension("overworld");
    yield 40;
    for (const round of [0, 1]) {
      for (const id of ids) {
        const y = at(id), rows = unpack(String(world.getDynamicProperty(id) ?? ""));
        if (!rows.length || (round && id.startsWith(DRY))) continue;
        const [first, last] = [rows[0], rows[rows.length - 1]];
        while (!blockAt(dim, first[0], y, first[1][0][0]) || !blockAt(dim, last[0], y, last[1][0][0])) yield 100;
        yield* flow(dim, y, rows, id.startsWith(DRY));
        yield 6;
      }
      yield 40;
    }
    for (const id of ids) world.setDynamicProperty(id, undefined);
  })(), "repair");
}
export const openRepairs = () => world.getDynamicPropertyIds().filter((id) => id.startsWith(WET) || id.startsWith(DRY)).length;

// ---------------------------------------------------------------- what it leaves behind
/** Job: leaves mud behind, in rows as given by Water.rows(). "sea" also leaves wet sand and seaweed. */
export function* leaveMud(d, rows, sea = false) {
  const seed = Math.floor(rnd(1e5));
  let n = 0;
  for (const [x, l] of rows) for (const [from, length] of l) for (let z = from; z < from + length; z++) {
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
/** A random column of such rows. */
export function anyOf(rows) {
  const [x, l] = pick(rows), [z, n] = pick(l);
  return { x, z: z + irnd(0, n - 1) };
}
/** Foam and drops where water breaks something or runs fast. */
export function splash(dim, p, size = 1) { spark(dim, "rdp:foam", p, { size, power: 0.6 }); }
