"""EP.75. The kingpin to SAE J700's 2 in figures, its weld, the trailer's coupler plate it hangs from, and the studio's props. No Blender.

Coupling frame: the pin's axis is z, its shoulder starts at the plate's face (z = 0) and its head ends at -PIN_H."""

from __future__ import annotations

import math

import numpy as np

from . import kingpin_geom as K
from .kingpin_geom import APRON_T, HEAD_D, LIFT, NECK_D, NECK_Z, NOSE_Y, PIN_H, SHOULDER_D, box, merged, nets, slab, tube, turned

N = 128


def kingpin():
    """Shoulder, neck with its machined seat for the jaws, and the wide head, as one forging."""
    s, k, h = SHOULDER_D / 2, NECK_D / 2, HEAD_D / 2
    a, b = NECK_Z
    mid = (a + b) / 2
    groove = [(k, mid + 0.0066), (k - 0.0009, mid + 0.0058), (k - 0.0009, mid - 0.0058), (k, mid - 0.0066)]  # the jaws' seat, illustrative: SAE fixes the neck, not this line
    prof = [(0.0, 0.0), (s, 0.0), (s, a + 0.0022), (s - 0.0022, a), (k + 0.0022, a), (k, a - 0.0022)] + groove + \
           [(k, b + 0.0002), (k + 0.0022, b), (h - 0.0022, b), (h, b - 0.0022), (h, -PIN_H + 0.0034), (h - 0.0034, -PIN_H), (0.0095, -PIN_H), (0.0075, -PIN_H + 0.0040), (0.0, -PIN_H + 0.0040)]
    return turned(prof[::-1], N)


def weld():
    """The fillet round the shoulder where it leaves the coupler plate: 6 mm, laid in overlapping ripples."""
    s, n, m = SHOULDER_D / 2, 360, 9
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    rows = []
    for t in np.linspace(0, math.pi / 2, m):
        r = 0.0062 * (1 + 0.10 * np.abs(np.sin(a * 38 + 0.35 * np.cos(t))) + 0.04 * np.sin(5 * a + 1))
        rows.append(np.stack([(s - 0.0004 + r * math.cos(t)) * np.cos(a), (s - 0.0004 + r * math.cos(t)) * np.sin(a), LIFT * 0.9 - r * math.sin(t)], 1))
    F = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(m - 1) for k in range(n)]
    return np.concatenate(rows), F


def coupler(kind="full"):
    """The trailer's upper coupler plate: whole, sawn at x = 0, a sawn strip that leaves the jaws in view, or a puck round the pin."""
    y0, y1 = -1.40, NOSE_Y - 0.004
    if kind == "strip":
        g = lambda x, y: np.minimum(np.hypot(x, y) - 0.046, np.maximum(np.abs(x) - 0.017, np.maximum(-y, y - y1)))
        return slab(g, 2, LIFT, LIFT + APRON_T, 0.009, (-0.06, -0.06), (0.06, y1 + 0.01))
    if kind == "puck":
        return slab(lambda x, y: np.hypot(x, y) - 0.078, 2, LIFT, LIFT + APRON_T, 0.008, (-0.09, -0.09), (0.09, 0.09))
    x0 = 0.0 if kind == "cut" else -1.262
    V, F = slab(lambda x, y: np.maximum(K.rrect(x, y, (0, (y0 + y1) / 2), (1.262, (y1 - y0) / 2), 0.03), x0 - x), 2, LIFT, LIFT + APRON_T, 0.045, (x0, y0 - 0.01), (1.27, y1 + 0.01),
                drop=lambda x, y: -0.45 * np.clip(y - (y1 - 0.10), 0, None) ** 2 / 0.10)  # the nose edge is rolled up, to ride onto a wheel
    return V, F


# ---------------------------------------------------------------- the studio's props (their own frames, z = 0 on the slab)

MUG_R, MUG_IN, MUG_H, MUG_FOOT = 0.0425, 0.0385, 0.0960, 0.0065  # a plain 11 oz diner mug: 85 mm across, 96 mm tall


