"""EP.62 scene (Blender, Cycles CPU): why truck wheels wear little orange arrows.

- The wheel end (wheel_geom): the hub with its flange and pilot nose, the outboard drum (cast iron, ribbed, rust on its edges), ten
  M22 studs with real threads past the nuts, two white steel disc wheels back to back with ten hand holes each, two rib tyres (zigzag
  grooves, shoulder notches, plain sidewalls: no text), ten two-piece flange nuts (zinc), the orange point-to-point indicators and the
  oil-bath hub cap with its window.
- The rig: a white 53 ft box trailer (wheel_set.trailer: its sliding tandem built from four wheel ends) behind a red sleeper tractor
  (tractor: hood, cab, sleeper, fairings, tanks, steps, stacks, mirrors; drive and steer wheel ends).
- The road: a four-lane divided highway through farmland at golden hour (Poly Haven's kloppenheim_06 sky, CC0), its own asphalt, lines,
  shoulders, rumble strip, grass, a fence line and tree belts; the yard: an asphalt lot with stall lines, a fence and trees.
- The section studio (far off): the joint cut through one stud's axis (wheel_sections).

Parts ("part" on each mesh; render_wheel_film.clip_check): hub, drum, stud, nut, ind, wheel_in, wheel_out, cap, axle, trailer,
tractor, road, yard, sec_*; "graphic" and "fx" are drawings and effects (sparks, dust). No text anywhere."""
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

SKY = ("kloppenheim_06_puresky_4k.exr", "https://dl.polyhaven.org/file/ph-assets/HDRIs/exr/4k/kloppenheim_06_puresky_4k.exr",
       "0afc1fb008d04094d6a4f65906ea89c5743f4168faab73aee71dd2fbd4a9eb3b")
TEX = {"asphalt_02_diff": "", "asphalt_02_nor_gl": "", "asphalt_02_rough": ""}


def fetch() -> None:
    R._get(SKY[1], R.PH / SKY[0], SKY[2])
    R.fetch()                                   # the asphalt textures come with door_real's set


def _n(mt, kind, **kw):
    """A shader node; keywords that name a property of the node (operation, use_clamp, data_type) set it, the rest set inputs."""
    n = mt.node_tree.nodes.new(kind)
    for k, v in kw.items():
        if hasattr(n, k) and k not in n.inputs:
            setattr(n, k, v)
        else:
            n.inputs[k].default_value = v
    return n


def _l(mt, a, b):
    VS._l(mt, a, b)


def obj(name, VF, mats, part, parent=None, sharp=35.0, fmat=None, weld=True):
    """A mesh object from (verts, faces); coincident vertices welded (closed lathe loops repeat their first point)."""
    V, F = VF
    o = VS.mesh_obj(name, V, F, mats, fmat=fmat, parent=parent, part=part, sharp=sharp)
    if weld:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(o.data)
        bm.free()
        o.data.shade_smooth()
        o.data.set_sharp_from_angle(angle=math.radians(sharp))
    return o


def lathe_x(name, prof, mats, part, parent=None, n=128, sharp=35.0):
    """A solid of revolution about the local x axis from an (r, u) loop (closed here if its last point is not its first)."""
    prof = list(prof)
    if tuple(prof[0]) != tuple(prof[-1]):
        prof.append(prof[0])
    return obj(name, g.revolve(prof, n=n), mats, part, parent=parent, sharp=sharp)


def empty(name, parent=None, mb=None):
    return VS.empty(name, parent=parent, mb=mb)


# ------------------------------------------------------------------------------------------------ materials

