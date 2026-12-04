"""Getaway sets (episode 26 "Photobomb", December 2026), in the soft clean look of the user's reference video.
beach(): white sand, palms, a striped parasol and a towel, a turquoise sea with gentle moving waves and a lapping foam
line, out to a hazy horizon under a clear sky. summit(): a rocky mountain top (a flat ledge to stand on, boulders, a
cairn with a little flag) above a range of hazy blue peaks with snow caps. island(): a tiny desert island (a sand dome,
three palms) alone in an endless sea - shallow turquoise round it fading to deep blue, a soft haze at the horizon.
Props: palm(), parasol(), towel(), flamingo() (the inflatable pink flamingo ring) and its pop(), seaplane(),
tripod() (a phone on a little tripod), splash().
Axes as everywhere in the series: the camera usually looks +Y. Beach: the sea at +Y, the water line at y = SHORE,
sea level SEA_Z (the sand you stand on is z = 0; beach_z(y) is the sand/seabed height). Island: centred on the origin,
the flat top at z = ISLAND_TOP (island_z(r)), sea level 0. Summit: you stand on the ledge round the origin at z = 0."""
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix
import lib, polyhaven
from lib import empty, mat_flat, box, plane, cylinder, sun, area, point, key_loc, key_rot, key_scale
import neighborhood as nb

SHORE, SEA_Z = 9.0, -0.35                 # beach: the water line (y) and sea level
ISLAND_TOP, ISLAND_R = 0.7, 12.5          # island: height of the flat top, radius at the water line
CLEAR, CLOUDY = "kloofendal_43d_clear_puresky", "kloofendal_48d_partly_cloudy_puresky"
HAZE = {CLEAR: (0.6, 0.64, 0.7), CLOUDY: (0.41, 0.44, 0.53)}     # each sky's colour at the horizon (strength 1)


def _smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


