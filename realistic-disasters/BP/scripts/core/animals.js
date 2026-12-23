// Animals feel a disaster before people do: they call, get restless and move away from the centre.
import { exposure } from "./people.js";
import { dist, pick, rnd, safe, toward } from "./util.js";
import { sound } from "./fx.js";

/** Vanilla sounds of frightened animals. */
const CALLS = {
  "minecraft:cow": "mob.cow.say", "minecraft:mooshroom": "mob.cow.say", "minecraft:pig": "mob.pig.say", "minecraft:sheep": "mob.sheep.say",
  "minecraft:chicken": "mob.chicken.say", "minecraft:horse": "mob.horse.angry", "minecraft:donkey": "mob.horse.donkey.angry", "minecraft:mule": "mob.horse.donkey.angry",
  "minecraft:wolf": "mob.wolf.bark", "minecraft:cat": "mob.cat.hiss", "minecraft:ocelot": "mob.cat.hiss", "minecraft:goat": "mob.goat.hurt.screamer",
  "minecraft:villager_v2": "mob.villager.no", "minecraft:villager": "mob.villager.no", "minecraft:parrot": "mob.parrot.idle", "minecraft:llama": "mob.llama.angry",
  "minecraft:rabbit": "mob.rabbit.hurt", "minecraft:fox": "mob.fox.aggro", "minecraft:bat": "mob.bat.takeoff", "minecraft:bee": "mob.bee.aggressive", "minecraft:camel": "mob.camel.ambient",
};

/** One wave of unrest. Call it about once a second in the last ten seconds before a disaster hits. */
export function unrest(dim, center, radius) {
  const herd = safe(() => dim.getEntities({ location: center, maxDistance: radius + 16, excludeFamilies: ["player", "monster", "rdp_effect", "rdp_parasite", "inanimate"], closest: 40 }), []);
  let calls = 0;
  for (const e of herd) {
    if (!e.isValid || !e.hasComponent("minecraft:movement")) continue;
    if (calls < 5 && CALLS[e.typeId] && Math.random() < 0.35) {
      sound(dim, CALLS[e.typeId], e.location, 1, rnd(1.05, 1.3));
      calls++;
    }
    safe(() => e.addEffect("speed", 60, { amplifier: 1, showParticles: false }));
    if (dist(e.location, center) > radius + 8) continue;
    const away = toward(center, e.location), k = 0.16 * Math.max(0.3, exposure(e));
    safe(() => e.applyImpulse({ x: away.x * k + rnd(-0.06, 0.06), y: e.isOnGround ? pick([0, 0, 0.18]) : 0, z: away.z * k + rnd(-0.06, 0.06) }));
  }
  return herd.length;
}
