"""EP.65 mechanism set (Blender): the parking gear, the pawl, the park rod with its spring-loaded cone, the guide, inside a cut-away
transmission case, in a dark studio. Real sizes (pawl_geom); the drawn tooth, notches, heel and cone are the sim's outlines
(pawl_sim), so what the sim keeps clear stays clear on screen.

Frame (the set's root, at ORIGIN): x along the gear's axis (the camera's side is +x, where the case's cover has its window), y = u
and z = v of pawl_geom. Nodes: "Gear spin" (turns about x by beta), "Pawl swing" (about the pin by alpha), "Cone slide" (the cone
along y: its tip's u), "Rod slide" (the rod along y: the commanded u), the rod's spring rebuilt to its length every frame.

The cone rides on the rod: the rod's spring (between the cone's back and the rod's collar) pushes it in; when a raised pawl stops
the cone, the rod goes on through the cone's bore and the spring takes up the difference (pawl_sim.mechanism's tip vs rod_cmd).

Parts: gear, pawl, pin, cone, rod, spring, case (the guide cast with it), seal, backdrop, graphic (the force arrow). Materials glow where the load goes
(a value node "Load" in the gear's and the pawl's materials)."""
from __future__ import annotations

import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from benchmarks.brake_vanes import vane_set as VS
from benchmarks.doorhandle import door_real as R
from benchmarks.parking_pawl import pawl_geom as g
from benchmarks.trailer_sway import sway_set as SS
from benchmarks.wheel_off import rig as RG
from benchmarks.wheel_off import wheel_set as S
from benchmarks.wheel_off import wheel_world as WW

_n, _l, _m = S._n, S._l, SS._m

ORIGIN = Vector((0.0, 0.0, -60.0))               # under the street's land (the outdoor objects are hidden on studio frames)
GEAR_X = (-g.FACE / 2, g.FACE / 2)
PAWL_X = (-g.PAWL_T / 2, g.PAWL_T / 2)
BOSS_R = 0.0105                                  # the pawl's boss round the pin
DRIVE = {"teeth": 36, "r_tip": 0.085, "r_root": 0.0772, "x": (-0.026, -0.015), "twist": math.radians(8.0)}
CASE_U, CASE_V = (-0.118, 0.160), (-0.112, 0.128)
CASE_R_TOP, CASE_R_LOW, CASE_T = 0.034, 0.070, 0.006
CASE_X0 = g.CASE_BACK - 0.006                    # the back plate's outer face
COVER_X = (0.022, 0.032)                         # the front cover (its window cut away: 10 mm of orange cut face)
WINDOW_U, WINDOW_V, WINDOW_R = (-0.106, 0.148), (-0.078, 0.116), 0.012
# the cone and the rod (u measured from the cone's tip / from the rod's commanded position)
SLEEVE_L, SLEEVE_R = 0.015, 0.0058               # the cone's sleeve behind its body (the spring's guide)
CONE_LEN = g.CONE_L + g.CONE_BODY + SLEEVE_L
ROD_IN, ROD_OUT = 0.040, 0.240                   # the rod's ends behind its commanded u (its left end inside the cone's bore)
SPRING_L0, SPRING_R, SPRING_WIRE, SPRING_COILS = 0.052, 0.0072, 0.0006, 8
COLLAR = (g.CONE_L + g.CONE_BODY + SPRING_L0, 0.005, 0.0085)    # the rod's collar: its offset, width, radius
TS = {"x": (-0.0152, -0.0072), "r": 0.0076, "wire": 0.0007, "coils": 4.5}     # the pawl's torsion spring (behind it)
SPRING_PIN = (-0.042, 0.0575, 0.0015)            # the pin on the pawl's back the torsion spring's leg lifts (u, v, r)


# ------------------------------------------------------------------------------------------------ materials

def _radius_x(mt):
    xyz = WW._sep(mt, R._obj_coords(mt))
    return _m(mt, "SQRT", _m(mt, "ADD", _m(mt, "MULTIPLY", xyz[1], xyz[1]), _m(mt, "MULTIPLY", xyz[2], xyz[2]))), xyz


