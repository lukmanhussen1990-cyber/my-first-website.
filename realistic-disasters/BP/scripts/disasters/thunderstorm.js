// THUNDERSTORM: dark clouds, gusts and hail. Bolts look for metal and for the highest place, split trees and start fires.
import { BlockVolume, EntityDamageCause, system } from "@minecraft/server";
import { Disaster } from "../core/disaster.js";
import { AIR, blockAt, breaks, burns, classOf, isGround, isLeaves, isLog, isMetal, isWater, put, topOf } from "../core/blocks.js";
import { ignite } from "../core/flames.js";
import { fly } from "../core/debris.js";
import { boom, hear, sound, spark } from "../core/fx.js";
import { blow, coverOf, hurt, living, mortal } from "../core/people.js";
import { jolt, lightUp, wantFog, wantLoop } from "../core/senses.js";
import { smash } from "../core/wreck.js";
import { TAU, angle, chance, clamp, dist, flat, noise, rnd, safe } from "../core/util.js";

export class Thunderstorm extends Disaster {
  get span() { return [this.at.y - 8, this.at.y + 40]; }

  *main() {
    const { cfg, i } = this;
    this.wind = rnd(TAU);
    this.seed = Math.floor(rnd(1e6));
    /** 0 to 1: how dark it is and how hard it blows. */
    this.level = 0;
    /** A dry storm has no rain: its fires are not put out. */
    this.dry = this.power >= 2 && chance(0.25);
    /** Lightning rods in the area. @type {{x: number, y: number, z: number}[]} */
    this.rods = [];
    /** @type {{e: any, born: number, near: any[]}[]} */
    this.stones = [];
    this.lit = new Map();
    /** Where a tree was hit. @type {{x: number, y: number, z: number} | undefined} */
    this.wood = undefined;
    this.job(this.findRods());

    yield* this.signs((k) => { this.level = k * 0.6; if (k > 0.55 && !this.dry) this.rain(); this.gusts(); });
    if (!this.dry) this.rain();
    this.next = this.t + 10;
    yield* this.phase("build", this.warn === "none" ? 2 : 6, (k) => { this.level = 0.6 + k * 0.4; this.weather(0.4); });
    yield* this.phase("peak", cfg.peak[i], () => { this.level = 1; this.weather(1); });
    // Wood that burns without rain: a wildfire may follow.
    if (this.dry && this.wood && this.power >= 3 && chance(0.6)) this.chain("wildfire", this.wood, this.power - 1);
    yield* this.phase("fade", cfg.fade, (k) => { this.level = 1 - k * 0.8; this.weather(0.35 * (1 - k)); });
    this.rain(false);
    yield* this.phase("after", cfg.after, (k) => { this.level = 0.2 * (1 - k); });
  }

  weather(k) {
    this.gusts();
    this.hail(k);
    if (this.t < this.next) return;
    const every = 1200 / (this.cfg.bolts[this.i] * Math.max(0.15, k));
    this.next = this.t + Math.max(6, Math.round(every * rnd(0.35, 1.65)));
    this.strike();
  }

