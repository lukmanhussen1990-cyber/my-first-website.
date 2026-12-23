// What all disasters share: phases, warning, area, saving the land, effects on players, chain reactions, the end.
import { WeatherType, system, world } from "@minecraft/server";
import { D, RULES } from "../config.js";
import { settings, mayBreak } from "./settings.js";
import { unrest } from "./animals.js";
import { clearDebris } from "./debris.js";
import { clearSenses } from "./senses.js";
import { cancelJobs, job } from "./jobs.js";
import { drop, effect } from "./cleanup.js";
import { ghost } from "./people.js";
import { groundY, loadedRadius } from "./ground.js";
import { HUD, hideAll, show } from "./hud.js";
import { clamp, floor, flat, safe, tr } from "./util.js";
import { remember } from "./undo.js";

/** Everything that is going on right now: at most one main disaster and the smaller ones it has set off. @type {Disaster[]} */
export const running = [];
/** @type {Record<string, any>} */
export const KINDS = {};

export class Disaster {
  /**
   * @param {string} kind name in the config, for example "tornado"
   * @param {any} dim
   * @param {{x: number, y: number, z: number}} at centre
   * @param {number} power 1 to 5
   * @param {{warn?: string, breaking?: boolean, parent?: Disaster, radius?: number, by?: any}} o
   */
  constructor(kind, dim, at, power, o = {}) {
    this.kind = kind;
    this.dim = dim;
    this.at = floor(at);
    this.power = clamp(Math.round(power), 1, 5);
    /** Index into the lists of the config. */
    this.i = this.power - 1;
    /** @type {any} */
    this.cfg = D[kind];
    this.warn = o.warn ?? "real";
    this.parent = o.parent;
    this.by = o.by;
    this.radius = loadedRadius(dim, this.at, Math.min(o.radius ?? settings.radius, settings.radius));
    this.wantsBreak = o.breaking ?? settings.breakBlocks;
    /** May blocks change right now? Looked up again every tick, because the game rule can change. */
    this.breaking = this.wantsBreak && mayBreak();
    /** Ticks since the start, name of the phase and its progress from 0 to 1. */
    this.t = 0;
    this.part = "signs";
    this.k = 0;
    /** Tick at which it hits; the Weather Radio counts down to it. */
    this.hitsAt = system.currentTick;
    this.broken = 0;
    this.done = false;
    this.stopped = false;
    /** @type {Set<any>} */
    this.effects = new Set();
    /** A disaster that was set off by another one belongs to it: Restore Land puts both back together. */
    this.land = o.parent?.land ?? remember(dim, this.at, this.radius, kind);
    /** Saves a block for Restore Land before it is changed. */
    this.touch = this.land.touch;
    /** @type {any[]} players near enough to notice it, refreshed every tick */
    this.crowd = [];
    this.gen = undefined;
  }

  // ------------------------------------------------------------ to be filled in by each disaster
  /** The course of the disaster. Every "yield" is one tick. */
  *main() { yield; }
  /** What one player sees, hears and feels in this tick. "near" is 1 in the middle and 0 far away. */
  feel(_player, _near) {}
  /** Only the aftermath is left: a new disaster may take over. */
  get over() { return this.part === "after"; }
  /** Tidies up after the end or after the Calm Stone. */
  finish(_stopped) {}

  // ------------------------------------------------------------ helpers
  /** Lowest and highest block that can change; decides what is saved. */
  get span() { return [this.at.y - 24, this.at.y + 40]; }
  get left() { return Math.max(0, Math.ceil((this.hitsAt - system.currentTick) / 20)); }

  /** Runs a phase for some seconds and calls "each" every tick with the progress (0 to 1) and the tick number. "end" as an answer ends it early. */
  *phase(name, seconds, each = undefined) {
    this.part = name;
    this.line();
    const n = Math.max(1, Math.round(seconds * 20));
    for (let i = 0; i < n; i++) {
      this.k = i / n;
      if (each?.(this.k, i) === "end") return;
      yield;
    }
  }
  /** Runs the warning phase as long as the player asked for. "before" is time between the signs and the hit. */
  *signs(each = undefined, before = 0) {
    const full = this.cfg.signs, s = this.warn === "none" ? 0 : this.warn === "short" ? Math.min(RULES.shortWarning, full) : full;
    this.hitsAt = system.currentTick + Math.round((s + (this.warn === "none" ? 0 : before)) * 20);
    if (s) yield* this.phase("signs", s, each);
  }
  spawn(id, pos) {
    const e = effect(this.dim, id, pos);
    if (e) this.effects.add(e);
    return e;
  }
  drop(e) {
    this.effects.delete(e);
    drop(e);
  }
  /** A job that ends together with the disaster. */
  job(gen, weight = 1) { return job(gen, this, weight); }
  /** Something that happens a little later, unless the disaster has been stopped. */
  later(ticks, fn) { system.runTimeout(() => { if (!this.done) safe(fn); }, Math.max(1, Math.round(ticks))); }
  inside(x, z, margin = 0) { return Math.hypot(x - this.at.x, z - this.at.z) <= this.radius - margin; }
  groundY(x, z) { return groundY(this.dim, Math.floor(x), Math.floor(z)); }

