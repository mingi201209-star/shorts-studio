"""EP.81. The parts' shapes: one cylinder of an in-line six sawn open along its front pair of valves, the whole six sawn along its exhaust
valves, a drum brake, the driveline, the valve-lift chart, the switch and its solenoid, and the dials. Pure numpy (the truck and its road:
jake_brake_road.py).

Lengths are part millimetres. Bolts, springs, the hose and the bearings are benchmarks/detail/geom.py's own. A part is a dict {material:
mesh} in its own frame (what turns, turns about its own origin); jake_brake_sim puts it in its place. The shapes are typical ones and no maker's drawing."""

from __future__ import annotations

import functools
import math

import numpy as np

from benchmarks.detail import geom as DG
from benchmarks.detail import params as DP

from . import jake_brake_mesh as M
from . import jake_brake_motion as W

LIFT = DP.LIFT
FIT = 0.12  # mm: the running fit of two turned parts drawn as many-sided bodies (their corners must not cut into each other as they turn)
BORE = 0.30  # and of a turned part in a hole whose outline was traced
CUT = -W.VALVE_Y  # the saw goes through the front pair of valves (y)
BACK = 86.0  # the slice's far side
TAU = 2 * math.pi

# ---------------------------------------------------------------- valve, seat, guide, spring

HEAD_R, STEM_R = 21.5, 4.0
DECK, SEAT_H = 118.0, 2.0  # the head's top face; the spring's washer on it
SPRING_LOW, SPRING_HIGH = DECK + SEAT_H, 162.0
TIP = 176.0  # a valve's tip, shut; the brake's own valve is PIN_FOOT shorter: its pin's foot lies between it and the bridge
PIN_FOOT = 4.0


def valve(tip):
    return {"valve": M.turned([(0, 0), (20.6, 0), (HEAD_R, 0.5), (HEAD_R, 1.8), (18.2, 5.1), (14.5, 6.4), (10.5, 8.6), (7.4, 12.0), (5.4, 17.5), (4.4, 26.0), (STEM_R, 34.0), (STEM_R, tip - 0.8), (STEM_R - 0.8, tip), (0, tip)], 72)}


def retainer():
    """The spring's upper seat and the two cotters that hang it on the stem."""
    r = STEM_R + LIFT
    plate = M.turned([(9.2, SPRING_HIGH + 4.6), (9.2, SPRING_HIGH - 1.6), (12.0, SPRING_HIGH - 1.6), (12.0, SPRING_HIGH), (16.9, SPRING_HIGH), (17.5, SPRING_HIGH + 0.6), (17.5, SPRING_HIGH + 2.6), (16.6, SPRING_HIGH + 3.4), (13.4, SPRING_HIGH + 4.0), (11.6, SPRING_HIGH + 6.8), (10.4, SPRING_HIGH + 6.8)], 56, loop=True)
    halves = [M.turned([(r, SPRING_HIGH - 1.0), (9.2 - LIFT, SPRING_HIGH - 1.0), (9.2 - LIFT, SPRING_HIGH + 7.6), (8.6, SPRING_HIGH + 8.2), (r, SPRING_HIGH + 8.2)], 28, loop=True, a0=a + 0.05, a1=a + math.pi - 0.05) for a in (0.3, 0.3 + math.pi)]
    return {"plated": plate, "steel": M.merge(*halves)}


def spring(inner=False):
    return DG.coil_spring(4.3, 33.0, 6.2, SPRING_HIGH - SPRING_LOW, detail=0.8)


def seat(half: bool):
    """The hardened ring let into the head's face, its cone LIFT off the valve's."""
    d = LIFT * math.sqrt(2)
    ring = [(HEAD_R + d, 0.0), (25.0, 0.0), (25.0, 6.4), (18.2 - 0.6, 6.4), (18.2 - 0.6, 5.1 + 0.6 + d), (HEAD_R + d, 1.8)]
    return M.turned(ring, 40 if half else 72, loop=True, a0=0.0, a1=math.pi if half else TAU)


def guide(half: bool, low=57.0):
    ring = [(STEM_R + LIFT, low + 1.0), (STEM_R + 1.0, low), (7.4, low), (8.0, low + 0.8), (8.0, DECK + 7.2), (7.0, DECK + 8.0), (STEM_R + 0.9, DECK + 8.0), (STEM_R + LIFT, DECK + 7.0)]
    return M.turned(ring, 24 if half else 40, loop=True, a0=0.0, a1=math.pi if half else TAU)


# ---------------------------------------------------------------- the head, sawn

HX, SHELF = 105.0, 168.0  # half the head's width; how far its shelf carries the camshaft's bracket out
PORT_Z = 60.0
_PORT = [(W.VALVE_X, 6.4, 17.6), (W.VALVE_X + 0.3, 14.0, 17.6), (33.5, 27.0, 17.6), (44.5, 43.0, 17.5), (64.0, 54.5, 17.2), (86.0, 59.4, 17.0), (HX, PORT_Z, 17.0), (HX + 14.0, PORT_Z, 17.0)]
HEAD_OUT = [(-HX, 0.0), (HX, 0.0), (HX, 90.0), (112.0, 96.0), (SHELF, 100.0), (SHELF, DECK), (-HX, DECK)]


@functools.lru_cache(maxsize=None)
def ports():
    """{side: (half tube, its outline in the saw's plane)}: +1 the exhaust's, -1 the intake's."""
    out = {}
    for side in (1, -1):
        pts = [(side * x, z, r) for x, z, r in (_PORT if side > 0 else _PORT[:-1] + [(HX + 14.0, PORT_Z, 17.0)])]
        out[side] = M.port(pts, CUT, m=44, n=18)
    return out


def _in_port(side):
    """The room of a port in space (negative inside), for what stands in it."""
    P = M.smooth_line([(side * x, z, r) for x, z, r in _PORT], 60)

    def f(Q):
        d = np.full(len(Q), 1e9)
        for a, b in zip(P, P[1:]):
            e = b[:2] - a[:2]
            t = np.clip(((Q[:, 0] - a[0]) * e[0] + (Q[:, 2] - a[1]) * e[1]) / (e @ e), 0, 1)
            r = a[2] + t * (b[2] - a[2])
            d = np.minimum(d, np.sqrt((Q[:, 0] - a[0] - t * e[0]) ** 2 + (Q[:, 1] - CUT) ** 2 + (Q[:, 2] - a[1] - t * e[1]) ** 2) - r)
        return d
    return f


WATER = [  # the head's water rooms where the saw meets them
    M.rounded([(-11, 24), (11, 24), (13, 50), (9, 84), (-9, 84), (-13, 50)], 7.0),
    M.rounded([(-97, 82), (-57, 79), (-57, 101), (-97, 103)], 6.0), M.rounded([(57, 79), (97, 80), (97, 103), (57, 103)], 6.0),
    M.rounded([(-97, 12), (-64, 12), (-68, 28), (-97, 34)], 5.0), M.rounded([(64, 12), (97, 12), (97, 34), (68, 28)], 5.0),
]


def head():
    """The head from the saw's plane back: its sawn face, its ports and water rooms, its outer skin with the holes for the far pair of valves."""
    openings = [ports()[s][1] for s in (1, -1)]
    guides = [[(s * W.VALVE_X - 8 - LIFT, 40), (s * W.VALVE_X + 8 + LIFT, 40), (s * W.VALVE_X + 8 + LIFT, DECK + 9), (s * W.VALVE_X - 8 - LIFT, DECK + 9)] for s in (1, -1)]
    seats = [[(s * W.VALVE_X - 25 - LIFT, -2), (s * W.VALVE_X + 25 + LIFT, -2), (s * W.VALVE_X + 25 + LIFT, 6.4 + LIFT), (s * W.VALVE_X - 25 - LIFT, 6.4 + LIFT)] for s in (1, -1)]
    front, up, down = (0, -1, 0), (0, 0, 1), (0, 0, -1)
    sawn = M.facing(M.face(HEAD_OUT, openings + guides + seats + WATER, CUT), front)
    tubes = []
    for s in (1, -1):
        hole = lambda P, s=s: np.where(P[:, 2] > 36, np.hypot(P[:, 0] - s * W.VALVE_X, P[:, 1] - CUT) - 8 - LIFT, 9.0)  # noqa: E731
        tube = M.cut(ports()[s][0], hole)[1]
        tubes.append(M.facing(M.cut(tube, lambda P, s=s: s * P[:, 0] - HX)[0], front))
        bore = M.turned([(8 + LIFT, 40.0), (8 + LIFT, DECK)], 20, a0=0.0, a1=math.pi, caps=False)
        tubes.append(M.facing(M.cut(M.moved(bore, (s * W.VALVE_X, CUT, 0)), _in_port(s))[1], front))
    inner = M.merge(*tubes, *(M.facing(M.pocket(p, CUT, 17.0, 4.0), front) for p in WATER))  # (less than any corner's own radius: the floor's corners stay corners)
    y0, y1 = CUT, BACK
    top = M.face([(-HX, y0), (SHELF, y0), (SHELF, y1), (-HX, y1)], [M.circle((s * W.VALVE_X, y), 8 + LIFT, 40) for s in (1, -1) for y in (-W.VALVE_Y, W.VALVE_Y)], DECK, "z")
    low = M.face([(-HX, y0), (HX, y0), (HX, y1), (-HX, y1)], [M.circle((s * W.VALVE_X, y), 25 + LIFT, 56) for s in (1, -1) for y in (-W.VALVE_Y, W.VALVE_Y)], 0.0, "z")
    right = M.face([(y0, 0), (y1, 0), (y1, 90.0), (y0, 90.0)], [M.circle((CUT, PORT_Z), 17.0, 56)], HX, "x")
    left = M.face([(y0, 0), (y1, 0), (y1, DECK), (y0, DECK)], [M.circle((CUT, PORT_Z), 17.0, 56)], -HX, "x")
    shelf = M.walls(HEAD_OUT[2:6], y0, y1)
    far = [M.moved(M.turned([(8 + LIFT, 30.0), (8 + LIFT, DECK)], 30, caps=False), (s * W.VALVE_X, W.VALVE_Y, 0)) for s in (1, -1)]
    far = [(V, F[:-2] if len(F[-1]) > 4 else F) for V, F in far]
    throat = [M.moved(M.turned([(25 + LIFT, 0.0), (25 + LIFT, 6.4), (17.6, 6.4), (17.0, 26.0), (8.0, 30.0)], 40, caps=False), (s * W.VALVE_X, W.VALVE_Y, 0)) for s in (1, -1)]
    throat = [(V, F[:-2] if len(F[-1]) > 4 else F) for V, F in throat]
    back = M.prism(HEAD_OUT, y1 - 0.5, y1, ends=(False, True))
    skin = M.merge(M.facing(top, up), M.facing(low, down), M.facing(right, (1, 0, 0)), M.facing(left, (-1, 0, 0)), M.facing(shelf, (1, 0, -1)), M.facing(back, (0, 1, 0)))
    return {"sawn": sawn, "cast": skin, "inner": M.merge(inner, *far, *throat)}


