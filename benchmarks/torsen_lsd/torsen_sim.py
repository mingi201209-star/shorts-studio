"""EP.78. Where every part is at a timeline state, and what the picture is about: matrices, groups, load arrows, seats. Pure numpy.

Nothing here simulates anything: a state is a handful of numbers, and there is no liquid. The gears turn in slow motion, never by more than
STEP_SHARE of the way from one tooth to the next in a frame. The opened units are drawn as one sees them riding along with their housing: it stands
still, one side gear turns one way and the other the other way, as the two wheels' speeds part. The wheels are drawn as the road sees them."""

from __future__ import annotations

import functools
import math

import numpy as np

from . import torsen_geom as G

FPS = 24
K = G.K
STEP_SHARE = 0.4  # of a tooth's (or a tread block's) spacing: the most anything is drawn turning in a frame
BIAS, LOW = 4.0, 1.0  # the example's torque bias ratio, the ice wheel's own torque (the unit)

ease = lambda x: (lambda u: u * u * (3 - 2 * u))(max(0.0, min(1.0, x)))  # noqa: E731


def mat(t=(0, 0, 0), R=None):
    m = np.eye(4)
    if R is not None:
        m[:3, :3] = R
    m[:3, 3] = t
    return m


rx = lambda d: G.rot("x", math.radians(d))  # noqa: E731
rz = lambda d: G.rot("z", math.radians(d))  # noqa: E731

# ---------------------------------------------------------------- the pose

PULLED = 190.0  # how far up and out the last pair of element gears comes from
SWAP = 330.0  # how far the plate pack slides away
LOW_PLACES = {"Bar low": "low", "Bar high": "high"}


def props(st) -> dict:
    """{prop: (x, y, degrees it is turned about the upright)} of what is added to the set in this shot, in the station's units."""
    return {p[0]: tuple(p[1:]) for p in st["props"]}


def element_turn(deg, s, side) -> float:
    """An element gear's own angle for the left side gear's angle (both about their frames' x): four times it, the other way, in step with the
    teeth of the side gear it meshes with (s: -1 the left one, 1 the right one, which turns against it)."""
    helix = math.degrees(G.TAN_SIDE / G.R_SIDE)
    return -150.0 - 4.0 * ((deg - 90.0) + (side if s < 0 else -side) - helix * s * G.EL_X)


def element_place(st, deg, s):
    """(its middle, its rotation) in the unit's frame. The pressed gears move along their own axes, the two of a pair against each other, and turn
    with it as a screw does: the teeth stay in mesh."""
    n, t = G.across(deg)
    push = -s * (G.THRUST - 2 * G.LIFT) * st["wedge"]
    out = PULLED * (1 - st["seated"]) if deg == G.PAIRS[0] else 0.0
    turn = element_turn(deg, s, -st["side"]) - math.degrees(push / (G.TAN_SIDE * G.R_EL))
    return np.array([s * G.EL_X, 0, 0]) + (G.CENTRE + out) * n + push * t, G.element_frame(deg) @ rx(turn)


def pack_places(st) -> dict:
    """{part: (x of its left face, or its middle; its stretch along x)} of the plate pack: everything is stacked from the nut inward, the spring takes what is left."""
    room = G.SPREAD * (1 - st["stack"])
    paper = G.PAPER_T * (1 - 0.75 * st["worn"])
    out, n = {}, 0
    x = G.NUT_X - 2.6 * st["preload"] + room * 9
    out["Pack nut"] = (x, 1.0)
    for i in range(G.STEELS + G.FRICTIONS):
        x -= room + G.LIFT
        k = i // 2
        if i % 2 == 0:
            x -= G.STEEL_T + 0.03
            out[f"Steel plate {G.STEELS - 1 - k}"] = (x, 1.0)
        else:
            k = G.FRICTIONS - 1 - k
            x -= paper
            out[f"Paper {k}r"] = (x, paper)
            x -= G.CORE_T / 2 + G.LIFT
            out[f"Friction core {k}"] = (x, 1.0)
            x -= G.CORE_T / 2 + G.LIFT + paper
            out[f"Paper {k}l"] = (x, paper)
        n += 1
    out["Spring"] = (G.WALL_X + G.LIFT, x - G.WALL_X - 2 * G.LIFT)
    return out


def trace_height(i, broken_at) -> float:
    """The sensor's wave at step i: even teeth, until the plates' drag spoils it."""
    if i < broken_at:
        return 0.86 if i % 4 < 2 else 0.12
    j = i - broken_at
    return (0.12, 0.12, 0.48, 0.12, 0.92, 0.92, 0.92, 0.30, 0.12, 0.70, 0.12, 0.40)[j % 12]


