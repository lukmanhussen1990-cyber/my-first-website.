// The settings of this world. They are changed in the Control Book and saved with the world.
import { world } from "@minecraft/server";
import { DEFAULTS } from "../config.js";

const PLACE = "rdp:settings";
export const settings = { ...DEFAULTS };

export function loadSettings() {
  try {
    Object.assign(settings, DEFAULTS, JSON.parse(String(world.getDynamicProperty(PLACE) ?? "{}")));
  } catch {
    Object.assign(settings, DEFAULTS);
  }
}

export function changeSettings(change) {
  Object.assign(settings, change);
  world.setDynamicProperty(PLACE, JSON.stringify(settings));
}

/** Blocks only change when both the setting and the game rule allow it. */
export const mayBreak = () => settings.breakBlocks && world.gameRules.mobGriefing;
