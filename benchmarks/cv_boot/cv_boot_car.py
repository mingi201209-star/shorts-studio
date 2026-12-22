"""EP.73. The car of the two car shots: a small four-door hatchback on the CC0 sedan's own wheelbase, track and hubs.

The coachwork is two smooth implicit solids (the body up to the shoulder, the cabin above it). A mesh is sampled off each, refined
where an edge will run, and every shut line, wheel arch, lamp, grille and window is cut out of that one surface, so that a panel, its
glass and its lamp lens lie flush and share one curvature. The normals are the solids' own gradients. Everything is built for the
right half (x >= 0) and mirrored. Metres; x across, y forward, z up; the wheels stand on z = 0."""

from __future__ import annotations

import math

import numpy as np

import bpy

from benchmarks.brake_vanes import vane_set as VS

FRONT_Y, REAR_Y, HUB_Z, HUB_X = 1.08664, -1.22536, 0.2805, 0.70932
TYRE_R, ARCH_R = 0.2805, 0.322

# ---------------------------------------------------------------- the shape


def spline(xs, ys):
    """A natural cubic through the points, straight beyond its ends."""
    x, y = np.asarray(xs, float), np.asarray(ys, float)
    n, h = len(x), np.diff(x)
    A, b = np.eye(n), np.zeros(n)
    for i in range(1, n - 1):
        A[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]
        b[i] = 6 * ((y[i + 1] - y[i]) / h[i] - (y[i] - y[i - 1]) / h[i - 1])
    m = np.linalg.solve(A, b)
    s0 = (y[1] - y[0]) / h[0] - h[0] * m[1] / 6
    s1 = (y[-1] - y[-2]) / h[-1] + h[-1] * m[-2] / 6

    def f(q):
        q = np.asarray(q, float)
        i = np.clip(np.searchsorted(x, q) - 1, 0, n - 2)
        a, c = x[i + 1] - q, q - x[i]
        v = (m[i] * a**3 + m[i + 1] * c**3) / (6 * h[i]) + (y[i] / h[i] - m[i] * h[i] / 6) * a + (y[i + 1] / h[i] - m[i + 1] * h[i] / 6) * c
        return np.where(q < x[0], y[0] + s0 * (q - x[0]), np.where(q > x[-1], y[-1] + s1 * (q - x[-1]), v))
    return f


def smax(a, b, r, p=2.3):
    """The larger of two distances with a fillet of about r between them (softer than a circle where it runs out)."""
    u, v = np.maximum(a + r, 0), np.maximum(b + r, 0)
    return np.minimum(np.maximum(a, b), -r) + (u**p + v**p) ** (1 / p)


def step(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * t * (t * (6 * t - 15) + 10)


def bump(v, c, w):
    return np.exp(-(((v - c) / w) ** 2))


def softplus(v, w):
    return w * np.logaddexp(0.0, v / w)


NOSE = spline((0.16, 0.24, 0.32, 0.42, 0.52, 0.60, 0.68, 0.78), (-0.115, -0.045, -0.008, 0.0, -0.006, -0.026, -0.050, -0.092))
TAIL = spline((0.16, 0.26, 0.42, 0.55, 0.70, 0.95), (-0.10, -0.02, 0.0, -0.012, -0.040, -0.085))
HOOD = spline((-2.1, -1.7, -1.0, 0.0, 0.5, 0.85, 1.15, 1.45, 1.72, 1.95), (0.915, 0.945, 0.950, 0.938, 0.925, 0.908, 0.880, 0.838, 0.782, 0.712))


def crease_z(y):
    return 0.704 - 0.018 * (y - 0.9)


def hood_edge(y):
    """Where the bonnet's raised middle falls away (x)."""
    return 0.36 + 0.13 * (1.9 - y)


HANDLES = (-0.215, -0.930)  # (the pulls' middles, y)


def body(P):
    """The lower body: inside < 0."""
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    zc = crease_z(y)
    W = 0.799 - 0.010 * ((y + 0.1) / 1.6) ** 2 - 0.42 * softplus(z - zc, 0.0035) - 0.55 * softplus(0.285 - z, 0.012)
    doors = step(0.80, 0.52, y) * step(-0.98, -0.72, y)
    under = softplus(zc - z, 0.0035) / 0.075  # the flank falls away under the crease and comes back out to the sill
    W = W - 0.0165 * under * np.exp(1 - under) * (0.45 + 0.55 * doors) * step(1.62, 1.30, y) + 0.008 * bump(z, 0.335, 0.035) * doors
    for ya in (FRONT_Y, REAR_Y):
        rho = np.hypot(y - ya, z - HUB_Z)
        W = W + 0.021 * bump(rho, ARCH_R, 0.060)
    for yh in HANDLES:
        W = W - 0.012 * np.exp(-(((y - yh) / 0.060) ** 4) - (((z - 0.742) / 0.022) ** 2))
    front = y - (1.926 + NOSE(z) - 0.125 * (x / 0.7) ** 2.4)
    rear = -y - (2.055 + TAIL(z) - 0.095 * (x / 0.7) ** 2.6)
    edge = hood_edge(y)
    fore = step(0.55, 0.95, y)
    top = z - (HOOD(y) - 0.050 * (x / 0.7) ** 2 + fore * (0.013 * bump(x, 0.672, 0.050) + 0.014 * (1 - step(edge - 0.034, edge + 0.034, x))))
    f = smax(x - W, front, 0.24)
    f = smax(f, rear, 0.20)
    f = smax(f, top, 0.062)
    return smax(f, 0.185 - z, 0.035)


ROOF = spline((-1.75, -1.3, -0.8, -0.3, 0.1, 0.45), (1.268, 1.328, 1.364, 1.378, 1.368, 1.335))
WS_N = np.array([0.523, 0.852])  # (the screen's lean: its outward normal in y, z)


def screen_v(P):
    """How far up the windscreen a point is, from its foot at the cowl (m)."""
    return -(P[:, 1] - 0.90) * WS_N[1] + (P[:, 2] - 0.90) * WS_N[0]


def cabin_side(P):
    y, z = P[:, 1], P[:, 2]
    return np.abs(P[:, 0]) - (0.722 - 0.27 * (z - 0.90) - 0.22 * (z - 0.90) ** 2 - 0.034 * ((y + 0.30) / 1.1) ** 2)


def screen(P):
    x = np.abs(P[:, 0])
    v = screen_v(P)
    return (P[:, 1] - 0.90) * WS_N[0] + (P[:, 2] - 0.90) * WS_N[1] + 0.165 * x**2 + 0.030 * (x / 0.6) ** 4 - 0.055 * v * (0.82 - v)


def hatch(P):
    return -0.800 * (P[:, 1] + 1.560) + 0.600 * (P[:, 2] - 1.300) + 0.15 * P[:, 0] ** 2


def cabin(P):
    """The cabin: inside < 0."""
    roof = P[:, 2] - (ROOF(P[:, 1]) - 0.052 * (np.abs(P[:, 0]) / 0.55) ** 2.2)
    f = smax(screen(P), roof, 0.13)
    f = smax(f, hatch(P), 0.09)
    f = smax(f, cabin_side(P), 0.062)
    return smax(f, 0.70 - P[:, 2], 0.02)


def grad(f, P, e=2e-4):
    g = np.stack([f(P + d) - f(P - d) for d in np.eye(3) * e], 1)
    return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-12)


def settle(f, P, steps=5, keep_x0=True):
    """Points moved square onto the surface f = 0 (those on the car's middle plane stay in it)."""
    P, e = np.array(P, float), 2e-4
    mid = np.abs(P[:, 0]) < 1e-7
    for _ in range(steps):
        g = np.stack([f(P + d) - f(P - d) for d in np.eye(3) * e], 1) / (2 * e)
        if keep_x0:
            g[mid, 0] = 0
        P = P - (f(P) / np.maximum((g * g).sum(1), 0.2))[:, None] * g
    return P


def nose_u(P):
    """A distance round the front of the car from its middle (m, about true on the surface)."""
    return 0.75 * np.arctan2(np.abs(P[:, 0]), P[:, 1] - 1.15)


