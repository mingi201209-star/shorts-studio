"""EP.84 (carried over from EP.83, its wipers made to move: rain_sensor_car). The compact's bodywork: one lofted skin with its openings and shut lines really cut into it (rain_sensor_cut), and what is fitted
in them: panes in rubber, lamps with a projector, a reflector and a clear cover, a grille with depth, fog lamps, handles, mirrors, wipers.

Plain numpy, in metres, in the car's own frame: x across, y along with the nose at -y, z up from the ground, the origin between the axles.
Nobody's car in particular: no badge, no letters, an empty plate. The skin's normals are taken once, off the whole net before any cut, so that a
reflection runs over a door's edge as it runs over the metal beside it."""

from __future__ import annotations

import functools
import math

import numpy as np

from benchmarks.muffler_drain.muffler_geom import box, grid, join, lathe, moved, ring, rot, sweep
from benchmarks.turbocharger.turbo_geom import merge, plain

from . import rain_sensor_cut as cut

NOSE, TAIL = -1.98, 2.02
AXLES = (-1.20, 1.30)
WHEEL_R, TRACK = 0.305, 0.742
ARCH = 0.352
HALF = 0.865
SILL = 0.205


def _spline(knots, soft=0.0):
    """A smooth curve through (x, y) knots without overshoot (monotone cubic), its bends evened out over `soft` metres."""
    x, y = (np.array(v, float) for v in zip(*knots))
    h, d = np.diff(x), np.diff(y) / np.diff(x)
    m = np.empty(len(x))
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(x) - 1):
        m[i] = 0.0 if d[i - 1] * d[i] <= 0 else 3 * (h[i - 1] + h[i]) / ((2 * h[i] + h[i - 1]) / d[i - 1] + (h[i] + 2 * h[i - 1]) / d[i])

    def f(q):
        q = np.clip(np.asarray(q, float), x[0], x[-1])
        k = np.clip(np.searchsorted(x, q) - 1, 0, len(x) - 2)
        t = (q - x[k]) / h[k]
        return (2 * t**3 - 3 * t**2 + 1) * y[k] + (t**3 - 2 * t**2 + t) * h[k] * m[k] + (-2 * t**3 + 3 * t**2) * y[k + 1] + (t**3 - t**2) * h[k] * m[k + 1]

    if not soft:
        return f
    step = 0.002
    q = np.arange(x[0], x[-1] + step, step)
    v, n = f(q), int(3 * soft / step)
    w = np.exp(-0.5 * (np.arange(-n, n + 1) * step / soft) ** 2)
    ends = [v[0] + (v[1] - v[0]) * np.arange(-n, 0), v[-1] + (v[-1] - v[-2]) * np.arange(1, n + 1)]
    v = np.convolve(np.concatenate([ends[0], v, ends[1]]), w / w.sum(), "valid")
    return lambda s: np.interp(np.asarray(s, float), q, v)


# ---------------------------------------------------------------- its lines

top_z = _spline([(-1.98, 0.735), (-1.90, 0.786), (-1.70, 0.852), (-1.30, 0.922), (-0.98, 0.960), (-0.82, 0.976), (-0.73, 1.000), (-0.50, 1.142), (-0.25, 1.297), (-0.08, 1.385), (0.06, 1.427), (0.25, 1.451), (0.60, 1.465), (1.05, 1.441), (1.42, 1.385), (1.60, 1.295), (1.86, 1.060), (1.94, 0.985), (2.02, 0.940)], 0.030)
belt_z = _spline([(-1.98, 0.700), (-1.75, 0.796), (-1.30, 0.868), (-0.90, 0.910), (-0.30, 0.933), (0.60, 0.958), (1.40, 0.992), (1.80, 0.978), (2.02, 0.915)], 0.050)
half_w = _spline([(-1.98, 0.560), (-1.955, 0.660), (-1.90, 0.738), (-1.80, 0.792), (-1.60, 0.828), (-1.20, 0.853), (-0.60, 0.862), (0.60, HALF), (1.30, 0.863), (1.75, 0.828), (1.92, 0.765), (1.99, 0.690), (2.02, 0.600)], 0.018)
roof_in = _spline([(-1.98, 0.02), (-0.85, 0.040), (-0.42, 0.115), (0.02, 0.205), (0.60, 0.222), (1.40, 0.215), (1.86, 0.10), (2.02, 0.03)], 0.040)  # how far the roof's edge stands in from the belt
LOW, CREASE = 0.17, 0.80  # shares of the side's height at which its two pressed lines run
_low, _mid, _high = (_spline(k) for k in (
    [(0.0, 0.902), (0.06, 0.934), (0.12, 0.958), (LOW, 0.9745)], [(LOW, 0.9745), (0.28, 0.990), (0.42, 1.0), (0.60, 0.9965), (0.72, 0.9985), (CREASE, 1.0025)], [(CREASE, 1.0025), (0.86, 0.9905), (0.93, 0.975), (1.0, 0.955)]))
_lean = _spline([(0.20, 0.085), (0.26, 0.032), (0.34, 0.008), (0.44, 0.0), (0.50, 0.0), (0.55, 0.008), (0.60, 0.030), (0.70, 0.062), (0.80, 0.108), (1.5, 0.12)], 0.010)
_back = _spline([(0.20, 0.080), (0.32, 0.010), (0.48, 0.0), (0.58, 0.035), (0.80, 0.055), (1.00, 0.095), (1.5, 0.12)], 0.010)


def side_x(t):
    """The side's bulge from the sill (0) to the belt (1): a rocker, a full middle, and a shoulder pressed over it."""
    t = np.asarray(t, float)
    return np.where(t <= LOW, _low(t), np.where(t <= CREASE, _mid(t), _high(t)))


CLAD = 0.085  # the share of the side that is black sill
N_BOTTOM = 5
SIDE_T = np.unique(np.round(np.concatenate([np.linspace(0, LOW, 7), [CLAD, LOW - 0.003, LOW + 0.003], np.linspace(LOW, CREASE, 27), [CREASE - 0.003, CREASE + 0.003], np.linspace(CREASE, 1.0, 9)]), 6))[:-1]
GLASS_T = np.linspace(0, 1, 13)[:-1]
RIDGE = 0.60  # the bonnet's two pressed lines, as a share of its half width
ROOF_S = np.array([1.0, 0.998, 0.993, 0.985, 0.972, 0.955, 0.93, 0.90, 0.86, 0.81, 0.76, 0.71, 0.67, 0.645, 0.63, 0.615, RIDGE, 0.585, 0.57, 0.555, 0.53, 0.49, 0.43, 0.36, 0.29, 0.22, 0.15, 0.075, 0.0])
ROUND = 2.6
M = N_BOTTOM + len(SIDE_T) + len(GLASS_T) + len(ROOF_S)
smooth = lambda x: (lambda u: u * u * (3 - 2 * u))(np.clip(x, 0.0, 1.0))  # noqa: E731


def rail_z(y):
    """The height of the roof's edge: where the side's glass ends and the roof begins to turn."""
    zb, zt = float(belt_z(y)), float(top_z(y))
    h = max(zt - zb, 0.02)
    return zb + h * (0.84 if h > 0.2 else 0.55 + 0.29 * h / 0.2)


