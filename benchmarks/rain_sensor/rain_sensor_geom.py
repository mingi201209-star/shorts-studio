"""EP.84. The cutaway: a slice of windscreen with an optical rain sensor pressed on its inner face, all of it sawn through the middle of its two
lenses, and the marks that say what the light does. Plain numpy, in the part's own millimetres (no Blender).

The frame: x across, z up out of the car (the glass's outer face is z = 0), y into the picture. The saw went along y = 0 and what stood in front of
it (y < 0) is gone: every cut part is a closed solid whose cut is a face of its own. The glass is 5 mm thick, and the light's way through it is
worked out, not drawn by eye: 45 degrees in the glass, Snell's law at every face it meets on the way from the lamp and back to the detector.

An illustrative sensor after US6810729B2's (one lamp, one detector, 45 degrees), nobody's product: sizes are rounded, the electronics a guess."""

from __future__ import annotations

import functools
import math

import numpy as np

from benchmarks.detail import geom as DG
from benchmarks.detail import params as DP
from benchmarks.muffler_drain.muffler_geom import box, grid, join, lathe, moved, prism, ring, sweep

from . import rain_sensor_cut as cut

K = 4 * DP.UNIT  # metres a part's millimetre takes on the bench: a centimetre (what the detail materials get as `unit`)
LIFT = DP.LIFT  # mm: seated faces stand this far apart

# ---------------------------------------------------------------- the light's way

N_GLASS, N_WATER, N_GEL, N_LENS = 1.515, 1.333, 1.41, 1.53
AT_45 = 45.0
DRY = math.degrees(math.asin(1 / N_GLASS))  # the trapping (critical) angle against air: 41.3
WET = math.degrees(math.asin(N_WATER / N_GLASS))  # and against water: 61.6
IN_WATER = math.degrees(math.asin(N_GLASS * math.sin(math.radians(AT_45)) / N_WATER))  # how the 45 degree ray runs on in a drop: 53.5
GLASS_T, PAD_T = 5.0, 2.4
INNER = -GLASS_T  # the glass's inner face
WINDOW = INNER - PAD_T  # the top of the lens block, under the pad


def snell(angle, a, b):
    """The angle (degrees from the normal) at which a ray that meets a face at `angle` in a runs on in b."""
    return math.degrees(math.asin(a * math.sin(math.radians(angle)) / b))


IN_GEL, IN_LENS = snell(AT_45, N_GLASS, N_GEL), snell(AT_45, N_GLASS, N_LENS)
ENTRY = np.array([-GLASS_T * math.tan(math.radians(AT_45)), INNER])  # where the lamp's ray comes into the glass
UNDER = ENTRY + (-PAD_T * math.tan(math.radians(IN_GEL)), -PAD_T)  # where it leaves the lens block
AXIS = np.array([math.sin(math.radians(IN_LENS)), math.cos(math.radians(IN_LENS))])  # the lamp looks this way (x, z)
SIDE = np.array([AXIS[1], -AXIS[0]])  # square to it, to its lower right
LENS_AT = UNDER - 7.0 * AXIS  # the middle of the lens's face
LED_TIP = UNDER - 8.2 * AXIS
LED_BASE = LED_TIP - 5.4 * AXIS
LANDS = LED_BASE + 1.20 * AXIS  # (mirrored: the top of the detector's crystal)
flip = lambda p: np.array([-p[0], p[1]])  # noqa: E731


def way(shift=0.0, pad=True):
    """The ray's corners (x, z) from the lamp's dome to the glass's outer face, with the sensor moved `shift` mm up (pad: whether the gel is in the
    gap): mirrored, the way back."""
    up = np.array([0.0, shift])
    gap = PAD_T - shift
    if pad and abs(shift) < 1e-9:
        return np.array([LED_TIP, LENS_AT, UNDER, ENTRY, (0.0, 0.0)])
    a = UNDER + up
    b = np.array([a[0] + gap * math.tan(math.radians(IN_GEL if pad else AT_45)), INNER])
    return np.array([LED_TIP + up, LENS_AT + up, a, b, b + (GLASS_T, GLASS_T)])