def on_nose(u, z, sink=0.0):
    """The body's point at (u, z) round the front, sunk below the skin."""
    u, z = np.broadcast_arrays(np.asarray(u, float), np.asarray(z, float))
    a = u.ravel() / 0.75
    D = np.stack([np.sin(a), np.cos(a), 0 * a], 1)
    O = np.stack([0 * a, 1.15 + 0 * a, z.ravel()], 1)
    lo, hi = np.zeros(len(a)), np.full(len(a), 1.3)
    for _ in range(40):
        m = (lo + hi) / 2
        inn = body(O + m[:, None] * D) < 0
        lo, hi = np.where(inn, m, lo), np.where(inn, hi, m)
    P = O + lo[:, None] * D
    return P - np.reshape(sink, (-1, 1)) * grad(body, P)


# ---------------------------------------------------------------- triangles that can be refined and cut


def _rays(f, O, D, far=1.6):
    lo, hi = np.zeros(len(O)), np.full(len(O), far)
    for _ in range(42):
        m = (lo + hi) / 2
        inn = f(O + m[:, None] * D) < 0
        lo, hi = np.where(inn, m, lo), np.where(inn, hi, m)
    return O + lo[:, None] * D


def sampled(f, z0, ys, corners, low, rows, r_in):
    """Half a solid as triangles: sections fanned round it from an axis (turning at the front and rear corners), each section's
    points spread evenly along it from angle low to the top's middle."""
    y0, y1 = ys
    nf, ns, nr = corners
    a = np.concatenate([np.zeros(nf), np.linspace(0, 1, ns), np.ones(nr)])
    ang = np.concatenate([np.linspace(0, math.pi / 2, nf, endpoint=False), np.full(ns, math.pi / 2), np.linspace(math.pi / 2, math.pi, nr + 1)[1:]])
    axis = y0 + (y1 - y0) * a
    D = np.stack([np.sin(ang), np.cos(ang)], 1)
    D[0, 0] = D[-1, 0] = 0.0
    n = len(a)

    def section(th):
        k = th.shape[1]
        O = np.stack([r_in * D[:, 0], axis + r_in * D[:, 1], np.full(n, z0)], 1).repeat(k, 0)
        d = np.repeat(D, k, 0)
        t = th.ravel()
        return _rays(f, O, np.stack([d[:, 0] * np.cos(t), d[:, 1] * np.cos(t), np.sin(t)], 1)).reshape(n, k, 3)
    roof = _rays(f, np.stack([0 * a, axis, np.full(n, z0)], 1), np.tile((0, 0, 1.0), (n, 1)))  # each section ends right on the middle plane
    top = math.pi / 2 + np.arctan2(r_in, roof[:, 2] - z0)
    th = low + (top[:, None] - low) * np.linspace(0, 1, 90)
    S = section(th)
    s = np.concatenate([np.zeros((n, 1)), np.cumsum(np.linalg.norm(np.diff(S, axis=1), axis=2), 1)], 1)
    even = np.stack([np.interp(np.linspace(0, s[i, -1], rows), s[i], th[i]) for i in range(n)])
    P = section(even)
    P[:, -1] = roof
    P[0, :, 0] = P[-1, :, 0] = 0.0
    P[..., 0] = np.maximum(P[..., 0], 0.0)
    i = np.arange(n * rows).reshape(n, rows)
    q = [i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()]
    F = np.concatenate([np.stack([q[0], q[1], q[2]], 1), np.stack([q[0], q[2], q[3]], 1)])
    return weld(P.reshape(-1, 3), F)


def weld(V, F, tol=1e-6):
    key = np.round(V / tol).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    F = inv.reshape(-1)[F]
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 2] != F[:, 0])]
    return tidy(V[first], F)


def tidy(V, F):
    used = np.unique(F)
    at = np.full(len(V), -1)
    at[used] = np.arange(len(used))
    return V[used], at[F]


def _edges(F):
    """Every triangle side as an index into the unique edges."""
    E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    n = int(F.max()) + 1
    key, inv = np.unique(E[:, 0].astype(np.int64) * n + E[:, 1], return_inverse=True)
    return np.stack([key // n, key % n], 1), inv.reshape(3, -1).T


def refine(V, F, f, want):
    """Splits the edges want(their middles, their lengths) picks, the new points set down on the surface; no cracks."""
    U, at = _edges(F)
    mid = (V[U[:, 0]] + V[U[:, 1]]) / 2
    cut = want(mid, L := np.linalg.norm(V[U[:, 0]] - V[U[:, 1]], axis=1))
    # a triangle's longest edge is cut whenever another of its edges is: no slivers
    for _ in range(12):
        some = cut[at].any(1)
        longest = at[np.arange(len(F)), np.argmax(L[at], 1)]
        new = cut.copy()
        new[longest[some]] = True
        if (new == cut).all():
            break
        cut = new
    idx = np.full(len(U), -1)
    idx[cut] = len(V) + np.arange(cut.sum())
    V2 = np.concatenate([V, settle(f, mid[cut], 3)])
    m = idx[at]
    k = (m >= 0).sum(1)
    out = [F[k == 0]]
    for r in range(3):  # each rotation of the triangle
        a, b, c = F[:, r], F[:, (r + 1) % 3], F[:, (r + 2) % 3]
        ab, bc, ca = m[:, r], m[:, (r + 1) % 3], m[:, (r + 2) % 3]
        s = (k == 1) & (ab >= 0)
        out += [np.stack([a, ab, c], 1)[s], np.stack([ab, b, c], 1)[s]]
        s = (k == 2) & (ca < 0)
        out += [np.stack([ab, b, bc], 1)[s], np.stack([a, ab, bc], 1)[s], np.stack([a, bc, c], 1)[s]]
    s = k == 3
    a, b, c, ab, bc, ca = *F[s].T, *m[s].T
    out += [np.stack(t, 1) for t in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))]
    return V2, np.concatenate(out)


def cut(V, F, g):
    """The surface parted along g(points) = 0: (V, F of g < 0), (V, F of g > 0), the new edge's points lying on g = 0."""
    if not len(F):
        return (V, F), (V, F)
    s = g(V)
    s = np.where(np.abs(s) < 1e-7, 1e-7, s)
    U, at = _edges(F)
    x = s[U[:, 0]] * s[U[:, 1]] < 0
    A, B, a, b = V[U[x, 0]], V[U[x, 1]], s[U[x, 0]], s[U[x, 1]]
    lo, hi = np.zeros(len(A)), np.ones(len(A))
    for _ in range(14):  # (g is not straight along an edge)
        t = (lo + hi) / 2
        same = g(A + t[:, None] * (B - A)) * a > 0
        lo, hi = np.where(same, t, lo), np.where(same, hi, t)
    t = np.clip((lo + hi) / 2, 0.002, 0.998)
    idx = np.full(len(U), -1)
    idx[x] = len(V) + np.arange(x.sum())
    V2 = np.concatenate([V, A + t[:, None] * (B - A)])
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
    return tuple(tidy(V2, np.concatenate(parts[k])) for k in (True, False))


def rim(V, F, near=None):
    """The open edge's directed edges (their triangle on the left), those near(points) picks; the middle plane is no edge."""
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    n = len(V)
    key, back = E[:, 0] * n + E[:, 1], E[:, 1] * n + E[:, 0]
    E = E[~np.isin(key, back)]
    E = E[~((np.abs(V[E[:, 0], 0]) < 1e-6) & (np.abs(V[E[:, 1], 0]) < 1e-6))]
    if near is not None:
        E = E[near(V[E[:, 0]]) & near(V[E[:, 1]])]
    return E


def hem(V, F, f, near, depth, lip=0.0010, slope=0.0):
    """The panel's edge folded in: a small radius, then a flange depth metres down. (V, F, N) of the strip alone."""
    E = rim(V, F, near)
    if not len(E):
        return np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros((0, 3))
    ids, inv = np.unique(E, return_inverse=True)
    e = inv.reshape(-1, 2)
    P = V[ids]
    N = grad(f, P)
    T = np.zeros_like(P)
    d = P[e[:, 1]] - P[e[:, 0]]
    np.add.at(T, e[:, 0], d)
    np.add.at(T, e[:, 1], d)
    out = np.cross(T, N)
    out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-12)
    rings = [(P, N), (P + out * 0.35 * lip - N * 0.10 * lip, 0.85 * N + 0.5 * out), (P + out * lip - N * lip, out + 0.1 * N), (P + out * (lip + slope * depth) - N * depth, out)]
    n = len(P)
    VV = np.concatenate([r[0] for r in rings])
    NN = np.concatenate([r[1] / np.linalg.norm(r[1], axis=1, keepdims=True) for r in rings])
    FF = []
    for k in range(3):
        a, b = e[:, 0] + k * n, e[:, 1] + k * n
        FF += [np.stack([b, a, a + n], 1), np.stack([b, a + n, b + n], 1)]
    return VV, np.concatenate(FF), NN


