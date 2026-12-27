"""EP.75. Where the film happens. The highway: a long left bend of worn asphalt with its painted lines, a gravel shoulder, a W-beam
guardrail, dry verge, a line of trees, poles and wires, a sign gantry and hazy hills. The yard: a worn concrete apron in front of a
warehouse with another trailer parked beyond. The studio: a black slab before a dark curved wall.

The highway is laid out straight (x to the right of the rig's lane, y along it) and then bent on kingpin_rig.on_curve; its materials
read the straight layout, so lines, tracks and cracks follow the bend."""

from __future__ import annotations

import math

import numpy as np

import bpy
from mathutils import Matrix

from benchmarks.cv_boot import cv_boot_road as CR
from benchmarks.doorhandle import door_real as R
from benchmarks.wheel_off import wheel_set as WS
from benchmarks.wheel_off import wheel_world as WW

from . import kingpin_rig as rig
from . import kingpin_set as TS

LANE = 3.66  # 12 ft
EDGE_LINE, DASH, CENTRE = LANE / 2, -LANE / 2, -1.5 * LANE
PAVED = (-3 * LANE - EDGE_LINE + LANE / 2 - 0.6, 4.35)
RAIL_X = 4.62  # the beam's face
Y0, Y1 = -520.0, 760.0
HAZE = dict(reach=5200.0, colour=(0.60, 0.66, 0.74))
M, _l, _n, tex, mul = WW._math, WS._l, WS._n, TS.tex, TS.mul


