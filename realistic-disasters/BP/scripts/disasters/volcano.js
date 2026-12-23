// VOLCANO: small quakes, steam and dying grass; a cone grows ring by ring; then a lava fountain, an ash column with
// lightning inside, lava bombs, streams that follow the slope and, if it is strong, a burning cloud. Ash falls for minutes.
import { EntityDamageCause } from "@minecraft/server";
import { D } from "../config.js";
import { Disaster } from "../core/disaster.js";
import { AIR, NEVER, allowed, blockAt, classOf, fill, isGround, isLava, isLeaves, isLog, isRock, isWater, isWeak, put, topOf } from "../core/blocks.js";
import { bolt } from "../core/bolts.js";
import { steer } from "../core/cleanup.js";
import { FLAME, ignite } from "../core/flames.js";
import { inhale } from "../core/fumes.js";
import { boom, sound, spark } from "../core/fx.js";
import { HeightMap } from "../core/ground.js";
import { WAIT, job } from "../core/jobs.js";
import { ASH, pile } from "../core/layers.js";
import { coverOf, hurt, living, movable, push } from "../core/people.js";
import { flash, jolt, wantFog, wantLoop, wantShake } from "../core/senses.js";
import { hasTime, speed } from "../core/speed.js";
import { dig, shockWave, tear } from "../core/wreck.js";
import { TAU, angle, chance, clamp, dist, flat, irnd, key, key2, lerp, noise, pick, ringOf, rnd, safe, shuffle, smooth, toward } from "../core/util.js";

const CRUST = "rdp:lava_crust", LAVA = "minecraft:lava", TUFF = "minecraft:tuff", BASALT = "minecraft:basalt", SMOOTH = "minecraft:smooth_basalt", BLACK = "minecraft:blackstone", MAGMA = "minecraft:magma", OBSIDIAN = "minecraft:obsidian";
const ORES = ["minecraft:iron_ore", "minecraft:gold_ore", "minecraft:copper_ore", "minecraft:gold_ore", "minecraft:lapis_ore", "minecraft:diamond_ore", "minecraft:emerald_ore", "minecraft:raw_gold_block"];
const AROUND = [[1, 0], [1, 1], [0, 1], [-1, 1], [-1, 0], [-1, -1], [0, -1], [1, -1]];
const TURF = /^minecraft:(grass_block|podzol|mycelium|moss_block|dirt_with_roots|farmland|grass_path|dirt_path)$/;
const FALL = 0.034; // gravity of a lava bomb per tick

/** @typedef {{x: number, z: number, y: number, dx: number, dz: number, n: number, most: number, next: number, seen: Set<number>, done: boolean, flat: number}} Stream */

export class Volcano extends Disaster {
  get span() { return [this.at.y - 14, this.at.y + this.cfg.cone[this.i] + 8]; }
  static whyNot(dim, at, power) { return at.y + D.volcano.cone[power - 1] > 285 ? { translate: "rdp.no.high" } : undefined; }

  *main() {
    const { cfg, i, at, power } = this;
    this.seed = irnd(1, 1e6);
    /** Radius of the crater at the rim, height of the rim, radius of the mountain at its foot. */
    this.pit = 2 + power;
    this.high = Math.min(cfg.cone[i], Math.floor((this.radius - 5 - this.pit) / 1.1));
    this.foot = Math.min(this.radius - 2, Math.round(this.high * 1.1) + this.pit + 3);
    this.map = new HeightMap(this.dim, at.x, at.z, this.foot + 4);
    this.job(this.map.measure(), 3);
    /** Shaking, thickness of the falling ash and size of the ash column, 0 to 1. */
    this.rumble = 0;
    this.ash = 0;
    this.smoke = 0;
    this.mouth = { x: at.x + 0.5, y: at.y + 1, z: at.z + 0.5 };
    /** @type {{e: any, p: any, v: any, size: number}[]} */
    this.bombs = [];
    /** @type {Stream[]} */
    this.streams = [];
    /** Glowing blocks that cool down in the end: x, y, z. @type {number[][]} */
    this.hot = [];
    /** How near the glowing lava is to each player, 0 to 1. @type {Map<string, number>} */
    this.heat = new Map();
    /** Part of the growing time that is over; the mountain never grows faster. */
    this.grown = 0;
    this.tall = false;

    yield* this.signs((k) => {
      this.rumble = 0.06 + k * 0.3;
      this.omens(k);
      if (this.map.ready && this.bulged === undefined && k > 0.45) this.bulge(1);
      if (this.bulged === 1 && k > 0.75) this.bulge(2);
      this.lift();
    }, 3);

    // The mountain grows.
    this.job(this.grow());
    boom(this.dim, at, { near: "rdp.volcano.rumble", reach: 260, delay: 0.1 });
    yield* this.phase("build", cfg.build, (k, n) => { this.grown = k; this.growing(0.3 + k * 0.5, n); });
    this.grown = 9;
    for (let n = 0; this.breaking && !this.tall && n < 2400; n++) { this.growing(0.8, n); yield; }
    this.lift();

    // It breaks out.
    this.part = "peak";
    this.line();
    this.outbreak();
    const clouds = power >= cfg.cloudFrom ? (power === 5 ? [0.22, 0.66] : [0.4]) : [];
    let shaken = false;
    yield* this.phase("peak", cfg.peak[i], (k) => {
      this.rumble = 0.6 + 0.4 * noise(this.t / 25, 1, this.seed);
      this.ash = smooth(0, 0.22, k);
      this.smoke = smooth(0, 0.08, k);
      this.erupt(1);
      this.ashfall();
      if (clouds.length && k > clouds[0]) { clouds.shift(); this.surge(); }
      if (!shaken && k > 0.45) { shaken = true; this.chain("earthquake", at, clamp(power - 2, 1, 2), { warn: "none" }); }
    });
    yield* this.phase("fade", cfg.fade, (k) => {
      this.rumble = 0.5 * (1 - k);
      this.smoke = 1 - k * 0.55;
      this.erupt(0.4 * (1 - k) ** 2);
      this.ashfall();
    });

    // Ash falls on for minutes, the lava cools, the crater smokes.
    this.job(this.cool(cfg.after * 0.55));
    yield* this.phase("after", cfg.after, (k) => {
      this.ash = clamp(1 - k / 0.62);
      this.smoke = 0.45 * clamp(1 - k / 0.5);
      this.rumble = 0.12 * clamp(1 - k * 3);
      this.erupt(0);
      this.ashfall();
    });
  }
  finish(stopped) { if (stopped && (this.hot?.length || this.lake)) job(this.cool(0), "repair"); }