def near_edge(f, edges, sizes):
    """What refine should split: edges longer than size within reach of a line to come (coarser behind y = -0.5, never in the picture)."""
    def pick(size, reach):
        def want(m, L):
            out = (L > size) & ((m[:, 1] > -0.5) | (size > 0.015))
            out[out] = edges(m[out]) < reach + L[out] / 2
            return out
        return want
    return [pick(*q) for q in sizes]


def chains(V, E, pitch=0.014):
    """Open edges as polylines of evenly spaced points, longest first."""
    nxt, out = {int(a): int(b) for a, b in E}, []
    starts = [a for a in nxt if a not in set(nxt.values())] + list(nxt)
    seen = set()
    for a in starts:
        line = []
        while a in nxt and a not in seen:
            seen.add(a)
            line.append(a)
            a = nxt[a]
        if line:
            line.append(a)
            q = V[line]
            d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
            t = np.linspace(0, d[-1], max(2, int(round(d[-1] / pitch)) + 1))
            out.append(np.stack([np.interp(t, d, q[:, k]) for k in range(3)], 1))
    return sorted(out, key=len, reverse=True)


# ---------------------------------------------------------------- outlines


def poly(pts, r=0.0):
    """A rounded polygon's signed distance as a function of two coordinates."""
    A = np.asarray(pts, float)
    if r:  # shrink it by r first, then grow it round again
        area = np.sum(A[:, 0] * np.roll(A[:, 1], -1) - np.roll(A[:, 0], -1) * A[:, 1])
        d = np.roll(A, -1, 0) - A
        n = np.stack([d[:, 1], -d[:, 0]], 1) * np.sign(area)
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        off = (n * A).sum(1) - r
        prev = np.roll(n, 1, 0), np.roll(off, 1)
        A = np.array([np.linalg.solve(np.stack([p, q]), [a, b]) for p, q, a, b in zip(prev[0], n, prev[1], off)])

    def sd(u, v):
        p = np.stack([u, v], 1)
        best, sign = np.full(len(p), 1e9), np.ones(len(p))
        for a, b in zip(A, np.roll(A, -1, 0)):
            e, w = b - a, p - a
            t = np.clip((w @ e) / (e @ e), 0, 1)
            best = np.minimum(best, ((w - t[:, None] * e) ** 2).sum(1))
            up, down = (p[:, 1] >= a[1]) & (p[:, 1] < b[1]), (p[:, 1] < a[1]) & (p[:, 1] >= b[1])
            left = e[0] * w[:, 1] - e[1] * w[:, 0]
            sign = np.where((up & (left > 0)) | (down & (left < 0)), -sign, sign)
        return sign * np.sqrt(best) - r
    return sd


def line(pts):
    """The distance to a polyline."""
    A = np.asarray(pts, float)

    def d(u, v):
        p, best = np.stack([u, v], 1), np.full(len(u), 1e9)
        for a, b in zip(A, A[1:]):
            e, w = b - a, p - a
            t = np.clip((w @ e) / (e @ e), 0, 1)
            best = np.minimum(best, ((w - t[:, None] * e) ** 2).sum(1))
        return np.sqrt(best)
    return d


def signed_line(pts):
    """line() with a sign: which side of its nearest stretch a point is on."""
    A = np.asarray(pts, float)

    def d(u, v):
        p, best, sign = np.stack([u, v], 1), np.full(len(u), 1e9), np.ones(len(u))
        for a, b in zip(A, A[1:]):
            e, w = b - a, p - a
            t = np.clip((w @ e) / (e @ e), 0, 1)
            q = ((w - t[:, None] * e) ** 2).sum(1)
            sign = np.where(q < best, np.where(e[0] * w[:, 1] - e[1] * w[:, 0] > 0, 1.0, -1.0), sign)
            best = np.minimum(best, q)
        return sign * np.sqrt(best)
    return d


def smooth_line(pts, n=13):
    A = np.asarray(pts, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=1))])
    t = np.linspace(0, s[-1], n)
    return np.stack([spline(s, A[:, k])(t) for k in range(A.shape[1])], 1)


LAMP = poly(((0.352, 0.602), (0.500, 0.594), (0.640, 0.612), (0.800, 0.664), (0.905, 0.722), (0.760, 0.733), (0.560, 0.712), (0.345, 0.672)), 0.011)
GRILLE = poly(((-0.300, 0.572), (0.300, 0.572), (0.334, 0.608), (0.329, 0.669), (0.0, 0.676), (-0.329, 0.669), (-0.334, 0.608)), 0.010)
INTAKE = poly(((-0.440, 0.314), (0.440, 0.314), (0.375, 0.478), (0.0, 0.488), (-0.375, 0.478)), 0.024)
FOG = poly(((0.530, 0.352), (0.725, 0.372), (0.700, 0.462), (0.545, 0.478)), 0.016)
TAIL_LAMP = poly(((1.20, 0.660), (1.80, 0.700), (1.78, 0.860), (1.35, 0.850)), 0.02)  # (u measured round the tail)
DLO = poly(((0.655, 0.948), (0.150, 1.262), (-0.300, 1.292), (-0.950, 1.274), (-1.330, 1.190), (-1.390, 1.060), (-1.050, 1.003), (-0.200, 0.965)), 0.022)
FRONT_DOOR = smooth_line(((0.560, 0.960), (0.575, 0.86), (0.590, 0.70), (0.588, 0.50), (0.560, 0.292)))
MID_DOOR = smooth_line(((-0.312, 0.985), (-0.318, 0.80), (-0.322, 0.60), (-0.318, 0.292)))
REAR_DOOR = smooth_line(((-1.105, 1.02), (-1.095, 0.90), (-1.040, 0.72), (-0.955, 0.590), (-0.880, 0.480), (-0.850, 0.380), (-0.845, 0.292)))
SILL = ((0.560, 0.292), (-0.845, 0.292))
BUMPER = smooth_line(((1.360, 0.470), (1.430, 0.520), (1.500, 0.585), (1.560, 0.650), (1.600, 0.705)))
REAR_BUMPER = smooth_line(((-1.500, 0.470), (-1.580, 0.560), (-1.700, 0.620), (-1.850, 0.640)))


def side_uv(P):
    return P[:, 1], P[:, 2]


def nose_uv(P):
    return nose_u(P), P[:, 2]


def lamp_g(P):
    return np.where(P[:, 1] > 1.25, LAMP(*nose_uv(P)), 1.0)


def grille_g(P):
    return np.where(P[:, 1] > 1.5, GRILLE(*nose_uv(P)), 1.0)


def intake_g(P):
    return np.where(P[:, 1] > 1.5, INTAKE(*nose_uv(P)), 1.0)


def fog_g(P):
    return np.where(P[:, 1] > 1.3, FOG(*nose_uv(P)), 1.0)


def tail_g(P):
    u = 0.75 * np.arctan2(np.abs(P[:, 0]), -(P[:, 1] + 1.25))
    return np.where(P[:, 1] < -1.3, poly(((0.44, 0.690), (0.80, 0.720), (0.90, 0.800), (0.62, 0.850), (0.46, 0.830)), 0.015)(u, P[:, 2]), 1.0)


def arch_g(P):
    rho = np.minimum(np.hypot(P[:, 1] - FRONT_Y, P[:, 2] - HUB_Z), np.hypot(P[:, 1] - REAR_Y, P[:, 2] - HUB_Z))
    return np.where((np.abs(P[:, 0]) > 0.42) & (P[:, 2] < 0.68), rho - ARCH_R, 1.0)


def hood_g(P):
    x, y = np.abs(P[:, 0]), P[:, 1]
    side = x - (0.632 - 0.085 * step(1.0, 1.9, y) - 0.02 * bump(y, 1.35, 0.3))
    front = y - (1.852 - 0.135 * (x / 0.7) ** 2.4)
    back = (0.850 - 0.10 * (x / 0.6) ** 2) - y
    return smax(smax(side, front, 0.05, 2.0), back, 0.03, 2.0)


