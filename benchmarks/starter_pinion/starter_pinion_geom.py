"""EP.83. The pre-engaged starter motor (magnets, armature, planetary set, helical spline, roller clutch, ten-tooth gear, solenoid, shift
lever), the 130-tooth ring on its flywheel, a heavy engine, an ignition switch and the diagram's own marks, as plain numpy meshes.

Written in the starter's own millimetres; the bench is built SCALE times as large (the films' convention), the same meshes stand in the real
car at their real size. The unit's frame: x along the starter's shaft (motor at -x, gear at +x, the big ring's near face at x = 0), z up to
the crankshaft, the saw's plane at y = 0: every housing is REALLY cut there (its near half is not in the mesh, the cut faces are their own
material); what turns is whole.

Teeth are involutes (module 2.2, 20 degrees; 10 teeth shifted +0.45, 130 teeth shifted -0.45) with 0.4 mm of play at the pitch circle. The
inner planetary set is 12 / 24 / 60 teeth: exactly 6 : 1. Module, shifts, lengths, the helix and the ramps are illustrative, not one
maker's part; the numbers the film says are in examples/episodes/ep83-facts."""

from __future__ import annotations

import functools
import math

import numpy as np

from benchmarks.detail import geom as DG
from benchmarks.muffler_drain.muffler_geom import box, grid, join, lathe, moved, prism, ring, rot, sweep
from benchmarks.turbocharger.turbo_geom import LIFT, merge, plain, shift, xprism

from . import starter_pinion_cut as cut

SCALE = 2.5
MM = 0.001
K = SCALE * MM  # metres of the bench to a part's millimetre
TAU = 2 * math.pi
AXIS = 112.0  # the starter shaft's height over the floor (mm)

# ---------------------------------------------------------------- the numbers

M2, ALPHA = 2.2, math.radians(20.0)
Z1, Z2 = 10, 130  # the little gear's teeth, the ring's (Bosch prints this pair as its example)
SHIFT = 0.45
PLAY = 0.4  # mm between two flanks at the pitch circle
R1, R2 = M2 * Z1 / 2, M2 * Z2 / 2
CENTRE = R1 + R2  # 154: the crankshaft stands this far over the starter's shaft
TIP1, ROOT1 = 13.9, 9.35
TIP2, ROOT2 = R2 + M2 * (1 - SHIFT), R2 - M2 * (1.25 + SHIFT)
PITCH1, PITCH2 = 360.0 / Z1, 360.0 / Z2
FLANK = math.degrees((PLAY / 2 - LIFT) / R1)  # degrees the little gear turns from the middle of its play until a flank touches

ZS, ZP, ZA = 12, 24, 60  # sun, planet, internal ring (module 1)
R_PLANET = (ZS + ZP) / 2
RATIO = 1 + ZA / ZS  # 6

TOUCH, FULL = 4.0 - LIFT, 17.0  # mm the drive slides: until its teeth meet the ring's face, and home
LEAD = 122.0  # mm along the shaft for one turn of the helical spline
FACE = (-19.0, -4.0)  # the little gear's teeth at rest
RING_X = (0.0, 12.0)
SPLINE = (-114.0, -64.0)
SHELL = (-64.0, -44.0)  # the clutch's shell at rest
COLLAR = (-94.0, -87.0)  # the guide collar at rest
SPRING_LEN = SHELL[0] - COLLAR[1] - 2 * LIFT
R_IN, R_ROLL, N_ROLL = 12.0, 3.0, 6  # the one-way clutch: inner race, roller, how many
R_LOCK = R_IN + R_ROLL + LIFT
FREE_DEG = 15.0  # degrees a roller goes from jammed to free
SHELL_R = 25.0

PIVOT = (-82.0, -47.0)  # the lever's pin (x, z)
ARM_UP, ARM_DOWN = 27.0, 20.7
SOL_Z = -75.0  # the solenoid's own axis
BRIDGE_X, HEADS_X = -178.0, -185.06  # the contact bridge's right face at rest; the contact heads' right face
BRIDGE_T = 3.0
CORE_X = -153.16  # the core's face: where the plunger stops
ROD_X = -149.1  # the contact rod's end at rest: the plunger meets it on its way

CRANK_FRONT = 35.0  # degrees the crankshaft leans back over the starter in an engine
FLYWHEEL_R = 132.0

# ---------------------------------------------------------------- small tools


def polar(r, a):
    """(y, z) at radius r, a radians round from straight up toward the back (+y)."""
    return np.stack([np.asarray(r) * np.sin(a), np.asarray(r) * np.cos(a)], -1)


def sector(loop, a0=0.0, a1=180.0, n=48, x_axis=True):
    """A closed outline [(x, r)] turned round the x axis from a0 to a1 degrees (0 up, 90 back, 180 down): a housing with its near half
    really gone. Slot 0 its skin, slot 1 the two sawn faces."""
    q = np.radians(np.linspace(a0, a1, n + 1))
    P = np.array([[(x, r * math.sin(a), r * math.cos(a)) for x, r in loop] for a in q])
    V, F = grid(P, close_v=True)
    m = len(loop)
    caps = [tuple(range(m))[::-1], tuple(n * m + i for i in range(m))]
    return V, F + caps, [0] * len(F) + [1, 1]


def whole(loop, n=64):
    """The same outline turned all the way round."""
    q = np.radians(np.linspace(0, 360, n, endpoint=False))
    P = np.array([[(x, r * math.sin(a), r * math.cos(a)) for x, r in loop] for a in q])
    return grid(P, close_u=True, close_v=True)


def bar(profile, n=48):
    """A solid turned bar along x: [(x, r)] from its left end to its right."""
    return lathe([(r, x) for x, r in profile], n, "x")


def rect(x0, x1, r0, r1, c=0.0):
    """A ring's outline with its outer corners cut."""
    return [(x0, r0), (x1, r0), (x1, r1 - c), (x1 - c, r1), (x0 + c, r1), (x0, r1 - c)] if c else [(x0, r0), (x1, r0), (x1, r1), (x0, r1)]


def extrude(yz, x0, x1, slots=None):
    """An outline in (y, z) carried from x0 to x1."""
    n = len(yz)
    V = np.array([(x, y, z) for x in (x0, x1) for y, z in yz])
    F = [tuple(range(n)), tuple(range(n, 2 * n))[::-1]] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    return V, F


def sawn_at_y0(mesh, slot=1):
    """Faces that lie in the saw's plane get the sawn metal."""
    V, F = np.asarray(mesh[0], float), mesh[1]
    old = mesh[2] if len(mesh) == 3 else [0] * len(F)
    return V, F, [slot if max(abs(V[i][1]) for i in f) < 1e-6 else o for f, o in zip(F, old)]


def slot(mesh, k):
    return mesh[0], mesh[1], [k] * len(mesh[1])


def inv(a):
    return math.tan(a) - a


def half_width(z, m, x, r, play):
    """Half a tooth's angle (radians) at radius r: an involute tooth thinned by half the play."""
    rp, s = m * z / 2, math.pi * m / 2 + 2 * x * m * math.tan(ALPHA) - play / 2
    rb = rp * math.cos(ALPHA)
    if r <= rb:
        return s / (2 * rp) + inv(ALPHA)
    return s / (2 * rp) + inv(ALPHA) - inv(math.acos(rb / r))


def tooth_profile(z, m, x, tip, root, play, flank=6):
    """One tooth as [(angle from its middle, radius)], from the foot of its one side over its tip to the foot of the other (radians)."""
    rs = np.linspace(root, tip, flank)
    left = [(-half_width(z, m, x, float(r), play), float(r)) for r in rs]
    return left + [(-a, r) for a, r in left[::-1]]


def gear_loop(z, m, x, tip, root, play, flank=6, teeth=None):
    """The whole wheel's outline: [(angle, radius)], a tooth's middle at angle 0."""
    one, out = tooth_profile(z, m, x, tip, root, play, flank), []
    for i in (range(z) if teeth is None else teeth):
        c = TAU * i / z
        out += [(c + a, r) for a, r in one]
    return out


def gear_wheel(outline, bore, x0, x1, chamfer=0.0, back=0.0):
    """A toothed wheel from its outline, bored. chamfer: how far (mm) the front ends of its teeth taper: narrower and lower over that length
    (the little gear's way in); its front face is at x1."""
    a, r = (np.array(v) for v in zip(*outline))
    n = len(a)
    rows = [(x0, r, 0.0)]
    if chamfer:
        low = r - np.where(r > r.min() + 0.5, 0.55 * chamfer * (r - r.min()) / (r.max() - r.min()), 0.0)
        rows += [(x1 - chamfer, r, 0.0), (x1, low, 0.30 * chamfer)]
    else:
        rows += [(x1, r, 0.0)]
    pitch, P = TAU / _count(outline), []
    for x, rr, thin in rows:
        mid = np.round(a / pitch) * pitch
        aa = mid + (a - mid) * (1 - thin * 0.20) if thin else a
        P.append(np.column_stack([np.full(n, x), rr * np.sin(aa), rr * np.cos(aa)]))
    one = n // _count(outline)  # (round the bore the points of a tooth stand evenly: under one another a radial flank would fold its strip of the face to nothing, which shows as a crack)
    q = a[0] + np.concatenate([i * pitch + np.linspace(0.0, a[one - 1] - a[0], one) for i in range(_count(outline))])
    P.append(np.column_stack([np.full(n, x1), bore * np.sin(q), bore * np.cos(q)]))
    P.append(np.column_stack([np.full(n, x0), bore * np.sin(q), bore * np.cos(q)]))
    return grid(np.array(P), close_u=True, close_v=True)


def _count(outline):
    r = np.array([v[1] for v in outline])
    return int(np.sum((r == r.max()) & (np.roll(r, 1) == r.max())))


# ---------------------------------------------------------------- the little gear, the big ring


def pinion_loop():
    return gear_loop(Z1, M2, SHIFT, TIP1, ROOT1, PLAY, 7)


BORE = 6.35  # the drive's own bushing on the shaft
TAPER = 2.0  # mm of the teeth's front ends that taper: their way in
NOSE_R = 6.3


def pinion():
    """The ten teeth, their long neck, and at its other end the clutch's inner race: one piece of hardened steel, bored for the shaft."""
    teeth = gear_wheel(pinion_loop(), BORE + 0.6, *FACE, chamfer=TAPER)
    neck = whole([(SHELL[0] + 2.4, BORE), (FACE[1] - 1.0, BORE), (FACE[1] - 1.0, BORE + 0.6), (FACE[0] - 0.01, BORE + 0.62), (FACE[0] - 0.01, 9.0), (FACE[0] - 2.0, 9.2), (SHELL[1] - 2.4, 9.2), (SHELL[1] - 2.7, R_IN), (SHELL[0] + 2.4, R_IN)], 72)
    return join(teeth, neck)


def ring_loop():
    return gear_loop(Z2, M2, -SHIFT, TIP2, ROOT2, PLAY, 5)


def ring_gear():
    """The toothed ring, shrunk on the flywheel: 130 teeth, the near ends of them cut back a little (where the little gear comes in)."""
    a, r = (np.array(v) for v in zip(*ring_loop()))
    low = r - np.where(r > ROOT2 + 0.5, 0.8 * (r - ROOT2) / (TIP2 - ROOT2), 0.0)
    x0, x1 = RING_X
    P = [np.column_stack([np.full(len(a), x), q * np.sin(a), q * np.cos(a)]) for x, q in ((x0, low), (x0 + 1.4, r), (x1, r))]
    P += [np.column_stack([np.full(len(a), x), np.full(len(a), FLYWHEEL_R + LIFT) * np.sin(a), (FLYWHEEL_R + LIFT) * np.cos(a)]) for x in (x1, x0)]
    return grid(np.array(P), close_u=True, close_v=True)


def flywheel():
    """A cast disc with its hub, a turned face, six lightening holes drawn as dished rings, a circle of bolts."""
    R = FLYWHEEL_R
    disc = whole([(-1.6, 22.0), (-1.6, 40.0), (1.0, 46.0), (1.0, 100.0), (-1.0, 106.0), (-1.0, R - 3.0), (0.4, R - 1.6), (0.4, R), (11.6, R), (13.2, R - 1.6), (13.2, 112.0), (15.0, 110.0), (15.0, 60.0), (12.0, 54.0), (12.0, 22.0)], 128)
    bosses = [moved(whole([(0.6, 9.0), (-2.2, 9.0), (-2.2, 12.5), (0.6, 14.0)], 24), (0, 74.0 * math.sin(q), 74.0 * math.cos(q))) for q in np.radians(np.arange(6) * 60.0 + 30.0)]
    bolts = moved(DG.circle(DG.hex_bolt(9, 0, axis="x", detail=0.25), 31.0, 6), R=np.diag([-1.0, 1.0, 1.0]))
    return merge(plain(disc), *[plain(b) for b in bosses], slot(shift((bolts[0], [tuple(f)[::-1] for f in bolts[1]]), (-1.6 - LIFT, 0, 0)), 1))