def ground_z(x, y):
    """The verge falls to a shallow ditch, then rolls away."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    d = np.where(x > 0, x - PAVED[1], PAVED[0] - x)
    ditch = -0.42 * np.exp(-((d - 5.2) / 2.3) ** 2) - 0.03 * np.clip(d, 0, 1.5)
    roll = 1.6 * np.sin(x * 0.011 + 1.0) * np.sin(y * 0.0073) * np.clip((d - 15) / 60, 0, 1) + np.clip(d - 40, 0, None) * 0.008
    return ditch + roll


def haze(mt, reach=None):
    return CR._haze(mt, reach or HAZE["reach"], HAZE["colour"])


def flat(mt):
    """Where a point lay before the road was bent."""
    n = _n(mt, "ShaderNodeAttribute")
    n.attribute_name = "flat"
    return n.outputs["Vector"]


def bend(o):
    """Bends an object's own mesh onto the curve and remembers where each point lay."""
    me = o.data
    co = np.empty(3 * len(me.vertices), np.float32)
    me.vertices.foreach_get("co", co)
    me.attributes.new("flat", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", co)
    q = co.reshape(-1, 3).astype(float)
    a, r = q[:, 1] / rig.CURVE_R, rig.CURVE_R + q[:, 0]
    me.vertices.foreach_set("co", np.stack([r * np.cos(a) - rig.CURVE_R, r * np.sin(a), q[:, 2]], 1).astype(np.float32).ravel())
    me.update()


def stand(x, y, z=0.0):
    """A thing's place on the bent road."""
    u, v, a = rig.on_curve(y, x)
    return Matrix.Translation((u, v, z)) @ Matrix.Rotation(a, 4, "Z")


def between(mt, v, lo, hi, soft=0.012):
    """1 inside [lo, hi], soft at both edges."""
    return mul(mt, WW._ramp(mt, v, lo - soft, lo + soft), WW._ramp(mt, v, hi + soft, hi - soft))


def pavement():
    """The scans under everything: two cuts of old asphalt, wheel-polished tracks, oil down the middle, sealed cracks, a stone's
    worth of dust at the edge; the lines are worn paint that lets the stones through."""
    mt = R.pbr("Highway asphalt", (0.09, 0.09, 0.09), 0.85)
    co = flat(mt)
    xyz = WW._sep(mt, co)
    x, y = xyz[0], xyz[1]
    big = WW._ramp(mt, WW._noise(mt, co, 0.21, 4.0), 0.36, 0.64)
    d1, d2 = tex(mt, "asphalt_02", "diff", co, 2.1), tex(mt, "worn_asphalt", "diff", co, 1.7, turn=(0, 0, 0.7))
    col = WW._mix(mt, mul(mt, big, 0.55), WW._hsv(mt, d1, s=0.45, v=1.15), WW._hsv(mt, d2, s=0.30, v=1.25))
    col = WW._scale_rgb(mt, col, WW._ramp(mt, WW._noise(mt, co, 0.6, 6.0, 0.62), 0.28, 0.74, 0.78, 1.14))
    track = None
    for lane in (0.0, -LANE, -2 * LANE, -3 * LANE):
        for s in (-0.95, 0.95):
            q = WW._ramp(mt, M(mt, "ABSOLUTE", M(mt, "SUBTRACT", x, lane + s)), 0.48, 0.10)
            track = q if track is None else M(mt, "MAXIMUM", track, q)
    col = WW._scale_rgb(mt, col, WW._ramp(mt, track, 0.0, 1.0, 1.0, 0.80))
    oil = None
    for lane in (0.0, -LANE, -2 * LANE, -3 * LANE):
        q = WW._ramp(mt, M(mt, "ABSOLUTE", M(mt, "SUBTRACT", x, lane)), 0.42, 0.05)
        oil = q if oil is None else M(mt, "MAXIMUM", oil, q)
    col = WW._mix(mt, mul(mt, oil, WW._ramp(mt, WW._noise(mt, co, 1.9, 5.0, 0.66), 0.42, 0.72), 0.55), col, (0.022, 0.021, 0.020))
    wob = mul(mt, M(mt, "SUBTRACT", WW._noise(mt, co, 1.1, 5.0, 0.62), 0.5), 0.55)
    crack = None
    for a, b in (((-1.86, Y0), (-1.80, Y1)), ((1.62, Y0), (1.72, Y1)), ((-5.6, Y0), (-5.4, Y1))):
        q = CR._segment(mt, xyz, a, b)
        crack = q if crack is None else M(mt, "MINIMUM", crack, q)
    every = M(mt, "ABSOLUTE", M(mt, "SUBTRACT", M(mt, "PINGPONG", M(mt, "ADD", y, wob), 6.1), 3.0))  # cross joints about every 12 m
    crack = M(mt, "MINIMUM", M(mt, "ADD", crack, M(mt, "ABSOLUTE", mul(mt, wob, 0.10))), every)
    tar = mul(mt, WW._ramp(mt, M(mt, "SUBTRACT", crack, mul(mt, WW._noise(mt, co, 7.0, 3.0), 0.045)), 0.010, 0.0), WW._ramp(mt, WW._noise(mt, co, 0.35, 3.0), 0.40, 0.52, 0.0, 1.0))
    dust = WW._ramp(mt, M(mt, "ADD", x, mul(mt, WW._noise(mt, co, 0.9, 6.0, 0.66), 1.6)), EDGE_LINE + 1.0, PAVED[1] + 0.9, 0.0, 0.85)
    grit = WW._hsv(mt, tex(mt, "gravel_floor_02", "diff", co, 1.3), s=0.8, v=0.85)
    col = WW._mix(mt, dust, col, grit)
    # paint
    worn = WW._ramp(mt, WW._bw(mt, d1), 0.035, 0.120, 0.35, 0.92)
    worn = mul(mt, worn, WW._ramp(mt, WW._noise(mt, co, 2.7, 6.0, 0.70), 0.30, 0.58, 0.30, 1.0))
    far = between(mt, x, -3 * LANE - EDGE_LINE + 0.0, -3 * LANE - EDGE_LINE + 0.12)
    dash = mul(mt, M(mt, "MAXIMUM", between(mt, x, DASH - 0.055, DASH + 0.055), between(mt, x, DASH - 2 * LANE - 0.055, DASH - 2 * LANE + 0.055)),
               WW._ramp(mt, M(mt, "PINGPONG", y, 6.1), 1.55, 1.50))  # 10 ft of paint, 30 ft of gap
    white = M(mt, "MAXIMUM", M(mt, "MAXIMUM", between(mt, x, EDGE_LINE - 0.06, EDGE_LINE + 0.06), far), dash)
    yellow = M(mt, "MAXIMUM", between(mt, x, CENTRE - 0.16, CENTRE - 0.055), between(mt, x, CENTRE + 0.055, CENTRE + 0.16))
    col = WW._mix(mt, mul(mt, white, worn), col, (0.60, 0.59, 0.56))
    col = WW._mix(mt, mul(mt, yellow, worn), col, (0.50, 0.315, 0.055))
    col = WW._mix(mt, tar, col, (0.012, 0.012, 0.0125))
    r = WW._ramp(mt, WW._bw(mt, tex(mt, "asphalt_02", "rough", co, 2.1)), 0.2, 0.95, 0.66, 0.94)
    r = M(mt, "SUBTRACT", r, M(mt, "ADD", mul(mt, track, 0.13), mul(mt, tar, 0.25)))
    nor = WW._normal_map(mt, tex(mt, "asphalt_02", "nor_gl", co, 2.1), 1.0)
    return haze(TS.finish(mt, col, r, None, nor))


def verge_mat():
    """Gravel spilling off the shoulder into dry grass, greener in the ditch, paler fields far off."""
    mt = R.pbr("Verge", (0.12, 0.10, 0.05), 0.95)
    co = flat(mt)
    xyz = WW._sep(mt, co)
    big = WW._ramp(mt, WW._noise(mt, co, 0.17, 5.0, 0.62), 0.36, 0.64)
    dry, green = WW._hsv(mt, tex(mt, "withered_grass", "diff", co, 2.4), s=1.0, v=0.62), WW._mix(mt, 0.62, WW._hsv(mt, tex(mt, "sparse_grass", "diff", co, 2.9), s=1.1, v=0.50), (0.075, 0.088, 0.030))
    col = WW._mix(mt, big, dry, green)
    out = M(mt, "MAXIMUM", M(mt, "SUBTRACT", xyz[0], PAVED[1]), M(mt, "SUBTRACT", PAVED[0], xyz[0]))
    edge = M(mt, "ADD", out, mul(mt, M(mt, "SUBTRACT", WW._noise(mt, co, 0.9, 6.0, 0.66), 0.5), 1.8))
    col = WW._mix(mt, WW._ramp(mt, edge, 1.5, 0.7), col, WW._hsv(mt, tex(mt, "gravel_floor_02", "diff", co, 1.3), s=0.85, v=0.90))
    crops = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 0.006, 3.0), 0.44, 0.50), (0.150, 0.118, 0.056), (0.060, 0.072, 0.030))
    col = WW._mix(mt, WW._ramp(mt, out, 45.0, 90.0, 0.0, 0.85), col, crops)
    return haze(TS.finish(mt, col, 0.95, None, WW._normal_map(mt, WW._mix(mt, big, tex(mt, "withered_grass", "nor_gl", co, 2.4), tex(mt, "sparse_grass", "nor_gl", co, 2.9)), 1.0)))


