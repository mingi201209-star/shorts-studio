"""EP.63 set (Blender): the cherry sedan (EP.61's: the pinned CC0 car) with its intake's slot and, for some shots, a snorkel; the
flood's water, the sheet and the drops it throws; the studio: EP.61's engine section with its chamber cut to 9.9:1, an intake port
and runner, the water and the air in the cylinder, a rod that bends, and a drinking straw in a little press.

Parts: car, intake, snorkel, water, spray, sec_block, sec_head, sec_piston, eng_rod, eng_crank, eng_valve, eng_cam, eng_vspring,
eng_tower, eng_plug, eng_bolt, eng_pin, eng_pan, runner, fluid, air, straw, press, backdrop."""
from __future__ import annotations

import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from benchmarks.brake_vanes import vane_set as VS
from benchmarks.doorhandle import door_real as R
from benchmarks.hydrolock import hydro_geom as g          # (first: it cuts EP.61's chamber before the section is built)
from benchmarks.hydrolock import hydro_sim as hs
from benchmarks.radiator_cap import cap_set as CS

STUDIO = Vector(g.STUDIO)
CHERRY = CS.CHERRY


# ---------------------------------------------------------------- mesh helpers

def set_mesh(o, V, F, attr: tuple | None = None) -> None:
    """Replace o's mesh: verts (n, 3) and faces (an (m, k) array or a list of index lists); attr (name, (n,) floats): a value per
    point for its material (an Attribute node)."""
    me = o.data
    me.clear_geometry()
    V = np.asarray(V, np.float32).reshape(-1, 3)
    if isinstance(F, np.ndarray):
        sizes = np.full(len(F), F.shape[1] if F.ndim == 2 else 0, np.int32)
        flat = F.astype(np.int32).ravel()
    else:
        sizes = np.array([len(f) for f in F], np.int32)
        flat = np.fromiter((i for f in F for i in f), np.int32, int(sizes.sum()))
    if len(V):
        me.vertices.add(len(V))
        me.vertices.foreach_set("co", V.ravel())
        if len(sizes):
            me.loops.add(len(flat))
            me.loops.foreach_set("vertex_index", flat)
            me.polygons.add(len(sizes))
            me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(np.int32))
            me.polygons.foreach_set("use_smooth", np.ones(len(sizes), dtype=bool))
        if attr is not None:
            a = me.attributes.get(attr[0]) or me.attributes.new(attr[0], "FLOAT", "POINT")
            a.data.foreach_set("value", np.asarray(attr[1], np.float32).ravel())
    me.update()


_ICO = {}


def _ico(level: int):
    if level not in _ICO:
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=level, radius=1.0)
        _ICO[level] = (np.array([v.co[:] for v in bm.verts]), np.array([[v.index for v in f.verts] for f in bm.faces]))
        bm.free()
    return _ICO[level]


def blobs(o, centres, dirs, half_len, radii, level: int = 1) -> None:
    """Stretched spheres: centre, unit direction, half length along it and radius across it, one each (drops, dots)."""
    IV, IF = _ico(level)
    n = len(centres)
    if n == 0:
        set_mesh(o, [], [])
        return
    u = np.asarray(dirs, float)
    ref = np.where(np.abs(u[:, :1]) < 0.9, np.array([[1.0, 0.0, 0.0]]), np.array([[0.0, 1.0, 0.0]]))
    e1 = np.cross(u, ref)
    e1 /= np.linalg.norm(e1, axis=1, keepdims=True)
    e2 = np.cross(u, e1)
    a = np.asarray(half_len, float)[:, None, None]
    r = np.asarray(radii, float)[:, None, None]
    T = IV[None, :, :]
    V = (np.asarray(centres, float)[:, None, :] + u[:, None, :] * (T[:, :, 2:3] * a) + e1[:, None, :] * (T[:, :, 0:1] * r)
         + e2[:, None, :] * (T[:, :, 1:2] * r))
    F = (IF[None, :, :] + (np.arange(n) * len(IV))[:, None, None]).reshape(-1, 3)
    set_mesh(o, V.reshape(-1, 3), F)


def tube(pts, r, sides=24, caps=True):
    """A tube along pts (parallel-transported rings: no twist), radius r (one or per point); verts and quads (+ end caps)."""
    pts = np.asarray(pts, float)
    radii = np.broadcast_to(np.asarray(r, float), (len(pts),))
    ang = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    V, prev = [], None
    for i, c in enumerate(pts):
        t = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        t = t / (np.linalg.norm(t) + 1e-12)
        if prev is None:
            u = np.cross(t, [0.0, 0.0, 1.0] if abs(t[2]) < 0.9 else [1.0, 0.0, 0.0])
        else:
            u = prev - (prev @ t) * t
        u /= np.linalg.norm(u) + 1e-12
        prev = u
        v = np.cross(t, u)
        V.extend((c + radii[i] * (np.cos(ang)[:, None] * u + np.sin(ang)[:, None] * v)).tolist())
    n = len(pts)
    F = [[i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k]
         for i in range(n - 1) for k in range(sides)]
    if caps:
        F.append(list(range(sides - 1, -1, -1)))
        F.append([(n - 1) * sides + k for k in range(sides)])
    return np.asarray(V), F


