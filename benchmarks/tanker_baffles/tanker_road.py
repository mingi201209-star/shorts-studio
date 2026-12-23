"""EP.74. The highway: worn asphalt with its painted lines, a gravel shoulder, a W-beam guardrail on posts, dry verge, a line of trees,
poles and wires, a sign gantry far ahead and hazy hills. For two shots a frozen crossroads takes the guardrail's place.

The truck runs along +y in the right-hand lane (centre x = 0); the lens stands in the other lanes."""

from __future__ import annotations

import math

import numpy as np

import bpy
from mathutils import Matrix

from benchmarks.cv_boot import cv_boot_road as CR
from benchmarks.doorhandle import door_real as R
from benchmarks.wheel_off import wheel_set as WS
from benchmarks.wheel_off import wheel_world as WW

from . import tanker_set as TS

LANE = 3.66  # 12 ft
EDGE_LINE, DASH, CENTRE = LANE / 2, -LANE / 2, -1.5 * LANE
PAVED = (-3 * LANE - EDGE_LINE + LANE / 2 - 0.6, 4.35)
RAIL_X = 4.62  # the beam's face
STOP_Y = 0.0  # the crossroads' stop line
CROSS = (2.2, 16.0)  # the crossing road, from y to y
Y0, Y1 = -420.0, 900.0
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


def between(mt, v, lo, hi, soft=0.012):
    """1 inside [lo, hi], soft at both edges."""
    return mul(mt, WW._ramp(mt, v, lo - soft, lo + soft), WW._ramp(mt, v, hi + soft, hi - soft))


def pavement(crossing=False):
    """The scans under everything: two cuts of old asphalt, wheel-polished tracks, oil down the middle, sealed cracks, a stone's
    worth of dust at the edge; the lines are worn paint that lets the stones through."""
    mt = R.pbr("Highway asphalt" + (" crossroads" if crossing else ""), (0.09, 0.09, 0.09), 0.85)
    co = WW._co(mt)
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
    for a, b in (((-1.86, -420), (-1.80, 900)), ((1.62, -420), (1.72, 900)), ((-5.6, -420), (-5.4, 900))):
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
    if crossing:
        cross = WW._ramp(mt, y, CROSS[0] - 1.4, CROSS[0] - 1.35)
        white, yellow = mul(mt, white, M(mt, "SUBTRACT", 1.0, cross)), mul(mt, yellow, M(mt, "SUBTRACT", 1.0, cross))
        lane = between(mt, x, DASH + 0.10, EDGE_LINE - 0.08)
        bar = mul(mt, between(mt, y, STOP_Y - 0.30, STOP_Y + 0.30), M(mt, "MAXIMUM", lane, between(mt, x, DASH - LANE + 0.12, DASH - 0.12)))
        mid = sum(CROSS) / 2
        across = M(mt, "MAXIMUM", between(mt, y, mid - 0.16, mid - 0.055), between(mt, y, mid + 0.055, mid + 0.16))
        white, yellow = M(mt, "MAXIMUM", white, bar), M(mt, "MAXIMUM", yellow, mul(mt, across, cross))
    col = WW._mix(mt, mul(mt, white, worn), col, (0.60, 0.59, 0.56))
    col = WW._mix(mt, mul(mt, yellow, worn), col, (0.50, 0.315, 0.055))
    col = WW._mix(mt, tar, col, (0.012, 0.012, 0.0125))
    r = WW._ramp(mt, WW._bw(mt, tex(mt, "asphalt_02", "rough", co, 2.1)), 0.2, 0.95, 0.66, 0.94)
    r = M(mt, "SUBTRACT", r, M(mt, "ADD", mul(mt, track, 0.13), mul(mt, tar, 0.25)))
    if crossing:  # a skin of black ice, thin and broken, with rime at its rims
        icy = WW._noise(mt, co, 0.42, 6.0, 0.62)
        ice = WW._ramp(mt, icy, 0.36, 0.43)
        rime = mul(mt, WW._ramp(mt, icy, 0.31, 0.40), WW._ramp(mt, icy, 0.56, 0.42), WW._ramp(mt, WW._noise(mt, co, 26.0, 5.0, 0.72), 0.36, 0.66))
        col = WW._mix(mt, mul(mt, ice, 0.30), col, (0.17, 0.20, 0.23))
        col = WW._mix(mt, mul(mt, rime, 0.80), col, (0.62, 0.66, 0.70))
        r = M(mt, "ADD", mul(mt, r, M(mt, "SUBTRACT", 1.0, ice)), mul(mt, ice, M(mt, "ADD", 0.045, mul(mt, rime, 0.40))))
    nor = WW._normal_map(mt, tex(mt, "asphalt_02", "nor_gl", co, 2.1), 1.0)
    if crossing:
        nm = next(n for n in mt.node_tree.nodes if n.type == "NORMAL_MAP")
        _l(mt, M(mt, "SUBTRACT", 1.0, mul(mt, ice, 0.93)), nm.inputs["Strength"])
    return haze(TS.finish(mt, col, r, None, nor))