def crank_stub():
    """The crankshaft's end: it carries the flywheel, and turns in the plate."""
    return bar([(-52.0, 0.0), (-52.0, 18.0), (-50.0, 19.98), (-10.0, 19.98), (-10.0, 21.98), (12.6, 21.98), (12.6, 0.0)], 64)


# ---------------------------------------------------------------- shaft, spline, clutch


def output_shaft():
    """Hardened and turned: the carrier's disc with three pins, a bearing seat, the helical spline, the nose the little gear slides on."""
    seat = bar([(-130.0, 0.0), (-130.0, 24.6), (-126.0, 24.6), (-126.0, 9.0), (-125.0, 7.98), (-115.0, 7.98), (-114.0, 8.2), (-113.98, 0.0)], 64)
    pins = [moved(bar([(-142.4, 0.0), (-142.4, 3.2), (-129.99, 3.2), (-129.99, 0.0)], 18), (0, R_PLANET * math.sin(q), R_PLANET * math.cos(q))) for q in np.radians([0.0, 120.0, 240.0])]
    nose = bar([(SPLINE[1] - 0.01, 0.0), (SPLINE[1] - 0.01, 8.0), (SPLINE[1] + 1.4, NOSE_R), (13.9, NOSE_R), (13.9, 5.5), (15.4, 5.5), (15.4, NOSE_R), (17.4, NOSE_R - 0.8), (17.4, 0.0)], 48)
    return join(seat, spline(), nose, *pins)


N_SPLINE, SPLINE_R = 8, (7.7, 10.0)


def spline():
    """Eight helical splines: rounded lands, wound once in LEAD."""
    n, out = 128, []
    a = np.linspace(0, TAU, n, endpoint=False)
    w = np.cos(N_SPLINE * a)
    r = SPLINE_R[0] + (SPLINE_R[1] - SPLINE_R[0]) * np.clip(0.5 + 1.9 * w, 0.0, 1.0)
    xs = np.linspace(*SPLINE, 45)
    for i, x in enumerate(xs):
        k = min(1.0, (x - SPLINE[0]) / 1.4, (SPLINE[1] - x) / 1.4) if i in (0, len(xs) - 1) else 1.0
        rr = SPLINE_R[0] + (r - SPLINE_R[0]) * max(k, 0.35)
        q = a + twist(x)
        out.append(np.column_stack([np.full(n, x), rr * np.sin(q), rr * np.cos(q)]))
    V, F = grid(np.array(out), close_v=True)
    return V, F + [tuple(range(n))[::-1], tuple((len(xs) - 1) * n + i for i in range(n))]


def twist(x):
    """Radians the splines have wound at x (a screw that a drive sliding forward turns round, in the motor's own way)."""
    return TAU * (np.asarray(x, float) - SPLINE[0]) / LEAD


def twist_deg(travel):
    """Degrees the drive turns on the shaft while it slides `travel` mm forward."""
    return 360.0 * travel / LEAD


def ramp_r(deg):
    """The ramp's radius over a pocket, by degrees from where the roller jams (0) to where it is free (FREE_DEG) and past both."""
    d = np.asarray(deg, float)
    return R_LOCK + R_ROLL + 0.08 + 0.075 * d + 0.0006 * np.maximum(d, 0.0) ** 2


POCKET = (-13.0, 33.0)  # degrees of a pocket round its jam point, from the narrow end to the spring's seat


def bore_r(a_deg, phase=0.0):
    """The shell's bore (mm) at an angle (degrees, 0 up, toward the back), its pockets turned back by phase degrees. The pockets open to -a:
    the way the motor turns (a turning shaft carries a point to smaller a)."""
    d = -(np.asarray(a_deg, float) + phase)
    d = (d - POCKET[0]) % (360.0 / N_ROLL) + POCKET[0]
    land = R_IN + 0.30
    r = np.where((d > POCKET[0]) & (d < POCKET[1]), ramp_r(d), land)
    return r


def _bore_angles(phase, a0, a1, close):
    """Angles that follow the pockets' steps: both sides of every step, an even net between."""
    e, out = 0.02, []
    for i in range(-1, N_ROLL + 2):
        for edge in POCKET:
            c = -(edge + i * 360.0 / N_ROLL) - phase
            out += [c - e, c + e]
        out += list(-(np.linspace(POCKET[0] + 1, POCKET[1] - 1, 12) + i * 360.0 / N_ROLL) - phase) + list(-(np.linspace(POCKET[1] + 1.5, POCKET[0] + 360 / N_ROLL - 1.5, 4) + i * 360.0 / N_ROLL) - phase)
    out = np.array(out)
    if close:
        return np.unique(np.round(out % 360.0, 5))
    out = np.concatenate([out + k * 360.0 for k in (-1, 0, 1)])
    return np.unique(np.round(np.concatenate([[a0, a1], out[(out > a0 + 1e-3) & (out < a1 - 1e-3)]]), 5))


def shell_ring(x0, x1, phase=0.0, outer=SHELL_R):
    """The shell where its pockets are, all the way round."""
    a = _bore_angles(phase, 0, 360, True)
    q, r = np.radians(a), bore_r(a, phase)
    P = [np.column_stack([np.full(len(a), x), rr * np.sin(q), rr * np.cos(q)]) for x, rr in ((x0, r), (x1, r), (x1, np.full(len(a), outer)), (x0, np.full(len(a), outer)))]
    return grid(np.array(P), close_u=True, close_v=True)


SLEEVE_R = 13.0


def clutch_shell():
    """The clutch's outer part, closed: a turned cup, the sleeve behind it that rides on the helical spline, a rolled front cover."""
    x0, x1 = SHELL
    cup = whole([(-95.2, 10.02), (x0 + 2.0, 10.02), (x0 + 2.0, 17.5), (x1 - 1.0, 17.5), (x1 - 1.0, 9.6), (x1, 9.6), (x1, SHELL_R - 1.6), (x1 - 1.6, SHELL_R), (x1 - 5.0, SHELL_R), (x1 - 5.4, SHELL_R - 0.8), (x1 - 6.6, SHELL_R - 0.8), (x1 - 7.0, SHELL_R),
                 (x0 + 2.0, SHELL_R), (x0, SHELL_R - 2.0), (x0, SLEEVE_R), (-94.0, SLEEVE_R), (-94.0, 11.6), (-95.2, 11.6)], 96)
    return cup


OPEN = (-118.0, 32.0)  # degrees of the shell left out in its cutaway: from the front to a little past straight up


def shell_open(phase=0.0):
    """The same clutch sawn open: a window toward the lens through which its rollers, springs and ramps are seen. The window stands still, the
    pockets turn past it (so this mesh is made again for every turn). Of the wall behind each pair of springs the saw has left a thin rail on the
    cup's floor, for them to stand on. Slot 0 skin, slot 1 sawn, slot 2 the pockets."""
    x0, x1 = SHELL
    a0, a1 = OPEN[1], 360.0 + OPEN[0]
    a = _fixed(phase, a0, a1)
    q, r = np.radians(a), bore_r(a, phase)
    n = len(a)
    loop = ((x0 + 2.0, r), (x1 - 2.2, r), (x1 - 2.2, np.full(n, SHELL_R)), (x0 + 2.0, np.full(n, SHELL_R)))
    P = np.array([np.column_stack([np.full(n, x), rr * np.sin(q), rr * np.cos(q)]) for x, rr in loop])
    V, F = grid(P, close_u=True)
    F += [tuple(k * n for k in range(4)), tuple(k * n + n - 1 for k in range(4))[::-1]]
    slots = [2] * (n - 1) + [1] * (n - 1) + [0] * (n - 1) + [1] * (n - 1) + [1, 1]
    back = whole([(-95.2, 10.02), (x0 + 2.0 - LIFT, 10.02), (x0 + 2.0 - LIFT, SHELL_R - 0.4), (x0 + 1.0, SHELL_R), (x0, SHELL_R - 1.2), (x0, SLEEVE_R), (-94.0, SLEEVE_R), (-94.0, 11.6), (-95.2, 11.6)], 96)
    front = sector([(x1 - 2.2 + LIFT, 9.6), (x1, 9.6), (x1, SHELL_R - 1.4), (x1 - 1.0, SHELL_R), (x1 - 2.2 + LIFT, SHELL_R)], a0, a1, 64)
    rails = [slot(_rail(-(k * 360.0 / N_ROLL) - phase), 1) for k in range(N_ROLL)]
    return merge((V, F, slots), plain(back), front, *rails)


RAIL_R, RAIL_D, RAIL_END = (13.4, 18.2), (POCKET[1] + 0.06, POCKET[1] + 3.6), SHELL[1] - 3.2  # mm, degrees of a pocket, mm: what is left of a pocket's end wall (where the shell stands it lies inside its metal)


def _rail(turn):
    """The rail behind the pocket that has been turned to `turn` degrees."""
    r0, r1 = RAIL_R
    q = [math.radians(turn - d) for d in RAIL_D]
    yz = [tuple(polar(r0, q[0])), tuple(polar(r0, q[1])), tuple(polar(r1 - 0.5, q[1])), tuple(polar(r1, q[1] + 0.25 * (q[0] - q[1]))), tuple(polar(r1, q[1] + 0.75 * (q[0] - q[1]))), tuple(polar(r1 - 0.5, q[0]))]
    return outward(extrude(yz, SHELL[0] + 2.0 - LIFT, RAIL_END))


FIXED = 220  # angles of the open shell's ring: the same count at every turn


def _fixed(phase, a0, a1):
    """FIXED angles from a0 to a1, crowded at the pockets' steps, always as many."""
    a = _bore_angles(phase, a0, a1, False)
    if len(a) > FIXED:
        raise ValueError(f"{len(a)} angles")
    gaps = list(a)
    while len(gaps) < FIXED:
        d = np.diff(gaps)
        k = int(np.argmax(d))
        gaps.insert(k + 1, (gaps[k] + gaps[k + 1]) / 2)
    return np.array(gaps)


SLICE = (-62.0, -52.0)  # the clutch sawn straight across, seen from its open end


def shell_slice():
    """The shell sawn square across at its rollers' middle: slot 1 the sawn face."""
    V, F = shell_ring(SLICE[0], SLICE[1])
    n = len(V) // 4
    slots = [2] * n + [1] * n + [0] * n + [1] * n
    back = whole([(SLICE[0] - 2.2, SLEEVE_R), (SLICE[0] - LIFT, SLEEVE_R), (SLICE[0] - LIFT, SHELL_R - 0.4), (SLICE[0] - 1.0, SHELL_R), (SLICE[0] - 2.2, SHELL_R - 1.0)], 96)
    return merge((V, F, slots), plain(back))


def race_slice():
    """The inner race sawn at the same place, with a keyway-like mark filed in its face, so that it is seen turning; bored for the shaft."""
    V, F = whole([(SLICE[0], BORE), (SLICE[1], BORE), (SLICE[1], R_IN), (SLICE[0], R_IN)], 96)
    slots = [1 if min(V[i][0] for i in f) > SLICE[1] - 1e-6 else 0 for f in F]
    marks = []
    for k in range(3):
        q = TAU * k / 3
        y, z = 9.2 * math.sin(q), 9.2 * math.cos(q)
        marks.append(slot(moved(bar([(SLICE[1] + 0.01, 0.0), (SLICE[1] + 0.01, 1.15), (SLICE[1] + 0.12, 1.15), (SLICE[1] + 0.12, 0.0)], 20), (0, y, z)), 2))
    return merge((V, F, slots), *marks)


def shaft_slice():
    return bar([(SLICE[0], 0.0), (SLICE[0], NOSE_R), (SLICE[1], NOSE_R), (SLICE[1], 0.0)], 48)


def roller(x0=SHELL[0] + 2.4, x1=SHELL[1] - 2.6):
    """One bearing-steel roller, its corners rounded, its middle on the x axis."""
    r, c = R_ROLL - 0.04, 0.35  # (a roller has its running clearance)
    return bar([(x0, 0.0), (x0, r - c), (x0 + 0.1, r - 0.6 * c), (x0 + c, r), (x1 - c, r), (x1 - 0.1, r - 0.6 * c), (x1, r - c), (x1, 0.0)], 32)


def roller_at(k, free, phase=0.0):
    """(y, z) of roller k's middle: free 0 jammed in the narrow end .. 1 against its spring, always on the inner race."""
    a = math.radians(-(FREE_DEG * free + k * 360.0 / N_ROLL) - phase)
    return float(R_LOCK * math.sin(a)), float(R_LOCK * math.cos(a))


