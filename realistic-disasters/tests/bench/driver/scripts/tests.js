import { world, system, GameMode, ItemStack, BlockVolume, BlockPermutation } from "@minecraft/server";
import { CORE } from "./t_core.js";
import { DEBUG, LOOK } from "./t_debug.js";
import { PARASITE } from "./t_parasite.js";
import { ADULTS } from "./t_adult.js";
import { DISASTER } from "./t_disaster.js";
import { CROSSES } from "./t_cross.js";
export const TESTS = { ...CORE, ...DEBUG, ...LOOK, ...PARASITE, ...ADULTS, ...DISASTER, ...CROSSES };
