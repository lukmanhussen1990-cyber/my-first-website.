// TSUNAMI: the sea pulls back, then a wall of water runs in, smashes wood and carries everything away. Two or three waves.
import { EntityDamageCause } from "@minecraft/server";
import { CROSS, D } from "../config.js";
import { Disaster } from "../core/disaster.js";
import { breaks, classOf, isGround, isRock } from "../core/blocks.js";
import { HeightMap, findSea } from "../core/ground.js";
import { WAIT, job } from "../core/jobs.js";
import { boom, sound, spark } from "../core/fx.js";
import { coverOf, exposure, hurt, movable, push } from "../core/people.js";
import { settings } from "../core/settings.js";
import { wantFog, wantLoop, wantShake } from "../core/senses.js";
import { steer } from "../core/cleanup.js";
import { smash } from "../core/wreck.js";
import { TAU, clamp, irnd, lerp, pick, rnd, safe, smooth } from "../core/util.js";
import { releaseLarvae } from "../parasite/larva.js";
import { Water, anyOf, leaveMud } from "./water.js";

const DEPTH = 5; // how far the sea sinks while it pulls back
const REAL = [2, 3, 5, 6, 8]; // height of the real water behind the crest
const RUN = [14, 20, 28, 36, 44]; // how far it runs over flat land
const FISH = ["minecraft:cod", "minecraft:salmon", "minecraft:tropicalfish", "minecraft:cod"];

export class Tsunami extends Disaster {
  get span() { return [this.at.y - 14, this.at.y + 22]; }
  static whyNot(dim, at) {
    const c = D.tsunami, sea = findSea(dim, at, c.sea);
    return sea && sea.columns >= c.minWater ? undefined : { translate: "rdp.no.sea", instead: "flash_flood" };
  }

  *main() {
    const { cfg, i, at, radius } = this;
    this.crest = cfg.wave[i];
    this.half = Math.min(Math.floor(cfg.width[i] / 2), Math.floor(radius * 0.56));
    this.long = Math.max(10, Math.floor(Math.sqrt(radius * radius - this.half * this.half)));
    /** Place of the wave along its way: 0 is the middle, negative is out at sea. */
    this.front = -this.long;
    this.roar = 0;
    this.speed = 0;
    this.aim();
    this.map = new HeightMap(this.dim, at.x, at.z, this.long + 3, true);
    this.job(this.map.measure(this.box(-this.long - 3, this.long + 3, this.half + 3)), 4);

    // The sea pulls back and lies bare.
    yield* this.signs((k) => {
      this.roar = 0.15 + k * 0.45;
      if (this.map.ready && !this.water) { this.survey(); if (this.breaking) this.job(this.retreat()); }
      if (this.t % 70 === 30) sound(this.dim, "rdp.tsunami.pull", this.place(this.shore ?? 0, 0), 1, rnd(0.9, 1.05));
    }, 5);
    this.part = "build";
    for (let n = 0; !this.map.ready && n < 400; n++) yield;
    if (!this.water) this.survey();
    this.holding = false;

    const waves = cfg.waves[i], size = waves === 3 ? [0.55, 1, 0.85] : [0.6, 1];
    for (let n = 0; n < waves; n++) {
      yield* this.wave(size[n], n);
      if (n < waves - 1) yield* this.phase("peak", cfg.gap, (k) => { this.roar = lerp(0.6, 0.25, k); this.speed = 0.5 * (1 - k); this.current(); });
    }
    yield* this.phase("fade", cfg.fade, (k) => { this.roar = 0.3 * (1 - k); this.speed = 0.35 * (1 - k); this.current(); });

    // The water runs back into the sea and leaves mud, wet sand, seaweed and fish.
    let drained = false;
    const under = this.water.rows(this.sea + 1), pause = Math.max(4, (cfg.drain * 20) / Math.max(1, this.water.layers) - 25);
    this.job((function* (d) { yield* d.water.refill(); yield* d.water.drain(pause); yield* leaveMud(d, under, true); drained = true; })(this));
    yield* this.phase("after", cfg.drain, (k) => { this.speed = -0.3 * (1 - k); this.current(); });
    for (let n = 0; !drained && n < 2400; n++) yield;
    if (under.length) this.strand(under);
    yield* this.phase("after", cfg.after);
  }
  finish(stopped) {
    const w = this.water;
    if (stopped && w && (w.wet || w.dry)) job((function* () { yield* w.refill(); yield* w.drain(0); })(), "repair");
  }
  flooded(p) { return !!this.water?.at(p); }

