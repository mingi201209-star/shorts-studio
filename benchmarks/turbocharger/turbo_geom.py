"""EP.76. The sectioned turbocharger, a slice of its bearing, one engine cylinder and an intercooler as plain numpy meshes (no Blender).

Written in a small car turbo's own millimetres and built SCALE times as large on one long steel bench, so that the lens keeps a whole
part in focus. The turbo's frame: x along the shaft (compressor at -x, turbine at +x), z up, and everything with y < 0 cut away on the
castings; the wheels and the shaft stay whole. The proportions are a typical small turbo's, drawn for this film, not one maker's part.
The two oil films are drawn far thicker than the real ones (Garrett: as thin as 7 microns), or no picture could show them."""

from __future__ import annotations

import functools
import math

import numpy as np

from benchmarks.muffler_drain import muffler_geom as MG
from benchmarks.muffler_drain.muffler_geom import box, grid, join, lathe, moved, prism, ring, rot, sweep

SCALE = 2.5
MM = 0.001
LIFT = 0.02  # mm: seated faces stand this far apart (touching, never crossing)
AXIS = 105.0  # the shaft's height over the bench
STATIONS = {"turbo": (0.0, 0.0, AXIS), "slice": (420.0, 0.0, 62.0), "engine": (900.0, 0.0, 0.0), "cooler": (1420.0, 0.0, 0.0)}
CUT = 1  # the material slot of a sawn face

TURBINE = dict(xm=30.25, rv=48.0, h=4.75, a0=13.5, a1=9.5, wall=4.5, collar=16.0, face=23.2, lip=28.5, back=25.5, out=20.2, tube=26.5, end=66.0, tip=24.2,
               shroud=((37.0, 21.6), (41.5, 20.2)))
COMPRESSOR = dict(xm=26.0, rv=50.0, h=2.5, a0=14.5, a1=9.0, wall=3.5, collar=15.0, face=22.2, lip=29.0, back=23.5, out=19.2, tube=23.0, end=74.0, tip=26.8,
                  shroud=((30.5, 23.1), (33.0, 21.6), (36.0, 20.6), (40.0, 19.8), (45.0, 19.3)))  # (follows its wheel's tips 0.7 mm off)
SHAFT_R, FILM_IN, BEARING_OUT, BORE = 4.0, 4.6, 7.0, 7.6
PIVOT = (60.0, 92.0)  # the wastegate's pin (x, z over the shaft)
LEVER, OPEN_DEG = 24.0, 30.0
CAN_X = 37.4
SLACK = 3.5  # the slot in the rod's eye: the rod starts down this far before it pushes the lever, so the can is seen working while the flap is shut
SPRING_Z, SPRING_H, PLATE = 133.2, 18.7, 60.0  # the can's spring: its foot over the shaft, its height at rest, the plate it carries (up the rod)
GAUGE, GAUGE_TURN = (-57.0, 20.0, 84.0), -24.0  # the boost gauge's middle and how far its face is turned to the compressor's side (degrees)
GAUGE_FULL, GAUGE_RED = 2.0, 1.3  # bar: the dial's end (three quarters of a turn; 1 bar stands straight up), where its red band begins
COIN, COIN_R, COIN_TURN = (83.0, -12.0, -26.0), 12.13, 32.0  # a coin 24.3 mm across, stood beside the wheel for its size
PORT_R = 7.0
CRANK_Z, THROW, ROD = 75.0, 40.0, 135.0  # the engine's
BORE_R = 43.2
CORE = dict(x=105.0, z0=34.0, tubes=11, pitch=17.0, tube=6.0, depth=46.0)  # the intercooler's


# ---------------------------------------------------------------- tools


def arc_path(points, r, n=8):
    """muffler_geom's rounded polyline (it counts in metres: a point every 2 cm on the straights)."""
    return MG.arc_path([np.asarray(p, float) * MM for p in points], r * MM, n) / MM


def half_lathe(loop_at, n=72, a0=0.0, a1=math.pi):
    """A solid turned about x from straight up (+z) round the back (+y) to straight down; loop_at(angle) gives its closed (x, r) outline.
    Returns (V, F, face materials): both ends are sawn faces."""
    P = np.array([[(x, r * math.sin(a), r * math.cos(a)) for x, r in loop_at(a)] for a in np.linspace(a0, a1, n)])
    V, F = grid(P, close_v=True)
    m = P.shape[1]
    caps = [tuple(range(m))[::-1], tuple((n - 1) * m + i for i in range(m))]
    return V, F + caps, [0] * len(F) + [CUT, CUT]


def half_ring(x0, x1, r0, r1, n=72):
    loop = [(x0, r0), (x1, r0), (x1, r1), (x0, r1)]
    return half_lathe(lambda a: loop, n)


def plain(mesh, slot=0):
    return mesh[0], mesh[1], [slot] * len(mesh[1])


def merge(*meshes):
    """Joins (V, F) and (V, F, materials) meshes into one."""
    full = [m if len(m) == 3 else plain(m) for m in meshes]
    V, F = join(*[m[:2] for m in full])
    return V, F, [k for m in full for k in m[2]]


def mirrored(mesh):
    """x -> -x."""
    V = np.asarray(mesh[0], float) * (-1, 1, 1)
    return (V, [tuple(f)[::-1] for f in mesh[1]], *mesh[2:])


def shift(mesh, t):
    return (np.asarray(mesh[0], float) + np.asarray(t, float), *mesh[1:])


def xprism(outline, y0, y1):
    """An outline in (x, z) carried from y0 to y1."""
    V, F = prism(outline, y0, y1)
    return V[:, [0, 2, 1]], [tuple(f)[::-1] for f in F]


def hexagon(r, h, axis="x"):
    out = [(r * math.cos(math.radians(60 * k)), r * math.sin(math.radians(60 * k))) for k in range(6)]
    m = prism(out, 0.0, h)
    return moved(m, R=rot("y", math.pi / 2)) if axis == "x" else m


def curve(points, n=16):
    """A smooth curve through a few points (Catmull-Rom)."""
    P = np.asarray(points, float)
    Q = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]])
    out = []
    for i in range(len(P) - 1):
        a, b, c, d = Q[i:i + 4]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [P[-1]])


# ---------------------------------------------------------------- the housings


def channel(H, a):
    """The volute's channel radius at an angle: widest at the top, where the pipe joins."""
    return H["a0"] + (H["a1"] - H["a0"]) * a / math.pi


def housing_loop(H, a):
    """The closed outline of a scroll housing at an angle round the shaft (turbine side; the compressor's is its mirror image)."""
    xm, rv, h = H["xm"], H["rv"], H["h"]
    c = channel(H, a)
    skin = c + H["wall"]
    p = math.asin(h / c)
    out = [(H["collar"], 30.2), (H["face"], 30.2), (H["face"], H["lip"]), (H["back"], H["lip"])]
    out += [(xm - c * math.sin(q), rv - c * math.cos(q)) for q in np.linspace(p, 2 * math.pi - p, 44)]
    right = xm + h
    out += [(right, H["tip"] + 3.0)]
    out += [tuple(q) for q in curve([(right, H["tip"])] + [tuple(q) for q in H["shroud"]] + [(H["end"] - 8, H["out"])], 7)]
    out += [(H["end"], H["out"] + 1.6), (H["end"], H["tube"] + 1.6), (H["end"] - 4.0, H["tube"] + 1.6), (H["end"] - 5.0, H["tube"])]
    q0 = -math.radians(62)
    q1 = -2 * math.pi + math.acos(min((rv - 34.5) / skin, math.cos(math.radians(22))))
    arc = [(xm - skin * math.sin(q), rv - skin * math.cos(q)) for q in np.linspace(q0, q1, 48)]
    out += [(arc[0][0], H["tube"])] + arc + [(arc[-1][0] - 0.4, 34.5), (H["collar"], 34.5)]
    return out