# ---------------------------------------------------------------- solids


def with_slots(meshes):
    V, F, S, n = [], [], [], 0
    for m in meshes:
        v, f, k = m
        v = np.asarray(v, float)
        V.append(v)
        F += [tuple(int(i) + n for i in q) for q in f]
        S += list(k) if isinstance(k, (list, tuple, np.ndarray)) else [k] * len(f)
        n += len(v)
    return np.concatenate(V), F, S


def slab(outline, y0, y1, c=0.10, skin=0, sawn=1, back=None):
    """An outline (x, z) carried from y0 to y1, its front and back edges broken by c; its front face has the saw's slot."""
    P = np.asarray(outline, float)
    if cut.area(P) < 0:
        P = P[::-1]
    small = cut.shifted(P, c)
    rows = [(small, y0), (P, y0 + c), (P, y1 - c), (small, y1)]
    V = np.concatenate([np.column_stack([Q[:, 0], np.full(len(Q), y), Q[:, 1]]) for Q, y in rows])
    n = len(P)
    F = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(3) for i in range(n)]
    F += [tuple(range(n))[::-1], tuple(3 * n + i for i in range(n))]
    return V, F, [sawn] * n + [skin] * (2 * n) + [sawn, skin if back is None else back]


def rect(x0, x1, z0, z1, r=0.0, n=4):
    P = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    return cut.rounded(P, r, n=n) if r else np.array(P, float)


def half_turn(profile, at, axis, n=28, skin=0, sawn=1, closed=False, y=0.0):
    """Half a turned part, its far half, cut along its axis: (radius, height) points turned from the cut plane round behind it. at, axis: (x, z)."""
    P = np.asarray(profile, float)
    w = np.array([axis[0], 0.0, axis[1]])
    u = np.array([axis[1], 0.0, -axis[0]])
    o = np.array([at[0], y, at[1]])
    rows = np.array([[o + r * (math.cos(q) * u + math.sin(q) * np.array([0, 1.0, 0])) + h * w for r, h in P] for q in np.linspace(0, math.pi, n)])
    V, F = grid(rows, close_v=closed)
    m = len(P)
    S = [skin] * len(F)
    if closed:
        F += [tuple(range(m)), tuple((n - 1) * m + i for i in range(m))[::-1]]
        S += [sawn, sawn]
    else:
        F += [tuple(range(m)) + tuple((n - 1) * m + i for i in range(m - 1, -1, -1))]
        S += [sawn]
    return V, F, S


def turned_at(mesh, at, axis, y=0.0):
    """A mesh made round z, its z carried to `axis` (x, z)."""
    w = np.array([axis[0], 0.0, axis[1]])
    u = np.array([axis[1], 0.0, -axis[0]])
    R = np.column_stack([u, np.cross(w, u), w])
    return moved(mesh, (at[0], y, at[1]), R)


# ---------------------------------------------------------------- the glass and the sensor

GLASS_X, GLASS_Y = 60.0, 64.0
PAD_X, PAD_Y = 17.0, 26.0
CASE_X, CASE_Z0, CASE_Z1, WALL, DEEP = 22.3, -26.6, -7.9, 1.7, 28.0
MOUTH = 19.9  # half the housing's opening: the lens block is pressed in between its lips
LEDGE = (23.9, -13.0, -14.6)  # the case's shoulder that the springs pull on
BOARD = (-23.1, -21.5)
BLOCK_X, BLOCK_Z = (23.95, 28.5), (-11.5, INNER - 0.12)  # the two feet that are glued to the glass
FLOOR = -110.0
STANDS = FLOOR + LIFT  # the underside of whatever stands on it


