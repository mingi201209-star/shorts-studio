"""EP.44 additions to the pad set for the film after the opening (Blender only): an Olympic pool (50 m x 25 m x 2 m, 2,500 cubic
metres) with the deluge's 400,000 gallons (1,514 cubic metres) in it, 61% full: the comparison for "more than half an Olympic pool";
and Bumper on a bench at the viewing spot three miles from the pad. No text anywhere."""
from __future__ import annotations

import math

import bpy
from mathutils import Vector

from benchmarks.identity import dummy
from benchmarks.launch_deluge import launch_motion as m
from benchmarks.launch_deluge import launch_film_timeline as ftl
from benchmarks.lf02_moon import common as c

POOL = (50.0, 25.0, 2.0)
GALLON_M3 = 0.003785411784


def pool_fill() -> float:
    return m.WATER_GALLONS * GALLON_M3 / (POOL[0] * POOL[1] * POOL[2])


def _box(name, centre, size, mt, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=centre)
    o = bpy.context.object
    o.name = name
    o.scale = size
    if bevel:
        bv = o.modifiers.new("Bevel", "BEVEL")
        bv.width, bv.segments = bevel, 2
    o.data.materials.append(mt)
    return o


def pool():
    """An above-ground Olympic pool: concrete outside, white tile inside, the lane lines on the floor, the water 61% up."""
    L, W, D = POOL
    x0, y0 = ftl.POOL_AT
    z0 = ftl.GROUND_Z
    concrete = c.mat("Pool concrete", (0.55, 0.54, 0.5), rough=0.8)
    tile = c.mat("Pool tile", (0.82, 0.86, 0.88), rough=0.15)
    nt = tile.node_tree
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value = 40.0
    br.inputs["Mortar Size"].default_value = 0.02
    br.inputs["Color1"].default_value = (0.82, 0.86, 0.88, 1)
    br.inputs["Color2"].default_value = (0.78, 0.83, 0.86, 1)
    br.inputs["Mortar"].default_value = (0.5, 0.55, 0.58, 1)
    nt.links.new(br.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    lane = c.mat("Lane line", (0.02, 0.05, 0.2), rough=0.2)
    wall = 0.6
    parts = [_box("Pool floor", (x0, y0, z0 + 0.15), (L + 2 * wall, W + 2 * wall, 0.3), tile)]
    for sx in (-1, 1):
        parts.append(_box("Pool wall", (x0 + sx * (L / 2 + wall / 2), y0, z0 + 0.3 + D / 2 + 0.1), (wall, W + 2 * wall, D + 0.2), concrete, 0.05))
    for sy in (-1, 1):
        parts.append(_box("Pool wall", (x0, y0 + sy * (W / 2 + wall / 2), z0 + 0.3 + D / 2 + 0.1), (L, wall, D + 0.2), concrete, 0.05))
    for k in range(8):                                          # eight lanes: the dark lines down the middle of each
        y = y0 - W / 2 + 2.5 + 2.5 * (k + 0.5) - 1.25
        parts.append(_box("Lane line", (x0, y, z0 + 0.31), (L - 4.0, 0.25, 0.01), lane))
    water = bpy.data.materials.new("Pool water")
    water.use_nodes = True
    b = water.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.35, 0.75, 0.85, 1)
    b.inputs["Roughness"].default_value = 0.02
    b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["IOR"].default_value = 1.33
    nz = water.node_tree.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3.0
    bp = water.node_tree.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.08
    water.node_tree.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    water.node_tree.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    vol = water.node_tree.nodes.new("ShaderNodeVolumeAbsorption")
    vol.inputs["Color"].default_value = (0.4, 0.8, 0.85, 1)
    vol.inputs["Density"].default_value = 0.15
    water.node_tree.links.new(vol.outputs[0], water.node_tree.nodes["Material Output"].inputs["Volume"])
    h = D * pool_fill()
    parts.append(_box("Pool water", (x0, y0, z0 + 0.3 + h / 2), (L - 0.02, W - 0.02, h), water))
    for o in parts:
        o.hide_render = True
    return parts


def viewer():
    """Bumper on a bench at the viewing spot, facing the pad."""
    vx, vy = ftl.VIEW_AT
    z = ftl.GROUND_Z
    wood = c.mat("Bench wood", (0.3, 0.2, 0.12), rough=0.7)
    steel = c.mat("Bench steel", (0.2, 0.2, 0.21), rough=0.4, metal=0.8)
    face = math.atan2(-vx, -vy)                                 # toward the pad (the origin)
    parts = []
    fwd = Vector((math.sin(face), math.cos(face), 0.0))
    side = Vector((fwd.y, -fwd.x, 0.0))
    seat = _box("Bench seat", Vector((vx, vy, z + 0.45)) - fwd * 0.05, (1.8, 0.4, 0.06), wood, 0.01)
    seat.rotation_euler = (0, 0, -face)
    parts.append(seat)
    for s in (-0.8, 0.8):
        leg = _box("Bench leg", Vector((vx, vy, z + 0.22)) + side * s, (0.06, 0.4, 0.44), steel)
        leg.rotation_euler = (0, 0, -face)
        parts.append(leg)
    grass = c.mat("Viewing grass", (0.05, 0.09, 0.03), rough=0.9)
    bpy.ops.mesh.primitive_circle_add(vertices=48, radius=40.0, fill_type="NGON", location=(vx, vy, z + 0.01))
    g = bpy.context.object
    g.data.materials.append(grass)
    parts.append(g)
    b = dummy.build("Bumper")
    b["root"].location = (vx, vy, z + 0.45 + 0.19)
    b["root"].rotation_euler = (0, 0, -face)
    dummy.pose(b, seated=True)
    return {"parts": parts, "bumper": b}


def place_viewer(v, st, on: bool):
    c.show(v["parts"] + v["bumper"]["parts"], on)
    if not on:
        return {}
    fine = ftl.word_at(8, "i'm")
    up = min(1.0, max(0.0, (st["film_t"] - fine + 0.25) / 0.35))
    dummy.pose(v["bumper"], lean=0.0, thumbs_up=up, seated=True)
    return {"bumper": "thumbs_up" if up >= 1.0 else ("raising" if up > 0 else "watching"), "thumbs_up": round(up, 3)}
