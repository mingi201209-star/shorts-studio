"""EP.54 electric door handles: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920.

Two sets in one scene, on EP.49's country highway under the afternoon sky:
- the road: the pinned CC0 sedan in dark red, parked on the shoulder (the wide shots);
- the door set (door_geom.py): the right side of a car built panel by panel (front fender, front door, the rear door, rear quarter,
  pillars, a dark glass roof, the far side, floor, wheels), with the rear door complete inside: its skin, the flush handle in its
  pocket with the microswitch behind it, the latch (fork, pawl, housing) closing on the striker pin of the C-pillar, the latch's
  release motor and worm, the wire back to the 12-volt battery in the front of the car, the cable from the release loop in the door
  pocket (and, for the fix, from the handle) to the pawl; the trim inside with the armrest, the electric open button, the window
  switch and the pocket with its rubber mat; the window, which can craze into a web of cracks; the rear seat with a child seat and a
  child in it.
  Every state from door_model.py at the frame's model time: the handle's press, the motor's spin, the pawl's lift, the fork's turn,
  the door's pop and swing. "xray" turns the door's skin (and the front fender over the battery) see-through and lights the parts;
  "mat" turns the pocket's mat see-through over the loop; the battery's charge shows as a glowing bar on its top.

No text in the scene. Each frame's record carries the projected boxes of the subject and of the part the line explains
(hook_gate.part_closeup) and the overlay's points.

  blender -b -P benchmarks/doorhandle/render_door_film.py -- --source CAR.blend --out DIR [--frames A-B | --list f,g]
          [--res-scale S] [--samples N] [--telemetry-only]"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import bmesh
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from benchmarks import hook_gate
from benchmarks.doorhandle import door_geom as g
from benchmarks.doorhandle import door_model as dm
from benchmarks.doorhandle import door_timeline as tl
from benchmarks.lf02_moon import common as c
from benchmarks.reentry_shield import film_dress as fd
from benchmarks.rollover import render_rollover_3d as rr

FRAME = (1080, 1920)
HERE = Path(__file__).resolve().parent
PAINT = (0.23, 0.012, 0.014, 1)
ORANGE = (1.0, 0.35, 0.05)
GREEN = (0.2, 1.0, 0.45)
RED = (1.0, 0.06, 0.03)


def arguments():
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--res-scale", type=float, default=0.5)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--frames", default="0-0")
    p.add_argument("--list", default="")
    p.add_argument("--telemetry-only", action="store_true")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


def sources_sha() -> str:
    h = hashlib.sha256()
    for f in ("render_door_film.py", "door_model.py", "door_geom.py", "door_timeline.py"):
        h.update(f.encode() + (HERE / f).read_bytes())
    for f in ("rollover/render_rollover_3d.py", "rollover/rural.py", "reentry_shield/film_dress.py"):
        h.update((HERE.parent / f).read_bytes())
    return h.hexdigest()


# ---------------------------------------------------------------- helpers

def empty(name, parent=None, mb=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(o)
    if parent is not None:
        o.parent = parent
        o.matrix_parent_inverse = Matrix.Identity(4)
    if mb is not None:
        o.matrix_basis = mb
    return o


def _adopt(o, name, mat, parent, mb=None):
    o.name = name
    if mat is not None:
        o.data.materials.append(mat)
    if parent is not None:
        o.parent = parent
        o.matrix_parent_inverse = Matrix.Identity(4)
    if mb is not None:
        o.matrix_basis = mb
    return o


def slab(name, lo, hi, mat, parent=None, bevel=0.0, seg=3):
    """A box from corner lo to corner hi, built at its true size (object coordinates in metres)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector(((lo[i] + hi[i]) / 2 + v.co[i] * (hi[i] - lo[i]) for i in range(3)))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    _adopt(o, name, mat, parent)
    if bevel > 0:
        md = o.modifiers.new("Bevel", "BEVEL")
        md.width, md.segments = bevel, seg
        md.limit_method = "ANGLE"
        o.modifiers.new("Normal", "WEIGHTED_NORMAL")
    return o


def cyl(name, r, depth, centre, axis, mat, parent=None, verts=48, smooth=True, bevel=True):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth)
    o = bpy.context.object
    q = Vector(axis).normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    _adopt(o, name, mat, parent, Matrix.Translation(centre) @ q)
    if smooth:
        o.data.shade_smooth()
        if bevel:
            md = o.modifiers.new("Bevel", "BEVEL")
            md.width, md.segments = min(r, depth) * 0.12, 2
            md.limit_method = "ANGLE"
    return o


def sphere(name, r, centre, mat, parent=None, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=32, ring_count=16)
    o = bpy.context.object
    _adopt(o, name, mat, parent, Matrix.Translation(centre) @ Matrix.Diagonal((*scale, 1.0)))
    o.data.shade_smooth()
    return o


def capsule(name, r, a, b, mat, parent=None):
    """A rounded limb from a to b."""
    a, b = Vector(a), Vector(b)
    d = b - a
    out = [cyl(name, r, d.length, (a + b) / 2, d, mat, parent, 24, bevel=False)]
    out.append(sphere(f"{name} end a", r, a, mat, parent))
    out.append(sphere(f"{name} end b", r, b, mat, parent))
    return out


