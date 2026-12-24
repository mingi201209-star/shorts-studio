"""EP.74. Every mesh of the film as numpy arrays: the barrel and what is welded, bolted and strapped to it, the tractor and the running
gear. No Blender import.

Truck frame: x across (+ right), y forward, z up from the road; y = 0 at the tank's front seam. The tank frame (tanker_tank) sits TZ
higher. The driver's side (-x) is the one that is sawn open."""

from __future__ import annotations

import functools
import math

import numpy as np

from . import tanker_tank as K

TZ = 2.15  # the tank's axis over the road
LIFT = 0.0002  # seated faces sit a fifth of a millimetre apart
TYRE_R, TYRE_W = 0.520, 0.275  # 11R22.5
AXLE_Z = TYRE_R + LIFT
STEER_Y, DRIVE_YS, TRAILER_YS = 4.05, (-0.62, -1.92), (-8.75, -10.02)
OUTER_X, INNER_X, STEER_X = 1.110, 0.768, 1.060
HATCH_YS = (-1.20, -4.87, -8.54)  # one over each compartment of the trailer that carries bulkheads
RAIL_X, RAIL_TOP = 0.46, 1.305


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


# ---------------------------------------------------------------- the barrel

ARC = math.acos(K.CUT_X / K.A)  # the kept shell runs this far either side of +x


def _arc(cut):
    return np.linspace(-ARC, ARC, 121) if cut else np.linspace(-math.pi, math.pi, 181)[:-1]


def oval(phi, off=0.0):
    """Points of the barrel's ellipse moved out by off along its normal."""
    c, s = np.cos(phi), np.sin(phi)
    n = np.stack([c / K.A, s / K.B], 1)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    return np.stack([K.A * c, K.B * s], 1) + off * n


def band(section, y, cut):
    """A closed section of (offset from the shell's inside, along y) carried round the barrel."""
    phi = _arc(cut)
    n, m = len(phi), len(section)
    P = np.concatenate([np.insert(oval(phi, off), 1, y + dy, 1) for off, dy in section]) + (0, 0, TZ)
    last = n - 1 if cut else n
    F = [(i * n + k, ((i + 1) % m) * n + k, ((i + 1) % m) * n + (k + 1) % n, i * n + (k + 1) % n) for i in range(m) for k in range(last)]
    if cut:
        F += [tuple(i * n for i in range(m))[::-1], tuple(i * n + n - 1 for i in range(m))]
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(section, section[1:] + section[:1]))
    return P, F if area > 0 else [f[::-1] for f in F]


def barrel(cut):
    """The rolled plate, its inside at the ellipse; the plates' lap seams stand a millimetre proud."""
    ys = np.linspace(-K.LENGTH, 0, 67)
    sec = [(0.0, y) for y in ys] + [(K.SHELL, y) for y in ys[::-1]]
    return band(sec, 0.0, cut)


def head(front, cut):
    """A dished head with a knuckle, its flange seated on the barrel's end; sawn off along the same plane as the barrel."""
    s = 1 if front else -1
    y0 = 0.0 if front else -K.LENGTH
    k = np.concatenate([[1.0, 0.998, 0.992, 0.98, 0.955, 0.92], np.linspace(0.86, 0.04, 15)])
    shut = -K.CUT_X / K.A  # the ring that just touches the saw's plane; the ones inside it are whole
    if cut:
        k = np.sort(np.append(k, [shut, 1.03 * shut, 1.10 * shut]))[::-1]
    arcs = [np.linspace(-1, 1, 121) * (math.acos(K.CUT_X / K.A / q) if q > shut else math.pi) if cut else _arc(False) for q in k]
    n, rings = len(arcs[0]), []
    for off in (0.0, K.SHELL):
        for q, phi in zip(k, arcs):
            P = oval(phi, 0.0) * q
            h = K.HEAD * np.sqrt(max(0.0, 1 - q * q)) + (off if q < 0.999 else 0.0)
            rings.append(np.insert(P + (oval(phi, off) - oval(phi, 0.0)) * (1 if q > 0.97 else 0), 1, y0 + s * h, 1))
    V = np.concatenate(rings) + (0, 0, TZ)
    m, last = len(k), n - 1 if cut else n
    F = []
    for side in (0, 1):
        for i in range(m - 1):
            for j in range(last):
                a, b = (side * m + i) * n + j, (side * m + i) * n + (j + 1) % n
                q = (a, b, b + n, a + n)
                F.append(q if (side == 1) != front else q[::-1])
    for side in (0, 1):  # the middle of each skin
        ring = tuple((side * m + m - 1) * n + j for j in range(last))
        F.append(ring if (side == 1) != front else ring[::-1])
    F += [(j, (j + 1) % n, m * n + (j + 1) % n, m * n + j) for j in range(last)]
    if cut:  # the sawn edge
        for i in range(m - 1):
            if k[i] > shut:
                for j in (0, n - 1):
                    F.append((i * n + j, (i + 1) * n + j, (m + i + 1) * n + j, (m + i) * n + j))
    return V, F


SEAMS = tuple(np.linspace(0, -K.LENGTH, 6))


