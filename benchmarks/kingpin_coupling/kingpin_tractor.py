"""EP.75. The tractor's meshes as numpy arrays, carried over from EP.74's day cab (same shapes, its own tank left behind). No Blender.

Tractor frame: x across (+ right), y forward, z up from the road."""

from __future__ import annotations

import functools
import math

import numpy as np

from . import kingpin_geom as K
from .kingpin_geom import (AXLE_Z, BOGIE_YS, DRIVE_YS, INNER_X, KP, OUTER_X, STEER_X, STEER_Y, TYRE_R, TYRE_W, bend, bolt, box, merged, mirrored, prism, tube, turned)


def channel(x, y0, y1, z0, z1, t=0.010, w=0.075, s=1):
    """A C-section rail lying along y, its flanges toward s."""
    return prism([(x, z0), (x + s * w, z0), (x + s * w, z0 + t), (x + s * t, z0 + t), (x + s * t, z1 - t), (x + s * w, z1 - t), (x + s * w, z1), (x, z1)], 1, y0, y1)




def tyre():
    """11R22.5 about its own axle (x), five ribs with stepped grooves, shoulder lugs and sidewall rings."""
    h = TYRE_W / 2
    side = [(-0.100, 0.292), (-0.112, 0.300), (-0.118, 0.318), (-0.128, 0.345), (-0.1365, 0.385), (-h, 0.415), (-0.1362, 0.421), (-0.1366, 0.427), (-0.133, 0.455), (-0.1285, 0.476), (-0.1262, 0.480), (-0.120, 0.4985), (-0.112, 0.5100)]
    xs = np.linspace(-0.106, 0.106, 54)
    tread = [(x, TYRE_R - 0.007 * abs(x / 0.106) ** 2.6) for x in xs]
    prof = side + tread + [(-x, r) for x, r in side[::-1]]
    N = 216
    phi = np.linspace(0, 2 * math.pi, N, endpoint=False)
    R = np.array([[r] * N for _, r in prof])
    X = np.array([[x] * N for x, _ in prof])
    x0 = X[:, 0]
    k = np.arange(N)
    zig = 0.0012 * np.where((k // 3) % 2, 1, -1)
    for g in (-0.066, -0.023, 0.023, 0.066):
        for i in np.where(np.abs(x0 - g) < 0.0062)[0]:
            R[i] -= np.where(np.abs(x0[i] + zig - g) < 0.0062, 0.0155, 0.002)
    shoulder = (np.abs(x0) > 0.074) & (R[:, 0] > 0.497)
    R[np.ix_(shoulder, k % 6 == 0)] -= 0.0115
    ribs = (np.abs(x0) < 0.074) & (R[:, 0] > 0.512)
    R[np.ix_(ribs, k % 4 == 0)] -= 0.0026
    P = np.stack([X, R * np.cos(phi), R * np.sin(phi)], -1).reshape(-1, 3)
    m = len(prof)
    F = [(i * N + j, i * N + (j + 1) % N, (i + 1) * N + (j + 1) % N, (i + 1) * N + j) for i in range(m - 1) for j in range(N)]
    # inside, off the rim's seats
    I = turned([(0.292, 0.100), (0.292, -0.100)], N, axis=0)
    return merged((P, F), (I[0], I[1][:N]))


@functools.lru_cache(maxsize=None)
def rim(dual=False):
    """A polished aluminium disc wheel: seats, drop centre, ten hand holes, a deep hub face; the outer dual is dished inward."""
    d = -0.112 if dual else 0.088  # where the disc sits: a dual's face is deep, a steer wheel's stands out
    n = 160
    phi = np.linspace(0, 2 * math.pi, n, endpoint=False)
    out = [turned([(0.2918, -0.1295), (0.3080, -0.1320), (0.3080, -0.1375), (0.2840, -0.1370), (0.2790, -0.1100), (0.2620, -0.0700), (0.2620, 0.0700), (0.2790, 0.1100),
                   (0.2840, 0.1370), (0.3080, 0.1375), (0.3080, 0.1320), (0.2918, 0.1295), (0.2915, 0.1010), (0.2750, 0.0700), (0.2750, -0.0700), (0.2915, -0.1010)][::-1], n, axis=0, closed=True)]
    q = [(0.2640, 0.000), (0.240, 0.012), (0.222, 0.020), (0.205, 0.022), (0.190, 0.021), (0.172, 0.016), (0.150, 0.004), (0.110, 0.0), (0.0865, 0.0)]
    V, F = [], []
    fine = []
    for r0, r1, a0, a1 in ((x[0], y[0], x[1], y[1]) for x, y in zip(q, q[1:])):
        fine += [(r0 + (r1 - r0) * t, a0 + (a1 - a0) * t) for t in (0, 0.5)]
    fine.append(q[-1])
    for off in (0.010, -0.010):
        for r, a in fine:
            V.append(np.stack([np.full(n, d + a + off), r * np.cos(phi), r * np.sin(phi)], 1))
    m = len(fine)
    hole = lambda r, a: math.hypot((r - 0.206), 0.206 * (((a * 10 / (2 * math.pi)) % 1) - 0.5) * 2 * math.pi / 10) < 0.0275
    solid = np.array([[not hole((fine[i][0] + fine[i + 1][0]) / 2, phi[k] + math.pi / n) for k in range(n)] for i in range(m - 1)])
    for i in range(m - 1):
        for k in range(n):
            if solid[i, k]:
                a, b = i * n + k, i * n + (k + 1) % n
                F += [(a, a + n, b + n, b), (m * n + a, m * n + b, m * n + b + n, m * n + a + n)]
                for ii, kk, e in ((i - 1, k, (a, b)), (i + 1, k, (b + n, a + n)), (i, (k - 1) % n, (a + n, a)), (i, (k + 1) % n, (b, b + n))):
                    if not (0 <= ii < m - 1) or not solid[ii, kk]:
                        F.append((e[0], e[1], e[1] + m * n, e[0] + m * n))
    out.append((np.concatenate(V), F))
    f = d + 0.010
    out.append(turned([(0.1300, d - 0.0105), (0.1300, d - 0.06), (0.080, d - 0.06)], 48, axis=0) if not dual else turned([(0.0868, d - 0.012), (0.0868, d - 0.05)], 48, axis=0))
    cap = 0.055 if not dual else 0.125
    out.append(turned([(0.0868, d - 0.012), (0.0868, f + 0.012), (0.082, f + 0.020), (0.074, f + cap), (0.060, f + cap + 0.012), (0.0, f + cap + 0.016)], 48, axis=0))
    return merged(*out)


def lug_nuts(dual=False):
    d = (-0.112 if dual else 0.088) + 0.010
    out = []
    for a in np.arange(10) * math.pi / 5:
        c = (0.0, 0.1425 * math.cos(a), 0.1425 * math.sin(a))
        out += [turned([(0.0215, d + 0.002), (0.0215, d + 0.007), (0.0165, d + 0.008)], 18, c, 0), turned([(0.0105, d + 0.020), (0.0105, d + 0.046), (0.008, d + 0.048)], 12, c, 0)]
        V, F = bolt((d + 0.006, c[1], c[2]), 0.0165, 0.026, 0)
        out.append((V, F))
    return merged(*out)


def drum():
    """The cast brake drum behind a wheel, ribbed."""
    prof = [(0.080, 0.02), (0.205, 0.02), (0.215, 0.0), (0.215, -0.02), (0.222, -0.022), (0.222, -0.035), (0.215, -0.037), (0.215, -0.09), (0.222, -0.092), (0.222, -0.105), (0.215, -0.107), (0.215, -0.16), (0.200, -0.16), (0.200, -0.02), (0.080, -0.01)]
    return turned(prof, 64, axis=0, closed=True)


# {wheel: its hub in its own vehicle's frame, the side it faces, whether it is a dual}
WHEELS, VAN_WHEELS = {}, {}
for _s, _n in ((-1, "left"), (1, "right")):
    WHEELS[f"steer {_n}"] = ((_s * STEER_X, STEER_Y, AXLE_Z), _s, False)
    for _i, _y in enumerate(DRIVE_YS):
        WHEELS[f"dual {_i + 1} {_n}"] = ((_s * OUTER_X, _y, AXLE_Z), _s, True)
    for _i, _y in enumerate(BOGIE_YS):
        VAN_WHEELS[f"dual {_i + 3} {_n}"] = ((_s * OUTER_X, _y, AXLE_Z - KP[2]), _s, True)


def wheel_pieces(dual):
    """{piece: mesh} of one wheel about its hub, for the right-hand side (x outward); a dual carries both tyres."""
    dx = INNER_X - OUTER_X
    if not dual:
        return {"tyre": tyre(), "rim": rim(False), "nuts": lug_nuts(False)}
    T, W = tyre(), rim(True)
    inner = (W[0] * (-1, 1, 1) + (dx, 0, 0), [f[::-1] for f in W[1]])
    keep = turned([(0.0868, -0.230), (0.0868, -0.115)], 40, axis=0)
    return {"tyre": merged(T, (T[0] + (dx, 0, 0), T[1])), "rim": merged(W, inner, keep), "nuts": lug_nuts(True)}


def dead_axles(ys, z=AXLE_Z):
    """Tandem beams, hubs, drums and spring seats at these y."""
    out = []
    for y in ys:
        out.append(tube([(-0.62, y, z), (0.62, y, z)], 0.0635, 20))
        for s in (-1, 1):
            out.append(tube([(s * 0.60, y, z), (s * (INNER_X + 0.125), y, z)], 0.044, 16))
            V, F = drum()
            out.append((V * (s, 1, 1) + (s * 0.625, y, z), F if s > 0 else [f[::-1] for f in F]))
            out.append(box((s * 0.46 - 0.05, y - 0.09, z + 0.04), (s * 0.46 + 0.05, y + 0.09, z + 0.10)))
    return merged(*out)


def air_springs(ys, top, z=AXLE_Z):
    return merged(*[turned([(0.075, z + 0.09), (0.085, z + 0.16), (0.115, z + 0.18), (0.128, z + 0.24), (0.120, z + 0.30), (0.100, z + 0.33), (0.100, top)], 32, (s * 0.46, y, 0)) for y in ys for s in (-1, 1)])


def axles():
    out = [dead_axles(DRIVE_YS)]
    for y in DRIVE_YS:
        out.append(turned([(0.0, -0.18), (0.10, -0.17), (0.185, -0.08), (0.20, 0.0), (0.185, 0.08), (0.10, 0.17), (0.0, 0.18)], 32, (0.0, y, AXLE_Z), 1))
    out += [tube([(-0.80, STEER_Y, AXLE_Z), (-0.66, STEER_Y, AXLE_Z - 0.02), (-0.45, STEER_Y, AXLE_Z - 0.11), (0.45, STEER_Y, AXLE_Z - 0.11), (0.66, STEER_Y, AXLE_Z - 0.02), (0.80, STEER_Y, AXLE_Z)], 0.050, 16)]
    for s in (-1, 1):
        V, F = drum()
        out.append((V * (s, 0.93, 0.93) + (s * (STEER_X - 0.045), STEER_Y, AXLE_Z), F if s > 0 else [f[::-1] for f in F]))
        out.append(tube([(s * 0.78, STEER_Y, AXLE_Z), (s * (STEER_X + 0.03), STEER_Y, AXLE_Z)], 0.045, 16))
        out.append(box((s * 0.46 - 0.045, STEER_Y - 0.09, AXLE_Z - 0.12), (s * 0.46 + 0.045, STEER_Y + 0.09, AXLE_Z + 0.03)))
    return merged(*out)


def springs():
    """Rolling-lobe air springs on the drive axles, leaf packs at the front; the frame's cups and hangers hold their ends."""
    out = [air_springs(DRIVE_YS, 0.93)]
    for s in (-1, 1):
        ys = np.linspace(-0.62, 0.62, 13)
        for i in range(4):
            q = 1 - 0.17 * i
            arc = [(STEER_Y + y * q, AXLE_Z + 0.028 + 0.10 * (y * q / 0.62) ** 2 - 0.013 * i + 0.02) for y in ys]
            V, F = prism(arc + [(a, b - 0.012) for a, b in arc[::-1]], 0, s * 0.46 - 0.04, s * 0.46 + 0.04)
            out.append((V, F))
    return merged(*out)


# ---------------------------------------------------------------- the frame and the cab


RAIL = (0.44, -2.62, 4.62, 0.80, 1.055)  # a frame rail's web x, its ends, its foot and top


def tractor_frame():
    out = [channel(s * 0.44, -2.62, 4.62, 0.80, 1.055, s=-s) for s in (-1, 1)]
    out += [box((-0.435, y - 0.04, 0.84), (0.435, y + 0.04, 1.01)) for y in (-2.55, -1.27, 0.35, 2.4, 4.45)]  # (ends 5 mm inside the rail web: no coplanar face to flicker against x = ±0.44)
    out += [box((s * 0.44 - 0.03, 4.50, 0.45), (s * 0.44 + 0.03, float(4.90 - 0.14 * 0.44**2.3) - 0.033, 0.85)) for s in (-1, 1)]  # the horns the bumper is bolted to
    out += [box((s * 0.46 - 0.022, STEER_Y + e - 0.03, 0.52), (s * 0.46 + 0.022, STEER_Y + e + 0.03, 0.86)) for s in (-1, 1) for e in (-0.60, 0.60)]  # spring hangers
    for y in DRIVE_YS:  # cups over the air springs
        out += [turned([(0.135, 0.79), (0.135, 0.93), (0.110, 0.945)], 32, (s * 0.46, y, 0)) for s in (-1, 1)]
    return merged(*out)


def cut_frame():
    """What stands behind the saw cut: the right-hand rail with stubs of its cross members."""
    out = [channel(0.44, -2.62, 0.62, 0.80, 1.055, s=-1)] + [box((0.0, y - 0.04, 0.84), (0.435, y + 0.04, 1.01)) for y in (-2.55, 0.35)]
    return merged(*out)


def flap_hangers():
    """Spring-steel hangers off the frame's tail and the mud flaps they carry, low enough to run in under a trailer."""
    irons = [tube(bend([(s * 0.42, -2.585, 0.93), (s * 0.70, -2.585, 0.93), (s * 1.24, -2.585, 0.90)], 0.05, 6), 0.013, 10) for s in (-1, 1)]
    return merged(*irons)


def mud_flaps(y=-2.585, z0=0.17, z1=0.905):
    out = []
    for s in (-1, 1):
        xs = np.linspace(s * 0.63, s * 1.25, 9)
        for a, b in zip(xs, xs[1:]):
            lo, hi = sorted((a, b))
            out.append(box((lo, y - 0.0285, z0), (hi + 1e-4, y - 0.0125 + 0.0012 * math.sin(9 * a), z1)))
    return merged(*out)


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def rbox(P, c, h, r):
    q = np.abs(P - np.asarray(c, float)) - (np.asarray(h, float) - r)
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r


def cab_f(P):
    """The cab as one smooth solid: a raked cabin with tumblehome, a falling bonnet, flared wings, a roof fairing, the wheel arches."""
    x, y, z = np.abs(P[..., 0]), P[..., 1], P[..., 2]
    S = np.stack([x, y, z], -1)
    cabin = rbox(S, (0, 1.72, 1.97), (1.16, 1.00, 1.05), 0.20)
    screen = (y - 2.62 + 0.11 * x**2) * 0.845 + (z - 2.06) * 0.535
    cabin = smax(cabin, screen, 0.10)
    cabin = smax(cabin, (x - 1.16) + 0.105 * np.maximum(z - 1.75, 0), 0.05)
    cabin = smax(cabin, (z - 3.00) + 0.035 * x**2 + 0.05 * (y - 1.6) ** 2, 0.10)
    t = np.clip((y - 2.3) / 2.5, 0, 1)
    half, top = 1.02 - 0.20 * t**1.6, 2.08 - 0.10 * t - 0.30 * t**2.4
    hood = np.maximum(rbox(S, (0, 3.35, 1.40), (1.2, 1.47, 1.2), 0.22), 0.80 - z)
    hood = smax(hood, x - half, 0.16)
    hood = smax(hood, (z - top) * 0.97 + 0.055 * x**2, 0.20)
    hood = smax(hood, (y - 4.80) + 0.20 * x**2 + 0.16 * (z - 1.35) ** 2, 0.14)
    f = smin(cabin, hood, 0.10)
    wing = rbox(S, (0.92, STEER_Y + 0.02, 0.88), (0.315, 0.80, 0.44), 0.24)
    wing = smax(wing, 0.62 - z, 0.03)
    f = smin(f, wing, 0.13)
    sill = rbox(S, (0.0, 2.05, 0.93), (1.10, 1.15, 0.16), 0.07)
    f = smin(f, sill, 0.05)
    lid = rbox(S, (0, 1.38, 3.02), (0.93, 0.62, 0.20), 0.18)
    lid = smax(lid, (y - 1.82) * 0.62 + (z - 2.98) * 0.78 + 0.05 * x**2, 0.12)
    f = smin(f, lid, 0.12)
    arch = np.hypot(y - STEER_Y, z - AXLE_Z) - 0.605
    f = smax(f, -np.maximum(arch, 0.66 - x), 0.022)
    return smax(f, 0.78 - z, 0.03)


def _grad(f, P, e=1e-3):
    return np.stack([(f(P + d) - f(P - d)) / (2 * e) for d in np.eye(3) * e], -1)


def rounded(pts, r):
    """Signed distance to a polygon with rounded corners, of two coordinates."""
    A = np.asarray(pts, float)
    c = A.mean(0)
    A = c + (A - c) * (1 - r / np.linalg.norm(A - c, axis=1, keepdims=True))

    def d(u, v):
        p = np.stack([np.ravel(u), np.ravel(v)], 1)
        best, sign = np.full(len(p), 1e9), np.ones(len(p))
        for a, b in zip(A, np.roll(A, -1, 0)):
            e, w = b - a, p - a
            t = np.clip((w @ e) / (e @ e), 0, 1)
            best = np.minimum(best, ((w - t[:, None] * e) ** 2).sum(1))
            up, down = (p[:, 1] >= a[1]) & (p[:, 1] < b[1]), (p[:, 1] < a[1]) & (p[:, 1] >= b[1])
            left = e[0] * w[:, 1] - e[1] * w[:, 0]
            sign = np.where((up & (left > 0)) | (down & (left < 0)), -sign, sign)
        return sign * np.sqrt(best) - r
    return d


SIDE_GLASS = rounded([(2.33, 2.06), (1.98, 2.66), (1.12, 2.70), (1.10, 2.06)], 0.05)
QUARTER = rounded([(1.02, 2.06), (1.02, 2.68), (0.86, 2.66), (0.86, 2.08)], 0.03)
SCREEN = rounded([(-0.93, 2.13), (0.93, 2.13), (0.86, 2.79), (-0.86, 2.79)], 0.07)
GRILLE = rounded([(-0.43, 0.98), (0.43, 0.98), (0.47, 1.62), (-0.47, 1.62)], 0.06)
LAMP = rounded([(0.56, 1.06), (0.93, 1.09), (1.02, 1.30), (0.60, 1.29)], 0.05)
DOOR = rounded([(2.44, 1.00), (2.44, 1.98), (2.05, 2.72), (1.06, 2.77), (1.04, 1.00)], 0.03)


def _split4(V, F):
    """Every triangle in four, its new points on the edges' middles."""
    E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    U, inv = np.unique(E, axis=0, return_inverse=True)
    a, b, c = (inv.reshape(3, -1) + len(V))
    p, q, r = F.T
    return np.concatenate([V, V[U].mean(1)]), np.concatenate([np.stack(t, 1) for t in ((p, a, c), (a, q, b), (c, b, r), (a, b, c))])


def _onto(V, h, turns):
    for _ in range(turns):
        g = _grad(cab_f, V)
        V = V - np.clip(cab_f(V)[:, None] * g / np.maximum((g * g).sum(1, keepdims=True), 1e-6), -0.6 * h, 0.6 * h)
    return V


def _normals(V):
    N = _grad(cab_f, V)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)


def _joined(*parts):
    n = np.cumsum([0] + [len(p[0]) for p in parts])
    return np.concatenate([p[0] for p in parts]), np.concatenate([p[1] + k for p, k in zip(parts, n)]), np.concatenate([p[2] for p in parts])


def _skirt(V, F, N, a, b):
    """Walls along a patch's open edge, from a to b metres off the skin."""
    E = K.rim(F, len(V))
    P, Q, n = V[E[:, 0]], V[E[:, 1]], (N[E[:, 0]] + N[E[:, 1]]) / 2
    W = np.concatenate([P + a * n, Q + a * n, Q + b * n, P + b * n])
    m, k = len(E), np.arange(len(E))
    side = np.cross(n, Q - P)
    side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-9)
    return W, np.concatenate([np.stack([k, k + m, k + 2 * m], 1), np.stack([k, k + 2 * m, k + 3 * m], 1)]), np.tile(side, (4, 1))


