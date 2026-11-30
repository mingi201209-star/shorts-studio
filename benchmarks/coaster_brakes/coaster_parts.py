"""EP.38 scene parts (Blender only), detailed from the start:
- the park: grass, a paved queue path, flower beds, trees, lamp posts along the track (their bulbs go out with the power), the
  station canopy at the end of the brake run, a Ferris wheel and a second ride's lift hill in the distance;
- the track (from coaster_motion's path): two tubular running rails, a box spine, cross ties every metre, support columns on
  footings; on the brake run, magnet units every 2.4 m (two rows of magnet blocks in a steel channel either side of the fin slot,
  bolted to the ties);
- the train: four cars (fibreglass body in two colours, a nose on the lead car, seats, lap bars, wheel assemblies at each corner
  with road, side and upstop wheels) and the copper brake fin under each car;
- the riders: crash-test dummies, arms up, Bumper in the front row.
No text anywhere."""
from __future__ import annotations

import math
import random

import bpy

from benchmarks.buffer_stop import stop_parts as sp
from benchmarks.carrier_wire import detail as cw
from benchmarks.coaster_brakes import coaster_motion as m
from benchmarks.identity import dummy
from benchmarks.road_safety import render_jersey_barrier as base

material, cube = base.material, base.cube
_mesh, _cyl, _sphere, _rbox, emissive = cw._mesh, cw._cyl, cw._sphere, cw._rbox, cw.emissive

RAIL_X = 0.55                      # running rails' half gauge
TRACK_Y = (-60.0, 78.0)
MAGNET_EVERY = 2.4
CAR_LEN = 3.0
FIN = (2.6, 0.024, 0.48)           # fin length, thickness, depth under the car floor
FIN_Z = -0.62                      # fin centre below the rail tops (car frame)
MAG_Z = -0.70                      # magnet rows' centre below the rail tops: the fin's top edge shows above them


def mats():
    return {
        "grass": sp.concrete("Park grass", (0.12, 0.26, 0.07), 3.0, 0.5),
        "path": sp.concrete("Queue path", (0.48, 0.44, 0.38), 2.0, 0.3),
        "rail": material("Track teal", (0.02, 0.42, 0.45), metal=0.6, rough=0.3),
        "support": material("Support yellow", (0.95, 0.70, 0.05), metal=0.4, rough=0.35),
        "tie": material("Tie steel", (0.05, 0.30, 0.33), metal=0.6, rough=0.35),
        "footing": sp.concrete("Footing", (0.55, 0.55, 0.53), 1.5, 0.3),
        "magnet": material("Magnet black", (0.03, 0.03, 0.035), metal=0.3, rough=0.4),
        "channel": material("Magnet channel", (0.62, 0.63, 0.65), metal=1.0, rough=0.3),
        "copper": material("Copper fin", (0.85, 0.42, 0.22), metal=1.0, rough=0.22),
        "body_a": material("Car red", (0.75, 0.04, 0.04), metal=0.2, rough=0.25),
        "body_b": material("Car white", (0.85, 0.85, 0.82), metal=0.2, rough=0.25),
        "seat": material("Seat blue", (0.05, 0.08, 0.25), rough=0.6),
        "bar": material("Lap bar yellow", (0.95, 0.75, 0.05), metal=0.3, rough=0.3),
        "wheel": material("Wheel nylon", (0.08, 0.08, 0.09), rough=0.5),
        "chassis": material("Chassis", (0.12, 0.12, 0.13), metal=0.7, rough=0.4),
        "lamp_on": emissive("Park lamp", (1.0, 0.85, 0.55), 30.0),
        "post": material("Lamp post", (0.08, 0.10, 0.09), metal=0.6, rough=0.4),
        "canopy": material("Station roof", (0.10, 0.35, 0.60), metal=0.3, rough=0.4),
        "leaf": sp.concrete("Leaves", (0.06, 0.18, 0.05), 2.0, 0.6),
        "bark": material("Bark", (0.20, 0.12, 0.06), rough=0.9),
        "flower": material("Flowers", (0.9, 0.2, 0.45), rough=0.6),
        "wheel_ring": material("Ferris white", (0.9, 0.9, 0.92), metal=0.4, rough=0.3),
    }