def machined(name, colour=(0.56, 0.56, 0.58), rough=0.22, rings=2600.0):
    """Machined steel: fine turning rings round the x axis on the faces, a fine grain, a little oil."""
    mt = R.pbr(name, colour, rough, 1.0)
    b = R.bsdf(mt)
    rad, _xyz = _radius_x(mt)
    ring = _m(mt, "SINE", _m(mt, "MULTIPLY", rad, rings * 2 * math.pi))
    nz = WW._noise(mt, R._obj_coords(mt), 700.0, 6.0, 0.6)
    oil = WW._ramp(mt, WW._noise(mt, R._obj_coords(mt), 40.0, 3.0, 0.5), 0.5, 0.75)
    r = _m(mt, "ADD", rough, _m(mt, "ADD", _m(mt, "MULTIPLY", ring, 0.03), _m(mt, "MULTIPLY", _m(mt, "SUBTRACT", nz, 0.5), 0.05)))
    _l(mt, _m(mt, "SUBTRACT", r, _m(mt, "MULTIPLY", oil, 0.05)), b.inputs["Roughness"])
    _l(mt, WW._bump(mt, _m(mt, "ADD", _m(mt, "MULTIPLY", ring, 0.25), _m(mt, "MULTIPLY", nz, 0.3)), 0.03, 0.00003), b.inputs["Normal"])
    return mt


def _load_glow(mt, mask, colour=(1.0, 0.30, 0.05), peak=1.0):
    """The material glows (colour) where mask is 1, by a value node named "Load" (0..1). The peak is low enough that the tooth's
    faces and edges still read through the glow in the close shots (at 2.6 they washed out to a flat orange block)."""
    b = R.bsdf(mt)
    v = _n(mt, "ShaderNodeValue")
    v.name = "Load"
    v.outputs[0].default_value = 0.0
    b.inputs["Emission Color"].default_value = (*colour, 1)
    _l(mt, _m(mt, "MULTIPLY", _m(mt, "MULTIPLY", mask, v.outputs[0]), peak), b.inputs["Emission Strength"])


def set_load(mt, f: float) -> None:
    mt.node_tree.nodes["Load"].outputs[0].default_value = f


def materials() -> dict:
    M = {}
    M["gear"] = machined("Parking gear steel", (0.60, 0.60, 0.62), 0.20)
    _rad, xyz = _radius_x(M["gear"])
    # (the gear's top notch at beta = 0: its walls and floor, where the pawl's tooth bears)
    mask = _m(M["gear"], "MULTIPLY", WW._ramp(M["gear"], xyz[2], 0.039, 0.046),
              _m(M["gear"], "SUBTRACT", 1.0, WW._ramp(M["gear"], _m(M["gear"], "ABSOLUTE", xyz[1]), 0.0058, 0.0105)))
    _load_glow(M["gear"], mask)
    M["drive"] = machined("Drive gear steel", (0.40, 0.40, 0.42), 0.30, rings=1800.0)
    M["pawl"] = R.pbr("Pawl forged steel", (0.085, 0.088, 0.095), 0.38, 1.0)
    R.micro(M["pawl"], scale=900.0, bump=0.05, rough_var=0.2, smudge=0.15)
    xyz = WW._sep(M["pawl"], R._obj_coords(M["pawl"]))
    tooth = _m(M["pawl"], "MULTIPLY", _m(M["pawl"], "SUBTRACT", 1.0, WW._ramp(M["pawl"], xyz[2], 0.0585, 0.0640)),
               _m(M["pawl"], "SUBTRACT", 1.0, WW._ramp(M["pawl"], _m(M["pawl"], "ABSOLUTE", xyz[1]), 0.004, 0.010)))
    _load_glow(M["pawl"], tooth)
    M["rod"] = R.pbr("Park rod steel", (0.82, 0.82, 0.84), 0.12, 1.0)
    R.micro(M["rod"], scale=1500.0, bump=0.01, rough_var=0.3, smudge=0.3)
    M["cone"] = machined("Park cone steel", (0.70, 0.70, 0.72), 0.16, rings=3000.0)
    M["spring"] = R.pbr("Spring steel", (0.045, 0.05, 0.06), 0.3, 1.0)
    M["pin"] = R.pbr("Pin steel", (0.5, 0.5, 0.52), 0.25, 1.0)
    M["case"] = R.pbr("Transmission case aluminium", (0.24, 0.245, 0.25), 0.55, 1.0)
    R.micro(M["case"], scale=600.0, bump=0.22, rough_var=0.2, smudge=0.3)
    M["cut"] = R.pbr("Cut face paint", (0.80, 0.13, 0.025), 0.42, 0.0, Coat_Weight=0.4, Coat_Roughness=0.2)
    M["bolt"] = R.pbr("Case bolt zinc", (0.55, 0.55, 0.5), 0.32, 1.0)
    M["seal"] = R.pbr("Seal rubber", (0.02, 0.02, 0.022), 0.55, 0.0)
    M["backdrop"] = R.pbr("Mechanism backdrop", (0.010, 0.011, 0.013), 0.85, 0.0)
    M["arrow"] = VS.emitter("Force arrow", (1.0, 0.42, 0.06), 9.0)
    return M


