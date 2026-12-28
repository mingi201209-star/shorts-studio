"""EP.79. The sawn-open synchronizer (hub, shift sleeve, brass blocker ring, steel intermediate ring, speed gear), its fork, a test rig, a plate
clutch and the dial as plain numpy meshes (no Blender).

Written in a small gearbox's own millimetres and built SCALE times as large (EP.76's convention), so that the lens keeps a whole part in
focus. The unit's frame: x along the shaft (hub and sleeve at -x, the gear at +x), z up. Every part that turns is WHOLE, so that it can turn;
the saw cut is the picture's: sync_set.section leaves out what stands in the near upper quarter (y < 0, z over the shaft), and thin fixed
caps close the round bodies there. The lower quarter stays, so that the teeth can be seen going round.
The proportions, 29 teeth, the ring's four degrees of play and the cone's slope are illustrative, not one maker's part."""

from __future__ import annotations

import functools
import math

import numpy as np

from benchmarks.muffler_drain.muffler_geom import box, grid, join, lathe, moved, prism, ring, rot, sweep
from benchmarks.turbocharger.turbo_geom import LIFT, hexagon, merge, mirrored, plain, shift, xprism

SCALE = 2.5
MM = 0.001
AXIS = 96.0  # the shaft's height over the bench
STATIONS = {"unit": (0.0, 0.0, AXIS), "rig": (460.0, 0.0, AXIS), "clutch": (920.0, 0.0, AXIS), "show": (1300.0, 0.0, 49.0)}  # (show: one ring by itself on two rollers, low enough to be whole)

TEETH, PITCH = 29, 360.0 / 29
INDEX = 4.0  # degrees the blocker ring is dragged round before its notches meet the struts
SHAFT_R = 12.0
ROOT, TIP = 41.3, 45.6  # the teeth outside the hub, the ring and the gear's dog ring: one pitch circle
S_TIP, S_ROOT, S_OUT = 41.6, 45.9, 57.0  # the sleeve's teeth inside, and its outside
HALF_RING, HALF_SLEEVE, HALF_HUB = 2.85, 2.85, 3.27  # half a tooth's width, degrees
ROOF = 1.25  # units along the shaft that a roof falls for one unit across
CONE = 0.22  # the friction cone: units of radius a unit along the shaft
CONE_X0, CONE_X1, CONE_R0 = -12.0, 4.0, 31.5
RING_OUT = 38.4
RING_TIP, RING_END = -5.6, 3.0  # the ring's roof tips, its back
DOG_TIP, DOG_END = 6.2, 14.0
SLEEVE_X, SLEEVE_LEN = -10.0, 32.0  # the sleeve's end in neutral, its length
HUB = (-40.0, -9.5)
GEAR = (17.0, 41.0)  # the gear wheel's faces
GEAR_ROOT, GEAR_TIP = 57.0, 64.0
BORE = 15.5  # the gear's, on its needle rollers
STRUT_HALF, STRUT_AT = 4.6, (0.0, 120.0, 240.0)
SLOT_R = 39.9
MID = 3.0  # how thick the intermediate ring is
GAP_IN = 1.27  # the air gap, 0.050 in, in the clutch's own millimetres
DIAL_R = 15.0


def cone_r(x):
    return CONE_R0 + CONE * (np.asarray(x, float) - CONE_X0)


def off(a, centre):
    """Degrees from a centre, -180..180."""
    return (np.asarray(a, float) - centre + 180.0) % 360.0 - 180.0


def tooth(a, phase=0.0):
    """How far (degrees) an angle stands from the nearest tooth's middle; a tooth's middle at phase."""
    return (np.asarray(a, float) - phase + PITCH / 2) % PITCH - PITCH / 2


def angles(phase, *halves, windows=(), step=1.25):
    """The angles a toothed ring is drawn at: an even step, both sides of every edge at +- a half width from each tooth's middle, the
    middles, and the edges of windows (centre, half)."""
    e = 0.012
    out = list(np.arange(0.0, 360.0, step))
    for i in range(TEETH):
        c = phase + i * PITCH
        out += [c] + [c + s * h + d for h in halves for s in (1, -1) for d in (e, -e)]
    for c, h in windows:
        out += [c + s * h + d for s in (1, -1) for d in (e, -e)]
    a = np.unique(np.round(np.asarray(out) % 360.0, 4))
    keep = np.concatenate([[True], np.diff(a) > 0.01])
    return a[keep]


def turned(a, loop_at):
    """A closed ring: loop_at(a) gives each point of its closed outline as (x, r), arrays over the angles a (degrees; 0 up, then back)."""
    q = np.radians(a)
    P = np.stack([np.stack([np.broadcast_to(x, a.shape), r * np.sin(q), r * np.cos(q)], -1) for x, r in loop_at], 1)
    V, F = grid(P, close_u=True, close_v=True)
    return V, F


def caps(loop):
    """The sawn faces of a round body: its outline as thin fixed plates just behind the two cuts (up: y = 0; in front: z = 0)."""
    P = np.asarray(loop, float)
    V, F = prism([(x, r) for x, r in P], 0.02, 0.30)
    up = V[:, [0, 2, 1]], [tuple(f)[::-1] for f in F]
    flat = np.stack([V[:, 0], -V[:, 1], -V[:, 2]], 1), F
    return join(up, flat)


# ---------------------------------------------------------------- the unit


def hub_loop(rim):
    a, b = HUB
    return [(a, 38.9), (a, rim), (b, rim), (b, 38.9), (-19.0, 38.9), (-19.0, 19.0), (-15.5, 17.5), (-15.5, SHAFT_R + LIFT), (-34.5, SHAFT_R + LIFT), (-34.5, 17.5), (-31.0, 19.0), (-31.0, 38.9)]


def hub():
    """Splined on the shaft: a web, a rim with teeth outside (between the sleeve's), three slots for the struts."""
    win = [(c, STRUT_HALF + 0.12) for c in STRUT_AT]
    a = angles(PITCH / 2, HALF_HUB, windows=win)
    r = np.where(np.abs(tooth(a, PITCH / 2)) < HALF_HUB, TIP, ROOT)
    for c, h in win:
        r = np.where(np.abs(off(a, c)) < h, SLOT_R, r)
    return turned(a, [(np.full(a.shape, x), np.where(q == -1, r, q).astype(float)) for x, q in hub_loop(-1)])


def hub_cap():
    return caps(hub_loop(SLOT_R))


def struts():
    """Three sprung keys in the hub's slots, each with the bump the sleeve pushes, and the ring spring that holds them out."""
    out = []
    h = math.radians(STRUT_HALF)
    for c in STRUT_AT:
        q = np.linspace(-h, h, 7)
        lo, hi = SLOT_R + LIFT, 41.5
        P = [[(x, r * math.sin(p), r * math.cos(p)) for p, r in [(p, hi) for p in q] + [(p, lo) for p in q[::-1]]] for x in (STRUT_X[0], STRUT_X[1])]
        V, F = grid(np.array(P), close_v=True)
        m = len(P[0])
        out.append(moved((V, F + [tuple(range(m))[::-1], tuple(m + i for i in range(m))]), R=rot("x", -math.radians(c))))
    return join(*out)


STRUT_X = (-39.0, -2.0 - LIFT)


def strut_spring():
    """The snap ring under the hub's rim: it lies in the rim's bore against the web's side."""
    return ring([(37.1, -20.0 + 1.2), (38.88, -20.0 + 1.2), (38.88, -20.0 + 2.9), (37.1, -20.0 + 2.9)], 180, "x")


def grooves(x0, x1, pitch, depth, over, r_at):
    """The thread turned in the ring's bore: a fine row of sharp crests on the cone, from x1 back to x0."""
    n = int(round((x1 - x0) / pitch))
    out = []
    for i in range(n):
        a = x1 - (x1 - x0) * i / n
        b = x1 - (x1 - x0) * (i + 1) / n
        w = a - b
        out += [(a, r_at(a) + over), (a - 0.34 * w, r_at(a - 0.34 * w) + over), (a - 0.60 * w, r_at(a - 0.60 * w) + over + depth), (a - 0.80 * w, r_at(a - 0.80 * w) + over + depth)]
    return out + [(x0, r_at(x0) + over)]


