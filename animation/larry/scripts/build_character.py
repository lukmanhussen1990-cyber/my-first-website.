# Builds one MakeHuman character with MPFB (CC0/CC-BY community assets) and saves it as a .blend.
# Usage: blender -b --python build_character.py -- <name> <out.blend>
import bpy, sys, os, json

argv = sys.argv[sys.argv.index("--") + 1:]
NAME, OUT = argv[0], argv[1]

from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.faceservice import FaceService
from bl_ext.user_default.mpfb.services.objectservice import ObjectService

CAU = {"caucasian": 1.0, "african": 0.0, "asian": 0.0}
AFR = {"caucasian": 0.05, "african": 0.95, "asian": 0.0}
MIX = {"caucasian": 0.5, "african": 0.3, "asian": 0.2}

BASE = dict(eyes="high-poly.mhclo", eyebrows="eyebrow001.mhclo", eyelashes="eyelashes01.mhclo",
            teeth="teeth_base.mhclo", tongue="tongue01.mhclo")

# tint: clothes asset name fragment -> RGB the garment should read as (keeps texture shading)
SPECS = {
    "you": dict(
        phenotype=dict(gender=1.0, age=0.5, muscle=0.55, weight=0.45, height=0.55, proportions=0.6, race=CAU),
        skin="young_caucasian_male.mhmat", hair="short02.mhclo",
        clothes=["elvs_male_shirt_tie_tucked1.mhclo", "toigo_wool_pants.mhclo", "shoes04.mhclo"],
        eye_mat="brownlight.mhmat",
        tint={"shirt_tie": (0.55, 0.72, 0.92), "wool_pants": (0.16, 0.17, 0.2)},
    ),
    "larry": dict(
        phenotype=dict(gender=1.0, age=0.78, muscle=0.3, weight=0.82, height=0.38, proportions=0.35, race=CAU),
        skin="middleage_caucasian_male.mhmat", hair="short04.mhclo",
        clothes=["namuhekam_male_polo_shirt.mhclo", "toigo_wool_pants.mhclo", "shoes01.mhclo",
                 "grinsegold_moustache.mhclo", "frankyaye_glasses_library_male.mhclo"],
        eye_mat="grey.mhmat",
        tint={"polo": (0.78, 0.52, 0.08), "wool_pants": (0.3, 0.22, 0.14), "moustache": (0.16, 0.12, 0.1)},
    ),
    "larry_b": dict(
        phenotype=dict(gender=1.0, age=0.78, muscle=0.3, weight=0.82, height=0.38, proportions=0.35, race=CAU),
        skin="middleage_caucasian_male.mhmat", hair="short04.mhclo",
        clothes=["namuhekam_male_polo_shirt.mhclo", "toigo_wool_pants.mhclo", "shoes01.mhclo",
                 "grinsegold_moustache.mhclo", "frankyaye_glasses_library_male.mhclo"],
        tint={"polo": (0.78, 0.52, 0.08), "wool_pants": (0.3, 0.22, 0.14), "moustache": (0.16, 0.12, 0.1)},
    ),
    "you_sun": dict(
        phenotype=dict(gender=1.0, age=0.5, muscle=0.55, weight=0.45, height=0.55, proportions=0.6, race=CAU),
        skin="young_caucasian_male.mhmat", hair="short02.mhclo",
        clothes=["elvs_crude_t-shirt_male.mhclo", "cortu_jeans_shorts.mhclo", "elvs_ladies_sunglass1.mhclo"],
        tint={"crude_t-shirt": (0.95, 0.95, 0.95)},
    ),
    "you_pj": dict(
        phenotype=dict(gender=1.0, age=0.5, muscle=0.55, weight=0.45, height=0.55, proportions=0.6, race=CAU),
        skin="young_caucasian_male.mhmat", hair="short02.mhclo",
        clothes=["elvs_crude_t-shirt_male.mhclo"],
        tint={"crude_t-shirt": (0.95, 0.95, 0.95)},
    ),
    "cop": dict(
        phenotype=dict(gender=1.0, age=0.55, muscle=0.65, weight=0.6, height=0.6, proportions=0.6, race=MIX),
        skin="middleage_caucasian_male.mhmat", hair="short04.mhclo",
        clothes=["elvs_male_shirt_untucked_bd1.mhclo", "toigo_wool_pants.mhclo", "shoes03.mhclo"],
        eye_mat="brown.mhmat",
        tint={"untucked": (0.1, 0.14, 0.3), "wool_pants": (0.07, 0.08, 0.15)},
    ),
    "bodyguard": dict(
        phenotype=dict(gender=1.0, age=0.55, muscle=1.0, weight=0.85, height=1.0, proportions=0.85, race=AFR),
        skin="middleage_african_male.mhmat", hair="",
        clothes=["male_elegantsuit01.mhclo", "shoes04.mhclo", "elvs_ladies_sunglass1.mhclo"],
        eye_mat="brown.mhmat",
        tint={},
    ),
    "soldier": dict(
        phenotype=dict(gender=1.0, age=0.45, muscle=0.75, weight=0.5, height=0.6, proportions=0.6, race=MIX),
        skin="young_caucasian_male2.mhmat", hair="short01.mhclo",
        clothes=["drednicolson_short-tail_camo_tee.mhclo", "cortu_cargo_pants.mhclo", "culturalibre_male_boots.mhclo",
                 "mrgreaterthan_m1_helmet.mhclo"],
        eye_mat="brown.mhmat",
        tint={"cargo": (0.28, 0.31, 0.2), "boots": (0.12, 0.1, 0.08)},
    ),
    "soldier2": dict(
        phenotype=dict(gender=1.0, age=0.4, muscle=0.8, weight=0.55, height=0.7, proportions=0.6, race=AFR),
        skin="young_african_male.mhmat", hair="short01.mhclo",
        clothes=["drednicolson_short-tail_camo_tee.mhclo", "cortu_cargo_pants.mhclo", "culturalibre_male_boots.mhclo",
                 "mrgreaterthan_m1_helmet.mhclo"],
        eye_mat="brown.mhmat",
        tint={"cargo": (0.28, 0.31, 0.2), "boots": (0.12, 0.1, 0.08)},
    ),
    "larry_soldier": dict(
        phenotype=dict(gender=1.0, age=0.78, muscle=0.3, weight=0.82, height=0.38, proportions=0.35, race=CAU),
        skin="middleage_caucasian_male.mhmat", hair="",
        clothes=["drednicolson_short-tail_camo_tee.mhclo", "cortu_cargo_pants.mhclo", "culturalibre_male_boots.mhclo",
                 "mrgreaterthan_m1_helmet.mhclo", "grinsegold_moustache.mhclo", "frankyaye_glasses_library_male.mhclo"],
        eye_mat="grey.mhmat",
        tint={"cargo": (0.28, 0.31, 0.2), "boots": (0.12, 0.1, 0.08), "moustache": (0.16, 0.12, 0.1)},
    ),
    # ---------------------------------------------------------------- episode 2
    # DALE FROM IT (episode 2), designed from the user's reference stills of the viral "Dale" shorts:
    # a slim Black man of average height, slicked-back short dark hair, grey utility jacket with chest pockets over
    # a dark striped shirt, blue jeans, brown leather shoes. All CC0 MakeHuman system assets.
    "dale": dict(
        phenotype=dict(gender=1.0, age=0.5, muscle=0.5, weight=0.42, height=0.68, proportions=0.6, race=AFR),
        skin="young_african_male.mhmat", hair="short04.mhclo",
        clothes=["male_casualsuit05.mhclo", "shoes01.mhclo"],
        eye_mat="brown.mhmat",
        tint={},
    ),
    # matching T-shirts (episode 2): same Dale in a white tee + jeans; the shot attaches the "your face" print
    "dale_tee": dict(
        phenotype=dict(gender=1.0, age=0.5, muscle=0.5, weight=0.42, height=0.68, proportions=0.6, race=AFR),
        skin="young_african_male.mhmat", hair="short04.mhclo",
        clothes=["male_casualsuit06.mhclo", "shoes01.mhclo"],
        eye_mat="brown.mhmat",
        tint={},
    ),
    "larry_tee": dict(
        phenotype=dict(gender=1.0, age=0.78, muscle=0.3, weight=0.82, height=0.38, proportions=0.35, race=CAU),
        skin="middleage_caucasian_male.mhmat", hair="short04.mhclo",
        clothes=["elvs_crude_t-shirt_male.mhclo", "toigo_wool_pants.mhclo", "shoes01.mhclo",
                 "grinsegold_moustache.mhclo", "frankyaye_glasses_library_male.mhclo"],
        eye_mat="grey.mhmat",
        tint={"crude_t-shirt": (0.95, 0.95, 0.95), "wool_pants": (0.3, 0.22, 0.14), "moustache": (0.16, 0.12, 0.1)},
    ),
    # you, seventy years later (hospital bed)
    "you_old": dict(
        phenotype=dict(gender=1.0, age=1.0, muscle=0.35, weight=0.4, height=0.5, proportions=0.6, race=CAU),
        skin="old_caucasian_male.mhmat", hair="short02.mhclo",
        clothes=["elvs_crude_t-shirt_male.mhclo"],
        tint={"crude_t-shirt": (0.78, 0.86, 0.95), "short02": (0.75, 0.75, 0.77)},
    ),
    # ---------------------------------------------------------------- episode 3 (supporting cast + Larry variant)
    # HR lady: middle-aged, grey trouser suit, bob haircut
    "hr": dict(
        phenotype=dict(gender=0.0, age=0.62, muscle=0.35, weight=0.55, height=0.45, proportions=0.55, race=CAU),
        skin="middleage_caucasian_female.mhmat", hair="bob02.mhclo",
        clothes=["toigo_female_suit.mhclo", "toigo_ankle_boots_female.mhclo"],
        tint={"female_suit": (0.32, 0.33, 0.38), "bob02": (0.32, 0.2, 0.12)},
    ),
    # Larry the monk: same Larry (body, face, moustache, glasses), head shaved, brown hooded robe-ish top + brown trousers
    "larry_monk": dict(
        phenotype=dict(gender=1.0, age=0.78, muscle=0.3, weight=0.82, height=0.38, proportions=0.35, race=CAU),
        skin="middleage_caucasian_male.mhmat", hair="",
        clothes=["elvs_hooded_sweat_jacket1.mhclo", "toigo_wool_pants.mhclo", "shoes01.mhclo",
                 "grinsegold_moustache.mhclo", "frankyaye_glasses_library_male.mhclo"],
        eye_mat="grey.mhmat",
        tint={"hooded_sweat": (0.42, 0.24, 0.1), "wool_pants": (0.36, 0.22, 0.1), "moustache": (0.16, 0.12, 0.1)},
    ),
    # ---------------------------------------------------------------- the reference guy (user's reference video, Dec 2026)
    "you_ref": dict(        # thick dark hair with a fringe, young round face, thick brows, white tee, jeans, white sneakers
        phenotype=dict(gender=1.0, age=0.36, muscle=0.5, weight=0.5, height=0.55, proportions=0.6,
                       race={"caucasian": 0.85, "african": 0.05, "asian": 0.1}),
        skin="toigo_light_skin_male_bronze.mhmat", hair="short02.mhclo", eyebrows="mindfront_eyebrows_05.mhclo",
        clothes=["elvs_crude_t-shirt_male.mhclo", "toigo_wool_pants.mhclo", "shoes05.mhclo"],
        tint={"crude_t-shirt": (0.95, 0.95, 0.95), "wool_pants": (0.12, 0.2, 0.38), "short02": (0.02, 0.016, 0.013),
              "mindfront_eyebrows": (0.03, 0.022, 0.016)},
    ),
    "you_ref_pj": dict(     # the reference guy in bed: white tee + pale-blue pyjama trousers, barefoot
        phenotype=dict(gender=1.0, age=0.36, muscle=0.5, weight=0.5, height=0.55, proportions=0.6,
                       race={"caucasian": 0.85, "african": 0.05, "asian": 0.1}),
        skin="toigo_light_skin_male_bronze.mhmat", hair="short02.mhclo", eyebrows="mindfront_eyebrows_05.mhclo",
        clothes=["elvs_crude_t-shirt_male.mhclo", "toigo_wool_pants.mhclo"],
        tint={"crude_t-shirt": (0.95, 0.95, 0.95), "wool_pants": (0.62, 0.76, 0.98), "short02": (0.02, 0.016, 0.013),
              "mindfront_eyebrows": (0.03, 0.022, 0.016)},
    ),
    "dale_ref": dict(       # the reference's Dale: same skin as Dale, tall and lanky, younger, cornrows, dark jacket + jeans
        phenotype=dict(gender=1.0, age=0.42, muscle=0.5, weight=0.3, height=0.72, proportions=0.62, race=AFR),
        skin="young_african_male.mhmat", hair="elvs_braided_rows.mhclo",
        clothes=["male_casualsuit05.mhclo", "shoes05.mhclo"],
        tint={"braided_rows": (0.035, 0.028, 0.022)},
    ),
    # ---------------------------------------------------------------- episode 4 (you: night + casual)
    "you_night": dict(      # pyjamas: white tee + pale-blue pyjama trousers, barefoot
        phenotype=dict(gender=1.0, age=0.5, muscle=0.55, weight=0.45, height=0.55, proportions=0.6, race=CAU),
        skin="young_caucasian_male.mhmat", hair="short02.mhclo",
        clothes=["elvs_crude_t-shirt_male.mhclo", "toigo_wool_pants.mhclo"],
        tint={"crude_t-shirt": (0.95, 0.95, 0.95), "wool_pants": (0.68, 0.8, 1.0)},
    ),
    "you_casual": dict(     # light-blue shirt + jeans (the "no underwear" days)
        phenotype=dict(gender=1.0, age=0.5, muscle=0.55, weight=0.45, height=0.55, proportions=0.6, race=CAU),
        skin="young_caucasian_male.mhmat", hair="short02.mhclo",
        clothes=["male_casualsuit01.mhclo", "shoes04.mhclo"],
        tint={},
    ),
    # ---------------------------------------------------------------- episode 5 (you in orbit)
    "you_astro": dict(      # station crew wear: navy polo + khaki cargo pants + boots
        phenotype=dict(gender=1.0, age=0.5, muscle=0.55, weight=0.45, height=0.55, proportions=0.6, race=CAU),
        skin="young_caucasian_male.mhmat", hair="short02.mhclo",
        clothes=["namuhekam_male_polo_shirt.mhclo", "cortu_cargo_pants.mhclo", "culturalibre_male_boots.mhclo"],
        eye_mat="brownlight.mhmat",
        tint={"polo": (0.08, 0.14, 0.38), "cargo": (0.55, 0.5, 0.38), "boots": (0.12, 0.1, 0.08)},
    ),
    # ---------------------------------------------------------------- episode 6 (the family road trip)
    "wife": dict(           # your wife: friendly, wavy bob, casual blouse + jeans look
        phenotype=dict(gender=0.0, age=0.47, muscle=0.4, weight=0.45, height=0.5, proportions=0.6, race=CAU),
        skin="young_caucasian_female.mhmat", hair=("elvs_wavy_bob*.mhclo", "bob02.mhclo"),
        clothes=["elvs_ladies_tank1.mhclo", "cortu_jeans_shorts.mhclo", "toigo_flats.mhclo"],
        tint={"wavy_bob": (0.36, 0.22, 0.12), "ladies_tank": (0.95, 0.38, 0.32)},
    ),
    "kid_boy": dict(        # your son, ~9: orange tee, denim shorts
        phenotype=dict(gender=1.0, age=0.14, muscle=0.5, weight=0.5, height=0.5, proportions=0.5, race=CAU),
        skin="young_caucasian_male.mhmat", hair="short02.mhclo",
        clothes=["elvs_crude_t-shirt_male.mhclo", "cortu_jeans_shorts.mhclo", "shoes03.mhclo"],
        tint={"crude_t-shirt": (1.0, 0.42, 0.05), "short02": (0.45, 0.28, 0.12)},
    ),
    "kid_girl": dict(       # your daughter, ~7: pink tee, ponytail
        phenotype=dict(gender=0.0, age=0.11, muscle=0.5, weight=0.5, height=0.5, proportions=0.5, race=CAU),
        skin="young_caucasian_female.mhmat", hair=("ponytail01.mhclo", "braid01.mhclo"),
        clothes=["joepal_crude_t-shirt_female.mhclo", "cortu_jeans_shorts.mhclo", "toigo_flats.mhclo"],
        tint={"crude_t-shirt": (1.0, 0.45, 0.7)},
    ),
    # ---------------------------------------------------------------- episode 7 (Dale in prison)
    "dale_jail": dict(      # same Dale, orange prison jumpsuit (work overalls tinted orange)
        phenotype=dict(gender=1.0, age=0.5, muscle=0.5, weight=0.42, height=0.68, proportions=0.6, race=AFR),
        skin="young_african_male.mhmat", hair="short04.mhclo",
        clothes=["male_worksuit01.mhclo", "shoes01.mhclo"], eye_mat="brown.mhmat",
        tint={"worksuit": (1.0, 0.4, 0.06)},
    ),
    # ---------------------------------------------------------------- episode 8 (Dale's deck)
    "you_work": dict(       # you in blue work overalls + boots (like the reference)
        phenotype=dict(gender=1.0, age=0.5, muscle=0.55, weight=0.45, height=0.55, proportions=0.6, race=CAU),
        skin="young_caucasian_male.mhmat", hair="short02.mhclo",
        clothes=["male_worksuit01.mhclo", "culturalibre_male_boots.mhclo"], eye_mat="brownlight.mhmat",
        tint={"worksuit": (0.05, 0.16, 0.5), "boots": (0.14, 0.11, 0.08)},
    ),
    # the professional butcher: huge, bald, butcher whites (work overalls tinted white)
    "butcher": dict(
        phenotype=dict(gender=1.0, age=0.6, muscle=0.9, weight=0.85, height=0.85, proportions=0.7, race=MIX),
        skin="middleage_caucasian_male.mhmat", hair="",
        clothes=["male_worksuit01.mhclo", "shoes04.mhclo"],
        eye_mat="brown.mhmat",
        tint={"worksuit": (0.93, 0.93, 0.92)},
    ),
}
# ---------------------------------------------------------------- episode 24 (Dale can't wipe his own butt): the same
# characters with their trousers down round the ankles (see pants_down below) - nothing else changes
SPECS["dale_ref_down"] = dict(SPECS["dale_ref"], post="pants_down", pants="casualsuit05")
SPECS["larry_down"] = dict(SPECS["larry"], post="pants_down", pants="wool_pants", top="polo_shirt")