def section(y):
    """Half a cross section at y: (x, z) from the bottom's middle round to the roof's middle."""
    w, zb, zt, r = float(half_w(y)), float(belt_z(y)), float(top_z(y)), float(roof_in(y))
    out = [(w * 0.902 * t, SILL) for t in np.linspace(0, 1, N_BOTTOM, endpoint=False)]
    z = SILL + (zb - SILL) * SIDE_T
    flare = sum(0.011 * np.exp(-(((np.hypot(y - a, z - WHEEL_R) - ARCH) / 0.042) ** 2)) for a in AXLES)  # (the wings stand out a little round the wheels)
    out += list(zip(w * side_x(SIDE_T) + np.where(z > SILL + 0.02, flare, 0.0), z))
    x0, x1, rail = w * 0.955, w * 0.955 - r, rail_z(y)
    zt = max(zt, zb + 0.02)
    out += list(zip(x0 + (x1 - x0) * (GLASS_T + 0.10 * GLASS_T * (1 - GLASS_T)), zb + (rail - zb) * GLASS_T))
    press = 0.0055 * float(smooth((y + 1.95) / 0.20) * smooth((-0.76 - y) / 0.10)) * (0.5 - 0.5 * np.tanh((ROOF_S - RIDGE) / 0.017))
    out += list(zip(x1 * ROOF_S, rail + (zt - rail) * np.maximum(1 - ROOF_S**ROUND, 0.0) ** (1 / ROUND) + press))
    return np.array(out)


def _warp(x, y, z):
    """The flat sections bent into a nose and a tail: their middles run ahead of their corners, the bumper ahead of the bonnet's edge."""
    a = np.clip((-1.25 - y) / 0.73, 0.0, 1.0) ** 2
    b = np.clip((y - 1.35) / 0.67, 0.0, 1.0) ** 2
    return y + a * (0.17 * (np.abs(x) / 0.8) ** 2.2 + _lean(z)) - b * (0.10 * (np.abs(x) / 0.8) ** 2.4 + _back(z))


def _stations():
    """Where the sections stand: crowded at the ends."""
    fixed = [NOSE, -1.977, -1.972, -1.964, -1.954, -1.942, -1.928, -1.912, -1.895, -1.877, 1.90, 1.92, 1.94, 1.96, 1.98, 1.995, 2.008, TAIL]
    even = np.arange(-1.858, 1.89, 0.020)
    return np.unique(np.round(np.concatenate([fixed, [e for e in even if min(abs(e - f) for f in fixed) > 0.010]]), 4))


@functools.lru_cache(maxsize=None)
def half_skin():
    """The body's right-hand net (x >= 0) before anything is cut: (V, F, slots, N). Slot 0 paint, 1 black sill and lip, 2 underside."""
    ys = _stations()
    rows = []
    for y in ys:
        s = section(y)
        rows.append(np.column_stack([s[:, 0], _warp(s[:, 0], np.full(len(s), y), s[:, 1]), s[:, 1]]))
    P = np.array(rows)
    n = len(ys)
    V = P.reshape(-1, 3)
    low = N_BOTTOM + int(np.searchsorted(SIDE_T, CLAD - 1e-6))
    F, slots = [], []
    for i in range(n - 1):
        for j in range(M - 1):
            F.append((i * M + j, (i + 1) * M + j, (i + 1) * M + j + 1, i * M + j + 1))
            slots.append(2 if j < N_BOTTOM else 1 if j < low else 0)
    # the nose: a net of its own from the middle out to the first section, level by level, a little rounder still; the tail the same
    X = [V]
    count = len(V)
    for k, (end, way, columns) in enumerate(((P[0], -1.0, 26), (P[-1], 1.0, 12))):
        lo, hi, ids = end[N_BOTTOM, 2], end[M - 1, 2], []
        at = 0 if k == 0 else (n - 1) * M
        f = np.linspace(0, 1, columns + 1)[:-1]
        for i in range(N_BOTTOM, M - 1):
            x, z = end[i, 0] * f, np.full(len(f), end[i, 2])
            up = (end[i, 2] - lo) / (hi - lo)
            y = _warp(x, NOSE if k == 0 else TAIL, z) + way * (0.024 if k == 0 else 0.018) * (1 - f**2) * max(0.0, math.sin(math.pi * up)) ** 0.7
            X.append(np.column_stack([x, y, z]))
            ids.append([*range(count, count + columns), at + i])
            count += columns
        for r, (a, b) in enumerate(zip(ids, ids[1:])):
            F += [((a[c], a[c + 1], b[c + 1], b[c]) if k == 0 else (a[c], b[c], b[c + 1], a[c + 1])) for c in range(columns)]
            slots += [1 if N_BOTTOM + r < low else 0] * columns
        top = at + M - 1
        F += [((a, b, top) if k == 0 else (b, a, top)) for a, b in zip(ids[-1], ids[-1][1:])]
        slots += [0] * columns
    V = np.concatenate(X)
    V[:, 0] = np.maximum(V[:, 0], 0.0)
    n_ = cut.smooth_normals(V, F)
    if (cut.newell(V, F) * (V[[f[0] for f in F]] - (0, 0, 0.6))).sum() < 0:  # (outward)
        F, n_ = [f[::-1] for f in F], -n_
    on = np.abs(V[:, 0]) < 1e-9  # (on the middle plane the skin runs on into its other half)
    n_[on, 0] = 0.0
    return V, F, slots, cut.unit(n_)


def mirrored(m):
    """The other side's copy of (V, F, ...); normals, when they come last, too."""
    V = np.asarray(m[0], float) * (-1, 1, 1)
    rest = list(m[2:])
    if rest and isinstance(rest[-1], np.ndarray) and rest[-1].ndim == 2:
        rest[-1] = rest[-1] * (-1, 1, 1)
    return (V, [tuple(f)[::-1] for f in m[1]], *rest)


def both(m):
    return join(m[:2], mirrored(m[:2]))


def across(V, F, N):
    """A half of the skin and its mirror picture as one sheet: the points of the middle line belong to both. A pane that is made thick from it has no wall
    down its middle (two halves, each closed on its own, show one as a thin dark line through the windscreen)."""
    V, N = np.array(V, float), np.array(N, float)
    mid = np.abs(V[:, 0]) < 1e-6
    V[mid, 0] = N[mid, 0] = 0.0
    N[mid] /= np.linalg.norm(N[mid], axis=1)[:, None]
    other = np.where(mid, np.arange(len(V)), len(V) + np.cumsum(~mid) - 1)
    return np.concatenate([V, V[~mid] * (-1, 1, 1)]), [tuple(f) for f in F] + [tuple(int(other[i]) for i in f)[::-1] for f in F], np.concatenate([N, N[~mid] * (-1, 1, 1)])


def with_slots(meshes, normals=False):
    """Meshes put into one: (V, F, slots) from [(V, F, slot or slots, N or None)], and all points' normals (0: left to the mesh)."""
    V, F, S, N, k = [], [], [], [], 0
    for v, f, s, *rest in meshes:
        v = np.asarray(v, float)
        V.append(v)
        F += [tuple([int(i) + k for i in g]) for g in f]
        S += list(s) if isinstance(s, (list, tuple, np.ndarray)) else [s] * len(f)
        N.append(rest[0] if rest and rest[0] is not None else np.zeros((len(v), 3)))
        k += len(v)
    out = (np.concatenate(V), F, S)
    return (*out, np.concatenate(N)) if normals else out


