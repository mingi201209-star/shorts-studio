"""EP.79. Where every part is at a timeline state, and what the picture is about: matrices, groups, seats. Pure numpy.

Nothing here simulates anything: the ring's index, the sleeve's travel, the needles and the warmth are closed forms of time (sync_timeline).
The wheels turn in slow motion (GEAR_STEP a film frame at most) and never by more than 0.4 of the way from one tooth to the next, so that
they do not seem to turn backward; what falls falls as slowly (FALL). Two contacts are worked out from the teeth themselves: how far the sleeve gets before its roofs meet the
ring's (`blocked_at`), and how far before they meet the gear's when no ring is there (`clash_at`)."""

from __future__ import annotations

import functools
import math

import numpy as np

from . import sync_geom as G

FPS = 24
GEAR_STEP = 4.2  # degrees a film frame at most (the teeth stand 12.41 apart); the shaft's side turns at half of it
STEP_SHARE = 0.4  # of a tooth's spacing: the most a wheel is drawn turning in a frame
K = G.MM * G.SCALE

ease = lambda x: (lambda u: u * u * (3 - 2 * u))(max(0.0, min(1.0, x)))  # noqa: E731


def mat(t=(0, 0, 0), R=None):
    m = np.eye(4)
    if R is not None:
        m[:3, :3] = R
    m[:3, 3] = t
    return m


# ---------------------------------------------------------------- where teeth meet

FULL = 22.0  # units the sleeve travels from neutral until it lies over the gear's dog teeth
APART = 26.0  # units the hub, the sleeve and the ring stand off along the shaft before the ring is on its cone
ROOFS = 0.10  # units (a quarter of a millimetre) left between two roofs that touch: their faces are twisted, and drawn in flat pieces
_slope = G.ROOF * math.radians(1.0) * G.TIP  # units a roof falls a degree


def _meets(tip, apart):
    """The sleeve's travel at which its roofs touch roofs whose tips stand at x = tip, `apart` degrees off the sleeve's own teeth."""
    return tip + _slope * apart - G.SLEEVE_X - ROOFS


def blocked_at(index: float):
    """How far the sleeve gets against a ring dragged round by `index` degrees; None when its teeth pass between the ring's."""
    apart = abs(float(G.tooth(index + G.PITCH / 2)))
    return None if apart >= G.HALF_SLEEVE + G.HALF_RING + 0.02 else _meets(G.RING_TIP, apart)


def clash_at(ahead: float):
    """How far it gets with no ring there, the gear's teeth `ahead` degrees round from where they would let it in: each roof that
    comes by throws it back up its own slope."""
    return _meets(G.DOG_TIP, abs(float(G.tooth(ahead + G.PITCH / 2))))


BLOCKED = blocked_at(G.INDEX)


# ---------------------------------------------------------------- the chips the worn ring sheds

FALL = 100.0  # units a second, every second: a chip's fall in the film's slow motion
RING_TEETH = tuple(G.PITCH / 2 + i * G.PITCH for i in range(G.TEETH))
CHIP_WAYS = (  # chip by chip: the ring's tooth it curls out of, where along it (units), how it is thrown (along the shaft, outward, up: units a second), how fast it tumbles
    (21, 1.0, (1.5, 13.0, 9.0), 310.0), (20, 2.2, (4.0, 17.0, 5.0), -260.0), (22, 0.6, (0.6, 11.0, 13.0), 420.0), (21, 2.5, (5.5, 16.0, 8.0), -350.0),
    (23, 1.4, (2.0, 12.0, 11.0), 280.0), (22, 2.4, (6.0, 18.0, 6.0), -390.0), (21, 1.2, (2.8, 14.0, 10.0), 330.0), (23, 2.0, (4.6, 15.0, 9.0), -300.0))
CHIPS = tuple(f"Chip {k + 1}" for k in range(G.CHIPS))


