// Keeps the game smooth: counts block changes, particles and time, and halves effects when the phone gets slow.
import { LIMIT } from "../config.js";

export const speed = {
  /** 1 = full effects; halved every time the game is slow, raised again when it recovers. */
  quality: 1,
  blocks: LIMIT.blocksPerTick,
  particles: LIMIT.particlesPerTick,
  start: 0,
  /** Milliseconds the last tick needed for everything but the big jobs. */
  used: 0,
  tick: 0,
  /** Highest values since the last look, for tests. */
  most: { blocks: 0, particles: 0, ms: 0 },
  /** Longest time of each part of the tick in milliseconds, for tests. @type {Record<string, number>} */
  parts: {},
};

let mark = 0, slow = 0, good = 0;

export function beginTick(tick) {
  const s = speed;
  s.most.blocks = Math.max(s.most.blocks, LIMIT.blocksPerTick - s.blocks);
  s.most.particles = Math.max(s.most.particles, LIMIT.particlesPerTick - s.particles);
  s.start = Date.now();
  s.tick = tick;
  s.blocks = LIMIT.blocksPerTick;
  s.particles = LIMIT.particlesPerTick;
  if (tick % 20) return;
  if (mark) judge(s.start - mark);
  mark = s.start;
}

/** Decides after every 20 ticks whether effects have to shrink. */
export function judge(ms) {
  if (ms > LIMIT.slowMs) {
    good = 0;
    if (++slow >= LIMIT.slowTimes) {
      slow = 0;
      speed.quality = Math.max(0.25, speed.quality / 2);
    }
  } else {
    slow = 0;
    if (speed.quality < 1 && ++good >= 3) {
      good = 0;
      speed.quality = Math.min(1, speed.quality * 2);
    }
  }
}

export const elapsed = () => Date.now() - speed.start;
/** True while this tick still has time for new work. */
export const hasTime = () => Date.now() - speed.start < LIMIT.tickMs;

/** Takes n block changes from the budget of this tick; false if there are not enough left. */
export function take(n = 1) {
  if (speed.blocks < n) return false;
  speed.blocks -= n;
  return true;
}
/** Gives back changes that were not needed after all. */
export const refund = (n) => { speed.blocks += n; };