LAMP = cut.View((-0.35, 1.0, 0.0), (1.0, 0.35, 0.0), (0, 0, 1))  # the way a headlamp looks in, and its picture


@functools.lru_cache(maxsize=None)
def caster(which):
    """Lines of sight onto the whole uncut skin: "side" (+x), "top", "front", "lamp" (the +x one)."""
    V, F, _, N = half_skin()
    if which not in ("side", "lamp"):
        W, G, H = mirrored((V, F, N))
        F = [*F, *(tuple(i + len(V) for i in f) for f in G)]
        V, N = np.concatenate([V, W]), np.concatenate([N, H])
    return cut.Caster(V, F, N, {"side": cut.SIDE, "top": cut.TOP, "front": cut.FRONT, "lamp": LAMP}[which])


@functools.lru_cache(maxsize=None)
def _net() -> cut.Skin:
    return cut.Skin(*half_skin())


def fresh() -> cut.Skin:
    """Half the car's skin, uncut."""
    return _net().copy()


# ---------------------------------------------------------------- the outlines, each in the picture it is cut in


def _dlo():
    """The side's whole glazed field, its black pillars in it: (y, z)."""
    low = [(y, float(belt_z(y)) + 0.007) for y in np.linspace(1.425, -0.700, 28)]
    up = [(y, rail_z(y) - 0.022) for y in np.linspace(-0.655, 1.335, 34)]
    return cut.rounded([*low, *up, (1.385, rail_z(1.38) - 0.045)], 0.012, n=4)


def _pane(y0, y1, slant0=0.0, slant1=0.0, r=0.030):
    """One pane of the side: between y0 and y1 (at the belt; the ends lean by slant), a hand's width inside the field."""
    n = 14
    low = [(y, float(belt_z(y)) + 0.021) for y in np.linspace(y1, y0, n)]
    up = [(y, rail_z(y) - 0.038) for y in np.linspace(y0 + slant0, y1 + slant1, n)]
    k = [r if i in (0, n - 1, n, 2 * n - 1) else 0.0 for i in range(2 * n)]
    return cut.rounded([*low, *up], k, n=6)


PANES = {"front door": lambda: _pane(-0.545, 0.232, 0.045), "rear door": lambda: _pane(0.338, 1.082), "quarter": lambda: _pane(1.152, 1.392, 0.0, -0.060, 0.022)}
SCREEN = [(0.0, -0.748), (0.30, -0.741), (0.55, -0.720), (0.700, -0.690), (0.672, -0.42), (0.608, -0.118), (0.40, -0.090), (0.0, -0.080)]  # half the windscreen from above: (x, y)
REAR = [(0.0, 1.835), (0.45, 1.822), (0.585, 1.795), (0.560, 1.600), (0.525, 1.478), (0.35, 1.462), (0.0, 1.455)]
COWL = [(0.0, -0.842), (0.35, -0.834), (0.60, -0.812), (0.742, -0.770), (0.722, -0.684), (0.704, -0.684), (0.55, -0.7145), (0.30, -0.7355), (0.0, -0.7425)]


def _whole(half, radii, dense=0.03):
    """A closed outline from its half (x >= 0) and the corner radius at each of its points."""
    P = [tuple(p) for p in half] + [(-x, y) for x, y in half[-2:0:-1]]
    return cut.rounded(P, [*radii, *radii[-2:0:-1]], n=7)


@functools.lru_cache(maxsize=None)
def outline(name):
    if name in PANES:
        return PANES[name]()
    return {
        "field": _dlo, "screen": lambda: _whole(SCREEN, [0, 0.6, 0.5, 0.045, 0.9, 0.055, 0.6, 0]), "rear": lambda: _whole(REAR, [0, 0.4, 0.05, 0.4, 0.05, 0.4, 0]), "cowl": lambda: _whole(COWL, [0, 0.5, 0.5, 0.010, 0.006, 0.006, 0.5, 0.5, 0]),
        "lamp": lambda: cut.rounded([(-0.262, 0.622), (-0.12, 0.602), (0.05, 0.600), (0.175, 0.622), (0.236, 0.690), (0.214, 0.742), (0.10, 0.731), (-0.06, 0.706), (-0.248, 0.668)], [0.012, 0.2, 0.2, 0.06, 0.03, 0.014, 0.3, 0.3, 0.012], n=7),
        "grille": lambda: _whole([(0.0, 0.602), (0.30, 0.609), (0.362, 0.622), (0.374, 0.655), (0.352, 0.668), (0.0, 0.660)], [0, 0.4, 0.02, 0.012, 0.012, 0]),
        "intake": lambda: _whole([(0.0, 0.292), (0.44, 0.297), (0.495, 0.312), (0.588, 0.412), (0.560, 0.436), (0.0, 0.440)], [0, 0.3, 0.04, 0.018, 0.018, 0]),
        "fog": lambda: cut.rounded([(-0.035, 0.330), (0.090, 0.345), (0.118, 0.432), (0.020, 0.446), (-0.052, 0.420)], [0.020, 0.024, 0.016, 0.020, 0.022], n=6),
        "tail": lambda: cut.rounded([(1.790, 0.795), (1.925, 0.800), (1.935, 0.905), (1.850, 0.972), (1.795, 0.950)], 0.018, n=6),
        "flap": lambda: cut.rounded([(1.490, 0.742), (1.628, 0.742), (1.628, 0.872), (1.490, 0.872)], 0.030, n=8),
    }[name]()


SHUT = 0.0040, 0.0060, 0.0010  # metres: a shut line's width, its depth, the rounding of its two edges
GRIME = 0.0055  # how far beside an upright shut line the dirt lies that rain washes out of it (the bonnet's and the roof's: a third)
DOORS = cut.rounded([(-0.686, 0.938), (-0.694, 0.865), (-0.664, 0.720), (-0.656, 0.520), (-0.662, 0.288), (0.892, 0.288), (0.914, 0.360), (0.954, 0.500), (1.044, 0.626), (1.112, 0.722), (1.140, 0.820), (1.133, 0.992)], [0, 0.4, 0.5, 0.6, 0.050, 0.060, 0.3, 0.3, 0.3, 0.25, 0.3, 0], closed=False, n=8)
BETWEEN = [(0.276, 0.2985), (0.279, 0.55), (0.284, 0.958)]
WING = cut.rounded([(-1.690, 0.632), (-1.618, 0.565), (-1.560, 0.530), (-1.484, 0.508)], [0, 0.2, 0.2, 0], closed=False)
BONNET = [(0.744, -0.776), (0.750, -1.00), (0.747, -1.25), (0.735, -1.45), (0.704, -1.62), (0.640, -1.745), (0.530, -1.832), (0.360, -1.889), (0.170, -1.917), (0.0, -1.925)]


def _bonnet():
    P = [*BONNET, (-0.170, -1.917)]
    Q = cut.curve(P, 14)
    k = 14 * (len(BONNET) - 1)
    return np.vstack([Q[:k], [BONNET[-1]]])


DITCH = [(0.628, -0.090), (0.603, 0.20), (0.594, 0.60), (0.598, 1.05), (0.606, 1.385)]  # the strip along the roof's edge, from above


# ---------------------------------------------------------------- the painted skin


