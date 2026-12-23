// FLASH FLOOD: heavy rain, then the water rises block by block from the lowest ground, runs through every opening, and leaves mud.
import { CROSS } from "../config.js";
import { Disaster } from "../core/disaster.js";
import { HeightMap } from "../core/ground.js";
import { job } from "../core/jobs.js";
import { spark } from "../core/fx.js";
import { coverOf, movable, push } from "../core/people.js";
import { settings } from "../core/settings.js";
import { wantFog, wantLoop, wantShake } from "../core/senses.js";
import { TAU, clamp, irnd, noise, pick, rnd } from "../core/util.js";
import { releaseLarvae } from "../parasite/larva.js";
import { Water, leaveMud } from "./water.js";

export class FlashFlood extends Disaster {
  get span() { return [this.at.y - 16, this.at.y + 16]; }
  static whyNot(dim, at) {
    // Over the open sea there is nothing to flood.
    let land = 0;
    const map = new HeightMap(dim, at.x, at.z, 24);
    for (let x = -24; x <= 24; x += 8) for (let z = -24; z <= 24; z += 8) { map.look(at.x + x, at.z + z); if (map.water(at.x + x, at.z + z) === -999 && map.ground(at.x + x, at.z + z) !== -999) land++; }
    return land < 6 ? { translate: "rdp.no.land" } : undefined;
  }

  *main() {
    const { cfg, i } = this, depth = cfg.depth[i], step = cfg.rise[i], half = Math.min(34, Math.floor(this.radius * 0.71));
    this.map = new HeightMap(this.dim, this.at.x, this.at.z, half + 3, true);
    this.job(this.map.measure());
    this.wet = 0;
    this.flow = rnd(TAU);
    this.seed = irnd(1, 1e6);
    this.base = this.level = this.at.y;

    yield* this.signs((k) => { this.wet = k; if (k > 0.15) this.rain(); this.streaks(k); });
    this.rain();
    this.wet = 1;
    this.part = "build";
    for (let n = 0; !this.map.ready && n < 200; n++) yield;
    // The flood starts in the valley: at the river if there is one, otherwise on the lowest ground.
    this.base = this.level = this.lowest();
    this.water = new Water(this, this.map, (y) => {
      const r = Math.max(8, half - Math.round(Math.max(0, y - this.base - 1) * 1.6));
      return [this.at.x - r, this.at.z - r, this.at.x + r, this.at.z + r];
    }, this.base - 9, this.base + depth);

    // One layer after the other.
    for (let n = 1; n <= depth; n++) {
      const level = this.base + n;
      if (this.breaking) this.job(this.water.rise(level, this.seeds(level, n === 1), Math.max(24, Math.ceil(this.map.count / (step * 20 * 0.6)))));
      yield* this.phase("build", step, (k) => {
        this.level = level - 1 + k;
        this.streaks(1);
        this.current();
        if (this.t % 20 === 0 && this.breaking) this.water.tryDoors(cfg.doors);
      });
    }
    yield* this.phase("peak", cfg.hold, (k) => {
      this.streaks(1 - k * 0.5);
      this.current();
      if (this.t % 20 === 0 && this.breaking) this.water.tryDoors(cfg.doors);
    });
    this.rain(false);

    // It drains slowly and leaves mud.
    let drained = false;
    const columns = this.water.columns(this.base + 1), pause = Math.max(4, (cfg.drain * 20) / Math.max(1, this.water.layers) - 20);
    this.job((function* (d) { yield* d.water.drain(pause); yield* leaveMud(d, columns); drained = true; })(this));
    yield* this.phase("fade", cfg.drain, (k) => { this.wet = 1 - k; this.level = this.base + depth * (1 - k); this.current(0.6); });
    for (let n = 0; !drained && n < 2400; n++) yield;
    if (columns.length && settings.parasites) this.leaveLarvae(columns);
    yield* this.phase("after", cfg.after, () => { this.wet = 0; });
  }
  finish(stopped) {
    if (stopped && this.water?.wet) job(this.water.drain(0), "repair");
  }
  /** For everything that wants to know whether somebody swims in the flood. */
  flooded(p) { return !!this.water?.at(p); }

  lowest() {
    const { map } = this, low = map.low(0.08) ?? this.at.y;
    if (map.wet < 24) return low;
    // The surface of the river, when it lies about as low as the lowest land.
    const h = new Map();
    for (const y of map.sea) if (y !== -999) h.set(y, (h.get(y) ?? 0) + 1);
    const river = [...h].sort((a, b) => b[1] - a[1])[0][0];
    return river >= low - 3 ? Math.min(river, low + 2) : low;
  }
  /** Low places under the open sky, where the rain collects: the lowest first. Later only what the new layer reaches for the first time. */
  *seeds(level, first) {
    const low = first ? [...this.map.heights.keys()].filter((y) => y < level).sort((a, b) => a - b) : [level - 1];
    for (const y of low) for (const [x, z] of this.map.heights.get(y) ?? []) yield { x, y: level, z };
  }

  /** The current pushes everything in the water. */
  current(k = 1) {
    if (this.t % 2 || !this.water) return;
    const f = this.cfg.push[this.i] * 2 * k;
    for (const e of movable(this.dim, { x: this.at.x, y: this.level, z: this.at.z }, this.radius + 4)) {
      const l = e.location;
      if (!this.water.at(l)) continue;
      const a = this.flow + (noise(l.x / 14, l.z / 14, this.seed) - 0.5) * 3;
      push(e, Math.cos(a) * f, 0, Math.sin(a) * f);
      if (this.t % 16 === 0 && e.typeId === "minecraft:player") spark(this.dim, "rdp:foam", { x: l.x - Math.cos(a), y: Math.floor(l.y) + 1, z: l.z - Math.sin(a) }, { size: 0.7, power: 0.5 });
    }
  }
  streaks(k) {
    if (this.t % 5) return;
    for (const p of this.crowd.slice(0, 3)) if (coverOf(p) < 2) spark(this.dim, "rdp:rain", { x: p.location.x, y: p.location.y + 7, z: p.location.z }, { dx: 0.12, dz: 0.05, k });
  }
  leaveLarvae(columns) {
    const n = irnd(CROSS.mudLarvae[0], CROSS.mudLarvae[1]);
    for (let j = 0; j < n; j++) {
      const [x, z] = pick(columns), y = this.groundY(x, z);
      if (y !== undefined) releaseLarvae(this.dim, { x: x + 0.5, y: y + 1, z: z + 0.5 }, 1, { scatter: 0.05 });
    }
  }

  feel(player, near) {
    const inside = coverOf(player), wet = this.water?.at(player.location);
    wantFog(player, "flood", (0.2 + this.power * 0.08) * this.wet * near * (inside === 3 ? 0.2 : 1));
    wantLoop(player, "rdp.rain.loop", (0.5 + this.power * 0.1) * this.wet * near * (inside >= 2 ? 0.45 : 1));
    if (this.part === "signs" || !this.water?.wet) return;
    wantLoop(player, "rdp.flood.loop", clamp(0.35 + this.power * 0.1) * near * (wet ? 1 : 0.6));
    if (wet) wantShake(player, 0.08 + this.power * 0.03);
  }
}