def trace_way(st) -> tuple:
    """The sensor's wave as one line on its strip: ({k: its stretch, from one step's middle to the next's, (x0, z0, x1, z1)}, {k: a bend between
    two of them, (x, z)}), in units from the strip's middle. The strip moves on by `wave` steps; a step keeps its number, so its stretch keeps its object."""
    n = G.TRACE_N
    at = lambda i: np.array([(i - st["wave"] + 0.5 - n / 2) * G.TRACE_W, (2 * trace_height(i, st["broken_at"]) - 1) * G.TRACE_H])  # noqa: E731
    half, lines, bends = n * G.TRACE_W / 2, {}, {}
    for i in range(math.floor(st["wave"] - 0.5), math.ceil(st["wave"] + n - 0.5)):
        a, b = at(i), at(i + 1)
        cut = lambda x: a + (b - a) * (x - a[0]) / (b[0] - a[0])  # noqa: B023, E731
        p, q = cut(max(a[0], -half)), cut(min(b[0], half))
        if q[0] - p[0] > 0.02:
            lines[i % (n + 1)] = (*p, *q)
        if -half + G.TRACE_LINE / 2 < b[0] < half - G.TRACE_LINE / 2:
            bends[(i + 1) % (n + 1)] = tuple(b)
    return lines, bends


def bar_boxes(st) -> dict:
    """{bar: (its middle, its foot, its height)} on their boards, in units over the board's foot."""
    out = {}
    if "bars" in props(st) or "tall bars" in props(st):
        lo, hi = st["low"] * G.UNIT, st["high"] * G.UNIT
        s = st["stacked"]
        up, over = ease(min(1.0, 2 * s)), ease(max(0.0, 2 * s - 1))
        out["Bar low"] = (-G.COL_X * (1 - ease(s)), 0.0, lo)
        out["Bar high"] = (G.COL_X * (1 - over), (lo + G.LIFT) * up, hi)
        if s > 0 and st["bars_from"] == "side":  # (parting: straight out to the sides, then down)
            out["Bar low"] = (-G.COL_X * (1 - s), 0.0, lo)
    if "towers" in props(st):
        for t, x, lo, hi in (("open", -27.0, 1.0, 1.0), ("torsen", 27.0, 1.0, st["tower"] * BIAS)):
            g = st["tower_all"]
            out[f"Tower {t} low"] = (x, 0.0, lo * g * G.UNIT)
            out[f"Tower {t} high"] = (x, lo * g * G.UNIT + G.LIFT, hi * g * G.UNIT)
    if "meter" in props(st):
        out["Meter bar"] = (0.0, 0.0, st["resist"] * G.UNIT)
    return {k: v for k, v in out.items() if v[2] > 0.25}


def corner_angle(st) -> float:
    return G.PATH[0] + st["way"] * (G.PATH[1] - G.PATH[0])