# ------------------------------------------------------------------------------------------------ outlines (u, v)

def _uv(r, psi):
    return (-r * math.sin(psi), r * math.cos(psi))


def gear_outline() -> list:
    """The parking gear's outline at beta = 0, counter-clockwise (psi rising: from +v towards -u). Each notch (centred on
    psi = k PITCH) as pawl_sim.gear_solid has it: straight walls at across = gap_half(along), a flat floor at along = R_ROOT; its
    mouth chamfered TIP_CHAMFER; the tips' lands on R_TIP."""
    def wall_top() -> float:
        lo, hi = g.R_ROOT, g.R_TIP
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            if math.hypot(mid, g.gap_half(mid)) < g.R_TIP - g.TIP_CHAMFER:
                lo = mid
            else:
                hi = mid
        return lo
    a_top = wall_top()
    pts = []
    for k in range(g.TEETH):
        c = k * g.PITCH
        walls = np.linspace(a_top, g.R_ROOT, 6)
        for side in (-1, 1):
            seq = walls if side < 0 else walls[::-1]
            if side > 0:                                                 # the floor (flat) between the walls
                for w in np.linspace(-g.GAP_HALF_ROOT, g.GAP_HALF_ROOT, 5)[1:-1]:
                    pts.append(_uv(math.hypot(g.R_ROOT, w), c + math.atan2(w, g.R_ROOT)))
            for along in seq:
                w = g.gap_half(along)
                pts.append(_uv(math.hypot(along, w), c + side * math.atan2(w, along)))
        # the chamfer up to the land, the land to the next notch's chamfer
        w = g.gap_half(a_top)
        a0 = c + math.atan2(w, a_top) + g.TIP_CHAMFER / g.R_TIP
        a1 = c + g.PITCH - math.atan2(w, a_top) - g.TIP_CHAMFER / g.R_TIP
        for a in np.linspace(a0, a1, 9):
            pts.append(_uv(g.R_TIP, a))
        # (the next notch's low-psi wall starts at its chamfer's foot: the loop goes on)
    # rotate the list so it starts on a land (cosmetic) and drop exact repeats
    out = []
    for p in pts:
        if not out or math.dist(out[-1], p) > 1e-7:
            out.append(p)
    return out


def drive_outline(phase=0.0) -> list:
    """A plain 36-tooth spur outline (trapezoid teeth) for the drive gear beside the parking gear."""
    n, rt, rr = DRIVE["teeth"], DRIVE["r_tip"], DRIVE["r_root"]
    p = 2 * math.pi / n
    pts = []
    for k in range(n):
        c = phase + k * p
        for a, r in ((-0.5 * p, rr), (-0.30 * p, rr), (-0.16 * p, rt), (0.16 * p, rt), (0.30 * p, rr)):
            pts.append(_uv(r, c + a))
    return pts