def head_fittings():
    """What is pressed into the head: seats and guides."""
    at = [(s * W.VALVE_X, y) for s in (1, -1) for y in (-W.VALVE_Y, W.VALVE_Y)]
    seats = M.merge(*(M.moved(seat(y < 0), (x, y, 0)) for x, y in at))
    guides = M.merge(*(M.moved(guide(y < 0, 57.0 if y < 0 else 100.0), (x, y, 0)) for x, y in at))
    washers = M.merge(*(M.moved(DG.washer(16.6, 35.0, SEAT_H, detail=0.8), (x, y, DECK)) for x, y in at))
    return {"steel": seats, "bronze": guides, "plated": washers}


# ---------------------------------------------------------------- the block, liner, piston, rod, crank

LINER_R, LINER_LOW = 76.5, -232.0
BLOCK_LOW = -482.0
_half = lambda r: math.sqrt(r * r - CUT * CUT)  # noqa: E731  (where a round of radius r meets the saw's plane)
CASE_X = 155.0  # half the crank's room: the rod's foot swings out to 152
BLOCK_OUT = [(-HX, -250.0), (-CASE_X - 12, -330.0), (-CASE_X - 12, BLOCK_LOW), (-CASE_X - 34, BLOCK_LOW), (-CASE_X - 34, BLOCK_LOW - 14), (CASE_X + 34, BLOCK_LOW - 14), (CASE_X + 34, BLOCK_LOW), (CASE_X + 12, BLOCK_LOW), (CASE_X + 12, -330.0), (HX, -250.0), (HX, 0.0), (-HX, 0.0)]
CASE = [(-72.0, LINER_LOW - 6), (-104.0, -272.0), (-CASE_X, -338.0), (-CASE_X, BLOCK_LOW - 20), (CASE_X, BLOCK_LOW - 20), (CASE_X, -338.0), (104.0, -272.0), (72.0, LINER_LOW - 6)]  # the crank's room
JACKET = [M.rounded([(s * 77.0, -14.0), (s * 95.0, -14.0), (s * 95.0, -176.0), (s * 77.0, -176.0)][::s], 7.0) for s in (1, -1)]
MAIN_R, PIN_R = 45.0, 38.0
SEAL = 74.0  # the plane of the crank room's back wall: behind the piston at its lowest


def block():
    low = LINER_LOW - 0.4
    wide = _half(LINER_R + FIT) + 0.2
    bore = [(-wide, 2.0), (-wide, low), (-_half(72.0), low), (-_half(72.0), LINER_LOW - 8), (_half(72.0), LINER_LOW - 8), (_half(72.0), low), (wide, low), (wide, 2.0)]
    front = (0, -1, 0)
    sawn = M.facing(M.face(BLOCK_OUT, [bore, CASE, *JACKET], CUT), front)
    skin = M.merge(M.facing(M.walls(BLOCK_OUT[:3], CUT, BACK), (-1, 0, 0)), M.facing(M.walls(BLOCK_OUT[2:5], CUT, BACK), (-1, 0, 1)), M.facing(M.walls(BLOCK_OUT[5:11], CUT, BACK), (1, 0, 0)),
                   M.facing(M.face([(-HX, CUT), (HX, CUT), (HX, BACK), (-HX, BACK)], [M.circle((0, 0), LINER_R + FIT, 90)], 0.0, "z"), (0, 0, 1)), M.facing(M.prism(BLOCK_OUT, BACK - 0.5, BACK, ends=(False, True)), (0, 1, 0)))
    a = math.asin(-CUT / (LINER_R + FIT))
    room = M.turned([(LINER_R + FIT, LINER_LOW), (LINER_R + FIT, 0.0)], 60, a0=-a, a1=math.pi + a, caps=False)
    step = M.turned([(72.0, LINER_LOW - 8), (72.0, LINER_LOW - LIFT), (LINER_R + FIT, LINER_LOW - LIFT)], 60, a0=-0.43, a1=math.pi + 0.43, caps=False)
    case = M.facing(M.walls(CASE[:4], CUT, SEAL), (1, 0, 0)), M.facing(M.walls(CASE[4:], CUT, SEAL), (-1, 0, 0))
    wall = M.facing(M.face(CASE, [M.circle((0, W.CRANK_Z), MAIN_R + 5.0, 64)], SEAL), front)  # (the bearing's ring covers the hole's edge)
    room, step = M.facing(room, front), M.facing(step, (0, 0, 1))
    hub = M.moved(M.turned([(MAIN_R + FIT, 0.0), (MAIN_R + 17, 0.0), (MAIN_R + 17, 9.0), (MAIN_R + 15.5, 10.5), (MAIN_R + FIT, 10.5)], 64, axis="y", loop=True), (0, SEAL - 10.5, W.CRANK_Z))
    return {"sawn": sawn, "cast": skin, "inner": M.merge(room, step, *case, wall, *(M.facing(M.pocket(p, CUT, 15.0, 5.0), front) for p in JACKET)), "machined": hub}


def liner():
    """The cylinder's wall: a sleeve, its front sawn off with the block."""
    a, b = (math.asin(-CUT / r) for r in (W.BORE_R, LINER_R))
    n = 64
    V, F = [], []
    for r, e, z in ((W.BORE_R, a, LINER_LOW), (W.BORE_R, a, -LIFT), (LINER_R, b, -LIFT), (LINER_R, b, LINER_LOW)):
        q = np.linspace(-e, math.pi + e, n + 1)
        V.append(np.stack([r * np.cos(q), r * np.sin(q), np.full(n + 1, z)], 1))
    quad = lambda k, m: [(k * (n + 1) + i + 1, k * (n + 1) + i, m * (n + 1) + i, m * (n + 1) + i + 1) for i in range(n)]  # noqa: E731
    V = np.concatenate(V)
    ends = [(0, n + 1, 2 * (n + 1), 3 * (n + 1)), (n, 3 * (n + 1) + n, 2 * (n + 1) + n, (n + 1) + n)]
    return {"bore": M.facing((V, quad(0, 1)), (0, -1, 0)), "sawn": M.merge(M.facing((V, ends[:1]), (0, -1, 0)), M.facing((V, ends[1:]), (0, -1, 0)), M.facing((V, quad(1, 2)), (0, 0, 1))), "cast": M.merge(M.facing((V, quad(2, 3)), (0, 1, 0)), M.facing((V, quad(3, 0)), (0, 0, -1)))}


RING_AT = ((-10.0, 3.0), (-19.0, 3.0), (-28.0, 4.2))  # each ring's top under the crown, and its height
SKIRT = -114.0


def piston():
    """The piston from its crown (z = 0) down: a steel crown with the combustion bowl, three rings, a hollow skirt; its pin through it."""
    r = W.BORE_R - 0.5
    side = [(r - 4.0, 0.0), (r - 1.0, -0.8)]
    for top, h in RING_AT:
        side += [(r, top + 0.6), (r, top + LIFT), (r - 3.6, top + LIFT), (r - 3.6, top - h - LIFT), (r, top - h - LIFT)]
    side += [(r, -36.0), (r - 1.4, -38.0), (r - 1.4, -42.0), (r + 0.1, -45.0), (r + 0.1, SKIRT + 3), (r - 0.8, SKIRT)]
    bowl = [(0, -7.0), (12.0, -9.0), (24.0, -14.0), (33.0, -14.6), (39.0, -11.0), (41.4, -4.0), (43.0, -0.6), (44.5, 0.0)]
    skin = bowl + side
    under = [(58.0, SKIRT), (58.0, -52.0), (52.0, -46.0), (0, -44.0)]
    body = M.turned((skin + under)[::-1], 96)
    rings = M.merge(*(M.turned([(r - 3.4, top - h), (W.BORE_R - FIT, top - h), (W.BORE_R - FIT, top), (r - 3.4, top)], 96, loop=True) for top, h in RING_AT))
    pin = M.moved(M.turned([(9.0, -57.9), (18.4, -57.9), (19.0, -57.2), (19.0, 57.2), (18.4, 57.9), (9.0, 57.9)], 48, axis="y", loop=True), (0, 0, -W.PIN_DOWN))
    return {"piston": body, "rings": rings, "steel": pin}


BIG_R, SMALL_R = 52.0, 29.0


def rod():
    """The connecting rod about its small end (the pin); its foot ROD below."""
    foot = (0.0, -W.ROD)
    f = M.less(M.blend(26, M.disc((0, 0), SMALL_R), M.bar((0, -20), 16.0, (0, -W.ROD + 40), 21.0), M.disc(foot, BIG_R), M.bar((-52, -W.ROD), 13, (52, -W.ROD), 13)), M.disc((0, 0), 19.0 + BORE), M.disc(foot, PIN_R + BORE))
    L = M.contour(f, (-80, -W.ROD - 70), (80, 45), 2.0, 4.0)
    body = M.prism(L[0], -17, 17, holes=L[1:], c=1.6)
    web = [M.prism(M.rounded([(-7, -44), (7, -44), (10, -W.ROD + 78), (-10, -W.ROD + 78)], 5), y0, y1, c=0.8) for y0, y1 in ((-20.5, -17), (17, 20.5))]
    bush = M.turned([(19.0 + FIT, -17.6), (22.6, -17.6), (22.6, 17.6), (19.0 + FIT, 17.6)], 48, axis="y", loop=True)
    shells = M.moved(M.turned([(PIN_R + FIT, -17.8), (PIN_R + 3.4, -17.8), (PIN_R + 3.4, 17.8), (PIN_R + FIT, 17.8)], 56, axis="y", loop=True), (0, 0, -W.ROD))
    bolts = M.merge(*(M.moved(DG.hex_bolt(12.0, 0.0, flange=True, detail=0.6, turn=0.3), (x, 0, -W.ROD - 13.0), M.rot("x", math.pi)) for x in (-53.0, 53.0)))
    return {"forged": M.merge(body, *web), "bronze": M.merge(bush, shells), "plated": bolts}


def crank():
    """One throw about the main bearings' axis, its pin straight up."""
    webs = []
    for y0, y1 in ((-38.0, -21.0), (21.0, 38.0)):
        f = M.blend(14, M.disc((0, W.CRANK_R), PIN_R + 15), M.disc((0, 0), MAIN_R + 14), M.less(M.disc((0, 0), 118.0), lambda x, z: 118.0 - (-z + 0.55 * np.abs(x) * -1 + 92.0)))
        L = M.contour(f, (-130, -130), (130, 150), 2.5, 5.0)
        webs.append(M.prism(L[0], y0, y1, c=2.4))
    pin = M.moved(M.turned([(0, -21.0), (PIN_R + 5, -21.0), (PIN_R + 5, -19.4), (PIN_R, -18.2), (PIN_R, 18.2), (PIN_R + 5, 19.4), (PIN_R + 5, 21.0), (0, 21.0)], 64, axis="y"), (0, 0, W.CRANK_R))
    front = M.turned([(0, -44.0), (MAIN_R - 1.5, -44.0), (MAIN_R, -42.5), (MAIN_R, -38.0), (0, -38.0)], 64, axis="y")
    rear = M.turned([(0, 38.0), (MAIN_R, 38.0), (MAIN_R, BACK - 2.0), (0, BACK - 2.0)], 64, axis="y")  # (short of the block's back cover)
    return {"forged": M.merge(*webs), "journal": M.merge(pin, front, rear)}


