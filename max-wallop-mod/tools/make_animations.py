"""All motion in the add-on: Max's own moves and the matching moves for the player."""
import json
import math
import random
from pathlib import Path

from anim import Clip, Rig, export, export_player

RP = Path(__file__).resolve().parent.parent / "resource_pack"


def box(origin, size):
    return [[origin[i] + size[i] * (c >> i & 1) for i in range(3)] for c in range(8)]


def max_model():
    """Pivots and foot/fist outlines straight from the finished model."""
    geo = json.loads((RP / "models/entity/wallop_max.geo.json").read_text())["minecraft:geometry"][0]
    pivots = {b["name"]: b.get("pivot", [0, 0, 0]) for b in geo["bones"]}
    touch = {b["name"]: [p for c in b["cubes"] if "rotation" not in c for p in box(c["origin"], c["size"])]
             for b in geo["bones"] if b["name"] in ("rightFoot", "leftFoot", "rightHand")}
    return pivots, touch


MAX = Rig({"root": None, "hips": "root", "spine": "hips", "chest": "spine", "neck": "chest", "head": "neck",
           "scarfA1": "chest", "scarfA2": "scarfA1", "scarfB1": "chest", "scarfB2": "scarfB1",
           "rightArm": "chest", "rightForearm": "rightArm", "rightHand": "rightForearm",
           "leftArm": "chest", "leftForearm": "leftArm", "leftHand": "leftForearm",
           "rightLeg": "hips", "rightShin": "rightLeg", "rightFoot": "rightShin",
           "leftLeg": "hips", "leftShin": "leftLeg", "leftFoot": "leftShin"}, *max_model())
PLAYER = Rig({"root": None, "waist": "root", "body": "waist", "head": "body", "rightArm": "body",
              "leftArm": "body", "rightLeg": "root", "leftLeg": "root"},
             {"root": (0, 0, 0), "waist": (0, 12, 0), "body": (0, 24, 0), "head": (0, 24, 0),
              "rightArm": (-5, 22, 0), "leftArm": (5, 22, 0), "rightLeg": (-1.9, 12, 0), "leftLeg": (1.9, 12, 0)},
             {"rightLeg": box((-3.9, 0, -2), (4, 12, 4)), "leftLeg": box((-0.1, 0, -2), (4, 12, 4)),
              "rightArm": box((-8, 12, -2), (4, 12, 4))})

# Moments (in seconds) that the scripts rely on: keep them the same as the ticks in moves.js and max.js (20 ticks = 1 second).
TIMING = {
    "punch": {"length": 0.60, "hit": 0.24},
    "uppercut": {"length": 1.00, "hit": 0.30},
    "storm": {"length": 2.60, "first": 0.05, "step": 0.10, "count": 18, "final": 2.10},
    "rush": {"length": 1.00, "go": 0.20, "stop": 0.60},
    "slam": {"length": 1.90, "hit": 0.95},
    "all_effort": {"length": 3.20, "hit": 1.60},
    "cheer": {"length": 2.20},
}


def r(x=0, y=0, z=0, p=None):
    v = {"r": (x, y, z)}
    if p:
        v["p"] = p
    return v


def aim(x, y, z, roll=None):
    return {"aim": (x, y, z) if roll is None else (x, y, z, roll)}


def cam(shoulder, fist, roll=0):
    return {"cam": (shoulder, fist, roll)}


ZERO_MAX = {b: r() for b in MAX.parent}
STAND = {**ZERO_MAX, "rightArm": r(-4, 0, 7), "leftArm": r(-4, 0, -7), "rightForearm": r(-16), "leftForearm": r(-16),
         "scarfA1": r(8), "scarfA2": r(4), "scarfB1": r(9), "scarfB2": r(4)}


def scarf(a, b, side=0):
    return {"scarfA1": r(a, 0, side), "scarfA2": r(b, 0, side * 0.6),
            "scarfB1": r(a * 0.9 + 4, 0, side * 1.2), "scarfB2": r(b * 0.85, 0, side)}


