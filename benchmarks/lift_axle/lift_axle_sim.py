"""EP.82. Where every part is at a timeline state, and what the picture is about: matrices, groups, seats. Pure numpy.

Nothing here simulates anything: the beam's angle, the springs' air, the arrows and the gauges are closed forms of time (lift_axle_timeline).
Three places: "road" (EP.74's truck on its road, in the truck's frame, moving on by st["travel"]), "cut" (the same suspension on a sawn piece of
road in the garage, its truck's front to the picture's left) and "stage" (the diagram props on the garage's floor). A picture shows the parts
st["show"] names (the timeline's MANIFEST) and nothing else."""

from __future__ import annotations

import functools
import math

import numpy as np

from . import lift_axle_geom as G

FPS = 24
UP_DEG = math.degrees(G.UP)
FULL_DIAL = 15000.0  # lb at the end of the load gauge's scale
CAPACITY, RAV4, CAP = 13500.0, 3370.0, 20000.0
AT_X = 1.60  # where the lift axle's middle stands in the garage

ease = lambda x: (lambda u: u * u * (3 - 2 * u))(max(0.0, min(1.0, x)))  # noqa: E731
rot = G.rot


def mat(t=(0, 0, 0), R=None):
    m = np.eye(4)
    if R is not None:
        m[:3, :3] = R
    m[:3, 3] = t
    return m


CUT = mat((AT_X, 0, -G.SLAB[4]), rot("z", math.pi / 2))
STAGE = mat((AT_X, 0, 0))
DECK = STAGE @ mat((G.TRUCK_X, 0, G.DECK_Z + G.TINY), rot("z", math.pi / 2) * G.TRUCK_K)  # the truck's own frame, small, on the bridge
_P = np.array([0.0, *G.PIVOT])


def gap_in(arc_deg) -> float:
    """Inches under the tyres with the beam `arc_deg` up on its pivot."""
    return G.ARM_IN * math.sin(math.radians(arc_deg))


def arc_for(gap) -> float:
    return math.degrees(math.asin(gap / G.ARM_IN))


def bridge_formula(L, N) -> float:
    """The federal formula: pounds allowed on N axles whose outer ones stand L feet apart."""
    return 500.0 * (L * N / (N - 1) + 12 * N + 36)


def truck(st):
    """The truck's frame in the world: on its road, or small on the bridge."""
    return DECK if st["set"] == "stage" else mat((0, st["travel"], 0))


def chassis(st):
    """The lift axle's frame in the world."""
    return CUT if st["set"] == "cut" else truck(st) @ mat((0, G.YL, 0))


def turned(st):
    """What rides on the beam: the lift axle's frame turned up on the pivot."""
    a = math.radians(st["arc"])
    return chassis(st) @ mat(_P) @ mat(R=rot("x", -a)) @ mat(-_P)


# ---------------------------------------------------------------- the parts: {name: (its mesh, where it rides, its part)}

WHEELS = {"Drive wheel 1L": (-1, G.DRIVES[0]), "Drive wheel 1R": (1, G.DRIVES[0]), "Drive wheel 2L": (-1, G.DRIVES[1]), "Drive wheel 2R": (1, G.DRIVES[1])}
SAWN = ("tyre", "rim", "hub", "bearings", "cap", "drum", "nuts")
FRONT = ("tyre", "rim", "nuts", "drum")
AIR = 12  # arrows in each stream
LOADS = 8
PATCH_AT = [(-G.OUTER_X, 0.0), (G.OUTER_X, 0.0), *((s * x, y) for y in G.DRIVES[::-1] for s in (-1, 1) for x in (G.OUTER_X, G.INNER_X))]  # (across, along) the axle's frame: one under each of the lift axle's
# two tyres, one under each of the drive axles' eight


@functools.lru_cache(maxsize=None)
def dual():
    """A drive axle's dual wheel about its hub: (V, F, slots): rubber, polished disc, nuts, drum."""
    W = G.whole_wheel()
    V, F = G.merged(*W.values())
    return V, F, [i for i, m in enumerate(W.values()) for _ in m[1]]


@functools.lru_cache(maxsize=None)
def single():
    """The lift axle's wheel about its hub, one tyre on a disc dished in (the same slots)."""
    W = G.single_wheel()
    V, F = G.merged(*W.values())
    return V, F, [i for i, m in enumerate(W.values()) for _ in m[1]]


@functools.lru_cache(maxsize=None)
def steer():
    W = G.TG.wheel_pieces(False)
    V, F = G.merged(*W.values())
    return V, F, [i for i, m in enumerate(W.values()) for _ in m[1]]


def _left(m):
    return (*G.flipped(m), m[2])


@functools.lru_cache(maxsize=None)
def halves():
    """The near wheel's two halves: "Sawn x": what the saw leaves (behind); "Front x": what it takes away."""
    out = {f"Sawn {k}": _left(m) for k, m in G.sawn_wheel().items()}
    on = lambda VF: G.turn(VF, "x", G.PHASE)  # noqa: E731
    W = G.single_wheel()
    for k in FRONT:
        V, F, s = G.saw(G.flipped(W[k] if k == "drum" else on(W[k]), 1))
        out[f"Front {k}"] = _left((*G.flipped((V, F), 1), s))
    out["Tyre steel"] = G.flipped(G.tyre_steel())
    return out


def car():
    """One crossover, 1:1 (slots: G.CAR_SLOTS)."""
    return G.suv()[:3]


def _dial():
    V, F = G.dial_case()
    C = np.array([V[list(f)].mean(0) for f in F])
    return V, F, [1 if abs(p[1]) < 1e-6 and math.hypot(p[0], p[2]) < 0.94 else 0 for p in C]


def _model(name):
    return lambda: G.model_axle()[name]


CAB = ("paint", "glass", "gasket", "grille", "lamp", "lampbox", "bezel", "lines", "trim")


def _cab(k):
    return lambda: G.TG.cab()[k][:2]


