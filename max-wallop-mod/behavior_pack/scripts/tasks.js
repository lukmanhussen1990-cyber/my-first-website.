// Runs things that happen over several game ticks (20 per second).
/** @typedef {import('@minecraft/server').Entity} Entity */

/** @type {Set<{actor?: Entity, t: number, length: number, step: (t: number) => boolean | void, done?: () => void}>} */
const tasks = new Set();

/** @param {Entity} e */
export const health = (e) => (e.isValid ? e.getComponent('minecraft:health')?.currentValue ?? 0 : 0);

/**
 * Call `step` every tick for `length` ticks. It stops early if step returns true or the actor is gone.
 * `done` always runs at the end, whatever happened.
 * @param {Entity | undefined} actor @param {number} length
 * @param {(t: number) => boolean | void} step @param {() => void} [done]
 */
export function timeline(actor, length, step, done) {
  tasks.add({ actor, t: 0, length, step, done });
}

export function runTasks() {
  for (const task of tasks) {
    let over = !!task.actor && health(task.actor) <= 0;
    try {
      over = over || task.step(task.t) === true || ++task.t > task.length;
    } catch (e) {
      console.error(`[Max Wallop] ${e}\n${e?.stack ?? ''}`);
      over = true;
    }
    if (!over) continue;
    tasks.delete(task);
    try {
      task.done?.();
    } catch (e) {
      console.error(`[Max Wallop] ${e}\n${e?.stack ?? ''}`);
    }
  }
}
