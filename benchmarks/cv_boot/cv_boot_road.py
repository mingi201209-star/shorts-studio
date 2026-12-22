"""EP.73. The roadside of the two car shots: a patched country road, its gravel edge, grass, a wire fence on wooden posts, a power
line, trees and hazy hills. It stands in for EP.66's highway in those shots alone; the other sets never see it."""

from __future__ import annotations

import math

import numpy as np

import bpy
from mathutils import Matrix

from benchmarks.doorhandle import door_real as R
from benchmarks.muffler_drain import muffler_set as MS
from benchmarks.wheel_off import wheel_set as WS
from benchmarks.wheel_off import wheel_world as WW

from . import cv_boot_geom as G

OFF = MS.SHOULDER_X  # the highway's own x is OFF to the right of the film's
EDGE = 1.53  # the pavement's edge beside the car
LENS = (-5.7, 5.2)  # where the two car shots are taken from, looking along AIM (deg from +x)
AIM = -38.0
HIDE = ("Carriageway pavement", "Ground", "Hills", "Fence posts +30", "Fence wire +30", "Poles +38", "Insulators +38", "Conductors +38")
_l = WS._l


def ground_z(x, y):
    return WW.ground_z(np.asarray(x) - OFF, y)


def _haze(mt, reach=5200.0, colour=(0.52, 0.50, 0.50)):
    """Air between the lens and what is far away."""
    out = next(n for n in mt.node_tree.nodes if n.type == "OUTPUT_MATERIAL")
    d = WS._n(mt, "ShaderNodeCameraData").outputs["View Distance"]
    k = WW._math(mt, "SUBTRACT", 1.0, WW._math(mt, "EXPONENT", WW._math(mt, "DIVIDE", d, -reach)))
    air = WS._n(mt, "ShaderNodeEmission", Strength=0.62)
    air.inputs["Color"].default_value = (*colour, 1)
    mix = WS._n(mt, "ShaderNodeMixShader")
    _l(mt, k, mix.inputs[0])
    _l(mt, R.bsdf(mt).outputs[0], mix.inputs[1])
    _l(mt, air.outputs[0], mix.inputs[2])
    _l(mt, mix.outputs[0], out.inputs["Surface"])
    return mt


def _segment(mt, xyz, a, b):
    """The distance to a straight line a-b on the road (m)."""
    (ax, ay), (bx, by) = a, b
    n = math.hypot(bx - ax, by - ay)
    tx, ty = (bx - ax) / n, (by - ay) / n
    M = WW._math
    dx, dy = M(mt, "SUBTRACT", xyz[0], ax), M(mt, "SUBTRACT", xyz[1], ay)
    along = M(mt, "ADD", M(mt, "MULTIPLY", dx, tx), M(mt, "MULTIPLY", dy, ty))
    over = M(mt, "MAXIMUM", M(mt, "SUBTRACT", along, n), M(mt, "MULTIPLY", along, -1.0))
    across = M(mt, "ABSOLUTE", M(mt, "SUBTRACT", M(mt, "MULTIPLY", dx, ty), M(mt, "MULTIPLY", dy, tx)))
    return M(mt, "MAXIMUM", across, over)


def _patch(mt, xyz, lo, hi):
    """Signed distance to a rectangular repair."""
    M = WW._math
    d = [M(mt, "SUBTRACT", M(mt, "ABSOLUTE", M(mt, "SUBTRACT", xyz[i], (lo[i] + hi[i]) / 2)), (hi[i] - lo[i]) / 2) for i in (0, 1)]
    return M(mt, "MAXIMUM", *d)


