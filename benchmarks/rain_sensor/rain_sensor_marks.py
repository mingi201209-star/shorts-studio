"""EP.84. What the light does, drawn on the cut plane, and the instruments that say how much of it comes back. Plain numpy, the cutaway's millimetres.

The light is a band, as wide as the lamp's lens makes it: its edges go through the same faces as its middle (rain_sensor_geom.way), so the band bends
at the pad, turns at the glass's outer face and comes back as it must. A drop's rays are traced through the drop. Marks are thin sheets a hair in front
of the cut; each point carries where it lies along and across its mark, and the material makes light of that.

The ten beads, the strip chart and the sign are things: they hang on an arm that leaves the picture and ends on a post on the floor."""

from __future__ import annotations

import functools
import math

import numpy as np

from benchmarks.muffler_drain.muffler_geom import grid, join, lathe, moved, prism, ring, sweep

from . import rain_sensor_cut as cut
from . import rain_sensor_geom as G

Y = -0.06  # mm: the marks' sheet, just in front of the cut
OVER = {"Beam rise": 0.0, "Beam glass": -0.006, "Beam back": -0.012, "Beam home": 0.0, "Leak": -0.018}  # mm more: strips that lie over each other have a sheet each (two in one plane tear holes into one another)
FOOT = 1.84  # half the band's width on a level face
GOLD = 0.6180339887498949

# ---------------------------------------------------------------- bands of light


def sections(shift=0.0, pad=True):
    """Where the band's two edges lie, from the lamp's crystal to the glass's outer face: [(left, right)]."""
    P = G.way(shift, pad)
    up, flat = np.array([0.0, shift]), np.array([FOOT, 0.0])
    die = G.LED_BASE + 2.02 * G.AXIS + up
    return [(die - 0.14 * G.SIDE, die + 0.14 * G.SIDE), (P[0] - 0.95 * G.SIDE, P[0] + 0.95 * G.SIDE), (P[1] - 1.30 * G.SIDE, P[1] + 1.30 * G.SIDE), *((p - flat, p + flat) for p in P[2:])]


def lands(shift=0.0, pad=True) -> float:
    """Where the light meets the glass's outer face (mm across): in the middle when the sensor is in its seat, beside it when it stands off."""
    return float(G.way(shift, pad)[-1][0])


def _mirrored(S, x=0.0):
    """The way back: the same sections, the other way round, about the upright at x. That is where the light lands, so that the way in and the way back
    meet in one point of the outer face wherever the sensor stands."""
    turn = lambda p: np.array([2 * x - p[0], p[1]])  # noqa: E731
    return [(turn(b), turn(a)) for a, b in S[::-1]]


ROWS, COLS = 7, 9


def _band(S, y=Y):
    """A strip between sections: (points, faces), ROWS rows a stretch and COLS points across."""
    rows = []
    for k, ((a, b), (c, d)) in enumerate(zip(S, S[1:])):
        for u in np.linspace(0, 1, ROWS)[0 if k == 0 else 1:]:
            p, q = a + (c - a) * u, b + (d - b) * u
            rows.append([(*(p + (q - p) * v), y) for v in np.linspace(0, 1, COLS)])
    V = np.array(rows)[:, :, [0, 2, 1]]
    return grid(V)


def _said(S):
    """(how far along the whole strip, across -1..1, mm along) of a band's points."""
    mid = np.array([(a + b) / 2 for a, b in S])
    L = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(mid, axis=0), axis=1))])
    s = [L[0]] + [L[k] + (L[k + 1] - L[k]) * u for k in range(len(S) - 1) for u in np.linspace(0, 1, ROWS)[1:]]
    mm = np.repeat(s, COLS)
    return dict(share=mm / L[-1], across=np.tile(np.linspace(-1, 1, COLS), len(s)), mm=mm)


PIECES = {"Beam rise": (0, 4, False), "Beam glass": (3, 6, False), "Beam back": (3, 6, True), "Beam home": (0, 4, True)}  # from the lamp to the lens block's top, on to the outer face, back to the block, on to the detector


def _piece(name, shift, pad):
    a, b, back = PIECES[name]
    S = sections(shift, pad)[a:b]
    return _mirrored(S, lands(shift, pad)) if back else S


def beam(name, shift=0.0, pad=1.0):
    return _band(_piece(name, shift, pad > 0.5), Y + OVER[name])


def lengths():
    """mm of each of the four pieces along the middle."""
    return {n: float(sum(np.linalg.norm((c + d - a - b) / 2) for (a, b), (c, d) in zip(S, S[1:]))) for n in PIECES for S in [_piece(n, 0.0, True)]}


def whole_way():
    """The sections from the crystal to the detector."""
    S = sections()
    return S + _mirrored(S)[1:]


PACKETS = 4


def packets(*heads):
    """Short pieces of light on their way: each from its place along the whole way (0 the lamp, 1 the detector; below 0 or over 1 there is none)."""
    S = whole_way()
    A = np.array([a for a, _ in S])
    B = np.array([b for _, b in S])
    L = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff((A + B) / 2, axis=0), axis=1))])
    V, F = [], []
    for h in heads:
        s = np.clip(np.linspace(h * L[-1] - 2.6, h * L[-1] + 2.6, 15), 0.0, L[-1])
        a, b = (np.column_stack([np.interp(s, L, P[:, i]) for i in (0, 1)]) for P in (A, B))
        v, f = grid(np.array([[((p + (q - p) * w)[0], Y - 0.03 - 0.002 * i, (p + (q - p) * w)[1]) for w in np.linspace(0, 1, 7)] for i, (p, q) in enumerate(zip(a, b))]))  # (it leans a hair toward the lens along its length: where it turns at the face it lies over itself)
        F += [tuple(i + len(V) * 105 for i in t) for t in f]
        V.append(v)
    return np.concatenate(V), F


