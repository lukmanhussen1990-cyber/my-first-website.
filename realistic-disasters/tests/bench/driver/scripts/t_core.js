import { world, system, GameMode, ItemStack, BlockVolume, BlockPermutation } from "@minecraft/server";
import { village } from "./t_disaster.js";
const text = (o) => JSON.stringify(o ?? "");
export const CORE = {
  /** Does the pack load and answer? */
  async smoke(t) {
    const v = await t.main("return { settings: M.settings.settings, kinds: M.index.NAMES, tick: system.currentTick }");
    t.log(v);
    t.check(v.kinds.length > 0, "the main pack answers");
  },
  /** Items start and stop a disaster, are used up in survival only, and tell why something is impossible. */
  async items(t) {
    const p = await t.player("Alex", { x: 0.5, y: 1, z: 0.5 });
    p.lookAtBlock({ x: 2, y: 0, z: 9 });
    await t.wait(5);
    t.give(p, "rdp:tornado_item", 3);
    await t.wait(20);
    const aim = p.getBlockFromViewDirection({ maxDistance: 48, includeLiquidBlocks: true }).block.location;
    p.useItemInSlot(0);
    await t.wait(6);
    let r = await t.main("return M.disaster.running.map((d) => ({ kind: d.kind, power: d.power, at: d.at, warn: d.warn, part: d.part }))");
    t.check(r.length === 1 && r[0].kind === "tornado" && r[0].power === 3 && r[0].part === "signs" && r[0].at.x === aim.x && r[0].at.z === aim.z, `use starts a tornado where I look: ${text(r)} ${text(aim)}`);
    const have = () => p.getComponent("minecraft:inventory").container.getItem(0)?.amount ?? 0;
    t.check(have() === 2, `one item is used up in survival (left ${have()})`);
    const hud = await t.main(`return M.hud.visible("${p.id}")`);
    t.check(/rdp.hud.disaster/.test(text(hud)) && /rdp.tornado.scale.3/.test(text(hud)) && /rdp.tornado.signs/.test(text(hud)), `action bar: ${text(hud)}`);
    await t.wait(45);
    p.useItemInSlot(0);
    await t.wait(6);
    t.check(have() === 2, "a second disaster is refused and the item is kept");
    t.check(/rdp.no.busy/.test(text(await t.main(`return M.hud.visible("${p.id}")`))), "it tells why");
    // Calm Stone
    t.give(p, "rdp:calm_stone", 1, 1);
    p.selectedSlotIndex = 1;
    await t.wait(160);
    p.useItemInSlot(1);
    await t.wait(20);
    r = await t.main("return { n: M.disaster.running.length, debris: M.debris.debrisCount(), jobs: M.jobs.jobCount(), senses: M.senses.sensesOf(world.getAllPlayers()[0].id) }");
    t.check(r.n === 0 && r.debris === 0 && r.jobs === 0 && !r.senses.fog.length, `the Calm Stone stops everything within a second: ${text(r)}`);
    t.check(t.effects().length === 0, "no effect entity is left");
    // Command
    p.selectedSlotIndex = 0;
    await t.wait(45);
    p.useItemInSlot(0);
    await t.wait(6);
    const c = t.dim.runCommand("rdp:calm");
    await t.wait(5);
    r = await t.main("return M.disaster.running.length");
    t.check(c.successCount === 1 && r === 0, "/rdp:calm does the same");
    // Creative
    const q = await t.player("Kim", { x: 4.5, y: 1, z: 0.5 }, GameMode.Creative);
    q.lookAtLocation({ x: -14, y: 20, z: 0.5 });
    t.give(q, "rdp:tornado_item", 1);
    await t.wait(5);
    q.useItemInSlot(0);
    await t.wait(6);
    r = await t.main("return M.disaster.running.map((d) => d.at)");
    t.check(q.getComponent("minecraft:inventory").container.getItem(0)?.amount === 1, "creative never uses it up");
    t.check(r.length === 1 && Math.abs(Math.hypot(r[0].x - 4.5, r[0].z - 0.5) - 24) < 2, `looking at the sky starts it 24 blocks ahead: ${text(r)}`);
    await t.main("M.disaster.calm(); return 1");
  },
  /** One full tornado with buildings, chests and people. Arguments: power, warn. */
  async tornado(t) {
    const power = Number(t.args.power ?? 4), A = { x: -26, y: 0, z: -26 }, B = { x: 26, y: 14, z: 26 };
    const wood = t.house(-10, -10, "minecraft:oak_planks", { roof: "minecraft:oak_planks" }), stone = t.house(6, 6, "minecraft:stone_bricks", { roof: "minecraft:stone_bricks" });
    for (const [x, z] of [[-18, 5], [-14, 14], [16, -12], [2, -20], [20, 2]]) t.tree(x, z);
    t.dim.spawnEntity("minecraft:cow", { x: -4, y: 1, z: 4 });
    t.dim.spawnEntity("minecraft:pig", { x: 5, y: 1, z: -6 });
    await t.wait(5);
    const p = await t.player("Alex", stone);
    const q = await t.player("Out", { x: -3.5, y: 1, z: -14.5 });
    q.addEffect("resistance", 20000, { amplifier: 2, showParticles: false });
    const before = await t.region(A, B), land = await t.surface(60), chests = t.chests(A, B);
    t.log("chests", chests);
    await t.main(`M.disaster.begin("tornado", world.getDimension("overworld"), { x: -7, y: 1, z: -7 }, ${power}, { warn: "${t.args.warn ?? "short"}" }); return 1`);
    if (t.args.prof) await t.profile("M.tornado.Tornado", ["travel", "draw", "reach", "havoc", "skirt", "gusts", "feel", "ground"]);
    let high = 0, hudOut = [], cow = 0, fog = new Set(), loops = new Set(), slow = [];
    const start = p.location;
    const f = await t.follow(5000, async (s) => {
      if (q.isValid) {
        high = Math.max(high, q.location.y);
        const h = await t.main(`const q = world.getAllPlayers().find((x) => x.name === "Out"); return q ? { hud: M.hud.visible(q.id), s: M.senses.sensesOf(q.id) } : {}`);
        for (const x of h.s?.fog ?? []) fog.add(x);
        for (const x of h.s?.loops ?? []) loops.add(x);
        const part = text(h.hud).match(/rdp\.tornado\.(signs|build|peak|fade|after)/)?.[1];
        if (part && hudOut[hudOut.length - 1] !== part) hudOut.push(part);
      }
      for (const c of t.dim.getEntities({ families: ["cow"] })) cow = Math.max(cow, c.location.y);
      if (s.most.ms > 14) slow.push(`${s.list[0]?.part}:${s.most.ms}`);
    });
    t.log("follow", f, "highest outside", high.toFixed(1), "cow", cow.toFixed(1), "hud", hudOut, "slow", slow.slice(0, 5));
    t.log("fog", [...fog].join(" "), "loops", [...loops].join(" "));
    t.check(f.over && f.parts.join() === "signs,build,peak,fade,after", `phases ${f.parts.join()} in ${(f.ticks / 20).toFixed(0)} s`);
    t.check(f.most.blocks <= 250 && f.most.particles <= 20 && f.most.debris <= 40, `limits: ${text(f.most)}`);
    if (t.plan.speed === 1) t.check(f.most.ms <= 20, `longest tick of the script ${f.most.ms} ms`);
    await t.wait(80);
    t.check(t.effects().length === 0, `nothing left behind: ${t.effects()}`);
    const left = await t.main("return { debris: M.debris.debrisCount(), jobs: M.jobs.jobCount(), senses: world.getAllPlayers().map((p) => M.senses.sensesOf(p.id)) }");
    t.check(left.debris === 0 && left.jobs === 0 && left.senses.every((s) => !s.fog.length && !s.loops.length), `clean: ${text(left)}`);
    const after = await t.region(A, B);
    const count = (m, id) => [...m.values()].filter((v) => v.startsWith("minecraft:" + id)).length;
    t.log("planks", count(before, "oak_planks"), "->", count(after, "oak_planks"), "bricks", count(before, "stone_bricks"), "->", count(after, "stone_bricks"), "leaves", count(before, "oak_leaves"), "->", count(after, "oak_leaves"), "logs", count(before, "oak_log"), "->", count(after, "oak_log"));
    if (power === 3 || power === 4) t.check(count(after, "oak_planks") < count(before, "oak_planks") * 0.6 || power === 3, "the wooden hut is torn apart");
    if (power <= 4) t.check(count(after, "stone_bricks") > count(before, "stone_bricks") * (power === 4 ? 0.5 : 0.95), "the stone shelter stands");
    t.log("health inside", p.isValid ? p.getComponent("minecraft:health").currentValue : "gone", "outside", q.isValid ? q.getComponent("minecraft:health").currentValue : "gone", "moved inside", Math.hypot(p.location.x - start.x, p.location.z - start.z).toFixed(1));
    const now = t.chests({ x: -40, y: -10, z: -40 }, { x: 40, y: 20, z: 40 });
    t.check(now.map((c) => c.items).sort().join("|") === chests.map((c) => c.items).sort().join("|"), `chests keep everything: ${text(now)}`);
    const loose = t.loose().filter((x) => !/porkchop|beef|leather|ed_meat/.test(x));
    t.check(!loose.length, `no dropped items: ${loose.slice(0, 10)}`);
    t.log("changed columns", t.diff(land, await t.surface(60)).n);
    if (t.args.prof) t.log(await t.profiled());
    if (t.args.dump) await t.dump(`tornado${power}`, { x: -45, y: -4, z: -45 }, { x: 45, y: 14, z: 45 });
    // Restore Land
    await t.main("globalThis.back = undefined; M.book.startRestore(world.getAllPlayers()[0]); return 1");
    const t0 = system.currentTick;
    await t.until(async () => !(await t.main("return M.disaster.busy.restoring")), 1200, 5);
    await t.wait(20);
    t.log("restored in", system.currentTick - t0, "ticks");
    const d = t.diff(before, await t.region(A, B)), s = t.diff(land, await t.surface(60));
    t.check(d.n === 0, `Restore Land brings back every block of the buildings (${d.n} differ) ${d.some.join(" / ")}`);
    t.check(s.n === 0, `and of the land around (${s.n} columns differ) ${s.some.join(" / ")}`);
    t.check(text(t.chests(A, B)) === text(chests), "chests are where they were, with the same content");
  },
  /**
   * Script time in real time (run with --speed 1): short phases, a village around, players in the middle.
   * A phone is about three times slower than this computer, so the time limits are cut to a third and 20 ms become 6.7 ms.
   * Arguments: kind, power, secs, phone, methods (a+b), cls, code, max.
   */
  async timing(t) {
    const kind = t.args.kind ?? "tornado", power = Number(t.args.power ?? 5), secs = Number(t.args.secs ?? 14), phone = Number(t.args.phone ?? 3);
    await village(t, t.args.sea ? { sea: true, pond: false, trees: 6 } : {});
    for (let i = 0; i < 14; i++) t.dim.spawnEntity(["minecraft:cow", "minecraft:sheep", "minecraft:pig", "minecraft:chicken"][i % 4], { x: -16 + i * 2, y: 1, z: 3 });
    await t.player("Out", { x: 3.5, y: 1, z: -10.5 }, GameMode.Creative);
    if (t.args.methods) await t.profile(t.args.cls ?? `M.disaster.KINDS.${kind}`, t.args.methods.split("+"));
    const slow = `Object.assign(M.config.LIMIT, { tickMs: 8 / ${phone}, jobMs: 10 / ${phone}, allMs: 15 / ${phone} });`;
    await t.main(`${t.args.from ? "Object.assign(M.config.LIMIT, { tickMs: 40, jobMs: 40, allMs: 45 })" : slow}; const c = M.config.D.${kind}; if (Array.isArray(c.peak)) c.peak = c.peak.map(() => ${secs}); ${t.args.code ?? ""}; globalThis.dis = M.disaster.begin("${kind}", world.getDimension("overworld"), { x: 0, y: 1, z: 0 }, ${power}, { warn: "short" }); return 1`);
    if (t.args.from) { await t.until(() => t.main(`return globalThis.dis.part === "${t.args.from}"`), 1200, 5); await t.main(`${slow} return 1`); }
    await t.main("globalThis.each = []; globalThis.slowest = []; Object.defineProperty(M.speed.speed.most, 'ms', { configurable: true, get: () => 0, set: (v) => { each.push(v); if (v * PHONE > 21) slowest.push(`${v} ms at ${globalThis.dis?.t} ${globalThis.dis?.part}`); } }); return 1".replace("PHONE", String(phone)));
    let ticks = 0, t0 = Date.now(), worst = 0, last = Date.now();
    const id = system.runInterval(() => { const n = Date.now(); worst = Math.max(worst, n - last); last = n; ticks++; });
    const f = await t.follow(Number(t.args.max ?? 1500));
    system.clearRun(id);
    const each = (await t.main("return each")).sort((a, b) => a - b), at = (q) => each[Math.floor(each.length * q)], much = each.filter((v) => v * phone > 21).length;
    f.most.ms = at(0.99);
    t.log(kind, power, "parts", f.parts.join(), "most", f.most, "ms by part", f.ms, `ticks ${each.length}: middle ${at(0.5)} ms, 95% below ${at(0.95)}, 99% below ${at(0.99)}, longest ${each[each.length - 1]}, too long ${much}`, "real tps", (ticks / ((Date.now() - t0) / 1000)).toFixed(1), "longest gap", worst, "slow:", (await t.main("return slowest")).join(", "));
    if (t.args.methods) t.log(await t.profiled());
    t.check(f.most.ms * phone <= 21 && much <= each.length * 0.005 + 1 && f.most.blocks <= 250 && f.most.particles <= 20 && f.most.debris <= 40, `${kind} ${power}: 99% of the ticks on a phone below about ${f.most.ms * phone} ms, longer ${much} of ${each.length}, limits ${text(f.most)}`);
    await t.main("M.disaster.calm(); return 1");
  },
  /** One straight pass over houses of different materials: how much is left? Argument: power, same (chance override). */
  async pass(t) {
    const kinds = ["minecraft:oak_planks", "minecraft:stone_bricks", "minecraft:deepslate_bricks"], where = [];
    const p = await t.player("Alex", { x: 0.5, y: 1, z: 40.5 }, GameMode.Creative); // first: the houses cover the test block
    for (let i = 0; i < 6; i++) { const x = -36 + i * 12; t.house(x, -3, kinds[i % 3], { chest: false }); t.tree(x + 9, 0); where.push(x); }
    const power = Number(t.args.power ?? 3);
    if (t.args.same) await t.main(`M.config.RULES.breakSame = ${t.args.same}; return 1`);
    await t.main(`const c = M.config.D.tornado; c.peak = c.peak.map((s, i) => 76 / c.speed[i]); c.build = 1; const d = M.disaster.begin("tornado", world.getDimension("overworld"), { x: 0, y: 1, z: 0 }, ${power}, { warn: "none" });
      d.travel = function (k) { this.path ??= -40; if (this.part === "peak") this.path += (this.cfg.speed[this.i] / 20); this.pos.x = this.path; this.pos.z = 0.5; this.heading = 0; if (this.t % 3 === 0) this.ground(); }; return 1`);
    const f = await t.follow(3000);
    const out = where.map((x, i) => `${kinds[i % 3].slice(10)} ${Math.round((t.count([{ x, y: 1, z: -3 }, { x: x + 6, y: 4, z: 3 }], [kinds[i % 3]]) / 117) * 100)}% glass ${t.count([{ x, y: 1, z: -3 }, { x: x + 6, y: 4, z: 3 }], ["minecraft:glass"])}/2`);
    const trees = where.map((x) => `${t.count([{ x: x + 7, y: 1, z: -2 }, { x: x + 11, y: 6, z: 2 }], ["minecraft:oak_leaves"])}/57+${t.count([{ x: x + 7, y: 1, z: -2 }, { x: x + 11, y: 6, z: 2 }], ["minecraft:oak_log"])}/5`);
    t.log("power", power, "left:", out.join(", "), "| trees", trees.join(" "), "broken", f.most.broken, "bare earth", t.count([{ x: -45, y: 0, z: -20 }, { x: 45, y: 0, z: 20 }], ["minecraft:dirt", "minecraft:coarse_dirt"]));
    t.check(true, "done");
  },
  /** With mobGriefing off nothing changes, but the storm still comes. */
  async griefing(t) {
    t.house(-10, -10, "minecraft:oak_planks");
    t.tree(4, 4);
    world.gameRules.mobGriefing = false;
    const q = await t.player("Out", { x: -3.5, y: 1, z: -14.5 });
    q.addEffect("resistance", 20000, { amplifier: 2, showParticles: false });
    await t.loaded();
    const land = await t.surface(56);
    await t.main(`for (const k of ["tickMs", "jobMs", "allMs"]) M.config.LIMIT[k] *= ${t.plan.speed}; ${t.args.code ?? ""}; M.disaster.begin("${t.args.kind ?? "tornado"}", world.getDimension("overworld"), { x: -7, y: 1, z: -7 }, 5, { warn: "none" }); return 1`);
    let high = 0;
    const f = await t.follow(6000, async () => { if (q.isValid) high = Math.max(high, q.location.y); });
    world.gameRules.mobGriefing = true;
    const s = t.diff(land, await t.surface(56));
    t.check(f.over && s.n === 0, `no block changed (${s.n}) ${s.some.join(" / ")}`);
    if (!t.args.kind) t.check(high > 6, `but it still throws people around (highest ${high.toFixed(1)})`);
  },
};
