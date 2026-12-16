"""EP.66 set (Blender): the car that follows, the rig's new flaps, the stones, the crack, the glass powder, the air.

- The car: the pinned CC0 sedan (scaled 0.85, opened first: it replaces the scene), deep blue metallic. For the driver's view its
  windshield can turn to thin clear glass (it is a dark solid for the outside), the body panel the modeller left a millimetre behind
  the glass is cut away there, a black frit band runs along the glass's top and sides, and a dark dash sits under its foot.
- The rig: EP.62's (wheel_off.rig) without its stock trailer flaps. Behind each rear dual pair a new hanger (from the slider rail),
  a clamp strip and four bolts, and the flap in one of its forms: the plain rubber flap (24 x 31.5 x 3/8 in), the anti-sail bracket's
  arms and cross bar behind it, the slotted flap (louvres in a frame), or the torn stub left on the left hanger (the right one bare).
  Flaps bend: each is a mesh in "flap space" (across x, s down from the clamp, n out of its front face) laid on the centreline
  flap_sim gives for the frame.
- Stones: crushed gravel (an ellipsoid with lumps and flat fractures), a pale hero, a pool for the spray, a patch of grit on the road
  beside the tyre tracks (only where the tyre shots look).
- The crack (on the glass's outer face, growing), the powder and flakes (they stream up the glass), the air's streaks (graphics).

Parts: car, car_wheel, glass, car_in (the dash, the frit), flap, hanger, bracket, stone, hero, gravel, crack, powder, graphic."""
from __future__ import annotations

import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from benchmarks.brake_vanes import vane_set as VS
from benchmarks.doorhandle import door_real as R
from benchmarks.fuel_breakaway import fuel_set as FS
from benchmarks.mud_flaps import flap_geom as fg
from benchmarks.mud_flaps import flap_sim as fs
from benchmarks.radiator_cap import cap_set as CS
from benchmarks.wheel_off import rig as RG
from benchmarks.wheel_off import wheel_set as S

_n, _l = S._n, S._l
DEEP_BLUE = (0.010, 0.028, 0.095)


# ------------------------------------------------------------------------------------------------ the car

def _paint(mt, colour, metallic, rough):
    ps = mt.node_tree.nodes.get("Principled BSDF")
    ps.inputs["Base Color"].default_value = (*colour, 1)
    ps.inputs["Metallic"].default_value = metallic
    ps.inputs["Roughness"].default_value = rough
    ps.inputs["Coat Weight"].default_value = 1.0
    ps.inputs["Coat Roughness"].default_value = 0.03


def _meshes(root):
    return [o for o in root.children_recursive if o.type == "MESH"]


def glass_pov(name="Windscreen from inside"):
    """Thin clear laminated glass seen through: straight-through light (no bend at 5 mm), a Fresnel reflection that grows toward
    grazing (the dash's ghost in its foot), the faintest green, a little dust and road film so it reads as glass."""
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    nt = mt.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (0.93, 0.965, 0.955, 1)
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Roughness"].default_value = 0.015
    gl.inputs["Color"].default_value = (1, 1, 1, 1)
    # (Schlick's reflectance from the facing angle, 4 % straight on, more toward grazing: not the Fresnel or layer weight nodes,
    # which flip the index for a back face and reflect everything past 41 deg there, the road gone black under the horizon)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5                  # facing = 1 - |cos|
    p5 = nt.nodes.new("ShaderNodeMath")
    p5.operation = "POWER"
    p5.inputs[1].default_value = 5.0
    nt.links.new(lw.outputs["Facing"], p5.inputs[0])
    fr = nt.nodes.new("ShaderNodeMath")
    fr.operation = "MULTIPLY_ADD"
    fr.inputs[1].default_value, fr.inputs[2].default_value = 0.96, 0.04
    nt.links.new(p5.outputs[0], fr.inputs[0])
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fr.outputs[0], mx.inputs["Fac"])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(gl.outputs[0], mx.inputs[2])
    # dust and road film: soft blotches, more toward the glass's foot
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 7.0
    nz.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.45, 0.85
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.0, 0.035
    nt.links.new(nz.outputs["Fac"], mr.inputs["Value"])
    df = nt.nodes.new("ShaderNodeBsdfDiffuse")
    df.inputs["Color"].default_value = (0.55, 0.52, 0.48, 1)
    mx2 = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mr.outputs["Result"], mx2.inputs["Fac"])
    nt.links.new(mx.outputs[0], mx2.inputs[1])
    nt.links.new(df.outputs[0], mx2.inputs[2])
    nt.links.new(mx2.outputs[0], out.inputs["Surface"])
    return mt


def _world_tris(o):
    me = o.data
    mw = o.matrix_world
    V = [mw @ v.co for v in me.vertices]
    return V, [list(p.vertices) for p in me.polygons]


def cut_behind_glass(cab, glass, depth: float = 0.04) -> int:
    """Delete the cab panel's faces lying just behind the windshield (within depth, inside its outline): the modeller's backing
    panel, a millimetre in, that hides the road from the driver's seat. Returns how many went."""
    V, F = _world_tris(glass)
    tree = BVHTree.FromPolygons([tuple(v) for v in V], F)
    n = Vector(fg.WS_NORMAL)
    mw = cab.matrix_world
    bm = bmesh.new()
    bm.from_mesh(cab.data)
    gone = []
    for f in bm.faces:
        c = mw @ f.calc_center_median()
        hit = tree.ray_cast(c - n * 0.002, n, depth)
        if hit[0] is not None:
            gone.append(f)
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bm.to_mesh(cab.data)
    bm.free()
    cab.data.update()
    return len(gone)


def _ws_frame():
    n = np.array(fg.WS_NORMAL)
    ex = np.array([1.0, 0.0, 0.0])
    up = np.cross(ex, n)
    return n, ex, up


def _offset_poly(P, d):
    """A convex polygon (counter-clockwise rows) with each edge k moved inward by d[k]."""
    P = np.asarray(P, float)
    n = len(P)
    lines = []
    for k in range(n):
        a, b = P[k], P[(k + 1) % n]
        t = (b - a) / np.linalg.norm(b - a)
        nin = np.array([-t[1], t[0]])
        lines.append((a + nin * d[k], t))
    out = []
    for k in range(n):
        (p1, t1), (p2, t2) = lines[k - 1], lines[k]
        A = np.array([t1, -t2]).T
        s_ = np.linalg.solve(A, p2 - p1)
        out.append(p1 + t1 * s_[0])
    return np.array(out)