def _curve(name, pts, r, mat):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", r, 3
    spl = cu.splines.new("POLY")
    spl.points.add(len(pts) - 1)
    for p, q in zip(spl.points, pts):
        p.co = (*q, 1.0)
    ob = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob


def track(mt):
    obs = []
    ys = [TRACK_Y[0] + 0.5 * i for i in range(int((TRACK_Y[1] - TRACK_Y[0]) / 0.5) + 1)]
    for sx in (-1, 1):
        obs.append(_curve(f"Running rail {sx}", [(sx * RAIL_X, y, m.path_z(y)) for y in ys], 0.065, mt["rail"]))
    obs.append(_curve("Spine", [(0.0, y, m.path_z(y) - 1.2) for y in ys], 0.16, mt["rail"]))
    y = TRACK_Y[0]
    while y < TRACK_Y[1]:
        z = m.path_z(y)
        obs.append(cube(f"Tie {y:.1f}", (0.0, y, z - 0.3), (2 * RAIL_X + 0.1, 0.12, 0.08), mt["tie"]))
        for sx in (-1, 1):                                     # the tie's legs down to the spine
            leg = cube(f"Tie leg {y:.1f} {sx}", (sx * 0.4, y, z - 0.75), (0.07, 0.07, 0.95), mt["tie"])
            leg.rotation_euler = (0.0, sx * 0.4, 0.0)
            obs.append(leg)
        y += 1.0
    y = TRACK_Y[0] + 2.0
    while y < TRACK_Y[1]:
        z = m.path_z(y) - 1.35
        obs.append(_cyl(f"Support {y:.0f}", 0.22, z, (0.0, y, z / 2), mt["support"], verts=20))
        obs.append(cube(f"Footing {y:.0f}", (0.0, y, 0.15), (1.0, 1.0, 0.3), mt["footing"]))
        obs.append(cube(f"Support cap {y:.0f}", (0.0, y, z + 0.05), (0.7, 0.4, 0.12), mt["support"]))
        y += 6.0 if y > HILL_FLAT else 4.5
    return obs


HILL_FLAT = m.HILL[1]


def magnets(mt):
    """Magnet units on the brake run: a steel channel either side of the fin slot, each holding a row of magnet blocks facing the
    fin, bolted to a tie."""
    obs = []
    y = -(CAR_LEN / 2 + 0.2) + FIN[0] / 2                    # the first fin's nose meets the first magnets at t = 0 (-0.4 m)
    zc = m.TRACK_Z + MAG_Z
    while y < m.brake_length():
        for sx in (-1, 1):
            obs.append(cube(f"Channel {y:.1f} {sx}", (sx * 0.075, y + 0.9, zc), (0.05, 1.9, 0.26), mt["channel"]))
            for k in range(8):
                obs.append(cube(f"Magnet {y:.1f} {sx} {k}", (sx * 0.04, y + 0.15 + 0.22 * k, zc), (0.02, 0.18, 0.18), mt["magnet"]))
        obs.append(cube(f"Magnet mount {y:.1f}", (0.0, y + 0.9, zc - 0.22), (0.3, 0.3, 0.06), mt["channel"]))
        y += MAGNET_EVERY
    return obs