def mug():
    r, i, h, f = MUG_R, MUG_IN, MUG_H, MUG_FOOT
    prof = [(0.0, 0.0012), (0.030, 0.0012), (0.0315, 0.0), (0.0345, 0.0), (0.0365, 0.0014), (r - 0.0012, 0.0100), (r, 0.016), (r, h - 0.010), (r + 0.0006, h - 0.0030), (r - 0.0004, h - 0.0006), (r - 0.0018, h), (i + 0.0010, h - 0.0008),
            (i, h - 0.0040), (i, f + 0.0050), (i - 0.0016, f + 0.0014), (i - 0.0060, f), (0.0, f)]
    t = np.linspace(-1, 1, 40)
    path = np.stack([-(r - 0.0016 + 0.0300 * (1 - np.abs(t) ** 2.6)), np.zeros(40), h * 0.50 + t * 0.0290], 1)
    V, F = tube(path, 0.0052, 18)
    return merged(turned(prof, 144), (V * (1, 1.25, 1), F))


def ruler():
    """A steel rule on edge: 150 mm, a tick every 5 mm and long ones at the inches of its other scale."""
    rows = [((0.0, 0.0, 0.0), (0.0016, 0.034, 0.150))]
    ticks = []
    for k in range(1, 30):
        ticks.append(((-0.00025, 0.0005, 0.005 * k - 0.00028), (0.0002, 0.0005 + (0.0135 if k % 2 == 0 else 0.0080), 0.005 * k + 0.00028)))
    for k in range(1, 24):
        L = 0.0140 if k % 4 == 0 else 0.0095 if k % 2 == 0 else 0.0062
        ticks.append(((-0.00025, 0.0335 - L, 0.00635 * k - 0.00028), (0.0002, 0.0335, 0.00635 * k + 0.00028)))
    return merged(*[box(*q) for q in rows]), merged(*[box(*q) for q in ticks])


def _half_turned(prof, n=97):
    """A closed profile of (radius, z) turned through the half circle behind the saw cut (x > 0), its two cut faces closed."""
    a = np.linspace(-math.pi / 2, math.pi / 2, n)
    V = np.concatenate([np.stack([np.where(np.abs(np.cos(a)) < 1e-9, 0.0, r * np.cos(a)), r * np.sin(a), np.full(n, h)], 1) for r, h in prof])
    m = len(prof)
    F = [(i * n + k, i * n + k + 1, ((i + 1) % m) * n + k + 1, ((i + 1) % m) * n + k) for i in range(m) for k in range(n - 1)]
    return V, F + [tuple(i * n for i in range(m)), tuple(i * n + n - 1 for i in range(m))[::-1]]


def ring_block():
    """The throat as a ring: a piece of the casting on a turned stand, bored to let the pin's head through, its near half sawn off."""
    b = K.THROAT
    ring = _half_turned([(b, -0.043), (b, -0.0020), (b + 0.0020, 0.0), (0.089, 0.0), (0.092, -0.003), (0.092, -0.043), (0.090, -0.045), (b + 0.002, -0.045)])
    stand = _half_turned([(0.066, -0.045 - LIFT), (0.080, -0.045 - LIFT), (0.080, -0.105), (0.095, -0.112), (0.095, -0.125), (0.066, -0.125)])
    return ring, stand


def torch():
    """A turned aluminium flashlight along -y: knurled grip, head, bezel; its lens apart. The knurled grip runs right up behind
    the head's taper, and the bezel's front 9 mm (y <= -0.031) is its own material (the lit lens rim on E7)."""
    body = [(0.0, 0.150), (0.0145, 0.150), (0.0165, 0.148), (0.0165, 0.128), (0.0155, 0.126)]
    for y in np.arange(0.122, 0.007, -0.0042):
        body += [(0.0165, y), (0.0165, y - 0.0026), (0.0157, y - 0.0030), (0.0157, y - 0.0040)]
    body += [(0.0160, 0.004), (0.0185, -0.004), (0.0235, -0.016), (0.0245, -0.022), (0.0245, -0.031), (0.0245, -0.040), (0.0235, -0.042), (0.0212, -0.042), (0.0205, -0.034), (0.0, -0.030)]
    return turned(body[::-1], 72, axis=1), turned([(0.0, -0.0360), (0.0204, -0.0360), (0.0204, -0.0345), (0.0, -0.0345)][::-1], 72, axis=1)


