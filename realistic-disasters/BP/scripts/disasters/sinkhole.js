// SINKHOLE: cracks in a ring, the ground sags, then it drops in stages into a deep pit and takes everything on it down.
import { CROSS } from "../config.js";
import { Disaster } from "../core/disaster.js";
import { AIR, NEVER, blockAt, classOf, isGround, isLeaves, isOpen, isWater, put, topOf } from "../core/blocks.js";
import { fly } from "../core/debris.js";
import { HeightMap } from "../core/ground.js";
import { WAIT } from "../core/jobs.js";
import { boom, dustOf, sound, spark } from "../core/fx.js";
import { settings } from "../core/settings.js";
import { jolt, wantFog, wantLoop, wantShake } from "../core/senses.js";
import { speed } from "../core/speed.js";
import { dig, tumble } from "../core/wreck.js";
import { TAU, angle, chance, clamp, dist, flat, irnd, lerp, noise, ringOf, rnd } from "../core/util.js";
import { lure } from "../parasite/adult.js";
import { breakOpen } from "../parasite/nest.js";

const CRUST = 3; // layers of ground that stay together while they fall
const LOOSE = ["minecraft:dirt", "minecraft:coarse_dirt", "minecraft:gravel", "minecraft:dirt"];

export class Sinkhole extends Disaster {
  get span() { return [this.at.y - this.cfg.depth[this.i] - 14, this.at.y + 30]; }
  static whyNot(dim, at) {
    const top = topOf(dim, at.x, at.z);
    return at.y < -20 || (top && isWater(top.typeId)) ? { translate: "rdp.no.land" } : undefined;
  }

  *main() {
    const { cfg, i, at } = this;
    this.r = cfg.radius[i];
    this.depth = Math.min(cfg.depth[i], at.y + 56);
    this.seed = irnd(1, 1e6);
    /** How much it rumbles right now. */
    this.rumble = 0;
    /** Blocks that each column has already sunk. @type {Map<number, number>} */
    this.sunk = new Map();
    this.map = new HeightMap(this.dim, at.x, at.z, this.r + 5);
    this.job(this.map.measure(), 3);

    yield* this.signs((k) => {
      this.rumble = 0.1 + k * 0.35;
      this.cracks(k);
      if (this.t % 50 === 20) sound(this.dim, "rdp.sink.creak", at, 0.7 + k * 0.3, rnd(0.8, 1.1));
      if (k > 0.62 && this.map.ready && !this.sagged) this.sag();
    });
    yield* this.phase("build", this.warn === "none" ? 1.5 : 3, (k) => { this.rumble = 0.45 + k * 0.3; this.cracks(1); if (this.map.ready && !this.sagged) this.sag(); });

    // It drops step by step, the middle first.
    const steps = cfg.stages[i];
    this.part = "peak";
    lure(this.dim, at);
    for (let n = 1; n <= steps; n++) {
      this.fall(n / steps);
      yield* this.phase("peak", 1.2, (k) => { this.rumble = 1 - k * 0.2; this.dust(1); });
      while (this.falling) { this.dust(0.6); yield; }
      yield* this.phase("peak", lerp(1.6, 0.7, n / steps), (k) => { this.rumble = 0.8 - k * 0.4; this.dust(0.4); });
    }
    if (this.breaking) this.job(this.breakThrough());
    if (this.power >= 4 && this.breaking && settings.parasites && chance(CROSS.quakeNest)) breakOpen(this.dim, at);

    // The edge keeps crumbling.
    yield* this.phase("fade", cfg.crumble, (k, n) => {
      this.rumble = 0.3 * (1 - k);
      if (n % 4 === 0 && chance(1 - k * 0.6)) this.crumble();
      this.dust(0.25 * (1 - k));
    });
    this.rumble = 0;
    yield* this.phase("after", cfg.after);
  }

  // ------------------------------------------------------------ signs
  /** The outline, uneven like a real one. */
  edge(a) { return this.r * (0.86 + 0.28 * noise(Math.cos(a) * 1.7 + 9, Math.sin(a) * 1.7 + 9, this.seed)); }
  /** Thin cracks in a ring, with dust coming out of them. */
  cracks(k) {
    if (this.t % 3) return;
    const a = rnd(TAU), r = this.edge(a) + rnd(-0.7, 0.7), x = Math.floor(this.at.x + 0.5 + Math.cos(a) * r), z = Math.floor(this.at.z + 0.5 + Math.sin(a) * r), y = this.groundY(x, z);
    if (y === undefined) return;
    const b = blockAt(this.dim, x, y, z);
    if (b && this.breaking && chance(0.35 + k * 0.5) && /grass_block|dirt$|podzol|mycelium|moss_block|farmland|path$/.test(b.typeId)) put(this.dim, x, y, z, "rdp:cracked_ground", this.touch, b);
    if (this.t % 6 === 0 && b) { const [red, g, bl] = dustOf(b.typeId); spark(this.dim, "rdp:crack_dust", { x: x + 0.5, y: y + 1, z: z + 0.5 }, { r: red, g, b: bl, size: 0.4 + k * 0.6 }); }
    if (chance(0.12)) sound(this.dim, "dig.gravel", { x, y, z }, 0.6, rnd(0.6, 0.9));
  }
  /** The whole disc goes down by one block. */
  sag() {
    this.sagged = true;
    boom(this.dim, this.at, { near: "rdp.sink.creak", reach: 60, pitch: 0.7 });
    for (const p of this.crowd) jolt(p, 0.8 * clamp(1.2 - flat(p.location, this.at) / (this.r * 2 + 12)), 0.6);
    if (!this.breaking) return;
    this.job((function* (d) { yield* d.lower((x, z, u) => (u < 0.93 ? 1 : 0)); })(this));
  }

