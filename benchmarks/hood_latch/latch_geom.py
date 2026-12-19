"""EP.70 numbers: why your hood has two latches. Pure Python (no Blender): the set, the timeline and the tests read the same sizes.

The latch (every hood latch built the usual way, sized like a small car's): two stamped steel plates with a throat slot open upward;
between them the fork (a ratchet: a disc with a notch that grips the striker) and the pawl (the detent that holds the fork shut by a
tooth on its rim); in front of the plates the secondary catch, an upright hook on its own pin whose lip reaches over the slot, with a
lever tab that sticks forward (the one you feel for under the hood's front edge). The striker is the hood's steel loop: a 10 mm bar
across the slot (fore and aft) on two legs.

Latch frame (metres): u across the car (+ the car's right), v up, w forward (the car's nose). Every profile is a polygon in (u, v),
extruded along w over its layer. The striker's bar runs along w at u = 0; nothing else crosses u = 0 above the slot's bottom except
the fork's notch (which carries the bar) and the hook's lip (which stops it). Gaps between separate parts are numbers here
(tests/test_ep70_latch.py checks every pose in 2D); the renderer's BVH check confirms them in 3D every frame.

How it moves (one number drives it: the bar's rise h above its shut place):
- the fork turns with the bar while the bar is in its notch (the bar's centre stays on the notch's axis), and stays where it let go;
- the pawl swings out radially (the cable pulls it) before the fork may turn;
- the hook stands in the bar's way at POP_H (the bar stops 0.5 mm under the lip), or swings aside (the lever, or rusted open).

The car (the pinned CC0 sedan, car frame as cap_geom: nose +y, its right +x, the ground z = 0): the hood is cut out of the body along
cap_geom's panel lines with a 3.5 mm panel gap and hung on its hinge at the back edge; the latch's plates stand on the radiator
support's front face under the hood's front edge (LATCH_CAR), the striker under the hood. The hood rises POP_DEG when it pops (the
striker rises POP_H), and flies open to OPEN_DEG, where it lies against the windshield (2 deg short of the wipers)."""
from __future__ import annotations

import math

from benchmarks.radiator_cap import cap_geom as CG

# ---------------------------------------------------------------- the car and its hood
HOOD_X, HOOD_Y0, HOOD_Y1 = CG.HOOD_X, CG.HOOD_Y0, CG.HOOD_Y1
PANEL_GAP = 0.0035                                  # the hood's edge stands this far inside the body's cut all round
HINGE = (0.0, HOOD_Y0 + PANEL_GAP, CG.HOOD_HINGE[2])   # the hinge's axis (along x): on the skin, at its back edge (no hem there)
POP_DEG = 4.0                                       # the hood's rise when it pops (the front edge lifts about 6.5 cm)
OPEN_DEG = 131.0                                    # flown open: against the windshield (the car's wipers at 134 deg)
LATCH_CAR = (0.0, 1.8215, 0.708)                    # the latch frame's origin in the car (car x, y, z: u = x, w = y, v = z)
SUPPORT_FRONT_Y = CG.SUPPORT["y1"]                  # the radiator support's front face (1.805): the plates stand 2.5 mm ahead of it

# ---------------------------------------------------------------- the latch (latch frame)
BAR_R = 0.005                                       # the striker's bar (10 mm steel)
BAR_V0 = -0.0125                                    # the bar's centre, shut
BAR_W = (-0.021, 0.017)                             # the bar's run (its legs stand at the ends)
LEG_H = 0.085                                       # the legs, from the bar's centre up to the hood's bracket (the studio's)
BAR_W_CAR = (-0.0095, 0.0020)                       # (the car's: its front leg clear of the body's flange at the nose as the hood pops)
LEG_H_CAR = 0.034                                   # (the car's: up to the skin's underside)

SLOT_HALF = 0.007                                   # the plates' throat: 14 mm wide, round bottom
SLOT_BOTTOM_C = -0.013                              # its bottom's centre (radius SLOT_HALF)
PLATE_U = (-0.045, 0.060)
PLATE_V = (-0.074, 0.020)
PLATE_BACK_W = (-0.0140, -0.0120)                   # 2 mm stampings
PLATE_FRONT_W = (0.0020, 0.0040)
MID_W = (-0.0095, -0.0045)                          # the fork's and the pawl's layer (5 mm plate), 2.5 mm from each stamping
HOOK_W = (0.0060, 0.0100)                           # the hook's layer, 2 mm in front of the front plate
LEVER_W = (0.0100, 0.0340)                          # the lever tab: forward from the hook, under the hood's front edge

