import { world, system, GameMode, ItemStack, BlockVolume, EquipmentSlot, EntityDamageCause } from "@minecraft/server";
const text = (o) => JSON.stringify(o ?? "");
const hp = (p) => (p.isValid ? p.getComponent("minecraft:health").currentValue : -1);
const state = (t, p) => t.main(`const p = world.getAllPlayers().find((q) => q.id === "${p.id}"); return p ? { s: M.infection.stateOf(p) ?? null, stage: M.infection.stageOf(p), left: M.infection.timeLeft(p), hud: M.hud.visible(p.id) ?? "", cling: M.larva.clingers(p).length } : null`);
const act = (t, p, code) => t.main(`const p = world.getAllPlayers().find((q) => q.id === "${p.id}"); ${code}`);
const random = (t, v) => t.main(v === undefined ? "if (globalThis.realRandom) Math.random = realRandom; return 1" : `globalThis.realRandom ??= Math.random; Math.random = () => ${v}; return 1`);
const larvae = (t) => t.dim.getEntities({ type: "rdp:larva" });
const adults = (t) => t.dim.getEntities({ type: "rdp:adult_worm" });
const clear = (t) => { for (const e of [...larvae(t), ...adults(t)]) e.remove(); };
/** Feeds or gives medicine with the real use action. */
async function eat(t, p, id) {
  t.give(p, id, 1, 0);
  p.selectedSlotIndex = 0;
  await t.wait(2);
  p.useItemInSlot(0);
  await t.wait(38);
  p.stopUsingItem();
  await t.wait(2);
}
const shake = async (t, p, times) => { for (let i = 0; i < times; i++) { p.isSneaking = true; await t.wait(3); p.isSneaking = false; await t.wait(3); } };