def rubber(name="Tyre rubber"):
    """Truck tyre rubber: near-black, a soft sheen, fine grain; road dust in the grooves' bottoms and on the lower sidewall."""
    mt = R.pbr(name, (0.018, 0.018, 0.019), 0.74, 0.0, Sheen_Weight=0.06, Sheen_Roughness=0.5)
    b = R.bsdf(mt)
    co = R._obj_coords(mt)
    grain = _n(mt, "ShaderNodeTexNoise", Scale=2600.0, Detail=4.0, Roughness=0.6)
    _l(mt, co, grain.inputs["Vector"])
    bp = _n(mt, "ShaderNodeBump", Strength=0.25, Distance=0.0002)
    _l(mt, grain.outputs["Fac"], bp.inputs["Height"])
    _l(mt, bp.outputs["Normal"], b.inputs["Normal"])
    dust = _n(mt, "ShaderNodeTexNoise", Scale=9.0, Detail=8.0, Roughness=0.65)
    _l(mt, co, dust.inputs["Vector"])
    mr = _n(mt, "ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.52, 0.80
    mr.inputs["To Max"].default_value = 0.30
    _l(mt, dust.outputs["Fac"], mr.inputs["Value"])
    col = _n(mt, "ShaderNodeMix")
    col.data_type = "RGBA"
    col.inputs[6].default_value = (0.018, 0.018, 0.019, 1)
    col.inputs[7].default_value = (0.075, 0.066, 0.056, 1)
    _l(mt, mr.outputs["Result"], col.inputs[0])
    _l(mt, col.outputs[2], b.inputs["Base Color"])
    return mt


def wheel_paint(name="Wheel white"):
    """A steel wheel's white paint, not new: a soft gloss, road grime blotched over it, brown dust thickest toward the rim."""
    mt = R.pbr(name, (0.70, 0.70, 0.67), 0.36, 0.0, Coat_Weight=0.25, Coat_Roughness=0.25)
    b = R.bsdf(mt)
    co = R._obj_coords(mt)
    grime = _n(mt, "ShaderNodeTexNoise", Scale=14.0, Detail=10.0, Roughness=0.62)
    _l(mt, co, grime.inputs["Vector"])
    sep = _n(mt, "ShaderNodeSeparateXYZ")
    _l(mt, co, sep.inputs[0])
    rad = _n(mt, "ShaderNodeVectorMath", operation="LENGTH")
    comb = _n(mt, "ShaderNodeCombineXYZ")
    _l(mt, sep.outputs["Y"], comb.inputs["Y"])
    _l(mt, sep.outputs["Z"], comb.inputs["Z"])
    _l(mt, comb.outputs[0], rad.inputs[0])
    rim = _n(mt, "ShaderNodeMapRange")
    rim.inputs["From Min"].default_value, rim.inputs["From Max"].default_value = 0.17, 0.29
    rim.inputs["To Min"].default_value, rim.inputs["To Max"].default_value = 0.0, 0.45
    _l(mt, rad.outputs["Value"], rim.inputs["Value"])
    g2 = _n(mt, "ShaderNodeMapRange")
    g2.inputs["From Min"].default_value, g2.inputs["From Max"].default_value = 0.42, 0.78
    g2.inputs["To Max"].default_value = 0.5
    _l(mt, grime.outputs["Fac"], g2.inputs["Value"])
    add = _n(mt, "ShaderNodeMath", operation="ADD", use_clamp=True)
    _l(mt, g2.outputs["Result"], add.inputs[0])
    _l(mt, rim.outputs["Result"], add.inputs[1])
    col = _n(mt, "ShaderNodeMix")
    col.data_type = "RGBA"
    col.inputs[6].default_value = (0.70, 0.70, 0.67, 1)
    col.inputs[7].default_value = (0.20, 0.16, 0.12, 1)
    _l(mt, add.outputs[0], col.inputs[0])
    _l(mt, col.outputs[2], b.inputs["Base Color"])
    ro = _n(mt, "ShaderNodeMapRange")
    ro.inputs["To Min"].default_value, ro.inputs["To Max"].default_value = 0.34, 0.75
    _l(mt, add.outputs[0], ro.inputs["Value"])
    _l(mt, ro.outputs["Result"], b.inputs["Roughness"])
    return mt


def materials() -> dict:
    M = {}
    M["tyre"] = rubber()
    M["wheel"] = wheel_paint()
    M["alu"] = VS.coated("Polished aluminium", (0.86, 0.86, 0.87), rough=0.12, metal=1.0, flake=False)
    M["hub"] = VS.cast_iron("Hub iron", base=(0.16, 0.155, 0.15), rust=0.25)
    M["drum"] = VS.cast_iron("Drum iron", base=(0.085, 0.082, 0.080), rust=0.35, rust_col=(0.15, 0.065, 0.028))
    M["stud"] = VS.coated("Stud steel", (0.42, 0.41, 0.40), rough=0.33, metal=1.0, flake=False)
    M["nut"] = VS.coated("Nut zinc", (0.66, 0.64, 0.56), rough=0.28, metal=1.0, flake=False)
    M["orange"] = R.pbr("Indicator orange", (1.0, 0.20, 0.012), 0.42, 0.0, Subsurface_Weight=0.15, Subsurface_Radius=(0.02, 0.006, 0.002))
    M["cap"] = VS.coated("Hub cap", (0.74, 0.74, 0.75), rough=0.30, metal=1.0, flake=False)
    M["window"] = R.pbr("Hub cap window", (0.95, 0.93, 0.88), 0.04, 0.0, Transmission_Weight=1.0, IOR=1.49)
    M["oil"] = R.pbr("Hub oil", (0.10, 0.045, 0.008), 0.08, 0.0, Coat_Weight=0.6, Coat_Roughness=0.05)
    M["plug"] = R.pbr("Fill plug", (0.03, 0.03, 0.032), 0.6, 0.0)
    M["black"] = VS.coated("Chassis black", (0.025, 0.025, 0.027), rough=0.45, metal=0.2, flake=False)
    M["fracture"] = VS.cast_iron("Fracture", base=(0.30, 0.29, 0.28), rust=0.05)
    return M


# ------------------------------------------------------------------------------------------------ the wheel end

_CACHE: dict = {}
NUT_U = g.U_FACE + 0.0005                  # the nuts' seat: 0.3 mm off the outer disc's face (2 x 0.1 mm gaps + 0.1 mm)


def _mesh_cache(key, make):
    """Meshes shared between the eighteen wheel ends (linked duplicates): built once."""
    if key not in _CACHE:
        o = make()
        o.name = f"{key} (template)"
        _CACHE[key] = o
        o.hide_render = True
        o.hide_viewport = True
        o["part"] = "template"
    return _CACHE[key].data


def _inst(name, key, make, parent, mb, part, mats=None):
    me = _mesh_cache(key, make)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.parent = parent
    o.matrix_basis = mb
    o["part"] = part
    return o


def _disc_obj(M):
    o = lathe_x("Disc", [(r, w) for r, w in g.disc_profile()], [M["wheel"]], "wheel", n=160)
    holes = []
    for k, a in enumerate(g.STUD_ANGLES):
        holes.append((g.BC_R * math.cos(a), g.BC_R * math.sin(a), 0.0135, -0.01, 0.03, 0.0135))
    for h in g.hand_holes():
        holes.append((h["r"] * math.cos(h["a"]), h["r"] * math.sin(h["a"]), h["wid"] / 2, 0.0, 0.16, h["len"] / 2, h["a"]))
    cutters = []
    for i, hdef in enumerate(holes):
        y, z, rw, u0, u1, rl = hdef[:6]
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=36, radius1=1.0, radius2=1.0, depth=1.0)
        me = bpy.data.meshes.new(f"cut {i}")
        bm.to_mesh(me)
        bm.free()
        co = bpy.data.objects.new(me.name, me)
        bpy.context.collection.objects.link(co)
        rot = Matrix.Rotation(math.pi / 2, 4, "Y")                     # the cone's axis (z) along x
        ang = hdef[6] if len(hdef) > 6 else 0.0
        co.matrix_basis = (Matrix.Translation(((u0 + u1) / 2, y, z)) @ Matrix.Rotation(ang, 4, "X") @
                           Matrix.Diagonal((u1 - u0, rl, rw, 1.0)) @ rot)
        cutters.append(co)
        md = o.modifiers.new(f"hole {i}", "BOOLEAN")
        md.operation, md.solver, md.object = "DIFFERENCE", "EXACT", co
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


