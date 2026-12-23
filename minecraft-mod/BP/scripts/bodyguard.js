// Bodyguard: hired with an emerald (see entities/bodyguard.json for the AI).
// The AI decides who to shoot at and when. It "fires" a scpguard:bullet entity; this script swaps that
// for an instant, accurate shot which passes harmlessly by the owner, other guards and bystanders.
import { world, system, EntityDamageCause, MolangVariableMap } from '@minecraft/server';
import { add, angle, clearLine, cross, dist, flat, hasFamily, health, mul, norm, sub } from './util.js';

const GUARD = 'scpguard:bodyguard';
const BULLET = 'scpguard:bullet';
const RANGE = 40;              // blocks a shot can reach
const DAMAGE = 7;              // per bullet
const MAGAZINE = 30;           // shots before reloading
const AIM_CONE = 0.6;          // radians: only things roughly where the guard is looking
const GRUDGE_TICKS = 20 * 60;  // how long someone who hurt the owner counts as an enemy

const shotsFired = new Map();  // guard id -> shots since last reload
const lastHurt = new Map();    // guard id -> tick he was last hurt
const grudges = new Map();     // attacker id -> { until, victims:Set<entity id> }
const stored = new Map();      // target id -> { damage, tick } damage waiting out the hurt cooldown

const ownerId = (guard) => guard.getComponent('minecraft:tameable')?.tamedToPlayerId;
const owner = (guard) => guard.getComponent('minecraft:tameable')?.tamedToPlayer;

function isEnemy(guard, entity) {
  if (entity.id === guard.id || entity.typeId === GUARD) return false;
  const boss = ownerId(guard);
  if (boss && entity.id === boss) return false;
  const grudge = grudges.get(entity.id);
  if (grudge && grudge.until > system.currentTick && (grudge.victims.has(boss) || grudge.victims.has(guard.id))) return true;
  return hasFamily(entity, 'monster');
}

/** Middle of the body, slightly above the waist. */
function bodyPoint(entity) {
  const feet = entity.location;
  const head = entity.getHeadLocation();
  return { x: feet.x, y: feet.y + Math.max(0.25, (head.y - feet.y) * 0.7), z: feet.z };
}

function pickTarget(guard, eye, look) {
  let best;
  let bestAngle = AIM_CONE;
  for (const entity of guard.dimension.getEntities({ location: eye, maxDistance: RANGE, excludeTypes: ['minecraft:item', 'minecraft:xp_orb', BULLET] })) {
    if (!isEnemy(guard, entity) || health(entity) <= 0) continue;
    const point = bodyPoint(entity);
    const off = angle(look, norm(sub(point, eye)));
    if (off < bestAngle && (clearLine(guard.dimension, eye, point) || clearLine(guard.dimension, eye, entity.getHeadLocation()))) {
      best = { entity, point };
      bestAngle = off;
    }
  }
  return best;
}

/** Mobs shrug off hits for half a second after being hurt, so save up what they ignored for the next bullet. */
function hit(guard, target) {
  const now = system.currentTick;
  const grudge = grudges.get(target.id);
  if (grudge) grudge.until = now + GRUDGE_TICKS;   // still fighting
  const saved = stored.get(target.id);
  const damage = DAMAGE + (saved && now - saved.tick < 40 ? saved.damage : 0);
  const before = health(target);
  target.applyDamage(damage, { cause: EntityDamageCause.entityAttack, damagingEntity: guard });
  if (health(target) < before) stored.delete(target.id);
  else stored.set(target.id, { damage, tick: now });
}

/** Particles are decoration: never let one that lands outside the loaded area stop a shot. */
function show(dimension, effect, at, variables) {
  try { dimension.spawnParticle(`scpguard:${effect}`, at, variables); } catch { /* not loaded */ }
}

/** Tip of the barrel while aiming; the numbers are measured on the model. */
function muzzlePoint(feet, aim, ahead, right) {
  return [mul(ahead, 0.042), mul(aim, 0.933), mul(cross(right, aim), 0.165), mul(right, 0.194)]
    .reduce(add, { x: feet.x, y: feet.y + 1.407, z: feet.z });
}