def verge_mat():
    """Gravel spilling off the shoulder into dry grass, greener in the ditch, paler fields far off."""
    mt = R.pbr("Verge", (0.12, 0.10, 0.05), 0.95)
    co = WW._co(mt)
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


def rubber_marks():
    """A locked dual's trace: four dark ribbed bands, broken up by the stones; laid from where the wheel locked to where it stands."""
    mt = R.pbr("Skid rubber", (0.0065, 0.0065, 0.0065), 0.55)
    co = WW._co(mt)
    xyz = WW._sep(mt, co)
    ribs = WW._ramp(mt, M(mt, "SINE", mul(mt, xyz[0], 142.0)), -0.9, -0.2, 0.62, 1.0)
    a = mul(mt, ribs, WW._ramp(mt, WW._bw(mt, tex(mt, "asphalt_02", "diff", co, 2.1)), 0.16, 0.05, 0.62, 0.98), WW._ramp(mt, WW._noise(mt, co, 3.0, 5.0, 0.66), 0.25, 0.60, 0.72, 0.98))
    _l(mt, a, R.bsdf(mt).inputs["Alpha"])
    return mt


def tyre_smoke():
    """The thin blue-grey veil a locked tyre drags along the road: low at the tyre, higher and thinner behind it, torn by a slow noise
    that drifts back along the truck (its clock is the length of the skid, so it runs on round the loop's seam)."""
    mt = R.pbr("Tyre smoke", (0.60, 0.61, 0.62), 1.0)
    b = R.bsdf(mt)
    b.inputs["Specular IOR Level"].default_value = 0.0
    xyz = WW._sep(mt, WW._co(mt))
    clock = _n(mt, "ShaderNodeValue")
    clock.name = clock.label = "Smoke clock"
    back = M(mt, "MULTIPLY", xyz[1], -1.0)  # metres behind the tyre's foot
    mp = _n(mt, "ShaderNodeCombineXYZ")
    _l(mt, mul(mt, M(mt, "ADD", xyz[1], mul(mt, clock.outputs[0], 0.16)), 0.55), mp.inputs[1])
    _l(mt, xyz[2], mp.inputs[2])
    _l(mt, xyz[0], mp.inputs[0])
    n = _n(mt, "ShaderNodeTexNoise", noise_dimensions="4D", Scale=1.5, Detail=2.5, Roughness=0.45, Distortion=0.2)
    _l(mt, mp.outputs[0], n.inputs["Vector"])
    _l(mt, mul(mt, clock.outputs[0], 0.07), n.inputs["W"])
    rise = M(mt, "ADD", 0.16, mul(mt, M(mt, "SQRT", M(mt, "MAXIMUM", back, 0.0)), 0.42))
    high = M(mt, "DIVIDE", xyz[2], M(mt, "MULTIPLY", rise, M(mt, "ADD", 0.55, n.outputs["Fac"])))
    a = mul(mt, WW._ramp(mt, high, 1.10, 0.0), WW._ramp(mt, xyz[2], 0.0, 0.16), WW._ramp(mt, back, -0.28, 0.35), WW._ramp(mt, back, 3.3, 0.3), WW._ramp(mt, n.outputs["Fac"], 0.25, 0.75, 0.30, 1.0), 0.42)
    _l(mt, a, b.inputs["Alpha"])
    return mt


