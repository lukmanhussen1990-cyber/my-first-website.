import { world, system, GameMode, ItemStack, BlockVolume, BlockPermutation } from "@minecraft/server";
export const CORE = {
  /** Does the pack load and answer? */
  async smoke(t) {
    const v = await t.main("return { settings: M.settings.settings, kinds: M.index.NAMES, tick: system.currentTick }");
    t.log(v);
    t.check(v.kinds.length > 0, "the main pack answers");
  },
};
