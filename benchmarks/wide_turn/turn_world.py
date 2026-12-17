"""EP.67 world (Blender): the intersection the rig turns at (turn_geom's layout, road frame: x east, y north, z up).

- The streets: Main Street (north-south) and the cross street (east-west), two 12 ft lanes each way, aged asphalt (the wheel paths
  polished darker along each lane, sealed cracks in patches; the box where they cross worn in both directions), a concrete gutter pan
  along every curb.
- The corners: a 6 in concrete curb swept round each block (straight, then a 35 ft return, then straight), a grass parkway with street
  trees, a jointed sidewalk, the return all concrete (a ramp to each crosswalk, its yellow warning tiles), lawns behind.
- Paint: double yellow centre lines, dashed white lane lines (a solid run up to each stop line), the stop lines, continental
  crosswalks on all four legs.
- Hardware: a mast-arm signal pole on each corner (the arm over its approach's lanes, three-lens heads with yellow-bordered
  backplates, a street-name sign), a cobra-head street light on each signal pole, a fire hydrant, storm drain grates in the gutters,
  manhole covers.
- Behind: a one-storey retail block and its lot on the north-west corner, a brick office on the north-east one, trees elsewhere
  (Poly Haven trees, CC0), lawns out to the horizon of the sky.

Every mesh carries "part": road, gutter, curb, walk, grass, paint, pole, signal, building, tree, hydrant."""
from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from benchmarks.doorhandle import door_real as R
from benchmarks.wheel_off import wheel_set as S
from benchmarks.wheel_off import wheel_world as WW
from benchmarks.wide_turn import turn_geom as G

LEN = 220.0                              # each street's reach from the centre
SIDES = ((1, -1), (1, 1), (-1, 1), (-1, -1))   # the four blocks: SE, NE, NW, SW
CURB_TOP = 0.15                          # the curb's top width
CURB_PROFILE = ((0.0, 0.0), (0.012, 0.118), (0.030, 0.142), (0.055, G.CURB_H), (CURB_TOP, G.CURB_H))
TREE_SPACING = 11.0
_l, _n = S._l, S._n


# ------------------------------------------------------------------------------------------------ materials

def street_asphalt(name, axis: str):
    """Aged asphalt for one street: the travel lanes' wheel paths (two per lane, LANE wide, lanes centred on the street's middle +-
    LANE/2 and 3 LANE/2) polished darker along `axis` ("y": Main Street, "x": the cross street, "": the box, worn both ways), sealed
    cracks, a faint oil band down each lane's middle, patches of newer and older mix."""
    mt = R.pbr(name, (0.1, 0.1, 0.1), 0.8)
    b = R.bsdf(mt)
    co = WW._co(mt)
    big = WW._ramp(mt, WW._noise(mt, co, 0.05, 3.0), 0.35, 0.65)
    diff = WW._two_scale(mt, "asphalt_pit_lane", "diff", co, 2.6, big)
    rough = WW._two_scale(mt, "asphalt_pit_lane", "rough", co, 2.6, big)
    nrm = WW._two_scale(mt, "asphalt_pit_lane", "nor_gl", co, 2.6, big)
    xyz = WW._sep(mt, co)
    if axis:
        across = xyz[0] if axis == "y" else xyz[1]
        # u: the distance from the nearest lane centre (lanes centred on +-LANE/2 +- k LANE)
        t = WW._math(mt, "DIVIDE", WW._math(mt, "SUBTRACT", across, G.LANE / 2), G.LANE)
        u = WW._math(mt, "ABSOLUTE", WW._math(mt, "MULTIPLY", WW._math(mt, "SUBTRACT", t, WW._math(mt, "ROUND", t)), G.LANE))
        wheel_path = WW._ramp(mt, WW._math(mt, "ABSOLUTE", WW._math(mt, "SUBTRACT", u, 0.88)), 0.42, 0.16)
        oil = WW._math(mt, "MULTIPLY", WW._ramp(mt, u, 0.42, 0.10), WW._ramp(mt, WW._noise(mt, co, 0.4, 3.0), 0.35, 0.7, 0.4, 1.0))
    else:
        wheel_path = WW._ramp(mt, WW._noise(mt, co, 0.08, 2.0), 0.45, 0.62, 0.0, 0.7)
        oil = WW._ramp(mt, WW._noise(mt, co, 0.25, 3.0), 0.55, 0.75, 0.0, 0.8)
    patch = WW._ramp(mt, WW._noise(mt, co, 0.018, 4.0, 0.6), 0.3, 0.7, 0.86, 1.12)
    shade = WW._math(mt, "MULTIPLY", patch, WW._math(mt, "MULTIPLY",
                                                     WW._math(mt, "SUBTRACT", 1.0, WW._math(mt, "MULTIPLY", wheel_path, 0.16)),
                                                     WW._math(mt, "SUBTRACT", 1.0, WW._math(mt, "MULTIPLY", oil, 0.22))))
    col = WW._scale_rgb(mt, WW._hsv(mt, diff, s=0.5, v=1.85), shade)
    tar = WW._math(mt, "MULTIPLY", WW._tar(mt, co), WW._ramp(mt, WW._noise(mt, co, 0.012, 2.0), 0.55, 0.7, 0.0, 0.55))
    _l(mt, WW._mix(mt, tar, col, (0.016, 0.016, 0.016)), b.inputs["Base Color"])
    r = WW._math(mt, "MULTIPLY", WW._bw(mt, rough), WW._math(mt, "SUBTRACT", 1.0, WW._math(mt, "MULTIPLY", wheel_path, 0.28)))
    _l(mt, WW._mixf(mt, tar, WW._math(mt, "MULTIPLY", r, 1.05, clamp=True), 0.22), b.inputs["Roughness"])
    _l(mt, WW._bump(mt, tar, 0.25, 0.004, WW._normal_map(mt, nrm, 0.9)), b.inputs["Normal"])
    return mt


