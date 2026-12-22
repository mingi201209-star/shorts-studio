"""EP.73. The outer CV joint, its boot, the wheel corner it lives in and the bench it is opened on, as plain numpy meshes (no Blender).

Metres. J, the joint's centre, is the origin of every joint part; the half shaft runs along +x (inboard), the wheel along -x. phi is
measured from +y towards +z: a point is (x, h cos phi, h sin phi). The wheel, the hub and the outer race steer about the vertical
through J, as on a car whose joint sits on the steering axis.
Sizes: a six-ball Rzeppa joint of a compact car (16 mm balls on a 56 mm circle, 86 mm bell, 27 mm bar), a 195/65 R15 tyre."""

from __future__ import annotations

import functools
import math

import numpy as np

from benchmarks.muffler_drain.muffler_geom import ball, box, grid, join, lathe, moved, prism, ring, rot, solid, sweep

LIFT = 0.0002  # seated faces sit a fifth of a millimetre apart (touching, never crossing)
TYRE_R = 0.317
AXLE_Z = TYRE_R + LIFT  # J over the road, on the car
BENCH_Z = 0.170  # J over the road, on the bench rig
N_BALLS = 6
PITCH_R, BALL_R = 0.0280, 0.0080
RACE_R, CAGE_IN, CAGE_OUT, CUP_R = 0.0243, 0.0246, 0.0312, 0.0315
RACE_X = 0.0105
TRACK = 1.035  # the Gothic arch's radius over the ball's
WEAR_M = 0.00075  # how much a fully worn track has opened
LIP = 0.00011  # softness of the edge between a groove and the bell's sphere (about a third of a millimetre wide)
MOUTH_X, BACK_X = 0.0165, -0.0235
CUFF_R, SEAT_R, BAR_R = 0.0425, 0.0145, 0.0135  # the boot's two seats and the bar between them
BOOT0, BOOT_L = 0.0040, 0.1180  # where the boot's big cuff starts, and its length along the shaft
CUFF_A, CUFF_B = 0.0165, 0.1040  # the pleats run between these
PLEATS, BOOT_WALL = 6, 0.0021
TEAR_PLEAT = 2  # the valley that tears: between the second and third rib from the wheel
TEAR_HALF = math.radians(66)
PULL = 0.0098  # how far along the boot an opening tear pushes the pleats beside it
NPHI = 132


# ---------------------------------------------------------------- the ball tracks


def track_radius(n, sign, wear=0.0):
    """Distance from J of a track's surface in the direction whose share across the track is n. sign +1: the outer race's track,
    -1: the inner race's. A Gothic arch: two arcs a little larger than the ball that touch it at 45 degrees (JTEKT 1013E)."""
    rg = TRACK * BALL_R + wear * WEAR_M
    h = (TRACK * BALL_R - BALL_R - 0.00010) * math.sqrt(0.5)  # (wear opens the arch, it does not move the arcs' centres)
    n = np.abs(np.asarray(n, float))
    q = np.sqrt(np.clip(1 - n * n, 0, 1))
    cr, cn = PITCH_R - sign * h, -h
    b = cr * q + cn * n
    d = b * b - (cr * cr + cn * cn - rg * rg)
    out = b + sign * np.sqrt(np.clip(d, 0, None))
    return np.where(d > 0, out, 0.0 if sign > 0 else 1.0)


def _off(phi):
    """Angle to the nearest track (six, the first at phi = 0)."""
    k = 2 * math.pi / N_BALLS
    return (np.asarray(phi) + k / 2) % k - k / 2


def race_surface(x, phi, sign, wear=0.0):
    """Radius h(x, phi) of a race's face: its sphere with the six tracks cut in."""
    x, phi = np.broadcast_arrays(np.asarray(x, float), np.asarray(phi, float))
    R = CUP_R if sign > 0 else RACE_R
    h = np.sqrt(R * R - x * x)
    for _ in range(12):
        lam = np.arctan2(x, h)
        t = track_radius(np.cos(lam) * np.sin(_off(phi)), sign, wear)
        # (the bell's groove edges carry the fine chamfer they are ground with, so each one catches its own line of light)
        rho = LIP * np.logaddexp(R / LIP, t / LIP) if sign > 0 else np.minimum(R, t)
        h = np.sqrt(np.clip(rho * rho - x * x, 1e-8, None))
    return h


def track_band(phi):
    """0..1: how close a face point is to the line the ball loads (either side of the track, near 45 degrees)."""
    t = np.abs(_off(phi)) * PITCH_R / BALL_R
    return np.exp(-(((t - 0.62) / 0.26) ** 2))


def around(x, h, phi):
    x, h, phi = np.broadcast_arrays(x, h, phi)
    return np.stack([x, h * np.cos(phi), h * np.sin(phi)], -1)


CUP_ROWS = np.linspace(BACK_X, MOUTH_X, 61)
CUP_BACK = 3  # rows on the bell's flat floor before the ball side starts: its middle, and the floor's edge where the wall rises


CUP_OUT = ((0.0182, 0.0325), (0.0194, 0.0360), (0.0197, 0.0385), (0.0196, 0.0405), (0.0188, 0.0420), (0.0175, CUFF_R), (0.0030, CUFF_R),
           (0.0022, 0.0431), (-0.0100, 0.0431), (-0.0200, 0.0430), (-0.0270, 0.0408), (-0.0330, 0.0360), (-0.0372, 0.0290), (-0.0395, 0.0220))
STUB = ((-0.0410, 0.0172), (-0.0430, 0.0150), (-0.0560, 0.0138), (-0.1000, 0.0136), (-0.1040, 0.0122))


HALF_TRACK = np.linspace(0, math.pi / N_BALLS, 301)


@functools.lru_cache(maxsize=8)
def _cup_wall(wear):
    """The ball side's radii on half a groove's share of the ring (it repeats, mirrored, twelve times): (rows, HALF_TRACK)."""
    return race_surface(CUP_ROWS[:, None], HALF_TRACK[None, :], 1, wear)


def cup_wall(phis, wear=0.0):
    a = np.abs(_off(phis))
    return [np.interp(a, HALF_TRACK, row) for row in _cup_wall(round(float(wear), 6))]


def cup_points(phis, turn=0.0, wear=0.0, stub=True):
    """The outer race's section loop at every phi: the ball side, the mouth, the bell, (the stub shaft). turn: the metal's own angle."""
    wall = cup_wall(phis - turn, wear)
    rows = [np.full_like(phis, 0.0005), wall[0] - 0.0050, wall[0] - 0.0004] + wall
    xs = [BACK_X - 0.0004] * CUP_BACK + list(CUP_ROWS)
    out = CUP_OUT + (STUB if stub else ((-0.0395, 0.0150),))
    end = out[-1][0]
    for x, h in out:
        xs.append(x)
        rows.append(np.full_like(phis, h))
    xs.append(end)
    rows.append(np.full_like(phis, 0.0005))
    return np.stack([around(x, h, phis) for x, h in zip(xs, rows)])


def cup():
    phis = np.linspace(0, 2 * math.pi, 192, endpoint=False)
    return grid(cup_points(phis), close_u=True, close_v=True)


def cup_attr(phis, stub):
    """The wear band on the ball side's rows, 0 elsewhere."""
    n = CUP_BACK + len(CUP_ROWS) + len(CUP_OUT) + (len(STUB) if stub else 1) + 1
    a = np.zeros((n, len(phis)))
    a[CUP_BACK:CUP_BACK + len(CUP_ROWS)] = track_band(phis)
    return a


def cup_land(phis):
    """0..1 on the cut bell's points: 1 on the sphere between the grooves and on the floor, 0 inside a groove (no ball ever runs on a land)."""
    a = np.zeros((CUP_BACK + len(CUP_ROWS) + len(CUP_OUT) + 2, len(phis)))
    a[:CUP_BACK] = 1.0
    for i, (x, h) in enumerate(zip(CUP_ROWS, cup_wall(phis))):
        lam = np.arctan2(x, h)
        a[CUP_BACK + i] = np.clip((CUP_R - track_radius(np.cos(lam) * np.sin(_off(phis)), 1)) / 0.00025 + 0.5, 0, 1)
    return a


def cut_phis(n=640):
    """The part of the bell that is left once the window facing the camera (-y, from 28 degrees below to 100 above) is sawn out."""
    a, b = math.radians(-152), math.radians(80)
    return np.linspace(a, b, n)


def cut_cup_points(turn=0.0, wear=0.0):
    return cup_points(cut_phis(), turn, wear, stub=False).reshape(-1, 3)


