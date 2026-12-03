"""Long-form 2 set "space": Orion as it flew Artemis I: the crew module (benchmarks/reentry_shield/orion.py, true size) on the
European Service Module (about 4 m across, four solar-array wings of three panels in an X, about 19 m tip to tip, the main engine's
nozzle behind), the Moon from NASA's CGI Moon Kit (LRO colour and elevation), the Earth from NASA's Blue Marble with the day's NOAA-20
VIIRS image over the eastern Pacific, and the whole space station (EP.42's NASA model) for the low-orbit comparison.

Deep-space shots use the Earth and Moon scaled down (K) and moved in so their angular sizes are true while the numbers stay in range;
near-Earth shots use the true-scale planet below. The stack's local axes: +z toward the crew module's docking tunnel."""
from __future__ import annotations

import math
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

from benchmarks.lf02_moon import common as c
from benchmarks.reentry_shield import orion
from benchmarks.reentry_shield.render_reentry_3d import REGION
from benchmarks.space_shield import real_scene as rs

MOON = Path(__file__).resolve().parents[2] / "assets/nasa_moon"
R_MOON = 1_737_400.0
K = 1.0e-3
SUN = (-0.6, 0.55, -0.35)

# kind: camera a, camera b (stack-relative), backdrop, extra
CAMS = {
    "moon": (c.cam((16.0, -10.0, 4.0), (0.0, 0.0, -2.0), 30.0), c.cam((15.0, -9.0, 3.6), (0.0, 0.0, -2.0), 30.0), "moon_big", {}),
    "flyby": (c.cam((-9.0, 14.0, 2.0), (0.0, 0.0, -2.0), 24.0), c.cam((9.0, 14.0, 1.0), (0.0, 0.0, -2.0), 24.0), "earth_far", {}),
    "wide_moon": (c.cam((14.0, -22.0, 26.0), (0.0, 0.0, -8.0), 30.0), c.cam((13.0, -20.5, 24.5), (0.0, 0.0, -8.0), 30.0), "moon_flyby", {}),
    "selfie": (c.cam((7.2, 7.2, -4.6), (0.0, 0.0, 0.4), 16.0), c.cam((7.2, 7.2, -4.6), (0.0, 0.0, 0.6), 16.0), "both_selfie", {}),
    "far": (c.cam((14.0, -22.0, 5.0), (0.0, 0.0, -2.0), 40.0), c.cam((17.0, -30.0, 7.0), (0.0, 0.0, -2.0), 40.0), "both_far", {}),
    "stack": (c.cam((12.0, -14.0, 3.0), (0.0, 0.0, -2.5), 26.0), c.cam((16.0, -6.0, 2.0), (0.0, 0.0, -2.5), 26.0), "earth_far", {}),
    "sep": (c.cam((10.0, -9.0, 4.0), (0.0, 0.0, -2.0), 28.0), c.cam((9.5, -8.4, 3.7), (0.0, 0.0, -2.0), 28.0), "earth_near", {"sep": (0.0, 0.25)}),
    "drift": (c.cam((7.0, -8.0, 6.0), (0.0, 0.0, -4.0), 26.0), c.cam((7.5, -8.5, 6.0), (0.0, 0.0, -6.0), 26.0), "earth_near", {"sep": (0.3, 1.0)}),
    "turn": (c.cam((7.0, -9.0, 8.0), (0.0, 0.0, -3.0), 28.0), c.cam((6.5, -8.4, 7.4), (0.0, 0.0, -3.0), 28.0), "earth_near", {"sep": 9.0, "turn": True}),
    "over_us": (c.cam((10.0, -11.0, 4.0), (0.0, 0.0, -0.5), 24.0), c.cam((9.0, -10.0, 3.6), (0.0, 0.0, -0.5), 24.0), "earth_us", {"sep": 9.0}),
    "iss": (c.cam((-160.0, -60.0, 50.0), (0.0, 0.0, -10.0), 30.0), c.cam((-150.0, -55.0, 47.0), (0.0, 0.0, -10.0), 30.0), "iss", {}),
    "inbound": (c.cam((5.4, -10.8, 9.7), (0.0, 0.0, -4.0), 26.0), c.cam((4.3, -8.6, 7.8), (0.0, 0.0, -4.0), 26.0), "earth_inbound", {"sep": 9.0, "turn": 1.0, "linear": True}),
    "limb": (c.cam((-6.0, -14.0, 1.2), (0.0, 8.0, 0.6), 26.0), c.cam((-5.4, -12.6, 1.1), (0.0, 8.0, 0.6), 26.0), "earth_limb", {"sep": 9.0, "turn": 1.0}),
    "a2": (c.cam((15.0, -12.0, 5.0), (0.0, 0.0, -2.0), 30.0), c.cam((14.0, -11.0, 4.6), (0.0, 0.0, -2.0), 30.0), "earth_far", {}),
}
EXPOSURE = -0.4