SPRING_SEAT = POCKET[1] - 1.65  # degrees: the spring stands a little askew to its seat
R_SPRING = 15.9


def roller_spring_len(free):
    """The small spring's length (mm, along its chord) from the roller's side to its seat."""
    a, b = math.radians(SPRING_SEAT), math.radians(FREE_DEG * free)
    p = np.array([R_SPRING * math.sin(a), R_SPRING * math.cos(a)])
    q = np.array([R_LOCK * math.sin(b), R_LOCK * math.cos(b)])
    return float(np.linalg.norm(p - q)) - R_ROLL - LIFT


SPRING_X, SLICE_SPRING_X = (SHELL[0] + 5.2, SHELL[1] - 5.6), (SLICE[0] + 2.6, SLICE[1] - 2.6)  # mm along the shaft: the two springs behind each roller, whole and in the slice (which ends at its own sawn face)


@functools.lru_cache(maxsize=256)
def _roller_springs(free, places=SPRING_X):
    """The small springs, two to a pocket, that nudge the rollers into the narrow end; the pockets at phase 0."""
    long = roller_spring_len(free)
    one = DG.coil_spring(0.32, 2.9, 3.0, long, ends="closed", detail=0.5, axis="z")
    out = []
    for k in range(N_ROLL):
        a, b = (math.radians(-(d + k * 360.0 / N_ROLL)) for d in (SPRING_SEAT, FREE_DEG * free))
        p = np.array([R_SPRING * math.sin(a), R_SPRING * math.cos(a)])
        q = np.array([R_LOCK * math.sin(b), R_LOCK * math.cos(b)])
        u = (q - p) / np.linalg.norm(q - p)
        ang = math.atan2(-u[0], u[1])  # rot("x", ang) carries z to (y, z) = (-sin, cos)
        out += [moved(one, (x, p[0], p[1]), rot("x", ang)) for x in places]
    return join(*out)


def roller_springs(free):
    return _roller_springs(round(float(free), 3))


def slice_springs(free):
    """The same pairs where the clutch is sawn across: both stand inside the slice."""
    return _roller_springs(round(float(free), 3), SLICE_SPRING_X)


def stop_ring():
    """The circlip on the shaft's nose: as far as the little gear can come."""
    return moved(DG.snap_ring(12.0, 1.3, axis="x"), (14.0, 0, 0))


# ---------------------------------------------------------------- collar, springs, lever


def guide_collar():
    """The spool on the clutch's sleeve that the lever's round nose sits in."""
    x0, x1 = COLLAR
    w = (x1 - x0 - 6.44) / 2
    return whole([(x0, SLEEVE_R + LIFT), (x1, SLEEVE_R + LIFT), (x1, 23.0), (x1 - w, 23.0), (x1 - w, 15.6), (x0 + w, 15.6), (x0 + w, 23.0), (x0, 23.0)], 72)


def sleeve_clip():
    """The circlip behind the collar, in the sleeve's end groove."""
    return moved(DG.snap_ring(2 * SLEEVE_R - 1.2, 0.9, axis="x", detail=0.5), (COLLAR[0] - 0.9 - LIFT, 0, 0))


def meshing_spring(long=SPRING_LEN):
    """Between collar and clutch: what the solenoid pushes through."""
    return shift(DG.coil_spring(2.2, 31.0, 3.7, float(long), axis="x"), (0.0, 0, 0))


def return_spring(long):
    return DG.coil_spring(1.8, 23.0, 5.0, float(long), axis="x")


def lever():
    """Pressed steel, 6 mm thick, round at both ends; its middle hangs on the pin. Its own frame: the pin at the origin, z up."""
    out = []
    for up, L in ((1, ARM_UP), (-1, ARM_DOWN)):
        nose = [(3.2 * math.cos(t), L + 3.2 * math.sin(t)) for t in np.linspace(-0.89, math.pi + 0.89, 15)]
        out += [(up * x, up * z) for x, z in nose]
        side = [(-2.0, L - 5.2), (-6.6, 6.5)] if up > 0 else [(-2.0, L - 4.4), (-6.6, 6.0)]
        out += [(up * x, up * z) for x, z in side]
    V, F = xprism(out, -3.0, 3.0)
    eye = [outward(ring([(3.6, y0), (7.4, y0), (7.4, y1), (3.6, y1)], 28, "y")) for y0, y1 in ((-4.6, -3.0 + BACK), (3.0 - BACK, 4.6))]
    return join((V, F), *eye)


def lever_pin():
    """The pin the lever turns on: from the housing's back wall to a snapped-on washer in front."""
    x, z = PIVOT
    pin = lathe([(0.0, -7.6), (3.0, -7.6), (3.56, -7.0), (3.56, 14.5), (0.0, 14.5)], 28, "y")
    cap = ring([(3.58, -6.4), (6.6, -6.4), (6.6, -4.6 - LIFT), (3.58, -4.6 - LIFT)], 28, "y")
    return moved(join(pin, cap), (x, 0, z))


# ---------------------------------------------------------------- the motor


ARM_X = (-212.0, -152.0)
COMM_X = (-240.0, -221.0)
SLOTS = 14


def armature():
    """The laminated core with its slots a little skewed, on its shaft; the shaft's front end is cut as the sun gear. Slot 0 the core's steel,
    1 the shaft and the sun."""
    n, rows = [], []
    p = TAU / SLOTS
    one = [(-0.5 * p + 1e-4, 27.6), (-0.13 * p, 27.6), (-0.13 * p, 26.0), (-0.22 * p, 25.4), (-0.17 * p, 18.0), (0.17 * p, 18.0), (0.22 * p, 25.4), (0.13 * p, 26.0), (0.13 * p, 27.6)]
    loop = [(i * p + a, r) for i in range(SLOTS) for a, r in one]
    a, r = (np.array(v) for v in zip(*loop))
    for x in np.linspace(*ARM_X, 7):
        q = a + 0.24 * (x - ARM_X[0]) / (ARM_X[1] - ARM_X[0])
        rows.append(np.column_stack([np.full(len(a), x), r * np.sin(q), r * np.cos(q)]))
    V, F = grid(np.array(rows), close_v=True)
    m = len(a)
    F += [tuple(range(m))[::-1], tuple((len(rows) - 1) * m + i for i in range(m))]
    shaft = bar([(-254.0, 0.0), (-254.0, 4.98), (-240.2, 4.98), (-240.2, 6.0), (-147.6, 6.0), (-147.0, 5.0), (-142.0, 4.6), (-141.99, 0.0)], 36)
    sun = gear_wheel(gear_loop(ZS, 1.0, 0.0, 7.0, 4.75, 0.1, 5), 0.6, -142.0, -130.4)
    return merge(plain((V, F)), slot(shaft, 1), slot(sun, 1))


def windings():
    """Copper bars in the slots, and the wound heads at both ends."""
    p, out = TAU / SLOTS, []
    for i in range(SLOTS):
        rows = []
        for x in np.linspace(ARM_X[0] - 1.0, ARM_X[1] + 1.0, 7):
            q0 = i * p + 0.24 * (np.clip(x, *ARM_X) - ARM_X[0]) / (ARM_X[1] - ARM_X[0])
            rows.append([(x, r * math.sin(q0 + a * p), r * math.cos(q0 + a * p)) for a, r in ((-0.155, 18.3), (0.155, 18.3), (0.20, 25.1), (-0.20, 25.1))])
        V, F = grid(np.array(rows), close_v=True)
        out.append((V, F + [(3, 2, 1, 0), (24, 25, 26, 27)]))
    for x0, x1 in ((ARM_X[0] - 7.0, ARM_X[0] - LIFT), (ARM_X[1] + LIFT, ARM_X[1] + 5.0)):
        m = SLOTS * 6
        q = np.linspace(0, TAU, m, endpoint=False)
        bump = 0.7 * np.cos(SLOTS * q)
        rows = [np.column_stack([np.full(m, x), (r + b * bump) * np.sin(q), (r + b * bump) * np.cos(q)]) for x, r, b in ((x0, 15.0, 0), (x0, 21.0, 1), (x0 + 0.35 * (x1 - x0), 24.6, 1), (x1, 25.0, 1), (x1, 15.0, 0))]
        out.append(grid(np.array(rows), close_u=True, close_v=True))
    return join(*out)


def commutator():
    """28 copper bars with their mica gaps undercut."""
    m, bars = 28 * 6, 28
    q = np.linspace(0, TAU, m, endpoint=False)
    r = np.where((np.arange(m) % 6) == 0, 13.0, 14.0)
    rows = [np.column_stack([np.full(m, x), rr * np.sin(q), rr * np.cos(q)]) for x, rr in ((COMM_X[0], np.full(m, 6.02)), (COMM_X[0], r), (COMM_X[1] - 2.0, r), (COMM_X[1] - 2.0, r + 2.0), (COMM_X[1], r + 2.0), (COMM_X[1], np.full(m, 6.02)))]
    return grid(np.array(rows), close_u=True, close_v=True)


def blur_body(loop, n=96):
    return whole(loop, n)


def armature_blur():
    """What a fast armature looks like: no slot stands still, the core is one smooth drum. Slot 0 steel, 1 copper, 2 shaft."""
    core = bar([(ARM_X[0], 0.0), (ARM_X[0], 26.9), (ARM_X[0] + 0.5, 27.4), (ARM_X[1] - 0.5, 27.4), (ARM_X[1], 26.9), (ARM_X[1], 0.0)], 96)
    heads = [whole([(a, 6.02), (a, 21.0), (a + s * 2.0, 24.4), (b, 24.8), (b, 6.02)], 72) for a, b, s in ((ARM_X[0] - 7.0, ARM_X[0] - LIFT, 1), (ARM_X[1] + 5.0, ARM_X[1] + LIFT, -1))]
    comm = whole([(COMM_X[0], 6.02), (COMM_X[1], 6.02), (COMM_X[1], 15.8), (COMM_X[1] - 2.0, 15.8), (COMM_X[1] - 2.0, 13.98), (COMM_X[0], 13.98)], 96)
    shaft = bar([(-254.0, 0.0), (-254.0, 4.98), (-240.2, 4.98), (-240.2, 6.0), (-147.6, 6.0), (-147.0, 6.6), (-130.4, 6.6), (-130.4, 0.0)], 48)
    return merge(plain(core), *[slot(h, 1) for h in heads], slot(comm, 1), slot(shaft, 2))


HAZE1 = 12.6  # mm: two blurs in mesh are drawn up to where they meet, not through each other


INSIDE, BACK = 0.05, 0.02  # mm: where a wheel and its blur stand in one shot, the blur's body lies this far inside the wheel's own skin and behind its end faces (two skins in one place let the light into neither: a black hole)


def pinion_blur():
    """The little gear when it is too fast to count: solid to its roots, a haze where its teeth fly. Slot 1 the haze."""
    x0, x1 = FACE
    e, b = INSIDE, BACK
    core = whole([(x0 + b, BORE + e), (x1 - b, BORE + e), (x1 - b, ROOT1 - 0.4), (x1 - 0.8, ROOT1 + 0.3), (x0 + b, ROOT1 + 0.3)], 72)
    neck = whole([(SHELL[0] + 2.4 + b, BORE + e), (x0 + b - 0.01, BORE + e), (x0 + b - 0.01, 9.0 - e), (x0 - 2.0, 9.2 - e), (SHELL[1] - 2.4, 9.2 - e), (SHELL[1] - 2.7 - b, R_IN - e), (SHELL[0] + 2.4 + b, R_IN - e)], 72)
    haze = [slot(whole([(x0 + 0.04 + k, ROOT1 + 0.32 + k), (x1 - 0.9 - k, ROOT1 + 0.32 + k), (x1 - 0.9 - k, r - 0.5), (x1 - 1.8 - k, r), (x0 + 0.04 + k, r)], 72), 1) for r, k in ((11.2, 0.04), (HAZE1, 0.0))]
    return merge(plain(core), plain(neck), *haze)


def ring_blur():
    """The big ring's teeth in flight."""
    x0, x1 = RING_X
    e, b = INSIDE, BACK
    base = whole([(x0 + b, FLYWHEEL_R + LIFT + e), (x1 - b, FLYWHEEL_R + LIFT + e), (x1 - b, ROOT2 + 0.1), (x0 + b, ROOT2 + 0.1)], 260)
    haze = [slot(whole([(x0 + 0.04 + k, ROOT2 + 0.12 + k), (x1 - 0.04 - k, ROOT2 + 0.12 + k), (x1 - 0.04 - k, r), (x0 + 0.04 + k, r)], 260), 1) for r, k in ((140.4, 0.04), (CENTRE - HAZE1 - 0.1, 0.0))]
    return merge(plain(base), *haze)


