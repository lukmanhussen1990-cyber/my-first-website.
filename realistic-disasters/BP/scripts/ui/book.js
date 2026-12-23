// The Control Book and the small start form of the disaster items.
import { ActionFormData, ModalFormData } from "@minecraft/server-ui";
import { settings, changeSettings } from "../core/settings.js";
import { begin, busy, calm, whyNot } from "../core/disaster.js";
import { restoreLast, saved } from "../core/undo.js";
import { HUD, show } from "../core/hud.js";
import { sound } from "../core/fx.js";
import { NAMES } from "../disasters/index.js";
import { planNatural } from "../disasters/nature.js";
import { tr } from "../core/util.js";

const WARN = ["none", "short", "real"];
const icon = (n) => `textures/items/rdp/${n}`;
const strengths = (kind) => [1, 2, 3, 4, 5].map((i) => tr("rdp.form.level", String(i), tr(`rdp.${kind}.scale.${i}`)));
/** Shows a form and gives the answer, or undefined when it was closed. */
const ask = (form, player) => form.show(player).then((r) => (r.canceled ? undefined : r)).catch(() => undefined);

// ---------------------------------------------------------------- starting
/** Starts a disaster at a place, or tells why that is impossible. "paid" takes the item away. */
export function launch(player, kind, at, o, paid = () => true) {
  const reason = whyNot(kind, player.dimension, at, o.power);
  if (reason) {
    const text = /** @type {any} */ (reason);
    if (text.instead) offer(player, text, at, o, paid);
    else {
      show(player, "note", text, HUD.urgent, 4);
      player.sendMessage(text);
    }
    sound(player.dimension, "note.bass", player.location, 0.7, 0.7);
    return false;
  }
  if (!paid()) { show(player, "note", tr("rdp.no.item"), HUD.urgent, 3); return false; }
  begin(kind, player.dimension, at, o.power, { warn: o.warn, breaking: o.breaking, by: player });
  sound(player.dimension, "rdp.ui.start", player.location, 0.7);
  return true;
}
/** There is no sea here: a Flash Flood is offered instead of the tsunami. */
async function offer(player, text, at, o, paid) {
  const r = await ask(new ActionFormData().title(tr("rdp.offer.title")).body(text).button(tr("rdp.offer.yes", tr(`rdp.${text.instead}.name`)), icon(`${text.instead}_item`)).button(tr("rdp.offer.no")), player);
  if (r?.selection === 0) launch(player, text.instead, at, o, paid);
}
/** Strength, warning and block damage for one disaster. */
export async function startForm(player, kind, at, paid) {
  const r = await ask(new ModalFormData()
    .title(tr(`rdp.${kind}.name`))
    .dropdown(tr("rdp.form.strength"), strengths(kind), { defaultValueIndex: settings.strength - 1, tooltip: tr("rdp.form.strength.tip") })
    .dropdown(tr("rdp.form.warning"), WARN.map((w) => tr(`rdp.form.warning.${w}`)), { defaultValueIndex: 2 })
    .toggle(tr("rdp.form.damage"), { defaultValue: settings.breakBlocks })
    .submitButton(tr("rdp.form.start")), player);
  if (!r?.formValues) return;
  const [power, warn, breaking] = r.formValues;
  launch(player, kind, at, { power: Number(power) + 1, warn: WARN[Number(warn)], breaking: !!breaking }, paid);
}