def car(mt, k, lead=False):
    """One car, root at the rail tops on the centre line under the car's middle, facing +y."""
    root = bpy.data.objects.new(f"Car {k} root", None)
    bpy.context.collection.objects.link(root)
    body_m = mt["body_a"] if k % 2 == 0 else mt["body_b"]
    P = [_rbox(f"Car {k} chassis", (0, 0, 0.32), (1.5, CAR_LEN - 0.2, 0.18), mt["chassis"], 0.03),
         _rbox(f"Car {k} body", (0, 0, 0.62), (1.6, CAR_LEN - 0.3, 0.5), body_m, 0.12)]
    for side in (-1, 1):
        P.append(_rbox(f"Car {k} side stripe {side}", (side * 0.805, 0, 0.62), (0.01, CAR_LEN - 0.5, 0.08), mt["body_b"] if k % 2 == 0 else mt["body_a"], 0.004))
    if lead:
        nose = _mesh(f"Car {k} nose", [(-0.8, 1.35, 0.37), (0.8, 1.35, 0.37), (0.8, 1.35, 0.87), (-0.8, 1.35, 0.87),
                                       (-0.55, 2.2, 0.42), (0.55, 2.2, 0.42), (0.45, 2.0, 0.62), (-0.45, 2.0, 0.62)],
                     [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], body_m)
        P.append(nose)
        for sx in (-1, 1):
            P.append(_sphere(f"Car {k} headlamp {sx}", 0.07, (sx * 0.32, 2.12, 0.55), emissive("Car headlamp", (1.0, 0.95, 0.85), 12.0)))
        P.append(_cyl(f"Car {k} chrome bar", 0.035, 1.2, (0.0, 2.22, 0.42), material("Chrome", (0.9, 0.9, 0.92), metal=1.0, rough=0.1), rot=(0, math.pi / 2, 0), verts=12))
    riders = []
    for row, yy in enumerate((0.55, -0.6)):
        P.append(_rbox(f"Car {k} seat {row}", (0, yy, 0.82), (1.4, 0.5, 0.12), mt["seat"], 0.04))
        P.append(_rbox(f"Car {k} seat back {row}", (0, yy - 0.3, 1.1), (1.4, 0.12, 0.65), mt["seat"], 0.04))
        P.append(_cyl(f"Car {k} lap bar {row}", 0.035, 1.3, (0, yy + 0.32, 1.12), mt["bar"], rot=(0, math.pi / 2, 0), verts=12))
        for sx in (-1, 1):
            P.append(_cyl(f"Car {k} bar post {row} {sx}", 0.03, 0.3, (sx * 0.6, yy + 0.32, 0.98), mt["bar"], verts=10))
            name = "Bumper" if (lead and row == 0 and sx == -1) else f"Rider {k}{row}{sx}"
            d = dummy.build(name)
            d["root"].parent = root
            d["root"].location = (sx * 0.36, yy - 0.05, 0.92)
            d["root"].scale = (0.85, 0.85, 0.85)
            riders.append(d)
    for side in (-1, 1):
        for end in (-1, 1):
            yy = end * (CAR_LEN / 2 - 0.45)
            P.append(_rbox(f"Car {k} wheel carrier {side} {end}", (side * RAIL_X, yy, 0.12), (0.2, 0.5, 0.26), mt["chassis"], 0.02))
            for dy in (-0.14, 0.14):
                P.append(_cyl(f"Car {k} road wheel {side} {end} {dy}", 0.1, 0.07, (side * RAIL_X, yy + dy, 0.1), mt["wheel"], rot=(0, math.pi / 2, 0), verts=20))
                P.append(_cyl(f"Car {k} upstop {side} {end} {dy}", 0.07, 0.06, (side * RAIL_X, yy + dy, -0.15), mt["wheel"], rot=(0, math.pi / 2, 0), verts=16))
            P.append(_cyl(f"Car {k} side wheel {side} {end}", 0.08, 0.06, (side * (RAIL_X - 0.12), yy, -0.02), mt["wheel"], verts=16))
    fin = _rbox(f"Car {k} fin", (0, 0, FIN_Z), FIN, mt["copper"], 0.004)
    fin_mount = cube(f"Car {k} fin mount", (0, 0, FIN_Z + FIN[2] / 2 + 0.1), (0.08, FIN[0] - 0.3, 0.22), mt["chassis"])
    P += [fin, fin_mount]
    for ob in P:
        ob.parent = root
    return {"root": root, "parts": P, "riders": riders, "fin": fin}


