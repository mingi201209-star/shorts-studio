"""EP.40 scene parts (Blender only), detailed from the start:
- the airliner climbing out (in its own frame: +y forward): a white fuselage with a row of cabin windows, the cockpit's dark
  windscreen, a swept wing with its slats and flaps out for takeoff, a winglet, the landing lights on, red beacons;
- the left engine, big: a white nacelle with a polished inlet lip, the dark fan case, 22 twisted wide-chord titanium blades, the
  spinner with its white spiral, the outlet guide vanes behind the fan, the pylon;
- a Canada goose: brown-grey body, pale breast, black neck and head with the white chin strap, black tail with white under it,
  long dark wings that beat; a few more geese of its flock;
- far below: the airfield (runway with its centre line, taxiways, grass, a terminal) and fields, under a low golden morning sun.
No text anywhere (no registration, no logos)."""
from __future__ import annotations

import math
import random

import bpy
from mathutils import Vector

from benchmarks.bird_strike import bird_motion as m
from benchmarks.carrier_wire import detail as cw
from benchmarks.road_safety import render_jersey_barrier as base

material, cube = base.material, base.cube
_mesh, _cyl, _sphere, _rbox, emissive = cw._mesh, cw._cyl, cw._sphere, cw._rbox, cw.emissive

FUS_R = 2.95                       # fuselage radius
FUS_X = 0.0
NOSE_Y = 22.0                      # the nose's tip, ahead of the engine's fan face (y = 4)
NAC_R = 1.85                       # the nacelle's outer radius at the lip


def mats():
    return {
        "white": material("Airliner white", (0.86, 0.87, 0.88), metal=0.1, rough=0.3),
        "belly": material("Airliner belly grey", (0.55, 0.57, 0.6), metal=0.2, rough=0.35),
        "window": material("Cabin window", (0.02, 0.025, 0.03), metal=0.3, rough=0.08),
        "wing": material("Wing grey", (0.62, 0.64, 0.66), metal=0.4, rough=0.35),
        "lip": material("Inlet lip", (0.85, 0.86, 0.88), metal=1.0, rough=0.12),
        "case": material("Fan case", (0.13, 0.135, 0.14), metal=0.5, rough=0.45),
        "blade": material("Titanium blade", (0.55, 0.56, 0.58), metal=1.0, rough=0.22),
        "spinner": material("Spinner", (0.06, 0.06, 0.065), metal=0.6, rough=0.2),
        "spiral": material("Spinner spiral", (0.95, 0.95, 0.95), rough=0.3),
        "vane": material("Guide vane", (0.25, 0.26, 0.28), metal=0.8, rough=0.35),
        "light": emissive("Landing light", (1.0, 0.96, 0.88), 60.0),
        "beacon": emissive("Beacon", (1.0, 0.05, 0.03), 30.0),
        "nav_red": emissive("Nav red", (1.0, 0.05, 0.03), 12.0),
        "goose_body": material("Goose body", (0.20, 0.16, 0.12), rough=0.8),
        "goose_breast": material("Goose breast", (0.62, 0.56, 0.48), rough=0.85),
        "goose_black": material("Goose black", (0.03, 0.03, 0.03), rough=0.6),
        "goose_white": material("Goose white", (0.9, 0.9, 0.88), rough=0.7),
        "goose_wing": material("Goose wing", (0.17, 0.14, 0.11), rough=0.8),
        "goose_primary": material("Goose primaries", (0.08, 0.07, 0.06), rough=0.7),
        "grass": _grass(),
        "runway": material("Runway", (0.10, 0.10, 0.11), rough=0.8),
        "paint": material("Runway paint", (0.9, 0.9, 0.88), rough=0.6),
        "taxi": material("Taxiway", (0.16, 0.16, 0.17), rough=0.8),
        "terminal": material("Terminal", (0.55, 0.57, 0.6), metal=0.3, rough=0.4),
        "glass": material("Terminal glass", (0.08, 0.14, 0.2), metal=0.6, rough=0.1),
    }


