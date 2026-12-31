"""EP.83. Where the compact stands: its drive, the lawn, a hedge, and the front of a plain two-storey house. Plain numpy, metres, the car's own frame.

The house front is one skin with its openings really in it: reveals, frames, panes with a curtain and a dark room behind, a garage door in its
frame, a front door in its own. Nothing is laid on anything else in the same plane: two faces in one place draw as a black patch."""

from __future__ import annotations

import math

import numpy as np

from benchmarks.muffler_drain.muffler_geom import box, grid, join, lathe, moved, prism, rot, sweep

from . import starter_pinion_body as B
from . import starter_pinion_cut as cut

WALL_Y = 6.4
TOP, LEFT, RIGHT = 5.35, -7.2, 6.6
DOOR = (-2.35, 0.95, 2.45)  # the garage door: from, to, height
ENTRY = (2.35, 3.35, 0.12, 2.24)  # the front door's opening: from, to, sill, head
WINDOWS = ((-2.0, -0.2, 3.35, 4.65), (2.7, 4.3, 3.35, 4.65), (4.35, 5.75, 0.98, 2.24), (-5.9, -4.3, 0.95, 2.25), (-5.9, -4.3, 3.35, 4.65))
REVEAL = 0.11  # how deep the frames stand in the wall
DRIVE = (-26.0, -16.0, 26.0)


def ground():
    return box((DRIVE[0], DRIVE[1], -0.10), (DRIVE[2], WALL_Y, 0.0))


TURF, BLADES = (-4.3, -3.085, -6.0, -2.3), 26000  # the corner of the lawn that the opening's lens stands over (x, x, y, y in metres), and its blades of grass


def _blades(rng, x, y, high, foot):
    """Bent, pointed strips rooted at (x, y), one after another."""
    n = len(x)
    face, lean, half = rng.uniform(0, 2 * np.pi, n), high * np.abs(rng.normal(0.35, 0.25, n)), rng.uniform(0.0013, 0.0023, n)
    side, over = np.column_stack([np.cos(face), np.sin(face), 0 * face]), np.column_stack([-np.sin(face), np.cos(face), 0 * face])
    foot = np.column_stack([x, y, np.full(n, foot)])
    mid, tip = (foot + over * (lean * k)[:, None] + np.column_stack([0 * x, 0 * x, high * u]) for k, u in ((0.32, 0.58), (1.0, 1.0)))
    wide = side * half[:, None]
    V = np.stack([foot - wide, foot + wide, mid + 0.8 * wide, mid - 0.8 * wide, tip], axis=1).reshape(-1, 3)
    return V, [f for k in range(0, 5 * n, 5) for f in ((k, k + 1, k + 2, k + 3), (k + 3, k + 2, k + 4))]


def turf():
    """That corner blade by blade: longer and shorter in patches."""
    rng = np.random.default_rng(83)
    x0, x1, y0, y1 = TURF
    x, y = rng.uniform(x0, x1, BLADES), rng.uniform(y0, y1, BLADES)
    high = (0.046 + 0.010 * np.sin(7.1 * x + 3.0 * y) * np.sin(5.3 * y - 2.0 * x)) * rng.uniform(0.62, 1.25, BLADES)
    return _blades(rng, x, y, high, 0.073)


EDGE = 9000  # blades that hang over the kerbs


def edge_turf():
    """The lawn's edge along both kerbs: longer blades that lean out over the stone."""
    rng = np.random.default_rng(84)
    s = rng.choice((-1.0, 1.0), EDGE)
    y = rng.uniform(-6.0, 5.9, EDGE)
    x = s * (3.055 + 0.10 * rng.random(EDGE) ** 1.6)
    return _blades(rng, x, y, 0.052 * rng.uniform(0.5, 1.45, EDGE) * (0.75 + 0.45 * np.sin(3.1 * y + s) ** 2), 0.073)


def lawn():
    """Grass to both sides of the drive, a little higher, with a kerb. Slot 0 grass, 1 kerb, 2 blades."""
    out = [(*turf(), 2), (*edge_turf(), 2)]
    for s in (1, -1):
        a, b = sorted((s * 3.05, s * 24.0))
        out.append((*box((a, -14.0, 0.0), (b, WALL_Y - 0.4, 0.075)), 0))
        a, b = sorted((s * 2.93, s * 3.05))
        for k in range(20):
            y0, y1 = -13.6 + k * 1.0 + 0.004, -13.6 + k * 1.0 + 0.992
            c = 0.012  # (a kerb stone's worn edges)
            rows = [[(x, yy, z) for x, z in ((a, 0.0), (b, 0.0), (b, 0.105 - c), (b - c, 0.105), (a + c, 0.105), (a, 0.105 - c))] for yy in (y0, y1)]
            out.append((*B._loft(rows), 1))
    return B.with_slots(out)