  // ------------------------------------------------------------ signs
  /** Steam from cracks, dying grass, small quakes. */
  omens(k) {
    const { at, dim } = this;
    if (this.t % 110 === 30) this.quake(0.35 + k * 0.6);
    if (this.t % 3) return;
    const a = rnd(TAU), r = this.foot * (0.15 + 0.75 * k) * Math.sqrt(rnd()), x = Math.floor(at.x + Math.cos(a) * r), z = Math.floor(at.z + Math.sin(a) * r), y = this.groundY(x, z);
    if (y === undefined) return;
    const b = blockAt(dim, x, y, z), up = blockAt(dim, x, y + 1, z);
    if (this.t % 9 === 0) {
      spark(dim, "rdp:steam", { x: x + 0.5, y: y + 1, z: z + 0.5 }, { size: 0.6 + k * 1.1 });
      if (chance(0.5)) sound(dim, "random.fizz", { x, y, z }, 0.5, rnd(0.4, 0.7));
    }
    if (!this.breaking || !b || !up) return;
    if (isWeak(up.typeId)) put(dim, x, y + 1, z, chance(0.4) ? "minecraft:deadbush" : AIR, this.touch, up);
    if (TURF.test(b.typeId)) put(dim, x, y, z, chance(0.3) ? "rdp:cracked_ground" : chance(0.5) ? "minecraft:coarse_dirt" : "minecraft:dirt", this.touch, b);
  }
  quake(k) {
    boom(this.dim, this.at, { near: "rdp.volcano.rumble", reach: 220, delay: 0.1, volume: 0.5 + k * 0.4, pitch: rnd(0.9, 1.1) });
    for (const p of this.crowd) jolt(p, k * (0.6 + this.power * 0.12) * clamp(1.2 - flat(p.location, this.at) / (this.radius + 40)), 1.2);
  }
  /** The ground in the middle is pushed up by one block. */
  bulge(step) {
    this.bulged = step;
    if (!this.breaking) return;
    this.lay();
    this.job((function* (d) {
      const { at, map, dim } = d, r = d.foot * (step === 1 ? 0.42 : 0.26);
      let n = 0;
      for (let ring = 0; ring <= r; ring++) for (const [i, k] of ringOf(ring)) {
        const x = at.x + i, z = at.z + k, c = map.index(x, z), y = c < 0 ? -999 : d.tops[c];
        if (y === -999 || Math.hypot(i, k) > r * (0.9 + 0.2 * noise(x / 3, z / 3, d.seed))) continue;
        if (++n % 8 === 0) yield;
        const b = blockAt(dim, x, y, z), up = blockAt(dim, x, y + 1, z);
        if (!b || !up || !isGround(b.typeId) || !(up.typeId === AIR || isWeak(up.typeId))) continue;
        while (speed.blocks < 2) { yield WAIT; if (!d.breaking) return; }
        if (put(dim, x, y + 1, z, TURF.test(b.typeId) ? (chance(0.5) ? "rdp:cracked_ground" : "minecraft:coarse_dirt") : b.permutation, d.touch, up)) d.tops[c] = y + 1;
      }
    })(this));
  }

