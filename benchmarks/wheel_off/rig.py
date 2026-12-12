"""EP.62 rig (Blender): a white 53 ft dry van behind a red conventional sleeper tractor, built to the layout in wheel_geom (the rig's
frame: x across, +x its right side; y forward, the trailer's rear doors at y = 0; z up from the road).

- The trailer: smooth white composite sides with their seams and rivet lines, aluminium rails, the roof, the front wall, the rear
  frame and its two swing doors (hinges, lock rods, cams), the floor's crossmembers, the sliding tandem (its rails, hangers, trailing
  arms, air springs, shocks, brake chambers, axles), the landing gear, mud flaps, the rear guard, the lamps and the red-and-white
  conspicuity tape. No lettering anywhere.
- The tractor: the hood (a loft, its wheel arches cut), the grille and its bars, the headlamps, the bumper, the cab (its windshield,
  side windows, door seams, mirrors), the high-roof sleeper and its fairing, the side extenders, the fuel tanks, the steps, the battery
  box, the frame, the fifth wheel, the quarter fenders, mud flaps, one stack, the five roof lamps; steer and drive wheel ends.

Every mesh carries "part": trailer, tractor, glass, lamp, flap, susp (the trailer's running gear), frame (the tractor's), and the
wheel ends' own parts (wheel_set.wheel_end)."""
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

L, W, H = g.TRAILER_L, g.TRAILER_W, g.TRAILER_H


# ------------------------------------------------------------------------------------------------ mesh helpers

def _finish(name, bm, mats, part, parent=None, mb=None, smooth=True, sharp=30.0):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    if parent is not None:
        o.parent = parent
    if mb is not None:
        o.matrix_basis = mb
    o["part"] = part
    if smooth:
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(sharp))
    return o


def boxes(name, specs, mat, part, parent=None, r=0.0, seg=2, mb=None):
    """Many boxes as one mesh: each spec (lo, hi) or (lo, hi, M) with M a 4x4 matrix applied to that box; edges rounded by r."""
    bm = bmesh.new()
    for sp in specs:
        lo, hi = sp[0], sp[1]
        geom = bmesh.ops.create_cube(bm, size=1.0)
        for v in geom["verts"]:
            v.co = Vector(((lo[i] + hi[i]) / 2 + v.co[i] * (hi[i] - lo[i]) for i in range(3)))
            if len(sp) > 2:
                v.co = sp[2] @ v.co
    if r > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=r, segments=seg, profile=0.5, affect="EDGES", clamp_overlap=True)
    return _finish(name, bm, [mat], part, parent, mb, sharp=30.0)


