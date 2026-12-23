// What blocks are made of: strength classes, ground, plants, containers. And how they are changed.
import { BlockPermutation, BlockTypes, BlockVolume, ListBlockVolume, system } from "@minecraft/server";
import { RULES } from "../config.js";
import { key, safe } from "./util.js";
import { speed, take, refund } from "./speed.js";

/** Class of blocks that no disaster ever breaks. */
export const NEVER = 9;

// ---------------------------------------------------------------- strength classes
const never =
  /^(bedrock|(crying_|glowing)?obsidian|netherite_block|ancient_debris|reinforced_deepslate|barrier|border_block|allow|deny|.*portal.*|end_gateway|.*command_block|structure_(block|void)|jigsaw|light_block.*|mob_spawner|trial_spawner|vault|dragon_egg|invisible_bedrock|chemistry_table|info_update2?|unknown|client_request_placeholder_block|moving_block|reserved6)$/;
/** Blocks that hold something of the player. They never break; they sink when the ground is gone. */
const content =
  /^(.*chest|barrel|.*shulker_box|(lit_)?(furnace|blast_furnace|smoker)|brewing_stand|dropper|dispenser|hopper|jukebox|lectern|beacon|crafter|decorated_pot|chiseled_bookshelf|(soul_)?campfire|(glow_)?frame|bee_nest|beehive|.*_shelf)$/;
const nothing = /^(air|(flowing_)?(water|lava)|bubble_column|(soul_)?fire|structure_void)$/;

const class1 =
  /(leaves|leaf|glass|sapling|torch|carpet|flower(?!ing)|tulip|orchid|allium|bluet|poppy|dandelion|lily|rose_bush|peony|lilac|petals|bush|short_grass|tall_grass|^tallgrass|fern|vine|kelp|seagrass|seaweed|(?<!block_of_)coral(?!_block)|^brown_mushroom$|^red_mushroom$|roots$|sprouts|fungus|bamboo$|bamboo_sapling|cactus|reeds|wheat|carrots|potatoes|beetroot|_stem$(?<!(crimson|warped)_stem)|cocoa|lichen|snow|lantern(?<!sea_lantern|jack_o_lantern)|candle|redstone_wire|repeater|comparator|lever|button|pressure_plate|trip_?wire|rail|ladder|scaffolding|^web$|sign|banner|flower_pot|_head|skull|egg$|frog_spawn|sculk_vein|chorus|hanging|spore_blossom|dripleaf|amethyst_(bud|cluster)|(small|medium|large)_amethyst|cake|end_rod|sea_pickle|nether_wart$|resin_clump|moss_carpet|cactus_flower|dried_ghast|pitcher|torchflower|eyeblossom|slime_threads|_layer|colored_torch|glow_stick|underwater_torch)/;
const class2 =
  /(dirt|^grass|grass_block|podzol|mycelium|farmland|sand(?!stone)|gravel|clay|mud(?!_brick|_bricks)|soul_soil|wool|hay|concrete_?powder|moss_block|^(blue_)?ice$|sponge|melon_block|pumpkin|jack_o_lantern|honey|slime$|^slime|sculk|coral_block|nylium|wart_block|shroomlight|mushroom_block|glowstone|sea_lantern|redstone_lamp|^tnt|underwater_tnt|target|dried_kelp|resin_block|scorched|cracked_ground|nest_flesh|packed_ice|frosted_ice|magma$|netherrack|suspicious)/;
const class3 =
  /((?<!pet)(?<!petrified_)(_log|_wood|_stem|_hyphae|log$|log2$|^wood$)|planks|(oak|spruce|birch|jungle|acacia|cherry|mangrove|bamboo|crimson|warped|wooden|wood)_.*(door|stairs|slab|fence|gate|trapdoor)|^(wooden_)?door|^trapdoor|fence|fence_gate|bookshelf|crafting_table|loom|cartography_table|fletching_table|smithing_table|composter|noteblock|bed$|bamboo_block|bamboo_mosaic|daylight_detector|creaking_heart|stripped|charred|mangrove_roots|piston)/;
const class5 =
  /(deepslate|iron|gold(?!en_rail)|copper|diamond|emerald|lapis|redstone_block|anvil|cauldron|chain$|lodestone|heavy_core|^bell$|enchanting_table|lightning_rod|raw_|respawn_anchor|conduit|element|hard_)/;