RING_X = (-13.0, RING_END)
NOTCH_HALF = STRUT_HALF + INDEX + 0.03


def ring_loop(over, flange, front):
    """The blocker ring's outline: bore with its thread, the thin nose, the toothed flange (its radius and its front face vary round it)."""
    a, b = RING_X
    bore = grooves(a, b, 1.3, 0.62, over, cone_r)
    return [*bore, (a, RING_OUT), (front, RING_OUT), (front, flange), (b, flange)]


BLUNT = 1.1  # units the roofs of the ring's teeth are ground back when it is worn out: a flat where each had its ridge


def blocker_ring(double=False, worn=0.0):
    """Brass, forged and turned: the friction cone in its bore, 29 roof-cut teeth that face the sleeve, three notches for the struts.
    double: bored out for the intermediate ring to go inside. worn: how far (0..1) the roofs' ridges are ground off."""
    win = [(c, NOTCH_HALF) for c in STRUT_AT]
    flat = math.degrees(BLUNT / ROOF / TIP)  # half the flat a ridge is ground to, degrees: its two edges are drawn in the mesh
    a = np.unique(np.concatenate([angles(PITCH / 2, HALF_RING, windows=win), *[(PITCH / 2 + i * PITCH + s * flat) % 360.0 * np.ones(1) for i in range(TEETH) for s in (1, -1)]]).round(4))
    a = a[np.concatenate([[True], np.diff(a) > 0.01])]
    d = np.abs(tooth(a, PITCH / 2))
    on = d < HALF_RING
    notch = np.any([np.abs(off(a, c)) < h for c, h in win], 0)
    flange = np.where(notch, RING_OUT + 0.02, np.where(on, TIP, ROOT))
    front = np.where(notch, -2.0, np.where(on, RING_TIP + np.maximum(ROOF * np.radians(d) * TIP, BLUNT * worn), RING_TIP + ROOF * math.radians(HALF_RING) * TIP + 0.2))
    over = LIFT + (MID + LIFT if double else 0.0)
    loop = ring_loop(over, -1.0, None)
    n = len(loop)
    pts = []
    for i, (x, r) in enumerate(loop):
        X = front if x is None else np.full(a.shape, x)
        Rr = flange if r == -1.0 else np.full(a.shape, r)
        if i == n - 1:
            Rr = np.where(notch, RING_OUT + 2.4, flange)  # (behind a notch the flange still closes the ring)
        pts.append((X, Rr))
    # the notch: its floor stands across the flange at x = -2
    pts[n - 2] = (front, np.where(notch, RING_OUT + 2.4, flange))
    return turned(a, pts)


def blocker_cap(double=False):
    over = LIFT + (MID + LIFT if double else 0.0)
    return caps(ring_loop(over, RING_OUT + 2.4, -2.0))


def sleeve_loop(inner):
    a, b = SLEEVE_X - SLEEVE_LEN, SLEEVE_X
    m = (a + b) / 2
    g = GROOVE
    return [(b - 2.4, S_OUT), (m + g + 0.6, S_OUT), (m + g, S_OUT - 0.6), (m + g, S_OUT - 5.0), (m - g, S_OUT - 5.0), (m - g, S_OUT - 0.6), (m - g - 0.6, S_OUT), (a + 2.4, S_OUT), (a, S_OUT - 2.4), (a, S_ROOT), *inner, (b, S_ROOT), (b, S_OUT - 2.4)]


GROOVE = 5.0  # half the fork groove's width
SLEEVE_MID = SLEEVE_X - SLEEVE_LEN / 2
MISSING = [i for i in range(TEETH) if any(abs(float(off(i * PITCH, c))) < STRUT_HALF + HALF_SLEEVE + 0.2 for c in STRUT_AT)]


def shift_sleeve():
    """Hardened steel: teeth inside with a roof at both ends, a groove outside for the fork. No tooth runs over a strut."""
    a = angles(0.0, HALF_SLEEVE)
    d = np.abs(tooth(a))
    which = np.round(a / PITCH).astype(int) % TEETH
    on = (d < HALF_SLEEVE) & ~np.isin(which, MISSING)
    x0, x1 = SLEEVE_X - SLEEVE_LEN, SLEEVE_X
    fall = ROOF * np.radians(d) * TIP
    r = np.where(on, S_TIP, S_ROOT - 0.01)
    lo, hi = np.where(on, x0 + fall, x0 + 3.2), np.where(on, x1 - fall, x1 - 3.2)
    inner = [(lo, np.full(a.shape, S_ROOT)), (lo, r), (hi, r), (hi, np.full(a.shape, S_ROOT))]
    outer = [(np.full(a.shape, x), np.full(a.shape, q)) for x, q in sleeve_loop([])]
    k = next(i for i, (x, q) in enumerate(sleeve_loop([])) if q == S_ROOT)
    return turned(a, outer[:k] + [(np.full(a.shape, x0) + 0.0, np.full(a.shape, S_ROOT))] + inner + outer[k + 1:])


def window_teeth():
    """The sleeve's teeth where its wall is left out in front (sync_sim.WALL): their sawn tops, a thin plate on each, roofs and all."""
    out, h = [], math.radians(HALF_SLEEVE - 0.03)
    x0, x1 = SLEEVE_X - SLEEVE_LEN, SLEEVE_X
    fall = ROOF * h * TIP
    for i in (i for i in range(TEETH) if i not in MISSING):
        q0 = math.radians(i * PITCH)
        rim = [(x0 + fall + 0.03, -h), (x0 + 0.03, 0.0), (x0 + fall + 0.03, h), (x1 - fall - 0.03, h), (x1 - 0.03, 0.0), (x1 - fall - 0.03, -h)]
        V = np.array([(x, r * math.sin(q0 + q), r * math.cos(q0 + q)) for r in (S_ROOT - 0.30, S_ROOT - 0.06) for x, q in rim])
        out.append((V, [tuple(range(6))[::-1], tuple(range(6, 12))] + [(k, (k + 1) % 6, 6 + (k + 1) % 6, 6 + k) for k in range(6)]))
    return join(*out)


def sleeve_cap():
    return caps(sleeve_loop([]))


WINDOW_LOW = 34.0  # how far below the shaft's middle the window in the sleeve's wall reaches


def window_sill():
    """Where that window ends below: the wall sawn level, a thin fixed plate as the other sections have."""
    return prism([(x, -math.sqrt(r * r - WINDOW_LOW**2)) for x, r in sleeve_loop([])], -WINDOW_LOW - 0.30, -WINDOW_LOW - 0.02)


def gear_loop(dog, front, tip, pocket=0.03):
    x0, x1 = GEAR
    cone = [(CONE_X0, BORE), (CONE_X0, CONE_R0 - 0.5), (CONE_X0 + 0.5, float(cone_r(CONE_X0 + 0.5))), (CONE_X1, float(cone_r(CONE_X1)))]
    return [*cone, (5.0, 35.6), (5.0 + pocket, 35.7), (5.0 + pocket, 38.3), (5.0, 38.4), (5.0, 40.6), (front, 40.6), (front, dog), (DOG_END, dog), (DOG_END, 39.0), (x0 + 5.0, 37.0), (x0 + 5.0, 49.0), (x0, 51.0), (x0, tip), (x1, tip), (x1, 51.0), (x1 - 6.0, 49.0), (x1 - 6.0, 26.0), (x1, 24.0), (x1, BORE)]


SLOTS = tuple(60.0 + 120.0 * k for k in range(3))  # the gear's three slots, for the intermediate ring's tabs
TAB_HALF = 7.0


