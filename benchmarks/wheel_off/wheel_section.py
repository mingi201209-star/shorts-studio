"""EP.62 the cut joint (Blender): the subject's wheel end cut in half through the top stud's axis, in a dark studio of its own far
from the road (wheel_timeline.SEC), for lines 2-4: the nut turning, the stud stretching (a ghost spring, its cut face glowing with the
strain), the clamp's arrows, the stretch beside the tip's old place with two sheets of paper in the gap, the paint between the discs
squashing, the clamp draining away and the discs shifting on their studs.

The section's frame: x along the stud (outboard), z away from the axle (the axle's axis at z = -BC_R), the cut face the plane y = 0
with the solid behind it (y > 0): the cameras stand at y < 0. Origin: the top stud's axis at the drum flange's outer face (u = 0).

The parts: the hub (its flange, the pilot nose, the barrel), the outboard drum, the two wheels' discs (their flat pads and cones;
the rims and the tyres are left out), each disc face painted (four layers in the stack, 0.25 mm each: wheel_model's illustrative
excess, drawn at that true thickness), the stud (rebuilt each frame: stretched between its head and the nut) and its nut and washer
(rebuilt each frame: turned, moved with the stack), four whole studs and nuts round the bolt circle behind the cut, and the bottom
stud cut like the top one. Boolean cuts (exact) make the plates' half; their cut faces take a bright machined material."""
from __future__ import annotations

import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from benchmarks.brake_vanes import vane_set as VS
from benchmarks.doorhandle import door_real as R
from benchmarks.wheel_off import wheel_geom as g
from benchmarks.wheel_off import wheel_model as wm
from benchmarks.wheel_off import wheel_set as S
from benchmarks.wheel_off.wheel_timeline import SEC

AX_Z = -g.BC_R                         # the axle's axis (z) in the section's frame
T_DISC = wm.DISC
PAINT_T = 0.00025                      # a painted face's layer (m): wheel_model.EXCESS_PAINT_MM
PAINT_CREEP = wm.PAINT_CREEP           # the share of it that squashes out
R_MAJOR = wm.D_STUD / 2
PITCH = 0.0015
DEPTH = 0.6134 * PITCH
HOLE_R = 0.013                         # a wheel's or the drum's bolt hole (26 mm): 2 mm clear of the stud all round
KNURL_R = 0.0116
HEAD_R = 0.0165
U_HEAD0 = g.STUD_HEAD                  # the stud head's back face
THREAD0 = 0.004                        # where the threads start (u)
STRETCH_A = g.U_HUB[0]                 # the stretched length runs from under the head to the nut's engagement
GLOW = (1.0, 0.24, 0.02)


# ---------------------------------------------------------------- materials

def materials(M: dict) -> dict:
    """EP.61's studio look: the parts' own surfaces (white wheel paint, dark iron, steel, zinc, rubber), every cut face a flat
    machined grey that reads against them (iron's a darker grey, the tyre's a matte black), the stud's cut face a little brighter:
    the joint's protagonist. Glows are a deep orange at a moderate strength (AgX turns a bright orange into peach: EP.59, EP.61)."""
    X = {}
    X["cut"] = R.pbr("Section face", (0.34, 0.345, 0.36), 0.36, 0.85)
    R.micro(X["cut"], scale=2400.0, bump=0.04, rough_var=0.25, smudge=0.15)
    X["cut_iron"] = R.pbr("Section face iron", (0.20, 0.195, 0.19), 0.45, 0.6)
    R.micro(X["cut_iron"], scale=3000.0, bump=0.05, rough_var=0.25, smudge=0.1)
    X["tyre_cut"] = R.pbr("Section face rubber", (0.032, 0.032, 0.034), 0.85, 0.0)
    R.micro(X["tyre_cut"], scale=1800.0, bump=0.15, rough_var=0.1, smudge=0.1)
    X["paint"] = R.pbr("Section paint", (0.80, 0.80, 0.77), 0.30, 0.0, Coat_Weight=0.4, Coat_Roughness=0.2)
    R.bsdf(X["paint"]).inputs["Emission Color"].default_value = (1.0, 0.62, 0.10, 1.0)
    X["stud_cut"] = _glow_cut("Stud cut")
    X["arrow"] = _emit("Clamp arrow", GLOW, 2.2, alpha=1.0)
    X["spring"] = _emit("Ghost spring", GLOW, 1.4, alpha=0.85)
    X["paper"] = R.pbr("Paper", (0.92, 0.91, 0.88), 0.55, 0.0, Subsurface_Weight=0.3, Subsurface_Radius=(0.0006, 0.0006, 0.0005))
    X["backdrop"] = R.pbr("Studio backdrop", (0.09, 0.092, 0.10), 0.8, 0.0)       # mid-dark: the black tyres stand out against it
    for k in ("hub", "drum", "stud", "nut", "wheel", "tyre"):
        X[k] = M[k]
    return X


