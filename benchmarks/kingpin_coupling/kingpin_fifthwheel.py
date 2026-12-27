"""EP.75. The fifth wheel and its lock as numpy meshes, whole, sawn along the centreline, or with a window over the jaws. No Blender.

The lock: two jaws hinged on 12 mm pins ahead of the throat. Swung open, their tips stand clear of the kingpin's head; swung shut, they
meet behind its neck. Shut, their tails stand apart, and a wedge on a spring-loaded plunger slides in between them: they cannot open
until the plunger is drawn out. Coupling frame (kingpin_geom)."""

from __future__ import annotations

import functools
import math

import numpy as np

from . import kingpin_geom as K
from .kingpin_geom import (BAR_Y, FLOOR_Z, HEAD_D, JAW_Z, LIFT, LIP_Z, NECK_D, PIVOT, PIVOT_R, PLATE_X, PLATE_Y, PLUNGER_D, PLUNGER_Z, RAMP, RAMP_FROM, RIM, ROD_Y, SEAT_D, SKIN, SPRING_OD, STOP_Y, THROAT, TRUNNION, WINDOW,
                           bend, bolt, box, capsule2, merged, rrect, slab, tube, turned)

HOUSE_X, HOUSE_T, HOUSE_Y = 0.112, 0.010, (-0.110, 0.300)
OPEN = math.radians(23.0)
WEDGE_Y = (0.062, 0.112)


def outline(x, y):
    """The casting's plan: a rounded plate, open to the rear along the throat."""
    plate = rrect(x, y, (0.0, sum(PLATE_Y) / 2), (PLATE_X, (PLATE_Y[1] - PLATE_Y[0]) / 2), 0.19)
    half = np.interp(-y, (0.0, -K.FLARE[0], -PLATE_Y[0]), (THROAT, THROAT, K.FLARE[1]))
    throat = np.minimum(np.hypot(x, y) - THROAT, np.maximum(np.abs(x) - half, y))
    return np.maximum(plate, -throat)


def ramp(x, y):
    """The tail falls away at nine degrees: the ramps a trailer's plate climbs."""
    return np.clip(RAMP_FROM - np.asarray(y), 0, None) * RAMP


def _sides(kind):
    return {"full": (-1, 1), "window": (-1, 1), "half": (1,)}[kind]