def housing(H):
    return half_lathe(lambda a: housing_loop(H, a), 84)


def turbine_housing():
    """The cast scroll, the pipe the exhaust comes in by, the seat of the wastegate's port and the ear that holds its pin."""
    xm, rv = TURBINE["xm"], TURBINE["rv"]
    seat = half_lathe(lambda a: [(47.0, PORT_R), (50.4, PORT_R), (50.4, PORT_R + 3.4), (47.0, PORT_R + 4.4)], 40)
    ear = xprism([(33.0, 60.0), (47.5, 57.0), (66.5, 84.0), (67.5, 92.0), (65.0, 98.0), (60.0, 99.5), (54.5, 97.0)], 8.6, 13.2)
    pipe = sweep([(xm, 17.0, rv), (xm, 60.0, rv), (xm, 120.0, rv)], 16.5, 36, 13.0)
    flange = moved(ring([(13.0, 0), (25.0, 0), (25.0, 8.0), (13.0, 8.0)], 40, "y"), (xm, 112.0, rv))
    return merge(housing(TURBINE), shift(seat, (0, 0, rv)), ear, pipe, flange)


def port_cutter():
    """What is drilled out of the housing: the way from the scroll straight to the outlet side."""
    return moved(lathe([(PORT_R - 0.01, 0.0), (PORT_R - 0.01, 24.0)], 40, "x"), (TURBINE["xm"] + 2.0, 0.0, TURBINE["rv"]))


def compressor_housing():
    xm, rv = COMPRESSOR["xm"], COMPRESSOR["rv"]
    pipe = sweep([(xm, 17.0, rv), (xm, 60.0, rv), (xm, 120.0, rv)], 17.0, 36, 14.0)
    bead = moved(ring([(13.9, 0), (18.8, 0), (18.8, 4.0), (13.9, 4.0)], 40, "y"), (xm, 114.0, rv))
    nipple = moved(lathe([(4.4, 0.0), (4.4, 4.0), (2.6, 4.0), (2.6, 13.0)], 24), (xm, 6.0, rv + 16.0))
    return mirrored(merge(housing(COMPRESSOR), pipe, bead, nipple))


def centre_housing():
    """The iron between the two wheels: a sleeve for the bearing, a water jacket round it, an oil way in at the top and a wide one out."""
    parts = [half_ring(-22, 22, BORE, 11.5), half_ring(-22, -14, 11.5, 30.0), half_ring(18, 22, 11.5, 30.0), half_ring(-14, 18, 22.5, 30.0)]
    boss, sump = box(*BOSS), box(*SUMP)
    foot = box((-10.0, -0.02, -40.0), (13.0, 24.0, -28.5), 2.0)
    union = moved(prism([(6.2 * math.cos(math.radians(60 * k)), 6.2 * math.sin(math.radians(60 * k))) for k in range(6)], 0, 7.0), (-3.0, 7.0, 27.5))
    bolts = []
    for deg in (28, 58, 90, 122, 152):
        a = math.radians(deg)
        bolts.append(moved(hexagon(2.3, 3.0), (11.2, 32.2 * math.sin(a), 32.2 * math.cos(a))))
        bolts.append(moved(hexagon(2.3, 3.0), (-14.2, 32.2 * math.sin(a), 32.2 * math.cos(a))))
    rim = [half_ring(11.2 + 3.0, 15.98, 29.5, 34.3), half_ring(-14.98, -11.2, 29.5, 34.3)]
    slots = merge(*[plain(m, CUT) for m in (boss, sump)])
    return merge(*parts, *rim, slots, foot, union, *bolts)


def heat_shield():
    return half_lathe(lambda a: [(22.15, 9.0), (22.9, 9.0), (22.9, 20.0), (23.05, 28.0), (23.05, 29.9), (22.3, 29.9), (22.15, 20.0)])


BOSS, SUMP = ((-7.5, -0.5, 10.5), (1.5, 8.0, 24.0)), ((-6.0, -0.5, -24.0), (10.0, 10.0, -10.5))  # the iron round the oil's way in and its way out


def boss_cutters():
    """The room those two take in the water jacket, right in to the sleeve (whose round side falls away under a square boss)."""
    return [box(tuple(np.array(a) - LIFT - (0, 2, z0)), tuple(np.array(b) + LIFT + (0, 0, z1))) for (a, b), z0, z1 in ((BOSS, 2.5, 0.0), (SUMP, 0.0, 2.5))]


def coolant():
    """The water in the jacket: it ends with the iron, and goes round the two oil ways (boss_cutters)."""
    g = LIFT * 2
    return half_ring(-14 + g, 18 - g, 11.5 + g, 22.5 - g)


def bearing():
    """One long bronze sleeve, the kind that does not turn (Garrett: most small passenger-car turbos), relieved in the middle."""
    r = FILM_IN
    return half_lathe(lambda a: [(-18, r), (-7, r), (-6, r + 0.9), (6, r + 0.9), (7, r), (18, r), (18, BEARING_OUT), (-18, BEARING_OUT)])


def bead(x0, x1, y0, y1, z0, z1, bulge):
    """Oil standing in a sawn passage: its free face swells a little toward the lens, so that light runs over it."""
    m = (x0 + x1) / 2
    front = [(m + (x1 - m) * math.sin(q), y0 - bulge * math.cos(q)) for q in np.linspace(-math.pi / 2, math.pi / 2, 11)]
    return prism(front + [(x1, y1), (x0, y1)], z0, z1)


def oil_films():
    """Both films, the way in from the top and the way out below."""
    g = LIFT
    outer = half_ring(-18, 18, BEARING_OUT + g, BORE - g)
    inner = half_lathe(lambda a: [(-18, SHAFT_R + g), (18, SHAFT_R + g), (18, FILM_IN - g), (7, FILM_IN - g), (6, FILM_IN + 0.9 - g), (-6, FILM_IN + 0.9 - g), (-7, FILM_IN - g), (-18, FILM_IN - g)])
    feed = bead(-4.6, -1.4, -0.55, 1.5, 7.2, 30.0, 0.7)
    cross = box((-3.8, -0.75, 4.2), (-2.2, 1.0, 7.4))
    drain = bead(-1.5, 5.5, -0.55, 5.0, -40.0, -7.2, 1.1)
    return merge(outer, inner, plain(feed, CUT), plain(cross, CUT), plain(drain, CUT))


def oil_pipe():
    p = arc_path([(-3.0, 7.0, 34.6), (-3.0, 7.0, 62.0), (-3.0, 120.0, 62.0)], 12.0, 8)
    nut = moved(prism([(5.4 * math.cos(math.radians(60 * k)), 5.4 * math.sin(math.radians(60 * k))) for k in range(6)], 0, 6.0), (-3.0, 7.0, 34.52))
    return join(sweep(p, 3.2, 20), nut)


