"""EP.62 geometry (no Blender): the truck's wheel end as meshes, from common dimensions.

A hub-piloted dual wheel end (a trailer's): the hub with its flange and pilot pads, ten M22 x 1.5 studs on a 285.75 mm circle, the
outboard-mounted brake drum (16.5 in) sandwiched between the hub flange and the wheels, two 22.5 x 8.25 steel disc wheels back to back
(the inner one flipped), two 295/75R22.5 rib tyres, ten two-piece flange nuts (33 mm hex) on the outer disc, the loose-nut
indicators (point-to-point pairs) and the hub cap.

The wheel end's own frame: x is the axle's axis pointing outboard (u below), y and z span the wheel's plane, the origin on the axis
at the drum flange's outer face (where the inner wheel's disc sits). The stack along u: hub flange [-0.035, -0.014], drum flange
[-0.014, 0], inner disc [0, 0.0125], outer disc [0.0125, 0.025], the nut's washer from 0.025. Meshes are (verts, faces) arrays."""
from __future__ import annotations

import math

import numpy as np

from benchmarks.wheel_off import wheel_model as wm

# --- the stack (m) ---
U_HUB = (-0.035, -0.014)
U_DRUM = (-0.014, 0.0)
U_DISC_IN = (0.0, wm.DISC)
U_DISC_OUT = (wm.DISC, 2 * wm.DISC)
U_FACE = 2 * wm.DISC                  # the outer disc's face, where the nuts seat
WASHER_T = 0.0042
NUT_H = 0.0255                        # the hex's height
NUT_AF = 0.033                        # across flats
WASHER_R = 0.0225
STUD_TIP = U_FACE + WASHER_T + NUT_H + 0.0075
STUD_HEAD = U_HUB[0] - 0.008
BC_R = wm.BOLT_CIRCLE / 2
STUD_ANGLES = [math.radians(18.0 + 36.0 * k) for k in range(wm.STUDS)]   # none straight up: the pairs read left and right
OFFSET = 0.1676                       # a wheel's rim centre from its disc's back face (6.6 in)
RIM_C_OUT = wm.DISC + OFFSET          # u of the outer rim's centre
RIM_C_IN = wm.DISC - OFFSET           # u of the inner rim's centre (the inner wheel is flipped)
R_BEAD = 0.5715 / 2                   # 22.5 in bead seat
RIM_HALF = 0.2096 / 2                 # 8.25 in between the flanges
R_TIRE = wm.R_TIRE
DRUM_R_IN = wm.R_DRUM
DRUM_R_OUT = DRUM_R_IN + 0.012       # (ribs +4 mm: inside the wheels' wells, 5 mm clear)
DRUM_U = (-0.225, -0.014)             # the drum's braking shell (inboard of its flange)
HUBCAP_U = (0.047, 0.118)
HUBCAP_R = 0.082
PILOT_R = wm.PILOT_D / 2


# ------------------------------------------------------------------------------------------------ mesh helpers

