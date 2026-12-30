"""EP.82. The liftable axle (beam, hanger, ride and lift springs, dropped axle, single wheels, valve), the roll-off truck that carries it and the
film's diagram props, as plain numpy meshes (no Blender).

Real size, in metres. Three frames: the truck's (EP.74's: x across, + right; y forward; z up from the road), the axle's own (the same axes, its
origin on the road under the lowered lift wheels: YL of the truck) and the stage's (x to the picture's right, y away from the lens, z up from the
garage's floor). The tractor's cab, wheels, tanks and drive axles are EP.74's meshes (tanker_geom); fasteners, bearings and hoses are the shared
package's (benchmarks/detail). The beam is a schematic: one beam turning on one hanger pivot, 42 in from the pivot to the axle, so that the gap
under the tyres is 42 sin(arc). It is not a drawing of the EXS13's parallelogram beam."""

from __future__ import annotations

import functools
import itertools
import math

import numpy as np

from benchmarks.detail import geom as DG
from benchmarks.tanker_baffles import tanker_geom as TG
from benchmarks.tanker_baffles import tanker_tank as TK

IN, MM = 0.0254, 0.001
ARM_IN, LIFT_IN = 42.0, 8.5  # the schematic beam's arm; the sourced lift (H716, EXS13 Roll-Off Steerable: 8.5 +- 1 in)
ARM, GAP = ARM_IN * IN, LIFT_IN * IN
UP = math.asin(LIFT_IN / ARM_IN)  # 11.68 degrees
R, WIDE, AXLE_Z, TINY = TG.TYRE_R, TG.TYRE_W, TG.AXLE_Z, TG.LIFT
OUTER_X, INNER_X = TG.OUTER_X, TG.INNER_X
YL = -4.10  # the lift axle in the truck's frame: behind the drive tandem
DRIVES = tuple(y - YL for y in TG.DRIVE_YS)  # the drive axles in the lift axle's frame
PIVOT = (ARM, AXLE_Z)  # (y, z): level with the wheels' middle when the wheels are down
BEAM_X, BEAM_HALF = 0.4025, 0.042
RAIL = (0.80, 1.055)  # the frame rails, bottom and top
SEAT_Z, NOSE_Z, NOSE_Y = 0.470, 0.548, ARM + 0.333  # the ride spring's seat, the lift spring's seat and where it sits
SEAT_T, TOP_T, RIDE_T = 0.012, 0.022, 0.030  # the springs' lower and upper plates (the ride spring's upper one is thicker: its air comes in through its edge)
RIDE_PORT = 0.783  # and that high, from the front, just under the rail
RIDE = dict(lobes=3, neck=0.076, arc=0.122)  # (three deep folds: at 0.084 and 0.106 the spring stood nearly straight at its running height, and read as an oil drum)
LIFT = dict(lobes=2, neck=0.060, arc=0.100)
LIFT_TOP = 0.671  # the lift spring's upper plate, its under side (it hangs on a bracket under the rail)
TAIL_Y, NOSE_CUT = -5.00 - YL, 4.50  # the frame's rear end, and where the cutaway's frame is sawn off in front (axle's frame)

merged, box, prism, tube, bend, turned, mirrored, channel = TG.merged, TG.box, TG.prism, TG.tube, TG.bend, TG.turned, TG.mirrored, TG.channel


# ---------------------------------------------------------------- small shapes


def moved(VF, at=(0, 0, 0), scale=1.0):
    return np.asarray(VF[0], float) * scale + np.asarray(at, float), VF[1]


def flipped(VF, axis=0):
    """Mirrored across a plane through the origin, its faces still outward."""
    s = np.ones(3)
    s[axis] = -1
    return np.asarray(VF[0], float) * s, [tuple(f)[::-1] for f in VF[1]]


def turn(VF, axis, deg):
    return np.asarray(VF[0], float) @ rot(axis, math.radians(deg)).T, VF[1]