# ============================================================================ sky
def sky(hdr=CLEAR, strength=1.0, rot_z=0.0, sun_rot=(48, 0, 160), sun_energy=3.4):
    """An HDRI sky (2k where cached) and a warm sun key."""
    sc = lib.scene()
    w = bpy.data.worlds.new("world"); sc.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes["Background"]
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    res = "2k" if os.path.exists(f"/opt/polyhaven/hdris/{hdr}_2k.hdr") else "1k"
    env.image = bpy.data.images.load(polyhaven.hdri(hdr, res), check_existing=True)
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot_z))
    nt.links.new(tc.outputs["Generated"], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0])
    nt.links.new(env.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = strength
    sun(energy=sun_energy, rot=sun_rot, color=(1.0, 0.95, 0.86), angle=3.0)
    return w


def _time_value(nt, rate, name="time"):
    """A Value node that counts up `rate` per second (keyed linearly, extrapolated): animates noise W."""
    v = nt.nodes.new("ShaderNodeValue"); v.name = name
    v.outputs[0].default_value = 0.0
    v.outputs[0].keyframe_insert("default_value", frame=1)
    v.outputs[0].default_value = rate * 10.0
    v.outputs[0].keyframe_insert("default_value", frame=1 + 10 * lib.FPS)
    ad = nt.animation_data
    for fc in ad.action.fcurves:
        fc.extrapolation = "LINEAR"
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    return v


def _haze(nt, shader_out, color, dist, strength=1.0):
    """Mix a shader toward a flat sky colour with view distance (1 - exp(-d / dist)): far water and far peaks melt
    into the horizon, and the far edge of a big plane disappears."""
    cd = nt.nodes.new("ShaderNodeCameraData")
    dv = nt.nodes.new("ShaderNodeMath"); dv.operation = "DIVIDE"; dv.inputs[1].default_value = -dist
    ex = nt.nodes.new("ShaderNodeMath"); ex.operation = "EXPONENT"
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    nt.links.new(cd.outputs["View Distance"], dv.inputs[0]); nt.links.new(dv.outputs[0], ex.inputs[0])
    nt.links.new(ex.outputs[0], inv.inputs[1])
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (*color, 1); em.inputs[1].default_value = strength
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(inv.outputs[0], mx.inputs[0]); nt.links.new(shader_out, mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    nt.links.new(mx.outputs[0], out.inputs["Surface"])


# ============================================================================ materials
def sea_mat(key, mode="y", d0=0.0, d1=30.0, center=(0, 0), shallow=(0.02, 0.5, 0.55), deep=(0.005, 0.1, 0.24),
            haze=None, haze_dist=900.0, wave_scale=0.55, speed=0.18, bump=0.45):
    """Glossy sea: shallow turquoise near the shore (mode "y": distance past the line y = d0; "radial": distance from
    `center` past d0) fading to deep blue by d1; moving waves (4D noise bump, W counting up with time); optional haze
    toward the horizon colour."""
    def make():
        m = bpy.data.materials.new(f"vc_sea_{key}"); m.use_nodes = True
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        b.inputs["Roughness"].default_value = 0.05
        b.inputs["IOR"].default_value = 1.33
        b.inputs["Specular IOR Level"].default_value = 0.35
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
        if mode == "y":
            dist = sep.outputs["Y"]
        else:
            cxy = nt.nodes.new("ShaderNodeCombineXYZ"); nt.links.new(sep.outputs["X"], cxy.inputs[0])
            nt.links.new(sep.outputs["Y"], cxy.inputs[1])
            dm = nt.nodes.new("ShaderNodeVectorMath"); dm.operation = "DISTANCE"
            dm.inputs[1].default_value = (center[0], center[1], 0)
            nt.links.new(cxy.outputs[0], dm.inputs[0]); dist = dm.outputs["Value"]
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = d0; mr.inputs["From Max"].default_value = d1
        nt.links.new(dist, mr.inputs["Value"])
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
        mix.inputs[6].default_value = (*shallow, 1); mix.inputs[7].default_value = (*deep, 1)
        nt.links.new(mr.outputs[0], mix.inputs["Factor"]); nt.links.new(mix.outputs[2], b.inputs["Base Color"])
        tv = _time_value(nt, speed)
        bm_ = nt.nodes.new("ShaderNodeBump"); bm_.inputs["Strength"].default_value = bump; bm_.inputs["Distance"].default_value = 0.5
        prev = None
        for k, (sc_, amt) in enumerate(((wave_scale, 1.0), (wave_scale * 6.5, 0.25))):
            nz = nt.nodes.new("ShaderNodeTexNoise"); nz.noise_dimensions = "4D"
            nz.inputs["Scale"].default_value = sc_; nz.inputs["Detail"].default_value = 3.0
            nz.inputs["Roughness"].default_value = 0.5
            nt.links.new(tc.outputs["Object"], nz.inputs["Vector"]); nt.links.new(tv.outputs[0], nz.inputs["W"])
            mm = nt.nodes.new("ShaderNodeMath"); mm.operation = "MULTIPLY"; mm.inputs[1].default_value = amt
            nt.links.new(nz.outputs["Fac"], mm.inputs[0])
            if prev is None:
                prev = mm.outputs[0]
            else:
                ad = nt.nodes.new("ShaderNodeMath"); ad.operation = "ADD"
                nt.links.new(prev, ad.inputs[0]); nt.links.new(mm.outputs[0], ad.inputs[1]); prev = ad.outputs[0]
        nt.links.new(prev, bm_.inputs["Height"]); nt.links.new(bm_.outputs[0], b.inputs["Normal"])
        if haze:
            _haze(nt, b.outputs[0], haze, haze_dist)
        return m
    return nb._mat(f"vcsea{key}", make)


def sand_mat(key="sand", wet_y=None, tint=(1.04, 0.93, 0.78)):
    """Poly Haven coast_sand_01 (world-scale UVs), warm and pale; darker, glossier wet sand past y = wet_y."""
    def make():
        maps = polyhaven.texture("coast_sand_01")
        m = bpy.data.materials.new(f"vc_{key}"); m.use_nodes = True
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (0.45, 0.45, 0.45)
        nt.links.new(tc.outputs["UV"], mp.inputs[0])

        def img(path, nc=False):
            t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(path, check_existing=True)
            if nc:
                t.image.colorspace_settings.name = "Non-Color"
            nt.links.new(mp.outputs[0], t.inputs[0]); return t
        d = img(maps["diffuse"])
        tint_n = nt.nodes.new("ShaderNodeMix"); tint_n.data_type = "RGBA"; tint_n.blend_type = "MULTIPLY"
        tint_n.inputs["Factor"].default_value = 1.0; tint_n.inputs[7].default_value = (*tint, 1)
        nt.links.new(d.outputs[0], tint_n.inputs[6])
        col = tint_n.outputs[2]
        rough = nt.nodes.new("ShaderNodeValue"); rough.outputs[0].default_value = 0.92
        rout = rough.outputs[0]
        if wet_y is not None:
            sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
            mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = wet_y
            mr.inputs["From Max"].default_value = wet_y + 2.0
            nt.links.new(sep.outputs["Y"], mr.inputs["Value"])
            dk = nt.nodes.new("ShaderNodeMix"); dk.data_type = "RGBA"; dk.blend_type = "MULTIPLY"
            dk.inputs[7].default_value = (0.62, 0.58, 0.54, 1)
            nt.links.new(mr.outputs[0], dk.inputs["Factor"]); nt.links.new(col, dk.inputs[6]); col = dk.outputs[2]
            rr = nt.nodes.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = 0.92; rr.inputs["To Max"].default_value = 0.35
            nt.links.new(mr.outputs[0], rr.inputs["Value"]); rout = rr.outputs[0]
        nt.links.new(col, b.inputs["Base Color"]); nt.links.new(rout, b.inputs["Roughness"])
        if "nor_gl" in maps:
            n = img(maps["nor_gl"], True)
            nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.6
            nt.links.new(n.outputs[0], nm.inputs["Color"]); nt.links.new(nm.outputs[0], b.inputs["Normal"])
        return m
    return nb._mat(f"vc{key}{wet_y}", make)


def rock_mat(key="rock", snow=None, haze=None, haze_dist=600.0, tint=(0.42, 0.39, 0.36)):
    """Procedural rock: mottled grey-brown (noise), cracked bump (voronoi + noise). snow = (z0, z1): white on the
    flatter faces above z0, all of it above z1 (world height)."""
    def make():
        m = bpy.data.materials.new(f"vc_{key}"); m.use_nodes = True
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        b.inputs["Roughness"].default_value = 0.88
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.4; nz.inputs["Detail"].default_value = 8
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (tint[0] * 0.35, tint[1] * 0.35, tint[2] * 0.35, 1)
        ramp.color_ramp.elements[1].color = (tint[0] * 0.85, tint[1] * 0.85, tint[2] * 0.85, 1)
        nt.links.new(nz.outputs["Fac"], ramp.inputs[0])
        col = ramp.outputs[0]
        vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.feature = "DISTANCE_TO_EDGE"; vo.inputs["Scale"].default_value = 2.2
        nt.links.new(tc.outputs["Object"], vo.inputs["Vector"])
        bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value = 0.45
        bmp.inputs["Distance"].default_value = 0.03
        add = nt.nodes.new("ShaderNodeMath"); add.operation = "ADD"
        nt.links.new(vo.outputs["Distance"], add.inputs[0]); nt.links.new(nz.outputs["Fac"], add.inputs[1])
        nt.links.new(add.outputs[0], bmp.inputs["Height"]); nt.links.new(bmp.outputs[0], b.inputs["Normal"])
        if snow:
            geo = nt.nodes.new("ShaderNodeNewGeometry")
            sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(geo.outputs["Position"], sp.inputs[0])
            sn = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(geo.outputs["Normal"], sn.inputs[0])
            hz = nt.nodes.new("ShaderNodeMapRange"); hz.inputs["From Min"].default_value = snow[0]
            hz.inputs["From Max"].default_value = snow[1]
            nt.links.new(sp.outputs["Z"], hz.inputs["Value"])
            fl = nt.nodes.new("ShaderNodeMapRange"); fl.inputs["From Min"].default_value = 0.55; fl.inputs["From Max"].default_value = 0.8
            nt.links.new(sn.outputs["Z"], fl.inputs["Value"])
            mu = nt.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"
            nt.links.new(hz.outputs[0], mu.inputs[0]); nt.links.new(fl.outputs[0], mu.inputs[1])
            mx2 = nt.nodes.new("ShaderNodeMath"); mx2.operation = "MAXIMUM"
            hz2 = nt.nodes.new("ShaderNodeMapRange"); hz2.inputs["From Min"].default_value = snow[1]
            hz2.inputs["From Max"].default_value = snow[1] + 25.0
            nt.links.new(sp.outputs["Z"], hz2.inputs["Value"])
            nt.links.new(mu.outputs[0], mx2.inputs[0]); nt.links.new(hz2.outputs[0], mx2.inputs[1])
            sm = nt.nodes.new("ShaderNodeMix"); sm.data_type = "RGBA"; sm.inputs[7].default_value = (0.93, 0.95, 1.0, 1)
            nt.links.new(mx2.outputs[0], sm.inputs["Factor"]); nt.links.new(col, sm.inputs[6]); col = sm.outputs[2]
        nt.links.new(col, b.inputs["Base Color"])
        if haze:
            _haze(nt, b.outputs[0], haze, haze_dist)
        return m
    return nb._mat(f"vc{key}{snow}{haze}", make)


def tex_rock_mat(key="trock", asset="rock_face_03", scale=0.45, sat=0.7, val=0.95, tint=(0.95, 0.95, 1.0), res="2k"):
    """Poly Haven rock photo-texture, box-projected on object coordinates (`scale` repeats per metre), slightly
    desaturated; bump from its height map (projection-proof). For the summit ledge, boulders and the cairn."""
    def make():
        maps = polyhaven.texture(asset, res)
        m = bpy.data.materials.new(f"vc_{key}"); m.use_nodes = True
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (scale, scale, scale)
        nt.links.new(tc.outputs["Object"], mp.inputs[0])

        def img(path, nc=False):
            t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(path, check_existing=True)
            t.projection = "BOX"; t.projection_blend = 0.3
            if nc:
                t.image.colorspace_settings.name = "Non-Color"
            nt.links.new(mp.outputs[0], t.inputs[0]); return t
        d = img(maps["diffuse"])
        hs = nt.nodes.new("ShaderNodeHueSaturation")
        hs.inputs["Saturation"].default_value = sat; hs.inputs["Value"].default_value = val
        nt.links.new(d.outputs[0], hs.inputs["Color"])
        tn = nt.nodes.new("ShaderNodeMix"); tn.data_type = "RGBA"; tn.blend_type = "MULTIPLY"
        tn.inputs["Factor"].default_value = 1.0; tn.inputs[7].default_value = (*tint, 1)
        nt.links.new(hs.outputs[0], tn.inputs[6]); nt.links.new(tn.outputs[2], b.inputs["Base Color"])
        if "rough" in maps:
            r = img(maps["rough"], True)
            mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 0.62
            nt.links.new(r.outputs[0], mr.inputs["Value"]); nt.links.new(mr.outputs[0], b.inputs["Roughness"])
        else:
            b.inputs["Roughness"].default_value = 0.85
        if "displacement" in maps:
            h = img(maps["displacement"], True)
            bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value = 0.9
            bmp.inputs["Distance"].default_value = 0.025
            nt.links.new(h.outputs[0], bmp.inputs["Height"]); nt.links.new(bmp.outputs[0], b.inputs["Normal"])
        return m
    return nb._mat(f"vc{key}{asset}{scale}", make)


def leaf_mat():
    return nb._mat("vcleaf", lambda: mat_flat("vc_leaf", (0.12, 0.36, 0.09), rough=0.55))


def trunk_mat():
    def make():
        m = bpy.data.materials.new("vc_trunk"); m.use_nodes = True
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.85
        tc = nt.nodes.new("ShaderNodeTexCoord")
        wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "Z"
        wv.inputs["Scale"].default_value = 9.0; wv.inputs["Distortion"].default_value = 2.0
        nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
        rp = nt.nodes.new("ShaderNodeValToRGB")
        rp.color_ramp.elements[0].color = (0.2, 0.13, 0.07, 1); rp.color_ramp.elements[1].color = (0.45, 0.33, 0.2, 1)
        nt.links.new(wv.outputs["Fac"], rp.inputs[0]); nt.links.new(rp.outputs[0], b.inputs["Base Color"])
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.5
        bp.inputs["Distance"].default_value = 0.01
        nt.links.new(wv.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
        return m
    return nb._mat("vctrunk", make)


def pink_vinyl():
    def make():
        m = mat_flat("vc_pinkvinyl", (1.0, 0.3, 0.55), rough=0.18)
        b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Coat Weight"].default_value = 0.6
        b.inputs["Subsurface Weight"].default_value = 0.0
        return m
    return nb._mat("vcpink", make)


# ============================================================================ meshes
def _grid(name, x0, x1, y0, y1, nx, ny, zf, mat, uv_scale=1.0):
    """A height-field grid over [x0,x1] x [y0,y1] with z = zf(x, y); world-scale UVs; smooth shaded."""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    rows = []
    for j in range(ny + 1):
        y = y0 + (y1 - y0) * j / ny
        rows.append([bm.verts.new((x0 + (x1 - x0) * i / nx, y, 0.0)) for i in range(nx + 1)])
    for r in rows:
        for v in r:
            v.co.z = zf(v.co.x, v.co.y)
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); lib.scene().collection.objects.link(o)
    lib._cube_uv(o, uv_scale)
    if mat:
        me.materials.append(mat)
    return o


def _disc(name, r1, rings, segs, zf, mat, center=(0, 0), r0=0.0):
    """A radial height-field disc (centre fan + rings) with z = zf(r); world-scale UVs."""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    cx, cy = center
    c = bm.verts.new((cx, cy, zf(0.0)))
    prev = None
    for i in range(1, rings + 1):
        t = i / rings
        r = r0 + (r1 - r0) * t ** 1.35 if r0 == 0.0 else r0 + (r1 - r0) * t
        ring = [bm.verts.new((cx + r * math.cos(2 * math.pi * k / segs), cy + r * math.sin(2 * math.pi * k / segs), zf(r)))
                for k in range(segs)]
        if prev is None:
            for k in range(segs):
                bm.faces.new((c, ring[k], ring[(k + 1) % segs]))
        else:
            for k in range(segs):
                bm.faces.new((prev[k], ring[k], ring[(k + 1) % segs], prev[(k + 1) % segs]))
        prev = ring
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); lib.scene().collection.objects.link(o)
    lib._cube_uv(o, 1.0)
    if mat:
        me.materials.append(mat)
    return o


def _tube(bm, pts, radii, nr=12, cap=True):
    """Tube along points (list of Vector) with per-point radius; returns the rings."""
    rings = []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
        u = t.cross(a).normalized(); w = t.cross(u).normalized()
        rings.append([bm.verts.new(p + (u * math.cos(2 * math.pi * k / nr) + w * math.sin(2 * math.pi * k / nr)) * radii[i])
                      for k in range(nr)])
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(nr):
            bm.faces.new((r0[k], r0[(k + 1) % nr], r1[(k + 1) % nr], r1[k]))
    if cap:
        for r, rev in ((rings[0], True), (rings[-1], False)):
            c = bm.verts.new(sum((v.co for v in r), Vector()) / nr)
            for k in range(nr):
                q = (c, r[(k + 1) % nr], r[k]) if rev else (c, r[k], r[(k + 1) % nr])
                bm.faces.new(q)
    return rings


def _catmull(ctrl, n):
    """n points along a Catmull-Rom spline through ctrl."""
    P = [ctrl[0]] + list(ctrl) + [ctrl[-1]]
    out = []
    for i in range(n):
        s = i / (n - 1) * (len(ctrl) - 1)
        k = min(int(s), len(ctrl) - 2); t = s - k
        p0, p1, p2, p3 = P[k], P[k + 1], P[k + 2], P[k + 3]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    return out


def _obj(name, bm, mat, parent=None, smooth=True):
    me = bpy.data.meshes.new(name)
    if smooth:
        for f in bm.faces:
            f.smooth = True
    bm.normal_update(); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); lib.scene().collection.objects.link(o)
    if mat:
        me.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def boulder(name, loc, size=(1.0, 0.8, 0.6), seed=0, mat=None, flat_top=False):
    """A lumpy boulder (displaced, smoothed icosphere); flat_top cuts it level (a seat / yoga ledge)."""
    r = random.Random(seed)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.5, location=(0, 0, 0))
    o = bpy.context.object; o.name = name
    for v in o.data.vertices:
        n = v.co.normalized()
        k = 1.0 + 0.18 * math.sin(n.x * 5 + seed) * math.cos(n.y * 4 - seed) + r.uniform(-0.05, 0.05)
        v.co = Vector((n.x * size[0], n.y * size[1], n.z * size[2])) * k
        if flat_top and v.co.z > size[2] * 0.25:
            v.co.z = size[2] * 0.25 + (v.co.z - size[2] * 0.25) * 0.08
    bpy.ops.object.shade_smooth()
    o.location = Vector(loc)
    o.data.materials.append(mat or rock_mat())
    return o


