"""EP.80. The sawn-open flasher module, its two 21-watt bulbs, the dash arrow and the instruments as plain numpy meshes (no Blender).

Written in a relay's own millimetres and built SCALE times as large (EP.76's convention), so that the lens keeps a whole part in focus.
x runs to the right, y away from the lens, z up; the bench's top is z = 0. The module is cut through its middle, y = 0: its can is open toward
the lens and everything on the board stands behind the cut. Nothing in this film turns through a cut, so every cut is in the mesh itself.

The board carries the datasheet's application circuit as a diagram one can film (examples/episodes/ep80-facts): the current's way in, the
30-milliohm shunt with its two sense leads, a voltage bar over it, the comparator, the oscillator, the relay that switches the lamps. The
comparator and the oscillator are really inside the eight-legged chip; here they stand beside it, enlarged. No part carries a letter or a digit."""

from __future__ import annotations

import functools
import math

import numpy as np

from benchmarks.muffler_drain.muffler_geom import box, grid, join, lathe, moved, prism, ring, rot, sweep
from benchmarks.synchronizer.sync_geom import DIAL_R, dial_angle, dial_case, dial_foot, dial_post, needle
from benchmarks.turbocharger.turbo_geom import LIFT, curve, hexagon, merge, plain, shift, xprism

SCALE = 2.5
MM = 0.001
K = MM * SCALE  # metres a drawn unit
STATIONS = {"unit": (0.0, 0.0, 0.0), "car": (16000.0, 0.0, 0.0)}  # (the car stands outside, 40 m along; the lens never sees both)

# ---------------------------------------------------------------- the module's can and its board

CAN = dict(x0=-66.0, x1=12.0, z0=12.0, z1=100.0, back=36.0, wall=2.6, round=5.0)
BOARD = dict(x0=-62.6, z0=15.4, x1=8.6, z1=96.6, face=12.0, thick=1.8)
WIDE, TALL = BOARD["x1"] - BOARD["x0"], BOARD["z1"] - BOARD["z0"]  # 71.2 x 81.2


def on_board(u, w, d=0.0):
    """A point of the board: u from its left edge, w up from its foot, d off its face toward the lens."""
    return np.array([BOARD["x0"] + u, BOARD["face"] - d, BOARD["z0"] + w], float)


def rrect(x0, z0, x1, z1, r, n=6):
    """A rectangle with round corners, counter-clockwise."""
    r = min(r, 0.49 * min(x1 - x0, z1 - z0))
    out = []
    for cx, cz, a0 in ((x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + r, 180), (x1 - r, z0 + r, 270)):
        out += [(cx + r * math.cos(math.radians(a0 + 90 * k / (n - 1))), cz + r * math.sin(math.radians(a0 + 90 * k / (n - 1)))) for k in range(n)]
    return out


def slab(u0, w0, u1, w1, d0, d1, r=0.0):
    """A plate lying on the board, from d0 to d1 off its face."""
    (x0, y0, z0), (x1, y1, z1) = on_board(u0, w0, d0), on_board(u1, w1, d1)
    return xprism(rrect(x0, z0, x1, z1, r) if r else [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], y1, y0)


def rod(u, w, d0, d1, r, n=28):
    """A round post standing on the board."""
    return shift(lathe([(0.0, -d1), (r, -d1), (r, -d0), (0.0, -d0)], n, "y"), on_board(u, w))


def shell(outer, inner, y0, y1):
    """A wall between two outlines (x, z) of as many points, from y0 back to y1: faces 0 skin, 1 the sawn edge at y0, 2 the inside."""
    a, b = np.asarray(outer, float), np.asarray(inner, float)
    P = np.stack([np.stack([p[:, 0], np.full(len(p), y), p[:, 1]], 1) for p, y in ((a, y0), (a, y1), (b, y1), (b, y0))], 1)
    V, F = grid(P, close_u=True, close_v=True)
    return V, F, [(0, 0, 2, 1)[i % 4] for i in range(len(F))]


def _outlines():
    c, t = CAN, CAN["wall"]
    return rrect(c["x0"], c["z0"], c["x1"], c["z1"], c["round"], 8), rrect(c["x0"] + t, c["z0"] + t, c["x1"] - t, c["z1"] - t, c["round"] - 1.6, 8)


BOSS = {"a": (7.0, 40.0), "b": (4.6, 24.0), "arrow": (30.4, 78.0)}  # (y, z) where the lamps' two wires and the arrow's leave the can's right side (the arrow's behind the cluster's back)
BOSS_OUT = 2.0


def can():
    """The back half of the module's can, sawn through its middle: walls, floor, the plate behind."""
    outer, inner = _outlines()
    V, F, fm = shell(outer, inner, 0.0, CAN["back"] - CAN["wall"])
    back = plain(xprism(outer, CAN["back"] - CAN["wall"] + LIFT, CAN["back"]), 0)
    return merge((V, F, fm), back)


def can_bosses():
    """The three bosses on the can's right side that its wires leave by (an object of their own: the can is judged in view without them)."""
    return join(*[shift(lathe([(0.0, LIFT), (2.9, LIFT), (2.9, BOSS_OUT - 0.5), (2.4, BOSS_OUT), (0.0, BOSS_OUT)], 28, "x"), (CAN["x1"], y, z)) for y, z in BOSS.values()])


def can_front():
    """The half the saw took off: put back on where the module is still shut. A pressed panel, a lip round the joint."""
    outer, inner = _outlines()
    V, F, _ = shell(outer, inner, -26.0, -LIFT)
    c = CAN
    lid = xprism(outer, -28.6, -26.0 - LIFT)
    panel = xprism(rrect(c["x0"] + 9, c["z0"] + 9, c["x1"] - 9, c["z1"] - 9, 6.0, 8), -29.8, -28.6 - LIFT)
    lip = shell(rrect(c["x0"] - 1.1, c["z0"] - 0.0, c["x1"] + 1.1, c["z1"] + 1.1, 5.6, 8), outer, -3.2, -LIFT)
    return merge((V, F, [0] * len(F)), plain(lid), plain(panel), (lip[0], lip[1], [0] * len(lip[1])))


def standoffs():
    y0, y1 = BOARD["face"] + BOARD["thick"], CAN["back"] - CAN["wall"]
    return join(*[shift(lathe([(0.0, y0 + LIFT), (1.8, y0 + LIFT), (1.8, y1 - LIFT), (0.0, y1 - LIFT)], 20, "y"), (on_board(u, w) * (1, 0, 1))) for u in (4.0, WIDE - 4.0) for w in (5.0, TALL - 4.0)])


def board():
    V, F = xprism(rrect(BOARD["x0"], BOARD["z0"], BOARD["x1"], BOARD["z1"], 2.0), BOARD["face"], BOARD["face"] + BOARD["thick"])
    return V, F


# where things stand on the board: (u, w)
SHUNT = dict(u0=6.0, u1=48.0, w=14.0, block=9.5, high=15.0, deep=6.4, strip_w=8.4, strip_d=(2.0, 4.6))
BAR = dict(u=14.0, w0=29.5, high=30.0, wide=14.0, top_mv=125.0)  # the voltage bar's own well: its foot, its height for top_mv millivolts
COMP = dict(u0=29.5, u1=52.0, w=43.0, half=13.5, deep=5.0)  # (eight units under the oscillator: a card between the two lies on neither)
LAMP = dict(u=55.2, w=43.0, r=3.3)  # (clear of the armature's tip when it stands open)
OSC = dict(u0=27.0, u1=69.0, w0=64.5, w1=79.0)
CHIP = dict(u=13.5, w=72.6, long=18.0, high=9.0, deep=5.2)
CAPACITOR = dict(u=25.2, w=60.2, r=3.3, high=10.2)
RELAY = dict(u=62.0, d=5.8, w0=12.6, w1=32.4, r=5.0, hinge=70.6, arm=18.8, post=54.4)
SCALE_MV = BAR["high"] / BAR["top_mv"]
REF_MV, TWO_MV, ONE_MV = 81.0, 105.0, 52.5  # the comparator's trip point; V = I x R over 30 milliohms for 3.5 A and for 1.75 A


def bar_w(mv):
    """How high up the board a voltage stands on the bar."""
    return BAR["w0"] + mv * SCALE_MV


ON_PRINT = 0.10 + LIFT  # what has no copper under it lies on the board's white print
PADS = [(1.4, 1.2, 7.6, 7.6), (SHUNT["u0"] - 0.6, SHUNT["w"] - 8.2, SHUNT["u0"] + 10.1, SHUNT["w"] + 8.2), (SHUNT["u1"] - 10.1, SHUNT["w"] - 8.2, SHUNT["u1"] + 0.6, SHUNT["w"] + 8.2), (51.8, 18.4, 57.0, 24.2), (64.8, 8.6, 70.4, 12.6)]


def copper():
    """The board's bare metal: pads, and the wide tracks that carry the lamps' current (the light runs along them)."""
    t = (LIFT, 0.20)
    s = SHUNT
    out = [slab(*p, *t, 0.8) for p in PADS]
    out += [slab(2.6, 6.0, 6.4, s["w"] + 1.9, *t, 0.6), slab(2.6, s["w"] - 1.9, 6.0, s["w"] + 1.9, *t, 0.6), slab(s["u1"], s["w"] - 1.9, 56.3, s["w"] + 1.9, *t, 0.6), slab(52.5, s["w"] - 1.9, 56.3, 21.0, *t, 0.6),
            slab(65.7, 3.0, 69.5, 10.0, *t, 0.6), slab(65.7, 2.0, WIDE - 0.6, 5.8, *t, 0.6)]
    for k in range(4):  # the chip's own pads
        u = CHIP["u"] + (k - 1.5) * 4.4
        out += [slab(u - 1.0, CHIP["w"] + s_ * 7.0 - 1.3, u + 1.0, CHIP["w"] + s_ * 7.0 + 1.3, *t) for s_ in (-1, 1)]
    out += [slab(u - 0.35, 60.0 + 0.9 * i, 27.0 + 6 * i, 60.6 + 0.9 * i, *t) for i, u in enumerate((9.0, 14.0))]  # two fine tracks
    out += [slab(8.7, 57.0, 9.3, 64.0, *t), slab(50.5, 62.0, 51.1, 64.0, *t), slab(60.0, 56.0, 60.6, 64.0, *t)]
    return join(*out)


