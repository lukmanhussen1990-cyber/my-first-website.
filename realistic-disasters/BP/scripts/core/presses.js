// Counts quick presses of sneak and jump. On a touch screen sneak is a switch, so every change counts there.
import { InputMode, world } from "@minecraft/server";
import { safe } from "./util.js";

/** @type {Map<string, {sneak: boolean, jump: boolean, list: number[]}>} */
const keys = new Map();

export function tickPresses(tick) {
  for (const p of world.getAllPlayers()) {
    const sneak = p.isSneaking, jump = p.isJumping;
    let k = keys.get(p.id);
    if (!k) keys.set(p.id, (k = { sneak, jump, list: [] }));
    const touch = sneak !== k.sneak && !sneak && safe(() => p.inputInfo.lastInputModeUsed) === InputMode.Touch;
    if ((sneak && !k.sneak) || touch || (jump && !k.jump)) k.list.push(tick);
    k.sneak = sneak;
    k.jump = jump;
    while (k.list.length && tick - k.list[0] > 200) k.list.shift();
  }
}
/** Number of presses since a tick. */
export const pressesSince = (player, tick) => keys.get(player.id)?.list.filter((t) => t > tick).length ?? 0;
export const forgetPresses = (id) => { keys.delete(id); };
