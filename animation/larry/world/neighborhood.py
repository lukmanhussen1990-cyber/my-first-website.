"""The new world (December 2026), built to look like the user's reference video: a sunny suburb of two-storey
clapboard houses with white trim, porches and red front doors, white picket fences, deep 3D lawns, round stylised
trees, concrete sidewalks and a soft cloudy sky; at night a moonlit sky, porch lamps, street lamps and lit windows.
Poly Haven CC0 assets (cached in /opt/polyhaven): the sky HDRIs, grass clumps, shrubs, street props, siding texture.

Layout (same axes as every set in the series): the road runs along X (y -10..-3), sidewalk y -3..-1.3, your lawn up
to your house front at y = HOUSE_Y; your house is centred on x = 0, neighbours at x = +-STEP; houses across the road
face +Y with fronts at y = -13.4. Use: import world.neighborhood as nb; nb.street(night=False, grass=(x0, y0, x1, y1))."""
import bpy, bmesh, math, os, random
from mathutils import Vector
import lib, polyhaven
from lib import empty, mat_flat, mat_tex, box, plane, cylinder, sun, area, point

HOUSE_Y = 4.0                 # front wall of the houses on your side
STEP = 13.0                   # house spacing along the street
ROAD_Y = (-10.0, -3.0)
WALK_Y = (-3.0, -1.3)
FLOOR_H = 2.8
DOOR = (0.95, 2.15)           # front door width, height
_CACHE = {}


def _mat(key, make):
    m = _CACHE.get(key)
    if m is None or m.name not in bpy.data.materials:
        m = make()
        _CACHE[key] = m
    return m