def cyls(name, specs, mat, part, parent=None, seg=24, r_bevel=0.0):
    """Many cylinders as one mesh: each spec (centre, axis, radius, length)."""
    bm = bmesh.new()
    for c, ax, r, ln in specs:
        geom = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=ln)
        q = Vector(ax).normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
        M = Matrix.Translation(Vector(c)) @ q
        for v in geom["verts"]:
            v.co = M @ v.co
    if r_bevel > 0:
        sharp = [e for e in bm.edges if e.calc_face_angle(0.0) > math.radians(60)]
        bmesh.ops.bevel(bm, geom=sharp, offset=r_bevel, segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
    return _finish(name, bm, [mat], part, parent, sharp=40.0)


def loft(name, sections, mats, part, parent=None, cap=(True, True), sharp=35.0):
    """A closed surface through cross-sections (each an (n, 3) loop, same n), its two ends capped."""
    P = np.asarray(sections, float)
    m, n, _ = P.shape
    bm = bmesh.new()
    vs = [[bm.verts.new(tuple(P[i, j])) for j in range(n)] for i in range(m)]
    for i in range(m - 1):
        for j in range(n):
            bm.faces.new((vs[i][j], vs[i][(j + 1) % n], vs[i + 1][(j + 1) % n], vs[i + 1][j]))
    if cap[0]:
        bm.faces.new(list(reversed(vs[0])))
    if cap[1]:
        bm.faces.new(vs[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _finish(name, bm, mats, part, parent, sharp=sharp)


def extrude_x(name, prof, x0, x1, mat, part, parent=None, bevel=0.0, seg=3):
    """A (y, z) outline extruded across x from x0 to x1, its edges rounded by bevel (baked)."""
    bm = bmesh.new()
    a = [bm.verts.new((x0, y, z)) for y, z in prof]
    b = [bm.verts.new((x1, y, z)) for y, z in prof]
    n = len(prof)
    for i in range(n):
        bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(list(reversed(a)))
    bm.faces.new(b)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=seg, profile=0.5, affect="EDGES", clamp_overlap=True)
    return _finish(name, bm, [mat], part, parent, sharp=35.0)


def sheet_y(name, outline, y0, y1, mat, part, parent=None, bevel=0.0):
    """A flat (x, z) outline extruded along y (a panel facing y)."""
    bm = bmesh.new()
    a = [bm.verts.new((x, y0, z)) for x, z in outline]
    b = [bm.verts.new((x, y1, z)) for x, z in outline]
    n = len(outline)
    for i in range(n):
        bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(list(reversed(a)))
    bm.faces.new(b)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
    return _finish(name, bm, [mat], part, parent, sharp=35.0)


def rrect(w, h, r, n=6):
    """A rounded rectangle's outline (centred), counter-clockwise."""
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0.0), (-w / 2 + r, h / 2 - r, 90.0), (-w / 2 + r, -h / 2 + r, 180.0), (w / 2 - r, -h / 2 + r, 270.0)):
        for k in range(n + 1):
            a = math.radians(a0 + 90.0 * k / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def boolean_cut(o, cutters, mat_index=None):
    """Exact boolean differences, baked; the cutters removed. The cut faces take the cutter's material (transfer)."""
    for i, co in enumerate(cutters):
        md = o.modifiers.new(f"cut {i}", "BOOLEAN")
        md.operation, md.solver, md.object = "DIFFERENCE", "EXACT", co
        md.material_mode = "TRANSFER"
    dg = bpy.context.evaluated_depsgraph_get()
    new = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    old = o.data
    o.modifiers.clear()
    o.data = new
    bpy.data.meshes.remove(old)
    for co in cutters:
        bpy.data.objects.remove(co)
    o.data.shade_smooth()
    o.data.set_sharp_from_angle(angle=math.radians(35))
    return o


# ------------------------------------------------------------------------------------------------ materials

def _mix_rgb(mt, fac, a, b):
    mx = S._n(mt, "ShaderNodeMix", data_type="RGBA")
    mx.inputs[6].default_value = (*a, 1)
    mx.inputs[7].default_value = (*b, 1)
    S._l(mt, fac, mx.inputs[0])
    return mx.outputs[2]


def trailer_white(name="Trailer white"):
    """The van's smooth white composite sides: a soft satin, vertical seams every 1.22 m with rivet lines, road grime rising from the
    bottom rail in streaks (world z), faint water marks."""
    mt = R.pbr(name, (0.80, 0.80, 0.78), 0.33, 0.0, Coat_Weight=0.2, Coat_Roughness=0.2)
    b = R.bsdf(mt)
    tc = S._n(mt, "ShaderNodeTexCoord")
    sep = S._n(mt, "ShaderNodeSeparateXYZ")
    S._l(mt, tc.outputs["Object"], sep.inputs[0])
    # seams: |frac(y / 1.22) - 0.5| close to 0.5 -> a groove; rivets every 0.1 m on each side of it
    yy = S._n(mt, "ShaderNodeMath", operation="DIVIDE")
    yy.inputs[1].default_value = 1.22
    S._l(mt, sep.outputs["Y"], yy.inputs[0])
    fr = S._n(mt, "ShaderNodeMath", operation="FRACT")
    S._l(mt, yy.outputs[0], fr.inputs[0])
    d = S._n(mt, "ShaderNodeMath", operation="PINGPONG")
    d.inputs[1].default_value = 0.5
    S._l(mt, fr.outputs[0], d.inputs[0])                                # 0 at the seam, 0.5 midway
    groove = S._n(mt, "ShaderNodeMapRange")
    groove.inputs["From Min"].default_value, groove.inputs["From Max"].default_value = 0.0, 0.0035
    groove.inputs["To Min"].default_value, groove.inputs["To Max"].default_value = 0.0, 1.0
    S._l(mt, d.outputs[0], groove.inputs["Value"])
    riv = S._n(mt, "ShaderNodeTexVoronoi", Scale=1.0)
    rv = S._n(mt, "ShaderNodeCombineXYZ")
    zz = S._n(mt, "ShaderNodeMath", operation="MULTIPLY")
    zz.inputs[1].default_value = 10.0
    S._l(mt, sep.outputs["Z"], zz.inputs[0])
    yv = S._n(mt, "ShaderNodeMath", operation="MULTIPLY")
    yv.inputs[1].default_value = 1.0 / 1.22 * 2.0
    S._l(mt, sep.outputs["Y"], yv.inputs[0])
    S._l(mt, yv.outputs[0], rv.inputs["X"])
    S._l(mt, zz.outputs[0], rv.inputs["Y"])
    bump_h = S._n(mt, "ShaderNodeMath", operation="MULTIPLY")
    S._l(mt, groove.outputs["Result"], bump_h.inputs[0])
    bump_h.inputs[1].default_value = 1.0
    bp = S._n(mt, "ShaderNodeBump", Strength=0.6, Distance=0.002)
    S._l(mt, bump_h.outputs[0], bp.inputs["Height"])
    # grime: noise stretched vertically, stronger low
    co2 = S._n(mt, "ShaderNodeMapping")
    co2.inputs["Scale"].default_value = (6.0, 6.0, 0.6)
    S._l(mt, tc.outputs["Object"], co2.inputs["Vector"])
    streak = S._n(mt, "ShaderNodeTexNoise", Scale=3.0, Detail=8.0, Roughness=0.6)
    S._l(mt, co2.outputs["Vector"], streak.inputs["Vector"])
    low = S._n(mt, "ShaderNodeMapRange")
    low.inputs["From Min"].default_value, low.inputs["From Max"].default_value = 2.3, 1.3
    S._l(mt, sep.outputs["Z"], low.inputs["Value"])
    st = S._n(mt, "ShaderNodeMapRange")
    st.inputs["From Min"].default_value, st.inputs["From Max"].default_value = 0.45, 0.75
    S._l(mt, streak.outputs["Fac"], st.inputs["Value"])
    gm = S._n(mt, "ShaderNodeMath", operation="MULTIPLY", use_clamp=True)
    S._l(mt, low.outputs["Result"], gm.inputs[0])
    S._l(mt, st.outputs["Result"], gm.inputs[1])
    gm2 = S._n(mt, "ShaderNodeMath", operation="MULTIPLY")
    gm2.inputs[1].default_value = 0.55
    S._l(mt, gm.outputs[0], gm2.inputs[0])
    col = _mix_rgb(mt, gm2.outputs[0], (0.80, 0.80, 0.78), (0.33, 0.29, 0.24))
    seam_dark = S._n(mt, "ShaderNodeMix", data_type="RGBA")
    S._l(mt, col, seam_dark.inputs[6])
    seam_dark.inputs[7].default_value = (0.55, 0.55, 0.54, 1)
    inv = S._n(mt, "ShaderNodeMath", operation="SUBTRACT")
    inv.inputs[0].default_value = 1.0
    S._l(mt, groove.outputs["Result"], inv.inputs[1])
    sd = S._n(mt, "ShaderNodeMath", operation="MULTIPLY")
    sd.inputs[1].default_value = 0.6
    S._l(mt, inv.outputs[0], sd.inputs[0])
    S._l(mt, sd.outputs[0], seam_dark.inputs[0])
    S._l(mt, seam_dark.outputs[2], b.inputs["Base Color"])
    S._l(mt, bp.outputs["Normal"], b.inputs["Normal"])
    return mt


def tape(name="Conspicuity tape"):
    """DOT-C2 retroreflective tape: 7 in red, 11 in white, along the object's x or y (whichever is longer is the caller's choice
    of the "Along" coordinate)."""
    mt = R.pbr(name, (0.8, 0.8, 0.8), 0.18, 0.0, Coat_Weight=0.8, Coat_Roughness=0.05)
    b = R.bsdf(mt)
    tc = S._n(mt, "ShaderNodeTexCoord")
    sep = S._n(mt, "ShaderNodeSeparateXYZ")
    S._l(mt, tc.outputs["Object"], sep.inputs[0])
    add = S._n(mt, "ShaderNodeMath", operation="ADD")
    S._l(mt, sep.outputs["X"], add.inputs[0])
    S._l(mt, sep.outputs["Y"], add.inputs[1])
    dv = S._n(mt, "ShaderNodeMath", operation="DIVIDE")
    dv.inputs[1].default_value = 0.4572
    S._l(mt, add.outputs[0], dv.inputs[0])
    fr = S._n(mt, "ShaderNodeMath", operation="FRACT")
    S._l(mt, dv.outputs[0], fr.inputs[0])
    lt = S._n(mt, "ShaderNodeMath", operation="LESS_THAN")
    lt.inputs[1].default_value = 7.0 / 18.0
    S._l(mt, fr.outputs[0], lt.inputs[0])
    c = _mix_rgb(mt, lt.outputs[0], (0.85, 0.85, 0.83), (0.62, 0.015, 0.012))
    S._l(mt, c, b.inputs["Base Color"])
    return mt


def rig_materials(M: dict) -> dict:
    M["van"] = trailer_white()
    M["rail"] = VS.coated("Aluminium rail", (0.78, 0.78, 0.77), rough=0.28, metal=1.0, flake=False)
    M["steel"] = VS.painted_casting("Chassis black", (0.022, 0.022, 0.024), rough=0.5, coat=0.1)
    M["tape"] = tape()
    M["red_lens"] = R.pbr("Red lens", (0.55, 0.01, 0.008), 0.08, 0.0, Transmission_Weight=0.6, Coat_Weight=1.0, Coat_Roughness=0.02)
    M["amber_lens"] = R.pbr("Amber lens", (0.95, 0.35, 0.01), 0.08, 0.0, Transmission_Weight=0.6, Coat_Weight=1.0,
                            Coat_Roughness=0.02)
    M["clear_lens"] = R.pbr("Headlamp lens", (0.95, 0.95, 0.95), 0.02, 0.0, Transmission_Weight=1.0, IOR=1.5)
    M["rubber"] = R.pbr("Rubber", (0.025, 0.025, 0.026), 0.7, 0.0)
    M["paint"] = R.car_paint("Tractor red", (0.33, 0.012, 0.014))
    M["chrome"] = R.pbr("Chrome", (0.92, 0.92, 0.93), 0.06, 1.0)
    M["polished"] = R.pbr("Polished aluminium", (0.90, 0.89, 0.87), 0.14, 1.0)
    M["tread"] = VS.coated("Tread plate", (0.75, 0.75, 0.74), rough=0.35, metal=1.0, flake=False)
    M["cab_glass"] = R.glass("Cab glass", tint=0.10)
    M["mirror"] = R.pbr("Mirror", (0.9, 0.9, 0.9), 0.02, 1.0)
    M["plastic"] = R.pbr("Black plastic", (0.03, 0.03, 0.032), 0.45, 0.0)
    M["grille"] = R.pbr("Grille black", (0.012, 0.012, 0.013), 0.5, 0.3)
    M["seam"] = R.pbr("Seam", (0.02, 0.006, 0.006), 0.6, 0.0)
    return M


# ------------------------------------------------------------------------------------------------ the trailer

def trailer(M, parent=None, mb=None, indicators=False, wheel_ends=True) -> dict:
    """The 53 ft van and its tandem; returns the root, the wheel ends by name ("trailer1"/"trailer2" x "L"/"R") and the parts."""
    root = S.empty("Trailer", parent=parent, mb=mb or Matrix.Identity(4))
    out = {"root": root, "ends": {}}
    hw = W / 2
    # the box
    z_rail0, z_rail1 = 1.10, 1.33
    boxes("Van sides", [((-hw + 0.004, 0.10, z_rail1), (-hw + 0.030, L - 0.10, 3.99)),
                        ((hw - 0.030, 0.10, z_rail1), (hw - 0.004, L - 0.10, 3.99))], M["van"], "trailer", root)
    boxes("Bottom rails", [((-hw, 0.0, z_rail0), (-hw + 0.06, L, z_rail1)), ((hw - 0.06, 0.0, z_rail0), (hw, L, z_rail1))],
          M["rail"], "trailer", root, r=0.008)
    tp = boxes("Tape sides", [((-hw - 0.0012, 0.45, 1.175), (-hw + 0.002, L - 0.45, 1.225)),
                              ((hw - 0.002, 0.45, 1.175), (hw + 0.0012, L - 0.45, 1.225))], M["tape"], "trailer", root)
    boxes("Top rails", [((-hw, 0.0, 3.99), (-hw + 0.07, L, H)), ((hw - 0.07, 0.0, 3.99), (hw, L, H))], M["rail"], "trailer", root,
          r=0.012)
    boxes("Roof", [((-hw + 0.07, 0.10, H - 0.03), (hw - 0.07, L - 0.10, H - 0.005))], M["van"], "trailer", root)
    boxes("Front wall", [((-hw + 0.02, L - 0.10, z_rail0), (hw - 0.02, L - 0.03, H - 0.02))], M["van"], "trailer", root)
    boxes("Front corners", [((-hw, L - 0.12, z_rail0), (-hw + 0.09, L, H)), ((hw - 0.09, L - 0.12, z_rail0), (hw, L, H))],
          M["rail"], "trailer", root, r=0.03, seg=4)
    # the rear frame and the doors
    boxes("Rear frame", [((-hw, 0.0, 3.86), (hw, 0.13, H)), ((-hw, 0.0, z_rail0 - 0.08), (hw, 0.13, 1.40)),
                         ((-hw, 0.0, 1.40), (-hw + 0.11, 0.13, 3.86)), ((hw - 0.11, 0.0, 1.40), (hw, 0.13, 3.86))],
          M["rail"], "trailer", root, r=0.01)
    dz0, dz1 = 1.42, 3.84
    doors = boxes("Rear doors", [((-hw + 0.115, 0.02, dz0), (-0.004, 0.05, dz1)), ((0.004, 0.02, dz0), (hw - 0.115, 0.05, dz1))],
                  M["van"], "trailer", root, r=0.006)
    hinges = []
    for s in (-1, 1):
        for z in (1.62, 2.30, 2.98, 3.64):
            hinges.append(((s * (hw - 0.16) - 0.045, -0.012, z - 0.05), (s * (hw - 0.16) + 0.045, 0.02, z + 0.05)))
    boxes("Hinges", hinges, M["rail"], "trailer", root, r=0.004)
    rods = []
    keep = []
    for x in (-0.86, -0.30, 0.30, 0.86):
        rods.append(((x, -0.006, dz0 - 0.05), (0, 0, 1), 0.014, dz1 - dz0 + 0.12))
        keep.append(((x - 0.035, -0.035, dz1 + 0.02), (x + 0.035, -0.0005, dz1 + 0.07)))
        keep.append(((x - 0.035, -0.035, dz0 - 0.10), (x + 0.035, -0.0005, dz0 - 0.05)))
        keep.append(((x - 0.012, -0.11, 1.75), (x + 0.012, -0.021, 1.80)))
    cyls("Lock rods", [(Vector(c) + Vector((0, 0, ln / 2)), a, r, ln) for c, a, r, ln in rods], M["chrome"], "trailer", root, seg=16)
    boxes("Rod keepers", keep, M["rail"], "trailer", root, r=0.004)
    # the lamps: tail lamps in the sill, side markers, a mid-turn
    lamps = []
    for x in (-1.05, -0.88, 0.88, 1.05):
        lamps.append(((x - 0.07, -0.012, 1.13), (x + 0.07, 0.0, 1.22)))
    boxes("Tail lamps", lamps, M["red_lens"], "lamp", root, r=0.02, seg=3)
    boxes("Side markers", [((s * hw - 0.006, y - 0.05, 1.22), (s * hw + 0.006, y + 0.05, 1.27))
                           for s in (-1, 1) for y in (0.35, L / 2)], M["amber_lens"], "lamp", root, r=0.01)
    boxes("Rear markers", [((s * hw - 0.006, 0.20, 1.24), (s * hw + 0.006, 0.30, 1.29)) for s in (-1, 1)], M["red_lens"], "lamp", root,
          r=0.01)
    # the underframe: crossmembers every 0.305 m, the coupler plate at the front
    cm = []
    y = 0.35
    while y < L - 1.9:
        cm.append(((-hw + 0.06, y - 0.035, 1.10), (hw - 0.06, y + 0.035, 1.20)))
        y += 0.305
    boxes("Crossmembers", cm, M["steel"], "trailer", root)
    boxes("Floor", [((-hw + 0.06, 0.13, 1.20), (hw - 0.06, L - 0.10, 1.22))], M["steel"], "trailer", root)
    boxes("Coupler plate", [((-hw + 0.06, L - 1.85, 1.20), (hw - 0.06, L - 0.10, 1.21))], M["steel"], "trailer", root)
    cyls("Kingpin", [((0, g.KINGPIN_Y, 1.16), (0, 0, 1), 0.026, 0.08)], M["steel"], "trailer", root)
    # the landing gear
    lg_y = L - 3.60
    boxes("Landing gear", [((-0.90, lg_y - 0.05, 0.36), (-0.80, lg_y + 0.05, 1.10)), ((0.80, lg_y - 0.05, 0.36), (0.90, lg_y + 0.05, 1.10)),
                           ((-0.92, lg_y - 0.06, 0.88), (-0.78, lg_y + 0.06, 1.10)), ((0.78, lg_y - 0.06, 0.88), (0.92, lg_y + 0.06, 1.10)),
                           ((-0.82, lg_y - 0.02, 0.60), (0.82, lg_y + 0.02, 0.64)),
                           ((-0.98, lg_y - 0.13, 0.30), (-0.72, lg_y + 0.13, 0.33)), ((0.72, lg_y - 0.13, 0.30), (0.98, lg_y + 0.13, 0.33))],
          M["steel"], "trailer", root, r=0.006)
    boxes("Crank", [((-1.18, lg_y - 0.012, 0.98), (-0.90, lg_y + 0.012, 1.00)), ((-1.20, lg_y - 0.012, 0.86), (-1.18, lg_y + 0.012, 1.00)),
                    ((-1.22, lg_y - 0.03, 0.84), (-1.17, lg_y + 0.03, 0.87))], M["steel"], "trailer", root, r=0.004)
    # the rear guard
    boxes("Rear guard", [((-1.10, 0.16, 0.42), (1.10, 0.26, 0.53)), ((-0.62, 0.17, 0.53), (-0.54, 0.25, 1.10)),
                         ((0.54, 0.17, 0.53), (0.62, 0.25, 1.10)), ((-0.60, 0.25, 0.95), (-0.56, 0.75, 1.10)),
                         ((0.56, 0.25, 0.95), (0.60, 0.75, 1.10))], M["steel"], "trailer", root, r=0.006)
    boxes("Guard tape", [((-1.05, 0.158, 0.445), (1.05, 0.1605, 0.505))], M["tape"], "trailer", root)
    # the sliding tandem
    sl0, sl1 = g.AX_TRAILER[0] - 1.10, g.AX_TRAILER[1] + 1.25
    boxes("Slider rails", [((-0.56, sl0, 0.96), (-0.42, sl1, 1.10)), ((0.42, sl0, 0.96), (0.56, sl1, 1.10))], M["steel"], "susp", root,
          r=0.005)
    boxes("Slider crossmembers", [((-0.42, y - 0.04, 0.98), (0.42, y + 0.04, 1.08)) for y in (sl0 + 0.1, g.AX_TRAILER[0] + 0.62,
                                                                                         g.AX_TRAILER[1] + 0.62, sl1 - 0.1)],
          M["steel"], "susp", root)
    for k, ya in enumerate(g.AX_TRAILER):
        hang, arm, bag, shock, cham = [], [], [], [], []
        for s in (-1, 1):
            x = s * 0.49
            hang.append(((x - 0.05, ya + 0.50, 0.66), (x + 0.05, ya + 0.70, 0.96)))
            # the trailing arm: from the hanger's pivot (ya + 0.60, 0.70) back under the axle to the air spring's seat
            p0, p1 = Vector((x, ya + 0.60, 0.70)), Vector((x, ya - 0.40, 0.40))
            d = p1 - p0
            ln = d.length
            arm.append(((-0.045, -ln, -0.05), (0.045, 0.0, 0.05), Matrix.Translation(p0) @ Matrix.Rotation(math.atan2(-d.z, -d.y), 4, "X")))
            bag.append((x, ya - 0.40))
            a_lo, a_hi = Vector((s * 0.60, ya + 0.05, 0.50)), Vector((s * 0.60, ya + 0.45, 0.92))
            shock.append(((a_lo + a_hi) / 2, tuple(a_hi - a_lo), 0.026, (a_hi - a_lo).length))
            cham.append(((s * 0.33, ya + 0.30, 0.55), (0, 1, 0), 0.085, 0.22))
        boxes(f"Hangers {k}", hang, M["steel"], "susp", root, r=0.006)
        boxes(f"Trailing arms {k}", arm, M["steel"], "susp", root, r=0.01)
        for j, (x, yb) in enumerate(bag):
            prof = [(0.07, 0.40), (0.115, 0.43), (0.135, 0.50), (0.125, 0.56), (0.135, 0.62), (0.125, 0.68), (0.135, 0.74),
                    (0.115, 0.79), (0.07, 0.80)]
            V, F = g.revolve(prof, n=48)
            V = V[:, [1, 2, 0]] + np.array([x, yb, 0.0])                # the lathe's axis (x) turned to z
            VS.mesh_obj(f"Air spring {k}{j}", V, F, [M["rubber"]], parent=root, part="susp", sharp=60.0)
            boxes(f"Bag plates {k}{j}", [((x - 0.14, yb - 0.14, 0.385), (x + 0.14, yb + 0.14, 0.40)),
                                         ((x - 0.12, yb - 0.12, 0.80), (x + 0.12, yb + 0.12, 0.815))], M["steel"], "susp", root)
        cyls(f"Shocks {k}", [(c, a, r, ln) for c, a, r, ln in shock], M["steel"], "susp", root, seg=16)
        cyls(f"Brake chambers {k}", cham, M["steel"], "susp", root, seg=32, r_bevel=0.015)
    # mud flaps behind the rear axle, on hangers from the slider
    fy = g.AX_TRAILER[0] - 0.68
    for s in (-1, 1):
        xc = s * (g.HUB_X + 0.0125)
        flap = boxes(f"Mud flap {'L' if s < 0 else 'R'}", [((xc - 0.31, fy - 0.004, 0.26), (xc + 0.31, fy + 0.004, 0.92))], M["rubber"],
                     "flap", root, r=0.002)
        boxes(f"Flap hanger {'L' if s < 0 else 'R'}", [((xc - 0.32, fy - 0.012, 0.92), (xc + 0.32, fy + 0.012, 0.96)),
                                                       ((s * 0.50 - 0.02, fy - 0.012, 0.92), (xc + s * -0.30, fy + 0.012, 0.96)),
                                                       ((s * 0.50 - 0.02, fy - 0.02, 0.92), (s * 0.50 + 0.02, fy + 0.02, 0.97))],
              M["steel"], "flap", root)
    if wheel_ends:
        for k, ya in enumerate(sorted(g.AX_TRAILER, reverse=True)):
            for s, tag in ((-1, "L"), (1, "R")):
                we = S.wheel_end(f"Trailer{k + 1}{tag}", M, root, Matrix.Translation((s * g.HUB_X, ya, wm.R_LOADED)), side=s,
                                 indicators=indicators, kind="trailer", axle_len=g.HUB_X - 0.0005)
                out["ends"][f"trailer{k + 1}{tag}"] = we
    return out


# ------------------------------------------------------------------------------------------------ the tractor

def _superellipse(w, zb, h, n, k=28, bottom=6):
    """A cross-section loop (x, z): from the left bottom up over the top to the right bottom (a superellipse of half width w from
    zb to h, exponent n), then back along the bottom."""
    th = np.linspace(-math.pi / 2, math.pi / 2, k)
    x = w * np.sign(np.sin(th)) * np.abs(np.sin(th)) ** (2.0 / n)
    z = zb + (h - zb) * np.abs(np.cos(th)) ** (2.0 / n)
    top = list(zip(x, z))
    bot = [(w - 2 * w * (i + 1) / (bottom + 1), zb) for i in range(bottom)]
    return top + bot


def hood(M, parent):
    """The hood and fenders as one loft from the grille (y 1.22) back to the cowl (y -0.499): wider and taller toward the cab, its
    nose rounded; the steer wheels' arches cut out (their wells black)."""
    secs = []
    yf = 1.30                                                        # the grille's plane
    rn = 0.07                                                        # the nose's rounding
    rows = [(yf - rn * (1 - math.cos(p)), rn * (1 - math.sin(p))) for p in np.linspace(0.0, math.pi / 2, 7)]
    rows += [(y, 0.0) for y in np.linspace(yf - rn, -0.499, 24)[1:]]
    for y, shrink in rows:
        s = (yf - y) / (yf + 0.499)
        w = 0.98 + 0.21 * (1 - (1 - s) ** 2.0)
        h = 1.50 + 0.46 * s ** 0.85
        zb = 0.92 + 0.08 * s
        n = 5.0 + 2.0 * s
        loop = _superellipse(w - shrink, zb, h - shrink * 0.7, n)
        secs.append([(x, y, z) for x, z in loop])
    o = loft("Hood", secs, [M["paint"], M["plastic"]], "tractor", parent)
    cut = []
    for s in (-1, 1):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=64, radius1=0.60, radius2=0.60, depth=0.80)
        me = bpy.data.meshes.new("arch cut")
        bm.to_mesh(me)
        bm.free()
        me.materials.append(M["plastic"])
        co = bpy.data.objects.new("arch cut", me)
        bpy.context.collection.objects.link(co)
        co.parent = parent
        co.matrix_basis = Matrix.Translation((s * 1.20, 0.0, wm.R_LOADED + 0.03)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
        cut.append(co)
    bpy.context.view_layer.update()
    return boolean_cut(o, cut)


def tractor(M, parent=None, mb=None, wheel_ends=True) -> dict:
    """The tractor in its own frame (origin: the steer axle's centre on the road; y forward)."""
    root = S.empty("Tractor", parent=parent, mb=mb or Matrix.Identity(4))
    out = {"root": root, "ends": {}}
    hood(M, root)
    # the grille: a chrome surround, black mesh, horizontal bars
    gw, gz0, gz1 = 0.52, 0.98, 1.40
    ring_o = [(x, z + (gz0 + gz1) / 2) for x, z in rrect(2 * gw + 0.08, gz1 - gz0 + 0.08, 0.07)]
    sheet_y("Grille surround", ring_o, 1.285, 1.325, M["chrome"], "tractor", root, bevel=0.012)
    sheet_y("Grille mesh", [(x, z + (gz0 + gz1) / 2) for x, z in rrect(2 * gw - 0.02, gz1 - gz0 - 0.02, 0.05)], 1.324, 1.3275,
            M["grille"], "tractor", root)
    bars = [((-gw + 0.03, 1.3275, z - 0.009), (gw - 0.03, 1.342, z + 0.009)) for z in np.linspace(gz0 + 0.05, gz1 - 0.05, 8)]
    boxes("Grille bars", bars, M["chrome"], "tractor", root, r=0.004)
    # the headlamps at the nose's corners: a chrome bowl behind a clear lens
    for s in (-1, 1):
        xc = s * 0.79
        boxes(f"Headlamp bowl {s}", [((xc - 0.13, 1.22, 1.05), (xc + 0.13, 1.28, 1.20))], M["chrome"], "lamp", root, r=0.03)
        boxes(f"Headlamp lens {s}", [((xc - 0.135, 1.245, 1.045), (xc + 0.135, 1.315, 1.205))], M["clear_lens"], "lamp", root, r=0.035,
              seg=4)
    # the bumper: the front bar and its wrapped ends
    boxes("Bumper", [((-1.10, 1.32, 0.44), (1.10, 1.52, 0.90))], M["polished"], "tractor", root, r=0.06, seg=4)
    for s in (-1, 1):
        rot = Matrix.Translation((s * 1.10, 1.42, 0.0)) @ Matrix.Rotation(s * math.radians(-32), 4, "Z")
        boxes(f"Bumper end {s}", [((-0.02 if s > 0 else -0.24, -0.10, 0.44), (0.24 if s > 0 else 0.02, 0.10, 0.90), rot)],
              M["polished"], "tractor", root, r=0.06, seg=4)
    # the cab: a side profile across the width, rounded
    prof = [(-0.50, 1.00), (-0.50, 1.95), (-1.30, 2.86), (-1.58, 2.95), (-2.40, 2.95), (-2.40, 1.00)]
    extrude_x("Cab", prof, -1.20, 1.20, M["paint"], "tractor", root, bevel=0.09, seg=4)
    # the windshield: a dark pane on the slanted face, a little proud of it
    a, b = Vector((0.0, -0.50, 1.95)), Vector((0.0, -1.30, 2.86))
    t = (b - a).normalized()
    nrm = Vector((0.0, t.z, -t.y))                                   # out of the face (forward and up)
    if nrm.y < 0:
        nrm = -nrm
    p0, p1 = a + t * 0.10 + nrm * 0.001, a + t * ((b - a).length - 0.09) + nrm * 0.001
    rot = Matrix.Rotation(-math.atan2(t.y, t.z), 4, "X")            # the pane's local z along the slope
    ln = (p1 - p0).length
    boxes("Windshield", [((-1.06, 0.0, 0.0), (1.06, 0.008, ln), Matrix.Translation(p0) @ rot)], M["cab_glass"], "glass", root, r=0.003)
    boxes("Wiper arms", [((x - 0.006, 0.0, 0.02), (x + 0.006, 0.012, 0.55), Matrix.Translation(p0 + nrm * 0.010) @ rot)
                         for x in (-0.55, 0.45)], M["plastic"], "tractor", root, r=0.003)
    # the side windows and the door seams
    for s in (-1, 1):
        x0, x1 = (s * 1.203, s * 1.210) if s > 0 else (s * 1.210, s * 1.203)
        win = [(-0.66, 2.02), (-1.24, 2.70), (-1.95, 2.70), (-1.95, 2.02)]
        bm = bmesh.new()
        va = [bm.verts.new((x0, y, z)) for y, z in win]
        vb = [bm.verts.new((x1, y, z)) for y, z in win]
        for i in range(4):
            bm.faces.new((va[i], va[(i + 1) % 4], vb[(i + 1) % 4], vb[i]))
        bm.faces.new(list(reversed(va)))
        bm.faces.new(vb)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.025, segments=3, profile=0.5, affect="EDGES", clamp_overlap=True)
        _finish(f"Side window {s}", bm, [M["cab_glass"]], "glass", root)
        xs = s * 1.2012
        seams = [((xs - 0.0015, -0.58 - 0.004, 1.06), (xs + 0.0015, -0.58 + 0.004, 2.08)),
                 ((xs - 0.0015, -2.02 - 0.004, 1.06), (xs + 0.0015, -2.02 + 0.004, 2.80)),
                 ((xs - 0.0015, -2.02, 1.06 - 0.004), (xs + 0.0015, -0.58, 1.06 + 0.004))]
        boxes(f"Door seams {s}", seams, M["seam"], "tractor", root)
        boxes(f"Door handle {s}", [((s * 1.205 - 0.012, -1.86, 1.86), (s * 1.205 + 0.012, -1.70, 1.90))], M["chrome"], "tractor", root,
              r=0.008)
        # the mirror: an arm from the door's front corner to a tall head
        boxes(f"Mirror arm {s}", [((min(s * 1.20, s * 1.50), -0.66, 2.10), (max(s * 1.20, s * 1.50), -0.63, 2.13)),
                                  ((min(s * 1.20, s * 1.50), -0.66, 2.58), (max(s * 1.20, s * 1.50), -0.63, 2.61))],
              M["chrome"], "tractor", root, r=0.012)
        boxes(f"Mirror head {s}", [((s * 1.50 - 0.10, -0.70, 2.06), (s * 1.50 + 0.10, -0.62, 2.62))], M["plastic"], "tractor", root,
              r=0.02)
        boxes(f"Mirror glass {s}", [((s * 1.50 - 0.088, -0.705, 2.08), (s * 1.50 + 0.088, -0.70, 2.60))], M["mirror"], "glass", root)
        # the grab handle beside the door, the steps, the fuel tank and its straps, the battery box
        cyls(f"Grab handle {s}", [((s * 1.215, -0.56, 1.75), (0, 0, 1), 0.012, 0.70)], M["chrome"], "tractor", root, seg=12)
        boxes(f"Step box {s}", [((min(s * 0.52, s * 0.80), -1.34, 0.42), (max(s * 0.52, s * 0.80), -0.62, 0.98))], M["steel"], "frame",
              root, r=0.01)
        boxes(f"Steps {s}", [((min(s * 0.80, s * 1.16), -1.32, z), (max(s * 0.80, s * 1.16), -0.64, z + 0.035)) for z in (0.50, 0.78)],
              M["tread"], "tractor", root, r=0.006)
        cyls(f"Fuel tank {s}", [((s * 0.86, -2.08, 0.68), (0, 1, 0), 0.31, 1.36)], M["polished"], "tractor", root, seg=64,
             r_bevel=0.035)
        cyls(f"Tank straps {s}", [((s * 0.86, y, 0.68), (0, 1, 0), 0.316, 0.045) for y in (-1.62, -2.54)], M["steel"], "frame", root,
             seg=64)
        boxes(f"Battery box {s}", [((min(s * 0.52, s * 1.15), -3.50, 0.45), (max(s * 0.52, s * 1.15), -2.86, 0.98))], M["steel"],
              "frame", root, r=0.015)
        boxes(f"Box tread {s}", [((min(s * 0.56, s * 1.14), -3.47, 0.98), (max(s * 0.56, s * 1.14), -2.89, 1.00))], M["tread"],
              "tractor", root, r=0.004)
    # the sleeper, its roof fairing, the side extenders
    boxes("Sleeper", [((-1.20, -4.05, 1.00), (1.20, -2.401, 2.95))], M["paint"], "tractor", root, r=0.08, seg=4)
    secs = []
    for y in np.linspace(-1.56, -4.05, 22):
        s = min(1.0, max(0.0, (-1.56 - y) / 1.30))
        h = 2.975 + (4.00 - 2.975) * (1 - (1 - s) ** 2.4)
        w = 1.10 + 0.08 * s
        loop = _superellipse(w, 2.953, h, 6.0, k=24, bottom=4)
        secs.append([(x, y, z) for x, z in loop])
    loft("Roof fairing", secs, [M["paint"]], "tractor", root)
    for s in (-1, 1):
        boxes(f"Extender {s}", [((min(s * 1.17, s * 1.205), -4.42, 1.30), (max(s * 1.17, s * 1.205), -4.05, 3.98))], M["paint"],
              "tractor", root, r=0.012)
    boxes("Roof lamps", [((x - 0.05, -1.62, 3.10), (x + 0.05, -1.55, 3.14)) for x in (-0.40, -0.20, 0.0, 0.20, 0.40)], M["amber_lens"],
          "lamp", root, r=0.012)
    # the frame, the fifth wheel, the stack, the fenders, the mud flaps, the axles
    boxes("Frame rails", [((-0.50, -7.35, 0.72), (-0.42, 1.10, 1.00)), ((0.42, -7.35, 0.72), (0.50, 1.10, 1.00))], M["steel"], "frame",
          root)
    boxes("Frame crossmembers", [((-0.42, y - 0.04, 0.76), (0.42, y + 0.04, 0.96)) for y in (0.8, -1.0, -3.3, -4.6, -6.05, -7.25)],
          M["steel"], "frame", root)
    boxes("Fifth wheel", [((-0.46, g.TRACTOR_FIFTH - 0.46, 1.08), (0.46, g.TRACTOR_FIFTH + 0.46, 1.199)),
                          ((-0.40, g.TRACTOR_FIFTH - 0.30, 1.00), (0.40, g.TRACTOR_FIFTH + 0.30, 1.08))], M["steel"], "frame", root,
          r=0.01)
    cyls("Stack", [((1.02, -4.62, 2.70), (0, 0, 1), 0.065, 3.20)], M["chrome"], "tractor", root, seg=32)
    cyls("Stack shield", [((1.02, -4.62, 2.15), (0, 0, 1), 0.085, 1.10)], M["polished"], "tractor", root, seg=32, r_bevel=0.01)
    for k, ya in enumerate(g.AX_DRIVE):
        for s in (-1, 1):
            angs = np.linspace(math.radians(85), math.radians(165), 14)
            inner = [(ya + 0.600 * math.cos(a), wm.R_LOADED + 0.600 * math.sin(a)) for a in angs]
            outer = [(ya + 0.607 * math.cos(a), wm.R_LOADED + 0.607 * math.sin(a)) for a in reversed(angs)]
            x0, x1 = sorted((s * 0.64, s * 1.32))
            extrude_x(f"Quarter fender {k}{s}", inner + outer, x0, x1, M["plastic"], "frame", root)
        ellipsoid(f"Diff {k}", (0.0, ya, wm.R_LOADED), (0.20, 0.26, 0.22), M["steel"], "frame", root)
    fy = g.AX_DRIVE[1] - 0.62
    boxes("Flap bar", [((-1.32, fy - 0.03, 0.98), (1.32, fy + 0.03, 1.04)), ((-0.50, fy - 0.03, 0.80), (-0.42, fy + 0.03, 1.00)),
                       ((0.42, fy - 0.03, 0.80), (0.50, fy + 0.03, 1.00))], M["steel"], "frame", root, r=0.006)
    for s in (-1, 1):
        xc = s * (g.HUB_X + 0.0125)
        boxes(f"Tractor flap {s}", [((xc - 0.32, fy - 0.004, 0.26), (xc + 0.32, fy + 0.004, 0.98))], M["rubber"], "flap", root, r=0.002)
    boxes("Tractor tail lamps", [((x - 0.07, fy - 0.035, 1.04), (x + 0.07, fy + 0.01, 1.10)) for x in (-1.05, 1.05)], M["red_lens"],
          "lamp", root, r=0.015)
    cyls("Steer axle", [((0, 0.0, wm.R_LOADED), (1, 0, 0), 0.06, 2 * g.STEER_HUB_X - 0.62)], M["steel"], "frame", root, seg=24)
    boxes("Steer springs", [((s * 0.46 - 0.04, -0.75, 0.56), (s * 0.46 + 0.04, 0.75, 0.66)) for s in (-1, 1)], M["steel"], "frame", root,
          r=0.01)
    if wheel_ends:
        for s, tag in ((-1, "L"), (1, "R")):
            out["ends"][f"steer{tag}"] = S.wheel_end(f"Steer{tag}", M, root, Matrix.Translation((s * g.STEER_HUB_X, 0.0, wm.R_LOADED)),
                                                     side=s, indicators=False, kind="steer", axle_len=0.0)
            for k, ya in enumerate(g.AX_DRIVE):
                out["ends"][f"drive{k + 1}{tag}"] = S.wheel_end(f"Drive{k + 1}{tag}", M, root,
                                                                Matrix.Translation((s * g.HUB_X, ya, wm.R_LOADED)), side=s,
                                                                indicators=False, kind="drive", axle_len=g.HUB_X - 0.0005)
    return out


def ellipsoid(name, c, r, mat, part, parent=None):
    bm = bmesh.new()
    geom = bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=1.0)
    for v in geom["verts"]:
        v.co = Vector((c[0] + r[0] * v.co.x, c[1] + r[1] * v.co.y, c[2] + r[2] * v.co.z))
    return _finish(name, bm, [mat], part, parent, sharp=80.0)


def rig(M, parent=None, mb=None, indicators=False) -> dict:
    """The whole rig: the trailer at the rig's origin, the tractor in front with its fifth wheel under the kingpin."""
    root = S.empty("Rig", parent=parent, mb=mb or Matrix.Identity(4))
    tr = trailer(M, root, indicators=indicators)
    tc = tractor(M, root, Matrix.Translation((0.0, g.TRACTOR_Y, 0.0)))
    ends = dict(tr["ends"])
    ends.update(tc["ends"])
    return {"root": root, "trailer": tr, "tractor": tc, "ends": ends}
