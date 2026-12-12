"""EP.62 world (Blender): the road the rig drives and the lot it parks in, one place.

The road's frame: x across (+x to the right of our direction of travel), y along it (our carriageway runs +y), z up; the road's
surface is z = 0 and our right lane is centred on x = 0, so the rig (wheel_geom's frame) drives it at x = 0 without any turn.

- An interstate through green farmland at golden hour (the kloppenheim_06 pure sky, CC0): two 12 ft lanes each way, paved
  shoulders with milled rumble strips, solid edge lines (white right, yellow left), 10 ft dashes on 30 ft gaps, wheel paths polished
  by traffic, sealed cracks; a grass median with a swale, ditches, a wire fence on T-posts, a line of wooden utility poles with sagging
  wires, groves and single oaks (Poly Haven's island trees, CC0) and foothills on the horizon, faded by the air (film_dress.grade's haze).
- The lot (LOT): a truck parking lot beside the highway, its asphalt patched, white stall lines, light poles, a few parked trailers.

Parts: road, line, verge, fence, pole, tree, hill, lot. No text anywhere (no signs)."""
from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from benchmarks.doorhandle import door_real as R
from benchmarks.wheel_off import wheel_set as S

LANE = 3.66
LINE_W = 0.15
DASH, GAP = 3.05, 9.14
Y0, Y1 = -1500.0, 1500.0                 # the paved road's ends (the haze hides them)
# our carriageway (x): left shoulder | left lane | right lane | right shoulder
X_RL = (-LANE / 2, LANE / 2)
X_LL = (-1.5 * LANE, -LANE / 2)
X_RS = (LANE / 2, LANE / 2 + 3.05)
X_LS = (-1.5 * LANE - 1.22, -1.5 * LANE)
MEDIAN = (X_LS[0], X_LS[0] - 15.0)       # the grass between the carriageways
FAR = MEDIAN[1]                          # the far carriageway's inside edge (it mirrors ours)
LOT = {"x": (52.0, 150.0), "y": (330.0, 470.0)}