# ------------------------------------------------------------------ Max: fighting moves
def max_punch(right=True):
    """Straight punch. The game lands the hit 40% into the attack, on the impact frame."""
    s = 1 if right else -1
    lead, rear = ("left", "right") if right else ("right", "left")
    c = Clip(MAX, 0.60, 30)
    c.key(0.00, {"hips": r(0, 6 * s, 0, (0, -0.8, 0)), "spine": r(4), "chest": r(6, 14 * s), "head": r(-6, -18 * s),
                 f"{rear}Arm": r(-30, 0, 10 * s), f"{rear}Forearm": r(-112),
                 f"{lead}Arm": r(-50, 0, -8 * s), f"{lead}Forearm": r(-88),
                 f"{lead}Leg": r(-18, 0, -5 * s), f"{lead}Shin": r(16), f"{rear}Leg": r(14, 0, 6 * s),
                 f"{rear}Shin": r(14), **scarf(10, 6)})
    c.key(0.13, {"hips": r(0, 16 * s, 0, (0, -1.7, 1.0)), "spine": r(2), "chest": r(4, 34 * s), "head": r(-4, -46 * s),
                 f"{rear}Arm": aim(0.42 * s, -0.70, 0.62), f"{rear}Forearm": r(-122),
                 f"{lead}Arm": aim(-0.12 * s, -0.25, -1), f"{lead}Forearm": r(-52),
                 f"{lead}Leg": r(-30, 0, -5 * s), f"{lead}Shin": r(34), f"{rear}Leg": r(22, 0, 6 * s),
                 f"{rear}Shin": r(26), **scarf(6, 2, 8 * s)}, "out")
    c.key(0.24, {"hips": r(0, -20 * s, 0, (0, -1.9, -3.0)), "spine": r(8), "chest": r(10, -36 * s),
                 "head": r(-14, 54 * s),
                 f"{rear}Arm": aim(-0.03 * s, 0.04, -1), f"{rear}Forearm": r(0),
                 f"{lead}Arm": aim(-0.45 * s, -0.60, 0.55), f"{lead}Forearm": r(-112),
                 f"{lead}Leg": r(-44, 0, -4 * s), f"{lead}Shin": r(42), f"{rear}Leg": r(40, 0, 5 * s),
                 f"{rear}Shin": r(10), **scarf(44, 18, -10 * s)}, "in")
    c.key(0.33, {"hips": r(0, -22 * s, 0, (0, -2.0, -3.4)), "chest": r(11, -39 * s), "head": r(-15, 58 * s),
                 f"{rear}Arm": aim(-0.03 * s, 0.07, -1), f"{rear}Forearm": r(0), **scarf(58, 34, -4 * s)}, "out")
    c.key(0.60, {k: STAND[k] for k in STAND if not k.endswith("Hand") and k not in ("root", "neck")}, "io")
    return c.ground()


def max_uppercut():
    c = Clip(MAX, 1.0, 30).key(0, STAND)
    c.key(0.16, {"hips": r(0, 18, 0, (0, -3.6, 0.6)), "spine": r(16), "chest": r(18, 26), "head": r(-26, -38),
                 "rightArm": aim(0.35, -0.88, 0.35), "rightForearm": r(-82), "leftArm": aim(-0.15, -0.35, -1),
                 "leftForearm": r(-70), "leftLeg": r(-46, 0, -6), "leftShin": r(62), "rightLeg": r(-18, 0, 8),
                 "rightShin": r(58), "root": r(), **scarf(4, 0)}, "out")
    c.key(0.30, {"root": r(0, 0, 0, (0, 4.5, -1.5)), "hips": r(0, -30, 0, (0, 0.4, 0)), "spine": r(-8),
                 "chest": r(-14, -34), "head": r(-22, 52), "rightArm": aim(-0.10, 1, -0.30), "rightForearm": r(-14),
                 "leftArm": aim(-0.45, -0.85, 0.30), "leftForearm": r(-64), "leftLeg": r(-8, 0, -4),
                 "leftShin": r(20), "rightLeg": r(22, 0, 4), "rightShin": r(34), **scarf(-6, -20)}, "in")
    c.key(0.52, {"root": r(0, 0, 0, (0, 5.0, -1.8)), "chest": r(-16, -36), "rightArm": aim(-0.10, 1, -0.22),
                 "rightForearm": r(-8), **scarf(26, 20)}, "out")
    c.key(0.74, {"root": r(0, 0, 0, (0, 0, -1.0)), "hips": r(0, -8, 0, (0, -1.6, 0)), "leftShin": r(30),
                 "leftLeg": r(-22, 0, -4), "rightLeg": r(6, 0, 4), "rightShin": r(26)}, "in")
    return c.key(1.0, STAND, "io").ground(0, 0.17).ground(0.74)


def storm_arms(c, reach_r, reach_l, guard_r, guard_l, extra=None, seed=4):
    """Eighteen alternating punches, ten per second."""
    rnd = random.Random(seed)
    for i in range(18):
        t = 0.05 + 0.10 * i
        jitter = (rnd.uniform(-0.20, 0.20), rnd.uniform(-0.16, 0.24))
        right = i % 2 == 0
        c.key(t, {**(reach_r(jitter) if right else reach_l(jitter)), **(guard_l() if right else guard_r()),
                  **(extra(right, i) if extra else {})}, "io")


