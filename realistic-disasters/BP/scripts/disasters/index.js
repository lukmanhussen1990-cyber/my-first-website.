// All disasters by name, in the order of the menus.
import { KINDS } from "../core/disaster.js";
import { Blizzard } from "./blizzard.js";
import { Earthquake } from "./earthquake.js";
import { FlashFlood } from "./flash_flood.js";
import { Hurricane } from "./hurricane.js";
import { Meteor } from "./meteor.js";
import { Sandstorm } from "./sandstorm.js";
import { Sinkhole } from "./sinkhole.js";
import { Thunderstorm } from "./thunderstorm.js";
import { Tornado } from "./tornado.js";
import { Tsunami } from "./tsunami.js";
import { Volcano } from "./volcano.js";
import { Wildfire } from "./wildfire.js";

Object.assign(KINDS, {
  tornado: Tornado, earthquake: Earthquake, tsunami: Tsunami, flash_flood: FlashFlood, volcano: Volcano, meteor: Meteor,
  thunderstorm: Thunderstorm, hurricane: Hurricane, wildfire: Wildfire, blizzard: Blizzard, sandstorm: Sandstorm, sinkhole: Sinkhole,
});
export const NAMES = Object.keys(KINDS);