def _emit(name, col, strength, alpha=1.0):
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    nt = mt.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*col, 1.0)
    em.inputs["Strength"].default_value = strength
    em.name = "Emission"
    if alpha < 1.0:
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mx = nt.nodes.new("ShaderNodeMixShader")
        mx.inputs[0].default_value = alpha
        mx.name = "Alpha"
        nt.links.new(tr.outputs[0], mx.inputs[1])
        nt.links.new(em.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs["Surface"])
    else:
        nt.links.new(em.outputs[0], out.inputs["Surface"])
    return mt


def _glow_cut(name):
    """The stud's cut face: machined steel that glows orange with the strain (a value node "Strain", 0..1), brightest mid-shank."""
    mt = R.pbr(name, (0.52, 0.51, 0.49), 0.24, 0.9)
    R.micro(mt, scale=2400.0, bump=0.03, rough_var=0.2, smudge=0.1)
    b = R.bsdf(mt)
    nt = mt.node_tree
    v = nt.nodes.new("ShaderNodeValue")
    v.name = "Strain"
    v.outputs[0].default_value = 0.0
    b.inputs["Emission Color"].default_value = (*GLOW, 1.0)
    m = nt.nodes.new("ShaderNodeMath")
    m.operation = "MULTIPLY"
    m.inputs[1].default_value = 0.25
    nt.links.new(v.outputs[0], m.inputs[0])
    nt.links.new(m.outputs[0], b.inputs["Emission Strength"])
    return mt


# ---------------------------------------------------------------- meshes

def set_mesh(o, V, F, fmat=None) -> None:
    """Replace o's mesh: V (n, 3), F a list of faces (any sizes), fmat each face's material index."""
    me = o.data
    me.clear_geometry()
    V = np.asarray(V, np.float32).reshape(-1, 3)
    sizes = np.array([len(f) for f in F], np.int32)
    flat = np.fromiter((i for f in F for i in f), np.int32, int(sizes.sum()))
    if len(V) and len(sizes):
        me.vertices.add(len(V))
        me.vertices.foreach_set("co", V.ravel())
        me.loops.add(len(flat))
        me.loops.foreach_set("vertex_index", flat)
        me.polygons.add(len(sizes))
        me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(np.int32))
        if fmat is not None:
            me.polygons.foreach_set("material_index", np.asarray(fmat, np.int32))
    me.update()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(40.0))


def _new_obj(name, mats, part, parent):
    me = bpy.data.meshes.new(name)
    for m in mats:
        me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.parent = parent
    o["part"] = part
    return o


def thread_r(u, shift=0.0):
    """The stud's radius along its threads (rings: a section through the axis of a 60-degree thread, the helix's slope left out)."""
    ph = ((u - shift) / PITCH) % 1.0
    tri = 1.0 - np.abs(ph - 0.5) * 2.0
    return R_MAJOR - DEPTH + DEPTH * np.clip(tri * 1.25 - 0.08, 0.0, 1.0)


def stud_profile(stretch: float, tip: float):
    """The stud's outline (u, r) from the head's back to the tip, stretched by `stretch` (m) between under the head and the nut's
    engagement (a linear stretch along the shank; the threads past the nut move out by all of it)."""
    us = np.concatenate([[U_HEAD0, U_HEAD0 + 0.0008, STRETCH_A - 0.0004, STRETCH_A, STRETCH_A + 0.0006, -0.0140, -0.0136, -0.0010,
                          THREAD0 - 0.0005],
                         np.arange(THREAD0, tip - 0.0012, PITCH / 12.0), [tip - 0.0012, tip - 0.0002, tip]])
    rs = []
    for u in us:
        if u <= U_HEAD0 + 0.0008:
            r = HEAD_R - 0.0008 + (u - U_HEAD0)
        elif u <= STRETCH_A:
            r = HEAD_R
        elif u <= -0.0140:
            r = KNURL_R
        elif u < THREAD0:
            r = R_MAJOR - 0.0004
        elif u < tip - 0.0012:
            r = float(thread_r(u))
        elif u < tip - 0.0002:
            r = R_MAJOR - DEPTH * 0.6
        else:
            r = R_MAJOR - DEPTH * 1.1
        rs.append(r)
    us = np.asarray(us, float)
    eng = g.U_FACE + g.WASHER_T + 0.25 * g.NUT_H + 4 * PAINT_T
    k = np.clip((us - STRETCH_A) / (eng - STRETCH_A), 0.0, 1.0)
    return us + stretch * k, np.asarray(rs, float)