def _sunk(piece, d):
    """A patch let d metres into the skin, with the walls that close the step."""
    V, F = piece
    N = _normals(V)
    return _joined((V - d * N, F, N), _skirt(V, F, N, 0.0, -d))


def _strip(rest, g, half):
    """(the strip |g| < half, what is left), cut along both its edges: a strip far thinner than the mesh still comes out whole."""
    near, out = K.cut(*rest, lambda P: g(P) - half)
    core, strip = K.cut(*near, lambda P: g(P) + half)
    return strip, (np.concatenate([out[0], core[0]]), np.concatenate([out[1], core[1] + len(out[0])]))


def _bead(rest, g, w, up, lo=0.0):
    """A rounded bead w wide laid along g = 0 .. w, up metres proud, its inner edge lo metres off the skin; and what is left."""
    band, left = K.cut(*rest, lambda P: g(P) - w)
    rows = []
    for q in (0.12, 0.32, 0.5, 0.68, 0.88):
        got, band = K.cut(*band, lambda P, q=q: g(P) - q * w)
        rows.append(got)
    rows.append(band)
    V = np.concatenate([r[0] for r in rows])
    n = np.cumsum([0] + [len(r[0]) for r in rows])
    F = np.concatenate([r[1] + k for r, k in zip(rows, n)])
    t = np.clip(g(V) / w, 0, 1)
    N = _normals(V)
    h = up * np.sqrt(np.clip(1 - (2 * t - 1) ** 2, 0, 1)) + np.where(t < 0.5, lo * (1 - 2 * t), 0.0)
    e = 1e-3  # the bead's own slope, along the skin away from the opening
    G = np.stack([(g(V + d) - g(V - d)) / (2 * e) for d in np.eye(3) * e], -1)
    G -= (G * N).sum(1, keepdims=True) * N
    tilt = N + 1.6 * (2 * t - 1)[:, None] * G / np.maximum(np.linalg.norm(G, axis=1, keepdims=True), 1e-6)
    return (V + h[:, None] * N, F, tilt / np.linalg.norm(tilt, axis=1, keepdims=True)), left