  // ------------------------------------------------------------ the mountain
  /** Tables with the height of every column now, and with the natural ground under houses. */
  lay() {
    if (this.tops) return;
    this.tops = this.map.y.slice();
    this.low = this.map.y.slice();
    this.clean = new Uint8Array(this.tops.length);
    /** For every column how far the foot reaches in its direction, and the shape of the ribs; worked out once. */
    this.reach = new Float32Array(this.tops.length);
    this.ribs = new Float32Array(this.tops.length);
  }
  /** Surface in a column when the mountain has grown to the part "k" of its size, or -999 outside of it. "i" and "j" count from the middle. */
  surface(i, j, k) {
    const { seed, at } = this, d = Math.hypot(i, j) || 0.01, c = this.map.index(at.x + i, at.z + j);
    if (!this.reach[c]) {
      const cx = i / d, cz = j / d;
      this.reach[c] = this.foot * (0.9 + 0.12 * noise(cx * 2.2 + 20, cz * 2.2 + 20, seed));
      this.ribs[c] = (noise(cx * 6 + 50, cz * 6 + 50, seed + 1) - 0.5) * 3.4;
    }
    const foot = this.reach[c] * k ** 0.75, u = d / foot;
    if (u >= 1) return -999;
    const high = this.high * k, pit = Math.min(foot * 0.5, this.pit * (0.4 + 0.6 * k)), w = pit / foot;
    let h;
    if (d < pit) h = high - (1 - (d / pit) ** 2) * (1 + pit * 0.75);
    // Ribs of old lava run down its sides.
    else h = high * ((1 - u) / (1 - w)) ** 1.25 + this.ribs[c] * Math.sin((Math.PI * (u - w)) / (1 - w)) * clamp(high / 9);
    return Math.round(lerp(at.y, this.low[c], smooth(0.3, 1, u)) + h);
  }
  rock(x, z, i, j) {
    const { seed } = this, d = Math.hypot(i, j) || 0.01, u = d / this.foot, w = noise(x / 3, z / 3, seed + 5);
    if (u < 0.75 && Math.abs(noise(x / 4.5, z / 4.5, seed + 6) - 0.5) < 0.013 * (1.6 - u)) return MAGMA;
    if (noise((i / d) * 7 + 9, (j / d) * 7 + 9, seed + 4) > 0.6) return w < 0.55 ? BASALT : BLACK;
    return w > 0.72 ? SMOOTH : w < 0.2 ? BLACK : TUFF;
  }
  /** Job: lets it grow in steps of three to four blocks, every step ring by ring from the middle. */
  *grow() {
    try {
      while (!this.map.ready) yield 1;
      this.lay();
      const { at, map } = this, steps = Math.max(5, Math.round(this.high / 3.2));
      let n = 0;
      for (let s = 1; s <= steps; s++) {
        const k = s / steps, edge = Math.ceil(this.foot * k ** 0.75 * 1.03);
        for (let ring = 0; ring <= edge; ring++) {
          for (const [i, j] of ringOf(ring)) {
            const x = at.x + i, z = at.z + j, c = map.index(x, z);
            if (c < 0 || this.tops[c] === -999 || !this.inside(x, z)) continue;
            if (++n >= 12) { n = 0; yield; }
            const goal = this.surface(i, j, k), rise = goal - this.tops[c];
            // Thin layers wait for the last step.
            if (goal === -999 || rise < 1 || (rise < 3 && s < steps)) continue;
            while (!this.raise(x, z, c, goal, i, j)) { yield WAIT; if (!this.breaking) return; }
            n += 3;
          }
          if (!this.breaking) return;
          // Not faster than the minute allows.
          while ((s - 1 + ring / edge) / steps > this.grown) yield 1;
        }
        this.mouth.y = this.tops[map.index(at.x, at.z)] + 1;
        this.size = k;
      }
    } finally { this.tall = true; }
  }
  /** Lifts one column to a height. What stood there is buried. Returns false without budget. */
  raise(x, z, c, goal, i, j) {
    const { dim } = this;
    if (speed.blocks < goal - this.tops[c] + 2) return false;
    if (!this.clean[c]) {
      const top = topOf(dim, x, z);
      if (!top) return true;
      let low = this.tops[c];
      // Below a house: the natural ground.
      for (let n = 0; n < 24; n++) { const b = blockAt(dim, x, low - n, z); if (!b) break; if (isGround(b.typeId) || isRock(b.typeId) || b.typeId.startsWith("rdp:")) { low -= n; break; } }
      if (top.y > low) {
        if (isLeaves(top.typeId) && chance(0.05)) spark(dim, "rdp:smoke", { x: x + 0.5, y: top.y, z: z + 0.5 }, { size: 1.6 });
        if (!dig(this, x, z, low + 1, top.y)) return false;
      }
      this.clean[c] = 1;
      this.low[c] = Math.min(this.low[c], low);
      this.tops[c] = low;
      if (speed.blocks < goal - low) return false;
    }
    if (fill(dim, { x, y: this.tops[c] + 1, z }, { x, y: goal, z }, this.rock(x, z, i, j), this.touch, allowed()) < 0) return false;
    this.tops[c] = goal;
    this.broken++;
    return true;
  }
  /** Whoever stands on the growing mountain is carried up and rolls down its side. */
  lift() {
    if (!this.tops || this.t % 2) return;
    const { at, map } = this;
    for (const e of movable(this.dim, { x: at.x, y: at.y + this.high / 2, z: at.z }, this.foot + this.high / 2 + 4)) {
      const l = e.location, c = map.index(Math.floor(l.x), Math.floor(l.z)), y = c < 0 ? -999 : this.tops[c];
      if (y === -999 || l.y >= y + 0.9 || l.y < this.low[c] - 0.6) continue;
      safe(() => e.teleport({ x: l.x, y: y + 1, z: l.z }, { keepVelocity: true }));
      const a = toward(at, l);
      push(e, a.x * 0.3, 0.12, a.z * 0.3);
    }
  }
  growing(k, n) {
    this.rumble = k * (0.7 + 0.3 * noise(this.t / 20, 2, this.seed));
    this.smoke = 0;
    this.lift();
    if (n % 130 === 60) this.quake(0.7);
    if (n % 6 === 0) {
      const a = rnd(TAU), r = this.foot * (this.size ?? 0.1) ** 0.75, x = this.at.x + Math.cos(a) * r, z = this.at.z + Math.sin(a) * r, y = this.groundY(x, z);
      if (y !== undefined) spark(this.dim, "rdp:puff", { x, y: y + 1, z }, { r: 0.45, g: 0.43, b: 0.42, size: 1.6 + this.power * 0.3 });
    }
    if (n % 8 === 0) spark(this.dim, chance(0.5) ? "rdp:steam" : "rdp:smoke", { x: this.mouth.x + rnd(-2, 2), y: this.mouth.y + 1, z: this.mouth.z + rnd(-2, 2) }, { size: 1.5 + this.power * 0.4 });
    if (n % 4 === 0 && (this.size ?? 0) > 0.35) spark(this.dim, "rdp:lava_drops", this.mouth, { size: 0.8, power: 0.35 });
  }