  // ------------------------------------------------------------ the coast
  /** Which way it runs: from the middle of the sea to the land, along one of the four directions. */
  aim() {
    const { at } = this, sea = findSea(this.dim, at, Math.max(this.cfg.sea, this.radius)) ?? { x: at.x - 1, z: at.z, y: at.y, near: 0, columns: 0 };
    this.sea = sea.y;
    let x = at.x - sea.x, z = at.z - sea.z;
    if (Math.hypot(x, z) < 6) { // the middle lies in the sea: run to the nearest side with land
      let best = -1;
      for (const [i, k] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
        let dry = 0;
        for (let s = 6; s <= this.radius; s += 5) for (const u of [-12, 0, 12]) { const y = this.groundY(at.x + i * s - k * u, at.z + k * s + i * u); if (y !== undefined && y >= sea.y) dry++; }
        if (dry > best) { best = dry; x = i; z = k; }
      }
    }
    this.dx = Math.abs(x) >= Math.abs(z) ? Math.sign(x) || 1 : 0;
    this.dz = this.dx ? 0 : Math.sign(z) || 1;
  }
  /** Place by the way "s" and the lane "u". */
  place(s, u, y = this.sea + 1) { return { x: this.at.x + 0.5 + this.dx * s - this.dz * u, y, z: this.at.z + 0.5 + this.dz * s + this.dx * u }; }
  /** The two numbers of a place. */
  along(p) { const x = p.x - this.at.x - 0.5, z = p.z - this.at.z - 0.5; return { s: x * this.dx + z * this.dz, u: z * this.dx - x * this.dz }; }
  box(s0, s1, half) {
    const { at, dx, dz } = this, x = [at.x + dx * s0 - dz * half, at.x + dx * s1 + dz * half, at.x + dx * s0 + dz * half, at.x + dx * s1 - dz * half], z = [at.z + dz * s0 - dx * half, at.z + dz * s1 + dx * half, at.z + dz * s0 + dx * half, at.z + dz * s1 - dx * half];
    return [Math.min(...x), Math.min(...z), Math.max(...x), Math.max(...z)];
  }
  lanes(s, half) {
    const out = [];
    for (let u = -half; u <= half; u++) out.push([this.at.x + this.dx * s - this.dz * u, this.at.z + this.dz * s + this.dx * u]);
    return out;
  }
  /** Where the sea begins and where the shore is. */
  survey() {
    const { long, half, map } = this, part = [];
    for (let s = -long; s <= long; s++) {
      let n = 0, all = 0;
      for (let u = -half; u <= half; u += 3) { all++; if (map.water(this.at.x + this.dx * s - this.dz * u, this.at.z + this.dz * s + this.dx * u) === this.sea) n++; }
      part.push(n / all);
    }
    let from = part.findIndex((v) => v >= 0.35);
    if (from < 0) from = part.indexOf(Math.max(...part));
    let to = from;
    while (to < part.length - 4 && (part[to] >= 0.3 || part[to + 2] >= 0.3)) to++;
    this.start = from - long;
    this.shore = to - long;
    const real = REAL[this.i];
    // The higher a layer, the shorter it is: the water stands highest at the shore and gets lower on all sides.
    this.water = new Water(this, map, (y) => {
      const n = Math.max(0, y - this.sea - 1);
      return this.box(Math.max(-long, this.start + n * 2), Math.min(long, this.shore + Math.round(RUN[this.i] * (1 - n / real))), Math.max(4, half - Math.round(n * 1.5)));
    }, this.sea - DEPTH - 3, this.sea + real);
  }
  /** Height of the water at a place, for a wave of size "f". */
  level(s, u, f) {
    const real = REAL[this.i] * f, inland = s - this.shore;
    const h = real * (inland > 0 ? 1 - inland / (RUN[this.i] * (0.4 + 0.6 * f)) : 1);
    return this.sea + Math.max(0, Math.floor(Math.min(h, 1 + (this.half - Math.abs(u)) / 1.5, 1 + (s - this.start) / 2)));
  }