TEX_FILES = {                            # Poly Haven 2k scans (CC0), pinned
    "asphalt_pit_lane_diff": "35f41f618a4342454b9a46d136b5086e8f1872a866aa1a7db2f813be3c6059d3",
    "asphalt_pit_lane_rough": "cf54b6ad76bd641cc5e9fc2fa0378899839c1e2a95630f844e6ed825510d0644",
    "asphalt_pit_lane_nor_gl": "ff7aea390e34d05cb41afb93b90f043711736c252e9c5766e412efe756bf3660",
    "asphalt_01_diff": "10fe1dafe34fec51397dbe9011f798c68c4e3fc16abfd4d7aea0123122db8993",
    "asphalt_01_rough": "c6962037eb41c6f0feafba22353e315d37ae8c8ea472dfd7d4fe28136904ceb5",
    "asphalt_01_nor_gl": "60fd6af2aae30bb3fd2231227ecbe52d0ced2c761d53a64f50dea59d173307cd",
    "sparse_grass_diff": "3b655de96161164bf2324e136b3409ad8417c9f94750bc008e9c93ee507c2fac",
    "sparse_grass_rough": "b023f187999956449b5f25df19f4eaae1c891f474e0a599b23d986118fe706d7",
    "sparse_grass_nor_gl": "5539a5913653a106a4e8a699a1d288f0b41907775b5fb36156ef5be2e937718b",
    "aerial_asphalt_01_diff": "a85ce28b8e6ed90acb0234832969b27f5b73fe055a0d5b94f34fc2943d319fb5",
    "aerial_asphalt_01_rough": "20fdcdc9fc2a3efef83fd8a3453d2bc0a8543ee3ebb2badf148e4c142704eeff",
    "aerial_asphalt_01_nor_gl": "cb7e5b75ff47ad672ab820f71b77566419b612e52e7791c5ed90a7fa27b71807",
    "leafy_grass_diff": "8e1c6d21365d4b89bc5a35ab664da98a78dbc3ab9ba6100474881c8619a5b113",
    "leafy_grass_rough": "34e1733bf4064b6950a575ff57e78c8b7ff71b63749eb48a49221bd65de6fb4f",
    "leafy_grass_nor_gl": "df0cf0ce96e653f033e5b934d5b12995464bda027aa53bd12e329be889aa9f45",
}
TREE_FILES = {                           # Poly Haven trees (CC0): glTF, its buffer and its 1k textures, pinned
    "island_tree_01/island_tree_01.bin": "1faa817b46e24ed6fc90d3ec72188a0dc5ac75e82c89b3dd3c5fdaecf7cc005c",
    "island_tree_01/island_tree_01_1k.gltf": "78e905a40670bfabb2760601d4d9a6c17193a50d68e6271c66893eb7bd75906d",
    "island_tree_01/textures/island_tree_01_arm_1k.jpg": "bf972dff0fbc71f146b4c02103fc3596477a49a9eff46b87b13c89b7b90d18ca",
    "island_tree_01/textures/island_tree_01_branches_arm_1k.jpg": "9e3f82263247ce4f619692cea4c4f6fe9936ff465a86623481849062642c7d05",
    "island_tree_01/textures/island_tree_01_branches_diff_1k.jpg": "bee5ec22196e9e31ad0c95a5a9b4636571cc0124d5bb27a92f1e307d289cc60d",
    "island_tree_01/textures/island_tree_01_branches_nor_gl_1k.jpg": "2d67393ba76a0f49cf965fa0c99d8c16268e71e87b1203d35539bfdb971a514e",
    "island_tree_01/textures/island_tree_01_diff_1k.jpg": "51bff9a3a6ed7d89ff4c73f01708b7267ed8d7a82b0cb12343741894f708218f",
    "island_tree_01/textures/island_tree_01_leaves_arm_1k.jpg": "90da3a072dbcb052715b1313b9dbc69a4aa8a09a31a4b3868411a2bb51d72037",
    "island_tree_01/textures/island_tree_01_leaves_diff_1k.jpg": "f56d762a1507754752abf164cc12acbc1e87ce87fa609ac44b98a1b0037c89d8",
    "island_tree_01/textures/island_tree_01_leaves_nor_gl_1k.jpg": "07ba461c0c95da4e49a42981766bdb6191d4c3c4d815796c082266dcc3cecdb8",
    "island_tree_01/textures/island_tree_01_nor_gl_1k.jpg": "ca22e428e1b1ebac47b2fc67ec355700c8779d6628d2fc6c3ebae9002988f63e",
    "island_tree_02/island_tree_02.bin": "427d69ccc1ea12d1fb9c6af89691563b4a097f39a6f34c15be6e45ef5e5fd4ce",
    "island_tree_02/island_tree_02_1k.gltf": "d8c5d9ead41cdbef91a648f40ff60470faa19eb3a7010e59e44cb1a01250f75d",
    "island_tree_02/textures/island_tree_02_arm_1k.jpg": "ada61dd4fad023e699b6314b8b76590017b301719bf74ffc9e20b95893ed62b6",
    "island_tree_02/textures/island_tree_02_branches_arm_1k.jpg": "9e3f82263247ce4f619692cea4c4f6fe9936ff465a86623481849062642c7d05",
    "island_tree_02/textures/island_tree_02_branches_diff_1k.jpg": "bee5ec22196e9e31ad0c95a5a9b4636571cc0124d5bb27a92f1e307d289cc60d",
    "island_tree_02/textures/island_tree_02_branches_nor_gl_1k.jpg": "2d67393ba76a0f49cf965fa0c99d8c16268e71e87b1203d35539bfdb971a514e",
    "island_tree_02/textures/island_tree_02_diff_1k.jpg": "8fc20397ab5d514c119d7a025868414d78e436138d3867a4b7ba12334a72ec3a",
    "island_tree_02/textures/island_tree_02_leaves_arm_1k.jpg": "90da3a072dbcb052715b1313b9dbc69a4aa8a09a31a4b3868411a2bb51d72037",
    "island_tree_02/textures/island_tree_02_leaves_diff_1k.jpg": "f56d762a1507754752abf164cc12acbc1e87ce87fa609ac44b98a1b0037c89d8",
    "island_tree_02/textures/island_tree_02_leaves_nor_gl_1k.jpg": "07ba461c0c95da4e49a42981766bdb6191d4c3c4d815796c082266dcc3cecdb8",
    "island_tree_02/textures/island_tree_02_nor_gl_1k.jpg": "1580d5a42d02f4ede51bfb03972ab0aef3d8acafbd3692276879171007bb70ec",
    "island_tree_03/island_tree_03.bin": "ac0631f236502155307ac0320b53201a0d3bab6348699ad9edd3172322aaf08b",
    "island_tree_03/island_tree_03_1k.gltf": "5efbe24ad6fc769db55ac771eec7a2ee7aa389c5667656f279d0743e455ef04a",
    "island_tree_03/textures/island_tree_03_arm_1k.jpg": "58e95c08ab80cf9bacdb5e1b7a89c842cdbaca68110d3d675e0e26cf835fa2fa",
    "island_tree_03/textures/island_tree_03_branches_arm_1k.jpg": "9e3f82263247ce4f619692cea4c4f6fe9936ff465a86623481849062642c7d05",
    "island_tree_03/textures/island_tree_03_branches_diff_1k.jpg": "bee5ec22196e9e31ad0c95a5a9b4636571cc0124d5bb27a92f1e307d289cc60d",
    "island_tree_03/textures/island_tree_03_branches_nor_gl_1k.jpg": "2d67393ba76a0f49cf965fa0c99d8c16268e71e87b1203d35539bfdb971a514e",
    "island_tree_03/textures/island_tree_03_diff_1k.jpg": "e7fc1f1e82cd2fb3deee5fb3ca821e8f54b3a6e5ba414a31b87692fbfc12464a",
    "island_tree_03/textures/island_tree_03_leaves_arm_1k.jpg": "90da3a072dbcb052715b1313b9dbc69a4aa8a09a31a4b3868411a2bb51d72037",
    "island_tree_03/textures/island_tree_03_leaves_diff_1k.jpg": "f56d762a1507754752abf164cc12acbc1e87ce87fa609ac44b98a1b0037c89d8",
    "island_tree_03/textures/island_tree_03_leaves_nor_gl_1k.jpg": "07ba461c0c95da4e49a42981766bdb6191d4c3c4d815796c082266dcc3cecdb8",
    "island_tree_03/textures/island_tree_03_nor_gl_1k.jpg": "c8d37a704416decd72b43b78b13ef23ffbb9f0df1db6686289784af02aff7db6",
    "tree_small_02/textures/tree_small_02_arm_1k.jpg": "891c5a1bb124292984b01558e9f2b0302d27d2fa3ccf9dfc6c34f9ea4ca24e6c",
    "tree_small_02/textures/tree_small_02_branch_arm_1k.jpg": "8968b46d76c67da09ebbf4eed04b8123c9e0ddf5b55d123968b35b32aa76d27a",
    "tree_small_02/textures/tree_small_02_branch_diff_1k.jpg": "a71b768e330c0c6cca097e30314f6b4e842ef724a1370f6aab14b4434eec64cb",
    "tree_small_02/textures/tree_small_02_branch_nor_gl_1k.jpg": "a2efae9e7fede259601188cd5cb7e561fc502bd87e04d862a9532b2d8e647a62",
    "tree_small_02/textures/tree_small_02_diff_1k.jpg": "4e0093f407b3a1120a36de49a48ebe5a465a9a9b77e361c7a3e66866e115e404",
    "tree_small_02/textures/tree_small_02_leaves_arm_1k.jpg": "71f81374daf5a8f3e6eb2c694264a1769fdb0bea508178e4105618eecea83c3e",
    "tree_small_02/textures/tree_small_02_leaves_diff_1k.jpg": "261e7d7a5ac7d2e16ea8823ff8510be8f3f615999724232994039ad2885e5c36",
    "tree_small_02/textures/tree_small_02_leaves_nor_gl_1k.jpg": "8c72e04fb23e16ae1df79c01385a638473d1dd4dede3d51e83d70153c129f09b",
    "tree_small_02/textures/tree_small_02_nor_gl_1k.jpg": "9c83be074c950ea1b94c732c0c0291b53b9ba357f932d378bafe3ca3b4418871",
    "tree_small_02/tree_small_02.bin": "8da6c3c389ad8748286d1b7488cd827f75ebdad9d8f59ef7dfb0916df5edc634",
    "tree_small_02/tree_small_02_1k.gltf": "3062a709614c05b80fdc1e56583998bc3cb1027b0d52f956c8ecfb882ff8ca6d",
}


# ------------------------------------------------------------------------------------------------ assets

def fetch() -> None:
    S.fetch()
    for k, sha in TEX_FILES.items():
        t, kind = k.rsplit("_", 1) if not k.endswith("nor_gl") else (k[:-7], "nor_gl")
        R._get(f"https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/{t}/{t}_{kind}_2k.jpg", R.PH / "tex" / f"{t}_{kind}_2k.jpg", sha)
    for rel, sha in TREE_FILES.items():
        name = rel.split("/")[0]
        url = (f"https://dl.polyhaven.org/file/ph-assets/Models/jpg/1k/{name}/{rel.split('/')[-1]}" if "/textures/" in rel else
               f"https://dl.polyhaven.org/file/ph-assets/Models/gltf/1k/{name}/{rel.split('/')[-1]}")
        R._get(url, R.PH / "models" / rel, sha)


# ------------------------------------------------------------------------------------------------ node helpers

def _co(mt):
    """Object coordinates (metres: every world object here sits at its own origin unscaled)."""
    return S._n(mt, "ShaderNodeTexCoord").outputs["Object"]


