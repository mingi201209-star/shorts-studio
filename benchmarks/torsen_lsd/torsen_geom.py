"""EP.78. The sectioned Torsen (its worm-gear type), an open differential with a dog clutch, a plate pack, an axle with two wheels, a corner
and the torque bars as plain numpy meshes (no Blender).

Written in a small car differential's own millimetres and built SCALE times as large. The frame of every set but the corner: x along the
axle (the wheel on ice at -x, the picture's left), y away from the lens, z up. What the saw opened keeps its half behind y = 0; the gears
and shafts stay whole, so that they can turn. The Torsen: two helical side gears on the axle and three pairs of element gears across it,
120 degrees apart; in each pair one element gear meshes with each side gear, and their spur ends mesh with each other. The tooth counts are
the drawing's (24 and 6: the gears' ratio is not the torque bias), and no one maker's part is claimed."""

from __future__ import annotations

import functools
import math

import numpy as np

from benchmarks.muffler_drain.muffler_geom import ball, box, grid, join, lathe, moved, prism, ring, rot, sweep
from benchmarks.open_diff import diff_geom as OD
from benchmarks.torque_converter.torque_geom import ARROW, bench
from benchmarks.turbocharger.turbo_geom import CUT, LIFT, half_lathe, half_ring, hexagon, merge, mirrored, plain, shift, xprism

SCALE = 2.5
MM = 0.001
K = MM * SCALE
FIT = 0.07  # a round fit's play: two round faces drawn with straight facets never cross, and still touch
AXIS = 96.0  # the opened units' axle over the floor
AXLE_Z, SLAB = 74.0, 4.0  # the wheels' own axle over the floor, on a sheet this thick (the ice under the opened unit is as thick)
STATIONS = {"unit": (0.0, 0.0, AXIS), "open": (520.0, 0.0, AXIS), "pack": (1010.0, 0.0, AXIS), "axle": (1560.0, 0.0, AXLE_Z), "corner": (2240.0, 0.0, 0.0)}


def turned_x(profile, n=64):
    """A solid turned about x from (x, r) points in order."""
    return lathe([(r, x) for x, r in profile], n, "x")


def ring_x(x0, x1, r0, r1, n=64):
    return ring([(r0, x0), (r1, x0), (r1, x1), (r0, x1)], n, "x")


def round_(count, one, start=0.0):
    return join(*[moved(one, R=rot("x", 2 * math.pi * (k + start) / count)) for k in range(count)])


# ---------------------------------------------------------------- the Torsen's gears

SIDE_Z, ELEMENT_Z, SPUR_Z = 24, 6, 12
R_SIDE, R_EL = 26.0, 10.5  # pitch radii
CENTRE = R_SIDE + R_EL  # an element gear's axis from the axle's
EL_X = 13.0  # its middle along the axle; a pair's two axes stand twice this apart
TAN_SIDE = R_SIDE / (4 * R_EL)  # the tangent of the side gear's helix angle (31.8 degrees); the element gear's is the rest of a right angle
MOD = 2 * R_SIDE / SIDE_Z * math.cos(math.atan(TAN_SIDE))  # the normal module, one for both
PLAY = 0.20  # of a unit: how much thinner each flank is cut (the mesh's own running clearance)
HELIX_HALF, SPUR_IN, SPUR_OUT, NECK, PIN_END = 15.4, 18.6, 26.6, 4.6, 36.0  # along an element gear: its worm part, its spur ends, its pins
FACE = 28.0  # the housing's faces stand this far out along an element gear, with THRUST between
THRUST = FACE - SPUR_OUT  # room to be pressed into (drawn far wider than the real one, or no picture could show it)
PAIRS = (60.0, 180.0, 300.0)  # degrees up from the lens's side round the axle: two pairs in front, one behind
SIDE_X = (1.6, 27.0)


def tooth(count, r_pitch, add, ded, half, slope):
    """One gear's outline as (radius, angle): a root, two flanks with a pitch point, a tip. half: a tooth's half thickness on the pitch circle; slope: how fast it widens inward."""
    out = []
    for k in range(count):
        a = 2 * math.pi * k / count
        w = lambda r: (half + (r_pitch - r) * slope) / r  # noqa: E731
        rr = [r_pitch - ded, r_pitch - 0.4 * ded, r_pitch, r_pitch + 0.55 * add, r_pitch + add]
        out += [(r, a - w(r)) for r in rr] + [(r, a + w(r)) for r in rr[::-1]]
    return np.array(out)


def gear_x(outline, twist, x0, x1, steps, chamfer=0.5):
    """An outline carried along x while it turns by twist radians a unit; its ends drawn in a little (a chamfer)."""
    P = []
    lo = outline[:, 0].min()
    for x, inset in [(x0, chamfer)] + [(x, 0.0) for x in np.linspace(x0 + chamfer, x1 - chamfer, steps)] + [(x1, chamfer)]:
        r = np.maximum(outline[:, 0] - inset, lo - 0.3)
        a = outline[:, 1] + twist * x
        P.append(np.stack([np.full(len(r), x), r * np.sin(a), r * np.cos(a)], 1))
    V, F = grid(np.array(P), close_v=True)
    m = len(outline)
    return V, F + [tuple(range(m))[::-1], tuple((len(P) - 1) * m + i for i in range(m))]


@functools.lru_cache(maxsize=None)
def outlines():
    a_n = math.tan(math.radians(21.0))
    cs, ce = math.cos(math.atan(TAN_SIDE)), math.sin(math.atan(TAN_SIDE))  # (the element gear's helix is the side gear's complement)
    side = tooth(SIDE_Z, R_SIDE, 0.80 * MOD, 1.10 * MOD, math.pi * R_SIDE / SIDE_Z / 2 - PLAY / cs, a_n / cs)
    worm = tooth(ELEMENT_Z, R_EL, 0.80 * MOD, 1.10 * MOD, math.pi * R_EL / ELEMENT_Z / 2 - PLAY / ce, a_n / ce)
    m = 2 * EL_X / SPUR_Z
    spur = tooth(SPUR_Z, EL_X, 0.75 * m, 1.05 * m, math.pi * EL_X / SPUR_Z / 2 - 0.34, math.tan(math.radians(20)))
    return side, worm, spur


def side_gear(s):
    """One side gear, its hub and its half of the axle out to the wheel (s: -1 the ice side, 1 the dry side). Both are cut to the same hand."""
    a, b = sorted((s * SIDE_X[0], s * SIDE_X[1]))
    teeth = gear_x(outlines()[0], TAN_SIDE / R_SIDE, a, b, 12)
    hub = turned_x([(s * 27.2, 0.0), (s * 27.2, 17.0), (s * 28.6, 17.0), (s * 28.6, SHAFT_R), (s * 65.87, SHAFT_R), (s * 65.87, 0.0)][:: 1 if s > 0 else -1])
    return join(teeth, shift(hub, (-s * 0.6, 0, 0)))


