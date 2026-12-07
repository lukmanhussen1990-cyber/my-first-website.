"""Build the set .blend files used by shots.py.
Run:  blender -b -P sets.py -- bus|street|nursery|all
"""
import bpy
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402
from mathutils import Vector  # noqa: E402

BUS_UID = 'dbb5b344102a493185d748f1e9be9bf8'   # "Marcopolo Torino VW17-230" by frankfkn, CC-BY
BUS_FLOOR = 0.995
SEAT_TOP = 1.368
# seat cushion centres (x, y) in bus coordinates, front of bus = +Y
SEATS = {
    'L1': (-0.70, -4.05), 'L1w': (-0.94, -4.15),     # hero row (aisle, window)
    'L2': (-0.70, -4.77), 'L2w': (-0.96, -4.80),     # row behind hero: mom (aisle) dad (window)
    'L0': (-0.68, -3.40), 'L0w': (-0.94, -3.44),     # row in front of hero
    'Lback': (-0.45, -5.51), 'Lback2': (-0.71, -5.54),
    'R2': (0.70, -4.74), 'R2w': (0.96, -4.79),
    'R5': (0.69, -1.19), 'R5w': (0.95, -1.23),
    'R6': (0.69, -0.46), 'R6w': (0.95, -0.50),
    'R8': (0.69, 1.58), 'R8w': (0.95, 1.54),
    'L5': (-0.70, -1.22), 'L5w': (-0.96, -1.27),
    'L6w': (-1.00, -0.48), 'L8w': (-1.00, 1.53),
    'Rb': (0.70, -5.51), 'Rbw': (0.96, -5.54),
}


def fix_bus_materials(objs):
    for o in objs:
        for m in o.data.materials if o.type == 'MESH' else []:
            if m is None:
                continue
            n = m.name.lower()
            if 'trans' in n or n.startswith('reflexion') or 'vd' in n:
                m.surface_render_method = 'BLENDED'
                m.use_transparency_overlap = False
                m.use_backface_culling = False
                b = m.node_tree.nodes.get('Principled BSDF')
                if b and 'vd' in n:      # window glass: faint tint, sharp reflections
                    b.inputs['Roughness'].default_value = 0.05
                    b.inputs['Specular IOR Level'].default_value = 0.6
            if 'shadow' in n:
                o.hide_render = True
                o.hide_viewport = True


def bus(save=True):
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = lib.setup_render()
    col = bpy.data.collections.new('BUS')
    sc.collection.children.link(col)
    root, objs = lib.import_gltf(f'{lib.OBJV}/{BUS_UID}.glb', 'BUS_root', center=False, ground=False, col=col)
    fix_bus_materials(objs)
    for o in objs:
        if o.type == 'MESH':
            o.name = 'bus_' + (o.data.materials[0].name if o.data.materials else o.name)
    # dusk outside
    lib.world_hdri(f'{lib.PH}/evening_road_01/evening_road_01_2k.hdr', strength=0.7, rot_z=math.radians(40))
    # warm ceiling practicals along both sides of the aisle
    lc = bpy.data.collections.new('BUS_lights')
    sc.collection.children.link(lc)
    warm = lib.kelvin(3600)
    for i, y in enumerate([-5.2, -3.9, -2.6, -1.3, 0.0, 1.3, 2.6, 3.9]):
        for x in (-0.62, 0.62):
            lib.light('AREA', f'ceil_{i}_{"L" if x < 0 else "R"}', (x, y, 3.08), 26, warm, size=1.0, size_y=0.18,
                      rot=(0, 0, 0), col=lc)
    if save:
        os.makedirs(lib.SETS, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=f'{lib.SETS}/bus.blend', compress=True)
    return root


def cut_seat(seat, objs=None, back=0.42, front=0.30, half_w=0.24, z0=None, z1=2.45):
    """Delete the faces of one seat (cushion, back, frame) around a seat centre."""
    import bmesh
    x, y = SEATS[seat] if isinstance(seat, str) else seat
    z0 = BUS_FLOOR + 0.02 if z0 is None else z0
    lo = Vector((x - half_w, y - back, z0))
    hi = Vector((x + half_w, y + front, z1))
    keep = ('piso', 'int1', 'chassi', 'tori_volks', 'preto', 'marc', 'tori_lp', 'vd')
    objs = objs or [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('bus_')]
    for o in objs:
        if any(k in o.name for k in keep):
            continue
        mw = o.matrix_world
        bm = bmesh.new()
        bm.from_mesh(o.data)
        kill = [f for f in bm.faces if all(lo[i] <= (mw @ f.calc_center_median())[i] <= hi[i] for i in range(3))]
        if kill:
            bmesh.ops.delete(bm, geom=kill, context='FACES')
            bm.to_mesh(o.data)
        bm.free()


if __name__ == '__main__':
    which = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'all'
    if which in ('bus', 'all'):
        bus()