def speed_gear():
    """The gear that is picked: 29 spur teeth, its ground friction cone, the roof-cut dog teeth between them, three slots for the tabs."""
    win = [(c, TAB_HALF + 0.12) for c in SLOTS]
    a = angles(PITCH / 2, HALF_RING, windows=win)
    a = np.unique(np.concatenate([a, *[(PITCH / 2 + i * PITCH + s * h) % 360.0 * np.ones(1) for i in range(TEETH) for s in (1, -1) for h in (1.5, 3.3)]]).round(4))
    a = a[np.concatenate([[True], np.diff(a) > 0.01])]
    d = np.abs(tooth(a, PITCH / 2))
    on = d < HALF_RING
    dog = np.where(on, TIP, ROOT)
    fall = ROOF * math.radians(HALF_RING) * TIP + 0.1
    front = np.where(on, DOG_TIP + ROOF * np.radians(d) * TIP, DOG_TIP + fall)
    tip = np.interp(d, [0.0, 1.5, 3.3, 6.3], [GEAR_TIP, GEAR_TIP, GEAR_ROOT, GEAR_ROOT])
    pocket = np.where(np.any([np.abs(off(a, c)) < h for c, h in win], 0), 7.5, 0.03)
    marks = dict(dog=-1.0, front=-2.0, tip=-3.0, pocket=-4.0)
    pts = []
    for x, r in gear_loop(marks["dog"], marks["front"], marks["tip"], 0.0):
        X = front if x == -2.0 else np.full(a.shape, x)
        Q = dog if r == -1.0 else tip if r == -3.0 else np.full(a.shape, r)
        if (x, r) in ((5.0, 35.7), (5.0, 38.3)):
            X = 5.0 + pocket
        pts.append((X, Q))
    wheel = turned(a, pts)
    # raised collars round its web's holes: they show it turning
    x = GEAR[1] - 6.0
    collar = ring([(3.2, x - 0.6), (5.2, x - 0.6), (5.2, x + 2.2), (3.2, x + 2.2)], 28, "x")
    return join(wheel, *[moved(collar, (0, 37.5 * math.sin(q), 37.5 * math.cos(q))) for q in np.radians(np.arange(6) * 60.0 + 30.0)])


def gear_cap():
    """The slot stands open in it all the way round: a tab of the intermediate ring that turns through the cut would pass through metal else."""
    return caps(gear_loop(ROOT, DOG_TIP + ROOF * math.radians(HALF_RING) * TIP + 0.1, GEAR_ROOT, 7.5))


MARK_HIGH, MARK_PEN, MARK_AT = 12.0, 2.1, (22.5, 27.0)  # the letters on the gear's sawn face: how high, how wide a stroke is, and where their middle is (x, z)


def gear_mark():
    """Which gear this is, "1ST", engraved in its sawn face and filled with black: three drawn outlines, no font. The fill stands 0.04 proud of
    the face, so that the two never lie in one plane. It does not turn (the cut face does not either), and only the shot that speaks of low
    gears shows it (sync_timeline: engraved)."""
    h, w = MARK_HIGH, MARK_PEN
    one = [(w, 0.0), (2 * w, 0.0), (2 * w, h), (1.25 * w, h), (0.0, h - 2.6), (0.0, h - 5.1), (w, h - 3.1)]
    # an S is two bows that run into each other: its middle line, then half a stroke to either side of it
    wide, r = 7.2, (h - w) / 4
    q = (wide - w) / 2
    upper, lower = np.radians(np.linspace(18.0, 270.0, 22)), np.radians(np.linspace(90.0, -162.0, 22))[1:]
    line = np.array([(wide / 2 + q * math.cos(a), h - w / 2 - r + r * math.sin(a)) for a in upper] + [(wide / 2 + q * math.cos(a), w / 2 + r + r * math.sin(a)) for a in lower])
    along = np.gradient(line, axis=0)
    side = np.stack([-along[:, 1], along[:, 0]], 1) / np.linalg.norm(along, axis=1)[:, None] * w / 2
    ess = [*(line - side), *(line + side)[::-1]]
    tee = [(0.0, h - w), (3.7 - w / 2, h - w), (3.7 - w / 2, 0.0), (3.7 + w / 2, 0.0), (3.7 + w / 2, h - w), (7.4, h - w), (7.4, h), (0.0, h)]
    out, x = [], 0.0
    for outline, wide in ((one, 2 * w), (ess, 7.2), (tee, 7.4)):
        out.append([(x + a, b) for a, b in outline])
        x += wide + 1.8
    left, low = MARK_AT[0] - (x - 1.8) / 2, MARK_AT[1] - h / 2
    return join(*[xprism([(left + a, low + b) for a, b in o], -0.02, 0.05) for o in out])


def cone_skin():
    """The cone's own ground face: a skin 0.06 thick let into the gear, so that its temper colour is its own."""
    x = np.linspace(CONE_X0 + 0.6, CONE_X1 - 0.1, 14)
    loop = [(q, float(cone_r(q)) + 0.008) for q in x] + [(q, float(cone_r(q)) - 0.05) for q in x[::-1]]
    return turned(np.arange(0.0, 360.0, 1.0), [(np.full(360, a), np.full(360, r)) for a, r in loop])


def needles():
    """Needle rollers between the shaft and the gear's bore, in two rows."""
    r = (BORE - SHAFT_R) / 2 - LIFT
    c = (BORE + SHAFT_R) / 2
    out = []
    for x0, x1 in ((-9.0, 10.0), (14.0, 36.0)):
        roll = lathe([(0.0, x0), (r - 0.3, x0), (r, x0 + 0.3), (r, x1 - 0.3), (r - 0.3, x1), (0.0, x1)], 24, "x")
        out += [moved(roll, (0, c * math.sin(q), c * math.cos(q))) for q in np.radians(np.arange(18) * 20.0)]
    return join(*out)


def intermediate_ring():
    """Thin hardened strip steel, a cone inside and outside, three finger tabs that reach into the gear's slots."""
    win = [(c, TAB_HALF) for c in SLOTS]
    e = 0.012
    a = np.unique(np.round(np.concatenate([np.arange(0, 360, 1.0), *[[(c + s * h + d) % 360 for s in (1, -1) for d in (e, -e)] for c, h in win]]), 4))
    tab = np.any([np.abs(off(a, c)) < h for c, h in win], 0)
    f = lambda v: np.full(a.shape, float(v))  # noqa: E731
    x0, x1 = -11.4, 3.6
    r0, r1 = float(cone_r(x0)) + LIFT, float(cone_r(x1)) + LIFT
    long = np.where(tab, 12.0, x1 + 0.03)
    return turned(a, [(f(x0), f(r0)), (f(x1 - 0.6), f(cone_r(x1 - 0.6) + LIFT)), (f(x1), f(r1 + 0.7)), (long, f(35.75)), (long, f(38.15)), (f(x1), f(r1 + MID - 0.1)), (f(x1 - 0.6), f(cone_r(x1 - 0.6) + MID + LIFT)), (f(x0), f(r0 + MID))])


def intermediate_cap():
    x0, x1 = -11.4, 3.6
    return caps([(x0, cone_r(x0) + LIFT + 0.02), (x1, cone_r(x1) + LIFT + 0.02), (x1, cone_r(x1) + MID - 0.02), (x0, cone_r(x0) + MID - 0.02)])


def shaft(x0=-94.0, x1=84.0, keyed=True):
    """Whole, uncut: spline grooves at its near end and a keyway at its far end show how fast it turns."""
    body = lathe([(0.0, x0), (SHAFT_R - 0.8, x0), (SHAFT_R, x0 + 0.8), (SHAFT_R, x1 - 0.8), (SHAFT_R - 0.8, x1), (0.0, x1)], 180, "x")
    keys = [(x0 + 3.0, x0 + 9.0), (x1 - 14.0, x1 - 5.0)] if keyed else []
    key = [moved(box((a, -1.7, SHAFT_R - 0.5), (b, 1.7, SHAFT_R + 1.5)), R=rot("x", 2 * math.pi * k / 6)) for a, b in keys for k in range(6)]
    return join(body, *key)