def smoke(out):
    """Two upright veils by each axle's tyres on the driver's side, the side every lens in the film looks from."""
    from . import tanker_geom as G
    mt = tyre_smoke()
    for i, y in enumerate((G.STEER_Y, *G.DRIVE_YS, *G.TRAILER_YS)):
        for x in (-1.27 - 0.015 * i, -0.60 - 0.015 * i):  # (no two veils in one plane: a ray would see only one of them)
            o = WW.quads_obj(f"Tyre smoke {i} {x}", [(x, -3.4, 0.002), (x, 0.3, 0.002), (x, 0.3, 1.0), (x, -3.4, 1.0)], [(0, 1, 2, 3)], [mt], "graphic", smooth=False)
            o.visible_shadow = o.visible_glossy = False
            o["from_y"] = y
            out.append(o)
    return mt.node_tree.nodes["Smoke clock"].outputs[0]


def beam():
    """The W-beam's section (x toward the road is minus, z up), 310 mm deep, 83 mm proud, 3 mm thick."""
    half = [(0.000, 0.155), (-0.010, 0.150), (-0.024, 0.138), (-0.074, 0.112), (-0.083, 0.098), (-0.083, 0.070), (-0.074, 0.056), (-0.022, 0.026), (-0.010, 0.012), (-0.008, 0.0)]
    front = half + [(x, -z) for x, z in half[-2::-1]]
    return front, [(x + 0.0032, z) for x, z in front]


def guardrail(Mt, out, x=RAIL_X, y0=-170.0, y1=330.0, pitch=1.905, flip=False):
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
    for k in range(-9, 14):
        o = src if k == -9 else bpy.data.objects.new(f"Verge grass {k}", src.data)
        if k != -9:
            bpy.context.collection.objects.link(o)
            o["part"] = "scenery"
        o.location = (0, 12.0 * k, 0)
        out.append(o)