def _mirrored(make):
    return lambda: G.both(make())


def _shape(name):
    return lambda: SHAPES[name][1](REST)


PARTS = {
    # the liftable axle: on the frame, on the beam
    "Hanger": (_mirrored(G.hanger), "frame", "hanger"), "Hanger bolts": (_mirrored(G.hanger_bolts), "frame", "hanger"), "Pivot": (_mirrored(G.pivot), "frame", "pivot"), "Beam": (_mirrored(G.beam), "beam", "beam"), "Bushing": (_mirrored(G.bushing), "beam", "bushing"),
    "Axle": (G.axle, "beam", "axle"), "Axle nuts": (G.axle_nut, "beam", "axle"),
    "Ride top": (_mirrored(lambda: G.spring_plates("ride")[0]), "frame", "ride_spring"), "Ride seat": (_mirrored(lambda: G.spring_plates("ride")[1]), "beam", "ride_spring"), "Ride bellows": (_shape("Ride bellows"), "frame", "ride_spring"), "Ride hoops": (_shape("Ride hoops"), "frame", "ride_spring"),
    "Lift top": (_mirrored(lambda: G.spring_plates("lift")[0]), "frame", "lift_spring"), "Lift bracket": (_mirrored(G.lift_bracket), "frame", "bracket"), "Lift seat": (_mirrored(lambda: G.spring_plates("lift")[1]), "beam", "lift_spring"), "Lift bellows": (_shape("Lift bellows"), "frame", "lift_spring"),
    "Lift hoops": (_shape("Lift hoops"), "frame", "lift_spring"),
    "Valve": (G.valve, "frame", "valve"), "Spool": (G.spool, "spool", "valve"), "Spool rings": (G.spool_rings, "spool", "valve"), "Fittings": (G.fittings, "frame", "valve"), "Valve bolts": (G.valve_bolts, "frame", "valve"),
    "Hose ride": (None, "frame", "hoses"), "Hose lift": (None, "frame", "hoses"), "Hose supply": (None, "frame", "hoses"),
    "Drive axles": (G.drive_axles, "frame", "drive_axles"), "Drive springs": (G.drive_springs, "frame", "drive_springs"),
    "Lift wheel L": (single, "wheel", "lift_wheels"), "Lift wheel R": (single, "wheel", "lift_wheels"), **{n: (dual, "roll", "drive_wheels") for n in WHEELS},
    **{f"Sawn {k}": ((lambda k=k: halves()[f"Sawn {k}"]), "hub", "lift_wheels") for k in SAWN}, **{f"Front {k}": ((lambda k=k: halves()[f"Front {k}"]), "hub", "lift_wheels") for k in FRONT}, "Tyre steel": (lambda: halves()["Tyre steel"], "hub", "lift_wheels"),
    # the cutaway's own
    "Cut frame": (G.frame_cut, "frame", "frame"), "Spring cups": (G.spring_cups, "frame", "frame"), "Rail bolts": (G.rail_bolts, "frame", "frame"), "Slab": (G.slab, "frame", "slab"), "Stand": (G.stand, "frame", "stand"),
    # the truck
    "Truck frame": (G.truck_frame, "truck", "frame"), "Steer axle": (G.steer_axle, "truck", "steer_axle"), "Steer wheel L": (steer, "roll", "steer_wheels"), "Steer wheel R": (steer, "roll", "steer_wheels"),
    **{f"Cab {k}": (_cab(k), "truck", "cab") for k in CAB},
    "Cab inside": (lambda: G.TG.cab_inside()[:2], "truck", "cab"), "Cab seats": (lambda: G.TG.seats()[:2], "truck", "cab"), "Cab handles": (lambda: G.TG.door_handles()[:2], "truck", "cab"), "Mirror glass": (lambda: G.TG.mirror_glass()[:2], "truck", "mirrors"),
    "Bumper": (lambda: G.TG.bumper()[:2], "truck", "bumper"), "Side tanks": (lambda: G.TG.side_tanks()[:2], "truck", "side_tanks"), "Steps": (lambda: G.TG.steps()[:2], "truck", "steps"), "Exhaust": (lambda: G.TG.exhaust()[:2], "truck", "exhaust"), "Cab guard": (lambda: G.TG.cab_guard()[:2], "truck", "cab_guard"),
    "Drive fenders": (lambda: G.TG.drive_fenders()[:2], "truck", "drive_fenders"), "Mirrors": (lambda: G.TG.mirrors()[:2], "truck", "mirrors"),
    "Hoist": (G.hoist, "truck", "hoist"), "Container": (G.container, "truck", "container"), "Container irons": (G.container_irons, "truck", "container"), "Cargo": (G.cargo, "truck", "cargo"), "Tail": (G.tail, "truck", "tail"), "Tail lamps": (G.tail_lamps, "truck", "tail"),
    "Mud flaps": (G.mud_flaps, "truck", "mud_flaps"), "Flap irons": (G.flap_irons, "truck", "mud_flaps"),
    # the props
    "Dial": (_dial, "dial", "dial"), "Dial ticks": (lambda: G.dial_ticks(11, 3), "dial", "dial"), "Dial needle": (G.dial_needle, "needle", "dial"), "Dial band": (_shape("Dial band"), "dial", "graphic"), "Dial post": (lambda: G.post(1.0), "post", "dial"),
    "Bar frame": (G.bar_frame, "bar", "bar"), "Bar back": (G.bar_back, "bar", "bar"), "Bar ticks": (G.bar_ticks, "bar", "bar"), "Bar cap": (G.bar_cap, "bar", "graphic"), "Bar needle": (G.bar_needle, "bar needle", "bar"), "Bar fill": (G.unit_box, "bar fill", "graphic"), "Bar over": (G.unit_box, "bar over", "graphic"),
    "Model tyres": (_model("tyres"), "model", "model"), "Model rims": (_model("rims"), "model", "model"), "Model tube": (_model("tube"), "model", "model"),
    "Bridge": (G.bridge, "stage", "bridge"), "Piers": (G.piers, "stage", "piers"),
    "Counter": (G.counter_case, "counter", "counter"), **{f"Count {i + 1}": (G.counter_lamp, "count", "graphic") for i in range(4)}, "Counter post": (lambda: G.signpost(1.0), "counter post", "counter"),
    "W case": (G.wide_case, "wide", "wide_bar"), "W back": (G.wide_back, "wide", "wide_bar"), "W ticks": (G.wide_ticks, "wide", "wide_bar"), "W fill": (G.unit_box, "wide fill", "graphic"),
    "L line": (G.rod, "L", "graphic"), "L head 1": (G.cone, "L", "graphic"), "L head 2": (G.cone, "L", "graphic"), "L tick 1": (G.rod, "L", "graphic"), "L tick 2": (G.rod, "L", "graphic"), "L more": (G.rod, "L", "graphic"),
    "Scale deck": (G.scale_deck, "stage", "scale_deck"), **{f"Car {i + 1}": (car, "car", "cars") for i in range(4)},
    "Big tyre": (lambda: G.TG.tyre(), "big", "big_tyre"),
    "Fuel frame": (G.fuel_frame, "fuel", "fuel_gauge"), "Fuel back": (G.fuel_back, "fuel", "fuel_gauge"), "Fuel ticks": (G.fuel_ticks, "fuel", "fuel_gauge"), "Fuel pump": (G.fuel_pump, "fuel", "fuel_gauge"), "Fuel fill": (G.unit_box, "fuel fill", "graphic"),
    "Wear tyre": (_shape("Wear tyre"), "tread", "wear_tyre"), "Wear line": (_shape("Wear line"), "tread", "graphic"), "Tyre stand": (G.tyre_stand, "tread stand", "tyre_stand"),
    # marks in the air
    **{f"Load {i + 1}": (G.arrow, "load", "graphic") for i in range(LOADS)}, **{f"Patch {i + 1}": (G.patch, "patch", "graphic") for i in range(len(PATCH_AT))}, "Drag": (G.arrow, "drag", "graphic"),
    **{f"Fill {i + 1}": (G.chevron, "air", "graphic") for i in range(AIR)}, **{f"Vent {i + 1}": (G.chevron, "air", "graphic") for i in range(AIR)},
    "Gap line": (G.rod, "gap", "graphic"), "Gap head 1": (G.cone, "gap", "graphic"), "Gap head 2": (G.cone, "gap", "graphic"), "Gap tick 1": (G.unit_box, "gap", "graphic"), "Gap tick 2": (G.unit_box, "gap", "graphic"), "Arc arrow": (_shape("Arc arrow"), "arc", "graphic"),
}
SCENERY = ("Road scenery", "Garage")  # each is many objects of the set's own: part "scenery"

