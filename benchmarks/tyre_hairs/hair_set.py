"""EP.57 scene (Blender): every part from hair_geom.py's numbers, real size, real materials. No text anywhere in the scene.

Sets (each in its own place):
- "yard": a new 225/45 R17 tyre standing on asphalt in the car park HDRI (sun low), its vent spews catching the light; the same tyre
  rolls along the road (it is laid flat on the asphalt at its contact patch, never through it) and its hairs wear down.
- "press": a curing press in a dark workshop: the tyre lying flat, nine aluminium tread segments that close round it, two side
  plates, the platens; segments retract to release the tyre with its hairs (the vent holes in the segments' faces).
- "trim": the same tyre on a trimming spindle in the workshop: a fixed blade shaves the hairs off as it turns.
- "sect": a macro cutaway across the tread in the mould: the steel with its ribs and one vent bore, the rubber rising under the
  bladder, the rubber thread growing up the bore.
- "valve": a macro cutaway of a spring vent: the bore, the seat, the head on its stem, the coil spring; the rubber pushes it shut.
Workshop and macro sets are lit by area lights (the HDRI is dimmed to a faint reflection there)."""
from __future__ import annotations

import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from benchmarks.doorhandle import door_real as R
from benchmarks.tyre_hairs import hair_geom as G

YARD = Vector((0.0, 0.0, 0.0))
PRESS = Vector((0.0, 60.0, 0.0))
TRIM = Vector((4.0, 60.0, 0.0))
SECT = Vector((0.0, 120.0, 1.0))
VALVE = Vector((0.0, 160.0, 1.0))
GROUND_Z = -G.R + 0.004            # the standing tyre's axle height above the road gives a 4 mm flat at the contact patch


# ---------------------------------------------------------------- mesh plumbing

def mesh_obj(name, verts, quads=None, tris=None, mat=None, smooth=True, parent=None):
    me = bpy.data.meshes.new(name)
    faces = [tuple(int(i) for i in q) for q in (quads if quads is not None else [])]
    faces += [tuple(int(i) for i in t) for t in (tris if tris is not None else [])]
    me.from_pydata([tuple(map(float, v)) for v in verts], [], faces)
    me.validate()
    if smooth:
        me.shade_smooth()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    if mat is not None:
        me.materials.append(mat)
    if parent is not None:
        o.parent = parent
    return o


def set_verts(o, verts):
    o.data.vertices.foreach_set("co", np.asarray(verts, np.float32).reshape(-1))
    o.data.update()


def replace_mesh(o, verts, quads=None, tris=None):
    me = o.data
    me.clear_geometry()
    faces = [tuple(int(i) for i in q) for q in (quads if quads is not None else [])]
    faces += [tuple(int(i) for i in t) for t in (tris if tris is not None else [])]
    me.from_pydata([tuple(map(float, v)) for v in verts], [], faces)
    me.shade_smooth()
    me.update()


def empty(name, loc=(0, 0, 0), parent=None, mb=None):
    e = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(e)
    e.location = loc
    if parent is not None:
        e.parent = parent
    if mb is not None:
        e.matrix_basis = mb
    return e


def lathe(name, prof_rz, mat, n=96, a0=0.0, a1=2 * math.pi, axis="Z", parent=None, cap=True):
    """A solid of revolution of a closed (r, z) polygon about z, over angles a0..a1; a part-turn is closed by its two cut faces."""
    full = abs((a1 - a0) - 2 * math.pi) < 1e-9
    m = len(prof_rz)
    steps = n if full else n + 1
    ang = np.linspace(a0, a1, n, endpoint=False) if full else np.linspace(a0, a1, n + 1)
    V = []
    for a in ang:
        for r, z in prof_rz:
            V.append((r * math.cos(a), r * math.sin(a), z))
    Q = []
    for i in range(steps if full else steps - 1):
        i2 = (i + 1) % steps
        for j in range(m):
            j2 = (j + 1) % m
            Q.append((i * m + j, i * m + j2, i2 * m + j2, i2 * m + j))
    o = mesh_obj(name, V, Q, mat=mat, parent=parent)
    if not full and cap:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.verts.ensure_lookup_table()
        for base in (0, (steps - 1) * m):
            vs = [bm.verts[base + j] for j in range(m)]
            try:
                f = bm.faces.new(vs if base else vs[::-1])
                f.smooth = False
            except ValueError:
                pass
        bm.to_mesh(o.data)
        bm.free()
    o.data.shade_smooth()
    o.data.set_sharp_from_angle(angle=math.radians(40))
    if axis == "Y":
        o.matrix_basis = Matrix.Rotation(-math.pi / 2, 4, "X") @ o.matrix_basis
    return o