# ============================================================================ sky and light
def sky(night=False, strength=None, rot_z=30.0):
    """Cloudy daytime sky (or a moonlit one) as world light, plus a soft sun / moon key."""
    sc = lib.scene()
    w = bpy.data.worlds.new("world"); sc.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes["Background"]
    hdr = "qwantani_moonrise_puresky" if night else "kloofendal_48d_partly_cloudy_puresky"
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(polyhaven.hdri(hdr, "2k"), check_existing=True)
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot_z))
    nt.links.new(tc.outputs["Generated"], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0])
    if night:
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0; mix.inputs[7].default_value = (0.35, 0.42, 0.8, 1)
        nt.links.new(env.outputs[0], mix.inputs[6]); nt.links.new(mix.outputs[2], bg.inputs[0])
    else:
        nt.links.new(env.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = strength if strength is not None else (0.22 if night else 1.0)
    if night:
        sun(energy=0.5, rot=(55, 0, -140), color=(0.55, 0.65, 1.0), angle=4.0)
    else:
        sun(energy=3.2, rot=(52, 0, 150), color=(1.0, 0.95, 0.88), angle=4.0)
    return w


# ============================================================================ materials
def siding_mat(tint=(0.95, 0.95, 0.93), key="siding"):
    """Horizontal clapboard (Poly Haven white_planks_clean turned sideways, ~0.2 m boards)."""
    return _mat(f"{key}{tint}", lambda: mat_tex(f"nb_{key}", "white_planks_clean", scale=0.31, tint=tint, rot=90.0,
                                                 normal_strength=1.6))


def trim_mat():
    return _mat("trim", lambda: mat_flat("nb_trim", (0.9, 0.9, 0.88), rough=0.45))


def glass_mat(lit=False):
    if lit:
        return _mat("glass_lit", lambda: mat_flat("nb_glasslit", (0.9, 0.75, 0.5), emit=(1.0, 0.78, 0.45),
                                                  emit_strength=2.2, rough=0.3))
    return _mat("glass", lambda: mat_flat("nb_glass", (0.035, 0.045, 0.06), rough=0.06))


def door_mat(rgb=(0.5, 0.05, 0.04)):
    return _mat(f"door{rgb}", lambda: mat_flat("nb_door", rgb, rough=0.35))


def _procedural(name, base, joint, scale, mortar=0.02, rough=0.85, bump=0.25, noise_amt=0.15, offset=0.5):
    """Brick-texture driven material: shingles, sidewalk slabs (rows / joints), with bump and colour noise."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.offset = offset
    br.inputs["Color1"].default_value = (*base, 1)
    br.inputs["Color2"].default_value = (*[c * 0.85 for c in base], 1)
    br.inputs["Mortar"].default_value = (*joint, 1)
    br.inputs["Scale"].default_value = scale
    br.inputs["Mortar Size"].default_value = mortar
    br.inputs["Brick Width"].default_value = 0.5
    br.inputs["Row Height"].default_value = 0.25
    nt.links.new(tc.outputs["UV"], br.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 40.0
    nt.links.new(tc.outputs["UV"], nz.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = noise_amt
    nt.links.new(br.outputs["Color"], mix.inputs[6]); nt.links.new(nz.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
    nt.links.new(br.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = rough
    return m


def shingle_mat():
    return _mat("shingles", lambda: _procedural("nb_shingles", (0.16, 0.16, 0.18), (0.05, 0.05, 0.06), 2.2,
                                                mortar=0.015, bump=0.5, noise_amt=0.25))


def walk_mat():
    m = _mat("walk", lambda: _procedural("nb_walk", (0.42, 0.42, 0.41), (0.24, 0.24, 0.23), 0.33, mortar=0.006,
                                         rough=0.9, bump=0.3, noise_amt=0.2, offset=0.0))
    return m


def lawn_base_mat():
    return _mat("lawnbase", lambda: mat_tex("nb_lawnbase", "grass_ground", scale=0.6, tint=(0.55, 0.75, 0.4)))


def road_mat():
    return _mat("road", lambda: mat_tex("nb_road", "asphalt_02", scale=0.3, tint=(0.48, 0.48, 0.5)))


def curb_mat():
    return _mat("curb", lambda: mat_flat("nb_curb", (0.7, 0.7, 0.68), rough=0.9))


def concrete_mat():
    return _mat("concrete", lambda: mat_tex("nb_concrete", "concrete_floor_02", scale=0.8, tint=(0.95, 0.95, 0.92)))


def fence_white_mat():
    return _mat("fencewhite", lambda: mat_flat("nb_fencewhite", (0.92, 0.92, 0.9), rough=0.5))


def wood_fence_mat():
    return _mat("woodfence", lambda: mat_tex("nb_woodfence", "wood_planks_grey", scale=0.5, tint=(0.95, 0.8, 0.62), rot=90.0))


def leaf_mat(k=0):
    def make():
        m = bpy.data.materials.new(f"nb_leaf{k}"); m.use_nodes = True
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0; nz.inputs["Detail"].default_value = 6.0
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        g = [(0.03, 0.12, 0.025), (0.05, 0.16, 0.03), (0.04, 0.14, 0.035)][k % 3]
        ramp.color_ramp.elements[0].color = (*[c * 0.6 for c in g], 1)
        ramp.color_ramp.elements[1].color = (*[c * 1.6 for c in g], 1)
        nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"]); nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6
        nz2 = nt.nodes.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 25.0
        nt.links.new(tc.outputs["Object"], nz2.inputs["Vector"])
        nt.links.new(nz2.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
        b.inputs["Roughness"].default_value = 0.8
        return m
    return _mat(f"leaf{k}", make)


# ============================================================================ grass
def grass_protos():
    """A hidden collection of Poly Haven grass clumps (tall and small clumps, lowest LOD) for instancing."""
    col = bpy.data.collections.get("nb_grass_protos")
    if col is not None:
        return col
    col = bpy.data.collections.new("nb_grass_protos")
    path = polyhaven.model("grass_medium_01")
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if "small" in n and n.endswith("LOD2")]
    for o in dst.objects:
        if o is not None:
            o.location = (0, 0, 0); o.rotation_euler = (0, 0, 0)
            col.objects.link(o)
    for o in col.objects:
        for m in o.data.materials:
            b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m and m.use_nodes else None
            if b is not None and "Subsurface Weight" in b.inputs:
                b.inputs["Subsurface Weight"].default_value = 0.0
    return col


def _enabled_out(node, typ):
    return next(o for o in node.outputs if o.enabled and o.type == typ)


def blade_obj():
    """One grass blade (3 tris, gently bent), UV v = height, for instancing; kept out of the scene."""
    o = bpy.data.objects.get("nb_blade")
    if o is not None:
        return o
    verts = [(-0.0055, 0, 0), (0.0055, 0, 0), (-0.0038, 0.006, 0.065), (0.0038, 0.006, 0.065), (0.0, 0.022, 0.15)]
    me = bpy.data.meshes.new("nb_blade"); me.from_pydata(verts, [], [(0, 1, 3, 2), (2, 3, 4)]); me.update()
    uv = me.uv_layers.new()
    for poly in me.polygons:
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (v.x * 10 + 0.5, v.z / 0.15)
    me.materials.append(blade_mat())
    o = bpy.data.objects.new("nb_blade", me)
    return o


def blade_mat():
    def make():
        m = bpy.data.materials.new("nb_blade"); m.use_nodes = True
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["UV"], sep.inputs[0])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (0.018, 0.05, 0.01, 1)
        ramp.color_ramp.elements[1].position = 1.0; ramp.color_ramp.elements[1].color = (0.2, 0.42, 0.06, 1)
        mid = ramp.color_ramp.elements.new(0.55); mid.color = (0.075, 0.2, 0.025, 1)
        nt.links.new(sep.outputs["Y"], ramp.inputs["Fac"])
        oi = nt.nodes.new("ShaderNodeObjectInfo")
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 0.75; mr.inputs["To Max"].default_value = 1.25
        nt.links.new(oi.outputs["Random"], mr.inputs["Value"])
        nt.links.new(ramp.outputs["Color"], hsv.inputs["Color"]); nt.links.new(mr.outputs["Result"], hsv.inputs["Value"])
        mh = nt.nodes.new("ShaderNodeMapRange"); mh.inputs["To Min"].default_value = 0.47; mh.inputs["To Max"].default_value = 0.53
        nt.links.new(oi.outputs["Random"], mh.inputs["Value"]); nt.links.new(mh.outputs["Result"], hsv.inputs["Hue"])
        nt.links.new(hsv.outputs["Color"], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = 0.55
        return m
    return _mat("blade", make)


def grass(name, rect, density=7000.0, seed=0, scale=(0.85, 1.6), z=0.0):
    """A lawn patch with real 3D grass blades (instanced by geometry nodes): rect = (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = rect
    pl = plane(name, (x1 - x0, y1 - y0), ((x0 + x1) / 2, (y0 + y1) / 2, z), lawn_base_mat(), uv_scale=1.0)
    ng = bpy.data.node_groups.new(f"{name}_gn", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = ng.nodes; L = ng.links
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
    dist = N.new("GeometryNodeDistributePointsOnFaces")
    dist.inputs["Density"].default_value = density; dist.inputs["Seed"].default_value = seed
    oi = N.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = blade_obj()
    iop = N.new("GeometryNodeInstanceOnPoints")
    rr = N.new("FunctionNodeRandomValue"); rr.data_type = "FLOAT_VECTOR"
    rr.inputs["Min"].default_value = (-0.3, -0.3, 0); rr.inputs["Max"].default_value = (0.3, 0.3, 6.283); rr.inputs["Seed"].default_value = seed + 1
    rs = N.new("FunctionNodeRandomValue"); rs.data_type = "FLOAT"
    fl_in = [i for i in rs.inputs if i.enabled and i.type == "VALUE"]
    fl_in[0].default_value, fl_in[1].default_value = scale
    rs.inputs["Seed"].default_value = seed + 2
    join = N.new("GeometryNodeJoinGeometry")
    L.new(gi.outputs[0], dist.inputs["Mesh"])
    L.new(dist.outputs["Points"], iop.inputs["Points"])
    L.new(oi.outputs["Geometry"], iop.inputs["Instance"])
    L.new(_enabled_out(rr, "VECTOR"), iop.inputs["Rotation"])
    L.new(_enabled_out(rs, "VALUE"), iop.inputs["Scale"])
    L.new(iop.outputs["Instances"], join.inputs[0])
    L.new(gi.outputs[0], join.inputs[0])
    L.new(join.outputs[0], go.inputs[0])
    md = pl.modifiers.new("grass", "NODES"); md.node_group = ng
    return pl


# ============================================================================ trees, shrubs, props
def tree(loc, height=5.5, seed=0, shape="round"):
    """Stylised tree like the reference: thin trunk and a canopy of 2-3 lumpy, softly shaded blobs."""
    r = random.Random(seed)
    x, y, z = loc
    root = empty(f"nb_tree{seed}", (x, y, z))
    bark = _mat("bark", lambda: mat_flat("nb_bark", (0.22, 0.14, 0.08), rough=0.9))
    th = height * 0.45
    cylinder(f"nb_trunk{seed}", 0.11 * height / 5.5, th, (0, 0, th / 2), bark, verts=12).parent = root
    blobs = [(0.0, 0.0, height * 0.62, height * 0.27), (0.12, 0.05, height * 0.84, height * 0.22)] if shape == "round" else \
        [(0.0, 0.0, height * (0.5 + 0.13 * k), height * (0.24 - 0.04 * k)) for k in range(4)]
    for k, (bx, by, bz, br) in enumerate(blobs):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=br, location=(0, 0, 0))
        o = bpy.context.object; o.name = f"nb_canopy{seed}_{k}"
        tex = bpy.data.textures.new(f"nb_lump{seed}_{k}", "CLOUDS"); tex.noise_scale = br * 0.7
        dm = o.modifiers.new("lumps", "DISPLACE"); dm.texture = tex; dm.strength = br * 0.28; dm.mid_level = 0.5
        o.data.materials.append(leaf_mat(seed)); bpy.ops.object.shade_smooth()
        o.parent = root; o.location = (bx + r.uniform(-0.1, 0.1), by + r.uniform(-0.1, 0.1), bz)
        o.scale = (1.0, 1.0, 0.92)
    return root


def shrub(loc, k=0, scale=1.0, rot_z=0.0):
    """Round stylised bush (two lumpy blobs), cheap to render."""
    x, y, z = loc
    root = empty(f"nb_bush{len(bpy.data.objects)}", (x, y, z))
    r = random.Random(k * 7 + int(x * 10))
    for j in range(2):
        rad = 0.38 * scale * r.uniform(0.85, 1.15)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=rad, location=(0, 0, 0))
        o = bpy.context.object
        tex = bpy.data.textures.new(f"nb_bushlump{len(bpy.data.textures)}", "CLOUDS"); tex.noise_scale = rad * 0.6
        dm = o.modifiers.new("lumps", "DISPLACE"); dm.texture = tex; dm.strength = rad * 0.3; dm.mid_level = 0.5
        o.data.materials.append(leaf_mat(k + j)); bpy.ops.object.shade_smooth()
        o.parent = root; o.location = (j * 0.35 * scale - 0.15, r.uniform(-0.1, 0.1), rad * 0.8); o.scale = (1.1, 1.0, 0.85)
    return root


# ============================================================================ houses
def _win(parent, name, x, z, w=1.05, h=1.35, lit=False, face_y=0.0, out=-1.0):
    """Window on a wall facing -Y (out = -1) at local x, sill height z: white trim, mullions, dark glass, sill."""
    t = trim_mat()
    fy = face_y + out * 0.045
    plane(f"{name}_glass", (w, h), (x, face_y + out * 0.012, z + h / 2), glass_mat(lit), rot=(90, 0, 0)).parent = parent
    for nm, sz, lc in (("t", (w + 0.2, 0.08, 0.1), (x, fy, z + h + 0.05)), ("b", (w + 0.26, 0.12, 0.07), (x, fy - 0.02, z - 0.035)),
                       ("l", (0.1, 0.08, h), (x - w / 2 - 0.05, fy, z + h / 2)), ("r", (0.1, 0.08, h), (x + w / 2 + 0.05, fy, z + h / 2)),
                       ("m", (w, 0.05, 0.05), (x, fy, z + h * 0.55)), ("v", (0.05, 0.05, h), (x, fy, z + h / 2))):
        box(f"{name}_{nm}", sz, lc, t).parent = parent


def house(cx, front_y, w=8.0, d=9.0, floors=2, siding=(0.95, 0.95, 0.93), door_x=-1.6, facing=0.0, gable="side",
          night=False, lit=(), door_rgb=(0.5, 0.05, 0.04), name="nbh", porch=True):
    """Clapboard house facing -Y (turned by `facing`), front wall at local y = 0: foundation, siding, white corner
    boards and fascia, a gable roof (ridge along the front for gable="side", or a front gable), windows on both
    floors, a red front door with a porch roof on posts and a lamp. lit = indices of windows lit at night.
    Returns the root empty."""
    root = empty(name, (cx, front_y, 0.0)); root.rotation_euler = (0, 0, math.radians(facing))
    H = floors * FLOOR_H
    fz = 0.35
    box(f"{name}_found", (w + 0.08, d + 0.08, fz), (0, d / 2, fz / 2), concrete_mat()).parent = root
    box(f"{name}_walls", (w, d, H), (0, d / 2, fz + H / 2), siding_mat(siding, key=name), uv_scale=1.0).parent = root
    t = trim_mat()
    for sx in (-1, 1):
        for sy in (0, 1):
            box(f"{name}_corner{sx}{sy}", (0.14, 0.14, H), (sx * w / 2, sy * d, fz + H / 2), t).parent = root
    top = fz + H
    pitch = 32.0
    over = 0.35
    sh = shingle_mat()
    if gable == "side":                                                    # ridge parallel to the street
        half = d / 2 + over
        rise = (d / 2) * math.tan(math.radians(pitch))
        slope = math.hypot(half, rise * half / (d / 2))
        zc = top + (rise - over * math.tan(math.radians(pitch))) / 2 + 0.07
        for s in (-1, 1):
            rb = box(f"{name}_roof{s}", (w + 2 * over, slope, 0.12), (0, d / 2 + s * half / 2, zc), sh, uv_scale=1.0)
            rb.rotation_euler = (math.radians(-s * pitch), 0, 0); rb.parent = root
        me = bpy.data.meshes.new(f"{name}_gablemesh")
        vs = [(-w / 2, 0, top), (-w / 2, d, top), (-w / 2, d / 2, top + rise), (w / 2, 0, top), (w / 2, d, top), (w / 2, d / 2, top + rise)]
        me.from_pydata(vs, [], [(0, 1, 2), (5, 4, 3)]); me.update()
        gob = bpy.data.objects.new(f"{name}_gables", me); lib.scene().collection.objects.link(gob)
        lib._cube_uv(gob, 1.0); gob.data.materials.append(siding_mat(siding, key=name)); gob.parent = root
        ez = top - over * math.tan(math.radians(pitch))
        box(f"{name}_fascia", (w + 2 * over, 0.05, 0.2), (0, -over + 0.03, ez - 0.02), t).parent = root
        box(f"{name}_gutter", (w + 2 * over, 0.12, 0.1), (0, -over - 0.03, ez - 0.1), t).parent = root
    else:                                                                  # front gable
        half = w / 2 + over
        rise = (w / 2) * math.tan(math.radians(pitch))
        slope = math.hypot(half, rise * half / (w / 2))
        zc = top + (rise - over * math.tan(math.radians(pitch))) / 2 + 0.07
        for s in (-1, 1):
            rb = box(f"{name}_roof{s}", (slope, d + 2 * over, 0.12), (s * half / 2, d / 2, zc), sh, uv_scale=1.0)
            rb.rotation_euler = (0, math.radians(s * pitch), 0); rb.parent = root
        me = bpy.data.meshes.new(f"{name}_gablemesh")
        vs = [(-w / 2, 0, top), (w / 2, 0, top), (0, 0, top + rise), (-w / 2, d, top), (w / 2, d, top), (0, d, top + rise)]
        me.from_pydata(vs, [], [(0, 1, 2), (5, 4, 3)]); me.update()
        gob = bpy.data.objects.new(f"{name}_gables", me); lib.scene().collection.objects.link(gob)
        lib._cube_uv(gob, 1.0); gob.data.materials.append(siding_mat(siding, key=name)); gob.parent = root
        _win(root, f"{name}_atticwin", 0.0, top + rise * 0.25, w=0.8, h=0.9, lit=night and 99 in lit)
    # windows
    k = 0
    xs_up = [-w * 0.3, 0.0, w * 0.3] if w >= 7.5 else [-w * 0.25, w * 0.25]
    for x in xs_up:                                                        # upstairs
        _win(root, f"{name}_w{k}", x, fz + FLOOR_H + 0.75, lit=night and k in lit); k += 1
    for x in (w * 0.18, w * 0.36) if door_x < 0 else (-w * 0.18, -w * 0.36):
        _win(root, f"{name}_w{k}", x, fz + 0.85, w=1.2, h=1.45, lit=night and k in lit); k += 1
    for s in (-1, 1):                                                      # side windows
        side = empty(f"{name}_side{s}", (s * w / 2, d * 0.45, 0)); side.parent = root
        side.rotation_euler = (0, 0, math.radians(s * 90))
        _win(side, f"{name}_sw{s}a", 0.0, fz + 0.85, w=1.0, h=1.35, lit=night and (10 + s) in lit)
        _win(side, f"{name}_sw{s}b", 0.0, fz + FLOOR_H + 0.75, w=1.0, h=1.3)
    # front door, step, porch, lamp
    dw, dh = DOOR
    dz = fz
    box(f"{name}_door", (dw, 0.06, dh), (door_x, -0.03, dz + dh / 2), door_mat(door_rgb), bevel=0.01).parent = root
    plane(f"{name}_doorwin", (0.42, 0.5), (door_x, -0.065, dz + dh * 0.72), glass_mat(night), rot=(90, 0, 0)).parent = root
    for nm, sz, lc in (("t", (dw + 0.26, 0.09, 0.13), (door_x, -0.05, dz + dh + 0.065)), ("l", (0.13, 0.09, dh), (door_x - dw / 2 - 0.065, -0.05, dz + dh / 2)),
                       ("r", (0.13, 0.09, dh), (door_x + dw / 2 + 0.065, -0.05, dz + dh / 2))):
        box(f"{name}_doorframe{nm}", sz, lc, t).parent = root
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.035, location=(door_x + dw * 0.36, -0.08, dz + 1.0))
    kn = bpy.context.object; kn.data.materials.append(_mat("brass", lambda: mat_flat("nb_brass", (0.8, 0.62, 0.25), metal=1.0, rough=0.25))); kn.parent = root
    if porch:
        pw, pd = dw + 1.9, 1.7
        box(f"{name}_porch", (pw, pd, fz), (door_x, -pd / 2, fz / 2), concrete_mat()).parent = root
        box(f"{name}_step", (pw * 0.6, 0.35, fz * 0.5), (door_x, -pd - 0.17, fz * 0.25), concrete_mat()).parent = root
        pr = box(f"{name}_porchroof", (pw + 0.3, pd + 0.35, 0.1), (door_x, -pd / 2 + 0.05, fz + dh + 0.55), sh, uv_scale=1.0)
        pr.rotation_euler = (math.radians(-9), 0, 0); pr.parent = root
        box(f"{name}_porchfascia", (pw + 0.3, 0.06, 0.16), (door_x, -pd - 0.1, fz + dh + 0.36), t).parent = root
        for s in (-1, 1):
            box(f"{name}_post{s}", (0.13, 0.13, dh + 0.3), (door_x + s * (pw / 2 - 0.1), -pd + 0.12, fz + (dh + 0.3) / 2), t).parent = root
    lampx = door_x + dw / 2 + 0.38
    box(f"{name}_lampbox", (0.14, 0.12, 0.26), (lampx, -0.08, dz + 1.75), _mat("lampframe", lambda: mat_flat("nb_lampframe", (0.05, 0.05, 0.05), metal=0.5)), bevel=0.01).parent = root
    lg = box(f"{name}_lampglass", (0.1, 0.13, 0.18), (lampx, -0.08, dz + 1.75), _mat("lampglass", lambda: mat_flat("nb_lampglass", (1, 0.9, 0.7), emit=(1.0, 0.8, 0.5), emit_strength=4.0)))
    lg.parent = root
    if night:
        pl = point(f"{name}_lamplight", (0, 0, 0), energy=60, color=(1.0, 0.78, 0.5), radius=0.1, shadow=True)
        pl.parent = root; pl.location = (lampx, -0.35, dz + 1.75)
    return root