def cowl_g(P):
    x, y = np.abs(P[:, 0]), P[:, 1]
    return np.maximum.reduce([x - 0.632, y - (0.846 - 0.10 * (x / 0.6) ** 2), 0.35 - y, 0.80 - P[:, 2]])


GAP = 0.0021  # half a shut line


def _seams():
    """Every shut line as (its signed distance, where it exists)."""
    def on(pts, where):
        return (lambda P: np.where(where(P), signed_line(pts)(*side_uv(P)), 1.0)), (lambda P: np.where(where(P), line(pts)(*side_uv(P)), 1.0))
    flank = lambda P: (np.abs(P[:, 0]) > 0.60) & (P[:, 1] > -1.45) & (P[:, 1] < 1.62)  # noqa: E731
    tail = lambda P: (np.abs(P[:, 0]) > 0.45) & (P[:, 1] < -1.4)  # noqa: E731
    top = lambda P: (P[:, 2] > 0.655) & (P[:, 1] > 0.3)  # noqa: E731
    return [on(q, flank) for q in (FRONT_DOOR, MID_DOOR, REAR_DOOR, SILL, BUMPER)] + [on(REAR_BUMPER, tail)] + [
        ((lambda P: np.where(top(P), hood_g(P), 1.0)), (lambda P: np.where(top(P), np.abs(hood_g(P)), 1.0)))]


def seams_g(P):
    """The shut lines: < 0 inside a gap."""
    return np.minimum.reduce([d(P) for _, d in _seams()]) - GAP


def scored(V, F, g):
    """The same surface with points along g = 0: a gap narrower than a triangle is found from its middle."""
    (a, fa), (b, fb) = cut(V, F, g)
    return weld(np.concatenate([a, b]), np.concatenate([fa, fb + len(a)])) if len(fa) and len(fb) else (V, F)


CLAD_Z = 0.252


def clad_g(P):
    return P[:, 2] - CLAD_Z


def ws_g(P):
    """The windscreen's black edge: < 0 inside."""
    v = screen_v(P)
    return smax(smax(cabin_side(P) + 0.052, v - 0.735, 0.03, 2.0), 0.020 - v, 0.03, 2.0)


def rs_g(P):
    v = -0.600 * (P[:, 1] + 1.560) - 0.800 * (P[:, 2] - 1.300)
    return smax(smax(cabin_side(P) + 0.060, 0.075 - v, 0.03, 2.0), v - 0.40, 0.03, 2.0)


def dlo_g(P):
    return np.where(np.abs(P[:, 0]) > 0.40, DLO(*side_uv(P)), 1.0)


def pane_g(P):
    """The side glass inside its black frame: the pillar, the quarter light's post and the mirror's foot are left black."""
    y, z = side_uv(P)
    bars = np.maximum.reduce([0.034 - np.abs(y + 0.318), 0.010 - np.abs(y + 1.075), y - (0.520 - 0.30 * (z - 0.95))])
    return np.maximum(dlo_g(P) + 0.013, bars)


def roof_mid(P):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    return np.where((z > 1.20) & (y < 0.12) & (y > -1.42), x - (0.492 - 0.02 * ((y + 0.4) / 1.0) ** 2), 1.0)


def roof_g(P):
    """The pressed drip channel along each side of the roof."""
    return np.abs(roof_mid(P)) - 0.0050


# ---------------------------------------------------------------- objects


class Yard:
    """Collects the car's pieces, mirrors the half ones and turns them into objects."""

    def __init__(self, root, M):
        self.root, self.M, self.out = root, M, []

    def skin(self, name, pieces, mat, part="body", parent=None, mirror=True):
        """A smooth-shaded object from (V, F, N) pieces with their own normals."""
        pieces = [p for p in pieces if len(p[1])]
        if not pieces:
            return None
        V, F, N, k = [], [], [], 0
        for v, f, n in pieces:
            for s in ((1, -1) if mirror else (1,)):
                S = np.array([s, 1.0, 1.0])
                V.append(v * S)
                N.append(n * S)
                F.append((f if s > 0 else f[:, ::-1]) + k)
                k += len(v)
        V, F, N = np.concatenate(V), np.concatenate(F), np.concatenate(N)
        c = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        back = (c * N[F].mean(1)).sum(1) < 0
        F[back] = F[back][:, ::-1]
        me = bpy.data.meshes.new(name)
        me.vertices.add(len(V))
        me.vertices.foreach_set("co", V.astype(np.float32).ravel())
        me.loops.add(3 * len(F))
        me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel())
        me.polygons.add(len(F))
        me.polygons.foreach_set("loop_start", np.arange(0, 3 * len(F), 3, dtype=np.int32))
        me.update(calc_edges=True)
        me.materials.append(self.M[mat])
        me.shade_smooth()
        me.normals_split_custom_set_from_vertices(N.astype(np.float32))
        return self._add(bpy.data.objects.new(name, me), part, parent, link=True)

    def mesh(self, name, VF, mat, part="body", parent=None, mirror=False, sharp=35.0, smooth=True):
        V, F = np.asarray(VF[0], float), [tuple(f) for f in VF[1]]
        if mirror:
            n = len(V)
            F = F + [tuple(i + n for i in f[::-1]) for f in F]
            V = np.concatenate([V, V * (-1, 1, 1)])
        return self._add(VS.mesh_obj(name, V, F, [self.M[mat]], smooth=smooth, part=part, sharp=sharp), part, parent)

    def _add(self, o, part, parent, link=False):
        if link:
            bpy.context.collection.objects.link(o)
        o["part"], o.parent = part, parent or self.root
        self.out.append(o)
        return o


def merged(*parts):
    V, F, k = [], [], 0
    for v, f in parts:
        V.append(np.asarray(v, float))
        F += [tuple(int(i) + k for i in q) for q in f]
        k += len(v)
    return np.concatenate(V), F


def tube(path, r, n=8, flat=1.0, up=(0, 0, 1), caps=True):
    """A round or flattened (across up) bar along a path; r may change along it."""
    P = np.asarray(path, float)
    r = np.broadcast_to(np.asarray(r, float), len(P))
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    A = np.cross(T, up)
    A /= np.maximum(np.linalg.norm(A, axis=1, keepdims=True), 1e-9)
    B = np.cross(A, T)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    V = (P[:, None] + r[:, None, None] * (np.cos(a)[:, None] * A[:, None] * flat + np.sin(a)[:, None] * B[:, None])).reshape(-1, 3)
    F = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(P) - 1) for k in range(n)]
    if caps:
        F += [tuple(range(n))[::-1], tuple(range((len(P) - 1) * n, len(P) * n))]
    return V, F


def turned(prof, n=48, centre=(0, 0, 0), axis=(1, 0, 0), closed=False):
    """A profile of (radius, along) turned round an axis."""
    ax = np.asarray(axis, float) / np.linalg.norm(axis)
    e = np.cross(ax, (0, 0, 1.0) if abs(ax[2]) < 0.9 else (1.0, 0, 0))
    e /= np.linalg.norm(e)
    g = np.cross(ax, e)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    ring = np.cos(a)[:, None] * e + np.sin(a)[:, None] * g
    V = np.concatenate([np.asarray(centre) + r * ring + h * ax for r, h in prof])
    m = len(prof)
    F = [(i * n + k, i * n + (k + 1) % n, ((i + 1) % m) * n + (k + 1) % n, ((i + 1) % m) * n + k) for i in range(m if closed else m - 1) for k in range(n)]
    return V, F


def pillow(centre, half, e=0.35, n=(28, 14), lean=0.0):
    """A soft box: a superellipsoid, leaned back round x."""
    u, v = np.linspace(-math.pi, math.pi, n[0], endpoint=False), np.linspace(-math.pi / 2, math.pi / 2, n[1])
    U, W = np.meshgrid(u, v)

    def c(t):
        return np.sign(np.cos(t)) * np.abs(np.cos(t)) ** e

    def s(t):
        return np.sign(np.sin(t)) * np.abs(np.sin(t)) ** e
    P = np.stack([c(W) * c(U), c(W) * s(U), s(W)], -1).reshape(-1, 3) * half
    ca, sa = math.cos(lean), math.sin(lean)
    P = P @ np.array([[1, 0, 0], [0, ca, sa], [0, -sa, ca]])
    F = [(i * n[0] + k, i * n[0] + (k + 1) % n[0], (i + 1) * n[0] + (k + 1) % n[0], (i + 1) * n[0] + k) for i in range(n[1] - 1) for k in range(n[0])]
    return P + centre, F


