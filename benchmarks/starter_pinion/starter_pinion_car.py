"""EP.83. The real car of the first and last shots: a generic five-door compact, nobody's in particular (no badge, no plate, no letters),
its running gear, and the house and driveway it stands in front of. Plain numpy meshes in metres at their real size (no Blender).

The car's frame: x across, y along with the nose at -y (toward the lens), z up from the ground, the origin between the axles. Its skin is one
lofted net of cross sections from nose to tail; lamps, grille, seams and trims are patches laid on it by casting them onto the net."""

from __future__ import annotations

import functools
import math

import numpy as np

from benchmarks.muffler_drain.muffler_geom import box, grid, join, lathe, moved, prism, ring, rot, sweep
from benchmarks.turbocharger.turbo_geom import merge, plain, shift

AT = (40.0, 0.0, 0.0)  # where the driveway stands (metres; the workshop is at the origin)
ENGINE_AT = np.array([0.10, -1.16, 0.415])  # the crankshaft's flywheel end in the car
NOSE, TAIL = -1.98, 2.02
AXLES = (-1.20, 1.30)
WHEEL_R, TRACK = 0.305, 0.742
ARCH = 0.352
HALF = 0.865


def _spline(knots):
    """A smooth curve through (x, y) knots without overshoot (monotone cubic)."""
    x, y = (np.array(v, float) for v in zip(*knots))
    h, d = np.diff(x), np.diff(y) / np.diff(x)
    m = np.empty(len(x))
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(x) - 1):
        m[i] = 0.0 if d[i - 1] * d[i] <= 0 else 3 * (h[i - 1] + h[i]) / ((2 * h[i] + h[i - 1]) / d[i - 1] + (h[i] + 2 * h[i - 1]) / d[i])

    def f(q):
        q = np.clip(np.asarray(q, float), x[0], x[-1])
        k = np.clip(np.searchsorted(x, q) - 1, 0, len(x) - 2)
        t = (q - x[k]) / h[k]
        return (2 * t**3 - 3 * t**2 + 1) * y[k] + (t**3 - 2 * t**2 + t) * h[k] * m[k] + (-2 * t**3 + 3 * t**2) * y[k + 1] + (t**3 - t**2) * h[k] * m[k + 1]

    return f


top_z = _spline([(-1.98, 0.735), (-1.90, 0.775), (-1.70, 0.832), (-1.30, 0.905), (-0.98, 0.955), (-0.90, 0.985), (-0.60, 1.165), (-0.30, 1.345), (-0.16, 1.405), (0.10, 1.445), (0.55, 1.462), (1.05, 1.435), (1.42, 1.375), (1.60, 1.275), (1.86, 1.050), (1.94, 0.985), (2.02, 0.940)])
belt_z = _spline([(-1.98, 0.700), (-1.75, 0.785), (-1.30, 0.852), (-0.90, 0.905), (-0.30, 0.925), (0.60, 0.950), (1.40, 0.985), (1.80, 0.975), (2.02, 0.915)])
half_w = _spline([(-1.98, 0.560), (-1.955, 0.660), (-1.90, 0.738), (-1.80, 0.790), (-1.60, 0.826), (-1.20, 0.852), (-0.60, 0.862), (0.60, HALF), (1.30, 0.862), (1.75, 0.826), (1.92, 0.765), (1.99, 0.690), (2.02, 0.600)])
roof_in = _spline([(-1.98, 0.02), (-1.00, 0.04), (-0.60, 0.115), (-0.16, 0.205), (0.60, 0.222), (1.40, 0.215), (1.86, 0.10), (2.02, 0.03)])  # how far the roof's edge stands in from the belt
SILL = 0.205
side_x = _spline([(0.0, 0.905), (0.14, 0.965), (0.42, 1.0), (0.66, 0.990), (0.80, 0.978), (0.93, 0.985), (1.0, 0.955)])  # the side's bulge from the sill (0) to the belt (1): a shoulder line near its top
N_BOTTOM, N_SIDE, N_GLASS, N_ROOF = 5, 34, 12, 20


def section(y):
    """Half a cross section at y: (x, z) from the bottom's middle round to the roof's middle."""
    w, zb, zt, r = float(half_w(y)), float(belt_z(y)), float(top_z(y)), float(roof_in(y))
    out = [(w * 0.905 * t, SILL) for t in np.linspace(0, 1, N_BOTTOM, endpoint=False)]
    out += [(w * float(side_x(t)), SILL + (zb - SILL) * t) for t in np.linspace(0, 1, N_SIDE, endpoint=False)]
    h = max(zt - zb, 0.02)
    x0, x1 = w * float(side_x(1.0)), w * float(side_x(1.0)) - r
    rail = zb + h * (0.84 if h > 0.2 else 0.55 + 0.29 * h / 0.2)
    out += [(x0 + (x1 - x0) * (t + 0.10 * t * (1 - t)), zb + (rail - zb) * t) for t in np.linspace(0, 1, N_GLASS, endpoint=False)]
    e = 2.6
    for t in np.linspace(0, 1, N_ROOF):
        a = t * math.pi / 2
        out.append((x1 * math.cos(a) ** (2 / e), rail + (zt - rail) * math.sin(a) ** (2 / e)))
    return np.array(out)


