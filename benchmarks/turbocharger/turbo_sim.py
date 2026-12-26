"""EP.76. Where every part is at a timeline state, and what the picture is about: matrices, groups, marks in the air, seats. Pure numpy.

The wheels, the shaft and the crank are drawn in slow motion (WHEEL_STEP a film frame): at 200,000 rpm a wheel turns 139 times between
two frames of a 24 frame film. The crank of the hook's second shot turns at exactly a 25th of the drawn wheel's pace."""

from __future__ import annotations

import functools
import math

import numpy as np

from . import turbo_geom as G

FPS = 24
WHEEL_STEP = 24.0  # degrees a film frame, about (the timeline rounds it so that the film's turns are whole): the shutter smears a blade over
# nine of the 33 degrees between two, so it streaks and still reads as a blade; at 40 the turbine was one glowing lump
RATIO = 25.0  # 200,000 rpm over a typical engine's 8,000 (Garrett)

ease = lambda x: (lambda u: u * u * (3 - 2 * u))(max(0.0, min(1.0, x)))  # noqa: E731


def mat(t=(0, 0, 0), R=None):
    m = np.eye(4)
    if R is not None:
        m[:3, :3] = R
    m[:3, 3] = t
    return m


# ---------------------------------------------------------------- the engine


def crank_slider(phi):
    """(the crank pin, the piston pin) in the engine's millimetres; phi 0 is top dead centre."""
    x, z = G.THROW * math.sin(phi), G.CRANK_Z + G.THROW * math.cos(phi)
    return (x, z), z + math.sqrt(G.ROD ** 2 - x * x)


def crown(phi):
    return crank_slider(phi)[1] + 29.8


OPEN_SIDE = ("turbine_wheel", "compressor_wheel", "turbine_housing", "wastegate", "actuator_rod")  # taken off in D9, to look at the shield behind them


def pose(st) -> dict:
    """{object: 4 x 4 world matrix} of what is shown (metres)."""
    a = math.radians(st["spin"])
    turn = G.rot("x", a)
    k = G.MM * G.SCALE
    out = {}

    def put(name, p=(0, 0, 0), R=None):
        base = G.STATIONS.get(G.parts()[name][1], (0, 0, 0))
        out[name] = mat((np.asarray(base, float) + p) * k, R)

    for name, (_, _, part, _) in G.parts().items():
        if part == "coke" or (st["open_side"] and part in OPEN_SIDE):
            continue
        put(name)
    for name in ("Compressor wheel", "Turbine wheel"):
        if name in out:
            put(name, R=turn)
    put("Slice shaft", R=G.rot("y", math.radians(st["shaft"])))
    if st["baked"] > 0.02:
        for name in ("Coke inner", "Coke outer"):
            put(name)
            out[name][1, 3] += (1 - ease(st["baked"])) * 1.4 * k  # (the crust comes up through the oil's face as it forms)
    # the wastegate and its rod
    px, pz = G.PIVOT
    f = math.radians(st["flap"])
    if "Wastegate" in out:
        put("Wastegate", (px, 0, pz), G.rot("y", -f))
    e = np.array([px - G.LEVER * math.cos(f), pz - G.LEVER * math.sin(f)])
    lean = math.atan2(G.CAN_X - e[0], 134.0 - e[1])
    if "Actuator rod" in out:
        put("Actuator rod", (e[0], 0, e[1]), G.rot("y", lean))
    # the engine
    phi = math.radians(st["crank"])
    (cx, cz), pin = crank_slider(phi)
    put("Crank", (0, 0, G.CRANK_Z), G.rot("y", phi))
    jar = 0.08 * math.sin(2.1 * st["frame"]) if st["knock"] > 0.5 else 0.0
    put("Piston", (jar, 0, pin))
    put("Rod", (jar, 0, pin), G.rot("y", math.atan2(jar - cx, pin - cz)))
    for name, s, lift in (("Intake valve", -1, st["inlet"]), ("Exhaust valve", 1, st["outlet"])):
        put(name, (s * 19.0, 0, G.HEAD_Z - 1.2 - 8.5 * lift))
    for name, s in (("Intake spring", -1), ("Exhaust spring", 1)):
        put(name, (s * 19.0, 0, G.HEAD_Z + 62.0))
    return out


