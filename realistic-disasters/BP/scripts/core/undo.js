// Restore Land: saves the land in tiles of 16 x 32 x 16 before a disaster changes it, and puts it back.
// Containers keep what is in them at the moment of restoring, so nothing is ever lost or doubled.
import { BlockTypes, BlockVolume, StructureSaveMode, world } from "@minecraft/server";
import { RULES } from "../config.js";
import { AIR, blockAt, isContent, isGlass, isOpen, isWater, isLava, noteBox, perm, topOf } from "./blocks.js";
import { job } from "./jobs.js";
import { HUD, bar, hide, show } from "./hud.js";
import { key, ringOf, safe, tr } from "./util.js";
import { speed } from "./speed.js";

const TILE = 16, HIGH = 32, LOW = -64;
const CONTENT = "chest trapped_chest copper_chest exposed_copper_chest weathered_copper_chest oxidized_copper_chest waxed_copper_chest waxed_exposed_copper_chest waxed_weathered_copper_chest waxed_oxidized_copper_chest barrel furnace lit_furnace blast_furnace lit_blast_furnace smoker lit_smoker brewing_stand dropper dispenser hopper jukebox lectern beacon crafter decorated_pot chiseled_bookshelf campfire soul_campfire frame glow_frame ender_chest bee_nest beehive undyed_shulker_box white_shulker_box orange_shulker_box magenta_shulker_box light_blue_shulker_box yellow_shulker_box lime_shulker_box pink_shulker_box gray_shulker_box light_gray_shulker_box cyan_shulker_box purple_shulker_box blue_shulker_box brown_shulker_box green_shulker_box red_shulker_box black_shulker_box"
  .split(" ").map((n) => "minecraft:" + n);
/** What natural land and most houses are made of, the most frequent first. Where nothing else stands there is no container to look for. */
const USUAL = "air stone dirt grass_block deepslate water sand gravel oak_leaves oak_log birch_leaves birch_log spruce_leaves spruce_log dark_oak_leaves dark_oak_log jungle_leaves jungle_log acacia_leaves acacia_log sandstone snow_layer snow ice short_grass tall_grass fern seagrass kelp tuff granite diorite andesite clay coal_ore copper_ore iron_ore redstone_ore lapis_ore flowing_water lava deepslate_redstone_ore deepslate_iron_ore deepslate_copper_ore dripstone_block vine leaf_litter oak_planks cobblestone glass glass_pane torch"
  .split(" ").map((n) => "minecraft:" + n);
const PAIRED = /chest$/;
/** Blocks that fall down when there is nothing below them. @type {string[] | undefined} */
let loose; // two of them can form one large container
const STORES = new Set(["minecraft:frame", "minecraft:glow_frame"]); // hang on walls, never sink

let serial = 0;
/** @type {Land[]} Saved disasters, newest last. */
export const saved = [];

/** One saved container. "home" is where it stood before the disaster, "now" where it stands today. */
class Box {
  constructor(b, dim) {
    this.type = b.typeId;
    this.perm = b.permutation;
    this.home = { x: b.x, y: b.y, z: b.z };
    this.now = { x: b.x, y: b.y, z: b.z };
    const below = blockAt(dim, b.x, b.y - 1, b.z), above = blockAt(dim, b.x, b.y + 1, b.z);
    this.stood = !!below && !passable(below.typeId);
    this.open = !above || passable(above.typeId);
    this.gone = false;
    /** Built by a player after the land was saved. */
    this.extra = false;
  }
}
const passable = (id) => isOpen(id) || isWater(id);