def catmull(pts, per=8):
    """A smooth curve through pts (Catmull-Rom, centripetal enough for these gentle bends)."""
    P = np.asarray(pts, float)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for t in np.linspace(0.0, 1.0, per, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(P[-2])
    return np.asarray(out)


def mesh_obj(name, V, F, mats, part, parent=None, fmat=None, smooth=True):
    o = CS.FS.empty_mesh(name, mats[0], part, parent)
    for m in mats[1:]:
        o.data.materials.append(m)
    set_mesh(o, V, F)
    if fmat is not None:
        o.data.polygons.foreach_set("material_index", np.asarray(fmat, np.int32))
    if not smooth:
        o.data.polygons.foreach_set("use_smooth", np.zeros(len(o.data.polygons), dtype=bool))
    return o


# ---------------------------------------------------------------- materials

def _n(mt, kind, **kw):
    return CS._n(mt, kind, **kw)


def _l(mt, a, b):
    return CS._l(mt, a, b)


def flood_water():
    """Muddy flood water: opaque brown, glossy, its surface stirred by two scales of ripples."""
    mt = R.pbr("Flood water", (0.105, 0.070, 0.038), 0.035, 0.0, Specular_IOR_Level=0.55, IOR=1.33)
    b = R.bsdf(mt)
    co = R._obj_coords(mt)
    n1 = _n(mt, "ShaderNodeTexNoise", Scale=1.6, Detail=6.0, Roughness=0.55)
    n2 = _n(mt, "ShaderNodeTexNoise", Scale=9.0, Detail=3.0, Roughness=0.5)
    _l(mt, co, n1.inputs["Vector"])
    _l(mt, co, n2.inputs["Vector"])
    add = _n(mt, "ShaderNodeMath", operation="MULTIPLY_ADD")
    _l(mt, n2.outputs["Fac"], add.inputs[0])
    add.inputs[1].default_value = 0.35
    _l(mt, n1.outputs["Fac"], add.inputs[2])
    bp = _n(mt, "ShaderNodeBump", Strength=0.10, Distance=0.02)
    _l(mt, add.outputs[0], bp.inputs["Height"])
    _l(mt, bp.outputs["Normal"], b.inputs["Normal"])
    # (a little silt: the colour drifts between ochre and darker brown over metres)
    n3 = _n(mt, "ShaderNodeTexNoise", Scale=0.18, Detail=2.0)
    _l(mt, co, n3.inputs["Vector"])
    mix = _n(mt, "ShaderNodeMix", data_type="RGBA")
    _l(mt, n3.outputs["Fac"], mix.inputs["Factor"])
    mix.inputs["A"].default_value = (0.085, 0.056, 0.030, 1)
    mix.inputs["B"].default_value = (0.135, 0.092, 0.050, 1)
    _l(mt, mix.outputs["Result"], b.inputs["Base Color"])
    return mt


def spray_mat(name="Spray", colour=(0.60, 0.50, 0.37), translucent=0.55):
    """Thrown muddy water: lit through (translucent) and glossy at its edges, no refraction (thin sheets and drops)."""
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    nt = mt.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    out = nt.nodes["Material Output"]
    tr = nt.nodes.new("ShaderNodeBsdfTranslucent")
    tr.inputs["Color"].default_value = (*[c * translucent for c in colour], 1)
    df = nt.nodes.new("ShaderNodeBsdfDiffuse")
    df.inputs["Color"].default_value = (*colour, 1)
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Roughness"].default_value = 0.12
    # aerated water scatters both ways: lit from the front it is white (diffuse), lit from behind it glows (translucent); added,
    # not mixed, so a front-lit drop is not half dark
    m1 = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(df.outputs[0], m1.inputs[0])
    nt.links.new(tr.outputs[0], m1.inputs[1])
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    m2 = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Fresnel"], m2.inputs["Fac"])
    nt.links.new(m1.outputs[0], m2.inputs[1])
    nt.links.new(gl.outputs[0], m2.inputs[2])
    nt.links.new(m2.outputs[0], out.inputs["Surface"])
    return mt


def sheet_mat():
    """The sheet the bumper throws: muddy water lit through (translucent over diffuse), a weak glint, rippled, and torn: holes open
    in it toward its edge (the point attribute "tear": 0 at the bumper, 1 at the edge) where it breaks into drops."""
    mt = spray_mat("Spray sheet", (0.74, 0.63, 0.47), 0.7)
    nt = mt.node_tree
    out = nt.nodes["Material Output"]
    surf = out.inputs["Surface"].links[0].from_node
    # weaker glint: the Fresnel factor scaled
    lw = next(n for n in nt.nodes if n.type == "LAYER_WEIGHT")
    sc_ = nt.nodes.new("ShaderNodeMath")
    sc_.operation = "MULTIPLY"
    sc_.inputs[1].default_value = 0.35
    nt.links.new(lw.outputs["Fresnel"], sc_.inputs[0])
    nt.links.new(sc_.outputs[0], surf.inputs["Fac"])
    lw.inputs["Blend"].default_value = 0.5
    co = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 7.0
    nz.inputs["Detail"].default_value = 8.0
    nz.inputs["Roughness"].default_value = 0.62
    st_ = nt.nodes.new("ShaderNodeMapping")
    st_.inputs["Scale"].default_value = (3.0, 3.0, 0.7)            # streaks along the flow (up the sheet)
    nt.links.new(co.outputs["Object"], st_.inputs["Vector"])
    nt.links.new(st_.outputs["Vector"], nz.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.6
    bp.inputs["Distance"].default_value = 0.01
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    for n in nt.nodes:
        if n.type in ("BSDF_TRANSLUCENT", "BSDF_DIFFUSE", "BSDF_GLOSSY"):
            nt.links.new(bp.outputs["Normal"], n.inputs["Normal"])
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "tear"
    # alpha: solid where the noise beats the tear (more holes toward the edge)
    nz2 = nt.nodes.new("ShaderNodeTexNoise")
    nz2.inputs["Scale"].default_value = 3.5
    nz2.inputs["Detail"].default_value = 6.0
    nt.links.new(st_.outputs["Vector"], nz2.inputs["Vector"])
    df = nt.nodes.new("ShaderNodeMath")
    df.operation = "SUBTRACT"
    nt.links.new(nz2.outputs["Fac"], df.inputs[0])
    tw = nt.nodes.new("ShaderNodeMath")
    tw.operation = "MULTIPLY_ADD"
    nt.links.new(at.outputs["Fac"], tw.inputs[0])
    tw.inputs[1].default_value = 0.55
    tw.inputs[2].default_value = 0.12
    nt.links.new(tw.outputs[0], df.inputs[1])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -0.02, 0.16
    nt.links.new(df.outputs[0], mr.inputs["Value"])
    tp = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mr.outputs["Result"], mx.inputs["Fac"])
    nt.links.new(tp.outputs[0], mx.inputs[1])
    nt.links.new(surf.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    return mt


def straw_mat():
    """A drinking straw: white plastic with two red stripes winding round it (object coordinates: its axis z)."""
    mt = R.pbr("Straw", (0.85, 0.85, 0.82), 0.3, 0.0, Subsurface_Weight=0.3, Subsurface_Radius=(0.004, 0.004, 0.004))
    b = R.bsdf(mt)
    tc = _n(mt, "ShaderNodeTexCoord")
    sep = _n(mt, "ShaderNodeSeparateXYZ")
    _l(mt, tc.outputs["Object"], sep.inputs[0])
    at = _n(mt, "ShaderNodeMath", operation="ARCTAN2")
    _l(mt, sep.outputs["Y"], at.inputs[0])
    _l(mt, sep.outputs["X"], at.inputs[1])
    ph = _n(mt, "ShaderNodeMath", operation="MULTIPLY_ADD")
    _l(mt, sep.outputs["Z"], ph.inputs[0])
    ph.inputs[1].default_value = 2 * math.pi / 0.030
    _l(mt, at.outputs[0], ph.inputs[2])
    sn = _n(mt, "ShaderNodeMath", operation="SINE")
    sm = _n(mt, "ShaderNodeMath", operation="MULTIPLY")
    _l(mt, ph.outputs[0], sm.inputs[0])
    sm.inputs[1].default_value = 2.0
    _l(mt, sm.outputs[0], sn.inputs[0])
    st = _n(mt, "ShaderNodeMapRange")
    st.inputs["From Min"].default_value, st.inputs["From Max"].default_value = 0.55, 0.65
    _l(mt, sn.outputs[0], st.inputs["Value"])
    mix = _n(mt, "ShaderNodeMix", data_type="RGBA")
    _l(mt, st.outputs["Result"], mix.inputs["Factor"])
    mix.inputs["A"].default_value = (0.86, 0.86, 0.83, 1)
    mix.inputs["B"].default_value = (0.60, 0.015, 0.02, 1)
    _l(mt, mix.outputs["Result"], b.inputs["Base Color"])
    return mt


def grille_mat():
    """The intake's slot: a black plastic mesh (a fine hexagon pattern pressed into it) over the dark duct behind."""
    mt = R.pbr("Intake mesh", (0.008, 0.008, 0.009), 0.55, 0.0)
    b = R.bsdf(mt)
    co = R._obj_coords(mt)
    vo = _n(mt, "ShaderNodeTexVoronoi", Scale=260.0, feature="DISTANCE_TO_EDGE")
    _l(mt, co, vo.inputs["Vector"])
    bp = _n(mt, "ShaderNodeBump", Strength=0.7, Distance=0.0006)
    _l(mt, vo.outputs["Distance"], bp.inputs["Height"])
    _l(mt, bp.outputs["Normal"], b.inputs["Normal"])
    return mt


def materials() -> dict:
    M = CS.materials()
    M["flood"] = flood_water()
    M["spray"] = spray_mat("Spray", (0.90, 0.86, 0.78), 0.6)
    M["sheet"] = spray_mat("Spray sheet", (0.80, 0.70, 0.55), 0.7)
    M["water_in"] = R.pbr("Engine water", (0.21, 0.13, 0.065), 0.04, 0.0, Coat_Weight=0.6, Coat_Roughness=0.02,
                          Emission_Color=(0.30, 0.18, 0.08, 1), Emission_Strength=0.35)
    M["air"] = VS.emitter("Air dot", (0.55, 0.82, 1.0), 2.5)
    M["straw"] = straw_mat()
    M["grille"] = grille_mat()
    M["press"] = R.pbr("Press steel", (0.42, 0.42, 0.43), 0.3, 1.0)
    R.micro(M["press"], scale=900.0, bump=0.05, rough_var=0.3, smudge=0.3)
    return M


# ---------------------------------------------------------------- the car, its intake and its snorkel

def _lamp_lens():
    """The headlamps' faces as an 80s lamp's glass: a clear coat over a chrome reflector seen through a regular grid of small
    rectangular prisms (EP.61's Voronoi bumps read as crumpled foil this close: the owner's 'nothing crude')."""
    mt = bpy.data.materials.get("lamp")
    if mt is None or not mt.use_nodes:
        return
    nt = mt.node_tree
    for n in [n for n in nt.nodes if n.bl_idname in ("ShaderNodeTexVoronoi", "ShaderNodeBump")]:
        nt.nodes.remove(n)
    b = R.bsdf(mt)
    b.inputs["Roughness"].default_value = 0.16
    co = R._obj_coords(mt)
    br = _n(mt, "ShaderNodeTexBrick")
    for k, v in (("Scale", 1.0), ("Mortar Size", 0.0018), ("Mortar Smooth", 0.6), ("Bias", 0.0), ("Brick Width", 0.016), ("Row Height", 0.011)):
        br.inputs[k].default_value = v
    br.offset = 0.0
    sw = _n(mt, "ShaderNodeSeparateXYZ")
    cmb = _n(mt, "ShaderNodeCombineXYZ")
    _l(mt, co, sw.inputs["Vector"])
    _l(mt, sw.outputs["X"], cmb.inputs["X"])                         # (the lamp's face: x across, z up)
    _l(mt, sw.outputs["Z"], cmb.inputs["Y"])
    _l(mt, cmb.outputs["Vector"], br.inputs["Vector"])
    bp = _n(mt, "ShaderNodeBump", Strength=0.35, Distance=0.0015)
    _l(mt, br.outputs["Fac"], bp.inputs["Height"])
    _l(mt, bp.outputs["Normal"], b.inputs["Normal"])


def load(source):
    """The cherry sedan (EP.61's car_load: it opens the car's file, so it comes first, before any material), then the materials, its
    intake's slot on the panel under the right headlamp and the snorkel (hidden unless a shot fits it). Returns (car, materials)."""
    C = CS.car_load(source)
    _lamp_lens()
    M = materials()
    I = g.INTAKE
    x0, x1, z0, z1 = I["x"] - I["w"] / 2, I["x"] + I["w"] / 2, I["z"] - I["h"] / 2, I["z"] + I["h"] / 2
    y = I["y"] + 0.0015
    r = 0.006                                                         # (its corners rounded)
    pts = []
    for cx, cz, a0 in ((x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + r, 180), (x1 - r, z0 + r, 270)):
        for k in range(5):
            a = math.radians(a0 + 22.5 * k)
            pts.append((cx + r * math.cos(a), y, cz + r * math.sin(a)))
    slot = mesh_obj("Intake slot", pts, [list(range(len(pts)))[::-1]], [M["grille"]], "intake", C["body"], smooth=False)
    C["slot"] = slot
    C["snorkel"] = snorkel(C, M)
    return C, M


def _car_bvh(C, with_mirror=True):
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for o in C["root"].children_recursive:
        if o.type != "MESH" or o.get("part") != "car" or o.name.startswith(("Front_", "Rear_")):
            continue
        if not with_mirror and o.name.startswith("Mirror"):
            continue
        bm = bmesh.new()
        bm.from_object(o, dg)
        bm.transform(o.matrix_world)
        out.append(BVHTree.FromBMesh(bm))
        bm.free()
    return out


def snorkel_path(C, clear: float = 0.005):
    """The snorkel's centreline: the guide points (hydro_geom.SNORKEL) smoothed, then pushed out from every panel and the mirror
    until the pipe clears them by `clear`, and smoothed again (three rounds)."""
    bv = _car_bvh(C)
    q, nrm = _fender_at(bv, g.SNORKEL[0])
    foot = [q + nrm * 0.006, q + nrm * 0.050]                       # out of the fender square to it, then up along the guides
    P = catmull([tuple(foot[0]), tuple(foot[1])] + g.SNORKEL[1:], 10)
    need = g.SNORKEL_R + clear
    for _ in range(4):
        for i in range(12, len(P)):                                 # (the foot stays square to the fender, on its flange)
            for t in bv:
                hit = t.find_nearest(Vector(P[i]))
                if hit[0] is None:
                    continue
                d = hit[3]
                if d < need:
                    away = np.asarray(P[i]) - np.asarray(hit[0])
                    nrm = away / (np.linalg.norm(away) + 1e-9) if d > 1e-6 else np.asarray(hit[1])
                    P[i] = np.asarray(hit[0]) + nrm * (need + 0.0005)
        Q = P.copy()
        Q[12:-1] = 0.25 * P[11:-2] + 0.5 * P[12:-1] + 0.25 * P[13:]
        P = Q
    worst = min(min(t.find_nearest(Vector(p))[3] for t in bv) for p in P[12:])
    return P, worst - g.SNORKEL_R


def _fender_at(bv, p):
    """The car's surface nearest p, and its outward normal there (toward p)."""
    hits = [h for h in (t.find_nearest(Vector(p)) for t in bv) if h[0] is not None]
    h = min(hits, key=lambda h: h[3])
    q, nrm = np.asarray(h[0], float), np.asarray(h[1], float)
    if np.dot(np.asarray(p, float) - q, nrm) < 0:
        nrm = -nrm
    return q, nrm / np.linalg.norm(nrm)


def flange_mesh(C, q, nrm, r: float, gap: float = 0.0025, thick: float = 0.006, rings: int = 10, sides: int = 48):
    """A plate that follows the fender round the snorkel's foot: points over a disc square to the normal, each cast back onto the
    car's surface, the plate's underside `gap` off it and its top `thick` above that; verts and faces (top, underside, rim)."""
    bv = _car_bvh(C, with_mirror=False)
    e1 = np.cross(nrm, [0.0, 0.0, 1.0])
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(nrm, e1)
    V_in, V_out = [], []
    grid = [(0.0, 0.0)] + [(r * (k / rings), 2 * math.pi * j / sides) for k in range(1, rings + 1) for j in range(sides)]
    for rad, a in grid:
        o = q + nrm * 0.08 + e1 * rad * math.cos(a) + e2 * rad * math.sin(a)
        best = None
        for t in bv:
            h = t.ray_cast(Vector(o), Vector(-nrm), 0.2)
            if h[0] is not None and (best is None or h[3] < best[3]):
                best = h
        hit = np.asarray(best[0], float) if best is not None else o - nrm * 0.08
        V_in.append(hit + nrm * gap)
        V_out.append(hit + nrm * (gap + thick))
    n = len(grid)
    V = V_out + V_in
    F = []
    ring = lambda k, j: 1 + (k - 1) * sides + (j % sides)      # noqa: E731
    for j in range(sides):
        F.append([0, ring(1, j), ring(1, j + 1)])
        F.append([n, n + ring(1, j + 1), n + ring(1, j)])
        for k in range(1, rings):
            F.append([ring(k, j), ring(k + 1, j), ring(k + 1, j + 1), ring(k, j + 1)])
            F.append([n + ring(k, j), n + ring(k, j + 1), n + ring(k + 1, j + 1), n + ring(k + 1, j)])
        F.append([ring(rings, j), n + ring(rings, j), n + ring(rings, j + 1), ring(rings, j + 1)])
    return np.asarray(V), F


def snorkel(C, M) -> dict:
    """The pipe (black textured plastic), a flange where it leaves the fender, and the ram head over the roof: a short drum across
    the pipe's top with its mouth (a dark mesh) facing forward."""
    P, gap = snorkel_path(C)
    root = VS.empty("Snorkel")
    root.parent = C["body"]
    V, F = tube(P, g.SNORKEL_R, 28)
    pipe = mesh_obj("Snorkel pipe", V, F, [M["black"]], "snorkel", root)
    # the flange: a plate round the pipe's foot that follows the fender, 2.5 mm off it (the pipe's end sits in it)
    q, nrm = _fender_at(_car_bvh(C), g.SNORKEL[0])
    V, F = flange_mesh(C, q, nrm, g.SNORKEL_R + 0.022)
    flange = mesh_obj("Snorkel flange", V, F, [M["black"]], "snorkel", root)
    # the head: a drum along y (its mouth forward), its middle on the pipe's top
    top = P[-1]
    hr, hl = g.SNORKEL_HEAD["r"], g.SNORKEL_HEAD["len"]
    c = top + np.array([0.0, 0.02, hr * 0.55])
    drum = [c - np.array([0.0, hl * 0.55, 0.0]), c + np.array([0.0, hl * 0.45, 0.0])]
    V, F = tube(drum, hr, 32)
    head = mesh_obj("Snorkel head", V, F, [M["black"]], "snorkel", root)
    mouth_c = drum[1] + np.array([0.0, 0.0015, 0.0])
    ang = np.linspace(0, 2 * math.pi, 32, endpoint=False)
    mv = [(mouth_c[0] + 0.92 * hr * math.cos(a), mouth_c[1], mouth_c[2] + 0.92 * hr * math.sin(a)) for a in ang]
    mouth = mesh_obj("Snorkel mouth", mv, [list(range(32))], [M["grille"]], "snorkel", root, smooth=False)
    return {"root": root, "parts": [pipe, flange, head, mouth], "path": P, "gap": gap, "head_c": c, "mouth": mouth_c}


def show_snorkel(C, on: bool) -> None:
    for o in C["snorkel"]["parts"]:
        o.hide_render = not on


# ---------------------------------------------------------------- the flood's thrown water

def points_group(name: str, mat):
    """Geometry nodes: the mesh's vertices as a point cloud (Cycles draws each as a sphere of its "radius"), in one material."""
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gi, go = ng.nodes.new("NodeGroupInput"), ng.nodes.new("NodeGroupOutput")
    mp = ng.nodes.new("GeometryNodeMeshToPoints")
    na = ng.nodes.new("GeometryNodeInputNamedAttribute")
    na.data_type = "FLOAT"
    na.inputs["Name"].default_value = "radius"
    sm = ng.nodes.new("GeometryNodeSetMaterial")
    sm.inputs["Material"].default_value = mat
    ng.links.new(gi.outputs[0], mp.inputs["Mesh"])
    ng.links.new(na.outputs["Attribute"], mp.inputs["Radius"])
    ng.links.new(mp.outputs["Points"], sm.inputs["Geometry"])
    ng.links.new(sm.outputs["Geometry"], go.inputs[0])
    return ng


def points_obj(name: str, mat, part: str):
    o = CS.FS.empty_mesh(name, mat, part)
    md = o.modifiers.new("Points", "NODES")
    md.node_group = points_group(name + " points", mat)
    return o


def spray_objects(M) -> dict:
    """The thrown water as two point clouds: the sheet's curtain (browner: solid water) and the drops (whiter: broken up)."""
    return {"sheet": points_obj("Spray sheet", M["sheet"], "spray"), "drops": points_obj("Spray drops", M["spray"], "spray")}


FILM_SHUTTER_S = 0.5 / 24.0                   # the road's exposure in the film's seconds (motion_blur_shutter 0.5 at 24 fps)


def place_spray(S, t: float, shutter: float) -> dict:
    """The thrown water at clock t. Each drop carries its "velocity" (m/s of the film's time: its path over the exposure, along u,
    over FILM_SHUTTER_S), which Cycles' motion blur draws as a streak, as a camera's exposure does: at full speed a drop flies
    about 20 cm in it. Drawn as sharp points they read as snowflakes at 1080x1920."""
    sp = hs.spray(t, shutter)
    set_mesh(S["sheet"], sp["pc"], [], ("radius", sp["pr"]))
    set_mesh(S["drops"], sp["c"], [], ("radius", sp["r"]))
    me = S["drops"].data
    if len(sp["c"]):
        streak = 2.0 * (np.asarray(sp["hl"], np.float32) - np.asarray(sp["r"], np.float32))      # (hl: the radius plus half the path)
        vel = np.asarray(sp["u"], np.float32) * streak[:, None] / FILM_SHUTTER_S
        a = me.attributes.get("velocity") or me.attributes.new("velocity", "FLOAT_VECTOR", "POINT")
        a.data.foreach_set("vector", vel.astype(np.float32).ravel())
        me.update()
    return {"drops": len(sp["c"]), "sheet": len(sp["pc"])}


# ---------------------------------------------------------------- the studio

def _cut_y(o, holes) -> None:
    """Round holes along y: holes = [(x, z, r, y0, y1)] (o's own frame)."""
    bms = []
    for x, z, r, y0, y1 in holes:
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=r, radius2=r, depth=y1 - y0)
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0.0, 0.0, 0.0), matrix=Matrix.Rotation(math.pi / 2, 3, "X"))
        bmesh.ops.translate(bm, verts=bm.verts, vec=(x, 0.5 * (y0 + y1), z))
        bms.append(bm)
    CS._bool_cut(o, bms)