def chip_pose(k, st, ring):
    """(place, rotation, size) of chip k: it curls out of its tooth and goes round with the ring; from the moment it breaks off it is a rigid
    thing in the air: thrown outward, tumbling, falling. st["thrown"][k]: how far it has grown, the seconds since it broke off, and the ring's
    turn (degrees) at that moment."""
    grown, age, turn = st["thrown"][k]
    tooth, x, (along, out, up), tumble = CHIP_WAYS[k]
    R = ring if age <= 0 else G.rot("x", math.radians(turn))
    q, r = math.radians(RING_TEETH[tooth]), G.TIP + 0.55 * G.chip_radius(k) * grown
    at = R @ np.array([x, r * math.sin(q), r * math.cos(q)])
    if age > 0:
        away = np.array([0.0, at[1], at[2]]) / math.hypot(at[1], at[2])
        at = at + age * (np.array([along, 0.0, up]) + out * away) - np.array([0.0, 0.0, FALL * age * age / 2])
        R = G.rot(("y", "z", "x")[k % 3], math.radians(tumble * age)) @ R
    return at, R, max(grown, 1e-3)


# ---------------------------------------------------------------- the pose

UNIT = ("Hub", "Hub cut", "Struts", "Strut spring", "Sleeve", "Sleeve teeth", "Sleeve cut", "Sill cut", "Gear", "Gear cut", "Gear mark", "Cone", "Needles")
IN_WINDOW = ("Sleeve teeth", "Sill cut")  # only there while the sleeve's window is open
ENGRAVED = ("Gear mark",)  # only there while the gear says which one it is
OF_RING = {"single": ("Ring", "Ring cut"), "double": ("Wide ring", "Wide ring cut", "Mid ring", "Mid ring cut"), "none": ()}
SETS = {
    "unit": (*UNIT, "Shaft", "Unit stand", "Fork", "Fork rail", "Actuator", *CHIPS),
    "rig": (*UNIT, "Rig shaft", "Rig stand", "Rig output", "Disc marks", "Rig frame", "Motor", "Small disc", "Small stand", "Fork", "Fork rail", "Actuator"),
    "clutch": ("Flywheel", "Flywheel cut", "Friction disc", "Friction cut", "Pressure plate", "Plate cut", "Clutch cover", "Cover cut", "Pivot", "Spring", "Bearing", "Bearing nose", "Clutch shaft", "Clutch stand", "Feeler", "Feeler post"),
    "show": (),
}
ON_SHOW = {"single": ("Ring", "Ring stand"), "double": ("Mid ring", "Mid stand")}  # one ring by itself on two rollers


def shown(st) -> list:
    names = [*SETS[st["set"]], *(ON_SHOW[st["ring"]] if st["set"] == "show" else OF_RING[st["ring"]] if st["set"] != "clutch" else ())]
    chips = {n for n, (grown, _, _) in zip(CHIPS, st["thrown"]) if grown > 0.02}
    return [n for n in names if G.parts()[n][2] not in st["hide"] and (n not in CHIPS or n in chips) and (n not in IN_WINDOW or st["window"]) and (n not in ENGRAVED or st["engraved"])]


