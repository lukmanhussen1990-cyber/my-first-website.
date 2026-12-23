// HURRICANE: rain bands, the eye wall, a calm eye with sunshine, then the second wall with wind from the other side. The sea rises.
import { Disaster } from "../core/disaster.js";

import { HeightMap } from "../core/ground.js";
import { job } from "../core/jobs.js";
import { boom, sound, spark } from "../core/fx.js";
import { blow, coverOf, exposure, movable, push } from "../core/people.js";
import { wantFog, wantLoop, wantShake } from "../core/senses.js";
import { hasTime } from "../core/speed.js";
import { breakGlass, tear } from "../core/wreck.js";
import { TAU, angle, chance, clamp, irnd, lerp, noise, pick, rnd, smooth } from "../core/util.js";
import { Water, leaveMud } from "./water.js";

export class Hurricane extends Disaster {
  get span() { return [this.at.y - 12, this.at.y + 36]; }

  *main() {
    const { cfg, i, at } = this, half = Math.min(34, Math.floor(this.radius * 0.71));
    this.heading = rnd(TAU);
    this.seed = irnd(1, 1e6);
    /** 0 to 1: strength of the wind right now. "sky" is the darkness. */
    this.level = 0;
    this.sky = 0;
    this.turn(0);
    this.map = new HeightMap(this.dim, at.x, at.z, half + 3, true);
    this.job(this.map.measure(), 3);

    yield* this.signs((k) => { this.level = 0.3 * k; this.sky = k * 0.6; if (k > 0.5) this.rain(); this.gusts(); });
    this.rain();
    // Rain bands: gusts that come and go, each one a little stronger.
    yield* this.phase("build", this.warn === "none" ? cfg.bands / 3 : cfg.bands, (k) => {
      const band = 0.5 + 0.5 * Math.sin(k * TAU * 3 - 1.5);
      this.sky = 0.6 + k * 0.3;
      this.level = (0.25 + 0.3 * k) * (0.45 + 0.55 * band);
      this.turn(k * 0.25);
      this.gusts();
      this.havoc(this.level * 0.7);
    });
    this.tide(1);
    boom(this.dim, at, { near: "rdp.hurricane.start", reach: 180, delay: 0 });
    yield* this.phase("peak", cfg.wall, (k) => { this.storm(k, 0.25 + k * 0.3); });

    // The eye: the wind dies, the sun comes out. Then it hits from the opposite side.
    this.rain(false);
    yield* this.phase("eye", cfg.eye, (k) => {
      const e = 1 - smooth(0, 0.16, k) + smooth(0.86, 1, k);
      this.level = 0.9 * e;
      this.sky = clamp(e);
      this.gusts();
    });
    this.heading += Math.PI;
    this.rain();
    boom(this.dim, at, { near: "rdp.hurricane.start", reach: 180, delay: 0, pitch: 0.92 });
    this.tide(cfg.surge[i]);
    yield* this.phase("wall2", cfg.wall2, (k) => { this.storm(k, k * 0.3); });

    this.ebb();
    yield* this.phase("fade", cfg.fade, (k) => { this.level = lerp(0.8, 0.15, k); this.sky = 1 - k * 0.6; this.gusts(); this.havoc(this.level * 0.5); });
    this.rain(false);
    for (let n = 0; this.water?.wet && n < 1600; n++) yield;
    yield* this.phase("after", cfg.after, (k) => { this.level = 0.15 * (1 - k); this.sky = 0.4 * (1 - k); this.gusts(); });
  }
  finish(stopped) { if (stopped && this.water?.wet) job(this.water.drain(0), "repair"); }
  flooded(p) { return !!this.water?.at(p); }

  storm(k, turned) {
    this.level = 0.88 + 0.12 * Math.sin(k * 40);
    this.sky = 1;
    this.turn(turned);
    this.gusts();
    this.havoc(1);
    this.current();
    if (this.water && this.t % 40 === 0 && this.breaking) this.water.tryDoors(12);
  }
  turn(a) { this.wind = angle(this.heading + a); }