def _half_sweep(path_yz, r_in, r_out, n_ang=20):
    """A half pipe (the far half, x >= 0) along a path in the cut's plane (y, z): its outer and inner walls, the two strips on the
    cut (x = 0) and its two end rings. Returns verts, faces and each face's material slot (0: the wall, 1: the cut)."""
    P = np.array([(0.0, y, z) for y, z in path_yz], float)
    P = catmull(P, 6)
    n = len(P)
    ang = np.linspace(-math.pi / 2, math.pi / 2, n_ang)
    V = []
    for i in range(n):
        t = P[min(i + 1, n - 1)] - P[max(i - 1, 0)]
        t /= np.linalg.norm(t)
        nrm = np.array([0.0, -t[2], t[1]])                            # in the cut's plane, across the path
        for rr in (r_out, r_in):
            for a in ang:
                V.append(P[i] + rr * (math.cos(a) * np.array([1.0, 0.0, 0.0]) + math.sin(a) * nrm))
    k = 2 * n_ang

    def idx(i, w, j):
        return i * k + w * n_ang + j
    F, FM = [], []
    for i in range(n - 1):
        for j in range(n_ang - 1):
            F.append([idx(i, 0, j), idx(i, 0, j + 1), idx(i + 1, 0, j + 1), idx(i + 1, 0, j)])     # outer
            FM.append(0)
            F.append([idx(i, 1, j), idx(i + 1, 1, j), idx(i + 1, 1, j + 1), idx(i, 1, j + 1)])     # inner
            FM.append(0)
        for j in (0, n_ang - 1):                                     # the cut's strips
            a, b_ = (idx(i, 0, j), idx(i, 1, j)), (idx(i + 1, 0, j), idx(i + 1, 1, j))
            F.append([a[0], b_[0], b_[1], a[1]] if j == 0 else [a[0], a[1], b_[1], b_[0]])
            FM.append(1)
    for i, sgn in ((0, 1), (n - 1, -1)):                             # the end rings
        for j in range(n_ang - 1):
            q = [idx(i, 0, j), idx(i, 1, j), idx(i, 1, j + 1), idx(i, 0, j + 1)]
            F.append(q if sgn > 0 else q[::-1])
            FM.append(0)
    return np.asarray(V), F, FM, P