def half_solid(us, rs, n=64, phase=None, x_axis_z=0.0):
    """A solid of revolution about the x axis cut in half (y >= 0): (u, r) along it, closed at both ends on the axis. Returns
    vertices, faces and each face's material (0 the surface, 1 the cut face)."""
    th = np.linspace(0.0, math.pi, n + 1)
    m = len(us)
    V = np.zeros((m * (n + 1) + 2, 3))
    for i in range(m):
        V[i * (n + 1):(i + 1) * (n + 1)] = np.stack([np.full(n + 1, us[i]), rs[i] * np.sin(th), x_axis_z + rs[i] * np.cos(th)], 1)
    c0, c1 = m * (n + 1), m * (n + 1) + 1
    V[c0] = (us[0], 0.0, x_axis_z)
    V[c1] = (us[-1], 0.0, x_axis_z)
    F, M = [], []
    for i in range(m - 1):
        for j in range(n):
            a = i * (n + 1) + j
            F.append((a, a + n + 1, a + n + 2, a + 1))
            M.append(0)
    for j in range(n):                                          # the end caps (half discs)
        F.append((c0, j, j + 1))
        M.append(0)
        a = (m - 1) * (n + 1)
        F.append((c1, a + j + 1, a + j))
        M.append(0)
    for i in range(m - 1):                                      # the cut face: top edge (th = 0) to bottom edge (th = pi)
        a, b = i * (n + 1), (i + 1) * (n + 1)
        F.append((a, a + n, b + n, b))
        M.append(1)
    return V, F, M


def nut_profile(stretch: float, x0: float):
    """The two-piece flange nut's section (u, r_in) on the stud: the washer's bore, then the hex's threads matching the stud's (they
    turn with it: rings moved by the stretch), from its seat x0."""
    eng = g.U_FACE + g.WASHER_T + 0.25 * g.NUT_H + 4 * PAINT_T
    k = min(1.0, max(0.0, (x0 + g.WASHER_T - STRETCH_A) / (eng - STRETCH_A)))
    us = np.concatenate([[x0, x0 + g.WASHER_T - 1e-5], np.arange(x0 + g.WASHER_T, x0 + g.WASHER_T + g.NUT_H, PITCH / 12.0),
                         [x0 + g.WASHER_T + g.NUT_H]])
    r_in = []
    for u in us:
        if u < x0 + g.WASHER_T:
            r_in.append(0.0122)
        else:
            r_in.append(float(thread_r(u, shift=stretch * k)) + 0.00006)
    return us, np.asarray(r_in)


