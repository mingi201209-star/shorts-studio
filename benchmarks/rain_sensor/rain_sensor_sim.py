"""EP.84. Where every part is at a timeline state, and what the picture is about: matrices, groups, seats. Pure numpy.

Nothing here simulates anything: the sensor's travel, the springs, the drops' sizes, the wipers' clock and how far the light has come are closed forms of
time (rain_sensor_timeline). What hangs together is worked out from the parts: the light's way through pad and glass (rain_sensor_geom.way), what a drop
lets out (rain_sensor_marks.leak_rays).

What is shown is the shot's own list, rain_sensor_timeline.MANIFEST, and nothing else: pose() places exactly those names."""

from __future__ import annotations

import functools
import math

import numpy as np

from benchmarks.muffler_drain.muffler_geom import rot

from . import rain_sensor_car as C
from . import rain_sensor_geom as G
from . import rain_sensor_marks as MK

FPS = 24
K = G.K
STEP_SHARE = 0.25  # of its own spacing: the most that anything repeated is drawn moving in a frame

ease = lambda x: (lambda u: u * u * (3 - 2 * u))(max(0.0, min(1.0, x)))  # noqa: E731


def mat(t=(0, 0, 0), R=None):
    m = np.eye(4)
    if R is not None:
        m[:3, :3] = R
    m[:3, 3] = t
    return m


def unit_of(station):
    """Metres a unit of a station's own frame takes: the street is drawn in metres, the bench in the part's millimetres."""
    return K if station == "bench" else 1.0


def world(station, p=(0, 0, 0)):
    """A point of a station (the bench: mm from where the light lands on the glass; the street: metres from the car's own middle), in metres."""
    return np.asarray(p, float) * K if station == "bench" else np.array(C.AT) + np.asarray(p, float)


# ---------------------------------------------------------------- what hangs together


def leak_of(st):
    """(radius, height) of the first drop as it stands now."""
    _, a, h = MK.DROPS["Drop 1"]
    return max(a * st["drop1"] ** 0.5, 0.05), max(h * st["drop1"], 0.04)


_r4 = lambda v: round(float(v), 4)  # noqa: E731
# the meshes whose shape follows the state: object: (its numbers, the mesh from them)
SHAPES = {
    **{n: ((lambda s: (_r4(s["shift"]), 1.0 if s["pad"] else 0.0)), (lambda a, b, n=n: MK.beam(n, a, b))) for n in MK.PIECES},
    "Leak": (lambda s: tuple(_r4(v) for v in leak_of(s)), lambda a, h: MK.leak(0.0, a, h)),
    "Packets": (lambda s: tuple(_r4(v) for v in s["packets"]), MK.packets),
    "Photons": (lambda s: (_r4(s["sun_phase"] % 1.0), _r4(s["dot"]), s["dots"]), lambda p, r, n: MK.photons(p, r, n)), "Angle near": (lambda s: (round(G.AT_45 * s["angle"], 2),), lambda q: MK.fan(0.0, MK.NEAR_ARC, q)),
    "Sector dry": (lambda s: (G.DRY,), lambda q: MK.fan(MK.DIAGRAM[0], MK.DIAGRAM[2], q)), "Sector wet": (lambda s: (_r4(s["arc"]),), lambda q: MK.fan(MK.DIAGRAM[1], MK.DIAGRAM[2], q, was=G.DRY)),
    "Spring left": (lambda s: (round(s["spring"], 2),), lambda q: G.spring(-1, q)), "Spring right": (lambda s: (round(s["spring"], 2),), lambda q: G.spring(1, q)),
    "Chart line": (lambda s: tuple(_r4(v) for v in s["line"]), MK.trace), "Chart wash": (lambda s: tuple(_r4(v) for v in s["wash"]), MK.wash), "Chart windows": (lambda s: (1.0, *(_r4(v) for v in s["windows"])), MK.gates),
    "Sign slash": (lambda s: (_r4(s["slash"]),), MK.sign_slash), "Gap light": (lambda s: (_r4(s["shift"]),), MK.gap_light), "Bubbles": (lambda s: (_r4(s["pressed"]),), MK.bubbles),
}


