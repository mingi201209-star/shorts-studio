"""EP.81. Mesh tools: a mesh is (points (n, 3), faces as tuples of point numbers). Pure numpy, nothing of Blender's.

What benchmarks/detail/geom.py makes (bolts, springs, bearings, hoses) comes from there; here is what this film's own castings and sections
are cut from: turned bodies and half bodies, flat outlines given thickness with their edges broken, and the ports of a sawn casting."""

from __future__ import annotations

import math

import numpy as np

TAU = 2 * math.pi


def merge(*meshes):
    V, F, n = [], [], 0
    for v, f in meshes:
        v = np.asarray(v, float).reshape(-1, 3)
        V.append(v)
        F += [tuple(int(i) + n for i in q) for q in f]
        n += len(v)
    return (np.concatenate(V) if V else np.zeros((0, 3))), F


def moved(mesh, t=(0, 0, 0), R=None, s=1.0):
    V, F = mesh
    V = np.asarray(V, float) * s
    return (V if R is None else V @ np.asarray(R, float).T) + np.asarray(t, float), F


def facing(mesh, d):
    """A sheet whose faces all run the same way, turned over if it looks away from d."""
    V, F = mesh
    V = np.asarray(V, float)
    n = sum((np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]) + (np.cross(V[f[2]] - V[f[0]], V[f[3]] - V[f[0]]) if len(f) > 3 else 0) for f in F), np.zeros(3))
    return (V, F) if n @ np.asarray(d, float) >= 0 else (V, [tuple(f[::-1]) for f in F])


def rot(axis, a):
    c, s = math.cos(a), math.sin(a)
    return np.array({"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis])


def laid(V, axis):
    """Points built along z laid along another axis: a turned part's (r, z) becomes round that axis."""
    V = np.asarray(V, float)
    return V if axis == "z" else V[:, [0, 2, 1]] * (1, 1, -1) if axis == "y" else V[:, [2, 1, 0]] * (1, 1, -1)


def turned(outline, n=64, axis="z", loop=False, a0=0.0, a1=TAU, turn=0.0, caps=True):
    """A body turned from its (r, z) outline, from the bottom up its outside; a radius of 0 at an end closes it to a point. loop: the outline
    closes on itself (a ring). a0..a1: only that much of the way round, its two flat sides closed (caps)."""
    P = [(float(r), float(z)) for r, z in outline]
    whole = abs(a1 - a0 - TAU) < 1e-9
    m = n if whole else n + 1
    q = turn + a0 + (a1 - a0) * np.arange(m) / n
    V, rows = [], []
    for r, z in P:
        if r <= 1e-9 and whole:
            rows.append([len(V)] * m)
            V.append((0.0, 0.0, z))
        else:
            rows.append(list(range(len(V), len(V) + m)))
            V += [(r * math.cos(a), r * math.sin(a), z) for a in q]
    F = []
    pairs = list(zip(rows, rows[1:])) + ([(rows[-1], rows[0])] if loop else [])
    for lo, hi in pairs:
        for i in range(n):
            j = (i + 1) % m
            face = [lo[i], lo[j], hi[j], hi[i]]
            face = [k for x, k in enumerate(face) if k != face[x - 1]]
            if len(face) > 2:
                F.append(tuple(face))
    if not loop and whole:
        if len(set(rows[0])) > 1:
            F.append(tuple(rows[0][::-1]))
        if len(set(rows[-1])) > 1:
            F.append(tuple(rows[-1]))
    if not whole and caps:
        tri = fill(np.array(P)) if loop or (P[0][0] < 1e-9 and P[-1][0] < 1e-9) else []
        for end, way in ((0, 1), (m - 1, -1)):
            F += [tuple(rows[k][end] for k in t[::way]) for t in tri]
    return laid(np.array(V), axis), F


def box(lo, hi, c=0.0):
    """A box; c: its upright and level edges broken by c."""
    lo, hi = np.minimum(lo, hi).astype(float), np.maximum(lo, hi).astype(float)
    return prism([(lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1])], lo[2], hi[2], c=c, axis="z")


def area(P):
    P = np.asarray(P, float)
    Q = np.roll(P, -1, 0)
    return float((P[:, 0] * Q[:, 1] - Q[:, 0] * P[:, 1]).sum()) / 2


def ccw(P):
    P = np.asarray(P, float)
    return P if area(P) > 0 else P[::-1]


def inset(P, d):
    """An outline (counter-clockwise) drawn in by d (out when d < 0), corner by corner; a hole given clockwise grows."""
    P = np.asarray(P, float)
    a, b = P - np.roll(P, 1, 0), np.roll(P, -1, 0) - P
    a, b = (v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-12) for v in (a, b))
    na, nb = np.stack([-a[:, 1], a[:, 0]], 1), np.stack([-b[:, 1], b[:, 0]], 1)
    m = na + nb
    k = 1 + (na * nb).sum(1, keepdims=True)
    return P + d * m / np.maximum(k, 0.35)


