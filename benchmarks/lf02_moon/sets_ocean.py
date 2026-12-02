"""Long-form 2 set "ocean": the Pacific west of Baja California, early afternoon. The capsule under its three mains comes down to
the water, splashes in, and floats, its five orange uprighting bags inflated on top and the mains spread on the swell. Navy divers in
two small boats reach it and tie on lines; the recovery ship (an amphibious transport dock, grey, no markings) floods its well deck
and winches the capsule in through the open stern gate. "sunset": the capsule floating as the sun goes low."""
from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from benchmarks.lf02_moon import chutes as ch
from benchmarks.lf02_moon import common as c
from benchmarks.reentry_shield import orion

EXPOSURE = -1.6
SHIP_AT = Vector((60.0, 260.0, 0.0))      # the ship's stern gate, in the "wide"/"divers" layout
CAMS = {
    "descent": (c.cam((40.0, -70.0, 6.0), (0.0, 0.0, 22.0), 30.0), c.cam((38.0, -66.0, 5.0), (0.0, 0.0, 16.0), 30.0), {"phase": "descent"}),
    "splash": (c.cam((14.0, -26.0, 2.0), (0.0, 0.0, 1.0), 40.0), c.cam((13.5, -25.0, 1.9), (0.0, 0.0, 1.0), 40.0), {"phase": "splash"}),
    "float": (c.cam((9.0, -14.0, 2.2), (0.0, 0.0, 1.2), 35.0), c.cam((8.4, -13.0, 2.0), (0.0, 0.0, 1.2), 35.0), {"phase": "float"}),
    "wide": (c.cam((-30.0, -60.0, 9.0), (10.0, 60.0, 0.0), 30.0), c.cam((-28.0, -56.0, 8.5), (10.0, 60.0, 0.0), 30.0), {"phase": "float", "ship": "far"}),
    "divers": (c.cam((12.0, -16.0, 3.0), (0.0, 0.0, 0.8), 32.0), c.cam((11.0, -15.0, 2.8), (0.0, 0.0, 0.8), 32.0), {"phase": "float", "boats": True}),
    "ship": (c.cam((-25.0, -40.0, 6.0), (0.0, 30.0, 6.0), 28.0), c.cam((-23.0, -37.0, 5.8), (0.0, 30.0, 6.0), 28.0), {"phase": "float", "ship": "near", "boats": True}),
    "well_deck": (c.cam((3.0, 56.0, 5.0), (0.0, 0.0, 1.5), 24.0), c.cam((2.8, 54.0, 4.8), (0.0, 0.0, 1.5), 24.0), {"phase": "float", "ship": "inside"}),
    "sunset": (c.cam((10.0, -15.0, 1.6), (0.0, 0.0, 1.2), 35.0), c.cam((9.4, -14.0, 1.5), (0.0, 0.0, 1.2), 35.0), {"phase": "float", "sun": "low"}),
}
N_SPRAY = 260