def pawl_outline() -> list:
    """The pawl at alpha = 0, counter-clockwise: the boss round the pin, the arm's underside, the tooth (pawl_sim.TOOTH, its sides
    met by 0.8 mm fillets), the tail's end, the heel (where the cone bears) with its ramp, the arm's top back to the boss."""
    from benchmarks.parking_pawl import pawl_sim as ps
    pu, pv = g.PIVOT
    v0, v1 = g.LEVER_V
    h = g.TOOTH_HALF
    dv = v1 - pv                                     # the arm's half thickness about the pin's height
    du = math.sqrt(BOSS_R ** 2 - dv ** 2)
    pts = []
    a0 = math.atan2(dv, du)
    for a in np.linspace(a0, 2 * math.pi - a0, 22):                # the boss, round the left
        pts.append((pu + BOSS_R * math.cos(a), pv + BOSS_R * math.sin(a)))
    fr = 0.0008
    pts.append((-h - fr, v0))
    for a in np.linspace(math.pi / 2, 0.0, 4)[1:-1]:               # the fillet into the tooth's left side
        pts.append((-h - fr + fr * math.cos(a), v0 - fr + fr * math.sin(a)))
    tooth = [tuple(p) for p in ps.TOOTH[1:-1]]                    # (its tip and sides, without the points inside the arm)
    pts.append((-h, v0 - fr))
    pts += tooth
    pts.append((h, v0 - fr))
    for a in np.linspace(math.pi, math.pi / 2, 4)[1:-1]:
        pts.append((h + fr + fr * math.cos(a), v0 - fr + fr * math.sin(a)))
    pts.append((h + fr, v0))
    rc, ue = 0.002, g.HEEL_U[1]
    for a in np.linspace(-math.pi / 2, 0.0, 5):                    # the tail's corners
        pts.append((ue - rc + rc * math.cos(a), v0 + rc + rc * math.sin(a)))
    for a in np.linspace(0.0, math.pi / 2, 5):
        pts.append((ue - rc + rc * math.cos(a), g.HEEL_TOP - rc + rc * math.sin(a)))
    pts.append((g.HEEL_U[0], g.HEEL_TOP))
    pts.append((g.HEEL_U[0] - 0.006, v1))                         # the ramp down from the heel
    out = []
    for p in pts:
        if not out or math.dist(out[-1], p) > 1e-7:
            out.append((float(p[0]), float(p[1])))
    return out


def rounded_rect(u0, u1, v0, v1, r_top, r_low, n=10) -> list:
    pts = []
    for cu, cv, a0, r in ((u1 - r_low, v0 + r_low, -90.0, r_low), (u1 - r_top, v1 - r_top, 0.0, r_top),
                          (u0 + r_top, v1 - r_top, 90.0, r_top), (u0 + r_low, v0 + r_low, 180.0, r_low)):
        for k in range(n + 1):
            a = math.radians(a0 + 90.0 * k / n)
            pts.append((cu + r * math.cos(a), cv + r * math.sin(a)))
    return pts


# ------------------------------------------------------------------------------------------------ meshes

def slab(name, outline, x0, x1, mats, part, parent=None, side_mat=0, cap_mat=0, sharp=35.0, twist=0.0, slices=1):
    """A closed (u, v) outline extruded along x (as y, z), optionally twisted about x by `twist` over its length (a helical gear)."""
    P = np.asarray(outline, float)
    m = len(P)
    V = []
    for i in range(slices + 1):
        t = i / slices
        x = x0 + (x1 - x0) * t
        a = twist * (t - 0.5)
        ca, sa = math.cos(a), math.sin(a)
        for u, v in P:
            V.append((x, u * ca - v * sa, u * sa + v * ca))
    F, FM = [], []
    for i in range(slices):
        for j in range(m):
            F.append((i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j))
            FM.append(side_mat)
    F.append(tuple(range(m))[::-1])
    FM.append(cap_mat)
    F.append(tuple(slices * m + j for j in range(m)))
    FM.append(cap_mat)
    return VS.mesh_obj(name, V, F, mats, FM, parent=parent, part=part, sharp=sharp)


def bevel(o, width=0.0003, angle=40.0, segments=2):
    md = o.modifiers.new("Edges", "BEVEL")
    md.width, md.segments = width, segments
    md.limit_method = "ANGLE"
    md.angle_limit = math.radians(angle)
    md.use_clamp_overlap = True
    return md


def lathe_x(name, prof, mats, parent, part, at_u=0.0, at_v=0.0, n=96, seg_mat=None):
    """A solid of revolution about an axis along +y (u) through (x = 0, v = at_v), its profile (rho, s) with s along +u from
    at_u."""
    o = VS.lathe(name, prof, mats, seg_mat=seg_mat, n=n, parent=parent, part=part)
    o.matrix_basis = Matrix.Translation((0.0, at_u, at_v)) @ Matrix.Rotation(-math.pi / 2, 4, "X")
    return o


