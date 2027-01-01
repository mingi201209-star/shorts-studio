"""EP.84 (EP.83's, unchanged). Openings and shut lines really taken out of a skin (plain numpy, no Blender).

A skin is a net of small faces with a smooth normal at every point. A cut is drawn in a picture of it (a door's edge from the side, a lamp's
outline from the front) and goes into the faces that look at that picture: a strip along a line, or everything inside a loop. The points a cut
makes lie on the net and carry its own normal, so a reflection runs on undisturbed up to the edge."""

from __future__ import annotations

import math
from collections import defaultdict
from itertools import chain

import numpy as np

EPS = 1e-9


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-15)


class View:
    """A line of sight (way) and the flat picture across it: a point's place in it is (p.u, p.v)."""

    def __init__(self, way, u, v):
        self.way, self.u, self.v = unit(way), unit(u), unit(v)

    def flat(self, P):
        P = np.asarray(P, float)
        return np.stack([P @ self.u, P @ self.v], -1)


SIDE, TOP, FRONT = View((-1, 0, 0), (0, 1, 0), (0, 0, 1)), View((0, 0, -1), (1, 0, 0), (0, 1, 0)), View((0, 1, 0), (1, 0, 0), (0, 0, 1))


def newell(V, F):
    """Every face's normal, as long as its area."""
    V, out = np.asarray(V, float), np.zeros((len(F), 3))
    by = defaultdict(list)
    for i, f in enumerate(F):
        by[len(f)].append(i)
    for n, ids in by.items():
        P = V[np.array([F[i] for i in ids])]
        out[ids] = np.cross(P, np.roll(P, -1, axis=1)).sum(1) / 2
    return out


def smooth_normals(V, F):
    """The normal at every point: its faces' own, weighed by their areas."""
    n, out = newell(V, F), np.zeros((len(V), 3))
    size = [len(f) for f in F]
    np.add.at(out, np.concatenate([np.asarray(f, int) for f in F]), np.repeat(n, size, axis=0))
    return unit(out)


# ---------------------------------------------------------------- lines in a picture


def along(path, step, closed=False):
    """The line through these points, again at about even steps (its corners stay)."""
    P = np.asarray(path, float)
    if closed:
        P = np.vstack([P, P[:1]])
    out = []
    for a, b in zip(P, P[1:]):
        n = max(1, int(round(np.linalg.norm(b - a) / step)))
        out += [a + (b - a) * k / n for k in range(n)]
    return np.array(out if closed else [*out, P[-1]])


def even(path, step, closed=False):
    """The same line at even steps of its length (a smooth line's own points are given up)."""
    P = np.asarray(path, float)
    if closed:
        P = np.vstack([P, P[:1]])
    at = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    n = max(3, int(round(at[-1] / step)))
    s = np.linspace(0, at[-1], n + 1)
    s = s[:-1] if closed else s
    return np.column_stack([np.interp(s, at, P[:, k]) for k in range(P.shape[1])])


def curve(knots, n=12, closed=False):
    """A soft curve through every knot (Catmull-Rom)."""
    P = np.asarray(knots, float)
    Q = np.vstack([P[-1:], P, P[:2]]) if closed else np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for a, b, c, d in zip(Q, Q[1:], Q[2:], Q[3:]):
        for u in np.arange(n) / n:
            out.append(0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    return np.array(out if closed else [*out, P[-1]])


def rounded(points, r, closed=True, n=7):
    """A line with its corners rounded; r one radius or one to a corner."""
    P = [np.asarray(p, float) for p in points]
    m, out = len(P), []
    rs = list(r) if isinstance(r, (list, tuple)) else [r] * m
    for i, p in enumerate(P):
        if not closed and i in (0, m - 1):
            out.append(p)
            continue
        a, b = P[i - 1] - p, P[(i + 1) % m] - p
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        a, b = a / la, b / lb
        half = math.acos(max(-1.0, min(1.0, float(a @ b)))) / 2
        if rs[i] <= 0 or half > math.pi / 2 - 0.02:
            out.append(p)
            continue
        cut = min(rs[i] / math.tan(half), 0.46 * la, 0.46 * lb)
        q = cut * math.tan(half)
        c = p + unit(a + b) * q / math.sin(half)
        s, e = p + a * cut - c, p + b * cut - c
        turn = math.atan2(s[0] * e[1] - s[1] * e[0], s @ e)
        for t in np.linspace(0, turn, n):
            out.append(c + np.array([s[0] * math.cos(t) - s[1] * math.sin(t), s[0] * math.sin(t) + s[1] * math.cos(t)]))
    return np.array(out)


def area(loop):
    x, y = np.asarray(loop, float).T
    return float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y) / 2)


