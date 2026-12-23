#!/usr/bin/env python3
"""Writes the behaviour pack data (everything except the scripts) and the language files of both packs."""
import json, os, shutil, uuid
from content import *

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BP, RP = f"{ROOT}/BP", f"{ROOT}/RP"
VERSION = [1, 0, 0]


def save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        if isinstance(data, str):
            f.write(data)
        else:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")


# ------------------------------------------------------------------ manifests
IDS = f"{HERE}/uuids.json"
if not os.path.exists(IDS):
    save(IDS, {k: str(uuid.uuid4()) for k in ("bp", "bp_data", "bp_script", "rp", "rp_data")})
U = json.load(open(IDS))


def manifests():
    head = lambda name, desc, u: {"name": name, "description": desc, "uuid": u, "version": VERSION, "min_engine_version": [1, 21, 100]}
    save(f"{BP}/manifest.json", {
        "format_version": 2,
        "header": head("Realistic Disasters and Parasite", "12 natural disasters in your inventory and a parasite that eats you from the inside. Behaviour pack.", U["bp"]),
        "modules": [
            {"type": "data", "uuid": U["bp_data"], "version": VERSION},
            {"type": "script", "language": "javascript", "uuid": U["bp_script"], "version": VERSION, "entry": "scripts/main.js"},
        ],
        "dependencies": [
            {"uuid": U["rp"], "version": VERSION},
            {"module_name": "@minecraft/server", "version": "2.1.0"},
            {"module_name": "@minecraft/server-ui", "version": "2.0.0"},
        ],
    })
    save(f"{RP}/manifest.json", {
        "format_version": 2,
        "header": head("Realistic Disasters and Parasite", "Models, textures, particles, fog and sounds for the add-on. Resource pack.", U["rp"]),
        "modules": [{"type": "resources", "uuid": U["rp_data"], "version": VERSION}],
    })


# ------------------------------------------------------------------ items
def item(name, button=None, stack=64, extra=None):
    c = {
        "minecraft:icon": f"rdp_{name}",
        "minecraft:display_name": {"value": f"item.rdp:{name}"},
        "minecraft:max_stack_size": stack,
    }
    if button:
        c["minecraft:interact_button"] = button
    c.update(extra or {})
    return {"format_version": "1.21.90", "minecraft:item": {"description": {"identifier": f"rdp:{name}", "menu_category": {"category": "items"}}, "components": c}}


def drink(nutrition=0, seconds=1.6, animation="drink"):
    return {
        "minecraft:food": {"nutrition": nutrition, "saturation_modifier": 0 if not nutrition else 0.3, "can_always_eat": not nutrition},
        "minecraft:use_modifiers": {"use_duration": seconds, "movement_modifier": 0.4},
        "minecraft:use_animation": animation,
    }


def items():
    shutil.rmtree(f"{BP}/items", ignore_errors=True)
    out = {}
    for d in DISASTERS:
        out[f"{d}_item"] = item(f"{d}_item", "START", 16, {"minecraft:cooldown": {"category": "rdp_disaster", "duration": 2.0}, "minecraft:hover_text_color": "gold"})
    out["disaster_core"] = item("disaster_core", stack=64, extra={"minecraft:hover_text_color": "gold"})
    out["control_book"] = item("control_book", "OPEN", 1)
    out["calm_stone"] = item("calm_stone", "CALM", 1, {"minecraft:glint": True})
    out["restore_land"] = item("restore_land", "RESTORE", 1)
    out["weather_radio"] = item("weather_radio", "LISTEN", 1)
    out["gas_mask"] = item("gas_mask", None, 1, {
        "minecraft:wearable": {"slot": "slot.armor.head", "protection": 1},
        "minecraft:durability": {"max_durability": 240},
        "minecraft:repairable": {"repair_items": [{"items": ["minecraft:charcoal", "minecraft:leather"], "repair_amount": "query.max_durability * 0.25"}]},
        "minecraft:enchantable": {"slot": "armor_head", "value": 8},
    })
    out["tweezers"] = item("tweezers", "PULL", 1, {"minecraft:durability": {"max_durability": 32}, "minecraft:hand_equipped": True})
    out["bitter_tea"] = item("bitter_tea", "DRINK", 16, drink())
    out["worm_pills"] = item("worm_pills", "SWALLOW", 16, drink(animation="eat"))
    out["serum"] = item("serum", "DRINK", 16, {**drink(), "minecraft:hover_text_color": "aqua"})
    out["surgery_kit"] = item("surgery_kit", "OPERATE", 16)
    out["blood_test"] = item("blood_test", "TEST", 16)
    out["infected_meat"] = item("infected_meat", "EAT", 64, {**drink(3, animation="eat"), "minecraft:tags": {"tags": ["minecraft:is_food", "minecraft:is_meat"]}})
    out["seared_meat"] = item("seared_meat", "EAT", 64, {**drink(6, animation="eat"), "minecraft:tags": {"tags": ["minecraft:is_food", "minecraft:is_cooked", "minecraft:is_meat"]}})
    out["worm_gland"] = item("worm_gland", stack=16, extra={"minecraft:hover_text_color": "aqua"})
    out["worm_teeth"] = item("worm_teeth", stack=64)
    for n, d in out.items():
        save(f"{BP}/items/{n}.json", d)
    assert sorted(out) == sorted(ITEMS), set(out) ^ set(ITEMS)


