// Every number of the add-on lives here. Times are in seconds unless a name says "ticks" (20 ticks = 1 second).

/** What a new world starts with. Everything can be changed in the Control Book. */
export const DEFAULTS = {
  breakBlocks: true, // disasters break blocks
  strength: 3, // strength when an item is just used (1 to 5)
  radius: 48, // disaster size in blocks from the centre
  natural: false, // disasters that start by themselves
  parasites: true, // parasites found in nature
  deathMinutes: 12, // from infection to death without a cure
  horror: 2, // 1 mild, 2 scary with some blood, 3 more blood
  shake: 2, // camera shake: 0 off, 1 weak, 2 medium, 3 strong
  creativeInfection: false, // infection in creative mode
};

/** Speed limits for the phone. */
export const LIMIT = {
  blocksPerTick: 250, // block changes per tick, whole add-on
  particlesPerTick: 20, // spawnParticle calls per tick
  debris: 40, // flying blocks at the same time
  larvae: 12, // larvae near a player
  adults: 2, // adult worms near a player
  hosts: 8, // infected mobs at the same time
  jobMs: 10, // milliseconds per tick for big jobs
  tickMs: 8, // stop starting new work in a tick after this many milliseconds
  allMs: 15, // everything together: big jobs only get what the rest of the tick has left
  slowMs: 1400, // 20 ticks longer than this count as slow
  slowTimes: 2, // so many slow measurements in a row halve the effects
};

/** Rules that all disasters share. */
export const RULES = {
  reach: 48, // how far away an item can start a disaster
  skyReach: 24, // start distance when looking at the sky
  cooldown: 2, // seconds between two uses
  breakBelow: 0.92, // chance to break a class below the strength
  breakSame: 0.17, // chance to break the class that equals the strength
  debrisShare: 0.1, // one in ten broken blocks flies
  debrisDamage: 8, // most damage of one flying block (8 = 4 hearts)
  animalLead: 10, // animals feel it so many seconds before it hits
  undoKeep: 2, // disasters that can be undone
  undoMargin: 16, // blocks around the disaster that are saved as well
  shortWarning: 4, // seconds of the "short" warning
  minGapDays: 2, // natural disasters: fewest days between two
  maxGapDays: 5, // natural disasters: most days between two
  firstDay: 3, // natural disasters never come before this day
  naturalMax: 3, // natural disasters: highest strength
  hazardDays: 24000, // ticks per Minecraft day
};