  /** Job: the sea sinks layer by layer, from the shore outwards, and is held back until the wave comes. */
  *retreat() {
    const { water: w, map, sea } = this, [x1, z1, x2, z2] = this.box(this.start, this.shore + 3, this.half), rows = [];
    // Pieces of eight rows, the ones at the shore first.
    for (let s = this.shore + 3; s >= this.start; s -= 8) rows.push(this.box(Math.max(this.start, s - 7), s, this.half));
    this.holding = true;
    const sweep = function* (d, y, box, again) {
      const [ax, az, bx, bz] = box;
      for (let x = ax; x <= bx; x++) {
        for (let z = az; z <= bz; z++) {
          if (map.water(x, z) !== sea || map.ground(x, z) >= y) continue;
          let e = z;
          while (e < bz && map.water(x, e + 1) === sea && map.ground(x, e + 1) < y) e++;
          while (!w.dryUp(x, y, z, e)) { yield WAIT; if (!d.holding || !d.breaking) return; }
          z = e;
        }
        if (x % (again ? 4 : 2) === 0) yield;
        if (!d.holding || !d.breaking) return;
      }
    };
    for (let y = sea; y > sea - DEPTH; y--) for (const box of rows) yield* sweep(this, y, box, false);
    for (let y = sea; y > sea - DEPTH; y--) w.save(y);
    // The open sea keeps running in from the edge and is held back.
    while (this.holding && this.breaking) { for (let y = sea; y > sea - DEPTH; y--) yield* sweep(this, y, [x1, z1, x2, z2], true); yield 5; }
  }

  // ------------------------------------------------------------ the wave
  *wave(f, n) {
    const { cfg, crest, half } = this, end = Math.min(this.long, this.shore + Math.round(RUN[this.i] * (0.4 + 0.6 * f)) + 2);
    this.front = this.start - 3;
    this.size = f;
    /** Row that the real water has reached. */
    let row = this.start;
    /** Who has been hit by this wave. */
    this.struck = new Set();
    const e = this.spawn("rdp:wave", this.place(this.front, 0));
    this.crestEntity = e;
    if (e) {
      safe(() => e.setProperty("rdp:wide", half * 2 + 4));
      safe(() => e.setProperty("rdp:height", clamp(crest * f + 1, 1, 14)));
      safe(() => e.setRotation({ x: 0, y: (Math.atan2(-this.dx, this.dz) * 360) / TAU }));
    }
    if (this.breaking) this.job((function* (d) {
      for (; row <= end; row++) {
        while (row > d.front - 1) yield WAIT;
        const s = row, force = { x: d.dx * (0.35 + d.power * 0.06), y: 0.25, z: d.dz * (0.35 + d.power * 0.06) };
        yield* d.water.front(d.lanes(s, half), d.dx, d.dz, (u) => d.level(s, u - half, f), (b) => { const c = classOf(b.typeId); return !isGround(b.typeId) && !isRock(b.typeId) && breaks(d.power, c) && smash(d, b, force, 0.14); }, d.sea);
        yield;
      }
      for (let y = d.sea + 1; y <= d.sea + REAL[d.i]; y++) d.water.save(y);
      row = 999;
    })(this));
    if (!n) boom(this.dim, this.place(this.start, 0), { near: "rdp.tsunami.start", reach: 200, delay: 0.05 });
    const v = cfg.speed / 20, from = this.front;
    this.part = "build";
    this.line();
    while (this.front < end) {
      // It never runs away from its water.
      const late = this.breaking ? clamp(1 - (this.front - row - 4) / 6, 0.2, 1) : 1;
      this.front += v * late;
      const s = this.front, inland = clamp((s - this.shore) / Math.max(1, end - this.shore)), rise = smooth(0, 7, s - from) * (1 - 0.8 * inland ** 1.6);
      if (s > this.shore - 1 && this.part === "build") { this.part = "peak"; this.line(); boom(this.dim, this.place(this.shore, 0), { near: "rdp.tsunami.hit", reach: 180, delay: 0.05, volume: 0.6 + 0.4 * f }); }
      this.roar = 0.5 + 0.5 * f;
      this.speed = 1;
      steer(e, this.place(s, 0, this.sea + 0.4), 8);
      if (this.t % 2 === 0) safe(() => e?.setProperty("rdp:rise", clamp(rise)));
      this.foam(s, rise);
      this.strike(s, f, rise);
      this.current();
      yield;
    }
    if (e) this.drop(e);
    this.crestEntity = undefined;
    for (let k = 0; this.breaking && row < 999 && k < 200; k++) { this.current(); yield; }
  }
  foam(s, rise) {
    for (let n = 0; n < 2; n++) {
      const u = rnd(-1, 1) * this.half, p = this.place(s + rnd(-1, 2), u), g = this.map.ground(Math.floor(p.x), Math.floor(p.z));
      spark(this.dim, "rdp:foam", { x: p.x, y: Math.max(this.sea + 1, g + 1) + rnd(0, this.crest * this.size * rise * 0.8), z: p.z }, { size: 1.2 + this.power * 0.35, power: 1 });
    }
    if (this.t % 4 === 0) { const p = this.place(s - 1, rnd(-0.9, 0.9) * this.half); spark(this.dim, "rdp:spray", { x: p.x, y: this.sea + 1 + this.crest * this.size * rise, z: p.z }, { size: 1.5 + this.power * 0.4 }); }
  }
  /** The front hits everybody in its way once, throws and drags them along. */
  strike(s, f, rise) {
    const { dx, dz, power } = this, c = this.place(s, 0), high = this.sea + 1 + this.crest * f * Math.max(rise, 0.25);
    for (const e of movable(this.dim, c, this.half + 8)) {
      const p = e.location, a = this.along(p), d = s - a.s;
      if (d < -1.8 || d > 4 || Math.abs(a.u) > this.half + 1 || p.y > high + 0.5 || p.y < this.sea - DEPTH - 2) continue;
      const k = e.typeId === "minecraft:player" || e.typeId.startsWith("minecraft:villager") ? exposure(e, { x: dx, z: dz }) : 1;
      if (coverOf(e) === 3 || k < 0.2) continue;
      push(e, dx * (0.16 + power * 0.03) * k, p.y < high - 1.2 ? 0.1 * k : 0, dz * (0.16 + power * 0.03) * k);
      if (this.struck.has(e.id)) continue;
      this.struck.add(e.id);
      if (e.typeId !== "minecraft:item") hurt(e, Math.round((1.5 + power * 1.6) * f * k), EntityDamageCause.override);
      push(e, dx * 0.45 * k, 0.32 * k, dz * 0.45 * k);
      if (e.typeId === "minecraft:player") spark(this.dim, "rdp:foam", { x: p.x, y: p.y + 1.4, z: p.z }, { size: 2, power: 1 });
    }
  }
  /** Behind the front the water drags everything along; later it pulls back to the sea. */
  current() {
    if (this.t % 2 || !this.water?.wet) return;
    const f = this.speed * (0.03 + this.power * 0.009) * 2;
    if (Math.abs(f) < 0.004) return;
    for (const e of movable(this.dim, { x: this.at.x, y: this.sea + 2, z: this.at.z }, this.radius + 4)) if (this.water.at(e.location)) push(e, this.dx * f, 0, this.dz * f);
  }

