"""EP.82. The liftable axle (beam, hanger, ride and lift springs, dropped axle, dual wheels, valve), the roll-off truck that carries it and the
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
RIDE = dict(lobes=3, neck=0.084, arc=0.106)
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
        spindle = [(0.060, 0.640), (0.060, 0.700), (0.046, 0.720), (0.046, 0.830), (0.034, 0.870), (0.034, 1.008), (0.0275, 1.010), (0.0275, 1.046), (0.024, 1.050)]
        out.append(turned([(r, s * x) for r, x in spindle][::s], 40, (0, 0, AXLE_Z), 0))
        plate = lathe([(0.058, s * 0.655), (0.214, s * 0.655), (0.214, s * 0.6605), (0.058, s * 0.6605)][::s], 72, 0, (0, 0, AXLE_Z))
        out.append(plate)
        out.append(tube([(s * 0.560, -0.115, AXLE_Z - 0.09), (s * 0.654, -0.115, AXLE_Z - 0.09)], 0.036, 20))  # the brake's wheel cylinder flange
    return merged(*out)


def axle_nut():
    return merged(*[real(m, (s * 1.016, 0, AXLE_Z)) for s in (-1, 1) for m in [DG.hex_nut(54, detail=0.5, axis="x") if s > 0 else flipped(DG.hex_nut(54, detail=0.5, axis="x"))]])


def drums():
    """A cast drum inside each inner wheel, bolted behind its disc (the right-hand one, about the hub)."""
    return moved(TG.drum(), (-0.2825, 0, 0))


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
    spring filled 0..1. The lobes' rubber keeps its length: pressed together they stand out, drawn apart they go slim; without air the
    skin sinks in and gathers in folds. Returns (V, F, rings): rings, the (y, z, tilt, radius) of the steel hoops between the lobes."""
    K = RIDE if kind == "ride" else LIFT
    y0 = 0.0 if kind == "ride" else NOSE_Y
    low = turned_point(y0, (SEAT_Z if kind == "ride" else NOSE_Z) + TINY + SEAT_T + TINY, turned_up)
    high = (y0, (RAIL[0] - TINY - RIDE_T if kind == "ride" else LIFT_TOP) - TINY)
    n, neck = K["lobes"], K["neck"]
    a0 = -turned_up
    chord = math.dist(low, high) / n
    power = 2.0 + 2.6 * max(0.0, min(1.0, (0.085 - chord) / 0.055))
    limp = 0.42 + 0.50 * max(0.0, min(1.0, (0.095 - chord) / 0.060))
    out = _bulge(chord, K["arc"], power) * (limp + (1 - limp) * fill)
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
            r = neck + out * stands
            fold = (1 - fill) * 0.0075 * stands * (0.5 + 0.5 * np.cos(11 * phi + 1.7 * i)) if fill < 1 else 0.0
            q = r - fold
            x, f = q * np.cos(phi), q * np.sin(phi)
            rows.append(np.stack([BEAM_X + x, c[0] + f * math.cos(tilt), c[1] + f * math.sin(tilt)], 1))
            if j == 0 and i > 0:
                rings.append((c[0], c[1], tilt, neck))
    m = len(rows)
    F = [(i * LOBE_COLS + k, i * LOBE_COLS + (k + 1) % LOBE_COLS, (i + 1) * LOBE_COLS + (k + 1) % LOBE_COLS, (i + 1) * LOBE_COLS + k) for i in range(m - 1) for k in range(LOBE_COLS)]
    F += [tuple(range(LOBE_COLS))[::-1], tuple(range((m - 1) * LOBE_COLS, m * LOBE_COLS))]
    return np.concatenate(rows), F, rings


def hoops(rings, r=0.0062):
    """The steel hoops that hold the rubber in between two lobes."""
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
    """{piece: mesh} of the lift axle's right-hand dual about its hub: EP.74's tyres and polished discs, its nuts, the drum behind them."""
    W = TG.wheel_pieces(True)
    return {"tyre": W["tyre"], "rim": W["rim"], "nuts": W["nuts"], "drum": drums()}