def rot(axis, a):
    c, s = math.cos(a), math.sin(a)
    return np.array({"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis], float)


def both(VF):
    """A part of the right-hand side and its mirror image on the left."""
    return merged(VF, flipped(VF))


def real(mesh, at=(0, 0, 0)):
    """A mesh of benchmarks/detail (millimetres) at its real size."""
    return moved(mesh, at, MM)


def lathe(loop, n=64, axis=0, at=(0, 0, 0)):
    """A closed outline of (radius, along) turned all the way round."""
    return turned(loop, n, at, axis, closed=True)


def arc(c, r, a0, a1, n):
    return [(c[0] + r * math.cos(math.radians(a)), c[1] + r * math.sin(math.radians(a))) for a in np.linspace(a0, a1, n)]


def rounded(points, r, n=5):
    """A closed outline with its corners rounded by r (or by a radius of their own: (y, z, r))."""
    P, out = [np.asarray(p[:2], float) for p in points], []
    for i, p in enumerate(points):
        a, b, c = P[i - 1], P[i], P[(i + 1) % len(P)]
        u, v = (a - b) / np.linalg.norm(a - b), (c - b) / np.linalg.norm(c - b)
        k = min(p[2] if len(p) > 2 else r, 0.45 * np.linalg.norm(a - b), 0.45 * np.linalg.norm(c - b))
        out += [(1 - t) ** 2 * (b + k * u) + 2 * t * (1 - t) * b + t * t * (b + k * v) for t in np.linspace(0, 1, n)] if k > 1e-5 else [b]
    return np.array(out)


def inset(P, d):
    """A closed outline moved inward by d (along the mean normal at each corner; for outlines without tight corners)."""
    P = np.asarray(P, float)
    a, b = P - np.roll(P, 1, 0), np.roll(P, -1, 0) - P
    area = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    left = lambda q: np.stack([-q[:, 1], q[:, 0]], 1) / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9)  # noqa: E731
    n = left(a) + left(b)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    k = np.clip(1 / np.maximum((n * left(a)).sum(1), 0.5), 1, 2)
    return P + n * (d * k * (1 if area > 0 else -1))[:, None]


def frame_plate(outer, inner, x0, x1):
    """A strip between two outlines of the same number of points (in y, z), from x0 to x1: a casting's rim round its web."""
    n = len(outer)
    V = np.concatenate([np.insert(np.asarray(p, float), 0, x, 1) for x in (x0, x1) for p in (outer, inner)])
    F = []
    for i in range(n):
        j = (i + 1) % n
        F += [(i, j, n + j, n + i), (2 * n + i, 3 * n + i, 3 * n + j, 2 * n + j), (i, 2 * n + i, 2 * n + j, j), (n + i, n + j, 3 * n + j, 3 * n + i)]
    area = np.sum(outer[:, 0] * np.roll(outer[:, 1], -1) - np.roll(outer[:, 0], -1) * outer[:, 1])
    return V, F if area < 0 else [f[::-1] for f in F]


def triangles(F):
    return np.array([(f[0], f[i], f[i + 1]) for f in F for i in range(1, len(f) - 1)], int)


def islands(n, T):
    """Which connected piece each triangle belongs to (pieces counted in the order of their first point)."""
    up = np.arange(n)

    def find(a):
        while up[a] != a:
            up[a] = up[up[a]]
            a = up[a]
        return a

    for a, b, c in T.tolist():
        a, b, c = find(a), find(b), find(c)
        low = min(a, b, c)
        up[a] = up[b] = up[c] = low
    root = np.array([find(a) for a in T[:, 0].tolist()])
    return np.unique(root, return_inverse=True)[1]


def saw(VF, at=1e-5, keep=None):
    """Closed bodies sawn along the plane y = at: what lies behind it (smaller y) with its cut faces closed: (V, F, slots), slot 1 a cut face.
    Bodies that touch would share the plane, so each one's cut stands a few hundredths of a millimetre off the last one's."""
    V, T = np.asarray(VF[0], float), triangles(VF[1])
    which = islands(len(V), T)
    out, slots, k = [], [], 0
    for i in range(which.max() + 1):
        t = T[which == i]
        used, t = np.unique(t, return_inverse=True)
        P, t = V[used], t.reshape(-1, 3)
        if keep is not None and not keep(P):
            continue
        if P[:, 1].min() >= at:
            continue
        if P[:, 1].max() > at:
            P, t = TK.cut(P, t, lambda q: q[:, 1] - at)[0]
            E = TK.rim(t, len(P))
            after, loops = dict(E.tolist()), []
            while after:
                a, b = next(iter(after.items()))
                loop = [a]
                while b != a:
                    loop.append(b)
                    b = after.pop(b)
                after.pop(a, None)
                loops.append(loop[::-1])
            out.append((P, [tuple(f) for f in t]))
            slots += [0] * len(t)
            for loop in loops:
                out.append((P[loop] * (1, 0, 1) + (0, at + 3e-5 * (k % 12), 0), [tuple(range(len(loop)))]))
                slots.append(1)
            k += 1
        else:
            out.append((P, [tuple(f) for f in t]))
            slots += [0] * len(t)
    return (*merged(*out), slots)


def pieces(VF, keep):
    """The connected bodies of a mesh whose points satisfy keep(points)."""
    V, F = np.asarray(VF[0], float), [tuple(f) for f in VF[1]]
    T = triangles(F)
    which = islands(len(V), T)
    first = np.cumsum([0] + [len(f) - 2 for f in F[:-1]])
    of = which[first]
    good = {i for i in range(which.max() + 1) if keep(V[np.unique(T[which == i])])}
    F = [f for f, w in zip(F, of) if w in good]
    used = sorted({i for f in F for i in f})
    at = {i: k for k, i in enumerate(used)}
    return V[used], [tuple(at[i] for i in f) for f in F]


def fastener(d, length, at, axis="z", sign=1, washer=True, detail=0.25):
    """A hexagon bolt of the shared package at its real size: its head (on a washer) stands at `at` and rises along sign * axis."""
    head = DG.hex_bolt(d, length, thread="rings" if length else "none", detail=detail, axis=axis)
    t = 0.12 * d if washer else 0.0
    k = "xyz".index(axis)
    lift = np.zeros(3)
    lift[k] = t
    parts = [moved(head, lift)]
    if washer:
        parts.append(DG.washer(1.06 * d, 2.0 * d, t, detail=detail, axis=axis))
    m = merged(*parts)
    m = flipped(m, k) if sign < 0 else m
    return real(m, at)


# ---------------------------------------------------------------- the lift axle (its own frame, wheels down)


def beam_outlines(least=0.004):
    """The beam's two arms in the (y, z) plane: the long one back to the axle, the short nose in front of the pivot. Every corner is rounded by its
    own radius, or by `least` where that is more (an outline that is moved inward needs corners at least as round as it is moved)."""
    y, z = PIVOT
    long = [(y - 0.050, z + 0.070), (0.90, 0.587, 0.10), (0.62, 0.548, 0.2), (0.30, 0.492, 0.1), (0.165, SEAT_Z, 0.03), (-0.150, SEAT_Z, 0.012), (-0.155, 0.335, 0.03), (-0.070, 0.300, 0.05),
            (0.080, 0.300, 0.05), (0.27, 0.338, 0.1), (0.62, 0.402, 0.2), (0.90, 0.444, 0.1), (y - 0.050, z - 0.070)]
    nose = [(y + 0.050, z - 0.070), (1.27, 0.470, 0.05), (NOSE_Y + 0.115, 0.500, 0.02), (NOSE_Y + 0.115, NOSE_Z, 0.008), (NOSE_Y - 0.110, NOSE_Z, 0.03), (1.205, 0.572, 0.05), (y + 0.050, z + 0.070)]
    return [rounded([(*q[:2], max(least, q[2] if len(q) > 2 else 0.0)) for q in p], least, 7)[::-1] for p in (long, nose)]


def beam():
    """One I-section casting: a rim round a web in both arms, and the bored boss the pivot goes through."""
    out = []
    for P, Q in zip(beam_outlines(), beam_outlines(0.018)):
        out += [frame_plate(P, inset(Q, 0.015), -BEAM_HALF, BEAM_HALF), prism(inset(Q, 0.010), 0, -0.012, 0.012)]
    y, z = PIVOT
    out.append(lathe([(0.0402, -BEAM_HALF - 0.001), (0.080, -BEAM_HALF - 0.001), (0.086, -BEAM_HALF + 0.006), (0.086, BEAM_HALF - 0.006), (0.080, BEAM_HALF + 0.001), (0.0402, BEAM_HALF + 0.001)], 64, 0, (0, y, z)))
    out.append(lathe([(0.0637, -0.050), (0.080, -0.050), (0.084, -0.044), (0.084, 0.044), (0.080, 0.050), (0.0637, 0.050)], 64, 0, (0, 0, DROP_Z)))  # the boss the axle is welded into (its top stays under the spring's seat)
    for a in (0.36, 0.72):  # stiffening ribs across the web
        out.append(box((-BEAM_HALF + 0.004, a - 0.006, 0.36 + 0.10 * a), (BEAM_HALF - 0.004, a + 0.006, 0.478 + 0.095 * a)))
    return moved(merged(*out), (BEAM_X, 0, 0))


DROP_Z = 0.385  # the axle's middle runs this high: it hangs below the wheels' middle, so that it clears the frame when it is up


def bushing():
    y, z = PIVOT
    out = [lathe([(0.0242, -0.0422), (0.0400, -0.0422), (0.0400, 0.0422), (0.0242, 0.0422)], 48, 0, (BEAM_X, y, z))]
    for s in (-1, 1):  # the thrust washers the boss turns between
        a, b = sorted((BEAM_X + s * 0.0432, BEAM_X + s * 0.0461))
        out.append(lathe([(0.0246, a), (0.070, a), (0.070, b), (0.0246, b)], 48, 0, (0, y, z)))
    return merged(*out)


def pivot():
    """The pivot bolt through both plates: head outside, sleeve, washers, nut inside."""
    y, z = PIVOT
    x0, x1 = BEAM_X - 0.0585, BEAM_X + 0.0585
    head = real(merged(moved(DG.hex_bolt(30, 146, thread="rings", detail=0.5, axis="x"), (5.2, 0, 0)), DG.washer(31, 66, 5.0, axis="x")), (x1, y, z))
    nut = real(merged(moved(DG.hex_nut(30, detail=0.5, axis="x"), (5.2, 0, 0)), DG.washer(31, 66, 5.0, axis="x")))
    sleeve = lathe([(0.0152, -0.0461), (0.0240, -0.0461), (0.0240, 0.0461), (0.0152, 0.0461)], 40, 0, (BEAM_X, y, z))
    return merged(head, moved(flipped(nut), (x0, y, z)), sleeve)


def hanger():
    """The bracket under the rail that carries the pivot: two plates, a head plate, a web between them above the beam."""
    y, z = PIVOT
    side = [(y - 0.185, RAIL[0] - 0.0142), (y - 0.175, 0.735), (y - 0.070, z + 0.01), *arc((y, z), 0.070, 180, 360, 15), (y + 0.070, z + 0.01), (y + 0.175, 0.735), (y + 0.185, RAIL[0] - 0.0142)]
    out = [prism(side, 0, *sorted((BEAM_X + s * 0.0463, BEAM_X + s * 0.0583))) for s in (-1, 1)]
    out.append(box((BEAM_X - 0.072, y - 0.200, RAIL[0] - 0.0144), (BEAM_X + 0.058, y + 0.200, RAIL[0] - TINY)))
    out.append(box((BEAM_X - 0.0465, y - 0.006, z + 0.140), (BEAM_X + 0.0465, y + 0.006, RAIL[0] - 0.0140)))
    return merged(*out)


def hanger_bolts():
    y = PIVOT[0]
    return merged(*[fastener(16, 0, (BEAM_X + dx, y + dy, RAIL[0] - 0.0146), "z", -1) for dx in (-0.055, 0.041) for dy in (-0.182, 0.182)])


def axle():
    """A dropped tube between the beams, cranked up to the spindles outside the ride springs, with the plates that shut the brake drums."""
    half = [(0.0, DROP_Z), (0.560, DROP_Z), (0.632, AXLE_Z), (0.68, AXLE_Z)]
    path = [(-x, 0.0, z) for x, z in half[:0:-1]] + [(x, 0.0, z) for x, z in half]
    out = [tube(bend(path, 0.07, 8), 0.0635, 40)]
    for s in (-1, 1):
        spindle = [(0.060, 0.640), (0.060, 0.786), (0.046, 0.800), (0.046, 0.890), (0.034, 0.925), (0.034, 1.008), (0.0275, 1.010), (0.0275, 1.046), (0.024, 1.050)]
        out.append(turned([(r, s * x) for r, x in spindle][::s], 40, (0, 0, AXLE_Z), 0))
        plate = lathe([(0.058, s * 0.775), (0.214, s * 0.775), (0.214, s * 0.7805), (0.058, s * 0.7805)][::s], 72, 0, (0, 0, AXLE_Z))
        out.append(plate)
        out.append(tube([(s * 0.590, -0.115, AXLE_Z - 0.09), (s * 0.7745, -0.115, AXLE_Z - 0.09)], 0.030, 20))  # the tube of the brake's cam
    return merged(*out)


def axle_nut():
    return merged(*[real(m, (s * 1.016, 0, AXLE_Z)) for s in (-1, 1) for m in [DG.hex_nut(54, detail=0.5, axis="x") if s > 0 else flipped(DG.hex_nut(54, detail=0.5, axis="x"))]])


def drums():
    """The lift axle's cast drum, bolted to the back of the hub's flange, right behind the wheel's one disc (the right-hand one, about the hub)."""
    return moved(TG.drum(), (-0.1644, 0, 0))


def spring_plates(kind):
    """(top, seat) of one spring on the right-hand side: the upper plate under the frame or its bracket, the lower one on the beam."""
    y, r = (0.0, RIDE["neck"]) if kind == "ride" else (NOSE_Y, LIFT["neck"])
    z1, t = (RAIL[0] - TINY, RIDE_T) if kind == "ride" else (LIFT_TOP + TOP_T, TOP_T)
    z0 = SEAT_Z + TINY if kind == "ride" else NOSE_Z + TINY
    top = turned([(r + 0.006, z1 - t), (r + 0.013, z1 - t + 0.003), (r + 0.013, z1 - 0.006), (r + 0.004, z1)], 72, (BEAM_X, y, 0), 2)
    stub = [(0.013, 0.0), (0.013, 0.034), (0.0105, 0.036), (0.0105, 0.044)]  # where its air line is screwed on: the ride spring's points forward under the rail, the lift spring's outward
    port = [turned(stub, 20, (BEAM_X, y + r + 0.005, RIDE_PORT), 1) if kind == "ride" else turned(stub, 20, (BEAM_X + r + 0.005, y, z1 - t / 2), 0)]
    seat = turned([(r + 0.004, z0), (r + 0.013, z0 + 0.003), (r + 0.013, z0 + SEAT_T - 0.003), (r + 0.006, z0 + SEAT_T)], 72, (BEAM_X, y, 0), 2)
    return merged(top, *port), seat


def lift_bracket():
    """The box that brings the lift spring's upper plate down from the rail."""
    x0, x1, y0, y1, z0 = BEAM_X - 0.060, BEAM_X + 0.036, NOSE_Y - 0.075, NOSE_Y + 0.075, LIFT_TOP + TOP_T + TINY
    out = [box((x0, y0, z0), (x1, y1, z0 + 0.012)), box((x0, y0, RAIL[0] - 0.0122), (x1, y1, RAIL[0] - TINY))]
    out += [box((x0, a, z0 + 0.012), (x1, a + 0.008, RAIL[0] - 0.0122)) for a in (y0 + 0.012, y1 - 0.020)]
    out.append(box((x0 + 0.040, y0 + 0.020, z0 + 0.012), (x0 + 0.048, y1 - 0.020, RAIL[0] - 0.0122)))
    return merged(*out)


def _bulge(chord, length, power):
    """How far a rubber lobe of a set length stands out when its two ends are `chord` apart: half a superellipse with that much way along it."""
    u = np.linspace(-1, 1, 81)
    shape = (1 - np.abs(u) ** power) ** (1 / power)
    lo, hi = 0.0, length
    for _ in range(40):
        e = (lo + hi) / 2
        way = np.hypot(np.diff(u) * chord / 2, np.diff(shape) * e).sum()
        lo, hi = (e, hi) if way < length else (lo, e)
    return (lo + hi) / 2


LOBE_ROWS, LOBE_COLS = 17, 96


def bellows(kind, turned_up, fill):
    """One spring's rubber (right-hand side, the axle's frame) between its two plates, with the beam turned up by `turned_up` radians and the
    spring filled 0..1. The lobes are moulded: their rubber keeps its length, so pressed together they stand out and drawn apart they go slim, and they
    stay lobes without air. Then the skin hangs: every lobe sags on the band under it, sinks in and gathers in creases. Returns (V, F, rings):
    rings, the (y, z, tilt, radius) of the bands between the lobes."""
    K = RIDE if kind == "ride" else LIFT
    y0 = 0.0 if kind == "ride" else NOSE_Y
    low = turned_point(y0, (SEAT_Z if kind == "ride" else NOSE_Z) + TINY + SEAT_T + TINY, turned_up)
    high = (y0, (RAIL[0] - TINY - RIDE_T if kind == "ride" else LIFT_TOP) - TINY)
    n, neck = K["lobes"], K["neck"]
    a0 = -turned_up
    chord = math.dist(low, high) / n
    power = 2.0 + 2.6 * max(0.0, min(1.0, (0.085 - chord) / 0.055))
    drawn = max(0.0, min(1.0, (chord - 0.040) / 0.050))  # 0 pressed flat, 1 at its running height: only there is there room to sag
    empty = 1.0 - fill
    limp = 1.0 - empty * ((0.08 + 0.20 * drawn) if kind == "ride" else (0.58 - 0.50 * max(0.0, min(1.0, (0.095 - chord) / 0.060))))
    out = _bulge(chord, K["arc"], power) * limp
    # the middle line leaves each plate square to it
    d = math.dist(low, high)
    p0, p3 = np.array(low), np.array(high)
    p1 = p0 + 0.36 * d * np.array([-math.sin(a0), math.cos(a0)])
    p2 = p3 - 0.36 * d * np.array([0.0, 1.0])
    phi = np.linspace(0, 2 * math.pi, LOBE_COLS, endpoint=False)
    rows, rings = [], []
    for i in range(n):
        for j in range(LOBE_ROWS):
            if j == LOBE_ROWS - 1 and i < n - 1:
                continue
            u = -math.cos(math.pi * j / (LOBE_ROWS - 1))
            s = (i + (u + 1) / 2) / n
            c = (1 - s) ** 3 * p0 + 3 * s * (1 - s) ** 2 * p1 + 3 * s * s * (1 - s) * p2 + s**3 * p3
            tilt = a0 * (1 - s) ** 1.0
            stands = max(0.0, 1 - abs(u) ** power) ** (1 / power)
            # creases: broad ones that wander from lobe to lobe, deepest where the skin stands out most
            crease = (0.5 + 0.5 * np.cos(7 * phi + 2.1 * i + 0.9 * np.sin(2 * phi + i))) ** 2 + 0.45 * (0.5 + 0.5 * np.cos(17 * phi - 1.3 * i + 1.7 * np.sin(3 * phi)))
            fold = empty * (0.0050 + 0.0045 * drawn) * stands * crease
            sag = empty * drawn * 0.24 * chord * stands * (0.80 + 0.20 * np.cos(3 * phi + 1.1 * i))  # (down along the middle line)
            q = neck + out * stands - fold
            x, f = q * np.cos(phi), q * np.sin(phi)
            rows.append(np.stack([BEAM_X + x, c[0] + f * math.cos(tilt) + sag * math.sin(tilt), c[1] + f * math.sin(tilt) - sag * math.cos(tilt)], 1))
            if j == 0 and i > 0:
                rings.append((c[0], c[1], tilt, neck))
    m = len(rows)
    F = [(i * LOBE_COLS + k, i * LOBE_COLS + (k + 1) % LOBE_COLS, (i + 1) * LOBE_COLS + (k + 1) % LOBE_COLS, (i + 1) * LOBE_COLS + k) for i in range(m - 1) for k in range(LOBE_COLS)]
    F += [tuple(range(LOBE_COLS))[::-1], tuple(range((m - 1) * LOBE_COLS, m * LOBE_COLS))]
    return np.concatenate(rows), F, rings


def hoops(rings, r=0.0062):
    """The bands that hold the rubber in between two lobes: wound cord under the same black rubber, not bare steel."""
    out, a = [], np.linspace(0, 2 * math.pi, 73)[:-1]
    b = np.linspace(0, 2 * math.pi, 11)[:-1]
    for y, z, tilt, neck in rings:
        P = np.array([[((neck + 0.002 + r * math.cos(q)) * math.cos(p), (neck + 0.002 + r * math.cos(q)) * math.sin(p), r * math.sin(q)) for q in b] for p in a])
        V = P.reshape(-1, 3) @ rot("x", tilt).T + (BEAM_X, y, z)
        n, m = len(a), len(b)
        out.append((V, [(i * m + j, ((i + 1) % n) * m + j, ((i + 1) % n) * m + (j + 1) % m, i * m + (j + 1) % m) for i in range(n) for j in range(m)]))
    return merged(*out)


def turned_point(y, z, a):
    """A point of the beam (y, z) once it has turned up by a radians on its pivot."""
    dy, dz = y - PIVOT[0], z - PIVOT[1]
    return PIVOT[0] + dy * math.cos(a) + dz * math.sin(a), PIVOT[1] - dy * math.sin(a) + dz * math.cos(a)


# ---------------------------------------------------------------- the valve: a block sawn along its bore, on the near rail

VALVE_Y, VALVE_Z = 0.585, 0.930  # the bore's middle (the axle's frame)
VALVE_HALF, BORE_HALF = 0.135, 0.123
FACE_X, FLOOR_X, BACK_X = -0.480, -0.4535, -0.4402  # the sawn face, the channels' floor, the rail's side
PORT = 0.0475  # between two ports along the bore
PORTS = {"exhaust ride": (-2 * PORT, 1), "ride": (-PORT, -1), "supply": (0.0, 1), "lift": (PORT, -1), "exhaust lift": (2 * PORT, 1)}  # (along the bore, up or down)
SPOOL = (-1.5 * PORT, 0.5 * PORT)  # the two lands' middles with the ride springs fed; + PORT with the lift springs fed
CHANNEL = 0.0105


def valve():
    """The block round its channels: a floor, and between the channels the metal the saw has left (its faces are the sawn ones)."""
    y, z = VALVE_Y, VALVE_Z
    h, top, low = 0.0240, z + 0.076, z - 0.086
    out = [box((FLOOR_X - 1e-4, y - VALVE_HALF, low), (BACK_X, y + VALVE_HALF, top))]

    def block(y0, y1, z0, z1):
        out.append(box((FACE_X, y + y0, z0), (FLOOR_X, y + y1, z1)))

    for side, (z0, z1) in ((1, (z + h, top)), (-1, (low, z - h))):
        at = sorted(p for p, up in PORTS.values() if up == side)
        edges = [-VALVE_HALF, *[e for p in at for e in (p - CHANNEL, p + CHANNEL)], VALVE_HALF]
        for a, b in zip(edges[::2], edges[1::2]):
            block(a, b, z0, z1)
    block(-VALVE_HALF, -BORE_HALF, z - h, z + h)
    block(BORE_HALF, VALVE_HALF, z - h, z + h)
    return merged(*out)


def spool():
    """Two sealing lands and two end lands on a stem (at its place with the ride springs fed: along the bore, about its middle)."""
    r, n = 0.0236, 0.0095
    lands = [(SPOOL[0], 0.0105), (SPOOL[1], 0.0105)]
    prof = [(n, -0.108)]
    for c, h in lands:
        prof += [(n, c - h), (r - 0.0015, c - h), (r, c - h + 0.0015), (r, c - 0.003), (r - 0.0025, c - 0.003), (r - 0.0025, c + 0.003), (r, c + 0.003), (r, c + h - 0.0015), (r - 0.0015, c + h), (n, c + h)]
    prof += [(n, 0.060)]
    return turned(prof, 48, (0, 0, 0), 1)


def spool_rings():
    return merged(*[lathe([(0.0212, c - 0.0028), (0.0238, c - 0.0020), (0.0238, c + 0.0020), (0.0212, c + 0.0028)], 48, 1) for c in SPOOL])


def fittings():
    """Hexagon unions at the block's five ports, and two sintered silencers on the exhausts."""
    out = []
    for name, (p, up) in PORTS.items():
        x, z = (FACE_X + FLOOR_X) / 2 + 0.006, VALVE_Z + (0.0762 if up > 0 else -0.0862)
        union = merged(DG.hex_nut(16, thread="none", detail=0.5), moved(turned([(6.0, 13.0), (6.0, 24.0), (5.0, 25.0)], 24), (0, 0, 0)))
        out.append(real(union if up > 0 else flipped(union, 2), (x, VALVE_Y + p, z)))
        if "exhaust" in name:
            out.append(turned([(0.0085, 0.0245), (0.0105, 0.027), (0.0105, 0.050), (0.0075, 0.056)], 28, (x, VALVE_Y + p, z), 2))
    return merged(*out)


def valve_bolts():
    return merged(*[fastener(8, 0, (FACE_X - 1e-4, VALVE_Y + s * 0.129 - s * 0.012, VALVE_Z + z), "x", -1, detail=0.5) for s in (-1, 1) for z in (-0.070, 0.060)])


HOSE_D = 17.0  # mm


def hose_ways() -> dict:
    """The air lines' middle lines on the near (left) side, millimetres in the axle's frame: valve to ride spring, valve to lift spring, and
    the supply that comes along the rail from the front."""
    x, z0, z1 = (FACE_X + FLOOR_X) / 2 + 0.006, VALVE_Z - 0.0862 - 0.0255, VALVE_Z + 0.0762 + 0.0255
    ride = (-BEAM_X, RIDE["neck"] + 0.005 + 0.046, RIDE_PORT)
    lift = (-(BEAM_X + LIFT["neck"] + 0.005 + 0.046), NOSE_Y, LIFT_TOP + TOP_T / 2)
    P = VALVE_Y
    ways = {
        "ride": [(x, P - PORT, z0), (x - 0.001, P - PORT - 0.006, z0 - 0.022), (x - 0.001, P - PORT - 0.050, RIDE_PORT + 0.002), (x + 0.022, P - PORT - 0.130, RIDE_PORT - 0.001), (ride[0] - 0.006, 0.315, RIDE_PORT - 0.001), (ride[0], 0.235, RIDE_PORT), (ride[0], 0.180, RIDE_PORT), ride],
        "lift": [(x, P + PORT, z0), (x - 0.004, P + PORT + 0.004, z0 - 0.022), (x - 0.050, P + PORT + 0.12, z0 - 0.050), (x - 0.062, 1.02, 0.742), (lift[0] - 0.055, 1.25, 0.700), (lift[0] - 0.050, NOSE_Y - 0.050, lift[2]), (lift[0] - 0.022, NOSE_Y - 0.004, lift[2]), lift],
        "supply": [(x, P, z1), (x - 0.002, P + 0.004, z1 + 0.030), (x - 0.006, P + 0.09, RAIL[1] + 0.062), (x + 0.010, P + 0.32, RAIL[1] + 0.050), (x + 0.030, 1.9, RAIL[1] + 0.030), (x + 0.030, 3.2, RAIL[1] + 0.030), (x + 0.030, NOSE_CUT - 0.10, RAIL[1] + 0.030)],
    }
    return {k: np.array(v) * 1000.0 for k, v in ways.items()}


def air_ways() -> dict:
    """The ways the air's arrows run (metres, the axle's frame), just off the metal toward the lens: "fill" from the supply through the valve
    to the lift spring, "vent" from the ride spring through the valve and out."""
    h = {k: DG.hose_path(v, 12.0) * MM for k, v in hose_ways().items()}
    x, off = (FACE_X + FLOOR_X) / 2, np.array([-0.030, 0.0, 0.0])
    P, z = VALVE_Y, VALVE_Z
    in_block = lambda a, b: [np.array([FACE_X - 0.018, P + p, z + dz]) for p, dz in (a, b)]  # noqa: E731
    up = [np.array([FACE_X - 0.018, P, z + 0.17]), *in_block((0.0, 0.10), (0.0, 0.0)), *in_block((PORT, 0.0), (PORT, -0.10))]
    fill = np.concatenate([np.array(up), h["lift"][3:] + off])
    out = [*in_block((-PORT, -0.10), (-PORT, 0.0)), *in_block((-2 * PORT, 0.0), (-2 * PORT, 0.10)), np.array([FACE_X - 0.018, P - 2 * PORT, z + 0.27])]
    under = h["ride"][:3:-1] + off  # (the hose runs under the rail: its arrows run in front of the rail's side)
    under[:, 0] = np.minimum(under[:, 0], FACE_X + 0.006)
    vent = np.concatenate([under, np.array(out)])
    return {"fill": fill, "vent": vent, "x": x}


# ---------------------------------------------------------------- the wheels


@functools.lru_cache(maxsize=None)
def tyre_shell():
    """EP.74's tyre with an inside: the same outer skin, 10-30 mm of carcass, two beads."""
    V, _ = TG.tyre()
    n = 216
    m = len(V) // n - 2
    P = np.asarray(V[: m * n]).reshape(m, n, 3)
    inner = [(0.098, 0.2925), (0.088, 0.300), (0.092, 0.318), (0.108, 0.350), (0.1225, 0.386), (0.1240, 0.415), (0.1185, 0.452), (0.1050, 0.474), (0.080, 0.4860), (0.040, 0.4915)]
    loop = inner + [(0.0, 0.4925)] + [(-x, r) for x, r in inner[::-1]]
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    Q = np.stack([np.stack([np.full(n, x), r * np.cos(a), r * np.sin(a)], 1) for x, r in loop])
    G = np.concatenate([P, Q])
    k = len(G)
    F = [(i * n + j, i * n + (j + 1) % n, ((i + 1) % k) * n + (j + 1) % n, ((i + 1) % k) * n + j) for i in range(k) for j in range(n)]
    return G.reshape(-1, 3), F


@functools.lru_cache(maxsize=None)
def whole_wheel():
    """{piece: mesh} of a drive axle's right-hand dual about its hub: EP.74's tyres and polished discs, its nuts, the drum behind them."""
    W = TG.wheel_pieces(True)
    return {"tyre": W["tyre"], "rim": W["rim"], "nuts": W["nuts"], "drum": moved(TG.drum(), (-0.2825, 0, 0))}


@functools.lru_cache(maxsize=None)
def single_wheel():
    """{piece: mesh} of the lift axle's right-hand wheel about its hub. One tyre a side: at 13,500 lb Hendrickson allows single wheels only, "dished IN" (H819,
    pages 52 and 53). So one 11R22.5 on a polished disc whose deep side faces out, its nuts, and the drum right behind it."""
    return {"tyre": TG.tyre(), "rim": TG.rim(True), "nuts": TG.lug_nuts(True), "drum": drums()}


def hub_loop():
    """The hub in section (radius, along the axle from the wheel's middle plane): its pilot through the disc, the flange behind it, the barrel over the two bearings.
    The drum sits flat on the back of the flange, round its neck."""
    return [(0.0860, -0.1015), (0.0860, -0.1221), (0.1620, -0.1223), (0.1620, -0.1442), (0.0795, -0.1442), (0.0780, -0.2100), (0.0780, -0.2820),
            (0.0627, -0.2820), (0.0627, -0.2480), (0.0560, -0.2475), (0.0560, -0.1375), (0.0552, -0.1370), (0.0552, -0.1015)]


def bearings():
    """The hub's two tapered roller bearings on the spindle."""
    inner = DG.roller_bearing(92.4, 125.0, 30.0, 22, "tapered", axis="x", detail=0.5)
    outer = flipped(DG.roller_bearing(68.4, 110.0, 30.0, 18, "tapered", axis="x", detail=0.5))
    return merged(real(inner, (-0.2645, 0, 0)), real(outer, (-0.1185, 0, 0)))


def hub_cap():
    return lathe([(0.0550, -0.1010), (0.0840, -0.1010), (0.0840, -0.0880), (0.0720, -0.0860), (0.0680, -0.0420), (0.0560, -0.0300), (0.0, -0.0270), (0.0, -0.0310), (0.0540, -0.0340), (0.0640, -0.0450), (0.0680, -0.0880), (0.0550, -0.0890)], 64, 0)


PHASE = 18.0  # degrees the sawn wheel is turned, so that the saw passes between two hand holes and through two nuts


@functools.lru_cache(maxsize=None)
def sawn_wheel():
    """The near wheel sawn upright through its middle, the front half gone: {piece: (V, F, slots)}, slot 1 a sawn face. Right-hand side."""
    on = lambda VF: turn(VF, "x", PHASE)  # noqa: E731
    wheel = pieces(TG.rim(True), lambda P: np.hypot(P[:, 1], P[:, 2]).max() > 0.2)  # the barrel and the disc (the hub is drawn in full below)
    return {"tyre": saw(on(tyre_shell())), "rim": saw(on(wheel)), "hub": saw(lathe(hub_loop(), 96, 0)), "bearings": saw(bearings()),
            "cap": saw(hub_cap()), "drum": saw(drums()), "nuts": saw(on(TG.lug_nuts(True)))}


def tyre_steel():
    """What a radial tyre has inside, on the sawn face: two belts under the tread, a bundle of wire in each bead (thin plates on the cut)."""
    out = []
    for s in (1, -1):
        for r, half in ((0.5005, 0.082), (0.4960, 0.092)):
            xs = np.linspace(-half, half, 15)
            top = [(x, s * (r - 0.0042 * (x / 0.1) ** 2)) for x in xs]
            low = [(x, z - s * 0.0017) for x, z in top[::-1]]
            P = top + low
            out.append(prism(P if s > 0 else P[::-1], 1, 0.0008, 0.0013))
        for b in (-0.1005, 0.1005):
            out.append(prism([(b + 0.0072 * math.cos(q), s * 0.3060 + 0.0072 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 13)[:-1]], 1, 0.0008, 0.0014))
    return merged(*out)


# ---------------------------------------------------------------- the frame, the drive tandem and the ground of the cutaway


def rails(y0, y1, truck=False):
    """The two frame rails with their cross-members (the axle's frame, or the truck's)."""
    d = YL if truck else 0.0
    out = [channel(s * 0.44, y0, y1, *RAIL, s=-s) for s in (-1, 1)]
    for y in (-0.62, 0.52, 1.92, 2.83, 4.42):
        if y0 + 0.05 < y + d < y1 - 0.05:
            out.append(box((-0.4395, y + d - 0.035, 0.845), (0.4395, y + d + 0.035, 1.010)))
    return merged(*out)


def frame_cut():
    """The cutaway's piece of the frame: from the truck's tail to where it is sawn off in front of the drive tandem."""
    return rails(TAIL_Y, NOSE_CUT)


def spring_cups():
    """The cups on that frame that the drive springs push up into: where those springs are left out, so are their cups."""
    return merged(*(turned([(0.135, 0.79), (0.135, 0.93), (0.110, 0.945)], 32, (s * 0.46, y, 0)) for y in DRIVES for s in (-1, 1)))


def rail_bolts():
    """Bolts along the near rail's side: brackets, cross-members and the valve's plate are fixed there."""
    at = [(y + dy, z) for y in (-0.62, 0.52, 1.92, 2.83) for dy in (0.0,) for z in (0.875, 0.980)] + [(PIVOT[0] + dy, 0.845) for dy in (-0.15, 0.0, 0.15)] + [(NOSE_Y + dy, 0.845) for dy in (-0.05, 0.05)] + [(dy, 0.845) for dy in (-0.07, 0.07)]
    one = [fastener(16, 0, (0.4402, y, z), "x", 1) for y, z in at if abs(y - VALVE_Y) > 0.16 or z > 1.2]
    return both(merged(*one))


def _tractor(make, low=-3.0):
    return pieces(make(), lambda P: P[:, 1].min() > low)


@functools.lru_cache(maxsize=None)
def drive_axles():
    """EP.74's two drive axles (the axle's frame)."""
    V, F = pieces(TG.axles(), lambda P: -3.0 < P[:, 1].min() and P[:, 1].max() < 1.0)
    return V - (0, YL, 0), F


@functools.lru_cache(maxsize=None)
def drive_springs():
    V, F = pieces(TG.springs(), lambda P: -3.0 < P[:, 1].min() and P[:, 1].max() < 1.0)
    return V - (0, YL, 0), F


@functools.lru_cache(maxsize=None)
def steer_axle():
    return merged(pieces(TG.axles(), lambda P: P[:, 1].min() > 3.0), pieces(TG.springs(), lambda P: P[:, 1].min() > 3.0))


SLAB = (-1.72, 1.72, -1.30, 4.86, -0.110)


def slab():
    """The sawn piece of road the cutaway stands on."""
    x0, x1, y0, y1, z = SLAB
    return box((x0, y0, z + TINY), (x1, y1, 0.0))


def stand():
    """Two trestles under the frame's sawn front end (the axle's frame)."""
    out = []
    for s in (-1, 1):
        x, y = s * 0.4025, NOSE_CUT - 0.16
        out += [box((x - 0.045, y - 0.045, 0.012), (x + 0.045, y + 0.045, RAIL[0] - 0.0122)), box((x - 0.10, y - 0.10, TINY), (x + 0.10, y + 0.10, 0.0125)), box((x - 0.07, y - 0.09, RAIL[0] - 0.0125), (x + 0.07, y + 0.09, RAIL[0] - TINY))]
    out.append(box((-0.36, NOSE_CUT - 0.19, 0.30), (0.36, NOSE_CUT - 0.13, 0.36)))
    return merged(*out)


# ---------------------------------------------------------------- the truck behind the cab (the truck's frame)

BODY = (-5.02, 0.06)  # the container, rear and front
FLOOR_Z, WALL_Z, WALL_X = 1.362, 2.36, 1.200


def truck_frame():
    """The long frame of the roll-off truck: rails to the tail, and from EP.74's frame the horns, spring hangers and cups."""
    V, F = TG.tractor_frame()
    keep = pieces((V, F), lambda P: len(P) != 16 and not (P[:, 0].min() < -0.4 and P[:, 0].max() > 0.4))
    V, F = rails(YL + TAIL_Y, 4.62, True)
    cross = [box((-0.4395, y - 0.035, 0.845), (0.4395, y + 0.035, 1.010)) for y in (2.4, 3.4, 4.45)]
    return merged((V, F), keep, *cross)


def hoist():
    """The tilt frame on the rails, its rear rollers and the hook's mast behind the cab."""
    out = [box(*np.sort([(s * 0.315, BODY[0] + 0.05, RAIL[1] + TINY), (s * 0.425, 0.20, RAIL[1] + 0.150)], axis=0)) for s in (-1, 1)]
    out += [box((-0.32, y - 0.04, RAIL[1] + 0.02), (0.32, y + 0.04, RAIL[1] + 0.12)) for y in (-4.6, -3.2, -1.8, -0.4)]
    out.append(tube([(-0.56, BODY[0] + 0.10, RAIL[1] + 0.075), (0.56, BODY[0] + 0.10, RAIL[1] + 0.075)], 0.052, 24))
    out += [box((-0.07, 0.10, RAIL[1] + 0.02), (0.07, 0.24, 2.05)), box((-0.05, BODY[1] - 0.003, 1.93), (0.05, 0.23, 2.02))]  # (the hook holds the box's front sheet and stops in it)
    return merged(*out)


def container():
    """An open roll-off box: long sills, floor on cross ribs, ribbed walls with a square rail, two rear doors. (V, F, slots), slot 1 what the road sees of it."""
    y0, y1 = BODY
    out = [box(*np.sort([(s * 0.300, y0 + 0.03, RAIL[1] + 0.150 + TINY), (s * 0.440, y1 - 0.05, FLOOR_Z - 0.050)], axis=0)) for s in (-1, 1)]
    ys = np.linspace(y0 + 0.12, y1 - 0.12, 9)
    out += [box((-WALL_X, y - 0.030, FLOOR_Z - 0.052), (WALL_X, y + 0.030, FLOOR_Z + 0.001)) for y in ys]
    out.append(box((-WALL_X, y0 + 0.02, FLOOR_Z), (WALL_X, y1 - 0.004, FLOOR_Z + 0.006)))
    for s in (-1, 1):
        out.append(box(*np.sort([(s * WALL_X, y0, FLOOR_Z - 0.05), (s * (WALL_X + 0.005), y1, WALL_Z)], axis=0)))
        out.append(box(*np.sort([(s * (WALL_X - 0.020), y0 + 0.002, WALL_Z - 0.030), (s * (WALL_X + 0.052), y1, WALL_Z + 0.050)], axis=0)))
        out.append(box(*np.sort([(s * (WALL_X + 0.002), y0 + 0.002, FLOOR_Z - 0.055), (s * (WALL_X + 0.045), y1, FLOOR_Z + 0.045)], axis=0)))
        for y in ys:
            rib = [(WALL_X + 0.004, y - 0.050), (WALL_X + 0.043, y - 0.030), (WALL_X + 0.043, y + 0.030), (WALL_X + 0.004, y + 0.050)]
            m = prism(rib, 2, FLOOR_Z + 0.02, WALL_Z - 0.02)
            out.append(m if s > 0 else flipped(m))
    out.append(box((-WALL_X, y1 - 0.005, FLOOR_Z - 0.05), (WALL_X, y1, WALL_Z + 0.02)))
    out += [box((x - 0.03, y1 - 0.001, FLOOR_Z), (x + 0.03, y1 + 0.035, WALL_Z)) for x in (-0.80, 0.80)]
    # the rear: a post at each corner and in the middle, two door leaves with their frames
    out += [box((x - 0.045, y0 - 0.010, FLOOR_Z - 0.0565), (x + 0.045, y0 + 0.075, WALL_Z + 0.0515)) for x in (-WALL_X + 0.005, WALL_X - 0.005)]
    out.append(box((-WALL_X, y0 + 0.01, FLOOR_Z - 0.055), (WALL_X, y0 + 0.06, FLOOR_Z + 0.02)))
    for a, b in ((-1.145, -0.012), (0.012, 1.145)):
        out.append(box((a, y0 + 0.012, FLOOR_Z + 0.030), (b, y0 + 0.018, WALL_Z + 0.02)))
        out += [box((a, y0 - 0.018, z - 0.032), (b, y0 + 0.014, z + 0.032)) for z in (FLOOR_Z + 0.075, (FLOOR_Z + WALL_Z) / 2, WALL_Z - 0.018)]
        out += [box((x - 0.030, y0 - 0.016, FLOOR_Z + 0.05), (x + 0.030, y0 + 0.014, WALL_Z)) for x in (a + 0.031, b - 0.031)]
    V, F = merged(*out)
    V = np.asarray(V, float)
    under = lambda f: V[list(f), 2].max() < FLOOR_Z + 0.005 and np.ptp(V[list(f), 2]) < 1e-6  # noqa: E731  (flat, and at the floor or lower)
    return V, F, [1 if under(f) else 0 for f in F]


def container_irons():
    """The doors' hinges, lock bars and handles."""
    y0, out = BODY[0], []
    for s in (-1, 1):
        for z in (FLOOR_Z + 0.16, (FLOOR_Z + WALL_Z) / 2 + 0.10, WALL_Z - 0.12):
            out.append(tube([(s * 1.172, y0 - 0.030, z - 0.055), (s * 1.172, y0 - 0.030, z + 0.055)], 0.017, 14))
            out.append(box(*np.sort([(s * 1.165, y0 - 0.034, z - 0.028), (s * 0.99, y0 - 0.0165, z + 0.028)], axis=0)))
        out.append(tube([(s * 0.13, y0 - 0.038, FLOOR_Z + 0.02), (s * 0.13, y0 - 0.038, WALL_Z + 0.03)], 0.015, 14))
        out += [box((s * 0.13 - 0.030, y0 - 0.056, z - 0.018), (s * 0.13 + 0.030, y0 - 0.0165, z + 0.018)) for z in (FLOOR_Z + 0.075, (FLOOR_Z + WALL_Z) / 2, WALL_Z - 0.018)]
        out.append(tube([(s * 0.13, y0 - 0.052, 1.72), (s * 0.44, y0 - 0.052, 1.72)], 0.010, 12))
    return merged(*out)


def lump(rng, points: int):
    """One broken piece of concrete about its own middle, across 2: a flattened, angular body (the hull of a few points), its faces outward."""
    P = rng.normal(size=(points, 3))
    P *= rng.uniform(0.80, 1.0, (points, 1)) / np.linalg.norm(P, axis=1, keepdims=True)
    P[:, 2] = np.clip(P[:, 2], -0.62, 0.62) + rng.uniform(-0.02, 0.02, points)  # (two nearly flat sides, as a slab breaks; no four corners in one plane)
    P *= np.array([1.0, rng.uniform(0.62, 0.95), rng.uniform(0.50, 0.85)])
    T = np.array(list(itertools.combinations(range(points), 3)))
    n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    side = np.einsum("tpk,tk->tp", P[None] - P[T[:, 0]][:, None], n)
    out, back = np.all(side <= 1e-9, 1), np.all(side >= -1e-9, 1)
    return P, [(i, j, k) if o else (i, k, j) for (i, j, k), o, b, a in zip(T.tolist(), out, back, np.linalg.norm(n, axis=1)) if (o or b) and a > 1e-9]


LUMPS = ((0.200, 0.150, 46, 15), (0.115, 0.078, 230, 12), (0.058, 0.038, 520, 9))  # broken concrete: greatest and least half size, how many, corners


@functools.lru_cache(maxsize=None)
def cargo():
    """A load of broken concrete and earth heaped over the walls: (V, F, slots), slot 0 the heap, slot 1 the pieces lying in it."""
    y0, y1, x1 = BODY[0] + 0.03, BODY[1] - 0.02, WALL_X - 0.012
    nx, ny = 34, 74
    X, Y = np.meshgrid(np.linspace(-x1, x1, nx), np.linspace(y0, y1, ny), indexing="ij")

    def heap(x, y):
        u, v = x / x1, (2 * y - y0 - y1) / (y1 - y0)
        mound = np.clip(1 - np.abs(u) ** 2.6, 0, 1) ** 0.8 * np.clip(1 - np.abs(v) ** 3.4, 0, 1) ** 0.8
        swell = 0.80 + 0.13 * np.cos(7 * v + 0.6) + 0.05 * np.sin(11 * v + 3.0 * u) + 0.04 * np.cos(5 * u - 9 * v)
        edge = np.minimum(1, np.minimum(1 - np.abs(u), 1 - np.abs(v)) * 9)
        return 2.24 + (0.05 + 0.70 * mound * swell) * edge

    V = np.concatenate([np.stack([X, Y, heap(X, Y)], -1).reshape(-1, 3), np.stack([X, Y, np.full_like(X, FLOOR_Z + 0.0062)], -1).reshape(-1, 3)])
    n, at, F = nx * ny, lambda i, j: i * ny + j, []
    for i in range(nx - 1):
        for j in range(ny - 1):
            q = (at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1))
            F += [q, tuple(k + n for k in q[::-1])]
    for i in range(nx - 1):
        F += [(at(i, 0), at(i, 0) + n, at(i + 1, 0) + n, at(i + 1, 0)), (at(i, ny - 1), at(i + 1, ny - 1), at(i + 1, ny - 1) + n, at(i, ny - 1) + n)]
    for j in range(ny - 1):
        F += [(at(0, j), at(0, j + 1), at(0, j + 1) + n, at(0, j) + n), (at(nx - 1, j), at(nx - 1, j) + n, at(nx - 1, j + 1) + n, at(nx - 1, j + 1))]
    rng, pieces, laid = np.random.default_rng(5), [(V, F)], []
    for most, least, count, corners in LUMPS:
        for _ in range(count):
            r = rng.uniform(least, most)
            wall = r + 0.035  # (clear of the rails' inner edge and the rear posts)
            for _ in range(30):  # (a free place: big pieces first, the small ones between them)
                x, y = rng.uniform(-x1 + wall, x1 - wall), rng.uniform(y0 + wall + 0.05, y1 - wall)
                if all((x - a) ** 2 + (y - b) ** 2 > (0.80 * (r + c)) ** 2 for a, b, c in laid):
                    break
            else:
                continue
            laid.append((x, y, r))
            P, T = lump(rng, corners)
            slope = [(heap(x + d, y + e) - heap(x - d, y - e)) / 0.08 for d, e in ((0.04, 0.0), (0.0, 0.04))]
            lie = rot("y", -math.atan(slope[0]) + rng.normal(0, 0.30)) @ rot("x", math.atan(slope[1]) + rng.normal(0, 0.30)) @ rot("z", rng.uniform(0, 2 * math.pi))
            pieces.append((P * r @ lie.T + np.array([x, y, heap(x, y) + 0.12 * r]), T))
    V, F = merged(*pieces)
    return V, F, [0 if max(f) < 2 * n else 1 for f in F]