const exact = {
  dirt_with_roots: 2, muddy_mangrove_roots: 2, mushroom_stem: 2, dried_kelp_block: 2, ochre_froglight: 2, verdant_froglight: 2, pearlescent_froglight: 2,
  mangrove_roots: 3, azalea: 1, flowering_azalea: 1, mangrove_propagule: 1, oxeye_daisy: 1, wither_rose: 1, short_dry_grass: 1, tall_dry_grass: 1,
  hardened_clay: 4, magma: 4, petrified_oak_slab: 4, petrified_oak_double_slab: 4, "rdp:wildfire": 0, "rdp:lava_crust": 4, "rdp:meteorite": 4,
};
/** @type {Map<string, number>} */
const known = new Map();
/** Strength class of a block type: 0 nothing to break, 1 to 5, or NEVER. */
export function classOf(id) {
  let c = known.get(id);
  if (c === undefined) known.set(id, (c = judge(id)));
  return c;
}
function judge(id) {
  const n = id.replace(/^\w+:/, "");
  const e = exact[id.replace("minecraft:", "")];
  if (e !== undefined) return e;
  if (nothing.test(n)) return 0;
  if (never.test(n) || content.test(n)) return NEVER;
  if (/deepslate|_ore$/.test(n)) return /deepslate/.test(n) ? 5 : 4;
  if (/^(polished_|smooth_|cut_|chiseled_)?(red_)?sandstone|mud_brick|bricks?$|brick_|terracotta|concrete$/.test(n)) return 4;
  if (/^(iron|gold|copper|.*_copper)_?.*(door|trapdoor|bars|grate|bulb|block|lantern|chain|torch)?$/.test(n) && /iron|gold_block|copper/.test(n) && !/torch|lantern/.test(n)) return 5;
  if (class1.test(n)) return 1;
  if (class2.test(n)) return 2;
  if (class3.test(n)) return 3;
  if (class5.test(n)) return 5;
  return 4;
}

/** Can a disaster of this strength break this class? Easy below the strength, sometimes at the strength, never above. */
export const breaks = (power, cls) => cls > 0 && cls <= power && Math.random() < (cls < power ? RULES.breakBelow : RULES.breakSame);

// ---------------------------------------------------------------- groups
const memo = (test) => {
  /** @type {Map<string, boolean>} */
  const m = new Map();
  return (id) => {
    let v = m.get(id);
    if (v === undefined) m.set(id, (v = test(id.replace("minecraft:", ""))));
    return v;
  };
};
export const isContent = memo((n) => content.test(n));
export const isLeaves = memo((n) => /leaves/.test(n));
export const isLog = memo((n) => /(_log|_wood|_stem|_hyphae)$/.test(n) && !/(melon|pumpkin|mushroom)_stem/.test(n) && !/planks/.test(n));
export const isGlass = memo((n) => /glass/.test(n));
export const isWater = memo((n) => /^(flowing_)?water$|^bubble_column$/.test(n));
export const isLava = memo((n) => /^(flowing_)?lava$/.test(n));
export const isDoor = memo((n) => /door$/.test(n) && !/trapdoor$/.test(n));
export const isMetal = memo((n) => /iron|gold|copper|chain|anvil|lightning_rod|netherite|cauldron|hopper|bell$/.test(n) && !/ore$|torch/.test(n));
/** Natural soil. Storms scrape it, they do not dig it away. */
export const isGround = memo((n) =>
  /^(grass_block|grass|dirt|coarse_dirt|dirt_with_roots|podzol|mycelium|farmland|grass_path|dirt_path|mud|muddy_mangrove_roots|clay|sand|red_sand|gravel|soul_sand|soul_soil|moss_block|pale_moss_block|suspicious_sand|suspicious_gravel|rdp:scorched_earth|rdp:cracked_ground|rdp:wet_sand)$/.test(n));
