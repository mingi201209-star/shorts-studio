"""EP.71. Dimensions in metres. Identical straight bevels cut on 45 degree pitch cones.

The educational model uses rounded periodic flanks, not production tooth tooling.
All four pitch cones share one apex. Index each pinion by half a tooth.
"""
import math
from math import cos, sin, pi, tau

TEETH = 16
SAMPLES = 16
PITCH = tau / TEETH
INNER, OUTER = .044, .065
BACK = .055
PIN = .007
SHAFT = .012
ARM = .009
BUSH = .00015
TRACK, TURN, RADIUS = 1.56, 3.6, .31


def polar(angle):
    return pi / 4 + .057 * cos(TEETH * angle) - .0032


def lathe(section, n=96):
    """Ring cross-section (radius, axial distance). The shaft bore is real."""
    verts, faces = [], []
    for i in range(n):
        a = tau * i / n
        profile = section(a) if callable(section) else section
        k = len(profile)
        for j, (r, z) in enumerate(profile):
            verts.append((r * cos(a), r * sin(a), z))
            m = (i + 1) % n
            h = (j + 1) % k
            faces.append((i*k+j, m*k+j, m*k+h, i*k+h))
    return verts, faces


def gear(bore):
    def profile(a):
        t = polar(a)
        return [(bore, .032), (.022, .032), (INNER*sin(t), INNER*cos(t)),
                (OUTER*sin(t), OUTER*cos(t)), (.042, .052), (.039, BACK),
                (.026, BACK), (.024, .053), (.018, .053), (.016, BACK), (bore, BACK)]
    return lathe(profile, TEETH * SAMPLES)


def flank_clearance():
    """Sample a complete pitch. Map the top tooth surface into its mate's polar frame."""
    import numpy as np
    phase = np.linspace(0, PITCH, 129)[:, None]
    a = np.linspace(-.55, .55, 1501)[None, :]
    def face(t):
        return pi / 4 + .057 * np.cos(TEETH*t) - .0032
    phi = face(a - phase)
    b = np.arctan2(np.sin(a)*np.sin(phi), np.cos(phi))
    margin = np.arccos(np.cos(a)*np.sin(phi)) - face(b - phase - PITCH/2)
    return float(INNER*margin.min()), float(INNER*margin.min(axis=1).max())
