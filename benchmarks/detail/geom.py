"""Shared detail parts for EP.81+ as plain numpy meshes (no Blender): bolts with chamfers and threads, cap screws, nuts, washers, snap rings,
springs, bearings, braided hoses and their clamps.

Every episode drew its own (turbo_geom.hexagon is a bare prism, sync_geom and torque_geom each wind a spring of their own), and a close-up
showed it: no chamfer catches the light, no thread, no socket. These are drawn once, checked once (params.solid_problems) and cost a
known number of faces (params.POLY_BUDGET).

What every function returns, and how:
- (V, F) as the repo's own meshes: V (n, 3) floats in PART millimetres, F tuples of point indices. The caller scales (V * MM * SCALE).
- one or more closed bodies: two faces on every edge, the faces outward, no crossings. Parts that lie on each other inside one mesh (a ball
  in its cage, a clamp's tail on its band) stand LIFT apart, as the films' own seats do.
- axis "x", "y" or "z": which way the part's own axis points. A bolt's head stands on the origin and rises along +axis, its shank goes the
  other way: hexagon(r, h) can be swapped for hex_bolt(d, length) at the same place.
- detail: 1.0 for a close-up, 0.5 in the middle distance, 0.25 for what is out of focus. It scales the number of faces, never a size.

The *_parts functions give the same part as {name: mesh}, for a material or a speed of its own on each piece (a bearing's balls go round
slower than its ring). Sizes come from params (illustrative, not one maker's part); every one can be given."""

from __future__ import annotations

import math

import numpy as np

from benchmarks.detail import params as P
from benchmarks.detail.params import LIFT
from benchmarks.muffler_drain.muffler_geom import join, moved, rot

TAU = 2 * math.pi


# ---------------------------------------------------------------- laying a skin ring by ring


def _even(n: int, first: float = 0.0) -> np.ndarray:
    return first + TAU * np.arange(n) / n


def _many(n: float, detail: float, least: int, step: int = 1) -> int:
    """How many points: n at detail 1, never fewer than least, in whole steps."""
    return max(least, int(round(n * detail / step)) * step)


CORNER = 0.020  # radians to either side of a hexagon's corner: the small flat that every real corner has, and that catches the light


def _hexed(m: int) -> np.ndarray:
    """The angles a hexagon is drawn at: both sides of every corner, and m points along each side between."""
    side = np.linspace(CORNER, math.pi / 3 - CORNER, m + 2)
    return np.concatenate([k * math.pi / 3 + side for k in range(6)])


def _hex_r(q, flats: float) -> np.ndarray:
    """A hexagon's outline, `flats` across, its corners at 0, 60, ... degrees."""
    return flats / 2 / np.cos(np.asarray(q) % (math.pi / 3) - math.pi / 6)


def _at(q, r, z) -> np.ndarray:
    q = np.asarray(q, float)
    return np.stack([r * np.cos(q), r * np.sin(q), np.broadcast_to(np.asarray(z, float), q.shape)], -1)


class Skin:
    """A closed skin round the z axis, laid ring by ring: up the outside from the middle of the bottom to the middle of the top, or once
    round a ring's outline (up its outside, down its bore). Two rings may have different numbers of points."""

    def __init__(self):
        self.V, self.F, self.n, self.first, self.last = [], [], 0, None, None

    def points(self, V) -> np.ndarray:
        V = np.asarray(V, float).reshape(-1, 3)
        self.V.append(V)
        self.n += len(V)
        return np.arange(self.n - len(V), self.n)

    def ring(self, q, r, z):
        ids = (self.points(_at(q, r, z)), np.asarray(q, float))
        if self.last is None:
            self.first = ids
        else:
            self.strip(self.last, ids)
        self.last = ids
        return self

    def rings(self, q, outline):
        for r, z in outline:
            self.ring(q, r, z)
        return self

    def strip(self, low, high):
        (a, qa), (b, qb) = low, high
        n, m = len(a), len(b)
        if n == m:
            self.F += [(int(a[i]), int(a[(i + 1) % n]), int(b[(i + 1) % n]), int(b[i])) for i in range(n)]
            return
        ea, eb = np.append(qa, qa[0] + TAU), np.append(qb, qb[0] + TAU)
        i = j = 0
        while i < n or j < m:  # (a zip: whichever side has its next point nearer goes on)
            if j == m or (i < n and ea[i + 1] <= eb[j + 1]):
                self.F.append((int(a[i % n]), int(a[(i + 1) % n]), int(b[j % m])))
                i += 1
            else:
                self.F.append((int(a[i % n]), int(b[(j + 1) % m]), int(b[j % m])))
                j += 1

    def bottom(self):
        """Closes the first ring with one flat face."""
        self.F.append(tuple(int(i) for i in self.first[0][::-1]))
        return self

    def top(self, apex=None):
        """Closes the last ring: with one flat face, or to a point on the axis at height apex."""
        ids = self.last[0]
        if apex is None:
            self.F.append(tuple(int(i) for i in ids))
        else:
            c, n = int(self.points([(0.0, 0.0, apex)])[0]), len(ids)
            self.F += [(int(ids[i]), int(ids[(i + 1) % n]), c) for i in range(n)]
        return self

    def round(self):
        """Closes a ring's outline: the last ring runs into the first."""
        self.strip(self.last, self.first)
        return self

    def mesh(self, axis: str = "z", turn: float = 0.0):
        return _turned((np.concatenate(self.V), self.F), axis, turn)


def _turned(mesh, axis: str = "z", turn: float = 0.0):
    """A mesh built along z, turned `turn` radians about it and laid along another axis (as muffler_geom.lathe lays its own)."""
    if turn:
        mesh = moved(mesh, R=rot("z", turn))
    if axis == "z":
        return mesh
    return moved(mesh, R=rot("y", math.pi / 2) if axis == "x" else rot("x", -math.pi / 2))


def _outward(mesh):
    """Turns every body of a mesh that is inside out."""
    V, F = mesh
    volume, of = P.volumes(V, F)
    return np.asarray(V, float), [tuple(int(i) for i in (f if out else f[::-1])) for out, f in zip((volume > 0)[of], F)]


def _clear(r: float, n: int) -> float:
    """The radius of a drawn ring of n sides whose sides (not its corners) stand r out: what goes round something must not cut its corners."""
    return r / math.cos(math.pi / n)


def _loop(outline, n: int):
    """A plain turned ring: its (r, z) outline, up its outside and down its bore."""
    return Skin().rings(_even(n), outline).round().mesh()


def _solid(outline, n: int):
    """A plain turned body: its (r, z) outline from bottom to top."""
    return Skin().rings(_even(n), outline).bottom().top().mesh()


def _chamfered(r0: float, r1: float, z0: float, z1: float, c: float) -> list:
    """A ring's square section with its four corners cut by c."""
    return [(r0 + c, z0), (r1 - c, z0), (r1, z0 + c), (r1, z1 - c), (r1 - c, z1), (r0 + c, z1), (r0, z1 - c), (r0, z0 + c)]


# ---------------------------------------------------------------- flat things with holes in them