def asphalt():
    """Old dense asphalt: exposed stone, a darker machine-laid repair with a sealed joint, wandering tar-filled cracks, dust at the edge."""
    M = WW._math
    mt = R.pbr("Country road asphalt", (0.1, 0.1, 0.1), 0.85)
    co = WW._co(mt)
    xyz = WW._sep(mt, co)
    big = WW._ramp(mt, WW._noise(mt, co, 0.23, 4.0), 0.35, 0.65)
    d1, d2 = WW._img(mt, "asphalt_02", "diff", co, 1.9, 17.0), WW._img(mt, "asphalt_01", "diff", co, 2.3, 71.0, (0.3, 0.6))
    n1, n2 = WW._img(mt, "asphalt_02", "nor_gl", co, 1.9, 17.0), WW._img(mt, "asphalt_01", "nor_gl", co, 2.3, 71.0, (0.3, 0.6))
    old = WW._hsv(mt, WW._mix(mt, big, d1, d2), s=0.42, v=1.25)
    blotch = WW._ramp(mt, WW._noise(mt, co, 0.55, 6.0, 0.62), 0.28, 0.74, 0.74, 1.16)
    # repairs: a trench cut across the lane, one farther down the lane
    wob = M(mt, "MULTIPLY", M(mt, "SUBTRACT", WW._noise(mt, co, 1.7, 3.0), 0.5), 0.10)
    sd = M(mt, "MINIMUM", _patch(mt, xyz, (-3.55, 1.95), (-2.25, 3.75)), _patch(mt, xyz, (-0.55, -9.5), (1.60, -4.6)))
    ragged = M(mt, "MULTIPLY", M(mt, "SUBTRACT", WW._noise(mt, co, 9.0, 6.0, 0.68), 0.5), 0.22)  # (its edge has crumbled and been driven in)
    sd = M(mt, "ADD", sd, M(mt, "ADD", M(mt, "MULTIPLY", wob, 1.6), ragged))
    new = WW._ramp(mt, sd, 0.030, -0.030, 0.0, 0.80)
    fresh = WW._hsv(mt, WW._img(mt, "asphalt_pit_lane", "diff", co, 1.5, 33.0), s=0.35, v=1.45)
    colour = WW._scale_rgb(mt, WW._mix(mt, new, old, fresh), blotch)
    # tar: round the repairs, along the joint between lane and shoulder, over cracks
    grain = WW._noise(mt, co, 55.0, 4.0)
    lines = M(mt, "ADD", M(mt, "ABSOLUTE", sd), WW._ramp(mt, WW._noise(mt, co, 1.4, 3.0), 0.42, 0.52, 0.05, 0.0))  # (the seal round it survives in places)
    fine = M(mt, "MULTIPLY", M(mt, "SUBTRACT", WW._noise(mt, co, 6.0, 5.0, 0.6), 0.5), 0.16)
    for a, b in (((-1.24, -40), (-1.20, 40)), ((-6.0, 0.2), (1.6, -1.1)), ((-0.3, -1.0), (0.5, 9.0)), ((-3.9, 3.0), (-3.3, 12.0)), ((-6.0, -7.6), (1.6, -6.9)), ((-2.9, -8.0), (-2.5, 0.6))):
        lines = M(mt, "MINIMUM", lines, M(mt, "ABSOLUTE", M(mt, "ADD", _segment(mt, xyz, a, b), M(mt, "ADD", wob, fine))))
    width = M(mt, "ADD", 0.010, M(mt, "MULTIPLY", grain, 0.014))
    tar = WW._ramp(mt, M(mt, "SUBTRACT", lines, width), 0.004, -0.004)
    tar = M(mt, "MULTIPLY", tar, WW._ramp(mt, WW._noise(mt, co, 0.9, 3.0), 0.30, 0.42, 0.25, 1.0))
    # hair cracks in the old surface, oil spots, dust and grit gathered at the edge
    vo = WS._n(mt, "ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE", Scale=1.5)
    warp = WS._n(mt, "ShaderNodeVectorMath", operation="ADD")
    no = WS._n(mt, "ShaderNodeTexNoise", Scale=3.0, Detail=5.0)
    _l(mt, co, no.inputs["Vector"])
    _l(mt, co, warp.inputs[0])
    sc = WS._n(mt, "ShaderNodeVectorMath", operation="SCALE", Scale=0.35)
    _l(mt, no.outputs["Color"], sc.inputs[0])
    _l(mt, sc.outputs[0], warp.inputs[1])
    _l(mt, warp.outputs[0], vo.inputs["Vector"])
    hair = M(mt, "MULTIPLY", WW._ramp(mt, vo.outputs["Distance"], 0.006, 0.001), M(mt, "MULTIPLY", WW._ramp(mt, WW._noise(mt, co, 0.6, 3.0), 0.50, 0.62), M(mt, "SUBTRACT", 1.0, new)))
    dust = M(mt, "MULTIPLY", WW._ramp(mt, M(mt, "ADD", xyz[0], M(mt, "MULTIPLY", WW._noise(mt, co, 1.1, 5.0, 0.65), 1.3)), 1.55, 2.25), 0.72)
    oil = M(mt, "MULTIPLY", WW._ramp(mt, WW._noise(mt, co, 2.4, 3.0), 0.66, 0.74), 0.45)
    colour = WW._mix(mt, oil, colour, (0.020, 0.019, 0.018))
    colour = WW._mix(mt, hair, colour, (0.012, 0.012, 0.012))
    colour = WW._mix(mt, dust, colour, (0.150, 0.125, 0.095))
    b = R.bsdf(mt)
    _l(mt, WW._mix(mt, tar, colour, (0.0125, 0.0125, 0.013)), b.inputs["Base Color"])
    _l(mt, WW._mixf(mt, tar, WW._ramp(mt, WW._bw(mt, d1), 0.02, 0.30, 0.94, 0.72), 0.66), b.inputs["Roughness"])
    h = M(mt, "ADD", M(mt, "SUBTRACT", M(mt, "MULTIPLY", tar, 0.5), hair), M(mt, "MULTIPLY", new, 0.45))
    _l(mt, WW._bump(mt, h, 0.8, 0.006, WW._normal_map(mt, WW._mix(mt, big, n1, n2), 1.0)), b.inputs["Normal"])
    return mt


