// BLIZZARD: white-out, howling wind, snow that drifts against walls, water that freezes, and cold that creeps into the body.
import { BlockVolume, EntityDamageCause } from "@minecraft/server";
import { Disaster } from "../core/disaster.js";
import { HeightMap, biomeAt } from "../core/ground.js";
import { isLeaves, isWater, put, topOf } from "../core/blocks.js";
import { boom, spark } from "../core/fx.js";
import { SNOW, pile, windStops } from "../core/layers.js";
import { blow, closed, coverOf, exposure, hurt, leatherOf, mortal } from "../core/people.js";
import { HUD, bar, hide, show } from "../core/hud.js";
import { jolt, wantFog, wantLoop, wantShake } from "../core/senses.js";
import { hasTime } from "../core/speed.js";
import { tear } from "../core/wreck.js";
import { TAU, angle, chance, clamp, irnd, noise, rnd, safe, tr } from "../core/util.js";
import { killBy } from "../parasite/infection.js";
import { VIEW } from "./sandstorm.js";

const HOT = ["fire", "soul_fire", "campfire", "soul_campfire", "lava", "flowing_lava", "magma", "lit_furnace", "lit_blast_furnace", "lit_smoker"].map((n) => "minecraft:" + n).concat("rdp:wildfire", "rdp:lava_crust", "rdp:hot_meteorite");

export class Blizzard extends Disaster {
  get span() { return [this.at.y - 8, this.at.y + 34]; }

  *main() {
    const { cfg, i, at } = this;
    this.wind = angle(rnd(TAU));
    this.seed = irnd(1, 1e6);
    this.level = 0;
    /** Body warmth of everybody, 100 to 0, and until when somebody is wet. @type {Map<string, {warm: number, wet: number, cosy: number}>} */
    this.bodies = new Map();
    this.map = new HeightMap(this.dim, at.x, at.z, this.radius);
    this.job(this.map.measure(), 3);
    // In cold land the game lets it snow by itself, too.
    biomeAt(this.dim, { x: at.x, y: at.y + 2, z: at.z }, (land) => { if (land === "cold" && !this.done && this.part !== "after") this.rain(); });

    yield* this.signs((k) => { this.level = 0.3 * k; this.gusts(); }, 2);
    boom(this.dim, at, { near: "rdp.blizzard.start", reach: 140, delay: 0 });
    yield* this.phase("build", cfg.build, (k) => { this.level = 0.3 + 0.7 * k; this.gusts(); this.snow(k); this.freeze(); });
    yield* this.phase("peak", cfg.peak[i], () => { this.level = 1; this.gusts(); this.snow(1); this.freeze(); });
    this.rain(false);
    yield* this.phase("fade", cfg.fade, (k) => { this.level = 1 - k * 0.9; this.gusts(); this.snow(0.6 * (1 - k)); this.freeze(); });
    yield* this.phase("after", cfg.after, (k) => { this.level = 0.1 * (1 - k); this.freeze(); });
  }
  finish() { for (const p of this.dim.getPlayers()) hide(p, "cold"); }

  gusts() {
    const g = this.level * (0.6 + 0.7 * noise(this.t / 34, 2, this.seed)), { wind } = this;
    this.gust = g;
    if (this.t % 4 === 0 && g > 0.12) blow(this.dim, this.at, this.radius + 6, wind, g * (0.005 + this.power * 0.0032), 4);
    if (this.t % 4 === 1) for (const p of this.crowd.slice(0, 3)) {
      if (coverOf(p) >= 2) continue;
      const l = p.location;
      spark(this.dim, "rdp:snow", { x: l.x - wind.x * 6 + rnd(-2, 2), y: l.y + 2.5, z: l.z - wind.z * 6 + rnd(-2, 2) }, { dx: wind.x, dz: wind.z, k: g });
    }
    if (this.t % 40 === 20) this.numb();
  }
  /** The parasite is a warm-blooded guest: cold makes larvae and worms slow. */
  numb() {
    for (const e of safe(() => this.dim.getEntities({ location: this.at, maxDistance: this.radius + 8, families: ["rdp_parasite"] }), [])) safe(() => e.addEffect("slowness", 60, { amplifier: this.power >= 3 ? 3 : 2, showParticles: false }));
  }