def cut_cup():
    """The outer race with a window sawn out: the saw cut stays put and the tracks turn through it (a cutaway convention)."""
    phis = cut_phis()
    P = cup_points(phis, stub=False)
    V, F = grid(P, close_u=True)
    m, n = P.shape[:2]
    # the two sawn faces, laced from the ball side to the outside so that they follow the tracks exactly
    a, b = 0, m - 1
    lace = []
    while b - a > 1:
        if b - 1 == a or P[a + 1, 0, 0] <= P[b - 1, 0, 0] and a < CUP_BACK + len(CUP_ROWS) - 1:
            lace.append((a, a + 1, b))
            a += 1
        else:
            lace.append((a, b - 1, b))
            b -= 1
    F += [tuple(i * n for i in q) for q in lace] + [tuple(i * n + n - 1 for i in q)[::-1] for q in lace]
    return V, F


def stub():
    """The cut bell's own stub shaft, splined, turning while the saw cut stays put."""
    prof = [(0.0005, -0.0396), (0.0150, -0.0396), (0.0172, -0.0410), (0.0150, -0.0430), (0.0138, -0.0560), (0.0138, -0.0850)]
    core = lathe([(h, x) for h, x in prof] + [(0.0126, -0.0852), (0.0126, -0.1040)], n=48, axis="x")
    teeth = [_tooth(0.0126, 0.0137, -0.0995, -0.0870, 2 * math.pi * k / 30, 0.0008) for k in range(30)]
    flange = ring([(0.0139, -0.0605), (0.0215, -0.0605), (0.0225, -0.0595), (0.0225, -0.0560), (0.0139, -0.0560)], n=64, axis="x")
    return join(core, flange, *teeth)


def _tooth(r0, r1, x0, x1, a, half):
    V = [(x, r, s * half * (1.0 if r == r0 else 0.45)) for x in (x0, x1) for r, s in ((r0 - 0.0004, -1), (r1, -1), (r1, 1), (r0 - 0.0004, 1))]
    F = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    return moved((np.array(V), F), R=rot("x", a))


def inner_race():
    """The star: a sphere's middle with six tracks, on the shaft's splined end."""
    phis = np.linspace(0, 2 * math.pi, 192, endpoint=False)
    xs = np.linspace(-RACE_X, RACE_X, 19)
    rows = [np.full_like(phis, 0.0127)] + [race_surface(x, phis, -1) - (0.0006 if abs(x) == RACE_X else 0.0) for x in xs] + [np.full_like(phis, 0.0127)]
    P = np.stack([around(x, h, phis) for x, h in zip([xs[0]] + list(xs) + [xs[-1]], rows)])
    return grid(P, close_u=True, close_v=True)


def race_attr():
    phis = np.linspace(0, 2 * math.pi, 192, endpoint=False)
    a = np.zeros((21, 192))
    a[1:-1] = track_band(phis)
    return a.ravel()