def field():
    """Rough grass by the road, then a patchwork of paler and greener fields, losing colour with distance."""
    M = WW._math
    mt = R.pbr("Roadside grass and fields", (0.08, 0.1, 0.03), 0.95)
    co = WW._co(mt)
    xyz = WW._sep(mt, co)
    big = WW._ramp(mt, WW._noise(mt, co, 0.21, 3.0), 0.35, 0.65)
    lum = M(mt, "MULTIPLY", WW._bw(mt, WW._mix(mt, big, WW._img(mt, "sparse_grass", "diff", co, 2.6, 12.0), WW._img(mt, "leafy_grass", "diff", co, 2.1, 64.0))), 13.0)
    tone = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 0.11, 6.0, 0.62), 0.34, 0.68), (0.040, 0.047, 0.018), (0.110, 0.092, 0.044))
    tone = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 0.7, 5.0, 0.6), 0.52, 0.72, 0.0, 0.7), tone, (0.060, 0.050, 0.030))
    vo = WS._n(mt, "ShaderNodeTexVoronoi", voronoi_dimensions="2D", Scale=0.0062, Randomness=0.75)
    vo.distance = "CHEBYCHEV"
    _l(mt, co, vo.inputs["Vector"])
    pick = WW._sep(mt, vo.outputs["Color"])
    crop = WW._mix(mt, WW._ramp(mt, pick[0], 0.40, 0.44), (0.044, 0.056, 0.022), (0.135, 0.108, 0.055))
    crop = WW._mix(mt, WW._ramp(mt, pick[1], 0.66, 0.70), crop, (0.066, 0.050, 0.034))
    rows = WW._ramp(mt, M(mt, "SINE", M(mt, "ADD", M(mt, "MULTIPLY", xyz[0], 1.9), M(mt, "MULTIPLY", xyz[1], 1.1))), -0.6, 0.6, 0.80, 1.12)
    crop = WW._scale_rgb(mt, crop, M(mt, "MULTIPLY", rows, WW._ramp(mt, WW._noise(mt, co, 0.03, 6.0), 0.3, 0.7, 0.78, 1.18)))
    far = WW._ramp(mt, xyz[0], 48.0 - OFF, 60.0 - OFF)
    colour = WW._mix(mt, far, WW._scale_rgb(mt, tone, lum), crop)
    gravel = WW._hsv(mt, WW._img(mt, "asphalt_01", "diff", co, 0.9, 40.0), s=1.1, v=1.7)
    edge = M(mt, "ADD", xyz[0], M(mt, "MULTIPLY", WW._noise(mt, co, 1.6, 6.0, 0.65), 1.5))
    stony = WW._ramp(mt, edge, EDGE - OFF + 1.55, EDGE - OFF + 0.95)
    colour = WW._mix(mt, stony, colour, WW._mix(mt, 0.45, gravel, (0.150, 0.122, 0.090)))
    b = R.bsdf(mt)
    _l(mt, colour, b.inputs["Base Color"])
    _l(mt, WW._normal_map(mt, WW._mix(mt, big, WW._img(mt, "sparse_grass", "nor_gl", co, 2.6, 12.0), WW._img(mt, "leafy_grass", "nor_gl", co, 2.1, 64.0)), 1.0), b.inputs["Normal"])
    return _haze(mt)