  // ------------------------------------------------------------ the eruption
  outbreak() {
    const { at, power, dim, cfg, i } = this;
    if (!this.breaking && !this.tops) this.mouth.y = (this.groundY(at.x, at.z) ?? at.y) + 1;
    boom(dim, this.mouth, { near: "rdp.volcano.boom", far: "rdp.volcano.boom_far", reach: 320, delay: 0.12 });
    for (const p of this.crowd) {
      const d = dist(p.location, this.mouth);
      jolt(p, (1.2 + power * 0.25) * clamp(1.15 - d / 150), 1.8);
      if (coverOf(p) < 2) flash(p, [1, 0.62, 0.25], 0, 0.05, clamp(1.4 - d / 90, 0.3, 1.2));
    }
    spark(dim, "rdp:shock", this.mouth, { size: 14 + power * 5 });
    this.column = this.spawn("rdp:ash_column", this.mouth);
    if (this.column) safe(() => this.column.setProperty("rdp:power", power));
    if (!this.breaking || !this.tops) return;
    this.job(this.fillPit());
    const first = rnd(TAU);
    for (let n = 0; n < cfg.streams[i]; n++) this.later(20 + n * 70, () => this.startStream(first + (n * TAU) / cfg.streams[i] + rnd(-0.4, 0.4)));
  }
  /** Job: the lava lake in the crater. Its rim is higher on all sides. */
  *fillPit() {
    const { at, map, dim } = this;
    let rim = 999;
    for (let a = 0; a < TAU; a += 0.15) rim = Math.min(rim, this.tops[map.index(Math.round(at.x + Math.cos(a) * this.pit), Math.round(at.z + Math.sin(a) * this.pit))] ?? 999);
    const level = Math.min(rim - 2, this.mouth.y + 1 + Math.floor(this.power / 2));
    this.lake = level;
    for (let ring = 0; ring < this.pit; ring++) for (const [i, k] of ringOf(ring)) {
      const x = at.x + i, z = at.z + k, y = this.tops[map.index(x, z)];
      if (Math.hypot(i, k) >= this.pit - 0.4 || y >= level) continue;
      while (fill(dim, { x, y: y + 1, z }, { x, y: level, z }, LAVA, this.touch, allowed()) < 0) yield WAIT;
      for (let j = y + 1; j <= level; j++) this.hot.push([x, j, z]);
      yield;
    }
    this.mouth.y = level + 1;
  }

  erupt(k) {
    const { mouth, dim, power, cfg, i } = this;
    if (this.column) {
      steer(this.column, mouth, 6);
      if (this.t % 3 === 0) safe(() => this.column.setProperty("rdp:rise", clamp(this.smoke)));
      if (this.smoke < 0.03 && this.part === "after") { this.drop(this.column); this.column = undefined; }
    }
    if (k > 0.05) {
      if (this.t % 2 === 0) spark(dim, "rdp:lava_drops", { x: mouth.x + rnd(-1, 1), y: mouth.y, z: mouth.z + rnd(-1, 1) }, { size: 1 + power * 0.22, power: 0.5 + 0.5 * k });
      if (chance((cfg.bombs[i] / 20) * k)) this.launch();
      // Lightning in the ash.
      if (this.t % 10 === 0 && chance(0.16 + power * 0.03)) bolt(this, { x: mouth.x + rnd(-7, 7), y: mouth.y + rnd(10, 26), z: mouth.z + rnd(-7, 7) }, { tall: rnd(0.35, 0.9), sparks: 0, volume: 0.8 });
      if (this.t >= (this.nextBlast ?? 0)) {
        if (this.nextBlast) {
          boom(dim, mouth, { near: "rdp.volcano.boom", far: "rdp.volcano.boom_far", reach: 260, delay: 0.12, volume: 0.8, pitch: rnd(0.95, 1.2) });
          for (const p of this.crowd) jolt(p, (0.6 + power * 0.15) * clamp(1.1 - dist(p.location, mouth) / 110), 0.9);
          for (let n = 0; n < 1 + power / 2; n++) this.launch();
        }
        this.nextBlast = this.t + irnd(120, 220);
      }
    } else if (this.t % 10 === 0 && this.tops) spark(dim, "rdp:smoke", { x: mouth.x + rnd(-2, 2), y: mouth.y + 1, z: mouth.z + rnd(-2, 2) }, { size: 1.8 + power * 0.4 });
    this.moveBombs();
    this.flow();
    this.blaze();
    if (this.t % 10 === 0) this.harm();
  }

