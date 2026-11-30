"""Shot definitions for Episode 21 "Til Death Do Us Larry" (feat. Semi Genius) - work in progress: Semi Genius test."""
import bpy, math, os, random, sys, importlib.util
from mathutils import Vector, Euler
import lib
from lib import (empty, mat_flat, mat_tex, box, plane, decal, cylinder, model, world_color,
                 sun, area, point, Cam, key_loc, key_rot, key_scale)
from cuts import CUTS
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
from semi_genius import SemiGenius, phone  # noqa: E402

SHOTS = {}


def shot(fn):
    SHOTS[fn.__name__] = fn
    return fn


@shot
def semitest():
    n = 24
    world_color((0.95, 0.42, 0.22), 1.0)
    plane("bg", (20, 20), (0, 0, 0), mat_flat("bgm", (0.95, 0.42, 0.22), rough=1.0))
    box("wall", (20, 0.1, 10), (0, 3.0, 5), mat_flat("wallm", (0.95, 0.42, 0.22), rough=1.0))
    sun(energy=3.0, rot=(50, 0, 30))
    area("key", (-1.5, -2.5, 2.5), (0, 0, 1.5), energy=200, size=2.0)
    sg = SemiGenius((0, 0, 0), rot_z=10)
    sg.idle(n)
    sg.light(1, False); sg.light(12, True)
    sg.talk(4, 20)
    cam = Cam(lens=40, loc=(0.6, -2.4, 1.75), target=(0.05, 0, 1.45))
    return n


@shot
def semitest2():
    n = 32
    world_color((0.55, 0.7, 0.9), 1.0)
    plane("bg", (40, 40), (0, 0, 0), mat_flat("bgm", (0.35, 0.6, 0.3), rough=1.0))
    sun(energy=3.0, rot=(50, 0, 30))
    sg = SemiGenius((0, 0, 0), rot_z=0)
    sg.walk(n, (0.6, 0.0, 0), -90, speed=0.08, run=True)
    sg2 = SemiGenius((-1.2, 0.6, 0), rot_z=20, name="semi2")
    sg2.idle(n); sg2.head_tap(1)
    p = phone("ph"); p.parent = sg2.hand["L"]
    sg2.phone_up(1, side="L")
    cam = Cam(lens=28, loc=(0.0, -4.0, 1.4), target=(-0.3, 0.3, 1.0))
    return n
