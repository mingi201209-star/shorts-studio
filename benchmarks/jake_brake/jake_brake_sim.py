"""EP.81. Where every part is at a timeline state, and what the picture is about: matrices, groups, seats. Pure numpy.

Nothing here simulates anything: a state is a handful of numbers, each a closed form of time (jake_brake_timeline), and the parts follow from
them by the engine's own equations (jake_brake_motion). The air is drawn as arrows whose places are a fixed table (no random numbers)."""

from __future__ import annotations

import functools
import math

import numpy as np

from . import jake_brake_geom as G
from . import jake_brake_mesh as M
from . import jake_brake_motion as W
from . import jake_brake_road as RD

ROAD_STEP, TYRE_R, HOLE_PITCH, road_camera, road_follow = RD.ROAD_STEP, RD.TYRE_R, RD.HOLE_PITCH, RD.camera, RD.follow
LIFT = G.LIFT


def ease(x):
    u = max(0.0, min(1.0, x))
    return u * u * (3 - 2 * u)


def eased_distance(f, a, b, share=0.45):
    """Frames' worth of turning by frame f of a wheel that runs at full pace to frame a and is slowed to `share` of it by frame b."""
    n = max(b - a, 1e-6)
    v = max(0.0, min(1.0, (f - a) / n))
    return f - (1 - share) * (n * (v ** 3 - v ** 4 / 2) + max(0.0, f - b))


def mat(t=(0, 0, 0), R=None, s=None):
    m = np.eye(4)
    if R is not None:
        m[:3, :3] = R
    if s is not None:
        m[:3, :3] = m[:3, :3] @ np.diag(np.broadcast_to(np.asarray(s, float), 3))
    m[:3, 3] = t
    return m


# ---------------------------------------------------------------- the sets: where each stands in the garage, and its scale

K = 0.0025  # metres of scene to a part millimetre (benchmarks/detail/params.UNIT): every mesh but the truck's is built at this
ENGINE_K, LINE_K = 0.00135, 0.00100
BENCH = {  # set: (metres a millimetre, its origin)
    "cyl": (K, (0.0, 0.0, -G.FLOOR * K)), "dash": (K, (0.0, 0.0, -G.FLOOR * K)), "drum": (K, (0.0, 0.0, -G.DRUM_FLOOR * K)), "chart": (K, (0.0, 0.0, -G.CHART_FLOOR * K)),
    "engine": (ENGINE_K, (0.0, 0.0, -G.E_STAND * ENGINE_K)), "line": (LINE_K, (-0.75, -0.35, -G.LINE_FLOOR * LINE_K)),
}
SETS = (*BENCH, "road")


def unit(set_) -> float:
    return BENCH[set_][0] if set_ in BENCH else 1.0


@functools.lru_cache(maxsize=None)
def base(set_) -> np.ndarray:
    """A set's own millimetres to the scene's metres (the road's panel moves with the truck: panel_base)."""
    k, at = BENCH[set_]
    return mat(at, None, k)


def world(set_, p) -> np.ndarray:
    """A point of a set in the scene."""
    if set_ == "road":
        return np.asarray(p, float)
    return (base(set_) @ np.append(np.asarray(p, float), 1.0))[:3]


def panel_base(clock) -> np.ndarray:
    return RD.base(clock) @ RD.panel()


# ---------------------------------------------------------------- the air's arrows

ARROWS = 36


@functools.lru_cache(maxsize=None)
def _seeds() -> np.ndarray:
    """(x, y, height 0..1, 0..1) of each arrow: an even scatter (a plastic-number lattice), in three rows behind the saw's plane."""
    g = 1.32471795724
    n = np.arange(1, ARROWS + 1)
    u, v = (0.5 + n / g) % 1, (0.5 + n / g ** 2) % 1
    y = np.array([-21.0, -9.0, 5.0])[n % 3]
    half = np.sqrt((W.BORE_R - 9.0) ** 2 - y ** 2)
    return np.stack([(2 * u - 1) * half, y, v, (0.5 + n * 0.754877666) % 1], 1)


def air_box(theta) -> tuple:
    """The heights (mm) between which the arrows stand: over the piston, under the head."""
    return float(W.crown_z(theta)) + 2.0, -3.0


COIL_TURNS, COIL_HALF = 2.5, 47.0  # the spring the arrows wind into: turns along the bore, and half its length (mm)
COIL_BACK = -12.0  # (the coil's middle, behind the saw's plane)
LANE = 8.5  # how far each of the two files of escaping arrows keeps from the port's middle (mm)
OUT_S = 1.15  # seconds an arrow takes from the valve past the pipe's end
IN_S = 0.62  # and from the pipe back in to the valve
TO_VALVE_S = 0.16
APART_S = 0.12  # the least time between two arrows of a file: they move a third of their distance a frame; at more than half the stream would seem to run backward


@functools.lru_cache(maxsize=None)
def _way_out(side):
    """One file's way: round the open valve's head (side 1: on its right, -1: on its left and then behind its stem), along that side of the
    port, out through the pipe."""
    P = M.smooth_line([(x, z) for x, z, _ in G._PORT[:-1]] + [(330.0, G.PORT_Z)], 60)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    P = P + side * LANE * np.stack([T[:, 1], -T[:, 0]], 1)
    P = P[np.maximum.accumulate(P[:, 1]) >= 22.0]
    x = W.VALVE_X
    return np.concatenate([[(x + side * 25.5, G.CUT + 5, -5.5), (x + side * 19.0, G.CUT + 5, 2.0), (x + side * 11.0, G.CUT + 8, 12.0)], np.stack([P[:, 0], np.full(len(P), G.CUT + 10.0), P[:, 1]], 1)])


@functools.lru_cache(maxsize=None)
def _coil_order() -> np.ndarray:
    """Each arrow's place (rank 0 .. ARROWS-1) along the coil: taken in the order the arrows stand across the bore, so a short way apart
    they stay neighbours as they wind in."""
    return np.argsort(_seeds()[:, 0], kind="stable")