  // ------------------------------------------------------------ wind
  gusts() {
    const g = this.level * (0.72 + 0.45 * noise(this.t / 28, 4, this.seed)), { wind } = this;
    this.gust = g;
    if (this.t % 4 === 0 && g > 0.06) blow(this.dim, this.at, this.radius + 6, wind, this.cfg.push[this.i] * g, 4);
    for (const p of this.crowd.slice(0, 3)) {
      if (coverOf(p) >= 2) continue;
      const l = p.location;
      // Rain that flies sideways, leaves and spray.
      if (this.sky > 0.4 && g > 0.1 && this.t % 4 === 1) spark(this.dim, "rdp:rain", { x: l.x - wind.x * 7, y: l.y + 5, z: l.z - wind.z * 7 }, { dx: wind.x * g * 1.3, dz: wind.z * g * 1.3, k: g });
      if (g > 0.25 && this.t % 11 === 0) spark(this.dim, "rdp:leaves", { x: l.x - wind.x * 9, y: l.y + 2, z: l.z - wind.z * 9 }, { dx: wind.x, dz: wind.z, k: g });
    }
  }
  /** Roofs peel off piece by piece from the side of the wind, trees lose their leaves, glass breaks. */
  havoc(k) {
    if (!this.breaking || k < 0.15 || !this.map.ready) return;
    const { cfg, i, map, wind, power, at } = this, n = Math.ceil(cfg.columns[i] * k), f = { x: wind.x * (0.4 + power * 0.09), y: 0.22 + power * 0.04, z: wind.z * (0.4 + power * 0.09) };
    for (let j = 0; j < n && hasTime(); j++) {
      // Roofs go piece by piece: the stronger the storm, the more often it pulls at them.
      const roof = j % 3 === 0 && map.built.length > 0 && this.t % (6 - i) === 0, tree = !roof && j % 3 === 1 && map.trees.length > 0;
      let x, z;
      if (roof) [x, z] = pick(map.built);
      else if (tree) [x, z] = pick(map.trees);
      else { const a = rnd(TAU), r = this.radius * Math.sqrt(rnd()); x = Math.floor(at.x + Math.cos(a) * r); z = Math.floor(at.z + Math.sin(a) * r); }
      if (!this.inside(x, z)) continue;
      // The wind gets under an edge that stands free; the middle of a roof holds longer.
      if (roof && map.highest(Math.floor(x - wind.x * 1.4), Math.floor(z - wind.z * 1.4)) >= map.highest(x, z) && !chance(0.12)) continue;
      // Trees lose their leaves; most trunks stay.
      const b = tear(this, x, z, Math.max(1, Math.round(power * (0.6 + 0.4 * k)) - (roof ? 0 : 1)), f, { depth: tree ? 2 : 1, share: roof ? 0.3 : 0.12, equal: 0.05 });
      if (roof && b) { const h = map.index(x, z); if (h >= 0) map.top[h] = b.y; if (this.t % 30 === 0) sound(this.dim, "dig.wood", { x, y: b.y, z }, 0.9, rnd(0.5, 0.8)); }
    }
    if (this.t % 50 === 0 && power >= 2) for (const p of this.crowd.slice(0, 2)) {
      const l = p.location, x = Math.floor(l.x + rnd(-14, 6)), z = Math.floor(l.z + rnd(-14, 6)), y = Math.floor(l.y);
      breakGlass(this, { x, y: y - 3, z }, { x: x + 8, y: y + 7, z: z + 8 }, 0.1 * power * k, 3);
    }
  }

  // ------------------------------------------------------------ the sea rises
  /** Lets the sea rise to a height above normal, if there is a sea in the area. */
  tide(goal) {
    const { map, at, cfg, i } = this;
    if (!this.breaking || !map.ready) return;
    if (!this.water) {
      const h = new Map();
      for (const y of map.sea) if (y !== -999) h.set(y, (h.get(y) ?? 0) + 1);
      const most = [...h].sort((a, b) => b[1] - a[1])[0];
      if (!most || most[1] < 150) return; // no coast
      this.sea = most[0];
      const half = Math.min(34, Math.floor(this.radius * 0.71));
      this.water = new Water(this, map, (y) => {
        const r = Math.max(8, half - Math.round(Math.max(0, y - this.sea - 1) * 2));
        return [at.x - r, at.z - r, at.x + r, at.z + r];
      }, this.sea - 2, this.sea + cfg.surge[i]);
      this.risen = 0;
    }
    const w = this.water;
    this.job((function* (d) {
      while (d.risen < goal) {
        d.risen++;
        yield* w.rise(d.sea + d.risen, d.coast(d.sea + d.risen, d.risen === 1), 45);
        yield 160;
      }
    })(this));
  }
  /** Over the open sea the water rises by itself. */
  *coast(y, first) {
    const { map, sea } = this;
    if (first) for (let n = 0; n < map.sea.length; n++) if (map.sea[n] === sea) yield { x: map.cx - map.r + (n % map.w), y, z: map.cz - map.r + Math.floor(n / map.w) };
  }
  ebb() {
    const w = this.water;
    if (!w?.wet) return;
    const under = w.rows(this.sea + 1);
    this.job((function* (d) { yield* w.drain(30); yield* leaveMud(d, under.filter((_, n) => n % 2 === 0), true); })(this));
  }
  /** Waves and wind push whoever is in the water. */
  current() {
    if (this.t % 4 || !this.water?.wet) return;
    for (const e of movable(this.dim, { x: this.at.x, y: this.sea + 2, z: this.at.z }, this.radius)) {
      if (!this.water.at(e.location)) continue;
      push(e, this.wind.x * this.cfg.push[this.i] * 5, 0, this.wind.z * this.cfg.push[this.i] * 5);
      if (this.t % 20 === 0) spark(this.dim, "rdp:foam", { x: e.location.x, y: this.sea + this.risen + 1, z: e.location.z }, { size: 1, power: 0.6 });
    }
  }

  feel(player, near) {
    const cover = coverOf(player), k = cover === 3 ? 0.12 : cover === 2 ? 0.45 : 1, g = this.gust ?? 0, { sky, power, level } = this;
    wantFog(player, "hurricane", (0.18 + power * 0.1) * (0.35 * sky + 0.65 * level) * near * (cover === 3 ? 0.15 : cover === 2 ? 0.6 : 1));
    if (this.part === "eye" && level < 0.3) { wantLoop(player, "rdp.hurricane.eye", 0.5 * near * k); return; }
    wantLoop(player, this.part === "signs" || level < 0.3 ? "rdp.hurricane.far" : "rdp.hurricane.loop", (0.3 + level * (0.35 + power * 0.07) + g * 0.1) * near * k);
    if (sky > 0.4) wantLoop(player, "rdp.rain.loop", (0.3 + power * 0.09) * sky * near * (cover >= 2 ? 0.5 : 1) * (cover === 3 ? 0.2 : 1));
    if (cover < 2) wantShake(player, 0.045 * power * g * exposure(player, this.wind));
    else if (cover === 2 && level > 0.7 && this.t % 90 === 0) sound(this.dim, "rdp.hurricane.creak", player.location, 0.4 + power * 0.08, rnd(0.85, 1.1));
  }
}
