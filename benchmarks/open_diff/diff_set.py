"""EP.71. Cutaway with two indexed pinions, and a CC0 sedan on split friction."""

import random
from math import cos, pi, sin, tau

import bpy
from mathutils import Matrix, Vector

from benchmarks.doorhandle import door_real as R
from benchmarks.fuel_breakaway import fuel_set
from benchmarks.wheel_off import wheel_world as world

from . import diff_geom as G


def mesh(name, part, geometry, mat):
    data = bpy.data.meshes.new(name)
    data.from_pydata(geometry[0], [], geometry[1])
    data.update()
    data.materials.append(mat)
    o = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(o)
    o["part"] = part
    return o


def billet(x0, x1, rad, inner=0.0001, n=80):
    return G.lathe([(inner, x0), (rad, x0), (rad, x1), (inner, x1)], n)


def hardware():
    steel = R.pbr("Honed steel", (0.39, 0.46, 0.57), 0.25, 0.91)
    amber = R.pbr("Copper spider gear", (0.96, 0.33, 0.045), 0.235, 0.81)
    dark = R.pbr("Blued steel", (0.042, 0.074, 0.116), 0.32, 0.8)
    blue = R.pbr("Carrier blue enamel", (0.027, 0.255, 0.49), 0.27, 0.57, Coat_Weight=0.5)
    left = R.pbr("Gold side gear", (0.92, 0.56, 0.135), 0.29, 0.84)
    right = R.pbr("Teal side gear", (0.055, 0.52, 0.59), 0.29, 0.75)
    white = R.pbr("Ceramic timing stripe", (0.93, 0.92, 0.79), 0.33)
    objects = []

    def add(name, part, geo, mat, drive, angle=0, pos=(0, 0, 0)):
        o = mesh(name, part, geo, mat)
        o.rotation_mode = "QUATERNION"
        objects.append((o, drive, Matrix.Translation(pos) @ Matrix.Rotation(angle, 4, "Y")))
        return o

    add("Single through axle", "solid", billet(-0.23, 0.23, G.SHAFT), steel, "carrier", pi / 2)
    for s, side, mat in [(-1, "left", left), (1, "right", right)]:
        a = s * pi / 2
        # Locked demonstration axle. The two flanges and their bolt patterns
        # are a single rotating assembly before the split.
        profile = [
            (G.SHAFT, 0),
            (0.050, 0),
            (0.050, 0.009),
            (0.031, 0.009),
            (0.023, 0.018),
            (0.023, 0.033),
            (0.019, 0.036),
            (G.SHAFT, 0.036),
        ]
        add(side + " coupling", "solid", G.lathe(profile), mat, "carrier", a)
        for j in range(8):
            t = j * tau / 8
            add(
                side + " hex bolt",
                "solid",
                billet(0.009, 0.014, 0.005, 0.0015, 6),
                dark,
                "carrier",
                a,
                (0, 0.041 * cos(t), 0.041 * sin(t)),
            )
        add(side + " band", "solid", billet(0.085, 0.105, 0.0126, G.SHAFT), mat, "carrier", a)
        # Turned journals. The gear seats against the splined shaft, not an empty centre.
        geo = G.lathe(
            [
                (0.0001, 0.025),
                (0.010, 0.025),
                (G.SHAFT, 0.027),
                (G.SHAFT, 0.076),
                (0.014, 0.077),
                (0.014, 0.085),
                (0.012, 0.087),
                (0.012, 0.23),
                (0.0001, 0.23),
            ]
        )
        add(side + " axle", side, geo, steel, side, a)
        for j in range(3):
            add(
                side + " groove",
                side,
                billet(0.09 + 0.004 * j, 0.092 + 0.004 * j, 0.0123, G.SHAFT),
                dark,
                side,
                a,
            )
        add(side + " bevel", side + " gear", G.gear(G.SHAFT), mat, side, a)
        # Longitudinal paint stripe, attached flush to the rotating axle.
        add(side + " index", side, strip(0.012, 0.105, 0.181, 0.19), mat, side, a)
    add(
        "Hardened cross pin",
        "pin",
        billet(-G.BACK - G.BUSH, G.BACK + G.BUSH, G.PIN),
        steel,
        "carrier",
    )
    for s, name in [(1, "top"), (-1, "bottom")]:
        a = 0 if s == 1 else pi
        add(name + " pinion", name, G.gear(G.PIN + G.BUSH), amber, "pinion", a)
        # Two annular side flanges, both with a running fit on their shaft.
        x = G.BACK + G.BUSH
        end = x + G.ARM
        flange = G.lathe(
            [
                (G.SHAFT + G.BUSH, x),
                (0.066, x),
                (0.068, x + 0.002),
                (0.068, end - 0.002),
                (0.066, end),
                (0.045, end),
                (0.043, end - 0.002),
                (0.028, end - 0.002),
                (0.026, end),
                (G.SHAFT + G.BUSH, end),
            ]
        )
        add(name + " flange", "cage", flange, blue, "carrier", s * pi / 2)
        for j in range(10):
            th = tau * j / 10
            add(
                name + " cap screw",
                "cage",
                billet(end, end + 0.003, 0.0045, 0.0017, 6),
                steel,
                "carrier",
                s * pi / 2,
                (0, 0.056 * cos(th), 0.056 * sin(th)),
            )
        # Rounded crossbar cut to the exact distance between the flange faces.
        add(name + " bridge", "cage", bridge(x, G.ARM), blue, "carrier", a)
        add(
            name + " retainer",
            "cage",
            billet(end, end + 0.003, 0.009, 0.0025, 8),
            dark,
            "carrier",
            a,
        )
        add(
            name + " witness",
            "cage",
            billet(end + 0.003, end + 0.0033, 0.006, 0.003, 32),
            white,
            "carrier",
            a,
        )
    return objects