def _grass():
    """Fields seen from the air: green and straw patches."""
    mt = material("Fields", (0.18, 0.28, 0.10), rough=0.9)
    nt = mt.node_tree
    b = nt.nodes.get("Principled BSDF")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 0.004
    n.inputs["Detail"].default_value = 4.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.12, 0.22, 0.07, 1)
    ramp.color_ramp.elements[1].color = (0.42, 0.38, 0.18, 1)
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.42, 0.62
    nt.links.new(n.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    return mt


def _lathe(name, profile, mat, segs=64, axis_y=True):
    """A surface of revolution about the y axis from a profile of (y, r) points."""
    verts, faces = [], []
    n = len(profile)
    for k in range(segs):
        a = 2 * math.pi * k / segs
        for y, r in profile:
            verts.append((r * math.cos(a), y, r * math.sin(a)))
    for k in range(segs):
        k2 = (k + 1) % segs
        for i in range(n - 1):
            faces.append((k * n + i, k * n + i + 1, k2 * n + i + 1, k2 * n + i))
    ob = _mesh(name, verts, faces, mat, smooth=True)
    return ob


def airliner(mt):
    """The plane in its own frame. Returns its parts and its lights."""
    P = []
    prof = [(NOSE_Y, 0.0), (NOSE_Y - 0.4, 0.9), (NOSE_Y - 1.2, 1.6), (NOSE_Y - 2.6, 2.3), (NOSE_Y - 4.5, 2.75), (NOSE_Y - 7.0, FUS_R),
            (-40.0, FUS_R), (-46.0, 2.4), (-52.0, 1.2), (-55.0, 0.3)]
    fus = _lathe("Fuselage", prof, mt["white"], segs=72)
    fus.location = (FUS_X, 0.0, 1.2)
    P.append(fus)
    for sx in (-1, 1):                                              # the cockpit's windscreen panes (dark)
        for k in range(3):
            a = math.radians(18 + 16 * k)
            w = cube(f"Windscreen {sx} {k}", (sx * 1.9 * math.sin(a), NOSE_Y - 3.1 + 0.25 * k, 1.2 + 1.55 * math.cos(a) * 0.7 + 0.6), (0.7, 0.05, 0.42), mt["window"])
            w.rotation_euler = (0.9, sx * 0.35 * k, -sx * (0.2 + 0.35 * k))
            P.append(w)
    for side in (-1, 1):                                            # cabin windows
        for k in range(46):
            y = NOSE_Y - 9.5 - k * 1.0
            if -6.0 < y < -1.0 and side < 0:
                continue
            w = _rbox(f"Cabin window {side} {k}", (side * (FUS_R - 0.02), y, 1.75), (0.08, 0.28, 0.4), mt["window"], 0.06)
            P.append(w)
        P.append(cube(f"Door outline {side}", (side * (FUS_R - 0.01), NOSE_Y - 8.0, 1.2), (0.04, 1.0, 1.9), mt["belly"]))
    P.append(cube("Belly fairing", (0.0, -4.0, -1.55), (5.0, 16.0, 0.6), mt["belly"]))
    # the wings: swept 31 degrees, root chord 9 m, tip chord 2.2 m, span 30 m each side, dihedral 6 degrees
    for side in (-1, 1):
        root_le, tip_le = Vector((side * 2.6, 6.0, -0.9)), Vector((side * 32.0, 6.0 - 30.0 * math.tan(math.radians(31)), -0.9 + 30.0 * math.tan(math.radians(6))))
        rc, tc_, th0, th1 = 9.0, 2.2, 0.9, 0.22
        v = [root_le + Vector((0, 0, th0 / 2)), root_le + Vector((0, -rc, th0 / 4)), tip_le + Vector((0, -tc_, th1 / 4)), tip_le + Vector((0, 0, th1 / 2)),
             root_le + Vector((0, 0, -th0 / 2)), root_le + Vector((0, -rc, -th0 / 4)), tip_le + Vector((0, -tc_, -th1 / 4)), tip_le + Vector((0, 0, -th1 / 2))]
        f = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 3, 7, 4), (1, 5, 6, 2), (3, 2, 6, 7), (0, 4, 5, 1)]
        P.append(_mesh(f"Wing {side}", [tuple(x) for x in v], f, mt["wing"]))
        for k in range(6):                                          # slats out, a gap ahead of the leading edge
            a0 = root_le.lerp(tip_le, 0.12 + k * 0.145)
            a1 = root_le.lerp(tip_le, 0.12 + (k + 1) * 0.145 - 0.01)
            sl = _mesh(f"Slat {side} {k}", [tuple(a0 + Vector((0, 0.55, 0.05))), tuple(a1 + Vector((0, 0.55, 0.05))), tuple(a1 + Vector((0, 0.1, 0.12))),
                                            tuple(a0 + Vector((0, 0.1, 0.12))), tuple(a0 + Vector((0, 0.55, -0.12))), tuple(a1 + Vector((0, 0.55, -0.12)))],
                       [(0, 1, 2, 3), (0, 4, 5, 1)], mt["wing"])
            P.append(sl)
        wl = cube(f"Winglet {side}", tuple(tip_le + Vector((0, -1.4, 1.6))), (0.2, 1.8, 3.2), mt["white"])
        wl.rotation_euler = (0.3, side * -0.25, 0)
        P.append(wl)
        P.append(_sphere(f"Nav light {side}", 0.12, tuple(tip_le + Vector((0, -0.2, 0.0))), mt["nav_red"] if side < 0 else emissive("Nav green", (0.05, 1.0, 0.2), 12.0)))
        P.append(_sphere(f"Landing light {side}", 0.22, (side * 3.4, 5.6, -0.95), mt["light"], scale=(1.0, 0.5, 0.8)))
    P.append(_sphere("Beacon top", 0.18, (0.0, -6.0, 1.2 + FUS_R + 0.05), mt["beacon"], scale=(1, 1, 0.6)))
    P.append(_sphere("Beacon belly", 0.18, (0.0, -6.0, -1.9), mt["beacon"], scale=(1, 1, 0.6)))
    fin = _mesh("Fin", [(0, -40.0, 4.0), (0, -48.0, 4.0), (0, -55.0, 13.0), (0, -51.0, 13.0)], [(0, 1, 2, 3)], mt["white"])
    sol = fin.modifiers.new("Thick", "SOLIDIFY")
    sol.thickness = 0.5
    P.append(fin)
    for side in (-1, 1):
        P.append(_mesh(f"Stabiliser {side}", [(side * 1.5, -44.0, 2.4), (side * 1.5, -50.0, 2.4), (side * 11.0, -55.0, 3.4), (side * 11.0, -52.5, 3.4)], [(0, 1, 2, 3)], mt["white"]))
    return {"parts": P}