  /** Snow grows, drifts against walls and covers trees. Water freezes from the shore. */
  snow(k) {
    if (!this.breaking) return;
    const { cfg, i, at, map, wind, power } = this, n = Math.ceil(cfg.layers[i] * k);
    for (let j = 0; j < n && hasTime(); j++) {
      const a = rnd(TAU), r = this.radius * Math.sqrt(rnd()), x = Math.floor(at.x + Math.cos(a) * r), z = Math.floor(at.z + Math.sin(a) * r);
      if (power >= 4 && j === 0 && this.t % 6 === 0) { tear(this, x, z, power - 3, { x: wind.x * 0.5, y: 0.2, z: wind.z * 0.5 }, { depth: 1, share: 0.1 }); continue; }
      const top = topOf(this.dim, x, z);
      if (!top) continue;
      if (isWater(top.typeId)) { if (chance(0.5)) this.ice(x, top.y, z, top); continue; }
      const wall = !isLeaves(top.typeId) && windStops(map, x, z, wind);
      pile(this, x, z, SNOW, wall ? 7 : 2 + power, wall ? Math.ceil(power / 2) : 0);
      if (wall) for (let m = 0; m < 2; m++) pile(this, x, z, SNOW, 7, Math.ceil(power / 2));
    }
  }
  ice(x, y, z, b) { put(this.dim, x, y, z, "minecraft:ice", this.touch, b); }

  // ------------------------------------------------------------ body warmth
  freeze() {
    if (this.t % 20) return;
    const { cfg, i } = this;
    for (const p of this.crowd) {
      if (!mortal(p)) continue;
      let b = this.bodies.get(p.id);
      if (!b) this.bodies.set(p.id, (b = { warm: cfg.warmth, wet: 0, cosy: 0 }));
      if (p.isInWater) b.wet = this.t + 240;
      const heat = this.heatNear(p), room = coverOf(p) === 3 || closed(p) >= 0.85, out = exposure(p, this.wind);
      if (heat || room) b.warm += cfg.warm * (heat && room ? 1.5 : 1);
      else b.warm -= cfg.cold[i] * this.level * (0.35 + 0.65 * out) * (b.wet > this.t ? cfg.wet : 1) * (1 - cfg.leather * leatherOf(p));
      b.warm = clamp(b.warm, 0, cfg.warmth);
      this.shiver(p, b.warm / cfg.warmth);
    }
  }
  /** What the cold does, step by step. */
  shiver(p, k) {
    if (k >= 0.98) { hide(p, "cold"); return; }
    if (k < 0.3) show(p, "cold", tr("rdp.cold.low", bar(k)), HUD.danger, 1.6);
    else show(p, "cold", tr("rdp.cold.warmth", bar(k)), HUD.body, 1.6);
    if (k < 0.5) safe(() => p.addEffect("slowness", 40, { amplifier: k < 0.2 ? 1 : 0, showParticles: false }));
    if (k < 0.3) { jolt(p, 0.12, 0.5); safe(() => p.addEffect("mining_fatigue", 40, { amplifier: 0, showParticles: false })); }
    if (k > 0) return;
    // At zero I freeze, one heart after the other.
    if (p.getComponent("minecraft:health").currentValue <= 1.5) { if (killBy(p, "rdp.death.frozen")) { this.bodies.delete(p.id); return; } }
    hurt(p, 1, EntityDamageCause.override);
  }
  heatNear(p) {
    const { x, y, z } = p.location, a = { x: Math.floor(x) - 4, y: Math.floor(y) - 2, z: Math.floor(z) - 4 };
    return safe(() => this.dim.containsBlock(new BlockVolume(a, { x: a.x + 8, y: a.y + 5, z: a.z + 8 }), { includeTypes: HOT }, true), false);
  }

  feel(player, near) {
    const cover = coverOf(player), k = cover === 3 ? 0.08 : cover === 2 ? 0.42 : 1, g = this.gust ?? 0;
    wantFog(player, "blizzard", VIEW[this.i] * this.level * clamp(near * 1.6) * (cover === 3 ? 0.08 : cover === 2 ? 0.45 : 1));
    wantLoop(player, this.part === "signs" ? "rdp.blizzard.far" : "rdp.blizzard.loop", (0.35 + this.power * 0.08 + g * 0.3) * Math.min(1, this.level + 0.25) * near * k);
    if (cover < 2) wantShake(player, 0.04 * this.power * g);
  }
}
