"""EP.68 cab (Blender): the tractor's driver's side from inside, for the close-ups (the air gauge climbing to 125 and falling to 55,
the LOW AIR lamp, the yellow parking brake knob, the brake treadle under a boot). Everything hangs from the tractor's root in its
frame (x across, +x the right side; y forward; z up from the road; the steer axle's centre at the origin), so the cab rides with the
tractor and the road streams past its windows.

- The shell: the cab's own side profile hollowed (35 mm walls), its windshield and side window openings cut where the exterior panes
  sit; while the cab set shows, the exterior cab body is hidden and the panes take clear glass (seen through from inside).
- The dash: a moulded body from the windshield's foot to the knee panel, a brow over the cluster.
- The cluster: a tachometer and a speedometer either side of the dual-needle air pressure gauge (0-150 psi, the primary green and
  the secondary red needle, the low-air zone in red), chrome bezels, glass, three warning lamps above the air gauge (LOW AIR, PARK,
  ABS); the faces (drawn by cab_faces.py to real gauges' layouts, kept in assets/ep68_cab) lit from behind as real ones are.
- The wing: an angled panel right of the column with the yellow diamond parking brake knob and the red octagonal trailer air
  supply knob (pushed in: released; pulled out: applied), lettered as real ones are.
- The steering wheel on a steep column that comes up out of the floor (a conventional truck's), the floor and its mat, the
  floor-mounted brake treadle (a ribbed pad hinged at its heel end over the foot valve, the valve's plunger in a rubber boot), the
  driver's work boot on it and the trouser leg above.

Gauge angles: 270 degrees clockwise from the zero mark (brake_geom.needle_angle)."""
from __future__ import annotations

import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from benchmarks.air_brake import brake_geom as bg
from benchmarks.air_brake import cab_faces as CF
from benchmarks.doorhandle import door_real as R
from benchmarks.mud_flaps import flap_set as FSET
from benchmarks.wheel_off import rig as RG

CAB_OUT = [(-0.50, 1.00), (-0.50, 1.95), (-1.30, 2.86), (-1.58, 2.95), (-2.40, 2.95), (-2.40, 1.00)]   # rig.tractor's cab profile
WALL = 0.035
WS_A, WS_B = Vector((0.0, -0.50, 1.95)), Vector((0.0, -1.30, 2.86))                                     # the windshield's slope
SIDE_WIN = [(-0.66, 2.02), (-1.24, 2.70), (-1.95, 2.70), (-1.95, 2.02)]                                  # (y, z)
FLOOR_Z = 1.06
EXTERIOR = ("Cab", "Door seams -1", "Door seams 1")         # hidden while the cab set shows (the camera is inside the cab's body)
PANES = ("Windshield", "Side window -1", "Side window 1")

DASH = [(-0.540, 1.950), (-0.600, 2.005), (-0.780, 1.990), (-0.890, 1.968), (-0.918, 1.940), (-1.022, 1.700), (-1.020, 1.560),
        (-0.950, 1.440), (-0.850, 1.380), (-0.700, 1.345), (-0.540, 1.330)]
BROW = [(-0.918, 1.940), (-0.930, 1.986), (-0.995, 2.012), (-1.058, 1.998), (-1.066, 1.982), (-1.000, 1.974), (-0.945, 1.955)]

# the cluster: its centre and its face's normal (toward the driver's eyes)
EYE = Vector((-0.55, -1.95, 2.29))
CLUSTER_O = Vector((-0.55, -0.99, 1.82))
CLUSTER_N = (EYE - CLUSTER_O).normalized()
PLATE_W, PLATE_H, PLATE_D = 0.66, 0.232, 0.035
GAUGES = {"tach": {"uv": (-0.200, -0.005), "r": 0.068, "max": 30.0},     # rpm x 100
          "air": {"uv": (0.0, -0.005), "r": 0.058, "max": bg.GAUGE_MAX},  # psi
          "speed": {"uv": (0.200, -0.005), "r": 0.068, "max": 90.0}}     # mph
NEEDLE_W = {"pri": (0.0031, 0.0042), "sec": (0.0020, 0.0028), "one": (0.0031, 0.0042)}   # (the secondary under the primary)
LAMPS = {"low_air": {"u": 0.0, "text": "LOW AIR", "col": (1.0, 0.07, 0.03)},
         "park": {"u": -0.046, "text": "PARK", "col": (1.0, 0.07, 0.03)},
         "abs": {"u": 0.046, "text": "ABS", "col": (1.0, 0.50, 0.02)}}
LAMP_V, LAMP_W, LAMP_H = 0.090, 0.038, 0.016
LAMP_ON = 14.0                                               # the lit legend's emission strength

# the wing and its knobs (the pull-out travel along the wing's normal)
WING_O = Vector((-0.12, -1.030, 1.585))
WING_N = Vector((-0.457, -0.765, 0.446)).normalized()
KNOB_TRAVEL = 0.042
# the steering wheel: its centre, its face tilted 40 degrees from level toward the driver, its column down to the floor
WHEEL_O = Vector((-0.55, -1.42, 1.66))
WHEEL_TILT = math.radians(40.0)
WHEEL_N = Vector((0.0, -math.sin(WHEEL_TILT), math.cos(WHEEL_TILT)))
WHEEL_R, RIM_R = 0.232, 0.0165
# the treadle: its hinge (the heel end, low), the pad rising forward at REST_DEG; pressed, PRESS_DEG less
TREADLE_HINGE = Vector((-0.40, -1.02, FLOOR_Z + 0.03))
TREADLE_LEN, TREADLE_W, PAD_TOP = 0.27, 0.105, 0.024
REST_DEG, PRESS_DEG = 34.0, 7.0
VALVE_Y, VALVE_TOP = -0.84, FLOOR_Z + 0.060
ROLLER_R = 0.009                                             # the plunger's roller under the treadle's frame
BOOT_ON_PAD = 0.045                                          # the boot's origin along the pad from the hinge (its heel at the hinge)
KNEE = Vector((-0.36, -1.36, 1.58))                          # (right of the column, clear of the wheel's hub)


