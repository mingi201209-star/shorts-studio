"""Long-form 2 set "cabin": inside Orion's crew module (simplified): the cone-shaped cabin, four seats (two in front, two behind and
lower), the crew lying on their backs with the heat shield behind them, the glass-cockpit screens dark, the side windows; in the
commander's seat Artemis I's manikin in an orange Orion Crew Survival System suit and helmet, sensors under the headrest and behind the
seat. During entry the windows glow orange and the cabin shakes."""
from __future__ import annotations

import math

import bpy
from mathutils import Vector

from benchmarks.identity import dummy
from benchmarks.lf02_moon import common as c

EXPOSURE = 0.3
SEATS = [Vector((-0.55, 0.35, 0.65)), Vector((0.55, 0.35, 0.65)), Vector((-0.55, -0.55, 0.35)), Vector((0.55, -0.55, 0.35))]
CAMS = {
    "empty": (c.cam((0.75, -1.05, 1.9), (-0.1, 0.3, 0.6), 20.0), c.cam((0.65, -0.95, 1.85), (-0.1, 0.3, 0.6), 20.0), {"manikin": False, "out": "space"}),
    "manikin": (c.cam((0.8, 1.05, 1.55), (-0.55, 0.3, 0.95), 22.0), c.cam((0.7, 0.95, 1.5), (-0.55, 0.3, 0.95), 22.0), {"manikin": True, "out": "space"}),
    "close": (c.cam((0.05, 0.95, 1.6), (-0.55, 0.25, 1.15), 32.0, 2.8), c.cam((-0.02, 0.88, 1.56), (-0.55, 0.25, 1.15), 32.0, 2.8), {"manikin": True, "out": "space", "shake": 0.004}),
    "glow": (c.cam((0.85, 1.0, 1.6), (-0.55, 0.3, 0.95), 20.0), c.cam((0.78, 0.92, 1.55), (-0.55, 0.3, 0.95), 20.0), {"manikin": True, "out": "plasma", "shake": 0.006}),
    "four_seats": (c.cam((0.0, 1.1, 2.0), (0.0, -0.3, 0.45), 18.0), c.cam((0.0, 1.0, 1.95), (0.0, -0.3, 0.45), 18.0), {"manikin": False, "out": "space"}),
}


def _seat(at):
    m = c.mat("Seat", (0.22, 0.23, 0.25), rough=0.6)
    fr = c.mat("Seat frame", (0.5, 0.5, 0.52), rough=0.35, metal=0.9)
    parts = []
    for loc, sc, rot in (((0, 0, 0), (0.55, 0.55, 0.08), 0.0), ((0, -0.32, 0.36), (0.55, 0.08, 0.75), -0.35), ((0, -0.48, 0.82), (0.32, 0.08, 0.28), -0.35)):
        bpy.ops.mesh.primitive_cube_add(size=1.0)
        o = bpy.context.object
        o.scale = sc
        o.rotation_euler = (rot, 0, 0)
        o.location = at + Vector(loc)
        bpy.ops.object.modifier_add(type="BEVEL")
        o.modifiers[-1].width, o.modifiers[-1].segments = 0.03, 3
        o.data.materials.append(m)
        parts.append(o)
    for dx in (-0.25, 0.25):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.025, depth=0.7, location=at + Vector((dx, -0.1, -0.35)))
        o = bpy.context.object
        o.data.materials.append(fr)
        parts.append(o)
    return parts