@functools.lru_cache(maxsize=None)
def _files() -> list:
    """(side, place in its file, how far it stands from the valve) of each arrow: half of them go round either side, the nearest first."""
    S = _seeds()
    far = {side: np.hypot(S[:, 0] - _way_out(side)[0, 0], S[:, 1] - _way_out(side)[0, 1]) for side in (1, -1)}
    right = set(np.argsort(far[1] - far[-1], kind="stable")[:ARROWS // 2].tolist())
    out = [None] * ARROWS
    for side in (1, -1):
        mine = [i for i in range(ARROWS) if (i in right) == (side == 1)]
        for k, i in enumerate(sorted(mine, key=lambda i: far[side][i])):
            out[i] = (side, k, float(far[side][i]))
    return out


def _along(path, u):
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    s = np.clip(u, 0, 1) * L[-1]
    p = np.array([np.interp(s, L, path[:, k]) for k in range(3)])
    a, b = (np.array([np.interp(min(max(s + d, 0), L[-1]), L, path[:, k]) for k in range(3)]) for d in (-4.0, 4.0))
    return p, (b - a) / np.linalg.norm(b - a)


def _toward(d):
    """The turn that lays +z along d."""
    d = np.asarray(d, float) / np.linalg.norm(d)
    x = np.cross([0, 1.0, 0], d)
    x = x / np.linalg.norm(x) if np.linalg.norm(x) > 1e-6 else np.array([1.0, 0, 0])
    return np.stack([x, np.cross(d, x), d], 1)


def _blend_turn(A, B, w):
    """Between two turns: the smoothly rotated first two axes, made square again."""
    z = A[:, 2] * (1 - w) + B[:, 2] * w
    if np.linalg.norm(z) < 0.2:
        z = z + 0.4 * A[:, 0]
    return _toward(z)


def _grown(path, u) -> float:
    """An arrow's size along the way out: small between the valve and its seat, full in the port."""
    return 0.70 + 0.55 * ease(u * np.linalg.norm(np.diff(path, axis=0), axis=1).sum() / 34.0)


def arrows(st) -> list:
    """[(number, place, turn, size, brightness)] of every arrow in the sawn cylinder."""
    if st["air"] <= 0 or st["set"] not in ("cyl", "dash"):
        return []
    lo, hi = air_box(st["theta"])
    tight = float(W.squeezed(st["theta"]))
    size = 1.42 - 0.52 * tight
    room = max(hi - lo - 9.0 * size, 0.0)
    out = []
    for i, (x, y, w, _) in enumerate(_seeds()):
        side, k, far = _files()[i]
        if st["stage"] == "fill":
            a = _filling(st, side, k, (x, y, lo + 8.0 + w * max(hi - lo - 16.0, 0.0)))
            if a is not None:
                out.append((i, *a))
            continue
        p, s, g = np.array([x, y, lo + 4.5 * size + w * room]), size, st["glow"]
        R = M.rot("x", math.acos(max(-1.0, min(1.0, st["up"]))))  # (turned over toward the lens, clear of its neighbours)
        if st["coil"] > 0:  # the same arrows wound into a coil spring across the bore, between crown and head: its far side dimmer
            u = (int(_coil_order()[i]) + 0.5) / ARROWS  # (its place along the coil, 0 .. 1 across the bore)
            q = 2 * math.pi * COIL_TURNS * u
            r = max(1.5, min(27.0, 0.38 * (hi - lo)))
            c = np.array([COIL_HALF * (2 * u - 1), COIL_BACK + 0.55 * r * math.cos(q), 0.5 * (lo + hi) + r * math.sin(q)])
            t = np.array([2 * COIL_HALF, -0.55 * r * 2 * math.pi * COIL_TURNS * math.sin(q), r * 2 * math.pi * COIL_TURNS * math.cos(q)])
            p, R = p + (c - p) * st["coil"], _blend_turn(R, _toward(t), st["coil"])
            s = size * (1 - 0.08 * st["coil"])
            g *= 1 - 0.45 * st["coil"] * float(ease(0.5 + 0.8 * math.cos(q)))
        if st["gone"] is not None and st["gone"] > 0:
            due = TO_VALVE_S + (k + (0.5 if side < 0 else 0.0)) * max(st["span"] / (ARROWS / 2), APART_S)  # (one after another in two files)
            t, path = st["gone"] - due, _way_out(side)
            if due > st["span"] + TO_VALVE_S:  # those that will not get out in this shot go where they stand, one here and one there: the pressure falls
                s *= 1 - ease((st["gone"] - st["span"] * (0.10 + 0.80 * ((i * 0.618034) % 1.0))) / 0.14)
                if s < 0.05:
                    continue
            elif t < 0:
                e = ease(1 + t / max(TO_VALVE_S, far / 330.0))
                p = p + (path[0] - p) * e
                R, s = _blend_turn(R, _toward((-0.35 * side, 0, 0.94)), e), s + (_grown(path, 0.0) - s) * e
                g = g + (1.2 * max(g, 1.0) - g) * e
            elif t >= OUT_S:
                continue
            else:
                p, d = _along(path, t / OUT_S)
                R, s, g = _toward(d), _grown(path, t / OUT_S), 1.2 * max(g, 1.0)
        out.append((i, p, R, s * st["air"], g))
    return out


def _filling(st, side, k, goal):
    """The brake's first opening, on the intake stroke: the gas that stands in the exhaust pipe comes back in past the open valve and spreads
    in the cylinder. goal: the arrow's place there."""
    path = _way_out(side)
    path = path[path[:, 0] < 215.0][::-1]
    u = (st["drawn"] + 0.5 - (k + (0.5 if side < 0 else 0.0)) * APART_S) / IN_S
    if u <= 0:
        return None
    if u < 1:
        p, d = _along(path, u)
        return p, _toward(d), _grown(path, 1 - u), st["glow"] * 1.2 * float(ease(u / 0.12))
    e = ease((u - 1) / 0.7)
    return path[-1] + (np.asarray(goal) - path[-1]) * e, _toward((0, 0, -1.0)), 0.70 + 0.6 * e, st["glow"]


# ---------------------------------------------------------------- the parts

AIR = tuple(f"Air {i + 1}" for i in range(ARROWS))
BURSTS = tuple(f"Burst {i + 1}" for i in range(G.SIX))
PUFFS = tuple(f"Puff {i + 1}" for i in range(3))
CHEVRONS = tuple(f"Chevron {i + 1}" for i in range(9))
WORK_AT = (-158.0, -78.0, -196.0)  # where the work bar stands: left of the bore, along the piston's way, its post before the saw's plane
LINERS_LOW = -LIFT  # (the block hangs a hair under the head: faces that touch never share a plane)

SHAPES = {  # shape: its maker, a dict {material: mesh} in part millimetres
    "Block": G.block, "Liner": G.liner, "Head": G.head, "Head fittings": G.head_fittings, "Bracket": G.bracket, "Rocker shaft": G.rocker_shaft, "Exhaust pipe": G.manifold, "Stand": G.stand, "Piston": G.piston, "Rod": G.rod, "Crank": G.crank,
    "Exhaust valve": lambda: {**G.valve(G.TIP - LIFT), **G.retainer()}, "Brake's exhaust valve": lambda: {**G.valve(G.TIP - G.PIN_FOOT), **G.retainer()}, "Valve spring": lambda: {"spring": G.spring()}, "Exhaust bridge": lambda: G.bridge("exhaust"), "Intake bridge": lambda: G.bridge("intake"),
    "Brake pin": G.pin, "Brake piston": G.actuator, "Camshaft": G.camshaft, "Brake lobe": G.brake_lobe, **{f"{w.capitalize()} rocker": (lambda w=w: G.rocker(w)) for w in G.LANE}, **{f"{w.capitalize()} roller": (lambda w=w: G.roller(w)) for w in G.LANE},
    "Work bar": lambda: {k: M.merge(G.work_bar()[k], *([M.moved(G.post(-6.0 - LIFT + WORK_AT[2] - G.FLOOR)["frame"], (0, 8.0, -6.0 + LIFT))] if k == "frame" else [])) for k in ("frame", "tick")}, "Work fill": G.work_fill, "Air": lambda: {"air": G.marker()},
    "E block": G.engine_block, "E block low": lambda: G.engine_block(G.E_LOW), "E liners": G.engine_liners, "E head": G.engine_head, "E camshaft": G.engine_camshaft, "E rails": G.engine_rails, "E crank": G.engine_crank, "E flywheel": G.flywheel, "E damper": G.damper, "E manifold": G.engine_manifold, "E stand": G.engine_stand,
    "Burst": lambda: {"air": G.burst()}, "Puff": lambda: {"air": G.puff()}, "Panel": G.panel_board, "Dial": lambda: G.dial(10), "Dial 600": lambda: G.dial(12, 1.0), "Dial band": G.dial_band, "Dial needle": G.needle, "Dial post": lambda: G.post(100.0, 7.0),
    "Drum": G.drum, "Shoe": G.shoe, "S-cam": G.s_cam, "Spider": G.spider, "Shoe spring": lambda: {"spring": G.shoe_spring()}, "Drum stand": G.drum_stand,
    "Chart board": G.chart_board, "Chart stand": G.chart_stand, "Mini cylinder": G.mini_cylinder, "Mini piston": G.mini_piston, "Chart bead": G.chart_cursor, **{f"Trace {t}": (lambda t=t: G.chart_trace(t)) for t in G.TRACES},
    "Gearbox": G.gearbox, "Propshaft": G.propshaft, "Drive axle": G.drive_axle, "Line stands": G.line_stands, "Chevron": G.chevron, "Dash": G.dash_panel, "Dash post": lambda: G.post(300.0, 9.0), "Switch lever": G.lever, "Solenoid": G.solenoid, "Oil block": G.oil_block, "Oil feed": G.oil_feed, "Oil way": G.oil_way,
}


@functools.lru_cache(maxsize=None)
def shape(name) -> dict:
    return SHAPES[name]()


def _engine_objects() -> dict:
    """The six cylinders' own parts: (shape, part). The valve that the brake opens is the pair's near one in the firing plane."""
    out = {"E block": ("E block", "engine block"), "E panel block": ("E block low", "engine block"), "E liners": ("E liners", "engine liners"), "E head": ("E head", "engine head"), "E camshaft": ("E camshaft", "engine camshaft"), "E rails": ("E rails", "engine rocker shaft"),
           "E crank": ("E crank", "engine crank"), "E flywheel": ("E flywheel", "engine flywheel"), "E damper": ("E damper", "engine damper"), "E manifold": ("E manifold", "engine manifold"), "E stand": ("E stand", "engine stand")}
    for i in range(1, G.SIX + 1):
        out.update({f"E piston {i}": ("Piston", "engine piston"), f"E rod {i}": ("Rod", "engine rod"), f"E valve {i}": ("Brake's exhaust valve", "engine valve"), f"E far valve {i}": ("Exhaust valve", "engine valve"), f"E spring {i}": ("Valve spring", "engine spring"), f"E far spring {i}": ("Valve spring", "engine spring"),
                    f"E bridge {i}": ("Exhaust bridge", "engine bridge"), f"E pin {i}": ("Brake pin", "engine pin"), f"E rocker {i}": ("Exhaust rocker", "engine rocker"), f"E brake rocker {i}": ("Brake rocker", "engine brake rocker"), f"E brake piston {i}": ("Brake piston", "engine brake piston"),
                    f"E roller {i}": ("Exhaust roller", "engine roller"), f"E brake roller {i}": ("Brake roller", "engine roller")})
    return out


OBJECTS = {  # object: (shape, the part it belongs to). Air, bursts, puffs, drive arrows, the chart's bead: marks, no parts
    "Block": ("Block", "block"), "Liner": ("Liner", "liner"), "Head": ("Head", "head"), "Head fittings": ("Head fittings", "valve seats"), "Bracket": ("Bracket", "bracket"), "Rocker shaft": ("Rocker shaft", "rocker shaft"), "Exhaust pipe": ("Exhaust pipe", "exhaust pipe"), "Stand": ("Stand", "stand"),
    "Piston": ("Piston", "piston"), "Rod": ("Rod", "rod"), "Crank": ("Crank", "crank"), "Exhaust valve": ("Brake's exhaust valve", "exhaust valve"), "Far exhaust valve": ("Exhaust valve", "far exhaust valve"), "Intake valve": ("Exhaust valve", "intake valve"), "Far intake valve": ("Exhaust valve", "far intake valve"),
    "Exhaust spring": ("Valve spring", "exhaust spring"), "Far exhaust spring": ("Valve spring", "far exhaust spring"), "Intake spring": ("Valve spring", "intake spring"), "Far intake spring": ("Valve spring", "far intake spring"), "Exhaust bridge": ("Exhaust bridge", "exhaust bridge"), "Intake bridge": ("Intake bridge", "intake bridge"),
    "Brake pin": ("Brake pin", "brake pin"), "Brake piston": ("Brake piston", "brake piston"), "Camshaft": ("Camshaft", "camshaft"), "Brake lobe": ("Brake lobe", "brake lobe"),
    **{f"{w.capitalize()} rocker": (f"{w.capitalize()} rocker", f"{w} rocker") for w in G.LANE}, **{f"{w.capitalize()} roller": (f"{w.capitalize()} roller", f"{w} roller") for w in G.LANE}, "Work bar": ("Work bar", "work bar"), "Work fill": ("Work fill", "work fill"),
    **{n: ("Air", "graphic") for n in AIR}, **{n: ("Burst", "graphic") for n in BURSTS}, **{n: ("Puff", "graphic") for n in PUFFS}, **{n: ("Chevron", "graphic") for n in CHEVRONS}, **_engine_objects(), "Panel": ("Panel", "x-ray panel"),
    "Drum": ("Drum", "brake drum"), "Right shoe": ("Shoe", "right shoe"), "Left shoe": ("Shoe", "left shoe"), "S-cam": ("S-cam", "s-cam"), "Spider": ("Spider", "spider"), "Shoe spring": ("Shoe spring", "shoe spring"), "Drum stand": ("Drum stand", "drum stand"),
    **{f"{k} {p}": (s, f"{k.lower()}") for k, d in (("Heat dial", "Dial"), ("Force dial", "Dial"), ("Power dial", "Dial 600")) for p, s in (("face", d), ("band", "Dial band"), ("needle", "Dial needle"), ("post", "Dial post"))},
    "Chart board": ("Chart board", "chart board"), "Chart stand": ("Chart stand", "chart stand"), "Chart bead": ("Chart bead", "graphic"), **{f"Trace {t}": (f"Trace {t}", "chart traces") for t in G.TRACES}, **{f"Mini cylinder {i}": ("Mini cylinder", "chart figures") for i in range(1, 5)}, **{f"Mini piston {i}": ("Mini piston", "chart figures") for i in range(1, 5)},
    "Gearbox": ("Gearbox", "gearbox"), "Propshaft": ("Propshaft", "propshaft"), "Drive axle": ("Drive axle", "drive axle"), "Line stands": ("Line stands", "line stands"),
    "Dash": ("Dash", "dash panel"), "Dash post": ("Dash post", "dash panel"), "Switch lever": ("Switch lever", "dash switch"), "Solenoid": ("Solenoid", "solenoid"), "Oil block": ("Oil block", "oil block"), "Oil feed": ("Oil feed", "oil feed"), "Oil way": ("Oil way", "oil way"),
}
LINE_WHEELS = tuple(f"Line wheel {p}" for p, _ in RD.PIECES)
TRUCK = (*RD.TRUCK, "Truck struts")
NAMES = {  # set: every object it can show (what a quick look builds)
    "cyl": ("Block", "Liner", "Head", "Head fittings", "Bracket", "Rocker shaft", "Exhaust pipe", "Stand", "Piston", "Rod", "Crank", "Exhaust valve", "Far exhaust valve", "Intake valve", "Far intake valve", "Exhaust spring", "Far exhaust spring", "Intake spring", "Far intake spring", "Exhaust bridge", "Intake bridge", "Brake pin", "Brake piston", "Camshaft",
            "Brake lobe", "Brake rocker", "Exhaust rocker", "Intake rocker", "Brake roller", "Exhaust roller", "Intake roller", "Work bar", "Work fill", *AIR),
    "drum": ("Drum", "Right shoe", "Left shoe", "S-cam", "Spider", "Shoe spring", "Drum stand", *(f"{k} dial {p}" for k in ("Heat", "Force") for p in ("face", "band", "needle", "post"))),
    "chart": ("Chart board", "Chart stand", "Chart bead", *(f"Trace {t}" for t in G.TRACES), *(f"Mini {k} {i}" for k in ("cylinder", "piston") for i in range(1, 5))),
}
_six = tuple(n for n in _engine_objects() if n[-1].isdigit())
NAMES["dash"] = (*(n for n in NAMES["cyl"] if n not in ("Work bar", "Work fill")), "Dash", "Dash post", "Switch lever", "Solenoid", "Oil block", "Oil feed", "Oil way", "Dash cable")
NAMES["engine"] = ("E block", "E liners", "E head", "E camshaft", "E rails", "E crank", "E flywheel", "E damper", "E manifold", "E stand", *_six, *BURSTS, *PUFFS, *AIR, *(f"Power dial {p}" for p in ("face", "band", "needle", "post")))
NAMES["line"] = ("E block", "E liners", "E head", "E camshaft", "E rails", "E crank", "E flywheel", "E damper", "E manifold", *_six, *AIR, "Gearbox", "Propshaft", "Drive axle", "Line stands", *LINE_WHEELS, *CHEVRONS)
NAMES["road"] = ("E panel block", "E liners", "E head", "E camshaft", "E rails", *_six, *BURSTS, *AIR, "Panel", *TRUCK)  # (no gust over the truck's own pipes: the panel stands right over their mouths)


# ---------------------------------------------------------------- one cylinder

STILL = ("Head", "Head fittings", "Bracket", "Exhaust pipe")
FITTED = ("Brake rocker", "Brake roller", "Brake piston", "Brake lobe")  # what the brake adds: not there before the story adds it


def cylinder_pose(st) -> dict:
    """{object: its matrix in part millimetres} of the sawn cylinder."""
    th = float(st["theta"])
    out = {n: mat() for n in STILL}
    out["Block"] = out["Liner"] = mat((0, 0, LINERS_LOW))
    out["Stand"] = mat((0, 0, 2 * LINERS_LOW))
    ex, inn = float(W.lift_exhaust(th)), float(W.lift_intake(th))
    on = st["brake"] and st["fitted"] > 0
    lobe = float(W.lift_brake(th))
    near = max(ex, lobe if on else 0.0)

    def yaw(a):
        return M.rot("y", a)

    lean, cam = float(W.rod_lean(th)), float(W.cam_turn(th))
    pin = float(W.pin_z(th))
    out["Piston"] = mat((0, 0, pin + W.PIN_DOWN))
    out["Rod"] = mat((0, 0, pin), yaw(-lean))
    out["Crank"] = mat((0, 0, W.CRANK_Z), yaw(math.radians(th)))
    h = G.SPRING_HIGH - G.SPRING_LOW
    for name, x, y, lift in (("Exhaust valve", 1, -1, near), ("Far exhaust valve", 1, 1, ex), ("Intake valve", -1, -1, inn), ("Far intake valve", -1, 1, inn)):
        out[name] = mat((x * W.VALVE_X, y * W.VALVE_Y, -lift))
        out[name.replace("valve", "spring")] = mat((x * W.VALVE_X, y * W.VALVE_Y, G.SPRING_LOW + LIFT), None, (1, 1, (h - lift - 2 * LIFT) / h))
    out["Exhaust bridge"], out["Intake bridge"] = mat((W.VALVE_X, 0, -ex)), mat((-W.VALVE_X, 0, -inn))
    out["Brake pin"] = mat((W.VALVE_X, -W.VALVE_Y, -near))
    shaft = (W.SHAFT[0], 0, W.SHAFT[1])
    out["Rocker shaft"] = mat(shaft)
    for name, which, lift in (("Exhaust", "exhaust", ex), ("Intake", "intake", inn), ("Brake", "brake", lobe)):
        x, z = W.roller_at(which, th)
        out[f"{name} rocker"] = mat(shaft, yaw(-float(W.rocked(which, lift))))
        out[f"{name} roller"] = mat((x, G.LANE[which], z), yaw(-cam * W.BASE_R / W.ROLLER_R))
    nose = W.NOSE["brake"] - W.SHAFT
    q = yaw(-float(W.rocked("brake", lobe))) @ np.array([nose[0], 0, nose[1]])
    out["Brake piston"] = mat((shaft[0] + q[0], 0, shaft[2] + q[2] + 2.2 * (1.0 - min(1.0, st["fitted"]))))  # (the brake off: the small piston is drawn back, and its lobe moves nothing)
    cam_at = (W.CAM[0], 0, W.CAM[1])
    out["Camshaft"] = mat(cam_at, yaw(cam))
    wide = max(0.05, ease(st["fitted"] / 0.25))  # (whole thickness from fitted 0.25: in G2-cam it rests at the shaft's end at `tl.G2_WAIT` = 0.28, on the shaft from the shot's first frame)
    slide = G.LOBE_BACK * (1 - wide) - G.LOBE_OFF * (1 - st["fitted"])  # (the way home along the shaft: the lobe and everything it drives take it together, resting at the end until "gets an extra lobe")
    out["Brake lobe"] = mat((cam_at[0], slide, cam_at[2]), yaw(cam), (1, wide, 1))
    if st["fitted"] <= 0:  # (the brake's own parts are not in the story yet: before G2-cam they are not shown at all)
        for n in FITTED:
            del out[n]
    elif st["fitted"] < 1:  # (out at the shaft's end and on its way home: the rocker, its roller and the small piston ride with the lobe and seat with it; nothing appears mid-shot)
        rx, rz = W.roller_at("brake", th)
        out["Brake rocker"] = mat((shaft[0], slide, shaft[2]), yaw(-float(W.rocked("brake", lobe))), (1, wide, 1))
        out["Brake roller"] = mat((rx, slide + G.LANE["brake"] * wide, rz), yaw(-cam * W.BASE_R / W.ROLLER_R), (1, wide, 1))
        out["Brake piston"] = mat((shaft[0] + q[0], slide, shaft[2] + q[2] + 2.2 * (1.0 - st["fitted"])), None, (1, wide, 1))
    if st["work"] is not None:
        out["Work bar"] = mat(WORK_AT)
        out["Work fill"] = mat((WORK_AT[0], WORK_AT[1], WORK_AT[2] + LIFT), None, (1, 1, max(0.6, st["work"] * (G.BAR[1] - 1.0))))
    for i, p, R, s, _ in arrows(st):
        out[AIR[i]] = mat(p, R, s)
    return out


# ---------------------------------------------------------------- the six

BURST_DEG = 150.0  # degrees of the crank a burst is drawn over


def _late(theta, i) -> float:
    """Cylinder i's own angle after its top of compression (-360 .. 360)."""
    return (theta - G.FIRE[i] + 360.0) % 720.0 - 360.0


def burst_at(theta, i) -> tuple:
    """(size, brightness) of the air leaving cylinder i: nothing before its valve cracks."""
    x = (_late(theta, i) + 14.0) / BURST_DEG
    if not 0.0 < x < 1.0:
        return 0.0, 0.0
    return 0.62 + 0.62 * ease(2.2 * x), 1.0 - ease((x - 0.42) / 0.58)


def engine_pose(st, panel=False) -> dict:
    """{object: its matrix in the engine's own millimetres}. panel: the piece that the x-ray panel over the truck shows."""
    th0 = float(st["theta"])
    out = {n: mat() for n in ("E head",)}
    out["E panel block" if panel else "E block"] = out["E liners"] = mat((0, 0, LINERS_LOW))
    out["E rails"] = mat()
    out["E camshaft"] = mat((0, W.CAM[0], W.CAM[1]), M.rot("x", -float(W.cam_turn(th0))))  # (the single cylinder's turn about +y is one about -x here)
    if not panel:
        crank_turn = M.rot("x", -math.radians(th0))
        out.update({"E crank": mat((0, 0, W.CRANK_Z), crank_turn), "E flywheel": mat((0, 0, W.CRANK_Z), crank_turn), "E damper": mat((0, 0, W.CRANK_Z), crank_turn), "E manifold": mat()})
    T = np.eye(4)
    T[:3, :3] = G.E_TURN
    for i, x in enumerate(G.E_X):
        own = dict(st, theta=(th0 - G.FIRE[i]) % 720.0, brake=True, fitted=1.0, work=None, air=0.0, gone=None, coil=0.0, set="cyl")
        P = _one_of_six(i)
        P[:3, 3] = (x, 0, 0)
        C = cylinder_pose(own)
        k = i + 1
        for name, part in (("Piston", "piston"), ("Rod", "rod"), ("Exhaust valve", "valve"), ("Far exhaust valve", "far valve"), ("Exhaust spring", "spring"), ("Far exhaust spring", "far spring"), ("Exhaust bridge", "bridge"), ("Brake pin", "pin"), ("Exhaust rocker", "rocker"),
                           ("Brake rocker", "brake rocker"), ("Brake piston", "brake piston"), ("Exhaust roller", "roller"), ("Brake roller", "brake roller")):
            out[f"E {part} {k}"] = P @ C[name]
        size, bright = burst_at(th0, i)
        if bright > 0.02:
            out[BURSTS[i]] = mat((x + 31.0, 4.0, 2.0), None, 1.25 * size)
        late = _late(th0, i)
        if -180.0 < late < 24.0:  # six arrows, pressed together on the way up; at the top they are gone with the burst
            tight = float(W.squeezed(late % 720.0))
            lo, hi = air_box(late % 720.0)
            s = 2.35 - 0.95 * tight
            for j in range(6):
                u, w = (j % 3 - 1) * 38.0 + (8.0 if j > 2 else -8.0), (0.25 if j < 3 else 0.75)
                z = lo + 4.0 * s + w * max(hi - lo - 8.0 * s, 0.0)
                out[AIR[i * 6 + j]] = mat((x + u, -16.0, z), None, s * (1 - ease((late - 2.0) / 20.0)) + 1e-3)
    return out


def _one_of_six(i):
    m = np.eye(4)
    m[:3, :3] = G.E_TURN
    return m


def puffs(theta) -> list:
    """[(rise 0..1, brightness)] of the gusts over a pipe's mouth: one for each cylinder that has let go in the last 240 degrees."""
    out = []
    for j in range(3):
        age = (theta - 40.0) % 120.0 + 120.0 * j
        u = min(1.0, age / 240.0)
        out.append((u, (1 - ease((u - 0.35) / 0.65)) * ease(u / 0.05)))
    return out


# ---------------------------------------------------------------- dials, drum, chart, driveline, switch

DIALS = {  # set: ((dial, its middle (mm of its set), its size),)
    "drum": (("Heat dial", (-243.0, 0.0, 192.0), 0.66), ("Force dial", (243.0, 0.0, 192.0), 0.66)),
    "engine": (("Power dial", (246.0, 264.0, 402.0), 1.52),),
}
DIAL_VALUE = {"Heat dial": "heat", "Force dial": "force", "Power dial": "power"}


def _dials(st, floor) -> dict:
    out = {}
    for name, at, s in DIALS.get(st["set"], ()):
        v = st[DIAL_VALUE[name]]
        out[f"{name} face"] = mat(at, None, s)
        out[f"{name} band"] = mat((at[0], at[1] - LIFT, at[2]), None, s)
        out[f"{name} needle"] = mat(at, M.rot("y", G.dial_angle(v)), s)
        post = mat((at[0], at[1] + 14.0 * s, at[2] - 104.0 * s), None, (s, s, (at[2] - 104.0 * s - floor) / 100.0))
        out[f"{name} post"] = post
    return out


TOUCH = 0.10  # mm: how near the S-cam's many-sided flank comes to a shoe's roller where the two touch


@functools.lru_cache(maxsize=None)
def cam_for(press: float) -> float:
    """The S-cam's turn (radians) at which its two flanks just hold the shoes' rollers where `press` (0 off .. 1 on the drum) has them: it turns
    back from about 75 degrees as the brake comes on, and its radius toward the rollers grows."""
    outline = np.array(G.s_cam_outline(360))
    outline = np.concatenate([outline * (1 - w) + np.roll(outline, -1, 0) * w for w in (0.0, 0.25, 0.5, 0.75)])
    a = -G.shoe_off(G.SHOE_GAP * (1 - press))
    q = G.SHOE_TOP - G.ANCHOR
    c, s = math.cos(a), math.sin(a)
    top = G.ANCHOR + np.array([c * q[0] + s * q[1], -s * q[0] + c * q[1]]) - (0.0, G.CAM_TOP)

    def gap(t):
        c, s = math.cos(t), math.sin(t)
        P = np.stack([c * outline[:, 0] + s * outline[:, 1], -s * outline[:, 0] + c * outline[:, 1]], 1)
        return min(float(np.linalg.norm(P - np.array([x, top[1]]), axis=1).min()) for x in (top[0], -top[0])) - G.FOLLOW_R - TOUCH

    lo, hi = math.radians(-60.0), math.radians(75.0)
    if not gap(lo) < 0 <= gap(hi):
        raise ValueError(f"the S-cam does not reach the rollers at press {press}: {gap(lo):.2f} .. {gap(hi):.2f} mm")
    for _ in range(30):
        m = (lo + hi) / 2
        lo, hi = (lo, m) if gap(m) >= 0 else (m, hi)
    return hi


def drum_pose(st) -> dict:
    out = {"Drum": mat((0, 0, 0), M.rot("y", math.radians(st["wheel"]))), "Spider": mat(), "Drum stand": mat()}
    off = G.shoe_off(G.SHOE_GAP * (1 - st["press"]))
    a = (G.ANCHOR[0], 0, G.ANCHOR[1])
    out["Right shoe"] = mat(a, M.rot("y", -off))
    out["Left shoe"] = mat((-a[0], 0, a[2]), np.diag([-1.0, 1.0, 1.0]) @ M.rot("y", -off))  # (the right one in a mirror)
    out["S-cam"] = mat((0, 0, G.CAM_TOP), M.rot("y", cam_for(round(st["press"], 4))))
    c, s = math.cos(off), math.sin(off)
    hook = np.array([113.0, 96.0]) - G.ANCHOR
    x = G.ANCHOR[0] + c * hook[0] - s * hook[1]
    out["Shoe spring"] = mat((0, -8.0, 96.0), None, (2 * x / 150.0, 1, 1))
    out.update(_dials(st, G.DRUM_FLOOR))
    return out


MINIS = ((450.0, "down"), (630.0, "up"), (810.0, "down"), (990.0, "up"))  # the middle of each stroke on the chart's axis


def chart_pose(st) -> dict:
    out = {"Chart board": mat(), "Chart stand": mat()}
    late = st["segment"] == "H1-twice" if "segment" in st else st["bumps"] != (0.0, 0.0)
    for t in G.TRACES:
        if late or t in ("exhaust", "intake"):
            out[f"Trace {t}"] = mat((0, 0, 0))
    cur = st["cursor"]
    for i, (mid, way) in enumerate(MINIS, 1):
        x = float(G.chart_x(mid))
        out[f"Mini cylinder {i}"] = mat((x, 0, G.CHART_LOW + 30.0))
        u = max(0.0, min(1.0, (cur - (mid - 90.0)) / 180.0)) if cur is not None else 0.0
        depth = 0.5 - 0.5 * math.cos(math.pi * u)
        out[f"Mini piston {i}"] = mat((x, 0, G.CHART_LOW + 30.0 - 6.0 - 26.0 * (depth if way == "down" else 1 - depth)))
    if cur is not None:
        lift = max(float(W.lift_exhaust(cur)) if cur > 720 else 0.0, float(W.lift_brake(cur)) if late else 0.0) if (cur > 706 or late) else 0.0
        out["Chart bead"] = mat((float(G.chart_x(cur)), -10.0, float(G.chart_z(lift))), None, 1.35)
    return out


AXLE = 3.0


def line_pose(st) -> dict:
    out = engine_pose(st)
    for n in (*BURSTS, *PUFFS):
        out.pop(n, None)
    th = float(st["theta"])
    turn = M.rot("x", -math.radians(th))
    out.update({"Gearbox": mat(), "Drive axle": mat(), "Line stands": mat(), "Propshaft": mat((0, 0, W.CRANK_Z), turn)})
    R = M.rot("z", math.pi / 2) @ M.rot("x", math.radians(-st["wheel"]))  # (a wheel's own axis is x, outward: laid away from the lens; it rolls toward the engine, the truck's front)
    for n in LINE_WHEELS:
        out[n] = mat((G.AXLE_X, G.HUB_Y + 190.0, W.CRANK_Z), R)
    way = drive_way()
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))]
    for i, n in enumerate(CHEVRONS):
        u = (st["chevrons"] + i / len(CHEVRONS)) % 1.0
        s = u * L[-1]
        p = np.array([np.interp(s, L, way[:, k]) for k in range(3)])
        d = np.array([np.interp(min(s + 20, L[-1]), L, way[:, k]) - np.interp(max(s - 20, 0), L, way[:, k]) for k in range(3)])
        d /= np.linalg.norm(d)
        size = 1.15 * ease(u / 0.08) * ease((1 - u) / 0.06)
        if size > 0.05 and u <= st["front"] + 1e-9:
            x = -d
            z = np.array([0, 0, 1.0]) - x[2] * x
            z /= np.linalg.norm(z)
            out[n] = mat(p, np.stack([x, np.cross(z, x), z], 1), size)
    return out


