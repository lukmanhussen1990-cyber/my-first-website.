// TORNADO: a funnel comes down, wanders along a curved path, pulls everything in, spins it up and throws it out.
import { EntityDamageCause } from "@minecraft/server";
import { CROSS } from "../config.js";
import { Disaster } from "../core/disaster.js";
import { blockAt, isWater, topOf } from "../core/blocks.js";
import { fly } from "../core/debris.js";
import { dustOf, sound, spark } from "../core/fx.js";
import { coverOf, exposure, hurt, movable, push } from "../core/people.js";
import { wantFog, wantLoop, wantShake } from "../core/senses.js";
import { breakGlass, tear } from "../core/wreck.js";
import { TAU, chance, clamp, dist, flat, lerp, noise, pick, rnd, safe, smooth } from "../core/util.js";
import { biomeAt } from "../core/ground.js";
import { hasTime } from "../core/speed.js";
import { releaseLarvae } from "../parasite/larva.js";

/** Texture of the funnel by the ground it comes from: earth, sand, stone, white, red, dark. */
const TINTS = [[/water|ice|snow/, 3], [/red_sand|terracotta|clay/, 4], [/sand/, 1], [/stone|gravel|andesite|diorite|concrete|tuff/, 2], [/deepslate|basalt|blackstone|ash|charred|scorched/, 5]];

export class Tornado extends Disaster {
  *main() {
    const { cfg, i } = this;
    this.pos = { x: this.at.x + rnd(-5, 5), y: this.at.y + 1, z: this.at.z + rnd(-5, 5) };
    this.heading = rnd(TAU);
    this.seed = Math.floor(rnd(1e6));
    this.down = 0;
    this.tint = 0;
    this.water = false;
    this.calmness = 0; // 1 when the storm is over
    /** Who is in the air, since when, and who has been thrown out a moment ago. @type {Map<string, number>} */
    this.lifted = new Map();
    /** @type {Map<string, number>} */
    this.free = new Map();
    this.ground();

    yield* this.signs((k) => { if (k > 0.5) this.rain(); this.gusts(k * 0.6); }, cfg.build * 0.7);
    this.rain();
    if (this.power >= 2) biomeAt(this.dim, { x: this.pos.x, y: this.pos.y + 1, z: this.pos.z }, (land) => { this.swamp = land === "swamp"; });

    yield* this.phase("build", this.warn === "none" ? 3 : cfg.build, (k) => {
      this.down = smooth(0, 1, k);
      this.travel(0.35);
      this.draw();
      this.gusts(0.7);
      if (k > 0.72) this.reach(0.5);
      if (k > 0.8) this.skirt();
    });
    this.down = 1;
    if (this.swamp && chance(CROSS.tornadoLarvae)) releaseLarvae(this.dim, { x: this.pos.x, y: this.pos.y + 12, z: this.pos.z }, 2, { thrown: true });

    yield* this.phase("peak", cfg.peak[i], (k, n) => {
      this.travel(1);
      this.draw();
      this.reach(1);
      this.havoc(n);
      this.skirt();
    });

    yield* this.phase("fade", cfg.fade, (k) => {
      this.down = 1 - smooth(0, 1, k);
      this.travel(0.7);
      this.draw();
      this.reach(1 - k);
      this.calmness = k * 0.5;
    });
    if (this.funnel) this.drop(this.funnel);
    this.funnel = undefined;

    // Aftermath: what the funnel carried comes down again, then light rain, then silence.
    yield* this.phase("after", cfg.after, (k, n) => {
      this.calmness = 0.5 + k * 0.5;
      if (n % 9 === 0 && k < 0.6 && this.sample) {
        const p = this.somewhere();
        fly(this, Math.floor(p.x), Math.floor(this.at.y + rnd(22, 34)), Math.floor(p.z), pick(this.sample), rnd(-0.2, 0.2), -0.1, rnd(-0.2, 0.2));
      }
      if (k > 0.65) this.rain(false);
    });
  }