FORK_C = (0.018, -0.0125)                           # the fork's pin (level with the shut bar, 18 mm to its right)
FORK_R = 0.027                                      # its disc
NOTCH_HALF = 0.0065                                 # the notch: 13 mm wide (the bar 10 mm), along the fork's -x
NOTCH_END = 0.0186                                  # the notch's round end: its centre this far from the pin
TOOTH = (math.radians(-58.0), math.radians(-42.0), 0.006)   # the rim's tooth (angles, height) the pawl holds
FREE_R = FORK_R + BAR_R + 0.0015                    # the bar is clear of the fork past this distance from its pin

PAWL_C = None                                       # (set below: on the tangent through its nose)
PAWL_NOSE = (math.radians(-68.0), math.radians(-59.5), FORK_R + 0.0008, FORK_R + 0.0085)   # (angles, radii) about the fork's pin
PAWL_PIVOT_R, PAWL_ELBOW_R = 0.050, 0.044
PAWL_HALF_W = 0.0032
PAWL_OUT = math.radians(21.0)                       # how far the cable swings it (its nose 8 mm out)

HOOK_C = (0.026, 0.004)                             # the hook's pin, on the front plate
HOOK_HALF_W = 0.004                                 # its upright: 8 mm
HOOK_LIP_U = -0.006                                 # the lip's tip (it reaches 6 mm past the slot's middle)
HOOK_LIP_T = 0.006
HOOK_OPEN = math.radians(-26.0)                     # swung aside (the lever pushed, or rusted there)
LEVER_V = (0.026, 0.036)                            # the lever tab's height on the upright (above the pin)
PIN_R = 0.004


def _car_striker_rise(deg: float) -> float:
    """How far the striker's bar rises (m) when the hood turns deg about its hinge."""
    a = math.radians(deg)
    dy, dz = LATCH_CAR[1] - HINGE[1], LATCH_CAR[2] + BAR_V0 - HINGE[2]
    return dy * math.sin(a) + dz * math.cos(a) - dz


POP_H = _car_striker_rise(POP_DEG)                  # the bar's rise when the hood pops (6.4 cm: the studio's catch is set for it)
CATCH_V = BAR_V0 + POP_H + BAR_R + 0.0005           # the hook's lip's underside
LIP_TOP = CATCH_V + HOOK_LIP_T


# ---------------------------------------------------------------- 2D helpers

def rot(p, a, c=(0.0, 0.0)):
    ca, sa = math.cos(a), math.sin(a)
    x, y = p[0] - c[0], p[1] - c[1]
    return (c[0] + ca * x - sa * y, c[1] + sa * x + ca * y)


