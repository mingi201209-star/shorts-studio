"""EP.54 v2: the photoreal dress (owner, 2026-12-07: "the quality is too low, it looks like a quick AI video; make it like real parts").

What changes from v1, and why it reads as real:
- light and background: a real 8K HDRI of a sunny suburban car park (Poly Haven, CC0) lights everything and is the background, so the
  paint, chrome and glass reflect a real place; the car stands on PBR asphalt that fades into the HDRI's own ground.
- materials: layered car paint (metallic flake under a clear coat with orange peel), real glass (transmission, tint, reflections),
  zinc-plated and yellow-passivated steel, nickel motor can, white acetal gears, glass-filled black nylon, brass terminals, PVC wire,
  leather and fabric from scanned CC0 textures; every surface has fine roughness variation (nothing is perfectly clean).
- parts built to real shapes and sizes: a rotary latch (claw, pawl with its torsion spring, a zinc cover plate with rivets, ribbed
  nylon housing, connector and wires), a DC motor with a worm and a toothed worm wheel, a lever microswitch with a roller and three
  terminals, a 12 V battery with vent caps, a charge-indicator eye and cabled terminals, Bowden cables (sheath, ferrules, inner wire).
- the see-through shots are a cutaway (a hole opens in the skin, with a bright cut edge), not a ghosted door: the inner door panel
  with its stamped holes is behind the mechanism.
- body panels are curved (tumblehome, a shoulder line), so reflections bend across them like on a real car.

Pure Blender (bpy); all assets pinned by SHA-256 and fetched on first use (assets/polyhaven/ is git-ignored)."""
from __future__ import annotations

import hashlib
import math
import urllib.request
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
PH = ROOT / "assets/polyhaven"
HDRI = ("suburban_parking_area_8k.exr", "https://dl.polyhaven.org/file/ph-assets/HDRIs/exr/8k/suburban_parking_area_8k.exr",
        "d450b2a1ebe56774443e2675affc034b75f64e145930d7cb5e1e3f29fa07477d")
TEX_SHA = {
    "asphalt_02_diff": "28f5ba8690553f192c0e5e1a5ff40f34765b4b93f4cc7059b1a3e9c795b6c28c",
    "asphalt_02_nor_gl": "ffe49db71a0fd34c1e259625df66a302a237597d6ef655307987ec4e45bc6f21",
    "asphalt_02_rough": "b9a516b61b7040a9245ac206642d5f767ad9589a0169c4a1668221429e8a998c",
    "cotton_jersey_diff": "ddaedb1e9d7d903eac532f7f8722fbb397a9efb0da82801b97002bada416d2d0",
    "cotton_jersey_nor_gl": "ce2ff297a75638492fb46dae98e628e41e08f604634d04301184751695843b71",
    "cotton_jersey_rough": "46cb4da6f20afe9f244bf8aa6338f49266edda9177ac6807d6e2d780d7de4432",
    "denim_fabric_diff": "164fdc3adbae7eab65171b05fb43aac5e3945615cb905b37b48049b2630c56d2",
    "denim_fabric_nor_gl": "832028890fa552e6ee758d8c63f09fccf5de01d83032affac404ddd3fa214d20",
    "denim_fabric_rough": "883d2767fb6e97b956eebf8137de75d8f2470a3a2d0e98be620bdd3e727f20fd",
    "fabric_leather_01_diff": "ca8123e6c031365fd782323bee05ce9da8bf05cc2ed57a83a66f0874923648d8",
    "fabric_leather_01_nor_gl": "e4b6b2971ef0dfe999cc288db052011e76f7f5c18a17f7a9b7f8e45d77791959",
    "fabric_leather_01_rough": "f3c5d08786ca78b984e4563d92e551b34a1d7f6845b1376da44694039aa62e3b",
    "fabric_leather_02_diff": "d2cd2e14face20b152dffd1d59a48d91bbef7b516242bc39c401c09d018e7eb8",
    "fabric_leather_02_nor_gl": "563b03aa64d8eabc9dac426c7f440550f7239480c68065c180a8bb16f31f746e",
    "fabric_leather_02_rough": "36af9f3299a221608de05e4a7e2eac59c70f7a725e7de690361d2e1478d1e16f",
    "polar_fleece_diff": "f438e737c6d626408089644e31f3552e4a2006249bfa80e63edfd557ae6b2835",
    "polar_fleece_nor_gl": "aee6e85d96ec4505a5f69e91898e6f45af8f184ea0d9b03e6d21b0be0ed74229",
    "polar_fleece_rough": "11ecdd16d11d995bb272f5e9110dbd60e55dfc04a4b0c88dae992f8f2371589d",
}