def planets(blur=False):
    """Three planets on the carrier's pins (their frame: the carrier's), each a separate mesh would be; here one planet, its middle on x."""
    if blur:
        return merge(plain(whole([(-141.6, 3.24), (-130.4, 3.24), (-130.4, 10.2), (-141.6, 10.2)], 60)), slot(whole([(-141.6, 10.22), (-130.4, 10.22), (-130.4, 10.98), (-141.6, 10.98)], 60), 1))
    return gear_wheel(gear_loop(ZP, 1.0, 0.0, 12.95, 10.78, 0.1, 4), 3.24, -141.6, -130.4)


def annulus(half=True):
    """The fixed ring with teeth inside: glass-filled polyamide. Its near half is sawn off, or whole for the view along the shaft."""
    one = tooth_profile(ZA, 1.0, 0.0, 31.22, 29.05, -0.1 * 2, 4)
    out = []
    for i in range(ZA):  # (the space between two of its teeth is a tooth of the wheel that rolled it)
        out += [(TAU * i / ZA + a, r) for a, r in one]
    a, r = (np.array(v) for v in zip(*out))
    x0, x1, R = -143.0, -129.0, 33.4
    if not half:
        P = [np.column_stack([np.full(len(a), x), q * np.sin(a), q * np.cos(a)]) for x, q in ((x0, r), (x1, r), (x1, np.full(len(a), R)), (x0, np.full(len(a), R)))]
        return grid(np.array(P), close_u=True, close_v=True)
    keep = (a > 1e-3) & (a < math.pi - 1e-3)
    ends = [np.interp(v, a, r) for v in (0.0, math.pi)]
    a = np.concatenate([[0.0], a[keep], [math.pi]])
    r = np.concatenate([[ends[0]], r[keep], [ends[1]]])
    P = [np.column_stack([np.full(len(a), x), q * np.sin(a), q * np.cos(a)]) for x, q in ((x0, r), (x1, r), (x1, np.full(len(a), R)), (x0, np.full(len(a), R)))]
    V, F = grid(np.array(P), close_u=True)
    n = len(a)
    return V, F + [tuple(k * n for k in range(4)), tuple(k * n + n - 1 for k in range(4))[::-1]], [0] * len(F) + [1, 1]


def yoke():
    """The motor's steel tube, sawn open: slot 1 its sawn edge."""
    return sector(rect(-222.0, -143.0 - LIFT, 33.5, 37.0, 0.6))


def magnets():
    """Two of the four dark magnets are behind the cut; each lies on the tube."""
    out = []
    for a0, a1 in ((4.0, 84.0), (96.0, 176.0)):
        out.append(sector([(-210.0, 28.4), (-154.0, 28.4), (-154.0, 33.48), (-210.0, 33.48)], a0, a1, 22))
    return merge(*out)


def end_cap():
    """The rear cover with the shaft's bearing in it."""
    return sector([(-222.0 - LIFT, 30.0), (-222.0 - LIFT, 36.6), (-252.0, 36.6), (-256.0, 32.6), (-256.0, 0.0 + 6.4), (-253.0, 6.4), (-253.0, 11.02), (-246.0, 11.02), (-246.0, 13.0), (-252.6, 14.0), (-252.6, 30.0)])


def rear_bearing():
    return moved(DG.ball_bearing(10.12, 22.0, 6.4, 8, axis="x", detail=0.5), (-249.6, 0, 0))


def front_bearing():
    return moved(DG.roller_bearing(16.16, 32.0, 9.0, 10, axis="x", detail=0.5), (-120.0, 0, 0))


def brush_plate():
    """The brushes' holder: a plate behind the commutator with two guides, sawn like the rest."""
    plate = sector([(-243.6, 16.2), (-241.6, 16.2), (-241.6, 29.96), (-243.6, 29.96)])
    guides = []
    for s in (1, -1):
        lo, hi = sorted((s * 19.0, s * 29.2))
        guides += [slot(box((-241.6, y0, lo), (-222.6, y1, hi)), 0) for y0, y1 in ((-6.0, -4.55), (4.55, 6.0))]
    return merge(plate, *guides)


def brushes():
    """Two carbon blocks in the picture's plane, riding on the copper."""
    out = []
    for s in (1, -1):
        lo, hi = sorted((s * 14.02, s * 22.4))
        out.append(box((-239.0, -4.5, lo), (-225.0, 4.5, hi)))
    return join(*out)


def brush_springs():
    one = DG.coil_spring(0.9, 7.0, 3.6, 5.54, axis="z", detail=0.5)
    return join(shift(one, (-232.0, 0, 22.4 + LIFT)), moved(one, (-232.0, 0, -22.4 - LIFT), rot("x", math.pi)))


def brush_caps():
    """What the springs lean on: two straps across the guides."""
    return join(*[box((-241.0, -6.0, min(z0, z1)), (-223.0, 6.0, max(z0, z1))) for z0, z1 in ((27.98, 29.2), (-27.98, -29.2))])


# ---------------------------------------------------------------- the drive housing and the solenoid


def web(x0, x1, y1, low, r0, r1, n=8):
    """A wall under the nose from the saw's plane back to y1: its upper edge follows the nose's round side from within (radius r0 at x0, r1 at
    x1), its lower one runs from low[0] to low[1]. Slot 1 its sawn face."""
    P = np.array([[(x0, y, -math.sqrt(r0**2 - y * y)), (x1, y, -math.sqrt(r1**2 - y * y)), (x1, y, low[1]), (x0, y, low[0])] for y in np.linspace(0.0, y1, n)])
    V, F = grid(P, close_v=True)
    return sawn_at_y0(outward((V, F + [(0, 1, 2, 3)[::-1], tuple(4 * (n - 1) + k for k in range(4))])))


def outward(mesh):
    """The same closed mesh with every face turned out of it."""
    V, F = np.asarray(mesh[0], float), [tuple(f) for f in mesh[1]]
    c = V.mean(0)
    v = sum(float(np.dot(V[f[0]] - c, np.cross(V[f[i]] - c, V[f[i + 1]] - c))) for f in F for i in range(1, len(f) - 1))
    return (V, F, *mesh[2:]) if v > 0 else (V, [f[::-1] for f in F], *mesh[2:])


NOSE = (27.6, 31.6)  # the drive housing's bore and skin (mm)


def housing():
    """The cast nose: motor side, bearing web, the flange that bolts to the engine's bell housing, and the chamber the lever swings in. Sawn at
    y = 0; under the shaft the wall is open where the lever comes through. No two of its pieces have a face in one place (that draws as a black
    patch): where one runs into another it ends BACK inside it."""
    (out, w), e = NOSE, BACK
    slope = lambda x: w + 4.8 * (-107.0 - x) / 13.0 - e  # noqa: E731  (just inside the skin that swells toward the motor)
    top = [(-143.4 + 0.4, 33.42), (-128.6, 33.42), (-128.6, 25.6), (-124.8, 25.6), (-124.8, 16.02), (-115.2, 16.02), (-115.2, 22.0), (-111.0, out), (-33.04, out), (-33.04, 52.0), (-39.0, 52.0), (-39.0, w + 3.0), (-43.0, w), (-106.0, w), (-120.0, 36.4), (-143.0, 37.2)]
    front = [(-58.0, out), (-33.04, out), (-33.04, 52.0), (-39.0, 52.0), (-39.0, w + 3.0), (-43.0, w), (-58.0, w)]
    rear = [(-143.0, 33.42), (-128.6, 33.42), (-128.6, 25.6), (-124.8, 25.6), (-124.8, 16.02), (-115.2, 16.02), (-115.2, 22.0), (-111.0, out), (-107.0, out), (-107.0, w), (-120.0, 36.4), (-143.0, 37.2)]
    parts = [sector(top, 0.0, 146.0, 40), sector(front, 146.0, 180.0, 10), sector(rear, 146.0, 180.0, 10)]
    # the lever's chamber: a back wall, its right wall, its floor, and the bracket the solenoid is screwed to
    wall = [(-107.0, -24.0), (-58.0, -24.0), (-54.0, -30.0), (-54.0, -86.0), (-62.0, -94.0), (-107.0, -102.5), (-107.0 - e, -102.5 + e), (-111.0 + e, -102.5 + e), (-111.0 + e, -24.0)]
    parts.append(slot(xprism(wall, 14.0, 18.0), 0))
    parts.append(web(-58.0 + e, -54.0, 14.0, (-84.2, -86.0), w - e, w - e))
    parts.append(sawn_at_y0(xprism([(-54.0, -86.0), (-62.0, -94.0), (-107.0, -102.5), (-107.0, -98.3), (-63.6, -90.0), (-58.0, -84.2)], 0.0, 14.0)))
    # the bracket: a plate with the plunger's hole, sawn through the hole's middle
    x0, x1 = -111.0, -107.02
    hole = [(9.4 * math.sin(t), SOL_Z + 9.4 * math.cos(t)) for t in np.linspace(0, math.pi, 17)]
    under = lambda r: [(y, -math.sqrt(r * r - y * y)) for y in np.linspace(18.0, 0.0, 9)]  # noqa: E731
    plate = [np.array([(x, y, z) for y, z in (*under(slope(x)), *hole, (0.0, -102.5), (20.0, -102.5), (29.0, -88.0), (29.0, -40.0))]) for x in (x0, x1)]
    V, F = grid(np.array(plate), close_v=True)
    n = len(plate[0])
    parts.append(sawn_at_y0(outward((V, F + [tuple(range(n))[::-1], tuple(n + k for k in range(n))]))))
    return merge(*parts)


def solenoid_case():
    """The steel can, sawn open, with the fixed core at its far end."""
    can = sector([(-172.0, 23.6), (-111.02, 23.6), (-111.02, 26.0), (-171.0, 26.0), (-172.0, 25.0)])
    core = sector([(-172.0, 2.9), (CORE_X, 2.9), (CORE_X, 8.6), (CORE_X - 1.0, 9.3), (-166.0, 9.3), (-166.0, 23.58), (-172.0, 23.58)])
    return shift(merge(can, core), (0, 0, SOL_Z))


def bore_tube():
    return shift(sector([(-165.98, 9.32), (-111.04, 9.32), (-111.04, 10.2), (-165.98, 10.2)]), (0, 0, SOL_Z))


def _coil(r0, r1, d, x0, x1):
    """A winding's turns as half rings of wire, laid in a honeycomb, their sawn ends round. Slot 0 wire, 1 sawn copper."""
    out, step, up = [], d * 1.02, d * 0.88
    rows = int((r1 - r0 - d) / up + 1e-6) + 1
    for j in range(rows):
        r = r0 + d / 2 + up * j
        n = int((x1 - x0 - d - (j % 2) * step / 2) / step + 1e-6) + 1
        for i in range(n):
            x = x0 + d / 2 + step * i + (j % 2) * step / 2
            loop = [(x + d / 2 * math.cos(t), r + d / 2 * math.sin(t)) for t in np.linspace(0, TAU, 8, endpoint=False)]
            out.append(sector(loop, 0.0, 180.0, 14))
    return merge(*out)


def pull_in():
    """The inner, thick winding."""
    return shift(_coil(10.31, 16.9, 2.9, -164.6, -113.0), (0, 0, SOL_Z))


def hold_in():
    """The outer, thin winding, over a sleeve of paper."""
    return shift(_coil(17.57, 23.4, 1.9, -164.6, -113.0), (0, 0, SOL_Z))


def bobbin():
    """The former the wire is wound on: two cheeks and the paper between the windings."""
    return shift(merge(sector(rect(-165.96, -164.7, 10.25, 23.5)), sector(rect(-112.9, -111.1, 10.25, 23.5)), sector(rect(-164.6, -113.0, 16.98, 17.42))), (0, 0, SOL_Z))


SPOOL = 13.04  # the lever's lower end sits in the plunger's spool, this wide a groove


def plunger():
    """The soft-iron plunger with its spring's seat and the spool the lever holds. Its own frame: x = 0 the spool's middle, on the solenoid's axis."""
    w = 3.22
    return lathe([(0.0, -64.6), (8.6, -64.6), (9.2, -64.0), (9.2, -31.0), (6.0, -29.0), (6.0, -8.0), (12.6, -8.0), (12.6, -6.4), (9.0, -6.4), (9.0, -w), (4.0, -w), (4.0, w), (9.0, w), (9.0, w + 2.2), (0.0, w + 2.2)], 48, "x")