  /** Fish and larvae that the sea leaves behind. */
  strand(rows) {
    const put = (id) => { const { x, z } = anyOf(rows), y = this.groundY(x, z); return y === undefined || y < this.sea ? undefined : safe(() => this.dim.spawnEntity(id, { x: x + 0.5, y: y + 1.1, z: z + 0.5 })); };
    for (let n = 0; n < 3 + this.power; n++) put(pick(FISH));
    if (!settings.parasites) return;
    for (let n = irnd(CROSS.mudLarvae[0], CROSS.mudLarvae[1]); n > 0; n--) { const { x, z } = anyOf(rows), y = this.groundY(x, z); if (y !== undefined) releaseLarvae(this.dim, { x: x + 0.5, y: y + 1, z: z + 0.5 }, 1, { scatter: 0.05 }); }
  }

  feel(player, near) {
    const l = player.location, a = this.along(l), away = Math.abs(a.s - this.front), wet = this.water?.at(l), k = coverOf(player) === 3 ? 0.35 : 1;
    const close = this.crestEntity ? clamp(1.2 - away / 42) : 0, from = this.place(this.front, clamp(a.u, -this.half, this.half));
    wantLoop(player, "rdp.tsunami.far", this.roar * (0.35 + 0.5 * near) * k * (1 - close * 0.5), from);
    if (close || wet) wantLoop(player, "rdp.tsunami.loop", Math.max(close, wet ? 0.6 * Math.abs(this.speed) + 0.2 : 0) * k, close ? from : undefined);
    wantShake(player, (close * (0.12 + this.power * 0.07) + (wet ? 0.1 * Math.abs(this.speed) : 0)) * k);
    wantFog(player, "tsunami", (0.12 + this.power * 0.05) * this.roar * near + close * 0.25 * k);
  }
}
