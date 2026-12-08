"""Shared helpers for building the 'Crying Baby' shots in Blender 4.5 (Cycles CPU).

Characters come from chars.py (MakeHuman/MPFB), motion from retarget.py (CMU
mocap), props from Poly Haven / Objaverse GLBs.
"""
import bpy
import math
import os
import random
import sys
from mathutils import Euler, Matrix, Quaternion, Vector

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)
import retarget as rt  # noqa: E402

CHARS = '/opt/work/chars'
SETS = '/opt/work/sets'
OBJV = '/opt/assets/objaverse/glbs'
PH = '/opt/assets/polyhaven'
MOCAP = '/opt/assets/mocap/skel'
RENDER = '/opt/work/render'
FPS = 30
W, H = 720, 1280

_clips = {}


def clip(name):
    """Load (and cache) a CMU clip by its id prefix, e.g. '80_35'."""
    if name not in _clips:
        files = [f for f in os.listdir(MOCAP) if f.startswith(name + '-') or f.startswith(name + '_')]
        _clips[name] = rt.Clip(os.path.join(MOCAP, sorted(files)[0]))
    return _clips[name]


# ---------------------------------------------------------------- scene
def setup_render(sc=None, samples=int(os.environ.get('SPP', 16)), mblur=False, res=(W, H), pct=75, engine='CYCLES'):
    """Cycles CPU + OpenImageDenoise (Eevee is far too slow on this software-GL machine).
    Frames render at 75% (540x960) and are upscaled to 720x1280 in the edit."""
    sc = sc or bpy.context.scene
    sc.render.engine = engine
    sc.render.fps, sc.render.fps_base = FPS, 1.0
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = pct
    if engine == 'CYCLES':
        cy = sc.cycles
        cy.device = 'CPU'
        cy.samples = samples
        cy.use_adaptive_sampling = True
        cy.adaptive_threshold = 0.03
        cy.use_denoising = True
        cy.denoiser = 'OPENIMAGEDENOISE'
        cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
        cy.max_bounces = 4
        cy.diffuse_bounces = 2
        cy.glossy_bounces = 2
        cy.transmission_bounces = 4
        cy.transparent_max_bounces = 10
        cy.volume_bounces = 0
        cy.caustics_reflective = False
        cy.caustics_refractive = False
        cy.blur_glossy = 1.0
        cy.sample_clamp_indirect = 5.0
        cy.use_light_tree = True
        sc.render.use_persistent_data = True
        sc.render.use_motion_blur = mblur
        sc.render.motion_blur_shutter = 0.5
    else:
        ee = sc.eevee
        ee.taa_render_samples = samples
        sc.render.use_motion_blur = mblur
    sc.render.film_transparent = False
    sc.render.filter_size = 1.5
    sc.view_settings.view_transform = 'AgX'
    try:
        sc.view_settings.look = 'AgX - Medium High Contrast'
    except TypeError:
        pass
    sc.view_settings.exposure = 0.0
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.render.image_settings.compression = 15
    return sc


def compositor_bloom(sc=None, threshold=0.9, mix=-0.75, size=7):
    """Soft bloom on bright practicals (like the reference)."""
    sc = sc or bpy.context.scene
    sc.use_nodes = True
    nt = sc.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    rl = nt.nodes.new('CompositorNodeRLayers')
    gl = nt.nodes.new('CompositorNodeGlare')
    gl.glare_type = 'FOG_GLOW'
    gl.quality = 'MEDIUM'
    gl.threshold = threshold
    gl.mix = mix
    gl.size = size
    out = nt.nodes.new('CompositorNodeComposite')
    nt.links.new(rl.outputs['Image'], gl.inputs['Image'])
    nt.links.new(gl.outputs['Image'], out.inputs['Image'])
    return gl