def concrete(name, size_m, tint, joints: float = 0.0, joint_axis: str = "radial"):
    """Concrete (Poly Haven's concrete_floor_02, box-projected), tinted; with `joints` the sidewalk's tooled control joints every
    `joints` metres (dark grooves) are cut in by the mesh's own UVs (u along the walk), so they run square across it round the
    corner too."""
    mt = R.textured(name, "concrete_floor_02", size_m, tint, 1.0, 0.5)
    if joints <= 0.0:
        return mt
    b = R.bsdf(mt)
    uv = _n(mt, "ShaderNodeUVMap")
    sep = _n(mt, "ShaderNodeSeparateXYZ")
    _l(mt, uv.outputs["UV"], sep.inputs["Vector"])
    ph = WW._math(mt, "FRACT", WW._math(mt, "DIVIDE", sep.outputs["X"], joints))
    groove = WW._math(mt, "MULTIPLY", WW._ramp(mt, ph, 0.006, 0.0), 1.0)
    groove = WW._math(mt, "MAXIMUM", groove, WW._ramp(mt, ph, 0.994, 1.0))
    base = b.inputs["Base Color"].links[0].from_socket
    _l(mt, WW._mix(mt, groove, base, (0.08, 0.08, 0.075)), b.inputs["Base Color"])
    nrm_in = b.inputs["Normal"].links[0].from_socket if b.inputs["Normal"].links else None
    _l(mt, WW._bump(mt, WW._math(mt, "SUBTRACT", 1.0, groove), 0.6, 0.004, nrm_in), b.inputs["Normal"])
    return mt


def lawn(name="Lawn"):
    """Mown grass (leafy_grass, the colour pulled toward a late-summer green), patchier where it meets the walks."""
    mt = R.pbr(name, (0.1, 0.2, 0.05), 0.9)
    b = R.bsdf(mt)
    co = WW._co(mt)
    big = WW._ramp(mt, WW._noise(mt, co, 0.06, 3.0), 0.35, 0.65)
    diff = WW._two_scale(mt, "leafy_grass", "diff", co, 1.6, big)
    nrm = WW._two_scale(mt, "leafy_grass", "nor_gl", co, 1.6, big)
    patch = WW._ramp(mt, WW._noise(mt, co, 0.09, 4.0, 0.6), 0.3, 0.75, 0.75, 1.15)
    col = WW._scale_rgb(mt, WW._hsv(mt, diff, h=0.545, s=1.35, v=0.85), patch)
    dry = WW._ramp(mt, WW._noise(mt, co, 0.03, 3.0), 0.66, 0.82, 0.0, 0.55)
    _l(mt, WW._mix(mt, dry, col, (0.16, 0.15, 0.07)), b.inputs["Base Color"])
    _l(mt, WW._normal_map(mt, nrm, 0.8), b.inputs["Normal"])
    return mt


def crosswalk_paint(name="Crosswalk white", colour=(0.50, 0.50, 0.46)):
    """The crosswalk bars and the stop lines: older paint than the lines (WW.paint's wear pushed further), greyed by tyre grime in
    broad patches and broken to the asphalt's grain at more places, so a lone piece near the camera reads as paint on the road,
    not a sheet lying on it (A1's foreground: the northbound stop line's end)."""
    mt = R.pbr(name, colour, 0.5)
    b = R.bsdf(mt)
    co = WW._co(mt)
    wear = WW._math(mt, "MAXIMUM", WW._ramp(mt, WW._noise(mt, co, 3.0, 8.0, 0.7), 0.50, 0.62),
                    WW._ramp(mt, WW._noise(mt, co, 0.3, 3.0), 0.56, 0.70))
    grain = WW._two_scale(mt, "asphalt_pit_lane", "diff", co, 2.6, 0.5)
    # the paint skins over the aggregate's tops and its pits stay dark with grime, so even sound paint shows the road's grain (the
    # CI preview's frame 1: the stop line's end, flat light grey with brown blotches, still read as a board lying on the road). The
    # pits come from the same scan, size and place as the normal map below, so the shading and the relief agree.
    tops = WW._ramp(mt, WW._bw(mt, WW._img(mt, "asphalt_pit_lane", "diff", co, 2.6)), 0.018, 0.065, 0.36, 1.0)
    dirty = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 0.8, 5.0, 0.6), 0.30, 0.75), colour, (0.31, 0.31, 0.29))
    S._l(mt, WW._mix(mt, wear, WW._scale_rgb(mt, dirty, tops), WW._scale_rgb(mt, grain, 1.6)), b.inputs["Base Color"])
    S._l(mt, WW._mixf(mt, wear, 0.5, 0.8), b.inputs["Roughness"])
    S._l(mt, WW._bump(mt, WW._math(mt, "SUBTRACT", 1.0, wear), 0.4, 0.0015,
                      WW._normal_map(mt, WW._img(mt, "asphalt_pit_lane", "nor_gl", co, 2.6), 1.0)), b.inputs["Normal"])
    return mt