def pedestal(x0, x1, bore, r, wide=26.0):
    """A bearing block on a foot: round its bore, down to the bench."""
    block = ring([(bore, x0), (r, x0), (r, x1), (bore, x1)], 180, "x")
    column = box((x0 + 0.6, -wide / 2, -AXIS + 5.0), (x1 - 0.6, wide / 2, -bore - 1.2))
    foot = box((x0 - 9.0, -wide / 2 - 10.0, -AXIS + LIFT), (x1 + 9.0, wide / 2 + 10.0, -AXIS + 5.4), 4.0)
    return join(block, column, foot)


def unit_stand():
    b = SHAFT_R + LIFT
    return join(pedestal(-82.0, -70.0, b, 21.0), pedestal(54.0, 66.0, b, 21.0))


# ---------------------------------------------------------------- the fork: a rail, an arm, a shoe in the sleeve's groove; no hand


RAIL_Y, RAIL_Z, RAIL_R = 75.0, 40.0, 5.5
FORK_FROM, FORK_TO = 6.0, 112.0  # the shoe's reach round the back of the sleeve, degrees from straight up
PUSH = 5.0  # units the ram drives the rail on while the ring holds the sleeve: the fork's arm bends by as much
ARM = (S_OUT + 2.6, math.hypot(RAIL_Y, RAIL_Z) - 11.0)  # the arm's length: from inside the shoe to the rail's clamp, by their distance from the shaft


def _outward(mesh, x=0.0):
    """A mesh built with z along the way out from the shaft to the rail and y across it, turned to stand there."""
    V, away = np.asarray(mesh[0], float), math.hypot(RAIL_Y, RAIL_Z)
    b, c = RAIL_Y / away, RAIL_Z / away
    return np.stack([V[:, 0] + x, V[:, 1] * c + V[:, 2] * b, V[:, 2] * c - V[:, 1] * b], 1), mesh[1]


def fork(bend=0.0):
    """In the sleeve's own frame along x (its middle at SLEEVE_MID): the shoe that lies in the groove and the arm up to the rail's clamp.
    bend: how far (units) the rail stands ahead of the shoe; the arm is held at both its ends and takes the bow between them."""
    m = SLEEVE_MID
    w = GROOVE - LIFT
    q = np.radians(np.linspace(FORK_FROM, FORK_TO, 60))
    lo, hi = S_OUT - 5.0 + LIFT, S_OUT + 4.6
    P = [[(x, r * math.sin(p), r * math.cos(p)) for x, r in ((m - w, lo), (m + w, lo), (m + w, hi), (m - w, hi))] for p in q]
    V, F = grid(np.array(P), close_v=True)
    n = 4 * (len(q) - 1)
    shoe = V, F + [(3, 2, 1, 0), (n, n + 1, n + 2, n + 3)]
    r0, r1 = ARM[0], ARM[1] - LIFT
    rows = []
    for u in np.linspace(0.0, 1.0, 22):
        x, half, wide, r = m + bend * u * u * (3 - 2 * u), 2.3, 13.0 - 5.0 * math.sin(math.pi * min(u, 0.5)), r0 + (r1 - r0) * u
        rows.append([(x - half, -wide, r), (x + half, -wide, r), (x + half, wide, r), (x - half, wide, r)])
    V, F = grid(np.array(rows), close_v=True)
    k = 4 * (len(rows) - 1)
    return join(shoe, _outward((V, F + [(3, 2, 1, 0), (k, k + 1, k + 2, k + 3)])))


def fork_rail():
    """What the ram drives: the rail, the clamp on it that the arm is bolted to, and the clamp's screws."""
    m = SLEEVE_MID
    at = (0, RAIL_Y, RAIL_Z)
    boss = moved(ring([(RAIL_R - 0.4, m - 8.0), (RAIL_R + 3.6, m - 8.0), (RAIL_R + 4.4, m - 7.2), (RAIL_R + 4.4, m + 7.2), (RAIL_R + 3.6, m + 8.0), (RAIL_R - 0.4, m + 8.0)], 60, "x"), at)
    pad = _outward(box((-5.0, -8.4, ARM[1]), (5.0, 8.4, math.hypot(RAIL_Y, RAIL_Z) - RAIL_R - 1.0), 0.0), m)
    rail = moved(lathe([(0.0, m - 58.0), (RAIL_R - 0.6, m - 58.0), (RAIL_R, m - 57.4), (RAIL_R, m + 21.4), (RAIL_R - 0.6, m + 22.0), (0.0, m + 22.0)], 60, "x"), at)
    rings = [moved(ring([(RAIL_R - 0.3, x), (RAIL_R + 0.55, x), (RAIL_R + 0.55, x + 1.0), (RAIL_R - 0.3, x + 1.0)], 60, "x"), at) for x in (m - 14.0, m - 11.6)]
    screws = [moved(hexagon(2.4, 2.4, "z"), (m + x, RAIL_Y, RAIL_Z + RAIL_R + 4.2)) for x in (-4.0, 4.0)]
    return merge(boss, pad, plain(rail, 1), *[plain(k, 1) for k in (*rings, *screws)])


def actuator():
    """The block that pushes the rail: a ram's cylinder on its own post behind the hub."""
    m = SLEEVE_MID
    x0, x1 = m - 50.0, m - 24.0
    case = moved(ring([(RAIL_R + LIFT, x0), (13.0, x0), (14.0, x0 + 1.0), (14.0, x1 - 1.0), (13.0, x1), (RAIL_R + LIFT, x1)], 96, "x"), (0, RAIL_Y, RAIL_Z))
    ribs = [moved(ring([(13.6, x), (15.6, x), (15.6, x + 2.0), (13.6, x + 2.0)], 64, "x"), (0, RAIL_Y, RAIL_Z)) for x in (x0 + 5.0, x0 + 11.0, x0 + 17.0)]
    post = box((x0 + 4.0, RAIL_Y - 8.0, -AXIS + 5.0), (x1 - 4.0, RAIL_Y + 8.0, RAIL_Z - 8.0))
    foot = box((x0 - 4.0, RAIL_Y - 13.0, -AXIS + LIFT), (x1 + 4.0, RAIL_Y + 13.0, -AXIS + 5.4), 4.0)
    return join(case, *ribs, post, foot)


# ---------------------------------------------------------------- the test rig: the same unit between a motor and a heavy disc


DISC_R, DISC_X = 60.0, (80.0, 118.0)
PLATES, PLATE_T5 = 5, 4.6  # the heavier test's inertia: five plates on the rig's shaft, each so thick
PLATE_STEP = (DISC_X[1] - DISC_X[0] - PLATE_T5) / (PLATES - 1)
SMALL_R, SMALL_T = DISC_R, PLATES * PLATE_T5 * 0.17 / 0.90  # the smaller test's: one plate of the same radius (inertia goes as radius^4 x thickness: 0.9 to 0.17)


def rig_output():
    """The stub shaft bolted to the gear's back, and the inertia plates on it, spaced and bolted through: they turn with the gear."""
    x = GEAR[1] + LIFT
    flange = lathe([(0.0, x + 3.0), (0.0, x + 3.0), (SHAFT_R + 1.5, x + 3.0), (SHAFT_R + 1.5, x), (24.0, x), (24.0, x + 6.0), (14.0, x + 8.0), (14.0, DISC_X[1] + 21.0), (0.0, DISC_X[1] + 21.0)][1:], 180, "x")
    a, b = DISC_X
    r = DISC_R
    loop = [(13.8, a - 3.0), (20.0, a - 3.0)]
    for i in range(PLATES):  # (one body: each plate up to its rim, the spacer down between two)
        c, d = a + i * PLATE_STEP, a + i * PLATE_STEP + PLATE_T5
        loop += [(20.0, c), (r - 0.9, c), (r, c + 0.9), (r, d - 0.9), (r - 0.9, d), (20.0, d)]
    stack = ring([*loop, (20.0, b + 3.0), (13.8, b + 3.0)], 180, "x")
    at = [(44.0 * math.sin(q), 44.0 * math.cos(q)) for q in np.radians(np.arange(6) * 60.0 + 30.0)]
    heads = [moved(hexagon(3.4, 3.0), (b + LIFT if s > 0 else a - 3.0 - LIFT, *q)) for q in at for s in (1, -1)]
    rods = [moved(lathe([(0.0, a + PLATE_T5 + i * PLATE_STEP - 0.3), (2.0, a + PLATE_T5 + i * PLATE_STEP - 0.3), (2.0, a + (i + 1) * PLATE_STEP + 0.3), (0.0, a + (i + 1) * PLATE_STEP + 0.3)], 24, "x"), (0, *q)) for q in at for i in range(PLATES - 1)]
    return join(flange, stack, *heads, *rods)


