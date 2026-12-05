"""EP.53 the GM ignition switch: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920.

Two sets in one scene, on EP.49's country highway under the afternoon sky:
- the road: the pinned CC0 sedan in dark red, a ridge of patched asphalt across the right lane, a lone tree in the field; the car's
  place, heading, bounce and wheels from car_path.py;
- the cockpit (cockpit_geom.py): a dashboard, the instrument cluster (rev counter and speedometer with lit ticks and needles, four
  warning lamps), the steering wheel with its airbag inside the hub, the steering column and its shroud with the ignition lock on its
  right side; the key (a metal blade, a big black head with a hole near its edge) and a bunch of keys and a fob on a ring through that
  hole; and, inside the lock's housing, the switch: the rotor with its two notches (RUN and ACCESSORY), the plunger and the spring
  that pushes it into a notch. Every state from key_motion.py at the frame's model time: the key's angle, the ring's swing, the
  plunger's height on the rotor and the spring's length. "xray" makes the shroud and the housing see-through and lights the switch's
  parts; the hub turns see-through for the airbag (glowing while it is armed, the key in RUN; dark in ACCESSORY).

No text in the scene (the lock's positions are four small dots; the one the key is at glows). Each frame's record carries the
projected boxes of the subject and of the part the line explains (hook_gate.part_closeup) and the overlay's points.

  blender -b -P benchmarks/ignition/render_ignition_film.py -- --source CAR.blend --out DIR [--frames A-B | --list f,g]
          [--res-scale S] [--samples N]"""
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
from benchmarks.ignition import car_path as cp
from benchmarks.ignition import cockpit_geom as g
from benchmarks.ignition import ignition_timeline as tl
from benchmarks.ignition import key_motion as km
from benchmarks.lf02_moon import common as c
from benchmarks.reentry_shield import film_dress as fd
from benchmarks.rollover import render_rollover_3d as rr

FRAME = (1080, 1920)
HERE = Path(__file__).resolve().parent
PAINT = (0.23, 0.012, 0.014, 1)
ORANGE = (1.0, 0.35, 0.05)
GREEN = (0.2, 1.0, 0.45)
TREE_AT = (cp.XM + 9.0, 84.0)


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
    for f in ("render_ignition_film.py", "key_motion.py", "car_path.py", "cockpit_geom.py", "ignition_timeline.py"):
        h.update(f.encode() + (HERE / f).read_bytes())
    for f in ("rollover/render_rollover_3d.py", "rollover/rural.py", "reentry_shield/film_dress.py"):
        h.update((HERE.parent / f).read_bytes())
    return h.hexdigest()


# ---------------------------------------------------------------- helpers

def frame_matrix(origin, x, y, z) -> Matrix:
    m = Matrix.Identity(4)
    for i in range(3):
        m[i][0], m[i][1], m[i][2], m[i][3] = x[i], y[i], z[i], origin[i]
    return m