def _ship():
    """A grey amphibious transport dock (generic, no markings): a hull that narrows to the bow, the flight deck over the well deck,
    the sloped superstructure and two enclosed octagonal masts; the stern gate lowered into the water, the flooded well deck inside
    with its lamps and the recovery cradle at its far end."""
    import bmesh
    grey = c.mat("Haze grey", (0.2, 0.215, 0.23), rough=0.6, metal=0.1)
    nz = grey.node_tree.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.4
    rr = grey.node_tree.nodes.new("ShaderNodeMapRange")
    rr.inputs["To Min"].default_value, rr.inputs["To Max"].default_value = 0.45, 0.8
    grey.node_tree.links.new(nz.outputs["Fac"], rr.inputs["Value"])
    grey.node_tree.links.new(rr.outputs["Result"], grey.node_tree.nodes["Principled BSDF"].inputs["Roughness"])
    dark = c.mat("Well deck", (0.05, 0.05, 0.055), rough=0.7)
    boot = c.mat("Boot top", (0.03, 0.03, 0.035), rough=0.5)
    parts = []
    L, B, FB, WD = 208.0, 32.0, 12.0, 60.0          # length, beam, freeboard, the well deck's length

    def half_beam(y):
        if y < L * 0.6:
            return B / 2
        u = (y - L * 0.6) / (L * 0.4)
        return B / 2 * math.sqrt(max(0.0, 1.0 - u ** 1.7))

    def solid(name, sections, m):
        """A closed body from (y, half width, z bottom, z top) sections along the length."""
        bm = bmesh.new()
        rings = []
        for (y, hw, z0, z1) in sections:
            hw = max(hw, 0.05)
            rings.append([bm.verts.new(v) for v in ((-hw, y, z0), (hw, y, z0), (hw * 1.04, y, z1), (-hw * 1.04, y, z1))])
        for i in range(len(rings) - 1):
            for k in range(4):
                bm.faces.new((rings[i][k], rings[i][(k + 1) % 4], rings[i + 1][(k + 1) % 4], rings[i + 1][k]))
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        o.data.materials.append(m)
        parts.append(o)
        return o
    ys = [WD + (L - WD) * k / 24 for k in range(25)]
    solid("Hull forward", [(y, half_beam(y), -6.0, FB + 0.8 * max(0.0, y - L * 0.8) / 10) for y in ys], grey)
    for sx in (-1, 1):                                             # the well deck's side walls (the hull's wings)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx * (B / 2 - 3.0), WD / 2, (FB - 6.0) / 2))
        w = bpy.context.object
        w.scale = (6.0, WD, FB + 6.0)
        w.data.materials.append(grey)
        parts.append(w)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, WD / 2, FB - 0.5))       # the flight deck over the well deck
    fd = bpy.context.object
    fd.scale = (B, WD, 1.0)
    fd.data.materials.append(grey)
    parts.append(fd)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, WD / 2, -1.2))           # the well deck's floor, under the flooding
    fl = bpy.context.object
    fl.scale = (B - 12.0, WD, 0.4)
    fl.data.materials.append(dark)
    parts.append(fl)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, WD - 0.5, (FB - 1.2) / 2))  # the well deck's forward bulkhead
    bh = bpy.context.object
    bh.scale = (B - 12.0, 1.0, FB + 1.2)
    bh.data.materials.append(dark)
    parts.append(bh)
    sup = [(WD + 20.0, 13.0, FB, FB + 16.0), (WD + 75.0, 13.0, FB, FB + 16.0)]
    solid("Superstructure", [(y, hw, z0, z1) for (y, hw, z0, z1) in sup], grey)
    solid("Superstructure top", [(WD + 26.0, 10.0, FB + 16.0, FB + 22.0), (WD + 70.0, 10.0, FB + 16.0, FB + 22.0)], grey)
    for y in (WD + 30.0, WD + 66.0):                               # the two enclosed masts
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=4.2, radius2=2.4, depth=24.0, location=(0.0, y, FB + 34.0))
        mst = bpy.context.object
        mst.data.materials.append(grey)
        parts.append(mst)
    solid("Boot top", [(y, half_beam(y) + 0.05, -0.4, 0.6) for y in ys], boot)
    gate = None
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    gate = bpy.context.object
    gate.name = "Stern gate"
    gate.scale = (B - 12.0, 0.6, 11.0)
    gate.rotation_euler = (math.radians(-80), 0, 0)
    gate.location = (0.0, -4.5, -0.6)
    gate.data.materials.append(grey)
    parts.append(gate)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 50.0, -0.4))
    cradle = bpy.context.object
    cradle.name = "Recovery cradle"
    cradle.scale = (6.0, 6.0, 1.6)
    cradle.data.materials.append(c.mat("Cradle", (0.2, 0.3, 0.45), rough=0.4, metal=0.6))
    parts.append(cradle)
    root = bpy.data.objects.new("Ship", None)
    bpy.context.scene.collection.objects.link(root)
    for o in parts:
        o.parent = root
    lamps = []
    for y in (12.0, 28.0, 44.0):
        bpy.ops.object.light_add(type="AREA", location=(0.0, y, FB - 1.6))
        lp = bpy.context.object
        lp.data.size, lp.data.energy, lp.data.color = 6.0, 2500.0, (1.0, 0.9, 0.75)
        lp.rotation_euler = (math.pi, 0, 0)
        lp.parent = root
        lamps.append(lp)
    return root, parts + lamps, cradle


