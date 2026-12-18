"""EP.68's trailer brake corners in detail (Blender): at each of the tandem's four corners a piggyback spring brake chamber
(non-pressure housing, diaphragm clamp ring, aluminium flange case, spring head with its dust cap), the bracket that holds it,
its pushrod and clevis, the slack adjuster, the camshaft in its bushing, the axle's brake flange, the spider and the dust shield (the
rig's plain cylinders are hidden). Every drum takes a deeper profile with a true inner wall (wheel_off's flare cut inside its braking
surface, which did not matter while the drum was empty). The hero corner (rear left, brake_geom.HERO_AXLE_Y, SIDE) also carries what is behind its dust shield and inside its
chamber, for the cutaway: the S-head and its rollers, the two shoes with their tables, webs and linings, their anchor pins and
return spring, the service diaphragm and its push plate and return spring, the spring piston with its adapter rod, the yellow power
spring, the air (blue, as bright as the chamber's pressure) and the shoes' contact (orange, as hard as they press).

Everything is built in the trailer's frame (the rig's: x right, y forward, z up) and parented to the trailer's root. The axle plane's
parts are drawn in (y, z) about the axle's centre; the chamber's on its own axis (forward along +y from the mounting face). The S-head
is two involute-like lobes half a turn apart, each rising from the throat its roller rests in; where the rollers run, the lobes are
carved from the rollers' own paths (out on their arcs about the anchor pins until the linings touch, then still), so as the cam turns
(counter-clockwise seen from the right, the slack arm swinging back) the solver in shoe_turn() finds each shoe's turn that keeps its
roller just clear of the lobe: the rollers never sink into the cam and the linings never reach the drum (0.4 mm short at most)."""
from __future__ import annotations

import functools
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from benchmarks.air_brake import brake_geom as bg
from benchmarks.brake_vanes import vane_set as VS
from benchmarks.doorhandle import door_real as R
from benchmarks.wheel_off import wheel_set as WS

R_AX = bg.R_LOADED
CAM = np.array(bg.CAM_C, float)                      # the cam's axis from the axle's, in (y, z)
RC = float(np.hypot(*CAM))                           # 0.1336
E_R = CAM / RC                                       # out from the axle through the cam
E_T = np.array([-E_R[1], E_R[0]])                    # counter-clockwise about the axle (the upper shoe's side of the cam)
ANCHOR = -CAM                                        # the anchor pins' middle: opposite the cam
PIN_OFF = 0.024                                      # each anchor pin from that middle, along the tangent
PIN_R = 0.0125                                       # 1 in anchor pins
R_ROLLER = 0.016
ROLLER_GAP = 0.0005                                  # a roller's least clearance to its lobe
R_CONTACT = 0.022                                    # the throats' radius (3 mm over the shaft): where the rollers rest
R_TIP = 0.042                                        # the lobes' tips (the S-head 84 mm across)
LOBE_RISE = math.radians(150.0)                      # each lobe rises this far round from its throat, then falls to the next
CARVE = 0.0001                                       # the lobes stand this far inside the rollers' paths (the solver's margin)
R_CAP = 0.008                                        # the lobes' rounded tips
D_CAM_MAX = bg.STROKE_MAX / bg.SLACK_ARM + 0.03      # the most the cam turns (a full chamber stroke), with a margin
LINING_GAP = 0.0004                                  # the lining short of the drum even when pressed
X_TABLE = bg.SHOE_X                                  # |x| of the shoes' tables
X_LINING = (bg.SHOE_X[0] + 0.004, bg.SHOE_X[1] - 0.004)
X_WEBS = ((0.7645, 0.7725), (0.8125, 0.8205))        # each shoe's two webs, about the table's middle; the S-head and rollers between
X_HEAD = (0.7755, 0.8095)                            # the S-head (the rollers ride on its full width)
X_ROLLER = (0.7735, 0.8115)
X_FLANGE = (0.630, 0.644)                            # the axle's brake flange (welded to the beam)
X_SHIELD = (0.644, 0.646)                            # the dust shield, bolted between the flange and the spider
X_SPIDER = (bg.SPIDER_X, bg.SPIDER_X + 0.014)
PIN_LEN = 0.168                                      # the anchor pins, from the spider's face out past the shoes' outer webs
R_BRAKE = 0.2095                     # the drum's braking surface (16.5 in): the linings' outer radius
DRUM_PROFILE = [(0.113, -0.014), (0.113, 0.0), (0.172, 0.0), (0.176, -0.004), (0.184, -0.016), (0.192, -0.034), (0.200, -0.050),
                (0.210, -0.066), (0.2185, -0.084), (0.2215, -0.094), (0.2215, -0.239), (0.2255, -0.243), (0.2305, -0.245),
                (0.2305, -0.267), (0.2285, -0.269), (0.2095, -0.269), (0.2095, -0.082), (0.2045, -0.072), (0.196, -0.062),
                (0.186, -0.054), (0.178, -0.048), (0.1745, -0.044), (0.1745, -0.014)]
# (r, u from the wheel end's mounting face, u < 0 inboard): the mounting flange on the hub flange's face, the wall round the hub
# flange's rim (2.5 mm clear) inside the inner wheel's dished disc (9-10 mm clear), the braking surface from |x| 0.696 to 0.883
R_TABLE = (bg.DRUM_R - bg.LINING_T - 0.0075, bg.DRUM_R - bg.LINING_T)
R_LINING = (bg.DRUM_R - bg.LINING_T, bg.DRUM_R - LINING_GAP)
W = 0.0085                                           # the power spring's wire radius (17 mm wire)
ADAPTER_L = bg.ADAPTER_L                             # the spring piston's push rod (its tip meets the diaphragm's back)
PISTON_T = 0.006                                     # the piston's half thickness
CUT_DIR = math.radians(25.0)                         # the cut's middle about the chamber's axis: inboard, a little down
CUT_HALF = math.radians(62.0)                        # half the wedge taken out when fully cut

PARTS_ALLOWED = {frozenset(p) for p in (
    ("brake_rod", "brake_slack"), ("brake_slack", "brake_cam"), ("brake_cam", "brake"), ("brake_shoeU", "brake"),
    ("brake_shoeL", "brake"), ("brake_spring", "brake_piston"), ("brake_spring", "brake"), ("brake_piston", "brake"),
    ("brake_diaph", "brake"), ("brake_diaph", "brake_rod"), ("brake_diaph", "brake_piston"), ("brake_rspring", "brake_rod"),
    ("brake_rspring", "brake"), ("brake_sspring", "brake_shoeU"), ("brake_sspring", "brake_shoeL"), ("brake", "axle"),
    ("brake", "susp"), ("hose", "brake"), ("hose", "susp"))}


# ---------------------------------------------------------------- the geometry's helpers (numpy, then Blender meshes)

def _rot2(v, a):
    c, s = math.cos(a), math.sin(a)
    v = np.asarray(v, float)
    return np.stack([c * v[..., 0] - s * v[..., 1], s * v[..., 0] + c * v[..., 1]], axis=-1)


def lathe_vf(prof, n=96, a0=0.0, a1=2 * math.pi, seg_mat=None, cap_mat=0):
    """VS.lathe's solid of revolution as arrays: the (rho, w) polygon about the w axis over a0..a1 (cut faces cap_mat)."""
    full = abs((a1 - a0) - 2 * math.pi) < 1e-9
    m = len(prof)
    k = n if full else max(2, int(round(n * (a1 - a0) / (2 * math.pi)))) + 1
    ang = np.linspace(a0, a1, k, endpoint=not full)
    P = np.asarray(prof, float)
    V = np.zeros((k, m, 3))
    V[:, :, 0] = P[None, :, 0] * np.cos(ang)[:, None]
    V[:, :, 1] = P[None, :, 0] * np.sin(ang)[:, None]
    V[:, :, 2] = P[None, :, 1]
    F, FM = [], []
    for i in range(k if full else k - 1):
        i2 = (i + 1) % k
        for j in range(m):
            j2 = (j + 1) % m
            F.append((i * m + j, i * m + j2, i2 * m + j2, i2 * m + j))
            FM.append(seg_mat[j] if seg_mat else 0)
    if not full:
        F.append(tuple(range(m))[::-1])
        FM.append(cap_mat)
        F.append(tuple((k - 1) * m + j for j in range(m)))
        FM.append(cap_mat)
    return V.reshape(-1, 3), F, FM


