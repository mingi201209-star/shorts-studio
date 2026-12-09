"""EP.59 scene (Blender): every part from vane_geom.py's numbers, real size, real materials. No text anywhere in the scene.

Sets (each in its own place, all within 25 m of the origin so float32 keeps micrometres):
- "corner": a car on a lift in a real auto workshop (Poly Haven HDRI), the left front wheel off: the vented disc on the hub with its
  five studs, the floating caliper (piston housing, bridge, fingers, slide pins, hose) and its bracket, the two pads, the dust shield,
  the knuckle and the strut, the wheel arch (liner and painted wing). The same corner also carries the curved-vane disc and a red
  caliper (the "fast car"), and a half-cut caliper for the squeeze.
- "cut": the vented disc alone, sectioned like a parts-catalogue cutaway (a quarter taken out, or only the outboard plate opened over
  a window so the vanes and channels show), turning slowly; the air drawn as glowing streaks through the channels.
- "bench": a plywood workbench with a left and a right curved-vane disc (windows opened), a vented front disc and a solid rear disc.

Materials: machined cast iron with concentric turning marks (anisotropic, along the grooves) on the friction faces, raw sand-cast iron
with rust in the vents and on the edges, a zinc-flake coated hat, painted and bare castings, chrome piston, rubber, zinc-plated studs;
the friction faces glow (blackbody) as they heat."""
from __future__ import annotations

import hashlib
import math
import urllib.request
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from benchmarks.brake_vanes import vane_geom as G
from benchmarks.doorhandle import door_real as R

ROOT = Path(__file__).resolve().parents[2]
PH = ROOT / "assets/polyhaven"
HDRI = ("autoshop_01_4k.exr", "https://dl.polyhaven.org/file/ph-assets/HDRIs/exr/4k/autoshop_01_4k.exr",
        "c482522c3508d9013c14453e93feef3aa4cbc6ecfe287efbb18ed5c52ad2a14c")
TEX = {"plywood_diff": "050a15a796413b91c9cd5ca026dd3c4df83746bb1103ae14ae91503577dead8c",
       "plywood_nor_gl": "2391dbe49aaecd6584d12731d4470bf91ba33b5c7f05c78ec5900fcae28f0310",
       "plywood_rough": "bfd6947bca45a306f8c29add227c5eb9c7903d0cf1e72ce114483eb75305aa74"}

CORNER = Vector((0.0, 0.0, 1.0))         # the hub's centre (the car on a lift)
CUT = Vector((0.0, 8.0, 1.0))
BENCH = Vector((0.0, 16.0, 0.0))
BENCH_Z = 0.90                           # the bench top
PAIR_X = 0.205                           # the curved pair's centres either side of the bench's middle
REAR_X = 0.33                            # the solid rear disc's centre beside the cut set's front disc
DISC_TO_WORLD = Matrix.Rotation(-math.pi / 2, 4, "X")     # disc z (outboard) -> world +y, disc y -> world -z


def fetch() -> None:
    R._get(HDRI[1], PH / HDRI[0], HDRI[2])
    for k, sha in TEX.items():
        t, s = ("plywood", k[len("plywood_"):])
        R._get(f"https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/{t}/{t}_{s}_2k.jpg", PH / "tex" / f"{t}_{s}_2k.jpg", sha)


# ---------------------------------------------------------------- mesh plumbing

def mesh_obj(name, verts, faces, mats, fmat=None, smooth=True, parent=None, part=None, sharp=35.0):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(int(i) for i in f) for f in faces])
    me.validate()
    for m in mats:
        me.materials.append(m)
    if fmat is not None and len(me.polygons) == len(fmat):
        me.polygons.foreach_set("material_index", np.asarray(fmat, np.int32))
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(sharp))
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    if parent is not None:
        o.parent = parent
    if part:
        o["part"] = part
    return o


def empty(name, parent=None, mb=None, part=None):
    e = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(e)
    if parent is not None:
        e.parent = parent
    if mb is not None:
        e.matrix_basis = mb
    if part:
        e["part"] = part
    return e


def lathe(name, prof, mats, seg_mat=None, n=192, a0=0.0, a1=2 * math.pi, cap_mat=0, parent=None, part=None, centre=(0.0, 0.0),
          sharp=35.0):
    """A solid of revolution of a closed (rho, z) polygon about the z axis through `centre` (x, y), over angles a0..a1 (a part turn
    closed by its two cut faces, material cap_mat). seg_mat[j] is the material of the faces swept by the profile's edge j -> j+1."""
    full = abs((a1 - a0) - 2 * math.pi) < 1e-9
    m = len(prof)
    k = n if full else max(2, int(round(n * (a1 - a0) / (2 * math.pi)))) + 1
    ang = np.linspace(a0, a1, k, endpoint=not full)
    cx, cy = centre
    V = [(cx + r * math.cos(a), cy + r * math.sin(a), z) for a in ang for r, z in prof]
    F, FM = [], []
    rings = k if full else k - 1
    for i in range(rings):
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
    return mesh_obj(name, V, F, mats, FM, parent=parent, part=part, sharp=sharp)


def prism(name, outline, z0, z1, mats, side_mat=0, top_mat=0, bottom_mat=0, parent=None, part=None, sharp=35.0):
    """A closed (x, y) outline extruded along z from z0 to z1."""
    m = len(outline)
    V = [(x, y, z0) for x, y in outline] + [(x, y, z1) for x, y in outline]
    F = [(j, (j + 1) % m, m + (j + 1) % m, m + j) for j in range(m)]
    FM = [side_mat] * m
    F.append(tuple(range(m))[::-1])
    FM.append(bottom_mat)
    F.append(tuple(m + j for j in range(m)))
    FM.append(top_mat)
    return mesh_obj(name, V, F, mats, FM, parent=parent, part=part, sharp=sharp)


def tube(name, pts, r, mats, parent=None, part=None, sides=12, cap=True):
    pts = np.asarray(pts, float)
    V, F = [], []
    up = np.array([0.0, 0.0, 1.0])
    prev_u = None
    for i, c in enumerate(pts):
        t = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        t /= np.linalg.norm(t) + 1e-12
        if prev_u is None:
            u = np.cross(t, up if abs(t @ up) < 0.9 else np.array([1.0, 0, 0]))
        else:
            u = prev_u - (prev_u @ t) * t                             # parallel transport: no twist
        u /= np.linalg.norm(u)
        prev_u = u
        v = np.cross(t, u)
        for kk in range(sides):
            a = 2 * math.pi * kk / sides
            V.append(c + r * (math.cos(a) * u + math.sin(a) * v))
    for i in range(len(pts) - 1):
        for kk in range(sides):
            a, b = i * sides + kk, i * sides + (kk + 1) % sides
            F.append((a, b, b + sides, a + sides))
    if cap:
        F.append(tuple(range(sides))[::-1])
        F.append(tuple((len(pts) - 1) * sides + kk for kk in range(sides)))
    return mesh_obj(name, V, F, mats, parent=parent, part=part, sharp=80.0)


def cut_holes(o, holes, mat=None):
    """Drill holes through a mesh (exact boolean, then baked): holes = [(x, y, r, z0, z1)] along z in the object's own frame."""
    cutters = []
    for i, (x, y, r, z0, z1) in enumerate(holes):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=40, radius1=r, radius2=r, depth=z1 - z0)
        bmesh.ops.translate(bm, verts=bm.verts, vec=(x, y, 0.5 * (z0 + z1)))
        me = bpy.data.meshes.new(f"{o.name} hole {i}")
        bm.to_mesh(me)
        bm.free()
        co = bpy.data.objects.new(me.name, me)
        bpy.context.collection.objects.link(co)
        co.parent = o.parent
        co.matrix_basis = o.matrix_basis
        cutters.append(co)
        md = o.modifiers.new(f"hole {i}", "BOOLEAN")
        md.operation, md.solver, md.object = "DIFFERENCE", "EXACT", co
        if mat is not None:
            md.material_mode = "TRANSFER"
            co.data.materials.append(mat)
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


# ---------------------------------------------------------------- materials

def _n(mt, kind, **kw):
    return R._new(mt, kind, **kw)


def _l(mt, a, b):
    R._link(mt, a, b)