def _get(url: str, dst: Path, sha: str) -> Path:
    if dst.exists() and hashlib.sha256(dst.read_bytes()).hexdigest() == sha:
        return dst
    dst.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "shorts-studio-render/1.0"})
    with urllib.request.urlopen(req, timeout=300) as r:
        dst.write_bytes(r.read())
    if hashlib.sha256(dst.read_bytes()).hexdigest() != sha:
        raise SystemExit(f"{dst.name} does not match its pinned hash")
    return dst


def fetch() -> None:
    _get(HDRI[1], PH / HDRI[0], HDRI[2])
    for k, sha in TEX_SHA.items():
        t, s = k.rsplit("_", 1) if not k.endswith("nor_gl") else (k[:-7], "nor_gl")
        _get(f"https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/{t}/{t}_{s}_2k.jpg", PH / "tex" / f"{t}_{s}_2k.jpg", sha)


# ================================================================================================ node helpers

def _new(mt, kind, **inputs):
    n = mt.node_tree.nodes.new(kind)
    for k, v in inputs.items():
        n.inputs[k].default_value = v
    return n


def _link(mt, a, b):
    mt.node_tree.links.new(a, b)


def bsdf(mt):
    return mt.node_tree.nodes["Principled BSDF"]


def pbr(name, colour, rough=0.5, metal=0.0, **kw):
    """A Principled material; extra inputs by name with spaces as underscores (coat_weight=1.0)."""
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    b = bsdf(mt)
    b.inputs["Base Color"].default_value = (*colour, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    for k, v in kw.items():
        b.inputs[k.replace("_", " ").title().replace("Ior", "IOR")].default_value = v
    return mt


def _obj_coords(mt, scale=1.0):
    tc = _new(mt, "ShaderNodeTexCoord")
    if scale == 1.0:
        return tc.outputs["Object"]
    m = _new(mt, "ShaderNodeVectorMath")
    m.operation = "SCALE"
    m.inputs["Scale"].default_value = scale
    _link(mt, tc.outputs["Object"], m.inputs[0])
    return m.outputs[0]


def micro(mt, scale=400.0, bump=0.05, rough_var=0.25, smudge=0.0):
    """Fine wear: a noise that varies roughness by +-rough_var (relative) and bumps the normal; smudge adds larger blotches."""
    b = bsdf(mt)
    r0 = b.inputs["Roughness"].default_value
    co = _obj_coords(mt)
    nz = _new(mt, "ShaderNodeTexNoise", Scale=scale, Detail=10.0, Roughness=0.6)
    _link(mt, co, nz.inputs["Vector"])
    big = _new(mt, "ShaderNodeTexNoise", Scale=scale / 40.0, Detail=4.0)
    _link(mt, co, big.inputs["Vector"])
    mix = _new(mt, "ShaderNodeMath")
    mix.operation = "MULTIPLY_ADD"
    _link(mt, big.outputs["Fac"], mix.inputs[0])
    mix.inputs[1].default_value = smudge
    _link(mt, nz.outputs["Fac"], mix.inputs[2])
    mr = _new(mt, "ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = max(0.0, r0 * (1 - rough_var))
    mr.inputs["To Max"].default_value = min(1.0, r0 * (1 + rough_var) + smudge * 0.3)
    _link(mt, mix.outputs[0], mr.inputs["Value"])
    _link(mt, mr.outputs["Result"], b.inputs["Roughness"])
    if bump > 0:
        bp = _new(mt, "ShaderNodeBump", Strength=bump, Distance=0.0005)
        _link(mt, nz.outputs["Fac"], bp.inputs["Height"])
        _link(mt, bp.outputs["Normal"], b.inputs["Normal"])
    return mt


def textured(name, tex, size_m, tint=(1, 1, 1), rough_mul=1.0, bump=0.4, sheen=0.0):
    """A scanned CC0 texture box-projected in object space (no UVs needed): size_m metres per tile."""
    mt = pbr(name, (1, 1, 1), 0.6)
    b = bsdf(mt)
    co = _obj_coords(mt, 1.0 / size_m)

    def img(kind, colour):
        n = mt.node_tree.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(str(PH / "tex" / f"{tex}_{kind}_2k.jpg"), check_existing=True)
        if not colour:
            n.image.colorspace_settings.name = "Non-Color"
        n.projection = "BOX"
        n.projection_blend = 0.25
        _link(mt, co, n.inputs["Vector"])
        return n
    d = img("diff", True)
    tn = _new(mt, "ShaderNodeMix")
    tn.data_type = "RGBA"
    tn.blend_type = "MULTIPLY"
    tn.inputs[0].default_value = 1.0
    tn.inputs[7].default_value = (*tint, 1)
    _link(mt, d.outputs["Color"], tn.inputs[6])
    _link(mt, tn.outputs[2], b.inputs["Base Color"])
    r = img("rough", False)
    rm = _new(mt, "ShaderNodeMath")
    rm.operation = "MULTIPLY"
    rm.inputs[1].default_value = rough_mul
    _link(mt, r.outputs["Color"], rm.inputs[0])
    _link(mt, rm.outputs[0], b.inputs["Roughness"])
    if bump > 0:                                          # height from the scan's detail (box projection has no tangents)
        bp = _new(mt, "ShaderNodeBump", Strength=bump, Distance=0.002 * size_m)
        _link(mt, d.outputs["Color"], bp.inputs["Height"])
        _link(mt, bp.outputs["Normal"], b.inputs["Normal"])
    if sheen:
        b.inputs["Sheen Weight"].default_value = sheen
    return mt


def car_paint(name, colour):
    """Metallic flake under a clear coat; the coat has a faint orange peel (what makes reflections on real paint look real)."""
    mt = pbr(name, colour, 0.38, 0.35)
    b = bsdf(mt)
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.025
    b.inputs["Coat IOR"].default_value = 1.5
    co = _obj_coords(mt)
    fl = _new(mt, "ShaderNodeTexVoronoi", Scale=5200.0)
    _link(mt, co, fl.inputs["Vector"])
    fb = _new(mt, "ShaderNodeBump", Strength=0.25, Distance=0.0001)
    _link(mt, fl.outputs["Distance"], fb.inputs["Height"])
    _link(mt, fb.outputs["Normal"], b.inputs["Normal"])
    peel = _new(mt, "ShaderNodeTexNoise", Scale=260.0, Detail=2.0)
    _link(mt, co, peel.inputs["Vector"])
    pb = _new(mt, "ShaderNodeBump", Strength=0.035, Distance=0.0002)
    _link(mt, peel.outputs["Fac"], pb.inputs["Height"])
    _link(mt, pb.outputs["Normal"], b.inputs["Coat Normal"])
    return mt


def glass(name, tint=0.32, crazing=False):
    """Real tinted safety glass (transmission, Fresnel reflections); shadow rays pass through tinted so the cabin is sunlit.
    With crazing: a web of cracks spreading from the node "Hit" out to the value of "Craze radius" (object = set coordinates)."""
    mt = pbr(name, (tint, tint * 1.04, tint * 1.03), 0.0, Transmission_Weight=1.0, IOR=1.52)
    nt = mt.node_tree
    out = nt.nodes["Material Output"]
    b = bsdf(mt)
    lp = _new(mt, "ShaderNodeLightPath")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (tint * 1.6, tint * 1.65, tint * 1.65, 1)
    surf = b.outputs["BSDF"]
    if crazing:
        co = _obj_coords(mt)
        hit = nt.nodes.new("ShaderNodeCombineXYZ")
        hit.name = "Hit"
        sub = _new(mt, "ShaderNodeVectorMath")
        sub.operation = "SUBTRACT"
        _link(mt, co, sub.inputs[0])
        _link(mt, hit.outputs[0], sub.inputs[1])
        ln = _new(mt, "ShaderNodeVectorMath")
        ln.operation = "LENGTH"
        _link(mt, sub.outputs[0], ln.inputs[0])
        rad = nt.nodes.new("ShaderNodeValue")
        rad.name = "Craze radius"
        rad.outputs[0].default_value = 0.0
        inside = _new(mt, "ShaderNodeMath")
        inside.operation = "LESS_THAN"
        _link(mt, ln.outputs["Value"], inside.inputs[0])
        _link(mt, rad.outputs[0], inside.inputs[1])
        cells = _new(mt, "ShaderNodeTexVoronoi", Scale=70.0)
        cells.feature = "DISTANCE_TO_EDGE"
        _link(mt, co, cells.inputs["Vector"])
        line = _new(mt, "ShaderNodeMath")
        line.operation = "LESS_THAN"
        line.inputs[1].default_value = 0.05
        _link(mt, cells.outputs["Distance"], line.inputs[0])
        rays = _new(mt, "ShaderNodeTexVoronoi", Scale=10.0)
        rays.feature = "DISTANCE_TO_EDGE"
        _link(mt, co, rays.inputs["Vector"])
        rl = _new(mt, "ShaderNodeMath")
        rl.operation = "LESS_THAN"
        rl.inputs[1].default_value = 0.01
        _link(mt, rays.outputs["Distance"], rl.inputs[0])
        both = _new(mt, "ShaderNodeMath")
        both.operation = "MAXIMUM"
        _link(mt, line.outputs[0], both.inputs[0])
        _link(mt, rl.outputs[0], both.inputs[1])
        crack = _new(mt, "ShaderNodeMath")
        crack.operation = "MULTIPLY"
        _link(mt, both.outputs[0], crack.inputs[0])
        _link(mt, inside.outputs[0], crack.inputs[1])
        wb = nt.nodes.new("ShaderNodeBsdfPrincipled")                   # crushed glass along the cracks scatters white
        wb.inputs["Base Color"].default_value = (0.82, 0.86, 0.88, 1)
        wb.inputs["Roughness"].default_value = 0.35
        frost = _new(mt, "ShaderNodeMath")                                # the crazed sheet goes milky and rough
        frost.operation = "MULTIPLY"
        frost.inputs[1].default_value = 0.4
        _link(mt, inside.outputs[0], frost.inputs[0])
        rgh = _new(mt, "ShaderNodeMapRange")
        rgh.inputs["To Min"].default_value, rgh.inputs["To Max"].default_value = 0.0, 0.6
        _link(mt, frost.outputs[0], rgh.inputs["Value"])
        _link(mt, rgh.outputs["Result"], b.inputs["Roughness"])
        tot = _new(mt, "ShaderNodeMath")
        tot.operation = "MAXIMUM"
        _link(mt, crack.outputs[0], tot.inputs[0])
        _link(mt, frost.outputs[0], tot.inputs[1])
        mx = nt.nodes.new("ShaderNodeMixShader")
        _link(mt, tot.outputs[0], mx.inputs[0])
        _link(mt, b.outputs["BSDF"], mx.inputs[1])
        _link(mt, wb.outputs["BSDF"], mx.inputs[2])
        surf = mx.outputs[0]
    sh = nt.nodes.new("ShaderNodeMixShader")
    _link(mt, lp.outputs["Is Shadow Ray"], sh.inputs[0])
    _link(mt, surf, sh.inputs[1])
    _link(mt, tr.outputs["BSDF"], sh.inputs[2])
    _link(mt, sh.outputs[0], out.inputs["Surface"])
    return mt


def cutaway(mt, frame_obj, cut_colour=(0.78, 0.78, 0.8)):
    """Opens a rectangular hole in a surface for the see-through shots (instead of ghosting it): inside the box "Cut lo".."Cut hi"
    (x, z in frame_obj's coordinates; the box is set per frame) the surface is gone, and a 2.5 mm band round it shows bare steel."""
    nt = mt.node_tree
    out = nt.nodes["Material Output"]
    b = bsdf(mt)
    tc = _new(mt, "ShaderNodeTexCoord")
    tc.object = frame_obj
    sep = _new(mt, "ShaderNodeSeparateXYZ")
    _link(mt, tc.outputs["Object"], sep.inputs[0])
    lo = nt.nodes.new("ShaderNodeCombineXYZ")
    lo.name = "Cut lo"
    hi = nt.nodes.new("ShaderNodeCombineXYZ")
    hi.name = "Cut hi"
    lo.inputs[0].default_value, lo.inputs[2].default_value = 0.0, 0.0
    hi.inputs[0].default_value, hi.inputs[2].default_value = 0.0, 0.0
    sl, sh = _new(mt, "ShaderNodeSeparateXYZ"), _new(mt, "ShaderNodeSeparateXYZ")
    _link(mt, lo.outputs[0], sl.inputs[0])
    _link(mt, hi.outputs[0], sh.inputs[0])

    def inside(axis, pad):
        a = _new(mt, "ShaderNodeMath")
        a.operation = "SUBTRACT"
        _link(mt, sep.outputs[axis], a.inputs[0])
        _link(mt, sl.outputs[axis], a.inputs[1])
        b_ = _new(mt, "ShaderNodeMath")
        b_.operation = "SUBTRACT"
        _link(mt, sh.outputs[axis], b_.inputs[0])
        _link(mt, sep.outputs[axis], b_.inputs[1])
        m = _new(mt, "ShaderNodeMath")
        m.operation = "MINIMUM"
        _link(mt, a.outputs[0], m.inputs[0])
        _link(mt, b_.outputs[0], m.inputs[1])
        g = _new(mt, "ShaderNodeMath")
        g.operation = "GREATER_THAN"
        g.inputs[1].default_value = -pad
        _link(mt, m.outputs[0], g.inputs[0])
        return g.outputs[0]

    def box(pad):
        m = _new(mt, "ShaderNodeMath")
        m.operation = "MULTIPLY"
        _link(mt, inside("X", pad), m.inputs[0])
        _link(mt, inside("Z", pad), m.inputs[1])
        return m.outputs[0]
    hole, band = box(0.0), box(0.0025)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    steel = nt.nodes.new("ShaderNodeBsdfPrincipled")
    steel.inputs["Base Color"].default_value = (*cut_colour, 1)
    steel.inputs["Metallic"].default_value = 1.0
    steel.inputs["Roughness"].default_value = 0.3
    surf = out.inputs["Surface"].links[0].from_socket
    m1 = nt.nodes.new("ShaderNodeMixShader")
    _link(mt, band, m1.inputs[0])
    _link(mt, surf, m1.inputs[1])
    _link(mt, steel.outputs["BSDF"], m1.inputs[2])
    m2 = nt.nodes.new("ShaderNodeMixShader")
    _link(mt, hole, m2.inputs[0])
    _link(mt, m1.outputs[0], m2.inputs[1])
    _link(mt, tr.outputs["BSDF"], m2.inputs[2])
    _link(mt, m2.outputs[0], out.inputs["Surface"])
    return mt


def set_cut(mt, lo_xz, hi_xz):
    n = mt.node_tree.nodes
    n["Cut lo"].inputs[0].default_value, n["Cut lo"].inputs[2].default_value = lo_xz
    n["Cut hi"].inputs[0].default_value, n["Cut hi"].inputs[2].default_value = hi_xz


def materials(PAINT) -> dict:
    """Every material of the door set, named by role (the same keys as v1, plus the new parts')."""
    M = {
        "paint": car_paint("Door paint", PAINT),
        "black": micro(pbr("Trim black", (0.012, 0.012, 0.013), 0.42), 900.0, 0.03),
        "gloss_black": micro(pbr("Gloss black", (0.006, 0.006, 0.007), 0.08, Coat_Weight=1.0), 300.0, 0.0, 0.3),
        "roof": glass("Roof glass", 0.05),
        "pocket": micro(pbr("Handle pocket", (0.012, 0.012, 0.012), 0.5), 800.0, 0.02),
        "tyre": micro(pbr("Tyre", (0.022, 0.022, 0.023), 0.82), 220.0, 0.25, 0.15),
        "rim": micro(pbr("Wheel rim", (0.6, 0.61, 0.63), 0.22, 1.0, Coat_Weight=0.6), 600.0, 0.01, 0.3),
        "trim": textured("Door trim", "fabric_leather_01", 0.35, (0.16, 0.15, 0.145), 1.0, 0.25),
        "trim_light": textured("Door trim light", "fabric_leather_02", 0.4, (0.95, 0.9, 0.82), 0.9, 0.3),
        "plastic": micro(pbr("Interior plastic", (0.03, 0.03, 0.032), 0.55), 1500.0, 0.08, 0.2),
        "seat": textured("Seat", "fabric_leather_02", 0.45, (0.09, 0.09, 0.095), 0.8, 0.5),
        "cseat": textured("Child seat", "polar_fleece", 0.3, (0.22, 0.24, 0.28), 1.0, 0.8, sheen=0.4),
        "cseat_pad": textured("Child seat pad", "polar_fleece", 0.25, (0.55, 0.58, 0.66), 1.0, 0.8, sheen=0.5),
        "webbing": micro(pbr("Harness webbing", (0.03, 0.03, 0.035), 0.7, Sheen_Weight=0.5), 2500.0, 0.15),
        "skin": pbr("Child skin", (0.7, 0.52, 0.43), 0.45, Subsurface_Weight=0.35),
        "lip": pbr("Child lip", (0.6, 0.3, 0.26), 0.4, Subsurface_Weight=0.3),
        "eye": pbr("Child eye", (0.03, 0.02, 0.015), 0.05, Coat_Weight=1.0),
        "shirt": textured("Child shirt", "cotton_jersey", 0.18, (1.0, 0.62, 0.12), 1.0, 0.6, sheen=0.4),
        "jeans": textured("Child jeans", "denim_fabric", 0.2, (0.55, 0.65, 0.95), 1.0, 0.6),
        "shoe": micro(pbr("Child shoe", (0.85, 0.85, 0.86), 0.5), 900.0, 0.05),
        "sole": micro(pbr("Child sole", (0.06, 0.06, 0.07), 0.7), 900.0, 0.05),
        "hair": pbr("Child hair", (0.018, 0.011, 0.007), 0.38),
        "brow": pbr("Child brow", (0.05, 0.03, 0.02), 0.6),
        # the mechanism
        "zinc": micro(pbr("Zinc plate", (0.78, 0.79, 0.8), 0.32, 1.0), 2500.0, 0.02, 0.35, 0.6),
        "zinc_yellow": micro(pbr("Yellow zinc", (0.85, 0.74, 0.42), 0.3, 1.0, Thin_Film_Thickness=380.0, Thin_Film_IOR=1.6), 2500.0, 0.02, 0.35, 0.6),
        "steel": micro(pbr("Latch steel", (0.62, 0.62, 0.64), 0.28, 1.0), 3000.0, 0.02, 0.3, 0.3),
        "fork": micro(pbr("Fork", (0.6, 0.6, 0.62), 0.24, 1.0), 3000.0, 0.02, 0.3, 0.3),
        "pawl": micro(pbr("Pawl", (0.64, 0.63, 0.62), 0.26, 1.0), 3000.0, 0.02, 0.3, 0.3),
        "housing": micro(pbr("Latch housing", (0.018, 0.018, 0.02), 0.55), 4000.0, 0.06, 0.25),
        "rubber": micro(pbr("Rubber", (0.015, 0.015, 0.016), 0.75), 3000.0, 0.05),
        "motor": micro(pbr("Motor can", (0.72, 0.72, 0.74), 0.2, 1.0, Anisotropic=0.6), 3000.0, 0.01, 0.3, 0.4),
        "brass": micro(pbr("Brass", (0.86, 0.66, 0.36), 0.25, 1.0), 3000.0, 0.01, 0.3, 0.5),
        "pom": micro(pbr("Acetal gear", (0.82, 0.8, 0.74), 0.35, Subsurface_Weight=0.15), 3000.0, 0.02, 0.2),
        "switch": micro(pbr("Microswitch", (0.02, 0.02, 0.022), 0.35), 4000.0, 0.03),
        "contact": micro(pbr("Switch lever", (0.75, 0.76, 0.78), 0.18, 1.0), 3000.0, 0.01),
        "wire": micro(pbr("Wire red", (0.5, 0.02, 0.015), 0.32, Coat_Weight=0.3), 2000.0, 0.01),
        "wire_black": micro(pbr("Wire black", (0.012, 0.012, 0.013), 0.32, Coat_Weight=0.3), 2000.0, 0.01),
        "cable": micro(pbr("Cable sheath", (0.02, 0.02, 0.022), 0.4), 2000.0, 0.02),
        "loop": micro(pbr("Release strap", (0.38, 0.02, 0.015), 0.7, Sheen_Weight=0.08), 3000.0, 0.08),
        "mat": micro(pbr("Pocket mat", (0.022, 0.022, 0.023), 0.8), 1200.0, 0.1),
        "button": micro(pbr("Open button", (0.04, 0.04, 0.043), 0.3, Emission_Color=(0.8, 0.9, 1.0, 1)), 2000.0, 0.01),
        "battery": micro(pbr("Battery case", (0.03, 0.03, 0.033), 0.5), 1500.0, 0.05, 0.25, 0.4),
        "battery_lid": micro(pbr("Battery lid", (0.06, 0.06, 0.065), 0.45), 1500.0, 0.05, 0.25, 0.4),
        "label": micro(pbr("Battery label", (0.09, 0.09, 0.1), 0.35), 1500.0, 0.0),
        "eye_green": pbr("Charge eye", (0.05, 0.6, 0.12), 0.08, Coat_Weight=1.0),
        "post_red": micro(pbr("Terminal cover red", (0.55, 0.02, 0.02), 0.4), 2000.0, 0.02),
        "post_black": micro(pbr("Terminal cover black", (0.02, 0.02, 0.02), 0.4), 2000.0, 0.02),
        "lead": micro(pbr("Lead post", (0.45, 0.46, 0.48), 0.45, 1.0), 2000.0, 0.03, 0.3),
        "ecoat": micro(pbr("Inner panel e-coat", (0.16, 0.17, 0.18), 0.5), 600.0, 0.03, 0.2, 0.5),
        "foam": micro(pbr("Sound foam", (0.06, 0.06, 0.065), 0.9), 900.0, 0.3),
        "tape": micro(pbr("Harness tape", (0.015, 0.015, 0.016), 0.55, Sheen_Weight=0.2), 2000.0, 0.05),
        "speaker": micro(pbr("Speaker grille", (0.015, 0.015, 0.017), 0.6), 4000.0, 0.15),
    }
    M["skin_x"] = car_paint("Door skin", PAINT)
    M["fender_x"] = car_paint("Front fender", PAINT)
    M["handle_x"] = car_paint("Flush handle", PAINT)
    M["glass"] = glass("Rear door glass", 0.55, crazing=True)          # lighter than privacy glass: the child must be seen
    M["glass_plain"] = glass("Side glass", 0.3)
    M["glass_dark"] = glass("Far glass", 0.1)                         # the far side's privacy glass: the sky behind stays dim
    return M


# ================================================================================================ the world

def world(sc, sun_from, strength=1.0):
    """The HDRI lights the scene and is the background, turned so its sun stands in the horizontal direction sun_from."""
    from benchmarks.reentry_shield import film_dress as fd
    fetch()
    w = bpy.data.worlds.new("Suburban car park")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(PH / HDRI[0]), check_existing=True)
    lon, _lat = fd._hdri_sun(env.image)
    want = math.atan2(sun_from.y, -sun_from.x)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0.0, 0.0, lon - want)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    bg = nt.nodes["Background"]
    bg.inputs["Strength"].default_value = strength
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    return lon - want


