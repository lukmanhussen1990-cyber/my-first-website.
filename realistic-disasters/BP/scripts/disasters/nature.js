// Disasters that start by themselves: one every two to five days, weak, with the full warning, and only where they fit.
import { world } from "@minecraft/server";
import { RULES, TOOL } from "../config.js";
import { settings } from "../core/settings.js";
import { begin, running, whyNot } from "../core/disaster.js";
import { biomeAt, findSea, groundY } from "../core/ground.js";
import { alive, ghost } from "../core/people.js";
import { HUD, hide, show } from "../core/hud.js";
import { around, compass, flat, irnd, pick, rnd, safe, tr } from "../core/util.js";
import { sound } from "../core/fx.js";

const NEXT = "rdp:next";
const day = RULES.hazardDays;
/** Sets the time of the next natural disaster. */
export function planNatural() {
  const now = world.getAbsoluteTime(), at = Math.max(now + rnd(RULES.minGapDays, RULES.maxGapDays) * day, RULES.firstDay * day + rnd(0.1, 0.8) * day);
  world.setDynamicProperty(NEXT, Math.round(at));
  return at;
}

/** What fits a kind of land. */
const FITS = {
  desert: ["sandstorm", "sandstorm", "earthquake", "meteor", "sinkhole"],
  cold: ["blizzard", "blizzard", "earthquake", "meteor"],
  swamp: ["flash_flood", "thunderstorm", "tornado", "sinkhole"],
  forest: ["wildfire", "thunderstorm", "tornado", "earthquake"],
  mountain: ["earthquake", "thunderstorm", "volcano", "meteor", "blizzard"],
  ocean: ["hurricane", "tsunami", "thunderstorm"],
  other: ["tornado", "thunderstorm", "earthquake", "flash_flood", "sinkhole", "meteor"],
};

/** Called every 100 ticks. */
export function tickNatural() {
  if (!settings.natural || running.length) return;
  const at = world.getDynamicProperty(NEXT);
  if (typeof at !== "number") { planNatural(); return; }
  if (world.getAbsoluteTime() < at || world.getDay() < RULES.firstDay) return;
  const people = world.getDimension("overworld").getPlayers().filter((p) => alive(p) && !ghost(p));
  if (!people.length) return;
  const p = pick(people), c = around(p.location, 14, 40), dim = p.dimension, y = groundY(dim, Math.floor(c.x), Math.floor(c.z));
  if (y === undefined) return;
  planNatural();
  biomeAt(dim, { x: c.x, y: y + 2, z: c.z }, (land) => {
    const spot = { x: c.x, y, z: c.z }, list = [...(FITS[land] ?? FITS.other)];
    if (land !== "ocean" && (findSea(dim, spot, 36)?.columns ?? 0) > 200) list.push("tsunami", "hurricane");
    for (let i = 0; i < 6; i++) {
      const kind = pick(list);
      if (whyNot(kind, dim, spot, 1, true)) continue;
      begin(kind, dim, spot, irnd(1, RULES.naturalMax), { warn: "real" });
      return;
    }
  });
}

// ---------------------------------------------------------------- Weather Radio
/** @type {Map<string, boolean>} */
const owners = new Map();
const hasRadio = (p) => {
  const c = safe(() => p.getComponent("minecraft:inventory").container);
  for (let i = 0; c && i < c.size; i++) if (c.getItem(i)?.typeId === "rdp:weather_radio") return true;
  return safe(() => p.getComponent("minecraft:equippable").getEquipment("Offhand")?.typeId) === "rdp:weather_radio";
};
/** The radio beeps before a disaster hits and shows kind, distance, direction and seconds. Called every 10 ticks. */
export function tickRadio(tick) {
  for (const p of world.getAllPlayers()) {
    if (tick % 40 === 0) owners.set(p.id, hasRadio(p));
    if (!owners.get(p.id)) continue;
    const d = running.find((r) => r.left > 0 && r.dim.id === p.dimension.id && flat(p.location, r.at) < TOOL.radioReach + r.radius);
    if (!d) { hide(p, "radio"); continue; }
    report(p, d);
    const every = d.left > 8 ? 40 : d.left > 3 ? 20 : 10;
    if (tick % every === 0) sound(p.dimension, "rdp.radio.beep", p.location, 0.6, d.left > 3 ? 1 : 1.25);
  }
}
function report(p, d) {
  show(p, "radio", tr("rdp.radio.line", tr(`rdp.${d.kind}.name`), tr(`rdp.${d.kind}.scale.${d.power}`), String(Math.round(flat(p.location, d.at))), tr(compass(p.location, d.at)), String(d.left)), HUD.disaster + 0.5, 1.2);
}
/** Using the radio tells what is going on right now. */
export function useRadio(p) {
  const d = running.find((r) => r.dim.id === p.dimension.id);
  sound(p.dimension, "rdp.radio.beep", p.location, 0.6, 0.9);
  if (!d) show(p, "radio", tr("rdp.radio.quiet"), HUD.urgent, 3);
  else if (d.left > 0) report(p, d);
  else show(p, "radio", tr("rdp.radio.now", tr(`rdp.${d.kind}.name`), tr(`rdp.${d.kind}.scale.${d.power}`), String(Math.round(flat(p.location, d.at))), tr(compass(p.location, d.at))), HUD.urgent, 3);
}
