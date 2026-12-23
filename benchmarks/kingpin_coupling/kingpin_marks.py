"""EP.75. The few drawn things that stand in the scene: chalk-white force arrows, the load's column, the torch's beam. No Blender."""

from __future__ import annotations

import math

import numpy as np

from .kingpin_geom import box, merged, prism, turned


def arrow(length, width=0.030, thick=0.006):
    """A flat arrow in the y-z plane, its tip at the origin, pointing toward +y."""
    h, w = 1.25 * width, width / 2
    return prism([(-length, -0.42 * w), (-h, -0.42 * w), (-h, -w), (0.0, 0.0), (-h, w), (-h, 0.42 * w), (-length, 0.42 * w)], 0, -thick / 2, thick / 2)


def flat_arrow(length, width=0.040, thick=0.005):
    """The same, lying in the x-y plane."""
    V, F = arrow(length, width, thick)
    return V[:, [2, 1, 0]], [f[::-1] for f in F]


def arc_arrow(r=0.215, sweep=62.0, width=0.040, thick=0.005):
    """A curved arrow in the x-y plane about the origin, ahead of the pin, its tip toward +x."""
    w = width / 2
    a = np.radians(np.linspace(90 + sweep / 2, 90 - sweep / 2 + 11, 28))
    t = math.radians(90 - sweep / 2 - 4)
    out = [((r + 0.42 * w) * math.cos(q), (r + 0.42 * w) * math.sin(q)) for q in a] + [((r + w) * math.cos(a[-1]), (r + w) * math.sin(a[-1])), (r * math.cos(t), r * math.sin(t)), ((r - w) * math.cos(a[-1]), (r - w) * math.sin(a[-1]))]
    out += [((r - 0.42 * w) * math.cos(q), (r - 0.42 * w) * math.sin(q)) for q in a[::-1]]
    return prism(out, 2, 0.0, thick)


LOAD_YS = (-0.40, -0.215, 0.165, 0.335)  # the arrows' feet: on the plate, clear of the pin and its throat


def load_arrows():
    """Four arrows abreast, their tips at z = 0."""
    out = []
    for y in LOAD_YS:
        V, F = arrow(0.52, 0.088, 0.012)
        out.append((np.stack([V[:, 0], V[:, 2] + y, V[:, 1] * -1.0], 1) * (1, 1, -1) * (1, 1, 1), F))
    V, F = merged(*out)
    return V * (1, 1, -1), F


def load_column():
    """The weight itself: a wide soft slab of shade over the plate, thinning upward (its material reads z)."""
    return merged(box((-0.004, -0.47, 0.0), (0.004, -0.085, 1.70)), box((-0.004, 0.075, 0.0), (0.004, 0.405, 1.70)))


def beam(length=1.0, r0=0.020, r1=0.115):
    """The torch's light in the dust, a faint cone along -y."""
    return turned([(r0 + (r1 - r0) * t, -length * t) for t in np.linspace(0, 1, 12)][::-1], 48, axis=1)