  // ------------------------------------------------------------ where it hits
  /** Job: looks for lightning rods, piece by piece, again and again. */
  *findRods() {
    for (;;) {
      const r = this.radius, found = [], { x, y, z } = this.at;
      for (let i = -r; i <= r; i += 24) for (let k = -r; k <= r; k += 24) {
        const list = safe(() => this.dim.getBlocks(new BlockVolume({ x: x + i, y: y - 20, z: z + k }, { x: x + Math.min(r, i + 23), y: y + 60, z: z + Math.min(r, k + 23) }), { includeTypes: ["minecraft:lightning_rod"] }, true));
        if (list?.getCapacity()) for (const p of list.getBlockLocationIterator()) found.push({ x: p.x, y: p.y, z: p.z });
        yield 1;
      }
      this.rods = found;
      yield 200;
    }
  }
  /** The highest places and metal are hit first; people who stand on a hill, in water or under a tree draw it to them. */
  choose() {
    /** @type {{x: number, y: number, z: number, id: string} | undefined} */
    let best;
    let most = -1e9;
    const look = (x, z, extra) => {
      if (!this.inside(x, z)) return;
      const b = topOf(this.dim, x, z);
      if (!b) return;
      const id = b.typeId, score = b.y + (isMetal(id) ? 16 : 0) + (isLeaves(id) || isLog(id) ? 3 : 0) + extra + rnd(8);
      if (score > most) { most = score; best = { x, y: b.y, z, id }; }
    };
    for (let n = 0; n < 12; n++) { const a = rnd(TAU), r = this.radius * Math.sqrt(rnd()); look(Math.floor(this.at.x + Math.cos(a) * r), Math.floor(this.at.z + Math.sin(a) * r), 0); }
    for (const p of this.crowd) {
      const l = p.location, cover = coverOf(p);
      if (cover >= 2 || !chance(0.3)) continue;
      look(Math.floor(l.x + rnd(-7, 8)), Math.floor(l.z + rnd(-7, 8)), p.isInWater ? 5 : 1);
    }
    return best;
  }
  strike() {
    const c = this.choose();
    if (!c) return;
    const rod = this.rods.find((r) => Math.hypot(r.x - c.x, r.z - c.z) < 26 && r.y >= this.at.y - 20 && blockAt(this.dim, r.x, r.y, r.z)?.typeId === "minecraft:lightning_rod");
    const at = rod ? { x: rod.x + 0.5, y: rod.y + 1, z: rod.z + 0.5 } : { x: c.x + 0.5, y: c.y + 1, z: c.z + 0.5 };
    this.last = { ...at, id: c.id, rod: !!rod };
    this.bolt(at);
    if (rod) { spark(this.dim, "rdp:sparks", at, { n: 14 }); sound(this.dim, "random.fizz", at, 1, 1.4); return; }
    this.shocks(at, c);
    if (this.breaking) this.burnIn(c);
  }
  /** Light at once, thunder later: the further away, the later. */
  bolt(at) {
    const e = this.spawn("rdp:bolt", at);
    if (e) {
      safe(() => e.setProperty("rdp:shape", Math.floor(rnd(4))));
      safe(() => e.setProperty("rdp:tall", clamp((this.at.y + 70 - at.y) / 48, 0.6, 2)));
      this.later(9, () => this.drop(e));
    }
    spark(this.dim, "rdp:sparks", at, { n: 20 });
    for (const p of this.crowd) {
      const cover = coverOf(p), d = dist(p.location, at);
      if (cover === 3) continue;
      if ((this.lit.get(p.id) ?? -99) + 12 > this.t) continue; // no strobe light
      this.lit.set(p.id, this.t);
      lightUp(p, d < 24 ? 4 : 2);
    }
    boom(this.dim, at, { near: "rdp.thunder.near", far: "rdp.thunder.far", reach: 220, delay: this.cfg.delay, volume: 1, pitch: rnd(0.9, 1.1) });
    for (const p of this.crowd) { const d = dist(p.location, at); if (d < 30) system.runTimeout(() => { if (p.isValid) jolt(p, 1.1 * (1 - d / 32), 0.45); }, 1 + Math.round(d * 0.2)); }
  }
  /** People and animals near the place. Water carries it further. */
  shocks(at, c) {
    const water = isWater(c.id);
    for (const e of living(this.dim, at, water ? 11 : 6)) {
      const d = flat(e.location, at), cover = coverOf(e);
      if (cover >= 2 && d > 1.2) continue;
      const k = water && e.isInWater ? 1 - d / 13 : 1 - d / 4.2;
      if (k <= 0 || (e.typeId === "minecraft:player" && !mortal(e))) continue;
      hurt(e, Math.max(1, Math.round(this.cfg.damage * k)), EntityDamageCause.lightning);
      if (k > 0.6) safe(() => e.setOnFire(3, true));
      if (e.typeId === "minecraft:player") { safe(() => e.addEffect("slowness", 50, { amplifier: 2, showParticles: false })); hear(e, "random.fizz", at, 0.8, 0.8); }
    }
  }
  /** What the bolt does to the place: trees split from top to bottom, dry things burn. */
  burnIn(c) {
    const { dim } = this, { x, y, z, id } = c;
    if (isLeaves(id) || isLog(id)) {
      this.wood = { x, y, z };
      this.split(x, y, z);
      return;
    }
    if (isWater(id)) return;
    const b = blockAt(dim, x, y, z), cls = classOf(id);
    if (b && !isGround(id) && cls < 5 && breaks(this.power, cls)) smash(this, b, { x: rnd(-0.2, 0.2), y: 0.45, z: rnd(-0.2, 0.2) }, 0.6);
    else if (b && /grass_block|podzol|dirt$|moss/.test(id)) put(dim, x, y, z, "rdp:scorched_earth", this.touch, b);
    if (burns(id) || (isGround(id) && chance(0.35))) ignite(this, x, (blockAt(dim, x, y, z)?.typeId === AIR ? y : y + 1), z);
  }
  split(x, y, z) {
    const { dim } = this;
    let trunk;
    // The trunk stands somewhere below the crown.
    for (let r = 0; r <= 3 && !trunk; r++) for (let i = -r; i <= r && !trunk; i++) for (let k = -r; k <= r && !trunk; k++) for (let j = 1; j <= 8; j++) {
      const b = blockAt(dim, x + i, y - j, z + k);
      if (b && isLog(b.typeId)) { trunk = b; break; }
    }
    for (let n = 0; n < 10 + this.power * 3; n++) {
      const b = blockAt(dim, x + Math.round(rnd(-2, 2)), y - Math.round(rnd(0, 3)), z + Math.round(rnd(-2, 2)));
      if (b && isLeaves(b.typeId)) smash(this, b, { x: rnd(-0.3, 0.3), y: 0.3, z: rnd(-0.3, 0.3) }, 0.15);
    }
    if (!trunk) { ignite(this, x, y + 1, z); return; }
    const tx = trunk.x, tz = trunk.z;
    let top = trunk.y, low = trunk.y;
    while (isLog(blockAt(dim, tx, top + 1, tz)?.typeId ?? AIR)) top++;
    while (top - low < 24 && isLog(blockAt(dim, tx, low - 1, tz)?.typeId ?? AIR)) low--;
    for (let j = top; j >= low; j--) {
      const b = blockAt(dim, tx, j, tz);
      if (!b) continue;
      // The upper part bursts, the lower part is charred by the bolt that runs down.
      if (j > low + (top - low) * 0.45) { if (chance(0.7)) smash(this, b, { x: rnd(-0.35, 0.35), y: rnd(0.2, 0.5), z: rnd(-0.35, 0.35) }, 0.5); } else if (chance(0.75)) put(dim, tx, j, tz, "rdp:charred_log", this.touch, b);
    }
    sound(dim, "dig.wood", { x: tx, y: low, z: tz }, 1, 0.5);
    const a = angle(rnd(TAU));
    for (const [i, k] of [[Math.round(a.x), Math.round(a.z)], [-Math.round(a.x), -Math.round(a.z)]]) if (chance(this.dry ? 0.9 : 0.45)) ignite(this, tx + i, low, tz + k);
    if (chance(0.7)) for (let j = top + 1; j > low; j--) if (ignite(this, tx, j, tz)) break;
    fly(this, tx, top, tz, "minecraft:oak_log", rnd(-0.3, 0.3), 0.5, rnd(-0.3, 0.3));
  }