def _img(mt, tex, kind, vec, size_m, rot_deg=0.0, offset=(0.0, 0.0)):
    """A 2k scan sampled flat in x, y: size_m metres a tile, turned rot_deg about z and shifted (to break the tiling)."""
    mp = S._n(mt, "ShaderNodeMapping")
    mp.inputs["Location"].default_value = (offset[0], offset[1], 0.0)
    mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(rot_deg))
    mp.inputs["Scale"].default_value = (1.0 / size_m, 1.0 / size_m, 1.0 / size_m)
    S._l(mt, vec, mp.inputs["Vector"])
    n = mt.node_tree.nodes.new("ShaderNodeTexImage")
    n.image = bpy.data.images.load(str(R.PH / "tex" / f"{tex}_{kind}_2k.jpg"), check_existing=True)
    if kind != "diff":
        n.image.colorspace_settings.name = "Non-Color"
    S._l(mt, mp.outputs["Vector"], n.inputs["Vector"])
    return n.outputs["Color"]


def _noise(mt, vec, scale, detail=4.0, rough=0.55, dist=0.0):
    n = S._n(mt, "ShaderNodeTexNoise", Scale=scale, Detail=detail, Roughness=rough, Distortion=dist)
    S._l(mt, vec, n.inputs["Vector"])
    return n.outputs["Fac"]


def _math(mt, op, a, b=None, clamp=False):
    n = S._n(mt, "ShaderNodeMath", operation=op, use_clamp=clamp)
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = float(v)
        else:
            S._l(mt, v, n.inputs[i])
    return n.outputs[0]


