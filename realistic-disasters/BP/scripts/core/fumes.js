// Smoke and ash in the lungs: coughing, slowness and a little damage, unless a gas mask is worn.
import { EntityDamageCause } from "@minecraft/server";
import { sound } from "./fx.js";
import { HUD, show } from "./hud.js";
import { wearMask } from "./mask.js";
import { hurt, mortal } from "./people.js";
import { rnd, safe, tr } from "./util.js";

/** Ticks that somebody has been breathing it. @type {Map<string, number>} */
const breathed = new Map();
/** Call it every 10 ticks for everybody in the area. "k" is the thickness, 0 to 1. */
export function inhale(player, k, text) {
  if (k < 0.3 || !mortal(player)) { breathed.delete(player.id); return; }
  if (wearMask(player, 0, 10)) return;
  const n = (breathed.get(player.id) ?? 0) + 10;
  breathed.set(player.id, n);
  if (n % 80 !== 40) return;
  sound(player.dimension, "rdp.body.cough", player.location, 0.9, rnd(0.95, 1.08));
  safe(() => player.addEffect("slowness", 40, { amplifier: 0, showParticles: false }));
  if (n > 100) hurt(player, k > 0.7 ? 2 : 1, EntityDamageCause.override);
  show(player, "smoke", tr(text), HUD.danger, 2.5);
}