def plate(points, faces, z0: float, z1: float, c: float = 0.0):
    """A flat net of faces (points in the plane, any holes simply left out) made solid from z0 to z1: a wall along every free edge, its two
    long corners cut by c."""
    Q = np.asarray(points, float)
    G = []
    for f in faces:
        x, y = Q[list(f)].T
        G.append(tuple(f) if (x * np.roll(y, -1) - y * np.roll(x, -1)).sum() > 0 else tuple(f)[::-1])
    seen = {(a, b) for f in G for a, b in zip(f, f[1:] + f[:1])}
    free = [(a, b) for a, b in seen if (b, a) not in seen]  # (the metal lies to the left of each)
    inset = np.zeros_like(Q)
    if c > 0:
        side = {}
        for a, b in free:
            d = Q[b] - Q[a]
            n = np.array([-d[1], d[0]]) / np.linalg.norm(d)
            side.setdefault(a, []).append(n)
            side.setdefault(b, []).append(n)
        for i, (n0, n1) in side.items():
            inset[i] = (n0 + n1) / max(0.4, 1.0 + n0 @ n1) * c
    n = len(Q)
    up = lambda W, z: np.column_stack([W, np.full(len(W), z)])  # noqa: E731
    V = [up(Q + inset, z0), up(Q + inset, z1)]
    F = [tuple(i + n for i in f) for f in G] + [tuple(f)[::-1] for f in G]
    if c > 0:
        V += [up(Q, z0 + c), up(Q, z1 - c)]
        levels = (0, 2, 3, 1)
    else:
        levels = (0, 1)
    F += [(a + lo * n, b + lo * n, b + hi * n, a + hi * n) for a, b in free for lo, hi in zip(levels, levels[1:])]
    V = np.concatenate(V)
    used = np.unique(np.concatenate([np.asarray(f) for f in F]))
    back = np.full(len(V), -1)
    back[used] = np.arange(len(used))
    return V[used], [tuple(int(back[i]) for i in f) for f in F]


def _walled(outer, inner, faces):
    """Two matching skins closed along every free edge (muffler_geom.solid), outward."""
    n = len(outer)
    seen = {(a, b) for f in faces for a, b in zip(f, f[1:] + f[:1])}
    F = [tuple(f) for f in faces] + [tuple(i + n for i in f[::-1]) for f in faces]
    F += [(b, a, a + n, b + n) for a, b in seen if (b, a) not in seen]
    V = np.concatenate([outer, inner])
    used = np.unique(np.concatenate([np.asarray(f) for f in F]))
    back = np.full(len(V), -1)
    back[used] = np.arange(len(used))
    return _outward((V[used], [tuple(int(back[i]) for i in f) for f in F]))


def terraces(points, cells, z0: float, tops, c: float = 0.0):
    """A block whose top steps: each flat cell (points in the plane) rises from z0 to its own height, its standing edges cut by c. For a slot
    across a screw's head."""
    Q = np.asarray(points, float)
    G = []
    for f in cells:
        x, y = Q[list(f)].T
        G.append(tuple(f) if (x * np.roll(y, -1) - y * np.roll(x, -1)).sum() > 0 else tuple(f)[::-1])
    of = {(a, b): k for k, f in enumerate(G) for a, b in zip(f, f[1:] + f[:1])}
    ids, V, F = {}, [], []

    def at(p, z):
        key = (round(float(p[0]), 6), round(float(p[1]), 6), round(float(z), 6))
        if key not in ids:
            ids[key] = len(V)
            V.append((float(p[0]), float(p[1]), float(z)))
        return ids[key]

    beside = lambda k, a, b: of.get((b, a))  # noqa: E731
    stands = lambda k, a, b: beside(k, a, b) is None or tops[k] > tops[beside(k, a, b)] + 1e-9  # noqa: E731

    def corner(k, i):
        """(where the corner of a cell's top lies, how high the walls round it reach there)"""
        f = G[k]
        n = f.index(i)
        p, q = f[n - 1], f[(n + 1) % len(f)]
        N, off = [], []
        for a, b in ((p, i), (i, q)):
            d = Q[b] - Q[a]
            N.append(np.array([-d[1], d[0]]) / np.linalg.norm(d))
            off.append(c if stands(k, a, b) else 0.0)
        if not any(off):
            return Q[i], tops[k]
        flat = abs(N[0][0] * N[1][1] - N[0][1] * N[1][0]) < 1e-9
        return Q[i] + (N[0] * off[0] if flat else np.linalg.solve(np.array(N), np.array(off))), tops[k] - c

    stops = {}
    for k, f in enumerate(G):
        for i in f:
            stops.setdefault(i, {round(float(z0), 6)}).add(round(float(corner(k, i)[1]), 6))
    for k, f in enumerate(G):
        F.append(tuple(at(corner(k, i)[0], tops[k]) for i in f))
        F.append(tuple(at(Q[i], z0) for i in f[::-1]))
        for a, b in zip(f, f[1:] + f[:1]):
            if not stands(k, a, b):
                continue
            high, m = tops[k] - c, beside(k, a, b)
            if m is None:
                foot, la, lb = [], z0, z0
            else:  # (the wall comes down on the lower cell's top, over that one's own cut corner)
                (pa, la), (pb, lb) = corner(m, a), corner(m, b)
                foot = [at(pa, tops[m]), at(pb, tops[m])] if c > 0 else []
            up = [at(Q[b], z) for z in sorted(stops[b]) if lb - 1e-9 <= z <= high + 1e-9]
            down = [at(Q[a], z) for z in sorted(stops[a], reverse=True) if la - 1e-9 <= z <= high + 1e-9]
            ring = down[-1:] + foot + up + down[:-1]
            F.append(tuple(v for n, v in enumerate(ring) if v != ring[n - 1]))
            if c > 0:
                F.append((at(Q[a], high), at(Q[b], high), at(corner(k, b)[0], tops[k]), at(corner(k, a)[0], tops[k])))
    return np.array(V, float), F


# ---------------------------------------------------------------- threads

THREAD = ((0.0, 0.0), (0.125, 0.0), (0.4375, 1.0), (0.6875, 1.0))  # (place along the pitch, how deep) of a 60 degree thread: crest, flank, root
THREAD_DEPTH = 0.5413  # of the pitch