def beam():
    """The W-beam's section (x toward the road is minus, z up), 310 mm deep, 83 mm proud, 3 mm thick."""
    half = [(0.000, 0.155), (-0.010, 0.150), (-0.024, 0.138), (-0.074, 0.112), (-0.083, 0.098), (-0.083, 0.070), (-0.074, 0.056), (-0.022, 0.026), (-0.010, 0.012), (-0.008, 0.0)]
    front = half + [(x, -z) for x, z in half[-2::-1]]
    return front, [(x + 0.0032, z) for x, z in front]


def guardrail(Mt, out, x=RAIL_X, y0=-200.0, y1=330.0, pitch=1.905, flip=False):
    s = -1 if flip else 1
    f, b = beam()
    ys = np.arange(y0, y1, pitch / 2)
    n, m = len(ys), len(f)
    sag = 0.006 * np.sin(ys * 0.71) + 0.004 * np.sin(ys * 1.93 + 1)
    V = np.concatenate([np.stack([np.full(m, x) + s * np.array(sec)[:, 0] + s * 0.0 + q, np.full(m, y), np.array(sec)[:, 1] + 0.555 + q], 1) for sec in (f, b) for y, q in zip(ys, sag)])
    i, k = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij")
    a = (i * m + k).ravel()
    F = np.concatenate([np.stack([a, a + 1, a + m + 1, a + m], 1), np.stack([a, a + m, a + m + 1, a + 1], 1) + n * m])
    out.append(WW.quads_obj("Guardrail beam", V, F, [Mt["galv"]], "scenery"))
    posts, bolts, rng = [], [], np.random.default_rng(6)
    for y in np.arange(y0, y1 - 1, pitch):
        lean = rng.normal(0, 0.006)
        px = x + s * 0.155
        posts.append(WW.merge_quads([WW.box_mesh((px + s * -0.003 - 0.075, y - 0.050, -0.35), (px + 0.075, y - 0.044, 0.715)), WW.box_mesh((px - 0.075, y + 0.044, -0.35), (px + 0.075, y + 0.050, 0.715)), WW.box_mesh((px - 0.003, y - 0.045, -0.35), (px + 0.003, y + 0.045, 0.715))]))
        lo, hi = sorted((x + s * 0.004, x + s * 0.080))
        posts.append(WW.box_mesh((lo, y - 0.075, 0.385), (hi, y + 0.075, 0.725)))
        bolts.append(WW.cyl_mesh((x - s * 0.018 + lean, y, 0.545), 0.019, 0.019, 0.020, 8))
    V, F = WW.merge_quads(posts)
    out.append(WW.quads_obj("Guardrail posts", V, F, [Mt["galv"]], "scenery", smooth=False))
    laps = [WW.box_mesh((x - s * 0.0885 if s > 0 else x + 0.080, y - 0.16, 0.627), (x - s * 0.080 if s > 0 else x + 0.0885, y + 0.16, 0.655)) for y in np.arange(y0 + 0.95, y1, 3.81)]
    out.append(WW.quads_obj("Guardrail laps", *WW.merge_quads(laps + bolts), [Mt["galv"]], "scenery", smooth=False))