def _service_module():
    """The European Service Module and the crew module adapter, below the heat shield (local -z)."""
    parts = []
    mli = c.mat("ESM blanket", (0.78, 0.78, 0.76), rough=0.55, metal=0.15)
    nt = mli.node_tree
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 9.0
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.25
    nt.links.new(nz.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], nt.nodes["Principled BSDF"].inputs["Normal"])
    dark = c.mat("ESM radiator", (0.05, 0.05, 0.055), rough=0.35, metal=0.3)
    metal = c.mat("ESM metal", (0.6, 0.6, 0.62), rough=0.3, metal=1.0)
    noz = c.mat("ESM nozzle", (0.12, 0.1, 0.09), rough=0.45, metal=0.9)
    cell = c.mat("ESM solar cells", (0.02, 0.03, 0.08), rough=0.18, metal=0.2)
    ct = cell.node_tree
    br = ct.nodes.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value = 18.0
    br.inputs["Mortar Size"].default_value = 0.02
    br.inputs["Color1"].default_value = (0.02, 0.03, 0.09, 1)
    br.inputs["Color2"].default_value = (0.03, 0.04, 0.11, 1)
    br.inputs["Mortar"].default_value = (0.5, 0.5, 0.52, 1)
    br.offset = 0.0
    ct.links.new(br.outputs["Color"], ct.nodes["Principled BSDF"].inputs["Base Color"])

    def cyl(name, r1, r2, z0, z1, m, verts=96):
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=z1 - z0, location=(0, 0, (z0 + z1) / 2))
        o = bpy.context.object
        o.name = name
        o.data.materials.append(m)
        bpy.ops.object.shade_smooth()
        parts.append(o)
        return o
    cyl("Crew module adapter", 2.05, 2.45, -1.25, -0.25, mli)
    cyl("Service module", 2.05, 2.05, -5.0, -1.25, mli)
    for k in range(4):                                             # radiator panels between the wings
        a = math.radians(45 + 90 * k)
        bpy.ops.mesh.primitive_cube_add(size=1.0)
        p = bpy.context.object
        p.name = f"Radiator {k}"
        p.scale = (0.02, 1.6, 2.4)
        p.location = (2.07 * math.cos(a), 2.07 * math.sin(a), -3.1)
        p.rotation_euler = (0, 0, a)
        p.data.materials.append(dark)
        parts.append(p)
    cyl("Aft bulkhead", 2.05, 1.2, -5.35, -5.0, metal)
    cyl("Main engine nozzle", 0.32, 0.95, -6.9, -5.35, noz)
    wings = []
    for k in range(4):                                             # four wings in an X, each three panels on a short arm
        a = math.radians(90 * k)
        root = bpy.data.objects.new(f"Wing {k}", None)
        bpy.context.scene.collection.objects.link(root)
        root.location = (0, 0, -4.4)
        root.rotation_euler = (0, 0, a)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.07, depth=1.2, vertices=16, location=(2.6, 0, 0), rotation=(0, math.pi / 2, 0))
        arm = bpy.context.object
        arm.name = f"Wing arm {k}"
        arm.data.materials.append(metal)
        arm.parent = root
        parts.append(arm)
        for j in range(3):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(3.3 + 1.0 + j * 2.05, 0, 0))
            pn = bpy.context.object
            pn.name = f"Wing {k} panel {j}"
            pn.scale = (2.0, 2.0, 0.04)
            pn.data.materials.append(cell)
            pn.parent = root
            parts.append(pn)
        wings.append(root)
    return parts, wings