def _threaded(skin: Skin, q, r: float, pitch: float, z0: float, z1: float, kind: str, tip: float):
    """Goes on from a ring of radius tip at z0 up to one of radius r at z1, by a thread: cut off by the tip's chamfer below, run out into
    the shank above. "helix": one skin that climbs a pitch a turn; "rings": grooves (half the work, and from the side no one can tell)."""
    m, deep = len(THREAD), THREAD_DEPTH * pitch
    low, high = z0 + 0.05 * pitch, z1 - 0.05 * pitch
    rise = pitch * np.asarray(q) / TAU if kind == "helix" else np.zeros(len(q))
    along = lambda j: pitch * (j // m + THREAD[j % m][0])  # noqa: E731
    count = 0
    while low + along(count) + rise[-1] <= high:
        count += 1
    if kind == "none" or count <= m + 1:
        skin.ring(q, r, min(z0 + (r - tip), z1 - 0.05 * pitch))
        return skin.ring(q, r, z1)
    rows = []
    for j in range(count):
        z = low + along(j) + rise
        d = np.maximum(r - deep * THREAD[j % m][1], r - 0.6 * (z1 - z))
        rows.append((np.minimum(d, tip + (z - z0)), z))
    if kind != "helix":
        for d, z in rows:
            skin.ring(q, d, z)
        return skin.ring(q, r, z1)
    n, base = len(q), skin.last[0]
    ids = [skin.points(_at(q, d, z)) for d, z in rows]
    skin.last = (skin.points(_at(q, r, z1)), np.asarray(q, float))
    end, F, c = skin.last[0], skin.F, count - 1
    I = lambda j, i: int(ids[j][i])  # noqa: E731, E741
    for i in range(n - 1):
        F.append((int(base[i]), int(base[i + 1]), I(0, i + 1), I(0, i)))
        F += [(I(j, i), I(j, i + 1), I(j + 1, i + 1), I(j + 1, i)) for j in range(c)]
        F.append((I(c, i), I(c, i + 1), int(end[i + 1]), int(end[i])))
    # the seam: a turn further on, the last column meets the first one m rows up
    F.append((int(base[-1]), int(base[0]), I(0, 0), I(0, n - 1)))
    F += [(I(0, n - 1), I(j, 0), I(j + 1, 0)) for j in range(m)]
    F += [(I(j, n - 1), I(j + m, 0), I(j + m + 1, 0), I(j + 1, n - 1)) for j in range(c - m)]
    F += [(I(j, n - 1), I(c, 0), I(j + 1, n - 1)) for j in range(c - m, c)]
    F.append((I(c, n - 1), I(c, 0), int(end[0]), int(end[-1])))
    return skin


def _shank(skin: Skin, q, S: P.Size, length: float, thread: str, grip: float | None):
    """From the tip up to the head's underside (z = 0): chamfered tip, thread, plain shank, the fillet under the head."""
    if thread not in ("helix", "rings", "none"):
        raise ValueError(f"no such thread: {thread}")
    r, fillet = S.d / 2, 0.06 * S.d
    tip = r - (THREAD_DEPTH + 0.08) * S.pitch
    plain = grip if grip is not None else max(0.0, length - (2 * S.d + 6.0))
    top = -max(fillet + 0.02 * S.d, min(plain, length - 1.2 * S.pitch))
    skin.ring(q, tip, -length)
    skin.bottom()
    _threaded(skin, q, r, S.pitch, -length, top, thread, tip)
    if top < -fillet - 0.03 * S.d:
        skin.ring(q, r, -fillet)
    skin.ring(q, r + 0.29 * fillet, -0.29 * fillet)
    return skin


# ---------------------------------------------------------------- fasteners


def hex_bolt(d: float = 8.0, length: float = 25.0, *, thread: str = "helix", grip: float | None = None, flange: bool = False, flats: float | None = None,
             head: float | None = None, dish: float = 0.06, detail: float = 1.0, axis: str = "z", turn: float = 0.0):
    """A hexagon bolt: chamfered head (the cone that cuts its corners draws the curved line on every flat) with a shallow dish, washer face or
    flange, fillet, shank, thread, chamfered tip. The head's underside lies at the origin, the head rises along +axis.

    length 0: the head alone, for a bolt that is only seen from outside. thread: "helix", "rings" or "none"; grip: the plain shank under the
    head (left out: what a bolt of this length has); dish: how deep the head's middle is pressed in, as a share of its height; turn: radians."""
    S = P.size(d)
    w = flats if flats is not None else S.flats
    k = head if head is not None else (S.d * 1.0 if flange else S.head)
    q, h = _even(_many(32, detail, 12, 4)), _hexed(_many(4, detail, 1))
    c = 0.045 * S.d
    face = S.flange / 2 if flange else 0.475 * w
    skin = Skin()
    if length > 0:
        _shank(skin, q, S, length, thread, grip)
        skin.ring(h, face - (0.3 * c if flange else 0.0), 0.0)
    else:
        skin.ring(h, face - (0.3 * c if flange else 0.0), 0.0).bottom()
    r = _hex_r(h, w)
    if flange:
        skin.ring(h, face, 0.5 * c).ring(h, face, 2.0 * c).ring(h, face - 0.6 * c, 2.7 * c)
        foot = 2.7 * c + (face - 0.6 * c - r) * math.tan(math.radians(20.0))  # (the flange's cone meets the hexagon in a wave)
    else:
        skin.ring(h, face, c)
        foot = c
    top = 0.472 * w
    skin.ring(h, r, foot).ring(h, r, k - (r - top) * math.tan(math.radians(30.0))).ring(h, top, k)
    if dish > 0:
        skin.ring(h, 0.80 * top, k).ring(h, 0.66 * top, k - dish * k)
    return skin.top().mesh(axis, turn)


def socket_cap_screw(d: float = 8.0, length: float = 25.0, *, thread: str = "helix", grip: float | None = None, knurl: int = 36, detail: float = 1.0,
                     axis: str = "z", turn: float = 0.0):
    """A socket cap screw: round head, knurled round its side, a 45 degree chamfer, the hexagon socket with its lead-in and the drill's cone at
    its bottom. The head's underside lies at the origin. length 0: the head alone. knurl: ridges round the head (0: smooth)."""
    S = P.size(d)
    R, k, a = S.cap / 2, S.d, S.key
    q = _even(_many(32, detail, 12, 4))
    n = 2 * knurl if knurl and detail >= 0.5 else _many(48, detail, 16, 4)
    o, h = _even(n), _hexed(_many(2, detail, 0))
    skin = Skin()
    c = 0.05 * S.d
    if length > 0:
        _shank(skin, q, S, length, thread, grip)
        skin.ring(o, R - 1.6 * c, 0.0)
    else:
        skin.ring(o, R - 1.6 * c, 0.0).bottom()
    if knurl and detail >= 0.5:
        ridge = R - 0.030 * R * (np.arange(n) % 2)
        skin.ring(o, R - 0.8 * c, 0.8 * c).ring(o, ridge, 1.6 * c).ring(o, ridge, k - 2.4 * c).ring(o, R - 0.8 * c, k - 1.6 * c)
    else:
        skin.ring(o, R, 1.6 * c).ring(o, R, k - 1.6 * c)
    skin.ring(o, R - 2.4 * c, k)
    lead = 0.045 * a
    deep = k - S.sunk
    skin.ring(h, _hex_r(h, a + 2 * lead), k).ring(h, _hex_r(h, a), k - lead).ring(h, _hex_r(h, a), deep).ring(h, 0.40 * a, deep)
    return skin.top(deep - 0.40 * a * math.tan(math.radians(31.0))).mesh(axis, turn)


def hex_nut(d: float = 8.0, *, thread: str = "rings", detail: float = 1.0, axis: str = "z", turn: float = 0.0):
    """A hexagon nut, from z = 0 up: chamfered on both faces, its bore countersunk and (thread "rings") grooved."""
    if thread not in ("rings", "none"):
        raise ValueError(f"no such thread in a nut: {thread}")
    S = P.size(d)
    h, q = _hexed(_many(4, detail, 1)), _even(_many(32, detail, 12, 4))
    r, cut, t = _hex_r(h, S.flats), math.tan(math.radians(30.0)), 0.472 * S.flats
    hole = S.d / 2 - THREAD_DEPTH * S.pitch
    skin = Skin()
    skin.ring(h, t, 0.0).ring(h, r, (r - t) * cut).ring(h, r, S.nut - (r - t) * cut).ring(h, t, S.nut)
    wide = S.d / 2 + 0.05 * S.d
    skin.ring(q, wide, S.nut)
    lip = wide - hole
    skin.ring(q, hole, S.nut - lip)
    if thread != "none":
        z = S.nut - lip - 0.1 * S.pitch
        while z - 0.75 * S.pitch > lip:
            skin.ring(q, hole, z).ring(q, S.d / 2, z - 0.3125 * S.pitch).ring(q, S.d / 2, z - 0.4375 * S.pitch).ring(q, hole, z - 0.75 * S.pitch)
            z -= S.pitch
    skin.ring(q, hole, lip).ring(q, wide, 0.0)
    return skin.round().mesh(axis, turn)


def washer(d_in: float | None = None, d_out: float | None = None, t: float | None = None, kind: str = "flat", *, d: float = 8.0, rise: float | None = None,
           gap_deg: float = 9.0, detail: float = 1.0, axis: str = "z", turn: float = 0.0):
    """A washer from z = 0 up; a size left out is thread size d's. "flat": its outer corners cut. "spring": a split ring of square wire whose
    two ends stand `rise` apart along the axis (left out: half its thickness, a loose one; about 0.05 t when it is screwed down)."""
    if kind not in ("flat", "spring"):
        raise ValueError(f"no such washer: {kind}")
    a, b, c = P.size(d).washer if kind == "flat" else P.size(d).spring
    r0, r1, t = (d_in or a) / 2, (d_out or b) / 2, t or c
    if not 0 < r0 < r1:
        raise ValueError(f"a washer {2 * r0} mm inside and {2 * r1} mm outside")
    cut = min(0.14 * t, 0.2 * (r1 - r0))
    if kind == "flat":
        return Skin().rings(_even(_many(56, detail, 20, 4)), _chamfered(r0, r1, 0.0, t, cut)).round().mesh(axis, turn)
    rise = 0.5 * t if rise is None else rise
    n, g = _many(56, detail, 20), math.radians(gap_deg) / 2
    u = np.linspace(0.0, 1.0, n)
    rows = []
    for r, z in _chamfered(r0, r1, 0.0, t, cut):
        lean = (z / t - 0.5) * t * math.tan(math.radians(25.0)) / ((r0 + r1) / 2)  # (its ends are sheared off at a slant)
        q = g + lean + (TAU - 2 * g) * u
        rows.append(_at(q, r, z + rise * u))
    W = np.stack(rows, 1)
    m = W.shape[1]
    F = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n - 1) for j in range(m)]
    F += [tuple(range(m))[::-1], tuple((n - 1) * m + j for j in range(m))]
    return _turned(_outward((W.reshape(-1, 3), F)), axis, turn)


