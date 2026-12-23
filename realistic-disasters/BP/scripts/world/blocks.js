// Behaviour of the add-on's own blocks. Blocks that glow or burn end by themselves, even if the world was closed in between.
import { AIR, blockAt, isOpen } from "../core/blocks.js";
import { running } from "../core/disaster.js";
import { sound, spark } from "../core/fx.js";
import { chance, rnd, safe } from "../core/util.js";
import { burnNest, eggTick, fireNear, growNest } from "../parasite/nest.js";

const set = (block, id) => safe(() => block.setType(id));
/** Is a disaster of this kind still at work around a block? */
const tended = (block, kinds) => running.some((d) => !d.done && kinds.includes(d.kind) && Math.hypot(block.x - d.at.x, block.z - d.at.z) < d.radius + 8);

export function registerBlocks(registry, NEST) {
  /** Nest flesh eats into its surroundings. */
  registry.registerCustomComponent("rdp:nest_grow", {
    onTick: ({ block }, { params }) => {
      if (fireNear(block)) { burnNest(block.dimension, block); return; }
      if (chance(0.5)) growNest(block, /** @type {any} */ (params)?.limit ?? NEST.limit);
    },
  });
  /** Eggs pulse, feel steps and hatch. */
  registry.registerCustomComponent("rdp:eggs", { onTick: ({ block }) => eggTick(block) });
  /** Threads and other parts of a nest that burn with it. */
  registry.registerCustomComponent("rdp:nest_part", { onTick: ({ block }) => { if (fireNear(block)) burnNest(block.dimension, block); } });
  /** The add-on's own fire never spreads by itself and goes out when nobody tends it. */
  registry.registerCustomComponent("rdp:burns_out", {
    onTick: ({ block }) => {
      if (tended(block, ["wildfire"]) && !chance(0.08)) return;
      const { dimension: dim, x, y, z } = block, below = blockAt(dim, x, y - 1, z);
      set(block, below && !isOpen(below.typeId) && chance(0.25) ? "rdp:ash_layer" : AIR);
      if (chance(0.3)) sound(dim, "random.fizz", { x, y, z }, 0.3, rnd(0.8, 1.2));
    },
  });
  /** Glowing rock cools down to basalt or obsidian. */
  registry.registerCustomComponent("rdp:cools", {
    onTick: ({ block }) => {
      if (tended(block, ["volcano"])) return;
      const { dimension: dim, x, y, z } = block;
      set(block, chance(0.7) ? "minecraft:smooth_basalt" : chance(0.5) ? "minecraft:blackstone" : "minecraft:obsidian");
      if (chance(0.15)) { sound(dim, "random.fizz", { x, y, z }, 0.5, rnd(0.5, 0.8)); spark(dim, "rdp:steam", { x: x + 0.5, y: y + 1, z: z + 0.5 }, { size: 0.5 }); }
    },
  });
  /** The hot core of a meteor cools down slowly. */
  registry.registerCustomComponent("rdp:core_cools", { onTick: ({ block }) => { if (chance(0.25)) set(block, "rdp:meteorite"); } });
  /** Wet sand dries. */
  registry.registerCustomComponent("rdp:dries", { onTick: ({ block }) => { if (chance(0.3)) set(block, "minecraft:sand"); } });
}