def tube(name, pts, r, mat, parent=None):
    """A wire or cable through points (a smooth curve with a round section)."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r
    cu.bevel_resolution = 3
    sp = cu.splines.new("NURBS")
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (*p, 1.0)
    sp.use_endpoint_u = True
    sp.order_u = 3
    o = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(o)
    return _adopt(o, name, mat, parent)


def bsdf(mt):
    return mt.node_tree.nodes["Principled BSDF"]


def set_emit(mt, colour, strength):
    b = bsdf(mt)
    b.inputs["Emission Color"].default_value = (*colour, 1)
    b.inputs["Emission Strength"].default_value = strength


def cut(target, cutter):
    """Subtract cutter from target once (applied), then drop the cutter."""
    bo = target.modifiers.new("Cut", "BOOLEAN")
    bo.object, bo.operation, bo.solver = cutter, "DIFFERENCE", "EXACT"
    target.modifiers.move(len(target.modifiers) - 1, 0)
    bpy.context.view_layer.update()
    with bpy.context.temp_override(object=target, active_object=target, selected_objects=[target]):
        bpy.ops.object.modifier_apply(modifier="Cut")
    bpy.data.objects.remove(cutter, do_unlink=True)


# ---------------------------------------------------------------- materials

def materials():
    M = {
        "paint": fd._bump_mat("Door paint", PAINT[:3], 0.18, 2500.0, 0.01),
        "black": fd._bump_mat("Trim black", (0.012, 0.012, 0.013), 0.45, 900.0, 0.03),
        "roof": c.mat("Roof glass", (0.004, 0.005, 0.006), rough=0.05),
        "gap": c.mat("Panel shadow", (0.002, 0.002, 0.002), rough=0.9),
        "pocket": c.mat("Handle pocket", (0.004, 0.004, 0.004), rough=0.6),
        "tyre": fd._bump_mat("Tyre", (0.018, 0.018, 0.019), 0.85, 300.0, 0.2),
        "rim": c.mat("Wheel rim", (0.55, 0.56, 0.58), rough=0.25, metal=1.0),
        "trim": fd._bump_mat("Door trim", (0.045, 0.043, 0.042), 0.7, 700.0, 0.08),
        "trim_light": fd._bump_mat("Door trim light", (0.55, 0.52, 0.47), 0.75, 500.0, 0.1),
        "seat": fd._bump_mat("Seat", (0.05, 0.05, 0.055), 0.6, 500.0, 0.25),
        "cseat": fd._bump_mat("Child seat", (0.08, 0.09, 0.11), 0.8, 700.0, 0.3),
        "cseat_pad": fd._bump_mat("Child seat pad", (0.22, 0.24, 0.3), 0.9, 900.0, 0.35),
        "skin": c.mat("Child", (0.62, 0.45, 0.34), rough=0.6),
        "shirt": fd._bump_mat("Child shirt", (0.75, 0.5, 0.08), 0.9, 1200.0, 0.2),
        "jeans": fd._bump_mat("Child jeans", (0.08, 0.13, 0.25), 0.9, 1200.0, 0.2),
        "hair": fd._bump_mat("Child hair", (0.05, 0.03, 0.02), 0.7, 3000.0, 0.4),
        "steel": c.mat("Latch steel", (0.6, 0.6, 0.62), rough=0.3, metal=1.0),
        "fork": c.mat("Fork", (0.62, 0.62, 0.64), rough=0.25, metal=1.0, emit=(1.0, 0.85, 0.6), strength=0.0),
        "pawl": c.mat("Pawl", (0.7, 0.66, 0.6), rough=0.25, metal=1.0, emit=(1.0, 0.85, 0.6), strength=0.0),
        "housing": c.mat("Latch housing", (0.04, 0.04, 0.045), rough=0.5),
        "motor": c.mat("Motor can", (0.6, 0.6, 0.63), rough=0.3, metal=1.0, emit=(1.0, 0.7, 0.3), strength=0.0),
        "brass": c.mat("Worm", (0.8, 0.6, 0.3), rough=0.3, metal=1.0),
        "switch": c.mat("Microswitch", (0.05, 0.05, 0.06), rough=0.4, emit=GREEN, strength=0.0),
        "contact": c.mat("Switch contact", (0.9, 0.55, 0.3), rough=0.25, metal=1.0),
        "wire": c.mat("Wire", (0.25, 0.02, 0.02), rough=0.5, emit=GREEN, strength=0.0),
        "cable": c.mat("Cable", (0.55, 0.55, 0.57), rough=0.3, metal=1.0, emit=ORANGE, strength=0.0),
        "loop": fd._bump_mat("Release loop", (0.5, 0.04, 0.03), 0.8, 2500.0, 0.3),
        "mat": fd._bump_mat("Pocket mat", (0.03, 0.03, 0.03), 0.85, 1500.0, 0.3),
        "button": c.mat("Open button", (0.07, 0.07, 0.075), rough=0.35, emit=(0.8, 0.9, 1.0), strength=0.0),
        "battery": fd._bump_mat("Battery case", (0.16, 0.17, 0.19), 0.5, 900.0, 0.05),
        "bar": c.mat("Charge bar", (0.1, 0.1, 0.1), rough=0.4, emit=GREEN, strength=0.0),
        "post_red": c.mat("Post plus", (0.5, 0.05, 0.04), rough=0.4),
        "post_black": c.mat("Post minus", (0.05, 0.05, 0.05), rough=0.4),
        "lead": c.mat("Lead", (0.55, 0.56, 0.58), rough=0.3, metal=1.0),
    }
    # the door's skin and the fender over the battery turn see-through for the x-ray shots
    for k in ("paint",):
        bsdf(M[k]).inputs["Coat Weight"].default_value = 0.8
    M["skin_x"] = fd._bump_mat("Door skin", PAINT[:3], 0.18, 2500.0, 0.01)
    bsdf(M["skin_x"]).inputs["Coat Weight"].default_value = 0.8
    M["fender_x"] = fd._bump_mat("Front fender", PAINT[:3], 0.18, 2500.0, 0.01)
    bsdf(M["fender_x"]).inputs["Coat Weight"].default_value = 0.8
    M["glass"] = glass_material("Rear door glass", True)
    M["glass_plain"] = glass_material("Side glass", False)
    return M


def glass_material(name, crazing: bool):
    """Thin tinted glass (seen through by alpha). With crazing: a web of cracks spreading from GLASS_HIT out to the value of the
    node "Craze radius" (object coordinates are set coordinates: the glass is built at its true place)."""
    mt = c.mat(name, (0.1, 0.11, 0.115), rough=0.03)
    b = bsdf(mt)
    b.inputs["Alpha"].default_value = 0.2
    b.inputs["Specular IOR Level"].default_value = 0.35
    if not crazing:
        return mt
    nt = mt.node_tree
    N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord")
    hit = N.new("ShaderNodeCombineXYZ")
    hit.name = "Hit"
    sub = N.new("ShaderNodeVectorMath")
    sub.operation = "SUBTRACT"
    L.new(tc.outputs["Object"], sub.inputs[0])
    L.new(hit.outputs[0], sub.inputs[1])
    ln = N.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    L.new(sub.outputs[0], ln.inputs[0])
    rad = N.new("ShaderNodeValue")
    rad.name = "Craze radius"
    rad.outputs[0].default_value = 0.0
    inside = N.new("ShaderNodeMath")
    inside.operation = "LESS_THAN"
    L.new(ln.outputs["Value"], inside.inputs[0])
    L.new(rad.outputs[0], inside.inputs[1])
    vor = N.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 55.0
    L.new(tc.outputs["Object"], vor.inputs["Vector"])
    line = N.new("ShaderNodeMath")
    line.operation = "LESS_THAN"
    line.inputs[1].default_value = 0.06
    L.new(vor.outputs["Distance"], line.inputs[0])
    rays = N.new("ShaderNodeTexVoronoi")                      # a few long cracks radiating from the hit
    rays.feature = "DISTANCE_TO_EDGE"
    rays.inputs["Scale"].default_value = 9.0
    L.new(tc.outputs["Object"], rays.inputs["Vector"])
    ray_line = N.new("ShaderNodeMath")
    ray_line.operation = "LESS_THAN"
    ray_line.inputs[1].default_value = 0.012
    L.new(rays.outputs["Distance"], ray_line.inputs[0])
    both = N.new("ShaderNodeMath")
    both.operation = "MAXIMUM"
    L.new(line.outputs[0], both.inputs[0])
    L.new(ray_line.outputs[0], both.inputs[1])
    crack = N.new("ShaderNodeMath")
    crack.operation = "MULTIPLY"
    L.new(both.outputs[0], crack.inputs[0])
    L.new(inside.outputs[0], crack.inputs[1])
    frost = N.new("ShaderNodeMath")                          # the crazed area turns milky
    frost.operation = "MULTIPLY"
    frost.inputs[1].default_value = 0.35
    L.new(inside.outputs[0], frost.inputs[0])
    tot = N.new("ShaderNodeMath")
    tot.operation = "MAXIMUM"
    L.new(crack.outputs[0], tot.inputs[0])
    L.new(frost.outputs[0], tot.inputs[1])
    col = N.new("ShaderNodeMix")
    col.data_type = "RGBA"
    col.inputs[6].default_value = (0.06, 0.07, 0.075, 1)
    col.inputs[7].default_value = (0.85, 0.88, 0.9, 1)
    L.new(tot.outputs[0], col.inputs[0])
    L.new(col.outputs[2], b.inputs["Base Color"])
    al = N.new("ShaderNodeMapRange")
    al.inputs["To Min"].default_value = 0.2
    al.inputs["To Max"].default_value = 0.95
    L.new(tot.outputs[0], al.inputs["Value"])
    L.new(al.outputs["Result"], b.inputs["Alpha"])
    ro = N.new("ShaderNodeMapRange")
    ro.inputs["To Min"].default_value = 0.03
    ro.inputs["To Max"].default_value = 0.6
    L.new(tot.outputs[0], ro.inputs["Value"])
    L.new(ro.outputs["Result"], b.inputs["Roughness"])
    return mt


# ---------------------------------------------------------------- the door set

def fork_mesh(name, parent, mat):
    """The fork bolt: a steel disc (axis along the door's thickness, y) with a slot for the striker and a step for the pawl."""
    bm = bmesh.new()
    r, n, t = 0.016, 72, 0.006
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n                                 # angle from -x (toward the striker), counter-clockwise in x-z
        deg = math.degrees(a)
        rr_ = r
        if deg < 14 or deg > 346:                               # the slot that takes the striker pin
            rr_ = 0.006
        elif 60 < deg < 100:                                    # the step the pawl catches
            rr_ = r * 0.8
        pts.append((-rr_ * math.cos(a), rr_ * math.sin(a)))
    top = [bm.verts.new((x, -t / 2, z)) for x, z in pts]
    bot = [bm.verts.new((x, t / 2, z)) for x, z in pts]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((top[i], top[j], bot[j], bot[i]))
    bm.faces.new(top)
    bm.faces.new(list(reversed(bot)))
    bm.normal_update()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    _adopt(o, name, mat, parent)
    md = o.modifiers.new("Bevel", "BEVEL")
    md.width, md.segments, md.limit_method = 0.0005, 2, "ANGLE"
    return o


def child(M, parent):
    """A small child (about four years old) sitting in the child seat, facing forward (+x); chest at CHILD."""
    cx, cy, cz = g.CHILD
    P = []
    P.append(sphere("Child head", 0.082, (cx - 0.01, cy, cz + 0.2), M["skin"], parent, (1.0, 0.92, 1.08)))
    P.append(sphere("Child hair", 0.086, (cx - 0.025, cy, cz + 0.225), M["hair"], parent, (0.98, 0.95, 0.9)))
    P.append(sphere("Child ear", 0.018, (cx - 0.01, cy + 0.075, cz + 0.2), M["skin"], parent, (0.6, 0.5, 1.0)))
    P.append(sphere("Child nose", 0.012, (cx + 0.075, cy, cz + 0.19), M["skin"], parent))
    P.append(cyl("Child neck", 0.032, 0.06, (cx - 0.01, cy, cz + 0.1), (0, 0, 1), M["skin"], parent, 24, bevel=False))
    P.append(sphere("Child torso", 0.1, (cx - 0.01, cy, cz), M["shirt"], parent, (0.8, 1.0, 1.25)))
    for s in (-1, 1):
        P += capsule(f"Child arm {s}", 0.028, (cx - 0.01, cy + s * 0.105, cz + 0.07), (cx + 0.06, cy + s * 0.11, cz - 0.07), M["shirt"], parent)
        P += capsule(f"Child forearm {s}", 0.024, (cx + 0.06, cy + s * 0.11, cz - 0.07), (cx + 0.16, cy + s * 0.08, cz - 0.04), M["skin"], parent)
        P += capsule(f"Child thigh {s}", 0.042, (cx - 0.01, cy + s * 0.05, cz - 0.12), (cx + 0.19, cy + s * 0.055, cz - 0.11), M["jeans"], parent)
        P += capsule(f"Child shin {s}", 0.034, (cx + 0.19, cy + s * 0.055, cz - 0.11), (cx + 0.22, cy + s * 0.06, cz - 0.32), M["jeans"], parent)
        P.append(slab(f"Child shoe {s}", (cx + 0.19, cy + s * 0.06 - 0.03, cz - 0.37), (cx + 0.29, cy + s * 0.06 + 0.03, cz - 0.31),
                      M["black"], parent, bevel=0.012))
    return P


def child_seat(M, parent):
    cx, cy, cz = g.CHILD
    P = []
    P.append(slab("Child seat base", (cx - 0.16, cy - 0.2, 0.55), (cx + 0.2, cy + 0.2, cz - 0.12), M["cseat"], parent, bevel=0.03))
    P.append(slab("Child seat back", (cx - 0.2, cy - 0.2, 0.55), (cx - 0.11, cy + 0.2, cz + 0.36), M["cseat"], parent, bevel=0.03))
    for s in (-1, 1):
        P.append(slab(f"Child seat wing {s}", (cx - 0.2, cy + s * 0.2 - 0.03, cz - 0.15), (cx + 0.06, cy + s * 0.2 + 0.03, cz - 0.02),
                      M["cseat"], parent, bevel=0.025))
        P.append(slab(f"Child seat strap {s}", (cx + 0.06, cy + s * 0.05 - 0.012, cz - 0.13), (cx + 0.075, cy + s * 0.05 + 0.012, cz + 0.13),
                      M["black"], parent, bevel=0.003))
    P.append(slab("Child seat pad", (cx - 0.12, cy - 0.16, cz - 0.13), (cx - 0.1, cy + 0.16, cz + 0.32), M["cseat_pad"], parent, bevel=0.01))
    P.append(cyl("Child seat buckle", 0.02, 0.012, (cx + 0.08, cy, cz - 0.05), (1, 0, 0), M["steel"], parent, 24))
    return P


def door_set(ctx):
    M = materials()
    root = empty("Door set", None, Matrix.Translation(g.SET_ORIGIN) @ Matrix.Rotation(math.pi / 2, 4, "Z"))
    P = []
    # ---- the body, panel by panel (right side at y=0, the far side at y=-W)
    Wd = 1.86
    z0, zb, zr = 0.3, g.BELT_Z, g.ROOF_Z
    fender = slab("Front fender", (1.005, -0.03, z0), (2.42, 0.0, zb), M["fender_x"], root, bevel=0.012)
    fdoor = slab("Front door", (0.075, -0.03, g.SILL_Z), (1.0, 0.0, zb), M["paint"], root, bevel=0.012)
    quarter = slab("Rear quarter", (-2.15, -0.03, z0), (-0.955, 0.0, zb), M["paint"], root, bevel=0.012)
    for o, x in ((fender, 1.55), (quarter, -1.35)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.4, depth=0.3, location=(x, 0.0, 0.34))
        k = bpy.context.object
        k.rotation_euler = (math.pi / 2, 0.0, 0.0)
        k.parent = root
        k.matrix_parent_inverse = Matrix.Identity(4)
        bpy.context.view_layer.update()
        cut(o, k)
    P += [fender, fdoor, quarter]
    P.append(slab("Sill", (-0.955, -0.04, 0.24), (1.0, 0.005, g.SILL_Z - 0.005), M["black"], root, bevel=0.02))
    P.append(slab("Hood", (1.0, -Wd, zb - 0.04), (2.45, 0.0, zb - 0.0), M["paint"], root, bevel=0.03))
    P.append(slab("Nose", (2.38, -Wd, z0), (2.48, 0.0, zb - 0.05), M["paint"], root, bevel=0.05))
    P.append(slab("Trunk", (-2.2, -Wd, zb - 0.06), (-1.5, 0.0, zb + 0.06), M["paint"], root, bevel=0.03))
    P.append(slab("Tail", (-2.24, -Wd, z0), (-2.13, 0.0, zb), M["paint"], root, bevel=0.05))
    P.append(slab("Far side", (-2.15, -Wd, z0), (2.42, -Wd + 0.03, zb), M["paint"], root, bevel=0.01))
    P.append(slab("Floor", (-2.15, -Wd, 0.24), (2.42, 0.0, 0.3), M["black"], root))
    P.append(slab("Cabin floor", (-1.5, -Wd + 0.03, 0.3), (1.0, -0.14, 0.36), M["trim"], root))
    # the greenhouse: pillars, the front window, the dark glass roof, the far side's windows, the back and front glass
    P.append(slab("B pillar", (-0.0, -0.05, zb), (0.075, 0.0, zr), M["black"], root, bevel=0.008))
    P.append(slab("A pillar", (0.95, -0.05, zb), (1.02, 0.0, zr - 0.02), M["black"], root, bevel=0.008))
    P.append(slab("C pillar", (-1.4, -0.05, zb), (-0.955, 0.0, zr - 0.04), M["paint"], root, bevel=0.012))
    P.append(slab("Front window", (0.085, -0.025, zb + 0.01), (0.94, -0.015, zr - 0.04), M["glass_plain"], root))
    P.append(slab("Front window frame", (0.075, -0.03, zr - 0.05), (1.0, 0.0, zr - 0.02), M["black"], root))
    P.append(slab("Roof", (-1.42, -Wd, zr - 0.02), (1.0, 0.0, zr + 0.02), M["roof"], root, bevel=0.015))
    P.append(slab("Roof rail", (-1.42, -0.04, zr - 0.04), (1.0, 0.0, zr), M["black"], root, bevel=0.01))
    P.append(slab("Far windows", (-1.35, -Wd + 0.01, zb), (0.95, -Wd + 0.02, zr - 0.03), M["glass_plain"], root))
    P.append(slab("Windscreen", (0.95, -Wd, zb), (1.35, 0.0, zb + 0.02), M["glass_plain"], root,
                  ))
    P.append(slab("Rear glass", (-1.55, -Wd, zb + 0.06), (-1.4, 0.0, zr - 0.02), M["glass_plain"], root))
    # the wheels
    for k, x in enumerate((1.55, -1.35)):
        P.append(cyl(f"Tyre {k}", 0.335, 0.235, (x, -0.13, 0.335), (0, 1, 0), M["tyre"], root, 64))
        P.append(cyl(f"Rim {k}", 0.22, 0.24, (x, -0.128, 0.335), (0, 1, 0), M["rim"], root, 48))
        for s in range(5):
            a = 2 * math.pi * s / 5
            P.append(slab(f"Spoke {k} {s}", (x - 0.02, 0.0, 0.335), (x + 0.02, 0.004, 0.335 + 0.2), M["rim"], None))
            sp = P[-1]
            sp.parent = root
            sp.matrix_parent_inverse = Matrix.Identity(4)
            sp.matrix_basis = Matrix.Translation((x, 0.0, 0.335)) @ Matrix.Rotation(a, 4, "Y") @ Matrix.Translation((-x, 0.0, -0.335))
    # inside: the front seats, the rear bench, the child seat and the child, the far door's trim
    P.append(slab("Front seat back", (0.12, -0.75, 0.55), (0.3, -0.2, 1.2), M["seat"], root, bevel=0.05))
    P.append(slab("Front seat back 2", (0.12, -1.65, 0.55), (0.3, -1.1, 1.2), M["seat"], root, bevel=0.05))
    P.append(slab("Rear cushion", (-0.95, -1.75, 0.36), (-0.15, -0.22, 0.55), M["seat"], root, bevel=0.06))
    P.append(slab("Rear back", (-1.1, -1.75, 0.5), (-0.88, -0.16, 1.15), M["seat"], root, bevel=0.06))
    P.append(slab("Far door trim", (-0.95, -Wd + 0.03, 0.36), (1.0, -Wd + 0.12, zb), M["trim"], root, bevel=0.02))
    cs = child_seat(M, root)
    kid = child(M, root)
    P += cs + kid
    # ---- the rear door: hinged at its front edge (x=0); everything on it in the door frame
    dfr = empty("Door frame", root)
    skin = slab("Door skin", (-g.DOOR_L, -0.022, g.SILL_Z), (-0.006, 0.0, zb), M["skin_x"], dfr, bevel=0.012)
    # the flush handle's pocket and the handle (it tilts in a little when pressed: a switch, nothing more)
    hx, _, hz = g.HANDLE
    pocket = slab("Handle pocket", (hx - g.HANDLE_L / 2 - 0.008, -0.026, hz - g.HANDLE_H / 2 - 0.008),
                  (hx + g.HANDLE_L / 2 + 0.008, -0.0005, hz + g.HANDLE_H / 2 + 0.008), M["pocket"], dfr)
    hf = empty("Handle frame", dfr, Matrix.Translation((hx + g.HANDLE_L / 2, 0.0, hz)))
    handle = slab("Flush handle", (-g.HANDLE_L, -0.012, -g.HANDLE_H / 2), (0.0, 0.0015, g.HANDLE_H / 2), M["skin_x"], hf, bevel=0.008)
    sw = [slab("Microswitch", (g.SWITCH[0] - 0.012, -0.034, hz - 0.009), (g.SWITCH[0] + 0.012, -0.02, hz + 0.009), M["switch"], dfr, bevel=0.002),
          slab("Switch contact", (g.SWITCH[0] - 0.004, -0.021, hz - 0.004), (g.SWITCH[0] + 0.004, -0.0125, hz + 0.004), M["contact"], dfr)]
    # the latch at the rear edge: housing, fork (turns about y), pawl (lifts about y), the release motor with its worm
    lx, ly, lz = g.LATCH
    lhouse = slab("Latch housing", (lx - 0.03, ly - 0.03, lz - 0.05), (lx + 0.035, ly + 0.03, lz + 0.045), M["housing"], dfr, bevel=0.004)
    ff = empty("Fork frame", dfr, Matrix.Translation((lx - 0.012, ly + 0.034, lz)))
    fork = fork_mesh("Fork", ff, M["fork"])
    pivot = (lx + 0.016, ly + 0.034, lz + 0.022)
    pf = empty("Pawl frame", dfr, Matrix.Translation(pivot))
    pawl = [slab("Pawl", (-0.034, -0.003, -0.005), (0.004, 0.003, 0.004), M["pawl"], pf, bevel=0.0012),
            cyl("Pawl pivot", 0.0045, 0.009, (0.0, 0.0, 0.0), (0, 1, 0), M["steel"], pf, 24)]
    mx, my, mz = g.MOTOR
    motor = [cyl("Motor can", 0.011, 0.034, (mx + 0.012, my, mz), (1, 0, 0), M["motor"], dfr, 32),
             cyl("Motor cap", 0.0105, 0.006, (mx + 0.032, my, mz), (1, 0, 0), M["housing"], dfr, 32)]
    wf = empty("Worm frame", dfr, Matrix.Translation((mx - 0.012, my, mz)))
    worm = [cyl("Worm", 0.0035, 0.024, (0.0, 0.0, 0.0), (1, 0, 0), M["brass"], wf, 16)]
    for k in range(6):
        worm.append(cyl(f"Worm thread {k}", 0.0055, 0.0015, (-0.01 + 0.004 * k, 0.0, 0.0), (1, 0.25, 0), M["brass"], wf, 16, bevel=False))
    gear = cyl("Gear", 0.012, 0.004, (mx - 0.02, my, mz - 0.018), (0, 1, 0), M["brass"], dfr, 32)
    motor += worm + [gear]
    rod = slab("Release rod", (lx + 0.005, ly + 0.029, lz + 0.02), (lx + 0.009, ly + 0.033, mz - 0.025), M["steel"], dfr)
    # the trim inside the door
    T = -g.DOOR_T
    trim = [slab("Door trim", (-g.DOOR_L + 0.01, T - 0.012, g.SILL_Z + 0.01), (-0.012, T + 0.004, zb - 0.01), M["trim"], dfr, bevel=0.015),
            slab("Trim top", (-g.DOOR_L + 0.02, T - 0.03, zb - 0.06), (-0.02, -0.03, zb + 0.01), M["trim"], dfr, bevel=0.015),
            slab("Armrest", (-0.85, T - 0.08, 0.78), (-0.1, T - 0.005, 0.84), M["trim_light"], dfr, bevel=0.02),
            slab("Window switch", (-0.2, T - 0.07, 0.84), (-0.15, T - 0.03, 0.852), M["black"], dfr, bevel=0.004)]
    bx, by, bz = g.BUTTON
    button = slab("Open button", (bx - 0.025, T - 0.075, 0.842), (bx + 0.012, T - 0.02, 0.856), M["button"], dfr, bevel=0.005)
    pz = g.POCKET[2]
    pocket_bin = [slab("Pocket floor", (-0.7, T - 0.07, pz - 0.02), (-0.1, T - 0.005, pz), M["trim"], dfr),
                  slab("Pocket lip", (-0.7, T - 0.075, pz - 0.02), (-0.1, T - 0.065, pz + 0.04), M["trim_light"], dfr, bevel=0.006)]
    pmat = slab("Pocket mat", (-0.69, T - 0.064, pz), (-0.11, T - 0.006, pz + 0.007), M["mat"], dfr, bevel=0.002)
    lpx, lpy, lpz = g.LOOP
    lf = empty("Loop frame", dfr, Matrix.Translation((lpx, lpy, lpz)))
    loop = [slab("Release loop", (-0.03, -0.012, -0.002), (0.03, 0.012, 0.004), M["loop"], lf, bevel=0.003)]
    # the window (crazes when struck), its frame
    glass = slab("Rear door glass", (-g.DOOR_L + 0.05, -0.02, zb + 0.008), (-0.05, -0.012, zr - 0.06), M["glass"], dfr)
    P.append(slab("Rear window frame", (-g.DOOR_L + 0.03, -0.025, zr - 0.07), (-0.02, 0.0, zr - 0.04), M["black"], dfr))
    P.append(slab("Rear window frame back", (-g.DOOR_L + 0.0, -0.025, zb), (-g.DOOR_L + 0.05, 0.0, zr - 0.04), M["black"], dfr))
    # the striker pin on the C-pillar (does not move with the door)
    sx, sy, sz = g.STRIKER
    striker = [cyl("Striker", 0.0045, 0.03, (sx + 0.01, sy + 0.032, sz), (0, 1, 0), M["steel"], root, 24),
               slab("Striker plate", (sx - 0.01, sy + 0.02, sz - 0.025), (sx + 0.0, sy + 0.05, sz + 0.025), M["steel"], root)]
    # the wire from the battery to the motor, the cables to the pawl (from the loop, and the fix's from the handle)
    wire_pts = [(g.BATTERY[0] - 0.12, g.BATTERY[1] + 0.12, g.BATTERY[2] + 0.11), (1.6, -0.2, 0.42), (0.6, -0.08, 0.36), (0.04, -0.06, 0.6),
                (-0.25, -0.07, 0.86), (-0.6, -0.07, 0.88), (mx + 0.03, my, mz)]
    wire = tube("Wire", wire_pts, 0.0026, M["wire"], root)
    cable_loop_pts = [(lpx - 0.03, lpy + 0.0, lpz), (-0.4, -0.09, 0.53), (-0.7, -0.075, 0.62), (lx + 0.007, ly + 0.03, mz - 0.03)]
    cable_loop = tube("Release cable", cable_loop_pts, 0.0018, M["cable"], dfr)
    cable_handle_pts = [(hx - g.HANDLE_L / 2 + 0.02, -0.018, hz), (-0.82, -0.04, 0.88), (lx + 0.007, ly + 0.03, mz - 0.025)]
    cable_handle = tube("Handle cable", cable_handle_pts, 0.0018, M["cable"], dfr)
    # the 12-volt battery in the front of the car, with a charge bar on top
    bx_, by_, bz_ = g.BATTERY
    batt = [slab("Battery", (bx_ - 0.13, by_ - 0.09, bz_ - 0.09), (bx_ + 0.13, by_ + 0.09, bz_ + 0.09), M["battery"], root, bevel=0.01),
            cyl("Post plus", 0.012, 0.022, (bx_ - 0.09, by_ + 0.05, bz_ + 0.1), (0, 0, 1), M["post_red"], root, 24),
            cyl("Post minus", 0.012, 0.022, (bx_ + 0.09, by_ + 0.05, bz_ + 0.1), (0, 0, 1), M["post_black"], root, 24),
            slab("Lead clamp", (bx_ - 0.13, by_ + 0.03, bz_ + 0.1), (bx_ - 0.07, by_ + 0.07, bz_ + 0.115), M["lead"], root)]
    bars = []
    for k in range(6):                                          # six cells' worth of glowing charge segments
        bars.append(slab(f"Charge bar {k}", (bx_ - 0.075 + 0.026 * k, by_ - 0.05, bz_ + 0.09), (bx_ - 0.055 + 0.026 * k, by_ + 0.02, bz_ + 0.096),
                         c.mat(f"Charge {k}", (0.1, 0.1, 0.1), rough=0.4, emit=GREEN, strength=0.0), root))
    # light: daylight comes from the sky; a soft fill inside the cabin, and a small lamp in the door for the see-through shots
    bpy.ops.object.light_add(type="AREA", location=g.world((-0.4, -0.9, 1.35)))
    fill = bpy.context.object
    fill.data.size, fill.data.energy, fill.data.color = 0.8, 14.0, (1.0, 0.92, 0.82)
    fill.rotation_euler = (0.0, 0.0, 0.0)
    fill.visible_camera = False
    bpy.ops.object.light_add(type="POINT", location=g.world((-0.82, 0.08, 0.95)))
    macro = bpy.context.object
    macro.data.shadow_soft_size, macro.data.energy = 0.02, 0.0
    macro.visible_camera = False
    bpy.ops.object.light_add(type="POINT", location=g.world((bx_ - 0.1, 0.1, bz_ + 0.3)))
    bat_lamp = bpy.context.object
    bat_lamp.data.shadow_soft_size, bat_lamp.data.energy = 0.05, 0.0
    bat_lamp.visible_camera = False
    bpy.ops.object.light_add(type="POINT", location=g.world((-0.35, -0.5, 0.78)))
    pocket_lamp = bpy.context.object
    pocket_lamp.data.shadow_soft_size, pocket_lamp.data.energy, pocket_lamp.data.color = 0.15, 0.0, (1.0, 0.9, 0.8)
    pocket_lamp.visible_camera = False
    door_objs = [o for o in dfr.children_recursive if o.type in ("MESH", "CURVE")]
    allp = [o for o in root.children_recursive if o.type in ("MESH", "CURVE")]
    return {"root": root, "M": M, "dfr": dfr, "hf": hf, "ff": ff, "pf": pf, "wf": wf, "lf": lf, "skin": skin, "handle": [handle, pocket],
            "switch": sw, "latch": [fork, lhouse] + pawl, "fork": fork, "pawl": pawl, "motor": motor, "rod": rod, "trim": trim + [button] + pocket_bin,
            "button": button, "pmat": pmat, "loop": loop, "glass": glass, "wire": wire, "wire_pts": wire_pts, "cable_loop": cable_loop,
            "cable_loop_pts": cable_loop_pts, "cable_handle": cable_handle, "cable_handle_pts": cable_handle_pts, "battery": batt,
            "bars": bars, "child": kid, "child_seat": cs, "striker": striker, "fill": fill, "macro": macro, "bat_lamp": bat_lamp, "pocket_lamp": pocket_lamp,
            "all": allp, "door_objs": door_objs}


# ---------------------------------------------------------------- build

def build(source: Path, samples: int):
    ctx = rr.build(source, samples)
    ctx["dirt"].outputs[0].default_value = 0.0
    for o in [ctx["dust"]] + [b["ob"] for b in ctx["bits"]] + list(ctx["gouges"]) + list(ctx["marks"]):
        o.hide_render = True
    gb = bpy.data.objects.get("Grass blades")
    if gb is not None:
        gb.hide_render = True
    root = ctx["root"]
    bpy.context.view_layer.update()
    for nd in bpy.data.materials["blue"].node_tree.nodes:
        if nd.type == "MIX":
            nd.inputs[6].default_value = PAINT
    bsdf(bpy.data.materials["blue"]).inputs["Base Color"].default_value = PAINT
    ctx["car_meshes"] = [o for o in root.children_recursive if o.type == "MESH"]
    fa = ctx["geom"]["front_axle"]
    root.matrix_world = Matrix.Translation((tl.PARK["x"], tl.PARK["y"], 0.0)) @ Matrix.Rotation(-tl.PARK["psi"], 4, "Z") @ Matrix.Translation((0.0, -fa, 0.0))
    ctx["ds"] = door_set(ctx)
    return ctx


# ---------------------------------------------------------------- per frame

def px(ctx, p: Vector) -> list[float] | None:
    uv = world_to_camera_view(ctx["sc"], ctx["cam"], p)
    if uv.z <= 0:
        return None
    return [round(uv.x * FRAME[0], 1), round((1.0 - uv.y) * FRAME[1], 1)]


def union_box(ctx, objs) -> list[float]:
    boxes = []
    for o in objs:
        if o.hide_render:
            continue
        bb = [Vector(v) for v in o.bound_box]
        lo = [min(v[i] for v in bb) for i in range(3)]
        hi = [max(v[i] for v in bb) for i in range(3)]
        boxes.append(hook_gate.project_box(ctx["sc"], ctx["cam"], o.matrix_world, lo, hi))
    if not boxes:
        return [0.0, 0.0, 0.0, 0.0]
    return [min(b[0] for b in boxes), max(b[1] for b in boxes), min(b[2] for b in boxes), max(b[3] for b in boxes)]


def place_door(ctx, st) -> dict:
    ds, M = ctx["ds"], ctx["ds"]["M"]
    d = st["door"]
    xr, mt = st["xray"], st["mat"]
    door_deg = d["door_deg"] + st["swing_deg"]
    ds["dfr"].matrix_basis = Matrix.Rotation(-math.radians(door_deg), 4, "Z")
    press = 1.0 if d["pressed"] and d["case"] != "cable" else 0.0
    ds["hf"].matrix_basis = Matrix.Translation((g.HANDLE[0] + g.HANDLE_L / 2, -0.004 * press, g.HANDLE[2])) @ Matrix.Rotation(
        math.radians(-4.0 * press), 4, "Z")
    ds["ff"].matrix_basis = Matrix.Translation((g.LATCH[0] - 0.012, g.LATCH[1] + 0.034, g.LATCH[2])) @ Matrix.Rotation(
        -math.radians(d["fork_deg"]), 4, "Y")
    pivot = (g.LATCH[0] + 0.016, g.LATCH[1] + 0.034, g.LATCH[2] + 0.022)
    ds["pf"].matrix_basis = Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(d["pawl_deg"]), 4, "Y")
    spin = 0.0
    if d["case"] != "cable" and d["pressed"]:
        run = min(max(0.0, d["t"] - dm.PRESS_T), 0.5 if not d["released"] else 0.06)
        spin = run * (90.0 if d["case"] == "healthy" else 6.0) * (1.0 if d["case"] == "healthy" else math.sin(min(run, 0.06) / 0.06 * math.pi))
    ds["wf"].matrix_basis = Matrix.Translation((g.MOTOR[0] - 0.012, g.MOTOR[1], g.MOTOR[2])) @ Matrix.Rotation(spin, 4, "X")
    pull = 0.0
    if d["case"] == "cable" and d["pressed"]:
        pull = min(1.0, (d["t"] - dm.PRESS_T) / dm.CABLE_TRAVEL_S)
    ds["lf"].matrix_basis = Matrix.Translation((g.LOOP[0] + 0.02 * pull, g.LOOP[1] - 0.03 * pull, g.LOOP[2] + 0.05 * pull)) @ Matrix.Rotation(
        math.radians(-35 * pull), 4, "Y")
    # glass: crazing out from the hit
    ds_hit = M["glass"].node_tree.nodes["Hit"]
    ds_hit.inputs[0].default_value, ds_hit.inputs[1].default_value, ds_hit.inputs[2].default_value = g.GLASS_HIT[0], -0.016, g.GLASS_HIT[2]
    M["glass"].node_tree.nodes["Craze radius"].outputs[0].default_value = 0.75 * st["smash"]
    # see-through and glow
    powered = d["case"] == "healthy"
    bsdf(M["skin_x"]).inputs["Alpha"].default_value = 1.0 - 0.9 * xr
    bsdf(M["fender_x"]).inputs["Alpha"].default_value = 1.0 - 0.95 * xr
    bsdf(M["pocket"]).inputs["Alpha"].default_value = 1.0 - 0.9 * xr
    bsdf(M["mat"]).inputs["Alpha"].default_value = 1.0 - 0.85 * mt
    set_emit(M["switch"], GREEN, (4.0 if press and powered else 0.0) * max(xr, 0.3))
    motor_glow = 3.0 if d["motor_on"] and powered else (1.5 if d["motor_on"] else 0.0)
    set_emit(M["motor"], ORANGE if powered else RED, motor_glow * xr)
    set_emit(M["pawl"], (1.0, 0.85, 0.6), 1.5 * xr)
    set_emit(M["fork"], (1.0, 0.85, 0.6), 0.5 * xr)
    ov = st["overlay"]
    set_emit(M["wire"], GREEN if powered else RED, (3.0 if ov == "power" else 0.0) * max(xr, 0.2))
    set_emit(M["cable"], ORANGE, 5.0 if ov == "cable" else 0.0)
    set_emit(M["button"], (0.8, 0.9, 1.0), 3.0 if powered else 0.0)
    c.show([ds["cable_handle"]], d["case"] == "cable")
    soc = d["soc"]
    lit = soc * 6.0
    for k, b in enumerate(ds["bars"]):
        f = min(1.0, max(0.0, lit - k))
        col = GREEN if soc > 0.5 else ((1.0, 0.55, 0.05) if soc > 0.25 else RED)
        set_emit(b.data.materials[0], col, 8.0 * f)
    ds["macro"].data.energy = 1.2 * xr
    ds["bat_lamp"].data.energy = 6.0 * xr
    ds["fill"].data.energy = 14.0 if st["inside"] else 6.0
    ds["pocket_lamp"].data.energy = 8.0 if st["inside"] else 0.0
    c.apply_cam(ctx["cam"], st["cam"], clip=(0.003 if st["cam"]["lens"] >= 45 or xr > 0 else 0.01, 3000.0))
    bpy.context.view_layer.update()
    R = ds["root"].matrix_world
    D = ds["dfr"].matrix_world

    def pts(lst, mw):
        return [px(ctx, mw @ Vector(p)) for p in lst]
    hp = D @ Vector(g.HANDLE)
    parts = {"handle": ds["handle"], "switch": ds["switch"], "motor": ds["motor"], "latch": ds["latch"], "battery": ds["battery"],
             "child": ds["child"], "window": [ds["glass"]], "trim": ds["trim"], "release": ds["loop"],
             "cable": [ds["cable_loop"], ds["cable_handle"]]}
    subject = union_box(ctx, ds["handle"] + ds["child"])
    info = {"set": "door", "case": d["case"], "t": round(d["t"], 5), "pressed": d["pressed"], "pawl_deg": d["pawl_deg"],
            "fork_deg": d["fork_deg"], "released": d["released"], "door_deg": round(door_deg, 3), "motor_on": d["motor_on"],
            "soc": soc, "v_loaded": d["v_loaded"], "warning": d["warning"], "xray": xr, "mat": mt, "smash": st["smash"],
            "cable_pull": round(pull, 4), "powered": powered, "subject_box": subject, "card": st["card"], "overlay": ov,
            "points": {"press": px(ctx, hp), "press_from": px(ctx, D @ Vector((g.HANDLE[0], 0.12, g.HANDLE[2]))),
                       "wire": pts(ds["wire_pts"], R), "cable": pts(ds["cable_loop_pts"], D) + pts(ds["cable_handle_pts"], D)
                       if d["case"] == "cable" else pts(ds["cable_loop_pts"], D)}}
    if st["part"]:
        info["part"] = st["part"]
        info["part_box"] = union_box(ctx, parts[st["part"]])
    return info