def rod():
    """The contact rod with the copper bridge on it (its own frame: x = 0 the bridge's right face). Slot 0 rod, 1 bridge."""
    stick = lathe([(0.0, -BRIDGE_T - 7.0), (1.8, -BRIDGE_T - 7.0), (2.4, -BRIDGE_T - 6.4), (2.4, ROD_X - BRIDGE_X), (0.0, ROD_X - BRIDGE_X)], 20, "x")
    plate = ring([(2.42, -BRIDGE_T), (17.6, -BRIDGE_T), (18.2, -BRIDGE_T + 0.6), (18.2, -0.6), (17.6, 0.0), (2.42, 0.0)], 56, "x")
    collar = ring([(2.42, 0.02), (4.6, 0.02), (4.6, 1.6), (2.42, 1.6)], 24, "x")
    return merge(plain(stick), slot(plate, 1), plain(collar))


def contact_cap():
    """The switch's cover: dark plastic, sawn, the two bolts' holes in its end wall."""
    return shift(sector([(-172.0 - LIFT, 22.0), (-172.0 - LIFT, 26.0), (-201.0, 26.0), (-203.0, 24.0), (-203.0, 0.0 + 3.2), (-199.0, 3.2), (-199.0, 22.0)]), (0, 0, SOL_Z))


BOLT_Z = 12.0  # the two contact bolts, this far over and under the solenoid's axis


def contact_bolts():
    """Terminal 30 (below: the battery) and the motor's (above): copper bolts whose heads the bridge closes on, each with two nuts."""
    out = []
    for s in (1, -1):
        z = SOL_Z + s * BOLT_Z
        body = lathe([(0.0, HEADS_X - 4.0), (6.4, HEADS_X - 4.0), (6.4, HEADS_X - 0.6), (5.8, HEADS_X), (0.0, HEADS_X)], 6, "x")
        shank = lathe([(0.0, -226.0), (3.2, -226.0), (3.9, -225.2), (3.9, HEADS_X - 3.9), (0.0, HEADS_X - 3.9)], 24, "x")
        nuts = [slot(moved(DG.hex_nut(8, axis="x", detail=0.5), (x, 0, 0)), 1) for x in (-203.0 - LIFT - 6.6, -219.6)]
        out += [plain(shift(body, (0, 0, z))), plain(shift(shank, (0, 0, z)))] + [shift(n, (0, 0, z)) for n in nuts]
    return merge(*out)


def bridge_spring(long):
    return DG.coil_spring(1.0, 11.0, 4.0, float(long), axis="x", detail=0.5)


def motor_strap():
    """The copper strap from the switch's upper bolt up into the motor, to its brush. It runs in front of the saw's plane."""
    z0 = SOL_Z + BOLT_Z
    lug = xprism([(-213.2, z0 - 7.0), (-211.2, z0 - 7.0), (-211.2, z0 + 7.0), (-213.2, z0 + 7.0)], -4.8, 4.8)
    run = xprism([(-213.2 + BACK, z0 + 7.0 - BACK), (-211.2 - BACK, z0 + 7.0 - BACK), (-211.2 - BACK, -43.0), (-227.0, -40.0), (-227.0, -33.42), (-229.0, -33.42), (-229.0, -41.7), (-213.2 + BACK, -44.7)], -4.8, -0.4)
    return join(lug, run)


def boot():
    """The rubber boot over the battery cable's lug."""
    return moved(ring([(3.94, -210.6), (8.6, -210.6), (9.2, -216.0), (8.4, -227.0), (6.4, -230.6), (6.4, -239.0), (5.0, -239.0), (5.0, -227.0), (3.94, -226.4)], 32, "x"), (0, 0, SOL_Z - BOLT_Z))


CABLE = [(-227.0, 0.0, SOL_Z - BOLT_Z), (-248.0, 0.0, SOL_Z - BOLT_Z), (-262.0, 4.0, SOL_Z - BOLT_Z + 2.0), (-276.0, 12.0, SOL_Z - BOLT_Z + 14.0), (-284.0, 22.0, SOL_Z - BOLT_Z + 34.0), (-287.0, 30.0, SOL_Z - BOLT_Z + 60.0)]


CABLE_D = 9.72


def cable():
    """The battery's cable, braided, from the boot to its post (its weave is the material's: detail.look.braided_hose_material)."""
    return DG.braided_hose_parts(CABLE, CABLE_D, fittings=False)["hose"]


def cable_uv():
    return DG.braided_hose_uv(CABLE, CABLE_D)


def cable_clamp():
    """The worm-drive clamp that holds the boot on it."""
    return moved(DG.hose_clamp(12.8 + 2 * LIFT, 5.0, axis="x", detail=0.5), (-234.8, 0.0, SOL_Z - BOLT_Z))


def battery_post():
    """What the battery cable ends at on the bench: a plain insulator block on a stalk."""
    x, y, z = CABLE[-1]
    return join(box((x - 9, y - 9, z - 0.0), (x + 9, y + 9, z + 16.0), 2.0), box((x - 4, y + 9.02, -AXIS + 1.0), (x + 4, y + 17.0, z + 16.0)), box((x - 16, y - 2.0, -AXIS + LIFT), (x + 16, y + 34.0, -AXIS + 5.0)))


# ---------------------------------------------------------------- the plate, the engine


PLATE_X = (-33.0, -21.0)


def bell_plate():
    """The bell housing's wall, sawn on the same plane: what the starter is bolted to and what the crankshaft turns in. It stands on a foot."""
    hole = lambda z, r: [(r * math.sin(t), z + r * math.cos(t)) for t in np.linspace(0, math.pi, 25)]  # noqa: E731
    top = [(74.0 * math.sin(t), CENTRE + 74.0 * math.cos(t)) for t in np.linspace(0, math.radians(100), 14)]
    out = [(0.0, CENTRE + 74.0), *top[1:], (92.0, 60.0), (92.0, -AXIS + 0.02), (0.0, -AXIS + 0.02), *hole(0.0, 28.4)[::-1], *hole(CENTRE, 20.1)[::-1]]
    plate = sawn_at_y0(extrude(out, *PLATE_X))
    ribs = [slot(box((-21.0, y - 2.2, -AXIS + 1.0), (-13.0, y + 2.2, 24.0)), 0) for y in (60.0, 84.0)]
    foot = slot(box((-62.0, 34.0, -AXIS + 0.04), (34.0, 104.0, -AXIS + 7.0)), 0)
    return merge(plate, *ribs, foot)


FLANGE_BOLTS = tuple((43.0 * math.sin(math.radians(a)), 43.0 * math.cos(math.radians(a))) for a in (24.0, 156.0))


def flange_bolts():
    """The two bolts that hold the starter: heads toward the motor."""
    one = DG.hex_bolt(9, 17.0, axis="x", detail=0.5)
    V, F = one
    one = (V * (-1, 1, 1), [tuple(f)[::-1] for f in F])
    w = DG.washer(9.6, 16.4, 1.4, axis="x", detail=0.5)
    out = []
    for y, z in FLANGE_BOLTS:
        out += [shift(one, (-39.0 - 1.4 - 2 * LIFT, y, z)), shift(w, (-39.0 - 1.4 - LIFT, y, z))]
    return join(*out)


def solenoid_screws():
    """Three cap screws through the bracket into the solenoid's can (behind the cut)."""
    one = DG.socket_cap_screw(4, 6.0, axis="x", detail=0.5)
    return join(*[moved(one, (-107.02 + LIFT, 20.4 * math.sin(math.radians(a)), SOL_Z + 20.4 * math.cos(math.radians(a)))) for a in (62.0, 118.0)])


def tooth_marks(n, which="pinion"):
    """Painted caps on the ends of the little gear's teeth, or on the ring's near the mesh: n of them on (a share counts for the one that is
    coming); the others have no size. The same points at any n."""
    out = []
    if which == "pinion":
        for k in range(Z1):
            s = max(0.0, min(1.0, n - k))
            c = -TAU * k / Z1  # (in the order they come round)
            prof = [(a * 0.72, ROOT1 + 1.0 + (r - ROOT1) * 0.74) for a, r in tooth_profile(Z1, M2, SHIFT, TIP1, ROOT1, PLAY, 5)]
            yz = [(r * math.sin(c + a), r * math.cos(c + a)) for a, r in prof]
            mid = np.mean(yz, 0)
            yz = mid + (np.array(yz) - mid) * max(s, 1e-3)
            x = FACE[1]
            out.append(extrude([tuple(p) for p in yz], x + 0.03, x + 0.03 + 0.35 * max(s, 1e-3)))
    return join(*out)


# ---------------------------------------------------------------- the engine


def engine_block():
    """The heavy engine: crankcase, cylinders, head, cover, pan, a pulley and its belt. Its frame: the crankshaft's axis at y = z = 0 along x,
    the flywheel's end at x = -36, the front of the car toward -y."""
    x1, x0 = -36.0, -430.0
    b = lambda lo, hi, k=0, c=0.0: slot(DG_box(lo, hi, c), k)  # noqa: E731
    out = [b((x0, -78, -70), (x1, 78, 60), 0, 8.0), b((x0 + 8, -70, 60.0 - 6), (x1 - 6, 70, 205), 0, 8.0), b((x0 + 2, -76, 199), (x1 - 2, 76, 213), 1, 1.0),
           b((x0 + 4, -84, 213.02), (x1 - 4, 84, 292), 1, 8.0), b((x0 + 16, -72, 292.02), (x1 - 16, 72, 338), 2, 14.0), b((x0 + 10, -72, -84), (x1 - 8, 72, -70.02), 1, 2.0), b((x0 + 20, -40, -168), (x1 - 40, 62, -84.02), 3, 16.0)]
    # ribs across the crankcase and the water jacket, core plugs, bosses with bolts
    for i in range(9):
        x = x0 + 26 + i * 43.0
        out.append(b((x - 4, -85, -62), (x + 4, -77.9, 52), 0, 2.0))
    for i in range(4):
        x = x0 + 62 + i * 92.0
        out.append(slot(moved(lathe([(0.0, 0.0), (15.0, 0.0), (17.5, 1.6), (17.5, 4.6), (20.5, 5.4), (20.5, 0.0 - 1.0), (0.0, -1.0)], 36, "y"), (x, -70.0 - 4.4, 128.0)), 4))
        out.append(b((x + 38, -79, 84), (x + 46, -69.9, 196), 0, 2.0))
        out.append(slot(moved(_port(), (x, -84.0, 250.0)), 0))
    heads = DG.hex_bolt(9, 0, axis="y", detail=0.25)
    heads = (heads[0] * (1, -1, 1), [tuple(f)[::-1] for f in heads[1]])
    for i in range(10):
        x = x0 + 24 + i * 38.0
        out.append(slot(shift(heads, (x, -76.0 - LIFT, 206.0)), 4))
        out.append(slot(shift(heads, (x, -72.0 - LIFT, -77.0)), 4))
    # a cover at the far end, the crank's pulley, the belt round it and a smaller wheel over it
    out += [b((x0 - 16, -72, -66), (x0 - 0.02, 72, 286), 3, 10.0)]
    pulley = whole([(x0 - 44, 14), (x0 - 44, 62), (x0 - 40, 66), (x0 - 36, 60), (x0 - 32, 66), (x0 - 28, 60), (x0 - 24, 66), (x0 - 20, 62), (x0 - 16.02, 40), (x0 - 16.02, 14)], 72)
    small = moved(whole([(x0 - 44, 8), (x0 - 44, 30), (x0 - 22, 30), (x0 - 16.02, 18), (x0 - 16.02, 8)], 48), (0, -10.0, 214.0))
    out += [slot(pulley, 4), slot(small, 4), slot(_belt(x0 - 41, x0 - 25, 66.4, (0.0, 0.0), 30.4, (-10.0, 214.0)), 5)]
    return merge(*out)