def prism_vf(outline, z0, z1):
    """An (x, y) outline extruded from z0 to z1, as arrays."""
    o = np.asarray(outline, float)
    m = len(o)
    V = np.concatenate([np.c_[o, np.full(m, z0)], np.c_[o, np.full(m, z1)]])
    F = [(j, (j + 1) % m, m + (j + 1) % m, m + j) for j in range(m)] + [tuple(range(m))[::-1], tuple(range(m, 2 * m))]
    return V, F, [0] * len(F)


def tube_vf(P, r, n_ring=10, caps=True):
    """A round tube along a polyline (rotation-minimising frames); r a radius or one per point."""
    P = np.asarray(P, float)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    ref = np.array([0.0, 0.0, 1.0]) if abs(T[0, 2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    N = [np.cross(T[0], ref) / np.linalg.norm(np.cross(T[0], ref))]
    for i in range(1, len(P)):
        v = N[-1] - T[i] * np.dot(N[-1], T[i])
        N.append(v / np.linalg.norm(v))
    N = np.array(N)
    B = np.cross(T, N)
    rr = np.broadcast_to(np.asarray(r, float), (len(P),))
    ang = np.linspace(0.0, 2 * math.pi, n_ring, endpoint=False)
    V = P[:, None, :] + rr[:, None, None] * (np.cos(ang)[None, :, None] * N[:, None, :] + np.sin(ang)[None, :, None] * B[:, None, :])
    m, L = n_ring, len(P)
    F = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(L - 1) for j in range(m)]
    if caps:
        F += [tuple(range(m))[::-1], tuple((L - 1) * m + j for j in range(m))]
    return V.reshape(-1, 3), F, [0] * len(F)


def helix(r0, r1, w0, w1, coils, wire, dead=0.75, n_per=36):
    """A coil spring's centre line from w0 to w1 (the end coils' wire centres) about the w axis: dead end coils closed to a wire's
    pitch, the active coils sharing the rest; the coil radius going from r0 to r1 (a conical spring nests when short)."""
    total = coils + 2 * dead
    t = np.linspace(0.0, total, int(total * n_per) + 1)
    L = w1 - w0
    p_dead = min(2.04 * wire, L / total) if r0 == r1 else L / total
    p_act = (L - 2 * dead * p_dead) / coils
    w = np.where(t < dead, t * p_dead, np.where(t < dead + coils, dead * p_dead + (t - dead) * p_act,
                                                 dead * p_dead + coils * p_act + (t - dead - coils) * p_dead))
    rad = r0 + (r1 - r0) * t / total
    a = 2 * math.pi * t
    return np.stack([rad * np.cos(a), rad * np.sin(a), w0 + w], axis=1)


def bezier(p0, p1, p2, p3, n=40):
    t = np.linspace(0.0, 1.0, n)[:, None]
    p0, p1, p2, p3 = (np.asarray(p, float) for p in (p0, p1, p2, p3))
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3


def frame(V, O, U, Vv, A):
    """Local (x, y, z) arrays to the rig: O + x U + y V + z A."""
    V = np.asarray(V, float)
    return np.asarray(O) + V[:, :1] * np.asarray(U) + V[:, 1:2] * np.asarray(Vv) + V[:, 2:3] * np.asarray(A)


def axle_plane(V, ya, s):
    """Arrays drawn as (y, z) about the axle's centre with |x| as the third coordinate, to the rig."""
    V = np.asarray(V, float)
    return np.c_[s * V[:, 2], ya + V[:, 0], R_AX + V[:, 1]]


def make(name, V, F, FM, mats, part, parent, sharp=35.0, smooth=True):
    o = VS.mesh_obj(name, V, F, mats, FM, smooth=smooth, parent=parent, part=part, sharp=sharp)
    o.matrix_parent_inverse = Matrix.Identity(4)
    return o


def refill(o, V, F, FM, sharp=35.0):
    """Replace an object's mesh (its materials kept) with new arrays."""
    me = bpy.data.meshes.new(o.data.name)
    me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(int(i) for i in f) for f in F])
    me.validate()
    for mt in o.data.materials:
        me.materials.append(mt)
    if len(me.polygons) == len(FM):
        me.polygons.foreach_set("material_index", np.asarray(FM, np.int32))
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(sharp))
    old = o.data
    o.data = me
    bpy.data.meshes.remove(old)


def merge(*parts):
    V, F, FM = [], [], []
    n = 0
    for v, f, fm in parts:
        V.append(np.asarray(v, float))
        F += [tuple(i + n for i in face) for face in f]
        FM += list(fm)
        n += len(v)
    return np.concatenate(V), F, FM


def _with_mat(vf, k):
    v, f, fm = vf
    return v, f, [k] * len(f)


# ---------------------------------------------------------------- the materials

def _glow(name, colour, alpha, edge=None):
    """An emitting, partly transparent surface. edge (0..1): the share of alpha kept where the surface faces the camera (the rest
    comes in toward its silhouette), so a volume reads as a thin glowing gas rather than a painted part."""
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    nt = mt.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.name = "glow"
    em.inputs["Color"].default_value = (*colour, 1.0)
    em.inputs["Strength"].default_value = 0.0
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.name = "mix"
    mix.inputs["Fac"].default_value = alpha
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    if edge is not None:
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.45
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value = alpha * edge
        mr.inputs["To Max"].default_value = alpha
        nt.links.new(lw.outputs["Facing"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], mix.inputs["Fac"])
    return mt


def materials(M) -> dict:
    B = {}
    B["paint"] = R.pbr("Chamber paint", (0.022, 0.022, 0.024), 0.48, 0.0, coat_weight=0.25, coat_roughness=0.4)
    B["alu"] = R.pbr("Flange case", (0.46, 0.46, 0.45), 0.52, 1.0)
    B["zinc"] = R.pbr("Zinc plate", (0.60, 0.61, 0.62), 0.34, 1.0)
    B["yzinc"] = R.pbr("Yellow zinc", (0.78, 0.63, 0.28), 0.32, 1.0)
    B["spring"] = R.pbr("Power spring", (0.90, 0.60, 0.05), 0.36, 0.0, coat_weight=0.5, coat_roughness=0.25)
    B["rubber"] = R.pbr("Diaphragm", (0.028, 0.028, 0.028), 0.7)
    B["iron"] = R.pbr("Slack iron", (0.075, 0.072, 0.070), 0.5, 0.6)
    B["shoe"] = R.pbr("Shoe paint", (0.12, 0.16, 0.22), 0.45)        # (a blue-grey primer: the shoes read against the drum)
    B["lining"] = R.pbr("Lining", (0.29, 0.215, 0.15), 0.88)
    B["steel"] = R.pbr("Brake steel", (0.30, 0.30, 0.31), 0.4, 1.0)
    B["cut"] = R.pbr("Cut face", (0.48, 0.035, 0.03), 0.42)              # a cutaway's cut edges, painted red
    B["hose"] = R.pbr("Brake hose", (0.02, 0.02, 0.02), 0.62)
    B["brass"] = R.pbr("Brass fitting", (0.70, 0.52, 0.25), 0.3, 1.0)
    B["air"] = _glow("Air", (0.30, 0.64, 1.0), 0.50, edge=0.22)
    B["contact"] = _glow("Contact", (1.0, 0.42, 0.08), 0.95)
    M.update({f"bk_{k}": v for k, v in B.items()})
    return B


def set_glow(mt, strength):
    mt.node_tree.nodes["glow"].inputs["Strength"].default_value = float(strength)


# ---------------------------------------------------------------- the chamber's profiles (rho, w): w forward from the mounting face

FRONT_CAN = [(0.0105, 0.000), (0.070, 0.000), (0.086, 0.002), (0.098, 0.008), (0.107, 0.018), (0.111, 0.030), (0.112, 0.045),
             (0.112, 0.0660), (0.1235, 0.0660), (0.1235, 0.0705), (0.1085, 0.0705), (0.1090, 0.045), (0.108, 0.031), (0.104, 0.020),
             (0.096, 0.011), (0.085, 0.005), (0.070, 0.003), (0.0105, 0.003)]