# ============================================================================ props
def palm(name, loc, height=6.0, lean=(0.18, 0.0), seed=0, fronds=10, frond_len=2.3):
    """A coconut palm: a curved, ringed trunk; a crown of drooping fronds (a folded strip with leaflet notches);
    three coconuts. Origin at the foot of the trunk."""
    r = random.Random(seed)
    root = empty(name, Vector(loc))
    bm = bmesh.new()
    n = 22
    pts = [Vector((lean[0] * height * (i / n) ** 2, lean[1] * height * (i / n) ** 2, height * i / n)) for i in range(n + 1)]
    radii = [0.17 * (1.0 - 0.42 * (i / n)) * (1.0 + 0.025 * ((i % 2) * 2 - 1)) for i in range(n + 1)]
    radii[0] *= 1.35
    _tube(bm, pts, radii, nr=12, cap=True)
    _obj(f"{name}_trunk", bm, trunk_mat(), parent=root)
    top = pts[-1]
    tang = (pts[-1] - pts[-2]).normalized()
    bm = bmesh.new()
    for k in range(fronds):
        a = 2 * math.pi * k / fronds + r.uniform(-0.2, 0.2)
        d = Vector((math.cos(a), math.sin(a), 0.0))
        perp = Vector((-d.y, d.x, 0.0))
        L = frond_len * r.uniform(0.85, 1.1)
        rise, droop = r.uniform(0.25, 0.5), r.uniform(0.9, 1.4)
        segs = 16
        spine = [top + d * (L * s) + Vector((0, 0, L * (rise * s - droop * s * s))) for s in (i / segs for i in range(segs + 1))]
        prevL = prevC = prevR = None
        for i, c in enumerate(spine):
            s = i / segs
            w = 0.34 * math.sin(math.pi * min(1.0, s * 1.08)) ** 0.75 * (1.0 if i % 2 == 0 else 0.62)
            if i == 0:
                w = 0.02
            fold = Vector((0, 0, 0.06 * w / 0.34))
            vl = bm.verts.new(c + perp * w + fold - Vector((0, 0, 0.12 * w)))
            vc = bm.verts.new(c)
            vr = bm.verts.new(c - perp * w + fold - Vector((0, 0, 0.12 * w)))
            if prevC is not None:
                bm.faces.new((prevL, prevC, vc, vl)); bm.faces.new((prevC, prevR, vr, vc))
            prevL, prevC, prevR = vl, vc, vr
    _obj(f"{name}_fronds", bm, leaf_mat(), parent=root)
    nut = nb._mat("coconut", lambda: mat_flat("vc_coconut", (0.25, 0.17, 0.08), rough=0.6))
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.4
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.11, location=top + Vector((math.cos(a) * 0.15, math.sin(a) * 0.15, -0.18)))
        c = bpy.context.object; c.name = f"{name}_nut{k}"; c.data.materials.append(nut); c.parent = root
        bpy.ops.object.shade_smooth()
        c.location = top + Vector((math.cos(a) * 0.15, math.sin(a) * 0.15, -0.18))
    return root