def top_plate(kind="full"):
    """The greased top skin with its skirt, ribs, trunnion lugs and the lock's house below it."""
    def g(x, y):
        v = outline(x, y)
        if kind == "half":
            v = np.maximum(v, -x)
        if kind == "window":
            v = np.maximum(v, -np.maximum(np.abs(x) - WINDOW[0], np.maximum(WINDOW[1] - y, y - WINDOW[2])))
        return v

    def skirt(x, y):
        v = np.maximum(outline(x, y), -0.024 - outline(x, y))
        if kind == "half":
            v = np.maximum(v, -x)
        return np.maximum(v, -np.maximum(np.maximum(np.abs(x) - 0.108, y - 0.34), -0.12 - y)) if kind != "half" else np.maximum(v, -np.maximum(x - 0.108, np.maximum(y - 0.34, -0.12 - y)))
    lo, hi = (0.0 if kind == "half" else -PLATE_X - 0.01, PLATE_Y[0] - 0.01), (PLATE_X + 0.01, PLATE_Y[1] + 0.01)
    notch = lambda x, y: np.maximum(np.abs(y - BAR_Y) - 0.013, x)  # the release bar's way out under the skirt
    out = [slab(g, 2, -SKIN, 0.0, 0.0125, lo, hi, ramp), slab(lambda x, y: np.maximum(skirt(x, y), -notch(x, y)), 2, -RIM, -SKIN + 0.0005, 0.0125, lo, hi, ramp)]
    bars = []
    for s in _sides(kind):
        a = lambda u, v: tuple(sorted((s * u, s * v)))
        for y in (0.215, -0.215):  # ribs from the house out to the skirt
            x0, x1 = a(HOUSE_X + HOUSE_T - 0.001, 0.470)
            bars.append(((x0, y - 0.007, -0.062), (x1, y + 0.007, -SKIN + 0.0005)))
        for u, v in ((0.352, 0.384), (0.416, 0.448)):  # the lugs the plate rocks on
            x0, x1 = a(u, v)
            bars.append(((x0, -0.055, -0.113), (x1, 0.055, -SKIN + 0.0005)))
        x0, x1 = a(HOUSE_X, HOUSE_X + HOUSE_T)
        bars.append(((x0, HOUSE_Y[0], FLOOR_Z - 0.008), (x1, HOUSE_Y[1], -SKIN + 0.0005)))
    floor = ((0.0 if kind == "half" else -HOUSE_X - HOUSE_T + 0.0015, HOUSE_Y[0] + 0.0015, FLOOR_Z - 0.0065), (HOUSE_X + HOUSE_T - 0.0015, HOUSE_Y[1] - 0.0015, FLOOR_Z))  # (inset 1.5 mm inside the walls' outer faces, end faces and underside: no face of the floor lies on a face of the housing, so no z-fighting black square at its lower corners)
    out.append(merged(*[box(*b) for b in bars], box(*floor)))
    top = -SKIN + 0.0005 if kind != "window" else -0.026  # (in the window they are sawn lower, to look over)
    for y0, y1, r in ((0.150, 0.170, PLUNGER_D / 2 + LIFT), (STOP_Y, STOP_Y + 0.010, 0.0060 + LIFT)):  # the plunger's guide and the spring's stop, bored
        hole = lambda x, z, r=r: r - np.hypot(x, z - PLUNGER_Z)
        x0 = 0.0 if kind == "half" else -HOUSE_X - 0.001
        out.append(slab(lambda x, z: np.maximum(np.maximum(np.abs(x) - HOUSE_X - 0.001, -(x - x0)), np.maximum(np.maximum(z - top, FLOOR_Z - 0.0005 - z), hole(x, z))), 1, y0, y1, 0.0042,
                        (x0, FLOOR_Z - 0.001), (HOUSE_X + 0.001, top + 0.001)))
    for s in _sides(kind):  # hinge pins
        out.append(turned([(PIVOT_R, FLOOR_Z - 0.002), (PIVOT_R, -0.0335), (PIVOT_R + 0.004, -0.0335), (PIVOT_R + 0.004, -0.0285), (PIVOT_R + 0.002, -0.0275)], 32, (s * abs(PIVOT[0]), PIVOT[1], 0)))
        if kind == "full" or kind == "half":
            out.append(turned([(PIVOT_R, -0.030), (PIVOT_R, -SKIN + 0.0005)], 32, (s * abs(PIVOT[0]), PIVOT[1], 0)))
    if kind != "half":  # the bracket the release bar slides in, under the driver's-side skirt
        out.append(slab(lambda y, z: np.maximum(np.maximum(np.abs(y - BAR_Y) - 0.030, np.maximum(z + RIM - 0.012, -0.068 - z)), np.minimum(1, -np.maximum(np.abs(y - BAR_Y) - 0.0032, np.abs(z - PLUNGER_Z) - 0.0082))), 0, -0.500, -0.490, 0.0045,
                        (BAR_Y - 0.032, -0.070), (BAR_Y + 0.032, -0.030)))
        out.append(turned([(0.0035, BAR_Y - 0.030), (0.0035, BAR_Y + 0.030)], 16, (-0.5045, 0, -0.0360), 1))
        out.append(boxes_near_latch())
    return merged(*out)


def boxes_near_latch():
    return merged(*[box((-0.5085, BAR_Y + e - 0.003, -0.0400), (-0.4990, BAR_Y + e + 0.003, -0.0320)) for e in (-0.0262, 0.0262)])