def extrude_xz(name, outline, y0, y1, mat, parent=None, sharp=30.0):
    """A closed outline in (x, z) extruded along y from y0 to y1 (the y0 face is the cut face of a cutaway)."""
    m = len(outline)
    V = [(x, y0, z) for x, z in outline] + [(x, y1, z) for x, z in outline]
    Q = [(j, (j + 1) % m, m + (j + 1) % m, m + j) for j in range(m)]
    o = mesh_obj(name, V, Q, mat=mat, parent=parent)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.verts.ensure_lookup_table()
    for vs in ([bm.verts[j] for j in range(m)][::-1], [bm.verts[m + j] for j in range(m)]):
        try:
            f = bm.faces.new(vs)
            f.smooth = False
        except ValueError:
            pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    o.data.shade_smooth()
    o.data.set_sharp_from_angle(angle=math.radians(sharp))
    return o


def tube(name, pts, r, mat, parent=None, sides=10):
    pts = np.asarray(pts, float)
    V, Q = [], []
    for i, c in enumerate(pts):
        t = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        t /= np.linalg.norm(t) + 1e-12
        u = np.cross(t, [0, 0, 1.0]) if abs(t[2]) < 0.9 else np.cross(t, [1.0, 0, 0])
        u /= np.linalg.norm(u)
        v = np.cross(t, u)
        for k in range(sides):
            a = 2 * math.pi * k / sides
            V.append(c + r * (math.cos(a) * u + math.sin(a) * v))
    for i in range(len(pts) - 1):
        for k in range(sides):
            a, b = i * sides + k, i * sides + (k + 1) % sides
            Q.append((a, b, b + sides, a + sides))
    o = mesh_obj(name, V, Q, mat=mat, parent=parent)
    return o


# ---------------------------------------------------------------- materials

def _noise_bump(mt, scale, strength, dist):
    co = R._obj_coords(mt)
    nz = R._new(mt, "ShaderNodeTexNoise", Scale=scale, Detail=8.0, Roughness=0.55)
    R._link(mt, co, nz.inputs["Vector"])
    bp = R._new(mt, "ShaderNodeBump", Strength=strength, Distance=dist)
    R._link(mt, nz.outputs["Fac"], bp.inputs["Height"])
    R._link(mt, bp.outputs["Normal"], R.bsdf(mt).inputs["Normal"])
    return nz