def tufts(out):
    """Dry and green grass along the right-hand verge: one 12 m tile of blades, repeated."""
    rng = np.random.default_rng(4)
    n = 5200
    x = PAVED[1] + 0.75 + 9.0 * rng.random(n) ** 1.5
    y = rng.uniform(0, 12.0, n)
    tall = (0.06 + 0.20 * rng.random(n) ** 2) * (0.55 + np.minimum(1.0, (x - PAVED[1]) / 3.0))
    dry = rng.random(n) < 0.62
    V, F, C = [], [], []
    for i in range(n):
        for _ in range(7):
            a, r, h = rng.uniform(0, 6.283), 0.05 * math.sqrt(rng.random()), tall[i] * rng.uniform(0.55, 1.15)
            bx, by = x[i] + r * math.cos(a), y[i] + r * math.sin(a)
            z = float(ground_z(bx, 0.0)) - 0.01
            lx, ly, w = 0.5 * h * rng.normal(), 0.5 * h * rng.normal(), 0.0042 * rng.uniform(0.8, 1.5)
            wx, wy, k = -math.sin(a) * w, math.cos(a) * w, len(V)
            V += [(bx - wx, by - wy, z), (bx + wx, by + wy, z), (bx + 0.45 * lx + 0.7 * wx, by + 0.45 * ly + 0.7 * wy, z + 0.62 * h), (bx + 0.45 * lx - 0.7 * wx, by + 0.45 * ly - 0.7 * wy, z + 0.62 * h), (bx + lx, by + ly, z + h)]
            F += [(k, k + 1, k + 2, k + 3), (k + 3, k + 2, k + 4)]
            C += [0 if dry[i] else 1] * 2
    mats = []
    for name, c in (("Dry grass blade", (0.215, 0.165, 0.080)), ("Green grass blade", (0.066, 0.080, 0.030))):
        m = R.pbr(name, c, 0.75)
        R.bsdf(m).inputs["Specular IOR Level"].default_value = 0.25
        mats.append(m)
    src = WW.quads_obj("Verge grass", V, F, mats, "scenery", fmat=C)
    for k in range(-14, 24):
        o = src if k == -14 else bpy.data.objects.new(f"Verge grass {k}", src.data)
        if k != -14:
            bpy.context.collection.objects.link(o)
            o["part"] = "scenery"
        o.matrix_basis = stand(0.0, 12.0 * k)
        out.append(o)


def tree_patterns(out) -> list:
    """Four trees, kept underground; every tree is one of them."""
    mats = [haze(R.pbr("Tree bark", (0.050, 0.041, 0.032), 0.9))]
    for name, c in (("Leaves in the sun", (0.052, 0.070, 0.022)), ("Leaves in shade", (0.026, 0.038, 0.015))):
        m = R.pbr(name, c, 0.8)
        R.bsdf(m).inputs["Specular IOR Level"].default_value = 0.2
        mats.append(haze(m))
    src = []
    for seed, squat, n in ((3, 1.0, 4200), (8, 1.2, 4200), (15, 0.8, 3000), (21, 1.6, 3000)):
        V, F, C = CR.tree_mesh(seed, squat, n)
        o = WW.quads_obj(f"Tree pattern {seed}", V, F, mats, "scenery", fmat=C, smooth=False)
        o.location = (0, -5000.0, -200.0)
        src.append(o)
        out.append(o)
    return src


def plant(out, src, i, k, m, h, turn):
    o = bpy.data.objects.new(f"Tree {i}", src[k].data)
    bpy.context.collection.objects.link(o)
    o.matrix_basis = m @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Diagonal((h, h, h, 1.0))
    o["part"] = "scenery"
    out.append(o)


def trees(out, src):
    rng = np.random.default_rng(31)
    spots = []
    for y in np.arange(-300, 740, 5.0):  # the tree line on the right, thick and thin, and a farther one on the left
        d = 58 + 22 * math.sin(y * 0.013) + 9 * math.sin(y * 0.041 + 1)
        for _ in range(3):
            if rng.random() < 0.74:
                spots.append((d + rng.normal(0, 8), y + rng.normal(0, 3), int(rng.integers(0, 3)), rng.uniform(6.5, 13.0)))
        if rng.random() < 0.7:
            spots.append((-78 + 14 * math.sin(y * 0.017) + rng.normal(0, 6), y, int(rng.integers(0, 3)), rng.uniform(6.0, 12.0)))
        if rng.random() < 0.22:
            spots.append((rng.uniform(17, 34), y, 3, rng.uniform(1.0, 2.6)))
    for i, (x, y, k, h) in enumerate(spots):
        plant(out, src, i, k, stand(x, y, float(ground_z(x, y)) - 0.05), h, rng.uniform(0, 6.28))