def max_storm():
    c = Clip(MAX, 2.6, 30)
    base = {"root": r(), "leftLeg": r(-34, 0, -8), "leftShin": r(36), "rightLeg": r(26, 0, 8), "rightShin": r(20)}
    c.key(0.0, {**STAND, **base})

    def reach(side):
        s = 1 if side == "right" else -1
        return lambda j: {f"{side}Arm": aim(j[0] - 0.05 * s, j[1] + 0.03, -1), f"{side}Forearm": r(-3)}

    def guard(side):
        s = 1 if side == "right" else -1
        return lambda: {f"{side}Arm": aim(0.42 * s, -0.72, 0.42), f"{side}Forearm": r(-118)}

    def extra(right, i):
        s = 1 if right else -1
        return {"hips": r(0, -9 * s, 0, (0.3 * s, -2.0 - 0.35 * (i % 2), -1.4)), "spine": r(8),
                "chest": r(9, -21 * s, 2 * s), "head": r(-14, 30 * s), **scarf(38 + 9 * math.sin(i * 1.9), 22, 7 * s)}
    storm_arms(c, reach("right"), reach("left"), guard("right"), guard("left"), extra)
    c.key(1.98, {"hips": r(0, 26, 0, (0, -3.0, 1.2)), "spine": r(6), "chest": r(8, 40), "head": r(-10, -60),
                 "rightArm": aim(0.52, -0.52, 0.72), "rightForearm": r(-112), "leftArm": aim(-0.10, -0.10, -1),
                 "leftForearm": r(-28), **scarf(8, 2, 10), **base}, "out")
    c.key(2.10, {"hips": r(0, -30, 0, (0, -2.8, -5.0)), "spine": r(10), "chest": r(12, -36), "head": r(-18, 62),
                 "rightArm": aim(-0.03, 0.05, -1), "rightForearm": r(0), "leftArm": aim(-0.5, -0.5, 0.65),
                 "leftForearm": r(-105), "leftLeg": r(-56, 0, -5), "leftShin": r(50), "rightLeg": r(48, 0, 6),
                 "rightShin": r(8), **scarf(66, 30, -8)}, "in")
    c.key(2.28, {"hips": r(0, -32, 0, (0, -2.9, -5.4)), "chest": r(12, -39), "rightArm": aim(-0.03, 0.08, -1),
                 "rightForearm": r(0), **scarf(50, 44, 4)}, "out")
    return c.key(2.6, STAND, "io").ground()


def max_rush():
    c = Clip(MAX, 1.0, 30).key(0, STAND)
    c.key(0.16, {"root": r(), "hips": r(0, 20, 0, (0, -3.4, 1.5)), "spine": r(14), "chest": r(16, 30),
                 "head": r(-26, -44), "rightArm": aim(0.45, -0.60, 0.66), "rightForearm": r(-105),
                 "leftArm": aim(-0.2, -0.3, -1), "leftForearm": r(-50), "leftLeg": r(-52, 0, -5), "leftShin": r(66),
                 "rightLeg": r(20, 0, 5), "rightShin": r(44), **scarf(4, 0)}, "out")
    fly = {"root": r(34, 0, 0, (0, 2.6, -2.0)), "hips": r(8, -16, 0, (0, 0, 0)), "spine": r(8), "chest": r(6, -24),
           "head": r(-52, 36), "rightArm": aim(0, 0.02, -1), "rightForearm": r(0),
           "leftArm": aim(-0.42, -0.10, 0.92), "leftForearm": r(-14), "leftLeg": r(26, 0, -4), "leftShin": r(26),
           "rightLeg": r(44, 0, 4), "rightShin": r(14), **scarf(96, 14)}
    c.key(0.28, fly, "in")
    c.key(0.58, {**fly, **scarf(84, 26, 6)}, "lin")
    c.key(0.74, {"root": r(6, 0, 0, (0, 0, -1)), "hips": r(0, -10, 0, (0, -3.0, -1)), "chest": r(16, -18),
                 "spine": r(8), "head": r(-26, 26), "leftLeg": r(-44, 0, -4), "leftShin": r(56),
                 "rightLeg": r(30, 0, 4), "rightShin": r(30), "rightArm": aim(0.1, -0.35, -1),
                 "rightForearm": r(-20), **scarf(40, 30)}, "out")
    return c.key(1.0, STAND, "io").ground(0, 0.17).ground(0.74)