def hillside():
    M = WW._math
    mt = R.pbr("Wooded hills", (0.05, 0.05, 0.03), 0.97)
    co = WW._co(mt)
    grass = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 0.0022, 5.0), 0.38, 0.62), (0.060, 0.062, 0.030), (0.110, 0.088, 0.050))
    wood = WW._ramp(mt, WW._noise(mt, co, 0.0034, 9.0, 0.68), 0.44, 0.50)
    clumps = WW._ramp(mt, WW._noise(mt, co, 0.05, 4.0, 0.7), 0.35, 0.65, 0.6, 1.25)
    _l(mt, WW._mix(mt, wood, grass, (0.022, 0.029, 0.017)), R.bsdf(mt).inputs["Base Color"])
    _l(mt, WW._bump(mt, M(mt, "MULTIPLY", clumps, wood), 1.0, 9.0), R.bsdf(mt).inputs["Normal"])
    return _haze(mt)


def blades(rng, n):
    """Tufts of grass over what the lens sees of the verge, thinning out with distance."""
    V, F, C = [], [], []
    gx, gy = np.arange(EDGE - 0.5, 32.0, 0.25), np.arange(-40.0, 12.0, 0.5)
    H = ground_z(*np.meshgrid(gx, gy, indexing="ij"))
    for _ in range(n):
        ang = math.radians(AIM + rng.uniform(-14.5, 14.5))
        d = 9.0 + 26.0 * rng.random() ** 1.7
        x, y = LENS[0] + d * math.cos(ang), LENS[1] + d * math.sin(ang)
        near = EDGE + 0.35 + 0.5 * rng.random()
        if x < near:
            if rng.random() < 0.7:
                continue
            x = near
        tall = (0.045 + 0.15 * rng.random() ** 2) * (0.55 + min(1.0, (x - EDGE) / 3.0))
        i, j = min(len(gx) - 2, int((x - gx[0]) / 0.25)), min(len(gy) - 2, max(0, int((y - gy[0]) / 0.5)))
        u, v = min(1.0, (x - gx[i]) / 0.25), min(1.0, max(0.0, (y - gy[j]) / 0.5))
        z = (H[i, j] * (1 - u) + H[i + 1, j] * u) * (1 - v) + (H[i, j + 1] * (1 - u) + H[i + 1, j + 1] * u) * v - 0.004
        dry = rng.random()
        for _k in range(9):
            a, r, h = rng.uniform(0, 2 * math.pi), 0.05 * math.sqrt(rng.random()), tall * rng.uniform(0.55, 1.15)
            bx, by = x + r * math.cos(a), y + r * math.sin(a)
            lx, ly = 0.55 * h * rng.normal(), 0.55 * h * rng.normal()
            w = (0.0022 + 0.00012 * d) * rng.uniform(0.8, 1.4)
            wx, wy = -math.sin(a) * w, math.cos(a) * w
            k = len(V)
            V += [(bx - wx, by - wy, z), (bx + wx, by + wy, z), (bx + 0.45 * lx + 0.7 * wx, by + 0.45 * ly + 0.7 * wy, z + 0.62 * h),
                  (bx + 0.45 * lx - 0.7 * wx, by + 0.45 * ly - 0.7 * wy, z + 0.62 * h), (bx + lx, by + ly, z + h)]
            F += [(k, k + 1, k + 2, k + 3), (k + 3, k + 2, k + 4)]
            C += [0 if dry < 0.55 else 1] * 2
    return V, F, C