function shoot(guard) {
  const { dimension } = guard;
  const eye = guard.getHeadLocation();
  const look = guard.getViewDirection();
  const target = pickTarget(guard, eye, look);
  const aim = target ? norm(sub(target.point, eye)) : look;
  const ahead = flat(aim);
  const right = { x: -ahead.z, y: 0, z: ahead.x };
  const muzzle = muzzlePoint(guard.location, aim, ahead, right);

  let end = target?.point;
  if (!end) {
    end = add(eye, mul(aim, RANGE));
    try {
      const wall = dimension.getBlockFromRay(eye, aim, { maxDistance: RANGE, includePassableBlocks: false });
      if (wall) end = add(wall.block.location, wall.faceLocation);
    } catch { /* ray left the loaded area */ }
  }

  const flight = sub(end, muzzle);
  const path = new MolangVariableMap();
  path.setSpeedAndDirection('variable.shot', 80, norm(flight));
  path.setFloat('variable.life', Math.max(0.02, dist(end, muzzle) / 80));
  for (const effect of ['muzzle_flash', 'tracer', 'shell', 'gun_smoke']) show(dimension, effect, muzzle, path);
  show(dimension, target ? 'hit_puff' : 'hit_spark', end, path);
  dimension.playSound('scpguard.gun.shot', muzzle, { volume: 1.0, pitch: 0.96 + Math.random() * 0.08 });
  guard.playAnimation('animation.scpguard.bodyguard.fire', { blendOutTime: 0.05, controller: 'scpguard.fire' });

  if (target) hit(guard, target.entity);

  const shots = (shotsFired.get(guard.id) ?? 0) + 1;
  shotsFired.set(guard.id, shots);
  if (shots >= MAGAZINE) {
    shotsFired.set(guard.id, 0);
    guard.triggerEvent('scpguard:reload');
    dimension.playSound('scpguard.gun.reload', guard.location);
  }
}

world.afterEvents.entitySpawn.subscribe(({ entity }) => {
  if (!entity?.isValid || entity.typeId !== BULLET) return;
  const [guard] = entity.dimension.getEntities({ type: GUARD, location: entity.location, maxDistance: 3, closest: 1 });
  if (!guard) return; // summoned by hand: let it fly as a normal projectile
  entity.remove();
  shoot(guard);
});

world.afterEvents.entityHurt.subscribe(({ hurtEntity, damageSource }) => {
  if (hurtEntity.typeId === GUARD) lastHurt.set(hurtEntity.id, system.currentTick);
  const attacker = damageSource.damagingEntity;
  if (!attacker?.isValid || attacker.id === hurtEntity.id || attacker.typeId === GUARD) return;
  const grudge = grudges.get(attacker.id) ?? { until: 0, victims: new Set() };
  grudge.until = system.currentTick + GRUDGE_TICKS;
  grudge.victims.add(hurtEntity.id);
  grudges.set(attacker.id, grudge);
}, { entityTypes: ['minecraft:player', GUARD] });

world.afterEvents.dataDrivenEntityTrigger.subscribe(({ entity, eventId }) => {
  system.run(() => {
    if (!entity.isValid) return;
    const player = owner(entity);
    if (!player?.isValid) return;
    if (eventId === 'scpguard:on_hired') {
      player.onScreenDisplay.setActionBar({ translate: 'scpguard.msg.hired' });
      player.playSound('random.levelup', { volume: 0.5 });
    } else {
      player.onScreenDisplay.setActionBar({ translate: eventId === 'scpguard:stay_here' ? 'scpguard.msg.stay' : 'scpguard.msg.follow' });
    }
  });
}, { entityTypes: [GUARD], eventTypes: ['scpguard:on_hired', 'scpguard:stay_here', 'scpguard:follow_me'] });

// Guards patch themselves up when nothing has hurt them for 8 seconds. Also forgets stale records.
system.runInterval(() => {
  const now = system.currentTick;
  for (const id of ['overworld', 'nether', 'the_end']) {
    for (const guard of world.getDimension(id).getEntities({ type: GUARD })) {
      const hp = guard.getComponent('minecraft:health');
      if (hp && hp.currentValue > 0 && hp.currentValue < hp.effectiveMax && now - (lastHurt.get(guard.id) ?? 0) > 160) {
        hp.setCurrentValue(Math.min(hp.effectiveMax, hp.currentValue + 2));
      }
    }
  }
  for (const [id, grudge] of grudges) if (grudge.until < now) grudges.delete(id);
  for (const [id, entry] of stored) if (now - entry.tick > 100) stored.delete(id);
}, 40);

world.afterEvents.entityRemove.subscribe(({ removedEntityId }) => {
  shotsFired.delete(removedEntityId);
  lastHurt.delete(removedEntityId);
}, { entityTypes: [GUARD] });
