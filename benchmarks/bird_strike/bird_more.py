"""EP.40 parts for the rest of the film (Blender only), added after the frozen opening. Every one is hidden from the render unless
its shot shows it, so the opening's frames see exactly the scene they were made with.
- shock fronts at the blade tips (faster than sound): thin pale-cyan cones riding with the fan;
- the hit: the seven blades that cut through the goose bent at their tips (swapped in after the hit), a burst of feathers and the
  goose's pieces flung off with the blades (no gore: brown and grey);
- the fan case's Kevlar belt (woven yellow), and a blade tip's piece that flies off and is caught;
- the test cell: a concrete hall with sound-proofed walls and strip lights, the engine on a steel stand, the air cannon (a long
  barrel, its pressure tank, a support) aimed at the intake, a puff of air at the muzzle, the bird it fires, a flock of small
  birds, smoke from the wrecked engine (no fire), four thrust bars on a stand-side panel;
- Bumper in the window seat over the wing, waving.
No text anywhere."""
from __future__ import annotations

import math
import random

import bpy
from mathutils import Vector

from benchmarks.bird_strike import bird_motion as m
from benchmarks.bird_strike import bird_parts as bp
from benchmarks.bird_strike import bird_timeline as tl
from benchmarks.carrier_wire import detail as cw
from benchmarks.identity import dummy
from benchmarks.road_safety import render_jersey_barrier as base

material, cube = base.material, base.cube
_mesh, _cyl, _sphere, _rbox, emissive = cw._mesh, cw._cyl, cw._sphere, cw._rbox, cw.emissive
E = Vector(m.ENGINE)
CELL_FLOOR = -4.0                     # the test cell's floor below the engine's axis
FEATHERS = 140
CHUNKS = m.HIT_BLADES


def _hide(obs):
    for ob in obs:
        ob.hide_render = True
    return obs


def _translucent(name, colour, alpha, emit=0.0):
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    b = mt.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*colour, 1)
    b.inputs["Alpha"].default_value = alpha
    b.inputs["Roughness"].default_value = 0.8
    if emit:
        b.inputs["Emission Color"].default_value = (*colour, 1)
        b.inputs["Emission Strength"].default_value = emit
    return mt


def shocks(fan):
    """Thin cones at the tips, pointing forward, riding with the fan: the shock fronts of supersonic tips."""
    mt = _translucent("Shock front", (0.6, 0.9, 1.0), 0.12, emit=1.5)
    out = []
    r = m.FAN_D / 2 - 0.05
    for k in range(m.BLADES):
        a = 2 * math.pi * k / m.BLADES + 0.06
        bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.07, radius2=0.005, depth=0.45, location=(r * math.cos(a), 0.3, r * math.sin(a)), rotation=(-math.pi / 2, 0, 0))
        ob = bpy.context.object
        ob.name = f"Shock {k}"
        ob.data.materials.append(mt)
        ob.parent = fan
        out.append(ob)
    return _hide(out)


def bent_blades(fan, mt):
    """The seven blades that cut the goose, their tips curled forward and torn (the renderer swaps them in after the hit)."""
    out = []
    for k in range(m.HIT_BLADES):
        ob = bp._blade(f"Bent blade {k}", 2 * math.pi * k / m.BLADES, mt["blade"])
        for v in ob.data.vertices:
            r = math.hypot(v.co.x, v.co.z)
            u = max(0.0, (r - 0.95) / (m.FAN_D / 2 - 0.95))
            v.co.y += 0.22 * u * u * (1.0 + 0.3 * math.sin(k * 1.7))
            if r > m.FAN_D / 2 - 0.12 and k % 3 == 0:                 # a torn corner on some
                v.co.x *= 0.96
                v.co.z *= 0.96
        ob.parent = fan
        out.append(ob)
    return _hide(out)


def feathers(mt, seed=4041):
    """Feathers and the goose's pieces, flung off at the hit. Each has a direction and a speed (the renderer moves them)."""
    rng = random.Random(seed)
    cols = [mt["goose_body"], mt["goose_breast"], mt["goose_white"], mt["goose_wing"], mt["goose_primary"]]
    fs = []
    for k in range(FEATHERS):
        ln = rng.uniform(0.05, 0.16)
        ob = _mesh(f"Feather {k}", [(0, -ln / 2, 0), (ln * 0.18, 0, 0), (0, ln / 2, 0), (-ln * 0.18, 0, 0)], [(0, 1, 2, 3)], rng.choice(cols))
        d = Vector((rng.uniform(-1, 1), rng.uniform(-0.6, 1.0), rng.uniform(-1, 1))).normalized()
        ob["dir"] = tuple(d)
        ob["speed"] = rng.uniform(15.0, 70.0)
        ob["spin"] = (rng.uniform(-40, 40), rng.uniform(-40, 40), rng.uniform(-40, 40))
        fs.append(ob)
    ch = []
    for k in range(CHUNKS):
        ob = _sphere(f"Goose piece {k}", rng.uniform(0.05, 0.09), (0, 0, 0), mt["goose_body"] if k % 2 else mt["goose_wing"], scale=(1.4, 0.8, 0.9))
        ch.append(ob)
    return {"feathers": _hide(fs), "chunks": _hide(ch)}