def materials() -> dict:
    W = {"ns": street_asphalt("Main Street asphalt", "y"), "ew": street_asphalt("Cross street asphalt", "x"),
         "box": street_asphalt("Intersection asphalt", ""),
         "gutter": concrete("Gutter concrete", 1.4, (0.80, 0.79, 0.76)),
         "curb": concrete("Curb concrete", 1.1, (0.88, 0.87, 0.84)),
         "walk": concrete("Sidewalk concrete", 2.2, (0.92, 0.91, 0.88), joints=1.5),
         "plaza": concrete("Corner concrete", 2.2, (0.90, 0.89, 0.86)),
         "grass": lawn(), "white": WW.paint("Line white", (0.60, 0.60, 0.56)), "yellow": WW.paint("Line yellow", (0.80, 0.52, 0.05)),
         "tiles": R.pbr("Warning tiles", (0.75, 0.52, 0.06), 0.55),
         "galv": R.pbr("Galvanised steel", (0.52, 0.53, 0.52), 0.42, 1.0),
         "signal": R.pbr("Signal housing", (0.62, 0.46, 0.05), 0.5, 0.0),
         "backplate": R.pbr("Backplate", (0.015, 0.015, 0.016), 0.55),
         "reflective": R.pbr("Backplate border", (0.85, 0.66, 0.05), 0.35),
         "visor": R.pbr("Visor", (0.02, 0.02, 0.022), 0.5),
         "lens_off": R.pbr("Lens dark", (0.04, 0.04, 0.04), 0.08, 0.0, Transmission_Weight=0.0),
         "sign_green": R.pbr("Street sign", (0.01, 0.16, 0.06), 0.35),
         "sign_text": R.pbr("Street sign text", (0.85, 0.85, 0.85), 0.3),
         "lamp_head": R.pbr("Luminaire", (0.30, 0.31, 0.31), 0.45, 0.6),
         "lamp_lens": R.pbr("Luminaire lens", (0.75, 0.75, 0.72), 0.15),
         "hydrant": R.pbr("Hydrant paint", (0.62, 0.05, 0.03), 0.38),
         "iron": R.pbr("Cast iron", (0.05, 0.05, 0.05), 0.65, 0.6),
         "stucco": R.textured("Stucco", "concrete_floor_02", 3.0, (0.86, 0.80, 0.70), 1.0, 0.6),
         "brick": R.pbr("Brick", (0.30, 0.10, 0.06), 0.85),
         "roof": R.pbr("Roof membrane", (0.34, 0.34, 0.33), 0.8),
         "trim": R.pbr("Coping", (0.18, 0.18, 0.18), 0.5, 0.5),
         "shop_glass": R.pbr("Storefront glass", (0.02, 0.025, 0.03), 0.05, 0.0, Coat_Weight=0.0),
         "lot": WW.lot_asphalt("Lot asphalt"), "zebra": crosswalk_paint()}
    for k, col in (("lens_green", (0.15, 1.0, 0.55)), ("lens_red", (1.0, 0.08, 0.03)), ("lens_amber", (1.0, 0.55, 0.05))):
        mt = R.pbr(k, (0.05, 0.05, 0.05), 0.1)
        bb = R.bsdf(mt)
        bb.inputs["Emission Color"].default_value = (*col, 1)
        bb.inputs["Emission Strength"].default_value = 0.0
        W[k] = mt
    return W


def signal_phase(W, ns_green: bool) -> None:
    """The lamps: Main Street green (the cross street red) or the other way round; the dark lenses stay dark."""
    W["lens_green"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 9.0
    W["lens_red"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 7.0
    W["_ns_green"] = ns_green


# ------------------------------------------------------------------------------------------------ the curb line

def outline(sx: int, sy: int, step: float = 0.25) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """A block's curb face, from Main Street's far end round the return to the cross street's far end: points (n, 2), their unit
    normals into the block, and each point's arc length."""
    R_ = G.CURB_R
    C = np.array([sx * (G.HW + R_), sy * (G.HW + R_)])
    pts, nrm = [], []
    for y in np.arange(sy * LEN, sy * (G.HW + R_), -sy * 2.0):
        pts.append((sx * G.HW, y))
        nrm.append((sx, 0.0))
    a0 = math.atan2(0.0, -sx)                     # pointing from C to the N-S curb's end of the return
    a1 = math.atan2(-sy, 0.0)
    da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
    n = max(8, int(abs(da) * R_ / step))
    for k in range(n + 1):
        a = a0 + da * k / n
        p = C + R_ * np.array([math.cos(a), math.sin(a)])
        pts.append(tuple(p))
        nrm.append(tuple((C - p) / R_))
    for x in np.arange(sx * (G.HW + R_) + sx * 2.0, sx * LEN + sx * 0.001, sx * 2.0):
        pts.append((x, sy * G.HW))
        nrm.append((0.0, sy))
    P, N = np.array(pts), np.array(nrm)
    s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    return P, N, s


def face_up(o) -> None:
    """Turn a mesh's faces so their mean normal points up (the sweeps' winding depends on which way round a block runs)."""
    me = o.data
    me.update()
    nz = np.empty(len(me.polygons) * 3)
    me.polygons.foreach_get("normal", nz)
    if nz.reshape(-1, 3)[:, 2].mean() < 0:
        me.flip_normals()
        me.update()


def ribbon(P, N, s, prof, name, mats, part, parent=None, fmat_of=None, uv_u=True):
    """A surface swept along the curb line: prof is a list of (offset into the block, height); faces up/outward; UV u = arc length,
    v = the profile's own length."""
    prof = np.asarray(prof, float)
    n, m = len(P), len(prof)
    V = np.zeros((n, m, 3))
    for j, (d, z) in enumerate(prof):
        V[:, j, :2] = P + N * d
        V[:, j, 2] = z
    idx = np.arange(n * m).reshape(n, m)
    F = np.stack([idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()], -1)
    o = WW.quads_obj(name, V.reshape(-1, 3), F, mats, part, parent)
    if uv_u:
        vlen = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(prof[:, 0]), np.diff(prof[:, 1])))])
        uv = o.data.uv_layers.new(name="UVMap")
        loops = np.empty(len(o.data.loops), np.int32)
        o.data.loops.foreach_get("vertex_index", loops)
        U = np.repeat(s, m)
        Vv = np.tile(vlen, n)
        uv.data.foreach_set("uv", np.stack([U[loops], Vv[loops]], -1).ravel().astype(np.float32))
    if fmat_of is not None:
        o.data.polygons.foreach_set("material_index", np.asarray(fmat_of(idx), np.int32))
    face_up(o)
    return o