def glass(y0=0.0):
    """The slice of windscreen. Slots: 0 clear, 1 its sawn edge."""
    return slab(rect(-GLASS_X, GLASS_X, -GLASS_T, 0.0), y0, GLASS_Y, 0.22)


def pad(y0=0.0):
    """The gel pad: as thick as the gap it fills. Slots: 0 clear gel, 1 its cut."""
    return slab(rect(-PAD_X, PAD_X, WINDOW + LIFT, INNER - LIFT, 0.5), y0 + 0.02, PAD_Y if y0 == 0 else PAD_Y, 0.16)


def lens_block(y0=0.0):
    """The clear block that carries both lenses: a plate under the pad, two wedges whose lens faces look along the light. Slots: 0 clear, 1 its cut."""
    t = np.linspace(-1, 1, 15)
    arc = np.array([LENS_AT + 2.6 * k * SIDE - 0.70 * (1 - k * k) * AXIS for k in t])  # (from its upper left to its lower right)
    left = np.concatenate([[(-MOUTH + LIFT, WINDOW), (-MOUTH + LIFT, WINDOW - 1.6), (-16.4, WINDOW - 1.6)], arc, [(-6.9, WINDOW - 1.6)]])
    line = np.concatenate([left, (left * (-1, 1))[::-1]])
    return slab(line, y0 + 0.02, 27.0, 0.08)


def lamp():
    """The infrared lamp, a clear moulded body cut in half: its frame with the cup, the crystal in it, a bond wire, two legs bent down to the board.
    Slots: 0 clear resin, 1 its cut, 2 bright metal, 3 the crystal."""
    dome = [(1.9 * math.cos(q), 3.5 + 1.9 * math.sin(q)) for q in np.linspace(0, math.pi / 2, 12)]
    out = [half_turn([(0.0, 0.0), (2.3, 0.0), (2.3, 0.7), (1.9, 0.7), *dome], LED_BASE, AXIS, 30)]
    post = [(0.0, 0.05), (0.50, 0.05), (0.50, 1.20), (0.95, 1.55), (1.02, 2.15), (0.86, 2.15), (0.60, 1.72), (0.0, 1.72)]
    out.append(half_turn(post, LED_BASE, AXIS, 18, 2, 2, y=-0.035))
    out.append((*turned_at(box((-0.34, 0.0, 1.73), (0.34, 0.45, 1.98)), LED_BASE, AXIS, -0.050), 3))
    other = LED_BASE + 1.42 * SIDE
    out.append((*turned_at(box((-0.20, 0.0, 0.05), (0.20, 0.40, 1.95)), other, AXIS, -0.035), 2))
    bond = [LED_BASE + 1.98 * AXIS, LED_BASE + 0.55 * SIDE + 2.75 * AXIS, other + 1.96 * AXIS]
    P = cut.curve(bond, 8)
    out.append((*sweep([(x, 0.10, z) for x, z in P], 0.045, 7), 2))
    for s, z0 in ((0.0, -0.02), (1.42, -0.02)):
        a = LED_BASE + s * SIDE + z0 * AXIS
        b = a - 1.15 * AXIS
        line = [a, b, (b[0] - 0.55, b[1] - 1.05), (b[0] - 0.55, BOARD[1] + 0.05)]
        out.append((*sweep([(x, 0.34, z) for x, z in cut.curve(line, 6)], 0.22, 10), 2))
        out.append((*moved(lathe([(0.0, 0.0), (0.62, 0.0), (0.50, 0.22), (0.26, 0.62), (0.0, 0.64)], 18), (b[0] - 0.55, 0.64, BOARD[1] + 0.01)), 2))
    return with_slots(out)


