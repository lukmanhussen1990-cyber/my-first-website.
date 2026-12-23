// Max's Handbook: how to punch, options, and undo.
import { GameMode, ItemStack, world } from '@minecraft/server';
import { ActionFormData, MessageFormData, ModalFormData } from '@minecraft/server-ui';
import { lastCrater, undoCrater } from './blocks.js';
import { call, EGG, give } from './max.js';
import { OPTIONS, saveSettings, settings } from './settings.js';

/** @typedef {import('@minecraft/server').Player} Player */
export const HANDBOOK = 'wallop:hero_handbook';

const HOW_TO = [
  '§lHold Max\'s Power Gloves§r and:',
  '',
  '§bTap a mob§r - KO Punch: it flies away and is knocked out.',
  '§bSneak + tap§r - Rocket Uppercut: straight up into the sky.',
  '',
  '§bPunch button§r - Punch Storm: 18 fast punches, then a big one.',
  '§bRun + Punch button§r - Rush Punch: fly forward, fist first.',
  '§bJump + Punch button§r - Meteor Slam: crash down and shake the ground.',
  '§6Sneak + Punch button§r - §6§lALL-EFFORT PUNCH§r: charge up, then one shock wave that knocks out everything, even bosses. It needs 8 seconds to recharge.',
  '',
  'Bosses survive normal punches. Save the All-Effort Punch for them!',
  '',
  '§lThe hero suit§r: wear all four pieces to run faster, jump higher and never take fall damage.',
  '',
  '§lMax Wallop§r: use his egg to call him. Tap him to talk.',
].join('\n');

/** @param {Player} player */
export async function openHandbook(player) {
  const crater = lastCrater();
  const answer = await new ActionFormData().title('Max\'s Handbook')
    .button('How to punch')
    .button('Options')
    .button(crater ? `Undo last crater\n§8${crater.blocks.length} blocks` : 'Undo last crater\n§8nothing to undo')
    .button('Call Max to me')
    .button('Get a new hero kit')
    .show(player);
  if (answer.canceled) return;
  if (answer.selection === 0) await howTo(player);
  else if (answer.selection === 1) await options(player);
  else if (answer.selection === 2) await undo(player);
  else if (answer.selection === 3) {
    if (!call(player)) player.sendMessage('§b[Max\'s Handbook]§r Max is not in the world yet. Use his egg to call him.');
  } else if (answer.selection === 4) kit(player);
}

/** @param {Player} player */
async function howTo(player) {
  const answer = await new ActionFormData().title('How to punch').body(HOW_TO).button('Back').show(player);
  if (answer.selection === 0) await openHandbook(player);
}

/** With friends in the world, only its owner (the first player who joined with this add-on) changes the options.
 * @param {Player} player */
const mayChange = (player) => world.getAllPlayers().length === 1 || world.getDynamicProperty('wallop:owner') === player.id;

/** @param {Player} player */
async function options(player) {
  if (!mayChange(player)) {
    player.sendMessage('§b[Max\'s Handbook]§r Only the world owner can change the options.');
    return;
  }
  const now = settings(), keys = Object.keys(OPTIONS);
  const form = new ModalFormData().title('Options');
  for (const k of keys) form.toggle(OPTIONS[k].label, { defaultValue: now[k] });
  const answer = await form.submitButton('Save').show(player);
  if (answer.canceled || !answer.formValues) return;
  saveSettings(Object.fromEntries(keys.map((k, i) => [k, !!answer.formValues?.[i]])));
  player.sendMessage('§b[Max\'s Handbook]§r Options saved.');
}

/** @param {Player} player */
async function undo(player) {
  const crater = lastCrater();
  if (!crater) {
    player.sendMessage('§b[Max\'s Handbook]§r There is no crater to undo.');
    return;
  }
  const minutes = Math.round((Date.now() - crater.when) / 60000);
  const answer = await new MessageFormData().title('Undo last crater')
    .body(`Put back the ${crater.blocks.length} blocks that were broken ${minutes < 1 ? 'just now' : `${minutes} min ago`}?\n\nPlaces where something new was built are left alone.`)
    .button1('Yes, put them back').button2('No').show(player);
  if (answer.canceled || answer.selection !== 0) return;
  undoCrater((restored, skipped, far) => {
    if (!player.isValid) return;
    player.sendMessage(`§b[Max's Handbook]§r ${restored} blocks are back.${skipped ? ` ${skipped} places were already in use.` : ''}${
      far ? ` ${far} blocks are too far away: go closer to the crater and undo again.` : ''}`);
  });
}

/** @param {Player} player */
function kit(player) {
  if (player.getGameMode() !== GameMode.Creative) {
    player.sendMessage('§b[Max\'s Handbook]§r In survival you can craft everything at a crafting table. In creative, search for "Max".');
    return;
  }
  for (const id of ['power_gloves', 'hero_hair', 'hero_jacket', 'hero_pants', 'hero_boots']) give(player, new ItemStack(`wallop:${id}`, 1));
  give(player, new ItemStack(EGG, 1));
}

/** The first time a player joins, they get the gloves, the book and Max. @param {Player} player */
export function welcome(player) {
  if (!world.getDynamicProperty('wallop:owner')) world.setDynamicProperty('wallop:owner', player.id);
  if (player.getDynamicProperty('wallop:welcomed')) return;
  player.setDynamicProperty('wallop:welcomed', true);
  for (const id of ['wallop:power_gloves', HANDBOOK, EGG]) give(player, new ItemStack(id, 1));
  player.sendMessage('§b§lMax Wallop is ready!§r\n§fHold §bMax\'s Power Gloves§f and tap a mob, or press the §ePunch§f button.\n'
    + '§6Sneak + Punch§f = §6ALL-EFFORT PUNCH§f. It breaks blocks! You can undo that, or turn it off, in §bMax\'s Handbook§f.');
}