def drive_way() -> np.ndarray:
    """The way the drive goes, a little over the metal: from the wheel's hub along the axle, then along the shaft to the engine."""
    z = W.CRANK_Z
    x = G.AXLE_X
    corner = [(x, 560.0, z + 170.0), (x, 330.0, z + 180.0), (x - 20, 130.0, z + 290.0), (x - 130, 10.0, z + 300.0), (x - 330, 0.0, z + 180.0), (G.GEARBOX[1] + 60, 0.0, z + 170.0), (G.GEARBOX[1] - 120, 0.0, z + 235.0), (G.GEARBOX[0] + 160, 0.0, z + 290.0), (G.GEARBOX[0] + 20, 0.0, z + 330.0)]
    return np.array(corner)


DASH_AT = (-16.0, -190.0, 16.0)  # the dashboard's piece in front of the block (its own middle)


def dash_pose(st) -> dict:
    out = cylinder_pose(st)
    out.update({"Dash": mat(DASH_AT), "Dash post": mat((DASH_AT[0], DASH_AT[1] + 32.0, DASH_AT[2] - 50.0), None, (1, 1, (DASH_AT[2] - 50.0 - G.FLOOR) / 300.0)), "Solenoid": mat(G.SOL), "Oil block": mat(), "Oil feed": mat(), "Dash cable": mat()})
    out["Switch lever"] = mat((DASH_AT[0], DASH_AT[1] - 3.6, DASH_AT[2]), M.rot("x", -G.SW_STEP * (st["switch"] - 1.5)))
    out["Oil way"] = out["Brake rocker"]
    return out