def DG_box(lo, hi, c=0.0):
    """A box with every edge cut by c."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    if c <= 0:
        return box(lo, hi)
    c = min(c, 0.4 * float((hi - lo).min()))
    rows = []
    for x, d in ((lo[0], c), (lo[0] + c, 0.0), (hi[0] - c, 0.0), (hi[0], c)):
        y0, y1, z0, z1 = lo[1] + d, hi[1] - d, lo[2] + d, hi[2] - d
        k = c if d == 0.0 else 0.6 * c
        rows.append([(x, y, z) for y, z in ((y0 + k, z0), (y1 - k, z0), (y1, z0 + k), (y1, z1 - k), (y1 - k, z1), (y0 + k, z1), (y0, z1 - k), (y0, z0 + k))])
    V, F = grid(np.array(rows), close_v=True)
    n = 8
    return V, F + [tuple(range(n))[::-1], tuple(3 * n + i for i in range(n))]


def _port():
    """An exhaust flange with its short pipe, bent down."""
    flange = xprism([(-26, -13), (26, -13), (30, -6), (30, 6), (26, 13), (-26, 13), (-30, 6), (-30, -6)], -9.0, -LIFT)
    t = np.linspace(0, math.pi / 2, 9)
    path = [(0.0, -8.0, 0.0)] + [(0.0, -9.0 - 30 * math.sin(q), -30 * (1 - math.cos(q))) for q in t] + [(0.0, -39.0, -78.0)]
    return join(flange, sweep(path, 15.0, 18))


def _belt(x0, x1, r1, c1, r2, c2, t=4.0):
    """An open belt round two wheels, in the plane across x."""
    d = np.subtract(c2, c1)
    L = float(np.linalg.norm(d))
    u = d / L
    v = np.array([-u[1], u[0]])
    s = (r1 - r2) / L
    k = math.acos(s)
    pts = []
    for r, c, a0, a1 in ((r1, c1, k, TAU - k), (r2, c2, -k, k)):
        for a in np.linspace(a0, a1, 40):
            n = math.cos(a) * u + math.sin(a) * v
            pts.append((np.asarray(c) + r * n, n))
    rows = [[(x0, *(p)), (x1, *(p)), (x1, *(p + t * n)), (x0, *(p + t * n))] for p, n in pts]
    return grid(np.array(rows), close_u=True, close_v=True)


def engine_stand():
    """What the engine stands on in the workshop: a frame under its far end, one leg more in front and one behind, where the starter leaves
    room for them. Each has a foot on the floor and a bracket to the pan."""
    out = []
    for x, legs, bracket, foot in ((-392.0, (-84.0, 84.0), (-92.0, 92.0), (-130.0, 130.0)), (-292.0, (-84.0,), (-92.0, -36.0), (-130.0, -40.0)), (-96.0, (84.0,), (58.0, 92.0), (40.0, 130.0))):
        out.append(DG_box((x - 14, bracket[0], -96), (x + 14, bracket[1], -84.06), 2.0))
        out += [DG_box((x - 12, y - 8, -ENGINE_Z + 6.0), (x + 12, y + 8, -95.9), 1.5) for y in legs]
        out.append(DG_box((x - 16, foot[0], -ENGINE_Z + LIFT), (x + 16, foot[1], -ENGINE_Z + 8.0), 2.0))
    return join(*out)


ENGINE_Z = 262.0  # the crankshaft's height over the floor where the engine stands by itself


def gearbox():
    """The bell housing and the gearbox behind the flywheel, sawn away in front so that the flywheel is seen."""
    shell = sector([(-21.0 + LIFT, 155.0), (44.0, 155.0), (70.0, 108.0), (70.0, 100.0), (46.0, 147.0), (-21.0 + LIFT, 147.0)], 10.0, 172.0, 44)
    box_ = slot(DG_box((70.02, -30.0, -104.0), (236.0, 104.0, 96.0), 14.0), 0)
    ribs = [slot(DG_box((84.0 + 34 * i, -36.0, -88.0), (91.0 + 34 * i, -29.9, 84.0), 2.0), 0) for i in range(5)]
    end = slot(moved(bar([(236.02, 0.0), (236.02, 62.0), (252.0, 58.0), (262.0, 40.0), (262.0, 0.0)], 48), (0, 34.0, -4.0)), 0)
    return merge(shell, box_, *ribs, end)


# ---------------------------------------------------------------- the ignition switch


SWITCH_R = 26.0
SWITCH_START, SWITCH_ON = 0.0, 38.0  # degrees the rotor stands at while cranking, and after it is let go


def switch_case():
    """The switch behind the lock, sawn open: a dark plastic cup seen into along its shaft (which points at the lens, -y)."""
    cup = ring([(SWITCH_R, -6.0), (SWITCH_R + 4.0, -6.0), (SWITCH_R + 4.0, 12.0), (0.0 + 4.2, 12.0), (4.2, 9.0), (SWITCH_R, 9.0)], 72, "y")
    foot = join(box((-7.0, 9.0, -64.0), (7.0, 15.0, -29.0)), box((-24.0, -6.0, -68.0 + LIFT), (24.0, 22.0, -64.0)))
    return join(cup, foot)


def switch_rotor():
    """What the key's shaft turns: a hub with a copper bridge across it. Slot 0 plastic, 1 copper."""
    hub = lathe([(0.0, -7.0), (4.1, -7.0), (4.1, 11.4), (0.0, 11.4)], 64, "y")
    disc = ring([(4.12, 1.0), (13.0, 1.0), (13.0, 6.0), (4.12, 6.0)], 64, "y")
    end = [(20.6 * math.cos(q), 20.6 * math.sin(q)) for q in np.linspace(-1.0, 1.0, 9) * math.asin(3.4 / 20.6)]  # (round about the shaft: square corners would turn into the contacts)
    arm = xprism(end + [(-x, -z) for x, z in end], -2.4, 0.98)
    return merge(plain(hub), plain(disc), slot(arm, 1))


def switch_contacts():
    """The two contacts the bridge joins while the key is held, each with its screw and its wire's lug."""
    out = []
    for s in (1, -1):
        pad = xprism([(s * 20.62, -4.4), (s * 25.9, -4.4), (s * 25.9, 4.4), (s * 20.62, 4.4)], -2.4, 2.2)
        tail = xprism([(s * 25.88, -3.0), (s * 38.0, -3.0), (s * 38.0, 3.0), (s * 25.88, 3.0)], -1.4, 1.2)
        out += [slot(pad, 0), slot(tail, 0), slot(moved(DG.socket_cap_screw(5, 0 + 4.0, axis="y", detail=0.5), (s * 35.0, -1.4 - LIFT, 0.0), np.diag([1.0, -1.0, 1.0])), 1)]
    return merge(*out)


def smooth(knots, n=9):
    """A soft curve through every knot (Catmull-Rom), n points to a stretch."""
    P = np.asarray(knots, float)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = [P[1:2]]
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]):
        u = (np.arange(1, n + 1) / n)[:, None]
        out.append(0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3))
    return np.vstack(out)


# the wire on one side of the switch: from its lug out, down in a bend and away along the floor
WIRE = np.maximum(smooth([(37.0, 0.0, 0.0), (45.0, 0.8, -0.6), (53.5, 3.0, -6.5), (58.8, 5.5, -20.0), (60.6, 7.0, -38.0), (65.0, 9.0, -54.0), (76.0, 12.0, -63.6), (92.0, 14.0, -65.6), (112.0, 15.0, -65.6)]), (-1e9, -1e9, -65.6))


def switch_wires():
    """The control wire: from one side to the battery, from the other to the solenoid's small terminal."""
    return join(*(sweep(WIRE * (s, 1.0, 1.0), 2.3, 12) for s in (1, -1)))


def sun_shaft():
    """The front end of the armature's shaft by itself, sawn off: the sun gear and what turns it (for the view along the shaft). Slot 1 sawn."""
    body = bar([(-168.0, 0.0), (-168.0, 5.98), (-147.6, 5.98), (-147.0, 5.0), (-142.0, 4.6), (-141.99, 0.0)], 48)
    slots = [1 if max(body[0][i][0] for i in f) < -167.99 else 0 for f in body[1]]
    return merge((*body, slots), plain(gear_wheel(gear_loop(ZS, 1.0, 0.0, 7.0, 4.75, 0.1, 5), 0.6, -142.0, -130.4)))


def front_half():
    """The near half of every housing, as it is before the saw: slot 0 cast, 1 sawn, 2 the motor's steel, 3 the switch's plastic."""
    out = []
    for m, to in ((housing(), 0), (yoke(), 2), (end_cap(), 0), (solenoid_case(), 2), (contact_cap(), 3)):
        V = np.asarray(m[0], float) * (1, -1, 1) - (0, LIFT, 0)
        out.append((V, [tuple(f)[::-1] for f in m[1]], [1 if k == 1 else to for k in m[2]]))
    return merge(*out)


def engine_plate():
    """The engine's own rear wall (engine frame): a disc round the crankshaft with an ear for the starter, the starter's hole in it."""
    a = np.unique(np.concatenate([np.linspace(0, 360, 181)[:-1], 180.0 + CRANK_FRONT + np.linspace(-15.0, 15.0, 41)]) % 360.0)
    d = np.radians(a - 180.0 - CRANK_FRONT)
    inside_ = np.abs(np.sin(d)) * CENTRE < 41.0
    near = np.where(inside_ & (np.cos(d) > 0), CENTRE * np.cos(d) - np.sqrt(np.maximum(41.0**2 - (CENTRE * np.sin(d)) ** 2, 0.0)), 1e9)
    r = np.minimum(158.0, near)
    q, n, (x0, x1) = np.radians(a), len(a), PLATE_X
    P = [np.column_stack([np.full(n, x), rr * np.sin(q), rr * np.cos(q)]) for x, rr in ((x0, np.full(n, 20.0 + LIFT)), (x1, np.full(n, 20.0 + LIFT)), (x1, r), (x0, r))]
    disc = grid(np.array(P), close_u=True, close_v=True)
    ear = moved(whole([(x0 + 0.01, 28.4), (x1 - 0.01, 28.4), (x1 - 0.01, 54.0), (x0 + 0.01, 54.0)], 72), (0, *starter_at()))
    shim = whole([(-36.0 + LIFT, 20.0 + LIFT), (x0 + 0.01, 20.0 + LIFT), (x0 + 0.01, 90.0), (-36.0 + LIFT, 90.0)], 96)  # (its boss lies on the engine's end; the starter's flange has room beside it)
    return join(disc, ear, shim)


def starter_at():
    """(y, z) of the starter's shaft in the engine's frame."""
    q = math.radians(180.0 + CRANK_FRONT)
    return CENTRE * math.sin(q), CENTRE * math.cos(q)


# ---------------------------------------------------------------- the diagram's marks (never part of the machine)


def flat(outline, thick=1.0):
    """An outline in (u, v) as a thin plate: u along x, v along z, its face toward the lens (-y)."""
    return xprism([(float(u), float(v)) for u, v in outline], -thick / 2, thick / 2)


def arrow(long, wide, head=1.6, thick=2.0):
    """A straight arrow from the origin along +z."""
    h = min(0.55 * long, head * wide * 0.8)
    return flat([(-wide / 2, 0.0), (wide / 2, 0.0), (wide / 2, long - h), (0.5 * head * wide, long - h), (0.0, long), (-0.5 * head * wide, long - h), (-wide / 2, long - h)], thick)


def block_arrow(long, wide, head=1.6, thick=26.0, edge=5.0, corner=7.0):
    """The same arrow as a solid thing: as thick as a casting, its corners rounded and its edges turned over, so that the light finds its sides."""
    h = min(0.55 * long, head * wide * 0.8)
    w, k = wide / 2, 0.5 * head * wide
    line = cut.rounded([(-w, 0.0), (w, 0.0), (w, long - h), (k, long - h), (0.0, long), (-k, long - h), (-w, long - h)], corner)
    turn = np.radians([0.0, 22.5, 45.0, 67.5, 90.0])
    rows = [(edge * (1 - math.sin(q)), -thick / 2 + edge * (1 - math.cos(q))) for q in turn] + [(edge * (1 - math.cos(q)), thick / 2 - edge * (1 - math.sin(q))) for q in turn]
    P = np.array([[(u, y, v) for u, v in (cut.shifted(line, d) if d > 1e-9 else line)] for d, y in rows])
    V, F = grid(P, close_v=True)
    n = len(line)
    return outward((V, F + [tuple(range(n)), tuple((len(rows) - 1) * n + i for i in range(n))[::-1]]))


def arc_arrow(r, a0, a1, wide, x, thick=0.8, n=28):
    """A bent arrow round the x axis in the plane x, from a0 to a1 degrees (0 up, toward the back); its head at a1. The same points always.
    While its arc is short all of it is small: it grows out of a point, and is never the scrap of a head."""
    span = a1 - a0
    s = 1.0 if span >= 0 else -1.0
    wide = wide * max(1e-4, min(1.0, abs(span) / (2.6 * math.degrees(1.5 * wide / r))))
    head = math.degrees(1.5 * wide / r)
    body = np.linspace(a0, a1 - s * min(head, abs(span) * 0.9), n)
    tip, back = math.radians(a1), math.radians(body[-1])
    inner = [polar(r - wide / 2, math.radians(a)) for a in body]
    outer = [polar(r + wide / 2, math.radians(a)) for a in body]
    pts = inner + [polar(r - 1.05 * wide, back), polar(r, tip), polar(r + 1.05 * wide, back)] + outer[::-1]
    return extrude([tuple(p) for p in pts], x, x + thick)