def disc_marks():
    """A dark painted stripe on the stack's two outer faces and across every plate's rim: how fast it turns."""
    a, b = DISC_X
    out = []
    for q in (0.0, 180.0):
        out += [moved(box((b + 0.012, -3.0, 22.0), (b + 0.10, 3.0, DISC_R - 2.0)), R=rot("x", math.radians(q))), moved(box((a - 0.10, -3.0, 22.0), (a - 0.012, 3.0, DISC_R - 2.0)), R=rot("x", math.radians(q)))]
        out += [moved(box((c + 1.1, -3.0, DISC_R - 0.09), (c + PLATE_T5 - 1.1, 3.0, DISC_R + 0.10)), R=rot("x", math.radians(q))) for c in (a + i * PLATE_STEP for i in range(PLATES))]
    return join(*out)


def motor(x0, x1):
    """An electric motor's can on its cradle: cooling ribs, end bells, a terminal box."""
    r = 27.0
    can = ring([(SHAFT_R + LIFT, x0), (r - 5.0, x0), (r, x0 + 4.0), (r, x1 - 4.0), (r - 5.0, x1), (SHAFT_R + LIFT, x1)], 180, "x")
    ribs = [moved(box((x0 + 7.0, -0.9, r - 0.5), (x1 - 7.0, 0.9, r + 3.2)), R=rot("x", 2 * math.pi * k / 24)) for k in range(24) if not 8 <= k <= 16]
    lid = box((x0 + 14.0, -9.0, r - 1.0), (x1 - 14.0, 9.0, r + 11.0), 2.0)
    foot = [box((x0 + 5.0, -24.0, -AXIS + 5.0), (x1 - 5.0, 24.0, -r + 6.0)), box((x0 - 2.0, -32.0, -AXIS + LIFT), (x1 + 2.0, 32.0, -AXIS + 5.4), 4.0)]
    return join(can, *ribs, lid, *foot)


def rig_frame():
    """The output shaft's two bearing blocks."""
    b = 14.0 + LIFT
    return join(pedestal(56.0, 70.0, b, 23.0, 30.0), pedestal(125.0, 136.0, b, 23.0, 30.0))


def small_disc():
    """The smaller test's disc by itself: one plate beside the five, as large round, on a peg of its own stand."""
    r, t = SMALL_R, SMALL_T / 2
    plate = lathe([(0.0, -t), (r - 0.9, -t), (r, -t + 0.9), (r, t - 0.9), (r - 0.9, t), (0.0, t)], 180, "x")
    hub = lathe([(0.0, t - 0.2), (13.0, t - 0.2), (13.0, t + 4.0), (0.0, t + 4.0)], 60, "x")
    return join(plate, hub)


def small_stand():
    """A cradle under the small disc's rim: it does not turn."""
    r = SMALL_R + LIFT
    q = np.radians(np.linspace(160.0, 200.0, 30))
    out = [(r * math.sin(p), r * math.cos(p)) for p in q] + [((r + 5.0) * math.sin(p), (r + 5.0) * math.cos(p)) for p in q[::-1]]
    V, F = prism(out, -7.0, 7.0)
    saddle = V[:, [2, 0, 1]], F
    return join(saddle, box((-6.0, -11.0, SMALL_FOOT + 5.0), (6.0, 11.0, -r - 2.5)), box((-16.0, -28.0, SMALL_FOOT + LIFT), (16.0, 28.0, SMALL_FOOT + 5.4), 4.0))


SMALL_AT = (72.0, -128.0, -23.0)  # where the small disc stands in the rig (beside the five, toward the lens)
SMALL_FOOT = -AXIS - SMALL_AT[2]


# ---------------------------------------------------------------- the plate clutch (its own millimetres too; every turning part whole)


FLY_R = 62.0
LINING = (36.0, 56.0)
DISC_T = 5.0  # the friction disc's thickness over both linings
PLATE_T = 9.0
LEVER = (30.0, 57.0)  # radii: the fingers' tips (near the shaft) and their heel on the plate; the cover's pivot between
PIVOT_R = 51.0
SPRING_SLOPE = (0.62, 0.62 - GAP_IN / (57.0 - 51.0))  # closed, released: how steeply the diaphragm spring's cone stands


def flywheel():
    """Cast iron, its working face at x = 0; the engine's crank end behind it."""
    disc = lathe([(0.0, -16.0), (FLY_R - 1.0, -16.0), (FLY_R, -15.0), (FLY_R, -1.0), (FLY_R - 1.0, 0.0), (30.0, 0.0), (28.0, -3.0), (0.0, -3.0)], 180, "x")
    ringgear = [moved(box((-14.0, -1.4, FLY_R - 0.4), (-6.0, 1.4, FLY_R + 3.4)), R=rot("x", 2 * math.pi * k / 60)) for k in range(60)]
    crank = lathe([(0.0, -52.0), (15.0, -52.0), (15.0, -22.0), (26.0, -22.0), (26.0, -15.98), (0.0, -15.98)], 180, "x")
    heads = [moved(hexagon(2.8, 2.6), (-24.6, 21.0 * math.sin(q), 21.0 * math.cos(q))) for q in np.radians(np.arange(8) * 45.0)]
    return join(disc, *ringgear, crank, *heads)


def flywheel_cap():
    return caps([(-15.96, 0.6), (-15.96, FLY_R - 0.6), (-0.04, FLY_R - 1.2), (-0.04, 30.2), (-3.04, 28.2), (-3.04, 0.6)])


def windowed(r0, ra, rb, r1, x0, x1, count, half, at):
    """A flat ring with windows through it, each half degrees to either side of its middle, from ra out to rb."""
    q, hole = [], []
    for m in at + 360.0 / count * np.arange(count):
        q += [*np.linspace(m - half, m + half, 8, endpoint=False), *np.linspace(m + half, m + 360.0 / count - half, 24, endpoint=False)]
        hole += [True] * 8 + [False] * 24
    n = len(q)
    V = [(x, r * math.sin(a), r * math.cos(a)) for x in (x0, x1) for a in np.radians(q) for r in (r0, ra, rb, r1)]
    v = lambda back, i, j: (back * n + i % n) * 4 + j  # noqa: E731
    F = []
    for i in range(n):
        for j in (0, 1, 2):
            if j != 1 or not hole[i]:
                F += [(v(0, i, j), v(0, i, j + 1), v(0, i + 1, j + 1), v(0, i + 1, j)), (v(1, i, j), v(1, i + 1, j), v(1, i + 1, j + 1), v(1, i, j + 1))]
        F += [(v(0, i, j), v(1, i, j), v(1, i + 1, j), v(0, i + 1, j)) for j in ((1, 3) if hole[i] else (3,))]
        F += [(v(0, i, j), v(0, i + 1, j), v(1, i + 1, j), v(1, i, j)) for j in ((0, 2) if hole[i] else (0,))]
        if hole[i] and not hole[i - 1]:
            F.append((v(0, i, 1), v(0, i, 2), v(1, i, 2), v(1, i, 1)))
        if hole[i - 1] and not hole[i]:
            F.append((v(0, i, 1), v(1, i, 1), v(1, i, 2), v(0, i, 2)))
    return np.array(V, float), F


DAMPERS = (24.2, 29.8, 10.5)  # the damper springs' windows in the disc's plate: inner and outer radius, half their width in degrees
DAMPER_AT = 10.3  # degrees round: where the disc comes to rest in F3, the saw goes between two of them


def damper_spring():
    """One coil of wire along y at the top of the disc, filling its window."""
    t = np.linspace(0.0, 1.0, 5 * 16 + 9)
    q = 2 * math.pi * 5.5 * t
    return sweep(np.stack([DISC_T / 2 + 1.95 * np.cos(q), 3.8 * (2 * t - 1), 27.0 + 1.95 * np.sin(q)], 1), 0.6, 10)