def silk():
    """White print: a tick of a box round each block's place, never a letter."""
    out, t, h = [], 0.34, (LIFT, 0.10)

    def corners(u0, w0, u1, w1, a=2.6):
        for u, su in ((u0, 1), (u1, -1)):
            for w, sw in ((w0, 1), (w1, -1)):
                out.append(slab(min(u, u + su * a), min(w, w + sw * t), max(u, u + su * a), max(w, w + sw * t), *h))
                out.append(slab(min(u, u + su * t), min(w, w + sw * a), max(u, u + su * t), max(w, w + sw * a), *h))

    corners(CHIP["u"] - 11.2, CHIP["w"] - 10.0, CHIP["u"] + 11.2, CHIP["w"] + 7.8 + 1.2)
    corners(2.2, SHUNT["w"] - 10.4, 51.6, SHUNT["w"] + 10.2)
    corners(26.6, COMP["w"] - 16.2, 60.2, COMP["w"] + 15.6)
    return join(*out)


# ---------------------------------------------------------------- the shunt


def shunt_strip():
    """The 30-milliohm strip: a short thick bar of resistance metal, its ends chamfered, let into the two blocks. Faces: 0 rolled, 1 sawn edge."""
    s = SHUNT
    u0, u1, h = s["u0"] + 5.0, s["u1"] - 5.0, s["strip_w"] / 2
    d0, d1 = s["strip_d"]
    c = 0.7
    out = [(-h, d0), (h, d0), (h, d1 - c), (h - c, d1), (-h + c, d1), (-h, d1 - c)]
    P = np.array([[on_board(u, s["w"] + w, d) for w, d in out] for u in (u0, u1)])
    V, F = grid(P, close_v=True)
    F += [tuple(range(6))[::-1], tuple(6 + i for i in range(6))]
    return V, F, [0, 1, 1, 0, 1, 1, 0, 0]


def shunt_blocks():
    """Two bronze blocks with a slot the strip sits in: each a pair of jaws, before and behind the strip."""
    s, out = SHUNT, []
    d0, d1 = s["strip_d"]
    h = s["high"] / 2
    for u0, inner in ((s["u0"], 1), (s["u1"] - s["block"], -1)):
        u1 = u0 + s["block"]
        out += [slab(u0, s["w"] - h, u1, s["w"] + h, 0.20 + LIFT, d0 - LIFT, 1.2), slab(u0, s["w"] - h, u1, s["w"] + h, d1 + LIFT, s["deep"], 1.2)]
        q = s["strip_w"] / 2 + LIFT
        out += [slab(u0, s["w"] + q, u1, s["w"] + h, d0 - LIFT, d1 + LIFT, 0.4), slab(u0, s["w"] - h, u1, s["w"] - q, d0 - LIFT, d1 + LIFT, 0.4)]
        a, b = (u0, u0 + 5.0 - LIFT) if inner > 0 else (u1 - 5.0 + LIFT, u1)
        out.append(slab(a, s["w"] - q, b, s["w"] + q, d0 - LIFT, d1 + LIFT, 0.0))
    return join(*out)


def _hexhead(u, w, d, r, h):
    V, F = hexagon(r, h, "z")
    cap = prism([(0.62 * r * math.cos(a), 0.62 * r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 20, endpoint=False)], h, h + 0.18)
    m = join((V, F), cap, prism([(1.18 * r * math.cos(a), 1.18 * r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)], 0.0, 0.42))
    return shift(moved(m, R=rot("x", math.pi / 2)), on_board(u, w, d + LIFT))


BIG = [(SHUNT["u0"] + 4.75, SHUNT["w"] - 3.0), (SHUNT["u1"] - 4.75, SHUNT["w"] - 3.0)]
SMALL = [(SHUNT["u0"] + 4.75, SHUNT["w"] + 4.9), (SHUNT["u1"] - 4.75, SHUNT["w"] + 4.9)]  # the sense leads' screws


def shunt_bolts():
    d = SHUNT["deep"]
    return join(*[_hexhead(u, w, d, 2.5, 1.9) for u, w in BIG], *[_hexhead(u, w, d + 0.52, 1.35, 1.1) for u, w in SMALL])


# ---------------------------------------------------------------- the sense leads, the voltage bar


SENSE_R = 0.85


def _wire(points, r, n=14, fine=10):
    return sweep(curve(points, fine), r, n)


def sense_paths():
    """The two thin leads, from the screws on the shunt's blocks up to the foot of the voltage bar (their middle lines)."""
    d = SHUNT["deep"] + 0.32
    (ua, wa), (ub, wb) = SMALL
    foot = BAR["w0"] - 3.1
    left = [on_board(ua, wa + 2.8, d), on_board(ua, wa + 3.6, d), on_board(ua, wa + 4.4, d), on_board(ua + 0.2, wa + 6.6, 4.2), on_board(BAR["u"] - 3.2, foot - 1.8, 2.4), on_board(BAR["u"] - 3.2, foot - 0.9, 2.4), on_board(BAR["u"] - 3.2, foot, 2.4)]
    right = [on_board(ub, wb + 2.8, d), on_board(ub, wb + 3.4, d), on_board(ub, wb + 4.0, d), on_board(ub - 1.8, wb + 5.8, 5.2), on_board(ub - 7.0, wb + 6.3, 3.2), on_board(BAR["u"] + 9.0, wb + 5.2, 2.6), on_board(BAR["u"] + 4.4, foot - 2.6, 2.4), on_board(BAR["u"] + 3.2, foot - 1.4, 2.4), on_board(BAR["u"] + 3.2, foot - 0.7, 2.4), on_board(BAR["u"] + 3.2, foot, 2.4)]
    return left, right


def sense_leads():
    """Thin insulated leads with a ring lug under each small screw. Faces: 0 insulation, 1 lug."""
    out = []
    for (u, w), path in zip(SMALL, sense_paths()):
        lug = shift(lathe([(0.62, -0.50), (1.9, -0.50), (1.9, -LIFT), (0.62, -LIFT)], 28, "y"), on_board(u, w, SHUNT["deep"]))
        tongue = slab(u - 0.7, w + 1.5, u + 0.7, w + 3.4, SHUNT["deep"] + LIFT, SHUNT["deep"] + 0.50)
        out += [plain(lug, 1), plain(tongue, 1), plain(_wire(path, SENSE_R), 0)]
    return merge(*out)


def volt_bar():
    """The bar's well: a dark plate, a raised frame round it, two sockets for the leads at its foot. Faces: 0 plate, 1 frame."""
    b, w0, w1 = BAR, BAR["w0"] - 2.4, BAR["w0"] + BAR["high"] + 2.0
    u0, u1 = b["u"] - b["wide"] / 2, b["u"] + b["wide"] / 2
    plate = slab(u0, w0, u1, w1, 0.20 + LIFT, 1.2, 1.2)
    frame = [slab(u0, w0, u0 + 1.1, w1, 1.2, 3.2), slab(u1 - 1.1, w0, u1, w1, 1.2, 3.2), slab(u0 + 1.1, w0, u1 - 1.1, w0 + 1.2, 1.2, 3.2), slab(u0 + 1.1, w1 - 1.2, u1 - 1.1, w1, 1.2, 3.2)]
    feet = [slab(b["u"] + s * 3.2 - 1.5, w0 - 0.68, b["u"] + s * 3.2 + 1.5, w0, 0.20 + LIFT, 3.6) for s in (-1, 1)]
    return merge(plain(plate, 0), *[plain(m, 1) for m in (*frame, *feet)])


def volt_ticks():
    b = BAR
    out = []
    for i in range(6):  # every 25 millivolts, the ends long
        w = bar_w(25.0 * i)
        out.append(slab(b["u"] - b["wide"] / 2 + 1.5, w - 0.22, b["u"] - b["wide"] / 2 + (3.9 if i in (0, 5) else 3.1), w + 0.22, 1.2 + LIFT, 1.42))
    return join(*out)


FILL = (-2.6, 5.2)  # the bar's own column, left and right of the bar's middle


def volt_fill():
    """The column, one unit high at its foot: the picture stretches it to the voltage."""
    b = BAR
    x0, x1 = (on_board(b["u"] + u, 0)[0] - on_board(b["u"], 0)[0] for u in FILL)
    return box((x0, -2.6, 0.0), (x1, -1.2 - LIFT, 1.0))


def line(u0, w0, u1, w1, d, half):
    """A straight bar of light (reference, threshold): a flat strip of its own thickness."""
    return slab(min(u0, u1) - (half if u0 == u1 else 0), min(w0, w1) - (half if w0 == w1 else 0), max(u0, u1) + (half if u0 == u1 else 0), max(w0, w1) + (half if w0 == w1 else 0), d, d + 0.5)


def reference_line():
    """81 millivolts, drawn at its own height on the bar and on to the comparator's second input."""
    w = bar_w(REF_MV)
    return line(BAR["u"] - BAR["wide"] / 2 - 1.2, w, COMP["u0"] - 1.4, w, 3.5, 0.42)


# ---------------------------------------------------------------- comparator, oscillator, chip, capacitor


def comparator():
    """A broad triangle on its own base plate: two inputs on the flat side, one output on the point. Faces: 0 body, 1 its bright bevel, 2 leads, 3 bezel."""
    c = COMP
    a, b = on_board(c["u0"], c["w"] - c["half"]), on_board(c["u1"], c["w"] + c["half"])
    tri = lambda m: [(a[0] + m, a[2] + 1.72 * m), (b[0] - 1.9 * m, (a[2] + b[2]) / 2), (a[0] + m, b[2] - 1.72 * m)]  # noqa: E731
    y0, y1, y2 = BOARD["face"] - ON_PRINT, BOARD["face"] - c["deep"] + 0.8, BOARD["face"] - c["deep"]
    P = np.array([[(x, y, z) for x, z in tri(m)] for m, y in ((0.0, y0), (0.0, y1), (0.8, y2))])
    V, F = grid(P, close_v=True)
    fm = [0, 0, 0, 1, 1, 1]
    V, F, fm = V, F + [(0, 1, 2), (8, 7, 6)], fm + [0, 0]
    ref, sense = bar_w(REF_MV), c["w"] - 6.0
    leads = [slab(BAR["u"] + BAR["wide"] / 2 + LIFT, sense - 0.7, c["u0"] - LIFT, sense + 0.7, 1.6, 2.6), slab(c["u0"] - 1.9, ref - 1.3, c["u0"] - LIFT, ref + 1.3, ON_PRINT, 3.4), slab(c["u0"] - 1.9, sense - 1.3, c["u0"] - LIFT, sense + 1.3, ON_PRINT, 3.4)]
    bezel = shift(ring([(LAMP["r"] + 0.05, -2.3), (LAMP["r"] + 1.0, -1.9), (LAMP["r"] + 1.0, -ON_PRINT), (LAMP["r"] + 0.05, -ON_PRINT)], 40, "y"), on_board(LAMP["u"], LAMP["w"]))  # (low: the open armature's tip passes before it)
    return merge((V, F, fm), *[plain(m, 2) for m in leads], plain(bezel, 3))