# ---------------------------------------------------------------- small helpers

def _frame(origin: Vector, x_axis: Vector, normal: Vector) -> Matrix:
    """A frame at origin: local z the normal, local x along x_axis (made square to it), local y = z x x."""
    z = normal.normalized()
    x = (x_axis - z * x_axis.dot(z)).normalized()
    y = z.cross(x)
    M = Matrix.Identity(4)
    for i in range(3):
        M[i][0], M[i][1], M[i][2], M[i][3] = x[i], y[i], z[i], origin[i]
    return M


def _mesh(name, verts, faces, mats, uvs=None, parent=None, part="cab", smooth=False, sharp=30.0, mb=None):
    """A mesh object; uvs: one (u, v) per vertex, optional."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(int(i) for i in f) for f in faces])
    me.validate()
    for m in mats:
        me.materials.append(m)
    if uvs is not None:
        lay = me.uv_layers.new(name="UVMap")
        for poly in me.polygons:
            for li in poly.loop_indices:
                lay.data[li].uv = uvs[me.loops[li].vertex_index]
    if smooth:
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(sharp))
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    if parent is not None:
        o.parent = parent
    if mb is not None:
        o.matrix_basis = mb
    o["part"] = part
    return o


def _empty(name, parent, mb):
    o = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(o)
    o.parent = parent
    o.matrix_basis = mb
    return o


def _lathe_z(name, prof, mat, parent, n=96, mb=None, smooth=True, close=True):
    """A solid of revolution about local z from an (r, w) outline; r = 0 points close it on the axis; close: the outline's ends
    joined (a ring)."""
    bm = bmesh.new()
    rings = []
    for r, w in prof:
        if r < 1e-6:
            rings.append([bm.verts.new((0.0, 0.0, w))])
        else:
            rings.append([bm.verts.new((r * math.cos(2 * math.pi * j / n), r * math.sin(2 * math.pi * j / n), w)) for j in range(n)])
    pairs = list(zip(rings[:-1], rings[1:]))
    if close and len(rings[0]) > 1 and len(rings[-1]) > 1:
        pairs.append((rings[-1], rings[0]))
    for a, b in pairs:
        if len(a) == 1 and len(b) == 1:
            continue
        if len(a) == 1:
            for j in range(n):
                bm.faces.new((a[0], b[(j + 1) % n], b[j]))
        elif len(b) == 1:
            for j in range(n):
                bm.faces.new((a[j], a[(j + 1) % n], b[0]))
        else:
            for j in range(n):
                bm.faces.new((a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return RG._finish(name, bm, [mat], "cab", parent, mb, smooth=smooth, sharp=40.0)


def _disc(name, r, w, mat, parent, n=128):
    """A flat disc facing +z at height w, its UVs the unit square over the disc (for a drawn face)."""
    V = [(0.0, 0.0, w)] + [(r * math.cos(2 * math.pi * j / n), r * math.sin(2 * math.pi * j / n), w) for j in range(n)]
    F = [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)]
    uvs = [(0.5 + 0.5 * x / r, 0.5 + 0.5 * y / r) for x, y, _ in V]
    return _mesh(name, V, F, [mat], uvs=uvs, parent=parent)


def _rect(name, w, h, z, mat, parent, mb=None):
    V = [(-w / 2, -h / 2, z), (w / 2, -h / 2, z), (w / 2, h / 2, z), (-w / 2, h / 2, z)]
    return _mesh(name, V, [(0, 1, 2, 3)], [mat], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], parent=parent, mb=mb)


def _prism(name, outline, z0, z1, mat, parent, bevel=0.0, seg=3, mb=None):
    """An (x, y) outline extruded along local z from z0 to z1, its edges rounded."""
    bm = bmesh.new()
    a = [bm.verts.new((x, y, z0)) for x, y in outline]
    b = [bm.verts.new((x, y, z1)) for x, y in outline]
    n = len(outline)
    for i in range(n):
        bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(list(reversed(a)))
    bm.faces.new(b)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=seg, profile=0.5, affect="EDGES", clamp_overlap=True)
    return RG._finish(name, bm, [mat], "cab", parent, mb, sharp=35.0)


def _offset_poly(poly, d):
    """A convex (y, z) polygon moved inward by d (each edge's line offset, neighbours intersected)."""
    P = [np.array(p, float) for p in poly]
    n = len(P)
    area = sum(P[i][0] * P[(i + 1) % n][1] - P[(i + 1) % n][0] * P[i][1] for i in range(n))
    sgn = 1.0 if area > 0 else -1.0
    lines = []
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]
        t = (b - a) / np.linalg.norm(b - a)
        lines.append((a + d * sgn * np.array((-t[1], t[0])), t))
    out = []
    for i in range(n):
        (p1, t1), (p2, t2) = lines[i - 1], lines[i]
        s = np.linalg.solve(np.array([t1, -t2]).T, p2 - p1)
        out.append(tuple(p1 + s[0] * t1))
    return out


def _sock(node, ident):
    return next(s for s in node.inputs if s.identifier == ident)


def _out(node, ident):
    return next(s for s in node.outputs if s.identifier == ident)


# ---------------------------------------------------------------- drawn faces (cab_faces.py draws them; Blender loads them)

dial_deg = CF.dial_deg


def _img(name: str):
    path = CF.path(name)
    if not path.exists():
        raise FileNotFoundError(f"{path}: draw the cab's faces first (python3 -m benchmarks.air_brake.cab_faces)")
    img = bpy.data.images.load(str(path), check_existing=False)
    img.pack()
    return img


def _uv_tex(mt, img):
    nt = mt.node_tree
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.image = img
    tx.interpolation = "Cubic"
    uv = nt.nodes.new("ShaderNodeUVMap")
    uv.uv_map = "UVMap"
    nt.links.new(uv.outputs["UV"], tx.inputs["Vector"])
    return tx


