import { world, system, GameMode, ItemStack, BlockVolume, StructureSaveMode } from "@minecraft/server";
const waiting = new Map();
let serial = 0;
system.afterEvents.scriptEventReceive.subscribe((e) => {
  if (e.id !== "rdpt:reply") return;
  const [id, i, n, ...rest] = e.message.split("|");
  const w = waiting.get(id);
  if (!w) return;
  w.parts[+i] = rest.join("|");
  if (w.parts.filter((x) => x !== undefined).length < +n) return;
  waiting.delete(id);
  const o = JSON.parse(w.parts.join(""));
  o.e ? w.no(new Error("main pack: " + o.e)) : w.yes(o.v);
}, { namespaces: ["rdpt"] });

/** Blocks that a disaster can use or leave behind. */
const KINDS = `stone dirt grass_block coarse_dirt mud sand gravel clay water flowing_water lava flowing_lava magma obsidian basalt blackstone tuff cobblestone fire snow_layer snow ice frosted_ice packed_ice powder_snow
  oak_leaves spruce_leaves oak_log spruce_log oak_planks spruce_planks stone_bricks deepslate_bricks glass glass_pane wooden_door oak_fence torch wheat short_grass tall_grass poppy ladder chest barrel hay_block white_wool stone_brick_slab
  iron_ore gold_ore lapis_ore emerald_ore diamond_ore raw_iron_block coal_ore deepslate bedrock iron_block sandstone lightning_rod copper_ore redstone_ore`.split(/\s+/).map((n) => "minecraft:" + n)
  .concat("nest_flesh egg_cluster slime_threads ash_layer sand_layer charred_log scorched_earth cracked_ground wet_sand seaweed hot_meteorite meteorite lava_crust wildfire".split(" ").map((n) => "rdp:" + n));