def belt(engine_root):
    """The Kevlar belt round the fan case: a woven yellow band between the case's liner and the cowl."""
    mt = material("Kevlar", (0.95, 0.75, 0.12), rough=0.6)
    nt = mt.node_tree
    b = nt.nodes.get("Principled BSDF")
    ck = nt.nodes.new("ShaderNodeTexChecker")
    ck.inputs["Scale"].default_value = 60.0
    ck.inputs["Color1"].default_value = (0.95, 0.75, 0.12, 1)
    ck.inputs["Color2"].default_value = (0.75, 0.55, 0.06, 1)
    nt.links.new(ck.outputs["Color"], b.inputs["Base Color"])
    r0, r1 = m.BELT_R
    shell = bp._lathe("Kevlar belt", [(0.55, r0), (0.55, r1), (-0.45, r1), (-0.45, r0), (0.55, r0)], mt, segs=96)
    shell.parent = engine_root
    return {"belt": shell, "all": _hide([shell])}


def fragment(engine_root, mt):
    ob = _mesh("Tip piece", [(-0.09, -0.12, 0.0), (0.09, -0.08, 0.0), (0.08, 0.12, 0.0), (-0.1, 0.1, 0.0)], [(0, 1, 2, 3)], mt["blade"])
    s = ob.modifiers.new("Thick", "SOLIDIFY")
    s.thickness = 0.02
    ob.parent = engine_root
    return {"piece": ob, "all": _hide([ob])}


def cell(mt):
    """The test cell around the left engine (the plane's own parts are hidden in its shots)."""
    conc = material("Cell concrete", (0.32, 0.32, 0.33), rough=0.85)
    wall = material("Cell acoustic wall", (0.16, 0.17, 0.19), rough=0.95)
    steel = material("Cell steel", (0.25, 0.27, 0.3), metal=0.8, rough=0.35)
    yellow = material("Cell yellow", (0.95, 0.7, 0.05), rough=0.5)
    strip = emissive("Cell strip light", (1.0, 0.97, 0.92), 18.0)
    fz = E.z + CELL_FLOOR
    P = [cube("Cell floor", (E.x, E.y + 6.0, fz - 0.1), (30.0, 50.0, 0.2), conc),
         cube("Cell ceiling", (E.x, E.y + 6.0, fz + 14.0), (30.0, 50.0, 0.3), wall),
         cube("Cell wall L", (E.x - 15.0, E.y + 6.0, fz + 7.0), (0.3, 50.0, 14.0), wall),
         cube("Cell wall R", (E.x + 15.0, E.y + 6.0, fz + 7.0), (0.3, 50.0, 14.0), wall),
         cube("Cell wall back", (E.x, E.y - 19.0, fz + 7.0), (30.0, 0.3, 14.0), wall),
         cube("Cell wall front", (E.x, E.y + 31.0, fz + 7.0), (30.0, 0.3, 14.0), wall)]
    for k in range(-6, 7):                                          # acoustic wedges' rows on the side walls, safety lines on the floor
        for sx in (-1, 1):
            P.append(cube(f"Wall rib {sx} {k}", (E.x + sx * 14.7, E.y + 6.0 + k * 3.8, fz + 7.0), (0.4, 0.5, 13.5), wall))
    for sx in (-1, 1):
        P.append(cube(f"Floor line {sx}", (E.x + sx * 4.5, E.y + 4.0, fz + 0.01), (0.2, 26.0, 0.02), yellow))
    for k in range(5):
        P.append(cube(f"Strip light {k}", (E.x, E.y - 10.0 + k * 9.0, fz + 13.8), (14.0, 0.4, 0.1), strip))
    # the stand: a steel frame from the floor up round the nacelle to the pylon's top
    top = E.z + bp.NAC_R + 1.6
    for sy in (-1, 1):
        for sx in (-1, 1):
            P.append(_cyl(f"Stand leg {sx} {sy}", 0.18, top - fz, (E.x + sx * 2.6, E.y - 2.0 + sy * 2.2, (fz + top) / 2), steel, verts=12))
        P.append(cube(f"Stand beam {sy}", (E.x, E.y - 2.0 + sy * 2.2, top), (5.6, 0.4, 0.5), steel))
    P.append(cube("Stand cross", (E.x, E.y - 2.0, top + 0.3), (0.6, 5.0, 0.5), steel))
    # the air cannon: barrel, breech, pressure tank, supports
    my = E.y + m.CANNON_L
    gz = E.z + m.GOOSE_HIT[2]                                      # the barrel's axis runs through the hit point
    barrel = _cyl("Cannon barrel", 0.22, 9.0, (E.x + m.GOOSE_HIT[0], my + 4.5, gz), steel, rot=(math.pi / 2, 0, 0), verts=32)
    muzzle = _cyl("Cannon muzzle ring", 0.3, 0.3, (E.x + m.GOOSE_HIT[0], my + 0.15, gz), yellow, rot=(math.pi / 2, 0, 0), verts=32)
    tank = _cyl("Cannon tank", 0.9, 3.2, (E.x + m.GOOSE_HIT[0], my + 10.6, gz), material("Tank blue", (0.1, 0.25, 0.6), metal=0.4, rough=0.4), rot=(math.pi / 2, 0, 0), verts=32)
    P += [barrel, muzzle, tank]
    for k, y in enumerate((my + 1.5, my + 6.0, my + 10.6)):
        P.append(cube(f"Cannon support {k}", (E.x + m.GOOSE_HIT[0], y, (fz + gz) / 2), (0.5, 0.5, gz - fz), steel))
    puff = _sphere("Muzzle puff", 1.0, (E.x + m.GOOSE_HIT[0], my - 0.2, gz), _translucent("Puff", (0.9, 0.9, 0.92), 0.25))
    smoke = [_sphere(f"Smoke {k}", 1.0, (0, 0, 0), _translucent(f"Smoke {k}", (0.35, 0.35, 0.37), 0.22)) for k in range(7)]
    bars_root = Vector((E.x + 3.4, E.y + 0.5, fz))
    panel = [cube("Thrust panel", tuple(bars_root + Vector((0, 0, 1.6))), (1.6, 0.2, 3.2), steel)]
    bars = []
    for k in range(4):
        mt_k = emissive(f"Thrust bar {k}", (0.1, 1.0, 0.3), 6.0)
        ob = cube(f"Thrust bar {k}", tuple(bars_root + Vector((0, 0.12, 0.45 + 0.7 * k))), (1.2, 0.05, 0.55), mt_k)
        bars.append(ob)
    lights = []
    for k, (x, y) in enumerate(((-8.0, 12.0), (8.0, 0.0), (0.0, -6.0))):
        bpy.ops.object.light_add(type="AREA", location=(E.x + x, E.y + y, fz + 12.5))
        L = bpy.context.object
        L.name = f"Cell light {k}"
        L.data.size, L.data.energy = 6.0, 2500.0
        L.rotation_euler = (0, 0, 0)
        lights.append(L)
    every = P + [puff] + smoke + panel + bars + lights
    return {"all": _hide(every), "puff": puff, "smoke": smoke, "bars": bars, "muzzle_y": my, "gun_z": gz}


