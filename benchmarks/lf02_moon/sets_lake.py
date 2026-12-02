"""Long-form 2 set "lake": a flat stone skipping across a calm lake in late-afternoon light, low over the water: each touch a small
splash and a ring spreading on the surface, each hop a little shorter. Hills on the far shore."""
from __future__ import annotations

import math

import bpy
from mathutils import Vector

from benchmarks.lf02_moon import common as c

EXPOSURE = -1.5
HOPS = [(0.0, 0.0), (0.42, 3.0), (0.78, 5.4), (1.08, 7.2), (1.32, 8.5)]   # (time of each touch, distance)
CAMS = {"skip": (c.cam((3.6, -1.6, 0.3), (3.0, 3.0, 0.05), 30.0), c.cam((3.8, -1.4, 0.3), (3.4, 3.4, 0.05), 30.0), {})}


def build(sc, camob):
    c.sky(sc, 14.0, 250.0, strength=0.2)
    c.sun_lamp(14.0, 250.0, 3.5, colour=(1.0, 0.85, 0.65))
    water, md = c.ocean("Lake", 60.0, 0.06, choppiness=0.4, resolution=10, colour=(0.02, 0.05, 0.06))
    md.repeat_x = md.repeat_y = 8
    water.location = (-200.0, -200.0, 0.0)
    md.wind_velocity = 2.0
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, 900, 0))
    hills = bpy.context.object
    hills.scale = (2400, 600, 1)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.subdivide(number_cuts=120)
    bpy.ops.object.mode_set(mode="OBJECT")
    tex = bpy.data.textures.new("Hills", "CLOUDS")
    tex.noise_scale = 0.35
    dm = hills.modifiers.new("Hills", "DISPLACE")
    dm.texture, dm.strength, dm.texture_coords = tex, 120.0, "LOCAL"
    hills.data.materials.append(c.mat("Far hills", (0.06, 0.09, 0.05), rough=0.9))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=32, ring_count=16)
    stone = bpy.context.object
    stone.scale = (0.06, 0.045, 0.012)
    sm = c.mat("Stone", (0.22, 0.21, 0.2), rough=0.7)
    nz = sm.node_tree.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 30.0
    bp = sm.node_tree.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.3
    sm.node_tree.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    sm.node_tree.links.new(bp.outputs["Normal"], sm.node_tree.nodes["Principled BSDF"].inputs["Normal"])
    stone.data.materials.append(sm)
    rings, splashes = [], []
    rm = c.mat("Ripple", (0.5, 0.55, 0.58), rough=0.1)
    for k in range(len(HOPS)):
        bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.012, major_segments=96, minor_segments=6)
        r = bpy.context.object
        r.data.materials.append(rm)
        rings.append(r)
        bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.08, radius2=0.01, depth=0.18, end_fill_type="NOTHING")
        s = bpy.context.object
        s.data.materials.append(c.mat("Splash", (0.85, 0.9, 0.92), rough=0.15))
        splashes.append(s)
    return {"cam": camob, "md": md, "stone": stone, "rings": rings, "splashes": splashes}


def place(ctx, st):
    ca, cb, ex = CAMS["skip"]
    t, u = st["shot_t"] * 0.75, st["u"]                            # a little slowed, so each touch reads
    ctx["md"].time = st["film_t"] * 0.5
    t0 = 0.4
    tt = t - t0
    direction = Vector((0.55, 0.83, 0.0)).normalized()
    pos = Vector((0.0, 0.0, 0.25 + 0.2 * max(0.0, -tt)))
    if tt >= 0:
        for k in range(len(HOPS) - 1):
            (ta, da), (tb, db) = HOPS[k], HOPS[k + 1]
            if ta <= tt < tb:
                w = (tt - ta) / (tb - ta)
                h = 4 * 0.12 * (tb - ta) * w * (1 - w)
                pos = direction * (da + (db - da) * w) + Vector((0, 0, 0.01 + h))
                break
        else:
            pos = direction * (HOPS[-1][1] + 0.4 * min(1.0, tt - HOPS[-1][0])) + Vector((0, 0, -0.05 * (tt - HOPS[-1][0])))
    else:
        pos = direction * (2.0 * tt) + Vector((0, 0, 0.012 - 0.3 * tt))
    ctx["stone"].location = pos
    ctx["stone"].rotation_euler = (0.08, 0.05, 25.0 * st["shot_t"])
    for k, (r, s) in enumerate(zip(ctx["rings"], ctx["splashes"])):
        ta, da = HOPS[k]
        age = tt - ta
        on = age >= 0
        r.hide_render = not on
        s.hide_render = not (0 <= age < 0.35)
        if on:
            p = direction * da
            rad = 0.05 + 0.5 * age
            r.location = (p.x, p.y, 0.012)
            r.scale = (rad, rad, max(0.2, 1.0 - age / 2.5))
            s.location = (p.x, p.y, 0.06)
            s.scale = (1.0 + 2 * age, 1.0 + 2 * age, max(0.01, 1.0 - age / 0.35))
    c.apply_cam(ctx["cam"], c.lerp_cam(ca, cb, u), clip=(0.02, 5000.0))
    return {"stone": [round(v, 3) for v in pos]}