export const isRock = memo((n) => /^(stone|granite|diorite|andesite|deepslate|tuff|calcite|dripstone_block|basalt|blackstone|netherrack|sandstone|red_sandstone|bedrock|packed_ice|blue_ice|snow|.*_ore|.*terracotta|hardened_clay)$/.test(n));
/** The adult worm digs and breaks through this, and nothing else. */
export const isSoft = memo((n) => /^(grass_block|grass|dirt|coarse_dirt|dirt_with_roots|podzol|mycelium|farmland|grass_path|dirt_path|mud|clay|sand|red_sand|gravel|snow|snow_layer|soul_sand|soul_soil|moss_block|pale_moss_block|rdp:scorched_earth|rdp:cracked_ground|rdp:wet_sand|rdp:ash_layer|rdp:sand_layer|rdp:nest_flesh)$/.test(n));
const frail = (n) => classOf(n.includes(":") ? n : "minecraft:" + n) === 1;
/** Things water washes away and other blocks may replace. */
export const isWeak = memo((n) => frail(n) && !/leaves|glass|snow$|sign|banner|_head$|skull|scaffolding|lantern|cake|end_rod|chorus|dried_ghast/.test(n));
/** A body or water can go through: air, plants, liquids, fire. */
export const isOpen = memo((n) => nothing.test(n) || /^rdp:(wildfire|slime_threads|seaweed)$/.test(n) || (frail(n) && !/leaves|glass|snow|cactus$|bamboo$|scaffolding|cake|chorus|_head$|skull|egg$|_layer|azalea/.test(n)));
export const burns = memo((n) =>
  /leaves|log$|wood|planks|wool|carpet|hay_block|^trapdoor$|^(standing|wall)_sign$|dried_kelp_block|petals|bookshelf|vine|bamboo|fence|^bed$|loom|scaffolding|short_grass|tall_grass|dry_grass|fern|bush|tulip|sapling|crafting_table|fletching|cartography|composter|noteblock|litter|flower$|(oak|spruce|birch|jungle|acacia|cherry|mangrove)_.*(door|stairs|slab|sign|button|plate)/.test(n) &&
  !/crimson|warped|charred|brick|petrified|pitcher|dead_|chorus|cactus/.test(n) && !content.test(n));
/** Items that pop off when their support is gone. They are removed so that nothing is doubled by Restore Land. */
const pops =
  /(torch$|torch_|ladder|vines?$|vines_|_berries$|rail$|^redstone(_wire|_torch)?$|repeater|comparator|lever$|button$|pressure_plate|sign$|banner$|carpet$|sapling$|seeds$|wheat$|carrots?$|potato(es)?$|beetroot$|sugar_cane|reeds$|bamboo$|kelp$|cactus|flower|tulip$|orchid$|allium|bluet|poppy|dandelion|lily|rose$|rose_bush|peony|lilac|petals$|bush$|fern$|short_grass|tall_grass|dry_grass|^(brown|red)_mushroom$|(crimson|warped|hanging)_roots|sprouts|fungus$|(?<!trap)door$|^bed$|snowball|^stick$|^string$|lichen|chorus_(fruit|flower)|dripleaf|amethyst_(cluster|shard)|_bud$|pickle|nether_wart$|coral$|coral_(wall_)?fan$|frog_spawn|turtle_egg|clump|hanging_moss|moss_carpet|scaffolding|pointed_dripstone|candle$|(?<!sea_)lantern$|propagule|litter|blossom$|trip_?wire|^web$|^charcoal$|^rdp:(ash_layer|sand_layer|seaweed|slime_threads)$)/;
export const popsOff = (id) => pops.test(id.replace("minecraft:", ""));

// ---------------------------------------------------------------- reading
/** The block, or undefined when its chunk is not loaded. */
export function blockAt(dim, x, y, z) {
  try {
    return dim.getBlock({ x, y, z });
  } catch {
    return undefined;
  }
}
export const idAt = (dim, x, y, z) => blockAt(dim, x, y, z)?.typeId;
const ANY = { includeLiquidBlocks: true, includePassableBlocks: true };
/** Highest block of a column that is not air. The engine's own getTopmostBlock would skip leaves, plants, snow and water. */
export function topOf(dim, x, z) {
  try {
    return dim.getBlockBelow({ x, y: 319, z }, ANY);
  } catch {
    return undefined;
  }
}
export const loaded = (dim, x, z) => blockAt(dim, x, 64, z) !== undefined;

// ---------------------------------------------------------------- changing
/** @type {Map<string, any>} */
const perms = new Map();
/** A block permutation by name, for example perm("minecraft:snow_layer", {height: 2}). */
export function perm(id, states = undefined) {
  const k = states ? id + JSON.stringify(states) : id;
  let p = perms.get(k);
  if (!p) perms.set(k, (p = BlockPermutation.resolve(id, states)));
  return p;
}
export const AIR = "minecraft:air";