def train(mt):
    cars = [car(mt, k, lead=(k == 0)) for k in range(m.CARS)]
    bumper = next(d for c in cars for d in c["riders"] if d["root"].name.startswith("Bumper"))
    return {"cars": cars, "bumper": bumper}


def arms_up(d, u=1.0, wiggle=0.0):
    """Both arms up (u = 1), the elbows a little bent; wiggle swings them."""
    for side, sgn in (("L", -1), ("R", 1)):
        d[f"shoulder_{side}"].rotation_euler = (0.7 + 2.0 * u + wiggle * sgn, 0.0, sgn * -0.35 * u)
        d[f"elbow_{side}"].rotation_euler = (0.3 + 0.2 * u, 0.0, 0.0)


def park(mt, seed=38):
    rng = random.Random(seed)
    obs = [cube("Grass", (0, 0, -0.05), (600.0, 600.0, 0.1), mt["grass"]),
           cube("Queue path", (-9.0, 10.0, 0.01), (3.0, 140.0, 0.04), mt["path"])]
    lamps, bulbs = [], []
    y = -40.0
    while y < 75.0:
        for sx in (-1, 1):
            x = sx * 4.5
            obs.append(_cyl(f"Lamp post {y:.0f} {sx}", 0.06, 4.2, (x, y, 2.1), mt["post"], verts=12))
            arm = cube(f"Lamp arm {y:.0f} {sx}", (x - sx * 0.35, y, 4.15), (0.7, 0.06, 0.06), mt["post"])
            obs.append(arm)
            b = _sphere(f"Lamp bulb {y:.0f} {sx}", 0.16, (x - sx * 0.7, y, 4.0), mt["lamp_on"])
            bulbs.append(b)
        y += 9.0
    for k in range(40):                                        # flower beds along the path
        obs.append(_sphere(f"Flower {k}", rng.uniform(0.25, 0.45), (-7.0 + rng.uniform(-0.6, 0.6), -30 + k * 2.6, 0.15), mt["flower"], scale=(1, 1, 0.5)))
    for k in range(34):
        x = rng.choice((-1, 1)) * rng.uniform(12.0, 40.0)
        yy = rng.uniform(-80.0, 110.0)
        h = rng.uniform(5.0, 9.0)
        obs.append(_cyl(f"Trunk {k}", 0.2, h * 0.5, (x, yy, h * 0.25), mt["bark"], verts=10))
        obs.append(_sphere(f"Crown {k}", h * 0.33, (x, yy, h * 0.65), mt["leaf"], scale=(1.0, 1.0, 1.2)))
    # the station canopy at the end of the brake run
    obs.append(cube("Station roof", (0.0, 60.5, m.TRACK_Z + 4.0), (9.0, 15.0, 0.3), mt["canopy"]))
    for sx in (-1, 1):
        for yy in (54.0, 67.0):
            obs.append(cube(f"Station column {sx} {yy:.0f}", (sx * 4.2, yy, (m.TRACK_Z + 4.0) / 2), (0.3, 0.3, m.TRACK_Z + 4.0), mt["support"]))
    obs.append(cube("Station platform", (-2.6, 60.5, m.TRACK_Z - 0.3), (3.0, 15.0, 0.3), mt["path"]))
    for k in range(6):                                          # the station's gates and lamps
        obs.append(cube(f"Station gate {k}", (-1.7, 54.5 + 2.4 * k, m.TRACK_Z + 0.25), (0.05, 1.2, 0.8), mt["support"]))
    # a Ferris wheel far off, and another ride's lift hill
    ring = bpy.data.curves.new("Ferris ring", "CURVE")
    ring.dimensions, ring.bevel_depth = "3D", 0.25
    spl = ring.splines.new("POLY")
    pts = [(0.0, 18.0 * math.cos(a), 18.0 * math.sin(a)) for a in [2 * math.pi * i / 64 for i in range(65)]]
    spl.points.add(len(pts) - 1)
    for p, q in zip(spl.points, pts):
        p.co = (*q, 1.0)
    fw = bpy.data.objects.new("Ferris wheel", ring)
    bpy.context.collection.objects.link(fw)
    fw.data.materials.append(mt["wheel_ring"])
    fw.location = (-70.0, 120.0, 22.0)
    obs.append(fw)
    for k in range(16):
        a = 2 * math.pi * k / 16
        obs.append(_sphere(f"Ferris gondola {k}", 0.9, (-70.0, 120.0 + 18 * math.cos(a), 22.0 + 18 * math.sin(a)),
                           mt["body_a"] if k % 2 else mt["canopy"]))
    for sx in (-1, 1):
        leg = cube(f"Ferris leg {sx}", (-70.0, 120.0 + sx * 6.0, 11.0), (0.6, 0.6, 23.0), mt["wheel_ring"])
        leg.rotation_euler = (sx * 0.27, 0, 0)
        obs.append(leg)
    lift = _curve("Other lift hill", [(40.0, 60.0 + i, min(30.0, 0.8 * i)) for i in range(0, 60, 2)], 0.3, mt["support"])
    obs.append(lift)
    return {"static": obs, "bulbs": bulbs}