def across(u, z, sink):
    """on_nose from the right side (u < 0) to the left (u > 0) of the middle."""
    u = np.asarray(u, float)
    Q = on_nose(np.abs(u), z, np.broadcast_to(np.asarray(sink, float), u.shape))
    Q[:, 0] *= np.where(u < 0, -1, 1)
    return Q


def lattice(region, lo, hi, pitch, sink, r, slopes=(0.62, -0.62), step_u=0.024):
    """Wires laid under the skin of the nose, crossing, cut off at a region's outline (0.004 inside its flange)."""
    runs = []
    for m in slopes:
        reach = abs(m) * (hi[0] - lo[0])
        for z0 in np.arange(lo[1] - reach, hi[1] + reach, pitch):
            u = np.arange(lo[0], hi[0], step_u)
            z = z0 + m * (u - (lo[0] if m > 0 else hi[0]))
            ok = region(u, z) < 0.003
            runs += [(u[q], z[q]) for q in np.split(np.arange(len(u)), np.flatnonzero(np.diff(ok.astype(int))) + 1) if ok[q[0]] and len(q) > 1]
    u, z = (np.concatenate([q[k] for q in runs]) for k in (0, 1))
    P = across(u, z, sink)
    return merged(*(tube(q, r, 4) for q in np.split(P, np.cumsum([len(q[0]) for q in runs])[:-1])))


# ---------------------------------------------------------------- the pieces


def _near(g, eps=2e-5):
    return lambda P: np.abs(g(P)) < eps


def lower_body(Y):
    V, F = sampled(body, 0.52, (1.15, -1.25), (30, 62, 14), -math.pi / 2 * 0.98, 56, 0.30)
    V = settle(body, V)
    V, F = scored(V, F, lambda P: np.where((np.abs(P[:, 0]) > 0.5) & (P[:, 1] < 1.62), P[:, 2] - crease_z(P[:, 1]), 1.0))

    def edges(P):
        x, y = np.abs(P[:, 0]), P[:, 1]
        hood = np.where((P[:, 2] > 0.70) & (y > 0.6), np.maximum(np.minimum(np.abs(x - hood_edge(y)) - 0.034, np.abs(x - 0.672) - 0.045), 0), 1.0)
        flank = np.where(x > 0.6, np.abs(P[:, 2] - crease_z(y)), 1.0)
        return np.minimum.reduce([hood, flank, np.abs(seams_g(P) + GAP), np.abs(arch_g(P)), np.abs(lamp_g(P)), np.abs(grille_g(P)), np.abs(intake_g(P)), np.abs(fog_g(P)), np.abs(tail_g(P))])
    for want in near_edge(body, edges, ((0.022, 0.006), (0.012, 0.0))):
        V, F = refine(V, F, body, want)
    M = V, F
    _, M = cut(*M, lambda P: np.maximum(cabin(P) + 0.004, 0.72 - P[:, 2]))  # the cabin stands here
    _, M = cut(*M, arch_g)
    hems = {"paint": [hem(*M, body, _near(arch_g), 0.024, 0.004)]}
    clad, M = cut(*M, clad_g)
    lens, M = cut(*M, lamp_g)
    hems["paint"].append(hem(*M, body, _near(lamp_g), 0.012))
    tail, M = cut(*M, tail_g)
    for g, depth in ((grille_g, 0.030), (intake_g, 0.045), (fog_g, 0.038)):
        _, M = cut(*M, g)
        hems.setdefault("trim", []).append(hem(*M, body, _near(g), depth, 0.003))
    cowl, M = cut(*M, cowl_g)
    for g, _ in _seams():
        M = scored(*M, g)
    _, M = cut(*M, seams_g)
    hems["paint"].append(hem(*M, body, _near(seams_g), 0.014))
    Y.skin("Body panels", [(*M, grad(body, M[0]))] + hems["paint"], "paint")
    Y.skin("Lower openings", hems["trim"], "black")
    Y.skin("Lower cladding", [(*clad, grad(body, clad[0]))], "plastic")
    Y.skin("Cowl panel", [(*cowl, grad(body, cowl[0]))], "plastic")
    # behind the openings and gaps: the dark inner structure, the same shape 5 cm further in
    inner = cut(*cut(V, F, lambda P: np.maximum(1.32 - P[:, 1], P[:, 2] - 0.79))[0], lambda P: np.minimum(lamp_g(P) + 0.0, arch_g(P) - 0.02))[1]
    N = grad(body, inner[0])
    Y.skin("Front structure", [(inner[0] - 0.052 * N, inner[1], N)], "black")
    return lens, tail


def lamps(Y, lens, tail):
    N = grad(body, lens[0])
    Y.skin("Headlamp lens", [(lens[0] - 0.0012 * N, lens[1], N), hem(lens[0] - 0.0012 * N, lens[1], body, None, 0.010)], "lens")
    # a deep black housing under the lens
    Y.skin("Headlamp housing", [(lens[0] - 0.062 * N, lens[1], N), hem(lens[0] - 0.004 * N, lens[1], body, None, 0.060, 0.0004)], "bezel")
    parts = {"chrome": [], "glass": [], "black": [], "drl": [], "amber": []}
    for u, z, r in ((0.585, 0.658, 0.0290), (0.452, 0.642, 0.0250)):
        p = on_nose(u, z)[0]
        n = np.array([0.10, 0.99, 0.02])
        n /= np.linalg.norm(n)
        c = p - 0.055 * grad(body, p[None])[0]
        parts["chrome"].append(turned([(r * 1.02, 0.026), (r * 1.13, 0.029), (r * 1.17, 0.022), (r * 1.17, -0.012)], 48, c, n))
        parts["black"].append(turned([(r * 1.02, 0.026), (r * 0.98, 0.010), (r * 0.95, -0.012)], 48, c, n))
        dome = [(r * 0.99 * math.sin(a), 0.004 + 0.024 * math.cos(a)) for a in np.linspace(math.pi / 2, 0.02, 14)]
        parts["glass"].append(turned(dome, 48, c, n))
    bowl = [(0.004 + 0.021 * t, 0.024 * t * t - 0.004) for t in np.linspace(0, 1, 12)]
    for u, z in ((0.700, 0.684), (0.758, 0.700)):
        p = on_nose(u, z)[0]
        parts["chrome"].append(turned([(b * 0.86, h) for b, h in bowl], 32, p - 0.044 * grad(body, p[None])[0], (0.35, 0.93, 0.05)))
        parts["amber"].append(turned([(0.0105 * math.sin(a), -0.001 + 0.011 * math.cos(a)) for a in np.linspace(math.pi / 2, 0.05, 8)], 20, p - 0.040 * grad(body, p[None])[0], (0.35, 0.93, 0.05)))
    u = np.linspace(0.368, 0.850, 60)
    low = np.interp(u, (0.352, 0.500, 0.640, 0.800, 0.905), (0.602, 0.594, 0.612, 0.664, 0.722)) + 0.0145
    parts["drl"].append(tube(on_nose(u, spline(u[::6], low[::6])(u), np.full(60, 0.013)), 0.0052, 10))
    parts["black"].append(tube(on_nose(u, spline(u[::6], low[::6])(u) + 0.0075, np.full(60, 0.020)), 0.0050, 8))
    for k, mat in (("chrome", "chrome"), ("glass", "projector"), ("black", "bezel"), ("drl", "drl"), ("amber", "amber")):
        Y.mesh("Headlamp " + k, merged(*parts[k]), mat, mirror=True)
    N = grad(body, tail[0])
    Y.skin("Tail lamp", [(tail[0] - 0.001 * N, tail[1], N)], "tail")