def detector():
    """The photodiode, a metal can with a window, cut in half: gold header, the can's wall, the window, the dark crystal with its gold frame, a bond wire,
    three legs. Slots: 0 can, 1 the can's cut, 2 gold, 3 window, 4 crystal, 5 its frame."""
    at, axis = flip(LED_BASE), AXIS * (-1, 1)
    side = np.array([axis[1], -axis[0]])
    out = [half_turn([(0.0, 0.0), (2.75, 0.0), (2.75, 0.45), (2.28, 0.45), (2.28, 0.88), (0.0, 0.88)], at, axis, 32, 2, 2)]
    out.append(half_turn([(2.30, 0.46), (2.75, 0.46), (2.75, 0.74), (2.48, 0.74), (2.48, 4.62), (1.70, 4.62), (1.70, 4.42), (2.28, 4.42), (2.28, 0.74)], at, axis, 32, 0, 1, True))
    out.append(half_turn([(0.0, 4.05), (2.26, 4.05), (2.26, 4.40), (0.0, 4.40)], at, axis, 28, 3, 3, y=0.01))
    out.append((*turned_at(box((-1.18, 0.0, 0.89), (1.18, 1.16, 1.02)), at, axis, 0.005), 5))
    out.append((*turned_at(box((-1.02, 0.0, 1.03), (1.02, 1.00, 1.19)), at, axis, 0.005), 4))
    bond = [at + 0.80 * side + 1.20 * axis, at + 1.25 * side + 1.95 * axis, at + 1.78 * side + 0.92 * axis]
    out.append((*sweep([(x, 0.30, z) for x, z in cut.curve(bond, 8)], 0.045, 7), 2))
    for s in (-1.35, 0.0, 1.35):
        a = at + s * side - 0.01 * axis
        b = a - 1.0 * axis
        line = [a, b, (b[0] + 0.55, b[1] - 1.0), (b[0] + 0.55, BOARD[1] + 0.05)]
        y = 0.34 if s else 1.70
        out.append((*sweep([(x, y, z) for x, z in cut.curve(line, 6)], 0.21, 10), 2))
        out.append((*moved(lathe([(0.0, 0.0), (0.60, 0.0), (0.48, 0.22), (0.25, 0.60), (0.0, 0.62)], 18), (b[0] + 0.55, y + 0.30, BOARD[1] + 0.01)), 2))
    return with_slots(out)


def cradles():
    """The two moulded wedges that hold lamp and detector at their angle, and the wall between them. Slots: 0 black, 1 its cut."""
    out = []
    for s, off in ((1, 2.33), (-1, 2.78)):
        a, b = LED_BASE + off * SIDE + 3.1 * AXIS, LED_BASE + off * SIDE - 0.05 * AXIS
        line = np.array([a, b, (b[0] + 0.25, b[1] - 1.15), (b[0] + 0.25, BOARD[1] + LIFT), (a[0] + 2.2, BOARD[1] + LIFT), (a[0] + 2.2, a[1] - 1.5)])
        out.append(slab(line * (s, 1), 0.02, 6.4, 0.10))
    out.append(slab(rect(-0.70, 0.70, BOARD[1] + LIFT, WINDOW - 1.6 - LIFT), 0.02, 27.0, 0.06))
    return with_slots(out)


CHIP = (3.1, 9.3, 1.1, 6.9)  # x from, to, y from, to


def board():
    """The circuit board with what is soldered on it. Slots: 0 green lacquer, 1 its cut (glass fibre), 2 solder and copper, 3 black packages, 4 pale ceramic."""
    z = BOARD[1]
    out = [slab(rect(-20.4, 20.4, *BOARD), 0.02, 26.2, 0.05)]
    for x, y, w, d, k in ((-5.2, 2.2, 1.9, 1.1, 4), (-5.2, 4.4, 1.9, 1.1, 4), (-8.2, 3.0, 1.1, 2.0, 3), (-3.3, 8.6, 2.6, 1.6, 4), (6.2, 10.6, 3.2, 1.6, 3), (1.9, 3.2, 0.9, 1.7, 4), (-8.0, 9.5, 3.4, 3.0, 3)):
        out.append((*box((x - w / 2, y - d / 2, z + 0.02), (x + w / 2, y + d / 2, z + 0.75 + 0.1 * (k == 3))), k))
        for s in (1, -1):
            out.append((*box((x + s * (w / 2 - 0.02) - 0.16 * (s < 0), y - d / 2 + 0.04, z + 0.015), (x + s * (w / 2 - 0.02) + 0.16 * (s > 0), y + d / 2 - 0.04, z + 0.62)), 2))
    return with_slots(out)


