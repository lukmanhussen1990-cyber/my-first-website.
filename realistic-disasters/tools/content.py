"""One table with everything that has a name: items, blocks, entities. Used by the generators and by the checks."""

DISASTERS = ["tornado", "earthquake", "tsunami", "flash_flood", "volcano", "meteor", "thunderstorm", "hurricane", "wildfire", "blizzard", "sandstorm", "sinkhole"]
DISASTER_ITEMS = [f"{d}_item" for d in DISASTERS]

NAMES = {
    "tornado": "Tornado", "earthquake": "Earthquake", "tsunami": "Tsunami", "flash_flood": "Flash Flood", "volcano": "Volcano", "meteor": "Meteor",
    "thunderstorm": "Thunderstorm", "hurricane": "Hurricane", "wildfire": "Wildfire", "blizzard": "Blizzard", "sandstorm": "Sandstorm", "sinkhole": "Sinkhole",
}
# Real scale names for strength 1 to 5.
SCALES = {
    "tornado": ["EF1", "EF2", "EF3", "EF4", "EF5"],
    "earthquake": ["M5", "M6", "M7", "M8", "M9"],
    "tsunami": ["3 m", "5 m", "7 m", "9 m", "12 m"],
    "flash_flood": ["Minor (2 m)", "Moderate (3 m)", "Major (4 m)", "Record (5 m)", "Catastrophic (7 m)"],
    "volcano": ["VEI 1", "VEI 2", "VEI 3", "VEI 4", "VEI 5"],
    "meteor": ["8 m crater", "12 m crater", "16 m crater", "22 m crater", "28 m crater + shower"],
    "thunderstorm": ["Marginal", "Slight", "Enhanced", "Moderate", "High risk"],
    "hurricane": ["Category 1", "Category 2", "Category 3", "Category 4", "Category 5"],
    "wildfire": ["Low", "Moderate", "High", "Very high", "Extreme"],
    "blizzard": ["Notable", "Significant", "Major", "Crippling", "Extreme"],
    "sandstorm": ["Light", "Moderate", "Strong", "Severe", "Extreme"],
    "sinkhole": ["8 m wide", "12 m wide", "16 m wide", "22 m wide", "28 m wide"],
}
# Text behind the name in the action bar: signs, build-up, peak, fade, aftermath and special moments.
PHASES = {
    "tornado": dict(signs="the sky turns green", build="touching down", peak="on the ground", fade="lifting", after="debris is falling"),
    "earthquake": dict(signs="a rumble comes closer", build="first jolts", peak="the ground is shaking", fade="easing off", after="aftershocks are possible", shock="aftershock"),
    "tsunami": dict(signs="the sea pulls back", build="the wave is coming", peak="flooding the coast", fade="the water stands", after="the water drains away"),
    "flash_flood": dict(signs="heavy rain", build="the water is rising", peak="highest water", fade="the water is sinking", after="mud everywhere"),
    "volcano": dict(signs="steam and small quakes", build="the ground is rising", peak="erupting", fade="dying down", after="ash is falling"),
    "meteor": dict(signs="a light in the sky", build="incoming", peak="impact", fade="stones from the sky", after="the crater is glowing"),
    "thunderstorm": dict(signs="dark clouds", build="first lightning", peak="lightning all around", fade="moving away", after="last rain"),
    "hurricane": dict(signs="wind is picking up", build="outer rain bands", peak="the eye wall", eye="the calm eye", wall2="the second eye wall", fade="moving inland", after="last gusts"),
    "wildfire": dict(signs="smell of smoke", build="catching fire", peak="spreading with the wind", fade="burning out", after="ash and embers"),
    "blizzard": dict(signs="it is getting cold", build="first snow", peak="white-out", fade="clearing up", after="deep snow"),
    "sandstorm": dict(signs="a wall of dust on the horizon", build="the dust wall is coming", peak="no sight", fade="settling", after="sand everywhere"),
    "sinkhole": dict(signs="cracks in the ground", build="the ground sags", peak="collapsing", fade="the edge crumbles", after="the edge crumbles"),
}

TOOLS = ["control_book", "calm_stone", "restore_land", "weather_radio", "gas_mask", "disaster_core"]
MEDICINE = ["tweezers", "bitter_tea", "worm_pills", "surgery_kit", "serum", "blood_test"]
PARTS = ["infected_meat", "seared_meat", "worm_gland", "worm_teeth"]
NEST_BLOCKS = ["egg_cluster", "nest_flesh", "slime_threads"]
ITEM_NAMES = {
    "control_book": "Control Book", "calm_stone": "Calm Stone", "restore_land": "Restore Land", "weather_radio": "Weather Radio", "gas_mask": "Gas Mask", "disaster_core": "Disaster Core",
    "tweezers": "Tweezers", "bitter_tea": "Bitter Tea", "worm_pills": "Worm Pills", "surgery_kit": "Surgery Kit", "serum": "Serum", "blood_test": "Blood Test",
    "infected_meat": "Infected Meat", "seared_meat": "Seared Meat", "worm_gland": "Worm Gland", "worm_teeth": "Worm Teeth",
}
BLOCK_NAMES = {
    "egg_cluster": "Egg Cluster", "nest_flesh": "Nest Flesh", "slime_threads": "Slime Threads", "ash_layer": "Ash", "sand_layer": "Drifted Sand", "charred_log": "Charred Log",
    "scorched_earth": "Scorched Earth", "cracked_ground": "Cracked Ground", "wet_sand": "Wet Sand", "seaweed": "Seaweed", "hot_meteorite": "Hot Meteorite", "meteorite": "Meteorite",
    "lava_crust": "Lava Crust", "wildfire": "Wildfire",
}
ENTITY_NAMES = {"larva": "Hollow Worm Larva", "adult_worm": "Hollow Worm"}

ITEMS = DISASTER_ITEMS + TOOLS + MEDICINE + PARTS

GROUP_DISASTERS = [f"rdp:{i}" for i in DISASTER_ITEMS + TOOLS]
GROUP_PARASITE = [f"rdp:{i}" for i in MEDICINE + NEST_BLOCKS + PARTS] + ["rdp:larva_spawn_egg", "rdp:adult_worm_spawn_egg"]
