"""EP.39 parts for the rest of the film (Blender only), added after the frozen opening. Every one is hidden from the render unless
its shot shows it, so the opening's frames see exactly the scene they were made with.
- the balance: a giant beam scale on floodlit ground south of the river, the ball in a cradle at one end, three hundred cars (a
  real count: 6 x 5 x 10, stacked ten high) on a pan at the other, a needle at the pivot;
- the measuring line: a yellow line run down one cable with a tick at each end;
- arrows: the wind's shove (pale blue, outside) and the cables' tug on the tower (red, at the frame);
- the ghost: the tower's outline in see-through red, for the sway it would have without the ball;
- the office upstairs: desks, screens seen from behind, chairs, plants, ceiling panels, a pendant lamp, a full glass of juice,
  four crash-test dummies at work, and a window wall with the night outside;
- the floor marker: two yellow posts one metre (3.3 ft) apart with foot ticks between, and a red pointer on the ball.
No text anywhere."""
from __future__ import annotations

import math
import random

import bpy

from benchmarks.carrier_wire import detail as cw
from benchmarks.identity import dummy
from benchmarks.road_safety import render_jersey_barrier as base
from benchmarks.tuned_damper import damper_motion as m
from benchmarks.tuned_damper import damper_parts as dp
from benchmarks.tuned_damper import damper_timeline as tl

material, cube = base.material, base.cube
_mesh, _cyl, _sphere, _rbox, emissive = cw._mesh, cw._cyl, cw._sphere, cw._rbox, cw.emissive

PIVOT_Z = 26.0                     # the balance's pivot height (stage frame)
TIP_DEG = 9.0                      # how far the beam tips toward the heavier ball (it rests on a stop)
ARM = 18.0                         # each arm, pivot to hanger
BALL_DROP = 18.25                  # the ball's centre below its hanger point (5 m off the ground when level)
PAN_DROP = 23.0                    # the car pan's top below its hanger point (3 m off the ground when level)
CARS = (6, 5, 10)                  # across x, along y, layers: 300, stacked ten high
CAR = (1.85, 4.45, 1.45)           # a typical car: width, length, height (m)
OFFICE_Z = 369.0                   # the office floor (tower frame), two floors below the damper deck's level band
FT = 0.3048


def _hide(obs):
    for ob in obs:
        ob.hide_render = True
    return obs


def _strut(name, p0, p1, r, mat):
    from mathutils import Vector
    a, b = Vector(p0), Vector(p1)
    d = b - a
    ob = _cyl(name, r, d.length, tuple((a + b) / 2), mat, verts=12)
    ob.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    return ob