def engine(mt, at=m.ENGINE, name="Left engine", detailed=True):
    """A big turbofan with its fan face at `at` (the plane's frame). Returns its root, the fan's root (turned by the renderer)."""
    root = bpy.data.objects.new(f"{name} root", None)
    bpy.context.collection.objects.link(root)
    root.location = at
    P = []
    L, R = m.INLET_L, NAC_R
    outer = [(L + 0.05, R - 0.15), (L - 0.15, R + 0.05), (L - 1.0, R + 0.12), (-1.5, R + 0.1), (-3.5, R - 0.15), (-4.4, R - 0.45)]
    P.append(_lathe(f"{name} nacelle", outer, mt["white"]))
    P.append(_lathe(f"{name} lip", [(L - 0.25, R - 0.02), (L + 0.02, R - 0.1), (L + 0.08, R - 0.3), (L - 0.05, R - 0.42), (L - 0.35, R - 0.36)], mt["lip"]))
    P.append(_lathe(f"{name} intake liner", [(L - 0.3, R - 0.36), (0.6, m.FAN_D / 2 + 0.06), (-0.4, m.FAN_D / 2 + 0.04), (-1.2, m.FAN_D / 2 + 0.02)], mt["case"]))
    P.append(_lathe(f"{name} core cowl", [(-3.6, 1.15), (-5.4, 0.95), (-6.4, 0.7)], mt["belly"]))
    P.append(_lathe(f"{name} plug", [(-6.2, 0.62), (-7.4, 0.25), (-7.7, 0.0)], mt["vane"]))
    pyl = _mesh(f"{name} pylon", [(-0.3, 1.0, R - 0.1), (0.3, 1.0, R - 0.1), (0.3, -5.5, R - 0.25), (-0.3, -5.5, R - 0.25),
                                    (-0.3, -1.0, R + 1.35), (0.3, -1.0, R + 1.35), (0.3, -6.5, R + 1.45), (-0.3, -6.5, R + 1.45)],
                [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], mt["white"])
    P.append(pyl)
    fan = bpy.data.objects.new(f"{name} fan", None)
    bpy.context.collection.objects.link(fan)
    fan.parent = root
    F = []
    spin = _lathe(f"{name} spinner", [(0.95, 0.0), (0.8, 0.22), (0.5, 0.42), (0.15, m.HUB_R - 0.02), (-0.25, m.HUB_R)], mt["spinner"], segs=48)
    F.append(spin)
    if detailed:                                                    # the white spiral painted on the spinner
        prof = [(0.95, 0.0), (0.8, 0.22), (0.5, 0.42), (0.15, m.HUB_R - 0.02), (-0.25, m.HUB_R)]

        def r_at(y):
            for (y0, r0), (y1, r1) in zip(prof[:-1], prof[1:]):
                if y1 <= y <= y0:
                    return r0 + (r1 - r0) * (y0 - y) / (y0 - y1)
            return prof[-1][1]
        pts = []
        for k in range(121):
            u = k / 120
            y = 0.9 - 0.9 * u
            r = r_at(y) + 0.008
            a = 2 * math.pi * 1.25 * u
            pts.append((r * math.cos(a), y, r * math.sin(a)))
        cu = bpy.data.curves.new(f"{name} spiral", "CURVE")
        cu.dimensions, cu.bevel_depth = "3D", 0.03
        spl = cu.splines.new("POLY")
        spl.points.add(len(pts) - 1)
        for p, q in zip(spl.points, pts):
            p.co = (*q, 1.0)
        sp = bpy.data.objects.new(f"{name} spiral", cu)
        bpy.context.collection.objects.link(sp)
        sp.data.materials.append(mt["spiral"])
        F.append(sp)
    for k in range(m.BLADES):                                       # 22 twisted wide-chord blades, swept at the tips
        F.append(_blade(f"{name} blade {k}", 2 * math.pi * k / m.BLADES, mt["blade"]))
    F.append(_lathe(f"{name} hub", [(0.1, m.HUB_R), (-0.4, m.HUB_R)], mt["vane"], segs=48))
    for ob in F:
        ob.parent = fan
    for k in range(36):                                             # outlet guide vanes behind the fan
        a = 2 * math.pi * k / 36
        r0, r1 = 1.0, m.FAN_D / 2 + 0.02
        v = cube(f"{name} OGV {k}", (0.5 * (r0 + r1) * math.cos(a), -0.9, 0.5 * (r0 + r1) * math.sin(a)), (0.03, 0.35, r1 - r0), mt["vane"])
        v.rotation_euler = (0, -(a - math.pi / 2), 0)
        P.append(v)
    for ob in P:
        ob.parent = root
    return {"root": root, "fan": fan, "parts": P, "fan_parts": F}


