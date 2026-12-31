"""EP.83. Where every part is at a timeline state, and what the picture is about: matrices, groups, seats. Pure numpy.

Nothing here simulates anything: slides, turns, needles and arrows are closed forms of time (starter_pinion_timeline). What hangs together
is worked out from the parts themselves: the lever's angle and the plunger's place from the collar's, the contact bridge from the plunger,
the drive's turn on the shaft from the helix (twist), the planets from the sun (6 : 1), the rollers from their pockets.

What is shown is the shot's own list, starter_pinion_timeline.MANIFEST, and nothing else: pose() places exactly those names."""

from __future__ import annotations

import functools
import math

import numpy as np

from . import starter_pinion_car as C
from . import starter_pinion_geom as G

FPS = 24
K = G.K
STEP_SHARE = 0.25  # of a tooth's spacing: the most a toothed wheel is drawn turning in a frame
RING_STEP = 0.246 * G.PITCH2  # degrees a frame the big ring turns in the cutaway's slow motion (the plan's S = 55)
SLOW = 55.0
CRANK_RPM = 150.0

ease = lambda x: (lambda u: u * u * (3 - 2 * u))(max(0.0, min(1.0, x)))  # noqa: E731


def mat(t=(0, 0, 0), R=None):
    m = np.eye(4)
    if R is not None:
        m[:3, :3] = R
    m[:3, 3] = t
    return m


rx = lambda d: G.rot("x", math.radians(d))  # noqa: E731

# ---------------------------------------------------------------- the places

CAR_AT = np.array(C.AT)  # the driveway stands apart from the workshop (metres)
REAL = 1.0 / G.SCALE  # the same meshes at their real size
_tilt = mat((0, *(np.array(G.starter_at()) * K)), rx(-G.CRANK_FRONT))  # the starter hung on an engine


def _scaled(at, s):
    return mat(at, np.eye(3) * s)


ENGINE_FRAME = {"engine": mat((0.0, -G.starter_at()[0] * K, G.ENGINE_Z * K)), "car": _scaled(CAR_AT + C.ENGINE_AT, REAL)}
UNIT_FRAME = {"unit": mat((0, 0, G.AXIS * K)), "clutch": mat((0, 0, G.AXIS * K), G.rot("z", -math.pi / 2)), "switch": mat((0, 0, 68.0 * K)), **{k: E @ _tilt for k, E in ENGINE_FRAME.items()}}


def world(set_, p=(0, 0, 0)):
    """A point p (part millimetres, upright axes) from the middle of a set's starter shaft, in metres."""
    U = UNIT_FRAME[set_]
    return U[:3, 3] + np.asarray(p, float) * unit_of(set_)


def unit_of(set_):
    """Metres a part's millimetre takes in a set."""
    return K * (REAL if set_ == "car" else 1.0)


# ---------------------------------------------------------------- what hangs together


def lever_deg(tc):
    """The lever's angle (degrees) with the collar tc mm along."""
    return math.degrees(math.asin((tc - G.FULL / 2) / G.ARM_UP))


def spool_x(tc):
    """Where the plunger's spool stands (mm)."""
    return G.PIVOT[0] - G.ARM_DOWN * math.sin(math.radians(lever_deg(tc)))


def bridge_x(tc):
    """The contact bridge's right face: at rest until the plunger meets the rod on its way in."""
    return min(G.BRIDGE_X, spool_x(tc) - 64.6 - G.LIFT - (G.ROD_X - G.BRIDGE_X))


CLOSED = bridge_x(G.FULL)


def contact(tc):
    """Whether the bridge lies on the two bolts."""
    return bridge_x(tc) - G.BRIDGE_T - G.HEADS_X < 0.08


def ring_of(pin):
    """The ring's turn when it is in mesh with the little gear (degrees, the other way round)."""
    return -pin / (G.Z2 / G.Z1)


def spring_long(st):
    return G.SPRING_LEN - (st["tc"] - st["tp"])


def return_long(st):
    return spool_x(st["tc"]) - 8.0 + 107.02 - 2 * G.LIFT


def bridge_long(st):
    return bridge_x(st["tc"]) - G.BRIDGE_T + 199.0 - 2 * G.LIFT