def beads(cut, inside=False):
    """Circumferential weld beads: a stack of overlapping coins, laid on the outside (or the inside) of the seams."""
    out = []
    base = 0.0 if inside else K.SHELL
    s = -1 if inside else 1
    for y in SEAMS:
        phi = _arc(cut)
        phi = np.linspace(phi[0], phi[-1] if cut else phi[-1] + (phi[1] - phi[0]), 900)
        rip = 0.0042 + 0.0011 * np.abs(np.sin(phi * 210))
        rows = []
        for a in np.linspace(0, math.pi, 6):
            rows.append(np.insert(oval(phi) + (oval(phi, 1.0) - oval(phi)) * (base + s * (rip * math.sin(a) - 0.0003))[:, None], 1, y + 0.010 * math.cos(a) * (0.9 + 0.1 * np.sin(phi * 97)), 1))
        n = len(phi)
        V = np.concatenate(rows) + (0, 0, TZ)
        out.append((V, [(i * n + k, i * n + k + 1, (i + 1) * n + k + 1, (i + 1) * n + k) for i in range(5) for k in range(n - 1)]))
    return merged(*out)


RINGS = (-0.55, -2.75, -5.50, -7.80, -10.45)


def rings(cut):
    """Hat-section stiffeners rolled round the barrel."""
    o = K.SHELL
    sec = [(o, -0.045), (o, 0.045), (o + 0.005, 0.045), (o + 0.007, 0.030), (o + 0.034, 0.022), (o + 0.036, 0.015), (o + 0.036, -0.015), (o + 0.034, -0.022), (o + 0.007, -0.030), (o + 0.005, -0.045)]
    return merged(*[band(sec, y, cut) for y in RINGS])


# ---------------------------------------------------------------- the walls inside


def dish(depth):
    return lambda x, z: depth * (1 - np.clip((np.asarray(x) / K.A) ** 2 + (np.asarray(z) / K.B) ** 2, 0, 1))


@functools.lru_cache(maxsize=None)
def _region(perforated):
    return K.sheet(K.wall_region(perforated, LIFT), 0.035)


def lip(cx, cz, r, y):
    """The rolled edge of an opening: a half round bead standing off both faces, where the opening lies on the kept side."""
    a = np.linspace(0, 2 * math.pi, 97)
    x, z = cx + r * np.cos(a), cz + r * np.sin(a)
    ok = (K.ellipse(x, z) < -0.004) & (x > K.CUT_X + 0.004)
    if not ok.any():
        return None
    if not ok.all():
        k = np.where(~ok)[0][0]
        order = np.concatenate([np.arange(k, 97), np.arange(1, k + 1)])
        x, z = x[order][ok[order]], z[order][ok[order]]
    P = np.stack([x, y + np.asarray(dish(0.05)(x, z)), z], 1)
    return tube(P, 0.0125, 10, caps=not ok.all())


def flange(cx, cz, r, y, depth=0.065, t=0.005):
    """The collar an opening is pressed out into: it stands off the wall's rear face, so an opening shows its own depth. The
    collar's inside, a mesh of its own for its shadowed look, and the rest."""
    a = np.linspace(0, 2 * math.pi, 97)
    out = []
    for q in (r - 0.001, r - 0.001 + t):
        x, z = cx + q * np.cos(a), cz + q * np.sin(a)
        out.append((x, z))
    ok = np.all([(K.ellipse(x, z) < -0.004) & (x > K.CUT_X + 0.004) for x, z in out], 0)
    if not ok.any():
        return None
    order = np.arange(97)
    if not ok.all():
        k = np.where(~ok)[0][0]
        order = np.concatenate([np.arange(k, 97), np.arange(1, k + 1)])
        order = order[ok[order]]
    rings = []
    for (x, z), dy in ((out[0], 0.002), (out[0], -depth), (out[1], -depth), (out[1], 0.0)):
        x, z = x[order], z[order]
        rings.append(np.stack([x, y + np.asarray(dish(0.05)(x, z)) + dy, z], 1))
    n = len(order)
    strip = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
    bore = np.concatenate(rings[:2]), strip
    rest = merged((np.concatenate(rings[1:3]), strip), (np.concatenate(rings[2:4]), strip))
    return bore, rest


def bores(k):
    """The insides of the k-th wall's pressed openings: the shadowed face that shows their depth."""
    y = K.WALL_YS[k - 1]
    V, F = merged(*[q[0] for q in (flange(*h, y) for h in K.HOLES) if q])
    return V + (0, 0, TZ), F


def fillet(y, side, cut=True):
    """The weld that ties a wall to the shell, one face."""
    phi = np.linspace(-ARC, ARC, 700)
    rip = 0.0085 + 0.0016 * np.abs(np.sin(phi * 160))
    rows = [np.insert(oval(phi) - (oval(phi, 1.0) - oval(phi)) * (h * rip)[:, None], 1, y + side * (0.0035 + w * rip), 1) for h, w in ((-0.03, 1.0), (0.45, 0.72), (0.72, 0.45), (1.0, -0.03))]
    n = len(phi)
    F = [(i * n + k, i * n + k + 1, (i + 1) * n + k + 1, (i + 1) * n + k) for i in range(3) for k in range(n - 1)]
    return np.concatenate(rows), F if side < 0 else [f[::-1] for f in F]


