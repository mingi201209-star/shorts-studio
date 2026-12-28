"""EP.77. Where every part is at a timeline state, and what the picture is about: matrices, groups, the oil's arrows, seats. Pure numpy.

Nothing here simulates a liquid: the oil is a still sheet and arrows that ride fixed paths. The wheels turn in slow motion (PUMP_STEP a
film frame), and never by more than 0.4 of the way from one blade to the next, so that they do not seem to turn backward."""

from __future__ import annotations

import functools
import math

import numpy as np

from . import torque_geom as G

FPS = 24
PUMP_STEP, TURBINE_STEP, STATOR_STEP = 6.0, 5.5, 4.5  # degrees a film frame at most (the blades stand 17.1, 18.9 and 27.7 apart)
STEP_SHARE = 0.4  # of a blade's spacing: the most a wheel is drawn turning in a frame
RPM_IN, RPM_OUT = 2500.0, 2375.0  # the source's own example of slip: 5 percent
K = G.MM * G.SCALE

ease = lambda x: (lambda u: u * u * (3 - 2 * u))(max(0.0, min(1.0, x)))  # noqa: E731


def mat(t=(0, 0, 0), R=None):
    m = np.eye(4)
    if R is not None:
        m[:3, :3] = R
    m[:3, 3] = t
    return m


# ---------------------------------------------------------------- the pose

STATOR_PARTS = ("stator", "one_way_clutch", "washers")
VANES_OFF, SLED_OFF = 270.0, -150.0  # how far the guide vanes slide away behind, and how far in front the third wheel waits


def props(st) -> dict:
    """{prop: (x, y, degrees it is turned about the upright)} of what is added to the set in this shot, in the station's units."""
    return {p[0]: tuple(p[1:]) for p in st["props"]}


def bar_spans(st) -> dict:
    """{bar: (its row, where it starts, how long it is)} in units: the torque in, the stator's share after it, and what comes out."""
    a, b = st["torque_in"] * G.UNIT_LEN, st["share"] * G.UNIT_LEN
    return {"in": (1, 0.0, a), "stator": (1, a, b), "out": (-1, 0.0, a + b)}


def shown(st, name) -> bool:
    _, station, part, _ = G.parts()[name]
    if station == "world":
        return True
    if station == "prop" or station != st["set"] or part in st["hide"]:
        return False
    if name in ("Stator shroud", "Stator shroud whole"):
        return (name == "Stator shroud") == bool(st["cascade"])
    return True