def dash_cable() -> np.ndarray:
    """The wire from the switch up to the solenoid's plug (the cylinder's own millimetres)."""
    s, d = G.SOL, DASH_AT
    return np.array([(d[0] - 34.0, d[1] + 21.0, d[2] + 40.0), (d[0] - 38.0, d[1] + 48.0, d[2] + 66.0), (-46.0, -122.0, 134.0), (-22.0, -106.0, 216.0), (s[0] - 66.0, s[1] - 6.0, s[2] + 33.0), (s[0] - 45.0, s[1], s[2] + 34.0)])


# ---------------------------------------------------------------- the whole scene at a state


def pose(st) -> dict:
    """{object: its matrix in the scene (metres)} of everything shown."""
    set_ = st["set"]
    if set_ == "road":
        return road_pose(st)
    P = {"cyl": cylinder_pose, "dash": dash_pose, "drum": drum_pose, "chart": chart_pose, "line": line_pose, "engine": _engine_set}[set_](st)
    B, back = base(set_), np.diag([1 / K] * 3 + [1.0])
    out = {n: B @ m @ back for n, m in P.items()}
    if set_ == "line":  # (the wheels are built in metres, 1000 to the millimetre)
        for n in LINE_WHEELS:
            out[n] = B @ P[n] @ np.diag([1000.0] * 3 + [1.0])
    return out


