// What a player sees, hears and feels: fog, camera shake and sound loops.
// Disasters and the parasite only say what they want in this tick; this file decides, blends and cleans up.
import { system, world } from "@minecraft/server";
import { settings } from "./settings.js";
import { clamp, safe } from "./util.js";
import { hear } from "./fx.js";

/** Every fog exists in this many steps, so that it never jumps. */
export const FOG_STEPS = 10;
const SHAKE = [0, 0.55, 1, 1.6];
/** Length of the loop sounds in ticks; the next one starts a little earlier and fades in. */
const LOOP = 60;

/**
 * @typedef {{name: string, step: number, at: number, side: number}} FogState
 * @typedef {{fog: Record<string, {name: string, k: number} | undefined>, shake: number, roll: number, loops: Map<string, {volume: number, from: any, pitch: number}>}} Wish
 * @typedef {{wish: Wish, fog: Record<string, FogState>, loops: Map<string, number>, flash: number}} Sense
 */
/** @type {Map<string, Sense>} */
const all = new Map();
const LAYERS = ["d", "p"]; // disaster, parasite (drawn on top)

const blank = () => /** @type {Wish} */ ({ fog: {}, shake: 0, roll: 0, loops: new Map() });
function of(player) {
  let s = all.get(player.id);
  if (!s) all.set(player.id, (s = { wish: blank(), fog: {}, loops: new Map(), flash: 0 }));
  return s;
}

/** Wants fog of a kind, k = 0 to 1. The thickest wish wins. */
export function wantFog(player, name, k, layer = "d") {
  const w = of(player).wish.fog, old = w[layer];
  if (k > 0 && (!old || k > old.k)) w[layer] = { name, k };
}
/** Wants the camera to shake. "roll" is the slow swaying of an earthquake. */
export function wantShake(player, k, roll = false) {
  const w = of(player).wish;
  if (roll) w.roll = Math.max(w.roll, k);
  else w.shake = Math.max(w.shake, k);
}
/** Wants a sound loop, louder or softer, from the direction of a place. */
export function wantLoop(player, id, volume, from = undefined, pitch = 1) {
  if (volume > 0.03) of(player).wish.loops.set(id, { volume: clamp(volume), from, pitch });
}
/** Colour over the whole screen for a moment. Times are in seconds. */
export function flash(player, [red, green, blue], fadeInTime, holdTime, fadeOutTime) {
  const s = of(player), now = system.currentTick;
  if (now < s.flash) return; // one flash at a time: no strobe light
  s.flash = now + 8;
  safe(() => player.camera.fade({ fadeColor: { red, green, blue }, fadeTime: { fadeInTime, holdTime, fadeOutTime } }));
}
/** A single jolt. */
export function jolt(player, strength, seconds, kind = "positional") {
  const k = strength * SHAKE[settings.shake];
  if (k > 0.01) safe(() => player.runCommand(`camerashake add @s ${Math.min(3, k).toFixed(2)} ${seconds} ${kind}`));
}

export function tickSenses(tick) {
  for (const player of world.getAllPlayers()) {
    const s = all.get(player.id);
    if (!s) continue;
    const { wish } = s;
    if (tick % 4 === 0) for (const layer of LAYERS) stepFog(player, s, layer, wish.fog[layer], tick);
    if (tick % 10 === 0) {
      if (wish.shake > 0.02) jolt(player, wish.shake, 0.65);
      if (wish.roll > 0.02) jolt(player, wish.roll, 0.8, "rotational");
    }
    for (const [id, w] of wish.loops) {
      if ((s.loops.get(id) ?? 0) > tick) continue;
      hear(player, id, w.from, w.volume, w.pitch);
      s.loops.set(id, tick + Math.round((LOOP - 10) / w.pitch));
    }
    for (const id of s.loops.keys()) if (!wish.loops.has(id)) {
      // Not wanted any more: the clip that is playing fades out by itself within three seconds.
      if (s.loops.get(id) < tick) s.loops.delete(id);
    }
    s.wish = blank();
  }
}

function stepFog(player, s, layer, want, tick) {
  const now = (s.fog[layer] ??= { name: "", step: 0, at: 0, side: 0 });
  const goal = want ? clamp(Math.round(want.k * FOG_STEPS), 1, FOG_STEPS) : 0;
  let { name, step } = now;
  if (want && name !== want.name && step <= 2) { name = want.name; step = Math.max(step, 1); }
  else if (want && name === want.name) step += Math.sign(goal - step);
  else if (step) step--;
  if (step === now.step && name === now.name) return;
  if (tick - now.at < (want && name === want.name && goal > step ? 8 : 4)) return;
  now.at = tick;
  now.step = step;
  now.name = step ? name : "";
  // The new fog goes on top first, then the old one is taken away: no clear moment in between.
  if (step) {
    const next = 1 - now.side;
    safe(() => player.runCommand(`fog @s push rdp:fog_${name}_${step} rdp_${layer}${next}`));
    safe(() => player.runCommand(`fog @s remove rdp_${layer}${now.side}`));
    now.side = next;
  } else for (const i of [0, 1]) safe(() => player.runCommand(`fog @s remove rdp_${layer}${i}`));
}

/** The bright moment of a lightning bolt: a very short white fog instead of a white screen. */
export function lightUp(player, ticks = 3) {
  safe(() => player.runCommand("fog @s push rdp:fog_flash rdp_f"));
  system.runTimeout(() => safe(() => player.isValid && player.runCommand("fog @s remove rdp_f")), ticks);
}

/** Takes everything away at once: fog, shaking and loops. */
export function clearSenses(player, layers = LAYERS) {
  const s = all.get(player.id);
  for (const l of layers) {
    for (const i of [0, 1]) safe(() => player.runCommand(`fog @s remove rdp_${l}${i}`));
    if (s) { s.fog[l] = { name: "", step: 0, at: 0, side: 0 }; s.wish.fog[l] = undefined; }
  }
  if (!layers.includes("d")) return;
  safe(() => player.runCommand("fog @s remove rdp_f"));
  safe(() => player.runCommand("camerashake stop @s"));
  if (!s) return;
  for (const id of s.loops.keys()) safe(() => player.runCommand(`stopsound @s ${id}`));
  s.loops.clear();
  s.wish = blank();
}
export const forgetSenses = (id) => { all.delete(id); };
/** For tests: the fog and the loops a player has right now. */
export function sensesOf(id) {
  const s = all.get(id);
  return s ? { fog: Object.values(s.fog).filter((f) => f.step).map((f) => f.name + f.step), loops: [...s.loops.keys()] } : { fog: [], loops: [] };
}