ASSEMBLY = ("Hanger", "Hanger bolts", "Pivot", "Beam", "Bushing", "Axle", "Axle nuts", "Ride top", "Ride seat", "Ride bellows", "Ride hoops", "Lift top", "Lift bracket", "Lift seat", "Lift bellows", "Lift hoops")
AIR_PARTS = ("Valve", "Spool", "Spool rings", "Fittings", "Valve bolts", "Hose ride", "Hose lift", "Hose supply")
SAWN_WHEEL = (*(f"Sawn {k}" for k in SAWN), "Tyre steel")
FRONT_WHEEL = tuple(f"Front {k}" for k in FRONT)
BENCH = ("Garage", "Slab", "Stand", "Cut frame", "Rail bolts", "Drive axles", "Drive springs", "Spring cups", *ASSEMBLY, *AIR_PARTS)
TRUCK = ("Road scenery", "Truck frame", "Steer axle", "Steer wheel L", "Steer wheel R", "Drive axles", "Drive springs", *WHEELS, *(n for n in PARTS if n.startswith("Cab ")), "Bumper", "Side tanks", "Steps", "Exhaust", "Drive fenders", "Mirrors", "Mirror glass",
         "Hoist", "Container", "Container irons", "Tail", "Tail lamps", "Mud flaps", "Flap irons", *ASSEMBLY, "Lift wheel L", "Lift wheel R")
DIAL = ("Dial", "Dial ticks", "Dial needle", "Dial band", "Dial post")
BAR = ("Bar frame", "Bar back", "Bar ticks", "Bar cap", "Bar needle", "Bar fill")
MODEL = ("Model tyres", "Model rims", "Model tube")
BRIDGE = ("Garage", "Bridge", "Piers", *TRUCK[1:], "Counter", "Counter post", *(f"Count {i + 1}" for i in range(4)), "W case", "W back", "W ticks", "W fill", "L line", "L head 1", "L head 2", "L tick 1", "L tick 2")
LOAD = tuple(f"Load {i + 1}" for i in range(LOADS))
PATCHES = tuple(f"Patch {i + 1}" for i in range(len(PATCH_AT)))
FILL, VENT = (tuple(f"{k} {i + 1}" for i in range(AIR)) for k in ("Fill", "Vent"))
GAP_LINE = ("Gap line", "Gap head 1", "Gap head 2", "Gap tick 1", "Gap tick 2")
COUNTS = tuple(f"Count {i + 1}" for i in range(4))
# what fades: the near wheel's front half in the dive, and in "take that axle off" everything the beam carries (st["front"], st["ghost"])
GHOSTS = ("Beam", "Bushing", "Axle", "Axle nuts", "Ride seat", "Ride bellows", "Ride hoops", "Lift seat", "Lift bellows", "Lift hoops", "Lift wheel R", *SAWN_WHEEL)
LEFT_OF_IT = 0.10  # how much of the axle still shows when it is off: a ghost where it was


_HALVES = frozenset(SAWN_WHEEL + FRONT_WHEEL)