def _warp(x, y, z):
    """The flat sections bent into a nose and a tail: their middles run ahead of their corners, the bumper ahead of the bonnet's edge."""
    a = np.clip((-1.25 - y) / 0.73, 0.0, 1.0) ** 2
    b = np.clip((y - 1.35) / 0.67, 0.0, 1.0) ** 2
    lean = _lean(z)
    back = _back(z)
    return y + a * (0.17 * (np.abs(x) / 0.8) ** 2.2 + lean) - b * (0.10 * (np.abs(x) / 0.8) ** 2.4 + back)


_lean = _spline([(0.20, 0.085), (0.30, 0.020), (0.42, 0.0), (0.52, 0.004), (0.58, 0.030), (0.70, 0.060), (0.80, 0.105), (1.5, 0.12)])
_back = _spline([(0.20, 0.080), (0.32, 0.010), (0.48, 0.0), (0.58, 0.035), (0.80, 0.055), (1.00, 0.095), (1.5, 0.12)])


def _stations():
    """Where the sections stand: crowded at the ends, at the pillars and the arches."""
    fixed = [NOSE, -1.972, -1.955, -1.93, -1.90, -1.86, -0.96, -0.90, -0.22, -0.16, 0.24, 0.31, 0.98, 1.06, 1.40, 1.46, 1.86, 1.92, 1.96, 1.99, TAIL]
    even = np.arange(-1.82, 1.84, 0.032)
    y = np.unique(np.round(np.concatenate([fixed, [e for e in even if min(abs(e - f) for f in fixed) > 0.014]]), 4))
    return y


GLASS_FRONT, GLASS_REAR = (-0.90, -0.20), (1.46, 1.86)
SIDE_GLASS = (-0.80, 1.30)
PILLAR_B = (0.24, 0.31)


def _nose(end, m, nv, first, columns=20, round_=0.024):
    """The nose between the two sides of its end section, level by level: (its own points, faces, slots); the outer ones are the section's.
    `first` is the number its first own point gets. (One face with a hundred and thirty corners, bent as this nose is, came out in waves.)"""
    X, F, slots, ids = [], [], [], []
    low, high = end[N_BOTTOM, 2], end[m - 1, 2]
    for i in range(N_BOTTOM, m - 1):
        f = np.linspace(-1, 1, columns + 1)[1:-1]
        x, z = end[i, 0] * f, np.full(len(f), end[i, 2])
        up = (end[i, 2] - low) / (high - low)
        X.append(np.column_stack([x, _warp(x, NOSE, z) - round_ * (1 - f ** 2) * math.sin(math.pi * up) ** 0.7, z]))
        k = first + (i - N_BOTTOM) * (columns - 1)
        ids.append([nv - i, *range(k, k + columns - 1), i])
    for r, (a, b) in enumerate(zip(ids, ids[1:])):
        F += [(a[c], a[c + 1], b[c + 1], b[c]) for c in range(columns)]
        slots += [2 if r < 3 else 0] * columns
    return np.concatenate(X), F + [(a, b, m - 1) for a, b in zip(ids[-1], ids[-1][1:])], slots + [0] * columns


@functools.lru_cache(maxsize=None)
def skin():
    """The body's net (V, F, slots): 0 paint, 1 glass, 2 black trim, 3 underside. The wheel arches are cut out of it, their edges laid on the circle."""
    ys = _stations()
    rows = []
    for y in ys:
        s = section(y)
        half = np.column_stack([s[:, 0], _warp(s[:, 0], np.full(len(s), y), s[:, 1]), s[:, 1]])
        rows.append(np.concatenate([half, (half * (-1, 1, 1))[-2:0:-1]]))
    P = np.array(rows)
    V, F = grid(P, close_v=True)
    nv, n = P.shape[1], len(ys)
    m = N_BOTTOM + N_SIDE + N_GLASS + N_ROOF
    slots = []
    for i, j in ((i, j) for i in range(n - 1) for j in range(nv)):
        jj = min(j, nv - 1 - j) if j >= m - 1 else j
        ym = (ys[i] + ys[i + 1]) / 2
        k = 0
        if jj < N_BOTTOM:
            k = 3
        elif jj < N_BOTTOM + 3:
            k = 2
        elif N_BOTTOM + N_SIDE <= jj < N_BOTTOM + N_SIDE + N_GLASS:
            t = jj - N_BOTTOM - N_SIDE
            if SIDE_GLASS[0] < ym < SIDE_GLASS[1] and 1 <= t < N_GLASS - 1 and top_z(ym) - belt_z(ym) > 0.12:
                k = 2 if PILLAR_B[0] < ym < PILLAR_B[1] else 1
            elif SIDE_GLASS[0] - 0.06 < ym < SIDE_GLASS[1] + 0.05 and t < 1:
                k = 2
        elif jj >= N_BOTTOM + N_SIDE + N_GLASS:
            t = jj - N_BOTTOM - N_SIDE - N_GLASS
            if GLASS_FRONT[0] < ym < GLASS_FRONT[1] and t >= 3:
                k = 1
            elif (-0.965 < ym < GLASS_FRONT[0]) and t >= 1:
                k = 2
            elif GLASS_REAR[0] < ym < GLASS_REAR[1] and t >= 4:
                k = 1
        slots.append(k)
    # the very ends: the nose a net of its own from one side of the end section to the other, a little rounder still; the tail (never seen) one face
    X, Fx, sx = _nose(P[0], m, nv, len(V))
    V, F = np.concatenate([V, X]), list(F) + Fx + [tuple((n - 1) * nv + q for q in range(nv))]
    slots += sx + [0]
    # the arches
    C = np.array([V[list(f)].mean(0) for f in F])
    keep = np.ones(len(F), bool)
    for y in AXLES:
        keep &= ~((np.hypot(C[:, 1] - y, C[:, 2] - WHEEL_R) < ARCH) & (np.abs(C[:, 0]) > 0.45))
    front_open = (np.array(slots) == 3) & (C[:, 1] < -0.72)  # (no floor under the engine)
    keep &= ~front_open
    F2 = [f for f, k in zip(F, keep) if k]
    s2 = [s for s, k in zip(slots, keep) if k]
    used = np.zeros(len(V), int)
    gone = np.zeros(len(V), int)
    for f, k in zip(F, keep):
        (used if k else gone)[list(f)] += 1
    edge = np.where((used > 0) & (gone > 0) & (np.abs(V[:, 0]) > 0.45))[0]
    for i in edge:
        for y in AXLES:
            d = V[i, 1:] - (y, WHEEL_R)
            r = np.linalg.norm(d)
            if r < ARCH + 0.05:
                V[i, 1:] = np.array([y, WHEEL_R]) + d / r * ARCH
    keep_v = np.where(used > 0)[0]
    new = -np.ones(len(V), int)
    new[keep_v] = np.arange(len(keep_v))
    return V[keep_v], [tuple(int(new[i]) for i in f) for f in F2], s2