def tail():
    """The plate across the frame's end with its two lamp boxes, and the flaps' hangers."""
    y = YL + TAIL_Y
    out = [box((-0.62, y - 0.0102, 0.815), (0.62, y - TINY, 1.040))]
    for s in (-1, 1):
        out.append(box(*np.sort([(s * 0.47, y - 0.075, 0.845), (s * 0.61, y - 0.010, 0.985)], axis=0)))
    return merged(*out)


def tail_lamps():
    y = YL + TAIL_Y
    return merged(*[turned([(0.050, -0.012), (0.050, -0.004), (0.040, 0.0)], 32, (s * 0.54, y - 0.0715, 0.915), 1) for s in (-1, 1)])


def mud_flaps():
    """Behind the drive tandem only: nothing hangs behind the lift wheels."""
    return TG.mud_flaps((TG.DRIVE_YS[1] - 0.603,), 0.80)


def flap_irons():
    y = TG.DRIVE_YS[1] - 0.603
    return merged(*[box(*np.sort([(s * 0.43, y - 0.030, 0.795), (s * 1.25, y - 0.0104, 0.835)], axis=0)) for s in (-1, 1)])


# ---------------------------------------------------------------- arrows and lines (diagram marks)


def arrow(high=1.0, shaft=0.36, head=1.0, long=0.42, t=0.10):
    """A flat arrow that points down, its tip at the origin, in the x-z plane (width `head`, height `high`)."""
    a, b = shaft / 2, head / 2
    P = [(0.0, 0.0), (b, long), (a, long), (a, high), (-a, high), (-a, long), (-b, long)]
    return prism(P, 1, -t / 2, t / 2)


