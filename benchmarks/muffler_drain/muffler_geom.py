"""EP.72. The exhaust, the sectioned can and the props as plain numpy meshes (no Blender), so the tests can measure every seat.

Metres. Car frame: nose +y, ground z = 0. The can's own frame: long axis x, centre at the origin, its lowest line at z = -B.
Sizes: a stock 5 x 8 in oval, 18 in long muffler body, 2 in pipe, and the 1/8 in (3.2 mm) hole of GM bulletin 19-NA-097."""

from __future__ import annotations

import math

import numpy as np

IN = 0.0254
A, B, HALF = 4.0 * IN, 2.5 * IN, 9.0 * IN  # half width (y), half height (z), half length (x)
WALL = 0.002  # double-wrapped shell
HOLE_R = IN / 16.0  # 1/8 in across
PIPE_R, PIPE_BORE = 1.0 * IN, 0.935 * IN  # 2 in pipe, 0.065 in wall
CAR_AT = (0.0, -1.76, 0.222)  # the can under the car
FLOOR_Z = 0.340  # the CC0 car's rear floor (measured)
BENCH_AT = (0.0, 0.0, 0.420)  # the sectioned can on its stands
TUBE_R, TUBE_Y = 0.0175, 0.052
TUBES_Z = (-0.012, 0.030)  # the two tubes run between the middle chamber's dividers
TUBE_END = 0.104
BAFFLES = (-0.088, 0.088)
X_IN = HALF - WALL - 0.001
POOL_MAX = 0.0135  # well under the lower tube
LIFT = 0.0002  # seated faces sit a fifth of a millimetre apart (touching, never crossing)
PAIL = dict(bottom=0.076, top=0.094, height=0.215)
GALLON_M3 = 3.785e-3
WATER_M3 = 4.040e-3  # DOE record 14007: 4,040 g of water from a gallon of gasoline


# ---------------------------------------------------------------- mesh tools


def grid(P, close_u=False, close_v=False):
    """Quads over an (nu, nv, 3) array."""
    P = np.asarray(P, float)
    nu, nv = P.shape[:2]
    F = []
    for i in range(nu if close_u else nu - 1):
        for j in range(nv if close_v else nv - 1):
            a, b = i * nv + j, ((i + 1) % nu) * nv + j
            c, d = ((i + 1) % nu) * nv + (j + 1) % nv, i * nv + (j + 1) % nv
            F.append((a, b, c, d))
    return P.reshape(-1, 3), F


def join(*meshes):
    V, F, n = [], [], 0
    for v, f in meshes:
        V.append(np.asarray(v, float))
        F += [tuple(i + n for i in q) for q in f]
        n += len(v)
    return np.concatenate(V), F


def moved(mesh, t=(0, 0, 0), R=None):
    V = np.asarray(mesh[0], float)
    if R is not None:
        V = V @ np.asarray(R).T
    return V + np.asarray(t, float), mesh[1]


