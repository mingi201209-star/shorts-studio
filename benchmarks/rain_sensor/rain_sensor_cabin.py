"""EP.84 (EP.83's, its room mirror made anew). What stands behind the compact's glass (its lining, seats, dashboard, wheel and mirror), what carries it (rails, cradle, arms, struts,
a carrier for the radiator, floor) and its four wheels. Plain numpy, in metres, in the car's own frame (rain_sensor_body)."""

from __future__ import annotations

import math

import numpy as np

from benchmarks.detail import geom as DG
from benchmarks.muffler_drain.muffler_geom import box, grid, join, lathe, moved, ring, rot, sweep

from . import rain_sensor_body as B
from . import rain_sensor_cut as cut

AXLES, WHEEL_R, TRACK, SILL = B.AXLES, B.WHEEL_R, B.TRACK, B.SILL
ENGINE_AT = np.array([0.10, -1.16, 0.415])  # where the engine's feet stand in the cradle (the engine itself is not in this film)


def pad(rows, n=28, p=0.42):
    """A cushion: a loft of soft rectangles. rows: (middle, across, over, half width, half thickness, how far its sides stand forward)."""
    P = []
    for c, a, o, w, h, side in rows:
        c, a, o = (np.asarray(v, float) for v in (c, a, o))
        ring_ = []
        for q in np.linspace(0, 2 * math.pi, n, endpoint=False):
            u, v = np.sign(math.cos(q)) * abs(math.cos(q)) ** p, np.sign(math.sin(q)) * abs(math.sin(q)) ** p
            ring_.append(c + a * w * u + o * (h * v + side * abs(u) ** 5))
        P.append(ring_)
    V, F = grid(np.array(P), close_v=True)
    return V, F + [tuple(range(n))[::-1], tuple((len(P) - 1) * n + i for i in range(n))]


def _run(path, wide, thick, side=0.0, across=(1, 0, 0), at=(0, 0, 0), shut=0.035, n=28):
    """A cushion along a path of points in the plane across `across`; round at both ends."""
    P = np.asarray(path, float) + at
    P = cut.even(cut.curve(P, 6), 0.03)
    T = cut.unit(np.gradient(P, axis=0))
    O = cut.unit(np.cross(np.asarray(across, float), T))
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    long = s[-1]
    rows = []
    for p, o, d in zip(P, O, s):
        e = min(d, long - d)
        k = max(0.10, math.sqrt(max(0.0, 1 - (1 - min(1.0, e / shut)) ** 2)))
        t = d / long
        w, h = np.interp(t, np.linspace(0, 1, len(wide)), wide), np.interp(t, np.linspace(0, 1, len(thick)), thick)
        rows.append((p, across, o, w - (1 - k) * shut, h * k, side * k))
    return pad(rows, n)


def seat(x):
    """One front seat: its cushion, its back with raised sides, a head rest on two posts, its rails."""
    out = [_run([(0, -0.150, 0.500), (0, 0.050, 0.505), (0, 0.290, 0.480)], (0.235, 0.250, 0.240), (0.066, 0.072, 0.070), -0.034, at=(x, 0, 0)),
           _run([(0, 0.275, 0.470), (0, 0.335, 0.680), (0, 0.420, 0.900), (0, 0.480, 1.075)], (0.225, 0.245, 0.235, 0.190), (0.062, 0.058, 0.050, 0.040), -0.040, at=(x, 0, 0)),
           _run([(0, 0.488, 1.112), (0, 0.508, 1.190), (0, 0.520, 1.268)], (0.112, 0.128, 0.108), (0.044, 0.050, 0.040), at=(x, 0, 0), shut=0.045)]
    posts = [sweep([(x + s * 0.052, 0.470, 1.040), (x + s * 0.052, 0.490, 1.130)], 0.0062, 10) for s in (1, -1)]
    feet = [box((x + s * 0.19 - 0.020, -0.12, 0.298), (x + s * 0.19 + 0.020, 0.34, 0.440)) for s in (1, -1)]
    return join(*out), join(*posts, *feet)