def chevrons(path, spacing, size, phase, s0=0.0, s1=1.0, thick=0.8, face=(0.0, -1.0, 0.0)):
    """A train of arrow heads along a line of points (mm), `phase` of a spacing on. Only from s0 to s1 (shares of the way) have they any size."""
    P = np.asarray(path, float)
    d = np.linalg.norm(np.diff(P, axis=0), axis=1)
    at = np.concatenate([[0.0], np.cumsum(d)])
    n = int(math.ceil(at[-1] / spacing)) + 1
    face, out = np.asarray(face, float), []
    for k in range(n):
        s = (k + phase % 1.0) * spacing
        t = min(max(s, 0.0), at[-1])
        p = np.array([np.interp(t, at, P[:, i]) for i in range(3)])
        q = np.array([np.interp(min(t + 0.4 * spacing, at[-1]), at, P[:, i]) for i in range(3)]) - np.array([np.interp(max(t - 0.4 * spacing, 0.0), at, P[:, i]) for i in range(3)])
        q = q / max(np.linalg.norm(q), 1e-9)
        w = np.cross(q, face)
        w = w / max(np.linalg.norm(w), 1e-9)
        edge = min(s - s0 * at[-1], s1 * at[-1] - s) / (0.5 * spacing)
        z = size * max(0.0, min(1.0, edge)) if s <= at[-1] else 0.0
        z = max(z, 1e-3)
        flat_ = [(0.62, 0.0), (-0.08, 0.62), (-0.55, 0.62), (0.10, 0.0), (-0.55, -0.62), (-0.08, -0.62)]
        V = np.array([p + z * (a * q + b * w) + c * thick / 2 * face for c in (-1.0, 1.0) for a, b in flat_])
        F = [tuple(range(6))[::-1], tuple(range(6, 12))] + [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)]
        out.append((V, F))
    return join(*out)


# the ways things go through the machine, in the unit's frame, in front of the parts (x, y, z)
CURRENT_IN = [(-300.0, -9.0, SOL_Z - BOLT_Z - 10.0), (-262.0, -9.0, SOL_Z - BOLT_Z - 4.0), (-228.0, -10.0, SOL_Z - BOLT_Z), (-196.0, -10.0, SOL_Z - BOLT_Z), (-181.0, -12.0, SOL_Z - BOLT_Z)]
CURRENT_OVER = [(-180.0, -20.0, SOL_Z - BOLT_Z - 2.0), (-180.0, -20.0, SOL_Z + BOLT_Z + 2.0)]  # (before the disc's rim: seen from the side)
CURRENT_FACE = [(-187.6, -12.4, SOL_Z - BOLT_Z - 2.0), (-187.6, -12.4, SOL_Z + BOLT_Z + 2.0)]  # (before the face its bolts touch: seen from their end)
CURRENT_UP = [(-186.0, -12.0, SOL_Z + BOLT_Z), (-206.0, -10.0, SOL_Z + BOLT_Z), (-212.0, -10.0, SOL_Z + BOLT_Z + 4.0), (-212.0, -10.0, -48.0), (-218.0, -11.0, -42.6), (-227.0, -12.0, -40.0), (-229.0, -14.0, -30.0), (-231.0, -17.0, -15.0)]
DRIVE_WAY = [(-206.0, -33.0, 0.0), (-160.0, -33.0, 0.0), (-136.0, -31.0, 0.0), (-104.0, -30.0, 0.0), (-60.0, -31.0, 0.0), (-20.0, -24.0, 0.0), (2.0, -20.0, 3.0), (6.0, -18.0, 18.0), (6.0, -16.0, 52.0), (6.0, -16.0, 96.0)]
BACK_WAY = DRIVE_WAY[::-1]


def front_flank(r):
    """(angle from the tooth's middle, radius) on the little gear's front face of the flank that is at radius r behind the taper (gear_wheel)."""
    return (1 - 0.30 * TAPER * 0.20) * half_width(Z1, M2, SHIFT, r, PLAY), r - 0.55 * TAPER * (r - ROOT1) / (TIP1 - ROOT1)


LOOK = 0.154  # mm aside for a millimetre of depth: how the lens of that shot looks past an edge (the taper of the little gear's teeth lies behind their front face)


def dimension(long=1.0):
    """The play between two flanks at the pitch circle, 0.4 mm: a line on the edge of each of the two teeth, as it is seen, and a pair of
    arrows that close on them (the little gear home, against the flank on its other side). The gap between the lines is the gap between the teeth."""
    turn, w = math.radians(FLANK), 0.09
    near = np.array([(q * math.cos(a - turn), q * math.sin(a - turn)) for a, q in map(front_flank, np.linspace(R1 - 1.5, TIP1 - 0.1, 24))])  # (z, y): the front face's own edge
    full = np.array([(r * math.cos(a - turn), r * math.sin(a - turn)) for r, a in ((r, half_width(Z1, M2, SHIFT, float(r), PLAY)) for r in np.linspace(R1 - 1.5, TIP1 - 0.1, 24))])  # where the taper begins
    ys = [(max(float(np.interp(z, *near.T)), float(np.interp(z, *full.T)) - TAPER * LOOK), float(z)) for z in np.linspace(R1 - 1.2, R1 + 1.2, 9)]
    other = [(r * math.sin(a), CENTRE - r * math.cos(a)) for r, a in ((float(r), TAU / Z2 / 2 - half_width(Z2, M2, -SHIFT, float(r), PLAY)) for r in np.linspace(TIP2 - 0.04, R2 - 1.3, 9))]
    out = []
    for line, way, x in ((ys, -1.0, FACE[1] + FULL + 0.03), (other, 1.0, RING_X[1] + 0.03)):
        out.append(extrude([*line, *[(y + way * w, z) for y, z in line[::-1]]], x, x + 0.06))
        z, L, h = R1, 0.2 + 1.55 * long, 0.62
        y = float(np.interp(z, [p[1] for p in line], [p[0] for p in line])) + way * w
        tail = [(y + way * h, z - 0.075), (y + way * (h + L), z - 0.075), (y + way * (h + L), z + 0.075), (y + way * h, z + 0.075)]
        head = [(y + way * 0.02, z), (y + way * h, z - 0.27), (y + way * h, z + 0.27)]
        out += [extrude(tail, x + 0.01, x + 0.11), extrude(head, x + 0.01, x + 0.11)]
    return join(*out)


# ---------------------------------------------------------------- instruments: a case on a post, a dark face with ticks, a needle

DIAL_R = 40.0
SWEEP = (-130.0, 130.0)


def dial_case():
    """A black case with a rim (its middle at the origin, its face toward -y)."""
    R = DIAL_R
    return ring([(R - 3.0, -3.0), (R, -3.4), (R + 1.4, -2.4), (R + 1.4, 9.0), (R - 2.0, 11.0), (0.5, 11.0), (0.5, 0.6), (R - 3.0, 0.6)], 72, "y")


def dial_post():
    """One millimetre of the post: it is stretched to the floor."""
    return prism([(2.6 * math.cos(a), 5.4 + 2.6 * math.sin(a)) for a in np.linspace(0, TAU, 14, endpoint=False)], -1.0, 0.0)


def dial_foot():
    return prism([(17.0 * math.cos(a), 5.4 + 17.0 * math.sin(a)) for a in np.linspace(0, TAU, 28, endpoint=False)], 0.02, 3.6)


def _tick(deg, r0, r1, w, y=0.30):
    a = math.radians(deg)
    u, v = np.array([math.sin(a), math.cos(a)]), np.array([math.cos(a), -math.sin(a)])
    o = [r0 * u - w / 2 * v, r0 * u + w / 2 * v, r1 * u + w / 2 * v, r1 * u - w / 2 * v]
    return xprism([tuple(p) for p in o], y - 0.25, y)


def _band(a0, a1, r0, r1, y0, y1, n=40):
    q = np.radians(np.linspace(a0, a1, n + 1))
    pts = [(r1 * math.sin(a), r1 * math.cos(a)) for a in q] + [(r0 * math.sin(a), r0 * math.cos(a)) for a in q[::-1]]
    return xprism(pts, y0, y1)


def face_plate():
    R = DIAL_R - 3.0
    return lathe([(0.0, 0.32), (R, 0.32), (R, 0.58), (0.0, 0.58)], 72, "y")


def dial_face(steps, long_every, red=None):
    """A dark face, `steps` + 1 pale ticks over SWEEP (every long_every-th longer), and a red band from the share `red` to the end."""
    out = [slot(face_plate(), 0)]
    for i in range(steps + 1):
        big = i % long_every == 0
        out.append(slot(_tick(SWEEP[0] + (SWEEP[1] - SWEEP[0]) * i / steps, 26.0 if big else 30.0, 35.4, 1.7 if big else 0.8), 1))
    if red is not None:
        out.append(slot(_band(SWEEP[0] + (SWEEP[1] - SWEEP[0]) * red, SWEEP[1], 21.6, 24.6, 0.04, 0.30), 2))
    return merge(*out)


TOP_RPM, TOP_AT, IDLE_RPM = 30000.0, 0.95, 1000.0  # the rev counters' scale: thirty thousand stands at this share of the sweep; the engine's idle on it


def rev_face():
    """A rev counter's face, the same for the starter and for the idling engine: a tick to about a thousand, red from 27,000."""
    return dial_face(30, 5, 0.86)


def rev_share(rpm):
    """Where so many turns a minute stand on the rev counters, 0..1 of the sweep."""
    return TOP_AT * rpm / TOP_RPM


def dial_angle(share):
    return math.radians(SWEEP[0] + (SWEEP[1] - SWEEP[0]) * share)


def needle():
    hub = lathe([(0.0, -1.7), (3.2, -1.7), (3.8, -1.2), (3.8, -0.2), (0.0, -0.2)], 28, "y")
    return join(xprism([(-1.5, -7.0), (1.5, -7.0), (0.55, 33.6), (-0.55, 33.6)], -1.1, -0.4), hub)


def tick_ring(count, inner=0):
    """A face with `count` ticks all the way round, and `inner` thick ones inside: a counter without a digit."""
    out = [slot(face_plate(), 0)] + [slot(_tick(360.0 * i / count, 29.0, 35.4, min(1.6, 0.46 * TAU * 32 / count)), 1) for i in range(count)]
    out += [slot(_tick(360.0 * i / inner, 15.0, 24.0, 3.4), 1) for i in range(inner)]
    return merge(*out)


def tick_marks(count, n, inner=0, m=0.0):
    """The ticks that have been counted: the first n of the outer ring, the first m of the inner; the rest have no size."""
    out = []
    for i in range(count):
        s = max(0.0, min(1.0, n - i))
        out.append(_tick(360.0 * i / count, 28.4, 28.4 + 7.4 * max(s, 1e-3), min(2.0, 0.60 * TAU * 32 / count), 0.02))
    for i in range(inner):
        s = max(0.0, min(1.0, m - i))
        out.append(_tick(360.0 * i / inner, 14.6, 14.6 + 9.8 * max(s, 1e-3), 4.2, 0.02))
    return join(*out)


TRIALS = (1, 1, 0, 1, 1, 1, 0, 1, 1, 0)  # 1 tooth on tooth, 0 a gap: seven in ten


def _cell(i):
    return -36.0 + 8.0 * i + 0.0


def trial_board():
    """A dark strip with ten sockets."""
    out = [slot(box((-42.0, 0.3, -9.0), (42.0, 9.0, 9.0)), 0)]
    for i in range(10):
        x = _cell(i)
        out.append(slot(join(*[box((a, 0.02, c), (b, 0.28, d)) for a, b, c, d in ((x - 3.4, x + 3.4, 5.0, 5.7), (x - 3.4, x + 3.4, -5.7, -5.0), (x - 3.4, x - 2.7, -5.0, 5.0), (x + 2.7, x + 3.4, -5.0, 5.0))]), 1))
    return merge(*out)


def trial_marks(n):
    """What has come of the first n tries: a full block for tooth on tooth, a low notch for a gap."""
    out = []
    for i, hit in enumerate(TRIALS):
        s, x = max(1e-3, min(1.0, n - i)), _cell(i)
        lo, hi = (-4.6, 4.6) if hit else (-4.6, -2.0)
        out.append(slot(box((x - 2.3 * s, -0.5, lo), (x + 2.3 * s, 0.24, lo + (hi - lo) * s)), 0 if hit else 1))
    return merge(*out)


TENS, IN_TEN = 13, 2.36  # the big ring's 130 teeth in tens: one ten for each turn of the little gear; degrees from tooth to tooth in a ten