def stones(rng, n=850):
    parts, shapes = [], [G.rock(9000 + i, 1.0) for i in range(60)]
    for i in range(n):
        ang = math.radians(AIM + rng.uniform(-14, 14))
        x = EDGE - 0.35 + 1.5 * rng.beta(2.2, 2.6)
        y = LENS[1] + (x - LENS[0]) * math.tan(ang)
        r = 0.004 * 4.5 ** rng.random()
        V, F = shapes[i % 60]
        z = 0.0 if x < EDGE else float(ground_z(x, y))
        parts.append((r * V * (1, 1, 0.75) + (x, y, z + 0.35 * r), F))
    return WW.merge_quads(parts)


def fence(M, out, x=13.2, y0=-46.0, y1=26.0, pitch=3.1):
    """Weathered round posts, a little out of true, five strands stapled to them, a braced strainer, thin droppers between."""
    rng = np.random.default_rng(12)
    posts, wire, staples, tops = [], [], [], []
    ys = np.arange(y0, y1, pitch)
    for i, y in enumerate(ys):
        z, r, h = float(ground_z(x, y)), rng.uniform(0.042, 0.054), rng.uniform(1.20, 1.30)
        big = i % 8 == 4
        if big:
            r, h = 0.078, 1.42
        lean = rng.normal(0, 0.018, 2)
        t = np.array([0, 0.25, 0.5, 0.75, 0.97, 1.0])
        P = np.stack([x + lean[0] * t * h, y + lean[1] * t * h, z - 0.05 + (h + 0.05) * t], 1)
        th = np.linspace(0, 2 * math.pi, 14, endpoint=False)
        rr = r * np.array([1.04, 1.0, 0.985, 0.97, 0.95, 0.80])
        V = np.concatenate([P[k] + np.stack([rr[k] * np.cos(th), rr[k] * np.sin(th), 0 * th], 1) * (1 + 0.05 * np.sin(3 * th + i)[:, None]) for k in range(6)])
        posts.append((V, [(k * 14 + j, k * 14 + (j + 1) % 14, (k + 1) * 14 + (j + 1) % 14, (k + 1) * 14 + j) for k in range(5) for j in range(14)] + [tuple(range(70, 84))]))
        if big:
            for s in (-1, 1):
                posts.append(WW.tube_mesh([(x, y + s * 2.0, float(ground_z(x, y + 2.0 * s)) + 0.02), (x, y + 0.03 * s, z + 0.98)], 0.040, 10))
        tops.append([(x - r + lean[0] * q, y + lean[1] * q, z + q) for q in (0.22, 0.44, 0.67, 0.91, 1.14)])
        staples += [WW.box_mesh((a - 0.006, b - 0.012, c - 0.004), (a + 0.012, b + 0.012, c + 0.004)) for a, b, c in tops[-1]]
    for k in range(5):
        pts = []
        for a, b in zip(tops, tops[1:]):
            for t in np.linspace(0, 1, 5)[:-1]:
                p = np.asarray(a[k]) * (1 - t) + np.asarray(b[k]) * t
                p[2] -= 0.022 * 4 * t * (1 - t)
                pts.append(p)
        pts.append(np.asarray(tops[-1][k]))
        wire.append(WW.tube_mesh(pts, 0.0040, 5))
        if k in (2, 4):  # barbs
            q = np.asarray(pts)
            for a, b in zip(q, q[1:]):
                for t in np.arange(0.08, 1, 0.19):
                    p = a * (1 - t) + b * t
                    wire += [WW.tube_mesh([p + (0, -0.004, -0.013), p + (0, 0.004, 0.013)], 0.0014, 3), WW.tube_mesh([p + (-0.013, 0.004, 0), p + (0.013, -0.004, 0)], 0.0014, 3)]
    out.append(WW.quads_obj("Fence round posts", *WW.merge_quads(posts), [M["post"]], "scenery"))
    out.append(WW.quads_obj("Fence strands", *WW.merge_quads(wire), [M["wire"]], "scenery"))
    out.append(WW.quads_obj("Fence staples", *WW.merge_quads(staples), [M["wire"]], "scenery", smooth=False))


