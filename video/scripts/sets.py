"""Build the set .blend files used by shots.py.
Run:  blender -b -P sets.py -- bus|street|nursery|all
"""
import bpy
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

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
    'R4': (0.69, -1.92), 'R4w': (0.95, -1.96),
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


# ---------------------------------------------------------------- night street
# Street coordinates: road along Y (+Y = direction of travel in the right lane, x=+1.8),
# sidewalks x=+-[3.5, 5.5] (top at 0.14), front lawns beyond.
STOP = (4.9, 0.0)                 # bus shelter on the right sidewalk
WALK_Z = 0.14
LAMPS_R = [-24.0, -8.0, 8.0, 24.0, 40.0]
LAMPS_L = [-16.0, 0.0, 16.0, 32.0]
HOUSE_B = 'b8375c5e5e6b40639fc06492fbd95fcb'   # "Suburban House" by mbuannoart, CC-BY
HOUSE_S = '13a17971271d402886c164628afd50c7'   # "Surburban Starter House" by novusod, CC-BY
SHELTER = '1ff7401eb178451b94257d1f8f15fd62'   # "Bus stop" by victorhugohc, CC-BY


def lamp(name, loc, rot=0.0, col=None, energy=180.0):
    """Poly Haven street_lamp_01 with a warm bulb light inside its glass."""
    r, objs = lib.ph_model('street_lamp_01', name, loc=loc, rot=(0, 0, rot), col=col)
    for o in objs:
        for m in (o.data.materials if o.type == 'MESH' else []):
            if m and m.name.endswith('_bulb'):
                b = m.node_tree.nodes.get('Principled BSDF')
                b.inputs['Emission Color'].default_value = (1.0, 0.72, 0.42, 1)
                b.inputs['Emission Strength'].default_value = 30.0
    bpy.context.view_layer.update()
    lo, hi = lib.bbox([o for o in objs if o.type == 'MESH'])
    lt = lib.light('POINT', f'{name}_light', ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, hi.z - 0.35), energy,
                   lib.kelvin(2700), size=0.12, col=col)
    lt.parent = r
    lt.matrix_parent_inverse = r.matrix_world.inverted()
    return r


def glow_windows(objs, names=('glass', 'window'), color=(1.0, 0.75, 0.45), strength=3.0):
    for o in objs:
        for m in (o.data.materials if o.type == 'MESH' else []):
            if m and any(k in m.name.lower() for k in names):
                b = m.node_tree.nodes.get('Principled BSDF')
                if b:
                    b.inputs['Emission Color'].default_value = (*color, 1)
                    b.inputs['Emission Strength'].default_value = strength


