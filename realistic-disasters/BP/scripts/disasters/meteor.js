// METEOR: a bright dot grows in the sky, a burning rock crosses it, a white flash, the shock wave, then the boom.
import { EntityDamageCause, system } from "@minecraft/server";
import { Disaster } from "../core/disaster.js";
import { blockAt, classOf, isGround, isLeaves, isLog, isOpen, isWater, loaded, put, topOf } from "../core/blocks.js";
import { groundY } from "../core/ground.js";
import { WAIT } from "../core/jobs.js";
import { fly } from "../core/debris.js";
import { ignite } from "../core/flames.js";
import { boom, dustOf, sound, spark } from "../core/fx.js";
import { coverOf, hurt, movable } from "../core/people.js";
import { flash, jolt, wantFog, wantLoop, wantShake } from "../core/senses.js";
import { breakGlass, dig, shockWave, tear } from "../core/wreck.js";
import { steer } from "../core/cleanup.js";
import { TAU, chance, clamp, dist, flat, irnd, lerp, noise, rnd, ringOf, safe, smooth } from "../core/util.js";
import { EGGS, hatchEggs } from "../parasite/nest.js";
import { settings } from "../core/settings.js";

const ORES = [["minecraft:iron_ore", 10], ["minecraft:raw_iron_block", 2], ["minecraft:gold_ore", 5], ["minecraft:lapis_ore", 3], ["minecraft:emerald_ore", 2], ["minecraft:diamond_ore", 2]];
const ore = () => { let n = rnd(24); for (const [id, w] of ORES) if ((n -= Number(w)) < 0) return String(id); return "minecraft:iron_ore"; };

export class Meteor extends Disaster {
  get span() { return [this.at.y - 20, this.at.y + 36]; }
  static whyNot(dim, at) { return at.y > 215 ? { translate: "rdp.no.high" } : undefined; }

  *main() {
    const { cfg, i, at } = this;
    this.glow = 0;
    /** Rocks in the air. @type {{e: any, from: any, to: any, k: number, ticks: number, size: number, r: number}[]} */
    this.rocks = [];
    const big = this.launchFrom(at, 100, 50), size = [1, 1.5, 2.1, 2.9, 3.8][i];
    this.rock = this.spawn("rdp:meteor", big);
    const flight = 44, slow = 0.13;
    const place = (k) => ({ x: lerp(big.x, at.x + 0.5, k), y: lerp(big.y, at.y + 1, k), z: lerp(big.z, at.z + 0.5, k) });
    this.pos = big;
    yield* this.signs((k) => {
      this.pos = place(k * slow);
      this.glow = 0.15 + k * 0.85;
      steer(this.rock, this.pos);
      if (this.t % 4 === 0) safe(() => this.rock.setProperty("rdp:size", lerp(0.4, size * 0.55, k * k)));
    }, flight / 20);

    // It crosses the sky with a long trail.
    yield* this.phase("build", flight / 20, (k, n) => {
      this.pos = place(lerp(slow, 1, k));
      steer(this.rock, this.pos, 8);
      if (n % 2 === 0) {
        safe(() => this.rock.setProperty("rdp:size", lerp(size * 0.55, size, smooth(0, 0.7, k))));
        spark(this.dim, "rdp:meteor_trail", this.pos, { size: 0.8 + this.power * 0.45 });
      }
      if (n === 20) boom(this.dim, at, { near: "rdp.meteor.scream", reach: 220, delay: 0 });
    });
    this.drop(this.rock);
    this.rock = undefined;

    this.part = "peak";
    this.line();
    this.impact(at, cfg.radius[i], true);
    yield* this.phase("peak", 6);
    if (this.power === 5) yield* this.shower();
    else yield* this.phase("fade", 6);
    yield* this.phase("after", cfg.after, (k, n) => {
      if (n % 12 === 0 && this.pit) spark(this.dim, "rdp:smoke", { x: this.pit.x + rnd(-2, 2), y: this.pit.y + 1, z: this.pit.z + rnd(-2, 2) }, { size: 1.4 + this.power * 0.2 });
      if (n % 50 === 0 && this.pit) sound(this.dim, "random.fizz", this.pit, 0.7, rnd(0.4, 0.7));
    });
  }