def _arc(c, r, a0, a1, n):
    return [(c[0] + r * math.cos(a0 + (a1 - a0) * k / n), c[1] + r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]


def plate_profile(n: int = 16) -> list:
    """The plates' outline with the throat slot (counter-clockwise)."""
    u0, u1 = PLATE_U
    v0, v1 = PLATE_V
    s = SLOT_HALF
    bottom = _arc((0.0, SLOT_BOTTOM_C), s, 0.0, -math.pi, n)          # (s, c) round to (-s, c), under the centre
    return [(u0, v0), (u1, v0), (u1, v1), (s, v1)] + bottom + [(-s, v1), (u0, v1)]


def fork_local(n: int = 96) -> list:
    """The fork about its pin (unturned: the notch along -x), counter-clockwise: the rim from the notch's lower jaw round (with the
    tooth) to its upper jaw, then the notch."""
    R, h = FORK_R, NOTCH_HALF
    xm = -math.sqrt(R * R - h * h)
    a_up = math.atan2(h, xm)                       # the upper jaw's corner (~166 deg)
    a_lo = math.atan2(-h, xm) + 2 * math.pi        # the lower jaw's corner (~194 deg)
    t0, t1, th = TOOTH
    pts = []
    # the rim from the lower jaw (194 deg) counter-clockwise... through 270, 360 (0), up to 166 deg
    for k in range(n + 1):
        a = a_lo + (a_up + 2 * math.pi - a_lo) * k / n
        aa = (a + math.pi) % (2 * math.pi) - math.pi
        pts.append((a, aa))
    out = []
    for a, aa in pts:
        out.append((R * math.cos(a), R * math.sin(a)))
    # the tooth: square shoulders at t0 and t1
    rim = []
    inside = False
    for (a, aa), p in zip(pts, out):
        now = t0 < aa < t1
        if now and not inside:
            rim.append((R * math.cos(t0), R * math.sin(t0)))
            rim.append(((R + th) * math.cos(t0), (R + th) * math.sin(t0)))
        if now:
            rim.append(((R + th) * math.cos(aa), (R + th) * math.sin(aa)))
        if not now and inside:
            rim.append(((R + th) * math.cos(t1), (R + th) * math.sin(t1)))
            rim.append((R * math.cos(t1), R * math.sin(t1)))
        if not now:
            rim.append(p)
        inside = now
    # the notch: from the upper jaw's corner in along y = +h, round its end, out along y = -h to the lower jaw
    notch = [(xm, h), (-NOTCH_END, h)] + _arc((-NOTCH_END, 0.0), h, math.pi / 2, -math.pi / 2, 12)[1:-1] + [(-NOTCH_END, -h)]
    return rim + notch[1:]


def fork_profile(theta: float) -> list:
    return [(FORK_C[0] + x, FORK_C[1] + y) for x, y in (rot(p, theta) for p in fork_local())]


def _pawl_frame():
    """The pawl's pivot: on the tangent (clockwise) through the middle of its nose, PAWL_PIVOT_R from the fork's pin."""
    a0, a1, r0, r1 = PAWL_NOSE
    am, rm = 0.5 * (a0 + a1), 0.5 * (r0 + r1)
    s = math.sqrt(PAWL_PIVOT_R ** 2 - rm ** 2)
    nose = (FORK_C[0] + rm * math.cos(am), FORK_C[1] + rm * math.sin(am))
    t = (math.sin(am), -math.cos(am))                                # clockwise tangent
    return (nose[0] + s * t[0], nose[1] + s * t[1]), am


PAWL_C, _PAWL_AM = _pawl_frame()


def pawl_profile(out: float) -> list:
    """The pawl (out: 0 holding, 1 swung clear): its nose block on the fork's rim, an arm out to PAWL_ELBOW_R, then to the pivot's
    boss. Turned about PAWL_C so the nose moves out along the fork's radius."""
    a0, a1, r0, r1 = PAWL_NOSE
    c = FORK_C

    def P(r, a):
        return (c[0] + r * math.cos(a), c[1] + r * math.sin(a))
    nose = [P(r0, a0), P(r0, a1), P(r1, a1)]
    am = 0.5 * (a0 + a1)
    w = PAWL_HALF_W
    # the arm: from the nose's outer face out along the radius to the elbow, then straight to the pivot's boss
    elbow_o, elbow_i = P(PAWL_ELBOW_R + w, am + 0.08), P(PAWL_ELBOW_R - w, am - 0.03)
    pc = PAWL_C
    d = (pc[0] - c[0], pc[1] - c[1])
    L = math.hypot(*d)
    n_ = (d[0] / L, d[1] / L)
    boss = _arc(pc, 0.0062, math.atan2(-n_[1], -n_[0]) + 1.2, math.atan2(-n_[1], -n_[0]) + 1.2 - 2 * math.pi + 0.6, 14)
    pts = nose + [P(r1, a1 - 0.02), elbow_o] + boss + [elbow_i, P(r1 - 0.001, a0)]
    ang = -PAWL_OUT * out                 # (clockwise about the pivot: the nose goes out along the radius)
    return [rot(p, ang, pc) for p in pts]


def hook_local() -> list:
    """The hook about its pin: the upright from under the pin up to the lip, the lip reaching left over the slot (its top bevelled:
    a closing hood's bar rides it aside)."""
    w = HOOK_HALF_W
    yl, yt = CATCH_V - HOOK_C[1], LIP_TOP - HOOK_C[1]
    xl = HOOK_LIP_U - HOOK_C[0]
    return [(-w, -0.007), (w, -0.007), (w, yt), (xl + 0.007, yt), (xl, yt - 0.0035), (xl, yl), (-w, yl)]


def hook_profile(theta: float) -> list:
    return [(HOOK_C[0] + x, HOOK_C[1] + y) for x, y in (rot(p, theta) for p in hook_local())]


def lever_profile(theta: float) -> list:
    """The lever tab's footprint in (u, v) (it runs forward along w over LEVER_W): on the upright's right face, above the pin."""
    w = HOOK_HALF_W
    q = [(-w, LEVER_V[0]), (w + 0.003, LEVER_V[0]), (w + 0.003, LEVER_V[1]), (-w, LEVER_V[1])]
    return [(HOOK_C[0] + x, HOOK_C[1] + y) for x, y in (rot(p, theta) for p in q)]


# ---------------------------------------------------------------- how it moves

def fork_angle(h: float) -> float:
    """The fork's turn (rad, clockwise negative) when the bar has risen h: the bar's centre on the notch's axis while it is inside the
    fork, the fork left where the bar let go once it is clear."""
    v = BAR_V0 + max(0.0, h)
    dx, dy = 0.0 - FORK_C[0], v - FORK_C[1]
    r = math.hypot(dx, dy)
    if r > FREE_R:
        dy = math.sqrt(FREE_R ** 2 - dx * dx)
    return math.atan2(dy, dx) - math.pi


FORK_OPEN = fork_angle(1.0)                         # where it rests once the bar is out (about -57 deg)
H_FREE = FORK_C[1] + math.sqrt(FREE_R ** 2 - FORK_C[0] ** 2) - BAR_V0   # the bar's rise when it clears the fork


def bar_centre(h: float) -> tuple:
    return (0.0, BAR_V0 + h)


def hook_angle(h: float, released: float, rust: bool = False) -> float:
    """The hook's turn: HOOK_OPEN x released (the lever) or HOOK_OPEN (rusted open); a closing bar riding the lip's bevel is not shown
    (the film never shuts the hood past the hook)."""
    return HOOK_OPEN if rust else HOOK_OPEN * max(0.0, min(1.0, released))


def bar_limit(released: float, rust: bool = False) -> float:
    """The highest the bar can rise: up to 0.5 mm under the hook while the hook stands in its way, else no limit (1 m)."""
    hook = hook_profile(hook_angle(0.0, released, rust))
    h = 0.0
    while h < 0.2:
        if circle_gap(bar_centre(h + 0.0002), BAR_R, hook) < 0.0005:
            return h
        h += 0.0002
    return 1.0


# ---------------------------------------------------------------- clearance in 2D

def _seg_dist(p, a, b):
    ax, ay = b[0] - a[0], b[1] - a[1]
    L2 = ax * ax + ay * ay
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * ax + (p[1] - a[1]) * ay) / L2))
    return math.hypot(p[0] - a[0] - t * ax, p[1] - a[1] - t * ay)