SHAFT_R = 10.0


def element_gear(flip):
    """One element gear about its own axis (x here): the worm part in its middle, a spur gear at each end, its pins. flip: half a spur tooth round, for the other gear of a pair."""
    _, worm, spur = outlines()
    half = np.column_stack([spur[:, 0], spur[:, 1] + (math.pi / SPUR_Z if flip else 0.0)])
    ends = [gear_x(half, 0.0, a, b, 2) for a, b in ((-SPUR_OUT, -SPUR_IN), (SPUR_IN, SPUR_OUT))]
    core = turned_x([(-PIN_END, 0.0), (-PIN_END, NECK - 0.5), (-PIN_END + 0.5, NECK), (-SPUR_IN - 0.5, NECK), (-SPUR_IN - 0.5, 7.4), (SPUR_IN + 0.5, 7.4), (SPUR_IN + 0.5, NECK), (PIN_END - 0.5, NECK), (PIN_END, NECK - 0.5), (PIN_END, 0.0)], 32)
    return merge(gear_x(worm, 1 / (TAN_SIDE * R_EL), -HELIX_HALF, HELIX_HALF, 52), *[plain(q, 1) for q in ends], core)


def across(deg):
    """The frame of the pair that stands deg round the axle: (its middle's direction, its axis): both square to the axle."""
    a = math.radians(deg)
    return np.array([0.0, -math.cos(a), math.sin(a)]), np.array([0.0, math.sin(a), math.cos(a)])


def element_frame(deg):
    """The rotation that lays an element gear (built along x) into its pair's place: x -> the pair's axis, z -> away from the axle."""
    n, t = across(deg)
    return np.stack([t, np.cross(n, t), n], 1)


# ---------------------------------------------------------------- the Torsen's housing, half sawn away

IN_R, OUT_R, WALL, HUB_R, HUB_END = 62.0, 69.0, (32.0, 40.0), 16.0, 60.0


def rib(sign):
    """The iron between the back pair and a front one: two flat faces the element gears' ends are pressed on, from where their planes meet out
    to the drum's wall (sign: 1 above). The front one is flat past the gear's pin, as far as the cut."""
    n1, t1 = across(60.0)
    apex = FACE / math.sin(math.radians(60.0))  # (the two faces' planes meet this far out)
    r, cut = IN_R + 1.0, math.radians(91.0)  # (a little behind the saw's cut)
    corner = (-r * math.cos(cut) - FACE * t1[1]) / n1[1] * n1 + FACE * t1  # where the front face's plane comes out there
    rim = np.linspace(cut, math.pi - math.asin(FACE / r), 16)
    pts = [apex * across(120.0)[0], corner, *(np.array([0, -math.cos(q), math.sin(q)]) * r for q in rim)]
    out = [(p[1], sign * p[2]) for p in pts]
    if sign > 0:
        out = out[::-1]
    V, F = prism(out, -WALL[0] - 1.0, WALL[0] + 1.0)
    return V[:, [2, 0, 1]], F


def housing():
    """The cast drum with its ends and hubs, the near half sawn away, and the two ribs behind that hold the element gears' pins."""
    w0, w1 = WALL
    r_in = SHAFT_R + LIFT * 2
    loop = [(-w0, IN_R), (-w0, r_in), (-HUB_END, r_in), (-HUB_END, HUB_R), (-w1 - 3.0, HUB_R), (-w1, HUB_R + 3.0), (-w1, OUT_R - 6.0), (-w0 - 2.0, OUT_R),
            (22.0, OUT_R), (22.0, FLANGE_R), (30.0, FLANGE_R), (30.0, OUT_R), (w0 + 2.0, OUT_R), (w1, OUT_R - 6.0), (w1, HUB_R + 3.0), (w1 + 3.0, HUB_R), (HUB_END, HUB_R), (HUB_END, r_in), (w0, r_in), (w0, IN_R)]
    drum = half_lathe(lambda a: loop, 84)
    return merge(drum, rib(1), rib(-1))


FLANGE_R, RING_R = 77.0, 86.0


def ring_gear():
    """The ring gear's half, bolted to the drum's flange: a rim with its teeth on the left face."""
    rim = half_lathe(lambda a: [(12.0, OUT_R + LIFT * 2), (22.0 - LIFT, OUT_R + LIFT * 2), (22.0 - LIFT, RING_R), (15.0, RING_R), (12.0, RING_R - 3.0)], 84)
    teeth = []
    for k in range(27):
        a = math.radians(3.6 + 172.8 * k / 26)
        teeth.append(moved(box((8.6, -1.5, 73.0), (12.2, 1.5, 83.6), 0.6), R=rot("x", -a) @ rot("x", 0.0)))
    bolts = [moved(hexagon(3.0, 3.0), (30.0 + LIFT, 73.0 * math.sin(a), 73.0 * math.cos(a))) for a in np.radians(np.linspace(14, 166, 8))]
    return merge(rim, *teeth, *bolts)


def thrust_washers():
    """Bronze rings: between the two side gears, and between each and the housing's end."""
    rings = [ring_x(-1.6 + LIFT, 1.6 - LIFT, 11.0, 19.0)] + [half_ring(*sorted((s * (28.0 + LIFT), s * (32.0 - LIFT))), SHAFT_R + LIFT * 2, 22.0) for s in (-1, 1)]
    return merge(*rings)


def pedestal(x0, x1, bore, r, wide=20.0, up=AXIS, spread=4.0):
    """A bearing block on a foot: round its bore, down to the floor."""
    block = ring_x(x0, x1, bore, r, 56)
    column = box((x0 + 0.6, -wide / 2, -up + 5.0), (x1 - 0.6, wide / 2, -r * math.cos(math.asin(min(0.98, wide / 2 / r))) + 0.4))
    foot = box((x0 - spread, -wide / 2 - 14.0, -up + LIFT), (x1 + spread, wide / 2 + 14.0, -up + 5.4), 2.0)
    return join(block, column, foot)


def stands(x0, x1, bore, r, **kw):
    return join(pedestal(x0, x1, bore, r, **kw), pedestal(-x1, -x0, bore, r, **kw))


# ---------------------------------------------------------------- a wheel

WHEEL_R, WHEEL_HALF, TREAD = 70.0, 15.0, 20
WHEEL_X = 80.0  # by the opened Torsen