def _engine_set(st) -> dict:
    out = engine_pose(st)
    out["E stand"] = mat((0, 0, 2 * LINERS_LOW))
    out.update(_dials(st, G.E_STAND))
    x, y = G.STACK
    for i, (u, g) in enumerate(puffs(float(st["theta"]))):
        if g > 0.02:
            out[PUFFS[i]] = mat((x, y, G.STACK_TOP + 10.0 + 95.0 * u), None, 4.4 + 1.2 * u)  # (they fade before they reach the card)
    return out


def road_pose(st) -> dict:
    clock = st["road"] / ROAD_STEP
    B = RD.base(clock)
    out = {n: B for n in TRUCK if "wheel" not in n}
    turn = M.rot("x", -math.radians(st["wheel"]))  # (rolling forward, along +y)
    for key, (x, y, _, _) in RD.WHEELS.items():
        m = B @ mat((x, y, RD.T.AXLE_Z), turn)
        for p, _ in RD.PIECES:
            out[f"Truck wheel {key} {p}"] = m
    back = np.diag([1 / K] * 3 + [1.0])
    X = B @ RD.panel()
    for n, m in engine_pose(st, panel=True).items():
        out[n] = X @ m @ back
    out["Panel"] = X @ back
    return out


# ---------------------------------------------------------------- what a material reads: each object's colour

