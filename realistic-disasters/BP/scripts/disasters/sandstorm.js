// SANDSTORM: a high brown wall of dust comes closer and swallows everything. Wind pushes, sand piles up, eyes and lungs burn.
import { EntityDamageCause } from "@minecraft/server";
import { Disaster } from "../core/disaster.js";
import { HeightMap } from "../core/ground.js";
import { boom, sound, spark } from "../core/fx.js";
import { SAND, pile, windStops } from "../core/layers.js";
import { blow, coverOf, exposure, headgear, hurt, masked, mortal } from "../core/people.js";
import { wearMask } from "../core/mask.js";
import { HUD, show } from "../core/hud.js";
import { wantFog, wantLoop, wantShake } from "../core/senses.js";
import { hasTime } from "../core/speed.js";
import { steer } from "../core/cleanup.js";
import { tear } from "../core/wreck.js";
import { TAU, angle, clamp, irnd, lerp, noise, rnd, safe, smooth, tr } from "../core/util.js";

/** Fog thickness that belongs to a view of 24, 16, 10, 7 and 5 blocks. */
export const VIEW = [0.5, 0.6, 0.8, 0.9, 1];

export class Sandstorm extends Disaster {
  get span() { return [this.at.y - 8, this.at.y + 34]; }

  *main() {
    const { cfg, i, radius } = this;
    this.wind = angle(rnd(TAU));
    this.seed = irnd(1, 1e6);
    /** How far the wall has come along the wind; 0 is the middle. Whoever is behind it is in the storm. */
    this.front = -radius - 12;
    this.level = 0;
    /** Seconds without protection. @type {Map<string, number>} */
    this.dusty = new Map();
    this.map = new HeightMap(this.dim, this.at.x, this.at.z, radius);
    this.job(this.map.measure(), 3);

    // It stands on the horizon and comes closer.
    yield* this.signs((k) => { this.front = lerp(-radius - 12, -radius * 0.72, k); this.wall(smooth(0, 0.5, k)); this.gusts(0.25 + k * 0.4); }, 1);
    boom(this.dim, { x: this.at.x + this.wind.x * this.front, y: this.at.y + 4, z: this.at.z + this.wind.z * this.front }, { near: "rdp.sand.start", reach: 160, delay: 0 });
    const from = this.front;
    yield* this.phase("build", cfg.build, (k) => {
      this.front = lerp(from, radius + 14, k);
      this.level = clamp(k * 1.4);
      this.wall(1 - smooth(0.8, 1, k));
      this.gusts(0.7 + k * 0.3);
      this.drift(k);
    });
    this.drop(this.dust);
    this.dust = undefined;
    yield* this.phase("peak", cfg.peak[i], () => { this.level = 1; this.gusts(1); this.drift(1); this.sting(); });
    yield* this.phase("fade", cfg.fade, (k) => { this.level = 1 - k; this.gusts(1 - k); this.drift((1 - k) * 0.5); if (k < 0.6) this.sting(); });
    this.level = 0;
    yield* this.phase("after", cfg.after);
  }

  /** The wall of dust: one entity as wide as the storm. */
  wall(rise) {
    const { at, wind, front } = this, x = at.x + 0.5 + wind.x * front, z = at.z + 0.5 + wind.z * front;
    if (this.t % 10 === 0 || this.wallY === undefined) this.wallY = this.groundY(x, z) ?? this.wallY ?? at.y;
    const to = { x, y: (this.wallY ?? at.y) - 1, z };
    if (!this.dust?.isValid) {
      this.dust = this.spawn("rdp:dust_wall", to);
      if (!this.dust) return;
      safe(() => this.dust.setProperty("rdp:power", this.power));
      safe(() => this.dust.setRotation({ x: 0, y: (Math.atan2(-wind.x, wind.z) * 360) / TAU }));
    }
    steer(this.dust, to, 6);
    if (this.t % 3 === 0) safe(() => this.dust.setProperty("rdp:rise", clamp(rise)));
    // Dust rolls along at its foot.
    if (this.t % 3) return;
    const side = rnd(-1, 1) * 26, p = { x: x - wind.z * side, y: (this.wallY ?? at.y) + rnd(1, 3), z: z + wind.x * side };
    spark(this.dim, "rdp:puff", p, { r: 0.72, g: 0.55, b: 0.34, size: 2 + this.power * 0.4 });
  }
  /** Is somebody already behind the wall? 0 to 1. */
  within(p) { return smooth(-4, 5, this.front - ((p.x - this.at.x) * this.wind.x + (p.z - this.at.z) * this.wind.z)); }