def pose(st) -> dict:
    """{object: 4 x 4 world matrix} of what is shown (metres)."""
    base = np.asarray(G.STATIONS[st["set"]], float)
    out = {}
    rx = lambda d: G.rot("x", math.radians(d))  # noqa: E731

    def put(name, p=(0, 0, 0), R=None):
        out[name] = mat((base + p) * K, R)

    gear, shaft = rx(st["spin"]), rx(st["spin_s"])
    ring = rx(st["spin_s"] + st["index"])
    a = -st["apart"]
    if st["set"] == "show":
        moves = {"Ring": ((0, 0, 0), shaft), "Mid ring": ((0, 0, 0), shaft)}
    elif st["set"] == "clutch":
        up = G.SPRING_SLOPE[0] + (G.SPRING_SLOPE[1] - G.SPRING_SLOPE[0]) * st["open"]
        engine, disc = rx(st["spin"]), rx(st["spin_s"])
        plate = (G.DISC_T + 2 * G.LIFT + G.GAP_IN * st["open"], 0, 0)
        moves = {"Flywheel": ((0, 0, 0), engine), "Clutch cover": ((0, 0, 0), engine), "Pivot": ((0, 0, 0), engine), "Spring": ((0, 0, 0), engine), "Pressure plate": (plate, engine), "Plate cut": (plate, None),
                 "Friction disc": ((G.LIFT, 0, 0), disc), "Friction cut": ((G.LIFT, 0, 0), None), "Clutch shaft": ((0, 0, 0), disc), "Bearing": ((G.bearing_x(up), 0, 0), None), "Bearing nose": ((G.bearing_x(up), 0, 0), None),
                 "Feeler": (G.feeler_at(st["blade"]), None)}
    else:
        t = a + st["travel"]
        ram = t + G.PUSH * st["press"]  # (the ram drives the rail on; the sleeve cannot follow, so the fork's arm bends: sync_set.reshape)
        moves = {"Hub": ((a, 0, 0), shaft), "Hub cut": ((a, 0, 0), None), "Struts": ((a, 0, 0), shaft), "Strut spring": ((a, 0, 0), shaft), "Sleeve": ((t, 0, 0), shaft), "Sleeve teeth": ((t, 0, 0), shaft), "Sleeve cut": ((t, 0, 0), None), "Sill cut": ((t, 0, 0), None),
                 "Ring": ((a, 0, 0), ring), "Wide ring": ((a, 0, 0), ring), "Ring cut": ((a, 0, 0), None), "Wide ring cut": ((a, 0, 0), None),
                 "Mid ring": ((-st["steel"], 0, 0), gear), "Mid ring cut": ((-st["steel"], 0, 0), None), "Gear": ((0, 0, 0), gear), "Cone": ((0, 0, 0), gear),
                 "Needles": ((0, 0, 0), rx((st["spin"] + st["spin_s"]) / 2)), "Shaft": ((0, 0, 0), shaft), "Rig shaft": ((0, 0, 0), shaft), "Fork": ((t, 0, 0), None), "Fork rail": ((ram, 0, 0), None),
                 "Rig output": ((0, 0, 0), gear), "Disc marks": ((0, 0, 0), gear), "Small disc": (G.SMALL_AT, None), "Small stand": (G.SMALL_AT, None)}
        for k in range(len(st["thrown"])):
            at, R, size = chip_pose(k, st, ring)
            moves[CHIPS[k]] = ((a + at[0], at[1], at[2]), R * size)
    for name in shown(st):
        put(name, *moves.get(name, ((0, 0, 0), None)))
    out["Bench"] = mat()
    for kind, x, y, z, turn, size, reach in st["props"]:
        Z = G.rot("z", math.radians(turn))
        c = np.array([x, y, z])
        S = np.eye(3) * size
        foot = c - (0, 0, G.DIAL_R * size - 0.1)
        who = {"dial": "Dial", "timer": "Timer"}[kind]
        if reach:  # (carried by an arm from its side, so that no post crosses the picture; the post stands past the picture's edge)
            way = np.sign(reach)
            put(f"{who} arm", c + Z @ np.array([way * (G.DIAL_R * size - 0.1), 0, 0]), Z @ G.rot("y", way * math.pi / 2).T @ np.diag([size, size, abs(reach) - G.DIAL_R * size + 2.0 * size]))
            foot = c + Z @ np.array([reach, 0, 0])
        top = foot[2] + G.STATIONS[st["set"]][2]
        put(who, c, Z @ S)
        put(f"{who} face", c, Z @ S)
        put(f"{who} post", foot, Z @ np.diag([size, size, top - 4.38]))
        put(f"{who} foot", (foot[0], foot[1], foot[2] - top), Z @ np.diag([size, size, 1.0]))
        if kind == "dial":
            put("Needle gear", c, Z @ S @ G.rot("y", G.dial_angle(st["left"])))
            put("Needle shaft", c, Z @ S @ G.rot("y", G.dial_angle(st["right"])))
            if st["left"] - st["right"] > 0.004:
                put("Gap band", c, Z @ S)
        else:
            put("Timer hand", c, Z @ S @ G.rot("y", G.dial_angle(st["sweep"])))
            if st["sweep"] > 0.004:
                put("Sweep", c, Z @ S)
    return out