def in_one_piece(st) -> bool:
    """Whether the near lift wheel is shown whole: on the truck, in E2, and in the dive until its front half begins to go (its two halves would show the
    saw's line down the middle before anything is cut)."""
    return "Lift wheel L" in st["show"] and ("Sawn tyre" not in st["show"] or st["front"] > 0.999)


def share_shown(st, name) -> float:
    """How much of a part is in the picture, 0..1 (its material lets the rest of the light through)."""
    if name in FRONT_WHEEL:
        return st["front"]
    return 1.0 - (1.0 - LEFT_OF_IT) * st["ghost"] if name in GHOSTS else 1.0


# ---------------------------------------------------------------- the parts that change their shape (the same points, moved)

REST = dict(arc=UP_DEG, ride_p=0.0, lift_p=1.0, gauge=0.0, wear=0.0, sweep=62.0)


def _bellows(kind, what):
    def make(st):
        V, F, rings = _tube(kind, round(st["arc"], 4), round(st["ride_p" if kind == "ride" else "lift_p"], 4))
        return G.both((V, F)) if what == "skin" else G.both(G.hoops(rings))

    return make


@functools.lru_cache(maxsize=64)
def _tube(kind, arc, fill):
    return G.bellows(kind, math.radians(arc), fill)


def _wear_line(st):
    """The level the tread has left: a thin bright line round the sawn piece, down with its tread."""
    r, half = G.R - st["wear"] * G.TREAD, math.radians(G.PIECE)
    a, x, w, t = np.linspace(math.pi / 2 - half - 0.006, math.pi / 2 + half + 0.006, 25), 0.1405, 0.0016, 0.0022
    out = []
    for s in (-1, 1):
        ring = [[(s * (x + d), (r + h) * math.cos(q), (r + h) * math.sin(q)) for q in a] for d, h in ((0, -w), (t, -w), (t, w), (0, w))]
        n = len(a)
        V = np.array([p for row in ring for p in row])
        F = [(i * n + j, i * n + j + 1, ((i + 1) % 4) * n + j + 1, ((i + 1) % 4) * n + j) for i in range(4) for j in range(n - 1)] + [(0, n, 2 * n, 3 * n), (4 * n - 1, 3 * n - 1, 2 * n - 1, n - 1)]
        out.append((V, F))
        q = a[0] if s < 0 else a[-1]  # and along the two sawn ends
        c, k = np.array([math.cos(q), math.sin(q)]), np.array([-math.sin(q), math.cos(q)])
        P = [(sx * (x + t), *(c * (r + h) + k * d)) for sx in (-1, 1) for d, h in ((-t, -w), (t, -w), (t, w), (-t, w))]
        out.append((np.array(P), [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]))
    return G.merged(*out)


def _wear_tyre(st):
    V, F, slots = G.tread_piece()
    return G.worn(V, st["wear"]), F, slots


# name: (what its shape hangs on, its mesh there)
SHAPES = {
    "Ride bellows": (("arc", "ride_p"), _bellows("ride", "skin")), "Ride hoops": (("arc", "ride_p"), _bellows("ride", "hoops")), "Lift bellows": (("arc", "lift_p"), _bellows("lift", "skin")), "Lift hoops": (("arc", "lift_p"), _bellows("lift", "hoops")),
    "Dial band": (("gauge",), lambda st: G.dial_fill(st["gauge"] / FULL_DIAL)), "Wear tyre": (("wear",), _wear_tyre), "Wear line": (("wear",), _wear_line), "Arc arrow": (("sweep",), lambda st: G.arc_arrow(sweep=st["sweep"])),
}


def shape_key(st, name) -> tuple:
    return tuple(round(float(st[k]), 4) for k in SHAPES[name][0])


@functools.lru_cache(maxsize=None)
def mesh(name) -> tuple:
    """A part's mesh in its own frame: (V, F, slots or None)."""
    if name.startswith("Hose "):
        P = G.hose_ways()[name.split()[1]]
        V, F = G.real(G.DG.hose(P, G.HOSE_D)) if hasattr(G.DG, "hose") else G.tube(G.DG.hose_path(P, 12.0) * G.MM, G.HOSE_D / 2 * G.MM, 14)
        return V, F, None
    m = PARTS[name][0]()
    return m if len(m) == 3 else (*m, None)


@functools.lru_cache(maxsize=256)
def _shaped(name, key):
    st = dict(zip(SHAPES[name][0], key))
    return np.asarray(SHAPES[name][1]({**REST, **st})[0])


def verts(name, st=None) -> np.ndarray:
    return _shaped(name, shape_key(st, name)) if st is not None and name in SHAPES else np.asarray(mesh(name)[0])


# ---------------------------------------------------------------- the pose


def facing(st) -> float:
    """The lens's own turn about the upright, for the flat marks that face it."""
    d = np.subtract(st["cam"]["loc"], st["cam"]["target"])
    return math.atan2(d[0], -d[1])


def along(path, s):
    """The point and the way at s metres along a path."""
    seg = np.linalg.norm(np.diff(path, axis=0), axis=1)
    c = np.concatenate([[0], np.cumsum(seg)])
    s = min(max(s, 0.0), c[-1] - 1e-6)
    i = int(np.searchsorted(c, s, "right")) - 1
    u = (s - c[i]) / seg[i]
    a, b = max(0, i - 1), min(len(path) - 1, i + 2)
    return path[i] * (1 - u) + path[i + 1] * u, (path[b] - path[a]) / np.linalg.norm(path[b] - path[a]), c[-1]


@functools.lru_cache(maxsize=None)
def air_paths():
    w = G.air_ways()
    return w["fill"], w["vent"]


AIR_W = 0.042  # metres across one of the air's arrows