def power_line(M, out, x=52.0, y0=-240.0, y1=180.0, span=46.0, top=9.4):
    """Tapered poles with a braced crossarm, pin insulators, a ground wire, steel bands and a transformer on every third."""
    wood, iron, pots, wires, tips = [], [], [], [], []
    for i, y in enumerate(np.arange(y0 + 13.0, y1, span)):
        z = float(ground_z(x, y))
        wood.append(WW.cyl_mesh((x, y, z - 1.0), 0.165, 0.105, top + 1.0, 20))
        a = z + top - 0.62
        wood.append(WW.box_mesh((x - 1.20, y - 0.17, a - 0.06), (x + 1.20, y - 0.06, a + 0.06)))
        for s in (-1, 1):
            iron.append(WW.tube_mesh([(x + s * 0.72, y - 0.18, a - 0.03), (x + s * 0.05, y - 0.15, a - 0.72)], 0.018, 5))
        iron += [WW.cyl_mesh((x, y, z + h), 0.150 - 0.006 * h, 0.150 - 0.006 * h, 0.05, 20) for h in (2.1, 5.6, 7.7)]
        iron.append(WW.tube_mesh([(x - 0.155 + 0.0062 * h, y - 0.05, z + h) for h in np.linspace(0.0, top - 0.3, 12)], 0.010, 5))
        row = []
        for dx in (-1.08, 0.0, 1.08):
            b = z + top - (0.56 if dx else 0.0)
            yy = y - (0.115 if dx else 0.0)
            iron.append(WW.cyl_mesh((x + dx, yy, b - 0.02), 0.014, 0.014, 0.12, 8))
            pots += [WW.cyl_mesh((x + dx, yy, b + 0.08), 0.070, 0.045, 0.07, 14), WW.cyl_mesh((x + dx, yy, b + 0.15), 0.052, 0.032, 0.07, 14)]
            row.append((x + dx, yy, b + 0.225))
        tips.append(row)
        if i % 3 == 1:
            iron += [WW.cyl_mesh((x - 0.42, y, z + top - 2.45), 0.235, 0.235, 0.85, 24), WW.cyl_mesh((x - 0.42, y, z + top - 1.60), 0.245, 0.10, 0.07, 24),
                     WW.box_mesh((x - 0.25, y - 0.05, z + top - 2.2), (x - 0.08, y + 0.05, z + top - 2.1)), WW.box_mesh((x - 0.25, y - 0.05, z + top - 1.8), (x - 0.08, y + 0.05, z + top - 1.7))]
            pots += [WW.cyl_mesh((x - 0.42 + s, y, z + top - 1.55), 0.035, 0.025, 0.20, 10) for s in (-0.10, 0.10)]
            wires += [WW.tube_mesh([(x - 0.42 + s, y, z + top - 1.36), (x - 0.75, y - 0.1, z + top - 0.95), (x - 1.08, y - 0.115, z + top - 0.36)], 0.008, 4) for s in (-0.10,)]
    for k in range(3):
        pts = []
        for a, b in zip(tips, tips[1:]):
            for t in np.linspace(0, 1, 15)[:-1]:
                p = np.asarray(a[k]) * (1 - t) + np.asarray(b[k]) * t
                p[2] -= 0.75 * 4 * t * (1 - t)
                pts.append(p)
        wires.append(WW.tube_mesh(pts, 0.011, 5))
    for name, q, m in (("Power poles", wood, "pole"), ("Pole ironwork", iron, "iron"), ("Pole insulators", pots, "pot"), ("Power wires", wires, "line")):
        out.append(WW.quads_obj(name, *WW.merge_quads(q), [M[m]], "scenery", smooth=name != "Pole ironwork"))