def inside(p, poly) -> bool:
    x, y = p
    c = False
    n = len(poly)
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            c = not c
    return c


def circle_gap(c, r, poly) -> float:
    """The circle's distance to the polygon's solid (negative: they overlap)."""
    d = min(_seg_dist(c, poly[i], poly[(i + 1) % len(poly)]) for i in range(len(poly)))
    return -d - r if inside(c, poly) else d - r


def _segs_cross(a, b, c, d) -> bool:
    def o(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return (o(a, b, c) * o(a, b, d) < 0) and (o(c, d, a) * o(c, d, b) < 0)


def poly_gap(P, Q) -> float:
    """The two polygons' distance (negative if they overlap)."""
    if any(inside(p, Q) for p in P) or any(inside(q, P) for q in Q):
        return -1.0
    n, m = len(P), len(Q)
    for i in range(n):
        for j in range(m):
            if _segs_cross(P[i], P[(i + 1) % n], Q[j], Q[(j + 1) % m]):
                return -1.0
    d = min(_seg_dist(p, Q[j], Q[(j + 1) % m]) for p in P for j in range(m))
    return min(d, min(_seg_dist(q, P[i], P[(i + 1) % n]) for q in Q for i in range(n)))


def pose(h: float, pawl_out: float, released: float = 0.0, rust: bool = False) -> dict:
    return {"h": h, "fork": fork_angle(h), "pawl": pawl_out, "hook": hook_angle(h, released, rust)}


def gaps(p: dict) -> dict:
    """Every gap between two separate parts that share a layer (m)."""
    bar = bar_centre(p["h"])
    fork = fork_profile(p["fork"])
    hook = hook_profile(p["hook"])
    return {"bar_plate": circle_gap(bar, BAR_R, plate_profile()) if bar[1] < PLATE_V[1] + BAR_R else 1.0,
            "bar_fork": circle_gap(bar, BAR_R, fork),
            "bar_hook": circle_gap(bar, BAR_R, hook),
            "fork_pawl": poly_gap(fork, pawl_profile(p["pawl"])),
            "fork_pin_pawl": circle_gap(FORK_C, PIN_R, pawl_profile(p["pawl"])),
            "pawl_pin_fork": circle_gap(PAWL_C, PIN_R, fork)}


# ---------------------------------------------------------------- the hood's flight

def flight(t: float) -> float:
    """The hood's angle (deg) t s after the latch lets go at speed: the wind's lift throws it up (an ease-in over 0.34 s), it strikes
    the windshield at OPEN_DEG, rebounds 7 deg and settles back by 0.75 s."""
    if t <= 0.0:
        return 0.0
    T = 0.34
    if t < T:
        u = t / T
        return POP_DEG + (OPEN_DEG - POP_DEG) * u * u * (1.6 - 0.6 * u)
    s = t - T
    return OPEN_DEG - 7.0 * math.exp(-s / 0.11) * abs(math.sin(math.pi * s / 0.22)) if s < 0.66 else OPEN_DEG


def flutter(clock: float) -> float:
    """Pinned against the glass by the wind, the hood shakes (deg, never past OPEN_DEG): two beats, 3.1 and 4.7 Hz."""
    return -0.45 * (1.0 + math.sin(2 * math.pi * 3.1 * clock)) - 0.25 * (1.0 + math.sin(2 * math.pi * 4.7 * clock + 1.3))