def air(st, kind, i):
    """Arrow i of a stream (its matrix in the axle's frame, or None): the arrows stand evenly along the way and move on by st["flow"] metres."""
    share = st["fill" if kind == "Fill" else "vent"]
    if share <= 0.01:
        return None
    path = air_paths()[0 if kind == "Fill" else 1]
    total = along(path, 0.0)[2]
    lap = math.floor((i + 0.5) / AIR + st.get("lap_at", st["flow"]) / total)  # (the shutter's neighbours count from the frame's own lap)
    s = (i + 0.5) / AIR + st["flow"] / total - lap
    if share < s <= 1:
        return None
    p, t, _ = along(path, s * total)
    n = np.array([1.0, 0.0, 0.0])
    x = t - (t @ n) * n
    x = x / max(np.linalg.norm(x), 1e-6)
    near_end = max(0.0, min(s, (1 - s) if share >= 1 else share - s)) * total  # metres from where the stream begins, or from its front
    size = AIR_W * min(1.0, near_end / 0.05 + (0.3 if share < 1 else 0.0))  # (full size to within a hose's own width of the springs)
    return mat(p, np.stack([x, n, np.cross(x, n)], 1) * max(size, 1e-4))


# where the load's arrows stand on the frame's rails: in a row on the near one, clear of the sawn wheel, or along both when the lens looks over them
LOAD_AT = {"near": [(-0.4025, y) for y in (0.08, 0.30, 0.52, 0.74)], "both": [(s * 0.4025, y) for y in (-0.42, 0.62, 1.74, 2.83) for s in (-1, 1)]}
CARGO_AT = [(-0.62, -4.25), (-0.62, -3.05), (-0.62, -1.85), (-0.62, -0.65)]


@functools.lru_cache(maxsize=None)
def cargo_top(i) -> float:
    """The highest piece of the load under arrow i's head."""
    V = G.cargo()[0]
    near_ = np.hypot(V[:, 0] - CARGO_AT[i][0], V[:, 1] - CARGO_AT[i][1]) < 0.24
    return float(V[near_, 2].max())


ARROW_WHOLE = 0.40  # from this much of the load on, an arrow has its full width


def load_arrow(st, i):
    """Arrow i of the load: down onto the frame's rails in the cutaway, onto the cargo on the road, onto the model axle's two spring seats on the stage."""
    k = st["press"] if st["set"] == "stage" else st["load"]
    if k <= 0.02:
        return None
    w, slim = facing(st), min(1.0, k / ARROW_WHOLE)  # (a short arrow is a small one, not a flat line)
    if st["set"] == "road":
        if i >= len(CARGO_AT):
            return None
        x, y = CARGO_AT[i]
        return mat((x, y + st["travel"], cargo_top(i) + 0.02 + 0.35 * (1 - k)), rot("z", w) @ np.diag([0.36 * slim, 0.36 * slim, 0.62 * k]))
    if st["set"] == "stage":
        if i > 1:
            return None
        p = (mat(st["model_at"][0], rot("z", st["model_at"][1])) @ np.array([(2 * i - 1) * G.MODEL_SEAT[0], 0.0, G.MODEL_SEAT[1] + 0.008 + 0.09 * (1 - k), 1.0]))[:3]
        return mat(p, rot("z", w) @ np.diag([0.100 * slim, 0.100 * slim, (0.06 + 0.20 * k) * slim]))
    places = LOAD_AT[st["load_at"]]
    if i >= len(places):
        return None
    x, y = places[i]
    p = (CUT @ np.array([x, y, G.RAIL[1] + 0.012 + 0.22 * (1 - k), 1.0]))[:3]
    return mat(p, rot("z", w) @ np.diag([0.150 * slim, 0.150 * slim, 0.34 * k]))