def _rod(M):
    """EP.61's rod (its origin at the pin's eye, the big end l below; y across in the cut's plane), its shank's sides cut into 24
    steps so it can bend."""
    E = g.cg.ENG
    l = E["rod_l"]
    small = CS._circle(0.0, 0.0, E["small_r"], 28, math.radians(-50), math.radians(230), True)
    big = CS._circle(0.0, -l, E["big_r"], 30, math.radians(130), math.radians(410), True)

    def side(a, b, n=24):
        return [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n)]
    out = small + side(small[-1], big[0]) + big + side(big[-1], small[0])
    rod = CS._xprism("Section connecting rod", out, 0.0, E["rod_t"], [M["steel"], M["cut"]], "eng_rod")
    CS._cut_x(rod, [(0.0, 0.0, E["small_bore"], -0.01, 0.02), (0.0, -l, E["big_bore"], -0.01, 0.02)])
    CS._cut_face(rod)
    rod["part"] = "eng_rod"
    base = np.empty(len(rod.data.vertices) * 3, np.float64)
    rod.data.vertices.foreach_get("co", base)
    return rod, base.reshape(-1, 3)


def bend_rod(X, delta: float, bow: float) -> None:
    V = hs.rod_bend(X["rod_base"], delta, bow)
    X["rod"].data.vertices.foreach_set("co", V.astype(np.float32).ravel())
    X["rod"].data.update()