# ------------------------------------------------------------------------------------------------ the streets

def corner_fillet(sx: int, sy: int, step: float = 0.25):
    """The road between the box's corner and a block's curb return (z = 0): a fan from the box corner to the return's arc."""
    R_ = G.CURB_R
    C = np.array([sx * (G.HW + R_), sy * (G.HW + R_)])
    a0 = math.atan2(0.0, -sx)
    a1 = math.atan2(-sy, 0.0)
    da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
    n = max(8, int(abs(da) * R_ / step))
    arc = [C + R_ * np.array([math.cos(a0 + da * k / n), math.sin(a0 + da * k / n)]) for k in range(n + 1)]
    corner = np.array([sx * G.HW, sy * G.HW])
    V = [(corner[0], corner[1], 0.0)] + [(p[0], p[1], 0.0) for p in arc]
    F = [[0, k + 1, k + 2] if (sx * sy) < 0 else [0, k + 2, k + 1] for k in range(n)]
    return np.array(V), F


def streets(W, parent=None) -> list:
    out = []
    hw = G.HW
    # the legs (each a long strip, its UVs/object coords in metres: the materials use object coordinates)
    out.append(WW.rects_obj("Main Street", [(-hw, hw, -LEN, -hw), (-hw, hw, hw, LEN)], 0.0, [W["ns"]], "road", parent))
    out.append(WW.rects_obj("Cross street", [(-LEN, -hw, -hw, hw), (hw, LEN, -hw, hw)], 0.0, [W["ew"]], "road", parent))
    box = [WW.rects_obj("Intersection box", [(-hw, hw, -hw, hw)], 0.0, [W["box"]], "road", parent)]
    for sx, sy in SIDES:
        V, F = corner_fillet(sx, sy)
        box.append(WW.quads_obj(f"Corner fillet {sx}{sy}", V, F, [W["box"]], "road", parent, smooth=False))
        face_up(box[-1])
    out += box
    # subdivide the long strips so the clip check's BVH and the displacement-free shading stay well conditioned
    for o in out:
        o.data.polygons.foreach_set("use_smooth", [False] * len(o.data.polygons))
    return out


def blocks(W, parent=None) -> dict:
    """Each block's gutter, curb, parkway, sidewalk and lawn, swept along its curb line."""
    out = {"curb": [], "gutter": [], "walk": [], "grass": []}
    z = G.CURB_H
    for sx, sy in SIDES:
        P, N, s = outline(sx, sy)
        tag = f"{'S' if sy < 0 else 'N'}{'E' if sx > 0 else 'W'}"
        out["gutter"].append(ribbon(P, N, s, [(-G.GUTTER, 0.004), (-0.02, 0.004), (0.0, 0.0)], f"Gutter {tag}", [W["gutter"]],
                                    "gutter", parent))
        out["curb"].append(ribbon(P, N, s, CURB_PROFILE, f"Curb {tag}", [W["curb"]], "curb", parent))
        # the parkway: grass along the straights, concrete round the return (the corner's plaza)
        in_return = np.array([(abs(p[0]) > G.HW + 0.01) and (abs(p[1]) > G.HW + 0.01) for p in P])
        d0, d1, d2 = CURB_TOP, CURB_TOP + G.PARKWAY, CURB_TOP + G.PARKWAY + G.WALK

        def park_mat(idx):
            k = idx[:-1, :-1].ravel() // idx.shape[1]
            ret = in_return[k] | in_return[np.minimum(k + 1, len(in_return) - 1)]
            # widen the plaza a little past the return's ends
            sk = s[k]
            s_ret = s[in_return]
            near = (sk > s_ret.min() - 2.5) & (sk < s_ret.max() + 2.5)
            return np.where(ret | near, 1, 0)

        out["grass"].append(ribbon(P, N, s, [(d0, z), (d1, z)], f"Parkway {tag}", [W["grass"], W["plaza"]], "walk", parent,
                                   fmat_of=park_mat))
        out["walk"].append(ribbon(P, N, s, [(d1, z), (d2, z)], f"Sidewalk {tag}", [W["walk"]], "walk", parent))
        # the lawn behind the walk, out to LEN (a big quad per block, its inner corner rounded by the walk's back line)
        Pb = P + N * d2
        far = np.array([sx * LEN, sy * LEN])
        V = [(p[0], p[1], z) for p in Pb] + [(far[0], far[1], z)]
        k_far = len(V) - 1
        F = [[k, k + 1, k_far] if (sx * sy) > 0 else [k + 1, k, k_far] for k in range(len(Pb) - 1)]
        out["grass"].append(WW.quads_obj(f"Lawn {tag}", np.array(V), F, [W["grass"]], "grass", parent, smooth=False))
        face_up(out["grass"][-1])
    return out