# the meshes whose shape follows the state: object: (its numbers, the mesh from them)
SHAPES = {
    "Meshing spring": (lambda s: (round(spring_long(s), 4),), G.meshing_spring),
    "Return spring": (lambda s: (round(return_long(s), 4),), G.return_spring),
    "Bridge spring": (lambda s: (round(bridge_long(s), 4),), G.bridge_spring),
    "Clutch open": (lambda s: (round(s["shell"] % 60.0, 4),), G.shell_open),
    "Roller springs": (lambda s: (round(s["free"], 3),), G.roller_springs), "Slice springs": (lambda s: (round(s["free"], 3),), G.slice_springs),
    "Tooth marks": (lambda s: (round(s["n_pin"], 3),), G.tooth_marks), "Teeth count": (lambda s: (round(s["n_ring"], 3), round(s["n_pin"], 3)), lambda n, m: G.tick_marks(G.Z2, n, G.Z1, m)),
    "Turns count": (lambda s: (round(s["turns"], 3),), lambda n: G.tick_marks(100, n)), "Trial marks": (lambda s: (round(s["trial"], 3),), G.trial_marks), "Ratio marks": (lambda s: (round(s["n_ratio"], 3),), G.ratio_marks),
    "Dimension": (lambda s: (round(s["dim"], 3),), G.dimension),
    "Drive arrows": (lambda s: (round(s["flow"] % 1.0, 4), *(round(v, 4) for v in s["drive"])), lambda p, a, b: G.chevrons(G.DRIVE_WAY, 15.0, 7.5, p, a, b)),
    "Back arrows": (lambda s: (round(s["flow"] % 1.0, 4), *(round(v, 4) for v in s["back"])), lambda p, a, b: G.chevrons(G.BACK_WAY, 15.0, 8.0, p, a, b)),
    "Current in": (lambda s: (round(s["flow"] % 1.0, 4), round(s["amps_in"], 4)), lambda p, b: G.chevrons(G.CURRENT_IN, 11.0, 5.4, p, 0.0, b)),
    "Current over": (lambda s: (round(s["flow"] % 1.0, 4), round(s["amps"], 4), s["over"]), lambda p, b, near: G.chevrons(G.CURRENT_FACE, 9.0, 4.8, p, 0.0, b, face=(-0.707, -0.707, 0.0)) if near else G.chevrons(G.CURRENT_OVER, 9.0, 4.8, p, 0.0, b)),
    "Current up": (lambda s: (round(s["flow"] % 1.0, 4), round(s["amps"], 4)), lambda p, b: G.chevrons(G.CURRENT_UP, 11.0, 5.4, p, 0.0, b)),
    "Wire current": (lambda s: (round(s["flow"] % 1.0, 4), round(s["amps"], 4)), lambda p, b: G.chevrons(G.WIRE_WAY, 9.0, 4.6, p, 0.0, b)),
    "Turn arc": (lambda s: (round(s["arc"], 4),), lambda v: G.arc_arrow(18.6, 62.0, 62.0 - 124.0 * v, 3.0, 0.0)),
    "Ring arc": (lambda s: (round(s["arc"], 4),), lambda v: G.arc_arrow(126.0, 180.0 - 21.0, 180.0 - 21.0 + 42.0 * v, 5.4, 0.0)),
    "Slice torque": (lambda s: (round(s["arc"], 4),), lambda v: G.arc_arrow(22.4, 40.0, 40.0 - 96.0 * v, 2.8, 0.0)),
    "Slice back": (lambda s: (round(s["arc"], 4),), lambda v: G.arc_arrow(8.6, 150.0, 150.0 - 250.0 * v, 1.8, 0.0)),
}


@functools.lru_cache(maxsize=512)
def _shape(name, args):
    m = SHAPES[name][1](*args)
    return np.asarray(m[0], float) * K


def points_of(st, name) -> np.ndarray:
    """An object's own points as they stand in this state (metres of the bench, its own frame)."""
    if name in C.parts():
        return C.verts(name)
    return _shape(name, SHAPES[name][0](st)) if name in SHAPES else G.verts(name)


# ---------------------------------------------------------------- the pose

ENGINE_OWN = ("Engine", "Engine plate", "Engine stand", "Gearbox")


def shown(st) -> list:
    """What is in the picture: the shot's own list."""
    return sorted(st["parts"])