def fill(outer, holes=()):
    """Triangles (point numbers into outer + holes, one after another) over a flat outline with holes: ears cut off one by one."""
    outer = np.asarray(outer, float)
    P, order = [outer], list(range(len(outer)))
    if area(outer) < 0:
        order = order[::-1]
    n = len(outer)
    rings = []
    for h in holes:
        h = np.asarray(h, float)
        ids = list(range(n, n + len(h)))
        rings.append(ids if area(h) < 0 else ids[::-1])
        P.append(h)
        n += len(h)
    P = np.concatenate(P)
    for ids in sorted(rings, key=lambda r: -P[r, 0].max()):  # a bridge from each hole to the nearest point of what is already one line
        A, B = P[order], P[ids]
        D = ((A[:, None] - B[None]) ** 2).sum(-1)
        i, j = np.unravel_index(int(D.argmin()), D.shape)
        order = order[:i + 1] + ids[j:] + ids[:j + 1] + order[i:]
    F, ring = [], list(order)
    guard = 0
    k = 0
    while len(ring) > 3 and guard < 20 * len(order) + 100:
        guard += 1
        m = len(ring)
        k %= m
        a, b, c = ring[k - 1], ring[k], ring[(k + 1) % m]
        A, B, C = P[a], P[b], P[c]
        cross = (B[0] - A[0]) * (C[1] - A[1]) - (B[1] - A[1]) * (C[0] - A[0])
        ok = cross > 1e-12
        if ok:
            Q = P[[r for r in ring if r not in (a, b, c)]]
            if len(Q):
                same = (np.abs(Q[:, None] - np.array([A, B, C])[None]).sum(-1) < 1e-9).any(1)
                d = [(q[0] - p[0]) * (Q[:, 1] - p[1]) - (q[1] - p[1]) * (Q[:, 0] - p[0]) for p, q in ((A, B), (B, C), (C, A))]
                ok = not bool(((d[0] > -1e-9) & (d[1] > -1e-9) & (d[2] > -1e-9) & ~same).any())
        if ok:
            F.append((a, b, c))
            ring.pop(k)
            k = max(k - 1, 0)
        elif abs(cross) <= 1e-12 and guard > 4 * len(order):
            ring.pop(k)
        else:
            k += 1
    if len(ring) == 3:
        F.append(tuple(ring))
    return F


def _plane(U, h, axis):
    """Flat points (u, v) at height h along an axis: y -> (u, h, v), z -> (u, v, h), x -> (h, u, v)."""
    u, v, h = U[:, 0], U[:, 1], np.full(len(U), float(h))
    return np.stack({"y": (u, h, v), "z": (u, v, h), "x": (h, u, v)}[axis], 1)


