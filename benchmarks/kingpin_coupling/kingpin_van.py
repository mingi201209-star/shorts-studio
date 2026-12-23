"""EP.75. The 53 ft dry van as numpy meshes, whole or sawn along its centreline (the driver's half gone). No Blender.

Coupling frame: the coupler plate's face at z = 0, the kingpin at the origin, the nose ahead at NOSE_Y."""

from __future__ import annotations

import math

import numpy as np

from . import kingpin_geom as K
from .kingpin_geom import APRON_T, BOGIE_YS, KP, LEG_X, LEG_Y, LIFT, NOSE_Y, TAIL_Y, VAN_H, VAN_X, bend, bolt, box, boxes, merged, prism, tube, turned
from . import kingpin_tractor as T

Z0 = LIFT + APRON_T  # on top of the coupler plate
FLOOR = 0.140  # the deck's top
POSTS = np.arange(NOSE_Y - 0.42, TAIL_Y + 0.30, -0.4064)  # 16 in centres
ROAD = -KP[2]


def skin(half=False):
    """The side sheets, nose and roof: thin plate on its posts."""
    x, t = VAN_X, 0.004
    rows = [((x - t, TAIL_Y + 0.05, 0.115), (x, NOSE_Y - 0.075, VAN_H - 0.07)), ((-x, TAIL_Y + 0.05, 0.115), (-x + t, NOSE_Y - 0.075, VAN_H - 0.07)),
            ((-x + 0.07, NOSE_Y - 0.012, 0.115), (x - 0.07, NOSE_Y - 0.006, VAN_H - 0.07)), ((-x + 0.02, TAIL_Y + 0.05, VAN_H - 0.012), (x - 0.02, NOSE_Y - 0.03, VAN_H - 0.006))]
    V, F = boxes(rows, half)
    out = [(V, F)]
    for s in (1,) if half else (-1, 1):  # the nose's rounded corners
        a = np.linspace(0, math.pi / 2, 9)
        arc = [(s * (x - 0.075 + 0.075 * math.cos(q)), NOSE_Y - 0.080 + 0.075 * math.sin(q)) for q in a]
        inner = [(s * (x - 0.075 + 0.071 * math.cos(q)), NOSE_Y - 0.080 + 0.071 * math.sin(q)) for q in a]
        out.append(prism(arc + inner[::-1], 2, 0.115, VAN_H - 0.07))
    return merged(*out)


def posts(half=False):
    """Hat-section posts and their rivet rows on the outside, one every 16 in; the scuff band inside."""
    x, rows = VAN_X, []
    for s in (-1, 1):
        for y in POSTS:
            a, b = sorted((s * (x - 0.0005), s * (x + 0.0028)))
            rows.append(((a, y - 0.030, 0.13), (b, y + 0.030, VAN_H - 0.085)))
            a, b = sorted((s * (x - 0.030), s * (x - 0.0035)))
            rows.append(((a, y - 0.025, 0.14), (b, y + 0.025, VAN_H - 0.08)))
    for u in np.linspace(-1.02, 1.02, 6):
        rows.append(((u - 0.028, NOSE_Y - 0.0065, 0.13), (u + 0.028, NOSE_Y - 0.0035, VAN_H - 0.085)))
    return boxes(rows, half)


def rivets(half=False):
    """Domed heads down both edges of every post on the side the film sees near (the nose's too)."""
    out = []
    for s in (1,) if half else (-1,):
        for y in POSTS:
            for e in (-0.021, 0.021):
                for z in np.arange(0.19, VAN_H - 0.12, 0.125 if y > -3.5 else 0.25):
                    out.append(turned([(0.0062, 0.0), (0.0050, s * 0.0022), (0.0, s * 0.0030)], 6, (s * (VAN_X + 0.0026), y + e, z), 0))
    return merged(*out)