def half_nut(stretch: float, x0: float, turn_deg: float, n=72):
    """The nut and its washer cut in half (y >= 0), its hex turned by turn_deg, sitting from x0: the hex's outer face follows
    hex_radius at the turned angle, so its cut faces stay on the plane y = 0 (the nut is cut anew each frame)."""
    us, r_in = nut_profile(stretch, x0)
    th = np.linspace(0.0, math.pi, n + 1)
    w0, w1 = x0, x0 + g.WASHER_T
    h0, h1 = w1, w1 + g.NUT_H
    turn = math.radians(turn_deg)

    def r_out(u, t):
        if u < w1 - 1e-6:                                       # the washer: round
            return g.WASHER_R - (0.001 if (u < w0 + 0.001 or u > w1 - 0.001) else 0.0)
        hr = g.hex_radius(np.asarray(t) - turn + math.pi / 2, g.NUT_AF)
        uu = u - h0
        cone = (g.NUT_AF / 2) * 1.02 + (g.NUT_H - uu) * math.tan(math.radians(60.0))
        base = (g.NUT_AF / 2) * 1.02 + uu * math.tan(math.radians(60.0))
        return np.minimum(hr, np.minimum(cone, base))
    # the section's loop at each angle: inner (u up), outer (u down); the outer sampled at the same u as the inner
    rows = []
    for t in th:
        inner = [(u, r) for u, r in zip(us, r_in)]
        outer = [(u, float(r_out(u, t))) for u in us[::-1]]
        rows.append(inner + outer)
    L = len(rows[0])
    V = np.zeros((len(th) * L, 3))
    for j, t in enumerate(th):
        for i, (u, r) in enumerate(rows[j]):
            V[j * L + i] = (u, r * math.sin(t), r * math.cos(t))
    F, M = [], []
    for j in range(n):
        for i in range(L):
            a, b = j * L + i, j * L + (i + 1) % L
            F.append((a, b, b + L, a + L))
            M.append(0)
    m = len(us)
    for j, flip in ((0, False), (n, True)):                       # the two cut faces (th = 0 on top, th = pi below)
        base = j * L
        for i in range(m - 1):
            a, b = base + i, base + i + 1                       # inner u_i, u_i+1
            c, d = base + (L - 1 - (i + 1)), base + (L - 1 - i)  # outer at u_i+1, u_i
            f = (a, b, c, d)
            F.append(f[::-1] if flip else f)
            M.append(1)
    return V, F, M


# ---------------------------------------------------------------- the plates (boolean halves)

STUD_AXES = ((0.0, 0.0), (0.0, 2 * AX_Z)) + tuple((g.BC_R * math.sin(math.radians(phi)), AX_Z + g.BC_R * math.cos(math.radians(phi)))
                                                 for phi in (36.0, 72.0, 108.0, 144.0))   # (y, z) of every stud in the half (the paint's holes)


def _bool_half(name, prof, mats, part, parent, holes=((0.0, 0.0), (0.0, 2 * AX_Z)), hole_r=HOLE_R, n=192, u_span=(-0.4, 0.4)):
    """A plate of revolution about the axle (its (r, u) profile, a closed loop) cut in half at y = 0 with its bolt holes at the cut
    (holes: (y, z) of their axes); the cut faces take material 1."""
    V, F = g.revolve(prof, n=n)
    a = math.pi / n                                             # half a step round: no vertex on the cut plane
    ca, sa = math.cos(a), math.sin(a)
    V = np.stack([V[:, 0], V[:, 1] * ca - V[:, 2] * sa, V[:, 1] * sa + V[:, 2] * ca], 1)
    V[:, 2] += AX_Z
    o = S.obj(name, (V, F), mats, part, parent=parent, sharp=35.0)
    cutters = []
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    me = bpy.data.meshes.new(f"{name} cutter")
    bm.to_mesh(me)
    bm.free()
    box = bpy.data.objects.new(me.name, me)
    bpy.context.collection.objects.link(box)
    box.matrix_world = Matrix.Translation((0.0, -0.5, AX_Z)) @ Matrix.Diagonal((4.0, 1.0, 2.0, 1.0))
    cutters.append(box)
    for y, z in holes:
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=64, radius1=hole_r, radius2=hole_r, depth=u_span[1] - u_span[0])
        me = bpy.data.meshes.new(f"{name} hole")
        bm.to_mesh(me)
        bm.free()
        co = bpy.data.objects.new(me.name, me)
        bpy.context.collection.objects.link(co)
        co.matrix_world = Matrix.Translation(((u_span[0] + u_span[1]) / 2, y, z)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
        cutters.append(co)
    o.parent = None                                             # (cut at the world's origin, where the cutters are: a new parent's
    o.matrix_basis = Matrix.Identity(4)                         # world matrix is not evaluated yet, and the cut would miss it)
    for co in cutters:
        md = o.modifiers.new(co.name, "BOOLEAN")
        md.operation, md.solver, md.object = "DIFFERENCE", "EXACT", co
    dg = bpy.context.evaluated_depsgraph_get()
    new = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    old = o.data
    o.modifiers.clear()
    o.data = new
    bpy.data.meshes.remove(old)
    for co in cutters:
        bpy.data.objects.remove(co)
    me = o.data
    while len(me.materials) < len(mats):
        me.materials.append(mats[len(me.materials)])
    nrm = np.zeros(3 * len(me.polygons))
    me.polygons.foreach_get("normal", nrm)
    cen = np.zeros(3 * len(me.polygons))
    me.polygons.foreach_get("center", cen)
    nrm, cen = nrm.reshape(-1, 3), cen.reshape(-1, 3)
    mi = np.where((nrm[:, 1] < -0.98) & (np.abs(cen[:, 1]) < 1e-5), 1, 0).astype(np.int32)
    me.polygons.foreach_set("material_index", mi)
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(35.0))
    o.parent = parent
    o.matrix_parent_inverse = Matrix.Identity(4)
    o.matrix_basis = Matrix.Identity(4)
    return o