def snap_ring(d_shaft: float = 25.0, t: float | None = None, *, gap_deg: float = 16.0, detail: float = 1.0, axis: str = "z", turn: float = 0.0):
    """An external snap ring (circlip) in its shaft's groove, from z = 0 up: stamped, so flat with cut corners; widest opposite its opening
    (which lies at angle 0), a lug on each end with the hole the pliers go in."""
    thick, groove, lug, wide, hole = P.snap_ring_size(d_shaft)
    t = thick if t is None else t
    r, g = groove / 2, math.radians(gap_deg) / 2
    broad = hole + 0.40 * lug  # the lug's width round the ring
    a1 = g + broad / (r + 0.5 * lug)
    width = lambda q: wide * (0.62 + 0.38 * np.sin(np.asarray(q) / 2) ** 2)  # noqa: E731
    n = _many(48, detail, 16)
    q = np.linspace(a1, TAU - a1, n)
    ring = np.stack([np.stack([(r + s * width(q)) * np.cos(q), (r + s * width(q)) * np.sin(q)], -1) for s in (0.0, 0.5, 1.0)], 1)
    pts = [ring.reshape(-1, 2)]
    F = [(3 * i + j, 3 * i + j + 1, 3 * i + j + 4, 3 * i + j + 3) for i in range(n - 1) for j in (0, 1)]
    count = 3 * n
    polar = lambda s, u: np.stack([(r + s) * np.cos(u), (r + s) * np.sin(u)], -1)  # noqa: E731
    k = _many(4, detail, 2)
    arc = np.linspace(0.0, math.pi / 2, k + 1)
    b, top = float(width(a1)), lug
    c = 0.32 * broad
    for way, end in ((1, 0), (-1, n - 1)):
        # its outline from the ring's outer corner: up the side, round the top, down the side by the opening, back along the bore
        s = np.concatenate([[b + 0.45 * (top - c - b)], top - c + c * np.sin(arc), top - c + c * np.cos(arc), [0.5 * lug], 0.55 * c - 0.55 * c * np.sin(arc[::2]), [0.0]])
        w = broad / (r + 0.5 * lug)
        cut = c / (r + top)
        u = np.concatenate([[w], w - cut + cut * np.cos(arc), cut - cut * np.sin(arc), [0.0], 0.55 * cut - 0.55 * cut * np.cos(arc[::2]), [0.55 * w]])
        P2 = polar(s, way * (g + u))
        keep = [0] + [i for i in range(1, len(P2)) if np.linalg.norm(P2[i] - P2[i - 1]) > 1e-6]
        P2 = P2[keep]
        ids = [3 * end + 0, 3 * end + 1, 3 * end + 2] + list(range(count, count + len(P2)))
        pts.append(P2)
        count += len(P2)
        O = np.concatenate([ring[end], P2])  # noqa: E741
        mid = polar(np.array(0.52 * lug), np.array(way * (g + 0.5 * w)))
        way_out = (O - mid) / np.linalg.norm(O - mid, axis=1)[:, None]
        pts.append(mid + hole / 2 * way_out)
        inner = list(range(count, count + len(O)))
        count += len(O)
        F += [(ids[i], ids[(i + 1) % len(ids)], inner[(i + 1) % len(ids)], inner[i]) for i in range(len(ids))]
    return _turned(_outward(plate(np.concatenate(pts), F, 0.0, t, 0.09 * t)), axis, turn)


# ---------------------------------------------------------------- springs


def _tube(path, r: float, n: int, frame=None):
    """A round bar along a path, its frame carried along without a twist; both ends closed. Returns ((V, F), frames)."""
    C = np.asarray(path, float)
    T = np.gradient(C, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    u = np.cross(T[0], (0.0, 0.0, 1.0) if abs(T[0][2]) < 0.9 else (1.0, 0.0, 0.0)) if frame is None else np.asarray(frame, float)
    q = _even(n)
    rows, U = [], []
    for c, t in zip(C, T):
        u = u - t * (u @ t)
        u = u / np.linalg.norm(u)
        U.append(u)
        rows.append(c + r * (np.cos(q)[:, None] * u + np.sin(q)[:, None] * np.cross(t, u)))
    k = len(C)
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(k - 1) for j in range(n)]
    F += [tuple(range(n))[::-1], tuple((k - 1) * n + j for j in range(n))]
    return (np.concatenate(rows), F), (T, np.array(U))