@functools.lru_cache(maxsize=64)
def _shape(name, args):
    return np.asarray(SHAPES[name][1](*args)[0], float) * K


def shape_key(st, name) -> str:
    table = C.SHAPES if name in C.SHAPES else SHAPES
    return " ".join(f"{v:.5f}" for v in table[name][0](st))


def points_of(st, name) -> np.ndarray:
    """An object's own points as they stand in this state (metres, its own frame)."""
    if name in C.SHAPES:
        args, fn = C.SHAPES[name]
        return np.asarray(fn(*args(st)), float)
    if name in C.parts():
        return C.verts(name)
    return _shape(name, SHAPES[name][0](st)) if name in SHAPES else MK.verts(name) * K


# ---------------------------------------------------------------- the pose

SENSOR = ("Lenses", "Lamp", "Detector", "Cradles", "Board", "Chip", "Case", "Near case", "Board screws", "Sensor post")  # what goes up and down together
WITH_IT = (*MK.PIECES, "Gap rays", "Landing far")  # (the marks that start in it: the band's own shape says where it goes on)
PANE = ("Glass", "Feet", "Spring left", "Spring right", "Spring screws")  # a windscreen comes with its two feet glued on, and their springs: they slide in with it


def bench_moves(st) -> dict:
    """{object: (place in mm, rotation or scale)} of everything that moves on the bench."""
    up = (0.0, 0.0, st["shift"])
    out = {n: (up, None) for n in (*SENSOR, "Gap rays", "Landing far")} | {n: ((0.0, st["glass_y"], 0.0), None) for n in PANE}
    out["Landing"] = ((MK.lands(st["shift"], st["pad"]), 0.0, 0.0), None)
    out["Pad"] = ((0.0, st["pad_y"], st["shift"]), None)
    for n, (x, _, _) in MK.DROPS.items():
        s = st[n.lower().replace(" ", "")]
        out[n] = ((x, 0.0, 0.0), np.diag([max(s, 1e-3) ** 0.5] * 2 + [max(s, 1e-3)]))
    out["Shown drop"] = ((MK.SHOWN_DROP[0], 0.0, 0.0), None)
    x, z, r, _ = MK.BUBBLE
    b = max(st["bubble"], 1e-3)
    out["Bubble"] = ((x, 0.0, z + st["shift"]), np.eye(3) * r * b)
    out["Bubble light"] = out["Bubble rays"] = ((x, 0.0, z), None)
    out["Bubbles"] = ((0.0, st["pad_y"], st["shift"]), None)
    return out


INSTRUMENTS = {  # what an instrument is made of: its body and what lies on it, half its width and height
    "chart": ("Chart", ("Chart case", "Chart face", "Chart line", "Chart wash", "Chart windows"), MK.CASE[0] / 2, MK.CASE[1] / 2), "counter": ("Counter", ("Counter bar", "Counter beads"), MK.BAR[0] / 2, MK.BAR[1] / 2), "sign": ("Sign", ("Sign plate", "Sign slash"), 9.55, 9.55),
}
PROP_NAMES = {n for who, on, _, _ in INSTRUMENTS.values() for n in (*on, f"{who} arm", f"{who} post", f"{who} foot")}
DEEP = {"chart": 2.2, "counter": 1.5, "sign": 0.55}  # mm behind its face where its arm takes hold


def _instrument(prop) -> dict:
    """The matrices of an instrument whose face stands at (x, y, z) mm, turned to the lens, `size` times its drawn size. It hangs on an arm toward
    `side` (-1 left, 1 right) that is `reach` mm long and ends at a post that stands on the floor, out of the picture."""
    kind, x, y, z, turn, size, side, reach = prop
    who, on, wide, _ = INSTRUMENTS[kind]
    Z = rot("z", math.radians(turn))
    c = np.array([x, y, z]) * K
    out = {n: mat(c, Z * size) for n in on}
    at = c + Z @ np.array([side * (wide * size - 0.02), DEEP[kind] * size, 0.0]) * K
    out[f"{who} arm"] = mat(at, Z @ np.diag([side * reach, size * side, size]))
    end = at + Z @ np.array([side * (reach - 0.9 * size), 0.0, 0.9 * size]) * K
    low = G.STANDS * K
    out[f"{who} post"] = mat((end[0], end[1], low + 0.02 * K), np.diag([size, size, (end[2] - low) / K - 0.02]))
    out[f"{who} foot"] = mat((end[0], end[1], low), np.diag([size, size, size]))
    return out