def empty(name, parent=None, mw=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(o)
    if parent is not None:
        o.parent = parent
        o.matrix_parent_inverse = Matrix.Identity(4)
    if mw is not None:
        o.matrix_basis = mw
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


def box(name, centre, size, mat, parent=None, bevel=0.0, rot=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    o = bpy.context.object
    mb = Matrix.Translation(centre) @ (rot if rot is not None else Matrix.Identity(4)) @ Matrix.Diagonal((*size, 1.0))
    _adopt(o, name, mat, parent, mb)
    if bevel > 0:
        md = o.modifiers.new("Bevel", "BEVEL")
        md.width, md.segments = bevel, 3
        md.affect = "EDGES"
        o.modifiers.new("Normal", "WEIGHTED_NORMAL")
    return o


def cyl(name, r, depth, centre, axis, mat, parent=None, verts=48, smooth=True):
    """A cylinder along `axis` (a 3-vector in the parent's frame)."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth)
    o = bpy.context.object
    q = Vector(axis).normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    _adopt(o, name, mat, parent, Matrix.Translation(centre) @ q)
    if smooth:
        o.data.shade_smooth()
        md = o.modifiers.new("Bevel", "BEVEL")
        md.width, md.segments = min(r, depth) * 0.12, 2
        md.limit_method = "ANGLE"
    return o


def torus(name, major, minor, centre, axis, mat, parent=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=64, minor_segments=16)
    o = bpy.context.object
    q = Vector(axis).normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    _adopt(o, name, mat, parent, Matrix.Translation(centre) @ q)
    o.data.shade_smooth()
    return o


def sphere(name, r, centre, mat, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=32, ring_count=16)
    o = bpy.context.object
    _adopt(o, name, mat, parent, Matrix.Translation(centre))
    o.data.shade_smooth()
    return o


def ghostable(name, colour, rough, metal=0.0, bump=None):
    mt = fd._bump_mat(name, colour, rough, *bump) if bump else c.mat(name, colour, rough=rough, metal=metal)
    return mt


def bsdf(mt):
    return mt.node_tree.nodes["Principled BSDF"]


def set_emit(mt, colour, strength):
    b = bsdf(mt)
    b.inputs["Emission Color"].default_value = (*colour, 1)
    b.inputs["Emission Strength"].default_value = strength


# ---------------------------------------------------------------- the cockpit

def materials():
    M = {
        "dash": fd._bump_mat("Dash plastic", (0.028, 0.028, 0.03), 0.62, 900.0, 0.08),
        "shroud": fd._bump_mat("Column shroud", (0.03, 0.03, 0.032), 0.55, 1200.0, 0.06),
        "trim": fd._bump_mat("Cabin trim", (0.07, 0.065, 0.06), 0.8, 300.0, 0.1),
        "liner": fd._bump_mat("Roof liner", (0.32, 0.3, 0.27), 0.9, 400.0, 0.15),
        "seat": fd._bump_mat("Seat cloth", (0.035, 0.035, 0.04), 0.95, 600.0, 0.3),
        "chrome": c.mat("Chrome", (0.85, 0.85, 0.86), rough=0.12, metal=1.0),
        "blade": c.mat("Key blade", (0.78, 0.75, 0.68), rough=0.22, metal=1.0),
        "brass": c.mat("Brass key", (0.82, 0.6, 0.28), rough=0.25, metal=1.0),
        "nickel": c.mat("Nickel key", (0.7, 0.7, 0.72), rough=0.3, metal=1.0),
        "head": c.mat("Key head", (0.02, 0.02, 0.022), rough=0.35),
        "fob": c.mat("Fob", (0.015, 0.015, 0.017), rough=0.4),
        "button": c.mat("Fob button", (0.25, 0.25, 0.26), rough=0.6),
        "ring": c.mat("Key ring", (0.75, 0.75, 0.76), rough=0.18, metal=1.0),
        "tag": c.mat("Key tag", (0.85, 0.32, 0.04), rough=0.5),
        "housing": c.mat("Switch housing", (0.62, 0.6, 0.55), rough=0.45),
        "rotor": c.mat("Switch rotor", (0.8, 0.62, 0.3), rough=0.3, metal=1.0),
        "plunger": c.mat("Plunger", (0.72, 0.72, 0.74), rough=0.25, metal=1.0),
        "spring": c.mat("Spring", (0.7, 0.7, 0.72), rough=0.25, metal=1.0),
        "face": c.mat("Cluster face", (0.006, 0.006, 0.007), rough=0.35),
        "tick": c.mat("Cluster tick", (0.9, 0.9, 0.95), rough=0.4, emit=(0.95, 0.95, 1.0), strength=0.0),
        "needle": c.mat("Needle", (1.0, 0.25, 0.05), rough=0.4, emit=(1.0, 0.25, 0.05), strength=0.0),
        "lamp_red": c.mat("Lamp red", (0.3, 0.02, 0.02), rough=0.3, emit=(1.0, 0.06, 0.03), strength=0.0),
        "lamp_amber": c.mat("Lamp amber", (0.3, 0.15, 0.02), rough=0.3, emit=(1.0, 0.45, 0.02), strength=0.0),
        "dot_run": c.mat("Lock dot RUN", (0.2, 0.2, 0.2), rough=0.4, emit=GREEN, strength=0.0),
        "dot_acc": c.mat("Lock dot ACC", (0.2, 0.2, 0.2), rough=0.4, emit=(1.0, 0.55, 0.05), strength=0.0),
        "dot": c.mat("Lock dot", (0.45, 0.45, 0.45), rough=0.4),
        "hub": fd._bump_mat("Wheel hub", (0.03, 0.03, 0.033), 0.5, 900.0, 0.05),
        "rim": fd._bump_mat("Wheel rim", (0.022, 0.022, 0.024), 0.6, 1400.0, 0.25),
        "bag": c.mat("Airbag", (0.75, 0.73, 0.68), rough=0.85, emit=ORANGE, strength=0.0),
        "inflator": c.mat("Inflator", (0.55, 0.55, 0.57), rough=0.35, metal=1.0),
    }
    return M


def spring_curve(name, parent, mat, coils, wire):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = wire
    cu.bevel_resolution = 4
    sp = cu.splines.new("POLY")
    n = coils * 24 + 1
    sp.points.add(n - 1)
    o = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(mat)
    o.parent = parent
    o.matrix_parent_inverse = Matrix.Identity(4)
    return {"ob": o, "spline": sp, "coils": coils, "n": n, "wire": wire}


def set_spring(sp, z0: float, z1: float, radius: float):
    """The spring's coils from z0 (on the plunger) to z1 (its seat), the end turns closed flat."""
    n, coils, w = sp["n"], sp["coils"], sp["wire"]
    flat = 2.0 * w
    for i in range(n):
        u = i / (n - 1)
        a = 2 * math.pi * coils * u
        turn = u * coils
        if turn < 0.75:
            z = z0 + w + flat * turn / 0.75 * 0.5
        elif turn > coils - 0.75:
            z = z1 - w - flat * (coils - turn) / 0.75 * 0.5
        else:
            za, zb = z0 + w + 0.5 * flat, z1 - w - 0.5 * flat
            z = za + (zb - za) * (turn - 0.75) / (coils - 1.5)
        sp["spline"].points[i].co = (radius * math.cos(a), g.SWITCH_Y + radius * math.sin(a), z, 1.0)


def rotor_mesh(name, parent, mat):
    acc = math.radians(km.ACC_DEG)
    bm = bmesh.new()
    n = 240
    ys = (g.SWITCH_Y - g.ROTOR_LEN / 2, g.SWITCH_Y + g.ROTOR_LEN / 2)
    rings = []
    for y in ys:
        ring = []
        for i in range(n):
            phi = 2 * math.pi * i / n
            ph = phi if phi <= math.pi else phi - 2 * math.pi
            r = g.rotor_r(ph, acc)
            ring.append(bm.verts.new((r * math.sin(phi), y, r * math.cos(phi))))
        rings.append(ring)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((rings[0][i], rings[0][j], rings[1][j], rings[1][i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[1])
    bm.normal_update()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(mat)
    o.parent = parent
    o.matrix_parent_inverse = Matrix.Identity(4)
    for p in o.data.polygons:
        p.use_smooth = True
    md = o.modifiers.new("Bevel", "BEVEL")
    md.width, md.segments, md.limit_method = 0.0004, 2, "ANGLE"
    return o


def key_shape(name, parent, M, head_mat, blade_mat, scale=1.0, hole_at=(0.0, -0.022, km.R_HOLE)):
    """A key in its own frame (blade along +Y into the lock, head toward the driver, the head's hole near its edge at hole_at)."""
    s = scale
    blade = box(f"{name} blade", (0.0, 0.019 * s, 0.0), (0.0024 * s, 0.042 * s, 0.0085 * s), blade_mat, parent, bevel=0.0006 * s)
    for k in range(5):                                     # the cuts along the blade
        box(f"{name} cut {k}", (0.0, (0.008 + 0.0068 * k) * s, (0.0042 if k % 2 else 0.0036) * s),
            (0.0026 * s, 0.0032 * s, 0.0022 * s), blade_mat, parent)
    hx, hy, hz = hole_at
    head = box(f"{name} head", (0.0, -0.018 * s, 0.015 * s), (0.0085 * s, 0.032 * s, 0.054 * s), head_mat, parent, bevel=0.006 * s)
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.0042 * s, depth=0.03)
    hole = bpy.context.object
    hole.name = f"{name} hole"
    hole.parent = parent
    hole.matrix_parent_inverse = Matrix.Identity(4)
    hole.matrix_basis = Matrix.Translation((hx, hy * s, hz * s)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
    bo = head.modifiers.new("Hole", "BOOLEAN")
    bo.object, bo.operation, bo.solver = hole, "DIFFERENCE", "EXACT"
    hole.hide_render = True
    hole.hide_viewport = True
    head.modifiers.move(len(head.modifiers) - 1, 0)
    return [blade, head]


def small_key(name, parent, M, mat, length, offset_x):
    """A plain key hanging from the ring: its round head on the ring, its blade pointing down (parent: the bunch's item frame)."""
    parts = [cyl(f"{name} head", 0.0105, 0.0022, (offset_x, 0.0, -0.012), (0, 1, 0), mat, parent, 40)]
    bo = parts[0].modifiers.new("Hole", "BOOLEAN")
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.0028, depth=0.02)
    hole = bpy.context.object
    _adopt(hole, f"{name} hole", None, parent, Matrix.Translation((offset_x, 0.0, -0.0045)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
    hole.hide_render = hole.hide_viewport = True
    bo.object, bo.operation, bo.solver = hole, "DIFFERENCE", "EXACT"
    parts[0].modifiers.move(len(parts[0].modifiers) - 1, 0)
    parts.append(box(f"{name} blade", (offset_x, 0.0, -0.022 - length / 2), (0.0075, 0.0021, length), mat, parent, bevel=0.0005))
    for k in range(4):
        parts.append(box(f"{name} cut {k}", (offset_x + 0.0036, 0.0, -0.026 - length * (0.15 + 0.2 * k)), (0.0022, 0.0023, 0.003),
                         mat, parent))
    return parts


def bunch(ctx, M, parent):
    """The ring through the key's hole and what hangs on it. Frame (the parent, set each frame): origin at the hole, -Z the hang."""
    ring = torus("Key ring", 0.0125, 0.0011, (0.0, 0.0, -0.0125), (0, 1, 0), M["ring"], parent)
    heavy, light = [], []
    fan = (-0.32, -0.1, 0.12, 0.34)
    items = []
    for k, ang in enumerate(fan):
        fr = empty(f"Ring item {k}", parent, Matrix.Translation((0.0, 0.0, -0.025)) @ Matrix.Rotation(ang, 4, "Y"))
        items.append(fr)
    heavy += small_key("Brass key", items[0], M, M["brass"], 0.034, 0.0)
    heavy += small_key("House key", items[1], M, M["nickel"], 0.03, 0.0)
    fob = box("Fob", (0.0, 0.0, -0.036), (0.032, 0.012, 0.058), M["fob"], items[2], bevel=0.007)
    heavy.append(fob)
    for k in range(3):
        heavy.append(cyl(f"Fob button {k}", 0.0055, 0.003, (0.0, -0.006, -0.024 - 0.014 * k), (0, 1, 0), M["button"], items[2], 24))
    heavy.append(cyl("Fob loop", 0.004, 0.006, (0.0, 0.0, -0.005), (0, 1, 0), M["fob"], items[2], 24))
    heavy += small_key("Mailbox key", items[3], M, M["nickel"], 0.022, 0.0)
    tag = cyl("Key tag", 0.009, 0.0016, (0.0, 0.0, -0.012), (0, 1, 0), M["tag"], items[1], 32)
    light.append(tag)
    return {"ring": ring, "heavy": heavy, "light": light, "items": items}


def bake_holes(root):
    """Apply the key holes' boolean cuts once (their cutters never move relative to the key), so no frame re-evaluates them."""
    bpy.context.view_layer.update()
    for o in [o for o in root.children_recursive if o.type == "MESH" and "Hole" in o.modifiers]:
        with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]):
            bpy.ops.object.modifier_apply(modifier="Hole")
    for o in [o for o in root.children_recursive if o.name.endswith(" hole")]:
        bpy.data.objects.remove(o, do_unlink=True)


def cockpit(ctx):
    M = materials()
    root = empty("Cockpit", None, Matrix.Translation(g.SET_ORIGIN))
    P = []
    # the cabin: floor, dash, cluster hood, pillars, roof, doors, the seat behind the driver
    P.append(box("Cabin floor", (0.0, 0.0, 0.05), (1.7, 2.6, 0.1), M["trim"], root))
    P.append(box("Dash body", (0.0, 0.95, 0.72), (1.66, 0.62, 0.36), M["dash"], root, bevel=0.06))
    P.append(box("Dash top", (0.0, 0.86, 0.92), (1.66, 0.5, 0.08), M["dash"], root, bevel=0.035,
                 rot=Matrix.Rotation(math.radians(-10), 4, "X")))
    P.append(box("Cluster hood", (0.0, 0.70, 1.12), (0.42, 0.16, 0.05), M["dash"], root, bevel=0.02,
                 rot=Matrix.Rotation(math.radians(-14), 4, "X")))
    P.append(box("Cluster bezel", (0.0, 0.80, 1.035), (0.42, 0.06, 0.2), M["dash"], root, bevel=0.02))
    P.append(box("Knee bolster", (0.0, 0.66, 0.6), (0.62, 0.14, 0.2), M["dash"], root, bevel=0.03))
    P.append(box("Centre stack", (0.42, 0.82, 0.72), (0.3, 0.2, 0.36), M["dash"], root, bevel=0.03))
    for sx in (-1, 1):
        P.append(box(f"A pillar {sx}", (sx * 0.8, 0.68, 1.18), (0.07, 0.06, 0.62), M["trim"], root, bevel=0.02,
                     rot=Matrix.Rotation(math.radians(-48), 4, "X")))
    P.append(box("Roof", (0.0, -0.3, 1.43), (1.7, 1.5, 0.05), M["liner"], root, bevel=0.02))
    P.append(box("Header", (0.0, 0.47, 1.41), (1.7, 0.12, 0.06), M["liner"], root, bevel=0.02))
    P.append(box("Driver door", (-0.86, -0.1, 0.48), (0.08, 1.4, 0.9), M["trim"], root, bevel=0.03))
    P.append(box("Driver door sill", (-0.84, -0.1, 0.96), (0.1, 1.4, 0.06), M["trim"], root, bevel=0.02))
    P.append(box("Passenger door", (0.9, -0.1, 0.48), (0.08, 1.4, 0.9), M["trim"], root, bevel=0.03))
    P.append(box("B pillar left", (-0.84, -0.75, 1.2), (0.07, 0.12, 0.5), M["trim"], root))
    P.append(box("B pillar right", (0.88, -0.75, 1.2), (0.07, 0.12, 0.5), M["trim"], root))
    P.append(box("Driver seat back", (0.0, -0.55, 0.95), (0.55, 0.14, 0.75), M["seat"], root, bevel=0.06,
                 rot=Matrix.Rotation(math.radians(12), 4, "X")))
    P.append(box("Rear cabin wall", (0.0, -1.25, 0.8), (1.7, 0.06, 1.3), M["trim"], root))
    # the steering wheel: rim, three spokes, the hub with the airbag inside
    wf = empty("Wheel frame", root, frame_matrix(g.W, g.R, g.D, g.U))
    P.append(torus("Wheel rim", 0.185, 0.017, (0.0, 0.0, 0.0), (0, 1, 0), M["rim"], wf))
    for k, ang in enumerate((100, -100, 180)):
        a = math.radians(ang)
        P.append(box(f"Wheel spoke {k}", (0.13 * math.sin(a), 0.012, 0.13 * math.cos(a)), (0.03, 0.022, 0.11), M["hub"], wf, bevel=0.008,
                     rot=Matrix.Rotation(a, 4, "Y")))
    hub_mat = M["hub"]
    hub = cyl("Wheel hub", 0.08, 0.07, (0.0, 0.01, 0.0), (0, 1, 0), hub_mat, wf, 64)
    bag = cyl("Airbag pack", 0.058, 0.026, (0.0, -0.006, 0.0), (0, 1, 0), M["bag"], wf, 48)
    for k in range(5):                                       # the folds
        P.append(torus(f"Airbag fold {k}", 0.012 + 0.0095 * k, 0.0022, (0.0, -0.019, 0.0), (0, 1, 0), M["bag"], wf))
    infl = cyl("Inflator", 0.03, 0.03, (0.0, 0.022, 0.0), (0, 1, 0), M["inflator"], wf, 40)
    P += [hub, bag, infl]
    # the column, its shroud and the lock's boss on the right
    cf = empty("Column frame", root, frame_matrix(g.P_IGN, g.R, g.D, g.U))
    along = (g.IGN_ALONG + 0.005, 0.42)
    mid = (along[0] + along[1]) / 2 - g.IGN_ALONG
    shroud = box("Column shroud", (-g.IGN_SIDE, mid, g.IGN_DOWN), (0.115, along[1] - along[0], 0.1), M["shroud"], cf, bevel=0.02)
    boss = cyl("Lock boss", 0.035, 0.075, (0.0, 0.0375 - 0.002, 0.0), (0, 1, 0), M["shroud"], cf, 48)
    bezel = torus("Lock bezel", 0.0165, 0.0028, (0.0, -0.002, 0.0), (0, 1, 0), M["chrome"], cf)
    face = cyl("Lock face", 0.0145, 0.003, (0.0, 0.0, 0.0), (0, 1, 0), M["chrome"], cf, 48)
    P += [shroud, boss, bezel, face]
    dots = {}
    for name, deg in (("LOCK", -2 * km.ACC_DEG), ("ACC", -km.ACC_DEG), ("RUN", 0.0), ("START", 30.0)):
        a = math.radians(km.HEAD_RUN_DEG + deg)
        mt = M["dot_run"] if name == "RUN" else (M["dot_acc"] if name == "ACC" else M["dot"])
        dots[name] = cyl(f"Lock dot {name}", 0.0016, 0.0012, (0.0205 * math.sin(a), -0.0035, 0.0205 * math.cos(a)), (0, 1, 0), mt, cf, 16)
    # the key, turning about the lock's axis
    kf = empty("Key frame", cf)
    key = key_shape("Ignition key", kf, M, M["head"], M["blade"])
    # the switch inside the boss: housing, rotor (turns with the key), plunger and spring
    housing = [cyl("Switch body", 0.0135, 0.026, (0.0, g.SWITCH_Y, 0.0), (0, 1, 0), M["housing"], cf, 48),
               box("Switch tower", (0.0, g.SWITCH_Y, 0.021), (0.0085, 0.011, 0.021), M["housing"], cf)]
    rf = empty("Rotor frame", cf)
    rotor = rotor_mesh("Switch rotor", rf, M["rotor"])
    pf = empty("Plunger frame", cf)
    plunger = [cyl("Plunger", g.PLUNGER_R, g.PLUNGER_LEN - g.PLUNGER_R, (0.0, g.SWITCH_Y, g.PLUNGER_R + (g.PLUNGER_LEN - g.PLUNGER_R) / 2),
                   (0, 0, 1), M["plunger"], pf, 32),
               sphere("Plunger tip", g.PLUNGER_R, (0.0, g.SWITCH_Y, g.PLUNGER_R), M["plunger"], pf)]
    springs = {"weak": spring_curve("Spring weak", cf, M["spring"], 7, 0.00026),
               "fixed": spring_curve("Spring fixed", cf, M["spring"], 6, 0.00052)}
    # the bunch on the ring
    bf = empty("Bunch frame", cf)
    bn = bunch(ctx, M, bf)
    # the cluster: two dials with ticks and needles, four lamps
    clf = empty("Cluster frame", root, frame_matrix(g.CLUSTER, (1, 0, 0), (0, math.cos(math.radians(8)), -math.sin(math.radians(8))),
                                                    (0, math.sin(math.radians(8)), math.cos(math.radians(8)))))
    P.append(box("Cluster face", (0.0, 0.004, -0.01), (0.36, 0.004, 0.17), M["face"], clf))
    needles, dials = {}, {}
    for name, dx in zip(("tach", "speed"), g.DIAL_X):
        dials[name] = cyl(f"Dial {name}", g.DIAL_R, 0.004, (dx, 0.0, 0.0), (0, 1, 0), M["face"], clf, 64)
        P.append(torus(f"Dial ring {name}", g.DIAL_R + 0.002, 0.0022, (dx, -0.002, 0.0), (0, 1, 0), M["chrome"], clf))
        for k in range(25):
            a = math.radians(-120 + 240 * k / 24)
            ln = 0.012 if k % 4 == 0 else 0.006
            rr_ = g.DIAL_R - 0.006 - ln / 2
            P.append(box(f"Tick {name} {k}", (dx + rr_ * math.sin(a), -0.0025, rr_ * math.cos(a)), (0.0016 if k % 4 else 0.0024, 0.001, ln),
                         M["tick"], clf, rot=Matrix.Rotation(a, 4, "Y")))
        nf = empty(f"Needle frame {name}", clf, Matrix.Translation((dx, -0.004, 0.0)))
        box(f"Needle {name}", (0.0, 0.0, 0.022), (0.0028, 0.0016, 0.05), M["needle"], nf)
        cyl(f"Needle cap {name}", 0.007, 0.004, (0.0, -0.001, 0.0), (0, 1, 0), M["face"], nf, 24)
        needles[name] = nf
    lamps = []
    for k, (dx, mt) in enumerate(((-0.05, "lamp_red"), (-0.017, "lamp_red"), (0.017, "lamp_amber"), (0.05, "lamp_red"))):
        lamps.append(cyl(f"Warning lamp {k}", 0.0075, 0.003, (dx, -0.003, g.LAMPS_Z), (0, 1, 0), M[mt], clf, 24))
    # light: a soft fill from the driver's right, and a small lamp at the switch for the see-through shots
    bpy.ops.object.light_add(type="AREA", location=g.world((0.45, -0.1, 1.25)))
    fill = bpy.context.object
    fill.data.size = 0.6
    fill.data.energy = 30.0
    fill.data.color = (1.0, 0.9, 0.78)
    fill.rotation_euler = (Vector(g.world(g.col(0, 0, 0))) - fill.location).to_track_quat("-Z", "Y").to_euler()
    fill.visible_camera = False
    bpy.ops.object.light_add(type="AREA", location=g.world(g.col(0.35, -0.05, 0.12)))
    key_light = bpy.context.object
    key_light.data.size = 0.25
    key_light.data.energy = 6.0
    key_light.data.color = (1.0, 0.78, 0.55)
    key_light.rotation_euler = (Vector(g.world(g.col(0, 0, -0.03))) - key_light.location).to_track_quat("-Z", "Y").to_euler()
    key_light.visible_camera = False
    bpy.ops.object.light_add(type="POINT", location=g.world(g.col(0.03, g.SWITCH_Y - 0.03, 0.045)))
    macro = bpy.context.object
    macro.data.shadow_soft_size = 0.01
    macro.data.energy = 0.0
    macro.visible_camera = False
    bake_holes(root)
    cab = [o for o in root.children_recursive if o.type in ("MESH", "CURVE") and not o.name.endswith(" hole")]
    wheel = [o for o in wf.children_recursive if o.type == "MESH"]
    return {"root": root, "M": M, "kf": kf, "rf": rf, "pf": pf, "bf": bf, "cf": cf, "key": key, "rotor": rotor, "plunger": plunger,
            "springs": springs, "bunch": bn, "housing": housing, "shroud": [shroud, boss], "hub": hub, "bag": bag, "needles": needles,
            "dials": dials, "lamps": lamps, "dots": dots, "macro": macro, "fill": fill, "all": cab, "wheel": wheel}


# ---------------------------------------------------------------- the road

def road_extras(ctx):
    patch = fd._bump_mat("Road patch", (0.035, 0.035, 0.037), 0.75, 40.0, 0.4)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=cp.RIDGE_L / 2, depth=3.7)
    ridge = bpy.context.object
    ridge.name = "Road ridge"
    ridge.data.materials.append(patch)
    ridge.matrix_world = (Matrix.Translation((cp.XM, cp.BUMP_Y, -0.005)) @ Matrix.Diagonal((1.0, 1.0, cp.RIDGE_H / (cp.RIDGE_L / 2), 1.0))
                          @ Matrix.Rotation(math.pi / 2, 4, "Y"))
    ridge.data.shade_smooth()
    bark = fd._bump_mat("Tree bark", (0.1, 0.075, 0.05), 0.9, 30.0, 0.5)
    leaf = fd._bump_mat("Tree leaves", (0.07, 0.13, 0.035), 0.85, 6.0, 0.6)
    out = [ridge]
    for k, (x, y, h) in enumerate(((TREE_AT[0], TREE_AT[1], 9.0), (TREE_AT[0] + 5.0, TREE_AT[1] + 7.0, 8.0), (TREE_AT[0] - 3.0, TREE_AT[1] + 12.0, 10.0))):
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.28, depth=h * 0.55, location=(x, y, h * 0.27))
        t = bpy.context.object
        t.name = f"Lone tree trunk {k}"
        t.data.materials.append(bark)
        bpy.ops.mesh.primitive_ico_sphere_add(radius=1.0, subdivisions=4, location=(x, y, h * 0.68))
        cr = bpy.context.object
        cr.name = f"Lone tree crown {k}"
        cr.scale = (h * 0.32, h * 0.3, h * 0.36)
        cr.data.materials.append(leaf)
        d = cr.modifiers.new("Lumps", "DISPLACE")
        tx = bpy.data.textures.new(f"Crown lumps {k}", "CLOUDS")
        tx.noise_scale = 0.45
        d.texture, d.strength = tx, 0.35
        out += [t, cr]
    return out


def build(source: Path, samples: int):
    ctx = rr.build(source, samples)
    ctx["dirt"].outputs[0].default_value = 0.0
    for o in [ctx["dust"]] + [b["ob"] for b in ctx["bits"]] + list(ctx["gouges"]) + list(ctx["marks"]):
        o.hide_render = True
    gb = bpy.data.objects.get("Grass blades")
    if gb is not None:
        gb.hide_render = True
    root = ctx["root"]
    root.matrix_world = Matrix.Identity(4)
    bpy.context.view_layer.update()
    for nd in bpy.data.materials["blue"].node_tree.nodes:
        if nd.type == "MIX":
            nd.inputs[6].default_value = PAINT
    ps = bsdf(bpy.data.materials["blue"])
    ps.inputs["Base Color"].default_value = PAINT
    ctx["car_meshes"] = [o for o in root.children_recursive if o.type == "MESH"]
    ctx["road_extras"] = road_extras(ctx)
    ctx["ck"] = cockpit(ctx)
    ctx["radius"] = ctx["geom"]["tyre_radius"]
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


def place_cockpit(ctx, st) -> dict:
    ck, M = ctx["ck"], ctx["ck"]["M"]
    ks = st["key"]
    theta = math.radians(ks["theta_deg"])
    psi = math.radians(km.HEAD_RUN_DEG) + theta
    ck["kf"].matrix_basis = Matrix.Rotation(psi, 4, "Y")
    ck["rf"].matrix_basis = Matrix.Rotation(theta, 4, "Y")
    acc = math.radians(km.ACC_DEG)
    tip = g.plunger_tip(theta, acc)
    ck["pf"].matrix_basis = Matrix.Translation((0.0, 0.0, tip - (g.ROTOR_R - g.NOTCH_D)))
    sw = st["switch"]
    for name, sp in ck["springs"].items():
        on = name == sw
        c.show([sp["ob"]], on)
        if on:
            set_spring(sp, tip + g.PLUNGER_LEN - g.PLUNGER_R * 0.2, g.SPRING_TOP, 0.0019)
    # the bunch: hanging from the hole (in the column frame), swung by beta in the key's plane
    hole = Matrix.Rotation(psi, 4, "Y") @ Vector((0.0, -0.022, km.R_HOLE))
    beta = math.radians(ks["beta_deg"])
    tilt = Matrix.Rotation(math.radians(g.TILT_DEG), 4, "X")          # the bunch hangs straight down in the world
    ck["bf"].matrix_basis = Matrix.Translation(hole) @ Matrix.Rotation(beta, 4, "Y") @ tilt
    heavy = st["ring"] == "heavy"
    c.show(ck["bunch"]["heavy"], heavy)
    c.show(ck["bunch"]["light"], not heavy)
    # what the driver's lamps say: RUN (engine running) or ACCESSORY (engine off, battery and oil lamps on)
    run = ks["position"] == "RUN"
    xr = st["xray"]
    set_emit(M["dot_run"], GREEN, 6.0 if run else 0.0)
    set_emit(M["dot_acc"], (1.0, 0.55, 0.05), 0.0 if run else 6.0)
    off_t = 0.0 if run else 1.0
    if not run and st["switch"] == "weak":                      # the engine runs down over 0.35 s after the key turned
        turned = km.summary("weak", st["ring"])["turned_to_acc_t"] or 0.0
        off_t = min(1.0, max(0.0, (ks["t"] - turned) / 0.35))
    rpm = 2100.0 * (1.0 - off_t) + 70.0 * math.sin(31.0 * st["film_t"]) * (1.0 - off_t)
    mph = 30.0 - 1.5 * off_t
    ck["needles"]["tach"].matrix_basis = (Matrix.Translation(ck["needles"]["tach"].matrix_basis.translation)
                                         @ Matrix.Rotation(math.radians(-120 + 240 * rpm / 7000.0), 4, "Y"))
    ck["needles"]["speed"].matrix_basis = (Matrix.Translation(ck["needles"]["speed"].matrix_basis.translation)
                                          @ Matrix.Rotation(math.radians(-120 + 240 * mph / 140.0), 4, "Y"))
    set_emit(M["tick"], (0.95, 0.95, 1.0), 3.0)
    set_emit(M["needle"], (1.0, 0.25, 0.05), 6.0)
    set_emit(M["lamp_red"], (1.0, 0.06, 0.03), 9.0 * off_t)
    set_emit(M["lamp_amber"], (1.0, 0.45, 0.02), 7.0 * off_t)
    # see-through: the shroud and the housing; the switch's parts lit
    bsdf(M["shroud"]).inputs["Alpha"].default_value = 1.0 - 0.9 * xr
    bsdf(M["housing"]).inputs["Alpha"].default_value = 1.0 - 0.9 * xr
    set_emit(M["rotor"], (1.0, 0.7, 0.3), 0.2 * xr)
    spring_col = GREEN if sw == "fixed" else ORANGE
    set_emit(M["spring"], spring_col, 4.0 * xr)
    set_emit(M["plunger"], (1.0, 0.85, 0.6), 1.2 * xr)
    ck["macro"].data.energy = 0.6 * xr
    hub_x = st["xray_hub"]
    bsdf(M["hub"]).inputs["Alpha"].default_value = 0.12 if hub_x else 1.0
    armed = run
    set_emit(M["bag"], ORANGE, (5.0 if armed else 0.0) if hub_x else 0.0)
    c.apply_cam(ctx["cam"], st["cam"], clip=(0.004 if xr > 0 or st["cam"]["lens"] > 45 else 0.01, 3000.0))
    bpy.context.view_layer.update()
    cf = ck["cf"].matrix_world
    hole_w = cf @ hole
    hang = (Matrix.Rotation(beta, 4, "Y") @ tilt).to_3x3() @ Vector((0.0, 0.0, -1.0))
    centre_w = cf @ (hole + hang * km.L_RING)
    pull = centre_w + Vector((0.0, 0.0, -0.035 * ks["column_g"] * (1.0 if heavy else 0.2)))
    parts = {"switch": ck["housing"], "spring": [ck["springs"][sw]["ob"]], "plunger": ck["plunger"], "key": ck["key"],
             "key ring": [ck["bunch"]["ring"]] + (ck["bunch"]["heavy"] if heavy else ck["bunch"]["light"]),
             "tach": [ck["dials"]["tach"]], "airbag": [ck["bag"]]}
    subject = union_box(ctx, ck["key"] + parts["key ring"])
    info = {"set": "cockpit", "switch": sw, "ring": st["ring"], "t": round(ks["t"], 5), "theta_deg": round(ks["theta_deg"], 3),
            "beta_deg": round(ks["beta_deg"], 3), "position": ks["position"], "column_g": round(ks["column_g"], 3),
            "plunger_tip_mm": round(tip * 1000, 3), "xray": xr, "airbag_armed": armed if hub_x else None, "engine_off": off_t,
            "rpm": round(rpm), "subject_box": subject, "card": st["card"], "overlay": st["overlay"],
            "points": {"hole": px(ctx, hole_w), "bunch": px(ctx, centre_w), "pull": px(ctx, pull)}}
    if st["part"]:
        info["part"] = st["part"]
        info["part_box"] = union_box(ctx, parts[st["part"]])
    return info


def place_road(ctx, st) -> dict:
    s = st["road"]
    geom = ctx["geom"]
    root, body = ctx["root"], ctx["body"]
    fa = geom["front_axle"]
    root.matrix_world = Matrix.Translation((s["x"], s["front_y"], 0.0)) @ Matrix.Rotation(-s["psi"], 4, "Z") @ Matrix.Translation((0.0, -fa, 0.0))
    body.location = (0.0, 0.0, s["heave"])
    body.rotation_euler = (s["pitch"], 0.0, 0.0)
    spin = -s["dist"] / ctx["radius"]
    for key, w in ctx["wheels"].items():
        wy = s["front_y"] - (0.0 if key.startswith("front") else geom["wheelbase"])
        w["node"].location = w["base"] + Vector((0.0, 0.0, cp.ridge_lift(wy) if abs(s["x"] - cp.XM) < 2.0 else 0.0))
        steer = 0.6 * s["psi"] if key.startswith("front") else 0.0
        w["node"].rotation_euler = (spin, 0.0, -steer)
    shake = c.jitter(st["film_t"], 0.0)
    c.apply_cam(ctx["cam"], st["cam"], clip=(0.05, 3000.0), shake=shake)
    bpy.context.view_layer.update()
    lo = (-ctx["hw"], -geom["tail"], 0.0)
    hi = (ctx["hw"], geom["nose"], geom["roof"])
    box_ = hook_gate.project_box(ctx["sc"], ctx["cam"], root.matrix_world, lo, hi)
    return {"set": "road", "car": st["car"], "t": round(s["t"], 5), "x": round(s["x"], 4), "front_y": round(s["front_y"], 4),
            "heading_deg": round(math.degrees(s["psi"]), 3), "speed_mph": round(s["speed"] / cp.MPH, 2), "heave_m": round(s["heave"], 4),
            "pitch_deg": round(math.degrees(s["pitch"]), 3), "engine_on": s["engine_on"], "off_road": s["off_road"],
            "car_box": box_, "subject_box": box_, "card": st["card"], "overlay": None, "points": {}}


def place(ctx, st) -> dict:
    cockpit_on = st["set"] == "cockpit"
    c.show(ctx["ck"]["all"], cockpit_on)
    c.show(ctx["car_meshes"], not cockpit_on)
    if cockpit_on:
        c.show(ctx["ck"]["wheel"], not st["nowheel"])
        return place_cockpit(ctx, st)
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
        print("IGN_FILM_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"ign-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out},
                                                                           indent=1))


if __name__ == "__main__":
    main()