def studio(M) -> dict:
    """EP.61's engine section at STUDIO (its chamber cut to 9.9:1 by hydro_geom), the coolant, ice and flame left out; an intake
    port cut through the head and a runner (a half pipe) on to it; the water and air in the cylinder; the bendable rod; the straw
    in its press; the lamps and a dark card behind."""
    X = CS.engine_section(M)
    X["root"].location = STUDIO
    for k in ("fill", "fill_h", "ice", "bubbles", "crack", "glow", "flame"):
        X[k].hide_render = True
        X[k].hide_viewport = True
    # the port: through the head from the intake valve's pocket (y +) out to its side
    _cut_y(X["head"], [(0.0, g.PORT_Z, g.PORT_R, g.cg.ENG["valve_y"], g.cg.BLOCK_W + 0.01)])
    CS._cut_face(X["head"])
    V, F, FM, path = _half_sweep([(g.RUNNER[0][0] + 0.0003, g.RUNNER[0][1])] + g.RUNNER[1:], g.PORT_R, g.PORT_R + g.RUNNER_WALL)
    runner = mesh_obj("Intake runner", V, F, [M["black"], M["cut"]], "runner", X["root"], fmat=FM)
    # the rod, again, with a shank that bends
    old = X["rod"]
    rod, base = _rod(M)
    rod.parent = X["root"]
    X["objs"] = [o for o in X["objs"] if o is not old] + [rod]
    X["solid"] = [o for o in X["solid"] if o is not old] + [rod]
    bpy.data.objects.remove(old)
    X["rod"], X["rod_base"] = rod, base
    # the water on the crown (a half disc, 1 m tall: scaled to its depth each frame), the stream into the port, the air's dots
    prof = [(0.0, 0.0), (g.BORE_R - 0.0007, 0.0), (g.BORE_R - 0.0007, 1.0), (0.0, 1.0)]
    layer = VS.lathe("Cylinder water", prof, [M["water_in"]], n=64, a0=-math.pi / 2, a1=math.pi / 2, part="fluid")
    layer.parent = X["root"]
    stream = CS.FS.empty_mesh("Port water", M["water_in"], "fluid", X["root"])
    air = CS.FS.empty_mesh("Cylinder air", M["air"], "air", X["root"])
    X.update(runner=runner, runner_path=path, layer=layer, stream=stream, air_dots=air)
    X["objs"] += [runner]
    # the straw and its press (beside the section, 40 cm along y)
    sr = VS.empty("Straw press")
    sr.parent = X["root"]
    sr.location = g.STRAW["at"]
    base_plate = R.rbox("Press base", (-0.045, -0.045, -0.014), (0.045, 0.045, -0.0002), M["press"], r=0.002)
    base_plate.parent = sr
    base_plate["part"] = "press"
    top_plate = R.rbox("Press plate", (-0.045, -0.045, 0.0002), (0.045, 0.045, 0.014), M["press"], r=0.002)
    top_plate.parent = sr
    top_plate["part"] = "press"
    straw = CS.FS.empty_mesh("Straw", M["straw"], "straw", sr)
    X.update(press=sr, press_base=base_plate, press_top=top_plate, straw=straw)
    X["lamps"] = lamps()
    card = R.rbox("Studio card", (0.9, -2.5, -1.2), (0.95, 2.5, 2.2), M["backdrop"], r=0.0)
    card.parent = X["root"]
    card["part"] = "backdrop"
    X["card"] = card
    X["studio_objs"] = [X["root"]] + list(X["root"].children_recursive)
    return X