def comparator_lamp():
    r = LAMP["r"]
    dome = [(0.0, -ON_PRINT), (r, -ON_PRINT), (r, -2.8)] + [(r * math.cos(a), -2.8 - 2.6 * math.sin(a)) for a in np.linspace(0.12, math.pi / 2, 10)]
    dome[-1] = (0.0, dome[-1][1])
    return shift(lathe(dome, 36, "y"), on_board(LAMP["u"], LAMP["w"]))


PULSE = dict(u0=OSC["u0"] + 13.6, u1=OSC["u1"] - 1.6, w0=OSC["w0"] + 1.6, w1=OSC["w1"] - 1.6)
RATE = dict(u=OSC["u0"] + 7.0, w=(OSC["w0"] + OSC["w1"]) / 2, r=5.6)


def oscillator():
    """A small instrument's face: a dark window its pulses run through, a round scale of ticks beside it. Faces: 0 case, 1 window's floor."""
    o, p = OSC, PULSE
    base = slab(o["u0"], o["w0"], o["u1"], o["w1"], ON_PRINT, 2.0, 1.4)
    wall = [slab(o["u0"], o["w0"], p["u0"], o["w1"], 2.0, 3.8, 1.4), slab(p["u1"], o["w0"], o["u1"], o["w1"], 2.0, 3.8, 0.7), slab(p["u0"] - 0.8, o["w0"], p["u1"] + 0.8, p["w0"], 2.0, 3.8), slab(p["u0"] - 0.8, p["w1"], p["u1"] + 0.8, o["w1"], 2.0, 3.8)]
    floor = slab(p["u0"], p["w0"], p["u1"], p["w1"], 2.0 + LIFT, 2.2)
    return merge(plain(base, 0), *[plain(m, 0) for m in wall], plain(floor, 1))


def pulse_face():
    """The window's picture: one flat pane; its two mesh attributes say where a point stands along the pulses and across them."""
    p = PULSE
    q = [on_board(u, w, 2.34) for u, w in ((p["u0"], p["w0"]), (p["u1"], p["w0"]), (p["u1"], p["w1"]), (p["u0"], p["w1"]))]
    return np.array(q), [(0, 1, 2, 3)]


def rate_dial():
    """Ticks only, from slow (lower left) to 2.2 times as fast (lower right). Faces: 0 pale, 1 ticks."""
    r = RATE["r"]
    out = [plain(lathe([(0.0, -4.0), (r, -4.0), (r, -3.8 - LIFT), (0.0, -3.8 - LIFT)], 44, "y"), 0)]
    for i in range(9):
        a = dial_angle(i / 8)
        out.append(plain(moved(box((-0.26, -4.16, r - (1.9 if i % 4 else 2.6)), (0.26, -4.0 - LIFT / 2, r - 0.5)), R=rot("y", a)), 1))
    V, F, fm = merge(*out)
    return V + on_board(RATE["u"], RATE["w"]) * (1, 1, 1), F, fm


def rate_needle():
    """In its own frame: its pin at the origin, its hand straight up."""
    hand = xprism([(-0.55, -1.4), (0.55, -1.4), (0.16, RATE["r"] - 1.0), (-0.16, RATE["r"] - 1.0)], -4.75, -4.35)
    return join(hand, lathe([(0.0, -4.95), (0.95, -4.95), (0.95, -4.0 - LIFT), (0.0, -4.0 - LIFT)], 24, "y"))


def chip():
    """A plain eight-legged black package with its notch; nothing printed on it. Faces: 0 epoxy, 1 legs."""
    c = CHIP
    h, l, d0, d1 = c["high"] / 2, c["long"] / 2, 1.1, c["deep"]
    out = [plain(m, 0) for m in (slab(c["u"] - l, c["w"] - h, c["u"] + l, c["w"] + h, d0, (d0 + d1) / 2, 0.3), slab(c["u"] - l + 0.25, c["w"] - h + 0.25, c["u"] + l - 0.25, c["w"] + h - 0.25, (d0 + d1) / 2, d1, 0.3))]
    out.append(plain(shift(lathe([(0.0, -0.10), (1.25, -0.10), (1.05, -LIFT), (0.0, -LIFT)], 24, "y"), on_board(c["u"] - l + 1.9, c["w"], d1)), 1))  # the dimple that marks leg one
    for k in range(4):
        u = c["u"] + (k - 1.5) * 4.4
        for s in (-1, 1):
            w = lambda v: c["w"] + s * v  # noqa: E731
            leg = [(h - 0.2, 3.3), (h + 1.5, 3.3), (h + 2.0, 2.8), (h + 2.0, 0.75), (h + 2.7, 0.55), (h + 3.5, 0.55), (h + 3.5, 0.20 + LIFT), (h + 2.2, 0.20 + LIFT), (h + 1.45, 0.75), (h + 1.45, 2.75), (h - 0.2, 2.75)]
            P = np.array([[on_board(u + e, w(v), d) for v, d in leg] for e in (-0.62, 0.62)])
            V, F = grid(P, close_v=True)
            n = len(leg)
            out.append(plain((V, F + [tuple(range(n))[::-1], tuple(n + i for i in range(n))]), 1))
    return merge(*out)


def capacitor():
    """An aluminium can in its sleeve, a pressed cross in its top. Faces: 0 sleeve, 1 bare top."""
    c = CAPACITOR
    r, h = c["r"], c["high"]
    body = lathe([(0.0, -0.20 - LIFT), (r, -0.20 - LIFT), (r, -1.6), (r - 0.35, -2.0), (r - 0.35, -2.4), (r, -2.8), (r, -h + 0.5), (r - 0.5, -h), (r - 0.9, -h)] + [(r - 0.9, -h + 0.2), (0.0, -h + 0.2)], 40, "y")
    top = lathe([(0.0, -h + 0.08), (r - 1.0, -h + 0.08), (r - 1.0, -h + 0.18), (0.0, -h + 0.18)], 40, "y")
    cross = [box((-r + 1.6, -h - 0.02, -0.18), (r - 1.6, -h + 0.07, 0.18)), box((-0.18, -h - 0.02, -r + 1.6), (0.18, -h + 0.07, r - 1.6))]
    return tuple(shift(merge(plain(body, 0), plain(top, 1), *[plain(m, 0) for m in cross]), on_board(c["u"], c["w"])))


# ---------------------------------------------------------------- the relay


def _upright(profile, u, d, n=40):
    """A body of revolution about an axis that runs up the board: profile (radius, w)."""
    V, F = lathe(profile, n)
    return V + (on_board(u, 0, d) * (1, 1, 0)) + (0, 0, BOARD["z0"]), F


def relay_iron():
    """The yoke: a foot on the board's edge side, a back up to the armature's hinge, the coil's core through its middle."""
    q = RELAY
    pu = q["hinge"]
    foot = slab(q["u"] - 6.4, q["w0"] - 3.2, pu, q["w0"] - 1.4, 0.20 + LIFT, 11.0, 0.4)
    back = slab(pu - 2.1, q["w0"] - 1.4, pu, q["w1"] + 2.5, 2.0, 9.6)
    core = _upright([(0.0, q["w0"] - 1.4), (2.3, q["w0"] - 1.4), (2.3, q["w1"] + 1.5), (3.6, q["w1"] + 1.6), (3.6, q["w1"] + 2.5), (0.0, q["w1"] + 2.5)], q["u"], q["d"])
    return join(foot, back, core)


def relay_coil():
    """Copper wire wound in one visible layer between two black cheeks. Faces: 0 copper, 1 cheek."""
    q = RELAY
    n = 17
    p = (q["w1"] - q["w0"] - 2.0) / n
    wound = [(2.4, q["w0"] + 1.0)]
    for i in range(n):
        for a in np.linspace(-math.pi / 2, math.pi / 2, 6):
            wound.append((q["r"] - 0.5 * p + 0.5 * p * math.cos(a), q["w0"] + 1.0 + p * (i + 0.5 + 0.5 * math.sin(a) * 0.98)))
    wound.append((2.4, q["w1"] - 1.0))
    cheeks = [_upright([(2.4, a), (q["r"] + 0.45, a), (q["r"] + 0.45, b), (2.4, b)], q["u"], q["d"]) for a, b in ((q["w0"] - 0.2, q["w0"] + 1.0), (q["w1"] - 1.0, q["w1"] + 0.2))]
    return merge(plain(_upright(wound, q["u"], q["d"], 48), 0), *[plain(m, 1) for m in cheeks])


ARM_OPEN = 9.0  # degrees the armature stands off the core when the coil is dead
ARM_T = 1.5


def contact_post():
    """The fixed contact: a brass upright on its pad, a silver button on top. Faces: 0 brass, 1 silver."""
    q = RELAY
    top = q["w1"] + 2.5 - 0.80
    u = q["post"]
    post = [slab(u - 1.9, 18.9, u + 1.9, 22.0, 0.20 + LIFT, 8.6, 0.3), slab(u - 1.1, 22.0, u + 1.1, top - 1.5, 3.6, 8.0, 0.2)]
    button = _upright([(0.0, top - 1.5), (1.9, top - 1.5), (1.9, top - 0.34), (1.4, top - 0.06), (0.0, top)], u, q["d"], 28)
    return merge(*[plain(m, 0) for m in post], plain(button, 1))


def armature():
    """The iron lever in its own frame: its hinge, the yoke's outer edge, at the origin; it lies toward the contact (-x), closed flat on the core.
    Faces: 0 iron, 1 silver button, 2 the leaf that carries it."""
    q = RELAY
    L = q["arm"]
    lever = box((-L, -3.2, LIFT), (0.0, 3.2, ARM_T))
    x = q["post"] - q["hinge"]
    button = moved(lathe([(0.0, 0.0), (1.4, 0.05), (1.9, 0.30), (1.9, 0.80), (0.0, 0.80)], 28), (x, 0, -0.80 + LIFT))
    leaf = [box((x - 2.2, -1.5, ARM_T), (-1.0, 1.5, ARM_T + 0.36)), moved(lathe([(0.0, 0.0), (1.0, 0.0), (0.8, 0.5), (0.0, 0.6)], 20), (-4.0, 0, ARM_T + 0.36))]
    return merge(plain(lever, 0), plain(button, 1), *[plain(m, 2) for m in leaf])


