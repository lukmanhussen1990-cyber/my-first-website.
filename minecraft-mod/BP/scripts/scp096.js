// SCP-096: harmless until somebody looks at its face. Then it screams, and hunts that person down.
// The mob's four states live in entities/scp_096.json; this script decides when to move between them.
import { world, system, Difficulty, GameMode } from '@minecraft/server';
import { add, angle, clamp, clearLine, dist, dot, flat, len, mul, norm, sub } from './util.js';

const SCP = 'scpguard:scp_096';
const SEEN = 'scpguard_saw_096';   // tag on players it is hunting (the AI targets this tag)
const STATE = 'scpguard:state';
const DOCILE = 0, DISTRESS = 1, RAGE = 2, CALMING = 3;
const DIMENSIONS = ['overworld', 'nether', 'the_end'];

const VIEW_DISTANCE = 48;   // how far away you can still make out the face
const LOOK_TICKS = 6;       // how long you must look
const HUNT_DISTANCE = 128;  // it gives up when the last target is further away than this
const CHECK_EVERY = 2;      // ticks
const FACE_STANDING = [2.05, 0.5], FACE_RUNNING = [1.72, 0.67]; // blocks up / forward, measured on the model

const memory = new Map();   // SCP id -> { looks: Map<player id, ticks>, ... }
const recall = (scp) => {
  let m = memory.get(scp.id);
  if (!m) memory.set(scp.id, m = { looks: new Map(), noTargetSince: 0, closest: Infinity, closerAt: 0, nextBreak: 0, nextLeap: 0 });
  return m;
};

const stateOf = (scp) => scp.getProperty(STATE) ?? DOCILE;
const peaceful = () => world.getDifficulty() === Difficulty.Peaceful; // the game lets no mob attack a player there
const huntable = (player) => !peaceful() && [GameMode.Survival, GameMode.Adventure].includes(player.getGameMode());
const blindfolded = (player) => player.getComponent('minecraft:equippable')?.getEquipment('Head')?.typeId === 'minecraft:carved_pumpkin';

/** Where its face is: standing with a bowed head, or stretched forward while it runs. */
function facePoint(scp) {
  const ahead = flat(scp.getViewDirection());
  const [up, out] = stateOf(scp) === RAGE ? FACE_RUNNING : FACE_STANDING;
  return add(scp.location, { x: ahead.x * out, y: up, z: ahead.z * out });
}

function seesFace(player, scp) {
  const eye = player.getHeadLocation();
  const face = facePoint(scp);
  const line = sub(face, eye);
  const distance = len(line);
  if (distance > VIEW_DISTANCE || distance < 0.2) return false;
  const towards = mul(line, 1 / distance);
  // Crosshair within about a block of the face.
  if (angle(player.getViewDirection(), towards) > clamp(Math.atan(1.0 / distance), 0.07, 0.6)) return false;
  // Looking at the back of its head is safe.
  if (dot(flat(scp.getViewDirection()), flat(mul(towards, -1))) < 0.1) return false;
  return clearLine(scp.dimension, eye, face);
}

function warn(player, key) {
  player.onScreenDisplay.setActionBar({ translate: key });
}

function trigger(scp, player) {
  memory.delete(scp.id);
  scp.triggerEvent('scpguard:trigger');
  scp.dimension.playSound('scpguard.scp096.panic', scp.location, { volume: 3.0 });
  system.runTimeout(() => {   // the moment it tears its hands off its face
    if (scp.isValid && stateOf(scp) === DISTRESS) scp.dimension.playSound('scpguard.scp096.shriek', scp.location, { volume: 3.0 });
  }, 94);
  player.playSound('scpguard.scp096.sting');
  mark(player);
}

function mark(player) {
  if (huntable(player)) {
    if (player.hasTag(SEEN)) return;
    player.addTag(SEEN);
    warn(player, 'scpguard.msg.saw_face');
  } else {
    warn(player, peaceful() ? 'scpguard.msg.peaceful' : 'scpguard.msg.creative');
  }
}

function watchForLooks(scp, players, state) {
  const { looks } = recall(scp);
  for (const player of players) {
    if (player.getGameMode() === GameMode.Spectator || player.hasTag(SEEN)) continue;
    if (!seesFace(player, scp) || blindfolded(player)) { looks.delete(player.id); continue; }
    const ticks = (looks.get(player.id) ?? 0) + CHECK_EVERY;
    looks.set(player.id, ticks);
    if (ticks < LOOK_TICKS) continue;
    if (state === DOCILE) { trigger(scp, player); return; }
    if (huntable(player)) mark(player); // seen during a rampage: hunted as well
    looks.delete(player.id);
  }
}

const UNBREAKABLE = /bedrock|barrier|obsidian|command_block|structure_|jigsaw|portal|reinforced_deepslate|chest|barrel|shulker|furnace|smoker|hopper|dispenser|dropper|spawner|vault|beacon|anchor|light_block|allow|deny|border_block/;

/** Nothing stops it: smash whatever is in the way (only if the world allows mob griefing). */
function smash(scp, offsets) {
  if (!world.gameRules.mobGriefing) return;
  const { dimension, location: feet } = scp;
  let broke = false;
  for (const offset of offsets) {
    const at = add(feet, offset);
    const block = dimension.getBlock(at);
    if (!block || block.isAir || block.isLiquid || UNBREAKABLE.test(block.typeId)) continue;
    const { x, y, z } = block.location;
    dimension.runCommand(`setblock ${x} ${y} ${z} air destroy`);
    broke = true;
  }
  if (broke) dimension.playSound('scpguard.scp096.smash', feet, { volume: 2.0 });
}