def catalog():
    save(f"{BP}/item_catalog/crafting_item_catalog.json", {
        "format_version": "1.21.60",
        "minecraft:crafting_items_catalog": {"categories": [{"category_name": "items", "groups": [
            {"group_identifier": {"icon": "rdp:tornado_item", "name": "rdp:itemGroup.name.disasters"}, "items": GROUP_DISASTERS},
            {"group_identifier": {"icon": "rdp:worm_pills", "name": "rdp:itemGroup.name.parasite"}, "items": GROUP_PARASITE},
        ]}]},
    })


# ------------------------------------------------------------------ recipes
def recipes():
    shutil.rmtree(f"{BP}/recipes", ignore_errors=True)

    def shaped(name, pattern, key):
        save(f"{BP}/recipes/{name}.json", {"format_version": "1.20.10", "minecraft:recipe_shaped": {
            "description": {"identifier": f"rdp:{name}"}, "tags": ["crafting_table"], "pattern": pattern,
            "key": {k: {"item": v} for k, v in key.items()}, "unlock": [{"item": key.get("C", key["M"] if "M" in key else list(key.values())[0])}], "result": {"item": f"rdp:{name}"}}})

    def shapeless(name, parts, result=None, count=1):
        result = result or f"rdp:{name}"
        save(f"{BP}/recipes/{name}.json", {"format_version": "1.20.10", "minecraft:recipe_shapeless": {
            "description": {"identifier": f"rdp:{name}"}, "tags": ["crafting_table"],
            "ingredients": [{"item": i, "count": n} if n > 1 else {"item": i} for i, n in parts], "unlock": [{"item": parts[0][0]}], "result": {"item": result, "count": count}}})

    m = lambda n: f"minecraft:{n}"
    shaped("disaster_core", ["CRC", "RMR", "CRC"], {"C": m("copper_ingot"), "R": m("redstone"), "M": m("ender_pearl")})
    for d, (corner, side) in {
        "tornado": ("feather", "wind_charge"), "earthquake": ("cobbled_deepslate", "iron_ingot"), "tsunami": ("prismarine_shard", "ice"), "flash_flood": ("clay_ball", "waterlily"),
        "volcano": ("magma", "blaze_powder"), "meteor": ("obsidian", "fire_charge"), "thunderstorm": ("amethyst_shard", "lightning_rod"), "hurricane": ("prismarine_crystals", "wind_charge"),
        "wildfire": ("coal", "fire_charge"), "blizzard": ("snow", "packed_ice"), "sandstorm": ("sandstone", "feather"), "sinkhole": ("gravel", "pointed_dripstone"),
    }.items():
        shaped(f"{d}_item", ["ASA", "SCS", "ASA"], {"A": m(corner), "S": m(side), "C": "rdp:disaster_core"})
    shapeless("control_book", [(m("book"), 1), (m("redstone"), 1)])
    shapeless("calm_stone", [(m("lapis_block"), 1), (m("smooth_stone"), 1), (m("feather"), 1)])
    shapeless("restore_land", [(m("clock"), 1), (m("dirt"), 4), (m("glowstone_dust"), 4)])
    shapeless("weather_radio", [(m("noteblock"), 1), (m("copper_ingot"), 1), (m("redstone"), 2)])
    shapeless("gas_mask", [(m("leather_helmet"), 1), (m("glass_pane"), 2), (m("charcoal"), 1)])
    shapeless("tweezers", [(m("iron_ingot"), 2), (m("iron_nugget"), 1)])
    shapeless("bitter_tea", [(m("glass_bottle"), 1), (m("pumpkin_seeds"), 1), (m("oxeye_daisy"), 1)])
    shapeless("worm_pills", [(m("glass_bottle"), 1), (m("pumpkin_seeds"), 1), (m("sugar"), 1), (m("glowstone_dust"), 1)])
    shapeless("surgery_kit", [(m("shears"), 1), (m("string"), 1), (m("paper"), 1), (m("honey_bottle"), 1)])
    shapeless("blood_test", [(m("glass_bottle"), 1), (m("iron_nugget"), 1), (m("paper"), 1)])
    shapeless("serum", [("rdp:worm_gland", 1), (m("golden_apple"), 1), (m("ghast_tear"), 1), (m("glass_bottle"), 1)])
    shapeless("teeth_to_meal", [("rdp:worm_teeth", 1)], m("bone_meal"), 3)
    for tag, n in (("furnace", "seared_meat_furnace"), ("smoker", "seared_meat_smoker"), ("campfire", "seared_meat_campfire")):
        save(f"{BP}/recipes/{n}.json", {"format_version": "1.20.10", "minecraft:recipe_furnace": {
            "description": {"identifier": f"rdp:{n}"}, "tags": [tag], "input": "rdp:infected_meat", "output": "rdp:seared_meat", "unlock": [{"item": "rdp:infected_meat"}]}})