def torch_rim_faces(V, Fs):
    """1 for the torch's lens-rim faces: the bezel's front 9 mm (the outer strip, chamfer, front rim and the bore down to the lens)."""
    V = np.asarray(V, float)
    hi = np.array([np.max(np.asarray(V[np.asarray(f)], float)[:, 1]) for f in Fs])
    return (hi <= -0.031).astype(int)


def glove(r=0.0090):
    """A dark mechanic's work glove closed round a bar of radius r along y; the arm leaves toward -x and a little down.
    Index, middle, ring and little finger of their own girths, each tapering 15 % to the tip and bent at its knuckles (0.6 mm
    proud, not plates); 5 mm welts 1.5 mm high run along the back of the hand and a ribbed band closes the cuff. 1.8 mm grid."""
    lo, h = np.array([-0.235, -0.075, -0.075]), 0.0018
    n = (np.array([0.060, 0.075, 0.070]) - lo) / h
    G = np.stack(np.meshgrid(*[lo[i] + h * np.arange(int(n[i]) + 1) for i in range(3)], indexing="ij"), -1)
    shape = G.shape[:3]
    X = G.reshape(-1, 3)
    f = np.empty(len(X))
    for i0 in range(0, len(X), 120000):  # (in pieces: the grid is 1.1 M points)
        f[i0:i0 + 120000] = _glove_sdf(X[i0:i0 + 120000], r)
    return nets(f.reshape(shape), lo, h)