def _blade(name, a0, mat):
    """One fan blade: from the hub to the tip, its chord twisting from steep at the root to flat at the tip, its tip swept."""
    nr, nc = 10, 6
    r0, r1 = m.HUB_R - 0.02, m.FAN_D / 2 - 0.015
    verts, faces = [], []
    for i in range(nr + 1):
        u = i / nr
        r = r0 + (r1 - r0) * u
        chord = 0.42 + 0.22 * u
        twist = math.radians(58 - 36 * u)
        sweep = 0.12 * u * u
        th = 0.025 * (1 - 0.6 * u)
        for j in range(nc + 1):
            c = (j / nc - 0.5) * chord
            camber = 0.04 * (1 - (2 * j / nc - 1) ** 2) * chord
            for sgn in (1, -1):
                tang = c * math.cos(twist) + (camber + sgn * th / 2) * math.sin(twist)
                axial = -c * math.sin(twist) + (camber + sgn * th / 2) * math.cos(twist) - sweep
                ang = a0 + tang / r
                verts.append((r * math.cos(ang), axial, r * math.sin(ang)))
    row = (nc + 1) * 2
    for i in range(nr):
        for j in range(nc):
            for sgn in (0, 1):
                a = i * row + j * 2 + sgn
                b = a + 2
                faces.append((a, b, b + row, a + row))
    for i in range(nr):
        faces.append((i * row, i * row + 1, (i + 1) * row + 1, (i + 1) * row))
        e = nc * 2
        faces.append((i * row + e, (i + 1) * row + e, (i + 1) * row + e + 1, i * row + e + 1))
    top = nr * row
    for j in range(nc):
        faces.append((top + j * 2, top + j * 2 + 1, top + j * 2 + 3, top + j * 2 + 2))
    return _mesh(name, verts, faces, mat, smooth=True)