def pose(st) -> dict:
    """{object: 4 x 4 world matrix} of what is shown (metres)."""
    base = np.asarray(G.STATIONS[st["set"]], float)
    out = {}
    rx = lambda d: G.rot("x", math.radians(d))  # noqa: E731

    def put(name, p=(0, 0, 0), R=None):
        out[name] = mat((base + p) * K, R)

    e, t, s = st["spin"], st["spin_t"], st["spin_s"] + st["jerk"]
    moves = {
        "Pump blades": ((0, 0, 0), rx(e)), "Flexplate bolts": ((0, 0, 0), rx(e)), "Crank": ((0, 0, 0), rx(e)), "Turbine blades": ((0, 0, 0), rx(t)),
        "Output shaft": ((0, 0, 0), rx(t)), "Unit stator blades": ((0, 0, 0), rx(s)), "Lock-up plate": ((-(G.STROKE - 2 * G.LIFT) * st["plate"], 0, 0), None),
        "Pump wheel": ((G.APART, 0, 0), rx(e)), "Pump crank": ((G.APART, 0, 0), rx(e)), "Pump stand": ((G.APART, 0, 0), None),
        "Turbine wheel": ((-G.APART, 0, 0), rx(t)), "Turbine stand": ((-G.APART, 0, 0), None), "Guide vanes": ((0, VANES_OFF * st["vanes"], 0), None),
        "Flywheel": ((0, 0, 0), rx(st["spin_d"])), "Pressure plate": ((-22.0 + 3.4 + 2 * G.LIFT + G.CLAMP * (1 - st["clamp"]), 0, 0), rx(st["spin_d"])),
        "Clutch disc": ((-22.0 + G.LIFT + 0.5 * G.CLAMP * (1 - st["clamp"]), 0, 0), rx(st["spin_c"])), "Drive shaft": ((0, 0, 0), rx(st["spin_c"])),
        "Axle wheels": ((G.WHEEL_AT, 0, 0), G.rot("y", math.radians(st["spin_c"]))),
        "Brake shoe": ((G.WHEEL_AT, -G.AXLE_Y, G.WHEEL_R + 0.06 + G.SHOE_GAP * (1 - st["brake"])), None),
    }
    sled = (0, SLED_OFF * (1 - st["third"]), 0)
    for name, turn in (("Stator", s), ("Stator shroud", 0.0), ("Stator shroud whole", s), ("Roller springs", s), ("Rollers", s - G.FREE_DEG * st["loose"]), ("Stator post", 0.0)):
        moves[name] = (sled, rx(turn))
    for name in G.parts():
        if shown(st, name):
            put(name, *moves.get(name, ((0, 0, 0), None)))
    out["Bench"] = mat()
    for kind, (x, y, turn) in props(st).items():
        Z = G.rot("z", math.radians(turn))
        foot = np.array([x, y, -G.AXIS])

        def stand(name, p=(0, 0, 0), R=np.eye(3)):
            put(name, foot + Z @ np.asarray(p, float), Z @ R)

        if kind == "propeller":  # (on the turbine wheel's shaft: it turns with it)
            put("Propeller", (-G.APART + x, y, 0), rx(t))
        elif kind == "ship":  # (on the pump wheel's)
            put("Steam turbine", (G.APART + x, y, 0), rx(e))
        elif kind == "bars":
            stand("Bar rack", (0, 0, G.RACK_Z))
            for bar, (row, x0, length) in bar_spans(st).items():
                if length < 0.3:
                    continue
                tip = min(10.0, 0.6 * length)
                stand(f"Bar {bar}", (x0, 0, G.RACK_Z + row * G.ROW), np.diag([length - tip, 1.0, 1.0]))
                stand(f"Head {bar}", (x0 + length - tip, 0, G.RACK_Z + row * G.ROW), np.diag([tip / 10.0, 1.0, 1.0]))
        elif kind == "fuel":
            stand("Fuel gauge")
            level = G.FUEL_H * st["fuel"]
            stand("Fuel column", (0, 0, 26.0), np.diag([1.0, 1.0, level]))
            if st["fuel"] < FUEL_FULL - 1e-4:
                stand("Fuel saved", (0, 0, 26.0 + level + G.LIFT), np.diag([1.0, 1.0, G.FUEL_H * FUEL_FULL - level - G.LIFT]))
        else:
            two = kind in ("revs", "rev speed")
            stand("Dial pair" if two else "Dial one")
            xs = (-G.DIAL_GAP / 2, G.DIAL_GAP / 2) if two else (0.0,)
            faces = {"revs": ("Face rev left", "Face rev right"), "rev speed": ("Face rev left", "Face speed"), "rev": ("Face rev left",), "ratio": ("Face ratio",), "speed": ("Face speed",)}[kind]
            hands = [("Needle left", st["left"]), ("Needle right", st["right"])][1 if kind == "speed" else 0:]
            for cx, face, (hand, v) in zip(xs, faces, hands):
                stand(face, (cx, 0, G.DIAL_Z))
                stand(hand, (cx, 0, G.DIAL_Z), G.rot("y", G.dial_angle(v)))
            if kind == "revs" and st["left"] - st["right"] > 0.002:
                stand("Gap band", (xs[1], 0, G.DIAL_Z))
    return out


FUEL_FULL = 0.90


# ---------------------------------------------------------------- the oil's arrows

GOLD, HEATED, WATER = (0.66, 0.36, 0.085), (0.27, 0.050, 0.026), (0.42, 0.49, 0.48)


def _loop(up):
    """One round of the torus in the cut, from the rim over to the turbine, in along it, back through the middle and out along the pump."""
    P = []
    for p in np.linspace(0, -2 * math.pi, 121):
        q = abs(((p + math.pi) % (2 * math.pi)) - math.pi)
        side = 1 if math.sin(p) >= 0 else -1
        (a, r), (b, s) = G.shell(q, side), G.core(q, side)
        P.append(((a + b) / 2, G.ARROW_Y, up * max((r + s) / 2, 26.6)))
    return "unit", np.array(P), True


def _round(x, q, r):
    return np.stack([x, r * np.sin(q), r * np.cos(q)], 1)