def wheel(name, M, parent, flipped: bool, part: str, drive: bool = False) -> dict:
    """One steel wheel and its tyre under an empty at the wheel's disc back face (u = g.DISC in the wheel end), its x along the
    wheel's rim side (the outer wheel: +u; the inner, flipped: -u). Returns the empty, the disc-and-rim mesh and the tyre."""
    u0 = wm.DISC + (0.0001 if flipped else 0.0002)                    # 0.1 mm between the stacked faces (they are clamped, not one)
    root = empty(name, parent=parent, mb=Matrix.Translation((u0, 0.0, 0.0)) @ (Matrix.Rotation(math.pi, 4, "Z") if flipped else Matrix.Identity(4)))
    disc = _inst(f"{name} disc", "disc", lambda: _disc_obj(M), root, Matrix.Identity(4), part)
    rim = _inst(f"{name} rim", "rim", lambda: lathe_x("Rim", g.rim_profile(), [M["wheel"]], "wheel", n=160), root,
                Matrix.Translation((g.OFFSET, 0.0, 0.0)), part)
    if drive:
        tyre = _inst(f"{name} tyre", "tyre_drive", lambda: obj("Drive tyre", g.tyre_mesh_drive(), [M["tyre"]], "wheel", sharp=50.0), root,
                     Matrix.Translation((g.OFFSET, 0.0, 0.0)), part)
    else:
        tyre = _inst(f"{name} tyre", "tyre", lambda: obj("Tyre", g.tyre_mesh(), [M["tyre"]], "wheel", sharp=50.0), root,
                     Matrix.Translation((g.OFFSET, 0.0, 0.0)), part)
    rings = _inst(f"{name} sidewall", "rings", lambda: obj("Rings", g.sidewall_rings(), [M["tyre"]], "wheel", sharp=80.0), root,
                  Matrix.Translation((g.OFFSET, 0.0, 0.0)), part)
    return {"root": root, "parts": [disc, rim, tyre, rings]}