def frit_band(C, mat) -> object:
    """The black ceramic band printed on the glass's inside face: 55 mm along its top, 40 mm down its sides, 22 mm along its foot,
    and under the top band a short fade of dots (EP.56's dots). A sheet 0.3 mm inside the inner face, 1 mm in from the glass's edge."""
    n, ex, up = _ws_frame()
    p0 = np.array([0.0, fg.ws_y(fg.WS_Z[0]), fg.WS_Z[0]])
    w_in = -(fg.WS_T + 0.0003)

    def P(u, v):
        return p0 + u * ex + v * up + w_in * n

    outer = _offset_poly(fg.WS_OUTLINE, [0.001] * 4)
    inner = _offset_poly(fg.WS_OUTLINE, [0.022, 0.040, 0.055, 0.040])     # foot, right side, top, left side
    Vs, Fs = [], []
    m = len(outer)
    for k in range(m):
        j = (k + 1) % m
        b = len(Vs)
        Vs.extend([P(*outer[k]), P(*outer[j]), P(*inner[j]), P(*inner[k])])
        Fs.append([b, b + 1, b + 2, b + 3])
    top = inner[2][1]
    for row in range(3):
        v = top - 0.006 - row * 0.008
        r = 0.0030 * (1 - row * 0.28)
        frac = (v - inner[1][1]) / (inner[2][1] - inner[1][1])
        u_hi = inner[1][0] + (inner[2][0] - inner[1][0]) * frac - 0.005
        for u in np.arange(-u_hi + (row % 2) * 0.004, u_hi, 0.008):
            b = len(Vs)
            Vs.extend([P(u + r * math.cos(2 * math.pi * j / 6), v + r * math.sin(2 * math.pi * j / 6)) for j in range(6)])
            Fs.append(list(range(b, b + 6)))
    return VS.mesh_obj("Windscreen frit", np.array(Vs), Fs, [mat], parent=C["root"], part="car_in", smooth=False)


def dash(C, mat) -> list:
    """A plain dark dash top under the glass's foot (the driver sees its front edge and its ghost in the glass) and the defrost
    vents' slots in it; it stands on the body's waist (z 0.8415) and stays clear of the glass."""
    y_foot = fg.ws_y(fg.WS_Z[0])
    objs = []
    prof = [(y_foot - 0.012, 0.846), (y_foot - 0.020, 0.866), (y_foot - 0.060, 0.874), (0.42, 0.885), (0.30, 0.900),
            (0.24, 0.892), (0.20, 0.846)]
    o = RG.extrude_x("Dash", prof, -0.66, 0.66, mat, "car_in", C["root"], bevel=0.004)
    objs.append(o)
    vents = []
    for s in (-1, 1):
        for k in range(7):
            x = s * (0.10 + k * 0.045)
            vents.append(((x - 0.016, y_foot - 0.070, 0.8745), (x + 0.016, y_foot - 0.062, 0.8775)))
    objs.append(RG.boxes("Dash vents", vents, bpy.data.materials["black"], "car_in", C["root"]))
    return objs


def car(source) -> dict:
    """Open the car's file (first: it replaces the scene) and dress the blue car for both views."""
    C = FS.car_load(source)
    paint = bpy.data.materials.get("blue")
    if paint is None:
        raise ValueError("missing the CC0 car's body material")
    _paint(paint, DEEP_BLUE, 0.55, 0.32)
    lamp = bpy.data.materials.get("lamp")
    if lamp is not None and lamp.use_nodes:
        CS._headlamp(lamp)
    tail = bpy.data.materials.get("tail")
    if tail is not None and tail.use_nodes:
        tb = tail.node_tree.nodes.get("Principled BSDF")
        tb.inputs["Emission Color"].default_value = (1.0, 0.02, 0.01, 1)
        tb.inputs["Emission Strength"].default_value = 0.0
    black = bpy.data.materials.get("black")
    glass = None
    cab = None
    for o in _meshes(C["root"]):
        if o.name.startswith(("Grille bar", "Blank registration panel")):
            o.data.materials[0] = black
        o["part"] = "car_wheel" if o.name.startswith(("Front_", "Rear_")) else "car"
        if o.name == "Front windscreen":
            glass = o
        if o.name == "Cab and roof":
            cab = o
    if glass is None or cab is None:
        raise ValueError("the CC0 car's windscreen or cab is missing")
    bpy.context.view_layer.update()
    glass["part"] = "glass"
    glass.data = glass.data.copy()                         # (its own: the material swaps per view)
    C["glass"] = glass
    C["glass_dark"] = glass.data.materials[0]
    C["glass_pov"] = glass_pov()
    C["cut"] = cut_behind_glass(cab, glass)
    dash_mat = R.pbr("Dash plastic", (0.022, 0.022, 0.024), 0.62)
    R.micro(dash_mat, scale=900.0, bump=0.12, rough_var=0.2)
    frit_mat = R.pbr("Frit enamel", (0.006, 0.006, 0.007), 0.55)
    C["inside"] = dash(C, dash_mat) + [frit_band(C, frit_mat)]
    C["which"] = "blue"
    return C


def set_glass_view(C, inside: bool) -> None:
    """The driver's view sees through the windshield (the frit and the dash with it); the outside sees the dark glass."""
    C["glass"].data.materials[0] = C["glass_pov"] if inside else C["glass_dark"]
    for o in C["inside"]:
        o.hide_render = not inside


# ------------------------------------------------------------------------------------------------ the rig's flaps

STOCK = ("Mud flap L", "Mud flap R", "Flap hanger L", "Flap hanger R")


def strip_stock_flaps() -> None:
    for name in STOCK:
        o = bpy.data.objects.get(name)
        if o is not None:
            bpy.data.objects.remove(o, do_unlink=True)


