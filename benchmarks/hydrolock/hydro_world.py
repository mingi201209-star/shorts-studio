"""EP.63 world (Blender): EP.62's interstate through farmland at golden hour (wheel_off.wheel_world: its road, verges, fences, power
line, trees and hills), sagging through a dip that is flooded.

The road and the land beside it sag by hydro_geom.dip(y) (a metre at y = 0, nothing past 70 m either side) and the land rises gently
away from the road's corridor (a shallow valley, so the flood stays in it); the flood is one sheet of muddy water at WATER_Z over the
corridor: 0.45 m deep on the road at the dip's bottom, in the ditches and the median's swale along the whole road (after the rain).
Its sheet is a grid, fine (8 cm) where the car drives (the renderer raises it there each frame: hydro_sim.surface), coarse elsewhere.

Parts: road, line, verge, fence, pole, tree, hill, water. No text anywhere (no signs)."""
from __future__ import annotations

import numpy as np

from benchmarks.hydrolock import hydro_geom as g
from benchmarks.wheel_off import wheel_world as WW

X_C = 0.5 * (WW.FAR_OUT + WW.X_RS[1])            # the road corridor's middle (x)
RISE = (0.05, 50.0, 60.0)                         # the land rises 5 % from 50 m off the corridor's middle, for 60 m (3 m in all)
DIP_STEP = 0.5                                    # the road's and lines' subdivision along y in the dip (m)
WATER_X = (X_C - 75.0, X_C + 75.0)
FINE = {"x": (-10.0, 10.0, 0.08), "y": (-37.0, 14.0, 0.08)}     # the water's fine grid (where the car drives)

_BASE_GROUND = WW.ground_z


def dip_arr(y):
    y = np.asarray(y, np.float64)
    return np.where(np.abs(y) < g.DIP_HALF, g.DIP_MAX * np.cos(0.5 * np.pi * y / g.DIP_HALF) ** 2, 0.0)


def ground_z(x, y):
    """EP.62's ground, sagged by the dip and lifted away from the corridor."""
    x, y = np.asarray(x, np.float64), np.asarray(y, np.float64)
    a, x0, w = RISE
    return _BASE_GROUND(x, y) - dip_arr(y) + a * np.clip(np.abs(x - X_C) - x0, 0.0, w)


WW.ground_z = ground_z                            # (the fences, poles and trees stand on it: wheel_world reads its own global)


def _ybreaks(y0, y1):
    lo, hi = max(y0, -g.DIP_HALF - 1.0), min(y1, g.DIP_HALF + 1.0)
    inner = np.arange(np.ceil(lo / DIP_STEP) * DIP_STEP, hi, DIP_STEP) if lo < hi else np.zeros(0)
    return np.unique(np.concatenate([[y0, y1], inner[(inner > y0) & (inner < y1)]]))


def rects_dip(name, rects, dz, mats, part, parent=None, fmat=None):
    """WW.rects_obj on the sagging road: each rectangle (x0, x1, y0, y1) cut along y in the dip and laid on road_z + dz."""
    V, F, FM = [], [], []
    for k, (x0, x1, y0, y1) in enumerate(rects):
        ys = _ybreaks(y0, y1)
        z = -dip_arr(ys) + dz
        base = len(V)
        for y, zz in zip(ys, z):
            V += [(x0, y, zz), (x1, y, zz)]
        for i in range(len(ys) - 1):
            F.append([base + 2 * i, base + 2 * i + 1, base + 2 * i + 3, base + 2 * i + 2])
            FM.append(fmat[k] if fmat is not None else 0)
    return WW.quads_obj(name, np.asarray(V), F, mats, part, parent, FM if fmat is not None else None, smooth=False)


def carriageway(W, name, parent=None, mb=None):
    from mathutils import Matrix
    root = WW.S.empty(name, parent=parent, mb=mb or Matrix.Identity(4))
    rects = [(WW.X_LL[0], WW.X_RL[1], WW.Y0, WW.Y1), (WW.X_RS[0], WW.X_RS[1], WW.Y0, WW.Y1), (WW.X_LS[0], WW.X_LS[1], WW.Y0, WW.Y1)]
    o = rects_dip(f"{name} pavement", rects, 0.0, [W["asphalt"], W["shoulder"]], "road", root, fmat=[0, 1, 1])
    hw = WW.LINE_W / 2
    rects_dip(f"{name} edge line", [(WW.X_RL[1], WW.X_RL[1] + WW.LINE_W, WW.Y0, WW.Y1)], 0.002, [W["white"]], "line", root)
    rects_dip(f"{name} centre line", [(WW.X_LL[0] - WW.LINE_W, WW.X_LL[0], WW.Y0, WW.Y1)], 0.002, [W["yellow"]], "line", root)
    rects_dip(f"{name} lane line", WW._dashes(WW.X_RL[0] - hw, WW.X_RL[0] + hw), 0.002, [W["white"]], "line", root)
    return {"root": root, "pavement": o}