WHITE = (1.0, 1.0, 1.0, 1.0)


def tints(st) -> dict:
    """{object: (r, g, b, a)}: the numbers its material asks for. Air: brightness, warmth. The drum: its glow, its temper colour. A dial's band: how
    far it is filled, whose it is. The brake's lobe, the oil's way, the marks of the recap: how bright. A trace: whether it is lit, how far it is drawn."""
    out = {}
    set_ = st["set"]
    if set_ in ("cyl", "dash"):
        for i, *_, g in arrows(st):
            out[AIR[i]] = (g / 2.0, st["warm"], 0.0, 1.0)
        out["Brake lobe"] = (max(st["mark"][1], 0.0), 0.0, 0.0, 1.0)
        out["Exhaust valve"] = (st["mark"][0], 0.0, 0.0, 1.0)
        out["Oil feed"] = out["Oil way"] = (st["oil"], 0.0, 0.0, 1.0)
    elif set_ == "drum":
        out["Drum"] = (st["temp"], st["blue"], 0.0, 1.0)
        out["Right shoe"] = out["Left shoe"] = (st["temp"], 0.0, 0.0, 1.0)
        out["Heat dial band"], out["Force dial band"] = (max(0.0, min(1.0, st["heat"])), 0.0, 0.0, 1.0), (max(0.0, min(1.0, st["force"])), 0.5, 0.0, 1.0)
    elif set_ == "chart":
        lit = dict(zip(("pre-charge", "release"), st["bumps"]))
        cur = st["cursor"] or 0.0
        for t in G.TRACES:
            out[f"Trace {t}"] = (lit.get(t, 0.0), ((G.chart_x(cur) + 300.0) / 600.0) if t in ("exhaust", "intake") and not any(st["bumps"]) and st.get("segment") != "H1-twice" else 1.0, 0.0 if t in ("exhaust", "intake") else 1.0, 1.0)
    if set_ in ("engine", "road", "line"):
        th = float(st["theta"])
        for i, n in enumerate(BURSTS):
            out[n] = (burst_at(th, i)[1] * 0.8, 0.0, 0.0, 1.0)
        for n in AIR:
            out[n] = (0.40, 0.0, 0.0, 1.0)
        if set_ == "engine":
            for n, (_, g) in zip(PUFFS, puffs(th)):
                out[n] = (0.62 * g, 0.0, 0.0, 1.0)
            out["Power dial band"] = (max(0.0, min(1.0, st["power"])), 1.0, 0.0, 1.0)
        out["E camshaft"] = (0.0, 0.0, 0.0, 1.0)
    return out


