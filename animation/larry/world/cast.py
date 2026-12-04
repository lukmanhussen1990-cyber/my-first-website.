"""The new cast (December 2026): the reference-style main guy (you_ref) and Dale (dale_ref, Dale's own skin).
Loads the character files and applies the cloth fix the white tee needs (as episode 4 did for you_night): the tee and
the trousers are pushed out a few millimetres so the chest and the hem don't poke through."""
import os
import lib

SD = os.environ.get("MODE") != "fast"     # render subdivision (off in the 75% draft-final: not visible at that size)
if os.environ.get("SUBDIV") in ("0", "1"):  # (SUBDIV=0/1 overrides: render subdivision doubles a render's RAM)
    SD = os.environ["SUBDIV"] == "1"


def load(name, loc=(0, 0, 0), rot_z=0.0, subdiv=None, tag=None):
    ch = lib.load_char(name, loc, rot_z=rot_z, subdiv=SD if subdiv is None else subdiv, tag=tag)
    for o in ch.meshes:
        mats = [m.name.lower() for m in o.data.materials if m]
        amt = 0.004 if any("crude" in m for m in mats) else 0.009 if any("wool_pants" in m for m in mats) else 0.0
        if amt:
            dm = o.modifiers.new("loosen", "DISPLACE"); dm.mid_level = 0.0; dm.strength = amt
    return ch


def you(loc=(0, 0, 0), rot_z=0.0, subdiv=None):
    return load("you_ref", loc, rot_z=rot_z, subdiv=subdiv, tag="you")


def dale(loc=(0, 0, 0), rot_z=0.0, subdiv=None):
    return load("dale_ref", loc, rot_z=rot_z, subdiv=subdiv, tag="dale")


def you_pj(loc=(0, 0, 0), rot_z=0.0, subdiv=None):
    """The main guy dressed for bed: white tee, pale-blue pyjama trousers, barefoot."""
    return load("you_ref_pj", loc, rot_z=rot_z, subdiv=subdiv, tag="you")