def _ramp(mt, v, a, b, lo=0.0, hi=1.0):
    """A smoothstep of v from a to b onto lo..hi."""
    n = S._n(mt, "ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
    n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = a, b
    n.inputs["To Min"].default_value, n.inputs["To Max"].default_value = lo, hi
    S._l(mt, v, n.inputs["Value"])
    return n.outputs["Result"]


def _mix(mt, fac, a, b, blend="MIX"):
    n = S._n(mt, "ShaderNodeMix", data_type="RGBA", blend_type=blend)
    for sock, v in ((n.inputs[0], fac), (n.inputs[6], a), (n.inputs[7], b)):
        if isinstance(v, (int, float)):
            sock.default_value = float(v)
        elif isinstance(v, tuple):
            sock.default_value = (*v, 1.0) if len(v) == 3 else v
        else:
            S._l(mt, v, sock)
    return n.outputs[2]


def _mixf(mt, fac, a, b):
    n = S._n(mt, "ShaderNodeMix", data_type="FLOAT")
    for sock, v in ((n.inputs[0], fac), (n.inputs[2], a), (n.inputs[3], b)):
        if isinstance(v, (int, float)):
            sock.default_value = float(v)
        else:
            S._l(mt, v, sock)
    return n.outputs[0]


def _sep(mt, vec):
    n = S._n(mt, "ShaderNodeSeparateXYZ")
    S._l(mt, vec, n.inputs[0])
    return n.outputs


def _hsv(mt, col, h=0.5, s=1.0, v=1.0):
    n = S._n(mt, "ShaderNodeHueSaturation", Hue=h, Saturation=s, Value=v, Fac=1.0)
    S._l(mt, col, n.inputs["Color"])
    return n.outputs["Color"]


def _bw(mt, col):
    n = S._n(mt, "ShaderNodeRGBToBW")
    S._l(mt, col, n.inputs[0])
    return n.outputs[0]


def _normal_map(mt, col, strength):
    """A GL normal map on ground lying in x, y: its tangent frame is the object's own, so it is read in object space."""
    n = S._n(mt, "ShaderNodeNormalMap", space="OBJECT", Strength=strength)
    S._l(mt, col, n.inputs["Color"])
    return n.outputs["Normal"]


def _bump(mt, height, strength, distance, normal=None):
    n = S._n(mt, "ShaderNodeBump", Strength=strength, Distance=distance)
    S._l(mt, height, n.inputs["Height"])
    if normal is not None:
        S._l(mt, normal, n.inputs["Normal"])
    return n.outputs["Normal"]


def _two_scale(mt, tex, kind, co, size, mask):
    """The same scan at two incommensurate sizes and angles, blended by a large noise: no visible repeat down a long road."""
    a = _img(mt, tex, kind, co, size)
    b = _img(mt, tex, kind, co, size * 2.37, rot_deg=37.0, offset=(0.31, 0.77))
    return _mix(mt, mask, a, b)




def _scale_rgb(mt, col, fac):
    n = S._n(mt, "ShaderNodeVectorMath", operation="MULTIPLY")
    S._l(mt, col, n.inputs[0])
    if isinstance(fac, (int, float)):
        n.inputs[1].default_value = (fac, fac, fac)
    else:
        S._l(mt, fac, n.inputs[1])
    return n.outputs[0]


def _tar(mt, co):
    """Sealed cracks: a wandering network of thin glossy black lines (a Voronoi cell edge, distorted), in patches."""
    nz = S._n(mt, "ShaderNodeTexNoise", Scale=0.35, Detail=3.0)
    S._l(mt, co, nz.inputs["Vector"])
    off = S._n(mt, "ShaderNodeVectorMath", operation="MULTIPLY_ADD")
    S._l(mt, nz.outputs["Color"], off.inputs[0])
    off.inputs[1].default_value = (1.6, 1.6, 0.0)
    S._l(mt, co, off.inputs[2])
    vo = S._n(mt, "ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE", voronoi_dimensions="2D", Scale=0.21)
    S._l(mt, off.outputs[0], vo.inputs["Vector"])
    line = _ramp(mt, vo.outputs["Distance"], 0.012, 0.004)
    where = _ramp(mt, _noise(mt, co, 0.012, 2.0), 0.56, 0.62)
    return _math(mt, "MULTIPLY", line, where)


def asphalt(name="Highway asphalt"):
    """The travel lanes: aged dense asphalt (lighter and greyer than new), the two wheel paths of each lane polished darker and
    smoother by traffic, a faint oil band down each lane's middle, sealed cracks (glossy black tar lines) in patches. Lanes are
    LANE wide and centred on x = 0, -LANE (object coordinates)."""
    mt = R.pbr(name, (0.1, 0.1, 0.1), 0.8)
    b = R.bsdf(mt)
    co = _co(mt)
    big = _ramp(mt, _noise(mt, co, 0.05, 3.0), 0.35, 0.65)
    diff = _two_scale(mt, "asphalt_pit_lane", "diff", co, 2.6, big)
    rough = _two_scale(mt, "asphalt_pit_lane", "rough", co, 2.6, big)
    nrm = _two_scale(mt, "asphalt_pit_lane", "nor_gl", co, 2.6, big)
    xyz = _sep(mt, co)
    t = _math(mt, "DIVIDE", xyz[0], LANE)
    u = _math(mt, "ABSOLUTE", _math(mt, "MULTIPLY", _math(mt, "SUBTRACT", t, _math(mt, "ROUND", t)), LANE))
    wheel_path = _ramp(mt, _math(mt, "ABSOLUTE", _math(mt, "SUBTRACT", u, 0.88)), 0.42, 0.16)
    oil = _math(mt, "MULTIPLY", _ramp(mt, u, 0.42, 0.10), _ramp(mt, _noise(mt, co, 0.4, 3.0), 0.35, 0.7, 0.4, 1.0))
    patch = _ramp(mt, _noise(mt, co, 0.018, 4.0, 0.6), 0.3, 0.7, 0.86, 1.12)
    shade = _math(mt, "MULTIPLY", patch, _math(mt, "MULTIPLY", _math(mt, "SUBTRACT", 1.0, _math(mt, "MULTIPLY", wheel_path, 0.16)),
                                                  _math(mt, "SUBTRACT", 1.0, _math(mt, "MULTIPLY", oil, 0.22))))
    col = _scale_rgb(mt, _hsv(mt, diff, s=0.5, v=1.9), shade)
    tar = _tar(mt, co)
    S._l(mt, _mix(mt, tar, col, (0.010, 0.010, 0.010)), b.inputs["Base Color"])
    r = _math(mt, "MULTIPLY", _bw(mt, rough), _math(mt, "SUBTRACT", 1.0, _math(mt, "MULTIPLY", wheel_path, 0.28)))
    S._l(mt, _mixf(mt, tar, _math(mt, "MULTIPLY", r, 1.05, clamp=True), 0.22), b.inputs["Roughness"])
    S._l(mt, _bump(mt, tar, 0.25, 0.004, _normal_map(mt, nrm, 0.9)), b.inputs["Normal"])
    return mt


RUMBLE = ((LANE / 2 + 0.32, LANE / 2 + 0.72), (X_LS[0] + 0.30, X_LS[0] + 0.70))   # milled strips on the right and left shoulders


def shoulder(name="Shoulder asphalt"):
    """The paved shoulders: an older, browner-grey asphalt, a milled rumble strip along each (grooves 7 in long every 12 in, half an
    inch deep, dirt in them), the dust of the verge drifting onto the outer edge."""
    mt = R.pbr(name, (0.1, 0.1, 0.1), 0.85)
    b = R.bsdf(mt)
    co = _co(mt)
    big = _ramp(mt, _noise(mt, co, 0.05, 3.0), 0.35, 0.65)
    diff = _two_scale(mt, "asphalt_01", "diff", co, 2.2, big)
    rough = _two_scale(mt, "asphalt_01", "rough", co, 2.2, big)
    nrm = _two_scale(mt, "asphalt_01", "nor_gl", co, 2.2, big)
    xyz = _sep(mt, co)
    strip = None
    for x0, x1 in RUMBLE:
        m = _math(mt, "MULTIPLY", _ramp(mt, xyz[0], x0 - 0.02, x0 + 0.02), _ramp(mt, xyz[0], x1 + 0.02, x1 - 0.02))
        strip = m if strip is None else _math(mt, "ADD", strip, m)
    ph = _math(mt, "FRACT", _math(mt, "DIVIDE", xyz[1], 0.305))
    groove = _math(mt, "SINE", _math(mt, "MULTIPLY", _math(mt, "MINIMUM", _math(mt, "DIVIDE", ph, 0.59), 1.0), math.pi))
    g = _math(mt, "MULTIPLY", groove, strip)
    patch = _ramp(mt, _noise(mt, co, 0.02, 4.0, 0.6), 0.3, 0.7, 0.88, 1.10)
    shade = _math(mt, "MULTIPLY", patch, _math(mt, "SUBTRACT", 1.0, _math(mt, "MULTIPLY", g, 0.35)))
    col = _scale_rgb(mt, _hsv(mt, diff, s=0.45, v=1.45), shade)
    tar = _tar(mt, co)
    S._l(mt, _mix(mt, tar, col, (0.012, 0.012, 0.012)), b.inputs["Base Color"])
    S._l(mt, _mixf(mt, tar, _bw(mt, rough), 0.25), b.inputs["Roughness"])
    S._l(mt, _bump(mt, _math(mt, "SUBTRACT", tar, g), 1.0, 0.013, _normal_map(mt, nrm, 0.9)), b.inputs["Normal"])
    return mt


def paint(name, colour):
    """Road paint, worn: the asphalt's grain shows through in specks and along the dashes' ends; glass beads make it a little
    glossier than the road."""
    mt = R.pbr(name, colour, 0.5)
    b = R.bsdf(mt)
    co = _co(mt)
    wear = _math(mt, "MAXIMUM", _ramp(mt, _noise(mt, co, 3.0, 8.0, 0.7), 0.58, 0.66),
                 _ramp(mt, _noise(mt, co, 0.3, 3.0), 0.66, 0.74))
    grain = _two_scale(mt, "asphalt_pit_lane", "diff", co, 2.6, 0.5)
    S._l(mt, _mix(mt, wear, colour, _scale_rgb(mt, grain, 1.6)), b.inputs["Base Color"])
    S._l(mt, _mixf(mt, wear, 0.42, 0.8), b.inputs["Roughness"])
    S._l(mt, _bump(mt, _math(mt, "SUBTRACT", 1.0, wear), 0.4, 0.0015,
                   _normal_map(mt, _img(mt, "asphalt_pit_lane", "nor_gl", co, 2.6), 0.5)), b.inputs["Normal"])
    return mt


GRASS_EDGES = (X_RS[1], X_LS[0], FAR, FAR - (X_RS[1] - X_LS[0]))     # where the pavement meets the ground (gravel along it)


def dry_grass(name="Grass", edges=GRASS_EDGES):
    """Early-summer grass: the scan's blades and shadows recoloured, mown green verges and pastures, hay fields gone gold in broad
    patches, darker clover, a gravel strip along the pavement's edges, a soft sheen at grazing angles."""
    mt = R.pbr(name, (0.08, 0.1, 0.03), 0.92)
    b = R.bsdf(mt)
    co = _co(mt)
    big = _ramp(mt, _noise(mt, co, 0.05, 3.0), 0.35, 0.65)
    diff = _two_scale(mt, "sparse_grass", "diff", co, 2.2, big)
    nrm = _two_scale(mt, "sparse_grass", "nor_gl", co, 2.2, big)
    lum = _math(mt, "POWER", _math(mt, "DIVIDE", _bw(mt, diff), 0.0526), 0.85)
    straw = _mix(mt, _ramp(mt, _noise(mt, co, 0.012, 3.0), 0.35, 0.65), (0.040, 0.062, 0.016), (0.080, 0.088, 0.026))
    straw = _mix(mt, _ramp(mt, _noise(mt, co, 0.0035, 3.0), 0.52, 0.60, 0.0, 0.9), straw, (0.17, 0.115, 0.040))
    straw = _mix(mt, _ramp(mt, _noise(mt, co, 0.06, 3.0), 0.62, 0.74, 0.0, 0.55), straw, (0.028, 0.045, 0.014))
    grass = _scale_rgb(mt, straw, lum)
    xyz = _sep(mt, co)
    d = None
    for e in edges:
        a = _math(mt, "ABSOLUTE", _math(mt, "SUBTRACT", xyz[0], e))
        d = a if d is None else _math(mt, "MINIMUM", d, a)
    edge = _math(mt, "ADD", 0.7, _math(mt, "MULTIPLY", _noise(mt, co, 0.8, 3.0), 0.6))
    gravel_m = _math(mt, "SUBTRACT", 1.0, _ramp(mt, _math(mt, "DIVIDE", d, edge), 0.55, 1.0))
    gravel = _scale_rgb(mt, _hsv(mt, _two_scale(mt, "asphalt_01", "diff", co, 1.4, big), s=0.6, v=1.55), 1.0)
    S._l(mt, _mix(mt, gravel_m, grass, gravel), b.inputs["Base Color"])
    S._l(mt, _mixf(mt, gravel_m, 0.92, 0.8), b.inputs["Roughness"])
    S._l(mt, _normal_map(mt, nrm, 1.0), b.inputs["Normal"])
    b.inputs["Sheen Weight"].default_value = 0.25
    b.inputs["Sheen Roughness"].default_value = 0.5
    b.inputs["Sheen Tint"].default_value = (0.92, 1.0, 0.78, 1.0)
    return mt


def hill_grass(name="Hills"):
    """The far hills: pasture and hay in broad tones, dotted with dark oaks and woods (thicker in places)."""
    mt = R.pbr(name, (0.1, 0.11, 0.04), 0.95)
    b = R.bsdf(mt)
    co = _co(mt)
    straw = _mix(mt, _ramp(mt, _noise(mt, co, 0.0015, 4.0), 0.35, 0.65), (0.055, 0.07, 0.022), (0.13, 0.10, 0.040))
    vo = S._n(mt, "ShaderNodeTexVoronoi", voronoi_dimensions="2D", Scale=0.045, Randomness=1.0)
    S._l(mt, co, vo.inputs["Vector"])
    dens = _ramp(mt, _noise(mt, co, 0.0009, 3.0), 0.35, 0.70, 0.05, 0.75)
    oak = _math(mt, "LESS_THAN", vo.outputs["Distance"], dens)
    S._l(mt, _mix(mt, oak, straw, (0.028, 0.033, 0.016)), b.inputs["Base Color"])
    return mt


def lot_asphalt(name="Lot asphalt"):
    """The truck lot: an old grey asphalt with its own crack sealing (the scan's), oil stains where the trucks stand."""
    mt = R.pbr(name, (0.1, 0.1, 0.1), 0.85)
    b = R.bsdf(mt)
    co = _co(mt)
    big = _ramp(mt, _noise(mt, co, 0.05, 3.0), 0.35, 0.65)
    diff = _two_scale(mt, "aerial_asphalt_01", "diff", co, 5.0, big)
    rough = _two_scale(mt, "aerial_asphalt_01", "rough", co, 5.0, big)
    nrm = _two_scale(mt, "aerial_asphalt_01", "nor_gl", co, 5.0, big)
    stain = _ramp(mt, _noise(mt, co, 0.25, 4.0, 0.6), 0.58, 0.72, 1.0, 0.55)
    S._l(mt, _scale_rgb(mt, _hsv(mt, diff, s=0.7, v=1.05), stain), b.inputs["Base Color"])
    S._l(mt, _bw(mt, rough), b.inputs["Roughness"])
    S._l(mt, _normal_map(mt, nrm, 1.0), b.inputs["Normal"])
    return mt


def pole_wood(name="Pole wood"):
    """A creosoted pine pole weathered grey-brown, its grain running up the pole (a noise stretched along z)."""
    mt = R.pbr(name, (0.12, 0.09, 0.06), 0.8)
    b = R.bsdf(mt)
    co = _co(mt)
    st = S._n(mt, "ShaderNodeMapping")
    st.inputs["Scale"].default_value = (14.0, 14.0, 0.6)
    S._l(mt, co, st.inputs["Vector"])
    grain = _noise(mt, st.outputs["Vector"], 1.0, 8.0, 0.65)
    S._l(mt, _mix(mt, _ramp(mt, grain, 0.35, 0.7), (0.085, 0.062, 0.042), (0.20, 0.17, 0.13)), b.inputs["Base Color"])
    S._l(mt, _bump(mt, grain, 0.5, 0.004), b.inputs["Normal"])
    return mt


def world_materials() -> dict:
    W = {"asphalt": asphalt(), "shoulder": shoulder(), "white": paint("Line white", (0.80, 0.80, 0.76)),
         "yellow": paint("Line yellow", (0.80, 0.52, 0.05)), "grass": dry_grass(), "hills": hill_grass(), "lot": lot_asphalt()}
    W["post"] = R.pbr("Fence post", (0.05, 0.12, 0.06), 0.45, 0.6)
    W["wire"] = R.pbr("Fence wire", (0.45, 0.45, 0.43), 0.35, 1.0)
    W["wood"] = pole_wood()
    W["conductor"] = R.pbr("Power line", (0.30, 0.30, 0.30), 0.45, 1.0)
    W["insulator"] = R.pbr("Insulator", (0.35, 0.40, 0.33), 0.12, 0.0, Coat_Weight=0.6)
    W["galv"] = R.pbr("Galvanised steel", (0.55, 0.56, 0.55), 0.38, 1.0)
    W["lamp_head"] = R.pbr("Lamp housing", (0.20, 0.21, 0.21), 0.45, 0.5)
    W["concrete"] = R.pbr("Concrete", (0.42, 0.41, 0.38), 0.85)
    return W


# ------------------------------------------------------------------------------------------------ geometry helpers

def grid_obj(name, X, Y, Z, mats, part, parent=None, fmat=None):
    """A smooth mesh from a grid of points (rows along y, columns along x), its faces up."""
    ny, nx = Z.shape
    V = np.stack([X, Y, Z], -1).reshape(-1, 3).astype(np.float32)
    idx = np.arange(nx * ny).reshape(ny, nx)
    F = np.stack([idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel(), idx[1:, 1:].ravel(), idx[1:, :-1].ravel()], -1).astype(np.int32)
    return quads_obj(name, V, F, mats, part, parent, fmat)


def quads_obj(name, V, F, mats, part, parent=None, fmat=None, smooth=True):
    """A mesh from verts and faces (an (n, k) array or a list of index lists of any lengths)."""
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", np.asarray(V, np.float32).ravel())
    faces = [np.asarray(f, np.int32) for f in F]
    lens = np.array([len(f) for f in faces], np.int32)
    me.loops.add(int(lens.sum()))
    me.loops.foreach_set("vertex_index", np.concatenate(faces))
    me.polygons.add(len(faces))
    me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(lens)[:-1]]).astype(np.int32))
    me.update(calc_edges=True)
    me.validate()
    for m in mats:
        me.materials.append(m)
    if fmat is not None:
        me.polygons.foreach_set("material_index", np.asarray(fmat, np.int32))
    if smooth:
        me.shade_smooth()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    if parent is not None:
        o.parent = parent
    o["part"] = part
    return o