def wheel(s=1, r=WHEEL_R, half=WHEEL_HALF):
    """A tyre on a five-spoke rim about x, its middle at 0, its outer side at s: rubber, aluminium, black. The tread's blocks stand 18 degrees apart."""
    k = r / 70.0
    body = [(-0.80 * half, 46.0 * k), (-half, 50.0 * k), (-half * 1.02, 58.0 * k), (-0.90 * half, 65.0 * k), (-0.72 * half, 67.0 * k)]
    body = body + [(-x, q) for x, q in body[::-1]]
    tyre = ring([(q, x) for x, q in body], 80, "x")
    one = []
    for side in (-1, 1):
        a, b = sorted((side * 0.10 * half, side * 0.86 * half))
        q = np.linspace(-0.083, 0.083, 6)
        block = [(r * math.sin(v), r * math.cos(v)) for v in q] + [(5.4 * k, 66.0 * k), (-5.4 * k, 66.0 * k)]
        one.append(moved(prism_x(block, a, b), R=rot("x", math.pi / TREAD * (0.5 + 0.5 * side))))
    tread = round_(TREAD, join(*one))
    rim = ring([(43.0 * k, -0.84 * half), (47.0 * k, -0.84 * half), (47.0 * k, 0.84 * half), (43.0 * k, 0.84 * half)], 72, "x")
    hub = turned_x([(-0.98 * half, 0.0), (-0.98 * half, 15.0 * k), (0.60 * half, 15.0 * k), (0.72 * half, 12.0 * k), (0.72 * half, 0.0)], 40)
    spoke = prism([(-5.0 * k, 11.0 * k), (5.0 * k, 11.0 * k), (7.4 * k, 44.0 * k), (-7.4 * k, 44.0 * k)], -0.36 * half, 0.36 * half)
    spokes = round_(5, (spoke[0][:, [2, 0, 1]], spoke[1]))
    nuts = round_(5, moved(hexagon(1.9 * k, 2.6 * k), (0.59 * half, 0, 9.0 * k)), 0.5)
    valve = moved(turned_x([(0.0, 0.0), (0.0, 1.1 * k), (6.0 * k, 1.1 * k), (6.0 * k, 0.0)], 12), (0.5 * half, 0, 41.6 * k), rot("x", 0.0))
    out = merge(plain(join(tyre, tread)), plain(rim, 1), plain(hub, 1), plain(spokes, 1), plain(nuts, 2), plain(moved(valve, R=rot("x", 0.62)), 2))
    return out if s > 0 else mirrored(out)


def slab(x0, x1, y0, y1, top, bottom):
    return box((x0, y0, bottom + LIFT), (x1, y1, top - LIFT), 3.0)


# ---------------------------------------------------------------- the open differential (EP.71's bevel gears) and the dog clutch that locks it

OF = 600.0  # EP.71's metres in these units
OBACK, OPIN, OSHAFT = OD.BACK * OF, OD.PIN * OF, OD.SHAFT * OF  # 33, 4.2, 7.2
CASE_IN, CASE_OUT, CASE_W, CASE_HUB = 40.5, 46.5, 41.0, 15.0
DOG_X, DOG_L, DOG_R = 58.0, 6.0, (10.6, 16.0)  # the housing's own dogs: from its hub's end outward
COLLAR_OFF, COLLAR_L, DOGS = 9.0, 13.0, 6  # how far the collar stands off when it is open


def bevel(bore):
    V, F = OD.gear(bore)
    return np.asarray(V) * OF, F


def side_bevel(s):
    """A side gear and its shaft; the left one's shaft is splined where the collar rides."""
    V, F = bevel(OD.SHAFT)
    teeth = (V[:, [2, 1, 0]] * (s, 1, 1), F)
    body = turned_x([(s * 19.4, 0.0), (s * 19.4, OSHAFT), (s * 118.0, OSHAFT), (s * 119.0, OSHAFT - 1.0), (s * 119.0, 0.0)][:: 1 if s > 0 else -1], 48)
    out = [teeth, body]
    if s < 0:
        out.append(round_(12, box((-97.0, -0.9, OSHAFT - 0.5), (-DOG_X - DOG_L - 0.6, 0.9, OSHAFT + 1.4))))
    flange = turned_x([(s * 113.0, 0.0), (s * 113.0, 20.0), (s * 118.6, 20.0), (s * 118.6, 0.0)][:: 1 if s > 0 else -1], 56)
    return join(*out, flange, *[moved(hexagon(2.4, 2.4), (118.6 if s > 0 else -121.0, 14.0 * math.sin(a), 14.0 * math.cos(a))) for a in np.linspace(0, 2 * math.pi, 5, endpoint=False)])


def pinion():
    """A spider gear about z, its back at the top."""
    return bevel(OD.PIN + OD.BUSH)


def cross_pin():
    return lathe([(0.0, -CASE_OUT + 1.0), (OPIN, -CASE_OUT + 1.0), (OPIN, CASE_OUT - 1.0), (0.0, CASE_OUT - 1.0)], 40)


def dog(x0, x1, start=0.0, count=DOGS, play=0.0):
    """Teeth on a ring's face: each a sector, half a pitch wide less its play."""
    r0, r1 = DOG_R
    w = math.pi / count / 2 - play
    a = np.linspace(-w, w, 7)
    out = [(r1 * math.sin(q), r1 * math.cos(q)) for q in a] + [(r0 * math.sin(q), r0 * math.cos(q)) for q in a[::-1]]
    V, F = prism(out, x0, x1)
    return round_(count, (V[:, [2, 0, 1]], F), start)


def open_case():
    """The cast carrier, its near half sawn away: it holds the cross pin; its left hub ends in dogs (these are whole: the collar slides into them)."""
    b, r_in = OBACK + LIFT, OSHAFT + LIFT * 2
    loop = [(-b, CASE_IN), (-b, r_in), (-DOG_X, r_in), (-DOG_X, CASE_HUB), (-CASE_W - 3.0, CASE_HUB), (-CASE_W, CASE_HUB + 3.0), (-CASE_W, CASE_OUT - 5.0), (-CASE_W + 5.0, CASE_OUT),
            (24.0, CASE_OUT), (24.0, 60.0), (31.0, 60.0), (31.0, CASE_OUT), (CASE_W - 5.0, CASE_OUT), (CASE_W, CASE_OUT - 5.0), (CASE_W, CASE_HUB + 3.0), (CASE_W + 3.0, CASE_HUB), (DOG_X, CASE_HUB), (DOG_X, r_in), (b, r_in), (b, CASE_IN)]
    face = ring_x(-DOG_X - LIFT, -DOG_X + 4.0, OSHAFT + LIFT * 3, DOG_R[1])
    return merge(half_lathe(lambda a: loop, 84), face, dog(-DOG_X - DOG_L, -DOG_X))


