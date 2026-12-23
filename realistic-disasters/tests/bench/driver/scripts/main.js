import { world, system, BlockVolume } from "@minecraft/server";
import * as gt from "@minecraft/server-gametest";
import { PLAN } from "./plan.js";
import { TESTS } from "./tests.js";
import { T } from "./kit.js";

const say = (o) => console.warn("##T " + JSON.stringify(o));
gt.register("rdpt", "bench", (test) => {
  (async () => {
    for (const name of PLAN.tests) {
      const t = new T(test, name, PLAN, say);
      const fn = TESTS[name];
      if (!fn) { t.check(false, "unknown test"); continue; }
      say({ k: "log", m: `--- ${name}` });
      try { await fn(t); } catch (e) { t.check(false, `crashed: ${e} ${e?.stack ?? ""}`); }
      try { await t.close(); } catch (e) { t.check(false, `close: ${e} ${e?.stack ?? ""}`); }
    }
    say({ k: "done" });
  })();
}).maxTicks(2000000).structureName("rdpt:empty").padding(0);

world.afterEvents.worldLoad.subscribe(() => {
  const o = world.getDimension("overworld");
  o.runCommand("tickingarea add circle 0 0 0 4 bench true");
  world.structureManager.createEmpty("rdpt:empty", { x: 1, y: 1, z: 1 });
  const wait = system.runInterval(() => {
    let ok = false;
    try { ok = !!o.getBlock({ x: 0, y: 1, z: 0 }); } catch {}
    if (!ok) return;
    system.clearRun(wait);
    const y = PLAN.world === "flat" ? 1 : (o.getTopmostBlock({ x: 0, z: 0 })?.y ?? 80) + 1;
    try {
      const r = o.runCommand(`execute positioned 0 ${y} 0 run gametest run rdpt:bench`);
      say({ k: "log", m: `gametest started at y ${y}: ${r.successCount}` });
    } catch (e) { say({ k: "log", m: `gametest command failed: ${e}` }); say({ k: "done" }); }
  }, 5);
});