const wallAhead = (direction) => [0.7, 1.3].flatMap((reach) => [0.1, 1.1].map((y) => ({ x: direction.x * reach, y, z: direction.z * reach })));

/** Floors and roofs along the way up to somebody standing above it. */
function wayUp(to) {
  const offsets = [];
  for (let y = 2; y < Math.min(to.y, 16); y++) {
    for (const part of [0, 0.5, 1]) {
      for (const [x, z] of [[-0.34, -0.34], [0.34, -0.34], [-0.34, 0.34], [0.34, 0.34]]) offsets.push({ x: to.x * part + x, y: Math.min(y + 0.1, to.y - 0.5), z: to.z * part + z });
    }
  }
  return offsets;
}

/** Upward speed (blocks per tick) that carries it `height` blocks high. */
const leapSpeed = (height) => clamp(0.44 * Math.sqrt(height) + 0.004 * height, 0.6, 1.8);

function hunt(scp, players) {
  const m = recall(scp);
  const now = system.currentTick;
  let prey, best = HUNT_DISTANCE;
  for (const player of players) {
    if (!player.hasTag(SEEN) || !huntable(player)) continue;
    const d = dist(player.location, scp.location);
    if (d < best) { best = d; prey = player; }
  }
  if (!prey) {
    m.noTargetSince ||= now;
    if (now - m.noTargetSince > 30) calm(scp);
    return;
  }
  m.noTargetSince = 0;
  const to = sub(prey.location, scp.location);
  const away = Math.hypot(to.x, to.z);

  // Still getting closer? If not, something is in the way.
  if (best < m.closest - 0.4 || best > m.closest + 3) { m.closest = best; m.closerAt = now; }
  const stalled = best > 1.8 ? now - m.closerAt : 0;
  if (stalled >= 10 && away > 1 && now >= m.nextBreak) {
    m.nextBreak = now + 10;
    smash(scp, wallAhead(flat(to)));
  }
  // Prey out of reach above: burst through whatever is in between and jump at it.
  if (stalled >= 24 && to.y > 1.5 && now >= m.nextLeap && scp.isOnGround) {
    m.nextLeap = now + 30;
    if (away < 6) smash(scp, wayUp(to));
    const push = away > 0.3 ? mul(flat(to), Math.min(1.2, away * 0.11)) : { x: 0, y: 0, z: 0 };
    scp.applyImpulse(add(push, { x: 0, y: leapSpeed(to.y + 1), z: 0 }));
  }
}

/** While it screams or cries it stands still. A mob would otherwise finish the path it was on, even at speed 0. */
function holdStill(scp) {
  const m = recall(scp);
  const { x, y, z } = scp.location;
  m.spot ??= { x, z };
  if (Math.hypot(x - m.spot.x, z - m.spot.z) > 0.02) scp.teleport({ x: m.spot.x, y, z: m.spot.z });
}

function calm(scp) {
  memory.delete(scp.id);
  scp.triggerEvent('scpguard:calm_down');
}

system.runInterval(() => {
  for (const id of DIMENSIONS) {
    const dimension = world.getDimension(id);
    const players = dimension.getPlayers();
    if (!players.length) continue;
    for (const scp of dimension.getEntities({ type: SCP })) {
      try {
        const state = stateOf(scp);
        if (state === DISTRESS || state === CALMING) { holdStill(scp); continue; }
        recall(scp).spot = undefined;
        watchForLooks(scp, players, state);
        if (state === RAGE && scp.isValid) hunt(scp, players);
      } catch (error) { console.warn(`SCP-096: ${error}`); }
    }
  }
}, CHECK_EVERY);

// Hitting it is as good as staring at it.
world.afterEvents.entityHurt.subscribe(({ hurtEntity, damageSource }) => {
  const attacker = damageSource.damagingEntity;
  if (!hurtEntity.isValid || attacker?.typeId !== 'minecraft:player') return;
  const state = stateOf(hurtEntity);
  if (state === DOCILE || state === CALMING) trigger(hurtEntity, attacker);
  else mark(attacker);
}, { entityTypes: [SCP] });

const forget = (player) => { if (player.hasTag(SEEN)) player.removeTag(SEEN); };
world.afterEvents.entityDie.subscribe(({ deadEntity }) => { if (deadEntity.isValid) forget(deadEntity); }, { entityTypes: ['minecraft:player'] });
world.afterEvents.playerSpawn.subscribe(({ player }) => forget(player));

// When the last raging SCP-096 is gone, nobody is hunted any more.
world.afterEvents.entityRemove.subscribe(({ removedEntityId }) => {
  memory.delete(removedEntityId);
}, { entityTypes: [SCP] });
system.runInterval(() => {
  const marked = world.getAllPlayers().filter((player) => player.hasTag(SEEN));
  if (!marked.length) return;
  const active = DIMENSIONS.some((id) => world.getDimension(id).getEntities({ type: SCP }).some((scp) => [DISTRESS, RAGE].includes(stateOf(scp))));
  if (!active) marked.forEach(forget);
}, 100);