def _pick(entry):
    """An asset entry is a file name, or a tuple of candidates (names or glob patterns) tried in order against
    the MPFB data folder; the first that exists wins (episode-1 recipes only use plain names, so they are unaffected)."""
    if isinstance(entry, str):
        return entry
    import glob
    root = os.path.expanduser("~/.config/blender/4.5/extensions/.user/user_default/mpfb/data")
    for cand in entry:
        hits = sorted(glob.glob(os.path.join(root, "**", cand), recursive=True))
        if hits:
            print("PICKED", os.path.basename(hits[0]), "for", entry)
            return os.path.basename(hits[0])
    print("NO_MATCH", entry)
    return None


spec = dict(SPECS[NAME])
spec["skin"] = _pick(spec["skin"])
spec["clothes"] = [c for c in (_pick(e) for e in spec["clothes"]) if c]
bpy.ops.wm.read_homefile(use_empty=True)

human_info = HumanService._create_default_human_info_dict()
human_info.update(BASE)
if spec.get("eyebrows"):
    human_info["eyebrows"] = spec["eyebrows"]
human_info["name"] = NAME
human_info["phenotype"] = spec["phenotype"]
human_info["skin_mhmat"] = spec["skin"]
human_info["skin_material_type"] = "ENHANCED_SSS"
human_info["eyes_material_type"] = "PROCEDURAL_EYES"
BROWN = {"IrisMajorColor": [0.32, 0.17, 0.07, 1.0], "IrisMinorColor": [0.09, 0.045, 0.02, 1.0]}
GREYBLUE = {"IrisMajorColor": [0.36, 0.45, 0.5, 1.0], "IrisMinorColor": [0.1, 0.13, 0.16, 1.0]}
human_info["eyes_material_settings"] = GREYBLUE if NAME.startswith("larry") else BROWN
human_info["hair"] = _pick(spec["hair"]) if spec["hair"] else spec["hair"]
human_info["clothes"] = spec["clothes"]
human_info["rig"] = "cmu_mb"