@functools.lru_cache(maxsize=None)
def _tris():
    V, F, _ = skin()
    T = np.array([(f[0], f[i], f[i + 1]) for f in F for i in range(1, len(f) - 1)])
    return V[T]


def cast(P, way):
    """Points of the skin that lines from P along `way` meet first, and the skin's normals there (toward where they came from)."""
    T = _tris()
    way = np.asarray(way, float) / np.linalg.norm(way)
    u = np.cross(way, [0, 0, 1.0] if abs(way[2]) < 0.9 else [1.0, 0, 0])
    u /= np.linalg.norm(u)
    v = np.cross(way, u)
    A = np.stack([T @ u, T @ v], axis=-1)  # the net as the lines see it: flat
    low, high = A.min(1) - 1e-7, A.max(1) + 1e-7
    N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
    out, nor = [], []
    for p in np.atleast_2d(np.asarray(P, float)):
        q = np.array([p @ u, p @ v])
        near = np.where((low[:, 0] <= q[0]) & (high[:, 0] >= q[0]) & (low[:, 1] <= q[1]) & (high[:, 1] >= q[1]))[0]
        best = None
        for k in near:
            a, b, c = A[k]
            det = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if abs(det) < 1e-14:
                continue
            s = ((q[0] - a[0]) * (c[1] - a[1]) - (q[1] - a[1]) * (c[0] - a[0])) / det
            t = ((b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])) / det
            if s < -1e-6 or t < -1e-6 or s + t > 1 + 1e-6:
                continue
            w = T[k, 0] + s * (T[k, 1] - T[k, 0]) + t * (T[k, 2] - T[k, 0])
            far = (w - p) @ way
            if far > 1e-6 and (best is None or far < best[0]):
                best = (far, w, N[k] if N[k] @ way < 0 else -N[k])
        out.append(p if best is None else best[1])
        nor.append(-way if best is None else best[2])
    return np.array(out), np.array(nor)


def patch(P, way, lift, thick=0.004):
    """A net of points (nu, nv, 3) laid on the skin as a thin raised plate."""
    P = np.asarray(P, float)
    nu, nv = P.shape[:2]
    Q, N = cast(P.reshape(-1, 3), way)
    top, low = Q + lift * N, Q + (lift - thick) * N
    V, F = grid(top.reshape(nu, nv, 3))
    n = nu * nv
    rim = [i * nv for i in range(nu)] + [(nu - 1) * nv + j for j in range(1, nv)] + [i * nv + nv - 1 for i in range(nu - 2, -1, -1)] + [j for j in range(nv - 2, 0, -1)]
    F = list(F) + [tuple(n + i for i in f)[::-1] for f in F] + [(a, n + a, n + b, b) for a, b in zip(rim, rim[1:] + rim[:1])]
    return np.concatenate([V, low]), F


def front_patch(low, high, nx=18, nz=6, lift=0.004, way=(0, 1, 0), start=-3.0, thick=0.004):
    """A patch on the nose between two curves given in the front view: low, high: [(x, z)]."""
    u = np.linspace(0, 1, nx)
    a, b = (np.column_stack([np.interp(u, np.linspace(0, 1, len(c)), [q[k] for q in c]) for k in (0, 1)]) for c in (low, high))
    way = np.asarray(way, float) / np.linalg.norm(way)
    rows = []
    for i in range(nx):
        row = []
        for t in np.linspace(0, 1, nz):
            x, z = (1 - t) * a[i] + t * b[i]
            p = np.array([x, -1.4, z])
            row.append(p + way * ((start + 1.4) / way[1]))
        rows.append(row)
    return patch(rows, way, lift, thick)