def chevron(w=1.0, h=0.62, stroke=0.36, t=0.22):
    """One arrow of the air: a flat V that points along +x, about its middle."""
    P = [(h / 2, 0.0), (-h / 2 + stroke, w / 2), (-h / 2, w / 2), (h / 2 - stroke, 0.0), (-h / 2, -w / 2), (-h / 2 + stroke, -w / 2)]
    return prism(P, 1, -t / 2, t / 2)


def arc_arrow(r=0.360, sweep=62.0, w=0.042, t=0.006, start=193.0):
    """The way the beam turns: a bent arrow round the pivot in the (y, z) plane (about the pivot), from the beam's own line at the back up."""
    a = np.radians(np.linspace(start, start - sweep + 13.0, 26))
    ring = lambda q, k: k * np.array([math.cos(q), math.sin(q)])  # noqa: E731
    e, tip = a[-1], math.radians(start - sweep)
    P = [*(ring(q, r - w / 2) for q in a), ring(e, r - 1.25 * w), ring(tip, r), ring(e, r + 1.25 * w), *(ring(q, r + w / 2) for q in a[::-1])]
    return prism([tuple(p) for p in P[::-1]], 0, -t / 2, t / 2)


def rod(r=0.5, n=20):
    """A unit rod from the origin up (stretched by its matrix)."""
    return turned([(r, 0.0), (r, 1.0)], n)