# ============================================================================ fences, street
def picket_fence(p0, p1, h=0.95, name="nbpicket"):
    """White picket fence from p0 to p1 (ground points): pickets every 0.16 m with pointed tops, two rails."""
    p0, p1 = Vector((p0[0], p0[1], 0)), Vector((p1[0], p1[1], 0))
    d = p1 - p0; L = d.length; ang = math.degrees(math.atan2(d.y, d.x))
    root = empty(name, p0); root.rotation_euler = (0, 0, math.radians(ang))
    m = fence_white_mat()
    for k in range(int(L / 0.16) + 1):
        x = k * 0.16
        box(f"{name}_p{k}", (0.08, 0.025, h - 0.06), (x, 0, (h - 0.06) / 2), m).parent = root
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.055, depth=0.08, location=(x, 0, h - 0.02), rotation=(0, 0, math.radians(45)))
        c = bpy.context.object; c.scale = (1, 0.45, 1); c.data.materials.append(m); c.parent = root
    for z in (0.25, h - 0.25):
        box(f"{name}_rail{z}", (L, 0.03, 0.07), (L / 2, 0.03, z), m).parent = root
    for k in range(int(L / 2.0) + 1):
        box(f"{name}_post{k}", (0.1, 0.1, h + 0.05), (min(L, k * 2.0), 0.0, (h + 0.05) / 2), m).parent = root
    return root