def _stud_mesh(M, broken=False, discs=2):
    """A stud: the knurled head behind the hub flange, the shank, the threads past the nut (to the tip); a broken one ends in a
    fracture face a little past the drum. discs: the wheels it clamps (2 on a dual end, 1 on a steer end)."""
    face = discs * wm.DISC
    tip = face + g.WASHER_T + g.NUT_H + 0.0075
    if broken:
        shank = g.revolve([(0.0001, g.STUD_HEAD), (0.0125, g.STUD_HEAD), (0.0125, g.U_HUB[0]), (0.0109, g.U_HUB[0]),
                           (0.0109, 0.006), (0.0001, 0.009)], n=40)
        return obj("Stud broken", shank, [M["stud"]], "stud", sharp=40.0)
    shank = g.revolve([(0.0001, g.STUD_HEAD), (0.0125, g.STUD_HEAD), (0.0125, g.U_HUB[0]), (0.0109, g.U_HUB[0]),
                       (0.0109, face + g.WASHER_T + g.NUT_H - 0.004)], n=40)
    thr = g.thread_mesh(face + g.WASHER_T + g.NUT_H - 0.004, tip - 0.0012)
    end = g.revolve([(0.0101, tip - 0.0012), (0.0094, tip), (0.0001, tip)], n=40)
    return obj("Stud", g.merge(shank, thr, end), [M["stud"]], "stud", sharp=60.0)