def unit_moves(st) -> dict:
    """{object: (place in mm, rotation)} of everything that moves in the unit's frame."""
    tp, tc = st["tp"], st["tc"]
    pin, shell, shaft, ring = (rx(st[k]) for k in ("pin", "shell", "shaft", "ring"))
    crank = (0.0, 0.0, G.CENTRE)
    wheel = rx(st["ring"] + G.PITCH2 / 2)
    out = {
        "Pinion": ((tp, 0, 0), pin), "Pinion blur": ((tp, 0, 0), pin), "Ring gear": (crank, wheel), "Ring blur": (crank, wheel), "Flywheel": (crank, ring), "Crank": (crank, ring),
        "Output shaft": ((0, 0, 0), shaft), "Stop ring": ((0, 0, 0), shaft), "Clutch shell": ((tp, 0, 0), shell), "Clutch open": ((tp, 0, 0), None), "Roller springs": ((tp, 0, 0), shell), "Sleeve clip": ((tp, 0, 0), shell),
        "Collar": ((tc, 0, 0), None), "Meshing spring": ((G.COLLAR[1] + tc + G.LIFT, 0, 0), shell), "Lever": ((G.PIVOT[0], 0, G.PIVOT[1]), G.rot("y", math.radians(lever_deg(tc)))),
        "Plunger": ((spool_x(tc), 0, G.SOL_Z), None), "Return spring": ((-107.02 + G.LIFT, 0, G.SOL_Z), None), "Contact rod": ((bridge_x(tc), 0, G.SOL_Z), None), "Bridge spring": ((-199.0 + G.LIFT, 0, G.SOL_Z), None),
        **{n: ((0, 0, 0), rx(st["arm"] + 15.0)) for n in ("Armature", "Armature copper", "Commutator", "Armature blur", "Sun shaft")},
        "Tooth marks": ((tp, 0, 0), pin), "Slice springs": ((0, 0, 0), shell), "Shell slice": ((0, 0, 0), shell), "Race slice": ((0, 0, 0), pin), "Dimension": ((0, 0, 0), None),
        "Ratio ring": ((G.FACE[1] + G.FULL + 0.6, 0, 0), None), "Ratio marks": ((G.FACE[1] + G.FULL + 0.6, 0, 0), None), "Turn arc": ((G.FACE[1] + tp + 1.0, 0, 0), None), "Ring arc": ((13.6, 0, G.CENTRE), None),
        "Slice torque": ((G.SLICE[1] + 0.6, 0, 0), None), "Slice back": ((G.SLICE[1] + 1.4, 0, 0), None),
    }
    for k in range(3):
        a = math.radians(120.0 * k - st["shaft"])
        at = (0.0, G.R_PLANET * math.sin(a), G.R_PLANET * math.cos(a))
        own = rx(st["shaft"] * (1 - G.ZA / G.ZP))
        out[f"Planet {k + 1}"] = out[f"Planet blur {k + 1}"] = (at, own)
    roll = rx(-(st["pin"] - st["shell"]) * G.R_IN / G.R_ROLL)
    for k in range(G.N_ROLL):
        at = G.roller_at(k, st["free"], st["shell"])
        out[f"Roller {k + 1}"], out[f"Slice roller {k + 1}"] = ((tp, *at), roll), ((0, *at), roll)
    out["Switch rotor"] = ((0, 0, 0), G.rot("y", math.radians(st["key_deg"])))
    return out


def pose(st) -> dict:
    """{object: 4 x 4 world matrix} of what is shown (metres): the shot's list and nothing else."""
    set_, out = st["set"], {}
    U, E = UNIT_FRAME[set_], ENGINE_FRAME.get(set_)
    if set_ == "car":  # (the engine hangs in the car's frame, and rocks with it)
        body = C.body_matrix(st) @ mat(-CAR_AT)
        U, E = body @ U, body @ E
    moves = unit_moves(st)
    props = {k: m for prop in st["props"] for k, m in _instrument(set_, prop, st).items()}
    for name in shown(st):
        if name in C.parts():
            out[name] = C.pose(name, st)
        elif name == "Bench":
            out[name] = mat()
        elif name in ENGINE_OWN:
            out[name] = E.copy()
        elif name in props:
            out[name] = props[name]
        elif name in PROP_NAMES:
            raise ValueError(f"{st['segment']} declares {name} and does not place it")
        elif name in ("Small torque", "Big load"):
            at, s = st["push"][name]
            out[name] = E @ mat(np.asarray(at) * K, (G.rot("z", math.radians(-14.0)) @ G.rot("y", math.pi) if name == "Big load" else np.eye(3)) @ np.diag([1.0, 1.0, max(s, 0.02)]))  # (the load points down, turned a little so that its side is seen)
        else:
            t, R = moves.get(name, ((0, 0, 0), None))
            out[name] = U @ mat(np.asarray(t, float) * K, R)
    return out


