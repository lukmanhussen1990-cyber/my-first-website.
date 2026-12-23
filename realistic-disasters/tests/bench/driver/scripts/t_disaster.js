import { world, system, GameMode } from "@minecraft/server";
const text = (o) => JSON.stringify(o ?? "");
const A = { x: -44, y: -16, z: -44 }, B = { x: 44, y: 16, z: 44 };
/** The order of the phases. Earthquakes have two to four aftershocks. */
const PARTS = {
  earthquake: /^signs,build,peak,fade(,after,shock){2,4},after$/, hurricane: /^signs,build,peak,eye,wall2,fade,after$/,
  other: /^signs,build,peak,fade,after$/,
};

/** A small village on a flat world: houses of wood and stone, trees, a hill with a cliff, a pond, a cave, chests, animals. */
export async function village(t, { hill = true, pond = true, cave = true, trees = 9, animals = true } = {}) {
  const wood = t.house(-14, -14, "minecraft:oak_planks", { roof: "minecraft:oak_planks" }), stone = t.house(6, 6, "minecraft:stone_bricks", { roof: "minecraft:stone_bricks" });
  t.house(8, -18, "minecraft:spruce_planks", { roof: "minecraft:spruce_planks", chest: false });
  for (const [x, z] of [[-18, 5], [-14, 14], [16, -6], [0, -22], [19, 2], [-4, 20], [-24, -8], [-28, 4], [2, 30]].slice(0, trees)) t.tree(x, z);
  if (hill) {
    t.fill({ x: 25, y: 1, z: -14 }, { x: 40, y: 6, z: 12 }, "minecraft:stone");
    t.fill({ x: 25, y: 7, z: -14 }, { x: 40, y: 8, z: 12 }, "minecraft:dirt");
    t.fill({ x: 25, y: 9, z: -14 }, { x: 40, y: 9, z: 12 }, "minecraft:grass_block");
    t.fill({ x: 25, y: 10, z: -6 }, { x: 28, y: 11, z: 2 }, "minecraft:sand");
    t.tree(35, -4, 10);
  }
  if (pond) {
    t.fill({ x: -36, y: -4, z: 16 }, { x: -24, y: 0, z: 28 }, "minecraft:sand");
    t.fill({ x: -35, y: -3, z: 17 }, { x: -25, y: 0, z: 27 }, "minecraft:water");
  }
  if (cave) t.fill({ x: -8, y: -12, z: 18 }, { x: 6, y: -8, z: 30 }, "minecraft:air");
  t.fill({ x: 16, y: 1, z: 18 }, { x: 16, y: 5, z: 18 }, "minecraft:oak_fence");
  if (animals) for (const [id, x, z] of [["cow", -4, 4], ["pig", 4, -8], ["cow", -8, 8], ["chicken", 2, 14]]) t.dim.spawnEntity("minecraft:" + id, { x, y: 1, z });
  await t.wait(10);
  return { wood, stone, cave: { x: -1.5, y: -12, z: 24.5 } };
}
export const DISASTER = {
  /** Any disaster from the first sign to the aftermath, then Restore Land. Arguments: kind, power, warn, dump, code, quick (shorter peak in seconds). */
  async full(t) {
    const began = Date.now(), kind = t.args.kind, power = Number(t.args.power ?? 3), at = { x: Number(t.args.x ?? 0), y: 1, z: Number(t.args.z ?? 0) };
    const home = await village(t);
    const p = await t.player("Inside", home.stone), q = await t.player("Out", { x: -3.5, y: 1, z: -10.5 }), c = await t.player("Deep", home.cave);
    for (const x of [q]) x.addEffect("resistance", 20000, { amplifier: 1, showParticles: false });
    const before = await t.snap("before", A, B), land = await t.surface(60), chests = t.chests(A, B), had = t.sum(A, B);
    await t.main(`M.config.LIMIT.tickMs *= ${t.plan.speed}; M.config.LIMIT.jobMs *= ${t.plan.speed}; M.config.LIMIT.allMs *= ${t.plan.speed}; ${t.args.quick ? `const c = M.config.D.${kind}; if (Array.isArray(c.peak)) c.peak = c.peak.map(() => ${t.args.quick});` : ""} ${t.args.code ?? ""}; globalThis.dis = M.disaster.begin("${kind}", world.getDimension("overworld"), ${text(at)}, ${power}, { warn: "${t.args.warn ?? "short"}" }); return 1`);
    if (t.args.methods) await t.profile(t.args.cls ?? `M.disaster.KINDS.${kind}`, t.args.methods.split("+"));
    const hud = [], fog = new Set(), loops = new Set(), slow = [], names = new Set(), seen = {}, low = { Inside: 20, Out: 20, Deep: 20 }, dead = new Set();
    let high = 0;
    const f = await t.follow(Number(t.args.max ?? 9000), async (s) => {
      const h = await t.main(`return world.getAllPlayers().map((q) => ({ n: q.name, hud: M.hud.visible(q.id), s: M.senses.sensesOf(q.id) }))`);
      for (const o of h) {
        for (const x of o.s?.fog ?? []) fog.add(x);
        for (const x of o.s?.loops ?? []) loops.add(x);
        if (o.n !== "Out") continue;
        const part = text(o.hud).match(new RegExp(`rdp\\.${kind}\\.(signs|build|peak|fade|after|shock|eye|wall2)`))?.[1];
        if (part && hud[hud.length - 1] !== part) hud.push(part);
      }
      for (const x of [p, q, c]) if (x.isValid) { const l = x.getComponent("minecraft:health").currentValue; if (l < low[x.name]) low[x.name] = l; if (l <= 0) dead.add(x.name); }
      if (q.isValid) high = Math.max(high, q.location.y);
      for (const e of t.effects()) seen[e.slice(4)] = Math.max(seen[e.slice(4)] ?? 0, t.effects().filter((i) => i === e).length);
      for (const d of s.list) names.add(d.kind);
      if (s.most.ms > 14 * t.plan.speed) slow.push(`${s.list[0]?.part}:${s.most.ms}`);
      if (t.args.dumpat && !names.has("dumped") && s.list[0]?.part === t.args.dumpat) { names.add("dumped"); await t.dump(`${kind}${power}_${t.args.dumpat}`, { x: -50, y: -26, z: -50 }, { x: 50, y: 30, z: 50 }); }
    });
    t.log("follow", { parts: f.parts.join(), ticks: f.ticks, most: f.most, ms: f.ms }, "hud", hud.join(), "slow", slow.slice(0, 5));
    t.log("fog", [...fog].join(" "), "| loops", [...loops].join(" "), "| effects", seen, "| running", [...names].join(" "), "| lowest health", low, "| highest", high.toFixed(1), "dead", [...dead].join());
    t.check(f.over && (PARTS[kind] ?? PARTS.other).test(f.parts.join()), `phases ${f.parts.join()} in ${(f.ticks / 20).toFixed(0)} s`);
    t.check(f.most.blocks <= 250 && f.most.particles <= 20 && f.most.debris <= 40, `limits: ${text(f.most)}`);
    await t.wait(80);
    t.check(t.effects().length === 0, `nothing left behind: ${t.effects()}`);
    const left = await t.main("return { debris: M.debris.debrisCount(), jobs: M.jobs.jobCount(), run: M.disaster.running.length, senses: world.getAllPlayers().map((p) => M.senses.sensesOf(p.id)) }");
    t.check(left.debris === 0 && left.jobs === 0 && left.run === 0 && left.senses.every((s) => !s.fog.length && !s.loops.length), `clean: ${text(left)}`);
    const has = t.sum(A, B), parts = [];
    for (const id of new Set([...Object.keys(had), ...Object.keys(has)])) if ((had[id] ?? 0) !== (has[id] ?? 0)) parts.push(`${id} ${had[id] ?? 0}>${has[id] ?? 0}`);
    t.log("changed", parts.join(", "));
    const now = t.chests({ x: -50, y: -40, z: -50 }, { x: 50, y: 30, z: 50 });
    t.check(now.map((c) => c.items).sort().join("|") === chests.map((c) => c.items).sort().join("|"), `chests keep everything: ${text(now)}`);
    const loose = t.loose().filter((x) => !/porkchop|beef|leather|ed_meat|mutton|wool|slime_ball|chicken|feather|egg|ed_flesh/.test(x));
    t.check(!loose.length, `no dropped items: ${loose.slice(0, 10)}`);
    t.log("changed columns", t.diff(land, await t.surface(60)).n, "health", [p, q, c].map((x) => `${x.name} ${x.isValid ? x.getComponent("minecraft:health").currentValue : "gone"}`).join(", "));
    if (t.args.methods) t.log(await t.profiled());
    t.log("took", ((Date.now() - began) / 1000 / t.plan.speed).toFixed(1), "s");
    if (t.args.dump) await t.dump(`${kind}${power}`, { x: -46, y: -14, z: -46 }, { x: 46, y: 18, z: 46 });
    await t.main("M.book.startRestore(world.getAllPlayers()[0]); return 1");
    const t0 = system.currentTick;
    await t.until(async () => !(await t.main("return M.disaster.busy.restoring")), 1500, 5);
    await t.wait(20);
    const d = await t.same(before), s = t.diff(land, await t.surface(60));
    t.check(d.n === 0 && s.n === 0, `Restore Land in ${system.currentTick - t0} ticks: ${d.n} blocks and ${s.n} columns differ ${d.some.concat(s.some).join(" / ")}`);
    t.check(text(t.chests(A, B)) === text(chests), "chests are where they were, with the same content");
  },
  /** The Calm Stone in the middle of it. Arguments: kinds (a+b+c), power, part. */
  async calm(t) {
    await village(t);
    const p = await t.player("Alex", { x: -3.5, y: 1, z: -14.5 }, GameMode.Creative);
    for (const kind of t.args.kinds.split("+")) for (const part of (t.args.part ?? "signs+build+peak+fade").split("+")) {
      await t.main(`const c = M.config.D.${kind}; if (Array.isArray(c.peak)) c.peak = c.peak.map(() => 6); if (Array.isArray(c.rise)) c.rise = c.rise.map(() => 2); M.disaster.begin("${kind}", world.getDimension("overworld"), { x: 0, y: 1, z: 0 }, ${t.args.power ?? 5}, { warn: "short" }); return 1`);
      const ok = await t.until(async () => (await t.main("return M.disaster.running[0]?.part")) === part, 2400, 4);
      await t.wait(25);
      await t.main("M.disaster.calm(); return 1");
      await t.wait(18);
      const r = await t.main("return { run: M.disaster.running.length, debris: M.debris.debrisCount(), senses: world.getAllPlayers().map((p) => M.senses.sensesOf(p.id)), jobs: M.jobs.jobCount() }");
      const good = ok && !r.run && !r.debris && !t.effects().length && r.senses.every((s) => !s.fog.length && !s.loops.length);
      const dry = system.currentTick;
      await t.until(async () => !(await t.main("return M.jobs.jobCount()")), 900, 5);
      const water = t.count([{ x: -56, y: -6, z: -56 }, { x: 56, y: 14, z: 56 }], ["minecraft:water", "minecraft:flowing_water"]);
      t.check(good, `${kind} stopped in "${part}" within a second: ${text(r)} ${t.effects()}`);
      if (/flood|tsunami|hurricane/.test(kind)) t.log("water left", water, "after", ((system.currentTick - dry) / 20).toFixed(1), "s");
      await t.main("M.undo.restoreLast && M.book.startRestore(world.getAllPlayers()[0]); return 1");
      await t.until(async () => !(await t.main("return M.disaster.busy.restoring")), 1500, 5);
      await t.wait(10);
    }
    t.check(p.isValid, "the player is still there");
  },
};