def plate_dir(rot: float, u: float, v: float) -> Vector:
    """The world direction that shows the HDRI's pixel at (u, v) (fractions of its width and height from the top-left), given the
    world's rotation about z (so a camera can frame a real thing in the photograph: a parked car, a house)."""
    phi = (u - 0.5) * 2 * math.pi
    el = (0.5 - v) * math.pi
    dp = Vector((-math.cos(phi) * math.cos(el), math.sin(phi) * math.cos(el), math.sin(el)))
    return Matrix.Rotation(-rot, 3, "Z") @ dp


def ground(centres, size=160.0):
    """PBR asphalt under the car(s); seen from the camera it fades out between 18 and 45 m into the HDRI's own ground."""
    mt = textured("Asphalt", "asphalt_02", 2.0, (0.85, 0.85, 0.85), 1.0, 0.6)
    nt = mt.node_tree
    out = nt.nodes["Material Output"]
    surf = out.inputs["Surface"].links[0].from_socket
    lp = nt.nodes.new("ShaderNodeLightPath")
    fade = nt.nodes.new("ShaderNodeMapRange")
    fade.inputs["From Min"].default_value, fade.inputs["From Max"].default_value = 18.0, 45.0
    nt.links.new(lp.outputs["Ray Length"], fade.inputs["Value"])
    cam = nt.nodes.new("ShaderNodeMath")
    cam.operation = "MULTIPLY"
    nt.links.new(fade.outputs["Result"], cam.inputs[0])
    nt.links.new(lp.outputs["Is Camera Ray"], cam.inputs[1])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(cam.outputs[0], mx.inputs[0])
    nt.links.new(surf, mx.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    obs = []
    for k, (x, y) in enumerate(centres):
        bpy.ops.mesh.primitive_plane_add(size=size, location=(x, y, 0.0))
        o = bpy.context.object
        o.name = f"Asphalt {k}"
        o.data.materials.append(mt)
        obs.append(o)
    return obs


# ================================================================================================ geometry helpers

def link(o, parent=None, mb=None, mat=None):
    bpy.context.collection.objects.link(o) if o.name not in bpy.context.collection.objects else None
    if mat is not None:
        o.data.materials.append(mat)
    if parent is not None:
        o.parent = parent
        o.matrix_parent_inverse = Matrix.Identity(4)
    if mb is not None:
        o.matrix_basis = mb
    return o


def mesh_from(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return bpy.data.objects.new(name, me)


def rbox(name, lo, hi, mat, parent=None, r=0.002, seg=3, subsurf=0):
    """A box with rounded edges (bevel with hardened normals: flat faces, soft highlights on the edges); subsurf>0 makes it plush."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector(((lo[i] + hi[i]) / 2 + v.co[i] * (hi[i] - lo[i]) for i in range(3)))
    o = link(mesh_from(name, bm), parent, mat=mat)
    o.data.shade_smooth()
    if r > 0:
        md = o.modifiers.new("Bevel", "BEVEL")
        md.width, md.segments, md.limit_method = min(r, 0.49 * min(hi[i] - lo[i] for i in range(3))), seg, "ANGLE"
        md.harden_normals = subsurf == 0
    if subsurf:
        s = o.modifiers.new("Soft", "SUBSURF")
        s.levels = s.render_levels = subsurf
    return o


def extrude(name, outline, y0, y1, mat, parent=None, bevel=0.0004, origin=(0, 0, 0)):
    """A flat part cut from sheet: a closed outline in (x, z), extruded from y0 to y1 (local to origin)."""
    bm = bmesh.new()
    ox, oy, oz = origin
    top = [bm.verts.new((ox + x, oy + y0, oz + z)) for x, z in outline]
    bot = [bm.verts.new((ox + x, oy + y1, oz + z)) for x, z in outline]
    n = len(outline)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((top[i], top[j], bot[j], bot[i]))
    bm.faces.new(list(reversed(top)))
    bm.faces.new(bot)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = link(mesh_from(name, bm), parent, mat=mat)
    o.data.shade_smooth()
    if bevel:
        md = o.modifiers.new("Bevel", "BEVEL")
        md.width, md.segments, md.limit_method, md.angle_limit = bevel, 2, "ANGLE", math.radians(40)
        md.harden_normals = True
    return o


def cylinder(name, r, depth, centre, axis, mat, parent=None, verts=48, bevel=0.15, scale=(1, 1)):
    """A cylinder (optionally with flats: scale squashes the section) with a rounded rim."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r, depth=depth)
    for v in bm.verts:
        v.co.x *= scale[0]
        v.co.y *= scale[1]
    q = Vector(axis).normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    o = link(mesh_from(name, bm), parent, Matrix.Translation(centre) @ q, mat)
    o.data.shade_smooth()
    if bevel:
        md = o.modifiers.new("Bevel", "BEVEL")
        md.width, md.segments, md.limit_method, md.angle_limit = min(r, depth) * bevel, 2, "ANGLE", math.radians(40)
        md.harden_normals = True
    return o


def ball(name, r, centre, mat, parent=None, scale=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=20, radius=r)
    o = link(mesh_from(name, bm), parent, Matrix.Translation(centre) @ Matrix.Diagonal((*scale, 1.0)), mat)
    o.data.shade_smooth()
    return o


def curve(name, pts, r, mat, parent=None, closed=False, res=12):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r
    cu.bevel_resolution = 4
    cu.resolution_u = res
    sp = cu.splines.new("NURBS" if len(pts) > 2 else "POLY")
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (*p, 1.0)
    sp.use_endpoint_u = True
    sp.use_cyclic_u = closed
    sp.order_u = min(4, len(pts))
    cu.use_fill_caps = True
    o = bpy.data.objects.new(name, cu)
    return link(o, parent, mat=mat)


def helix(name, centre, axis_y_len, r, turns, wire_r, mat, parent=None, axis="Y", n_per_turn=24):
    """A coil (spring or worm thread) along the local axis."""
    pts = []
    n = int(turns * n_per_turn)
    for i in range(n + 1):
        a = 2 * math.pi * i / n_per_turn
        s = -axis_y_len / 2 + axis_y_len * i / n
        if axis == "Y":
            pts.append((centre[0] + r * math.cos(a), centre[1] + s, centre[2] + r * math.sin(a)))
        else:                                                         # along x
            pts.append((centre[0] + s, centre[1] + r * math.cos(a), centre[2] + r * math.sin(a)))
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = wire_r
    cu.bevel_resolution = 3
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (*p, 1.0)
    cu.use_fill_caps = True
    return link(bpy.data.objects.new(name, cu), parent, mat=mat)


def gear(name, r, teeth, thick, centre, mat, parent=None, hub_r=0.0):
    """A spur/worm wheel with real teeth (axis along y)."""
    outline = []
    for i in range(teeth * 4):
        a = 2 * math.pi * i / (teeth * 4)
        k = i % 4
        rr_ = r if k in (1, 2) else r * 0.86
        outline.append((rr_ * math.cos(a), rr_ * math.sin(a)))
    o = extrude(name, outline, -thick / 2, thick / 2, mat, parent, bevel=0.0002, origin=centre)
    if hub_r:
        pass
    return o


def body_y(x: float, z: float) -> float:
    """The car's side surface (set coordinates): fullest at the waist (z 0.68), falling in above and below (tumblehome),
    tucking in at the ends, with a crisp shoulder line at z 0.86."""
    y = -0.045 * ((z - 0.68) / 0.34) ** 2
    y += -0.05 * (abs(x - 0.0) / 2.4) ** 4
    y += 0.0035 * math.exp(-((z - 0.86) / 0.012) ** 2)
    return y


def curved_panel(name, x0, x1, z0, z1, mat, parent=None, thick=0.02, nx=48, nz=36):
    """A body panel following body_y, as a solid shell (outer surface curved, inner face thick behind it), edges softened."""
    bm = bmesh.new()
    vs = []
    for i in range(nx + 1):
        row = []
        x = x0 + (x1 - x0) * i / nx
        for j in range(nz + 1):
            z = z0 + (z1 - z0) * j / nz
            row.append(bm.verts.new((x, body_y(x, z), z)))
        vs.append(row)
    for i in range(nx):
        for j in range(nz):
            bm.faces.new((vs[i][j], vs[i][j + 1], vs[i + 1][j + 1], vs[i + 1][j]))
    o = link(mesh_from(name, bm), parent, mat=mat)
    o.data.shade_smooth()
    so = o.modifiers.new("Shell", "SOLIDIFY")
    so.thickness, so.offset = thick, -1.0
    bv = o.modifiers.new("Bevel", "BEVEL")
    bv.width, bv.segments, bv.limit_method, bv.angle_limit = 0.004, 3, "ANGLE", math.radians(50)
    return o