def bench():
    """The rear seat, three head rests on it."""
    out = [_run([(0, 0.790, 0.520), (0, 0.980, 0.530), (0, 1.190, 0.500)], (0.600, 0.610, 0.600), (0.070, 0.076, 0.070), -0.012), _run([(0, 1.170, 0.480), (0, 1.235, 0.720), (0, 1.330, 0.985)], (0.600, 0.610, 0.590), (0.062, 0.062, 0.046), -0.010)]
    out += [_run([(0, 1.335, 1.010), (0, 1.352, 1.075), (0, 1.362, 1.135)], (0.098, 0.110, 0.092), (0.036, 0.040, 0.034), at=(x, 0, 0), shut=0.036) for x in (-0.40, 0.0, 0.40)]
    return join(*out)


def lining():
    """The inside of the body, a hand's width in from its skin, with its openings at the panes. Slot 0 dark, 1 pale cloth, 2 black reveals."""
    s = B.fresh()
    s.drop(lambda C, n: (C[:, 1] < -0.815) | (C[:, 1] > 1.93) | (C[:, 2] < 0.300) | (np.hypot(C[:, 1] - AXLES[1], C[:, 2] - WHEEL_R) < 0.43))  # (nothing where the rear wheels move)
    holes = [(cut.TOP, "screen", "top"), (cut.TOP, "rear", "top"), *((cut.SIDE, n, "side") for n in B.PANES)]
    for view, name, _ in holes:
        s.edge(view, cut.shifted(B.outline(name), -0.007))
    V, F, _, N = s.mesh()
    C = np.array([V[list(f)].mean(0) for f in F])
    pale = C[:, 2] > np.array([float(B.belt_z(y)) for y in C[:, 1]]) + 0.055
    V = V - 0.034 * N
    out = [(V, [tuple(f)[::-1] for f in F], pale.astype(int).tolist())]
    out.append(B.mirrored(out[0]))
    d0 = B.SUNK + B.PANE + 0.0002
    for view, name, which in holes:
        a = cut.even(B.outline(name), 0.02, True)
        (P, M), (Q, K) = B.caster(which).at(a), B.caster(which).at(cut.shifted(a, -0.0075))
        n = len(a)
        m = (np.concatenate([P - d0 * M, Q - 0.0345 * K]), [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], [2] * n)
        out += [m] if which == "top" else [m, B.mirrored(m)]
    return B.with_slots(out)


def dashboard():
    """The dashboard from side to side, a hood over the instruments on the driver's side (left: +x)."""
    rows = []
    for x in np.linspace(-0.775, 0.775, 45):
        hood = 0.042 * math.exp(-(((x - 0.36) / 0.150) ** 4))
        e = 0.020 * max(0.0, abs(x) - 0.60) / 0.175
        rows.append([(x, y - e, z + h * hood) for y, z, h in ((-0.800, 0.880, 0), (-0.800, 0.930, 0), (-0.730, 0.948, 0), (-0.640, 0.955, 0.35), (-0.560, 0.955, 0.95), (-0.500, 0.946, 1.0), (-0.468, 0.928, 0.9), (-0.455, 0.900, 0.3), (-0.462, 0.850, 0), (-0.490, 0.760, 0), (-0.520, 0.650, 0), (-0.600, 0.560, 0), (-0.800, 0.560, 0))])
    V, F = grid(np.array(rows), close_v=True)
    n = 13
    slab = V, F + [tuple(range(n))[::-1], tuple(44 * n + i for i in range(n))]
    screen = moved(box((-0.118, -0.0065, -0.066), (0.118, 0.0065, 0.066), 0.004), (0.0, -0.492, 1.006), rot("x", math.radians(-14)))
    foot = box((-0.045, -0.512, 0.935), (0.045, -0.492, 0.962))
    vents = [box((x - 0.12, -0.772, 0.9385), (x + 0.12, -0.760, 0.9475)) for x in (-0.45, -0.15, 0.15, 0.45)]
    tunnel = _run([(0, -0.560, 0.500), (0, -0.300, 0.420), (0, 0.300, 0.400), (0, 0.700, 0.370)], (0.105, 0.095, 0.095, 0.080), (0.110, 0.090, 0.085, 0.070))
    knob = join(sweep([(0.0, -0.270, 0.480), (0.0, -0.262, 0.590)], 0.0085, 10), moved(lathe([(0.0, -0.020), (0.019, -0.016), (0.024, 0.004), (0.018, 0.022), (0.0, 0.027)], 20), (0.0, -0.260, 0.600)))
    return join(slab, foot, *vents, tunnel, knob), screen