def pose(st) -> dict:
    """{object: 4 x 4 world matrix} of what is shown (metres)."""
    out, show = {}, st["show"]
    A, B = chassis(st), turned(st)
    whole = in_one_piece(st)
    T = truck(st)
    # (the sawn wheel hangs free on its bearings: it does not turn with the beam, so its cut stays upright and its lowest edge is the tyre's own foot)
    place = {"frame": A, "beam": B, "truck": T, "stage": STAGE, "hub": B @ mat((-G.OUTER_X, 0, G.AXLE_Z)) @ mat(R=rot("x", math.radians(st["arc"]))), "spool": A @ mat((G.FACE_X, G.VALVE_Y + G.PORT * st["spool"], G.VALVE_Z))}
    flip = rot("z", math.pi)
    dial, bar = st["dial"], st["bar_at"]
    if dial:
        (x, y, z), r, w = dial
        D, thick = mat((x, y, z), rot("z", w)), max(1.0, r / 0.45)  # (a big dial's post is stouter)
        place.update(dial=D @ mat(R=np.eye(3) * r), needle=D @ mat(R=rot("y", G.dial_angle(st["gauge"] / FULL_DIAL)) * r), post=mat((x, y, st["dial_foot"]), rot("z", w)) @ mat((0, 0.10 * r, 0)) @ mat(R=np.diag([thick, thick, z - 0.94 * r - st["dial_foot"]])))
    if bar:
        K = mat(bar[0], rot("z", bar[1]) * bar[2])
        h, over = G.BAR_H * min(st["bar"], 1.0) * G.BAR_CAP, G.BAR_H * max(st["bar"] - 1.0, 0.0) * G.BAR_CAP
        place.update({"bar": K, "bar needle": K @ mat((0, 0, G.BAR_Z + G.BAR_H * st["bar"] * G.BAR_CAP)), "bar fill": K @ mat((0, -0.012, G.BAR_Z - 0.028), np.diag([0.150, 0.050, max(h + 0.028, 1e-3)])),
                      "bar over": K @ mat((0, -0.012, G.BAR_Z + G.BAR_H * G.BAR_CAP), np.diag([0.150, 0.050, max(over, 1e-3)]))})
    lamps = [1 if i < st["axles"] else 0 for i in range(4)]
    for name in show:
        if name in SCENERY:
            out[name] = mat()
            continue
        if name in FRONT_WHEEL and st["front"] <= 0.01 or name in _HALVES and whole or name == "Lift wheel L" and not whole:
            continue
        how, part = PARTS[name][1], PARTS[name][2]
        i = int(name.split()[-1]) - 1 if name.split()[-1].isdigit() else 0
        m = place.get(how)
        if how == "wheel":
            s = -1 if name.endswith("L") else 1
            m = B @ mat((s * G.OUTER_X, 0, G.AXLE_Z)) @ mat(R=rot("x", math.radians(G.PHASE + st["spin"])) @ (flip if s < 0 else np.eye(3)))
        elif how == "roll":
            s = -1 if name.endswith("L") else 1
            y, x = (G.TG.STEER_Y - G.YL, G.TG.STEER_X) if part == "steer_wheels" else (WHEELS[name][1], G.OUTER_X)
            m = A @ mat((s * x, y, G.AXLE_Z)) @ mat(R=rot("x", math.radians(st["roll"])) @ (flip if s < 0 else np.eye(3)))
        elif how == "bar over" and st["bar"] <= 1.0005:
            continue
        elif how == "model":
            m = mat(st["model_at"][0], rot("z", st["model_at"][1]))
        elif how in ("counter", "count", "counter post"):
            c = STAGE @ mat((0, BOARD_Y, COUNT_Z), np.eye(3) * BOARD_K)
            if how == "count" and not lamps[i]:
                continue
            m = c if how == "counter" else c @ mat((G.COUNT_X[i], 0, 0)) if how == "count" else STAGE @ mat((0, BOARD_Y, 0), np.diag([1, 1, COUNT_Z - 0.09]))
        elif how in ("wide", "wide fill"):
            c = STAGE @ mat((0, BOARD_Y, WIDE_Z), np.eye(3) * BOARD_K)
            m = c if how == "wide" else c @ mat((-G.W_HALF + 5e-4, -0.004, 0), rot("y", math.pi / 2) @ np.diag([0.094, 0.030, max(2 * G.W_HALF * st["legal"] / G.W_SCALE, 1e-3)]))
        elif how == "L":
            (y, z), eye = L_AT, st["cam"]["loc"]
            way = (y - eye[1]) / (STAGE[1, 3] - G.TRUCK_K * (G.OUTER_X + 0.04) - eye[1])  # (it stands a hand in front of the wheels: moved over so that the lens sees its ends on their middles)
            x0, x1, x2 = (eye[0] + (STAGE[0, 3] + G.span_x(v) - eye[0]) * way for v in (0.0, st["feet"], 20.0))
            lie, high = lambda s: rot("y", s * math.pi / 2), G.DECK_Z + G.TRUCK_K * G.AXLE_Z - z + 0.030  # noqa: E731
            m = {"L tick 1": mat((x0, y, z - 0.030), np.diag([0.006, 0.006, high])), "L tick 2": mat((x1, y, z - 0.030), np.diag([0.006, 0.006, high]))}  # (up to the middles of the wheels it is taken from)
            if x1 - x0 > 0.12:
                m.update({"L line": mat((x0 + 0.03, y, z), lie(1) @ np.diag([0.010, 0.010, x1 - x0 - 0.06])), "L head 1": mat((x0 + 0.046, y, z), lie(-1) @ np.diag([0.046, 0.046, 0.046])), "L head 2": mat((x1 - 0.046, y, z), lie(1) @ np.diag([0.046, 0.046, 0.046]))})
            if st["extra"] > 0.02:
                m["L more"] = mat((x2, y, z), lie(1) @ np.diag([0.020, 0.020, (x1 - 0.046 - x2) * st["extra"]]))
            m = m.get(name)
        elif how == "car":
            k = max(0.0, min(1.0, st["cars"] - i))
            if k <= 0.02:
                continue
            m = STAGE @ mat((*G.CAR_AT[i], G.SCALE_TOP + G.TINY), rot("z", CAR_TURN) * (0.08 + 0.92 * ease(k)))  # (it grows where it stands: its tyres never leave the deck)
        elif how == "big":
            m = mat(st["big_at"][0], rot("z", st["big_at"][1])) @ mat((0, 0, G.R * st["big"] + G.TINY)) @ mat(R=np.eye(3) * st["big"])
        elif how in ("fuel", "fuel fill"):
            c = STAGE @ mat(FUEL_AT[0], rot("z", FUEL_AT[1]) * FUEL_AT[2])
            m = c if how == "fuel" else c @ mat((0, -0.003, G.FUEL_Z - 0.007), np.diag([0.072, 0.020, max(G.FUEL_H * st["fuel"] + 0.007, 1e-3)]))
        elif how in ("tread", "tread stand"):
            c = STAGE @ mat(TREAD_AT[0], rot("z", TREAD_AT[1]))
            m = c @ mat((0, 0, G.PIECE_Z + G.TINY - G.piece_low() * G.PIECE_K), np.eye(3) * G.PIECE_K) if how == "tread" else c
        elif how == "load":
            m = load_arrow(st, i)
        elif how == "patch":
            x, y = PATCH_AT[i]
            k = st["patches"] * (1.0 if i >= 2 else st.get("spread", 1.0) * (st["gap"] < 0.05))
            m = A @ mat((x, y, 5e-4), np.diag([1.45 * k, 1.75 * k, 1.0])) if k > 0.02 else None
        elif how == "drag":
            k = st["drag"]  # (it stands beside the tyre's foot and grows backward, against the way it rolls)
            m = A @ mat((-G.OUTER_X - 0.22, -0.20 - 0.86 * k, 0.17)) @ mat(R=np.array([[0, -1, 0], [0, 0, 1.0], [-1, 0, 0]]) @ np.diag([0.30, 0.30, 0.86 * k])) if k > 0.02 else None
        elif how == "air":
            m = air(st, name.split()[0], i)
            m = None if m is None else A @ m
        elif how == "gap":
            g = st["gap"] * G.IN
            if g < 0.012 or not st["measure"]:
                continue
            x, y = GAP_AT
            far = max(1.0, math.dist(st["cam"]["loc"], st["cam"]["target"]) / 3.3)  # (as thick in the picture from farther off)
            h, thick = min(0.045 * far, 0.42 * g), 0.011 * far
            wide, turn = 0.24 * min(far, 1.25), rot("z", facing(st) - math.pi / 2)  # (its two ends lie across the picture)
            m = A @ {"Gap line": mat((x, y, h * 0.8), np.diag([thick, thick, g - 1.6 * h])), "Gap head 1": mat((x, y, h), rot("x", math.pi) @ np.diag([0.75 * h, 0.75 * h, h])), "Gap head 2": mat((x, y, g - h), np.diag([0.75 * h, 0.75 * h, h])),
                     "Gap tick 1": mat((x, y, 0.0004), turn @ np.diag([wide, 0.012, 0.004])), "Gap tick 2": mat((x, y, g - 0.002), turn @ np.diag([wide, 0.012, 0.004]))}[name]
        elif how == "arc":
            m = A @ mat((-G.BEAM_X - 0.100, *G.PIVOT)) if st["sweep"] > 14 else None
        if m is not None:
            out[name] = m
    return out