# ---------------------------------------------------------------- the marks: arrows on their paths, motes in the cylinder

HOT, WARM, COOL, AIR = (0.95, 0.115, 0.010), (0.95, 0.24, 0.035), (0.20, 0.42, 0.72), (0.58, 0.72, 0.84)
_t = G.TURBINE
_c = G.COMPRESSOR


def _turbo(points):
    return ("turbo", G.curve(points, 14))


PATHS = {
    # exhaust: round the scroll, in between the blades (hidden there), out along the shaft
    "scroll top": _turbo([(_t["xm"], 46, _t["rv"]), (_t["xm"], 20, _t["rv"] + 1), (_t["xm"], 4, _t["rv"]), (_t["xm"], -3, 38), (_t["xm"], -4, 27)]),
    "scroll low": _turbo([(_t["xm"], 34, -38), (_t["xm"], 16, -46), (_t["xm"], 3, -46), (_t["xm"], -3, -36), (_t["xm"], -4, -27)]),
    "tail": _turbo([(60, -4, 9), (76, -4, 9.5), (112, -4, 12)]),
    "tail low": _turbo([(60, -4, -9), (76, -4, -9.5), (112, -4, -12)]),
    "bypass": _turbo([(_t["xm"], 40, _t["rv"]), (_t["xm"], 14, _t["rv"]), (_t["xm"] + 4, -1, _t["rv"]), (48, -3, _t["rv"] - 0.5), (62, -5, 41), (84, -6, 38), (112, -6, 40)]),
    # air: in along the shaft, out through the narrow gap into the other scroll
    "breath": _turbo([(-122, -6, 5), (-96, -5, 4), (-64, -4, 3)]),
    "breath low": _turbo([(-122, -6, -9), (-96, -5, -8), (-64, -4, -6)]),
    "breath top": _turbo([(-120, -7, 16), (-96, -6, 13), (-64, -4, 11)]),
    "packed top": _turbo([(-_c["xm"], -3, 28), (-_c["xm"], -3, 38), (-_c["xm"] - 2, 2, 50), (-_c["xm"], 22, 51), (-_c["xm"], 60, 50)]),
    "packed low": _turbo([(-_c["xm"], -3, -28), (-_c["xm"], -3, -38), (-_c["xm"] - 1, 2, -49), (-_c["xm"], 18, -46), (-_c["xm"], 36, -36)]),
    "jacket": _turbo([(16, 0.5, 17.5), (6, -0.8, 17.5), (-11, -0.8, 17.5)]),
    "jacket low": _turbo([(-11, -0.8, -17), (0, -0.8, -17.5), (16, -0.8, -17.5)]),
    "glare": _turbo([(78, -2, 8), (56, -2, 8), (28, -2, 8)]), "glare low": _turbo([(78, -2, -10), (56, -2, -10), (28, -2, -10)]), "glare top": _turbo([(78, 0, 23), (56, 0, 23), (28, 0, 23)]),
    "intake": ("engine", np.concatenate([[(-262, 0, G.HEAD_Z + 52.6), (-240, 0, G.HEAD_Z + 52.6)], G.RUNNER[::-1], G.PORTS[-1][::-1][1:-1]]) + (0, -1.0, 0)),
    "exhaust": ("engine", np.concatenate([G.PORTS[1][1:], G.arc_path([(62, 0, G.HEAD_Z + 36.7), (118, 0, G.HEAD_Z + 52), (240, 0, G.HEAD_Z + 52)], 50.0, 8)[1:]]) + (0, -1.0, 0)),
    "in pipe": ("cooler", G.curve([(-(G.CORE["x"] + 104), 23, 332), (-(G.CORE["x"] + 97), 23, 290), (-(G.CORE["x"] + 91), 23, 252)], 14)),
    "out pipe": ("cooler", G.curve([(G.CORE["x"] + 91, 23, 252), (G.CORE["x"] + 97, 23, 290), (G.CORE["x"] + 104, 23, 332)], 14)),
}
for _i in G.OPEN_TUBES:
    PATHS[f"tube {_i}"] = ("cooler", np.array([(x, 27.0, G._tz(_i)) for x in np.linspace(-G.CORE["x"] + 1, G.CORE["x"] - 1, 30)]))