def _put(skin, which, path, closed=False, step=0.012, width=SHUT[0], depth=SHUT[1], r=SHUT[2]):
    """One groove cut into the skin; its own mesh."""
    strips, m = cut.groove(caster(which), path, width, depth, r, closed, step, GRIME / (3 if which == "top" else 1))
    skin.take(caster(which).view, strips)
    return m


@functools.lru_cache(maxsize=None)
def _painted():
    """The metal of the car: ((V, F, slots), normals). Slot 0 paint, 1 black sill, 2 the wells' dark, 3 the shut lines' dark."""
    s = fresh()
    x = np.abs
    # wheels first, then what is let into the metal
    for a in AXLES:
        s.edge(cut.SIDE, [(a + ARCH * math.cos(q), WHEEL_R + ARCH * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 120, endpoint=False)])
    s.drop(lambda C, n: ((np.hypot(C[:, 1] - AXLES[0], C[:, 2] - WHEEL_R) < ARCH) | (np.hypot(C[:, 1] - AXLES[1], C[:, 2] - WHEEL_R) < ARCH)) & (x(C[:, 0]) > 0.45) & (n[:, 2] < -0.5))
    s.drop(lambda C, n: (n[:, 2] < -0.5) & (C[:, 1] < -0.72) & (C[:, 2] < SILL + 0.004))  # (no floor under the engine)
    for view, name in ((cut.SIDE, "field"), (cut.SIDE, "tail"), (cut.TOP, "screen"), (cut.TOP, "rear"), (cut.TOP, "cowl"), (LAMP, "lamp"), (LAMP, "fog"), (cut.FRONT, "grille"), (cut.FRONT, "intake")):
        s.edge(view, outline(name))
    cups = []
    for y, z in HANDLES:
        s.edge(cut.SIDE, _cup_line(y, z))
        cups.append(_cup(y, z))
    grooves = [_put(s, "side", DOORS), _put(s, "side", BETWEEN), _put(s, "side", WING), _put(s, "top", _bonnet()), _put(s, "top", cut.curve(DITCH, 10), width=0.0075, depth=0.005, r=0.0025, step=0.02)]
    V, F, slots, N = s.mesh()
    right = [(V, F, slots, N)] + [(v, f, [0 if k == 0 else 3 for k in t], n) for v, f, t, n in grooves] + cups
    left = [(*mirrored((v, f))[:2], t, n * (-1, 1, 1)) for v, f, t, n in right]
    # the filler flap is on one side only: the side the camera sees
    other = cut.Skin(*left[0][:3], left[0][3])
    view = cut.View((1, 0, 0), (0, 1, 0), (0, 0, 1))
    A = half_skin()
    B = mirrored((A[0], A[1], A[3]))
    strips, m = cut.groove(cut.Caster(B[0], B[1], B[2], view), outline("flap"), *SHUT, closed=True, step=0.010, edge=GRIME)
    other.take(view, strips)
    left[0] = other.mesh()
    left.append((m[0], m[1], [0 if k == 0 else 3 for k in m[2]], m[3]))
    out = with_slots([*right, *left], True)
    return out[:3], out[3]


def painted():
    return _painted()[0]


HANDLES = ((0.150, 0.762), (0.985, 0.772))  # (y, z) of each door's


def _cup_line(y, z):
    return [(y + 0.062 * np.sign(math.cos(q)) * abs(math.cos(q)) ** 0.7, z + 0.026 * np.sign(math.sin(q)) * abs(math.sin(q)) ** 0.7) for q in np.linspace(0, 2 * math.pi, 40, endpoint=False)]


def _cup(y, z):
    """The hollow pressed into the door behind a handle: room for a hand's four fingers."""
    c = caster("side")
    line = np.array(_cup_line(y, z))
    mid = np.array([y, z])
    rows, nor = [], []
    for k, d in ((1.0, 0.0), (0.985, 0.0008), (0.955, 0.0035), (0.90, 0.0085), (0.80, 0.0125), (0.60, 0.0145), (0.30, 0.0150)):
        P, N = c.at(mid + (line - mid) * k)
        rows.append(P - d * N)
        nor.append(N)
    P, N = c.at([mid])
    n = len(line)
    F = [(a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i) for a in range(len(rows) - 1) for i in range(n)] + [((len(rows) - 1) * n + i, (len(rows) - 1) * n + (i + 1) % n, len(rows) * n) for i in range(n)]
    V = np.concatenate([*rows, P - 0.0150 * N])
    M_ = cut.smooth_normals(V, F)
    if (M_[-1] @ N[0]) < 0:
        F, M_ = [f[::-1] for f in F], -M_
    M_[:n] = nor[0]
    return V, F, [0] * len(F), M_


# ---------------------------------------------------------------- glass and rubber


def piece(view, loops_in, loops_out=(), off=0.0):
    """The part of the uncut skin inside every loop of loops_in and outside those of loops_out, `off` over the skin: (V, F, slots, N)."""
    s = fresh()
    for loop in loops_in:
        s.edge(view, loop, keep="inside")
    for loop in loops_out:
        s.edge(view, loop)
    V, F, slots, N = s.mesh()
    return V + off * N, F, slots, N


SUNK, PANE = 0.0035, 0.0045  # metres: how far a pane lies under the skin, and how thick it is


@functools.lru_cache(maxsize=None)
def _glass():
    """Every pane, as a slab of its own that follows the body: (V, F, slots, N). Slot 0 clear, 1 the lamps' and fog lamps' covers."""
    out = []
    for name in PANES:
        V, F, _, N = piece(cut.SIDE, [cut.shifted(outline(name), 0.0008)])
        out.append((*cut.slab(V, F, N, -SUNK, -SUNK - PANE), 0))
    V, F, _, N = piece(LAMP, [cut.shifted(outline("lamp"), 0.0022)])
    out.append((*cut.slab(V, F, N, -0.0004, -0.0030), 1))
    meshes = [(v, f, k, n) for v, f, n, k in out]
    meshes += [(*mirrored((v, f))[:2], k, n * (-1, 1, 1)) for v, f, k, n in meshes]
    for name in ("screen", "rear"):
        V, F, _, N = piece(cut.TOP, [cut.shifted(outline(name), 0.0008)])
        V, F, N = cut.slab(*across(V, F, N), -SUNK, -SUNK - PANE)
        meshes.append((V, F, 0, N))
    return with_slots(meshes, True)


# a rubber's outline: (across: + into the opening, over the skin); it lies on the metal outside and on the pane inside
RUBBER = [(-0.0040, -0.0006), (-0.0036, 0.0010), (-0.0018, 0.0019), (0.0012, 0.0014), (0.0060, -0.0018), (0.0073, -0.0034), (0.0073, -0.0046), (0.0004, -0.0046), (0.0004, -0.0006)]
STRIP = [(-0.0055, -0.0004), (-0.0050, 0.0022), (-0.0020, 0.0034), (0.0030, 0.0030), (0.0060, 0.0010), (0.0060, -0.0020), (0.0004, -0.0020), (0.0004, -0.0004)]
SEAL = [(-0.0002, -0.0010), (0.0010, -0.0008), (0.0026, -0.0008), (0.0026, -0.0040), (-0.0002, -0.0040)]