export const PARASITE = {
  /** A larva jumps, clings, bites, can be shaken off, pulled off, burnt off, and gets in after 5 or 10 seconds. */
  async cling(t) {
    world.setTimeOfDay(18000);
    const p = await t.player("Alex", { x: 3.5, y: 1, z: 3.5 });
    const attach = async () => {
      clear(t);
      await t.wait(5);
      t.dim.spawnEntity("rdp:larva", { x: 6.5, y: 1, z: 6.5 });
      const ok = await t.until(async () => (await state(t, p)).cling > 0, 300, 2);
      return ok ? system.currentTick : 0;
    };
    let from = system.currentTick, got = await attach();
    t.check(got, `a larva finds and grabs me (${got - from} ticks)`);
    await t.wait(14);
    let s = await state(t, p);
    t.check(/rdp.cling/.test(text(s.hud)), `text: ${text(s.hud)}`);
    t.check(p.getComponent("minecraft:rideable").getRiders().length === 1, "it really sits on the body");
    t.check(larvae(t)[0]?.getProperty("rdp:clinging") === true, "it plays the clinging pose");
    await shake(t, p, 4);
    await t.wait(4);
    s = await state(t, p);
    t.check(s.cling === 0 && !s.s && larvae(t).length === 1, `4 quick sneaks shake it off, it lives on: ${text(s)}`);
    // Tweezers
    got = await attach();
    t.give(p, "rdp:tweezers", 1, 0);
    p.selectedSlotIndex = 0;
    await t.wait(8);
    p.useItemInSlot(0);
    await t.wait(4);
    s = await state(t, p);
    t.check(got && s.cling === 0 && !s.s, `tweezers pull it off: ${text(s)}`);
    const tool = p.getComponent("minecraft:inventory").container.getItem(0), wear = tool?.getComponent("minecraft:durability");
    t.check(wear?.damage === 1, "tweezers wear out");
    // Jumping counts as well
    got = await attach();
    await t.wait(6);
    for (let i = 0; i < 5; i++) { p.jump(); await t.wait(13); }
    s = await state(t, p);
    t.check(got && s.cling === 0 && !s.s, "jumping shakes it off, too");
    // Fire
    got = await attach();
    await t.wait(5);
    p.setOnFire(2, true);
    await t.wait(5);
    s = await state(t, p);
    t.check(got && s.cling === 0 && !s.s && larvae(t).length === 0, `fire kills it: ${text(s)} larvae ${larvae(t).length}`);
    p.extinguishFire();
    // Doing nothing
    p.getComponent("minecraft:health").resetToMaxValue();
    got = await attach();
    const h0 = hp(p);
    let inside = await t.until(async () => ((await state(t, p)).s ? system.currentTick : 0), 300, 1);
    t.check(inside && Math.abs(inside - got - 100) < 8, `without a reaction it gets in after ${((inside - got) / 20).toFixed(1)} s`);
    t.check(h0 - hp(p) >= 2 && larvae(t).length === 0, `it bites meanwhile (${h0} -> ${hp(p)}) and is gone afterwards`);
    await act(t, p, "M.infection.cure(p); M.infection.stateOf(p).immune = 0; M.infection.stateOf(p).eaten = 0; return 1");
    await t.wait(25);
    // Full armour
    const gear = p.getComponent("minecraft:equippable");
    for (const [slot, id] of [["Head", "iron_helmet"], ["Chest", "iron_chestplate"], ["Legs", "iron_leggings"], ["Feet", "iron_boots"]]) gear.setEquipment(slot, new ItemStack("minecraft:" + id));
    p.getComponent("minecraft:health").resetToMaxValue();
    got = await attach();
    for (let i = 0; i < 6; i++) { await t.wait(30); s = await state(t, p); t.log("armour", i, text(s), "health", hp(p), "larvae", larvae(t).length); }
    inside = await t.until(async () => ((await state(t, p)).s ? system.currentTick : 0), 400, 1);
    t.check(inside && Math.abs(inside - got - 200) < 8, `with full armour after ${((inside - got) / 20).toFixed(1)} s`);
  },
  /** The whole course without a cure. Use --speed 20. */
  async stages(t) {
    const p = await t.player("Alex", { x: 3.5, y: 1, z: 3.5 });
    p.addEffect("saturation", 20, { amplifier: 1 });
    const minutes = Number(t.args.minutes ?? 12);
    await t.main(`M.settings.changeSettings({ deathMinutes: ${minutes} }); globalThis.said = []; const P = Object.getPrototypeOf(world), f = P.sendMessage; try { P.sendMessage = function (m) { said.push(m); return f.call(this, m); }; } catch (e) { said.push(String(e)); } return 1`);
    t.dim.spawnEntity("minecraft:villager_v2", { x: 5.5, y: 1, z: 5.5 });
    await act(t, p, "return M.infection.infect(p, 'food')");
    const start = system.currentTick, seen = [], hearts = [], huds = new Set(), fog = new Set();
    let stage = -1, eaten = -1, dead = 0, dropped = false, moved = 0, last = p.location, weakest = 20;
    const food = system.runInterval(() => { try { p.getComponent("minecraft:player.hunger").setCurrentValue(18); } catch {} }, 20);
    t.give(p, "minecraft:diamond_sword", 1, 0);
    while (system.currentTick - start < minutes * 1200 + 400) {
      const s = await state(t, p);
      const sec = ((system.currentTick - start) / 20);
      if (!s || !s.s || hp(p) <= 0) { dead = sec; break; }
      if (s.stage !== stage) { stage = s.stage; seen.push(`${stage}@${sec.toFixed(0)}s`); }
      if (s.s.eaten !== eaten) { eaten = s.s.eaten; hearts.push(`${eaten}@${sec.toFixed(0)}s`); }
      const h = text(s.hud).match(/rdp\.(body|cling)\.\w+/)?.[0];
      if (h) huds.add(h);
      for (const f of (await t.main(`return M.senses.sensesOf("${p.id}").fog`))) fog.add(f.replace(/\d+$/, ""));
      if (s.stage === 4) { const l = p.location; moved += Math.hypot(l.x - last.x, l.z - last.z); }
      last = p.location;
      weakest = Math.min(weakest, hp(p));
      if (hp(p) > 20 - eaten * 2 + 0.01) t.check(false, `heart limit broken: ${hp(p)} with ${eaten} eaten`);
      await t.wait(10);
    }
    system.clearRun(food);
    t.log("stages", seen.join(" "), "| hearts eaten", hearts.join(" "));
    t.log("texts", [...huds].join(" "), "| fog", [...fog].join(" "), "| moved by the worm", moved.toFixed(1));
    const k = minutes / 12, want = [0, 120, 300, 480, 630].map((x) => x * k), times = seen.map((x) => Number(x.split("@")[1].slice(0, -1)));
    t.check(seen.length === 5 && times.every((x, i) => Math.abs(x - want[i]) <= 3), "all five stages come at the right time");
    t.check(Math.abs(dead - 720 * k) <= 4, `death after ${dead.toFixed(0)} s`);
    t.check(eaten === 9, `hearts eaten at the end: ${eaten}`);
    t.check(moved > 3, "in stage 4 the legs move on their own");
    await t.wait(10);
    const babies = larvae(t).length, big = adults(t);
    t.check(big.length === 1 && babies >= 3 && babies <= 5, `adult ${big.length}, larvae ${babies}`);
    t.log("size of the adult", big[0]?.getComponent("minecraft:scale")?.value, big[0]?.getProperty("rdp:state"), "said", await t.main("return said"));
    t.check(/rdp.death.eaten/.test(text(await t.main("return said"))), "own death message");
    t.check(world.gameRules.showDeathMessages, "vanilla death messages are switched on again");
    const loose = t.loose();
    t.check(loose.includes("diamond_sword*1"), `the sword is not lost: ${loose}`);
    clear(t);
    p.respawn();
    await t.wait(20);
    const s = await state(t, p);
    t.check(!s.s && s.stage === 0 && hp(p) === 20, `healthy after respawn: ${text(s)} ${hp(p)}`);
    await t.main("M.settings.changeSettings({ deathMinutes: 12 }); return 1");
  },
  /** Every cure in every stage. */
  async cures(t) {
    const p = await t.player("Alex", { x: 3.5, y: 1, z: 3.5 });
    const mid = [0, 60, 200, 400, 560, 660];
    const reset = async (stage, more = "") => {
      clear(t);
      await act(t, p, `M.infection.forgetInfection(p.id); M.infection.infect(p, "food"); Object.assign(M.infection.stateOf(p), { t: ${mid[stage]}, since: 500, bite: 40, eaten: ${[0, 0, 1, 3, 6, 9][stage]} }); ${more} return 1`);
      p.getComponent("minecraft:health").resetToMaxValue();
      for (const e of p.getEffects()) p.removeEffect(e.typeId);
      await t.wait(4);
    };
    for (let stage = 1; stage <= 5; stage++) {
      // Bitter Tea
      await reset(stage);
      let a = await state(t, p);
      await eat(t, p, "rdp:bitter_tea");
      let b = await state(t, p);
      const t1 = b.s.t;
      await t.wait(100);
      let c = await state(t, p);
      t.check(b.s?.sleep > 170 && c.s.t === t1 && c.stage === stage, `tea, stage ${stage}: the clock stands still (${a.s.t.toFixed(0)} -> ${c.s.t.toFixed(0)}, sleeps ${c.s.sleep} s)`);
      // Worm Pills
      await reset(stage);
      await eat(t, p, "rdp:worm_pills");
      b = await state(t, p);
      if (stage <= 2) t.check(b.stage === 0 && b.s.immune > 290, `pills, stage ${stage}: cured`);
      else if (stage === 3) t.check(b.stage === 2, `pills, stage 3: back to stage ${b.stage}`);
      else t.check(b.stage >= 4 && b.s.t > mid[stage] - 64 && b.s.t < mid[stage] - 50, `pills, stage ${stage}: one minute won (${mid[stage]} -> ${b.s.t.toFixed(0)})`);
      // Surgery Kit
      await reset(stage);
      t.give(p, "rdp:surgery_kit", 1, 0);
      const h0 = hp(p);
      await t.wait(2);
      p.useItemInSlot(0);
      await t.wait(112);
      b = await state(t, p);
      const kit = p.getComponent("minecraft:inventory").container.getItem(0);
      if (stage < 3) t.check(b.stage === stage && kit?.typeId === "rdp:surgery_kit", `surgery, stage ${stage}: refused, kit kept`);
      else t.check(b.stage === 0 && !kit && larvae(t).length === 1 && hp(p) >= 1 && hp(p) <= Math.max(2, h0 / 2 + 0.1), `surgery, stage ${stage}: out, larvae ${larvae(t).length}, health ${h0} -> ${hp(p)}, slow ${p.getEffect("slowness")?.duration}`), stage < 3 || t.check(p.getEffect("slowness")?.duration > 350, `surgery, stage ${stage}: 20 s of slowness`);
      clear(t);
      // Serum
      await reset(stage);
      await eat(t, p, "rdp:serum");
      b = await state(t, p);
      t.check(b.stage === 0 && p.getEffect("weakness")?.duration > 1000, `serum, stage ${stage}: cured, weakness ${p.getEffect("weakness")?.duration} ticks`);
      // Blood Test
      await reset(stage);
      t.give(p, "rdp:blood_test", 1, 0);
      await t.wait(2);
      p.useItemInSlot(0);
      await t.wait(6);
      b = await state(t, p);
      t.check(new RegExp(`rdp.stage.${stage}`).test(text(b.hud)), `blood test, stage ${stage}: ${text(b.hud).replace(/"(translate|with|rawtext|text)":/g, "").slice(0, 130)}`);
    }
    // Moving stops the surgery
    await reset(4);
    t.give(p, "rdp:surgery_kit", 1, 0);
    await t.wait(2);
    p.useItemInSlot(0);
    await t.wait(20);
    p.teleport({ x: 6.5, y: 1, z: 6.5 });
    await t.wait(110);
    let b = await state(t, p);
    t.check(b.stage === 4 && p.getComponent("minecraft:inventory").container.getItem(0)?.typeId === "rdp:surgery_kit", "surgery stops when I move, the kit is kept");
    // Tweezers in the first minute
    for (const [v, since, want] of [[0.4, 30, 0], [0.6, 30, 1], [0.4, 90, 1]]) {
      await reset(1, `M.infection.stateOf(p).since = ${since};`);
      t.give(p, "rdp:tweezers", 1, 0);
      await random(t, v);
      await t.wait(12);
      p.useItemInSlot(0);
      await t.wait(4);
      await random(t);
      b = await state(t, p);
      t.check(b.stage === want, `tweezers ${since} s after the infection, chance ${v}: stage ${b.stage}`);
    }
    // Hearts grow back one every 20 seconds, no new infection for 5 minutes
    await reset(4);
    await act(t, p, "M.infection.cure(p); return 1");
    const e0 = (await state(t, p)).s.eaten;
    await t.wait(20 * 41);
    b = await state(t, p);
    t.check(e0 - b.s.eaten === 2, `hearts grow back: ${e0} -> ${b.s.eaten} after 41 s`);
    t.check((await act(t, p, "return M.infection.infect(p, 'food')")) === false, "no new infection while protected");
    await t.wait(20 * 265);
    t.check((await act(t, p, "return M.infection.infect(p, 'food')")) === true, "after 5 minutes it can happen again");
  },
  /** Food, water, hits and spores with fixed luck. */
  async ways(t) {
    const p = await t.player("Alex", { x: 3.5, y: 1, z: 3.5 });
    const fresh = () => act(t, p, "M.infection.forgetInfection(p.id); return 1");
    const got = async () => (await state(t, p)).stage > 0;
    const hungry = () => p.getComponent("minecraft:player.hunger").setCurrentValue(6);
    for (const [id, limit] of [["minecraft:beef", 0.1], ["minecraft:porkchop", 0.1], ["minecraft:chicken", 0.1], ["minecraft:mutton", 0.1], ["minecraft:rabbit", 0.1], ["minecraft:rotten_flesh", 0.25], ["rdp:infected_meat", 0.6], ["minecraft:cooked_beef", 0], ["rdp:seared_meat", 0], ["minecraft:bread", 0]]) {
      const r = [];
      for (const v of limit ? [limit - 0.02, limit + 0.02] : [0.001]) {
        await fresh();
        hungry();
        await random(t, v);
        await eat(t, p, id);
        r.push(await got());
        await random(t);
      }
      t.check(limit ? r[0] && !r[1] : !r[0], `${id}: ${limit * 100} percent ${r}`);
    }
    // Infected mobs
    const z = t.dim.spawnEntity("minecraft:zombie", { x: 5.5, y: 1, z: 3.5 });
    world.setTimeOfDay(18000);
    await t.wait(4);
    await t.main(`return M.hosts.infectHost(world.getEntity("${z.id}"))`);
    for (const [armour, v, want] of [[false, 0.09, true], [false, 0.11, false], [true, 0.045, true], [true, 0.06, false]]) {
      await fresh();
      const gear = p.getComponent("minecraft:equippable");
      for (const [slot, id] of [["Head", "iron_helmet"], ["Chest", "iron_chestplate"], ["Legs", "iron_leggings"], ["Feet", "iron_boots"]]) gear.setEquipment(slot, armour ? new ItemStack("minecraft:" + id) : undefined);
      p.getComponent("minecraft:health").resetToMaxValue();
      z.teleport({ x: 4.6, y: 1, z: 3.5 });
      await random(t, v);
      const h = hp(p);
      await t.until(() => hp(p) < h - 0.5, 200, 1);
      await t.wait(2);
      const r = await got();
      await random(t);
      t.check(r === want && hp(p) < h, `hit by an infected zombie, luck ${v}, armour ${armour}: ${r}`);
      p.teleport({ x: 3.5, y: 1, z: 3.5 });
    }
    z.remove();
    for (const slot of ["Head", "Chest", "Legs", "Feet"]) p.getComponent("minecraft:equippable").setEquipment(slot, undefined);
    // Spores of a nest, with and without a mask
    t.set(6, 1, 3, "rdp:nest_flesh");
    for (const [mask, want] of [[false, true], [true, false]]) {
      await fresh();
      p.getComponent("minecraft:equippable").setEquipment("Head", mask ? new ItemStack("rdp:gas_mask") : undefined);
      await random(t, 0.04);
      await t.wait(205);
      const r = await got();
      await random(t);
      const mine = (await state(t, p)).s?.how;
      t.check((mine === "spores") === want, `spores within 4 blocks, mask ${mask}: ${r} ${mine ?? ""}`);
    }
    p.getComponent("minecraft:equippable").setEquipment("Head", undefined);
    t.set(6, 1, 3, "minecraft:air");
    // Creative and spectator are safe
    await fresh();
    p.setGameMode(GameMode.Creative);
    await t.wait(3);
    t.check((await act(t, p, "return M.infection.infect(p, 'food')")) === false, "no infection in creative");
    await t.main("M.settings.changeSettings({ creativeInfection: true }); return 1");
    t.check((await act(t, p, "return M.infection.infect(p, 'food')")) === true, "unless it is switched on");
    await t.main("M.settings.changeSettings({ creativeInfection: false }); return 1");
  },
  /** Meals, hunger, totem, another death, saving, two players. */
  async rules(t) {
    const p = await t.player("Alex", { x: 3.5, y: 1, z: 3.5 }), q = await t.player("Kim", { x: 8.5, y: 1, z: 3.5 });
    const put = (who, o) => act(t, who, `M.infection.forgetInfection(p.id); M.infection.infect(p, "food"); Object.assign(M.infection.stateOf(p), ${JSON.stringify(o)}); return 1`);
    const hunger = (v) => p.getComponent("minecraft:player.hunger").setCurrentValue(v);
    // Real meal
    await put(p, { t: 200, bite: 30, eaten: 1, since: 500 });
    hunger(6);
    p.getComponent("minecraft:player.saturation").setCurrentValue(0);
    await t.wait(3);
    const a = await state(t, p);
    await eat(t, p, "minecraft:bread");
    let b = await state(t, p);
    t.check(b.s.bite > a.s.bite + 15 && b.s.bite < a.s.bite + 21, `bread delays the next heart by 20 s (${a.s.bite.toFixed(0)} -> ${b.s.bite.toFixed(0)}, 2 s passed)`);
    const now = p.getComponent("minecraft:player.hunger").currentValue;
    t.check(now >= 8 && now <= 9, `bread (5) gives only half from stage 2 on: 6 -> ${now}`);
    // Milk
    await eat(t, p, "minecraft:milk_bucket");
    b = await state(t, p);
    t.check(b.stage === 2, "milk does not help");
    // Empty hunger bar
    for (const [h, name] of [[18, "full"], [0, "empty"]]) {
      await put(p, { t: 310, bite: 40, eaten: 1, since: 500 });
      p.getComponent("minecraft:health").resetToMaxValue();
      const id = system.runInterval(() => { try { hunger(h); } catch {} });
      await t.wait(200);
      b = await state(t, p);
      system.clearRun(id);
      t.log(`${name} hunger bar: next heart after 10 s in ${b.s.bite.toFixed(0)} worm seconds (from 40)`);
      t.check(h ? Math.abs(b.s.bite - 30) < 2 : Math.abs(b.s.bite - 20) < 2.1, `${name} hunger bar: speed is right`);
    }
    hunger(20);
    // Totem
    clear(t);
    await put(p, { t: 716, eaten: 9, bite: 5, since: 900 });
    p.getComponent("minecraft:equippable").setEquipment("Offhand", new ItemStack("minecraft:totem_of_undying"));
    await t.wait(120);
    b = await state(t, p);
    t.check(hp(p) > 0 && b.stage === 3 && !p.getComponent("minecraft:equippable").getEquipment("Offhand"), `a totem saves me once and throws it back to stage 3: ${text(b.s)} health ${hp(p)}`);
    t.check(adults(t).length === 0, "and nothing hatches");
    // Two players
    await put(p, { t: 400, eaten: 3, since: 900 });
    await put(q, { t: 10, eaten: 0, since: 10 });
    await t.wait(60);
    const one = await state(t, p), two = await state(t, q);
    t.check(one.stage === 3 && two.stage === 1 && one.s.eaten >= 3 && two.s.eaten === 0, `two players, two infections: ${one.stage}/${two.stage}`);
    // Leaving and coming back
    const was = await act(t, p, "M.infection.saveInfection(p); const s = { ...M.infection.stateOf(p) }; M.infection.forgetInfection(p.id); return s");
    t.check((await state(t, p)).stage === 0, "(forgotten while away)");
    await t.wait(100);
    await act(t, p, "M.infection.loadInfection(p); return 1");
    b = await state(t, p);
    t.check(Math.abs(b.s.t - was.t) < 1.5 && b.s.eaten === was.eaten, `saved on the player, the clock stood still: ${was.t.toFixed(0)} -> ${b.s.t.toFixed(0)}`);
    // Another death from stage 3 on
    clear(t);
    p.kill();
    await t.wait(6);
    t.check(larvae(t).length === 1, `another death in stage 3 leaves ${larvae(t).length} larva`);
    clear(t);
    q.kill();
    await t.wait(6);
    t.check(larvae(t).length === 0, "in stage 1 nothing comes out");
    p.respawn();
    await t.wait(15);
    t.check((await state(t, p)).stage === 0, "death ends the infection");
  },
};