@functools.lru_cache(maxsize=None)
def _length(name):
    P = PATHS[name][1]
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    return P, s


def along(name, q):
    """(point, direction) at a share q of a path (mm in its station)."""
    P, s = _length(name)
    d = np.clip(q, 0, 1) * s[-1]
    p = np.array([np.interp(d, s, P[:, i]) for i in range(3)])
    e = 0.02 * s[-1]
    b = np.array([np.interp(min(s[-1], d + e), s, P[:, i]) for i in range(3)])
    a = np.array([np.interp(max(0, d - e), s, P[:, i]) for i in range(3)])
    return p, (b - a) / max(np.linalg.norm(b - a), 1e-9)


ARROWS = 44


def arrows(st) -> list:
    """[(4 x 4 matrix, colour)] of the arrows in the air: each flow is (path, spacing in mm, size, speed in mm a frame, first and last
    colour, how far it has come: 0..1)."""
    out = []
    eye = np.asarray(st["cam"]["loc"], float)
    k = G.MM * G.SCALE
    for path, gap, size, speed, c0, c1, reach in st["flows"]:
        station, _ = PATHS[path]
        total = _length(path)[1][-1]
        n = max(1, int(total / gap))
        for i in range(n):
            q = ((i * gap + speed * st["clock"]) % (n * gap)) / (n * gap)
            if q > reach:
                continue
            p, d = along(path, q)
            w = (np.asarray(G.STATIONS[station]) + p) * k
            view = eye - w
            up = np.cross(d, view)
            if np.linalg.norm(up) < 1e-6:
                continue
            up /= np.linalg.norm(up)
            face = np.cross(up, d)  # toward the lens
            s = size * k / 1.0 * ease(min(q, 1 - q, max(reach - q, 0) + (1e9 if reach >= 1 else 0)) * total / 9.0)
            if s < 0.12 * size * k:
                continue
            m = np.eye(4)
            m[:3, :3] = np.stack([d, -face, up], 1) * s
            m[:3, 3] = w
            out.append((m, tuple(a + (b - a) * q for a, b in zip(c0, c1))))
    return out[:ARROWS]


MOTES = 520


@functools.lru_cache(maxsize=None)
def _seeds():
    g = np.random.default_rng(76)
    r = 40.0 * np.sqrt(g.random(MOTES))
    a = g.random(MOTES) * math.pi
    return r * np.cos(a), np.maximum(r * np.sin(a), 0.5) - 3.0, g.random(MOTES), g.random((MOTES, 3)), g.random(MOTES)


def motes(st) -> tuple[np.ndarray, np.ndarray]:
    """(centres in the world, radii) of what fills the cylinder: st['air'] of the MOTES of air, or st['fire'] embers."""
    x, y, z, j, size = _seeds()
    top, low = G.HEAD_Z - 14.0, crown(math.radians(st["crank"])) + 3.0
    h = max(top - low, 1.0)
    f = st["clock"] / FPS
    shake = 1.0 + 3.0 * st["knock"]
    P = np.stack([x, y, low + h * z], 1) + shake * np.stack([np.sin(2 * math.pi * (1.1 * f + j[:, k]) * (1 + j[:, k])) for k in range(3)], 1) * (1.4, 0.5, 1.4)
    P[:, 2] = np.clip(P[:, 2], low, top + 8.0)
    P[:, :2] *= np.minimum(1.0, 41.5 / np.maximum(np.hypot(P[:, 0], P[:, 1]), 1e-9))[:, None]  # (inside the liner, however hard it shakes)
    n = np.arange(MOTES) / MOTES
    R = np.where(n < max(st["air"], st["fire"]), 0.40 + 0.55 * size, 0.0)
    if st["fire"] > 0:
        R = R * 0.85
    return (P + np.asarray(G.STATIONS["engine"])) * G.MM * G.SCALE, R * G.MM * G.SCALE