def parasol(name, loc, rgb=((0.85, 0.12, 0.12), (0.97, 0.96, 0.92)), tilt=(8, 0), radius=1.1):
    """A beach parasol: a pole and a striped cone canopy (alternate gores red/white)."""
    root = empty(name, Vector(loc)); root.rotation_euler = (math.radians(tilt[0]), math.radians(tilt[1]), 0)
    cylinder(f"{name}_pole", 0.02, 2.1, (0, 0, 1.05), nb._mat("polewhite", lambda: mat_flat("vc_pole", (0.9, 0.9, 0.88), rough=0.3))).parent = root
    bm = bmesh.new(); segs = 16
    apex = bm.verts.new((0, 0, 2.15))
    ring = [bm.verts.new((radius * math.cos(2 * math.pi * k / segs), radius * math.sin(2 * math.pi * k / segs), 1.82)) for k in range(segs)]
    for k in range(segs):
        f = bm.faces.new((apex, ring[k], ring[(k + 1) % segs])); f.material_index = k % 2
    o = _obj(f"{name}_canopy", bm, None, parent=root, smooth=False)
    for k, c in enumerate(rgb):
        o.data.materials.append(nb._mat(f"gore{c}", lambda c=c: mat_flat("vc_gore", c, rough=0.7)))
    return root


def towel(name, loc, rot_z=0.0, rgb=((0.1, 0.45, 0.85), (0.98, 0.95, 0.85))):
    """A striped beach towel lying flat."""
    def make():
        m = bpy.data.materials.new("vc_towel"); m.use_nodes = True
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 1.0
        tc = nt.nodes.new("ShaderNodeTexCoord")
        wv = nt.nodes.new("ShaderNodeTexWave"); wv.bands_direction = "Y"; wv.inputs["Scale"].default_value = 3.0
        wv.wave_profile = "SAW"
        nt.links.new(tc.outputs["Generated"], wv.inputs["Vector"])
        lt = nt.nodes.new("ShaderNodeMath"); lt.operation = "GREATER_THAN"; lt.inputs[1].default_value = 0.5
        nt.links.new(wv.outputs["Fac"], lt.inputs[0])
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
        mx.inputs[6].default_value = (*rgb[0], 1); mx.inputs[7].default_value = (*rgb[1], 1)
        nt.links.new(lt.outputs[0], mx.inputs["Factor"]); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
        return m
    return box(name, (0.85, 1.75, 0.012), (loc[0], loc[1], loc[2] + 0.006), nb._mat(f"towel{rgb}", make), rot=(0, 0, rot_z))