def prism(outline, a, b, holes=(), c=0.0, axis="y", ends=(True, True)):
    """A flat outline (with holes) made solid from a to b along an axis, its long corners broken by c. ends: which of its two faces are closed."""
    loops = [ccw(outline)] + [ccw(h)[::-1] for h in holes]
    a, b = min(a, b), max(a, b)
    levels = [(a, c), (a + c, 0.0), (b - c, 0.0), (b, c)] if c > 0 else [(a, 0.0), (b, 0.0)]
    V, F, n = [], [], 0
    starts = []
    for h, d in levels:
        row = []
        for L in loops:
            V.append(_plane(inset(L, d) if d else L, h, axis))
            row.append(n)
            n += len(L)
        starts.append(row)
    flip = axis == "y"  # (u, v) = (x, z): seen from +y the outline runs the other way round
    for lo, hi in zip(starts, starts[1:]):
        for s, t, L in zip(lo, hi, loops):
            m = len(L)
            for i in range(m):
                j = (i + 1) % m
                q = (s + i, s + j, t + j, t + i)
                F.append(q[::-1] if flip else q)
    first = inset(loops[0], c) if c else loops[0]
    tri = fill(first, [inset(L, c) if c else L for L in loops[1:]])
    for end, row, up in ((0, starts[0], False), (1, starts[-1], True)):
        if ends[end]:
            F += [tuple(row[0] + i for i in (t if up != flip else t[::-1])) for t in tri]
    return np.concatenate(V), F


def pocket(outline, a, depth, r=0.0, axis="y"):
    """A hollow let into a flat face at height a, `depth` deep along +axis: its walls and its floor, the corner between them rounded by r."""
    L = ccw(outline)
    levels = [(0.0, 0.0)] + ([(depth - r + r * math.sin(t), r * (1 - math.cos(t))) for t in np.linspace(0, math.pi / 2, 5)] if r else [(depth, 0.0)])
    V, F, m = [], [], len(L)
    for h, d in levels:
        V.append(_plane(inset(L, d) if d else L, a + h, axis))
    for k in range(len(levels) - 1):
        for i in range(m):
            j = (i + 1) % m
            F.append((k * m + i, k * m + j, (k + 1) * m + j, (k + 1) * m + i))
    base, floor = (len(levels) - 1) * m, V[-1]
    V.append(floor.mean(0, keepdims=True))  # (a fan from the middle: where r is the outline's own, its corners' points have met, and no ear can be cut there)
    F += [(base + m, base + i, base + (i + 1) % m) for i in range(m) if not np.allclose(floor[i], floor[(i + 1) % m], atol=1e-6)]
    return np.concatenate(V), F


def arc(c, r, a0, a1, n):
    q = np.radians(np.linspace(a0, a1, n))
    return np.stack([c[0] + r * np.cos(q), c[1] + r * np.sin(q)], 1)


def circle(c, r, n=48):
    q = TAU * np.arange(n) / n
    return np.stack([c[0] + r * np.cos(q), c[1] + r * np.sin(q)], 1)


def rounded(P, r, n=5):
    """An outline with its corners rounded by r (one radius, or one for each corner)."""
    P = np.asarray(P, float)
    r = np.broadcast_to(r, len(P))
    out = []
    for i, p in enumerate(P):
        a, b = P[i - 1] - p, P[(i + 1) % len(P)] - p
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        a, b = a / la, b / lb
        half = math.acos(float(np.clip(a @ b, -1, 1))) / 2
        if r[i] <= 0 or half > math.pi / 2 - 1e-3:
            out.append(p[None])
            continue
        t = min(r[i] / math.tan(half), 0.48 * la, 0.48 * lb)
        rr = t * math.tan(half)
        o = p + (a + b) / np.linalg.norm(a + b) * rr / math.sin(half)
        s, e = p + a * t - o, p + b * t - o
        w = math.atan2(s[0] * e[1] - s[1] * e[0], s @ e)
        q = np.linspace(0, w, n)
        out.append(o + np.stack([np.cos(q) * s[0] - np.sin(q) * s[1], np.sin(q) * s[0] + np.cos(q) * s[1]], 1))
    return np.concatenate(out)


# ---------------------------------------------------------------- outlines from a distance function


