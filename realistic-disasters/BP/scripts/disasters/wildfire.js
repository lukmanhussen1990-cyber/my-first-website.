// WILDFIRE: starts small, runs with the wind, climbs trees and jumps ahead with flying embers.
// The add-on has its own fire: every flame is counted, so it can never burn down a world like the fire of the game.
import { EntityDamageCause } from "@minecraft/server";
import { Disaster, raining } from "../core/disaster.js";
import { AIR, blockAt, breaks, burns, classOf, idAt, isGround, isLeaves, isLog, isOpen, isWater, isWeak, perm, put, topOf } from "../core/blocks.js";
import { FLAME } from "../core/flames.js";
import { boom, sound, spark } from "../core/fx.js";
import { ASH, carries } from "../core/layers.js";
import { alive, coverOf, hurt, living, masked, mortal, push } from "../core/people.js";
import { inhale } from "../core/fumes.js";
import { wantFog, wantLoop } from "../core/senses.js";
import { hasTime } from "../core/speed.js";
import { TAU, angle, chance, clamp, dist, flat, irnd, key, noise, pick, rnd, safe, toward } from "../core/util.js";

const TURF = /^minecraft:(grass_block|podzol|mycelium|dirt_with_roots|moss_block|leaf_litter)$/;
const DRY = /short_grass|tall_grass|fern|dry_grass|deadbush|bush|leaf_litter|petals|flower|tulip|dandelion|poppy|orchid|allium|bluet|daisy|lily_of|rose|peony|lilac|vine|sapling|wheat|hay_block|moss_carpet/;
/** How easily a block catches fire, 0 to 1. */
function catches(id) {
  if (DRY.test(id)) return 0.95;
  if (isLeaves(id)) return 0.85;
  if (id === "rdp:charred_log" || id === "rdp:scorched_earth") return 0;
  if (isLog(id)) return 0.4;
  if (burns(id)) return 0.55;
  return TURF.test(id) ? 0.42 : 0;
}

/** @typedef {{x: number, y: number, z: number, fx: number, fy: number, fz: number, id: string, end: number}} Flame A flame and the block it feeds on. */

export class Wildfire extends Disaster {
  get span() { return [this.at.y - 14, this.at.y + 34]; }
  static whyNot(dim, at) {
    if (raining()) return { translate: "rdp.no.rain" };
    let n = 0;
    for (let x = -8; x <= 8; x += 2) for (let z = -8; z <= 8; z += 2) {
      const top = topOf(dim, at.x + x, at.z + z);
      if (top && catches(top.typeId)) n++;
    }
    return n < 12 ? { translate: "rdp.no.fuel" } : undefined;
  }

  *main() {
    const { cfg, i } = this;
    this.heading = rnd(TAU);
    this.wind = angle(this.heading);
    this.seed = irnd(1, 1e6);
    /** All flames by position. @type {Map<number, Flame>} */
    this.fire = new Map();
    /** Blocks that did not burn and are not tried again. @type {Set<number>} */
    this.spent = new Set();
    /** Embers in the air. @type {{x: number, z: number, y: number, at: number}[]} */
    this.embers = [];
    /** @type {Map<string, {smoke: number, heat: number}>} */
    this.lungs = new Map();
    this.limit = 6;
    this.heat = 0;

    yield* this.signs((k) => {
      if (this.t % 7 === 0) spark(this.dim, "rdp:smoke", { x: this.at.x + rnd(-2, 2), y: this.at.y + 1.4, z: this.at.z + rnd(-2, 2) }, { size: 0.6 + k * 0.9 });
      this.heat = 0.15 * k;
    }, 1);
    boom(this.dim, this.at, { near: "rdp.fire.start", reach: 70, delay: 0 });
    if (this.breaking) for (let n = 0; n < 60 && this.fire.size < 4; n++) this.seedAt(this.at.x + irnd(-3, 3), this.at.z + irnd(-3, 3));
    yield* this.phase("build", this.warn === "none" ? 4 : 9, (k) => { this.limit = 6 + (cfg.burning[i] * 0.35 - 6) * k; this.burn(); });
    let out = 0;
    yield* this.phase("peak", cfg.peak[i], (k) => {
      this.limit = cfg.burning[i] * clamp(0.35 + k * 2.6);
      this.burn();
      if (raining()) return "end";
      // Nothing left to burn: it is over earlier.
      out = this.breaking && !this.fire.size && !this.embers.length ? out + 1 : 0;
      return out > 60 ? "end" : undefined;
    });
    this.limit = 0;
    yield* this.phase("fade", cfg.fade, () => { this.burn(); });
    this.douse();
    yield* this.phase("after", cfg.after, (k) => { this.heat = 0.2 * (1 - k); this.smoulder(); });
  }
  finish() { this.douse(); }
  /** All flames go out. */
  douse() {
    for (const f of this.fire?.values() ?? []) safe(() => { const b = blockAt(this.dim, f.x, f.y, f.z); if (b?.typeId === FLAME) b.setType(AIR); });
    this.fire?.clear();
  }