def _glove_sdf(X, r):
    def cap(p, q, a, b=None):
        p, q = np.asarray(p, float), np.asarray(q, float)
        d = q - p
        t = np.clip((X - p) @ d / (d @ d), 0, 1)
        return np.linalg.norm(X - p - t[:, None] * d, axis=1) - (a + ((b if b is not None else a) - a) * t)

    def smin(a, b, k):
        q = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
        return b * (1 - q) + a * q - k * q * (1 - q)

    f = np.full(len(X), 1.0)
    for j, (y, thick, reach) in enumerate(((0.033, 0.0105, 3.95), (0.0115, 0.0110, 4.15), (-0.0105, 0.0102, 4.05), (-0.0315, 0.0088, 3.72))):
        # knuckle over the bar, round its far side and back under it; the tip 15 % thinner, the three knuckles 0.6 mm proud
        R = r + thick + 0.0004
        a = np.linspace(math.radians(158), math.radians(158) - reach, 15)
        t = np.linspace(0.0, 1.0, 15)
        P = np.stack([R * np.cos(a), np.full(15, y) + 0.0012 * np.sin(a * 2 + j), R * np.sin(a)], 1)
        rad = thick * (1.0 - 0.15 * t) + 0.0006 * sum(np.exp(-((t - c) / 0.055) ** 2) for c in (0.0, 0.30, 0.62, 0.90))
        finger = np.full(len(X), 1.0)
        for i in range(14):
            finger = np.minimum(finger, cap(P[i], P[i + 1], rad[i], rad[i + 1]))
        finger = smin(finger, cap(P[0], (-0.058, y * 0.95, 0.018), thick * 0.97, 0.0135), 0.004)
        f = smin(f, finger, 0.0028)
    palm = cap((-0.050, 0.024, 0.006), (-0.050, -0.024, 0.006), 0.0200)
    palm = smin(palm, cap((-0.085, 0.014, 0.000), (-0.085, -0.014, 0.000), 0.0225), 0.022)
    f = smin(f, palm, 0.010)
    thumb = np.minimum(cap((-0.066, 0.034, -0.004), (-0.036, 0.052, -0.016), 0.0148, 0.0128), cap((-0.036, 0.052, -0.016), (-0.004, 0.046, -r - 0.0152), 0.0128, 0.0108))
    f = smin(f, thumb, 0.010)
    wrist = cap((-0.095, 0, -0.002), (-0.140, 0, -0.012), 0.0265, 0.0288)
    f = smin(f, wrist, 0.018)
    cuff = cap((-0.140, 0, -0.012), (-0.205, 0, -0.027), 0.0330, 0.0360)
    cuff = np.maximum(cuff, -0.214 - X[:, 0])  # the gauntlet's open end, filled by the sleeve
    band = np.clip((X[:, 0] + 0.2025) / 0.0008, 0, 1) * np.clip((-0.1935 - X[:, 0]) / 0.0008, 0, 1)  # its 8 mm ribbed band
    cuff -= 0.0009 * band * (0.5 + 0.5 * np.cos((X[:, 0] + 0.2025) * 2 * math.pi / 0.0026))
    f = smin(f, np.maximum(cuff, X[:, 0] + 0.132), 0.006)
    f += 0.0006 * np.sin(X[:, 0] * 210 + 3 * np.sin(X[:, 1] * 90)) * np.sin(X[:, 2] * 170 + 1.3)  # creased glove
    # the seams along the back of the hand: three 5 mm welts standing 1.5 mm proud, knuckle to wrist
    span = np.clip((X[:, 0] + 0.138) / 0.004, 0, 1) * np.clip((-0.030 - X[:, 0]) / 0.004, 0, 1)
    back = span * (X[:, 2] > 0.004)
    for yline in (0.0225, 0.0005, -0.0215):
        f -= 0.0015 * back * np.exp(-((X[:, 1] - yline) / 0.0022) ** 2)
    f -= 0.0012 * np.exp(-((X[:, 0] + 0.139) / 0.0018) ** 2)  # the cuff seam round the wrist
    f = np.maximum(f, r + LIFT - np.hypot(X[:, 0], X[:, 2]))  # never into the bar
    return f


def sleeve():
    """The forearm that leaves the gauntlet: a coverall's sleeve, creased round the arm."""
    lo, h = np.array([-0.560, -0.075, -0.180]), 0.0045
    n = (np.array([-0.196, 0.075, 0.045]) - lo) / h
    G = np.stack(np.meshgrid(*[lo[i] + h * np.arange(int(n[i]) + 1) for i in range(3)], indexing="ij"), -1)
    X = G.reshape(-1, 3)
    p, q = np.array((-0.200, 0, -0.026)), np.array((-0.600, 0, -0.118))
    d = q - p
    t = np.clip((X - p) @ d / (d @ d), 0, 1)
    f = np.linalg.norm(X - p - t[:, None] * d, axis=1) - (0.0372 + 0.0153 * t)
    f += 0.0021 * np.sin(X[:, 0] * 150 + 2.5 * np.sin(X[:, 1] * 45) + 1.7 * np.sin(X[:, 2] * 38)) + 0.0012 * np.sin(X[:, 0] * 61 + X[:, 1] * 70)
    f = np.maximum(f, np.maximum(X[:, 0] + 0.202, -0.552 - X[:, 0]))
    return nets(f.reshape(G.shape[:3]), lo, h)


def grease_blob(seed):
    """A lump of flung grease, about its own middle, unit size."""
    rng = np.random.default_rng(seed)
    V, F = turned([(math.sin(t) if 0 < t < math.pi else 0.0, -math.cos(t)) for t in np.linspace(0, math.pi, 14)], 22)
    k = rng.normal(0, 0.16, (4, 3)) * 3.0
    return V * (1 + 0.16 * np.sin(V @ k[0] + 1) + 0.12 * np.sin(V @ k[1] * 1.7))[:, None] * (1.0, 0.72, 0.62), F
