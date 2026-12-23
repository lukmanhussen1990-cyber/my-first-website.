import { village } from "./t_disaster.js";
import { world, system, GameMode, ItemStack, BlockVolume, BlockPermutation } from "@minecraft/server";
export const DEBUG = {
  /** When does the hunger bar change, compared with the eating event and the tick loop? */
  async food(t) {
    const p = await t.player("Alex", { x: 3.5, y: 1, z: 3.5 });
    await t.main(`globalThis.food = []; const f = (q) => q.getComponent("minecraft:player.hunger").currentValue + "/" + q.getComponent("minecraft:player.saturation").currentValue.toFixed(1);
      world.afterEvents.itemCompleteUse.subscribe(({ itemStack: i, source }) => { food.push(["done", system.currentTick, i?.typeId, f(source)]); });
      let last = ""; system.runInterval(() => { for (const q of world.getAllPlayers()) { const v = f(q); if (v !== last) { last = v; food.push(["loop", system.currentTick, v]); } } }); return 1`);
    for (const id of ["minecraft:bread", "minecraft:cooked_beef", "rdp:infected_meat", "minecraft:golden_apple"]) {
      p.getComponent("minecraft:player.hunger").setCurrentValue(6);
      p.getComponent("minecraft:player.saturation").setCurrentValue(0);
      t.give(p, id, 2, 0);
      p.selectedSlotIndex = 0;
      await t.wait(4);
      p.useItemInSlot(0);
      await t.wait(38);
      p.stopUsingItem();
      await t.wait(5);
    }
    for (const x of await t.main("return food")) t.log(JSON.stringify(x));
  },
  /** Are the jumps of a test player counted while something sits on them? */
  async jumps(t) {
    world.setTimeOfDay(18000);
    const p = await t.player("Alex", { x: 3.5, y: 1, z: 3.5 });
    await t.main(`globalThis.log = []; system.runInterval(() => { for (const q of world.getAllPlayers()) if (q.isJumping) log.push([system.currentTick, M.presses.pressesSince(q, 0), q.isOnGround, q.location.y.toFixed(2)]); }); return 1`);
    for (const gap of [13, 16, 20]) {
      for (let i = 0; i < 4; i++) { const r = p.jump(); await t.wait(gap); await t.main(`log.push("jump ${gap} " + ${r}); return 1`); }
      await t.wait(30);
    }
    t.dim.spawnEntity("rdp:larva", { x: 5.5, y: 1, z: 5.5 });
    await t.until(async () => (await t.main(`return M.larva.clingers(world.getAllPlayers()[0]).length`)) > 0, 300, 2);
    await t.wait(6);
    await t.main("log.push('with a larva'); return 1");
    for (let i = 0; i < 4; i++) { const r = p.jump(); await t.wait(13); await t.main(`log.push("jump " + ${r}); return 1`); }
    for (const x of await t.main("return log")) t.log(JSON.stringify(x));
  },
  /** Where do larvae appear by themselves? Runs a night on the flat world. */
  async nights(t) {
    world.setTimeOfDay(14000);
    const p = await t.player("Alex", { x: 3.5, y: 1, z: 3.5 }, GameMode.Creative);
    const seen = new Map();
    await t.until(() => {
      for (const e of t.dim.getEntities({ type: "rdp:larva" })) if (!seen.has(e.id)) seen.set(e.id, `${system.currentTick} ${Object.values(e.location).map((v) => v.toFixed(0))} below ${t.dim.getBlockBelow(e.location)?.typeId}`);
      return false;
    }, Number(t.args.ticks ?? 6000), 5);
    t.log("larvae", seen.size, [...seen.values()].join(" | "));
    const other = {};
    for (const e of t.dim.getEntities()) other[e.typeId] = (other[e.typeId] ?? 0) + 1;
    t.log(JSON.stringify(other));
  },
  /** Which damage causes really hurt whom? */
  async causes(t) {
    const p = await t.player("Alex", { x: 3.5, y: 1, z: 3.5 });
    world.setTimeOfDay(18000);
    const { EntityDamageCause: C } = await import("@minecraft/server");
    const who = { player: p, cow: t.dim.spawnEntity("minecraft:cow", { x: 8, y: 1, z: 8 }), larva: t.dim.spawnEntity("rdp:larva", { x: 12, y: 1, z: 12 }), adult: t.dim.spawnEntity("rdp:adult_worm", { x: 14, y: 1, z: 3 }) };
    const out = {};
    for (const c of Object.values(C)) {
      out[c] = "";
      for (const [n, e] of Object.entries(who)) {
        if (!e.isValid) { out[c] += " gone"; continue; }
        const h = e.getComponent("minecraft:health");
        h.resetToMaxValue();
        let r;
        const a = h.currentValue;
        try { r = e.applyDamage(2, { cause: c }); } catch (x) { r = "!"; }
        out[c] += ` ${n[0]}${(a - h.currentValue).toFixed(1)}${r === true ? "" : r === false ? "f" : r}`;
      }
      await t.wait(12);
    }
    for (const [c, v] of Object.entries(out)) t.log(c, v);
  },
  /** Full armour: ten seconds, every time? */
  async armour(t) {
    world.setTimeOfDay(18000);
    const p = await t.player("Alex", { x: 3.5, y: 1, z: 3.5 });
    const gear = p.getComponent("minecraft:equippable");
    for (const [slot, id] of [["Head", "iron_helmet"], ["Chest", "iron_chestplate"], ["Legs", "iron_leggings"], ["Feet", "iron_boots"]]) gear.setEquipment(slot, new ItemStack("minecraft:" + id));
    for (let n = 0; n < 6; n++) {
      for (const e of t.dim.getEntities({ type: "rdp:larva" })) e.remove();
      await t.main("const p = world.getAllPlayers()[0]; M.infection.forgetInfection(p.id); return 1");
      p.getComponent("minecraft:health").resetToMaxValue();
      await t.wait(5);
      t.dim.spawnEntity("rdp:larva", { x: 5.5, y: 1, z: 5.5 });
      let from = 0, slips = 0, off = 0;
      const start = system.currentTick, line = [];
      let was = "";
      while (system.currentTick - start < 700) {
        const s = await t.main("const p = world.getAllPlayers()[0], c = M.larva.clingers(p)[0]; return { on: c ? 1 : 0, slips: c?.slips ?? 0, in: M.infection.stateOf(p)?.how }");
        if (s.on && !from) from = system.currentTick;
        if (from && !s.on && !s.in) off++;
        slips = Math.max(slips, s.slips);
        if (s.in) { t.check(Math.abs(system.currentTick - from - 200) < 8, `round ${n}: in after ${((system.currentTick - from) / 20).toFixed(1)} s, slips ${slips}, off ${off}`); break; }
        const l = t.dim.getEntities({ type: "rdp:larva" })[0], now = `${s.on ? "on" : "off"} ${l ? Math.hypot(l.location.x - p.location.x, l.location.z - p.location.z).toFixed(0) + (l.hasTag("rdp_off") ? "T" : "") + (l.isOnGround ? "" : "^") : "none"}`;
        if (now !== was && line.length < 40) line.push(`${system.currentTick - start}:${was = now}`);
        await t.wait(1);
      }
      if (!from || system.currentTick - start >= 700) t.check(false, `round ${n}: never in. me ${Object.values(p.location).map((v) => v.toFixed(1))} hp ${p.getComponent("minecraft:health").currentValue} larvae ${t.dim.getEntities({ type: "rdp:larva" }).map((e) => Object.values(e.location).map((v) => v.toFixed(1)) + " " + e.getTags())} ${line.slice(0, 6).join(" | ")}`);
    }
  },
  async top(t) {
    const d = t.dim, skip = [], seen = [];
    for (const id of ["oak_leaves", "glass", "glass_pane", "tinted_glass", "torch", "poppy", "short_grass", "water", "lava", "snow_layer", "white_carpet", "oak_fence", "oak_slab", "iron_bars", "waterlily", "ladder", "oak_log", "chest", "ice", "sea_lantern", "web", "flower_pot", "rdp:ash_layer", "rdp:wildfire", "rdp:egg_cluster", "rdp:lava_crust", "mangrove_roots", "scaffolding", "azalea_leaves", "cactus", "hopper", "beacon", "mob_spawner", "slime", "honey_block"]) {
      d.setBlockType({ x: 3, y: 5, z: 3 }, id.includes(":") ? id : "minecraft:" + id);
      const b = d.getTopmostBlock({ x: 3, z: 3 });
      (b.y === 5 ? seen : skip).push(id);
      d.setBlockType({ x: 3, y: 5, z: 3 }, "minecraft:air");
    }
    t.log("seen:", seen.join(" ")); t.log("skipped:", skip.join(" "));
    d.setBlockType({ x: 3, y: 5, z: 3 }, "minecraft:oak_leaves");
    d.setBlockType({ x: 3, y: 1, z: 3 }, "minecraft:poppy");
    const n = 2000;
    const time = (name, f) => { const a = Date.now(); let r; for (let i = 0; i < n; i++) r = f(); t.log(name, ((Date.now() - a) * 1000 / n).toFixed(1), "us", r?.typeId ?? r?.block?.typeId, r?.y ?? r?.block?.y); };
    time("topmost", () => d.getTopmostBlock({ x: 3, z: 3 }));
    for (const h of [20, 60, 100, 200, 319]) {
      time(`below from ${h} all`, () => d.getBlockBelow({ x: 3, y: h, z: 3 }, { includeLiquidBlocks: true, includePassableBlocks: true, maxDistance: 400 }));
      time(`ray from ${h} all`, () => d.getBlockFromRay({ x: 3.5, y: h, z: 3.5 }, { x: 0, y: -1, z: 0 }, { includeLiquidBlocks: true, includePassableBlocks: true, maxDistance: 400 }));
    }
    time("above from ground 1", () => d.getBlockAbove({ x: 3, y: 0, z: 3 }, { includeLiquidBlocks: true, includePassableBlocks: true, maxDistance: 60 }));
    time("getBlock", () => d.getBlock({ x: 3, y: 5, z: 3 }));
    t.log("above", d.getBlockAbove({ x: 3, y: 0, z: 3 }, { includeLiquidBlocks: true, includePassableBlocks: true, maxDistance: 60 })?.typeId, "from 5", d.getBlockAbove({ x: 3, y: 5, z: 3 }, { maxDistance: 60 })?.typeId ?? "none");
    t.log("below passable off", d.getBlockBelow({ x: 3, y: 60, z: 3 }, { includePassableBlocks: false, maxDistance: 100 })?.typeId, "start block itself?", d.getBlockBelow({ x: 3, y: 5, z: 3 }, { includePassableBlocks: true, maxDistance: 100 })?.typeId);
    t.check(true, "done");
  },
  /** How fast does a flood rise and drain? Arguments: power. */
  async pond(t) {
    await village(t, { animals: false });
    const all = () => t.count([{ x: -60, y: -14, z: -60 }, { x: 60, y: 12, z: 60 }], ["minecraft:water", "minecraft:flowing_water"]);
    await t.main(`M.config.LIMIT.tickMs *= ${t.plan.speed}; M.config.LIMIT.jobMs *= ${t.plan.speed}; M.config.LIMIT.allMs *= ${t.plan.speed}; const c = M.config.D.flash_flood; c.rise = c.rise.map(() => 4); c.hold = 5; c.drain = 15; globalThis.dis = M.disaster.begin("flash_flood", world.getDimension("overworld"), { x: 0, y: 1, z: 0 }, ${t.args.power ?? 5}, { warn: "none" }); return 1`);
    for (let i = 0; i < Number(t.args.n ?? 30); i++) {
      await t.wait(60);
      const r = await t.main(`const w = dis.water; return { t: dis.t, done: dis.done, part: dis.part, layers: w ? [...w.sizes].map((n, y) => (n ? (y + w.y0) + ":" + n : "")).filter(Boolean).join(" ") : 0, count: w?.count, jobs: M.jobs.jobCount() }`);
      t.log(r, "water", all());
      if (r.done) break;
    }
    if (all() !== 484) {
      const left = new Map();
      for (const p of t.dim.getBlocks(new BlockVolume({ x: -60, y: -14, z: -60 }, { x: 60, y: 12, z: 60 }), { includeTypes: ["minecraft:water", "minecraft:flowing_water"] }, true).getBlockLocationIterator()) {
        const d = t.dim.getBlock(p).permutation.getState("liquid_depth"), k = `y${p.y} ${d ? "flowing" : "source"}`, l = left.get(k) ?? [0, 99, 99, -99, -99];
        left.set(k, [l[0] + 1, Math.min(l[1], p.x), Math.min(l[2], p.z), Math.max(l[3], p.x), Math.max(l[4], p.z)]);
      }
      t.log([...left].map(([k, l]) => `${k}: ${l[0]} in ${l.slice(1)}`));
    }
    t.check(all() === 484, `only the pond is left: ${all()}`);
  },
};
/** Looks into a running disaster. Arguments: kind, power, sea, show (code that returns something), every (ticks), n. */
export const LOOK = {
  async look(t) {
    const { village } = await import("./t_disaster.js");
    await village(t, t.args.sea ? { sea: true, pond: false, trees: 6 } : {});
    const p = await t.player("Alex", { x: 3.5, y: 1, z: -9.5 }, "Creative");
    await t.main(`for (const k of ["tickMs", "jobMs", "allMs"]) M.config.LIMIT[k] *= ${t.plan.speed}; globalThis.dis = M.disaster.begin("${t.args.kind}", world.getDimension("overworld"), { x: 0, y: 1, z: 0 }, ${t.args.power ?? 3}, { warn: "${t.args.warn ?? "short"}" }); return 1`);
    for (let n = 0; n < Number(t.args.n ?? 20); n++) {
      await t.wait(Number(t.args.every ?? 20));
      t.log(n, JSON.stringify(await t.main(`const d = globalThis.dis; return { t: d.t, part: d.part, done: d.done, see: (() => { try { return ${t.args.show ?? "0"}; } catch (e) { return String(e); } })() }`)));
    }
    t.check(p.isValid, "looked");
  },
};
/** How long do small fills take? */
LOOK.fills = async (t) => {
  await t.player("Alex", { x: 3.5, y: 1, z: -9.5 }, "Creative");
  await t.wait(30);
  t.log(JSON.stringify(await t.main(`
    const dim = world.getDimension("overworld"), B = M.core_blocks ?? M.blocks, out = {}, speed = M.speed.speed;
    const time = (name, n, fn) => { const a = Date.now(); for (let i = 0; i < n; i++) fn(i); out[name] = +((Date.now() - a) / n * 1000).toFixed(1); };
    const f = B.allowed();
    out.types = f.excludeTypes?.length ?? 0;
    speed.blocks = 1e9;
    const at = (i) => ({ x: -30 + (i % 60), z: -30 + Math.floor(i / 60) % 60 });
    time("fill3 filter", 600, (i) => { const { x, z } = at(i); B.fill(dim, { x, y: 1, z }, { x, y: 3, z }, "minecraft:tuff", undefined, f); });
    time("fill3 free", 600, (i) => { const { x, z } = at(i); B.fill(dim, { x, y: 4, z }, { x, y: 6, z }, "minecraft:tuff"); });
    time("fill1 filter", 600, (i) => { const { x, z } = at(i); B.fill(dim, { x, y: 7, z }, { x, y: 7, z }, "minecraft:tuff", undefined, f); });
    time("fill1 free", 600, (i) => { const { x, z } = at(i); B.fill(dim, { x, y: 8, z }, { x, y: 8, z }, "minecraft:tuff"); });
    time("put", 600, (i) => { const { x, z } = at(i); B.put(dim, x, 9, z, "minecraft:tuff"); });
    time("put3", 600, (i) => { const { x, z } = at(i); for (let y = 10; y < 13; y++) B.put(dim, x, y, z, "minecraft:tuff"); });
    time("topOf", 600, (i) => { const { x, z } = at(i); B.topOf(dim, x, z); });
    time("getBlock", 600, (i) => { const { x, z } = at(i); dim.getBlock({ x, y: 5, z }); });
    time("noise", 6000, (i) => { M.util.noise(i / 7, i / 3, 5); });
    time("now", 6000, (i) => { Date.now(); });
    speed.blocks = 0;
    return out;`)));
  t.check(true, "timed");
};