def rects_obj(name, rects, z, mats, part, parent=None, fmat=None):
    """Flat rectangles (x0, x1, y0, y1) at height z, facing up."""
    r = np.asarray(rects, np.float64).reshape(-1, 4)
    n = len(r)
    V = np.zeros((n, 4, 3))
    V[:, 0, :2] = r[:, [0, 2]]
    V[:, 1, :2] = r[:, [1, 2]]
    V[:, 2, :2] = r[:, [1, 3]]
    V[:, 3, :2] = r[:, [0, 3]]
    V[..., 2] = z
    F = np.arange(4 * n).reshape(n, 4)
    return quads_obj(name, V.reshape(-1, 3), F, mats, part, parent, fmat, smooth=False)


def tube_mesh(pts, r, sides=6):
    """A tube along a polyline (verts, quads) of radius r."""
    pts = np.asarray(pts, np.float64)
    n = len(pts)
    V, F = [], []
    for i in range(n):
        t = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
        t /= np.linalg.norm(t)
        a = np.cross(t, [0.0, 0.0, 1.0]) if abs(t[2]) < 0.9 else np.cross(t, [1.0, 0.0, 0.0])
        a /= np.linalg.norm(a)
        bb = np.cross(t, a)
        for k in range(sides):
            th = 2 * math.pi * k / sides
            V.append(pts[i] + r * (math.cos(th) * a + math.sin(th) * bb))
    for i in range(n - 1):
        for k in range(sides):
            k2 = (k + 1) % sides
            F.append([i * sides + k, i * sides + k2, (i + 1) * sides + k2, (i + 1) * sides + k])
    return np.asarray(V), np.asarray(F)