def chip():
    """The listener: a small black package on gull-wing legs, a dimple at its first. Slots: 0 black, 1 solder."""
    x0, x1, y0, y1 = CHIP
    z = BOARD[1]
    out = [(*_bevelled(x0 + 0.1, x1 - 0.1, y0 + 0.75, y1 - 0.75, z + 0.22, z + 1.62, 0.16), 0)]
    for k in range(5):
        x = x0 + 0.72 + 1.19 * k
        for s, y in ((-1, y0 + 0.75), (1, y1 - 0.75)):
            line = [(y - s * 0.05, z + 0.86), (y + s * 0.34, z + 0.86), (y + s * 0.44, z + 0.13), (y + s * 0.95, z + 0.11)]
            rows = [[(x + u, yy, zz + v) for u, v in ((-0.21, -0.08), (0.21, -0.08), (0.21, 0.08), (-0.21, 0.08))] for yy, zz in cut.curve(line, 4)]
            V, F = grid(np.array(rows), close_v=True)
            n = len(rows) * 4
            out.append((V, F + [(0, 1, 2, 3), (n - 1, n - 2, n - 3, n - 4)], 1))
    return with_slots(out)


def _bevelled(x0, x1, y0, y1, z0, z1, c):
    """A block with all its edges broken."""
    ring_ = lambda q, z: [(x0 + q, y0 + q, z), (x1 - q, y0 + q, z), (x1 - q, y1 - q, z), (x0 + q, y1 - q, z)]  # noqa: E731
    V, F = grid(np.array([ring_(c, z0), ring_(0, z0 + c), ring_(0, z1 - c), ring_(c, z1)]), close_v=True)
    return V, F + [(3, 2, 1, 0), (12, 13, 14, 15)]


def _case_line():
    a, (o, z1, z0) = CASE_X, LEDGE
    left = [(-a, CASE_Z1), (-a, z1), (-o, z1), (-o, z0), (-a, z0), (-a, CASE_Z0)]
    inner = [(-a + WALL, CASE_Z0 + WALL), (-a + WALL, WINDOW - 1.6 - LIFT), (-MOUTH, WINDOW - 1.6 - LIFT), (-MOUTH, CASE_Z1)]
    R = lambda pts: [(-x, z) for x, z in pts[::-1]]  # noqa: E731
    return np.array(left + R(left) + R(inner) + inner)


def case():
    """The black housing's far half: floor, two walls with the shoulders the springs pull on, a seat for the lens block, its back wall, four bosses for
    the board's screws. Slots: 0 black, 1 its cut."""
    out = [slab(_case_line(), 0.0, DEEP, 0.16)]
    out.append(slab(rect(-CASE_X, CASE_X, CASE_Z0, CASE_Z1), DEEP - 0.01, DEEP + WALL, 0.14, 0, 0))
    for x in (-16.0, 16.0):
        for y in (11.5, 23.0):
            out.append((*moved(lathe([(0.0, CASE_Z0 + WALL - 0.05), (2.1, CASE_Z0 + WALL - 0.05), (1.9, BOARD[0] - LIFT), (0.0, BOARD[0] - LIFT)], 24), (x, y, 0)), 0))
    return with_slots(out)


def near_case():
    """The housing's near half, which stands before the cut until it slides away: the same walls and a closed front. Slots: 0 black, 1 its cut."""
    V, F, S = slab(_case_line(), 0.0, DEEP, 0.16)
    out = [(V * (1, -1, 1) - (0, LIFT, 0), [q[::-1] for q in F], S)]
    V, F, S = slab(rect(-CASE_X, CASE_X, CASE_Z0, CASE_Z1, 0.5), DEEP - 0.01, DEEP + WALL, 0.30, 0, 0)
    out.append((V * (1, -1, 1) - (0, LIFT, 0), [q[::-1] for q in F], S))
    return with_slots(out)