def flamingo(name="flamingo", loc=(0, 0, 0), rot_z=0.0, scale=1.0):
    """The giant inflatable pink flamingo ring: a fat ring (you sit in the hole), a long S-neck rising from the front,
    a round head with a black-tipped beak and cartoon eyes, little wings on the sides, a pointed tail at the back.
    Faces -Y (local). Returns the root empty (parts parented: name_ring, name_neck, name_head ...)."""
    root = empty(name, Vector(loc)); root.rotation_euler = (0, 0, math.radians(rot_z)); root.scale = (scale,) * 3
    pk = pink_vinyl()
    bpy.ops.mesh.primitive_torus_add(major_radius=0.56, minor_radius=0.23, major_segments=48, minor_segments=20,
                                     location=(0, 0, 0.0))
    ring = bpy.context.object; ring.name = f"{name}_ring"; ring.data.materials.append(pk); ring.parent = root
    bpy.ops.object.shade_smooth()
    ctrl = [Vector(p) for p in ((0, -0.56, 0.12), (0, -0.66, 0.5), (0, -0.5, 0.86), (0, -0.56, 1.12), (0, -0.7, 1.26))]
    pts = _catmull(ctrl, 18)
    bm = bmesh.new()
    _tube(bm, pts, [0.12 - 0.035 * (i / 17) for i in range(18)], nr=14)
    neck = _obj(f"{name}_neck", bm, pk, parent=root)
    hp = pts[-1] + Vector((0, -0.02, 0.06))
    head = empty(f"{name}_headpiv", hp); head.parent = root
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.13, location=(0, 0, 0))
    h = bpy.context.object; h.name = f"{name}_head"; h.scale = (0.9, 1.15, 0.95); h.data.materials.append(pk)
    bpy.ops.object.shade_smooth(); h.parent = head
    beak_w = nb._mat("beakwhite", lambda: mat_flat("vc_beak", (0.98, 0.93, 0.88), rough=0.3))
    beak_b = nb._mat("beakblack", lambda: mat_flat("vc_beaktip", (0.03, 0.03, 0.03), rough=0.3))
    bm = bmesh.new()
    bpts = _catmull([Vector((0, -0.1, 0.0)), Vector((0, -0.2, -0.05)), Vector((0, -0.27, -0.14))], 8)
    rings = _tube(bm, bpts, [0.06, 0.055, 0.048, 0.04, 0.032, 0.024, 0.015, 0.004], nr=12)
    for f in bm.faces:
        f.material_index = 1 if sum(v.co.z for v in f.verts) / len(f.verts) < -0.08 else 0
    bk = _obj(f"{name}_beak", bm, beak_w, parent=head); bk.data.materials.append(beak_b)
    eye_w = nb._mat("eyewhite", lambda: mat_flat("vc_eyew", (1, 1, 1), rough=0.2))
    eye_k = nb._mat("eyeblack", lambda: mat_flat("vc_eyek", (0.01, 0.01, 0.01), rough=0.1))
    for s in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.035, location=(s * 0.1, -0.05, 0.04))
        e = bpy.context.object; e.name = f"{name}_eye{s}"; e.data.materials.append(eye_w); e.parent = head
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.02, location=(s * 0.125, -0.065, 0.045))
        p = bpy.context.object; p.name = f"{name}_pupil{s}"; p.data.materials.append(eye_k); p.parent = head
    head.location = hp
    for s in (-1, 1):                                                  # little wings on the ring's sides
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.2, location=(s * 0.62, 0.1, 0.16))
        w = bpy.context.object; w.name = f"{name}_wing{s}"; w.scale = (0.35, 1.0, 0.45)
        w.rotation_euler = (math.radians(-20), math.radians(s * 25), 0); w.data.materials.append(pk); w.parent = root
        bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.16, radius2=0.0, depth=0.42, location=(0, 0.78, 0.12),
                                    rotation=(math.radians(-70), 0, 0))
    t = bpy.context.object; t.name = f"{name}_tail"; t.data.materials.append(pk); t.parent = root
    bpy.ops.object.shade_smooth()
    return root


def pop(fl, f, n, drop=0.25, seed=5):
    """The flamingo pops at frame f: a white burst star, pink shreds flying out, the ring and neck shrivel and
    flop flat onto the water within ~6 frames (root scale/position keyed; shreds baked)."""
    r = random.Random(seed)
    sc0 = fl.scale.copy(); loc0 = fl.location.copy()
    key_scale(fl, 1, tuple(sc0)); key_scale(fl, f - 1, tuple(sc0))
    key_scale(fl, f + 1, (sc0.x * 1.15, sc0.y * 1.15, sc0.z * 0.8))
    key_scale(fl, f + 6, (sc0.x * 0.55, sc0.y * 0.55, sc0.z * 0.1))
    key_loc(fl, f - 1, tuple(loc0)); key_loc(fl, f + 6, tuple(loc0 - Vector((0, 0, drop))))
    star_m = mat_flat(f"{fl.name}_burst", (1, 1, 0.9), emit=(1, 1, 0.85), emit_strength=4.0)
    bm = bmesh.new(); c = bm.verts.new((0, 0, 0)); spikes = 10
    outer = []
    for k in range(spikes * 2):
        rr = 0.55 if k % 2 == 0 else 0.22
        a = math.pi * k / spikes
        outer.append(bm.verts.new((math.cos(a) * rr, 0, math.sin(a) * rr)))
    for k in range(len(outer)):
        bm.faces.new((c, outer[k], outer[(k + 1) % len(outer)]))
    star = _obj(f"{fl.name}_burst", bm, star_m, smooth=False)
    star.location = fl.matrix_world.translation + Vector((0, -0.4, 0.5))
    for ff, s, hide in ((1, 0.01, True), (f - 1, 0.01, True), (f, 0.6, False), (f + 2, 1.2, False), (f + 5, 0.01, True)):
        star.scale = (s, s, s); star.keyframe_insert("scale", frame=ff)
        star.hide_render = hide; star.keyframe_insert("hide_render", frame=ff)
    pk = pink_vinyl()
    base = fl.matrix_world.translation + Vector((0, 0, 0.3))
    for k in range(12):
        bpy.ops.mesh.primitive_plane_add(size=0.12, location=base)
        sh = bpy.context.object; sh.name = f"{fl.name}_shred{k}"; sh.data.materials.append(pk)
        v = Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(0.4, 1.4))).normalized() * r.uniform(1.5, 3.0)
        sh.hide_render = True; sh.keyframe_insert("hide_render", frame=1); sh.keyframe_insert("hide_render", frame=f - 1)
        sh.hide_render = False; sh.keyframe_insert("hide_render", frame=f)
        for i in range(0, 15):
            t = i / lib.FPS
            p = base + v * t + Vector((0, 0, -4.9 * t * t))
            sh.location = p; sh.keyframe_insert("location", frame=f + i)
            sh.rotation_euler = (i * 0.5 + k, i * 0.3, k); sh.keyframe_insert("rotation_euler", frame=f + i)
        sh.hide_render = True; sh.keyframe_insert("hide_render", frame=f + 15)
    return star