def revolve(profile, n=96, cap_ends=False):
    """A surface of revolution about the u (x) axis: profile [(r, u), ...]; returns verts (x=u, y, z) and quad faces."""
    pr = np.asarray(profile, float)
    th = np.linspace(0.0, 2 * math.pi, n, endpoint=False)
    m = len(pr)
    V = np.zeros((m * n, 3))
    for i, (r, u) in enumerate(pr):
        V[i * n:(i + 1) * n] = np.stack([np.full(n, u), r * np.cos(th), r * np.sin(th)], 1)
    F = []
    for i in range(m - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            F.append((a, b, b + n, a + n))
    F = np.asarray(F)
    if cap_ends:
        V = np.vstack([V, [[pr[0, 1], 0, 0], [pr[-1, 1], 0, 0]]])
        c0, c1 = len(V) - 2, len(V) - 1
        tri = [(c0, (j + 1) % n, j, j) for j in range(n)] + [(c1, (m - 1) * n + j, (m - 1) * n + (j + 1) % n, (m - 1) * n + (j + 1) % n)]
        F = np.vstack([F, np.asarray(tri[:n]), np.asarray([(c1, (m - 1) * n + j, (m - 1) * n + (j + 1) % n, (m - 1) * n + (j + 1) % n) for j in range(n)])])
    return V, F


def grid_surface(P):
    """Quads over a grid of points P[i, j] (i along the profile, j around: wraps)."""
    m, n, _ = P.shape
    V = P.reshape(-1, 3)
    F = []
    for i in range(m - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            F.append((a, b, b + n, a + n))
    return V, np.asarray(F)


def merge(*parts):
    vs, fs, off = [], [], 0
    for V, F in parts:
        vs.append(V)
        fs.append(F + off)
        off += len(V)
    return np.vstack(vs), np.vstack(fs)


def flip_u(V, F, u0=0.0):
    """Mirror a mesh across the plane u = u0 (the faces' winding reversed so normals stay outward)."""
    W = V.copy()
    W[:, 0] = 2 * u0 - W[:, 0]
    return W, F[:, ::-1]


# ------------------------------------------------------------------------------------------------ the tyre

GROOVES = (-0.072, -0.024, 0.024, 0.072)   # four circumferential grooves: five ribs (a trailer's rib tread)
GROOVE_W = 0.0115
GROOVE_D = 0.0105                           # 13/32 in, new
ZIG_N = 64                                  # zigzags a revolution
ZIG_A = 0.0035


def tyre_profile():
    """The 295/75R22.5's outer section from the inner bead to the outer bead, (r, w) with w across the tread (0 at the centre)."""
    pts = [(R_BEAD + 0.004, -RIM_HALF - 0.004), (R_BEAD + 0.016, -RIM_HALF - 0.010), (R_BEAD + 0.030, -RIM_HALF - 0.022),
           (0.345, -0.132), (0.375, -0.1455), (0.405, -0.1475), (0.435, -0.1445), (0.462, -0.136), (0.482, -0.126),
           (0.495, -0.118), (0.503, -0.110)]
    tread = [(R_TIRE - 0.0025 * (w / 0.11) ** 2, w) for w in np.linspace(-0.106, 0.106, 107)]
    right = [(r, -w) for r, w in reversed(pts)]
    return pts + tread + right


def tyre_mesh(n_theta=768):
    """The tyre's outer skin: the section revolved, the tread cut by four zigzag grooves (radius pulled in by the groove depth where
    a point sits in a groove), shoulder notches every 8 zigzags. Its axis is x; w is its own across-tread coordinate (= x)."""
    prof = tyre_profile()
    th = np.linspace(0.0, 2 * math.pi, n_theta, endpoint=False)
    m = len(prof)
    P = np.zeros((m, n_theta, 3))
    zig = ZIG_A * (2 * np.abs(((th * ZIG_N / (2 * math.pi)) % 1.0) - 0.5) * 2 - 1)   # a triangle wave, +-ZIG_A
    for i, (r, w) in enumerate(prof):
        rr = np.full(n_theta, r)
        if abs(w) <= 0.107:
            for gc in GROOVES:
                d = np.abs(w - (gc + zig * np.sign(gc)))
                cut = np.clip((GROOVE_W / 2 + 0.0012 - d) / 0.0024, 0.0, 1.0)
                rr = rr - GROOVE_D * cut
            if abs(w) > 0.097:                       # shoulder notches
                notch = (((th * ZIG_N / 8 / (2 * math.pi)) % 1.0) < 0.12).astype(float)
                rr = rr - 0.006 * notch * min(1.0, (abs(w) - 0.097) / 0.006)
        P[i] = np.stack([np.full(n_theta, w), rr * np.cos(th), rr * np.sin(th)], 1)
    return grid_surface(P)


def sidewall_rings():
    """Fine raised rings on the sidewalls (a rim protector rib and two decor lines): no text."""
    parts = []
    for s in (-1, 1):
        for r0, h, wd in ((R_BEAD + 0.036, 0.0035, 0.008), (0.358, 0.0012, 0.003), (0.366, 0.0012, 0.003)):
            w_at = np.interp(r0, [0.345, 0.375], [0.132, 0.1455]) if r0 < 0.375 else 0.1455
            prof = [(r0 - wd / 2, s * w_at), (r0 - wd / 4, s * (w_at + h)), (r0 + wd / 4, s * (w_at + h)), (r0 + wd / 2, s * w_at)]
            V, F = revolve([(r, w) for r, w in prof], n=256)
            parts.append((V, F) if s > 0 else (V, F[:, ::-1]))
    return merge(*parts)


# ------------------------------------------------------------------------------------------------ the steel wheel

def rim_profile():
    """A 22.5 x 8.25 tubeless 15-degree drop-centre rim, (r, w) with w from the rim's centre (the disc side is -w), as a closed
    loop of the steel's section (outer surface then inner), 5 mm thick. The well sits toward the disc's side (w -0.070 to -0.038):
    the disc's lip is welded inside it."""
    fl = 0.0127
    out = [(R_BEAD + fl, -RIM_HALF - 0.012), (R_BEAD + fl + 0.002, -RIM_HALF - 0.004), (R_BEAD + 0.004, -RIM_HALF),
           (R_BEAD, -RIM_HALF + 0.012), (R_BEAD - 0.047, -0.078), (R_BEAD - 0.050, -0.070), (R_BEAD - 0.050, -0.038),
           (R_BEAD - 0.046, -0.030), (R_BEAD - 0.010, 0.050), (R_BEAD, RIM_HALF - 0.028), (R_BEAD + 0.004, RIM_HALF),
           (R_BEAD + fl + 0.002, RIM_HALF + 0.004), (R_BEAD + fl, RIM_HALF + 0.012)]
    t = 0.005
    inner = [(r - t, w) for r, w in reversed(out)]
    return out + inner + [out[0]]


def disc_profile():
    """The disc's section (r, w from its back face, +w toward the rim's centre): the flat pad round the bore and the bolt circle,
    the dish's cone out to its lip, the lip (r 0.2305-0.2335) inside the rim's well (w 0.098-0.128 = the well's w -0.070 to -0.040
    from the rim's centre); a closed loop."""
    t = wm.DISC
    back = [(PILOT_R + 0.0005, 0.0), (0.176, 0.0), (0.188, 0.003), (0.2335, 0.098), (0.2335, 0.128)]
    front = [(0.2305, 0.128), (0.2305, 0.100), (0.1855, t + 0.003), (0.174, t), (PILOT_R + 0.0005, t)]
    return back + front + [back[0]]


def hand_holes():
    """Ten oval hand holes in the disc's cone (between the studs): centre radius, angle, size."""
    return [{"r": 0.2105, "a": a + math.radians(18.0), "len": 0.024, "wid": 0.040} for a in STUD_ANGLES]


# ------------------------------------------------------------------------------------------------ hub, drum, studs, nuts

def hub_profile():
    """The hub's outside (r, u): the bearing barrel inboard, the wheel flange, the pilot nose through the bores to the cap's seat."""
    return [(0.075, -0.30), (0.092, -0.29), (0.092, -0.12), (0.105, -0.08), (0.112, -0.045), (0.170, -0.042), (0.172, U_HUB[0]),
            (0.172, U_HUB[1]), (0.118, U_HUB[1]), (PILOT_R - 0.0004, U_HUB[1] + 0.002), (PILOT_R - 0.0004, 0.030),
            (0.104, 0.036), (0.090, 0.040), (0.090, HUBCAP_U[0]), (0.07, HUBCAP_U[0])]


def drum_profile():
    """The outboard-mounted drum (r, u): its mounting flange between the hub flange and the inner wheel (no wider than the wheel's
    flat pad), the flare to the braking shell clear of the inner wheel's cone, the plain shell and the heavy squealer band at its
    open (inboard) end; a closed loop."""
    return [(0.113, U_DRUM[0]), (0.113, 0.0), (0.172, 0.0), (0.172, -0.012), (0.190, -0.032), (0.205, -0.060),
            (0.2185, -0.090), (DRUM_R_OUT, -0.100), (DRUM_R_OUT, DRUM_U[0] + 0.030), (DRUM_R_OUT + 0.004, DRUM_U[0] + 0.026),
            (DRUM_R_OUT + 0.009, DRUM_U[0] + 0.024), (DRUM_R_OUT + 0.009, DRUM_U[0] + 0.002), (DRUM_R_OUT + 0.007, DRUM_U[0]),
            (DRUM_R_IN, DRUM_U[0]), (DRUM_R_IN, -0.040), (0.165, -0.022), (0.150, U_DRUM[0]), (0.113, U_DRUM[0])]


def thread_mesh(u0, u1, r_major=wm.D_STUD / 2, pitch=0.0015, n_theta=40):
    """A threaded rod from u0 to u1 about the u axis: a 60-degree thread's radius as a function of the helix phase."""
    depth = 0.6134 * pitch
    n_u = max(8, int((u1 - u0) / pitch * 6))
    us = np.linspace(u0, u1, n_u)
    th = np.linspace(0.0, 2 * math.pi, n_theta, endpoint=False)
    P = np.zeros((n_u, n_theta, 3))
    for i, u in enumerate(us):
        ph = ((u / pitch - th / (2 * math.pi)) % 1.0)
        tri = 1.0 - np.abs(ph - 0.5) * 2.0                       # 0 at the root, 1 at the crest
        r = r_major - depth + depth * np.clip(tri * 1.25 - 0.08, 0.0, 1.0)
        P[i] = np.stack([np.full(n_theta, u), r * np.cos(th), r * np.sin(th)], 1)
    return grid_surface(P)


def hex_radius(th, af):
    """The radius of a hexagon (across flats af, a flat facing +y at th = 0... corners at 30 + 60k degrees) at angle th."""
    a = ((th + math.pi / 6) % (math.pi / 3)) - math.pi / 6
    return (af / 2) / np.cos(a)


def nut_mesh(n_theta=96, chamfer=True):
    """The two-piece flange nut on its own axis (u from its seat): the free-spinning washer (a disc, rounded edge), then the 33 mm
    hex with a 30-degree chamfer at its top, a bore for the stud."""
    washer = revolve([(0.0122, 0.0), (WASHER_R - 0.001, 0.0), (WASHER_R, 0.001), (WASHER_R, WASHER_T - 0.001),
                      (WASHER_R - 0.002, WASHER_T), (0.0122, WASHER_T), (0.0122, 0.0)], n=n_theta)
    th = np.linspace(0.0, 2 * math.pi, n_theta, endpoint=False)
    hr = hex_radius(th, NUT_AF)
    us = np.array([0.0, 0.002, 0.004, NUT_H - 0.006, NUT_H - 0.003, NUT_H - 0.001, NUT_H])
    rows = []
    for u in us:
        if chamfer:
            cone = (NUT_AF / 2) * 1.02 + (NUT_H - u) * math.tan(math.radians(60.0))
            base_cone = (NUT_AF / 2) * 1.02 + u * math.tan(math.radians(60.0))
            r = np.minimum(hr, np.minimum(cone, base_cone))
        else:
            r = hr
        rows.append(np.stack([np.full(n_theta, u + WASHER_T), r * np.cos(th), r * np.sin(th)], 1))
    top_r = 0.0124
    rows.append(np.stack([np.full(n_theta, NUT_H + WASHER_T), top_r * np.cos(th), top_r * np.sin(th)], 1))
    hexm = grid_surface(np.asarray(rows))
    return merge(washer, hexm)


def indicator_mesh(n_theta=96):
    """A loose-nut indicator (Checkpoint style): an orange plastic sleeve over the hex (3 mm walls, its own hex outside), a flat
    arrow pointer sticking out sideways at angle 0 (+y in the nut's frame) with a triangular tip. Returns the sleeve and the pointer."""
    th = np.linspace(0.0, 2 * math.pi, n_theta, endpoint=False)
    af_o = NUT_AF + 0.006
    hr = hex_radius(th, af_o)
    u0, u1 = WASHER_T + 0.003, WASHER_T + NUT_H - 0.002
    rows = [np.stack([np.full(n_theta, u), hr * np.cos(th), hr * np.sin(th)], 1) for u in (u0, u0 + 0.001, u1 - 0.001, u1)]
    rows.append(np.stack([np.full(n_theta, u1), 0.0185 * np.cos(th), 0.0185 * np.sin(th)], 1))
    sleeve = grid_surface(np.asarray(rows))
    # the pointer: a long tapered blade in the (y, z) plane (y out from the nut), its tip rounded, extruded along u; it rides at
    # the sleeve's mid-height so it reads past the washer
    L0, L1, wd = af_o / 2 - 0.002, af_o / 2 + 0.0235, 0.017
    outline = [(L0, -wd / 2)]
    for t in np.linspace(0.0, 1.0, 9)[1:-1]:
        y = L0 + (L1 - 0.003 - L0) * t
        outline.append((y, -wd / 2 * (1.0 - t) ** 0.85 - 0.0014 * t))
    outline += [(L1 - 0.0012, -0.0011), (L1, 0.0), (L1 - 0.0012, 0.0011)]
    outline += [(y, -z) for y, z in reversed(outline[1:-3])] + [(L0, wd / 2)]
    ua, ub = u0 + 0.008, u0 + 0.008 + 0.004
    n = len(outline)
    V = [(ua, y, z) for y, z in outline] + [(ub, y, z) for y, z in outline]
    F = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
    return sleeve, (np.asarray(V, float), F)


def hubcap_profile():
    """The oil-bath hub cap (r, u): a flange with its bolts, the body, the window's rim; the clear window is its own disc."""
    return [(0.070, HUBCAP_U[0] + 0.0001), (HUBCAP_R, HUBCAP_U[0] + 0.0001), (HUBCAP_R, HUBCAP_U[0] + 0.006), (0.066, HUBCAP_U[0] + 0.008),
            (0.062, HUBCAP_U[1] - 0.012), (0.058, HUBCAP_U[1] - 0.004), (0.050, HUBCAP_U[1]), (0.040, HUBCAP_U[1])]


def stud_xy(k: int) -> tuple[float, float]:
    """Stud k's (y, z) in the wheel end's frame."""
    a = STUD_ANGLES[k]
    return BC_R * math.cos(a), BC_R * math.sin(a)


def indicator_angle(k: int) -> float:
    """The pointer's direction (radians in the wheel's plane, from +y) for nut k in a point-to-point pair: nuts 2j and 2j+1 point
    at each other along the chord between them."""
    j = k ^ 1
    (y0, z0), (y1, z1) = stud_xy(k), stud_xy(j)
    return math.atan2(z1 - z0, y1 - y0)


# ------------------------------------------------------------------------------------------------ the rig's layout (metres)
# The rig's frame: x across (+x its right side), y forward (the trailer's rear doors at y = 0), z up from the road. A wheel end's
# origin is its drum flange's outer face (wheel_set.wheel_end), on the axle at the loaded radius.

TRAILER_L = 16.154                      # 53 ft
TRAILER_W = 2.591                       # 102 in
TRAILER_H = 4.115                       # 13 ft 6 in
FLOOR_Z = 1.22                          # the deck's top (48 in)
KINGPIN_Y = TRAILER_L - 0.914           # 36 in back from the front wall
AX_TRAILER = (3.05, 3.05 + 1.245)       # the sliding tandem's axles (49 in spread): the rear one 10 ft from the doors
HUB_X = 0.965                           # a dual wheel end's mounting face from the centre line: the outer sidewalls 2.59 m across
TRACTOR_FIFTH = -5.85                   # the fifth wheel's centre in the tractor's frame (its origin: the steer axle on the road)
TRACTOR_Y = KINGPIN_Y - TRACTOR_FIFTH   # the tractor's origin in the rig's frame
AX_DRIVE = (-5.40, -6.70)               # the drive tandem in the tractor's frame
STEER_HUB_X = 1.19                      # the steer wheel's mounting face (its rim centre 0.155 m inboard of it)


def hubs() -> list[dict]:
    """Every wheel end of the rig: name, kind, side (-1 left, +1 right) and its centre (the mounting face) in the rig's frame."""
    out = [{"name": "steer", "kind": "steer", "side": s, "c": (s * STEER_HUB_X, TRACTOR_Y, wm.R_LOADED)} for s in (-1, 1)]
    for k, y in enumerate(AX_DRIVE):
        out += [{"name": f"drive{k + 1}", "kind": "drive", "side": s, "c": (s * HUB_X, TRACTOR_Y + y, wm.R_LOADED)} for s in (-1, 1)]
    for k, y in enumerate(sorted(AX_TRAILER, reverse=True)):
        out += [{"name": f"trailer{k + 1}", "kind": "trailer", "side": s, "c": (s * HUB_X, y, wm.R_LOADED)} for s in (-1, 1)]
    return out


def tyre_mesh_drive(n_theta=768):
    """A drive tyre: deep lugs across each shoulder (40 a turn, alternating sides) and a centre groove; same section as the rib
    tyre."""
    prof = tyre_profile()
    th = np.linspace(0.0, 2 * math.pi, n_theta, endpoint=False)
    m = len(prof)
    P = np.zeros((m, n_theta, 3))
    n_lug = 40
    ph = (th * n_lug / (2 * math.pi)) % 1.0
    for i, (r, w) in enumerate(prof):
        rr = np.full(n_theta, r)
        if abs(w) <= 0.107:
            side = 1.0 if w > 0 else -1.0
            shift = 0.0 if side > 0 else 0.5
            q = (ph + shift + 0.18 * (abs(w) - 0.03) / 0.08 * side) % 1.0          # the lugs lean a little
            gap = np.clip((0.22 - np.abs(q - 0.5) * 2 * 0.5) / 0.04, 0.0, 1.0)       # a groove 22 % of the pitch
            reach = np.clip((abs(w) - 0.030) / 0.012, 0.0, 1.0)                      # from the shoulder to near the centre
            rr = rr - 0.019 * gap * reach
            d = abs(w)
            rr = rr - 0.010 * np.clip((0.007 - d) / 0.0025, 0.0, 1.0)              # the centre groove
        P[i] = np.stack([np.full(n_theta, w), rr * np.cos(th), rr * np.sin(th)], 1)
    return grid_surface(P)
