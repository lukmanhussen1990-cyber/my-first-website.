"""Build the MakeHuman (MPFB) characters and save one .blend per character.

Run:  blender -b -P chars.py -- <name|all>   (no --factory-startup: MPFB must be enabled)
Needs MPFB 2 + MakeHuman CC0 asset packs installed (see notes/credits.md).
"""
import bpy, sys, os

OUT = '/opt/work/chars'
TEX = '/opt/assets/custom_tex'
MPFB_DATA = os.path.expanduser('~/.config/blender/4.5/extensions/.user/user_default/mpfb/data')


def age(years):
    # MakeHuman age slider: 0 -> 1y, 0.1875 -> 11y, 0.5 -> 25y, 1 -> 90y
    if years <= 11:
        return (years - 1) / 10 * 0.1875
    if years <= 25:
        return 0.1875 + (years - 11) / 14 * 0.3125
    return 0.5 + (years - 25) / 65 * 0.5


def race(c=1.0, a=0.0, f=0.0):
    return {"caucasian": c, "asian": a, "african": f}


CHARS = {
    "hero": dict(
        phen=dict(gender=1.0, age=age(36), muscle=0.45, weight=0.55, height=0.5, proportions=0.6, race=race(1, 0, 0)),
        skin="toigo_light_skin_male_bronze/toigo_light_skin_male_bronze.mhmat", hair="", brows="eyebrow010/eyebrow010.mhclo",
        clothes=["male_casualsuit01/male_casualsuit01.mhclo", "shoes06/shoes06.mhclo"],
        tex={"male_casualsuit01": TEX + "/hero_shirt_olive.png"}, eyecolor=(0.33, 0.42, 0.50), face=True, subdiv=1),
    "mom": dict(
        phen=dict(gender=0.0, age=age(31), muscle=0.4, weight=0.5, height=0.45, proportions=0.6, cupsize=0.5, race=race(1, 0, 0)),
        skin="young_caucasian_female/young_caucasian_female.mhmat", hair="ponytail01/ponytail01.mhclo", brows="eyebrow004/eyebrow004.mhclo",
        clothes=["female_casualsuit01/female_casualsuit01.mhclo", "shoes02/shoes02.mhclo"],
        tex={"female_casualsuit01": TEX + "/mom_tee_coral.png", "ponytail01": MPFB_DATA + "/hair/ponytail01/mtknife_ponytail01_deep_red"}, eyecolor=(0.30, 0.22, 0.12), face=True, subdiv=1),
    "dad": dict(
        phen=dict(gender=1.0, age=age(34), muscle=0.5, weight=0.55, height=0.55, proportions=0.6, race=race(1, 0, 0)),
        skin="young_caucasian_male2/young_caucasian_male2.mhmat", hair="short02/short02.mhclo", brows="eyebrow001/eyebrow001.mhclo",
        clothes=["male_casualsuit04/male_casualsuit04.mhclo", "shoes04/shoes04.mhclo"],
        tex={"male_casualsuit04": TEX + "/dad_tee_skyblue.png",
             "short02": MPFB_DATA + "/hair/short02/bogdan666_short_02_brown"}, eyecolor=(0.25, 0.17, 0.10), face=True, subdiv=1),
    "baby": dict(
        phen=dict(gender=1.0, age=age(1.2), muscle=0.5, weight=0.65, height=0.5, proportions=0.5, race=race(1, 0, 0)),
        skin="young_caucasian_female/young_caucasian_female.mhmat", hair="short01/short01.mhclo", brows="eyebrow012/eyebrow012.mhclo",
        clothes=["male_worksuit01/male_worksuit01.mhclo", "shoes05/shoes05.mhclo"],
        tex={"short01": TEX + "/baby_hair_blonde.png"}, eyecolor=(0.30, 0.40, 0.55), face=True, subdiv=1),
    "p1": dict(
        phen=dict(gender=1.0, age=age(24), muscle=0.55, weight=0.5, height=0.6, proportions=0.6, race=race(0, 0, 1)),
        skin="young_african_male/young_african_male.mhmat", hair="afro01/afro01.mhclo", brows="eyebrow002/eyebrow002.mhclo",
        clothes=["male_casualsuit06/male_casualsuit06.mhclo", "shoes05/shoes05.mhclo"], tex={}, eyecolor=(0.15, 0.09, 0.05), face=True, subdiv=0),
    "p2": dict(
        phen=dict(gender=0.0, age=age(27), muscle=0.4, weight=0.45, height=0.4, proportions=0.6, race=race(0, 1, 0)),
        skin="young_asian_female/young_asian_female.mhmat", hair="ponytail01/ponytail01.mhclo", brows="eyebrow006/eyebrow006.mhclo",
        clothes=["female_casualsuit02/female_casualsuit02.mhclo", "shoes03/shoes03.mhclo"],
        tex={"ponytail01": MPFB_DATA + "/hair/ponytail01/dariush086_ponytail01_black"}, eyecolor=(0.12, 0.08, 0.05), face=True, subdiv=0),
    "p3": dict(
        phen=dict(gender=1.0, age=age(52), muscle=0.45, weight=0.7, height=0.5, proportions=0.5, race=race(1, 0, 0)),
        skin="old_caucasian_male/old_caucasian_male.mhmat", hair="short02/short02.mhclo", brows="eyebrow003/eyebrow003.mhclo",
        clothes=["male_casualsuit05/male_casualsuit05.mhclo", "shoes01/shoes01.mhclo"],
        tex={"short02": MPFB_DATA + "/hair/short02/bogdan666_short_02_gray"}, eyecolor=(0.35, 0.40, 0.42), face=True, subdiv=0),
    "p4": dict(
        phen=dict(gender=0.0, age=age(68), muscle=0.35, weight=0.6, height=0.4, proportions=0.5, race=race(1, 0, 0)),
        skin="old_caucasian_female/old_caucasian_female.mhmat", hair="braid01/braid01.mhclo", brows="eyebrow005/eyebrow005.mhclo",
        clothes=["female_elegantsuit01/female_elegantsuit01.mhclo", "shoes01/shoes01.mhclo"], tex={"braid01": MPFB_DATA + "/hair/braid01/toigo_braid01_gray"}, eyecolor=(0.3, 0.3, 0.3), face=True, subdiv=0),
    "p5": dict(
        phen=dict(gender=1.0, age=age(29), muscle=0.5, weight=0.45, height=0.55, proportions=0.6, race=race(0.6, 0.4, 0)),
        skin="young_asian_male/young_asian_male.mhmat", hair="short04/short04.mhclo", brows="eyebrow007/eyebrow007.mhclo",
        clothes=["male_casualsuit02/male_casualsuit02.mhclo", "shoes06/shoes06.mhclo"],
        tex={"short04": MPFB_DATA + "/hair/short04/toigo_short_04_brown"}, eyecolor=(0.12, 0.08, 0.05), face=True, subdiv=0),
}