def _axle_flange(M):
    """A drive axle's shaft flange in place of the trailer's oil cap: a dished disc on the hub's nose, eight nuts on it."""
    u0 = g.HUBCAP_U[0] + 0.0001
    prof = [(0.0001, u0), (0.106, u0), (0.106, u0 + 0.009), (0.098, u0 + 0.012), (0.070, u0 + 0.014), (0.056, u0 + 0.030),
            (0.040, u0 + 0.034), (0.0001, u0 + 0.034)]
    V, F = g.revolve(prof + [prof[0]], n=96)
    parts = [(V, F)]
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        nv, nf = g.nut_mesh(n_theta=24, chamfer=True)
        nv = nv * np.array([0.55, 0.55, 0.55])
        nv[:, 0] += u0 + 0.009
        nv[:, 1] += 0.086 * math.cos(a)
        nv[:, 2] += 0.086 * math.sin(a)
        parts.append((nv, nf))
    return obj("Axle flange", g.merge(*parts), [M["hub"]], "cap", sharp=40.0)


def wheel_end(name, M, parent, mb, side: int = 1, indicators=True, detail=True, kind: str = "trailer", axle_len: float = 1.0) -> dict:
    """A wheel end under an empty at the drum flange's outer face; side +1: its outboard is the parent's +x, -1: -x. kind "trailer"
    (dual wheels, the oil-bath cap), "drive" (dual wheels with lug tyres, the axle shaft's flange) or "steer" (one wheel, its dish
    out, the oil cap). Everything that turns (the hub, the drum, the studs, the wheels, the nuts, the indicators) hangs from "spin"
    (it turns about x); the axle stub stays with the root."""
    root = empty(name, parent=parent, mb=mb @ (Matrix.Rotation(math.pi, 4, "Z") if side < 0 else Matrix.Identity(4)))
    spin = empty(f"{name} spin", parent=root)
    discs = 1 if kind == "steer" else 2
    nut_u = discs * wm.DISC + 0.0005 if discs == 2 else wm.DISC + 0.0003
    out = {"root": root, "spin": spin, "studs": [], "nuts": [], "inds": [], "ptrs": [], "kind": kind, "nut_u": nut_u}
    out["hub"] = _inst(f"{name} hub", "hub", lambda: lathe_x("Hub", g.hub_profile() + [(0.0001, g.HUBCAP_U[0]), (0.0001, -0.30)],
                                                              [M["hub"]], "hub", n=128), spin, Matrix.Identity(4), "hub")
    out["drum"] = _inst(f"{name} drum", "drum", lambda: lathe_x("Drum", g.drum_profile(), [M["drum"]], "drum", n=160), spin,
                        Matrix.Identity(4), "drum")
    if kind == "drive":
        out["cap"] = _inst(f"{name} flange", "axle_flange", lambda: _axle_flange(M), spin, Matrix.Identity(4), "cap")
    else:
        out["cap"] = _inst(f"{name} cap", "cap", lambda: lathe_x("Cap", g.hubcap_profile() + [(0.040, g.HUBCAP_U[1] - 0.014),
                                                                                    (0.0001, g.HUBCAP_U[1] - 0.014),
                                                                                    (0.0001, g.HUBCAP_U[0])],
                                                                  [M["cap"]], "cap", n=96), spin, Matrix.Identity(4), "cap")
        w_u = g.HUBCAP_U[1]
        out["window"] = _inst(f"{name} window", "window", lambda: lathe_x("Window", [(0.0001, w_u + 0.0008), (0.0395, w_u + 0.0008),
                                                                                   (0.0399, w_u - 0.0004), (0.0399, w_u - 0.003),
                                                                                   (0.0001, w_u - 0.003)],
                                                                           [M["window"]], "cap", n=64), spin, Matrix.Identity(4), "cap")
        out["oil"] = _inst(f"{name} oil", "oil", lambda: lathe_x("Oil", [(0.0001, w_u - 0.0060), (0.0398, w_u - 0.0060),
                                                                          (0.0398, w_u - 0.0139), (0.0001, w_u - 0.0139)],
                                                                  [M["oil"]], "cap", n=64), spin, Matrix.Identity(4), "cap")
        out["plug"] = _inst(f"{name} plug", "plug", lambda: lathe_x("Plug", [(0.0001, w_u + 0.0009), (0.0095, w_u + 0.0009),
                                                                              (0.0095, w_u + 0.0035), (0.0080, w_u + 0.0048),
                                                                              (0.0001, w_u + 0.0048)], [M["plug"]], "cap", n=48),
                            spin, Matrix.Identity(4), "cap")
    skey = "stud" if discs == 2 else "stud1"
    for k in range(wm.STUDS):
        y, z = g.stud_xy(k)
        mb_k = Matrix.Translation((0.0, y, z))
        out["studs"].append(_inst(f"{name} stud {k}", skey, lambda: _stud_mesh(M, discs=discs), spin, mb_k, "stud"))
        out["nuts"].append(_inst(f"{name} nut {k}", "nut", lambda: obj("Nut", g.nut_mesh(), [M["nut"]], "nut", sharp=25.0), spin,
                                 Matrix.Translation((nut_u, y, z)), "nut"))
        if indicators:
            ang = g.indicator_angle(k)
            ind_mb = Matrix.Translation((nut_u, y, z)) @ Matrix.Rotation(ang, 4, "X")
            sl, pt = g.indicator_mesh()
            out["inds"].append(_inst(f"{name} indicator {k}", "ind", lambda: obj("Indicator", sl, [M["orange"]], "ind", sharp=25.0),
                                     spin, ind_mb, "ind"))
            out["ptrs"].append(_inst(f"{name} pointer {k}", "ptr", lambda: obj("Pointer", pt, [M["orange"]], "ind", sharp=25.0, weld=False),
                                     spin, ind_mb, "ind"))
    if kind == "steer":
        out["inner"] = wheel(f"{name} wheel", M, spin, True, "wheel_in")
        out["outer"] = None
    else:
        out["inner"] = wheel(f"{name} inner wheel", M, spin, True, "wheel_in", drive=kind == "drive")
        out["outer"] = wheel(f"{name} outer wheel", M, spin, False, "wheel_out", drive=kind == "drive")
    out["axle"] = None
    if axle_len > 0.30:                    # the axle beam from the hub's inboard end to axle_len in (the rig's beam ends meet mid-track)
        out["axle"] = VS.mesh_obj(f"{name} axle", *g.revolve([(0.0001, -axle_len), (0.0635, -axle_len), (0.0635, -0.3001),
                                                              (0.0001, -0.3001), (0.0001, -axle_len)], n=40),
                                  [M["black"]], parent=root, part="axle")
    return out