def hills(out):
    """Three wooded ranges all the way round, and the plain they stand on."""
    mt = haze(_hill_mat(), 4300.0)
    for far, high, seed in ((1500.0, 120.0, 2), (3300.0, 300.0, 9)):
        rng = np.random.default_rng(seed)
        th, ts = np.linspace(0, 2 * math.pi, 420), np.linspace(0, 1, 14)
        ph = rng.uniform(0, 6.28, 9)
        ridge = sum(np.sin(th * n + p) * a for n, p, a in zip((2, 3, 5, 9, 16, 27, 41, 67, 103), ph, (1, 0.8, 0.5, 0.35, 0.18, 0.10, 0.06, 0.03, 0.02)))
        ridge = high * (0.62 + 0.20 * ridge)
        A, Tt = np.meshgrid(th, ts, indexing="ij")
        wob = 0.05 * np.sin(A * 14 + 5 * Tt) + 0.03 * np.sin(A * 40 + 9 * Tt)
        Z = ridge[:, None] * np.clip(np.sin(Tt * math.pi / 2) ** 1.4 * (1 + wob * (1 - Tt)), 0, None) - 9
        q = far + 900 * Tt
        out.append(WW.grid_obj(f"Hills {seed}", q * np.cos(A), q * np.sin(A), Z, [mt], "scenery"))
    out.append(WW.rects_obj("Plain", [(-5200, 5200, -5200, 5200)], -7.0, [mt], "scenery"))


def _hill_mat():
    mt = R.pbr("Wooded hills", (0.05, 0.05, 0.03), 0.97)
    co = WW._co(mt)
    grass = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 0.0022, 5.0), 0.38, 0.62), (0.060, 0.066, 0.030), (0.120, 0.098, 0.052))
    wood = WW._ramp(mt, WW._noise(mt, co, 0.0034, 9.0, 0.68), 0.42, 0.50)
    return TS.finish(mt, WW._mix(mt, wood, grass, (0.022, 0.031, 0.017)), 0.97)


def poles(out, x=15.5, span=44.0, top=9.8):
    wood, iron, pots, wires, tips = [], [], [], [], []
    for y in np.arange(-300.0, 700.0, span):
        z = float(ground_z(x, y))
        wood += [WW.cyl_mesh((x, y, z - 0.6), 0.165, 0.105, top + 0.6, 18), WW.box_mesh((x - 1.20, y - 0.17, z + top - 0.68), (x + 1.20, y - 0.06, z + top - 0.56))]
        iron += [WW.tube_mesh([(x + s * 0.72, y - 0.18, z + top - 0.65), (x + s * 0.05, y - 0.15, z + top - 1.34)], 0.018, 5) for s in (-1, 1)]
        row = [(x + dx, y - (0.115 if dx else 0.0), z + top - (0.56 if dx else 0.0)) for dx in (-1.08, 0.0, 1.08)]
        pots += [WW.cyl_mesh((a, b, c), 0.055, 0.035, 0.20, 12) for a, b, c in row]
        tips.append([(a, b, c + 0.21) for a, b, c in row])
        if len(tips) % 3 == 2:
            iron += [WW.cyl_mesh((x - 0.40, y, z + top - 2.45), 0.235, 0.235, 0.85, 20), WW.cyl_mesh((x - 0.40, y, z + top - 1.60), 0.245, 0.10, 0.07, 20)]
    for k in range(3):
        pts = []
        for a, b in zip(tips, tips[1:]):
            for t in np.linspace(0, 1, 13)[:-1]:
                p = np.asarray(a[k]) * (1 - t) + np.asarray(b[k]) * t
                p[2] -= 0.7 * 4 * t * (1 - t)
                pts.append(p)
        wires.append(WW.tube_mesh(pts, 0.011, 4))
    mats = {"w": haze(WW.pole_wood("Power pole wood")), "i": haze(R.pbr("Weathered pole iron", (0.17, 0.17, 0.165), 0.55, 0.8)), "p": haze(R.pbr("Brown glazed insulator", (0.060, 0.028, 0.018), 0.2)), "l": haze(R.pbr("Weathered conductor", (0.07, 0.07, 0.07), 0.6, 0.5))}
    for name, q, m in (("Power poles", wood, "w"), ("Pole ironwork", iron, "i"), ("Pole insulators", pots, "p"), ("Power wires", wires, "l")):
        out.append(WW.quads_obj(name, *WW.merge_quads(q), [mats[m]], "scenery", smooth=name != "Pole ironwork"))