def _weld(P, F, tol=1e-7):
    _, first, back = np.unique(np.round(P / tol).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    back = back.ravel()
    G = [tuple(dict.fromkeys(int(back[i]) for i in q)) for q in F]
    return P[first], [q for q in G if len(q) > 2]


CAGE_X = 0.0128


def cage(broken=False):
    """The ball cage: a spherical shell with six windows. A window grips its ball along the axis and leaves it room round the ring."""
    k = 2 * math.pi / N_BALLS
    half = k / 2 * PITCH_R
    wa, wc, m = BALL_R + 0.00012, BALL_R + 0.0014, 12
    a = np.linspace(-1, 1, m + 1)[:-1]
    E = np.concatenate([np.stack([a * CAGE_X, 0 * a - half], 1), np.stack([0 * a + CAGE_X, a * half], 1),
                        np.stack([-a * CAGE_X, 0 * a + half], 1), np.stack([0 * a - CAGE_X, -a * half], 1)])
    t = np.arctan2(E[:, 1] / half, E[:, 0] / CAGE_X)
    r = (np.abs(np.cos(t) / wa) ** 5 + np.abs(np.sin(t) / wc) ** 5) ** (-1 / 5)
    H = np.stack([r * np.cos(t), r * np.sin(t)], 1)
    n = len(E)
    rings = [E * (1 - s) + H * s for s in (0, 0.35, 0.7, 0.93, 1.0)]
    sector = np.concatenate(rings)
    SF = [(i * n + q, i * n + (q + 1) % n, (i + 1) * n + (q + 1) % n, (i + 1) * n + q) for i in range(4) for q in range(n)]
    P = np.concatenate([sector + (0, j * 2 * half) for j in range(N_BALLS)])
    F = [tuple(i + j * len(sector) for i in q) for j in range(N_BALLS) for q in SF]
    if broken:  # one web between two windows has snapped away
        c = np.array([P[list(q)].mean(0) for q in F])
        F = [q for q, (x, s) in zip(F, c) if not (abs(s - 5 * half) < 0.0062 + 0.0009 * math.sin(900 * x) and abs(x) < 0.0082)]
    full = N_BALLS * 2 * half
    P[:, 1] = np.where(np.isclose(P[:, 1], full - half), -half, P[:, 1])  # (the ring closes on itself)
    P, F = _weld(P, F)
    phi = P[:, 1] / PITCH_R

    def at(R):
        return around(P[:, 0], np.sqrt(R * R - P[:, 0] ** 2), phi)
    return solid(at(CAGE_OUT), at(CAGE_IN), F)


def ball_mesh():
    return ball(BALL_R, 44, 30)


# ---------------------------------------------------------------- the half shaft


SHAFT_X1 = 0.372


def half_shaft():
    prof = [(0.0100, -0.0150), (0.0118, -0.0140), (0.0118, -0.0126), (0.0105, -0.0125), (0.0105, -0.0112), (0.0125, -0.0110), (0.0125, 0.0300),
            (0.0135, 0.0320), (0.0135, 0.1040), (SEAT_R, 0.1062), (SEAT_R, 0.1235), *[(0.0135, x) for x in np.linspace(0.1255, 0.2490, 20)], (SEAT_R, 0.2510),
            (SEAT_R, 0.2680), (0.0135, 0.2700), (0.0135, SHAFT_X1), (0.0120, SHAFT_X1 + 0.0015)]
    bar = lathe(prof, n=64, axis="x")
    clip = ring([(0.0106, -0.0124), (0.0126, -0.0124), (0.0126, -0.0113), (0.0106, -0.0113)], n=64, axis="x")
    return join(bar, clip)


PAINT = (0.206, 0.236, math.radians(34))  # the assembly line's paint dab on the bar: x from, x to, half its angle


def paint_dab(x0=PAINT[0], x1=PAINT[1], half=PAINT[2], r=BAR_R, seed=3):
    """A brushed dab with a ragged edge, a tenth of a millimetre proud of the bar."""
    a = np.linspace(-1, 1, 25)
    u = np.linspace(0, 1, 13)
    U, A = np.meshgrid(u, a, indexing="ij")
    edge = 1 - 0.16 * np.abs(np.sin(7.3 * U * 3 + seed)) * np.abs(A) ** 6
    x = x0 + (x1 - x0) * U + 0.0016 * np.sin(5 * A + seed) * (2 * U - 1)
    phi = half * A * edge
    top, bot = around(x, r + 0.00010, phi), around(x, r - 0.0003, phi)
    _, F = grid(top)
    return solid(top.reshape(-1, 3), bot.reshape(-1, 3), F)


# ---------------------------------------------------------------- the boot


def _smooth(u):
    u = np.clip(u, 0, 1)
    return u * u * (3 - 2 * u)


def boot_profile(rows=17):
    """The boot's wall along its length: (u along the axis, radius of the wall's middle, crease 0..1 in a valley and -1..0 on a rib's crown), every pleat a
    rounded fold."""
    big, small = CUFF_R + LIFT + BOOT_WALL / 2, SEAT_R + LIFT + BOOT_WALL / 2
    p = np.linspace(0, 2 * math.pi * PLEATS, PLEATS * rows + 1)[1:-1]
    p = p + 0.24 * np.sin(2 * (p - math.pi / 2))  # (twice as many rows round a crown and in a fold as on the straight walls)
    v = p / p[-1] * (p[-1] / (2 * math.pi * PLEATS))
    peak = 0.0470 + (0.0235 - 0.0470) * v ** 0.92
    dale = 0.0352 + (0.0172 - 0.0352) * v ** 0.88
    s = np.sin(p - math.pi / 2)
    k = np.where(s > 0, 0.72, 0.95)  # a rib's crown is moulded round, a valley folds tight
    fold = np.arcsin(k * s) / np.arcsin(k)  # -1 in a valley, +1 on a rib, walls straight between
    r = (peak + dale) / 2 + (peak - dale) / 2 * fold
    lean = 0.0003 * np.sin(2 * (p - math.pi / 2))  # the walls stand a little steeper near the rib's crown (more would pinch it to a ridge)
    u = CUFF_A + (CUFF_B - CUFF_A) * v + lean
    ease_in = _smooth(p / 1.6)
    r = big + (r - big) * ease_in
    ease_out = _smooth((p[-1] - p) / 1.6)
    r = small + (r - small) * ease_out
    crease = np.clip(-fold, 0, 1) ** 3 - np.clip(fold, 0, 1) ** 3
    U = np.concatenate([np.linspace(0, CUFF_A - 0.0006, 7), u, np.linspace(CUFF_B + 0.0006, BOOT_L, 7)])
    R = np.concatenate([np.full(7, big), r, np.full(7, small)])
    C = np.concatenate([np.zeros(7), crease, np.zeros(7)])
    # the cuffs' little retaining lips, either side of the clamp
    R[0] += 0.0006
    R[-1] += 0.0006
    return U, R, C


def _tear_row(U, R):
    p = (CUFF_A + (CUFF_B - CUFF_A) * TEAR_PLEAT / PLEATS)
    near = np.flatnonzero(abs(U - p) < 0.007)
    return int(near[np.argmin(R[near])])


def tear_shape(phi, amount):
    """Half the tear's opening (m, along the boot) at angles measured from its middle; ragged, widest in the middle, zero past its ends."""
    q = np.asarray(phi) / (TEAR_HALF * (0.30 + 0.70 * min(1.0, amount)))
    lens = np.clip(1 - q * q, 0, None) ** 0.75
    rag = 1 + 0.20 * np.sin(9 * q + 1) + 0.13 * np.sin(23 * q) + 0.08 * np.sin(51 * q + 2)
    return 0.0062 * amount * lens * rag


class Boot:
    """The boot's wall in its own coordinates, and the map that bends it between the steered bell and the straight shaft."""

    def __init__(self, torn=False, split=False, cut=False):
        self.torn, self.split, self._walls = torn or split, split, {}
        U, R, C = boot_profile()
        if self.torn:  # the torn valley's row twice: the two lips
            k = _tear_row(U, R)
            U, R, C = (np.insert(a, k, a[k]) for a in (U, R, C))
            self.k = k
            along = np.append(0.0, np.cumsum(np.hypot(np.diff(U), np.diff(R))))
            self.arc = np.abs(along - along[k])  # (metres of rubber from the tear)
        self.U, self.R, self.C = U, R, C
        self.phi = np.linspace(-math.pi, math.pi, NPHI, endpoint=False)
        if self.torn:  # finer where it tears
            w = np.linspace(-1, 1, NPHI, endpoint=False)
            self.phi = math.pi * (0.55 * w + 0.45 * w ** 3)
        self.shape = (len(U), len(self.phi))
        keep = np.ones((len(U) - 1, len(self.phi)), bool)
        if self.torn:
            mid = (self.phi + np.append(self.phi[1:], math.pi)) / 2
            keep[self.k] = False if split else abs(mid) > TEAR_HALF
        nu, nv = self.shape
        F = [(i * nv + j, i * nv + (j + 1) % nv, (i + 1) * nv + (j + 1) % nv, (i + 1) * nv + j) for i, j in zip(*np.nonzero(keep))]
        A, B = self.skins(0.0, 0.0, 0.0)
        self.outer_faces = len(F)
        self.F = solid(A, B, F)[1]
        self.n = nu * nv
        # (solid drops nothing here: every point is used)
        self.fmat = [1 if min(q) < self.n <= max(q) else 0 for q in self.F]

    def wall(self, tear):
        """The wall for this opening (kept: a shot asks for the same one many times)."""
        key = round(float(tear), 6)
        if key not in self._walls:
            if len(self._walls) > 40:
                self._walls.clear()
            self._walls[key] = self._wall(key)
        return self._walls[key]

    def _wall(self, tear):
        """(u, r) of the wall's middle at every (row, phi), the lips drawn back and curled."""
        U, R = (np.repeat(a[:, None], len(self.phi), 1) for a in (self.U, self.R))
        if self.torn:
            i = np.arange(len(self.U))[:, None]
            open_ = tear_shape(self.phi[None, :], tear) + (0.0025 * tear * (1 + 0.5 * np.sin(17 * self.phi)) if self.split else 0.0)
            side = np.where(i <= self.k, -1.0, 1.0)
            # (by distance along the boot, not by rows: the next rib is pushed along whole, its crown is never folded over itself)
            pull = np.exp(-(((self.U - self.U[self.k]) / PULL) ** 2))[:, None]
            U = U + side * open_ * pull
            curl = np.exp(-((self.arc / 0.0026) ** 2))[:, None] * open_ * (0.55 + 0.35 * np.sin(11 * self.phi + side))
            R = R + curl
        return U, R

    def skins(self, tear, steer, turn, slide=0.0, twist=None):
        U, R = self.wall(tear)
        dU, dR = np.gradient(U, axis=0), np.gradient(R, axis=0)
        if self.torn:  # the lips are ends, not a fold
            for a, X in ((dU, U), (dR, R)):
                a[self.k], a[self.k + 1] = X[self.k] - X[self.k - 1], X[self.k + 2] - X[self.k + 1]
        n = np.hypot(dU, dR) + 1e-12
        t = np.full(self.shape, BOOT_WALL / 2)
        if self.torn and tear > 0:  # drawn thin where it gave way
            i = np.arange(len(self.U))[:, None]
            t = t * (1 - 0.45 * np.exp(-((self.arc / 0.0014) ** 2))[:, None] * (tear_shape(self.phi, 1.0) > 0))
        phi = np.broadcast_to(self.phi, self.shape)
        turns = np.full(self.shape, float(turn))
        if twist is not None:
            turns[: self.k + 1] = twist
        A = self.place(U - dR / n * t, R + dU / n * t, phi + turns, steer, slide)
        B = self.place(U + dR / n * t, R - dU / n * t, phi + turns, steer, slide)
        return A.reshape(-1, 3), B.reshape(-1, 3)

    @staticmethod
    def place(U, R, phi, steer, slide=0.0):
        """Boot coordinates to J's frame: the big cuff is carried by the bell, the small one by the shaft, the pleats bend between."""
        U = np.asarray(U, float)
        c, tan = spine(U, steer)
        e = np.stack([-tan[..., 1], tan[..., 0], np.zeros_like(tan[..., 0])], -1)
        z = np.array([0.0, 0.0, 1.0])
        P = c + (R * np.cos(phi))[..., None] * e + (R * np.sin(phi))[..., None] * z
        # a folded valley comes to lie against the bar and rides over it, never into it
        h = np.hypot(P[..., 1], P[..., 2]) + 1e-9
        d = h - (BAR_R + 0.0009)
        over = 0.5 * (np.sqrt(d * d + 0.0012 ** 2) - d) * np.clip((CUFF_B - 0.004 - U) / 0.008, 0, 1) * np.clip((U - 0.020) / 0.010, 0, 1)
        P[..., 1:] *= ((h + over) / h)[..., None]
        return P + np.array([slide, 0.0, 0.0])

    def points(self, tear=0.0, steer=0.0, turn=0.0, slide=0.0, twist=None):
        return np.concatenate(self.skins(tear, steer, turn, slide, twist))

    def on_wall(self, row, phi, proud, tear, steer, turn, slide=0.0):
        """Points on the wall by (row, phi), proud of the outer skin (attached grit, fibres, films ride on the boot by it)."""
        u, r, phi = self.on_skin(row, phi, proud, tear)
        return self.place(u, r, phi + turn, steer, slide)

    def on_skin(self, row, phi, proud, tear):
        """The same points in the boot's own (u, r, phi)."""
        U, R = self.wall(tear)
        j = np.argmin(abs(np.asarray(phi)[:, None] - self.phi[None, :]), 1)
        u, r = U[row, j], R[row, j]
        dU, dR = np.gradient(U, axis=0)[row, j], np.gradient(R, axis=0)[row, j]
        n = np.hypot(dU, dR) + 1e-12
        t = BOOT_WALL / 2 + np.asarray(proud)
        return u - dR / n * t, r + dU / n * t, np.asarray(phi)


def spine(U, steer):
    """The boot's centre line at u, and its direction."""
    U = np.asarray(U, float)
    dx, dy = math.cos(steer), math.sin(steer)
    a0, a3 = BOOT0 + CUFF_A, BOOT0 + CUFF_B
    p0, p3 = (a0 * dx, a0 * dy), (a3, 0.0)
    pull = 0.36 * math.hypot(p3[0] - p0[0], p3[1] - p0[1])
    p1, p2 = (p0[0] + dx * pull, p0[1] + dy * pull), (p3[0] - pull, 0.0)
    s = np.clip((U - CUFF_A) / (CUFF_B - CUFF_A), 0, 1)
    q = 1 - s
    w = q * q * q, 3 * s * q * q, 3 * s * s * q, s * s * s
    v = 3 * q * q, 6 * s * q, 3 * s * s
    big, small = U <= CUFF_A, U >= CUFF_B
    c, t = np.zeros(U.shape + (3,)), np.zeros(U.shape + (3,))
    for k, (straight, flat) in enumerate(((dx, 1.0), (dy, 0.0))):
        P = p0[k], p1[k], p2[k], p3[k]
        bent = sum(a * b for a, b in zip(w, P))
        c[..., k] = np.where(big, straight * (BOOT0 + U), np.where(small, flat * (BOOT0 + U), bent))
        t[..., k] = sum(a * (P[i + 1] - P[i]) for i, a in enumerate(v))
    n = np.hypot(t[..., 0], t[..., 1])
    for k, (straight, flat) in enumerate(((dx, 1.0), (dy, 0.0))):
        t[..., k] = np.where(big, straight, np.where(small, flat, t[..., k] / n))
    return c, t


def boot_fields(B: Boot):
    """Per-vertex numbers for the rubber: crease (0..1, where it cracks), crown (0..1, the rib's top, rubbed clean) and grease (0..1, the film thrown out of the tear)."""
    nu, nv = B.shape
    crease = np.repeat(np.clip(B.C, 0, 1)[:, None], nv, 1)
    crown = np.repeat(np.clip(-B.C, 0, 1)[:, None], nv, 1)
    grease = np.zeros(B.shape)
    if B.torn:
        d = np.arange(nu)[:, None] - B.k
        over = np.clip(1.15 - np.abs(B.phi) / TEAR_HALF, 0, 1)
        smear = np.clip(1.6 - np.abs(B.phi - 0.35) / TEAR_HALF, 0, 1)
        grease = np.exp(-((d / 9.0) ** 2)) * over + 0.75 * np.exp(-(((d - 6) / 22.0) ** 2)) * smear
        grease = np.clip(grease * (0.86 + 0.25 * np.sin(13 * B.phi + 0.21 * d)), 0, 1)
    inner = np.clip(grease * 1.6 + (0.85 if B.torn else 0.0), 0, 1)
    return {"crease": np.concatenate([crease.ravel(), 0 * crease.ravel()]), "crown": np.concatenate([crown.ravel(), 0 * crown.ravel()]),
            "grease": np.concatenate([grease.ravel(), inner.ravel()])}


FIBRES, FIBRE_K = 120, 5


def fibre_seeds():
    rng = np.random.default_rng(731)
    side = rng.integers(0, 2, FIBRES)
    return dict(side=side, phi=rng.uniform(-0.93, 0.93, FIBRES) * TEAR_HALF, long=rng.uniform(0.0007, 0.0030, FIBRES), lean=rng.uniform(-0.9, 0.9, FIBRES),
                lift=rng.uniform(-0.6, 1.0, FIBRES), r=rng.uniform(0.00007, 0.00017, FIBRES), deep=rng.uniform(-0.0014, 0.0, FIBRES))


def fibre_points(B: Boot, tear, steer, turn):
    """Torn threads of rubber and cord standing out of the two lips."""
    s = fibre_seeds()
    row = np.where(s["side"] == 0, B.k, B.k + 1)
    root = B.on_wall(row, s["phi"], s["deep"], tear, steer, turn)
    back = B.on_wall(np.where(s["side"] == 0, B.k - 2, B.k + 3), s["phi"], s["deep"], tear, steer, turn)
    out = root - back
    out /= np.linalg.norm(out, axis=1)[:, None] + 1e-9
    top = B.on_wall(row, s["phi"], s["deep"] + 0.001, tear, steer, turn) - root
    top /= np.linalg.norm(top, axis=1)[:, None] + 1e-9
    side = np.cross(out, top)
    L = (s["long"] * min(1.0, tear * 1.4))[:, None]
    q = np.linspace(0, 1, FIBRE_K)[:, None, None]
    P = root + L * q * (out + 0.7 * s["lean"][:, None] * side * q + 0.9 * s["lift"][:, None] * top * q)
    P = P - out * 0.0003
    h = np.hypot(P[..., 1], P[..., 2])[..., None]
    P[..., 1:] *= np.maximum(h, BAR_R + 0.0006) / h  # (they bend round the bar)
    return tubes(np.swapaxes(P, 0, 1), s["r"][:, None] * (1 - 0.75 * np.linspace(0, 1, FIBRE_K))[None, :], 5)


def tubes(paths, radii, sides=8):
    """Points of many round strands: paths (N, K, 3), radii (N, K) -> (N K sides, 3), in the order tube_faces() names them."""
    P = np.asarray(paths, float)
    T = np.gradient(P, axis=1)
    T /= np.linalg.norm(T, axis=2, keepdims=True) + 1e-12
    ref = np.where(np.abs(T[..., 2:3]) < 0.8, np.array([0, 0, 1.0]), np.array([1.0, 0, 0]))
    u = np.cross(T, ref)
    u /= np.linalg.norm(u, axis=2, keepdims=True) + 1e-12
    w = np.cross(T, u)
    a = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    V = P[:, :, None] + np.asarray(radii)[:, :, None, None] * (np.cos(a)[:, None] * u[:, :, None] + np.sin(a)[:, None] * w[:, :, None])
    return V.reshape(-1, 3)


def tube_faces(n, k, sides=8):
    F = []
    for i in range(n):
        o = i * k * sides
        for j in range(k - 1):
            for s in range(sides):
                a, b = o + j * sides + s, o + j * sides + (s + 1) % sides
                F.append((a, b, b + sides, a + sides))
        F.append(tuple(o + s for s in range(sides))[::-1])
        F.append(tuple(o + (k - 1) * sides + s for s in range(sides)))
    return F


# ---------------------------------------------------------------- the clamps


EAR = ((-6.2, 0.35), (-4.0, 0.40), (-2.3, 0.9), (-1.7, 2.2), (-2.5, 4.3), (-2.2, 5.9), (-1.0, 6.7), (1.0, 6.7), (2.2, 5.9), (2.5, 4.3), (1.7, 2.2),
       (2.3, 0.9), (4.0, 0.40), (6.2, 0.35))


def clamp(r, x0, x1):
    """A stainless band pulled tight by a crimped ear: the band, the pinched loop, the overlapped tail with its two hooks."""
    t = 0.0007
    band = ring([(r, x0), (r + t * 0.8, x0), (r + t, x0 + 0.0003), (r + t, x1 - 0.0003), (r + t * 0.8, x1), (r, x1)], n=120, axis="x")
    mid, w = (x0 + x1) / 2, (x1 - x0) * 0.40
    out = np.array(EAR) / 1000 * (0.82 if r < 0.03 else 1.0)
    if r < 0.03:
        out[:, 1] -= 0.00008
    ang = out[:, 0] / (r + t)
    path = np.stack([(r + t + out[:, 1]) * np.sin(ang), (r + t + out[:, 1]) * np.cos(ang)], 1)
    d = np.gradient(path, axis=0)
    nrm = np.stack([-d[:, 1], d[:, 0]], 1) / np.linalg.norm(d, axis=1)[:, None]
    loop = np.concatenate([path + nrm * 0.00035, (path - nrm * 0.00035)[::-1]])
    V, F = prism([tuple(p) for p in loop], mid - w, mid + w)
    ear = V[:, [2, 1, 0]], F  # (the loop stands at phi = 0: +y; tangential is z)
    a = np.linspace(math.radians(22), math.radians(74), 16)
    top, bot = (np.stack([around(x, r + t + q, a) for x in np.linspace(mid - w * 0.8, mid + w * 0.8, 3)]) for q in (0.0006, -0.0002))
    tail = solid(top.reshape(-1, 3), bot.reshape(-1, 3), grid(top)[1])
    hooks = [moved(box((mid - 0.0011, r + t + 0.0004, -0.0007), (mid + 0.0011, r + t + 0.0014, 0.0007), 0.0003), R=rot("x", math.radians(k))) for k in (38, 56)]
    return join(band, ear, tail, *hooks)


BIG_CLAMP = (CUFF_R + 2 * LIFT + BOOT_WALL, BOOT0 + 0.0036, BOOT0 + 0.0126)
SMALL_CLAMP = (SEAT_R + 2 * LIFT + BOOT_WALL, BOOT0 + CUFF_B + 0.0030, BOOT0 + CUFF_B + 0.0100)


# ---------------------------------------------------------------- grease, grit


def grease_pack(fill, turn):
    """The grease packed round the balls, seen in the sawn window: a thick plug pushed in from the bell's closed end that stands up
    past the cage first and then spreads over the balls, until they are half drowned. Fat folds, a ragged, drawn-out edge."""
    fill = float(np.clip(fill, 0.0, 1.0))
    lift = min(1.0, fill / 0.50)
    lift, spread = lift * lift * (3 - 2 * lift), fill * fill * (3 - 2 * fill)
    s, q = np.meshgrid(np.linspace(-1, 1, 44), np.linspace(-1, 1, 96), indexing="ij")
    ragged = 0.050 * np.sin(5.0 * s + 0.7) + 0.030 * np.sin(11.0 * s + 2.0)
    P = math.radians(-215) - (q + ragged * np.abs(q) ** 3) * math.radians(55) * (0.72 + 0.28 * spread)
    front = 0.0126 - 0.0100 * (1 - spread) + 0.0016 * np.sin(5 * P + 0.6) + 0.0007 * np.sin(11 * P + 2.0)
    X = -0.0225 + (front + 0.0225) * (s + 1) / 2
    fold = 1 - np.abs(np.sin(120 * X + 2.2 * P + 0.7 * np.sin(4 * P) + 0.4))  # a soft crest where one dollop meets the next
    lobes = 0.0016 * fold + 0.0009 * np.sin(9 * P - 260 * X + 1.3) + 0.0005 * np.sin(19 * P + 330 * X)
    off = _off(P - turn)
    ball, lip = np.cos(off) ** 40, np.exp(-(((np.abs(off) - 0.30) / 0.10) ** 2))
    body = 0.0192 + 0.0146 * lift + lobes * (0.30 + 0.70 * lift) + 0.0006 * lip - 0.0020 * ball
    dome = np.clip(1 - np.abs(s) ** 5, 0, 1) ** 0.5 * np.clip(1 - np.abs(q) ** 7, 0, 1) ** 0.5
    top = 0.0339 + 0.0022 * np.clip(1 - np.abs(q) ** 4, 0, 1)  # (it may stand proud in the middle of the window, not at the sawn edges)
    soft = top - 0.0006 * np.log1p(np.exp(np.clip((top - body) / 0.0006, -30, 30)))
    h = 0.0160 + (soft - 0.0160) * dome
    top, bot = around(X, h, P), around(X, np.full_like(h, 0.0150), P)
    return np.concatenate([top.reshape(-1, 3), bot.reshape(-1, 3)])


def grease_faces():
    top = np.zeros((44, 96, 3))
    top[..., 0], top[..., 1] = np.meshgrid(np.arange(44.0), np.arange(96.0), indexing="ij")
    A = top.reshape(-1, 3)
    return solid(A + (0, 0, 1), A, grid(top)[1])[1]


def rock(seed, r):
    """One grain: a ball pushed in by a few random planes."""
    rng = np.random.default_rng(seed)
    V, F = ball(1.0, 9, 6)
    for _ in range(7):
        n = rng.normal(size=3)
        n /= np.linalg.norm(n)
        d = V @ n
        V = V - np.outer(np.clip(d - rng.uniform(0.55, 0.85), 0, None), n)
    return V * r * rng.uniform(0.75, 1.25, 3), F


GRAINS = 170


def grain_set(n=GRAINS, seed=5):
    """(rest points (n, m, 3), faces of all of them): sand from 0.25 to 0.9 mm."""
    rng = np.random.default_rng(seed)
    made = [rock(seed * 1000 + i, 0.5 * 0.00025 * (3.6 ** rng.random())) for i in range(n)]
    m = len(made[0][0])
    return np.array([v for v, _ in made]), [tuple(i + k * m for i in q) for k in range(n) for q in made[0][1]]


# ---------------------------------------------------------------- the wheel end (steers with the wheel)


def limb(path, radii, n=18, flat=1.0):
    """A cast arm: round sections of changing radius along a polyline, capped."""
    P = np.asarray(path, float)
    q = np.linspace(0, 1, len(P))
    k = np.linspace(0, 1, 6 * (len(P) - 1) + 1)
    # a smooth path through the points
    fine = np.stack([np.interp(k, q, P[:, i]) for i in range(3)], 1)
    for _ in range(3):
        fine[1:-1] = 0.25 * fine[:-2] + 0.5 * fine[1:-1] + 0.25 * fine[2:]
    V, F = sweep(fine, 1.0, n)
    r = np.interp(k, q, radii)
    c = np.repeat(fine, n, 0)
    V = c + (V - c) * np.repeat(r, n)[:, None] * (1.0, 1.0, flat)
    return V, F


def tyre():
    """195/65 R15: sidewalls with their rim guard and rings, a real tread cut from the rubber."""
    prof = [(-0.0880, 0.1990), (-0.0940, 0.2070), (-0.0965, 0.2150), (-0.0935, 0.2190), (-0.0985, 0.2300), (-0.1010, 0.2450), (-0.1005, 0.2470),
            (-0.1012, 0.2490), (-0.0990, 0.2700), (-0.0975, 0.2720), (-0.0975, 0.2760), (-0.0940, 0.2900), (-0.0880, 0.3040), (-0.0800, 0.3105)]
    tread = [(x, TYRE_R - 0.0035 * abs(x / 0.074) ** 3) for x in np.linspace(-0.0740, 0.0740, 38)]
    out = [(-0.0480 - 0.0050 + x, r) for x, r in prof + tread + [(-x, r) for x, r in prof[::-1]]]
    inner = [(-0.0530 + x, r) for x, r in ((0.080, 0.1960), (0.076, 0.2200), (0.080, 0.2600), (0.060, 0.3000), (-0.060, 0.3000), (-0.080, 0.2600),
                                          (-0.076, 0.2200), (-0.080, 0.1960))]
    N = 432
    phi = np.linspace(0, 2 * math.pi, N, endpoint=False)
    P = np.array([around(x, np.full(N, r), phi) for x, r in out + inner])
    x0 = np.array([x + 0.053 for x, _ in out])
    deep = np.zeros((len(out), N))
    for g in (-0.044, -0.0155, 0.0155, 0.044):
        deep[abs(x0 - g) < 0.0042] = 0.0068
    k = np.arange(N)
    for i, x in enumerate(x0):
        if 0.047 < abs(x) < 0.0885:  # shoulder blocks
            deep[i, ((k + int(260 * abs(x))) % 9) < 2] = 0.0060 if abs(x) < 0.078 else 0.0035
        elif 0.0195 < abs(x) < 0.040:  # slanted sipes
            deep[i, ((k + int(700 * x)) % 12) < 1] = 0.0045
    r = np.linalg.norm(P[: len(out), :, 1:], axis=2)
    P[: len(out), :, 1:] *= ((r - deep) / r)[..., None]
    return grid(P, close_u=True, close_v=True)


def wheel():
    """A cast alloy wheel seen mostly from behind: the barrel, ten ribbed spokes, the pad on the hub."""
    c = -0.0530
    barrel = ring([(0.1985, c + 0.0905), (0.2040, c + 0.0890), (0.2040, c + 0.0855), (0.1935, c + 0.0830), (0.1925, c + 0.0600), (0.1800, c + 0.0350),
                   (0.1785, c - 0.0500), (0.1900, c - 0.0640), (0.1935, c - 0.0830), (0.2040, c - 0.0855), (0.2040, c - 0.0890), (0.1975, c - 0.0905),
                   (0.1880, c - 0.0800), (0.1840, c - 0.0640), (0.1735, c - 0.0480), (0.1735, c + 0.0330), (0.1860, c + 0.0590), (0.1870, c + 0.0830)],
                  n=144, axis="x")
    pad = ring([(0.0320, -0.0985), (0.0750, -0.0985), (0.0780, -0.1010), (0.0740, -0.1190), (0.0320, -0.1210)], n=96, axis="x")
    spokes = []
    for k in range(10):
        a = 2 * math.pi * (k // 2) / 5 + (0.20 if k % 2 else -0.20)
        s = limb([(-0.110, 0.066, 0), (-0.112, 0.110, 0), (-0.108, 0.150, 0), (-0.104, 0.1770, 0)], (0.0125, 0.0105, 0.0100, 0.0115), 14)
        spokes.append(moved(s, R=rot("x", a)))
    return join(barrel, pad, *spokes)


def rotor():
    """A vented front disc: two friction rings, 40 vanes between them, the hat bolted to the hub."""
    plate = [ring([(0.0860, a), (0.0850, a + 0.0010), (0.0850, b - 0.0010), (0.0860, b), (0.1390, b), (0.1400, b - 0.0010), (0.1400, a + 0.0010), (0.1390, a)],
                  n=160, axis="x") for a, b in ((-0.0760, -0.0685), (-0.0605, -0.0530))]
    vanes = [moved(box((-0.0690, 0.0880, -0.0022), (-0.0600, 0.1375, 0.0022), 0.0), R=rot("x", 2 * math.pi * k / 40)) for k in range(40)]
    hat = ring([(0.0870, -0.0755), (0.0870, -0.0700), (0.0775, -0.0720), (0.0770, -0.0900), (0.0330, -0.0905), (0.0330, -0.0983), (0.0800, -0.0983), (0.0820, -0.0950)],
               n=128, axis="x")
    return join(*plate, *vanes, hat)


def hub():
    """The hub flange behind the disc and its spindle through the bearing, with the axle nut outside."""
    flange = lathe([(0.0138, -0.0480), (0.0245, -0.0480), (0.0250, -0.0790), (0.0320, -0.0810), (0.0640, -0.0820), (0.0660, -0.0835), (0.0660, -0.0895),
                    (0.0640, -0.0903), (0.0315, -0.0903), (0.0310, -0.1120), (0.0138, -0.1120)][::1], n=96, axis="x")
    studs = [moved(lathe([(0.0062, -0.0815), (0.0070, -0.0797), (0.0062, -0.0786)], 24, "x"), (0, 0.050 * math.cos(a), 0.050 * math.sin(a)))
             for a in np.linspace(0, 2 * math.pi, 5, endpoint=False)]
    return join(flange, *studs)


def knuckle():
    """The cast steering knuckle: the bearing's housing, an arm up to the strut, one down to the ball joint, one forward to the tie rod."""
    house = ring([(0.0252, -0.0780), (0.0480, -0.0780), (0.0510, -0.0750), (0.0550, -0.0500), (0.0560, -0.0300), (0.0540, -0.0260), (0.0480, -0.0260),
                  (0.0470, -0.0300), (0.0465, -0.0440), (0.0252, -0.0455)], n=96, axis="x")
    up = limb([(-0.040, 0.004, 0.050), (-0.030, 0.006, 0.085), (0.010, 0.004, 0.128), (0.060, 0.0, 0.142)], (0.018, 0.0155, 0.0145, 0.016))
    fork = [box((0.052, s * 0.0365 - 0.0045, 0.112), (0.108, s * 0.0365 + 0.0045, 0.172), 0.002) for s in (-1, 1)]
    web = box((0.045, -0.034, 0.128), (0.0535, 0.034, 0.158), 0.002)
    down = limb([(-0.040, 0.0, -0.050), (-0.034, 0.0, -0.076), (-0.010, 0.0, -0.090), (0.0, 0.0, -0.0935)], (0.019, 0.017, 0.015, 0.0150))
    boss = lathe([(0.0165, -0.1010), (0.0185, -0.0990), (0.0185, -0.0800), (0.0165, -0.0780)], 48)
    ahead = limb([(-0.040, 0.050, 0.010), (-0.020, 0.075, 0.018), (0.020, 0.100, 0.022), (0.052, 0.108, 0.022)], (0.0165, 0.0135, 0.0115, 0.0120))
    eye = moved(lathe([(0.0125, -0.0120), (0.0140, -0.0105), (0.0140, 0.0105), (0.0125, 0.0120)], 40), (0.055, 0.108, 0.022))
    ears = [limb([(-0.034, 0.048 * math.cos(a), 0.048 * math.sin(a)), (-0.030, 0.082 * math.cos(b), 0.082 * math.sin(b)), (-0.0335, 0.104 * math.cos(b), 0.104 * math.sin(b))],
                 (0.0125, 0.0100, 0.0095)) for a, b in ((math.radians(-20), math.radians(-24)), (math.radians(62), math.radians(66)))]
    return join(house, up, *fork, web, down, boss, ahead, eye, *ears)


CAL_A = math.radians(21)


def caliper():
    """A sliding caliper over the front of the disc: housing and piston inboard, the bridge, two fingers outboard, its bracket and pins."""
    parts = []
    shell = []
    for a in np.radians([-26, -22, -16, -8, 0, 8, 16, 22, 26]):
        wide = 1 - 0.10 * (a / math.radians(26)) ** 2
        loop = [(-0.0475, 0.094), (-0.0475, 0.1435), (-0.0800, 0.1435), (-0.0800, 0.112), (-0.0935, 0.110), (-0.0945, 0.150), (-0.0900, 0.1640 * wide ** 0.4),
                (-0.0480, 0.1665 * wide ** 0.4), (-0.0230, 0.158 * wide), (-0.0165, 0.146 * wide), (-0.0165, 0.100), (-0.0240, 0.092)]
        shell.append(np.array([around(x, h, a) for x, h in loop]))
    P = np.array(shell)
    V, F = grid(P, close_v=True)
    m = P.shape[1]
    F += [tuple(range(m))[::-1], tuple((len(P) - 1) * m + i for i in range(m))]
    parts.append((V, F))
    piston = lathe([(0.0225, -0.0480), (0.0225, -0.0150), (0.0205, -0.0118), (0.0060, -0.0112), (0.0050, -0.0060)], 48, "x")
    parts.append(moved(piston, (0, 0.120, 0)))
    bleed = lathe([(0.0055, 0), (0.0055, 0.006), (0.0030, 0.008), (0.0030, 0.015), (0.0042, 0.016), (0.0042, 0.019), (0.0020, 0.020)], 6)
    parts.append(moved(bleed, (-0.021, 0.118, 0.052)))
    return moved(join(*parts), R=rot("x", CAL_A))


def pads():
    out = []
    for x0, x1 in ((-0.0528, -0.0477), (-0.0798, -0.0762)):
        lo, hi = math.radians(-20), math.radians(20)
        a = np.linspace(lo, hi, 13)
        P = np.stack([np.stack([around(x, np.full_like(a, h), a) for x, h in ((x0, 0.098), (x0, 0.1378), (x1, 0.1378), (x1, 0.098))])], 0)[0]
        V, F = grid(P, close_u=True)
        n = len(a)
        F += [(0, n, 2 * n, 3 * n), tuple(k * n + n - 1 for k in range(4))[::-1]]
        out.append((V, F))
    return moved(join(*out), R=rot("x", CAL_A))


def carrier():
    """The caliper's bracket, bolted to the knuckle's two ears, with the slide pins' rubber bellows."""
    out = []
    for s in (-1, 1):
        a = s * math.radians(41.5)
        out.append(limb([around(-0.0330, 0.1015, a * 1.06), around(-0.0330, 0.130, a), around(-0.0360, 0.150, a * 0.97)], (0.0085, 0.0090, 0.0085), 14))
        pin = [(0.0045, -0.0310), (0.0095, -0.0300), (0.0095, -0.0280), (0.0070, -0.0265), (0.0095, -0.0245), (0.0070, -0.0225), (0.0095, -0.0205), (0.0070, -0.0185),
               (0.0070, -0.0120), (0.0088, -0.0118), (0.0088, -0.0060), (0.0060, -0.0055)]
        at = around(0.0, 0.140, a * 0.97)
        out.append(moved(lathe(pin, 24, "x"), at))
        tie = limb([around(-0.0170, 0.140, a * 0.97), around(-0.0175, 0.139, a * 0.80), around(-0.0200, 0.134, a * 0.58)], (0.0052, 0.0060, 0.0065), 12)
        out.append(tie)
    return moved(join(*out), R=rot("x", CAL_A))


def strut():
    """The strut in the knuckle's fork: tube, spring seat, coil spring and dust sleeve, leaving the picture at the top."""
    base = np.array([0.080, 0.0, 0.0])
    tube = lathe([(0.0240, 0.100), (0.0255, 0.102), (0.0255, 0.342), (0.0230, 0.346)], 48)
    tab = box((-0.0150, -0.0316, 0.116), (0.0150, 0.0316, 0.168), 0.002)
    seat = ring([(0.0250, 0.326), (0.0540, 0.334), (0.0560, 0.342), (0.0540, 0.344), (0.0520, 0.338), (0.0250, 0.330)], 64)
    sleeve = lathe([(0.0200, 0.342)] + [(0.0215 if k % 2 else 0.0180, 0.350 + 0.008 * k) for k in range(18)] + [(0.0180, 0.500)], 40)
    q = np.linspace(0, 1, 190)
    coil = sweep(np.stack([0.046 * np.cos(2 * math.pi * 3.2 * q), 0.046 * np.sin(2 * math.pi * 3.2 * q), 0.3490 + 0.150 * q], 1), 0.0062, 12)
    bolts = [moved(lathe([(0.0062, -0.0520), (0.0100, -0.0515), (0.0100, -0.0440), (0.0125, -0.0438), (0.0125, -0.0412), (0.0062, -0.0410), (0.0062, 0.0410), (0.0125, 0.0412),
                          (0.0125, 0.0438), (0.0095, 0.0440), (0.0095, 0.0530)], 6 * 4, "y"), (0, 0, z)) for z in (0.127, 0.156)]
    return moved(join(tube, tab, seat, sleeve, coil, *bolts), base)


def hose():
    """Brake hose and wheel speed wire, both clipped to the strut."""
    A = rot("x", CAL_A) @ np.array([-0.0130, 0.126, -0.004])
    path = [A, A + (0.022, 0.012, 0.010), (0.062, 0.120, 0.100), (0.094, 0.072, 0.150), (0.0945, 0.0315, 0.195), (0.0935, 0.0245, 0.215)]
    q = np.linspace(0, 1, len(path))
    k = np.linspace(0, 1, 48)
    P = np.stack([np.interp(k, q, np.array(path)[:, i]) for i in range(3)], 1)
    for _ in range(14):
        P[1:-1] = 0.25 * P[:-2] + 0.5 * P[1:-1] + 0.25 * P[2:]
    clip = box((0.0840, 0.0180, 0.2080), (0.1010, 0.0330, 0.2200), 0.002)
    return join(sweep(P, 0.0052, 14), clip)


# ---------------------------------------------------------------- the car's side (does not steer)


LCA_Z = -0.1290


def control_arm():
    """The stamped lower arm: a pressed plate with rolled edges, from the ball joint to two bushings."""
    out = [(-0.024, 0.012), (-0.026, -0.006), (-0.014, -0.024), (0.010, -0.031), (0.080, -0.036), (0.180, -0.056), (0.270, -0.093), (0.316, -0.106), (0.328, -0.100),
           (0.330, -0.074), (0.296, -0.050), (0.262, -0.010), (0.268, 0.044), (0.300, 0.090), (0.330, 0.106), (0.330, 0.136), (0.314, 0.142), (0.250, 0.112),
           (0.160, 0.066), (0.080, 0.042), (0.010, 0.031), (-0.012, 0.026)]
    P = np.array(out)
    dense = np.concatenate([a + (b - a) * np.linspace(0, 1, 6, endpoint=False)[:, None] for a, b in zip(P, np.roll(P, -1, 0))])
    for _ in range(4):
        dense = 0.25 * np.roll(dense, 1, 0) + 0.5 * dense + 0.25 * np.roll(dense, -1, 0)
    plate = prism([tuple(p) for p in dense], LCA_Z - 0.0040, LCA_Z)
    lip = np.concatenate([dense, dense[:2]])
    edge = sweep(np.column_stack([lip, np.full(len(lip), LCA_Z - 0.0050)]), 0.0060, 12)
    rib = limb([(0.050, 0.0, LCA_Z), (0.120, 0.002, LCA_Z + 0.002), (0.225, 0.006, LCA_Z + 0.001)], (0.010, 0.016, 0.011), 16, 0.42)
    sleeves = [moved(ring([(0.0165, -0.022), (0.0215, -0.022), (0.0215, 0.022), (0.0165, 0.022)], 48, "y"), (0.352, y, LCA_Z + 0.002)) for y in (-0.088, 0.122)]
    return join(plate, edge, rib, *sleeves)


def bushings():
    return join(*[moved(lathe([(0.0060, -0.0265), (0.0100, -0.0262), (0.0100, -0.0225), (0.0163, -0.0220), (0.0163, 0.0220), (0.0100, 0.0225), (0.0100, 0.0262), (0.0060, 0.0265)],
                              40, "y"), (0.352, y, LCA_Z + 0.002)) for y in (-0.088, 0.122)])


def ball_joint():
    """The lower ball joint: its cup pressed in the arm, a rubber bellows, the stud up into the knuckle."""
    prof = [(0.0080, -0.1530), (0.0195, -0.1515), (0.0200, -0.1330), (0.0230, -0.1315), (0.0230, -0.1275), (0.0190, -0.1262), (0.0205, -0.1210), (0.0170, -0.1170),
            (0.0180, -0.1130), (0.0110, -0.1075), (0.0090, -0.1012), (0.0070, -0.1008)]
    return lathe(prof, 48)


def tie_rod(steer):
    """The rod from the rack to the knuckle's forward eye: its outer ball follows the wheel. Returns the matrix's rotation and place."""
    c, s = math.cos(steer), math.sin(steer)
    p = np.array([0.055, 0.108, 0.022])
    outer = np.array([c * p[0] - s * p[1], s * p[0] + c * p[1], p[2]])
    y, L = 0.098, 0.300
    inner = np.array([outer[0] + math.sqrt(L * L - (y - outer[1]) ** 2), y, p[2]])
    d = (inner - outer) / L
    R = np.array([[d[0], -d[1], 0], [d[1], d[0], 0], [0, 0, 1.0]])
    return R, outer


def tie_rod_mesh():
    end = lathe([(0.0060, -0.0310), (0.0135, -0.0300), (0.0160, -0.0260), (0.0160, -0.0160), (0.0125, -0.0140), (0.0110, -0.0122)], 40)
    nut = moved(lathe([(0.0088, 0.0122), (0.0088, 0.0200), (0.0070, 0.0210), (0.0050, 0.0250)], 6), (0, 0, 0))
    inner = moved(ball(0.0135, 28, 18), (0.300, 0, 0))
    bar = lathe([(0.0080, 0.010), (0.0085, 0.050), (0.0072, 0.055), (0.0072, 0.068), (0.0110, 0.069), (0.0110, 0.078), (0.0066, 0.079), (0.0066, 0.300)], 32, "x")
    return join(end, nut, moved(join(bar, inner), (0, 0, -0.022)))


def rack_bar():
    """The steering rack's own bar: it slides in its housing and carries the tie rod's inner ball."""
    return lathe([(0.0070, 0.006), (0.0118, 0.011), (0.0118, 0.170), (0.0100, 0.172)], 40, "x")


def tripod():
    """The inboard joint's housing on the gearbox, its own boot and clamps."""
    return ring([(0.0165, 0.3440), (0.0360, 0.3440), (0.0375, 0.3455), (0.0375, 0.3900), (0.0330, 0.3960), (0.0300, 0.4080), (0.0300, 0.4235), (0.0020, 0.4235),
                 (0.0020, 0.3820), (0.0165, 0.3820)], 72, "x")


def inner_boot():
    U = np.linspace(0, 2 * math.pi * 5, 101)
    v = U / U[-1]
    r = 0.0200 + 0.0165 * v + (0.0042 + 0.001 * v) * np.arcsin(0.93 * np.sin(U - math.pi / 2)) / math.asin(0.93)
    r = np.concatenate([np.full(5, SEAT_R + LIFT + 0.0020), r[4:-4], np.full(6, 0.0375 + LIFT + 0.0020)])
    x = np.concatenate([np.linspace(0.2520, 0.2660, 5), 0.2690 + 0.0725 * v[4:-4], np.linspace(0.3428, 0.3640, 6)])
    loop = [(b, a) for a, b in zip(x, r)] + [(b - 0.0020, a) for a, b in zip(x[::-1], r[::-1])]
    return ring(loop, 96, "x")


def gearbox():
    """The gearbox's flank: a ribbed casting with the output seal, only ever seen in shade."""
    body = join(box((0.4240, -0.150, -0.075), (0.560, 0.070, 0.150), 0.012), box((0.4240, 0.050, 0.030), (0.560, 0.190, 0.150), 0.012))
    seal = ring([(0.0302, 0.4160), (0.0440, 0.4160), (0.0470, 0.4190), (0.0470, 0.4245), (0.0302, 0.4245)], 72, "x")
    ribs = [box((0.4160, y - 0.0028, lo), (0.4245, y + 0.0028, 0.138), 0.001) for y, lo in ((-0.120, -0.062), (-0.085, -0.062), (0.085, 0.043), (0.120, 0.043), (0.155, 0.043))]
    bolts = [moved(lathe([(0.0085, 0.4150), (0.0095, 0.4165), (0.0095, 0.4245)], 6, "x"), (0, y, z)) for y, z in ((-0.062, 0.062), (0.062, 0.066), (-0.064, -0.055), (0.062, -0.056))]
    return join(body, seal, *ribs, *bolts)


def subframe():
    beam = box((0.392, -0.300, -0.182), (0.470, 0.300, -0.118), 0.010)
    ears = [box((0.3335, y + s * 0.0300 - 0.0033, -0.166), (0.395, y + s * 0.0300 + 0.0033, -0.104), 0.0) for y in (-0.088, 0.122) for s in (-1, 1)]
    bolts = [moved(lathe([(0.0090, -0.0410), (0.0100, -0.0400), (0.0100, -0.0335), (0.0058, -0.0333), (0.0058, 0.0333), (0.0100, 0.0335), (0.0100, 0.0420), (0.0070, 0.0430)], 24, "y"),
                   (0.352, y, LCA_Z + 0.002)) for y in (-0.088, 0.122)]
    post = box((0.440, -0.060, -0.120), (0.520, 0.060, -0.0752), 0.010)
    rack = moved(ring([(0.0120, 0.0), (0.0210, 0.0), (0.0225, 0.0015), (0.0225, 0.180), (0.0120, 0.180)], 48, "x"), (0.4180, 0.098, 0.0))
    perch = box((0.4300, 0.084, -0.120), (0.4500, 0.112, -0.0150), 0.003)
    return join(beam, *ears, *bolts, post, rack, perch)


LINER_R = 0.392


def liner():
    """The wheel arch's plastic liner: ribbed, stone-pecked, open towards the engine bay."""
    a = np.radians(np.linspace(-3, 183, 187))
    x = np.linspace(-0.165, 0.270, 88)
    X, A = np.meshgrid(x, a, indexing="ij")
    r = LINER_R + 0.0045 * _smooth(0.5 + 2.2 * np.sin(X * 2 * math.pi / 0.072)) + 0.0025 * np.sin(4 * A)
    out, inn = around(X, r + 0.0028, A), around(X, r, A)
    F = [q for q in grid(out)[1] if np.linalg.norm(X.ravel()[list(q)].mean() - 0.075 + 1j * (r.ravel()[list(q)].mean() * math.cos(A.ravel()[list(q)].mean()) + 0.015)) > 0.090]
    # behind the wheel only its outboard strip runs down to the sill: the inboard half ends over the axle, where the lens looks in
    F = [q for q in F if A.ravel()[list(q)].max() < math.radians(118) or X.ravel()[list(q)].max() < -0.085]
    return solid(out.reshape(-1, 3), inn.reshape(-1, 3), F)  # (open round the strut)


def tower():
    """The strut's sheet metal tower over the opening in the liner."""
    wall = ring([(0.0985, 0.3850), (0.1010, 0.3850), (0.1010, 0.5400), (0.0150, 0.5450), (0.0150, 0.5420), (0.0985, 0.5375)], 72)
    return moved(wall, (0.075, -0.015, 0.0))


def fender():
    """The wing's lip round the arch and the sill behind it, in the car's dull paint."""
    a = np.radians(np.linspace(-8, 188, 99))
    prof = [(0.3962, -0.1450), (0.3962, -0.1660), (0.4000, -0.1720), (0.4300, -0.1790), (0.5600, -0.1850), (0.5600, -0.1815), (0.4300, -0.1755), (0.4020, -0.1690), (0.3990, -0.1640),
            (0.3990, -0.1450)]
    P = np.stack([around(x, np.full_like(a, r), a) for r, x in prof])
    V, F = grid(P, close_u=True)
    n = len(a)
    F += [tuple(k * n for k in range(len(prof))), tuple(k * n + n - 1 for k in range(len(prof)))[::-1]]
    sill = box((-0.176, -0.900, -0.150), (-0.085, -0.4165, -0.020), 0.012)
    plate = box((-0.150, -0.4200, -0.060), (-0.085, -0.3955, 0.020), 0.0)
    return join((V, F), sill, plate)


# ---------------------------------------------------------------- the bench rig


STAND_X = (0.2850, 0.3390)


def _pillow(x, r, axis_z, w=0.017, foot=0.0302):
    """A split bearing block round a shaft: its bore, two cap bolts, a foot on the plate."""
    a = np.linspace(0, 2 * math.pi, 64, endpoint=False)
    H = 0.0300
    outer = np.stack([np.clip(1.28 * H * np.cos(a), -0.0265, 0.0265), np.clip(1.28 * H * np.sin(a), -0.034, 0.0265)], 1)
    P = np.stack([np.column_stack([np.full(64, x + s), q]) for s, q in ((-w / 2, outer), (w / 2, outer), (w / 2, r * np.stack([np.cos(a), np.sin(a)], 1)),
                                                                       (-w / 2, r * np.stack([np.cos(a), np.sin(a)], 1)))])
    block = grid(P, close_u=True, close_v=True)
    column = box((x - w / 2 + 0.001, -0.021, -axis_z + foot), (x + w / 2 - 0.001, 0.021, -0.0335), 0.0)
    caps = [moved(lathe([(0.0050, 0.0255), (0.0052, 0.0312), (0.0044, 0.0320)], 6), (x, s * 0.0205, 0)) for s in (-1, 1)]
    return join(block, column, *caps)


def rig_base():
    """The steel plate on the road, the two blocks that hold the shaft, the swivel's pin under J. In J's frame."""
    z = -BENCH_Z
    plate = box((-0.150, -0.075, z + LIFT), (0.420, 0.075, z + 0.0140), 0.008)
    blocks = [_pillow(x, BAR_R + LIFT, BENCH_Z, foot=0.0225) for x in STAND_X]
    feet = [box((x - 0.018, -0.052, z + 0.0138), (x + 0.018, 0.052, z + 0.0230), 0.002) for x in STAND_X]
    bolts = [moved(lathe([(0.0088, z + 0.0225), (0.0092, z + 0.0290), (0.0076, z + 0.0302)], 6), (x, s * 0.040, 0)) for x in STAND_X for s in (-1, 1)]
    pin = lathe([(0.0090, z + 0.0130), (0.0090, z + 0.0265), (0.0070, z + 0.0280)], 40)
    return join(plate, *blocks, *feet, *bolts, pin)


def rig_arm():
    """The swivelling arm that steers the wheel side: a bar on the pin, a block round the stub shaft."""
    z = -BENCH_Z
    a = np.linspace(-math.pi / 2, math.pi / 2, 17)
    end = [(0.024 * math.cos(t), 0.024 * math.sin(t)) for t in a]
    tail = [(-0.1080, 0.0240), (-0.1130, 0.0190), (-0.1130, -0.0190), (-0.1080, -0.0240)]
    out = end + tail
    n = len(out)
    hole = [(0.0092 * math.cos(math.atan2(y, x)), 0.0092 * math.sin(math.atan2(y, x))) for x, y in out]
    hole = [(0.0092 * math.cos(t), 0.0092 * math.sin(t)) for t in np.linspace(-math.pi / 2, 1.5 * math.pi, n, endpoint=False)]
    P = np.stack([np.column_stack([np.array(q), np.full(n, h)]) for q, h in ((out, z + 0.0142), (out, z + 0.0225), (hole, z + 0.0225), (hole, z + 0.0142))])
    bar = grid(P, close_u=True, close_v=True)
    return join(bar, _pillow(-0.0755, 0.0138 + LIFT, BENCH_Z, foot=0.0222))


def coupling():
    """The drive flange on the shaft's inboard end, with four bolts: it shows the shaft turning."""
    disc = ring([(0.0122, 0.3560), (0.0320, 0.3560), (0.0330, 0.3570), (0.0330, 0.3650), (0.0320, 0.3660), (0.0122, 0.3660)], 72, "x")
    bolts = [moved(lathe([(0.0045, 0.3515), (0.0050, 0.3520), (0.0050, 0.3565)], 6, "x"), (0, 0.0235 * math.cos(t), 0.0235 * math.sin(t))) for t in np.radians([0, 90, 180, 270])]
    return join(disc, *bolts)


# ---------------------------------------------------------------- the simple joint it replaced


def _yoke(side):
    """A forked shaft end: the bar, a hub, two ears with bores' caps on +-y (side +1: runs to +x)."""
    s = side
    bar = [(0.0100, s * 0.0340), (BAR_R + 0.0045, s * 0.0345), (BAR_R + 0.0045, s * 0.0450), (BAR_R, s * 0.0480), (BAR_R, s * (0.3720 if s > 0 else 0.1040))]
    hub_ = lathe(bar if s > 0 else [(r if r != BAR_R else 0.0138, x) for r, x in bar], 48, "x")
    ears = []
    for t in (-1, 1):
        a = np.linspace(math.pi / 2, 1.5 * math.pi, 13)
        out = [(0.0110 * math.cos(q), 0.0110 * math.sin(q)) for q in a] + [(0.0360, -0.0110), (0.0360, 0.0110)]
        V, F = prism(out, 0.0205, 0.0275)
        ears.append((np.column_stack([s * V[:, 0], t * V[:, 2], V[:, 1]]), F))
        cap = lathe([(0.0075, 0.0268), (0.0075, 0.0290), (0.0065, 0.0297)], 32, "y")
        ears.append((cap[0] * (1, t, 1), cap[1]))
    bridge = box((0.0310, -0.0275, -0.0110), (0.0360, 0.0275, 0.0110), 0.002)
    return join(hub_, (bridge[0] * (s, 1, 1), bridge[1]), *ears)


def cross():
    arms = [lathe([(0.0060, -0.0268), (0.0068, -0.0260), (0.0068, -0.0200), (0.0092, -0.0198), (0.0092, -0.0110), (0.0092, 0.0110), (0.0092, 0.0198), (0.0068, 0.0200), (0.0068, 0.0260),
                    (0.0060, 0.0268)], 32, ax) for ax in ("y", "z")]
    return join(ball(0.0118, 28, 18), *arms)


def u_in():
    return _yoke(1)


def u_out():
    return _yoke(-1)