def wall(k, perforated):
    """The k-th wall (1-based) as it is welded in: a dished plate; the perforated one with rolled lips round its openings."""
    y = K.WALL_YS[k - 1]
    P2, F = _region(perforated)
    parts = [K.slab(P2, F, y - K.SHELL / 2, y + K.SHELL / 2, dish(0.05)), fillet(y, 1), fillet(y, -1)]
    if perforated:
        parts += [q for q in (lip(*h, y) for h in K.HOLES) if q] + [q[1] for q in (flange(*h, y) for h in K.HOLES) if q]
    V, F = merged(*parts)
    return V + (0, 0, TZ), F


# ---------------------------------------------------------------- on top, underneath


def top_z(x=0.0, off=K.SHELL):
    return TZ + K.B * math.sqrt(1 - (x / K.A) ** 2) + off


def hatches():
    """A manhole and its dome cover over each compartment: collar, bolted ring, cover with hinge, cam latch, vent and a tee handle."""
    out = []
    for y in HATCH_YS:
        z = top_z(0.25) - 0.012
        out += [turned([(0.262, z), (0.262, top_z() + 0.085), (0.315, top_z() + 0.085), (0.315, top_z() + 0.105), (0.250, top_z() + 0.105)], 56, (0, y, 0)),
                turned([(0.292, top_z() + 0.104), (0.292, top_z() + 0.120), (0.270, top_z() + 0.133), (0.16, top_z() + 0.149), (0.02, top_z() + 0.155), (0.0, top_z() + 0.155)], 56, (0, y, 0))]
        h = top_z() + 0.105
        out += [bolt((0.303 * math.cos(a), y + 0.303 * math.sin(a), h), 0.010, 0.012) for a in np.arange(16) * math.pi / 8 + 0.2]
        out += [box((-0.055, y + 0.262, h - 0.004), (0.055, y + 0.345, h + 0.050)), tube([(-0.075, y + 0.312, h + 0.030), (0.075, y + 0.312, h + 0.030)], 0.013),
                box((-0.032, y - 0.350, h - 0.006), (0.032, y - 0.255, h + 0.034)), tube(bend([(0, y - 0.335, h + 0.030), (0, y - 0.20, h + 0.075), (0, y - 0.06, h + 0.072)], 0.04), 0.013),
                turned([(0.055, h + 0.030), (0.055, h + 0.085), (0.070, h + 0.090), (0.070, h + 0.112), (0.045, h + 0.126), (0.0, h + 0.128)], 28, (0.10, y + 0.07, 0))]
    return merged(*out)


def overturn_rails(cut=False):
    """The two long guard rails that keep the openings off the ground if the truck goes over, on gussets (cut: the saw has taken the
    driver's side one)."""
    out = []
    x, y0, y1 = 0.60, -K.LENGTH + 0.35, -0.45
    z = top_z(x)
    sec = [(x - 0.022, top_z(x - 0.022) - 0.005), (x + 0.022, top_z(x + 0.022) - 0.005), (x + 0.022, z + 0.205), (x + 0.062, z + 0.215), (x + 0.062, z + 0.229), (x - 0.022, z + 0.229)]
    out.append(prism(sec, 1, y0, y1))
    for y in np.arange(y0 + 0.3, y1, 0.92):
        out.append(prism([(x + 0.015, top_z(x + 0.015) - 0.005), (x + 0.170, top_z(x + 0.17) - 0.005), (x + 0.150, top_z(x + 0.17) + 0.022), (x + 0.024, z + 0.170)], 1, y - 0.006, y + 0.006))
    for y in (y0, y1):  # the cross dams that close the tray
        a = K.CUT_X + 0.002 if cut else -x
        out.append(prism([(q, top_z(q) - 0.004) for q in np.linspace(a, x, 13)] + [(x, z + 0.20), (a, z + 0.20)], 1, y - 0.006, y + 0.006))
    rail = merged(*out[:-2])
    return merged(rail if cut else mirrored(rail), *out[-2:])


def walkway():
    """Tread plate on low brackets along the driver's side of the hatches."""
    y0, y1 = -K.LENGTH + 0.42, -0.52
    z = top_z(0.42) + 0.075
    out = [box((0.335, y0, z), (0.555, y1, z + 0.005)), box((0.335, y0, z - 0.028), (0.340, y1, z + 0.001)), box((0.550, y0, z - 0.028), (0.555, y1, z + 0.001))]
    for y in np.arange(y0 + 0.2, y1, 0.85):
        out.append(prism([(0.345, top_z(0.345) - 0.004), (0.545, top_z(0.545) - 0.004), (0.545, z + 0.001), (0.345, z + 0.001)], 1, y - 0.004, y + 0.004))
    return merged(*out)