def flap_rubber(name="Flap rubber"):
    """Mud flap rubber: black, a duller sheen than the tyres, a fine molded stipple, road grime and dried spray rising from the
    bottom edge, a dusty film over the front face."""
    mt = R.pbr(name, (0.020, 0.020, 0.021), 0.80, 0.0, Sheen_Weight=0.05, Sheen_Roughness=0.6)
    b = R.bsdf(mt)
    co = R._obj_coords(mt)
    st = _n(mt, "ShaderNodeTexVoronoi", Scale=900.0)
    _l(mt, co, st.inputs["Vector"])
    bp = _n(mt, "ShaderNodeBump", Strength=0.22, Distance=0.0004)
    _l(mt, st.outputs["Distance"], bp.inputs["Height"])
    _l(mt, bp.outputs["Normal"], b.inputs["Normal"])
    sep = _n(mt, "ShaderNodeSeparateXYZ")
    _l(mt, co, sep.inputs[0])
    low = _n(mt, "ShaderNodeMapRange")
    low.inputs["From Min"].default_value, low.inputs["From Max"].default_value = 0.55, 0.12
    _l(mt, sep.outputs["Z"], low.inputs["Value"])
    nz = _n(mt, "ShaderNodeTexNoise", Scale=11.0, Detail=10.0, Roughness=0.65)
    _l(mt, co, nz.inputs["Vector"])
    mul = _n(mt, "ShaderNodeMath", operation="MULTIPLY")
    _l(mt, low.outputs["Result"], mul.inputs[0])
    _l(mt, nz.outputs["Fac"], mul.inputs[1])
    mr = _n(mt, "ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.15, 0.55
    mr.inputs["To Max"].default_value = 0.65
    _l(mt, mul.outputs[0], mr.inputs["Value"])
    col = _n(mt, "ShaderNodeMix")
    col.data_type = "RGBA"
    col.inputs[6].default_value = (0.020, 0.020, 0.021, 1)
    col.inputs[7].default_value = (0.105, 0.092, 0.075, 1)
    _l(mt, mr.outputs["Result"], col.inputs[0])
    _l(mt, col.outputs[2], b.inputs["Base Color"])
    rr = _n(mt, "ShaderNodeMapRange")
    rr.inputs["To Min"].default_value, rr.inputs["To Max"].default_value = 0.78, 0.95
    _l(mt, mr.outputs["Result"], rr.inputs["Value"])
    _l(mt, rr.outputs["Result"], b.inputs["Roughness"])
    return mt


def bracket_steel(name="Bracket stainless"):
    """The anti-sail bracket: brushed stainless (a common make of these brackets), its grain along the arms, dulled by road film
    and spray grime from below."""
    mt = R.pbr(name, (0.56, 0.56, 0.55), 0.34, 1.0, Anisotropic=0.55)
    b = R.bsdf(mt)
    co = R._obj_coords(mt)
    gr = _n(mt, "ShaderNodeTexNoise", Scale=4.0, Detail=2.0)
    mp = _n(mt, "ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (900.0, 900.0, 6.0)              # long streaks along z: the brushing
    _l(mt, co, mp.inputs["Vector"])
    _l(mt, mp.outputs["Vector"], gr.inputs["Vector"])
    bp = _n(mt, "ShaderNodeBump", Strength=0.06, Distance=0.0002)
    _l(mt, gr.outputs["Fac"], bp.inputs["Height"])
    _l(mt, bp.outputs["Normal"], b.inputs["Normal"])
    sep = _n(mt, "ShaderNodeSeparateXYZ")
    _l(mt, co, sep.inputs[0])
    low = _n(mt, "ShaderNodeMapRange")
    low.inputs["From Min"].default_value, low.inputs["From Max"].default_value = 0.60, 0.20
    _l(mt, sep.outputs["Z"], low.inputs["Value"])
    nz = _n(mt, "ShaderNodeTexNoise", Scale=14.0, Detail=8.0, Roughness=0.6)
    _l(mt, co, nz.inputs["Vector"])
    mul = _n(mt, "ShaderNodeMath", operation="MULTIPLY")
    _l(mt, low.outputs["Result"], mul.inputs[0])
    _l(mt, nz.outputs["Fac"], mul.inputs[1])
    mr = _n(mt, "ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.10, 0.60
    mr.inputs["To Max"].default_value = 0.70
    _l(mt, mul.outputs[0], mr.inputs["Value"])
    col = _n(mt, "ShaderNodeMix")
    col.data_type = "RGBA"
    col.inputs[6].default_value = (0.56, 0.56, 0.55, 1)
    col.inputs[7].default_value = (0.16, 0.14, 0.11, 1)
    _l(mt, mr.outputs["Result"], col.inputs[0])
    _l(mt, col.outputs[2], b.inputs["Base Color"])
    rr = _n(mt, "ShaderNodeMapRange")
    rr.inputs["To Min"].default_value, rr.inputs["To Max"].default_value = 0.34, 0.85
    _l(mt, mr.outputs["Result"], rr.inputs["Value"])
    _l(mt, rr.outputs["Result"], b.inputs["Roughness"])
    met = _n(mt, "ShaderNodeMapRange")
    met.inputs["To Min"].default_value, met.inputs["To Max"].default_value = 1.0, 0.2
    _l(mt, mr.outputs["Result"], met.inputs["Value"])
    _l(mt, met.outputs["Result"], b.inputs["Metallic"])
    return mt


class FlapMesh:
    """A mesh in flap space: each vertex (x across from the flap's middle, s down from the clamp line, n out of the front face),
    laid each frame on a centreline (rows of y, z, theta down from s = 0); above s = 0 (the clamped top) it runs straight up."""

    def __init__(self, name, XSN, faces, mats, part, parent, side, fmat=None):
        self.xsn = np.asarray(XSN, float)
        self.side = side
        V = self.coords(fs.flap_curve("hang", 0.0, side))
        self.obj = VS.mesh_obj(name, V, faces, mats, fmat=fmat, parent=parent, part=part, sharp=40.0)
        self.obj["flap_side"] = side

    def coords(self, curve: np.ndarray) -> np.ndarray:
        x, s, nn = self.xsn[:, 0], self.xsn[:, 1], self.xsn[:, 2]
        S_ = np.linspace(0.0, fg.FLAP_L, len(curve))
        yc = np.interp(s, S_, curve[:, 0])
        zc = np.interp(s, S_, curve[:, 1])
        th = np.interp(s, S_, curve[:, 2])
        above = s < 0                                      # (the clamped top: held straight between the tube and the strip)
        yc = np.where(above, curve[0, 0], yc)
        zc = np.where(above, curve[0, 1] - s, zc)
        th = np.where(above, 0.0, th)
        below = s > fg.FLAP_L
        if below.any():
            the = curve[-1, 2]
            yc = np.where(below, curve[-1, 0] - (s - fg.FLAP_L) * math.sin(the), yc)
            zc = np.where(below, curve[-1, 1] - (s - fg.FLAP_L) * math.cos(the), zc)
        X = self.side * fg.FLAP_X + x * (-1 if self.side < 0 else 1)
        Y = yc + nn * np.cos(th)
        Z = zc - nn * np.sin(th)
        return np.stack([X, Y, Z], 1)

    def pose(self, curve) -> None:
        P = self.coords(curve)
        me = self.obj.data
        me.vertices.foreach_set("co", P.ravel())
        me.update()

    def place_rigid(self, M: np.ndarray, curve0, floor: float | None = None) -> None:
        """Lay it on curve0, then move it all by the 4x4 M (rig frame): the flap falling away whole (kept off a floor at z)."""
        P = self.coords(curve0)
        P = P @ M[:3, :3].T + M[:3, 3]
        if floor is not None and P[:, 2].min() < floor:
            P[:, 2] += floor - P[:, 2].min()
        me = self.obj.data
        me.vertices.foreach_set("co", P.ravel())
        me.update()


def _sheet(xs, ss_of_x, n0, n1):
    """A thick sheet in flap space over a grid: columns xs, each column's s rows (ss_of_x(i) -> array), front n1, back n0.
    Returns (XSN, faces)."""
    nx = len(xs)
    rows = [ss_of_x(i) for i in range(nx)]
    ns = len(rows[0])
    XSN = []
    for face_n in (n1, n0):
        for i in range(nx):
            for j in range(ns):
                XSN.append((xs[i], rows[i][j], face_n))
    def idx(f, i, j):
        return f * nx * ns + i * ns + j
    F = []
    for i in range(nx - 1):
        for j in range(ns - 1):
            F.append([idx(0, i, j), idx(0, i + 1, j), idx(0, i + 1, j + 1), idx(0, i, j + 1)])
            F.append([idx(1, i, j), idx(1, i, j + 1), idx(1, i + 1, j + 1), idx(1, i + 1, j)])
    for i in range(nx - 1):                                   # top and bottom edges
        F.append([idx(0, i, 0), idx(1, i, 0), idx(1, i + 1, 0), idx(0, i + 1, 0)])
        F.append([idx(0, i, ns - 1), idx(0, i + 1, ns - 1), idx(1, i + 1, ns - 1), idx(1, i, ns - 1)])
    for j in range(ns - 1):                                   # the sides
        F.append([idx(0, 0, j), idx(0, 0, j + 1), idx(1, 0, j + 1), idx(1, 0, j)])
        F.append([idx(0, nx - 1, j), idx(1, nx - 1, j), idx(1, nx - 1, j + 1), idx(0, nx - 1, j + 1)])
    return XSN, F


CLAMP_H = 0.060                                            # the rubber clamped above the hanging line (to 1.012)
TUBE_H = 0.063                                             # the hanger tube: from the hanging line up (0.952 to 1.015)
RAIL_X = 0.56                                              # the slider rail's outer face (rig.trailer)
BOLTS_X = (-0.24, -0.08, 0.08, 0.24)                       # the clamp bolts across the flap (from its middle)
ARMS_X = (-0.16, 0.16)                                     # the anti-sail bracket's arms (between the bolts)


def solid_flap_xsn(seed: int = 1):
    """The plain flap: 24 in wide, from 6 cm above the clamp line to its bottom edge (worn a little uneven)."""
    rng = np.random.default_rng(seed)
    xs = np.linspace(-fg.FLAP_W / 2, fg.FLAP_W / 2, 31)
    wear = np.convolve(rng.normal(0, 0.0016, len(xs) + 6), np.ones(7) / 7, mode="valid")
    T = fg.FLAP_T

    def rows(i):
        bot = fg.FLAP_L + wear[i] - 0.002 * (abs(xs[i]) / (fg.FLAP_W / 2)) ** 4
        return np.concatenate([[-CLAMP_H, -CLAMP_H / 2], np.linspace(0.0, bot, fs.FLAP_SEGS + 1)])
    return _sheet(xs, rows, -T / 2, T / 2)


def _tear_edge(seed: int = 5):
    rng = np.random.default_rng(seed)
    xs = np.linspace(-fg.FLAP_W / 2, fg.FLAP_W / 2, 41)
    tear = 0.06 + 0.07 * np.clip(np.cumsum(rng.normal(0, 0.35, len(xs))) / 6 + 0.5, 0, 1)
    return xs, tear + rng.uniform(-0.008, 0.008, len(xs))


def stub_xsn(seed: int = 5):
    """The left flap's torn stub: the clamped top and a ragged strip under it (6-13 cm), the tear's edge jagged."""
    xs, tear = _tear_edge(seed)
    T = fg.FLAP_T

    def rows(i):
        return np.linspace(-CLAMP_H, tear[i], 8)
    return _sheet(xs, rows, -T / 2, T / 2)


def torn_xsn(seed: int = 5):
    """What tore off: the rest of the flap below the stub's ragged edge (the same edge, 1.5 mm apart)."""
    xs, tear = _tear_edge(seed)
    T = fg.FLAP_T

    def rows(i):
        return np.linspace(tear[i] + 0.0015, fg.FLAP_L, 30)
    return _sheet(xs, rows, -T / 2, T / 2)


def slotted_xsn():
    """The slotted flap: the solid top band, a frame each side 5 cm wide and 5 cm deep, a solid strip at the bottom, and between
    them SLAT_N louvres (64 mm deep at 42 deg, 6 mm thick) that let the air through and turn it down. Pieces as one mesh."""
    T = fg.FLAP_T
    W = fg.FLAP_W
    parts = []
    band = fg.FLAP_TOP - fg.SLOT_TOP                       # 0.10
    xs = np.linspace(-W / 2, W / 2, 25)
    parts.append(_sheet(xs, lambda i: np.concatenate([[-CLAMP_H], np.linspace(0.0, band, 6)]), -T / 2, T / 2))
    deep = -0.050
    z_last = fg.slat_zs()[-1]
    s_last = fg.FLAP_TOP - z_last + fg.SLAT_CHORD * math.sin(math.radians(fg.SLAT_DEG)) + 0.004
    s_bot0 = s_last
    for sgn in (-1, 1):
        fx = np.array(sorted((sgn * W / 2, sgn * (W / 2 - 0.05))))
        parts.append(_sheet(np.linspace(fx[0], fx[1], 3), lambda i: np.linspace(band, fg.FLAP_L, 34), deep, T / 2))
    parts.append(_sheet(np.linspace(-W / 2 + 0.05, W / 2 - 0.05, 21), lambda i: np.linspace(s_bot0, fg.FLAP_L, 6), -T / 2, T / 2))
    a = math.radians(fg.SLAT_DEG)
    d = np.array([math.sin(a), -math.cos(a)])               # (ds, dn) down and back along a louvre
    p = np.array([math.cos(a), math.sin(a)]) * fg.SLAT_T     # across its thickness
    for z in fg.slat_zs():
        s0 = fg.FLAP_TOP - z
        front = np.array([s0, T / 2])
        corners = [front, front + d * fg.SLAT_CHORD, front + d * fg.SLAT_CHORD + p, front + p]
        x0, x1 = -W / 2 + 0.049, W / 2 - 0.049
        XSN = []
        for x in (x0, x1):
            for c in corners:
                XSN.append((x, c[0], c[1]))
        F = [[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]]
        parts.append((XSN, F))
    XSN, F = [], []
    for xsn, f in parts:
        b = len(XSN)
        XSN.extend(xsn)
        F.extend([[b + k for k in face] for face in f])
    return XSN, F


def bracket_xsn():
    """The anti-sail bracket behind the flap: two flat steel arms (50 x 6 mm), bolted behind the clamp strip and then down the
    rubber's back to 55 % of its length, and a 40 mm bar joining their feet. Fixed to the hanger: the flap rests on it."""
    T = fg.FLAP_T
    parts = []
    s1 = 0.55 * fg.FLAP_L
    back = -T / 2 - 0.0066                                 # the clamp strip's back face (flap space)
    for x in ARMS_X:
        xs = np.linspace(x - 0.025, x + 0.025, 2)
        parts.append(_sheet(xs, lambda i: np.linspace(-0.052, -0.002, 3), back - 0.0066, back - 0.0006))    # behind the clamp
        parts.append(_sheet(xs, lambda i: np.linspace(-0.008, s1, 12), -T / 2 - 0.0066, -T / 2 - 0.0006))   # down the rubber
        parts.append(_sheet(xs, lambda i: np.linspace(-0.008, -0.002, 2), back - 0.0006, -T / 2 - 0.0066))  # the jog between
    parts.append(_sheet(np.linspace(-0.20, 0.20, 2), lambda i: np.linspace(s1 - 0.040, s1, 2), -T / 2 - 0.046, -T / 2 - 0.0066))
    XSN, F = [], []
    for xsn, f in parts:
        b = len(XSN)
        XSN.extend(xsn)
        F.extend([[b + k for k in face] for face in f])
    return XSN, F


def hanger(M, parent, side: int) -> list:
    """The hanger: a 63 mm square tube welded to the slider rail's outer face and run out across the flap's top (the rubber's top
    behind it), a clamp strip behind the rubber, four bolts through all three (heads at the front, nuts behind)."""
    s = side
    yf = fg.FLAP_Y
    T = fg.FLAP_T
    lo_x, hi_x = sorted((s * (RAIL_X + 0.0005), s * (fg.FLAP_X + fg.FLAP_W / 2 + 0.012)))
    z0, z1 = fg.FLAP_TOP, fg.FLAP_TOP + TUBE_H
    objs = [RG.boxes(f"Flap hanger {s}", [((lo_x, yf + 0.0006, z0), (hi_x, yf + 0.0606, z1))], M["steel"], "hanger", parent, r=0.003)]
    cx0, cx1 = sorted((s * (fg.FLAP_X - fg.FLAP_W / 2 + 0.01), s * (fg.FLAP_X + fg.FLAP_W / 2 - 0.01)))
    objs.append(RG.boxes(f"Flap clamp {s}", [((cx0, yf - T - 0.0066, z0 + 0.010), (cx1, yf - T - 0.0006, z0 + 0.054))],
                         M["steel"], "hanger", parent, r=0.0015))
    heads, nuts = [], []
    for xf in BOLTS_X:
        x = s * fg.FLAP_X + xf
        z = z0 + 0.032
        heads.append(((x, yf + 0.0606 + 0.0045, z), (0, 1, 0), 0.0095, 0.009))
        nuts.append(((x, yf - T - 0.0066 - 0.005, z), (0, 1, 0), 0.0105, 0.010))
    objs.append(RG.cyls(f"Flap bolt heads {s}", heads, M["chrome"], "hanger", parent, seg=6, r_bevel=0.0012))
    objs.append(RG.cyls(f"Flap nuts {s}", nuts, M["steel"], "hanger", parent, seg=6, r_bevel=0.0012))
    return objs


def flaps(M, rig) -> dict:
    """Both sides' assemblies (the trailer's frame): returns {side: {"hanger": [...], "solid", "slots", "bracket", "stub"}}."""
    tr = rig["trailer"]["root"]
    M["flap_rubber"] = flap_rubber()
    M["bracket_steel"] = bracket_steel()
    out = {}
    for s in (-1, 1):
        d = {"hanger": hanger(M, tr, s)}
        XSN, F = solid_flap_xsn(seed=1 if s < 0 else 2)
        d["solid"] = FlapMesh(f"Mud flap {s}", XSN, F, [M["flap_rubber"]], "flap", tr, s)
        XSN, F = slotted_xsn()
        d["slots"] = FlapMesh(f"Slotted flap {s}", XSN, F, [M["flap_rubber"]], "flap", tr, s)
        XSN, F = bracket_xsn()
        d["bracket"] = FlapMesh(f"Anti-sail bracket {s}", XSN, F, [M["bracket_steel"]], "bracket", tr, s)
        if s < 0:
            XSN, F = stub_xsn()
            d["stub"] = FlapMesh(f"Torn flap stub {s}", XSN, F, [M["flap_rubber"]], "flap", tr, s)
            XSN, F = torn_xsn()
            d["torn"] = FlapMesh(f"Torn-off flap {s}", XSN, F, [M["flap_rubber"]], "flap", tr, s)
            d["torn"].obj.hide_render = True
        out[s] = d
    return out


def show_flaps(F: dict, state: str | None, sides=(-1, 1)) -> None:
    """Which flap shows: None (lost: the left stub, the right hanger bare), "hang"/"sail" (the plain flap), "bracket" (the plain
    flap and the bracket), "slots", "fall" (the plain flap, falling: placed by the caller)."""
    for s, d in F.items():
        on = s in sides
        d["solid"].obj.hide_render = not (on and state in ("hang", "sail", "bracket", "fall"))
        d["slots"].obj.hide_render = not (on and state == "slots")
        d["bracket"].obj.hide_render = not (on and state == "bracket")
        if "stub" in d:
            d["stub"].obj.hide_render = not (on and state is None)
        if "torn" in d:
            d["torn"].obj.hide_render = True


# ------------------------------------------------------------------------------------------------ stones

def rock_mesh(seed: int, semi=(0.008, 0.0042, 0.0045), cuts: int = 5, lump: float = 0.10, n_sub: int = 3):
    """Crushed gravel: an ellipsoid with low lumps and a few flat fracture faces (vertices beyond a plane pressed onto it)."""
    rng = np.random.default_rng(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=n_sub, radius=1.0)
    P = np.array([v.co[:] for v in bm.verts])
    F = [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    k = rng.normal(0, 1, (6, 3))
    ph = rng.uniform(0, 2 * math.pi, 6)
    bumps = sum(np.sin(P @ k[j] * 1.7 + ph[j]) for j in range(6)) / 6
    P = P * (1.0 + lump * bumps)[:, None]
    for _ in range(cuts):
        nrm = rng.normal(0, 1, 3)
        nrm /= np.linalg.norm(nrm)
        d = rng.uniform(0.55, 0.85)
        h = P @ nrm
        over = h > d
        P[over] -= (h[over] - d)[:, None] * nrm
    P = P * np.array(semi)
    return P, F


def stone_material(name, base=(0.42, 0.38, 0.33), var=0.10, rough=0.72):
    """Crushed limestone / granite gravel: a mottled base (per stone a shift by its random), fine grain bump, dust in the pits."""
    mt = R.pbr(name, base, rough)
    b = R.bsdf(mt)
    co = R._obj_coords(mt)
    nz = _n(mt, "ShaderNodeTexNoise", Scale=900.0, Detail=12.0, Roughness=0.7)
    _l(mt, co, nz.inputs["Vector"])
    bp = _n(mt, "ShaderNodeBump", Strength=0.55, Distance=0.00025)
    _l(mt, nz.outputs["Fac"], bp.inputs["Height"])
    _l(mt, bp.outputs["Normal"], b.inputs["Normal"])
    oi = _n(mt, "ShaderNodeObjectInfo")
    mot = _n(mt, "ShaderNodeTexNoise", Scale=260.0, Detail=6.0)
    _l(mt, co, mot.inputs["Vector"])
    add = _n(mt, "ShaderNodeMath", operation="MULTIPLY_ADD")
    _l(mt, oi.outputs["Random"], add.inputs[0])
    add.inputs[1].default_value = 0.6
    _l(mt, mot.outputs["Fac"], add.inputs[2])
    ramp = _n(mt, "ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position, els[1].position = 0.25, 1.1
    els[0].color = (*[max(0.0, c - var) for c in base], 1)
    els[1].color = (*[min(1.0, c + var * 0.8) for c in base], 1)
    els.new(0.62).color = (base[0] * 0.75, base[1] * 0.72, base[2] * 0.70, 1)
    _l(mt, add.outputs[0], ramp.inputs["Fac"])
    _l(mt, ramp.outputs["Color"], b.inputs["Base Color"])
    return mt


SPRAY_POOL = 34


def stones(parent=None) -> dict:
    """The hero (pale limestone, flap_sim's size), the spray pool (six gravel shapes, grey to brown), all hidden until placed."""
    hero_mat = stone_material("Hero stone", base=(0.56, 0.52, 0.45), var=0.08, rough=0.68)
    mats = [stone_material("Gravel grey", (0.34, 0.33, 0.32)), stone_material("Gravel tan", (0.46, 0.40, 0.32)),
            stone_material("Gravel dark", (0.20, 0.19, 0.18))]
    V, F = rock_mesh(66, semi=fs.STONE_SEMI, cuts=6, lump=0.06, n_sub=4)
    hero = VS.mesh_obj("Hero stone", V, F, [hero_mat], parent=parent, part="hero", sharp=50.0)
    hero.rotation_mode = "QUATERNION"
    shapes = []
    for k in range(6):
        V, F = rock_mesh(100 + k, semi=(1.0, 0.72, 0.62), cuts=5, lump=0.12, n_sub=3)
        me = VS.mesh_obj(f"Gravel shape {k}", V, F, [mats[k % 3]], part="stone", sharp=50.0).data
        shapes.append(me)
    pool = []
    for k in range(SPRAY_POOL):
        o = bpy.data.objects.new(f"Spray stone {k}", shapes[k % 6])
        bpy.context.collection.objects.link(o)
        o["part"] = "stone"
        o.rotation_mode = "QUATERNION"
        o.hide_render = True
        pool.append(o)
    for me in shapes:                                      # (the shape objects themselves: not in the scene)
        for o in list(bpy.data.objects):
            if o.data is me and o.name.startswith("Gravel shape"):
                bpy.data.objects.remove(o, do_unlink=True)
    hero.hide_render = True
    return {"hero": hero, "pool": pool, "mats": mats}


def gravel(y0: float = -5.0, y1: float = 7.0, seed: int = 9) -> object:
    """Grit and gravel on the road by the left duals' track (outside it, and between the pairs), out of every tyre's path: the
    tyre shots look at it. One mesh."""
    rng = np.random.default_rng(seed)
    bands = [(-1.78, -1.34, 1.0), (-0.60, -0.30, 0.55)]
    Vs, Fs = [], []
    base_shapes = [rock_mesh(300 + k, semi=(1.0, 0.75, 0.55), cuts=4, lump=0.12, n_sub=2) for k in range(5)]
    for x0, x1, dens in bands:
        n = int(dens * (y1 - y0) * (x1 - x0) * 1500)
        for _ in range(n):
            V, F = base_shapes[int(rng.integers(0, 5))]
            sz = float(rng.choice([rng.uniform(0.0015, 0.004), rng.uniform(0.004, 0.009)], p=[0.8, 0.2]))
            a = rng.uniform(0, 2 * math.pi)
            Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
            P = (V * sz) @ Rz.T
            P[:, 2] -= P[:, 2].min() + 0.0004 * rng.random()
            P += np.array([rng.uniform(x0, x1), rng.uniform(y0, y1), 0.0])
            b = len(Vs)
            Vs.extend(P.tolist())
            Fs.extend([[b + i for i in f] for f in F])
    mat = stone_material("Road grit", (0.36, 0.34, 0.31), var=0.12)
    o = VS.mesh_obj("Road gravel", np.array(Vs), Fs, [mat], part="gravel", sharp=60.0)
    o.hide_render = True
    return o


# ------------------------------------------------------------------------------------------------ the crack, the powder

def crack_materials():
    mt = bpy.data.materials.new("Glass crack")
    mt.use_nodes = True
    nt = mt.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.86, 0.88, 0.90, 1)
    b.inputs["Roughness"].default_value = 0.22
    b.inputs["Emission Color"].default_value = (0.90, 0.93, 0.97, 1)
    b.inputs["Emission Strength"].default_value = 0.55
    pit = R.pbr("Crack pit", (0.05, 0.05, 0.055), 0.3)
    return mt, pit


def crack_obj(C) -> object:
    mt, pit = crack_materials()
    o = VS.mesh_obj("Windshield crack", np.zeros((3, 3)), [[0, 1, 2]], [mt, pit], parent=C["root"], part="crack", smooth=False)
    o.hide_render = True
    return o


def _ribbon(pts3, width, lift_dir):
    """Quads along a polyline (car frame) of the given width, flat on the glass."""
    V, F = [], []
    n = np.array(fg.WS_NORMAL)
    for k in range(len(pts3) - 1):
        a, b = pts3[k], pts3[k + 1]
        t = b - a
        L = np.linalg.norm(t)
        if L < 1e-7:
            continue
        side = np.cross(n, t / L) * width / 2
        base = len(V)
        V.extend([a - side, a + side, b + side, b - side])
        F.append([base, base + 1, base + 2, base + 3])
    return V, F


def set_crack(o, tau: float) -> None:
    reach = fs.crack_visible(tau)
    if reach <= 0.0:
        o.hide_render = True
        return
    o.hide_render = False
    V, F, M = [], [], []
    lift = 0.00025
    for ln in fs.CRACK:
        run = np.asarray(ln["run"]) + ln["start"]
        if reach <= run[0]:
            continue
        pts = np.asarray(ln["pts"])
        keep = run <= reach
        k = int(keep.sum())
        P = list(pts[:k])
        if k < len(pts):                                   # the running tip
            f = (reach - run[k - 1]) / (run[k] - run[k - 1])
            P.append(pts[k - 1] + (pts[k] - pts[k - 1]) * f)
        if len(P) < 2:
            continue
        P3 = [fs.glass_point(u, w, lift) for u, w in P]
        v, f = _ribbon(P3, ln["width"], None)
        b = len(V)
        V.extend(v)
        F.extend([[b + i for i in q] for q in f])
        M.extend([0] * len(f))
    # the bullseye: the pit, and the cone ring round it
    g = fs.crack_growth(tau)
    rp = 0.0012 + 0.0004 * g
    ring_in, ring_out = 0.0021, 0.0021 + 0.0016 * min(1.0, g * 3)
    m = 18
    b = len(V)
    V.append(fs.glass_point(0.0, 0.0, lift * 1.4))
    for j in range(m):
        a = 2 * math.pi * j / m
        V.append(fs.glass_point(rp * math.cos(a), rp * math.sin(a), lift * 1.4))
    for j in range(m):
        F.append([b, b + 1 + j, b + 1 + (j + 1) % m])
        M.append(1)
    b2 = len(V)
    for j in range(m):
        a = 2 * math.pi * j / m
        wob = 1 + 0.12 * math.sin(3 * a + 1.3)
        V.append(fs.glass_point(ring_in * math.cos(a), ring_in * math.sin(a), lift))
        V.append(fs.glass_point(ring_out * wob * math.cos(a), ring_out * wob * math.sin(a), lift))
    for j in range(m):
        i0, i1 = b2 + 2 * j, b2 + 2 * ((j + 1) % m)
        F.append([i0, i0 + 1, i1 + 1, i1])
        M.append(0)
    me = o.data
    me.clear_geometry()
    me.from_pydata([tuple(map(float, v)) for v in V], [], F)
    for p, mi in zip(me.polygons, M):
        p.material_index = mi
    me.update()


def powder_obj(C) -> object:
    mt = bpy.data.materials.new("Glass powder")
    mt.use_nodes = True
    b = mt.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.92, 0.94, 0.95, 1)
    b.inputs["Roughness"].default_value = 0.4
    b.inputs["Emission Color"].default_value = (1, 1, 1, 1)
    b.inputs["Emission Strength"].default_value = 0.35
    fl = bpy.data.materials.new("Glass flake")      # glass, not metal: it glints at an angle, it doesn't flash white
    fl.use_nodes = True
    b = fl.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.78, 0.85, 0.84, 1)
    b.inputs["Roughness"].default_value = 0.12
    b.inputs["Metallic"].default_value = 0.0
    b.inputs["Emission Color"].default_value = (0.9, 0.97, 1, 1)
    b.inputs["Emission Strength"].default_value = 0.08
    o = VS.mesh_obj("Glass powder", np.zeros((3, 3)), [[0, 1, 2]], [mt, fl], parent=C["root"], part="powder", smooth=False)
    o.hide_render = True
    return o


# the flakes drawn at 0.4 of their simulated size (0.5-1.1 mm): at full size (1.2-2.8 mm) a dozen white triangles 20-40 px across
# tumbled through the first second of the hook, from the driver's seat (paper confetti, not glass)
FLAKE_SCALE = 0.4
_TET = np.array([[1, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1]], float) / math.sqrt(3)
_TET_F = [[0, 1, 2], [0, 3, 1], [0, 2, 3], [1, 3, 2]]


def set_powder(o, tau: float) -> None:
    st = fs.powder(tau)
    alive = st["alive"]
    if not alive.any():
        o.hide_render = True
        return
    o.hide_render = False
    V, F, M = [], [], []
    for i in np.flatnonzero(alive):
        flake = st["flake"][i]
        if flake and i % 2:                 # half the flakes: at 1080x1920 26 of them read as confetti in the hook
            continue
        sz = st["size"][i] * (FLAKE_SCALE if flake else 1.0)
        sh = _TET * sz * (np.array([1.0, 0.55, 1.0]) if flake else 1.0)
        a = st["spin"][i]
        ang = np.linalg.norm(a)
        if ang > 1e-9:
            k = a / ang
            K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
            Rm = np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K
            sh = sh @ Rm.T
        b = len(V)
        V.extend((sh + st["p"][i]).tolist())
        F.extend([[b + j for j in f] for f in _TET_F])
        M.extend([1 if flake else 0] * 4)
    me = o.data
    me.clear_geometry()
    me.from_pydata([tuple(v) for v in V], [], F)
    for p, mi in zip(me.polygons, M):
        p.material_index = mi
    me.update()


# ------------------------------------------------------------------------------------------------ the air (graphics)

def air_material():
    mt = bpy.data.materials.new("Air streak")
    mt.use_nodes = True
    nt = mt.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.70, 0.90, 1.0, 1)
    em.inputs["Strength"].default_value = 3.0
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    # dashes running along the streak: the uv's u is the run (m); a value node "Phase" moves them
    uv = nt.nodes.new("ShaderNodeUVMap")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv.outputs["UV"], sep.inputs[0])
    ph = nt.nodes.new("ShaderNodeValue")
    ph.name = "Phase"
    ph.outputs[0].default_value = 0.0
    add = nt.nodes.new("ShaderNodeMath")
    add.operation = "SUBTRACT"
    nt.links.new(sep.outputs["X"], add.inputs[0])
    nt.links.new(ph.outputs[0], add.inputs[1])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = 1 / 0.50                # one pulse every half metre
    nt.links.new(add.outputs[0], mul.inputs[0])
    fr = nt.nodes.new("ShaderNodeMath")
    fr.operation = "FRACT"
    nt.links.new(mul.outputs[0], fr.inputs[0])
    tail = nt.nodes.new("ShaderNodeMapRange")             # the tail brightening to the head at 0.82 of the pulse...
    tail.inputs["From Min"].default_value, tail.inputs["From Max"].default_value = 0.10, 0.82
    tail.interpolation_type = "SMOOTHSTEP"
    nt.links.new(fr.outputs[0], tail.inputs["Value"])
    front = nt.nodes.new("ShaderNodeMapRange")            # ...and a crisp front just ahead of it
    front.inputs["From Min"].default_value, front.inputs["From Max"].default_value = 0.83, 0.88
    front.inputs["To Min"].default_value, front.inputs["To Max"].default_value = 1.0, 0.0
    front.interpolation_type = "SMOOTHSTEP"
    nt.links.new(fr.outputs[0], front.inputs["Value"])
    dash = nt.nodes.new("ShaderNodeMath")
    dash.operation = "MULTIPLY"
    nt.links.new(tail.outputs["Result"], dash.inputs[0])
    nt.links.new(front.outputs["Result"], dash.inputs[1])
    fade = nt.nodes.new("ShaderNodeMath")                 # the fade along a streak (uv v holds it: 0 at its ends)
    fade.operation = "MULTIPLY"
    nt.links.new(dash.outputs[0], fade.inputs[0])
    nt.links.new(sep.outputs["Y"], fade.inputs[1])
    a = nt.nodes.new("ShaderNodeMath")
    a.operation = "MULTIPLY"
    a.inputs[1].default_value = 0.85
    nt.links.new(fade.outputs[0], a.inputs[0])
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(a.outputs[0], mx.inputs["Fac"])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    return mt


