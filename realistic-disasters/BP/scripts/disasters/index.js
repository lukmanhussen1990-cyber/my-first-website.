// All disasters by name, in the order of the menus.
import { KINDS } from "../core/disaster.js";
import { Earthquake } from "./earthquake.js";
import { FlashFlood } from "./flash_flood.js";
import { Meteor } from "./meteor.js";
import { Thunderstorm } from "./thunderstorm.js";
import { Tornado } from "./tornado.js";

Object.assign(KINDS, { tornado: Tornado, earthquake: Earthquake, flash_flood: FlashFlood, meteor: Meteor, thunderstorm: Thunderstorm });
export const NAMES = Object.keys(KINDS);
