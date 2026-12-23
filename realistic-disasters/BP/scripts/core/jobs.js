// Big jobs in small steps. The engine would give one job half of every tick, so each tick starts
// a short system.runJob that ends as soon as the time or the block budget of the tick is used up.
// When the game is busy it does not run jobs at all; then the work of the tick is done right here, with the same limits.
import { system } from "@minecraft/server";
import { LIMIT } from "../config.js";
import { speed } from "./speed.js";

/** A step yields WAIT when it needs the block budget of the next tick, a number to sleep that many ticks. */
export const WAIT = "wait";

/** "spent" is the time a job has used so far, divided by its weight: the one with the least is next. @type {{gen: Generator, tag: any, wake: number, done: boolean, spent: number, weight: number}[]} */
const tasks = [];
/** The run that was handed to the engine, the one it has not started yet, and for how long it is not asked again. */
let turn = 0, waiting = 0, own = 0;

/** Starts a job. The tag says whom it belongs to, so that it can be stopped together with it. A job with a higher weight gets more time. */
export function job(gen, tag = undefined, weight = 1) {
  const task = { gen, tag, wake: 0, done: false, spent: Math.min(1e9, ...tasks.filter((t) => !t.done).map((t) => t.spent)) % 1e9, weight };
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
  if (!tasks.some((t) => t.wake <= system.currentTick)) return;
  if (waiting) { waiting = 0; own = 40; }
  turn++;
  if (own > 0) { own--; for (const step of run(turn)) void step; return; }
  waiting = turn;
  system.runJob(run(turn));
}

function* run(mine) {
  if (mine !== turn) return;
  waiting = 0;
  const tick = system.currentTick, start = Date.now(), limit = Math.max(1.5, Math.min(LIMIT.jobMs, LIMIT.allMs - speed.used));
  let now = start, asked = start;
  for (;;) {
    if (mine !== turn || system.currentTick !== tick || now - start >= limit) return;
    let t;
    for (const o of tasks) if (!o.done && o.wake <= tick && (!t || o.spent < t.spent)) t = o;
    if (!t) return;
    let r;
    try {
      r = t.gen.next();
    } catch (e) {
      t.done = true;
      console.warn(`[RDP] job failed: ${e}\n${e?.stack ?? ""}`);
      continue;
    }
    const then = now;
    now = Date.now();
    t.spent += (now - then + 0.2) / t.weight;
    if (r.done) t.done = true;
    else if (r.value === WAIT || speed.blocks <= 0) t.wake = tick + 1;
    else if (typeof r.value === "number") {
      t.wake = tick + r.value;
      // Whoever has slept does not catch up.
      if (r.value > 4) for (const o of tasks) if (!o.done && o !== t) t.spent = Math.max(t.spent, o.spent);
    }
    // Asking the engine for more time costs time itself.
    if (now - asked > 1) { asked = now; yield; }
  }
}