  // ------------------------------------------------------------ the fall
  /** How deep a column lies in the end: deepest in the middle, with sloping sides. "u" is 0 in the middle and 1 at the edge. */
  profile(x, z, u) { return this.depth * (1 - u ** 2.3) + (noise(x / 3, z / 3, this.seed + 3) - 0.5) * 2.4 * (1 - u); }
  /** One stage. "k" is the part of the depth that is reached. */
  fall(k) {
    const { at, r, power } = this, c = { x: at.x + 0.5, y: at.y, z: at.z + 0.5 }, id = this.surface ?? (this.surface = blockAt(this.dim, at.x, this.groundY(at.x, at.z) ?? at.y, at.z)?.typeId ?? "minecraft:dirt"), [red, g, b] = dustOf(id);
    boom(this.dim, c, { near: "rdp.sink.drop", reach: 130, delay: 0.1, pitch: rnd(0.85, 1.05), volume: 0.75 + power * 0.05 });
    for (const p of this.crowd) jolt(p, (0.7 + power * 0.2) * clamp(1.15 - flat(p.location, at) / (r * 3 + 24)), 1);
    spark(this.dim, "rdp:dust_ring", { x: c.x, y: at.y + 1 - this.depth * k * 0.4, z: c.z }, { r: red, g, b, size: r * 0.9 });
    if (!this.breaking) return;
    this.falling = true;
    this.job((function* (d) {
      yield* d.lower((x, z, u) => Math.round(d.profile(x, z, u) * clamp(k * 1.5 - u * 0.5)));
      d.falling = false;
    })(this));
  }
  /** Job: lets every column sink to the depth that "goal" gives. */
  *lower(goal) {
    const { at, map } = this;
    let n = 0;
    for (let ring = 0; ring <= this.r + 2; ring++) for (const [i, k] of ringOf(ring)) {
      const d = Math.hypot(i, k), x = at.x + i, z = at.z + k;
      if (d > this.r * 1.15 || !this.inside(x, z) || map.ground(x, z) === -999) continue;
      const u = d / this.edge(Math.atan2(k, i));
      if (u >= 1) continue;
      const id = i * 1000 + k, was = this.sunk.get(id) ?? 0, by = goal(x, z, u) - was;
      if (by <= 0) continue;
      while (!this.sink(x, z, was, by)) { yield WAIT; if (!this.breaking) return; }
      this.sunk.set(id, was + by);
      if (++n % 3 === 0) yield;
      if (!this.breaking) return;
    }
  }
  /** Lets one column fall by some blocks: the upper ground and everything that stands on it. Returns false without budget. */
  sink(x, z, was, by) {
    const { dim, map } = this, top = topOf(dim, x, z);
    if (!top || speed.blocks < 40) return !top;
    const wet = map.water(x, z) !== -999, built = !wet && map.highest(x, z) > map.ground(x, z) + 1;
    const g = Math.min(map.ground(x, z), wet ? 999 : this.at.y + 1 + Math.max(0, map.ground(x, z) - this.at.y > 6 ? 6 : 0)) - was;
    const ground = blockAt(dim, x, g, z);
    if (!ground) return true;
    // Bare ground: the surface moves down, everything in between is gone.
    if (wet || (!built && top.y <= g + 1)) {
      // A container is never copied: it sinks by itself.
      const id = ground.typeId, what = isOpen(id) ? undefined : classOf(id) === NEVER || (isGround(id) && chance(0.35)) ? LOOSE[irnd(0, 3)] : ground.permutation;
      if (!dig(this, x, z, g - by + 1, wet ? g : Math.max(g, top.y))) return false;
      if (what) { const b = blockAt(dim, x, g - by, z); if (b && classOf(b.typeId) !== NEVER) put(dim, x, g - by, z, what, this.touch, b); }
      if (wet) this.pour(x, z, g - by + 1, g);
      return true;
    }
    // Trees and houses: block by block, from the bottom to the top. Some pieces break off.
    const high = Math.min(top.y, g + 26);
    for (let y = g - CRUST + 1; y <= high; y++) {
      const b = blockAt(dim, x, y, z), to = blockAt(dim, x, y - by, z);
      if (!b || !to) continue;
      const id = b.typeId, cls = classOf(id);
      if (classOf(to.typeId) === NEVER) continue;
      const gone = isOpen(id) || cls === NEVER || (y > g && (isLeaves(id) ? chance(0.12) : chance(0.1)));
      if (gone && !isOpen(id) && cls !== NEVER && chance(0.25)) fly(this, x, y, z, id, rnd(-0.12, 0.12), 0.1, rnd(-0.12, 0.12));
      if (gone ? to.typeId === AIR : false) continue;
      put(dim, x, y - by, z, gone ? AIR : b.permutation, this.touch, to);
    }
    if (dig(this, x, z, Math.max(g - CRUST + 1, high - by + 1), high)) { this.broken++; return true; }
    return true;
  }
  /** Below a lake the hole fills with water at once. */
  pour(x, z, low, high) {
    for (let y = low; y <= high; y++) { const b = blockAt(this.dim, x, y, z); if (b?.typeId === AIR) put(this.dim, x, y, z, "minecraft:water", this.touch, b); }
  }
  /** Job: the bottom breaks into a cave if there is one below. */
  *breakThrough() {
    const { at, dim } = this;
    let n = 0;
    for (let ring = 0; ring <= this.r * 0.62; ring++) for (const [i, k] of ringOf(ring)) {
      const x = at.x + i, z = at.z + k, y = this.groundY(x, z);
      if (y === undefined || Math.hypot(i, k) > this.r * 0.6) continue;
      if (++n % 4 === 0) yield;
      for (let j = 2; j <= 11; j++) {
        const b = blockAt(dim, x, y - j, z);
        if (!b) break;
        if (!isOpen(b.typeId) || isWater(b.typeId)) continue;
        while (!dig(this, x, z, y - j, y)) { yield WAIT; if (!this.breaking) return; }
        // What broke off lies on the floor of the cave.
        const floor = this.groundY(x, z);
        if (floor !== undefined && chance(0.6)) put(dim, x, floor + 1, z, chance(0.5) ? "minecraft:gravel" : "minecraft:cobblestone", this.touch);
        break;
      }
    }
  }