# ---------------------------------------------------------------- what a shot is about: groups of objects

GROUPS = {  # name: ((object, (axis, lowest, highest) in its own millimetres or None),)
    "piston": (("Piston", None),), "air": tuple((n, None) for n in AIR), "work bar": (("Work bar", ("z", -8.0, 400.0)), ("Work fill", None)), "exhaust valve": (("Exhaust valve", None), ("Exhaust spring", None)), "exhaust port": (("Exhaust pipe", None), ("Head", ("x", 40.0, 106.0), ("z", 40.0, 80.0))),
    "camshaft": (("Camshaft", None), ("Brake lobe", None)), "dedicated cam lobe": (("Brake lobe", None),), "brake rocker": (("Brake rocker", None), ("Brake roller", None), ("Brake piston", None)), "liner": (("Liner", None),), "cylinder": (("Head", None), ("Bracket", None), ("Liner", ("z", -120.0, 0.0))),
    "brake drum": (("Drum", None),), "brake shoes": (("Right shoe", None), ("Left shoe", None)), "gauges": tuple((f"{k} {p}", None) for k in ("Heat dial", "Force dial", "Power dial") for p in ("face", "band")),
    "engine": (("E head", None), ("E block", None), ("E panel block", None), ("E rails", None)), "wheels": tuple((n, None) for n in LINE_WHEELS), "driveline": (("Propshaft", None), ("Gearbox", None)), "valve-lift chart": (("Chart board", None),), "brake traces": (("Trace pre-charge", None), ("Trace release", None)),
    "dash switch": (("Dash", None), ("Switch lever", None)), "solenoid": (("Solenoid", None), ("Oil block", None)), "truck": tuple((n, None) for n in TRUCK if n != "Truck struts") + (("Panel", None),), "chevrons": tuple((n, None) for n in CHEVRONS),
}
IN_SET = {"road": {"piston": tuple((f"E piston {i}", None) for i in range(1, 7))}, "engine": {"piston": tuple((f"E piston {i}", None) for i in range(1, 7))}, "line": {"piston": tuple((f"E piston {i}", None) for i in range(1, 7))}}