def screws():
    """The board's four screws with their washers. Slot 0."""
    one = join(moved(DG.socket_cap_screw(2.4, 3.4, detail=0.5), (0, 0, 0.44)), DG.washer(d=2.4, detail=0.5))
    return join(*[moved(one, (x, y, BOARD[1] + LIFT)) for x in (-16.0, 16.0) for y in (11.5, 23.0)])


def feet():
    """The two feet on the glass, each on its strip of tape. Slots: 0 black, 1 its cut, 2 tape."""
    out = []
    for s in (1, -1):
        x0, x1 = BLOCK_X
        line = np.array([(x0, BLOCK_Z[1]), (x0, BLOCK_Z[0] + 1.2), (x0 + 1.0, BLOCK_Z[0]), (x1, BLOCK_Z[0]), (x1, BLOCK_Z[1])]) * (s, 1)
        out.append(slab(line, 0.0, 24.0, 0.14))
        out.append(slab(rect(*sorted((s * (x0 + 0.1), s * (x1 - 0.1))), BLOCK_Z[1] - 0.002, INNER - LIFT), 0.03, 23.9, 0.02, 2, 2))
    return with_slots(out)


HINGE = np.array([-28.78, -12.4])  # where a spring bends


def spring_line(open_deg):
    """The left spring's middle line (x, z): down the foot's outer side, round its bend, in under the shoulder; opened it swings down and out."""
    still = np.array([(-28.78, -6.4), (-28.78, -9.0), (-28.78, -11.4)])
    arm = np.array([(-28.78, -12.4), (-28.62, -14.0), (-27.75, -15.55), (-26.3, -16.00), (-24.9, -15.55), (-23.9, -14.99), (-23.05, -14.90), (-22.56, -15.34)])
    a = -math.radians(open_deg)
    R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
    arm = HINGE + (arm - HINGE) @ R.T
    return cut.curve(np.concatenate([still, arm]), 8)


def spring(side, open_deg):
    """One leaf spring: a strip of steel 8 mm wide, half a millimetre thick. side: -1 left, 1 right."""
    P = spring_line(open_deg)
    n = cut.aside(P, False)
    rows = []
    for p, q in zip(P, n):
        rows.append([(p[0] + q[0] * u, y, p[1] + q[1] * u) for u, y in ((-0.25, 3.10), (-0.25, 10.90), (-0.15, 11.0), (0.15, 11.0), (0.25, 10.90), (0.25, 3.10), (0.15, 3.0), (-0.15, 3.0))])
    V, F = grid(np.array(rows), close_v=True)
    m = 8
    F = F + [tuple(range(m))[::-1], tuple((len(rows) - 1) * m + i for i in range(m))]
    return (V * (-1, 1, 1), [f[::-1] for f in F]) if side > 0 else (V, F)


def spring_screws():
    """What holds each spring to its foot. Slot 0."""
    out = []
    for s in (1, -1):
        one = DG.socket_cap_screw(2.4, 3.0, detail=0.5, axis="x")
        V, F = one
        V = np.asarray(V, float)
        if s < 0:
            V, F = V * (-1, 1, 1), [tuple(f)[::-1] for f in F]
        out.append((V + (s * (28.78 + 0.25 + LIFT), 7.0, -8.1), F))
    return join(*out)