def open_ring():
    rim = half_lathe(lambda a: [(14.0, CASE_OUT + LIFT * 2), (24.0 - LIFT, CASE_OUT + LIFT * 2), (24.0 - LIFT, 66.0), (17.0, 66.0), (14.0, 63.0)], 72)
    teeth = [moved(box((11.0, -1.4, 50.0), (14.2, 1.4, 63.6), 0.5), R=rot("x", -math.radians(4 + 172 * k / 22))) for k in range(23)]
    return merge(rim, *teeth)


def collar():
    """The sliding ring: splined on the left shaft, a groove for its fork, dogs on its right face. Built locked (pushed home)."""
    x1 = -DOG_X - DOG_L - 0.3
    x0 = x1 - COLLAR_L
    r_in = OSHAFT + 1.4 + 2 * FIT
    body = ring([(r_in, x0), (17.0, x0), (17.0, x0 + 3.6), (13.6, x0 + 3.6), (13.6, x0 + 8.4), (17.0, x0 + 8.4), (17.0, x1), (r_in, x1)], 72, "x")
    keys = round_(12, box((x0 + 0.4, -0.86, OSHAFT + LIFT * 2), (x1 - 0.4, 0.86, r_in + 0.4)), 0.5)
    return join(body, keys, dog(x1 - 0.2, x1 + DOG_L - 0.5, 0.5, play=0.03))


def fork():
    """What pushes the collar: two prongs in its groove, a post, a shoe that slides on its rail. (Built with the collar home.)"""
    x = -DOG_X - DOG_L - 0.3 - COLLAR_L + 6.0
    a = np.linspace(math.radians(90), math.radians(270), 24)
    arc = [(21.0 * math.sin(q), 21.0 * math.cos(q)) for q in a] + [((13.6 + LIFT * 2) * math.sin(q), (13.6 + LIFT * 2) * math.cos(q)) for q in a[::-1]]
    V, F = prism(arc, x - 2.2, x + 2.2)
    return join((V[:, [2, 0, 1]], F), box((x - 3.2, -5.0, -AXIS + 14.0), (x + 3.2, 5.0, -19.0)), box((x - 11.0, -8.0, -AXIS + 7.0 + LIFT), (x + 11.0, 8.0, -AXIS + 15.0), 1.5))


def rail():
    return join(box((-94.0, -5.0, -AXIS + LIFT), (-61.0, 5.0, -AXIS + 7.0)), box((-95.5, -14.0, -AXIS + LIFT), (-60.0, 14.0, -AXIS + 3.0), 1.5))


# ---------------------------------------------------------------- the clutch pack

HUB_IN, HUB_TIP = 17.0, 20.0
STEEL_T, CORE_T, PAPER_T = 2.6, 1.2, 1.3
STEELS, FRICTIONS = 5, 4
STEEL_R, FRICTION_R = 46.0, 52.0
SPRING_H = 9.0
WALL_X, NUT_X = -25.0, 14.0
SPREAD = 5.2  # room between the plates before they are stacked


def splined(x0, x1, r0, r1, count=24):
    """A shaft with straight keys."""
    return join(turned_x([(x0, 0.0), (x0, r0), (x1, r0), (x1, 0.0)], 72), round_(count, box((x0 + 0.5, -1.05, r0 - 0.5), (x1 - 0.5, 1.05, r1))))


def pack_hub():
    """The splined hub on its shaft; at its right end the wheel-speed ring turns with it."""
    return join(splined(WALL_X + 1.2, 64.0, HUB_IN, HUB_TIP), turned_x([(-58.0, 0.0), (-58.0, 9.0), (92.0, 9.0), (92.0, 0.0)], 48))


def tone_ring():
    """A toothed ring for a wheel-speed sensor: 48 slots."""
    return join(ring_x(68.0, 74.0, 9.0 - 0.3, 24.0, 96), round_(48, box((68.0, -0.95, 23.5), (74.0, 0.95, 27.5))))


def plate(r_in, r_out, x0, x1, tabs=0, holes=0):
    out = [ring_x(x0, x1, r_in, r_out, 96)]
    if tabs:
        out.append(round_(tabs, box((x0, -4.2, r_out - 0.6), (x1, 4.2, r_out + 3.0))))
    return join(*out)


def steel_plate():
    """A steel plate, keyed on the hub, eight lightening slots marked in its face (its turning can be seen); its left face at x = 0."""
    body = plate(HUB_TIP + 2 * FIT, STEEL_R, 0.0, STEEL_T)
    marks = round_(8, prism_x([(-2.4, 27.0), (2.4, 27.0), (3.6, 40.0), (-3.6, 40.0)], STEEL_T - 0.1, STEEL_T + 0.03))
    keys = round_(24, box((0.0, -1.0, HUB_IN + LIFT * 2), (STEEL_T, 1.0, HUB_TIP + 0.3)), 0.5)
    return merge(plain(body), plain(keys), plain(marks, 1))


def prism_x(outline, x0, x1):
    """An outline in (y, z) carried from x0 to x1."""
    V, F = prism(outline, x0, x1)
    return V[:, [2, 0, 1]], F


def friction_core():
    """The steel middle of a friction plate, with the tabs that hold it to the basket; its middle at x = 0."""
    return plate(HUB_TIP + 2 * FIT, FRICTION_R, -CORE_T / 2, CORE_T / 2, tabs=0)


def friction_paper():
    """Friction paper on both faces, one thick here (the picture draws its thickness in x): twelve pads with oil grooves between them."""
    a = np.linspace(-0.232, 0.232, 8)
    pad = [(51.0 * math.sin(q), 51.0 * math.cos(q)) for q in a] + [(26.0 * math.sin(q), 26.0 * math.cos(q)) for q in a[::-1]]
    return round_(12, prism_x(pad, 0.0, 1.0))


def spring():
    """A Belleville spring one high in x (the picture draws its height): a cone with its rim at the wall."""
    return ring([(48.0, 0.0), (48.0, 0.16), (25.0, 1.0), (25.0, 0.84)], 80, "x")


def basket():
    """The drum the friction plates are held in, its near half sawn off."""
    x0, x1 = WALL_X, NUT_X + 5.0
    loop = [(x0 - 4.0, HUB_TIP + 3.0), (x0, HUB_TIP + 3.0), (x0, FRICTION_R + LIFT * 2), (x1, FRICTION_R + LIFT * 2), (x1, FRICTION_R + 5.0), (x0 - 1.0, FRICTION_R + 5.0), (x0 - 4.0, FRICTION_R + 2.0)]
    return half_lathe(lambda a: loop, 84)


def basket_stand():
    post = box((WALL_X - 3.0, 12.0, -AXIS + 5.0), (NUT_X + 2.0, 30.0, -50.9))
    foot = box((WALL_X - 10.0, 0.0, -AXIS + LIFT), (NUT_X + 9.0, 44.0, -AXIS + 5.4), 3.0)
    return join(post, foot)


