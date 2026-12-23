"""Balance numbers for every weapon. 20 damage = a full player health bar; 20 ticks = 1 second."""

NS = "guns"
VERSION = [1, 1, 0]
UUIDS = {
    "bp": "9d0c2e4a-6a0b-4d51-8f2f-2f3a1f0c7b11", "bp_mod": "3b6f1c90-7f0e-4a35-9d0c-5b8f7a2e6d42",
    "bp_script": "c41c8c1b-0f56-4c1e-a7c9-0f1c7d9f3e83", "rp": "5e8a7d36-2f4b-4b1d-b6a3-8c7e0d1a9f24",
    "rp_mod": "e27b0a5f-91d3-4f0a-8a4e-6d2c3b7f1095",
}

I, N, G, C = "minecraft:iron_ingot", "minecraft:iron_nugget", "minecraft:gunpowder", "minecraft:copper_ingot"
B, P, RS = "minecraft:iron_block", "tag:minecraft:planks", "minecraft:redstone"
K, D, GL = "minecraft:black_dye", "minecraft:diamond", "minecraft:spyglass"


def gun(**k):
    base = dict(auto=False, pellets=1, head=2.0, pierce=0, knock=0.0, kick_time=0.18, toe_in=3.0,
                hip=(3.5, -3.7, 6.6), ads_fwd=5.0, volume=1.0, slide_cm=4.0)
    base["class"] = "rifle"
    base.update(k)
    return base


GUNS = {
    "glock17": gun(**{"class": "pistol"}, breach=3, interval=3, mag=17, damage=5, range=60, falloff=(18, 45, 0.6), spread=1.6,
                   ads_spread=0.35, shake=0.10, reload=36, zoom=60, ammo="ammo_9mm", sound="shot.glock17", loud=64.0,
                   hip=(2.9, -3.0, 8.6), ads_fwd=8.8, kick_back=0.9, kick_rot=9, slide_cm=4.2, toe_in=4.0,
                   recipe=(["III", " KI", "  R"], {"I": I, "K": K, "R": RS})),
    "deagle": gun(**{"class": "pistol"}, breach=10, interval=7, mag=7, damage=13, range=70, falloff=(22, 55, 0.6), spread=1.8,
                  ads_spread=0.4, shake=0.28, reload=42, zoom=58, ammo="ammo_50ae", sound="shot.deagle", loud=80.0,
                  hip=(2.9, -3.0, 8.6), ads_fwd=8.8, kick_back=1.7, kick_rot=17, slide_cm=5.0, kick_time=0.3,
                  toe_in=4.0, knock=0.25, recipe=(["BII", " KI", "  R"], {"B": B, "I": I, "K": K, "R": RS})),
    "mp5": gun(breach=3, auto=True, interval=2, mag=30, damage=4.5, range=60, falloff=(18, 45, 0.55), spread=2.4, ads_spread=0.7,
               shake=0.07, reload=48, zoom=55, ammo="ammo_9mm", sound="shot.mp5", loud=64.0, kick_back=0.45,
               kick_rot=1.6, slide_cm=0, recipe=(["III", "KIR", "I  "], {"I": I, "K": K, "R": RS})),
    "ak47": gun(breach=8, auto=True, interval=2, mag=30, damage=8, range=100, falloff=(35, 90, 0.65), spread=3.0, ads_spread=0.85,
                shake=0.14, reload=52, zoom=50, ammo="ammo_762", sound="shot.ak47", loud=96.0, kick_back=0.8,
                kick_rot=2.8, slide_cm=5.5, recipe=(["IIB", "PIP", "RI "], {"I": I, "B": B, "P": P, "R": RS})),
    "m4a1": gun(breach=7, auto=True, interval=2, mag=30, damage=7, range=110, falloff=(40, 100, 0.7), spread=2.5, ads_spread=0.5,
                shake=0.09, reload=46, zoom=45, ammo="ammo_556", sound="shot.m4a1", loud=96.0, kick_back=0.55,
                kick_rot=1.9, slide_cm=5, recipe=(["IIB", "KIR", "I K"], {"I": I, "B": B, "K": K, "R": RS})),
    "r870": gun(breach=6, interval=16, mag=8, damage=4, pellets=9, head=1.5, range=40, falloff=(8, 28, 0.25), spread=5.0,
                ads_spread=3.4, shake=0.45, reload=10, zoom=58, ammo="ammo_12g", sound="shot.r870", loud=96.0,
                kick_back=2.4, kick_rot=11, kick_time=0.34, knock=0.35,
                recipe=(["III", "PPR", "  P"], {"I": I, "P": P, "R": RS})),
    "awm": gun(breach=60, interval=30, mag=5, damage=30, head=2.5, range=160, falloff=(120, 160, 0.9), spread=6.0, ads_spread=0.02,
               shake=0.55, reload=66, zoom=14, ammo="ammo_338", sound="shot.awm", loud=128.0, kick_back=2.6,
               kick_rot=9, kick_time=0.4, slide_cm=8, pierce=2, knock=0.5, scoped=True,
               recipe=([" S ", "BIB", "KRI"], {"S": GL, "B": B, "I": I, "K": K, "R": RS})),
    "m249": gun(breach=8, auto=True, interval=2, mag=100, damage=7, range=110, falloff=(40, 100, 0.7), spread=4.2, ads_spread=1.3,
                shake=0.16, reload=96, zoom=52, ammo="ammo_556", sound="shot.m249", loud=112.0, kick_back=0.7,
                kick_rot=2.2, slide_cm=6, hip=(3.6, -4.1, 6.8),
                recipe=(["BIB", "KBR", "I I"], {"B": B, "I": I, "K": K, "R": RS})),
    "rpg7": gun(**{"class": "launcher"}, breach=0, blast=4.5, interval=20, mag=1, damage=40, head=1.0, range=160,
                falloff=(200, 300, 1), spread=1.2, ads_spread=0.15, shake=0.8, reload=64, zoom=50, ammo="ammo_rpg",
                sound="shot.rpg7", loud=112.0, kick_back=1.6, kick_rot=6, kick_time=0.45, slide_cm=0,
                hip=(3.4, -4.6, 7.4), ads_fwd=6.0,
                recipe=(["IIB", "PRI", " P "], {"I": I, "B": B, "P": P, "R": RS})),
}

AMMO = {
    "ammo_9mm": {"yield": 24, "recipe": ([" N ", "CGC"], {"N": N, "C": C, "G": G})},
    "ammo_50ae": {"yield": 12, "recipe": ([" I ", "CGC"], {"I": I, "C": C, "G": G})},
    "ammo_556": {"yield": 24, "recipe": (["N", "G", "C"], {"N": N, "G": G, "C": C})},
    "ammo_762": {"yield": 20, "recipe": (["I", "G", "C"], {"I": I, "G": G, "C": C})},
    "ammo_338": {"yield": 8, "recipe": (["I", "G", "G"], {"I": I, "G": G})},
    "ammo_12g": {"yield": 12, "recipe": (["NNN", "PGP"], {"N": N, "P": "minecraft:paper", "G": G})},
    "ammo_rpg": {"yield": 2, "recipe": ([" I ", "ITI", " G "], {"I": I, "T": "minecraft:tnt", "G": G})},
}
