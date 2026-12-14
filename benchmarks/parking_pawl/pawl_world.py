"""EP.65 world (Blender): a residential street climbing a steep hill (20 %), at golden hour (kloppenheim_06, as EP.62-EP.64).

The street (pawl_geom: x across, y uphill, z up; the street's surface z = road_z(y)): two 4 m lanes of worn asphalt with a double
yellow line, concrete kerbs and pavements on both sides, grass verges with street trees (Poly Haven's oaks, CC0) and hedges, the
hillside beyond (rising on the -x side, falling away on the +x side), the valley floor below the hill and foothills on the horizon,
faded by the air (wheel_world.grade's haze). No houses, no signs, no text.

Parts: road, line, kerb, walk, verge, tree, hill, pole."""
from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Matrix

from benchmarks.doorhandle import door_real as R
from benchmarks.parking_pawl import pawl_geom as g
from benchmarks.wheel_off import wheel_set as S
from benchmarks.wheel_off import wheel_world as WW

Y_MIN, Y_MAX = -420.0, 520.0
_road_z = np.vectorize(g.road_z)


def road_z(y):
    return _road_z(np.asarray(y, np.float64))


def _ys(step_fine=1.0, step=4.0):
    """Stations along the street: fine where the cars and cameras are (and over the vertical curves), coarser beyond."""
    a = np.arange(Y_MIN, -120.0, 10.0)
    b = np.arange(-120.0, g.G_Y0 - g.CURVE_L - 5.0, step)
    c = np.arange(g.G_Y0 - g.CURVE_L - 5.0, g.G_Y1 + g.CURVE_L + 5.0, step_fine)
    d = np.arange(g.G_Y1 + g.CURVE_L + 5.0, 200.0, step)
    e = np.arange(200.0, Y_MAX + 1e-6, 10.0)
    return np.unique(np.concatenate([a, b, c, d, e]))


# ------------------------------------------------------------------------------------------------ materials

def concrete(name, tone=(0.46, 0.45, 0.42), joints=1.5, cracks=True):
    """Weathered concrete: a fine aggregate grain, broad stains, dark joints every `joints` metres along y (the pavement's slabs;
    the kerb's sections)."""
    mt = R.pbr(name, tone, 0.86)
    b = R.bsdf(mt)
    co = WW._co(mt)
    grain = WW._noise(mt, co, 260.0, 6.0, 0.6)
    stain = WW._ramp(mt, WW._noise(mt, co, 0.6, 4.0, 0.6), 0.3, 0.75, 0.82, 1.08)
    xyz = WW._sep(mt, co)
    ph = WW._math(mt, "FRACT", WW._math(mt, "DIVIDE", xyz[1], joints))
    joint = WW._math(mt, "MAXIMUM", WW._ramp(mt, ph, 0.006, 0.0), WW._ramp(mt, ph, 0.994, 1.0))
    shade = WW._math(mt, "MULTIPLY", stain, WW._math(mt, "ADD", 0.9, WW._math(mt, "MULTIPLY", grain, 0.2)))
    col = WW._scale_rgb(mt, WW._mix(mt, 0.0, tone, tone), shade)
    col = WW._mix(mt, joint, col, (0.08, 0.08, 0.075))
    S._l(mt, col, b.inputs["Base Color"])
    S._l(mt, WW._bump(mt, WW._math(mt, "SUBTRACT", grain, joint), 0.35, 0.002), b.inputs["Normal"])
    return mt


def materials() -> dict:
    W = WW.world_materials()
    W["kerb"] = concrete("Kerb concrete", (0.52, 0.51, 0.48), joints=1.0)
    W["walk"] = concrete("Pavement concrete", (0.47, 0.46, 0.43), joints=1.5)
    W["grass"] = WW.dry_grass("Street grass", edges=(g.WALK[1], -g.WALK[1]))
    W["post"] = R.pbr("Lamp post", (0.06, 0.065, 0.07), 0.45, 0.6)
    return W


# ------------------------------------------------------------------------------------------------ the street

def _strip(name, x0, x1, dz, ys, mats, part, parent, dz1=None):
    """A strip across x0..x1 following the street (its height road_z(y) + dz at x0, + dz1 at x1)."""
    dz1 = dz if dz1 is None else dz1
    X, Y = np.meshgrid(np.array([x0, x1]), ys)
    Z = road_z(Y) + np.where(X == x0, dz, dz1)
    return WW.grid_obj(name, X, Y, Z, mats, part, parent)