# ---------------------------------------------------------------- groups: what a shot is about

ALL = lambda V: np.ones(len(V), bool)  # noqa: E731
_r = lambda V: np.hypot(V[:, 1], V[:, 2])  # noqa: E731
# whole wheels in a section: the picture leaves out their near upper quarter (y < 0 and above the shaft's middle)
CLIPPED = ("Hub", "Struts", "Strut spring", "Sleeve", "Sleeve teeth", "Ring", "Wide ring", "Mid ring", "Gear", "Cone", "Needles", "Flywheel", "Friction disc", "Pressure plate", "Clutch cover", "Pivot", "Spring")
SAWN = 6.0  # how deep behind the cut a wheel still counts as seen from the front
GROUPS = {
    "synchronizer": [("Hub cut", ALL), ("Sleeve", ALL), ("Sleeve cut", ALL), ("Ring cut", ALL), ("Wide ring cut", ALL), ("Gear", ALL), ("Gear cut", ALL)],
    "gear": [("Gear", ALL), ("Gear cut", ALL)], "gear number": [("Gear mark", ALL)], "hub": [("Hub cut", ALL)], "shift sleeve": [("Sleeve", ALL), ("Sleeve cut", ALL)],
    "blocker ring": [("Ring cut", ALL), ("Wide ring cut", ALL), ("Ring", lambda V: (V[:, 0] > -5.8) & (_r(V) > 38.6)), ("Wide ring", lambda V: (V[:, 0] > -5.8) & (_r(V) > 38.6))],
    "gear cone": [("Gear cut", lambda V: (V[:, 0] < 6.0) & (_r(V) < 39.0))], "dog teeth": [("Gear", lambda V: (V[:, 0] > 5.6) & (V[:, 0] < 14.1) & (_r(V) > 41.0)), ("Gear cut", lambda V: (V[:, 0] > 4.0) & (V[:, 0] < 14.1) & (_r(V) > 34.0))],
    "roof teeth": [("Ring", lambda V: (V[:, 0] > -5.8) & (_r(V) > 41.0)), ("Ring cut", lambda V: (V[:, 0] > -5.8) & (_r(V) > 30.0))],
    "intermediate ring": [("Mid ring cut", ALL)], "ram": [("Fork rail", ALL)], "shaft": [("Shaft", lambda V: V[:, 0] > 66.5), ("Shaft", lambda V: V[:, 0] < -83.0)],
    "inertia disc": [("Rig output", lambda V: (V[:, 0] > G.DISC_X[0] - 1.0) & (_r(V) > 21.0))], "small disc": [("Small disc", ALL)],
    "test rig": [("Rig output", ALL), ("Sleeve", ALL), ("Gear", ALL), ("Motor", ALL)],
    "clutch": [("Flywheel cut", ALL), ("Cover cut", ALL), ("Friction cut", ALL), ("Plate cut", ALL)],
    "pressure plate": [("Plate cut", ALL)], "friction disc": [("Friction cut", ALL)], "clutch shaft": [("Clutch shaft", lambda V: (V[:, 0] > 9.0) & (V[:, 0] < 32.0))], "release bearing": [("Bearing", lambda V: V[:, 0] < 21.0)],
    "air gap": [("Plate cut", lambda V: (V[:, 2] > 1.0)), ("Friction cut", lambda V: (V[:, 2] > 1.0) & (_r(V) > 35.0))], "feeler blade": [("Feeler", lambda V: (V[:, 0] > -2.7) & (V[:, 1] > -16.5))],
    "gap dial": [("Dial", ALL)], "timer": [("Timer", ALL)],
}
# from how far below the shaft's middle to how far above it a subject is followed (units): these are looked at on their cut faces and just under the cut
REACH = {"blocker ring": (-6.0, 99.0), "intermediate ring": (-6.0, 99.0), "roof teeth": (-30.0, 4.0), "dog teeth": (-30.0, 99.0), "clutch": (1.0, 99.0), "pressure plate": (1.0, 99.0), "friction disc": (1.0, 99.0)}
_DIAL = ("Dial face", "Needle gear", "Needle shaft", "Gap band")
_RINGS = ("Ring", "Ring cut", "Wide ring", "Wide ring cut")
# a subject's own other parts, which cannot stand in its way (they add no points)
OWN = {"gap dial": _DIAL, "timer": ("Timer face", "Timer hand", "Sweep"), "blocker ring": _RINGS, "roof teeth": _RINGS, "gear": ("Cone",), "gear cone": ("Gear", "Cone"), "dog teeth": ("Gear", "Gear cut"),
       "intermediate ring": ("Mid ring",), "hub": ("Hub",), "pressure plate": ("Pressure plate",), "friction disc": ("Friction disc",), "air gap": ("Pressure plate", "Friction disc", "Feeler"), "clutch": ("Flywheel", "Clutch cover", "Friction disc", "Pressure plate"),
       "synchronizer": ("Hub", "Struts", "Cone", *_RINGS)}