  // ------------------------------------------------------------ the fire itself
  burn() {
    const { fire } = this, rain = raining();
    // The wind turns slowly.
    this.heading += (noise(this.t / 90, 3, this.seed) - 0.5) * 0.012;
    this.wind = angle(this.heading);
    this.heat = clamp(fire.size / this.cfg.burning[this.i]);
    if (!this.breaking) { this.ghostFire(); this.reachPeople(); return; }
    for (const [k, f] of fire) {
      if (!hasTime()) break;
      if (rain && chance(0.03)) f.end = 0;
      if (f.end <= this.t) this.burnt(k, f);
    }
    if (fire.size && this.limit) {
      const all = [...fire.values()], tries = Math.min(5 + this.power * 4, 4 + all.length);
      for (let n = 0; n < tries && hasTime() && fire.size < this.limit; n++) {
        const f = pick(all);
        if (chance(this.cfg.ember / 6)) this.throwEmber(f);
        else this.spread(f);
      }
    }
    for (let n = this.embers.length - 1; n >= 0; n--) {
      const e = this.embers[n];
      if (e.at > this.t) continue;
      this.embers.splice(n, 1);
      if (fire.size < this.limit) this.seedAt(e.x, e.z);
    }
    this.sparks();
    this.reachPeople();
  }
  /** Looks for the next thing to burn: with the wind, and gladly upwards. */
  spread(f) {
    const { wind } = this, g = rnd(-0.5, 1.6), x = f.fx + Math.round(wind.x * g + rnd(-1.25, 1.25)), z = f.fz + Math.round(wind.z * g + rnd(-1.25, 1.25)), tree = isLeaves(f.id) || isLog(f.id);
    for (const dy of tree ? [pick([1, 2, 1, 0]), 0, -1, pick([-2, -3])] : [0, 1, pick([2, 3, -1]), -1, -2]) {
      const b = blockAt(this.dim, x, f.fy + dy, z);
      if (!b) return;
      const p = catches(b.typeId);
      if (p && chance(p)) { if (this.light(b)) return; }
    }
  }
  /** Sets the top of a column on fire. */
  seedAt(x, z) {
    const top = topOf(this.dim, Math.floor(x), Math.floor(z));
    if (!top) return false;
    if (catches(top.typeId)) return this.light(top);
    const g = blockAt(this.dim, top.x, top.y - 1, top.z);
    return !!g && isOpen(top.typeId) && !isWater(top.typeId) && catches(g.typeId) > 0 && this.light(g);
  }
  /** Sets one block on fire. Leaves and plants turn into flames, solid things get a flame on top or beside them. */
  light(b) {
    const { x, y, z } = b, id = b.typeId, k = key(x, y, z);
    if (this.spent.has(k) || !this.inside(x, z, 1) || this.fire.has(k)) return false;
    const [a, e] = this.cfg.burn;
    if (isLeaves(id) || isWeak(id)) {
      const under = isWeak(id) ? idAt(this.dim, x, y - 1, z) : undefined;
      if (!put(this.dim, x, y, z, FLAME, this.touch, b)) return false;
      const turf = !!under && TURF.test(under);
      this.fire.set(k, { x, y, z, fx: x, fy: turf ? y - 1 : y, fz: z, id: turf ? /** @type {string} */ (under) : id, end: this.t + rnd(a * 9, a * 22) });
      return true;
    }
    // A place for the flame: on top if it is free, otherwise beside it.
    for (const [i, j, l] of [[0, 1, 0], ...pick(SIDES)]) {
      const o = blockAt(this.dim, x + i, y + j, z + l);
      if (!o || !isOpen(o.typeId) || isWater(o.typeId) || o.typeId === FLAME) continue;
      if (!put(this.dim, o.x, o.y, o.z, FLAME, this.touch, o)) return false;
      this.fire.set(key(o.x, o.y, o.z), { x: o.x, y: o.y, z: o.z, fx: x, fy: y, fz: z, id, end: this.t + 20 * (isGround(id) ? rnd(a * 0.6, a * 1.2) : rnd(a, e)) });
      this.spent.add(k);
      return true;
    }
    return false;
  }
  /** A flame has eaten its block. */
  burnt(k, f) {
    const { dim } = this, b = blockAt(dim, f.x, f.y, f.z), fuel = f.fx === f.x && f.fy === f.y && f.fz === f.z ? undefined : blockAt(dim, f.fx, f.fy, f.fz);
    const burning = b?.typeId === FLAME;
    if (burning && !put(dim, f.x, f.y, f.z, AIR, this.touch, b)) return;
    this.fire.delete(k);
    if (!burning) return; // somebody has put it out: the block is saved
    if (fuel && fuel.typeId === f.id) {
      if (TURF.test(f.id)) {
        put(dim, f.fx, f.fy, f.fz, "rdp:scorched_earth", this.touch, fuel);
        if (chance(0.22) && f.y === f.fy + 1) put(dim, f.x, f.y, f.z, perm(ASH.id, { [ASH.state]: chance(0.7) ? 1 : 2 }), this.touch);
      } else if (isLog(f.id)) put(dim, f.fx, f.fy, f.fz, charred(fuel), this.touch, fuel);
      else if (breaks(Math.max(this.power, 3), classOf(f.id))) { put(dim, f.fx, f.fy, f.fz, AIR, this.touch, fuel); this.broken++; }
      return;
    }
    this.broken++;
    // Leaves and plants are gone; a little ash falls down.
    const under = blockAt(dim, f.x, f.y - 1, f.z);
    if (under && !isLeaves(under.typeId) && carries(under.typeId) && chance(0.2)) put(dim, f.x, f.y, f.z, perm(ASH.id, { [ASH.state]: 1 }), this.touch);
  }
  /** Embers fly with the wind and start new fires. They die on bare ground, so a cleared strip stops them. */
  throwEmber(f) {
    const { cfg, wind } = this, d = rnd(cfg.emberJump[0], cfg.emberJump[1]), side = rnd(-0.3, 0.3), dx = wind.x + wind.z * side, dz = wind.z - wind.x * side;
    if (this.embers.length > 5) return;
    spark(this.dim, "rdp:embers", { x: f.x + 0.5, y: f.y + 1.5, z: f.z + 0.5 }, { dx, dz });
    let bare = 0;
    for (let s = 2; s < d; s++) {
      const top = topOf(this.dim, Math.floor(f.x + dx * s), Math.floor(f.z + dz * s)), id = top?.typeId;
      const good = id && (catches(id) || (isOpen(id) && !isWater(id) && catches(idAt(this.dim, top.x, top.y - 1, top.z) ?? AIR)) || /^rdp:/.test(id));
      bare = good ? 0 : bare + 1;
      if (bare >= 3) return;
    }
    this.embers.push({ x: f.x + dx * d, z: f.z + dz * d, y: f.y, at: this.t + Math.round(d * 2.4) });
  }
  sparks() {
    const { fire } = this;
    if (!fire.size || this.t % 3) return;
    const all = [...fire.values()], f = pick(all);
    spark(this.dim, "rdp:smoke", { x: f.x + 0.5, y: f.y + 1.6, z: f.z + 0.5 }, { size: 1.4 + this.power * 0.35 + (isLeaves(f.id) ? 0.8 : 0) });
    if (this.t % 9 === 0) { const g = pick(all); spark(this.dim, "rdp:embers", { x: g.x + 0.5, y: g.y + 1, z: g.z + 0.5 }, { dx: this.wind.x * 0.6, dz: this.wind.z * 0.6 }); }
    if (this.t % 60 === 0 && all.some((q) => isLog(q.id))) sound(this.dim, "rdp.fire.crack", f, 1, rnd(0.8, 1.15));
  }
  /** Block changes are off: the fire is only seen and felt. */
  ghostFire() {
    const r = Math.min(this.radius * 0.6, 4 + this.t * 0.02);
    this.heat = clamp(this.limit / this.cfg.burning[this.i]);
    if (this.t % 4) return;
    const a = rnd(TAU), x = this.at.x + Math.cos(a) * r, z = this.at.z + Math.sin(a) * r, y = this.groundY(x, z);
    if (y === undefined) return;
    this.ghosts = [...(this.ghosts ?? []).slice(-24), { x, y: y + 1, z }];
    spark(this.dim, "rdp:fire", { x, y: y + 1, z }, { size: 1.4 });
    if (chance(0.5)) spark(this.dim, "rdp:smoke", { x, y: y + 2, z }, { size: 2 });
  }
  smoulder() {
    if (this.t % 12) return;
    const a = rnd(TAU), r = this.radius * 0.7 * Math.sqrt(rnd()), x = Math.floor(this.at.x + Math.cos(a) * r), z = Math.floor(this.at.z + Math.sin(a) * r), top = topOf(this.dim, x, z);
    if (top && /^rdp:/.test(top.typeId)) spark(this.dim, "rdp:smoke", { x: x + 0.5, y: top.y + 1, z: z + 0.5 }, { size: 0.8 });
  }

