"""Long-form 2 set "ground": a big tracking dish in the desert at dusk, pointed at the sky where the capsule is: during the blackout
it hears nothing. A white 34 m antenna on its pedestal, the subreflector on four legs, the desert floor, the last light in the west."""
from __future__ import annotations

import math

import bpy
from mathutils import Matrix, Vector

from benchmarks.lf02_moon import common as c

EXPOSURE = -0.8
CAMS = {"dish": (c.cam((-38.0, -62.0, 2.0), (0.0, 0.0, 22.0), 30.0), c.cam((-34.0, -57.0, 2.0), (0.0, 0.0, 22.0), 30.0), {})}


def build(sc, camob):
    c.sky(sc, 1.5, 290.0, strength=0.3)
    c.sun_lamp(1.5, 290.0, 1.2, colour=(1.0, 0.55, 0.3))
    bpy.ops.mesh.primitive_plane_add(size=4000.0)
    g = bpy.context.object
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.subdivide(number_cuts=200)
    bpy.ops.object.mode_set(mode="OBJECT")
    tex = bpy.data.textures.new("Desert", "CLOUDS")
    tex.noise_scale = 0.6
    dm = g.modifiers.new("Desert", "DISPLACE")
    dm.texture, dm.strength = tex, 3.0
    gm = c.mat("Desert floor", (0.32, 0.24, 0.17), rough=0.95)
    nz = gm.node_tree.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.4
    bp = gm.node_tree.nodes.new("ShaderNodeBump")
    gm.node_tree.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    gm.node_tree.links.new(bp.outputs["Normal"], gm.node_tree.nodes["Principled BSDF"].inputs["Normal"])
    g.data.materials.append(gm)
    white = c.mat("Antenna white", (0.82, 0.82, 0.8), rough=0.45, metal=0.1)
    steel = c.mat("Antenna steel", (0.5, 0.5, 0.52), rough=0.4, metal=0.8)
    root = bpy.data.objects.new("Dish", None)
    sc.collection.objects.link(root)
    bpy.ops.mesh.primitive_cylinder_add(radius=5.0, depth=14.0, vertices=48, location=(0, 0, 7.0))
    ped = bpy.context.object
    ped.data.materials.append(white)
    head = bpy.data.objects.new("Dish head", None)
    sc.collection.objects.link(head)
    head.location = (0, 0, 17.0)
    head.rotation_euler = (math.radians(-40), 0, math.radians(30))
    prof = [(0.0, 0.0)] + [(r, r * r / (4 * 11.0)) for r in [1.0 * k for k in range(1, 18)]]
    import bmesh
    bm = bmesh.new()
    rows = []
    for (r, z) in prof:
        row = [bm.verts.new((r * math.cos(2 * math.pi * j / 96), r * math.sin(2 * math.pi * j / 96), z)) for j in range(96)]
        rows.append(row)
    for i in range(len(rows) - 1):
        for j in range(96):
            bm.faces.new((rows[i][j], rows[i][(j + 1) % 96], rows[i + 1][(j + 1) % 96], rows[i + 1][j]))
    me = bpy.data.meshes.new("Reflector")
    bm.to_mesh(me)
    bm.free()
    refl = bpy.data.objects.new("Reflector", me)
    sc.collection.objects.link(refl)
    refl.modifiers.new("Thick", "SOLIDIFY").thickness = 0.25
    refl.data.materials.append(white)
    refl.parent = head
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        p0 = Vector((15.0 * math.cos(a), 15.0 * math.sin(a), 5.0))
        p1 = Vector((0, 0, 10.5))
        mid, d = (p0 + p1) / 2, (p1 - p0)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.18, depth=d.length, vertices=12, location=mid)
        leg = bpy.context.object
        leg.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        leg.data.materials.append(steel)
        leg.parent = head
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=1.6, radius2=0.6, depth=1.6, location=(0, 0, 11.0))
    sub = bpy.context.object
    sub.data.materials.append(white)
    sub.parent = head
    ped.parent = root
    head.parent = root
    root.location = (0, 0, 0)
    # high in the darkening sky, the capsule's tiny glowing streak (no signal while it lasts)
    bpy.ops.mesh.primitive_cylinder_add(radius=60.0, depth=9000.0, vertices=12)
    streak = bpy.context.object
    streak.location = (9000.0, 52000.0, 30000.0)
    streak.rotation_euler = (math.radians(80), 0, math.radians(-50))
    streak.data.materials.append(c.mat("Streak", (0, 0, 0), emit=(1.0, 0.5, 0.2), strength=40.0))
    c.bloom(sc, threshold=1.5, strength=0.3, size=0.6)
    return {"cam": camob}


def place(ctx, st):
    ca, cb, ex = CAMS["dish"]
    c.apply_cam(ctx["cam"], c.lerp_cam(ca, cb, st["u"]), clip=(0.5, 2.0e5))
    return {}