def air_obj(parent) -> object:
    o = VS.mesh_obj("Air streaks", np.zeros((3, 3)), [[0, 1, 2]], [air_material()], parent=parent, part="graphic", smooth=True)
    o.hide_render = True
    o.visible_shadow = False
    return o


def set_air(o, lines: list, phase: float, r: float = 0.0026) -> None:
    """Thin tubes along the streamlines (rig frame), tapered to their ends; uv u = the run along each (m, each line's pulses offset
    by its own amount so they do not march in step), v = its fade (0 at the ends, 1 along the middle)."""
    if not lines:
        o.hide_render = True
        return
    o.hide_render = False
    V, F, UV = [], [], []
    sides = 6
    rng = np.random.default_rng(17)
    for pts in lines:
        P = np.asarray(pts, float)
        if len(P) < 2:
            continue
        lag = float(rng.uniform(0.0, 0.5))
        run = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        L = run[-1]
        base = len(V)
        for k, p in enumerate(P):
            t = P[min(k + 1, len(P) - 1)] - P[max(k - 1, 0)]
            t /= np.linalg.norm(t) + 1e-12
            a = np.cross(t, [0.0, 0.0, 1.0])
            if np.linalg.norm(a) < 1e-6:
                a = np.cross(t, [1.0, 0.0, 0.0])
            a /= np.linalg.norm(a)
            b = np.cross(t, a)
            fade = max(0.0, min(1.0, run[k] / 0.25, (L - run[k]) / 0.25))
            rk = r * (0.25 + 0.75 * fade)
            for j in range(sides):
                ang = 2 * math.pi * j / sides
                V.append(p + rk * (math.cos(ang) * a + math.sin(ang) * b))
                UV.append((run[k] + lag, fade))
        for k in range(len(P) - 1):
            for j in range(sides):
                a0 = base + k * sides + j
                a1 = base + k * sides + (j + 1) % sides
                F.append([a0, a1, a1 + sides, a0 + sides])
    me = o.data
    me.clear_geometry()
    me.from_pydata([tuple(map(float, v)) for v in V], [], F)
    uvl = me.uv_layers.new(name="UVMap") if not me.uv_layers else me.uv_layers[0]
    for poly in me.polygons:
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            uvl.data[li].uv = UV[vi]
    me.update()
    o.active_material.node_tree.nodes["Phase"].outputs[0].default_value = phase