# ---------------------------------------------------------------- the wheels


def blade(hub, shroud, wrap, thick, root=0.8):
    """One blade between two (x, r) curves with an angle for every station along them; its root is let into the hub."""
    n = len(hub)
    rows = []
    for i in range(n):
        d = np.array(shroud[i], float) - hub[i]
        d /= max(np.linalg.norm(d), 1e-9)
        a, b = hub[i] - root * d, np.array(shroud[i], float)
        loop = []
        for side in (1, -1):
            for k in (np.linspace(0, 1, 5) if side > 0 else np.linspace(1, 0, 5)):
                x, r = a + (b - a) * k
                w = side * thick * (1.25 - 0.55 * k) / 2 * min(1.0, 0.35 + 4.0 * min(i, n - 1 - i) / n)
                th = wrap[i] + w / max(r, 1.0)
                loop.append((x, r * math.sin(th), r * math.cos(th)))
        rows.append(loop)
    V, F = grid(rows, close_v=True)
    m = 10
    return V, F + [tuple(range(m))[::-1], tuple((n - 1) * m + i for i in range(m))]


def turned(mesh, a):
    return moved(mesh, R=rot("x", a))


def compressor_wheel():
    """Milled aluminium: six full blades and six splitters (Garrett: splitter blades are common), leaning back at the rim."""
    s = np.linspace(0, 1, 22)
    hub = np.stack([-(50.0 - 24.6 * np.sin(s * math.pi / 2) ** 1.15), 7.2 + 18.6 * (1 - np.cos(s * math.pi / 2)) ** 1.1], 1)
    tip = np.stack([-(48.5 - 20.4 * np.sin(s * math.pi / 2) ** 1.3), 18.5 + 7.3 * (1 - np.cos(s * math.pi / 2)) ** 1.3], 1)
    wrap = 1.05 * (s - 0.35 * s ** 2) + 0.35 * s ** 3
    full = blade(hub, tip, wrap, 0.95)
    k = 7
    split = blade(hub[k:], tip[k:], wrap[k:], 0.95)
    core = lathe([(0.0, -52.0), (6.4, -52.0), (7.2, -50.0)] + [(r, x) for x, r in hub[1:]] + [(25.8, -23.4), (9.0, -23.0), (0.0, -23.0)], 96, "x")
    nut = moved(hexagon(4.9, 5.0), (-57.0, 0, 0))
    stub = lathe([(0.0, -60.0), (2.4, -60.0), (2.9, -59.4), (2.9, -51.5), (0.0, -51.5)], 32, "x")
    blades = [turned(full, 2 * math.pi * i / 6) for i in range(6)] + [turned(split, 2 * math.pi * (i + 0.5) / 6) for i in range(6)]
    return join(core, nut, stub, *blades)


def turbine_wheel():
    """Eleven blades cast in one with their hub, and the shaft welded to it."""
    s = np.linspace(0, 1, 22)
    hub = np.stack([27.0 + 25.0 * np.sin(s * math.pi / 2) ** 1.2, 22.8 - 16.2 * np.sin(s * math.pi / 2) ** 0.85], 1)
    tip = np.stack([34.2 + 16.6 * s ** 1.15, 23.2 - 3.8 * np.minimum(1, s * 3.0) ** 0.8], 1)
    wrap = -0.95 * s ** 2.2
    b = blade(hub, tip, wrap, 1.25)
    core = lathe([(0.0, 24.2), (12.0, 24.2), (22.8, 25.4), (22.8, 27.0)] + [(r, x) for x, r in hub[1:]] + [(5.6, 55.0), (4.6, 57.5), (0.0, 57.5)], 96, "x")
    shaft = lathe([(0.0, -23.2), (SHAFT_R, -23.2), (SHAFT_R, -21.6), (6.6, -21.6), (6.6, -18.6), (SHAFT_R, -18.6), (SHAFT_R, 18.6), (7.0, 18.6), (7.0, 23.0), (9.0, 24.4), (0.0, 24.4)], 96, "x")
    nose = moved(hexagon(4.2, 5.0), (57.0, 0, 0))
    return join(core, shaft, nose, *[turned(b, 2 * math.pi * i / 11) for i in range(11)])


UP = np.array([0, 0.25, 0.5, 0.75, 1, 1, 0.75, 0.5, 0.25, 0])  # how far up the blade each point of a blade()'s section stands


def wheel_marks(name):
    """(how far up its blade, how far along it from the gas's side) of every point of a wheel, 0..1; both 0 and -1 on the hub and the shaft."""
    n = len(parts()[name][0][0])
    rows = [22] * 11 if name == "Turbine wheel" else [22] * 6 + [15] * 6
    up = np.concatenate([np.tile(UP, k) for k in rows])
    along = np.concatenate([np.repeat(np.linspace(0, 1, 22)[22 - k:], 10) for k in rows])
    m = n - len(up)
    return np.concatenate([np.zeros(m), up]), np.concatenate([-np.ones(m), along])


def wheel_glow():
    """Where the turbine wheel shines, 0..1: the blades' outer tips the gas strikes, gone a fifth of the way along; nothing on the hub."""
    up, along = wheel_marks("Turbine wheel")
    fade = lambda v, w: np.clip(1 - v / w, 0, 1) ** 1.5  # noqa: E731
    return np.where(along < 0, 0.0, fade(along, 0.30) * (0.45 + 0.55 * up) + 0.30 * np.clip((up - 0.7) / 0.3, 0, 1) * fade(along, 0.75) * (along > 0.05)).clip(0, 1)


# ---------------------------------------------------------------- the wastegate


def wastegate():
    """Flap, arm, pin and lever in one piece about the pin (the pin at the origin, along y)."""
    px, pz = PIVOT
    rv = TURBINE["rv"]
    x0 = 50.42 - px
    flap = moved(lathe([(9.4, 0.0), (9.6, 0.6), (9.6, 2.6), (8.4, 3.4), (4.0, 3.6), (4.0, 7.0), (3.2, 7.8)], 48, "x"), (x0, 0, rv - pz))
    arm = xprism([(-3.6, 0.0), (3.8, 0.0), (3.4, -36.0), (2.0, -48.5), (-4.6, -48.5), (-4.9, -36.0)], -3.2, 3.2)
    lever = xprism([(4.2, -4.2), (4.6, 4.2), (-LEVER, 3.6), (-LEVER - 3.4, 1.8), (-LEVER - 3.4, -1.8), (-LEVER, -3.6)], -3.6, 3.6)
    pin = moved(lathe([(3.0, 0.0), (3.0, 20.0)], 24, "y"), (0, -5.0, 0))
    head = moved(lathe([(4.6, 0.0), (4.6, 2.4)], 24, "y"), (0, -6.0, 0))
    end = moved(lathe([(1.9, 0.0), (1.9, 11.0)], 20, "y"), (-LEVER, -5.5, 0))
    return join(flap, arm, lever, pin, head, end)