def _paint():
    """Car paint: each car's colour picked from six by its object's random number."""
    mt = bpy.data.materials.new("Car paint")
    mt.use_nodes = True
    nt = mt.node_tree
    b = nt.nodes.get("Principled BSDF")
    b.inputs["Metallic"].default_value = 0.5
    b.inputs["Roughness"].default_value = 0.25
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.interpolation = "CONSTANT"
    cols = [(0.75, 0.05, 0.04), (0.05, 0.18, 0.62), (0.85, 0.85, 0.86), (0.45, 0.47, 0.50), (0.95, 0.70, 0.05), (0.03, 0.03, 0.035)]
    cr.elements[0].position, cr.elements[0].color = 0.0, (*cols[0], 1)
    cr.elements[1].position, cr.elements[1].color = 1.0 / 6, (*cols[1], 1)
    for k in range(2, 6):
        el = cr.elements.new(k / 6)
        el.color = (*cols[k], 1)
    nt.links.new(oi.outputs["Random"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    return mt


def _car_mesh():
    """One car (body, cabin with dark windows, four wheels, lamps) joined into one mesh, shared by all 300."""
    w, ln, h = CAR
    paint = _paint()
    glass = material("Car window", (0.03, 0.04, 0.05), metal=0.3, rough=0.05)
    tyre = material("Car tyre", (0.02, 0.02, 0.02), rough=0.8)
    lamp = emissive("Car headlamp", (1.0, 0.95, 0.8), 1.5)
    tail = emissive("Car tail lamp", (0.9, 0.05, 0.03), 1.0)
    parts = [_rbox("Car body", (0, 0, 0.62), (w, ln, 0.62), paint, 0.12),
             _rbox("Car cabin", (0, -0.25, 1.17), (w * 0.86, ln * 0.5, 0.52), glass, 0.12),
             _rbox("Car roof", (0, -0.25, 1.42), (w * 0.84, ln * 0.44, 0.06), paint, 0.03)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(_cyl("Car wheel", 0.34, 0.24, (sx * (w / 2 - 0.1), sy * ln * 0.32, 0.34), tyre, rot=(0, math.pi / 2, 0), verts=16))
        parts.append(cube("Car headlamp", (sx * w * 0.32, ln / 2 + 0.005, 0.72), (0.34, 0.02, 0.12), lamp))
        parts.append(cube("Car tail lamp", (sx * w * 0.34, -ln / 2 - 0.005, 0.76), (0.3, 0.02, 0.1), tail))
    bpy.ops.object.select_all(action="DESELECT")
    for ob in parts:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    car = bpy.context.object
    car.name = "Car template"
    return car


def balance(mt):
    """The giant beam scale at tl.SC. Returns its parts and the moving pieces (the renderer tips the beam)."""
    sx, sy, sz = tl.SC
    steel = material("Balance steel", (0.18, 0.20, 0.22), metal=0.8, rough=0.35)
    yellow = material("Balance yellow", (0.95, 0.68, 0.06), metal=0.2, rough=0.4)
    pad = material("Stage concrete", (0.12, 0.12, 0.13), rough=0.75)
    stat = [cube("Stage pad", (sx + 5.0, sy, sz + 0.05), (130.0, 70.0, 0.1), pad)]
    for k in range(-6, 7):                                          # paving joints
        stat.append(cube(f"Stage joint {k}", (sx + 5.0 + k * 10.0, sy, sz + 0.105), (0.08, 70.0, 0.01), steel))
    for side in (-1, 1):                                            # the pivot's A-frame (legs spread across the beam)
        for lean in (-1, 1):
            stat.append(_strut(f"Pivot leg {side} {lean}", (sx + lean * 3.0, sy + side * 8.0, sz), (sx, sy + side * 1.2, sz + PIVOT_Z), 0.55, yellow))
        stat.append(_strut(f"Pivot brace {side}", (sx - 2.0, sy + side * 5.3, sz + 8.0), (sx + 2.0, sy + side * 5.3, sz + 8.0), 0.3, yellow))
    stat.append(_cyl("Pivot pin", 0.9, 9.0, (sx, sy, sz + PIVOT_Z), steel, rot=(math.pi / 2, 0, 0), verts=24))
    dial = []
    for k in range(-6, 7):                                          # a dial of ticks behind the needle (no numbers)
        a = k * 0.06
        t = cube(f"Dial tick {k}", (sx + 6.5 * math.sin(a), sy + 1.6, sz + PIVOT_Z + 6.5 * math.cos(a)), (0.12, 0.1, 0.9 if k == 0 else 0.5), yellow)
        t.rotation_euler = (0, a, 0)
        dial.append(t)
    stat += dial
    beam_root = bpy.data.objects.new("Beam root", None)
    bpy.context.collection.objects.link(beam_root)
    beam_root.location = (sx, sy, sz + PIVOT_Z)
    beam = [cube("Beam top chord", (0, 0, 1.2), (2 * ARM + 4.0, 1.2, 0.5), steel), cube("Beam bottom chord", (0, 0, -1.2), (2 * ARM + 4.0, 1.2, 0.5), steel)]
    for k in range(-9, 10):                                         # the truss's diagonals
        d = cube(f"Beam web {k}", (k * 2.0, 0, 0), (0.25, 0.9, 2.9), steel)
        d.rotation_euler = (0, 0.6 if k % 2 else -0.6, 0)
        beam.append(d)
    beam.append(cube("Needle", (0, -0.9, 3.6), (0.18, 0.1, 6.5), material("Needle red", (0.85, 0.06, 0.04), rough=0.4)))
    for ob in beam:
        ob.parent = beam_root
    # the ball's end: a hanger and a cradle (the ball itself is a copy of the tower's ball, the same size and gold)
    ball_hang = bpy.data.objects.new("Ball hanger", None)
    bpy.context.collection.objects.link(ball_hang)
    bh = [_cyl("Ball hanger rod", 0.3, BALL_DROP - m.BALL_R + 1.0, (0, 0, -(BALL_DROP - m.BALL_R) / 2), steel, verts=12),
          _sphere("Ball copy", m.BALL_R, (0, 0, -BALL_DROP), mt["ball"]),
          _cyl("Ball cradle", m.BALL_R * 0.8, 0.5, (0, 0, -BALL_DROP - m.BALL_R * 0.75), steel, verts=40)]
    for k in range(-9, 10):
        zz = k * m.BALL_R / 10
        rr = math.sqrt(max(0.0, m.BALL_R ** 2 - zz ** 2)) + 0.005
        if rr < 0.3:
            continue
        bpy.ops.mesh.primitive_torus_add(major_radius=rr, minor_radius=0.015, major_segments=64, minor_segments=6, location=(0, 0, -BALL_DROP + zz))
        t = bpy.context.object
        t.name = f"Ball copy seam {k}"
        t.data.materials.append(mt["plate_line"])
        bh.append(t)
    for a in range(4):
        ang = a * math.pi / 2 + math.pi / 4
        r = cube(f"Cradle strap {a}", (m.BALL_R * 0.72 * math.cos(ang), m.BALL_R * 0.72 * math.sin(ang), -BALL_DROP - m.BALL_R * 0.4), (0.25, 0.25, 1.4), steel)
        bh.append(r)
    for ob in bh:
        ob.parent = ball_hang
    # the cars' end: a spreader, four rods, the pan and the heap
    pan_hang = bpy.data.objects.new("Pan hanger", None)
    bpy.context.collection.objects.link(pan_hang)
    pw = CARS[0] * (CAR[0] + 0.08) + 1.2
    pl = CARS[1] * (CAR[1] + 0.1) + 1.2
    ph = [_cyl("Pan hanger rod", 0.35, 4.0, (0, 0, -2.0), steel, verts=12),
          cube("Pan spreader x", (0, 0, -4.0), (pw, 0.8, 0.8), steel), cube("Pan spreader y", (0, 0, -4.0), (0.8, pl, 0.8), steel),
          cube("Pan", (0, 0, -PAN_DROP - 0.3), (pw, pl, 0.6), steel), cube("Pan rim", (0, 0, -PAN_DROP + 0.1), (pw + 0.4, pl + 0.4, 0.2), yellow)]
    for ax in (-1, 1):
        for ay in (-1, 1):
            ph.append(_cyl(f"Pan rod {ax} {ay}", 0.18, PAN_DROP - 4.0, (ax * (pw / 2 - 0.3), ay * (pl / 2 - 0.3), -(PAN_DROP + 4.0) / 2), steel, verts=10))
    for ob in ph:
        ob.parent = pan_hang
    template = _car_mesh()
    rng = random.Random(3939)
    cars = []
    for layer in range(CARS[2]):
        for i in range(CARS[0]):
            for j in range(CARS[1]):
                ob = bpy.data.objects.new(f"Car {layer} {i} {j}", template.data)
                bpy.context.collection.objects.link(ob)
                ob.parent = pan_hang
                x = (i - (CARS[0] - 1) / 2) * (CAR[0] + 0.08) + rng.uniform(-0.06, 0.06)
                y = (j - (CARS[1] - 1) / 2) * (CAR[1] + 0.1) + rng.uniform(-0.1, 0.1)
                ob.location = (x, y, -PAN_DROP + layer * CAR[2] + rng.uniform(0.0, 0.04))
                ob.rotation_euler = (rng.uniform(-0.02, 0.02), rng.uniform(-0.02, 0.02), (math.pi if rng.random() < 0.5 else 0.0) + rng.uniform(-0.05, 0.05))
                cars.append(ob)
    bpy.data.objects.remove(template, do_unlink=True)
    lights = []
    for k, (lx, ly, lz, e) in enumerate(((-45.0, -50.0, 35.0, 8.0e4), (40.0, -50.0, 40.0, 6.0e4), (0.0, 45.0, 50.0, 6.0e4))):
        bpy.ops.object.light_add(type="AREA", location=(sx + lx, sy + ly, sz + lz))
        L = bpy.context.object
        L.name = f"Stage flood {k}"
        L.data.size, L.data.energy, L.data.color = 18.0, e, (1.0, 0.92, 0.80) if k < 2 else (0.6, 0.72, 1.0)
        L.rotation_euler = ((bpy.data.objects["Beam root"].location - L.location).to_track_quat("-Z", "Y")).to_euler()
        lights.append(L)
    every = stat + beam + bh + ph + cars + lights
    _hide(every)
    return {"beam_root": beam_root, "ball_hang": ball_hang, "pan_hang": pan_hang, "cars": cars, "all": every, "lights": lights}


def measure(mt):
    """A yellow measuring line down one cable, with a tick at each end (the renderer runs it down as the shot goes)."""
    y_mat = emissive("Measure yellow", (1.0, 0.80, 0.05), 6.0)
    line = _cyl("Measure line", 0.08, 1.0, (0, 0, 0), y_mat, verts=12)
    ticks = [_cyl(f"Measure tick {k}", 0.35, 0.06, (0, 0, 0), y_mat, verts=20) for k in range(2)]
    return {"line": line, "ticks": ticks, "all": _hide([line] + ticks)}


def arrow(name, colour, r=0.5, strength=8.0):
    """An arrow along +x of unit length (shaft 1, head added): the renderer places and scales it."""
    glow = emissive(f"{name} glow", colour, strength)
    root = bpy.data.objects.new(f"{name} root", None)
    bpy.context.collection.objects.link(root)
    shaft = _cyl(f"{name} shaft", r, 1.0, (0.5, 0, 0), glow, rot=(0, math.pi / 2, 0), verts=20)
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=r * 2.6, depth=r * 5.0, location=(1.0 + r * 2.5, 0, 0), rotation=(0, math.pi / 2, 0))
    head = bpy.context.object
    head.name = f"{name} head"
    head.data.materials.append(glow)
    shaft.parent = root
    head.parent = root
    return {"root": root, "shaft": shaft, "head": head, "r": r, "all": _hide([shaft, head])}


def ghost(tower_parts):
    """The tower without its ball: its outline as a glowing red wireframe, on its own root."""
    mt = emissive("Ghost red", (1.0, 0.10, 0.06), 6.0)
    root = bpy.data.objects.new("Ghost root", None)
    bpy.context.collection.objects.link(root)
    obs = []
    for ob in tower_parts:
        if ob.type != "MESH" or "fin" in ob.name.lower() or "band" in ob.name.lower() or "beacon" in ob.name.lower():
            continue
        g = bpy.data.objects.new(f"Ghost {ob.name}", ob.data.copy())
        bpy.context.collection.objects.link(g)
        g.matrix_world = ob.matrix_world.copy()
        g.parent = root
        g.matrix_parent_inverse = root.matrix_world.inverted()
        g.data.materials.clear()
        g.data.materials.append(mt)
        w = g.modifiers.new("Outline", "WIREFRAME")
        w.thickness, w.use_relative_offset = 0.9, False
        obs.append(g)
    return {"root": root, "all": _hide(obs)}


def office(mt):
    """An office floor near the top (tower frame): desks in a row facing the camera, screens seen from behind, four dummies at work,
    a full glass of juice and a pendant lamp on the front desk, plants, ceiling panels, the night through a window wall."""
    z = OFFICE_Z
    carpet = material("Office carpet", (0.22, 0.24, 0.27), rough=0.9)
    wall = material("Office wall", (0.55, 0.54, 0.52), rough=0.7)
    desk = material("Desk top", (0.55, 0.52, 0.48), rough=0.4)
    leg = material("Desk leg", (0.25, 0.26, 0.28), metal=0.7, rough=0.35)
    screen_back = material("Screen back", (0.08, 0.08, 0.09), metal=0.3, rough=0.4)
    chair = material("Chair", (0.10, 0.11, 0.13), rough=0.6)
    leaf = material("Leaf", (0.10, 0.38, 0.12), rough=0.6)
    pot = material("Pot", (0.75, 0.40, 0.25), rough=0.6)
    panel = emissive("Ceiling panel", (1.0, 0.95, 0.86), 3.0)
    night = _night()
    water = bpy.data.materials.new("Juice")
    water.use_nodes = True
    wb = water.node_tree.nodes.get("Principled BSDF")
    wb.inputs["Base Color"].default_value = (1.0, 0.45, 0.04, 1)
    wb.inputs["Transmission Weight"].default_value = 0.25
    wb.inputs["Roughness"].default_value = 0.08
    wb.inputs["IOR"].default_value = 1.34
    wb.inputs["Subsurface Weight"].default_value = 0.4
    wb.inputs["Subsurface Radius"].default_value = (0.02, 0.01, 0.005)
    gl = bpy.data.materials.new("Glass tumbler")
    gl.use_nodes = True
    gb = gl.node_tree.nodes.get("Principled BSDF")
    gb.inputs["Transmission Weight"].default_value = 1.0
    gb.inputs["Roughness"].default_value = 0.0
    gb.inputs["IOR"].default_value = 1.45
    P = [cube("Office floor", (0, -14.0, z - 0.1), (26.0, 22.0, 0.2), carpet),
         cube("Office ceiling", (0, -14.0, z + 3.3), (26.0, 22.0, 0.2), wall),
         cube("Office back wall", (0, -3.0, z + 1.6), (26.0, 0.2, 3.4), wall),
         cube("Office side wall L", (-13.0, -14.0, z + 1.6), (0.2, 22.0, 3.4), wall),
         cube("Office side wall R", (13.0, -14.0, z + 1.6), (0.2, 22.0, 3.4), wall),
         cube("Office night", (0, -24.6, z + 1.6), (26.0, 0.1, 3.4), night)]
    for k in range(-6, 7):                                          # the window wall's mullions and the sill
        P.append(cube(f"Office mullion {k}", (k * 2.0, -24.3, z + 1.6), (0.12, 0.18, 3.4), leg))
    P.append(cube("Office sill", (0, -24.2, z + 0.45), (26.0, 0.4, 0.9), wall))
    for i in range(-2, 3):
        for j in range(3):
            P.append(cube(f"Ceiling panel {i} {j}", (i * 4.8, -7.0 - j * 5.5, z + 3.19), (1.2, 2.4, 0.02), panel))
    workers = []
    rows = [(-16.5, (-4.2, -1.4, 1.4, 4.2)), (-10.8, (0.0,))]        # desk rows (y of the desk), seats along x
    for yd, xs in rows:
        P.append(cube(f"Desk {yd}", (0, yd, z + 0.74), (11.5 if len(xs) > 1 else 3.2, 1.6, 0.05), desk))
        for sx in (-1, 1):
            for sy in (-1, 1):
                P.append(cube(f"Desk leg {yd} {sx} {sy}", (sx * (5.6 if len(xs) > 1 else 1.5), yd + sy * 0.7, z + 0.36), (0.06, 0.06, 0.72), leg))
        for x in (xs if len(xs) > 1 else ()):                        # the front desk has no screen (the camera looks past it)
            P.append(cube(f"Screen {yd} {x}", (x, yd - 0.35 if len(xs) > 1 else yd + 0.35, z + 0.98), (0.9, 0.04, 0.42), screen_back))
            P.append(cube(f"Screen stand {yd} {x}", (x, yd - 0.4 if len(xs) > 1 else yd + 0.4, z + 0.8), (0.08, 0.08, 0.12), leg))
    for x in (-4.2, -1.4, 1.4, 4.2):                               # the far row's chairs and workers, facing the camera (+y)
        P.append(_rbox(f"Chair seat {x}", (x, -17.75, z + 0.48), (0.55, 0.55, 0.1), chair, 0.03))
        P.append(_rbox(f"Chair back {x}", (x, -18.05, z + 0.85), (0.5, 0.08, 0.65), chair, 0.03))
        P.append(_cyl(f"Chair post {x}", 0.04, 0.45, (x, -17.75, z + 0.22), leg))
        d = dummy.build(f"Worker {x}")
        d["root"].location = (x, -17.65, z + 0.55)
        d["root"].rotation_euler = (0, 0, 0)
        workers.append(d)
    for k, (x, y) in enumerate(((-10.5, -20.5), (10.5, -20.5), (-10.5, -6.0))):
        P.append(_cyl(f"Plant pot {k}", 0.3, 0.6, (x, y, z + 0.3), pot))
        for q in range(5):
            P.append(_sphere(f"Plant leaf {k} {q}", 0.32, (x + 0.2 * math.cos(q * 1.3), y + 0.2 * math.sin(q * 1.3), z + 0.85 + 0.18 * q), leaf, scale=(1, 1, 0.8)))
    # the front desk: a full glass of water, a mug, a keyboard; a pendant lamp above it
    fx, fy = 0.0, -10.8
    tumbler = _cyl("Tumbler", 0.045, 0.15, (0.34, -10.57, z + 0.845), gl, verts=32)
    water_ob = _cyl("Water", 0.041, 0.125, (0.34, -10.57, z + 0.8325), water, verts=32)
    mug = _cyl("Mug", 0.05, 0.1, (fx - 0.7, fy - 0.3, z + 0.815), material("Mug", (0.9, 0.9, 0.88), rough=0.3), verts=24)
    kb = cube("Keyboard", (fx, fy - 0.45, z + 0.775), (0.45, 0.15, 0.02), leg)
    lamp_root = bpy.data.objects.new("Pendant root", None)
    bpy.context.collection.objects.link(lamp_root)
    lamp_root.location = (fx + 0.2, fy, z + 3.2)
    shade = material("Pendant shade", (0.05, 0.05, 0.05), metal=0.6, rough=0.3)
    lamp = [_cyl("Pendant cord", 0.006, 1.5, (0, 0, -0.75), leg, verts=8),
            _cyl("Pendant shade", 0.22, 0.2, (0, 0, -1.6), shade, verts=32),
            _sphere("Pendant bulb", 0.07, (0, 0, -1.68), emissive("Pendant bulb", (1.0, 0.85, 0.6), 30.0))]
    for ob in lamp:
        ob.parent = lamp_root
    P += [tumbler, water_ob, mug, kb]
    obs = P + lamp + [p for d in workers for p in d["parts"]]
    for d in workers:
        dummy.pose(d, seated=True)
    bpy.ops.object.light_add(type="AREA", location=(0.0, -12.0, z + 3.0))
    fill = bpy.context.object
    fill.name = "Office fill"
    fill.data.size, fill.data.energy, fill.data.color = 10.0, 350.0, (1.0, 0.95, 0.88)
    fill.rotation_euler = (0, 0, 0)
    obs.append(fill)
    return {"parts": P, "workers": workers, "lamp_root": lamp_root, "all": _hide(obs), "water": water_ob}


def _night():
    """What the office window shows: the dark storm sky, lighter toward the city's glow at the bottom, streaked with rain."""
    mt = bpy.data.materials.new("Office night")
    mt.use_nodes = True
    nt = mt.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.10, 0.08, 0.06, 1)
    ramp.color_ramp.elements[1].color = (0.012, 0.018, 0.03, 1)
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.15, 0.7
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    streak = nt.nodes.new("ShaderNodeTexWave")                       # rain streaks running down the glass
    streak.wave_type = "BANDS"
    streak.bands_direction = "X"
    streak.inputs["Scale"].default_value = 60.0
    streak.inputs["Distortion"].default_value = 8.0
    streak.inputs["Detail"].default_value = 2.0
    nt.links.new(tc.outputs["Generated"], streak.inputs["Vector"])
    k = nt.nodes.new("ShaderNodeMapRange")
    k.inputs["From Min"].default_value, k.inputs["From Max"].default_value = 0.85, 1.0
    k.inputs["To Min"].default_value, k.inputs["To Max"].default_value = 0.0, 0.25
    nt.links.new(streak.outputs["Fac"], k.inputs["Value"])
    add = nt.nodes.new("ShaderNodeMix")
    add.data_type = "RGBA"
    add.blend_type = "ADD"
    nt.links.new(k.outputs["Result"], add.inputs["Factor"])
    nt.links.new(ramp.outputs["Color"], add.inputs["A"])
    add.inputs["B"].default_value = (0.45, 0.55, 0.7, 1)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.6
    nt.links.new(add.outputs["Result"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mt


def marker(mt):
    """On the damper floor in front of the ball: two yellow posts one metre apart (the rest line and the swing's reach) with a
    yellow strip and a tick every foot between them; a red pointer on the ball's equator shows where its centre is."""
    y_mat = emissive("Marker yellow", (1.0, 0.80, 0.05), 4.0)
    red = emissive("Pointer red", (1.0, 0.08, 0.05), 6.0)
    zf = dp.DECK_Z + 0.01
    yy = 5.4                                                         # behind the ball as the opening sees it, past the dampers' feet
    obs = [cube("Marker strip", (m.BALL_SWING / 2, yy, zf), (m.BALL_SWING, 0.12, 0.02), y_mat)]
    for x in (0.0, m.BALL_SWING):
        obs.append(_cyl(f"Marker post {x}", 0.035, dp.BALL_Z - zf, (x, yy, (zf + dp.BALL_Z) / 2), y_mat, verts=12))
    k = 1
    while k * FT < m.BALL_SWING:
        obs.append(cube(f"Marker foot tick {k}", (k * FT, yy, zf + 0.01), (0.04, 0.4, 0.02), y_mat))
        k += 1
    pointer = _cyl("Ball pointer", 0.03, yy - m.BALL_R, (0, 0, 0), red, rot=(math.pi / 2, 0, 0), verts=10)
    tip = _sphere("Ball pointer tip", 0.07, (0, 0, 0), red)
    return {"static": obs, "pointer": pointer, "tip": tip, "y": yy, "all": _hide(obs + [pointer, tip])}