BOARD_K, WIDE_Z, COUNT_Z = 1.55, 1.62, 1.892  # the bridge's board over its truck: the allowed weight's bar, the axles counted above it
BOARD_Y = 0.46  # and it stands on two posts of its own behind the bridge
L_AT = (-G.DECK_HALF - 0.030, G.DECK_Z - 0.085)  # the dimension line: in front of the girder, under the axles it is taken from (y, z)
GAP_AT = (-G.OUTER_X, 0.055)  # the gap's dimension line: in front of the sawn face, under the tyre's middle
CAR_TURN = math.radians(-143.0)  # the four cars' own turn on the scale: their noses to the lens, to the picture's left
FUEL_AT = ((-0.46, -0.10, 0.0), math.radians(-6.0), 1.75)  # (its place on the stage, its turn, its size)
TREAD_AT = ((0.26, 0.02, 0.0), math.radians(-32.0))


# ---------------------------------------------------------------- groups: what a shot is about

ALL = lambda V: np.ones(len(V), bool)  # noqa: E731
NEAR = lambda V: V[:, 0] < 0  # noqa: E731  (the driver's side: the side to the lens)
GROUPS = {
    "truck": [("Exhaust", ALL), ("Mirrors", ALL), ("Container", ALL), ("Truck frame", ALL), ("Bumper", ALL), ("Steer wheel L", ALL), ("Drive wheel 1L", ALL), ("Drive wheel 2L", ALL), ("Lift wheel L", ALL)],
    "beam": [("Beam", NEAR), ("Hanger", NEAR)], "hanger": [("Hanger", NEAR), ("Pivot", NEAR)],
    "ride spring": [("Ride bellows", NEAR), ("Ride top", NEAR), ("Ride seat", NEAR)], "lift spring": [("Lift bellows", NEAR), ("Lift top", NEAR), ("Lift seat", NEAR)],
    "valve": [("Valve", ALL)], "spool": [("Spool", ALL)], "gauge": [("Dial", ALL)], "rav4": [(f"Car {i + 1}", ALL) for i in range(4)],
    "weight bar": [("Bar frame", ALL), ("Bar ticks", ALL)], "bridge diagram": [("Bridge", ALL), ("Container", ALL), ("Cab paint", ALL), ("L line", ALL), ("W case", ALL)], "axle counter": [("Counter", ALL)], "span line": [("L line", ALL), ("L tick 1", ALL), ("L tick 2", ALL)], "weight line": [("W case", ALL), ("W ticks", ALL), ("Counter", ALL)],
    "tire": [("Big tyre", ALL)], "fuel gauge": [("Fuel frame", ALL)], "tread": [("Wear tyre", ALL)], "model axle": [("Model tyres", ALL), ("Model rims", ALL)],
    "lift axle": [("Hanger", NEAR), ("Beam", NEAR), ("Ride bellows", NEAR), ("Lift bellows", NEAR), ("Sawn tyre", ALL), ("Axle", NEAR)],
    "drive wheel": [("Drive wheel 1L", ALL)], "load arrows": [(n, ALL) for n in LOAD], "gap line": [("Gap line", ALL), ("Gap tick 1", ALL), ("Gap tick 2", ALL)], "cargo": [("Cargo", lambda V: V[:, 2] > 2.2)], "drag arrow": [("Drag", ALL)],
    "lit wheels": [("Lift wheel L", ALL), ("Drive wheel 2L", ALL)],  # (the two near ones over their lit patches)
}
WHEEL = {"whole": [("Lift wheel L", ALL)], "sawn": [("Sawn tyre", ALL), ("Sawn rim", ALL)]}
_SPRING = ("Ride hoops", "Lift hoops", "Beam", "Hose ride", "Hose lift")
# a subject's own other parts, which cannot stand in its way (they add no points)
OWN = {"gauge": DIAL, "weight bar": BAR + ("Bar over",), "wheel": SAWN_WHEEL + FRONT_WHEEL + ("Axle", "Axle nuts"), "ride spring": _SPRING, "lift spring": _SPRING, "valve": AIR_PARTS, "spool": AIR_PARTS, "beam": ("Hanger", "Hanger bolts", "Pivot", "Bushing", "Beam", "Axle"), "hanger": ("Hanger bolts", "Beam", "Bushing"),
       "bridge diagram": BRIDGE[1:] + ("L more", "Cargo"), "span line": ("L head 1", "L head 2", "L more"), "gap line": GAP_LINE, "lit wheels": PATCHES, "weight line": ("W back", "W case", "W ticks", "W fill", "Counter", "Count 1", "Count 2", "Count 3", "Count 4", "Counter post"), "axle counter": ("Counter", *(f"Count {i + 1}" for i in range(4))), "fuel gauge": ("Fuel frame", "Fuel back", "Fuel ticks", "Fuel pump", "Fuel fill"), "tread": ("Wear line",), "rav4": tuple(f"Car {i + 1}" for i in range(4)),
       "lift axle": (*ASSEMBLY, *AIR_PARTS, *SAWN_WHEEL), "drive wheel": (), "truck": tuple(n for n in TRUCK if n not in SCENERY) + ("Cargo", "Cab guard"), "tire": (), "model axle": MODEL, "cargo": ("Container",)}