MARKS = ("Drive arrows", "Back arrows", "Current in", "Current over", "Current up", "Wire current", "Dimension", "Tooth marks", "Ratio ring", "Ratio marks", "Turn arc", "Ring arc", "Small torque", "Big load", "Slice torque", "Slice back")
INSTRUMENTS = {  # what an instrument is made of: case, face, what moves on it, post, foot, the arm it may hang on
    "rpm": ("Dial case", "RPM face", "RPM needle", "Dial post", "Dial foot", "Dial arm"), "idle": ("Gauge case", "Idle face", "Gauge needle", "Gauge post", "Gauge foot", "Gauge arm"), "ratio": ("Gauge case", "Ratio face", "Gauge needle", "Gauge post", "Gauge foot", "Gauge arm"),
    "teeth": ("Gauge case", "Teeth face", "Teeth count", "Gauge post", "Gauge foot", "Gauge arm"), "turns": ("Gauge case", "Turns face", "Turns count", "Gauge post", "Gauge foot", "Gauge arm"), "trials": ("Trial board", None, "Trial marks", "Board post", "Board foot", "Board arm"),
}
PROP_NAMES = {n for v in INSTRUMENTS.values() for n in v if n}


def _instrument(set_, prop, st) -> dict:
    """The matrices of an instrument whose face stands at (x, y, z) mm of its set, turned to the lens, `size` times its drawn size. It stands
    on its own post, or hangs on an arm toward `side` (-1 left, 1 right) that is `reach` mm long and ends at a post out of the picture."""
    kind, x, y, z, turn, size, side, reach = prop
    case, face, hand, post, foot, arm = INSTRUMENTS[kind]
    k = unit_of(set_)
    Z = G.rot("z", math.radians(turn))
    c = world(set_, (x, y, z))
    S = np.eye(3) * size * (k / K)
    out = {case: mat(c, Z @ S), hand: mat(c, Z @ S @ G.rot("y", G.dial_angle(st[kind])) if kind in ("rpm", "idle", "ratio") else Z @ S)}
    if face:
        out[face] = mat(c, Z @ S)
    wide, low = (41.0, 9.0) if kind == "trials" else (G.DIAL_R - 0.8, G.DIAL_R + 1.2)
    thick = size * k / K
    if side:
        at = c + Z @ np.array([side * wide * size * k, 0.0, 0.0])
        out[arm] = mat(at, Z @ G.rot("y", -side * math.pi / 2) @ np.diag([thick, thick, reach * k / K]))
        top = c + Z @ np.array([side * (wide * size + reach - 2.6 * size) * k, 0.0, 2.6 * size * k])
    else:
        top = c - np.array([0, 0, low * size * k])
    out[post] = mat(top, Z @ np.diag([thick, thick, (top[2] - 3.4 * size * k) / K]))
    out[foot] = mat((top[0], top[1], 0.0), Z @ np.diag([thick, thick, thick]))
    return out


# ---------------------------------------------------------------- groups: what a shot is about