GLASS_IN = 0.010  # the panes sit this far inside the skin, in their rubber
TRIM_IN = 0.045  # the thickness of a door and of the roof's lining


@functools.lru_cache(maxsize=None)
def cab():
    """{piece: (V, F, N)}: paint, glass, rubber, grille, lamp lenses and their rims, shut lines and handle pockets, all parted out of one
    smooth surface, and the cab's lining behind it."""
    h = 0.034
    lo, hi = np.array([-1.32, 0.60, 0.50]), np.array([1.32, 5.05, 3.45])
    n = np.ceil((hi - lo) / h).astype(int) + 1
    ax = [lo[i] + h * np.arange(n[i]) for i in range(3)]
    G = np.stack(np.meshgrid(*ax, indexing="ij"), -1)
    V, Q = K.nets(cab_f(G).astype(np.float64), lo, h)
    del G
    V, F = _split4(_onto(V, h, 6), np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]))
    V = _onto(V, h, 1)

    def glass(P):
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
        side = np.where(x > 0.80, np.minimum(SIDE_GLASS(y, z), QUARTER(y, z)), 1.0)
        on = np.abs((y - 2.62 + 0.11 * x**2) * 0.845 + (z - 2.06) * 0.535)
        front = np.where(on < 0.05, SCREEN(P[:, 0], z), 1.0)
        return np.minimum(side, front)

    def grille(P):
        return np.where(P[:, 1] > 4.2, GRILLE(P[:, 0], P[:, 2]), 1.0)

    def lamp(P):
        return np.where(P[:, 1] > 3.9, LAMP(np.abs(P[:, 0]), P[:, 2]), 1.0)

    def door(P):
        return np.where(np.abs(P[:, 0]) > 0.85, DOOR(P[:, 1], P[:, 2]), 1.0)

    def pocket(P):
        return np.where(np.abs(P[:, 0]) > 0.85, POCKET(P[:, 1], P[:, 2]), 1.0)

    def bonnet(P):
        return np.where((P[:, 1] > 2.45) & (P[:, 2] > 1.0), P[:, 1] - 2.83 - 0.10 * P[:, 0] ** 2, 1.0)
    out, whole = {}, (V, F)
    pane, rest = K.cut(V, F, glass)
    N = _normals(pane[0])
    out["glass"] = pane[0] - GLASS_IN * N, pane[1], N
    out["gasket"], rest = _bead(rest, glass, 0.024, 0.009, -GLASS_IN)
    back, rest = K.cut(*rest, grille)
    out["grille"] = _sunk(back, 0.030)
    lens, rest = K.cut(*rest, lamp)
    out["lamp"] = (*lens, _normals(lens[0]))
    out["bezel"], rest = _bead(rest, lamp, 0.020, 0.008)
    grip, rest = K.cut(*rest, pocket)
    lines = [_sunk(grip, 0.016)]
    for g in (door, bonnet):
        strip, rest = _strip(rest, g, 0.0045)
        lines.append(_sunk(strip, 0.014))
    out["lines"] = _joined(*lines)
    out["paint"] = (*rest, _normals(rest[0]))
    # the lining: the skin of the cabin again, a door's thickness further in, open at the panes, its reveals run out to them;
    # it stops at 1.74 m, below what any lens in the film sees over the sills
    V, F = K.cut(*whole, lambda P: np.maximum(P[:, 1] - 2.56, 1.74 - P[:, 2]))[0]
    V, F = K.cut(V, F, lambda P: 0.002 - glass(P))[0]
    N = _normals(V)
    W, E, M = _skirt(V, F, N, -GLASS_IN - 0.002, -TRIM_IN)
    out["trim"] = _joined((V - TRIM_IN * N, F[:, ::-1], -N), (W, E, M))
    return out