def rails(half=False):
    """Bottom and top side rails, the nose's lower rail and header, the rear frame's posts, sill and header."""
    x = VAN_X
    rows = []
    for s in (-1, 1):
        a, b = sorted((s * (x - 0.032), s * (x + 0.006)))
        rows += [((a, TAIL_Y + 0.02, 0.0110), (b, NOSE_Y - 0.080, 0.150)), ((a, TAIL_Y + 0.02, VAN_H - 0.090), (b, NOSE_Y - 0.080, VAN_H))]
        a, b = sorted((s * (x - 0.095), s * (x + 0.004)))
        rows.append(((a, TAIL_Y - 0.030, 0.0), (b, TAIL_Y + 0.055, VAN_H)))
    rows += [((-x + 0.06, NOSE_Y - 0.035, 0.065), (x - 0.06, NOSE_Y + 0.0, 0.150)), ((-x + 0.06, NOSE_Y - 0.035, VAN_H - 0.09), (x - 0.06, NOSE_Y, VAN_H)),
             ((-x, TAIL_Y - 0.030, 0.0), (x, TAIL_Y + 0.055, 0.135)), ((-x, TAIL_Y - 0.030, VAN_H - 0.115), (x, TAIL_Y + 0.055, VAN_H + 0.002))]
    V, F = boxes(rows, half)
    out = [(V, F)]
    for s in (1,) if half else (-1, 1):
        for z0, z1 in ((0.0110, 0.150), (VAN_H - 0.09, VAN_H)):
            a = np.linspace(0, math.pi / 2, 9)
            arc = [(s * (x - 0.080 + 0.086 * math.cos(q)), NOSE_Y - 0.080 + 0.082 * math.sin(q)) for q in a]
            inner = [(s * (x - 0.080 + 0.040 * math.cos(q)), NOSE_Y - 0.080 + 0.040 * math.sin(q)) for q in a]
            out.append(prism(arc + inner[::-1], 2, z0 + (0.054 if z0 < 1 else 0), z1))
    return merged(*out)


def beams(half=False):
    """The floor's cross members: C-sections a foot apart, standing on the coupler plate over the pin, and the bolster round it."""
    out = []
    ys = np.arange(NOSE_Y - 0.10, TAIL_Y + 0.2, -0.3048)
    x1 = VAN_X - 0.034
    x0 = 0.0 if half else -x1
    for y in ys:
        z0, z1, w, t = Z0 + 0.0002, FLOOR - 0.030, 0.045, 0.005
        out.append(prism([(y, z0), (y + w, z0), (y + w, z0 + t), (y + t, z0 + t), (y + t, z1 - t), (y + w, z1 - t), (y + w, z1), (y, z1)], 0, x0, x1))
    rows = [((sx - 0.006, -1.38, Z0), (sx + 0.006, NOSE_Y - 0.06, FLOOR - 0.032)) for sx in (-0.42, -0.155, 0.155, 0.42)]
    out.append(boxes(rows, half))
    return merged(*out)


def deck(half=False):
    """Laminated oak planks across the beams, a hair apart."""
    e = np.linspace(-VAN_X + 0.034, VAN_X - 0.034, 9)
    return boxes([((a + 0.0008, TAIL_Y + 0.05, FLOOR - 0.0298), (b - 0.0008, NOSE_Y - 0.014, FLOOR)) for a, b in zip(e, e[1:])], half)


def cargo(half=True):
    """Pallets of cartons standing on the deck near the nose: what the trailer weighs. {wood, carton, tape}"""
    rng = np.random.default_rng(75)
    wood, carton, tape = [], [], []
    for y1 in (NOSE_Y - 0.10, NOSE_Y - 1.38, NOSE_Y - 2.66, NOSE_Y - 3.94):
        for x0, x1 in ((0.012, 1.10),) if half else ((-1.16, -0.02), (0.02, 1.16)):
            y0, z = y1 - 1.18, FLOOR + LIFT
            wood += [((x0, y0, z), (x1, y0 + 0.09, z + 0.022)), ((x0, (y0 + y1) / 2 - 0.045, z), (x1, (y0 + y1) / 2 + 0.045, z + 0.022)), ((x0, y1 - 0.09, z), (x1, y1, z + 0.022))]
            wood += [((x0 + u * (x1 - x0 - 0.045), y0, z + 0.022), (x0 + u * (x1 - x0 - 0.045) + 0.045, y1, z + 0.108)) for u in (0, 0.5, 1)]
            wood += [((x0, y, z + 0.108), (x1, y + 0.118, z + 0.127)) for y in np.linspace(y0, y1 - 0.118, 7)]
            zb = z + 0.1272
            for layer in range(5):
                h = 0.335
                for i in range(3):
                    for j in range(2):
                        a, b = x0 + 0.006 + i * (x1 - x0 - 0.012) / 3, y0 + 0.006 + j * (y1 - y0 - 0.012) / 2
                        q = rng.uniform(0.001, 0.005, 4)
                        lo = (a + q[0], b + q[1], zb + 0.0002)
                        hi = (a + (x1 - x0 - 0.012) / 3 - q[2], b + (y1 - y0 - 0.012) / 2 - q[3], zb + h)
                        carton.append((lo, hi))
                        m = (lo[1] + hi[1]) / 2
                        tape.append(((lo[0] - 0.0004, m - 0.024, hi[2] - 0.085), (lo[0] + 0.0004, m + 0.024, hi[2] - 0.0002)))
                zb += h
    return {"wood": boxes(wood), "carton": boxes(carton), "tape": boxes(tape)}