def pose(st) -> dict:
    """{object: 4 x 4 world matrix} of what is shown (metres)."""
    base = np.asarray(G.STATIONS[st["set"]], float)
    out = {"Bench": mat()}

    def put(name, p=(0, 0, 0), R=None):
        if name not in st["hide"] and G.parts()[name][2] not in st["hide"]:
            out[name] = mat((base + p) * K, R)

    def pack(at):
        for n in ("Basket", "Basket stand", "Pack stands"):
            put(n, at)
        turn = rx(-st["slip"])
        put("Pack hub", at, turn)
        put("Tone ring", at, turn)
        for n, (x, k) in pack_places(st).items():
            stretch = np.diag([k, 1.0, 1.0])
            put(n, np.add(at, (x, 0, 0)), turn @ stretch if n.startswith(("Steel", "Pack nut")) else stretch)

    set_ = st["set"]
    if set_ == "unit":
        for n in ("Housing", "Ring gear", "Thrust washers", "Unit stands", "Unit ice", "Unit base", "Unit dry"):
            put(n)
        put("Side gear left", R=rx(-st["side"]))
        put("Side gear right", R=rx(st["side"]))
        for n, deg, s in G.ELEMENTS:
            put(n, *element_place(st, deg, s))
        put("Unit wheel left", (-G.WHEEL_X, 0, 0), rx(-st["ice"]))
        put("Unit wheel right", (G.WHEEL_X, 0, 0), rx(-st["dry"]))
        if st["swapped"] < 1.0:
            pack((-SWAP * st["swapped"], -128.0, 0.0))
    elif set_ == "open":
        for n in ("Open case", "Open ring", "Cross pin", "Open stands", "Open end stands", "Fork rail"):
            put(n)
        t, half = -st["side"], 180.0 / G.OD.TEETH
        put("Bevel left", R=rx(t))
        put("Bevel right", R=rx(-t))
        put("Spider top", R=rz(t + half))
        put("Spider low", R=G.rot("y", math.pi) @ rz(t + half))
        off = (-G.COLLAR_OFF * (1 - st["locked"]), 0, 0)
        put("Collar", off, rx(t))
        put("Fork", off)
    elif set_ == "pack":
        pack((0, 0, 0))
    elif set_ == "axle":
        y = st["creep"]
        put("Axle ice")
        put("Axle dry")
        put("Axle case", (0, y, 0))
        for side, s, turn, up in (("left", -1, st["ice"], st["lift"] * G.LIFT_Z), ("right", 1, st["dry"], 0.0)):
            put(f"Upright {side}", (0, y, 0))
            put(f"Caliper {side}", (0, y, up))
            put(f"Pad {side}", (-s * G.PAD_GAP * (1 - st["brake"]), y, up))
            put(f"Hub {side}", (0, y, up), rx(-turn))
            put(f"Wheel {side}", (s * G.AX_WHEEL, y, up), rx(-turn))
            put(f"Inner stub {side}", (0, y, 0), rx(-turn))
            a, b = np.array([s * G.BALL_IN, y, 0.0]), np.array([s * G.BALL_OUT, y, up])
            d = b - a
            put(f"Half shaft {side}", a, G.rot("y", -math.atan2(d[2], d[0])) @ rx(-turn) @ np.diag([np.linalg.norm(d), 1.0, 1.0]))
    elif set_ == "corner":
        for n in ("Corner floor", "Inner line", "Outer line", "Corner post"):
            put(n)
        a = corner_angle(st)
        R = rz(a)
        put("Corner axle", R=R)
        for n, r in (("Corner wheel in", G.RIN), ("Corner wheel out", G.ROUT)):
            put(n, R @ np.array([r, 0, G.CZ]), R @ rx(-st["roll"]))
        step = (G.PATH[1] - G.PATH[0]) / G.SKID_N
        first = G.PATH[0] + st["scrub_from"] * (G.PATH[1] - G.PATH[0])
        for k in range(G.SKID_N):
            at = first + k * step
            if at + step <= a + 1e-9 and st["scrub_from"] < 1:
                put(f"Skid {k:02d}", R=rz(at))
    for kind, (x, y, turn) in props(st).items():
        Z = rz(turn)
        foot = np.array([x, y, -base[2]])

        def stand(name, p=(0, 0, 0), R=np.eye(3)):
            put(name, foot + Z @ np.asarray(p, float), Z @ R)

        if kind in ("bars", "tall bars", "towers", "meter"):
            up = {"tall bars": G.TALL_Z, "meter": G.METER_Z}.get(kind, G.BOARD_Z)
            stand({"bars": "Bar board", "tall bars": "Tall board", "towers": "Tower board", "meter": "Meter board"}[kind], (0, 0, up))
            for n, (cx, z, h) in bar_boxes(st).items():
                if n.split()[0] == {"bars": "Bar", "tall bars": "Bar", "towers": "Tower", "meter": "Meter"}[kind]:
                    stand(n, (cx, 0, up + z), np.diag([1.0, 1.0, h]))
            if kind.endswith("bars") and st["bracket"] > 0:
                stand("Bracket", (G.COL / 2 + 0.6 + 14.0 * (1 - st["bracket"]), 0, up))
        elif kind == "abs":
            put("Sensor")
            tx, ty, tz = G.TRACE_AT
            put("Trace board", (tx, ty, tz))
            lines, bends = trace_way(st)
            for k, (x0, z0, x1, z1) in lines.items():
                put(f"Trace {k:02d}", (tx + x0, ty, tz + z0), G.rot("y", -math.atan2(z1 - z0, x1 - x0)) @ np.diag([math.hypot(x1 - x0, z1 - z0), 1.0, 1.0]))
            for k, (x, z) in bends.items():
                put(f"Trace bend {k:02d}", (tx + x, ty, tz + z))
        elif kind == "crumbs":
            for k in range(G.CRUMBS):
                n = st["crumbs"] - 1.7 * k
                if n <= 0:
                    continue
                q = math.radians(200.0 + 11.0 * ((k * 4) % G.CRUMBS))
                z = (G.FRICTION_R + 0.5) * math.cos(q) - 0.11 * n * n
                p = (-9.0 + 3.0 * ((k * 5) % G.CRUMBS), (G.FRICTION_R + 1.5) * math.sin(q) - 0.35 * n, max(z, -G.AXIS + 0.5))
                put(f"Crumb {k}", p, G.rot("x", 0.4 * n + k) @ G.rot("y", 0.3 * n))
    return out