def coil_spring(d_wire: float = 2.0, d_outer: float = 18.0, turns: float = 7.0, free_length: float = 38.0, *, ends: str = "ground", hand: int = 1,
                detail: float = 1.0, axis: str = "z", turn: float = 0.0):
    """A compression spring from z = 0 to free_length. ends: "ground" (its last coil lies on the one before and is ground flat, so that it
    stands), "closed" (lies on it, left round) or "open". turns counts every coil, the dead ones too. hand: 1 right, -1 left.

    A film that presses it calls this again with a shorter length: the same points in the same order."""
    r, R = d_wire / 2, (d_outer - d_wire) / 2
    if not P.SPRING_INDEX[0] <= 2 * R / d_wire <= P.SPRING_INDEX[1]:
        raise ValueError(f"a spring {d_outer} mm across of {d_wire} mm wire")
    if ends not in ("ground", "closed", "open"):
        raise ValueError(f"no such spring end: {ends}")
    k = _many(28 * turns, detail, int(12 * turns))
    s = np.linspace(0.0, turns, k + 1)
    low = 0.0 if ends == "ground" else r
    if ends == "open":
        z = low + (free_length - 2 * low) * s / turns
    else:
        shut = d_wire * 1.03
        dead = min(1.0, turns / 4)
        live = P.smoothstep(dead - 0.12, dead + 0.30, s) * P.smoothstep(dead - 0.12, dead + 0.30, turns - s)  # (0 where it lies on the next coil)
        step = np.diff(s)
        mean = lambda v: (v[1:] + v[:-1]) / 2 * step  # noqa: E731
        rest = free_length - 2 * low - shut * turns
        if rest <= 0:
            raise ValueError(f"{turns} coils of {d_wire} mm wire do not go into {free_length} mm")
        z = low + np.concatenate([[0.0], np.cumsum(mean(np.full(len(s), shut)) + rest * mean(live) / mean(live).sum())])
    a = hand * TAU * s
    path = np.stack([R * np.cos(a), R * np.sin(a), z], 1)
    (V, F), _ = _tube(path, r, _many(12, detail, 6, 2), frame=(1.0, 0.0, 0.0))
    if ends == "ground":
        V[:, 2] = np.clip(V[:, 2], 0.0, free_length)
    return _turned(_outward((V, F)), axis, turn)


# ---------------------------------------------------------------- bearings


def _ball(r: float, n: int, m: int):
    a = np.linspace(-math.pi / 2, math.pi / 2, m + 1)[1:-1]
    skin = Skin()
    foot = int(skin.points([(0.0, 0.0, -r)])[0])
    q = _even(n)
    skin.rings(q, [(r * math.cos(p), r * math.sin(p)) for p in a])
    ids = skin.first[0]
    skin.F += [(foot, int(ids[(i + 1) % n]), int(ids[i])) for i in range(n)]
    return skin.top(r).mesh()


def _around(mesh, r: float, count: int, start: float = 0.0):
    """count copies round z, each turned with its place (the first at angle start, r out along x)."""
    return [moved(moved(mesh, (r, 0.0, 0.0)), R=rot("z", start + TAU * k / count)) for k in range(count)]


def ball_bearing_parts(d_bore: float = 25.0, d_outer: float = 52.0, width: float = 15.0, balls: int = 8, *, detail: float = 1.0, axis: str = "z",
                       shield: bool = False) -> dict:
    """{"inner", "outer", "balls", "cage"} (and "shield") of ball_bearing, its middle at the origin."""
    b, D, half = d_bore / 2, d_outer / 2, width / 2
    if not 0 < b < D or balls < 3:
        raise ValueError(f"a bearing {d_bore} x {d_outer} mm with {balls} balls")
    pitch, ball = (b + D) / 2, P.BALL_SHARE * (D - b)
    ball = min(ball, 0.86 * width, 0.88 * TAU * pitch / balls)
    r = ball / 2
    n = _many(72, detail, 24, 4)
    c, c2 = 0.06 * (D - b), 0.025 * (D - b)
    groove, over = 0.52 * ball, 0.20 * ball  # the race's own radius, a little more than the ball's; how high its shoulders stand
    seat = r + LIFT
    a = math.acos(max(-1.0, min(1.0, (groove - over) / groove)))
    arc = np.linspace(-a, a, _many(8, detail, 6, 2) + 1)
    lo = pitch - seat + groove  # the middle of the inner race's arc
    groove /= math.cos((arc[1] - arc[0]) / 2)  # (its drawn chords, not its corners, are the race)
    zg = groove * math.sin(a)
    inner = [(b + c, -half), (lo - groove * math.cos(a) - c2, -half), (lo - groove * math.cos(a), -half + c2)]
    inner += [(lo - groove * math.cos(q), groove * math.sin(q)) for q in arc]
    inner += [(inner[2][0], half - c2), (inner[1][0], half), (b + c, half), (b, half - c), (b, -half + c)]
    hi = _clear(pitch + seat, n) - 0.52 * ball
    lip = hi + groove * math.cos(a)
    step = 0.55 * (half - zg)  # the step a shield is pressed into
    outer = [(lip + 2 * c2, -half), (D - c, -half), (D, -half + c), (D, half - c), (D - c, half), (lip + 2 * c2, half), (lip + 2 * c2, half - step), (lip, half - step)]
    outer += [(hi + groove * math.cos(q), groove * math.sin(q)) for q in arc[::-1]]
    outer += [(lip, -half + step), (lip + 2 * c2, -half + step)]
    out = {"inner": _loop(inner, n), "outer": _loop(outer, n)}
    out["balls"] = join(*_around(_ball(r, _many(20, detail, 10, 2), _many(12, detail, 6, 2)), pitch, balls))
    # the cage: two pressed ribbons that bow round every ball and lie on each other between them, riveted there
    thick, room = 0.055 * ball, r + 0.03 * ball
    side = np.concatenate([np.sin(np.linspace(0.0, 1.38, _many(7, detail, 5))), [1.0, 1.0 + 1.02 * thick / room]]) * room / pitch
    half_step = math.pi / balls
    side = np.append(side[side < 0.92 * half_step], half_step)
    q = np.unique(np.round(np.concatenate([TAU * k / balls + s * side for k in range(balls) for s in (1, -1)]) % TAU, 9))
    q = q[np.concatenate([[True], np.diff(q) > 1e-6])]
    off = pitch * np.abs((q + half_step) % (2 * half_step) - half_step)
    flat = LIFT / 2
    near = np.maximum(flat, np.sqrt(np.maximum(0.0, room**2 - off**2)))
    far = np.maximum(flat + thick, np.sqrt(np.maximum(0.0, (room + thick) ** 2 - off**2)))
    r0, r1 = pitch - 0.19 * ball, pitch + 0.19 * ball
    m = len(q)
    ribbons = []
    for s in (1, -1):
        W = np.stack([_at(q, r0, s * near), _at(q, r1, s * near), _at(q, r1, s * far), _at(q, r0, s * far)], 1)
        F = [(i * 4 + j, i * 4 + (j + 1) % 4, ((i + 1) % m) * 4 + (j + 1) % 4, ((i + 1) % m) * 4 + j) for i in range(m) for j in range(4)]
        ribbons.append(_outward((W.reshape(-1, 3), F)))
        z = flat + thick + LIFT
        flat_wide = pitch * half_step - room - thick
        if flat_wide > 0.05 * ball:
            e = min(0.075 * ball, 0.7 * flat_wide)
            rivet = _solid([(e, z), (0.92 * e, z + 0.35 * e), (0.55 * e, z + 0.62 * e)], _many(12, detail, 6))
            ribbons += _around(rivet if s > 0 else moved(rivet, R=rot("x", math.pi)), pitch, balls, half_step)
    out["cage"] = join(*ribbons)
    if shield:
        z0, z1 = half - step + LIFT, half - step + LIFT + 0.03 * width
        tight, clear = lip + 2 * c2 - LIFT, lo - groove * math.cos(a) + 0.35 * c2 + LIFT
        one = _loop([(clear, z0 + 0.25 * step), (lip - c2, z0), (tight, z0), (tight, z1 + 0.10 * step), (lip - 0.5 * c2, z1), (clear, z1 + 0.25 * step)], n)
        out["shield"] = join(one, _outward(moved(one, R=rot("x", math.pi))))
    return {k: _turned(v, axis) for k, v in out.items()}