def vapour_line():
    """The vapour recovery pipe: a tee and a valve by every hatch, down at the rear."""
    x = -0.40
    z = top_z(x) + 0.065
    y1 = HATCH_YS[0] + 0.2
    out = [tube([(x, y1, z), (x, -10.50, z)], 0.038, 18)]
    for y in HATCH_YS:
        out += [tube(bend([(x + 0.02, y - 0.02, z), (-0.30, y - 0.02, z), (-0.30, y - 0.02, top_z(0.30) - 0.01)], 0.05), 0.026, 14),
                turned([(0.050, -0.022), (0.050, 0.022)], 22, (x, y + 0.13, z), 1), turned([(0.050, -0.022), (0.050, 0.022)], 22, (x, y - 0.16, z), 1)]
        out += [bolt((x + 0.041 * math.cos(a), y + 0.152, z + 0.041 * math.sin(a)), 0.006, 0.006, 1) for a in np.arange(6) * math.pi / 3]
    for y in np.arange(-10.2, -1.7, 1.35):
        out.append(box((x - 0.012, y - 0.02, top_z(x) - 0.006), (x + 0.012, y + 0.02, z - 0.030)))
    return merged(*out)


def ladder():
    """Up the back of the tank, on standoffs."""
    y = -K.LENGTH - K.HEAD - 0.105
    out = []
    for x in (0.30, 0.68):
        out.append(tube(bend([(x, y, 0.95), (x, y, 3.02), (x, y + 0.24, 3.30), (x, -K.LENGTH + 0.40, 3.30), (x, -K.LENGTH + 0.40, top_z(x) - 0.004)], 0.14, 8), 0.0165, 14))
        for z in (1.62, 2.55):
            e = 1 - (x / K.A) ** 2 - ((z - TZ) / K.B) ** 2
            out.append(tube([(x, y, z), (x, -K.LENGTH - K.HEAD * math.sqrt(max(0, e)) - 0.002, z)], 0.011, 10))
    out += [tube([(0.30, y, z), (0.68, y, z)], 0.0135, 12) for z in np.arange(1.05, 3.0, 0.29)]
    return merged(*out)


def _saddle(y, z0, half=0.86, t=0.010):
    """A web plate cut to the barrel's belly with a flange along the curve."""
    xs = np.linspace(-half, half, 41)
    belly = [TZ - (K.B + K.SHELL) * math.sqrt(1 - (x / (K.A + K.SHELL)) ** 2) - LIFT for x in xs]
    V, F = prism(list(zip(xs, belly)) + [(0.62, z0), (-0.62, z0)], 1, y - t / 2, y + t / 2)
    strip = [(x, z) for x, z in zip(xs, belly)] + [(x, z - 0.008) for x, z in zip(xs[::-1], belly[::-1])]
    return merged((V, F), prism(strip, 1, y - 0.055, y + 0.055))


def channel(x, y0, y1, z0, z1, t=0.010, w=0.075, s=1):
    """A C-section rail lying along y, its flanges toward s."""
    return prism([(x, z0), (x + s * w, z0), (x + s * w, z0 + t), (x + s * t, z0 + t), (x + s * t, z1 - t), (x + s * w, z1 - t), (x + s * w, z1), (x, z1)], 1, y0, y1)


def trailer_frame():
    """Rear subframe, saddles, coupler plate with its kingpin, and the underride guard: one welded piece."""
    out = [channel(s * RAIL_X, -10.95, -7.25, 1.085, RAIL_TOP - 0.02, s=-s) for s in (-1, 1)]
    out += [_saddle(y, 1.20) for y in (-7.45, -8.35, -9.38, -10.60)]
    out += [box((-0.47, y - 0.03, 1.10), (0.47, y + 0.03, 1.21)) for y in (-7.45, -8.35, -9.38, -10.60)]
    out += [box((-0.60, -2.35, 1.236), (0.60, -0.18, 1.250)), turned([(0.0446, 1.150), (0.0446, 1.166), (0.0365, 1.170), (0.0365, 1.205), (0.0446, 1.210), (0.0446, 1.240)], 28, (0, -1.27, 0))]
    out += [_saddle(y, 1.245, 0.80) for y in (-0.32, -1.00, -1.65, -2.28)]
    # underride guard: a square bumper bar on two hangers, braced
    y = -11.16
    out += [box((-1.16, y - 0.05, 0.50), (1.16, y + 0.05, 0.60))]
    for s in (-1, 1):
        out += [box((s * RAIL_X - 0.04, y - 0.045, 0.59), (s * RAIL_X + 0.04, y + 0.045, 1.24)), box((s * RAIL_X - 0.04, y, 1.09), (s * RAIL_X + 0.04, -10.90, 1.20)),
                tube([(s * RAIL_X, y + 0.02, 0.68), (s * RAIL_X, -10.70, 1.10)], 0.028, 12)]
    return merged(*out)


def u_bolts():
    """The bolts through the saddles' flanges into the frame, and the coupler plate's."""
    out = []
    for y in (-7.45, -8.35, -9.38, -10.60):
        for s in (-1, 1):
            for dy in (-0.05, 0.05):
                out.append(tube(bend([(s * (RAIL_X - 0.095), y + dy, 1.07), (s * (RAIL_X - 0.095), y + dy, 1.30), (s * (RAIL_X + 0.012), y + dy, 1.30), (s * (RAIL_X + 0.012), y + dy, 1.07)], 0.03), 0.008, 8))
                out += [bolt((s * (RAIL_X + 0.012), y + dy, 1.085), 0.014, 0.012, 2, -1), bolt((s * (RAIL_X - 0.095), y + dy, 1.085), 0.014, 0.012, 2, -1)]
    return merged(*out)


