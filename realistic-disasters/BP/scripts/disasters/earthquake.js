// EARTHQUAKE: a rumble comes closer, four seconds of fast rattling, then heavy rolling. Roofs, sand and cliffs come down,
// the ground tears open from magnitude 7, and weaker aftershocks follow for two minutes.
import { CROSS } from "../config.js";
import { Disaster } from "../core/disaster.js";
import { NEVER, blockAt, breaks, classOf, isGround, isLeaves, isOpen, isRock, isWater, put, topOf } from "../core/blocks.js";
import { HeightMap, findSea } from "../core/ground.js";
import { WAIT } from "../core/jobs.js";
import { fly } from "../core/debris.js";
import { boom, dustOf, sound, spark } from "../core/fx.js";
import { coverOf, living, push } from "../core/people.js";
import { jolt, wantFog, wantLoop, wantShake } from "../core/senses.js";
import { breakGlass, dig, drop, held, smash, tumble } from "../core/wreck.js";
import { hasTime, speed } from "../core/speed.js";
import { D } from "../config.js";
import { TAU, chance, clamp, dist, irnd, key2, noise, pick, rnd, safe, smooth } from "../core/util.js";
import { lure } from "../parasite/adult.js";
import { breakOpen } from "../parasite/nest.js";

export class Earthquake extends Disaster {
  get span() { return [this.at.y - 28, this.at.y + 36]; }

  *main() {
    const { cfg, i } = this;
    /** How hard the ground rattles (fast) and rolls (slow) right now, 0 to 1. */
    this.fast = 0;
    this.roll = 0;
    this.map = new HeightMap(this.dim, this.at.x, this.at.z, this.radius);
    /** @type {[number, number, number, number][]} */
    this.edges = [];
    this.job((function* (d) { yield* d.map.measure(); yield; d.edges = d.map.cliffs(2); })(this));

    yield* this.signs((k) => { this.fast = 0.04 + 0.08 * k * k; this.ripples(0.4 + k); }, cfg.pwave);
    // The fast waves arrive first.
    yield* this.phase("build", this.warn === "none" ? 1.5 : cfg.pwave, (k, n) => {
      this.fast = 0.45 + k * 0.25;
      this.ripples(2);
      if (n % 7 === 0) this.glass(0.1 * this.power);
      if (n % 5 === 0) this.loosen(2);
    });
    this.cracks = this.power >= cfg.crackFrom && this.breaking;
    if (this.cracks) this.job(this.tearOpen());
    if (this.breaking) for (let n = 0; n < this.power * 2; n++) this.job(this.thinCrack(n * 25));
    lure(this.dim, this.at);
    if (this.power >= 4 && this.breaking && chance(CROSS.quakeNest)) breakOpen(this.dim, this.at);
    boom(this.dim, this.at, { near: "rdp.quake.hit", far: "rdp.quake.hit", reach: this.radius + 90, delay: 0.08 });

    const per = [5, 8, 12, 17, 23][i];
    yield* this.phase("peak", cfg.peak[i], (k, n) => {
      // The strength swells and sinks like the real thing.
      const wave = 0.75 + 0.25 * Math.sin(n / 13) * Math.sin(n / 37);
      const level = smooth(0, 0.12, k) * (1 - 0.35 * smooth(0.75, 1, k)) * wave;
      this.roll = level;
      this.fast = level * 0.5;
      this.stagger(level);
      this.loosen(per);
      if (n % 6 === 0) this.glass(0.15 + 0.12 * this.power);
      if (n % 16 === 0) this.caves();
      if (n % 24 === 0) this.dust(3);
    });
    yield* this.phase("fade", cfg.fade, (k, n) => {
      this.roll = 0.5 * (1 - k);
      this.fast = 0.3 * (1 - k);
      this.stagger(this.roll * 0.6);
      if (n % 3 === 0) this.loosen(3);
    });
    this.roll = this.fast = 0;

    if (this.power >= cfg.tsunamiFrom) {
      const t = D.tsunami, sea = findSea(this.dim, this.at, t.sea);
      if (sea && sea.columns >= t.minWater) this.chain("tsunami", this.at, this.power - 1);
    }
    // Aftershocks somewhere in the next two minutes.
    const n = irnd(cfg.aftershocks[0], cfg.aftershocks[1]), gap = cfg.aftershockWindow / n;
    for (let j = 0; j < n; j++) {
      yield* this.phase("after", rnd(0.35, 0.8) * gap);
      const k = rnd(0.35, 0.62) * (1 - j * 0.12);
      boom(this.dim, this.at, { near: "rdp.quake.hit", reach: this.radius + 60, volume: 0.7, pitch: 1.15 });
      yield* this.phase("shock", rnd(3, 5.5), (q, m) => {
        const l = k * Math.sin(q * Math.PI);
        this.roll = l;
        this.fast = l * 0.7;
        this.stagger(l * 0.5);
        if (m % 3 === 0) this.loosen(Math.ceil(per * 0.5));
        if (m % 20 === 10) this.glass(0.3);
        if (m === 20) this.dust(2);
      });
      this.roll = this.fast = 0;
    }
    yield* this.phase("after", cfg.after);
  }