def eddies(mt):
    """Eddy-current loops shown on the lead car's fin (cyan rings either side of a magnet pole, spun by the renderer)."""
    glow = emissive("Eddy glow", (0.2, 0.85, 1.0), 9.0)
    out = []
    for k, (dy, dz) in enumerate(((-0.35, 0.0), (0.35, 0.0), (-0.95, 0.0), (0.95, 0.0))):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.13 if k < 2 else 0.09, minor_radius=0.012, major_segments=40, minor_segments=6,
                                         location=(0, 0, 0), rotation=(0, math.pi / 2, 0))
        t = bpy.context.object
        t.name = f"Eddy loop {k}"
        t.data.materials.append(glow)
        t["d"] = (dy, dz)
        t["spin"] = 1 if k % 2 == 0 else -1
        out.append(t)
    return out


def arrow(mt):
    """The magnets' push on the fin: a glowing orange arrow pointing back along the track (its length set by the renderer)."""
    glow = emissive("Push arrow", (1.0, 0.08, 0.12), 12.0)
    shaft = _cyl("Arrow shaft", 0.035, 1.0, (0, 0, 0), glow, rot=(math.pi / 2, 0, 0), verts=16)
    bpy.ops.mesh.primitive_cone_add(radius1=0.1, depth=0.22, location=(0, 0, 0), rotation=(-math.pi / 2, 0, 0))
    head = bpy.context.object
    head.name = "Arrow head"
    head.data.materials.append(glow)
    return {"shaft": shaft, "head": head}


def ten_foot_marks(mt):
    """Safety-yellow strips across the brake run every ten feet (the overhead shot)."""
    y_mat = emissive("Ten-foot yellow", (1.0, 0.82, 0.05), 3.0)
    out = []
    y = 0.0
    while y <= m.brake_length() + 0.01:
        out.append(cube(f"Mark {y:.2f}", (0.0, y, m.TRACK_Z + 0.09), (3.2, 0.3, 0.03), y_mat))
        y += 3.048
    return out


def tyres(mt):
    """The station's drive tyres: pairs squeezing the fin, every 1.5 m along the station (they spin with the train)."""
    out = []
    zc = m.TRACK_Z + FIN_Z
    y = m.brake_length() + 0.4
    while y < m.stop_s() + 1.6:
        for sx in (-1, 1):
            t = _cyl(f"Tyre {y:.1f} {sx}", 0.2, 0.16, (sx * 0.21, y, zc), mt["wheel"], verts=28)
            hub = _cyl(f"Tyre hub {y:.1f} {sx}", 0.07, 0.18, (sx * 0.21, y, zc), mt["channel"], verts=12)
            out.append(t)
            out.append(hub)
        out.append(cube(f"Tyre frame {y:.1f}", (0.0, y, zc - 0.2), (0.7, 0.3, 0.08), mt["channel"]))
        y += 1.2
    return out