/** Places changed in the last ticks: items that pop off there are removed. */
const fresh = { now: new Set(), last: new Set(), boxes: /** @type {any[]} */ ([]), tick: -1 };
export function noteChange(x, y, z) {
  turn();
  fresh.now.add(key(x, y, z));
}
export function noteBox(a, b) {
  turn();
  fresh.boxes.push({ a, b, tick: system.currentTick });
}
function turn() {
  const t = system.currentTick;
  if (t - fresh.tick < 3) return;
  fresh.last = fresh.now;
  fresh.now = new Set();
  fresh.tick = t;
  fresh.boxes = fresh.boxes.filter((b) => t - b.tick < 6);
}
/** Was a block next to this place changed by the add-on a moment ago? */
export function changedNear(p) {
  const x = Math.floor(p.x), y = Math.floor(p.y), z = Math.floor(p.z), t = system.currentTick;
  if (t - fresh.tick > 8 && !fresh.boxes.length) return false;
  for (const b of fresh.boxes) {
    if (t - b.tick < 6 && x >= b.a.x - 1 && x <= b.b.x + 1 && y >= b.a.y - 1 && y <= b.b.y + 2 && z >= b.a.z - 1 && z <= b.b.z + 1) return true;
  }
  if (t - fresh.tick > 8) return false;
  for (let i = -1; i <= 1; i++) for (let j = -2; j <= 1; j++) for (let k = -1; k <= 1; k++) {
    const h = key(x + i, y + j, z + k);
    if (fresh.now.has(h) || fresh.last.has(h)) return true;
  }
  return false;
}

/**
 * Sets one block if the budget of this tick allows it. "touch" saves the land for Restore Land first and
 * says no when that is impossible. Never replaces protected blocks.
 */
export function put(dim, x, y, z, what, touch, block = undefined) {
  const b = block ?? blockAt(dim, x, y, z);
  if (!b || classOf(b.typeId) === NEVER) return false;
  if (speed.blocks < 1 || (touch && !touch(x, y, z)) || !take(1)) return false;
  try {
    if (typeof what === "string") b.setType(what);
    else b.setPermutation(what);
  } catch {
    return false;
  }
  noteChange(x, y, z);
  return true;
}

/** @type {string[] | undefined} */
let guarded;
const protectedTypes = () => (guarded ??= BlockTypes.getAll().map((t) => t.id).filter((id) => classOf(id) === NEVER));
/** @type {any} */
let kept;
/** Filter for fills that leaves air, containers and everything that never breaks alone. */
export const breakable = () => (kept ??= { excludeTypes: [AIR, ...protectedTypes()] });
/** @type {any} */
let sacred;
/** Filter for fills that leaves only containers and what never breaks alone. */
export const allowed = () => (sacred ??= { excludeTypes: protectedTypes() });
/** Job at the start of the world: looks at every kind of block once, so that no disaster has to wait for the filters. */
export function* prepareBlocks() {
  const all = BlockTypes.getAll(), list = [];
  for (let i = 0; i < all.length; i++) {
    const id = all[i].id;
    if (classOf(id) === NEVER) list.push(id);
    if (i % 12 === 11) yield;
  }
  guarded ??= list;
  yield;
  breakable();
  allowed();
}

const NO_AIR = { excludeTypes: [AIR] };
/** Small boxes are looked through block by block: that is ten times faster than a filter with all protected types. */
function harmless(dim, box, a, b, n) {
  if (!dim.containsBlock(box, NO_AIR, true)) return "air";
  if (n > 24) return undefined;
  for (let y = a.y; y <= b.y; y++) for (let x = a.x; x <= b.x; x++) for (let z = a.z; z <= b.z; z++) {
    const id = idAt(dim, x, y, z);
    if (id === undefined || classOf(id) === NEVER) return undefined;
  }
  return "safe";
}

/** Fills a box; costs its size, unused changes are given back. Returns the number of changed blocks, or -1 without budget. */
export function fill(dim, a, b, what, touch, filter = undefined) {
  const n = (b.x - a.x + 1) * (b.y - a.y + 1) * (b.z - a.z + 1), box = new BlockVolume(a, b);
  if (speed.blocks < n) return -1;
  if (filter && filter === (what === AIR ? kept : sacred)) {
    const is = safe(() => harmless(dim, box, a, b, n));
    if (is === "air" && what === AIR) return 0;
    if (is) filter = undefined;
  }
  if (touch && !touch(a.x, a.y, a.z, b.x, b.y, b.z)) return 0;
  take(n);
  let done = 0;
  try {
    done = dim.fillBlocks(box, what, { blockFilter: filter, ignoreChunkBoundErrors: true }).getCapacity();
  } catch { /* not loaded */ }
  refund(n - done);
  if (done) noteBox(a, b);
  return done;
}

/** Sets many single places to the same block. */
export function fillList(dim, list, what) {
  if (!list.length || !take(list.length)) return -1;
  try {
    dim.fillBlocks(new ListBlockVolume(list), what, { ignoreChunkBoundErrors: true });
  } catch {
    return 0;
  }
  for (const p of list) noteChange(p.x, p.y, p.z);
  return list.length;
}