def aside(path, closed):
    """At every point of a line the direction across it: of a loop, into it."""
    P = np.asarray(path, float)
    if closed:
        t = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    else:
        t = np.gradient(P, axis=0)
    t = unit(t)
    n = np.column_stack([-t[:, 1], t[:, 0]])
    return n if not closed or area(P) > 0 else -n


def shifted(loop, d):
    """A loop drawn in by d (out where d is negative)."""
    P = np.asarray(loop, float)
    e = unit(np.roll(P, -1, 0) - P)
    n = np.column_stack([-e[:, 1], e[:, 0]]) * (1 if area(P) > 0 else -1)
    a, b = np.roll(n, 1, 0), n
    k = np.maximum(1 + (a * b).sum(1), 0.35)[:, None]
    return P + d * (a + b) / k


def inside(Q, loop):
    """Which points of the picture lie in a loop."""
    Q, a = np.asarray(Q, float), np.asarray(loop, float)
    b = np.roll(a, -1, 0)
    out = np.zeros(len(Q), bool)
    near = np.where(((Q >= a.min(0)) & (Q <= a.max(0))).all(1))[0]
    for k in range(0, len(near), 4096):
        x, y = Q[near[k:k + 4096], 0][:, None], Q[near[k:k + 4096], 1][:, None]
        cross = (a[:, 1] > y) != (b[:, 1] > y)
        with np.errstate(divide="ignore", invalid="ignore"):
            at = a[:, 0] + (y - a[:, 1]) * (b[:, 0] - a[:, 0]) / (b[:, 1] - a[:, 1])
        out[near[k:k + 4096]] = (cross & (x < at)).sum(1) % 2 == 1
    return out


# ---------------------------------------------------------------- where a line of sight meets the skin