def glass_stand():
    """Two steel posts whose lined jaws hold the slice by its ends. Slots: 0 steel, 1 rubber."""
    out = []
    for s in (1, -1):
        line = np.array([(57.2, 2.6), (57.2, 1.02), (60.9, 1.02), (60.9, -6.02), (57.2, -6.02), (57.2, -7.8), (59.0, -9.5), (59.0, FLOOR + 3.0), (54.0, FLOOR + 3.0), (54.0, STANDS), (72.0, STANDS), (72.0, FLOOR + 3.0), (66.0, FLOOR + 3.0), (66.0, 2.6)]) * (s, 1)
        out.append(slab(line, 12.0, 34.0, 0.5, 0, 0))
        out.append(slab(np.array([(57.4, 1.0), (57.4, LIFT), (60.0 + LIFT, LIFT), (60.0 + LIFT, -5.0 - LIFT), (57.4, -5.0 - LIFT), (57.4, -6.0), (60.88, -6.0), (60.88, 1.0)]) * (s, 1), 12.4, 33.6, 0.12, 1, 1))
    return with_slots(out)


def sensor_post():
    """The turned post that holds the sensor up from below (it goes with it, in its sleeve). Slot 0."""
    z = CASE_Z0 - LIFT
    return moved(lathe([(0.0, z), (8.6, z), (9.0, z - 0.4), (9.0, z - 1.8), (8.4, z - 2.2), (4.2, z - 2.8), (4.0, z - 3.4), (4.0, FLOOR + 18.0), (0.0, FLOOR + 18.0)], 48), (0, 14.0, 0))


def sleeve():
    """The post's sleeve on its foot. Slot 0."""
    loop = [(4.03, FLOOR + 40.0), (6.4, FLOOR + 40.0), (6.8, FLOOR + 39.6), (6.8, FLOOR + 5.0), (16.0, FLOOR + 4.0), (17.0, FLOOR + 3.0), (17.0, STANDS), (4.03, STANDS)]
    return moved(ring(loop, 48), (0, 14.0, 0))


def floor():
    return box((-420.0, -320.0, FLOOR - 4.0), (420.0, 420.0, FLOOR))


def backdrop():
    """A dark painted wall behind the bench, its foot swept up from the floor."""
    y, z = 300.0, FLOOR
    line = [(y - 120.0 + 120.0 * math.sin(q), z + 0.05 + 120.0 * (1 - math.cos(q))) for q in np.linspace(0, math.pi / 2, 18)] + [(y, 420.0)]
    rows = [[(x, yy, zz) for yy, zz in line] for x in np.linspace(-620, 620, 9)]
    return grid(np.array(rows))


# ---------------------------------------------------------------- water and air


def cap_radius(a, h):
    return (a * a + h * h) / (2 * h)


def drop(x, a, h, y=0.0, n=44, whole=False):
    """A raindrop sitting on the glass, a static dome of radius a and height h round (x, y): cut through its middle like the rest (or whole).
    Slots: 0 water, 1 its cut."""
    R = cap_radius(a, h)
    top = math.asin(min(1.0, a / R)) if h <= a else math.pi - math.asin(min(1.0, a / R))
    P = [(0.0, LIFT)] + [(R * math.sin(q), LIFT + h - R + R * math.cos(q)) for q in np.linspace(top, 0.0, 15)]
    P[-1] = (0.0, LIFT + h)
    if whole:
        V, F = lathe(P, n)
        return np.asarray(V, float) + (x, y, 0.0), F, [0] * len(F)
    V, F, S = half_turn(P, (x, 0.0), (0.0, 1.0), n)
    return V + (0, y, 0), F, S


def blister(r, flat=0.62, n=26):
    """An air bubble held in the cut face of the gel: a shallow dome that looks at the lens (-y), its rim on the cut (y = 0)."""
    rows = [[(r * s * math.cos(q), -0.42 * r * math.sqrt(max(0.0, 1 - s * s)), r * flat * s * math.sin(q)) for q in np.linspace(0, 2 * math.pi, n, endpoint=False)] for s in (1.0, 0.97, 0.90, 0.78, 0.60, 0.38, 0.16)]
    V, F = grid(np.array(rows), close_v=True)
    return V, F + [tuple(6 * n + i for i in range(n))]