def friction_disc():
    """Two rings of friction on a steel plate, six damper springs in its windows, a splined hub. Its face at x = 0 toward the flywheel."""
    t = DISC_T
    lin = [ring([(LINING[0], a), (LINING[1], a), (LINING[1], b), (LINING[0], b)], 180, "x") for a, b in ((0.0, 2.0), (t - 2.0, t))]
    plate = windowed(17.0, *DAMPERS[:2], LINING[1] - 0.8, 2.0 + LIFT, t - 2.0 - LIFT, 6, DAMPERS[2], DAMPER_AT)
    hub = ring([(SHAFT_R + LIFT, -2.4), (19.0, -2.4), (19.0, t + 5.0), (SHAFT_R + LIFT, t + 5.0)], 180, "x")
    damp = [moved(damper_spring(), R=rot("x", -math.radians(DAMPER_AT + 60.0 * k))) for k in range(6)]
    slots = [moved(box((t - 0.02, -0.55, LINING[0] + 0.6), (t + 0.012, 0.55, LINING[1] - 0.6)), R=rot("x", 2 * math.pi * k / 24)) for k in range(24)]
    rivets = [moved(lathe([(0.0, t - 0.3), (1.3, t - 0.3), (1.3, t + 0.010), (0.0, t + 0.010)], 14, "x"), (0, 46.0 * math.sin(q), 46.0 * math.cos(q))) for q in np.radians(np.arange(24) * 15.0 + 7.5)]
    return merge(*[plain(m, 1) for m in lin], plate, hub, *damp, *[plain(m, 2) for m in slots], *rivets)


def friction_cap():
    t = DISC_T
    lin = [caps([(a + 0.02, LINING[0]), (a + 0.02, LINING[1]), (b - 0.02, LINING[1]), (b - 0.02, LINING[0])]) for a, b in ((0.0, 2.0), (t - 2.0, t))]
    plate = [caps([(2.0 + LIFT, a), (2.0 + LIFT, b), (t - 2.0 - LIFT, b), (t - 2.0 - LIFT, a)]) for a, b in ((17.0, DAMPERS[0]), (DAMPERS[1], 55.0))]  # (between them the windows go by: the turning plate's own sawn face shows)
    return merge(*[plain(m, 1) for m in lin], *plate, caps([(-2.36, SHAFT_R + 0.3), (-2.36, 18.8), (t + 4.96, 18.8), (t + 4.96, SHAFT_R + 0.3)]))


PLATE_LOOP = [(0.0, LINING[0] - 1.0), (0.0, LINING[1] + 1.0), (PLATE_T - 3.0, LINING[1] + 1.0), (PLATE_T - 2.0, 58.4), (PLATE_T, 58.4), (PLATE_T, 56.2), (PLATE_T - 2.0, 55.0), (PLATE_T - 2.0, LINING[0] - 1.0)]


def pressure_plate():
    """Its working face at x = 0, a raised rib on its back where the spring presses, three drive lugs."""
    body = ring([(r, x) for x, r in PLATE_LOOP], 180, "x")
    lugs = [moved(box((1.4, -5.0, 56.4), (5.4, 5.0, LUG_R)), R=rot("x", 2 * math.pi * k / 3 + 0.5)) for k in range(3)]
    return join(body, *lugs)


LUG_R = 61.14  # (its corners at the cover's wall)


def plate_cap():
    return caps(PLATE_LOOP)


COVER_LOOP = [(LIFT, 61.4), (LIFT, 68.0), (2.4, 68.0), (2.4, 64.0), (24.0, 64.0), (26.4, 60.0), (26.4, 44.0), (24.0, 44.0), (24.0, 58.0), (21.4, 61.4)]


def clutch_cover():
    """The pressed cover, bolted to the flywheel's rim, and the ring the spring pivots on."""
    shell = ring([(r, x) for x, r in COVER_LOOP], 180, "x")
    bolts = [moved(hexagon(2.6, 2.5), (2.1, 66.2 * math.sin(q), 66.2 * math.cos(q))) for q in np.radians(np.arange(9) * 40.0 + 20.0)]
    rim = ring([(FLY_R + LIFT, -3.0), (68.0, -3.0), (68.0, 0.0), (FLY_R + LIFT, 0.0)], 180, "x")
    return join(shell, *bolts, rim)


SPRING_T = 1.6
SPRING_X = DISC_T + 2 * LIFT + PLATE_T + LIFT + 6.0 * 0.62  # where the spring's middle plane crosses its pivot, from the flywheel's face


def cover_cap():
    return caps(COVER_LOOP)


def spring_pivot():
    """The ring inside the cover that the spring rocks on: a blunt edge."""
    w = SPRING_X + SPRING_T + LIFT
    return ring([(PIVOT_R, w), (PIVOT_R + 1.3, w + 1.7), (PIVOT_R + 1.3, 24.02), (PIVOT_R - 1.3, 24.02), (PIVOT_R - 1.3, w + 1.7)], 180, "x")


def spring_mesh(slope):
    """The diaphragm spring: one coned sheet, slit into eighteen fingers. slope: how far (units a unit of radius) its inside stands off
    toward the bearing."""
    out = []
    count = 18
    lift = lambda r: SPRING_X + (PIVOT_R - r) * slope  # noqa: E731
    e = 0.012
    a = []
    for k in range(count):
        c = 360.0 / count * k
        a += [c + d for d in (-9.2 + 0.0, -9.2 + e, -6.0, 0.0, 6.0, 9.2 - e, 9.2)]
    a = np.unique(np.round(np.asarray(a) % 360.0, 4))
    slit = np.abs(off(a % (360.0 / count), 0.0) - 0.0)
    slit = np.minimum(slit, np.abs(a % (360.0 / count) - 360.0 / count))
    cut = slit > 9.2 - e / 2  # (between two fingers: the sheet starts further out)
    lo = np.where(cut, 46.0, LEVER[0])
    f = lambda v: np.full(a.shape, float(v))  # noqa: E731
    mid = np.maximum(lo, 46.0)
    t = SPRING_T
    out = turned(a, [(lift(lo), lo), (lift(mid), mid), (lift(f(LEVER[1])), f(LEVER[1])), (lift(f(LEVER[1])) + t, f(LEVER[1])), (lift(mid) + t, mid), (lift(lo) + t, lo)])
    return out


def bearing_x(slope):
    """Where the release bearing's face stands to touch the fingers' tips."""
    return SPRING_X + (PIVOT_R - 32.5) * slope + SPRING_T + LIFT


def bearing_nose():
    """The rounded ring that presses the fingers: its crown at x = 0."""
    return ring([(24.0, 2.4), (29.0, 2.4), (30.9, 2.2), (32.5, 0.0), (34.0, 0.8), (35.0, 3.0), (35.0, 13.0), (24.0, 13.0)], 180, "x")


def release_bearing():
    """Behind its nose: a collar that slides on a fixed tube, and the two rods that push it."""
    collar = ring([(SHAFT_R + 3.0 + LIFT, 6.0), (24.4, 6.0), (24.4, 20.0), (18.0, 20.0), (18.0, 32.0), (SHAFT_R + 3.0 + LIFT, 32.0)], 180, "x")
    rods = [moved(lathe([(0.0, 20.02), (2.6, 20.02), (2.6, 48.0), (0.0, 48.0)], 24, "x"), (0, s * 21.2, 0)) for s in (1, -1)]
    return join(collar, *rods)


def clutch_shaft():
    """The gearbox's input shaft: the disc's hub rides on it; keyed at its end, so that its turning shows."""
    x0, x1 = -2.9, 116.0
    body = lathe([(0.0, x0), (SHAFT_R - 0.5, x0), (SHAFT_R, x0 + 0.5), (SHAFT_R, x1 - 0.8), (SHAFT_R - 0.8, x1), (0.0, x1)], 180, "x")
    key = [moved(box((x1 - 18.0, -1.7, SHAFT_R - 0.5), (x1 - 4.0, 1.7, SHAFT_R + 1.6)), R=rot("x", 2 * math.pi * k / 6)) for k in range(6)]
    spline = [moved(box((SPLINE[0], -1.5, SHAFT_R - 0.5), (SPLINE[1], 1.5, SHAFT_R + 1.5)), R=rot("x", 2 * math.pi * k / 10)) for k in range(10)]
    return join(body, *key, *spline)