FLANGE_CASE = [(0.0125, 0.0745), (0.1235, 0.0745), (0.1235, 0.0790), (0.1135, 0.0820), (0.1135, 0.1080), (0.1235, 0.1110),
               (0.1235, 0.1165), (0.106, 0.1165), (0.100, 0.1125), (0.030, 0.1125), (0.025, 0.1205), (0.0125, 0.1205)]
SPRING_HEAD = [(0.1235, 0.1165), (0.1235, 0.1210), (0.112, 0.1240), (0.112, 0.305), (0.108, 0.322), (0.098, 0.332), (0.080, 0.337),
               (0.030, 0.338), (0.017, 0.338), (0.017, 0.335), (0.030, 0.335), (0.080, 0.334), (0.096, 0.3295), (0.105, 0.3205),
               (0.109, 0.305), (0.109, 0.1240), (0.106, 0.1210), (0.106, 0.1165)]
CLAMP = [(0.1185, 0.0640), (0.1270, 0.0655), (0.1290, 0.0725), (0.1270, 0.0805), (0.1185, 0.0820), (0.1240, 0.0725)]
CLAMP2 = [(0.1185, 0.1135), (0.1265, 0.1150), (0.1285, 0.1188), (0.1265, 0.1226), (0.1185, 0.1240), (0.1240, 0.1188)]
BOLT_BOSS = [(0.0172, 0.3375), (0.026, 0.3375), (0.026, 0.3455), (0.0172, 0.3455)]
SPRING_BACK = 0.324                                   # the power spring's last coil (wire centre)


def chamber_frame(ya, s):
    """The corner's chamber: its mounting face's centre and its axes (U inboard, V = A x U, A forward)."""
    c = bg.clevis_rig(0.0)
    O = np.array([s * bg.CHAMBER_X, ya + (bg.chamber_origin_rig()[1] - bg.HERO_AXLE_Y), c[2]])
    A = np.array([0.0, 1.0, 0.0])
    U = np.array([-float(s), 0.0, 0.0])
    return O, U, np.cross(A, U), A


def cut_angles(cutaway: float, s: int):
    """The housing's lathe span: a wedge of up to 2 * CUT_HALF taken out, facing inboard and a little down."""
    if cutaway <= 1e-4:
        return 0.0, 2 * math.pi
    mid = CUT_DIR if s < 0 else -CUT_DIR
    h = CUT_HALF * min(1.0, cutaway)
    return mid + h, mid + 2 * math.pi - h


def _diaph_mid(d):
    """The service diaphragm's middle line (rho, w): flat on the push plate at w = d, a roll of radius rho onto the can's wall
    (r_w), up the wall and out to the clamp ring (w 0.0725) -- continuous from the brake off (d at rest) to a full stroke."""
    r_w = 0.1055
    rho = min(0.011, max(0.0015, 0.5 * (0.0725 - d)))
    pts = [(0.0, d), (r_w - rho, d)]
    pts += [(r_w - rho + rho * math.sin(a), d + rho - rho * math.cos(a)) for a in np.linspace(0.0, math.pi / 2, 8)[1:]]
    if d + rho < 0.0700:
        pts.append((r_w, 0.0700))
    pts += [(0.1110, 0.0725), (0.1185, 0.0725)]
    return np.array(pts, float)


def _offset(mid, t):
    """mid offset by t along its normal (+ toward larger w on the flat)."""
    out = []
    for i in range(len(mid)):
        a, b = mid[max(i - 1, 0)], mid[min(i + 1, len(mid) - 1)]
        tg = (b - a) / max(1e-9, float(np.linalg.norm(b - a)))
        out.append(mid[i] + t * np.array([-tg[1], tg[0]]))
    return np.array(out)


def diaphragm_prof(d, t=bg.DIAPH_T):
    mid = _diaph_mid(d)
    front, back = _offset(mid, -t), _offset(mid, t)
    pts = [(max(1e-4, p[0]), p[1]) for p in front] + [(max(1e-4, p[0]), p[1]) for p in back[::-1]]
    return pts


# ---------------------------------------------------------------- the S-head and the shoes (the axle plane, about the axle's centre)

def _pins():
    return ANCHOR + PIN_OFF * E_T, ANCHOR - PIN_OFF * E_T         # the upper shoe's pin, the lower's


def _rollers_rest():
    d = R_CONTACT + R_ROLLER + ROLLER_GAP
    return CAM + d * E_T, CAM - d * E_T


def _lining_arc(shoe: str, r: float, n=60):
    phc = math.atan2(CAM[1], CAM[0])
    if shoe == "U":
        a = np.linspace(phc + math.radians(20.0), phc + math.pi - math.radians(20.0), n)
    else:
        a = np.linspace(phc - math.radians(20.0), phc - math.pi + math.radians(20.0), n)
    return np.stack([r * np.cos(a), r * np.sin(a)], axis=1)


def _turn_about(p, pivot, a):
    return pivot + _rot2(np.asarray(p, float) - pivot, a)


def eps_full(shoe: str) -> float:
    """How far a shoe turns (rad, + presses: counter-clockwise for the upper, clockwise for the lower) from off to its lining's
    pressed place: the turn that brings the lining's most-moved point the clearance out."""
    pin = _pins()[0 if shoe == "U" else 1]
    sg = 1.0 if shoe == "U" else -1.0
    arc = _lining_arc(shoe, R_LINING[1])
    e = 1e-3
    moved = _turn_about(arc, pin, -sg * e)                           # from pressed back toward off
    dr = np.linalg.norm(arc, axis=1) - np.linalg.norm(moved, axis=1)
    return bg.CLEARANCE / (float(dr.max()) / e)


def _roller_paths(deltas):
    """Both rollers' centres (upper, lower) in the cam's own turning frame, as (E_R, E_T) coordinates about its axis, for cam turns
    deltas: each roller goes out from rest on its arc about its anchor pin while the cam takes up the clearance (the lining touches at
    bg.CONTACT_FRAC of the working stroke, easing on as brake_geom's shoe_gap), then stays still while the cam turns on."""
    d = np.asarray(deltas, float)
    u = np.clip(d / (bg.CONTACT_FRAC * bg.STROKE_WORK / bg.SLACK_ARM), 0.0, 1.0)
    frac = 1.0 - (1.0 - u) ** 2
    out = []
    for k, shoe in enumerate(("U", "L")):
        pin, rest = _pins()[k], _rollers_rest()[k]
        e = (1.0 if shoe == "U" else -1.0) * eps_full(shoe) * frac
        v = rest - pin
        P = pin + np.stack([np.cos(e) * v[0] - np.sin(e) * v[1], np.sin(e) * v[0] + np.cos(e) * v[1]], 1) - CAM
        Q = np.stack([np.cos(d) * P[:, 0] + np.sin(d) * P[:, 1], -np.sin(d) * P[:, 0] + np.cos(d) * P[:, 1]], 1)
        out.append(np.stack([Q @ E_R, Q @ E_T], 1))
    return out


def _smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def _env(th, paths, rho):
    """For rays at angles th (E_R toward E_T) from the cam's axis: the farthest each may reach and stay rho clear of every point of the
    rollers' paths (where a ray meets no roller's circle, inf)."""
    cu, su = np.cos(th), np.sin(th)
    env = np.full(len(th), np.inf)
    for P in paths:
        up = P[:, :1] * cu[None, :] + P[:, 1:] * su[None, :]
        disc = up ** 2 - (P ** 2).sum(1)[:, None] + rho ** 2
        t1 = np.where((disc >= 0.0) & (up > 0.0), up - np.sqrt(np.maximum(disc, 0.0)), np.inf)
        env = np.minimum(env, t1.min(0))
    return env