ARM_AT = on_board(RELAY["hinge"], RELAY["w1"] + 2.5, RELAY["d"])  # the hinge line: closed, the lever lies on the core's face


# ---------------------------------------------------------------- the module's foot, its wires


def terminals():
    """Three brass blades between the can and its socket."""
    return join(*[box((x - 4.2, 8.0, 8.0 + LIFT), (x + 4.2, 9.8, CAN["z0"] - LIFT)) for x in (-50.0, -27.0, -4.0)])


def socket():
    """The block the module is plugged into, on the bench."""
    base = box((-60.0, -2.0, LIFT), (6.0, 32.0, 5.6), 2.4)
    top = box((-57.0, 1.0, 5.6 - LIFT), (3.0, 27.0, 8.0), 1.6)
    return join(base, top)


BULB_A, BULB_B = (29.0, 14.0), (58.0, 14.0)  # (x, y) of the two bulbs' axes: the left one is the one that dies
HOLDER_R, HOLDER_H = 8.6, 15.0


def wire_paths():
    """The middle lines of the lamps' two wires (from the can's bosses to their holders) and of the arrow's."""
    x = CAN["x1"] + BOSS_OUT + LIFT
    (ya, za), (yb, zb), (yc, zc) = BOSS["a"], BOSS["b"], BOSS["arrow"]
    a = [(x, ya, za), (x + 0.6, ya, za), (x + 1.2, ya, za), (x + 2.6, ya, za - 1.0), (x + 3.5, ya + 0.4, za - 4.4), (x + 3.4, ya + 1.4, 22.0), (x + 2.6, ya + 4.0, 12.0), (x + 3.0, BULB_A[1] - 0.3, 8.4), (x + 4.6, BULB_A[1], 8.0), (BULB_A[0] - HOLDER_R - LIFT, BULB_A[1], 8.0)]
    b = [(x, yb, zb), (x + 0.6, yb, zb), (x + 1.2, yb, zb), (x + 2.2, yb - 1.1, zb - 1.2), (x + 2.7, yb - 4.2, zb - 6.0), (x + 2.8, -0.4, 7.0), (x + 6.5, -1.0, 2.4), (26.0, -1.2, 1.75), (38.0, -1.2, 1.75), (44.0, 1.0, 2.3), (46.4, 8.0, 5.4), (47.0, 12.9, 7.8), (47.9, BULB_B[1], 8.0), (BULB_B[0] - HOLDER_R - LIFT, BULB_B[1], 8.0)]
    back = CLUSTER["y"] + CLUSTER["deep"] + LIFT
    c = [(x, yc, zc), (x + 0.6, yc, zc), (x + 1.2, yc, zc), (x + 2.6, yc + 0.1, zc - 0.4), (x + 5.0, yc + 0.7, zc - 1.6), (22.0, 31.2, 75.8), (24.0, 31.6, 79.6), (24.2, 30.4, 83.4), (24.2, 28.0, 84.4), (24.2, 27.0, 84.4), (24.2, back, 84.4)]
    return a, b, c


WIRE_R = 1.45


def loom_paths():
    """The same two wires where the module is still under the dash: out of its bosses and away along the panel, past the picture's edge."""
    x = CAN["x1"] + BOSS_OUT + LIFT
    (ya, za), (yb, zb) = BOSS["a"], BOSS["b"]
    a = [(x, ya, za), (x + 0.8, ya, za), (x + 1.6, ya, za), (x + 3.8, ya - 0.2, za - 1.4), (x + 8.0, ya - 1.0, za - 6.0), (x + 16.0, ya - 1.0, za - 13.0), (x + 30.0, ya - 1.0, za - 15.5), (x + 52.0, ya, za - 14.0), (x + 76.0, ya, za - 9.0), (x + 100.0, ya, za - 7.0)]
    b = [(x, yb, zb), (x + 0.8, yb, zb), (x + 1.6, yb, zb), (x + 3.8, yb - 0.2, zb - 0.9), (x + 8.0, yb - 1.0, zb - 4.0), (x + 16.0, yb - 1.0, zb - 8.0), (x + 30.0, yb - 1.0, zb - 9.0), (x + 52.0, yb, zb - 7.5), (x + 76.0, yb, zb - 3.0), (x + 100.0, yb, zb - 1.0)]
    return a, b


def loom():
    return join(*[_wire(p, WIRE_R) for p in loom_paths()])


def wires():
    a, b, c = wire_paths()
    return join(_wire(a, WIRE_R), _wire(b, WIRE_R))


def arrow_wire():
    """Out of the can's side, behind the cluster and square into its back."""
    return _wire(wire_paths()[2], 1.0)


# ---------------------------------------------------------------- the bulbs


GLASS_R, GLASS_Z = 11.6, 45.0  # the envelope's widest radius, and how high it stands
FIL_Z, FIL_HALF, FIL_R, FIL_TURNS = 46.0, 5.6, 1.05, 13
BASE_R = 7.4


def holder():
    """A bayonet holder on its foot, in its own frame (the bulb's axis). Faces: 0 body, 1 collar."""
    body = lathe([(0.0, LIFT), (12.4, LIFT), (12.4, 2.2), (11.6, 3.0), (HOLDER_R, 3.4), (HOLDER_R, HOLDER_H - 2.0), (0.0, HOLDER_H - 2.0)], 48)
    collar = ring([(BASE_R + 0.10, HOLDER_H - 2.0 + LIFT), (HOLDER_R + 0.5, HOLDER_H - 2.0 + LIFT), (HOLDER_R + 0.5, HOLDER_H), (BASE_R + 0.10, HOLDER_H)], 48)
    return merge(plain(body, 0), plain(collar, 1))


def bulb_base():
    """The bulb's nickel cap: it stands on the holder's floor inside the collar; two bayonet pins. Faces: 0 nickel."""
    z0 = HOLDER_H - 2.0 + LIFT
    cap = lathe([(0.0, z0), (BASE_R, z0), (BASE_R, 27.2), (BASE_R - 0.5, 28.0), (BASE_R - 0.5, 28.8), (0.0, 28.8)], 48)
    pins = [shift(lathe([(0.0, BASE_R - 0.4), (0.9, BASE_R - 0.4), (0.9, BASE_R + 1.1), (0.0, BASE_R + 1.1)], 16, "x"), (0, 0, 21.5)), moved(shift(lathe([(0.0, BASE_R - 0.4), (0.9, BASE_R - 0.4), (0.9, BASE_R + 1.1), (0.0, BASE_R + 1.1)], 16, "x"), (0, 0, 23.0)), R=rot("z", math.pi))]
    return join(cap, *pins)


def envelope():
    """The thin glass: a throat out of the cap, a pear, a round crown (one skin; it is drawn as tinted clear glass)."""
    out = [(BASE_R - 0.7, 28.8 + LIFT), (BASE_R - 0.7, 30.4)]
    out += [(BASE_R - 0.7 + (GLASS_R - BASE_R + 0.7) * (1 - math.cos(a)) / 2, 30.4 + 13.0 * a / math.pi) for a in np.linspace(0.15, math.pi, 12)]
    top = 43.4
    out += [(GLASS_R * math.cos(a), top + 13.4 * math.sin(a)) for a in np.linspace(0.12, math.pi / 2, 16)]
    out[-1] = (0.02, out[-1][1])
    P = np.array([[(r * math.cos(t), r * math.sin(t), h) for t in np.linspace(0, 2 * math.pi, 64, endpoint=False)] for r, h in out])
    V, F = grid(P, close_v=True)
    n = len(out)
    return V, F + [tuple((n - 1) * 64 + i for i in range(64))]


def mount():
    """What carries the filament: the glass press, two nickel posts, each with an eye at its top. Faces: 0 glass, 1 nickel."""
    press = lathe([(0.0, 28.8 + LIFT), (3.6, 28.8 + LIFT), (3.2, 31.0), (2.0, 34.0), (1.6, 36.0), (0.0, 36.4)], 32)
    out = [plain(press, 0)]
    for s in (-1, 1):
        out.append(plain(sweep(curve([(s * 1.2, 0, 34.0), (s * 1.8, 0, 37.5), (s * 4.6, 0, 40.0), (s * FIL_HALF, 0, 42.5), (s * FIL_HALF, 0, FIL_Z + 0.9)], 8), 0.34, 12), 1))
    return merge(*out)


def _coil(x0, x1, turns, r=FIL_R, wire=0.20, droop=0.0, tail=True):
    """A stretch of coiled tungsten along x, sagging by droop at its x1 end."""
    n = int(turns * 18)
    q = np.linspace(0, 1, n + 1)
    a = 2 * math.pi * turns * q
    x = x0 + (x1 - x0) * q
    P = np.stack([x, r * np.sin(a), FIL_Z + r * np.cos(a) - droop * q ** 2], 1)
    return sweep(P, wire, 8)


def filament():
    """Whole: a coil from post to post."""
    legs = [sweep([(s * FIL_HALF, 0, FIL_Z), (s * (FIL_HALF - 0.35), 0, FIL_Z + 0.5), (s * (FIL_HALF - 0.6), 0, FIL_Z + FIL_R)], 0.20, 8) for s in (-1, 1)]
    return join(_coil(-FIL_HALF + 0.6, FIL_HALF - 0.6, FIL_TURNS), *legs)


PART_X = 0.7  # where along the coil it parts
HAIR, WIDE_GAP = 0.45, 2.7  # the gap right after the break, and once the loose end has dropped (units)


def filament_half(side):
    """One half of the parted coil, in its own frame: its post's eye at the origin, so that the loose end can swing down from it. A bead of
    melted tungsten on its end. The gap's middle is PART_X."""
    s = -1 if side == "left" else 1
    root = s * FIL_HALF
    end = PART_X + s * HAIR / 2
    turns = FIL_TURNS * abs(end - root) / (2 * FIL_HALF)
    V, F = _coil(root - s * 0.6, end - s * 0.0, turns)
    leg = sweep([(root, 0, FIL_Z), (root - s * 0.35, 0, FIL_Z + 0.5), (root - s * 0.6, 0, FIL_Z + FIL_R)], 0.20, 8)
    tip = V[-10:].mean(0)
    bead = shift(lathe([(0.0, -0.30), (0.21, -0.21), (0.30, 0.0), (0.21, 0.21), (0.0, 0.30)], 14), tip)
    m = join((V, F), leg, bead)
    return m[0] - (root, 0, FIL_Z), m[1]