def kerb(W, side: int, ys, parent):
    """The kerb on one side (side -1: x < 0): a vertical face from the gutter up 15 cm, a rounded top, its back on the pavement."""
    h, w, r = g.KERB_H, g.KERB_W, 0.025
    prof = [(0.0, -0.02), (0.0, h - r)] + [(r - r * math.cos(a), h - r + r * math.sin(a)) for a in np.linspace(0.0, math.pi / 2, 5)[1:]] \
        + [(w, h), (w, -0.02)]
    xs = [side * (g.ROAD_HALF + p[0]) for p in prof]
    V, F = [], []
    n = len(prof)
    for j, y in enumerate(ys):
        z0 = float(road_z(y))
        for (px, pz), x in zip(prof, xs):
            V.append((x, y, z0 + pz))
    for j in range(len(ys) - 1):
        for k in range(n - 1):
            a, b = j * n + k, j * n + k + 1
            c, d = (j + 1) * n + k + 1, (j + 1) * n + k
            F.append((a, b, c, d) if side > 0 else (a, d, c, b))
    return WW.quads_obj(f"Kerb {side:+d}", np.array(V), F, [W["kerb"]], "kerb", parent, smooth=False)


def street(W, parent=None) -> dict:
    root = S.empty("Street", parent=parent)
    ys = _ys()
    out = {"root": root}
    out["road"] = _strip("Street asphalt", -g.ROAD_HALF, g.ROAD_HALF, 0.0, ys, [W["asphalt"]], "road", root)
    # a double yellow line down the middle (two 10 cm lines 16 cm apart), and white edge lines 30 cm off the kerbs
    lines = []
    for x0, x1, mat in ((-0.18, -0.08, W["yellow"]), (0.08, 0.18, W["yellow"])):
        lines.append(_strip(f"Centre line {x0:+.2f}", x0, x1, 0.002, ys, [mat], "line", root))
    out["lines"] = lines
    out["kerbs"] = [kerb(W, s, ys, root) for s in (-1, 1)]
    walks = []
    for s in (-1, 1):
        x0, x1 = s * g.WALK[0], s * g.WALK[1]
        lo, hi = (x0, x1) if s > 0 else (x1, x0)
        walks.append(_strip(f"Pavement {s:+d}", lo, hi, g.KERB_H if s > 0 else g.KERB_H + 0.02, ys, [W["walk"]], "walk", root,
                            dz1=g.KERB_H + 0.02 if s > 0 else g.KERB_H))
    out["walks"] = walks
    return out


# ------------------------------------------------------------------------------------------------ the land

def _waves(x, y, seed, n=10, lmin=40.0, lmax=600.0):
    return WW._waves(x, y, seed, n, lmin, lmax)


def ground_z(x, y):
    """The land's height beside the street: the pavement's back edge (17 cm over the street), a verge, then the hillside: rising
    on the -x side, falling away on the +x side; gentle waves that grow with distance from the street."""
    x, y = np.asarray(x, np.float64), np.asarray(y, np.float64)
    base = road_z(y) + g.KERB_H + 0.02
    ax = np.abs(x)
    d = np.clip(ax - g.WALK[1], 0.0, None)
    side = np.where(x < 0, 0.16, -0.10)                 # the hillside's cross fall beyond the verge
    beyond = np.clip(ax - g.VERGE[1], 0.0, None)
    z = base + 0.04 * np.minimum(d, 3.0) * np.where(x < 0, 1.0, -0.5) + side * beyond * np.minimum(1.0, beyond / 30.0)
    # far out the hillside levels off (the land does not climb for ever)
    z = z - np.where(x < 0, 0.12, -0.06) * np.clip(ax - 140.0, 0.0, None)
    amp = 0.25 * WW._smoothstep(12.0, 40.0, ax) + 6.0 * WW._smoothstep(60.0, 400.0, ax)
    return z + amp * _waves(x, y, 7)


def land(W, parent=None) -> list:
    out = []
    for s in (-1, 1):
        near = np.concatenate([np.arange(g.WALK[1], 12.0, 0.5), np.arange(12.0, 60.0, 2.0), np.arange(60.0, 400.0, 10.0),
                               np.arange(400.0, 2601.0, 100.0)])
        xs = s * near
        xs = np.sort(xs)
        ys = np.unique(np.concatenate([_ys(2.0, 6.0), np.arange(-2600.0, Y_MIN, 100.0), np.arange(Y_MAX, 2601.0, 100.0)]))
        X, Y = np.meshgrid(xs, ys)
        Z = ground_z(X, Y)
        Z = np.where(np.abs(X) <= g.WALK[1] + 1e-6, road_z(Y) + g.KERB_H + 0.02, Z)
        out.append(WW.grid_obj(f"Hillside {s:+d}", X, Y, Z, [W["grass"]], "verge", parent))
    return out