@functools.lru_cache(maxsize=None)
def _lobe_cached(n: int):
    rho = R_ROLLER + ROLLER_GAP + CARVE
    paths = _roller_paths(np.linspace(0.0, D_CAM_MAX, 700))
    rest = [P[0] for P in paths]                                     # the rollers' resting centres (E_R, E_T)
    step = 2 * math.pi / n
    out = []
    for k in (0, 1):                     # lobe k rises clockwise from roller k's throat; its tip rounds off by the other's bowl
        C0, C1 = rest[k], rest[1 - k]
        th0 = math.atan2(C0[1], C0[0])
        # the tip: a rounded end (radius R_CAP) whose far side is the tip, just touching the other roller's resting circle
        a, d1, th1 = R_TIP - R_CAP, float(np.hypot(*C1)), math.atan2(C1[1], C1[0])
        th_tip = th1 + math.acos((a * a + d1 * d1 - (R_CAP + rho) ** 2) / (2 * a * d1))
        phi_tip = (th0 - th_tip) % (2 * math.pi)
        # the rise, as a radius for each angle clockwise from the throat: carved by the roller where it runs, then a smooth climb
        phi = np.arange(0.0, phi_tip, step)
        th = th0 - phi
        env = _env(th, paths, rho)
        i_dw = int(np.argmin(np.abs(phi - (D_CAM_MAX - 0.03))))
        r_dw = float(env[i_dw])
        climb = r_dw + (R_TIP - r_dw) * _smoothstep((phi - D_CAM_MAX) / (phi_tip - D_CAM_MAX))
        r = np.minimum(np.where(phi <= D_CAM_MAX, 1.0, climb), env)
        out.append(np.stack([r * np.cos(th), r * np.sin(th)], 1))
        # the rounded end, from the tip round to where it meets the other roller's resting circle (clockwise about its centre)
        E = a * np.array([math.cos(th_tip), math.sin(th_tip)])
        p0 = th_tip
        p1 = math.atan2(*(C1 - E)[::-1])
        sweep = (p0 - p1) % (2 * math.pi)
        ps = p0 - np.linspace(0.0, sweep, max(8, int(sweep / step * 1.5)))
        out.append(E + R_CAP * np.stack([np.cos(ps), np.sin(ps)], 1))
        # the bowl: that roller's resting circle (counter-clockwise about it) down to its throat
        q0 = math.atan2(*(E - C1)[::-1])
        q1 = math.atan2(-C1[1], -C1[0])
        sweep = (q1 - q0) % (2 * math.pi)
        qs = q0 + np.linspace(0.0, sweep, max(8, int(sweep / step * 1.5)))[1:-1]
        out.append(C1 + rho * np.stack([np.cos(qs), np.sin(qs)], 1))
    loop = np.concatenate(out)
    return loop @ np.stack([E_R, E_T])


def lobe(n: int = 720) -> np.ndarray:
    """The S-head's outline about the cam's axis (y, z), the brake off, as a closed loop (clockwise): each lobe from its roller's
    throat, carved from the roller's path (out until the lining touches, then a dwell as the cam turns on to a full stroke), then a
    smooth climb to its tip, a rounded end, and the other roller's bowl (its resting circle) down to that roller's throat. Lobe 1 carries
    the upper shoe's roller (at +90 degrees from E_R, along E_T), lobe 2 the lower's."""
    return _lobe_cached(int(n)).copy()


def _seg_dist(p, poly):
    a = poly
    b = np.roll(poly, -1, axis=0)
    ab = b - a
    t = np.clip(((p - a) * ab).sum(1) / np.maximum((ab * ab).sum(1), 1e-12), 0.0, 1.0)
    q = a + ab * t[:, None]
    return float(np.sqrt(((q - p) ** 2).sum(1)).min())


def shoe_turn(delta: float, LOBE=None) -> dict:
    """Each shoe's turn from its built (pressed) place for a cam turn delta: the least turn out from off that keeps its roller
    ROLLER_GAP clear of the turned lobe, never past pressed."""
    poly = (LOBE if LOBE is not None else lobe())
    poly = CAM + _rot2(poly, delta)
    out = {}
    for k, shoe in enumerate(("U", "L")):
        pin = _pins()[k]
        sg = 1.0 if shoe == "U" else -1.0
        ef = eps_full(shoe)
        r_rest = _rollers_rest()[k]
        lo, hi = 0.0, ef
        if _seg_dist(r_rest, poly) >= R_ROLLER + ROLLER_GAP - 1e-6:
            e = 0.0
        else:
            for _ in range(40):
                mid = 0.5 * (lo + hi)
                if _seg_dist(_turn_about(r_rest, pin, sg * mid), poly) >= R_ROLLER + ROLLER_GAP - 1e-6:
                    hi = mid
                else:
                    lo = mid
            e = hi
        out[shoe] = sg * (e - ef)                                    # from the built (pressed) place
        out[shoe + "_frac"] = e / ef
    return out


# ---------------------------------------------------------------- building

def _hide_plain_chambers():
    for o in bpy.data.objects:
        if o.name.startswith("Brake chambers"):
            o.hide_render = True
            o.hide_viewport = True


def _fix_drums() -> int:
    """Give every drum the deeper profile (DRUM_PROFILE), its material kept; the drums share one mesh, as the wheel ends built them."""
    drums = [o for o in bpy.data.objects if o.type == "MESH" and o.get("part") == "drum"]
    if not drums:
        return 0
    tmp = WS.lathe_x("Drum EP68", DRUM_PROFILE, list(drums[0].data.materials), "drum", n=160)
    me = tmp.data
    bpy.data.objects.remove(tmp)
    me.materials.append(R.pbr("Drum machined", (0.40, 0.40, 0.41), 0.30, 1.0))      # the braking surface, turned bright
    k = len(me.materials) - 1
    for poly in me.polygons:
        c = poly.center
        if abs(math.hypot(c.y, c.z) - R_BRAKE) < 6e-4 and -0.269 < c.x < -0.082:
            poly.material_index = k
    for o in drums:
        o.data = me
    return len(drums)


def build(M, rig) -> dict:
    """Every corner's chamber, bracket, rod, slack adjuster, camshaft, brake flange, spider and shield; the hero's insides; every drum
    deepened. Returns the handles."""
    B = materials(M)
    root = rig["trailer"]["root"]
    n_drums = _fix_drums()
    before = set(bpy.data.objects.keys())
    _hide_plain_chambers()
    out = {"B": B, "corners": {}, "LOBE": lobe(), "drums": n_drums}
    for ya in bg.AXLES:
        for s in (-1, 1):
            hero = abs(ya - bg.HERO_AXLE_Y) < 1e-6 and s == bg.SIDE
            out["corners"][(ya, s)] = _corner(B, M, root, ya, s, hero, out["LOBE"])
    out["hero"] = out["corners"][(bg.HERO_AXLE_Y, bg.SIDE)]
    out["objs"] = [o for o in bpy.data.objects if o.name not in before]
    pose(out, bg.brake_state(0.0, 1.0), cutaway=0.0)
    return out