/** The 12 disasters. "signs" is the realistic warning time in seconds. Lists run from strength 1 to 5. */
export const D = {
  tornado: {
    signs: 15, build: 8, fade: 8, after: 14,
    peak: [60, 75, 90, 105, 120], // seconds on the ground
    speed: [4, 5, 6.2, 7.6, 9], // blocks per second along the path
    core: [2.6, 3.4, 4.4, 5.6, 7], // funnel radius at the ground
    damage: [5, 6.5, 8, 10, 12], // radius in which blocks break
    pull: [13, 16, 20, 25, 30], // radius in which things are pulled in
    columns: [10, 13, 17, 21, 26], // columns tested per tick
    height: 44, // funnel height in blocks
    lift: 0.115, // upward pull per tick
    throwOut: 1.35, // speed when something is thrown out
    scour: [0.03, 0.08, 0.2, 0.45, 0.75], // chance to scrape grass off right below the funnel
  },
  earthquake: {
    signs: 10, pwave: 4, fade: 8, after: 10,
    peak: [10, 13, 17, 21, 25], // seconds of heavy shaking
    names: [5, 6, 7, 8, 9], // magnitude
    crackFrom: 3, // strength (magnitude 7) from which the ground tears open
    crackLength: [0, 0, 32, 46, 60], crackWidth: [0, 0, 2, 3, 4], crackDepth: [0, 0, 8, 14, 20],
    lavaFrom: 5, // strength with lava in the crack
    aftershocks: [2, 4], aftershockWindow: 120, // number and seconds
    tsunamiFrom: 4, // strength that sets off a tsunami near the sea
  },
  tsunami: {
    signs: 15, fade: 6, after: 12,
    wave: [3, 5, 7, 9, 12], // wave height in blocks
    speed: 8, // blocks per second
    waves: [2, 2, 2, 3, 3], // number of waves
    gap: 7, // seconds between two waves
    drain: 40, // seconds until the land is dry again
    sea: 40, // sea has to be this near
    minWater: 240, // water columns that count as a sea or a large lake
    width: [44, 48, 52, 52, 50], // width of the wave front in blocks
  },
  flash_flood: {
    signs: 12, after: 12,
    depth: [2, 3, 4, 5, 7], // water depth in blocks
    rise: [15, 14, 13, 12, 10], // seconds per block
    hold: 25, // seconds at the highest level
    drain: 30, // seconds until it is gone
    doors: 20, // closed doors hold this long
    push: [0.012, 0.016, 0.021, 0.026, 0.032], // current per tick
  },
  volcano: {
    signs: 30, build: 60, fade: 20, after: 150,
    cone: [12, 16, 22, 28, 35], // height in blocks
    peak: [45, 55, 65, 75, 90], // seconds of eruption
    bombs: [0.5, 0.8, 1.2, 1.7, 2.3], // lava bombs per second
    streams: [1, 2, 3, 4, 5], streamLength: [26, 32, 38, 44, 50],
    cloudFrom: 4, // strength with a burning cloud
    cloudDamage: 7, // damage per second in the burning cloud, outdoors
    ash: [3, 4, 5, 6, 7], // highest ash layer
  },
  meteor: {
    signs: 8, after: 20,
    radius: [4, 6, 8, 11, 14], // crater radius
    small: 8, smallRadius: [2, 3], // shower at strength 5
    eggs: 8, // one in this many meteors carries an egg cluster
    eggHatch: 60, // seconds until it hatches
  },
  thunderstorm: {
    signs: 12, fade: 15, after: 8,
    bolts: [6, 12, 20, 30, 45], // bolts per minute
    peak: [60, 65, 70, 75, 80],
    delay: 1 / 5, // ticks of thunder delay per block of distance
    damage: 7, // damage of a direct hit
  },
  hurricane: {
    signs: 20, bands: 45, wall: 60, eye: 20, wall2: 60, fade: 25, after: 10, // about 4 minutes
    push: [0.012, 0.018, 0.026, 0.036, 0.048], // wind per tick
    surge: [2, 2, 3, 4, 4], // how far the sea rises
    columns: [4, 6, 8, 11, 14], // columns tested per tick
  },
  wildfire: {
    signs: 10, peak: [60, 70, 80, 95, 110], fade: 12, after: 10,
    burning: [30, 50, 70, 90, 120], // burning blocks at once
    burn: [3, 8], // seconds one block burns
    ember: 0.05, emberJump: [6, 14], // chance and distance of flying embers
    heat: 4.5, // blocks around the fire that hurt
  },
  blizzard: {
    signs: 12, build: 10, peak: [70, 80, 90, 100, 110], fade: 15, after: 8,
    view: [24, 16, 10, 7, 5], // how far one can see
    warmth: 100, cold: [1.1, 1.5, 2, 2.6, 3.2], // warmth and its loss per second
    wet: 1.8, leather: 0.18, // factor when wet, part saved per piece of leather
    warm: 6, // warmth gained per second near a fire or in a closed room
    layers: [4, 6, 8, 11, 14], // columns that get snow per tick
  },
  sandstorm: {
    signs: 14, build: 8, peak: [60, 70, 80, 90, 100], fade: 14, after: 8,
    view: [24, 16, 10, 7, 5],
    push: [0.008, 0.012, 0.017, 0.022, 0.028],
    hurtEvery: [8, 7, 6, 5, 4], // seconds between two small hits without a mask or helmet
    layers: [4, 5, 7, 9, 11],
  },
  sinkhole: {
    signs: 10, crumble: 30, after: 6,
    radius: [4, 6, 8, 11, 14], depth: [8, 11, 15, 19, 24],
    stages: [3, 4, 4, 5, 6], // steps in which the ground drops
  },
};