def hub_loop():
    """The hub in section (radius, along the axle from the outer wheel's middle plane). The drum sits flat on the back of its flange, round its neck."""
    return [(0.0860, -0.1015), (0.0860, -0.1221), (0.1600, -0.1223), (0.1600, -0.2197), (0.0860, -0.2199), (0.0860, -0.2402), (0.1620, -0.2404), (0.1620, -0.2623), (0.0795, -0.2623), (0.0780, -0.3280), (0.0780, -0.3420),
            (0.0627, -0.3420), (0.0627, -0.3080), (0.0560, -0.3075), (0.0560, -0.1375), (0.0552, -0.1370), (0.0552, -0.1015)]


def bearings():
    """The hub's two tapered roller bearings on the spindle."""
    inner = DG.roller_bearing(92.4, 125.0, 30.0, 22, "tapered", axis="x", detail=0.5)
    outer = flipped(DG.roller_bearing(68.4, 110.0, 30.0, 18, "tapered", axis="x", detail=0.5))
    return merged(real(inner, (-0.3245, 0, 0)), real(outer, (-0.1185, 0, 0)))


def hub_cap():
    return lathe([(0.0550, -0.1010), (0.0840, -0.1010), (0.0840, -0.0880), (0.0720, -0.0860), (0.0680, -0.0420), (0.0560, -0.0300), (0.0, -0.0270), (0.0, -0.0310), (0.0540, -0.0340), (0.0640, -0.0450), (0.0680, -0.0880), (0.0550, -0.0890)], 64, 0)


PHASE = 18.0  # degrees the sawn wheel is turned, so that the saw passes between two hand holes and through two nuts


@functools.lru_cache(maxsize=None)
def sawn_wheel():
    """The near dual sawn upright through its middle, the front half gone: {piece: (V, F, slots)}, slot 1 a sawn face. Right-hand side."""
    on = lambda VF: turn(VF, "x", PHASE)  # noqa: E731
    T, W = tyre_shell(), TG.rim(True)
    dx = INNER_X - OUTER_X
    wheel = pieces(W, lambda P: np.hypot(P[:, 1], P[:, 2]).max() > 0.2)  # the barrel and the disc (the hub is drawn in full below)
    inner = flipped(wheel)
    out = {"tyre": saw(on(merged(T, moved(T, (dx, 0, 0))))), "rim": saw(on(merged(wheel, moved(inner, (dx, 0, 0))))), "hub": saw(lathe(hub_loop(), 96, 0)), "bearings": saw(bearings()),
           "cap": saw(hub_cap()), "drum": saw(drums()), "nuts": saw(on(TG.lug_nuts(True)))}
    return out


def tyre_steel():
    """What a radial tyre has inside, on the sawn face: two belts under the tread, a bundle of wire in each bead (thin plates on the cut)."""
    out = []
    for x0 in (0.0, INNER_X - OUTER_X):
        for s in (1, -1):
            for r, half in ((0.5005, 0.082), (0.4960, 0.092)):
                xs = np.linspace(-half, half, 15)
                top = [(x0 + x, s * (r - 0.0042 * (x / 0.1) ** 2)) for x in xs]
                low = [(x, z - s * 0.0017) for x, z in top[::-1]]
                P = top + low
                out.append(prism(P if s > 0 else P[::-1], 1, 0.0008, 0.0013))
            for b in (-0.1005, 0.1005):
                out.append(prism([(x0 + b + 0.0072 * math.cos(q), s * 0.3060 + 0.0072 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 13)[:-1]], 1, 0.0008, 0.0014))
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
    """The cutaway's piece of the frame: from the truck's tail to where it is sawn off in front of the drive tandem, with the cups over the drive springs."""
    cups = [turned([(0.135, 0.79), (0.135, 0.93), (0.110, 0.945)], 32, (s * 0.46, y, 0)) for y in DRIVES for s in (-1, 1)]
    return merged(rails(TAIL_Y, NOSE_CUT), *cups)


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
    """One axle by itself, seen from behind, at 0.42 of its size: {piece: mesh}, standing on the origin's plane."""
    k, W = 0.42, whole_wheel()
    put = lambda VF: moved(both(moved(VF, (OUTER_X, 0, 0))), (0, 0, R * k + TINY), k)  # noqa: E731
    V = moved(merged(tube([(-0.70, 0, 0), (0.70, 0, 0)], 0.0635, 28), turned([(0.0, -0.18), (0.10, -0.17), (0.185, -0.08), (0.20, 0.0), (0.185, 0.08), (0.10, 0.17), (0.0, 0.18)], 36, axis=1)), (0, 0, R * k + TINY), k)
    return {"tyres": put(W["tyre"]), "rims": put(merged(W["rim"], W["nuts"])), "tube": V}


