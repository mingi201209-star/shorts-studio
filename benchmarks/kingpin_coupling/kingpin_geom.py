"""EP.75. The film's dimensions and the small shapes every mesh is made of. No Blender import.

Two frames, both x across (+ right), y forward, z up, in metres:
  the tractor's: z from the road, y = 0 a little behind the cab;
  the coupling's: its origin on the kingpin's axis at the fifth wheel's top face, KP from the tractor's origin."""

from __future__ import annotations

import math

import numpy as np

IN = 0.0254
LIFT = 0.0002  # seated faces sit a fifth of a millimetre apart

# SAE J700 2 in kingpin (Fontaine LT-103, Fig. H), diameters and heights
NECK_D, SHOULDER_D, HEAD_D = 2.000 * IN, 2.812 * IN, 2.875 * IN
PIN_H, SHOULDER_H, NECK_H = 3.354 * IN, 1.328 * IN, 1.250 * IN
HEAD_H = PIN_H - SHOULDER_H - NECK_H
NECK_Z = (-SHOULDER_H, -SHOULDER_H - NECK_H)  # the jaws' height under the plate's top face

# the fifth wheel (a common two-jaw type, illustrative proportions)
PLATE_X, PLATE_Y = 0.500, (-0.630, 0.420)  # 1.00 x 1.05 m
SKIN, RIM = 0.014, 0.045
THROAT = 0.0475  # half the throat's width at the seat: 95 mm, clear of the 71.4 mm shoulder
FLARE = (-0.16, 0.175)  # behind this y the throat opens out to this half width at the plate's tail
RAMP_FROM, RAMP = -0.32, math.tan(math.radians(9))
SEAT_D = 0.0512  # the closed jaws' bore round the 50.8 mm neck (the design's 52 mm seat, drawn 0.2 mm off the steel)
PIVOT, PIVOT_R = (-0.048, 0.050), 0.006  # the left jaw's 12 mm hinge pin
JAW_Z = (-0.0878, -0.0630, -0.0362)  # the jaws' foot, the step from the head's bore to the neck's, their top
LIP_Z = -0.0150  # the shut jaws' raised rear lip stands round the shoulder, up to just under the plate's skin: from behind it hides the pin
FLOOR_Z = -0.088
WINDOW = (0.112, -0.150, 0.300)  # the top-down cut over the jaws: half width, from y, to y
PLUNGER_D, SPRING_OD, TRAVEL = 0.030, 0.025, 0.052
PLUNGER_Z = -0.0497
STOP_Y = 0.290  # the spring's stop wall
ROD_Y = 0.200  # the plunger's end when it is home: the spring stands between the two
BAR_Y = 0.315
HANDLE_OUT = 0.030
TRUNNION = (0.40, 0.0, -0.086)
APRON_T = 0.0095

KP = (0.0, -1.27, 1.236)  # the coupling's origin in the tractor's frame
TYRE_R, TYRE_W = 0.520, 0.275  # 11R22.5
AXLE_Z = TYRE_R + LIFT
STEER_Y, DRIVE_YS = 4.05, (-0.62, -1.92)
OUTER_X, INNER_X, STEER_X = 1.110, 0.768, 1.060

# the trailer (a 53 ft dry van), in the coupling's frame
NOSE_Y, VAN_L, VAN_X, VAN_H = 0.914, 53 * 12 * IN, 1.295, 4.11 - KP[2]
TAIL_Y = NOSE_Y - VAN_L
BOGIE_YS = (-11.00, -12.25)
BOGIE_Y = sum(BOGIE_YS) / 2
LEG_Y, LEG_X = -2.65, 0.62


# ---------------------------------------------------------------- small shapes


def merged(*parts):
    V, F, k = [], [], 0
    for v, f in parts:
        V.append(np.asarray(v, float))
        F += [tuple(int(i) + k for i in q) for q in f]
        k += len(v)
    return np.concatenate(V), F


def box(lo, hi):
    V = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    return np.array(V, float), [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


def prism(outline, axis, lo, hi):
    """A closed outline (in the two other axes, in order) pushed along an axis."""
    P, n = np.asarray(outline, float), len(outline)
    V = np.concatenate([np.insert(P, axis, v, 1) for v in (lo, hi)])
    F = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    area = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    flip = (area < 0) != (axis == 1)
    return V, [f[::-1] for f in F] if flip else F


def tube(path, r, n=12, caps=True):
    P = np.asarray(path, float)
    r = np.broadcast_to(np.asarray(r, float), len(P))
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    up = np.array([0.0, 0.0, 1.0]) if np.abs(T[:, 2]).max() < 0.95 else np.array([1.0, 0.03, 0.0]) / math.hypot(1, 0.03)
    if np.abs(T @ up).max() > 0.98:
        up = np.array([0.31, 0.95, 0.03])
    A = np.cross(T, up)
    A /= np.linalg.norm(A, axis=1, keepdims=True)
    B = np.cross(A, T)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    V = (P[:, None] + r[:, None, None] * (np.cos(a)[:, None] * A[:, None] + np.sin(a)[:, None] * B[:, None])).reshape(-1, 3)
    F = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(P) - 1) for k in range(n)]
    if caps:
        F += [tuple(range(n))[::-1], tuple(range((len(P) - 1) * n, len(P) * n))]
    return V, F