def _moon():
    mt = bpy.data.materials.new("Moon")
    mt.use_nodes = True
    nt = mt.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.95
    b.inputs["Specular IOR Level"].default_value = 0.1
    col = nt.nodes.new("ShaderNodeTexImage")
    col.image = bpy.data.images.load(str(MOON / "moon_color_8k.jpg"))
    col.interpolation = "Cubic"
    nt.links.new(col.outputs["Color"], b.inputs["Base Color"])
    hgt = nt.nodes.new("ShaderNodeTexImage")
    hgt.image = bpy.data.images.load(str(MOON / "moon_height_4k.png"))
    hgt.image.colorspace_settings.name = "Non-Color"
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 1.0
    bmp.inputs["Distance"].default_value = 18.0 * K                # the elevation map spans about 19.6 km
    nt.links.new(hgt.outputs["Color"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], b.inputs["Normal"])
    bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=R_MOON * K)
    moon = bpy.context.object
    moon.name = "Moon"
    bpy.ops.object.shade_smooth()
    moon.data.materials.append(mt)
    return moon


def build(sc, camob):
    rs.world(sc, stars=0.25)
    root = bpy.data.objects.new("Stack", None)
    sc.collection.objects.link(root)
    cap = orion.build()
    cap["root"].parent = root
    for o in cap["shells"] + cap["lamps"]:
        o.hide_render = True
    cap["shield_glow"].outputs[0].default_value = 0.0
    esm_root = bpy.data.objects.new("ESM", None)
    sc.collection.objects.link(esm_root)
    esm_root.parent = root
    esm, wings = _service_module()
    for o in esm + wings:
        if o.parent is None:
            o.parent = esm_root
    earth = rs.earth(28.0, -125.0, region=REGION, alt=420_000.0)
    rest = {o.name: o.matrix_world.copy() for o in earth["parts"]}
    moon = _moon()
    iss = rs.station()
    iss["root"].location = (0.0, 0.0, 0.0)
    sun_far = rs.sun("Sun far", direction=SUN, energy=4.0)
    sun_near = rs.sun("Sun near", direction=SUN, energy=5.0)
    rs.link_light(sun_far, earth["parts"][:2] + [moon], "Lit by the far sun")
    near_parts = [o for o in cap["parts"]] + [o for o in esm if o.type == "MESH"] + iss["parts"]
    rs.link_light(sun_near, near_parts, "Lit by the near sun")
    return {"root": root, "cap": cap, "esm": esm_root, "esm_parts": esm, "earth": earth, "rest": rest, "moon": moon, "iss": iss,
            "sun_far": sun_far, "sun_near": sun_near, "cam": camob}


def _place_far(ob_parts, rest, centre: Vector, k: float, spin: Matrix):
    """The planet scaled by k with its centre at `centre` (the near-Earth layout puts its centre at -(R+420 km) z)."""
    c0 = Vector((0.0, 0.0, -(rs.R_EARTH + 420_000.0)))
    for o in ob_parts:
        o.matrix_world = Matrix.Translation(centre) @ spin @ Matrix.Scale(k, 4) @ Matrix.Translation(-c0) @ rest[o.name]