def reflector():
    """A pressed aluminium bowl behind the bulb, open where the cap comes up through it, and the strap that carries it. In the bulb's own frame.
    Faces: 0 bowl, 1 strap."""
    r0, deep = 13.8, 15.5
    a = np.radians(np.linspace(-142.0, 142.0, 64))
    t = np.linspace(0.0, 1.0, 14)
    rim = r0 * np.cos(t * math.pi / 2)
    rim[-1] = 0.6
    y = 1.4 + deep * np.sin(t * math.pi / 2)
    rows = []
    for k, thick in ((0, 0.0), (1, 0.55)):
        rows.append(np.stack([np.stack([(rim + thick) * np.sin(q), y + thick * np.linspace(0.0, 1.0, 14), GLASS_Z + (rim + thick) * np.cos(q)], 1) for q in a]))
    P = np.concatenate([rows[0], rows[1][:, ::-1]], 1)
    V, F = grid(P, close_v=True)
    m = P.shape[1]
    F += [tuple(range(m))[::-1], tuple((len(a) - 1) * m + i for i in range(m))]
    back = 1.4 + deep + 0.55
    strap = [box((-3.0, back + LIFT, LIFT), (3.0, back + 1.6, GLASS_Z + 5.0)), box((-6.0, back - 3.0, LIFT), (6.0, back + 5.0, 1.6), 1.0)]
    return merge(plain((V, F), 0), *[plain(b, 1) for b in strap])


# ---------------------------------------------------------------- the dash cluster with its green arrow

CLUSTER = dict(x0=14.6, x1=72.6, z0=68.0, z1=110.0, y=20.0, deep=6.0)
ARROW = dict(x=30.4, z=89.0, wide=26.0, high=21.0, sunk=1.25, thick=0.5, step=0.36, flare=1.15)
# (the arrow stands `sunk` units behind the cluster's face, at the foot of a well of its own shape that opens by `flare` all round toward the
# lens; a clear lens closes the well's mouth, `step` deep in it)
GAUGE = dict(x=57.0, z=89.0, r=12.4)


def _round_corners(corners, grow=0.0, n=7, fine=1.5):
    """An outline (counter-clockwise or not) of corners (x, z, radius), each turned on its radius, moved out by `grow` all round, with a point at least
    every `fine` units on its straights: the outlines of every `grow` have as many points, each beside its neighbour."""
    P = [np.array(c[:2], float) for c in corners]
    turn = sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(P, P[1:] + P[:1]))  # (its sense: over 0 is counter-clockwise)
    out = []
    for i, (x, z, r) in enumerate(corners):
        a, b, c = P[i - 1], P[i], P[(i + 1) % len(P)]
        d0, d1 = (a - b) / np.linalg.norm(a - b), (c - b) / np.linalg.norm(c - b)
        half = math.acos(np.clip(d0 @ d1, -1, 1)) / 2
        mid = b + (d0 + d1) / np.linalg.norm(d0 + d1) * r / math.sin(half)
        v0, v1 = (b + d0 * r / math.tan(half) - mid) / r, (b + d1 * r / math.tan(half) - mid) / r
        out_ = 1.0 if ((b - a)[0] * (c - b)[1] - (b - a)[1] * (c - b)[0]) * turn > 0 else -1.0  # (a hollow corner's radius shrinks as the outline grows)
        th = math.acos(np.clip(v0 @ v1, -1, 1))
        out.append([mid + (math.sin((1 - q) * th) * v0 + math.sin(q * th) * v1) / math.sin(th) * (r + out_ * grow) for q in np.linspace(0, 1, n)])
    ring_ = []
    for arc, nxt, (i, _) in zip(out, out[1:] + out[:1], enumerate(corners)):
        ring_ += arc
        k = max(1, int(np.linalg.norm(P[(i + 1) % len(P)] - P[i]) / fine))
        ring_ += [arc[-1] + (nxt[0] - arc[-1]) * j / k for j in range(1, k)]
    return np.array(ring_)


def arrow_outline(grow=0.0):
    """The pilot arrow's outline (x, z), its corners moulded round, or the one that stands `grow` units outside it: it points left, as the dead
    lamp's side."""
    a = ARROW
    x0, x1, h = a["x"] - a["wide"] / 2, a["x"] + a["wide"] / 2, a["high"] / 2
    neck, half, z = x0 + 0.50 * a["wide"], 0.44 * h, a["z"]
    return _round_corners([(x0, z, 0.8), (neck, z - h, 0.8), (neck, z - half, 1.7), (x1, z - half, 0.9), (x1, z + half, 0.9), (neck, z + half, 1.7), (neck, z + h, 0.8)], grow)


ARROW_HEART = (ARROW["x"] - 1.6, ARROW["z"])  # (x, z) every point of its outline is seen from: where its light is strongest


def _seen_from(outline, c, angles):
    """The points of an outline that is seen whole from c, at these angles round c."""
    P = np.asarray(outline, float) - c
    a = np.unwrap(np.arctan2(P[:, 1], P[:, 0]))
    if a[-1] < a[0]:
        P, a = P[::-1], a[::-1]
    assert (np.diff(a) > 0).all() and a[-1] - a[0] < 2 * math.pi, "not seen whole from its heart"
    P, a = np.concatenate([P, P[:1]]), np.append(a, a[0] + 2 * math.pi)
    out = []
    for q in angles:
        q = a[0] + (q - a[0]) % (2 * math.pi)
        i = min(int(np.searchsorted(a, q, side="right")) - 1, len(P) - 2)
        d, e = np.array([math.cos(q), math.sin(q)]), P[i + 1] - P[i]
        k = (P[i][0] * e[1] - P[i][1] * e[0]) / (d[0] * e[1] - d[1] * e[0])
        out.append(np.add(c, k * d))
    return np.array(out)


def _with_window(outer, hole, c, y):
    """A flat face (x, z) at y with a hole in it: the ring between two outlines that are both seen whole from c."""
    q = np.sort(np.unique(np.round(np.concatenate([np.arctan2(*(np.asarray(P, float) - c).T[::-1]) for P in (outer, hole)]), 9)))
    rows = [np.insert(_seen_from(P, c, q), 1, y, axis=1) for P in (outer, hole)]
    return grid(np.stack(rows, 1), close_u=True)


def cluster():
    """Its face and hood: a matt black panel with the arrow's window in it, a rim round it, a recess for the gauge. Faces: 0 face, 1 rim, 2 gauge face,
    3 strokes."""
    c = CLUSTER
    edge = rrect(c["x0"], c["z0"], c["x1"], c["z1"], 7.0, 8)
    y0, y1 = c["y"], c["y"] + c["deep"]
    front = _with_window(edge, arrow_outline(ARROW["flare"]), ARROW_HEART, y0)
    side = grid(np.array([[(x, y, z) for x, z in edge] for y in (y0, y1)]), close_v=True)
    back = [(x, y1, z) for x, z in edge], [tuple(range(len(edge)))]
    V, F, _ = shell(rrect(c["x0"] - 1.6, c["z0"] - 1.6, c["x1"] + 1.6, c["z1"] + 1.6, 8.4, 8), rrect(c["x0"] + 0.6, c["z0"] + 0.6, c["x1"] - 0.6, c["z1"] - 0.6, 6.4, 8), c["y"] - 3.4, c["y"] - LIFT)
    skirt = shell(rrect(c["x0"] - 1.6, c["z0"] - 1.6, c["x1"] + 1.6, c["z1"] + 1.6, 8.4, 8), rrect(c["x0"] - LIFT, c["z0"] - LIFT, c["x1"] + LIFT, c["z1"] + LIFT, 7.0, 8), c["y"] - LIFT, c["y"] + c["deep"])
    g = GAUGE
    disc = lathe([(0.0, -0.5), (g["r"], -0.5), (g["r"], -LIFT), (0.0, -LIFT)], 56, "y")
    strokes = [moved(box((-(0.55 if i % 4 == 0 else 0.3), -0.72, g["r"] - (4.0 if i % 4 == 0 else 2.6)), ((0.55 if i % 4 == 0 else 0.3), -0.5 - LIFT / 2, g["r"] - 0.9)), R=rot("y", dial_angle(i / 16))) for i in range(17)]
    at = (g["x"], c["y"], g["z"])
    return merge(plain(front, 0), plain(side, 0), plain(back, 0), plain((V, F), 1), plain(skirt[:2], 1), plain(shift(disc, at), 2), *[plain(shift(s, at), 3) for s in strokes])


def arrow_well():
    """The arrow's own recess: straight for the lens's seat, then narrowing to the arrow at its foot. Its slopes catch the arrow's light."""
    a, y = ARROW, CLUSTER["y"]
    foot = y + a["sunk"] + a["thick"] + LIFT
    rows = [np.insert(arrow_outline(g), 1, q, axis=1) for g, q in ((a["flare"], y), (a["flare"], y + a["step"]), (LIFT, y + a["sunk"]), (LIFT, foot))]
    V, F = grid(np.stack(rows), close_v=True)
    n = len(rows[0])
    return np.concatenate([V, [(ARROW_HEART[0], foot, ARROW_HEART[1])]]), F + [(3 * n + i, 3 * n + (i + 1) % n, 4 * n) for i in range(n)]


def arrow_lens():
    """The clear lens that closes the well's mouth, a hair behind the cluster's face."""
    y = CLUSTER["y"]
    return xprism([tuple(p) for p in arrow_outline(ARROW["flare"] - LIFT)], y + 0.05, y + ARROW["step"] - LIFT)


@functools.lru_cache(maxsize=None)
def _glyph():
    """(V, F, away): the arrow's lit face in rings round its heart, its rim behind them; away: 0 at the heart to 1 at its far ends."""
    a, y = ARROW, CLUSTER["y"] + ARROW["sunk"]
    P, c = arrow_outline(), np.array(ARROW_HEART)
    share = (0.12, 0.28, 0.44, 0.60, 0.76, 0.90, 1.0)
    rows = [np.insert(c + (P - c) * s, 1, y, axis=1) for s in share] + [np.insert(P, 1, y + a["thick"], axis=1)]
    V, F = grid(np.stack(rows), close_v=True)
    n, m = len(P), len(rows)
    V = np.concatenate([V, [(c[0], y, c[1]), (c[0], y + a["thick"], c[1])]])
    F += [(i, (i + 1) % n, m * n) for i in range(n)] + [((m - 1) * n + i, (m - 1) * n + (i + 1) % n, m * n + 1) for i in range(n)]
    far = np.linalg.norm(V[:, [0, 2]] - c, axis=1) / (0.56 * a["wide"])
    rim = np.concatenate([np.repeat([0.0, 0.0, 0.0, 0.0, 0.0, 0.06, 0.22, 0.22], n), [0.0, 0.0]])  # (a moulding's edge is a little darker than its middle)
    return V, F, np.clip(far + rim, 0.0, 1.0)