  // ------------------------------------------------------------ lava bombs
  /** Throws a glowing rock in an arc. Many come down near people, none right on top of them by plan. */
  launch() {
    if (this.bombs.length >= Math.ceil(9 * speed.quality)) return;
    const { mouth, at } = this, near = this.crowd.filter((p) => flat(p.location, at) < this.radius);
    let x, z;
    const p = near.length && chance(0.3) ? pick(near) : undefined, a = rnd(TAU);
    if (p) { const r = rnd(2.5, 12); x = p.location.x + Math.cos(a) * r; z = p.location.z + Math.sin(a) * r; } else {
      const r = Math.sqrt(rnd((this.pit + 5) ** 2, (this.radius - 3) ** 2));
      x = at.x + Math.cos(a) * r;
      z = at.z + Math.sin(a) * r;
    }
    if (!this.inside(x, z, 2) || Math.hypot(x - at.x, z - at.z) < this.pit + 3) return;
    const y = this.groundY(x, z);
    if (y === undefined) return;
    const from = { x: mouth.x, y: mouth.y + 1, z: mouth.z }, T = rnd(62, 96), size = rnd(0.6, 0.9 + this.power * 0.22), e = this.spawn("rdp:lava_bomb", from);
    if (!e) return;
    safe(() => e.setProperty("rdp:size", size));
    this.bombs.push({ e, p: from, v: { x: (x - from.x) / T, y: (y + 1 - from.y) / T + (FALL * T) / 2, z: (z - from.z) / T }, size });
  }
  moveBombs() {
    let burst = false;
    for (let n = this.bombs.length - 1; n >= 0; n--) {
      const b = this.bombs[n], { p, v } = b;
      p.x += v.x; p.y += v.y; p.z += v.z;
      v.y -= FALL;
      steer(b.e, p, 7);
      if ((this.t + n) % 3 === 0) spark(this.dim, "rdp:meteor_trail", p, { size: 0.35 + b.size * 0.2 });
      if (v.y > 0 || burst) continue;
      const x = Math.floor(p.x), z = Math.floor(p.z), top = v.y < -0.2 && (this.t + n) % 2 === 0 ? topOf(this.dim, x, z) : undefined;
      if (!(top && p.y <= top.y + 1.4) && p.y > this.at.y - 40) continue;
      this.drop(b.e);
      this.bombs.splice(n, 1);
      burst = true; // one per tick, the next one a moment later
      this.burst({ x: p.x, y: Math.max(p.y, (top?.y ?? p.y) + 1), z: p.z }, b.size);
    }
  }
  burst(p, size) {
    const { dim, power } = this, r = 2.6 + size;
    spark(dim, "rdp:flash", p, { size: 1.6 + size });
    spark(dim, "rdp:lava_drops", p, { size: 0.8 + size * 0.3, power: 0.4 });
    spark(dim, "rdp:smoke", p, { size: 1 + size * 0.6 });
    boom(dim, p, { near: "rdp.volcano.bomb", reach: 90, delay: 0.1, volume: 0.6 + size * 0.15, pitch: rnd(0.85, 1.15) });
    for (const e of living(dim, p, r + 1)) {
      const d = dist(e.location, p);
      if (coverOf(e) >= 2 && d > 1.6) continue;
      hurt(e, Math.round((5 + power) * clamp(1.15 - d / r)), EntityDamageCause.entityExplosion);
      if (d < r * 0.7) safe(() => e.setOnFire(4, true));
    }
    shockWave(this, p, r + 1.5, 0.35, 0.3, movable(dim, p, r + 1.5).filter((e) => coverOf(e) < 2));
    if (this.breaking) this.job(this.dent(Math.floor(p.x), Math.floor(p.z)), 3);
  }
  /** Job: a dent with the glowing rock in it, burnt earth and fire around. */
  *dent(x, z) {
    const { dim, power } = this, near = [[0, 0], ...AROUND];
    for (const [i, k] of near) if (chance(0.75)) { tear(this, x + i, z + k, power, { x: i * 0.3, y: 0.35, z: k * 0.3 }, { depth: 2, share: 0.15 }); yield; }
    const y = this.groundY(x, z);
    if (y === undefined) return;
    for (const [i, k] of near) {
      const b = blockAt(dim, x + i, y, z + k);
      if (!b || !(isGround(b.typeId) || isRock(b.typeId))) continue;
      const mid = !i && !k;
      if (mid || chance(0.45)) this.glow(x + i, y, z + k, mid ? MAGMA : TURF.test(b.typeId) ? "rdp:scorched_earth" : chance(0.5) ? BLACK : BASALT, b);
    }
    yield;
    for (let n = 0; n < 2; n++) this.singe(x + irnd(-3, 3), z + irnd(-3, 3), 0.8);
  }
  /** Changes a surface block, but never on top of a lava stream. */
  glow(x, y, z, what, b) { if (b.typeId !== CRUST) put(this.dim, x, y, z, what, this.touch, b); }
  /** Heat: leaves and plants burn, logs char, grass is scorched. */
  singe(x, z, fire = 0.3) {
    if (!this.inside(x, z)) return;
    const { dim } = this, top = topOf(dim, x, z);
    if (!top) return;
    const id = top.typeId;
    if (isLeaves(id) || isWeak(id)) { if (!/^rdp:/.test(id)) put(dim, x, top.y, z, chance(fire) ? FLAME : AIR, this.touch, top); return; }
    if (isLog(id)) { if (id !== "rdp:charred_log") put(dim, x, top.y, z, "rdp:charred_log", this.touch, top); return; }
    if (!TURF.test(id)) return;
    if (chance(fire * 0.5)) ignite(this, x, top.y + 1, z);
    put(dim, x, top.y, z, "rdp:scorched_earth", this.touch, top);
  }

