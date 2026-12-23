// Section 8 of the brief: disasters and the parasite together.
import { GameMode, system } from "@minecraft/server";
import { village } from "./t_disaster.js";
const at = (x, z, y = 1) => ({ x: x + 0.5, y, z: z + 0.5 });
const larvae = (t) => t.dim.getEntities({ type: "rdp:larva" });

async function start(t, kind, power, code = "", sea = false) {
  await village(t, sea ? { sea: true, pond: false, trees: 6 } : {});
  const p = await t.player("Alex", { x: 3.5, y: 1, z: -14.5 }, GameMode.Creative);
  await t.main(`for (const k of ["tickMs", "jobMs", "allMs"]) M.config.LIMIT[k] *= ${t.plan.speed}; ${code}; return 1`);
  t.go = () => t.main(`globalThis.dis = M.disaster.begin("${kind}", world.getDimension("overworld"), { x: 0, y: 1, z: 0 }, ${power}, { warn: "none" }); return 1`);
  return p;
}
const over = (t) => t.main("return !M.disaster.running.length");

export const CROSSES = {
  async mud(t) {
    const kind = t.args.kind ?? "flash_flood";
    await start(t, kind, 3, kind === "tsunami" ? "Object.assign(M.config.D.tsunami, { waves: [1,1,1,1,1], drain: 8 })" : "Object.assign(M.config.D.flash_flood, { rise: [2,2,2,2,2], hold: 3, drain: 8 })", kind === "tsunami");
    await t.go();
    let most = 0;
    t.check(await t.until(async () => { most = Math.max(most, larvae(t).length); return over(t); }, 4000, 10), `${kind} over`);
    t.check(most >= 2 && most <= 4, `${most} larvae in the mud`);
    const l = larvae(t)[0];
    if (l) t.log("one lies on", t.block(Math.floor(l.location.x), Math.floor(l.location.y - 0.3), Math.floor(l.location.z)));
  },
  async eggs(t) {
    await start(t, "meteor", 3, "M.config.D.meteor.eggs = 1; M.config.D.meteor.eggHatch = 20");
    await t.go();
    const box = [{ x: -10, y: -12, z: -10 }, { x: 10, y: 6, z: 10 }];
    t.check(await t.until(() => t.count(box, ["rdp:egg_cluster"]) > 0, 1200, 4), "the meteor carried an egg cluster");
    const from = system.currentTick;
    t.check(await t.until(() => larvae(t).length > 0, 900, 4), `it hatched after ${((system.currentTick - from) / 20).toFixed(1)} s (20 set): ${larvae(t).length} larvae`);
    t.check(t.count(box, ["rdp:egg_cluster"]) === 0, "the shell is gone");
    await t.until(() => over(t), 2000, 10);
  },
  async shake(t) {
    const kind = t.args.kind ?? "earthquake", power = Number(t.args.power ?? 4);
    await start(t, kind, power, "M.config.CROSS.quakeNest = 1");
    t.fill({ x: 24, y: 0, z: 18 }, { x: 28, y: 0, z: 22 }, "rdp:nest_flesh");
    for (const [x, z] of [[25, 19], [27, 21], [26, 20]]) t.set(x, 1, z, "rdp:egg_cluster");
    const worm = t.dim.spawnEntity("rdp:adult_worm", at(-40, 30));
    await t.wait(60);
    const far = Math.hypot(worm.location.x, worm.location.z);
    await t.go();
    let near = 999, most = 0, left = 9;
    await t.until(async () => { left = Math.min(left, t.count([{ x: 20, y: -12, z: 14 }, { x: 32, y: 6, z: 26 }], ["rdp:egg_cluster"])); if (worm.isValid) near = Math.min(near, Math.hypot(worm.location.x, worm.location.z)); most = Math.max(most, larvae(t).length); return over(t); }, 3000, 5);
    t.check(left === 0 && most > 0, `${kind} ${power}: the nest broke open, ${left} clusters left, ${most} larvae came out`);
    t.check(near < far - 15, `the worm came from ${far.toFixed(0)} to ${near.toFixed(0)} blocks`);
  },
  async throwing(t) {
    await start(t, "tornado", 4);
    await t.main(`M.larva.releaseLarvae(world.getDimension("overworld"), { x: 0, y: 1, z: 0 }, 4, { scatter: 0.4 }); return 1`);
    await t.go();
    const seen = new Map();
    await t.until(async () => { for (const e of larvae(t)) { const l = e.location, s = seen.get(e.id) ?? { high: 0, far: 0 }; s.high = Math.max(s.high, l.y); s.far = Math.max(s.far, Math.hypot(l.x, l.z)); seen.set(e.id, s); } return over(t); }, 3500, 3);
    const flown = [...seen.values()].filter((s) => s.high > 5);
    t.check(flown.length > 0, `${flown.length} of ${seen.size} larvae were carried off: ${[...seen.values()].map((s) => `up ${s.high.toFixed(0)} away ${s.far.toFixed(0)}`).join(", ")}`);
  },
  async swampstorm(t) {
    await start(t, "tornado", 3, "M.config.CROSS.tornadoLarvae = 1");
    await t.go();
    await t.main("dis.swamp = true; Object.defineProperty(dis, 'swamp', { get: () => true, set() {} }); return 1");
    let high = 0;
    t.check(await t.until(() => { for (const e of larvae(t)) high = Math.max(high, e.location.y); return high > 8; }, 1500, 2), `a tornado in a swamp throws larvae (highest ${high.toFixed(0)})`);
    await t.main("M.disaster.calm(); return 1");
  },
  async heat(t) {
    const kind = t.args.kind ?? "wildfire";
    await start(t, kind, 4, kind === "volcano" ? "Object.assign(M.config.D.volcano, { signs: 4, build: 8, after: 25, peak: [30,30,30,30,30] })" : "");
    await t.go();
    if (kind === "volcano") await t.until(() => t.main("return dis.part === 'peak'"), 3000, 5);
    else await t.wait(100);
    let put = 0;
    for (let i = 0; i < 12; i++) { const a = (i / 12) * 6.28, r = kind === "volcano" ? 38 : 8 + (i % 4) * 5; t.dim.spawnEntity("rdp:larva", at(Math.round(Math.cos(a) * r), Math.round(Math.sin(a) * r), 3)); put++; }
    const worm = t.dim.spawnEntity("rdp:adult_worm", at(12, -6, 3));
    const full = worm.getComponent("health").currentValue;
    let least = full;
    await t.until(async () => { if (worm.isValid) least = Math.min(least, worm.getComponent("health").currentValue); else least = 0; return over(t); }, 4000, 5);
    const left = larvae(t).length;
    t.check(left <= put / 2, `${kind}: ${left} of ${put} larvae survived; the adult lost ${(full - least).toFixed(0)} of ${full}`);
  },
  async cold(t) {
    await start(t, "blizzard", 4);
    await t.main(`M.larva.releaseLarvae(world.getDimension("overworld"), { x: 8, y: 1, z: 0 }, 3, { scatter: 0.2 }); return 1`);
    const worm = t.dim.spawnEntity("rdp:adult_worm", at(16, 0, 1));
    await t.go();
    let last = "";
    await t.until(async () => { const now = larvae(t).map((e) => `${e.getComponent("health").currentValue}@${Object.values(e.location).map((v) => v.toFixed(0))} ${t.block(Math.floor(e.location.x), Math.floor(e.location.y), Math.floor(e.location.z)).slice(10)}`).join(" | "); if (now !== last) t.log(last = now); return t.main("return dis.part === 'peak'"); }, 1500, 5);
    await t.wait(80);
    const slow = (e) => e.getEffect("slowness")?.amplifier ?? -1;
    t.check(larvae(t).length > 0 && larvae(t).every((e) => slow(e) >= 2) && slow(worm) >= 2, `slowed down: larvae ${larvae(t).map(slow)}, adult ${slow(worm)}`);
    await t.main("M.disaster.calm(); return 1");
    await t.wait(80);
    t.check(larvae(t).every((e) => slow(e) < 0), "and fast again afterwards");
  },
};