ALL = lambda V: np.ones(len(V), bool)  # noqa: E731
_r = lambda V: np.hypot(V[:, 1], V[:, 2])  # noqa: E731
_teeth = lambda V: V[:, 0] > G.FACE[0] - 0.5  # noqa: E731
STARTER = ("Housing", "Yoke", "End cap", "Solenoid case", "Switch cap", "Pinion", "Pinion blur", "Clutch shell", "Clutch open", "Armature", "Armature blur", "Plunger")
GROUPS = {
    "car": [("Car body", ALL), ("Car wheels", ALL)],
    "starter": [(n, ALL) for n in STARTER],
    "armature": [("Armature", lambda V: V[:, 0] < -146.0), ("Armature blur", lambda V: V[:, 0] < -146.0), ("Commutator", ALL), ("Armature copper", ALL)],
    "commutator": [("Commutator", ALL), ("Armature blur", lambda V: V[:, 0] < G.COMM_X[1] + 0.1)],
    "planetary": [("Annulus whole", ALL), ("Annulus", ALL), *[(f"Planet {k}", ALL) for k in (1, 2, 3)], *[(f"Planet blur {k}", ALL) for k in (1, 2, 3)]],
    "sun": [("Sun shaft", lambda V: V[:, 0] > -142.5)], "carrier": [("Output shaft", lambda V: (V[:, 0] < -125.0))],
    "helical spline": [("Output shaft", lambda V: (V[:, 0] > G.SPLINE[0]) & (V[:, 0] < G.COLLAR[0] + 4.0) & (_r(V) > 7.0))],
    "clutch": [("Clutch open", lambda V: V[:, 0] > G.SHELL[0] - 0.5), ("Clutch shell", lambda V: V[:, 0] > G.SHELL[0] - 0.5), ("Shell slice", ALL)],
    "rollers": [(f"{w} {k}", ALL) for w in ("Roller", "Slice roller") for k in range(1, G.N_ROLL + 1)], "one roller": [("Slice roller 1", ALL)],
    "pinion": [("Pinion", _teeth), ("Pinion blur", _teeth), ("Race slice", ALL)],
    "ring gear": [("Ring gear", ALL), ("Ring blur", ALL)], "flywheel": [("Flywheel", ALL), ("Ring gear", ALL), ("Ring blur", ALL)],
    "solenoid": [("Solenoid case", ALL), ("Plunger", ALL), ("Bobbin", ALL), ("Switch cap", ALL)], "contact bridge": [("Contact rod", lambda V: _r(V) > 8.0), ("Contact bolts", lambda V: V[:, 0] > -190.0)],
    "shift lever": [("Lever", ALL)], "meshing spring": [("Meshing spring", ALL)], "return spring": [("Return spring", ALL)], "spring": [("Return spring", ALL), ("Meshing spring", ALL)],
    "rpm dial": [("Dial case", ALL)], "idle gauge": [("Gauge case", ALL)], "ratio dial": [("Gauge case", ALL)], "tooth counter": [("Gauge case", ALL)], "turns counter": [("Gauge case", ALL)], "trial counter": [("Trial board", ALL)],
    "engine block": [("Engine", ALL)], "dimension line": [("Dimension", ALL)], "ignition switch": [("Switch case", lambda V: V[:, 2] > -31.0), ("Switch contacts", ALL)], "switch bridge": [("Switch rotor", ALL)],
    "back arrows": [("Back arrows", ALL)], "drive arrows": [("Drive arrows", ALL)], "headlamp": [("Car lamps", ALL)],
    "load arrow": [("Big load", ALL)],
}
# a subject's own other parts, which cannot stand in its way (they add no points)
_CLUTCHED = ("Clutch open", "Clutch shell", "Shell slice", "Race slice", "Pinion", "Roller springs", "Slice springs", *(f"{w} {k}" for w in ("Roller", "Slice roller") for k in range(1, G.N_ROLL + 1)))
OWN = {
    "car": ("Car trim", "Car lamps", "Car mirrors", "Car arches", "Car frame", "Car glass", "Car cabin"), "headlamp": ("Car body", "Car trim", "Car glass"),
    "starter": ("Magnets", "Armature copper", "Commutator", "Annulus", "Planet 1", "Planet 2", "Planet 3", "Planet blur 1", "Planet blur 2", "Planet blur 3", "Output shaft", "Collar", "Meshing spring", "Lever", "Return spring", "Pull-in winding", "Hold-in winding", "Bobbin", "Bore tube", "Contact rod", "Contact bolts", "Motor strap", "Brushes", "Brush caps",
                "Brush plate", "Brush springs", "Front bearing", "Rear bearing", "Drive arrows", "Current in", "Current over", "Current up", "Front half", "Cable boot", "Back arrows", "Small torque", "Bridge spring", "Stop ring", "Sleeve clip", "Lever pin", *_CLUTCHED),
    "armature": ("Magnets", "Brushes", "Brush caps", "Brush springs", "Back arrows", "Drive arrows", "Current up"), "commutator": ("Brushes", "Current up", "Brush caps", "Brush springs"),
    "planetary": ("Sun shaft", "Output shaft", "Armature", "Armature blur"), "sun": ("Planet 1", "Planet 2", "Planet 3"), "carrier": ("Planet 1", "Planet 2", "Planet 3"), "clutch": _CLUTCHED, "rollers": _CLUTCHED, "one roller": _CLUTCHED,
    "pinion": ("Tooth marks", "Turn arc", "Ratio marks", "Ratio ring", "Output shaft", "Stop ring", "Race slice", "Shaft slice", "Slice back", "Dimension", "Ring gear", "Ring blur", "Back arrows", "Drive arrows"), "ring gear": ("Flywheel", "Ring arc", "Pinion", "Back arrows", "Drive arrows"), "flywheel": ("Crank", "Back arrows", "Drive arrows"),
    "solenoid": ("Pull-in winding", "Hold-in winding", "Bore tube", "Return spring", "Contact rod", "Contact bolts", "Bridge spring", "Current in", "Current over", "Current up", "Motor strap", "Lever"), "contact bridge": ("Current in", "Current over", "Current up", "Bridge spring", "Switch cap"),
    "return spring": ("Plunger", "Lever"), "spring": ("Plunger", "Clutch shell", "Collar", "Lever"), "meshing spring": ("Clutch shell", "Collar"), "shift lever": ("Lever pin", "Collar", "Plunger"), "helical spline": ("Collar", "Clutch shell", "Sleeve clip", "Meshing spring"),
    "rpm dial": ("RPM face", "RPM needle", "Dial post"), **{n: ("Idle face", "Ratio face", "Teeth face", "Turns face", "Gauge needle", "Teeth count", "Turns count", "Gauge post") for n in ("idle gauge", "ratio dial", "tooth counter", "turns counter")}, "trial counter": ("Trial marks", "Board post"),
    "engine block": ("Big load", "Small torque", "Engine plate", *STARTER), "dimension line": ("Pinion", "Ring gear"), "ignition switch": ("Switch rotor", "Wire current", "Switch wires"), "switch bridge": ("Wire current", "Switch contacts"),
}
# how much of a subject is followed: (points in the unit's own frame, mm) -> which count. Wheels far larger than the picture are followed near their mesh
_near = lambda half, top: lambda V: (np.abs(V[:, 1]) < half) & (V[:, 2] < top)  # noqa: E731
WINDOW = {"ring gear": {"B2-gears": _near(34.0, 21.0), "B3-teeth": _near(26.0, 18.5), "C1-ratio": _near(30.0, 20.0), "D1-meet": _near(26.0, 18.0), "D2-play": _near(6.0, 14.6), "D3-headon": _near(22.0, 17.5), "E3-drop": _near(24.0, 17.5), "E4-helix": _near(24.0, 18.0), "F1-fire": _near(90.0, 96.0), "J2-ring": _near(84.0, 60.0)},
          "pinion": {"D2-play": lambda V: (np.abs(V[:, 1]) < 5.0) & (V[:, 2] > 5.0)}, "flywheel": {}}