/** What does lifting one column of the volcano cost? */
LOOK.raises = async (t) => {
  await t.player("Alex", { x: 3.5, y: 1, z: -9.5 }, "Creative");
  await t.main(`globalThis.dis = M.disaster.begin("volcano", world.getDimension("overworld"), { x: 0, y: 1, z: 0 }, 5, { warn: "real" }); return 1`);
  await t.until(() => t.main("return dis.map?.ready && dis.land.tiles.size > 180"), 400);
  t.log(JSON.stringify(await t.main(`
    const d = globalThis.dis, dim = d.dim, B = M.core_blocks ?? M.blocks, out = {}, speed = M.speed.speed;
    d.lay();
    const time = (name, n, fn) => { const a = Date.now(); for (let i = 0; i < n; i++) fn(i); out[name] = +((Date.now() - a) / n * 1000).toFixed(1); };
    speed.blocks = 1e9;
    const at = (i) => ({ x: -30 + (i % 30), z: -30 + Math.floor(i / 30) % 30 });
    time("topOf", 600, (i) => { const { x, z } = at(i); B.topOf(dim, x, z); });
    time("touch", 600, (i) => { const { x, z } = at(i); d.touch(x, 1, z, x, 3, z); });
    time("rock", 600, (i) => { const { x, z } = at(i); d.rock(x, z, x, z); });
    time("surface", 600, (i) => { const { x, z } = at(i); d.surface(x, z, 0.5); });
    time("surface again", 600, (i) => { const { x, z } = at(i); d.surface(x, z, 0.6); });
    time("raise first", 600, (i) => { const { x, z } = at(i); d.raise(x, z, d.map.index(x, z), d.tops[d.map.index(x, z)] + 3, x, z); });
    time("raise again", 600, (i) => { const { x, z } = at(i); d.raise(x, z, d.map.index(x, z), d.tops[d.map.index(x, z)] + 3, x, z); });
    time("raise by 10", 600, (i) => { const { x, z } = at(i); d.raise(x, z, d.map.index(x, z), d.tops[d.map.index(x, z)] + 10, x, z); });
    const V = M.disaster.KINDS.volcano; void V;
    time("dig nothing", 600, (i) => { const { x, z } = at(i); B.fill(dim, { x, y: 60, z }, { x, y: 62, z }, "minecraft:air", d.touch, B.breakable()); });
    speed.blocks = 0;
    return out;`)));
  await t.main("M.disaster.calm(); return 1");
  t.check(true, "timed");
};
/** What stands high above natural land? */
LOOK.high = async (t) => {
  const p = await t.player("Alex", undefined, "Creative");
  p.teleport({ x: 0, y: 100, z: 20 });
  await t.loaded(0, 0);
  for (let n = 0; n < 6; n++) {
    const seen = {};
    for (let x = -56; x <= 56; x += 1) for (let z = -56; z <= 56; z += 1) { const b = t.dim.getBlockBelow({ x, y: 319, z }, { includeLiquidBlocks: true, includePassableBlocks: true }); if (b && b.y > 84) (seen[`${b.typeId} ${b.y}`] ??= []).push(`${x},${z}`); }
    t.log(n, Object.entries(seen).map(([k, v]) => `${k}: ${v.length} (${v[0]} … ${v[v.length - 1]})`).join(" | ").slice(0, 1200));
    t.log(JSON.stringify(await t.main("return { ids: world.getDynamicPropertyIds(), jobs: M.jobs.jobCount() }")));
    await t.wait(200);
  }
  t.check(true, "looked");
};

/** Lets fresh natural land come to rest; the world is then used by other tests. */
LOOK.settle = async (t) => {
  const p = await t.player("Alex", undefined, "Creative");
  p.teleport({ x: 0, y: 100, z: 0 });
  await t.loaded(0, 0);
  await t.wait(Number(t.args.ticks ?? 4000));
  t.check(p.isValid, "settled");
};