def cone(r=0.5, n=24):
    return turned([(r, 0.0), (0.0, 1.0)], n)


def unit_box():
    return box((-0.5, -0.5, 0.0), (0.5, 0.5, 1.0))


def patch(w=0.215, long=0.235, t=0.004):
    """Where a tyre stands on the road and its share of the load goes in: a flat rounded plate."""
    return prism(rounded([(-w / 2, -long / 2), (w / 2, -long / 2), (w / 2, long / 2), (-w / 2, long / 2)], 0.05, 7), 2, 0.0, t)


# ---------------------------------------------------------------- the stage's props

SWEEP = 240.0  # degrees of a round gauge's scale


def dial_angle(share):
    """Where a needle stands: 0 at the lower left, clockwise over the top (radians about the lens's own line of sight)."""
    return math.radians(-SWEEP / 2 + SWEEP * share)


def dial_case():
    """A round gauge one metre in radius that faces the lens (-y): case, bezel, back."""
    return lathe([(0.0, 0.0), (0.93, 0.0), (0.93, -0.05), (0.955, -0.075), (1.0, -0.075), (1.0, 0.16), (0.95, 0.20), (0.0, 0.20)], 128, 1)


def _spoke(a, r0, r1, w, y0, y1):
    c, s = math.sin(a), math.cos(a)
    P = [(r0 * c - w * s, r0 * s + w * c), (r1 * c - w * s, r1 * s + w * c), (r1 * c + w * s, r1 * s - w * c), (r0 * c + w * s, r0 * s - w * c)]
    return prism(P, 1, y0, y1)