def place_road(ctx, st) -> dict:
    root = ctx["root"]
    c.apply_cam(ctx["cam"], st["cam"], clip=(0.05, 3000.0), shake=c.jitter(st["film_t"], 0.004))
    bpy.context.view_layer.update()
    geom = ctx["geom"]
    lo = (-ctx["hw"], -geom["tail"], 0.0)
    hi = (ctx["hw"], geom["nose"], geom["roof"])
    box_ = hook_gate.project_box(ctx["sc"], ctx["cam"], root.matrix_world, lo, hi)
    return {"set": "road", "t": round(st["t"], 5), "car_box": box_, "subject_box": box_, "card": st["card"], "overlay": None, "points": {}}


def place(ctx, st) -> dict:
    door_on = st["set"] == "door"
    c.show(ctx["ds"]["all"], door_on)
    c.show(ctx["car_meshes"], not door_on)
    if door_on:
        return place_door(ctx, st)
    return place_road(ctx, st)


def main():
    a = arguments()
    a.out.mkdir(parents=True, exist_ok=True)
    ctx = build(a.source, a.samples)
    sc = ctx["sc"]
    sc.render.resolution_x, sc.render.resolution_y = round(FRAME[0] * a.res_scale), round(FRAME[1] * a.res_scale)
    segs = tl.segments()
    a0, b0 = (int(v) for v in a.frames.split("-"))
    frames = [int(v) for v in a.list.split(",")] if a.list else list(range(a0, b0 + 1))
    out = []
    for f in frames:
        t0 = time.time()
        st = tl.frame_state(f, segs)
        info = place(ctx, st)
        if a.telemetry_only:
            out.append({"frame": f, "segment": st["segment"], "parts": [info]})
            continue
        path = a.out / f"frame_{f:05d}.png"
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st["segment"], "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("DOOR_FILM_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"door-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out},
                                                                            indent=1))


if __name__ == "__main__":
    main()
