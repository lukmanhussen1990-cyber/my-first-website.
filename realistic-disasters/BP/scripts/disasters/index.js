// All disasters by name.
import { KINDS } from "../core/disaster.js";
import { Tornado } from "./tornado.js";

Object.assign(KINDS, { tornado: Tornado });
/** Names in the order of the menus. */
export const NAMES = Object.keys(KINDS);