def dial_ticks(majors=10, minors=3):
    """The scale: ticks alone, no figures."""
    n = (majors - 1) * minors
    return merged(*[_spoke(dial_angle(i / n), 0.70 if i % minors == 0 else 0.78, 0.88, 0.018 if i % minors == 0 else 0.009, -0.012, -0.001) for i in range(n + 1)])


def dial_needle():
    P = [(0.0, 0.80), (0.030, 0.10), (0.052, -0.20), (-0.052, -0.20), (-0.030, 0.10)]
    return merged(prism(P, 1, -0.052, -0.036), turned([(0.085, -0.062), (0.085, -0.028), (0.075, -0.0015)], 40, axis=1))


def dial_fill(share, r0=0.56, r1=0.66):
    """The band behind the needle's tip, from 0 to where it stands."""
    a = np.linspace(dial_angle(0), dial_angle(max(share, 1e-3)), 61)
    P = [(r1 * math.sin(q), r1 * math.cos(q)) for q in a] + [(r0 * math.sin(q), r0 * math.cos(q)) for q in a[::-1]]
    n = 61
    V = np.array([(x, y, z) for y in (-0.016, -0.004) for x, z in P])
    F = []
    for i in range(n - 1):
        o, p = i, 2 * n - 1 - i
        F += [(o, o + 1, p - 1, p), (2 * n + o, 2 * n + p, 2 * n + p - 1, 2 * n + o + 1), (o, 2 * n + o, 2 * n + o + 1, o + 1), (p, p - 1, 2 * n + p - 1, 2 * n + p)]
    F += [(0, 2 * n - 1, 4 * n - 1, 2 * n), (n - 1, 3 * n - 1, 3 * n, n)]
    return V, [f[::-1] for f in F]


def post(high):
    """What a gauge stands on: a foot, a tube, a clamp plate at its top (z from the ground to `high`)."""
    return merged(turned([(0.13, TINY), (0.13, 0.014), (0.045, 0.024), (0.026, 0.030)], 40), tube([(0, 0, 0.026), (0, 0, high)], 0.021, 24))


BAR_Z, BAR_H, BAR_CAP = 0.150, 1.50, 0.80  # the weight bar's scale: 0 to 25,000 lb over 1.5 m; the cap line at 20,000


def bar_frame():
    """A tall open box with a dark back: the bar rises in it."""
    z0, z1 = BAR_Z - 0.030, BAR_Z + BAR_H + 0.030
    out = [box((s * 0.105 - 0.017, -0.045, z0 + 0.001), (s * 0.105 + 0.017, 0.045, z1 - 0.001)) for s in (-1, 1)]
    out += [box((-0.122, -0.045, z0 - 0.030), (0.122, 0.045, z0 + 0.001)), box((-0.122, -0.045, z1 - 0.001), (0.122, 0.045, z1 + 0.030))]
    out += [box((-0.30, -0.20, TINY), (0.30, 0.20, 0.030)), box((-0.07, -0.04, 0.029), (0.07, 0.04, z0 - 0.029))]
    return merged(*out)


def bar_back():
    return box((-0.0885, 0.020, BAR_Z - 0.029), (0.0885, 0.040, BAR_Z + BAR_H + 0.029))


def bar_ticks():
    out = []
    for i in range(26):
        z, major = BAR_Z + BAR_H * i / 25, i % 5 == 0
        out.append(box((-0.122 - (0.070 if major else 0.040), -0.047, z - (0.005 if major else 0.0025)), (-0.1215, -0.035, z + (0.005 if major else 0.0025))))
    return merged(*out)


def bar_cap():
    """The cap line: right across the bar, and a little past it."""
    z = BAR_Z + BAR_H * BAR_CAP
    return box((-0.215, -0.062, z - 0.009), (0.215, -0.0455, z + 0.009))


def bar_needle():
    """The pointer beside the bar (its tip at the level it reads, z = 0)."""
    return merged(prism([(0.1235, 0.0), (0.205, 0.038), (0.205, -0.038)], 1, -0.052, -0.030), box((0.1225, -0.030, -0.012), (0.190, -0.012, 0.012)))


def model_axle():
    """One axle by itself, seen from behind, at 0.42 of its size: {piece: mesh}, standing on the origin's plane. It is the film's own: the dropped tube and its single wheels."""
    k, W = MODEL_K, single_wheel()
    down = lambda VF: moved(VF, (0, 0, TINY - TINY * MODEL_K), k)  # noqa: E731  (its tyres' foot a fifth of a millimetre over the floor, as everything here stands)
    put = lambda VF: down(both(moved(VF, (OUTER_X, 0, AXLE_Z))))  # noqa: E731
    return {"tyres": put(W["tyre"]), "rims": put(merged(W["rim"], W["nuts"], hub_cap())), "tube": down(merged(axle(), both(moved(W["drum"], (OUTER_X, 0, AXLE_Z)))))}


MODEL_K = 0.42
MODEL_SEAT = (MODEL_K * BEAM_X, MODEL_K * (DROP_Z + 0.0635))  # where a spring would press on its tube (x to one side, z)


# the bridge: a girder span on two piers, and the film's own truck standing on it at TRUCK_K of its size, its front to the left
DECK_Z, DECK_HALF, DECK_END = 0.660, 0.325, 1.250
TRUCK_K, TRUCK_X = 0.235, -0.015  # (the truck's middle stands over the bridge's)


def bridge_x(y):
    """Where a point y metres along the truck stands on the bridge (x to the right)."""
    return TRUCK_X - TRUCK_K * y


def span_x(feet):
    """Where the dimension line's rear end stands when the axles counted span `feet`: it runs back from the steer axle, meets the rear drive axle at 20
    and the lift axle at 25 (the picture's own truck has 19.6 and 26.7 ft there; the bar's figures are the formula's, at 20 and 25)."""
    front, rear, last = TG.STEER_Y, YL + min(DRIVES), YL
    return bridge_x(front + (rear - front) * feet / 20.0 if feet <= 20.0 else rear + (last - rear) * (feet - 20.0) / 5.0)


def bridge():
    """Deck, kerbs, two girders with stiffeners, two piers."""
    a, b, z, w = -DECK_END, DECK_END, DECK_Z, DECK_HALF
    out = [box((a, -w, z - 0.030), (b, w, z)), *[box((a, s * w - 0.008, z - 0.040), (b, s * w + 0.008, z + 0.022)) for s in (-1, 1)]]
    for s in (-1, 1):
        y = s * (w - 0.070)
        out += [box((a + 0.02, y - 0.004, z - 0.170), (b - 0.02, y + 0.004, z - 0.029)), box((a + 0.02, y - 0.030, z - 0.180), (b - 0.02, y + 0.030, z - 0.168)), box((a + 0.02, y - 0.030, z - 0.041), (b - 0.02, y + 0.030, z - 0.029))]
        out += [box((x - 0.004, y - 0.028, z - 0.169), (x + 0.004, y + 0.028, z - 0.040)) for x in np.linspace(a + 0.10, b - 0.10, 13)]
    return merged(*out)


def piers():
    z, w, out = DECK_Z - 0.1802, DECK_HALF - 0.010, []
    for x in (-1.08, 1.08):
        out += [prism([(x - 0.105, 0.045), (x + 0.105, 0.045), (x + 0.070, z - 0.008), (x - 0.070, z - 0.008)], 1, -w, w), box((x - 0.150, -w - 0.050, TINY), (x + 0.150, w + 0.050, 0.046))]
        out += [box((x - 0.045, y - 0.026, z - 0.0085), (x + 0.045, y + 0.026, z)) for y in (0.070 - DECK_HALF, DECK_HALF - 0.070)]  # a bearing under each girder
    return merged(*out)


def counter_case():
    """Four round windows in a row: one for each axle counted."""
    out = [box((-0.225, 0.0, -0.062), (0.225, 0.050, 0.062))]
    out += [lathe([(0.040, 0.001), (0.040, -0.016), (0.050, -0.016), (0.050, 0.001)], 48, 1, (x, 0, 0)) for x in COUNT_X]
    return merged(*out)


COUNT_X = (-0.159, -0.053, 0.053, 0.159)


def counter_lamp():
    return turned([(0.0385, -0.010), (0.0385, 0.0004)], 40, axis=1)


W_HALF = 0.50  # the allowed weight's bar: 0 to 80,000 lb over a metre
W_SCALE = 80000.0


def wide_case():
    """The bar that shows the allowed weight, lying down: an open case and its dark back."""
    out = [box((-W_HALF - 0.03, -0.030, s * 0.058 - 0.010), (W_HALF + 0.03, 0.030, s * 0.058 + 0.010)) for s in (-1, 1)]
    out += [box(*np.sort([(s * W_HALF, -0.030, -0.048), (s * (W_HALF + 0.03), 0.030, 0.048)], axis=0)) for s in (-1, 1)]
    return merged(*out)


def wide_back():
    return box((-W_HALF, 0.012, -0.0485), (W_HALF, 0.028, 0.0485))


def wide_ticks():
    out = []
    for i in range(17):
        x, major = -W_HALF + 2 * W_HALF * i / 16, i % 4 == 0
        out.append(box((x - (0.0035 if major else 0.002), -0.031, 0.0685), (x + (0.0035 if major else 0.002), -0.020, 0.0685 + (0.040 if major else 0.024))))
    return merged(*out)


def signpost(high, w=0.012):
    """Two flat uprights on one foot (what a lying case or the counter stands on)."""
    out = [box((s * 0.16 - 0.018, 0.032, 0.010), (s * 0.16 + 0.018, 0.032 + w, high)) for s in (-1, 1)]
    return merged(*out, box((-0.24, -0.09, TINY), (0.24, 0.17, 0.012)))


# the scale the four cars drive onto: a low steel deck on the yard, as big as a weighbridge
SCALE_TOP, SCALE_X, SCALE_Y = 0.110, (-5.05, 5.05), (-7.30, 2.60)
CAR_AT = ((-2.50, 0.55), (2.50, 0.55), (-2.50, -4.85), (2.50, -4.85))  # the cars' middles on it (x, y): two behind, two before


def scale_deck():
    """Steel plates on a sill, a gap round every plate, a ramp's edge all round."""
    (a, b), (c, d), z = SCALE_X, SCALE_Y, SCALE_TOP
    out = [box((a, c, TINY), (b, d, z - 0.020))]
    xs, ys = np.linspace(a, b, 5), np.linspace(c, d, 3)
    out += [box((x0 + 0.012, y0 + 0.012, z - 0.021), (x1 - 0.012, y1 - 0.012, z)) for x0, x1 in zip(xs, xs[1:]) for y0, y1 in zip(ys, ys[1:])]
    return merged(*out)


# a compact crossover, 1:1, of a RAV4's length, width, height and wheelbase and of its build: two boxes, squared arches in black, a raked screen, rails on
# its roof. Its face is nobody's: no badge, no letters. x forward, y left, z up from the road, metres.
LONG, BROAD, TALL, BASE = 4.60, 1.855, 1.70, 2.69
CAR_R, CAR_X = 0.356, (-1.325, 1.365)  # its tyres, its axles