def ball_bearing(d_bore: float = 25.0, d_outer: float = 52.0, width: float = 15.0, balls: int = 8, **kw):
    """A deep groove ball bearing, its middle at the origin: chamfered rings with the race let into them, the balls, a riveted ribbon cage."""
    return join(*ball_bearing_parts(d_bore, d_outer, width, balls, **kw).values())


def _cage(n: int, count: int, half_width, r_of, s, thick: float, detail: float):
    """A band round z with a window for every roller. r_of(s) and s: its (r, z) along the band at the four heights of its bars and windows;
    half_width: half a window, radians."""
    k = _many(4, detail, 1)
    step = TAU / count
    q, open_ = [], []
    for i in range(count):
        q += list(i * step + np.linspace(-half_width, half_width, k, endpoint=False)) + list(i * step + np.linspace(half_width, step - half_width, k, endpoint=False))
        open_ += [True] * k + [False] * k
    q = np.array(q)
    m, rows = len(q), len(s)
    F = [(i * rows + j, ((i + 1) % m) * rows + j, ((i + 1) % m) * rows + j + 1, i * rows + j + 1) for i in range(m) for j in range(rows - 1) if not (open_[i] and j == 1)]
    skins = []
    for d in (thick / 2, -thick / 2):
        skins.append(np.stack([_at(q, *r_of(v, d)) for v in s], 1).reshape(-1, 3))
    return _walled(skins[0], skins[1], F)


TAPER = 13.0  # degrees between a tapered roller's own axis and the shaft


def roller_bearing_parts(d_bore: float = 25.0, d_outer: float = 52.0, width: float = 15.0, rollers: int = 12, kind: str = "cylindrical", *,
                         detail: float = 1.0, axis: str = "z") -> dict:
    """{"inner", "outer", "rollers", "cage"} of roller_bearing, its middle at the origin."""
    b, D, half = d_bore / 2, d_outer / 2, width / 2
    if not 0 < b < D or rollers < 6:
        raise ValueError(f"a bearing {d_bore} x {d_outer} mm with {rollers} rollers")
    if kind not in ("cylindrical", "tapered"):
        raise ValueError(f"no such roller bearing: {kind}")
    pitch = (b + D) / 2
    r = min(P.ROLLER_SHARE * (D - b), 0.86 * TAU * pitch / rollers) / 2
    n, m = _many(72, detail, 24, 4), _many(20, detail, 8, 2)
    c = 0.055 * (D - b)
    if kind == "cylindrical":
        reach, rib = 0.33 * width, 0.42 * r
        race0, race1 = pitch - r - LIFT, _clear(pitch + r + LIFT, n)
        e = 0.10 * r
        inner = _chamfered(b, race0, -half, half, 0.6 * c)
        wall = reach + LIFT
        outer = [(race1 - rib + 0.3 * c, -half), (D - c, -half), (D, -half + c), (D, half - c), (D - c, half), (race1 - rib + 0.3 * c, half), (race1 - rib, half - 0.3 * c),
                 (race1 - rib, wall), (race1, wall), (race1, -wall), (race1 - rib, -wall), (race1 - rib, -half + 0.3 * c)]
        one = _solid([(r - 2.2 * e, -reach), (r - e, -reach), (r, -reach + e), (r, reach - e), (r - e, reach), (r - 2.2 * e, reach)], m)
        thick, out_by = 0.24 * r, 0.30 * r
        window = (math.sqrt(r**2 - (out_by - thick / 2) ** 2) + 0.05 * r) / (pitch + out_by - thick / 2)
        end = reach + 0.06 * r
        cage = _cage(n, rollers, window, lambda z, d: (pitch + out_by + d, z), (-min(half - 0.4 * c, end + 0.32 * r), -end, end, min(half - 0.4 * c, end + 0.32 * r)), thick, detail)
        out = {"inner": _loop(inner, n), "outer": _loop(outer, n), "rollers": join(*_around(one, pitch, rollers)), "cage": cage}
        return {k: _turned(v, axis) for k, v in out.items()}
    # tapered: the roller's own line, and both races' lines, all meet in one point on the shaft's middle (or it would not roll)
    beta = math.radians(TAPER)
    far = pitch / math.sin(beta)  # from that point to the roller's middle
    slope = r / far
    apex = -pitch / math.tan(beta)
    line, side = np.array([math.sin(beta), math.cos(beta)]), np.array([math.cos(beta), -math.sin(beta)])  # in (r, z): along the roller, outward from it
    at = lambda s, o: np.array([0.0, apex]) + s * line + o * side  # noqa: E731
    reach = 0.36 * width
    s0, s1 = far - reach, far + reach
    small, big = s0 * slope, s1 * slope
    e = 0.10 * r
    one = _solid([(small - 2.2 * e, -reach), (small - e, -reach), (small, -reach + e), (big, reach - e), (big - e, reach), (big - 2.2 * e, reach)], m)
    one = moved(one, R=rot("y", beta))
    lift = LIFT / math.cos(math.atan(slope))
    room = LIFT + big**2 / (2 * pitch) * math.tan(beta) * 1.3  # (a flat end against a rib that is a cone)
    a, z = at(s0 - room, -(small + lift)), at(s1 + room, -(big + lift))
    foot, brow = at(s0 - room, -(small + lift) + 0.22 * r), at(s1 + room, -(big + lift) + 0.62 * r)
    lo = [(b + c, -half), (foot[0] - 0.4 * c, -half), (foot[0], -half + 0.4 * c), tuple(foot), tuple(a), tuple(z), tuple(brow), (brow[0] + 0.02, half - 0.4 * c), (brow[0] - 0.4 * c, half),
          (b + c, half), (b, half - c), (b, -half + c)]
    y0, y1 = at(s0 - 0.05 * width, 0.0)[1], at(s1 - 0.02 * width, 0.0)[1]
    cup = lambda s: at(s, _clear(1.0, n) * (s * slope + lift) + (_clear(1.0, n) - 1.0) * pitch)  # noqa: E731
    p, t = cup(s0 - 0.05 * width), cup(s1 - 0.02 * width)
    hi = [(p[0] + 0.3 * c, y0 - 0.02), (D - c, y0), (D, y0 + c), (D, y1 - c), (D - c, y1), (t[0] + 0.3 * c, y1 + 0.01), tuple(t), tuple(p)]
    thick, out_by = 0.22 * r, 0.42 * r
    grown = lambda s: s * slope / r  # noqa: E731
    window = max((math.sqrt((s * slope) ** 2 - ((out_by - thick / 2) * grown(s)) ** 2) + 0.05 * r) / at(s, (out_by - thick / 2) * grown(s))[0] for s in (s0, s1))
    window = min(window, 0.80 * math.pi / rollers)

    def band(s, d):
        rr, zz = at(s, out_by * grown(s) + d)
        return rr, zz

    cage = _cage(n, rollers, window, band, (s0 - 0.30 * r, s0 - 0.06 * r, s1 + 0.06 * r, s1 + 0.24 * r), thick, detail)
    out = {"inner": _loop(lo, n), "outer": _loop(hi, n), "rollers": join(*_around(one, pitch, rollers)), "cage": cage}
    return {k: _turned(_outward(v), axis) for k, v in out.items()}


