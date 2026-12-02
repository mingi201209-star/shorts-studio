"""Long-form 2 set "chutes": the capsule, its glow gone and its backshell scorched, falling through the afternoon sky over the
Pacific off Baja California; the parachute sequence (NASA): the forward bay cover pulled off by three small chutes, two drogues,
three pilots pulling out the three mains (reefed, then fully open, 116 ft each). Clouds below, the ocean far below; the capsule's
place is fixed and the world rises past it."""
from __future__ import annotations

import math

import bpy
from mathutils import Matrix, Vector

from benchmarks.lf02_moon import chutes as ch
from benchmarks.lf02_moon import common as c
from benchmarks.reentry_shield import orion

EXPOSURE = -1.6
TOP = Vector((0.0, 0.0, 3.15))            # the riser's attach point on the capsule (local, the docking tunnel's top)
SUN_EL, SUN_ROT = 38.0, 160.0
CAMS = {
    "fall": (c.cam((9.0, -12.0, 1.5), (0.0, 0.0, 1.0), 35.0), c.cam((8.2, -11.0, 1.4), (0.0, 0.0, 1.0), 35.0), {"seq": "none", "fall": 120.0}),
    "fbc": (c.cam((7.0, -9.5, 2.5), (0.0, 0.0, 4.5), 32.0), c.cam((6.6, -9.0, 2.6), (0.0, 0.0, 5.5), 32.0), {"seq": "fbc", "fall": 100.0}),
    "drogue": (c.cam((14.0, -26.0, 4.0), (0.0, 0.0, 14.0), 30.0), c.cam((13.0, -24.0, 4.0), (0.0, 0.0, 16.0), 30.0), {"seq": "drogue", "fall": 60.0}),
    "pilot": (c.cam((22.0, -40.0, 8.0), (0.0, 0.0, 24.0), 28.0), c.cam((21.0, -38.0, 8.0), (0.0, 0.0, 26.0), 28.0), {"seq": "pilot", "fall": 30.0}),
    "mains_wide": (c.cam((70.0, -140.0, 10.0), (0.0, 0.0, 38.0), 32.0), c.cam((66.0, -132.0, 10.0), (0.0, 0.0, 38.0), 32.0), {"seq": "mains", "fall": 8.0}),
    "under": (c.cam((3.0, -4.0, -8.0), (0.0, 0.0, 50.0), 16.0), c.cam((2.6, -3.6, -7.5), (0.0, 0.0, 50.0), 16.0), {"seq": "mains", "fall": 8.0}),
}


def _clouds():
    mt = bpy.data.materials.new("Cloud deck")
    mt.use_nodes = True
    nt = mt.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.95, 0.95, 0.96, 1)
    b.inputs["Roughness"].default_value = 1.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.0006 * 1.0
    nz.inputs["Detail"].default_value = 12.0
    nz.inputs["Roughness"].default_value = 0.62
    mp = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    nz.inputs["Scale"].default_value = 0.0009
    rr = nt.nodes.new("ShaderNodeMapRange")
    rr.inputs["From Min"].default_value, rr.inputs["From Max"].default_value = 0.6, 0.7
    nt.links.new(nz.outputs["Fac"], rr.inputs["Value"])
    nt.links.new(rr.outputs["Result"], b.inputs["Alpha"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.6
    bp.inputs["Distance"].default_value = 60.0
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    bpy.ops.mesh.primitive_plane_add(size=120_000.0)
    o = bpy.context.object
    o.name = "Cloud deck"
    o.data.materials.append(mt)
    return o


def build(sc, camob):
    c.sky(sc, SUN_EL, SUN_ROT, strength=0.18)
    sun = c.sun_lamp(SUN_EL, SUN_ROT, 4.5)
    cap = orion.build()
    for o in cap["shells"] + cap["lamps"]:
        o.hide_render = True
    cap["shield_glow"].outputs[0].default_value = 0.0
    for nd in cap["back"][0].data.materials[0].node_tree.nodes:           # the backshell scorched after entry
        if nd.type == "BSDF_PRINCIPLED":
            nd.inputs["Coat Weight"].default_value = 0.0
    clouds = _clouds()
    bpy.ops.mesh.primitive_plane_add(size=400_000.0)
    sea = bpy.context.object
    sea.data.materials.append(c.mat("Sea far", (0.004, 0.02, 0.04), rough=0.25))
    cs = {"fbc": [ch.Chute(f"FBC chute {k}", "fbc", sc) for k in range(3)],
          "drogue": [ch.Chute(f"Drogue {k}", "drogue", sc) for k in range(2)],
          "pilot": [ch.Chute(f"Pilot {k}", "pilot", sc) for k in range(3)],
          "main": [ch.Chute(f"Main {k}", "main", sc) for k in range(3)]}
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=1.0, radius2=0.62, depth=0.35)   # the forward bay cover
    fbc = bpy.context.object
    fbc.data.materials.append(c.mat("Forward bay cover", (0.62, 0.62, 0.62), rough=0.4, metal=0.6))
    bags = []
    for k in range(3):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.35, depth=1.0, vertices=16)
        bg = bpy.context.object
        bg.data.materials.append(c.mat("Chute bag", (0.85, 0.85, 0.8), rough=0.8))
        bags.append(bg)
    c.bloom(sc, threshold=2.0, strength=0.15, size=0.5)
    return {"cam": camob, "cap": cap, "clouds": clouds, "sea": sea, "cs": cs, "fbc": fbc, "bags": bags}