def paint(W, parent=None) -> list:
    """Double yellow centre lines, dashed white lane lines (solid for the last 30 m to each stop line), stop lines, continental
    crosswalks."""
    hw, lw = G.HW, G.LINE_W
    stop = abs(G.STOP_Y)
    cw0, cw1 = abs(G.CROSSWALK_Y[0]), abs(G.CROSSWALK_Y[1])
    yel, wht = [], []
    for sgn in (-1, 1):
        a, b = sorted((sgn * cw0, sgn * LEN))
        yel += [(-0.10 - 0.10, -0.10, a, b), (0.10, 0.20, a, b)]              # Main Street's (x across)
        yel += [(a, b, -0.20, -0.10), (a, b, 0.10, 0.20)]                     # the cross street's (y across)
    # lane lines
    for sgn in (-1, 1):
        for lx in (-G.LANE, G.LANE):
            y = stop + 30.0
            while y < LEN:
                wht.append((lx - lw / 2, lx + lw / 2, *sorted((sgn * y, sgn * (y + 3.05)))))
                wht.append((*sorted((sgn * y, sgn * (y + 3.05))), lx - lw / 2, lx + lw / 2))
                y += 12.2
            a, b = sorted((sgn * stop, sgn * (stop + 30.0)))
            wht.append((lx - lw / 2, lx + lw / 2, a, b))
            wht.append((a, b, lx - lw / 2, lx + lw / 2))
    # stop lines: northbound (x > 0, y < 0), southbound, eastbound (y < 0, x < 0), westbound
    sw = G.STOP_W
    stops = [(0.25, hw - 0.35, -stop - sw, -stop), (-hw + 0.35, -0.25, stop, stop + sw),
             (-stop - sw, -stop, -hw + 0.35, -0.25), (stop, stop + sw, 0.25, hw - 0.35)]
    # crosswalks: bars 0.6 m wide, 0.6 m apart, CROSSWALK_W long, across all four legs
    bars = []
    for k in np.arange(-hw + 0.45, hw - 0.4, 1.2):
        for sgn in (-1, 1):
            a, b = sorted((sgn * cw0, sgn * cw1))
            bars.append((k, k + 0.6, a, b))
            bars.append((a, b, k, k + 0.6))
    out = [WW.rects_obj("Yellow lines", yel, 0.0025, [W["yellow"]], "paint", parent),
           WW.rects_obj("White lines", wht, 0.0025, [W["white"]], "paint", parent),
           WW.rects_obj("Crosswalks", bars, 0.0025, [W["zebra"]], "paint", parent),
           # the stop lines in the crosswalks' worn paint: A1's corner of the northbound one, clean, read as a sheet of paper
           WW.rects_obj("Stop lines", stops, 0.0025, [W["zebra"]], "paint", parent)]
    return out


# ------------------------------------------------------------------------------------------------ hardware

def _tube(name, a, b, r0, r1, mat, part, parent, sides=20):
    a, b = np.asarray(a, float), np.asarray(b, float)
    ax = b - a
    L = float(np.linalg.norm(ax))
    V, F = WW.cyl_mesh((0.0, 0.0, 0.0), r0, r1, L, sides)
    o = WW.quads_obj(name, V, F, [mat], part, parent)
    o.matrix_basis = Matrix.Translation(Vector(a)) @ Vector((0, 0, 1)).rotation_difference(Vector(ax / L)).to_matrix().to_4x4()
    return o


def _box(name, lo, hi, mat, part, parent, mb=None, bevel=0.0):
    V, F = WW.box_mesh(lo, hi)
    o = WW.quads_obj(name, V, F, [mat], part, parent, smooth=False)
    if mb is not None:
        o.matrix_basis = mb
    if bevel > 0:
        md = o.modifiers.new("Bevel", "BEVEL")
        md.width, md.segments = bevel, 2
    return o


def signal_head(W, name, parent, mb, lit: str) -> list:
    """A three-lens vehicle signal (12 in lenses) facing its -y (toward the traffic it controls): the yellow housing, the visors,
    the backplate with its yellow reflective border; `lit` names the lit lens (red, amber, green)."""
    root = S.empty(name, parent=parent, mb=mb)
    out = [_box(f"{name} housing", (-0.18, -0.12, -0.52), (0.18, 0.12, 0.52), W["signal"], "signal", root, bevel=0.03)]
    out.append(_box(f"{name} backplate", (-0.40, 0.125, -0.70), (0.40, 0.145, 0.70), W["backplate"], "signal", root))
    for xb in ((-0.40, -0.36), (0.36, 0.40)):
        out.append(_box(f"{name} border {xb[0]}", (xb[0], 0.120, -0.70), (xb[1], 0.126, 0.70), W["reflective"], "signal", root))
    for zb in ((-0.70, -0.66), (0.66, 0.70)):
        out.append(_box(f"{name} border z{zb[0]}", (-0.40, 0.120, zb[0]), (0.40, 0.126, zb[1]), W["reflective"], "signal", root))
    for k, (zc, colour) in enumerate(((0.33, "red"), (0.0, "amber"), (-0.33, "green"))):
        mat = W[f"lens_{colour}"] if colour == lit else W["lens_off"]
        V, F = WW.cyl_mesh((0.0, 0.0, 0.0), 0.15, 0.15, 0.02, 28)
        lens = WW.quads_obj(f"{name} lens {colour}", V, F, [mat], "signal", root)
        lens.matrix_basis = Matrix.Translation((0.0, -0.121, zc)) @ Matrix.Rotation(math.pi / 2, 4, "X")
        out.append(lens)
        # the visor: a hood over the lens's top (a half tube)
        th = np.linspace(0.0, math.pi, 13)
        ring = [(0.17 * math.cos(t), 0.17 * math.sin(t)) for t in th]
        Vv = [(x, -0.12, zc + z) for x, z in ring] + [(x, -0.36, zc + z * 0.92) for x, z in ring]
        Fv = [[i, i + 1, 13 + i + 1, 13 + i] for i in range(12)]
        out.append(WW.quads_obj(f"{name} visor {colour}", np.array(Vv), Fv, [W["visor"]], "signal", root))
    return out


