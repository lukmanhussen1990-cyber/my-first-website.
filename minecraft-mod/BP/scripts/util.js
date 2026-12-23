// Small vector helpers shared by both mobs.
export const sub = (a, b) => ({ x: a.x - b.x, y: a.y - b.y, z: a.z - b.z });
export const add = (a, b) => ({ x: a.x + b.x, y: a.y + b.y, z: a.z + b.z });
export const mul = (a, s) => ({ x: a.x * s, y: a.y * s, z: a.z * s });
export const dot = (a, b) => a.x * b.x + a.y * b.y + a.z * b.z;
export const cross = (a, b) => ({ x: a.y * b.z - a.z * b.y, y: a.z * b.x - a.x * b.z, z: a.x * b.y - a.y * b.x });
export const len = (a) => Math.sqrt(dot(a, a));
export const norm = (a) => { const l = len(a) || 1; return mul(a, 1 / l); };
export const flat = (a) => norm({ x: a.x, y: 0, z: a.z });
export const dist = (a, b) => len(sub(a, b));
export const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
/** Angle between two unit vectors, in radians. */
export const angle = (a, b) => Math.acos(clamp(dot(a, b), -1, 1));

export function health(entity) {
  try { return entity.isValid ? entity.getComponent('minecraft:health')?.currentValue ?? 0 : 0; }
  catch { return 0; }
}

export function hasFamily(entity, family) {
  try { return entity.getComponent('minecraft:type_family')?.hasTypeFamily(family) ?? false; }
  catch { return false; }
}

const COLOURS = ['white', 'orange', 'magenta', 'light_blue', 'yellow', 'lime', 'pink', 'gray', 'light_gray',
  'cyan', 'purple', 'blue', 'brown', 'green', 'red', 'black'];
/** You can see (and shoot) straight through these. */
export const GLASS = ['minecraft:glass', 'minecraft:glass_pane', 'minecraft:iron_bars',
  ...COLOURS.flatMap((c) => [`minecraft:${c}_stained_glass`, `minecraft:${c}_stained_glass_pane`])];

/** True when no solid block stands between two points (glass does not count). */
export function clearLine(dimension, from, to) {
  const d = sub(to, from);
  const distance = len(d);
  if (distance < 0.6) return true;
  try {
    return !dimension.getBlockFromRay(from, mul(d, 1 / distance), {
      maxDistance: distance - 0.3, includePassableBlocks: false, includeLiquidBlocks: false, excludeTypes: GLASS,
    });
  } catch { return false; }
}