def steering_wheel():
    """A padded rim on three spokes, its hub and column."""
    c, tilt = np.array([0.36, -0.372, 0.918]), rot("x", math.radians(90 - 24))
    R, r = 0.184, 0.0150
    P = [[((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), 0.86 * r * math.sin(b)) for b in np.linspace(0, 2 * math.pi, 12, endpoint=False)] for a in np.linspace(0, 2 * math.pi, 64, endpoint=False)]
    rim = grid(np.array(P), close_u=True, close_v=True)
    out = [rim, lathe([(0.0, -0.040), (0.052, -0.036), (0.064, -0.014), (0.060, 0.004), (0.040, 0.012), (0.0, 0.014)], 32)]
    for a in (math.radians(8), math.radians(172), math.radians(270)):
        u, v = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
        rows = [[p * u + w * s * v + (0, 0, h) for s, h in ((-1, z - 0.007), (1, z - 0.007), (0.8, z + 0.006), (-0.8, z + 0.006))] for p, w, z in ((0.040, 0.034, -0.006), (0.100, 0.024, -0.002), (R - 0.004, 0.019, 0.0))]
        out.append(B._loft(rows))
    m = join(*out)
    back = tilt @ np.array([0, 0, 1.0])
    s = -1.0 if back[1] > 0 else 1.0
    return join(moved(m, c, tilt), sweep([tuple(c + s * 0.02 * back), tuple(c + s * 0.16 * back)], 0.034, 18))


STEM_Y = -0.222  # where the mirror's stem meets the windscreen (from above)
MIRROR_AT = (0.0, -0.158, 1.262)


def room_mirror():
    """The mirror under the windscreen's upper edge: a round foot on the glass, a stem, the case with its bright face toward the seats.
    Slot 2 black, 5 the mirror itself."""
    (p,), (n,) = B.caster("top").at([(0.0, STEM_Y)])
    at = np.array(MIRROR_AT)
    turn = rot("x", math.radians(10))
    body = moved(_run([(-0.122, 0, 0), (0.0, 0.0, 0.002), (0.122, 0, 0)], (0.031, 0.035, 0.031), (0.013, 0.016, 0.013), across=(0, 0, 1), shut=0.016), at, turn)
    face = []
    for q in np.linspace(0, 2 * math.pi, 40, endpoint=False):
        u, v = np.sign(math.cos(q)) * abs(math.cos(q)) ** 0.45, np.sign(math.sin(q)) * abs(math.sin(q)) ** 0.75
        face.append((0.114 * u, 0.0172, 0.0285 * v))
    glass = moved((np.array(face), [tuple(range(40))]), at, turn)
    foot = p - (B.SUNK + B.PANE) * n
    R = B._stand(-n)
    button = moved(lathe([(0.0, 0.0), (0.0150, 0.0), (0.0150, 0.0030), (0.0110, 0.0060), (0.0, 0.0065)], 28), foot, R)
    stem = sweep([tuple(foot - 0.004 * n), tuple(at + (0, -0.030, 0.020)), tuple(at + (0, -0.008, 0.004))], 0.0068, 12)
    return [(*join(body, button, stem), 2), (*glass, 5)]


def cabin():
    """All of it. Slot 0 dark plastic, 1 pale cloth, 2 black, 3 seat cloth, 4 bright metal, 5 the room mirror's face."""
    seats = [seat(x) for x in (0.36, -0.36)]
    dash, screen = dashboard()
    floor = join(box((-0.770, -0.800, 0.262), (0.770, 0.880, 0.300)), box((-0.590, 0.870, 0.264), (0.590, 1.880, 0.302)))  # (narrower between the rear wheels)
    shelf = box((-0.640, 1.420, 0.930), (0.640, 1.790, 0.944))
    out = [lining(), (*dash, 0), (*screen, 2), (*steering_wheel(), 2), *room_mirror(), (*floor, 0), (*shelf, 0), (*bench(), 3)]
    for cloth, metal in seats:
        out += [(*cloth, 3), (*metal, 4)]
    return B.with_slots(out)