def mast_pole(W, name, base, arm_dir, arm_len, heads_at, face_yaw, lit, parent=None, sign_text=None) -> list:
    """A galvanised signal pole at base (x, y on the walk) with its arm out along arm_dir (unit, horizontal), heads hung at the arm
    distances heads_at, facing yaw face_yaw (radians, about z: 0 faces -y), a cobra-head light on a bracket from the pole's top."""
    out = []
    bx, by = base
    z0 = G.CURB_H
    out.append(_tube(f"{name} shaft", (bx, by, z0), (bx, by, z0 + 7.6), 0.17, 0.13, W["galv"], "pole", parent))
    out.append(_tube(f"{name} base", (bx, by, z0 - 0.05), (bx, by, z0 + 0.45), 0.25, 0.24, W["galv"], "pole", parent, sides=8))
    d = np.array([arm_dir[0], arm_dir[1], 0.0])
    a0 = np.array([bx, by, z0 + 6.4])
    a1 = a0 + d * arm_len + np.array([0.0, 0.0, 0.35])
    out.append(_tube(f"{name} arm", a0, a1, 0.11, 0.06, W["galv"], "pole", parent))
    out.append(_tube(f"{name} arm tie", np.array([bx, by, z0 + 7.3]), a0 + d * arm_len * 0.45 + np.array([0, 0, 0.16]), 0.03, 0.03,
                     W["galv"], "pole", parent, sides=10))
    for k, t in enumerate(heads_at):
        p = a0 + d * t + np.array([0.0, 0.0, 0.35 * t / arm_len])
        hang = _tube(f"{name} hanger {k}", p, p + np.array([0.0, 0.0, -0.32]), 0.03, 0.03, W["galv"], "pole", parent, sides=10)
        out.append(hang)
        mb = Matrix.Translation(Vector(p) + Vector((0.0, 0.0, -0.32 - 0.70))) @ Matrix.Rotation(face_yaw, 4, "Z")
        out += signal_head(W, f"{name} head {k}", parent, mb, lit)
    if sign_text:
        t = arm_len * 0.18
        p = a0 + d * t + np.array([0.0, 0.0, 0.05])
        mb = Matrix.Translation(Vector(p) + Vector((0, 0, -0.45))) @ Matrix.Rotation(face_yaw, 4, "Z")
        root = S.empty(f"{name} sign", parent=parent, mb=mb)
        out.append(_box(f"{name} sign panel", (-0.9, -0.012, -0.2), (0.9, 0.012, 0.2), W["sign_green"], "signal", root, bevel=0.01))
        out.append(_box(f"{name} sign border", (-0.88, -0.0135, -0.185), (0.88, -0.0125, 0.185), W["sign_text"], "signal", root))
        out.append(_box(f"{name} sign field", (-0.86, -0.0145, -0.165), (0.86, -0.0135, 0.165), W["sign_green"], "signal", root))
        out.append(_text(f"{name} sign name", sign_text, 0.2, W["sign_text"], root,
                         Matrix.Translation((0.0, -0.0155, -0.07)) @ Matrix.Rotation(math.pi / 2, 4, "X")))
    # the street light: a bracket arm from the shaft's top the other way round to the arm, and the head
    ld = -d if arm_dir is not None else np.array([1.0, 0.0, 0.0])
    l0 = np.array([bx, by, z0 + 7.5])
    l1 = l0 + np.array([ld[1], -ld[0], 0.0]) * 2.4 + np.array([0.0, 0.0, 0.6])
    out.append(_tube(f"{name} light arm", l0, l1, 0.05, 0.04, W["galv"], "pole", parent, sides=12))
    yaw = math.atan2(ld[1] * -1, -ld[0]) if False else math.atan2(-ld[0], ld[1])
    mb = Matrix.Translation(Vector(l1) + Vector((0.0, 0.0, -0.05))) @ Matrix.Rotation(yaw, 4, "Z")
    root = S.empty(f"{name} luminaire", parent=parent, mb=mb)
    out.append(_box(f"{name} luminaire head", (-0.22, -0.05, -0.12), (0.22, 0.75, 0.05), W["lamp_head"], "pole", root, bevel=0.06))
    out.append(_box(f"{name} luminaire lens", (-0.18, 0.05, -0.135), (0.18, 0.65, -0.11), W["lamp_lens"], "pole", root, bevel=0.02))
    return out


def _text(name, text, size, mat, parent, mb):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = text
    font = R.ROOT / "assets/fonts/InterDisplay-Black.otf"
    try:
        cu.font = bpy.data.fonts.load(str(font), check_existing=True)
    except RuntimeError:
        pass
    cu.size = size
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    cu.extrude = 0.0006
    o = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(mat)
    o.parent = parent
    o.matrix_basis = mb
    o["part"] = "signal"
    return o