def helix_tube(length, r, wire, coils, n_per=20, sides=8, ends=0.6):
    """A coil spring along +u from 0 to length: `coils` turns of a wire of radius `wire` on radius r, its ends closed flat (the last
    `ends` turn at the wire's pitch). Returns (V, F) with a fixed topology for any length."""
    N = int(coils * n_per) + 1
    t = np.linspace(0.0, 2 * math.pi * coils, N)
    pitch_end = 2.05 * wire / (2 * math.pi)                         # (per radian: the closed ends' turns lie wire on wire)
    te = 2 * math.pi * ends
    body = 2 * math.pi * coils - 2 * te
    body_len = max(length - 2 * pitch_end * te - 2 * wire, 0.0)
    s = np.where(t < te, pitch_end * t,
                 np.where(t > te + body, pitch_end * te + body_len + pitch_end * (t - te - body),
                          pitch_end * te + body_len * (t - te) / max(body, 1e-9))) + wire
    C = np.stack([r * np.sin(t), s, r * np.cos(t)], 1)
    V = []
    for i in range(N):
        radial = np.array([math.sin(t[i]), 0.0, math.cos(t[i])])
        for k in range(sides):
            a = 2 * math.pi * k / sides
            V.append(C[i] + wire * (math.cos(a) * radial + math.sin(a) * np.array([0.0, 1.0, 0.0])))
    F = []
    for i in range(N - 1):
        for k in range(sides):
            a, b = i * sides + k, i * sides + (k + 1) % sides
            F.append((a, b, b + sides, a + sides))
    F.append(tuple(range(sides))[::-1])
    F.append(tuple((N - 1) * sides + k for k in range(sides)))
    return np.array(V), F


def set_spring(o, length: float) -> None:
    V, _F = helix_tube(length, SPRING_R, SPRING_WIRE, SPRING_COILS)
    o.data.vertices.foreach_set("co", V.astype(np.float32).ravel())
    o.data.update()


# ------------------------------------------------------------------------------------------------ the set

def gear(M, parent) -> dict:
    node = VS.empty("Gear spin", parent=parent)
    parts = []
    o = slab("Parking gear", gear_outline(), GEAR_X[0], GEAR_X[1], [M["gear"]], "gear", node, sharp=30.0)
    bevel(o, 0.00025)
    parts.append(o)
    # the hub, the shaft, the nut and its washer in front (+x), the shaft into the case's bearing behind
    parts.append(RG.cyls("Parking gear hub", [((GEAR_X[1] + 0.002, 0.0, 0.0), (1, 0, 0), g.HUB_R, 0.004)], M["gear"], "gear", node,
                         seg=72, r_bevel=0.0006))
    # (from 0.4 mm off the bearing's face to past the nut; RG.cyls's rounded ends stand r_bevel proud of the length asked for)
    x0, x1 = g.CASE_BACK + 0.0025 + 0.0004 + 0.0004 + 0.0008, GEAR_X[1] + 0.0155
    parts.append(RG.cyls("Output shaft", [(((x0 + x1) / 2, 0.0, 0.0), (1, 0, 0), g.SHAFT_R, x1 - x0)], M["pin"], "gear", node, seg=64,
                         r_bevel=0.0008))
    hexo = [(0.0208 * math.cos(math.radians(30 + 60 * k)), 0.0208 * math.sin(math.radians(30 + 60 * k))) for k in range(6)]
    nut = slab("Shaft nut", hexo, GEAR_X[1] + 0.004, GEAR_X[1] + 0.013, [M["bolt"]], "gear", node, sharp=30.0)
    bevel(nut, 0.0008, 30.0, 2)
    parts.append(nut)
    drv = slab("Drive gear", drive_outline(), DRIVE["x"][0], DRIVE["x"][1], [M["drive"]], "gear", node, twist=DRIVE["twist"],
               slices=4, sharp=30.0)
    bevel(drv, 0.0003)
    parts.append(drv)
    w0, w1 = DRIVE["x"][0] + 0.0004, DRIVE["x"][1] + 0.0010             # (its rounded back face 0.7 mm off the bearing's)
    parts.append(RG.cyls("Drive gear web", [(((w0 + w1) / 2, 0.0, 0.0), (1, 0, 0), 0.05, w1 - w0)], M["drive"], "gear", node,
                         seg=72, r_bevel=0.0008))
    return {"node": node, "parts": parts}