# the bridge: a girder span on two piers, one foot of road = FOOT of the model
FOOT, DECK_Z, WHEEL_R = 0.072, 0.660, 0.118
AXLES_FT = (20.0, 4.5, 0.0, -5.0)  # the group's axles, feet ahead of the rear drive axle; the last one is the lift axle
AXLE_X0 = 0.560  # where the rear drive axle stands on the model (x to the right: the truck faces left)


def bridge_x(ft):
    return AXLE_X0 - ft * FOOT


def bridge():
    """Deck, kerbs, two girders with stiffeners, two piers."""
    a, b, z = -1.22, 1.22, DECK_Z
    out = [box((a, -0.200, z - 0.030), (b, 0.200, z)), *[box((a, s * 0.200 - 0.008, z - 0.040), (b, s * 0.200 + 0.008, z + 0.022)) for s in (-1, 1)]]
    for s in (-1, 1):
        y = s * 0.130
        out += [box((a + 0.02, y - 0.004, z - 0.170), (b - 0.02, y + 0.004, z - 0.029)), box((a + 0.02, y - 0.030, z - 0.180), (b - 0.02, y + 0.030, z - 0.168)), box((a + 0.02, y - 0.030, z - 0.041), (b - 0.02, y + 0.030, z - 0.029))]
        out += [box((x - 0.004, y - 0.028, z - 0.169), (x + 0.004, y + 0.028, z - 0.040)) for x in np.linspace(a + 0.10, b - 0.10, 13)]
    return merged(*out)


def piers():
    z, out = DECK_Z - 0.1802, []
    for x in (-1.06, 1.06):
        out += [prism([(x - 0.105, 0.045), (x + 0.105, 0.045), (x + 0.070, z - 0.008), (x - 0.070, z - 0.008)], 1, -0.190, 0.190), box((x - 0.150, -0.240, TINY), (x + 0.150, 0.240, 0.046))]
        out += [box((x - 0.045, y - 0.026, z - 0.0085), (x + 0.045, y + 0.026, z)) for y in (-0.130, 0.130)]  # a bearing under each girder
    return merged(*out)


def bridge_axle():
    """One axle of the model group: two wheels and their tube, about its own middle (the axle lies along y)."""
    r = WHEEL_R
    tyre = [(0.62 * r, -0.026), (0.93 * r, -0.030), (r, -0.022), (r, 0.022), (0.93 * r, 0.030), (0.62 * r, 0.026)]
    return merged(*[lathe(tyre, 72, 1, (0, s * 0.135, 0)) for s in (-1, 1)])


def bridge_hub():
    r = WHEEL_R
    disc = [(0.0, -0.022), (0.20 * r, -0.024), (0.24 * r, -0.012), (0.50 * r, -0.008), (0.62 * r, -0.024), (0.62 * r, 0.024), (0.0, 0.022)]
    return merged(*[lathe(disc if s < 0 else [(q, -y) for q, y in disc[::-1]], 48, 1, (0, s * 0.135, 0)) for s in (-1, 1)], tube([(0, -0.12, 0), (0, 0.12, 0)], 0.014, 16))