def hardware(W, parent=None) -> list:
    """Signal poles on the four corners (each behind its walk, its arm over the lanes of the approach it faces), a hydrant, storm
    drains, manhole covers."""
    out = []
    off = CURB_TOP + G.PARKWAY + G.WALK + 0.6          # the poles stand just behind the walk
    R_ = G.CURB_R
    hw = G.HW
    q = (hw + R_ - (R_ - off) / math.sqrt(2))       # the return's 45-degree point, behind the walk
    # NE pole: its arm west over the northbound lanes (heads face south, to northbound traffic)
    out += mast_pole(W, "Pole NE", (q, q), (-1.0, 0.0), q - 0.4, [q - 1.83 - 0.0, q - 5.49], 0.0, "green", parent,
                     sign_text="ELM ST")
    # SW pole: arm east over the southbound lanes (heads face north)
    out += mast_pole(W, "Pole SW", (-q, -q), (1.0, 0.0), q - 0.4, [q - 1.83, q - 5.49], math.pi, "green", parent,
                     sign_text="ELM ST")
    # SE pole: arm north over the eastbound lanes (heads face west); NW: arm south over the westbound lanes (heads face east)
    # (the SE pole stands past the return on the cross street, not at the corner's apex: the shots from the corner's plaza look
    # straight through the apex at the trailer's tandem)
    qe = hw + off
    out += mast_pole(W, "Pole SE", (hw + R_ + 2.0, -qe), (0.0, 1.0), qe - 0.4, [qe - 1.83, qe - 5.49], -math.pi / 2, "red", parent,
                     sign_text="MAIN ST")
    out += mast_pole(W, "Pole NW", (-q, q), (0.0, -1.0), q - 0.4, [q - 1.83, q - 5.49], math.pi / 2, "red", parent,
                     sign_text="MAIN ST")
    # a hydrant on the NE parkway, storm drain grates in the gutters by the returns, two manhole covers in the box
    hx, hy = hw + CURB_TOP + 0.6, hw + R_ + 6.0
    out.append(_tube("Hydrant barrel", (hx, hy, G.CURB_H), (hx, hy, G.CURB_H + 0.62), 0.11, 0.10, W["hydrant"], "hydrant", parent))
    out.append(_tube("Hydrant bonnet", (hx, hy, G.CURB_H + 0.62), (hx, hy, G.CURB_H + 0.74), 0.12, 0.05, W["hydrant"], "hydrant",
                     parent))
    for a in (0.0, math.pi / 2, math.pi):
        out.append(_tube(f"Hydrant nozzle {a:.1f}", (hx, hy, G.CURB_H + 0.42),
                         (hx + 0.2 * math.cos(a), hy + 0.2 * math.sin(a), G.CURB_H + 0.42), 0.045, 0.045, W["hydrant"], "hydrant",
                         parent, sides=12))
    for sx, sy in SIDES:
        gx, gy = sx * (hw - 0.30), sy * (hw + R_ + 3.0)
        out.append(_box(f"Drain {sx}{sy}", (gx - 0.28, gy - 0.48, 0.0), (gx + 0.28, gy + 0.48, 0.006), W["iron"], "road", parent))
    for (mx, my) in ((-2.6, 3.1), (4.2, -1.2)):
        V, F = WW.cyl_mesh((mx, my, 0.0), 0.32, 0.32, 0.005, 32)
        out.append(WW.quads_obj(f"Manhole {mx}", V, F, [W["iron"]], "road", parent))
    return out


# ------------------------------------------------------------------------------------------------ behind the corners

def buildings(W, parent=None) -> list:
    """A one-storey retail block on the north-west corner (stucco, a storefront of dark glass, a parapet with a coping, roof units)
    behind its lot, and a two-storey brick office on the north-east one, both set back past the lawns."""
    out = []
    # north-west: the lot (asphalt) and the block behind it
    x0, x1, y0, y1 = -62.0, -24.0, 26.0, 70.0
    out.append(WW.rects_obj("NW lot", [(x0 - 4, x1 + 8, y0 - 12, y0 + 2)], G.CURB_H + 0.004, [W["lot"]], "building", parent))
    out.append(_box("NW retail", (x0, y0, G.CURB_H), (x1, y1, G.CURB_H + 5.6), W["stucco"], "building", parent))
    out.append(_box("NW parapet coping", (x0 - 0.15, y0 - 0.15, G.CURB_H + 5.6), (x1 + 0.15, y1 + 0.15, G.CURB_H + 5.75), W["trim"],
                    "building", parent))
    out.append(_box("NW storefront", (x0 + 3.0, y0 - 0.06, G.CURB_H + 0.3), (x1 - 3.0, y0 + 0.02, G.CURB_H + 3.4), W["shop_glass"],
                    "building", parent))
    out.append(_box("NW canopy", (x0 + 2.0, y0 - 2.2, G.CURB_H + 3.6), (x1 - 2.0, y0, G.CURB_H + 3.9), W["trim"], "building", parent))
    for k in range(3):
        cx = x0 + 8 + k * 11
        out.append(_box(f"NW roof unit {k}", (cx, y0 + 12, G.CURB_H + 5.6), (cx + 2.4, y0 + 15.5, G.CURB_H + 7.0), W["galv"], "building",
                        parent))
    # north-east: a brick office, two storeys, its windows in bands
    x0, x1, y0, y1 = 26.0, 52.0, 24.0, 46.0
    out.append(_box("NE office", (x0, y0, G.CURB_H), (x1, y1, G.CURB_H + 8.2), W["brick"], "building", parent))
    for zb in ((1.0, 2.9), (4.6, 6.6)):
        out.append(_box(f"NE windows {zb[0]}", (x0 + 1.0, y0 - 0.04, G.CURB_H + zb[0]), (x1 - 1.0, y0 + 0.02, G.CURB_H + zb[1]),
                        W["shop_glass"], "building", parent))
        out.append(_box(f"NE windows W {zb[0]}", (x0 - 0.04, y0 + 1.0, G.CURB_H + zb[0]), (x0 + 0.02, y1 - 1.0, G.CURB_H + zb[1]),
                        W["shop_glass"], "building", parent))
    out.append(_box("NE coping", (x0 - 0.12, y0 - 0.12, G.CURB_H + 8.2), (x1 + 0.12, y1 + 0.12, G.CURB_H + 8.4), W["trim"], "building",
                    parent))
    # (no hedges along the south lawns: a smooth box read as a green pipe lying on the grass in every high shot)
    return out