def _boat(name):
    """A rigid-hulled inflatable boat with three divers (dark wetsuits) aboard."""
    tube = c.mat("RHIB tube", (0.12, 0.13, 0.14), rough=0.6)
    hull = c.mat("RHIB hull", (0.4, 0.42, 0.44), rough=0.5)
    suit = c.mat("Wetsuit", (0.02, 0.02, 0.025), rough=0.5)
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    parts = []
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.28, depth=6.0, vertices=24, location=(sx * 0.9, 0, 0.3), rotation=(math.pi / 2, 0, 0))
        o = bpy.context.object
        o.data.materials.append(tube)
        parts.append(o)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.1))
    o = bpy.context.object
    o.scale = (1.6, 6.0, 0.4)
    o.data.materials.append(hull)
    parts.append(o)
    for k, (x, y) in enumerate(((-0.4, -1.0), (0.4, 0.3), (-0.3, 1.5))):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.2, depth=0.8, location=(x, y, 0.75))
        b = bpy.context.object
        b.data.materials.append(suit)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.13, location=(x, y, 1.25))
        h = bpy.context.object
        h.data.materials.append(suit)
        parts += [b, h]
    for o in parts:
        o.parent = root
    return root, parts


def build(sc, camob):
    sky = c.sky(sc, 40.0, 200.0, strength=0.18)
    sun = c.sun_lamp(40.0, 200.0, 4.0)
    sea, md = c.ocean("Pacific", 400.0, 1.2, choppiness=1.1, resolution=14)
    md.repeat_x = md.repeat_y = 12
    sea.location = (-2400.0, -2400.0, 0.0)
    md2 = None
    cap = orion.build()
    for o in cap["shells"] + cap["lamps"]:
        o.hide_render = True
    cap["shield_glow"].outputs[0].default_value = 0.0
    bags = []
    for k in range(5):                                             # the crew module uprighting system's five orange bags
        a = 2 * math.pi * k / 5
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.55, location=(0.55 * math.cos(a), 0.55 * math.sin(a), 3.35))
        b = bpy.context.object
        b.scale = (1.0, 1.0, 1.25)
        b.data.materials.append(c.mat("Uprighting bag", (0.9, 0.3, 0.03), rough=0.45))
        b.parent = cap["root"]
        bags.append(b)
    mains = [ch.Chute(f"Main {k}", "main", sc) for k in range(3)]
    spread = []
    for k in range(3):                                             # the mains collapsed on the water
        me, _, _ = ch.canopy_mesh(f"Spread main {k}", 30.0, 1.0)
        o = bpy.data.objects.new(f"Spread main {k}", me)
        sc.collection.objects.link(o)
        o.data.materials.append(ch._canopy_mat())
        o.scale = (0.32, 0.22, 0.01)
        o.location = (7.0 + 5.0 * math.cos(2.1 * k), 9.0 + 5.0 * math.sin(2.1 * k), 0.05)
        o.rotation_euler = (0, 0, 1.3 * k)
        spread.append(o)
    ship, ship_parts, cradle = _ship()
    boats = [_boat("Boat A"), _boat("Boat B")]
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0)
    drop = bpy.context.object
    drop.data.materials.append(c.mat("Spray", (0.9, 0.93, 0.95), rough=0.2))
    spray = [drop] + [drop.copy() for _ in range(N_SPRAY - 1)]
    for d in spray[1:]:
        sc.collection.objects.link(d)
    rng = np.random.default_rng(7)
    sv = {"az": rng.uniform(0, 2 * math.pi, N_SPRAY), "v": rng.uniform(4.0, 11.0, N_SPRAY), "up": rng.uniform(0.4, 1.0, N_SPRAY),
          "r": rng.uniform(0.04, 0.16, N_SPRAY)}
    bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.12, major_segments=64, minor_segments=8)
    ring = bpy.context.object
    ring.data.materials.append(c.mat("Foam ring", (0.85, 0.87, 0.88), rough=0.6))
    c.bloom(sc, threshold=2.5, strength=0.12, size=0.5)
    return {"cam": camob, "sky": sky, "sun": sun, "sea": sea, "md": md, "cap": cap, "bags": bags, "mains": mains, "spread": spread,
            "ship": ship, "ship_parts": ship_parts, "boats": boats, "spray": spray, "sv": sv, "ring": ring}


