import { world, system, GameMode, ItemStack, BlockVolume, EntityDamageCause, InputPermissionCategory } from "@minecraft/server";
const text = (o) => JSON.stringify(o ?? "");
const hp = (p) => (p.isValid ? p.getComponent("minecraft:health").currentValue : -1);
const worm = (t, e) => t.main(`const w = M.adult.wormOf({ id: "${e.id}" }); return w ? { state: w.state, size: w.size, place: w.place, heard: w.heard, prey: w.prey ? { hits: w.prey.hits, slips: w.prey.slips, taps: w.prey.taps, form: w.prey.form } : null, target: w.target?.id, up: w.up, meal: w.meal, stuck: w.stuck } : null`);
const act = (t, p, code) => t.main(`const p = world.getAllPlayers().find((q) => q.id === "${p.id}"); ${code}`);
const larvae = (t) => t.dim.getEntities({ type: "rdp:larva" });
const adults = (t) => t.dim.getEntities({ type: "rdp:adult_worm" });
const open = (p) => p.inputPermissions.isPermissionCategoryEnabled(InputPermissionCategory.Dismount);
const random = (t, v) => t.main(v === undefined ? "if (globalThis.realRandom) Math.random = realRandom; return 1" : `globalThis.realRandom ??= Math.random; Math.random = () => ${v}; return 1`);

