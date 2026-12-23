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
};