def _ground(mt):
    """Surface-grinder marks on a cut face (the cutaways' faces lie in x-z): fine streaks along x that vary the roughness and catch
    the light, and a faint tone drift over the face."""
    b = R.bsdf(mt)
    r0 = b.inputs["Roughness"].default_value
    tc = R._new(mt, "ShaderNodeTexCoord")
    mp = R._new(mt, "ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (90.0, 90.0, 9000.0)
    R._link(mt, tc.outputs["Object"], mp.inputs["Vector"])
    nz = R._new(mt, "ShaderNodeTexNoise", Scale=1.0, Detail=8.0, Roughness=0.55)
    R._link(mt, mp.outputs["Vector"], nz.inputs["Vector"])
    mr = R._new(mt, "ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.3, 0.7
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = r0 * 0.55, r0 * 1.6
    R._link(mt, nz.outputs["Fac"], mr.inputs["Value"])
    R._link(mt, mr.outputs["Result"], b.inputs["Roughness"])
    bp = R._new(mt, "ShaderNodeBump", Strength=0.05, Distance=0.0002)
    R._link(mt, nz.outputs["Fac"], bp.inputs["Height"])
    R._link(mt, bp.outputs["Normal"], b.inputs["Normal"])
    drift = R._new(mt, "ShaderNodeTexNoise", Scale=120.0, Detail=2.0)
    R._link(mt, tc.outputs["Object"], drift.inputs["Vector"])
    tone = R._new(mt, "ShaderNodeMix")
    tone.data_type = "RGBA"
    tone.inputs[6].default_value = (0.46, 0.47, 0.49, 1.0)
    tone.inputs[7].default_value = (0.56, 0.57, 0.59, 1.0)
    R._link(mt, drift.outputs["Fac"], tone.inputs[0])
    R._link(mt, tone.outputs[2], b.inputs["Base Color"])
    return mt


def materials() -> dict:
    M = {}
    # new tyre rubber: near-black, a soft satin sheen from the mould release, fine grain; the groove floors a touch duller
    rub = R.pbr("Tyre rubber", (0.021, 0.021, 0.023), 0.52, 0.0, coat_weight=0.12, coat_roughness=0.35)
    R.micro(rub, scale=2600.0, bump=0.06, rough_var=0.18, smudge=0.15)
    M["rubber"] = rub
    hair = R.pbr("Vent spew", (0.024, 0.024, 0.026), 0.38, 0.0, coat_weight=0.2, coat_roughness=0.3)
    M["hair"] = hair
    green = R.pbr("Uncured rubber", (0.04, 0.039, 0.037), 0.42, 0.0)          # the green tyre's cut face in the cutaway
    _noise_bump(green, 9000.0, 0.08, 0.00002)
    M["green"] = green
    bl = R.pbr("Bladder", (0.012, 0.010, 0.010), 0.28, 0.0, coat_weight=0.3, coat_roughness=0.18)
    M["bladder"] = bl
    al = R.pbr("Mould aluminium", (0.64, 0.65, 0.66), 0.32, 1.0)           # cast and bead-blasted, dulled by the cures
    R.micro(al, scale=1800.0, bump=0.04, rough_var=0.3, smudge=0.35)
    M["mould"] = al
    st = R.pbr("Press steel", (0.42, 0.43, 0.45), 0.36, 1.0)
    R.micro(st, scale=600.0, bump=0.03, rough_var=0.35, smudge=0.6)
    M["steel"] = st
    M["oxide"] = R.pbr("Black oxide", (0.035, 0.035, 0.037), 0.38, 1.0)
    paint = R.pbr("Machine paint", (0.045, 0.055, 0.05), 0.48, 0.0, coat_weight=0.25, coat_roughness=0.3)       # worn plant green-grey
    R.micro(paint, scale=300.0, bump=0.02, rough_var=0.25, smudge=0.4)
    M["machine"] = paint
    cut = R.pbr("Cut steel", (0.52, 0.53, 0.55), 0.26, 1.0)                  # a sectioned face: surface-ground, lighter than the rubber
    _ground(cut)
    M["cut"] = cut
    tool = R.pbr("Tool steel", (0.7, 0.71, 0.72), 0.18, 1.0)
    M["tool"] = tool
    spring = R.pbr("Spring steel", (0.62, 0.6, 0.57), 0.3, 1.0)
    M["spring"] = spring
    hole = R.pbr("Vent hole", (0.0, 0.0, 0.0), 0.9, 0.0)
    M["hole"] = hole
    floor = R.pbr("Workshop floor", (0.075, 0.074, 0.07), 0.6, 0.0)                                         # sealed concrete
    R.micro(floor, scale=40.0, bump=0.15, rough_var=0.3, smudge=0.8)
    M["floor"] = floor
    back = R.pbr("Backdrop", (0.035, 0.037, 0.04), 0.8, 0.0)
    M["backdrop"] = back
    M["wall"] = R.pbr("Plant wall paint", (0.075, 0.08, 0.075), 0.75, 0.0)
    M["backdrop_macro"] = R.pbr("Macro backdrop", (0.16, 0.165, 0.17), 0.9, 0.0)      # a grey card behind the cutaways (dark rubber reads on it)
    return M


# ---------------------------------------------------------------- the tyre (one mesh) and its hairs (rooted in it)

def tyre(name, M, mb, n_theta=1536, n_crown=200):
    V, Q, _dep = G.tyre_mesh(n_theta, n_crown)
    base = empty(name, mb=mb)
    t = mesh_obj(name + " rubber", V, Q, mat=M["rubber"], parent=base)
    t.data.set_sharp_from_angle(angle=math.radians(50))
    paths = G.hair_paths()
    hv, hq, ht = G.hair_mesh(paths)
    h = mesh_obj(name + " hairs", hv, hq, ht, mat=M["hair"], parent=base)
    return {"root": base, "rubber": t, "hairs": h, "base_verts": V, "paths": paths}


def set_hairs(ty, scale_len, sink=None):
    hv, hq, ht = G.hair_mesh(ty["paths"], scale_len, sink)
    set_verts(ty["hairs"], hv)
    return hv


def settle(ty, angle, scale_len):
    """The yard tyre turned by `angle` and laid on the road (GROUND_Z in its own frame): the contact patch is flattened, hairs too."""
    set_verts(ty["rubber"], G.roll_clamp(ty["base_verts"], angle, GROUND_Z))
    hv, _q, _t = G.hair_mesh(ty["paths"], scale_len)
    set_verts(ty["hairs"], G.roll_clamp(hv, angle, GROUND_Z))


# ---------------------------------------------------------------- the press

def _side_plate_profile():
    """(r, z) outline of a side plate seen in section (z along the tyre's axle, plate on the +z side): its face follows the sidewall
    GAP clear of it, from the bead to the crown's edge, then a flat face up to the segments' outer radius."""
    prof, is_crown = G.outer_profile(40)
    side = [(x, r) for (x, r), c in zip(prof, is_crown) if not c and x > 0][::-1]      # the +x side, bead -> crown edge
    pts = []
    for i, (x, r) in enumerate(side):
        j0, j1 = max(i - 1, 0), min(i + 1, len(side) - 1)
        tx, tr = side[j1][0] - side[j0][0], side[j1][1] - side[j0][1]
        L = math.hypot(tx, tr) or 1.0
        nx, nr = tr / L, -tx / L                       # outward normal (away from the tyre's inside)
        if nx < 0:
            nx, nr = -nx, -nr
        pts.append((r + nr * G.GAP, x + nx * G.GAP))
    r_top = pts[-1][0]
    z_face = G.CROWN_HALF + G.GAP
    out = [(G.BEAD_R - 0.012, pts[0][1])] + pts + [(r_top, z_face), (G.MOULD_OUT, z_face), (G.MOULD_OUT, 0.135), (G.BEAD_R - 0.012, 0.135)]
    return out


def press(M):
    root = empty("Press", PRESS)
    axle = empty("Press axle", (0, 0, 0.62), parent=root, mb=Matrix.Translation((0, 0, 0.62)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
    ty = tyre("Press tyre", M, Matrix.Identity(4), n_theta=G.PRESS_N_THETA, n_crown=G.PRESS_N_CROWN)   # on the segments' grid
    ty["root"].parent = axle
    segs = []
    for k in range(G.SEGMENTS):
        V, Q, mid = G.segment_mesh(k)
        holder = empty(f"Segment {k} slide", parent=axle)
        s = mesh_obj(f"Segment {k}", V, Q, mat=M["mould"], parent=holder)
        s.data.set_sharp_from_angle(angle=math.radians(35))
        # the vent holes in this segment's tread face: small dark discs in the clearance, just off the face
        hv, hf = [], []
        t0, t1 = k * 2 * math.pi / G.SEGMENTS, (k + 1) * 2 * math.pi / G.SEGMENTS
        for th, x in G.vents():
            if not (t0 + 0.002 < th < t1 - 0.002):
                continue
            p, n = G.surface_point(th, x)
            c = p + n * (G.GAP * 0.55)
            u = np.cross(n, [0, 1.0, 0])
            u /= np.linalg.norm(u)
            v = np.cross(n, u)
            b = len(hv)
            for a in range(10):
                ang = 2 * math.pi * a / 10
                hv.append(c + 0.0004 * (math.cos(ang) * u + math.sin(ang) * v))
            hf.append(tuple(range(b, b + 10))[::-1])
        if hv:
            mesh_obj(f"Segment {k} vents", hv, hf, mat=M["hole"], parent=holder, smooth=False)
        segs.append({"slide": holder, "dir": Vector((math.sin(mid), 0.0, math.cos(mid)))})
    prof = _side_plate_profile()
    top = lathe("Top plate", prof, M["mould"], n=192, axis="Y", parent=axle)
    bot_prof = [(r, -z) for r, z in prof][::-1]
    bot = lathe("Bottom plate", bot_prof, M["mould"], n=192, axis="Y", parent=axle)
    top_slide = empty("Top slide", parent=axle)
    top.parent = top_slide
    # platens, columns, base (machine paint and steel), all clear of the mould parts
    plate = [(0.0, 0.0), (0.455, 0.0), (0.46, 0.005), (0.46, 0.065), (0.455, 0.07), (0.0, 0.07)]     # 5 mm chamfers catch the light
    platen_top = lathe("Top platen", plate, M["steel"], n=192, parent=root)
    platen_top.location = (0, 0, 0.62 + 0.135 + 0.001)
    top_holder = empty("Top platen slide", parent=root)
    platen_top.parent = top_holder
    # a ring of black-oxide socket-head cap screws holding the platen to the press, their heads just clear of its face
    screw = [(0.0, 0.0), (0.0125, 0.0), (0.0125, 0.0112), (0.0112, 0.0125), (0.0062, 0.0125), (0.0062, 0.0065), (0.0, 0.0065)]
    for i in range(12):
        a = 2 * math.pi * (i + 0.5) / 12
        sc = lathe(f"Platen screw {i}", screw, M["oxide"], n=24, parent=top_holder)
        sc.location = (0.405 * math.cos(a), 0.405 * math.sin(a), 0.62 + 0.135 + 0.001 + 0.07 + 0.0002)
    base = lathe("Bottom platen", plate, M["steel"], n=192, parent=root)
    base.location = (0, 0, 0.62 - 0.135 - 0.071)
    R.rbox("Press bed", (-0.7, -0.6, 0.0), (0.7, 0.6, 0.62 - 0.135 - 0.072), M["machine"], parent=root, r=0.01)
    for sx in (-0.62, 0.62):
        R.cylinder(f"Column {sx}", 0.05, 2.02 - 0.413, (sx, 0.0, 0.5 * (0.413 + 2.02)), (0, 0, 1), M["steel"], parent=root)   # bed top to crosshead
    R.rbox("Crosshead", (-0.72, -0.16, 2.02), (0.72, 0.16, 2.3), M["machine"], parent=root, r=0.01)
    return {"root": root, "axle": axle, "tyre": ty, "segs": segs, "top_slide": top_slide, "top_platen": top_holder}


# ---------------------------------------------------------------- the trimming spindle

def trimmer(M):
    root = empty("Trimmer", TRIM)
    hub_z = G.R + 0.24
    spin = empty("Trimmer spindle", parent=root, mb=Matrix.Translation((0, 0, hub_z)))
    ty = tyre("Trim tyre", M, Matrix.Identity(4), n_theta=1536)
    ty["root"].parent = spin
    # the two cones that clamp the beads (just touching the bead seat circle, the tyre's own inner edge), the shaft through them
    for sgn in (-1, 1):
        cone = lathe(f"Bead cone {sgn}", [(0.0, 0.0), (G.BEAD_R - 0.0025, 0.0), (G.BEAD_R - 0.03, 0.05), (0.04, 0.05), (0.04, 0.12), (0.0, 0.12)],
                     M["tool"], n=96, axis="Y", parent=root)
        cone.matrix_basis = Matrix.Translation((0, sgn * 0.1035, hub_z)) @ Matrix.Rotation(-math.pi / 2 if sgn > 0 else math.pi / 2, 4, "X")
    R.cylinder("Spindle shaft", 0.03, 0.56, (0.0, 0.0, hub_z), (0, 1, 0), M["tool"], parent=root)        # ends on the uprights' faces
    for sgn in (-1, 1):
        R.rbox(f"Upright {sgn}", (-0.07, sgn * 0.31 - 0.03, 0.0), (0.07, sgn * 0.31 + 0.03, hub_z + 0.06), M["machine"], parent=root, r=0.008)
    R.rbox("Trimmer base", (-0.45, -0.4, 0.0), (0.45, 0.4, 0.05), M["machine"], parent=root, r=0.008)
    # the blade: a ground steel bar across the tread on an arm, its edge 0.25 mm clear of the block tops at the top of the tyre
    # (outlines from hair_geom, which also decides when each hair is cut)
    arm = empty("Blade arm", parent=root)
    edge_z = hub_z + G.R + G.TRIM_EDGE
    blade = [(x, edge_z + z) for x, z in G.TRIM_BLADE]
    R_bar = extrude_xz("Trim blade", blade, -0.118, 0.118, M["tool"], parent=arm)
    (hx0, hz0), (hx1, hz1) = G.TRIM_HOLDER[0], G.TRIM_HOLDER[2]
    R.rbox("Blade holder", (hx0, -0.13, edge_z + hz0), (hx1, 0.13, edge_z + hz1), M["steel"], parent=arm, r=0.002)   # machined, bolted to the arm
    R.rbox("Arm post", (0.10, 0.27, 0.05), (0.14, 0.31, edge_z + 0.0199), M["machine"], parent=arm, r=0.004)
    R.rbox("Arm beam", (0.05, 0.13, edge_z + 0.02), (0.14, 0.31, edge_z + 0.04), M["machine"], parent=arm, r=0.004)
    return {"root": root, "spin": spin, "tyre": ty, "blade": R_bar}


# ---------------------------------------------------------------- the macro cutaway across the tread

SECT_D = 0.016                 # how deep the cut block runs back from the cut face
SECT_TOP = 0.012               # the mould steel's top above the crown


def sect(M):
    root = empty("Section", SECT)
    xs = np.linspace(SEC_X0, SEC_X1, 700)
    face = G.mould_face(xs)
    outline = [(SEC_X1, SECT_TOP), (SEC_X0, SECT_TOP)] + [(float(x), float(z)) for x, z in zip(xs, face)]
    mould = extrude_xz("Section mould", outline, 0.0, SECT_D, M["mould"], parent=root)
    mould.data.materials.append(M["cut"])
    _cut_faces(mould, 1)
    # the vent bores: boolean out of the steel, centred on the cut face (so each shows as a half-round channel)
    for xv in G.SEC_VENTS:
        z0 = float(G.mould_face(xv))
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=G.VENT_R, radius2=G.VENT_R, depth=SECT_TOP - z0 + 0.004)
        cyl = R.mesh_from(f"Vent cutter {xv}", bm)
        bpy.context.collection.objects.link(cyl)
        cyl.parent = root
        cyl.matrix_basis = Matrix.Translation((xv, 0.0, 0.5 * (SECT_TOP + z0)))
        cyl.hide_render = True
        md = mould.modifiers.new("Vent", "BOOLEAN")
        md.operation, md.solver, md.object = "DIFFERENCE", "EXACT", cyl
    rubber = extrude_xz("Section rubber", [(0, 0), (1, 0), (1, 1)], 0.0, SECT_D, M["green"], parent=root)
    bladder = extrude_xz("Section bladder", [(0, 0), (1, 0), (1, 1)], 0.0, SECT_D, M["bladder"], parent=root)
    thread = mesh_obj("Section thread", [(0, 0, 0), (1, 0, 0), (1, 1, 0)], tris=[(0, 1, 2)], mat=M["green"], parent=root)
    return {"root": root, "mould": mould, "rubber": rubber, "bladder": bladder, "thread": thread}


SEC_X0, SEC_X1 = G.SEC_X


def _cut_faces(o, slot):
    """The faces lying in the cut plane (y = 0) take the cut-steel material."""
    for p in o.data.polygons:
        if abs(p.normal.y + 1.0) < 1e-3 and abs(p.center.y) < 1e-6:
            p.material_index = slot


def rubber_outline(level, bladder_top):
    """The rubber's section: from the bladder's top up to its free surface (G.rubber_top)."""
    xs = np.linspace(SEC_X0 + 0.0002, SEC_X1 - 0.0002, 700)
    top = G.rubber_top(xs, level)
    return [(float(x), float(z)) for x, z in zip(xs, top)] + [(SEC_X1 - 0.0002, bladder_top), (SEC_X0 + 0.0002, bladder_top)]


def thread_mesh(x, z0, length, r):
    """A half-round thread of rubber up the vent bore (the cut shows its section), from z0 up `length`."""
    n, ang = 24, np.linspace(0, math.pi, 25)
    V, Q = [], []
    zs = np.linspace(z0, z0 + max(length, 1e-5), 12)
    for z in zs:
        for a in ang:
            V.append((x + r * math.cos(a), r * math.sin(a), z))
    m = len(ang)
    for i in range(len(zs) - 1):
        for j in range(m - 1):
            Q.append((i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j))
    for i in range(len(zs) - 1):                                         # the flat cut face
        Q.append((i * m, (i + 1) * m, (i + 1) * m + m - 1, i * m + m - 1))
    top = (len(zs) - 1) * m
    V.append((x, 0.0, zs[-1] + 0.3 * r))
    tris = [(top + j, top + j + 1, len(V) - 1) for j in range(m - 1)]
    return V, Q, tris


# ---------------------------------------------------------------- the spring vent cutaway

VALVE_W = 0.0075


def valve(M):
    Vv = G.Valve
    root = empty("Valve", VALVE)
    gr = 0.0005                                                     # the stem's guide hole (air leaves round the stem)
    steel = [(gr, Vv.INSERT_TOP), (gr, Vv.SHOULDER_Z), (Vv.BORE_R, Vv.SHOULDER_Z), (Vv.BORE_R, Vv.HEAD_T + 0.0003),
             (Vv.SEAT_R, Vv.HEAD_T + 0.0003), (Vv.SEAT_R, Vv.HEAD_T), (Vv.COUNTER_R, Vv.HEAD_T), (Vv.COUNTER_R, 0.0),
             (VALVE_W, 0.0), (VALVE_W, Vv.INSERT_TOP)]
    body = lathe("Vent body", steel, M["mould"], n=96, a0=0.0, a1=math.pi, parent=root)
    body.data.materials.append(M["cut"])
    _cut_faces_lathe(body, 1)
    head = empty("Valve head slide", parent=root)
    hp = [(0.0, 0.0), (Vv.HEAD_R, 0.0), (Vv.HEAD_R, Vv.HEAD_T), (Vv.STEM_R, Vv.HEAD_T), (Vv.STEM_R, Vv.HEAD_T + Vv.STEM_L), (0.0, Vv.HEAD_T + Vv.STEM_L)]
    lathe("Valve head", hp, M["tool"], n=64, parent=head)
    spring = tube("Valve spring", Vv.coil(0.0), Vv.WIRE_R, M["spring"], parent=root, sides=10)
    rubber = extrude_xz("Valve rubber", [(0, 0), (1, 0), (1, 1)], 0.0, VALVE_W, M["green"], parent=root)
    return {"root": root, "head": head, "spring": spring, "rubber": rubber}


def _cut_faces_lathe(o, slot):
    for p in o.data.polygons:
        if abs(p.normal.y) > 0.999 and abs(p.center.y) < 1e-7:
            p.material_index = slot


def valve_rubber_outline(level):
    top = min(level, -G.GAP)
    return [(-VALVE_W, top), (VALVE_W, top), (VALVE_W, top - 0.004), (-VALVE_W, top - 0.004)][::-1]


# ---------------------------------------------------------------- lights and build

def lamps(M) -> dict:
    L = {}

    def area(name, loc, target, size, colour=(1.0, 0.97, 0.93)):
        d = bpy.data.lights.new(name, "AREA")
        d.size, d.color, d.energy = size, colour, 0.0
        o = bpy.data.objects.new(name, d)
        bpy.context.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        L[name] = o
        return o
    c = PRESS + Vector((0, 0, 0.62))
    area("press_key", c + Vector((-1.6, -2.2, 2.0)), c, 1.6)
    area("press_rim", c + Vector((1.8, 1.6, 1.4)), c, 1.0, (0.85, 0.9, 1.0))
    area("press_fill", c + Vector((2.2, -1.8, 0.4)), c, 2.0)
    t = TRIM + Vector((0, 0, G.R + 0.24))
    area("trim_key", t + Vector((-1.2, -1.6, 1.6)), t, 1.2)
    area("trim_rim", t + Vector((1.2, 1.4, 1.0)), t, 0.8, (0.85, 0.9, 1.0))
    s = SECT + Vector((0, 0, 0.0))
    area("sect_key", s + Vector((-0.06, -0.12, 0.09)), s, 0.08)
    area("sect_fill", s + Vector((0.09, -0.1, -0.02)), s, 0.1, (0.9, 0.93, 1.0))
    area("sect_bounce", s + Vector((-0.06, -0.3, 0.12)), s, 0.45)     # a card behind the camera for the ground steel to mirror
    v = VALVE + Vector((0, 0, 0.003))
    area("valve_key", v + Vector((-0.03, -0.05, 0.04)), v, 0.03)
    area("valve_fill", v + Vector((0.04, -0.04, -0.01)), v, 0.04, (0.9, 0.93, 1.0))
    area("valve_bounce", v + Vector((-0.02, -0.12, 0.04)), v, 0.15)
    return L


def build() -> dict:
    M = materials()
    S = {"M": M}
    mb = Matrix.Translation(YARD + Vector((0, 0, -GROUND_Z))) @ Matrix.Rotation(math.radians(-28), 4, "Z")
    S["yard"] = tyre("Yard tyre", M, mb, n_theta=1536)
    settle(S["yard"], 0.0, None)
    S["press"] = press(M)
    S["trim"] = trimmer(M)
    S["sect"] = sect(M)
    S["valve"] = valve(M)
    S["lamps"] = lamps(M)
    # the plant bay both machines stand in: one concrete floor, painted walls and a ceiling round them (no sky indoors)
    x0, x1, y0, y1, h = PRESS.x - 8.0, TRIM.x + 8.0, PRESS.y - 6.0, PRESS.y + 2.3, 5.0
    S["plant"] = [mesh_obj("Plant floor", [(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], [(0, 1, 2, 3)], mat=M["floor"])]
    for name, lo, hi in (("back", (x0, y1, 0), (x1, y1 + 0.1, h)), ("front", (x0, y0 - 0.1, 0), (x1, y0, h)),
                         ("left", (x0 - 0.1, y0, 0), (x0, y1, h)), ("right", (x1, y0, 0), (x1 + 0.1, y1, h)),
                         ("ceiling", (x0 - 0.1, y0 - 0.1, h), (x1 + 0.1, y1 + 0.1, h + 0.1))):
        S["plant"].append(R.rbox(f"Plant {name} wall", lo, hi, M["wall"], r=0.0))
    for name, at in (("sect", SECT), ("valve", VALVE)):
        R.rbox(f"{name} backdrop", (at.x - 1, at.y + 0.25, at.z - 1), (at.x + 1, at.y + 0.26, at.z + 1), M["backdrop_macro"], r=0.0)
    return S


# ---------------------------------------------------------------- per-frame updates of the macro sets

def _extrude_data(outline, y0, y1):
    m = len(outline)
    V = [(x, y0, z) for x, z in outline] + [(x, y1, z) for x, z in outline]
    F = [(j, (j + 1) % m, m + (j + 1) % m, m + j) for j in range(m)]
    F.append(tuple(range(m))[::-1])
    F.append(tuple(range(m, 2 * m)))
    return V, F


def _set_extrusion(o, outline, y0, y1):
    V, F = _extrude_data(outline, y0, y1)
    me = o.data
    me.clear_geometry()
    me.from_pydata(V, [], F)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(30))
    me.update()


BLADDER_T = 0.0035
RUBBER_T = 0.009


def update_sect(S, level, spew):
    """The cutaway at a rubber `level` (the free surface's height between the ribs; G.rubber_top) and a thread `spew` (0..1 of
    SPEW_MAX up the bore). The rubber's underside and the bladder ride up with it."""
    o = S["sect"]
    bottom = level - RUBBER_T
    _set_extrusion(o["rubber"], rubber_outline(level, bottom), 0.0, SECT_D)
    _set_extrusion(o["bladder"], [(SEC_X0 + 0.0002, bottom - 0.00005), (SEC_X1 - 0.0002, bottom - 0.00005),
                                  (SEC_X1 - 0.0002, bottom - 0.00005 - BLADDER_T), (SEC_X0 + 0.0002, bottom - 0.00005 - BLADDER_T)][::-1],
                   0.0, SECT_D)
    xv = G.SEC_VENTS[0]
    z0 = float(G.rubber_top(np.array([xv]), level)[0])
    full = float(G.mould_face(np.array([xv]))[0]) - G.GAP
    shown = spew > 0.0 and z0 >= full - 1e-6
    V, Q, T = thread_mesh(xv, z0 - 0.0002, (0.0002 + SPEW_MAX * spew) if shown else 1e-5, G.VENT_R - 0.00006)
    replace_mesh(o["thread"], V, Q, T)
    o["thread"].hide_render = not shown


SPEW_MAX = 0.0075


def update_valve(S, level):
    """The spring vent at a rubber `level` (z of its free surface; the mould face is 0): the head rides on the rubber once it
    arrives, the spring squeezes. Returns how shut the vent is (0..1)."""
    Vv = G.Valve
    hb = Vv.head_on(level)
    closed = Vv.closed_at(hb)
    o = S["valve"]
    o["head"].location = (0.0, 0.0, hb)
    sp = o["spring"]
    pts = Vv.coil(closed)
    V, Q = [], []
    sides = 10
    for i, cpt in enumerate(pts):
        t = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        t /= np.linalg.norm(t) + 1e-12
        u = np.cross(t, [0, 0, 1.0]) if abs(t[2]) < 0.9 else np.cross(t, [1.0, 0, 0])
        u /= np.linalg.norm(u)
        v = np.cross(t, u)
        for k in range(sides):
            a = 2 * math.pi * k / sides
            V.append(cpt + Vv.WIRE_R * (math.cos(a) * u + math.sin(a) * v))
    set_verts(sp, V)
    top = min(level, -0.00005)
    _set_extrusion(o["rubber"], [(-VALVE_W, top), (VALVE_W, top), (VALVE_W, top - 0.004), (-VALVE_W, top - 0.004)], 0.0, VALVE_W)
    return closed