def face(Y):
    """Grille, badge bar, intake, fog lamps, the lip."""
    Y.mesh("Grille mesh", lattice(GRILLE, (-0.34, 0.570), (0.34, 0.678), 0.0165, 0.020, 0.0019), "gloss")
    Y.mesh("Intake mesh", lattice(INTAKE, (-0.44, 0.318), (0.44, 0.512), 0.0230, 0.034, 0.0024), "gloss")
    u = np.linspace(-0.318, 0.318, 70)

    bar = [tube(across(u, np.full(70, 0.628 + dz), 0.006), 0.0050, 10) for dz in (-0.030, 0.0, 0.030)]
    Y.mesh("Badge bar", merged(*bar), "satin")
    u2 = np.linspace(-0.415, 0.415, 70)
    Y.mesh("Intake blades", merged(tube(across(u2, np.full(70, 0.398), 0.016), 0.0085, 10), tube(across(u2 * 1.02, np.full(70, 0.345), 0.012), 0.0075, 10)), "plastic")
    p = on_nose(0.0, 0.628)[0]
    Y.mesh("Badge", merged(turned([(0.0, 0.0065), (0.020, 0.0060), (0.0245, 0.0040)], 48, p, (0, 1, 0.05))), "gloss")
    Y.mesh("Badge ring", merged(turned([(0.0240, 0.0035), (0.0255, 0.0078), (0.0285, 0.0072), (0.0298, 0.0020), (0.0298, -0.012)], 48, p, (0, 1, 0.05)),
                                tube([p + (-0.020, 0.0085, -0.001), p + (0, 0.0095, 0.012), p + (0.020, 0.0085, -0.001)], 0.0022, 8)), "chrome")
    fog = {"chrome": [], "glass": [], "plastic": []}
    p = on_nose(0.622, 0.418)[0]
    n = np.array([0.18, 0.98, 0.0])
    c = p - 0.030 * grad(body, p[None])[0]
    fog["chrome"].append(turned([(0.004, -0.010), (0.018, -0.004), (0.0300, 0.012), (0.0325, 0.013), (0.0335, 0.004)], 40, c, n))
    fog["glass"].append(turned([(0.0305 * math.sin(a), 0.010 + 0.007 * math.cos(a)) for a in np.linspace(math.pi / 2, 0.03, 10)], 40, c, n))
    fog["plastic"].append(turned([(0.0335, 0.012), (0.0370, 0.016), (0.0420, 0.012), (0.0440, -0.030)], 40, c, n))
    ub = np.linspace(0.535, 0.715, 14)
    fog["plastic"] += [tube(on_nose(ub, np.full(14, z), np.full(14, 0.026)), 0.0045, 8) for z in (0.372, 0.392, 0.448, 0.466)]
    for k, mat in (("chrome", "chrome"), ("glass", "lens"), ("plastic", "plastic")):
        Y.mesh("Fog lamp " + k, merged(*fog[k]), mat, mirror=True)
    ul = np.linspace(-0.62, 0.62, 80)
    Y.mesh("Front lip", tube(across(ul, 0.226 + 0.018 * (np.abs(ul) / 0.62) ** 3, -0.002), 0.012, 10, flat=1.0), "plastic")
    gx = np.concatenate([np.linspace(-0.300, 0.300, 40), (0.334, 0.329), np.linspace(0.329, -0.329, 40)[1:], (-0.334, -0.300)])
    gz = np.concatenate([np.full(40, 0.572), (0.608, 0.669), 0.676 - 0.007 * np.abs(np.linspace(1, -1, 40)[1:]), (0.608, 0.572)])
    Y.mesh("Grille surround", tube(across(gx, gz, 0.0005), 0.0042, 8, caps=False), "satin", sharp=60)
    # washer jets, a tow-eye cover and two park sensors: small things a real bumper has
    small = []
    for us in (0.255, 0.60):
        q = on_nose(us, 0.548)[0]
        small.append(turned([(0.0, 0.0012), (0.0080, 0.0012), (0.0092, 0.0002), (0.0092, -0.006)], 28, q, grad(body, q[None])[0]))
    Y.mesh("Bumper sensors", merged(*small), "satin_paint", mirror=True)


def cabin_parts(Y):
    V, F = sampled(cabin, 0.72, (0.15, -1.05), (30, 34, 16), 0.0, 34, 0.0)
    V = settle(cabin, V)

    def edges(P):
        return np.minimum.reduce([np.abs(ws_g(P)), np.abs(ws_g(P) + 0.026), np.abs(dlo_g(P)), np.abs(pane_g(P)), np.abs(rs_g(P)), np.abs(roof_g(P)), np.abs(body(P))])
    for want in near_edge(cabin, edges, ((0.022, 0.004), (0.012, 0.0))):
        V, F = refine(V, F, cabin, want)
    _, M = cut(V, F, lambda P: body(P) + 0.006)
    ws, M = cut(*M, ws_g)
    rs, M = cut(*M, rs_g)
    dlo, M = cut(*M, dlo_g)
    M = scored(*M, roof_mid)
    chan, M = cut(*M, roof_g)
    paint = [(*M, grad(cabin, M[0])), hem(*M, cabin, _near(dlo_g), 0.010, 0.0015), hem(*M, cabin, _near(ws_g), 0.008), hem(*M, cabin, _near(rs_g), 0.008), hem(*M, cabin, _near(roof_g), 0.008)]
    Y.skin("Cabin and roof", paint, "paint")

    def sunk(m, d, f=cabin):
        n = grad(f, m[0])
        return m[0] - d * n, m[1], n
    Y.skin("Roof channel", [sunk(chan, 0.005)], "rubber")
    glass, frit = cut(*ws, lambda P: ws_g(P) + 0.026)
    Y.skin("Windscreen", [sunk(glass, 0.003)], "glass")
    rglass, rfrit = cut(*rs, lambda P: rs_g(P) + 0.030)
    Y.skin("Rear screen", [sunk(rglass, 0.003)], "glass")
    pane, frame = cut(*dlo, pane_g)
    Y.skin("Black glass edges", [sunk(frit, 0.003), sunk(rfrit, 0.003)], "frit")
    Y.skin("Side frames", [sunk(frame, 0.002), hem(sunk(frame, 0.002)[0], frame[1], cabin, lambda P: np.abs(pane_g(P)) < 1.5e-3, 0.006)], "gloss")
    Y.skin("Side glass", [sunk(pane, 0.006)], "glass")
    seals = []
    for m, g, r, d in ((ws, ws_g, 0.0036, 0.0015), (rs, rs_g, 0.0036, 0.0015)):
        for ch in chains(m[0], rim(*m, _near(g))):
            if len(ch) > 6:
                seals.append(tube(ch - d * grad(cabin, ch), r, 6))
    Y.mesh("Screen seals", merged(*seals), "rubber", mirror=True)
    mould = [tube(ch - 0.001 * grad(cabin, ch), 0.0042, 8) for ch in chains(dlo[0], rim(*dlo, _near(dlo_g))) if len(ch) > 6]
    Y.mesh("Window moulding", merged(*mould), "rubber", mirror=True)
    foot = [tube(ch, 0.0045, 6) for ch in chains(M[0], rim(*M, lambda P: np.abs(body(P) + 0.006) < 2e-4)) if len(ch) > 4]
    if foot:
        Y.mesh("Belt seal", merged(*foot), "rubber", mirror=True)
    # wipers lie on the glass: arm, blade and spindle cap
    arm, blade = [], []
    for foot_x, tip_x, park in ((-0.30, 0.20, 0.090), (0.22, 0.56, 0.085)):
        x = np.linspace(foot_x, tip_x, 24)
        v = np.linspace(0.018, park, 24) + 0.012 * np.sin(np.linspace(0, math.pi, 24))
        P = np.stack([x, 0.90 - WS_N[1] * v, 0.90 + WS_N[0] * v], 1)
        P = settle(screen, P, 6, keep_x0=False)
        N = grad(screen, P)
        arm.append(tube(P + (0.018 - 0.004 * np.linspace(0, 1, 24))[:, None] * N, np.linspace(0.0065, 0.0035, 24), 6, up=(0, 0.5, 0.85)))
        arm.append(turned([(0.0, 0.016), (0.012, 0.014), (0.016, 0.004), (0.016, -0.030)], 24, P[0] + 0.010 * N[0], N[0]))
        xb = np.linspace(tip_x - 0.36, tip_x + 0.10 if tip_x < 0.4 else tip_x + 0.02, 24)
        B = np.stack([xb, 0.90 - WS_N[1] * np.full(24, park + 0.006), 0.90 + WS_N[0] * np.full(24, park + 0.006)], 1)
        B = settle(screen, B, 6, keep_x0=False)
        blade.append(tube(B + 0.0055 * grad(screen, B), 0.0055, 6))
    Y.mesh("Wiper arms", merged(*arm), "plastic")
    Y.mesh("Wiper blades", merged(*blade), "rubber")
    y = np.linspace(-0.98, -1.12, 12)
    h = 0.048 * np.linspace(0.02, 1, 12) ** 0.7 * np.where(np.linspace(0, 1, 12) > 0.85, 0.75, 1)
    top = ROOF(y)
    V = np.concatenate([np.stack([s * 0.016 * np.sin(np.linspace(0.25, 2.6, 12)), y, top - 0.004], 1) for s in (-1, 1)] + [np.stack([0 * y, y - 0.02, top + h], 1)])
    F = [(i, i + 1, 24 + i + 1, 24 + i) for i in range(11)] + [(12 + i + 1, 12 + i, 24 + i, 24 + i + 1) for i in range(11)] + [(11, 23, 35), (12, 0, 24)]
    Y.mesh("Roof aerial", (V, F), "gloss")