def _guided(k, count, half_width, tip, entry, exit_, reach):
    """Between two guide blades, over their tips: in at the slope the blades meet it with, out at the slope they give it."""
    r = tip + 1.1
    x, c = G.camber(entry, exit_, 2 * half_width)
    c = c - c.mean()
    n = 8
    x_in, x_out = np.linspace(reach, half_width, n, endpoint=False), np.linspace(-half_width, -reach, n + 1)[1:]
    q_in = c[0] - (x_in - half_width) * math.tan(math.radians(entry))
    q_out = c[-1] + (-half_width - x_out) * math.tan(math.radians(exit_))
    mid = (G.RACE_OUT + G.STATOR_TIP) / 2 if count == G.STATOR_BLADES else sum(G.VANE_R) / 2
    q = 2 * math.pi * (k + 0.5) / count + np.concatenate([q_in, c, q_out]) / mid
    return "pair", _round(-np.concatenate([x_in, half_width - x, x_out]), q, r), False


STRIKE, STRIKE_X = -46.0, 1.5  # (worked out with the oil coming in at +x, as torque_geom's blades; the set is laid out the other way round)


def back_of_blade(k):
    """(x, angle) of the spot on the back of the stator's blade k where the oil strikes at speed."""
    mid = (G.RACE_OUT + G.STATOR_TIP) / 2
    x, c = G.camber(G.ENTRY, G.EXIT, 2 * G.STATOR_HALF)
    c = c - c.mean()
    return -STRIKE_X, 2 * math.pi * k / G.STATOR_BLADES + (np.interp(G.STATOR_HALF - STRIKE_X, x, c) + 2.3) / mid


def _strikes(k):
    x1, q1 = STRIKE_X, back_of_blade(k)[1]
    r = G.STATOR_TIP + 1.1
    x = np.linspace(G.APART - 0.5, x1, 14)
    return "pair", _round(-x, q1 - (x - x1) * math.tan(math.radians(STRIKE)) / r, r), False


def _over(deg):
    """From the pump's rim across to the turbine's, whirling on the pump's way."""
    x = np.linspace(G.APART + 0.5, -G.APART - 0.5, 16)
    return "pair", _round(x, math.radians(deg) - np.linspace(-0.16, 0.16, 16), np.full(16, 55.5)[0]), False


def _back(deg):
    x = np.linspace(-G.APART, G.APART, 16)
    return "pair", _round(x, np.full(16, math.radians(deg)), 29.0), False


OVER = tuple(range(0, 360, 30))
CASCADE = (8, 9, 10, 11)  # the stator's passages (and blades) that stand toward the lens
VANE_WAYS = (11, 12, 13)
PATHS = {"loop top": _loop(1), "loop low": _loop(-1), **{f"over {d}": _over(d) for d in OVER}, **{f"back {d}": _back(d) for d in OVER},
         **{f"guided {k}": _guided(k, G.STATOR_BLADES, G.STATOR_HALF, G.STATOR_TIP, G.ENTRY, G.EXIT, G.APART) for k in CASCADE},
         **{f"vane {k}": _guided(k, G.GUIDE_VANES, 7.0, G.VANE_R[1], 30.0, -46.0, G.APART) for k in VANE_WAYS}, **{f"strike {k}": _strikes(k) for k in CASCADE}}
ARROWS = 40


@functools.lru_cache(maxsize=None)
def _length(name):
    P = PATHS[name][1]
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    return P, s


def along(name, q):
    """(point, direction) at a share q of a path (units, in its station)."""
    P, s = _length(name)
    closed = PATHS[name][2]
    e = 0.012 * s[-1]

    def point(d):
        d = d % s[-1] if closed else min(max(d, 0.0), s[-1])
        return np.array([np.interp(d, s, P[:, i]) for i in range(3)])

    d = q * s[-1]
    way = point(d + e) - point(d - e)
    return point(d), way / max(np.linalg.norm(way), 1e-9)


END_ON = (62.0, 76.0)  # degrees an arrow's flat side has turned from the lens: whole, and gone
SPECK = 0.34  # the share of its size under which an arrow is not drawn: it would read as a white dot, not as an arrow
FADE = 6.0  # units over which an arrow grows and shrinks at an open path's ends


