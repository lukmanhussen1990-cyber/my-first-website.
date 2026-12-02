"""The new city (episode 24, December 2026): a skyline of glass and concrete towers with a grid of windows (lit at
dusk), and the highway into it - two lanes across open fields with telephone poles, a guard rail and the green
NEW CITY sign, under a golden-hour sky. skyline(origin, ...) can also stand behind the apartment's big window.
Axes: the highway runs along +Y toward the city; the skyline faces -Y."""
import bpy, math, os, random
from mathutils import Vector
import lib, polyhaven
from lib import empty, mat_flat, mat_tex, box, plane, cylinder, sun, area, point, decal
import neighborhood as nb


def facade_mat(glass, frame, lit=(1.0, 0.82, 0.5), lit_frac=0.25, key="a", dusk=False):
    """A grid of windows: brick texture on world-size UVs (1.6 m windows, 3.2 m floors) - the bricks are the panes
    (some lit at dusk), the mortar the concrete frame between them."""
    def make():
        m = bpy.data.materials.new(f"ct_facade_{key}"); m.use_nodes = True
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        tc = nt.nodes.new("ShaderNodeTexCoord")
        br = nt.nodes.new("ShaderNodeTexBrick"); br.offset = 0.0
        br.inputs["Color1"].default_value = (*glass, 1)
        br.inputs["Color2"].default_value = (*(lit if dusk else [c * 1.25 for c in glass]), 1)
        br.inputs["Mortar"].default_value = (*frame, 1)
        br.inputs["Scale"].default_value = 1 / 3.2
        br.inputs["Mortar Size"].default_value = 0.09
        br.inputs["Brick Width"].default_value = 0.5
        br.inputs["Row Height"].default_value = 1.0
        br.inputs["Bias"].default_value = 1 - 2 * lit_frac
        nt.links.new(tc.outputs["UV"], br.inputs["Vector"])
        nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = 0.35
        if dusk:
            em = nt.nodes.new("ShaderNodeMix"); em.data_type = "RGBA"
            em.inputs[6].default_value = (0, 0, 0, 1)
            nt.links.new(br.outputs["Color"], em.inputs[7])
            lum = nt.nodes.new("ShaderNodeSeparateColor")
            nt.links.new(br.outputs["Color"], lum.inputs[0])
            gt = nt.nodes.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = max(glass) * 1.5
            nt.links.new(lum.outputs[0], gt.inputs[0]); nt.links.new(gt.outputs[0], em.inputs["Factor"])
            nt.links.new(em.outputs[2], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 2.5
        return m
    return nb._mat(f"facade{key}{dusk}", make)


def skyline(origin=(0, 120, 0), width=160, rows=3, seed=7, dusk=False, scale=1.0, name="ct"):
    """Towers in a few staggered rows centred on origin (fronts toward -Y): heights 30-140 m, a few landmarks with
    stepped tops and antennas. Returns the root."""
    root = empty(f"{name}_skyline", origin)
    r = random.Random(seed)
    palettes = [((0.18, 0.26, 0.34), (0.62, 0.62, 0.6)), ((0.12, 0.17, 0.24), (0.3, 0.31, 0.33)),
                ((0.3, 0.38, 0.45), (0.85, 0.84, 0.8)), ((0.2, 0.22, 0.24), (0.55, 0.45, 0.38))]
    mats = [facade_mat(g, f, key=f"{name}{k}", dusk=dusk) for k, (g, f) in enumerate(palettes)]
    roof = nb._mat("ctroof", lambda: mat_flat("ct_roof", (0.25, 0.25, 0.27), rough=0.8))
    k = 0
    for row in range(rows):
        x = -width / 2 + r.uniform(0, 8)
        while x < width / 2:
            w = r.uniform(12, 26) * scale; d = r.uniform(12, 24) * scale
            h = r.uniform(30, 75) * scale * (1.0 + 0.45 * row)
            if abs(x) < width * 0.2 and r.random() < 0.45:
                h *= 1.6                                            # the downtown cluster is taller
            y = row * 30 * scale + r.uniform(-4, 4)
            m = mats[r.randrange(len(mats))]
            b = box(f"{name}_tw{k}", (w, d, h), (x + w / 2, y, h / 2), m, uv_scale=1.0); b.parent = root
            box(f"{name}_twroof{k}", (w + 0.6, d + 0.6, 1.0), (x + w / 2, y, h + 0.5), roof).parent = root
            if r.random() < 0.3:                                    # a setback crown
                h2 = h * r.uniform(0.12, 0.25)
                box(f"{name}_crown{k}", (w * 0.6, d * 0.6, h2), (x + w / 2, y, h + h2 / 2), m, uv_scale=1.0).parent = root
                if r.random() < 0.6:
                    cylinder(f"{name}_ant{k}", 0.35, h * 0.25, (x + w / 2, y, h + h2 + h * 0.125), roof, verts=8).parent = root
            x += w + r.uniform(2, 10) * scale
            k += 1
    return root


def sky_dusk(strength=0.9):
    """Golden hour: the partly cloudy sky tinted warm, a low orange sun."""
    sc = lib.scene()
    w = bpy.data.worlds.new("world_dusk"); sc.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes["Background"]
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(polyhaven.hdri("kloofendal_48d_partly_cloudy_puresky", "2k"), check_existing=True)
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(200))
    nt.links.new(tc.outputs["Generated"], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0])
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")                       # warm at the horizon, violet higher up
    ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (1.0, 0.55, 0.28, 1)
    ramp.color_ramp.elements[1].position = 0.35; ramp.color_ramp.elements[1].color = (0.55, 0.5, 0.85, 1)
    nt.links.new(sep.outputs["Z"], ramp.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs["Factor"].default_value = 1.0
    nt.links.new(env.outputs[0], mix.inputs[6]); nt.links.new(ramp.outputs[0], mix.inputs[7])
    nt.links.new(mix.outputs[2], bg.inputs[0]); bg.inputs[1].default_value = strength
    sun(energy=3.0, rot=(78, 0, 165), color=(1.0, 0.62, 0.32), angle=3.0)
    return w


def highway(sign_img=None, length=900.0, skyline_on=True):
    """Two lanes along +Y from y = -40 into the distance, fields either side, telephone poles and wires on the left,
    a guard rail on the right, and the NEW CITY sign on the right shoulder at y = 40. Returns the sign position."""
    sky_dusk()
    field = nb._mat("ctfield", lambda: mat_tex("ct_field", "grass_ground", scale=0.25, tint=(0.62, 0.62, 0.3)))
    plane("ct_ground", (1200, length + 400), (0, length / 2, -0.02), field, uv_scale=0.2)
    road = nb.road_mat()
    plane("ct_road", (7.4, length), (0, length / 2 - 40, 0.0), road, uv_scale=1.0)
    shoulder = nb._mat("ctshoulder", lambda: mat_tex("ct_shoulder", "concrete_pavement", scale=0.6, tint=(0.6, 0.57, 0.52)))
    for s in (-1, 1):
        plane(f"ct_shoulder{s}", (1.6, length), (s * 4.5, length / 2 - 40, 0.002), shoulder, uv_scale=1.0)
    white = nb._mat("ctwhite", lambda: mat_flat("ct_white", (0.9, 0.9, 0.88), rough=0.6))
    yellow = nb._mat("ctyellow", lambda: mat_flat("ct_yellow", (0.9, 0.72, 0.15), rough=0.6))
    for s in (-1, 1):
        plane(f"ct_edge{s}", (0.14, length), (s * 3.55, length / 2 - 40, 0.006), white)
    for k in range(int(length / 12)):
        plane(f"ct_dash{k}", (0.13, 3.0), (0, -40 + k * 12, 0.006), yellow)
    pole = nb._mat("ctpole", lambda: mat_flat("ct_pole", (0.3, 0.22, 0.15), rough=0.9))
    for k in range(40):
        y = -30 + k * 35
        cylinder(f"ct_pole{k}", 0.13, 9.0, (-7.5, y, 4.5), pole, verts=8)
        box(f"ct_arm{k}", (2.2, 0.12, 0.12), (-7.5, y, 8.4), pole)
    wire = nb._mat("ctwire", lambda: mat_flat("ct_wire", (0.05, 0.05, 0.05), rough=0.6))
    for dx in (-0.9, 0.9):
        for k in range(39):
            y = -30 + k * 35
            cylinder(f"ct_wire{dx}{k}", 0.012, 35.0, (-7.5 + dx, y + 17.5, 8.25), wire, rot=(90, 0, 0), verts=6)
    steel = nb._mat("ctsteel", lambda: mat_flat("ct_steel", (0.62, 0.63, 0.64), metal=0.8, rough=0.35))
    box("ct_rail", (0.06, length * 0.5, 0.32), (5.6, length * 0.25 - 40, 0.62), steel)
    for k in range(int(length * 0.5 / 4)):
        box(f"ct_railpost{k}", (0.1, 0.1, 0.75), (5.66, -40 + k * 4, 0.37), steel)
    sy = 40.0
    if sign_img:
        for s in (-1, 1):
            cylinder(f"ct_signpost{s}", 0.09, 6.5, (6.6 + s * 1.9, sy, 3.25), steel, verts=10)
        decal("ct_sign", sign_img, 5.2, (6.6, sy - 0.08, 5.0), rot=(90, 0, 0), rough=0.4, emit=0.15)
        box("ct_signback", (5.3, 0.06, 2.7), (6.6, sy, 5.0), steel)
    if skyline_on:
        skyline(origin=(10, 520, 0), width=260, rows=3, dusk=True, scale=1.3)
    return Vector((6.6, sy, 0))