def lamps() -> dict:
    L = {}

    def area(name, loc, target, size, colour=(1.0, 0.97, 0.93), energy=10.0):
        d = bpy.data.lights.new(name, "AREA")
        d.size, d.color, d.energy = size, colour, energy
        d.shape = "RECTANGLE"
        d.size_y = size * 0.6
        o = bpy.data.objects.new(name, d)
        bpy.context.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        L[name] = o
        return o
    s = STUDIO + Vector((0.0, 0.0, 0.18))
    area("sec_key", s + Vector((-0.25, -0.75, 0.55)), s, 0.5, energy=16.0)
    area("sec_rim", s + Vector((0.30, 0.65, 0.62)), s, 0.45, (0.85, 0.9, 1.0), 30.0)
    area("sec_fill", s + Vector((-0.7, 0.4, -0.1)), s, 0.8, energy=2.5)
    q = STUDIO + Vector(g.STRAW["at"]) + Vector((0.0, 0.0, 0.11))
    area("straw_key", q + Vector((-0.30, -0.25, 0.30)), q, 0.35, energy=7.0)
    area("straw_rim", q + Vector((0.25, 0.30, 0.25)), q, 0.3, (0.85, 0.9, 1.0), 6.0)
    return L


def place_engine(X, e: dict) -> dict:
    """Pose the section (hydro_sim.engine's dict e plus 'stream': the port's water 0..1 on its way in, 'air': the dots' share
    shown) and return the points the overlay and the gates use (world)."""
    E = g.cg.ENG
    X["piston"].location = (0.0, 0.0, e["piston_dz"])
    X["rod"].location = (0.0, 0.0, e["pin_z"])
    X["rod"].rotation_euler = (e["rod_tilt"], 0.0, 0.0)
    bend_rod(X, e["delta"], e["bow"])
    X["crank"].rotation_euler = (-e["theta"], 0.0, 0.0)
    for k, (v, y) in enumerate((("exhaust", -E["valve_y"]), ("intake", E["valve_y"]))):
        lift = e[v]["lift"]
        X["valves"][k].location = (0.0, 0.0, E["zr"] - lift)
        X["cams"][k].location = (0.0, y, E["cam_z"])
        X["cams"][k].rotation_euler = (e[v]["cam"], 0.0, 0.0)
        w = E["spring_wire"]
        z0, z1 = g.cg.HEAD_Z1 + 0.5 * w + 0.0003, E["zr"] + E["ret_z"][0] - lift - 0.5 * w - 0.0002
        CS.FS.set_tube(X["springs"][k], [(a, b + y, c) for a, b, c in CS.spring_pts(z0, z1, E["spring_r"], E["spring_coils"])],
                       0.5 * w, sides=10)
    crown = g.cg.PISTON_Z[1] + e["piston_dz"]
    wh = min(e.get("water_h", 0.0), E["zr"] - crown - 0.0004)
    X["layer"].hide_render = wh < 0.0004
    X["layer"].location = (0.0, 0.0, crown + 0.0003)
    X["layer"].scale = (1.0, 1.0, max(wh - 0.0003, 1e-4))
    # the air: dots spread through the gas over the water (their share of the room is fixed: they crowd as it shrinks)
    na = int(e.get("air", 0.0) * AIR_N)
    if na > 0:
        rng = np.random.default_rng(3)
        U = rng.random((AIR_N, 3))[:na]
        rad = (g.BORE_R - 0.0025) * np.sqrt(U[:, 0])
        th = (U[:, 1] - 0.5) * math.pi * 0.96
        lo = crown + wh + 0.0012
        hi = E["zr"] - 0.0012
        z = lo + (hi - lo) * U[:, 2]
        C_ = np.stack([0.0015 + rad * np.cos(th) * 0.999, rad * np.sin(th), z], -1)
        blobs(X["air_dots"], C_, np.tile([0.0, 0.0, 1.0], (na, 1)), np.full(na, 0.0011), np.full(na, 0.0011), level=1)
    else:
        set_mesh(X["air_dots"], [], [])
    # the water on its way in: drops strung along the runner and the port, then falling from the open valve into the cylinder
    st = e.get("stream", 0.0)
    if st > 0.0:
        C_, D_ = stream_drops(X, st, crown + wh)
        blobs(X["stream"], C_, D_, np.full(len(C_), 0.0034), np.full(len(C_), 0.0022), level=1)
    else:
        set_mesh(X["stream"], [], [])
    root = X["root"].matrix_world
    return {"crown": tuple(root @ Vector((0.0, 0.0, crown))), "roof": tuple(root @ Vector((0.0, 0.0, E["zr"]))),
            "rod_mid": tuple(root @ Vector((0.0, e["bow"], e["pin_z"] - 0.5 * E["rod_l"]))),
            "port": tuple(root @ Vector((0.0, 0.07, g.PORT_Z))),
            "water_top": tuple(root @ Vector((0.0, 0.0, crown + wh)))}


