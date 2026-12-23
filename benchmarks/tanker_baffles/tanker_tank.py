"""EP.74. The tank itself in numbers: its ellipse, its walls and their openings, the brake that moves the fuel, and the small mesh
tools the bake, the renderer and the tests share. No Blender import.

Tank frame: x across (+ to the truck's right), y along (0 at the front head, minus to the rear), z up from the tank's own axis. The
barrel is sawn open along x = CUT_X on the driver's side; the fuel stops at that same plane, as if a clear pane closed it."""

from __future__ import annotations

import math

import numpy as np

# A US DOT 406 petrol trailer: about 2.4 m wide, 9,000-9,500 US gallons (see the facts README)
A, B, LENGTH = 1.20, 0.86, 11.0  # half width, half height, length between the head seams (m)
SHELL = 0.007  # aluminium plate (m)
HEAD = 0.20  # how far a dished head bulges out past its seam
CUT_X = -0.40
BAYS = 6
WALL_YS = tuple(-LENGTH / BAYS * k for k in range(1, BAYS))
SOLID = (2, 4)  # which of those walls are bulkheads when the trailer carries compartments (1-based)
FILL = 0.62  # of the tank's volume

# a perforated wall's openings (x, z, radius): the middle, the 6 and 12 o'clock notches, the 3 and 9 o'clock holes
HOLES = ((0.0, 0.0, 0.30), (0.0, -B, 0.25), (0.0, B, 0.22), (0.80, 0.0, 0.16), (-0.80, 0.0, 0.16))

# the manoeuvre both bakes share (s, m/s2): a hard stop from 21 m/s (47 mph), then the truck stands
G0 = 9.81
BRAKE = ((0.0, 0.0), (0.30, 0.0), (0.60, 5.0), (4.60, 5.0), (4.80, 0.0), (9.0, 0.0))
FPS = 24


def decel(t):
    return np.interp(t, *zip(*BRAKE))


def gallons() -> float:
    return math.pi * A * B * LENGTH / 0.003785411784


def ellipse(x, z, shrink=0.0):
    """A distance-like function of the barrel's inside: negative inside, close to metres near the wall."""
    a, b = A - shrink, B - shrink
    x, z = np.asarray(x, float), np.asarray(z, float)
    k = np.hypot(x / a, z / b)
    g = np.hypot(x / a**2, z / b**2)
    return np.where(k < 1e-6, -min(a, b), k * (k - 1) / np.maximum(g, 1e-9))


def level_z(fill: float) -> float:
    """The height of a still surface over that share of the barrel's section."""
    lo, hi = -1.0, 1.0
    for _ in range(50):
        m = (lo + hi) / 2
        if (math.asin(m) + m * math.sqrt(1 - m * m)) / math.pi + 0.5 < fill:
            lo = m
        else:
            hi = m
    return B * (lo + hi) / 2


def holes(x, z, grow=0.0):
    """Signed distance to the nearest opening's edge (negative inside an opening)."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    return np.min([np.hypot(x - a, z - c) - r - grow for a, c, r in HOLES], axis=0)


def container(x, y, z, head_dome=True):
    """Distance-like function of the space fuel can fill on the kept side of the saw cut."""
    x, y, z = np.broadcast_arrays(*(np.asarray(v, float) for v in (x, y, z)))
    k = np.clip(1 - np.hypot(x / A, z / B) ** 2, 0, 1)
    dome = HEAD * np.sqrt(k) if head_dome else 0.0
    return np.maximum.reduce([ellipse(x, z), CUT_X - x, y - dome, -LENGTH - dome - y])


# ---------------------------------------------------------------- mesh tools


def tidy(V, F):
    used = np.unique(F)
    at = np.full(len(V), -1)
    at[used] = np.arange(len(used))
    return V[used], at[F]


def cut(V, F, g):
    """Triangles parted along g(points) = 0: (V, F where g < 0), (V, F where g > 0). After cv_boot_car.cut."""
    s = g(V)
    s = np.where(np.abs(s) < 1e-7, 1e-7, s)
    E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    key, inv = np.unique(E[:, 0].astype(np.int64) * len(V) + E[:, 1], return_inverse=True)
    U, at = np.stack([key // len(V), key % len(V)], 1), inv.reshape(3, -1).T
    x = s[U[:, 0]] * s[U[:, 1]] < 0
    P, Q, a = V[U[x, 0]], V[U[x, 1]], s[U[x, 0]]
    lo, hi = np.zeros(len(P)), np.ones(len(P))
    for _ in range(14):
        t = (lo + hi) / 2
        same = g(P + t[:, None] * (Q - P)) * a > 0
        lo, hi = np.where(same, t, lo), np.where(same, hi, t)
    t = np.clip((lo + hi) / 2, 0.002, 0.998)
    idx = np.full(len(U), -1)
    idx[x] = len(V) + np.arange(x.sum())
    V2 = np.concatenate([V, P + t[:, None] * (Q - P)])
    m, neg = idx[at], s[F] < 0
    k = neg.sum(1)
    parts = {True: [F[k == 3]], False: [F[k == 0]]}
    for r in range(3):
        lone = np.where(k == 1, neg[:, r], ~neg[:, r]) & ((k == 1) | (k == 2))
        a, b, c = F[lone, r], F[lone, (r + 1) % 3], F[lone, (r + 2) % 3]
        ab, ca, inside = m[lone, r], m[lone, (r + 2) % 3], k[lone] == 1
        tip = np.stack([a, ab, ca], 1)
        q1, q2 = np.stack([ab, b, c], 1), np.stack([ab, c, ca], 1)
        for side in (True, False):
            parts[side] += [tip[inside == side], q1[inside != side], q2[inside != side]]
    return tuple(tidy(V2, np.concatenate(parts[q])) for q in (True, False))


def rim(F, n):
    """The open edge's directed edges."""
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]).astype(np.int64)
    return E[~np.isin(E[:, 0] * n + E[:, 1], E[:, 1] * n + E[:, 0])]