def world_hdri(path, strength=1.0, rot_z=0.0, sc=None, bg_strength=None):
    sc = sc or bpy.context.scene
    w = sc.world or bpy.data.worlds.new('World')
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Rotation'].default_value[2] = rot_z
    env = nt.nodes.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(path, check_existing=True)
    bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Strength'].default_value = strength
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], env.inputs['Vector'])
    if bg_strength is None:
        nt.links.new(env.outputs['Color'], bg.inputs['Color'])
        nt.links.new(bg.outputs['Background'], out.inputs['Surface'])
    else:
        # camera rays see the HDRI at bg_strength, lighting uses strength
        bg2 = nt.nodes.new('ShaderNodeBackground')
        bg2.inputs['Strength'].default_value = bg_strength
        lp = nt.nodes.new('ShaderNodeLightPath')
        mix = nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(env.outputs['Color'], bg.inputs['Color'])
        nt.links.new(env.outputs['Color'], bg2.inputs['Color'])
        nt.links.new(lp.outputs['Is Camera Ray'], mix.inputs['Fac'])
        nt.links.new(bg.outputs['Background'], mix.inputs[1])
        nt.links.new(bg2.outputs['Background'], mix.inputs[2])
        nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])
    return mp


def world_color(rgb, strength=1.0, sc=None):
    sc = sc or bpy.context.scene
    w = sc.world or bpy.data.worlds.new('World')
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground')
    bg.inputs['Color'].default_value = (*rgb, 1)
    bg.inputs['Strength'].default_value = strength
    out = w.node_tree.nodes.get('World Output') or w.node_tree.nodes.new('ShaderNodeOutputWorld')
    w.node_tree.links.new(bg.outputs['Background'], out.inputs['Surface'])


def kelvin(k):
    """Approximate linear RGB for a colour temperature."""
    t = k / 100.0
    if t <= 66:
        r = 255
        g = 99.4708025861 * math.log(t) - 161.1195681661
        b = 0 if t <= 19 else 138.5177312231 * math.log(t - 10) - 305.0447927307
    else:
        r = 329.698727446 * ((t - 60) ** -0.1332047592)
        g = 288.1221695283 * ((t - 60) ** -0.0755148492)
        b = 255
    c = [max(0, min(255, v)) / 255.0 for v in (r, g, b)]
    return tuple(x ** 2.2 for x in c)


def light(kind, name, loc, energy, color=(1, 1, 1), size=0.5, size_y=None, rot=None, target=None,
          spot_deg=45, blend=0.3, shadow_soft=None, col=None):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy
    ld.color = color
    if kind == 'AREA':
        ld.shape = 'RECTANGLE' if size_y else 'SQUARE'
        ld.size = size
        if size_y:
            ld.size_y = size_y
    elif kind in ('POINT', 'SPOT'):
        ld.shadow_soft_size = size
        if kind == 'SPOT':
            ld.spot_size = math.radians(spot_deg)
            ld.spot_blend = blend
    elif kind == 'SUN':
        ld.angle = math.radians(shadow_soft or 2.0)
    ob = bpy.data.objects.new(name, ld)
    (col or bpy.context.scene.collection).objects.link(ob)
    ob.location = Vector(loc)
    if target is not None:
        ob.rotation_euler = (Vector(target) - ob.location).to_track_quat('-Z', 'Y').to_euler()
    elif rot is not None:
        ob.rotation_euler = Euler([math.radians(a) for a in rot])
    return ob


