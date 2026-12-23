// Medicine and tools against the worm.
import { EntityDamageCause, world } from "@minecraft/server";
import { CURE } from "../config.js";
import { HUD, bar, hide, show } from "../core/hud.js";
import { hear, sound, spark } from "../core/fx.js";
import { alive, hurt } from "../core/people.js";
import { chance, dist, safe, tr } from "../core/util.js";
import { cure, saveInfection, setBack, stageOf, stateOf, timeLeft } from "./infection.js";
import { clingers, releaseLarvae, tearOff } from "./larva.js";
import { hostLeft } from "./hosts.js";

const say = (player, key, ...v) => show(player, "cure", tr(key, ...v), HUD.urgent, 4);

/** Pulls off a clinging larva, or tries to get a fresh worm out. Returns true when the tweezers were really used. */
export function tweezers(player) {
  const [c] = clingers(player);
  if (c) {
    tearOff(c, 4);
    hide(player, "cling");
    sound(player.dimension, "rdp.worm.squish", player.location, 1, 1.1);
    say(player, "rdp.cure.pulled");
    return true;
  }
  const s = stateOf(player);
  if (!s || s.t < 0) { say(player, "rdp.cure.nothing"); return false; }
  if (s.since > CURE.tweezersWindow) { say(player, "rdp.cure.deep"); return false; }
  if (s.tried) { say(player, "rdp.cure.slipped"); return false; }
  s.tried = true;
  hurt(player, 1);
  if (!chance(CURE.tweezersChance)) { say(player, "rdp.cure.slipped"); saveInfection(player); return true; }
  cure(player);
  sound(player.dimension, "rdp.worm.squish", player.location, 1, 1.1);
  say(player, "rdp.cure.out");
  return true;
}

/** Bitter Tea: the worm sleeps and the clock stops. */
export function tea(player) {
  const s = stateOf(player);
  if (!s || s.t < 0) { say(player, "rdp.cure.tea_healthy"); return; }
  s.sleep = Math.max(s.sleep, CURE.teaSleep);
  saveInfection(player);
  say(player, "rdp.cure.tea");
}

/** Worm Pills: enough for a young worm, only a delay for an old one. */
export function pills(player) {
  const stage = stageOf(player);
  if (!stage) { say(player, "rdp.cure.pills_healthy"); return; }
  if (stage <= 2) { cure(player); say(player, "rdp.cure.pills"); hear(player, "mob.zombie.unfect", undefined, 0.4, 1.4); return; }
  if (stage === 3) { setBack(player, { stage: 2 }); say(player, "rdp.cure.pills_back"); return; }
  setBack(player, { seconds: CURE.pillsDelay });
  say(player, "rdp.cure.pills_late");
}

/** Serum: works in every stage, but it knocks you out for a while. */
export function serum(player) {
  safe(() => player.addEffect("weakness", CURE.serumWeak * 20, { amplifier: 1 }));
  safe(() => player.addEffect("slowness", 100, { amplifier: 1 }));
  if (!cure(player)) { say(player, "rdp.cure.serum_healthy"); return; }
  spark(player.dimension, "rdp:slime", { x: player.location.x, y: player.location.y + 1, z: player.location.z }, { n: 10 });
  hear(player, "mob.zombie.unfect", undefined, 0.6, 1);
  say(player, "rdp.cure.serum");
}

// ---------------------------------------------------------------- surgery
/** @type {Map<string, {at: any, since: number, use: () => boolean}>} */
const cutting = new Map();
/** Surgery Kit: stand still for five seconds. "use" takes one kit away when it is done. */
export function surgery(player, tick, use) {
  const stage = stageOf(player);
  if (!stage) { say(player, "rdp.cure.nothing"); return; }
  if (stage < 3) { say(player, "rdp.cure.too_small"); return; }
  if (cutting.has(player.id)) return;
  cutting.set(player.id, { at: player.location, since: tick, use });
  sound(player.dimension, "rdp.body.cut", player.location, 0.8);
}
export function tickSurgery(tick) {
  for (const [id, c] of cutting) {
    const player = world.getEntity(id);
    if (!player?.isValid || !alive(player)) { cutting.delete(id); continue; }
    const done = (tick - c.since) / (CURE.surgeryStill * 20);
    if (dist(player.location, c.at) > 0.6) { cutting.delete(id); hide(/** @type {any} */ (player), "cut"); say(player, "rdp.cure.moved"); continue; }
    if (tick % 5 === 0) show(/** @type {any} */ (player), "cut", tr("rdp.cure.cutting", bar(done)), HUD.urgent + 1, 1);
    if (tick % 25 === 0) sound(player.dimension, "rdp.body.cut", player.location, 0.6, 1.1);
    if (done < 1) continue;
    cutting.delete(id);
    hide(/** @type {any} */ (player), "cut");
    if (stageOf(player) >= 3 && c.use()) operate(player);
  }
}
function operate(player) {
  cure(player);
  // Half of the hearts that are left, and never the last one.
  const h = player.getComponent("minecraft:health"), rest = Math.max(1, Math.ceil(h.currentValue / 2));
  h.setCurrentValue(rest);
  hurt(player, 0.01, EntityDamageCause.override);
  if (alive(player) && h.currentValue < rest) h.setCurrentValue(rest);
  safe(() => player.removeEffect("slowness")); // the stronger one of stage 5 would hide the new one
  safe(() => player.addEffect("slowness", CURE.surgerySlow * 20, { amplifier: 1 }));
  const p = player.location, v = player.getViewDirection(), out = { x: p.x + v.x * 1.2, y: p.y + 0.8, z: p.z + v.z * 1.2 };
  sound(player.dimension, "rdp.worm.burst", p, 0.9, 1.2);
  spark(player.dimension, "rdp:blood", { x: p.x, y: p.y + 1, z: p.z }, { n: 8 });
  for (const e of releaseLarvae(player.dimension, out, 1)) safe(() => e.addTag("rdp_off"));
  say(player, "rdp.cure.surgery");
}

// ---------------------------------------------------------------- blood test
const clock = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
/** Shows stage and time left of the animal, villager or player in front, or of the user. */
export function bloodTest(player) {
  const hit = safe(() => player.getEntitiesFromViewDirection({ maxDistance: 5 })[0]?.entity), who = hit?.isValid && hit.hasComponent("minecraft:health") ? hit : player;
  sound(player.dimension, "rdp.body.cut", who.location, 0.4, 1.6);
  const name = who.id === player.id ? tr("rdp.test.you") : who.typeId === "minecraft:player" ? { text: /** @type {any} */ (who).name } : { translate: who.localizationKey };
  const line = (key, ...v) => { show(player, "cure", tr(key, name, ...v), HUD.urgent, CURE.blood); player.sendMessage(tr(key, name, ...v)); };
  if (who.typeId === "minecraft:player") {
    const s = stateOf(who), stage = stageOf(who);
    if (stage) line("rdp.test.stage", String(stage), tr(`rdp.stage.${stage}`), clock(timeLeft(who)));
    else if (s?.immune) line("rdp.test.immune", clock(s.immune));
    else line("rdp.test.clean");
    return true;
  }
  const left = hostLeft(who);
  if (left === undefined) line("rdp.test.clean");
  else line("rdp.test.host", clock(left));
  return true;
}