# ------------------------------------------------------------------ blocks
def block(name, comps, category="none", states=None, permutations=None, traits=None):
    d = {"identifier": f"rdp:{name}", "menu_category": {"category": category}}
    if states:
        d["states"] = states
    if traits:
        d["traits"] = traits
    b = {"description": d, "components": comps}
    if permutations:
        b["permutations"] = permutations
    save(f"{BP}/blocks/{name}.json", {"format_version": "1.21.90", "minecraft:block": b})


FULL = {"minecraft:geometry": "minecraft:geometry.full_block"}


def tex(t, method="opaque", **more):
    return {"minecraft:material_instances": {"*": {"texture": t, "render_method": method, **more}}}


def tick(a, b):
    return {"minecraft:tick": {"interval_range": [a, b], "looping": True}}


def mine(seconds, blast=3):
    return {"minecraft:destructible_by_mining": {"seconds_to_destroy": seconds}, "minecraft:destructible_by_explosion": {"explosion_resistance": blast}}


def loot(name, *entries):
    """entries: (item, weight, min, max) or None for nothing"""
    pool = [{"type": "empty", "weight": 1} if e is None else {"type": "item", "name": e[0], "weight": e[1], "functions": [{"function": "set_count", "count": {"min": e[2], "max": e[3]}}]} for e in entries]
    save(f"{BP}/loot_tables/blocks/rdp/{name}.json", {"pools": [{"rolls": 1, "entries": pool}]} if pool else {"pools": []})
    return {"minecraft:loot": f"loot_tables/blocks/rdp/{name}.json"}