def face_mat(name, img, glow=0.6):
    """A printed face lit from behind: its colour, and its light (white markings glow, the black face does not)."""
    mt = R.pbr(name, (1, 1, 1), 0.38)
    b = R.bsdf(mt)
    tx = _uv_tex(mt, img)
    mt.node_tree.links.new(tx.outputs["Color"], b.inputs["Base Color"])
    mt.node_tree.links.new(tx.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = glow
    return mt


def decal_mat(name, img, rough=0.4):
    """Printed lettering: its colour where it is, transparent elsewhere."""
    mt = R.pbr(name, (1, 1, 1), rough)
    b = R.bsdf(mt)
    tx = _uv_tex(mt, img)
    mt.node_tree.links.new(tx.outputs["Color"], b.inputs["Base Color"])
    mt.node_tree.links.new(tx.outputs["Alpha"], b.inputs["Alpha"])
    return mt


def lamp_mat(name, img, col):
    """A warning lamp's window: black glass with its legend faintly printed; lit, the legend glows (node "lamp" holds the strength)."""
    mt = R.pbr(name, (0.012, 0.012, 0.012), 0.12)
    nt = mt.node_tree
    b = R.bsdf(mt)
    tx = _uv_tex(mt, img)
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.name = "lamp"
    mul.inputs[1].default_value = 0.0
    nt.links.new(tx.outputs["Alpha"], mul.inputs[0])
    b.inputs["Emission Color"].default_value = (*col, 1.0)
    nt.links.new(mul.outputs[0], b.inputs["Emission Strength"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    _sock(mix, "A_Color").default_value = (0.012, 0.012, 0.012, 1.0)
    _sock(mix, "B_Color").default_value = (col[0] * 0.12, col[1] * 0.12, col[2] * 0.12, 1.0)
    nt.links.new(tx.outputs["Alpha"], _sock(mix, "Factor_Float"))
    nt.links.new(_out(mix, "Result_Color"), b.inputs["Base Color"])
    return mt


def set_lamp(mt, strength):
    mt.node_tree.nodes["lamp"].inputs[1].default_value = float(strength)


# ---------------------------------------------------------------- materials

def materials(M) -> dict:
    C = {}
    C["dash"] = R.pbr("Dash plastic", (0.030, 0.030, 0.032), 0.58)
    R.micro(C["dash"], scale=900.0, bump=0.08, rough_var=0.18)
    C["dash_top"] = R.pbr("Dash top", (0.036, 0.035, 0.036), 0.72)
    R.micro(C["dash_top"], scale=600.0, bump=0.10, rough_var=0.15)
    C["trim"] = R.pbr("Cab trim", (0.10, 0.10, 0.103), 0.62)
    R.micro(C["trim"], scale=500.0, bump=0.05, rough_var=0.15)
    C["panel"] = R.pbr("Cluster panel", (0.012, 0.012, 0.013), 0.40)
    C["chrome"] = R.pbr("Bezel chrome", (0.80, 0.80, 0.82), 0.10, 1.0)
    C["satin"] = R.pbr("Satin metal", (0.55, 0.55, 0.56), 0.32, 1.0)
    C["gglass"] = FSET.glass_pov("Gauge glass")
    for key, col in (("needle_g", (0.10, 0.85, 0.22)), ("needle_r", (0.95, 0.10, 0.06)), ("needle_w", (0.95, 0.95, 0.92))):
        C[key] = R.pbr(f"Needle {key[-1]}", col, 0.35, Emission_Color=(*col, 1.0), Emission_Strength=0.8)
    C["hubcap"] = R.pbr("Needle cap", (0.02, 0.02, 0.02), 0.3)
    C["leather"] = R.pbr("Wheel rim", (0.022, 0.021, 0.021), 0.55)
    R.micro(C["leather"], scale=1400.0, bump=0.12, rough_var=0.2)
    C["rubber"] = R.pbr("Treadle rubber", (0.025, 0.025, 0.025), 0.75)
    C["mat"] = R.pbr("Floor mat", (0.030, 0.030, 0.031), 0.85)
    R.micro(C["mat"], scale=300.0, bump=0.15, rough_var=0.1)
    C["yellow"] = R.pbr("Knob yellow", (0.86, 0.60, 0.03), 0.30, Coat_Weight=0.4, Coat_Roughness=0.2)
    C["red"] = R.pbr("Knob red", (0.62, 0.03, 0.02), 0.30, Coat_Weight=0.4, Coat_Roughness=0.2)
    C["boot"] = R.pbr("Boot leather", (0.16, 0.085, 0.040), 0.55)
    R.micro(C["boot"], scale=700.0, bump=0.18, rough_var=0.25, smudge=0.3)
    C["sole"] = R.pbr("Boot sole", (0.030, 0.028, 0.026), 0.8)
    C["lace"] = R.pbr("Boot lace", (0.12, 0.08, 0.05), 0.7)
    C["denim"] = R.pbr("Work trousers", (0.055, 0.062, 0.075), 0.85)
    R.micro(C["denim"], scale=2500.0, bump=0.2, rough_var=0.1)
    C["pane"] = FSET.glass_pov("Cab glass from inside")
    M.update({f"cab_{k}": v for k, v in C.items()})
    return C


# ---------------------------------------------------------------- the parts

def _shell(C, root):
    """The cab hollowed: the outer profile less a 35 mm smaller one, the windshield and the side windows cut through where the panes
    are."""
    outer = RG.extrude_x("Cab shell", CAB_OUT, -1.20, 1.20, C["trim"], "cab", root)
    cuts = [RG.extrude_x("Cab cut in", _offset_poly(CAB_OUT, WALL), -1.20 + WALL, 1.20 - WALL, C["trim"], "cab", root)]
    t = (WS_B - WS_A).normalized()
    nrm = Vector((0.0, t.z, -t.y))
    if nrm.y < 0:
        nrm = -nrm
    a0, a1 = WS_A + t * 0.10, WS_A + t * ((WS_B - WS_A).length - 0.09)
    quad = [a0 - nrm * 0.12, a1 - nrm * 0.12, a1 + nrm * 0.12, a0 + nrm * 0.12]
    cuts.append(RG.extrude_x("Cut windshield", [(p.y, p.z) for p in quad], -1.06, 1.06, C["trim"], "cab", root))
    for s in (-1, 1):
        x0, x1 = sorted((s * 1.10, s * 1.30))
        cuts.append(RG.extrude_x(f"Cut side {s}", SIDE_WIN, x0, x1, C["trim"], "cab", root))
    RG.boolean_cut(outer, cuts)
    return outer


def _dash(C, root):
    dash = RG.extrude_x("Dash", DASH, -1.16, 1.16, C["dash"], "cab", root, bevel=0.012, seg=3)
    brow = RG.extrude_x("Cluster brow", BROW, -0.885, -0.215, C["dash_top"], "cab", root, bevel=0.008, seg=3)
    return [dash, brow]


def _gauge(C, P, key, face) -> dict:
    g = GAUGES[key]
    u, v = g["uv"]
    r = g["r"]
    gm = _empty(f"Gauge {key}", P, Matrix.Translation((u, v, 0.0)))
    disc = _disc(f"Gauge face {key}", r, 0.0012, face, gm)
    bezel = _lathe_z(f"Gauge bezel {key}", [(r + 0.0004, 0.0004), (r + 0.0004, 0.0040), (r + 0.0012, 0.0105), (r + 0.0060, 0.0118),
                                           (r + 0.0098, 0.0082), (r + 0.0106, 0.0004)], C["chrome"], gm)
    glass = _lathe_z(f"Gauge glass {key}", [(0.0, 0.0078), (r + 0.0011, 0.0078), (r + 0.0011, 0.0094), (0.0, 0.0094)], C["gglass"], gm,
                     smooth=False)
    cap = _lathe_z(f"Needle cap {key}", [(0.0, 0.0024), (0.0090, 0.0024), (0.0085, 0.0050), (0.0060, 0.0062), (0.0, 0.0062)],
                   C["hubcap"], gm, n=48)
    needles, blades = {}, []
    spec = {"pri": (C["needle_g"], 0.88), "sec": (C["needle_r"], 0.80)} if key == "air" else {"one": (C["needle_w"], 0.86)}
    for k, (mat, ln) in spec.items():
        nf = _empty(f"Needle {key} {k}", gm, Matrix.Identity(4))
        L, T, w = ln * r, 0.22 * r, 0.0040
        z0, z1 = NEEDLE_W[k]
        blades.append(_prism(f"Needle blade {key} {k}", [(-w / 2, -T), (w / 2, -T), (w * 0.28, L), (-w * 0.28, L)], z0, z1, mat, nf,
                             bevel=0.0003, seg=1))
        needles[k] = nf
    return {"root": gm, "face": disc, "bezel": bezel, "glass": glass, "cap": cap, "needles": needles, "blades": blades}


def _cluster(C, root) -> dict:
    P = _empty("Cluster", root, _frame(CLUSTER_O, Vector((1.0, 0.0, 0.0)), CLUSTER_N))
    plate = _prism("Cluster panel", RG.rrect(PLATE_W, PLATE_H, 0.03), -PLATE_D, 0.0, C["panel"], P, bevel=0.002, seg=2)
    gauges = {k: _gauge(C, P, k, face_mat(f"Gauge face {k}", _img(k))) for k in GAUGES}
    lamps, lamp_objs = {}, []
    for k, L in LAMPS.items():
        mt = lamp_mat(f"Lamp {k}", _img(f"lamp_{k}"), L["col"])
        lm = _empty(f"Lamp {k}", P, Matrix.Translation((L["u"], LAMP_V, 0.0)))
        lamp_objs.append(_rect(f"Lamp window {k}", LAMP_W, LAMP_H, 0.0010, mt, lm))
        lamp_objs.append(_prism(f"Lamp frame {k}", RG.rrect(LAMP_W + 0.005, LAMP_H + 0.005, 0.002), 0.0, 0.0008, C["dash"], lm))
        lamps[k] = mt
    return {"root": P, "gauges": gauges, "lamps": lamps, "plate": plate, "lamp_objs": lamp_objs}


def _knob_shape(kind):
    if kind == "diamond":                                        # 40 mm corner to corner
        d = 0.020
        return [(0.0, -d), (d, 0.0), (0.0, d), (-d, 0.0)], 0.0045
    rr = 0.0185 / math.cos(math.pi / 8)                          # an octagon 37 mm across its flats
    return [(rr * math.cos(math.pi / 8 + k * math.pi / 4), rr * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)], 0.003


def _wing(C, root) -> dict:
    Wg = _empty("Wing", root, _frame(WING_O, Vector((1.0, 0.0, 0.0)), WING_N))
    panel = _prism("Wing panel", RG.rrect(0.25, 0.135, 0.02), -0.060, 0.0, C["dash"], Wg, bevel=0.006, seg=3)
    knobs, parts = {}, [panel]
    for key, kind, u, mat in (("park", "diamond", -0.052, C["yellow"]), ("trailer", "octagon", 0.054, C["red"])):
        base = _empty(f"Knob base {key}", Wg, Matrix.Translation((u, 0.008, 0.0)))
        parts.append(_lathe_z(f"Knob bezel {key}", [(0.0058, 0.0), (0.0115, 0.0), (0.0115, 0.0028), (0.0078, 0.0044), (0.0058, 0.0044)],
                              C["satin"], base, n=48))
        mv = _empty(f"Knob {key}", base, Matrix.Identity(4))
        shaft = _lathe_z(f"Knob shaft {key}", [(0.0, -0.040), (0.0050, -0.040), (0.0050, 0.016), (0.0, 0.016)], C["satin"], mv, n=32)
        shape, bev = _knob_shape(kind)
        body = _prism(f"Knob body {key}", shape, 0.012, 0.034, mat, mv, bevel=bev, seg=3)
        side = 0.019 if kind == "diamond" else 0.024
        dec = _rect(f"Knob legend {key}", side, side, 0.0342, decal_mat(f"Knob legend {key}", _img(f"knob_{key}")), mv)
        plate = _rect(f"Knob plate {key}", 0.050, 0.0156, 0.0004, decal_mat(f"Knob plate {key}", _img(f"plate_{key}")), Wg,
                      mb=Matrix.Translation((u, -0.034, 0.0)))
        knobs[key] = mv
        parts += [shaft, body, dec, plate]
    return {"root": Wg, "knobs": knobs, "parts": parts}


def _torus(name, R0, r0, mat, parent, nu=128, nv=20, squash=1.12):
    V, F = [], []
    for i in range(nu):
        a = 2 * math.pi * i / nu
        for j in range(nv):
            b = 2 * math.pi * j / nv
            rr = R0 + r0 * math.cos(b)
            V.append((rr * math.cos(a), rr * math.sin(a), r0 * squash * math.sin(b)))
    for i in range(nu):
        for j in range(nv):
            F.append((i * nv + j, i * nv + (j + 1) % nv, ((i + 1) % nu) * nv + (j + 1) % nv, ((i + 1) % nu) * nv + j))
    return _mesh(name, V, F, [mat], parent=parent, smooth=True, sharp=80.0)


def _wheel(C, root) -> dict:
    Wh = _empty("Steering wheel", root, _frame(WHEEL_O, Vector((1.0, 0.0, 0.0)), WHEEL_N))
    rim = _torus("Wheel rim", WHEEL_R, RIM_R, C["leather"], Wh)
    parts = [rim]
    for k, ang in enumerate((0.0, 180.0, 270.0)):                 # three spokes: left, right, down
        a = math.radians(ang)
        d = Vector((math.cos(a), math.sin(a), 0.0))
        side = Vector((-math.sin(a), math.cos(a), 0.0))
        w0, w1 = (0.050, 0.034) if ang != 270.0 else (0.060, 0.044)
        p0, p1 = d * 0.068 + Vector((0, 0, -0.024)), d * (WHEEL_R - 0.006)
        outline = [p0 - side * w0 / 2, p1 - side * w1 / 2, p1 + side * w1 / 2, p0 + side * w0 / 2]
        bm = bmesh.new()
        lo = [bm.verts.new(tuple(p + Vector((0, 0, -0.007)))) for p in outline]
        hi = [bm.verts.new(tuple(p + Vector((0, 0, 0.005)))) for p in outline]
        for i in range(4):
            bm.faces.new((lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]))
        bm.faces.new(list(reversed(lo)))
        bm.faces.new(hi)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.004, segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
        parts.append(RG._finish(f"Wheel spoke {k}", bm, [C["dash"]], "cab", Wh, sharp=35.0))
    parts.append(_lathe_z("Wheel hub", [(0.0, -0.012), (0.078, -0.012), (0.086, -0.026), (0.082, -0.054), (0.052, -0.066),
                                        (0.0, -0.066)], C["dash"], Wh, n=64))
    parts.append(_lathe_z("Horn pad", [(0.0, -0.013), (0.068, -0.013), (0.066, -0.006), (0.058, 0.002), (0.0, 0.004)], C["dash_top"],
                          Wh, n=64))
    foot = (WHEEL_O.z - FLOOR_Z) / math.cos(WHEEL_TILT)          # the column's length from the hub to the floor
    col_len = foot - 0.06
    parts.append(RG.cyls("Steering column", [((0.0, 0.0, -0.06 - col_len / 2), (0, 0, 1), 0.032, col_len)], C["dash"], "cab", Wh,
                         seg=32))
    parts.append(RG.cyls("Column shroud", [((0.0, 0.0, -0.17), (0, 0, 1), 0.060, 0.20)], C["dash"], "cab", Wh, seg=48, r_bevel=0.012))
    parts.append(_lathe_z("Column boot", [(0.0, -foot + 0.002), (0.085, -foot + 0.002), (0.074, -foot + 0.020), (0.052, -foot + 0.040),
                                          (0.040, -foot + 0.075), (0.0, -foot + 0.075)], C["rubber"], Wh, n=48))
    return {"root": Wh, "rim": rim, "parts": parts}


def _floor(C, root):
    f = RG.boxes("Cab floor mat", [((-1.16, -2.36, FLOOR_Z - 0.012), (1.16, -0.55, FLOOR_Z))], C["mat"], "cab", root, r=0.004)
    ribs = RG.boxes("Floor mat ribs", [((-1.0, y, FLOOR_Z - 0.001), (0.30, y + 0.012, FLOOR_Z + 0.004))
                                       for y in np.arange(-1.90, -0.80, 0.036)], C["mat"], "cab", root, r=0.0015)
    return [f, ribs]


def _treadle(C, root) -> dict:
    """The foot valve on the floor and its treadle: a ribbed pad hinged at the heel end, rising forward; under its front, the valve's
    body and its plunger in a rubber boot."""
    hx, hy = TREADLE_HINGE.x, TREADLE_HINGE.y
    base = RG.boxes("Treadle base", [((hx - 0.075, hy - 0.030, FLOOR_Z), (hx + 0.075, VALVE_Y + 0.07, FLOOR_Z + 0.012))], C["dash"], "cab",
                    root, r=0.005)
    brackets = RG.boxes("Treadle brackets", [((hx + s * 0.064 - 0.006, hy - 0.022, FLOOR_Z + 0.010),
                                              (hx + s * 0.064 + 0.006, hy + 0.022, TREADLE_HINGE.z + 0.014)) for s in (-1, 1)],
                        C["satin"], "cab", root, r=0.003)
    valve = RG.cyls("Foot valve", [((hx, VALVE_Y, (FLOOR_Z + 0.012 + VALVE_TOP) / 2), (0, 0, 1), 0.044, VALVE_TOP - FLOOR_Z - 0.012)],
                    C["dash"], "cab", root, seg=48, r_bevel=0.004)
    pin = RG.cyls("Treadle hinge pin", [((hx, hy, TREADLE_HINGE.z), (1, 0, 0), 0.008, 0.140)], C["satin"], "cab", root, seg=20)
    pf = _empty("Treadle", root, Matrix.Translation(TREADLE_HINGE))
    pad = RG.boxes("Treadle pad", [((-TREADLE_W / 2, -0.012, 0.004), (TREADLE_W / 2, TREADLE_LEN, PAD_TOP - 0.004))], C["rubber"], "cab",
                   pf, r=0.005)
    ribs = RG.boxes("Treadle ribs", [((-TREADLE_W / 2 + 0.008, y, PAD_TOP - 0.006), (TREADLE_W / 2 - 0.008, y + 0.008, PAD_TOP))
                                     for y in np.arange(0.016, TREADLE_LEN - 0.016, 0.022)], C["rubber"], "cab", pf, r=0.002)
    frame = RG.boxes("Treadle frame", [((-TREADLE_W / 2 - 0.005, -0.016, -0.006), (TREADLE_W / 2 + 0.005, TREADLE_LEN - 0.008, 0.005))],
                     C["satin"], "cab", pf, r=0.003)
    knuckle = RG.cyls("Treadle knuckle", [((0.0, 0.0, 0.0), (1, 0, 0), 0.014, 0.112)], C["satin"], "cab", pf, seg=24)
    boot = _lathe_z("Plunger boot", [(0.0, 0.0), (0.030, 0.0), (0.026, 0.010), (0.031, 0.020), (0.025, 0.030), (0.029, 0.040),
                                     (0.020, 0.050), (0.012, 0.054), (0.0, 0.054)], C["rubber"], root, n=40)
    plunger = RG.cyls("Plunger", [((0.0, 0.0, -0.030), (0, 0, 1), 0.006, 0.060), ((0.0, 0.0, 0.0), (1, 0, 0), ROLLER_R, 0.030)],
                      C["satin"], "cab", root, seg=24)
    return {"pf": pf, "parts": [base, brackets, valve, pin, pad, ribs, frame, knuckle], "boot": boot, "plunger": plunger}


def _foot_halfwidth(f):
    """The sole's half-width (m) along the boot, f from the heel (0) to the toe (1): a heel, a narrower waist, the ball, the toe."""
    knots = [(0.0, 0.010), (0.03, 0.028), (0.10, 0.036), (0.25, 0.037), (0.45, 0.041), (0.66, 0.050), (0.74, 0.052), (0.86, 0.047),
             (0.94, 0.036), (0.985, 0.020), (1.0, 0.004)]
    xs, ys = zip(*knots)
    return float(np.interp(f, xs, ys))


def _boot_top(f):
    """The upper's height (m) above the sole's foot: the shaft at the back, the instep, the toe cap."""
    knots = [(0.0, 0.150), (0.10, 0.168), (0.26, 0.160), (0.38, 0.122), (0.56, 0.092), (0.76, 0.068), (0.88, 0.058), (0.95, 0.046),
             (0.99, 0.030), (1.0, 0.024)]
    xs, ys = zip(*knots)
    return float(np.interp(f, xs, ys))


BOOT_X0, BOOT_X1 = -0.040, 0.270


def _boot(C, parent) -> dict:
    """A work boot (heel at the back of its origin, x toward the toe, z up): the upper lofted over foot-shaped sections a little
    inside the welted lug sole; laces across the instep. The trouser leg above is posed toward the knee."""
    bf = _empty("Driver boot", parent, Matrix.Identity(4))
    L = BOOT_X1 - BOOT_X0
    nring, nsec = 32, 40
    fs = 0.5 - 0.5 * np.cos(np.linspace(0.0, math.pi, nsec))        # denser at both ends
    V, F = [], []
    zb = 0.020
    for f in fs:
        x = BOOT_X0 + 0.003 + (L - 0.006) * f
        w = max(0.002, _foot_halfwidth(f) - 0.003)
        top = _boot_top(f)
        for j in range(nring):
            a = 2 * math.pi * j / nring
            ca, sa = math.cos(a), math.sin(a)
            y = w * math.copysign(abs(ca) ** 0.45, ca)
            lift = 0.5 + 0.5 * math.copysign(abs(sa) ** (0.55 if sa > 0 else 0.25), sa)
            V.append((x, y, zb + (top - zb) * lift))
    for i in range(nsec - 1):
        for j in range(nring):
            a, b = i * nring + j, i * nring + (j + 1) % nring
            F.append((a, b, b + nring, a + nring))
    V.append((BOOT_X0 + 0.002, 0.0, zb + 0.5 * (_boot_top(0.0) - zb)))
    V.append((BOOT_X1 - 0.002, 0.0, zb + 0.4 * (_boot_top(1.0) - zb)))
    c0, c1 = len(V) - 2, len(V) - 1
    for j in range(nring):
        F.append((c0, (j + 1) % nring, j))
        F.append((c1, (nsec - 1) * nring + j, (nsec - 1) * nring + (j + 1) % nring))
    upper = _mesh("Boot upper", V, F, [C["boot"]], parent=bf, smooth=True, sharp=75.0)
    outline = []
    for f in np.linspace(0.0, 1.0, 36):
        outline.append((BOOT_X0 + L * f, -_foot_halfwidth(f) - 0.002))
    for f in np.linspace(1.0, 0.0, 36)[1:-1]:
        outline.append((BOOT_X0 + L * f, _foot_halfwidth(f) + 0.002))
    sole = _prism("Boot sole", outline, 0.0, zb + 0.002, C["sole"], bf, bevel=0.004, seg=2)
    heel = _prism("Boot heel", [(x, y) for x, y in outline if x < BOOT_X0 + 0.30 * L], -0.010, 0.002, C["sole"], bf, bevel=0.003, seg=2)
    lugs = RG.boxes("Boot lugs", [((x, -_foot_halfwidth((x - BOOT_X0) / L) + 0.006, -0.006),
                                   (x + 0.014, _foot_halfwidth((x - BOOT_X0) / L) - 0.006, 0.001))
                                  for x in np.arange(BOOT_X0 + 0.30 * L, BOOT_X1 - 0.030, 0.026)], C["sole"], "cab", bf, r=0.003)
    lace_specs = []
    for f in np.linspace(0.40, 0.62, 5):
        x = BOOT_X0 + L * f
        z = _boot_top(f) - 0.0015
        lace_specs.append(((x, 0.0, z), (0, 1, 0), 0.0022, 2 * (_foot_halfwidth(f) - 0.003) * 0.55))
    laces = RG.cyls("Boot laces", lace_specs, C["lace"], "cab", bf, seg=10)
    leg_f = _empty("Driver shin", parent, Matrix.Identity(4))
    leg = RG.cyls("Driver trouser", [((0.0, 0.0, 0.30), (0, 0, 1), 0.066, 0.60)], C["denim"], "cab", leg_f, seg=48)
    hem = RG.cyls("Trouser hem", [((0.0, 0.0, 0.012), (0, 0, 1), 0.069, 0.024)], C["denim"], "cab", leg_f, seg=48, r_bevel=0.005)
    return {"bf": bf, "parts": [upper, sole, heel, lugs, laces], "leg_f": leg_f, "leg": [leg, hem]}


# ---------------------------------------------------------------- the whole set

def _park_wipers(root) -> None:
    """The shared tractor's two wiper arms stand up the windshield (0.55 m bars from its foot, one right in front of the driver's
    eye); a parked wiper lies along the glass's foot. Turn each 84 degrees about its pivot, in the glass's plane, toward the
    passenger's side, so from the seat they are a thin dark line just over the dash, as in a real cab."""
    o = next((k for k in root.children_recursive if k.name == "Wiper arms"), None)
    if o is None:
        return
    a, b = Vector((0.0, -0.50, 1.95)), Vector((0.0, -1.30, 2.86))       # the rig's windshield slope (wheel_off.rig)
    t = (b - a).normalized()
    nrm = Vector((0.0, t.z, -t.y))
    if nrm.y < 0:
        nrm = -nrm
    p0 = a + t * 0.10 + nrm * 0.001
    Mw = Matrix.Translation(p0 + nrm * 0.010) @ Matrix.Rotation(-math.atan2(t.y, t.z), 4, "X")
    Mi = Mw.inverted()
    R = Matrix.Rotation(math.radians(84.0), 4, "Y")
    for v in o.data.vertices:
        q = Mi @ v.co
        piv = Vector((-0.55 if q.x < -0.05 else 0.45, 0.006, 0.02))
        v.co = Mw @ (piv + R @ (q - piv))
    o.data.update()


def build(M, rig) -> dict:
    root = rig["tractor"]["root"]
    _park_wipers(root)
    before = set(bpy.data.objects.keys())
    C = materials(M)
    shell = _shell(C, root)
    dash = _dash(C, root)
    cl = _cluster(C, root)
    wg = _wing(C, root)
    wh = _wheel(C, root)
    fl = _floor(C, root)
    tr = _treadle(C, root)
    bt = _boot(C, tr["pf"])
    objs = [bpy.data.objects[k] for k in bpy.data.objects.keys() if k not in before]
    kids = {o.name: o for o in root.children_recursive}
    outside = [kids[n] for n in EXTERIOR if n in kids]
    panes = [kids[n] for n in PANES if n in kids]
    Cb = {"root": root, "C": C, "shell": shell, "dash": dash, "cluster": cl, "wing": wg, "wheel": wh, "floor": fl, "treadle": tr,
          "boot": bt, "objs": objs, "outside": outside, "panes": panes, "pane_mats": {o.name: o.data.materials[0] for o in panes},
          "shown": None}
    show(Cb, False)
    pose(Cb, {})
    return Cb


def show(Cb, on: bool) -> None:
    """The cab set in (the exterior cab body hidden, the panes clear from inside) or out."""
    if Cb["shown"] is on:
        return
    for o in Cb["objs"]:
        if o.type == "MESH":
            o.hide_render = not on
            o.hide_viewport = not on
    for o in Cb["outside"]:
        o.hide_render = on
        o.hide_viewport = on
    for o in Cb["panes"]:
        o.data.materials[0] = Cb["C"]["pane"] if on else Cb["pane_mats"][o.name]
    Cb["shown"] = on


def _rot_z(deg):
    return Matrix.Rotation(-math.radians(deg), 4, "Z")          # clockwise as the driver sees the dial (local z toward them)


def pad_angle(pedal: float) -> float:
    return math.radians(REST_DEG - PRESS_DEG * min(1.0, max(0.0, pedal)))


def pose(Cb, st: dict) -> dict:
    """The needles (psi primary and secondary, mph, rpm x 100), the lamps (lamp 0-1: LOW AIR's light), the parking knob (0 in, 1
    out), the treadle (0 up, 1 down) with the boot on it and the shin toward the knee."""
    psi = float(st["psi"]) if st.get("psi") is not None else 120.0
    psi2 = float(st.get("psi_sec", psi - 3.0))
    mph = float(st.get("mph") or 0.0)
    rpm = float(st.get("rpm") or 6.0)
    G = Cb["cluster"]["gauges"]
    G["air"]["needles"]["pri"].matrix_basis = _rot_z(dial_deg(min(max(psi, 0.0), bg.GAUGE_MAX), bg.GAUGE_MAX))
    G["air"]["needles"]["sec"].matrix_basis = _rot_z(dial_deg(min(max(psi2, 0.0), bg.GAUGE_MAX), bg.GAUGE_MAX))
    for key, val in (("tach", rpm), ("speed", mph)):
        G[key]["needles"]["one"].matrix_basis = _rot_z(dial_deg(min(max(val, 0.0), GAUGES[key]["max"]), GAUGES[key]["max"]))
    lamps = Cb["cluster"]["lamps"]
    set_lamp(lamps["low_air"], LAMP_ON * float(st.get("lamp") or 0.0))
    set_lamp(lamps["park"], LAMP_ON * float(st.get("park_lamp") or 0.0))
    set_lamp(lamps["abs"], 0.0)
    k = min(1.0, max(0.0, float(st.get("knob") or 0.0)))
    Cb["wing"]["knobs"]["park"].matrix_basis = Matrix.Translation((0.0, 0.0, KNOB_TRAVEL * k))
    p = float(st.get("pedal") or 0.0)
    ang = pad_angle(p)
    tr = Cb["treadle"]
    tr["pf"].matrix_basis = Matrix.Translation(TREADLE_HINGE) @ Matrix.Rotation(ang, 4, "X")
    # the plunger's roller rides under the treadle's frame (0.8 mm off it); the boot covers the plunger 2 cm below the roller
    under = TREADLE_HINGE.z + math.tan(ang) * (VALVE_Y - TREADLE_HINGE.y) - 0.006 / math.cos(ang)     # the frame's underside there
    zc = under - (ROLLER_R + 0.0008) / math.cos(ang)
    tr["plunger"].matrix_basis = Matrix.Translation((TREADLE_HINGE.x, VALVE_Y, zc))
    tr["boot"].matrix_basis = Matrix.Translation((TREADLE_HINGE.x, VALVE_Y, VALVE_TOP)) @ Matrix.Diagonal(
        (1.0, 1.0, max(0.3, (zc - 0.020 - VALVE_TOP) / 0.054), 1.0))
    # the boot lies along the pad (its heel at the hinge), its heel block a hair above the ribs; the shin from its ankle to the knee
    Cb["boot"]["bf"].matrix_basis = Matrix.Translation((0.0, BOOT_ON_PAD, PAD_TOP + 0.0115)) @ Matrix.Rotation(math.radians(90.0), 4, "Z")
    bpy.context.view_layer.update()
    ankle = Cb["boot"]["bf"].matrix_world @ Vector((0.010, 0.0, 0.120))
    knee = Cb["root"].matrix_world @ KNEE
    d = knee - ankle
    Mleg = Matrix.Translation(ankle) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((1.0, 1.0, d.length / 0.60, 1.0))
    Cb["boot"]["leg_f"].matrix_basis = Cb["treadle"]["pf"].matrix_world.inverted() @ Mleg
    return {"psi": round(psi, 3), "psi_sec": round(psi2, 3), "knob": k, "pedal": p, "pad_deg": round(math.degrees(ang), 2)}


def points(Cb) -> dict:
    """World points for the overlay: the air needle's tip (primary), the LOW AIR lamp, the yellow knob's face."""
    g = Cb["cluster"]["gauges"]["air"]
    tip = g["needles"]["pri"].matrix_world @ Vector((0.0, 0.80 * GAUGES["air"]["r"], 0.0036))
    lamp = Cb["cluster"]["root"].matrix_world @ Vector((LAMPS["low_air"]["u"], LAMP_V, 0.001))
    knob = Cb["wing"]["knobs"]["park"].matrix_world @ Vector((0.0, 0.0, 0.034))
    return {"needle": tuple(tip), "lamp": tuple(lamp), "knob": tuple(knob)}


def groups(Cb) -> dict:
    g = Cb["cluster"]["gauges"]["air"]
    gauge = [g["face"], g["bezel"], g["cap"]] + g["blades"]
    lamp = [o for o in Cb["cluster"]["lamp_objs"] if o.name.startswith("Lamp window low_air")]
    knob = [o for o in Cb["wing"]["knobs"]["park"].children_recursive if o.type == "MESH"]
    treadle = [o for o in Cb["treadle"]["parts"]] + Cb["boot"]["parts"]
    return {"gauge": gauge, "needles": g["blades"] + [g["cap"]], "lamp": lamp, "knob": knob, "treadle": treadle,
            "cab": [o for o in Cb["objs"] if o.type == "MESH"]}


def moving_pairs(Cb) -> list:
    """The pairs the clip check tests: what moves against what it could run into."""
    g = Cb["cluster"]["gauges"]
    pairs = []
    for key in g:
        for b in g[key]["blades"]:
            pairs += [(b, g[key]["face"]), (b, g[key]["glass"]), (b, g[key]["bezel"])]
    blades = g["air"]["blades"]
    pairs.append((blades[0], blades[1]))
    knob = [o for o in Cb["wing"]["knobs"]["park"].children_recursive if o.type == "MESH"]
    pairs += [(o, Cb["wing"]["parts"][0]) for o in knob if not o.name.startswith("Knob shaft")]
    tre = Cb["treadle"]
    on_pad = [o for o in tre["pf"].children if o.type == "MESH"]
    fixed = [o for o in tre["parts"] if o.parent is not tre["pf"] and not o.name.startswith("Treadle hinge pin")] + [tre["boot"],
                                                                                                                tre["plunger"]]
    fixed += [o for o in Cb["wheel"]["parts"] if o.name.split(".")[0] in ("Steering column", "Column boot")] + Cb["floor"] + Cb["dash"]
    pairs += [(a, b) for a in Cb["boot"]["parts"] for b in fixed + on_pad]
    pairs += [(a, b) for a in on_pad for b in fixed]
    pairs += [(a, b) for a in Cb["boot"]["leg"] for b in Cb["wheel"]["parts"] + Cb["dash"]]
    return pairs