def actuator_rod():
    """The rod, its eye at the origin and its length up along z: a slotted eye for the lever's pin at the foot, and inside the can the plate
    and the rubber skirt (sawn like the can) that the pressure pushes down."""
    n = 40
    q = np.linspace(0, 2 * math.pi, n, endpoint=False)
    eye = grid([[(r * math.cos(a), y, r * math.sin(a) + (SLACK if 1e-9 < a < math.pi - 1e-9 else 0.0)) for r, y in ((2.0, -6.9), (4.6, -6.9), (4.6, -4.3), (2.0, -4.3))] for a in q], close_u=True, close_v=True)
    top = SLACK + 4.2
    neck = box((-1.6, -6.8, top), (1.6, -4.4, top + 7.8))
    bridge = box((-1.9, -7.2, top + 4.8), (1.9, 1.9, top + 8.2))
    steel = join(eye, neck, bridge, lathe([(1.8, top + 6.3), (1.8, PLATE + 0.6)], 24))
    plate = upright(half_lathe(lambda a: [(PLATE, 0.0), (PLATE, 15.5), (PLATE + 1.4, 15.5), (PLATE + 1.4, 0.0)], 48))
    skirt = upright(half_lathe(lambda a: [(PLATE + 0.3, 15.45), (PLATE - 1.2, 17.0), (PLATE + 1.0, 18.7), (PLATE + 2.2, 18.7), (PLATE + 0.2, 17.0), (PLATE + 1.2, 15.45)], 48))
    return merge(plain(steel), plain(plate[:2]), plain(skirt[:2], 1))


def upright(mesh):
    """A half_lathe turned to stand on the z axis: its (x, r) outline read as (z, r)."""
    return mesh[0][:, [2, 1, 0]], [tuple(f)[::-1] for f in mesh[1]], *mesh[2:]


def actuator():
    """The pressed-steel can with its rolled seam, standing on the bracket; its front half sawn off like the housings'."""
    skin = [(132.0, 2.7), (132.0, 13.0), (134.0, 20.0), (149.0, 20.6), (149.6, 22.6), (153.0, 22.6), (153.6, 20.4), (163.0, 19.0), (168.0, 14.5), (169.0, 4.4), (172.0, 4.4), (172.0, 2.6), (181.0, 2.6),
            (181.0, 1.4), (167.9, 1.4), (166.9, 13.7), (162.4, 17.8), (153.0, 19.2), (135.1, 18.8), (133.2, 12.6), (133.2, 2.7)]
    V, F, fm = upright(half_lathe(lambda a: skin, 60))
    return V + (CAN_X, 0, 0), F, fm


def actuator_spring():
    """Its foot at the origin; the picture squeezes it between the can's floor and the plate (turbo_sim.pose)."""
    t = np.linspace(0, 1, 170)
    return sweep(np.stack([9.0 * np.cos(2 * math.pi * 4.5 * t), 9.0 * np.sin(2 * math.pi * 4.5 * t), 0.8 + (SPRING_H - 1.6) * t], 1), 0.8, 8)


def bracket():
    strip = box((1.6, 10.0, 25.0), (10.6, 13.0, 131.5))
    plate = box((1.6, -14.0, 128.9), (56.0, 14.0, 131.97), 3.0)
    gusset = xprism([(2.0, 112.0), (4.6, 112.0), (24.0, 129.2), (2.0, 129.2)], 10.4, 12.6)
    studs = [moved(prism([(2.6 * math.cos(math.radians(60 * k)), 2.6 * math.sin(math.radians(60 * k))) for k in range(6)], 0, 3.0), (CAN_X + d, 0, 126.0)) for d in (-9.0, 9.0)]
    return join(strip, plate, gusset, *studs)


def hose_path():
    xm, rv = -COMPRESSOR["xm"], COMPRESSOR["rv"]
    return arc_path([(xm, 6.0, rv + 21.0), (xm, 6.0, 196.0), (CAN_X, 0.0, 196.0), (CAN_X, 0.0, 173.0)], 16.0, 10)


def hose():
    """Carries the compressor's own pressure to the can; sawn open along its length, so that the pressure is seen on its way."""
    return tube_half(hose_path(), 4.3, 2.7, 18)


# ---------------------------------------------------------------- the boost gauge, and the coin


def dial_angle(bar):
    """Where the needle stands, radians clockwise from straight up."""
    return math.radians(-135.0 + 270.0 * min(max(bar / GAUGE_FULL, 0.0), 1.0))


def on_dial(mesh):
    """From the dial's own frame (its face toward -y, its middle at the origin) to the turbo's."""
    return moved(mesh, GAUGE, rot("z", math.radians(GAUGE_TURN)))


def gauge():
    """The case and the stem that screws it into the compressor's outlet pipe."""
    case = lathe([(0.0, 9.0), (14.6, 9.0), (16.0, 7.6), (16.0, -1.6), (14.5, -1.6), (14.5, 1.0), (0.0, 1.0)], 72, "y")
    foot = np.array([-COMPRESSOR["xm"] - 11.4, 24.0, COMPRESSOR["rv"] + 11.0])
    top = on_dial((np.array([[0.0, 5.0, 0.0]]), []))[0][0]
    d = (top - foot) / np.linalg.norm(top - foot)
    return join(on_dial(case), sweep([foot, foot + 12 * d, top], 2.4, 20), sweep([foot + 5.0 * d, foot + 7.0 * d, foot + 10.0 * d], 4.4, 6))


def gauge_face():
    """White enamel, black strokes every fifth of a bar, a red band from GAUGE_RED on."""
    def stroke(bar, r0, r1, w):
        return moved(box((-w / 2, 0.45, r0), (w / 2, 0.75, r1)), R=rot("y", dial_angle(bar)))

    plate = lathe([(0.0, 0.7), (14.45, 0.7), (14.45, 0.98), (0.0, 0.98)], 72, "y")
    strokes = [stroke(0.2 * i, 9.4 if i % 5 else 7.6, 13.4, 0.55 if i % 5 else 1.1) for i in range(11)]
    a = np.linspace(dial_angle(GAUGE_RED), dial_angle(GAUGE_FULL), 24)
    band = grid([[(r * math.sin(q), y, r * math.cos(q)) for r, y in ((10.6, 0.50), (13.6, 0.50), (13.6, 0.72), (10.6, 0.72))] for q in a], close_v=True)
    band = (band[0], band[1] + [(3, 2, 1, 0), tuple(4 * 23 + i for i in range(4))])
    V, F, fm = merge(plain(plate), *[plain(m, 1) for m in strokes], plain(band, 2))
    return (*on_dial((V, F)), fm)


def gauge_needle():
    """Its pivot at the origin, pointing straight up."""
    hand = xprism([(-1.0, -3.6), (1.0, -3.6), (0.35, 12.2), (-0.35, 12.2)], -0.35, 0.05)
    return join(hand, lathe([(0.0, -0.9), (2.0, -0.9), (2.0, 0.9), (0.0, 0.9)], 32, "y"))