def arrow_glyph():
    """The pilot arrow, a green moulding at the foot of its well."""
    return _glyph()[:2]


def cluster_needle():
    g = GAUGE
    a = rot("y", dial_angle(0.36))
    hand = moved(xprism([(-0.8, -3.0), (0.8, -3.0), (0.25, g["r"] - 2.0), (-0.25, g["r"] - 2.0)], -1.5, -1.1), R=a)
    hub = lathe([(0.0, -1.9), (1.7, -1.9), (1.7, -0.5 - LIFT), (0.0, -0.5 - LIFT)], 28, "y")
    return shift(join(hand, hub), (g["x"], CLUSTER["y"], g["z"]))


def cluster_post():
    """The stand the cluster is screwed to: up between the two reflectors' backs."""
    c = CLUSTER
    x = (BULB_A[0] + BULB_B[0]) / 2
    y = c["y"] + c["deep"] + LIFT
    return join(box((x - 2.4, y + 7.0, LIFT), (x + 2.4, y + 11.0, 92.0), 0.8), box((x - 9.0, y, 78.0), (x + 9.0, y + 7.0 + LIFT, 92.0), 1.0), box((x - 12.0, y + 11.0, LIFT), (x + 12.0, y + 27.0, 2.0), 2.0))


# ---------------------------------------------------------------- the LED retrofit and the clamp that puts it in


LED_R, LED_TOP = 6.6, 53.0
LED_APOTHEM = LED_R * math.cos(math.radians(30))  # from the bulb's axis to a side of its stem
LED_SIDES = tuple(range(-120, 240, 60))  # degrees round the axis: a white board on every side of the stem (0 faces the lens)
LED_CHIP = dict(wide=1.12, high=1.40, rise=0.30)  # a package of 2.8 x 3.5 mm, in the drawing's units of 2.5 mm
LED_COLUMNS, LED_ROWS = (-1.45, 1.45), tuple(35.3 + 2.62 * i for i in range(7))  # fourteen of them on a board
LED_BOARD = dict(wide=6.1, z0=32.5, z1=52.7, thick=0.34)


def _round_the_stem(make):
    """What `make` builds on the side that faces the lens (y toward -apothem), once on each side of the stem."""
    return [moved(m, R=rot("z", math.radians(q))) for q in LED_SIDES for m in make()]


def led_base():
    """The same cap; over it a black collar and a six-sided black core. Faces: 0 nickel, 1 black."""
    z0 = HOLDER_H - 2.0 + LIFT
    cap = lathe([(0.0, z0), (BASE_R, z0), (BASE_R, 27.0), (0.0, 27.0)], 48)
    pins = [shift(lathe([(0.0, BASE_R - 0.4), (0.9, BASE_R - 0.4), (0.9, BASE_R + 1.1), (0.0, BASE_R + 1.1)], 16, "x"), (0, 0, 21.5)), moved(shift(lathe([(0.0, BASE_R - 0.4), (0.9, BASE_R - 0.4), (0.9, BASE_R + 1.1), (0.0, BASE_R + 1.1)], 16, "x"), (0, 0, 23.0)), R=rot("z", math.pi))]
    collar = lathe([(0.0, 27.0), (BASE_R + 0.6, 27.0), (BASE_R + 0.6, 31.0), (LED_R, 32.0), (0.0, 32.0)], 48)
    hexa = [(LED_R * math.cos(math.radians(60 * k)), LED_R * math.sin(math.radians(60 * k))) for k in range(6)]
    stem = prism(hexa, 31.5, LED_TOP)
    cap2 = prism([(0.90 * x, 0.90 * y) for x, y in hexa], LED_TOP, LED_TOP + 0.9)
    return merge(plain(cap, 0), *[plain(p, 0) for p in pins], plain(collar, 1), plain(stem, 1), plain(cap2, 1))


def led_places():
    """(x, z) of every package on a board."""
    return [(x, z) for x in LED_COLUMNS for z in LED_ROWS]


def led_board():
    """White circuit boards on the six sides of the core, and on them the packages' white bodies: fourteen a board."""
    b, c = LED_BOARD, LED_CHIP
    y0, y1 = -LED_APOTHEM - LIFT, -LED_APOTHEM - b["thick"]

    def side():
        yield xprism(rrect(-b["wide"] / 2, b["z0"], b["wide"] / 2, b["z1"], 0.35, 4), y1, y0)
        for x, z in led_places():
            yield box((x - c["wide"] / 2, y1 - c["rise"], z - c["high"] / 2), (x + c["wide"] / 2, y1, z + c["high"] / 2))
    return join(*_round_the_stem(side))


def led_pads():
    """What the packages are soldered to: a silver pad under each end of every one, the tracks from one to the next down a column, and at the board's
    foot a resistor with its two silver ends. Faces: 0 silver, 1 black."""
    b, c = LED_BOARD, LED_CHIP
    y1 = -LED_APOTHEM - b["thick"]
    silver, black = [], []

    def bar(x, z, wide, high, rise):
        return box((x - wide / 2, y1 - rise, z - high / 2), (x + wide / 2, y1 - LIFT / 4, z + high / 2))

    for x, z in led_places():
        silver += [bar(x, z + s * (c["high"] / 2 + 0.11), 0.96, 0.24, 0.13) for s in (-1, 1)]
    for x in LED_COLUMNS:
        gap_ = LED_ROWS[1] - LED_ROWS[0]
        silver += [bar(x, z + gap_ / 2, 0.26, gap_ - c["high"] - 0.40, 0.05) for z in LED_ROWS[:-1]]
        silver += [bar(x + s * 0.52, b["z0"] + 0.82, 0.24, 0.62, 0.30) for s in (-1, 1)]
        black.append(bar(x, b["z0"] + 0.82, 0.78, 0.58, 0.28))
    a, d = join(*silver), join(*black)
    return merge(*[plain(m, 0) for m in _round_the_stem(lambda: [a])], *[plain(m, 1) for m in _round_the_stem(lambda: [d])])


@functools.lru_cache(maxsize=None)
def _dies():
    """(V, F, away): the amber window in each package's face, its resin a little domed (so that it lights its own rim and the board beside it), bright in
    its middle; away: 0 there to 1 at its edge."""
    c = LED_CHIP
    y = -LED_APOTHEM - LED_BOARD["thick"] - c["rise"] - LIFT / 2
    q = (-1.0, -0.62, 0.0, 0.62, 1.0)
    half = 0.40 * c["wide"], 0.41 * c["high"]
    one = grid(np.array([[(half[0] * u, y - 0.16 * (1 - u * u) * (1 - w * w) - 0.02, half[1] * w) for w in q] for u in q]))
    away = np.array([max(abs(u), abs(w)) for u in q for w in q])
    V, F = join(*_round_the_stem(lambda: [shift(one, (x, 0.0, z)) for x, z in led_places()]))
    return V, F, np.tile(away, len(V) // len(away))


def led_dies():
    """What shines on it: a window of 2.2 x 2.9 mm in each package."""
    return _dies()[:2]


CLAMP_POST = (BULB_A[0] + 16.5, -9.0)  # (x, y) of the rail the clamp slides on
JAW_Z = (28.0, 30.6)  # where it grips the collar


def clamp():
    """A steel jaw round the collar's back, an arm, a brass carriage on the rail: in the bulb's own frame. Faces: 0 steel, 1 brass."""
    r0, r1 = BASE_R + 0.6 + LIFT, BASE_R + 3.0
    a = np.radians(np.linspace(-75.0, 175.0, 40))  # (open toward the lens's left)
    P = np.array([[(r * math.cos(q), r * math.sin(q), z) for r, z in ((r0, JAW_Z[0]), (r1, JAW_Z[0]), (r1, JAW_Z[1]), (r0, JAW_Z[1]))] for q in a])
    V, F = grid(P, close_v=True)
    F += [(3, 2, 1, 0), tuple(4 * (len(a) - 1) + i for i in range(4))]
    dx, dy = CLAMP_POST[0] - BULB_A[0], CLAMP_POST[1] - BULB_A[1]
    q0 = math.atan2(dy, dx)
    c, s = math.cos(q0), math.sin(q0)
    L = math.hypot(dx, dy)
    arm = moved(box((r1 - 0.8, -1.5, JAW_Z[0] + 0.1), (L - 3.0, 1.5, JAW_Z[1] - 0.1)), R=np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]))
    carriage = moved(ring([(2.0 + LIFT, JAW_Z[0] - 2.6), (3.9, JAW_Z[0] - 2.6), (3.9, JAW_Z[1] + 2.6), (2.0 + LIFT, JAW_Z[1] + 2.6)], 32), (dx, dy, 0))
    knob = shift(lathe([(0.0, 3.6), (0.7, 3.6), (0.7, 5.2), (1.7, 5.4), (1.7, 7.4), (0.0, 7.4)], 20, "x"), (dx, dy, (JAW_Z[0] + JAW_Z[1]) / 2))
    return merge(plain((V, F), 0), plain(arm, 0), plain(carriage, 1), plain(knob, 1))


def clamp_rail():
    """The rail: a ground rod on its foot."""
    x, y = CLAMP_POST
    return join(moved(lathe([(0.0, LIFT), (2.0, LIFT), (2.0, 74.0), (1.5, 74.6), (0.0, 74.6)], 32), (x, y, 0)), moved(ring([(2.0 + LIFT, LIFT), (6.0, LIFT), (6.0, 2.0), (3.4, 3.4), (2.0 + LIFT, 3.4)], 32), (x, y, 0)))


# ---------------------------------------------------------------- the battery, the fuse panel


BATTERY = dict(x0=-39.0, x1=3.0, y0=-52.0, y1=-24.0, h=31.0)