def strip(r, a, b, w):
    v = [(r * cos(q), r * sin(q), z) for z in (a, b) for q in (-w, w)]
    return v, [(0, 1, 3, 2)]


def bridge(x, h):
    path = []
    for quadrant, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for j in range(7):
            a = (quadrant + j / 6) * pi / 2
            path.append((sx * (x - 0.004) + 0.004 * cos(a), sy * 0.006 + 0.004 * sin(a)))
    n = len(path)
    v = [(u, y, z) for z in (x, x + h) for u, y in path]
    return v, [tuple(reversed(range(n))), tuple(range(n, 2 * n))] + [
        (i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)
    ]


def orient(objects, st):
    # In the tracking shots move to case coordinates before posing the camera.
    tracking = st["segment"] in ("G1-pin", "G2-speeds", "H2-torque")
    spin = st["carrier"] if tracking else 0.0
    for o, drive, base in objects:
        theta = st["carrier"] if drive == "pinion" else st[drive]
        mat = Matrix.Rotation(theta - spin, 4, "X") @ base
        if drive == "pinion":
            mat = mat @ Matrix.Rotation(st["spider"] + G.PITCH / 2, 4, "Z")
        o.matrix_world = mat


def surface(name, mat, x0, x1, y0, y1, z=0):
    return mesh(
        name, "ground", ([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 1, 2, 3)]), mat
    )


def arc(name, mat, r, width, t0, t1, z=0.0002):
    verts = []
    for i in range(97):
        t = t0 + (t1 - t0) * i / 96
        for radius in (r - width / 2, r + width / 2):
            verts.append((radius * cos(t) - G.TURN, radius * sin(t), z))
    return mesh(name, "ground", (verts, [(i, i + 1, i + 3, i + 2) for i in range(0, 192, 2)]), mat)


def sedan(source):
    car = fuel_set.car_load(source)
    paint = R.bsdf(bpy.data.materials["blue"])
    for key, value in [
        ("Base Color", (0.64, 0.016, 0.012, 1)),
        ("Metallic", 0.46),
        ("Coat Weight", 1.0),
        ("Roughness", 0.22),
    ]:
        paint.inputs[key].default_value = value
    for o in car["root"].children_recursive:
        if o.type == "MESH":
            o["part"] = "body"
    for key, w in car["wheels"].items():
        for o in w["node"].children_recursive:
            if o.type == "MESH":
                o["part"] = key
        w["node"].rotation_mode = "QUATERNION"
    mount_hubs(car)
    return car


def mount_hubs(car):
    """The stock CC0 shell omits the four spindle connections. Seat a turned
    stub on each brake hub, and a support on the underside of the floor."""
    dg = bpy.context.evaluated_depsgraph_get()
    metal = R.pbr("Axle steel", (0.069, 0.078, 0.095), 0.42, 0.74)
    body = [o for o in car["root"].children_recursive if o.get("part") == "body"]

    def distance(objects, origin, direction):
        hits = []
        for ob in objects:
            inv = ob.matrix_world.inverted()
            ok, p, _, _ = ob.ray_cast(inv @ origin, inv.to_3x3() @ direction, depsgraph=dg)
            if ok:
                hits.append((ob.matrix_world @ p - origin).length)
        return min(hits) if hits else None

    for key, w in car["wheels"].items():
        side = 1 if key.endswith("right") else -1
        origin = Vector((0, w["base"].y, w["base"].z))
        wheel = [o for o in w["node"].children_recursive if o.type == "MESH"]
        axis = Vector((side, 0, 0))
        r = 0.019
        hits = [
            distance(
                wheel, origin + Vector((0, r * cos(j * tau / 16), r * sin(j * tau / 16))), axis
            )
            for j in range(16)
        ]
        hub = min(v for v in hits if v is not None)
        body_edge = distance(body, origin + axis * hub, -axis)
        if body_edge is not None and body_edge < hub - 0.08:
            start = hub - body_edge
        else:
            start = 0.28
            foot = Vector((side * (start + 0.04), origin.y, 0))
            floor = distance(body, foot, Vector((0, 0, 1)))
            end_z = origin.z + (r if floor > origin.z else -r)
            a, b = sorted((end_z, floor))
            mount = mesh(key + " mount", key + "_support", billet(a, b, 0.023), metal)
            mount.parent = car["root"]
            mount.location = foot
        axle = mesh(key + " spindle", key + "_support", billet(start, hub, r), metal)
        axle.parent = car["root"]
        axle.location = origin
        axle.rotation_euler.y = side * pi / 2
        print("SPINDLE", key, tuple(w["base"]), start, hub)