def coin():
    """A plain coin, 24.3 mm: a raised rim, a milled edge, a ring of beads and a star. No country's."""
    n = 160
    V, F = lathe([(0.0, -0.62), (10.9, -0.62), (11.2, -0.90), (COIN_R, -0.90), (COIN_R, 0.90), (11.2, 0.90), (10.9, 0.62), (0.0, 0.62)], n, "y")
    V = np.array(V)
    for row in (3, 4):
        V[row * n + 1:(row + 1) * n:2, 0::2] *= 1 - 0.16 / COIN_R
    star = xprism([(r * math.sin(k * math.pi / 5), r * math.cos(k * math.pi / 5)) for k in range(10) for r in [6.6 if k % 2 == 0 else 2.7]], -0.86, -0.55)
    beads = [moved(lathe([(0.0, -0.86), (0.34, -0.80), (0.46, -0.55), (0.0, -0.55)], 10, "y"), (9.4 * math.sin(a), 0, 9.4 * math.cos(a))) for a in np.linspace(0, 2 * math.pi, 40, endpoint=False)]
    return moved(join((V, F), star, *beads), COIN, rot("z", math.radians(COIN_TURN)))


def coin_stand():
    """A small foot on the bench, a thin post and the slotted block the coin is pressed into."""
    x, y, z = COIN
    post = lathe([(0.0, -AXIS + LIFT), (12.0, -AXIS + LIFT), (12.0, -AXIS + 3.0), (10.5, -AXIS + 4.5), (1.5, -AXIS + 5.5), (1.5, z - COIN_R - 2.0), (0.0, z - COIN_R - 2.0)], 48)
    block = moved(box((-4.5, -2.6, z - COIN_R - 2.6), (4.5, 2.6, z - COIN_R + 2.4)), R=rot("z", math.radians(COIN_TURN)))
    return join(moved(post, (x, y, 0)), moved(block, (x, y, 0)))


def stand():
    post = box((-10.0, 1.0, -99.0), (13.0, 23.0, -40.02), 2.0)
    foot = box((-62.0, -18.0, -AXIS + LIFT), (62.0, 74.0, -98.9), 6.0)
    bolts = [moved(hexagon(5.0, 4.5, "z"), (x, y, -98.95)) for x in (-50, 50) for y in (-6, 62)]
    return join(post, foot, *bolts)


# ---------------------------------------------------------------- the bearing's slice (the shaft points at the lens, along y)

SL = 2.0  # drawn twice as large again: a display slice


def _yr(r0, r1, y0, y1, n=96, a0=0.0, a1=2 * math.pi):
    return ring([(r0 * SL, y0), (r1 * SL, y0), (r1 * SL, y1), (r0 * SL, y1)], n, "y")


def slice_housing():
    body = _yr(BORE, 23.0, 0.0, 26.0)
    lug = box((-24.0, 0.4, -61.9), (24.0, 25.6, -40.0), 3.0)
    base = box((-40.0, -10.0, -61.98), (40.0, 46.0, -55.0), 5.0)
    return merge(plain(body, CUT), lug, base)


def slice_feed():
    return bead(-3.2, 3.2, -0.40, 8.0, BORE * SL - 0.3, 23.0 * SL + 0.2, 0.9)


def slice_bearing():
    return _yr(FILM_IN, BEARING_OUT, 0.0, 26.0)


def slice_film(inner):
    r0, r1 = (SHAFT_R, FILM_IN) if inner else (BEARING_OUT, BORE)
    g = LIFT / SL * 1.5
    return _yr(r0 + g, r1 - g, -0.35, 25.5)


def slice_shaft():
    """The shaft's end with the two flats and the balancing cut one can follow."""
    r = SHAFT_R * SL
    body = lathe([(0.0, -2.2), (r - 0.8, -2.2), (r, -1.4), (r, 32.0), (0.0, 32.0)], 96, "y")
    key = box((-1.3, -4.0, 1.6), (1.3, -2.0, r - 1.1))
    hub = lathe([(0.0, -3.2), (2.4, -3.2), (2.4, -2.0), (0.0, -2.0)], 32, "y")
    return join(body, key, hub)


def coke(inner=True, seed=4):
    """The crust: a ragged black ring over the oil, lumpy, a little proud of it."""
    r0, r1 = (SHAFT_R + 0.06, FILM_IN - 0.05) if inner else (BEARING_OUT + 0.05, BORE - 0.05)
    rng = np.random.default_rng(seed)
    n, m = 160, 7
    P = np.zeros((n, m, 3))
    for i, a in enumerate(np.linspace(0, 2 * math.pi, n, endpoint=False)):
        for j, k in enumerate(np.linspace(0, 1, m)):
            r = (r0 + (r1 - r0) * k) * SL
            bump = 0.25 + (0.75 + 0.5 * rng.random()) * math.sin(math.pi * k)
            P[i, j] = r * math.sin(a), -0.36 - bump * 0.9, r * math.cos(a)
    back = P[:, ::-1].copy()
    back[..., 1] = -0.30
    return grid(np.concatenate([P, back], 1), close_u=True, close_v=True)


# ---------------------------------------------------------------- one engine cylinder


def tube_half(path, r, bore, n=28, flat=False):
    """The back half (away from the lens) of a tube along a path; flat cuts its first end square to x, to sit flush on an upright face."""
    P = np.asarray(path, float)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    side = np.stack([-T[:, 2], np.zeros(len(T)), T[:, 0]], 1)
    if flat:
        side[0] = 0.0, 0.0, 1.0 / T[0, 0]
    a = np.linspace(0, math.pi, n)
    rows = []
    for p, s in zip(P, side):
        rows.append([p + r * (math.cos(q) * s + math.sin(q) * np.array([0, 1.0, 0])) for q in a] + [p + bore * (math.cos(q) * s + math.sin(q) * np.array([0, 1.0, 0])) for q in a[::-1]])
    V, F = grid(rows, close_v=True)
    m = 2 * n
    fm = [CUT if i % m in (n - 1, m - 1) else 0 for i in range(len(F))]
    return V, F + [tuple(range(m))[::-1], tuple((len(P) - 1) * m + i for i in range(m))], fm + [CUT, CUT]


HEAD_Z = 290.0
PORTS = {s: np.array(arc_path([(s * 19.0, 0, HEAD_Z - 6), (s * 23.0, 0, HEAD_Z + 26.0), (s * 74.0, 0, HEAD_Z + 40.0)], 14.0, 8)) for s in (-1, 1)}
RUNNER = arc_path([(-62.02, 0, HEAD_Z + 36.7), (-120.0, 0, HEAD_Z + 52.6), (-200.0, 0, HEAD_Z + 52.6)], 60.0, 10)


def barrel():
    """The cylinder: an iron liner in a finned wall, the front half sawn off."""
    z0, z1 = 170.0, HEAD_Z - 0.02
    prof = [(z0, BORE_R), (z1, BORE_R), (z1, 58.0), (z1 - 9, 58.0)]
    z = z1 - 9
    while z > z0 + 18:
        prof += [(z, 53.0), (z - 5, 53.0), (z - 5, 58.0), (z - 10, 58.0)]
        z -= 10
    prof += [(z0, 58.0)]
    V, F, fm = half_lathe(lambda a: prof, 72)
    return V[:, [2, 1, 0]] * (1, 1, 1), [tuple(f)[::-1] for f in F], fm


def head():
    """The block on top, before its two ports are drilled (port_cutters)."""
    return box((-62.0, 0.0, HEAD_Z), (62.0, 60.0, HEAD_Z + 62.0))


def port_cutters():
    return [sweep(PORTS[s], 12.5, 28) for s in (-1, 1)]


def valve():
    """Head down, its seat face at z = 0, the stem up."""
    return lathe([(0.0, -2.6), (14.6, -2.6), (15.0, -1.2), (12.4, 1.2), (5.0, 5.5), (3.0, 12.0), (3.0, 78.0), (0.0, 78.0)], 48)