SPLINE = (DISC_T + 5.0 + 3 * LIFT, 31.0)  # the splines the disc's hub rides on, where they come out of it (up to the bearing's tube)


def clutch_stand():
    """The crank's block, the gearbox side's block, and the fixed tube the bearing slides on."""
    tube = ring([(SHAFT_R + LIFT, 36.0), (SHAFT_R + 3.0, 36.0), (SHAFT_R + 3.0, 88.0), (SHAFT_R + LIFT, 88.0)], 180, "x")
    return join(pedestal(-48.0, -34.0, 15.0 + LIFT, 25.0, 30.0), pedestal(80.0, 92.0, SHAFT_R + 1.5, 23.0), tube)


FEEL_Z, FEEL_LEAN = 48.0, math.radians(45.0)  # how high over the shaft the feeler blade crosses the cut; how steeply it comes down


def feeler():
    """A feeler blade as thick as the gap, let down into it from above and in front, so that it stands before neither the friction disc nor
    the gap; its holder, and an arm to a carriage on a slide beside the clutch. Its frame: the plate's working face at x = GAP_IN, the
    blade's tip at y = z = 0."""
    a, b = 2 * LIFT, GAP_IN - 2 * LIFT
    way = (-2.0, -5.0, -8.0, -11.0, -14.0, -17.0, -20.0, -50.0)
    V, F = prism([(0.0, -1.6), (0.0, 1.6), *[(y, 2.8) for y in way], *[(y, -2.8) for y in way[::-1]]], a, b)
    blade = V[:, [2, 0, 1]], F
    holder = [box((b + LIFT, -52.0, -4.4), (b + 2.6, -40.0, 4.4)), box((a - 2.6, -52.0, -4.4), (a - LIFT, -40.0, 4.4))]
    screws = [moved(hexagon(1.5, 1.2), (b + 2.6, y, 0.0)) for y in (-49.0, -43.0)]
    arm = box((-88.0, -51.0, -3.0), (a - 2.0, -45.0, 3.0))
    carriage = box((-96.0, -58.0, -9.0), (-80.0, -38.0, 5.0), 1.5)
    V, F, fm = merge(blade, *holder, *screws, plain(arm, 1), plain(carriage, 1))
    return (*moved((V, F), R=rot("x", -FEEL_LEAN)), fm)


def feeler_at(tip):
    """Where the feeler stands (the clutch's frame) with its tip `tip` units behind the cut."""
    return DISC_T + LIFT, tip, FEEL_Z - tip * math.tan(FEEL_LEAN)


def feeler_post():
    """The slide the feeler's carriage runs down, on its post."""
    slide = moved(box((-93.0, -90.0, -16.0), (-83.0, -20.0, -9.0 - LIFT)), (0, 0, FEEL_Z), rot("x", -FEEL_LEAN))
    return join(slide, box((-92.0, -48.0, -AXIS + 5.0), (-84.0, -40.0, 74.0)), box((-102.0, -64.0, -AXIS + LIFT), (-74.0, -24.0, -AXIS + 5.4), 4.0))


def roller_stand(x0, x1, r):
    """Two rollers that carry a ring standing by itself, on one cheek beside it. r: the ring's radius where it lies on them."""
    rr, d = 6.0, r + 6.0 + LIFT
    out = []
    for s in (1, -1):
        y, z = d * math.sin(math.radians(32.0)) * s, -d * math.cos(math.radians(32.0))
        out += [moved(lathe([(0.0, x0), (rr - 0.5, x0), (rr, x0 + 0.5), (rr, x1 - 0.5), (rr - 0.5, x1), (0.0, x1)], 60, "x"), (0, y, z)), moved(lathe([(0.0, -20.0), (2.0, -20.0), (2.0, x0 + 0.1), (0.0, x0 + 0.1)], 24, "x"), (0, y, z)), moved(hexagon(3.6, 2.0), (-20.5, y, z))]
    h = STATIONS["show"][2]
    return join(*out, box((-18.6, -34.0, -h + 5.0), (-14.0, 34.0, -31.0), 0.0), box((-34.0, -40.0, -h + LIFT), (-13.6, 40.0, -h + 5.4), 3.0))


# ---------------------------------------------------------------- the dial: a pale face, dark strokes, two needles. No numbers


def dial_angle(share):
    """Where a needle stands, radians clockwise from straight up: three quarters of a turn from empty to full."""
    return math.radians(-135.0 + 270.0 * min(max(share, 0.0), 1.0))


def dial_case():
    r = DIAL_R
    return lathe([(0.0, 6.0), (r - 1.2, 6.0), (r, 4.8), (r, -2.4), (r - 1.3, -2.4), (r - 1.3, 0.6), (0.0, 0.6)], 80, "y")


def dial_post():
    """One unit high, its top at the case's foot: the picture stretches it down to the bench."""
    return moved(lathe([(0.0, -1.0), (2.2, -1.0), (2.2, 0.0), (0.0, 0.0)], 28), (0, 2.0, 0))


def dial_foot():
    return box((-12.0, -10.0, LIFT), (12.0, 14.0, 4.4), 4.0)


def dial_face(ticks=12, major=3, marked=None):
    """(V, F, slots 0 white, 1 black, 2 red)."""
    r = DIAL_R - 1.3

    def stroke(share, r0, w, slot, y=0.2):
        return plain(moved(box((-w / 2, y, r0), (w / 2, 0.45, r - 0.8)), R=rot("y", dial_angle(share))), slot)

    out = [plain(lathe([(0.0, 0.4), (r - LIFT, 0.4), (r - LIFT, 0.62), (0.0, 0.62)], 80, "y"))]
    out += [stroke(i / ticks, r - (3.8 if i % major else 5.8), 0.55 if i % major else 1.0, 1) for i in range(ticks + 1)]
    if marked is not None:
        out.append(stroke(marked, r - 8.0, 1.5, 2, 0.05))
    return merge(*out)


def wedge(share_a, share_b, r0=3.0, r1=None, n=26):
    """The coloured arc between two places on the dial."""
    r = r1 or DIAL_R - 6.4
    a = np.linspace(dial_angle(share_a), dial_angle(share_b), n)
    P = [[(q * math.sin(w), y, q * math.cos(w)) for q, y in ((r0, -0.25), (r, -0.25), (r, 0.12), (r0, 0.12))] for w in a]
    V, F = grid(np.array(P), close_v=True)
    return V, F + [(3, 2, 1, 0), tuple(4 * (n - 1) + i for i in range(4))]


def needle(level=0.0):
    """level: the second needle lies this much nearer the lens."""
    y = -0.55 - level
    hand = xprism([(-1.0, -3.6), (1.0, -3.6), (0.36, DIAL_R - 3.0), (-0.36, DIAL_R - 3.0)], y - 0.40, y)
    return join(hand, lathe([(0.0, y - 0.7), (1.8, y - 0.7), (1.8, 0.42), (0.0, 0.42)], 32, "y"))


# ---------------------------------------------------------------- chips, bench


CHIPS = 8
CHIP_X = (-1.7, 16.8)  # between the sleeve's end at its furthest and the gear's web: the open way a chip falls through