export class T {
  constructor(test, name, plan, say) { this.test = test; this.name = name; this.plan = plan; this.args = plan.args; this.say = say; this.players = []; this.dim = world.getDimension("overworld"); }
  log(...m) { this.say({ k: "log", m: m.map((x) => (typeof x === "string" ? x : JSON.stringify(x))).join(" ") }); }
  check(ok, m) { this.say({ k: "check", t: this.name, ok: !!ok, m: String(m) }); return !!ok; }
  wait(ticks) { return system.waitTicks(Math.max(1, Math.round(ticks))); }
  async until(fn, ticks = 200, step = 2) {
    for (let i = 0; i < ticks; i += step) { const v = await fn(); if (v) return v; await this.wait(step); }
    return undefined;
  }
  /** Runs code inside the main pack and returns its JSON value. */
  main(code) {
    const id = String(++serial), size = 1500, total = Math.ceil(code.length / size);
    return new Promise((yes, no) => {
      waiting.set(id, { yes, no, parts: [] });
      for (let k = 0; k < total; k++) system.sendScriptEvent("rdpt:ask", `${id}|${k}|${total}|${code.slice(k * size, (k + 1) * size)}`);
      system.runTimeout(() => { if (waiting.delete(id)) no(new Error("no answer from the main pack")); }, 400);
    });
  }
  async player(name, at, mode = GameMode.Survival) {
    const o = this.test.worldBlockLocation({ x: 0, y: 0, z: 0 });
    const p = this.test.spawnSimulatedPlayer({ x: 0, y: 2, z: 0 }, name, mode);
    this.players.push(p);
    await this.wait(2);
    if (at) p.teleport(at);
    await this.wait(4);
    return p;
  }
  give(p, id, n = 1, slot = 0) { const s = new ItemStack(id, n); p.setItem(s, slot, true); return s; }
  count(volume, types) { return this.dim.getBlocks(new BlockVolume(volume[0], volume[1]), { includeTypes: types }, true).getCapacity(); }
  block(x, y, z) { return this.dim.getBlock({ x, y, z })?.typeId; }
  set(x, y, z, id) { this.dim.setBlockType({ x, y, z }, id); }
  fill(a, b, id) { this.dim.fillBlocks(new BlockVolume(a, b), id, { ignoreChunkBoundErrors: true }); }
  /** Sends all blocks of a box to the bench as run-length coded rows, for pictures. */
  async dump(name, a, b) {
    const pal = new Map(), runs = [];
    let last = -1, n = 0, k = 0;
    for (let y = a.y; y <= b.y; y++) {
      for (let z = a.z; z <= b.z; z++) for (let x = a.x; x <= b.x; x++) {
        let id = "minecraft:air";
        try { const q = this.dim.getBlock({ x, y, z }); id = q ? q.typeId : "none"; } catch { id = "none"; }
        let i = pal.get(id);
        if (i === undefined) pal.set(id, (i = pal.size));
        if (i === last) n++; else { if (n) runs.push(last, n); last = i; n = 1; }
        if (++k % 6000 === 0) await this.wait(1);
      }
    }
    runs.push(last, n);
    const s = JSON.stringify({ a, b, pal: [...pal.keys()], runs }), size = 8000, total = Math.ceil(s.length / size);
    for (let i = 0; i < total; i++) { console.warn(`##D ${name} ${i} ${total} ${s.slice(i * size, (i + 1) * size)}`); if (i % 10 === 9) await this.wait(1); }
  }
  /** Waits until all the land around a place is loaded. */
  loaded(x = 0, z = 0, r = 60) {
    const there = (i, k) => { try { return !!this.dim.getBlock({ x: i, y: 60, z: k }); } catch { return false; } };
    return this.until(() => { for (let i = -r; i <= r; i += 15) for (let k = -r; k <= r; k += 15) if (!there(x + i, z + k)) return false; return true; }, 1200, 5);
  }
  /** Highest block of every column around a place: a quick picture of the land. */
  async surface(r = 56, cx = 0, cz = 0) {
    const out = new Map();
    let n = 0;
    for (let x = cx - r; x <= cx + r; x++) for (let z = cz - r; z <= cz + r; z++) {
      let b;
      try { b = this.dim.getTopmostBlock({ x, z }); } catch {}
      out.set(x + "," + z, b ? b.y + b.typeId : "none");
      if (++n % 4000 === 0) await this.wait(1);
    }
    return out;
  }
  /** All blocks of a box with their states. */
  async region(a, b) {
    const out = new Map();
    let n = 0;
    for (let x = a.x; x <= b.x; x++) for (let y = a.y; y <= b.y; y++) for (let z = a.z; z <= b.z; z++) {
      const q = this.dim.getBlock({ x, y, z });
      if (q && q.typeId !== "minecraft:air") out.set(`${x},${y},${z}`, q.typeId + JSON.stringify({ ...q.permutation.getAllStates(), update_bit: undefined }));
      if (++n % 3000 === 0) await this.wait(1);
    }
    return out;
  }
  /** Keeps a copy of a box in memory and puts it back on itself once, so that later comparisons are exact. */
  async snap(name, a, b) {
    const m = world.structureManager, list = [];
    for (let x = a.x; x <= b.x; x += 64) for (let z = a.z; z <= b.z; z += 64) {
      const from = { x, y: a.y, z }, to = { x: Math.min(b.x, x + 63), y: b.y, z: Math.min(b.z, z + 63) }, id = `rdpt:${name}_${list.length}`;
      if (m.get(id)) m.delete(id);
      m.createFromWorld(id, this.dim, from, to, { includeEntities: false, includeBlocks: true, saveMode: StructureSaveMode.Memory });
      m.place(id, this.dim, from, { includeEntities: false });
      list.push({ id, from, to });
      await this.wait(1);
    }
    return list;
  }
  /** Compares a copy with the land as it is now, block by block with all states, by the game itself. */
  async same(list, up = 200) {
    const bad = [], late = [];
    let n = 0;
    for (const { id, from, to } of list) {
      const s = world.structureManager.get(id), high = { x: from.x, y: up, z: from.z };
      world.structureManager.place(id, this.dim, high, { includeEntities: false });
      for (let x = from.x; x <= to.x; x += 16) for (let z = from.z; z <= to.z; z += 16) {
        const e = { x: Math.min(to.x, x + 15), z: Math.min(to.z, z + 15) };
        let ok = 0;
        try { ok = this.dim.runCommand(`testforblocks ${x} ${up} ${z} ${e.x} ${up + to.y - from.y} ${e.z} ${x} ${from.y} ${z} all`).successCount; } catch {}
        if (!ok) late.push({ s, from, to, x, z, e });
        // The copy goes away in the same tick, or its water would run down onto the land.
        try { this.dim.fillBlocks(new BlockVolume({ x, y: up, z }, { x: e.x, y: Math.min(319, up + to.y - from.y), z: e.z }), "minecraft:air", { ignoreChunkBoundErrors: true }); } catch (err) { this.log("the copy at", x, z, "stays:", String(err)); }
      }
      await this.wait(1);
    }
    // Where the game found a difference: which blocks?
    for (const { s, from, to, x, z, e } of late) {
      for (let i = x; i <= e.x; i++) {
        for (let k = z; k <= e.z; k++) for (let y = from.y; y <= to.y; y++) {
          const p = s.getBlockPermutation({ x: i - from.x, y: y - from.y, z: k - from.z }), q = this.dim.getBlock({ x: i, y, z: k });
          const was = p ? p.type.id : "minecraft:air", is = q.typeId;
          if (/water$/.test(was) && /water$/.test(is) && this.plan.world === "normal") continue; // natural rivers and caves are never still
          if (was === is && (!p || JSON.stringify({ ...p.getAllStates(), update_bit: 0 }) === JSON.stringify({ ...q.permutation.getAllStates(), update_bit: 0 }))) continue;
          n++;
          if (bad.length < 6) bad.push(`${i},${y},${k}: ${was} -> ${is}`);
        }
        if ((i - x) % 4 === 3) await this.wait(1);
      }
    }
    return { n, some: bad };
  }
  /** How many blocks of each kind are in a box. */
  sum(a, b) {
    const out = {};
    for (const id of KINDS) { const n = this.count([a, b], [id]); if (n) out[id.replace("minecraft:", "")] = n; }
    return out;
  }
  diff(a, b, show = 4) {
    const out = [];
    for (const [k, v] of a) if (b.get(k) !== v) out.push(`${k}: ${v} -> ${b.get(k)}`);
    for (const [k, v] of b) if (!a.has(k)) out.push(`${k}: nothing -> ${v}`);
    return { n: out.length, some: out.slice(0, show) };
  }
  /** A small house: walls of one block, flat roof, a door hole, glass windows and a chest inside. */
  house(x, z, wall, { w = 7, h = 4, y = 1, roof = wall, window = "minecraft:glass", chest = true } = {}) {
    this.fill({ x, y, z }, { x: x + w - 1, y: y + h - 1, z: z + w - 1 }, wall);
    this.fill({ x: x + 1, y, z: z + 1 }, { x: x + w - 2, y: y + h - 2, z: z + w - 2 }, "minecraft:air");
    this.fill({ x, y: y + h - 1, z }, { x: x + w - 1, y: y + h - 1, z: z + w - 1 }, roof);
    const m = x + (w >> 1);
    this.fill({ x: m, y, z }, { x: m, y: y + 1, z }, "minecraft:air");
    if (window) for (const [i, k] of [[x, z + (w >> 1)], [x + w - 1, z + (w >> 1)]]) this.set(i, y + 1, k, window);
    if (chest) {
      this.set(x + 1, y, z + w - 2, "minecraft:chest");
      const c = this.dim.getBlock({ x: x + 1, y, z: z + w - 2 }).getComponent("minecraft:inventory").container;
      c.setItem(0, new ItemStack("minecraft:diamond", 5));
      c.setItem(13, new ItemStack("minecraft:bread", 17));
    }
    return { x: m + 0.5, y, z: z + (w >> 1) + 0.5 };
  }
  /** A tree. */
  tree(x, z, y = 1, h = 5) {
    this.fill({ x: x - 2, y: y + h - 2, z: z - 2 }, { x: x + 2, y: y + h - 1, z: z + 2 }, "minecraft:oak_leaves");
    this.fill({ x: x - 1, y: y + h, z: z - 1 }, { x: x + 1, y: y + h, z: z + 1 }, "minecraft:oak_leaves");
    this.fill({ x, y, z }, { x, y: y + h - 1, z }, "minecraft:oak_log");
  }
  /** Contents of all chests in a box, as text. */
  chests(a, b) {
    const out = [];
    const v = this.dim.getBlocks(new BlockVolume(a, b), { includeTypes: ["minecraft:chest", "minecraft:barrel"] }, true);
    if (!v.getCapacity()) return out;
    for (const p of v.getBlockLocationIterator()) {
      const c = this.dim.getBlock(p).getComponent("minecraft:inventory").container, l = [];
      for (let i = 0; i < c.size; i++) { const it = c.getItem(i); if (it) l.push(`${it.typeId.replace("minecraft:", "")}*${it.amount}@${i}`); }
      out.push({ x: p.x, y: p.y, z: p.z, items: l.join(" ") });
    }
    return out;
  }
  /** Items lying around. */
  loose(r = 70) { return this.dim.getEntities({ location: { x: 0, y: 0, z: 0 }, maxDistance: r, type: "minecraft:item" }).map((e) => { const i = e.getComponent("minecraft:item").itemStack; return `${i.typeId.replace("minecraft:", "")}*${i.amount}`; }); }
  effects() { return this.dim.getEntities({ families: ["rdp_effect"] }).map((e) => e.typeId); }
  /** Measures methods of a class of the main pack: total and longest time. */
  async profile(cls, names) {
    await this.main(`const P = (${cls}).prototype; globalThis.prof = {}; for (const n of ${JSON.stringify(names)}) { const f = P[n], q = (prof[n] = { n: 0, ms: 0, most: 0 }); P[n] = function (...a) { const t = Date.now(); try { return f.apply(this, a); } finally { const d = Date.now() - t; q.n++; q.ms += d; if (d > q.most) q.most = d; } }; } return 1`);
  }
  profiled() { return this.main("return Object.entries(globalThis.prof).map(([k, q]) => `${k}: ${q.n}x ${(q.ms / Math.max(1, q.n)).toFixed(2)} ms, most ${q.most}`)"); }
  /** Watches a disaster until it is over. Calls "each" every 10 ticks. */
  async follow(maxTicks, each) {
    const parts = [], start = system.currentTick, most = { blocks: 0, particles: 0, ms: 0, debris: 0, effects: 0 };
    let over = 0;
    await this.main("Object.assign(M.speed.speed.most,{blocks:0,particles:0,ms:0}); M.speed.speed.parts = {}; return 1");
    while (system.currentTick - start < maxTicks) {
      const s = await this.main(`const r = M.disaster.running, m = {...M.speed.speed.most}; return { list: r.map((d) => ({ kind: d.kind, part: d.part, k: d.k, t: d.t, left: d.left, broken: d.broken, breaking: d.breaking })), most: m, debris: M.debris.debrisCount(), jobs: M.jobs.jobCount(), quality: M.speed.speed.quality }`);
      for (const k of ["blocks", "particles", "ms"]) most[k] = Math.max(most[k], s.most[k]);
      most.debris = Math.max(most.debris, s.debris);
      const d = s.list[0];
      if (d && parts[parts.length - 1] !== d.part) parts.push(d.part);
      if (d) most.broken = d.broken;
      if (!s.list.length) { over = system.currentTick; break; }
      if (each) await each(s, system.currentTick - start);
      await this.wait(10);
    }
    return { parts, most, ticks: (over || system.currentTick) - start, over: !!over, ms: await this.main("return M.speed.speed.parts") };
  }
  async close() { for (const p of this.players) { try { p.disconnect(); } catch {} } this.players = []; await this.wait(3); }
}