  /** A place in the sky, far away but still over loaded land. */
  launchFrom(to, up, side) {
    const y = Math.min(316, to.y + up);
    for (let n = 0; n < 12; n++) {
      const a = rnd(TAU), s = side * (1 - n / 14), x = to.x + Math.cos(a) * s, z = to.z + Math.sin(a) * s;
      if (loaded(this.dim, Math.floor(x), Math.floor(z))) return { x, y, z };
    }
    return { x: to.x, y, z: to.z };
  }

  /** Eight small ones follow the big one. */
  *shower() {
    const { cfg } = this;
    const falls = Array.from({ length: cfg.small }, (_, n) => 10 + n * irnd(16, 24));
    const last = falls[falls.length - 1] + 60;
    yield* this.phase("fade", last / 20, (_k, n) => {
      if (falls.includes(n)) {
        const a = rnd(TAU), r = rnd(0.35, 0.85) * this.radius, x = Math.floor(this.at.x + Math.cos(a) * r), z = Math.floor(this.at.z + Math.sin(a) * r), y = this.groundY(x, z);
        if (y !== undefined && this.rocks.length < 4) {
          const to = { x: x + 0.5, y: y + 1, z: z + 0.5 }, from = this.launchFrom(to, 60, 24), e = this.spawn("rdp:meteor", from);
          if (e) { safe(() => e.setProperty("rdp:size", rnd(0.5, 0.8))); this.rocks.push({ e, from, to, k: 0, ticks: 30, size: 1, r: irnd(cfg.smallRadius[0], cfg.smallRadius[1]) }); }
        }
      }
      for (const m of [...this.rocks]) {
        m.k += 1 / m.ticks;
        const p = { x: lerp(m.from.x, m.to.x, m.k), y: lerp(m.from.y, m.to.y, m.k), z: lerp(m.from.z, m.to.z, m.k) };
        steer(m.e, p, 8);
        if (n % 2 === 0) spark(this.dim, "rdp:meteor_trail", p, { size: 0.55 });
        if (m.k < 1) continue;
        this.drop(m.e);
        this.rocks.splice(this.rocks.indexOf(m), 1);
        this.impact({ x: Math.floor(m.to.x), y: Math.floor(m.to.y) - 1, z: Math.floor(m.to.z) }, m.r, false);
      }
    });
  }