# ---------------------------------------------------------------- what carries it


def _tube(path, wide, high, bend=0.0):
    """A square-section member along a path, its edges broken."""
    P = np.asarray(path, float)
    T = cut.unit(np.gradient(P, axis=0))
    c = 0.22 * min(wide, high)
    w, h = wide / 2, high / 2
    out = []
    for p, t in zip(P, T):
        a = cut.unit(np.cross((0, 0, 1.0) if abs(t[2]) < 0.9 else (0, 1.0, 0), t))
        o = np.cross(t, a)
        out.append([p + a * u + o * v for u, v in ((-w + c, -h), (w - c, -h), (w, -h + c), (w, h - c), (w - c, h), (-w + c, h), (-w, h - c), (-w, -h + c))])
    return B._loft(out)


def _plate(outline, n, thick, at=(0, 0, 0)):
    """A pressed plate: an outline of points in space, `thick` along n, its edge turned."""
    P, n = np.asarray(outline, float) + at, cut.unit(n)
    c = P.mean(0)
    small = c + (P - c) * 0.965
    return B._layers([small - n * thick / 2, P - n * thick * 0.30, P + n * thick * 0.30, small + n * thick / 2], True)


BEAM_Z = 0.385  # the bumper beam's middle: low enough that the lens looks over it at the starter