def shown(st) -> list:
    """What is in the picture: the shot's own list."""
    return sorted(st["parts"])


def pose(st) -> dict:
    """{object: 4 x 4 world matrix} of what is shown (metres): the shot's list and nothing else."""
    out, moves = {}, bench_moves(st) if st["set"] == "bench" else {}
    props = {k: m for prop in st["props"] for k, m in _instrument(prop).items()}
    for name in shown(st):
        if name in C.parts():
            out[name] = C.pose(name, st)
        elif name in props:
            out[name] = props[name]
        elif name in PROP_NAMES:
            raise ValueError(f"{st['segment']} declares {name} and does not place it")
        else:
            t, R = moves.get(name, ((0, 0, 0), None))
            out[name] = mat(np.asarray(t, float) * K, R)
    return out


# ---------------------------------------------------------------- what the marks say


def _piece_reach(st, name) -> float:
    """How much of one of the band's four pieces the light's head has passed (share of it)."""
    L = MK.lengths()
    names = list(MK.PIECES)
    k = names.index(name)
    before, all_ = sum(L[n] for n in names[:k]), sum(L.values())
    return (st["reach"] * all_ - before) / L[name]


def colour(st, name) -> tuple:
    """(red, green, blue, alpha) of an object: how far a mark has come or how much of it is drawn, how bright it is, where its arrowheads are."""
    flow = st["flow"] % 1.0
    if name in MK.PIECES:
        r = _piece_reach(st, name)
        lit = st[{"Beam rise": "rise", "Beam glass": "inside", "Beam back": "back", "Beam home": "home"}[name]]
        return (min(1.1, r), lit if r > 0 else 0.0, (flow - sum(MK.lengths()[n] for n in list(MK.PIECES)[: list(MK.PIECES).index(name)]) / 2.6) % 1.0, 1.0)
    if name == "Leak":
        return (1.1 * st["leak_reach"], st["leak"] * (st["leak_reach"] > 0), flow, 1.0)
    if name.startswith("Ray "):
        out_ = {"Ray dry in": 1.0, "Ray dry back": 1.0, "Ray wet in": 1.0, "Ray wet back": 0.06 + 0.94 * st["ray45"], "Ray wet out": 1.0 - st["ray45"]}[name]
        return (1.1, out_, flow, 1.0)
    bright = {"Packets": 1.0, "Landing": st["spot"], "Landing far": st["far"], "Angle": 1.0, "Angle near": float(st["angle"] > 0.01), "Turn": 1.0, "Sector dry": 1.0, "Sector wet": 1.0, "Gap light": st["fault"], "Gap rays": st["stray"], "Bubble light": st["fault"], "Bubble rays": st["stray"],
              "Photons": st["sun"], "Sun shaft": st["sun"], "Chart line": 1.0, "Chart wash": st["wash_lit"], "Chart windows": st["window"]}.get(name, 1.0)
    reach = {"Angle": st["angle"], "Turn": st["turn"], "Photons": st["sun_reach"], "Sun shaft": st["sun_reach"], "Counter beads": st["beads"] + 0.5, "Near case": st["sweep"], "Gap rays": 1.1, "Bubble rays": 1.1}.get(name, 1.0)
    return (1.02 * reach if name in ("Angle", "Turn") else reach, bright, flow, 1.0)


# ---------------------------------------------------------------- groups: what a shot is about

