// Test copy only: answers questions of the test driver. Never shipped.
import { world, system } from "@minecraft/server";
import * as mc from "@minecraft/server";
import "@minecraft/server-gametest";
const M = {};
globalThis.M = M;
globalThis.mc = mc;
const parts = new Map();
system.afterEvents.scriptEventReceive.subscribe((e) => {
  if (e.id !== "rdpt:ask") return;
  const [id, i, n, ...rest] = e.message.split("|");
  const list = parts.get(id) ?? [];
  list[+i] = rest.join("|");
  parts.set(id, list);
  if (list.filter((x) => x !== undefined).length < +n) return;
  parts.delete(id);
  let out;
  const send = (o) => {
    const s = JSON.stringify(o) ?? "null", size = 1500, total = Math.max(1, Math.ceil(s.length / size));
    for (let k = 0; k < total; k++) system.sendScriptEvent("rdpt:reply", `${id}|${k}|${total}|${s.slice(k * size, (k + 1) * size)}`);
  };
  try {
    const f = new Function("world", "system", "mc", "M", list.join(""));
    out = f(world, system, mc, M);
    if (out && typeof out.then === "function") { out.then((v) => send({ v }), (err) => send({ e: String(err) + (err?.stack ?? "") })); return; }
    send({ v: out });
  } catch (err) { send({ e: String(err) + "\n" + (err?.stack ?? "") }); }
}, { namespaces: ["rdpt"] });