settings = HumanService.get_default_deserialization_settings()
settings["subdiv_levels"] = 1
basemesh = HumanService.deserialize_from_dict(human_info, settings)

# Facial animation targets: ARKit face units + visemes, transferred onto teeth/brows/lashes/moustache.
try:
    FaceService.load_targets(basemesh, load_microsoft_visemes=True, load_meta_visemes=False, load_arkit_faceunits=True)
    FaceService.interpolate_targets(basemesh)
except Exception as e:  # keep going even if face units fail
    print("FACE_TARGETS_FAILED", e)

rig = basemesh.parent
print("RIG", rig.name if rig else None)
for o in bpy.data.objects:
    print("OBJ", o.name, o.type, "parent=", o.parent.name if o.parent else None,
          "mats=", [m.name for m in getattr(o.data, "materials", [])] if o.type == "MESH" else "")
    if o.type == "MESH" and o.data.shape_keys:
        print("   shapekeys", len(o.data.shape_keys.key_blocks))

# --- tint clothes: flat colour x (texture luminance normalised by its mean) -> keeps folds/stitching
import numpy as np
def _mean_lum(img):
    try:
        px = np.empty(len(img.pixels), dtype=np.float32); img.pixels.foreach_get(px)
        px = px.reshape(-1, 4)
        px = px[px[:, 3] > 0.5] if (px[:, 3] > 0.5).any() else px
        lum = px[:, 0] * 0.2126 + px[:, 1] * 0.7152 + px[:, 2] * 0.0722
        return float(np.clip(lum.mean(), 0.02, 1.0))
    except Exception as e:
        print("LUM_FAIL", e); return 0.5