def place(ctx, st):
    kind = st["kind"]
    ca, cb, ex = CAMS[kind]
    t, u, ft = st["shot_t"], st["u"], st["film_t"]
    ctx["md"].time = ft * 0.9
    phase = ex["phase"]
    low = ex.get("sun") == "low"
    ctx["sky"].sun_elevation = math.radians(4.0 if low else 40.0)
    ctx["sun"].data.energy = 2.2 if low else 4.0
    ctx["sun"].data.color = (1.0, 0.62, 0.35) if low else (1.0, 0.97, 0.92)
    cap = ctx["cap"]["root"]
    splash_t = 0.35 * st["shot_len"] if phase == "splash" else None
    if phase == "descent":
        z = 30.0 - 26.0 * u
    elif phase == "splash":
        z = max(-0.8, 3.5 - 6.0 * t) if t < splash_t + 0.2 else -0.8 + 0.5 * math.sin(2.0 * (t - splash_t))
    else:
        z = -0.6 + 0.25 * math.sin(0.9 * ft)
    in_deck = ex.get("ship") == "inside"
    base = Vector((0.0, -14.0 + 30.0 * u, z)) if in_deck else Vector((0.0, 0.0, z))
    tilt = Matrix.Rotation(math.radians(5.0 * math.sin(0.7 * ft)), 4, "X") @ Matrix.Rotation(math.radians(4.0 * math.sin(0.5 * ft + 1.0)), 4, "Y")
    cap.matrix_world = Matrix.Translation(base) @ tilt
    afloat = phase == "float"
    c.show(ctx["bags"], afloat)
    for mc in ctx["mains"]:
        c.show(mc.objects(), phase in ("descent", "splash") and (splash_t is None or t < splash_t + 0.6))
    if phase in ("descent", "splash"):
        top = cap.matrix_world @ Vector((0, 0, 3.15))
        for i, mc in enumerate(ctx["mains"]):
            a = 2 * math.pi * i / 3 + 0.4
            d = Vector((0.29 * math.cos(a), 0.29 * math.sin(a), 0.96))
            mc.place(top, d, 0.97 + 0.02 * math.sin(1.7 * ft + i), 28.0, spin=0.05 * ft + i)
    c.show(ctx["spread"], afloat and not in_deck)
    ship = ex.get("ship")
    c.show(ctx["ship_parts"], ship is not None)
    if ship == "far":
        ctx["ship"].matrix_world = Matrix.Translation((300.0, 1400.0, 0.0)) @ Matrix.Rotation(math.radians(200), 4, "Z")
    elif ship == "near":
        ctx["ship"].matrix_world = Matrix.Translation((10.0, 70.0, 0.0)) @ Matrix.Rotation(math.radians(8), 4, "Z")
    elif ship == "inside":
        ctx["ship"].matrix_world = Matrix.Identity(4)
    for k, (root, parts) in enumerate(ctx["boats"]):
        on = bool(ex.get("boats"))
        c.show(parts, on)
        if on:
            root.matrix_world = Matrix.Translation((-5.5 + 11.0 * k, -2.0 + 6.0 * k, 0.1 * math.sin(1.1 * ft + k))) @ Matrix.Rotation(0.6 + 2.4 * k, 4, "Z")
    # the splash
    sv = ctx["sv"]
    k = (t - splash_t) if splash_t is not None else -1.0
    for i, d in enumerate(ctx["spray"]):
        on = 0.0 <= k < 2.2
        d.hide_render = not on
        if on:
            vx, vz = sv["v"][i] * (1 - sv["up"][i] * 0.6), sv["v"][i] * sv["up"][i]
            r = 2.4 + vx * k
            d.location = (r * math.cos(sv["az"][i]), r * math.sin(sv["az"][i]), max(-0.2, vz * k - 4.9 * k * k))
            s = sv["r"][i] * (1.0 - k / 2.4)
            d.scale = (s, s, s)
    ring = ctx["ring"]
    ring.hide_render = not (0.0 <= k < 1.6)                        # the splash's foam ring, only just after the splash
    if 0.0 <= k:
        ring.scale = (2.6 + 3.0 * k, 2.6 + 3.0 * k, max(0.1, 1.0 - k / 1.6))
    ring.location = (base.x, base.y, 0.05)
    c.apply_cam(ctx["cam"], c.lerp_cam(ca, cb, u), clip=(0.05, 2.0e4))
    return {"phase": phase, "capsule_z": round(z, 3)}