/** Life inside a host. Stage ends are given for a total of 12 minutes and stretch with the setting. */
export const INFECTION = {
  total: 720,
  stageEnds: [120, 300, 480, 630, 720],
  hearts: [0, 1, 5, 8, 9], // hearts eaten at the end of each stage
  firstBite: 60, // stage 2: seconds until the first heart is eaten
  biteEvery: [0, 0, 45, 50, 4], // seconds between two eaten hearts, per stage
  mealDelay: 20, // a real meal delays the next heart
  starving: 2, // eats this much faster when the hunger bar is empty
  itchEvery: [22, 40],
  cramps: 45,
  controlEvery: 25, controlTicks: [20, 40], // stage 4 takes the legs
  dropChance: 0.35, // stage 3: chance per bite to drop the held item
  larvaeOut: [3, 5], // hatching
  regrow: 20, // seconds per heart after a cure
  immune: 300, // seconds without a new infection after a cure
  halfGrown: 180, // seconds until the hatched worm is full size
};

/** How the parasite gets in. Chances are 0 to 1. */
export const CATCH = {
  cling: 5, clingArmour: 10, // seconds to shake a larva off, without and with full armour
  presses: 4, pressWindow: 60, // quick presses, ticks in which they have to come
  biteTicks: 22, biteDamage: 1,
  rawMeat: 0.1, rottenFlesh: 0.25, infectedMeat: 0.6,
  water: 0.03, waterEvery: 10, // swamp or flood water, below half health
  mobHit: 0.1, armourFactor: 0.5,
  spores: 0.05, sporesEvery: 10, sporesReach: 4,
};

export const CURE = {
  tweezersWindow: 60, tweezersChance: 0.5, // early infection
  teaSleep: 180, // Bitter Tea: seconds the worm sleeps
  pillsDelay: 60, // Worm Pills in stages 4 and 5
  surgeryStill: 5, surgerySlow: 20,
  serumWeak: 60,
  blood: 6, // seconds the Blood Test result is shown
};

export const HOST = {
  seen: 0.02, // 1 in 50 animals
  dies: [300, 480], // seconds until the host dies
  larvae: [2, 4],
  reach: 32, // animals are looked at within this distance
  attack: 0.12, // chance per second that a larva without a player bites an animal next to it
  meat: [1, 2],
};

export const LARVA = {
  health: 8,
  sunDamage: 1, sunEvery: 40, // ticks
  jump: 0.42,
};

export const ADULT = {
  health: 120,
  loud: 24, walk: 12, sneak: 5, // how far it feels steps
  loudTicks: 60, // a loud action is felt this long
  digSpeed: [0.2, 0.34], // blocks per tick under the ground: search, hunt
  depth: 4, // how deep it travels
  runUp: 9, // blocks it goes away before it comes back for an attack
  warn: 20, // ticks of shaking before it bursts out
  burstDamage: 6, burstLift: 0.95, burstReach: 2.6,
  surfaceTicks: [160, 260], // how long it stays above the ground
  swallowBelow: 10, // health at which it swallows without an ambush
  swallowChance: 0.55, // after an ambush
  swallowSeconds: 8, swallowHurt: 40, // seconds to get free, ticks per lost heart
  hits: 6, presses: 8, taps: 4,
  infect: 0.5, // chance after it spits me out
  sunDamage: 1,
  growPerMeal: 0.1, maxSize: 1.5,
  nestAfter: 600, // seconds in one place
  chase: 48, // gives up beyond this distance
};

export const NEST = {
  limit: 40, // blocks of one nest
  hatch: 5, // eggs hatch when somebody walks this near
  larvae: [1, 3],
  tries: 0.004, // chance per check that a wild nest appears near a player
  distance: [28, 56],
};

export const CROSS = {
  mudLarvae: [2, 4], // after a flood or tsunami
  quakeNest: 0.35, // strength 4 and 5: chance to break open a nest
  tornadoLarvae: 0.3, // chance that a tornado in a swamp carries larvae
};

/** Gas mask and tools. */
export const TOOL = {
  maskWear: 60, // ticks of protection per point of wear
  radioReach: 160,
};