def group(st, name):
    if name == "wheel":
        return WHEEL["whole" if in_one_piece(st) else "sawn"]
    return GROUPS[name]


@functools.lru_cache(maxsize=None)
def _own(obj, keep, key=None):
    V = _shaped(obj, key) if key is not None else np.asarray(mesh(obj)[0])
    return V[keep(V)]


def group_points(st, name, P=None) -> np.ndarray:
    P = P or pose(st)
    out = []
    for o, keep in group(st, name):
        if o in P:
            V = _own(o, keep, shape_key(st, o) if o in SHAPES else None)
            out.append(V @ P[o][:3, :3].T + P[o][:3, 3])
    return np.concatenate(out) if out else np.zeros((0, 3))


# subject: (object, its axis in its own frame, the middle of its face and a point on its rim to follow, metres)
TURNS = {"drive wheel": ("Drive wheel 1L", (1, 0, 0), (0.12, 0, 0), (0.12, 0, 0.40))}
SPIN_KEY = {"drive wheel": "roll"}


def turns(st, name):
    return TURNS.get(name) if st["set"] == "road" else None


def true_rate(a, b, name, fps):
    """The turn the pose is asked for, in degrees a second about the part's own axis (the left wheel's points the other way)."""
    return -(b[SPIN_KEY[name]] - a[SPIN_KEY[name]]) * fps


# ---------------------------------------------------------------- what sits on what

ANCHORS = ("road", "floor")
JOINTS = [dict(a=a, b=b) for a, b in [
    ("slab", "floor"), ("stand", "slab"), ("frame", "stand"), ("hanger", "frame"), ("pivot", "hanger"), ("bushing", "pivot"), ("beam", "bushing"), ("axle", "beam"), ("ride_spring", "frame"), ("ride_spring", "beam"), ("bracket", "frame"), ("lift_spring", "bracket"), ("lift_spring", "beam"),
    ("valve", "frame"), ("hoses", "valve"), ("drive_springs", "frame"), ("drive_axles", "drive_springs"), ("drive_wheels", "drive_axles"), ("lift_wheels", "axle"), ("drive_wheels", "slab"), ("drive_wheels", "road"),
    ("steer_axle", "frame"), ("steer_wheels", "steer_axle"), ("steer_wheels", "road"), ("cab", "frame"), ("bumper", "frame"), ("side_tanks", "frame"), ("steps", "side_tanks"), ("exhaust", "frame"), ("cab_guard", "frame"), ("drive_fenders", "frame"), ("mirrors", "cab"),
    ("hoist", "frame"), ("container", "hoist"), ("cargo", "container"), ("tail", "frame"), ("mud_flaps", "frame"),
    ("dial", "floor"), ("bar", "floor"), ("model", "floor"), ("piers", "floor"), ("bridge", "piers"), ("drive_wheels", "bridge"), ("steer_wheels", "bridge"), ("counter", "floor"), ("wide_bar", "counter"), ("scale_deck", "floor"), ("cars", "scale_deck"), ("big_tyre", "floor"), ("fuel_gauge", "floor"), ("tyre_stand", "floor"), ("wear_tyre", "tyre_stand"),
]]
# pairs whose surfaces may cross: welded, pressed, bolted or clamped together
SEATS = {frozenset(p) for p in [("axle", "beam"), ("hanger", "pivot"), ("pivot", "bushing"), ("bushing", "beam"), ("hanger", "frame"), ("bracket", "frame"), ("valve", "frame"), ("hoses", "valve"), ("hoses", "ride_spring"), ("hoses", "lift_spring"), ("lift_wheels", "axle"), ("drive_wheels", "drive_axles"),
                                 ("drive_axles", "drive_springs"), ("drive_springs", "frame"), ("steer_axle", "frame"), ("steer_wheels", "steer_axle"), ("cab", "frame"), ("bumper", "frame"), ("side_tanks", "frame"), ("steps", "side_tanks"), ("exhaust", "frame"), ("cab_guard", "frame"),
                                 ("drive_fenders", "frame"), ("mirrors", "cab"), ("cab_guard", "exhaust"), ("steps", "cab"), ("side_tanks", "cab"), ("exhaust", "cab"), ("cab_guard", "cab"), ("drive_axles", "frame"), ("hoist", "frame"), ("container", "hoist"), ("cargo", "container"), ("tail", "frame"),
                                 ("mud_flaps", "frame"), ("mud_flaps", "drive_fenders"), ("bumper", "cab"), ("wide_bar", "counter"), ("dial", "slab")]}


GROUND = {"road": "road", "cut": "slab", "stage": "bridge"}  # what the wheels stand on


def joints(st) -> list:
    """The seats asked for in this picture: the wheels stand on the road, its sawn piece or the bridge (the lift wheels when their axle is down), and
    the gauge on whatever it was set down on."""
    ground = GROUND[st["set"]]
    out = [j for j in JOINTS if not (j["a"] in ("drive_wheels", "steer_wheels") and j["b"] in GROUND.values() and j["b"] != ground)]
    if st["gap"] <= 0:
        out.append(dict(a="lift_wheels", b=ground))
    if st["dial"] and st["dial_foot"] > 0:
        out = [dict(a="dial", b="slab" if st["set"] == "cut" else "scale_deck") if j["a"] == "dial" else j for j in out]
    if st["bar_at"] and st["bar_at"][0][2] > 0:
        out = [dict(a="bar", b="slab") if j["a"] == "bar" else j for j in out]
    return out