  // ------------------------------------------------------------ what comes down
  /** Tests some places where something can fall: buildings, edges and cliffs, then anywhere. */
  loosen(n) {
    if (!this.breaking) return;
    const { map } = this;
    for (let c = 0; c < n && hasTime() && speed.blocks > 4; c++) {
      const r = rnd();
      if (r < 0.55 && map.built.length) this.building(...pick(map.built));
      else if (r < 0.85 && this.edges.length) this.edge(...pick(this.edges));
      else {
        const a = rnd(TAU), q = this.radius * Math.sqrt(rnd());
        this.anywhere(Math.floor(this.at.x + Math.cos(a) * q), Math.floor(this.at.z + Math.sin(a) * q));
      }
    }
  }
  /** Roofs without good support fall in, walls crumble from the top. */
  building(x, z) {
    const b = topOf(this.dim, x, z);
    if (!b) return;
    const id = b.typeId, cls = classOf(id);
    if (!cls || cls === NEVER || isGround(id) || isWater(id)) return;
    const below = blockAt(this.dim, x, b.y - 1, z), hollow = below && isOpen(below.typeId);
    if (hollow) {
      if (breaks(this.power, cls) || (cls <= this.power + 1 && !held(this.dim, x, b.y, z))) drop(this, b);
      return;
    }
    if (!chance(0.4) || !breaks(this.power, cls)) return;
    for (const [i, k] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const s = blockAt(this.dim, x + i, b.y, z + k);
      if (s && isOpen(s.typeId) && tumble(this, b, i, k, 0.25)) return;
    }
    smash(this, b);
  }
  /** Sand slides down, cliffs drop rocks. */
  edge(x, z, i, k) {
    const b = topOf(this.dim, x, z);
    if (!b) return;
    const id = b.typeId, soft = /sand$|gravel|dirt|grass|clay|mud|podzol|snow/.test(id);
    if (isLeaves(id) || (!isGround(id) && !isRock(id))) return;
    if (!chance(soft ? 0.5 : 0.12 + this.power * 0.07)) return;
    if (tumble(this, b, i, k, soft ? 0.1 : 0.6) && chance(0.25)) {
      const [r, g, bl] = dustOf(id);
      spark(this.dim, "rdp:puff", { x: x + 0.5 + i, y: b.y, z: z + 0.5 + k }, { r, g, b: bl, size: 1.2 });
      sound(this.dim, "fall.stone", b.location, 1, rnd(0.5, 0.8));
    }
  }
  anywhere(x, z) {
    const b = topOf(this.dim, x, z);
    if (!b || !isLeaves(b.typeId)) return;
    if (chance(0.03 * this.power)) smash(this, b, { x: 0, y: 0, z: 0 }, 0);
    else if (chance(0.3)) spark(this.dim, "rdp:chips", { x: x + 0.5, y: b.y - 0.5, z: z + 0.5 }, { r: 0.36, g: 0.45, b: 0.2, n: 5 });
  }
  /** Windows burst near people and in buildings. */
  glass(share) {
    const near = pick(this.crowd)?.location, spot = this.map.built.length && chance(0.6) ? pick(this.map.built) : undefined;
    const c = spot ? { x: spot[0], y: this.map.ground(spot[0], spot[1]) - 4, z: spot[1] } : near && chance(0.8) ? near : { x: this.at.x + rnd(-0.7, 0.7) * this.radius, y: this.at.y, z: this.at.z + rnd(-0.7, 0.7) * this.radius };
    breakGlass(this, { x: Math.floor(c.x - 9), y: Math.floor(c.y - 4), z: Math.floor(c.z - 9) }, { x: Math.floor(c.x + 9), y: Math.floor(c.y + 9), z: Math.floor(c.z + 9) }, share, 24);
  }
  /** Stones fall from the ceiling of caves near people. */
  caves() {
    for (const p of this.crowd) {
      if (coverOf(p) !== 3) continue;
      const l = p.location, x = Math.floor(l.x + rnd(-6, 6)), z = Math.floor(l.z + rnd(-6, 6));
      const c = safe(() => this.dim.getBlockAbove({ x, y: Math.floor(l.y) + 1, z }, { includePassableBlocks: false, maxDistance: 14 }));
      if (!c || c.y <= l.y + 1) continue;
      const [r, g, b] = dustOf(c.typeId);
      spark(this.dim, "rdp:puff", { x: x + 0.5, y: c.y - 0.3, z: z + 0.5 }, { r, g, b, size: 0.9 });
      if (!this.breaking || !breaks(this.power, classOf(c.typeId))) continue;
      if (fly(this, x, c.y - 1, z, c.typeId, 0, -0.1, 0)) put(this.dim, x, c.y, z, "minecraft:air", this.touch, c);
    }
  }