def gantry(Mt, out, y=215.0):
    """A sign bridge far ahead: a lattice beam on two posts, its boards seen from the back or too far to read, so left plain."""
    q = []
    x0, x1 = PAVED[0] - 1.2, PAVED[1] + 1.6
    for x in (x0, x1):
        q += [WW.cyl_mesh((x, y, -0.3), 0.17, 0.15, 7.9, 16)]
    for z in (6.2, 7.3):
        for dy in (-0.35, 0.35):
            q.append(WW.tube_mesh([(x0, y + dy, z), (x1, y + dy, z)], 0.055, 8))
    xs = np.arange(x0, x1, 1.05)
    for a, b in zip(xs, xs[1:]):
        for dy in (-0.35, 0.35):
            q.append(WW.tube_mesh([(a, y + dy, 6.2), ((a + b) / 2, y + dy, 7.3), (b, y + dy, 6.2)], 0.028, 6))
    out.append(WW.quads_obj("Sign gantry", *WW.merge_quads(q), [Mt["galv"]], "scenery"))
    board = haze(R.pbr("Weathered sign green", (0.014, 0.060, 0.040), 0.45))
    out.append(WW.quads_obj("Gantry boards", *WW.merge_quads([WW.box_mesh((-3.2, y - 0.46, 5.75), (0.9, y - 0.42, 8.05)), WW.box_mesh((-8.6, y - 0.46, 5.75), (-4.4, y - 0.42, 8.05))]), [board], "scenery", smooth=False))


# ---------------------------------------------------------------- the yard and the studio

WALL_X, DOCK = 31.0, 4.4  # the warehouse's face; its doors' pitch


def concrete():
    """A truck apron: the scan of a worn floor, sawn joints with dirt in them, tyre arcs, oil where engines stood."""
    mt = R.pbr("Worn concrete", (0.30, 0.29, 0.27), 0.8)
    co = WW._co(mt)
    xyz = WW._sep(mt, co)
    d, d2 = tex(mt, "concrete_floor_worn_001", "diff", co, 3.1), tex(mt, "concrete_floor_worn_001", "diff", co, 4.7, turn=(0, 0, 0.9))
    big = WW._ramp(mt, WW._noise(mt, co, 0.23, 5.0, 0.62), 0.36, 0.64)
    col = WW._hsv(mt, WW._mix(mt, mul(mt, big, 0.6), d, d2), s=0.80, v=0.78)
    col = WW._scale_rgb(mt, col, WW._ramp(mt, WW._noise(mt, co, 0.5, 6.0, 0.62), 0.28, 0.74, 0.74, 1.10))
    joint = None
    for ax, pitch, off in ((0, 4.6, 1.3), (1, 4.6, 0.7)):
        q = M(mt, "ABSOLUTE", M(mt, "SUBTRACT", M(mt, "PINGPONG", M(mt, "ADD", xyz[ax], 460 + off), pitch / 2), 0.0))
        joint = q if joint is None else M(mt, "MINIMUM", joint, q)
    joint = M(mt, "ADD", joint, mul(mt, M(mt, "SUBTRACT", WW._noise(mt, co, 14.0, 4.0), 0.5), 0.008))
    stain = mul(mt, WW._ramp(mt, joint, 0.16, 0.0), WW._ramp(mt, WW._noise(mt, co, 1.3, 5.0), 0.40, 0.66, 0.0, 0.50))
    oil = WW._ramp(mt, WW._noise(mt, co, 0.62, 5.0, 0.60), 0.61, 0.72, 0.0, 0.80)
    col = WW._mix(mt, stain, col, (0.050, 0.044, 0.037))
    col = WW._mix(mt, oil, col, (0.026, 0.024, 0.022))
    track = WW._ramp(mt, TS.stretched(mt, co, (2.6, 0.08, 1.0), 5.0), 0.52, 0.72, 0.0, 0.34)
    col = WW._mix(mt, track, col, (0.036, 0.035, 0.034))
    cut = WW._ramp(mt, joint, 0.010, 0.005)
    col = WW._mix(mt, cut, col, (0.014, 0.013, 0.012))
    r = WW._ramp(mt, WW._bw(mt, tex(mt, "concrete_floor_worn_001", "rough", co, 3.1)), 0.2, 0.9, 0.50, 0.92)
    nor = WW._normal_map(mt, tex(mt, "concrete_floor_worn_001", "nor_gl", co, 3.1), 0.9)
    return haze(TS.finish(mt, col, M(mt, "SUBTRACT", r, mul(mt, oil, 0.30)), None, WW._bump(mt, cut, 0.6, -0.004, nor)))