def turned(d, view) -> float:
    """How far an arrow's flat side is turned away from the lens, in degrees (it flies along d; view: from it to the eye)."""
    return math.degrees(math.asin(min(1.0, abs(float(np.dot(d, view))) / max(np.linalg.norm(d) * np.linalg.norm(view), 1e-12))))


def spaced(flow) -> tuple:
    """(how many arrows ride a flow's path, how far apart in units): a round path is shared out evenly, so that nothing jumps at its seam."""
    total = _length(flow[0])[1][-1]
    n = max(1, int(round(total / flow[1])))
    return n, total / n


def arrows(st) -> list:
    """[(4 x 4 matrix, colour)] of the arrows in the oil: each flow is (path, spacing in units, size, speed in units a frame, first and last
    colour, how far it has come: 0..1). st['drift']: the frames the oil has run."""
    out = []
    eye = np.asarray(st["cam"]["loc"], float)
    for flow in st["flows"]:
        path, _, size, speed, c0, c1, reach = flow
        station, _, closed = PATHS[path]
        total = _length(path)[1][-1]
        n, gap = spaced(flow)
        for i in range(n):
            q = ((i * gap + speed * st["drift"]) % total) / total
            if q > reach:
                continue
            p, d = along(path, q)
            w = (np.asarray(G.STATIONS[station]) + p) * K
            view = eye - w
            up = np.cross(d, view) if not closed else np.cross(d, (0.0, -1.0, 0.0))  # (in the cut an arrow lies in the cut's own plane)
            if np.linalg.norm(up) < 1e-6:
                continue
            up /= np.linalg.norm(up)
            face = np.cross(up, d)
            s = size * K * ease((END_ON[1] - turned(d, view)) / (END_ON[1] - END_ON[0]))
            if not closed:
                s *= ease(min(q, 1 - q, max(reach - q, 0) + (1e9 if reach >= 1 else 0)) * total / FADE)
            if s < SPECK * size * K:
                continue
            m = np.eye(4)
            m[:3, :3] = np.stack([d, -face, up], 1) * s
            m[:3, 3] = w
            out.append((m, tuple(a + (b - a) * q for a, b in zip(c0, c1))))
    return out[:ARROWS]


CORNERS = np.array([(x, 0, z) for x, z in G.ARROW if abs(x) > 1.0])


def arrow_points(st) -> np.ndarray:
    """The nose, tail and barbs of the arrows drawn (metres, in the world); of the section's two rounds, the upper one's."""
    axis = G.AXIS * K if st["set"] == "unit" else -1.0
    out = [CORNERS @ m[:3, :3].T + m[:3, 3] for m, _ in arrows(st) if m[2, 3] > axis]
    return np.concatenate(out) if out else np.zeros((0, 3))


# ---------------------------------------------------------------- groups: what a shot is about

