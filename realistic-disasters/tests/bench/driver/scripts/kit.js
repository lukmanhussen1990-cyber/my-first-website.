import { world, system, GameMode, ItemStack, BlockVolume } from "@minecraft/server";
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
  async close() { for (const p of this.players) { try { p.disconnect(); } catch {} } this.players = []; await this.wait(3); }
}
