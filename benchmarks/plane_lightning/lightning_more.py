"""EP.41 parts for the rest of the film (Blender only), added after the frozen opening. Every one is hidden from the render unless
its shot shows it, so the opening's frames see exactly the scene they were made with.
- a second bolt that attaches at the left wingtip (the winglet's top);
- the current on the skin: bright beads that race over the fuselage from the nose to the tail (a picture of the current's path;
  the real current crosses the plane in microseconds);
- the cage: the fuselage's frames and stringers as a glowing wire cage, the cabin inside it (floor, seats, passengers);
- carbon fibre: the airliner's skin swapped to a black woven carbon; a skin panel close up with its top ply peeled back and the
  copper mesh under it carrying the current;
- the fuel tank inside the left wing (it glows in the x-ray); a cut-away of the wing's skin over the tank: fasteners through the
  skin, each sealed inside with a cap, the fuel calm under them while sparks hit the outside;
- the test lab: a skin panel on a stand under an electrode, the capacitor bank behind, cables, the arc;
- Bumper in his window seat (EP.40's), patting his bald head.
No text anywhere."""
from __future__ import annotations

import math
import random

import bpy
from mathutils import Vector

from benchmarks.bird_strike import bird_parts as bp
from benchmarks.carrier_wire import detail as cw
from benchmarks.identity import dummy
from benchmarks.plane_lightning import lightning_motion as m
from benchmarks.plane_lightning import lightning_parts as lp
from benchmarks.road_safety import render_jersey_barrier as base

material, cube = base.material, base.cube
_cyl, _sphere, _rbox, emissive = cw._cyl, cw._sphere, cw._rbox, cw.emissive

TIP = math.tan(math.radians(31))
WINGTIP = (-32.0, 6.0 - 30.0 * TIP - 1.5, -0.9 + 30.0 * math.tan(math.radians(6)) + 3.1)   # the winglet's top
PROFILE = [(bp.NOSE_Y, 0.0), (bp.NOSE_Y - 0.4, 0.9), (bp.NOSE_Y - 1.2, 1.6), (bp.NOSE_Y - 2.6, 2.3), (bp.NOSE_Y - 4.5, 2.75),
           (bp.NOSE_Y - 7.0, bp.FUS_R), (-40.0, bp.FUS_R), (-46.0, 2.4), (-52.0, 1.2), (-55.0, 0.3)]
AXIS_Z = 1.2
PANEL_AT = Vector((160.0, 60.0, 90.0))          # the carbon panel, alone in the sky (its own shot)
CUT_AT = Vector((-160.0, 60.0, 90.0))           # the wing-skin cut-away
LAB_AT = Vector((0.0, 900.0, 60.0))             # the test lab (a closed room)
BEADS = 96


def _hide(obs):
    for ob in obs:
        ob.hide_render = True
    return obs


def skin_r(y: float) -> float:
    """The fuselage's radius at station y (the lathe profile, piecewise linear)."""
    p = sorted(PROFILE)
    if y <= p[0][0]:
        return p[0][1]
    for (y0, r0), (y1, r1) in zip(p[:-1], p[1:]):
        if y <= y1:
            return r0 + (r1 - r0) * (y - y0) / (y1 - y0)
    return p[-1][1]


def bead_path(s: float, phi: float) -> tuple:
    """A point on the skin, s = 0 at the nose to 1 at the tail cone, phi around the axis (0 = top)."""
    y = m.NOSE[1] + (m.TAIL[1] - m.NOSE[1]) * s
    r = skin_r(y) + 0.06
    return (r * math.sin(phi), y, AXIS_Z + r * math.cos(phi))