def _bend(d, n, a, b):
    """A ray d that leaves a for b through a face whose normal is n (the way it goes): along the face when it cannot."""
    c = float(d @ n)
    s2 = (a / b) ** 2 * (1 - c * c)
    return (a / b) * d + (math.sqrt(1 - s2) - (a / b) * c) * n if s2 < 1 else (d - c * n) / np.linalg.norm(d - c * n)


LEAK_WATER, LEAK_AIR = 2.1, 5.5  # mm drawn of the light that gets out: about what it has to go in the water, and then in the air (where a drop, which is a lens, has run its rays together: further on they have crossed)
LEAK_SPREAD = 5.0  # degrees to either side: the lamp is no point, each of its rays is a narrow cone (in the air it shows)
WET_ROWS, AIR_ROWS = 7, 11


@functools.lru_cache(maxsize=256)
def leak_rays(x, a, h):
    """The band's rays on their way out through a drop of radius a and height h round x: [[points]], first in the water, then in the air."""
    R = G.cap_radius(a, h)
    c = np.array([x, h - R])
    q = math.radians(G.IN_WATER)
    d = np.array([math.sin(q), math.cos(q)])
    out = []
    for v in np.linspace(-1, 1, COLS):
        o = np.array([x + FOOT * v * min(1.0, 0.93 * a / FOOT), 0.0])
        e = o - c
        t = -(e @ d) + math.sqrt(max((e @ d) ** 2 - e @ e + R * R, 0.0))
        p = o + t * d
        n = (p - c) / R
        r = _bend(d, n, G.N_WATER, 1.0)
        out.append([*(o + (p - o) * u for u in np.linspace(0, 1, WET_ROWS)), *(p + r * LEAK_AIR * u for u in np.linspace(0, 1, AIR_ROWS + 1)[1:])])
    return np.array(out)  # (ray, step, xz)