def frame():
    """The car's bones, which stay when its skin clears away: two rails to the front, a carrier for the radiator, the cradle under the engine
    with its two feet, an arm, a strut and a shaft to every front wheel, bulkhead, floor and the rear beam. Slot 0 grey steel, 1 black, 2 rubber, 3 bright."""
    out = []
    add = lambda m, k=0: out.append((m[0], m[1], k))  # noqa: E731
    ex, ey, ez = ENGINE_AT
    pan = ez - 0.168
    for s in (1, -1):
        add(_tube([(s * 0.470, -1.800, 0.440), (s * 0.470, -1.520, 0.440), (s * 0.478, -1.250, 0.430), (s * 0.490, -1.020, 0.400), (s * 0.500, -0.860, 0.300), (s * 0.505, -0.700, 0.215), (s * 0.505, 1.000, 0.215), (s * 0.500, 1.150, 0.300), (s * 0.480, 1.400, 0.360), (s * 0.480, 1.780, 0.360)], 0.066, 0.092))
        add(_tube([(s * 0.735, -0.800, 0.245), (s * 0.740, 0.920, 0.245)], 0.080, 0.085))  # (the sill)
        # the tower the strut hangs from, and the panel between it and the rail
        add(_plate([(s * 0.512, -1.430, 0.470), (s * 0.512, -0.905, 0.470), (s * 0.520, -0.905, 0.800), (s * 0.520, -1.020, 0.846), (s * 0.520, -1.360, 0.836), (s * 0.516, -1.470, 0.760)], (1, 0, 0), 0.0030))
        add(moved(ring([(0.030, 0.0), (0.098, -0.004), (0.110, -0.050), (0.114, -0.050), (0.102, 0.002), (0.030, 0.0045)], 40), (s * 0.592, -1.185, 0.846), rot("y", s * 0.10)))
        low, up = np.array([s * 0.655, -1.200, 0.300]), np.array([s * 0.592, -1.185, 0.850])
        way = cut.unit(up - low)
        R = B._stand(way)
        add(moved(lathe([(0.0, 0.0), (0.026, 0.0), (0.026, 0.300), (0.022, 0.306), (0.0, 0.306)], 28), low, R), 1)
        add(moved(lathe([(0.0, 0.30), (0.0110, 0.30), (0.0110, 0.545), (0.0, 0.545)], 20), low, R), 3)
        add(moved(ring([(0.024, 0.236), (0.074, 0.242), (0.080, 0.252), (0.080, 0.256), (0.024, 0.248)], 36), low, R), 1)
        spring = DG.coil_spring(11.8, 126.0, 5.5, 272.0, ends="closed", detail=0.6, axis="z")
        add(moved((np.asarray(spring[0], float) * 0.001, spring[1]), low + 0.256 * way, R), 1)
        # the lower arm, its ball joint in the wheel's upright; the shaft with its two boots
        z = 0.212
        add(_plate([(s * 0.345, -1.345, z), (s * 0.395, -1.365, z), (s * 0.520, -1.292, z - 0.004), (s * 0.640, -1.240, z - 0.012), (s * 0.672, -1.200, z - 0.014), (s * 0.640, -1.165, z - 0.012), (s * 0.500, -1.080, z - 0.002), (s * 0.395, -0.985, z), (s * 0.345, -0.995, z), (s * 0.360, -1.060, z), (s * 0.455, -1.170, z - 0.002), (s * 0.360, -1.285, z)], (0, 0, 1), 0.026))
        for y in (-1.345, -0.995):
            add(moved(lathe([(0.0, -0.028), (0.021, -0.028), (0.021, 0.028), (0.0, 0.028)], 22, "y"), (s * 0.362, y + (0.012 if y > -1.1 else -0.004), z)), 2)
        add(_plate([(s * 0.640, -1.265, 0.235), (s * 0.640, -1.135, 0.235), (s * 0.640, -1.125, 0.330), (s * 0.640, -1.165, 0.430), (s * 0.640, -1.235, 0.430), (s * 0.640, -1.275, 0.330)], (1, 0, 0), 0.036))
        inner = np.array([0.366, -1.090, 0.330]) if s > 0 else np.array([-0.395, -1.030, 0.330])
        outer = np.array([s * 0.676, -1.200, 0.305])
        way = cut.unit(outer - inner)
        add(sweep([tuple(inner - (0.0 if s > 0 else -0.0) * way), tuple(outer)], 0.0130, 18))
        for at, t in ((inner + 0.030 * way, way), (outer - 0.046 * way, -way)):
            boot = [(0.0135, 0.070)] + [(r, x) for k in range(5) for r, x in ((0.0200 + 0.0045 * k, 0.064 - 0.012 * k), (0.0165 + 0.0045 * k, 0.058 - 0.012 * k))] + [(0.0430, 0.000), (0.0430, -0.0306), (0.0, -0.0306)]
            add(moved(lathe([(0.0, 0.070), *boot], 26), at, B._stand(t)), 2)
        # the front mounting of the car's face
        add(_tube([(s * 0.400, -1.752, 0.205), (s * 0.400, -1.752, 0.745)], 0.046, 0.034))
    # the long shaft's middle runs behind the engine to its bearing
    add(sweep([(0.058, -1.030, 0.330), (-0.395, -1.030, 0.330)], 0.0135, 18))
    # the carrier for the radiator: a low beam, a tie across the top, the bumper's own beam ahead
    add(_tube([(-0.440, -1.752, 0.222), (0.440, -1.752, 0.222)], 0.050, 0.052))
    add(_tube([(-0.470, -1.752, 0.735), (0.0, -1.768, 0.738), (0.470, -1.752, 0.735)], 0.052, 0.036))
    lobes = cut.rounded([(-0.024, -0.041), (-0.024, -0.013), (-0.012, -0.007), (-0.012, 0.007), (-0.024, 0.013), (-0.024, 0.041), (0.024, 0.041), (0.024, -0.041)], 0.0045, n=3)
    add(B._loft([[(x, -1.878 + 0.075 * (x / 0.56) ** 2 + u, BEAM_Z + v) for u, v in lobes] for x in np.linspace(-0.560, 0.560, 25)]))
    for s in (1, -1):  # (its flange on the end of each rail)
        add(box((s * 0.470 - 0.056, -1.806, BEAM_Z - 0.052), (s * 0.470 + 0.056, -1.7985, 0.500)))
        for dx, z in ((-0.042, 0.484), (0.042, 0.484), (-0.042, BEAM_Z + 0.052), (0.042, BEAM_Z + 0.052)):
            add(moved(lathe([(0.0, 0.0), (0.0085, 0.0), (0.0085, 0.0062), (0.0, 0.0070)], 6), (s * 0.470 + dx, -1.8058, z), rot("x", math.pi / 2)), 3)
    # the cradle: a front and a back member and two sides under the engine, its two feet
    add(_tube([(-0.420, -1.375, 0.182), (0.420, -1.375, 0.182)], 0.062, 0.038))
    add(_tube([(-0.420, -0.955, 0.190), (0.420, -0.955, 0.190)], 0.100, 0.046))
    for s in (1, -1):
        add(_tube([(s * 0.385, -1.385, 0.182), (s * 0.385, -0.940, 0.190)], 0.070, 0.042))
        add(_tube([(s * 0.385, -0.955, 0.190), (s * 0.470, -0.930, 0.300), (s * 0.488, -0.960, 0.375)], 0.050, 0.040))
        add(_tube([(s * 0.385, -1.375, 0.182), (s * 0.455, -1.405, 0.290), (s * 0.470, -1.420, 0.405)], 0.050, 0.040))
    add(box((-0.400, ey - 0.02, 0.166), (0.400, ey + 0.05, 0.190)))
    add(box((ex - 0.30, ey - 0.015, 0.186), (ex - 0.26, ey + 0.045, pan + 0.0008)), 2)
    add(box((ex - 0.13, ey - 0.015, 0.186), (ex - 0.09, ey + 0.045, pan + 0.0008)), 2)
    # the steering rack behind the engine and its two rods
    add(sweep([(-0.300, -0.948, 0.300), (0.300, -0.948, 0.300)], 0.0230, 18), 1)
    for s in (1, -1):
        add(sweep([(s * 0.300, -0.948, 0.300), (s * 0.480, -0.985, 0.292), (s * 0.660, -1.080, 0.285)], 0.0080, 12), 3)
        add(box((s * 0.190 - 0.022, -0.975, 0.206), (s * 0.190 + 0.022, -0.925, 0.284)))
    # bulkhead, floor, the rear beam with an arm to each wheel
    columns = sorted({s * x for s in (1, -1) for x in (0.0, 0.070, 0.077, 0.083, 0.090, 0.315, 0.540, 0.547, 0.553, 0.560, 0.700)})
    press = lambda x, z: sum(max(0.0, 1.0 - ((z - k) / 0.021) ** 2) for k in (0.330, 0.430, 0.530, 0.630, 0.730)) * max(0.0, min(1.0, (0.245 - abs(abs(x) - 0.315)) / 0.020))  # noqa: E731  (beads pressed into the sheet)
    P = np.array([[(x, -0.872 - 0.0085 * press(x, z), z) for z in np.linspace(0.225, 0.880, 76)] for x in columns])
    V, F = grid(P)
    n = len(V)
    add((np.concatenate([V, V + (0, 0.003, 0)]), F + [tuple(n + i for i in f)[::-1] for f in F]))
    add(box((-0.720, -0.8665, 0.215), (0.720, 1.120, 0.232)))
    # on the bulkhead the brake's servo with its cylinder and reservoir; on the rail the battery, strapped to its tray
    x, z = 0.372, 0.672
    add(moved(lathe([(0.0, 0.004), (0.104, 0.004), (0.112, -0.010), (0.112, -0.046), (0.1165, -0.050), (0.1165, -0.058), (0.112, -0.062), (0.106, -0.092), (0.070, -0.108), (0.030, -0.112), (0.0, -0.112)], 56, "y"), (x, -0.876, z)), 1)
    add(moved(lathe([(0.0, 0.004), (0.026, 0.004), (0.026, -0.012), (0.019, -0.014), (0.019, -0.118), (0.015, -0.124), (0.0, -0.124)], 28, "y"), (x, -0.988, z)), 3)
    add(box((x - 0.030, -1.088, z + 0.017), (x + 0.030, -1.006, z + 0.062)), 1)
    add(moved(lathe([(0.0, 0.0), (0.019, 0.0), (0.019, 0.013), (0.0, 0.013)], 24), (x, -1.052, z + 0.0615)), 1)
    lo, hi = np.array([0.372, -1.665, 0.497]), np.array([0.502, -1.450, 0.672])
    add(box((lo[0] - 0.006, lo[1] - 0.006, 0.478), (hi[0] + 0.004, hi[1] + 0.006, lo[2] + 0.0005)))
    add(box(tuple(lo), tuple(hi)), 1)
    add(box((lo[0] + 0.004, lo[1] + 0.004, hi[2] - 0.0005), (hi[0] - 0.004, hi[1] - 0.004, hi[2] + 0.014)), 1)
    add(box((lo[0] - 0.005, -1.570, 0.480), (lo[0] + 0.001, -1.545, hi[2] + 0.0165)))
    add(box((lo[0] - 0.0044, -1.5695, hi[2] + 0.0135), (hi[0] + 0.003, -1.5455, hi[2] + 0.0170)))
    for y in (-1.632, -1.484):
        add(moved(lathe([(0.0, -0.001), (0.0105, -0.001), (0.0088, 0.019), (0.0, 0.0195)], 24), ((lo[0] + hi[0]) / 2 - 0.030, y, hi[2] + 0.014)), 3)
    add(_tube([(-0.500, 1.085, 0.285), (0.500, 1.085, 0.285)], 0.080, 0.070))
    for s in (1, -1):
        add(_tube([(s * 0.560, 0.900, 0.300), (s * 0.575, 1.085, 0.285), (s * 0.640, 1.300, 0.300)], 0.052, 0.056))
        add(sweep([(s * 0.600, 1.300, 0.300), (s * 0.676, 1.300, 0.305)], 0.030, 18))
        add(_tube([(s * 0.500, 0.900, 0.300), (s * 0.600, 0.900, 0.300)], 0.046, 0.046))
    return B.with_slots(out)