def roller_bearing(d_bore: float = 25.0, d_outer: float = 52.0, width: float = 15.0, rollers: int = 12, kind: str = "cylindrical", **kw):
    """A roller bearing, its middle at the origin. "cylindrical": straight rollers between the outer ring's two ribs. "tapered": rollers, cone
    and cup whose lines meet in one point on the axis, the wide end toward +axis."""
    return join(*roller_bearing_parts(d_bore, d_outer, width, rollers, kind, **kw).values())


# ---------------------------------------------------------------- hoses


def hose_path(points, step: float) -> np.ndarray:
    """A smooth line through a few points (Catmull-Rom), a point every `step` along it."""
    C = np.asarray(points, float)
    if len(C) < 2:
        raise ValueError("a hose needs two points")
    if len(C) > 2:
        Q = np.concatenate([[2 * C[0] - C[1]], C, [2 * C[-1] - C[-2]]])
        t = np.linspace(0, 1, 24, endpoint=False)[:, None]
        C = np.concatenate([0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3) for a, b, c, d in zip(Q, Q[1:], Q[2:], Q[3:])] + [C[-1:]])
    s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
    n = max(2, int(math.ceil(s[-1] / step)))
    u = np.linspace(0.0, s[-1], n + 1)
    return np.stack([np.interp(u, s, C[:, k]) for k in range(3)], 1)


HOSE = np.array([(0.0, 0.0, 0.0), (0.0, 0.0, 24.0), (10.0, 0.0, 52.0), (40.0, 0.0, 62.0), (72.0, 0.0, 62.0)])  # a hose to look at when no path is given


def _hose_grid(path, d: float, detail: float):
    n = _many(28, detail, 12, 2)
    line = hose_path(HOSE if path is None else path, max(0.05 * d, 0.16 * d / detail))
    s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    held = 1.0 * d  # as far as a collar holds it, the hose is straight
    if s[-1] > 4 * held:
        for own, far in ((s, s >= held), (s[-1] - s, s[-1] - s >= held)):
            end, at = (0, int(np.flatnonzero(far)[0])) if own[0] == 0.0 else (len(s) - 1, int(np.flatnonzero(far)[-1]))
            near = own < own[at]
            line[near] = line[end] + (line[at] - line[end]) * (own[near] / own[at])[:, None]
    return line, n


def braided_hose_parts(path=None, d: float = 12.0, *, fittings: bool = True, detail: float = 1.0) -> dict:
    """{"hose", "fittings"} of braided_hose. The weave itself is the material's (look.braided_hose_material): it needs braided_hose_uv."""
    line, n = _hose_grid(path, d, detail)
    hose, (T, U) = _tube(line, d / 2, n)
    out = {"hose": hose}
    if fittings:
        R, ends = d / 2, []
        q, h = _even(_many(48, detail, 16, 8)), _hexed(_many(3, detail, 1))
        press = R * 1.24 / np.cos((q % (TAU / 8)) - TAU / 16) * 0.965  # eight jaws have pressed it on
        for c, t, u in ((line[0], -T[0], U[0]), (line[-1], T[-1], U[-1])):
            skin = Skin()
            bore = _clear(R + LIFT, len(q))
            # a collar over the hose's end, then the nut and the pipe it screws to, in one piece (z from the hose's end outward)
            skin.ring(q, bore + 0.05 * R, -1.75 * R).ring(q, 1.22 * R, -1.75 * R).ring(q, 1.30 * R, -1.66 * R).ring(q, 1.30 * R, -1.52 * R)
            skin.ring(q, press, -1.44 * R).ring(q, press, -0.42 * R).ring(q, 1.30 * R, -0.34 * R).ring(q, 1.30 * R, 0.06 * R).ring(q, 1.22 * R, 0.14 * R)
            skin.ring(q, 0.80 * R, 0.14 * R).ring(q, 0.80 * R, 0.42 * R)
            w = 2.45 * R
            r, top, cut = _hex_r(h, w), 0.472 * w, math.tan(math.radians(30.0))
            skin.ring(h, top, 0.42 * R).ring(h, r, 0.42 * R + (r - top) * cut).ring(h, r, 1.52 * R - (r - top) * cut).ring(h, top, 1.52 * R)
            skin.ring(q, 0.72 * R, 1.52 * R).ring(q, 0.72 * R, 2.10 * R).ring(q, 0.66 * R, 2.16 * R).ring(q, 0.50 * R, 2.16 * R).ring(q, 0.50 * R, LIFT)
            skin.ring(q, bore, LIFT).ring(q, bore, -1.70 * R).round()
            V, F = skin.mesh()
            ends.append(_outward((V @ np.stack([u, np.cross(t, u), t]) + c, F)))
        out["fittings"] = join(*ends)
    return out


def braided_hose(path=None, d: float = 12.0, **kw):
    """A round hose along a line of points (smoothed), d across, with a crimped collar, a nut and a pipe's end on both ends (fittings)."""
    return join(*braided_hose_parts(path, d, **kw).values())


def braided_hose_uv(path=None, d: float = 12.0, *, detail: float = 1.0) -> list:
    """For every corner of braided_hose_parts(...)["hose"]'s faces, in their order: (length along the hose in its own circumferences, turns
    round it). Per corner, so that the weave closes where the last column meets the first."""
    line, n = _hose_grid(path, d, detail)
    k = len(line)
    s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]) / (math.pi * d)
    out = []
    for i in range(k - 1):
        for j in range(n):
            out += [(s[i], j / n), (s[i], (j + 1) / n), (s[i + 1], (j + 1) / n), (s[i + 1], j / n)]
    return out + [(s[0], 0.0)] * n + [(s[-1], 0.0)] * n