/** The saved land of one disaster. */
export class Land {
  constructor(dim, center, radius, name) {
    this.dim = dim; this.center = center; this.radius = radius; this.name = name;
    this.id = ++serial;
    /** @type {Map<number, {x:number,y:number,z:number,id?:string,air?:boolean,dirty:boolean,done?:boolean,copy?:any}>} */
    this.tiles = new Map();
    /** @type {Box[]} */
    this.boxes = [];
    this.next = 0;
    this.count = 0;
    /** Bound so that it can be handed to the block functions. */
    this.touch = (x, y, z, x2 = x, y2 = y, z2 = z) => {
      for (let i = x >> 4; i <= x2 >> 4; i++) for (let j = (y - LOW) >> 5; j <= (y2 - LOW) >> 5; j++) for (let k = z >> 4; k <= z2 >> 4; k++) {
        const t = this.tile(i, j, k);
        if (!t) return false;
        t.dirty = true;
      }
      return true;
    };
  }

  /** The saved tile, saved right now if it is not yet. Undefined when it cannot be saved. */
  tile(i, j, k) {
    const id = key(i, j, k);
    let t = this.tiles.get(id);
    if (t) return t;
    if (j < 0 || j > 11) return undefined;
    const a = { x: i * TILE, y: LOW + j * HIGH, z: k * TILE }, b = { x: a.x + TILE - 1, y: a.y + HIGH - 1, z: a.z + TILE - 1 };
    const { dim } = this;
    try {
      const all = new BlockVolume(a, b);
      if (!dim.containsBlock(all, { excludeTypes: [AIR] }, false)) t = { ...a, air: true, dirty: false };
      else {
        const name = `rdp:land_${this.id}_${this.count++}`;
        world.structureManager.delete(name);
        world.structureManager.createFromWorld(name, dim, a, b, { includeEntities: false, saveMode: StructureSaveMode.Memory });
        t = { ...a, id: name, dirty: false };
        const found = dim.containsBlock(all, { excludeTypes: USUAL }, true) ? dim.getBlocks(all, { includeTypes: CONTENT }, true) : undefined;
        if (found?.getCapacity()) for (const p of found.getBlockLocationIterator()) this.boxes.push(new Box(dim.getBlock(p), dim));
      }
    } catch {
      return undefined; // not loaded
    }
    this.tiles.set(id, t);
    return t;
  }

  /** What stood here before the disaster: the name of the block, or undefined if this place was not saved. */
  was(x, y, z) {
    const t = this.tiles.get(key(x >> 4, (y - LOW) >> 5, z >> 4));
    if (!t) return undefined;
    if (t.air) return AIR;
    t.copy ??= world.structureManager.get(t.id ?? "");
    return safe(() => t.copy.getBlockPermutation({ x: x - t.x, y: y - t.y, z: z - t.z })?.type.id ?? AIR);
  }

  /** Job: saves everything around the centre before the disaster hits. A disaster that was set off by another one saves its own place in the same land. */
  *saveAll(yLow, yHigh, center = this.center, radius = this.radius) {
    const reach = radius + RULES.undoMargin, r = Math.ceil(reach / TILE), ci = center.x >> 4, ck = center.z >> 4;
    for (let ring = 0; ring <= r; ring++) for (const [di, dk] of ringOf(ring)) {
      const dx = Math.max(0, Math.abs((ci + di) * 16 + 8 - center.x) - 8), dz = Math.max(0, Math.abs((ck + dk) * 16 + 8 - center.z) - 8);
      if (dx * dx + dz * dz > reach * reach) continue;
      for (let j = (Math.max(LOW, yLow) - LOW) >> 5; j <= (Math.min(319, yHigh) - LOW) >> 5; j++) {
        this.tile(ci + di, j, ck + dk);
        yield;
      }
    }
  }

  /** Marks a region as changed by something that is not a direct block change, for example flowing water. */
  stain(a, b) { this.touch(a.x, a.y, a.z, b.x, b.y, b.z); }