def bar(a, ra, b, rb):
    """Distance to two round ends with straight sides between them."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = float(np.hypot(*d))
    e = d / L
    s = (ra - rb) / L
    k = math.sqrt(max(1e-9, 1 - s * s))

    def f(x, z):
        px, pz = x - a[0], z - a[1]
        u, v = px * e[0] + pz * e[1], np.abs(-px * e[1] + pz * e[0])
        w = -s * v * 1.0 + k * u  # along the slanted side
        n = s * u + k * v
        return np.where(w < 0, np.hypot(u, v) - ra, np.where(w > k * L, np.hypot(u - L, v) - rb, n - ra))
    return f


def disc(c, r):
    return lambda x, z: np.hypot(x - c[0], z - c[1]) - r


def blend(k, *fs):
    """The union of shapes, their inner corners filled with a radius of about k."""
    def f(x, z):
        d = fs[0](x, z)
        for g in fs[1:]:
            e = g(x, z)
            h = np.clip(0.5 + 0.5 * (e - d) / k, 0, 1)
            d = e + (d - e) * h - k * h * (1 - h)
        return d
    return f


def less(f, *gs):
    return lambda x, z: np.maximum.reduce([f(x, z)] + [-g(x, z) for g in gs])


def contour(f, lo, hi, h=1.0, ds=2.0):
    """The closed lines f = 0 of a flat distance function: marching squares, then every point put on the line and spaced ds apart. The
    longest comes first (counter-clockwise), holes after it (clockwise)."""
    xs, zs = np.arange(lo[0], hi[0] + h, h), np.arange(lo[1], hi[1] + h, h)
    X, Z = np.meshgrid(xs, zs, indexing="ij")
    S = f(X, Z)
    S = np.where(np.abs(S) < 1e-9, 1e-9, S)
    nx, nz = S.shape
    link: dict = {}

    def cross(i, j, k, m):
        a, b = S[i, j], S[k, m]
        return (a < 0) != (b < 0)

    def point(e):
        (i, j), (k, m) = e
        t = S[i, j] / (S[i, j] - S[k, m])
        return np.array([xs[i] + t * (xs[k] - xs[i]), zs[j] + t * (zs[m] - zs[j])])

    neg = S < 0
    mixed = np.argwhere((neg[:-1, :-1].astype(int) + neg[1:, :-1] + neg[:-1, 1:] + neg[1:, 1:]) % 4 != 0)
    for i, j in mixed:
        es = [((i, j), (i + 1, j)), ((i + 1, j), (i + 1, j + 1)), ((i, j + 1), (i + 1, j + 1)), ((i, j), (i, j + 1))]
        on = [e for e in es if cross(*e[0], *e[1])]
        pairs = [on] if len(on) == 2 else [on[:2], on[2:]]
        for a, b in pairs:
            link.setdefault(a, []).append(b)
            link.setdefault(b, []).append(a)
    out, seen = [], set()
    for s in link:
        if s in seen:
            continue
        line, at, back = [s], s, None
        seen.add(s)
        while True:
            nxt = [e for e in link[at] if e != back and e not in seen]
            if not nxt:
                break
            back, at = at, nxt[0]
            seen.add(at)
            line.append(at)
        if len(line) < 6:
            continue
        P = np.array([point(e) for e in line])
        for turn in range(2):  # evenly spaced, then onto the line
            L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[P, P[:1]], axis=0), axis=1))]
            m = max(8, int(round(L[-1] / ds)))
            t = np.arange(m) * L[-1] / m
            Q = np.r_[P, P[:1]]
            P = np.stack([np.interp(t, L, Q[:, 0]), np.interp(t, L, Q[:, 1])], 1)
            for _ in range(3):
                e = 1e-3
                d = f(P[:, 0], P[:, 1])
                g = np.stack([(f(P[:, 0] + e, P[:, 1]) - f(P[:, 0] - e, P[:, 1])) / (2 * e), (f(P[:, 0], P[:, 1] + e) - f(P[:, 0], P[:, 1] - e)) / (2 * e)], 1)
                P = P - np.clip(d, -h, h)[:, None] * g / np.maximum((g * g).sum(1, keepdims=True), 1e-3)
        out.append(P)
    out.sort(key=lambda P: -abs(area(P)))
    return [ccw(P) if k == 0 else ccw(P)[::-1] for k, P in enumerate(out)]


# ---------------------------------------------------------------- a sawn casting's face and its ports


def smooth_line(points, m=48):
    """A smooth line (and what is carried on it) through a few points: Catmull-Rom, m pieces in all, evenly spaced."""
    P = np.asarray(points, float)
    P = np.r_[[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]
    out = []
    for i in range(1, len(P) - 2):
        t = np.linspace(0, 1, 24, endpoint=False)[:, None]
        a, b, c, d = P[i - 1:i + 3]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    out = np.concatenate(out + [P[-2][None]])
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(out[:, :2], axis=0), axis=1))]
    t = np.linspace(0, L[-1], m + 1)
    return np.stack([np.interp(t, L, out[:, k]) for k in range(out.shape[1])], 1)


def port(points, y, m=48, n=20, deep=1.0):
    """A round port sawn along its middle: (its half tube behind the plane y, its outline in the plane). points: (x, z, radius) along it."""
    P = smooth_line(points, m)
    T = np.gradient(P[:, :2], axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    T[[0, -1]] = np.round(T[[0, -1]])  # (its two rims are square to the axes: they stand on a seat and on a flange)
    N = np.stack([-T[:, 1], T[:, 0]], 1)
    q = np.linspace(0, math.pi, n + 1)
    V = np.concatenate([np.stack([P[:, 0] + P[:, 2] * math.cos(a) * N[:, 0], y + deep * P[:, 2] * math.sin(a), P[:, 1] + P[:, 2] * math.cos(a) * N[:, 1]], 1) for a in q])
    F = [(k * (m + 1) + i, k * (m + 1) + i + 1, (k + 1) * (m + 1) + i + 1, (k + 1) * (m + 1) + i) for k in range(n) for i in range(m)]
    edge = np.concatenate([P[:, :2] + P[:, 2:] * N, (P[:, :2] - P[:, 2:] * N)[::-1]])
    return (V, F), edge


def within(P):
    """The signed distance to an outline (negative inside), of two coordinates."""
    P = np.asarray(P, float)
    A, B = P, np.roll(P, -1, 0)

    def f(x, z):
        x, z = np.asarray(x, float), np.asarray(z, float)
        px, pz = x.ravel(), z.ravel()
        best, inside = np.full(px.shape, 1e9), np.zeros(px.shape, bool)
        for a, b in zip(A, B):
            e = b - a
            wx, wz = px - a[0], pz - a[1]
            t = np.clip((wx * e[0] + wz * e[1]) / max(e @ e, 1e-12), 0, 1)
            best = np.minimum(best, (wx - t * e[0]) ** 2 + (wz - t * e[1]) ** 2)
            up = (a[1] <= pz) != (b[1] <= pz)
            if abs(e[1]) > 1e-12:
                inside ^= up & (px < a[0] + (pz - a[1]) * e[0] / e[1])
        return (np.where(inside, -1, 1) * np.sqrt(best)).reshape(x.shape)
    return f


def cut(mesh, g):
    """Triangles parted along g(points) = 0: (mesh where g < 0, mesh where g > 0)."""
    from benchmarks.tanker_baffles.tanker_tank import cut as part

    V, F = mesh
    T = np.array([(f[0], f[i], f[i + 1]) for f in F for i in range(1, len(f) - 1)])
    return tuple((v, [tuple(t) for t in f]) for v, f in part(np.asarray(V, float), T, g))


def pieces(outline, holes=(), near=0.02):
    """An outline less its openings (outlines too, which may run over its edge and over each other), in upright strips from corner to corner:
    [(x0, x1, low at x0, low at x1, top at x0, top at x1)]. Its lines are the outlines' own; corners closer than `near` in x share one."""
    rings = [np.asarray(P, float) for P in (outline, *holes)]
    A = np.concatenate(rings)
    B = np.concatenate([np.roll(P, -1, 0) for P in rings])
    of = np.concatenate([np.full(len(P), k) for k, P in enumerate(rings)])
    d = B - A
    wx, wz = A[:, 0] - A[:, 0, None], A[:, 1] - A[:, 1, None]  # [i, j]: from the start of line i to the start of line j
    det = d[:, 0, None] * d[None, :, 1] - d[:, 1, None] * d[None, :, 0]
    with np.errstate(divide="ignore", invalid="ignore"):
        t, u = (wx * d[None, :, 1] - wz * d[None, :, 0]) / det, (wx * d[:, 1, None] - wz * d[:, 0, None]) / det
        met = (A[:, 0, None] + t * d[:, 0, None])[(np.abs(det) > 1e-9) & (t > 0) & (t < 1) & (u > 0) & (u < 1)]
    corners = np.unique(A[:, 0])
    line = [corners[0]]
    for x in np.unique(np.concatenate([corners, met])):
        if x - line[-1] > near:
            line.append(x)
    line = np.array(line)
    snap = lambda x: line[np.abs(x[:, None] - line).argmin(1)]  # noqa: E731
    ax, bx = snap(A[:, 0]), snap(B[:, 0])
    out = []
    for x0, x1 in zip(line, line[1:]):
        on = np.flatnonzero((np.minimum(ax, bx) <= x0) & (np.maximum(ax, bx) >= x1))
        z = [A[on, 1] + (x - ax[on]) / (bx[on] - ax[on]) * d[on, 1] for x in (x0, x1)]
        inside, low = np.zeros(len(rings), bool), None
        for k in np.argsort(z[0] + z[1], kind="stable"):
            was = inside[0] and not inside[1:].any()
            inside[of[on[k]]] ^= True
            now = inside[0] and not inside[1:].any()
            if now and not was:
                low = k
            elif was and not now and max(z[0][k] - z[0][low], z[1][k] - z[1][low]) > 1e-6:
                out.append((x0, x1, z[0][low], z[1][low], max(z[0][k], z[0][low]), max(z[1][k], z[1][low])))
    return out