def _tens(share, r0, r1, w, x, thick):
    """Thirteen combs round the little gear, each a piece of rim with ten teeth: as much of comb i as share(i), 0..1. The same points at any share."""
    out = []
    for i in range(TENS):
        s = max(0.0, min(1.0, share(i)))
        first = -360.0 * i / TENS - 4.5 * IN_TEN  # (in the order they come round)
        long = max(1e-3, s) * 9.0 * IN_TEN
        a = np.radians(np.linspace(first, first + long, 12))
        rim = [((r0 + 0.9) * math.sin(q), (r0 + 0.9) * math.cos(q)) for q in a] + [(r0 * math.sin(q), r0 * math.cos(q)) for q in a[::-1]]
        out.append(extrude(rim, x, x + thick * max(1e-3, min(1.0, 20 * s))))
        for k in range(10):
            q = max(1e-3, min(1.0, 10.0 * s - k))
            out.append(_radial(first + IN_TEN * k, r0 + 0.5, r0 + 0.5 + (r1 - r0 - 0.5) * q, w, x, thick * q))
    return join(*out)


def ratio_ring():
    """The big ring's teeth told off in tens round the little gear, not lit yet: painted in the plane of its face."""
    return _tens(lambda i: 1.0, 18.2, 21.8, 0.46, 0.0, 0.5)


def _radial(deg, r0, r1, w, x=0.0, t=0.5):
    a = math.radians(deg)
    u, v = np.array([math.sin(a), math.cos(a)]), np.array([math.cos(a), -math.sin(a)])
    return extrude([tuple(r0 * u - w / 2 * v), tuple(r0 * u + w / 2 * v), tuple(r1 * u + w / 2 * v), tuple(r1 * u - w / 2 * v)], x, x + t)


def ratio_marks(n):
    """The tens that have gone by, lit: n of them (a share of one: so many of its teeth)."""
    return _tens(lambda i: n - i, 18.0, 22.2, 0.62, 0.1, 0.7)


def clutch_stand():
    """What the sawn clutch stands on: its shaft goes on behind it into a plate on a foot."""
    return join(bar([(-92.0, 0.0), (-92.0, NOSE_R), (SLICE[0] - LIFT, NOSE_R), (SLICE[0] - LIFT, 0.0)], 32), DG_box((-92.0, -13.0, -AXIS + 1.2), (-84.0, 13.0, 9.0), 1.0), DG_box((-108.0, -34.0, -AXIS + 0.02), (-66.0, 34.0, -AXIS + 6.0), 1.0))


def floor_slab():
    """The workshop's floor (its top at z = 0)."""
    return box((-4800.0, -5600.0, -60.0), (4800.0, 1900.0, 0.0))


# ---------------------------------------------------------------- every object: its mesh, the part it belongs to, its materials (starter_pinion_set)

TEETH_STEEL, HAZE = "tooth steel", "tooth haze"


@functools.lru_cache(maxsize=None)
def parts() -> dict:
    """{object: ((V, F, slots), part, materials)}, in part millimetres."""
    P = {
        # what stands still
        "Housing": (housing(), "housing", ("cast", "sawn cast")), "Yoke": (yoke(), "motor_case", ("case steel", "sawn steel")), "End cap": (end_cap(), "motor_case", ("cast", "sawn cast")), "Magnets": (magnets(), "magnets", ("ferrite", "sawn ferrite")),
        "Rear bearing": (rear_bearing(), "bearings", ("bearing steel",)), "Front bearing": (front_bearing(), "bearings", ("bearing steel",)), "Brush plate": (brush_plate(), "brushes", ("plastic", "sawn plastic")),
        "Brushes": (brushes(), "brushes", ("carbon",)), "Brush springs": (brush_springs(), "brushes", ("spring steel",)), "Brush caps": (brush_caps(), "brushes", ("brass",)),
        "Annulus": (annulus(), "annulus", ("polyamide", "sawn polyamide")), "Annulus whole": (annulus(False), "annulus", ("polyamide",)),
        "Solenoid case": (solenoid_case(), "solenoid", ("case steel", "sawn steel")), "Bore tube": (bore_tube(), "solenoid", ("brass", "sawn brass")), "Bobbin": (bobbin(), "solenoid", ("plastic", "sawn plastic")),
        "Pull-in winding": (pull_in(), "windings", ("copper wire", "sawn copper")), "Hold-in winding": (hold_in(), "windings", ("copper wire dark", "sawn copper")),
        "Switch cap": (contact_cap(), "switch_cap", ("plastic", "sawn plastic")), "Contact bolts": (contact_bolts(), "terminals", ("copper", "brass")), "Motor strap": (motor_strap(), "terminals", ("copper",)),
        "Cable boot": (boot(), "cable", ("rubber",)), "Cable": (cable(), "cable", ("braid",)), "Cable clamp": (cable_clamp(), "cable", ("zinc",)), "Battery post": (battery_post(), "cable_post", ("plastic",)), "Plate": (bell_plate(), "stand", ("cast plate", "sawn cast")),
        "Flange bolts": (flange_bolts(), "fasteners", ("zinc",)), "Solenoid screws": (solenoid_screws(), "fasteners", ("zinc",)), "Lever pin": (lever_pin(), "lever", ("zinc",)),
        # what moves
        "Pinion": (pinion(), "pinion", (TEETH_STEEL,)), "Pinion blur": (pinion_blur(), "pinion", (TEETH_STEEL, HAZE)), "Ring gear": (ring_gear(), "ring_gear", ("ring steel",)), "Ring blur": (ring_blur(), "ring_gear", ("ring steel", HAZE)),
        "Flywheel": (flywheel(), "flywheel", ("flywheel iron", "zinc")), "Crank": (crank_stub(), "flywheel", ("shaft steel",)), "Output shaft": (output_shaft(), "shaft", ("shaft steel",)), "Stop ring": (stop_ring(), "shaft", ("spring steel",)),
        "Clutch shell": (clutch_shell(), "clutch", ("clutch steel",)), "Clutch open": (shell_open(0.0), "clutch", ("clutch steel", "sawn steel", "pocket steel")), "Roller springs": (roller_springs(0.0), "roller_springs", ("spring steel",)),
        **{f"Roller {k + 1}": (roller(), "rollers", ("roller steel",)) for k in range(N_ROLL)},
        "Collar": (guide_collar(), "collar", ("collar steel",)), "Sleeve clip": (sleeve_clip(), "clutch", ("spring steel",)), "Meshing spring": (meshing_spring(), "mesh_spring", ("spring steel",)), "Lever": (lever(), "lever", ("lever steel",)),
        "Plunger": (plunger(), "plunger", ("plunger iron",)), "Return spring": (return_spring(23.4), "return_spring", ("spring steel",)), "Contact rod": (rod(), "bridge", ("shaft steel", "copper")), "Bridge spring": (bridge_spring(17.9), "bridge_spring", ("spring steel",)),
        "Armature": (armature(), "armature", ("lamination", "shaft steel")), "Armature copper": (windings(), "armature", ("copper wire",)), "Commutator": (commutator(), "armature", ("copper",)), "Armature blur": (armature_blur(), "armature", ("lamination blur", "copper", "shaft steel")),
        "Sun shaft": (sun_shaft(), "armature", ("shaft steel", "sawn steel")), **{f"Planet {k + 1}": (planets(), "planets", ("planet steel",)) for k in range(3)}, **{f"Planet blur {k + 1}": (planets(True), "planets", ("planet steel", HAZE)) for k in range(3)},
        # the clutch sawn across
        "Shell slice": (shell_slice(), "clutch", ("clutch steel", "sawn steel", "pocket steel")), "Race slice": (race_slice(), "pinion", (TEETH_STEEL, "sawn race", "mark")), "Shaft slice": (shaft_slice(), "shaft", ("sawn steel",)), "Clutch stand": (clutch_stand(), "stand", ("cast plate",)),
        "Slice springs": (slice_springs(0.0), "roller_springs", ("spring steel",)), **{f"Slice roller {k + 1}": (roller(SLICE[0] + LIFT, SLICE[1] - 0.06), "rollers", ("roller steel",)) for k in range(N_ROLL)},
        # the switch
        "Switch case": (switch_case(), "switch", ("plastic",)), "Switch rotor": (switch_rotor(), "rotor", ("rotor plastic", "copper")), "Switch contacts": (switch_contacts(), "contacts", ("brass", "zinc")), "Switch wires": (switch_wires(), "wires", ("wire red",)),
        # the engine
        "Front half": (front_half(), "front_half", ("cast sweep", "sawn cast", "case sweep", "plastic sweep")), "Engine": (engine_block(), "engine", ("block iron", "head alloy", "cover black", "pan steel", "zinc", "belt")), "Engine plate": (engine_plate(), "stand", ("cast plate",)),
        "Engine stand": (engine_stand(), "engine_stand", ("stand paint",)), "Gearbox": (gearbox(), "gearbox", ("head alloy", "sawn cast")), "Bench": (floor_slab(), "bench", ("floor",)),
        # instruments (they stand on their posts) and marks
        "Dial case": (dial_case(), "dials", ("dial case",)), "Dial post": (dial_post(), "dials", ("dial case",)), "Dial arm": (dial_post(), "dials", ("dial case",)), "Dial foot": (dial_foot(), "dials", ("dial case",)),
        "Gauge case": (dial_case(), "gauge", ("dial case",)), "Gauge post": (dial_post(), "gauge", ("dial case",)), "Gauge arm": (dial_post(), "gauge", ("dial case",)), "Gauge foot": (dial_foot(), "gauge", ("dial case",)), "Board post": (dial_post(), "board", ("dial case",)), "Board arm": (dial_post(), "board", ("dial case",)), "Board foot": (dial_foot(), "board", ("dial case",)),
        "RPM face": (rev_face(), "dials", ("dial black", "dial white", "dial red")), "Idle face": (rev_face(), "gauge", ("dial black", "dial white", "dial red")), "Ratio face": (dial_face(5, 1), "gauge", ("dial black", "dial white", "dial red")),
        "Teeth face": (tick_ring(Z2, Z1), "gauge", ("dial black", "dial grey")), "Turns face": (tick_ring(100), "gauge", ("dial black", "dial grey")), "Trial board": (trial_board(), "board", ("dial black", "dial grey")),
        "RPM needle": (needle(), "graphic", ("glow needle",)), "Gauge needle": (needle(), "graphic", ("glow needle",)), "Teeth count": (tick_marks(Z2, 0.0, Z1, 0.0), "graphic", ("paint amber",)), "Turns count": (tick_marks(100, 0.0), "graphic", ("paint amber",)),
        "Trial marks": (trial_marks(0.0), "graphic", ("paint red", "paint amber")), "Tooth marks": (tooth_marks(0.0), "graphic", ("paint amber",)), "Ratio ring": (ratio_ring(), "graphic", ("dial grey",)), "Ratio marks": (ratio_marks(0.0), "graphic", ("paint amber",)),
        "Dimension": (dimension(0.0), "graphic", ("glow dimension",)), "Drive arrows": (chevrons(DRIVE_WAY, 15.0, 7.5, 0.0), "graphic", ("glow torque",)), "Back arrows": (chevrons(BACK_WAY, 15.0, 8.0, 0.0), "graphic", ("glow back",)),
        "Current in": (chevrons(CURRENT_IN, 11.0, 5.4, 0.0), "graphic", ("glow current",)), "Current over": (chevrons(CURRENT_OVER, 9.0, 4.8, 0.0), "graphic", ("glow current",)), "Current up": (chevrons(CURRENT_UP, 11.0, 5.4, 0.0), "graphic", ("glow current",)),
        "Small torque": (arrow(52.0, 13.0), "graphic", ("glow torque",)), "Big load": (block_arrow(236.0, 62.0, 1.6), "graphic", ("paint grey",)), "Turn arc": (arc_arrow(18.6, -60.0, -61.0, 3.0, 0.0), "graphic", ("glow torque",)), "Ring arc": (arc_arrow(128.0, 180.0, 181.0, 5.0, 0.0), "graphic", ("glow torque",)),
        "Slice torque": (arc_arrow(29.5, 0.0, 1.0, 3.2, 0.0), "graphic", ("glow torque",)), "Slice back": (arc_arrow(8.9, 0.0, 1.0, 1.9, 0.0), "graphic", ("glow back",)), "Wire current": (chevrons(WIRE_WAY, 9.0, 4.6, 0.0), "graphic", ("glow current",)),
    }
    return {k: ((m if len(m) == 3 else plain(m)), part, mats) for k, (m, part, mats) in P.items()}


_WIRE_FRONT = [(x, y - 8.0, z) for x, y, z in WIRE.tolist() if x > 44.0 and z > -61.0]  # (in front of the wire, as far as it hangs)
WIRE_WAY = [*_WIRE_FRONT[::-1], (0.0, -11.0, 0.0), *((-x, y, z) for x, y, z in _WIRE_FRONT)]


@functools.lru_cache(maxsize=None)
def verts(name) -> np.ndarray:
    """An object's own points in metres of the bench."""
    return np.asarray(parts()[name][0][0], float) * K