def tyre_section():
    """The tyre's section as a closed loop (r, w): the outer skin (wheel_geom.tyre_profile, its four grooves cut into the tread as
    rings) and the inner liner under it: 26 mm under the tread, 11 mm in the sidewalls, 24 mm at the beads. The liner is the skin
    pulled in toward the section's middle (the section is star-shaped round it), so it can never cross itself as an offset along
    the normals did at the tread's shoulders."""
    P = np.array(g.tyre_profile(), float)
    C = np.array([0.40, 0.0])
    inner = []
    for q in P:
        d = np.linalg.norm(q - C)
        th = float(np.interp(q[0], [g.R_BEAD, g.R_BEAD + 0.05, 0.44, 0.48, 0.51], [0.024, 0.012, 0.011, 0.024, 0.026]))
        inner.append(C + (q - C) * (1.0 - th / d))
    outer = []
    for r, w in P:
        if abs(w) <= 0.107:
            for gc in g.GROOVES:
                cut = min(1.0, max(0.0, (g.GROOVE_W / 2 + 0.0012 - abs(w - gc)) / 0.0024))
                r -= g.GROOVE_D * cut
        outer.append((float(r), float(w)))
    loop = outer + [(float(r), float(w)) for r, w in reversed(inner)]
    return loop + [loop[0]]


def _pad(lo, hi, r0, r1):
    """A paint layer's ring (r, u) from lo to hi (a closed loop)."""
    return [(r0, lo), (r1, lo), (r1, hi), (r0, hi), (r0, lo)]