def inside(V, keep):
    """The points (metres, in the part's own frame) that a group takes: its rule reads units."""
    return V[keep(V / K)]


WALL = G.S_ROOT - 0.04  # the sleeve's teeth stand inside this radius, its wall outside


def left_out(W, name="", window=False) -> np.ndarray:
    """Which world points the saw took: the quarter nearer than the shaft's middle and above it; and, where the picture has the sleeve's
    window open, the sleeve's wall in front, so that its teeth are seen from outside."""
    y, z = W[:, 1] / K, W[:, 2] / K - G.AXIS
    out = (y < 0) & (z > 0)
    return out | ((y < 0) & (z > -WINDOW_LOW) & (np.hypot(y, z) > WALL)) if window and name == "Sleeve" else out


def is_open(x, y, z, name, window) -> bool:
    """left_out for one point."""
    return bool(left_out(np.array([[x, y, z]]), name, window)[0])


WINDOW_LOW = G.WINDOW_LOW


def cut_away(st, name, W):
    """Of a part's world points, those the picture shows: a wheel in the section by its cut faces and its whole lower front; one that stands
    by itself on the rollers whole."""
    return W[~left_out(W, name, st["window"]) & (W[:, 1] < SAWN * K)] if name in CLIPPED and st["set"] != "show" else W


def group(st, name):
    if name in ("blocker ring", "intermediate ring") and st["set"] == "show":
        return [("Ring" if name == "blocker ring" else "Mid ring", ALL)]
    return GROUPS[name]


def followed(st, name, W):
    """Of a subject's world points, those at the height it is looked at (REACH)."""
    if st["set"] == "show" or name not in REACH:
        return W
    z, (low, high) = W[:, 2] / K - G.AXIS, REACH[name]
    return W[(z > low) & (z < high)]


def group_points(st, name, P=None) -> np.ndarray:
    P = P or pose(st)
    out = [followed(st, name, cut_away(st, o, V @ P[o][:3, :3].T + P[o][:3, 3])) for o, keep in group(st, name) if o in P for V in [_own(o, keep)]]
    return np.concatenate(out) if out else np.zeros((0, 3))


@functools.lru_cache(maxsize=None)
def _own(obj, keep):
    return inside(G.verts(obj), keep)