  // ------------------------------------------------------------ the crack
  /** Job: a jagged crack runs through the land, bit by bit. */
  *tearOpen() {
    while (!this.map.ready) yield 2;
    const { cfg, i, map, at } = this, length = cfg.crackLength[i], wide = cfg.crackWidth[i], deep = cfg.crackDepth[i], seed = irnd(1, 1e6);
    const course = rnd(TAU), done = new Map(), pause = Math.max(1, Math.round((cfg.peak[i] * 20 * 0.7) / length));
    const path = [];
    // The way, planned from the middle to both ends, so that it runs right through the middle.
    for (const side of [-1, 1]) {
      let x = at.x + 0.5, z = at.z + 0.5, a = course + (side < 0 ? Math.PI : 0), bend = 0, left = 0;
      const half = [];
      for (let s = 0; s < length / 2; s++) {
        if (left-- <= 0) { left = irnd(3, 7); bend = clamp(rnd(-0.75, 0.75), -0.75, 0.75); }
        x += Math.cos(a + bend);
        z += Math.sin(a + bend);
        half.push({ x, z, s: s / (length / 2) });
      }
      if (side < 0) path.push(...half.reverse());
      else path.push(...half);
    }
    for (const [n, p] of path.entries()) {
      if (!this.breaking) return;
      if (!this.inside(p.x, p.z, 2)) continue;
      const q = path[Math.min(path.length - 1, n + 1)], o = path[Math.max(0, n - 1)], l = Math.hypot(q.x - o.x, q.z - o.z) || 1;
      const nx = -(q.z - o.z) / l, nz = (q.x - o.x) / l, taper = Math.sqrt(Math.max(0, 1 - p.s * p.s));
      const half = Math.max(0.5, (wide / 2) * (0.45 + 0.55 * taper) * (0.75 + 0.5 * noise(n / 4, 0, seed)));
      for (let w = -half; w <= half; w += 0.5) {
        const x = Math.floor(p.x + nx * w), z = Math.floor(p.z + nz * w), k = key2(x, z);
        const ground = map.ground(x, z);
        if (ground === -999 || map.water(x, z) !== -999) continue;
        const depth = Math.round(deep * (0.35 + 0.65 * taper) * (1 - 0.55 * (Math.abs(w) / (half + 0.5)) ** 1.6) * (0.85 + 0.3 * noise(n / 3, w, seed)));
        if (depth < 2 || (done.get(k) ?? 0) >= depth) continue;
        const top = topOf(this.dim, x, z);
        if (!top || nearWater(map, x, z)) continue;
        while (!dig(this, x, z, ground - depth + 1, Math.max(ground, top.y))) yield WAIT;
        done.set(k, depth);
        if (this.power >= cfg.lavaFrom && depth >= 9 && Math.abs(w) < half * 0.6) {
          put(this.dim, x, ground - depth + 1, z, "minecraft:lava", this.touch);
          if (chance(0.3)) this.glowing(x, ground - depth + irnd(1, 3), z);
        }
      }
      if (n % 3 === 0) {
        const y = map.ground(Math.floor(p.x), Math.floor(p.z)), id = blockAt(this.dim, Math.floor(p.x + nx * (half + 1)), y, Math.floor(p.z + nz * (half + 1)))?.typeId ?? "minecraft:dirt", [r, g, b] = dustOf(id);
        spark(this.dim, "rdp:crack_dust", { x: p.x, y: y + 0.6, z: p.z }, { r, g, b, size: 0.8 + wide * 0.3 });
        if (n % 6 === 0) {
          sound(this.dim, "rdp.quake.crack", { x: p.x, y, z: p.z }, 1, rnd(0.75, 1.05));
          for (const e of this.crowd) jolt(e, 0.9 * clamp(1 - dist(e.location, { x: p.x, y, z: p.z }) / 24), 0.4);
        }
      }
      yield pause;
    }
  }
  /** Job: a thin crack runs over the ground, only as deep as the grass. */
  *thinCrack(wait) {
    yield wait + 1;
    const a = rnd(TAU), r = rnd(0.15, 0.8) * this.radius;
    let x = this.at.x + Math.cos(a) * r, z = this.at.z + Math.sin(a) * r, way = rnd(TAU);
    for (let n = irnd(6, 9 + this.power * 3); n > 0; n--) {
      way += rnd(-0.7, 0.7);
      x += Math.cos(way);
      z += Math.sin(way);
      const i = Math.floor(x), k = Math.floor(z), y = this.map.ground(i, k), b = y === -999 || this.map.water(i, k) !== -999 ? undefined : blockAt(this.dim, i, y, k);
      if (b && /grass_block|dirt$|podzol|coarse_dirt/.test(b.typeId) && this.breaking) put(this.dim, i, y, k, "rdp:cracked_ground", this.touch, b);
      yield 2;
    }
  }
  /** Hot rock in the walls of the deepest crack. */
  glowing(x, y, z) {
    const [i, k] = pick([[1, 0], [-1, 0], [0, 1], [0, -1]]), b = blockAt(this.dim, x + i, y, z + k);
    if (b && isRock(b.typeId) && !isOpen(b.typeId)) put(this.dim, x + i, y, z + k, "minecraft:magma", this.touch, b);
  }