# ---------------------------------------------------------------- valve gear

LANE = {"brake": -27.0, "exhaust": 0.0, "intake": 27.0}  # y of each rocker and its lobe
BODY = {"brake": 9.0, "exhaust": 9.0, "intake": 8.5}  # half the width of a rocker's body
SHAFT_R, CAM_R = 13.5, 20.0
SHAFT_ENDS = (-50.0, 74.0)
BRIDGE_LOW = 178.0


def bridge(kind):
    """The bar that lets one rocker press two valves. The exhaust's has a hole at its front end, for the brake's pin. Heights as with the valves shut."""
    bar = M.rounded([(-8.2, -40.0), (8.2, -40.0), (8.2, 40.0), (-8.2, 40.0)], 7.6, 7)
    if kind == "exhaust":  # its front end is lower: the brake's small piston comes down over it by the brake's whole lift
        upper = M.rounded([(-8.2, -21.4), (8.2, -21.4), (8.2, 40.0), (-8.2, 40.0)], [1.5, 1.5, 7.6, 7.6], 7)
        bars = [M.prism(bar, BRIDGE_LOW, W.BRIDGE_TOP - 5.6, [M.circle((0, -W.VALVE_Y), 4.6 + FIT, 32)], c=1.0, axis="z"), M.prism(upper, W.BRIDGE_TOP - 7.0, W.BRIDGE_TOP - 2.4, c=1.0, axis="z")]
    else:
        bars = [M.prism(bar, BRIDGE_LOW, W.BRIDGE_TOP - 2.4, c=1.0, axis="z")]
    out = [*bars, M.moved(M.turned([(0, W.BRIDGE_TOP - 2.6), (8.0, W.BRIDGE_TOP - 2.6), (8.0, W.BRIDGE_TOP - 0.5), (7.5, W.BRIDGE_TOP), (0, W.BRIDGE_TOP)], 40), (0, 0, 0))]
    for y in (-W.VALVE_Y, W.VALVE_Y):
        if kind == "exhaust" and y < 0:
            out.append(M.moved(M.turned([(4.6 + FIT, TIP), (7.0, TIP), (7.6, TIP + 0.6), (7.6, BRIDGE_LOW + 0.2), (4.6 + FIT, BRIDGE_LOW + 0.2)], 36, loop=True), (0, y, 0)))
        else:
            out.append(M.moved(M.turned([(0, TIP), (7.0, TIP), (7.6, TIP + 0.6), (7.6, BRIDGE_LOW + 0.2), (0, BRIDGE_LOW + 0.2)], 36), (0, y, 0)))
    return {"forged": M.merge(*out)}


def pin():
    """The brake's pin: its foot under the bridge, on the front exhaust valve's tip; its head stands out of the bridge."""
    z0 = TIP - PIN_FOOT
    return {"steel": M.turned([(0, z0 + LIFT), (6.4, z0 + LIFT), (7.0, z0 + 0.6), (7.0, TIP - 0.6), (6.4, TIP - LIFT), (4.6, TIP - LIFT), (4.6, W.PIN_TOP - 0.6), (4.0, W.PIN_TOP), (0, W.PIN_TOP)], 36)}


def lobe_room(which, clear=0.9, step=4):
    """(x, z from the shaft's middle, in the rocker's own frame) -> under 0 where its lobe comes by at some turn of the camshaft, `clear` mm of air
    included: the body is hollowed out there, or the lobe's nose would run through it as the valve stands open."""
    L = W.lobe(which)
    phi = np.arctan2(L[:, 1], L[:, 0])
    k = np.argsort(phi)
    phi, r = phi[k], np.linalg.norm(L, axis=1)[k]
    thetas = np.arange(0.0, W.CYCLE, step)
    rock = [float(W.rocked(which, W.LIFTS[which](t))) for t in thetas]
    c0 = W.CAM - W.SHAFT

    def room(x, z):
        x, z = np.asarray(x, float), np.asarray(z, float)
        out = np.full(np.broadcast(x, z).shape, np.inf)
        for t, q in zip(thetas, rock):
            c, s = math.cos(q), math.sin(q)
            u, w = c * x - s * z - c0[0], s * x + c * z - c0[1]  # (where the body's point stands, from the cam's middle)
            a = float(W.cam_turn(t))
            ang = np.arctan2(w, u) + a  # (in the lobe's own frame: the shaft turns clockwise)
            ang = np.mod(ang + math.pi, TAU) - math.pi
            out = np.minimum(out, np.hypot(u, w) - np.interp(ang, phi, r, period=TAU) - clear)
        return out

    return room


@functools.lru_cache(maxsize=None)
def _rocker_lines(which):
    """A rocker's outline (x, z from the shaft's middle), at rest."""
    nose = W.NOSE[which] - W.SHAFT
    roller = np.array(W.roller_rest()) - W.SHAFT
    tip = nose + (0, 6.0 if which != "brake" else 9.0)
    f = M.blend(10, M.bar((0, 0), 23.0, tuple(tip * 0.55 + (0, 5.0)), 11.0), M.bar(tuple(tip * 0.55 + (0, 5.0)), 11.0, tuple(tip), 9.5 if which != "brake" else 12.0), M.bar((0, 0), 23.0, tuple(roller * 0.62 + (0, 4.0)), 13.0))
    f = M.less(f, M.disc((0, 0), SHAFT_R + BORE), M.disc(tuple(roller), W.ROLLER_R + 1.6), lobe_room(which))
    return M.contour(f, (min(nose[0], 0) - 40, -50), (roller[0] + 30, 60), 1.5, 3.0)


def rocker(which):
    """A rocker about its shaft's middle: hub, nose, the fork that carries the roller's pin. The nose is a round bar, so that it rolls on what it
    presses; the intake's is longer, to reach the middle of its bridge. The brake's nose carries a small piston instead (actuator)."""
    y, w = LANE[which], BODY[which]
    L = _rocker_lines(which)
    roller = np.array(W.roller_rest()) - W.SHAFT
    nose = W.NOSE[which] - W.SHAFT
    out = [M.prism(L[0], y - w, y + w, holes=L[1:2], c=1.1)]
    lines = [out[0]]
    for s in (-1, 1):  # the fork's two cheeks
        f = M.blend(4, M.bar(tuple(roller), 8.6, tuple(roller * 0.52 + (0, 4.0)), 10.0))
        C = M.contour(f, (0, -30), (roller[0] + 20, 40), 1.5, 2.6)[0]
        a, b = (y + s * (w - 0.4), y + s * (w + 3.2))
        lines.append(M.prism(C, a, b, c=0.8))
    axle = M.moved(M.turned([(0, y - w - 4.0), (4.2, y - w - 4.0), (5.0, y - w - 3.2), (5.0, y + w + 3.2), (4.2, y + w + 4.0), (0, y + w + 4.0)], 28, axis="y"), (roller[0], 0, roller[1]))
    parts = {"forged": M.merge(*lines), "steel": axle}
    if which != "brake":
        y0, y1 = (y - w + 0.8, y + w - 0.8) if which == "exhaust" else (-9.0, y + w - 0.8)
        parts["steel"] = M.merge(axle, M.moved(M.turned([(0, y0), (W.PAD_R - 0.8, y0), (W.PAD_R, y0 + 0.8), (W.PAD_R, y1 - 0.8), (W.PAD_R - 0.8, y1), (0, y1)], 56, axis="y"), (nose[0], 0, nose[1])))
    return parts


def roller(which):
    """The roller about its own axis, on its needles."""
    w = BODY[which] - 1.2
    ring = [(9.0, -w), (W.ROLLER_R - 0.7, -w), (W.ROLLER_R, -w + 0.7), (W.ROLLER_R, w - 0.7), (W.ROLLER_R - 0.7, w), (9.0, w)]
    needles = M.merge(*(M.moved(M.turned([(0, -w + 0.6), (1.95, -w + 0.6), (1.95, w - 0.6), (0, w - 0.6)], 10, axis="y"), (7.0 * math.cos(q), 0, 7.0 * math.sin(q))) for q in TAU * np.arange(11) / 11))
    return {"journal": M.turned(ring, 64, axis="y", loop=True), "steel": needles}


ACT_R = 8.0


def actuator():
    """The small piston in the brake rocker's nose, about the nose's middle: its round end presses the pin (oil pushes it out when the brake is on)."""
    q = np.radians(np.linspace(-90, -90 + 42, 9))
    dome = [(W.PAD_R * math.cos(a), W.PAD_R * math.sin(a)) for a in q if W.PAD_R * math.cos(a) < ACT_R]
    return {"steel": M.moved(M.turned([(0, -W.PAD_R)] + dome[1:] + [(ACT_R, dome[-1][1] + 0.6), (ACT_R, 6.0), (0, 6.0)], 44), (0, -W.VALVE_Y, 0))}


def camshaft():
    """The shaft with the two lobes every engine has, about its own axis, at theta = 0's turn."""
    a, b = SHAFT_ENDS
    shaft = M.turned([(0, a), (6.0, a), (6.0, a + 5.0), (CAM_R - 1.2, a + 5.0), (CAM_R - 1.2, a), (CAM_R - 0.0, a + 1.2), (CAM_R, b), (0, b)], 72, axis="y")
    lobes = [M.prism(W.lobe(w)[::3], LANE[w] - BODY[w] + 0.8, LANE[w] + BODY[w] - 0.8, holes=[M.circle((0, 0), CAM_R - 0.5, 48)], c=0.7) for w in ("exhaust", "intake")]
    return {"journal": shaft, "lobe": M.merge(*lobes)}


def brake_lobe():
    y = LANE["brake"]
    return {"brake lobe": M.prism(W.lobe("brake")[::3], y - BODY["brake"] + 0.8, y + BODY["brake"] - 0.8, holes=[M.circle((0, 0), CAM_R + LIFT, 72)], c=0.7)}


LOBE_OFF = 24.0  # how far out along the shaft (toward the lens) the brake's lobe starts: on the shaft's own end, never in front of it
LOBE_BACK = LANE["brake"] + BODY["brake"] - 0.8  # its back face when it is home: it grows from there