ALL = lambda V: np.ones(len(V), bool)  # noqa: E731
_front = lambda V: V[:, 1] < 0.5  # noqa: E731  (the sawn faces: they carry the whole outline)
SAWN = 20.0  # how deep behind the cut a wheel counts as seen (of 66): from there the blades run on behind their own shell
CLIPPED = ("Pump blades", "Turbine blades", "Unit stator blades", "Flexplate bolts")  # whole wheels in the section: the picture leaves out what is in front of the cut
_bars = [(f"{a} {b}", ALL) for a in ("Bar", "Head") for b in ("in", "stator", "out")]
_dial = lambda V: V[:, 2] > G.DIAL_Z - G.DIAL_R - 1  # noqa: E731
_near = lambda V: V[:, 1] < 0.0  # noqa: E731
GROUPS = {
    "torque converter": [("Cover", _front), ("Pump shell", lambda V: _front(V) & (V[:, 0] < 24.0))],
    "donut": [("Turbine shell", _front), ("Pump shell", lambda V: _front(V) & (V[:, 0] < 24.0))],
    "pump": [("Pump blades", ALL), ("Pump wheel", lambda V: V[:, 0] < 20.0)],
    "turbine": [("Turbine blades", ALL), ("Turbine wheel", lambda V: V[:, 0] > -20.0)], "propeller": [("Propeller", ALL)], "ship's turbine": [("Steam turbine", ALL)], "brake disc": [("Output shaft", lambda V: V[:, 0] > 81.0)],
    "both wheels": [("Pump blades", ALL), ("Turbine blades", ALL), ("Pump wheel", lambda V: V[:, 0] < 20.0), ("Turbine wheel", lambda V: V[:, 0] > -20.0)],
    "stator": [("Unit stator blades", ALL), ("Stator", ALL)], "stator blades": [("Stator", lambda V: (V[:, 1] < -14.0) & (np.hypot(V[:, 1], V[:, 2]) > 21.5))],
    "one-way clutch": [("Rollers", lambda V: V[:, 0] < -6.2), ("Roller springs", lambda V: V[:, 0] < -4.2)], "stator support": [("Unit support", _front), ("Stator post", lambda V: V[:, 2] > -14)],
    "lock-up clutch": [("Lock-up plate", lambda V: (V[:, 1] < 6.0) & (V[:, 2] > 10.0))], "guide vanes": [("Guide vanes", lambda V: V[:, 2] > -56.0)], "guide vanes and their stand": [("Guide vanes", ALL)], "oil": [("Oil", ALL)],
    "output shaft": [("Output shaft", lambda V: V[:, 0] > 60.0)], "engine crank": [("Crank", ALL), ("Pump crank", ALL), ("Flywheel", ALL)],
    "plate clutch": [("Flywheel", lambda V: (V[:, 0] > -35.0) & (np.hypot(V[:, 1], V[:, 2]) > 43.0) & (V[:, 1] < 20.0)), ("Clutch cover", _front), ("Pressure plate", lambda V: (V[:, 0] > 8.0) & (V[:, 1] < 0.0))], "clutch disc": [("Clutch disc", ALL)], "pressure plate": [("Pressure plate", ALL)],
    "wheels": [("Axle wheels", _near)], "torque bars": _bars, "input bar": [("Bar in", ALL), ("Head in", ALL)], "output bar": [("Bar out", ALL), ("Head out", ALL)], "stator share": [("Bar stator", ALL), ("Head stator", ALL)],
    "dials": [("Dial pair", _dial), ("Dial one", _dial)], "speed dial": [("Face speed", ALL)], "engine dial": [("Face rev left", ALL)], "turbine dial": [("Face rev right", ALL)], "ratio dial": [("Face ratio", ALL)],
    "fuel bar": [("Fuel gauge", lambda V: V[:, 2] > 19.0)], "oil arrows": [],
}


def inside(V, keep):
    """The points (metres, in the part's own frame) that a group takes: its rule reads units."""
    return V[keep(V / K)]


def cut_away(st, name, W):
    """Of a part's world points, those the picture shows: a whole wheel in the section is seen where the saw opened it, from the cut
    to SAWN behind it (its far side stands behind its own shell from every side of the cut)."""
    return W[(W[:, 1] > G.CUT_BLADES * K) & (W[:, 1] < SAWN * K)] if name in CLIPPED else W


# a subject's own other parts, which cannot stand in its way: a wheel's shell, a dial's rim and needle, the stator's shroud. They add
# no points, so the share is still that of the blades and of the face; anybody else's part in front counts against it.
_DIAL = ("Dial one", "Dial pair")
OWN = {"pump": ("Pump shell",), "turbine": ("Turbine shell",), "both wheels": ("Pump shell", "Turbine shell"), "stator": ("Stator shroud whole",),
       "engine dial": (*_DIAL, "Needle left"), "ratio dial": (*_DIAL, "Needle left"), "turbine dial": (*_DIAL, "Needle right"), "speed dial": (*_DIAL, "Needle right")}


def group(st, name):
    return GROUPS[name]


@functools.lru_cache(maxsize=None)
def _own(name):
    return [(obj, inside(G.verts(obj), keep)) for obj, keep in GROUPS[name]]


def group_points(st, name, P=None) -> np.ndarray:
    if name == "oil arrows":
        return arrow_points(st)
    P = P or pose(st)
    out = [cut_away(st, o, V @ P[o][:3, :3].T + P[o][:3, 3]) for o, V in _own(name) if o in P]
    return np.concatenate(out) if out else np.zeros((0, 3))