def nut():
    """The ring that closes the pack; its left face at x = 0."""
    body = ring([(HUB_TIP + 2 * FIT, 0.0), (30.0, 0.0), (30.0, 3.0), (27.0, 5.0), (HUB_TIP + 2 * FIT, 5.0)], 72, "x")
    return join(body, round_(6, box((1.0, -3.0, 29.4), (4.0, 3.0, 32.4))))


def sensor():
    """The wheel-speed sensor on its bracket, its nose just off the toothed ring."""
    nose = lathe([(0.0, 27.9), (3.2, 27.9), (3.2, 34.0), (5.4, 34.0), (5.4, 48.0), (0.0, 48.0)], 32)
    lead = sweep([(0, 0, 47.0), (0, 3.0, 56.0), (0, 14.0, 62.0), (0, 34.0, 62.0)], 1.5, 12)
    arm = [box((-5.5, 4.0, 40.0), (5.5, 44.0, 45.0)), box((-5.5, 38.0, -AXIS + 4.0), (5.5, 44.0, 44.6)), box((-12.0, 24.0, -AXIS + LIFT), (12.0, 50.0, -AXIS + 5.0), 2.0)]
    return shift(join(nose, lead, *arm), (71.0, 0, 0))


TRACE_N, TRACE_W, TRACE_H, TRACE_LINE = 16, 6.4, 13.0, 1.5  # the strip's steps, a step's width, half the wave's height, the line's own width
TRACE_AT = (22.0, 60.0, 92.0)  # the strip's middle over the pack


def trace_board():
    w = (TRACE_N + 1) * TRACE_W / 2 + 3.0
    panel = box((-w, 0.0, -17.0), (w, 4.0, 17.0))
    rim = [box((-w - 2.0, -2.0, s * 17.0 - 1.4), (w + 2.0, 4.4, s * 17.0 + 1.4)) for s in (-1, 1)]
    posts = [box((s * (w - 8.0) - 2.5, 4.0 + LIFT, -AXIS - TRACE_AT[2] + 4.0), (s * (w - 8.0) + 2.5, 9.0, 12.0)) for s in (-1, 1)]
    foot = box((-w, -8.0, -AXIS - TRACE_AT[2] + LIFT), (w, 22.0, -AXIS - TRACE_AT[2] + 4.4), 3.0)
    return merge(plain(panel, 1), *rim, *[shift(p, (0, -LIFT, 0)) for p in posts], foot)


def trace_line():
    """One stretch of the sensor's line, one long along x (the picture draws its length and its slope): the strip's wave is these end to end."""
    return box((0.0, -1.0, -TRACE_LINE / 2), (1.0, -LIFT, TRACE_LINE / 2))


def trace_bend():
    """The round corner where two stretches of the line meet."""
    return lathe([(0.0, -1.02), (TRACE_LINE / 2, -1.02), (TRACE_LINE / 2, -LIFT), (0.0, -LIFT)], 20, "y")


def crumb():
    return hexagon(0.9, 0.8, "z")


# ---------------------------------------------------------------- the axle: two wheels, a closed differential, one wheel that can be lifted

AX_WHEEL, LIFT_Z = 140.0, 60.0  # (60 units: 15 cm on the set)
BALL_IN, BALL_OUT, BALL_R, DISC_X, DISC_R = 34.0, 98.0, 8.5, (118.0, 122.0), 42.0
CREEP = 1.0


def axle_case():
    """The closed differential on its stand, the shaft from the engine behind it."""
    drum = turned_x([(-24.0, 0.0), (-24.0, 11.0), (-20.0, 14.0), (-17.0, 22.0), (-13.0, 26.0), (13.0, 26.0), (17.0, 22.0), (20.0, 14.0), (24.0, 11.0), (24.0, 0.0)], 64)
    ribs = [ring_x(x - 1.4, x + 1.4, 25.0, 28.0) for x in (-9.0, 0.0, 9.0)]
    nose = lathe([(0.0, 18.0), (15.0, 18.0), (11.0, 40.0), (7.0, 42.0), (7.0, 96.0), (0.0, 96.0)], 40, "y")
    post = join(box((-10.0, -8.0, -AXLE_Z + 5.0), (10.0, 8.0, -24.0)), box((-20.0, -22.0, -AXLE_Z + LIFT), (20.0, 22.0, -AXLE_Z + 5.4), 3.0))
    return join(drum, *ribs, nose, post)


def joint_ball(x):
    return moved(ball(BALL_R, 28, 18), (x, 0, 0))


def half_shaft():
    """One long along x between two joints' middles (the picture draws its length: it slides in its joint)."""
    return turned_x([(0.0, 0.0), (0.0, 4.6), (1.0, 4.6), (1.0, 0.0)], 32)


def inner_stub(s):
    return join(turned_x([(s * 24.0 + s * LIFT, 0.0), (s * 24.0 + s * LIFT, 8.0), (s * BALL_IN, 8.0), (s * BALL_IN, 0.0)][:: s], 32), joint_ball(s * BALL_IN))


def outer_hub(s):
    """The wheel's stub: its joint, the bearing's journal, the brake disc and the flange the wheel is bolted to."""
    pts = [(BALL_OUT, 0.0), (BALL_OUT, 7.0), (DISC_X[0], 7.0), (DISC_X[0], 13.0), (125.27, 13.0), (125.27, 0.0)]
    body = turned_x([(s * x, r) for x, r in pts][:: s], 48)
    a, b = sorted((s * DISC_X[0], s * DISC_X[1]))
    disc = ring_x(a, b, 12.0, DISC_R, 96)
    face = s * DISC_X[0]
    dots = round_(12, join(*[moved(turned_x([(0.0, 0.0), (0.0, 1.7), (0.06, 1.7), (0.06, 0.0)], 14), (face - (0.05 if s > 0 else 0.01), y, z)) for y, z in ((0.0, 23.0), (4.2, 30.0), (8.0, 36.5))]))
    return merge(plain(join(body, disc, joint_ball(s * BALL_OUT))), plain(dots, 1))


CAL = math.radians(62.0)  # where the caliper sits round the disc: up and toward the lens
CAL_FACE = DISC_X[0] - 5.2  # the face the piston comes out of: the pad, its plate and its whole way fit between it and the disc
CAL_BACK, CAL_LEG = 107.4, 3.4  # the housing's back; a leg of the bridge, along the disc's edge
PAD_GAP = 3.0  # how far the open pad stands off its disc (far more than a real one, or no picture could show it close)
PAD_BACK = 1.9  # its lining and its steel plate together


