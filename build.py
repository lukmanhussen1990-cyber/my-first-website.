#!/usr/bin/env python3
"""Zip the two pack folders into the installable files. Run: python3 build.py"""
import os, zipfile

def files(folder):
    for root, _, names in os.walk(folder):
        for n in sorted(names):
            yield os.path.join(root, n)

os.chdir(os.path.dirname(os.path.abspath(__file__)))
BP, RP = "WeaponsMod_BP", "WeaponsMod_RP"
with zipfile.ZipFile("LegendaryWeapons.mcaddon", "w", zipfile.ZIP_DEFLATED) as z:
    for pack in (BP, RP):
        for f in files(pack):
            z.write(f)
for pack, out in ((BP, "LegendaryWeapons_BP.mcpack"), (RP, "LegendaryWeapons_RP.mcpack")):
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files(pack):
            z.write(f, os.path.relpath(f, pack))