def rot(axis, a):
    c, s = math.cos(a), math.sin(a)
    return np.array({"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]],
                     "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis], float)


def lathe(profile, n=48, axis="z"):
    """Closed solid of revolution: (radius, height) points, the ends capped by a centre point when their radius is zero."""
    P = np.array([[(r * math.cos(t), r * math.sin(t), h) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]
                  for r, h in profile])
    V, F = grid(P, close_v=True)
    m = len(profile)
    F.append(tuple(range(n))[::-1])
    F.append(tuple((m - 1) * n + i for i in range(n)))
    return moved((V, F), R=None if axis == "z" else rot("y", math.pi / 2) if axis == "x" else rot("x", -math.pi / 2))


def ring(profile, n=48, axis="z"):
    """Closed ring: a closed (radius, height) loop turned round the axis."""
    P = np.array([[(r * math.cos(t), r * math.sin(t), h) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]
                  for r, h in profile])
    mesh = grid(P, close_u=True, close_v=True)
    return moved(mesh, R=None if axis == "z" else rot("y", math.pi / 2) if axis == "x" else rot("x", -math.pi / 2))


def box(lo, hi, bevel=0.0):
    """A box with chamfered long edges (bevel > 0 rounds the outline seen along z)."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    b = min(bevel, 0.45 * float(min(hi[:2] - lo[:2])))
    if b <= 0:
        out = [(lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1])]
    else:
        out = []
        for (cx, cy), a0 in (((hi[0] - b, hi[1] - b), 0), ((lo[0] + b, hi[1] - b), 90), ((lo[0] + b, lo[1] + b), 180),
                             ((hi[0] - b, lo[1] + b), 270)):
            out += [(cx + b * math.cos(math.radians(a0 + k * 22.5)), cy + b * math.sin(math.radians(a0 + k * 22.5)))
                    for k in range(5)]
    return prism(out, lo[2], hi[2])


def prism(outline, z0, z1):
    n = len(outline)
    V = [(x, y, z) for z in (z0, z1) for x, y in outline]
    F = [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    return np.array(V, float), F + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]


def sweep(path, radius, n=20, bore=0.0):
    """A round bar (or a tube with a bore) along a polyline, its frames carried along without twist."""
    P = np.asarray(path, float)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    u = np.cross(T[0], [0.0, 0.0, 1.0] if abs(T[0][2]) < 0.9 else [1.0, 0.0, 0.0])
    u /= np.linalg.norm(u)
    rings = {radius: [], bore: []}
    for p, t in zip(P, T):
        u = u - t * (u @ t)
        u /= np.linalg.norm(u)
        w = np.cross(t, u)
        a = np.linspace(0, 2 * math.pi, n, endpoint=False)
        for r in rings:
            rings[r].append(p + r * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w))
    if bore <= 0:
        V, F = grid(rings[radius], close_v=True)
        F += [tuple(range(n))[::-1], tuple((len(P) - 1) * n + i for i in range(n))]
        return V, F
    loop = np.concatenate([np.array(rings[radius]), np.array(rings[bore])[::-1]])
    return grid(loop, close_u=True, close_v=True)


def arc_path(points, r=0.05, n=8):
    """A polyline with its corners rounded to radius r."""
    P = [np.asarray(p, float) for p in points]
    out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        d0, d1 = (a - b) / np.linalg.norm(a - b), (c - b) / np.linalg.norm(c - b)
        ang = math.acos(np.clip(d0 @ d1, -1, 1))
        cut = r / math.tan(ang / 2)
        p0, p1 = b + d0 * cut, b + d1 * cut
        mid = b + (d0 + d1) / np.linalg.norm(d0 + d1) * r / math.sin(ang / 2)
        v0, v1 = p0 - mid, p1 - mid
        th = math.acos(np.clip(v0 @ v1 / r / r, -1, 1))
        for k in range(n + 1):
            s = k / n
            out.append(mid + (math.sin((1 - s) * th) * v0 + math.sin(s * th) * v1) / math.sin(th))
    out.append(P[-1])
    fine = [out[0]]
    for a, b in zip(out, out[1:]):  # a point every 2 cm on the straights
        k = max(1, int(math.ceil(np.linalg.norm(np.subtract(b, a)) / 0.02)))
        fine += [np.asarray(a) + np.subtract(b, a) * i / k for i in range(1, k + 1)]
    return np.array(fine)


def ball(r, n=14, m=9, squash=1.0):
    P = [[(r * math.sin(p) * math.cos(t), r * math.sin(p) * math.sin(t), -r * squash * math.cos(p))
          for t in np.linspace(0, 2 * math.pi, n, endpoint=False)] for p in np.linspace(0.02, math.pi - 0.02, m)]
    V, F = grid(P, close_v=True)
    return V, F + [tuple(range(n))[::-1], tuple((m - 1) * n + i for i in range(n))]


# ---------------------------------------------------------------- the oval


def oval(phi, inset=0.0):
    """Point and outward normal (y, z) of the oval at phi (0 = the lowest line, +90 deg = +y), moved in by inset."""
    phi = np.asarray(phi, float)
    ny, nz = np.sin(phi) / A, -np.cos(phi) / B
    k = np.hypot(ny, nz)
    ny, nz = ny / k, nz / k
    return np.stack([A * np.sin(phi) - inset * ny, -B * np.cos(phi) - inset * nz], -1), np.stack([ny, nz], -1)


def on_wall(x, phi, inset=0.0):
    q, _ = oval(phi, inset)
    return np.stack(np.broadcast_arrays(x, q[..., 0], q[..., 1]), -1)


def rust_field(x, y):
    """0..1 over the can's bottom: where the rust comes first (the lowest line, the seams, in blotches). Deterministic."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    n = (np.sin(61 * x + 1.3) * np.cos(83 * y + 0.4) + 0.6 * np.sin(137 * x - 59 * y + 2.0) + 0.35 * np.sin(263 * x + 211 * y)
         + 0.25 * np.cos(401 * x - 173 * y + 0.9)) / 2.2
    low = np.exp(-((y / 0.036) ** 2))
    return np.clip(0.74 * low + 0.30 * n, 0.0, 1.0)


def flank_rust(x, phi):
    """The fallen can's worst spot: rot that climbed from the lowest line up its rear flank (the side the camera sees)."""
    q = np.where(phi > math.pi, phi - 2 * math.pi, phi)
    n = np.sin(95 * x + 7 * q) * np.cos(71 * x - 11 * q + 0.7) + 0.5 * np.sin(230 * x + 23 * q + 1.1) + 0.3 * np.sin(410 * x - 37 * q)
    return 1.05 * np.exp(-(((x + 0.03) / 0.072) ** 2) - ((q + 0.92) / 0.52) ** 2) + 0.16 * n


BREACH = (0.031, 0.020)


def breach_radius(scale, angle):
    """Torn lip in the bottom tangent plane. Large pits coalesce with small chips along the edge."""
    # Discrete pits coalesce at uneven intervals. The same radial field grows with the breach.
    rim = 1 + 0.089*np.sin(2*angle + 0.54) + 0.047*np.cos(3*angle - 0.4)
    for at, width, amount in ((-2.76, 0.24, -0.11), (-2.39, 0.11, 0.065), (-1.93, 0.07, -0.088),
                              (-1.19, 0.27, 0.104), (-0.85, 0.053, -0.063), (-0.31, 0.16, -0.085),
                              (0.32, 0.09, 0.072), (0.88, 0.19, -0.109), (1.08, 0.05, 0.037),
                              (1.46, 0.09, 0.073), (2.18, 0.32, -0.12), (2.58, 0.065, 0.072)):
        rim += amount * np.exp(-2 * (1 - np.cos(angle - at)) / width**2)
    return scale * (rim + 0.013*np.sin(35*angle + 3*np.sin(7*angle)))


def shell(half=False, hole=True, holes_at=None, nx=116, nphi=96, flank=False, breach=0):
    """The can's wall as a closed solid: outer and inner skins, every edge walled in. half: only y >= 0 (cut along the lowest line).
    hole: the round weep hole in a refined patch of the grid. holes_at: rust above this level has eaten the wall away."""
    K, w = 8, 0.011
    xs = np.unique(np.round(np.concatenate([np.linspace(-HALF, -w, nx // 2), np.linspace(-w, w, K + 1),
                                            np.linspace(w, HALF, nx // 2)]), 9))
    pw = w / A
    k0 = np.linspace(-pw, pw, K + 1)
    if holes_at is not None:  # a finer net where it is eaten (dense at the bottom), so the edges come out ragged, not in steps
        nx, nphi = 190, 150
        xs = np.unique(np.round(np.concatenate([np.linspace(-HALF, -w, nx // 2), np.linspace(-w, w, K + 1), np.linspace(w, HALF, nx // 2)]), 9))
    up = pw + (math.pi - pw) * np.linspace(0, 1, nphi // 2) ** (1.0 if holes_at is None else 1.5)
    ph = np.concatenate([k0[K // 2:], up[1:]]) if half else np.concatenate([k0, up[1:], (2 * math.pi - up)[::-1][1:-1]])
    if breach:
        # Replace a rectangular patch with rings fitted to the curved breach, not a staircase of omitted quads.
        sides = 40
        i, j = int((xs < 0.011).sum()), 1
        xs = np.r_[xs[:i], np.linspace(0.011, 0.051, sides + 1), xs[xs > 0.051]]
        arc = np.arcsin(np.linspace(0.002, 0.038, sides + 1) / A)
        ph = np.r_[0, arc, ph[ph > arc[-1]]]
    if flank:
        # Refine only the camera-facing rotted flank. Keep the bottom contact geometry unchanged.
        arc = (ph > 2*math.pi - 1.57) & (ph < 2*math.pi - 0.29)
        ph = np.r_[ph[:np.flatnonzero(arc)[0]], np.linspace(ph[arc][0], ph[arc][-1], 86), ph[np.flatnonzero(arc)[-1]+1:]]
        xs = np.r_[xs[xs < -0.12], np.linspace(-0.12, 0.06, 121), xs[xs > 0.06]]
    X, PH = np.meshgrid(xs, ph, indexing="ij")
    nu, nv = X.shape
    i0 = int(np.argmin(abs(xs + w)))
    j1 = K // 2 if half else K
    keep = np.ones((nu - 1, nv if not half else nv - 1), bool)
    cx = (xs[:-1] + xs[1:]) / 2
    nxt = np.append(ph[1:], ph[0] + 2 * math.pi)[: keep.shape[1]]
    cp = (ph[: keep.shape[1]] + nxt) / 2
    if hole:
        keep[i0:i0 + K, :j1] = False
    if breach:
        keep[i:i+sides, j:j+sides] = False
        border = ([(i+k, j) for k in range(sides)] + [(i+sides, j+k) for k in range(sides)]
                  + [(i+sides-k, j+sides) for k in range(sides)] + [(i, j+sides-k) for k in range(sides)])
    if holes_at is not None:
        CX, CP = np.meshgrid(cx, cp, indexing="ij")
        y = A * np.sin(CP)
        eaten = (rust_field(CX, y) > holes_at) & (np.cos(CP) > 0.75) & (abs(CX) < HALF - 0.012)
        if flank:
            eaten |= (flank_rust(CX, CP) > 0.50) & (abs(CX) < HALF - 0.012)
        keep &= ~eaten
    if holes_at is not None:
        rng = np.random.default_rng(7)
        dx, dp = np.gradient(xs)[:, None], np.gradient(ph)[None, :]
        free = np.ones(X.shape, bool)
        free[[0, -1]] = False
        if half:
            free[:, [0, -1]] = False
        X = X + rng.uniform(-0.36, 0.36, X.shape) * dx * free
        PH = PH + rng.uniform(-0.36, 0.36, X.shape) * np.minimum(dp, 0.06) * free
    uv = [np.stack([X.ravel(), PH.ravel()], 1)]
    F = [(i * nv + j, (i + 1) * nv + j, (i + 1) * nv + (j + 1) % nv, i * nv + (j + 1) % nv)
         for i, j in zip(*np.nonzero(keep))]
    if hole:
        # the patch: the block's edge, ring by ring, to the round hole
        if half:
            edge = [(i0, j) for j in range(j1)] + [(i0 + i, j1) for i in range(K)] + [(i0 + K, j1 - j) for j in range(j1 + 1)]
        else:
            edge = ([(i0, j) for j in range(K)] + [(i0 + i, K) for i in range(K)] + [(i0 + K, K - j) for j in range(K)]
                    + [(i0 + K - i, 0) for i in range(K)])
        ids = [i * nv + j for i, j in edge]
        E = np.array([(xs[i], ph[j]) for i, j in edge])
        a = np.arctan2(E[:, 1] * A, E[:, 0])
        C = np.stack([HOLE_R * np.cos(a), HOLE_R * np.sin(a) / A], 1)
        prev, n, base = ids, len(ids), nu * nv
        for k, s in enumerate((0.30, 0.55, 0.75, 0.90, 1.0)):
            uv.append(E * (1 - s) + C * s)
            cur = [base + k * n + q for q in range(n)]
            F += [(cur[q], cur[(q + 1) % n], prev[(q + 1) % n], prev[q]) for q in range(n - 1 if half else n)]
            prev = cur
    if breach:
        xy = np.array([(xs[u], A * math.sin(ph[v])) for u, v in border])
        angle = np.arctan2(xy[:, 1] - BREACH[1], xy[:, 0] - BREACH[0])
        lip = BREACH + breach_radius(breach, angle)[:, None] * np.stack([np.cos(angle), np.sin(angle)], 1)
        prev = [u * nv + v for u, v in border]
        n = len(prev)
        for k, f in enumerate((0.35, 0.72, 0.9, 0.97, 1)):
            ring_xy = xy + f * (lip - xy)
            uv.append(np.stack([ring_xy[:, 0], np.arcsin(ring_xy[:, 1] / A)], 1))
            cur = [nu*nv + k*n + q for q in range(n)]
            F.extend((prev[q], prev[(q+1) % n], cur[(q+1) % n], cur[q]) for q in range(n))
            prev = cur
    uv = np.concatenate(uv)
    outer = on_wall(uv[:, 0], uv[:, 1])
    inner = on_wall(uv[:, 0], uv[:, 1], WALL)
    if flank:
        # Thin and curl the exposed metal along the corroded edge. Do not move the bottom seam or the cut plane.
        adj = np.zeros_like(X, int)
        for i in (0, 1):
            for j in (0, 1):
                adj[i:i+nu-1, :keep.shape[1]] += np.roll(keep, j, axis=1)
        edge = ((adj > 0) & (adj < 4) & (abs(X) < HALF - 0.012)).ravel()
        edge &= outer[:, 1] < -0.035
    if breach:
        edge = np.arange(len(outer)) >= len(outer) - len(border)
    if flank or breach:
        thickness = inner[edge] - outer[edge]
        curl = np.sin(uv[edge, 0] * 415 + uv[edge, 1] * 47)[:, None]
        # Leave a thin exposed cross section on the new tear, distinct from the flakes on the fallen can.
        outer[edge] += ((0.17 if breach else 0.35) + 0.32 * curl) * thickness
        inner[edge] -= ((0.19 if breach else 0.37) - 0.32 * curl) * thickness
    if half:  # both skins end exactly on the cut plane
        inner[abs(uv[:, 1]) < 1e-9, 1] = 0.0
        inner[abs(uv[:, 1] - math.pi) < 1e-9, 1] = 0.0
    return solid(outer, inner, F)


def solid(outer, inner, F):
    """Closes two matching skins: the inner one turned round, a wall along every open edge. Unused points are dropped."""
    n = len(outer)
    count = {}
    for q in F:
        for a, b in zip(q, q[1:] + q[:1]):
            count[(a, b)] = count.get((a, b), 0) + 1
    out = [tuple(q) for q in F] + [tuple(i + n for i in q[::-1]) for q in F]
    out += [(b, a, a + n, b + n) for (a, b) in count if (b, a) not in count]
    used = np.unique(np.concatenate([np.asarray(q) for q in out]))
    back = np.full(2 * n, -1)
    back[used] = np.arange(len(used))
    return np.concatenate([outer, inner])[used], [tuple(int(back[i]) for i in q) for q in out]


def cap(side, half=False, n=72):
    """A pressed end cap: a shallow dome inside a rolled lock seam that stands 3 mm proud of the shell."""
    ph = np.linspace(0, math.pi, n // 2 + 1) if half else np.linspace(0, 2 * math.pi, n, endpoint=False)
    rows = []
    # (share of the oval's radius, seam height over the wall, x out from the cap's plane)
    for share, over, x in [(0.02, 0, 0.011), (0.45, 0, 0.010), (0.75, 0, 0.0065), (0.93, 0, 0.001), (1.0, 0.0003, 0.0005),
                           (1.0, 0.002, 0.002), (1.0, 0.003, -0.001), (1.0, 0.003, -0.008), (1.0, 0.002, -0.010), (1.0, 0.0001, -0.0105)]:
        q, nrm = oval(ph)
        p = q * share + nrm * over
        rows.append(np.stack([np.full(len(ph), side * (HALF + x)), p[:, 0], p[:, 1]], -1))
    outer = np.array(rows)
    back = outer.copy()
    back[:, :, 0] -= side * 0.0016
    back[5:, :, 0] = outer[5:, :, 0]
    back[5:, :, 1:] = outer[5:, :, 1:] * (1 - 0.0014 / B)
    V, F = grid(outer, close_v=not half)
    W, _ = grid(back, close_v=not half)
    if side < 0:
        F = [q[::-1] for q in F]
    if half:
        for P in (V, W):
            P[abs(P[:, 1]) < 1e-6, 1] = 0.0
    return solid(V, W, F)


def weld(radius, x, n=72, size=0.0035):
    """A rippled fillet bead round a pipe along x."""
    P = []
    for t in np.linspace(0, 2 * math.pi, n, endpoint=False):
        k = 1 + 0.16 * math.sin(26 * t) + 0.07 * math.sin(11 * t + 1)
        P.append([(x + size * k * math.cos(s), (radius + size * k * math.sin(s)) * math.cos(t),
                   (radius + size * k * math.sin(s)) * math.sin(t)) for s in np.linspace(0, 2 * math.pi, 9, endpoint=False)])
    return grid(P, close_u=True, close_v=True)


def seam(phi=math.pi * 0.80):
    """The shell's long lap weld, up on its front quarter."""
    xs = np.linspace(-HALF + 0.013, HALF - 0.013, 150)
    q, nrm = oval(phi)
    P = []
    for i, x in enumerate(xs):
        k = 0.0016 * (1 + 0.18 * math.sin(i * 1.9))
        P.append([(x, q[0] + 2.2 * k * math.cos(s) * -nrm[1] + k * math.sin(s) * nrm[0],
                   q[1] + 2.2 * k * math.cos(s) * nrm[0] + k * math.sin(s) * nrm[1]) for s in np.linspace(0, 2 * math.pi, 8, endpoint=False)])
    return grid(P, close_v=True)


def lip(half=False):
    """The bare deburred metal round the hole: a 9 mm ring, a third of a millimetre proud, following the oval."""
    turn = np.linspace(0, math.pi, 41) if half else np.linspace(0, 2 * math.pi, 64, endpoint=False)
    rows = []
    for r, over in ((HOLE_R, -0.0006), (HOLE_R + 0.0001, 0.0), (HOLE_R + 0.0006, 0.00035), (0.0040, 0.0003), (0.0045, -0.0002)):
        rows.append([on_wall(r * math.cos(t), math.asin(r * math.sin(t) / A), -over) for t in turn])
    return grid(rows, close_v=not half)


def stub(side, tube=0.040):
    x0 = HALF + 0.004
    return sweep([(side * x, 0, 0) for x in np.linspace(x0, x0 + tube, 4)], PIPE_R, 40, PIPE_BORE)


STUB_END = HALF + 0.004 + 0.040


# ---------------------------------------------------------------- under the car


def under(p):
    return tuple(np.add(p, CAR_AT))


def pipes():
    """(inlet, outlet): the 2 in pipes from the can's stubs, in the car's frame. The outlet ends in the tailpipe's open mouth."""
    x0, X = STUB_END + LIFT, 0.345
    z = CAR_AT[2]
    y = CAR_AT[1]
    inlet = arc_path([(-x0, y, z), (-X, y, z), (-X, -0.75, z)], 0.052)
    outlet = arc_path([(x0, y, z), (X, y, z), (X, -2.085, z)], 0.052)
    return sweep(inlet, PIPE_R, 40, PIPE_BORE), sweep(outlet, PIPE_R, 40, PIPE_BORE)


def clamp(side):
    """A band clamp over the joint with its bolt block on top of the band's back."""
    x = side * STUB_END
    band = ring([(PIPE_R + LIFT, x - 0.011), (PIPE_R + 0.0022, x - 0.011), (PIPE_R + 0.0022, x + 0.011), (PIPE_R + LIFT, x + 0.011)], 48, "x")
    ear = moved(box((-0.0085, -0.006, -0.008), (0.0085, 0.006, 0.008), 0.002), (x, 0.0325, 0.0))
    bolt = moved(lathe([(0.0032, -0.016), (0.0032, 0.013)], 12), (x, 0.0335, 0))
    nut = moved(lathe([(0.0062, 0.0082), (0.0062, 0.0135)], 6), (x, 0.0335, 0))
    return moved(join(band, ear, bolt, nut), CAR_AT)


ROD_Z = 0.046  # the can's hanger rod over the can's centre line
RUBBER_X, RUBBER_T = HALF + 0.034, 0.016


def can_rod(side):
    """The bent hanger rod welded to the end cap, its straight end through the rubber."""
    x1 = side * (RUBBER_X + RUBBER_T / 2 + 0.007)
    return join(sweep([(side * (HALF + 0.002), 0, ROD_Z), (side * (HALF + 0.015), 0, ROD_Z), (x1, 0, ROD_Z)], 0.005, 14),
                moved(ball(0.0068, 14, 8), (x1, 0, ROD_Z)), moved(ball(0.0078, 14, 8, 1.0), (side * (HALF + 0.006), 0, ROD_Z)))


def isolator(at, axis="x", drop=0.040, t=RUBBER_T):
    """The rubber hanger: a long rounded block; the two rods run through it."""
    out = []
    for c, a0 in ((drop / 2, 0.0), (-drop / 2, math.pi)):
        out += [(0.013 * math.cos(a0 + k * math.pi / 10), c + 0.013 * math.sin(a0 + k * math.pi / 10)) for k in range(11)]
    V, F = prism(out, -t / 2, t / 2)  # (outline u, v) extruded along w
    M = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]], float) if axis == "x" else np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0]], float)
    return moved((V, F), at, M)


def bracket(at, out, top=FLOOR_Z):
    """The body's hanger bracket: a plate bolted up to the floor, a rod down from it and sideways through the rubber's upper hole.
    at: the rubber's upper hole; out: unit (x, y) from the rubber to the rod's drop."""
    p = np.asarray(at, float)
    o = np.array([out[0], out[1], 0.0])
    a, b = p - o * 0.015, p + o * 0.030
    rod = sweep(arc_path([a, b, (b[0], b[1], top - 0.003)], 0.009, 6), 0.005, 14)
    plate = moved(box((-0.022, -0.022, -0.0035), (0.022, 0.022, -LIFT), 0.005), (b[0], b[1], top))
    heads = [moved(lathe([(0.0055, -0.0075), (0.0055, -0.0034)], 6), (b[0] + s * 0.0145, b[1] + s * 0.0145, top)) for s in (-1, 1)]
    return join(rod, moved(ball(0.0066, 14, 8), a), plate, *heads)


def hangers():
    """{part: mesh} of the rubbers and brackets that hold the can and the tailpipe, in the car's frame."""
    out = {}
    for side, name in ((-1, "left"), (1, "right")):
        low = np.add(CAR_AT, (side * RUBBER_X, 0, ROD_Z))
        out[f"{name} rubber"] = isolator(low + [0, 0, 0.020])
        out[f"{name} bracket"] = bracket(low + [0, 0, 0.040], (side, 0))
    tail = np.array([0.345, -1.93, CAR_AT[2] + PIPE_R + 0.020])
    out["tail rubber"] = isolator(tail + [0, 0, 0.020], "x")
    out["tail bracket"] = bracket(tail + [0, 0, 0.040], (1, 0))
    out["tail rod"] = join(sweep([tail - [0.015, 0, 0], tail + [0.016, 0, 0], tail + [0.024, 0, -0.006], tail + [0.019, 0, -0.026]], 0.005, 14),
                           moved(ball(0.0066, 14, 8), tail - [0.015, 0, 0]))
    out["pipe strap"] = join(ring([(PIPE_R + LIFT, -0.012), (PIPE_R + 0.0022, -0.012), (PIPE_R + 0.0022, 0.012), (PIPE_R + LIFT, 0.012)], 40, "y"))
    out["pipe strap"] = moved(out["pipe strap"], (-0.345, -1.30, CAR_AT[2]))
    out["pipe strap"] = join(out["pipe strap"], box((-0.365, -1.312, CAR_AT[2] + PIPE_R + 0.001), (-0.325, -1.288, 0.2506), 0.003))
    return out


def shield():
    """The heat shield: ribbed aluminised sheet on four turned feet under the floor."""
    xs, ys = np.linspace(-0.165, 0.165, 67), np.linspace(-1.895, -1.625, 19)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    Z = 0.3245 + 0.0035 * np.maximum(0, np.cos(X * 2 * math.pi / 0.055)) ** 2 * (abs(Y + 1.76) < 0.115)
    top = np.stack([X, Y, Z], -1)
    V, F = grid(top)
    sheet = solid(V + [0, 0, 0.0008], V, [q[::-1] for q in F])
    feet = [moved(lathe([(0.007, 0.3225), (0.007, FLOOR_Z - LIFT)], 16), (sx * 0.15, y, 0)) for sx in (-1, 1) for y in (-1.885, -1.635)]
    return join(sheet, *feet)


# ---------------------------------------------------------------- the bench (local frame of the can, lifted to BENCH_AT)


def plate(rows, x0, x1):
    """A flat plate in the y-z plane from its rows ((y, z) left, (y, z) right), x0..x1 thick: clean quads, whatever its outline."""
    V, F = grid([[(x0, *p), (x0, *q), (x1, *q), (x1, *p)] for p, q in rows], close_v=True)
    return V, F + [(3, 2, 1, 0), tuple(4 * (len(rows) - 1) + i for i in range(4))]


def baffle(x):
    """A pressed divider on the half can's inner wall, with a drain notch at the lowest line so the water runs between the chambers."""
    a, b = A - WALL - LIFT, B - WALL - LIFT
    rows = []
    for z in np.concatenate([np.linspace(-b + 0.0012, -b + 0.0145, 6), np.linspace(-b + 0.0150, -b + 0.0225, 5), np.linspace(-b + 0.028, b - 0.0004, 26)]):
        y0 = float(np.interp(z + b, [0.0145, 0.0200, 0.0225], [0.0165, 0.010, 0.0]))
        rows.append(((y0, z), (max(y0 + 0.0006, a * math.sqrt(1 - (z / b) ** 2)), z)))
    return plate(rows, x - 0.0008, x + 0.0008)


def tubes():
    """The two perforated tubes, and their holes as dark dimples."""
    T, D = [], []
    for z in TUBES_Z:
        T.append(sweep([(x, TUBE_Y, z) for x in np.linspace(-TUBE_END, TUBE_END, 12)], TUBE_R, 40, TUBE_R - 0.0014))
        for i, x in enumerate(np.arange(-0.0735, 0.0736, 0.0105)):
            if min(abs(x - b) for b in BAFFLES) < 0.008:
                continue
            for j in range(9):
                t = math.pi + (j - 4 + 0.5 * (i % 2)) * 0.36
                c = np.array([x, TUBE_Y + (TUBE_R + 0.00015) * math.cos(t), z + (TUBE_R + 0.00015) * math.sin(t)])
                u, w = np.array([1.0, 0, 0]), np.array([0, -math.sin(t), math.cos(t)])
                n = len(D)
                D.append((np.array([c + 0.0019 * (math.cos(s) * u + math.sin(s) * w) for s in np.linspace(0, 2 * math.pi, 10, endpoint=False)]),
                          [tuple(range(10))]))
    return join(*T), join(*D)


def stand(x):
    """A heavy steel saddle: foot plate on the road, a square post, and a cradle block cut to the oval's own curve."""
    z0 = -BENCH_AT[2]
    top, _ = oval(np.linspace(-0.62, 0.95, 40), -LIFT)
    low = np.interp(top[:, 0], [-0.060, -0.030, 0.058, 0.084], [-B - 0.012, -B - 0.046, -B - 0.046, -B - 0.004])
    cradle = plate([((float(y), float(min(w, z - 0.008))), (float(y), float(z))) for (y, z), w in zip(top, low)], x - 0.015, x + 0.015)
    post = box((x - 0.024, -0.012, z0 + 0.011), (x + 0.024, 0.040, -B - 0.045), 0.005)
    foot = box((x - 0.062, -0.085, z0 + LIFT), (x + 0.062, 0.115, z0 + 0.012), 0.010)
    bolts = [moved(lathe([(0.0085, 0.0118), (0.0085, 0.0185), (0.0065, 0.0195)], 6), (x + i * 0.046, 0.015 + j * 0.078, z0)) for i in (-1, 1) for j in (-1, 1)]
    ribs = [weld_line((x - 0.024, y, z0 + 0.0125), (x + 0.024, y, z0 + 0.0125)) for y in (-0.013, 0.041)]
    tops = [weld_line((x - 0.024, y, -B - 0.0465), (x + 0.024, y, -B - 0.0465)) for y in (-0.013, 0.041)]
    return join(cradle, post, foot, *bolts, *ribs, *tops)


def weld_line(a, b, size=0.003, n=40):
    a, b = np.asarray(a, float), np.asarray(b, float)
    P = []
    for i in range(n):
        k = size * (1 + 0.15 * math.sin(i * 1.7))
        c = a + (b - a) * i / (n - 1)
        P.append([c + [0, k * math.cos(s), k * math.sin(s)] for s in np.linspace(0, 2 * math.pi, 8, endpoint=False)])
    return grid(P, close_v=True)


POOL_NX, POOL_NY = 204, 30


def pool_points(depth):
    """The water's points for a depth over the can's inner bottom: its top, its flat front on the cut plane, its
    underside a fifth of a millimetre off the steel. The same points for every depth (the renderer only moves them)."""
    h = max(float(depth), 2e-4)
    zt = -B + WALL + h
    b = B - WALL - LIFT
    a = A - WALL - LIFT
    ymax = a * math.sqrt(max(0.0, 1 - (min(zt, 0.0) / b) ** 2)) if zt > -b else 1e-4
    xs = np.linspace(-X_IN + 0.0005, X_IN - 0.0005, POOL_NX)
    ys = np.linspace(0.0, 1.0, POOL_NY) ** 0.8 * ymax
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    low = -b * np.sqrt(np.clip(1 - (Y / a) ** 2, 0, 1))
    top = np.maximum(zt, low)
    return np.concatenate([np.stack([X, Y, top], -1).reshape(-1, 3), np.stack([X, Y, low], -1).reshape(-1, 3)])


def pool_mesh(depth):
    nu, nv = POOL_NX, POOL_NY
    _, F = grid(np.zeros((nu, nv, 3)))
    n = nu * nv
    V = pool_points(depth)
    out = [tuple(q) for q in F] + [tuple(i + n for i in q[::-1]) for q in F]
    rim = [i * nv for i in range(nu)] + [(nu - 1) * nv + j for j in range(1, nv)]
    rim += [i * nv + nv - 1 for i in range(nu - 2, -1, -1)] + [j for j in range(nv - 2, 0, -1)]
    m = len(rim)
    # The cut face looks toward -Y. Its top edge must run opposite to the top grid.
    out += [(rim[k] + n, rim[(k + 1) % m] + n, rim[(k + 1) % m], rim[k]) for k in range(m)]
    return V, out


def pool_litres(depth, whole=True):
    """Water held to that depth along the can (both halves), litres."""
    b, a = B - WALL, A - WALL
    z = np.linspace(-b, -b + depth, 400)
    y = a * np.sqrt(np.clip(1 - (z / b) ** 2, 0, 1))
    area = float(np.sum((y[1:] + y[:-1]) / 2 * np.diff(z)))
    return area * 2 * X_IN * (2 if whole else 1) * 1000


def strip():
    """A pH paper strip standing in the water: its foot on the can's bottom, its back leaning on the lower tube. (paper, pad)."""
    y0, gap = 0.004, TUBE_R + 0.0005
    foot = np.array([0.030, y0, -(B - WALL) * math.sqrt(1 - (y0 / (A - WALL)) ** 2) + 0.0005])
    d = np.array([TUBE_Y - y0, TUBES_Z[0] - foot[2]])
    dist = float(np.hypot(*d))
    a = math.atan2(d[1], d[0]) + math.asin(gap / dist)  # tangent to the tube's front
    u, t, w = np.array([0.0, math.cos(a), math.sin(a)]), np.array([0.0, -math.sin(a), math.cos(a)]), np.array([1.0, 0, 0])

    def slab(s0, s1, half, th, n=18):
        rows = [[foot + u * s + w * p + t * q for p, q in ((-half, -th), (half, -th), (half, th), (-half, th))] for s in np.linspace(s0, s1, n)]
        V, F = grid(rows, close_v=True)
        return V, F + [(3, 2, 1, 0), tuple(4 * (n - 1) + i for i in range(4))]
    # the colour climbs the paper above the water as it wicks up
    return slab(0.0004, 0.068, 0.0045, 0.00016), slab(0.0004, 0.037, 0.0046, 0.00028)


# ---------------------------------------------------------------- props on the road


def drill():
    """A 1/8 in twist drill in a keyless chuck on a feed quill (its tip at the origin, pointing up)."""
    n, turns, L = 90, 4.2, 0.048
    P = []
    for i in range(n):
        s = i / (n - 1)
        z = -0.0018 - s * L
        r = HOLE_R - 0.00006
        row = []
        for j in range(24):
            t = 2 * math.pi * j / 24
            flute = 1 - 0.46 * max(0.0, math.cos(t)) ** 3 - 0.46 * max(0.0, math.cos(t + math.pi)) ** 3
            row.append((r * flute * math.cos(t + turns * 2 * math.pi * s), r * flute * math.sin(t + turns * 2 * math.pi * s), z))
        P.append(row)
    V, F = grid(P, close_v=True)
    V = np.concatenate([V, [(0, 0, -0.0002)]])
    F = [q[::-1] for q in F] + [((j + 1) % 24, j, len(V) - 1) for j in range(24)]
    shank = lathe([(HOLE_R - 0.00006, -0.072), (HOLE_R - 0.00006, -0.0495)], 24)
    chuck = lathe([(0.0135, -0.118), (0.0165, -0.116), (0.0165, -0.104), (0.0155, -0.103), (0.0155, -0.101), (0.0165, -0.100), (0.0165, -0.086),
                   (0.0150, -0.083), (0.0065, -0.068), (0.0040, -0.067)], 60)
    knurl = [moved(box((-0.0009, -0.0006, -0.114), (0.0009, 0.0006, -0.104)), (0.0166 * math.cos(t), 0.0166 * math.sin(t), 0), None)
             for t in np.linspace(0, 2 * math.pi, 30, endpoint=False)]
    quill = lathe([(0.0090, -0.260), (0.0090, -0.117)], 40)
    return join((V, F), shank), join(chuck, *knurl), quill


DRILL_BASE_H = 0.150


def drill_base():
    """The feed press the quill slides in: a ground sleeve on a heavy foot (its own frame: road at z = 0)."""
    sleeve = ring([(0.0090 + LIFT, 0.012), (0.0165, 0.012), (0.0165, DRILL_BASE_H - 0.002), (0.0150, DRILL_BASE_H), (0.0090 + LIFT, DRILL_BASE_H)], 48)
    foot = lathe([(0.052, LIFT), (0.055, 0.003), (0.055, 0.010), (0.052, 0.0125), (0.020, 0.0125), (0.0170, 0.020)], 60)
    return join(sleeve, foot)


def pail():
    """A one-gallon galvanised pail: tapered wall, rolled rim, raised foot, its bail folded down on the rim."""
    p = PAIL
    H = p["height"]

    def r(z):
        return p["bottom"] + (p["top"] - p["bottom"]) * z / H
    prof = [(r(0) - 0.0015, LIFT), (r(0) + 0.0005, LIFT), (r(0.012) + 0.0016, 0.012), (r(0.016), 0.016), (r(0.070), 0.070), (r(0.073) + 0.002, 0.073),
            (r(0.077), 0.077), (r(0.154), 0.154), (r(0.157) + 0.002, 0.157), (r(0.161), 0.161), (r(H) - 0.0002, H - 0.006), (r(H) + 0.0035, H - 0.005), (r(H) + 0.0045, H - 0.002), (r(H) + 0.0025, H),
            (r(H) - 0.0010, H - 0.001),
            *((r(z) - 0.0012, z) for z in np.linspace(H - 0.004, 0.008, 12)), (0.001, 0.008), (0.001, 0.006), (r(0) - 0.0020, 0.006)]
    # Keep the long sides planar between the ribs and the inner wall straight down to the meniscus.
    body = ring(prof, 96)
    ears = [moved(lathe([(0.010, 0.0), (0.011, 0.001), (0.011, 0.003), (0.004, 0.006), (0.004, 0.009), (0.001, 0.0092)], 20, "x"),
                  (s * (r(H - 0.022) - 0.0005), 0, H - 0.022), None if s > 0 else rot("z", math.pi)) for s in (-1, 1)]
    return join(body, *ears)


def bail():
    """Bent 3.6 mm wire pivoting at the two ears, with a worn grip resting against the taper."""
    z = PAIL["height"] - 0.022
    arc = [(0.100 * math.cos(t), -0.09255 * math.sin(t), z - 0.081 * math.sin(t))
           for t in np.linspace(0, math.pi, 57)]
    wire = sweep(arc, 0.0018, 12)
    grip = sweep(arc[22:35], 0.007, 20, bore=0.0018)
    return wire, grip


def pail_volume(z):
    p = PAIL
    r0 = p["bottom"] + (p["top"] - p["bottom"]) * 0.008 / p["height"] - 0.0012
    r1 = p["bottom"] + (p["top"] - p["bottom"]) * z / p["height"] - 0.0012
    return math.pi * (z - 0.008) / 3 * (r0 * r0 + r0 * r1 + r1 * r1)


def pail_level(m3):
    lo, hi = 0.0082, PAIL["height"]
    for _ in range(60):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if pail_volume(m) < m3 else (lo, m)
    return lo


def liquid(n=72):
    """A liquid's surface for the pail: a subdivided disc of radius 1 with a raised meniscus edge (scaled and lifted by the pose)."""
    P = [[(q * math.cos(t), q * math.sin(t), h) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]
         for q, h in [*((a, 0.0) for a in np.linspace(0.001, 0.93, 36)), (0.975, 0.0004), (0.995, 0.0013)]]
    return grid(P, close_v=True)


def pail_radius(z):
    p = PAIL
    return p["bottom"] + (p["top"] - p["bottom"]) * z / p["height"] - 0.0012


def pencil():
    """A cedar pencil, 7 mm across its flats, 175 mm, sharpened: (body, wood, lead). Along +x from its tip at the origin, one flat down."""
    k = 0.0035 / math.cos(math.pi / 6)
    hexa = [(k * math.cos(a), k * math.sin(a)) for a in (i * math.pi / 3 for i in range(6))]
    lie = rot("x", 0.0)
    body = []
    for x in (0.024, 0.175):
        body.append([(x, y, z) for y, z in hexa])
    V, F = grid(body, close_v=True)
    body = (V, F + [tuple(range(6))[::-1], tuple(range(6, 12))])
    cone = []
    for x, r in ((0.0045, 0.00105), (0.017, 0.00265), (0.0242, 0.00342)):
        cone.append([(x, r * math.cos(t), r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 12, endpoint=False)])
    V, F = grid(cone, close_v=True)
    wood = (V, F + [tuple(range(12))[::-1], tuple(range(24, 36))])
    tip = lathe([(0.0002, 0.0), (0.0011, 0.0047)], 20, "x")
    return tuple(moved(m, (0, 0, 0.0035), lie) for m in (body, wood, tip))


GAUGE_AT = (0.3275, -2.085 - LIFT, CAR_AT[2])


def gauge():
    """A steel sample carrying the same 1/8 inch bore, its left side resting against the tailpipe lip."""
    a = np.linspace(0, 2 * math.pi, 96, endpoint=False)
    x, y = np.cos(a), np.sin(a)
    # Rounded corners, nicks and a chamfer on each face of the sheet.
    rim = (abs(x / 0.015)**10 + abs(y / 0.012)**10)**-0.1
    rim *= 1 - 0.009 * (1 + np.cos(17*a + 0.4)) * np.sin(3*a)**2
    profile = [(HOLE_R, 0), (rim - 0.00044, 0), (rim, 0.00018), (rim, 0.00089),
               (rim - 0.00044, 0.0012), (HOLE_R + 0.00011, 0.0012), (HOLE_R, 0.00109)]
    rows = [np.stack((r*x, r*y, np.full_like(a, z)), 1) for r, z in profile]
    return moved(grid(rows, close_u=True, close_v=True), R=rot("x", math.pi / 2))


def sample_grip():
    """Two spring jaws on the lower left corner of the coupon, bent into a long handle."""
    jaws = []
    for face, sign in ((-0.0012, -1), (0, 1)):
        y = face + sign * 0.001
        jaws.append(box((-0.0144, y - 0.001, -0.018), (-0.0105, y + 0.001, -0.0065), 0.00055))
        jaws.append(sweep([(-0.0124, y, -0.016), (-0.0125, y + sign * 0.002, -0.022),
                           (-0.013, y + sign * 0.002, -0.027), (-0.017, -0.0006, -0.037)], 0.00135))
    return join(*jaws, sweep([(-0.017, -0.0006, -0.036), (-0.023, -0.0006, -0.047),
                              (-0.047, -0.006, -0.15)], 0.0036))


def heat_scale():
    """Three printed temperature sectors below the needle, from cold to hot."""
    for start, end in ((225, 116), (116, 42), (42, -45)):
        arc = np.radians(np.linspace(start, end, 49))
        yield grid([[(r*math.cos(a), r*math.sin(a), 0.00918) for a in arc] for r in (0.0125, 0.0160)])


def dial():
    """A magnetic pipe thermometer, 2 in face: (case and magnet, face, ticks, needle). Face toward +z, the magnet's back at z = 0."""
    case = lathe([(0.0115, LIFT), (0.0120, 0.0012), (0.0120, 0.0050), (0.0235, 0.0052), (0.0250, 0.0065), (0.0250, 0.0105), (0.0238, 0.0115), (0.0228, 0.0112),
                  (0.0226, 0.0088)], 72)
    face = lathe([(0.0226, 0.0086), (0.0226, 0.0091)], 60)
    ticks = []
    for i in range(25):
        a = math.radians(225 - 270 * i / 24)
        L = 0.0046 if i % 4 == 0 else 0.0026
        ticks.append(moved(box((0.0212 - L, -0.0004 if i % 4 else -0.0007, 0.0091), (0.0212, 0.0004 if i % 4 else 0.0007, 0.00925)), (0, 0, 0), rot("z", a)))
    needle = join(prism([(-0.0045, -0.0008), (0.0178, -0.00025), (0.0178, 0.00025), (-0.0045, 0.0008)], 0.0096, 0.0100),
                  lathe([(0.0022, 0.0090), (0.0022, 0.0106), (0.0016, 0.0110)], 24))
    return case, face, join(*ticks), needle


def spatula():
    """A tapered, round-cornered stainless blade with a ferrule and an off-screen rubber grip."""
    blade = prism([(0, -0.005), (0.0007, -0.006), (0.014, -0.006), (0.025, -0.0035),
                   (0.025, 0.0035), (0.014, 0.006), (0.0007, 0.006), (0, 0.005)], -0.00085, 0)
    neck = lathe([(0.0037, 0.024), (0.004, 0.025), (0.004, 0.032), (0.0046, 0.033)], axis="x")
    grip = lathe([(0.0046, 0.033), (0.0058, 0.034), (0.006, 0.04), (0.008, 0.065), (0.007, 0.14)], axis="x")
    return blade, neck, grip


def putty(n=64, spread=1.0):
    """Epoxy drawn into thin, broken tails along the stroke, seated on the oval steel."""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    s = np.linspace(0.001, 1, 24)[:, None]
    # Irregular edge, with streaks of paste left behind on the right by the blade travelling left.
    scallop = 0.047*np.sin(7*a) + 0.034*np.sin(13*a + 1) + 0.022*np.sin(23*a)
    r = 0.0105 * s * (1 + scallop + 0.08*np.sin(3*a + 0.65))
    sx, sy = 0.64 + 0.48 * spread, 0.79 + 0.14 * spread
    x, y = sx * r * np.cos(a), sy * r * np.sin(a)
    tail = np.maximum(0, np.cos(a))**2 * (0.004 + 0.0028*np.sin(14*a) + 0.0013*np.cos(21*a))
    x += spread * s**2 * (tail + 0.0016*np.sin(2*a))
    y *= 1 - 0.17 * spread
    back = B * (1 - np.sqrt(1 - (y / A)**2)) - 0.000012
    thickness = 0.00076 * (1 - s**2)**1.35 / (sx * sy)
    # Blade pressure flattens two tracks. Fine scratches in the same direction are shaded separately.
    for cy, width in ((-0.0034, 0.00077), (0.0022, 0.00048), (0.0046, 0.00038)):
        track = y - cy + 8*x*x + 0.04*x
        thickness = thickness * (1 - 0.43 * spread * np.exp(-(track / width)**2))
    face, quads = grid(np.stack([x, y, back - thickness - 0.000008], 2), close_v=True)
    seat, _ = grid(np.stack([x, y, back], 2), close_v=True)
    # Close the central disk on both skins so the shadow cannot trace a pinhole.
    quads.append(tuple(range(n)))
    return solid(seat, face, quads)


WET_RADII = (0.004, 0.35, 0.68, 0.76, 0.84, 0.92, 1.0)


def puddle(seed=0, n=120, lobes=0.16):
    """A wet patch's outline of radius 1, flat."""
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0, 2 * math.pi, 6)
    P = []
    for s in WET_RADII:
        P.append([(s * k * math.cos(t), s * k * math.sin(t), 0.0) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)
                  for k in [1 + lobes * sum(math.sin((i + 2) * t + ph[i]) / (i + 1.5) for i in range(6)) * 0.8 + s * 0.03 * math.sin(35 * t + ph[3])]])
    return grid(P, close_v=True)


def flake(seed):
    """A curled chip of rusted sheet."""
    rng = np.random.default_rng(seed)
    n = 9
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    r = rng.uniform(0.55, 1.0, n)
    P = np.stack([r * np.cos(t), r * np.sin(t) * 0.7, 0.16 * np.cos(2 * t)], 1)
    V = np.concatenate([P, P - [0, 0, 0.09]])
    return V, [tuple(range(n)), tuple(range(n, 2 * n))[::-1]] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