def face(outline, holes=(), y=0.0, axis="y"):
    """The flat sawn face: an outline less its openings, every corner of both as sharp as it was drawn."""
    P = np.array(pieces(outline, holes))
    U = np.stack([P[:, [0, 2]], P[:, [1, 3]], P[:, [1, 5]], P[:, [0, 4]]], 1)
    F = []
    for i, q in enumerate(U):
        ring = [4 * i + k for k in range(4) if not np.allclose(q[k], q[k - 1], atol=1e-6)]  # (a strip that ends in a corner is a triangle)
        F.append(tuple(ring))
    return _plane(U.reshape(-1, 2), y, axis), F


def walls(line, a, b, axis="y", closed=False):
    """A strip standing on a flat line from height a to b along an axis."""
    P = np.asarray(line, float)
    m = len(P)
    V = np.concatenate([_plane(P, a, axis), _plane(P, b, axis)])
    return V, [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m if closed else m - 1)]


def triangles(mesh):
    V, F = mesh
    return np.asarray(V, float), np.array([(f[0], f[i], f[i + 1]) for f in F for i in range(1, len(f) - 1)], int).reshape(-1, 3)


def tube(path, r, n=16, caps=True):
    """A round bar along a line of points, its frame carried along without a twist; r one radius or one for each point."""
    P = np.asarray(path, float)
    r = np.broadcast_to(r, len(P))
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    u = np.cross(T[0], [0, 0, 1.0] if abs(T[0][2]) < 0.9 else [1.0, 0, 0])
    V = []
    for i, p in enumerate(P):
        u = u - (u @ T[i]) * T[i]
        u /= np.linalg.norm(u)
        w = np.cross(T[i], u)
        q = TAU * np.arange(n) / n
        V.append(p + r[i] * (np.cos(q)[:, None] * u + np.sin(q)[:, None] * w))
    F = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(P) - 1) for i in range(n)]
    if caps:
        F += [tuple(range(n))[::-1], tuple(range((len(P) - 1) * n, len(P) * n))]
    return np.concatenate(V), F


def arrow(length=1.0, r=0.32, stem=0.13, head=0.5, n=14):
    """A solid arrow along +z, its middle at the origin."""
    z0, z1 = -length / 2, length / 2
    neck = z1 - head * length
    return turned([(0, z0), (stem * length * 0.82, z0), (stem * length, z0 + 0.03 * length), (stem * length, neck), (r * length, neck), (r * length, neck + 0.05 * length), (0.02 * length, z1), (0, z1)], n)