def tint_material(mat, rgb):
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        print("NO_BSDF", mat.name, [n.type for n in nt.nodes]); return
    inp = bsdf.inputs["Base Color"]
    src = inp.links[0].from_socket if inp.links else None
    img_node = src.node if (src is not None and src.node.type == "TEX_IMAGE") else next((n for n in nt.nodes if n.type == "TEX_IMAGE"), None)
    mean = _mean_lum(img_node.image) if (img_node and img_node.image) else 0.5
    bw = nt.nodes.new("ShaderNodeRGBToBW")
    gain = nt.nodes.new("ShaderNodeMath"); gain.operation = "MULTIPLY"; gain.inputs[1].default_value = 1.0 / mean
    soft = nt.nodes.new("ShaderNodeMapRange")  # compress contrast a little so tint reads as fabric, not noise
    soft.inputs["From Min"].default_value = 0.0; soft.inputs["From Max"].default_value = 2.0
    soft.inputs["To Min"].default_value = 0.35; soft.inputs["To Max"].default_value = 1.45
    mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0
    mul.inputs[7].default_value = (*rgb, 1.0)
    if src is not None:
        nt.links.new(src, bw.inputs[0])
    else:
        bw.inputs[0].default_value = (*inp.default_value[:3], 1.0)
    nt.links.new(bw.outputs[0], gain.inputs[0])
    nt.links.new(gain.outputs[0], soft.inputs["Value"])
    nt.links.new(soft.outputs[0], mul.inputs[6])
    nt.links.new(mul.outputs[2], inp)
    print("TINTED", mat.name, rgb, "mean", round(mean, 3))