def _corner(B, M, root, ya, s, hero, LOBE) -> dict:
    tag = f"{'L' if s < 0 else 'R'}{'r' if ya < 3.5 else 'f'}"
    O, U, V, A = chamber_frame(ya, s)
    c = {"ya": ya, "s": s, "hero": hero, "O": O, "U": U, "V": V, "A": A, "tag": tag, "cutaway": None}
    mats_h = [B["paint"], B["cut"]]
    # the housings (rebuilt when the cut changes)
    c["housings"] = []
    for nm, prof, mat in (("front can", FRONT_CAN, B["paint"]), ("flange case", FLANGE_CASE, B["alu"]),
                          ("spring head", SPRING_HEAD, B["paint"]), ("clamp", CLAMP, B["zinc"]), ("clamp 2", CLAMP2, B["zinc"]),
                          ("bolt boss", BOLT_BOSS, B["paint"])):
        v, f, fm = lathe_vf(prof, n=96, cap_mat=1)
        o = make(f"Chamber {nm} {tag}", frame(v, O, U, V, A), f, fm, [mat, B["cut"]], "brake", root)
        c["housings"].append((o, prof))
    # the clamp bands' bolt lugs (at the bottom), the mounting studs' nuts, the ports and their fittings
    lug = []
    for w in (0.0725, 0.1188):
        lug.append(_box((-0.012, 0.118, w - 0.007), (0.012, 0.146, w + 0.007)))
        lug.append(_cyl_vf((-0.022, 0.136, w), (1.0, 0.0, 0.0), 0.0045, 0.044, 12))
    lv, lf, lfm = merge(*lug)
    loc_down = lv                                                   # (across, down from the axis, w)
    down = np.array([0.0, 0.0, -1.0])
    side = np.cross(A, down)
    make(f"Chamber lugs {tag}", np.asarray(O) + loc_down[:, :1] * side + loc_down[:, 1:2] * down + loc_down[:, 2:3] * A, lf, lfm,
         [B["zinc"]], "brake", root, sharp=30.0)
    up = np.array([0.0, 0.0, 1.0])
    fit = merge(_with_mat(_cyl_vf((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), 0.011, 0.016, 14), 0),
                _with_mat(_cyl_vf((0.0, 0.0, 0.016), (0.0, 0.0, 1.0), 0.0085, 0.012, 14), 0))
    c["ports"] = []
    for w, rho in ((0.095, 0.1135), (0.150, 0.112)):
        base = np.asarray(O) + w * np.asarray(A) + rho * up
        v = np.asarray(fit[0]) + base
        make(f"Chamber port {tag} {w:.3f}", v, fit[1], fit[2], [B["brass"]], "brake", root, sharp=30.0)
        c["ports"].append(base + np.array([0.0, 0.0, 0.028]))
    # the bracket: the mounting plate (a window for the rod), its two gussets back to the axle, the studs' nuts
    x0 = s * bg.CHAMBER_X
    yf = ya + (bg.chamber_origin_rig()[1] - bg.HERO_AXLE_Y)
    zc = O[2]
    plate = [((x0 - 0.070, yf - 0.012, zc - 0.082), (x0 - 0.018, yf, zc + 0.083)),
             ((x0 + 0.018, yf - 0.012, zc - 0.082), (x0 + 0.070, yf, zc + 0.083)),
             ((x0 - 0.018, yf - 0.012, zc + 0.033), (x0 + 0.018, yf, zc + 0.083)),
             ((x0 - 0.018, yf - 0.012, zc - 0.082), (x0 + 0.018, yf, zc - 0.032))]
    pv = merge(*[_box(lo, hi) for lo, hi in plate])
    make(f"Chamber bracket {tag}", pv[0], pv[1], pv[2], [M.get("steel", B["steel"])], "brake", root, sharp=30.0)
    gus = []
    for dx in (-0.075, 0.075):
        xx = x0 + dx
        out_yz = [(yf - 0.006 - ya, zc - 0.082 - R_AX), (yf - 0.006 - ya, zc + 0.070 - R_AX), (0.0, 0.058), (0.0, -0.048)]
        v, f, fm = prism_vf(out_yz, abs(xx) - 0.005, abs(xx) + 0.005)
        gus.append((axle_plane(v, ya, s), f, fm))
    nuts = []
    for dz in (-0.045, 0.045):
        for dx in (-0.045, 0.045):
            nuts.append(_cyl_vf((x0 + dx, yf - 0.012, zc + dz), (0.0, -1.0, 0.0), 0.0095, 0.012, 6))
            nuts.append(_cyl_vf((x0 + dx, yf - 0.024, zc + dz), (0.0, -1.0, 0.0), 0.0055, 0.014, 10))
    gv = merge(*gus, *nuts)
    make(f"Chamber gussets {tag}", gv[0], gv[1], gv[2], [M.get("steel", B["steel"])], "brake", root, sharp=30.0)
    # the camshaft's bushing bracket (welded to the axle) and the spider and the dust shield (whole)
    bush = merge(_cyl_vf((s * 0.540, ya + CAM[0], R_AX + CAM[1]), (float(s), 0.0, 0.0), 0.030, 0.035, 24))
    arm_yz = _bar_outline((0.0, 0.0), tuple(CAM), 0.026)
    v, f, fm = prism_vf(arm_yz, 0.552, 0.562)
    bb = merge(bush, (axle_plane(v, ya, s), f, fm))
    make(f"Cam bracket {tag}", bb[0], bb[1], bb[2], [M.get("steel", B["steel"])], "brake", root, sharp=30.0)
    sp = []
    ring = _ring_outline(0.098, 0.150, 64)
    for outline in ring:
        v, f, fm = prism_vf(outline, *X_SPIDER)
        sp.append((axle_plane(v, ya, s), f, fm))
    for ctr, rr in ((CAM, 0.034), (_pins()[0], 0.026), (_pins()[1], 0.026)):
        v, f, fm = prism_vf(_circle(ctr, rr, 28), *X_SPIDER)
        sp.append((axle_plane(v, ya, s), f, fm))
    v, f, fm = prism_vf(_bar_outline(tuple(_pins()[0]), tuple(_pins()[1]), 0.024), *X_SPIDER)
    sp.append((axle_plane(v, ya, s), f, fm))
    spv = merge(*sp)
    make(f"Spider {tag}", spv[0], spv[1], spv[2], [B["iron"]], "brake", root, sharp=30.0)
    pins = merge(*[_cyl_vf((s * X_SPIDER[1], ya + p[0], R_AX + p[1]), (float(s), 0.0, 0.0), PIN_R, PIN_LEN, 20) for p in _pins()])
    make(f"Anchor pins {tag}", pins[0], pins[1], pins[2], [B["zinc"]], "brake", root, sharp=30.0)
    # the axle's brake flange (welded round the beam), the spider bolted to it through the shield: eight nuts on the spider's face,
    # between the camshaft's boss and the anchor pins
    v, f, fm = lathe_vf([(0.0636, X_FLANGE[0]), (0.104, X_FLANGE[0]), (0.110, X_FLANGE[0] + 0.004),
                         (0.110, X_FLANGE[1]), (0.0636, X_FLANGE[1])], n=72)
    fl = (frame(v, np.array([0.0, ya, R_AX]), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), (float(s), 0.0, 0.0)), f, fm)
    nuts = []
    phc = math.atan2(CAM[1], CAM[0])
    for k in range(8):
        a = phc + math.radians(22.5 + 45.0 * k)
        y, z = 0.124 * math.cos(a), 0.124 * math.sin(a)
        nuts.append(_cyl_vf((s * X_SPIDER[1], ya + y, R_AX + z), (float(s), 0.0, 0.0), 0.0105, 0.009, 6))
        nuts.append(_cyl_vf((s * (X_SPIDER[1] + 0.009), ya + y, R_AX + z), (float(s), 0.0, 0.0), 0.0058, 0.006, 12))
    nv = merge(fl, *nuts)
    make(f"Brake flange {tag}", nv[0], nv[1], nv[2], [B["iron"]], "brake", root, sharp=30.0)
    c["shield"] = _shield(B, root, ya, s, tag, None)
    if hero:
        c["shield_cut"] = _shield(B, root, ya, s, tag + " cut", (math.radians(100.0), math.radians(190.0)))
    # the moving parts: the slack adjuster, the camshaft with its S-head, the rod and the clevis
    c["slack"] = _slack(B, root, ya, s, tag)
    c["cam"] = _camshaft(B, root, ya, s, tag, LOBE)
    c["rod"], c["pin"] = _rod(B, root, tag)
    c["hoses"] = _hoses(B, root, ya, s, tag, c["ports"])
    if hero:
        _hero_insides(B, root, c, LOBE)
    return c


def _box(lo, hi):
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    V = np.array([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])
    F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return V, F, [0] * 6