@functools.lru_cache(maxsize=256)
def leak_strip(x, a, h):
    """What is drawn of those rays: (column, row, xz). In the water each column is a ray. In the air the strip's two edges are the envelope of the rays
    and their spread, at every distance the outermost of them on either side, and the columns keep their places between the edges: a strip drawn from
    ray to ray would turn over where they cross."""
    P = leak_rays(x, a, h)
    skin = WET_ROWS - 1  # (the row in the drop's surface)
    o, d = P[COLS // 2, skin], P[COLS // 2, -1] - P[COLS // 2, skin]
    d = d / np.linalg.norm(d)
    n = np.array([d[1], -d[0]])  # to its lower right
    go = P[:, -1] - P[:, skin]
    s0, w0, lean = (P[:, skin] - o) @ d, (P[:, skin] - o) @ n, (go @ n) / np.maximum(go @ d, 1e-3)
    out = P.copy()
    for i in range(COLS):
        k = None  # (its place between the edges, from where its ray leaves the water)
        for j, u in enumerate(np.linspace(0, 1, AIR_ROWS + 1), skin):
            s = s0[i] + (LEAK_AIR - s0[i]) * u  # mm out along the middle ray
            across, wide = w0 + lean * (s - s0), math.tan(math.radians(LEAK_SPREAD)) * np.maximum(s - s0, 0.0)
            lo, hi = (across - wide).min(), (across + wide).max()
            k = np.clip((w0[i] - lo) / max(hi - lo, 1e-9), 0.0, 1.0) if k is None else k
            if j > skin:
                out[i, j] = o + s * d + (lo + (hi - lo) * k) * n
    return out


def leak(x=0.0, a=2.4, h=1.9):
    """The light that goes on through the drop instead of back."""
    P = leak_strip(round(x, 4), round(max(a, 0.05), 4), round(max(h, 0.04), 4)).transpose(1, 0, 2)
    return grid(np.stack([P[:, :, 0], np.full(P.shape[:2], Y + OVER["Leak"]), P[:, :, 1]], 2))


ROUND = 0.08  # how much further the strip's edges are than its middle, as the material counts: what ends there ends round


def leak_said():
    s = np.concatenate([np.linspace(0, LEAK_WATER, WET_ROWS), LEAK_WATER + LEAK_AIR * np.linspace(0, 1, AIR_ROWS + 1)[1:]])
    far = np.tile(np.linspace(-1, 1, COLS), len(s))
    return dict(share=np.repeat(s / s[-1], COLS) * (1 + ROUND * far**2), across=far, mm=np.repeat(s, COLS))


def spot(r=1.0, at=(0.0, 0.0), flat=0.34, n=40):
    """A glow where light lands: a lens-shaped disc; `across` is the distance from its middle."""
    V = [(at[0], Y - 0.04, at[1])] + [(at[0] + r * k * math.cos(q), Y - 0.04, at[1] + flat * r * k * math.sin(q)) for k in np.linspace(0.14, 1, 8) for q in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    F = [(0, 1 + (i + 1) % n, 1 + i) for i in range(n)] + [(1 + k * n + i, 1 + k * n + (i + 1) % n, 1 + (k + 1) * n + (i + 1) % n, 1 + (k + 1) * n + i) for k in range(7) for i in range(n)]
    return np.array(V, float), F


def spot_said(n=40):
    a = np.concatenate([[0.0], np.repeat(np.linspace(0.14, 1, 8), n)])
    return dict(share=a * 0, across=a, mm=a * 0)


# ---------------------------------------------------------------- angles


def _polar(c, r, deg):
    """A point r from c, deg from the normal that goes down into the glass, toward the lamp's side."""
    q = math.radians(deg)
    return np.array([c[0] - r * math.sin(q), c[1] - r * math.cos(q)])


def arc(c=(0.0, 0.0), r=11.0, a0=0.0, a1=G.AT_45, w=0.22, n=40, y=Y - 0.02):
    """A thin arc round c from a0 to a1 degrees off the normal; share runs along it."""
    return grid(np.array([[(*_polar(c, r + w * v, a), 0) for v in (-1, -0.4, 0.4, 1)] for a in np.linspace(a0, a1, n)])[:, :, [0, 2, 1]] + (0, y, 0))


def arc_said(n=40):
    return dict(share=np.repeat(np.linspace(0, 1, n), 4), across=np.tile((-1, -0.4, 0.4, 1), n), mm=np.repeat(np.linspace(0, 1, n), 4))


def fan(x=0.0, r=4.4, deg=41.3, w=0.07, n=49, was=None):
    """Every direction that gets out through the face, seen from where the light lands: a sector from the normal to the critical angle, its edge and its
    arc drawn out; `was`: an angle that stays marked by a thin broken line when the edge has gone on. Slots: 0 the sector, 1 its lines."""
    c = (x, 0.0)
    A = np.linspace(0.0, max(deg, 0.5), n)
    V = [(c[0], Y + 0.01, 0.0)] + [(p[0], Y + 0.01, p[1]) for p in (_polar(c, r, a) for a in A)]
    F = [(0, k + 1, k + 2) for k in range(n - 1)]
    S = [0] * len(F)
    v, f = grid(np.array([[(*_polar(c, r + w * k, a), 0) for k in (-1, 1)] for a in A])[:, :, [0, 2, 1]] + (0, Y - 0.02, 0))
    F += [tuple(i + len(V) for i in q) for q in f]
    S += [1] * len(f)
    V += v.tolist()
    e, side = _polar(c, r + w, deg), np.array([math.cos(math.radians(deg)), -math.sin(math.radians(deg))]) * w
    o = np.array(c)
    F.append(tuple(len(V) + i for i in range(4)))
    S.append(1)
    V += [(p[0], Y - 0.023, p[1]) for p in (o - side, o + side, e + side, e - side)]
    if was is not None:
        side = np.array([math.cos(math.radians(was)), -math.sin(math.radians(was))]) * 0.55 * w
        for a, b in ((u, u + 0.085) for u in np.linspace(0.06, 0.915, 7)):
            F.append(tuple(len(V) + i for i in range(4)))
            S.append(1)
            V += [(q[0], Y - 0.016, q[1]) for q in (_polar(c, r * a, was) - side, _polar(c, r * a, was) + side, _polar(c, r * b, was) + side, _polar(c, r * b, was) - side)]
    return np.array(V, float), F, S


def ray(points, w=0.10, y=Y - 0.03):
    """A thin ray along points (x, z)."""
    P = np.asarray(points, float)
    n = cut.aside(P, False)
    return grid(np.array([[(*(p + q * w * v), 0) for v in np.linspace(-1, 1, 5)] for p, q in zip(P, n)])[:, :, [0, 2, 1]] + (0, y, 0))


def ray_said(points, comes=False):
    """share: how far from where the light lands (1: the ray's other end, where it fades); mm: along its flight."""
    P = np.asarray(points, float)
    s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    u = np.repeat(s / s[-1], 5)
    return dict(share=1 - u if comes else u, across=np.tile(np.linspace(-1, 1, 5), len(P)), mm=np.repeat(s, 5))


def dashes(a, b, w=0.05, dash=0.62, gap=0.42, y=Y - 0.01):
    """A dashed line from a to b: thin painted strips, no light of their own."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a)
    d = (b - a) / L
    s = np.array([-d[1], d[0]]) * w
    V, F = [], []
    k = 0.0
    while k < L - 0.1:
        p, q = a + d * k, a + d * min(k + dash, L)
        F.append(tuple(len(V) + i for i in range(4)))
        V += [(u[0], y, u[1]) for u in (p - s, q - s, q + s, p + s)]
        k += dash + gap
    return np.array(V, float), F


# ---------------------------------------------------------------- light gone astray


def astray(at=(0.0, 0.0), r0=0.5, r1=6.0, a0=0.0, a1=360.0, n=15, w=0.5, seed=0.37, y=Y - 0.05):
    """Light thrown every way from a fault: n thin wedges round `at` between the angles a0 and a1 (degrees from +x), no two alike."""
    V, F = [], []
    for k in range(n):
        u = (k + 0.5) / n
        j = (seed + k * GOLD) % 1.0
        q = math.radians(a0 + (a1 - a0) * (u + (j - 0.5) * 0.55 / n))
        long = r0 + (r1 - r0) * (0.45 + 0.55 * ((seed * 2 + k * GOLD * 1.7) % 1.0))
        d, s = np.array([math.cos(q), math.sin(q)]), np.array([-math.sin(q), math.cos(q)])
        for i, v in enumerate(np.linspace(0, 1, 6)):
            p = np.asarray(at) + d * (r0 + (long - r0) * v)
            V += [(*(p + s * w * (0.10 + 0.24 * v) * c_), 0) for c_ in (-1, 0, 1)]
        m = len(V) - 18
        F += [(m + 3 * i + c_, m + 3 * i + c_ + 1, m + 3 * i + c_ + 4, m + 3 * i + c_ + 3) for i in range(5) for c_ in range(2)]
    V = np.array(V)[:, [0, 2, 1]]
    return V + (0, y, 0), F


def astray_said(n=15):
    return dict(share=np.tile(np.repeat(np.linspace(0, 1, 6), 3), n), across=np.tile((-1, 0, 1), 6 * n), mm=np.tile(np.repeat(np.linspace(0, 1, 6), 3), n))


def gap_light(shift=0.9, half=17.0, n=60):
    """The air between the block and the glass where the light is lost: share runs from left to right."""
    z0, z1 = G.WINDOW + shift + 0.015, G.INNER - 0.015
    if z1 < z0 + 0.01:
        z1 = z0 + 0.01
    return grid(np.array([[(x, Y - 0.02, z0 + (z1 - z0) * v) for v in np.linspace(0, 1, 5)] for x in np.linspace(-half, half, n)]))


def gap_said(half=17.0, n=60):
    return dict(share=np.repeat(np.linspace(0, 1, n), 5), across=np.tile(np.linspace(-1, 1, 5), n), mm=np.repeat(np.linspace(-half, half, n), 5))


# ---------------------------------------------------------------- the sun

SUN_IN = math.degrees(math.asin(math.sin(math.radians(60.0)) / G.N_GLASS))  # how the sun's light goes on in the glass when it comes at 60 degrees: 34.9
SUN_GEL, SUN_LENS = G.snell(SUN_IN, G.N_GLASS, G.N_GEL), G.snell(SUN_IN, G.N_GLASS, G.N_LENS)


@functools.lru_cache(maxsize=1)
def sun_way():
    """The sun's way from the sky to the detector's crystal, worked back from the detector's lens: (x, z) points, and half its width at each."""
    lens, die = G.flip(G.LENS_AT), G.flip(G.LANDS)
    t = lambda q: math.tan(math.radians(q))  # noqa: E731
    at_block = lens + np.array([-(G.WINDOW - lens[1]) * t(SUN_LENS), G.WINDOW - lens[1]])
    at_pad = at_block + np.array([-G.PAD_T * t(SUN_GEL), G.PAD_T])
    at_glass = at_pad + np.array([-G.GLASS_T * t(SUN_IN), G.GLASS_T])
    sky = at_glass + 44.0 * np.array([-math.sin(math.radians(60.0)), math.cos(math.radians(60.0))])
    return np.array([sky, at_glass, at_pad, at_block, lens, die]), np.array([5.2, 3.4, 3.1, 2.9, 2.0, 0.85])


def _sun_at(s, v):
    """(place, direction) at mm s along the sun's way, v (-1..1) across it."""
    P, W = sun_way()
    L = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    k = np.clip(np.searchsorted(L, s, side="right") - 1, 0, len(P) - 2)
    f = (s - L[k]) / (L[k + 1] - L[k])
    p = P[k] + (P[k + 1] - P[k]) * f[:, None]
    p[:, 0] += v * (W[k] + (W[k + 1] - W[k]) * f)
    d = (P[k + 1] - P[k]) / np.linalg.norm(P[k + 1] - P[k], axis=1)[:, None]
    return p, d


SUN_LONG = float(np.linalg.norm(np.diff(sun_way()[0], axis=0), axis=1).sum())
PHOTONS = 200
SPREAD = (0.7548776662466927, 0.5698402909980532)  # the plane's own golden ratio: any first n of the dots lie evenly, and never in rows


def photon_places(phase=0.0):
    """How far down the sun's way each dot is, 0..1: `phase` carries all of them on, and round."""
    return (0.5 + np.arange(PHOTONS) * SPREAD[0] + phase) % 1.0


def photons(phase=0.0, r=0.45, many=PHOTONS, long=1.45):
    """The sun's light as `many` dots that fall down its way, each a little blob drawn out along its flight."""
    k = np.arange(PHOTONS)
    v = 2 * ((0.5 + k * SPREAD[1]) % 1.0) - 1
    p, d = _sun_at(photon_places(phase) * SUN_LONG, 0.94 * v)
    side = np.column_stack([-d[:, 1], d[:, 0]])
    r = np.where(k < many, r, 0.0)[:, None] * (0.80 + 0.40 * ((k * GOLD) % 1.0))[:, None]
    V = np.stack([p + d * r * long * a + side * r * b for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 1).reshape(-1, 2)
    return np.column_stack([V[:, 0], np.full(len(V), Y - 0.05) - np.repeat(k, 4) * 0.0004, V[:, 1]]), [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in k]


def photons_said():
    """(u, v) inside each dot."""
    return dict(share=np.tile((-1.0, 1.0, 1.0, -1.0), PHOTONS), across=np.tile((-1.0, -1.0, 1.0, 1.0), PHOTONS), mm=np.repeat((np.arange(PHOTONS) * GOLD) % 1.0, 4))


def sun_shaft(n=70):
    """The same way as one soft shaft of light."""
    s = np.linspace(0, SUN_LONG, n)
    rows = [_sun_at(s, np.full(n, v))[0] for v in np.linspace(-1, 1, 9)]
    V = np.stack([np.column_stack([r[:, 0], np.full(n, Y - 0.01), r[:, 1]]) for r in rows], 1)
    return grid(V)


def shaft_said(n=70):
    return dict(share=np.repeat(np.linspace(0, 1, n), 9), across=np.tile(np.linspace(-1, 1, 9), n), mm=np.repeat(np.linspace(0, SUN_LONG, n), 9))


# ---------------------------------------------------------------- the strip chart, the ten beads, the sign (their faces look at -y)

SCREEN = (20.0, 20.0)  # the strip chart's picture, mm
CASE = (24.0, 24.4)
COLUMNS = 121


def _plate(w, h, y0, y1, r, c, n=8):
    """A block w x h with round corners between y0 (toward the lens) and y1, its front edge broken by c."""
    P = cut.rounded(np.array([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], float), r, n=n)
    small = cut.shifted(P, c)
    rows = [(small, y0), (P, y0 + c), (P, y1 - 0.3 * c), (cut.shifted(P, 0.3 * c), y1)]
    V = np.concatenate([np.column_stack([Q[:, 0], np.full(len(Q), y), Q[:, 1]]) for Q, y in rows])
    m = len(P)
    F = [(k * m + i, k * m + (i + 1) % m, (k + 1) * m + (i + 1) % m, (k + 1) * m + i) for k in range(3) for i in range(m)]
    return V, F + [tuple(range(m))[::-1], tuple(3 * m + i for i in range(m))]


def _frame(w, h, W, H, y0, y1, r):
    """A frame round an opening w x h, W x H outside."""
    inner = cut.rounded(np.array([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], float), r, n=8)
    outer = cut.rounded(np.array([(-W / 2, -H / 2), (W / 2, -H / 2), (W / 2, H / 2), (-W / 2, H / 2)], float), r + 1.2, n=8)
    loops = [(inner, y1), (inner, y0 + 0.25), (cut.shifted(inner, -0.25), y0), (cut.shifted(outer, 0.35), y0), (outer, y0 + 0.35), (outer, y1)]
    V = np.concatenate([np.column_stack([Q[:, 0], np.full(len(Q), y), Q[:, 1]]) for Q, y in loops])
    m = len(inner)
    return V, [(k * m + i, k * m + (i + 1) % m, ((k + 1) % 6) * m + (i + 1) % m, ((k + 1) % 6) * m + i) for k in range(6) for i in range(m)]


def scope_case():
    """The chart's case: a shallow black box with a metal frame round its picture, four screws. Slots: 0 case, 1 frame, 2 screws."""
    out = [(*_plate(*CASE, 0.0, 4.4, 2.2, 0.5), 0), (*_frame(SCREEN[0] + 0.5, SCREEN[1] + 0.5, SCREEN[0] + 2.3, SCREEN[1] + 2.3, -0.55, 0.02, 0.9), 1)]
    for x in (-CASE[0] / 2 + 0.92, CASE[0] / 2 - 0.92):
        for z in (-CASE[1] / 2 + 0.92, CASE[1] / 2 - 0.92):
            head = lathe([(0.0, 0.34), (0.34, 0.34), (0.34, 0.50), (0.52, 0.48), (0.62, 0.30), (0.62, -0.05), (0.0, -0.05)], 20)
            out.append((*moved(head, (x, 0.0, z), np.array([(1, 0, 0), (0, 0, -1), (0, 1, 0)], float)), 2))
    return G.with_slots(out)


def scope_face():
    """The dark picture with its faint rule: thin lines, no numbers. Slots: 0 dark, 1 rule."""
    w, h = SCREEN
    out = [(*prism([(-w / 2 - 0.24, -h / 2 - 0.24), (w / 2 + 0.24, -h / 2 - 0.24), (w / 2 + 0.24, h / 2 + 0.24), (-w / 2 - 0.24, h / 2 + 0.24)], -0.10, 0.02), 0)]
    V, F, _ = out[0]
    out[0] = (np.asarray(V)[:, [0, 2, 1]], F, 0)
    flat = lambda x0, x1, z0, z1: (np.array([(x0, -0.115, z0), (x1, -0.115, z0), (x1, -0.115, z1), (x0, -0.115, z1)], float), [(0, 1, 2, 3)], 1)  # noqa: E731
    for k in range(1, 8):
        x = -w / 2 + w * k / 8
        out.append(flat(x - 0.025, x + 0.025, -h / 2, h / 2))
    for k in range(1, 5):
        z = -h / 2 + h * k / 5
        out.append(flat(-w / 2, w / 2, z - 0.025, z + 0.025))
    return G.with_slots(out)


LOW, TALL = -8.4, 15.6  # the chart's base line, and how far up a full signal stands


def trace(*values):
    """The chart's line: its height (0..1) at COLUMNS places from left to right. The mesh is a strip of even width along it."""
    x = np.linspace(-SCREEN[0] / 2 + 0.2, SCREEN[0] / 2 - 0.2, COLUMNS)
    P = np.column_stack([x, LOW + TALL * np.asarray(values, float)])
    n = cut.aside(P, False)
    rows = [[(*(p + q * w), 0) for w in (-0.52, -0.2, 0.2, 0.52)] for p, q in zip(P, n)]
    return grid(np.array(rows)[:, :, [0, 2, 1]] + (0, -0.16, 0))


def trace_said():
    return dict(share=np.repeat(np.linspace(0, 1, COLUMNS), 4), across=np.tile((-1, -0.385, 0.385, 1), COLUMNS), mm=np.repeat(np.linspace(0, SCREEN[0], COLUMNS), 4))


def wash(*values):
    """What lies under the sun's level on the chart: a sheet from the base line up to it."""
    x = np.linspace(-SCREEN[0] / 2 + 0.2, SCREEN[0] / 2 - 0.2, 41)
    top = LOW + TALL * np.interp(np.linspace(0, 1, 41), np.linspace(0, 1, len(values)), values)
    return grid(np.array([[(a, -0.13, LOW + (b - LOW) * v) for v in np.linspace(0, 1, 6)] for a, b in zip(x, top)]))


def wash_said():
    return dict(share=np.repeat(np.linspace(0, 1, 41), 6), across=np.tile(np.linspace(-1, 1, 6), 41), mm=np.repeat(np.linspace(0, SCREEN[0], 41), 6))


GATES = 5


def gates(w=1.7, *at):
    """The windows in time in which the chip listens: frames on the chart, each round its place (share of the width; off the chart: none)."""
    V, F = [], []
    z0, z1, t = LOW - 0.5, LOW + TALL + 1.0, 0.13
    for u in (*at, *([-1.0] * GATES))[:GATES]:
        x = -SCREEN[0] / 2 + SCREEN[0] * u
        on = 0.03 < u < 0.97
        k = w if on else 1e-4
        m = len(V)
        for a, b, c, d in ((-k, -k + t, z0, z1), (k - t, k, z0, z1), (-k, k, z1 - t, z1), (-k, k, z0, z0 + t), (-k, k, z0, z1)):
            s = -0.185 if (a, b) != (-k, k) or d - c < 1 else -0.12
            V += [(x + a, s, c if on else z0), (x + b, s, c if on else z0), (x + b, s, d if on else z0), (x + a, s, d if on else z0)]
        F += [tuple(m + 4 * i + j for j in range(4)) for i in range(5)]
    return np.array(V, float), F, ([0] * 4 + [1]) * GATES


PITCH, BEAD = 3.15, 1.24
BAR = (10 * PITCH + 2.0, 6.0)


def counter_bar():
    """A dark bar with ten sockets. Slots: 0 bar, 1 rims."""
    out = [(*_plate(*BAR, 0.0, 3.0, 1.6, 0.35), 0)]
    for k in range(10):
        rim = lathe([(BEAD + 0.02, -0.02), (BEAD + 0.02, 0.26), (BEAD + 0.24, 0.26), (BEAD + 0.30, 0.16), (BEAD + 0.30, -0.02)], 32)
        out.append((*moved(rim, ((k - 4.5) * PITCH, 0.0, 0.0), np.array([(1, 0, 0), (0, 0, -1), (0, 1, 0)], float)), 1))
    return G.with_slots(out)


def counter_beads():
    """Ten beads in them: nine for the sun's photons, the last for the lamp's. Slots: 0 sun, 1 lamp."""
    out = []
    dome = [(0.0, -0.01)] + [(BEAD * math.sin(q), 0.02 + 0.80 * BEAD * math.cos(q)) for q in np.linspace(math.pi / 2, 0, 9)]
    for k in range(10):
        out.append((*moved(lathe(dome, 28), ((k - 4.5) * PITCH, 0.0, 0.0), np.array([(1, 0, 0), (0, 0, -1), (0, 1, 0)], float)), int(k == 9)))
    return G.with_slots(out)


def beads_said():
    n = len(counter_beads()[0]) // 10
    return dict(share=np.repeat(np.arange(10.0), n), across=np.zeros(10 * n), mm=np.zeros(10 * n))


def sign_plate():
    """A round enamel sign: a white disc in a dark rim, a camera in black on it. Slots: 0 white, 1 rim, 2 black."""
    R_ = np.array([(1, 0, 0), (0, 0, -1), (0, 1, 0)], float)
    out = [(*moved(lathe([(0.0, 0.0), (8.55, 0.0), (8.55, -0.9), (0.0, -0.9)], 72), (0, 0, 0), R_), 0), (*moved(lathe([(8.5, -1.3), (8.5, 0.22), (8.75, 0.40), (9.3, 0.40), (9.55, 0.16), (9.55, -1.3)], 72), (0, 0, 0), R_), 1)]
    flat = lambda P, y=-0.05: (lambda m: (np.asarray(m[0])[:, [0, 2, 1]] + (0, y, 0), m[1]))(prism(P, -0.06, 0.06))  # noqa: E731
    body = cut.rounded(np.array([(-5.3, -3.4), (5.3, -3.4), (5.3, 2.5), (2.9, 2.5), (2.0, 4.0), (-2.0, 4.0), (-2.9, 2.5), (-5.3, 2.5)], float), 0.55, n=5)
    out.append((*flat(body), 2))
    ring_ = [(2.35 * math.cos(q), -0.55 + 2.35 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 48, endpoint=False)]
    hole = [(1.35 * math.cos(q), -0.55 + 1.35 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 40, endpoint=False)]
    out += [(*flat(ring_, -0.10), 0), (*flat([(1.95 * math.cos(q), -0.55 + 1.95 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 48, endpoint=False)], -0.15), 2), (*flat(hole, -0.20), 0), (*flat([(0.85 * math.cos(q), -0.55 + 0.85 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 32, endpoint=False)], -0.25), 2)]
    out.append((*flat([(3.5, 1.1), (4.5, 1.1), (4.5, 1.9), (3.5, 1.9)], -0.10), 0))
    return G.with_slots(out)


def sign_slash(drawn=1.0):
    """The red ring and the bar across the camera: the bar runs from the upper left as far as it is drawn (paint, no light)."""
    R_ = np.array([(1, 0, 0), (0, 0, -1), (0, 1, 0)], float)
    out = [moved(ring([(7.2, 0.02), (7.2, 0.36), (8.3, 0.36), (8.3, 0.02)], 72), (0, 0, 0), R_)]
    L = 7.35
    a, b = np.array([-L, L]) / math.sqrt(2), np.array([L, -L]) / math.sqrt(2)
    e = a + (b - a) * max(drawn, 0.02)
    s = np.array([1.0, 1.0]) / math.sqrt(2) * 0.58
    V = [(p[0], y, p[1]) for y in (-0.44, -0.34) for p in (a - s, a + s, e + s, e - s)]
    out.append((np.array(V), [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]))
    return join(*out)


def arm():
    """A round arm 1 mm long in x, to be stretched: 0.8 mm thick."""
    return sweep([(0.0, 0.0, 0.0), (1.0, 0.0, 0.0)], 0.8, 20)


def post():
    """A post 1 mm high, to be stretched."""
    return lathe([(0.0, 0.0), (1.1, 0.0), (1.1, 1.0), (0.0, 1.0)], 28)


def foot():
    return lathe([(0.0, 0.0), (8.0, 0.0), (8.0, 1.2), (7.2, 1.9), (1.9, 2.4), (1.9, 4.2), (1.11, 4.2), (1.11, 1.0), (0.0, 1.0)], 44)


# ---------------------------------------------------------------- bubbles pressed out of the gel

BUBBLES = ((-13.2, -5.95, 0.62), (-9.3, -6.45, 0.95), (-5.4, -6.05, 0.74), (-1.3, -6.35, 1.02), (3.1, -6.00, 0.66), (7.0, -6.45, 0.90), (11.4, -6.10, 0.70))  # (x, z, radius): where air sits in the gel before it is pressed


def bubbles(out=0.0):
    """The air in the gel: with `out` 0..1 every bubble is flattened and driven to the nearer side, and is gone at the pad's end (never beyond it: there
    is no gel there for it to be a bubble in)."""
    V, F = [], []
    for k, (x, z, r) in enumerate(BUBBLES):
        s = 1 if x > 0 else -1
        own = max(0.0, min(1.0, out * 1.45 - 0.45 * (1 - abs(x) / 15.0)))  # (those near an end go first)
        u = own * own * (3 - 2 * own)
        gone = max(0.0, min(1.0, (u - 0.86) / 0.14))
        v, f = G.blister(max(r * (1 - gone), 1e-3), 0.62 - 0.20 * u)
        F += [tuple(i + len(V) * len(v) for i in q) for q in f]
        V.append(v * (1 + 0.5 * u, 1, 1) + (x + (s * (G.PAD_X - 0.3 - 1.5 * r * (1 - gone)) - x) * u, 0.0, z))  # (0.3: inside its rounded edge)
    return np.concatenate(V), F


# ---------------------------------------------------------------- everything on the bench by its name

DROPS = {"Drop 1": (0.0, 2.4, 1.90), "Drop 2": (-4.75, 1.95, 1.50), "Drop 3": (4.60, 1.75, 1.36)}  # (x, radius, height): the first stands where the light lands
SHOWN_DROP = (4.1, 3.3, 2.55)  # the one on the wet side of the angles' picture
BUBBLE = (-6.40, -6.20, 1.95, 0.56)  # (x, z, radius, how flat): the trapped one, in the light's way
NEAR_ARC = 4.55  # mm: the radius of the 45 degrees drawn inside the glass
DIAGRAM = (-3.95, 4.1, 4.35)  # x where the light lands on the dry and on the wet side; the sectors' radius


def _dashed_normal(x, z0=-12.5, z1=-0.1, **kw):
    return dashes((x, z0), (x, z1), **kw)


RAY = 5.5  # mm drawn of each ray in the glass (longer, and the two sides' rays would cross between them)


@functools.lru_cache(maxsize=1)
def ray_lines() -> dict:
    """The angles' picture: on each side a ray that comes in at 45 degrees, the one that goes back, and on the wet side the one that gets out through
    the drop, bent at the glass and once more where the water ends."""
    d, w, _ = DIAGRAM
    u, n = np.array([1.0, 1.0]) / math.sqrt(2), np.linspace(0, 1, 12)[:, None]
    out = {}
    for side, x in (("dry", d), ("wet", w)):
        o = np.array([x, 0.0])
        out[f"Ray {side} in"] = o - u * RAY * (1 - n)
        out[f"Ray {side} back"] = o + u * (1, -1) * RAY * n
    way = leak_rays(w, *SHOWN_DROP[1:])[COLS // 2]
    out["Ray wet out"] = np.concatenate([way[:7], way[6] + (way[-1] - way[6]) / LEAK_AIR * 3.6 * np.linspace(0, 1, 7)[1:, None]])
    return out


def _rays():
    return {n: ray(P, y=Y - 0.03 - 0.004 * k) for k, (n, P) in enumerate(ray_lines().items())}


@functools.lru_cache(maxsize=1)
def parts() -> dict:
    """{object: (mesh with slots, part, materials)}, in the cutaway's millimetres, every one in its own frame (rain_sensor_sim poses it)."""
    plain = lambda m: m if len(m) == 3 else (np.asarray(m[0], float), m[1], [0] * len(m[1]))  # noqa: E731
    black, body = ("housing", "housing cut"), ("lens clear", "lens cut")
    P = {
        "Glass": (G.glass(), "glass", ("glass clear", "glass cut")),
        "Pad": (G.pad(), "pad", ("gel", "gel cut")), "Lenses": (G.lens_block(), "lenses", body),
        "Lamp": (G.lamp(), "lamp", ("resin", "resin cut", "bright steel", "crystal")), "Detector": (G.detector(), "detector", ("can steel", "can cut", "gold", "window", "silicon", "silicon rim")),
        "Cradles": (G.cradles(), "cradles", black), "Board": (G.board(), "board", ("lacquer", "board cut", "solder", "package", "ceramic")), "Chip": (G.chip(), "chip", ("package", "solder")),
        "Case": (G.case(), "case", black), "Near case": (G.near_case(), "near_case", ("housing sweep", "housing cut sweep")), "Board screws": (G.screws(), "screws", ("zinc",)),
        "Feet": (G.feet(), "feet", (*black, "tape")), "Spring left": (G.spring(-1, 0.0), "springs", ("spring steel",)), "Spring right": (G.spring(1, 0.0), "springs", ("spring steel",)), "Spring screws": (G.spring_screws(), "spring_screws", ("zinc",)),
        "Glass stand": (G.glass_stand(), "stand", ("stand paint", "stand rubber")), "Sensor post": (G.sensor_post(), "post", ("post steel",)), "Post sleeve": (G.sleeve(), "sleeve", ("stand paint",)),
        "Bench": (G.floor(), "bench", ("bench top",)), "Backdrop": (G.backdrop(), "scenery", ("backdrop",)),
        **{n: (G.drop(0.0, a, h), "drops", ("water", "water cut")) for n, (_, a, h) in DROPS.items()}, "Shown drop": (G.drop(0.0, *SHOWN_DROP[1:]), "drops", ("water", "water cut")),
        "Bubble": (G.blister(1.0, BUBBLE[3]), "bubble", ("air",)), "Bubbles": (bubbles(0.0), "bubble", ("air",)),
        # the instruments
        "Chart case": (scope_case(), "chart", ("dial case", "dial rim", "zinc")), "Chart face": (scope_face(), "chart", ("dial black", "dial rule")), "Counter bar": (counter_bar(), "counter", ("dial case", "dial rim")),
        "Counter beads": (counter_beads(), "counter", ("glow sun bead", "glow lamp bead")), "Sign plate": (sign_plate(), "sign", ("enamel", "dial case", "sign black")), "Sign slash": (sign_slash(1.0), "sign", ("sign red",)),
        **{f"{n} {k}": (m, f"{n.lower()}_hold", ("post steel" if k != "foot" else "stand paint",)) for n in ("Chart", "Counter", "Sign") for k, m in (("arm", arm()), ("post", post()), ("foot", foot()))},
        # the marks: what the light does
        **{n: (beam(n), "graphic", ("glow beam",)) for n in PIECES}, "Packets": (packets(-1.0, -1.0, -1.0, -1.0), "graphic", ("glow pulse",)), "Leak": (leak(0.0, *DROPS["Drop 1"][1:]), "graphic", ("glow leak",)),
        "Landing": (spot(1.55), "graphic", ("glow spot",)), "Landing far": (spot(1.5, tuple(G.flip(G.LANDS)), 1.0), "graphic", ("glow spot",)),
        "Normal": (_dashed_normal(0.0), "graphic", ("mark pale",)), "Angle": (arc(), "graphic", ("glow arc",)), "Normal near": (_dashed_normal(0.0, -4.95, -0.05, w=0.028, dash=0.36, gap=0.24), "graphic", ("mark pale",)), "Angle near": (fan(0.0, NEAR_ARC, G.AT_45), "graphic", ("glow slice", "glow edge")),
        "Straight on": (dashes((0.0, 0.0), (6.0, 6.0), w=0.035, dash=0.42, gap=0.30), "graphic", ("mark pale",)), "Turn": (arc(r=3.3, a0=-180.0 + G.AT_45, a1=-180.0 + G.IN_WATER, w=0.07), "graphic", ("glow arc",)),
        "Normal dry": (_dashed_normal(DIAGRAM[0], -4.95, -0.05, w=0.028, dash=0.36, gap=0.24), "graphic", ("mark pale",)), "Normal wet": (_dashed_normal(DIAGRAM[1], -4.95, -0.05, w=0.028, dash=0.36, gap=0.24), "graphic", ("mark pale",)),
        "Sector dry": (fan(DIAGRAM[0], DIAGRAM[2], G.DRY), "graphic", ("glow sector", "glow edge")), "Sector wet": (fan(DIAGRAM[1], DIAGRAM[2], G.DRY, was=G.DRY), "graphic", ("glow sector", "glow edge")),
        **{n: (m, "graphic", ("glow ray",)) for n, m in _rays().items()},
        "Gap light": (gap_light(), "graphic", ("glow gap",)), "Gap rays": (astray(tuple(G.UNDER), 0.3, 6.6, 182.0, 358.0, 15, 0.46, 0.21), "graphic", ("glow astray",)),
        "Bubble light": (spot(3.0, (0.0, 0.0), 0.62), "graphic", ("glow fault",)), "Bubble rays": (astray((0.0, 0.0), 1.6, 6.6, 0.0, 360.0, 21, 0.42, 0.37), "graphic", ("glow astray",)),
        "Photons": (photons(), "graphic", ("glow photon",)), "Sun shaft": (sun_shaft(), "graphic", ("glow shaft",)),
        "Chart line": (trace(*([0.0] * COLUMNS)), "graphic", ("glow trace",)), "Chart wash": (wash(0.0, 0.0), "graphic", ("glow wash",)), "Chart windows": (gates(1.0), "graphic", ("glow window", "glow window pane")),
    }
    return {k: (plain(m), part, mats) for k, (m, part, mats) in P.items()}


def said(name):
    """{number: its value at every point} that a mark's material reads; None for a thing."""
    if name in PIECES:
        return _said(_piece(name, 0.0, True))
    n = len(parts()[name][0][0])
    flat = lambda v: np.full(n, float(v))  # noqa: E731
    table = {"Leak": leak_said, "Landing": spot_said, "Landing far": spot_said, "Bubble light": spot_said, "Angle": arc_said, "Turn": arc_said, "Gap light": gap_said, "Gap rays": lambda: astray_said(15), "Bubble rays": lambda: astray_said(21),
             "Photons": photons_said, "Sun shaft": shaft_said, "Chart line": trace_said, "Chart wash": wash_said, "Counter beads": beads_said, "Packets": lambda: dict(share=np.tile(np.repeat(np.linspace(-1, 1, 15), 7), PACKETS), across=np.tile(np.tile(np.linspace(-1, 1, 7), 15), PACKETS), mm=flat(0))}
    if name in table:
        return table[name]()
    if name.startswith("Ray "):
        return ray_said(ray_lines()[name], name.endswith(" in"))
    return None


@functools.lru_cache(maxsize=None)
def verts(name) -> np.ndarray:
    return np.asarray(parts()[name][0][0], float)