def hose_clamp_parts(d_hose: float = 20.0, w: float = 9.0, *, tail_deg: float = 62.0, detail: float = 1.0, axis: str = "z") -> dict:
    """{"band", "housing", "screw"} of hose_clamp, the hose's middle at the origin, the housing at angle 90 degrees."""
    R, t = d_hose / 2, 0.075 * w
    n = _many(72, detail, 24, 4)
    band = [_loop(_chamfered(_clear(R + LIFT, n), _clear(R + LIFT + t, n), -w / 2, w / 2, 0.22 * t), n)]
    # its tail: under the housing and out on the far side, slots cut across it for the worm's thread
    bend = 0.14 * w  # how long a straight piece of it is drawn
    r = _clear(R + LIFT + t, n) + LIFT + bend**2 / (8 * R)
    a0, a1 = math.pi / 2 - 0.60 * w / r, math.pi / 2 + 0.62 * w / r + math.radians(tail_deg)
    pitch = 0.27 * w
    slots = max(2, int((a1 - a0) * r / pitch) - 1)
    lead, m = 0.5 * ((a1 - a0) * r - slots * pitch), _many(2, detail, 1)
    x, open_ = [0.0], [False]
    for k in range(slots):
        x += [lead + k * pitch, lead + k * pitch + 0.52 * pitch]
        open_ += [True, False]
    x = np.array([*x, (a1 - a0) * r - 0.30 * w, (a1 - a0) * r - 0.12 * w, (a1 - a0) * r])
    open_ += [False, False]
    x[1:-3] = np.minimum(x[1:-3], x[-3] - 0.05 * w)
    keep = np.concatenate([[True], np.diff(x) > 1e-3])
    x, open_ = x[keep], [o for o, k in zip(open_, keep[1:]) if k]
    fine_x, fine_open = [x[0]], []
    for a, b_, o in zip(x, x[1:], open_):  # (short steps, so that it bends round the hose)
        k = max(1 if o else m, int(math.ceil((b_ - a) / bend)))
        fine_x += list(np.linspace(a, b_, k + 1)[1:])
        fine_open += [o] * k
    x, open_ = np.array(fine_x), fine_open
    size = np.ones(len(x))
    size[x > x[-1] - 0.12 * w - 1e-6] = 0.94
    size[-1] = 0.74  # its end is rounded
    z = np.array([-0.5, -0.31, 0.0, 0.31, 0.5]) * w
    slant = 0.16 * np.clip(np.minimum(x, x[-1] - x) / (0.4 * w), 0.0, 1.0)  # the slots lean as the worm's thread does
    X = x[:, None] + slant[:, None] * z[None, :]
    Z = np.broadcast_to(z, X.shape) * size[:, None]
    A = a0 + X / r
    skins = [np.stack([q * np.cos(A), q * np.sin(A), Z], -1).reshape(-1, 3) for q in (r + t, r)]
    c = len(z)
    F = [(i * c + j, (i + 1) * c + j, (i + 1) * c + j + 1, i * c + j + 1) for i in range(len(x) - 1) for j in range(c - 1) if not (open_[i] and j in (1, 2))]
    band.append(_walled(skins[0], skins[1], F))
    worm, wall, long = 0.36 * w, 0.075 * w, 1.18 * w
    steps = _many(8, detail, 6, 2)
    top = r + t + LIFT + (long / steps) ** 2 / (8 * R)  # the tail's outside: the housing's feet stand on it
    y = top + worm + 0.02 * w
    q = np.linspace(0.0, math.pi, _many(10, detail, 6, 2) + 1)
    outer = [((worm + 0.03 * w + wall) * math.cos(a), y + (worm + 0.03 * w + wall) * math.sin(a)) for a in q]
    inner = [((worm + 0.03 * w) * math.cos(a), y + (worm + 0.03 * w) * math.sin(a)) for a in q]
    foot = 0.5 * w + 0.4 * t
    rows = []
    for s in np.linspace(-long / 2, long / 2, steps + 1):
        low = math.sqrt(top**2 - s * s) if abs(s) < top else 0.0
        thick = 0.11 * w
        # one closed outline (z, y): the arch over the worm, its two feet turned out along the band
        o = [(foot, low), (foot, low + thick), (outer[0][0] + 0.02 * w, low + thick)] + [(u, max(v, low + thick + 0.01 * w)) for u, v in outer]
        o += [(-outer[0][0] - 0.02 * w, low + thick), (-foot, low + thick), (-foot, low)]
        o += [(-inner[0][0], low + e * thick) for e in (0.0, 0.5, 1.0)] + inner[::-1] + [(inner[0][0], low + e * thick) for e in (1.0, 0.5, 0.0)]
        rows.append([(s, v, u) for u, v in o])
    W = np.array(rows)
    k, c = W.shape[:2]
    F = [(i * c + j, i * c + (j + 1) % c, (i + 1) * c + (j + 1) % c, (i + 1) * c + j) for i in range(k - 1) for j in range(c)]
    # both ends: a face between the outer and the inner line, laid as strips so that it stays flat and simple
    half = c // 2
    for i, flip in ((0, False), (k - 1, True)):
        for j in range(half - 1):
            f = (i * c + j, i * c + j + 1, i * c + c - 2 - j, i * c + c - 1 - j)
            F.append(f if flip else f[::-1])
    housing = _outward((W.reshape(-1, 3), F))
    # the worm and its slotted hexagon head, along x
    q = _even(_many(24, detail, 10, 2))
    x0, x1 = -long / 2 - 0.10 * w, long / 2 + 0.10 * w
    core, step = 0.74 * worm, 0.27 * w
    line = [(0.7 * core, x0), (core, x0 + 0.05 * w)]
    s = x0 + 0.12 * w
    while s + step < x1 - 0.05 * w:
        line += [(core, s), (0.97 * worm, s + 0.22 * step), (0.97 * worm, s + 0.50 * step), (core, s + 0.72 * step)]
        s += step
    line += [(core, x1), (1.18 * worm, x1), (1.18 * worm, x1 + 0.06 * w)]
    flats = 0.80 * w
    neck = _solid(line, len(q))
    h = [(flats / math.sqrt(3) * math.cos(a), flats / math.sqrt(3) * math.sin(a)) for a in _even(6)]
    e, tall, deep = 0.055 * w, 0.42 * w, 0.17 * w
    edge = lambda a, b_, v: (np.asarray(a) + (np.asarray(b_) - np.asarray(a)) * (v - a[1]) / (b_[1] - a[1])).tolist()  # noqa: E731
    pts = [*h, edge(h[0], h[1], e), edge(h[2], h[3], e), edge(h[3], h[4], -e), edge(h[5], h[0], -e)]
    # (corners at 0, 60 ...: the slot runs from corner 0 to corner 3)
    head = terraces(pts, [(6, 1, 2, 7), (0, 6, 7, 3, 8, 9), (8, 4, 5, 9)], 0.0, (tall, tall - deep, tall), 0.035 * w)
    head = moved(head, (0.0, 0.0, x1 + 0.06 * w + LIFT))
    screw = moved(join(neck, head), R=rot("y", math.pi / 2))
    screw = moved(moved(screw, R=rot("x", 0.35)), (0.0, y, 0.0))
    return {k_: _turned(v, axis) for k_, v in {"band": join(*band), "housing": housing, "screw": screw}.items()}


def hose_clamp(d_hose: float = 20.0, w: float = 9.0, **kw):
    """A worm drive clamp round a hose d_hose across: the band and its slotted tail, the pressed housing, the worm with its slotted hexagon head."""
    return join(*hose_clamp_parts(d_hose, w, **kw).values())


# ---------------------------------------------------------------- setting them out


def circle(mesh, r: float, count: int, *, start_deg: float = 0.0, axis: str = "x", clock: int | None = 0):
    """count copies of a mesh built along `axis`, r from that axis: a flange's bolts. Real heads never stand all the same way, so each is
    turned about its own axis by a throw of the dice (clock: its seed; None: all alike). The first stands straight up (x and y axes) or
    along x (z axis), as the films' own circles do."""
    rng = np.random.default_rng(clock)
    out = []
    for k in range(count):
        a = math.radians(start_deg) + TAU * k / count
        own = mesh if clock is None else moved(mesh, R=rot(axis, float(rng.uniform(0.0, math.pi / 3))))
        out.append(moved(own, {"x": (0.0, r * math.sin(a), r * math.cos(a)), "y": (r * math.sin(a), 0.0, r * math.cos(a)), "z": (r * math.cos(a), r * math.sin(a), 0.0)}[axis]))
    return join(*out)


# every part with its budget's name, at its default size: what the tests, the demo and the docs go through
PARTS = {
    "hex_bolt": hex_bolt, "socket_cap_screw": socket_cap_screw, "hex_nut": hex_nut, "washer": washer, "snap_ring": snap_ring, "coil_spring": coil_spring,
    "ball_bearing": ball_bearing, "roller_bearing": roller_bearing, "braided_hose": braided_hose, "hose_clamp": hose_clamp,
}