def max_slam():
    c = Clip(MAX, 1.9, 30).key(0, STAND)
    c.key(0.26, {"root": r(), "hips": r(0, 0, 0, (0, -4.4, 0)), "spine": r(20), "chest": r(22), "head": r(-34),
                 "rightArm": aim(0.35, -0.70, 0.75), "leftArm": aim(-0.35, -0.70, 0.75), "rightForearm": r(-34),
                 "leftForearm": r(-34), "leftLeg": r(-62, 0, -8), "leftShin": r(92), "rightLeg": r(-62, 0, 8),
                 "rightShin": r(92), "leftFoot": r(-28), "rightFoot": r(-28), **scarf(2, 0)}, "io")
    air = {"root": r(0, 0, 0, (0, 25, 0)), "hips": r(-6), "spine": r(-10), "chest": r(-18, 12), "head": r(26, -10),
           "rightArm": aim(0.22, 1, 0.34), "rightForearm": r(-42), "leftArm": aim(-0.55, 0.25, -0.85),
           "leftForearm": r(-26), "leftLeg": r(-58, 0, -6), "leftShin": r(76), "rightLeg": r(4, 0, 6),
           "rightShin": r(52), "leftFoot": r(18), "rightFoot": r(24), **scarf(-4, -14)}
    c.key(0.56, air, "out")
    c.key(0.76, {**air, "root": r(0, 0, 0, (0, 26, 0)), **scarf(30, 10)}, "io")
    c.key(0.95, {"root": r(0, 0, 0, (0, 0, 0)), "hips": r(18, -14, 0, (0, -6.6, -1.0)), "spine": r(24),
                 "chest": r(28, -18), "head": r(-46, 24), "rightArm": aim(0.02, -1, -0.34), "rightForearm": r(0),
                 "leftArm": aim(-0.80, 0.10, 0.62), "leftForearm": r(-20), "leftLeg": r(-104, 0, -10),
                 "leftShin": r(88), "leftFoot": r(-4), "rightLeg": r(-4, 0, 10), "rightShin": r(98),
                 "rightFoot": r(36), **scarf(-34, -40)}, "in")
    c.key(1.10, {**scarf(34, 26)}, "out")
    c.key(1.42, {"root": r(), "hips": r(18, -14, 0, (0, -6.4, -1.0)), "chest": r(26, -18), "spine": r(24),
                 "head": r(-46, 24), "rightArm": aim(0.02, -1, -0.34), "rightForearm": r(0),
                 "leftArm": aim(-0.72, -0.05, 0.66), "leftForearm": r(-24), "leftLeg": r(-102, 0, -10),
                 "leftShin": r(88), "leftFoot": r(-4), "rightLeg": r(-4, 0, 10), "rightShin": r(98),
                 "rightFoot": r(36), **scarf(20, 12)}, "lin")
    return c.key(1.9, STAND, "io").ground(0, 0.27).ground(0.95)


def max_all_effort():
    """The big one: 1.5 seconds of winding up, then everything he has in one punch."""
    c = Clip(MAX, 3.2, 30).key(0, STAND)
    c.key(0.34, {"root": r(), "hips": r(0, 30, 0, (0, -2.8, 0.8)), "spine": r(2, 6), "chest": r(4, 22),
                 "head": r(-4, -58), "rightArm": aim(0.58, -0.62, 0.55), "rightForearm": r(-104),
                 "leftArm": aim(-0.10, -0.05, -1), "leftForearm": r(-10), "leftLeg": r(-46, -18, -8),
                 "leftShin": r(46), "rightLeg": r(24, 16, 12), "rightShin": r(34), **scarf(12, 6, 6)}, "out")
    c.key(1.46, {"hips": r(0, 38, 0, (0, -4.0, 2.0)), "spine": r(-2, 10), "chest": r(0, 34), "head": r(0, -80),
                 "rightArm": aim(0.62, -0.38, 0.86), "rightForearm": r(-116), "leftArm": aim(-0.06, 0.04, -1),
                 "leftForearm": r(-4), "leftLeg": r(-54, -26, -8), "leftShin": r(60), "rightLeg": r(14, 20, 14),
                 "rightShin": r(54), **scarf(46, 34, 10)}, "io")
    c.key(1.60, {"hips": r(0, -38, 0, (0, -3.8, -6.8)), "spine": r(12, -6), "chest": r(14, -34), "head": r(-22, 76),
                 "rightArm": aim(-0.02, 0.03, -1), "rightForearm": r(0), "leftArm": aim(-0.52, -0.36, 0.86),
                 "leftForearm": r(-78), "leftLeg": r(-70, 24, -4), "leftShin": r(66), "rightLeg": r(56, -10, 8),
                 "rightShin": r(8), "rightFoot": r(24), **scarf(98, 24, -6)}, "in")
    c.key(1.72, {"hips": r(0, -41, 0, (0, -4.0, -7.4)), "chest": r(15, -38), "head": r(-23, 82),
                 "rightArm": aim(-0.02, 0.10, -1), "rightForearm": r(-2), **scarf(112, 12, 4)}, "out")
    c.key(2.45, {"hips": r(0, -39, 0, (0, -3.8, -7.0)), "spine": r(12, -6), "chest": r(14, -36), "head": r(-22, 78),
                 "rightArm": aim(-0.02, 0.04, -1), "rightForearm": r(0), "leftArm": aim(-0.52, -0.42, 0.80),
                 "leftForearm": r(-74), "leftLeg": r(-70, 24, -4), "leftShin": r(66), "rightLeg": r(56, -10, 8),
                 "rightShin": r(8), "rightFoot": r(24), **scarf(40, 30, 3)}, "io")
    c.tremble("chest", 0.5, 1.47, 1.5).tremble("rightArm", 0.4, 1.47, 2.4, 27).tremble("rightHand", 0.4, 1.47, 2.5, 33)
    c.tremble("rightArm", 1.62, 2.05, 1.6, 23)
    return c.key(3.2, STAND, "io").ground()