# ------------------------------------------------------------------------------------------------ trees, hedges, lamp posts

def _tree_spots(seed=3):
    """Street trees along both verges (every 11-16 m, staggered), hedges along the pavement's back on the -x side, groves and
    single trees on the hillsides; none where the cameras look at the parked cars past the trees."""
    rng = np.random.default_rng(seed)
    spots = []
    for s in (-1, 1):
        y = Y_MIN + rng.uniform(0, 8)
        while y < Y_MAX:
            x = s * rng.uniform(7.2, 8.6)
            spots.append((x, y, "island_tree_01" if rng.random() < 0.5 else "island_tree_02"))
            y += rng.uniform(11.0, 16.0)
    y = Y_MIN
    while y < Y_MAX:                                      # the hedge on the -x side
        spots.append((-(g.WALK[1] + 0.9 + rng.normal(0, 0.15)), y, "island_tree_03"))
        y += rng.uniform(2.2, 3.4)
    for _ in range(90):                                   # groves and single trees on the hillsides
        s = -1 if rng.random() < 0.6 else 1
        cx = s * (16.0 + rng.exponential(60.0))
        cy = rng.uniform(Y_MIN, Y_MAX)
        for _k in range(int(rng.integers(2, 9))):
            x, y = cx + rng.normal(0, 8.0), cy + rng.normal(0, 10.0)
            if abs(x) > 14.0:
                spots.append((x, y, ("island_tree_01", "island_tree_02", "tree_small_02")[int(rng.integers(0, 3))]))
    return spots, rng


# the crash and the slide after it stay in the sun: the two street trees down the hill on the right, whose crowns shaded the two cars
# from the low sun (it comes from there), are left out (their random draws are still made, so no other tree moves)
SUNLIT_CRASH = ((8.17, 26.01), (7.46, 14.96))


def left_out(x, y) -> bool:
    return any(math.hypot(x - a, y - b) < 0.05 for a, b in SUNLIT_CRASH)


def trees(parent=None, seed=3):
    srcs = {k: WW._tree_source(k) for k in WW.TREE_KINDS}
    spots, rng = _tree_spots(seed)
    out = []
    for i, (x, y, kind) in enumerate(spots):
        col, h = srcs[kind]
        lo, hi = WW.TREE_KINDS[kind]
        if kind == "island_tree_03":
            lo, hi = 1.4, 2.0
        s = rng.uniform(lo, hi) / h
        if left_out(x, y):
            rng.uniform(0, 2 * math.pi), rng.uniform(0.9, 1.1)
            continue
        e = bpy.data.objects.new(f"Tree {i}", None)
        bpy.context.collection.objects.link(e)
        e.instance_type = "COLLECTION"
        e.instance_collection = col
        e.parent = parent
        e.matrix_basis = (Matrix.Translation((x, y, float(ground_z(x, y)))) @ Matrix.Rotation(rng.uniform(0, 2 * math.pi), 4, "Z")
                          @ Matrix.Diagonal((s, s, s * rng.uniform(0.9, 1.1), 1.0)))
        e["part"] = "tree"
        out.append(e)
    return out


def lamp_posts(W, parent=None):
    """Street lamps on the +x pavement every 36 m: a dark steel pole, an arm over the road, a flat head (unlit: daylight)."""
    parts_pole, parts_head = [], []
    for y in np.arange(-150.0, 260.0, 36.0):
        x = g.WALK[1] - 0.45
        z0 = float(road_z(y)) + g.KERB_H + 0.02
        parts_pole.append(WW.cyl_mesh((x, y, z0), 0.085, 0.06, 7.5, 14))
        parts_pole.append(WW.box_mesh((x - 1.6, y - 0.03, z0 + 7.3), (x + 0.02, y + 0.03, z0 + 7.38)))
        parts_head.append(WW.box_mesh((x - 1.95, y - 0.16, z0 + 7.18), (x - 1.35, y + 0.16, z0 + 7.30)))
    V, F = WW.merge_quads(parts_pole)
    a = WW.quads_obj("Lamp posts", V, F, [W["post"]], "pole", parent, smooth=False)
    V, F = WW.merge_quads(parts_head)
    b = WW.quads_obj("Lamp heads", V, F, [W["lamp_head"]], "pole", parent, smooth=False)
    return [a, b]


def build(with_trees=True) -> dict:
    WW.fetch()
    W = materials()
    root = S.empty("World")
    out = {"root": root, "W": W}
    out.update(street(W, root))
    out["land"] = land(W, root)
    out["hills"] = WW.hills(W, root)
    out["posts"] = lamp_posts(W, root)
    out["trees"] = trees(root) if with_trees else []
    return out