def landing_gear():
    out = []
    y = -3.05
    for s in (-1, 1):
        x = s * 0.72
        top = [(x + d, 2 * TZ - top_z(x + d) + 0.003) for d in (0.065, 0.0, -0.065)]  # (cut to the belly's curve)
        out += [prism([(x - 0.065, 0.72), (x + 0.065, 0.72)] + top, 1, y - 0.065, y + 0.065), box((x - 0.050, y - 0.050, 0.34), (x + 0.050, y + 0.050, 0.80)),
                box((x - 0.13, y - 0.12, 0.325), (x + 0.13, y + 0.12, 0.345)), tube([(x, y - 0.03, 0.86), (x * 0.9, y - 0.75, TZ - 0.740)], 0.022, 10), tube([(x, y, 0.80), (-x * 0.2, y, TZ - 0.876)], 0.020, 10)]
    out += [tube([(-0.72, y - 0.075, 1.02), (0.72, y - 0.075, 1.02)], 0.016, 10), tube(bend([(-0.78, y, 1.10), (-0.92, y, 1.10), (-0.92, y, 0.86), (-1.02, y, 0.86)], 0.02), 0.012, 10)]
    return merged(*out)


VALVE_YS = (-4.35, -4.75, -5.15)  # one a compartment


def valves():
    """Three outlets on the driver's side: pipes from the belly, flanges, lever valves and dust caps."""
    out = [box((-1.02, VALVE_YS[-1] - 0.22, 0.800), (-0.62, VALVE_YS[0] + 0.22, 0.812)), ]
    for i, y in enumerate(VALVE_YS):
        z, x = 0.965, -0.80
        out += [tube(bend([(x + 0.02, y, z), (-0.24 - 0.03 * i, y, z), (-0.24 - 0.03 * i, y, TZ - 0.838)], 0.12, 8), 0.052, 18),
                turned([(0.092, -0.014), (0.092, 0.014)], 28, (x + 0.09, y, z), 0), turned([(0.092, 0.0145), (0.092, 0.042)], 28, (x + 0.09, y, z), 0),
                turned([(0.060, -0.020), (0.088, -0.035), (0.088, -0.110), (0.070, -0.118), (0.070, -0.150)], 28, (x + 0.09, y, z), 0),
                turned([(0.078, -0.149), (0.078, -0.205), (0.066, -0.217), (0.0, -0.219)], 28, (x + 0.09, y, z), 0),
                turned([(0.022, 0.05), (0.022, 0.118)], 16, (x + 0.015, y, z), 2), tube(bend([(x + 0.015, y, z + 0.112), (x - 0.02, y, z + 0.150), (x - 0.155, y, z + 0.165)], 0.03), 0.0095, 10),
                tube([(x - 0.115, y, z + 0.1625), (x - 0.165, y, z + 0.1655)], 0.0145, 12), box((x + 0.06, y - 0.02, 0.811), (x + 0.10, y + 0.02, z - 0.085))]
        out += [bolt((x + 0.132, y + 0.076 * math.cos(a), z + 0.076 * math.sin(a)), 0.008, 0.009, 0) for a in np.arange(8) * math.pi / 4 + 0.2]
    for y in (VALVE_YS[0] + 0.20, VALVE_YS[-1] - 0.20):
        out.append(prism([(-1.00, 0.811), (-0.64, 0.811), (-0.20, TZ - 0.850), (-0.37, TZ - 0.822)], 1, y - 0.005, y + 0.005))
    return merged(*out)


def fender(y0, y1, z, r, x0, x1, t=0.004):
    """A formed tread-plate guard over a tandem: down at both ends."""
    pts = [(y0 - r, z - 0.17)] + [(y0 - r * math.cos(a), z + r * math.sin(a) - 0.0) for a in np.linspace(0, math.pi / 2, 9)] + \
          [(y1 + r * math.sin(a), z + r * math.cos(a)) for a in np.linspace(0, math.pi / 2, 9)] + [(y1 + r, z - 0.17)]
    P = np.array(pts)
    d = np.gradient(P, axis=0)
    n = np.stack([-d[:, 1], d[:, 0]], 1) / np.linalg.norm(d, axis=1, keepdims=True)
    return prism(np.concatenate([P, (P - t * n)[::-1]]), 0, x0, x1)


def trailer_fenders():
    out = []
    for s in (-1, 1):
        a, b = sorted((s * 0.615, s * 1.262))
        out.append(fender(TRAILER_YS[1], TRAILER_YS[0], 0.62, 0.60, a, b))
        for y in (TRAILER_YS[1] - 0.17, sum(TRAILER_YS) / 2, TRAILER_YS[0] + 0.17):  # brackets to the subframe
            out.append(tube([(s * 0.70, y, 1.212), (s * (RAIL_X - 0.005), y, 1.17)], 0.018, 10))
    return merged(*out)