def side_skin(y, z):
    """How far out the cab's side stands at (y, z)."""
    x = 1.5
    for _ in range(200):
        x -= 0.8 * max(float(cab_f(np.array([[x, y, z]], float))[0]), 0.0)
    return x


def top_skin(x, y):
    """The height of the roof at (x, y)."""
    z = 3.6
    for _ in range(200):
        z -= 0.8 * max(float(cab_f(np.array([[x, y, z]], float))[0]), 0.0)
    return z


def pillow(c, half, e=0.35, n=36, m=15):
    """A box with well rounded sides (a superellipsoid)."""
    U, W = np.meshgrid(np.linspace(-math.pi, math.pi, n, endpoint=False), np.linspace(-math.pi / 2, math.pi / 2, m))
    def p(f, t):
        return np.sign(f(t)) * np.abs(f(t)) ** e
    P = np.stack([p(np.cos, W) * p(np.cos, U) * half[0], p(np.cos, W) * p(np.sin, U) * half[1], p(np.sin, W) * half[2]], -1).reshape(-1, 3) + c
    return P, [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(m - 1) for k in range(n)]


def cab_inside():
    """What shows through the glass: floor, dash and its hood, the wheel on its column, (the back wall is the lining's)."""
    out = [box((-1.04, 0.80, 1.075), (1.04, 2.52, 1.10))]
    dash = [(2.46, 1.76), (2.16, 1.76), (2.10, 1.80), (2.09, 1.93), (2.13, 1.985), (2.46, 2.005)]
    out.append(prism(dash, 0, -1.095, 1.095))  # (into the lining at both doors)
    out.append(pillow((-0.50, 2.17, 1.985), (0.27, 0.10, 0.075), 0.5))
    hub, tilt = np.array([-0.50, 1.86, 1.93]), math.radians(28)  # the wheel leans back toward the driver
    a = np.linspace(0, 2 * math.pi, 49)
    across, up = np.array([1.0, 0, 0]), np.array([0, math.sin(tilt), math.cos(tilt)])
    out.append(tube(hub + 0.225 * (np.cos(a)[:, None] * across + np.sin(a)[:, None] * up), 0.0155, 10, caps=False))
    out += [tube([hub, hub + 0.222 * (math.cos(b) * across + math.sin(b) * up)], 0.012, 8) for b in (math.radians(-90), math.radians(20), math.radians(160))]
    axis = np.cross(across, up)
    axis *= np.sign(axis[1])
    out += [tube([hub - 0.02 * axis, hub + 0.02 * axis], 0.055, 20), tube([hub, hub + 0.34 * axis], 0.030, 12)]
    return merged(*out)