  /** The hit: light first, then the shock wave, then the sound. */
  impact(at, r, main) {
    const { dim } = this, c = { x: at.x + 0.5, y: at.y + 1, z: at.z + 0.5 };
    const id = topOf(dim, at.x, at.z)?.typeId ?? "minecraft:dirt", [red, green, blue] = dustOf(id);
    this.touched = true;
    for (const p of this.crowd) {
      const d = dist(p.location, c), hid = coverOf(p) === 3 ? 0.15 : coverOf(p) === 2 ? 0.5 : 1;
      if (main) flash(p, [1, 1, 0.95], 0, 0.12 * hid + 0.05, clamp(2.2 - d / 60, 0.4, 2) * hid);
      const reach = main ? 150 : 40;
      system.runTimeout(() => { if (p.isValid) jolt(p, (main ? 1.2 + this.power * 0.35 : 0.7) * clamp(1.1 - d / reach), main ? 1.6 : 0.5); }, 1 + Math.round(d * 0.1));
    }
    spark(dim, "rdp:flash", c, { size: r * 1.3 });
    spark(dim, "rdp:shock", c, { size: r * (main ? 4.5 : 2.5) });
    spark(dim, "rdp:dust_ring", c, { r: red, g: green, b: blue, size: r * 1.6 });
    for (let n = 0; n < (main ? 4 : 1); n++) spark(dim, "rdp:smoke", { x: c.x + rnd(-r, r) * 0.5, y: c.y + rnd(1, 4), z: c.z + rnd(-r, r) * 0.5 }, { size: 1 + r * 0.25 });
    boom(dim, c, { near: "rdp.meteor.boom", far: "rdp.meteor.boom_far", volume: main ? 1 : 0.55, reach: main ? 260 : 90, delay: 0.22, pitch: main ? 1 : 1.3 });

    // Everybody in the way: burnt in the middle, thrown further out. Walls and earth protect.
    const far = r * (main ? 4.2 : 2.6), who = movable(dim, c, far + 4).filter((e) => e.typeId !== "rdp:debris"), covers = new Map(who.map((e) => [e, coverOf(e)]));
    for (const e of who) {
      const d = dist(e.location, c);
      if (e.typeId === "minecraft:item" || e.typeId === "minecraft:xp_orb") continue;
      const cover = d < r ? 1 : [1, 0.9, 0.4, 0.08][covers.get(e)];
      if (d < r + 0.5) hurt(e, 14 + this.power * 6, EntityDamageCause.entityExplosion);
      else if (d < far) hurt(e, Math.round((main ? 4 + this.power * 2 : 4) * (1 - (d - r) / (far - r)) * cover), EntityDamageCause.entityExplosion);
      if (d < r * 1.8) safe(() => e.setOnFire(4, true));
    }
    shockWave(this, c, far, main ? 0.7 + this.power * 0.12 : 0.45, 0.55, who.filter((e) => e.isValid && covers.get(e) < 3));
    if (!this.breaking) return;
    this.job(this.crater(at, r, main));
    this.job(this.wave(at, r, main));
    // Glass bursts all around as soon as the wave gets there.
    const reach = r * (main ? 4.5 : 2);
    for (let n = 1; n * 6 <= reach; n++) this.later(n * 2, () => this.breaking && this.shatterRing(c, n * 6));
  }
  /** Job: the shock wave runs outwards. Close to the crater nothing stays up that is weaker than the meteor. */
  *wave(at, r, main) {
    const far = r * (main ? 4.5 : 2.2), power = main ? this.power : 1;
    let n = 0;
    for (let ring = Math.floor(r * 0.8); ring <= far; ring++) {
      for (const [i, j] of ringOf(ring)) {
        const d = Math.hypot(i, j), k = clamp(1 - (d - r) / (far - r));
        if (!k || !chance(0.12 + 0.88 * k * k) || !this.inside(at.x + i, at.z + j)) continue;
        const f = 0.25 + 0.6 * k;
        tear(this, at.x + i, at.z + j, Math.max(1, Math.round(power * (0.35 + 0.65 * k))), { x: (i / d) * f, y: 0.2 + 0.25 * k, z: (j / d) * f }, { depth: 1 + Math.round(6 * k), share: 0.12 });
        if (++n % 4 === 0) yield;
        if (!this.breaking) return;
      }
      if (ring % 3 === 0) yield 1;
    }
  }
  shatterRing(c, reach) {
    const r = Math.min(reach, this.radius), y = Math.floor(c.y), low = y - 5, high = y + 14;
    // Four thin boxes form the ring that the wave has reached.
    const a = Math.floor(c.x - r), b = Math.floor(c.x + r), e = Math.floor(c.z - r), f = Math.floor(c.z + r);
    for (const [x0, z0, x1, z1] of [[a, e, b, e + 5], [a, f - 5, b, f], [a, e + 6, a + 5, f - 6], [b - 5, e + 6, b, f - 6]]) if (x1 >= x0 && z1 >= z0) breakGlass(this, { x: x0, y: low, z: z0 }, { x: x1, y: high, z: z1 }, 0.95, 60);
  }