class Caster:
    """Points of a skin as they are seen along a view, the first ones met, with the skin's smooth normals there."""

    CELL = 0.03

    def __init__(self, V, F, N, view):
        V, N = np.asarray(V, float), np.asarray(N, float)
        T = np.array([(f[0], f[i], f[i + 1]) for f in F for i in range(1, len(f) - 1)])
        n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        T = T[n @ view.way < -1e-12]
        self.view, self.V, self.N, self.T = view, V, N, T
        self.A = view.flat(V)[T]
        self.cells = defaultdict(list)
        lo, hi = np.floor(self.A.min(1) / self.CELL).astype(int), np.floor(self.A.max(1) / self.CELL).astype(int)
        for k, (a, b) in enumerate(zip(lo.tolist(), hi.tolist())):
            for i in range(a[0], b[0] + 1):
                for j in range(a[1], b[1] + 1):
                    self.cells[(i, j)].append(k)

    def at(self, Q, strict=True):
        """(points, normals) for places in the picture; strict: every one has to meet the skin (else its row is nan)."""
        Q = np.atleast_2d(np.asarray(Q, float))
        out, nor = np.full((len(Q), 3), np.nan), np.full((len(Q), 3), np.nan)
        for i, q in enumerate(Q):
            ks = self.cells.get((int(math.floor(q[0] / self.CELL)), int(math.floor(q[1] / self.CELL))))
            if not ks:
                continue
            ks = np.array(ks)
            a, b, c = self.A[ks, 0], self.A[ks, 1], self.A[ks, 2]
            det = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
            det = np.where(np.abs(det) < 1e-16, 1e-16, det)
            s = ((q[0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (q[1] - a[:, 1]) * (c[:, 0] - a[:, 0])) / det
            t = ((b[:, 0] - a[:, 0]) * (q[1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (q[0] - a[:, 0])) / det
            ok = np.where((s >= -1e-6) & (t >= -1e-6) & (s + t <= 1 + 1e-6))[0]
            if not len(ok):
                continue
            w = np.stack([1 - s[ok] - t[ok], s[ok], t[ok]], 1)
            P = np.einsum("ij,ijk->ik", w, self.V[self.T[ks[ok]]])
            k = int(np.argmin(P @ self.view.way))
            out[i], nor[i] = P[k], unit(w[k] @ self.N[self.T[ks[ok[k]]]])
        if strict and np.isnan(out).any():
            bad = Q[np.isnan(out[:, 0])]
            raise ValueError(f"{len(bad)} places of the picture miss the skin, the first at {bad[0].round(4).tolist()}")
        return out, nor


# ---------------------------------------------------------------- the skin itself


def simple(face):
    """A face whose outline comes back to a point it has been at, as faces that do not: a spike out and back goes, a pinched one becomes two."""
    f = list(face)
    for i, a in enumerate(f):
        for j in range(i + 1, len(f)):
            if f[j] == a:
                return simple(f[i:j]) + simple(f[:i] + f[j:])
    return [f] if len(f) >= 3 else []


class Skin:
    """A net that can be cut. V, F, slots, N: its points, faces (outward), their slots, its points' normals."""

    CELL = 0.03

    def __init__(self, V, F, slots, N):
        self.P, self.N = [tuple(p) for p in np.asarray(V, float).tolist()], [tuple(p) for p in np.asarray(N, float).tolist()]
        self.F = {i: (tuple(int(v) for v in f), s) for i, (f, s) in enumerate(zip(F, slots))}
        self.next, self.mid, self._at = len(self.F), {}, np.empty((0, 3))

    def copy(self):
        """The same net again, to be cut some other way."""
        out = object.__new__(Skin)
        out.P, out.N, out.F, out.next, out.mid, out._at = list(self.P), list(self.N), dict(self.F), self.next, dict(self.mid), self._at
        return out

    def points(self):
        """The points as an array (only new ones are turned into numbers)."""
        if len(self._at) < len(self.P):
            self._at = np.concatenate([self._at, np.array(self.P[len(self._at):])])
        return self._at

    def _between(self, a, b, t):
        if a > b:
            a, b, t = b, a, 1.0 - t
        key = (a, b, round(t * 1e8))
        if key not in self.mid:
            p, q, m, n = self.P[a], self.P[b], self.N[a], self.N[b]
            self.P.append(tuple(p[k] + (q[k] - p[k]) * t for k in range(3)))
            w = [m[k] + (n[k] - m[k]) * t for k in range(3)]
            s = math.sqrt(sum(v * v for v in w)) or 1.0
            self.N.append(tuple(v / s for v in w))
            self.mid[key] = len(self.P) - 1
        return self.mid[key]

    def _split(self, face, d):
        """A flat piece on both sides of a line: (where d >= 0, where d <= 0)."""
        A, B = [], []
        for i, a in enumerate(face):
            b = face[(i + 1) % len(face)]
            da, db = d[a], d[b]
            if da >= -EPS:
                A.append(a)
            if da <= EPS:
                B.append(a)
            if (da > EPS and db < -EPS) or (da < -EPS and db > EPS):
                m = self._between(a, b, da / (da - db))
                A.append(m)
                B.append(m)
        good = lambda f: tuple(f) if len(set(f)) >= 3 and max(abs(d[v]) if v in d else 0.0 for v in f) > EPS else ()  # noqa: E731
        return good(A), good(B)

    def _table(self):
        """The faces as arrays: (their numbers, all their corners one after another, where each begins, how many it has)."""
        ids = list(self.F)
        faces = [self.F[k][0] for k in ids]
        size = np.fromiter(map(len, faces), int, len(faces))
        at = np.fromiter(chain.from_iterable(faces), int, int(size.sum()))
        return ids, at, np.concatenate([[0], np.cumsum(size)[:-1]]), size

    def take(self, view, strips):
        """Takes convex outlines of the picture out of the faces that look at it."""
        u, v, c = view.u.tolist(), view.v.tolist(), self.CELL
        S_ = [np.asarray(q, float) for q in strips]
        ids, at, first, size = self._table()
        q_ = view.flat(self.points())[at]
        lo, hi = np.minimum.reduceat(q_, first), np.maximum.reduceat(q_, first)
        # (only faces near a strip are looked at: the cells the strips touch, summed up so that a face's own box is asked at once)
        a = np.floor(np.array([q.min(0) for q in S_]) / c).astype(int)
        b = np.floor(np.array([q.max(0) for q in S_]) / c).astype(int)
        low, top = a.min(0), b.max(0)
        mark = np.zeros(top - low + 2, int)
        for i, j in zip(a - low, b - low):
            mark[i[0] + 1:j[0] + 2, i[1] + 1:j[1] + 2] = 1
        total = mark.cumsum(0).cumsum(1)
        i, j = np.clip(np.floor(lo / c).astype(int) - low, 0, top - low + 1), np.clip(np.floor(hi / c).astype(int) - low + 1, 0, top - low + 1)
        near_ = (total[j[:, 0], j[:, 1]] - total[i[:, 0], j[:, 1]] - total[j[:, 0], i[:, 1]] + total[i[:, 0], i[:, 1]]) > 0
        facing = self._normals(at, first, size) @ view.way < -0.03
        Q, cells, box = {}, defaultdict(set), {}

        def flat(i):
            if i not in Q:
                p = self.P[i]
                Q[i] = (p[0] * u[0] + p[1] * u[1] + p[2] * u[2], p[0] * v[0] + p[1] * v[1] + p[2] * v[2])
            return Q[i]

        def put(k, f):
            q = [flat(i) for i in f]
            b = box[k] = (min(a for a, _ in q), max(a for a, _ in q), min(b for _, b in q), max(b for _, b in q))
            for i in range(math.floor(b[0] / c), math.floor(b[1] / c) + 1):
                for j in range(math.floor(b[2] / c), math.floor(b[3] / c) + 1):
                    cells[(i, j)].add(k)

        for n in np.where(near_ & facing)[0].tolist():
            put(ids[n], self.F[ids[n]][0])
        for strip in S_:
            S = [tuple(p) for p in strip.tolist()]
            if area(S) < 0:
                S = S[::-1]
            lo, hi = [min(p[k] for p in S) for k in (0, 1)], [max(p[k] for p in S) for k in (0, 1)]
            near = set()
            for i in range(math.floor(lo[0] / c), math.floor(hi[0] / c) + 1):
                for j in range(math.floor(lo[1] / c), math.floor(hi[1] / c) + 1):
                    near |= cells.get((i, j), set())
            for k in sorted(near):
                if k not in self.F:
                    continue
                b = box[k]
                if b[0] > hi[0] or b[1] < lo[0] or b[2] > hi[1] or b[3] < lo[1]:
                    continue
                f, slot = self.F[k]
                left, hit = [], False
                for piece in ([f] if len(f) == 3 or k >= self.whole else [(f[0], f[i], f[i + 1]) for i in range(1, len(f) - 1)]):
                    out, rest = [], piece
                    for (ax, ay), (bx, by) in zip(S, S[1:] + S[:1]):
                        ex, ey = bx - ax, by - ay
                        s = math.hypot(ex, ey)
                        if s < 1e-12:
                            continue
                        d = {i: (ex * (flat(i)[1] - ay) - ey * (flat(i)[0] - ax)) / s for i in rest}
                        rest, gone = self._split(rest, d)
                        if gone:
                            out.append(gone)
                        if not rest:
                            break
                    if rest:
                        hit = True
                        left += out
                    else:
                        left.append(piece)
                if hit:
                    del self.F[k]
                    for f2 in left:
                        self.F[self.next] = (f2, slot)
                        put(self.next, f2)
                        self.next += 1

    @property
    def whole(self):
        """Faces from this number on are flat pieces of a cut (never a bent face of the net)."""
        if not hasattr(self, "_whole"):
            self._whole = self.next
        return self._whole

    def _normals(self, at, first, size):
        P = self.points()
        nxt = np.arange(1, len(at) + 1)
        nxt[first + size - 1] = first
        return unit(np.add.reduceat(np.cross(P[at], P[at[nxt]]), first))

    def drop(self, gone):
        """Drops the faces for whose middles gone(points, their outward normals) says so."""
        ids, at, first, size = self._table()
        C = np.add.reduceat(self.points()[at], first) / size[:, None]
        for i in np.where(gone(C, self._normals(at, first, size)))[0].tolist():
            del self.F[ids[i]]

    def edge(self, view, loop, width=0.0012, keep="outside"):
        """Cuts along a closed loop and drops what is in it (keep="outside") or round it (keep="inside")."""
        loop = np.asarray(loop, float)
        other = shifted(loop, width if keep == "outside" else -width)
        self.take(view, [[a, b, d, c] for a, b, c, d in zip(loop, np.roll(loop, -1, 0), other, np.roll(other, -1, 0))])
        if keep == "outside":
            self.drop(lambda C, n: inside(view.flat(C), loop) & (n @ view.way < -0.03))
        else:
            self.drop(lambda C, n: ~(inside(view.flat(C), loop) & (n @ view.way < -0.03)))

    def mesh(self):
        """(V, F, slots, N): points in one place made one, and a point that lies on a neighbour's edge put into that edge."""
        faces = list(self.F.values())
        P = self.points()
        _, at, _, _ = self._table()
        used = np.unique(at)
        _, one, same = np.unique(np.round(P[used] / 2e-6).astype(np.int64), axis=0, return_index=True, return_inverse=True)
        key = np.arange(len(P))
        key[used] = used[one][np.ravel(same)]
        key = key.tolist()
        F = []
        for f, s in faces:
            g = [key[i] for i in f]
            g = [v for i, v in enumerate(g) if v != g[i - 1]]
            if len(set(g)) >= 3:
                F.append((g, s))
        # open edges, and the points that lie on them
        count = defaultdict(int)
        for g, _ in F:
            for a, b in zip(g, g[1:] + g[:1]):
                count[(min(a, b), max(a, b))] += 1
        lone = {e for e, n in count.items() if n == 1}
        X = self.P
        cells = defaultdict(list)
        for i in sorted({i for e in lone for i in e}):
            x, y, z = X[i]
            cells[(math.floor(x / 0.01), math.floor(y / 0.01), math.floor(z / 0.01))].append(i)
        on, near = {}, 1e-6
        for a, b in lone:
            p, q = X[a], X[b]
            d = (q[0] - p[0], q[1] - p[1], q[2] - p[2])
            L = math.sqrt(d[0] * d[0] + d[1] * d[1] + d[2] * d[2])
            if L < 4e-6:
                continue
            span = [range(math.floor((min(u, v) - near) / 0.01), math.floor((max(u, v) + near) / 0.01) + 1) for u, v in zip(p, q)]
            row = []
            for i in span[0]:
                for j in span[1]:
                    for k in span[2]:
                        for m in cells.get((i, j, k), ()):
                            if m == a or m == b:
                                continue
                            e = (X[m][0] - p[0], X[m][1] - p[1], X[m][2] - p[2])
                            t = (e[0] * d[0] + e[1] * d[1] + e[2] * d[2]) / L**2
                            if 2 * near / L < t < 1 - 2 * near / L and math.dist(e, (t * d[0], t * d[1], t * d[2])) < 2 * near:
                                row.append((t, m))
            if row:
                on[(a, b)] = [m for _, m in sorted(row)]
        out, slots = [], []
        for g, s in F:
            h = []
            for a, b in zip(g, g[1:] + g[:1]):
                h.append(a)
                e = (min(a, b), max(a, b))
                if e in on:
                    h += on[e] if a == e[0] else on[e][::-1]
            for piece in simple(h):
                out.append(piece)
                slots.append(s)
        used = sorted({i for f in out for i in f})
        new = {i: k for k, i in enumerate(used)}
        return P[used], [tuple(new[i] for i in f) for f in out], slots, np.array(self.N)[used]


def rims(F):
    """The open edges of a net, as its faces run along them."""
    count = defaultdict(int)
    for f in F:
        for a, b in zip(f, f[1:] + f[:1]):
            count[(min(a, b), max(a, b))] += 1
    return [(a, b) for f in F for a, b in zip(f, f[1:] + f[:1]) if count[(min(a, b), max(a, b))] == 1]


def slab(V, F, N, out, back):
    """A pane that follows a skin: its outer face `out` over the skin's points, its inner face `back` over them. (V, F, N)"""
    V, N, n = np.asarray(V, float), np.asarray(N, float), len(V)
    faces = [tuple(f) for f in F] + [tuple(n + i for i in f)[::-1] for f in F]
    rim = rims([tuple(f) for f in F])
    ids = sorted({i for e in rim for i in e})
    at = {i: 2 * n + k for k, i in enumerate(ids)}
    m = len(ids)
    faces += [(b, a, a + m, b + m) for a, b in ((at[a], at[b]) for a, b in rim)]
    P = np.concatenate([V + out * N, V + back * N, V[ids] + out * N[ids], V[ids] + back * N[ids]])
    return P, faces, np.concatenate([N, -N, np.zeros((2 * m, 3))])


# ---------------------------------------------------------------- what goes into a cut


def groove(caster, path, width, depth, r, closed=False, step=0.010, edge=0.0):
    """A shut line pressed into a skin: rounded shoulders, two walls and a floor, and `edge` metres of the skin beside it on both sides, where dirt
    gathers. Returns (the strips to take out of the skin, (V, F, slots, N)): slot 0 the skin's own paint, 1 the dark of the gap. A normal's length
    says how dirty its point is: 1 clean, 2 as dirty as it gets."""
    Q = even(path, step, closed)
    n = aside(Q, closed)
    lip, half, e = width / 2 + r, width / 2 + r + edge, 1e-3
    A, B = caster.at(Q - e * n)[0], caster.at(Q + e * n)[0]
    h = (2 * e / np.linalg.norm(B - A, axis=1))[:, None]  # (as wide on the skin as it was asked, however the skin leans in the picture)
    L, R = Q - half * h * n, Q + half * h * n
    out, lips = [caster.at(q) for q in (L, R)], [caster.at(Q + k * lip * h * n) for k in (-1, 1)]
    rows, nor = [], []
    turns = np.radians([0, 30, 60, 90])
    for i in range(len(Q)):
        row, no = [], []
        for k in (0, 1):
            a, w, b = lips[k][0][i], lips[k][1][i], lips[1 - k][0][i]
            t = b - a
            t = unit(t - w * (t @ w))
            side = [a + r * math.sin(x) * t - r * (1 - math.cos(x)) * w for x in turns] + [a + r * t - 0.45 * depth * w, a + r * t - depth * w]
            up = [2.0 * (w * math.cos(x) + t * math.sin(x)) for x in turns] + [t, t]
            row.append([out[k][0][i], *side] if edge else side)
            no.append([out[k][1][i], *up] if edge else up)
        up = unit(lips[0][1][i] + lips[1][1][i])
        rows.append([*row[0], row[0][-1], row[1][-1], *row[1][::-1]])
        nor.append([*no[0], up, up, *no[1][::-1]])
    P = np.array(rows)
    nu, nv = P.shape[:2]
    wall, coat = len(row[0]) - 1, len(row[0]) - 4  # (the paint goes two thirds of the way round the shoulder)
    F, slots = [], []
    for i in range(nu if closed else nu - 1):
        for j in range(nv - 1):
            if j in (wall, wall + 2):  # (the floor's points are its own: its corners stay sharp)
                continue
            a, b = i * nv + j, ((i + 1) % nu) * nv + j
            F.append((a, b, b + 1, a + 1))
            slots.append(0 if j < coat or j > nv - 2 - coat else 1)
    strips = [[a, b, d, c] for a, b, c, d in zip(L, np.roll(L, -1, 0), R, np.roll(R, -1, 0))]
    return strips if closed else strips[:-1], (P.reshape(-1, 3), F, slots, np.array(nor).reshape(-1, 3))


def bead(caster, loop, profile, closed=True, step=0.012, resample=True):
    """A trim along a line on a skin. profile: the bar's closed outline as (across: into the loop, over the skin) in metres. (V, F)"""
    Q = even(loop, step, closed) if resample else np.asarray(loop, float)
    n = aside(Q, closed)
    P, N = caster.at(Q)
    e = 1e-3
    t = caster.at(Q + e * n)[0] - P
    t = unit(t - N * (t * N).sum(1)[:, None])
    rows = np.array([[p + a * s + b * w for a, b in profile] for p, s, w in zip(P, t, N)])
    nu, nv = rows.shape[:2]
    F = []
    for i in range(nu if closed else nu - 1):
        for j in range(nv):
            a, b = i * nv + j, ((i + 1) % nu) * nv + j
            F.append((a, b, ((i + 1) % nu) * nv + (j + 1) % nv, i * nv + (j + 1) % nv))
    if not closed:
        F += [tuple(range(nv))[::-1], tuple((nu - 1) * nv + j for j in range(nv))]
    return rows.reshape(-1, 3), F


def well(P, N, way, depth, draw=0.0, steps=2):
    """The walls of a recess: from an opening's edge points P inward along `way`, drawn in toward their middle by the share `draw`.
    Returns (V, F, the inner edge's points)."""
    P, way = np.asarray(P, float), unit(way)
    c = P.mean(0)
    flat = lambda X: X - ((X - c) @ way)[:, None] * way  # noqa: E731
    rows = [P]
    deep = float(((P - c) @ way).max()) + depth
    for k in range(1, steps + 1):
        s = k / steps
        base = flat(P) + deep * way
        to = c + (base - c - deep * way) * (1 - draw) + deep * way
        rows.append(P + (to - P) * s)
    X = np.array(rows)
    n = len(P)
    F = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(steps) for i in range(n)]
    return X.reshape(-1, 3), F, X[-1]
