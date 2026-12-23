// Big jobs in small steps. The engine would give one job half of every tick, so each tick starts
// a short system.runJob that ends as soon as the time or the block budget of the tick is used up.
import { system } from "@minecraft/server";
import { LIMIT } from "../config.js";
import { speed } from "./speed.js";

/** A step yields WAIT when it needs the block budget of the next tick, a number to sleep that many ticks. */
export const WAIT = "wait";

/** @type {{gen: Generator, tag: any, wake: number, done: boolean}[]} */
const tasks = [];
let pumping = false;

/** Starts a job. The tag says whom it belongs to, so that it can be stopped together with it. */
export function job(gen, tag = undefined) {
  const task = { gen, tag, wake: 0, done: false };
  tasks.push(task);
  return task;
}

export function cancelJobs(tag) {
  for (const t of tasks) if (tag === undefined || t.tag === tag) end(t);
}
function end(t) {
  if (t.done) return;
  t.done = true;
  try {
    t.gen.return(undefined);
  } catch { /* a job that is running right now ends by itself */ }
}
export const jobCount = () => tasks.length;

/** Called once per tick. */
export function pumpJobs() {
  for (let i = tasks.length - 1; i >= 0; i--) if (tasks[i].done) tasks.splice(i, 1);
  if (pumping || !tasks.some((t) => t.wake <= system.currentTick)) return;
  pumping = true;
  system.runJob(run());
}

function* run() {
  const tick = system.currentTick, start = Date.now(), limit = LIMIT.jobMs;
  try {
    for (let i = 0, idle = 0; idle < tasks.length; i++) {
      if (system.currentTick !== tick || Date.now() - start >= limit) return;
      const t = tasks[i % tasks.length];
      if (t.done || t.wake > tick) { idle++; continue; }
      idle = 0;
      let r;
      try {
        r = t.gen.next();
      } catch (e) {
        t.done = true;
        console.warn(`[RDP] job failed: ${e}\n${e?.stack ?? ""}`);
        continue;
      }
      if (r.done) t.done = true;
      else if (r.value === WAIT || speed.blocks <= 0) t.wake = tick + 1;
      else if (typeof r.value === "number") t.wake = tick + r.value;
      yield;
    }
  } finally {
    pumping = false;
  }
}