def pawl(M, parent) -> dict:
    pu, pv = g.PIVOT
    node = VS.empty("Pawl swing", parent=parent)
    o = slab("Pawl", pawl_outline(), PAWL_X[0], PAWL_X[1], [M["pawl"]], "pawl", node, sharp=30.0)
    hole = RG.cyls("Pawl bore cutter", [((0.0, pu, pv), (1, 0, 0), g.PIN_R + 0.00025, 0.05)], M["pin"], "cutter", node, seg=48)
    RG.boolean_cut(o, [hole])
    bevel(o, 0.0003)
    sp = RG.cyls("Pawl spring pin", [((PAWL_X[0] - 0.0018, SPRING_PIN[0], SPRING_PIN[1]), (1, 0, 0), SPRING_PIN[2], 0.0040)],
                 M["pin"], "pawl", node, seg=20)
    # the torsion spring round the pin, behind the pawl (it turns with the pawl: its moving leg lifts the spring pin)
    V, F = helix_tube(TS["x"][1] - TS["x"][0], TS["r"], TS["wire"], TS["coils"], n_per=24, sides=8, ends=0.0)
    V = V[:, [1, 0, 2]]                                                 # (its axis along x)
    V = V + np.array([TS["x"][0], pu, pv])
    coil = VS.mesh_obj("Pawl torsion spring", V, F, [M["spring"]], parent=node, part="spring", sharp=80.0)
    lx = TS["x"][1] - 0.0003
    lv = SPRING_PIN[1] - SPRING_PIN[2] - TS["wire"] - 0.0002          # (its top 0.2 mm under the spring pin)
    leg = VS.tube("Torsion spring leg", [(lx, pu, pv - TS["r"]), (lx, pu + 0.010, lv + 0.0002), (lx, SPRING_PIN[0] + 0.004, lv)],
                  TS["wire"], [M["spring"]], parent=node, part="spring", sides=8)
    return {"node": node, "parts": [o, sp, coil, leg], "pawl": o}


def cone_and_rod(M, parent) -> dict:
    cnode = VS.empty("Cone slide", parent=parent)
    rnode = VS.empty("Rod slide", parent=parent)
    r0, r1, L, B = g.CONE_R0, g.CONE_R1, g.CONE_L, g.CONE_BODY
    prof = [(0.0, 0.0), (r0 - 0.0004, 0.0), (r0, 0.0004), (r1, L), (r1, L + B - 0.0008), (r1 - 0.0008, L + B),
            (SLEEVE_R, L + B), (SLEEVE_R, CONE_LEN - 0.0004), (SLEEVE_R - 0.0004, CONE_LEN), (0.0, CONE_LEN)]
    cone = lathe_x("Park cone", prof, [M["cone"]], cnode, "cone", 0.0, g.ROD_V, n=96)
    # the rod: from inside the cone's bore (ROD_IN behind its commanded u) out through the case's wall; its collar; a clevis
    rod = RG.cyls("Park rod", [((0.0, (ROD_IN + ROD_OUT) / 2, g.ROD_V), (0, 1, 0), g.ROD_R, ROD_OUT - ROD_IN)], M["rod"], "rod", rnode,
                  seg=40, r_bevel=0.0004)
    col = RG.cyls("Rod collar", [((0.0, COLLAR[0] + COLLAR[1] / 2, g.ROD_V), (0, 1, 0), COLLAR[2], COLLAR[1])], M["pin"], "rod",
                  rnode, seg=48, r_bevel=0.0005)
    clev = RG.boxes("Rod clevis", [((-0.006, ROD_OUT - 0.002, g.ROD_V - 0.006), (0.006, ROD_OUT + 0.022, g.ROD_V + 0.006))],
                    M["drive"], "rod", rnode, r=0.0015)
    V, F = helix_tube(SPRING_L0, SPRING_R, SPRING_WIRE, SPRING_COILS)
    spring = VS.mesh_obj("Rod spring", V, F, [M["spring"]], parent=parent, part="spring", sharp=80.0)
    return {"cone_node": cnode, "rod_node": rnode, "cone": cone, "rod": [rod, col, clev], "spring": spring}