# ---------------------------------------------------------------- the house


def _bar(lo, hi, c=0.006):
    """A squared member with its long edges broken (so that the light finds them): along its longest side."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    k = int(np.argmax(hi - lo))
    u, v = [i for i in range(3) if i != k]
    c = min(c, 0.3 * float(min(hi[u] - lo[u], hi[v] - lo[v])))
    ring_ = [(lo[u] + c, lo[v]), (hi[u] - c, lo[v]), (hi[u], lo[v] + c), (hi[u], hi[v] - c), (hi[u] - c, hi[v]), (lo[u] + c, hi[v]), (lo[u], hi[v] - c), (lo[u], lo[v] + c)]
    rows = []
    for w in (lo[k], hi[k]):
        row = []
        for a, b in ring_:
            p = np.zeros(3)
            p[u], p[v], p[k] = a, b, w
            row.append(p)
        rows.append(row)
    return B._loft(rows)


def wall():
    """The rendered front: one sheet with its openings, each with its reveal turned in. Slot 0 render."""
    y = WALL_Y
    holes = [(DOOR[0], DOOR[1], 0.0, DOOR[2]), ENTRY, *WINDOWS]
    xs = sorted({LEFT, RIGHT, *[v for a in holes for v in a[:2]]})
    zs = sorted({0.0, TOP, *[v for a in holes for v in a[2:]]})
    out = []
    open_ = lambda m: any(p < m[0] < q and r < m[1] < s for p, q, r, s in holes)  # noqa: E731
    for a, b in zip(xs, xs[1:]):
        for c, d in zip(zs, zs[1:]):
            if not open_(((a + b) / 2, (c + d) / 2)):
                out.append(([(a, y, c), (b, y, c), (b, y, d), (a, y, d)], [(0, 1, 2, 3)]))
    for a, b, c, d in holes:
        t = y + 0.30
        out += [([(a, y, c), (a, y, d), (a, t, d), (a, t, c)], [(0, 1, 2, 3)]), ([(b, y, c), (b, t, c), (b, t, d), (b, y, d)], [(0, 1, 2, 3)]), ([(a, y, d), (b, y, d), (b, t, d), (a, t, d)], [(0, 1, 2, 3)])]
        if c > 0:
            out.append(([(a, y, c), (a, t, c), (b, t, c), (b, y, c)], [(0, 1, 2, 3)]))
    # the gable ends and the back of it, a hand further in
    out += [(np.array([(LEFT, y, 0.0), (LEFT, y, TOP), (LEFT, y + 6.0, TOP), (LEFT, y + 6.0, 0.0)]), [(0, 1, 2, 3)]), (np.array([(RIGHT, y, 0.0), (RIGHT, y + 6.0, 0.0), (RIGHT, y + 6.0, TOP), (RIGHT, y, TOP)]), [(0, 1, 2, 3)])]
    return join(*[(np.asarray(V, float), F) for V, F in out])


def plinth():
    """The dark skirting the wall stands on, a hand proud of it."""
    y, out = WALL_Y, []
    for a, b in ((LEFT - 0.02, DOOR[0] - 0.105), (DOOR[1] + 0.105, ENTRY[0] - 0.105), (ENTRY[1] + 0.105, RIGHT + 0.02)):
        out.append(prism_x([(y + 0.010, 0.0), (y - 0.022, 0.0), (y - 0.022, 0.235), (y - 0.006, 0.262), (y + 0.010, 0.262)], a, b))
    return join(*out)


def prism_x(yz, x0, x1):
    """An outline in (y, z) carried along x."""
    V, F = prism([tuple(p) for p in yz], x0, x1)
    return V[:, [2, 0, 1]], F


def window(a, b, c, d, open_=0.30, seed=0):
    """One window: frame in the reveal, a mullion, two panes, sill, curtains, a dark room. Slots: 1 frame, 2 glass, 3 curtain, 4 room, 5 sill, 6 rubber."""
    y = WALL_Y + REVEAL
    f, t, e = 0.062, 0.055, 0.0015
    a, b, c, d = a + e, b - e, c + e, d - e
    m, out = (a + b) / 2, []
    # the outer frame: posts between the rails, never across them
    out += [(*_bar((a, y, c), (b, y + t, c + f)), 1), (*_bar((a, y, d - f), (b, y + t, d)), 1)]
    out += [(*_bar((x0, y, c + f + e), (x1, y + t, d - f - e)), 1) for x0, x1 in ((a, a + f), (m - 0.036, m + 0.036), (b - f, b))]
    for x0, x1 in ((a + f + e, m - 0.036 - e), (m + 0.036 + e, b - f - e)):
        z0, z1, s, k = c + f + e, d - f - e, 0.042, y - 0.010
        out += [(*_bar((x0, k, z0), (x1, k + 0.045, z0 + s)), 1), (*_bar((x0, k, z1 - s), (x1, k + 0.045, z1)), 1)]
        out += [(*_bar((q0, k, z0 + s + e), (q1, k + 0.045, z1 - s - e)), 1) for q0, q1 in ((x0, x0 + s), (x1 - s, x1))]
        g = 0.007
        w = s - 0.002  # (the rubber sits in a groove of its frame, not against it)
        for q, deep in (((x0 + w, x0 + s + g, z0 + w, z1 - w), 0.0), ((x1 - s - g, x1 - w, z0 + w, z1 - w), 0.0), ((x0 + s + g - 0.001, x1 - s - g + 0.001, z0 + w + 0.0005, z0 + s + g), 0.0006), ((x0 + s + g - 0.001, x1 - s - g + 0.001, z1 - s - g, z1 - w - 0.0005), 0.0006)):
            out.append((*box((q[0], k + 0.016 + deep, q[2]), (q[1], k + 0.030 - deep, q[3])), 6))
        out.append((*box((x0 + s + 0.001, k + 0.020, z0 + s + 0.001), (x1 - s - 0.001, k + 0.026, z1 - s - 0.001)), 2))
    out.append((*moved(join(lathe([(0.0, 0.0), (0.012, 0.0), (0.011, 0.018), (0.0, 0.020)], 16), box((-0.008, -0.055, 0.016), (0.008, 0.010, 0.026))), (m + 0.080, y - 0.008, (c + d) / 2), rot("x", math.pi / 2)), 1))
    # the stone sill, falling outward, with its drip
    out.append((*prism_x([(WALL_Y + REVEAL - 0.002, c + 0.008), (WALL_Y - 0.070, c - 0.012), (WALL_Y - 0.070, c - 0.058), (WALL_Y - 0.052, c - 0.058), (WALL_Y - 0.050, c - 0.050), (WALL_Y - 0.002, c - 0.050), (WALL_Y - 0.002, c - 0.003), (WALL_Y + REVEAL - 0.002, c - 0.003)], a - 0.055, b + 0.055), 5))
    # curtains drawn back to both sides, in folds, and a rail
    rng = np.random.default_rng(100 + seed)
    k = WALL_Y + 0.235
    for s, x0, x1 in ((1, a, a + (b - a) * open_), (-1, b - (b - a) * open_ * 0.86, b)):
        u = np.linspace(0, 1, 60)
        x = x0 + (x1 - x0) * u
        fold = 0.028 * np.sin(2 * math.pi * (6.5 * u + 0.35 * np.sin(2.3 * math.pi * u)) + rng.uniform(0, 6))
        rows = []
        for v in np.linspace(0, 1, 9):
            pull = 0.12 * (x1 - x0) * math.sin(math.pi * min(1.0, 1.35 * v)) * (u if s > 0 else 1 - u) * -s
            rows.append(np.column_stack([x + pull, k + fold * (0.7 + 0.5 * v), np.full(60, d - 0.02 - (d - c - 0.05) * v)]))
        out.append((*grid(np.array(rows)), 3))
    # the room: dark walls behind
    out.append((np.array([(a - 0.30, k + 1.7, c - 0.25), (b + 0.30, k + 1.7, c - 0.25), (b + 0.30, k + 1.7, d + 0.2), (a - 0.30, k + 1.7, d + 0.2), (a - 0.30, k - 0.10, c - 0.25), (b + 0.30, k - 0.10, c - 0.25), (b + 0.30, k - 0.10, d + 0.2), (a - 0.30, k - 0.10, d + 0.2)]),
                [(0, 1, 2, 3), (0, 3, 7, 4), (1, 5, 6, 2), (3, 2, 6, 7), (0, 4, 5, 1)], 4))
    return B.with_slots(out)


def garage():
    """The sectional door: its frame set 5 mm into the opening, five sections of raised panels, handle, two guides, a rubber on the ground. Slots: 1 frame, 7 door paint, 8 dark metal, 6 rubber."""
    y, (x0, x1, h) = WALL_Y, DOOR
    e, out = 0.005, []
    out += [(*_bar((a, y - 0.028, 0.0), (b, y + 0.115, h - e)), 1) for a, b in ((x0 - 0.10, x0 + e), (x1 - e, x1 + 0.10))]
    out.append((*_bar((x0 - 0.10, y - 0.030, h - e + 0.001), (x1 + 0.10, y + 0.115, h + 0.10)), 1))
    n = 5
    step = (h - 0.020) / n
    for k in range(n):
        a, b = 0.016 + step * k, 0.016 + step * (k + 1) - 0.007
        # one section: its edges turned back, a tongue over the one below
        out.append((*prism_x([(y + 0.160, a), (y + 0.122, a), (y + 0.118, a + 0.005), (y + 0.118, b - 0.007), (y + 0.124, b), (y + 0.160, b)], x0 + e + 0.001, x1 - e - 0.001), 7))
        wide = (x1 - x0 - 0.16) / 6
        for j in range(6):
            u0, u1, v0, v1 = x0 + 0.08 + wide * j + 0.035, x0 + 0.08 + wide * (j + 1) - 0.035, a + 0.070, b - 0.070
            ring_ = lambda q, yy: [(u0 + q, yy, v0 + q), (u1 - q, yy, v0 + q), (u1 - q, yy, v1 - q), (u0 + q, yy, v1 - q)]  # noqa: E731
            rows = [ring_(0.0, y + 0.1185), ring_(0.004, y + 0.1125), ring_(0.012, y + 0.1120), ring_(0.030, y + 0.1050), ring_(0.034, y + 0.1050)]
            V, F = grid(np.array(rows), close_v=True)
            out.append((V, F + [(16, 17, 18, 19)], 7))
    m = (x0 + x1) / 2
    out += [(*sweep([(m - 0.09, y + 0.110, 0.70), (m - 0.09, y + 0.066, 0.70), (m + 0.09, y + 0.066, 0.70), (m + 0.09, y + 0.110, 0.70)], 0.0085, 12), 8), (*_bar((m - 0.13, y + 0.106, 0.665), (m + 0.13, y + 0.117, 0.735)), 8)]
    out.append((*moved(lathe([(0.0, 0.0), (0.016, 0.0), (0.014, 0.010), (0.0, 0.011)], 20), (m + 0.19, y + 0.1175, 0.70), rot("x", math.pi / 2)), 8))
    out.append((*_bar((x0 + e + 0.001, y + 0.112, 0.0), (x1 - e - 0.001, y + 0.150, 0.0155)), 6))
    out += [(*_bar((a, y + 0.116, 0.0), (b, y + 0.200, h - 0.010)), 8) for a, b in ((x0 - 0.04, x0 + e - 0.001), (x1 - e + 0.001, x1 + 0.04))]
    out.append((*box((x0 - 0.05, y + 0.205, 0.0), (x1 + 0.05, y + 0.225, h + 0.1)), 4))
    return B.with_slots(out)


LAMP_AT = (3.70, WALL_Y, 1.93)


def entry():
    """The front door in its frame: a leaf with four sunk fields and a slim light, a lever handle and its lock, a step, a mat, a lamp on the wall and a bell.
    Slots: 1 frame, 9 door paint, 8 dark metal, 10 bright metal, 2 glass, 5 stone, 6 rubber, 4 dark room, 11 the lamp's glass."""
    y = WALL_Y
    a, b, c, d = ENTRY
    e, f, out = 0.0015, 0.070, []
    k = y + REVEAL
    out += [(*_bar((q0, k - 0.012, c + e), (q1, k + 0.060, d - f - 2 * e)), 1) for q0, q1 in ((a + e, a + f), (b - f, b - e))]
    out.append((*_bar((a + e, k - 0.012, d - f - e), (b - e, k + 0.060, d - e)), 1))
    # architraves on the wall
    out += [(*_bar((q0, y - 0.020, c), (q1, y + 0.002, d + 0.018)), 1) for q0, q1 in ((a - 0.100, a - 0.012), (b + 0.012, b + 0.100))]
    out.append((*_bar((a - 0.112, y - 0.026, d + 0.020), (b + 0.112, y + 0.002, d + 0.118)), 1))
    # the leaf
    p, q, lo, hi = a + f + 0.004, b - f - 0.004, c + 0.012, d - f - 0.006
    y0, y1 = k + 0.004, k + 0.050
    fields = [(p + 0.105, (p + q) / 2 - 0.040, lo + 0.16, lo + 0.84), ((p + q) / 2 + 0.040, q - 0.105, lo + 0.16, lo + 0.84), (p + 0.105, (p + q) / 2 - 0.040, lo + 1.00, hi - 0.50), ((p + q) / 2 + 0.040, q - 0.105, lo + 1.00, hi - 0.50), (p + 0.105, q - 0.105, hi - 0.38, hi - 0.13)]
    xs, zs = sorted({p, q, *[v for g in fields for v in g[:2]]}), sorted({lo, hi, *[v for g in fields for v in g[2:]]})
    for u0, u1 in zip(xs, xs[1:]):
        for v0, v1 in zip(zs, zs[1:]):
            mid = ((u0 + u1) / 2, (v0 + v1) / 2)
            if not any(g[0] < mid[0] < g[1] and g[2] < mid[1] < g[3] for g in fields):
                out.append((np.array([(u0, y0, v0), (u1, y0, v0), (u1, y0, v1), (u0, y0, v1)]), [(0, 1, 2, 3)], 9))
    out.append((np.array([(p, y0, lo), (q, y0, lo), (q, y0, hi), (p, y0, hi), (p, y1, lo), (q, y1, lo), (q, y1, hi), (p, y1, hi)]), [(0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], 9))
    for i, (u0, u1, v0, v1) in enumerate(fields):
        r = lambda s, yy: [(u0 + s, yy, v0 + s), (u1 - s, yy, v0 + s), (u1 - s, yy, v1 - s), (u0 + s, yy, v1 - s)]  # noqa: E731
        rows = [r(0.0, y0), r(0.006, y0 - 0.006), r(0.016, y0 - 0.006), r(0.028, y0 + 0.012)] + ([r(0.050, y0 + 0.012), r(0.075, y0 + 0.004)] if i < 4 else [r(0.030, y0 + 0.020)])
        V, F = grid(np.array(rows), close_v=True)
        n = 4 * (len(rows) - 1)
        out.append((V, F + ([(n, n + 1, n + 2, n + 3)] if i < 4 else []), 9))
        if i == 4:
            out.append((*box((u0 + 0.031, y0 + 0.016, v0 + 0.031), (u1 - 0.031, y0 + 0.022, v1 - 0.031)), 2))
    # the lever handle on its long plate, the lock under it, the letter slot, hinges
    hx, hz = p + 0.062, lo + 0.98
    out += [(*_bar((hx - 0.022, y0 - 0.008, hz - 0.125), (hx + 0.022, y0 + 0.001, hz + 0.095), 0.004), 10), (*sweep([(hx, y0 - 0.004, hz + 0.045), (hx, y0 - 0.052, hz + 0.045), (hx + 0.020, y0 - 0.060, hz + 0.045), (hx + 0.120, y0 - 0.058, hz + 0.043)], 0.0095, 12), 10)]
    out.append((*moved(lathe([(0.0, 0.0), (0.0115, 0.0), (0.0110, 0.006), (0.0, 0.007)], 20), (hx, y0 - 0.0075, hz - 0.060), rot("x", math.pi / 2)), 8))
    out.append((*_bar(((p + q) / 2 - 0.130, y0 - 0.010, lo + 0.895), ((p + q) / 2 + 0.130, y0 + 0.001, lo + 0.950), 0.004), 10))
    out += [(*sweep([(q + 0.004, y0 - 0.006, z - 0.05), (q + 0.004, y0 - 0.006, z + 0.05)], 0.0085, 12), 10) for z in (lo + 0.22, lo + 1.02, hi - 0.22)]
    # the step, worn at its edge, a mat on it
    out.append((*prism_x([(y - 0.62, 0.0), (y - 0.62, 0.108), (y - 0.608, 0.120), (y - 0.0225, 0.120), (y - 0.0225, 0.0)], a - 0.30, b + 0.30), 5))
    out.append((*box((a + 0.02, y + 0.001, 0.0), (b - 0.02, y + REVEAL + 0.06, c - 0.0005)), 5))
    out.append((*_bar((a + 0.14, y - 0.50, 0.1202), (b - 0.14, y - 0.08, 0.134), 0.004), 6))
    out.append((*box((a - 0.02, k + 0.120, 0.0), (b + 0.02, k + 0.140, d + 0.05)), 4))
    # the lamp on the wall, and a bell push
    x, _, z = LAMP_AT
    out += [(*moved(lathe([(0.0, 0.0), (0.052, 0.0), (0.052, 0.010), (0.040, 0.020), (0.0, 0.022)], 28), (x, y + 0.001, z), rot("x", math.pi / 2)), 8), (*sweep([(x, y - 0.015, z), (x, y - 0.085, z + 0.030), (x, y - 0.125, z + 0.095), (x, y - 0.125, z + 0.130)], 0.0095, 12), 8)]
    out += [(*moved(lathe([(0.0, 0.012), (0.030, 0.012), (0.088, -0.030), (0.090, -0.036), (0.086, -0.036), (0.030, 0.004), (0.0, 0.004)], 32), (x, y - 0.125, z + 0.120)), 8), (*moved(lathe([(0.0, -0.170), (0.030, -0.166), (0.052, -0.140), (0.058, -0.100), (0.050, -0.045), (0.030, -0.030), (0.0, -0.028)], 28), (x, y - 0.125, z + 0.140)), 11)]
    out += [(*_bar((b + 0.190, y - 0.012, 1.28), (b + 0.232, y + 0.001, 1.36), 0.004), 8), (*moved(lathe([(0.0, 0.0), (0.009, 0.0), (0.008, 0.004), (0.0, 0.0045)], 16), (b + 0.211, y - 0.012, 1.325), rot("x", math.pi / 2)), 10)]
    return B.with_slots(out)


def drains():
    """The eaves board, the gutter on its brackets, the pipe with its clips, an air brick. Slots: 1 frame white, 12 gutter, 8 dark metal."""
    y, out = WALL_Y, []
    out.append((*box((LEFT - 0.30, y - 0.45, TOP), (RIGHT + 0.30, y + 0.30, TOP + 0.045)), 1))
    out.append((*_bar((LEFT - 0.30, y - 0.478, TOP - 0.030), (RIGHT + 0.30, y - 0.4505, TOP + 0.190)), 1))
    turn = np.linspace(math.pi, 2 * math.pi, 13)
    line = [(y - 0.545 + 0.062 * math.cos(q), TOP + 0.130 + 0.062 * math.sin(q)) for q in turn] + [(y - 0.545 + 0.0585 * math.cos(q), TOP + 0.130 + 0.0585 * math.sin(q)) for q in turn[::-1]]
    out.append((*prism_x(line, LEFT - 0.34, RIGHT + 0.34), 12))
    for x in np.arange(LEFT - 0.1, RIGHT + 0.3, 0.80):
        rows = [[(x + s, y - 0.545 + r * math.cos(q), TOP + 0.130 + r * math.sin(q)) for s, r in ((-0.013, 0.0622), (0.013, 0.0622), (0.013, 0.0660), (-0.013, 0.0660))] for q in np.linspace(math.pi * 0.94, 2.06 * math.pi, 13)]
        out.append((*B._loft(rows), 12))
    x = 1.75
    out.append((*sweep([(x, y - 0.545, TOP + 0.075), (x, y - 0.545, TOP - 0.020), (x, y - 0.500, TOP - 0.090), (x, y - 0.130, TOP - 0.330), (x, y - 0.075, TOP - 0.420), (x, y - 0.075, 2.6), (x, y - 0.075, 0.22), (x, y - 0.110, 0.130), (x, y - 0.200, 0.075)], 0.0400, 20), 12))
    for z in (0.62, 2.30, 3.95):
        out += [(*moved(lathe([(0.0402, -0.022), (0.0450, -0.022), (0.0450, 0.022), (0.0402, 0.022)], 24), (x, y - 0.075, z)), 12), (*box((x - 0.012, y - 0.040, z - 0.012), (x + 0.012, y + 0.002, z + 0.012)), 12)]
    for x0, z0 in ((1.30, 0.42), (5.98, 0.42)):  # (air bricks)
        out.append((*_bar((x0, y - 0.010, z0), (x0 + 0.23, y + 0.002, z0 + 0.105), 0.003), 8))
        out += [(*box((x0 + 0.018 + 0.024 * k, y - 0.0125, z0 + 0.018), (x0 + 0.028 + 0.024 * k, y - 0.009, z0 + 0.087)), 6) for k in range(9)]
    return B.with_slots(out)


ROW, WIDE = 0.300, 0.300  # metres: a tile's length up the slope that shows, and its width


def roof():
    """Pantiles, one by one: every row laid half a tile to the side of the one below, none quite like its neighbour."""
    y, z = WALL_Y - 0.560, TOP + 0.170
    rng = np.random.default_rng(7)
    up = np.array([0.0, math.cos(math.radians(33)), math.sin(math.radians(33))])
    n = np.cross([1.0, 0, 0], up)
    u = np.linspace(0, 1, 9)
    wave = 0.030 * np.sin(math.pi * np.clip(u / 0.72, 0, 1)) ** 0.8 - 0.012 * np.sin(math.pi * np.clip((u - 0.70) / 0.30, 0, 1))
    V, F = [], []
    for r in range(14):
        for k in range(int((RIGHT - LEFT + 0.75) / WIDE) + 1):
            x = LEFT - 0.42 + (k + 0.5 * (r % 2)) * WIDE + rng.normal(0, 0.0016)
            tip, lift = rng.normal(0, 0.0022), 0.0165 + rng.normal(0, 0.0014)
            base = np.array([x, y, z]) + up * ROW * r
            k0 = len(V)
            for s, h in ((-0.030 - 0.0014 * (k % 2) - rng.uniform(0, 0.0008), lift), (ROW + 0.055, 0.0)):  # (its lower end lies on the row below, its upper end under the row above)
                V += [base + (WIDE * 1.03 * a + (tip if s < 0 else 0.0), 0, 0) + up * s + n * (w + h + 0.004) for a, w in zip(u, wave)]
            V += [p - n * 0.016 for p in V[k0:k0 + 9]]
            F += [(k0 + i, k0 + i + 1, k0 + 10 + i, k0 + 9 + i) for i in range(8)] + [(k0 + 18 + i, k0 + 19 + i, k0 + i + 1, k0 + i) for i in range(8)]
    under = box((LEFT - 0.36, y + 0.02, z - 0.045), (RIGHT + 0.36, y + 0.05, z - 0.004))
    ends = np.array([(LEFT - 0.36, y, z - 0.012), (RIGHT + 0.36, y, z - 0.012), (RIGHT + 0.36, *(np.array([y, z - 0.012]) + up[1:] * ROW * 14)), (LEFT - 0.36, *(np.array([y, z - 0.012]) + up[1:] * ROW * 14))])
    return join((np.array(V), F), under, (ends, [(0, 1, 2, 3)]))


HOUSE = ("render", "frame white", "house glass", "curtain", "room", "stone", "rubber black", "door paint", "ironware", "door dark", "bright metal", "lamp glass", "gutter", "roof", "plinth")


def house():
    """The whole front. The slots are HOUSE's."""
    out = [(*wall(), 0), (*plinth(), 14), garage(), entry(), drains(), (*roof(), 13)]
    out += [window(*w, open_=o, seed=i) for i, (w, o) in enumerate(zip(WINDOWS, (0.30, 0.34, 0.24, 0.30, 0.30)))]
    return B.with_slots(out)


# ---------------------------------------------------------------- the hedge, and what stands across the street


def _leaves(rng, P, N, size, sun=0.6):
    """Folded leaves at points P, each looking about the way N does: (V, F)."""
    n = len(P)
    a = cut.unit(N + 0.62 * rng.normal(0, 1, (n, 3)) + (0, 0, 0.25 * sun))
    t = cut.unit(np.cross(a, rng.normal(0, 1, (n, 3))))
    s = np.cross(a, t)
    long, wide = size * rng.uniform(0.75, 1.30, n), size * rng.uniform(0.42, 0.58, n)
    fold = wide * rng.uniform(0.10, 0.40, n)
    L, W, U = t * long[:, None], s * wide[:, None], a * fold[:, None]
    V = np.stack([P - 0.5 * L, P - 0.10 * L + 0.5 * W + U, P + 0.5 * L - 0.35 * U, P - 0.10 * L - 0.5 * W + U], axis=1).reshape(-1, 3)
    return V, [f for k in range(0, 4 * n, 4) for f in ((k, k + 1, k + 2), (k, k + 2, k + 3))]


HEDGES = ((-5.1, -2.5, 5.6, 0.75, 1.15, 9000), (5.0, 1.2, 5.6, 0.80, 1.35, 23000))  # x, from y, to y, width, height, leaves


def hedge():
    """Two clipped hedges leaf by leaf (3 to 5 cm) over a dark heart, their tops uneven; and, never in the picture but in what the car mirrors,
    the other side of the street: a wall, two gables, a row of trees. Slot 0 leaves, 1 heart, 2 far wall, 3 far roof."""
    rng = np.random.default_rng(12)
    out = []
    for x, y0, y1, w, h, count in HEDGES:
        bump = lambda y, s: 0.030 * np.sin(5.1 * y + 3.3 * s) + 0.022 * np.sin(11.7 * y - 6.1 * s + 1.0) + 0.012 * np.sin(23.0 * y + 17.0 * s)  # noqa: E731
        crest = lambda y: 0.060 * np.sin(2.3 * y + 0.7) + 0.035 * np.sin(6.1 * y + 2.0) + 0.020 * np.sin(13.7 * y)  # noqa: E731
        long = 2 * h + w
        s, y = rng.uniform(0, long + 0.0, count), rng.uniform(y0, y1, count)
        top = h + crest(y)
        side = np.where(s < h, -1, np.where(s < h + w, 0, 1))
        px = np.where(side < 0, x - w / 2 - bump(y, s), np.where(side > 0, x + w / 2 + bump(y, s), x - w / 2 + (s - h)))
        pz = np.where(side < 0, s * top / h, np.where(side > 0, (long - s) * top / h, top + 0.4 * bump(y, s)))
        N = np.stack([side, 0 * y, np.where(side == 0, 1.0, 0.15)], 1).astype(float)
        P = np.stack([px, y, np.maximum(0.09, pz + 0.07)], 1) - N * (rng.random(count) ** 1.5 * 0.055)[:, None] + N * (rng.random(count) ** 14 * 0.07)[:, None]
        ends = rng.random(count // 9)
        E = np.stack([x + (rng.random(len(ends)) - 0.5) * w, np.where(ends < 0.5, y0, y1) + rng.normal(0, 0.02, len(ends)), 0.09 + rng.random(len(ends)) * h], 1)
        P, N = np.concatenate([P, E]), np.concatenate([N, np.stack([0 * ends, np.where(ends < 0.5, -1.0, 1.0), 0 * ends], 1)])
        out.append((*_leaves(rng, P, N, 0.043), 0))
        q = np.linspace(y0 + 0.03, y1 - 0.03, 60)
        rows = [[(x - w / 2 + 0.05, v, 0.07), (x - w / 2 + 0.045 - bump(v, 0.5), v, 0.6 * h), (x - w / 2 + 0.06, v, h + crest(v) - 0.01), (x, v, h + crest(v) + 0.015), (x + w / 2 - 0.06, v, h + crest(v) - 0.01), (x + w / 2 - 0.045 + bump(v, 2.0), v, 0.6 * h), (x + w / 2 - 0.05, v, 0.07)] for v in q]
        out.append((*B._loft(rows), 1))
    # across the street
    out += [(*box((-19.0, -15.9, 0.0), (22.0, -15.6, 1.15)), 2)]
    for x0, x1, h in ((-17.5, -7.5, 5.2), (3.5, 14.5, 5.0)):
        V, F = prism([(-22.0, 0.0), (-17.4, 0.0), (-17.4, h), (-19.7, h + 2.2), (-22.0, h)], x0, x1)
        out.append((V[:, [2, 0, 1]], F, 2))
        out.append((np.array([(x0 - 0.3, -17.1, h - 0.15), (x1 + 0.3, -17.1, h - 0.15), (x1 + 0.3, -19.7, h + 2.35), (x0 - 0.3, -19.7, h + 2.35)]), [(0, 1, 2, 3)], 3))
    for x, y, r, z in ((-5.2, -15.2, 1.9, 4.3), (0.6, -15.0, 1.5, 3.4), (17.0, -14.9, 2.2, 4.6), (-20.0, -14.5, 2.3, 4.8)):
        k = 900
        d = cut.unit(rng.normal(0, 1, (k, 3)))
        P = np.array([x, y, z]) + d * r * (1 + 0.18 * np.sin(5 * d[:, :1]) * np.cos(4 * d[:, 1:2])) * (1, 1, 1.15)
        out.append((*_leaves(rng, P, d, 0.30), 0))
        out.append((*moved(lathe([(0.0, -1.12), (0.55, -0.90), (0.86, 0.0), (0.55, 0.95), (0.0, 1.10)], 14), (x, y, z), np.eye(3) * r), 1))
        out.append((*sweep([(x, y, 0.0), (x + 0.05, y, z - 0.6 * r)], 0.13, 10), 1))
    return B.with_slots(out)