def build(sc, camob):
    sc.world = bpy.data.worlds.new("Cabin")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.0, 0.0, 0.0, 1)
    wall = c.mat("Cabin wall", (0.72, 0.72, 0.7), rough=0.6)
    nt = wall.node_tree
    br = nt.nodes.new("ShaderNodeTexBrick")                        # closeout panels and their seams
    br.inputs["Scale"].default_value = 3.0
    br.inputs["Mortar Size"].default_value = 0.01
    br.inputs["Color1"].default_value = (0.72, 0.72, 0.7, 1)
    br.inputs["Color2"].default_value = (0.66, 0.66, 0.64, 1)
    br.inputs["Mortar"].default_value = (0.3, 0.3, 0.3, 1)
    nt.links.new(br.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=2.45, radius2=1.25, depth=3.1, location=(0, 0, 1.35), end_fill_type="NOTHING")
    shell = bpy.context.object
    shell.name = "Cabin shell"
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.flip_normals()
    bpy.ops.object.mode_set(mode="OBJECT")
    shell.data.materials.append(wall)
    bpy.ops.mesh.primitive_circle_add(vertices=64, radius=2.45, fill_type="NGON", location=(0, 0, -0.2))
    floor = bpy.context.object
    floor.data.materials.append(c.mat("Cabin floor", (0.3, 0.3, 0.31), rough=0.7))
    parts = [shell, floor]
    for s in SEATS:
        parts += _seat(s)
    scr = c.mat("Screen", (0.01, 0.01, 0.012), rough=0.08, emit=(0.15, 0.3, 0.45), strength=0.4)
    for k, dx in enumerate((-0.6, 0.0, 0.6)):                      # the three glass-cockpit screens, overhead in front of seats 1-2
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(dx, 0.75, 1.85))
        o = bpy.context.object
        o.scale = (0.42, 0.03, 0.3)
        o.rotation_euler = (math.radians(-35), 0, 0)
        o.data.materials.append(scr)
        parts.append(o)
    win_mat = c.mat("Window", (0, 0, 0), emit=(1.0, 0.45, 0.12), strength=0.0)
    wins = []
    for a in (30, 150):                                            # side windows, through the cone
        r = math.radians(a)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.16, depth=0.05, vertices=32, location=(1.55 * math.cos(r), 1.72 * math.sin(r), 1.55))
        o = bpy.context.object
        o.rotation_euler = Vector((math.cos(r), math.sin(r), 0.55)).to_track_quat("Z", "Y").to_euler()
        o.data.materials.append(win_mat)
        wins.append(o)
    # the manikin: the channel dummy's body in an orange suit with a helmet
    man = dummy.build("Manikin")
    suit = c.mat("Survival suit", (0.85, 0.28, 0.04), rough=0.75)
    nt = suit.node_tree
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 40.0
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.15
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], nt.nodes["Principled BSDF"].inputs["Normal"])
    for o in man["parts"]:
        if o.type == "MESH" and "eye" not in o.name and "target" not in o.name:
            o.data.materials.clear()
            o.data.materials.append(suit)
        elif "target" in o.name:
            o.hide_render = True
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.175, location=(0, 0.02, 0.11))
    helm = bpy.context.object
    helm.name = "Helmet"
    helm.parent = man["head"]
    helm.data.materials.append(c.mat("Helmet visor", (0.06, 0.05, 0.03), rough=0.05, metal=0.9))
    man["root"].rotation_euler = (math.radians(-35), 0, 0)                # lying back in the seat
    man["root"].location = SEATS[0] + Vector((0, -0.05, 0.25))
    sens = []
    for loc in ((-0.55, 0.0, 1.27), (-0.55, -0.08, 0.6)):          # the acceleration sensors: under the headrest, behind the seat
        bpy.ops.mesh.primitive_cube_add(size=0.09, location=loc)
        o = bpy.context.object
        o.data.materials.append(c.mat("Sensor box", (0.6, 0.6, 0.62), rough=0.3, metal=0.8))
        sens.append(o)
    lights = []
    for loc in ((0.0, 0.0, 2.3), (0.9, -0.9, 1.9)):
        bpy.ops.object.light_add(type="AREA", location=loc)
        lp = bpy.context.object
        lp.data.size, lp.data.energy, lp.data.color = 0.8, 120.0, (0.95, 0.97, 1.0)
        lp.rotation_euler = (math.pi, 0, 0)
        lights.append(lp)
    glows = []
    for w in wins:
        bpy.ops.object.light_add(type="POINT", location=w.location * 0.92)
        g = bpy.context.object
        g.data.color, g.data.shadow_soft_size = (1.0, 0.5, 0.15), 0.15
        glows.append(g)
    c.bloom(sc, threshold=1.0, strength=0.2, size=0.5)
    return {"cam": camob, "man": man, "helm": helm, "sens": sens, "wins": wins, "win_mat": win_mat, "glows": glows, "lights": lights}


def place(ctx, st):
    ca, cb, ex = CAMS[st["kind"]]
    t = st["film_t"]
    c.show(ctx["man"]["parts"] + [ctx["helm"]], ex["manikin"])
    plasma = ex["out"] == "plasma"
    flick = 0.8 + 0.2 * math.sin(23.0 * t) * math.sin(7.0 * t + 1.0)
    em = ctx["win_mat"].node_tree.nodes["Principled BSDF"]
    em.inputs["Emission Strength"].default_value = 14.0 * flick if plasma else 0.0
    for g in ctx["glows"]:
        g.data.energy = 60.0 * flick if plasma else 0.0
    for lp in ctx["lights"]:
        lp.data.energy = 60.0 if plasma else 120.0
    shake = ex.get("shake", 0.0)
    c.apply_cam(ctx["cam"], c.lerp_cam(ca, cb, st["u"]), clip=(0.01, 100.0), shake=c.jitter(t, shake) if shake else None)
    return {"manikin": ex["manikin"], "outside": ex["out"]}