  /** Job: digs the round crater, piles up its rim, scorches the land around and leaves the hot core. */
  *crater(at, r, main) {
    const { dim } = this, seed = irnd(1, 1e6), deep = r * 0.5 + 1.5, rim = 0.17 * r + 0.8, edge = Math.ceil(r * (main ? 2.7 : 1.9));
    const base = groundY(dim, at.x, at.z) ?? at.y, bottom = { x: at.x, y: base - Math.round(deep), z: at.z };
    /** Smooth values by direction: an uneven edge, and rays in which more was thrown out. */
    const round = (a, much, s) => noise(Math.cos(a) * much + 40, Math.sin(a) * much + 40, seed + s);
    let thrown = 0, n = 0;
    for (let ring = 0; ring <= edge; ring++) for (const [i, k] of ringOf(ring)) {
      const d = Math.hypot(i, k), x = at.x + i, z = at.z + k;
      if (d > edge || !this.inside(x, z)) continue;
      const a = Math.atan2(k, i), wide = r * (0.9 + 0.2 * round(a, 1.7, 1));
      const top = topOf(dim, x, z);
      if (++n % 6 === 0) yield;
      if (!top) continue;
      if (!this.breaking) return;
      if (d <= wide) {
        const low = Math.round(base - deep + (deep + rim) * (d / wide) ** 2.2 + (noise(x / 4, z / 4, seed + 5) - 0.5) * 1.4);
        if (main && thrown < 14 + this.power * 4 && chance(0.12)) {
          const s = blockAt(dim, x, top.y, z), g = a + rnd(-0.4, 0.4), f = rnd(0.35, 0.9);
          if (s && !isWater(s.typeId) && fly(this, x, top.y + 1, z, s.typeId, Math.cos(g) * f, rnd(0.6, 1.15), Math.sin(g) * f)) thrown++;
        }
        while (!dig(this, x, z, low + 1, Math.max(top.y, low + 1))) yield WAIT;
        const what = this.floorOf(x, z, d / wide, seed);
        // Earth that was pushed up at the edge.
        for (let y = low; y > low - 6; y--) {
          const b = blockAt(dim, x, y, z);
          if (!b || classOf(b.typeId) === 9) break;
          const open = isOpen(b.typeId);
          if (!open && y < low) break;
          while (!put(dim, x, y, z, y === low ? what : "minecraft:coarse_dirt", this.touch, b) && this.breaking) yield WAIT;
          if (!open) break;
        }
      } else if (d <= wide * 1.6) {
        const g = groundY(dim, x, z);
        if (g === undefined || isWater(top.typeId)) continue;
        // Whatever stood here is gone, containers excepted.
        const s = blockAt(dim, x, g, z), floor = s && !isGround(s.typeId) && classOf(s.typeId) <= this.power ? at.y : g;
        if (top.y > floor) while (!dig(this, x, z, floor + 1, top.y)) yield WAIT;
        const h = Math.round(rim * (1 - (d - wide) / (wide * 0.6)) ** 1.3 * (0.55 + 0.9 * round(a, 4, 2)) * (0.8 + 0.4 * noise(x / 3, z / 3, seed + 3)));
        for (let j = 1; j <= h; j++) while (!this.pile(x, floor + j, z, seed)) yield WAIT;
        if (!h) this.scorch(x, floor, z, 0.95);
        if (chance(0.03)) ignite(this, x, floor + h + 1, z);
      } else {
        const fall = 1 - (d - wide * 1.6) / (edge - wide * 1.6 + 0.1), g = groundY(dim, x, z);
        if (g === undefined) continue;
        this.scorch(x, g, z, fall * (0.35 + 1.1 * round(a, 6, 4)));
        if (isLog(top.typeId) || isLeaves(top.typeId)) { if (chance(0.5 * fall)) ignite(this, x, top.y + 1, z); } else if (chance(0.03 * fall)) ignite(this, x, g + 1, z);
      }
    }
    yield* this.core(bottom, main ? 1 + r * 0.09 : 0.8, main);
    if (main) this.pit = { x: bottom.x + 0.5, y: bottom.y + 1, z: bottom.z + 0.5 };
  }
  /** The floor: black rock with glowing cracks in the middle, burnt earth and gravel further out. */
  floorOf(x, z, k, seed) {
    if (Math.abs(noise(x / 5, z / 5, seed + 7) - 0.5) < 0.055 * (1.25 - k)) return "minecraft:magma";
    const v = noise(x / 3.5, z / 3.5, seed + 9);
    if (k < 0.55 + 0.2 * v) return v < 0.62 ? "minecraft:blackstone" : "minecraft:basalt";
    return v < 0.6 ? "rdp:scorched_earth" : "minecraft:gravel";
  }
  scorch(x, y, z, share) {
    if (!chance(share)) return;
    const b = blockAt(this.dim, x, y, z);
    if (b && /grass_block|podzol|mycelium|dirt$|moss|dirt_path|grass_path|farmland/.test(b.typeId)) put(this.dim, x, y, z, "rdp:scorched_earth", this.touch, b);
  }
  pile(x, y, z, seed) {
    const b = blockAt(this.dim, x, y, z);
    if (!b || !isOpen(b.typeId) || isWater(b.typeId)) return true;
    const v = noise(x / 3, z / 3, seed + 13), what = chance(0.06) ? "minecraft:cobblestone" : v < 0.4 ? "minecraft:coarse_dirt" : v < 0.7 ? "rdp:scorched_earth" : "minecraft:gravel";
    return put(this.dim, x, y, z, what, this.touch, b) || !this.breaking;
  }
  /** Glowing rock with iron and rare ore. One in eight carries something alive. */
  *core(c, r, main) {
    const R = Math.ceil(r);
    for (let j = -R; j <= R; j++) for (let i = -R; i <= R; i++) for (let k = -R; k <= R; k++) {
      if (Math.hypot(i, j, k) > r + rnd(0.25) || c.y + j < -60) continue;
      const b = blockAt(this.dim, c.x + i, c.y + j, c.z + k);
      if (!b || classOf(b.typeId) === 9) continue;
      const what = chance(main ? 0.2 + this.power * 0.03 : 0.15) ? ore() : "rdp:hot_meteorite";
      while (this.breaking && !put(this.dim, b.x, b.y, b.z, what, this.touch, b)) yield WAIT;
    }
    if (!main || !settings.parasites || !chance(1 / this.cfg.eggs)) return;
    const top = topOf(this.dim, c.x, c.z);
    if (!top || !put(this.dim, c.x, top.y + 1, c.z, EGGS, this.touch)) return;
    const { dim } = this, at = { x: c.x, y: top.y + 1, z: c.z };
    system.runTimeout(() => { if (blockAt(dim, at.x, at.y, at.z)?.typeId === EGGS) hatchEggs(dim, at); }, this.cfg.eggHatch * 20);
  }

  feel(player, near) {
    if (this.part === "signs" || this.part === "build") {
      const k = this.part === "signs" ? this.k * 0.45 : 0.45 + this.k * 0.55;
      wantLoop(player, "rdp.meteor.far", k, this.pos);
      if (this.part === "build") wantShake(player, 0.35 * this.k * near);
      wantFog(player, "meteor", 0.08 + 0.14 * k);
      return;
    }
    const close = clamp(1.2 - flat(player.location, this.at) / (this.radius * 1.1));
    if (this.part === "peak" || this.part === "fade") wantFog(player, "meteor", close * (0.3 + this.power * 0.07) * (this.part === "peak" ? 1 - this.k * 0.4 : 0.6 * (1 - this.k)));
    if (this.pit) wantLoop(player, "rdp.fire.loop", 0.6 * clamp(1.1 - dist(player.location, this.pit) / 22) * (this.part === "after" ? 1 - this.k : 1), this.pit);
  }
}