def group(st, name) -> tuple:
    """The objects (with the stretch of each that counts) that a name means in this state's set."""
    return IN_SET.get(st["set"], {}).get(name) or GROUPS[name]


def inside(V, limits) -> np.ndarray:
    """The points of a mesh (metres, its own frame) that lie in a group's stretch of it."""
    keep = np.ones(len(V), bool)
    for lim in limits:
        if lim is not None:
            axis, lo, hi = lim
            q = V[:, "xyz".index(axis)] / K
            keep &= (q >= lo) & (q <= hi)
    return V[keep]


@functools.lru_cache(maxsize=None)
def points(name) -> np.ndarray:
    """An object's own mesh points, in metres of its own frame (at most 1500 of them)."""
    if name in LINE_WHEELS or name.startswith("Truck wheel"):
        piece = name.rsplit(" ", 1)[1]
        dual, side = (True, 1) if name in LINE_WHEELS else (RD.WHEELS[name[12:].rsplit(" ", 1)[0]][3], RD.WHEELS[name[12:].rsplit(" ", 1)[0]][2])
        V = np.asarray(RD.T.wheel_pieces(dual)[piece][0], float) * (side, 1, 1)
    elif name == "Truck struts":
        V = RD.struts()[0]
    elif name.startswith("Truck cab ") and name[10:] in dict(RD.CAB):
        V = RD.outline()[8:-8] if name.endswith("paint") else np.zeros((0, 3))  # (the cab's mesh takes 20 s to build: its outline stands in for it here)
    elif name in RD.BODY:
        V = np.asarray(RD.BODY[name][0]()[0], float)
    elif name == "Dash cable":
        V = dash_cable() * K
    else:
        V = np.concatenate([np.asarray(v, float) for v, _ in shape(OBJECTS[name][0]).values()]) * K
    if len(V) > 1500:
        lo, hi = V.argmin(0), V.argmax(0)
        V = np.concatenate([V[np.linspace(0, len(V) - 1, 1494).astype(int)], V[lo], V[hi]])
    return V


def group_points(st, name, P=None) -> np.ndarray:
    """A group's points in the scene, from the meshes as built (the still check measures the same on Blender's own)."""
    P = P if P is not None else pose(st)
    out = []
    for obj, *limits in group(st, name):
        if obj in P:
            V = cut_away(st, obj, inside(points(obj), limits))
            if len(V):
                out.append(V @ P[obj][:3, :3].T + P[obj][:3, 3])
    return np.concatenate(out) if out else np.zeros((0, 3))


TURNS = {  # (set, group): (object, its axis, a point of the axis, a mark on its rim), all in the object's own metres; and which way its angle counts
    ("drum", "brake drum"): ("Drum", (0, 1.0, 0), (0, G.DRUM_FRONT * K, 0), (0, G.DRUM_FRONT * K, 220.0 * K), 1.0),
    ("line", "wheels"): (LINE_WHEELS[0], (1.0, 0, 0), (-0.42, 0, 0), (-0.42, 0, 0.45), -1.0),
}


def turns(st, name):
    hit = TURNS.get((st["set"], name))
    return hit[:4] if hit else None


def true_rate(a, b, name, fps) -> float:
    """Degrees a second the timeline itself turns a subject by, from one frame's state to the next."""
    return TURNS[(a["set"], name)][4] * (b["wheel"] - a["wheel"]) * fps


# ---------------------------------------------------------------- what the panel's lower edge cuts off

CLIPPED = tuple(f"E rod {i}" for i in range(1, 7))  # their material leaves out of the picture what hangs below the panel


def panel_level(st, name, V, P=None) -> np.ndarray:
    """Heights (the engine's own millimetres) of points of an object in the panel."""
    m = np.linalg.inv(panel_base(st["road"] / ROAD_STEP)) @ (P[name] if P is not None else pose(st)[name])
    return V @ m[2, :3] + m[2, 3]


def left_out(st, name, V, P=None) -> np.ndarray:
    """Which of an object's points the picture leaves out: a rod's, under the panel's window."""
    if st["set"] != "road" or name not in CLIPPED:
        return np.zeros(len(V), bool)
    return panel_level(st, name, V, P) < G.E_LOW


def cut_away(st, name, V) -> np.ndarray:
    return V[~left_out(st, name, V)] if st["set"] == "road" and name in CLIPPED else V


# ---------------------------------------------------------------- seats (benchmarks/part_contact.py)

ANCHORS = ("stand", "work bar", "drum stand", "heat dial", "force dial", "power dial", "chart stand", "engine stand", "line stands", "dash panel", "truck")  # each stands on the floor (the truck: on the road)
JOINTS = ()  # nothing needs a declared gap: whatever moves keeps touching what guides it
_pairs = [
    ("brake rocker", "brake piston"), ("engine brake rocker", "engine brake piston"), ("brake rocker", "oil way"), ("oil block", "oil feed"), ("shoe spring", "right shoe"), ("shoe spring", "left shoe"), ("x-ray panel", "engine block"), ("x-ray panel", "truck"), ("dash panel", "dash cable"), ("solenoid", "dash cable"), ("dash panel", "dash switch"),
    ("rocker shaft", "oil block"), ("drive axle", "wheels"), ("chart board", "chart traces"), ("head", "valve seats"),
]
SEATS = {frozenset(p) for p in _pairs}  # pressed, bolted, hooked or painted on: these may share a face


# the running fits of the six, in its own millimetres: part, what carries it, the play drawn between them (corners of many-sided bodies included), why
RUNNING = (("engine camshaft", "engine rocker shaft", 0.46, "the camshaft turns in its brackets"), ("engine piston", "engine liners", 0.16, "the rings slide in the bore"), ("engine rod", "engine piston", 0.18, "the rod swings on the piston's pin"),
           ("engine roller", "engine rocker", 0.12, "the roller turns on its pin"), ("engine roller", "engine brake rocker", 0.12, "the roller turns on its pin"))


def joints(st) -> tuple:
    """The seats with a clearance of their own. The bench's running fits lie inside what the check takes for touching; the x-ray panel over the truck shows
    the same six about nine times larger, and their play with it: there each is declared, at the panel's size."""
    if st["set"] != "road":
        return JOINTS
    size = float(np.linalg.norm(RD.panel()[:3, 0]))
    return (*JOINTS, *(dict(a=a, b=b, clearance=round(play * size, 6), why=why) for a, b, play, why in RUNNING))