def seats():
    """Two high-backed air seats on their pedestals."""
    out = []
    for x in (-0.50, 0.50):
        out += [box((x - 0.17, 1.20, 1.095), (x + 0.17, 1.62, 1.44)), pillow((x, 1.43, 1.52), (0.26, 0.27, 0.095), 0.5)]
        V, F = pillow((0, 0, 0.36), (0.25, 0.085, 0.42), 0.5)
        W, G = pillow((0, 0.012, 0.885), (0.145, 0.060, 0.115), 0.55)
        t = math.radians(9)
        for v, f in ((V, F), (W, G)):
            out.append((np.stack([v[:, 0] + x, 1.22 + v[:, 1] * math.cos(t) - v[:, 2] * math.sin(t), 1.52 + v[:, 1] * math.sin(t) + v[:, 2] * math.cos(t)], 1), f))
    return merged(*out)


HANDLE = (1.205, 1.475)  # (y, z): the doors hang on the mirrors' side, so they open at the rear edge
POCKET = rounded([(HANDLE[0] - 0.095, HANDLE[1] - 0.042), (HANDLE[0] + 0.095, HANDLE[1] - 0.042), (HANDLE[0] + 0.095, HANDLE[1] + 0.042), (HANDLE[0] - 0.095, HANDLE[1] + 0.042)], 0.03)