def mount(kind="full"):
    """The trunnions, their brackets, and the plate bolted down on both frame rails: 8 M16 a side."""
    out, x, z = [], TRUNNION[0], TRUNNION[2]
    foot = 1.0552 - K.KP[2]  # the rails' top flange, in this frame
    for s in _sides(kind):
        a = lambda u, v: tuple(sorted((s * u, s * v)))
        x0, x1 = a(x - 0.0155, x + 0.0155)
        hump = [(0.30 * math.cos(t) * 0.58, foot + 0.012 + 0.0) for t in (0,)]
        side = [(-0.175, foot + 0.011), (0.175, foot + 0.011), (0.085, -0.098), (0.046, -0.054), (0.0, -0.044), (-0.046, -0.054), (-0.085, -0.098)]
        out.append(K.prism(side, 0, x0, x1))
        out.append(turned([(0.0, s * (x - 0.056)), (0.017, s * (x - 0.056)), (0.020, s * (x - 0.053)), (0.020, s * (x + 0.053)), (0.017, s * (x + 0.056)), (0.0, s * (x + 0.056))][:: s], 40, (0, 0, z), 0))
        x0, x1 = a(0.362, 0.486)
        out.append(box((x0, -0.262, foot), (x1, 0.262, foot + 0.012)))
        for y in (-0.232, -0.178, -0.124, -0.070, 0.070, 0.124, 0.178, 0.232):
            c = (s * 0.4635, y, foot + 0.012)
            out += [turned([(0.0155, 0.0), (0.0155, 0.003), (0.0, 0.003)], 24, c), bolt((c[0], c[1], c[2] + 0.0045), 0.0135, 0.013), turned([(0.0078, 0.014), (0.0078, 0.026), (0.0068, 0.028), (0.0, 0.028)], 16, c)]
    x0 = 0.0 if kind == "half" else -0.365
    out.append(box((x0, -0.215, foot), (0.365, 0.215, foot + 0.011)))
    return merged(*out)


# ---------------------------------------------------------------- the jaws


def jaw_region(x, y, lower=False):
    """The left jaw's plan, shut (negative inside): a claw round the neck, a boss on its hinge, a tail for the wedge."""
    bore = (HEAD_D / 2 + 0.0009) if lower else SEAT_D / 2
    r = np.hypot(x, y)
    ang = np.degrees(np.arctan2(y, -x))  # 0 on the left, + toward the front
    claw = np.maximum(r - 0.0610, x + LIFT / 2)
    claw = np.maximum(claw, (ang - (12 if lower else 30)) * np.radians(1) * np.maximum(r, 1e-6))
    arm = capsule2(x, y, (-0.0475, 0.004), PIVOT, 0.0178)
    tail = capsule2(x, y, PIVOT, (-0.0364, 0.1000), 0.0142)
    k = 0.010
    f = claw
    for q in (arm, tail):
        h = np.clip(0.5 + 0.5 * (q - f) / k, 0, 1)
        f = q * (1 - h) + f * h - k * h * (1 - h)
    f = np.maximum(f, bore - r)
    f = np.maximum(f, np.where(y > 0.055, x + 0.0220, -1.0))  # the tail's flat face for the wedge
    f = np.maximum(f, x + LIFT / 2)
    return np.maximum(f, PIVOT_R + LIFT - np.hypot(x - PIVOT[0], y - PIVOT[1]))