def find_png(path_or_dir, prefer=("diffuse", "")):
    if os.path.isfile(path_or_dir):
        return path_or_dir
    pngs = [f for f in os.listdir(path_or_dir) if f.lower().endswith('.png') and 'normal' not in f.lower() and 'ao' not in f.lower().split('_')[-1]]
    return os.path.join(path_or_dir, pngs[0]) if pngs else None


def swap_textures(objs, mapping):
    for o in objs:
        for key, newpath in mapping.items():
            if key.lower() not in o.name.lower():
                continue
            png = find_png(newpath)
            img = bpy.data.images.load(png, check_existing=True)
            for slot in o.material_slots:
                m = slot.material
                if not m or not m.use_nodes:
                    continue
                for n in m.node_tree.nodes:
                    if n.type == 'TEX_IMAGE' and n.image and ('diffuse' in n.image.name.lower() or n.label.lower().startswith('diffuse') or 'diffuse' in n.name.lower()):
                        print('  swap', o.name, m.name, n.image.name, '->', os.path.basename(png))
                        n.image = img


def build(name):
    from bl_ext.user_default.mpfb.services import HumanService, FaceService
    spec = CHARS[name]
    bpy.ops.wm.read_homefile(use_empty=True)
    phen = {"gender": 0.5, "age": 0.5, "muscle": 0.5, "weight": 0.5, "proportions": 0.5, "height": 0.5,
            "cupsize": 0.5, "firmness": 0.5, "race": race()}
    phen.update(spec["phen"])
    info = {
        "name": name, "phenotype": phen, "rig": "default",
        "eyes": "high-poly/high-poly.mhclo", "eyebrows": spec["brows"], "eyelashes": "eyelashes02/eyelashes02.mhclo",
        "teeth": "teeth_base/teeth_base.mhclo", "tongue": "tongue01/tongue01.mhclo", "hair": spec["hair"], "proxy": "",
        "targets": [], "clothes": spec["clothes"], "skin_mhmat": spec["skin"], "skin_material_type": "ENHANCED_SSS",
        "eyes_material_type": "PROCEDURAL_EYES", "skin_material_settings": {}, "eyes_material_settings": {},
        "expressions": [], "clothes_material_type": "MAKESKIN",
    }
    settings = HumanService.get_default_deserialization_settings()
    settings["subdiv_levels"] = spec["subdiv"]
    settings["material_instances"] = "NEVER"
    body = HumanService.deserialize_from_dict(info, settings)
    if spec.get("face"):
        FaceService.load_targets(body, load_microsoft_visemes=False, load_arkit_faceunits=True)
        FaceService.interpolate_targets(body)
    kids = [o for o in bpy.data.objects if o.type == 'MESH']
    swap_textures(kids, spec["tex"])
    # eye colour (procedural eyes)
    for o in kids:
        if 'eyes' in o.name.lower() and 'brow' not in o.name.lower() and 'lash' not in o.name.lower():
            for slot in o.material_slots:
                if slot.material and slot.material.use_nodes:
                    for n in slot.material.node_tree.nodes:
                        if n.type == 'GROUP' and 'IrisMinorColor' in n.inputs:
                            c = spec["eyecolor"]
                            n.inputs['IrisMinorColor'].default_value = (c[0], c[1], c[2], 1)
                            if 'IrisMajorColor' in n.inputs:
                                n.inputs['IrisMajorColor'].default_value = (c[0] * 0.6, c[1] * 0.6, c[2] * 0.6, 1)
    col = bpy.data.collections.new('CH_' + name)
    bpy.context.scene.collection.children.link(col)
    for o in list(bpy.context.scene.collection.objects):
        bpy.context.scene.collection.objects.unlink(o)
        col.objects.link(o)
    print('OBJECTS', name, [(o.name, o.type) for o in col.objects])
    bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/{name}.blend', compress=True)


if __name__ == '__main__':
    which = sys.argv[sys.argv.index('--') + 1]
    for n in (CHARS if which == 'all' else which.split(',')):
        build(n)