# subject: {station: (object, its axis in its own frame, the middle of its face and a point on its rim to follow, in units)}
_x = (1, 0, 0)
TURNS = {
    "gear": {"unit": ("Gear", _x, (41.0, 0, 0), (41.0, 0, 60.0)), "rig": ("Gear", _x, (41.0, 0, 0), (41.0, 0, 60.0))},
    "shift sleeve": {"unit": ("Sleeve", _x, (-42.0, 0, 0), (-42.0, 0, 52.0))},
    "inertia disc": {"rig": ("Rig output", _x, (G.DISC_X[1], 0, 0), (G.DISC_X[1], 0, 55.0))},
    "dog teeth": {"unit": ("Gear", _x, (6.5, 0, 0), (6.5, 0, 43.0))}, "clutch shaft": {"clutch": ("Clutch shaft", _x, (20.0, 0, 0), (20.0, 0, 13.4))}, "clutch": {"clutch": ("Flywheel", _x, (-16.0, 0, 0), (-10.0, 0, 62.0))},
}
SPIN_KEY = {"gear": "spin", "inertia disc": "spin", "clutch": "spin", "shift sleeve": "spin_s", "dog teeth": "spin", "clutch shaft": "spin_s"}


def turns(st, name):
    return TURNS.get(name, {}).get(st["set"])


def true_rate(a, b, name, fps):
    """The turn the pose is asked for, in degrees a second about the part's own axis."""
    return (b[SPIN_KEY[name]] - a[SPIN_KEY[name]]) * fps


# ---------------------------------------------------------------- what sits on what

ANCHORS = ("bench",)
JOINTS = [dict(a=a, b=b) for a, b in [
    ("stand", "bench"), ("shaft", "stand"), ("hub", "shaft"), ("struts", "hub"), ("sleeve", "hub"), ("blocker_ring", "struts"), ("needles", "shaft"), ("gear", "needles"), ("fork", "sleeve"), ("fork", "fork_rail"), ("fork_rail", "actuator"), ("actuator", "bench"),
    ("intermediate_ring", "gear"), ("flakes", "blocker_ring"), ("inertia_disc", "gear"), ("inertia_disc", "stand"), ("motor", "bench"), ("small_disc", "small_stand"), ("small_stand", "bench"),
    ("flywheel", "stand"), ("clutch_cover", "flywheel"), ("pressure_plate", "clutch_cover"), ("spring", "clutch_cover"), ("spring", "pressure_plate"), ("friction_disc", "shaft"), ("bearing", "stand"), ("bearing", "spring"), ("feeler", "feeler_stand"), ("feeler_stand", "bench"),
    ("dials", "bench"), ("timer", "bench")]]
SHOW_JOINTS = [dict(a="stand", b="bench"), dict(a="blocker_ring", b="stand"), dict(a="intermediate_ring", b="stand"), dict(a="dials", b="bench")]
# pairs whose surfaces may cross: chips on the teeth they come from
SEATS = {frozenset(p) for p in [("flakes", "blocker_ring")]}


def joints(st) -> list:
    """The seats asked for in this picture. A ring by itself lies on its rollers, not on the struts. The steel ring on its way to the cone
    stands off it by what its way leaves (a sliding fit's own clearance, declared: nothing at home). A chip that has broken off has no seat."""
    if st["set"] == "show":
        return SHOW_JOINTS
    out = []
    for j in JOINTS:
        pair = {j["a"], j["b"]}
        if pair == {"flakes", "blocker_ring"} and free(st):
            continue
        if pair == {"intermediate_ring", "gear"} and st["steel"] > 0:
            j = dict(j, clearance=(st["steel"] * math.sin(math.atan(G.CONE)) + G.LIFT) * K, why="the steel ring slides onto the cone")
        out.append(j)
    return out


def free(st) -> tuple:
    """What may be in the air in this picture: chips that have broken off."""
    return ("flakes",) if any(age > 0 for _, age, _ in st["thrown"]) else ()