def yard(Mt, out, src):
    slab = WW.rects_obj("Yard apron", [(-46, WALL_X, -70, 62)], 0.0, [concrete()], "road")
    out.append(slab)
    dirt = R.pbr("Yard gravel", (0.13, 0.11, 0.08), 0.95)
    co = WW._co(dirt)
    big = WW._ramp(dirt, WW._noise(dirt, co, 0.09, 6.0, 0.62), 0.42, 0.58)
    TS.finish(dirt, WW._mix(dirt, big, WW._hsv(dirt, tex(dirt, "gravel_floor_02", "diff", co, 2.3), s=0.85, v=0.85), WW._hsv(dirt, tex(dirt, "withered_grass", "diff", co, 2.4), s=0.9, v=0.55)), 0.95)
    out.append(WW.rects_obj("Yard ground", [(-900, 900, -900, 900)], -0.03, [haze(dirt)], "scenery"))
    # the warehouse: ribbed sheet over a concrete plinth, dock doors with their bumpers, a parapet, downpipes
    wall = R.pbr("Warehouse sheet", (0.21, 0.215, 0.21), 0.55, 0.0)
    co = WW._co(wall)
    xyz = WW._sep(wall, co)
    grime = M(wall, "MAXIMUM", WW._ramp(wall, xyz[2], 2.3, 1.0, 0.0, 0.5), mul(wall, WW._ramp(wall, TS.stretched(wall, co, (1.0, 3.0, 0.22), 6.0), 0.50, 0.70), 0.45))
    TS.finish(wall, WW._mix(wall, grime, WW._mix(wall, WW._ramp(wall, WW._noise(wall, co, 0.4, 4.0), 0.3, 0.7), (0.235, 0.24, 0.232), (0.185, 0.19, 0.185)), (0.085, 0.076, 0.064)), M(wall, "ADD", 0.5, mul(wall, grime, 0.4)),
              None, WW._bump(wall, WW._ramp(wall, M(wall, "SINE", mul(wall, xyz[1], 2 * math.pi / 0.30)), -0.5, 0.5), 0.9, 0.022))
    plain = R.pbr("Dock plinth", (0.17, 0.165, 0.155), 0.85)
    co = WW._co(plain)
    TS.finish(plain, WW._hsv(plain, tex(plain, "concrete_floor_worn_001", "diff", co, 2.6), s=0.7, v=0.60), 0.88)
    door = R.pbr("Dock door", (0.36, 0.355, 0.335), 0.5)
    co = WW._co(door)
    TS.finish(door, WW._mix(door, WW._ramp(door, TS.stretched(door, co, (1, 4.0, 0.8), 6.0), 0.45, 0.72, 0.0, 0.6), (0.38, 0.375, 0.355), (0.13, 0.115, 0.095)), 0.5, None, WW._bump(door, WW._ramp(door, M(door, "ABSOLUTE", M(door, "SUBTRACT", M(door, "PINGPONG", WW._sep(door, co)[2], 0.30), 0.0)), 0.0, 0.02), 0.8, 0.01))
    X = WALL_X
    out.append(WW.quads_obj("Warehouse", *WW.merge_quads([WW.box_mesh((X, -70, 1.25), (X + 30, 62, 8.6))]), [wall], "scenery", smooth=False))
    out.append(WW.quads_obj("Warehouse plinth", *WW.merge_quads([WW.box_mesh((X - 0.06, -70, 0), (X + 29, 62, 1.25)), WW.box_mesh((X - 0.10, -70, 8.6), (X + 30, 62, 8.85))]), [plain], "scenery", smooth=False))
    ys = np.arange(-66.0, 60.0, DOCK)
    out.append(WW.quads_obj("Dock doors", *WW.merge_quads([WW.box_mesh((X - 0.05, y - 1.30, 1.25), (X, y + 1.30, 4.05)) for y in ys]), [door], "scenery", smooth=False))
    q = []
    for y in ys:
        q += [WW.box_mesh((X - 0.42, y - 1.62, 1.10), (X, y - 1.30, 4.35)), WW.box_mesh((X - 0.42, y + 1.30, 1.10), (X, y + 1.62, 4.35)), WW.box_mesh((X - 0.42, y - 1.62, 4.05), (X, y + 1.62, 4.40)), WW.box_mesh((X - 0.22, y - 1.1, 0.72), (X - 0.05, y - 0.75, 1.12)), WW.box_mesh((X - 0.22, y + 0.75, 0.72), (X - 0.05, y + 1.1, 1.12))]
    out.append(WW.quads_obj("Dock seals", *WW.merge_quads(q), [Mt["flap"]], "scenery", smooth=False))
    rng = np.random.default_rng(12)
    i = 0
    for a in np.linspace(math.radians(62), math.radians(318), 120):  # trees past the far fence, all round but behind the warehouse
        for _ in range(2):
            d = 95 + 20 * math.sin(3 * a) + rng.normal(0, 9)
            plant(out, src, f"yard {i}", int(rng.integers(0, 3)), Matrix.Translation((d * math.cos(a), d * math.sin(a), -0.1)), rng.uniform(6.0, 12.0), rng.uniform(0, 6.28))
            i += 1
    return slab


PARKED = ("Van skin", "Van posts", "Van rails", "Van beams", "Van door", "Van door hardware", "Underride guard", "Bogie", "Bogie axles", "Bogie springs", "Van flaps", "Landing gear", "Landing legs", "Coupler", "Kingpin", "Tape red", "Tape grey", "Van red lamps", "Van amber lamps")