def seam(points, side, width=0.0055, lift=0.0006):
    """A shut line on the car's side: (y, z) points, laid on by lines across the car."""
    P = np.array(points, float)
    d = np.linalg.norm(np.diff(P, axis=0), axis=1)
    at = np.concatenate([[0], np.cumsum(d)])
    s = np.linspace(0, at[-1], max(6, int(at[-1] / 0.03)))
    Q = np.column_stack([np.interp(s, at, P[:, i]) for i in (0, 1)])
    T = np.gradient(Q, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    N = np.column_stack([-T[:, 1], T[:, 0]]) * width / 2
    net = [[(side * 1.4, *(q - n)), (side * 1.4, *(q + n))] for q, n in zip(Q, N)]
    return patch(net, (-side, 0, 0), lift, 0.002)


def top_seam(points, width=0.0055, lift=0.0006):
    """A shut line seen from above: (x, y) points, laid on by lines from over the car."""
    P = np.array(points, float)
    d = np.linalg.norm(np.diff(P, axis=0), axis=1)
    at = np.concatenate([[0], np.cumsum(d)])
    s = np.linspace(0, at[-1], max(6, int(at[-1] / 0.03)))
    Q = np.column_stack([np.interp(s, at, P[:, i]) for i in (0, 1)])
    T = np.gradient(Q, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    N = np.column_stack([-T[:, 1], T[:, 0]]) * width / 2
    net = [[(*(q - n), 2.0), (*(q + n), 2.0)] for q, n in zip(Q, N)]
    return patch(net, (0, 0, -1), lift, 0.002)


LAMP_LOW = [(0.385, 0.622), (0.52, 0.606), (0.66, 0.612), (0.785, 0.650)]
LAMP_HIGH = [(0.400, 0.668), (0.53, 0.690), (0.67, 0.716), (0.800, 0.742)]


def _mirror(m):
    V = np.asarray(m[0], float) * (-1, 1, 1)
    return (V, [tuple(f)[::-1] for f in m[1]], *m[2:])


def _both(m):
    return join(m, _mirror(m))


def lamps():
    """The headlamps: a dark housing let into each corner, two round lenses and a light strip in it. Slot 0 housing, 1 lens, 2 strip."""
    way = (-0.35, 1.0, 0.0)
    house = front_patch(LAMP_LOW, LAMP_HIGH, 20, 8, 0.004, way)
    out = [plain(_both(house))]
    for x, z, r in ((0.520, 0.650, 0.034), (0.628, 0.664, 0.030)):
        q, n = cast([np.array([x, -1.4, z]) - np.array(way) * 1.6], way)
        dome = lathe([(0.0, 0.0), (r, 0.0), (r, 0.004), (0.86 * r, 0.013), (0.5 * r, 0.019), (0.0, 0.021)], 28)
        rim = ring([(r + 0.001, 0.0), (r + 0.007, 0.0), (r + 0.006, 0.010), (r + 0.001, 0.012)], 28)
        w = n[0] * (1, 1, 0.3)
        w = w / np.linalg.norm(w)
        u = np.cross([0, 0, 1.0], w)
        u /= np.linalg.norm(u)
        R = np.column_stack([u, np.cross(w, u), w])
        out += [(*_both(moved(dome, q[0] + 0.003 * n[0], R)), None), (*_both(moved(rim, q[0] + 0.003 * n[0], R)), "rim")]
    strip = front_patch([(0.405, 0.6655), (0.53, 0.6865), (0.67, 0.7120), (0.785, 0.7360)], [(0.405, 0.6700), (0.53, 0.6920), (0.67, 0.7185), (0.785, 0.7425)], 20, 2, 0.0075, way)
    full = [out[0]] + [(m[0], m[1], [1 if m[2] is None else 3] * len(m[1])) for m in out[1:]] + [(*_both(strip), [2] * 2 * len(strip[1]))]
    return merge(*full)


def grilles():
    """The slim upper grille, the wide lower intake with its slats, the two side recesses, the blank panel. Slot 0 black, 1 dark slats, 2 panel."""
    up = front_patch([(-0.372, 0.618), (0.0, 0.604), (0.372, 0.618)], [(-0.386, 0.664), (0.0, 0.660), (0.386, 0.664)], 30, 5, 0.002)
    low = front_patch([(-0.47, 0.288), (0.0, 0.282), (0.47, 0.288)], [(-0.575, 0.425), (0.0, 0.432), (0.575, 0.425)], 34, 8, 0.002)
    out = [plain(up), plain(low)]
    for z in (0.322, 0.356, 0.390):
        half = np.interp(z, [0.288, 0.425], [0.46, 0.560])
        out.append((*front_patch([(-half, z - 0.0045), (0, z - 0.0045), (half, z - 0.0045)], [(-half, z + 0.0045), (0, z + 0.0045), (half, z + 0.0045)], 30, 2, 0.010, thick=0.010), None))
    for z in (0.627, 0.646):
        out.append((*front_patch([(-0.37, z - 0.003), (0, z - 0.006), (0.37, z - 0.003)], [(-0.37, z + 0.003), (0, z), (0.37, z + 0.003)], 30, 2, 0.009, thick=0.009), None))
    side = front_patch([(0.655, 0.330), (0.735, 0.335)], [(0.665, 0.425), (0.748, 0.430)], 8, 6, 0.002, (-0.35, 1, 0))
    out.append(plain(_both(side)))
    panel = front_patch([(-0.255, 0.470), (0.255, 0.470)], [(-0.255, 0.574), (0.255, 0.574)], 14, 3, 0.012, thick=0.012)
    out.append((*panel, "panel"))
    return merge(*[m if m[2] not in (None, "panel") else (m[0], m[1], [1 if m[2] is None else 2] * len(m[1])) for m in [(x[0], x[1], x[2]) if not isinstance(x[2], (str, type(None))) else x for x in out]])


def seams():
    """Every shut line: bonnet, doors, bumper; and the wipers."""
    out = []
    for s in (1, -1):
        out += [seam([(-0.665, 0.262), (-0.660, 0.62), (-0.690, 0.885)], s), seam([(0.275, 0.262), (0.275, 0.915)], s), seam([(-0.665, 0.262), (0.275, 0.262), (0.93, 0.262)], s),
                seam([(0.93, 0.262), (0.965, 0.50), (1.09, 0.66), (1.155, 0.80), (1.150, 0.955)], s), seam([(-1.545, 0.44), (-1.60, 0.56), (-1.66, 0.655)], s)]
    out += [top_seam([(-0.700, -0.99), (-0.735, -1.30), (-0.700, -1.58), (-0.60, -1.72)]), top_seam([(0.700, -0.99), (0.735, -1.30), (0.700, -1.58), (0.60, -1.72)]),
            top_seam([(-0.60, -1.72), (-0.35, -1.832), (0.0, -1.868), (0.35, -1.832), (0.60, -1.72)])]
    return join(*out)


def handles():
    out = []
    for y in (0.115, 0.865):
        q, _ = cast([(1.4, y, 0.815)], (-1, 0, 0))
        x = q[0][0]
        out.append(moved(box((x - 0.012, y - 0.075, 0.800), (x + 0.024, y + 0.075, 0.826), 0.008)))
    return _both(join(*out))


def mirrors():
    """The door mirrors: a shell and its foot (slot 0 paint, 1 black)."""
    n = 20
    P = []
    for a in np.linspace(0.02, math.pi - 0.02, 13):
        P.append([(0.106 * np.sign(math.cos(b)) * abs(math.cos(b)) ** 0.75 * math.sin(a) ** 0.8, 0.070 * -math.cos(a) * (1.0 if a < math.pi / 2 else 0.35), 0.066 * np.sign(math.sin(b)) * abs(math.sin(b)) ** 0.75 * math.sin(a) ** 0.8) for b in np.linspace(0, 2 * math.pi, n, endpoint=False)])
    V, F = grid(np.array(P), close_v=True)
    shell = (V, F + [tuple(range(n))[::-1], tuple(12 * n + i for i in range(n))])
    shell = moved(shell, (0.965, -0.60, 0.985), rot("z", 0.10))
    foot = sweep([(0.80, -0.62, 0.905), (0.86, -0.615, 0.925), (0.905, -0.605, 0.945)], 0.021, 12)
    return merge(plain(_both(shell)), (*_both(foot), [1] * 2 * len(foot[1])))


def wipers():
    out = []
    for x0, x1, y0 in ((-0.05, -0.60, -0.915), (0.52, 0.02, -0.915)):
        P = [(x0 + (x1 - x0) * t, y0 + 0.035 * t, 2.0) for t in np.linspace(0, 1, 12)]
        Q, N = cast(P, (0, 0, -1))
        out.append(sweep(Q + 0.012 * N, 0.0065, 8))
    return join(*out)


def arch_lips():
    """The arches' rolled edges and the dark wells behind them."""
    out = []
    for y in AXLES:
        a = np.linspace(math.radians(-14), math.radians(194), 40)
        P = [(1.4, y + ARCH * math.cos(q), WHEEL_R + ARCH * math.sin(q)) for q in a]
        Q, _ = cast([(p[0], y + (ARCH + 0.012) * math.cos(q), WHEEL_R + (ARCH + 0.012) * math.sin(q)) for p, q in zip(P, a)], (-1, 0, 0))
        out.append((*_both(sweep(np.column_stack([Q[:, 0] - 0.004, [p[1] for p in P], [p[2] for p in P]]), 0.0075, 8)), None))
        prof = [(ARCH + 0.004, 0.0), (ARCH + 0.004, 0.36), (ARCH - 0.004, 0.36), (ARCH - 0.004, 0.0)]
        half = [[(0.46 + h, y + r * math.cos(q), WHEEL_R + r * math.sin(q)) for r, h in prof] for q in np.linspace(math.radians(-8), math.radians(188), 30)]
        V, F = grid(np.array(half), close_v=True)
        out.append((*_both((V, F + [(3, 2, 1, 0), tuple(29 * 4 + i for i in range(4))])), 1))
    return merge(*[(m[0], m[1], [0 if m[2] is None else 1] * len(m[1])) for m in out])


def wheel():
    """A tyre with its grooves, an alloy rim with ten spokes in pairs, a disc behind. Its axis along x, outside at +x. Slot 0 rubber, 1 alloy, 2 dark."""
    R, w = WHEEL_R, 0.0975
    tyre = ring([(0.206, -0.90 * w), (0.235, -1.02 * w), (0.275, -1.0 * w), (0.297, -0.86 * w), (R, -0.66 * w), (R, -0.30 * w), (R - 0.008, -0.29 * w), (R - 0.008, -0.20 * w), (R, -0.19 * w), (R, 0.19 * w), (R - 0.008, 0.20 * w), (R - 0.008, 0.29 * w), (R, 0.30 * w), (R, 0.66 * w), (0.297, 0.86 * w), (0.275, 1.0 * w), (0.235, 1.02 * w), (0.206, 0.90 * w)], 80, "x")
    barrel = ring([(0.190, -0.85 * w), (0.2055, -0.88 * w), (0.2055, 0.89 * w), (0.212, 0.95 * w), (0.205, 0.99 * w), (0.194, 0.93 * w), (0.190, 0.80 * w)], 72, "x")
    hub = lathe([(0.0, 0.30 * w), (0.058, 0.30 * w), (0.060, 0.62 * w), (0.050, 0.72 * w), (0.030, 0.74 * w), (0.029, 0.70 * w), (0.0, 0.70 * w)], 40, "x")
    spokes = []
    for k in range(5):
        for s in (-1, 1):
            a0, a1 = 2 * math.pi * k / 5 + s * 0.13, 2 * math.pi * k / 5 + s * 0.235
            rows = []
            for t in np.linspace(0, 1, 5):
                r, a = 0.040 + 0.158 * t, a0 + (a1 - a0) * t ** 0.8
                h, d = 0.0125 - 0.0035 * t, 0.62 * w + 0.27 * w * t
                c, u = np.array([0.0, r * math.sin(a), r * math.cos(a)]), np.array([0.0, math.cos(a), -math.sin(a)])
                rows.append([c + u * h + (d - 0.030, 0, 0), c + u * h + (d - 0.006, 0, 0), c + u * 0.6 * h + (d, 0, 0), c - u * 0.6 * h + (d, 0, 0), c - u * h + (d - 0.006, 0, 0), c - u * h + (d - 0.030, 0, 0)])
            V, F = grid(np.array(rows), close_v=True)
            spokes.append((V, F + [tuple(range(6))[::-1], tuple(24 + i for i in range(6))]))
    disc = lathe([(0.0, -0.10 * w), (0.140, -0.10 * w), (0.140, 0.12 * w), (0.0, 0.12 * w)], 48, "x")
    drum = lathe([(0.0, -0.85 * w), (0.189, -0.85 * w), (0.189, -0.20 * w), (0.0, -0.20 * w)], 40, "x")
    return merge(plain(tyre), *[(m[0], m[1], [1] * len(m[1])) for m in (barrel, hub, *spokes)], (*disc, [2] * len(disc[1])), (*drum, [2] * len(drum[1])))


def wheels():
    """All four, on the ground."""
    one, out = wheel(), []
    for y in AXLES:
        for s in (1, -1):
            m = shift(one, (0, 0, 0)) if s > 0 else _mirror(one)
            out.append(shift(m, (s * TRACK, y, WHEEL_R)))
    return merge(*out)


def frame():
    """What carries it: two rails under the floor, a cross member with the engine's two feet, an arm to every wheel."""
    out = [box((s * 0.53 - 0.03, -1.70, 0.150), (s * 0.53 + 0.03, 1.65, SILL - 0.0002)) for s in (1, -1)]
    ex, ey, ez = ENGINE_AT
    pan = ez - 0.168
    out += [box((-0.56, ey - 0.02, 0.150), (0.56, ey + 0.05, 0.185)), box((ex - 0.30, ey - 0.015, 0.180), (ex - 0.26, ey + 0.045, pan + 0.0008)), box((ex - 0.13, ey - 0.015, 0.180), (ex - 0.09, ey + 0.045, pan + 0.0008))]
    for y in AXLES:
        for s in (1, -1):
            out.append(sweep([(s * 0.50, y, 0.175), (s * 0.60, y, 0.200), (s * 0.652, y, 0.240)], 0.018, 10))
    return join(*out)


# ---------------------------------------------------------------- the house and its driveway

WALL_Y = 6.4


def ground():
    return box((-26.0, -16.0, -0.10), (26.0, WALL_Y, 0.0))


TURF, BLADES = (-4.3, -3.085, -6.0, -2.3), 26000  # the corner of the lawn that the opening's lens stands over (x, x, y, y in metres), and its blades of grass


def turf():
    """That corner blade by blade: bent, pointed strips rooted in the ground, longer and shorter in patches."""
    rng = np.random.default_rng(83)
    x0, x1, y0, y1 = TURF
    x, y = rng.uniform(x0, x1, BLADES), rng.uniform(y0, y1, BLADES)
    high = (0.046 + 0.010 * np.sin(7.1 * x + 3.0 * y) * np.sin(5.3 * y - 2.0 * x)) * rng.uniform(0.62, 1.25, BLADES)
    face, lean, half = rng.uniform(0, 2 * np.pi, BLADES), high * np.abs(rng.normal(0.35, 0.25, BLADES)), rng.uniform(0.0013, 0.0023, BLADES)
    side, over = np.column_stack([np.cos(face), np.sin(face), 0 * face]), np.column_stack([-np.sin(face), np.cos(face), 0 * face])
    foot = np.column_stack([x, y, np.full(BLADES, 0.073)])
    mid, tip = (foot + over * (lean * k)[:, None] + np.column_stack([0 * x, 0 * x, high * u]) for k, u in ((0.32, 0.58), (1.0, 1.0)))
    wide = side * half[:, None]
    V = np.stack([foot - wide, foot + wide, mid + 0.8 * wide, mid - 0.8 * wide, tip], axis=1).reshape(-1, 3)
    return V, [f for k in range(0, 5 * BLADES, 5) for f in ((k, k + 1, k + 2, k + 3), (k + 3, k + 2, k + 4))]


def lawn():
    """Grass to both sides of the drive, a little higher, with a kerb. Slot 0 grass, 1 kerb, 2 the near corner's blades."""
    out = [(*turf(), [2] * (2 * BLADES))]
    for s in (1, -1):
        a, b = sorted((s * 3.05, s * 24.0))
        out.append(plain(box((a, -14.0, 0.0), (b, WALL_Y - 0.4, 0.075))))
        a, b = sorted((s * 2.93, s * 3.05))
        for k in range(20):
            out.append((*box((a, -13.6 + k * 1.0 + 0.004, 0.0), (b, -13.6 + k * 1.0 + 0.992, 0.105), 0.0), None))
    return merge(*[(m[0], m[1], m[2] if m[2] is not None else [1] * len(m[1])) for m in out])


DOOR = (-2.35, 0.95, 2.45)  # the garage door: from, to, height


def house():
    """A plain two-storey house front: rendered wall, a sectional garage door, a window over it, a front door beside it, gutter, pipe and roof.
    Slot 0 render, 1 door paint, 2 frames, 3 glass, 4 roof, 5 dark."""
    y, t = WALL_Y, 0.25
    x0, x1, h = DOOR
    out = []
    add = lambda m, k: out.append((m[0], m[1], [k] * len(m[1])))  # noqa: E731
    top, left, right = 5.35, -7.2, 6.6
    win = [(-2.0, -0.2, 3.35, 4.65), (2.7, 4.3, 3.35, 4.65), (-5.9, -4.3, 0.95, 2.25), (-5.9, -4.3, 3.35, 4.65)]
    door2 = (2.35, 3.35, 2.2)
    holes = [(x0, x1, 0.0, h), (door2[0], door2[1], 0.0, door2[2]), *win]
    xs = sorted({left, right, *[v for a in holes for v in a[:2]]})
    zs = sorted({0.0, top, *[v for a in holes for v in a[2:]]})
    for a, b in zip(xs, xs[1:]):
        for c, d in zip(zs, zs[1:]):
            m = ((a + b) / 2, (c + d) / 2)
            if not any(p < m[0] < q and r < m[1] < s for p, q, r, s in holes):
                add(box((a, y, c), (b, y + t, d)), 0)
    # the garage door: five sections of raised panels, sunk in its frame
    n = 5
    for k in range(n):
        a, b = h * k / n, h * (k + 1) / n - 0.012
        add(box((x0, y + 0.12, a + 0.004), (x1, y + 0.16, b)), 1)
        for j in range(6):
            u0 = x0 + 0.08 + (x1 - x0 - 0.10) * j / 6
            add(box((u0, y + 0.105, a + 0.075), (u0 + (x1 - x0 - 0.10) / 6 - 0.07, y + 0.121, b - 0.065)), 1)
    for a, b, c, d in ((x0 - 0.10, x0, 0.0, h + 0.10), (x1, x1 + 0.10, 0.0, h + 0.10), (x0, x1, h, h + 0.10)):
        add(box((a, y - 0.03, c), (b, y + 0.12, d)), 2)
    add(box((door2[0], y + 0.10, 0.12), (door2[1], y + 0.15, door2[2])), 5)
    for k in range(4):
        add(box((door2[0] + 0.14, y + 0.085, 0.30 + 0.47 * k), (door2[1] - 0.14, y + 0.101, 0.66 + 0.47 * k)), 5)
    add(box((door2[0] - 0.25, y - 0.60, 0.0), (door2[1] + 0.25, y + 0.05, 0.12)), 0)
    for a, b, c, d in win:
        add(box((a, y + 0.12, c), (b, y + 0.13, d)), 3)
        for q in ((a, a + 0.07, c, d), (b - 0.07, b, c, d), (a, b, c, c + 0.07), (a, b, d - 0.07, d), ((a + b) / 2 - 0.035, (a + b) / 2 + 0.035, c, d)):
            add(box((q[0], y + 0.05, q[2]), (q[1], y + 0.12, q[3])), 2)
        add(box((a - 0.08, y - 0.09, c - 0.07), (b + 0.08, y + 0.05, c)), 2)
    # eaves, gutter, downpipe, the roof's slope with its courses
    add(box((left - 0.3, y - 0.45, top), (right + 0.3, y + t, top + 0.05)), 2)
    gutter = [(y - 0.45 - 0.06 + 0.06 * math.cos(a), top + 0.06 + 0.06 * math.sin(a)) for a in np.linspace(math.pi, 2 * math.pi, 9)]
    V, F = prism([*gutter, (y - 0.455, top + 0.06), (y - 0.505, top + 0.06)][:9], left - 0.3, right + 0.3)
    out.append((V[:, [2, 0, 1]], F, [2] * len(F)))
    add(sweep([(1.75, y - 0.50, top + 0.02), (1.75, y - 0.30, top - 0.22), (1.75, y - 0.06, top - 0.40), (1.75, y - 0.06, 2.0), (1.75, y - 0.06, 0.12)], 0.045, 12), 2)
    for k in range(14):
        a, b = y - 0.50 + 0.29 * k, y - 0.50 + 0.29 * (k + 1) + 0.05
        z0, z1 = top + 0.08 + 0.19 * k, top + 0.08 + 0.19 * (k + 1)
        V, F = prism([(a, z0), (a, z0 + 0.035), (b, z1 + 0.030), (b, z1)], left - 0.35, right + 0.35)
        out.append((V[:, [2, 0, 1]], F, [4] * len(F)))
    return merge(*out)


def hedge():
    """A clipped hedge along one side: boxes with a rough skin (a net pushed about by fixed waves)."""
    out = []
    for x, y0, y1, w, h in ((-5.1, -2.5, 5.6, 0.75, 1.15), (5.0, 1.2, 5.6, 0.8, 1.35)):
        n, m = 150, 60
        P = []
        for y in np.linspace(y0, y1, n):
            row = []
            for u in np.linspace(0, 1, m):
                s = u * (2 * h + w)
                p = (x - w / 2, s) if s < h else (x - w / 2 + (s - h), h) if s < h + w else (x + w / 2, 2 * h + w - s)
                b = 0.035 * (math.sin(37 * y + 23 * s) + math.sin(61 * y - 47 * s + 1.0) + math.sin(97 * y + 83 * s + 2.0)) + 0.03 * math.sin(5.1 * y + 3.3 * s)
                dx, dz = (-1, 0) if s < h else (0, 1) if s < h + w else (1, 0)
                row.append((p[0] + dx * b, y, max(0.0, p[1] + dz * b) + 0.07))
            P.append(row)
        V, F = grid(np.array(P))
        out.append((V, F))
    return join(*out)


# ---------------------------------------------------------------- every object


@functools.lru_cache(maxsize=None)
def parts() -> dict:
    """{object: ((V, F, slots), part, materials)}, in metres."""
    P = {
        "Car body": (skin(), "car_body", ("car paint", "car glass", "car black", "car black")), "Car trim": (_trim(), "car_body", ("car black", "car slat", "car panel", "car seam")),
        "Car lamps": (lamps(), "car_body", ("car lamp house", "car lens", "car strip", "car slat")), "Car mirrors": (merge(mirrors(), (*handles(), [0] * len(handles()[1]))), "car_body", ("car paint", "car black")),
        "Car arches": (arch_lips(), "car_body", ("car black", "car well")), "Car wheels": (wheels(), "car_wheels", ("tyre", "alloy", "car well")), "Car frame": (frame(), "car_frame", ("car well",)),
        "Drive": (ground(), "ground", ("asphalt",)), "Lawn": (lawn(), "scenery", ("grass", "kerb", "blades")), "House": (house(), "scenery", ("render", "door paint", "frame white", "window", "roof", "door dark")), "Hedge": (hedge(), "scenery", ("hedge",)),
    }
    out = {k: ((m if len(m) == 3 else plain(m)), part, mats) for k, (m, part, mats) in P.items()}
    for name, low in (("Car body", 0.10), ("Car wheels", 0.0002)):  # (nothing under the sills, and a tyre stands on the ground, not in it)
        (V, F, slots), part, mats = out[name]
        V = np.array(V, float)
        V[:, 2] = np.maximum(V[:, 2], low)
        out[name] = ((V, F, slots), part, mats)
    return out


def _trim():
    g, s, w = grilles(), seams(), wipers()
    return merge(g, (*s, [3] * len(s[1])), (*w, [0] * len(w[1])))


BODY = ("Car body", "Car trim", "Car lamps", "Car mirrors", "Car arches", "Car frame")
YARD = ("Drive", "Lawn", "House", "Hedge")


@functools.lru_cache(maxsize=None)
def verts(name) -> np.ndarray:
    return np.asarray(parts()[name][0][0], float)


def body_matrix(st) -> np.ndarray:
    """The sprung body: st["bob"] (metres up) and st["sway"] (degrees about its length) and st["nod"] (degrees about its width), round a point at axle height."""
    c = np.array([0.0, 0.0, 0.32])
    R = rot("y", math.radians(st["sway"])) @ rot("x", math.radians(st["nod"]))
    m = np.eye(4)
    m[:3, :3] = R
    m[:3, 3] = np.array(AT) + c - R @ c + (0, 0, st["bob"])
    return m


def pose(name, st) -> np.ndarray:
    if name in BODY:
        return body_matrix(st)
    m = np.eye(4)
    m[:3, 3] = AT
    return m


JOINTS = [dict(a="car_wheels", b="ground"), dict(a="car_frame", b="car_wheels", clearance=0.030, why="the suspension's travel: the body rocks on its springs"), dict(a="car_body", b="car_frame"), dict(a="engine", b="car_frame"), dict(a="gearbox", b="stand")]
SEATS = [("car_frame", "car_wheels"), ("car_body", "car_wheels"), ("car_body", "car_frame")]  # bolted, welded, inside the arch