def chip(k):
    """A curl of brass shaved off a tooth: a thin strip rolled into an open spiral about its own middle (rigid)."""
    rng = np.random.default_rng(790 + k)
    r, wide, turn, thick = rng.uniform(1.05, 1.45), rng.uniform(0.85, 1.25), math.radians(rng.uniform(210, 320)), 0.18
    rows = []
    for u in np.linspace(0.0, 1.0, 26):
        a, q = turn * u, r * (0.62 + 0.55 * u)
        half, lean = wide * (0.55 + 0.45 * math.sin(math.pi * min(1.0, 0.15 + 0.9 * u))), 0.5 * (u - 0.5)
        rows.append([(e * math.cos(a), b * half + lean, e * math.sin(a)) for e, b in ((q, -1), (q, 1), (q + thick, 1), (q + thick, -1))])
    V, F = grid(np.array(rows), close_v=True)
    n = 4 * (len(rows) - 1)
    V = V - (V.min(0) + V.max(0)) / 2
    return moved((V, F + [(3, 2, 1, 0), (n, n + 1, n + 2, n + 3)]), R=rot("z", rng.uniform(0, 3.1)) @ rot("x", rng.uniform(0, 3.1)))


def chip_radius(k):
    return float(np.linalg.norm(np.asarray(chip(k)[0]), axis=1).max())


def bench():
    """The garage's floor slab: everything stands on it (its top at z = 0)."""
    return box((-4800.0, -5600.0, -60.0), (4800.0, 1900.0, 0.0))


# ---------------------------------------------------------------- the parts

DIAL = ("dial white", "dial black", "dial red")


# name: (mesh, station, part, materials). A name in WHOLE turns and is drawn with the near upper quarter left out (sync_set.section)
@functools.lru_cache(maxsize=None)
def parts() -> dict:
    P = {
        "Hub": (hub(), "unit", "hub", ("hub",)), "Hub cut": (hub_cap(), "unit", "hub", ("sawn hub",)),
        "Struts": (struts(), "unit", "struts", ("strut",)), "Strut spring": (strut_spring(), "unit", "hub", ("strut",)),
        "Sleeve": (shift_sleeve(), "unit", "sleeve", ("sleeve",)), "Sleeve teeth": (window_teeth(), "unit", "sleeve", ("bright sleeve",)), "Sleeve cut": (sleeve_cap(), "unit", "sleeve", ("sawn sleeve",)), "Sill cut": (window_sill(), "unit", "sleeve", ("sawn sill",)),
        "Ring": (blocker_ring(), "unit", "blocker_ring", ("brass",)), "Ring cut": (blocker_cap(), "unit", "blocker_ring", ("sawn brass",)),
        "Wide ring": (blocker_ring(True), "unit", "blocker_ring", ("brass",)), "Wide ring cut": (blocker_cap(True), "unit", "blocker_ring", ("sawn brass",)),
        "Mid ring": (intermediate_ring(), "unit", "intermediate_ring", ("strip steel",)), "Mid ring cut": (intermediate_cap(), "unit", "intermediate_ring", ("sawn strip",)),
        "Gear": (speed_gear(), "unit", "gear", ("gear",)), "Gear cut": (gear_cap(), "unit", "gear", ("sawn gear",)), "Gear mark": (gear_mark(), "unit", "gear", ("engraving",)), "Cone": (cone_skin(), "unit", "gear", ("cone",)),
        "Needles": (needles(), "unit", "needles", ("roller",)),
        "Shaft": (shaft(), "unit", "shaft", ("shaft",)), "Unit stand": (unit_stand(), "unit", "stand", ("black steel",)),
        "Fork": (fork(), "unit", "fork", ("cast iron",)), "Fork rail": (fork_rail(), "unit", "fork_rail", ("cast iron", "rail steel")), "Actuator": (actuator(), "unit", "actuator", ("black steel",)),
        **{f"Chip {k + 1}": (chip(k), "unit", "flakes", ("chip",)) for k in range(CHIPS)},
        "Rig shaft": (shaft(-120.0, GEAR[1] - 1.0, False), "rig", "shaft", ("shaft",)), "Rig stand": (pedestal(-82.0, -70.0, SHAFT_R + LIFT, 21.0), "rig", "stand", ("black steel",)),
        "Rig output": (rig_output(), "rig", "inertia_disc", ("disc steel",)), "Disc marks": (disc_marks(), "rig", "inertia_disc", ("dial black",)),
        "Rig frame": (rig_frame(), "rig", "stand", ("black steel",)), "Motor": (motor(-152.0, -96.0), "rig", "motor", ("motor",)),
        "Small disc": (small_disc(), "rig", "small_disc", ("disc steel",)), "Small stand": (small_stand(), "rig", "small_stand", ("black steel",)),
        "Flywheel": (flywheel(), "clutch", "flywheel", ("flywheel",)), "Flywheel cut": (flywheel_cap(), "clutch", "flywheel", ("sawn iron",)),
        "Friction disc": (friction_disc(), "clutch", "friction_disc", ("disc plate", "lining", "lining groove")), "Friction cut": (friction_cap(), "clutch", "friction_disc", ("sawn strip", "sawn lining")),
        "Pressure plate": (pressure_plate(), "clutch", "pressure_plate", ("plate",)), "Plate cut": (plate_cap(), "clutch", "pressure_plate", ("sawn plate",)),
        "Clutch cover": (clutch_cover(), "clutch", "clutch_cover", ("cover",)), "Cover cut": (cover_cap(), "clutch", "clutch_cover", ("sawn strip",)),
        "Pivot": (spring_pivot(), "clutch", "clutch_cover", ("cover",)), "Bearing nose": (bearing_nose(), "clutch", "bearing", ("bearing steel",)), "Spring": (spring_mesh(SPRING_SLOPE[0]), "clutch", "spring", ("spring",)), "Bearing": (release_bearing(), "clutch", "bearing", ("bearing steel",)),
        "Clutch shaft": (clutch_shaft(), "clutch", "shaft", ("shaft",)), "Clutch stand": (clutch_stand(), "clutch", "stand", ("black steel",)),
        "Feeler": (feeler(), "clutch", "feeler", ("feeler", "black steel")), "Feeler post": (feeler_post(), "clutch", "feeler_stand", ("black steel",)),
        "Ring stand": (roller_stand(-12.6, -6.4, RING_OUT), "show", "stand", ("black steel",)), "Mid stand": (roller_stand(0.4, 3.0, float(cone_r(3.0)) + MID + LIFT), "show", "stand", ("black steel",)),
        "Dial": (dial_case(), "prop", "dials", ("dial case",)), "Dial post": (dial_post(), "prop", "dials", ("dial case",)), "Dial arm": (dial_post(), "prop", "dials", ("dial case",)), "Dial foot": (dial_foot(), "prop", "dials", ("dial case",)),
        "Dial face": (dial_face(), "prop", "dials", DIAL), "Needle gear": (needle(0.9), "prop", "dials", ("dial black",)), "Needle shaft": (needle(), "prop", "dials", ("needle blue",)),
        "Gap band": (wedge(0.0, 0.01), "prop", "dials", ("dial red",)),
        "Timer": (dial_case(), "prop", "timer", ("dial case",)), "Timer post": (dial_post(), "prop", "timer", ("dial case",)), "Timer arm": (dial_post(), "prop", "timer", ("dial case",)), "Timer foot": (dial_foot(), "prop", "timer", ("dial case",)),
        "Timer face": (dial_face(10, 5, marked=TIMER_STOP), "prop", "timer", DIAL), "Timer hand": (needle(), "prop", "timer", ("dial black",)), "Sweep": (wedge(0.0, 0.01), "prop", "timer", ("needle brass",)),
        "Bench": (bench(), "world", "bench", ("floor",)),
    }
    return {k: ((m if len(m) == 3 else plain(m)), st, part, mats) for k, (m, st, part, mats) in P.items()}


TIMER_STOP = 0.54  # where 0.27 s stands on the half-second timer (its one marked stroke)


@functools.lru_cache(maxsize=None)
def verts(name) -> np.ndarray:
    """A part's own points in metres, as built (its frame is its station's, or its own: sync_sim.pose places it)."""
    return np.asarray(parts()[name][0][0], float) * MM * SCALE


def world(station, p=(0.0, 0.0, 0.0)) -> np.ndarray:
    """A point of a station (units) in the world (metres)."""
    base = STATIONS.get(station, (0.0, 0.0, 0.0))
    return (np.asarray(base, float) + np.asarray(p, float)) * MM * SCALE