# ------------------------------------------------------------------------------------------------ the world

def world(sc, sun_from: Vector, sun_elev_deg: float = 11.0, strength: float = 1.0, sun_strength: float = 4.0):
    """The golden-hour sky (kloppenheim_06, pure sky) turned so its low sun stands in the horizontal direction sun_from, and a sun
    lamp from the same bearing a little higher (its light warm), so the hardware gets long but readable shadows."""
    from benchmarks.reentry_shield import film_dress as fd
    fetch()
    w = bpy.data.worlds.new("Golden hour sky")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(R.PH / SKY[0]), check_existing=True)
    lon, _lat = fd._hdri_sun(env.image)
    want = math.atan2(sun_from.y, -sun_from.x)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0.0, 0.0, lon - want)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    bg = nt.nodes["Background"]
    bg.inputs["Strength"].default_value = strength
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    d = Vector((sun_from.x, sun_from.y, 0.0)).normalized()
    el = math.radians(sun_elev_deg)
    to_sun = Vector((d.x * math.cos(el), d.y * math.cos(el), math.sin(el)))
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sc.collection.objects.link(sun)
    sun.data.energy = sun_strength
    sun.data.color = (1.0, 0.80, 0.58)
    sun.data.angle = math.radians(0.6)
    sun.rotation_mode = "QUATERNION"
    sun.rotation_quaternion = (-to_sun).to_track_quat("-Z", "Y")
    return {"rot": lon - want, "sun": sun, "to_sun": to_sun}


def render_setup(sc, samples: int):
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.02
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    sc.cycles.max_bounces = 8
    sc.cycles.blur_glossy = 0.5
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.use_persistent_data = True