  // ------------------------------------------------------------ lava streams
  startStream(a) {
    if (!this.breaking) return;
    const v = angle(a), x = Math.round(this.at.x + v.x * (this.pit + 0.6)), z = Math.round(this.at.z + v.z * (this.pit + 0.6)), y = this.groundY(x, z);
    if (y === undefined) return;
    this.streams.push({ x, y, z, dx: v.x, dz: v.z, n: 0, most: this.cfg.streamLength[this.i], next: this.t, seen: new Set([key2(x, z)]), done: false, flat: 0 });
    // The notch in the rim where it runs over.
    this.pave(x, z, y);
    this.pave(Math.round(x - v.x), Math.round(z - v.z), y);
  }
  flow() {
    for (const s of this.streams) if (!s.done && s.next <= this.t && hasTime()) this.creep(s);
    // The surface keeps moving: sparks and heat.
    if (this.hot.length && this.t % 7 === 0 && this.part !== "after") {
      const [x, y, z] = pick(this.hot);
      if (chance(0.5)) spark(this.dim, "rdp:embers", { x: x + 0.5, y: y + 1, z: z + 0.5 }, { dx: rnd(-0.3, 0.3), dz: rnd(-0.3, 0.3) });
      else spark(this.dim, "rdp:smoke", { x: x + 0.5, y: y + 1.2, z: z + 0.5 }, { size: 0.8 });
      this.singe(x + irnd(-2, 2), z + irnd(-2, 2), 0.5);
      if (chance(0.25)) sound(this.dim, "random.fizz", { x, y, z }, 0.5, rnd(0.4, 0.7));
    }
  }
  /** The stream looks for the lowest neighbour and moves on by one block. */
  creep(s) {
    const { at } = this;
    let best, least = 1e9;
    for (const [i, k] of AROUND) {
      const x = s.x + i, z = s.z + k;
      if (s.seen.has(key2(x, z)) || !this.inside(x, z, 1)) continue;
      const y = this.groundY(x, z);
      if (y === undefined || y > s.y) continue; // lava does not climb
      const out = toward(at, { x, z }), l = Math.hypot(i, k), score = (y - s.y) / l - (0.45 * (i * s.dx + k * s.dz)) / l - (0.4 * (i * out.x + k * out.z)) / l + rnd(0.3);
      if (score < least) { least = score; best = { x, y, z, i, k }; }
    }
    s.next = this.t + irnd(11, 17) + Math.min(14, s.flat);
    if (!best || s.n >= s.most) { s.done = true; return; }
    const { x, y, z, i, k } = best, l = Math.hypot(i, k), wet = isWater(blockAt(this.dim, x, y + 1, z)?.typeId ?? "");
    if (wet) {
      // It runs into water: steam, and the lava turns to stone at once.
      const w = this.map.water(x, z);
      if (w !== -999) for (let j = y + 1; j <= w; j++) put(this.dim, x, j, z, chance(0.6) ? OBSIDIAN : BASALT, this.touch);
      spark(this.dim, "rdp:steam", { x: x + 0.5, y: (w === -999 ? y : w) + 1, z: z + 0.5 }, { size: 2.4 });
      sound(this.dim, "random.fizz", { x, y, z }, 1, 0.5);
      s.n += 5;
    } else if (!this.pave(x, z, y)) { s.next = this.t + 1; return; }
    s.flat = y === s.y ? s.flat + 1 : 0;
    s.dx = s.dx * 0.6 + (i / l) * 0.4;
    s.dz = s.dz * 0.6 + (k / l) * 0.4;
    s.seen.add(key2(x, z));
    s.x = x; s.y = y; s.z = z;
    s.n++;
    // Further down it gets broader.
    const wide = clamp(s.n / s.most) * (0.6 + this.power * 0.18) + 0.45;
    for (const side of [1, -1]) for (let w = 1; w <= 2; w++) {
      if (!chance(wide - (w - 1) * 0.8)) break;
      const sx = x + Math.round((-k / l) * side * w), sz = z + Math.round((i / l) * side * w), sy = this.groundY(sx, sz);
      if (sy === undefined || Math.abs(sy - y) > 1 || wet) break;
      this.pave(sx, sz, sy);
      s.seen.add(key2(sx, sz));
    }
    this.singe(x + irnd(-3, 3), z + irnd(-3, 3), 0.7);
  }
  /** Puts glowing lava in place of the surface; what stands there burns. Returns false without budget. */
  pave(x, z, y) {
    const top = topOf(this.dim, x, z), b = blockAt(this.dim, x, y, z);
    if (!top || !b || b.typeId === CRUST) return true;
    if (classOf(b.typeId) === NEVER || !this.inside(x, z)) return true;
    if (top.y > y && !dig(this, x, z, y + 1, top.y)) return false;
    if (!put(this.dim, x, y, z, CRUST, this.touch, b)) return speed.blocks >= 1;
    this.hot.push([x, y, z]);
    return true;
  }