def lip(n=40, bevel=0.0015, run=0.14):
    """The lip on the left jaw's rear: the foot's own bore (it clears the head, so it clears the narrower shoulder), from the seam 76
    degrees round. Its top edge is chamfered (bevel) and its far end eases down onto the jaw top over `run` radians: no square step.
    At the seam the chamfer dies away so the two halves close on a hairline, not a V-groove."""
    ri, ro = HEAD_D / 2 + 0.0009, 0.0610
    t0, t1 = math.asin(LIFT / 2 / ri), math.radians(76)
    t = np.linspace(t0, t1, n)
    zlo = JAW_Z[2] - 0.0004
    e = np.clip((t1 - t) / run, 0.0, 1.0)
    zhi = JAW_Z[2] + (LIP_Z - JAW_Z[2]) * (e * e * (3 - 2 * e))
    seam = 0.02 + 0.98 * np.clip((t - t0) / 0.085, 0.0, 1.0) ** 0.7  # (0.03 mm at the seam, full by 5 degrees: no zero-width face)
    b = np.minimum(bevel * seam, 0.6 * (zhi - zlo))
    rings = [(ri * np.ones(n), np.full(n, zlo)), (ro * np.ones(n), np.full(n, zlo)), (ro * np.ones(n), zhi - b), (ro - b, zhi), (ri * np.ones(n), zhi)]
    V = np.concatenate([np.stack([-r * np.sin(t), -r * np.cos(t), z], 1) for r, z in rings])
    a, b_, m, d, c = (k * n for k in range(5))  # inner bottom, outer bottom, outer chamfer start, outer top, inner top
    F = [q for i in range(n - 1) for q in ((a + i, a + i + 1, b_ + i + 1, b_ + i), (b_ + i, b_ + i + 1, m + i + 1, m + i), (m + i, m + i + 1, d + i + 1, d + i),
                                             (c + i, d + i, d + i + 1, c + i + 1), (a + i, c + i, c + i + 1, a + i + 1))]
    F += [(a, b_, m, d, c), (a + n - 1, c + n - 1, d + n - 1, m + n - 1, b_ + n - 1)]
    return V, [f[::-1] for f in F]


@functools.lru_cache(maxsize=None)
def jaw(side):
    """One jaw, shut, about the coupling's origin; its foot is bored wide, to close round the head as well, and so is the lip on its
    rear, which stands up round the shoulder: with the jaws shut nobody behind them sees the pin."""
    parts = [slab(lambda x, y, q=q: jaw_region(x, y, q), 2, a, b, 0.0036, (-0.084, -0.064), (0.004, 0.118)) for q, a, b in ((True, JAW_Z[0], JAW_Z[1] + 0.0018), (False, JAW_Z[1] - 0.0004, JAW_Z[2]))]
    parts.append(lip())
    V, F = merged(*parts)
    return (V, F) if side < 0 else (V * (-1, 1, 1), [tuple(f[::-1]) for f in F])


@functools.lru_cache(maxsize=None)
def _jaw_points(lower):
    P, _ = K.sheet(lambda x, y: jaw_region(x, y, lower), 0.003, (-0.084, -0.064), (0.004, 0.118))
    return P


def swung(P, theta):
    """The left jaw's plan points opened by theta about its hinge."""
    c, s = math.cos(theta), math.sin(theta)
    q = P - PIVOT
    return np.stack([q[:, 0] * c + q[:, 1] * s, -q[:, 0] * s + q[:, 1] * c], 1) + PIVOT


def pin_clearance(theta, y):
    """The gap (m) between the left jaw opened by theta and the kingpin standing y ahead of its seat (behind: negative)."""
    out = []
    for lower, d in ((False, NECK_D), (True, HEAD_D)):
        out.append(np.hypot(*(swung(_jaw_points(lower), theta) - (0.0, y)).T).min() - d / 2)
    return float(min(out))


def tails_gap(theta):
    """The room between the two open jaws' tails."""
    return float(-2 * max(swung(_jaw_points(q), theta)[:, 0].max() for q in (False, True)))


# ---------------------------------------------------------------- the plunger, its spring, the release


def plunger():
    """The wedge, the 30 mm plunger behind it and the stem that runs through the spring, home."""
    y0, y1 = WEDGE_Y
    w = 0.0218
    wedge = K.prism([(-0.0125, y0), (0.0125, y0), (w, y0 + 0.019), (w, y1 - 0.002), (w - 0.002, y1), (-w + 0.002, y1), (-w, y1 - 0.002), (-w, y0 + 0.019)], 2, PLUNGER_Z - 0.0135, PLUNGER_Z + 0.0135)
    r = PLUNGER_D / 2
    rod = turned([(0.0, y1 - 0.004), (r, y1 - 0.004), (r, ROD_Y - 0.002), (r - 0.002, ROD_Y), (0.0, ROD_Y)][::-1], 56, (0, 0, PLUNGER_Z), 1)
    stem = turned([(0.0, ROD_Y - 0.004), (0.0060, ROD_Y - 0.004), (0.0060, 0.332), (0.0050, 0.333), (0.0, 0.333)][::-1], 32, (0, 0, PLUNGER_Z), 1)
    return merged(wedge, rod, stem)