ALL = lambda V: np.ones(len(V), bool)  # noqa: E731
GROUPS = {
    "car": [("Car body", ALL), ("Car wheels", ALL)],
    "wipers": [("Wiper left", ALL), ("Wiper right", ALL)], "windscreen": [("Car glass", lambda V: (V[:, 1] < 0.02) & (V[:, 2] > 0.90) & (np.abs(V[:, 0]) < 0.70))],
    "sensor pad": [("Sensor pad", ALL)],
    "module": [("Case", ALL), ("Lenses", ALL), ("Near case", ALL)], "windows": [("Lenses", ALL)],
    "glass": [("Glass", lambda V: np.abs(V[:, 1]) < 0.5)], "sign": [("Sign plate", ALL)],
    "glass slice": [("Glass", lambda V: np.abs(V[:, 1]) < 0.5)],
    "lamp": [("Lamp", lambda V: V[:, 2] > -18.6)], "photodiode": [("Detector", lambda V: V[:, 2] > -19.0)], "chart": [("Chart case", ALL)], "counter": [("Counter bar", ALL)],
    "drop": [("Drop 1", ALL), ("Shown drop", ALL)], "drops": [("Drop 1", ALL), ("Drop 2", ALL), ("Drop 3", ALL)],
    "beam": [("Beam glass", ALL), ("Beam back", ALL)], "beam in": [("Beam rise", ALL), ("Beam glass", ALL)], "leak": [("Leak", ALL)], "angle": [("Angle", ALL), ("Angle near", ALL)], "angles": [("Sector wet", ALL)], "both angles": [("Sector dry", ALL), ("Sector wet", ALL), ("Ray dry in", ALL), ("Ray wet back", ALL)],
    "gel pad": [("Pad", lambda V: np.abs(V[:, 1]) < 8.0)], "air gap": [("Gap light", ALL)], "bubble": [("Bubble", ALL)], "bubbles": [("Bubbles", ALL)], "sunlight": [("Photons", ALL)], "chip": [("Chip", ALL)], "springs": [("Spring left", ALL), ("Spring right", ALL)], "pulses": [("Packets", ALL)],
}
# a subject's own other parts, which cannot stand in its way (they add no points)
_INSIDE = ("Lamp", "Detector", "Cradles", "Board", "Chip", "Board screws", "Lenses", "Pad", "Sensor post")
OWN = {
    "car": ("Car trim", "Car lamps", "Car mirrors", "Car arches", "Car frame", "Car glass", "Car cabin", "Sensor pad", "Wiper left", "Wiper right"), "wipers": ("Car glass", "Car trim", "Car body"), "windscreen": ("Wiper left", "Wiper right", "Car trim", "Sensor pad"), "sensor pad": ("Car glass",),
    "module": (*_INSIDE, "Feet", "Spring left", "Spring right", "Spring screws"), "windows": ("Case", "Cradles"), "sign": ("Sign slash",), "chart": ("Chart face", "Chart line", "Chart wash", "Chart windows"), "counter": ("Counter beads",),
    "glass": ("Drop 1", "Drop 2", "Drop 3", "Shown drop", "Pad"), "glass slice": ("Drop 1", "Drop 2", "Drop 3", "Pad"), "gel pad": ("Bubble", "Bubbles", "Lenses", "Glass"), "bubble": ("Pad",), "bubbles": ("Pad",), "lamp": ("Cradles",), "photodiode": ("Cradles",), "drop": ("Glass",), "drops": ("Glass", "Drop 1", "Drop 2", "Drop 3"), 
}
# how much of a subject is followed: (points in the bench's own frame, mm) -> which count. The slab is far wider than a close picture: followed where the light is
_near = lambda half: lambda V: np.abs(V[:, 0]) < half  # noqa: E731
WINDOW = {
    "glass": {"B2-beam45": _near(10.0), "B3-at45": _near(6.2), "B4-mirror": _near(7.0), "C3-angle": _near(8.4), "C4-41to62": lambda V: np.abs(V[:, 0] - 3.0) < 3.6, "G1-tir": _near(9.0), "H1-swap": lambda V: np.abs(V[:, 0] + 18.0) < 32.0},
    "beam": {"C1-drop": _near(5.4)}, "sunlight": {"E1-sunlight": lambda V: V[:, 0] > -24.0, "E2-photons": lambda V: V[:, 0] > 7.0}, "windows": {"F1-air": lambda V: np.abs(V[:, 0] + 5.6) < 11.0},
}