# ---------------------------------------------------------------- camera
def camera(loc, target, lens=24.0, fstop=None, focus=None, name='CAM', clip_start=0.02, roll=0.0):
    sc = bpy.context.scene
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_fit = 'VERTICAL'
    cd.sensor_height = 24.0 * 16 / 9   # 9:16 frame with a full-frame-width equivalent
    cd.sensor_width = 24.0
    cd.clip_start = clip_start
    cd.clip_end = 300
    cam = bpy.data.objects.new(name, cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    aim(cam, loc, target, roll)
    if fstop:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = fstop
        if isinstance(focus, bpy.types.Object):
            cd.dof.focus_object = focus
        elif focus is not None:
            cd.dof.focus_distance = float(focus)
        else:
            cd.dof.focus_distance = (Vector(target) - Vector(loc)).length
    return cam


def aim(cam, loc, target, roll=0.0):
    cam.location = Vector(loc)
    q = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y')
    if roll:
        q = q @ Quaternion((0, 0, 1), math.radians(roll))
    cam.rotation_mode = 'XYZ'
    cam.rotation_euler = q.to_euler()


def cam_keys(cam, keys, interp='BEZIER', ease='EASE_IN_OUT'):
    """keys: [(frame, loc, target, lens|None)]"""
    prev = None
    for fr, loc, tgt, lens in keys:
        aim(cam, loc, tgt)
        if prev is not None:
            e = cam.rotation_euler
            for i in range(3):   # keep euler continuous
                while e[i] - prev[i] > math.pi:
                    e[i] -= 2 * math.pi
                while e[i] - prev[i] < -math.pi:
                    e[i] += 2 * math.pi
        prev = cam.rotation_euler.copy()
        cam.keyframe_insert('location', frame=fr)
        cam.keyframe_insert('rotation_euler', frame=fr)
        if lens:
            cam.data.lens = lens
            cam.data.keyframe_insert('lens', frame=fr)
    for fc in fcurves_of(cam):
        for kp in fc.keyframe_points:
            kp.interpolation = interp
            kp.easing = ease
            kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'


def handheld(cam, strength=0.004, rot_strength=0.0025, scale=40.0, seed=1):
    """Gentle handheld float via noise modifiers."""
    if not cam.animation_data or not cam.animation_data.action:
        cam.keyframe_insert('location', frame=1)
        cam.keyframe_insert('rotation_euler', frame=1)
    for fc in fcurves_of(cam):
        if fc.data_path not in ('location', 'rotation_euler'):
            continue
        m = fc.modifiers.new('NOISE')
        m.scale = scale
        m.strength = strength if fc.data_path == 'location' else rot_strength
        m.phase = seed * 13.7 + fc.array_index * 41.3
        m.blend_type = 'ADD' if hasattr(m, 'blend_type') else m.blend_type


def fcurves_of(idb):
    ad = idb.animation_data
    if not ad or not ad.action:
        return []
    return rt.action_fcurves(ad.action)


# ---------------------------------------------------------------- props
def import_gltf(path, name, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, size=None, size_axis=None,
                ground=True, center=True, col=None):
    """Import a glTF/GLB under an empty 'name'. size: scale so the largest (or size_axis) dim == size."""
    sc = bpy.context.scene
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name, None)
    (col or sc.collection).objects.link(root)
    for o in new:
        if col:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            col.objects.link(o)
        if o.parent is None:
            o.parent = root
    bpy.context.view_layer.update()
    lo, hi = bbox([o for o in new if o.type == 'MESH'])
    dims = hi - lo
    s = scale
    if size:
        d = dims[size_axis] if size_axis is not None else max(dims)
        s = size / d if d > 1e-6 else 1
    off = Vector((-(lo.x + hi.x) / 2 if center else 0, -(lo.y + hi.y) / 2 if center else 0, -lo.z if ground else 0))
    for o in new:
        if o.parent is root:
            o.matrix_parent_inverse = Matrix.Translation(off)
    root.scale = (s, s, s)
    root.location = Vector(loc)
    root.rotation_euler = Euler([math.radians(a) for a in rot])
    root['dims'] = list(dims * s)
    return root, new


def bbox(objs):
    lo = Vector((1e9,) * 3)
    hi = Vector((-1e9,) * 3)
    for o in objs:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    return lo, hi


def ph_model(aid, name=None, **kw):
    d = f'{PH}/{aid}'
    f = [x for x in os.listdir(d) if x.endswith('.gltf')][0]
    return import_gltf(f'{d}/{f}', name or aid, **kw)


def objv(uid, name, **kw):
    return import_gltf(f'{OBJV}/{uid}.glb', name, **kw)