def rear():
    """Swing doors with their seals' gap, four lock rods in keepers, hinges, handles. {door, hardware, seal}"""
    y = TAIL_Y - 0.018
    door = boxes([((-1.198, y, 0.140), (-0.008, y + 0.030, VAN_H - 0.120)), ((0.008, y, 0.140), (1.198, y + 0.030, VAN_H - 0.120))])
    seal = boxes([((-1.2, y + 0.006, 0.136), (1.2, y + 0.028, VAN_H - 0.114))])
    hw = []
    for x in (-0.82, -0.30, 0.30, 0.82):
        hw.append(tube([(x, y - 0.026, 0.085), (x, y - 0.026, VAN_H - 0.070)], 0.0135, 14))
        hw += [box((x - 0.045, y - 0.016, z - 0.030), (x + 0.045, y + 0.001, z + 0.030)) for z in (0.25, 0.80, 1.45, 2.10, VAN_H - 0.22)]
        hw += [box((x - 0.024, y - 0.044, z - 0.016), (x + 0.024, y - 0.006, z + 0.016)) for z in (0.25, 0.80, 1.45, 2.10, VAN_H - 0.22)]
        hw += [box((x - 0.035, y - 0.045, z - 0.03), (x + 0.035, y + 0.002, z + 0.03)) for z in (0.09, VAN_H - 0.075)]
        s = 1 if x < 0 else -1
        hw.append(tube(bend([(x, y - 0.034, 0.62), (x + s * 0.06, y - 0.048, 0.62), (x + s * 0.36, y - 0.040, 0.60)], 0.02, 5), 0.0095, 10))
        hw.append(box((x + s * 0.30 - 0.03, y - 0.032, 0.565), (x + s * 0.30 + 0.03, y + 0.001, 0.640)))
    for s in (-1, 1):
        for z in np.linspace(0.28, VAN_H - 0.28, 5):
            a, b = sorted((s * 1.075, s * 1.262))
            hw += [box((a, y - 0.010, z - 0.030), (b, y - 0.002, z + 0.030)), tube([(s * 1.206, y - 0.016, z - 0.045), (s * 1.206, y - 0.016, z + 0.045)], 0.012, 12)]
    return {"door": door, "seal": seal, "hardware": merged(*hw)}


def underride():
    """The rear guard: two posts and its beam."""
    y, z = TAIL_Y + 0.02, ROAD + 0.50
    return merged(*[box((s * 0.46 - 0.04, y - 0.03, z), (s * 0.46 + 0.04, y + 0.045, 0.004)) for s in (-1, 1)], box((-1.20, y - 0.065, z - 0.05), (1.20, y + 0.028, z + 0.055)),
                  *[tube([(s * 0.46, y + 0.02, z + 0.12), (s * 0.46, y + 0.56, 0.0)], 0.022, 10) for s in (-1, 1)], *[box((s * 0.46 - 0.05, y + 0.50, -0.004), (s * 0.46 + 0.05, y + 0.62, Z0 + 0.004)) for s in (-1, 1)])


def bogie():
    """The sliding tandem's box rails and hangers under the beams, their cups over the air springs, and the flap irons."""
    y0, y1 = BOGIE_YS[1] - 0.95, BOGIE_YS[0] + 1.05
    out = [box((s * 0.46 - 0.045, y0, -0.115), (s * 0.46 + 0.045, y1, Z0 + 0.0004)) for s in (-1, 1)]
    out += [box((-0.46, y - 0.04, -0.100), (0.46, y + 0.04, -0.030)) for y in (y0 + 0.1, sum(BOGIE_YS) / 2, y1 - 0.1)]
    z = K.AXLE_Z + ROAD
    for y in BOGIE_YS:
        out += [turned([(0.135, -0.230), (0.135, -0.118), (0.110, -0.1145)], 32, (s * 0.46, y, 0)) for s in (-1, 1)]
        for s in (-1, 1):
            out.append(prism([(y + 0.36, -0.114), (y + 0.52, -0.114), (y + 0.48, z + 0.02), (y + 0.42, z + 0.02)], 0, s * 0.46 - 0.035, s * 0.46 + 0.035))
            out.append(box((s * 0.46 - 0.024, y + 0.05, z - 0.03), (s * 0.46 + 0.024, y + 0.46, z + 0.045)))
    fy = BOGIE_YS[1] - 0.66
    out += [tube(bend([(s * 0.44, fy + 0.02, -0.07), (s * 0.70, fy + 0.02, -0.07), (s * 1.24, fy + 0.02, -0.09)], 0.05, 6), 0.013, 10) for s in (-1, 1)]
    return merged(*out)