def mud_flaps(ys=(TRAILER_YS[1] - 0.598, DRIVE_YS[1] - 0.603), z1=0.72):
    """Rubber flaps behind the tandems (ys: the trailer's hang on the trailer, the drive axles' on the tractor)."""
    out = []
    for y in ys:
        for s in (-1, 1):
            xs = np.linspace(s * 0.63, s * 1.25, 9)
            for a, b in zip(xs, xs[1:]):
                lo, hi = sorted((a, b))
                w = 0.006 * math.sin(9 * a)
                out.append(box((lo, y - 0.010 + w * 0.2, 0.17), (hi + 1e-4, y, z1)))
    return merged(*out)


def lamps():
    """Small sealed marker lamps and reflectors: unlit, in rubber grommets, on the frame and the guard."""
    out = []
    for s in (-1, 1):
        for x in (0.72, 0.88, 1.04):
            out.append(turned([(0.050, 0.0), (0.050, 0.014), (0.036, 0.021), (0.0, 0.023)], 28, (s * x, -11.2100, 0.55), 1))  # (on the guard bar's rear face)
    V, F = merged(*out)
    V[:, 1] = -11.2100 - (V[:, 1] + 11.2100)
    return V, [f[::-1] for f in F]


# ---------------------------------------------------------------- the running gear