def case(M, parent) -> dict:
    """The case: its back plate and walls (one casting), the front cover with its window cut away (orange cut faces), the cover's
    bolts, the bearing round the shaft, the pin and its boss, the guide over the cone, the stop post for the torsion spring."""
    O = rounded_rect(CASE_U[0], CASE_U[1], CASE_V[0], CASE_V[1], CASE_R_TOP, CASE_R_LOW)
    t = CASE_T
    I = rounded_rect(CASE_U[0] + t, CASE_U[1] - t, CASE_V[0] + t, CASE_V[1] - t, CASE_R_TOP - t, CASE_R_LOW - t)
    m = len(O)
    V = [(CASE_X0, u, v) for u, v in O] + [(COVER_X[0], u, v) for u, v in O] + [(COVER_X[0], u, v) for u, v in I] + \
        [(g.CASE_BACK, u, v) for u, v in I]
    F, FM = [], []
    for j in range(m):
        k = (j + 1) % m
        F += [(j, k, m + k, m + j), (m + j, m + k, 2 * m + k, 2 * m + j), (2 * m + j, 2 * m + k, 3 * m + k, 3 * m + j)]
        FM += [0, 0, 0]
    F.append(tuple(range(m))[::-1])
    FM.append(0)
    F.append(tuple(3 * m + j for j in range(m)))
    FM.append(0)
    body = VS.mesh_obj("Transmission case", V, F, [M["case"], M["cut"]], FM, parent=parent, part="case", sharp=30.0)
    hole = RG.cyls("Rod hole cutter", [((0.0, CASE_U[1] - t / 2, g.ROD_V), (0, 1, 0), g.ROD_R + 0.0012, 0.03)], M["seal"], "cutter",
                   parent, seg=40)
    RG.boolean_cut(body, [hole])
    cover = slab("Case cover", O, COVER_X[0], COVER_X[1], [M["case"], M["cut"]], "case", parent, sharp=30.0)
    win = rounded_rect(WINDOW_U[0], WINDOW_U[1], WINDOW_V[0], WINDOW_V[1], WINDOW_R, WINDOW_R, n=6)
    cutter = slab("Window cutter", win, COVER_X[0] - 0.004, COVER_X[1] + 0.004, [M["cut"]], "cutter", parent)
    RG.boolean_cut(cover, [cutter])
    parts = [body, cover]
    bolts = []
    for u, v in ((-0.100, -0.095), (0.035, -0.097), (0.143, -0.095), (0.145, 0.040), (0.143, 0.115), (0.020, 0.121),
                 (-0.104, 0.115), (-0.110, 0.010)):
        hexo = [(u + 0.0055 * math.cos(math.radians(60 * k)), v + 0.0055 * math.sin(math.radians(60 * k))) for k in range(6)]
        bolts.append(slab("Cover bolt", hexo, COVER_X[1], COVER_X[1] + 0.004, [M["bolt"]], "case", parent, sharp=30.0))
    parts += bolts
    parts.append(RG.cyls("Shaft bearing", [((g.CASE_BACK + 0.00125, 0.0, 0.0), (1, 0, 0), 0.030, 0.0025)], M["pin"], "case", parent,
                         seg=64, r_bevel=0.0004))
    pu, pv = g.PIVOT
    parts.append(RG.cyls("Pin boss", [((g.CASE_BACK + 0.0067, pu, pv), (1, 0, 0), 0.0105, 0.0134)], M["case"], "case", parent,
                         seg=48, r_bevel=0.0006))
    pin_len = PAWL_X[1] + 0.0028 - g.CASE_BACK
    pin = RG.cyls("Pawl pin", [((g.CASE_BACK + pin_len / 2, pu, pv), (1, 0, 0), g.PIN_R, pin_len)], M["pin"], "pin", parent, seg=40,
                  r_bevel=0.0003)
    clip = RG.cyls("Pin clip", [((PAWL_X[1] + 0.0012, pu, pv), (1, 0, 0), 0.0085, 0.0009)], M["spring"], "pin", parent, seg=40)
    gu0, gu1 = g.GUIDE_U
    guide = RG.boxes("Cone guide", [((g.CASE_BACK, gu0, g.GUIDE_V), (0.011, gu1, g.GUIDE_V + 0.011))], M["case"], "case", parent,
                     r=0.0012)                                         # (cast with the case)
    post = RG.cyls("Spring stop post", [((g.CASE_BACK + 0.007, pu - 0.019, pv + 0.016), (1, 0, 0), 0.002, 0.014)], M["pin"], "case",
                   parent, seg=16)
    fixed_leg = VS.tube("Torsion spring fixed leg", [(TS["x"][0] + 0.0004, pu - TS["r"], pv), (TS["x"][0] - 0.0015, pu - 0.015, pv + 0.012),
                                                     (g.CASE_BACK + 0.012, pu - 0.019 + 0.0028, pv + 0.016)],
                        TS["wire"], [M["spring"]], parent=parent, part="spring", sides=8)
    seal = RG.cyls("Rod seal", [((0.0, CASE_U[1] - t / 2, g.ROD_V), (0, 1, 0), g.ROD_R + 0.0009, t - 0.0004)], M["seal"], "seal",
                   parent, seg=32)
    return {"parts": parts + [pin, clip, guide, post, fixed_leg, seal], "body": body, "cover": cover, "guide": guide, "pin": pin}