def wood_fence(p0, p1, h=1.8, name="nbwood"):
    p0, p1 = Vector((p0[0], p0[1], 0)), Vector((p1[0], p1[1], 0))
    d = p1 - p0; L = d.length; ang = math.degrees(math.atan2(d.y, d.x))
    b = box(name, (L, 0.05, h), (0, 0, 0), wood_fence_mat(), uv_scale=1.0)
    b.location = (p0 + p1) / 2 + Vector((0, 0, h / 2)); b.rotation_euler = (0, 0, math.radians(ang))
    return b


def street(night=False, grass=(-7.0, -1.3, 7.0, 3.6), grass_density=7000.0, across=True, props=True, lit=(1, 3, 4)):
    """The whole street. grass: the lawn rect that gets real 3D grass (keep it to what the camera sees - the rest
    of the lawns are the soil-and-grass texture)."""
    sky(night=night)
    plane("nb_ground", (240, 160), (0, 30, -0.01), lawn_base_mat(), uv_scale=1.0)
    plane("nb_road", (300, ROAD_Y[1] - ROAD_Y[0]), (0, sum(ROAD_Y) / 2, 0.004), road_mat(), uv_scale=1.0)
    stripe = _mat("stripe", lambda: mat_flat("nb_stripe", (0.85, 0.7, 0.2), rough=0.6))
    for k in range(-30, 31):
        plane(f"nb_stripe{k}", (2.2, 0.12), (k * 5.0, sum(ROAD_Y) / 2, 0.006), stripe)
    for y in (ROAD_Y[1], ROAD_Y[0]):
        box(f"nb_curb{y}", (300, 0.18, 0.14), (0, y + (0.09 if y == ROAD_Y[1] else -0.09), 0.07), curb_mat())
    plane("nb_walk", (300, WALK_Y[1] - WALK_Y[0]), (0, sum(WALK_Y) / 2, 0.02), walk_mat(), uv_scale=1.0)
    plane("nb_walk_across", (300, 1.7), (0, ROAD_Y[0] - 1.05, 0.02), walk_mat(), uv_scale=1.0)
    if grass:                                                              # keep the front path (x -1.6 +- 0.65) clear
        gx0, gy0, gx1, gy1 = grass
        px0, px1 = -1.6 - 0.68, -1.6 + 0.68
        parts = [(gx0, gy0, min(gx1, px0), gy1), (max(gx0, px1), gy0, gx1, gy1)]
        for k, r in enumerate(parts):
            if r[2] - r[0] > 0.05 and r[3] - r[1] > 0.05:
                globals()["grass"](f"nb_lawn{k}", r, density=grass_density, seed=k, z=0.012)
    # your side: your house in the middle, neighbours either side
    tints = [(0.95, 0.95, 0.93), (0.78, 0.86, 0.95), (0.93, 0.9, 0.82), (0.86, 0.88, 0.9), (0.95, 0.95, 0.93)]
    for i, x in enumerate((-2 * STEP, -STEP, 0.0, STEP, 2 * STEP)):
        house(x, HOUSE_Y, siding=tints[i], door_x=-1.6 if i % 2 == 0 else 1.6, gable="side" if i != 3 else "front",
              night=night, lit=lit if i == 2 else (0, 2), name=f"nbh{i}")
        plane(f"nb_path{i}", (1.3, HOUSE_Y - WALK_Y[1] - 1.9), (x + (-1.6 if i % 2 == 0 else 1.6), (WALK_Y[1] + HOUSE_Y - 1.9) / 2, 0.022), walk_mat(), uv_scale=1.0)
        if i < 4:
            picket_fence((x + STEP / 2, WALK_Y[1] + 0.25), (x + STEP / 2, HOUSE_Y + 0.5), name=f"nb_pk{i}")
        wood_fence((x - STEP / 2, HOUSE_Y + 9.6), (x + STEP / 2, HOUSE_Y + 9.6), name=f"nb_wf{i}")
    if across:
        for i, x in enumerate((-1.5 * STEP, -0.5 * STEP, 0.5 * STEP, 1.5 * STEP)):
            house(x, ROAD_Y[0] - 3.4, siding=tints[(i + 2) % 5], door_x=1.6 if i % 2 else -1.6, facing=180.0,
                  gable="front" if i % 2 else "side", night=night, lit=(1,), name=f"nbx{i}")
    # trees and shrubs
    for k, (x, y, h, sh) in enumerate(((-5.4, 1.4, 5.8, "round"), (6.6, 2.6, 6.2, "round"), (-STEP - 5.0, 1.0, 5.4, "tall"),
                                       (STEP + 5.2, 1.6, 6.0, "round"), (-8.5, -14.5, 6.0, "round"), (9.0, -15.0, 5.5, "tall"))):
        tree((x, y, 0), height=h, seed=k, shape=sh)
    if props:
        for i, x in enumerate((-STEP, 0.0, STEP)):
            for j, dx in enumerate((-3.2, 0.2, 2.6)):
                shrub((x + dx, HOUSE_Y - 0.55, 0), k=i + j, scale=0.9, rot_z=37 * (i + j))
        lib.model("fire_hydrant", (8.5, WALK_Y[0] + 0.45, 0.02), rot_z=0, name="nb_hydrant")
        for i, x in enumerate((-9.0, 9.0)):
            lp = lib.model("street_lamp_02", (x, WALK_Y[0] + 0.3, 0.02), rot_z=90, name=f"nb_lamp{i}")
            if night:
                point(f"nb_lamplight{i}", (x, WALK_Y[0] - 0.4, 5.2), energy=900, color=(1.0, 0.82, 0.55), radius=0.25, shadow=True)
    if night:
        area("nb_moonfill", (-6, -8, 8), (0, 2, 1), energy=300, size=8, color=(0.45, 0.55, 1.0))
    return {"house_y": HOUSE_Y}