  /** Whoever stands on lava burns; hot ash and lava kill the parasites. */
  harm() {
    const { dim, at } = this;
    for (const e of living(dim, at, this.radius + 6)) {
      const l = e.location, id = blockAt(dim, Math.floor(l.x), Math.floor(l.y - 0.25), Math.floor(l.z))?.typeId;
      if (id === CRUST) { hurt(e, 4, EntityDamageCause.lava); safe(() => e.setOnFire(4, true)); } else if (this.t % 20 === 0 && this.ash > 0.3 && e.typeId.startsWith("rdp:") && coverOf(e) < 2) hurt(e, 3, EntityDamageCause.fire);
    }
  }

  // ------------------------------------------------------------ the burning cloud
  /** Hot gas and ash race down one side: the lowest one, or the one where somebody stands. */
  surge() {
    const { at, power } = this, who = this.crowd.filter((p) => { const d = flat(p.location, at); return d > this.pit && d < this.radius; });
    let a = rnd(TAU), low = 1e9;
    if (who.length && chance(0.6)) { const l = pick(who).location; a = Math.atan2(l.z - at.z, l.x - at.x) + rnd(-0.25, 0.25); } else {
      for (let n = 0; n < 12; n++) { const b = (n * TAU) / 12, y = this.groundY(at.x + Math.cos(b) * this.radius * 0.85, at.z + Math.sin(b) * this.radius * 0.85); if (y !== undefined && y < low) { low = y; a = b; } }
    }
    const v = angle(a);
    /** @type {any} */
    this.cloud = { v, r: this.pit, born: this.t, end: 0, puffs: [] };
    for (let n = 0; n < 6; n++) {
      const e = this.spawn("rdp:fire_cloud", this.mouth);
      if (e) this.cloud.puffs.push({ e, back: n * 4.2, side: n ? rnd(-1, 1) : 0, size: rnd(0.85, 1.15) });
    }
    boom(this.dim, this.mouth, { near: "rdp.volcano.cloud", reach: 240, delay: 0.05, volume: 1, pitch: power === 5 ? 0.92 : 1 });
  }
  /** Width of the burning cloud at a distance from the crater. */
  wide(r) { return 4 + r * 0.26; }
  blaze() {
    const c = this.cloud;
    if (!c) return;
    const { at, dim } = this, { v } = c, far = this.radius - 2, slow = clamp((far - c.r) / 8, 0.15, 1);
    c.r = Math.min(far, c.r + 0.68 * slow);
    if (c.r >= far - 0.5 && !c.end) c.end = this.t;
    const out = c.end ? clamp((this.t - c.end) / 70) : 0;
    for (const p of c.puffs) {
      const r = Math.max(this.pit * 0.5, c.r - p.back * (1 + out)), w = this.wide(r), x = at.x + 0.5 + v.x * r - v.z * p.side * w * 0.3, z = at.z + 0.5 + v.z * r + v.x * p.side * w * 0.3;
      if (this.t % 2 === 0 || p.y === undefined) p.y = lerp(p.y ?? this.mouth.y, this.groundY(x, z) ?? this.mouth.y, p.y === undefined ? 1 : 0.4);
      steer(p.e, { x, y: p.y + 0.5 + out * 2, z }, 9);
      if (this.t % 2 === 0) { safe(() => p.e.setProperty("rdp:size", clamp((w / 7) * p.size * (1 + out * 0.4), 0.3, 3))); safe(() => p.e.setProperty("rdp:fade", out)); }
    }
    // Everything in its way burns.
    if (this.breaking && !out) for (let n = 0; n < 7 && hasTime(); n++) {
      const r = c.r + rnd(-5, 1), s = rnd(-0.5, 0.5) * this.wide(r), x = Math.floor(at.x + 0.5 + v.x * r - v.z * s), z = Math.floor(at.z + 0.5 + v.z * r + v.x * s);
      if (r < this.pit + 3) continue;
      if (chance(0.35)) tear(this, x, z, this.power - 1, { x: v.x * 0.6, y: 0.3, z: v.z * 0.6 }, { depth: 3, share: 0.12 });
      this.singe(x, z, 0.35);
    }
    if (this.t % 10 === 0) for (const e of living(dim, at, this.radius + 4)) {
      const l = e.location, x = l.x - at.x - 0.5, z = l.z - at.z - 0.5, along = x * v.x + z * v.z, side = Math.abs(z * v.x - x * v.z);
      if (along < this.pit || along > c.r + 1.5 || side > this.wide(along) * 0.55 + 0.5 || out > 0.8) continue;
      const k = [1, 1, 0.15, 0][coverOf(e)];
      if (!k) continue;
      hurt(e, Math.max(1, Math.round((this.cfg.cloudDamage / 2) * k)), EntityDamageCause.fire);
      if (k === 1) { safe(() => e.setOnFire(5, true)); push(e, v.x * 0.5, 0.15, v.z * 0.5); }
    }
    if (!c.end || this.t - c.end < 75) return;
    for (const p of c.puffs) this.drop(p.e);
    this.cloud = undefined;
  }