def valve_spring():
    t = np.linspace(0, 1, 120)
    p = np.stack([8.0 * np.cos(2 * math.pi * 5 * t), 8.0 * np.sin(2 * math.pi * 5 * t), 1.2 + 12.0 * t], 1)
    return sweep(p, 1.1, 8)


def piston():
    """The pin at the origin; the crown 32 mm above it, three rings let into the wall."""
    r = 43.08
    prof = [(0.0, 26.0), (34.0, 26.0), (38.0, -26.0), (r, -26.0)]
    for z in (12.0, 18.0, 24.0):
        prof += [(r, z), (r - 2.2, z), (r - 2.2, z + 1.8), (r, z + 1.8)]
    prof += [(r, 32.0), (30.0, 32.0), (26.0, 29.8), (0.0, 29.8)]
    return lathe(prof, 96)


BITE = math.radians(-68.0)  # where the crown's rim is eaten away: in front, a little to the right (angle round z from +x)


def bite(a, seed=11):
    """How deep the damage goes at an angle round the piston: 0 none, 1 the worst; ragged, about 50 degrees wide."""
    d = (np.asarray(a) - BITE + math.pi) % (2 * math.pi) - math.pi
    rng = np.random.default_rng(seed)
    rough = sum(rng.uniform(0.05, 0.14) * np.sin(rng.integers(9, 60) * d + rng.uniform(0, 6)) for _ in range(6))
    return np.clip(1.25 * np.clip(1 - np.abs(d / math.radians(27)) ** 2.4, 0, 1) * (0.86 + rough), 0, 1)


def damaged_piston():
    """The same piston after knock: a bite melted out of the crown's rim, down to the top ring. Only metal is taken away, so it still
    clears its wall. Returns the mesh; piston_burn gives where it is burnt."""
    r = 43.08
    prof = [(0.0, 26.0), (34.0, 26.0), (38.0, -26.0), (r, -26.0)]
    for z in (12.0, 18.0, 24.0):
        prof += [(r, z), (r - 2.2, z), (r - 2.2, z + 1.8), (r, z + 1.8)]
    prof += [(r, 26.6), (r, 27.6), (r, 28.8), (r, 30.2), (r, 32.0), (41.0, 32.0), (38.5, 32.0), (36.0, 32.0), (33.0, 32.0), (30.0, 32.0), (26.0, 29.8), (0.0, 29.8)]
    V, F = lathe(prof, 288)
    V = np.array(V)
    rad, a, z = np.hypot(V[:, 0], V[:, 1]), np.arctan2(V[:, 1], V[:, 0]), V[:, 2].copy()
    w = bite(a) * (z > 26.0) * np.clip((rad - 29.0) / 9.0, 0, 1)
    lump = 0.8 * np.sin(23 * a + 0.9 * rad) + 0.6 * np.sin(41 * a - 1.7 * rad)
    V[:, 2] -= w * np.maximum((z - 26.3) * 0.92 + lump * np.clip((z - 27.0) / 3, 0, 1), 0)
    k = 1 - w * np.clip((z - 26.0) / 6.0, 0, 1) * 0.17
    V[:, :2] *= k[:, None]
    return V, F


def piston_burn():
    """0..1 a point of damaged_piston: soot round the bite, bare melted metal in it (over 0.75)."""
    V = np.asarray(parts()["Piston damaged"][0][0], float)
    a, rad, z = np.arctan2(V[:, 1], V[:, 0]), np.hypot(V[:, 0], V[:, 1]), V[:, 2]
    d = np.abs((a - BITE + math.pi) % (2 * math.pi) - math.pi)
    soot = np.clip(1 - (d / math.radians(48)) ** 2, 0, 1) * np.clip((z - 11.0) / 9.0, 0, 1) * np.clip((rad - 12.0) / 14.0, 0, 1)
    return np.where(bite(a) * (z > 26.0) * (rad > 30.0) > 0.35, 1.0, 0.70 * soot)


def rod():
    """The connecting rod, its small end at the origin, its big end ROD below."""
    small = ring([(9.0, -9.0), (15.0, -9.0), (15.0, 9.0), (9.0, 9.0)], 40, "y")
    big = moved(ring([(17.0, -9.0), (26.0, -9.0), (26.0, 9.0), (17.0, 9.0)], 48, "y"), (0, 0, -ROD))
    beam = xprism([(-8.0, -14.0), (8.0, -14.0), (12.0, -ROD + 25.0), (-12.0, -ROD + 25.0)], -4.0, 4.0)
    flange = [xprism([(s * 6.0, -14.0), (s * 9.0, -14.0), (s * 13.5, -ROD + 25.0), (s * 10.0, -ROD + 25.0)][:: s], -7.0, 7.0) for s in (1, -1)]
    pin = lathe([(8.98, -37.5), (8.98, 37.5)], 32, "y")
    return join(small, big, beam, *flange, pin)


def crank():
    """One web with its counterweight, the pin the rod runs on and the journal behind (the axis along y, the pin straight up)."""
    arc = [(62.0 * math.cos(a), 62.0 * math.sin(a)) for a in np.linspace(math.radians(200), math.radians(340), 20)]
    web = arc + [(40.0, 10.0), (28.0, THROW + 12.0), (18.0, THROW + 24.0), (0.0, THROW + 28.0), (-18.0, THROW + 24.0), (-28.0, THROW + 12.0), (-40.0, 10.0)]
    body = xprism(web, 11.0, 25.0)
    pin = moved(lathe([(16.9, -12.0), (16.9, 12.0)], 40, "y"), (0, 0, THROW))
    cap = moved(lathe([(7.0, -13.2), (7.0, -11.5)], 24, "y"), (0, 0, THROW))
    journal = lathe([(21.0, 24.0), (21.0, 44.5)], 48, "y")
    marks = [moved(lathe([(4.6, 9.6), (4.6, 11.5)], 24, "y"), (x, 0, -38.0)) for x in (-24.0, 0.0, 24.0)]
    return join(body, pin, cap, journal, *marks)


def crankcase():
    """The plate behind that carries the crank and the cylinder."""
    plate = box((-78.0, 45.0, LIFT), (78.0, 57.0, 169.98), 0.0)
    foot = box((-90.0, 26.5, LIFT), (90.0, 90.0, 9.0), 5.0)
    boss = moved(ring([(21.1, 0), (32.0, 0), (32.0, 11.2), (21.1, 11.2)], 48, "y"), (0, 34.0, CRANK_Z))
    return join(plate, foot, boss)


def port_flange(s):
    """The collar that covers the joint between a pipe and the head (its sawn face a little behind the pipe's own: no two faces in one plane)."""
    ring_ = half_ring(62.02, 67.6, 14.6, 24.6, 48)
    return shift(ring_ if s > 0 else mirrored(ring_), (0, 0.35, HEAD_Z + 36.7))


def runner():
    return merge(tube_half(RUNNER, 16.0, 12.5, flat=True), port_flange(-1))


def exhaust_stub():
    """Flush on the head's side: its first end used to be cut square to the pipe, which left a gap above and buried teeth below."""
    p = arc_path([(62.02, 0, HEAD_Z + 36.7), (118.0, 0, HEAD_Z + 52.0), (170.0, 0, HEAD_Z + 52.0)], 50.0, 8)
    return merge(tube_half(p, 16.0, 12.5, flat=True), port_flange(1))