def rocker_shaft():
    a, b = SHAFT_ENDS
    plug = DG.socket_cap_screw(12.0, 0.0, detail=0.7, axis="y")
    return {"journal": M.turned([(0, a), (SHAFT_R - 1.0, a), (SHAFT_R, a + 1.0), (SHAFT_R, b), (0, b)], 64, axis="y"), "plated": M.moved((plug[0] * (1, -1, 1), [f[::-1] for f in plug[1]]), (0, a, 0))}


WALL = (54.0, 70.0)  # the bracket's faces (y)


def bracket():
    """The casting on the head's shelf that carries both shafts."""
    c, s = W.CAM, W.SHAFT
    f = M.blend(9, M.disc(tuple(s), 27.0), M.disc(tuple(c), 33.0), M.bar((s[0] - 4, DECK + 8), 14, tuple(s), 16), M.bar((c[0] + 4, DECK + 8), 16, tuple(c), 22))
    g = M.blend(5, lambda x, z: np.maximum(f(x, z), DECK - z), lambda x, z: np.maximum.reduce([62.0 - x, x - SHELF + 3, DECK - z, z - DECK - 13.0]))
    L = M.contour(M.less(lambda x, z: np.maximum(g(x, z), DECK + LIFT - z), M.disc(tuple(s), SHAFT_R + BORE), M.disc(tuple(c), CAM_R + BORE)), (40, DECK - 6), (SHELF + 14, 260), 2.0, 4.0)
    out = M.prism(L[0], *WALL, holes=L[1:], c=1.2)
    foot = M.box((62.0, WALL[0] - 14, DECK + LIFT), (SHELF - 3, WALL[0] + 1, DECK + 11.0), c=1.2)
    bolts = M.merge(*(M.moved(DG.hex_bolt(8.0, 0.0, flange=True, detail=0.8, turn=t), (x, WALL[0] - 7.4, DECK + 11.0)) for x, t in ((72.0, 0.2), (156.0, 0.7))))
    return {"cast": M.merge(out, foot), "plated": bolts}


# ---------------------------------------------------------------- the exhaust pipe, sawn with the head

FLANGE, PIPE_END = 11.0, 212.0


def manifold():
    x0 = HX + LIFT
    pipe = [(17.0 + LIFT, FLANGE), (22.0, FLANGE), (22.0, PIPE_END - x0 - 9), (27.0, PIPE_END - x0 - 7), (27.0, PIPE_END - x0), (17.0 + LIFT, PIPE_END - x0)]
    ring = [(17.0 + LIFT, 0.0), (28.0, 0.0), (28.0, FLANGE), (17.0 + LIFT, FLANGE)]
    half = M.merge(*(M.moved((M.turned(p, 30, loop=True, a0=0.0, a1=math.pi)[0][:, [2, 1, 0]], [f[::-1] for f in M.turned(p, 30, loop=True, a0=0.0, a1=math.pi)[1]]), (x0, CUT, PORT_Z)) for p in (pipe, ring)))
    bore = M.port([(HX + 0.1, PORT_Z, 17.0), (150.0, PORT_Z, 17.0), (PIPE_END, PORT_Z, 17.0)], CUT, m=6, n=18)[0]
    return {"hot iron": half, "inner": M.facing(M.moved(bore, (0, 0.05, 0)), (0, -1, 0))}


# ---------------------------------------------------------------- air: arrows

def marker():
    """One arrow of the air, 10 long, along +z, its middle at the origin."""
    return M.arrow(10.0, r=0.36, stem=0.15, head=0.56, n=12)


# ---------------------------------------------------------------- the work bar

BAR = (15.0, 190.0)  # half its width, its height
TICKS = 10


def work_bar():
    """An upright trough with ticks beside it: how much work stands in the pressed air. Its fill is a part of its own (work_fill)."""
    w, h = BAR
    back = M.prism(M.rounded([(-w - 5, -6), (w + 5, -6), (w + 5, h + 6), (-w - 5, h + 6)], 5), 6.0, 10.0, c=0.6)
    side = [M.box((s * w, -4.0, -5.0), (s * (w + 5), 7.0, h + 5), c=0.5) for s in (-1, 1)] + [M.box((-w - 1, -4.0, z0), (w + 1, 7.0, z1), c=0.5) for z0, z1 in ((-6.0, 0.0), (h, h + 6))]
    ticks = M.merge(*(M.box((w + 6.5, 2.0, z - (1.5 if k % 5 else 2.2)), (w + (17.0 if k % 5 else 26.0), 5.0, z + (1.5 if k % 5 else 2.2))) for k in range(TICKS + 1) for z in [h * k / TICKS]))
    rail = M.box((w + 4.5, 2.5, -4.0), (w + 7.5, 6.5, h + 4.0))
    return {"frame": M.merge(back, *side, rail), "tick": ticks}


def work_fill():
    """The bar's column, 1 high: scaled in z to what it shows."""
    w = BAR[0] - 0.6
    return {"work": M.box((-w, -2.4, 0.0), (w, 5.6, 1.0))}


STAND = 104.0  # from the block's flange down to the floor: the rod's foot swings by over it


def stand():
    """Two steel beams with cross pieces: what the sawn engine stands on."""
    z1 = BLOCK_LOW - 14.0 - LIFT
    beams = [M.box((s * (CASE_X + 2), CUT - 4, z1 - 26), (s * (CASE_X + 44), BACK + 26, z1), c=1.5) for s in (-1, 1)]
    legs = [M.box((s * (CASE_X + 10), y - 13, z1 - STAND + 4), (s * (CASE_X + 36), y + 13, z1 - 25), c=1.5) for s in (-1, 1) for y in (CUT + 10, BACK)]
    feet = [M.box((s * CASE_X, y - 18, z1 - STAND), (s * (CASE_X + 46), y + 22, z1 - STAND + 6), c=1.2) for s in (-1, 1) for y in (CUT + 10, BACK)]
    ties = [M.box((-CASE_X - 12, BACK + 4, z1 - 60), (CASE_X + 12, BACK + 14, z1 - 40), c=1.0)]
    return {"frame": M.merge(*beams, *legs, *feet, *ties)}


FLOOR = BLOCK_LOW - 14.0 - LIFT - STAND  # the floor under the cylinder's own origin


def post(length, r=6.0):
    """A plain post from z = 0 down to -length, with a foot."""
    return {"frame": M.merge(M.turned([(0, -length + 2), (r, -length + 2), (r, 0), (0, 0)], 24), M.turned([(0, -length), (r * 4, -length), (r * 4, -length + 5), (r * 3.4, -length + 7), (0, -length + 7)], 40))}


# ---------------------------------------------------------------- the whole engine: six cylinders sawn lengthwise

# Its own frame: x along the crankshaft (left to right in the picture), y away from the lens, z up; the lens stands on the intake's side. The
# single cylinder's parts go in turned a quarter round z (E_TURN): their +x (the exhaust side) points away from the lens. The section has a step:
# the block is sawn through the bores' middles (y = 0), the head through the exhaust valves (y = +31).
SIX = 6
PITCH = 166.0
E_X = tuple((i - 2.5) * PITCH for i in range(SIX))
E_HALF = 2.5 * PITCH + 104.0
E_TURN = M.rot("z", math.pi / 2)
FIRE = (0.0, 480.0, 240.0, 600.0, 120.0, 360.0)  # how far behind cylinder 1 each comes to its top (order 1-5-3-6-2-4)
E_DEPTH = 118.0  # how far the block goes back behind the saw's plane
E_LOW = -300.0  # where the x-ray panel over the truck ends: under the pistons
E_FLOOR = -560.0


def _engine_pillars(low):
    """Outlines (x, z) of what the saw leaves of the block between and beside the bores, from the deck down to `low` (or to the main bearings)."""
    r, w = LINER_R + FIT, 21.0
    end = W.CRANK_Z + MAIN_R + FIT  # (the bearings' upper edge)
    out = []
    edges = [-E_HALF, *(x for c in E_X for x in (c - r, c + r)), E_HALF]
    for a, b in zip(edges[::2], edges[1::2]):
        if low is not None:
            out.append([(a, low), (b, low), (b, 0.0), (a, 0.0)])
            continue
        mid = min(_mains(), key=lambda m: abs(m - (a + b) / 2))
        lo_a, lo_b = max(-E_HALF, min(a, mid - w)), min(E_HALF, max(b, mid + w))  # (it widens to its bearing under the pistons' lowest place, -299)
        out.append([(lo_a, end), (lo_b, end), (lo_b, -334.0), (b, -302.0), (b, 0.0), (a, 0.0), (a, -302.0), (lo_a, -334.0)])
    return out


def _dedupe(P):
    Q = []
    for p in P:
        if not Q or math.dist(p, Q[-1]) > 1e-6:
            Q.append(tuple(p))
    if math.dist(Q[0], Q[-1]) < 1e-6:
        Q.pop()
    return Q


CASE_Y = 156.0  # the crank room's back wall in the six: the throws and the rods' feet reach 152 behind the saw's plane


def engine_block(low=None):
    """The block's sawn pillars (each a solid), the wall behind them, the bearing caps, the crank room's wall stepped back. low: cut off level
    there (the panel's)."""
    pillars = M.merge(*(M.prism(_dedupe(p), 0.0, E_DEPTH - 8, c=0.0) for p in _engine_pillars(low)))
    z0 = low if low is not None else E_LOW
    back = M.box((-E_HALF, E_DEPTH - 8 + LIFT, z0), (E_HALF, E_DEPTH + 10, 0.0), c=1.0)
    out = {"sawn": pillars, "inner": back}
    if low is None:
        out["sawn"] = M.merge(pillars, *(M.prism(M.rounded([(c - 21, W.CRANK_Z - 88), (c + 21, W.CRANK_Z - 88), (c + 21, W.CRANK_Z - MAIN_R - FIT), (c - 21, W.CRANK_Z - MAIN_R - FIT)], 3), 0.0, 60.0, c=0.0) for c in _mains()))
        step = M.box((-E_HALF, E_DEPTH - 8 + LIFT, z0 - 14.0), (E_HALF, CASE_Y + 18, z0 - LIFT), c=1.0)
        out["inner"] = M.merge(back, step, M.box((-E_HALF, CASE_Y, -540.0), (E_HALF, CASE_Y + 18, z0 - 14.0 - LIFT), c=2.0))
    return out


def _mains():
    return [-E_HALF + 31.0] + [(a + b) / 2 for a, b in zip(E_X, E_X[1:])] + [E_HALF - 31.0]  # (each clear of the throws beside it)


def engine_liners():
    """Six half sleeves behind the saw's plane."""
    ring = [(W.BORE_R, LINER_LOW), (LINER_R, LINER_LOW), (LINER_R, -LIFT), (W.BORE_R, -LIFT)]
    half = M.turned(ring, 36, loop=True, a0=0.0, a1=math.pi)
    return {"bore": M.merge(*(M.moved(half, (x, LIFT, 0)) for x in E_X))}