# ---------------------------------------------------------------- the load arrows: matt paint, straight, each at its own place

STEEL_BLUE, AMBER, RED = (0.028, 0.070, 0.130), (0.190, 0.085, 0.015), (0.085, 0.015, 0.009)
ARROWS = 12


def arrows(st) -> list:
    """[(4 x 4 matrix, colour)] of the arrows: each load is (the point its tip is at, its direction, its length, colour), in its station's units; it lies flat to the lens."""
    out = []
    base = np.asarray(G.STATIONS[st["set"]], float)
    eye = np.asarray(st["cam"]["loc"], float)
    for tip, way, length, colour in st["loads"]:
        if length < 1.5:
            continue
        d = np.asarray(way, float) / np.linalg.norm(way)
        k = length / 17.0
        w = (base + np.asarray(tip, float) - d * 9.0 * k) * K
        up = np.cross(d, eye - w)
        if np.linalg.norm(up) < 1e-6:
            continue
        up /= np.linalg.norm(up)
        m = np.eye(4)
        m[:3, :3] = np.stack([d, -np.cross(up, d), up], 1) * k * K
        m[:3, 3] = w
        out.append((m, tuple(colour)))
    return out[:ARROWS]


CORNERS = np.array([(x, 0, z) for x, z in G.ARROW])


def arrow_points(st) -> np.ndarray:
    out = [CORNERS @ m[:3, :3].T + m[:3, 3] for m, _ in arrows(st)]
    return np.concatenate(out) if out else np.zeros((0, 3))


# ---------------------------------------------------------------- groups: what a shot is about

ALL = lambda V: np.ones(len(V), bool)  # noqa: E731
_front = lambda V: V[:, 1] < 0.5  # noqa: E731  (the sawn faces: they carry the whole outline)
_elements = [n for n, *_ in G.ELEMENTS]
_near = [n for n in _elements if n[8] != "2"]  # (the pair behind is hidden by the side gears)
_teeth = lambda V: (np.abs(V[:, 0]) < 28.0) & (V[:, 1] < 6.0)  # noqa: E731
_discs = [*(f"Steel plate {k}" for k in range(G.STEELS)), *(f"Friction core {k}" for k in range(G.FRICTIONS))]
_open_side = lambda V: V[:, 1] < 2.0  # noqa: E731
_pressed_end = lambda V: (V[:, 0] > G.SPUR_IN - 0.1) & (V[:, 0] < G.SPUR_OUT + 0.1)  # noqa: E731  (the spur end that goes home on the housing's face; its pin is in the iron)
_rim = lambda V: (V[:, 1] < 2.0) & (np.hypot(V[:, 1], V[:, 2]) > G.FRICTION_R - 6.0)  # noqa: E731  (between the plates only their rims are seen, and that is where the lining goes)
GROUPS = {
    "torsen differential": [("Housing", _front), ("Ring gear", _front)],
    "side gears": [("Side gear left", _teeth), ("Side gear right", _teeth)],
    "worm gears": [(n, ALL) for n in _near], "worm gear": [("Element 1A", ALL)], "worm gear end": [("Element 1A", _pressed_end)], "worm gear pair": [("Element 1A", ALL), ("Element 1B", ALL)],
    "ice wheel": [("Unit wheel left", ALL), ("Wheel left", ALL)], "dry wheel": [("Unit wheel right", ALL), ("Wheel right", ALL)], "lifted wheel": [("Wheel left", ALL)], "planted wheel": [("Wheel right", ALL)],
    "both wheels": [("Wheel left", ALL), ("Wheel right", ALL)], "ice": [("Axle ice", ALL)],
    "open differential": [("Open case", _front), ("Open ring", _front)], "spider gears": [("Spider top", ALL), ("Spider low", ALL)],
    "lock collar": [("Collar", ALL)], "lock collar and hub": [("Collar", ALL), ("Open case", lambda V: V[:, 0] < -46.0)],
    "clutch pack": [("Basket", _front)] + [(n, _open_side) for n in _discs], "friction plates": [(f"Friction core {k}", _rim) for k in range(G.FRICTIONS)], "steel plates": [(f"Steel plate {G.STEELS - 1}", ALL)],
    "abs trace": [("Trace board", lambda V: V[:, 2] > -20.0)], "tone ring": [("Tone ring", ALL)],
    "torque bars": [("Bar low", ALL), ("Bar high", ALL)], "low bar": [("Bar low", ALL)], "high bar": [("Bar high", ALL)], "bar board": [("Bar board", lambda V: V[:, 2] > -5.0), ("Tall board", lambda V: V[:, 2] > -5.0)],
    "two axles' bars": [(f"Tower {t} {n}", ALL) for t in ("open", "torsen") for n in ("low", "high")], "resistance bar": [("Meter board", lambda V: V[:, 2] > -5.0)],
    "brake": [("Hub left", lambda V: V[:, 0] < -G.DISC_X[0] + 0.5), ("Caliper left", lambda V: V[:, 2] > 8.0)], "outer tyre": [("Corner wheel out", ALL)], "inner tyre": [("Corner wheel in", ALL)],
    "corner": [("Corner wheel out", ALL), ("Corner wheel in", ALL)], "load arrows": [],
}
TRACES = tuple(f"Trace {q}{k:02d}" for q in ("", "bend ") for k in range(G.TRACE_N + 1))
OWN = {"friction plates": tuple(f"Paper {k}{q}" for k in range(G.FRICTIONS) for q in "lr"), "lock collar": ("Fork", "Bevel left"), "steel plates": ("Pack nut", "Pack hub"), "clutch pack": (*_discs, *(f"Paper {k}{q}" for k in range(G.FRICTIONS) for q in "lr"), "Pack nut", "Spring"), "abs trace": TRACES,
       "worm gears": tuple(_elements), "torsen differential": (), "resistance bar": ("Meter bar",), "bar board": ("Bar low", "Bar high", "Bracket"), "brake": ("Pad left",), "ice wheel": ("Hub left",), "lifted wheel": ("Hub left",), "planted wheel": ("Hub right",), "dry wheel": ("Hub right",)}