def arrow(M, parent, length=0.05, width=0.007, head=0.016, head_w=0.016, depth=0.0015) -> bpy.types.Object:
    """A flat glowing arrow along +y in its own frame (its tail at 0), depth along x."""
    w, hw = width / 2, head_w / 2
    out = [(0.0, -w), (length - head, -w), (length - head, -hw), (length, 0.0), (length - head, hw), (length - head, w), (0.0, w)]
    o = slab("Force arrow", out, -depth / 2, depth / 2, [M["arrow"]], "graphic", parent, sharp=30.0)
    o.visible_shadow = False
    return o


def backdrop(M, parent):
    """A dark sweep behind and under the case (its curve 0.25 m under it)."""
    prof = [(1.5, -0.32)]
    for a in np.linspace(-math.pi / 2, -math.pi, 12)[1:]:
        prof.append((-0.35 + 0.25 * math.cos(a) + 0.25, -0.07 + 0.25 * math.sin(a)))
    prof += [(-0.35, 1.2)]
    secs = []
    for y in (-1.6, 1.6):
        secs.append([(x, y, z) for x, z in prof])
    V = [p for s in secs for p in s]
    n = len(prof)
    F = [(j, j + 1, n + j + 1, n + j) for j in range(n - 1)]
    o = VS.mesh_obj("Mechanism backdrop", V, F, [M["backdrop"]], parent=parent, part="backdrop", sharp=80.0)
    return o


def lamps(parent) -> dict:
    L = {}
    for name, loc, target, energy, size, colour in (
            ("Mech key", (0.55, 0.30, 0.42), (0.0, 0.01, 0.04), 8.0, 0.30, (1.0, 0.95, 0.88)),
            ("Mech fill", (0.60, -0.45, -0.05), (0.0, 0.0, 0.02), 2.5, 0.6, (0.80, 0.88, 1.0)),
            ("Mech rim", (0.05, 0.55, 0.45), (0.0, 0.02, 0.06), 6.0, 0.25, (1.0, 0.78, 0.55)),
            ("Mech top", (0.20, -0.05, 0.60), (0.0, 0.0, 0.05), 2.5, 0.4, (1.0, 0.97, 0.92)),
            ("Mech back glow", (-0.30, 0.10, 0.30), (-0.34, 0.10, 0.0), 1.2, 0.8, (0.55, 0.65, 0.85))):
        lt = bpy.data.lights.new(name, "AREA")
        lt.energy, lt.size, lt.color = energy, size, colour
        o = bpy.data.objects.new(name, lt)
        bpy.context.collection.objects.link(o)
        o.parent = parent
        o.location = loc
        o.rotation_mode = "QUATERNION"
        o.rotation_quaternion = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y")
        L[name] = o
    return L


def build(M=None) -> dict:
    M = M or materials()
    root = VS.empty("Mechanism", mb=Matrix.Translation(ORIGIN))
    X = {"root": root, "M": M}
    X["gear"] = gear(M, root)
    X["pawl"] = pawl(M, root)
    X.update(cone_and_rod(M, root))
    X["case"] = case(M, root)
    X["arrow_node"] = VS.empty("Force arrow node", parent=root)
    X["arrow"] = arrow(M, X["arrow_node"])
    X["backdrop"] = backdrop(M, root)
    X["lamps"] = lamps(root)
    return X


def pose(X, beta: float, alpha: float, tip: float, rod: float, load: float = 0.0) -> None:
    """The gear turned by beta (about +x), the pawl lifted alpha about its pin, the cone's tip at u = tip, the rod at u = rod, the
    rod's spring between the cone's back and the collar; the load's glow (0..1) on the top notch and the pawl's tooth."""
    pu, pv = g.PIVOT
    X["gear"]["node"].matrix_basis = Matrix.Rotation(beta, 4, "X")
    X["pawl"]["node"].matrix_basis = (Matrix.Translation((0.0, pu, pv)) @ Matrix.Rotation(alpha, 4, "X")
                                      @ Matrix.Translation((0.0, -pu, -pv)))
    X["cone_node"].matrix_basis = Matrix.Translation((0.0, tip, 0.0))
    X["rod_node"].matrix_basis = Matrix.Translation((0.0, rod, 0.0))
    back = tip + g.CONE_L + g.CONE_BODY
    collar = rod + COLLAR[0]
    set_spring(X["spring"], collar - back)
    X["spring"].matrix_basis = Matrix.Translation((0.0, back, g.ROD_V))
    set_load(X["M"]["gear"], load)
    set_load(X["M"]["pawl"], load)