def _strands(name, polylines, w, mat):
    """One mesh of thin square bars along each polyline (fast to build and render)."""
    verts, faces = [], []
    for pts in polylines:
        for a, b in zip(pts[:-1], pts[1:]):
            a, b = Vector(a), Vector(b)
            d = (b - a)
            if d.length < 1e-6:
                continue
            d.normalize()
            u = d.orthogonal().normalized() * w
            v = d.cross(u).normalized() * w
            k = len(verts)
            for p in (a, b):
                for q in (u + v, u - v, -u - v, -u + v):
                    verts.append(tuple(p + q))
            faces += [(k, k + 1, k + 5, k + 4), (k + 1, k + 2, k + 6, k + 5), (k + 2, k + 3, k + 7, k + 6), (k + 3, k, k + 4, k + 7),
                      (k, k + 3, k + 2, k + 1), (k + 4, k + 5, k + 6, k + 7)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob


def wing_bolt(seed=4143):
    """The bolt that attaches at the left winglet's top (it leaves by the opening's tail channel)."""
    rng = random.Random(seed)
    mt = emissive("Wing bolt", (0.78, 0.86, 1.0), 25.0)
    pin = lp._jagged(Vector((-90.0, 60.0, 170.0)), Vector(WINGTIP), 24, 6.0, rng)
    obs = [lp._curve("Wing bolt in", pin, mt, 0.07)]                   # it leaves from the tail (the opening's exit channel)
    for k, i in enumerate((5, 11, 16)):
        a = pin[i]
        obs.append(lp._curve(f"Wing bolt fork {k}", lp._jagged(a, a + Vector((rng.uniform(-35, 35), rng.uniform(-25, 25), rng.uniform(-40, -15))), 8, 3.5, rng), mt, 0.06))
    spot = _sphere("Wingtip glow", 0.22, WINGTIP, emissive("Wingtip spot", (0.9, 0.95, 1.0), 120.0))
    bpy.ops.object.light_add(type="POINT", location=WINGTIP)
    light = bpy.context.object
    light.name = "Wingtip light"
    return {"all": _hide(obs + [spot, light]), "material": mt, "light": light, "channel": obs, "spot": spot}


def beads():
    """The current on the skin: bright little dashes riding the fuselage from nose to tail."""
    mt = emissive("Skin current", (0.7, 0.85, 1.0), 40.0)
    rng = random.Random(4144)
    out = []
    for k in range(BEADS):
        ob = _sphere(f"Current bead {k}", 0.09, (0, 0, 0), mt, scale=(1.0, 4.0, 1.0))
        ob["phase"] = rng.random()
        ob["phi"] = rng.uniform(-math.pi, math.pi)
        ob["speed"] = rng.uniform(0.55, 0.8)
        out.append(ob)
    return {"beads": _hide(out), "material": mt}


def cage_and_cabin():
    """The fuselage as a cage of frames and stringers (glowing), and the cabin it keeps safe: floor, seats, passengers (little
    yellow dummies)."""
    glow = emissive("Cage glow", (0.55, 0.75, 1.0), 6.0)
    rings, lines = [], []
    y = m.NOSE[1] - 1.2
    while y > -52.5:
        r = skin_r(y)
        rings.append([(r * math.sin(a), y, AXIS_Z + r * math.cos(a)) for a in [2 * math.pi * k / 40 for k in range(41)]])
        y -= 1.6
    ys = [m.NOSE[1] - 0.4] + [m.NOSE[1] - 1.2 - 1.6 * k for k in range(0, 48)] + [-54.5]
    for k in range(24):
        a = 2 * math.pi * k / 24
        lines.append([(skin_r(yy) * math.sin(a), yy, AXIS_Z + skin_r(yy) * math.cos(a)) for yy in ys])
    cage = _strands("Cage", rings + lines, 0.035, glow)
    floor = cube("Cabin floor", (0.0, -14.0, -0.25), (5.2, 58.0, 0.12), material("Cabin floor", (0.25, 0.27, 0.32), rough=0.8))
    seat_mt = material("Cabin seat", (0.08, 0.12, 0.3), rough=0.7)
    pax_mt = material("Passenger yellow", (0.95, 0.72, 0.08), rough=0.45)
    S = []
    for row in range(22):
        yy = 12.0 - 2.1 * row
        for x in (-2.0, -1.45, -0.9, 0.9, 1.45, 2.0):
            S.append(cube(f"Cabin seat {row} {x}", (x, yy, 0.25), (0.48, 0.5, 0.12), seat_mt))
            S.append(cube(f"Cabin seat back {row} {x}", (x, yy - 0.27, 0.65), (0.48, 0.1, 0.8), seat_mt))
            S.append(_sphere(f"Passenger head {row} {x}", 0.12, (x, yy + 0.02, 1.1), pax_mt))
            S.append(cube(f"Passenger body {row} {x}", (x, yy, 0.6), (0.36, 0.24, 0.55), pax_mt))
    return {"cage": cage, "glow": glow, "cabin": [floor] + S, "all": _hide([cage, floor] + S)}


def carbon_material():
    """Black woven carbon fibre: a fine checker of two glossy blacks, bumped by a wave weave."""
    mt = material("Carbon weave", (0.02, 0.02, 0.025), rough=0.28)
    nt = mt.node_tree
    b = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ch = nt.nodes.new("ShaderNodeTexChecker")
    ch.inputs["Scale"].default_value = 60.0
    ch.inputs["Color1"].default_value = (0.012, 0.012, 0.014, 1)
    ch.inputs["Color2"].default_value = (0.05, 0.05, 0.055, 1)
    nt.links.new(tc.outputs["Object"], ch.inputs["Vector"])
    nt.links.new(ch.outputs["Color"], b.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    nt.links.new(ch.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return mt


def copper_panel():
    """A skin panel close up (2.4 x 1.6 m): black carbon plies, the top ply's corner peeled back and curling up, under it the
    diamond copper mesh, which glows where the current runs. A strike's bright spot on the mesh."""
    carbon = carbon_material()
    cu = emissive("Copper mesh", (0.95, 0.45, 0.18), 0.0)
    b = cu.node_tree.nodes.get("Principled BSDF")
    b.inputs["Metallic"].default_value = 1.0
    b.inputs["Roughness"].default_value = 0.25
    c = PANEL_AT
    base_ply = cube("Panel base ply", tuple(c + Vector((0, 0, -0.03))), (2.4, 1.6, 0.04), carbon)
    lines = []
    sp = 0.09
    for k in range(-30, 31):
        a = Vector((k * sp, -0.8, 0.0))
        lines.append([tuple(c + a + Vector((-0.8 + t * 1.6, t * 1.6, 0.0))) for t in (0.0, 1.0)])
        lines.append([tuple(c + a + Vector((0.8 - t * 1.6, t * 1.6, 0.0))) for t in (0.0, 1.0)])
    clipped = []
    for a, bb in lines:                                             # keep the strands on the panel's right half (under the peel)
        a, bb = Vector(a), Vector(bb)
        pts = [a.lerp(bb, i / 20) for i in range(21)]
        keep = [tuple(p) for p in pts if -0.15 <= p.x - c.x <= 1.2 and abs(p.y - c.y) <= 0.8]
        if len(keep) > 1:
            clipped.append(keep)
    mesh = _strands("Copper mesh", clipped, 0.012, cu)
    top = cube("Panel top ply", tuple(c + Vector((-0.65, 0.0, 0.012))), (1.1, 1.6, 0.02), carbon)
    me = bpy.data.meshes.new("Peeled ply")                        # the peeled ply: a strip curling up off the mesh
    verts, faces = [], []
    n = 14
    for i in range(n + 1):
        a = i / n * 2.0
        x = 0.0 + 0.55 * math.sin(a) / 1.0
        z = 0.012 + 0.55 * (1 - math.cos(a))
        for yv in (-0.8, 0.8):
            verts.append((c.x - 0.1 + x * 0.9, c.y + yv, c.z + z * 0.8))
    for i in range(n):
        faces.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    me.from_pydata(verts, [], faces)
    peel = bpy.data.objects.new("Peeled ply", me)
    bpy.context.collection.objects.link(peel)
    peel.data.materials.append(carbon)
    sol = peel.modifiers.new("Thick", "SOLIDIFY")
    sol.thickness = 0.02
    spot = _sphere("Mesh strike spot", 0.05, tuple(c + Vector((0.85, 0.35, 0.01))), emissive("Mesh spot", (0.95, 0.95, 1.0), 80.0))
    bolt = lp._curve("Mesh bolt", lp._jagged(c + Vector((3.0, 4.0, 9.0)), c + Vector((0.85, 0.35, 0.01)), 14, 0.5, random.Random(4145)),
                     emissive("Mesh bolt glow", (0.78, 0.86, 1.0), 25.0), 0.02)
    bpy.ops.object.light_add(type="AREA", location=tuple(c + Vector((-1.5, -2.0, 3.0))))
    key = bpy.context.object
    key.name = "Panel key"
    key.data.size, key.data.energy, key.data.color = 3.0, 300.0, (0.7, 0.8, 1.0)
    key.rotation_euler = (c - key.location).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.object.light_add(type="POINT", location=tuple(c + Vector((0.85, 0.35, 0.3))))
    hot = bpy.context.object
    hot.name = "Mesh strike light"
    every = [base_ply, mesh, top, peel, spot, bolt, key, hot]
    return {"all": _hide(every), "copper": cu, "carbon": carbon, "bolt": bolt, "spot": spot, "hot": hot}


def wing_tank():
    """The left wing's fuel tank: the wing's inner box (8-70 % of the span, 15-65 % of the chord), a little thinner."""
    root_le = Vector((-2.6, 6.0, -0.9))
    tip_le = Vector((-32.0, 6.0 - 30.0 * TIP, -0.9 + 30.0 * math.tan(math.radians(6))))
    v = []
    for f in (0.08, 0.70):
        le = root_le.lerp(tip_le, f)
        ch = 9.0 + (2.2 - 9.0) * f
        th = (0.9 + (0.22 - 0.9) * f) * 0.6
        for cf in (0.15, 0.65):
            for zz in (th / 2, -th / 2):
                v.append(tuple(le + Vector((0.0, -ch * cf, zz))))
    # v: [f0 c0 top, f0 c0 bot, f0 c1 top, f0 c1 bot, f1 ...]
    faces = [(0, 2, 6, 4), (1, 5, 7, 3), (0, 4, 5, 1), (2, 3, 7, 6), (0, 1, 3, 2), (4, 6, 7, 5)]
    me = bpy.data.meshes.new("Fuel tank")
    me.from_pydata(v, [], faces)
    ob = bpy.data.objects.new("Fuel tank", me)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(material("Fuel", (0.9, 0.55, 0.1), rough=0.2))
    return {"tank": ob, "all": _hide([ob])}


def cutaway():
    """A slice of wing skin over the tank: the aluminium skin (cut faces bright), 6 fasteners through it, each capped inside with
    a grey sealant dome; the fuel below; a rib either side. Sparks dance on the outside; the inside stays dark and calm."""
    c = CUT_AT
    al = material("Wing skin cut", (0.75, 0.77, 0.8), metal=0.9, rough=0.3)
    seal = material("Sealant cap", (0.32, 0.36, 0.34), rough=0.6)
    fuel = material("Fuel cut", (0.85, 0.5, 0.08), rough=0.05)
    steel = material("Fastener", (0.55, 0.56, 0.6), metal=1.0, rough=0.25)
    P = [cube("Cut skin", tuple(c), (2.6, 1.2, 0.08), al),
         cube("Cut rib a", tuple(c + Vector((-1.25, 0.0, -0.55))), (0.08, 1.2, 1.0), al),
         cube("Cut rib b", tuple(c + Vector((1.25, 0.0, -0.55))), (0.08, 1.2, 1.0), al),
         cube("Cut lower skin", tuple(c + Vector((0.0, 0.0, -1.08))), (2.6, 1.2, 0.08), al),
         cube("Cut fuel", tuple(c + Vector((0.0, 0.0, -0.78))), (2.42, 1.18, 0.5), fuel)]
    heads = []
    for k in range(6):
        x = -1.0 + 0.4 * k
        p = c + Vector((x, 0.0, 0.0))
        heads.append(_cyl(f"Fastener head {k}", 0.045, 0.02, tuple(p + Vector((0, 0, 0.05))), steel))
        P.append(heads[-1])
        P.append(_cyl(f"Fastener shank {k}", 0.022, 0.16, tuple(p + Vector((0, 0, -0.06))), steel))
        P.append(_sphere(f"Sealant cap {k}", 0.06, tuple(p + Vector((0, 0, -0.1))), seal, scale=(1.0, 1.0, 0.8)))
    sp_mt = emissive("Cut spark", (1.0, 0.85, 0.5), 40.0)
    rng = random.Random(4146)
    sparks = []
    for k in range(36):
        s = _sphere(f"Cut spark {k}", 0.012, tuple(c), sp_mt)
        s["home"] = k % 6
        s["dir"] = tuple(Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(0.3, 1.2))).normalized())
        s["speed"] = rng.uniform(0.6, 1.8)
        s["delay"] = rng.uniform(0.0, 0.5)
        sparks.append(s)
    bpy.ops.object.light_add(type="AREA", location=tuple(c + Vector((-1.6, -3.0, 2.2))))
    key = bpy.context.object
    key.name = "Cut key"
    key.data.size, key.data.energy, key.data.color = 3.0, 260.0, (0.75, 0.82, 1.0)
    key.rotation_euler = (c + Vector((0, 0, -0.4)) - key.location).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.object.light_add(type="POINT", location=tuple(c + Vector((0.0, 0.0, 0.5))))
    zap = bpy.context.object
    zap.name = "Cut spark light"
    zap.data.color = (0.8, 0.88, 1.0)
    bpy.ops.object.light_add(type="POINT", location=tuple(c + Vector((0.0, -0.4, -0.75))))
    inside = bpy.context.object
    inside.name = "Tank inside light"
    inside.data.energy, inside.data.color = 25.0, (1.0, 0.75, 0.4)
    every = P + sparks + [key, zap, inside]
    return {"all": _hide(every), "sparks": sparks, "heads": heads, "zap": zap}


def lab():
    """The lightning test lab: a dark hall, a curved skin panel on a stand, the electrode hanging above it, the capacitor bank (two
    rows of tall white cylinders with ribbed insulators) behind, thick cables, and the arc (a jagged bolt) when it fires."""
    c = LAB_AT
    concrete = material("Lab concrete", (0.28, 0.28, 0.3), rough=0.9)
    wall = material("Lab wall", (0.16, 0.17, 0.2), rough=0.95)
    white = material("Capacitor white", (0.85, 0.85, 0.82), rough=0.4)
    ins = material("Insulator brown", (0.42, 0.2, 0.1), rough=0.3)
    cable = material("Cable black", (0.03, 0.03, 0.03), rough=0.5)
    copper = material("Lab copper", (0.9, 0.5, 0.25), metal=1.0, rough=0.25)
    panel = material("Test panel", (0.82, 0.84, 0.86), metal=0.6, rough=0.35)
    P = [cube("Lab floor", tuple(c + Vector((0, 0, -0.05))), (40.0, 40.0, 0.1), concrete),
         cube("Lab back wall", tuple(c + Vector((0, 14.0, 8.0))), (40.0, 0.4, 16.0), wall),
         cube("Lab left wall", tuple(c + Vector((-14.0, 0, 8.0))), (0.4, 40.0, 16.0), wall),
         cube("Lab right wall", tuple(c + Vector((14.0, 0, 8.0))), (0.4, 40.0, 16.0), wall),
         cube("Lab front wall", tuple(c + Vector((0, -16.0, 8.0))), (40.0, 0.4, 16.0), wall),
         cube("Lab ceiling", tuple(c + Vector((0, 0, 16.0))), (40.0, 40.0, 0.4), wall)]
    # the stand and the panel (a curved slice of fuselage skin, 2.4 m wide)
    P += [cube("Stand leg a", tuple(c + Vector((-0.9, 0.0, 0.5))), (0.12, 0.12, 1.0), copper),
          cube("Stand leg b", tuple(c + Vector((0.9, 0.0, 0.5))), (0.12, 0.12, 1.0), copper),
          cube("Stand base", tuple(c + Vector((0, 0, 0.05))), (2.6, 1.2, 0.1), copper)]
    me = bpy.data.meshes.new("Test panel")
    verts, faces = [], []
    for i in range(13):
        a = -0.45 + 0.9 * i / 12
        for yv in (-0.7, 0.7):
            verts.append((c.x + 3.0 * math.sin(a), c.y + yv, c.z + 1.0 + 3.0 * (math.cos(a) - math.cos(0.45))))
    for i in range(12):
        faces.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    me.from_pydata(verts, [], faces)
    pn = bpy.data.objects.new("Test panel", me)
    bpy.context.collection.objects.link(pn)
    pn.data.materials.append(panel)
    pn.modifiers.new("Thick", "SOLIDIFY").thickness = 0.04
    P.append(pn)
    top = c + Vector((0, 0, 1.0 + 3.0 * (1 - math.cos(0.45))))
    P += [_cyl("Electrode rod", 0.05, 2.0, tuple(top + Vector((0, 0, 2.6))), copper),
          _sphere("Electrode tip", 0.12, tuple(top + Vector((0, 0, 1.55))), copper),
          _cyl("Electrode arm", 0.06, 6.0, tuple(top + Vector((0, 3.0, 3.6))), copper, rot=(math.pi / 2, 0, 0))]
    for k in range(6):
        P.append(_cyl(f"Electrode insulator {k}", 0.14, 0.12, tuple(top + Vector((0, 6.0, 3.9 + 0.16 * k))), ins))
    for row, yy in enumerate((8.0, 11.0)):
        for k in range(7):
            x = -9.0 + 3.0 * k
            P.append(_cyl(f"Capacitor {row} {k}", 0.7, 4.0, tuple(c + Vector((x, yy, 2.0))), white))
            for j in range(5):
                P.append(_cyl(f"Capacitor rib {row} {k} {j}", 0.32, 0.1, tuple(c + Vector((x, yy, 4.2 + 0.22 * j))), ins))
            P.append(_sphere(f"Capacitor dome {row} {k}", 0.35, tuple(c + Vector((x, yy, 5.4))), copper))
    for k in range(4):
        pts = [c + Vector((-6.0 + 4.0 * k, 8.0, 0.08)), c + Vector((-3.0 + 2.0 * k, 4.0, 0.08)), c + Vector((-0.6 + 0.4 * k, 0.8, 0.08))]
        P.append(lp._curve(f"Lab cable {k}", [tuple(p) for p in pts], cable, 0.08))
    arc_mt = emissive("Lab arc", (0.8, 0.88, 1.0), 25.0)
    rng = random.Random(4147)
    arcs = [lp._curve(f"Lab arc {k}", lp._jagged(top + Vector((0, 0, 1.45)), top + Vector((rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), 0.02)), 12, 0.18, rng), arc_mt, 0.03 if k == 0 else 0.012)
            for k in range(3)]
    sp_mt = emissive("Lab spark", (1.0, 0.85, 0.5), 40.0)
    sparks = []
    for k in range(40):
        s = _sphere(f"Lab spark {k}", 0.02, tuple(top), sp_mt)
        s["dir"] = tuple(Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(0.1, 1.0))).normalized())
        s["speed"] = rng.uniform(1.0, 4.0)
        sparks.append(s)
    lights = []
    for k, x in enumerate((-6.0, 0.0, 6.0)):
        bpy.ops.object.light_add(type="AREA", location=tuple(c + Vector((x, 2.0, 15.0))))
        L = bpy.context.object
        L.name = f"Lab ceiling light {k}"
        L.data.size, L.data.energy, L.data.color = 3.0, 900.0, (0.75, 0.85, 1.0)
        L.rotation_euler = (0.0, 0.0, 0.0)
        lights.append(L)
    bpy.ops.object.light_add(type="POINT", location=tuple(top + Vector((0, 0, 0.8))))
    arc_light = bpy.context.object
    arc_light.name = "Lab arc light"
    arc_light.data.color, arc_light.data.shadow_soft_size = (0.8, 0.88, 1.0), 0.3
    every = P + arcs + sparks + lights + [arc_light]
    return {"all": _hide(every), "arcs": arcs, "arc_mt": arc_mt, "sparks": sparks, "arc_light": arc_light, "top": top}


def hair_seat(plane_parts):
    """EP.40's window seat, Bumper in it (reused: the same plane, the same seat over the wing)."""
    from benchmarks.bird_strike import bird_more
    return bird_more.window_seat(plane_parts, None)