def pbr_material(name, tex_dir, scale=1.0, tint=None, rough_mult=1.0, bump=0.3, triplanar=False):
    """Material from a Poly Haven texture folder (Diffuse / nor_gl / Rough)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes['Principled BSDF']
    files = os.listdir(tex_dir)

    def find(tag):
        for f in files:
            if f'_{tag}_' in f:
                return os.path.join(tex_dir, f)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs['UV'], mp.inputs['Vector'])

    def tex(path, non_color=False):
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(path, check_existing=True)
        if non_color:
            t.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(mp.outputs['Vector'], t.inputs['Vector'])
        return t
    d = find('Diffuse')
    if d:
        td = tex(d)
        if tint:
            mix = nt.nodes.new('ShaderNodeMix')
            mix.data_type = 'RGBA'
            mix.blend_type = 'MULTIPLY'
            mix.inputs['Factor'].default_value = 1.0
            nt.links.new(td.outputs['Color'], mix.inputs['A'])
            mix.inputs['B'].default_value = (*tint, 1)
            nt.links.new(mix.outputs['Result'], bsdf.inputs['Base Color'])
        else:
            nt.links.new(td.outputs['Color'], bsdf.inputs['Base Color'])
    r = find('Rough')
    if r:
        tr = tex(r, True)
        if rough_mult != 1.0:
            mm = nt.nodes.new('ShaderNodeMath')
            mm.operation = 'MULTIPLY'
            mm.inputs[1].default_value = rough_mult
            nt.links.new(tr.outputs['Color'], mm.inputs[0])
            nt.links.new(mm.outputs['Value'], bsdf.inputs['Roughness'])
        else:
            nt.links.new(tr.outputs['Color'], bsdf.inputs['Roughness'])
    n = find('nor_gl')
    if n:
        tn = tex(n, True)
        nm = nt.nodes.new('ShaderNodeNormalMap')
        nm.inputs['Strength'].default_value = bump
        nt.links.new(tn.outputs['Color'], nm.inputs['Color'])
        nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    return m


def plane(name, size, loc, rot=(0, 0, 0), mat=None, col=None):
    me = bpy.data.meshes.new(name)
    sx, sy = (size, size) if not isinstance(size, (tuple, list)) else size
    verts = [(-sx / 2, -sy / 2, 0), (sx / 2, -sy / 2, 0), (sx / 2, sy / 2, 0), (-sx / 2, sy / 2, 0)]
    me.from_pydata(verts, [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, l in enumerate(me.loops):
        x, y, _ = verts[l.vertex_index]
        uv.data[i].uv = (x + sx / 2, y + sy / 2)   # 1 UV unit per metre
    ob = bpy.data.objects.new(name, me)
    (col or bpy.context.scene.collection).objects.link(ob)
    ob.location = Vector(loc)
    ob.rotation_euler = Euler([math.radians(a) for a in rot])
    if mat:
        me.materials.append(mat)
    return ob


def box(name, dims, loc, mat=None, col=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if col:
        for c in list(ob.users_collection):
            c.objects.unlink(ob)
        col.objects.link(ob)
    if mat:
        ob.data.materials.append(mat)
    return ob


def emission_mat(name, color, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*color, 1)
    em.inputs['Strength'].default_value = strength
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    return m


def simple_mat(name, color, rough=0.5, metal=0.0, alpha=1.0, transmission=0.0, ior=1.45, emit=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if transmission:
        b.inputs['Transmission Weight'].default_value = transmission
        b.inputs['IOR'].default_value = ior
    if alpha < 1.0:
        b.inputs['Alpha'].default_value = alpha
        m.surface_render_method = 'BLENDED'
    if emit:
        b.inputs['Emission Color'].default_value = (*emit[0], 1)
        b.inputs['Emission Strength'].default_value = emit[1]
    return m


# ---------------------------------------------------------------- characters
EYE_COLORS = {'hero': (0.33, 0.42, 0.50), 'mom': (0.30, 0.22, 0.12), 'dad': (0.25, 0.17, 0.10),
              'baby': (0.30, 0.40, 0.55), 'p1': (0.15, 0.09, 0.05), 'p2': (0.12, 0.08, 0.05),
              'p3': (0.35, 0.40, 0.42), 'p4': (0.3, 0.3, 0.3), 'p5': (0.12, 0.08, 0.05)}   # from chars.py


class Char:
    def __init__(self, name, subdiv=None, tag=None):
        sc = bpy.context.scene
        cname = 'CH_' + name
        with bpy.data.libraries.load(f'{CHARS}/{name}.blend', link=False) as (src, dst):
            dst.collections = [cname]
        col = dst.collections[0]
        if tag:
            col.name = f'{cname}_{tag}'
        sc.collection.children.link(col)
        self.name = name
        self.col = col
        self.arm = [o for o in col.all_objects if o.type == 'ARMATURE'][0]
        self.meshes = [o for o in col.all_objects if o.type == 'MESH']
        self.body = [o for o in self.meshes if o.name.split('.')[-1].startswith('body')][0]
        if subdiv is not None:
            self.subdiv(subdiv)
        self._face_keys = {}
        self.fix_eyes()

    def fix_eyes(self):
        """The eyes' clear outer layer is glass; with refractive caustics off (render speed) no light
        reaches the iris and sclera behind it, so every eye rendered as a black ball. Let shadow rays
        pass the eye (Light Path > Is Shadow Ray > Transparent): the eye is lit, the glass still shows."""
        for o in self.meshes:
            for slot in o.material_slots:
                m = slot.material
                if not (m and m.use_nodes) or m.get('eye_fixed'):
                    continue
                nt = m.node_tree
                grp = [n for n in nt.nodes if n.type == 'GROUP' and n.node_tree and 'IrisMinorColor' in n.inputs]
                out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL']
                if not grp or not out:
                    continue
                c = EYE_COLORS.get(self.name)          # chars.py meant to set these but missed the 'high-poly' eyes
                if c:
                    grp[0].inputs['IrisMinorColor'].default_value = (*c, 1)
                    grp[0].inputs['IrisMajorColor'].default_value = (c[0] * 0.6, c[1] * 0.6, c[2] * 0.6, 1)
                lp = nt.nodes.new('ShaderNodeLightPath')
                tr = nt.nodes.new('ShaderNodeBsdfTransparent')
                mix = nt.nodes.new('ShaderNodeMixShader')
                nt.links.new(lp.outputs['Is Shadow Ray'], mix.inputs['Fac'])
                nt.links.new(grp[0].outputs[0], mix.inputs[1])
                nt.links.new(tr.outputs[0], mix.inputs[2])
                nt.links.new(mix.outputs[0], out[0].inputs['Surface'])
                m['eye_fixed'] = 1

    def subdiv(self, level):
        for o in self.meshes:
            for m in o.modifiers:
                if m.type == 'SUBSURF':
                    m.levels = min(level, 1)
                    m.render_levels = level

    def place(self, loc, rot_z=0.0):
        self.arm.location = Vector(loc)
        self.arm.rotation_euler = (0, 0, math.radians(rot_z))

    def mesh(self, part):
        for o in self.meshes:
            if part in o.name:
                return o

    def hide(self, part, hidden=True):
        o = self.mesh(part)
        if o:
            o.hide_render = hidden
            o.hide_viewport = hidden

    # --- animation
    def motion(self, frames, layers, **kw):
        return rt.apply(self.arm, frames, layers, name=f'{self.name}_act', **kw)

    def bone_world(self, bone, frame=None):
        if frame is not None:
            bpy.context.scene.frame_set(frame)
        pb = self.arm.pose.bones[bone]
        return self.arm.matrix_world @ pb.matrix

    def head_point(self, frame=None, fwd=0.0, up=0.06):
        M = self.bone_world('head', frame)
        return M @ Vector((0, up / max(1e-6, self.arm.scale.x), 0)) + (self.arm.matrix_world.to_3x3() @ Vector((0, -fwd, 0)))

    def eyes_point(self, frame=None):
        """World midpoint between the eyeballs (the real focus point for close-ups)."""
        if frame is not None:
            bpy.context.scene.frame_set(frame)
        pb = self.arm.pose.bones
        return (self.arm.matrix_world @ ((pb['eye.L'].head + pb['eye.R'].head) / 2))

    # --- face (ARKit shape keys on body and child meshes)
    def face(self, frame, interp='BEZIER', **vals):
        for o in self.meshes:
            sk = o.data.shape_keys
            if not sk:
                continue
            kb = sk.key_blocks
            for k, v in vals.items():
                if k in kb:
                    kb[k].value = v
                    kb[k].keyframe_insert('value', frame=frame)

    def face_seq(self, keys):
        """keys: [(frame, {shape: value})] ; unspecified shapes keep previous keys."""
        for fr, vals in keys:
            self.face(fr, **vals)

    def blinks(self, f0, f1, seed=0, gap=(2.2, 4.2), skip=()):
        rnd = random.Random(seed)
        t = f0 + rnd.uniform(0.2, 1.2) * FPS
        while t < f1 - 6:
            fr = int(t)
            if not any(a <= fr <= b for a, b in skip):
                self.face(fr - 1, eyeBlinkLeft=0, eyeBlinkRight=0)
                self.face(fr + 2, eyeBlinkLeft=1, eyeBlinkRight=1)
                self.face(fr + 3, eyeBlinkLeft=1, eyeBlinkRight=1)
                self.face(fr + 6, eyeBlinkLeft=0, eyeBlinkRight=0)
            t += rnd.uniform(*gap) * FPS

    def eyes_at(self, target, influence=1.0):
        """Eyes follow an object (Damped Track on eye bones)."""
        for s in ('L', 'R'):
            pb = self.arm.pose.bones[f'eye.{s}']
            c = pb.constraints.new('DAMPED_TRACK')
            c.target = target
            c.track_axis = 'TRACK_Y'
            c.influence = influence
        return target

    def head_at(self, target, influence=0.5, bone='head'):
        pb = self.arm.pose.bones[bone]
        c = pb.constraints.new('DAMPED_TRACK')
        c.target = target
        c.track_axis = 'TRACK_Y'
        c.influence = influence
        return c


def empty(name, loc, size=0.05):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = size
    bpy.context.scene.collection.objects.link(e)
    e.location = Vector(loc)
    return e


def parent_keep(child, parent, bone=None):
    bpy.context.view_layer.update()          # a new object's matrix_world is stale until the depsgraph runs
    mw = child.matrix_world.copy()
    child.parent = parent
    if bone:
        child.parent_type = 'BONE'
        child.parent_bone = bone
    bpy.context.view_layer.update()
    child.matrix_world = mw


def child_of(obj, arm, bone, frames_on=None):
    """Child Of constraint to a bone, optionally only between frames (influence keys)."""
    c = obj.constraints.new('CHILD_OF')
    c.target = arm
    c.subtarget = bone
    bpy.context.view_layer.update()
    c.inverse_matrix = (arm.matrix_world @ arm.pose.bones[bone].matrix).inverted()
    return c


# ---------------------------------------------------------------- output
def render_frames(sc, out_dir, frames, skip_existing=True):
    """Render frames to out_dir/####.png. Each frame is written to a temp name and renamed when
    complete, so an interrupted render never leaves a broken frame (safe to resume)."""
    os.makedirs(out_dir, exist_ok=True)
    for f in frames:
        p = f'{out_dir}/{f:04d}.png'
        if skip_existing and os.path.exists(p) and os.path.getsize(p) > 0:
            continue
        tmp = f'{out_dir}/_tmp_{f:04d}.png'
        sc.frame_set(f)
        sc.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        os.replace(tmp, p)