for o in bpy.data.objects:
    if o.type != "MESH":
        continue
    for frag, rgb in spec["tint"].items():
        if frag in o.name.lower() or any(frag in (m.name.lower() if m else "") for m in o.data.materials):
            for m in o.data.materials:
                if m and m.use_nodes:
                    tint_material(m, rgb)

# glasses: make lenses clear
for o in bpy.data.objects:
    if o.type == "MESH" and "glasses" in o.name.lower() and "sunglass" not in o.name.lower():
        for m in o.data.materials:
            if not m or not m.use_nodes: continue
            b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if b:
                m.blend_method = "HASHED" if hasattr(m, "blend_method") else None

# sunglasses: dark glossy lenses
for o in bpy.data.objects:
    if o.type == "MESH" and "sunglass" in o.name.lower():
        for m in o.data.materials:
            if not m or not m.use_nodes: continue
            b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if b:
                for l in list(b.inputs["Base Color"].links): m.node_tree.links.remove(l)
                for l in list(b.inputs["Alpha"].links): m.node_tree.links.remove(l)
                b.inputs["Base Color"].default_value = (0.01, 0.01, 0.012, 1); b.inputs["Alpha"].default_value = 1.0
                b.inputs["Roughness"].default_value = 0.08; b.inputs["Metallic"].default_value = 0.6
                print("DARK_LENS", m.name)