@functools.lru_cache(maxsize=None)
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
    zig = 0.0018 * np.where((k // 3) % 2, 1, -1)
    for g in (-0.066, -0.023, 0.023, 0.066):
        for i in np.where(np.abs(x0 - g) < 0.0062)[0]:
            R[i] -= np.where(np.abs(x0[i] + zig - g) < 0.0062, 0.0135, 0.002)
    shoulder = (np.abs(x0) > 0.074) & (R[:, 0] > 0.497)
    R[np.ix_(shoulder, k % 6 == 0)] -= 0.0100
    ribs = (np.abs(x0) < 0.074) & (R[:, 0] > 0.512)
    R[np.ix_(ribs, k % 4 == 0)] -= 0.0022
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


WHEELS = {}
for _s, _n in ((-1, "left"), (1, "right")):
    WHEELS[f"steer {_n}"] = (_s * STEER_X, STEER_Y, _s, False)
    for _i, _y in enumerate(DRIVE_YS + TRAILER_YS):
        WHEELS[f"dual {_i + 1} {_n}"] = (_s * OUTER_X, _y, _s, True)


@functools.lru_cache(maxsize=None)
def wheel_pieces(dual):
    """{piece: mesh} of one wheel about its hub, for the right-hand side (x outward); a dual carries both tyres."""
    dx = INNER_X - OUTER_X
    if not dual:
        return {"tyre": tyre(), "rim": rim(False), "nuts": lug_nuts(False)}
    T, W = tyre(), rim(True)
    inner = (W[0] * (-1, 1, 1) + (dx, 0, 0), [f[::-1] for f in W[1]])
    keep = turned([(0.0868, -0.230), (0.0868, -0.115)], 40, axis=0)
    return {"tyre": merged(T, (T[0] + (dx, 0, 0), T[1])), "rim": merged(W, inner, keep), "nuts": lug_nuts(True)}


def axles():
    """Beams and hubs on the road's side of the springs, with the drums (which do not turn in the film's few shots of them)."""
    out = []
    for y in DRIVE_YS + TRAILER_YS:
        out.append(tube([(-0.62, y, AXLE_Z), (0.62, y, AXLE_Z)], 0.0635, 20))
        for s in (-1, 1):
            out.append(tube([(s * 0.60, y, AXLE_Z), (s * (INNER_X + 0.125), y, AXLE_Z)], 0.044, 16))
            V, F = drum()
            out.append((V * (s, 1, 1) + (s * 0.625, y, AXLE_Z), F if s > 0 else [f[::-1] for f in F]))
            out.append(box((s * 0.46 - 0.05, y - 0.09, AXLE_Z + 0.04), (s * 0.46 + 0.05, y + 0.09, AXLE_Z + 0.10)))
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
    """Rolling-lobe air springs (leaf packs at the front), bolted to the axles; the frame's cups slide over their tops and its hangers over the leaves' ends."""
    out = []
    for y in DRIVE_YS + TRAILER_YS:
        z1 = 1.175 if y in TRAILER_YS else 0.93
        for s in (-1, 1):
            out.append(turned([(0.075, AXLE_Z + 0.09), (0.085, AXLE_Z + 0.16), (0.115, AXLE_Z + 0.18), (0.128, AXLE_Z + 0.24), (0.120, AXLE_Z + 0.30), (0.100, AXLE_Z + 0.33), (0.100, z1)], 32, (s * 0.46, y, 0)))
    for s in (-1, 1):
        ys = np.linspace(-0.60, 0.60, 13)
        for i in range(4):
            q = 1 - 0.17 * i
            arc = [(STEER_Y + y * q, AXLE_Z + 0.028 + 0.10 * (y * q / 0.62) ** 2 - 0.013 * i + 0.02) for y in ys]
            V, F = prism(arc + [(a, b - 0.012) for a, b in arc[::-1]], 0, s * 0.46 - 0.04, s * 0.46 + 0.04)
            out.append((V, F))
    return merged(*out)


# ---------------------------------------------------------------- the tractor


def tractor_frame():
    out = [channel(s * 0.44, -2.62, 4.62, 0.80, 1.055, s=-s) for s in (-1, 1)]
    out += [box((-0.44, y - 0.04, 0.84), (0.44, y + 0.04, 1.01)) for y in (-2.55, -1.27, 0.35, 2.4, 4.45)]
    out += [box((s * 0.44 - 0.03, 4.50, 0.45), (s * 0.44 + 0.03, float(4.90 - 0.14 * 0.44**2.3) - 0.033, 0.85)) for s in (-1, 1)]  # the horns the bumper is bolted to
    out += [box((s * 0.46 - 0.022, STEER_Y + e - 0.03, 0.52), (s * 0.46 + 0.022, STEER_Y + e + 0.03, 0.86)) for s in (-1, 1) for e in (-0.60, 0.60)]  # spring hangers
    for y in DRIVE_YS:  # cups over the air springs
        out += [turned([(0.135, 0.79), (0.135, 0.93), (0.110, 0.945)], 32, (s * 0.46, y, 0)) for s in (-1, 1)]
    return merged(*out)


def fifth_wheel():
    """The greased plate the trailer rides on: ramps, the throat for the kingpin, and its brackets."""
    y0 = -1.27
    def g(x, y):  # an oval plate, open to the rear along the kingpin's throat
        return np.maximum(np.hypot(x / 0.455, y / 0.46) - 1, -np.maximum(np.abs(x) - 0.060, y))
    P, F = K.sheet(g, 0.03, (-0.46, -0.47), (0.46, 0.47))
    n = len(P)
    z1, z0 = 1.236 - LIFT, 1.198
    tail = np.clip(-(P[:, 1] + 0.16) / 0.3, 0, 1) * 0.045
    V = np.concatenate([np.stack([P[:, 0], P[:, 1] + y0, z - tail], 1) for z in (z1, z0)])
    E = K.rim(F, n)
    a, b = E[:, 0], E[:, 1]
    F = np.concatenate([F[:, ::-1], F + n, np.stack([a, b, a + n], 1), np.stack([b, b + n, a + n], 1)])
    out = [(V, F.tolist())]
    for s in (-1, 1):
        out += [prism([(y0 - 0.17, 1.054), (y0 + 0.17, 1.054), (y0 + 0.07, 1.200), (y0 - 0.07, 1.200)], 0, s * 0.40 - 0.03, s * 0.40 + 0.03), tube([(s * 0.36, y0, 1.15), (s * 0.45, y0, 1.15)], 0.032, 16)]
    out.append(box((-0.45, y0 - 0.24, 1.0535), (0.45, y0 + 0.24, 1.062)))
    return merged(*out)


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def rbox(P, c, h, r):
    q = np.abs(P - np.asarray(c, float)) - (np.asarray(h, float) - r)
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r


ARCH_R, ARCH_UP = 0.645, 0.105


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
    hood = np.maximum(rbox(S, (0, 3.35, 1.40), (1.2, 1.47, 1.2), 0.10), 0.80 - z)
    hood = smax(hood, x - half, 0.05)
    hood = smax(hood, (z - top) * 0.97 + 0.055 * x**2 - 0.022 * np.clip((0.50 - x) / 0.05, 0, 1), 0.075)  # (a raised middle panel with its own edge)
    hood = smax(hood, (y - 4.80) + 0.20 * x**2 + 0.16 * (z - 1.35) ** 2, 0.055)
    f = smin(cabin, hood, 0.10)
    wing = rbox(S, (0.92, STEER_Y + 0.02, 0.90), (0.315, 0.80, 0.46), 0.15)
    wing = smax(wing, 0.62 - z, 0.03)
    f = smin(f, wing, 0.045)
    sill = rbox(S, (0.0, 2.05, 0.93), (1.10, 1.15, 0.16), 0.07)
    f = smin(f, sill, 0.05)
    lid = rbox(S, (0, 1.38, 3.02), (0.93, 0.62, 0.20), 0.18)
    lid = smax(lid, (y - 1.82) * 0.62 + (z - 2.98) * 0.78 + 0.05 * x**2, 0.12)
    f = smin(f, lid, 0.12)
    arch = np.hypot(y - STEER_Y, z - AXLE_Z - ARCH_UP) - ARCH_R  # room for the tyre when the nose goes down under the brakes
    f = smax(f, -np.maximum(arch, 0.66 - x), 0.022)
    f = smax(f, -np.maximum.reduce([z - 0.90, np.abs(x - 0.47) - 0.09, np.abs(y - STEER_Y) - 0.64]), 0.02)  # and for the leaf springs' ends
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
        return np.where(P[:, 1] > 4.58, LAMP(np.abs(P[:, 0]), P[:, 2]), 1.0)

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
    out["lampbox"] = _sunk(lens, 0.095)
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


def visors():
    """Two sun visors folded down behind the top of the windscreen, on their rods."""
    out = []
    for x in (-0.44, 0.44):
        out += [pillow((x, 2.055, 2.640), (0.30, 0.010, 0.085), 0.35), tube([(x - 0.31, 2.060, 2.722), (x + 0.31, 2.060, 2.722)], 0.007, 8)]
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
    out.append(tube(np.stack([x, on_cab(x, z) + 0.008, z], 1), 0.026, 12))
    for x in (-0.22, 0.0, 0.22):  # the bars' uprights
        z = np.linspace(0.99, 1.61, 15)
        out.append(tube(np.stack([np.full(15, x), on_cab(np.full(15, x), z) - 0.004, z], 1), 0.010, 8))
    return merged(*out)


LAMP_BOWLS = ((0.695, 1.182, 0.088), (0.875, 1.192, 0.080))  # (x, z, radius): dipped and main beam


def _paired(make):
    return mirrored(merged(*[make(x, z, r, float(on_cab(x, z)[0])) for x, z, r in LAMP_BOWLS]))


def lamp_bowls():
    """The reflectors in the headlamp housings: two polished parabolas a side, looking ahead behind the clear lens."""
    def bowl(x, z, r, y):
        k = np.linspace(1.0, 0.16, 12)
        depth = 0.062
        front = [(r * q, -0.032 - depth * (1 - q * q)) for q in k]
        V, F = turned(front, 40, (x, y, z), 1)
        return V, F[:11 * 40] + [tuple(range(11 * 40, 12 * 40))]
    return _paired(bowl)


def lamp_bulbs():
    """A capsule bulb in its holder at each reflector's throat, unlit."""
    def bulb(x, z, r, y):
        return turned([(0.013, -0.092), (0.013, -0.078), (0.0105, -0.076), (0.0105, -0.052), (0.007, -0.045), (0.0, -0.043)], 18, (x, y, z), 1)
    return _paired(bulb)


def lamp_rims():
    """The dark ring that carries each reflector."""
    def ring(x, z, r, y):
        return turned([(r + 0.001, -0.034), (r + 0.001, -0.026), (r + 0.010, -0.026), (r + 0.010, -0.060), (r + 0.001, -0.060)], 40, (x, y, z), 1, closed=True)
    return _paired(ring)


def valance():
    """The black panel that closes the space between the bumper and the cab's front: it stands on the bumper's top flange and the
    horns, slotted for the radiator's air, with its top edge turned back under the grille."""
    xs = np.sort(np.concatenate([np.linspace(-1.10, 1.10, 41), [-0.55, -0.52, 0.52, 0.55]]))
    lift = 0.022 * np.clip((0.55 - np.abs(xs)) / 0.03, 0, 1)  # (higher between the wings, where the cab's floor is)
    y = 4.90 - 0.14 * np.abs(xs) ** 2.3
    rows = [(-0.058, 0.500), (-0.047, 0.500), (-0.047, 0.625), (-0.058, 0.633), (-0.058, 0.655), (-0.047, 0.663), (-0.047, 0.690), (-0.058, 0.698), (-0.058, 0.720), (-0.047, 0.728), (-0.047, 0.772), (-0.110, 0.772), (-0.110, 0.764), (-0.066, 0.764), (-0.066, 0.500)]
    n, m = len(xs), len(rows)
    V = np.concatenate([np.stack([xs, y + dy, z + lift * (z > 0.76)], 1) for dy, z in rows])
    F = [(i * n + k, ((i + 1) % m) * n + k, ((i + 1) % m) * n + k + 1, i * n + k + 1) for i in range(m) for k in range(n - 1)] + [tuple(i * n for i in range(m))[::-1], tuple(i * n + n - 1 for i in range(m))]
    return V, [f[::-1] for f in F]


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


def air_lines():
    """Two brake hoses and the cable, hung in curls between the rack and the trailer's front head."""
    out = []
    for i, x in enumerate((-0.18, 0.0, 0.18)):
        t = np.linspace(0, 1, 240)
        r = 0.045 * np.clip(np.minimum(t, 1 - t) * 9, 0, 1)
        a = t * 2 * math.pi * 11
        y = 0.640 * (1 - t) + 0.196 * t  # (through the rack's sheet: the tractor nods against the trailer)
        z = 1.72 - 0.42 * 4 * t * (1 - t) * 0.55 + 0.02 * i
        out.append(tube(np.stack([x + r * np.cos(a), y, z + r * np.sin(a)], 1), 0.0075, 7))
        foot = -0.028 if i == 0 else -0.023  # (its foot ends inside the head's 7 mm plate: 3 mm further it showed in the tank)
        out.append(turned([(0.030, foot), (0.030, 0.034)], 16, (x, 0.206, 1.72 + 0.02 * i), 1))
    return merged(*out)


def drive_fenders():
    out = []
    for s in (-1, 1):
        a, b = sorted((s * 0.615, s * 1.262))
        out.append(fender(DRIVE_YS[1], DRIVE_YS[1] + 0.05, 0.60, 0.605, a, b))
        out.append(tube([(s * 0.66, DRIVE_YS[1] - 0.30, 1.12), (s * 0.43, DRIVE_YS[1] - 0.30, 1.03)], 0.020, 10))
    return merged(*out)