def _cyl_vf(c, ax, r, ln, seg=20):
    """A capped cylinder from c along ax (unit) for ln."""
    ax = np.asarray(ax, float) / np.linalg.norm(ax)
    ref = np.array([0.0, 0.0, 1.0]) if abs(ax[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    u = np.cross(ax, ref)
    u /= np.linalg.norm(u)
    v = np.cross(ax, u)
    a = np.linspace(0.0, 2 * math.pi, seg, endpoint=False)
    ring = r * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * v)
    c = np.asarray(c, float)
    V = np.concatenate([c + ring, c + ln * ax + ring])
    F = [(j, (j + 1) % seg, seg + (j + 1) % seg, seg + j) for j in range(seg)] + [tuple(range(seg))[::-1], tuple(range(seg, 2 * seg))]
    return V, F, [0] * len(F)


def _circle(ctr, r, n=28):
    a = np.linspace(0.0, 2 * math.pi, n, endpoint=False)
    return [(ctr[0] + r * math.cos(t), ctr[1] + r * math.sin(t)) for t in a]


def _bar_outline(p, q, w, n=10):
    """A flat bar with round ends from p to q, w wide (a stadium)."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    d = q - p
    ang = math.atan2(d[1], d[0])
    h = w / 2
    pts = [q + h * np.array([math.cos(ang + a), math.sin(ang + a)]) for a in np.linspace(-math.pi / 2, math.pi / 2, n)]
    pts += [p + h * np.array([math.cos(ang + a), math.sin(ang + a)]) for a in np.linspace(math.pi / 2, 3 * math.pi / 2, n)]
    return [tuple(x) for x in pts]


def _ring_outline(r0, r1, n):
    """A flat ring as two half rings (each a simple polygon)."""
    out = []
    for a0 in (0.0, math.pi):
        a = np.linspace(a0, a0 + math.pi, n // 2 + 1)
        outer = [(r1 * math.cos(t), r1 * math.sin(t)) for t in a]
        inner = [(r0 * math.cos(t), r0 * math.sin(t)) for t in a[::-1]]
        out.append(outer + inner)
    return out


def _shield(B, root, ya, s, tag, keep):
    """The dust shield: a dished sheet about the axle; keep = (phi0, phi1) leaves only that sector (the cutaway's)."""
    x0 = X_SHIELD[0]                         # the flat sheet, then its lip out toward the drum's open end (12 mm short of it)
    prof = [(0.100, x0), (0.205, x0), (0.222, x0 + 0.004), (0.232, x0 + 0.016), (0.234, x0 + 0.040), (0.232, x0 + 0.040),
            (0.230, x0 + 0.017), (0.2205, x0 + 0.006), (0.2045, X_SHIELD[1]), (0.100, X_SHIELD[1])]
    if keep is None:
        a0, a1 = 0.0, 2 * math.pi
    else:                                    # lathe angle a -> direction (0, cos a, s sin a): phi = s * a
        a0, a1 = sorted((s * keep[0], s * keep[1]))
    v, f, fm = lathe_vf(prof, n=120, a0=a0, a1=a1, cap_mat=1)
    O = np.array([0.0, ya, R_AX])
    Vr = frame(v, O, (0.0, 1.0, 0.0), (0.0, 0.0, float(s)), (float(s), 0.0, 0.0))
    return make(f"Dust shield {tag}", Vr, f, fm, [B["iron"], B["cut"]], "brake", root, sharp=40.0)


def _slack(B, root, ya, s, tag):
    """The slack adjuster at the brake off (its arm leaning CLEVIS_REST forward), in the rig: the hub on the camshaft's splines, the
    arm up to past the clevis pin, the worm's housing across under the hub with its adjusting hex, a grease fitting."""
    a0 = bg.slack_angle(0.0)
    cy, cz = ya + CAM[0], R_AX + CAM[1]
    xm = s * bg.CHAMBER_X
    arm = [(-0.022, 0.030), (-0.0175, 0.120)] + [(0.016 * math.cos(t), bg.SLACK_ARM + 0.003 + 0.016 * math.sin(t))
                                                   for t in np.linspace(math.pi, 0.0, 9)] + [(0.0175, 0.120), (0.022, 0.030)]
    v, f, fm = prism_vf(arm, -0.011, 0.011)                          # (y', z') about the cam's axis, x' across
    parts = [_cyl_vf((-0.028, 0.0, 0.0), (1.0, 0.0, 0.0), 0.045, 0.056, 32),
             (np.c_[v[:, 2], v[:, 0], v[:, 1]], f, fm),
             _cyl_vf((0.0, -0.040, -0.050), (0.0, 1.0, 0.0), 0.017, 0.080, 20),
             _cyl_vf((0.0, 0.040, -0.050), (0.0, 1.0, 0.0), 0.0115, 0.013, 6),
             _cyl_vf((0.0, -0.012, -0.066), (0.0, 0.0, -1.0), 0.004, 0.012, 8)]
    V, F, FM = merge(*parts)
    Rm = np.array(Matrix.Rotation(a0, 3, "X"))
    V = V @ Rm.T + np.array([xm, cy, cz])
    return make(f"Slack adjuster {tag}", V, F, [0] * len(F), [B["iron"]], "brake_slack", root, sharp=30.0)


def _camshaft(B, root, ya, s, tag, LOBE):
    cy, cz = ya + CAM[0], R_AX + CAM[1]
    x_in = bg.CAM_X[0]
    shaft = _cyl_vf((s * x_in, cy, cz), (float(s), 0.0, 0.0), 0.019, X_HEAD[0] - x_in + 0.002, 28)
    collar = _cyl_vf((s * X_SPIDER[1], cy, cz), (float(s), 0.0, 0.0), 0.026, 0.012, 28)
    v, f, fm = prism_vf([tuple(p) for p in LOBE], *X_HEAD)
    head = (np.c_[s * v[:, 2], cy + v[:, 0], cz + v[:, 1]], f, fm)
    V, F, FM = merge(_with_mat(shaft, 0), _with_mat(collar, 0), _with_mat(head, 1))
    return make(f"Camshaft {tag}", V, F, FM, [B["steel"], B["iron"]], "brake_cam", root, sharp=25.0)


def _rod(B, root, tag):
    """The pushrod with its clevis yoke and jam nut, built about its own frame (origin at the clevis pin, +z toward the chamber,
    x across the slack arm); the clevis pin on its own (it stays square to the arm)."""
    parts = [_with_mat(_cyl_vf((0.0, 0.0, 0.058), (0.0, 0.0, 1.0), 0.008, 0.096, 20), 0),
             _with_mat(_cyl_vf((0.0, 0.0, 0.040), (0.0, 0.0, 1.0), 0.0115, 0.020, 6), 1),
             _with_mat(_cyl_vf((0.0, 0.0, 0.062), (0.0, 0.0, 1.0), 0.0130, 0.010, 6), 1)]
    for sx in (-1, 1):
        parts.append(_with_mat(_box((sx * 0.0125 if sx > 0 else -0.0185, -0.016, -0.018),
                                    (0.0185 if sx > 0 else -0.0125, 0.016, 0.034)), 1))
    parts.append(_with_mat(_box((-0.0185, -0.016, 0.030), (0.0185, 0.016, 0.042)), 1))
    V, F, FM = merge(*parts)
    rod = make(f"Pushrod {tag}", V, F, FM, [B["zinc"], B["yzinc"]], "brake_rod", root, sharp=30.0)
    pin = merge(_with_mat(_cyl_vf((-0.026, 0.0, 0.0), (1.0, 0.0, 0.0), 0.0064, 0.052, 16), 0),
                _with_mat(_cyl_vf((-0.026, 0.0, 0.0), (1.0, 0.0, 0.0), 0.0105, 0.004, 16), 0),
                _with_mat(_cyl_vf((0.022, 0.0, 0.0), (1.0, 0.0, 0.0), 0.0090, 0.003, 16), 0))
    po = make(f"Clevis pin {tag}", pin[0], pin[1], pin[2], [B["yzinc"]], "brake_rod", root, sharp=30.0)
    return rod, po


def _hoses(B, root, ya, s, tag, ports):
    """Each chamber's two air hoses: up from its ports, then in to the axle's relay valve on the tandem's crossmember."""
    out = []
    for k, p in enumerate(ports):
        p0 = np.asarray(p, float)
        end = np.array([s * 0.090, ya + 0.556 - 0.014 * k, 0.958 - 0.026 * k])
        pts = bezier(p0, p0 + np.array([0.0, 0.0, 0.17]), end + np.array([s * 0.13, 0.0, 0.0]), end, 36)
        v, f, fm = tube_vf(pts, 0.0095, 12)
        out.append(make(f"Brake hose {tag} {k}", v, f, fm, [B["hose"]], "hose", root, sharp=60.0))
    if s < 0:
        v, f, fm = merge(_box((-0.090, ya + 0.530, 0.915), (0.090, ya + 0.5795, 0.982)),
                         _cyl_vf((0.0, ya + 0.555, 0.915), (0.0, 0.0, -1.0), 0.026, 0.030, 20))
        make(f"Relay valve {tag}", v, f, fm, [B["alu"]], "brake", root, sharp=30.0)
    return out


def _hero_insides(B, root, c, LOBE):
    ya, s, tag = c["ya"], c["s"], c["tag"]
    O, U, V, A = c["O"], c["U"], c["V"], c["A"]
    # the shoes, built pressed (the lining 0.4 mm short of the drum all round)
    pins = _pins()
    rollers_rest = _rollers_rest()
    c["shoes"] = {}
    for k, shoe in enumerate(("U", "L")):
        pin = pins[k]
        sg = 1.0 if shoe == "U" else -1.0
        r_press = _turn_about(rollers_rest[k], pin, sg * eps_full(shoe))
        phc = math.atan2(CAM[1], CAM[0])
        if shoe == "U":
            a_tab = np.linspace(phc + math.radians(13.0), phc + math.pi - math.radians(13.0), 64)
            a_web = np.linspace(phc + math.radians(16.0), phc + math.pi - math.radians(16.0), 56)
        else:
            a_tab = np.linspace(phc - math.pi + math.radians(13.0), phc - math.radians(13.0), 64)
            a_web = np.linspace(phc - math.pi + math.radians(16.0), phc - math.radians(16.0), 56)
        parts = []
        band = [(R_TABLE[1] * math.cos(a), R_TABLE[1] * math.sin(a)) for a in a_tab] + \
               [(R_TABLE[0] * math.cos(a), R_TABLE[0] * math.sin(a)) for a in a_tab[::-1]]
        parts.append(_with_mat(prism_vf(band, *X_TABLE), 0))
        arc = _lining_arc(shoe, 1.0, 60)
        lin = [tuple(R_LINING[1] * p) for p in arc] + [tuple(R_LINING[0] * p) for p in arc[::-1]]
        parts.append(_with_mat(prism_vf(lin, *X_LINING), 1))
        web = [(0.1830 * math.cos(a), 0.1830 * math.sin(a)) for a in a_web] + \
              [(0.1420 * math.cos(a), 0.1420 * math.sin(a)) for a in a_web[::-1]]
        for xw in X_WEBS:
            parts.append(_with_mat(prism_vf(web, *xw), 0))
            parts.append(_with_mat(prism_vf(_circle(pin, 0.0215, 28), *xw), 0))
            parts.append(_with_mat(prism_vf(_circle(r_press, 0.0175, 28), *xw), 0))
        parts.append(_with_mat(prism_vf(_circle(r_press, R_ROLLER, 28), *X_ROLLER), 2))
        parts.append(_with_mat(prism_vf(_circle(r_press, 0.0075, 16), X_WEBS[0][0] - 0.004, X_WEBS[1][1] + 0.004), 2))
        V3, F3, FM3 = merge(*parts)
        o = make(f"Shoe {shoe} {tag}", axle_plane(V3, ya, s), F3, FM3, [B["shoe"], B["lining"], B["steel"]], f"brake_shoe{shoe}",
                 root, sharp=30.0)
        c["shoes"][shoe] = {"obj": o, "pin": pin, "hook": r_press + 0.020 * (E_R if shoe == "U" else E_R)}
        # the contact's glow: a thin band on the lining's inboard edge, at the drum
        gl = [tuple((R_LINING[1] - 0.0002) * p) for p in arc] + [tuple((R_LINING[1] - 0.0032) * p) for p in arc[::-1]]
        v, f, fm = prism_vf(gl, X_LINING[0] - 0.0012, X_LINING[0] - 0.0004)
        g = make(f"Contact glow {shoe} {tag}", axle_plane(v, ya, s), f, fm, [B["contact"]], "fx", root, sharp=60.0)
        g.parent = o
        g.matrix_parent_inverse = Matrix.Identity(4)
        c["shoes"][shoe]["glow"] = g
    c["sspring"] = make(f"Shoe spring {tag}", *_sspring_vf(c, {"U": 0.0, "L": 0.0}), [B["zinc"]], "brake_sspring", root, sharp=60.0)
    # the chamber's insides
    mk = lambda nm, vf, mats, part: make(f"{nm} {tag}", frame(vf[0], O, U, V, A), vf[1], vf[2], mats, part, root)
    c["plate"] = mk("Push plate", lathe_vf([(0.0001, -0.004), (0.080, -0.004), (0.082, -0.002), (0.082, 0.0), (0.0001, 0.0)], 64),
                    [B["steel"]], "brake_rod")
    c["plate_w"] = 0.0
    c["diaph"] = mk("Diaphragm", lathe_vf(diaphragm_prof(bg.DIAPH_REST_W), 96), [B["rubber"]], "brake_diaph")
    c["rspring"] = mk("Return spring", _rspring_vf(bg.DIAPH_REST_W), [B["zinc"]], "brake_rspring")
    piston = [(0.012, -ADAPTER_L), (0.012, -PISTON_T), (0.1045, -PISTON_T), (0.1045, -0.002), (0.101, -0.002), (0.101, 0.002),
              (0.1045, 0.002), (0.1045, PISTON_T), (0.030, PISTON_T), (0.030, PISTON_T + 0.010), (0.0001, PISTON_T + 0.010),
              (0.0001, -ADAPTER_L)]
    c["piston"] = mk("Spring piston", lathe_vf(piston, 96), [B["alu"]], "brake_piston")
    c["piston_w"] = 0.0
    c["spring"] = mk("Power spring", _pspring_vf(bg.SPRING_PISTON_W[1]), [B["spring"]], "brake_spring")
    cap = lathe_vf([(0.0001, 0.3330), (0.0167, 0.3330), (0.0167, 0.3455), (0.0270, 0.3455), (0.0280, 0.3480), (0.0255, 0.3525),
                    (0.0001, 0.3535)], 48)
    mk("Dust cap", cap, [B["rubber"]], "brake")
    c["air_service"] = mk("Air service", _air_service_vf(bg.DIAPH_REST_W - 0.02), [B["air"]], "fx")
    c["air_spring"] = mk("Air spring", _air_spring_vf(bg.SPRING_PISTON_W[1]), [B["air"]], "fx")


def _rspring_vf(d):
    """The service return spring (conical, nesting): from the can's face to the push plate's front."""
    w0, w1 = 0.003 + 0.0035, d - 0.002 - 0.004 - 0.0035
    pts = helix(0.050, 0.024, w0, max(w0 + 0.004, w1), 2.5, 0.0035, dead=0.4, n_per=40)
    return tube_vf(pts, 0.0035, 8)


def _pspring_vf(piston_w):
    w0 = piston_w + PISTON_T + 0.010 * 0 + W
    pts = helix(bg.SPRING_COIL_R, bg.SPRING_COIL_R, w0, SPRING_BACK, bg.SPRING_COILS, W, dead=0.75, n_per=40)
    return tube_vf(pts, W, 12)


def _air_service_vf(d):
    """The service air: from the diaphragm's back to the flange case's face."""
    back = _offset(_diaph_mid(min(d, 0.0690)), bg.DIAPH_T + 0.0006)
    back = [(max(1e-4, p[0]), p[1]) for p in back if p[1] < 0.0736 and p[0] < 0.1040]
    prof = back + [(back[-1][0], 0.0738), (0.0001, 0.0738)]
    return lathe_vf(prof, 64)


def _air_spring_vf(piston_w):
    b = piston_w - PISTON_T - 0.0008
    prof = [(0.0128, 0.1213), (0.1040, 0.1213), (0.1040, max(0.1222, b)), (0.0128, max(0.1222, b))]
    return lathe_vf(prof, 64)


def _sspring_vf(c, turns):
    """The shoes' return spring: a close-wound tension spring between hooks on the two webs, just outboard of them."""
    ya, s = c["ya"], c["s"]
    hk = []
    for shoe in ("U", "L"):
        sh = c["shoes"][shoe]
        p = _turn_about(sh["hook"], sh["pin"], turns[shoe])
        hk.append(p)
    a, b = hk
    d = b - a
    L = float(np.linalg.norm(d))
    n = max(8, int(L / 0.0042))
    t = np.linspace(0.0, 1.0, n * 24 + 1)
    ang = 2 * math.pi * n * t
    ax = d / L
    perp = np.array([-ax[1], ax[0]])
    yz = a[None, :] + t[:, None] * d[None, :] + 0.0045 * np.cos(ang)[:, None] * perp[None, :]
    xx = X_WEBS[1][1] + 0.0019 + 0.0045 + 0.0045 * np.sin(ang)
    P = np.c_[s * xx, ya + yz[:, 0], R_AX + yz[:, 1]]
    return tube_vf(P, 0.0019, 6)


# ---------------------------------------------------------------- posing

def pose(Bk: dict, st: dict, cutaway: float = 0.0, air_gain: float = 1.0, glow_gain: float = 1.0, exhaust: float = 0.0,
         insides: bool = True) -> dict:
    """Pose every corner from brake_geom.brake_state (all four alike: one valve drives them); the hero's cut and insides too (unless
    insides is False: then only its cut, closed). Returns what was set (for the frame's record)."""
    rec = {"stroke": round(float(st["stroke"]), 4)}
    for key, c in Bk["corners"].items():
        _pose_corner(c, st)
        if c["hero"]:
            if insides:
                rec = _pose_hero(Bk, c, st, cutaway, air_gain, glow_gain, exhaust)
            else:
                _set_cut(c, 0.0)
    return rec


def _set_cut(c, cutaway):
    cut = round(float(cutaway), 3)
    if c["cutaway"] != cut:
        a0, a1 = cut_angles(cut, c["s"])
        for o, prof in c["housings"]:
            v, f, fm = lathe_vf(prof, n=96, a0=a0, a1=a1, cap_mat=1)
            refill(o, frame(v, c["O"], c["U"], c["V"], c["A"]), f, fm)
        c["cutaway"] = cut
    return cut


def _pose_corner(c, st):
    ya, s = c["ya"], c["s"]
    cy, cz = ya + CAM[0], R_AX + CAM[1]
    piv = Matrix.Translation((0.0, cy, cz))
    da = st["slack"] - bg.slack_angle(0.0)
    c["slack"].matrix_basis = piv @ Matrix.Rotation(da, 4, "X") @ piv.inverted()
    c["cam"].matrix_basis = piv @ Matrix.Rotation(st["cam"], 4, "X") @ piv.inverted()
    # the clevis pin at the arm's end; the rod from it to the push plate's middle (on the chamber's axis)
    a = st["slack"]
    pc = np.array([s * bg.CHAMBER_X, cy - bg.SLACK_ARM * math.sin(a), cz + bg.SLACK_ARM * math.cos(a)])
    d = (bg.DIAPH_REST_W - st["stroke"]) - 0.006
    p0 = c["O"] + d * c["A"]
    zdir = (p0 - pc) / np.linalg.norm(p0 - pc)
    xdir = np.array([1.0, 0.0, 0.0])
    ydir = np.cross(zdir, xdir)
    Mr = Matrix(((xdir[0], ydir[0], zdir[0], pc[0]), (xdir[1], ydir[1], zdir[1], pc[1]), (xdir[2], ydir[2], zdir[2], pc[2]),
                 (0.0, 0.0, 0.0, 1.0)))
    c["rod"].matrix_basis = Mr
    c["pin"].matrix_basis = Matrix.Translation(Vector(pc))
    c["pose"] = {"pc": pc, "p0": p0}


def _pose_hero(Bk, c, st, cutaway, air_gain, glow_gain, exhaust) -> dict:
    B = Bk["B"]
    O, U, V, A = c["O"], c["U"], c["V"], c["A"]
    cut = _set_cut(c, cutaway)
    # the shoes about their anchor pins, from the cam's turn
    turns = shoe_turn(st["cam"], Bk["LOBE"])
    for shoe in ("U", "L"):
        sh = c["shoes"][shoe]
        pin = sh["pin"]
        P = Matrix.Translation((0.0, c["ya"] + pin[0], R_AX + pin[1]))
        sh["obj"].matrix_basis = P @ Matrix.Rotation(turns[shoe], 4, "X") @ P.inverted()
    v, f, fm = _sspring_vf(c, {k: turns[k] for k in ("U", "L")})
    refill(c["sspring"], v, f, fm, 60.0)
    # the push plate, the diaphragm, the return spring; the piston and the power spring
    d = bg.DIAPH_REST_W - st["stroke"]
    c["plate"].matrix_basis = Matrix.Translation(Vector(tuple((d - 0.002) * A)))
    v, f, fm = lathe_vf(diaphragm_prof(d), 96)
    refill(c["diaph"], frame(v, O, U, V, A), f, fm)
    v, f, fm = _rspring_vf(d)
    refill(c["rspring"], frame(v, O, U, V, A), f, fm, 60.0)
    pw = st["piston"]
    c["piston"].matrix_basis = Matrix.Translation(Vector(tuple(pw * A)))
    v, f, fm = _pspring_vf(pw)
    refill(c["spring"], frame(v, O, U, V, A), f, fm, 60.0)
    # the air: the service side as full as its air, the spring side as its air holds the piston back
    sa, pa = float(st["service_air"]), float(st["spring_air"])
    v, f, fm = _air_service_vf(d)
    refill(c["air_service"], frame(v, O, U, V, A), f, fm, 60.0)
    v, f, fm = _air_spring_vf(pw)
    refill(c["air_spring"], frame(v, O, U, V, A), f, fm, 60.0)
    gain = air_gain * (1.0 - 0.85 * float(exhaust))
    c["air_service"].hide_render = sa * gain < 0.02 or st["stroke"] < 0.002
    c["air_spring"].hide_render = pa * gain < 0.02
    set_glow(B["air"], 2.2 * gain * max(sa, pa))
    press = float(st["press"]) * glow_gain
    for shoe in ("U", "L"):
        c["shoes"][shoe]["glow"].hide_render = press < 0.02
    set_glow(B["contact"], 9.0 * press)
    return {"stroke": round(st["stroke"], 4), "cam_deg": round(math.degrees(st["cam"]), 2), "press": round(press, 3),
            "shoe_frac": {k: round(turns[k + "_frac"], 3) for k in ("U", "L")}, "cutaway": cut}


WORK = {"loc": (0.42, 0.10, -0.10), "target": (0.84, 0.0, 0.0), "power": 12.0, "spot": math.radians(84.0), "blend": 0.45,
        "radius": 0.03}
# (|x|, along y from the axle, z from the axle's centre): inboard of the drum's open end, a little ahead and below, into the drum


def work_light_matrix(Bk) -> Matrix:
    """The work light's pose in the trailer's frame, its -z at the hero drum."""
    c = Bk["hero"]
    s, ya = c["s"], c["ya"]
    loc = Vector((s * WORK["loc"][0], ya + WORK["loc"][1], R_AX + WORK["loc"][2]))
    tgt = Vector((s * WORK["target"][0], ya + WORK["target"][1], R_AX + WORK["target"][2]))
    q = (tgt - loc).to_track_quat("-Z", "Y")
    return Matrix.Translation(loc) @ q.to_matrix().to_4x4()


def show_hero_detail(Bk, cut_view: bool):
    """The cutaway set shows the cut shield and the insides; elsewhere the whole shield, the insides hidden (they cannot be seen)."""
    c = Bk["hero"]
    c["shield"].hide_render = cut_view
    c["shield_cut"].hide_render = not cut_view
    inside = [c["shoes"][k][n] for k in ("U", "L") for n in ("obj", "glow")] + \
        [c[k] for k in ("sspring", "plate", "diaph", "rspring", "piston", "spring", "air_service", "air_spring")]
    for o in inside:
        o.hide_render = not cut_view
        o.hide_viewport = not cut_view


def groups(Bk) -> dict:
    c = Bk["hero"]
    brake = [o for o, _ in c["housings"]] + [c["slack"], c["cam"], c["rod"], c["pin"], c["shield_cut"]] + \
        [c["shoes"][k]["obj"] for k in ("U", "L")] + [c["plate"], c["diaph"], c["piston"], c["spring"]]
    return {"brake": brake, "chamber": [o for o, _ in c["housings"]] + [c["spring"], c["piston"], c["diaph"], c["plate"]],
            "hero_chamber": [o for o, _ in c["housings"]], "slack": [c["slack"], c["rod"]],
            "shoes": [c["shoes"][k]["obj"] for k in ("U", "L")] + [c["cam"]]}