  // ------------------------------------------------------------ people
  /** Walking is hard: the ground pulls the feet away. */
  stagger(k) {
    if (this.t % 3 || k < 0.05) return;
    const sway = this.t / 7, f = (0.035 + this.power * 0.012) * k;
    for (const e of living(this.dim, this.at, this.radius + 6)) {
      if (!e.isOnGround || (e.typeId === "minecraft:player" && e.isFlying)) continue;
      const s = e.typeId === "minecraft:player" && e.isSneaking ? 0.4 : 1;
      push(e, (Math.sin(sway) * 0.7 + rnd(-0.7, 0.7)) * f * s, 0, (Math.cos(sway * 0.8) * 0.7 + rnd(-0.7, 0.7)) * f * s);
      if (this.t % 9 === 0 && e.typeId === "minecraft:player") safe(() => e.addEffect("slowness", 14, { amplifier: k > 0.6 ? 1 : 0, showParticles: false }));
    }
  }
  /** Rings on every water surface near people. */
  ripples(k) {
    if (this.t % Math.max(3, Math.round(12 / k))) return;
    for (const p of this.crowd.slice(0, 3)) for (let i = 0; i < 6; i++) {
      const x = Math.floor(p.location.x + rnd(-14, 14)), z = Math.floor(p.location.z + rnd(-14, 14)), y = this.map.water(x, z);
      if (y === -999) continue;
      spark(this.dim, "rdp:ripple", { x: x + 0.5, y: y + 0.92, z: z + 0.5 }, { size: rnd(0.8, 1.8) });
      break;
    }
  }
  dust(n) {
    for (let i = 0; i < n; i++) {
      const spot = pick(this.map.built.length && chance(0.5) ? this.map.built : [[this.at.x + irnd(-30, 30), this.at.z + irnd(-30, 30)]]), y = this.map.ground(spot[0], spot[1]);
      if (y !== -999) spark(this.dim, "rdp:puff", { x: spot[0] + 0.5, y: y + 1, z: spot[1] + 0.5 }, { r: 0.62, g: 0.58, b: 0.5, size: 1.8 });
    }
  }

  feel(player, near) {
    const loose = player.isOnGround || !player.isFlying ? 1 : 0.35, far = this.part === "signs" ? this.k : 1;
    wantShake(player, (this.fast * (0.55 + this.power * 0.13)) * near * loose);
    wantShake(player, (this.roll * (0.3 + this.power * 0.11)) * near * loose, true);
    if (this.part === "signs") wantLoop(player, "rdp.quake.far", (0.15 + 0.85 * far) * near, { x: this.at.x, y: player.location.y - 6, z: this.at.z });
    else if (this.part === "build") wantLoop(player, "rdp.quake.rattle", 0.9 * near);
    const loud = Math.max(this.roll, this.fast);
    if (this.part !== "signs" && loud > 0.05) wantLoop(player, "rdp.quake.loop", clamp(0.35 + loud) * near, undefined, this.part === "shock" ? 1.1 : 1);
    if (this.part === "peak" || this.part === "fade") wantFog(player, "quake", (this.part === "peak" ? smooth(0, 0.4, this.k) : 1 - this.k) * (0.12 + this.power * 0.07) * near);
  }
}
/** Next to water no crack opens: the sea would run into it. */
const nearWater = (map, x, z) => map.water(x + 1, z) !== -999 || map.water(x - 1, z) !== -999 || map.water(x, z + 1) !== -999 || map.water(x, z - 1) !== -999;