# subject: {station: (object, its axis in its own frame, the middle of its face and a point on its rim to follow, in units)}
_x = (1, 0, 0)
TURNS = {
    "pump": {"unit": ("Pump blades", _x, (8.0, 0, 0), (8.0, 0.0, 53.0)), "pair": ("Pump wheel", _x, (1.0, 0, 0), (1.0, 0.0, 56.0))},
    "turbine": {"unit": ("Turbine blades", _x, (-8.0, 0, 0), (-8.0, 0.0, 53.0)), "pair": ("Turbine wheel", _x, (-1.0, 0, 0), (-1.0, 0.0, 56.0))},
    "stator": {"unit": ("Unit stator blades", _x, (0, 0, 0), (0, 0.0, 28.0)), "pair": ("Stator", _x, (-7.0, 0, 0), (-6.0, 0.0, 28.0))},
    "engine crank": {"unit": ("Crank", _x, (-60.0, 0, 0), (-90.0, 0, 26.0)), "pair": ("Pump crank", _x, (90.0, 0, 0), (110.0, 0, 26.0)), "drive": ("Flywheel", _x, (-22.0, 0, 0), (-30.0, 0, 45.0))},
    "wheels": {"drive": ("Axle wheels", (0, 1, 0), (0, -54.0, 0), (0, -54.0, 40.0))},
}
SPIN_KEY = {"pump": "spin", "turbine": "spin_t", "stator": "spin_s", "wheels": "spin_c"}


def true_rate(a, b, name, fps):
    """The turn the pose is asked for, in degrees a second about the part's own axis."""
    key = SPIN_KEY.get(name) or ("spin_d" if a["set"] == "drive" else "spin")
    return (b[key] - a[key]) * fps


# ---------------------------------------------------------------- what sits on what

ANCHORS = ("bench",)
JOINTS = [dict(a=a, b=b) for a, b in [
    ("crank_stand", "bench"), ("crank", "crank_stand"), ("flexplate", "crank"), ("flexplate_bolts", "flexplate"), ("cover", "flexplate"), ("pump_shell", "cover"), ("pump", "pump_shell"), ("unit_stand", "bench"),
    ("support", "unit_stand"), ("output_shaft", "unit_stand"), ("lockup", "turbine"), ("one_way_clutch", "support"), ("stator", "one_way_clutch"), ("washers", "stator"),
    ("oil", "pump_shell"), ("pump_stand", "bench"), ("pump", "pump_stand"), ("crank", "pump"), ("turbine_stand", "bench"), ("turbine", "turbine_stand"), ("propeller", "turbine"), ("steam_turbine", "pump"), ("guide_vanes", "bench"), ("support", "bench"),
    ("flywheel_stand", "bench"), ("flywheel", "flywheel_stand"), ("clutch_cover", "flywheel"), ("pressure_plate", "clutch_cover"), ("clutch_disc", "drive_shaft"), ("drive_shaft", "bevel_box"), ("bevel_box", "bench"),
    ("wheels", "bevel_box"), ("brake_shoe", "brake_frame"), ("brake_frame", "bench"), ("bar_rack", "bench"), ("bars", "bar_rack"), ("dials", "bench"), ("fuel", "bench")]]
UNIT_JOINTS = [dict(a="turbine", b="output_shaft")]
# pairs whose surfaces may cross: welded blades and shells, the oil on its walls, a spring on its roller, an axle through a wall, a ram in its cylinder
SEATS = {frozenset(p) for p in [
    ("pump", "pump_shell"), ("oil", "pump_shell"), ("oil", "turbine"), ("oil", "pump"), ("oil", "stator"), ("oil", "one_way_clutch"), ("oil", "washers"), ("stator", "one_way_clutch"),
    ("cover", "pump_shell"), ("bevel_box", "wheels"), ("brake_frame", "brake_shoe")]}


def joints(st) -> list:
    """The unit's and the pulled-apart pair's supports differ: only the seats of the set in the picture are asked for."""
    own = {"unit": ("pump_stand", "turbine_stand", "propeller", "steam_turbine"), "pair": ("unit_stand", "pump_shell"), "drive": ("propeller", "steam_turbine")}[st["set"]]
    drop = {("support", "bench"), ("crank", "pump")} if st["set"] == "unit" else {("crank", "crank_stand"), ("one_way_clutch", "support")} if st["set"] == "drive" else set()
    out = [j for j in JOINTS if j["a"] not in own and j["b"] not in own and (j["a"], j["b"]) not in drop]
    return out + (UNIT_JOINTS if st["set"] == "unit" else [])