def inside(V, keep, station="bench"):
    """The points (metres, in the part's own frame) that a group takes: on the bench its rule reads millimetres."""
    return V[keep(V / K if station == "bench" else V)]


def followed(st, name, W):
    """Of a subject's world points, those the shot follows."""
    keep = WINDOW.get(name, {}).get(st["segment"])
    return W[keep(W / K)] if keep is not None and len(W) else W


def group(st, name):
    """[(object, which of its points)] of a subject that this shot shows."""
    return [(o, keep) for o, keep in GROUPS[name] if o in st["parts"] and not (o == "Near case" and st["sweep"] > 0.5)]


def dense(V, name, st):
    """A slab's few corners say nothing of where its face is: the glass and the pad get a row of points along the cut."""
    if name in ("Glass", "Pad"):
        lo, hi = V.min(0), V.max(0)
        x = np.linspace(lo[0], hi[0], 241)
        y = max(lo[1], -1.0) if name == "Pad" else 0.0
        return np.concatenate([np.column_stack([x, np.full(241, y), np.full(241, z)]) for z in (lo[2], (lo[2] + hi[2]) / 2, hi[2])])
    return V


def group_points(st, name, P=None) -> np.ndarray:
    P = P or pose(st)
    out = []
    for o, keep in group(st, name):
        V = inside(dense(points_of(st, o), o, st), keep, st["set"])
        out.append(followed(st, name, V @ P[o][:3, :3].T + P[o][:3, 3]))
    return np.concatenate(out) if out else np.zeros((0, 3))


# ---------------------------------------------------------------- what sits on what

ANCHORS = ("bench", "ground")
JOINTS = [dict(a=a, b=b) for a, b in [
    ("stand", "bench"), ("glass", "stand"), ("sleeve", "bench"), ("post", "sleeve"), ("case", "post"), ("case", "screws"), ("board", "screws"), ("cradles", "board"), ("lamp", "board"), ("detector", "board"), ("chip", "board"), ("lenses", "case"), ("pad", "lenses"),
    ("feet", "glass"), ("spring_screws", "feet"), ("springs", "feet"), ("springs", "case"), ("near_case", "case"), ("drops", "glass"), ("bubble", "pad"), ("chart_hold", "bench"), ("chart", "chart_hold"), ("counter_hold", "bench"), ("counter", "counter_hold"), ("sign_hold", "bench"), ("sign", "sign_hold")]]
# pairs whose surfaces may cross: screwed in, soldered, pressed in, glued
SEATS = {frozenset(p) for p in [("case", "screws"), ("board", "screws"), ("lamp", "board"), ("detector", "board"), ("chip", "board"), ("spring_screws", "feet"), ("spring_screws", "springs"), ("chart", "chart_hold"), ("counter", "counter_hold"), ("sign", "sign_hold"), ("bubble", "pad"), *C.SEATS]}


def joints(st) -> list:
    """The seats asked for in this picture: those of JOINTS whose two parts it shows, and that hold in this state."""
    here = {part_of(n) for n in st["parts"]} - ({"near_case"} if st["sweep"] > 0.5 else set())
    off = set()
    if st["set"] == "bench" and max(st["drop1"], st["drop2"], st["drop3"]) < 0.02 and "Shown drop" not in st["parts"]:
        off.add("drops")
    if st["spring"] > 0.01:  # (swung open: they have let go of the housing's shoulders)
        off.add(("springs", "case"))
    return [j for j in (*JOINTS, *C.JOINTS) if j["a"] in here and j["b"] in here and not off & {j["a"], j["b"], (j["a"], j["b"])}]


def part_of(name) -> str:
    return C.parts()[name][1] if name in C.parts() else MK.parts()[name][1]


def free(st) -> tuple:
    """What may be in the air in this picture: nothing."""
    return ()