def blocks():
    shutil.rmtree(f"{BP}/blocks", ignore_errors=True)
    shutil.rmtree(f"{BP}/loot_tables/blocks", ignore_errors=True)
    no_box = {"minecraft:collision_box": False, "minecraft:light_dampening": 0}
    # The nest
    block("nest_flesh", {**FULL, **tex("rdp_nest_flesh"), **mine(1.2, 1), "minecraft:light_emission": 3, "minecraft:map_color": "#8a4a44", "minecraft:friction": 0.5,
                         **tick(100, 200), "rdp:nest_grow": {"limit": 40}}, "items")
    block("egg_cluster", {"minecraft:geometry": "geometry.rdp.egg_cluster", **tex("rdp_egg_cluster", "alpha_test"), **mine(0.6, 0), "minecraft:light_emission": 5, "minecraft:light_dampening": 0,
                          "minecraft:collision_box": {"origin": [-6, 0, -6], "size": [12, 9, 12]}, "minecraft:selection_box": {"origin": [-7, 0, -7], "size": [14, 11, 14]}, "minecraft:map_color": "#d8b48a",
                          "minecraft:placement_filter": {"conditions": [{"allowed_faces": ["up"]}]}, **loot("egg_cluster"), **tick(12, 18), "rdp:eggs": {}}, "items")
    block("slime_threads", {"minecraft:geometry": "geometry.rdp.slime_threads", **tex("rdp_slime_threads", "blend", ambient_occlusion=False), **mine(0.3, 0), **no_box,
                            "minecraft:selection_box": {"origin": [-6, 2, -6], "size": [12, 14, 12]}, "minecraft:map_color": "#c9b79a",
                            "minecraft:placement_filter": {"conditions": [{"allowed_faces": ["down"]}]}, **loot("slime_threads", ("minecraft:string", 1, 0, 1)), **tick(60, 100), "rdp:nest_part": {}}, "items")
    # Layers that pile up: ash and sand
    for n, t, color in (("ash_layer", "rdp_ash", "#4a4748"), ("sand_layer", "rdp_drift", "#dbcb9b")):
        block(n, {"minecraft:geometry": "geometry.rdp.layer_1", **tex(t), **mine(0.35, 0.1), "minecraft:light_dampening": 0, "minecraft:map_color": color,
                  "minecraft:placement_filter": {"conditions": [{"allowed_faces": ["up"]}]}, "minecraft:replaceable": {}, "minecraft:friction": 0.5,
                  **(loot(n, None, ("minecraft:gunpowder", 1, 0, 1)) if n == "ash_layer" else loot(n, ("minecraft:sand", 1, 0, 1)))},
              states={"rdp:layers": [1, 2, 3, 4, 5, 6, 7]},
              permutations=[{"condition": f"q.block_state('rdp:layers') == {i}", "components": {
                  "minecraft:geometry": f"geometry.rdp.layer_{i}",
                  "minecraft:collision_box": {"origin": [-8, 0, -8], "size": [16, max(1, i * 2 - 2), 16]} if i > 1 else False,
                  "minecraft:selection_box": {"origin": [-8, 0, -8], "size": [16, i * 2, 16]}}} for i in range(1, 8)])
    # Burnt and torn land
    turn = {"up": [0, 0, 0], "down": [0, 0, 0], "north": [90, 0, 0], "south": [90, 0, 0], "east": [0, 0, 90], "west": [0, 0, 90]}
    block("charred_log", {**FULL, "minecraft:material_instances": {"*": {"texture": "rdp_charred_side"}, "up": {"texture": "rdp_charred_top"}, "down": {"texture": "rdp_charred_top"}}, **mine(1.6, 2),
                          "minecraft:map_color": "#1d1a19", **loot("charred_log", ("minecraft:charcoal", 1, 1, 2))},
          traits={"minecraft:placement_position": {"enabled_states": ["minecraft:block_face"]}},
          permutations=[{"condition": f"q.block_state('minecraft:block_face') == '{f}'", "components": {"minecraft:transformation": {"rotation": r}}} for f, r in turn.items()])
    block("scorched_earth", {**FULL, "minecraft:material_instances": {"*": {"texture": "rdp_scorched_side"}, "up": {"texture": "rdp_scorched_top"}, "down": {"texture": "dirt"}}, **mine(0.75, 0.5),
                             "minecraft:map_color": "#2f2823", **loot("scorched_earth", ("minecraft:dirt", 1, 1, 1))})
    block("cracked_ground", {**FULL, "minecraft:material_instances": {"*": {"texture": "dirt"}, "up": {"texture": "rdp_cracked_top"}}, **mine(0.75, 0.5), "minecraft:map_color": "#6b4a32",
                             **loot("cracked_ground", ("minecraft:dirt", 1, 1, 1))})
    block("wet_sand", {**FULL, **tex("rdp_wet_sand"), **mine(0.7, 0.5), "minecraft:map_color": "#b39a68", "minecraft:friction": 0.45, **loot("wet_sand", ("minecraft:sand", 1, 1, 1)), **tick(600, 1600), "rdp:dries": {}})
    block("seaweed", {"minecraft:geometry": "geometry.rdp.seaweed", **tex("rdp_seaweed", "alpha_test"), **mine(0, 0), **no_box, "minecraft:selection_box": {"origin": [-7, 0, -7], "size": [14, 4, 14]},
                      "minecraft:map_color": "#3d5a26", "minecraft:replaceable": {}, "minecraft:placement_filter": {"conditions": [{"allowed_faces": ["up"]}]}, **loot("seaweed", ("minecraft:kelp", 1, 1, 1))})
    # Hot rock
    block("hot_meteorite", {**FULL, **tex("rdp_hot_meteorite", face_dimming=False, ambient_occlusion=False), **mine(6, 12), "minecraft:light_emission": 13, "minecraft:map_color": "#c2571b",
                            **loot("hot_meteorite", ("minecraft:raw_iron", 6, 2, 4), ("minecraft:raw_gold", 2, 1, 2), ("minecraft:diamond", 1, 1, 1)), **tick(500, 1200), "rdp:core_cools": {}})
    block("meteorite", {**FULL, **tex("rdp_meteorite"), **mine(5, 12), "minecraft:map_color": "#2d2a2e",
                        **loot("meteorite", ("minecraft:raw_iron", 6, 1, 3), ("minecraft:raw_gold", 2, 1, 2), ("minecraft:diamond", 1, 1, 1))})
    block("lava_crust", {**FULL, **tex("rdp_lava_crust", face_dimming=False, ambient_occlusion=False), **mine(4, 10), "minecraft:light_emission": 14, "minecraft:map_color": "#d8571a",
                         **loot("lava_crust"), **tick(160, 420), "rdp:cools": {}})
    block("wildfire", {"minecraft:geometry": "geometry.rdp.wildfire", **tex("rdp_wildfire", "alpha_test", face_dimming=False, ambient_occlusion=False), **mine(0, 0), **no_box, "minecraft:selection_box": False,
                       "minecraft:light_emission": 14, "minecraft:map_color": "#e2701c", "minecraft:replaceable": {}, **loot("wildfire"), **tick(40, 90), "rdp:burns_out": {}})
    made = sorted(f[:-5] for f in os.listdir(f"{BP}/blocks"))
    assert made == sorted(BLOCK_NAMES), set(made) ^ set(BLOCK_NAMES)