def cannon_birds(mt):
    """The cannon's bird (a goose, wings folded) and a flock of small birds for the flock test."""
    big = bp.goose(mt, "Cannon goose")
    for w in big["wings"]:
        w["pivot"].rotation_euler = (0.0, -w["side"] * 1.25, 0.0)
    small = []
    for k in range(8):
        g = bp.goose(mt, f"Small bird {k}")
        g["root"].scale = (0.32, 0.32, 0.32)
        small.append(g)
    obs = [ob for g in [big] + small for ob in g["parts"]] + [ob for g in [big] + small for w in g["wings"] for ob in w["pivot"].children]
    return {"big": big, "small": small, "all": _hide(obs)}


def window_seat(plane_parts, mt):
    """Bumper in the window seat over the wing: that window made clear, the cabin dim behind him, a reading light."""
    win = min((ob for ob in plane_parts if ob.name.startswith("Cabin window -1 ")), key=lambda ob: abs(ob.location.y - tl.WINDOW_Y))
    clear = cw.canopy_glass("Cabin window clear")
    fus = next(ob for ob in plane_parts if ob.name == "Fuselage")
    cutter = cube("Window cutter", (win.location.x, win.location.y, win.location.z), (0.6, 0.3, 0.42), clear)
    cutter.hide_render = True
    cutter.display_type = "WIRE"
    boo = fus.modifiers.new("Window hole", "BOOLEAN")
    boo.operation, boo.object, boo.solver = "DIFFERENCE", cutter, "EXACT"
    boo.show_render = False                                          # on only in the window-seat shot
    bum = dummy.build("Bumper")
    bum["root"].location = (-2.3, win.location.y, 0.95)
    bum["root"].rotation_euler = (0.0, 0.0, math.pi / 2)
    seat = material("Seat blue", (0.08, 0.12, 0.3), rough=0.7)
    S = [_rbox("Window seat back", (-1.95, win.location.y, 1.35), (0.15, 0.55, 0.9), seat, 0.05),
         _rbox("Window seat", (-2.2, win.location.y, 0.75), (0.55, 0.55, 0.15), seat, 0.05),
         cube("Cabin wall", (-1.2, win.location.y, 1.4), (0.1, 6.0, 2.6), material("Cabin wall", (0.75, 0.74, 0.7), rough=0.6))]
    bpy.ops.object.light_add(type="POINT", location=(-2.0, win.location.y + 0.3, 2.3))
    L = bpy.context.object
    L.name = "Reading light"
    L.data.energy, L.data.color = 60.0, (1.0, 0.9, 0.75)
    every = bum["parts"] + S + [L]
    return {"window": win, "clear": clear, "bumper": bum, "hole": boo, "all": _hide(every)}