  gusts(k) {
    const g = k * (0.65 + 0.6 * noise(this.t / 30, 1, this.seed));
    this.gust = g;
    if (this.t % 4 === 0 && g > 0.1) {
      const f = this.cfg.push[this.i] * g * (this.level > 0.2 ? 1 : 0.35);
      blow(this.dim, this.at, this.radius + 6, this.wind, f, 4);
    }
    if (this.t % 4) return;
    const { wind } = this;
    for (const p of this.crowd.slice(0, 3)) {
      if (coverOf(p) >= 2) continue;
      const l = p.location, k2 = Math.max(this.level * this.within(l), 0.12 * g);
      spark(this.dim, "rdp:sand", { x: l.x - wind.x * 7 + rnd(-2, 2), y: l.y + 1.5, z: l.z - wind.z * 7 + rnd(-2, 2) }, { dx: wind.x, dz: wind.z, k: k2, r: 0.8, g: 0.64, b: 0.42 });
    }
  }
  /** Sand settles everywhere, most of it in front of and behind walls. The wind tears off what is loose. */
  drift(k) {
    if (!this.breaking) return;
    const { cfg, i, at, map, wind, power } = this, n = Math.ceil(cfg.layers[i] * k);
    for (let j = 0; j < n && hasTime(); j++) {
      const a = rnd(TAU), r = this.radius * Math.sqrt(rnd()), x = Math.floor(at.x + Math.cos(a) * r), z = Math.floor(at.z + Math.sin(a) * r);
      if ((x - at.x) * wind.x + (z - at.z) * wind.z > this.front) continue;
      if (power >= 3 && j === 0 && this.t % 3 === 0) { tear(this, x, z, Math.min(3, power - 2), { x: wind.x * 0.6, y: 0.25, z: wind.z * 0.6 }, { depth: 1, share: 0.15 }); continue; }
      const wall = windStops(map, x, z, wind);
      pile(this, x, z, SAND, wall ? 7 : 1 + Math.ceil(power * 0.7), wall && power >= 3 ? power - 2 : 0);
      // Next to a wall it grows three times as fast.
      if (wall) for (let m = 0; m < 2; m++) pile(this, x, z, SAND, 7, power >= 3 ? power - 2 : 0);
    }
  }

  /** Without a helmet or a gas mask it gets into eyes and lungs. */
  sting() {
    if (this.t % 20) return;
    for (const p of this.crowd) {
      if (!mortal(p)) continue;
      const k = exposure(p, this.wind) * this.level * this.within(p.location);
      if (k < 0.35) { this.dusty.set(p.id, Math.max(0, (this.dusty.get(p.id) ?? 0) - 2)); continue; }
      if (headgear(p)) { if (masked(p)) wearMask(p, 0, 20); continue; }
      const n = (this.dusty.get(p.id) ?? this.cfg.hurtEvery - 2) + 1;
      this.dusty.set(p.id, n % this.cfg.hurtEvery);
      safe(() => p.addEffect("slowness", 50, { amplifier: this.power >= 4 ? 1 : 0, showParticles: false }));
      if (n < this.cfg.hurtEvery) continue;
      safe(() => p.addEffect("blindness", 34, { amplifier: 0, showParticles: false }));
      hurt(p, this.power >= 4 ? 2 : 1, EntityDamageCause.override);
      sound(this.dim, "rdp.body.cough", p.location, 0.8, rnd(0.95, 1.1));
      show(p, "sand", tr("rdp.sand.eyes"), HUD.danger, 2.5);
    }
  }

  feel(player, near) {
    const l = player.location, inn = this.within(l), out = exposure(player, this.wind), cover = coverOf(player), k = cover === 3 ? 0.1 : cover === 2 ? 0.45 : 1;
    const thick = VIEW[this.i] * this.level * inn;
    wantFog(player, "sandstorm", Math.max(thick, 0.1 * clamp(this.gust ?? 0)) * clamp(near * 1.6) * (cover === 3 ? 0.1 : cover === 2 ? 0.5 : 1));
    if (this.part === "signs" || (this.part === "build" && inn < 0.5)) wantLoop(player, "rdp.sand.far", (0.3 + 0.7 * this.k) * k, { x: this.at.x + this.wind.x * this.front, y: l.y, z: this.at.z + this.wind.z * this.front });
    if (this.level * inn > 0.05) wantLoop(player, "rdp.sand.loop", (0.45 + this.power * 0.11) * this.level * inn * near * k);
    if (out > 0.5) wantShake(player, 0.05 * this.power * this.level * inn * (this.gust ?? 0));
  }
}
