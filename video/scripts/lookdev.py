"""Look-check renders of characters: face close-up + full body, reference-like lighting.
blender -b -P lookdev.py -- outdir name1,name2,...  [expr]
"""
import bpy, sys, os, math, mathutils

args = sys.argv[sys.argv.index('--') + 1:]
OUTD, NAMES = args[0], args[1].split(',')
EXPR = args[2] if len(args) > 2 else ''
CH = '/opt/work/chars'


def append_char(name):
    with bpy.data.libraries.load(f'{CH}/{name}.blend', link=False) as (src, dst):
        dst.collections = [c for c in src.collections if c == 'CH_' + name]
    col = dst.collections[0]
    bpy.context.scene.collection.children.link(col)
    return col


def setup_scene():
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE_NEXT'
    sc.eevee.taa_render_samples = 24
    sc.eevee.use_shadows = True
    sc.render.resolution_x, sc.render.resolution_y = 720, 1280
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.02, 0.05, 0.12, 1); bg.inputs[1].default_value = 0.6
    # backdrop
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 3, 0), rotation=(math.radians(90), 0, 0))
    m = bpy.data.materials.new('bd'); m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.03, 0.06, 0.16, 1)
    bpy.context.object.data.materials.append(m)
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0))
    m2 = bpy.data.materials.new('fl'); m2.use_nodes = True
    m2.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.25, 0.03, 0.04, 1)
    bpy.context.object.data.materials.append(m2)

    def area(name, loc, rot, energy, size, color):
        L = bpy.data.lights.new(name, 'AREA'); L.energy = energy; L.size = size; L.color = color
        o = bpy.data.objects.new(name, L); o.location = loc; o.rotation_euler = [math.radians(a) for a in rot]
        sc.collection.objects.link(o)
    area('key', (-1.2, -1.6, 2.4), (55, 0, -35), 260, 1.2, (1.0, 0.92, 0.82))
    area('fill', (1.6, -1.4, 1.5), (70, 0, 45), 70, 2.0, (0.6, 0.7, 1.0))
    area('rim', (0.6, 1.5, 2.3), (-50, 0, 160), 200, 0.8, (0.7, 0.8, 1.0))
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    return sc, cam


def head_pos(rig):
    pb = rig.pose.bones.get('head')
    return rig.matrix_world @ (pb.head + (pb.tail - pb.head) * 0.4)


def set_expr(body, expr):
    if not expr or not body.data.shape_keys:
        return
    vals = dict(kv.split('=') for kv in expr.split(';'))
    kids = [o for o in bpy.data.objects if o.type == 'MESH' and o.data.shape_keys]
    for o in kids:
        for k, v in vals.items():
            kb = o.data.shape_keys.key_blocks.get('!ex-' + k) or o.data.shape_keys.key_blocks.get(k)
            if kb:
                kb.value = float(v)


for name in NAMES:
    sc, cam = setup_scene()
    col = append_char(name)
    rig = [o for o in col.objects if o.type == 'ARMATURE'][0]
    body = [o for o in col.objects if o.name.endswith('.body')][0]
    if body.data.shape_keys:
        print('SHAPEKEYS', name, len(body.data.shape_keys.key_blocks), [k.name for k in body.data.shape_keys.key_blocks][:8])
    set_expr(body, EXPR)
    h = head_pos(rig)
    # face CU
    cam.data.lens = 50
    cam.location = h + mathutils.Vector((0, -0.75, 0.02))
    cam.rotation_euler = (math.radians(90), 0, 0)
    sc.render.filepath = f'{OUTD}/{name}_face.png'
    bpy.ops.render.render(write_still=True)
    # full body
    top = h.z + 0.15
    cam.data.lens = 35
    cam.location = (0, -top * 1.55 - 0.6, top * 0.5)
    cam.rotation_euler = (math.radians(90), 0, 0)
    sc.render.filepath = f'{OUTD}/{name}_body.png'
    bpy.ops.render.render(write_still=True)