def rubbers():
    """The mouldings: 11 mm of rubber round every pane, a strip round the side's field, a seal round each lamp's cover."""
    side = [cut.bead(caster("side"), outline(n), RUBBER) for n in PANES] + [cut.bead(caster("side"), outline("field"), STRIP), cut.bead(caster("lamp"), outline("lamp"), SEAL, step=0.008)]
    return join(*[both(m) for m in side], *[cut.bead(caster("top"), outline(n), RUBBER) for n in ("screen", "rear")])


def pillars():
    """The black field between the side's panes, just under the skin (the panes' own openings in it)."""
    V, F, _, N = piece(cut.SIDE, [cut.shifted(outline("field"), 0.0004)], [outline(n) for n in PANES], -0.0010)
    return both((V, F))


def frit():
    """The black print round the inside of the windscreen and the rear window."""
    out = []
    for name, wide in (("screen", 0.034), ("rear", 0.030)):
        a = cut.even(outline(name), 0.02, True)
        b = cut.shifted(a, wide)
        c = caster("top")
        (P, N), (Q, M_) = c.at(a), c.at(b)
        d = SUNK + PANE + 0.0003
        n = len(a)
        V = np.concatenate([P - d * N, Q - d * M_, P - (d + 0.0006) * N, Q - (d + 0.0006) * M_])
        F = [f for i in range(n) for j in [(i + 1) % n] for f in ((i, j, n + j, n + i), (2 * n + i, 3 * n + i, 3 * n + j, 2 * n + j), (n + i, n + j, 3 * n + j, 3 * n + i))]
        out.append((V, F))
    return join(*out)


def cowl():
    """The black panel under the wipers, let in between bonnet and windscreen, with its slots; and the walls down to it."""
    V, F, _, N = piece(cut.TOP, [cut.shifted(outline("cowl"), 0.0003)], (), -0.012)
    out = [both((V, F))]
    c = caster("top")
    P, M_ = c.at(cut.even(outline("cowl"), 0.012, True))
    n = len(P)
    out.append((np.concatenate([P, P - 0.0125 * M_]), [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]))
    for x in np.linspace(-0.60, 0.60, 41):
        y = -0.79 + 0.030 * (abs(x) / 0.6) ** 2
        (p,), (m,) = c.at([(x, y)])
        out.append(moved(box((-0.0045, -0.020, -0.0135), (0.0045, 0.020, -0.0095)), p, _stand(m)))
    return join(*out)


def _stand(n, up=(0, 1, 0)):
    """A rotation that carries z to n and y as near as it goes to `up`."""
    n = cut.unit(n)
    u = cut.unit(np.cross(up, n))
    return np.column_stack([u, np.cross(n, u), n])


# ---------------------------------------------------------------- the front: lamps, grille, plate


def lamp_at(u, z, deep):
    """A place in a headlamp: (u, z) of its picture, `deep` metres behind the skin there; and the rotation that carries z out toward the lens."""
    (p,), _ = caster("lamp").at([(u, z)])
    w = -LAMP.way
    return p + deep * LAMP.way, np.column_stack([LAMP.u, np.cross(w, LAMP.u), w])


def lamps():
    """The headlamps behind their covers. Slot 0 the bucket, 1 the lens, 2 the light strip, 3 chrome, 4 the reflector, 5 amber, 6 dark satin."""
    c = caster("lamp")
    line = cut.even(cut.shifted(outline("lamp"), 0.0005), 0.010, True)
    P, N = c.at(line)
    V, F, rim = cut.well(P - 0.0035 * N, N, LAMP.way, 0.075, 0.16, 3)
    out = [(V, F, 0), (rim, [tuple(range(len(rim)))], 0)]
    # the projector: a glass ball in a chrome ring, its shroud behind
    at, R = lamp_at(-0.142, 0.651, 0.034)
    r = 0.0285
    dome = lathe([(0.0, -0.012), (r, -0.012), (r, 0.0), (0.93 * r, 0.0085), (0.76 * r, 0.0150), (0.5 * r, 0.0195), (0.25 * r, 0.0215), (0.0, 0.0220)], 40)
    ring1 = ring([(r + 0.0004, -0.014), (r + 0.0052, -0.014), (r + 0.0088, 0.004), (r + 0.0080, 0.0068), (r + 0.0058, 0.0072), (r + 0.0004, 0.002)], 44)
    cone = ring([(r + 0.0050, -0.030), (r + 0.0056, -0.030), (r + 0.0150, 0.0010), (r + 0.0144, 0.0016), (r + 0.0086, -0.012), (r + 0.0050, -0.020)], 44)
    out += [(*moved(dome, at, R), 1), (*moved(ring1, at, R), 3), (*moved(cone, at, R), 6)]
    # the main beam: a fluted bowl with its bulb
    at, R = lamp_at(-0.040, 0.655, 0.022)
    n, rows = 48, []
    for t in np.linspace(0.0, 1.0, 9):
        rad = 0.0075 + 0.0300 * t
        rows.append([((rad + 0.0007 * t * math.cos(12 * q)) * math.cos(q), (rad + 0.0007 * t * math.cos(12 * q)) * math.sin(q), -0.040 + 0.040 * t**2) for q in np.linspace(0, 2 * math.pi, n, endpoint=False)])
    bowl = grid(np.array(rows), close_v=True)
    lip = ring([(0.0368, -0.004), (0.0420, -0.004), (0.0420, 0.0012), (0.0400, 0.0024), (0.0376, 0.0012)], 44)
    bulb = lathe([(0.0, -0.043), (0.0070, -0.043), (0.0070, -0.034), (0.0044, -0.032), (0.0044, -0.012), (0.0030, -0.008), (0.0, -0.0065)], 20)
    out += [(*moved((bowl[0], bowl[1] + [tuple(range(n))[::-1]]), at, R), 4), (*moved(lip, at, R), 3), (*moved(bulb, at, R), 4)]
    # the turn signal: a smaller bowl, its glass amber
    at, R = lamp_at(0.095, 0.672, 0.026)
    small = lathe([(0.0, -0.022), (0.012, -0.018), (0.022, -0.006), (0.0270, 0.0), (0.0, 0.0015)], 32)
    rim2 = ring([(0.0272, -0.006), (0.0318, -0.006), (0.0318, 0.0010), (0.0272, 0.0030)], 36)
    out += [(*moved(small, at, R), 5), (*moved(rim2, at, R), 3)]
    # the light strip along the upper edge, and a satin shelf that carries it
    path = [(-0.232, 0.6575), (-0.14, 0.6715), (-0.04, 0.6905), (0.07, 0.7105), (0.150, 0.7205), (0.198, 0.7230)]
    Q, M_ = c.at(cut.even(cut.curve(path, 8), 0.012))
    n = len(Q)
    bar = lambda lo, hi, d0, d1: _bar(Q, M_, lo, hi, d0, d1)  # noqa: E731
    out += [(*bar(-0.0035, 0.0035, 0.011, 0.018), 2), (*bar(-0.0085, -0.0040, 0.0095, 0.052), 6), (*bar(0.0040, 0.0075, 0.0095, 0.052), 6)]
    m = with_slots(out)
    a, b = m, mirrored(m)
    return with_slots([a, b])