def build(M: dict, X: dict | None = None) -> dict:
    """The cut joint and its studio under an empty at SEC. Returns the objects, the groups the timeline names and the moving parts."""
    X = X or materials(M)
    root = S.empty("Section", mb=Matrix.Translation(SEC))
    out = {"root": root, "X": X, "objs": []}
    cut_steel, cut_iron = X["cut"], X["cut_iron"]
    out["hub"] = _bool_half("Section hub", g.hub_profile() + [(0.0001, g.HUBCAP_U[0]), (0.0001, -0.30), g.hub_profile()[0]],
                            [X["hub"], cut_iron], "sec_hub", root, hole_r=KNURL_R - 0.00005)
    out["drum"] = _bool_half("Section drum", g.drum_profile(), [X["drum"], cut_iron], "sec_drum", root)
    disc = g.disc_profile()
    # the discs, each from its own back face; the inner one flipped (its cone inboard round the drum): built at their seats with no
    # paint, moved each frame by the paint's thickness (empties)
    out["disc_in_e"] = S.empty("Section inner disc", parent=root)
    out["disc_out_e"] = S.empty("Section outer disc", parent=root)
    din = _bool_half("Section inner disc mesh", [(r, T_DISC - w) for r, w in disc], [X["wheel"], cut_steel], "sec_disc", root)
    dout = _bool_half("Section outer disc mesh", [(r, w) for r, w in disc], [X["wheel"], cut_steel], "sec_disc", root)
    din.parent, dout.parent = out["disc_in_e"], out["disc_out_e"]
    out["disc_in"], out["disc_out"] = din, dout
    # the rims and the tyres (the whole dual wheel cut in half: the wide shot reads as a wheel), each on its disc's empty: the outer
    # wheel's rim centre OFFSET outboard of its disc's back face, the flipped inner wheel's OFFSET inboard of its back face
    tyre = tyre_section()
    for e, side, u0 in ((out["disc_out_e"], 1.0, g.OFFSET), (out["disc_in_e"], -1.0, T_DISC - g.OFFSET)):
        nm = "outer" if side > 0 else "inner"
        rim = _bool_half(f"Section {nm} rim", [(r, u0 + side * w) for r, w in g.rim_profile()], [X["wheel"], cut_steel], "sec_rim",
                         root, holes=())
        ty = _bool_half(f"Section {nm} tyre", [(r, u0 + side * w) for r, w in tyre], [X["tyre"], X["tyre_cut"]], "sec_tyre", root,
                        holes=())
        rim.parent, ty.parent = e, e
        out[f"rim_{nm}"], out[f"tyre_{nm}"] = rim, ty
    # the paint: four layers, one on each disc face in the stack (scaled in u each frame from their inner faces)
    out["paint"] = []
    for k in range(4):
        e = S.empty(f"Section paint {k}", parent=root)
        p = _bool_half(f"Section paint layer {k}", _pad(0.0, 1.0, g.PILOT_R + 0.0005, 0.176), [X["paint"], X["paint"]], "sec_paint", e,
                       holes=STUD_AXES, u_span=(-0.5, 1.5))
        p.parent = e
        out["paint"].append(e)
    # the top and bottom studs and nuts, rebuilt each frame; the four whole ones behind the cut
    out["stud"] = _new_obj("Section stud", [X["stud"], X["stud_cut"]], "sec_stud", root)
    out["stud_b"] = _new_obj("Section stud bottom", [X["stud"], X["stud_cut"]], "sec_stud", root)
    out["nut"] = _new_obj("Section nut", [X["nut"], X["cut"]], "sec_nut", root)
    out["nut_b"] = _new_obj("Section nut bottom", [X["nut"], X["cut"]], "sec_nut", root)
    out["whole"] = []
    for k, phi in enumerate((36.0, 72.0, 108.0, 144.0)):
        a = math.radians(phi)
        y, z = g.BC_R * math.sin(a), AX_Z + g.BC_R * math.cos(a)
        st = S._inst(f"Section whole stud {k}", "stud", lambda: S._stud_mesh(M), root, Matrix.Translation((0.0, y, z)), "sec_stud")
        nu = S._inst(f"Section whole nut {k}", "nut", lambda: S.obj("Nut", g.nut_mesh(), [M["nut"]], "nut", sharp=25.0), root,
                     Matrix.Translation((S.NUT_U, y, z)), "sec_nut")
        out["whole"].append((st, nu, y, z))
    # the drawn-in-3D pieces: the clamp's arrows (flat, just in front of the cut), the ghost spring, two sheets of paper
    out["arrows"] = _new_obj("Section clamp arrows", [X["arrow"]], "graphic", root)
    out["spring"] = _new_obj("Section ghost spring", [X["spring"]], "graphic", root)
    out["papers"] = []
    for k in range(2):
        pv, pf = _box((0.0, -0.0004, 0.0), (0.0001, 0.0004, 0.012))           # (thin in y: inside the macro's depth of field)
        o = _new_obj(f"Section paper {k}", [X["paper"]], "graphic", root)
        set_mesh(o, pv, pf)
        out["papers"].append(o)
    out["lights"] = studio_lights(root)
    out["backdrop"] = backdrop(root, X)
    out["objs"] = [o for o in root.children_recursive]
    return out


def _box(lo, hi):
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    V = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return V, F


def studio_lights(root) -> list:
    """A warm key from the front left above, a cool rim from behind the right, a soft fill low in front, a top light: none seen by
    the camera. Far enough (1.2-1.8 m) to light the whole cut wheel evenly; about 5 W/m2 of key on it (EP.61's studio)."""
    out = []
    aim = Vector((0.0, 0.0, -0.08))
    for name, loc, size, energy, col in (("Key", (-0.9, -1.2, 0.9), 0.9, 48.0, (1.0, 0.92, 0.84)),
                                         ("Rim", (1.1, 0.9, 0.8), 0.7, 34.0, (0.78, 0.86, 1.0)),
                                         ("Fill", (0.4, -1.5, -0.5), 1.4, 7.0, (0.95, 0.96, 1.0)),
                                         ("Top", (0.05, -0.35, 1.2), 0.8, 6.0, (1.0, 0.97, 0.92))):
        L = bpy.data.lights.new(f"Section {name}", "AREA")
        L.size = size
        L.energy = energy
        L.color = col
        o = bpy.data.objects.new(f"Section {name}", L)
        bpy.context.collection.objects.link(o)
        o.parent = root
        o.location = loc
        o.rotation_mode = "QUATERNION"
        o.rotation_quaternion = (aim - Vector(loc)).to_track_quat("-Z", "Y")
        o.visible_camera = False
        out.append(o)
    return out


