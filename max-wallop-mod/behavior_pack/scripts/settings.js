// World options, changed from Max's Handbook and saved with the world.
import { world } from '@minecraft/server';

const KEY = 'wallop:settings';

export const OPTIONS = {
  bigBreak: { default: true, label: 'All-Effort Punch and Meteor Slam break blocks' },
  smallBreak: { default: false, label: 'Punch Storm and Rush Punch break blocks (blocks drop as items)' },
  protect: { default: true, label: 'Protect villagers, golems and mobs with a name tag' },
  cinematic: { default: true, label: 'Movie camera for the All-Effort Punch' },
  shake: { default: true, label: 'Screen shake and flash' },
  hints: { default: true, label: 'Show which punch the button will do' },
  loot: { default: true, label: 'Loot from punched mobs flies to you' },
};

/** @type {Record<string, boolean> | undefined} */
let cache;

/** @returns {Record<string, boolean>} */
export function settings() {
  if (!cache) {
    cache = Object.fromEntries(Object.entries(OPTIONS).map(([k, o]) => [k, o.default]));
    const saved = world.getDynamicProperty(KEY);
    if (typeof saved === 'string') {
      const values = JSON.parse(saved);
      for (const k in cache) if (typeof values[k] === 'boolean') cache[k] = values[k];
    }
  }
  return cache;
}

/** @param {Record<string, boolean>} changes */
export function saveSettings(changes) {
  cache = { ...settings(), ...changes };
  world.setDynamicProperty(KEY, JSON.stringify(cache));
}