  // ------------------------------------------------------------ containers during a disaster
  /** Looks at some containers: when the ground is gone they sink, when they got buried they come up. */
  settle(max = 10) {
    const { boxes, dim } = this;
    if (!boxes.length) return false;
    let moved = false;
    for (let n = Math.min(max, boxes.length); n > 0; n--) {
      const box = boxes[this.next++ % boxes.length];
      if (box.gone || STORES.has(box.type)) continue;
      const b = blockAt(dim, box.now.x, box.now.y, box.now.z);
      if (!b) continue;
      if (b.typeId !== box.type && !sameKind(b.typeId, box.type)) { box.gone = true; continue; } // the player took it
      const row = this.rowOf(box);
      let y = box.now.y;
      if (box.stood || row.some((c) => c.stood)) y = Math.max(...row.map((c) => this.floorBelow(c.now)));
      if (y >= box.now.y && box.open) y = Math.max(y, ...row.map((c) => this.wayUp(c.now)));
      if (y !== box.now.y && this.move(row, y - box.now.y)) moved = true;
    }
    return moved;
  }
  floorBelow({ x, y, z }) {
    for (let i = 1; i < 90; i++) {
      const b = blockAt(this.dim, x, y - i, z);
      if (!b) return y;
      if (!passable(b.typeId) || isLava(b.typeId)) return y - i + 1;
    }
    return y;
  }
  wayUp({ x, y, z }) {
    const up = blockAt(this.dim, x, y + 1, z);
    if (!up || passable(up.typeId) || isContent(up.typeId) || isGlass(up.typeId)) return y;
    for (let i = 2; i < 60; i++) {
      const b = blockAt(this.dim, x, y + i, z);
      if (!b) return y;
      if (passable(b.typeId)) return y + i;
    }
    return y;
  }
  /** Large chests consist of two blocks that have to move together. */
  rowOf(box) {
    if (!PAIRED.test(box.type)) return [box];
    const out = [box];
    for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) for (let i = 1; i < 6; i++) {
      const c = this.boxes.find((o) => !o.gone && o.type === box.type && o.now.x === box.now.x + dx * i && o.now.z === box.now.z + dz * i && o.now.y === box.now.y);
      if (!c) break;
      out.push(c);
    }
    const big = out.filter((c) => (sizeAt(this.dim, c.now) ?? 27) > 27);
    return big.includes(box) ? straight(big, box) : [box];
  }
  move(row, dy) {
    const to = row.map((c) => ({ x: c.now.x, y: c.now.y + dy, z: c.now.z }));
    if (to.some((p) => { const b = blockAt(this.dim, p.x, p.y, p.z); return !b || !passable(b.typeId) || !this.touch(p.x, p.y, p.z); })) return false;
    const copy = copyOf(this.dim, row.map((c) => c.now));
    if (!copy) return false;
    copy.take();
    copy.place(0, dy, 0);
    row.forEach((c, i) => { c.now = to[i]; });
    safe(() => this.dim.playSound(dy < 0 ? "fall.stone" : "dig.gravel", to[0], { volume: 0.8, pitch: 0.7 }));
    return true;
  }

  // ------------------------------------------------------------ restoring
  /** Everything that has to be put back: changed tiles and the tiles around them. */
  plan() {
    const out = new Map();
    for (const t of this.tiles.values()) {
      if (!t.dirty) continue;
      const i = t.x >> 4, j = (t.y - LOW) >> 5, k = t.z >> 4;
      for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) for (let c = -1; c <= 1; c++) {
        const id = key(i + a, j + b, k + c), n = this.tiles.get(id);
        if (n) out.set(id, n);
      }
    }
    // From the bottom up: sand and plants need the ground below them first.
    return [...out.values()].sort((p, q) => p.y - q.y || Math.hypot(p.x - this.center.x, p.z - this.center.z) - Math.hypot(q.x - this.center.x, q.z - this.center.z));
  }

  restoreTile(t) {
    const { dim } = this, b = { x: t.x + TILE - 1, y: t.y + HIGH - 1, z: t.z + TILE - 1 }, all = new BlockVolume(t, b);
    const inside = (p) => p.x >= t.x && p.x <= b.x && p.y >= t.y && p.y <= b.y && p.z >= t.z && p.z <= b.z;
    if (!blockAt(dim, t.x, t.y, t.z) || !blockAt(dim, b.x, t.y, b.z)) return false; // walked away: not loaded
    // Containers standing in this tile now, and those whose home is here.
    const here = [];
    const found = dim.getBlocks(all, { includeTypes: CONTENT }, true);
    if (found.getCapacity()) for (const p of found.getBlockLocationIterator()) {
      const old = this.boxes.find((o) => !o.gone && o.now.x === p.x && o.now.y === p.y && o.now.z === p.z);
      here.push(old ?? Object.assign(new Box(dim.getBlock(p), dim), { extra: true }));
    }
    for (const box of this.boxes) if (!box.gone && inside(box.home) && !here.includes(box)) {
      const s = blockAt(dim, box.now.x, box.now.y, box.now.z);
      if (s && sameKind(s.typeId, box.type)) here.push(box);
      else box.gone = true;
    }
    const groups = [];
    for (const left = new Set(here); left.size;) {
      const [first] = left, row = first.extra ? extraRow(first, here, dim) : this.rowOf(first);
      for (const c of row) left.delete(c);
      const copy = copyOf(dim, row.map((c) => c.now));
      if (copy) groups.push({ row, copy });
    }
    for (const g of groups) if (g.row.some((c) => !inside(c.now))) g.copy.take();
    if (t.air) dim.fillBlocks(all, AIR, { ignoreChunkBoundErrors: true });
    else world.structureManager.place(t.id, dim, { x: t.x, y: t.y, z: t.z }, { includeEntities: false });
    noteBox(t, b);
    // A container that the player has taken away comes back empty.
    for (const box of this.boxes) if (box.gone && inside(box.home)) empty(dim, box);
    for (const { row, copy } of groups) {
      const c = row[0];
      let dy = c.home.y - c.now.y;
      if (c.extra) while (dy < 60 && row.some((o) => { const s = blockAt(dim, o.now.x, o.now.y + dy, o.now.z); return s && !passable(s.typeId); })) dy++;
      copy.place(0, dy, 0);
      for (const o of row) o.now = { x: o.now.x, y: o.now.y + dy, z: o.now.z };
    }
    t.done = true;
    return true;
  }

  /** Loose snow, sand and gravel above a tile would fall into it as soon as it changes. The tile above gets all of it back a moment later. */
  loosen(t, list) {
    const up = this.tiles.get(key(t.x >> 4, ((t.y - LOW) >> 5) + 1, t.z >> 4));
    if (!up || up.done || !list.includes(up)) return;
    loose ??= BlockTypes.getAll().map((b) => b.id).filter((id) => /^minecraft:(((red|suspicious)_)?sand|(suspicious_)?gravel|.*concrete_?powder|snow_layer|.*anvil|pointed_dripstone)$/.test(id));
    safe(() => this.dim.fillBlocks(new BlockVolume(up, { x: up.x + TILE - 1, y: up.y + HIGH - 1, z: up.z + TILE - 1 }), AIR, { blockFilter: { includeTypes: loose }, ignoreChunkBoundErrors: true }));
  }

  /** Job: puts one tile back per tick. */
  *restore(player, whenDone) {
    const list = this.plan();
    let missing = 0;
    for (const t of list) t.done = false;
    for (let i = 0; i < list.length; i++) {
      this.loosen(list[i], list);
      if (!this.restoreTile(list[i])) missing++;
      if (i % 3 === 0 && player?.isValid) show(player, "undo", tr("rdp.undo.progress", Math.round((i / list.length) * 100), bar(i / list.length)), HUD.urgent, 2);
      yield 1;
    }
    this.freePeople();
    if (player?.isValid) hide(player, "undo");
    whenDone(missing);
  }
  /** Nobody may be stuck inside the ground that has come back. */
  freePeople() {
    for (const e of safe(() => this.dim.getEntities({ location: this.center, maxDistance: this.radius + 24, excludeFamilies: ["rdp_effect"] }), [])) {
      const p = e.location, b = blockAt(this.dim, Math.floor(p.x), Math.floor(p.y + 0.6), Math.floor(p.z));
      if (!b || passable(b.typeId) || isContent(b.typeId)) continue;
      const top = topOf(this.dim, Math.floor(p.x), Math.floor(p.z));
      if (top) safe(() => e.teleport({ x: p.x, y: top.y + 1, z: p.z }));
    }
  }
  forget() {
    for (const t of this.tiles.values()) if (t.id) safe(() => world.structureManager.delete(t.id));
    this.tiles.clear();
    this.boxes = [];
  }
}