def tree_mesh(seed, squat=1.0, leaves=20000, low=0.24, puffs=95):
    """A broadleaf tree 1 m high: a forking trunk, limbs that reach into the crown, and small leaf sprays gathered in many little puffs
    of uneven size over a lopsided crown, so its outline breaks up as a real one's does. (V, F, material)."""
    rng = np.random.default_rng(seed)
    lean = rng.normal(0, 0.02, 2)
    wood = [WW.tube_mesh([(0, 0, -0.03), (0.3 * lean[0], 0.3 * lean[1], 0.14), (lean[0], lean[1], 0.32), (1.8 * lean[0], 1.8 * lean[1], 0.62)], 0.015, 7)]
    top = np.array([lean[0], lean[1], low + 0.02])
    # the crown: a lumpy egg, from low to 1; the puffs sit mostly near its skin
    d = rng.normal(size=(puffs, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    lump = 1 + 0.20 * np.sin(3 * np.arctan2(d[:, 1], d[:, 0]) + rng.uniform(0, 6.28)) + 0.14 * np.sin(5 * d[:, 2] + rng.uniform(0, 6.28)) + rng.normal(0, 0.07, puffs)
    half = (1 - low) / 2
    r = rng.uniform(0.25, 1.0, puffs) ** 0.45 * lump
    wide = 0.29 * squat * (1 - 0.22 * d[:, 2])
    P = np.stack([d[:, 0] * r * wide, d[:, 1] * r * wide, low + half + d[:, 2] * r * half * 0.90], 1) + (*lean, 0)
    size = rng.uniform(0.030, 0.082, puffs) * (0.75 + 0.35 * squat)
    for k in rng.choice(puffs, 16, replace=False):
        a = top + (P[k] - top) * 0.45 + (0, 0, 0.03)
        wood.append(WW.tube_mesh([(0.7 * lean[0], 0.7 * lean[1], min(0.55, 0.5 * P[k][2])), a, P[k]], 0.0042, 5))
    V, F = WW.merge_quads(wood)
    n = len(V)
    F, C = [tuple(f) for f in F], [0] * len(F)
    pick = rng.choice(puffs, leaves, p=size**2 / (size**2).sum())
    d = rng.normal(size=(leaves, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    Q = P[pick] + d * (size[pick] * rng.uniform(0.25, 1.0, leaves) ** 0.5 * (1 + 0.30 * (rng.random(leaves) < 0.12)))[:, None] * (1.15, 1.15, 0.72)
    up = 0.6 * d + 0.5 * rng.normal(size=d.shape) + (0, 0, 0.45)
    t = np.cross(up, rng.normal(size=d.shape))
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    q = np.cross(up, t)
    q /= np.linalg.norm(q, axis=1, keepdims=True)
    w, h = 0.0042 * rng.uniform(0.6, 1.5, (leaves, 1)), 0.0068 * rng.uniform(0.6, 1.5, (leaves, 1))
    X = np.stack([Q - h * q, Q + w * t, Q + h * q, Q - w * t], 1).reshape(-1, 3)
    F += [(n + 4 * i, n + 4 * i + 1, n + 4 * i + 2, n + 4 * i + 3) for i in range(leaves)]
    C += [1 + int(v) for v in rng.random(leaves) < 0.40]
    return np.concatenate([V, X]), F, C


def leaf(name, tone):
    """Leaves that let some of the sun through, no two trees and no two boughs quite the same green."""
    mt = R.pbr(name, tone, 0.62)
    b = R.bsdf(mt)
    b.inputs["Specular IOR Level"].default_value = 0.25
    one = _n(mt, "ShaderNodeObjectInfo").outputs["Random"]
    k = M(mt, "ADD", mul(mt, WW._noise(mt, WW._co(mt), 7.0, 3.0), 0.6), mul(mt, one, 0.55))
    col = WW._mix(mt, WW._ramp(mt, k, 0.25, 0.85), tuple(0.72 * v for v in tone), (1.55 * tone[0], 1.22 * tone[1], 1.05 * tone[2]))
    _l(mt, col, b.inputs["Base Color"])
    haze(mt, 2600.0)
    thin, both = _n(mt, "ShaderNodeBsdfTranslucent"), _n(mt, "ShaderNodeMixShader")
    _l(mt, WW._hsv(mt, col, h=0.485, s=1.05, v=1.5), thin.inputs["Color"])
    both.inputs[0].default_value = 0.38
    air = next(ln.to_node for ln in mt.node_tree.links if ln.from_node == b)
    _l(mt, b.outputs[0], both.inputs[1])
    _l(mt, thin.outputs[0], both.inputs[2])
    _l(mt, both.outputs[0], air.inputs[1])
    return mt


def trees(out):
    """A wood's edge well back from the road: trees of five patterns, turned and sized at random, brush filling in under them."""
    mats = [haze(R.pbr("Tree bark", (0.060, 0.052, 0.043), 0.9), 2600.0), leaf("Leaves in the sun", (0.048, 0.072, 0.021)), leaf("Leaves in shade", (0.030, 0.043, 0.017))]
    src = []
    for seed, squat, n, low, puffs in ((3, 1.0, 21000, 0.22, 110), (8, 1.25, 23000, 0.20, 125), (15, 0.72, 15000, 0.16, 85), (27, 1.05, 19000, 0.28, 90), (21, 2.1, 9000, 0.02, 60)):
        V, F, C = tree_mesh(seed, squat, n, low, puffs)
        o = WW.quads_obj(f"Tree pattern {seed}", V, F, mats, "scenery", fmat=C, smooth=False)
        o.location = (0, -5000.0, -200.0)
        src.append(o)
        out.append(o)
    rng = np.random.default_rng(31)
    spots = []
    for y in np.arange(-380, 880, 5.0):  # the wood's edge on the right, thick and thin, and a farther one on the left
        d = 74 + 20 * math.sin(y * 0.013) + 8 * math.sin(y * 0.041 + 1)
        for _ in range(3):
            if rng.random() < 0.80:
                spots.append((d + abs(rng.normal(0, 11)), y + rng.normal(0, 3), int(rng.integers(0, 4)), rng.uniform(7.0, 14.5)))
        for _ in range(2):  # brush at its foot: no bare row of trunks
            spots.append((d - 3 + rng.normal(0, 3), y + rng.normal(0, 2.5), 4, rng.uniform(1.6, 4.2)))
        if rng.random() < 0.7:
            spots.append((-88 + 14 * math.sin(y * 0.017) + rng.normal(0, 6), y, int(rng.integers(0, 4)), rng.uniform(7.0, 13.0)))
        if rng.random() < 0.18:
            spots.append((rng.uniform(20, 38), y, 4, rng.uniform(0.8, 1.9)))
    for i, (x, y, k, h) in enumerate(spots):
        o = bpy.data.objects.new(f"Roadside tree {i}", src[k].data)
        bpy.context.collection.objects.link(o)
        w = h * rng.uniform(0.85, 1.15)
        o.matrix_basis = Matrix.Translation((x, y, float(ground_z(x, y)) - 0.05)) @ Matrix.Rotation(rng.uniform(0, 6.28), 4, "Z") @ Matrix.Diagonal((w, w, h, 1.0))
        o["part"] = "scenery"
        out.append(o)


def hills(out):
    mt = haze(_hill_mat(), 4300.0)
    for side, far, high, seed in ((1, 1500.0, 150.0, 2), (1, 3300.0, 330.0, 9), (-1, 1900.0, 170.0, 5)):
        rng = np.random.default_rng(seed)
        ys, ts = np.linspace(-5200, 7200, 240), np.linspace(0, 1, 14)
        ph = rng.uniform(0, 6.28, 9)
        ridge = sum(np.sin(ys / lam + p) * a for lam, p, a in zip((1250, 760, 430, 250, 140, 90, 61, 37, 23), ph, (1, 0.8, 0.5, 0.35, 0.18, 0.10, 0.06, 0.03, 0.02)))
        ridge = high * (0.62 + 0.20 * ridge)
        Y, Tt = np.meshgrid(ys, ts, indexing="ij")
        wob = 0.05 * np.sin(Y / 130 + 5 * Tt) + 0.03 * np.sin(Y / 47 + 9 * Tt)
        Z = ridge[:, None] * np.clip(np.sin(Tt * math.pi / 2) ** 1.4 * (1 + wob * (1 - Tt)), 0, None) - 6
        X = side * (far + 900 * Tt)
        out.append(WW.grid_obj(f"Hills {seed}", X, Y, Z, [mt], "scenery"))


def _hill_mat():
    mt = R.pbr("Wooded hills", (0.05, 0.05, 0.03), 0.97)
    co = WW._co(mt)
    grass = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 0.0022, 5.0), 0.38, 0.62), (0.060, 0.066, 0.030), (0.120, 0.098, 0.052))
    wood = WW._ramp(mt, WW._noise(mt, co, 0.0034, 9.0, 0.68), 0.42, 0.50)
    return TS.finish(mt, WW._mix(mt, wood, grass, (0.022, 0.031, 0.017)), 0.97)


def poles(out, x=15.5, span=44.0, top=9.8):
    wood, iron, pots, wires, tips = [], [], [], [], []
    for y in np.arange(-370.0, 860.0, span):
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


def crossroads(Mt, out):
    """The frozen junction: the crossing road beyond the stop line, a signal on its mast (dark) and a kerbless gravel corner."""
    mt = pavement(True)
    a, b, x0, x1 = CROSS[0] - 1.0, CROSS[1] + 1.0, PAVED[0], PAVED[1]
    out.append(WW.rects_obj("Crossroads asphalt", [(x0, x1, -90, a), (x0 - 140, x1 + 140, a, b), (x0, x1, b, 140)], 0.0, [mt], "road"))
    y, x = CROSS[1] + 3.0, PAVED[1] + 0.9
    q = [WW.cyl_mesh((x, y, -0.2), 0.14, 0.10, 7.0, 16), WW.tube_mesh([(x, y, 6.5), (x - 3.0, y, 6.85), (-1.2, y, 6.95)], 0.065, 10)]
    out.append(WW.quads_obj("Signal mast", *WW.merge_quads(q), [Mt["galv"]], "scenery"))
    boxes, lens = [], []
    for sx in (0.4, 3.4):
        z = 6.05
        boxes.append(WW.box_mesh((sx - 0.17, y - 0.24, z), (sx + 0.17, y - 0.02, z + 0.98)))
        lens += [WW.merge_quads([(np.array([(sx + 0.105 * math.cos(t), y - 0.2415, z + 0.17 + 0.32 * k + 0.105 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 20, endpoint=False)]), [tuple(range(20))])]) for k in range(3)]
        boxes.append(WW.box_mesh((sx - 0.02, y - 0.03, z + 0.97), (sx + 0.02, y + 0.03, z + 1.0)))
    out.append(WW.quads_obj("Signal heads", *WW.merge_quads(boxes), [R.pbr("Signal housing", (0.035, 0.034, 0.028), 0.5)], "scenery", smooth=False))
    out.append(WW.quads_obj("Signal lenses", *WW.merge_quads(lens), [R.pbr("Unlit signal lens", (0.030, 0.026, 0.022), 0.18)], "scenery", smooth=False))


def build(Mt) -> dict:
    """{"plane": the road the wheels stand on, "highway": shown on the open road, "cross": shown at the crossroads}."""
    always, highway, cross = [], [], []
    plane = WW.rects_obj("Highway", [(PAVED[0], PAVED[1], Y0, Y1)], 0.0, [pavement()], "road")
    highway.append(plane)
    xs = np.concatenate([np.linspace(-620, -60, 22), np.linspace(-56, PAVED[0], 24)]), np.concatenate([np.linspace(PAVED[1], 24, 34), np.linspace(27, 60, 12), np.linspace(75, 1600, 26)])
    ys = np.concatenate([np.linspace(-1800, -430, 10), np.linspace(-420, 900, 190), np.linspace(920, 4200, 16)])
    mt = verge_mat()
    for i, x in enumerate(xs):
        X, Y = np.meshgrid(x, ys)  # (rows along the road: the faces look up)
        always.append(WW.grid_obj(f"Verge {i}", X, Y, ground_z(X, Y) - 0.004, [mt], "scenery"))
    guardrail(Mt, highway)
    guardrail(Mt, highway, PAVED[0] - 0.3, flip=True)
    tufts(always)
    trees(always)
    hills(always)
    poles(always)
    gantry(Mt, highway)
    crossroads(Mt, cross)
    marks = []
    mat = rubber_marks()
    from . import tanker_geom as G
    for i, y in enumerate((G.DRIVE_YS[0], G.TRAILER_YS[0], G.STEER_Y)):
        for s in (-1, 1):
            for x in ((G.STEER_X,) if y == G.STEER_Y else (G.OUTER_X, G.INNER_X)):
                o = WW.rects_obj(f"Skid mark {i} {s} {x}", [(s * x - 0.128, s * x + 0.128, -1.0, 0.0)], 0.0006 + 0.0004 * i, [mat], "graphic")
                o.visible_shadow = False
                o["from_y"] = y
                marks.append(o)
    for o in cross:
        o.hide_render = True
    veils = []
    clock = smoke(veils)
    return {"smoke": veils, "smoke_clock": clock, "plane": plane, "highway": highway, "cross": cross, "always": always, "marks": marks}