def road(W, parent=None):
    import math
    from mathutils import Matrix
    ours = carriageway(W, "Carriageway", parent)
    far = carriageway(W, "Far carriageway", parent,
                      Matrix.Translation((WW.FAR + WW.X_LS[0], 0.0, 0.0)) @ Matrix.Rotation(math.pi, 4, "Z"))
    return {"ours": ours, "far": far}


def ground(W, parent=None):
    xs = np.unique(np.concatenate([[p[0] for p in WW.PROFILE if abs(p[0]) < 2700], np.arange(-90.0, 90.0, 0.5),
                                   np.arange(-400.0, 400.0, 5.0), np.arange(-2600.0, 2601.0, 50.0)]))
    xs = xs[(xs >= -2600) & (xs <= 2600)]
    ys = np.unique(np.concatenate([np.arange(-600.0, 800.0, 10.0), np.arange(-2600.0, 2601.0, 50.0),
                                   np.arange(-g.DIP_HALF - 6.0, g.DIP_HALF + 6.0, 2.0)]))
    X, Y = np.meshgrid(xs, ys)
    return WW.grid_obj("Ground", X, Y, ground_z(X, Y), [W["grass"]], "verge", parent)


def water_axes():
    """The water grid's x and y: fine over the car's path, coarse out to the corridor's sides and along the ditches."""
    fx, fy = FINE["x"], FINE["y"]
    xs = np.unique(np.round(np.concatenate([np.arange(WATER_X[0], fx[0] - 1.0, 2.0), np.arange(fx[0], fx[1] + 1e-9, fx[2]),
                                            np.arange(fx[1] + 2.0, WATER_X[1], 2.0), [WATER_X[1]]]), 6))
    fine = np.arange(fy[0], fy[1] + 1e-9, fy[2])
    mid = np.arange(-80.0, 80.0, 2.0)
    coarse = np.arange(WW.Y0, WW.Y1 + 1.0, 20.0)
    ys = np.unique(np.round(np.concatenate([coarse[(coarse < -80.0) | (coarse > 80.0)], mid[(mid < fy[0] - 1.0) | (mid > fy[1] + 1.0)],
                                            fine]), 6))
    return xs, ys


def water(Wm, parent=None):
    xs, ys = water_axes()
    X, Y = np.meshgrid(xs, ys)
    o = WW.grid_obj("Flood", X, Y, np.full(X.shape, g.WATER_Z), [Wm], "water", parent)
    o["nx"], o["ny"] = len(xs), len(ys)
    return o, X, Y


def _no_tar(W) -> None:
    """No sealed cracks on this road: from the snorkel shot's low 3/4 view one ran out from under the parked car like a dropped hose
    (the owner's 'nothing crude'). Their patches' mask (wheel_world._tar: a smoothstep of a slow noise from 0.56 to 0.62) is moved
    out of the noise's range."""
    for mt in W.values():
        if not getattr(mt, "node_tree", None):
            continue
        for n in mt.node_tree.nodes:
            if (n.bl_idname == "ShaderNodeMapRange" and abs(n.inputs["From Min"].default_value - 0.56) < 1e-6
                    and abs(n.inputs["From Max"].default_value - 0.62) < 1e-6):
                n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = 2.0, 2.1


def build(water_mat, W=None, parent=None, with_trees=True) -> dict:
    WW.fetch()
    W = W or WW.world_materials()
    _no_tar(W)
    root = WW.S.empty("World", parent=parent)
    out = {"root": root, "W": W, "road": road(W, root), "ground": ground(W, root), "hills": WW.hills(W, root)}
    WW.fence(W, 30.0, root)
    WW.fence(W, WW.FAR_OUT - 28.0, root)
    WW.power_line(W, 38.0, root)
    out["trees"] = WW.trees(root) if with_trees else []
    out["water"], out["wx"], out["wy"] = water(water_mat, root)
    return out


grade = WW.grade