def battery():
    """A 12-volt car battery: a ribbed black case, a grey lid, two lead posts, a carrying strap. No print. Faces: 0 case, 1 lid, 2 lead, 3 the red ring of its plus."""
    b = BATTERY
    out = [plain(box((b["x0"], b["y0"], LIFT), (b["x1"], b["y1"], b["h"] - 7.0), 1.6), 0)]
    out += [plain(box((x - 0.8, b["y0"] - 0.6, 4.0), (x + 0.8, b["y0"] + 0.4, b["h"] - 9.0)), 0) for x in np.linspace(b["x0"] + 5, b["x1"] - 5, 9)]
    out += [plain(box((b["x0"] - 0.8, b["y0"] - 0.8, b["h"] - 7.0), (b["x1"] + 0.8, b["y1"] + 0.8, b["h"] - 1.6), 2.0), 1), plain(box((b["x0"] + 6.0, b["y0"] + 9.0, b["h"] - 1.6), (b["x1"] - 6.0, b["y1"] - 4.0, b["h"]), 1.4), 1)]
    for i, x in enumerate((b["x0"] + 6.5, b["x1"] - 6.5)):
        out.append(plain(moved(lathe([(0.0, 0.0), (2.6, 0.0), (2.2, 5.0), (1.8, 5.4), (0.0, 5.4)], 28), (x, b["y0"] + 5.4, b["h"] - 1.6)), 2))
        out.append(plain(moved(lathe([(2.7, 0.0), (4.0, 0.0), (4.0, 1.4), (2.7, 1.4)], 32), (x, b["y0"] + 5.4, b["h"] - 1.6)), 3 if i == 0 else 0))
    return merge(*out)


PANEL = dict(x0=-96.0, x1=82.0, z1=128.0, y=39.0)


def fuse_panel():
    """What the shut module sits against, under the dash: a dark moulded panel, rows of blade fuses, two blank covers. Faces: 0 panel, 1..3 fuses' muted colours, 4 rib."""
    p = PANEL
    out = [plain(xprism(rrect(p["x0"], LIFT, p["x1"], p["z1"], 5.0), p["y"], p["y"] + 5.0), 0)]
    rng = np.random.default_rng(80)
    for r, z in enumerate((110.0, 119.0)):
        for i in range(13):
            x = p["x0"] + 12.0 + 12.6 * i
            out.append(plain(xprism(rrect(x - 4.4, z - 3.2, x + 4.4, z + 3.2, 0.8), p["y"] - 4.2, p["y"] - LIFT), int(rng.integers(1, 4))))
            out.append(plain(xprism(rrect(x - 5.4, z - 4.1, x + 5.4, z + 4.1, 1.0), p["y"] - 1.4, p["y"] - LIFT), 4))
    for x0, x1, z0, z1 in ((22.0, 46.0, 72.0, 98.0), (50.0, 74.0, 72.0, 98.0), (-92.0, -72.0, 30.0, 58.0), (-92.0, -72.0, 64.0, 92.0)):
        out.append(plain(xprism(rrect(x0, z0, x1, z1, 2.4), p["y"] - 9.0, p["y"] - LIFT), 4))
        out.append(plain(xprism(rrect(x0 + 2.2, z0 + 2.2, x1 - 2.2, z1 - 2.2, 1.6), p["y"] - 9.8, p["y"] - 9.0 - LIFT), 0))
    return merge(*out)


# ---------------------------------------------------------------- the current scale


SCALE_A = (1.0, 4.25)  # amperes at the scale's two ends
SCALE_W, SCALE_H = 64.0, 25.0


def scale_x(amps):
    """Where a current stands along the scale, units from its middle: true to scale."""
    a, b = SCALE_A
    return SCALE_W * ((amps - a) / (b - a) - 0.5)


def scale_plate():
    """A plate with a rail for the marker, ticks under it: long ones at one bulb's current and at two bulbs'. Faces: 0 plate, 1 ticks, 2 rail."""
    w, h = SCALE_W / 2 + 4.0, SCALE_H / 2
    out = [plain(xprism(rrect(-w, -h, w, h, 3.0), 0.0, 3.0), 0), plain(shell(rrect(-w - 1.0, -h - 1.0, w + 1.0, h + 1.0, 4.0), rrect(-w + LIFT, -h + LIFT, w - LIFT, h - LIFT, 3.0), -1.2, 3.0)[:2], 2)]
    for i in range(14):
        a = 1.0 + 0.25 * i
        big = a in (1.75, 3.5)
        out.append(plain(box((scale_x(a) - (0.75 if big else 0.32), -0.30, -h + 2.4), (scale_x(a) + (0.75 if big else 0.32), -LIFT, -h + (12.0 if big else 6.6))), 1))
    out.append(plain(box((-SCALE_W / 2, -0.9, 4.2), (SCALE_W / 2, -LIFT, 5.6)), 2))
    return merge(*out)


def scale_marker():
    """The live current: a pointer that rides the rail, its tip down at the ticks."""
    return join(xprism([(-4.4, 9.4), (-4.4, 5.0), (0.0, -1.6), (4.4, 5.0), (4.4, 9.4)], -2.6, -0.9 - LIFT))


def scale_line():
    """2.7 amperes: the comparator's threshold, across the whole plate."""
    x = scale_x(2.7)
    return box((x - 0.5, -3.4, -SCALE_H / 2 + 0.6), (x + 0.5, -2.8, SCALE_H / 2 - 0.4))


def prop_post():
    """One unit high, its top at the origin: the picture stretches it down to the bench, or sideways to a post past the frame."""
    return lathe([(0.0, -1.0), (2.2, -1.0), (2.2, 0.0), (0.0, 0.0)], 28)


AMPS = 4.0  # the ammeter's full scale


def amp_face():
    """The ammeter's face: a tick every quarter ampere, a long one every ampere, two red strokes where the film's two currents stand.
    Faces: 0 white, 1 black, 2 red."""
    r = DIAL_R - 1.3

    def stroke(share, r0, w, slot, y=0.2):
        return plain(moved(box((-w / 2, y, r0), (w / 2, 0.45, r - 0.8)), R=rot("y", dial_angle(share))), slot)

    out = [plain(lathe([(0.0, 0.4), (r - LIFT, 0.4), (r - LIFT, 0.62), (0.0, 0.62)], 80, "y"))]
    out += [stroke(i / 16, r - (5.4 if i % 4 == 0 else 3.2), 0.95 if i % 4 == 0 else 0.5, 1) for i in range(17) if i not in (7, 14)]
    return merge(*out, *[stroke(a / AMPS, r - 6.6, 1.5, 2, 0.05) for a in (1.75, 3.5)])


# ---------------------------------------------------------------- the car: what the lens takes it for before Blender builds it


CAR = dict(half=0.815, nose=1.926, tail=-2.055, roof=1.378)  # metres (cv_boot_car's own)


def car_hull():
    """A plain block round the parked car, in units: only for predicting where it stands in the picture (the film draws cv_boot_car's coachwork)."""
    c = CAR
    side = [(c["tail"], 0.25), (c["nose"], 0.25), (c["nose"], 0.74), (0.95, 0.90), (0.10, c["roof"]), (-1.45, c["roof"]), (c["tail"], 0.95)]
    V = np.array([(x, y, z) for x in (-c["half"], c["half"]) for y, z in side]) / K
    n = len(side)
    return V, [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]


def apron():
    """The yard's ground under the car."""
    return box((-9000.0, -9000.0, -60.0), (9000.0, 9000.0, -LIFT))


# ---------------------------------------------------------------- the light that is the current: ribbons on the board, cores in the wires


RIBBON = 1.75  # half of the ribbon a track is given: the two bulbs' current fills it, one bulb's half of it
PITCH = 12.8  # units from one swell of the light to the next
CORNER = 2.1  # the radius the light turns a track's corner on (its middle line)


def rounded(points, r=CORNER, n=9):
    """A way over the board (its corners in one plane) with each corner turned on radius r."""
    P = [np.asarray(p, float) for p in points]
    out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        d0, d1 = (a - b) / np.linalg.norm(a - b), (c - b) / np.linalg.norm(c - b)
        half = math.acos(np.clip(d0 @ d1, -1, 1)) / 2
        if half > math.radians(89.0):
            out.append(b)
            continue
        q = min(r, 0.98 * math.tan(half) * min(np.linalg.norm(a - b), np.linalg.norm(c - b)))
        mid = b + (d0 + d1) / np.linalg.norm(d0 + d1) * q / math.sin(half)
        v0, v1 = b + d0 * q / math.tan(half) - mid, b + d1 * q / math.tan(half) - mid
        th = math.acos(np.clip(v0 @ v1 / q / q, -1, 1))
        out += [mid + (math.sin((1 - k) * th) * v0 + math.sin(k * th) * v1) / math.sin(th) for k in np.linspace(0, 1, n)]
    return np.array([*out, P[-1]])


def ribbon(points, start=0.0, half=RIBBON, tips=(0.0, 0.0)):
    """A flat ribbon facing the lens along a way (x, y, z): (V, F, marks). The marks its points carry: along, which counts on from `start`, so that the
    light passes from one piece to the next without a step; across, -1 to 1; fade, 0 at an end that lies open on its pad and 1 `tips` units in from it."""
    P = np.asarray(points, float)
    for end, tip in ((0, tips[0]), (-1, tips[1])):
        if tip:  # (a point where the end's fade is over)
            a, b = (P[0], P[1]) if end == 0 else (P[-1], P[-2])
            at = a + (b - a) * min(0.98, tip / np.linalg.norm(b - a))
            P = np.insert(P, 1 if end == 0 else len(P) - 1, at, axis=0)
    d = np.diff(P[:, [0, 2]], axis=0)
    n = np.linalg.norm(d, axis=1)
    s = np.concatenate([[0.0], np.cumsum(n)])
    t = d / n[:, None]
    m = np.concatenate([[t[0]], (t[:-1] + t[1:]) / 2, [t[-1]]])
    k = np.linalg.norm(m, axis=1)
    m = m / k[:, None] / np.maximum(k, 0.6)[:, None]  # (a mitre, so that a corner keeps its width)
    V, across = [], []
    for p, (tx, tz) in zip(P, m):
        for side in (-1.0, 0.0, 1.0):
            V.append((p[0] - tz * half * side, p[1], p[2] + tx * half * side))
            across.append(side)
    F = [(3 * i + j, 3 * i + j + 1, 3 * i + j + 4, 3 * i + j + 3) for i in range(len(P) - 1) for j in range(2)]
    fade = np.ones(len(P))
    fade[0], fade[-1] = float(not tips[0]), float(not tips[1])
    each = lambda v: np.repeat(np.asarray(v, float), 3)  # noqa: E731
    return np.array(V), F, dict(along=each(start + s), across=np.array(across), fade=each(fade), round=np.zeros(3 * len(P)))