def splash(name, loc, f0, size=1.0, n=14, seed=3):
    """A splash at frame f0: a crown of white droplets thrown up and falling back, and a ripple ring spreading."""
    r = random.Random(seed)
    m = nb._mat("splashwhite", lambda: mat_flat("vc_splash", (0.95, 0.98, 1.0), rough=0.1, emit=(0.6, 0.7, 0.75), emit_strength=0.4))
    base = Vector(loc)
    for k in range(n):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.05 * size * r.uniform(0.6, 1.3), segments=10, ring_count=6, location=base)
        d = bpy.context.object; d.name = f"{name}_drop{k}"; d.data.materials.append(m)
        a = 2 * math.pi * k / n + r.uniform(-0.2, 0.2)
        v = Vector((math.cos(a) * r.uniform(0.8, 1.6), math.sin(a) * r.uniform(0.8, 1.6), r.uniform(2.5, 4.2))) * size
        d.hide_render = True; d.keyframe_insert("hide_render", frame=1); d.keyframe_insert("hide_render", frame=max(1, f0 - 1))
        d.hide_render = False; d.keyframe_insert("hide_render", frame=f0)
        life = 0
        for i in range(0, 30):
            t = i / lib.FPS
            p = base + Vector((v.x * t, v.y * t, v.z * t - 4.9 * t * t))
            d.location = p; d.keyframe_insert("location", frame=f0 + i)
            life = i
            if p.z < base.z - 0.05 and i > 2:
                break
        d.hide_render = True; d.keyframe_insert("hide_render", frame=f0 + life + 1)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.3, minor_radius=0.025, location=base + Vector((0, 0, 0.01)))
    ring = bpy.context.object; ring.name = f"{name}_ripple"; ring.data.materials.append(m)
    for ff, s, hide in ((1, 0.2, True), (f0 - 1, 0.2, True), (f0, 0.4, False), (f0 + 14, 3.0 * size, False), (f0 + 18, 3.4 * size, True)):
        ring.scale = (s, s, 1); ring.keyframe_insert("scale", frame=ff)
        ring.hide_render = hide; ring.keyframe_insert("hide_render", frame=ff)


def seaplane(name="seaplane", loc=(0, 0, 0), rot_z=0.0):
    """A little white seaplane with a red stripe: lofted fuselage (nose -Y), high wing, tail fin and stabiliser,
    two floats on struts, a spinning propeller disc. Returns (root, prop)."""
    root = empty(name, Vector(loc)); root.rotation_euler = (0, 0, math.radians(rot_z))
    white = nb._mat("planewhite", lambda: mat_flat("vc_planew", (0.95, 0.95, 0.94), rough=0.3))
    red = nb._mat("planered", lambda: mat_flat("vc_planer", (0.8, 0.07, 0.07), rough=0.35))
    glass = nb._mat("planeglass", lambda: mat_flat("vc_planeg", (0.05, 0.08, 0.12), rough=0.05, metal=0.3))
    bm = bmesh.new()
    prof = [(-2.0, 0.08, 0.1), (-1.85, 0.32, 0.34), (-1.3, 0.48, 0.55), (-0.4, 0.5, 0.6), (0.6, 0.38, 0.45),
            (1.6, 0.18, 0.25), (2.4, 0.06, 0.12)]
    pts = [Vector((0, y, (0.05 if y < 0 else 0.12 * (y / 2.4)))) for y, _, _ in prof]
    rings = []
    nr = 16
    for (y, rx, rz), p in zip(prof, pts):
        rings.append([bm.verts.new(p + Vector((rx * math.cos(2 * math.pi * k / nr), 0, rz * math.sin(2 * math.pi * k / nr)))) for k in range(nr)])
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(nr):
            bm.faces.new((r0[k], r1[k], r1[(k + 1) % nr], r0[(k + 1) % nr]))
    for r_, rev in ((rings[0], False), (rings[-1], True)):
        c = bm.verts.new(sum((v.co for v in r_), Vector()) / nr)
        for k in range(nr):
            bm.faces.new((c, r_[(k + 1) % nr], r_[k]) if not rev else (c, r_[k], r_[(k + 1) % nr]))
    for f in bm.faces:
        cz = sum(v.co.z for v in f.verts) / len(f.verts); cy = sum(v.co.y for v in f.verts) / len(f.verts)
        f.material_index = 1 if abs(cz - 0.0) < 0.08 else (2 if (cz > 0.25 and -1.5 < cy < -0.6) else 0)
    fus = _obj(f"{name}_body", bm, white, parent=root)
    fus.data.materials.append(red); fus.data.materials.append(glass)
    box(f"{name}_wing", (5.2, 0.85, 0.07), (0, -0.7, 0.62), white, bevel=0.03).parent = root
    for s in (-1, 1):
        box(f"{name}_wingtip{s}", (0.5, 0.86, 0.075), (s * 2.35, -0.7, 0.62), red, bevel=0.03).parent = root
    box(f"{name}_stab", (1.7, 0.5, 0.05), (0, 2.2, 0.2), white, bevel=0.02).parent = root
    box(f"{name}_fin", (0.05, 0.75, 0.8), (0, 2.2, 0.58), red, bevel=0.02, rot=(-12, 0, 0)).parent = root
    for s in (-1, 1):
        f = box(f"{name}_float{s}", (0.26, 2.9, 0.24), (s * 0.85, -0.3, -1.05), white, bevel=0.1); f.parent = root
        for yy in (-1.0, 0.4):
            cylinder(f"{name}_strut{s}{yy}", 0.025, 0.95, (s * 0.55, yy, -0.58), white, rot=(0, s * 30, 0)).parent = root
    cylinder(f"{name}_hub", 0.09, 0.2, (0, -2.08, 0.05), red, rot=(90, 0, 0)).parent = root
    blur = mat_flat(f"{name}_blur", (0.15, 0.15, 0.15), rough=0.5, alpha=0.35)
    blur.surface_render_method = "BLENDED"
    prop = cylinder(f"{name}_prop", 0.85, 0.01, (0, -2.16, 0.05), blur, rot=(90, 0, 0), verts=32); prop.parent = root
    return root, prop


def tripod(name="tripod", loc=(0, 0, 0), rot_z=0.0, height=1.2, screen=None):
    """A phone on a tripod, portrait, its camera (back) facing local -Y (the subjects), the screen toward +Y.
    Returns (root, phone, screen_obj)."""
    root = empty(name, Vector(loc)); root.rotation_euler = (0, 0, math.radians(rot_z))
    blk = nb._mat("tripodblack", lambda: mat_flat("vc_tripod", (0.04, 0.04, 0.045), rough=0.35, metal=0.4))
    top = Vector((0, 0, height))
    for k in range(3):
        a = 2 * math.pi * k / 3 + math.pi / 2
        foot = Vector((math.cos(a) * height * 0.32, math.sin(a) * height * 0.32, 0))
        mid = (foot + top) / 2; L = (top - foot).length
        o = cylinder(f"{name}_leg{k}", 0.012, L, tuple(mid), blk, verts=8)
        o.rotation_mode = "QUATERNION"; o.rotation_quaternion = (top - foot).to_track_quat("Z", "Y")
        o.parent = root
    cylinder(f"{name}_head", 0.03, 0.06, tuple(top + Vector((0, 0, 0.03))), blk, verts=12).parent = root
    ph = empty(f"{name}_phone", top + Vector((0, 0, 0.14))); ph.parent = root
    box(f"{name}_clamp", (0.09, 0.02, 0.03), (0, 0, -0.06), blk).parent = ph
    body = box(f"{name}_pbody", (0.075, 0.009, 0.155), (0, 0, 0.0), nb._mat("phonebody", lambda: mat_flat("lv_phone", (0.05, 0.05, 0.06), rough=0.25)), bevel=0.003)
    body.parent = ph
    lens = cylinder(f"{name}_lens", 0.008, 0.004, (0.022, -0.0055, 0.06), nb._mat("lensglass", lambda: mat_flat("vc_lens", (0.01, 0.01, 0.02), rough=0.05)), rot=(90, 0, 0), verts=16)
    lens.parent = ph
    scr = None
    if screen:
        scr = lib.decal(f"{name}_screen", screen, 0.068, (0, 0.0048, 0.0), rot=(90, 0, 180), emit=1.4, rough=0.15)
        scr.parent = ph
    return root, ph, scr