def _bar(Q, N, lo, hi, d0, d1):
    """A bar along points of the skin: from lo to hi across (up), from d0 to d1 under it."""
    up = np.array([0, 0, 1.0])
    rows = np.array([[q + a * up + d * LAMP.way for a, d in ((lo, d0), (hi, d0), (hi, d1), (lo, d1))] for q in Q])
    V, F = grid(rows, close_v=True)
    n = len(Q)
    return V, F + [(3, 2, 1, 0), tuple(4 * (n - 1) + k for k in range(4))]


def _walls(which, name, depth, inset=0.0004):
    """The walls of an opening in the skin, straight in."""
    c = caster(which)
    P, N = c.at(cut.even(cut.shifted(outline(name), inset), 0.014, True))
    return cut.well(P - 0.0004 * N, N, c.view.way, depth, 0.0, 2)[:2]


def _cells(name, pitch, wall, recess, depth, tall=0.72):
    """A net of six-sided cells behind an opening of the nose, `recess` under its skin and `depth` deep: slot 0 its rims, 1 its walls."""
    c, loop = caster("front"), outline(name)
    lo, hi = loop.min(0), loop.max(0)
    hexa = np.array([(math.sin(q), math.cos(q)) for q in np.radians(np.arange(6) * 60.0)])
    R, V, F, S = pitch / math.sqrt(3), [], [], []
    row = 1.5 * R * tall
    wide = cut.shifted(loop, -0.018)
    for j in range(int((hi[1] - lo[1]) / row) + 3):
        for i in range(-int(hi[0] / pitch) - 2, int(hi[0] / pitch) + 3):
            mid = np.array([(i + 0.5 * (j % 2)) * pitch, lo[1] - 0.5 * row + j * row])
            if not cut.inside([mid], wide)[0]:
                continue
            o, n = mid + hexa * R * (1, tall), mid + hexa * (R - wall) * (1, tall)
            P, _ = c.at(np.vstack([o, n]), strict=False)
            if np.isnan(P).any():
                continue
            k = len(V)
            front = P + (0, recess, 0)
            V += [*front, *(front[6:] + (0, depth, 0))]
            for a in range(6):
                b = (a + 1) % 6
                F += [(k + a, k + b, k + 6 + b, k + 6 + a), (k + 6 + a, k + 6 + b, k + 12 + b, k + 12 + a)]
                S += [0, 1]
    return np.array(V), F, S


def _floor_line(loop, xs):
    """The lowest edge of an outline over the places xs."""
    a, b = np.asarray(loop, float), np.roll(np.asarray(loop, float), -1, 0)
    out = []
    for x in xs:
        m = ((a[:, 0] - x) * (b[:, 0] - x) <= 0) & (np.abs(b[:, 0] - a[:, 0]) > 1e-9)
        out.append((x, float((a[m, 1] + (x - a[m, 0]) / (b[m, 0] - a[m, 0]) * (b[m, 1] - a[m, 1])).min())))
    return out


def _at_nose(x, z):
    return caster("front").at([(x, z)])[0][0]


PLATE = (0.260, 0.0555, 0.518)  # half its width, half its height, its middle's height


def grilles():
    """What stands in the nose. Slot 0 black plastic, 1 mesh, 2 chrome, 3 the plate, 4 the radiator, 5 reflector, 6 zinc bolts, 7 rubber."""
    out = [(*_walls("front", "grille", 0.055), 0), (*_walls("front", "intake", 0.075), 0)]
    fog = _walls("lamp", "fog", 0.045)
    # the lower intake: a mesh 34 mm deep; the upper one: finer, behind a chrome strip
    for name, pitch, wall, recess, depth, tall in (("intake", 0.036, 0.0032, 0.016, 0.034, 0.72), ("grille", 0.024, 0.0026, 0.012, 0.032, 0.78)):
        V, F, S = _cells(name, pitch, wall, recess, depth, tall)
        out.append((V, F, [1] * len(F)))
    line = lambda pts, prof, step=0.012: cut.bead(caster("front"), pts, prof, closed=False, step=step)  # noqa: E731
    half = [(0.0, 0.0), (0.18, 0.0008), (0.30, 0.0040), (0.352, 0.0100)]
    row = lambda z, k=1.0: [(-x * k, z + d) for x, d in half[::-1]] + [(x * k, z + d) for x, d in half[1:]]  # noqa: E731
    fat = [(-0.0050, -0.012), (-0.0050, 0.0010), (-0.0030, 0.0034), (0.0030, 0.0034), (0.0050, 0.0010), (0.0050, -0.012)]
    out.append((*line(row(0.6330), fat), 2))
    slat = [(-0.0030, -0.030), (-0.0030, -0.0045), (-0.0012, -0.0025), (0.0012, -0.0025), (0.0030, -0.0045), (0.0030, -0.030)]
    for z, k in ((0.338, 1.38), (0.388, 1.52)):
        out.append((*line(row(z, k), slat), 0))
    thin = [(-0.0022, -0.004), (-0.0022, 0.0008), (0.0, 0.0020), (0.0022, 0.0008), (0.0022, -0.004)]
    out.append((*line(_floor_line(cut.shifted(outline("intake"), -0.0030), np.linspace(-0.47, 0.47, 60)), thin), 2))  # (a bright strip along the lower lip)
    # the radiator behind the lower mesh: tubes and fins
    y = _at_nose(0.0, 0.36)[1] + 0.150
    out.append((*box((-0.40, y, 0.262), (0.40, y + 0.030, 0.560)), 4))
    out += [(*box((-0.40, y - 0.0025, z), (0.40, y + 0.001, z + 0.0035)), 6) for z in np.arange(0.272, 0.552, 0.012)]
    # the plate: a black carrier on the bumper, the empty plate in it, two bolts
    w, h, zc = PLATE
    y0 = _at_nose(0.0, zc)[1]
    back = _at_nose(w, zc)[1] + 0.006
    rows = [cut.rounded([(-a, -b), (a, -b), (a, b), (-a, b)], 0.010, n=5) for a, b in ((w + 0.009, h + 0.009), (w + 0.009, h + 0.009), (w + 0.0065, h + 0.0065), (w + 0.001, h + 0.001), (w + 0.001, h + 0.001))]
    out.append((*_layers([[(u, yy, zc + v) for u, v in r] for r, yy in zip(rows, (back, y0 - 0.0100, y0 - 0.0135, y0 - 0.0135, y0 - 0.0085))]), 0))
    rows = [cut.rounded([(-a, -b), (a, -b), (a, b), (-a, b)], 0.007, n=5) for a, b in ((w, h), (w, h), (w - 0.0018, h - 0.0018), (w - 0.0050, h - 0.0050), (w - 0.0066, h - 0.0066))]
    out.append((*_layers([[(u, yy, zc + v) for u, v in r] for r, yy in zip(rows, (y0 - 0.0080, y0 - 0.0108, y0 - 0.0120, y0 - 0.0120, y0 - 0.0108))], True), 3))
    bolt = lathe([(0.0, 0.0), (0.0105, 0.0), (0.0105, 0.0008), (0.0070, 0.0010), (0.0070, 0.0034), (0.0056, 0.0044), (0.0, 0.0046)], 24)
    out += [(*moved(bolt, (x, y0 - 0.0107, zc), rot("x", math.pi / 2)), 6) for x in (-0.182, 0.182)]
    # the fog lamps
    pair = [(*fog, 0)]
    (p,), _ = caster("lamp").at([(0.034, 0.388)])
    w_ = -LAMP.way
    R = np.column_stack([LAMP.u, np.cross(w_, LAMP.u), w_])
    at = p + 0.018 * LAMP.way
    pair += [(*moved(lathe([(0.0, -0.030), (0.010, -0.028), (0.024, -0.016), (0.0345, 0.0), (0.0345, 0.0004), (0.0, 0.0004 - 0.012)], 40), at, R), 5), (*moved(ring([(0.0350, -0.014), (0.0420, -0.014), (0.0420, 0.0035), (0.0395, 0.0050), (0.0350, 0.0036)], 44), at, R), 2)]
    line_ = cut.even(outline("fog"), 0.012, True)
    P, N = caster("lamp").at(cut.shifted(line_, 0.0004))
    n = len(P)
    disc = np.array([at + 0.0415 * (math.cos(q) * R[:, 0] + math.sin(q) * R[:, 1]) - 0.010 * R[:, 2] for q in _turned(P, at, R)])
    pair.append((np.concatenate([P + 0.040 * LAMP.way, disc]), [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], 0))
    m = with_slots(pair)
    out += [m, mirrored(m)]
    return with_slots(out)