def street(save=True):
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = lib.setup_render()
    col = bpy.data.collections.new('STREET')
    sc.collection.children.link(col)
    root = bpy.data.objects.new('STREET_root', None)
    col.objects.link(root)
    L = 170.0
    asphalt = lib.pbr_material('asphalt', f'{lib.PH}/asphalt_02', scale=0.25, bump=0.6)
    pave = lib.pbr_material('pavement', f'{lib.PH}/concrete_pavement', scale=0.5, bump=0.5)
    grass = lib.pbr_material('grass', f'{lib.PH}/sparse_grass', scale=0.3, bump=0.5, tint=(0.75, 0.85, 0.7))
    paint = lib.simple_mat('road_paint', (0.75, 0.74, 0.68), rough=0.55)
    parts = [lib.plane('road', (7.0, L), (0, 0, 0), mat=asphalt, col=col)]
    for sd in (-1, 1):
        parts.append(lib.plane(f'walk_{sd}', (2.0, L), (sd * 4.5, 0, WALK_Z), mat=pave, col=col))
        parts.append(lib.plane(f'curb_{sd}', (WALK_Z, L), (sd * 3.5, 0, WALK_Z / 2), rot=(0, 90, 0), mat=pave, col=col))
        parts.append(lib.plane(f'lawn_{sd}', (45.0, L), (sd * 28.0, 0, WALK_Z - 0.01), mat=grass, col=col))
        parts.append(lib.plane(f'edge_{sd}', (0.12, L), (sd * 3.25, 0, 0.004), mat=paint, col=col))
    for y in range(-80, 81, 9):
        parts.append(lib.plane(f'dash_{y}', (0.12, 3.0), (0, y, 0.004), mat=paint, col=col))
    for p_ in parts:
        p_.parent = root
    # bus shelter facing the road
    r, objs = lib.objv(SHELTER, 'shelter', loc=(STOP[0], STOP[1], WALK_Z), rot=(0, 0, 90), col=col)
    r.parent = root
    for i, y in enumerate(LAMPS_R):
        lamp(f'lampR{i}', (5.25, y, WALK_Z), 180, col=col).parent = root
    for i, y in enumerate(LAMPS_L):
        lamp(f'lampL{i}', (-5.25, y, WALK_Z), 0, col=col).parent = root
    # houses facing the street, with lit windows
    for name, uid, loc, rz, glow in (('houseR0', HOUSE_B, (15.5, 16.0), 90, True),
                                     ('houseR1', HOUSE_S, (16.5, -6.0), 90, False),
                                     ('houseR2', HOUSE_B, (15.5, -26.0), 90, True),
                                     ('houseL0', HOUSE_S, (-16.5, 8.0), -90, True),
                                     ('houseL1', HOUSE_B, (-15.5, -14.0), -90, False),
                                     ('houseL2', HOUSE_S, (-16.5, 30.0), -90, True)):
        r, objs = lib.objv(uid, name, loc=(loc[0], loc[1], WALK_Z - 0.005), rot=(0, 0, rz), col=col)
        r.parent = root
        if glow:
            glow_windows(objs)
    # front-yard planting
    for i, (x, y, rz) in enumerate(((7.5, 24.0, 90), (7.5, -14.0, 90), (-7.5, -2.0, 90), (-7.5, 20.0, 90))):
        r, _ = lib.ph_model('shrub_02', f'shrubs{i}', loc=(x, y, WALK_Z), rot=(0, 0, rz), col=col)
        r.parent = root
    for i, (x, y) in enumerate(((9.0, 4.0), (-9.0, -26.0), (9.5, -36.0))):
        r, _ = lib.ph_model('tree_small_02', f'tree{i}', loc=(x, y, WALK_Z), rot=(0, 0, i * 70), scale=1.2, col=col)
        r.parent = root
    # night sky
    lib.world_hdri(f'{lib.PH}/narrow_moonlit_road/narrow_moonlit_road_2k.hdr', strength=0.35, rot_z=math.radians(120))
    if save:
        os.makedirs(lib.SETS, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=f'{lib.SETS}/street.blend', compress=True)
    return root


# ---------------------------------------------------------------- nursery
# Room x in [-2.1, 2.1], y in [-2.0, 2.0], ceiling 2.6. Window in the back wall (y=+2), door in the front wall (y=-2).
ROOM = dict(x0=-2.1, x1=2.1, y0=-2.0, y1=2.0, h=2.6)
WINDOW = dict(x=0.5, w=1.05, z0=0.85)
DOOR = dict(x=-1.115, w=0.97, h=2.06)
CRIB = (1.62, 0.25)
CRIB_SCALE = 1.15
MOBILE_DROP = 0.18
DOOR_UID = '2f2f149f3ec44d658a02c1f924dfa449'     # "Door with frame" by witnessk, CC-BY
WINDOW_UID = '572f866f92664f6cb9ba8ebffa4ca803'   # "Wooden double hung window" by Olexandr.Dotsenko, CC-BY
CURTAIN_UID = 'e5b01c717dbd4244b861168eddd67375'  # "Curtain a prop" by Starven38, CC-BY
COT_UID = '29451febdc894682a36a5112fd13f054'      # "Cotbed" by roatti, CC-BY
MOBILE_UID = 'be004a4739ca4fefb121e9898459b2ed'   # "Cot+Mobile" by lexiau14, CC-BY (mobile only)
DRESSER_UID = '475b5143d0cf42abbeba2b9cf35619b6'  # "Weathered Wood Changing Dresser" by LincolnLabs, CC-BY
HORSE_UID = 'cef5f4c0aece4e8f8d670c0f27114d69'    # "Rocking Horse" by mervemacit, CC-BY
TEDDY_UID = '6d523d60eaf14b4097bcc953db69f8d2'    # "Sitting Teddy Bear" by lauwersmathias, CC-BY