E_HEAD_Y = 31.0  # the head's own saw plane


def engine_head():
    """The head sawn through the exhaust valves: a throat over each seat, turning away from the lens into the port."""
    throats = []
    for c in E_X:
        for s in (-1, 1):
            x = c + s * 31.0
            throats.append(M.rounded([(x - 17.4, 6.4 + LIFT), (x + 17.4, 6.4 + LIFT), (x + 18.5, 34.0), (x + 15.0, 58.0), (x + 8.2, 58.0), (x - 8.2, 58.0), (x - 15.0, 58.0), (x - 18.5, 34.0)], (0.0, 0.0, 7.0, 5.0, 0.0, 0.0, 5.0, 7.0)))
    water = [M.rounded([(c - 9, 30), (c + 9, 30), (c + 11, 60), (c + 7, 92), (c - 7, 92), (c - 11, 60)], 6.0) for c in E_X] + [M.rounded([(c - 15, 26), (c + 15, 26), (c + 15, 96), (c - 15, 96)], 7.0) for c in _mains()[1:-1]]
    out = [(-E_HALF, 0.0), (E_HALF, 0.0), (E_HALF, DECK), (-E_HALF, DECK)]
    front = (0, -1, 0)
    merged = []
    for xs in [c + s * 31.0 for c in E_X for s in (-1, 1)]:  # (one opening for a valve: seat, throat and guide touch, so their outline is drawn as one)
        merged.append([(xs - 25.0 - LIFT, -2.0), (xs + 25.0 + LIFT, -2.0), (xs + 25.0 + LIFT, 6.4 + LIFT), (xs + 17.6, 6.4 + LIFT), (xs + 18.5, 20.0), (xs + 18.5, 38.0), (xs + 16.0, 50.0), (xs + 11.0, 57.0), (xs + 8.0 + LIFT, 58.0), (xs + 8.0 + LIFT, DECK + 9.0),
                       (xs - 8.0 - LIFT, DECK + 9.0), (xs - 8.0 - LIFT, 58.0), (xs - 11.0, 57.0), (xs - 16.0, 50.0), (xs - 18.5, 38.0), (xs - 18.5, 20.0), (xs - 17.6, 6.4 + LIFT), (xs - 25.0 - LIFT, 6.4 + LIFT)])
    sawn = M.facing(M.face(out, merged + water, E_HEAD_Y), front)
    def open_top(mesh):  # (a throat's roof has the hole its valve's stem goes up through)
        V, F = mesh
        z, x = np.asarray(V)[:, 2], np.asarray(V)[:, 0]
        return V, [f for f in F if not (z[list(f)].min() > 57.0 and np.ptp(x[list(f)]) < 17.0) and z[list(f)].max() > 6.5]  # (nor has it a floor: the seat is there)

    inner = [open_top(M.facing(M.pocket(t, E_HEAD_Y, 34.0, 4.0), front)) for t in throats] + [M.facing(M.pocket(w, E_HEAD_Y, 14.0, 5.0), front) for w in water]
    y1 = E_DEPTH + 12.0
    skin = M.merge(M.facing(M.face([(-E_HALF, E_HEAD_Y), (E_HALF, E_HEAD_Y), (E_HALF, y1), (-E_HALF, y1)], [M.circle((c + s * 31.0, E_HEAD_Y), 8.0 + LIFT, 24) for c in E_X for s in (-1, 1)], DECK, "z"), (0, 0, 1)),
                   M.facing(M.walls([(E_HALF, 0.0), (E_HALF, DECK)], E_HEAD_Y, y1), (1, 0, 0)), M.facing(M.walls([(-E_HALF, 0.0), (-E_HALF, DECK)], E_HEAD_Y, y1), (-1, 0, 0)),
                   M.facing(M.prism(out, y1 - 0.5, y1, ends=(False, True)), (0, 1, 0)), M.facing(M.face([(-E_HALF, E_HEAD_Y), (E_HALF, E_HEAD_Y), (E_HALF, y1), (-E_HALF, y1)], [M.circle((c + s * 31.0, E_HEAD_Y), 25.0 + LIFT, 36) for c in E_X for s in (-1, 1)], 0.0, "z"), (0, 0, -1)))
    at = [(c + s * 31.0, E_HEAD_Y, 0.0) for c in E_X for s in (-1, 1)]
    return {"sawn": sawn, "cast": skin, "inner": M.merge(*inner), "steel": M.merge(*(M.moved(seat(True), p) for p in at)), "bronze": M.merge(*(M.moved(guide(True), p) for p in at)), "plated": M.merge(*(M.moved(DG.washer(16.6, 35.0, SEAT_H, detail=0.5), (x, y, DECK)) for x, y, _ in at))}


def engine_camshaft():
    """The long camshaft behind the valves, about its own axis (along x): three lobes for each cylinder, each cylinder's turned back by half of
    its place in the firing order."""
    shaft = M.turned([(0, -E_HALF + 6), (CAM_R - 1.0, -E_HALF + 6), (CAM_R, -E_HALF + 7), (CAM_R, E_HALF - 7), (CAM_R - 1.0, E_HALF - 6), (0, E_HALF - 6)], 40, axis="x")
    plain, brake = [], []
    for c, late in zip(E_X, FIRE):
        for which, w in ((k, BODY[k] - 0.8) for k in ("exhaust", "intake", "brake")):
            y = LANE[which]
            solid = M.prism(W.lobe(which)[::5], y - w, y + w, holes=[M.circle((0, 0), CAM_R - 0.5, 24)], c=0.8)
            solid = M.moved(solid, (0, 0, 0), M.rot("y", -math.radians(late) / 2))
            (brake if which == "brake" else plain).append(M.moved(M.moved(solid, R=E_TURN), (c, 0, 0)))
    return {"journal": shaft, "lobe": M.merge(*plain), "brake lobe": M.merge(*brake)}


def engine_rails():
    """The rocker shaft along the whole engine and the brackets that carry both shafts."""
    shaft = M.moved(M.turned([(0, -E_HALF + 10), (SHAFT_R, -E_HALF + 10), (SHAFT_R, E_HALF - 10), (0, E_HALF - 10)], 32, axis="x"), (0, W.SHAFT[0], W.SHAFT[1]))
    f = M.blend(9, M.disc(tuple(W.SHAFT), 24.0), M.disc(tuple(W.CAM), 31.0), M.bar((W.SHAFT[0] + 6, DECK + 8), 14, tuple(W.SHAFT), 16), M.bar((W.CAM[0] - 14, DECK + 8), 14, tuple(W.CAM), 22))
    g = lambda x, z: np.maximum(f(x, z), DECK + LIFT - z)  # noqa: E731
    L = M.contour(M.less(g, M.disc(tuple(W.SHAFT), SHAFT_R + BORE + 0.1), M.disc(tuple(W.CAM), CAM_R + BORE + 0.1)), (50, DECK - 6), (190, 250), 2.5, 5.0)
    plate = M.prism(L[0], -8.0, 8.0, holes=L[1:], c=1.0)
    brackets = M.merge(*(M.moved(M.moved(plate, R=E_TURN), (x, 0, 0)) for x in _mains()))
    return {"journal": shaft, "cast": brackets}


def engine_crank():
    """The whole crankshaft about its axis (along x), cylinder 1 at its top: six throws, three planes 120 degrees apart."""
    one = crank()
    webs, pins = [], []
    pin = M.moved(M.turned([(0, -21.0), (PIN_R, -21.0), (PIN_R, 21.0), (0, 21.0)], 40, axis="y"), (0, 0, W.CRANK_R))
    for c, late in zip(E_X, FIRE):
        R = E_TURN @ M.rot("y", -math.radians(late % 360.0))
        webs.append(M.moved(one["forged"], (c, 0, 0), R))
        pins.append(M.moved(pin, (c, 0, 0), R))
    cuts = [-E_HALF - 40.0] + [x for c in E_X for x in (c - 38.0, c + 38.0)] + [E_HALF + 40.0]
    mains = [M.turned([(0, a), (MAIN_R, a), (MAIN_R, b), (0, b)], 40, axis="x") for a, b in zip(cuts[::2], cuts[1::2])]
    return {"forged": M.merge(*webs), "journal": M.merge(*pins, *mains)}


FLY_R = 214.0


def flywheel():
    """At the engine's right end, about the crank's axis (x from the engine's middle)."""
    x = E_HALF + 40.0
    return {"machined": M.turned([(0, x + LIFT), (70, x + LIFT), (70, x + 14), (FLY_R - 6, x + 14), (FLY_R, x + 18), (FLY_R, x + 46), (FLY_R - 8, x + 52), (0, x + 52)], 90, axis="x"),
            "plated": M.moved(DG.circle(DG.hex_bolt(14.0, 0.0, flange=True, detail=0.4, axis="x"), 52.0, 8, axis="x"), (x + 52 + LIFT, 0, 0))}


def damper():
    x = -E_HALF - 40.0
    return {"forged": M.turned([(0, x - 44), (30, x - 44), (34, x - 40), (34, x - 30), (112, x - 30), (118, x - 26), (118, x - 4), (112, x - LIFT), (0, x - LIFT)], 72, axis="x")}


STACK = (E_HALF - 60.0, 218.0)  # where the pipe stands behind the engine (x, y); how high its mouth is
STACK_TOP = 430.0


def engine_manifold():
    """The log behind the head that gathers the six ports, and the pipe that leaves upward at its right end."""
    x, y = STACK
    log = M.tube([(-E_HALF + 70.0, y, PORT_Z), (x - 40, y, PORT_Z), (x - 12, y, PORT_Z + 12), (x, y, PORT_Z + 42), (x, y, STACK_TOP)], 27.0, 24)
    mouth = M.moved(M.turned([(21.0, STACK_TOP - 30), (30.0, STACK_TOP - 30), (30.0, STACK_TOP + 6), (21.0, STACK_TOP + 6)], 40, loop=True), (x, y, 0))
    legs = [M.tube([(c, E_DEPTH + 12 + LIFT, PORT_Z), (c, y - 10, PORT_Z)], 21.0, 20) for c in E_X]
    return {"hot iron": M.merge(log, mouth, *legs)}


def burst():
    """What leaves a valve at the top of the stroke, as a fan of arrows: from the origin (the valve's opening) up."""
    out = []
    for k, a in enumerate(np.radians([-58, -29, 0, 29, 58])):
        long = 46.0 - 7.0 * abs(k - 2)
        out.append(M.moved(M.arrow(long, r=0.23, stem=0.095, head=0.46, n=12), (math.sin(a) * (12 + long / 2), 0, math.cos(a) * (12 + long / 2)), M.rot("y", a)))
    return M.merge(*out)