def bend(points, r=0.08, n=6):
    """A polyline with its corners rounded."""
    P = [np.asarray(p, float) for p in points]
    out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        u, v = (a - b) / np.linalg.norm(a - b), (c - b) / np.linalg.norm(c - b)
        k = min(r, 0.45 * np.linalg.norm(a - b), 0.45 * np.linalg.norm(c - b))
        for t in np.linspace(0, 1, n):
            out.append((1 - t) ** 2 * (b + k * u) + 2 * t * (1 - t) * b + t * t * (b + k * v))
    return np.array(out + [P[-1]])


def turned(prof, n=32, at=(0, 0, 0), axis=2, closed=False):
    """A profile of (radius, along) turned round one of the three axes."""
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    V = []
    for r, h in prof:
        c = np.stack([r * np.cos(a), r * np.sin(a), np.full(n, h)], 1)
        V.append({2: c, 0: c[:, [2, 0, 1]], 1: c[:, [1, 2, 0]]}[axis])
    m = len(prof)
    F = [(i * n + k, i * n + (k + 1) % n, ((i + 1) % m) * n + (k + 1) % n, ((i + 1) % m) * n + k) for i in range(m if closed else m - 1) for k in range(n)]
    if not closed:
        F += [tuple(range(n))[::-1]] if prof[0][0] > 1e-6 else []
        F += [tuple(range((m - 1) * n, m * n))] if prof[-1][0] > 1e-6 else []
    return np.concatenate(V) + np.asarray(at, float), F


def bolt(at, r=0.012, h=0.010, axis=2, sign=1):
    a = np.arange(6) * math.pi / 3
    V = np.concatenate([np.stack([r * k * np.cos(a), r * k * np.sin(a), np.full(6, sign * z)], 1) for k, z in ((1, -0.002), (1, 0.8 * h), (0.86, h))])
    V = {2: V, 0: V[:, [2, 0, 1]], 1: V[:, [1, 2, 0]]}[axis]
    F = [(i * 6 + k, i * 6 + (k + 1) % 6, (i + 1) * 6 + (k + 1) % 6, (i + 1) * 6 + k) for i in range(2) for k in range(6)] + [tuple(range(12, 18)), tuple(range(6))[::-1]]
    return V + np.asarray(at, float), [f[::-1] for f in F] if sign < 0 else F


def mirrored(VF):
    V, F = np.asarray(VF[0], float), [tuple(f) for f in VF[1]]
    return merged((V, F), (V * (-1, 1, 1), [f[::-1] for f in F]))



# ---------------------------------------------------------------- flat regions, cut and given thickness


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

def sheet(g, step, lo, hi):
    """A flat triangulated region g(u, v) < 0: (n, 2) points and triangles."""
    ax = [np.linspace(lo[i], hi[i], int(math.ceil((hi[i] - lo[i]) / step)) + 1) for i in (0, 1)]
    X, Z = np.meshgrid(*ax, indexing="ij")
    V = np.stack([X.ravel(), np.zeros(X.size), Z.ravel()], 1)
    i = np.arange(X.size).reshape(X.shape)
    q = [i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()]
    F = np.concatenate([np.stack([q[0], q[1], q[2]], 1), np.stack([q[0], q[2], q[3]], 1)])
    V, F = cut(V, F, lambda P: g(P[:, 0], P[:, 2]))[0]
    return V[:, [0, 2]], F


def slab(g, axis, a, b, step, lo, hi, drop=None):
    """The region g(u, v) < 0 of the plane across an axis, thick from a to b along it; drop(u, v) sinks both faces."""
    P, F = sheet(g, step, lo, hi)
    n = len(P)
    off = drop(P[:, 0], P[:, 1]) if drop else np.zeros(n)
    V = np.concatenate([np.insert(P, axis, h - off, 1) for h in (a, b)])
    E = rim(F, n)
    s, t = E[:, 0], E[:, 1]
    F = np.concatenate([F[:, ::-1], F + n, np.stack([s, t, t + n], 1), np.stack([s, t + n, s + n], 1)])
    return V, (F[:, ::-1] if axis == 1 else F)


def rrect(u, v, c, half, r):
    """Signed distance to a rounded rectangle."""
    a, b = np.abs(u - c[0]) - half[0] + r, np.abs(v - c[1]) - half[1] + r
    return np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - r


def capsule2(u, v, p, q, r):
    d = np.subtract(q, p)
    t = np.clip(((u - p[0]) * d[0] + (v - p[1]) * d[1]) / (d @ d), 0, 1)
    return np.hypot(u - p[0] - t * d[0], v - p[1] - t * d[1]) - r


def halved(lo, hi):
    """A box kept on the +x side of the saw cut, or None."""
    return None if hi[0] <= 0 else ((max(lo[0], 0.0), lo[1], lo[2]), hi)


def boxes(rows, half=False):
    out = []
    for lo, hi in rows:
        q = halved(lo, hi) if half else (lo, hi)
        if q:
            out.append(box(*q))
    return merged(*out)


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