  // ------------------------------------------------------------ the edge
  /** Looks for the edge from outside and lets a piece of it fall. */
  crumble() {
    if (!this.breaking) return;
    const a = rnd(TAU), v = angle(a), far = this.edge(a) + 3;
    for (let r = far; r > this.r * 0.5; r -= 0.8) {
      const x = Math.floor(this.at.x + 0.5 + v.x * r), z = Math.floor(this.at.z + 0.5 + v.z * r), sx = Math.abs(v.x) > Math.abs(v.z) ? -Math.sign(v.x) : 0, sz = sx ? 0 : -Math.sign(v.z);
      const y = this.groundY(x, z), in_ = this.groundY(x + sx, z + sz);
      if (y === undefined || in_ === undefined || y - in_ < 2) continue;
      const b = blockAt(this.dim, x, y, z);
      if (b && tumble(this, b, sx, sz, 0.35)) {
        const [red, g, bl] = dustOf(b.typeId);
        spark(this.dim, "rdp:puff", { x: x + sx + 0.5, y, z: z + sz + 0.5 }, { r: red, g, b: bl, size: 0.8 });
        sound(this.dim, "dig.gravel", { x, y, z }, 0.9, rnd(0.6, 0.9));
      }
      return;
    }
  }
  /** Dust comes out of the pit. */
  dust(k) {
    if (this.t % 5 || !chance(k + 0.1)) return;
    const a = rnd(TAU), r = this.r * Math.sqrt(rnd()) * 0.8, [red, g, b] = dustOf(this.surface ?? "minecraft:dirt");
    spark(this.dim, "rdp:puff", { x: this.at.x + 0.5 + Math.cos(a) * r, y: this.at.y - 1, z: this.at.z + 0.5 + Math.sin(a) * r }, { r: red, g, b, size: 1 + this.power * 0.35 });
  }

  feel(player, near) {
    const d = flat(player.location, this.at), close = clamp(1.25 - d / (this.r * 2.4 + 16)), k = this.rumble ?? 0;
    wantShake(player, k * close * (0.25 + this.power * 0.09));
    wantLoop(player, d < this.r + 14 ? "rdp.sink.loop" : "rdp.sink.far", k * clamp(close * 1.2 + near * 0.15), this.at);
    if (this.part === "peak" || this.part === "fade") wantFog(player, "sinkhole", clamp(1.15 - d / (this.r * 1.6 + 5)) * (this.part === "peak" ? 0.7 : 0.45 * (1 - this.k)) * (dist(player.location, this.at) < 60 ? 1 : 0));
  }
}