def lot(car):
    world.fetch()
    asphalt = world.asphalt()
    ice = R.pbr("Frozen rut", (0.22, 0.47, 0.69), 0.18, 0.14, Coat_Weight=0.8)
    R.micro(ice, scale=28, bump=0.23, rough_var=0.45)
    white = R.pbr("Salt white", (0.8, 0.86, 0.96), 0.64)
    yellow = R.pbr("Warm line", (0.99, 0.53, 0.055), 0.48)
    aqua = R.pbr("Cool line", (0.04, 0.75, 0.94), 0.43)
    red = R.pbr("Running track", (0.43, 0.066, 0.028), 0.83)
    R.micro(red, scale=145, bump=0.10)
    pavement = surface("Lot", asphalt, -90, 90, -90, 90)
    marks = [
        surface("Stall", white, x, x + 0.09, -5, 2.8, 0.0001) for x in [-8, -5, -2, 1.91, 5, 8]
    ]
    marks.append(surface("Stop", white, -9, 9, 2.8, 2.9, 0.0001))
    # One continuous sheet beneath the left wheel. The irregular perimeter runs behind it.
    rng = random.Random(71)
    edge = []
    for j in range(100):
        q = tau * j / 100
        k = rng.uniform(0.92, 1.05)
        edge.append((-0.79 + 0.67 * k * cos(q), -2 + 2.28 * k * sin(q), 0.00014))
    frozen = mesh("Black ice", "ground", (edge, [tuple(range(len(edge)))]), ice)
    track = [surface("Track", red, -90, 90, -90, 90)]
    track += [arc("Lane", white, G.TURN + j * G.TRACK, 0.067, -1.5, 1.5) for j in range(-2, 3)]
    paths = [
        arc("Inside", yellow, G.TURN - G.TRACK / 2, 0.14, 0, 1.19),
        arc("Outside", aqua, G.TURN + G.TRACK / 2, 0.14, 0, 1.19),
    ]
    specks = []
    for i in range(128):
        r = rng.uniform(0.009, 0.042)
        v = [
            (r, 0, 0),
            (-r, 0, 0),
            (0, r * 0.6, 0),
            (0, -r * 0.6, 0),
            (0, 0, r * 0.74),
            (0, 0, -r * 0.74),
        ]
        faces = [(a, b, c) for a, b in ((0, 2), (2, 1), (1, 3), (3, 0)) for c in (4, 5)]
        chip = mesh("Slush", "spray", (v, faces), white)
        specks.append(
            (
                chip,
                rng.random(),
                rng.uniform(-1.65, -0.22),
                rng.uniform(3.9, 7.3),
                rng.uniform(1.8, 4.4),
            )
        )
    return dict(
        ground=[pavement],
        frozen=[frozen] + marks,
        track=track,
        paths=paths,
        spray=[o for o, *_ in specks],
    ), specks


def drive(ctx, st):
    car = ctx["C"]
    geo = car["geom"]
    root = car["root"]
    clock = st["clock"]
    turning = st["mode"] in ("turn", "locked", "free")
    travel = -st["carrier"] * geo["tyre_radius"] if st["mode"] != "ice" else 0.0
    a = travel / G.TURN if turning else 0.0
    root.rotation_euler.z = a
    root.location = (
        G.TURN * (cos(a) - 1) + -geo["rear_axle"] * sin(a),
        (G.TURN * sin(a) if turning else travel) + geo["rear_axle"] * cos(a),
        0,
    )
    for k, w in car["wheels"].items():
        angle = st["left" if k.endswith("left") else "right"]
        if k.startswith("front") and st["mode"] == "ice":
            angle = 0.0
        w["node"].rotation_quaternion = Matrix.Rotation(angle, 4, "X").to_quaternion()
    if st["mode"] == "ice":
        for o, phase, vx, vy, vz in ctx["specks"]:
            t = (phase + clock * 9.81 / (2 * vz)) % 1 * (2 * vz / 9.81)
            o.location = (
                -geo["tyre_outer"] - 0.060 + vx * t,
                -0.11 - vy * t,
                0.043 + vz * t - 4.905 * t * t,
            )
            o.rotation_euler = (8 * t, 21 * t, phase * tau)
    bpy.context.view_layer.update()
    return root.matrix_world.copy()
