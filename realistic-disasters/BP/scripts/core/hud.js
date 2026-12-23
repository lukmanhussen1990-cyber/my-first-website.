// One place decides what the action bar shows, so that messages never fight each other.
import { world } from "@minecraft/server";

/** Higher numbers win. */
export const HUD = { info: 1, radio: 2, disaster: 3, body: 4, danger: 6, urgent: 8 };

/** @type {Map<string, Map<string, {text: any, rank: number, until: number}>>} */
const lines = new Map();
/** @type {Map<string, {text: any, at: number}>} */
const shown = new Map();
let now = 0;

/** Shows a line for some seconds. The same slot is overwritten, different slots compete by rank. */
export function show(player, slot, text, rank = HUD.info, seconds = 3) {
  let mine = lines.get(player.id);
  if (!mine) lines.set(player.id, (mine = new Map()));
  mine.set(slot, { text, rank, until: now + seconds * 20 });
}
export const hide = (player, slot) => lines.get(player.id)?.delete(slot);
export function hideAll(slot) {
  for (const mine of lines.values()) mine.delete(slot);
}
export const forget = (id) => { lines.delete(id); shown.delete(id); };
/** What a player sees right now, for tests. */
export const visible = (id) => shown.get(id)?.text;

export function tickHud(tick) {
  now = tick;
  if (tick % 2) return;
  for (const player of world.getAllPlayers()) {
    const mine = lines.get(player.id);
    if (!mine?.size) { if (shown.get(player.id)?.text) shown.delete(player.id); continue; }
    let best;
    for (const [slot, line] of mine) {
      if (line.until < tick) mine.delete(slot);
      else if (!best || line.rank > best.rank) best = line;
    }
    const last = shown.get(player.id);
    if (!best) {
      if (last?.text) { player.onScreenDisplay.setActionBar(" "); shown.delete(player.id); }
      continue;
    }
    if (last && last.text === best.text && tick - last.at < 30) continue;
    player.onScreenDisplay.setActionBar(best.text);
    shown.set(player.id, { text: best.text, at: tick });
  }
}

/** A progress bar out of ten small blocks. */
export const bar = (part) => {
  const n = Math.max(0, Math.min(10, Math.round(part * 10)));
  return `§a${"|".repeat(n * 2)}§8${"|".repeat((10 - n) * 2)}§r`;
};