def puff():
    """What comes out of a pipe's mouth: three arrows side by side, 10 high (a ring seen from the side was three bars)."""
    out = []
    for a, long in ((-0.30, 6.4), (0.0, 8.6), (0.30, 6.4)):
        out.append(M.moved(M.arrow(long, r=0.24, stem=0.10, head=0.46, n=12), (math.sin(a) * (4.4 + long / 2), 0, 1.2 + math.cos(a) * long / 2), M.rot("y", a)))
    return M.merge(*out)


def _trestle(x, low):
    """What carries one end of the block: under the crank room's back wall, clear of the throws."""
    return [M.box((x - 32, CASE_Y - 4, -566.0), (x + 32, CASE_Y + 22, -540.0 - 2 * LIFT), c=1.5), M.box((x - 14, CASE_Y - 2, low + 8), (x + 14, CASE_Y + 20, -565.0), c=1.5), M.box((x - 40, E_DEPTH - 150, low), (x + 40, E_DEPTH + 150, low + 9), c=1.5)]


def engine_stand():
    """Two trestles under the block's ends."""
    return {"frame": M.merge(*(b for x in (-E_HALF + 40, E_HALF - 40) for b in _trestle(x, E_STAND)))}


E_STAND = -900.0  # the floor under the engine's own origin (its crank stands at a man's waist)


# ---------------------------------------------------------------- the x-ray panel that carries the engine over the truck

PANEL = (E_HALF + 26.0, -330.0, 236.0)  # half its width, its lower and upper edge


def panel_board():
    w, z0, z1 = PANEL
    y = E_DEPTH + 84.0
    board = M.box((-w, y, z0), (w, y + 10, z1), c=2.0)
    rim = [M.box((-w, -66, z0 - 16), (w, y + 14, z0), c=3.0), M.box((-w - 12, -10, z0 - 16), (-w, y + 14, z1 + 12), c=3.0), M.box((w, -10, z0 - 16), (w + 12, y + 14, z1 + 12), c=3.0), M.box((-w, y - 20, z1), (w, y + 14, z1 + 12), c=3.0)]
    ties = [M.box((x - 10, E_DEPTH + 10 - LIFT, -200.0), (x + 10, y + LIFT, -160.0)) for x in (-300.0, 300.0)]
    return {"board": board, "frame": M.merge(*rim, *ties)}


# ---------------------------------------------------------------- a dial

DIAL_R = 100.0
SWEEP = 125.0  # degrees to each side of straight up: 0 .. 1 on its scale


def dial_angle(v):
    return math.radians(-SWEEP + 2 * SWEEP * max(-0.02, min(1.04, v)))


def _toward_lens(mesh):
    """A bolt's head built along +y, turned to rise toward the lens."""
    return M.moved(mesh, R=M.rot("z", math.pi))


def _dial_box(a, r0, r1, half, y0, y1):
    """A bar on the dial's face along the ray at angle a (0 up, + clockwise seen from the lens)."""
    return M.moved(M.box((-half, y0, r0), (half, y1, r1)), R=M.rot("y", a))


def dial(marks=10, mark=None):
    """A round dial facing -y, about its middle: case, face, ticks. mark: a tick of its own colour at this share of the scale."""
    case = M.turned([(0, 4.0), (DIAL_R - 3, 4.0), (DIAL_R - 3, -6.0), (DIAL_R, -10.0), (DIAL_R + 5, -10.0), (DIAL_R + 8, -6.0), (DIAL_R + 8, 16.0), (DIAL_R + 2, 22.0), (0, 22.0)], 96, axis="y")
    face = M.turned([(0, 1.4), (DIAL_R - 3.2, 1.4), (DIAL_R - 3.2, 4.0 - LIFT), (0, 4.0 - LIFT)], 96, axis="y")
    ticks = [_dial_box(dial_angle(k / marks), 66.0 if k % 5 else 58.0, 82.0, 1.7 if k % 5 else 3.0, 0.2, 1.4 - LIFT) for k in range(marks + 1) if mark is None or abs(k / marks - mark) > 1e-6]
    out = {"dial case": case, "dial face": face, "tick dark": M.merge(*ticks)}
    if mark is not None:
        out["tick mark"] = _dial_box(dial_angle(mark), 50.0, 84.0, 4.6, 0.0, 1.4 - LIFT)
    return out


def dial_band():
    """The arc outside the ticks that fills up to the needle (its material reads how far)."""
    a = np.linspace(dial_angle(0), dial_angle(1), 73)
    V, F = [], []
    for q in a:
        for r, y in ((84.5, 0.6), (95.0, 0.6), (95.0, 1.4 - LIFT), (84.5, 1.4 - LIFT)):
            V.append((r * math.sin(q), y, r * math.cos(q)))
    n = len(a)
    for i in range(n - 1):
        for k in range(4):
            j = (k + 1) % 4
            F.append((4 * i + k, 4 * i + j, 4 * (i + 1) + j, 4 * (i + 1) + k))
    F += [(0, 3, 2, 1), tuple(4 * (n - 1) + k for k in range(4))]
    V = np.array(V)
    return {"band": (V, [f[::-1] for f in F])}


def needle():
    """About the dial's middle, pointing up."""
    blade = M.prism([(-3.6, -20.0), (3.6, -20.0), (2.0, 70.0), (0.0, 80.0), (-2.0, 70.0)], -3.4, -1.6)
    cap = M.turned([(0, -6.5), (8.0, -6.5), (9.5, -5.0), (9.5, -0.6), (0, -0.6)], 40, axis="y")
    pin_ = M.turned([(0, -0.7), (3.0, -0.7), (3.0, 1.3), (0, 1.3)], 16, axis="y")
    return {"needle": blade, "dial case": M.merge(cap, pin_)}


# ---------------------------------------------------------------- the drum brake (its axis along y, open toward the lens)

DRUM_R, DRUM_OUT = 210.0, 229.0
DRUM_FRONT, DRUM_BACK = -84.0, 92.0
SHOE_GAP = 3.2  # how far a lining stands off the drum with the brake let go (drawn wider than it is)
ANCHOR = np.array([46.0, -152.0])  # a shoe's own pin (x, z), mirrored for the other
CAM_TOP = 148.0  # the S-cam's middle over the axle's
FOLLOW_R = 17.0


def drum():
    """The drum about its axle: friction ring with cooling ribs, web, bolted hub."""
    ribs = []
    for y in (-60.0, -36.0, -12.0, 12.0, 36.0):
        ribs += [(DRUM_OUT, y - 5), (DRUM_OUT + 7, y - 3.4), (DRUM_OUT + 7, y + 3.4), (DRUM_OUT, y + 5)]
    out = [(DRUM_R, DRUM_FRONT + 2.0), (DRUM_R + 2.0, DRUM_FRONT), (DRUM_OUT + 10, DRUM_FRONT), (DRUM_OUT + 12, DRUM_FRONT + 2), (DRUM_OUT + 12, DRUM_FRONT + 12), (DRUM_OUT, DRUM_FRONT + 16), *ribs, (DRUM_OUT, 70.0), (DRUM_OUT - 14, DRUM_BACK - 4), (DRUM_OUT - 24, DRUM_BACK),
           (142.0, DRUM_BACK), (142.0, DRUM_BACK - 15), (196.0, DRUM_BACK - 16), (206.0, DRUM_BACK - 22), (DRUM_R, DRUM_BACK - 34)]
    ring = M.turned(out, 144, axis="y", loop=True)
    hub = M.turned([(0, 34.0), (62.0, 34.0), (66.0, 38.0), (66.0, 60.0), (74.0, DRUM_BACK - 17), (168.0, DRUM_BACK - 17), (168.0, DRUM_BACK - 15 - LIFT), (142.0 - LIFT, DRUM_BACK - 15 - LIFT), (142.0 - LIFT, DRUM_BACK + 8), (0, DRUM_BACK + 8)], 96, axis="y")
    nuts = DG.circle(_toward_lens(DG.hex_bolt(18.0, 0.0, flange=True, detail=0.6, axis="y")), 118.0, 10, axis="y")
    nuts = M.moved(nuts, (0, DRUM_BACK - 17 - LIFT, 0))
    return {"drum": ring, "hub": hub, "plated": nuts}


def _arc_band(r0, r1, a0, a1, y0, y1, c=0.0, n=30):
    """A curved bar between two radii and two angles (degrees round from straight up, clockwise from the lens), y0 .. y1."""
    q = np.radians(np.linspace(a0, a1, n))
    P = [(r1 * math.sin(a), r1 * math.cos(a)) for a in q] + [(r0 * math.sin(a), r0 * math.cos(a)) for a in q[::-1]]
    return M.prism(P, y0, y1, c=c)


def shoe():
    """The right-hand shoe about its anchor pin, in the place it has when it just touches the drum: table, two webs, two lining blocks, its roller's fork."""
    at = lambda m: M.moved(m, (-ANCHOR[0], 0, -ANCHOR[1]))  # noqa: E731
    table = _arc_band(181.0, 186.0, 30.0, 151.0, -56.0, 54.0, c=0.8)
    webs = []
    top, low = SHOE_TOP, ANCHOR
    f = M.blend(10, M.disc(tuple(low), 21.0), M.disc(tuple(top), 11.5))
    sickle = lambda x, z: np.maximum.reduce([np.hypot(x, z) - 181.2, 146.0 - np.hypot(x, z), 27.0 - x, z - 156.0])  # noqa: E731  (under the table, from pin to roller)
    body = M.less(M.blend(12, f, sickle), M.disc(tuple(low), 13.0 + BORE), M.disc(tuple(top), 7.0 + BORE))
    L = M.contour(body, (0, -190), (200, 190), 2.5, 5.0)
    for y0, y1 in ((-26.0, -16.0), (16.0, 26.0)):
        webs.append(M.prism(L[0], y0, y1, holes=[h for h in L[1:]], c=0.9))
    blocks = [_arc_band(186.0 + LIFT, DRUM_R - 0.24, a, b, -74.0, 56.0, c=1.2) for a, b in ((33.0, 88.0), (92.0, 148.0))]
    rivets = []
    for a in (42.0, 56.0, 70.0, 82.0, 98.0, 112.0, 126.0, 140.0):
        for y in (-56.5,):
            q = math.radians(a)
            rivets.append(M.moved(M.turned([(0, -3.0), (4.5, -3.0), (4.5, 0.0), (0, 0.0)], 14, axis="y"), (178.0 * math.sin(q), y, 178.0 * math.cos(q))))
    roller_ = M.moved(M.turned([(0, -27.4), (6.2, -27.4), (7.0, -26.6), (7.0, -12.6), (FOLLOW_R - 1, -12.6), (FOLLOW_R, -11.6), (FOLLOW_R, 11.6), (FOLLOW_R - 1, 12.6), (7.0, 12.6), (7.0, 26.6), (6.2, 27.4), (0, 27.4)], 40, axis="y"), (top[0], 0, top[1]))
    return {"shoe": at(M.merge(table, *webs)), "lining": at(M.merge(*blocks)), "steel": at(M.merge(roller_))}