def place(ctx, st):
    kind = st["kind"]
    ca, cb, back, extra = CAMS[kind]
    u = st["u"]
    t = st["shot_t"]
    root, esm = ctx["root"], ctx["esm"]
    # the stack's attitude: the crew module's axis along +z, a slow roll for life
    root.matrix_world = Matrix.Rotation(0.03 * st["film_t"], 4, "Z")
    s = extra.get("sep", 0.0)
    if isinstance(s, tuple):
        s = s[0] + (s[1] - s[0]) * u
    gone = s >= 5.0
    esm.matrix_basis = Matrix.Translation((0.0, 0.0, -3.0 * s)) @ Matrix.Rotation(0.35 * s, 4, "X") if not gone else Matrix.Translation((0, 0, -1e5))
    turn = extra.get("turn")
    if turn is True:
        a = math.radians(150.0) * c.smooth(u)
    elif turn:
        a = math.radians(150.0)
    else:
        a = 0.0
    ctx["cap"]["root"].matrix_basis = Matrix.Rotation(a, 4, "X")
    c.show(ctx["iss"]["parts"], back == "iss")
    c.show([o for o in ctx["cap"]["parts"]], back != "iss")
    c.show([o for o in ctx["esm_parts"] if o.type == "MESH"], back != "iss" and not gone)
    moon, earth = ctx["moon"], ctx["earth"]
    moon.hide_render = back not in ("moon_big", "moon_flyby", "both_selfie", "both_far")
    c.show(earth["parts"], back not in ("moon_big", "moon_flyby"))
    spin = Matrix.Rotation(0.004 * st["film_t"], 4, "Z")
    # the backdrops: true angular sizes, the bodies K times smaller and K times closer
    def at(d, dist):
        return Vector(d).normalized() * dist
    if back == "moon_big":
        moon.location = at((-0.45, 0.85, -0.25), R_MOON * K / math.tan(math.radians(13.0)))
    elif back == "moon_flyby":
        moon.location = Vector((0.0, 0.0, -(R_MOON + 900_000.0) * K))
    elif back == "both_selfie":
        moon.location = at((-0.88, -0.28, 0.40), R_MOON * K / math.tan(math.radians(3.5)))
        _place_far(earth["parts"], ctx["rest"], at((-0.93, -0.12, 0.36), rs.R_EARTH * K / math.tan(math.radians(0.85))), K, spin)
    elif back == "both_far":
        moon.location = at((-0.55, 0.80, -0.20), R_MOON * K / math.tan(math.radians(4.0)))
        _place_far(earth["parts"], ctx["rest"], at((-0.45, 0.85, -0.30), rs.R_EARTH * K / math.tan(math.radians(0.85))), K, spin)
    if back in ("earth_far",):
        _place_far(earth["parts"], ctx["rest"], at((-0.35, 0.9, -0.25), rs.R_EARTH * K / math.tan(math.radians(5.0))), K, spin)
    elif back in ("earth_near", "earth_us", "earth_inbound", "earth_limb", "iss"):
        alt = {"earth_near": 3_000_000.0, "earth_us": 900_000.0, "earth_inbound": 6_000_000.0, "earth_limb": 160_000.0, "iss": 420_000.0}[back]
        tilt = {"earth_near": 0.0, "earth_us": math.radians(6.0), "earth_inbound": math.radians(-25.0), "earth_limb": math.radians(-1.5), "iss": 0.0}[back]
        drop = Matrix.Translation((0.0, 0.0, -(alt - 420_000.0)))
        rot = Matrix.Rotation(tilt, 4, "X")
        cen = Vector((0.0, 0.0, -(rs.R_EARTH + 420_000.0)))
        turnm = Matrix.Translation(cen) @ Matrix.Rotation(-11_000.0 * st["film_t"] / (rs.R_EARTH + alt), 4, "X") @ Matrix.Translation(-cen)
        for o in earth["parts"]:
            o.matrix_world = drop @ rot @ turnm @ ctx["rest"][o.name]
    cm = c.lerp_cam(ca, cb, u, ease=not extra.get("linear"))
    offs = Vector((0, 0, 0))
    if back == "iss":
        offs = Vector((0, 0, 0))
    c.apply_cam(ctx["cam"], cm, offset=offs, clip=(0.05, 3.0e7))
    return {"backdrop": back, "separation": round(s, 3), "turn_deg": round(math.degrees(a), 1)}