# Eye colour
eyes = ObjectService.find_object_of_type_amongst_nearest_relatives(basemesh, "Eyes")
print("EYES", eyes.name if eyes else None)


# ---------------------------------------------------------------- trousers down (episode 24)
def pants_down(rig, spec):
    """The trousers come down: they leave the legs and lie bunched round the ankles (a new mesh skinned to the shins,
    textured from the trousers' own patch of their texture), the legs show, and boxer shorts (a separate object,
    '<name>.boxers', shaped from the body itself: white with red dots and a red waistband) cover the hips. Shots
    hide the boxers when they are down with the trousers (on the toilet)."""
    import bmesh, random
    from mathutils import Vector
    rnd = random.Random(24)
    B = rig.data.bones
    bone_names = {b.name for b in B}
    hip_z, knee_z = B["LeftUpLeg"].head_local.z, B["LeftLeg"].head_local.z
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    body = next(o for o in meshes if o.name.endswith(".body"))
    # the body's shape: MPFB keeps the phenotype (height, weight, proportions...) as shape keys over a neutral basis,
    # so every measurement uses the basis with the active keys mixed in
    import numpy as np
    nb = len(body.data.vertices)
    skd = body.data.shape_keys
    base = np.empty(nb * 3, np.float32); skd.reference_key.data.foreach_get("co", base); base = base.reshape(-1, 3)
    BCO = base.copy()
    for kb in skd.key_blocks:
        if kb == skd.reference_key or kb.value == 0 or kb.mute:
            continue
        kc = np.empty(nb * 3, np.float32); kb.data.foreach_get("co", kc)
        BCO += kb.value * (kc.reshape(-1, 3) - base)
    bz = BCO[:, 2]
    pants = next(o for o in meshes if spec["pants"] in o.name)
    shoes = next((o for o in meshes if "shoes" in o.name), None)
    top = next((o for o in meshes if spec.get("top") and spec["top"] in o.name), None)

    # 1. the trouser vertices: the whole object, or (one mesh for the whole suit) the loose parts reaching below the knee
    bm = bmesh.new(); bm.from_mesh(pants.data); bm.verts.ensure_lookup_table()
    part = [-1] * len(bm.verts); k = 0
    for v in bm.verts:
        if part[v.index] >= 0:
            continue
        stack = [v]; part[v.index] = k
        while stack:
            x = stack.pop()
            for e in x.link_edges:
                y = e.other_vert(x)
                if part[y.index] < 0:
                    part[y.index] = k; stack.append(y)
        k += 1
    low = {}
    for v in bm.verts:
        low[part[v.index]] = min(low.get(part[v.index], 9.0), v.co.z)
    legs = {p for p, z in low.items() if z < knee_z}
    whole = len(legs) == len(low)
    others = [v.co.z for v in bm.verts if part[v.index] not in legs]
    hem_top = min(others) if others else min(v.co.z for v in top.data.vertices)
    # the denim/cloth patch on the front of the left knee: the pile is textured from its middle
    uv = bm.loops.layers.uv.active
    us, vs = [], []
    for f in bm.faces:
        c = f.calc_center_median()
        if part[f.verts[0].index] in legs and c.x > 0.03 and c.y < 0 and abs(c.z - (knee_z + 0.1)) < 0.12:
            for l in f.loops:
                us.append(l[uv].uv.x); vs.append(l[uv].uv.y)
    cu, cv = (min(us) + max(us)) / 2, (min(vs) + max(vs)) / 2
    hu, hv = (max(us) - min(us)) * 0.22, (max(vs) - min(vs)) * 0.22
    cloth = pants.data.materials[0]
    if whole:
        bm.free()
    else:
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if part[v.index] in legs], context="VERTS")
        bm.to_mesh(pants.data); bm.free()

    # 2. the legs show (below a little over the jacket/shirt hem: the boxers overlap under it)
    unhide = hem_top + 0.03
    for md in list(body.modifiers):
        if md.type == "MASK" and spec["pants"] in md.vertex_group:
            if whole:
                body.modifiers.remove(md)
            else:
                body.vertex_groups[md.vertex_group].remove([int(i) for i in np.nonzero(bz < unhide)[0]])
    if whole:
        bpy.data.objects.remove(pants, do_unlink=True)

    # 3. boxers, from the body's own hip and upper-thigh vertices, pushed out (looser at the leg openings)
    names = {g.index: g.name for g in body.vertex_groups}
    bodyg = body.vertex_groups.get("body")
    crotch_z = min((float(BCO[v.index, 2]) for v in body.data.vertices
                    if abs(BCO[v.index, 0]) < 0.015 and knee_z < BCO[v.index, 2] < hip_z
                    and (bodyg is None or any(g.group == bodyg.index and g.weight > 0.5 for g in v.groups))),
                   default=hip_z - 0.08)
    hem_z = crotch_z - 0.42 * (crotch_z - knee_z)        # boxer legs end ~40% of the way from the crotch to the knee
    waist_z = min(hip_z + 0.09, hem_top + 0.045)
    hipset = {"Hips", "LHipJoint", "RHipJoint", "LeftUpLeg", "RightUpLeg", "LowerBack"}
    keep = set()
    for v in body.data.vertices:
        if not hem_z <= BCO[v.index, 2] <= waist_z:
            continue
        if bodyg is not None and not any(g.group == bodyg.index and g.weight > 0.5 for g in v.groups):
            continue
        bg = [g for g in v.groups if names[g.group] in bone_names]
        if bg and names[max(bg, key=lambda g: g.weight).group] in hipset:
            keep.add(v.index)
    bx = body.copy(); bx.data = body.data.copy()
    bx.name = bx.data.name = f"{NAME}.boxers"
    for c in body.users_collection:
        c.objects.link(bx)
    bx.shape_key_clear()
    bx.data.vertices.foreach_set("co", BCO.ravel())        # the boxers take the character's shape, not the basis
    bx.modifiers.clear()
    am = bx.modifiers.new("Armature", "ARMATURE"); am.object = rig
    bm = bmesh.new(); bm.from_mesh(bx.data); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in keep], context="VERTS")
    bm.normal_update()
    for v in bm.verts:
        t = min(1.0, max(0.0, (crotch_z - v.co.z) / max(1e-3, crotch_z - hem_z)))
        v.co += v.normal * (0.009 + 0.016 * t * t)
    for f in bm.faces:
        f.smooth = True
        f.material_index = 1 if f.calc_center_median().z > waist_z - 0.028 else 0
    bm.to_mesh(bx.data); bm.free()
    lo = [min(v.co[i] for v in bx.data.vertices) for i in range(3)]
    hi = [max(v.co[i] for v in bx.data.vertices) for i in range(3)]
    fab = bpy.data.materials.new(f"{NAME}.boxers"); fab.use_nodes = True
    nt = fab.node_tree; bs = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = tuple((hi[i] - lo[i]) * 22.0 for i in range(3))   # ~4.5 cm apart, round
    vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.voronoi_dimensions = "3D"
    vo.inputs["Randomness"].default_value = 0.0                                          # a regular polka-dot grid
    lt = nt.nodes.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = 0.3
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
    mx.inputs[6].default_value = (0.93, 0.93, 0.92, 1); mx.inputs[7].default_value = (0.78, 0.04, 0.07, 1)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); nt.links.new(mp.outputs[0], vo.inputs["Vector"])
    nt.links.new(vo.outputs["Distance"], lt.inputs[0]); nt.links.new(lt.outputs[0], mx.inputs["Factor"])
    nt.links.new(mx.outputs[2], bs.inputs["Base Color"])
    bs.inputs["Roughness"].default_value = 0.9
    band = bpy.data.materials.new(f"{NAME}.boxers_band"); band.use_nodes = True
    bb = band.node_tree.nodes["Principled BSDF"]
    bb.inputs["Base Color"].default_value = (0.7, 0.04, 0.06, 1); bb.inputs["Roughness"].default_value = 0.75
    bx.data.materials.clear(); bx.data.materials.append(fab); bx.data.materials.append(band)
    bx.modifiers.new("Subdivision", "SUBSURF").levels = 0

    # 4. the trousers bunched round the ankles: a few lumpy folds round each shin above the shoe, and the seat of the
    # trousers sagging between the legs; skinned to the shins (the sagging part shared between them)
    shoe_top = max(v.co.z for v in shoes.data.vertices) if shoes else B["LeftLeg"].tail_local.z + 0.12
    shoe_top = min(shoe_top, B["LeftLeg"].tail_local.z + 0.17)
    bm = bmesh.new()
    dl = bm.verts.layers.deform.verify()
    uvl = bm.loops.layers.uv.verify()
    gi = {}
    pile = bpy.data.objects.new(f"{NAME}.pants_down", bpy.data.meshes.new(f"{NAME}.pants_down"))
    for c in body.users_collection:
        c.objects.link(pile)
    for nm in ("LeftLeg", "RightLeg"):
        gi[nm] = pile.vertex_groups.new(name=nm).index

    def pp(x):                                     # ping-pong 0..1..0: no texture seam where the tube closes
        x = x % 1.0
        return 2 * x if x < 0.5 else 2 - 2 * x

    def tube(center_of, frame_of, radius_of, nu, nv, closed_u, weights_of, phase):
        rows = []
        for i in range(nu):
            s = i / nu if closed_u else i / (nu - 1)
            c = center_of(s); e1, e2, tng = frame_of(s); ra, rb = radius_of(s)
            row = []
            for j in range(nv):
                b = 2 * math.pi * j / nv
                lump = 1.0 + 0.18 * math.sin(3 * b + phase) * math.sin(5 * math.pi * s + phase)
                p = c + (e1 * math.cos(b) * ra + e2 * math.sin(b) * rb) * lump
                v = bm.verts.new(p)
                for nm, w in weights_of(s).items():
                    if w > 0:
                        v[dl][gi[nm]] = w
                row.append((v, s, j / nv))
            rows.append(row)
        rng = range(nu) if closed_u else range(nu - 1)
        for i in rng:
            a, b2 = rows[i], rows[(i + 1) % nu]
            for j in range(nv):
                q = [a[j], a[(j + 1) % nv], b2[(j + 1) % nv], b2[j]]
                f = bm.faces.new([x[0] for x in q]); f.smooth = True
                for l, (_, s, t) in zip(f.loops, q):
                    l[uvl].uv = (cu + hu * (2 * pp(s * 3) - 1), cv + hv * (2 * pp(t) - 1))
        return rows

    ring_pts = {}
    for side, nm, sx in (("L", "LeftLeg", 1), ("R", "RightLeg", -1)):
        kn, an = B[nm].head_local, B[nm].tail_local
        ax = (kn - an).normalized()
        e1 = ax.cross(Vector((0, 1, 0))).normalized(); e2 = ax.cross(e1).normalized()
        for layer, (dz, t) in enumerate(((0.0, 0.042), (0.036, 0.035), (0.066, 0.026))):
            z = shoe_top + 0.028 + dz
            c0 = an + ax * ((z - an.z) / max(1e-4, ax.z))
            dists = []
            for i in np.nonzero((np.abs(bz - z) < 0.015) & (BCO[:, 0] * sx > 0.02))[0]:
                q = Vector(BCO[i].tolist()) - c0
                if q.length < 0.14:
                    dists.append((q - ax * q.dot(ax)).length)
            dists.sort()
            r = dists[int(len(dists) * 0.9)] if dists else 0.05
            ph = rnd.uniform(0, 6.28)

            def center_of(s, c0=c0, e1=e1, e2=e2, r=r, t=t, ph=ph):
                a = 2 * math.pi * s
                d = e1 * math.cos(a) + e2 * math.sin(a)
                front = max(0.0, -d.y)                  # cloth pools toward the front
                R = r + t * 0.8 + 0.018 * front + 0.006 * math.sin(4 * a + ph)
                return c0 + d * R + ax * (0.011 * math.sin(2 * a + ph) + 0.006 * math.sin(5 * a + 2 * ph))

            def frame_of(s, e1=e1, e2=e2):
                a = 2 * math.pi * s
                d = e1 * math.cos(a) + e2 * math.sin(a)
                return d, ax, ax.cross(d)

            def radius_of(s, t=t, ph=ph):
                k = (1.0 + 0.26 * math.sin(2 * math.pi * s * 2 + ph) + 0.16 * math.sin(2 * math.pi * s * 5 + 2 * ph)
                     + 0.08 * math.sin(2 * math.pi * s * 9 + 3 * ph))
                return t * k, t * k * 0.5

            tube(center_of, frame_of, radius_of, 36, 10, True, lambda s, nm=nm: {nm: 1.0}, ph)
            if layer == 0:
                # the inner-front point of the bottom fold: where the sagging seat attaches
                best = max(range(72), key=lambda i: -(e1 * math.cos(math.pi * i / 36) + e2 * math.sin(math.pi * i / 36)).x * sx
                           - 0.6 * (e1 * math.cos(math.pi * i / 36) + e2 * math.sin(math.pi * i / 36)).y)
                a = math.pi * best / 36
                ring_pts[side] = center_of(a / (2 * math.pi))
    PL, PR = ring_pts["L"], ring_pts["R"]
    sag = max(0.04, min(PL.z, PR.z) - 0.075)                    # the seat of the trousers almost on the floor

    def seat_center(s):
        return PL.lerp(PR, s) + Vector((0, -0.05 * math.sin(math.pi * s), -sag * math.sin(math.pi * s)))

    def seat_frame(s):
        tng = (seat_center(min(1, s + 0.01)) - seat_center(max(0, s - 0.01))).normalized()
        e1 = Vector((0, 0, 1)).cross(tng).normalized(); e2 = tng.cross(e1).normalized()
        return e1, e2, tng

    def seat_w(s):
        w = s * s * (3 - 2 * s)
        return {"LeftLeg": 1 - w, "RightLeg": w}

    tube(seat_center, seat_frame, lambda s: (0.06 + 0.05 * math.sin(math.pi * s), 0.018), 24, 10, False, seat_w, 1.3)
    # crumple: a smooth 3-D ripple along the normals breaks up the regular tubes
    bm.normal_update()
    for v in bm.verts:
        x, y, z = v.co
        r = (math.sin(61 * x + 1.7 * math.sin(47 * z)) + math.sin(53 * y + 0.9) + math.sin(67 * z + 2.1 * math.sin(59 * x)))
        v.co += v.normal * 0.0045 * r
    bm.to_mesh(pile.data); bm.free()
    pile.data.materials.append(cloth)
    pile.parent = rig
    am = pile.modifiers.new("Armature", "ARMATURE"); am.object = rig
    pile.modifiers.new("Subdivision", "SUBSURF").levels = 0
    print("PANTS_DOWN", NAME, "whole" if whole else "suit part", "hem_top", round(hem_top, 3), "boxers", len(keep),
          "verts", "crotch", round(crotch_z, 3), "shoe_top", round(shoe_top, 3))


if spec.get("post") == "pants_down":
    import math
    pants_down(rig, spec)

rig["char_name"] = NAME
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=False)
print("SAVED", OUT)