  /** Everybody who notices it reads name, scale and phase. */
  line() {
    const text = tr("rdp.hud.disaster", tr(`rdp.${this.kind}.loud`), tr(`rdp.${this.kind}.scale.${this.power}`), tr(`rdp.${this.kind}.${this.part}`));
    for (const p of this.crowd) show(p, this.parent ? "minor" : "disaster", text, this.parent ? HUD.disaster - 0.5 : HUD.disaster, 2.5);
  }
  /** Weather of the whole world. The add-on never uses the vanilla thunderstorm: its bolts would start fires anywhere. */
  rain(on = true) {
    if (on) wet.by.add(this);
    else wet.by.delete(this);
    applyWeather(this.dim);
  }
  /** Sets off another disaster. One step only: a child never has children of its own. */
  chain(kind, at, power, o = {}) {
    if (!KINDS[kind] || this.parent || this.done || running.some((d) => d.kind === kind)) return undefined;
    return begin(kind, this.dim, at, power, { warn: "real", breaking: this.wantsBreak, ...o, parent: this });
  }

  // ------------------------------------------------------------ driven by the manager
  step() {
    this.breaking = this.wantsBreak && mayBreak();
    this.crowd = this.dim.getPlayers().filter((p) => flat(p.location, this.at) < this.radius + 72);
    if (this.t % 20 === 0) this.line();
    this.gen ??= this.main();
    const { done } = this.gen.next();
    this.t++;
    if (done) { this.close(false); return; }
    if (this.t % 20 === 1 && this.part === "signs" && this.left <= RULES.animalLead) unrest(this.dim, this.at, this.radius);
    if (this.breaking && this.t % 5 === 0) this.land.settle(8);
    for (const p of this.crowd) {
      if (ghost(p)) continue;
      this.feel(p, clamp(1.25 - flat(p.location, this.at) / (this.radius + 72)));
    }
  }
  close(stopped) {
    if (this.done) return;
    this.done = true;
    this.stopped = stopped;
    if (stopped) safe(() => this.gen?.return(undefined));
    cancelJobs(this);
    for (const e of this.effects) drop(e);
    this.effects.clear();
    if (stopped) clearDebris(this);
    this.rain(false);
    try {
      this.finish(stopped);
    } catch (e) {
      console.warn(`[RDP] ${this.kind} finish: ${e}\n${e?.stack ?? ""}`);
    }
    // Containers that still hang in the air find the ground.
    for (let i = 0; i < 12 && this.land.boxes.length; i++) if (!this.land.settle(40)) break;
    const n = running.indexOf(this);
    if (n >= 0) running.splice(n, 1);
    hideAll(this.parent ? "minor" : "disaster");
  }
}

// ---------------------------------------------------------------- weather
const wet = { by: new Set(), on: false, before: "Clear", ours: 0 };
function applyWeather(dim) {
  const on = wet.by.size > 0;
  if (on === wet.on) return;
  wet.on = on;
  wet.ours = system.currentTick;
  safe(() => dim.setWeather(on ? WeatherType.Rain : wet.before === "Clear" ? WeatherType.Clear : WeatherType.Rain, on ? 20 * 60 * 20 : 20 * 60 * 8));
}
/** Remembers the weather before a disaster, so that it can come back afterwards. */
export function watchWeather() {
  world.afterEvents.weatherChange.subscribe(({ newWeather, dimension }) => {
    if (dimension !== "overworld" && dimension !== "minecraft:overworld") return;
    if (wet.on || system.currentTick - wet.ours < 5) return;
    wet.before = String(newWeather);
  });
}
export const raining = () => wet.on || wet.before !== "Clear";
const DARK = new Set(["blizzard", "sandstorm", "hurricane", "thunderstorm", "tornado", "flash_flood"]);
/** Is the sun hidden here by storm clouds, dust or volcanic ash? */
export const gloomy = (at) => running.some((d) => d.part !== "signs" && d.part !== "eye" && (DARK.has(d.kind) || (/** @type {any} */ (d).ash ?? 0) > 0.3) && flat(at, d.at) < d.radius + 40);

// ---------------------------------------------------------------- manager
/** Set while Restore Land works. */
export const busy = { restoring: false };

/** The reason why a disaster cannot start here, as a text, or undefined. */
export function whyNot(kind, dim, at, power, natural = false) {
  if (dim.id !== "minecraft:overworld") return tr("rdp.no.overworld");
  if (busy.restoring) return tr("rdp.no.restoring");
  const other = running.find((d) => !d.over);
  if (other) return tr("rdp.no.busy", tr(`rdp.${other.kind}.name`));
  if (groundY(dim, Math.floor(at.x), Math.floor(at.z)) === undefined) return tr("rdp.no.loaded");
  return KINDS[kind].whyNot?.(dim, floor(at), power, natural);
}
/** Starts a disaster. Ask whyNot() first. */
export function begin(kind, dim, at, power, o = {}) {
  if (!o.parent) for (const d of [...running]) d.close(true); // an aftermath makes room
  const y = groundY(dim, Math.floor(at.x), Math.floor(at.z)) ?? at.y;
  /** @type {Disaster} */
  const d = new KINDS[kind](kind, dim, { x: at.x, y, z: at.z }, power, o);
  running.push(d);
  if (d.wantsBreak) d.job(d.land.saveAll(d.span[0], d.span[1], d.at, d.radius));
  return d;
}

export function tickDisasters() {
  for (const d of [...running]) {
    if (d.done) continue;
    try {
      d.step();
    } catch (e) {
      console.warn(`[RDP] ${d.kind}: ${e}\n${e?.stack ?? ""}`);
      d.close(true);
    }
  }
}

/** The Calm Stone: ends everything at once. */
export function calm() {
  const n = running.length;
  for (const d of [...running].reverse()) d.close(true);
  clearDebris();
  wet.by.clear();
  wet.on = false;
  wet.before = "Clear";
  wet.ours = system.currentTick;
  safe(() => world.getDimension("overworld").setWeather(WeatherType.Clear, 20 * 60 * 10));
  for (const p of world.getAllPlayers()) clearSenses(p, ["d"]);
  return n;
}