def _poly(x, z, P):
    """Signed distance to a closed polygon, minus inside."""
    P = np.asarray(P, float)
    d, inside = np.full(np.shape(x), 1e9), np.zeros(np.shape(x), bool)
    for (ax, az), (bx, bz) in zip(P, np.roll(P, -1, 0)):
        ex, ez, wx, wz = bx - ax, bz - az, x - ax, z - az
        t = np.clip((wx * ex + wz * ez) / (ex * ex + ez * ez), 0, 1)
        d = np.minimum(d, np.hypot(wx - ex * t, wz - ez * t))
        inside ^= ((az > z) != (bz > z)) & (x < (bx - ax) * (z - az) / (bz - az + 1e-12) + ax)
    return np.where(inside, -d, d)


def _round(P, r):
    """Signed distance to a polygon whose corners are rounded with radius r (its edges stay where they are)."""
    A = np.asarray(P, float)
    if ((np.roll(A[:, 0], -1) - A[:, 0]) * (np.roll(A[:, 1], -1) + A[:, 1])).sum() > 0:
        A = A[::-1]
    e = np.roll(A, -1, 0) - A
    n = np.stack([-e[:, 1], e[:, 0]], 1) / np.linalg.norm(e, axis=1, keepdims=True)  # inward
    m = np.roll(n, 1, 0)
    In = A + r * (n + m) / (1 + (n * m).sum(1, keepdims=True))
    return lambda u, v: _poly(u, v, In) - r


_LOW = _round([(-2.10, 0.255), (-2.27, 0.40), (-2.30, 0.60), (-2.29, 0.86), (-2.23, 1.06), (-2.15, 1.215), (0.70, 1.150), (1.30, 1.110), (1.86, 1.035), (2.13, 0.965), (2.245, 0.850), (2.30, 0.66), (2.29, 0.42), (2.17, 0.255)], 0.050)
_TOP = _round([(-2.17, 1.00), (-2.15, 1.20), (-1.985, 1.50), (-1.90, 1.625), (-1.60, 1.680), (-0.75, 1.700), (-0.05, 1.675), (0.21, 1.620), (1.16, 1.075), (1.10, 1.00)], 0.045)
_PLAN = _round([(2.30, -0.52), (2.30, 0.52), (2.235, 0.735), (2.09, 0.865), (1.75, 0.918), (0.9, BROAD / 2), (-1.4, BROAD / 2), (-2.00, 0.900), (-2.20, 0.815), (-2.295, 0.640), (-2.295, -0.640), (-2.20, -0.815), (-2.00, -0.900), (-1.4, -BROAD / 2), (0.9, -BROAD / 2), (1.75, -0.918), (2.09, -0.865), (2.235, -0.735)], 0.10)
_ARCH = _round([(-0.505, -0.30), (-0.505, 0.02), (-0.415, 0.270), (-0.235, 0.440), (0.235, 0.440), (0.415, 0.270), (0.505, 0.02), (0.505, -0.30)], 0.085)
_soft = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1))  # noqa: E731


def _arch(x, z):
    """Signed distance to the nearer wheel's arch, at the edge of its black cladding."""
    return _ARCH(np.abs(x - sum(CAR_X) / 2) - BASE / 2, z - CAR_R)


def _car_f(P):
    """The crossover's skin as one smooth solid."""
    x, y, z = P[..., 0], np.abs(P[..., 1]), P[..., 2]
    bow = y * y * (0.115 * _soft(0.0, 0.9, x) - 0.075 * _soft(-1.2, -1.9, x))  # the screens and the nose are bowed
    crown = 0.060 * (y / 0.9) ** 2 * _soft(0.6, 1.3, x) - 0.012 * np.exp(-(((y - 0.56) / 0.10) ** 2)) * _soft(0.9, 1.4, x)  # the bonnet falls off to its wings, a crease on each side
    low = _LOW(x + 0.45 * bow, z + crown)
    side = 0.020 * np.exp(-(((z - 1.000) / 0.055) ** 2)) - 0.014 * np.exp(-(((z - 0.76) / 0.12) ** 2)) - 0.060 * np.clip((0.50 - z) / 0.25, 0, 1) ** 2 - 0.35 * np.clip(z - 1.06, 0, None)  # shoulder, hollow doors, sill
    flare = 0.024 * _soft(0.17, 0.02, _arch(x, z))
    low = TG.smax(low, _PLAN(x, y) - side - flare, 0.045)
    top = TG.smax(_TOP(x + bow, z), y - (0.835 - 0.40 * (z - 1.12) - 0.05 * _soft(-1.0, -2.0, x) - 0.06 * _soft(0.3, 1.1, x)), 0.075)
    f = TG.smin(low, top, 0.030)
    well = TG.smax(_arch(x, z) + 0.062, 0.56 - y, 0.02)
    return TG.smax(f, -well, 0.012)


def _grad(f, V, e=1e-3):
    return np.stack([(f(V + d) - f(V - d)) / (2 * e) for d in np.eye(3) * e], -1)


def _outward(V):
    g = _grad(_car_f, V)
    return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)


def _shift(piece, d):
    """A patch of the skin set d metres out of it (in, if minus), with the walls that close the step (none down the car's middle, where its other half begins)."""
    V, F = piece
    N = _outward(V)
    W, E, M = TG._skirt(V, F, N, *((d, 0.0) if d > 0 else (0.0, d)))
    return TG._joined((V + d * N, F, N), (W, E[np.abs(W[E][:, :, 1]).max(1) > 2e-3], M))


