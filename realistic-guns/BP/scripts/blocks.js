// How many "breach points" a block can take before a bullet knocks it out.
// Each gun has its own breach value per bullet (see guns.js); the leftover carries on through the wall.

const PROOF = /(bedrock|reinforced_deepslate|dragon_egg|barrier|command_block|structure_|jigsaw|portal|end_gateway|obsidian|respawn_anchor|ancient_debris|netherite_block|ender_chest|enchanting_table|trial_spawner|vault|^minecraft:(allow|deny|border_block|light_block.*|air|cave_air|void_air|water|flowing_water|lava|flowing_lava|bubble_column|structure_void|end_portal_frame|mob_spawner|unknown|info_update2?|reserved6|camera|client_request_placeholder_block|chemistry_table|moving_block|piston_arm_collision|sticky_piston_arm_collision|invisible_bedrock)$)/;
const METAL = /(iron|gold|copper|diamond|emerald|lapis|netherite|anvil|heavy_core|lodestone|cauldron|hopper|bell|chain|raw_)(?!.*(ore|torch|candle|bulb))/;
const WOOD = /(planks|_log|_wood|_stem|hyphae|bamboo|oak|spruce|birch|jungle|acacia|mangrove|cherry|crimson|warped|chest|barrel|bookshelf|crafting|cartography|fletching|smithing|loom|lectern|composter|ladder|sign|fence|trapdoor|door|bee_nest|beehive|campfire|jukebox|noteblock|note_block|bed$|banner|pumpkin|melon|daylight|scaffolding|wooden)/;
const SOFT = /(dirt|^minecraft:grass|grass_block|grass_path|podzol|mycelium|sand$|suspicious|gravel|clay$|mud$|muddy_mangrove|snow|wool|moss|hay|farmland|sponge|concrete_powder|soul_s|cactus|mushroom|wart_block|nylium|shroomlight|slime|honey|target|carpet|dried|dripleaf|cake|rooted|resin_clump|kelp_block|creaking_heart|skull|head$)/;
const FRAGILE = /(glass|leaves|^minecraft:(ice|frosted_ice|packed_ice|tnt|web|vine)|flower|_pot|torch|lantern|candle|coral|pickle|egg|frogspawn|sapling|crop|wheat|carrot|potato|beetroot|azalea|roots|button|pressure_plate|lever|bulb|froglight|sea_lantern|glowstone|redstone_lamp|redstone_wire|amethyst_(bud|cluster)|chorus|cocoa|lichen|vein|rail|tripwire|bush|fern|short_grass|tall_grass|petals|litter|eyeblossom|hanging_moss)/;
const PLANT = /(allium|bluet|orchid|daisy|dandelion|lilac|lily|peony|poppy|tulip|rose|kelp$|seagrass|sprouts|nether_wart$|reeds|_vines|dry_grass|spore_blossom|frog_spawn|fire$|frame$|trip_wire|repeater|comparator|end_rod|pointed_dripstone|pitcher_plant)/;
const HARD = /(deepslate|concrete$|blackstone|end_stone|end_brick|purpur|prismarine|blast_furnace|_ore|basalt|tuff|resin_brick|nether_brick|red_nether|magma|creaking)/;

const cache = new Map();

/** breach points of a block type, or Infinity when bullets cannot break it */
export function toughness(id) {
  let t = cache.get(id);
  if (t === undefined) {
    if (/tinted_glass/.test(id)) t = 20;
    else if (PROOF.test(id)) t = Infinity;
    else if (/coral_block|coral_fan_block/.test(id)) t = 20;
    else if (/underwater_tnt/.test(id)) t = 1;
    else if ((FRAGILE.test(id) || PLANT.test(id)) && !/concrete|glazed|dirt|muddy/.test(id)) t = 1;
    else if (SOFT.test(id) && !/sandstone|cobblestone|brick|hardened/.test(id)) t = 12;
    else if (HARD.test(id)) t = 48;
    else if (WOOD.test(id) && !/iron|copper|brick|stone/.test(id)) t = 22;
    else if (METAL.test(id)) t = 90;
    else t = 34; // stone, bricks, terracotta and everything else
    cache.set(id, t);
  }
  return t;
}