# ------------------------------------------------------------------ entities
def entity(name, components, groups=None, events=None, properties=None, spawnable=False):
    d = {"identifier": f"rdp:{name}", "is_spawnable": spawnable, "is_summonable": True}
    if spawnable:
        d["spawn_category"] = "monster"
    if properties:
        d["properties"] = {f"rdp:{k}": v for k, v in properties.items()}
    e = {"description": d}
    if groups:
        e["component_groups"] = groups
    e["components"] = components
    if events:
        e["events"] = events
    save(f"{BP}/entities/{name}.json", {"format_version": "1.21.90", "minecraft:entity": e})


num = lambda lo, hi, default: {"type": "float", "range": [float(lo), float(hi)], "default": float(default), "client_sync": True}
whole = lambda lo, hi, default: {"type": "int", "range": [lo, hi], "default": default, "client_sync": True}
flag = {"type": "bool", "default": False, "client_sync": True}


def effect(name, properties=None, size=(0.2, 0.2), physics=None, more=None, far=None):
    """An entity that is only a picture: nothing can hurt, push or keep it.
    "far": size of the box for shapes that are seen from a long way off. The box that a finger can hit is moved away."""
    if far:
        size = far
        more = {**(more or {}), "minecraft:custom_hit_test": {"hitboxes": [{"width": 0.0, "height": 0.0, "pivot": [0, 200, 0]}]}}
    entity(name, {
        "minecraft:type_family": {"family": ["rdp_effect"]},
        "minecraft:collision_box": {"width": size[0], "height": size[1]},
        "minecraft:health": {"value": 1, "max": 1},
        "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
        "minecraft:physics": physics if physics is not None else {"has_collision": False, "has_gravity": False},
        "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
        "minecraft:fire_immune": {},
        "minecraft:breathable": {"breathes_water": True, "breathes_air": True, "breathes_lava": True, "breathes_solids": True},
        **(more or {}),
    }, properties=properties)


def test(name, value=None, subject="self", op="=="):
    t = {"test": name, "subject": subject, "operator": op}
    if value is not None:
        t["value"] = value
    return t