def mirrors_and_handles(Y):
    V, F = pillow((0, 0, 0), (0.104, 0.074, 0.066), 0.72, (56, 30))
    V[:, 2] -= 0.10 * (V[:, 0] + 0.03)                       # drops a little outwards
    V[:, 1] *= 1 - 0.9 * np.maximum(V[:, 0], 0)               # and thins
    shell_at = np.array([0.905, 0.560, 1.000])
    tri = np.array([t for q in F for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))])
    keep, _ = cut(V, tri, lambda P: -0.030 - P[:, 1])
    low, up = cut(*keep, lambda P: P[:, 2] + 0.10 * P[:, 0] + 0.028)
    Y.mesh("Mirror caps", (up[0] + shell_at, up[1]), "paint", mirror=True, sharp=60)
    Y.mesh("Mirror lower shells", (low[0] + shell_at, low[1]), "plastic", mirror=True, sharp=60)
    back = [i for i in range(56)]
    a = np.linspace(0, 2 * math.pi, 56, endpoint=False)
    ring = np.stack([0.101 * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.72, 0 * a, 0.063 * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** 0.72], 1)
    ring[:, 2] -= 0.10 * (ring[:, 0] + 0.03)
    Y.mesh("Mirror backs", (ring * (0.97, 1, 0.97) + shell_at + (0, -0.026, 0), [back]), "plastic", mirror=True)
    Y.mesh("Mirror glass", (ring * (0.88, 1, 0.86) + shell_at + (0, -0.028, 0), [back]), "chrome", mirror=True)
    # the foot starts inside the door's mirror corner and ends inside the shell
    path = smooth_line(((0.665, 0.545, 0.945), (0.735, 0.548, 0.950), (0.800, 0.553, 0.958), (0.862, 0.560, 0.975)), 16)
    Y.mesh("Mirror feet", tube(path, np.interp(np.arange(16), (0, 5, 15), (0.034, 0.024, 0.022)), 16, flat=1.35), "plastic", mirror=True, sharp=50)
    a = np.linspace(-0.082, 0.090, 20)
    y = 0.0735 * (1 - np.abs(a / 0.104) ** (2 / 0.72)) ** 0.36 * (1 - 0.9 * np.maximum(a, 0))
    lampline = np.stack([a, y - 0.001, -0.10 * (a + 0.03) - 0.018], 1) + shell_at
    Y.mesh("Mirror repeaters", tube(lampline, 0.0042, 8), "amber", mirror=True)
    pulls, cups = [], []
    for yh in HANDLES:
        t = np.linspace(-1, 1, 26)
        P = np.stack([np.full(26, 0.80), yh + 0.092 * t, np.full(26, 0.744)], 1)
        P[:, 0] = _rays(body, P * (0, 1, 1), np.tile((1.0, 0, 0), (26, 1)))[:, 0]
        skin = np.interp(P[:, 1], P[[0, -1], 1], P[[0, -1], 0])
        P[:, 0] = skin + 0.020 * (1 - np.abs(t) ** 6) - 0.006
        pulls.append(tube(P, 0.0115 * (1 - 0.25 * t**6), 12, flat=0.62, up=(0, 0, 1)))
        cups.append(turned([(0.0, 0.0008), (0.0055, 0.0006), (0.0062, -0.004)], 20, (P[2, 0] + 0.0070, P[2, 1], P[2, 2]), (1, 0, 0)))
    Y.mesh("Door handles", merged(*pulls), "paint", mirror=True)
    Y.mesh("Door locks", merged(*cups), "satin", mirror=True)


def inside(Y):
    """What is seen dimly through the glass, and the dark floor under it all."""
    Y.mesh("Dashboard", merged(pillow((0, 0.560, 0.840), (0.60, 0.200, 0.085), 0.4), pillow((-0.33, 0.44, 0.905), (0.16, 0.09, 0.035), 0.5)), "cloth")
    seats = []
    for x in (-0.33, 0.33):
        seats += [pillow((x, -0.200, 0.880), (0.215, 0.060, 0.260), 0.5, lean=0.28), pillow((x, 0.02, 0.640), (0.22, 0.25, 0.075), 0.5),
                  pillow((x, -0.300, 1.185), (0.115, 0.045, 0.075), 0.6, lean=0.18), tube([(x - 0.05, -0.27, 1.05), (x - 0.05, -0.295, 1.16)], 0.006, 8), tube([(x + 0.05, -0.27, 1.05), (x + 0.05, -0.295, 1.16)], 0.006, 8)]
    seats += [pillow((0, -1.000, 0.880), (0.56, 0.070, 0.230), 0.4, lean=0.30), pillow((0, -0.76, 0.66), (0.56, 0.22, 0.08), 0.4)]
    Y.mesh("Seats", merged(*seats), "cloth")
    c, a = np.array([-0.33, 0.300, 0.945]), np.linspace(0, 2 * math.pi, 41)
    e1, e2 = np.array([1.0, 0, 0]), np.array([0, 0.40, 0.917])
    wheel = [tube(c + 0.178 * (np.cos(a)[:, None] * e1 + np.sin(a)[:, None] * e2), 0.014, 10, up=(0.0, 0.917, -0.40), caps=False), pillow(c + (0, 0.02, 0), (0.06, 0.03, 0.05), 0.6)]
    wheel += [tube([c + (0, 0.02, 0), c + 0.172 * (math.cos(k) * e1 + math.sin(k) * e2)], 0.012, 8) for k in (0.1, math.pi - 0.1, 1.5 * math.pi)]
    wheel.append(tube([c + (0, 0.02, -0.01), c + (0, 0.22, -0.10)], 0.030, 12))
    Y.mesh("Steering wheel", merged(*wheel), "cloth")
    Y.mesh("Rear-view mirror", merged(pillow((0, 0.215, 1.205), (0.115, 0.016, 0.032), 0.5), tube([(0, 0.215, 1.210), (0, 0.268, 1.262)], 0.007, 8)), "gloss")
    # the floor and sills, closed below; the beams that carry the hubs
    trays = [pillow((0, 0.0, 0.300), (0.735, 0.74, 0.115), 0.12, (48, 16)), pillow((0, 1.18, 0.300), (0.47, 0.62, 0.110), 0.12, (48, 16)), pillow((0, -1.32, 0.320), (0.47, 0.60, 0.120), 0.12, (48, 16)),
             pillow((0, 1.10, 0.560), (0.50, 0.50, 0.17), 0.2, (48, 16)), pillow((0, -1.32, 0.560), (0.52, 0.52, 0.22), 0.2, (48, 16))]
    trays += [tube([(-0.640, y, HUB_Z), (0.640, y, HUB_Z)], 0.030, 16, up=(0, 0, 1)) for y in (FRONT_Y, REAR_Y)]
    Y.mesh("Floor and beams", merged(*trays), "black")
    liners = []
    for ya in (FRONT_Y, REAR_Y):
        a = np.linspace(math.radians(-13), math.radians(193), 60)
        rings = []
        for x, r in ((0.788, 0.330), (0.770, 0.338), (0.560, 0.338), (0.530, 0.330), (0.505, 0.300), (0.500, 0.02)):
            rings.append(np.stack([np.full(60, x), ya + r * np.cos(a), HUB_Z + r * np.sin(a)], 1))
        V = np.concatenate(rings)
        F = [(i * 60 + k, i * 60 + k + 1, (i + 1) * 60 + k + 1, (i + 1) * 60 + k) for i in range(5) for k in range(59)]
        liners.append((V, F))
        liners += [tube(np.stack([np.linspace(0.555, 0.772, 6), np.full(6, ya + 0.3365 * math.cos(t)), np.full(6, HUB_Z + 0.3365 * math.sin(t))], 1), 0.004, 6) for t in np.radians(np.arange(10, 180, 17))]
    Y.mesh("Wheel arch liners", merged(*liners), "liner", mirror=True)
    # a spring leg and a brake caliper's bracket fill the front arches behind the wheels
    leg = [tube([(0.575, FRONT_Y - 0.03, 0.31), (0.545, FRONT_Y - 0.06, 0.60)], 0.026, 16), tube([(0.565, FRONT_Y - 0.03, 0.29), (0.560, FRONT_Y - 0.02, 0.27)], 0.05, 16)]
    Y.mesh("Spring legs", merged(*leg), "black", mirror=True)
    ex = tube(smooth_line(((0.42, -1.70, 0.245), (0.43, -1.90, 0.240), (0.43, -2.045, 0.235)), 10), 0.024, 20)
    Y.mesh("Tail pipe", ex, "satin")