def backdrop(root, X):
    """A dark cyclorama round the joint (a sphere, inside out), far enough to stay soft behind the depth of field."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=3.2)
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    me = bpy.data.meshes.new("Section backdrop")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(X["backdrop"])
    o = bpy.data.objects.new("Section backdrop", me)
    bpy.context.collection.objects.link(o)
    o.parent = root
    o["part"] = "graphic"
    return o


# ---------------------------------------------------------------- one frame

def stack(sec: dict) -> dict:
    """The stack's stations (u, m) for a state: the paint's thickness after the settling, the discs' seats, the washer's seat and the
    nut's (with the clamp gone, the stud springs back and a gap opens under the washer)."""
    squash = min(1.0, sec["settle"] / (4 * PAINT_T * 1e3 * PAINT_CREEP))
    p = PAINT_T * (1.0 - PAINT_CREEP * squash)
    s = {"p": p, "paint": [], "disc_in": p, "disc_out": 3 * p + T_DISC}
    s["paint"] = [(0.0, p), (p + T_DISC, 2 * p + T_DISC), (2 * p + T_DISC, 3 * p + T_DISC), (3 * p + 2 * T_DISC, 4 * p + 2 * T_DISC)]
    face = 4 * p + 2 * T_DISC                                   # the outer disc's painted face
    s["washer"] = face + sec["gap_mm"] * 1e-3
    s["stretch"] = sec["stretch_mm"] * 1e-3
    return s


def _spring(c, length, r=0.0145, wire=0.0011, coils=9, n=24, per=36):
    """A coil spring's tube along x from c: the ghost spring."""
    t = np.linspace(0.0, 1.0, coils * per + 1)
    P = np.stack([c[0] + length * t, r * np.sin(2 * math.pi * coils * t), c[2] + r * np.cos(2 * math.pi * coils * t)], 1)
    V, F = [], []
    for i, p in enumerate(P):
        d = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]
        d /= np.linalg.norm(d)
        e1 = np.cross(d, (1.0, 0.0, 0.0))
        if np.linalg.norm(e1) < 1e-6:
            e1 = np.cross(d, (0.0, 0.0, 1.0))
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(d, e1)
        for k in range(n):
            a = 2 * math.pi * k / n
            V.append(p + wire * (math.cos(a) * e1 + math.sin(a) * e2))
    for i in range(len(P) - 1):
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            F.append((a, b, b + n, a + n))
    return V, F


def _arrows(st, length: float):
    """The clamp's arrows on the cut plane (just in front of it): two press the stack from the nut's side, two from the head's."""
    if length < 0.02:
        return [], []
    V, F = [], []
    y = -0.0012
    for z in (0.030, -0.030):
        for x_tip, sgn in ((st["washer"] + 0.0010, -1), (g.U_HUB[0] - 0.0010, 1)):
            L = 0.018 * length + 0.004
            x_tail = x_tip - sgn * L
            w, hw, hl = 0.0016, 0.0042, min(0.006, L * 0.6)
            b = len(V)
            xs = (x_tail, x_tip - sgn * hl, x_tip)
            q = [(xs[0], z - w), (xs[1], z - w), (xs[1], z - hw), (xs[2], z), (xs[1], z + hw), (xs[1], z + w), (xs[0], z + w)]
            V += [(x, y, zz) for x, zz in q]
            F += [(b, b + 1, b + 5, b + 6), (b + 1, b + 2, b + 3, b + 4, b + 5)]
    return V, F