TREE_H = {"tree_small_02": (6.5, 8.5), "island_tree_01": (10.0, 14.0), "island_tree_02": (9.0, 12.0)}


def _blocks_a_shot(x: float, y: float, h: float, cams) -> bool:
    """Whether a tree (trunk at x, y; height h) would stand in any of these shots between the camera and what it looks at: its
    crown (a ball of 0.36 h round 0.62 h up) or its trunk anywhere in the picture (with a margin), nearer than the camera's
    target. cams: dicts with loc, target, lens (a 9:16 picture: the 36 mm sensor across its height)."""
    balls = ((np.array((x, y, G.CURB_H + 0.62 * h)), 0.36 * h + 0.4), (np.array((x, y, G.CURB_H + 0.22 * h)), 0.5),
             (np.array((x, y, G.CURB_H + 0.05 * h)), 0.5))
    for c in cams:
        o = np.asarray(c["loc"], float)
        f = np.asarray(c["target"], float) - o
        dist = float(np.linalg.norm(f))
        f /= dist
        r = np.cross(f, (0.0, 0.0, 1.0))
        if np.linalg.norm(r) < 1e-6:
            r = np.array((1.0, 0.0, 0.0))
        r /= np.linalg.norm(r)
        u = np.cross(r, f)
        tv = 18.0 / c["lens"]
        th = tv * 9.0 / 16.0
        for b, R_ in balls:
            d = b - o
            if np.linalg.norm(d) < R_ + 0.5:
                return True
            z = float(d @ f)
            if z <= 0.0 or z - R_ > dist:
                continue
            if abs(float(d @ r)) < z * th * 1.08 + R_ and abs(float(d @ u)) < z * tv * 1.08 + R_:
                return True
    return False


def street_trees(parent=None, seed=11, clear=()) -> list:
    """Street trees in the parkways (none near the returns, none where the rig's trailer climbs the south-east curb) and a few
    bigger trees on the lawns behind; none that would stand in a shot (clear: the film's cameras, see _blocks_a_shot). The
    random draws run the same with or without the clearing, so the trees left are the same trees."""
    srcs = {k: WW._tree_source(k) for k in ("island_tree_01", "island_tree_02", "tree_small_02")}
    rng = np.random.default_rng(seed)
    spots = []
    mid = CURB_TOP + G.PARKWAY / 2
    for sx, sy in SIDES:
        for d in np.arange(G.HW + G.CURB_R + 8.0, 120.0, TREE_SPACING):
            spots.append((sx * (G.HW + mid), sy * d, "tree_small_02"))
            spots.append((sx * d, sy * (G.HW + mid), "tree_small_02"))
    for _ in range(26):
        x, y = rng.uniform(-110, 110), rng.uniform(-110, 110)
        if abs(x) < G.HW + 12 or abs(y) < G.HW + 12:
            continue
        if -64 < x < -20 and 12 < y < 74:
            continue
        if 22 < x < 56 and 20 < y < 50:
            continue
        spots.append((x, y, "island_tree_01" if rng.random() < 0.6 else "island_tree_02"))
    out = []
    cleared = 0
    for i, (x, y, kind) in enumerate(spots):
        col, h = srcs[kind]
        lo, hi = TREE_H[kind]
        hm = rng.uniform(lo, hi)
        s = hm / h
        yaw, sz = rng.uniform(0, 2 * math.pi), rng.uniform(0.9, 1.1)
        if clear and _blocks_a_shot(x, y, hm * sz, clear):
            cleared += 1
            continue
        e = bpy.data.objects.new(f"Tree {i}", None)
        bpy.context.collection.objects.link(e)
        e.instance_type = "COLLECTION"
        e.instance_collection = col
        e.parent = parent
        e.matrix_basis = (Matrix.Translation((x, y, G.CURB_H)) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Diagonal((s, s, s * sz, 1.0)))
        e["part"] = "tree"
        out.append(e)
    print(f"TURN_TREES kept {len(out)} cleared {cleared}", flush=True)
    return out


def build(trees: bool = True, clear=()) -> dict:
    """The whole intersection under one empty; returns its parts by group and the materials."""
    W = materials()
    root = S.empty("Intersection")
    out = {"W": W, "root": root}
    out["streets"] = streets(W, root)
    out.update(blocks(W, root))
    out["paint"] = paint(W, root)
    out["hardware"] = hardware(W, root)
    out["buildings"] = buildings(W, root)
    out["trees"] = street_trees(root, clear=clear) if trees else []
    signal_phase(W, True)
    return out