  // ------------------------------------------------------------ heat, smoke, flight
  reachPeople() {
    if (this.t % 10) return;
    const flames = this.breaking ? [...this.fire.values()] : this.ghosts ?? [];
    if (!flames.length) return;
    const { cfg, wind } = this;
    let n = 0, cx = 0, cz = 0;
    for (const f of flames) { cx += f.x; cz += f.z; n++; }
    this.centre = { x: cx / n, y: this.at.y, z: cz / n };
    for (const p of this.crowd) {
      const l = p.location;
      let near = 0, smoke = 0, first = 99;
      for (const f of flames) {
        const dx = l.x - f.x - 0.5, dy = l.y + 1 - f.y, dz = l.z - f.z - 0.5, d = Math.hypot(dx, dy, dz);
        if (d < first) first = d;
        if (d < cfg.heat) near += 1 - d / cfg.heat;
        // Smoke drifts with the wind.
        const along = dx * wind.x + dz * wind.z, off = Math.abs(dx * wind.z - dz * wind.x);
        if (d < 24) smoke += clamp(1 - Math.hypot(along > 0 ? along * 0.45 : along * 1.6, off * 1.1, dy * 0.5) / 12);
      }
      const inside = coverOf(p) >= 2, old = this.lungs.get(p.id) ?? { smoke: 0, heat: 0 };
      old.smoke = old.smoke * 0.6 + 0.4 * clamp(smoke / 9) * (inside ? 0.35 : 1);
      old.heat = first;
      this.lungs.set(p.id, old);
      if (!mortal(p)) continue;
      if (near > 0.5 && this.t % 20 === 0) hurt(p, Math.min(4, Math.ceil(near * 0.9)), EntityDamageCause.fire);
      inhale(p, old.smoke, "rdp.smoke.cough");
    }
    if (this.t % 20) return;
    // Animals run away from the flames, parasites die in the heat.
    for (const e of living(this.dim, this.centre, this.radius)) {
      if (e.typeId === "minecraft:player" || !alive(e)) continue;
      const l = e.location;
      let f, best = 11;
      for (const q of flames) { const d = Math.hypot(l.x - q.x, l.z - q.z); if (d < best && Math.abs(l.y - q.y) < 8) { best = d; f = q; } }
      if (!f) continue;
      const a = toward(f, l);
      safe(() => e.addEffect("speed", 50, { amplifier: 1, showParticles: false }));
      push(e, a.x * 0.22, e.isOnGround && chance(0.3) ? 0.2 : 0, a.z * 0.22);
      if (best < 2.2) hurt(e, e.typeId.startsWith("rdp:") ? 4 : 2, EntityDamageCause.fire);
    }
  }

  feel(player, near) {
    const b = this.lungs?.get(player.id), smoke = b?.smoke ?? 0, k = masked(player) ? 0.75 : 1;
    wantFog(player, "wildfire", Math.max(0.12 * this.heat * near, smoke * (0.45 + this.power * 0.1) * k));
    if (this.centre && this.heat > 0.02) {
      const d = flat(player.location, this.centre);
      wantLoop(player, "rdp.fire.loop", clamp(1.15 - (b?.heat ?? dist(player.location, this.centre)) / 26) * (coverOf(player) >= 2 ? 0.6 : 1), this.centre);
      if (d > 14) wantLoop(player, "rdp.fire.far", 0.7 * this.heat * near, this.centre);
    }
  }
}
const SIDES = [[1, 0, 0], [-1, 0, 0], [0, 0, 1], [0, 0, -1]].map((_, n, all) => [0, 1, 2, 3].map((j) => all[(n + j) % 4]));
/** The burnt log lies the same way as the living one. */
function charred(log) {
  const axis = safe(() => log.permutation.getState("pillar_axis"));
  return perm("rdp:charred_log", { "minecraft:block_face": axis === "x" ? "east" : axis === "z" ? "north" : "up" });
}
