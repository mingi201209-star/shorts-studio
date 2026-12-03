"""EP.47 scene parts (Blender only), detailed from the start. No text anywhere (no signs, plates or numbers).
- a suburban street at dusk: wet asphalt (glossy patches, puddles) with its lines, a gravel verge, a raised sidewalk with its curb,
  lawns, a row of houses with warm lit windows, trees, a line of street lights glowing;
- the pole the car hits: a post-top street light, a galvanised steel pole 254 mm across on a concrete footing, its lantern lit;
- the car's extras: a side curtain airbag (a white cushion along the roof rail, which the renderer drops down by the model's fill)
  and the burst side-window glass (small cubes flung off at the hit).
All lengths in metres; the pole stands at the origin; the road runs along y on the +x side of it."""
from __future__ import annotations

import math
import random

import bpy

from benchmarks.reentry_shield import film_dress as fd
from benchmarks.road_safety import render_jersey_barrier as base
from benchmarks.side_pole import pole_motion as m

material, cube = base.material, base.cube
ROAD_X = (0.35, 7.6)
BURST_S = 0.004                                  # the side windows burst a few ms after the door meets the pole


def _cyl(name, r, depth, loc, rot, mat, verts=24):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(mat)
    o.data.shade_smooth()
    return o


def _wet_asphalt():
    mt = material("Wet asphalt", (0.05, 0.05, 0.055), rough=0.5)
    base.asphalt_grain(mt)
    nt = mt.node_tree
    b = nt.nodes["Principled BSDF"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.35
    nz.inputs["Detail"].default_value = 4.0
    nt.links.new(geo.outputs["Position"], nz.inputs["Vector"])
    rr = nt.nodes.new("ShaderNodeMapRange")                     # puddles: mirror-glossy where the noise is high
    rr.inputs["From Min"].default_value, rr.inputs["From Max"].default_value = 0.5, 0.58
    rr.inputs["To Min"].default_value, rr.inputs["To Max"].default_value = 0.45, 0.04
    nt.links.new(nz.outputs["Fac"], rr.inputs["Value"])
    nt.links.new(rr.outputs["Result"], b.inputs["Roughness"])
    return mt


def _window_mat():
    mt = material("Lit window", (1.0, 0.72, 0.4), rough=0.3, emission=4.0)
    return mt


def lantern_pole(name="Lantern pole"):
    """The pole the car hits: a post-top street light (a 254 mm galvanised steel pole 4.4 m tall on a concrete footing, a lantern on
    top), so nothing hangs over the car when it is seen from above."""
    galv = fd._bump_mat(f"{name} galvanised", (0.55, 0.56, 0.55), 0.42, 60.0, 0.05, metal=0.9)
    dark = fd._bump_mat(f"{name} cast iron", (0.05, 0.05, 0.05), 0.5, 40.0, 0.1, metal=0.6)
    conc = fd._bump_mat(f"{name} concrete", (0.45, 0.44, 0.42), 0.85, 40.0, 0.2)
    lamp = material(f"{name} lamp", (1.0, 0.78, 0.5), rough=0.3, emission=30.0)
    H = 4.4
    P = [_cyl(f"{name} pole", m.POLE_D / 2, H, (0, 0, H / 2), (0, 0, 0), galv, 40),
         _cyl(f"{name} footing", 0.3, 0.12, (0, 0, 0.06), (0, 0, 0), conc, 32),
         _cyl(f"{name} base collar", 0.17, 0.5, (0, 0, 0.37), (0, 0, 0), dark, 32),
         _cyl(f"{name} top collar", 0.15, 0.12, (0, 0, H + 0.06), (0, 0, 0), dark, 24),
         _cyl(f"{name} lantern glass", 0.2, 0.55, (0, 0, H + 0.4), (0, 0, 0), lamp, 6),
         _cyl(f"{name} lantern cap", 0.3, 0.1, (0, 0, H + 0.72), (0, 0, 0), dark, 6)]
    bpy.ops.object.light_add(type="POINT", location=(0, 0, H + 0.4))
    pt = bpy.context.object
    pt.data.energy = 900.0
    pt.data.color = (1.0, 0.78, 0.5)
    pt.data.shadow_soft_size = 0.2
    P.append(pt)
    return P


def pole(at=(0.0, 0.0), name="Street light", main=True):
    galv = fd._bump_mat(f"{name} galvanised", (0.55, 0.56, 0.55), 0.42, 60.0, 0.05, metal=0.9)
    conc = fd._bump_mat(f"{name} concrete", (0.45, 0.44, 0.42), 0.85, 40.0, 0.2)
    lamp = material(f"{name} lamp", (1.0, 0.78, 0.5), rough=0.3, emission=25.0)
    x, y = at
    P = [_cyl(f"{name} pole", 0.11, 8.5, (x, y, 4.25), (0, 0, 0), galv, 32),
         _cyl(f"{name} footing", 0.3, 0.12, (x, y, 0.06), (0, 0, 0), conc, 32)]
    P.append(_cyl(f"{name} arm", 0.05, 2.4, (x + 1.1, y, 8.35), (0, math.radians(80), 0), galv, 16))
    P.append(cube(f"{name} head", (x + 2.3, y, 8.18), (0.7, 0.32, 0.12), galv))
    P.append(cube(f"{name} lens", (x + 2.3, y, 8.11), (0.6, 0.26, 0.02), lamp))
    bpy.ops.object.light_add(type="SPOT", location=(x + 2.3, y, 8.0))
    sp = bpy.context.object
    sp.data.energy = 3500.0 if main else 2500.0
    sp.data.color = (1.0, 0.8, 0.55)
    sp.data.spot_size = math.radians(120)
    sp.data.spot_blend = 0.6
    sp.data.shadow_soft_size = 0.3
    P.append(sp)
    return P


def street(seed=47):
    rng = random.Random(seed)
    asphalt = _wet_asphalt()
    paint = material("Road paint", (0.85, 0.85, 0.82), rough=0.45)
    yellow = material("Centre line", (0.8, 0.6, 0.08), rough=0.45)
    gravel = fd._bump_mat("Verge gravel", (0.22, 0.21, 0.19), 0.85, 120.0, 0.3)
    walk = fd._bump_mat("Sidewalk", (0.42, 0.41, 0.39), 0.75, 8.0, 0.1)
    grass = fd._bump_mat("Lawn", (0.08, 0.13, 0.04), 0.85, 30.0, 0.3)
    wall = fd._bump_mat("House siding", (0.55, 0.5, 0.44), 0.7, 4.0, 0.15)
    roof = fd._bump_mat("Roof shingles", (0.12, 0.1, 0.09), 0.85, 20.0, 0.3)
    win = _window_mat()
    tree_m = fd._bump_mat("Tree crowns", (0.04, 0.07, 0.03), 0.9, 4.0, 0.5)
    trunk_m = material("Tree trunks", (0.1, 0.08, 0.06), rough=0.9)
    P = [cube("Road", ((ROAD_X[0] + ROAD_X[1]) / 2, 0, -0.03), (ROAD_X[1] - ROAD_X[0], 400, 0.06), asphalt)]
    P.append(cube("Edge line", (ROAD_X[0] + 0.25, 0, 0.002), (0.12, 400, 0.004), paint))
    for k in range(60):                                         # dashed centre line
        P.append(cube(f"Centre dash {k}", ((ROAD_X[0] + ROAD_X[1]) / 2, -200 + k * 7.0, 0.002), (0.12, 3.0, 0.004), yellow))
    P.append(cube("Verge", (-0.4, 0, -0.04), (1.6, 400, 0.08), gravel))
    P.append(cube("Curb", (-1.25, 0, 0.06), (0.15, 400, 0.15), walk))
    P.append(cube("Sidewalk", (-2.3, 0, 0.065), (1.95, 400, 0.13), walk))
    for k in range(80):                                         # sidewalk joints
        P.append(cube(f"Joint {k}", (-2.3, -200 + k * 1.5 + 0.75, 0.131), (1.95, 0.012, 0.002), gravel))
    P.append(cube("Lawns", (-14.0, 0, -0.02), (21.5, 400, 0.1), grass))
    P.append(cube("Far verge", (ROAD_X[1] + 20.0, 0, -0.02), (40.0, 400, 0.1), grass))
    for k in range(9):                                          # houses behind the lawns, lit windows
        y = -60 + k * 15.0 + rng.uniform(-2, 2)
        x = -16.0 - rng.uniform(0, 3)
        w, d, h = rng.uniform(9, 12), rng.uniform(8, 10), rng.uniform(3.0, 3.4)
        P.append(cube(f"House {k}", (x, y, h / 2), (d, w, h), wall))
        r = cube(f"Roof {k}", (x, y, h + 1.0), (d * 0.75, w + 0.3, d * 0.75), roof)
        r.rotation_euler = (0, math.radians(45), 0)
        r.scale = (0.62, 1.0, 0.62)
        P.append(r)
        for j in range(3):
            if rng.random() < 0.8:
                P.append(cube(f"Window {k} {j}", (x + d / 2 + 0.01, y - w / 3 + j * w / 3, 1.5), (0.02, 1.2, 1.0), win))
    for k in range(40):
        sx = -1 if k % 2 else 1
        y = -80 + k * 6.0 + rng.uniform(-2, 2)
        x = (-6.5 - rng.uniform(0, 5)) if sx < 0 else (ROAD_X[1] + 4 + rng.uniform(0, 10))
        h = rng.uniform(5, 9)
        bpy.ops.mesh.primitive_ico_sphere_add(radius=1.0, subdivisions=3, location=(x, y, h * 0.62))
        cr = bpy.context.object
        cr.scale = (rng.uniform(1.8, 3.0), rng.uniform(1.8, 3.0), h * 0.4)
        cr.data.materials.append(tree_m)
        P.append(cr)
        P.append(_cyl(f"Trunk {k}", 0.18, h * 0.5, (x, y, h * 0.25), (0, 0, 0), trunk_m, 10))
    P += lantern_pole()
    P += pole((0.0, 14.0), "Street light", True)                 # the next light up the street lights the scene from over the road
    for k, y in enumerate((-22.0, 50.0, 86.0)):
        P += pole((0.0, y), f"Street light {k}", False)
    return P


def curtain():
    """The side curtain airbag (car frame): a pleated white cushion along the left roof rail, from the A- to the C-pillar."""
    fab = fd._bump_mat("Airbag nylon", (0.86, 0.86, 0.84), 0.55, 90.0, 0.25)
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    o = bpy.context.object
    o.name = "Curtain airbag"
    o.data.materials.append(fab)
    o.dimensions = (0.09, 1.6, 0.42)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bev = o.modifiers.new("Puff", "BEVEL")
    bev.width, bev.segments = 0.035, 4
    o.modifiers.new("Smooth", "SUBSURF").levels = 1
    o.hide_render = True
    return o


def shards(seed=4747):
    rng = random.Random(seed)
    glass = material("Side glass bits", (0.85, 0.9, 0.92), rough=0.05)
    glass.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 0.85
    out = []
    for k in range(70):
        s = rng.uniform(0.008, 0.02)
        bpy.ops.mesh.primitive_cube_add(size=s)
        o = bpy.context.object
        o.data.materials.append(glass)
        o.hide_render = True
        o["seed"] = (rng.uniform(-0.9, 0.7), rng.uniform(0.85, 1.15), rng.uniform(-1.0, 1.0), rng.uniform(0.5, 2.5), rng.uniform(-1, 1),
                     rng.uniform(0, 6.28))
        out.append(o)
    return out


def place_shards(pieces, t: float, at_y: float, x0: float = 0.3):
    """The burst side windows: bits leave the window line at the pole, on toward -x with the car and up, then land and stay."""
    for o in pieces:
        y0, z0, side, spd, back, spin = o["seed"]
        if t <= BURST_S:
            o.hide_render = True
            continue
        o.hide_render = False
        tt = t - BURST_S
        v = 2.0 * spd
        vx, vy, vz = -abs(v) * 0.6 + 0.8 * back, v * side * 0.7, v * 0.5
        land = (vz + math.sqrt(vz * vz + 2 * m.G * z0)) / m.G       # when it reaches the road
        if tt < land:
            z = z0 + vz * tt - 0.5 * m.G * tt * tt
            k = 1.0
        else:                                                       # landed: slides a little, then lies still
            z = 0.004
            k = 1.0 + 0.25 * min(1.0, (tt - land) / 0.3)
        tx = min(tt, land) * k
        o.location = (x0 + vx * tx, at_y + y0 + vy * tx, z)
        sp = min(tt, land)
        o.rotation_euler = (spin + 9 * sp, spin * 0.5 + 7 * sp, spin)