def _turned(P, at, R):
    """The angles at which points stand round a lamp's middle."""
    d = P - at
    return np.arctan2(d @ R[:, 1], d @ R[:, 0])


def _layers(rows, closed_front=False):
    """Outlines (as many points each) one behind the other, the last one closed; `closed_front` too."""
    P = np.array(rows, float)
    V, F = grid(P, close_v=True)
    n = P.shape[1]
    return V, F + [tuple((len(P) - 1) * n + i for i in range(n))] + ([tuple(range(n))[::-1]] if closed_front else [])


def fog_glass():
    """The fog lamps' own lenses (glass, slot 1 of the panes)."""
    (p,), _ = caster("lamp").at([(0.034, 0.388)])
    w_ = -LAMP.way
    R = np.column_stack([LAMP.u, np.cross(w_, LAMP.u), w_])
    lens = lathe([(0.0, 0.0012), (0.0342, 0.0012), (0.0342, 0.0024), (0.026, 0.0052), (0.014, 0.0072), (0.0, 0.0080)], 40)
    return both(moved(lens, p + 0.018 * LAMP.way, R))


def tail_lamps():
    """The rear lamps' sides, red, flush with the body."""
    V, F, _, N = piece(cut.SIDE, [cut.shifted(outline("tail"), 0.0020)])
    return both(cut.slab(V, F, N, -0.0004, -0.0060)[:2])


# ---------------------------------------------------------------- what is screwed on


def _loft(rows, caps=True):
    P = np.array(rows, float)
    V, F = grid(P, close_v=True)
    n = P.shape[1]
    return V, F + ([tuple(range(n))[::-1], tuple((len(P) - 1) * n + i for i in range(n))] if caps else [])


def handles():
    """The door handles: a bar over its hollow with a cap at the end; in the front doors' caps a lock. Slot 0 paint, 1 black, 2 chrome."""
    c, out = caster("side"), []
    for i, (y, z) in enumerate(HANDLES):
        rows = []
        for t in np.linspace(-1, 1, 17):
            (p,), (n,) = c.at([(y - 0.004 + 0.092 * t, z + 0.0035 * (1 - t * t))])
            e = max(0.12, (1 - abs(t) ** 7) ** (1 / 2.4))
            h, d = 0.0125 * e, 0.0075 * (0.45 + 0.55 * e)
            lift = 0.0215 - 0.0125 * smooth((abs(t) - 0.62) / 0.36) - 0.004 * smooth((abs(t) - 0.93) / 0.07)
            up = cut.unit(np.array([0, 0, 1.0]) - n * n[2])
            rows.append([p + (lift + d * np.sign(math.sin(q)) * abs(math.sin(q)) ** 0.8) * n + h * np.sign(math.cos(q)) * abs(math.cos(q)) ** 0.8 * up for q in np.linspace(0, 2 * math.pi, 18, endpoint=False)])
        out.append((*_loft(rows), 0))
        for t in (-0.90, 0.90):  # (its two feet)
            (p,), (n,) = c.at([(y - 0.004 + 0.092 * t, z)])
            out.append((*moved(lathe([(0.0, -0.002), (0.0110, -0.002), (0.0100, 0.0070), (0.0, 0.0072)], 20), p, _stand(n)), 0))
        if i == 0:
            (p,), (n,) = c.at([(y + 0.108, z)])
            R = _stand(n)
            out += [(*moved(ring([(0.0068, -0.002), (0.0102, -0.002), (0.0102, 0.0016), (0.0086, 0.0028), (0.0068, 0.0020)], 28), p, R), 1), (*moved(lathe([(0.0, -0.001), (0.0067, -0.001), (0.0067, 0.0016), (0.0, 0.0016)], 28), p, R), 2),
                    (*moved(box((-0.0008, -0.0040, 0.0010), (0.0008, 0.0040, 0.0019)), p, R), 1)]
    m = with_slots(out)
    return with_slots([m, mirrored(m)])


MIRROR = np.array([0.968, -0.585, 0.985])


def _mirror_ring(k, y, m=0.0, n=36):
    """One ring of the mirror's shell: k its share of the full size, y how far back."""
    return [(0.108 * k * np.sign(math.cos(b)) * abs(math.cos(b)) ** 0.62 + m, y, 0.070 * k * np.sign(math.sin(b)) * abs(math.sin(b)) ** 0.62 * (1.0 if math.sin(b) > 0 else 0.92)) for b in np.linspace(0, 2 * math.pi, n, endpoint=False)]


def mirrors():
    """The door mirrors: a painted shell, a black foot and rim, the glass in it, a signal light round its outer edge. Slot 0 paint, 1 black, 2 mirror, 3 amber."""
    prof = [(0.16, -0.0785), (0.40, -0.0755), (0.62, -0.0680), (0.80, -0.0560), (0.92, -0.0380), (0.985, -0.0120), (1.0, 0.0120), (0.99, 0.0300)]
    rows = [_mirror_ring(k, y) for k, y in prof]
    shell = _loft(rows, False)
    n = 36
    shell = (shell[0], shell[1] + [tuple(range(n))[::-1]])
    rim = _loft([_mirror_ring(0.99, 0.0302), _mirror_ring(0.975, 0.0345), _mirror_ring(0.90, 0.0345), _mirror_ring(0.89, 0.0240)], False)
    face = _mirror_ring(0.90, 0.0262)
    out = [(*shell, 0), (*rim, 1), (np.array(face), [tuple(range(n))], 2)]
    # the signal: a band proud of the shell, on the outer half of its front
    band = []
    for k, y, up in ((0.800, -0.0560, 0), (0.868, -0.0470, 0), (0.920, -0.0380, 0), (0.955, -0.0265, 0), (0.985, -0.0120, 0)):
        band.append([(0.108 * k * abs(math.cos(b)) ** 0.62 + 0.0014 * math.cos(b), y - 0.0014, 0.070 * k * np.sign(math.sin(b)) * abs(math.sin(b)) ** 0.62) for b in np.linspace(-0.030, 0.060, 5)])
    V, F = grid(np.array(band))
    out.append((V, F, 3))
    m = with_slots(out)
    m = (moved(m[:2], MIRROR, rot("z", 0.12))[0], m[1], m[2])
    foot = [(0.795, -0.640, 0.928), (0.835, -0.628, 0.936), (0.870, -0.612, 0.950), (0.905, -0.598, 0.965)]
    rows = []
    for (x, y, z), a, b in zip(foot, (0.052, 0.040, 0.033, 0.030), (0.020, 0.0165, 0.015, 0.015)):
        rows.append([(x, y + a * np.sign(math.cos(q)) * abs(math.cos(q)) ** 0.7, z + b * np.sign(math.sin(q)) * abs(math.sin(q)) ** 0.7) for q in np.linspace(0, 2 * math.pi, 24, endpoint=False)])
    f = _loft(rows)
    m = with_slots([m, (*f, 1)])
    return with_slots([m, mirrored(m)])