def max_cheer():
    """Friendly nod and thumbs-up style fist raise."""
    c = Clip(MAX, 2.2, 24).key(0, STAND)
    up = {"chest": r(-4, -8), "spine": r(-2), "head": r(2, 10, -4), "rightArm": aim(0.34, 0.10, -1),
          "rightForearm": r(-96, 0, -10), "leftArm": aim(-0.42, -0.86, 0.20), "leftForearm": r(-74, 0, 34),
          "hips": r(0, -4, 0, (0, -0.4, 0)), "leftLeg": r(-8, 0, -5), "leftShin": r(10), "rightLeg": r(6, 0, 5),
          "rightShin": r(6)}
    c.key(0.34, up, "back")
    for i, t in enumerate((0.62, 0.86, 1.10, 1.34)):
        c.key(t, {"rightForearm": r(-96 - (14 if i % 2 == 0 else 0), 0, -10), "head": r(8 if i % 2 == 0 else 0, 10, -4)})
    c.key(1.7, {k: v for k, v in up.items() if k not in ("rightForearm", "head")})
    return c.key(2.2, STAND, "io").ground()


# ------------------------------------------------------------------ player: third person
P_STAND = {"root": r(), "waist": r(), "body": r(), "head": r(), "rightArm": r(-9, 0, 4), "leftArm": r(0, 0, -4),
           "rightLeg": r(), "leftLeg": r()}
UPPER = ("waist", "body", "head", "rightArm", "leftArm")


def twist(lean, turn, hips=0, tilt=0):
    """Twist the upper body while the head keeps facing forward."""
    return {"waist": r(lean, hips), "body": r(0, turn, tilt), "head": r(-lean * 0.9, -(turn + hips))}


def p_ko(right=True):
    s = 1 if right else -1
    rear, lead = ("right", "left") if right else ("left", "right")
    c = Clip(PLAYER, 0.44, 24)
    c.key(0.00, {**twist(8, -30 * s), f"{rear}Arm": aim(-0.05 * s, 0.05, -1),
                 f"{lead}Arm": aim(-0.62 * s, -0.55, 0.62)})
    c.key(0.10, {**twist(11, -38 * s), f"{rear}Arm": aim(-0.05 * s, 0.09, -1),
                 f"{lead}Arm": aim(-0.62 * s, -0.42, 0.78)}, "out")
    return c.key(0.44, {k: P_STAND[k] for k in UPPER}, "io")


def p_uppercut():
    c = Clip(PLAYER, 0.70, 24)
    c.key(0.00, {"root": r(0, 0, 0, (0, 0, 0)), **twist(10, 6), "rightArm": aim(0.1, -0.45, -1),
                 "leftArm": aim(-0.5, -0.8, 0.2), "rightLeg": r(12), "leftLeg": r(-20)})
    c.key(0.09, {"root": r(0, 0, 0, (0, 3.0, 0)), **twist(-14, -30), "rightArm": aim(-0.08, 1, -0.24),
                 "leftArm": aim(-0.62, -0.72, 0.42), "rightLeg": r(26), "leftLeg": r(-34)}, "out")
    c.key(0.34, {"root": r(0, 0, 0, (0, 2.0, 0)), **twist(-16, -33), "rightArm": aim(-0.08, 1, -0.14),
                 "leftArm": aim(-0.62, -0.72, 0.42), "rightLeg": r(22), "leftLeg": r(-26)}, "io")
    return c.key(0.70, P_STAND, "io").ground(0, 0.01).ground(0.6)


def p_storm():
    c = Clip(PLAYER, 2.6, 20)
    c.key(0.0, {k: P_STAND[k] for k in UPPER})
    storm_arms(c, lambda j: {"rightArm": aim(j[0] - 0.05, j[1] + 0.04, -1)},
               lambda j: {"leftArm": aim(j[0] + 0.05, j[1] + 0.04, -1)},
               lambda: {"rightArm": aim(0.50, -0.52, 0.55)}, lambda: {"leftArm": aim(-0.50, -0.52, 0.55)},
               lambda right, i: twist(12, -20 if right else 20, 0, 2 if right else -2))
    c.key(1.98, {**twist(4, 48), "rightArm": aim(0.55, -0.20, 0.85), "leftArm": aim(-0.1, 0, -1)}, "out")
    c.key(2.10, {**twist(16, -44), "rightArm": aim(-0.03, 0.06, -1),
                 "leftArm": aim(-0.62, -0.35, 0.80)}, "in")
    c.key(2.30, {**twist(17, -48), "rightArm": aim(-0.03, 0.10, -1),
                 "leftArm": aim(-0.62, -0.30, 0.85)}, "out")
    return c.key(2.6, {k: P_STAND[k] for k in UPPER}, "io")


def p_rush():
    c = Clip(PLAYER, 0.80, 24)
    c.key(0.00, P_STAND)
    fly = {"root": r(38, 0, 0, (0, 2.0, 0)), **twist(6, -26), "head": r(-41, 26), "rightArm": aim(0, 0.03, -1),
           "leftArm": aim(-0.40, -0.12, 0.92), "rightLeg": r(26), "leftLeg": r(8)}
    c.key(0.10, fly, "out")
    c.key(0.48, {**fly, "rightLeg": r(20), "leftLeg": r(14)}, "lin")
    return c.key(0.80, P_STAND, "io")