def entities():
    shutil.rmtree(f"{BP}/entities", ignore_errors=True)
    shutil.rmtree(f"{BP}/spawn_rules", ignore_errors=True)
    # Flying things
    effect("debris", {"spin": num(0, 3, 1)}, (0.6, 0.6), {})
    effect("lava_bomb", {"size": num(0.4, 3, 1)}, (0.5, 0.5), {}, {"minecraft:projectile": {"on_hit": {}, "power": 1.0, "gravity": 0.045, "uncertainty_base": 0, "anchor": 0, "offset": [0, 0, 0], "inertia": 0.995, "liquid_inertia": 0.7, "should_bounce": False}})
    effect("hailstone", {"size": num(0.3, 2, 1)}, (0.25, 0.25), {}, {"minecraft:projectile": {"on_hit": {}, "power": 1.0, "gravity": 0.06, "uncertainty_base": 0, "anchor": 0, "offset": [0, 0, 0], "inertia": 0.99, "liquid_inertia": 0.7}})
    # Big see-through shapes
    effect("tornado", {"power": whole(1, 5, 3), "down": num(0, 1, 0), "tint": whole(0, 5, 0)}, far=(4, 12))
    effect("wave", {"height": num(1, 14, 5), "rise": num(0, 1, 0), "wide": num(8, 60, 48)}, far=(4, 6))
    effect("ash_column", {"power": whole(1, 5, 3), "rise": num(0, 1, 0)}, far=(4, 12))
    effect("dust_wall", {"power": whole(1, 5, 3), "rise": num(0, 1, 0)}, far=(4, 8))
    effect("fire_cloud", {"size": num(0.3, 3, 1), "fade": num(0, 1, 0)}, far=(3, 3))
    effect("meteor", {"size": num(0.4, 5, 1), "glow": num(0, 1, 1)}, far=(3, 3))
    effect("bolt", {"shape": whole(0, 3, 0), "tall": num(0.3, 3, 1)}, far=(1, 8))
    effect("mound", {"size": num(0.5, 2, 1)})
    # Answers which kind of land a place is
    lands = [("desert", ["desert", "mesa"]), ("cold", ["frozen", "cold", "ice"]), ("swamp", ["swamp", "mangrove_swamp"]), ("ocean", ["ocean"]), ("mountain", ["mountain", "mountains", "extreme_hills"]), ("forest", ["forest", "taiga", "jungle", "roofed"])]
    triggers = []
    for i, (land, tags) in enumerate(lands):
        f = {"all_of": [{"any_of": [test("has_biome_tag", t) for t in tags]}, test("enum_property", "unknown") | {"domain": "rdp:land"}]}
        triggers.append({"filters": f, "event": f"rdp:is_{land}"})
    everything = [test("has_biome_tag", t, op="!=") for _, tags in lands for t in tags]
    triggers.append({"filters": {"all_of": everything + [test("enum_property", "unknown") | {"domain": "rdp:land"}]}, "event": "rdp:is_other"})
    entity("biome_probe", {
        "minecraft:type_family": {"family": ["rdp_effect"]}, "minecraft:collision_box": {"width": 0.1, "height": 0.1}, "minecraft:health": {"value": 1, "max": 1},
        "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]}, "minecraft:physics": {"has_collision": False, "has_gravity": False},
        "minecraft:environment_sensor": {"triggers": triggers},
    }, events={f"rdp:is_{l}": {"set_property": {"rdp:land": l}} for l in [x[0] for x in lands] + ["other"]},
        properties={"land": {"type": "enum", "values": ["unknown"] + [x[0] for x in lands] + ["other"], "default": "unknown", "client_sync": False}})

    # The larva
    families = ["rdp_parasite", "monster", "mob"]
    prey = lambda fam, dist, **k: {"filters": {"all_of": [test("is_family", fam, "other"), test("is_family", "rdp_parasite", "other", "!=")]}, "max_dist": dist, **k}
    fear = ["minecraft:fire", "minecraft:soul_fire", "minecraft:lava", "minecraft:flowing_lava", "minecraft:campfire", "minecraft:magma", "rdp:wildfire", "rdp:lava_crust"]
    entity("larva", {
        "minecraft:type_family": {"family": families},
        "minecraft:collision_box": {"width": 0.45, "height": 0.3},
        "minecraft:health": {"value": 8, "max": 8},
        "minecraft:attack": {"damage": 1},
        "minecraft:movement": {"value": 0.3},
        "minecraft:movement.basic": {"max_turn": 40},
        "minecraft:jump.static": {},
        "minecraft:navigation.climb": {"can_path_over_water": True, "avoid_damage_blocks": True},
        "minecraft:can_climb": {},
        "minecraft:physics": {},
        "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True},
        "minecraft:breathable": {"breathes_water": True, "breathes_air": True},
        "minecraft:underwater_movement": {"value": 0.25},
        "minecraft:despawn": {"despawn_from_distance": {}},
        "minecraft:experience_reward": {"on_death": "query.last_hit_by_player ? 3 : 0"},
        "minecraft:loot": {"table": "loot_tables/entities/rdp/larva.json"},
        "minecraft:damage_sensor": {"triggers": [{"cause": "fall", "deals_damage": "no"}, {"cause": "fire", "damage_multiplier": 2.0}, {"cause": "fire_tick", "damage_multiplier": 2.0}, {"cause": "suffocation", "deals_damage": "no"}]},
        "minecraft:conditional_bandwidth_optimization": {},
        "minecraft:behavior.float": {"priority": 0},
        "minecraft:behavior.avoid_block": {"priority": 1, "tick_interval": 5, "search_range": 5, "search_height": 2, "walk_speed_modifier": 1.2, "sprint_speed_modifier": 1.4, "target_selection_method": "nearest", "target_blocks": fear},
        "minecraft:behavior.hurt_by_target": {"priority": 2},
        "minecraft:behavior.nearest_attackable_target": {"priority": 3, "must_see": False, "within_radius": 20, "reselect_targets": True, "entity_types": [
            prey("player", 20), prey("cow", 12), prey("pig", 12), prey("sheep", 12), prey("villager", 12), prey("zombie", 8)]},
        "minecraft:behavior.leap_at_target": {"priority": 4, "yd": 0.42, "must_be_on_ground": True},
        "minecraft:behavior.melee_box_attack": {"priority": 5, "speed_multiplier": 1.3, "track_target": True, "cooldown_time": 1.2},
        "minecraft:behavior.flee_sun": {"priority": 6, "speed_multiplier": 1.2},
        "minecraft:behavior.random_stroll": {"priority": 7, "speed_multiplier": 0.7},
        "minecraft:behavior.look_at_player": {"priority": 8, "look_distance": 6, "probability": 0.02},
        "minecraft:behavior.random_look_around": {"priority": 9},
    }, groups={
        "rdp:grip": {"minecraft:type_family": {"family": families + ["parrot_tame"]}},
        "rdp:no_grip": {"minecraft:type_family": {"family": families}},
    }, events={
        "rdp:grab": {"remove": {"component_groups": ["rdp:no_grip"]}, "add": {"component_groups": ["rdp:grip"]}},
        "rdp:let_go": {"remove": {"component_groups": ["rdp:grip"]}, "add": {"component_groups": ["rdp:no_grip"]}},
    }, properties={"clinging": flag}, spawnable=True)

    # The adult
    mind = {
        "minecraft:physics": {},
        "minecraft:movement": {"value": 0.26},
        "minecraft:behavior.float": {"priority": 0},
        "minecraft:behavior.hurt_by_target": {"priority": 1},
        "minecraft:behavior.nearest_attackable_target": {"priority": 2, "must_see": False, "within_radius": 24, "reselect_targets": True, "entity_types": [
            prey("player", 24), prey("cow", 14), prey("pig", 14), prey("sheep", 14), prey("chicken", 14), prey("villager", 14), prey("zombie", 10)]},
        "minecraft:behavior.melee_box_attack": {"priority": 3, "speed_multiplier": 1.3, "track_target": True, "cooldown_time": 1.6, "horizontal_reach": 1.6},
        "minecraft:behavior.random_stroll": {"priority": 6, "speed_multiplier": 0.8},
        "minecraft:behavior.random_look_around": {"priority": 8},
    }
    sizes = [50, 60, 70, 80, 90, 100, 110, 120, 130, 140, 150]
    groups = {"rdp:under": {"minecraft:physics": {"has_collision": False, "has_gravity": False}, "minecraft:movement": {"value": 0.0}}, "rdp:above": mind}
    events = {
        "minecraft:entity_spawned": {"add": {"component_groups": ["rdp:above"]}},
        "rdp:burrow": {"remove": {"component_groups": ["rdp:above"]}, "add": {"component_groups": ["rdp:under"]}},
        "rdp:surface": {"remove": {"component_groups": ["rdp:under"]}, "add": {"component_groups": ["rdp:above"]}},
    }
    for s in sizes:
        groups[f"rdp:scale_{s}"] = {"minecraft:scale": {"value": s / 100}}
        events[f"rdp:size_{s}"] = {"remove": {"component_groups": [f"rdp:scale_{o}" for o in sizes if o != s]}, "add": {"component_groups": [f"rdp:scale_{s}"]}}
    entity("adult_worm", {
        "minecraft:type_family": {"family": families},
        "minecraft:collision_box": {"width": 1.6, "height": 1.4},
        "minecraft:health": {"value": 120, "max": 120},
        "minecraft:attack": {"damage": 7},
        "minecraft:movement.basic": {"max_turn": 14},
        "minecraft:jump.static": {},
        "minecraft:navigation.walk": {"can_path_over_water": True, "avoid_damage_blocks": True},
        "minecraft:breathable": {"breathes_water": True, "breathes_air": True, "breathes_solids": True},
        "minecraft:knockback_resistance": {"value": 0.8},
        "minecraft:persistent": {},
        "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": True},
        "minecraft:follow_range": {"value": 32, "max": 48},
        "minecraft:damage_sensor": {"triggers": [
            {"cause": "suffocation", "deals_damage": "no"}, {"cause": "fall", "deals_damage": "no"},
            {"cause": "fire", "damage_multiplier": 2.0}, {"cause": "fire_tick", "damage_multiplier": 2.0}, {"cause": "lava", "damage_multiplier": 2.0}]},
        "minecraft:experience_reward": {"on_death": "query.last_hit_by_player ? 25 + Math.random_integer(0, 15) : 0"},
        "minecraft:loot": {"table": "loot_tables/entities/rdp/adult_worm.json"},
        "minecraft:rideable": {"seat_count": 1, "family_types": ["player", "mob"], "interact_text": "", "pull_in_entities": False, "seats": {"position": [0, 0.3, 1.0], "lock_rider_rotation": 30}},
        "minecraft:conditional_bandwidth_optimization": {},
    }, groups=groups, events=events, properties={"state": {"type": "enum", "values": ["idle", "burrow", "dive", "ambush", "bite", "swallow"], "default": "idle", "client_sync": True}, "fed": flag}, spawnable=True)

    items_ = lambda *l: {"pools": [{"rolls": 1, "entries": [{"type": "item", "name": n, "weight": 1, "functions": [{"function": "set_count", "count": {"min": a, "max": b}}]}]} for n, a, b in l]}
    save(f"{BP}/loot_tables/entities/rdp/larva.json", items_(("minecraft:slime_ball", 0, 1)))
    save(f"{BP}/loot_tables/entities/rdp/adult_worm.json", items_(("rdp:worm_gland", 1, 1), ("rdp:worm_teeth", 2, 5)))
    dark = {"minecraft:brightness_filter": {"min": 0, "max": 6, "adjust_for_weather": False}, "minecraft:difficulty_filter": {"min": "easy", "max": "hard"}, "minecraft:herd": {"min_size": 1, "max_size": 3}, "minecraft:density_limit": {"surface": 3, "underground": 3}}
    save(f"{BP}/spawn_rules/larva.json", {"format_version": "1.8.0", "minecraft:spawn_rules": {
        "description": {"identifier": "rdp:larva", "population_control": "monster"},
        "conditions": [
            {"minecraft:spawns_on_surface": {}, **dark, "minecraft:weight": {"default": 14}, "minecraft:biome_filter": {"any_of": [test("has_biome_tag", "swamp"), test("has_biome_tag", "mangrove_swamp")]}},
            {"minecraft:spawns_underground": {}, **dark, "minecraft:weight": {"default": 5}, "minecraft:height_filter": {"min": -60, "max": 45}, "minecraft:biome_filter": test("has_biome_tag", "monster")},
        ]}})