AIR_N = 260


def stream_drops(X, st: float, floor_z: float):
    """The port's water at progress st (0..1): drops along the runner's path (from its far end) and the port into the pocket, then a
    curtain falling past the open valve's head to the water's surface (section frame)."""
    E = g.cg.ENG
    path = np.asarray(X["runner_path"])[::-1]                         # from the air box's end to the head
    port = np.array([(0.0, y, g.PORT_Z) for y in np.linspace(g.cg.BLOCK_W, E["valve_y"] + 0.004, 10)])
    P = np.vstack([path, port])
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    s = np.concatenate([[0.0], np.cumsum(seg)])
    rng = np.random.default_rng(11)
    k = 90
    u = (np.arange(k) / k + rng.random(k) * 0.01)
    reach = st * (s[-1] + 0.06)                                       # how far the water has come
    along = reach - u * (s[-1] + 0.06) * 0.8
    C_, D_ = [], []
    for a in along:
        if a < 0.0:
            continue
        if a <= s[-1]:
            i = min(int(np.searchsorted(s, a)) - 1, len(seg) - 1)
            i = max(i, 0)
            f = (a - s[i]) / max(seg[i], 1e-9)
            p = P[i] + (P[i + 1] - P[i]) * f
            d = (P[i + 1] - P[i]) / max(seg[i], 1e-9)
            p = p + np.array([0.0015 + 0.003 * rng.random(), (rng.random() - 0.5) * 0.008, (rng.random() - 0.5) * 0.006 - 0.002])
        else:
            fall = a - s[-1]
            yy = E["valve_y"] + (rng.random() - 0.5) * 0.024
            p = np.array([0.0015 + 0.004 * rng.random(), yy, E["zr"] - 0.004 - fall * 1.4])
            if p[2] < floor_z + 0.002:
                continue
            d = np.array([0.0, 0.0, -1.0])
        C_.append(p)
        D_.append(d)
    return np.asarray(C_).reshape(-1, 3), np.asarray(D_).reshape(-1, 3)


