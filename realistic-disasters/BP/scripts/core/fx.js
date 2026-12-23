// Particles and sounds. Both are counted or thinned out so that the phone keeps up.
import { MolangVariableMap, system } from "@minecraft/server";
import { clamp, dist } from "./util.js";
import { speed } from "./speed.js";

/** @type {MolangVariableMap | undefined} */
let map;
/**
 * Shows a particle effect. "where" is a dimension (everybody sees it) or one player (only this player sees it).
 * "vars" become variables of the particle file, for example {size: 2} is variable.size.
 */
export function spark(where, id, pos, vars = undefined) {
  if (speed.particles < 1 || (speed.quality < 1 && Math.random() > speed.quality)) return false;
  speed.particles--;
  try {
    if (vars) {
      map ??= new MolangVariableMap();
      for (const k in vars) map.setFloat(`variable.${k}`, vars[k]);
      where.spawnParticle(id, pos, map);
    } else where.spawnParticle(id, pos);
    return true;
  } catch {
    return false; // not loaded
  }
}

/** A sound at a place. */
export function sound(dim, id, pos, volume = 1, pitch = 1) {
  try {
    dim.playSound(id, pos, { volume, pitch });
  } catch { /* not loaded */ }
}

/** A sound that one player hears from the direction of "from", however far away that is. */
export function hear(player, id, from, volume = 1, pitch = 1) {
  if (volume < 0.02 || !player.isValid) return;
  const h = player.getHeadLocation();
  let location = h;
  if (from) {
    const d = dist(h, from), k = d > 6 ? 6 / d : 1;
    location = { x: h.x + (from.x - h.x) * k, y: h.y + (from.y - h.y) * k, z: h.z + (from.z - h.z) * k };
  }
  try {
    player.playSound(id, { location, volume, pitch });
  } catch { /* leaving the world */ }
}

/** A loud event: everybody hears it, later and weaker the further away it is. "near" sounds inside 40 blocks, "far" beyond. */
export function boom(dim, at, { near, far = near, volume = 1, reach = 160, delay = 0.1, pitch = 1 }) {
  for (const player of dim.getPlayers()) {
    const d = dist(player.location, at);
    if (d > reach) continue;
    const loud = volume * clamp(1.15 - d / reach, 0.08, 1);
    const go = () => hear(player, d < 40 ? near : far, at, loud, pitch * (1 - (d / reach) * 0.15));
    if (d * delay < 1) go();
    else system.runTimeout(go, Math.round(d * delay));
  }
}

/** Colours of flying dust, by the ground it comes from. */
const DUST = [
  [/snow|ice|water|calcite|diorite|quartz/, [0.93, 0.96, 1]],
  [/red_sand|terracotta|hardened_clay|nether|red_/, [0.74, 0.4, 0.22]],
  [/sand|end_stone|birch|bone|hay/, [0.87, 0.78, 0.56]],
  [/stone|gravel|andesite|tuff|concrete|cobble|brick|clay/, [0.56, 0.55, 0.53]],
  [/deepslate|basalt|blackstone|coal|ash|charred|obsidian/, [0.26, 0.25, 0.27]],
  [/leaves|moss|vine|grass$|fern/, [0.36, 0.45, 0.2]],
];
const dusty = new Map();
/** Red, green and blue of the dust that a block gives off. */
export function dustOf(id) {
  let c = dusty.get(id);
  if (!c) dusty.set(id, (c = DUST.find(([test]) => /** @type {RegExp} */ (test).test(id))?.[1] ?? [0.5, 0.38, 0.25]));
  return c;
}