def merge_quads(parts):
    Vs, Fs, off = [], [], 0
    for V, F in parts:
        Vs.append(np.asarray(V, np.float64))
        Fs.extend([np.asarray(f) + off for f in F])
        off += len(V)
    return np.concatenate(Vs), Fs


def box_mesh(lo, hi):
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    V = np.array([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])
    F = np.array([(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    return V, F


def cyl_mesh(c, r0, r1, h, sides=12):
    """An upright tapered cylinder from c (its base centre) up h, capped."""
    th = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    ring0 = np.stack([c[0] + r0 * np.cos(th), c[1] + r0 * np.sin(th), np.full(sides, c[2])], -1)
    ring1 = np.stack([c[0] + r1 * np.cos(th), c[1] + r1 * np.sin(th), np.full(sides, c[2] + h)], -1)
    V = np.concatenate([ring0, ring1])
    F = [[k, (k + 1) % sides, sides + (k + 1) % sides, sides + k] for k in range(sides)]
    F += [list(range(sides - 1, -1, -1)), list(range(sides, 2 * sides))]          # the caps (down, up)
    return V, F


# ------------------------------------------------------------------------------------------------ the ground

FAR_OUT = FAR - (X_RS[1] - X_LS[0])                      # the far carriageway's outer edge
PROFILE = sorted([
    (-3000.0, 0.0), (-80.0, 0.0), (-64.0, 0.0), (FAR_OUT - 15.0, -0.30), (FAR_OUT - 9.5, -0.80), (FAR_OUT - 7.0, -1.0),
    (FAR_OUT - 4.5, -0.70), (FAR_OUT - 0.8, -0.07), (FAR_OUT, -0.012), (FAR_OUT + 0.02, -0.03), (FAR - 0.02, -0.03), (FAR, -0.012),
    (FAR + 0.8, -0.08), ((FAR + X_LS[0]) / 2, -1.0), (X_LS[0] - 0.8, -0.08), (X_LS[0], -0.012), (X_LS[0] + 0.02, -0.03),
    (X_RS[1] - 0.02, -0.03), (X_RS[1], -0.012), (X_RS[1] + 0.8, -0.07), (8.6, -0.72), (10.6, -1.0), (13.0, -0.80), (18.0, -0.30),
    (28.0, 0.0), (80.0, 0.0), (3000.0, 0.0)])


def _waves(x, y, seed, n=10, lmin=90.0, lmax=900.0):
    """A smooth random height field (sum of plane waves), about -1..1."""
    rng = np.random.default_rng(seed)
    out = np.zeros(np.broadcast(x, y).shape)
    for _ in range(n):
        lam = math.exp(rng.uniform(math.log(lmin), math.log(lmax)))
        a = rng.uniform(0, 2 * math.pi)
        out = out + (lam / lmax) ** 0.5 * np.sin(2 * math.pi * (np.cos(a) * x + np.sin(a) * y) / lam + rng.uniform(0, 2 * math.pi))
    return out / max(1.0, n ** 0.5)


def _smoothstep(a, b, v):
    t = np.clip((v - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def ground_z(x, y):
    """The ground's height (m) at x, y: the road's cross profile near it, rolling fields farther out, the lot kept flat."""
    x, y = np.asarray(x, np.float64), np.asarray(y, np.float64)
    px, pz = zip(*PROFILE)
    z = np.interp(x, px, pz)
    dist = np.where(x > 0, x - 70.0, -(x + 90.0))
    amp = 4.0 * _smoothstep(0.0, 200.0, dist) + 10.0 * _smoothstep(250.0, 1400.0, dist)
    lx, ly = LOT["x"], LOT["y"]
    out = np.maximum(np.maximum(lx[0] - 30.0 - x, x - lx[1] - 30.0), np.maximum(ly[0] - 30.0 - y, y - ly[1] - 30.0))
    amp = amp * _smoothstep(0.0, 60.0, out)
    return z + amp * _waves(x, y, 7)


def ground(W, parent=None):
    xs = np.unique(np.concatenate([[p[0] for p in PROFILE if abs(p[0]) < 2700], np.arange(-90.0, 90.0, 0.5),
                                   np.arange(-400.0, 400.0, 5.0), np.arange(-2600.0, 2601.0, 50.0)]))
    xs = xs[(xs >= -2600) & (xs <= 2600)]
    ys = np.unique(np.concatenate([np.arange(-600.0, 800.0, 10.0), np.arange(-2600.0, 2601.0, 50.0)]))
    X, Y = np.meshgrid(xs, ys)
    Z = ground_z(X, Y)
    return grid_obj("Ground", X, Y, Z, [W["grass"]], "verge", parent)


def hills(W, parent=None):
    """Foothills all round from 1.5 km out to 9 km (their crests 150 to 450 m), under the haze."""
    th = np.linspace(2 * math.pi, 0.0, 721)                         # clockwise, so the faces look up
    r = np.concatenate([np.linspace(1500.0, 4000.0, 18), np.linspace(4250.0, 9000.0, 20)])
    T, Rr = np.meshgrid(th, r, indexing="xy")
    X, Y = Rr * np.cos(T), Rr * np.sin(T)
    rng = np.random.default_rng(11)
    crest = np.zeros_like(T)
    for k in range(1, 26):
        crest = crest + rng.normal() / k ** 0.9 * np.sin(k * T + rng.uniform(0, 2 * math.pi))
    crest = 300.0 + 150.0 * crest / np.abs(crest).max()
    env = _smoothstep(1500.0, 4600.0, Rr) * (1.0 - 0.4 * _smoothstep(7000.0, 9000.0, Rr))
    Z = env * crest * (0.70 + 0.35 * _waves(X, Y, 23, n=16, lmin=250.0, lmax=3000.0)) - 8.0 * (1 - env)
    return grid_obj("Hills", X, Y, Z, [W["hills"]], "hill", parent)


# ------------------------------------------------------------------------------------------------ the road

def _dashes(x0, x1, phase=0.0):
    ys = np.arange(Y0 + phase, Y1 - DASH, DASH + GAP)
    return [(x0, x1, y, y + DASH) for y in ys]


def carriageway(W, name, parent=None, mb=None):
    """One direction's pavement (lanes, shoulders) and its lines, in our carriageway's own x (the far one is this, turned)."""
    root = S.empty(name, parent=parent, mb=mb or Matrix.Identity(4))
    rects = [(X_LL[0], X_RL[1], Y0, Y1), (X_RS[0], X_RS[1], Y0, Y1), (X_LS[0], X_LS[1], Y0, Y1)]
    o = rects_obj(f"{name} pavement", rects, 0.0, [W["asphalt"], W["shoulder"]], "road", root, fmat=[0, 1, 1])
    hw = LINE_W / 2
    rects_obj(f"{name} edge line", [(X_RL[1], X_RL[1] + LINE_W, Y0, Y1)], 0.002, [W["white"]], "line", root)
    rects_obj(f"{name} centre line", [(X_LL[0] - LINE_W, X_LL[0], Y0, Y1)], 0.002, [W["yellow"]], "line", root)
    rects_obj(f"{name} lane line", _dashes(X_RL[0] - hw, X_RL[0] + hw), 0.002, [W["white"]], "line", root)
    return {"root": root, "pavement": o}


def road(W, parent=None):
    ours = carriageway(W, "Carriageway", parent)
    # the far carriageway: ours turned half round about z, its inside shoulder's edge on FAR
    far = carriageway(W, "Far carriageway", parent, Matrix.Translation((FAR + X_LS[0], 0.0, 0.0)) @ Matrix.Rotation(math.pi, 4, "Z"))
    return {"ours": ours, "far": far}


def fence(W, x, parent=None, y0=-1300.0, y1=1300.0, step=4.0):
    """A right-of-way fence: green steel T-posts every 4 m, four strands of wire."""
    parts = []
    for y in np.arange(y0, y1, step):
        z = float(ground_z(x, y))
        parts.append(box_mesh((x - 0.02, y - 0.02, z - 0.3), (x + 0.02, y + 0.02, z + 1.22)))
        parts.append(box_mesh((x - 0.032, y - 0.003, z - 0.3), (x + 0.032, y + 0.003, z + 1.22)))
    V, F = merge_quads(parts)
    posts = quads_obj(f"Fence posts {x:+.0f}", V, F, [W["post"]], "fence", parent, smooth=False)
    wires = [tube_mesh([(x + 0.025, y, float(ground_z(x, y)) + h) for y in np.arange(y0, y1 + 1, 40.0)], 0.0018, 4)
             for h in (0.38, 0.65, 0.92, 1.18)]
    V, F = merge_quads(wires)
    quads_obj(f"Fence wire {x:+.0f}", V, F, [W["wire"]], "fence", parent)
    return posts


def power_line(W, x, parent=None, y0=-1300.0, y1=1300.0, span=58.0, top=11.5):
    """Wooden poles with a crossarm and three insulators, the three conductors sagging between them."""
    parts_wood, parts_ins, ys = [], [], np.arange(y0, y1 + 1, span)
    tips = []
    for y in ys:
        z = float(ground_z(x, y))
        parts_wood.append(cyl_mesh((x, y, z - 1.5), 0.15, 0.11, top + 1.5, 14))
        parts_wood.append(box_mesh((x - 1.25, y - 0.05, z + top - 0.75), (x + 1.25, y + 0.05, z + top - 0.62)))
        row = []
        for dx in (-1.05, 0.0, 1.05):
            zz = z + (top - 0.62 if dx else top)
            parts_ins.append(cyl_mesh((x + dx, y, zz), 0.055, 0.045, 0.22, 10))
            row.append((x + dx, y, zz + 0.20))
        tips.append(row)
    pw = merge_quads(parts_wood)
    quads_obj(f"Poles {x:+.0f}", pw[0], pw[1], [W["wood"]], "pole", parent)
    pi = merge_quads(parts_ins)
    quads_obj(f"Insulators {x:+.0f}", pi[0], pi[1], [W["insulator"]], "pole", parent)
    cond = []
    for k in range(3):
        pts = []
        for a, b in zip(tips[:-1], tips[1:]):
            pa, pb = np.asarray(a[k]), np.asarray(b[k])
            for t in np.linspace(0.0, 1.0, 13)[:-1]:
                p = pa + (pb - pa) * t
                p[2] -= 1.1 * 4 * t * (1 - t)                          # the sag (m at mid-span)
                pts.append(p)
        pts.append(np.asarray(tips[-1][k]))
        cond.append(tube_mesh(pts, 0.009, 5))
    V, F = merge_quads(cond)
    quads_obj(f"Conductors {x:+.0f}", V, F, [W["conductor"]], "pole", parent)


# ------------------------------------------------------------------------------------------------ trees

TREE_KINDS = {"island_tree_01": (9.0, 14.0), "island_tree_02": (8.0, 12.0), "tree_small_02": (7.0, 10.0),
              "island_tree_03": (2.5, 4.0)}                     # target heights (m): oaks, a slimmer tree, bushes


def _tree_source(name):
    """One Poly Haven tree, imported once into a collection kept out of the scene (to be instanced): its trunk's foot at the origin.
    Returns (collection, its height)."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(R.PH / "models" / name / f"{name}_1k.gltf"))
    new = [o for o in bpy.data.objects if o not in before]
    col = bpy.data.collections.new(f"Tree {name}")
    for o in new:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
        o["part"] = "tree"
    bpy.context.view_layer.update()
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in new:
        if o.type == "MESH":
            for c in o.bound_box:
                w = o.matrix_world @ Vector(c)
                lo, hi = Vector(map(min, lo, w)), Vector(map(max, hi, w))
    col.instance_offset = ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z + 0.15)
    return col, hi.z - lo.z


def _tree_spots(seed=5):
    """Where the trees stand: groves and single oaks in the fields on both sides, none on the road's land (the fences bound it),
    none on the lot."""
    rng = np.random.default_rng(seed)
    spots = []

    def ok(x, y):
        if -66.0 < x < 34.0:
            return False
        if LOT["x"][0] - 8 < x < LOT["x"][1] + 8 and LOT["y"][0] - 8 < y < LOT["y"][1] + 8:
            return False
        return abs(y) < 2300 and abs(x) < 2300

    for _ in range(70):                                             # groves
        side = 1 if rng.random() < 0.55 else -1
        cx = side * (45 + rng.exponential(220.0)) - (32.0 if side < 0 else 0.0)
        cy = rng.uniform(-1800, 1800)
        for _k in range(int(rng.integers(4, 14))):
            x, y = cx + rng.normal(0, 14.0), cy + rng.normal(0, 22.0)
            if ok(x, y):
                spots.append((x, y, "island_tree_01" if rng.random() < 0.55 else "island_tree_02"))
    for _ in range(420):                                            # single trees, thinning out with distance
        side = 1 if rng.random() < 0.5 else -1
        x = side * (40 + rng.exponential(320.0)) - (32.0 if side < 0 else 0.0)
        y = rng.uniform(-2000, 2000)
        kind = ("island_tree_01", "island_tree_02", "tree_small_02")[int(rng.integers(0, 3))]
        if ok(x, y):
            spots.append((x, y, kind))
    for _ in range(90):                                             # bushes along the fences
        x = (30.8 if rng.random() < 0.6 else -61.2) + rng.normal(0, 0.8)
        y = rng.uniform(-900, 900)
        if not (LOT["y"][0] - 10 < y < LOT["y"][1] + 10 and x > 0):
            spots.append((x, y, "island_tree_03"))
    return spots, rng


def trees(parent=None, seed=5):
    srcs = {k: _tree_source(k) for k in TREE_KINDS}
    spots, rng = _tree_spots(seed)
    out = []
    for i, (x, y, kind) in enumerate(spots):
        col, h = srcs[kind]
        lo, hi = TREE_KINDS[kind]
        s = rng.uniform(lo, hi) / h
        e = bpy.data.objects.new(f"Tree {i}", None)
        bpy.context.collection.objects.link(e)
        e.instance_type = "COLLECTION"
        e.instance_collection = col
        e.parent = parent
        e.matrix_basis = (Matrix.Translation((x, y, float(ground_z(x, y)))) @ Matrix.Rotation(rng.uniform(0, 2 * math.pi), 4, "Z")
                          @ Matrix.Diagonal((s, s, s * rng.uniform(0.9, 1.1), 1.0)))
        e["part"] = "tree"
        out.append(e)
    return out


# ------------------------------------------------------------------------------------------------ the lot

STALL_W = 4.0
LOT_ROWS = (LOT["y"][0] + 18.0, LOT["y"][0] + 78.0)                 # the rows' rear lines (trailers back in to them)


def stall_x(k: int) -> float:
    """The centre (x) of stall k (counted from the lot's road-side edge)."""
    return LOT["x"][0] + 6.0 + STALL_W * (k + 0.5)


def lot(W, parent=None):
    """The lot: a patched asphalt slab, white stall lines (faded) in two rows, two light poles."""
    root = S.empty("Lot", parent=parent)
    x0, x1 = LOT["x"]
    y0, y1 = LOT["y"]
    rects_obj("Lot slab", [(x0, x1, y0, y1)], 0.012, [W["lot"]], "lot", root)
    lines = []
    for yr in LOT_ROWS:
        for k in range(int((x1 - x0 - 12.0) / STALL_W) + 1):
            xl = LOT["x"][0] + 6.0 + STALL_W * k
            lines.append((xl - 0.06, xl + 0.06, yr, yr + 23.0))
        lines.append((x0 + 6.0, x0 + 6.0 + STALL_W * int((x1 - x0 - 12.0) / STALL_W), yr - 0.12, yr))
    rects_obj("Stall lines", lines, 0.014, [W["white"]], "lot", root)
    parts_pole, parts_head = [], []
    for x, y in ((x0 + 4.0, (LOT_ROWS[0] + LOT_ROWS[1]) / 2 + 12.0), (x1 - 30.0, (LOT_ROWS[0] + LOT_ROWS[1]) / 2 + 12.0)):
        parts_pole.append(cyl_mesh((x, y, 0.0), 0.09, 0.07, 11.0, 12))
        parts_pole.append(box_mesh((x - 0.03, y - 0.03, 10.6), (x + 1.4, y + 0.03, 10.68)))
        parts_head.append(box_mesh((x + 1.0, y - 0.28, 10.48), (x + 1.75, y + 0.28, 10.62)))
    V, F = merge_quads(parts_pole)
    quads_obj("Light poles", V, F, [W["galv"]], "lot", root, smooth=False)
    V, F = merge_quads(parts_head)
    quads_obj("Light heads", V, F, [W["lamp_head"]], "lot", root, smooth=False)
    return root


# ------------------------------------------------------------------------------------------------ all of it

def build(W=None, parent=None, with_trees=True) -> dict:
    fetch()
    W = W or world_materials()
    root = S.empty("World", parent=parent)
    out = {"root": root, "W": W, "road": road(W, root), "ground": ground(W, root), "hills": hills(W, root), "lot": lot(W, root)}
    fence(W, 30.0, root)
    fence(W, FAR_OUT - 28.0, root)
    power_line(W, 38.0, root)
    out["trees"] = trees(root) if with_trees else []
    return out


# ------------------------------------------------------------------------------------------------ the grade

def grade(sc, haze=((0.80, 0.70, 0.58), 250.0, 9000.0, 0.26), bloom=(1.5, 0.22, 0.6)):
    """The compositor: the air's haze over distance on the land and what stands on it (the mist pass, times the render's alpha, so the
    sky itself is not greyed: the film is transparent and the sky goes back in from the environment pass), then bloom."""
    colour, start, depth, amount = haze
    sc.render.film_transparent = True
    sc.render.image_settings.color_mode = "RGB"
    vl = sc.view_layers[0]
    vl.use_pass_mist = True
    vl.use_pass_environment = True
    ms = sc.world.mist_settings
    ms.start, ms.depth, ms.falloff = start, depth, "QUADRATIC"
    ng = bpy.data.node_groups.new("EP62 grade", "CompositorNodeTree")
    sc.compositing_node_group = ng
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    N, L = ng.nodes, ng.links
    rl = N.new("CompositorNodeRLayers")
    f = N.new("ShaderNodeMath")
    f.operation = "MULTIPLY"
    f.name = "Haze amount"
    f.inputs[1].default_value = amount
    L.new(rl.outputs["Mist"], f.inputs[0])
    hcol = N.new("ShaderNodeMix")
    hcol.data_type, hcol.blend_type = "RGBA", "MULTIPLY"
    hcol.inputs["Factor"].default_value = 1.0
    hcol.inputs["A"].default_value = (*colour, 1.0)
    L.new(rl.outputs["Alpha"], hcol.inputs["B"])
    hz = N.new("ShaderNodeMix")
    hz.data_type = "RGBA"
    L.new(f.outputs[0], hz.inputs["Factor"])
    L.new(rl.outputs["Image"], hz.inputs["A"])
    L.new(hcol.outputs["Result"], hz.inputs["B"])
    inv = N.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    L.new(rl.outputs["Alpha"], inv.inputs[1])
    sky = N.new("ShaderNodeMix")
    sky.data_type, sky.blend_type = "RGBA", "MULTIPLY"
    sky.inputs["Factor"].default_value = 1.0
    L.new(rl.outputs["Environment"], sky.inputs["A"])
    L.new(inv.outputs[0], sky.inputs["B"])
    tot = N.new("ShaderNodeMix")
    tot.data_type, tot.blend_type = "RGBA", "ADD"
    tot.inputs["Factor"].default_value = 1.0
    L.new(hz.outputs["Result"], tot.inputs["A"])
    L.new(sky.outputs["Result"], tot.inputs["B"])
    gl = N.new("CompositorNodeGlare")
    gl.inputs["Type"].default_value = "Bloom"
    gl.inputs["Threshold"].default_value, gl.inputs["Strength"].default_value, gl.inputs["Size"].default_value = bloom
    L.new(tot.outputs["Result"], gl.inputs["Image"])
    out = N.new("NodeGroupOutput")
    L.new(gl.outputs["Image"], out.inputs[0])
    sc.render.use_compositing = True