def door_handles():
    """A paddle over each door's pocket, held at both ends, with its lock below; two hinges on the front shut line."""
    y, z = HANDLE
    x = side_skin(y, z)
    out = [pillow((x + 0.004, y, z + 0.010), (0.011, 0.107, 0.017), 0.45), turned([(0.013, -0.004), (0.013, 0.003), (0.010, 0.0045), (0.0, 0.0045)], 24, (side_skin(y, z - 0.075), y, z - 0.075), 0)]
    for q in (1.22, 1.78):
        out.append(pillow((side_skin(2.44, q) + 0.002, 2.44, q), (0.012, 0.030, 0.042), 0.4))
    return mirrored(merged(*out))


def wipers():
    """Two parked wipers along the foot of the windscreen."""
    out = []
    for s in (-1, 1):
        xs = np.linspace(s * 0.10, s * 0.72, 15)
        z = 2.185 + 0.02 * np.abs(xs)
        out.append(tube(np.stack([xs, on_cab(xs, z) + 0.001, z], 1), 0.0075, 8))
        px, pz = s * 0.80, 2.105
        P = np.array([(px, pz), (s * 0.62, 2.150), (s * 0.41, 2.193)])
        q = np.linspace(0, 1, 9)
        x, z = np.interp(q, (0, 0.5, 1), P[:, 0]), np.interp(q, (0, 0.5, 1), P[:, 1])
        out.append(tube(np.stack([x, on_cab(x, z) + 0.011 - 0.006 * (q == 0), z], 1), 0.0065, 8))
        out.append(turned([(0.020, -0.012), (0.020, 0.014), (0.014, 0.018), (0.0, 0.018)], 20, (px, float(on_cab(px, pz)[0]), pz), 1))
    return merged(*out)