def spray(st) -> tuple[np.ndarray, np.ndarray]:
    """The water and alcohol: a fine mist from the nozzle down the runner."""
    g = np.random.default_rng(9)
    n = 360
    q = (g.random(n) + 0.055 * st["frame"] * (0.7 + 0.6 * g.random(n))) % 1.0
    q = q * st["mist"]
    tip = np.array([-145.6, 1.0, G.HEAD_Z + 58.0])
    d = np.array([0.93, 0.0, -0.36])
    a, r = g.random(n) * 2 * math.pi, np.sqrt(g.random(n))
    P = tip + q[:, None] * 62.0 * d + np.stack([np.zeros(n), np.abs(np.sin(a)) * r, np.cos(a) * r], 1) * (0.6 + 9.0 * q)[:, None]
    P[:, 2] += 9.5 * q ** 2 * 1.4
    R = np.where(np.arange(n) / n < min(1.0, 3 * st["mist"]), 0.30 + 0.45 * g.random(n), 0.0) if st["mist"] > 0 else np.zeros(n)
    return (P + np.asarray(G.STATIONS["engine"])) * G.MM * G.SCALE, R * G.MM * G.SCALE


# ---------------------------------------------------------------- groups: what a shot is about

ALL = lambda V: np.ones(len(V), bool)  # noqa: E731
_front = lambda V: V[:, 1] < 3.0  # noqa: E731  (the sawn faces: they carry the whole outline)
GROUPS = {
    "compressor wheel": [("Compressor wheel", ALL)], "turbine wheel": [("Turbine wheel", lambda V: V[:, 0] > 24.0)],
    "both wheels": [("Compressor wheel", ALL), ("Turbine wheel", ALL)],
    "shaft end": [("Slice shaft", lambda V: V[:, 1] < 1.0)], "crank": [("Crank", lambda V: V[:, 1] < 26.0)],
    "piston": [("Piston", lambda V: V[:, 1] < 20.0)], "cylinder": [("Barrel", lambda V: (V[:, 1] < 30) & (np.abs(V[:, 0]) < 54))],
    "intake valve": [("Intake valve", ALL)], "exhaust valve": [("Exhaust valve", ALL)], "runner": [("Runner", ALL)], "exhaust stub": [("Exhaust stub", ALL)],
    "outer film": [("Slice outer film", lambda V: V[:, 1] < 1.0)], "inner film": [("Slice inner film", lambda V: V[:, 1] < 1.0), ("Coke inner", ALL)],
    "journal bearing": [("Slice bearing", lambda V: V[:, 1] < 1.0)], "oil films": [("Oil films", lambda V: (V[:, 1] < 0.6) & (np.abs(V[:, 2]) < 8.0))],
    "coolant": [("Coolant", lambda V: V[:, 1] < 0.6)], "heat shield": [("Heat shield", ALL)],
    "actuator": [("Actuator", ALL)], "flap": [("Wastegate", lambda V: V[:, 2] < 6.0)], "wastegate": [("Wastegate", ALL)],
    "nozzle": [("Nozzle", ALL)], "compressor": [("Compressor housing", lambda V: (V[:, 1] < 30) & (V[:, 0] > -72))],
    "scroll": [("Compressor housing", lambda V: (V[:, 1] < 12) & (V[:, 2] > 30) & (V[:, 2] < 69))],
    "turbine": [("Turbine housing", lambda V: V[:, 1] < 12)],
    "turbocharger": [("Compressor housing", _front), ("Turbine housing", _front), ("Centre housing", _front)],
    "hot tank": [("Hot tank", lambda V: V[:, 0] > -140)], "cool tank": [("Cool tank", lambda V: V[:, 0] < 140)],
    "fins": [("Cooler fins", ALL)], "open tubes": [("Cooler fins", lambda V: (V[:, 2] > 150) & (V[:, 2] < 190) & (np.abs(V[:, 0]) < 56) & (V[:, 1] < 30))],
    "intercooler": [("Cooler fins", ALL), ("Hot tank", lambda V: V[:, 0] > -140), ("Cool tank", lambda V: V[:, 0] < 140)],
}