def _creased(VF, deg=34.0):
    """A mesh for custom normals: every triangle has its own corners, smooth where its neighbours stand within `deg` of it."""
    V, F = np.asarray(VF[0], float), np.array([t for f in VF[1] for t in [(f[0], f[i], f[i + 1]) for i in range(1, len(f) - 1)]])
    A = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    real_ = np.linalg.norm(A, axis=1) > 1e-10  # (a turned piece's poles have triangles without a surface)
    F, A = F[real_], A[real_]
    U = A / np.linalg.norm(A, axis=1, keepdims=True)
    corner = F.ravel()
    order = np.argsort(corner, kind="stable")
    start = np.searchsorted(corner[order], np.arange(len(V) + 1))
    many = np.diff(start)[corner]
    i = np.repeat(np.arange(len(corner)), many)
    j = order[np.repeat(start[corner], many) + (np.arange(len(i)) - np.repeat(np.cumsum(many) - many, many))]
    near = (U[i // 3] * U[j // 3]).sum(1) > math.cos(math.radians(deg))
    N = np.zeros((len(corner), 3))
    np.add.at(N, i[near], A[j[near] // 3])
    return V[corner], np.arange(len(corner)).reshape(-1, 3), N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


def _on_car(x, z, s=1):
    """How far out the car's side stands at (x, z)."""
    y = np.linspace(0.6, 1.1, 501)
    return s * float(y[np.argmax(_car_f(np.stack([0 * y + x, y, 0 * y + z], 1)) > 0)])


def _car_wheel():
    """One wheel about its hub, its face to -y: (tyre, rim, what is dark behind the spokes)."""
    r = CAR_R
    tyre = lathe([(0.236, -0.100), (0.262, -0.112), (0.318, -0.116), (r - 0.012, -0.104), (r, -0.082), (r, 0.082), (r - 0.012, 0.104), (0.318, 0.116), (0.236, 0.100)], 72, 1)
    out = [lathe([(0.212, -0.090), (0.222, -0.103), (0.238, -0.104), (0.238, 0.095), (0.224, 0.095), (0.212, 0.080)], 72, 1), lathe([(0.0, -0.078), (0.030, -0.080), (0.044, -0.074), (0.062, -0.068), (0.062, -0.040), (0.0, -0.040)], 32, 1)]
    for a in np.arange(5) * 72.0:
        for d in (-1, 1):  # ten spokes in five pairs, opening to the rim
            foot, tip = (d * 0.020, 0.050), (d * 0.060, 0.222)
            w0, w1 = 0.0150, 0.0125
            P = [(foot[0] - w0, foot[1]), (foot[0] + w0, foot[1]), (tip[0] + w1, tip[1]), (tip[0] - w1, tip[1])]
            V, F = prism(P, 1, -0.074, -0.040)
            V = V + np.stack([0 * V[:, 2], -0.020 * _soft(0.05, 0.22, V[:, 2]), 0 * V[:, 2]], 1)
            out.append(turn((V, F), "y", a))
    nuts = [turn(lathe([(0.0, -0.0790), (0.0085, -0.0790), (0.0095, -0.060)], 10, 1, (0, 0, 0.034)), "y", a) for a in np.arange(5) * 72.0 + 36.0]
    dark = merged(lathe([(0.0, -0.022), (0.213, -0.022), (0.213, -0.012), (0.0, -0.012)], 48, 1), *nuts)
    disc = lathe([(0.075, -0.034), (0.150, -0.034), (0.150, -0.023), (0.075, -0.023)], 48, 1)
    return tyre, merged(*out, disc), dark


CAR_SLOTS = ("paint", "glass", "cladding", "lamp", "tyre", "alloy")


@functools.lru_cache(maxsize=None)
def suv():
    """(V, F, slots, N) at full size; slots as CAR_SLOTS. Panes, lamps, grille and shut lines are parted out of one smooth skin along curves: its left half,
    and that half mirrored."""
    h = 0.040
    lo = np.array([-2.44, -0.10, 0.12])
    axes = [np.arange(a, b, h) for a, b in zip(lo, (2.46, 1.08, 1.84))]
    V, Q = TK.nets(_car_f(np.stack(np.meshgrid(*axes, indexing="ij"), -1)), lo, h)

    def onto(V, turns):
        for _ in range(turns):
            g = _grad(_car_f, V)
            V = V - np.clip(_car_f(V)[:, None] * g / np.maximum((g * g).sum(1, keepdims=True), 1e-6), -0.6 * h, 0.6 * h)
        return V

    V, F = TG._split4(onto(V, 6), np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]))
    rest = TK.cut(onto(V, 1), F, lambda P: -P[:, 1])[0]
    ax = lambda P: (P[:, 0], np.abs(P[:, 1]), P[:, 2])  # noqa: E731
    sheets = {k: [] for k in CAR_SLOTS}

    def take(g, slot, d):
        nonlocal rest
        got, rest = TK.cut(*rest, g)
        if len(got[1]):
            sheets[slot].append(_shift(got, d) if d else (*got, _outward(got[0])))

    def on(where, g):
        return lambda P: np.where(where(*ax(P)), g(*ax(P)), 1.0)

    nose, tail, side = (lambda x, y, z: x > 1.55), (lambda x, y, z: x < -1.75), (lambda x, y, z: (y > 0.60) & (x > -2.02) & (x < 1.25))
    # black: the arches and wells, the sills, the bumpers' lower halves
    sill = lambda x: 0.425 + 0.050 * _soft(1.85, 2.10, x) + 0.120 * _soft(-1.80, -2.10, x)  # noqa: E731
    take(lambda P: (lambda x, y, z: np.minimum(_arch(x, z), z - sill(x)))(*ax(P)), "cladding", 0.009)
    # the side windows in one black surround, the screens
    panes = [_round(p, 0.030) for p in ([(0.845, 1.185), (0.190, 1.560), (-0.385, 1.595), (-0.405, 1.160)], [(-0.495, 1.162), (-0.475, 1.598), (-1.225, 1.580), (-1.285, 1.180)], [(-1.375, 1.190), (-1.310, 1.568), (-1.560, 1.545), (-1.850, 1.330), (-1.790, 1.235)])]
    band = _round([(0.985, 1.150), (0.215, 1.592), (-0.40, 1.628), (-1.24, 1.612), (-1.585, 1.578), (-1.915, 1.330), (-1.830, 1.190), (-1.30, 1.145), (-0.40, 1.128)], 0.035)
    got, rest = TK.cut(*rest, on(side, lambda x, y, z: band(x, z)))
    pane, frame = TK.cut(*got, lambda P: np.min([p(P[:, 0], P[:, 2]) for p in panes], 0))
    sheets["glass"].append(_shift(pane, -0.007))
    sheets["cladding"].append((*frame, _outward(frame[0])))
    screen, back = _round([(-0.725, 1.185), (0.725, 1.185), (0.560, 1.585), (-0.560, 1.585)], 0.055), _round([(-0.640, 1.250), (0.640, 1.250), (0.540, 1.560), (-0.540, 1.560)], 0.055)
    take(lambda P: np.where((P[:, 0] > 0.15) & (P[:, 0] < 1.10) & (np.abs(P[:, 1]) < 0.76), screen(P[:, 1], P[:, 2]), 1.0), "glass", -0.006)
    take(lambda P: np.where((P[:, 0] < -1.80) & (np.abs(P[:, 1]) < 0.70), back(P[:, 1], P[:, 2]), 1.0), "glass", -0.006)
    # the face: lamps that run round the corner (s: metres along the skin from the middle), a wide grille between them, a lower intake, two corner pockets
    s = lambda x, y: y + 0.95 * np.clip(2.27 - x, 0, 0.8)  # noqa: E731
    lamp, drl = _round([(0.590, 0.838), (0.600, 0.925), (1.200, 0.985), (1.270, 0.945), (0.900, 0.832)], 0.022), _round([(0.640, 0.872), (0.645, 0.892), (1.150, 0.942), (1.150, 0.922)], 0.008)
    got, rest = TK.cut(*rest, on(nose, lambda x, y, z: lamp(s(x, y), z)))
    lit, black = TK.cut(*got, on(nose, lambda x, y, z: drl(s(x, y), z)))
    eyes, black = TK.cut(*black, on(nose, lambda x, y, z: np.minimum(np.hypot(s(x, y) - 0.720, z - 0.856), np.hypot(s(x, y) - 0.790, z - 0.866)) - 0.0175))
    sheets["lamp"] += [(*lit, _outward(lit[0])), (*eyes, _outward(eyes[0]))]
    sheets["glass"].append(_shift(black, -0.003))
    mouth, low = _round([(-0.560, 0.842), (0.560, 0.842), (0.535, 0.660), (0.420, 0.600), (-0.420, 0.600), (-0.535, 0.660)], 0.030), _round([(-0.600, 0.360), (0.600, 0.360), (0.500, 0.520), (-0.500, 0.520)], 0.030)
    grille, rest = TK.cut(*rest, on(nose, lambda x, y, z: mouth(y, z)))
    bars, holes = TK.cut(*grille, lambda P: 0.0085 - np.abs((P[:, 2] - 0.600 + 0.0225) % 0.045 - 0.0225))
    sheets["cladding"] += [_shift(holes, -0.004), _shift(bars, -0.040)]
    pocket = _round([(0.800, 0.545), (0.830, 0.735), (1.120, 0.760), (1.090, 0.560)], 0.030)
    take(on(nose, lambda x, y, z: pocket(s(x, y), z)), "cladding", -0.020)
    # the tail
    red = _round([(0.560, 0.985), (0.560, 1.085), (0.980, 1.115), (1.120, 1.060), (0.960, 0.975)], 0.020)
    t = lambda x, y: y + 0.95 * np.clip(-x - 1.0 - 1.27, -0.8, 0) * -1.0  # noqa: E731
    take(on(tail, lambda x, y, z: red(t(x, y), z)), "lamp", 0.004)
    # the gaps round the doors, the bonnet and the tailgate
    fore = _round([(0.955, 0.455), (0.985, 0.95), (0.965, 1.16), (0.20, 1.63), (-0.445, 1.66), (-0.455, 0.455)], 0.030)
    aft = _round([(-0.455, 0.455), (-0.445, 1.66), (-1.300, 1.63), (-1.355, 1.16), (-1.190, 0.900), (-0.905, 0.730), (-0.830, 0.455)], 0.045)
    lid = _round([(1.045, -0.770), (1.045, 0.770), (1.95, 0.690), (2.150, 0.560), (2.150, -0.560), (1.95, -0.690)], 0.060)
    gate = _round([(-0.780, 0.640), (0.780, 0.640), (0.800, 1.10), (0.640, 1.640), (-0.640, 1.640), (-0.800, 1.10)], 0.050)
    flap = _round([(-1.800, 0.905), (-1.800, 1.045), (-1.650, 1.045), (-1.650, 0.905)], 0.030)
    for g in (on(side, lambda x, y, z: fore(x, z)), on(side, lambda x, y, z: aft(x, z)), lambda P: np.where((P[:, 2] > 0.90) & (P[:, 0] > 0.9), lid(P[:, 0], P[:, 1]), 1.0), lambda P: np.where(P[:, 0] < -1.85, gate(P[:, 1], P[:, 2]), 1.0),
              lambda P: np.where((P[:, 1] > 0.6) & (P[:, 0] < -1.4), flap(P[:, 0], P[:, 2]), 1.0)):  # (the fuel's flap)
        strip, rest = TG._strip(rest, g, 0.0048)
        sheets["cladding"].append(_shift(strip, -0.012))
    sheets["paint"].append((*rest, _outward(rest[0])))
    other = np.array([1.0, -1.0, 1.0])
    for k in CAR_SLOTS:
        sheets[k] += [(V * other, F[:, ::-1], N * other) for V, F, N in sheets[k]]
    # what is bolted on: mirrors, handles, rails, wipers, wheels
    for k in (-1, 1):
        y = _on_car(0.735, 1.150)
        sheets["cladding"].append(_creased(tube([(0.735, k * (y - 0.030), 1.140), (0.725, k * (y + 0.050), 1.155), (0.720, k * (y + 0.110), 1.165)], 0.024, 12)))
        V, F = TG.pillow((0.0, 0.0, 0.0), (0.075, 0.118, 0.078), 0.62, 32, 17)
        V = V + np.stack([-0.10 * np.abs(V[:, 1]) - 0.10 * k * V[:, 1], 0 * V[:, 0], 0.12 * k * V[:, 1]], 1) + (0.715, k * (y + 0.150), 1.205)
        flat = V[:, 0] < 0.655
        V[:, 0] = np.maximum(V[:, 0], 0.655)
        for slot, own in (("glass", True), ("paint", False)):
            sheets[slot].append(_creased((V, [f for f in F if flat[list(f)].all() == own])))
        for x in (-0.215, -1.080):
            yy = _on_car(x, 0.985)
            sheets["paint"].append(_creased(TG.pillow((x, k * (yy + 0.020), 0.985), (0.098, 0.016, 0.0165), 0.55, 28, 13), 60.0))
            sheets["cladding"].append(_creased(TG.pillow((x + 0.005, k * (yy - 0.001), 0.975), (0.075, 0.006, 0.030), 0.8, 24, 9)))
        rail = [(x, k * 0.585, 1.700 + 0.036 * math.sin(math.pi * min(1.0, max(0.0, u)))**0.35 - 0.045 * abs(2 * u - 1) ** 3) for u in np.linspace(0, 1, 25) for x in [-1.62 + 1.66 * u]]
        sheets["cladding"].append(_creased(tube([(x, y, z - 0.012) for x, y, z in rail], 0.0145, 12)))
        for w in CAR_X:
            at = (w, k * (BROAD / 2 - 0.112), CAR_R)
            for slot, VF in zip(("tyre", "alloy", "cladding"), _car_wheel()):
                VF = VF if k < 0 else flipped(VF, 1)
                sheets[slot].append(_creased(moved(VF, at)))
    parts = [(k, p) for k in CAR_SLOTS for p in sheets[k]]
    V, F, N = TG._joined(*(p for _, p in parts))
    return V, F, [CAR_SLOTS.index(k) for k, p in parts for _ in p[1]], N


def fuel_frame():
    """A tall sight gauge half a metre high: two rails, a head and a foot, and a drawn pump on the head."""
    return merged(*[box((s * 0.047 - 0.009, -0.022, 0.016), (s * 0.047 + 0.009, 0.022, 0.450)) for s in (-1, 1)], box((-0.056, -0.022, 0.450), (0.056, 0.022, 0.572)), box((-0.085, -0.065, TINY), (0.085, 0.065, 0.017)))


def fuel_back():
    return box((-0.0385, 0.008, 0.0165), (0.0385, 0.018, 0.4505))


def fuel_ticks():
    return merged(*[box((0.056, -0.0225, FUEL_Z + FUEL_H * i / 8 - (0.0018 if i % 4 == 0 else 0.0010)), (0.056 + (0.026 if i % 4 == 0 else 0.015), -0.014, FUEL_Z + FUEL_H * i / 8 + (0.0018 if i % 4 == 0 else 0.0010))) for i in range(9)])


FUEL_Z, FUEL_H = 0.024, 0.418


def fuel_pump():
    """The pump everybody knows from a dashboard: a body, its window, the hose at its side (thin plates on the head)."""
    y0, y1, z = -0.0245, -0.0218, 0.468
    body = [box((-0.030, y0, z), (0.010, y1, z + 0.008)), box((-0.026, y0, z + 0.008), (0.006, y1, z + 0.044)), *[box((x, y0, z + 0.044), (x + 0.006, y1, z + 0.074)) for x in (-0.026, 0.000)], box((-0.026, y0, z + 0.074), (0.006, y1, z + 0.082))]
    hose = bend([(0.006, -0.0232, z + 0.034), (0.018, -0.0232, z + 0.034), (0.018, -0.0232, z + 0.012), (0.030, -0.0232, z + 0.012), (0.030, -0.0232, z + 0.056), (0.016, -0.0232, z + 0.074)], 0.006, 5)
    return merged(*body, tube(hose, 0.0026, 10))


TREAD = 0.0135  # how deep the tread's grooves are


PIECE = 25.0  # degrees either side of its top: how much of a tyre the tread's sample is (a whole number of the tyre's own steps)


@functools.lru_cache(maxsize=None)
def tread_piece():
    """A piece sawn out of a tyre, tread up (about the wheel's middle, its axle along x): (V, F, slots), slot 1 the two sawn ends."""
    V, _ = tyre_shell()
    n = 216
    k = len(V) // n
    cols = [j for j in range(n) if abs(j * 360.0 / n - 90.0) <= PIECE + 1e-6]
    m = len(cols)
    P = np.asarray(V).reshape(k, n, 3)[:, cols].reshape(-1, 3)
    F = [(i * m + j, i * m + j + 1, ((i + 1) % k) * m + j + 1, ((i + 1) % k) * m + j) for i in range(k) for j in range(m - 1)]
    ends = [tuple(i * m for i in range(k)), tuple(i * m + m - 1 for i in range(k))[::-1]]
    return P, F + ends, [0] * len(F) + [1, 1]


@functools.lru_cache(maxsize=None)
def piece_low() -> float:
    """Its lowest corners, up from the wheel's middle (the tread's wear does not reach them)."""
    return float(np.asarray(tread_piece()[0])[:, 2].min())


def worn(V, share):
    """The tread worn down: nothing stands farther out than the radius that is left (the grooves' floor stays where it is)."""
    r = np.hypot(V[:, 1], V[:, 2])
    k = np.minimum(1.0, (R - share * TREAD) / np.maximum(r, 1e-9))
    out = V.copy()
    out[:, 1:] *= k[:, None]
    return out


PIECE_K, PIECE_Z = 1.70, 0.40  # its size on the stage, and how high the block is that it lies on


def tyre_stand():
    """The block under the sawn piece."""
    return merged(box((-0.30, -0.27, 0.030), (0.30, 0.27, PIECE_Z)), box((-0.34, -0.31, TINY), (0.34, 0.31, 0.0305)))