def tree_mesh(seed, squat=1.0, clumps=2600):
    """A broadleaf tree 1 m high for a distant view: trunk and limbs, and leaf sprays hung over lopsided crowns. (V, F, material)."""
    rng = np.random.default_rng(seed)
    wood, crowns = [WW.tube_mesh([(0, 0, -0.03), (0.01, 0, 0.16), (0.0, 0.02, 0.34), (0.03, 0.0, 0.60)], 0.021, 7)], []
    for _ in range(11):
        a, h = rng.uniform(0, 2 * math.pi), rng.uniform(0.34, 0.86)
        reach = squat * (0.30 * math.sin(math.pi * min(1, (h - 0.12) / 0.86)) + 0.03) * rng.uniform(0.6, 1.1)
        c = np.array([reach * math.cos(a), reach * math.sin(a), h])
        crowns.append((c, rng.uniform(0.09, 0.17)))
        wood.append(WW.tube_mesh([(0.01, 0.0, 0.18 + 0.4 * (h - 0.3)), 0.55 * c + (0, 0, 0.10), c], 0.008, 5))
    V, F = WW.merge_quads(wood)
    F, C = [tuple(f) for f in F], [0] * len(F)
    V = [V]
    n = len(V[0])
    size = np.array([r**2 for _, r in crowns])
    pick = rng.choice(len(crowns), clumps, p=size / size.sum())
    d = rng.normal(size=(clumps, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    r = np.array([crowns[k][1] for k in pick]) * rng.uniform(0.55, 1.12, clumps)
    P = np.array([crowns[k][0] for k in pick]) + d * r[:, None] * (1, 1, 0.80)
    t = np.cross(d + 0.7 * rng.normal(size=d.shape), rng.normal(size=d.shape))
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    q = np.cross(d, t) + 0.4 * rng.normal(size=d.shape)
    w, h = 0.013 * rng.uniform(0.6, 1.5, (clumps, 1)), 0.018 * rng.uniform(0.6, 1.5, (clumps, 1))
    V.append(np.stack([P - w * t - 0.4 * h * q, P + w * t - h * q, P + 0.8 * w * t + h * q, P - 0.9 * w * t + 0.7 * h * q], 1).reshape(-1, 3))
    F += [(n + 4 * i, n + 4 * i + 1, n + 4 * i + 2, n + 4 * i + 3) for i in range(clumps)]
    C += [1 + int(v) for v in rng.random(clumps) < 0.35]
    return np.concatenate(V), F, C


def trees(out):
    """A hedgerow across the fields, copses beyond it and scrub along the wire, from a few light trees shared by all."""
    mats = [_haze(R.pbr("Tree bark", (0.050, 0.041, 0.032), 0.9))]
    for name, c in (("Leaves in the sun", (0.058, 0.066, 0.024)), ("Leaves in shade", (0.030, 0.038, 0.016))):
        m = R.pbr(name, c, 0.8)
        R.bsdf(m).inputs["Specular IOR Level"].default_value = 0.2
        mats.append(_haze(m))
    src = {}
    for kind, seed, squat, n in (("oak", 3, 1.0, 2600), ("broad oak", 8, 1.2, 2600), ("ash", 15, 0.8, 1900), ("scrub", 21, 1.6, 2600)):
        V, F, C = tree_mesh(seed, squat, n)
        src[kind] = WW.quads_obj(f"Tree pattern {seed}", V, F, mats, "scenery", fmat=C, smooth=False)
        src[kind].location = (900.0, 900.0, -60.0)  # (the pattern itself stands out of sight, behind the lens)
        out.append(src[kind])
    rng = np.random.default_rng(31)
    spots = []

    def at(deg, d):
        a = math.radians(AIM + deg)
        return LENS[0] + d * math.cos(a), LENS[1] + d * math.sin(a)
    for deg in np.arange(-17, 17, 0.62):  # a hedgerow, thick and thin
        d = 205 + 55 * math.sin(0.21 * deg + 0.5) + rng.normal(0, 7)
        if rng.random() < 0.86:
            spots.append((*at(deg + rng.normal(0, 0.2), d), ("oak", "broad oak")[int(rng.random() < 0.45)], rng.uniform(5.0, 9.5)))
    for deg0, d0, n in ((-9.5, 118, 4), (12.0, 138, 5), (3.5, 330, 9), (-6.0, 420, 11), (11, 470, 10)):
        for _ in range(n):
            spots.append((*at(deg0 + rng.normal(0, 170 / d0), d0 * rng.uniform(0.93, 1.07)), ("oak", "broad oak", "ash")[int(rng.integers(0, 3))], rng.uniform(5.5, 10.5)))
    for y in np.arange(-34, 12, 2.7):  # scrub along the fence
        if rng.random() < 0.42:
            spots.append((13.9 + rng.normal(0, 0.45), y + rng.normal(0, 0.9), "scrub", rng.uniform(0.5, 1.15)))
    for i, (x, y, kind, h) in enumerate(spots):
        e = bpy.data.objects.new(f"Roadside tree {i}", src[kind].data)
        bpy.context.collection.objects.link(e)
        e.matrix_basis = Matrix.Translation((x, y, float(ground_z(x, y)))) @ Matrix.Rotation(rng.uniform(0, 6.28), 4, "Z") @ Matrix.Diagonal((h, h, h, 1.0))
        e["part"] = "scenery"
        out.append(e)


def build() -> dict:
    """{"show": objects for the car shots only, "hide": the highway's own pieces they replace}; both start as the other sets want them."""
    M = {"post": WW.pole_wood("Fence post wood"), "pole": WW.pole_wood("Power pole wood"), "wire": R.pbr("Galvanised fence wire", (0.46, 0.45, 0.43), 0.50, 0.7),
         "iron": R.pbr("Weathered pole iron", (0.17, 0.17, 0.165), 0.55, 0.8), "pot": R.pbr("Brown glazed insulator", (0.060, 0.028, 0.018), 0.15, Coat_Weight=0.5),
         "line": R.pbr("Weathered conductor", (0.10, 0.10, 0.10), 0.55, 0.8), "stone": R.pbr("Loose stone", (0.170, 0.150, 0.125), 0.9)}
    out = []
    lo = WW.X_LS[0] + OFF
    out.append(WW.quads_obj("Country road", [(lo, -160, 0), (EDGE, -160, 0), (EDGE, 160, 0), (lo, 160, 0)], [(0, 1, 2, 3)], [asphalt()], "scenery", smooth=False))
    hide = [o for o in bpy.data.objects if o.name in HIDE]
    for name, mt in (("Ground", field()), ("Hills", hillside())):
        src = bpy.data.objects[name]
        o = src.copy()  # (its mesh is shared; the material is this object's own)
        o.name = "Roadside " + name.lower()
        bpy.context.collection.objects.link(o)
        o.material_slots[0].link = "OBJECT"
        o.material_slots[0].material = mt
        o["part"] = "scenery"
        out.append(o)
    rng = np.random.default_rng(4)
    V, F, C = blades(rng, 5200)
    tuft = []
    for name, c in (("Dry grass blade", (0.150, 0.118, 0.060)), ("Green grass blade", (0.058, 0.070, 0.026))):
        m = R.pbr(name, c, 0.75)
        R.bsdf(m).inputs["Specular IOR Level"].default_value = 0.25
        tuft.append(m)
    out.append(WW.quads_obj("Verge grass", V, F, tuft, "scenery", fmat=C))
    out.append(WW.quads_obj("Verge stones", *stones(rng), [M["stone"]], "scenery"))
    fence(M, out)
    power_line(M, out)
    trees(out)
    for o in out:
        o.hide_render = True
    return {"show": out, "hide": hide}