def inside(V, keep):
    """The points (metres, in the part's own frame) that a group takes: its rule reads millimetres."""
    return V[keep(V / (G.MM * G.SCALE))]


def group(st, name):
    return GROUPS[name]


@functools.lru_cache(maxsize=None)
def _own(name):
    return [(obj, inside(G.verts(obj), keep)) for obj, keep in GROUPS[name]]


def group_points(st, name, P=None) -> np.ndarray:
    P = P or pose(st)
    return np.concatenate([V @ P[o][:3, :3].T + P[o][:3, 3] for o, V in _own(name) if o in P])


# subject: (object, its axis in its own frame, the middle of its face and a point on its rim to follow, mm)
TURNS = {
    "compressor wheel": ("Compressor wheel", (1, 0, 0), (-38.0, 0, 0), (-28.0, 0.0, 25.4)),
    "turbine wheel": ("Turbine wheel", (1, 0, 0), (38.0, 0, 0), (34.0, 0.0, 22.8)),
    "shaft end": ("Slice shaft", (0, 1, 0), (0, -2.2, 0), (0, -4.0, 6.6)),
    "crank": ("Crank", (0, 1, 0), (0, 11.0, 0), (0, 11.0, 66.0)),
}


def true_rate(a, b, name, fps):
    """The turn the pose is asked for, in degrees a second about the part's own axis."""
    key = {"compressor wheel": "spin", "turbine wheel": "spin", "shaft end": "shaft", "crank": "crank"}[name]
    return (b[key] - a[key]) * fps


# ---------------------------------------------------------------- what sits on what

ANCHORS = ("bench",)
JOINTS = [dict(a=a, b=b) for a, b in [
    ("stand", "bench"), ("centre_housing", "stand"), ("turbine_housing", "centre_housing"), ("compressor_housing", "centre_housing"), ("heat_shield", "centre_housing"),
    ("coolant", "centre_housing"), ("oil", "centre_housing"), ("journal_bearing", "oil"), ("turbine_wheel", "oil"), ("compressor_wheel", "turbine_wheel"), ("oil_pipe", "centre_housing"),
    ("wastegate", "turbine_housing"), ("actuator_rod", "wastegate"), ("actuator_rod", "actuator"), ("actuator", "bracket"), ("bracket", "centre_housing"), ("hose", "actuator"), ("hose", "compressor_housing"),
    ("slice_housing", "bench"), ("slice_oil", "slice_housing"), ("slice_bearing", "slice_oil"), ("slice_shaft", "slice_oil"), ("coke", "slice_oil"),
    ("crankcase", "bench"), ("barrel", "crankcase"), ("head", "barrel"), ("intake_valve", "head"), ("exhaust_valve", "head"), ("piston", "barrel"), ("rod", "piston"), ("crank", "rod"), ("crank", "crankcase"),
    ("runner", "head"), ("exhaust_stub", "head"), ("nozzle", "runner"),
    ("hot_tank", "bench"), ("cool_tank", "bench"), ("cooler_tubes", "hot_tank"), ("cooler_tubes", "cool_tank"), ("cooler_fins", "cooler_tubes")]]
# pairs whose surfaces may cross: a liquid in its passage, a pin in its hole, a press fit, a bolted flange, a pipe let into a wall
SEATS = {frozenset(p) for p in [
    ("compressor_wheel", "turbine_wheel"), ("oil", "centre_housing"), ("oil", "journal_bearing"), ("oil", "stand"), ("coolant", "centre_housing"), ("wastegate", "turbine_housing"), ("actuator_rod", "bracket"),
    ("actuator_rod", "actuator"), ("bracket", "centre_housing"), ("slice_oil", "slice_housing"), ("slice_oil", "coke"), ("coke", "slice_housing"), ("coke", "slice_bearing"), ("intake_valve", "head"), ("exhaust_valve", "head"),
    ("runner", "head"), ("exhaust_stub", "head"), ("nozzle", "runner"), ("piston", "rod")]}


def joints(st) -> list:
    return JOINTS