def wipers():
    """Two wipers at rest on the lower edge of the windscreen: a pivot, a tapered arm, a blade with its rubber. Slot 0 black, 1 rubber."""
    c, out = caster("top"), []
    lift = lambda x, y, h: (lambda p, n: p[0] + h * n[0])(*c.at([(x, y)]))  # noqa: E731
    for px, reach, y1 in ((0.505, -0.52, -0.688), (-0.095, -0.50, -0.690)):
        x0, x1 = px + 0.045, px + reach
        ys = lambda x: y1 - 0.016 * ((x - px + 0.24) / 0.30) ** 2 * (1.0 if x > px - 0.24 else 0.4)  # noqa: E731
        xs = np.linspace(px + 0.020, x1, 24)
        blade, rub = [], []
        for x in xs:
            p, n = (v[0] for v in c.at([(x, ys(x))]))
            t = (x - xs[0]) / (xs[-1] - xs[0])
            w, h = 0.0085 * (1 - 0.35 * abs(2 * t - 1) ** 3), 0.0060 * (1 - 0.45 * abs(2 * t - 1) ** 2)
            a = cut.unit(np.cross(n, (1, 0, 0)))
            blade.append([p + n * (0.0085 + v) + a * u for u, v in ((-w, 0.0), (w, 0.0), (0.45 * w, h), (-0.45 * w, h))])
            rub.append([p + n * v + a * u for u, v in ((-0.0012, -SUNK + 0.0002), (0.0012, -SUNK + 0.0002), (0.0030, 0.0088), (-0.0030, 0.0088))])
        out += [(*_loft(blade), 0), (*_loft(rub), 1)]
        # the arm: from its nut on the cowl out over the blade's middle
        a, b = np.array([px, -0.776]), np.array([px - 0.265, ys(px - 0.265)])
        rows = []
        for t in np.linspace(0, 1, 14):
            q = a + (b - a) * t + np.array([0.0, 0.030]) * math.sin(math.pi * t) * (1 - t)
            h = 0.004 + 0.026 * math.sin(math.pi * min(1.0, 0.12 + 0.80 * t)) ** 0.8 if t < 0.9 else 0.004 + 0.026 * math.sin(math.pi * 0.84) ** 0.8 * (1 - 0.35 * (t - 0.9) / 0.1)
            p, n = (v[0] for v in c.at([q]))
            along = cut.unit(np.append(b - a, 0.0))
            side = cut.unit(np.cross(n, along))
            w = 0.0105 - 0.0055 * t
            rows.append([p + n * (h + v) + side * u for u, v in ((-w, -0.0030), (w, -0.0030), (w, 0.0015), (0.55 * w, 0.0038), (-0.55 * w, 0.0038), (-w, 0.0015))])
        out.append((*_loft(rows), 0))
        p, n = (v[0] for v in c.at([a]))
        out.append((*moved(lathe([(0.0, -0.014), (0.0150, -0.014), (0.0150, 0.006), (0.0100, 0.0095), (0.0085, 0.0145), (0.0, 0.0150)], 24), p, _stand(n)), 0))
    return with_slots(out)


def roof_things():
    """The strips in the roof's two channels, and a short aerial at its back."""
    prof = [(-0.0030, -0.0045), (-0.0030, -0.0002), (-0.0012, 0.0010), (0.0012, 0.0010), (0.0030, -0.0002), (0.0030, -0.0045)]
    out = [both(cut.bead(caster("top"), cut.curve(DITCH, 10), prof, closed=False, step=0.02))]
    rows = []
    for t in np.linspace(0, 1, 9):
        (p,), _ = caster("top").at([(0.0, 1.23 + 0.115 * t)])
        w, h = 0.021 * math.sin(math.pi * (0.10 + 0.86 * t)) ** 0.7, 0.045 * t**1.4 * (1 - 0.9 * max(0.0, t - 0.86) / 0.14) + 0.004
        rows.append([(p[0] + w * a, p[1], p[2] - 0.002 + h * b) for a, b in ((-1, 0), (-0.62, 0.55), (-0.18, 1.0), (0.18, 1.0), (0.62, 0.55), (1, 0))])
    out.append(_loft(rows))
    return join(*out)


def arch_lips():
    """The arches' black lips and the dark wells behind them. Slot 0 lip, 1 well."""
    out = []
    c = caster("side")
    for y in AXLES:
        a = np.linspace(math.radians(-13), math.radians(193), 60)
        ring_ = np.array([(y + (ARCH + 0.004) * math.cos(q), WHEEL_R + (ARCH + 0.004) * math.sin(q)) for q in a])
        prof = [(-0.0165, -0.0010), (-0.0165, 0.0016), (-0.0120, 0.0040), (-0.0010, 0.0046), (0.0046, 0.0030), (0.0060, -0.0030), (0.0060, -0.0180), (0.0024, -0.0180), (0.0024, -0.0010)]
        out.append((*both(cut.bead(c, ring_, prof, closed=False, resample=False)), 0))
        shape = [(ARCH + 0.004, 0.0), (ARCH + 0.004, 0.37), (ARCH - 0.002, 0.37), (ARCH - 0.002, 0.0)]
        half = [[(0.46 + h, y + r * math.cos(q), WHEEL_R + r * math.sin(q)) for r, h in shape] for q in np.linspace(math.radians(-8), math.radians(188), 40)]
        V, F = grid(np.array(half), close_v=True)
        out.append((*both((V, F + [(3, 2, 1, 0), tuple(39 * 4 + i for i in range(4))])), 1))
        # the well's inner wall, with the strut's and the shaft's room in it
        disc = [(0.462, y + (ARCH + 0.003) * math.cos(q), WHEEL_R + (ARCH + 0.003) * math.sin(q)) for q in np.linspace(math.radians(-8), math.radians(188), 40)]
        hole = [(0.462, y + 0.150 * math.cos(q), WHEEL_R - 0.02 + 0.150 * math.sin(q)) for q in np.linspace(math.radians(-8), math.radians(188), 40)]
        V, F = grid(np.array([disc, hole]))
        out.append((*both((V, F)), 1))
    return with_slots(out)


@functools.lru_cache(maxsize=None)
def _panes():
    V, F, S, N = _glass()
    f = fog_glass()
    return with_slots([(V, F, S, N), (*f, 1)], True)


def glass():
    return _panes()[:3]


def normals(name):
    """The points' own normals of a mesh that follows the skin (0: the mesh's; longer than 1: dirt lies there, 2 at most), or None."""
    return {"Car body": lambda: _painted()[1], "Car glass": lambda: _panes()[3]}.get(name, lambda: None)()