def _spread(k, n, ang_deg):
    """A unit direction tilted ang_deg from straight up, fanned out around the vertical."""
    if n == 1:
        return Vector((0, 0, 1))
    a = 2 * math.pi * k / n + 0.4
    t = math.radians(ang_deg)
    return Vector((math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), math.cos(t)))


def place(ctx, st):
    ca, cb, ex = CAMS[st["kind"]]
    t, u, ft = st["shot_t"], st["u"], st["film_t"]
    seq = ex["seq"]
    swing = math.radians(6.0 * math.sin(1.3 * ft) if seq != "none" else 12.0 * math.sin(0.8 * ft))
    rot = Matrix.Rotation(swing, 4, "X") @ Matrix.Rotation(0.3 * math.sin(0.4 * ft), 4, "Z")
    ctx["cap"]["root"].matrix_world = rot
    top = rot @ TOP
    fall_alt = {"none": 9000.0, "fbc": 7600.0, "drogue": 7000.0, "pilot": 3000.0, "mains": 1500.0}[seq] - ex["fall"] * t
    ctx["clouds"].location = (0.0, 0.0, -max(200.0, fall_alt - 1200.0))
    ctx["sea"].location = (0.0, 0.0, -fall_alt)
    for group in ctx["cs"].values():
        for chute in group:
            c.show(chute.objects(), False)
    ctx["fbc"].hide_render = True
    for bg in ctx["bags"]:
        bg.hide_render = True
    ramp = lambda a, b: min(1.0, max(0.0, (u - a) / (b - a)))                 # noqa: E731
    if seq == "fbc":
        k = ramp(0.15, 0.6)
        ctx["fbc"].hide_render = False
        ctx["fbc"].matrix_world = Matrix.Translation(top + Vector((0.3 * k, 0.1 * k, 0.2 + 6.0 * k * k))) @ Matrix.Rotation(0.9 * k, 4, "X")
        for i, chute in enumerate(ctx["cs"]["fbc"]):
            c.show(chute.objects(), k > 0)
            if k > 0:
                chute.place(ctx["fbc"].location, _spread(i, 3, 22), min(1.0, 0.1 + k * 1.2), 1.5 + 3.0 * k)
    if seq == "drogue":
        k = ramp(0.1, 0.45)
        for i, chute in enumerate(ctx["cs"]["drogue"]):
            c.show(chute.objects(), True)
            chute.place(top, _spread(i, 2, 12), 0.05 + 0.95 * k ** 0.7, 8.0 + 14.0 * k, spin=0.3 * ft)
    if seq == "pilot":
        k = ramp(0.05, 0.4)
        km = ramp(0.45, 0.95)
        for i, chute in enumerate(ctx["cs"]["pilot"]):
            c.show(chute.objects(), True)
            chute.place(top + _spread(i, 3, 18) * (6.0 + 30.0 * km), _spread(i, 3, 18), 0.3 + 0.7 * k, 5.0)
        for i, chute in enumerate(ctx["cs"]["main"]):
            c.show(chute.objects(), km > 0)
            if km > 0:
                chute.place(top, _spread(i, 3, 16), 0.12 + 0.18 * km, 10.0 + 18.0 * km)       # out of their bags, reefed
    if seq == "mains":
        for i, chute in enumerate(ctx["cs"]["main"]):
            c.show(chute.objects(), True)
            breath = 0.02 * math.sin(1.7 * ft + i)
            chute.place(top, _spread(i, 3, 17), 0.97 + breath, 28.0, spin=0.05 * ft + i)
    c.apply_cam(ctx["cam"], c.lerp_cam(ca, cb, u), clip=(0.1, 5.0e5))
    return {"sequence": seq, "altitude_m": round(fall_alt, 1)}