def caliper(s):
    """The knuckle (a bearing ring on a sliding block) and a floating caliper: the piston's housing, two legs over the disc's edge with the
    open window between them that the pad and the disc are seen through, and the thin claw behind the disc."""
    x0, x1 = 108.0, 115.0
    ring_ = ring_x(x0, x1, 7.0 + FIT, 15.0, 48)
    arm = box((x0, 10.0, -7.0), (x1, 30.0, 7.0))
    shoe = box((x0 - 5.0, 28.0, -16.0), (x1 + 1.0, 33.0 - LIFT, 16.0))
    top, wide = 50.6, 9.4
    body = [box((CAL_BACK, -wide, 26.0), (CAL_FACE, wide, DISC_R + 1.0), 1.6), box((CAL_BACK + 0.5, -4.6, 13.0), (CAL_FACE - 0.2, 4.6, 28.0), 1.0)]
    cylinder = moved(turned_x([(CAL_BACK - 3.4, 0.0), (CAL_BACK - 3.4, 6.2), (CAL_BACK - 2.6, 7.2), (CAL_BACK + 0.6, 7.2), (CAL_BACK + 0.6, 0.0)], 40), (0, 0, 34.0))
    leg = box((CAL_BACK, -CAL_LEG / 2, DISC_R + 0.6), (DISC_X[1] + 1.9, CAL_LEG / 2, top), 0.8)
    legs = [shift(leg, (0, k * (wide - CAL_LEG / 2), 0)) for k in (-1, 1)]
    claw = box((DISC_X[1] + 1.0, -wide, 30.0), (DISC_X[1] + 1.9, wide, top))
    bolts = [moved(hexagon(1.9, 1.7), (CAL_BACK - 1.7, k * (wide - CAL_LEG / 2 - 0.3), 46.8)) for k in (-1, 1)]
    cal = moved(join(*body, cylinder, *legs, claw), R=rot("x", CAL))
    out = merge(plain(join(ring_, arm, shoe, cal)), plain(moved(join(*bolts), R=rot("x", CAL)), 1))
    return out if s > 0 else mirrored(out)


def pad(s):
    """The pad on the disc's near face, pressed on (its own frame's x = 0): the lining, the steel plate that carries it with its tab up in the
    caliper's window (there one sees the pad go), the piston behind."""
    def sector(r0, r1, w):
        a = np.linspace(-w, w, 12)
        return [(r1 * math.sin(q), r1 * math.cos(q)) for q in a] + [(r0 * math.sin(q), r0 * math.cos(q)) for q in a[::-1]]

    x0 = DISC_X[0]
    lining = prism_x(sector(29.4, 41.4, 0.40), x0 - PAD_BACK + 0.7, x0 - 0.10)
    plate_ = join(prism_x(sector(28.8, 41.0, 0.43), x0 - PAD_BACK, x0 - PAD_BACK + 0.7), box((x0 - PAD_BACK + 0.05, -4.6, 40.0), (x0 - PAD_BACK + 0.65, 4.6, 47.6)))
    piston = moved(turned_x([(x0 - 6.4, 0.0), (x0 - 6.4, 5.0), (x0 - PAD_BACK + 0.1, 5.0), (x0 - PAD_BACK + 0.1, 0.0)], 36), (0, 0, 34.0))
    m = merge(plain(moved(lining, R=rot("x", CAL))), plain(moved(join(plate_, piston), R=rot("x", CAL)), 1))
    return m if s > 0 else mirrored(m)


def upright(s):
    """The post the knuckle slides on, on a foot."""
    a, b = sorted((s * 104.0, s * 115.0))
    return join(box((a, 33.0, -AXLE_Z + 4.0), (b, 40.0, 92.0)), box((a - 8.0, 18.0, -AXLE_Z + LIFT), (b + 8.0, 62.0, -AXLE_Z + 5.0), 3.0))


# ---------------------------------------------------------------- the corner: an axle that rolls round a post

RIN, ROUT, CW_R, CW_HALF = 96.0, 176.0, 27.0, 8.5
CORNER_TOP = 3.0
PATH = (-34.0, 62.0)  # degrees round the post: from where the axle starts to where it ends (0: straight to the right of it)
SKID_N = 44


def corner_floor():
    """A round piece of asphalt on the garage's floor."""
    return lathe([(0.0, LIFT), (214.0, LIFT), (216.0, 1.0), (216.0, CORNER_TOP - 0.6), (215.0, CORNER_TOP), (0.0, CORNER_TOP)], 128)


def arc_strip(r, half, z0, z1, a0, a1, n=72):
    a = np.linspace(math.radians(a0), math.radians(a1), n)
    P = [[(q * math.cos(w), q * math.sin(w), z) for q, z in ((r - half, z0), (r + half, z0), (r + half, z1), (r - half, z1))] for w in a]
    V, F = grid(np.array(P), close_v=True)
    return V, F + [(3, 2, 1, 0), tuple(4 * (n - 1) + i for i in range(4))]


def path_line(r):
    """The way a wheel has to go, painted on the floor beside its tyre."""
    return arc_strip(r + (11.5 if r > (RIN + ROUT) / 2 else -11.5), 1.1, CORNER_TOP + LIFT, CORNER_TOP + 0.10, PATH[0] - 12.0, PATH[1] + 14.0)


def skid_piece():
    """One forty-fourth of the rubber the outer tyre leaves, at the start of its way: two dark bands under the tread."""
    step = (PATH[1] - PATH[0]) / SKID_N
    return join(*[arc_strip(ROUT + d, 2.9, CORNER_TOP + LIFT, CORNER_TOP + 0.08, 0.0, step * 1.002, 4) for d in (-3.7, 3.7)])


CZ = CORNER_TOP + CW_R + LIFT  # the little axle's height


def corner_axle():
    """The post's sleeve, the bar out to the wheels, the closed differential between them: everything but the wheels. It lies along x from the post."""
    sleeve = lathe([(6.2 + LIFT * 2, CZ - 9.0), (11.0, CZ - 9.0), (11.0, CZ + 9.0), (6.2 + LIFT * 2, CZ + 9.0)][:: 1], 40)
    sleeve = ring([(6.0 + LIFT * 2, CZ - 9.0), (11.0, CZ - 9.0), (11.0, CZ + 9.0), (6.0 + LIFT * 2, CZ + 9.0)], 40)
    bar = moved(turned_x([(9.6, 0.0), (9.6, 3.6), (ROUT + CW_HALF + 2.0, 3.6), (ROUT + CW_HALF + 2.0, 0.0)], 28), (0, 0, CZ))
    mid = (RIN + ROUT) / 2
    drum = moved(turned_x([(mid - 14.0, 0.0), (mid - 14.0, 6.0), (mid - 9.0, 13.0), (mid + 9.0, 13.0), (mid + 14.0, 6.0), (mid + 14.0, 0.0)], 48), (0, 0, CZ))
    lock = moved(round_(8, box((mid - 21.0, -1.6, 4.0), (mid - 13.0, 1.6, 9.4))), (0, 0, CZ))
    return join(sleeve, bar, drum, lock, moved(ring_x(mid - 21.0, mid - 14.0, 3.4, 7.8, 40), (0, 0, CZ)))