# ============================================================================ sets
def shore_y(x):
    """The water line wanders a little along the beach."""
    return SHORE + 1.0 * math.sin(0.13 * x + 0.5) + 0.45 * math.sin(0.31 * x + 2.0) - 0.89


def beach_z(y, x=0.0):
    """Sand / seabed height at (x, y): flat where you stand, sloping into the sea past y = 4 (the water line at
    y = shore_y(x), where it reaches sea level)."""
    sy = shore_y(x)
    if y <= 4.0:
        return 0.0
    if y <= sy:
        return SEA_Z * _smooth(4.0, sy + 1.5, y) / _smooth(4.0, sy + 1.5, sy)
    return max(-3.0, SEA_Z - 0.09 * (y - sy))


def beach(props=True, palms=True, x_span=(-40, 40)):
    """The beach (see module doc). Returns a dict with the foam strip (animated) and the sea."""
    sky(CLOUDY, strength=1.0, rot_z=20.0, sun_rot=(50, 0, 155))
    x0, x1 = x_span
    sand = _grid("vc_sand", x0, x1, -25.0, SHORE + 30.0, 160, 130, lambda x, y: beach_z(y, x), sand_mat(wet_y=SHORE - 2.6))
    sea = _disc("vc_sea", 9000.0, 70, 96, lambda r: SEA_Z, sea_mat("beach", mode="y", d0=SHORE + 1.0, d1=SHORE + 45.0,
                                                                   haze=HAZE[CLOUDY], haze_dist=2500.0), center=(0, SHORE + 0.0))
    # the far half of the disc only (the near half would cover the sand): cut by moving the centre far out is
    # simpler - the sand covers the sea where it is above sea level, the sea covers the seabed beyond the shore
    foam_m = nb._mat("foam", lambda: _foam_mat())
    foam = _grid("vc_foam", x0, x1, -0.6, 0.9, 200, 6, lambda x, y: 0.0, foam_m)
    for v in foam.data.vertices:                                     # (bent along the water line)
        v.co.y += shore_y(v.co.x) - SHORE
    foam.location = (0, SHORE, SEA_Z + 0.006)
    for k, f in enumerate(range(1, 2000, 60)):                      # lapping in and out every 2.5 s
        key_loc(foam, f, (0, SHORE + (0.3 if k % 2 else -0.1), SEA_Z + 0.006))
    if palms:
        for k, (x, y, h, lx, ly) in enumerate(((-7.5, 1.5, 6.5, 0.2, 0.05), (-11.0, -3.0, 7.2, 0.12, -0.08),
                                              (8.5, 2.5, 6.0, -0.2, 0.06), (13.0, -2.0, 7.5, -0.1, 0.0),
                                              (-18.0, 3.5, 6.8, 0.15, 0.1), (20.0, 4.0, 6.2, -0.15, 0.1))):
            palm(f"vc_palm{k}", (x, y, 0.0), height=h, lean=(lx, ly), seed=k)
    if props:
        parasol("vc_parasol", (3.4, 1.6, 0.0))
        towel("vc_towel", (2.9, 1.2, 0.0), rot_z=12)
        towel("vc_towel2", (4.1, 1.0, 0.0), rot_z=-8, rgb=((0.95, 0.5, 0.1), (0.98, 0.95, 0.85)))
    return {"sand": sand, "sea": sea, "foam": foam}


def _foam_mat():
    m = bpy.data.materials.new("vc_foam"); m.use_nodes = True
    m.surface_render_method = "BLENDED"
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.97, 0.99, 1.0, 1); b.inputs["Roughness"].default_value = 0.4
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.5; nz.inputs["Detail"].default_value = 6
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    band = nt.nodes.new("ShaderNodeMapRange")                     # opaque at the water's edge, fading seaward
    band.inputs["From Min"].default_value = -0.1; band.inputs["From Max"].default_value = 0.9
    band.inputs["To Min"].default_value = 1.0; band.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs["Y"], band.inputs["Value"])
    mu = nt.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"
    nt.links.new(nz.outputs["Fac"], mu.inputs[0]); nt.links.new(band.outputs[0], mu.inputs[1])
    cut = nt.nodes.new("ShaderNodeMapRange"); cut.inputs["From Min"].default_value = 0.18; cut.inputs["From Max"].default_value = 0.45
    nt.links.new(mu.outputs[0], cut.inputs["Value"]); nt.links.new(cut.outputs[0], b.inputs["Alpha"])
    return m


def island_z(r):
    """Island sand height at distance r from its centre (flat top, gentle slope, under the sea past ISLAND_R)."""
    if r <= 4.0:
        return ISLAND_TOP
    if r <= ISLAND_R:
        return ISLAND_TOP * (1.0 - ((r - 4.0) / (ISLAND_R - 4.0)) ** 1.6)
    return -0.9 * min(1.0, (r - ISLAND_R) / 7.0)


def island(palms=True, hdr=CLOUDY):
    """The tiny desert island alone in the sea (see module doc). Returns a dict."""
    sky(hdr, strength=1.0, rot_z=20.0, sun_rot=(52, 0, 150))
    sand = _disc("vc_isle", ISLAND_R + 8.0, 40, 96, island_z, sand_mat("islesand", wet_y=None))
    sea = _disc("vc_ocean", 60000.0, 90, 128, lambda r: 0.0,
                sea_mat("ocean", mode="radial", d0=ISLAND_R + 1.0, d1=ISLAND_R + 34.0, haze=HAZE[hdr], haze_dist=3000.0,
                        shallow=(0.12, 0.68, 0.66)))
    foam_m = nb._mat("islefoam", lambda: _ring_foam_mat())
    bpy.ops.mesh.primitive_torus_add(major_radius=ISLAND_R + 0.15, minor_radius=0.45, major_segments=96, minor_segments=8,
                                     location=(0, 0, 0.0))
    foam = bpy.context.object; foam.name = "vc_islefoam"; foam.scale = (1, 1, 0.02); foam.data.materials.append(foam_m)
    if palms:
        palm("vc_ipalm0", (-1.6, 2.6, ISLAND_TOP), height=6.2, lean=(-0.22, 0.06), seed=11)
        palm("vc_ipalm1", (2.3, 3.4, ISLAND_TOP), height=5.4, lean=(0.2, 0.1), seed=12, fronds=9)
        palm("vc_ipalm2", (-4.6, -1.5, island_z(4.8)), height=4.6, lean=(-0.18, -0.05), seed=13, fronds=9)
        for k, (x, y) in enumerate(((3.2, 1.2), (-3.0, 3.4))):
            boulder(f"vc_irock{k}", (x, y, ISLAND_TOP - 0.05), size=(0.35, 0.28, 0.2), seed=20 + k,
                    mat=rock_mat("islerock", tint=(0.5, 0.46, 0.42)))
    return {"sand": sand, "sea": sea, "foam": foam}