  // ------------------------------------------------------------ wind and hail
  gusts() {
    const g = clamp(noise(this.t / 40, 0, this.seed) * 1.7 - 0.45) * this.level;
    this.gust = g;
    if (this.t % 4 === 0 && g > 0.15) blow(this.dim, this.at, this.radius + 4, angle(this.wind), g * (0.004 + this.power * 0.003), 4);
    if (this.t % 9 || g < 0.25) return;
    const w = angle(this.wind);
    for (const p of this.crowd.slice(0, 3)) if (coverOf(p) < 2) spark(this.dim, "rdp:leaves", { x: p.location.x - w.x * 9, y: p.location.y + 2, z: p.location.z - w.z * 9 }, { dx: w.x, dz: w.z, k: g });
  }
  /** Hail: small grains everywhere, big stones from strength 3 on. */
  hail(k) {
    const { stones, power } = this;
    for (let n = stones.length - 1; n >= 0; n--) {
      const s = stones[n], { e } = s;
      if (!e.isValid) { stones.splice(n, 1); continue; }
      const at = e.location, v = safe(() => e.getVelocity(), { x: 0, y: 0, z: 0 });
      let hit = this.t - s.born > 70 || (this.t - s.born > 4 && Math.abs(v.y) < 0.12);
      for (const p of s.near) if (!hit && p.isValid && Math.abs(p.location.x - at.x) < 0.7 && Math.abs(p.location.z - at.z) < 0.7 && at.y > p.location.y && at.y < p.location.y + 2.2) { hurt(p, power >= 5 ? 3 : 2, EntityDamageCause.fallingBlock); hit = true; }
      if (!hit) continue;
      spark(this.dim, "rdp:chips", at, { r: 0.92, g: 0.96, b: 1, n: 5 });
      if (chance(0.5)) sound(this.dim, "random.glass", at, 0.25, rnd(1.4, 1.8));
      const b = blockAt(this.dim, Math.floor(at.x), Math.floor(at.y - 0.2), Math.floor(at.z));
      if (b && this.breaking && classOf(b.typeId) === 1 && !isLeaves(b.typeId) && breaks(power, 1)) smash(this, b, undefined, 0);
      this.drop(e);
      stones.splice(n, 1);
    }
    if (this.dry || k < 0.3) return;
    const spell = noise(this.t / 160, 5, this.seed);
    if (spell < 0.42) return; // hail comes in showers
    for (const p of this.crowd.slice(0, 3)) {
      const l = p.location, cover = coverOf(p);
      if (cover >= 2) { if (this.t % 16 === 0 && cover === 2) sound(this.dim, "rdp.hail.roof", { x: l.x, y: l.y + 4, z: l.z }, 0.5 + power * 0.09, rnd(0.9, 1.1)); continue; }
      if (this.t % 6 === 0) spark(this.dim, "rdp:hail", { x: l.x, y: l.y + 8, z: l.z }, { k: 0.4 + power * 0.12 });
      if (power < 3 || stones.length >= 6 || this.t % [0, 0, 14, 9, 6][this.i]) continue;
      const x = l.x + rnd(-9, 9), z = l.z + rnd(-9, 9), top = topOf(this.dim, Math.floor(x), Math.floor(z));
      if (!top) continue;
      const e = this.spawn("rdp:hailstone", { x, y: Math.max(top.y, l.y) + 16, z });
      if (!e) continue;
      safe(() => e.setProperty("rdp:size", rnd(0.4, 0.5 + power * 0.18)));
      safe(() => e.applyImpulse({ x: Math.cos(this.wind) * 0.05, y: -0.7, z: Math.sin(this.wind) * 0.05 }));
      stones.push({ e, born: this.t, near: living(this.dim, { x, y: top.y, z }, 7) });
    }
  }

  feel(player, near) {
    const { level, power } = this, cover = coverOf(player), k = cover === 3 ? 0.15 : 1;
    wantFog(player, "storm", (0.22 + power * 0.1) * level * near * k);
    wantLoop(player, "rdp.wind.loop", (0.25 + 0.6 * (this.gust ?? 0)) * level * near * (cover >= 2 ? 0.35 : 1) * k, undefined, 0.9);
    if (!this.dry && this.part !== "signs") wantLoop(player, "rdp.rain.loop", (0.35 + power * 0.1) * level * near * (cover >= 2 ? 0.45 : 1) * k);
  }
}