def corner_post():
    return lathe([(0.0, CORNER_TOP + LIFT), (20.0, CORNER_TOP + LIFT), (20.0, CORNER_TOP + 4.0), (6.0, CORNER_TOP + 7.0), (6.0, CZ + 14.0), (0.0, CZ + 14.0)], 48)


def corner_wheel():
    """A wheel of the axle set, small; it runs on the bar."""
    return wheel(1, CW_R, CW_HALF)


# ---------------------------------------------------------------- the bars

UNIT = 22.0  # the height that stands for a torque of one
METER_Z = 104.0  # the resistance's own board, beside the gears
TALL_Z = 160.0  # the same, on long legs behind an opened unit: its columns stand over it
BOARD_Z, COL, COL_X, COL_EDGE = 40.0, 21.0, 17.0, 0.9  # the columns' foot over the floor; a column's width; its place beside the middle; its edges' rounding


def board(half, units, foot_z=BOARD_Z):
    """A dark board on a foot with a groove at each unit, on which the columns stand and slide. Nothing is written on it."""
    top = UNIT * units + 5.0
    panel = box((-half, 0.0, -4.0), (half, 5.0, top), 0.0)
    shelf = box((-half, -13.0, -4.0), (half, 0.4, -LIFT))
    lines = [box((-half + 2.0, -0.12, UNIT * k - 0.45), (half - 2.0, 0.3, UNIT * k + 0.45)) for k in range(1, units + 1)]
    legs = [box((s * (half - 9.0) - 3.0, 1.0, -foot_z + 4.0), (s * (half - 9.0) + 3.0, 5.6, 0.0)) for s in (-1, 1)]
    foot = box((-half, -16.0, -foot_z + LIFT), (half, 22.0, -foot_z + 4.4), 3.0)
    return merge(panel, shelf, *[plain(q, 1) for q in lines], *legs, foot)


def column():
    """A column one high on z = 0, its back on the board, its four standing edges rounded (the picture stretches it along them, so they keep their shape)."""
    return box((-COL / 2, -11.0, 0.0), (COL / 2, -0.12 - LIFT, 1.0), COL_EDGE)


def bracket():
    """A bracket two units high, open to the left: what it holds together is all the axle gets."""
    h, w, y0, y1 = 2 * UNIT, 3.2, -9.0, -0.12 - LIFT
    return join(box((9.0, y0, 0.2), (9.0 + w, y1, h - 0.2)), box((0.0, y0, h - 0.2 - w), (9.4, y1, h - 0.2)), box((0.0, y0, 0.2), (9.4, y1, 0.2 + w)))


ARROW_T, ARROW_EDGE = 0.9, 0.45  # half an arrow's thickness, and its edges' chamfer (the picture sizes it all round alike: nothing is stretched)


def arrow_mark():
    """A solid arrow along +x, its flat face toward -y (EP.77's outline), cut from plate: its edges are chamfered, so that they catch the light."""
    P = np.asarray(ARROW, float)
    way = np.roll(P, -1, 0) - P
    way /= np.linalg.norm(way, axis=1)[:, None]
    area = 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    out = np.stack([way[:, 1], -way[:, 0]], 1) * np.sign(area)  # each edge's outward normal
    a, b = np.roll(out, 1, 0), out
    inner = P - ARROW_EDGE * (a + b) / (1.0 + np.sum(a * b, 1))[:, None]  # (each edge moved in by the chamfer: they meet here)
    rows = [np.column_stack([q[:, 0], np.full(len(q), y), q[:, 1]]) for q, y in ((inner, -ARROW_T), (P, ARROW_EDGE - ARROW_T), (P, ARROW_T - ARROW_EDGE), (inner, ARROW_T))]
    V, F = grid(np.array(rows), close_v=True)
    n = len(P)
    return V, F + [tuple(range(n))[::-1], tuple(3 * n + i for i in range(n))]


# ---------------------------------------------------------------- the parts

ELEMENTS = tuple((f"Element {i + 1}{ab}", deg, s) for i, deg in enumerate(PAIRS) for ab, s in (("A", -1), ("B", 1)))
RUBBER = ("tyre", "milled aluminium", "black steel")