def p_meteor_fall():
    c = Clip(PLAYER, 0.40, 24)
    pose = {"root": r(10), **twist(-12, 16), "head": r(12, -16), "rightArm": aim(0.28, 1, 0.42),
            "leftArm": aim(-0.45, -0.30, -0.85), "rightLeg": r(16), "leftLeg": r(-62)}
    return c.key(0, P_STAND).key(0.20, pose, "out").key(0.40, {**pose, "leftLeg": r(-58)}, "lin")


def p_meteor_land():
    c = Clip(PLAYER, 0.95, 24)
    hit = {"root": r(0, 0, 0, (0, -4.2, 0)), **twist(52, -20), "rightArm": aim(0, -1, -0.32),
           "leftArm": aim(-0.86, 0.12, 0.50), "rightLeg": r(52), "leftLeg": r(-70)}
    c.key(0.0, hit)
    c.key(0.08, {**hit, "root": r(0, 0, 0, (0, -5.0, 0)), "waist": r(56)}, "out")
    c.key(0.50, hit, "io")
    return c.key(0.95, P_STAND, "io").ground()


def p_all_effort():
    c = Clip(PLAYER, 3.0, 20).key(0, P_STAND)
    c.key(0.34, {"root": r(0, 0, 0, (0, -1.0, 0)), **twist(2, 34, 14),
                 "rightArm": aim(0.60, -0.45, 0.66), "leftArm": aim(-0.08, 0.0, -1), "rightLeg": r(30, 0, 5),
                 "leftLeg": r(-34, 0, -4)}, "out")
    c.key(1.46, {"root": r(0, 0, 0, (0, -1.8, 1.0)), **twist(-4, 48, 20),
                 "rightArm": aim(0.62, -0.08, 0.92), "leftArm": aim(-0.05, 0.06, -1), "rightLeg": r(34, 0, 6),
                 "leftLeg": r(-40, 0, -4)}, "io")
    c.key(1.60, {"root": r(0, 0, 0, (0, -2.0, -5.0)), **twist(20, -46, -14),
                 "rightArm": aim(-0.02, 0.04, -1), "leftArm": aim(-0.62, -0.20, 0.86), "rightLeg": r(46, 0, 5),
                 "leftLeg": r(-48, 0, -3)}, "in")
    c.key(1.72, {"root": r(0, 0, 0, (0, -2.0, -5.5)), **twist(21, -50, -15),
                 "rightArm": aim(-0.02, 0.12, -1), "leftArm": aim(-0.62, -0.15, 0.90)}, "out")
    c.key(2.40, {"root": r(0, 0, 0, (0, -2.0, -5.0)), **twist(20, -46, -14),
                 "rightArm": aim(-0.02, 0.04, -1), "leftArm": aim(-0.62, -0.25, 0.82), "rightLeg": r(46, 0, 5),
                 "leftLeg": r(-48, 0, -3)}, "io")
    c.tremble("rightArm", 0.4, 1.47, 3.0, 9.0).tremble("body", 0.4, 1.47, 1.6, 7.5)
    return c.key(3.0, P_STAND, "io").ground()


# ------------------------------------------------------------------ player: first person
REST_R = cam((8.5, -12, 12), (8.5 + 3.77, -12 + 6.02, 12 + 7.04))        # the game's normal hand position
LOW_L = cam((-10, -27, 8), (-9, -18, 14))                                # out of sight, below the screen
GUARD_R, GUARD_L = cam((11, -13, 7), (7.5, -6.5, 15)), cam((-11, -13, 7), (-7.5, -6.5, 15))
HIT_R, HIT_L = cam((7.4, -9.4, 8.0), (1.5, -3.0, 16.8)), cam((-7.4, -9.4, 8.0), (-1.5, -3.0, 16.8))


def f_ko(right=True):
    c = Clip(PLAYER, 0.44, 24)
    if right:
        c.key(0, {"rightArm": HIT_R}).key(0.09, {"rightArm": cam((6.8, -8.9, 9.6), (0.9, -2.5, 18.4))}, "out")
        return c.key(0.44, {"rightArm": REST_R}, "io")
    c.key(0, {"rightArm": REST_R, "leftArm": HIT_L})
    c.key(0.09, {"leftArm": cam((-6.8, -8.9, 9.6), (-0.9, -2.5, 18.4)), "rightArm": cam((9.5, -13.5, 11), (12.5, -8, 17))}, "out")
    return c.key(0.44, {"rightArm": REST_R, "leftArm": LOW_L}, "io")


def f_uppercut():
    c = Clip(PLAYER, 0.70, 24)
    c.key(0, {"rightArm": cam((6, -16, 10), (3.0, -9, 17))})
    c.key(0.10, {"rightArm": cam((4.5, -9, 15), (1.0, 2.5, 18))}, "out")
    c.key(0.30, {"rightArm": cam((4.5, -8, 15), (0.8, 4.0, 17))}, "io")
    return c.key(0.70, {"rightArm": REST_R}, "io")


