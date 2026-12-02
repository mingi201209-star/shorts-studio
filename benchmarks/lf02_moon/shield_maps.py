"""The heat shield's face after flight, as images the sets paint on it (numpy only, deterministic):
- char loss: 103 irregular spots where the charred layer broke away (Artemis I, NASA), or 9 (Artemis II); each a lighter, sunken patch
  of the under-layer, a few centimetres to about 15 cm across, scattered over the face (more toward the windward side);
- the four separation-bolt sites near the rim (eroded and partly melted on Artemis I, NASA OIG).
Map: the shield's face seen from the front, x and y in [-RIM, RIM] metres to pixels."""
from __future__ import annotations

import math

import numpy as np

RIM = 2.515
BOLTS = [(math.radians(a), 2.18) for a in (35, 125, 215, 305)]


def spots(n: int, seed: int) -> list[tuple[float, float, float]]:
    """(x, y, radius) in metres: inside the face, biased toward +y (the side that leads at the angle of attack)."""
    rng = np.random.default_rng(seed)
    out = []
    while len(out) < n:
        r = RIM * 0.93 * math.sqrt(rng.uniform(0, 1))
        a = rng.uniform(0, 2 * math.pi)
        x, y = r * math.cos(a), r * math.sin(a)
        if y < 0 and rng.uniform() < 0.35:
            continue
        rad = float(np.clip(rng.lognormal(math.log(0.055), 0.45), 0.025, 0.16))
        out.append((x, y, rad))
    return out


def char_map(n: int, seed: int = 103, size: int = 2048) -> np.ndarray:
    """0 where the char is intact, 1 inside a spot (soft, ragged edge): the factor the shader mixes the under-layer with."""
    ys, xs = np.mgrid[0:size, 0:size]
    px = (xs + 0.5) / size * 2 * RIM - RIM
    py = (ys + 0.5) / size * 2 * RIM - RIM
    m = np.zeros((size, size), dtype=np.float32)
    rng = np.random.default_rng(seed + 1)
    for (x, y, rad) in spots(n, seed):
        i0, i1 = int((y - 2 * rad + RIM) / (2 * RIM) * size), int((y + 2 * rad + RIM) / (2 * RIM) * size) + 1
        j0, j1 = int((x - 2 * rad + RIM) / (2 * RIM) * size), int((x + 2 * rad + RIM) / (2 * RIM) * size) + 1
        i0, j0 = max(0, i0), max(0, j0)
        sx, sy = px[i0:i1, j0:j1] - x, py[i0:i1, j0:j1] - y
        ang = np.arctan2(sy, sx)
        wob = np.zeros_like(ang)                                   # an irregular outline: many harmonics, falling amplitudes
        for k in range(2, 15):
            wob += rng.uniform(0.05, 0.22) / k ** 0.75 * np.sin(k * ang + rng.uniform(0, 2 * math.pi))
        stretch = rng.uniform(0.6, 1.0)
        tilt = rng.uniform(0, math.pi)
        e = np.sqrt((np.cos(ang - tilt)) ** 2 + (np.sin(ang - tilt) / stretch) ** 2)
        ragged = rad * (1.0 + 0.6 * wob) / e
        d = np.sqrt(sx * sx + sy * sy)
        v = np.clip((ragged - d) / (0.12 * rad) + 0.5, 0, 1)
        m[i0:i1, j0:j1] = np.maximum(m[i0:i1, j0:j1], v)
    return m


def bolt_map(size: int = 2048) -> np.ndarray:
    ys, xs = np.mgrid[0:size, 0:size]
    px = (xs + 0.5) / size * 2 * RIM - RIM
    py = (ys + 0.5) / size * 2 * RIM - RIM
    m = np.zeros((size, size), dtype=np.float32)
    for a, r in BOLTS:
        x, y = r * math.cos(a), r * math.sin(a)
        d = np.sqrt((px - x) ** 2 + (py - y) ** 2)
        m = np.maximum(m, np.clip((0.09 - d) / 0.03, 0, 1))
    return m
