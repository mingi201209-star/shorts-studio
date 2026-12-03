"""EP.48 film-only parts (Blender only). No text anywhere.
- the section: the plaza's pavers and the ground under them cut open in front of the bollard row, a trench down past the footings, so
  a post's buried length and its concrete footing are seen (earth in cross-section, a paver layer on top);
- the crash-test truck (ASTM F2656's medium-duty truck): a white box truck, cab with a bonnet, a box body on a ladder frame, dual rear
  wheels; built in its own frame (nose +y) with edge loops across the nose so it can crush;
- the driver's airbag (a white cushion that fills out of the steering wheel)."""
from __future__ import annotations

import math

import bpy
from mathutils import Matrix

from benchmarks.reentry_shield import film_dress as fd
from benchmarks.road_safety import render_jersey_barrier as base
from benchmarks.security_bollard import bollard_motion as m

material, cube = base.material, base.cube
TRENCH_Y = (-6.0, 0.0)                   # the pit dug in front of the row; its back wall is the cut through the row (y = 0)
TRENCH_Z = -1.55


def section():
    """The ground cut open: earth blocks on either side of the trench, with the paver layer on top; hidden until the section shot."""
    soil = fd._bump_mat("Section soil", (0.2, 0.13, 0.08), 0.95, 12.0, 0.5)
    gravel = material("Section gravel base", (0.3, 0.29, 0.27), rough=0.95)
    pav = fd._bump_mat("Section paver layer", (0.36, 0.34, 0.31), 0.8, 6.0, 0.15)
    P = []
    y0, y1 = TRENCH_Y
    for name, a, b in (("street side", -14.0, y0), ("store side", y1, 8.8)):
        cy, dy = (a + b) / 2, b - a
        P += [cube(f"Section earth {name}", (0, cy, (TRENCH_Z - 0.35 - 0.3) / 2), (24.0, dy, 0.3 - (TRENCH_Z - 0.35)), soil),
              cube(f"Section base {name}", (0, cy, -0.17), (24.0, dy, 0.26), gravel),
              cube(f"Section pavers {name}", (0, cy, -0.025), (24.0, dy, 0.07), pav)]
    P.append(cube("Section trench floor", (0, (y0 + y1) / 2, TRENCH_Z - 0.05), (24.0, y1 - y0, 0.1), soil))
    for o in P:
        o.hide_render = True
    return P


def _bisect_y(ob, ys):
    import bmesh
    from mathutils import Vector
    inv = ob.matrix_world.inverted()
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    no = (inv.to_3x3().transposed() @ Vector((0.0, 1.0, 0.0))).normalized()
    for y in ys:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=inv @ Vector((0.0, y, 0.0)), plane_no=no)
    bm.to_mesh(ob.data)
    bm.free()


def truck():
    """The test truck in its own frame: the bumper's face at y = 0 (nose +y), the road at z = 0. Returns its root and the meshes that
    crush (the cab and bonnet, the bumper, the grille)."""
    root = bpy.data.objects.new("Test truck", None)
    bpy.context.scene.collection.objects.link(root)
    white = fd._bump_mat("Truck white", (0.82, 0.82, 0.8), 0.35, 30.0, 0.05)
    box_m = fd._bump_mat("Truck box", (0.86, 0.86, 0.84), 0.5, 8.0, 0.08)
    black = material("Truck black", (0.03, 0.03, 0.03), rough=0.5)
    chrome = material("Truck chrome", (0.8, 0.8, 0.8), metal=1.0, rough=0.15)
    glass = material("Truck glass", (0.08, 0.1, 0.12), metal=0.3, rough=0.05)
    rubber = material("Truck rubber", (0.02, 0.02, 0.02), rough=0.8)
    lamp = material("Truck lamp", (1.0, 0.95, 0.85), rough=0.2, emission=6.0)
    parts, crush = [], []

    def add(o, crushes=False):
        o.parent = root
        o.matrix_parent_inverse = Matrix.Identity(4)
        parts.append(o)
        if crushes:
            crush.append(o)
        return o
    add(cube("Truck bumper", (0, -0.12, 0.55), (2.3, 0.22, 0.3), chrome), True)
    add(cube("Truck bonnet", (0, -0.75, 0.95), (2.1, 1.1, 0.75), white), True)
    add(cube("Truck grille", (0, -0.21, 0.95), (1.3, 0.04, 0.55), black), True)
    for sx in (-1, 1):
        add(cube(f"Truck headlamp {sx}", (sx * 0.8, -0.22, 1.05), (0.3, 0.04, 0.18), lamp), True)
    add(cube("Truck cab", (0, -1.95, 1.65), (2.3, 1.4, 1.9), white), True)
    add(cube("Truck windshield", (0, -1.24, 2.05), (2.0, 0.04, 0.85), glass))
    for sx in (-1, 1):                                           # cab side windows, mirrors on arms, steps
        add(cube(f"Truck side window {sx}", (sx * 1.155, -1.85, 2.05), (0.02, 0.9, 0.7), glass))
        add(cube(f"Truck mirror arm {sx}", (sx * 1.3, -1.35, 2.1), (0.3, 0.04, 0.04), black))
        add(cube(f"Truck mirror {sx}", (sx * 1.45, -1.35, 2.0), (0.06, 0.12, 0.35), black))
        add(cube(f"Truck step {sx}", (sx * 1.1, -1.9, 0.55), (0.25, 0.5, 0.06), chrome))
        add(cube(f"Truck fuel tank {sx}", (sx * 0.85, -3.4, 0.7), (0.5, 1.2, 0.5), chrome))
    add(cube("Truck roof fairing", (0, -2.2, 2.75), (2.2, 0.9, 0.3), white))
    add(cube("Truck lower bumper", (0, -0.15, 0.35), (2.1, 0.18, 0.12), black), True)
    add(cube("Truck frame", (0, -4.6, 0.75), (1.0, 6.6, 0.25), black))
    add(cube("Truck box", (0, -5.6, 2.15), (2.45, 4.9, 2.5), box_m))
    for y, dual in ((-1.15, False), (-6.3, True)):
        for sx in (-1, 1):
            for k in ((0, 1) if dual else (0,)):
                bpy.ops.mesh.primitive_cylinder_add(radius=0.5, depth=0.3, location=(sx * (1.0 - 0.32 * k), y, 0.5),
                                                    rotation=(0, math.pi / 2, 0), vertices=28)
                w = bpy.context.object
                w.name = f"Truck tyre {y} {sx} {k}"
                w.data.materials.append(rubber)
                add(w)
    root.location = (0, 0, 0)
    bpy.context.view_layer.update()
    for o in crush:
        _bisect_y(o, [-0.05 * k for k in range(1, 50)])
        o.hide_render = True
    for o in parts:
        o.hide_render = True
    return {"root": root, "parts": parts, "crush": crush}


def airbag():
    """The driver's frontal airbag: a white cushion; the renderer scales it out of the steering wheel by its fill."""
    fab = fd._bump_mat("Driver airbag nylon", (0.88, 0.88, 0.86), 0.55, 90.0, 0.25)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, segments=24, ring_count=12)
    o = bpy.context.object
    o.name = "Driver airbag"
    o.data.materials.append(fab)
    o.data.shade_smooth()
    o.hide_render = True
    return o


# the truck test's motion lives in truck_motion.py (pure, testable without Blender); re-exported here for the renderer
from benchmarks.security_bollard.truck_motion import TRUCK_CRUSH_M, TRUCK_V, truck_pitch_deg, truck_pulse_s, truck_travel  # noqa: E402,F401