def bogie_axles():
    return T.dead_axles(BOGIE_YS, K.AXLE_Z + ROAD)


def bogie_springs():
    return T.air_springs(BOGIE_YS, -0.130, K.AXLE_Z + ROAD)


def flaps():
    return T.mud_flaps(BOGIE_YS[1] - 0.66 + 0.02, ROAD + 0.17, -0.078)


def gear():
    """The landing gear's outer legs, their braces up to the beams, the cross shaft and the crank on the driver's side."""
    out = []
    for s in (-1, 1):
        x, y = s * LEG_X, LEG_Y
        out.append(box((x - 0.058, y - 0.058, -0.66), (x + 0.058, y + 0.058, Z0 + 0.0004)))
        out.append(box((x - 0.075, y - 0.17, -0.012), (x + 0.075, y + 0.17, Z0 + 0.0006)))
        out += [tube([(x, y, -0.50), (x, y - 0.62, Z0 + 0.004)], 0.021, 10), tube([(x, y, -0.46), (x - s * 0.44, y, Z0 + 0.004)], 0.021, 10)]
        out.append(box((x - 0.075, y - 0.075, -0.30), (x + 0.075, y + 0.075, -0.16)))
    out.append(tube([(-LEG_X, LEG_Y, -0.23), (LEG_X, LEG_Y, -0.23)], 0.017, 12))
    out.append(tube(bend([(-LEG_X - 0.07, LEG_Y, -0.23), (-1.02, LEG_Y, -0.23), (-1.02, LEG_Y + 0.02, -0.46), (-1.13, LEG_Y + 0.02, -0.46)], 0.025, 5), 0.0095, 10))
    return merged(*out)


FOOT = -0.86  # the feet's soles when the legs are wound right up


def legs():
    """The inner legs and their feet, wound up (posed lower by the legs' extension)."""
    out = []
    for s in (-1, 1):
        x, y = s * LEG_X, LEG_Y
        out.append(box((x - 0.0578, y - 0.0578, FOOT + 0.05), (x + 0.0578, y + 0.0578, -0.10)))
        out += [box((x - 0.13, y - 0.13, FOOT), (x + 0.13, y + 0.13, FOOT + 0.014)), box((x - 0.045, y - 0.075, FOOT + 0.013), (x + 0.045, y + 0.075, FOOT + 0.060))]
    return merged(*out)


def lamps():
    """Unlit red markers in the rear sill and header, amber ones along the rail. {red, amber}"""
    y = TAIL_Y - 0.030
    disc = lambda x, z, r=0.050: turned([(r, 0.0), (r, -0.010), (r * 0.8, -0.016), (0.0, -0.018)][::-1], 28, (x, y, z), 1)
    red = [disc(s * u, 0.068) for s in (-1, 1) for u in (1.17, 1.03, 0.89)] + [disc(u, VAN_H - 0.058, 0.026) for u in (-0.30, 0.0, 0.30)] + [disc(s * 1.21, VAN_H - 0.058, 0.026) for s in (-1, 1)]
    amber = []
    for yy in (NOSE_Y - 0.55, -6.6):
        for s in (-1, 1):
            amber.append(turned([(0.030, 0.0), (0.030, s * 0.009), (0.0, s * 0.013)], 24, (s * (VAN_X + 0.006), yy, 0.080), 0))
    return {"red": merged(*red), "amber": merged(*amber)}


def tape():
    """The conspicuity strip along the bottom rails and across the doors: bars of dull red and grey, a foot and seven inches long. {red, grey}"""
    red, grey, y = [], [], NOSE_Y - 1.0
    while y > TAIL_Y + 0.5:
        for s in (-1, 1):
            a, b = sorted((s * (VAN_X + 0.0059), s * (VAN_X + 0.0064)))
            red.append(((a, y - 0.28, 0.058), (b, y, 0.108)))
            grey.append(((a, y - 0.46, 0.058), (b, y - 0.28, 0.108)))
        y -= 0.92
    for x in np.arange(-1.15, 1.0, 0.46):
        red.append(((x, TAIL_Y - 0.0304, 0.012), (x + 0.28, TAIL_Y - 0.0299, 0.030)))
        grey.append(((x + 0.28, TAIL_Y - 0.0304, 0.012), (x + 0.46, TAIL_Y - 0.0299, 0.030)))
    return {"red": boxes(red), "grey": boxes(grey)}