def tyre_profile():
    """(radius, across) of the tyre from bead to bead: flat tread, round shoulders, a bulged sidewall with its rim protector."""
    half = [(0.1900, 0.070), (0.1960, 0.0780), (0.2010, 0.0835), (0.2040, 0.0868), (0.2075, 0.0880), (0.2160, 0.0888), (0.2300, 0.0896), (0.2440, 0.0880),
            (0.2560, 0.0842), (0.2655, 0.0785), (0.2725, 0.0715), (0.2768, 0.0635), (0.2790, 0.0545), (0.2800, 0.0420), (0.2803, 0.0290)]
    rib = [(0.2742, 0.0275), (0.2742, 0.0205), (0.2804, 0.0190), (0.2805, 0.0050), (0.2744, 0.0038)]
    side = half + rib
    return side + [(r, -x) for r, x in side[::-1]]


def wheel(Y, key, node, side):
    """One wheel in its hub's frame, its face to +x; side -1 turns it for the car's left."""
    def put(name, VF, mat, sharp=35.0, part=key, parent=node):
        V = np.asarray(VF[0], float) * (side, 1, 1)
        Y.mesh(f"{key} {name}", (V, VF[1]), mat, part=part, parent=parent, sharp=sharp)
    put("tyre", turned(tyre_profile(), 160), f"tyre {key}", 30)
    # the rim: lip, drop centre, inner flange
    lip = [(0.1895, 0.0735), (0.1965, 0.0800), (0.1970, 0.0830), (0.1945, 0.0850), (0.1895, 0.0838), (0.1850, 0.0760), (0.1790, 0.0560), (0.1660, 0.0380), (0.1640, -0.0300), (0.1800, -0.0550), (0.1950, -0.0750), (0.1975, -0.0800), (0.1900, -0.0800)]
    put("rim", turned(lip, 120), "alloy")
    spokes = []
    for k in range(5):
        for off in (-0.155, 0.155):
            a0, a1 = 2 * math.pi * k / 5 + 0.52 * off, 2 * math.pi * k / 5 + 1.35 * off
            t = np.linspace(0, 1, 12)
            r = 0.040 + (0.1870 - 0.040) * t
            a = a0 + (a1 - a0) * t**0.8
            x = 0.0700 + 0.0100 * np.sin(math.pi * t * 0.9) - 0.004 * t
            half = (0.0135 - 0.0030 * np.sin(math.pi * t) + 0.0045 * t**4)
            C = np.stack([x, r * np.cos(a), r * np.sin(a)], 1)
            T = np.gradient(C, axis=0)
            T /= np.linalg.norm(T, axis=1, keepdims=True)
            B = np.cross(T, (1.0, 0, 0))
            B /= np.linalg.norm(B, axis=1, keepdims=True)
            sec = ((-1.0, 0.0), (-0.86, 0.0035), (-0.45, 0.0050), (0.45, 0.0050), (0.86, 0.0035), (1.0, 0.0), (0.80, -0.020), (-0.80, -0.020))
            V = np.concatenate([C[i] + np.array([half[i] * u * B[i] + (h, 0, 0) for u, h in sec]) for i in range(12)])
            spokes.append((V, [(i * 8 + j, i * 8 + (j + 1) % 8, (i + 1) * 8 + (j + 1) % 8, (i + 1) * 8 + j) for i in range(11) for j in range(8)] + [tuple(range(8)), tuple(range(88, 96))[::-1]]))
    hub = turned([(0.0, 0.0660), (0.0295, 0.0660), (0.0300, 0.0700), (0.0420, 0.0760), (0.0620, 0.0740), (0.0700, 0.0640), (0.0700, 0.0440)], 60)
    put("spokes", merged(*spokes, hub), "alloy", 40)
    put("centre cap", merged(turned([(0.0, 0.0775), (0.0200, 0.0770), (0.0270, 0.0745), (0.0285, 0.0650)], 40)), "gloss")
    put("cap ring", turned([(0.0262, 0.0745), (0.0275, 0.0768), (0.0292, 0.0752), (0.0296, 0.0660)], 40), "chrome")
    nuts = []
    for k in range(5):
        a = 2 * math.pi * (k + 0.5) / 5
        c = (0, 0.0500 * math.cos(a), 0.0500 * math.sin(a))
        nuts.append(turned([(0.0, 0.0860), (0.0055, 0.0855), (0.0080, 0.0820), (0.0085, 0.0640)], 6, c))
    put("wheel nuts", merged(*nuts), "satin", 25)
    disc = [(0.0600, 0.0340), (0.0850, 0.0340), (0.1390, 0.0340), (0.1400, 0.0330), (0.1400, 0.0150), (0.1390, 0.0140), (0.0600, 0.0140)]
    put("brake disc", turned(disc, 96), "disc")
    put("brake bell", turned([(0.0, 0.0480), (0.0660, 0.0480), (0.0700, 0.0440), (0.0720, 0.0340), (0.0720, 0.0100)], 60), "cast")
    a = math.radians(200 if key.startswith("front") else -20)
    C = [np.array([0, 0.118 * math.cos(a + s), 0.118 * math.sin(a + s)]) for s in (-0.30, -0.1, 0.1, 0.30)]
    put("valve", tube([(0.071, 0.168 * math.cos(2.2), 0.168 * math.sin(2.2)), (0.088, 0.160 * math.cos(2.2), 0.160 * math.sin(2.2))], 0.0032, 8), "rubber")
    cal = tube(np.array(C) + (0.024, 0, 0), 0.027, 12, flat=0.9, up=(1, 0, 0))
    V = np.asarray(cal[0]) * (side, 1, 1) + (HUB_X * side, FRONT_Y if key.startswith("front") else REAR_Y, HUB_Z)
    carrier = tube([(HUB_X * side + 0.024 * side, *(C[1][1:] + (V[:, 1].mean() * 0 + (FRONT_Y if key.startswith("front") else REAR_Y), HUB_Z))), (0.60 * side, FRONT_Y if key.startswith("front") else REAR_Y, HUB_Z)], 0.020, 10)
    Y.mesh(f"{key} caliper", merged((V, cal[1]), carrier), "cast", part=key + "_support")


# ---------------------------------------------------------------- the car


def build(car, M, tread) -> dict:
    """The CC0 car's coachwork and wheels taken off its hubs and this one put on them; the returned dict keeps the old one's keys.
    M: materials (cv_boot_set.car_materials); tread(node): the tyre's rubber in its wheel's own frame."""
    root = car["root"]
    for o in list(root.children_recursive):
        if o.type == "MESH" and not str(o.get("part")).endswith("_support"):
            bpy.data.objects.remove(o, do_unlink=True)
    M = dict(M)
    for key, w in car["wheels"].items():
        M["tyre " + key] = tread(w["node"])
    Y = Yard(root, M)
    lens, tail = lower_body(Y)
    lamps(Y, lens, tail)
    face(Y)
    cabin_parts(Y)
    mirrors_and_handles(Y)
    inside(Y)
    for key, w in car["wheels"].items():
        wheel(Y, key, w["node"], -1 if key.endswith("left") else 1)
    geom = dict(car["geom"], tyre_radius=TYRE_R, nose=1.926, tail=2.055, roof=1.378, body_half_width=0.815)
    return dict(car, geom=geom, coachwork=Y.out)