def inside(V, keep):
    """The points (metres, in the part's own frame) that a group takes: its rule reads millimetres."""
    return V[keep(V / K)]


def followed(st, name, W):
    """Of a subject's world points, those the shot follows."""
    keep = WINDOW.get(name, {}).get(st["segment"])
    if keep is None or not len(W):
        return W
    U = UNIT_FRAME[st["set"]]
    s = np.linalg.norm(U[:3, 0])
    V = (W - U[:3, 3]) @ U[:3, :3] / s**2 / K
    return W[keep(V)]


def group(st, name):
    """[(object, which of its points)] of a subject that this shot shows."""
    return [(o, keep) for o, keep in GROUPS[name] if o in st["parts"]]


def group_points(st, name, P=None) -> np.ndarray:
    P = P or pose(st)
    out = [followed(st, name, V @ P[o][:3, :3].T + P[o][:3, 3]) for o, keep in group(st, name) for V in [inside(points_of(st, o), keep)]]
    return np.concatenate(out) if out else np.zeros((0, 3))


_x = (1, 0, 0)
# subject: (object, its axis in its own frame, the middle of its face and a point on its rim to follow, in mm)
TURNS = {
    "pinion": [("Pinion", _x, (G.FACE[1], 0, 0), (G.FACE[1], 0, 13.0)), ("Race slice", _x, (G.SLICE[1], 0, 0), (G.SLICE[1], 0, 11.4))], "sun": [("Sun shaft", _x, (-168.0, 0, 0), (-168.0, 0, 5.8))],
    "carrier": [("Output shaft", _x, (-130.0, 0, 0), (-130.0, 0, 24.0))], "armature": [("Armature", _x, (-212.0, 0, 0), (-212.0, 0, 27.0))], "clutch": [("Shell slice", _x, (G.SLICE[1], 0, 0), (G.SLICE[1], 0, 24.6))],
    "one roller": [("Slice roller 1", _x, (G.SLICE[1], 0, 0), (G.SLICE[1], 0, 2.8))], "flywheel": [("Flywheel", _x, (12.0, 0, 0), (12.0, 0, 120.0))],
}
SPIN_KEY = {"Pinion": "pin", "Race slice": "pin", "Sun shaft": "arm", "Output shaft": "shaft", "Armature": "arm", "Shell slice": "shell", "Flywheel": "ring"}