def goose(mt, name="Goose"):
    """A Canada goose about 0.8 m long, facing +y in its own frame. Returns its root and its wings' pivots."""
    root = bpy.data.objects.new(f"{name} root", None)
    bpy.context.collection.objects.link(root)
    P = [_sphere(f"{name} body", 0.13, (0, 0, 0), mt["goose_body"], scale=(1.0, 2.1, 0.95)),
         _sphere(f"{name} breast", 0.12, (0, 0.12, -0.03), mt["goose_breast"], scale=(0.95, 1.3, 0.85)),
         _sphere(f"{name} rump", 0.09, (0, -0.25, 0.0), mt["goose_white"], scale=(0.9, 1.0, 0.8)),
         _sphere(f"{name} tail", 0.07, (0, -0.33, 0.02), mt["goose_black"], scale=(1.2, 1.3, 0.35))]
    neck_pts = [(0, 0.24, 0.04), (0, 0.33, 0.07), (0, 0.42, 0.09), (0, 0.5, 0.1)]
    for k, (a, b) in enumerate(zip(neck_pts[:-1], neck_pts[1:])):
        d = Vector(b) - Vector(a)
        c = _cyl(f"{name} neck {k}", 0.032 - 0.003 * k, d.length + 0.02, tuple((Vector(a) + Vector(b)) / 2), mt["goose_black"], verts=12)
        c.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        P.append(c)
    P.append(_sphere(f"{name} head", 0.042, (0, 0.53, 0.1), mt["goose_black"], scale=(0.9, 1.35, 0.9)))
    for sx in (-1, 1):
        P.append(_sphere(f"{name} chinstrap {sx}", 0.02, (sx * 0.028, 0.525, 0.085), mt["goose_white"], scale=(0.4, 1.4, 0.9)))
        P.append(_sphere(f"{name} eye {sx}", 0.006, (sx * 0.03, 0.555, 0.108), mt["goose_black"]))
    bk = _sphere(f"{name} beak", 0.018, (0, 0.585, 0.095), mt["goose_black"], scale=(0.8, 1.6, 0.55))
    P.append(bk)
    for ob in P:
        ob.parent = root
    wings = []
    for sx in (-1, 1):
        piv = bpy.data.objects.new(f"{name} wing pivot {sx}", None)
        bpy.context.collection.objects.link(piv)
        piv.parent = root
        piv.location = (sx * 0.1, 0.06, 0.06)
        half = m.GOOSE_SPAN / 2 - 0.1
        inner = _mesh(f"{name} wing {sx}", [(0, 0.1, 0), (sx * half * 0.55, 0.08, 0), (sx * half * 0.55, -0.18, 0), (0, -0.16, 0)],
                      [(0, 1, 2, 3)], mt["goose_wing"])
        outer = _mesh(f"{name} primaries {sx}", [(sx * half * 0.55, 0.08, 0), (sx * half, -0.02, 0), (sx * half * 0.97, -0.14, 0), (sx * half * 0.55, -0.18, 0)],
                      [(0, 1, 2, 3)], mt["goose_primary"])
        for w in (inner, outer):
            s = w.modifiers.new("Thick", "SOLIDIFY")
            s.thickness = 0.012
            w.parent = piv
        wings.append({"pivot": piv, "side": sx})
    return {"root": root, "wings": wings, "parts": P}