def _radius(mt):
    """Distance from the object's z axis (the disc's axle), object space."""
    tc = _n(mt, "ShaderNodeTexCoord")
    vm = _n(mt, "ShaderNodeVectorMath")
    vm.operation = "MULTIPLY"
    vm.inputs[1].default_value = (1.0, 1.0, 0.0)
    _l(mt, tc.outputs["Object"], vm.inputs[0])
    ln = _n(mt, "ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    _l(mt, vm.outputs[0], ln.inputs[0])
    return ln.outputs["Value"], tc


def _band(mt, rad, r0, r1, soft):
    """1 inside [r0, r1] of the radius, fading over `soft` at each side."""
    a = _n(mt, "ShaderNodeMapRange")
    a.inputs["From Min"].default_value, a.inputs["From Max"].default_value = r0 - soft, r0 + soft
    _l(mt, rad, a.inputs["Value"])
    b = _n(mt, "ShaderNodeMapRange")
    b.inputs["From Min"].default_value, b.inputs["From Max"].default_value = r1 + soft, r1 - soft
    _l(mt, rad, b.inputs["Value"])
    m = _n(mt, "ShaderNodeMath")
    m.operation = "MULTIPLY"
    _l(mt, a.outputs["Result"], m.inputs[0])
    _l(mt, b.outputs["Result"], m.inputs[1])
    return m.outputs[0]


def friction_iron(name, heat=True):
    """Machined grey cast iron: concentric turning marks (anisotropic highlights across them), the pads' darker track, fine pitting.
    Hot, the track darkens (oxide) and glows from a dull cherry red to orange, brightest mid-track and in blotches that turn with the
    disc. "Heat K" (0..1) picks the colour and how dark the iron gets, "Heat S" the strength; the renderer sets both per frame."""
    mt = R.pbr(name, (0.33, 0.33, 0.34), 0.26, 1.0)
    b = R.bsdf(mt)
    rad, tc = _radius(mt)
    tg = _n(mt, "ShaderNodeTangent")
    tg.direction_type, tg.axis = "RADIAL", "Z"
    _l(mt, tg.outputs["Tangent"], b.inputs["Tangent"])
    b.inputs["Anisotropic"].default_value = 0.75
    rings = _n(mt, "ShaderNodeTexWave", Scale=2600.0, Distortion=0.0, Detail=0.0)
    rings.wave_type, rings.rings_direction = "RINGS", "Z"
    _l(mt, tc.outputs["Object"], rings.inputs["Vector"])
    bp = _n(mt, "ShaderNodeBump", Strength=0.018, Distance=0.00003)
    _l(mt, rings.outputs["Fac"], bp.inputs["Height"])
    _l(mt, bp.outputs["Normal"], b.inputs["Normal"])
    track = _band(mt, rad, G.PAD_R0, G.PAD_R1, 0.002)
    streak = _n(mt, "ShaderNodeTexWave", Scale=180.0, Distortion=4.0, Detail=6.0)   # transfer film: rings of slightly darker grey
    streak.wave_type, streak.rings_direction = "RINGS", "Z"
    _l(mt, tc.outputs["Object"], streak.inputs["Vector"])
    k = _n(mt, "ShaderNodeMath")
    k.operation = "MULTIPLY"
    _l(mt, track, k.inputs[0])
    _l(mt, streak.outputs["Fac"], k.inputs[1])
    col = _n(mt, "ShaderNodeMix")
    col.data_type = "RGBA"
    col.inputs[6].default_value = (0.34, 0.34, 0.35, 1)
    col.inputs[7].default_value = (0.22, 0.215, 0.215, 1)
    _l(mt, k.outputs[0], col.inputs[0])
    rr = _n(mt, "ShaderNodeMapRange")
    rr.inputs["To Min"].default_value, rr.inputs["To Max"].default_value = 0.24, 0.38
    _l(mt, rings.outputs["Fac"], rr.inputs["Value"])
    if not heat:
        _l(mt, col.outputs[2], b.inputs["Base Color"])
        _l(mt, rr.outputs["Result"], b.inputs["Roughness"])
        return mt
    hk = _n(mt, "ShaderNodeValue")
    hk.name = hk.label = "Heat K"
    hk.outputs[0].default_value = 0.0
    hs = _n(mt, "ShaderNodeValue")
    hs.name = hs.label = "Heat S"
    hs.outputs[0].default_value = 0.0
    wide = _band(mt, rad, G.PAD_R0 - 0.004, G.PAD_R1 + 0.002, 0.012)       # the whole track, fading in and out
    mid = _band(mt, rad, G.PAD_R0 + 0.008, G.PAD_R1 - 0.008, 0.012)        # hottest in its middle
    m1 = _n(mt, "ShaderNodeMath")
    m1.operation = "MULTIPLY"
    m1.inputs[1].default_value = 0.35
    _l(mt, wide, m1.inputs[0])
    prof = _n(mt, "ShaderNodeMath")
    prof.operation = "MULTIPLY_ADD"
    prof.inputs[1].default_value = 0.65
    _l(mt, mid, prof.inputs[0])
    _l(mt, m1.outputs[0], prof.inputs[2])
    blot = _n(mt, "ShaderNodeTexNoise", Scale=28.0, Detail=3.0, Roughness=0.5)  # hot spots (object space: they turn with the disc)
    _l(mt, tc.outputs["Object"], blot.inputs["Vector"])
    br = _n(mt, "ShaderNodeMapRange")
    br.inputs["From Min"].default_value, br.inputs["From Max"].default_value = 0.35, 0.65
    br.inputs["To Min"].default_value, br.inputs["To Max"].default_value = 0.75, 1.2
    _l(mt, blot.outputs["Fac"], br.inputs["Value"])
    hot = _n(mt, "ShaderNodeTexWave", Scale=24.0, Distortion=4.0, Detail=2.0)   # uneven hot rings where the pads bear hardest
    hot.wave_type, hot.rings_direction = "RINGS", "Z"
    _l(mt, tc.outputs["Object"], hot.inputs["Vector"])
    hr = _n(mt, "ShaderNodeMapRange")
    hr.inputs["To Min"].default_value, hr.inputs["To Max"].default_value = 0.88, 1.1
    _l(mt, hot.outputs["Fac"], hr.inputs["Value"])
    l1 = _n(mt, "ShaderNodeMath")
    l1.operation = "MULTIPLY"
    _l(mt, prof.outputs[0], l1.inputs[0])
    _l(mt, br.outputs["Result"], l1.inputs[1])
    loc = _n(mt, "ShaderNodeMath")                                       # how hot this spot is against the track's mean (0..~1.4)
    loc.operation = "MULTIPLY"
    _l(mt, l1.outputs[0], loc.inputs[0])
    _l(mt, hr.outputs["Result"], loc.inputs[1])
    ramp = _n(mt, "ShaderNodeValToRGB")                                  # dull cherry red -> red-orange -> orange (no blue: the tone
    el = ramp.color_ramp.elements                                       # curve would take a blue-tinged red toward pink)
    el[0].position, el[0].color = 0.0, (0.42, 0.04, 0.0, 1)
    el[1].position, el[1].color = 1.0, (1.0, 0.30, 0.0, 1)
    for pos, c in ((0.35, (0.75, 0.09, 0.0, 1)), (0.7, (0.95, 0.18, 0.0, 1))):
        e = el.new(pos)
        e.color = c
    cf = _n(mt, "ShaderNodeMapRange")                                    # the hotter spots run ahead in colour, the track's edges lag
    cf.inputs["From Min"].default_value, cf.inputs["From Max"].default_value = 0.0, 1.2
    cf.inputs["To Min"].default_value, cf.inputs["To Max"].default_value = 0.35, 1.0
    _l(mt, loc.outputs[0], cf.inputs["Value"])
    fac = _n(mt, "ShaderNodeMath")
    fac.operation = "MULTIPLY"
    _l(mt, hk.outputs[0], fac.inputs[0])
    _l(mt, cf.outputs["Result"], fac.inputs[1])
    _l(mt, fac.outputs[0], ramp.inputs["Fac"])
    _l(mt, ramp.outputs["Color"], b.inputs["Emission Color"])
    pw = _n(mt, "ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 1.6
    _l(mt, loc.outputs[0], pw.inputs[0])
    g2 = _n(mt, "ShaderNodeMath")
    g2.operation = "MULTIPLY"
    _l(mt, hs.outputs[0], g2.inputs[0])
    _l(mt, pw.outputs[0], g2.inputs[1])
    _l(mt, g2.outputs[0], b.inputs["Emission Strength"])
    dk0 = _n(mt, "ShaderNodeMath")                                        # how far the hot iron has darkened
    dk0.operation = "MULTIPLY"
    dk0.use_clamp = True
    dk0.inputs[1].default_value = 2.2
    _l(mt, hk.outputs[0], dk0.inputs[0])
    dk = _n(mt, "ShaderNodeMath")
    dk.operation = "MULTIPLY"
    _l(mt, dk0.outputs[0], dk.inputs[0])
    _l(mt, wide, dk.inputs[1])
    dark = _n(mt, "ShaderNodeMix")
    dark.data_type = "RGBA"
    dark.inputs[7].default_value = (0.055, 0.05, 0.05, 1)
    _l(mt, dk.outputs[0], dark.inputs[0])
    _l(mt, col.outputs[2], dark.inputs[6])
    _l(mt, dark.outputs[2], b.inputs["Base Color"])
    rh = _n(mt, "ShaderNodeMix")
    rh.data_type = "FLOAT"
    rh.inputs[3].default_value = 0.55
    _l(mt, dk.outputs[0], rh.inputs[0])
    _l(mt, rr.outputs["Result"], rh.inputs[2])
    _l(mt, rh.outputs[0], b.inputs["Roughness"])
    return mt


def cast_iron(name, base=(0.13, 0.127, 0.123), rust=0.35, rust_col=(0.10, 0.052, 0.03), heat_from=None):
    """Raw sand-cast iron: a grainy dark grey surface with a soft brown bloom of surface rust in places (never a full cover)."""
    mt = R.pbr(name, base, 0.62, 0.8)
    b = R.bsdf(mt)
    rad, tc = _radius(mt)
    grain = _n(mt, "ShaderNodeTexNoise", Scale=5200.0, Detail=6.0, Roughness=0.7)
    _l(mt, tc.outputs["Object"], grain.inputs["Vector"])
    bp = _n(mt, "ShaderNodeBump", Strength=0.35, Distance=0.00012)
    _l(mt, grain.outputs["Fac"], bp.inputs["Height"])
    _l(mt, bp.outputs["Normal"], b.inputs["Normal"])
    patch = _n(mt, "ShaderNodeTexNoise", Scale=150.0, Detail=10.0, Roughness=0.6)
    _l(mt, tc.outputs["Object"], patch.inputs["Vector"])
    mr = _n(mt, "ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.66 - 0.3 * rust, 0.84 - 0.3 * rust
    mr.inputs["To Max"].default_value = 0.35 + 0.6 * rust
    _l(mt, patch.outputs["Fac"], mr.inputs["Value"])
    col = _n(mt, "ShaderNodeMix")
    col.data_type = "RGBA"
    col.inputs[6].default_value = (*base, 1)
    col.inputs[7].default_value = (*rust_col, 1)
    _l(mt, mr.outputs["Result"], col.inputs[0])
    _l(mt, col.outputs[2], b.inputs["Base Color"])
    met = _n(mt, "ShaderNodeMapRange")
    met.inputs["To Min"].default_value, met.inputs["To Max"].default_value = 0.8, 0.1
    _l(mt, mr.outputs["Result"], met.inputs["Value"])
    _l(mt, met.outputs["Result"], b.inputs["Metallic"])
    ro = _n(mt, "ShaderNodeMapRange")
    ro.inputs["To Min"].default_value, ro.inputs["To Max"].default_value = 0.58, 0.85
    _l(mt, mr.outputs["Result"], ro.inputs["Value"])
    _l(mt, ro.outputs["Result"], b.inputs["Roughness"])
    return mt


def coated(name, colour, rough=0.42, metal=0.55, flake=True):
    mt = R.pbr(name, colour, rough, metal)
    if flake:
        b = R.bsdf(mt)
        co = R._obj_coords(mt)
        fl = _n(mt, "ShaderNodeTexVoronoi", Scale=9000.0)
        _l(mt, co, fl.inputs["Vector"])
        bp = _n(mt, "ShaderNodeBump", Strength=0.12, Distance=0.00003)
        _l(mt, fl.outputs["Distance"], bp.inputs["Height"])
        _l(mt, bp.outputs["Normal"], b.inputs["Normal"])
    R.micro(mt, scale=900.0, bump=0.0, rough_var=0.25, smudge=0.35)
    return mt


def painted_casting(name, colour, rough=0.4, coat=0.3):
    """Paint over a sand-cast surface (the grain shows through), a little road dust."""
    mt = R.pbr(name, colour, rough, 0.0, coat_weight=coat, coat_roughness=0.12)
    b = R.bsdf(mt)
    co = R._obj_coords(mt)
    grain = _n(mt, "ShaderNodeTexNoise", Scale=3600.0, Detail=5.0, Roughness=0.6)
    _l(mt, co, grain.inputs["Vector"])
    bp = _n(mt, "ShaderNodeBump", Strength=0.22, Distance=0.0001)
    _l(mt, grain.outputs["Fac"], bp.inputs["Height"])
    _l(mt, bp.outputs["Normal"], b.inputs["Normal"])
    dust = _n(mt, "ShaderNodeTexNoise", Scale=40.0, Detail=6.0)
    _l(mt, co, dust.inputs["Vector"])
    mr = _n(mt, "ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.55, 0.75
    mr.inputs["To Max"].default_value = 0.45
    _l(mt, dust.outputs["Fac"], mr.inputs["Value"])
    col = _n(mt, "ShaderNodeMix")
    col.data_type = "RGBA"
    col.inputs[6].default_value = (*colour, 1)
    col.inputs[7].default_value = (0.16, 0.14, 0.12, 1)
    _l(mt, mr.outputs["Result"], col.inputs[0])
    _l(mt, col.outputs[2], b.inputs["Base Color"])
    return mt


def emitter(name, colour, strength=6.0, attr=None):
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    nt = mt.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = strength
    em.inputs["Color"].default_value = (*colour, 1)
    if attr:
        at = nt.nodes.new("ShaderNodeAttribute")
        at.attribute_name = attr
        nt.links.new(at.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    return mt


def materials() -> dict:
    M = {}
    M["friction"] = friction_iron("Disc friction face")
    M["friction_cold"] = friction_iron("Disc friction face (bench)", heat=False)
    M["friction_rear"] = friction_iron("Rear disc friction face")
    M["cast"] = cast_iron("Disc cast iron")
    M["hat"] = coated("Disc hat coating", (0.075, 0.077, 0.082))
    # cut faces show what each part is made of, as on a sectioned display part: machined grey iron, the pads' dark compound, bright
    # steel for the backing plates, the shims and the piston
    M["cut"] = R.pbr("Section face iron", (0.24, 0.24, 0.245), 0.42, 0.55)
    R.micro(M["cut"], scale=2400.0, bump=0.04, rough_var=0.25, smudge=0.15)
    M["cut_pad"] = R.pbr("Section face pad", (0.06, 0.055, 0.05), 0.9, 0.0)
    R.micro(M["cut_pad"], scale=3500.0, bump=0.6, rough_var=0.1, smudge=0.1)
    M["cut_steel"] = R.pbr("Section face steel", (0.5, 0.5, 0.52), 0.26, 1.0)
    R.micro(M["cut_steel"], scale=3000.0, bump=0.02, rough_var=0.2, smudge=0.1)
    M["caliper"] = painted_casting("Caliper black paint", (0.022, 0.022, 0.024), 0.42, 0.25)
    M["caliper_red"] = painted_casting("Caliper red paint", (0.42, 0.012, 0.01), 0.3, 1.0)
    M["bracket"] = cast_iron("Bracket cast iron", (0.17, 0.17, 0.175), rust=0.25, rust_col=(0.12, 0.065, 0.04))
    M["pad_fm"] = R.pbr("Pad friction material", (0.075, 0.068, 0.062), 0.88, 0.0)
    R.micro(M["pad_fm"], scale=3000.0, bump=0.5, rough_var=0.1, smudge=0.2)
    M["pad_bp"] = coated("Pad backing plate", (0.018, 0.018, 0.02), 0.5, 0.2, flake=False)
    M["shim"] = R.pbr("Pad shim", (0.6, 0.6, 0.62), 0.3, 1.0)
    M["chrome"] = R.pbr("Piston chrome", (0.9, 0.9, 0.92), 0.06, 1.0)
    M["rubber"] = R.pbr("Rubber", (0.012, 0.012, 0.013), 0.55, 0.0, sheen_weight=0.2)
    R.micro(M["rubber"], scale=1500.0, bump=0.05, rough_var=0.15, smudge=0.3)
    M["hub"] = R.pbr("Hub steel", (0.27, 0.275, 0.28), 0.4, 1.0)
    R.micro(M["hub"], scale=1200.0, bump=0.03, rough_var=0.3, smudge=0.5)
    M["zinc"] = R.pbr("Zinc plated steel", (0.5, 0.505, 0.52), 0.34, 1.0)
    R.micro(M["zinc"], scale=1600.0, bump=0.02, rough_var=0.3, smudge=0.4)
    M["knuckle"] = cast_iron("Knuckle casting", (0.075, 0.075, 0.078), rust=0.15, rust_col=(0.065, 0.04, 0.026))
    M["shield"] = painted_casting("Dust shield paint", (0.02, 0.02, 0.022), 0.5, 0.0)
    M["car"] = R.car_paint("Car paint", (0.012, 0.035, 0.11))       # deep blue metallic
    M["liner"] = R.pbr("Wheel arch liner", (0.018, 0.018, 0.019), 0.78, 0.0)
    R.micro(M["liner"], scale=700.0, bump=0.3, rough_var=0.1, smudge=0.3)
    M["damper"] = R.pbr("Damper paint", (0.02, 0.02, 0.021), 0.35, 0.0, coat_weight=0.4, coat_roughness=0.2)
    M["spring"] = R.pbr("Spring powder coat", (0.03, 0.03, 0.032), 0.42, 0.0)
    M["bench"] = R.textured("Bench plywood", "plywood", 1.2, tint=(0.95, 0.92, 0.88), rough_mul=1.0, bump=0.25)
    M["bench_frame"] = painted_casting("Bench frame paint", (0.05, 0.07, 0.09), 0.45, 0.2)
    M["air"] = emitter("Air streak", (0.3, 0.85, 1.0), 10.0, attr="air_col")
    M["arrow"] = emitter("Spin arrow", (0.45, 0.9, 1.0), 6.0)
    M["mirror"] = emitter("Mirror line", (0.9, 0.97, 1.0), 9.0)
    M["backdrop"] = R.pbr("Studio backdrop", (0.11, 0.115, 0.12), 0.85, 0.0)
    return M


# ---------------------------------------------------------------- the discs

def _seg(prof_pts):
    """[(r, z, mat_of_the_edge_starting_here)] -> (profile, seg_mat)."""
    return [(r, z) for r, z, _ in prof_pts], [m for _, _, m in prof_pts]


def _plate_in(d):
    c = G.CHAMFER
    t = d.t_in
    F, C = 0, 1                                                      # material slots: friction, cast
    return _seg([(d.r_in + c, 0.0, F), (d.r_out - c, 0.0, F), (d.r_out, c, C), (d.r_out, t - 0.0004, C), (d.r_out - 0.0004, t, C),
                 (d.r_in + c, t, C), (d.r_in, t - c, C), (d.r_in, c, F)])


def _plate_out(d, ri=None):
    """The outboard plate; ri: its inner edge (default: inside the hat's wall, one casting with it; the window's lid starts 0.4 mm
    outside the wall so it can lift off past it)."""
    c = G.CHAMFER
    T, z1 = d.thick, d.z_vent1
    g0, g1 = d.hat_r_out + 0.0008, d.hat_r_out + 0.0042
    ri = d.hat_r_in + 0.002 if ri is None else ri
    F, C, H = 0, 1, 2
    return _seg([(ri, z1, C), (d.r_out - 0.0004, z1, C), (d.r_out, z1 + 0.0004, C), (d.r_out, T - c, F), (d.r_out - c, T, F),
                 (g1, T, C), (g1 - 0.0004, T - 0.0012, C), (g0 + 0.0004, T - 0.0012, C), (g0, T, H), (ri, T, C)])


def _solid_ring(d):
    c = G.CHAMFER
    t = d.t_in
    g0, g1 = d.hat_r_out + 0.0008, d.hat_r_out + 0.0042
    ri = d.hat_r_in + 0.002
    F, C, H = 0, 1, 2
    return _seg([(ri, 0.0, F), (d.r_out - c, 0.0, F), (d.r_out, c, C), (d.r_out, t - c, F), (d.r_out - c, t, F),
                 (g1, t, C), (g1 - 0.0004, t - 0.0012, C), (g0 + 0.0004, t - 0.0012, C), (g0, t, H), (ri, t, C)])


def _hat(d):
    z1 = (d.z_vent1 if not d.solid else d.t_in - 0.002)
    H = 2
    return _seg([(d.hat_r_out, z1, H), (d.hat_r_out, d.hat_top - 0.002, H), (d.hat_r_out - 0.002, d.hat_top, H),
                 (d.bore + 0.0012, d.hat_top, H), (d.bore, d.hat_top - 0.0012, H), (d.bore, d.hat_top - d.hat_t, H),
                 (d.hat_r_in + 0.003, d.hat_top - d.hat_t, H), (d.hat_r_in, d.hat_top - d.hat_t - 0.003, H), (d.hat_r_in, z1, H)])


def _complement(win):
    """Angle range that keeps everything but the window (a0, a1)."""
    return win[1], win[0] + 2 * math.pi


def _in_range(a, rng):
    a0, a1 = rng
    return (a - a0) % (2 * math.pi) <= (a1 - a0) % (2 * math.pi) + 1e-12


def disc(name, d: G.Disc, M, parent, part="disc", wedge=None, window=None, friction=None, n=192, fixed=None):
    """The disc's pieces under `parent` (the disc frame). wedge=(a0, a1): everything between those angles taken out (sections show
    bright); window=(a0, a1): only the outboard plate opened there, so the vanes and channels show from outside. A windowed disc's
    outboard plate (smooth all round, so it looks the same turned or not) hangs on `fixed`, so the window stays where the camera looks
    while the vanes, the inboard plate and the hat turn under it; every vane's top then stops 2 EMBED under the plate, drawn as a cut
    face, and the window's own piece of plate (the lid, hidden unless a shot lifts it off) hangs on `fixed` too."""
    fr = friction or M["friction"]
    mats = [fr, M["cast"], M["hat"], M["cut"]]
    objs = []
    keep = _complement(wedge) if wedge else (0.0, 2 * math.pi)
    if d.solid:
        prof, sm = _solid_ring(d)
        objs.append(lathe(f"{name} ring", prof, mats, sm, n, *keep, cap_mat=3, parent=parent, part=part))
    else:
        prof, sm = _plate_in(d)
        objs.append(lathe(f"{name} inboard plate", prof, mats, sm, n, *keep, cap_mat=3, parent=parent, part=part))
        okeep = keep
        prof, sm = _plate_out(d)
        if window:
            okeep = _complement(window)
            lp, lm = _plate_out(d, ri=d.hat_r_out + 0.0004)
            inset = 0.0006                                               # 50-90 um short of the plate's cut faces at either side
            lid = lathe(f"{name} lid", lp, mats, lm, n, window[0] + inset, window[1] - inset, cap_mat=3, parent=fixed or parent,
                        part="lid")
            lid.hide_render = True
            objs.append(lid)
        objs.append(lathe(f"{name} outboard plate", prof, mats, sm, n, *okeep, cap_mat=3, parent=(fixed if window else None) or parent,
                          part=part))
        z0, z1 = G.vane_z(d)
        for i in range(d.vanes):
            a = G.vane_angle(d, i)
            if wedge and _in_range(a, wedge):
                continue
            opened = window is not None
            objs.append(prism(f"{name} vane {i:02d}", G.vane_outline(d, i), z0, z1 + (0.0 if not opened else -2 * G.EMBED), mats,
                              side_mat=1, top_mat=3 if opened else 1, bottom_mat=1, parent=parent, part=part))
    prof, sm = _hat(d)
    hat = lathe(f"{name} hat", prof, mats, sm, n, *keep, cap_mat=3, parent=parent, part=part)
    holes = [(G.PCD * math.cos(2 * math.pi * k / G.STUDS + math.pi / G.STUDS), G.PCD * math.sin(2 * math.pi * k / G.STUDS + math.pi / G.STUDS),
              G.BOLT_HOLE, d.hat_top - d.hat_t - 0.002, d.hat_top + 0.002) for k in range(G.STUDS)]
    holes += [(0.0455 * math.cos(a), 0.0455 * math.sin(a), 0.0034, d.hat_top - d.hat_t - 0.002, d.hat_top + 0.002)
              for a in (0.0, math.pi)]                                   # the two retaining-screw holes
    if wedge:
        holes = [h for h in holes if not _in_range(math.atan2(h[1], h[0]), wedge)]
    cut_holes(hat, holes, M["cast"])
    objs.append(hat)
    return objs


def stud_angle(k: int) -> float:
    return 2 * math.pi * k / G.STUDS + math.pi / G.STUDS


# ---------------------------------------------------------------- hub, caliper, pads, bracket, knuckle

def hub(name, d, M, parent, part="hub"):
    objs = []
    z0, z1 = G.hub_flange_z(d)
    objs.append(lathe(f"{name} flange", [(G.HUB_BODY_R - 0.002, z0), (G.HUB_FLANGE_R - 0.002, z0), (G.HUB_FLANGE_R, z0 + 0.002),
                                         (G.HUB_FLANGE_R, z1 - 0.001), (G.HUB_FLANGE_R - 0.001, z1), (G.PILOT_R0, z1),
                                         (G.PILOT_R0, z0 + 0.004)], [M["hub"]], parent=parent, part=part, n=128))
    objs.append(lathe(f"{name} pilot", [(G.PILOT_R0, z1 - 0.002), (G.PILOT_R1, z1 - 0.002), (G.PILOT_R1, d.hat_top + 0.0075),
                                        (G.PILOT_R1 - 0.001, d.hat_top + 0.0085), (G.PILOT_R0, d.hat_top + 0.0085)],
                      [M["hub"]], parent=parent, part=part, n=128))
    objs.append(lathe(f"{name} body", [(0.0006, -0.050), (G.HUB_BODY_R, -0.050), (G.HUB_BODY_R, z0 + 0.001), (0.0006, z0 + 0.001)],
                      [M["hub"]], parent=parent, part=part, n=96))
    for k in range(G.STUDS):
        a = stud_angle(k)
        x, y = G.PCD * math.cos(a), G.PCD * math.sin(a)
        objs.append(lathe(f"{name} stud {k}", [(0.0006, z0 - 0.0045), (0.0085, z0 - 0.0045), (0.0085, z0 - 0.0005), (G.STUD_R, z0),
                                               (G.STUD_R, d.hat_top + 0.031), (G.STUD_R - 0.0012, d.hat_top + 0.0335),
                                               (0.0006, d.hat_top + 0.0335)],
                          [M["zinc"]], parent=parent, part=part, n=32, centre=(x, y)))
    nut = [(0.0006, d.hat_top - 0.0005), (0.0185, d.hat_top - 0.0005), (0.0185, d.hat_top + 0.015), (0.0165, d.hat_top + 0.017),
           (0.0006, d.hat_top + 0.017)]
    objs.append(lathe(f"{name} axle nut", nut, [M["zinc"]], parent=parent, part=part, n=6, a0=math.pi / 6, a1=math.pi / 6 + 2 * math.pi,
                      sharp=20.0))
    return objs


def _piston_axis():
    return (G.PISTON_RC * math.cos(G.PHI_C), G.PISTON_RC * math.sin(G.PHI_C))


def caliper(name, d, M, paint, parents, half=False):
    """The floating caliper. parents: {"body", "piston", "pad_in", "pad_out"} empties (the renderer moves them along z). half: only
    the half below the caliper's middle plane (y >= 0 in the disc frame), its cut faces showing what each part is made of."""
    pc = _piston_axis()
    objs = {"body": [], "piston": [], "pad_in": [], "pad_out": []}
    pb, pp = parents["body"], parents["piston"]
    mats_b = [paint, M["cut"]]
    pa = (0.0, math.pi) if half else (0.0, 2 * math.pi)                  # about the piston's axis
    da = (lambda w: (G.PHI_C - w, G.PHI_C)) if half else (lambda w: (G.PHI_C - w, G.PHI_C + w))
    objs["body"].append(lathe(f"{name} housing", G.housing_profile(d), mats_b, None, 96, *pa, cap_mat=1, parent=pb, part="caliper",
                              centre=pc))
    objs["body"].append(lathe(f"{name} bridge", G.bridge_profile(d), mats_b, None, 160, *da(G.BRIDGE_A), cap_mat=1, parent=pb,
                              part="caliper"))
    for sgn in (-1, 1):
        a0, a1 = G.PHI_C + sgn * G.FINGER_A0, G.PHI_C + sgn * G.FINGER_A1
        lo, hi = min(a0, a1), max(a0, a1)
        if half and sgn > 0:
            continue
        objs["body"].append(lathe(f"{name} finger {sgn:+d}", G.finger_profile(d), mats_b, None, 160, lo, hi, cap_mat=0, parent=pb,
                                  part="caliper"))
        if half and sgn > 0:
            continue
        a0, a1 = G.PHI_C + sgn * 0.19, G.PHI_C + sgn * (G.PIN_A + 0.03)
        lo, hi = min(a0, a1), max(a0, a1)
        objs["body"].append(lathe(f"{name} ear {sgn:+d}", G.ear_profile(d), mats_b, None, 160, lo, hi, cap_mat=0, parent=pb,
                                  part="caliper"))
        pa_ = G.PHI_C + sgn * G.PIN_A
        pcx, pcy = G.PIN_RC * math.cos(pa_), G.PIN_RC * math.sin(pa_)
        p0, p1 = G.pin_z()
        objs["body"].append(lathe(f"{name} slide pin {sgn:+d}", [(0.0006, p0), (G.PIN_R, p0), (G.PIN_R, p1 - 0.0008), (G.PIN_R - 0.0008, p1),
                                                                  (0.0006, p1)], [M["zinc"]], parent=pb, part="caliper", n=32,
                                  centre=(pcx, pcy)))
        objs["body"].append(lathe(f"{name} pin bolt {sgn:+d}", [(0.0006, G.EAR_Z[0] - 0.0062), (0.0085, G.EAR_Z[0] - 0.0062),
                                                                (0.0085, G.EAR_Z[0] - 0.00006), (0.0006, G.EAR_Z[0] - 0.00006)],
                                  [M["zinc"]], parent=pb, part="caliper", n=6, centre=(pcx, pcy), sharp=20.0))
    # bleed screw and its cap, on the housing's top (toward the car's top: -y in the disc frame)
    if not half:
        bx, by = pc[0], pc[1] - (G.HOUSING_R - 0.004)
        zb = 0.5 * (G.HOUSING_BACK + G.housing_front(d))
        bleed = tube(f"{name} bleed screw", [(bx, by + 0.004, zb), (bx, by - 0.012, zb)], 0.0042, [M["zinc"]], parent=pb, part="caliper")
        objs["body"].append(bleed)
        objs["body"].append(tube(f"{name} bleed cap", [(bx, by - 0.012, zb), (bx, by - 0.019, zb)], 0.0048, [M["rubber"]], parent=pb,
                                 part="caliper"))
    if not half:
        pts = hose_path()
        objs["body"].append(tube(f"{name} hose", pts, 0.0052, [M["rubber"]], parent=pb, part="caliper", sides=16))
        objs["body"].append(lathe(f"{name} banjo", [(0.0006, G.HOUSING_BACK - 0.0001), (0.009, G.HOUSING_BACK - 0.0001),
                                                     (0.009, G.HOUSING_BACK - 0.012), (0.0006, G.HOUSING_BACK - 0.012)],
                                  [M["zinc"]], parent=pb, part="caliper", n=6, centre=(pc[0], pc[1] - 0.012), sharp=20.0))
    objs["body"].append(lathe(f"{name} boot", G.boot_profile(d), [M["rubber"], M["rubber"]], None, 64, *pa, cap_mat=1, parent=pb,
                              part="caliper", centre=pc, sharp=60.0))
    objs["piston"].append(lathe(f"{name} piston", G.piston_profile(d), [M["chrome"], M["cut_steel"]], None, 96, *pa, cap_mat=1, parent=pp,
                                part="piston", centre=pc))
    # pads: two friction blocks (a centre groove between) on a backing plate with an anti-squeal shim
    pz = G.pad_z(d, G.GAP_REL)
    for side, par in (("in", parents["pad_in"]), ("out", parents["pad_out"])):
        fz0, fz1 = pz[f"{side}_fm"]
        bz0, bz1 = pz[f"{side}_bp"]
        blocks = [(G.PHI_C - G.PAD_A, G.PHI_C - G.PAD_SLOT), (G.PHI_C + G.PAD_SLOT, G.PHI_C + G.PAD_A)]
        for j, (a0, a1) in enumerate(blocks):
            if half and a0 >= G.PHI_C:
                continue
            a1 = min(a1, G.PHI_C) if half else a1
            c = 0.0012
            fm = [(G.PAD_R0, fz0 + c), (G.PAD_R0 + c, fz0), (G.PAD_R1 - c, fz0), (G.PAD_R1, fz0 + c), (G.PAD_R1, fz1 - c), (G.PAD_R1 - c, fz1),
                  (G.PAD_R0 + c, fz1), (G.PAD_R0, fz1 - c)]
            objs[f"pad_{side}"].append(lathe(f"{name} pad {side} block {j}", fm, [M["pad_fm"], M["cut_pad"]], None, 96, a0, a1,
                                             cap_mat=0 if not (half and a1 >= G.PHI_C - 1e-9) else 1, parent=par, part=f"pad_{side}"))
        a0, a1 = (G.PHI_C - G.BP_A, G.PHI_C) if half else (G.PHI_C - G.BP_A, G.PHI_C + G.BP_A)
        bp = [(G.BP_R0, bz0), (G.BP_R1, bz0), (G.BP_R1, bz1), (G.BP_R0, bz1)]
        objs[f"pad_{side}"].append(lathe(f"{name} pad {side} backing", bp, [M["pad_bp"], M["cut_steel"]], None, 96, a0, a1,
                                         cap_mat=1 if half else 0, parent=par, part=f"pad_{side}"))
        sz = (bz0 - 0.00002, bz0 + 0.0006) if side == "in" else (bz1 - 0.0006, bz1 + 0.00002)   # proud of the plate by 20 um
        shim = [(G.BP_R0 + 0.006, sz[0]), (G.BP_R1 - 0.004, sz[0]), (G.BP_R1 - 0.004, sz[1]), (G.BP_R0 + 0.006, sz[1])]
        sa = (G.PHI_C - G.PAD_A + 0.02, G.PHI_C) if half else (G.PHI_C - G.PAD_A + 0.02, G.PHI_C + G.PAD_A - 0.02)
        objs[f"pad_{side}"].append(lathe(f"{name} pad {side} shim", shim, [M["shim"], M["cut_steel"]], None, 96, *sa,
                                         cap_mat=1 if half else 0, parent=par, part=f"pad_{side}"))
    return objs


def hose_path() -> np.ndarray:
    """The brake hose's centre line (disc frame): off the housing's back, up toward the strut."""
    pc = _piston_axis()
    hp = [(pc[0], pc[1] - 0.012, G.HOUSING_BACK + 0.004), (pc[0], pc[1] - 0.012, G.HOUSING_BACK - 0.016),
          (pc[0] + 0.006, pc[1] - 0.06, G.HOUSING_BACK - 0.03), (pc[0] + 0.02, pc[1] - 0.16, G.HOUSING_BACK - 0.045),
          (pc[0] + 0.035, pc[1] - 0.30, G.HOUSING_BACK - 0.055), (pc[0] + 0.045, pc[1] - 0.42, G.HOUSING_BACK - 0.06)]
    return _smooth_path(hp, 40)


def _smooth_path(pts, n):
    """A Catmull-Rom curve through the points (n samples)."""
    P = np.asarray(pts, float)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    segs = len(P) - 3
    for i in range(segs):
        p0, p1, p2, p3 = P[i], P[i + 1], P[i + 2], P[i + 3]
        for t in np.linspace(0, 1, max(2, n // segs), endpoint=i == segs - 1):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    return np.array(out)


def bracket(name, d, M, parent, half=False):
    objs = []
    for sgn in (-1, 1):
        if half and sgn > 0:
            continue
        a0, a1 = G.PHI_C + sgn * G.ARM_A0, G.PHI_C + sgn * G.ARM_A1
        arm = lathe(f"{name} arm {sgn:+d}", G.arm_profile(d), [M["bracket"]], None, 160, min(a0, a1), max(a0, a1), parent=parent,
                    part="bracket")
        cut_holes(arm, [G.arm_pin_hole(d, sgn)], M["bracket"])
        objs.append(arm)
        pa_ = G.PHI_C + sgn * G.PIN_A
        objs.append(lathe(f"{name} pin bore {sgn:+d}", G.pin_bore_profile(), [M["bracket"]], None, 40, parent=parent, part="bracket",
                          centre=(G.PIN_RC * math.cos(pa_), G.PIN_RC * math.sin(pa_))))
        # the rubber boot over the bore's mouth (clear of the caliper's ear)
        objs.append(lathe(f"{name} pin boot {sgn:+d}", [(G.PIN_R + 0.0006, G.BORE_Z0 - 0.0009), (0.0112, G.BORE_Z0 - 0.0009),
                                                        (0.0112, G.BORE_Z0 + 0.003), (G.PIN_R + 0.0006, G.BORE_Z0 + 0.003)],
                          [M["rubber"]], None, 40, parent=parent, part="bracket", centre=(G.PIN_RC * math.cos(pa_), G.PIN_RC * math.sin(pa_))))
    return objs


def knuckle(name, d, M, parent):
    """The knuckle's bearing housing, its arms up to the strut and down to the ball joint, the dust shield, the strut."""
    objs = [lathe(f"{name} bearing housing", [(G.BEARING_R0, G.BEARING_Z[0]), (G.BEARING_R1, G.BEARING_Z[0]),
                                              (G.BEARING_R1, G.BEARING_Z[1] - 0.003), (G.BEARING_R1 - 0.003, G.BEARING_Z[1]),
                                              (G.BEARING_R0, G.BEARING_Z[1])], [M["knuckle"]], parent=parent, part="knuckle", n=96)]
    # arms: tapered tubes from the housing's back (inboard of the shield) up to the strut clamp and down to the ball joint
    up = _smooth_path([(0.0, -0.05, -0.05), (0.004, -0.12, -0.075), (0.006, -0.20, -0.095), (0.006, -0.25, -0.105)], 24)
    objs.append(tube(f"{name} upper arm", up, 0.021, [M["knuckle"]], parent=parent, part="knuckle", sides=20))
    lo = _smooth_path([(0.0, 0.05, -0.05), (0.004, 0.10, -0.06), (0.006, 0.15, -0.065)], 16)
    objs.append(tube(f"{name} lower arm", lo, 0.019, [M["knuckle"]], parent=parent, part="knuckle", sides=20))
    st = _smooth_path([(0.05, 0.0, -0.055), (0.11, 0.015, -0.06), (0.16, 0.03, -0.07)], 16)
    objs.append(tube(f"{name} steering arm", st, 0.014, [M["knuckle"]], parent=parent, part="knuckle", sides=16))
    objs.append(R.ball(f"{name} ball joint", 0.024, (0.006, 0.165, -0.065), M["knuckle"], parent=parent))
    objs[-1]["part"] = "knuckle"
    # the strut: clamp, damper, spring seat, coil spring
    ax0, ax1 = Vector((0.006, -0.25, -0.105)), Vector((0.01, -0.95, -0.17))
    axis = (ax1 - ax0).normalized()
    objs.append(tube(f"{name} strut clamp", [ax0 - axis * 0.03, ax0 + axis * 0.07], 0.036, [M["knuckle"]], parent=parent,
                     part="knuckle", sides=24))
    objs.append(tube(f"{name} damper", [ax0 + axis * 0.06, ax0 + axis * 0.42], 0.026, [M["damper"]], parent=parent, part="knuckle",
                     sides=28))
    objs.append(tube(f"{name} piston rod", [ax0 + axis * 0.41, ax1], 0.011, [M["chrome"]], parent=parent, part="knuckle", sides=20))
    seat = ax0 + axis * 0.30
    objs.append(tube(f"{name} spring seat", [seat - axis * 0.004, seat + axis * 0.004], 0.085, [M["damper"]], parent=parent,
                     part="knuckle", sides=40))
    u = axis.orthogonal().normalized()
    v = axis.cross(u)
    pts = []
    for k in range(int(5.5 * 40) + 1):
        a = 2 * math.pi * k / 40
        s = 0.012 + k / 40 * 0.085
        p = seat + axis * s + (u * math.cos(a) + v * math.sin(a)) * 0.072
        pts.append(tuple(p))
    objs.append(tube(f"{name} coil spring", pts, 0.0065, [M["spring"]], parent=parent, part="knuckle", sides=14, cap=True))
    # the strut tower the damper rises into (the body's, dark; open below, closed at the top), so the slots in the wheel house's
    # top show its inside, not the workshop's ceiling
    tw = tube(f"{name} strut tower", [ax0 + axis * 0.20, ax0 + axis * 0.86], 0.095, [M["liner"]], parent=parent, part="body",
              sides=40, cap=False)
    sol = tw.modifiers.new("thick", "SOLIDIFY")
    sol.thickness, sol.offset = 0.002, 1.0
    objs.append(tw)
    top = ax0 + axis * 0.86                                              # past the spring's last coil (s = 0.79)
    objs.append(tube(f"{name} strut tower top", [top, top + axis * 0.004], 0.097, [M["liner"]], parent=parent, part="body", sides=40))
    # the dust shield, open where the caliper and bracket sit
    objs.append(lathe(f"{name} dust shield", G.shield_profile(), [M["shield"]], None, 192, G.PHI_C + G.SHIELD_NOTCH,
                      G.PHI_C - G.SHIELD_NOTCH + 2 * math.pi, cap_mat=0, parent=parent, part="knuckle"))
    return objs


def arch(name, M, parent):
    """The wing round the wheel arch and the black liner inside it. Disc frame: up is -y, outboard +z; theta is measured from straight
    down, round over the top; the opening's bottom is the sill. The wing's edge rolls over (a 6 mm radius) into a flange that turns in
    toward the car, the way a pressed steel wing does; the panel crowns a little and curves in toward the front and back."""
    objs = []
    cy = -0.02                                                          # the arch's centre, a little above the hub
    R0, zf, sill = 0.365, 0.165, 0.30
    edge = [(0.008, -0.035), (0.008, -0.022), (0.0083, -0.010), (0.0092, 0.0), (0.0115, 0.0085), (0.0155, 0.0145), (0.0205, 0.0182),
            (0.026, 0.0198)]                                            # (dr, dz) from (R0, zf): flange, then the roll
    panel = [0.034 + 0.62 * (j / 14) ** 1.35 for j in range(15)]
    th = np.linspace(math.radians(40), math.radians(320), 161)
    V, F = [], []
    for t in th:
        dx, dy = math.sin(t), math.cos(t)
        ring = []
        for dr, dz in edge:
            rr = R0 + dr
            ring.append((rr * dx, min(sill, cy + rr * dy), zf + dz))
        for dr in panel:
            rr = R0 + dr
            x, y = rr * dx, min(sill, cy + rr * dy)
            crown = 0.0198 + 0.006 * (1.0 - math.exp(-(dr - 0.026) / 0.05))
            z = zf + crown - 0.04 * (x / 1.0) ** 2 - 0.035 * max(0.0, (y - 0.16) / 0.14) ** 2
            ring.append((x, y, z))
        V += ring
    m = len(edge) + len(panel)
    for i in range(len(th) - 1):
        for j in range(m - 1):
            a, b = i * m + j, (i + 1) * m + j
            F.append((a, b, b + 1, a + 1))
    wing = mesh_obj(f"{name} wing", V, F, [M["car"]], parent=parent, part="body", sharp=70.0)
    sol = wing.modifiers.new("thick", "SOLIDIFY")
    sol.thickness, sol.offset = 0.0009, -1.0
    objs.append(wing)
    V, F = [], []
    nZ = 10
    th2 = np.linspace(math.radians(46), math.radians(314), 121)
    for t in th2:
        dx, dy = math.sin(t), math.cos(t)
        for j in range(nZ + 1):
            z = -0.055 + (zf - 0.014 + 0.055) * j / nZ
            rr = R0 + 0.024 + 0.010 * math.sin(math.pi * j / nZ)
            V.append((rr * dx, cy + rr * dy, z))
    for i in range(len(th2) - 1):
        for j in range(nZ):
            a, b = i * (nZ + 1) + j, (i + 1) * (nZ + 1) + j
            F.append((a, a + 1, b + 1, b))
    liner = mesh_obj(f"{name} liner", V, F, [M["liner"]], parent=parent, part="body", sharp=80.0)
    sol = liner.modifiers.new("thick", "SOLIDIFY")
    sol.thickness, sol.offset = 0.0025, 1.0
    objs.append(liner)
    # the wheel house runs on inboard (the liner, then the inner wing as a shallow dish behind the suspension), so nothing of the
    # workshop shows through the car; slots at the top where the strut (175-183 deg) and the brake hose (~192 deg) go up
    zb = -0.235
    for k_, (t0, t1) in enumerate(((46.0, 174.5), (183.5, 190.5), (193.5, 314.0))):
        V, F = [], []
        th3 = np.linspace(math.radians(t0), math.radians(t1), 61)
        nZ = 6
        for t in th3:
            dx, dy = math.sin(t), math.cos(t)
            rr = R0 + 0.024
            for j in range(nZ + 1):
                V.append((rr * dx, cy + rr * dy, zb + (-0.055 - zb) * j / nZ))
        for i in range(len(th3) - 1):
            for j in range(nZ):
                a, b = i * (nZ + 1) + j, (i + 1) * (nZ + 1) + j
                F.append((a, a + 1, b + 1, b))
        well = mesh_obj(f"{name} well {k_}", V, F, [M["liner"]], parent=parent, part="body", sharp=80.0)
        sol = well.modifiers.new("thick", "SOLIDIFY")
        sol.thickness, sol.offset = 0.0025, 1.0
        objs.append(well)
    prof = [(0.4 * j / 12, -0.30 + 0.06 * (j / 12) ** 2) for j in range(13)]
    prof = prof + [(r, z - 0.003) for r, z in prof[::-1]]
    prof = [(max(r, 0.0006), z) for r, z in prof]
    objs.append(lathe(f"{name} inner wing", prof, [M["liner"]], None, 160, parent=parent, part="body", centre=(0.0, cy), sharp=80.0))
    return objs


# ---------------------------------------------------------------- air, arrows

def air_mesh(o, dashes, radius=0.0015, sides=8):
    """Replace o's mesh with tubes along each dash [(points (k,3), colours (k,3))], colours in the "air_col" attribute."""
    me = o.data
    me.clear_geometry()
    if not dashes:
        me.update()
        return
    V, F, C = [], [], []
    for pts, cols in dashes:
        base = len(V)
        n = len(pts)
        for i in range(n):
            t = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
            t = t / (np.linalg.norm(t) + 1e-12)
            u = np.cross(t, [0.0, 0.0, 1.0]) if abs(t[2]) < 0.9 else np.cross(t, [1.0, 0.0, 0.0])
            u /= np.linalg.norm(u)
            v = np.cross(t, u)
            taper = math.sin(math.pi * (i + 0.5) / n) ** 0.5
            for k in range(sides):
                a = 2 * math.pi * k / sides
                V.append(pts[i] + radius * taper * (math.cos(a) * u + math.sin(a) * v))
                C.append(cols[i])
        for i in range(n - 1):
            for k in range(sides):
                a, b = base + i * sides + k, base + i * sides + (k + 1) % sides
                F.append((a, b, b + sides, a + sides))
    me.from_pydata([tuple(map(float, v)) for v in V], [], F)
    attr = me.color_attributes.new("air_col", "FLOAT_COLOR", "POINT")
    attr.data.foreach_set("color", np.concatenate([np.asarray(C, np.float32), np.ones((len(C), 1), np.float32)], 1).reshape(-1))
    me.shade_smooth()
    me.update()


def spin_arrow(name, M, parent, r, z, ccw: bool, part="graphic"):
    """A glowing arc (270 degrees) with an arrowhead, lying in the disc's plane above it."""
    a0, a1 = (math.radians(200), math.radians(200 + 270))
    n = 90
    pts = [(r * math.cos(a0 + (a1 - a0) * k / n), r * math.sin(a0 + (a1 - a0) * k / n), z) for k in range(n + 1)]
    if not ccw:
        pts = [(-x, y, zz) for x, y, zz in pts]                          # the mirror image across the bench's middle
    o = tube(f"{name} arc", pts, 0.0032, [M["arrow"]], parent=parent, part=part, sides=10)
    p1, p0 = np.array(pts[-1]), np.array(pts[-4])
    t = (p1 - p0) / np.linalg.norm(p1 - p0)
    side = np.cross(t, [0, 0, 1.0])
    tip = p1 + t * 0.022
    V = [tip, p1 + side * 0.011, p1 - side * 0.011, p1 + np.array([0, 0, 0.004]), p1 - np.array([0, 0, 0.004])]
    F = [(0, 1, 3), (0, 3, 2), (0, 2, 4), (0, 4, 1), (1, 4, 2, 3)]
    h = mesh_obj(f"{name} head", V, F, [M["arrow"]], parent=parent, part=part, smooth=False)
    return [o, h]


# ---------------------------------------------------------------- lights

def lamps() -> dict:
    L = {}

    def area(name, loc, target, size, colour=(1.0, 0.97, 0.93), shape="RECTANGLE"):
        d = bpy.data.lights.new(name, "AREA")
        d.size, d.color, d.energy = size, colour, 0.0
        d.shape = shape
        if shape == "RECTANGLE":
            d.size_y = size * 0.6
        o = bpy.data.objects.new(name, d)
        bpy.context.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        L[name] = o
        return o
    c = CORNER
    area("corner_key", c + Vector((0.55, 0.95, 0.75)), c, 0.9)                 # a work lamp in front of the arch, high
    area("corner_rim", c + Vector((-0.75, 0.35, 0.55)), c + Vector((-0.1, 0.0, 0.0)), 0.5, (0.86, 0.91, 1.0))
    area("corner_back", c + Vector((-0.05, -0.20, -0.10)), c + Vector((0.0, 0.02, 0.0)), 0.25, (1.0, 0.95, 0.88))   # through the vents
    area("corner_fill", c + Vector((0.9, 0.8, -0.2)), c, 1.2)
    k = CUT
    area("cut_key", k + Vector((0.45, 0.65, 0.6)), k, 0.7)
    area("cut_rim", k + Vector((-0.6, -0.2, 0.5)), k, 0.5, (0.85, 0.9, 1.0))
    area("cut_fill", k + Vector((0.6, 0.4, -0.4)), k, 0.9)
    area("cut_back", k + Vector((0.15, -0.55, 0.25)), k + Vector((0.03, 0.0, 0.03)), 0.6, (1.0, 0.96, 0.9))   # the inboard side
    b = BENCH + Vector((0.0, 0.0, BENCH_Z))
    area("bench_key", b + Vector((0.5, -0.6, 0.9)), b, 1.0)
    area("bench_rim", b + Vector((-0.6, 0.7, 0.5)), b, 0.7, (0.86, 0.91, 1.0))
    area("bench_fill", b + Vector((-0.2, -1.0, 0.3)), b, 1.4)
    return L


def world(sc, rot_z=0.0, strength=1.0):
    fetch()
    w = bpy.data.worlds.new("Auto workshop")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(PH / HDRI[0]), check_existing=True)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0.0, 0.0, rot_z)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    bg = nt.nodes["Background"]
    bg.inputs["Strength"].default_value = strength
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    return bg


# ---------------------------------------------------------------- the sets

def _parts_of(objs) -> list:
    out = []
    for o in objs:
        if isinstance(o, dict):
            for v in o.values():
                out += _parts_of(v)
        elif isinstance(o, (list, tuple)):
            out += _parts_of(o)
        else:
            out.append(o)
    return out


def corner(M) -> dict:
    root = empty("Corner", mb=Matrix.Translation(CORNER) @ DISC_TO_WORLD)
    spin = empty("Corner spin", parent=root)
    discs = {"front": disc("Corner disc", G.FRONT, M, spin), "curved": disc("Corner curved disc", G.CURVED_L, M, spin)}
    hubs = hub("Corner hub", G.FRONT, M, spin)
    air = mesh_obj("Corner air", [], [], [M["air"]], parent=spin, part="air")
    par = {k: empty(f"Corner caliper {k}", parent=root) for k in ("body", "piston", "pad_in", "pad_out")}
    groups = {"whole": {"parents": par, "objs": caliper("Caliper", G.FRONT, M, M["caliper"], par)}}
    brk = bracket("Bracket", G.FRONT, M, root)
    kn = knuckle("Knuckle", G.FRONT, M, root)
    body = arch("Arch", M, root)
    arrow = spin_arrow("Corner arrow", M, root, 0.215, 0.095, True)     # seen from outside, the left wheel turns anticlockwise
    return {"root": root, "spin": spin, "discs": discs, "hub": hubs, "air": air, "caliper": groups, "bracket": brk, "knuckle": kn,
            "body": body, "arrow": arrow}


def cut(M) -> dict:
    root = empty("Cut", mb=Matrix.Translation(CUT) @ DISC_TO_WORLD)
    spin = empty("Cut spin", parent=root)
    fixed = empty("Cut fixed", parent=root)
    w = 2 * math.pi / G.FRONT.vanes
    wedge = (-9.5 * w, -0.5 * w)                                         # a quarter out (cut between vanes): the upper front quarter
    window = (math.radians(-110), math.radians(-10))
    discs = {"wedge": disc("Cut wedge disc", G.FRONT, M, spin, wedge=wedge),
             "window": disc("Cut window disc", G.FRONT, M, spin, window=window, fixed=fixed),
             "curved": disc("Cut curved disc", G.CURVED_L, M, spin, window=window, fixed=fixed),
             "full": disc("Cut full disc", G.FRONT, M, spin)}
    air = mesh_obj("Cut air", [], [], [M["air"]], parent=spin, part="air")
    rear_root = empty("Cut rear", mb=Matrix.Translation(CUT + Vector((REAR_X, 0.0, 0.0))) @ DISC_TO_WORLD)
    discs["rear"] = disc("Cut rear disc", G.SOLID, M, rear_root, part="disc_rear", friction=M["friction_rear"])
    discs["rear_wedge"] = disc("Cut rear wedge disc", G.SOLID, M, rear_root, part="disc_rear", wedge=wedge, friction=M["friction_rear"])
    back = R.rbox("Cut backdrop", (-3.0, -1.2, -3.0), (3.0, -1.19, 3.0), M["backdrop"], r=0.0)
    back.matrix_world = Matrix.Translation(CUT) @ back.matrix_world
    # the squeeze, in section: the front disc and its caliper cut through the caliper's middle (the plane y = 0 of the disc frame;
    # the half on y >= 0 kept, as caliper(half=True) keeps). The plates and the hat are smooth all round, so a fixed half of each
    # looks the same turned; the vanes are cut again every frame as the disc turns (section_vanes).
    d = G.FRONT
    sec = empty("Cut section", parent=root)
    mats = [M["friction"], M["cast"], M["hat"], M["cut"]]
    pieces = []
    for nm, (prof, sm) in (("inboard plate", _plate_in(d)), ("outboard plate", _plate_out(d)), ("hat", _hat(d))):
        pieces.append(lathe(f"Section {nm}", prof, mats, sm, 192, 0.0, math.pi, cap_mat=3, parent=sec, part="disc"))
    vanes = mesh_obj("Section vanes", [], [], mats, parent=sec, part="disc")
    par = {k: empty(f"Cut caliper {k}", parent=root) for k in ("body", "piston", "pad_in", "pad_out")}
    section = {"root": sec, "pieces": pieces, "vanes": vanes, "parents": par,
               "caliper": caliper("Section caliper", d, M, M["caliper"], par, half=True),
               "bracket": bracket("Section bracket", d, M, root, half=True)}
    return {"root": root, "spin": spin, "fixed": fixed, "discs": discs, "air": air, "wedge": wedge, "window": window, "backdrop": back,
            "rear_root": rear_root, "section": section}


def _clip_y(P):
    """The part of the closed outline P (k, 2) with y >= 0, and for each of its edges whether it runs along y = 0 (the cut)."""
    out, cut_pt = [], []
    n = len(P)
    for j in range(n):
        a, b = P[j], P[(j + 1) % n]
        ina, inb = a[1] > 1e-12, b[1] > 1e-12
        if ina:
            out.append((float(a[0]), float(a[1])))
            cut_pt.append(False)
        if ina != inb:
            t = a[1] / (a[1] - b[1])
            out.append((float(a[0] + t * (b[0] - a[0])), 0.0))
            cut_pt.append(True)
    m = len(out)
    return out, [cut_pt[j] and cut_pt[(j + 1) % m] for j in range(m)]


def section_vanes(o, d: G.Disc, spin: float) -> None:
    """Rebuild o's mesh: the vanes turned by `spin` and cut by the plane y = 0 (the half on y >= 0 kept), the cut faces bright."""
    z0, z1 = G.vane_z(d)
    ca, sa = math.cos(spin), math.sin(spin)
    V, F, FM = [], [], []
    for i in range(d.vanes):
        P = G.vane_outline(d, i)
        P = np.stack([P[:, 0] * ca - P[:, 1] * sa, P[:, 0] * sa + P[:, 1] * ca], 1)
        Q, on = _clip_y(P)
        if len(Q) < 3:
            continue
        m, base = len(Q), len(V)
        V += [(x, y, z0) for x, y in Q] + [(x, y, z1) for x, y in Q]
        for j in range(m):
            F.append((base + j, base + (j + 1) % m, base + m + (j + 1) % m, base + m + j))
            FM.append(3 if on[j] else 1)
        F.append(tuple(base + j for j in range(m))[::-1])
        FM.append(1)
        F.append(tuple(base + m + j for j in range(m)))
        FM.append(1)
    me = o.data
    me.clear_geometry()
    if V:
        me.from_pydata(V, [], F)
        me.polygons.foreach_set("material_index", np.asarray(FM, np.int32))
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(35.0))
    me.update()


def bench(M) -> dict:
    top_z = BENCH_Z
    root = empty("Bench", mb=Matrix.Translation(BENCH))
    objs = [R.rbox("Bench top", (-0.9, -0.42, top_z - 0.036), (0.9, 0.42, top_z), M["bench"], parent=root, r=0.003)]
    for sx in (-0.82, 0.82):
        for sy in (-0.36, 0.36):
            objs.append(R.rbox(f"Bench leg {sx:+.0f} {sy:+.0f}", (sx - 0.025, sy - 0.025, 0.0), (sx + 0.025, sy + 0.025, top_z - 0.036 - 0.0001),
                               M["bench_frame"], parent=root, r=0.003))
    for o in objs:
        o["part"] = "bench"
    window = (math.radians(15), math.radians(120))
    rest = 0.00006                                                       # each disc lies on its inboard face, just off the plywood
    D = {}

    def lay(key, d, x, y, wnd, spin_sign, turn=0.0):
        e = empty(f"Bench {key}", parent=root, mb=Matrix.Translation((x, y, top_z + rest)))
        s = empty(f"Bench {key} spin", parent=e, mb=Matrix.Rotation(turn, 4, "Z"))
        fx = empty(f"Bench {key} fixed", parent=e, mb=Matrix.Rotation(turn, 4, "Z"))
        objs_ = disc(f"Bench {key} disc", d, M, s, part=f"disc_{key}", window=wnd, friction=M["friction_cold"], fixed=fx)
        air = mesh_obj(f"Bench {key} air", [], [], [M["air"]], parent=s, part="air")
        arrow = spin_arrow(f"Bench {key} arrow", M, e, 0.172, d.hat_top + 0.012, spin_sign > 0)
        D[key] = {"root": e, "spin": s, "fixed": fx, "objs": objs_, "air": air, "arrow": arrow, "disc": d, "sign": spin_sign,
                  "turn": turn}
    lay("left", G.CURVED_L, -PAIR_X, 0.02, window, +1)
    # the right disc is the left one's mirror image across the bench's middle: its own vanes mirrored across its x axis, turned half
    # a turn (so its window, in its own frame, is the mirrored window less half a turn), and it spins the other way
    lay("right", G.CURVED_R, PAIR_X, 0.02, (-window[1], -window[0]), -1, turn=math.pi)
    mirror = R.rbox("Bench mirror line", (-0.0012, -0.30, top_z + 0.0003), (0.0012, 0.34, top_z + 0.0009), M["mirror"], parent=root, r=0.0)
    mirror["part"] = "graphic"
    return {"root": root, "objs": objs, "discs": D, "mirror": mirror}


def build() -> dict:
    M = materials()
    S = {"M": M, "corner": corner(M), "cut": cut(M), "bench": bench(M), "lamps": lamps()}
    return S