# ------------------------------------------------------------------ language
def language():
    t = {"pack.name": "Realistic Disasters and Parasite", "pack.description": "12 natural disasters in your inventory and a parasite that eats you from the inside."}
    t["rdp:itemGroup.name.disasters"] = "Natural Disasters"
    t["rdp:itemGroup.name.parasite"] = "Hollow Worm"
    for d in DISASTERS:
        t[f"item.rdp:{d}_item"] = NAMES[d]
        t[f"rdp.{d}.name"] = NAMES[d]
        t[f"rdp.{d}.loud"] = NAMES[d].upper()
        for i, s in enumerate(SCALES[d], 1):
            t[f"rdp.{d}.scale.{i}"] = s
        for k, v in PHASES[d].items():
            t[f"rdp.{d}.{k}"] = v
    for k, v in ITEM_NAMES.items():
        t[f"item.rdp:{k}"] = v
    for k, v in BLOCK_NAMES.items():
        t[f"tile.rdp:{k}.name"] = v
    for k, v in ENTITY_NAMES.items():
        t[f"entity.rdp:{k}.name"] = v
        t[f"item.spawn_egg.entity.rdp:{k}.name"] = f"Spawn {v}"
    t["entity.rdp:debris.name"] = "Flying Debris"
    t["entity.rdp:lava_bomb.name"] = "Lava Bomb"
    t["entity.rdp:hailstone.name"] = "Hailstone"
    for k, v in dict(n="north", ne="north-east", e="east", se="south-east", s="south", sw="south-west", w="west", nw="north-west").items():
        t[f"rdp.dir.{k}"] = v
    t.update(dict(line.split("=", 1) for line in open(f"{HERE}/texts.lang", encoding="utf-8").read().splitlines() if "=" in line and not line.startswith("#")))
    body = "\n".join(f"{k}={v}" for k, v in t.items()) + "\n"
    save(f"{RP}/texts/en_US.lang", body)
    save(f"{BP}/texts/en_US.lang", "\n".join(f"{k}={t[k]}" for k in ("pack.name", "pack.description")) + "\n")
    for p in (BP, RP):
        save(f"{p}/texts/languages.json", ["en_US"])
    return t


if __name__ == "__main__":
    manifests(); items(); catalog(); recipes(); blocks(); entities()
    print(len(language()), "texts;", len(ITEMS), "items;", len(BLOCK_NAMES), "blocks;", len(os.listdir(f"{BP}/entities")), "entities;", len(os.listdir(f"{BP}/recipes")), "recipes")