def sheet(g, step=0.02, lo=(-A, -B), hi=(A, B)):
    """A flat triangulated region g(x, z) < 0 of the x-z plane: (n, 2) points and triangles, wound to face +y."""
    xs = np.linspace(lo[0], hi[0], int(math.ceil((hi[0] - lo[0]) / step)) + 1)
    zs = np.linspace(lo[1], hi[1], int(math.ceil((hi[1] - lo[1]) / step)) + 1)
    X, Z = np.meshgrid(xs, zs, indexing="ij")
    V = np.stack([X.ravel(), np.zeros(X.size), Z.ravel()], 1)
    i = np.arange(X.size).reshape(X.shape)
    q = [i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()]
    F = np.concatenate([np.stack([q[0], q[2], q[1]], 1), np.stack([q[0], q[3], q[2]], 1)])
    V, F = cut(V, F, lambda P: g(P[:, 0], P[:, 2]))[0]
    return V[:, [0, 2]], F


def slab(P2, F, y0, y1, dish=None):
    """A flat region given thickness from y0 (rear face) to y1 (front face); dish(x, z) bends both faces along y."""
    bend = dish(P2[:, 0], P2[:, 1]) if dish else 0.0
    n = len(P2)
    V = np.concatenate([np.stack([P2[:, 0], np.full(n, y) + bend, P2[:, 1]], 1) for y in (y1, y0)])
    E = rim(F, n)
    a, b = E[:, 0], E[:, 1]
    return V, np.concatenate([F, F[:, ::-1] + n, np.stack([b, a, a + n], 1), np.stack([b, a + n, b + n], 1)])


def wall_region(perforated: bool, shrink=0.0, cut_x=CUT_X):
    """The 2D region of a wall: the barrel's section on the kept side of the saw cut, less its openings."""
    def g(x, z):
        out = np.maximum(ellipse(x, z, shrink), cut_x - np.asarray(x, float))
        return np.maximum(out, -holes(x, z)) if perforated else out
    return g


# ---------------------------------------------------------------- a surface from a field


def nets(phi, origin, h):
    """Naive surface nets of phi = 0 on a regular grid: smooth quads (V, F), wound to face the positive side."""
    s = phi < 0
    nx, ny, nz = phi.shape
    c = sum(s[i:nx - 1 + i, j:ny - 1 + j, k:nz - 1 + k].astype(np.int8) for i in (0, 1) for j in (0, 1) for k in (0, 1))
    on = (c > 0) & (c < 8)
    I = np.argwhere(on)
    if not len(I):
        return np.zeros((0, 3)), np.zeros((0, 4), int)
    ids = np.full(on.shape, -1, np.int64)
    ids[on] = np.arange(len(I))
    val = {q: phi[I[:, 0] + q[0], I[:, 1] + q[1], I[:, 2] + q[2]] for q in [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]}
    tot, cnt = np.zeros((len(I), 3)), np.zeros(len(I))
    for ax in range(3):
        for p in ((0, 0), (0, 1), (1, 0), (1, 1)):
            q0 = list(p)
            q0.insert(ax, 0)
            q1 = list(p)
            q1.insert(ax, 1)
            a, b = val[tuple(q0)], val[tuple(q1)]
            x = (a < 0) != (b < 0)
            t = np.where(x, a / np.where(x, a - b, 1.0), 0.0)
            pt = np.tile(np.array(q0, float), (len(I), 1))
            pt[:, ax] = t
            tot += pt * x[:, None]
            cnt += x
    V = np.asarray(origin) + h * (I + tot / cnt[:, None])
    F = []
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3
        sl0, sl1 = [slice(1, -1)] * 3, [slice(1, -1)] * 3
        sl0[ax], sl1[ax] = slice(0, -1), slice(1, None)
        a, b = s[tuple(sl0)], s[tuple(sl1)]
        E = np.argwhere(a != b)
        inside = a[tuple(E.T)]
        E = E + 1
        E[:, ax] -= 1

        def at(du, dv, E=E, u=u, v=v):
            q = E.copy()
            q[:, u] += du
            q[:, v] += dv
            return ids[tuple(q.T)]
        q = np.stack([at(-1, -1), at(0, -1), at(0, 0), at(-1, 0)], 1)
        F.append(np.where(inside[:, None], q, q[:, ::-1]))
    F = np.concatenate(F)
    return V, F[(F >= 0).all(1)]
