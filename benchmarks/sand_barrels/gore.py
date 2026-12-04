"""EP.50 scene parts (Blender only), detailed from the start. No text anywhere (no signs, plates or numbers).
- a highway exit's gore: the through lanes at -x and the exit ramp at +x splitting round a painted gore (white chevrons) that ends at a
  concrete overpass pier; the overpass deck crosses above; jersey barriers, a grass verge, light poles and trees beyond;
- the crash cushion in front of the pier: rows of yellow plastic sand barrels with black lids, light in front and heavy at the back,
  each with its sand inside (seen when a shell bursts), and the drifts the sand leaves on the road.
All lengths in metres; the array's first face is y = 0 and its axis x = 0; the car comes from -y."""
from __future__ import annotations

import math
import random

import bpy

from benchmarks.reentry_shield import film_dress as fd
from benchmarks.road_safety import render_jersey_barrier as base
from benchmarks.sand_barrels import barrels_motion as m

material, cube = base.material, base.cube


def _cyl(name, r, depth, loc, mat, verts=32, rot=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(mat)
    return o


def _smooth(o):
    for p in o.data.polygons:
        p.use_smooth = True


def _lumpy(o, k=0, strength=0.12):
    """Heaped sand is never smooth: a cloud-noise displacement over a finely divided mound."""
    tx = bpy.data.textures.new(f"Sand lumps {k}", "CLOUDS")
    tx.noise_scale = 0.35
    d = o.modifiers.new("Lumps", "DISPLACE")
    d.texture, d.strength, d.mid_level = tx, strength, 0.5
    d.texture_coords = "GLOBAL"


def sand_mat():
    mt = fd._bump_mat("Barrel sand", (0.44, 0.33, 0.2), 0.95, 220.0, 0.8)
    return mt


def scene(seed=50):
    rng = random.Random(seed)
    asphalt = material("Highway asphalt", (0.07, 0.07, 0.072), rough=0.75)
    base.asphalt_grain(asphalt)
    white = material("Lane paint", (0.86, 0.86, 0.83), rough=0.45)
    worn = material("Worn gore paint", (0.55, 0.55, 0.53), rough=0.6)
    concrete = fd._bump_mat("Pier concrete", (0.5, 0.49, 0.46), 0.85, 18.0, 0.35)
    deck_m = fd._bump_mat("Overpass deck", (0.44, 0.43, 0.41), 0.85, 10.0, 0.3)
    grass = fd._bump_mat("Verge grass", (0.12, 0.17, 0.05), 0.9, 40.0, 0.6)
    tree_m = fd._bump_mat("Verge tree crowns", (0.07, 0.13, 0.04), 0.9, 4.0, 0.5)
    trunk_m = material("Verge tree trunks", (0.12, 0.09, 0.06), rough=0.9)
    steel = material("Light pole steel", (0.55, 0.56, 0.58), metal=0.85, rough=0.35)
    rail_m = material("Guard rail", (0.62, 0.63, 0.65), metal=0.9, rough=0.3)
    P = [cube("Highway", (0.0, 0.0, -0.02), (40.0, 400.0, 0.04), asphalt),
         cube("Verge left", (-45.0, 0.0, -0.03), (50.0, 400.0, 0.04), grass),
         cube("Verge right", (45.0, 0.0, -0.03), (50.0, 400.0, 0.04), grass)]
    # lanes: through lanes at x < -3, the ramp at x > 3; the gore's two edge lines meet ahead of the array
    for k in range(60):
        y = -200.0 + k * 9.0
        for x in (-6.6, -10.2, 6.8):
            P.append(cube(f"Lane dash {k} {x}", (x, y, 0.001), (0.14, 3.0, 0.004), white))
    for side in (-1, 1):
        x0, y0, x1, y1 = side * 0.2, -45.0, side * 2.6, m.PIER_Y
        L = math.hypot(x1 - x0, y1 - y0)
        o = cube(f"Gore edge {side}", ((x0 + x1) / 2, (y0 + y1) / 2, 0.001), (0.18, L, 0.004), white)
        o.rotation_euler = (0.0, 0.0, math.atan2(-(x1 - x0), y1 - y0))
        P.append(o)
        P.append(cube(f"Road edge {side}", (side * 13.6, 0.0, 0.001), (0.16, 400.0, 0.004), white))
    for k in range(9):                                                 # the gore's chevrons, pointing at the traffic
        y = -40.0 + k * 4.2
        w = 0.2 + 2.4 * (y + 45.0) / (m.PIER_Y + 45.0)
        for side in (-1, 1):
            o = cube(f"Chevron {k} {side}", (side * w * 0.3, y + 0.5, 0.0015), (0.3, w * 0.8, 0.004), worn)
            o.rotation_euler = (0.0, 0.0, side * math.radians(55.0))
            P.append(o)
    # the pier and the overpass
    PY = m.PIER_Y
    pier = cube("Pier", (0.0, PY + 0.75, 2.9), (1.4, 1.5, 5.8), concrete)
    P.append(pier)
    P.append(cube("Pier footing", (0.0, PY + 0.75, 0.15), (2.4, 2.2, 0.3), concrete))
    P.append(cube("Overpass deck", (0.0, PY + 0.75, 6.35), (80.0, 11.0, 1.1), deck_m))
    P.append(cube("Overpass parapet near", (0.0, PY - 4.6, 7.25), (80.0, 0.3, 0.7), concrete))
    P.append(cube("Overpass parapet far", (0.0, PY + 6.1, 7.25), (80.0, 0.3, 0.7), concrete))
    for sx in (-18.0, 18.0):
        P.append(cube(f"Abutment {sx}", (sx * 1.25, PY + 0.75, 2.9), (3.0, 11.0, 5.8), concrete))
        for k in range(10):
            P.append(cube(f"Bearing {sx} {k}", (sx * 0.55 + k * 0.9 - 4.0, PY + 0.75, 5.75), (0.3, 0.6, 0.1), concrete))
    P.append(cube("Pier cap", (0.0, PY + 0.75, 5.62), (9.0, 1.7, 0.6), concrete))
    # guard rails along both edges, light poles and trees
    for side in (-1, 1):
        P.append(cube(f"Rail {side}", (side * 14.4, 0.0, 0.62), (0.08, 300.0, 0.32), rail_m))
        for k in range(50):
            P.append(cube(f"Rail post {side} {k}", (side * 14.55, -150.0 + k * 6.0, 0.35), (0.12, 0.15, 0.7), steel))
        for k in range(8):
            y = -150.0 + k * 40.0
            P.append(_cyl(f"Light pole {side} {k}", 0.11, 11.0, (side * 15.2, y, 5.5), steel, 12))
            P.append(cube(f"Light arm {side} {k}", (side * 14.2, y, 10.9), (2.2, 0.12, 0.12), steel))
            P.append(cube(f"Light head {side} {k}", (side * 13.1, y, 10.8), (0.7, 0.3, 0.14), steel))
    for k in range(26):
        side = rng.choice((-1, 1))
        x, y, h = side * rng.uniform(20.0, 45.0), rng.uniform(-120.0, 80.0), rng.uniform(7.0, 13.0)
        P.append(_cyl(f"Verge tree trunk {k}", 0.22, h * 0.5, (x, y, h * 0.25), trunk_m, 10))
        bpy.ops.mesh.primitive_ico_sphere_add(radius=1.0, subdivisions=3, location=(x, y, h * 0.62))
        cr = bpy.context.object
        cr.name = f"Verge tree crown {k}"
        cr.scale = (h * 0.3, h * 0.3, h * 0.36)
        cr.data.materials.append(tree_m)
        P.append(cr)
    return P


def barrel_array():
    """One barrel per model barrel: a yellow shell with two raised hoops and a black lid, the sand inside it, and the low pile left
    where it stood (shown once it has burst)."""
    yellow = material("Barrel yellow", (0.95, 0.66, 0.03), rough=0.42)
    hoop = material("Barrel hoop", (0.85, 0.56, 0.02), rough=0.5)
    black = material("Barrel lid", (0.025, 0.025, 0.027), rough=0.75)
    sand = sand_mat()
    out = []
    for b in m.barrels():
        x, y = b["x"], b["y"]
        r = m.BARREL_D / 2
        node = bpy.data.objects.new(f"Barrel {b['row']} {x:.2f}", None)
        bpy.context.collection.objects.link(node)
        node.location = (x, y, 0.0)
        parts = []
        shell = _cyl("Barrel shell", r, m.BARREL_H - 0.08, (0.0, 0.0, (m.BARREL_H - 0.08) / 2), yellow, 40)
        _smooth(shell)
        parts.append(shell)
        for z in (0.28, 0.62):
            h = _cyl("Barrel hoop", r + 0.015, 0.05, (0.0, 0.0, z), hoop, 40)
            _smooth(h)
            parts.append(h)
        bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=r + 0.01, radius2=r * 0.55, depth=0.14, location=(0.0, 0.0, m.BARREL_H - 0.04))
        lid = bpy.context.object
        lid.name = "Barrel lid"
        lid.data.materials.append(black)
        _smooth(lid)
        parts.append(lid)
        for p in parts:
            p.parent = node
        bpy.ops.mesh.primitive_ico_sphere_add(radius=1.0, subdivisions=4, location=(x, y + 0.25, 0.0))
        pile = bpy.context.object
        pile.scale = (m.pile_radius(b["kg"]) * 1.5, m.pile_radius(b["kg"]) * 1.5, 0.24)
        _lumpy(pile, k=len(out), strength=0.06)
        pile.name = "Sand pile"
        pile.rotation_euler = (0.0, 0.0, (b["row"] * 1.7 + x) % 6.28)
        pile.data.materials.append(sand)
        pile.hide_render = True
        out.append({"node": node, "parts": parts, "pile": pile, **b})
    return out


def drift():
    """The sand drift the barrels' sand forms ahead of where the car stops (a long low mound, grown by the renderer)."""
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=48, ring_count=24, location=(0.0, m.ARRAY_END - 0.6, 0.0))
    o = bpy.context.object
    o.name = "Sand drift"
    _lumpy(o, k=99, strength=0.08)
    o.data.materials.append(sand_mat())
    _smooth(o)
    o.hide_render = True
    return o