def roof_lamps():
    """Five sealed marker lamps on the roof's brow, unlit."""
    out = []
    for x in (-0.62, -0.20, 0.0, 0.20, 0.62):
        out.append(pillow((x, 1.93, top_skin(x, 1.93) + 0.008), (0.050, 0.028, 0.022), 0.6, 24, 11))
    return merged(*out)


def on_cab(x, z, y0=5.05, sink=0.0):
    """The bonnet's front at (x, z): marched in along -y."""
    x, z = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(z, float))
    y = np.full(np.broadcast(x, z).shape, y0)
    for _ in range(60):
        y = y - 0.8 * np.maximum(cab_f(np.stack([np.broadcast_to(x, y.shape), y, np.broadcast_to(z, y.shape)], -1)), 0)
    return y - sink


def grille_bars():
    """Horizontal blades standing in the grille's opening, and its surround."""
    out = []
    for z in np.linspace(1.03, 1.57, 10):
        half = 0.425 + 0.04 * (z - 0.98) / 0.64
        xs = np.linspace(-half, half, 21)
        out.append(tube(np.stack([xs, on_cab(xs, z) + 0.004, np.full(21, z)], 1), 0.0095, 8))
    a = np.array([(-0.43, 0.98), (0.43, 0.98), (0.47, 1.62), (-0.47, 1.62), (-0.43, 0.98)])
    P = bend([(x, 0, z) for x, z in a], 0.05, 6)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    t = np.linspace(0, d[-1], 90)
    x, z = np.interp(t, d, P[:, 0]), np.interp(t, d, P[:, 2])
    out.append(tube(np.stack([x, on_cab(x, z) + 0.006, z], 1), 0.016, 10))
    return merged(*out)


def bumper():
    """A deep curved steel bumper on the frame horns."""
    xs = np.linspace(-1.17, 1.17, 41)
    y = 4.90 - 0.14 * np.abs(xs) ** 2.3
    a = np.linspace(0, math.pi / 2, 7)
    face = [(-0.030 + 0.030 * math.sin(t), 0.320 - 0.030 * math.cos(t)) for t in a] + [(0.004, 0.445)] + [(-0.030 + 0.030 * math.cos(t), 0.570 + 0.030 * math.sin(t)) for t in a]
    rows = [(-0.060, 0.290)] + face + [(-0.060, 0.600), (-0.060, 0.585), (-0.030, 0.585), (-0.020, 0.570), (-0.020, 0.320), (-0.030, 0.305), (-0.060, 0.305)]
    n, m = len(xs), len(rows)
    V = np.concatenate([np.stack([xs, y + dy, np.full(n, z)], 1) for dy, z in rows])
    F = [(i * n + k, ((i + 1) % m) * n + k, ((i + 1) % m) * n + k + 1, i * n + k + 1) for i in range(m) for k in range(n - 1)] + [tuple(i * n for i in range(m))[::-1], tuple(i * n + n - 1 for i in range(m))]
    return merged((V, [f[::-1] for f in F]))


def mirrors():
    """Tall mirrors on two looped arms whose feet are bolted into the doors: below the pane, and on the door's frame above it."""
    out = []
    for (y, z), end in (((2.28, 1.925), 2.05), ((2.060, 2.620), 2.59)):
        x = side_skin(y, z) - 0.004
        out += [tube(bend([(x - 0.01, y, z), (x + 0.15, y + 0.4 * (2.36 - y), z), (1.40, 2.36, end)], 0.06), 0.0115, 12), turned([(0.022, -0.012), (0.022, 0.009), (0.017, 0.012)], 20, (x, y, z), 0)]
    out.append(tube([(1.40, 2.36, 2.04), (1.40, 2.36, 2.60)], 0.0115, 12))
    out.append(pillow((1.415, 2.395, 2.32), (0.105, 0.050, 0.235)))
    return mirrored(merged(*out))