def park(truck, out):
    """Two more trailers across the yard: the hero's own meshes again, on their legs (index 1 keeps the x-ray off them)."""
    for n, (x, y, turn) in enumerate(((13.6, -10.5, 0.0), (18.4, -8.0, 0.0))):
        base = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(turn, 4, "Z")
        st = dict(place="yard", surge=0.0, gap=0.0, dz=0.0, yaw=0.0, lean=0.0, tilt=0.0, truck=None, lines=False, fw=None, van="full", legs=rig.legs_down(0.0), spin=0.0, locked=True, props={})
        for name, m in rig.pose(st).items():
            if name not in PARKED and not name.startswith("Wheel dual"):
                continue
            o = bpy.data.objects.new(f"Parked {n} {name}", truck[name].data)
            bpy.context.collection.objects.link(o)
            o.matrix_basis = base @ Matrix(m.tolist())
            o["part"], o.pass_index = "scenery", 1
            out.append(o)


def studio(out):
    """A black honed slab and a dark wall that curves up behind it."""
    mt = R.pbr("Black slab", (0.016, 0.016, 0.017), 0.22)
    co = WW._co(mt)
    n = WW._noise(mt, co, 9.0, 6.0, 0.66)
    TS.finish(mt, WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 160.0, 3.0), 0.60, 0.70), (0.013, 0.013, 0.014), (0.050, 0.050, 0.052)), WW._ramp(mt, n, 0.25, 0.75, 0.13, 0.30))
    out.append(WW.rects_obj("Studio slab", [(-0.9, 0.62, -1.1, 1.1)], 0.0, [mt], "road"))
    wall = R.pbr("Studio wall", (0.030, 0.031, 0.034), 0.9)
    co = WW._co(wall)
    TS.finish(wall, WW._mix(wall, WW._ramp(wall, WW._noise(wall, co, 1.6, 5.0, 0.6), 0.3, 0.7), (0.026, 0.027, 0.030), (0.044, 0.045, 0.048)), 0.9)
    a = np.linspace(math.radians(-115), math.radians(115), 48)
    p = [(0.62, -0.02), (0.9, -0.02), (1.25, 0.06), (1.55, 0.35), (1.70, 0.9), (1.75, 2.6)]
    rr, zz = np.array(p).T
    A, r = np.meshgrid(a, rr, indexing="ij")
    Z = np.broadcast_to(zz, A.shape)
    out.append(WW.grid_obj("Studio wall", 1.35 * r * np.cos(A) - 0.25, 1.35 * r * np.sin(A), Z, [wall], "scenery"))


def puffs(Mt, truck_y):
    """Dust knocked out of the concrete by the legs' feet."""
    out = []
    for s in (-1, 1):
        th, ph = np.linspace(0, 2 * math.pi, 49), np.linspace(0, math.pi / 2, 12)
        A, B = np.meshgrid(th, ph, indexing="ij")
        r = 1 + 0.22 * np.sin(3 * A + s) * np.cos(B) + 0.15 * np.sin(7 * A + 2 * B) + 0.08 * np.sin(13 * A + 5 * B)
        # a low ragged puff of grit off the concrete, not a smooth dome
        o = WW.grid_obj(f"Dust {s}", 0.62 * r * np.cos(A) * np.cos(B), 0.62 * r * np.sin(A) * np.cos(B), 0.085 * r * np.sin(B) + 0.002, [Mt["dust"]], "fx")
        o.location = (s * 0.72, truck_y, 0)
        o.visible_shadow = False
        out.append(o)
    return out


def build(Mt, truck) -> dict:
    """{place: its objects}, and the ground each one's wheels stand on."""
    highway, yards, studios, hidden = [], [], [], []
    ys = np.linspace(Y0, Y1, 513)
    X, Y = np.meshgrid(np.array([PAVED[0], PAVED[1]]), ys)
    highway.append(WW.grid_obj("Highway", X, Y, np.zeros_like(X), [pavement()], "road"))
    xs = np.concatenate([np.linspace(-420, -60, 20), np.linspace(-56, PAVED[0], 24)]), np.concatenate([np.linspace(PAVED[1], 24, 34), np.linspace(27, 60, 12), np.linspace(75, 900, 20)])
    mt = verge_mat()
    for i, x in enumerate(xs):
        X, Y = np.meshgrid(x, np.linspace(Y0, Y1, 260))  # (rows along the road: the faces look up)
        highway.append(WW.grid_obj(f"Verge {i}", X, Y, ground_z(X, Y) - 0.004, [mt], "scenery"))
    guardrail(Mt, highway)
    guardrail(Mt, highway, PAVED[0] - 0.3, flip=True)
    poles(highway)
    gantry(Mt, highway)
    for o in highway:
        bend(o)
    src = tree_patterns(hidden)
    tufts(highway)
    trees(highway, src)
    hills(highway)
    yard(Mt, yards, src)
    park(truck, yards)
    studio(studios)
    return {"highway": highway, "yard": yards, "studio": studios, "dust": puffs(Mt, rig.KP[1] + rig.LEG_Y)}