def core(points, start=0.0, r=1.0, fine=10, n=22):
    """The light in a wire: a skin a hair outside it, along its whole way; the picture lights only the middle of it as the lens sees it (hyperflash_set.trace),
    a thin core in the cable from wherever one looks. The same marks as a ribbon's; round: 1."""
    P = curve(points, fine)
    V, F = sweep(P, r, n)
    s = start + np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    return V, F, dict(along=np.repeat(s, n), across=np.zeros(len(V)), fade=np.ones(len(V)), round=np.ones(len(V)))


def way(name):
    """The current's way, piece by piece: its points (units)."""
    s, d = SHUNT, 0.34
    if name == "Trace in":
        return [on_board(4.5, 4.4, d), on_board(4.5, 9.0, d), on_board(4.5, s["w"], d), on_board(s["u0"] - LIFT, s["w"], d)]
    if name == "Trace strip":
        return [on_board(s["u0"] + s["block"], s["w"], s["strip_d"][1] + 0.12), on_board(s["u1"] - s["block"], s["w"], s["strip_d"][1] + 0.12)]
    if name == "Trace out":
        return [on_board(s["u1"] + LIFT, s["w"], d), on_board(54.4, s["w"], d), on_board(54.4, 18.8, d)]
    if name == "Trace exit":
        return [on_board(67.6, 9.2, d), on_board(67.6, 3.9, d), on_board(WIDE - 0.6, 3.9, d)]
    a, b, _ = wire_paths()
    if name in ("Trace a", "Trace b"):  # (from the can to the lamp's holder)
        return a if name == "Trace a" else b
    if name in ("Trace loom a", "Trace loom b"):
        return loom_paths()[name[-1] == "b"]
    return sense_paths()[name[-1] == "b"]


TRACES = ("Trace in", "Trace strip", "Trace out", "Trace exit", "Trace a", "Trace b", "Trace loom a", "Trace loom b", "Trace sense a", "Trace sense b")
HALF = {"Trace strip": 2.6}  # half a ribbon's width where it is not RIBBON
TIPS = {"Trace in": (1.7, 0.0), "Trace out": (0.0, 1.7), "Trace exit": (1.7, 0.6)}  # how far the light fades at an end that lies open on a pad
SKIN = 0.05  # units from a wire to the skin its light is drawn on


@functools.lru_cache(maxsize=None)
def traces() -> dict:
    """{name: (V, F, marks)}; the pieces follow one another: along runs on through the blocks and the relay."""
    out, s = {}, 0.0
    for name in ("Trace in", "Trace strip", "Trace out", "Trace exit"):
        out[name] = ribbon(rounded(way(name)), s, HALF.get(name, RIBBON), TIPS.get(name, (0.0, 0.0)))
        s = float(out[name][2]["along"][-1]) + (0.0 if name == "Trace in" else 9.5 if name == "Trace strip" else 12.0)
        s += 9.5 if name == "Trace in" else 0.0
    for name in ("Trace a", "Trace b", "Trace loom a", "Trace loom b"):
        out[name] = core(way(name), s - 6.0, WIRE_R + SKIN)
    for name in ("Trace sense a", "Trace sense b"):
        out[name] = core(way(name), 0.0, SENSE_R + SKIN, n=16)
    return out


def way_end(name) -> float:
    return float(traces()[name][2]["along"][-1])


# ---------------------------------------------------------------- the bench and what stands on the floor


def bench():
    """The workbench's plate (its top at z = 0)."""
    return box((-420.0, -150.0, -14.0), (420.0, 260.0, 0.0), 3.0)


def bench_frame():
    """Its legs and rails, down to the garage's floor."""
    out = [box((x - 10, y - 10, -368.0), (x + 10, y + 10, -14.0 - LIFT)) for x in (-390.0, 390.0) for y in (-120.0, 230.0)]
    out += [box((-400.0, -128.0, -40.0), (400.0, -112.0, -14.0 - LIFT)), box((-400.0, 222.0, -40.0), (400.0, 238.0, -14.0 - LIFT))]
    return join(*out)


# ---------------------------------------------------------------- the parts

DIAL = ("dial white", "dial black", "dial red")


@functools.lru_cache(maxsize=None)
def parts() -> dict:
    """name: (mesh, part, materials)."""
    P = {
        "Can": (can(), "housing", ("can", "sawn can", "can inside")), "Can front": (can_front(), "housing", ("can",)), "Can bosses": (can_bosses(), "housing", ("can",)), "Standoffs": (standoffs(), "board", ("brass",)),
        "Board": (board(), "board", ("board",)), "Board copper": (copper(), "board", ("tinned",)), "Board silk": (silk(), "board", ("silk",)),
        "Shunt strip": (shunt_strip(), "shunt", ("manganin", "sawn manganin")), "Shunt blocks": (shunt_blocks(), "shunt", ("bronze",)), "Shunt bolts": (shunt_bolts(), "shunt", ("bolt steel",)),
        "Sense leads": (sense_leads(), "sense_leads", ("lead", "tinned")),
        "Volt bar": (volt_bar(), "volt_bar", ("dial black", "instrument")), "Volt ticks": (volt_ticks(), "volt_bar", ("dial white",)), "Volt fill": (volt_fill(), "volt_bar", ("volt paint",)),
        "Comparator": (comparator(), "comparator", ("comparator", "bright alloy", "tinned", "instrument")), "Comparator lamp": (comparator_lamp(), "comparator", ("lamp",)),
        "Oscillator": (oscillator(), "oscillator", ("instrument", "dial black")), "Pulse face": (pulse_face(), "graphic", ("pulse",)), "Rate dial": (rate_dial(), "oscillator", ("dial white", "dial black")), "Rate needle": (rate_needle(), "oscillator", ("dial red",)),
        "Chip": (chip(), "chip", ("epoxy", "tinned")), "Capacitor": (capacitor(), "capacitor", ("sleeve", "bright alloy")),
        "Relay iron": (relay_iron(), "relay", ("relay iron",)), "Relay coil": (relay_coil(), "relay", ("copper", "epoxy")), "Contact post": (contact_post(), "relay", ("brass", "silver")), "Armature": (armature(), "armature", ("relay iron", "silver", "brass")),
        "Terminals": (terminals(), "terminals", ("brass",)), "Socket": (socket(), "socket", ("bakelite",)), "Lamp wires": (wires(), "wires", ("cable",)), "Loom": (loom(), "wires", ("cable",)), "Arrow wire": (arrow_wire(), "wires", ("cable",)),
        "Cluster": (cluster(), "cluster", ("cluster", "cluster rim", "gauge", "dial white")), "Cluster needle": (cluster_needle(), "cluster", ("dial red",)), "Arrow glyph": (arrow_glyph(), "cluster", ("arrow",)), "Arrow well": (arrow_well(), "cluster", ("arrow well",)), "Arrow lens": (arrow_lens(), "cluster", ("clear lens",)), "Cluster post": (cluster_post(), "cluster_post", ("black steel",)),
        "LED base": (led_base(), "led_bulb", ("nickel", "epoxy")), "LED board": (led_board(), "led_bulb", ("led board",)), "LED pads": (led_pads(), "led_bulb", ("solder", "epoxy")), "LED dies": (led_dies(), "led_bulb", ("led",)), "Clamp": (clamp(), "clamp", ("rail steel", "brass")), "Clamp rail": (clamp_rail(), "clamp_rail", ("rail steel",)),
        "Battery": (battery(), "battery", ("case", "case lid", "lead metal", "dial red")), "Fuse panel": (fuse_panel(), "panel", ("panel", "fuse a", "fuse b", "fuse c", "panel rib")),
        "Dial": (dial_case(), "dials", ("instrument",)), "Dial post": (dial_post(), "dials", ("black steel",)), "Dial arm": (dial_post(), "dials", ("black steel",)), "Dial foot": (dial_foot(), "dials", ("black steel",)),
        "Dial face": (amp_face(), "dials", DIAL), "Needle": (needle(), "dials", ("dial black",)),
        "Scale plate": (scale_plate(), "scale", ("dial black", "dial white", "instrument")), "Scale marker": (scale_marker(), "scale", ("volt paint",)), "Scale line": (scale_line(), "graphic", ("line",)), "Scale arm": (prop_post(), "scale", ("black steel",)), "Scale post": (prop_post(), "scale", ("black steel",)),
        "Reference line": (reference_line(), "graphic", ("line",)),
        "Car body": (car_hull(), "car", ("instrument",)), "Apron": (apron(), "apron", ("floor",)),
        "Bench": (bench(), "bench", ("bench",)), "Bench frame": (bench_frame(), "scenery", ("black steel",)),
    }
    for side in ("a", "b"):
        n = side.upper()
        P.update({f"Holder {n}": (holder(), f"holder_{side}", ("bakelite", "nickel")), f"Base {n}": (bulb_base(), f"bulb_{side}", ("nickel",)), f"Glass {n}": (envelope(), f"glass_{side}", ("amber glass",)), f"Mount {n}": (mount(), f"bulb_{side}", ("press", "nickel")),
                  f"Filament {n}": (filament(), f"bulb_{side}", ("filament",)), f"Reflector {n}": (reflector(), f"reflector_{side}", ("reflector", "black steel"))})
    for side in ("left", "right"):
        P[f"Filament {side}"] = (filament_half(side), "bulb_a", ("filament",))
    for name, (V, F, _) in traces().items():
        P[name] = ((V, F), "graphic", ("trace",))
    return {k: ((m if len(m) == 3 else plain(m)), part, mats) for k, (m, part, mats) in P.items()}


@functools.lru_cache(maxsize=None)
def verts(name) -> np.ndarray:
    """A part's own points in metres, as built."""
    return np.asarray(parts()[name][0][0], float) * K


def world(station, p=(0.0, 0.0, 0.0)) -> np.ndarray:
    """A point of a station (units) in the world (metres)."""
    return (np.asarray(STATIONS.get(station, (0.0, 0.0, 0.0)), float) + np.asarray(p, float)) * K


if __name__ == "__main__":
    for k, ((V, F, fm), part, mats) in parts().items():
        lo, hi = np.min(V, 0), np.max(V, 0)
        assert max(fm) < len(mats) or len(mats) == 1, (k, max(fm), mats)
        assert len(fm) == len(F), k
        print(f"{k:18s} {part:12s} {len(V):6d} v  x {lo[0]:7.1f} {hi[0]:7.1f}  y {lo[1]:7.1f} {hi[1]:7.1f}  z {lo[2]:7.1f} {hi[2]:7.1f}")