def mirror_glass():
    V, F = prism([(1.415 + 0.088 * a, 2.32 + 0.205 * b) for a, b in ((-1, -0.92), (-0.86, -1), (0.86, -1), (1, -0.92), (1, 0.92), (0.86, 1), (-0.86, 1), (-1, 0.92))], 1, 2.3425, 2.352)
    return mirrored((V, F))



def side_tanks():
    """Polished diesel tanks slung under the doors on straps, with steps let into their fronts."""
    out = []
    for s in (-1, 1):
        x, z = s * 0.86, 0.74
        y0, y1 = 0.42, 2.02
        prof = [(0.0, y0 - 0.020), (0.15, y0 - 0.016), (0.255, y0 + 0.004), (0.275, y0 + 0.030), (0.275, y1 - 0.030), (0.255, y1 - 0.004), (0.15, y1 + 0.016), (0.0, y1 + 0.020)]
        V, F = turned(prof, 56, axis=1)
        out.append((V + (x, 0, z), F))
        for y in (0.72, 1.72):
            sec = [(0.2752, -0.025), (0.2752, 0.025), (0.281, 0.025), (0.281, -0.025)]
            V, F = turned(sec[::-1], 56, axis=1, closed=True)
            out.append((V + (x, y, z), F))
            out.append(box((min(s * 0.435, s * 0.62), y - 0.03, 0.83), (max(s * 0.435, s * 0.62), y + 0.03, 0.90)))
        out += [turned([(0.045, 0.268), (0.045, 0.300), (0.038, 0.306), (0.0, 0.308)], 24, (x + s * 0.02, 1.90, z))]
    return merged(*out)


def steps():
    out = []
    for s in (-1, 1):
        for z, x in ((0.40, 1.135), (0.70, 1.150)):
            a, b = sorted((s * (x - 0.10), s * (x + 0.055)))
            out.append(box((a, 1.02, z), (b, 1.62, z + 0.028)))
        for y in (1.06, 1.58):
            a, b = sorted((s * 1.045, s * 1.075))
            out.append(box((a, y - 0.012, 0.40), (b, y + 0.012, 0.86)))
    return merged(*out)


def exhaust():
    """One vertical stack behind the cab with a perforated-looking heat shield, a turned-out tip and its brackets."""
    x, y = 0.86, 0.46
    out = [tube(bend([(x, y, 1.035), (x, y, 3.42), (x + 0.02, y - 0.17, 3.60)], 0.14, 8), 0.0635, 26, caps=False), tube(bend([(x, y - 0.0002, 3.0), (x, y, 3.42), (x + 0.02, y - 0.168, 3.598)], 0.14, 8), 0.0600, 26, caps=False),
           turned([(0.098, 1.35), (0.104, 1.36), (0.104, 2.55), (0.098, 2.56)], 40, (x, y, 0)), turned([(0.062, 1.36), (0.103, 1.36)], 40, (x, y, 0)), turned([(0.062, 2.55), (0.103, 2.55)], 40, (x, y, 0))]
    out += [box((x - 0.05, y + 0.095, z - 0.02), (x + 0.05, 0.735, z + 0.02)) for z in (1.55, 2.40)]
    out += [turned([(0.1035, z - 0.022), (0.110, z - 0.020), (0.110, z + 0.020), (0.1035, z + 0.022)], 40, (x, y, 0)) for z in (1.55, 2.40)]  # the shield's clamps
    out += [box((0.43, y - 0.05, 1.03), (x + 0.02, y + 0.05, 1.07))]
    return merged(*out)


def cab_guard():
    """The aluminium rack behind the cab: posts, a sheet and the glad-hand plate, on the frame."""
    y = 0.60
    out = [box((s * 0.70 - 0.03, y - 0.03, 1.052), (s * 0.70 + 0.03, y + 0.03, 2.60)) for s in (-1, 1)]
    out += [box((-0.74, y - 0.03, 1.052), (0.74, y + 0.03, 1.10)), box((-0.70, y - 0.005, 1.20), (0.70, y + 0.005, 2.56)), box((-0.70, y - 0.025, 2.54), (0.70, y + 0.025, 2.60))]
    out += [box((-0.68, y - 0.018, z), (0.68, y - 0.004, z + 0.03)) for z in (1.55, 1.90, 2.25)]
    return merged(*out)



def air_lines(to=-0.345):
    """Two brake hoses and the cable, hung in curls between the rack and the trailer's nose."""
    out = []
    for i, x in enumerate((-0.18, 0.0, 0.18)):
        t = np.linspace(0, 1, 280)
        r = 0.045 * np.clip(np.minimum(t, 1 - t) * 9, 0, 1)
        a = t * 2 * math.pi * 13
        y = 0.594 * (1 - t) + (to + 0.006) * t
        z = 1.86 - 0.42 * 4 * t * (1 - t) * 0.55 + 0.02 * i
        out.append(tube(np.stack([x + r * np.cos(a), y, z + r * np.sin(a)], 1), 0.0075, 7))
        out.append(turned([(0.030, -0.034), (0.030, 0.034)], 16, (x, to + 0.0345, 1.86 + 0.02 * i), 1))
    return merged(*out)