def place_straw(X, push: float) -> dict:
    """The straw at `push` (hydro_sim.straw_line): a thin tube on its centreline, pinched flat at its crease; the press's top plate
    on its top."""
    line, drop = hs.straw_line(push)
    r = g.STRAW["r"]
    n = len(line)
    s = np.linspace(0.0, 1.0, n)
    k = max(0.0, (push - 0.35) / 0.65)
    flat = 1.0 - 0.6 * k * np.exp(-((s - 0.5) / 0.05) ** 2)          # the crease flattens the tube (across its bend)
    sides = 20
    ang = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    V = []
    for i in range(n):
        t = line[min(i + 1, n - 1)] - line[max(i - 1, 0)]
        t /= np.linalg.norm(t)
        bx = np.array([1.0, 0.0, 0.0])
        by = np.cross(t, bx)
        for a in ang:
            V.append(line[i] + r * (math.cos(a) * bx / flat[i] ** 0.3 + math.sin(a) * by * flat[i]))
    V = np.asarray(V) + np.array([0.0, 0.0, 0.0003])
    F = [[i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j]
         for i in range(n - 1) for j in range(sides)]
    set_mesh(X["straw"], V, F)
    top = float(line[-1, 2]) + 0.0006
    X["press_top"].location = (0.0, 0.0, top)
    return {"drop": drop, "top": top}


def show_studio(X, engine_on: bool, straw_on: bool) -> None:
    for o in X["studio_objs"]:
        if o.type in ("MESH", "EMPTY"):
            o.hide_render = False
    press = [X["press"], X["press_base"], X["press_top"], X["straw"]]
    for o in X["studio_objs"]:
        if o.type == "MESH" and o not in press and o is not X["card"]:
            o.hide_render = not engine_on or o.hide_viewport
    for o in press:
        o.hide_render = not straw_on