def spring():
    """The coil at its home length, from the plunger's end (y = 0 here) to the stop wall; drawn back, it is scaled along y."""
    L, r, w, turns = STOP_Y - ROD_Y, SPRING_OD / 2 - 0.0016, 0.0016, 8
    t = np.linspace(0, 1, turns * 28 + 1)
    a = 2 * math.pi * turns * t
    ends = 0.10
    y = w + (L - 2 * w) * np.clip((t - ends / turns) / (1 - 2 * ends / turns), 0, 1)
    return tube(np.stack([r * np.cos(a), y, r * np.sin(a)], 1), w, 10)


def release_bar():
    """A flat bar slotted round the plunger's stem (the slot is its free travel), out through the skirt to a hand-sized loop."""
    z = PLUNGER_Z
    y0, y1 = BAR_Y - 0.003, BAR_Y + 0.003
    bar = slab(lambda x, q: np.maximum(np.maximum(x - 0.062, -0.532 - x), np.maximum(np.abs(q - z) - np.where(x > -0.075, 0.0140, 0.0080), 0.0062 - np.hypot(x - np.clip(x, 0.0, 0.040), q - z))), 1, y0, y1, 0.0048, (-0.533, z - 0.016), (0.063, z + 0.016))
    grip = tube(bend([(-0.520, BAR_Y, z), (-0.540, BAR_Y - 0.004, z), (-0.556, BAR_Y - 0.060, z), (-0.632, BAR_Y - 0.060, z), (-0.632, BAR_Y + 0.060, z), (-0.556, BAR_Y + 0.060, z), (-0.540, BAR_Y + 0.004, z), (-0.520, BAR_Y, z)], 0.020, 7), 0.0080, 20)
    lug = box((-0.5118, BAR_Y - 0.0110, z - 0.0078), (-0.5030, BAR_Y + 0.0110, z + 0.0050))
    return merged(bar, grip, lug)


LATCH_HINGE = (-0.5145, BAR_Y, -0.0360)


def latch():
    """The safety latch: a forked flap hanging over the bar, outside its lug (its own frame: the hinge)."""
    fork = slab(lambda y, z: np.maximum(rrect(y, z, (0, -0.0125), (0.0195, 0.0175), 0.004), -np.maximum(np.abs(y) - 0.0040, z + 0.0050)), 0, -0.0018, 0.0022, 0.0030, (-0.021, -0.031), (0.021, 0.006))
    knuckle = turned([(0.0036, -0.0225), (0.0060, -0.0225), (0.0060, 0.0225), (0.0036, 0.0225)], 24, (0.0100, 0, 0), 1, closed=True)
    link = box((0.0010, -0.0190, -0.0020), (0.0070, 0.0190, 0.0042))
    return merged(fork, knuckle, link)


# ---------------------------------------------------------------- grease