def bridge_truck():
    """The truck over the model's axles, a cut-out of plate: hood, cab, frame and an open box (x to the right; its axles' line at z = 0)."""
    f = lambda ft, z: (bridge_x(ft), z)  # noqa: E731
    P = [f(23.2, -0.028), f(23.2, 0.120), f(22.6, 0.178), f(18.6, 0.200), f(17.6, 0.330), f(16.9, 0.348), f(12.2, 0.348), f(12.0, 0.330), f(12.0, 0.070), f(11.2, 0.070), f(11.2, 0.255), f(-7.6, 0.255), f(-7.6, 0.070), f(-7.0, 0.045), f(-7.0, 0.012), f(17.4, 0.012), f(18.0, -0.028)]
    plate = prism(P, 1, -0.045, 0.045)
    legs = [box((bridge_x(q) - 0.022, -0.050, -0.0145), (bridge_x(q) + 0.022, 0.050, 0.013)) for q in AXLES_FT[:3]]
    return merged(plate, *legs)


def lift_arm():
    """The model's own small beam from the frame to the lift axle (about the pivot at its front end, pointing back)."""
    return merged(box((0.0, -0.030, -0.011), (0.120, 0.030, 0.011)))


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


RACK = (0.545, 0.850)  # the two shelves' tops
SUV_K, SUV_AT = 0.100, ((-0.262, RACK[1]), (0.262, RACK[1]), (-0.262, RACK[0]), (0.262, RACK[0]))


def rack():
    """The scale's platform: two shelves for four cars, on one base."""
    out = [box((-0.545, -0.150, z - 0.016), (0.545, 0.150, z)) for z in RACK]
    out += [box((x - 0.012, y - 0.012, 0.075), (x + 0.012, y + 0.012, RACK[1] - 0.015)) for x in (-0.528, 0.528) for y in (-0.132, 0.132)]
    out += [box((-0.60, -0.23, 0.030), (0.60, 0.23, 0.077)), *[turned([(0.030, TINY), (0.030, 0.012), (0.016, 0.031)], 20, (x, y, 0)) for x in (-0.52, 0.52) for y in (-0.17, 0.17)]]
    return merged(*out)


# a small crossover (a clean silhouette, no maker's face or badge): x forward, y left, metres
LONG, BROAD, TALL, BASE = 4.60, 1.855, 1.70, 2.69
SIDE = [(-2.27, 0.42), (-2.30, 0.62), (-2.28, 0.98), (-2.20, 1.14), (-1.99, 1.52), (-1.83, 1.645), (-1.20, 1.695), (-0.30, 1.690), (0.22, 1.640), (0.98, 1.155), (1.25, 1.085), (1.95, 0.985), (2.20, 0.880), (2.29, 0.700), (2.28, 0.430), (2.14, 0.300), (-2.10, 0.300)]
SIDE_GLASS = [(-1.86, 1.20), (-1.66, 1.545), (-1.15, 1.590), (-0.30, 1.585), (0.14, 1.545), (0.80, 1.135), (0.62, 1.120), (-1.10, 1.145)]
WHEELS_X = (-BASE / 2 - 0.02, BASE / 2 - 0.02)


def _poly(x, z, P):
    """Signed distance to a closed polygon, minus inside."""
    P = np.asarray(P, float)
    d, inside = np.full(x.shape, 1e9), np.zeros(x.shape, bool)
    for (ax, az), (bx, bz) in zip(P, np.roll(P, -1, 0)):
        ex, ez, wx, wz = bx - ax, bz - az, x - ax, z - az
        t = np.clip((wx * ex + wz * ez) / (ex * ex + ez * ez), 0, 1)
        d = np.minimum(d, np.hypot(wx - ex * t, wz - ez * t))
        inside ^= ((az > z) != (bz > z)) & (x < (bx - ax) * (z - az) / (bz - az + 1e-12) + ax)
    return np.where(inside, -d, d)