/** Starts saving for a new disaster and forgets the oldest one. */
export function remember(dim, center, radius, name) {
  const land = new Land(dim, center, radius, name);
  saved.push(land);
  while (saved.length > RULES.undoKeep) saved.shift().forget();
  return land;
}
export function restoreLast(player, whenDone) {
  const land = saved[saved.length - 1];
  if (!land) return false;
  job(land.restore(player, (missing) => {
    if (missing) { whenDone(missing); return; }
    saved.splice(saved.indexOf(land), 1);
    land.forget();
    whenDone(0);
  }), "undo");
  return true;
}

// ---------------------------------------------------------------- copying containers
const sizeAt = (dim, p) => safe(() => dim.getBlock(p)?.getComponent("minecraft:inventory")?.container?.size);
/** A furnace that is burning has another name than one that is not. */
const sameKind = (a, b) => a === b || a.replace("lit_", "") === b.replace("lit_", "");
/** Keeps only the containers that form an unbroken row with the first one. */
function straight(list, box) {
  const x = list.filter((c) => c.now.z === box.now.z), z = list.filter((c) => c.now.x === box.now.x);
  const row = x.length >= z.length ? x : z;
  return row.length > 1 ? row : [box];
}
function extraRow(box, all, dim) {
  if (!PAIRED.test(box.type) || (sizeAt(dim, box.now) ?? 27) <= 27) return [box];
  return straight(all.filter((c) => c.extra && c.type === box.type && c.now.y === box.now.y && Math.abs(c.now.x - box.now.x) + Math.abs(c.now.z - box.now.z) < 5 && (sizeAt(dim, c.now) ?? 27) > 27), box);
}
let copies = 0;
/** Copies a row of containers with everything inside. Both halves of a large chest have to be in one copy. */
function copyOf(dim, cells) {
  const a = { x: Math.min(...cells.map((c) => c.x)), y: cells[0].y, z: Math.min(...cells.map((c) => c.z)) };
  const b = { x: Math.max(...cells.map((c) => c.x)), y: cells[0].y, z: Math.max(...cells.map((c) => c.z)) };
  const id = `rdp:box_${copies++ % 64}`, { structureManager } = world;
  try {
    structureManager.delete(id);
    structureManager.createFromWorld(id, dim, a, b, { includeEntities: false, saveMode: StructureSaveMode.Memory });
  } catch {
    return undefined;
  }
  return {
    take() {
      // Empty it first: setting air on a full chest would spill everything.
      for (const c of cells) safe(() => dim.getBlock(c)?.getComponent("minecraft:inventory")?.container?.clearAll());
      dim.fillBlocks(new BlockVolume(a, b), AIR);
      noteBox(a, b);
    },
    place(dx, dy, dz) {
      structureManager.place(id, dim, { x: a.x + dx, y: a.y + dy, z: a.z + dz }, { includeEntities: false });
      noteBox({ x: a.x + dx, y: a.y + dy, z: a.z + dz }, { x: b.x + dx, y: b.y + dy, z: b.z + dz });
      structureManager.delete(id);
      speed.blocks -= cells.length;
    },
  };
}
function empty(dim, box) {
  const b = blockAt(dim, box.home.x, box.home.y, box.home.z);
  if (!b || !sameKind(b.typeId, box.type)) return;
  const inside = safe(() => b.getComponent("minecraft:inventory")?.container);
  if (inside) { inside.clearAll(); return; }
  safe(() => { dim.fillBlocks(new BlockVolume(box.home, box.home), AIR); dim.setBlockPermutation(box.home, box.perm ?? perm(box.type)); });
}