def f_storm():
    c = Clip(PLAYER, 2.6, 20).key(0.0, {"rightArm": REST_R, "leftArm": LOW_L})
    hit = lambda s: (lambda j: {("right" if s > 0 else "left") + "Arm": cam(
        (s * 7.4 + j[0] * 6, -9.4, 8.6), (s * 2.0 + j[0] * 12, -3.2 + j[1] * 12, 17.4))})
    storm_arms(c, hit(1), hit(-1), lambda: {"rightArm": GUARD_R}, lambda: {"leftArm": GUARD_L})
    c.key(1.98, {"rightArm": cam((13, -13, 3), (12.5, -6.5, 10)), "leftArm": GUARD_L}, "out")
    c.key(2.10, {"rightArm": cam((6.0, -8.4, 9.6), (0.2, -2.0, 18.6)), "leftArm": cam((-12, -16, 6), (-10, -9, 13))}, "in")
    c.key(2.30, {"rightArm": cam((6.0, -8.3, 10.4), (0.2, -1.8, 19.4))}, "out")
    return c.key(2.6, {"rightArm": REST_R, "leftArm": LOW_L}, "io")


def f_rush():
    c = Clip(PLAYER, 0.80, 24).key(0, {"rightArm": REST_R})
    c.key(0.09, {"rightArm": cam((6.4, -8.6, 9.4), (0.5, -2.2, 18.2))}, "out")
    c.key(0.48, {"rightArm": cam((6.4, -8.6, 9.8), (0.5, -2.0, 18.6))}, "lin")
    return c.key(0.80, {"rightArm": REST_R}, "io")


def f_meteor_fall():
    up = {"rightArm": cam((10, -3, 10), (8.0, 7.5, 15))}
    return Clip(PLAYER, 0.40, 24).key(0, {"rightArm": REST_R}).key(0.18, up, "out").key(0.40, up, "lin")


def f_meteor_land():
    c = Clip(PLAYER, 0.95, 24).key(0, {"rightArm": cam((10.5, -7.0, 6.0), (2.6, -11.5, 14.6))})
    c.key(0.45, {"rightArm": cam((10.5, -7.3, 6.0), (2.6, -11.8, 14.6))}, "lin")
    return c.key(0.95, {"rightArm": REST_R}, "io")


def f_all_effort():
    c = Clip(PLAYER, 3.0, 20).key(0, {"rightArm": REST_R, "leftArm": LOW_L})
    c.key(0.34, {"rightArm": cam((12, -13, 6), (11.5, -6.5, 13)), "leftArm": cam((-8, -10, 12), (-3.5, -4, 21))}, "out")
    c.key(1.46, {"rightArm": cam((14, -13, 3), (13.5, -6.0, 9.5)), "leftArm": cam((-8, -9.5, 13), (-3.0, -3, 22))}, "io")
    c.key(1.60, {"rightArm": cam((5.6, -8.0, 9.0), (-0.1, -1.7, 18.2)), "leftArm": cam((-13, -17, 5), (-11, -10, 12))}, "in")
    c.key(2.40, {"rightArm": cam((5.6, -8.0, 10.2), (-0.1, -1.5, 19.4)), "leftArm": cam((-13, -17, 5), (-11, -10, 12))}, "io")
    c.tremble("rightArm", 0.4, 1.47, 3.0, 9.0)
    return c.key(3.0, {"rightArm": REST_R, "leftArm": LOW_L}, "io")