# ---------------------------------------------------------------- wheels


def wheel():
    """A tyre with its grooves and its side's raised ribs, an alloy rim with ten spokes in pairs, nuts, a valve, a disc and its caliper. Its axis along x,
    outside at +x. Slot 0 rubber, 1 alloy, 2 dark, 3 zinc, 4 disc steel, 5 caliper."""
    R, w = WHEEL_R, 0.0975
    side = [(0.206, 0.90), (0.2095, 0.965), (0.2150, 0.990), (0.2165, 1.012), (0.2195, 1.013), (0.2210, 1.000), (0.2360, 1.022), (0.2375, 1.036), (0.2400, 1.037), (0.2415, 1.024), (0.2560, 1.024), (0.2620, 1.018), (0.2635, 1.030), (0.2665, 1.029), (0.2680, 1.012), (0.2780, 0.985), (0.2900, 0.925), (0.2985, 0.840)]
    tread = [(R - 0.0008, 0.70), (R, 0.60)]
    for a, b in ((0.52, 0.44), (0.17, 0.09), (-0.09, -0.17), (-0.44, -0.52)):
        tread += [(R, a), (R - 0.0075, a - 0.012), (R - 0.0075, b + 0.012), (R, b)]
    tread += [(R, -0.60), (R - 0.0008, -0.70)]
    tyre = ring([(r, x * w) for r, x in [*side, *tread, *((r, -x) for r, x in side[::-1])]], 112, "x")
    out = [(*tyre, 0)]
    # the short bars moulded across the sidewall's upper part, and the shoulder's blocks
    for k in range(60):
        a = 2 * math.pi * k / 60
        u, v = np.array([0, math.sin(a), math.cos(a)]), np.array([0, math.cos(a), -math.sin(a)])
        rows = [[r * u + h * s * v + (x * w + dx, 0, 0) for s, dx in ((-1, -0.004), (1, -0.004), (0.8, 0.0014), (-0.8, 0.0014))] for r, x, h in ((0.2700, 1.006, 0.0016), (0.2800, 0.976, 0.0022), (0.2920, 0.905, 0.0028), (0.2990, 0.830, 0.0030))]
        out.append((*B._loft(rows), 0))
    barrel = ring([(0.190, -0.85 * w), (0.2055, -0.88 * w), (0.2055, 0.89 * w), (0.2130, 0.95 * w), (0.2126, 0.985 * w), (0.2070, 1.000 * w), (0.2010, 0.965 * w), (0.1960, 0.900 * w), (0.1930, 0.780 * w), (0.1900, 0.700 * w)], 80, "x")
    hub = lathe([(0.0, 0.30 * w), (0.072, 0.30 * w), (0.074, 0.600 * w), (0.066, 0.680 * w), (0.040, 0.700 * w), (0.034, 0.690 * w), (0.0335, 0.660 * w), (0.0, 0.660 * w)], 48, "x")
    cap = lathe([(0.0, 0.60 * w), (0.0325, 0.60 * w), (0.0325, 0.690 * w), (0.0290, 0.735 * w), (0.0180, 0.755 * w), (0.0, 0.760 * w)], 36, "x")
    out += [(*barrel, 1), (*hub, 1), (*cap, 2)]
    for k in range(5):
        for s in (-1, 1):
            a0, a1 = 2 * math.pi * k / 5 + s * 0.17, 2 * math.pi * k / 5 + s * 0.245
            rows = []
            for t in np.linspace(0, 1, 9):
                r, a = 0.050 + 0.149 * t, a0 + (a1 - a0) * t**0.8
                h, d = 0.0135 - 0.0050 * t + 0.0040 * max(0.0, t - 0.75) / 0.25, 0.615 * w + 0.260 * w * t - 0.0035 * math.sin(math.pi * t)
                c, u = np.array([0.0, r * math.sin(a), r * math.cos(a)]), np.array([0.0, math.cos(a), -math.sin(a)])
                rows.append([c + u * h + (d - 0.034, 0, 0), c + u * h + (d - 0.007, 0, 0), c + u * 0.72 * h + (d - 0.0010, 0, 0), c + u * 0.35 * h + (d, 0, 0), c - u * 0.35 * h + (d, 0, 0), c - u * 0.72 * h + (d - 0.0010, 0, 0), c - u * h + (d - 0.007, 0, 0), c - u * h + (d - 0.034, 0, 0)])
            out.append((*B._loft(rows), 1))
        # a nut between every two pairs, sunk in the hub
        a = 2 * math.pi * (k + 0.5) / 5
        at = (0.0, 0.0530 * math.sin(a), 0.0530 * math.cos(a))
        out += [(*moved(ring([(0.0104, 0.560 * w), (0.0150, 0.560 * w), (0.0150, 0.684 * w), (0.0126, 0.696 * w), (0.0104, 0.660 * w)], 24, "x"), at), 2), (*moved(lathe([(0.0, 0.560 * w), (0.0100, 0.560 * w), (0.0100, 0.700 * w), (0.0084, 0.728 * w), (0.0, 0.740 * w)], 6, "x"), at), 3)]
    out.append((*moved(join(lathe([(0.0, 0.0), (0.0042, 0.0), (0.0036, 0.020), (0.0, 0.021)], 12, "x"), lathe([(0.0, 0.018), (0.0046, 0.018), (0.0046, 0.029), (0.0, 0.030)], 12, "x")), (0.780 * w, 0.187 * math.sin(0.63), 0.187 * math.cos(0.63))), 2))
    disc = ring([(0.066, 0.02 * w), (0.080, 0.02 * w), (0.082, 0.10 * w), (0.141, 0.10 * w), (0.142, 0.02 * w), (0.142, -0.16 * w), (0.066, -0.16 * w)], 72, "x")
    hat = lathe([(0.0, 0.24 * w), (0.064, 0.24 * w), (0.068, 0.20 * w), (0.068, -0.10 * w), (0.0, -0.10 * w)], 40, "x")
    out += [(*disc, 4), (*hat, 4)]
    rows = []
    for a in np.linspace(math.radians(48), math.radians(104), 9):
        e = 1.0 - 0.18 * abs(2 * (a - math.radians(48)) / math.radians(56) - 1) ** 6
        u = np.array([0, math.sin(a), math.cos(a)])
        rows.append([r * u + (x * w, 0, 0) for r, x in ((0.100, -0.30), (0.100, 0.30 * e), (0.108, 0.42 * e), (0.138, 0.44 * e), (0.158 * e + 0.158 * (1 - e) * 0.9, 0.30 * e), (0.160, -0.30))])
    out.append((*B._loft(rows), 5))
    out.append((*lathe([(0.0, -0.85 * w), (0.189, -0.85 * w), (0.189, -0.36 * w), (0.0, -0.36 * w)], 48, "x"), 2))
    return B.with_slots(out)


def wheels():
    """All four, on the ground."""
    one = wheel()
    out = []
    for y in AXLES:
        for s in (1, -1):
            m = one if s > 0 else B.mirrored(one)
            out.append((np.asarray(m[0]) + (s * TRACK, y, WHEEL_R), m[1], m[2]))
    return B.with_slots(out)