# (a subject's own other parts, which cannot stand in its way: they add no points)


def inside(V, keep):
    """The points (metres, in the part's own frame) that a group takes: its rule reads units."""
    return V[keep(V / K)]


def group(st, name):
    return GROUPS[name]


@functools.lru_cache(maxsize=None)
def _own(name):
    return [(obj, inside(G.verts(obj), keep)) for obj, keep in GROUPS[name]]


def group_points(st, name, P=None) -> np.ndarray:
    if name == "load arrows":
        return arrow_points(st)
    P = P or pose(st)
    out = [V @ P[o][:3, :3].T + P[o][:3, 3] for o, V in _own(name) if o in P]
    return np.concatenate(out) if out else np.zeros((0, 3))


# subject: {station: (object, its axis in its own frame, the middle of its face and a point on its rim to follow, in units)}
_x = (1, 0, 0)
_L, _R = ((-14.0, 0, 0), (-14.0, 0.0, 58.0)), ((14.0, 0, 0), (14.0, 0.0, 58.0))
TURNS = {
    "ice wheel": {"unit": ("Unit wheel left", _x, *_L), "axle": ("Wheel left", _x, *_L)}, "lifted wheel": {"axle": ("Wheel left", _x, *_L)},
    "dry wheel": {"unit": ("Unit wheel right", _x, *_R), "axle": ("Wheel right", _x, *_R)}, "planted wheel": {"axle": ("Wheel right", _x, *_R)},
    "steel plates": {"pack": (f"Steel plate {G.STEELS - 1}", _x, (G.STEEL_T, 0, 0), (G.STEEL_T, 0, 34.0))},
}
SPIN_KEY = {"ice wheel": "ice", "lifted wheel": "ice", "dry wheel": "dry", "planted wheel": "dry", "steel plates": "slip"}


def true_rate(a, b, name, fps):
    """The turn the pose is asked for, in degrees a second about the part's own axis (forward is against x)."""
    key = SPIN_KEY[name]
    return -(b[key] - a[key]) * fps


# ---------------------------------------------------------------- what sits on what