# ------------------------------------------------------------------ looping motion (driven by Molang)
def max_loops():
    w = "q.modified_distance_moved * 38.17"
    g = "v.gait"
    breathe = "q.life_time * 105"
    idle = {
        "spine": {"rotation": [f"math.sin({breathe}) * 0.7", 0, 0]},
        "chest": {"rotation": [f"math.sin({breathe} - 25) * 1.1", "math.sin(q.life_time * 37) * 1.6", 0]},
        "rightArm": {"rotation": [f"-4 + math.sin({breathe} - 50) * 1.6", 0, f"7 + math.sin({breathe}) * 1.1"]},
        "leftArm": {"rotation": [f"-4 + math.sin({breathe} - 60) * 1.6", 0, f"-7 - math.sin({breathe}) * 1.1"]},
        "rightForearm": {"rotation": [f"-16 + math.sin({breathe} - 80) * 2", 0, 0]},
        "leftForearm": {"rotation": [f"-16 + math.sin({breathe} - 95) * 2", 0, 0]},
    }
    walk = {
        "hips": {"rotation": [0, f"math.cos({w}) * 6 * {g}", 0],
                 "position": [0, f"(math.abs(math.sin({w})) * 0.9 - 0.7) * {g}", 0]},
        "spine": {"rotation": [f"6 * {g}", 0, 0]},
        "chest": {"rotation": [f"3 * {g}", f"-math.cos({w}) * 12 * {g}", 0]},
        "head": {"rotation": [f"-8 * {g}", f"math.cos({w}) * 6 * {g}", 0]},
        "rightArm": {"rotation": [f"-math.cos({w}) * 38 * {g}", 0, 0]},
        "leftArm": {"rotation": [f"math.cos({w}) * 38 * {g}", 0, 0]},
        "rightForearm": {"rotation": [f"(-34 - math.max(0, math.cos({w})) * 26) * {g}", 0, 0]},
        "leftForearm": {"rotation": [f"(-34 - math.max(0, -math.cos({w})) * 26) * {g}", 0, 0]},
        "rightLeg": {"rotation": [f"math.cos({w}) * 40 * {g}", 0, 0]},
        "leftLeg": {"rotation": [f"-math.cos({w}) * 40 * {g}", 0, 0]},
        "rightShin": {"rotation": [f"(8 + math.max(0, math.sin({w})) * 58) * {g}", 0, 0]},
        "leftShin": {"rotation": [f"(8 + math.max(0, -math.sin({w})) * 58) * {g}", 0, 0]},
        "rightFoot": {"rotation": [f"math.sin({w}) * 14 * {g}", 0, 0]},
        "leftFoot": {"rotation": [f"-math.sin({w}) * 14 * {g}", 0, 0]},
    }
    look = {"neck": {"rotation": ["q.target_x_rotation * 0.3", "q.target_y_rotation * 0.3", 0]},
            "head": {"rotation": ["q.target_x_rotation * 0.7", "q.target_y_rotation * 0.7", 0]}}
    guard = {
        "chest": {"rotation": [5, 14, 0]}, "head": {"rotation": [-3, -14, 0]},
        "rightArm": {"rotation": [-26, 0, 4]}, "rightForearm": {"rotation": [-92, 0, 0]},
        "leftArm": {"rotation": [-44, 0, -2]}, "leftForearm": {"rotation": [-74, 0, 0]},
    }
    scarves = flutter("q.life_time", g, 1.0)
    loop = lambda b: {"loop": True, "bones": b}
    return {"idle": loop(idle), "walk": loop(walk), "look": loop(look), "guard": loop(guard), "scarf": loop(scarves)}


def flutter(t, speed, k):
    """Scarf tails: hang at rest, stream out behind when moving."""
    return {
        "scarfA1": {"rotation": [f"8 + 46 * {speed} + math.sin({t} * 130) * (2 + 7 * {speed})", 0,
                                 f"math.sin({t} * 83) * {3 * k}"]},
        "scarfA2": {"rotation": [f"4 + 16 * {speed} + math.sin({t} * 130 - 70) * (4 + 15 * {speed})", 0,
                                 f"math.sin({t} * 83 - 60) * {4 * k}"]},
        "scarfB1": {"rotation": [f"9 + 42 * {speed} + math.sin({t} * 141 + 40) * (2 + 8 * {speed})", 0,
                                 f"math.sin({t} * 91 + 30) * {4 * k}"]},
        "scarfB2": {"rotation": [f"4 + 14 * {speed} + math.sin({t} * 141 - 35) * (4 + 16 * {speed})", 0,
                                 f"math.sin({t} * 91 - 40) * {5 * k}"]},
    }


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1))


def main():
    A = "animation.wallop.max."
    anims = {A + k: v for k, v in max_loops().items()}
    for name, clip in (("punch_right", max_punch(True)), ("punch_left", max_punch(False)),
                       ("uppercut", max_uppercut()), ("storm", max_storm()), ("rush", max_rush()),
                       ("slam", max_slam()), ("all_effort", max_all_effort()), ("cheer", max_cheer())):
        anims[A + name] = export(clip)
    write(RP / "animations/wallop_max.animation.json", {"format_version": "1.10.0", "animations": anims})

    P = "animation.wallop.player."
    moves = {
        "ko_right": export_player(p_ko(True), f_ko(True), 0.44),
        "ko_left": export_player(p_ko(False), f_ko(False), 0.44),
        "uppercut": export_player(p_uppercut(), f_uppercut(), 0.70),
        "storm": export_player(p_storm(), f_storm(), 2.6),
        "rush": export_player(p_rush(), f_rush(), 0.80),
        "meteor_fall": export_player(p_meteor_fall(), f_meteor_fall(), 0.40),
        "meteor_land": export_player(p_meteor_land(), f_meteor_land(), 0.95),
        "all_effort": export_player(p_all_effort(), f_all_effort(), 3.0),
    }
    moves["meteor_fall"]["loop"] = "hold_on_last_frame"
    write(RP / "animations/wallop_player.animation.json",
          {"format_version": "1.10.0", "animations": {P + k: v for k, v in moves.items()}})

    speed = "math.min(1, q.modified_move_speed)"
    gear = {
        "animation.wallop.gloves.third_person": {"loop": True, "bones": {
            "rightSleeve": {"scale": 0.0}, "leftSleeve": {"scale": 0.0}}},
        "animation.wallop.suit.scarf": {"loop": True, "bones": flutter("q.life_time", speed, 1.0)},
    }
    write(RP / "animations/wallop_gear.animation.json", {"format_version": "1.10.0", "animations": gear})

    n = sum(len(json.dumps(v)) for v in moves.values())
    print(f"max: {len(anims)} animations, player: {len(moves)} animations ({n // 1024} KB)")
    return TIMING


if __name__ == "__main__":
    main()