SHOE_TOP = np.array([FOLLOW_R + 17.0, CAM_TOP])  # the roller's middle: level with the cam's, so that both flanks press alike


def shoe_off(gap):
    """How far a shoe is turned about its pin (radians) when its lining stands `gap` off the drum at its middle."""
    return gap / 190.0


@functools.lru_cache(maxsize=None)
def s_cam_outline(n=120):
    """The S-cam's outline about its middle: two spiral flanks. Its radius toward a roller grows as it turns (jake_brake_sim.cam_for)."""
    base, grow = 10.2, 10.4
    out = []
    for i in range(n):
        a = TAU * i / n
        s = (a % math.pi) / math.pi  # (twice round: each half a spiral with a rounded step back)
        k = s if s < 0.86 else (1 - s) / 0.14 * 0.86
        out.append(((base + grow * k) * math.sin(a), (base + grow * k) * math.cos(a)))
    return out


def s_cam():
    """The S-cam on its shaft, about its own axis."""
    head_ = M.prism(s_cam_outline(), -13.0, 13.0, c=1.0)
    shaft = M.turned([(0, 13.0 - LIFT), (14.0, 13.0 - LIFT), (14.0, 46.0), (0, 46.0)], 32, axis="y")
    boss = M.turned([(0, -17.0), (9.0, -17.0), (10.0, -16.0), (10.0, -13.0 + LIFT), (0, -13.0 + LIFT)], 28, axis="y")
    return {"steel": M.merge(head_, shaft, boss)}


def spider():
    """The casting on the axle that carries the anchor pins and the cam's bush: it stands still behind the shoes."""
    y0, y1 = 28.0, 42.0
    f = M.blend(16, M.disc((0, 0), 60.0), M.disc((0, CAM_TOP), 25.0), M.bar((0, 0), 34.0, (0, CAM_TOP), 20.0), M.bar((0, 0), 34.0, tuple(ANCHOR), 24.0), M.bar((0, 0), 34.0, (-ANCHOR[0], ANCHOR[1]), 24.0))
    f = M.less(f, M.disc((0, CAM_TOP), 14.0 + BORE + 0.1))
    L = M.contour(f, (-100, -200), (100, 200), 3.0, 6.0)
    plate = M.prism(L[0], y0, y1 - 9, holes=L[1:], c=1.4)
    pins = [M.moved(M.turned([(0, -34.0), (11.5, -34.0), (13.0, -32.5), (13.0, 30.0), (0, 30.0)], 32, axis="y"), (s * ANCHOR[0], 0, ANCHOR[1])) for s in (-1, 1)]
    clips = [M.moved(DG.snap_ring(25.0, detail=0.5, axis="y"), (s * ANCHOR[0], -30.6, ANCHOR[1])) for s in (-1, 1)]
    axle = M.turned([(0, -70.0), (46.0, -70.0), (48.0, -68.0), (48.0, 33.9), (0, 33.9)], 72, axis="y")
    return {"cast": plate, "steel": M.merge(*pins), "axle": axle, "plated": M.merge(*clips)}


def shoe_spring():
    """The spring that pulls both shoes off the drum: along x between them, 1 long (scaled to the room it has)."""
    V, F = DG.coil_spring(3.6, 20.0, 9.0, 150.0, detail=0.5)
    return (np.asarray(V)[:, [2, 1, 0]] * (1, 1, -1) - (75.0, 0, 0)), F


DRUM_FLOOR = -520.0


def drum_stand():
    """What the axle stands on: a bracket behind the drum, down to the floor."""
    post_ = M.box((-34, DRUM_BACK + 30, DRUM_FLOOR + 10), (34, DRUM_BACK + 84, 40), c=2.0)
    arm = M.turned([(0, DRUM_BACK + 8 + LIFT), (52, DRUM_BACK + 8 + LIFT), (56, DRUM_BACK + 12), (56, DRUM_BACK + 31), (0, DRUM_BACK + 31)], 56, axis="y")
    foot = M.box((-170, DRUM_BACK - 60, DRUM_FLOOR), (170, DRUM_BACK + 200, DRUM_FLOOR + 11), c=2.0)
    return {"frame": M.merge(post_, arm, foot)}


# ---------------------------------------------------------------- the valve-lift chart

CHART = (250.0, 150.0)  # half its width; the lift axis' height
CHART_LOW = -70.0  # the board goes on below the axis for the small cylinders
CHART_FROM, CHART_TO = 330.0, 1110.0  # crank degrees at its two ends: intake, compression, TOP (720), power, exhaust


def chart_x(theta):
    return CHART[0] * 0.93 * (2 * (theta - CHART_FROM) / (CHART_TO - CHART_FROM) - 1)


TRACE_R = 3.0


def chart_z(lift):
    return 1.4 + TRACE_R + LIFT + 112.0 * np.asarray(lift, float) / W.NORMAL


TRACES = {"exhaust": (W.EXHAUST[0] + 720.0, W.EXHAUST[2] + 720.0), "intake": (W.INTAKE[0], W.INTAKE[2]), "pre-charge": (W.PRECHARGE[0], W.PRECHARGE[2]), "release": (W.RELEASE[0], W.RELEASE[2])}  # crank degrees


def chart_trace(name):
    """One opening of a valve as a line on the board, from the axis up and back to it."""
    a, b = TRACES[name]
    lift = {"exhaust": W.lift_exhaust, "intake": W.lift_intake, "pre-charge": W.lift_precharge, "release": W.lift_release}[name]
    q = np.linspace(a, b, 60)
    return {"trace": M.tube(np.stack([chart_x(q), np.full(len(q), -TRACE_R - LIFT), chart_z(lift(q))], 1), TRACE_R, 10)}


def chart_board():
    """The board, its axis with ticks, the line of the top of the compression stroke: no letters, no numbers."""
    w, h = CHART
    board = M.box((-w - 14, 0.0, CHART_LOW - 60), (w + 14, 12.0, h + 26), c=2.0)
    frame = [M.box((-w - 22, -6.0, CHART_LOW - 68), (-w - 14, 14.0, h + 34), c=1.5), M.box((w + 14, -6.0, CHART_LOW - 68), (w + 22, 14.0, h + 34), c=1.5), M.box((-w - 14, -6.0, h + 26), (w + 14, 14.0, h + 34), c=1.5), M.box((-w - 14, -6.0, CHART_LOW - 68), (w + 14, 14.0, CHART_LOW - 60), c=1.5)]
    axis = [M.box((chart_x(CHART_FROM), -6.0, -1.4), (chart_x(CHART_TO), -LIFT, 1.4))] + [M.box((chart_x(q) - 1.2, -2.0, -8.0 if q % 180 else -14.0), (chart_x(q) + 1.2, -LIFT, -1.4)) for q in np.arange(360, 1081, 60)]
    marker_ = []
    for z in np.arange(30.0, h + 14, 14.0):  # a dashed line at the top of compression
        marker_.append(M.box((chart_x(720.0) - 1.8, -2.2, z), (chart_x(720.0) + 1.8, -LIFT, z + 8.5)))
    flag = M.prism([(chart_x(720.0) - 9, h + 21), (chart_x(720.0) + 9, h + 21), (chart_x(720.0), h + 6)], -4.0, -LIFT)
    return {"board": board, "frame": M.merge(*frame), "tick": M.merge(*axis), "top mark": M.merge(*marker_, flag)}


def mini_cylinder():
    """A cylinder's outline, drawn small under the axis: two walls and a head, 30 wide (its piston and arrow are parts of their own)."""
    t = 2.2
    return {"tick": M.merge(M.box((-17, -4.0, -50), (-17 + t, -LIFT, 0)), M.box((17 - t, -4.0, -50), (17, -LIFT, 0)), M.box((-17, -4.0, -t), (17, -LIFT, 0)))}


def mini_piston():
    return {"mini": M.merge(M.box((-14.4, -4.0, -12.0), (14.4, -LIFT, 0.0)), M.box((-2.2, -3.6, -30.0), (2.2, -LIFT, -12.0)))}


def chart_cursor():
    """The bead that runs along a trace."""
    return {"bead": M.turned([(0, -7.0), (3.6, -6.0), (6.2, -3.4), (7.0, 0.0), (6.2, 3.4), (3.6, 6.0), (0, 7.0)], 28)}


CHART_FLOOR = -560.0


def chart_stand():
    legs = [M.box((s * 150 - 9, 14.0 + LIFT, CHART_FLOOR), (s * 150 + 9, 30.0, CHART[1] + 10), c=1.5) for s in (-1, 1)]
    pads = [M.box((s * 150 - 14, 12.0 + LIFT, z), (s * 150 + 14, 15.0, z + 28)) for s in (-1, 1) for z in (-90.0, 90.0)]
    feet = [M.box((s * 150 - 16, -70.0, CHART_FLOOR), (s * 150 + 16, 130.0, CHART_FLOOR + 9), c=1.5) for s in (-1, 1)]
    return {"frame": M.merge(*legs, *pads, *feet)}


# ---------------------------------------------------------------- the driveline behind the engine (the engine's own frame and millimetres)

GEARBOX = (611.0 + FIT, 1200.0)  # from the flywheel's face to its rear bearing (x)
AXLE_X = 1950.0
HUB_Y = 760.0  # the wheels' hub: the pair on the far side is shown whole, the near half of the axle is sawn off, so that nothing stands before the shaft
SAWN_ARM = -196.0


def gearbox():
    x0, x1 = GEARBOX
    z = W.CRANK_Z
    at = lambda m: M.moved(m, (0, 0, z))  # noqa: E731
    bell = M.turned([(0, x0 + 34), (84, x0 + 34), (84, x0), (FLY_R + 8, x0), (FLY_R + 14, x0 + 4), (FLY_R + 14, x0 + 20), (FLY_R + 4, x0 + 26), (168, x0 + 120), (150, x0 + 134), (0, x0 + 134)], 72, axis="x")
    case = M.moved(M.prism(M.rounded([(-128, -170), (128, -170), (140, -20), (118, 122), (-118, 122), (-140, -20)], 34, 6), x0 + 134 + LIFT, x1 - 70, c=5.0, axis="x"), (0, 0, 0))
    ribs = [M.prism(M.rounded([(-140, -180), (140, -180), (152, -20), (128, 132), (-128, 132), (-152, -20)], 34, 6), x, x + 11, c=2.5, axis="x") for x in np.linspace(x0 + 190, x1 - 130, 4)]
    tail = M.turned([(0, x1 - 70 + LIFT), (108, x1 - 70 + LIFT), (108, x1 - 54), (74, x1 - 14), (62, x1), (0, x1)], 56, axis="x")
    bolts = DG.circle(DG.hex_bolt(12.0, 0.0, flange=True, detail=0.4, axis="x"), FLY_R - 2, 14, axis="x")
    lid = DG.circle(DG.hex_bolt(10.0, 0.0, flange=True, detail=0.4, axis="x"), 92.0, 8, axis="x")
    return {"cast alloy": M.merge(at(bell), at(case), *(at(r) for r in ribs), at(tail)), "plated": M.merge(M.moved(bolts, (x0 + 26 + LIFT, 0, z)), M.moved(lid, (x1 - 54 + LIFT, 0, z)))}