export const ADULTS = {
  /** It hears me, digs towards me as a mound, warns and bursts out under me. */
  async hunt(t) {
    world.setTimeOfDay(18000);
    const p = await t.player("Alex", { x: 3.5, y: 1, z: 3.5 });
    const col = []; for (let y = 0; y > -8; y--) col.push(t.block(3, y, 3)?.slice(10)); t.log("ground", col.join(" "));
    const e = t.dim.spawnEntity("rdp:adult_worm", { x: 19.5, y: 1, z: 3.5 });
    await t.wait(22);
    await t.main(`const w = M.adult.wormOf({ id: "${e.id}" }); w.up = 0; return 1`);
    const line = [], start = system.currentTick;
    let was = "", mounds = 0, warned = 0, burst = 0, lift = 0, h0 = hp(p), hit = 0, rings = 0, far = 0;
    const walk = system.runInterval(() => { try { if (system.currentTick % 40 < 20) p.moveRelative(0, 1, 1); else p.moveRelative(0, -1, 1); if (system.currentTick % 30 === 0) p.jump(); } catch {} });
    await t.until(async () => {
      const w = await worm(t, e);
      if (!w) return true;
      const n = system.currentTick - start;
      if (w.state !== was) { line.push(`${n}:${w.state}`); if (w.state === "warn") warned = n; if (w.state === "burst" && warned && !burst) burst = n; was = w.state; }
      if (t.dim.getEntities({ type: "rdp:mound" }).length) mounds++;
      if (burst && !hit && hp(p) < h0) hit = h0 - hp(p);
      if (burst) lift = Math.max(lift, p.location.y);
      return burst && n > burst + 30;
    }, 1200, 1);
    system.clearRun(walk);
    t.log(line.join(" "), "| mound seen", mounds, "ticks | hp", h0, "->", hp(p), "| highest", lift.toFixed(1));
    t.check(/dive.*dig.*warn.*burst/.test(line.join(" ")), "it dives, digs, warns and bursts out");
    t.check(mounds > 10, "a moving mound can be seen");
    t.check(burst - warned >= 18 && burst - warned <= 24, `warning before the attack: ${burst - warned} ticks`);
    t.check(hit >= 3, `it hurts: ${hit.toFixed(1)}`);
    t.check(lift > 3, `it throws me into the air: ${lift.toFixed(1)}`);
    e.remove();
    await t.wait(30);
    t.check(t.dim.getEntities({ type: "rdp:mound" }).length === 0, "no mound is left over");
  },
  /** A closed house with a stone floor: it circles outside and never gets in. */
  async inside(t) {
    world.setTimeOfDay(18000);
    const p = await t.player("Alex", { x: 4.5, y: 1, z: 24.5 });
    t.house(0, 20, "minecraft:stone_bricks", { w: 9, h: 5, window: undefined, chest: false });
    t.fill({ x: 0, y: 0, z: 20 }, { x: 8, y: 0, z: 28 }, "minecraft:stone_bricks");
    t.fill({ x: 4, y: 1, z: 20 }, { x: 4, y: 2, z: 20 }, "minecraft:stone_bricks");
    p.teleport({ x: 4.5, y: 1, z: 24.5 });
    const e = t.dim.spawnEntity("rdp:adult_worm", { x: 18.5, y: 1, z: 24.5 });
    await t.wait(22);
    let was = "", inn = 0, near = 0;
    const line = [], hop = system.runInterval(() => { try { if (system.currentTick % 24 === 0) p.jump(); } catch {} }), start = system.currentTick;
    await t.until(async () => {
      const w = await worm(t, e), l = e.location;
      if (w.state !== was) { line.push(`${system.currentTick - start}:${w.state}@${l.x.toFixed(0)},${l.z.toFixed(0)}`); was = w.state; }
      if (l.x > 0 && l.x < 9 && l.z > 20 && l.z < 29 && l.y > 0 && l.y < 5) inn++;
      if (Math.hypot(l.x - 4, l.z - 24) < 9) near++;
      return false;
    }, 2400, 2);
    system.clearRun(hop);
    t.log(line.slice(0, 30).join(" "));
    t.check(inn === 0 && hp(p) === 20, `it was near the house for ${near * 2} of 2400 ticks and never inside, my health ${hp(p)}`);
  },
  /** Never through a stone floor. */
  async floor(t) {
    world.setTimeOfDay(18000);
    const kind = String(t.args.kind ?? "stone_bricks");
    t.fill({ x: -6, y: 0, z: -6 }, { x: 12, y: 0, z: 12 }, "minecraft:" + kind);
    const p = await t.player("Alex", { x: 3.5, y: 1, z: 3.5 });
    const e = t.dim.spawnEntity("rdp:adult_worm", { x: 18.5, y: 1, z: 3.5 });
    await t.wait(22);
    const start = system.currentTick, came = [], line = [];
    let was = "", through = 0;
    const hop = system.runInterval(() => { try { if (system.currentTick % 24 === 0) p.jump(); p.addEffect("resistance", 100, { amplifier: 10 }); } catch {} });
    await t.until(async () => {
      const w = await worm(t, e), l = e.isValid ? e.location : undefined;
      if (!w || !l) return true;
      if (w.state !== was) { line.push(`${system.currentTick - start}:${w.state}@${l.x.toFixed(0)},${l.z.toFixed(0)}`); if (w.state === "burst") { came.push(l); if (l.x > -6 && l.x < 13 && l.z > -6 && l.z < 13) through++; } was = w.state; }
      return false;
    }, 2400, 1);
    system.clearRun(hop);
    t.log(line.slice(0, 40).join(" "));
    t.check(through === 0, `${kind}: it came up ${came.length} times, never through the floor (${through})`);
  },
  /** Swallowed: free by hits, free by presses, dead inside, saved by a totem, and the controls work afterwards. */
  async swallow(t) {
    world.setTimeOfDay(18000);
    const p = await t.player("Alex", { x: 3.5, y: 1, z: 3.5 });
    await t.main(`globalThis.said = []; const P = Object.getPrototypeOf(world), f = P.sendMessage; P.sendMessage = function (m) { said.push(m); return f.call(this, m); }; return 1`);
    let e;
    const eaten = async () => {
      for (const x of [...adults(t), ...larvae(t)]) x.remove();
      await act(t, p, "M.infection.forgetInfection(p.id); return 1");
      p.getComponent("minecraft:health").resetToMaxValue();
      p.teleport({ x: 3.5, y: 1, z: 3.5 });
      await t.wait(25);
      e = t.dim.spawnEntity("rdp:adult_worm", { x: 5.5, y: 1, z: 3.5 });
      await t.wait(22);
      return act(t, p, `const e = world.getEntity("${e.id}"), w = M.adult.wormOf(e); if (!w) return "no worm"; return w.prey ? true : M.adult.swallow(w, p)`);
    };
    const inside = () => e.isValid && e.getComponent("minecraft:rideable").getRiders().some((r) => r.id === p.id);
    // By hits
    let ok = await eaten();
    await t.wait(4);
    t.check(ok === true && inside() && !open(p), `swallowed: inside ${inside()}, the dismount button is blocked`);
    t.check(/rdp.gut/.test(text(await t.main(`return M.hud.visible("${p.id}")`))), "text and progress bar");
    t.check((await t.main(`return M.senses.sensesOf("${p.id}").fog`)).some((f) => /gut/.test(f)), "dark red view");
    const h0 = hp(p);
    let hits = 0;
    for (; hits < 9 && inside(); hits++) { p.attackEntity(e); await t.wait(12); }
    await t.wait(3);
    let w = await worm(t, e);
    t.check(!inside() && open(p) && hp(p) > 0, `free after ${hits} hits, dismount works again, health ${h0} -> ${hp(p).toFixed(1)}`);
    // By presses
    ok = await eaten();
    await t.wait(4);
    let n = 0;
    for (; n < 12 && inside(); n++) { p.isSneaking = true; await t.wait(3); p.isSneaking = false; await t.wait(3); }
    t.check(ok === true && !inside() && open(p) && n <= 9, `free after ${n} presses`);
    // Damage over time and death
    ok = await eaten();
    const from = system.currentTick, h1 = hp(p);
    await t.wait(82);
    t.check(Math.abs(h1 - hp(p) - 4) <= 1, `one heart every two seconds: ${h1} -> ${hp(p).toFixed(1)} after 4 s`);
    await t.until(() => hp(p) <= 0, 200, 1);
    t.check(hp(p) <= 0 && Math.abs(system.currentTick - from - 160) < 12, `dead after ${((system.currentTick - from) / 20).toFixed(1)} s`);
    t.check(/rdp.death.swallowed/.test(text(await t.main("return said"))), "own death message");
    await t.wait(5);
    p.respawn();
    await t.wait(15);
    t.check(open(p) && hp(p) === 20 && (await t.main(`return M.senses.sensesOf("${p.id}").fog`)).length === 0, "after respawn everything is normal");
    // Totem inside
    ok = await eaten();
    p.getComponent("minecraft:equippable").setEquipment("Offhand", new ItemStack("minecraft:totem_of_undying"));
    p.getComponent("minecraft:health").setCurrentValue(3);
    await t.wait(90);
    t.check(hp(p) > 0 && !inside() && open(p), `a totem saves me inside, too: health ${hp(p).toFixed(1)}`);
    // The worm dies while I am inside
    ok = await eaten();
    await t.wait(6);
    e.kill();
    await t.wait(4);
    t.check(ok === true && open(p) && hp(p) > 0, "the worm dies: I am free");
    // A boat afterwards
    for (const x of adults(t)) x.remove();
    p.teleport({ x: 3.5, y: 1, z: 3.5 });
    const boat = t.dim.spawnEntity("minecraft:boat", { x: 4.5, y: 1, z: 3.5 });
    await t.wait(5);
    boat.getComponent("minecraft:rideable").addRider(p);
    await t.wait(5);
    const on = boat.getComponent("minecraft:rideable").getRiders().length;
    p.isSneaking = true;
    await t.wait(5);
    p.isSneaking = false;
    p.jump();
    await t.wait(5);
    t.log(`boat: riders ${on} -> ${boat.getComponent("minecraft:rideable").getRiders().length} (a test player cannot press the leave button)`);
    // Infection after an escape: half of the time
    for (const [v, want] of [[0.45, true], [0.55, false]]) {
      ok = await eaten();
      await t.wait(4);
      await random(t, v);
      for (let i = 0; i < 9 && inside(); i++) { p.attackEntity(e); await t.wait(12); }
      const s = await act(t, p, "return M.infection.stateOf(p)?.how ?? null");
      await random(t);
      t.check((s === "swallowed") === want, `infected after the escape, luck ${v}: ${s}`);
    }
  },
  /** Eats animals, grows, suffers in the sun and in fire, drops its things. */
  async growth(t) {
    world.setTimeOfDay(18000);
    const e = t.dim.spawnEntity("rdp:adult_worm", { x: 3.5, y: 1, z: 3.5 });
    const p = await t.player("Alex", { x: 30.5, y: 1, z: 30.5 }, GameMode.Creative);
    await t.wait(10);
    const sizes = [];
    for (let i = 0; i < 8; i++) {
      const cow = t.dim.spawnEntity("minecraft:cow", { x: e.location.x + 1, y: 1, z: e.location.z });
      await t.main(`const w = M.adult.wormOf({ id: "${e.id}" }); w.meal = 0; w.up = 1e9; w.state = "above"; return 1`);
      const gone = await t.until(() => !cow.isValid, 200, 2);
      sizes.push(`${(await worm(t, e)).size}${gone ? "" : "!"}`);
      if (cow.isValid) cow.remove();
    }
    t.log("sizes", sizes.join(" "), "scale", e.getComponent("minecraft:scale")?.value);
    t.check(sizes[4] === "1.5" && sizes[7] === "1.5", "grows with every meal, at most to 1.5");
    const pet = t.dim.spawnEntity("minecraft:cow", { x: e.location.x + 1, y: 1, z: e.location.z });
    pet.nameTag = "Bella";
    await t.main(`const w = M.adult.wormOf({ id: "${e.id}" }); w.meal = 0; return 1`);
    await t.wait(60);
    t.check(pet.isValid, `a cow with a name is not swallowed (health ${pet.isValid ? hp(pet) : "-"})`);
    if (pet.isValid) pet.remove();
    // Fire: double damage. Normal hit for comparison.
    e.getComponent("minecraft:health").resetToMaxValue();
    const before = hp(e);
    e.applyDamage(10, { cause: EntityDamageCause.entityAttack });
    const a = before - hp(e);
    await t.wait(15);
    const b0 = hp(e);
    e.applyDamage(10, { cause: EntityDamageCause.fire });
    const b = b0 - hp(e);
    t.check(Math.abs(b - 2 * a) < 0.5, `normal hit ${a}, fire ${b}`);
    // Sun: on a hard floor it cannot escape into the ground
    t.fill({ x: -20, y: 0, z: -20 }, { x: 28, y: 0, z: 28 }, "minecraft:stone");
    world.setTimeOfDay(6000);
    const stay = system.runInterval(() => { try { t.main(`const w = M.adult.wormOf({ id: "${e.id}" }); if (w) { w.up = 1e9; w.since = system.currentTick; } return 1`); } catch {} }, 10);
    await t.wait(20);
    const s0 = hp(e);
    t.log("in the sun", text(await worm(t, e)), text(e.location), "above", t.dim.getBlockAbove({ x: e.location.x, y: e.location.y + 1, z: e.location.z })?.typeId ?? "sky", world.getTimeOfDay(), text(await t.main(`const e = world.getEntity("${e.id}"); return [M.larva.daylight(), M.disaster.raining(), M.people.coverOf(e), e.isInWater]`)));
    await t.wait(100);
    const lost = s0 - hp(e);
    system.clearRun(stay);
    t.check(lost >= 4 && lost <= 6, `sun: ${lost} health in 5 s`);
    t.fill({ x: -20, y: 0, z: -20 }, { x: 28, y: 0, z: 28 }, "minecraft:dirt");
    await t.main(`const w = M.adult.wormOf({ id: "${e.id}" }); w.up = 0; w.since = 0; return 1`);
    const down = await t.until(async () => /dive|dig|rest/.test((await worm(t, e))?.state ?? ""), 200, 5);
    t.check(down, "by day it goes back into the ground");
    // Loot
    await t.main(`const w = M.adult.wormOf({ id: "${e.id}" }); return 1`);
    e.triggerEvent("rdp:surface");
    e.teleport({ x: 3.5, y: 1, z: 3.5 });
    await t.wait(2);
    e.applyDamage(1000, { cause: EntityDamageCause.entityAttack, damagingEntity: p });
    await t.wait(30);
    t.log("drops", t.loose(), "xp", t.dim.getEntities({ type: "minecraft:xp_orb" }).length);
    t.check(/worm_gland/.test(t.loose()) && /worm_teeth/.test(t.loose()), "drops gland and teeth");
  },
  /** Infected animals. */
  async hosts(t) {
    const p = await t.player("Alex", { x: 3.5, y: 1, z: 3.5 }, GameMode.Creative);
    const cows = [];
    for (let i = 0; i < 11; i++) cows.push(t.dim.spawnEntity(["minecraft:cow", "minecraft:pig", "minecraft:sheep", "minecraft:villager_v2", "minecraft:zombie"][i % 5], { x: 8 + i * 1.5, y: 1, z: 10 }));
    world.setTimeOfDay(18000);
    await t.wait(5);
    const r = [];
    for (const c of cows) r.push(await t.main(`return M.hosts.infectHost(world.getEntity("${c.id}"))`));
    t.check(r.filter(Boolean).length === 8, `at most 8 hosts: ${r.filter(Boolean).length}`);
    t.check((await t.main(`return M.hosts.infectHost(world.getEntity("${t.dim.spawnEntity("minecraft:chicken", { x: 5, y: 1, z: 9 }).id}"))`)) === false, "chickens cannot be hosts");
    const left = await t.main(`return M.hosts.hostLeft(world.getEntity("${cows[0].id}"))`);
    t.check(left >= 300 && left <= 480, `a host lives ${(left / 60).toFixed(1)} minutes`);
    // Fire heals
    cows[1].setOnFire(3, true);
    await t.wait(45);
    t.check(!cows[1].isValid || !cows[1].hasTag("rdp_host"), "fire kills the worm inside");
    // Bursting
    const at = cows[0].location;
    await t.main(`const e = world.getEntity("${cows[0].id}"); e.removeTag("rdp_host"); M.hosts.forgetHosts(); return M.hosts.infectHost(e, 3)`);
    const s = await t.until(() => !cows[0].isValid || hp(cows[0]) <= 0, 200, 2);
    await t.wait(4);
    t.check(s && larvae(t).length >= 2 && larvae(t).length <= 4, `the host dies, ${larvae(t).length} larvae come out`);
    await t.wait(20);
    t.check(/infected_meat/.test(t.loose()), `infected meat: ${t.loose()}`);
    // Blood test on an animal
    for (const x of larvae(t)) x.remove();
    const cow = t.dim.spawnEntity("minecraft:cow", { x: 3.5, y: 1, z: 6 });
    await t.main(`return M.hosts.infectHost(world.getEntity("${cow.id}"), 200)`);
    t.give(p, "rdp:blood_test", 1, 0);
    p.selectedSlotIndex = 0;
    p.lookAtEntity(cow);
    await t.wait(6);
    p.useItemInSlot(0);
    await t.wait(4);
    t.log("blood test on a cow", text(await t.main(`return M.hud.visible("${p.id}")`)));
    t.check(/rdp.test.host/.test(text(await t.main(`return M.hud.visible("${p.id}")`))), "the blood test works on animals");
    // A killed host drops infected meat; a burnt one does not
    for (const x of t.dim.getEntities({ type: "minecraft:item" })) x.remove();
    cow.applyDamage(100, { cause: EntityDamageCause.entityAttack });
    await t.wait(25);
    t.check(/infected_meat/.test(t.loose()), "a killed host drops infected meat");
    // One in fifty
    for (const [v, want] of [[0.019, 1], [0.021, 0]]) {
      for (const c of t.dim.getEntities({ families: ["cow"] })) c.remove();
      await t.main("M.hosts.forgetHosts(); return 1");
      await random(t, v);
      const c = t.dim.spawnEntity("minecraft:cow", { x: 14, y: 1, z: 14 });
      await t.wait(90);
      await random(t);
      t.check(Number(c.hasTag("rdp_host")) === want, `met for the first time, luck ${v}: host ${c.hasTag("rdp_host")}`);
      await random(t, 0.001);
      await t.wait(90);
      await random(t);
      t.check(Number(c.hasTag("rdp_host")) === want, "asked only once");
    }
  },
  /** The nest grows, stays small, hatches, burns and leaves buildings alone. */
  async nest(t) {
    // A cave with a brick wall and a wooden floor on one side.
    t.fill({ x: -2, y: 0, z: 20 }, { x: 14, y: 8, z: 36 }, "minecraft:stone");
    t.fill({ x: 0, y: 1, z: 22 }, { x: 12, y: 5, z: 34 }, "minecraft:air");
    t.fill({ x: 0, y: 0, z: 22 }, { x: 3, y: 0, z: 34 }, "minecraft:oak_planks");
    t.fill({ x: -1, y: 1, z: 21 }, { x: -1, y: 5, z: 35 }, "minecraft:brick_block");
    const p = await t.player("Alex", { x: -20.5, y: 1, z: 3.5 });
    const parts = () => { const r = {}; for (let x = -2; x <= 14; x++) for (let y = 0; y <= 8; y++) for (let z = 20; z <= 36; z++) { const id = t.block(x, y, z) ?? ""; if (/^rdp:/.test(id) || id === "minecraft:chest") r[id.replace(/.*:/, "")] = (r[id.replace(/.*:/, "")] ?? 0) + 1; } return r; };
    const sum = (o) => (o.nest_flesh ?? 0) + (o.egg_cluster ?? 0) + (o.slime_threads ?? 0);
    const ok = await t.main(`return M.nest.startNest(world.getDimension("overworld"), { x: 8, y: 1, z: 28 }, 16, true)`);
    await t.wait(60);
    const a = parts();
    t.check(ok && a.nest_flesh >= 12 && a.chest === 1, `a new nest: ${text(a)}`);
    const box = [];
    for (let x = 0; x <= 12; x++) for (let z = 22; z <= 34; z++) if (t.block(x, 1, z) === "minecraft:chest") box.push(...[...Array(27).keys()].map((i) => t.dim.getBlock({ x, y: 1, z }).getComponent("minecraft:inventory").container.getItem(i)).filter(Boolean).map((i) => `${i.typeId.replace(/.*:/, "")}*${i.amount}`));
    t.log("loot", box.join(" "));
    t.check(box.length >= 3, "loot in the middle");
    // Growth, hurried up
    await t.main(`globalThis.grower = system.runInterval(() => { const d = world.getDimension("overworld"); for (let x = -1; x <= 13; x++) for (let y = 0; y <= 6; y++) for (let k = 0; k < 2; k++) { const z = 21 + Math.floor(Math.random() * 15), b = d.getBlock({ x, y, z }); if (b=== "rdp:nest_flesh") M.nest.growNest(b, M.config.NEST.limit); } }, 1); return 1`);
    await t.wait(500);
    await t.main("system.clearRun(grower); return 1");
    const b = parts();
    t.check(sum(b) > sum(a) && sum(b) <= 41, `grown to ${sum(b)} blocks: ${text(b)}`);
    let planks = 0, bricks = 0;
    for (let z = 22; z <= 34; z++) { for (let x = 0; x <= 3; x++) if (t.block(x, 0, z) === "minecraft:oak_planks") planks++; for (let y = 1; y <= 5; y++) if (t.block(-1, y, z) === "minecraft:brick_block") bricks++; }
    t.check(planks === 52 && bricks === 65, `buildings are not eaten: planks ${planks}/52, bricks ${bricks}/65`);
    // Eggs: sneaking does not wake them
    const egg = []; for (let x = 0; x <= 12; x++) for (let y = 1; y <= 5; y++) for (let z = 22; z <= 34; z++) if (t.block(x, y, z)=== "rdp:egg_cluster") egg.push({ x, y, z });
    t.log("eggs", egg.length);
    if (egg.length) {
      const g = egg[0];
      p.isSneaking = true;
      p.teleport({ x: g.x + 2.5, y: g.y, z: g.z + 0.5 });
      await t.main(`globalThis.realInfect = 1; return 1`);
      await t.wait(120);
      t.check(t.block(g.x, g.y, g.z) === "rdp:egg_cluster" && larvae(t).length === 0, "sneaking past the eggs is safe");
      p.isSneaking = false;
      await t.wait(120);
      t.check(t.block(g.x, g.y, g.z) !== "rdp:egg_cluster" && larvae(t).length >= 1, `walking wakes them: ${larvae(t).length} larvae`);
      for (const x of larvae(t)) x.remove();
      p.teleport({ x: -20.5, y: 1, z: 3.5 });
    }
    // Fire
    const c = parts();
    let f; for (let x = 0; x <= 12 && !f; x++) for (let z = 22; z <= 34 && !f; z++) if (t.block(x, 0, z)=== "rdp:nest_flesh") f = { x, y: 0, z };
    await t.main(`M.nest.burnNest(world.getDimension("overworld"), ${text(f)}); return 1`);
    await t.wait(100);
    const d = parts();
    t.check(sum(d) === 0, `fire destroys the whole nest: ${sum(c)} -> ${sum(d)}, burning ${d.wildfire ?? 0}`);
    await t.until(() => !(parts().wildfire ?? 0), 1200, 20);
    t.check(!(parts().wildfire ?? 0), `the fire goes out by itself: ${text(parts())}`);
  },
};