def _streak(xc0, yc, L, half_w, hh, lean):
    """One finger-wide streak of the smear: a flat film along y (on z = 0) with a soft, nearly square end at both sides, a flat top that
    falls to nothing at its edges with no slope and no wall (the film ends in the steel itself: nothing to catch a light) and an underside
    0.4 mm inside the plate."""
    u = np.linspace(-1.0, 1.0, 41)
    ys = yc + 0.5 * L * u
    blunt = np.clip(1.0 - np.abs(u) ** 3.0, 0.0, 1.0) ** 0.5
    fat = 1.0 + 0.18 * np.sin(ys * 61 + 0.7 + xc0 * 100) + 0.10 * np.sin(ys * 133 + 2.3)
    Wd = half_w * fat * blunt
    Hh = hh * (0.45 + 0.55 * blunt) * (1.0 + 0.12 * np.sin(ys * 71 + 0.9 + xc0 * 60))
    xc = xc0 + lean * ys + 0.0015 * np.sin(ys * 97 + 1.1)
    xi = np.linspace(-1.0, 1.0, 15)
    X = xc[:, None] + Wd[:, None] * xi[None, :]
    Y = np.repeat(ys[:, None], len(xi), 1)
    Zt = Hh[:, None] * np.clip(1.0 - xi[None, :] ** 2, 0.0, 1.0) ** 2.0
    Zb = -0.0004 * np.clip(1.0 - xi ** 2, 0.0, 1.0)[None, :] * blunt[:, None]
    top = np.stack([X, Y, Zt], -1).reshape(-1, 3)
    bot = np.stack([X, Y, Zb], -1).reshape(-1, 3)
    ny, nx = len(u), len(xi)
    n = ny * nx
    f = [(i * nx + j, (i + 1) * nx + j, (i + 1) * nx + j + 1, i * nx + j + 1) for i in range(ny - 1) for j in range(nx - 1)]
    fb = [tuple(n + k for k in q[::-1]) for q in f]
    ring = [j for j in range(nx)] + [i * nx + nx - 1 for i in range(1, ny)] + [(ny - 1) * nx + j for j in range(nx - 2, -1, -1)] + [i * nx for i in range(ny - 2, 0, -1)]
    rim = [(ring[(k + 1) % len(ring)], ring[k], ring[k] + n, ring[(k + 1) % len(ring)] + n) for k in range(len(ring))]
    return np.concatenate([top, bot]), f + fb + rim


def bead(length=0.23, w=0.029, h=0.0038):
    """The smear the trailer's plate drags off the fifth wheel: a thin film lying on the plate (its own frame: along y, on z = 0) in four
    finger-wide streaks dragged along the wipe — each of its own length, width and drift — so the smear reads as streaks of grease wiped
    over the steel, not one piece cut out of something. Under 1.5 mm thick (a film, not a roll), some 55 mm across, no edge wall to catch a light."""
    k = w / 0.029
    return merged(*[
        _streak(-0.017, -0.030, 0.150, 0.0096 * k, 0.30 * h, 0.020),
        _streak(-0.006, -0.005, 0.175, 0.0115 * k, 0.36 * h, -0.015),
        _streak(0.008, 0.015, 0.140, 0.0104 * k, 0.30 * h, 0.010),
        _streak(0.019, -0.020, 0.105, 0.0080 * k, 0.24 * h, 0.030),
    ])


def lip_grease():
    """What the trailer's plate has squeezed off the wheel into the throat: a roll lying on the shut jaws' lip, across the slit under the
    coupler plate, edge to edge of the throat."""
    x = np.linspace(-THROAT + 0.0006, THROAT - 0.0006, 64)
    mid = -np.sqrt(0.0535 ** 2 - x ** 2)
    fat = 0.0052 + 0.0011 * np.sin(x * 210) * np.sin(x * 95 + 1) + 0.0006 * np.sin(x * 520 + 2)
    lo, hi = K.LIP_Z + LIFT, -LIFT
    a = np.linspace(0, 2 * math.pi, 20, endpoint=False)
    sq = lambda v: np.sign(v) * np.abs(v) ** 0.6  # (pressed flat between the two steels)
    V = np.stack([np.repeat(x[:, None], 20, 1), mid[:, None] + fat[:, None] * sq(np.cos(a)), np.repeat(((lo + hi) / 2 + (hi - lo) / 2 * sq(np.sin(a)))[None], 64, 0)], -1).reshape(-1, 3)
    F = [(i * 20 + k, i * 20 + (k + 1) % 20, (i + 1) * 20 + (k + 1) % 20, (i + 1) * 20 + k) for i in range(63) for k in range(20)]
    return V, F + [tuple(range(20))[::-1], tuple(range(63 * 20, 64 * 20))]