  // ------------------------------------------------------------ ash
  /** Ash falls on everything and piles up; whoever breathes it coughs. */
  ashfall() {
    const k = this.ash;
    if (k < 0.03) return;
    const { at, cfg, i, power, dim } = this;
    if (this.t % 4 === 2) for (const p of this.crowd.slice(0, 3)) if (coverOf(p) < 2) spark(dim, "rdp:ash", { x: p.location.x, y: p.location.y + 5, z: p.location.z }, { k });
    if (this.t % 10 === 5) for (const p of this.crowd) inhale(p, coverOf(p) >= 2 ? 0 : k * clamp(1.3 - flat(p.location, at) / (this.radius + 20)) * (0.5 + power * 0.1), "rdp.ash.cough");
    if (!this.breaking) return;
    for (let n = Math.ceil((4 + power) * k); n > 0 && hasTime(); n--) {
      const a = rnd(TAU), u = Math.sqrt(rnd()), r = this.radius * u;
      if (r < this.pit + 1) continue;
      pile(this, Math.floor(at.x + Math.cos(a) * r), Math.floor(at.z + Math.sin(a) * r), ASH, 1 + Math.round((cfg.ash[i] - 1) * (1 - 0.45 * u)));
    }
  }

  // ------------------------------------------------------------ it cools
  /** Job: lava turns to basalt and obsidian within some seconds. In the crater ore comes to light. */
  *cool(seconds) {
    const { dim, at } = this, list = shuffle(this.hot), wait = seconds ? (seconds * 20) / Math.max(1, list.length) : 0;
    let owed = 0;
    const lake = this.lake, inPit = (x, z) => Math.hypot(x - at.x, z - at.z) < this.pit;
    if (lake !== undefined) list.sort((p, q) => (inPit(p[0], p[2]) ? 1 : 0) - (inPit(q[0], q[2]) ? 1 : 0) || p[1] - q[1]);
    const done = new Set();
    for (const [x, y, z] of list) {
      if (done.has(key(x, y, z))) continue;
      done.add(key(x, y, z));
      const b = blockAt(dim, x, y, z);
      if (!b || (b.typeId !== CRUST && !isLava(b.typeId))) continue;
      const pit = isLava(b.typeId), surface = pit && y === lake;
      const what = pit && surface && chance(0.05 + this.power * 0.02) ? pick(ORES) : chance(pit ? 0.45 : 0.14) ? OBSIDIAN : chance(0.09) ? MAGMA : chance(0.6) ? SMOOTH : chance(0.6) ? BASALT : BLACK;
      while (speed.blocks < 1) yield WAIT;
      put(dim, x, y, z, what, this.touch, b);
      if (chance(0.12)) { sound(dim, "random.fizz", { x, y, z }, 0.5, rnd(0.5, 0.8)); spark(dim, "rdp:steam", { x: x + 0.5, y: y + 1, z: z + 0.5 }, { size: 0.9 }); }
      owed += wait;
      if (owed >= 1) { const n = Math.floor(owed); owed -= n; yield n; } else yield;
    }
    this.hot.length = 0;
    if (!this.tops) return;
    // Lava that ran out of a broken rim dries up by itself. Ore shows in the walls of the crater, for brave players.
    for (let n = 0; n < 3 + this.power * 2; n++) {
      const a = rnd(TAU), r = rnd(0.55, 1.02) * this.pit, x = Math.round(at.x + Math.cos(a) * r), z = Math.round(at.z + Math.sin(a) * r), y = this.groundY(x, z), b = y === undefined ? undefined : blockAt(dim, x, y, z);
      if (b && isRock(b.typeId)) put(dim, x, b.y, z, pick(ORES), this.touch, b);
      yield 2;
    }
    this.lake = undefined;
  }

  feel(player, near) {
    const l = player.location, d = flat(l, this.at), cover = coverOf(player), k = cover === 3 ? 0.12 : cover === 2 ? 0.45 : 1, { rumble, power, ash } = this;
    const close = clamp(1.3 - d / (this.radius + 30));
    wantShake(player, rumble * close * (0.14 + power * 0.07));
    wantLoop(player, this.part === "peak" || this.part === "fade" ? "rdp.volcano.loop" : "rdp.volcano.far", clamp(rumble * 1.3) * (0.35 + 0.65 * close) * (cover === 3 ? 0.5 : 1), this.mouth);
    wantFog(player, "volcano", Math.max(ash * (0.3 + power * 0.1), 0.08 * rumble) * clamp(near * 1.3) * k);
    if (this.hot?.length && this.part !== "after" && this.t % 10 === 0) { let best = 1e9; for (let n = 0; n < this.hot.length; n += 3) { const [x, y, z] = this.hot[n]; best = Math.min(best, Math.hypot(x - l.x, y - l.y, z - l.z)); } this.heat.set(player.id, clamp(1.1 - best / 15)); }
    if (this.part !== "after") wantLoop(player, "rdp.fire.loop", 0.6 * (this.heat?.get(player.id) ?? 0) * k);
    const c = this.cloud;
    if (c) {
      const x = l.x - this.at.x, z = l.z - this.at.z, along = x * c.v.x + z * c.v.z, side = Math.abs(z * c.v.x - x * c.v.z), in_ = along > 0 && along < c.r + 4 ? clamp(1.3 - side / (this.wide(along) * 0.7)) : 0;
      wantFog(player, "volcano", in_ * k);
      wantShake(player, 0.5 * in_ * k);
    }
  }
}