def place(sec: dict, Sx: dict) -> dict:
    """The joint for one frame's state (the timeline's "sec"); returns the overlay's points (world)."""
    st = stack(sec)
    p = st["p"]
    Sx["disc_in_e"].matrix_basis = Matrix.Translation((st["disc_in"] - 0.0, 0.0, 0.0))
    Sx["disc_out_e"].matrix_basis = Matrix.Translation((st["disc_out"], 0.0, 0.0))
    shift = sec.get("shift", 0.0) * 0.0015                      # the discs sliding on their studs (m, up and down: the holes' 1.9 mm play)
    for e in (Sx["disc_in_e"], Sx["disc_out_e"]):
        e.matrix_basis = Matrix.Translation((0.0, 0.0, shift)) @ e.matrix_basis
    for e, (lo, hi) in zip(Sx["paint"], st["paint"]):
        e.matrix_basis = Matrix.Translation((lo, 0.0, shift)) @ Matrix.Diagonal((max(1e-6, hi - lo), 1.0, 1.0, 1.0))
    tip = g.STUD_TIP + 4 * PAINT_T
    us, rs = stud_profile(st["stretch"], tip)
    V, F, Mi = half_solid(us, rs, n=64)
    set_mesh(Sx["stud"], V, F, Mi)
    Vb = np.asarray(V).copy()
    Vb[:, 2] += 2 * AX_Z
    set_mesh(Sx["stud_b"], Vb, F, Mi)
    V, F, Mi = half_nut(st["stretch"], st["washer"], sec["turn"])
    set_mesh(Sx["nut"], V, F, Mi)
    Vb = np.asarray(V).copy()
    Vb[:, 2] += 2 * AX_Z
    set_mesh(Sx["nut_b"], Vb, F, Mi)
    for stud, nut, y, z in Sx["whole"]:
        nut.matrix_basis = Matrix.Translation((st["washer"], y, z))
    Sx["X"]["stud_cut"].node_tree.nodes["Strain"].outputs[0].default_value = sec["clamp"]
    R.bsdf(Sx["X"]["paint"]).inputs["Emission Strength"].default_value = 0.5 * sec.get("paint_glow", 0.0)   # (AgX keeps it orange)
    V, F = _arrows(st, sec["arrows"])
    set_mesh(Sx["arrows"], V, F)
    Sx["arrows"].hide_render = not F
    on = sec["spring"]
    if on > 0.01:
        L = (st["washer"] + 0.5 * g.WASHER_T - g.U_HUB[0]) * (1.0 + 0.35 * sec["spring_ext"])
        V, F = _spring((g.U_HUB[0], 0.0, 0.0), L)
        set_mesh(Sx["spring"], V, F)
        Sx["spring"].hide_render = False
        Sx["X"]["spring"].node_tree.nodes["Alpha"].inputs[0].default_value = 0.85 * on
    else:
        Sx["spring"].hide_render = True
    tip_now = us[-1]
    pp = sec["paper"]
    for k, o in enumerate(Sx["papers"]):
        if pp < 0.01:
            o.hide_render = True
            continue
        o.hide_render = False
        x0 = tip - st["stretch"] * 0.0 + 0.00002 + k * 0.000105
        z0 = R_MAJOR + 0.0004 + (1.0 - pp) * (0.030 + 0.012 * k)
        o.matrix_basis = Matrix.Translation((x0 + 0.0, 0.0, z0))
    w = Vector(SEC)
    pts = {"nut": w + Vector((st["washer"] + g.WASHER_T + g.NUT_H / 2, -0.001, 0.0)),
           "nut_lr": [w + Vector((st["washer"] - 0.004, -0.001, 0.024)), w + Vector((st["washer"] + g.WASHER_T + g.NUT_H + 0.004, -0.001, -0.024))],
           "threads": [w + Vector((u, -0.0008, float(thread_r(u)) + 0.0004)) for u in np.linspace(st["washer"] + g.WASHER_T + 0.002,
                                                                                              st["washer"] + g.WASHER_T + g.NUT_H - 0.002, 14)],
           "gap": [w + Vector((tip, -0.0004, R_MAJOR + 0.0015)), w + Vector((tip_now, -0.0004, R_MAJOR + 0.0015)),
                   w + Vector((tip, -0.0004, -R_MAJOR - 0.0015)), w + Vector((tip_now, -0.0004, -R_MAJOR - 0.0015))],
           "ghost": [w + Vector((tip, -0.0004, z)) for z in np.linspace(-R_MAJOR + 0.002, R_MAJOR + 0.004, 12)],
           "discs": [w + Vector((T_DISC + 2 * p, -0.001, 0.026 + shift)), w + Vector((T_DISC + 2 * p, -0.001, -0.026 + shift))],
           "torque": [w + Vector((st["washer"] + g.WASHER_T + g.NUT_H, -0.001, 0.0))]}
    return {k: ([np.array(q) for q in v] if isinstance(v, list) else np.array(v)) for k, v in pts.items()}