def nozzle():
    """The injector let into the runner's roof: it points down the stream."""
    m = lathe([(0.0, -9.0), (1.6, -9.0), (2.6, -3.0), (4.2, -1.0), (4.2, 10.0), (7.0, 10.0), (7.0, 17.0), (3.4, 18.0), (3.4, 34.0), (0.0, 34.0)], 32)
    return moved(m, (-150.0, 5.0, HEAD_Z + 66.0), rot("y", math.radians(-28)))


# ---------------------------------------------------------------- the intercooler


def _tz(i):
    return CORE["z0"] + i * CORE["pitch"]


OPEN_TUBES = (7, 8, 9)  # their front halves are sawn away, so that the air inside shows


def cooler_tubes():
    X, d, h = CORE["x"], CORE["depth"], CORE["tube"]
    out = []
    for i in range(CORE["tubes"]):
        z = _tz(i)
        if i in OPEN_TUBES:
            y0 = d / 2
            out += [plain(box((-X, y0, z - h / 2 - 1.6), (X, d, z - h / 2 - 0.6))), plain(box((-X, y0, z + h / 2 + 0.6), (X, d, z + h / 2 + 1.6))), plain(box((-X, d - 1.0, z - h / 2 - 0.7), (X, d, z + h / 2 + 0.7)))]
        else:
            out.append(plain(xround(-X, X, 0.0, d, z - h / 2, z + h / 2)))
    return merge(*out)