# name: (mesh, station, part, materials: the body's and the sawn face's)
@functools.lru_cache(maxsize=None)
def parts() -> dict:
    steel = "gear steel"
    P = {
        "Housing": (housing(), "unit", "housing", ("cast iron", "sawn iron")),
        "Ring gear": (ring_gear(), "unit", "ring_gear", ("ring steel", "sawn steel")),
        "Side gear left": (side_gear(-1), "unit", "side_gear_left", (steel,)),
        "Side gear right": (side_gear(1), "unit", "side_gear_right", (steel,)),
        "Thrust washers": (thrust_washers(), "unit", "thrust_washers", ("bronze", "bronze")),
        **{n: (element_gear(s > 0), "unit", "element_gears", ("element steel", "spur steel")) for n, _, s in ELEMENTS},
        "Unit stands": (stands(47.0, 56.0, HUB_R + FIT, 21.0, wide=24.0), "unit", "unit_stands", ("black steel",)),
        "Unit ice": (slab(62.5, 99.0, -78.0, 78.0, AXIS - WHEEL_R, AXIS - WHEEL_R - SLAB), "unit", "ice", ("ice",)),
        "Unit base": (slab(62.5, 99.0, -78.0, 78.0, AXIS - WHEEL_R - SLAB, 0.0), "unit", "ice_base", ("concrete",)),
        "Unit dry": (slab(62.5, 99.0, -78.0, 78.0, AXIS - WHEEL_R, 0.0), "unit", "dry_floor", ("concrete",)),
        "Unit wheel left": (wheel(-1), "unit", "ice_wheel", RUBBER),
        "Unit wheel right": (wheel(1), "unit", "dry_wheel", RUBBER),
        "Open case": (open_case(), "open", "open_case", ("cast aluminium", "sawn aluminium")),
        "Open ring": (open_ring(), "open", "open_ring", ("ring steel", "sawn steel")),
        "Bevel left": (side_bevel(-1), "open", "bevel_left", (steel,)),
        "Bevel right": (side_bevel(1), "open", "bevel_right", (steel,)),
        "Spider top": (pinion(), "open", "spider_gears", ("element steel",)),
        "Spider low": (pinion(), "open", "spider_gears", ("element steel",)),
        "Cross pin": (cross_pin(), "open", "cross_pin", ("steel",)),
        "Collar": (collar(), "open", "lock_collar", ("collar steel",)),
        "Fork": (fork(), "open", "fork", ("black steel",)),
        "Fork rail": (rail(), "open", "fork_rail", ("steel",)),
        "Open stands": (stands(46.0, 53.0, CASE_HUB + FIT, 20.0, wide=22.0), "open", "open_stands", ("black steel",)),
        "Open end stands": (stands(102.0, 109.0, OSHAFT + LIFT, 13.0, wide=16.0), "open", "open_stands", ("black steel",)),
        "Pack hub": (pack_hub(), "pack", "pack_hub", ("steel",)),
        "Tone ring": (tone_ring(), "pack", "pack_hub", ("collar steel",)),
        **{f"Steel plate {k}": (steel_plate(), "pack", "steel_plates", ("plate steel", "black steel")) for k in range(STEELS)},
        **{f"Friction core {k}": (friction_core(), "pack", "friction_plates", ("collar steel",)) for k in range(FRICTIONS)},
        **{f"Paper {k}{ab}": (friction_paper(), "pack", "friction_plates", ("friction paper",)) for k in range(FRICTIONS) for ab in "lr"},
        "Spring": (spring(), "pack", "spring", ("spring steel",)),
        "Basket": (basket(), "pack", "basket", ("zinc", "sawn steel")),
        "Basket stand": (basket_stand(), "pack", "basket", ("black steel",)),
        "Pack nut": (nut(), "pack", "pack_nut", ("collar steel",)),
        "Pack stands": (join(pedestal(-54.0, -46.0, 9.0 + LIFT, 16.0, 18.0), pedestal(80.0, 88.0, 9.0 + LIFT, 16.0, 18.0)), "pack", "pack_stands", ("black steel",)),
        "Sensor": (sensor(), "prop", "abs_sensor", ("black plastic",)),
        "Trace board": (trace_board(), "prop", "trace", ("dial case", "dial white")),
        **{f"Trace {k:02d}": (trace_line(), "prop", "trace", ("wave ink",)) for k in range(TRACE_N + 1)},
        **{f"Trace bend {k:02d}": (trace_bend(), "prop", "trace", ("wave ink",)) for k in range(TRACE_N + 1)},
        **{f"Crumb {k}": (crumb(), "prop", "fx", ("friction paper",)) for k in range(CRUMBS)},
        "Axle case": (axle_case(), "axle", "axle_case", ("cast iron",)),
        "Axle ice": (slab(124.0, 178.0, -120.0, 190.0, SLAB, 0.0), "axle", "ice", ("ice",)),
        "Axle dry": (slab(124.0, 178.0, -120.0, 190.0, SLAB, 0.0), "axle", "dry_floor", ("concrete",)),
        **{f"{n} {side}": (f(s), "axle", f"{q}_{side}", m) for side, s in (("left", -1), ("right", 1)) for n, f, q, m in (
            ("Inner stub", inner_stub, "stub", ("steel",)), ("Hub", outer_hub, "hub", ("disc iron", "black steel")), ("Caliper", caliper, "caliper", ("caliper iron", "steel")), ("Pad", pad, "pad", ("friction paper", "plate steel")),
            ("Upright", upright, "upright", ("black steel",)), ("Wheel", wheel, "wheel", RUBBER))},
        **{f"Half shaft {side}": (half_shaft(), "axle", f"shaft_{side}", ("steel",)) for side in ("left", "right")},
        "Corner floor": (corner_floor(), "corner", "corner_floor", ("asphalt",)),
        "Inner line": (path_line(RIN), "corner", "corner_floor", ("line paint",)),
        "Outer line": (path_line(ROUT), "corner", "corner_floor", ("line paint",)),
        **{f"Skid {k:02d}": (skid_piece(), "corner", "skid_mark", ("skid rubber",)) for k in range(SKID_N)},
        "Corner axle": (corner_axle(), "corner", "corner_axle", ("steel",)),
        "Corner post": (corner_post(), "corner", "corner_post", ("black steel",)),
        "Corner wheel in": (corner_wheel(), "corner", "corner_wheel_in", RUBBER),
        "Corner wheel out": (corner_wheel(), "corner", "corner_wheel_out", RUBBER),
        "Bar board": (board(38.0, 4), "prop", "bar_board", ("dial case", "dial white")),
        "Tall board": (board(38.0, 4, TALL_Z), "prop", "bar_board", ("dial case", "dial white")),
        "Bar low": (column(), "prop", "bar_low", ("bar low",)),
        "Bar high": (column(), "prop", "bar_high", ("bar high",)),
        "Bracket": (bracket(), "prop", "bracket", ("dial white",)),
        "Tower board": (board(54.0, 5), "prop", "bar_board", ("dial case", "dial white")),
        **{f"Tower {t} {n}": (column(), "prop", f"tower_{t}", (f"bar {n}",)) for t in ("open", "torsen") for n in ("low", "high")},
        "Meter board": (board(16.0, 3, METER_Z), "prop", "meter_board", ("dial case", "dial white")),
        "Meter bar": (column(), "prop", "meter_bar", ("bar resist",)),
        "Bench": (bench(), "world", "bench", ("floor",)),
    }
    P["Unit ice"] = (shift(P["Unit ice"][0], (-161.5, 0, -AXIS)), *P["Unit ice"][1:])
    P["Unit base"] = (shift(P["Unit base"][0], (-161.5, 0, -AXIS)), *P["Unit base"][1:])
    P["Unit dry"] = (shift(P["Unit dry"][0], (0, 0, -AXIS)), *P["Unit dry"][1:])
    P["Axle ice"] = (shift(P["Axle ice"][0], (-302.0, 0, -AXLE_Z)), *P["Axle ice"][1:])
    P["Axle dry"] = (shift(P["Axle dry"][0], (0, 0, -AXLE_Z)), *P["Axle dry"][1:])
    return {k: ((m if len(m) == 3 else plain(m)), st, part, mats) for k, (m, st, part, mats) in P.items()}


CRUMBS = 9


@functools.lru_cache(maxsize=None)
def verts(name) -> np.ndarray:
    """A part's own points in metres, as built (its frame is its station's, or its own: torsen_sim.pose places it)."""
    return np.asarray(parts()[name][0][0], float) * K


def world(station, p=(0.0, 0.0, 0.0)) -> np.ndarray:
    """A point of a station (units) in the world (metres)."""
    return (np.asarray(STATIONS.get(station, (0.0, 0.0, 0.0)), float) + np.asarray(p, float)) * K