def _yoke(x, way, r=50.0):
    """One half of a universal joint on a shaft's end at x, its two ears reaching out by `way`."""
    out = [M.turned(sorted([(0, x), (40, x), (46, x + 0.5 * way * 8), (46, x + way * 16), (0, x + way * 16)], key=lambda p: 0) if way > 0 else [(0, x - 16), (46, x - 16), (46, x - 4), (40, x), (0, x)], 40, axis="x")]
    for s in (-1, 1):
        a, b = sorted((x + way * 12, x + way * 58))
        out.append(M.box((a, s * 30 - 9, -20), (b, s * 30 + 9, 20), c=5.0))
    return out


def propshaft():
    """The tube with its two joints, about its own axis (along x)."""
    a, b = GEARBOX[1] + LIFT, AXLE_X - 268.0
    tube = M.turned([(0, a + 78), (38, a + 78), (46, a + 92), (52, a + 100), (52, b - 100), (46, b - 92), (38, b - 78), (0, b - 78)], 48, axis="x")
    weights = M.merge(*(M.box((x, -13, 51.0), (x + 34, 13, 56.0), c=1.0) for x in (a + 128, b - 170)))
    joints = []
    for x, way in ((a, 1), (b, -1)):
        joints += _yoke(x, way)
        joints += [M.moved(M.turned([(0, -46), (13, -46), (13, 46), (0, 46)], 20, axis=k), (x + way * 44, 0, 0)) for k in ("y", "z")]
        far = x + way * 78
        joints += [M.box((min(far - way * 48, far), -20, s * 30 - 9), (max(far - way * 48, far), 20, s * 30 + 9), c=5.0) for s in (-1, 1)]
        joints.append(M.turned([(0, min(far - way * 12, far + way * 4)), (45, min(far - way * 12, far + way * 4)), (45, max(far - way * 12, far + way * 4)), (0, max(far - way * 12, far + way * 4))], 40, axis="x"))
    return {"shaft steel": M.merge(tube, weights), "forged": M.merge(*joints)}


def drive_axle():
    """The axle's housing: the bowl round the crown wheel, its nose toward the gearbox, the arm to the far hub with its brake drum, the near arm sawn off."""
    x, z = AXLE_X, W.CRANK_Z
    bowl = M.moved(M.turned([(0, -150), (90, -148), (170, -110), (204, -50), (212, 0), (204, 50), (170, 110), (90, 148), (0, 150)], 72, axis="y"), (x, 0, z))
    nose = M.moved(M.turned([(0, -268 + LIFT), (58, -268 + LIFT), (64, -262), (78, -230), (120, -150), (140, -120), (0, -120)], 56, axis="x"), (x, 0, z))
    arms = M.moved(M.turned([(0, SAWN_ARM), (70, SAWN_ARM), (70, 140), (66, HUB_Y - 190), (62, HUB_Y - 178), (0, HUB_Y - 178)], 48, axis="y"), (x, 0, z))
    ring = M.moved(M.turned([(46, SAWN_ARM - 1.2), (69.4, SAWN_ARM - 1.2), (69.4, SAWN_ARM - LIFT), (46, SAWN_ARM - LIFT)], 48, axis="y", loop=True), (x, 0, z))
    half = M.moved(M.turned([(0, SAWN_ARM - 16.0), (25, SAWN_ARM - 16.0), (25, SAWN_ARM - LIFT), (0, SAWN_ARM - LIFT)], 40, axis="y"), (x, 0, z))
    drum_ = M.moved(M.turned([(0, HUB_Y - 176), (200, HUB_Y - 176), (215, HUB_Y - 168), (215, HUB_Y - 28), (208, HUB_Y - 20), (0, HUB_Y - 20)], 64, axis="y"), (x, 0, z))
    return {"cast": M.merge(bowl, nose, arms), "sawn": ring, "steel": half, "forged": drum_}


def line_stands():
    """Trestles under the engine's two ends, the gearbox and the axle."""
    low = LINE_FLOOR
    legs = []
    for x in (-E_HALF + 40, E_HALF - 40):
        legs += _trestle(x, low)
    for x, top, half in ((900.0, W.CRANK_Z - 180.0 - LIFT, 90.0), (AXLE_X, W.CRANK_Z - 212.0 - LIFT, 70.0)):
        legs += [M.box((x - 40, -half, top - 22), (x + 40, half, top), c=1.5), M.box((x - 16, -16, low + 8), (x + 16, 16, top - 21), c=1.5), M.box((x - 110, -110, low), (x + 110, 110, low + 9), c=1.5)]
    return {"frame": M.merge(*legs)}


LINE_FLOOR = W.CRANK_Z - 540.0  # (the wheels hang clear of the floor)


def chevron():
    """One arrow of the drive, 120 long, flat, pointing along -x (toward the engine), upright."""
    P = [(-60, 0), (-4, 44), (-4, 19), (60, 19), (60, -19), (-4, -19), (-4, -44)]
    return {"chevron": M.prism(P, -8.0, 8.0, c=1.6)}


# ---------------------------------------------------------------- the switch on the dashboard, the solenoid, the oil's way

DASH = (84.0, 62.0)  # half its width and height
SW_STEP = math.radians(17.0)  # one stage of the lever


def dash_panel():
    """A piece of dashboard: a moulded plate with the switch's housing let in, and three marks beside its slot (one stroke, two, three)."""
    w, h = DASH
    plate = M.prism(M.rounded([(-w, -h), (w, -h), (w, h), (-w, h)], 16, 8), 0.0, 22.0, c=3.0)
    bezel = M.prism(M.rounded([(-30, -50), (30, -50), (30, 50), (-30, 50)], 9, 6), -7.0, -LIFT, holes=[M.rounded([(-13, -36), (13, -36), (13, 36), (-13, 36)], 4)[::-1]], c=1.6)
    floor_ = M.box((-13 + LIFT, -1.2, -36 + LIFT), (13 - LIFT, -LIFT, 36 - LIFT))
    marks = []
    for k in range(3):
        z = (k - 1) * 27.0 + 6.0
        for j in range(k + 1):
            marks.append(M.box((40.0, -1.6, z + 5.4 * (j - k / 2) - 1.5), (62.0, -LIFT, z + 5.4 * (j - k / 2) + 1.5)))
    ears = [M.moved(_toward_lens(DG.socket_cap_screw(6.0, 0.0, detail=0.6, axis="y")), (x, -LIFT, z)) for x in (-w + 14, w - 14) for z in (-h + 14, h - 14)]
    return {"dash": plate, "bezel": M.merge(bezel, floor_), "tick": M.merge(*marks), "plated": M.merge(*ears)}


def lever():
    """The switch's lever about its pivot, pointing at the lens: tilted up or down by the stage it stands on."""
    body = M.prism(M.rounded([(-9.5, -7.0), (9.5, -7.0), (8.4, 7.0), (-8.4, 7.0)], 3, 4), -58.0, -14.0, c=2.4)
    neck = M.turned([(0, -15.0), (5.0, -15.0), (5.0, 0.0), (0, 0.0)], 24, axis="y")
    pivot = M.turned([(0, -12.9), (2.4, -12.9), (2.4, 12.9), (0, 12.9)], 20, axis="x")
    return {"lever": body, "steel": M.merge(neck, pivot)}


OIL_BLOCK = ((74.0, -92.0, 184.0), (114.0, -62.5, 224.0))  # the block on the rocker shaft's front end that the solenoid stands on (the cylinder's own frame)
SOL = np.array([94.0, -78.0, 224.0 + LIFT])  # the solenoid's foot


def oil_block():
    return {"machined": M.box(*OIL_BLOCK, c=1.8), "plated": M.merge(*(M.moved(_toward_lens(DG.socket_cap_screw(6.0, 0.0, detail=0.6, axis="y")), (x, OIL_BLOCK[0][1] - LIFT, z)) for x, z in ((80.5, 190.5), (107.5, 190.5), (80.5, 217.5), (107.5, 217.5))))}


OIL_Y = LANE["brake"] - BODY["brake"]


def oil_feed():
    """The oil's way drawn on the block's face: down from the solenoid's foot to the rocker shaft's middle."""
    y = OIL_BLOCK[0][1] - LIFT
    return {"oil": M.merge(M.box((91.0, y - 2.2, 204.0), (97.0, y, 223.0), c=0.6), M.moved(M.turned([(0, y - 2.6), (7.5, y - 2.6), (7.5, y), (0, y)], 28, axis="y"), (94.0, 0, 204.0)))}


def oil_way():
    """And on the brake rocker's side, about the rocker shaft's middle: from the shaft to the small piston in its nose."""
    nose = W.NOSE["brake"] - W.SHAFT
    y = OIL_Y - LIFT
    a, b = np.array([-SHAFT_R - 2.0, 5.0]), nose + (6.0, 13.0)
    d = (b - a) / np.linalg.norm(b - a)
    n = np.array([-d[1], d[0]]) * 2.6
    q = np.linspace(math.radians(100), math.radians(260), 16)
    collar = [((SHAFT_R + 1.2) * math.cos(t), (SHAFT_R + 1.2) * math.sin(t)) for t in q] + [((SHAFT_R + 5.6) * math.cos(t), (SHAFT_R + 5.6) * math.sin(t)) for t in q[::-1]]
    return {"oil": M.merge(M.prism([tuple(a - n), tuple(b - n), tuple(b + n), tuple(a + n)], y - 1.8, y), M.prism(collar, y - 1.8, y), M.prism(M.circle(tuple(nose + (0, 13.0)), 6.2, 28), y - 1.8, y))}


def solenoid():
    """The oil valve, about its foot: steel body, coil in its brass can, its plug; upright."""
    body = M.turned([(0, 0), (17.0, 0), (17.0, 13.0), (15.0, 15.0), (0, 15.0)], 6, turn=0.3)
    coil = M.turned([(0, 15.0 + LIFT), (19.0, 15.0 + LIFT), (20.5, 16.6), (20.5, 50.0), (19.0, 51.6), (0, 51.6)], 56)
    band = M.turned([(20.5 + LIFT, 24.0), (21.8, 24.0), (21.8, 42.0), (20.5 + LIFT, 42.0)], 56, loop=True)
    cap = M.turned([(0, 51.6 + LIFT), (8.0, 51.6 + LIFT), (8.0, 57.0), (6.6, 58.6), (0, 58.6)], 32)
    plug = M.box((-46.0, -9.0, 27.0), (-20.8, 9.0, 41.0), c=1.6)
    return {"steel": M.merge(body, cap), "brass": coil, "bezel": M.merge(band, plug)}