def turns(st, name):
    return next((t for t in TURNS.get(name, ()) if t[0] in st["parts"]), None)


def true_rate(a, b, name, fps):
    """The turn the state asks for, in degrees a second about the part's own axis."""
    o = turns(b, name)[0]
    if o == "Slice roller 1":
        return -((b["pin"] - b["shell"]) - (a["pin"] - a["shell"])) * G.R_IN / G.R_ROLL * fps
    return (b[SPIN_KEY[o]] - a[SPIN_KEY[o]]) * fps


# ---------------------------------------------------------------- what sits on what

ANCHORS = ("bench", "ground")
JOINTS = [dict(a=a, b=b) for a, b in [
    ("stand", "bench"), ("housing", "stand"), ("housing", "fasteners"), ("fasteners", "stand"), ("motor_case", "housing"), ("magnets", "motor_case"), ("bearings", "housing"), ("bearings", "motor_case"), ("annulus", "housing"), ("brushes", "armature"), ("solenoid", "housing"), ("windings", "solenoid"),
    ("switch_cap", "solenoid"), ("terminals", "switch_cap"), ("cable", "terminals"), ("cable_post", "bench"), ("lever", "housing"), ("lever", "collar"), ("collar", "clutch"), ("mesh_spring", "collar"), ("plunger", "solenoid"), ("return_spring", "plunger"), ("bridge", "bridge_spring"), ("bridge_spring", "switch_cap"),
    ("shaft", "bearings"), ("clutch", "shaft"), ("pinion", "shaft"), ("rollers", "pinion"), ("roller_springs", "rollers"), ("armature", "bearings"), ("planets", "shaft"), ("flywheel", "stand"), ("ring_gear", "flywheel"),
    ("engine", "engine_stand"), ("engine_stand", "bench"), ("stand", "engine"), ("gearbox", "stand"), ("dials", "bench"), ("gauge", "bench"), ("board", "bench"), ("switch", "bench"), ("rotor", "switch"), ("contacts", "switch"), ("wires", "contacts")]]
# pairs whose surfaces may cross: screwed in, pressed in, cast round, potted
SEATS = {frozenset(p) for p in [
    ("fasteners", "stand"), ("fasteners", "solenoid"), ("fasteners", "housing"), ("lever", "housing"), ("terminals", "switch_cap"), ("cable", "terminals"), ("cable", "cable_post"), ("flywheel", "engine"), ("stand", "engine"), ("engine", "engine_stand"), ("wires", "contacts"), ("wires", "bench"), ("contacts", "switch"),
    ("engine", "car_frame"), ("gearbox", "car_frame"), ("gearbox", "stand"), ("wires", "switch"), ("front_half", "terminals"), *C.SEATS]}


# seats that a set does not have: on an engine the starter's flange is not on the bench's stand; the clutch's slice is held by its own
ELSEWHERE = {"engine": {("stand", "bench")}, "car": {("stand", "bench")}, "clutch": {("clutch", "shaft")}}


def joints(st) -> list:
    """The seats asked for in this picture: those of JOINTS whose two parts it shows."""
    here, not_here = {part_of(n) for n in st["parts"]}, ELSEWHERE.get(st["set"], ())
    return [j for j in (*JOINTS, *C.JOINTS) if j["a"] in here and j["b"] in here and (j["a"], j["b"]) not in not_here]


def part_of(name) -> str:
    return C.parts()[name][1] if name in C.parts() else G.parts()[name][1]


def free(st) -> tuple:
    """What may be in the air in this picture: nothing."""
    return ()