ANCHORS = ("bench",)
_axle = [(a.format(s=s), b.format(s=s)) for s in ("left", "right") for a, b in (("upright_{s}", "bench"), ("caliper_{s}", "upright_{s}"), ("hub_{s}", "caliper_{s}"), ("wheel_{s}", "hub_{s}"), ("shaft_{s}", "hub_{s}"), ("shaft_{s}", "stub_{s}"), ("stub_{s}", "axle_case"), ("pad_{s}", "caliper_{s}"))]
_pack = [("basket", "bench"), ("pack_hub", "pack_stands"), ("pack_stands", "bench"), ("steel_plates", "pack_hub"), ("friction_plates", "pack_hub"), ("pack_nut", "pack_hub"), ("spring", "basket")]
BY_SET = {
    "unit": [("unit_stands", "bench"), ("housing", "unit_stands"), ("ring_gear", "housing"), ("side_gear_left", "housing"), ("side_gear_right", "housing"), ("thrust_washers", "housing"), ("element_gears", "housing"),
             ("ice", "ice_base"), ("ice_base", "bench"), ("dry_floor", "bench"), ("ice_wheel", "ice"), ("dry_wheel", "dry_floor"), ("ice_wheel", "side_gear_left"), ("dry_wheel", "side_gear_right")],
    "open": [("open_stands", "bench"), ("open_case", "open_stands"), ("open_ring", "open_case"), ("cross_pin", "open_case"), ("spider_gears", "cross_pin"), ("bevel_left", "open_case"), ("bevel_right", "open_case"), ("lock_collar", "bevel_left"), ("fork", "lock_collar"), ("fork", "fork_rail"), ("fork_rail", "bench")],
    "pack": _pack, "axle": [("axle_case", "bench"), ("ice", "bench"), ("dry_floor", "bench"), ("wheel_right", "dry_floor"), *_axle],
    "corner": [("corner_floor", "bench"), ("corner_post", "corner_floor"), ("corner_axle", "corner_post"), ("corner_wheel_in", "corner_axle"), ("corner_wheel_out", "corner_axle"), ("corner_wheel_out", "corner_floor"), ("corner_wheel_in", "corner_floor")],
}
BY_PROP = {"bars": [("bar_board", "bench"), ("bar_low", "bar_board"), ("bar_high", "bar_board"), ("bracket", "bar_board")], "towers": [("bar_board", "bench"), ("tower_open", "bar_board"), ("tower_torsen", "bar_board")],
           "tall bars": [("bar_board", "bench"), ("bar_low", "bar_board"), ("bar_high", "bar_board"), ("bracket", "bar_board")], "meter": [("meter_board", "bench"), ("meter_bar", "meter_board")], "abs": [("abs_sensor", "bench"), ("trace", "bench")], "crumbs": []}
JOINTS = [dict(a=a, b=b) for a, b in dict.fromkeys([p for v in (*BY_SET.values(), *BY_PROP.values()) for p in v])]
# pairs whose surfaces may cross: a pin pressed into the iron that holds it, a tyre on what it stands on, a shaft in its joint, a ring keyed on a hub
SEATS = {frozenset(p) for p in [
    ("element_gears", "housing"), ("cross_pin", "open_case"), ("ice_wheel", "ice"), ("dry_wheel", "dry_floor"), ("wheel_left", "ice"), ("wheel_right", "dry_floor"), ("corner_wheel_in", "corner_axle"), ("corner_wheel_out", "corner_axle"),
    ("corner_wheel_in", "corner_floor"), ("corner_wheel_out", "corner_floor"), ("corner_wheel_out", "skid_mark"), *((f"shaft_{s}", f"{q}_{s}") for s in ("left", "right") for q in ("stub", "hub")), *((f"pad_{s}", f"caliper_{s}") for s in ("left", "right"))]}


def joints(st) -> list:
    """The seats of the set in the picture; a wheel in the air has none on the ground."""
    out = [*BY_SET[st["set"]], *[j for p in props(st) for j in BY_PROP[p]]]
    if st["set"] == "axle" and st["lift"] <= 0:
        out.append(("wheel_left", "ice"))
    if st["set"] == "unit" and st["swapped"] < 1:
        out += _pack
    if st["set"] == "unit" and st["seated"] < 1:
        out.remove(("element_gears", "housing"))
    return [dict(a=a, b=b) for a, b in out if a not in st["hide"] and b not in st["hide"]]


def in_flight(st) -> tuple:
    """Parts on their way to their seats this frame: the gear pairs coming in (part_contact's `free`)."""
    return ("element_gears",) if st["set"] == "unit" and 0 <= st["seated"] < 1 else ()