def _ring_foam_mat():
    m = bpy.data.materials.new("vc_islefoam"); m.use_nodes = True
    m.surface_render_method = "BLENDED"
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.97, 0.99, 1.0, 1); b.inputs["Roughness"].default_value = 0.4
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.5; nz.inputs["Detail"].default_value = 6
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    cut = nt.nodes.new("ShaderNodeMapRange"); cut.inputs["From Min"].default_value = 0.42; cut.inputs["From Max"].default_value = 0.62
    nt.links.new(nz.outputs["Fac"], cut.inputs["Value"]); nt.links.new(cut.outputs[0], b.inputs["Alpha"])
    return m


_LAYERS = ((900.0, 350.0, -9.0, 3.0), (1600.0, 500.0, -6.0, 3.0), (2600.0, 700.0, -3.5, 2.5), (4000.0, 900.0, 0.5, 3.2))


def ranges_z(x, y):
    """The country round the summit, seen from the top: four layers of ridges at 0.9 / 1.6 / 2.6 / 4 km whose crests
    sit at rising angles (about -9, -6, -3.5 and +0.5 degrees from eye level, wandering along the azimuth), so each
    peeks over the one in front and the haze grows layer by layer; the last are snowy giants on the horizon. Ridged
    noise roughens the slopes; a deep valley floor between; a falling ridge carries the trail down toward -Y."""
    import mathutils.noise as mn
    r = math.hypot(x, y)
    th = math.atan2(y, x)
    det = mn.ridged_multi_fractal(Vector((x / 700.0, y / 700.0, 0.37)), 1.0, 2.0, 5, 1.0, 2.0,
                                  noise_basis="PERLIN_ORIGINAL")
    det = max(0.0, min(1.2, (det - 0.42) / 1.21))
    z = -0.4 * r - 150.0
    for k, (d, w, e0, ea) in enumerate(_LAYERS):
        n = mn.noise(Vector((math.cos(th) * 2.2, math.sin(th) * 2.2, 3.1 * k + 0.5)))
        n += 0.5 * mn.noise(Vector((math.cos(th) * 6.0, math.sin(th) * 6.0, 3.1 * k + 7.0)))
        crest = d * math.tan(math.radians(e0 + ea * n * 1.4))
        q = abs(r - d) / w
        z = max(z, crest - (q ** 1.3) * w * 0.85 + 0.1 * d * (det - 0.5))
    if r > 4600.0:                                                             # a hazy wall hides the grid's edge
        nw = mn.noise(Vector((math.cos(th) * 9.0, math.sin(th) * 9.0, 21.0)))
        z = max(z, (60.0 + 90.0 * nw + 40.0 * det) * _smooth(4600.0, 4950.0, r) - 300.0 * (1.0 - _smooth(4600.0, 4950.0, r)))
    if r < 160.0:
        z = min(z, -300.0 - 2.0 * (160.0 - r))
    w = _smooth(0.2, -0.8, y / max(r, 1e-6))                          # 1 toward -Y: the trail ridge
    ridge = (-32.0 - 0.8 * (r - 60.0)) if r >= 60.0 else (-45.0 - 0.4 * (60.0 - r))
    return max(z, ridge - (1.0 - w) * 2500.0)


def summit_z(x, y):
    """The mountain top: a small rough plateau round the origin; the trail falling away gently toward -Y (where you
    come up), sheer drops everywhere else."""
    r = math.hypot(x, y)
    bumps = 0.05 * math.sin(x * 2.1) * math.cos(y * 1.7) + 0.035 * math.sin(x * 5.3 + y * 3.1)
    if r < 2.6:
        return bumps * _smooth(1.2, 2.6, r) - 0.02
    trail = _smooth(0.2, -0.8, y / r)                                 # 1 toward -Y
    drop = (0.28 + 1.5 * (1.0 - trail)) * (r - 2.6) ** (1.15 + 0.35 * (1.0 - trail))
    return bumps - drop + 0.3 * math.sin(x * 0.7) * math.cos(y * 0.9) * min(1.0, (r - 2.6) / 3)


def summit(rocks=True, cairn=True):
    """The mountain top (see module doc): a small plateau round the origin (z ~ 0), the trail coming up from -Y, sheer
    drops behind; far below and all round, ranges of hazy blue peaks with snow, giants on the horizon; a clear sky.
    Returns a dict (yoga_rock: Dale's flat-topped rock behind you, top at yoga_top)."""
    sky(CLEAR, strength=1.0, rot_z=-30.0, sun_rot=(42, 0, 135), sun_energy=3.0)
    rk = tex_rock_mat("summit")
    ledge = _grid("vc_ledge", -60, 60, -60, 60, 160, 160, summit_z, rk)
    far = rock_mat("far", snow=(0.0, 120.0), haze=(0.42, 0.53, 0.7), haze_dist=4500.0, tint=(0.1, 0.11, 0.12))
    _grid("vc_ranges", -5000, 5000, -5000, 5000, 320, 320, ranges_z, far)
    info = {"ledge": ledge}
    if rocks:
        for k, (x, y, s) in enumerate(((-2.2, 1.6, 0.45), (2.4, 1.2, 0.55), (-2.4, -0.6, 0.35))):
            boulder(f"vc_srock{k}", (x, y, summit_z(x, y)), size=(s * 1.3, s, s * 0.8), seed=30 + k, mat=rk)
        yr = boulder("vc_yogarock", (0.7, 2.3, 0.28), size=(0.95, 0.8, 0.8), seed=41, mat=rk, flat_top=True)
        info["yoga_rock"] = yr
        info["yoga_top"] = Vector((0.7, 2.3, 0.28 + 0.8 * 0.25 + 0.01))
    if cairn:
        stone = tex_rock_mat("cairn", scale=1.2, val=1.1)
        cx, cy_ = -1.3, 1.9
        z0 = summit_z(cx, cy_)
        for k, (s_, z) in enumerate(((0.3, 0.12), (0.24, 0.31), (0.18, 0.46), (0.12, 0.58))):
            boulder(f"vc_cairn{k}", (cx, cy_, z0 + z), size=(s_, s_ * 0.9, s_ * 0.45), seed=50 + k, mat=stone)
        cylinder("vc_flagpole", 0.012, 1.4, (cx, cy_, z0 + 1.3), nb._mat("polewhite", lambda: mat_flat("vc_pole", (0.9, 0.9, 0.88), rough=0.3)))
        box("vc_flag", (0.38, 0.01, 0.24), (cx + 0.19, cy_, z0 + 1.87), nb._mat("flagred", lambda: mat_flat("vc_flagm", (0.85, 0.1, 0.12), rough=0.6)))
    return info