def xround(x0, x1, y0, y1, z0, z1):
    """A flat tube along x with rounded noses."""
    r, ym = (z1 - z0) / 2, (z0 + z1) / 2
    out = [(y1 - r + r * math.cos(a), ym + r * math.sin(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, 9)] + [(y0 + r - r * math.cos(a), ym + r * math.sin(a)) for a in np.linspace(math.pi / 2, -math.pi / 2, 9)]
    V, F = prism(out, x0, x1)
    return V[:, [2, 0, 1]], F


def cooler_fins(step=5.0):
    """Folded foil between each pair of tubes."""
    X, d, h = CORE["x"] - 1.0, CORE["depth"], CORE["tube"]
    out = []
    n = int(2 * X / step)
    xs = np.linspace(-X, X, n + 1)
    for i in range(CORE["tubes"] - 1):
        cut = i in OPEN_TUBES or i + 1 in OPEN_TUBES
        y0 = d / 2 + 1.0 if cut else 2.0
        lo = _tz(i) + (h / 2 + (1.6 if i in OPEN_TUBES else 0.0)) + LIFT
        hi = _tz(i + 1) - (h / 2 + (1.6 if i + 1 in OPEN_TUBES else 0.0)) - LIFT
        z = np.where(np.arange(n + 1) % 2 == 0, lo, hi)
        t = 0.32
        front = [[(x, y, q + s * 0.0) for x, q in zip(xs, z)] for y in (y0, d - 2.0) for s in (1,)]
        a = np.array(front)
        b = a[::-1] + (t, 0, 0)
        out.append(grid(np.concatenate([a, b]), close_u=True))
    return join(*out)


def cooler_tank(side):
    """A cast end tank with its pipe stub; side -1 takes the hot air in (cool_tank gives it back)."""
    X, d = CORE["x"], CORE["depth"]
    z0, z1 = _tz(0) - 12.0, _tz(CORE["tubes"] - 1) + 12.0
    prof = [(0.0, z0), (0.0, z1), (18.0, z1), (30.0, z1 - 10.0), (34.0, (z0 + z1) / 2), (30.0, z0 + 10.0), (18.0, z0)]
    body = xprism([(side * (X + 0.02 + x), z) for x, z in prof][:: side], -2.0, d + 2.0)
    ribs = [xprism([(side * (X + 0.02), z), (side * (X + 31.0), z), (side * (X + 31.0), z + 3.0), (side * (X + 0.02), z + 3.0)][:: side], -4.5, d + 4.5) for z in np.linspace(z0 + 26, z1 - 26, 5)]
    zp = _tz(8)
    pipe = sweep(arc_path([(side * (X + 26.0), d / 2, zp), (side * (X + 66.0), d / 2, zp), (side * (X + 92.0), d / 2, zp + 70.0)], 30.0, 10), 19.0, 32, 15.5)
    foot = box((min(side * (X + 4), side * (X + 26)), 4.0, LIFT), (max(side * (X + 4), side * (X + 26)), d - 4.0, z0 + 2.0), 3.0)
    pad = box((min(side * (X - 4), side * (X + 40)), -6.0, LIFT), (max(side * (X - 4), side * (X + 40)), d + 6.0, 6.0), 4.0)
    return join(body, *ribs, pipe, foot, pad)


def cool_tank():
    """The tank the cooled air leaves by, its front half sawn off with its pipe's: a back, a wall all round but where the pipe lets in."""
    X, d = CORE["x"], CORE["depth"]
    m, zp = d / 2, _tz(8)
    z0, z1 = _tz(0) - 12.0, _tz(CORE["tubes"] - 1) + 12.0
    mid = (z0 + z1) / 2
    slope = lambda z: 30.0 + 4.0 * (z1 - 10.0 - z) / (z1 - 10.0 - mid)  # noqa: E731  (the outer wall's x above the middle)
    lo, hi = zp - 17.2, zp + 17.2
    out = [(slope(hi), hi), (30.0, z1 - 10.0), (18.0, z1), (0.0, z1), (0.0, z0), (18.0, z0), (30.0, z0 + 10.0), (34.0, mid), (slope(lo), lo)]
    inn = [(slope(hi) - 3.0, hi), (27.0, z1 - 11.6), (16.9, z1 - 3.0), (3.0, z1 - 3.0), (3.0, z0 + 3.0), (16.9, z0 + 3.0), (27.0, z0 + 11.6), (31.0, mid), (slope(lo) - 3.0, lo)]
    at = lambda p, y: (X + 0.02 + p[0], y, p[1])  # noqa: E731
    V, F = grid([[at(o, m), at(o, d + 2.0), at(i, d + 2.0), at(i, m)] for o, i in zip(out, inn)], close_v=True)
    k = 4 * (len(out) - 1)
    wall = V, F + [(3, 2, 1, 0), (k, k + 1, k + 2, k + 3)], [CUT if j % 4 == 3 else 0 for j in range(len(F))] + [0, 0]
    prof = [(0.0, z0), (0.0, z1), (18.0, z1), (30.0, z1 - 10.0), (34.0, mid), (30.0, z0 + 10.0), (18.0, z0)]
    back = xprism([(X + 0.06 + x * 0.997, z) for x, z in prof], d - 1.0, d + 1.96)
    pipe = tube_half(arc_path([(X + 29.6, m, zp), (X + 66.0, m, zp), (X + 92.0, m, zp + 70.0)], 30.0, 10), 19.0, 15.5, 30, flat=True)
    foot = box((X + 4, m + 0.6, LIFT), (X + 26, d - 4.0, z0 + 0.6), 3.0)
    pad = box((X - 4, -6.0, LIFT), (X + 40, d + 6.0, 6.0), 4.0)
    return merge(wall, plain(back), pipe, plain(foot), plain(pad))


def tank_air(q):
    """Points inside the opened tank for shares q (n x 3, 0..1): across, from the sawn face back, and up."""
    X, d = CORE["x"], CORE["depth"]
    z0, z1 = _tz(0) - 7.5, _tz(CORE["tubes"] - 1) + 7.5
    q = np.asarray(q, float)
    z = z0 + (z1 - z0) * q[:, 2]
    wide = np.interp(z, [z0, z0 + 7.5, (z0 + z1) / 2, z1 - 7.5, z1], [12.0, 21.5, 25.5, 21.5, 12.0])
    return np.stack([X + 4.5 + wide * q[:, 0], d / 2 + 0.6 + (d / 2 - 4.0) * q[:, 1], z], 1)


def cooler_plates():
    """The core's top and bottom bars."""
    X, d = CORE["x"], CORE["depth"]
    z0, z1 = _tz(0) - CORE["tube"] / 2, _tz(CORE["tubes"] - 1) + CORE["tube"] / 2
    return join(box((-X, 0.0, z0 - 5.0), (X, d, z0 - LIFT)), box((-X, 0.0, z1 + LIFT), (X, d, z1 + 5.0)))


# ---------------------------------------------------------------- the marks in the air


def arrow_mark():
    """A solid little arrow: it flies along +x, its flat face toward -y."""
    out = [(-8.0, -1.7), (0.5, -1.7), (0.5, -4.6), (8.0, 0.0), (0.5, 4.6), (0.5, 1.7), (-8.0, 1.7)]
    return xprism(out, -0.55, 0.55)


def bench():
    return box((-420.0, -150.0, -34.0), (1840.0, 260.0, 0.0))


# ---------------------------------------------------------------- the parts

# name: (mesh, station, part, materials: the body's and the sawn face's)
@functools.lru_cache(maxsize=None)
def parts() -> dict:
    iron, alu, steel = "cast iron", "cast aluminium", "steel"
    P = {
        "Turbine housing": (turbine_housing(), "turbo", "turbine_housing", ("hot iron", "sawn iron")),
        "Compressor housing": (compressor_housing(), "turbo", "compressor_housing", (alu, "sawn aluminium")),
        "Centre housing": (centre_housing(), "turbo", "centre_housing", (iron, "sawn iron")),
        "Heat shield": (heat_shield(), "turbo", "heat_shield", ("scorched", "sawn iron")),
        "Coolant": (coolant(), "turbo", "coolant", ("coolant", "coolant")),
        "Journal bearing": (bearing(), "turbo", "journal_bearing", ("bronze", "bronze")),
        "Oil films": (oil_films(), "turbo", "oil", ("oil", "oil")),
        "Oil pipe": (oil_pipe(), "turbo", "oil_pipe", ("stainless",)),
        "Compressor wheel": (compressor_wheel(), "turbo", "compressor_wheel", ("wheel aluminium",)),
        "Turbine wheel": (turbine_wheel(), "turbo", "turbine_wheel", ("hot wheel",)),
        "Wastegate": (wastegate(), "turbo", "wastegate", ("stainless",)),
        "Actuator rod": (actuator_rod(), "turbo", "actuator_rod", (steel, "rubber hose")),
        "Actuator": (actuator(), "turbo", "actuator", ("zinc", "sawn iron")),
        "Actuator spring": (actuator_spring(), "turbo", "actuator", (steel,)),
        "Bracket": (bracket(), "turbo", "bracket", ("zinc",)),
        "Hose": (hose(), "turbo", "hose", ("rubber hose", "sawn rubber")),
        "Gauge": (gauge(), "turbo", "gauge", ("stainless",)),
        "Gauge face": (gauge_face(), "turbo", "gauge", ("dial white", "dial black", "dial red")),
        "Gauge needle": (gauge_needle(), "turbo", "gauge", ("dial black",)),
        "Coin": (coin(), "turbo", "coin", ("coin nickel",)),
        "Coin stand": (coin_stand(), "turbo", "coin_stand", (steel,)),
        "Stand": (stand(), "turbo", "stand", ("black steel",)),
        "Slice housing": (slice_housing(), "slice", "slice_housing", (iron, "sawn iron")),
        "Slice feed": (slice_feed(), "slice", "slice_oil", ("oil",)),
        "Slice outer film": (slice_film(False), "slice", "slice_oil", ("film oil",)),
        "Slice bearing": (slice_bearing(), "slice", "slice_bearing", ("bronze",)),
        "Slice inner film": (slice_film(True), "slice", "slice_oil", ("film oil",)),
        "Slice shaft": (slice_shaft(), "slice", "slice_shaft", (steel,)),
        "Coke inner": (coke(True), "slice", "coke", ("carbon",)),
        "Coke outer": (coke(False, 9), "slice", "coke", ("carbon",)),
        "Barrel": (barrel(), "engine", "barrel", (iron, "sawn iron")),
        "Head": (head(), "engine", "head", (alu, "sawn aluminium")),
        "Intake valve": (valve(), "engine", "intake_valve", (steel,)),
        "Exhaust valve": (valve(), "engine", "exhaust_valve", (steel,)),
        "Intake spring": (valve_spring(), "engine", "head", (steel,)),
        "Exhaust spring": (valve_spring(), "engine", "head", (steel,)),
        "Piston": (piston(), "engine", "piston", ("milled aluminium",)),
        "Piston damaged": (damaged_piston(), "engine", "piston", ("burnt aluminium",)),
        "Rod": (rod(), "engine", "rod", (steel,)),
        "Crank": (crank(), "engine", "crank", (steel,)),
        "Crankcase": (crankcase(), "engine", "crankcase", (iron,)),
        "Runner": (runner(), "engine", "runner", (alu, "sawn aluminium")),
        "Exhaust stub": (exhaust_stub(), "engine", "exhaust_stub", ("hot iron", "sawn iron")),
        "Nozzle": (nozzle(), "engine", "nozzle", ("brass",)),
        "Cooler tubes": (cooler_tubes(), "cooler", "cooler_tubes", ("brazed aluminium",)),
        "Cooler fins": (cooler_fins(), "cooler", "cooler_fins", ("fin foil",)),
        "Cooler plates": (cooler_plates(), "cooler", "cooler_tubes", ("brazed aluminium",)),
        "Hot tank": (cooler_tank(-1), "cooler", "hot_tank", (alu,)),
        "Cool tank": (cool_tank(), "cooler", "cool_tank", (alu, "sawn aluminium")),
        "Bench": (bench(), "world", "bench", ("bench steel",)),
    }
    return {k: ((m if len(m) == 3 else plain(m)), st, part, mats) for k, (m, st, part, mats) in P.items()}


@functools.lru_cache(maxsize=None)
def verts(name) -> np.ndarray:
    """A part's own points in metres, as built (its frame is its station's, or its pivot's: turbo_sim.pose places it)."""
    return np.asarray(parts()[name][0][0], float) * MM * SCALE


def world(station, p=(0.0, 0.0, 0.0)) -> np.ndarray:
    """A point of a station (mm) in the world (metres)."""
    base = STATIONS.get(station, (0.0, 0.0, 0.0))
    return (np.asarray(base, float) + np.asarray(p, float)) * MM * SCALE