def airfield(mt, seed=40):
    """The ground below, in the ground's own frame (the renderer moves it under the plane): fields, the runway it left behind, its
    taxiways and a terminal, roads, a few trees."""
    rng = random.Random(seed)
    root = bpy.data.objects.new("Ground root", None)
    bpy.context.collection.objects.link(root)
    P = [cube("Fields", (0, 0, -0.5), (12000.0, 12000.0, 1.0), mt["grass"]),
         cube("Runway", (0, -900.0, 0.02), (45.0, 3600.0, 0.04), mt["runway"])]
    for k in range(-50, 50):
        P.append(cube(f"Runway centre {k}", (0, -900.0 + k * 36.0, 0.05), (0.9, 22.0, 0.02), mt["paint"]))
    for sx in (-1, 1):
        P.append(cube(f"Runway edge {sx}", (sx * 21.5, -900.0, 0.05), (0.9, 3600.0, 0.02), mt["paint"]))
        for k in range(8):
            P.append(cube(f"Threshold {sx} {k}", (sx * (3.0 + 2.2 * k), -2650.0, 0.05), (1.4, 45.0, 0.02), mt["paint"]))
    P.append(cube("Taxiway", (180.0, -900.0, 0.02), (23.0, 3400.0, 0.04), mt["taxi"]))
    for k in range(6):
        P.append(cube(f"Taxi link {k}", (90.0, -2400.0 + k * 600.0, 0.02), (180.0, 23.0, 0.04), mt["taxi"]))
    P.append(cube("Apron", (420.0, -1200.0, 0.02), (300.0, 900.0, 0.04), mt["taxi"]))
    P.append(_rbox("Terminal", (640.0, -1200.0, 12.0), (90.0, 700.0, 24.0), mt["terminal"], 2.0))
    P.append(cube("Terminal glass", (594.0, -1200.0, 12.0), (2.0, 680.0, 14.0), mt["glass"]))
    for k in range(5):
        P.append(cube(f"Parked jet {k}", (520.0, -1500.0 + k * 140.0, 3.0), (50.0, 8.0, 6.0), mt["white"]))
    trees = material("Trees", (0.06, 0.14, 0.05), rough=0.9)
    for k in range(160):
        x, y = rng.uniform(-2500, 2500), rng.uniform(-3000, 3000)
        if abs(x) < 300 or 300 < x < 800:
            continue
        P.append(_sphere(f"Tree {k}", rng.uniform(6, 12), (x, y, 5.0), trees, scale=(1, 1, 0.8)))
    for k in range(3):
        P.append(cube(f"Road {k}", (rng.uniform(-1800, -600), 0.0, 0.03), (9.0, 12000.0, 0.04), mt["taxi"]))
    for ob in P:
        ob.parent = root
    return {"root": root, "parts": P}