  somewhere() {
    const a = rnd(TAU), r = this.radius * 0.8 * Math.sqrt(rnd());
    return { x: this.at.x + Math.cos(a) * r, z: this.at.z + Math.sin(a) * r };
  }
  /** Height and colour of the ground under the funnel. */
  ground() {
    const { pos } = this, top = topOf(this.dim, Math.floor(pos.x), Math.floor(pos.z));
    if (!top) return;
    this.water = isWater(top.typeId);
    const y = this.water ? top.y : this.groundY(pos.x, pos.z) ?? top.y;
    pos.y = lerp(pos.y, y + 1, 0.3);
    this.under = this.water ? "minecraft:water" : blockAt(this.dim, Math.floor(pos.x), y, Math.floor(pos.z))?.typeId ?? "minecraft:dirt";
    this.tint = /** @type {number} */ (TINTS.find(([test]) => /** @type {RegExp} */ (test).test(this.under))?.[1] ?? 0);
  }
  /** Moves on along a curve and turns back before it leaves the area. */
  travel(k) {
    const { pos, at } = this, v = (this.cfg.speed[this.i] / 20) * k;
    this.heading += (noise(this.t / 70, 0, this.seed) - 0.5) * 0.16;
    const out = flat(pos, at), edge = this.radius * 0.7 - this.cfg.damage[this.i] * 0.5;
    if (out > edge) {
      const home = Math.atan2(at.z - pos.z, at.x - pos.x);
      let turn = ((home - this.heading + Math.PI * 3) % TAU) - Math.PI;
      if (turn < -Math.PI) turn += TAU;
      this.heading += clamp(turn, -1, 1) * 0.09 * clamp((out - edge) / 8, 0.3, 2);
    }
    pos.x += Math.cos(this.heading) * v;
    pos.z += Math.sin(this.heading) * v;
    if (this.t % 3 === 0) this.ground();
  }
  /** The funnel entity follows the path and gets its shape from three properties. */
  draw() {
    const { pos } = this;
    if (!this.funnel?.isValid) {
      this.funnel = this.spawn("rdp:tornado", pos);
      if (!this.funnel) return;
      safe(() => this.funnel.setProperty("rdp:power", this.power));
      this.lastDown = -1;
    }
    const e = this.funnel, p = e.location;
    if (dist(p, pos) > 3) safe(() => e.teleport(pos));
    else {
      const v = safe(() => e.getVelocity(), { x: 0, y: 0, z: 0 });
      push(e, clamp(pos.x - p.x, -0.6, 0.6) - v.x, clamp(pos.y - p.y, -0.4, 0.4) - v.y, clamp(pos.z - p.z, -0.6, 0.6) - v.z);
    }
    if (this.t % 2) return;
    if (Math.abs(this.down - this.lastDown) > 0.015) {
      this.lastDown = this.down;
      safe(() => e.setProperty("rdp:down", this.down));
    }
    if (this.tint !== this.lastTint) {
      this.lastTint = this.tint;
      safe(() => e.setProperty("rdp:tint", this.tint));
    }
  }
  /** Pulls in, spins, lifts and throws. "k" is the strength of the moment. */
  reach(k) {
    if (this.t % 2) return;
    const { cfg, i, pos } = this, pull = cfg.pull[i], core = cfg.core[i], cap = 8 + this.power * 2.6;
    for (const e of movable(this.dim, { x: pos.x, y: pos.y + 6, z: pos.z }, pull + 8)) {
      const l = e.location, dx = l.x - pos.x, dz = l.z - pos.z, d = Math.hypot(dx, dz) || 0.1, h = l.y - pos.y;
      if (d > pull || h < -5 || h > cfg.height) continue;
      if ((this.free.get(e.id) ?? 0) > this.t) continue;
      const player = e.typeId === "minecraft:player", mine = e.typeId === "rdp:debris";
      let s = k * (mine ? 1 : exposure(e));
      if (!s) continue;
      if (player && e.isFlying) s *= 0.4;
      const ux = dx / d, uz = dz / d, wide = core + Math.max(0, h) * 0.16 + 1.2;
      if (d < wide + 1.5) {
        // Inside the funnel: carried around in a circle and upwards.
        const v = safe(() => e.getVelocity(), { x: 0, y: 0, z: 0 });
        const spin = (0.62 + this.power * 0.07) * s, keep = clamp((d - wide * 0.72) * 0.16, -0.35, 0.35);
        push(e, (-uz * spin - ux * keep - v.x) * 0.45, (clamp(0.34 + this.power * 0.05 - h * 0.006, 0.12, 0.6) * s - v.y) * 0.5, (ux * spin - uz * keep - v.z) * 0.45);
        const up = (this.lifted.get(e.id) ?? 0) + 2;
        this.lifted.set(e.id, up);
        if (!mine && this.power >= 3 && up % 20 === 0) hurt(e, 1, EntityDamageCause.contact);
        if ((player ? h > cap : h > cap + 8) || up > (mine ? 190 : 110)) this.hurl(e, ux, uz, player);
      } else {
        // Around it: dragged towards the funnel, stronger the nearer it is.
        const near = (1 - (d - wide) / pull) ** 2, f = near * s * (player ? 0.17 : 0.12) * (0.75 + this.power * 0.1);
        push(e, (-ux * 0.85 - uz * 0.5) * f * 2, e.isOnGround && near > 0.55 ? 0.1 * s : 0, (-uz * 0.85 + ux * 0.5) * f * 2);
        this.lifted.delete(e.id);
      }
    }
    if (this.lifted.size > 200) this.lifted.clear();
  }
  /** Out of the funnel, high and far. */
  hurl(e, ux, uz, player) {
    const f = this.cfg.throwOut * rnd(0.8, 1.1);
    this.lifted.delete(e.id);
    this.free.set(e.id, this.t + 70);
    if (player) safe(() => e.applyKnockback({ x: (ux * 0.7 - uz * 0.7) * f * 1.6, z: (uz * 0.7 + ux * 0.7) * f * 1.6 }, 0.55));
    else push(e, (ux * 0.7 - uz * 0.7) * f, 0.35, (uz * 0.7 + ux * 0.7) * f);
  }
  /** Tears at the land and at buildings. */
  havoc(n) {
    const { cfg, i, pos } = this, r = cfg.damage[i], core = cfg.core[i];
    if (this.water) {
      if (n % 14 === 0) for (const f of safe(() => this.dim.getEntities({ location: pos, maxDistance: core + 6, families: ["fish"] }), [])) push(f, 0, 0.8, 0);
      return;
    }
    if (!this.breaking) return;
    for (let c = 0; c < cfg.columns[i] && hasTime(); c++) {
      const a = rnd(TAU), q = r * rnd() ** 0.62, x = Math.floor(pos.x + Math.cos(a) * q), z = Math.floor(pos.z + Math.sin(a) * q);
      if (!this.inside(x, z)) continue;
      const lift = 0.45 + rnd(0.25);
      tear(this, x, z, this.power, { x: -Math.sin(a) * 0.55, y: lift, z: Math.cos(a) * 0.55 }, { depth: q < core ? 5 : 3, scrape: q < core * 1.15 ? cfg.scour[i] : 0.01 });
    }
    if (n % 12 === 0) breakGlass(this, { x: Math.floor(pos.x - r), y: Math.floor(pos.y - 3), z: Math.floor(pos.z - r) }, { x: Math.floor(pos.x + r), y: Math.floor(pos.y + 14), z: Math.floor(pos.z + r) }, this.power === 1 ? 0.25 : 0.7);
    if (n % 40 === 0 && !this.water) {
      // Remembers what kinds of blocks flew, for the debris that comes down at the end.
      const top = topOf(this.dim, Math.floor(pos.x), Math.floor(pos.z))?.typeId;
      this.sample = ["minecraft:oak_leaves", "minecraft:oak_planks", "minecraft:oak_log", ...(top && !isWater(top) ? [top] : [])];
    }
  }
  /** Dust or spray around the foot. */
  skirt() {
    if (this.t % 3) return;
    const { pos } = this, core = this.cfg.core[this.i];
    if (this.water) spark(this.dim, "rdp:foam", { x: pos.x, y: pos.y + 0.4, z: pos.z }, { size: core * 0.8, power: 1.2 });
    else {
      const [r, g, b] = dustOf(this.under);
      spark(this.dim, "rdp:dust_ring", { x: pos.x, y: pos.y + 0.3, z: pos.z }, { r, g, b, size: core + 1.5 });
    }
  }
  /** Leaves, dust and hail fly past before the funnel is there. */
  gusts(k) {
    if (this.t % 7) return;
    const wind = { x: Math.cos(this.heading), z: Math.sin(this.heading) };
    for (const p of this.crowd.slice(0, 3)) {
      if (coverOf(p) >= 2) {
        if (k > 0.3 && this.t % 14 === 0) sound(this.dim, "rdp.hail.roof", { x: p.location.x, y: p.location.y + 4, z: p.location.z }, 0.7 * k + 0.2, rnd(0.9, 1.1));
        continue;
      }
      const l = p.location;
      spark(this.dim, "rdp:leaves", { x: l.x - wind.x * 9, y: l.y + 2, z: l.z - wind.z * 9 }, { dx: wind.x, dz: wind.z, k: 0.4 + k });
      if (k > 0.3) spark(this.dim, "rdp:hail", { x: l.x, y: l.y + 8, z: l.z }, { k });
    }
  }

  feel(player, near) {
    const k = this.part === "signs" ? this.k * 0.7 : 1 - this.calmness;
    const under = coverOf(player) === 3 ? 0.25 : 1;
    wantFog(player, "tornado", (0.25 + this.power * 0.08) * k * near * under + 0.05 * k);
    wantLoop(player, "rdp.wind.loop", 0.75 * k * near * under, undefined, 0.95);
    if (!this.funnel) return;
    const d = dist(player.location, { x: this.pos.x, y: player.location.y, z: this.pos.z }), from = { x: this.pos.x, y: player.location.y + 3, z: this.pos.z };
    const loud = this.down * (1 - this.calmness);
    wantLoop(player, "rdp.tornado.far", loud * clamp(1.1 - d / 110, 0, 0.85), from);
    wantLoop(player, "rdp.tornado.close", loud * clamp(1.25 - d / 26), from, 1 - this.power * 0.02);
    wantShake(player, loud * clamp(1 - d / (this.cfg.pull[this.i] + 6)) * (0.18 + this.power * 0.07) * (under < 1 ? 0.4 : 1));
  }
}