def _smax(a, b, k):
    h = np.clip(0.5 - 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h + k * h * (1 - h)


def _suv_f(P):
    x, y, z = P[..., 0], np.abs(P[..., 1]), P[..., 2]
    half = BROAD / 2 - 0.030 * np.clip((np.abs(x) - 1.45) / 0.85, 0, 1) ** 2 * 6 - np.clip(z - 1.02, 0, None) * 0.30 - 0.05 * np.clip((0.55 - z) / 0.3, 0, 1) ** 2
    half = half + 0.018 * np.exp(-(((z - 0.98) / 0.05) ** 2))  # a shoulder line
    f = _smax(_poly(x, z, SIDE), y - half, 0.10)
    for w in WHEELS_X:
        f = _smax(f, 0.405 - np.hypot(x - w, z - 0.350), 0.02)
    return f


@functools.lru_cache(maxsize=None)
def suv():
    """{"body": (V, F, slots), "tyres", "rims"} at full size; slots: 0 paint, 1 glass, 2 dark cladding, 3 lamps."""
    h = 0.036
    lo = np.array([-2.46, -1.06, 0.14])
    axes = [np.arange(a, b, h) for a, b in zip(lo, (2.46, 1.06, 1.86))]
    V, Q = TK.nets(_suv_f(np.stack(np.meshgrid(*axes, indexing="ij"), -1)), lo, h)
    e = 1e-3
    for _ in range(4):
        g = np.stack([(_suv_f(V + d) - _suv_f(V - d)) / (2 * e) for d in np.eye(3) * e], -1)
        V = V - np.clip(_suv_f(V)[:, None] * g / np.maximum((g * g).sum(1, keepdims=True), 1e-6), -h, h)
    C = V[Q].mean(1)
    x, y, z = C[:, 0], np.abs(C[:, 1]), C[:, 2]
    N = np.cross(V[Q[:, 2]] - V[Q[:, 0]], V[Q[:, 3]] - V[Q[:, 1]])
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    slot = np.zeros(len(Q), int)
    side = np.abs(N[:, 1]) > 0.62
    pillar = (np.abs(x + 0.52) < 0.040) | (np.abs(x + 1.30) < 0.050)
    slot[side & (_poly(x, z, SIDE_GLASS) < 0) & ~pillar] = 1
    slot[(N[:, 0] > 0.30) & (x > 0.24) & (x < 1.00) & (y < 0.66) & (z > 1.13) & (z < 1.63)] = 1
    slot[(N[:, 0] < -0.30) & (z > 1.16) & (z < 1.54) & (y < 0.62)] = 1
    arch = np.min([np.hypot(x - w, z - 0.350) for w in WHEELS_X], 0) < 0.455
    slot[(z < 0.475) | (arch & (z < 0.86))] = 2
    slot[(N[:, 0] > 0.35) & (z > 0.52) & (z < 0.80) & (y < 0.62)] = 2
    slot[(x > 1.98) & (z > 0.80) & (z < 0.925) & (y > 0.50)] = 3
    slot[(x < -2.10) & (z > 0.98) & (z < 1.16) & (y > 0.46)] = 3
    tyre = lathe([(0.225, -0.100), (0.330, -0.112), (0.352, -0.090), (0.352, 0.090), (0.330, 0.112), (0.225, 0.100)], 64, 1)
    rim = [lathe([(0.0, -0.060), (0.05, -0.064), (0.06, -0.050), (0.0, -0.040)], 24, 1), lathe([(0.205, -0.098), (0.226, -0.100), (0.226, 0.09), (0.205, 0.08)], 64, 1), lathe([(0.0, -0.028), (0.21, -0.028), (0.21, -0.020), (0.0, -0.020)], 48, 1)]
    for a in np.arange(5) * 72.0:
        spoke = prism([(-0.030, 0.03), (0.030, 0.03), (0.022, 0.212), (-0.022, 0.212)], 1, -0.080, -0.040)
        rim.append(turn(spoke, "y", a))
    rim = merged(*rim)
    at = [(w, s * (BROAD / 2 - 0.135), 0.352) for w in WHEELS_X for s in (-1, 1)]
    return {"body": (V, [tuple(int(i) for i in q) for q in Q], slot.tolist()), "tyres": merged(*[moved(tyre, p) for p in at]), "rims": merged(*[moved(rim if p[1] < 0 else flipped(rim, 1), p) for p in at])}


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