// ---------------------------------------------------------------- the book
export async function openBook(player, target) {
  const r = await ask(new ActionFormData()
    .title(tr("item.rdp:control_book"))
    .body(tr("rdp.book.body"))
    .button(tr("rdp.book.start"), icon("disaster_core"))
    .button(tr("rdp.book.settings"), icon("control_book"))
    .button(tr("rdp.book.calm"), icon("calm_stone"))
    .button(tr("rdp.book.restore"), icon("restore_land"))
    .button(tr("rdp.book.help"), icon("weather_radio")), player);
  if (!r) return;
  if (r.selection === 0) chooseDisaster(player, target);
  else if (r.selection === 1) settingsForm(player);
  else if (r.selection === 2) useCalm(player);
  else if (r.selection === 3) restoreForm(player);
  else help(player);
}
async function chooseDisaster(player, target) {
  const form = new ActionFormData().title(tr("rdp.book.start")).body(tr("rdp.book.where"));
  for (const n of NAMES) form.button(tr(`rdp.${n}.name`), icon(`${n}_item`));
  const r = await ask(form, player);
  if (r && r.selection !== undefined) startForm(player, NAMES[r.selection], target(player), () => true);
}
async function settingsForm(player) {
  const s = settings, list = (key, from, to) => Array.from({ length: to - from + 1 }, (_, i) => tr(`rdp.set.${key}.${from + i}`));
  const r = await ask(new ModalFormData()
    .title(tr("rdp.book.settings"))
    .toggle(tr("rdp.set.break"), { defaultValue: s.breakBlocks })
    .dropdown(tr("rdp.set.strength"), [1, 2, 3, 4, 5].map(String), { defaultValueIndex: s.strength - 1 })
    .slider(tr("rdp.set.radius"), 16, 48, { valueStep: 8, defaultValue: s.radius })
    .toggle(tr("rdp.set.natural"), { defaultValue: s.natural, tooltip: tr("rdp.set.natural.tip") })
    .dropdown(tr("rdp.set.shake"), list("shake", 0, 3), { defaultValueIndex: s.shake })
    .toggle(tr("rdp.set.parasites"), { defaultValue: s.parasites })
    .slider(tr("rdp.set.death"), 3, 30, { valueStep: 1, defaultValue: s.deathMinutes })
    .dropdown(tr("rdp.set.horror"), list("horror", 1, 3), { defaultValueIndex: s.horror - 1 })
    .toggle(tr("rdp.set.creative"), { defaultValue: s.creativeInfection })
    .submitButton(tr("rdp.set.save")), player);
  if (!r?.formValues) return;
  const [breakBlocks, strength, radius, natural, shake, parasites, deathMinutes, horror, creativeInfection] = r.formValues;
  const before = settings.natural;
  changeSettings({ breakBlocks: !!breakBlocks, strength: Number(strength) + 1, radius: Number(radius), natural: !!natural, shake: Number(shake), parasites: !!parasites, deathMinutes: Number(deathMinutes), horror: Number(horror) + 1, creativeInfection: !!creativeInfection });
  if (settings.natural && !before) planNatural();
  show(player, "note", tr("rdp.set.saved"), HUD.info, 2);
}
export function useCalm(player) {
  const n = calm();
  sound(player.dimension, "rdp.ui.calm", player.location, 0.9);
  show(player, "note", tr(n ? "rdp.calm.done" : "rdp.calm.nothing"), HUD.urgent, 3);
}
/** Restore Land asks first, because newer buildings in the area are lost. */
export async function restoreForm(player) {
  const land = saved[saved.length - 1];
  if (!land) { show(player, "note", tr("rdp.undo.none"), HUD.urgent, 4); player.sendMessage(tr("rdp.undo.none")); return; }
  if (busy.restoring) return;
  const r = await ask(new ActionFormData()
    .title(tr("item.rdp:restore_land"))
    .body(tr("rdp.undo.ask", tr(`rdp.${land.name}.name`), String(land.center.x), String(land.center.z), String(saved.length)))
    .button(tr("rdp.undo.yes"), icon("restore_land"))
    .button(tr("rdp.undo.no")), player);
  if (r?.selection === 0) startRestore(player);
}
export function startRestore(player) {
  calm(); // nothing may go on while the land comes back
  busy.restoring = true;
  const ok = restoreLast(player, (missing) => {
    busy.restoring = false;
    if (!player.isValid) return;
    sound(player.dimension, "random.levelup", player.location, 0.7, 0.8);
    show(player, "note", missing ? tr("rdp.undo.far", String(missing)) : tr("rdp.undo.done"), HUD.urgent, 5);
  });
  if (!ok) busy.restoring = false;
  return ok;
}
async function help(player) {
  await ask(new ActionFormData().title(tr("rdp.book.help")).body(tr("rdp.help.text")).button(tr("rdp.offer.no")), player);
}