def wall_with_holes(name, p0, d, length, height, holes, mat, col):
    """A flat wall from p0 along unit vector d, with rectangular holes [(u0, u1, v0, v1)]."""
    us = sorted({0.0, length} | {h[0] for h in holes} | {h[1] for h in holes})
    vs = sorted({0.0, height} | {h[2] for h in holes} | {h[3] for h in holes})
    verts, faces, uvs = [], [], []
    P0, D = Vector(p0), Vector(d)
    for i in range(len(us) - 1):
        for j in range(len(vs) - 1):
            cu, cv = (us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2
            if any(h[0] < cu < h[1] and h[2] < cv < h[3] for h in holes):
                continue
            quad = [(us[i], vs[j]), (us[i + 1], vs[j]), (us[i + 1], vs[j + 1]), (us[i], vs[j + 1])]
            idx = []
            for u, v in quad:
                verts.append(P0 + D * u + Vector((0, 0, v)))
                uvs.append((u, v))
                idx.append(len(verts) - 1)
            faces.append(idx)
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    uv = me.uv_layers.new()
    for poly in me.polygons:
        for li in poly.loop_indices:
            uv.data[li].uv = uvs[me.loops[li].vertex_index]
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


def set_clock(objs, hour=3, minute=0, second=10):
    """Turn a Poly Haven clock's hands (pivots at their origins, dial facing -Y) to a time."""
    bpy.context.view_layer.update()
    want = {'hou': (hour % 12 + minute / 60) * 30, 'minute': minute * 6, 'second': second * 6}
    for o in objs:
        key = next((k for k in want if k in o.name.lower()), None)
        if o.type != 'MESH' or key is None:
            continue
        mw = o.matrix_world.copy()
        piv = mw.translation.copy()
        c = sum((mw @ v.co for v in o.data.vertices), Vector()) / len(o.data.vertices)
        cur = math.degrees(math.atan2(c.x - piv.x, c.z - piv.z))
        if key == 'second':
            cur += 180.0 if (c - piv).length < 0.01 else 0.0
        delta = math.radians(want[key] - cur)
        R = Matrix.Translation(piv) @ Matrix.Rotation(delta, 4, 'Y') @ Matrix.Translation(-piv)
        o.matrix_world = R @ mw


def nursery_materials():
    """Clear window glass (lets moonlight in), see-through sheers, dusty-blue drapes."""
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        nt = m.node_tree
        bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if bsdf is None:
            continue
        if m.name.startswith('aiStandardSurface8SG'):          # window glass
            for l in list(bsdf.inputs['Alpha'].links) + list(bsdf.inputs['Base Color'].links):
                nt.links.remove(l)
            bsdf.inputs['Transmission Weight'].default_value = 0.0
            bsdf.inputs['Base Color'].default_value = (0.8, 0.85, 0.9, 1)
            bsdf.inputs['Alpha'].default_value = 0.1
            bsdf.inputs['Roughness'].default_value = 0.03
        elif m.name.startswith('Shtora2'):                     # drapes: maroon -> dusty blue
            link = bsdf.inputs['Base Color'].links[0]
            hsv = nt.nodes.new('ShaderNodeHueSaturation')
            hsv.inputs['Hue'].default_value = 0.08
            hsv.inputs['Saturation'].default_value = 0.75
            hsv.inputs['Value'].default_value = 2.3
            src = link.from_socket
            nt.links.remove(link)
            nt.links.new(src, hsv.inputs['Color'])
            nt.links.new(hsv.outputs['Color'], bsdf.inputs['Base Color'])
        elif m.name.startswith('alarm_clock_01_Glass'):        # clock glass: faint sheen, dial readable
            for l in list(bsdf.inputs['Alpha'].links):
                nt.links.remove(l)
            bsdf.inputs['Alpha'].default_value = 0.12
            bsdf.inputs['Roughness'].default_value = 0.04
        elif m.name.startswith('Shtora'):                      # sheers
            bsdf.inputs['Alpha'].default_value = 0.45


def nursery(save=True):
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = lib.setup_render()
    col = bpy.data.collections.new('NURSERY')
    sc.collection.children.link(col)
    R = ROOM
    plaster = lib.pbr_material('nursery_wall', f'{lib.PH}/painted_plaster_wall', scale=0.5, bump=0.25,
                               tint=(0.80, 0.90, 0.98))
    ceiling = lib.pbr_material('nursery_ceiling', f'{lib.PH}/painted_plaster_wall', scale=0.5, bump=0.15)
    floor = lib.pbr_material('nursery_floor', f'{lib.PH}/wood_floor', scale=0.5, bump=0.3)
    hall = lib.pbr_material('hall_wall', f'{lib.PH}/painted_plaster_wall', scale=0.5, bump=0.2, tint=(0.95, 0.9, 0.8))
    W, D_ = WINDOW, DOOR
    wall_with_holes('wall_back', (R['x1'], R['y1'], 0), (-1, 0, 0), R['x1'] - R['x0'], R['h'],
                    [(R['x1'] - (W['x'] + W['w'] / 2), R['x1'] - (W['x'] - W['w'] / 2), W['z0'], W['z0'] + 1.19)],
                    plaster, col)
    wall_with_holes('wall_front', (R['x0'], R['y0'], 0), (1, 0, 0), R['x1'] - R['x0'], R['h'],
                    [(D_['x'] - D_['w'] / 2 - R['x0'], D_['x'] + D_['w'] / 2 - R['x0'], -0.01, D_['h'])], plaster, col)
    wall_with_holes('wall_left', (R['x0'], R['y1'], 0), (0, -1, 0), R['y1'] - R['y0'], R['h'], [], plaster, col)
    wall_with_holes('wall_right', (R['x1'], R['y0'], 0), (0, 1, 0), R['y1'] - R['y0'], R['h'], [], plaster, col)
    lib.plane('floor', (R['x1'] - R['x0'], R['y1'] - R['y0']), (0, 0, 0), mat=floor, col=col)
    lib.plane('ceiling', (R['x1'] - R['x0'], R['y1'] - R['y0']), (0, 0, R['h']), rot=(180, 0, 0), mat=ceiling, col=col)
    # hallway behind the door
    hy0, hy1, hx0, hx1 = R['y0'] - 1.8, R['y0'], -2.3, 0.2
    lib.plane('hall_floor', (hx1 - hx0, hy1 - hy0), ((hx0 + hx1) / 2, (hy0 + hy1) / 2, 0), mat=floor, col=col)
    lib.plane('hall_ceiling', (hx1 - hx0, hy1 - hy0), ((hx0 + hx1) / 2, (hy0 + hy1) / 2, R['h']), rot=(180, 0, 0),
              mat=ceiling, col=col)
    wall_with_holes('hall_back', (hx0, hy0, 0), (1, 0, 0), hx1 - hx0, R['h'], [], hall, col)
    wall_with_holes('hall_left', (hx0, hy1, 0), (0, -1, 0), hy1 - hy0, R['h'], [], hall, col)
    wall_with_holes('hall_right', (hx1, hy0, 0), (0, 1, 0), hy1 - hy0, R['h'], [], hall, col)
    lib.light('AREA', 'hall_light', ((hx0 + hx1) / 2, (hy0 + hy1) / 2, R['h'] - 0.05), 0.0, lib.kelvin(3200),
              size=0.8, rot=(0, 0, 0), col=col)
    # door: frame + leaf on a hinge empty (rotate 'door_hinge' about Z to open into the room)
    r, objs = lib.objv(DOOR_UID, 'door', loc=(D_['x'], R['y0'], 0), rot=(0, 0, 180), scale=0.01, col=col)
    r.scale.x = -0.01                       # mirrored: hinges on the left-wall side
    bpy.context.view_layer.update()
    lo, hi = lib.bbox([o for o in objs if o.type == 'MESH' and o.name.startswith('Plane.002_Glossy')])
    hinge = bpy.data.objects.new('door_hinge', None)
    col.objects.link(hinge)
    hinge.location = ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, 0)
    bpy.context.view_layer.update()
    for o in objs:
        if o.type == 'MESH' and o.name.split('_')[0] in ('Plane.001', 'Circle.002', 'Plane.003'):
            mw = o.matrix_world.copy()
            o.parent = hinge
            o.matrix_parent_inverse = hinge.matrix_world.inverted()
            o.matrix_world = mw
    # window + curtains
    r, objs = lib.objv(WINDOW_UID, 'window', loc=(W['x'], R['y1'], W['z0']), size=W['w'], size_axis=0, col=col)
    r, objs = lib.objv(CURTAIN_UID, 'curtains', loc=(W['x'], R['y1'] - 0.16, 0.62), size=1.75, size_axis=0, col=col)
    # crib + mobile
    lib.objv(COT_UID, 'crib', loc=(CRIB[0], CRIB[1], 0), scale=CRIB_SCALE, col=col)
    r, objs = lib.objv(MOBILE_UID, 'mobile_src', center=False, ground=False, scale=0.01, col=col)
    bpy.context.view_layer.update()
    mob = bpy.data.objects.new('mobile', None)
    col.objects.link(mob)
    mob.location = (CRIB[0], CRIB[1], 0)
    bpy.context.view_layer.update()
    for o in objs:
        if o.type != 'MESH':
            continue
        if o.name.startswith('Object_9'):
            o.hide_render = o.hide_viewport = True
            continue
        mw = o.matrix_world.copy()
        o.parent = mob
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.matrix_world = Matrix.Translation((CRIB[0], CRIB[1] - 0.025, -MOBILE_DROP)) @ mw
    bpy.context.view_layer.update()
    # hanging cord from the canopy knob up to the ceiling
    lo, hi = lib.bbox([o for o in mob.children if o.type == 'MESH' and not o.hide_render])
    top = hi.z - 0.005
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.003, depth=R['h'] - top,
                                        location=(CRIB[0], CRIB[1], (top + R['h']) / 2))
    cord = bpy.context.active_object
    cord.name = 'mobile_cord'
    for c in list(cord.users_collection):
        c.objects.unlink(cord)
    col.objects.link(cord)
    cord.data.materials.append(lib.simple_mat('cord', (0.85, 0.82, 0.78), rough=0.8))
    cord.parent = mob
    cord.matrix_parent_inverse = mob.matrix_world.inverted()
    # furniture and toys
    lib.objv(DRESSER_UID, 'dresser', loc=(R['x0'] + 0.28, 0.9, 0), rot=(0, 0, 90), size=0.97, size_axis=0, col=col)
    lib.ph_model('Rockingchair_01', 'rocking_chair', loc=(-1.0, 1.25, 0), rot=(0, 0, 210), col=col)
    lib.ph_model('side_table_01', 'side_table', loc=(W['x'] - 0.28, 1.66, 0), rot=(0, 0, 4), col=col)
    st = bpy.data.objects['side_table']
    bpy.context.view_layer.update()
    lo, hi = lib.bbox([o for o in st.children_recursive if o.type == 'MESH'])
    r, objs = lib.ph_model('alarm_clock_01', 'alarm_clock', loc=(W['x'] - 0.30, 1.56, hi.z), scale=1.25, col=col)
    set_clock(objs, 3, 0, 10)
    r.rotation_euler.z = math.radians(-20)
    lib.ph_model('side_table_01', 'nightstand', loc=(CRIB[0], CRIB[1] - 1.1, 0), rot=(0, 0, 180), col=col)
    lib.objv(HORSE_UID, 'rocking_horse', loc=(-1.45, -0.75, 0), rot=(0, 0, 70), size=0.9, col=col)
    dr = bpy.data.objects['dresser']
    bpy.context.view_layer.update()
    lo, hi = lib.bbox([o for o in dr.children_recursive if o.type == 'MESH'])
    lib.objv(TEDDY_UID, 'teddy', loc=(R['x0'] + 0.3, 0.62, hi.z), rot=(0, 0, -100), size=0.32, size_axis=2, col=col)
    lib.ph_model('rubber_duck_toy', 'duck', loc=(R['x0'] + 0.3, 1.18, hi.z), rot=(0, 0, -60), scale=0.6, col=col)
    lib.ph_model('wicker_basket_01', 'basket', loc=(-1.8, -1.45, 0), rot=(0, 0, 25), col=col)
    nursery_materials()
    # night lighting: moonlight through the window, soft blue bounce, a warm night-light by the dresser
    lib.light('AREA', 'moon', (W['x'] + 0.7, R['y1'] + 2.2, 3.0), 900, (0.50, 0.62, 1.0), size=0.5,
              target=(CRIB[0] - 0.6, 0.6, 0.0), col=col)
    lib.light('AREA', 'moon_bounce', (0.0, 0.0, R['h'] - 0.02), 55, (0.45, 0.56, 0.95), size=2.6, rot=(0, 0, 0), col=col)
    lib.light('AREA', 'window_glow', (W['x'], R['y1'] - 0.25, W['z0'] + 0.6), 25, (0.55, 0.66, 1.0), size=1.0,
              target=(W['x'], 0.0, 0.9), col=col)
    lib.light('POINT', 'night_light', (R['x0'] + 0.35, 1.25, hi.z + 0.25), 9, lib.kelvin(2700), size=0.05, col=col)
    lib.world_hdri(f'{lib.PH}/narrow_moonlit_road/narrow_moonlit_road_2k.hdr', strength=0.6, rot_z=math.radians(40))
    if save:
        os.makedirs(lib.SETS, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=f'{lib.SETS}/nursery.blend', compress=True)


if __name__ == '__main__':
    which = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'all'
    if which in ('bus', 'all'):
        bus()
    if which in ('street', 'all'):
        street()
    if which in ('nursery', 'all'):
        nursery()
