"""EP.48 scene parts (Blender only), detailed from the start. No text anywhere (no signs, plates or numbers).
- the street the car comes down (asphalt with its lines and a curb), the plaza of concrete pavers it runs onto, planters, benches,
  lamp posts, trees, and a glass storefront behind (lit inside, mullions, an awning);
- the bollards: a row of crash-rated steel posts (273 mm pipe filled with concrete) in black powder coat with a stainless cap and a
  reflective band, each set in a deep concrete footing under the pavement (seen only in the film's cut-away);
- debris and steam come from the underride episode's parts (semi.debris, the steam volume).
All lengths in metres; the middle bollard stands at the origin; the car comes from -y."""
from __future__ import annotations

import math
import random

import bpy

from benchmarks.reentry_shield import film_dress as fd
from benchmarks.road_safety import render_jersey_barrier as base
from benchmarks.security_bollard import bollard_motion as m

material, cube = base.material, base.cube
BOLLARD_X = (-3.0, -1.5, 0.0, 1.5, 3.0)
PLAZA_EDGE_Y = -1.6                       # the curb between the street and the plaza


def _cyl(name, r, depth, loc, mat, verts=32, rot=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(mat)
    o.data.shade_smooth()
    return o


def _pavers():
    mt = fd._bump_mat("Plaza pavers", (0.55, 0.53, 0.5), 0.8, 6.0, 0.15)
    nt = mt.node_tree
    b = nt.nodes["Principled BSDF"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    br = nt.nodes.new("ShaderNodeTexBrick")                     # the paver joints
    br.inputs["Scale"].default_value = 3.0
    br.inputs["Mortar Size"].default_value = 0.012
    br.inputs["Color1"].default_value = (0.36, 0.34, 0.31, 1)
    br.inputs["Color2"].default_value = (0.3, 0.28, 0.26, 1)
    br.inputs["Mortar"].default_value = (0.25, 0.24, 0.22, 1)
    nt.links.new(geo.outputs["Position"], br.inputs["Vector"])
    nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
    return mt


def bollard(x: float, name: str):
    coat = fd._bump_mat(f"{name} powder coat", (0.02, 0.02, 0.022), 0.38, 80.0, 0.03, metal=0.3)
    steel = base.material(f"{name} stainless", (0.75, 0.75, 0.74), metal=1.0, rough=0.18)
    band = base.material(f"{name} reflective band", (0.95, 0.7, 0.05), rough=0.25, emission=0.4)
    conc = fd._bump_mat(f"{name} footing concrete", (0.5, 0.49, 0.46), 0.85, 40.0, 0.25)
    r = m.POST_D / 2
    above = [_cyl(f"{name} post", r, m.POST_ABOVE, (x, 0, m.POST_ABOVE / 2), coat, 40),
             _cyl(f"{name} cap", r + 0.006, 0.05, (x, 0, m.POST_ABOVE + 0.02), steel, 40),
             _cyl(f"{name} band", r + 0.002, 0.06, (x, 0, m.POST_ABOVE - 0.16), band, 40),
             _cyl(f"{name} collar", r + 0.04, 0.03, (x, 0, 0.015), steel, 40)]
    below = [_cyl(f"{name} buried post", r, m.POST_BELOW, (x, 0, -m.POST_BELOW / 2), coat, 40),
             cube(f"{name} footing", (x, 0, -m.FOOTING_D / 2 - 0.02), (1.1, 0.9, m.FOOTING_D), conc)]
    for o in below:
        o.hide_render = True
    return {"above": above, "below": below, "x": x}


def plaza(seed=48):
    rng = random.Random(seed)
    asphalt = material("Street asphalt", (0.06, 0.06, 0.062), rough=0.75)
    base.asphalt_grain(asphalt)
    paint = material("Street paint", (0.85, 0.85, 0.82), rough=0.45)
    curb = fd._bump_mat("Curb granite", (0.5, 0.5, 0.49), 0.6, 30.0, 0.15)
    pav = _pavers()
    soil = fd._bump_mat("Planter soil", (0.07, 0.05, 0.035), 0.95, 30.0, 0.4)
    shrub = fd._bump_mat("Shrubs", (0.06, 0.12, 0.035), 0.9, 6.0, 0.5)
    planter = fd._bump_mat("Planter concrete", (0.6, 0.58, 0.55), 0.7, 20.0, 0.1)
    wood = fd._bump_mat("Bench wood", (0.32, 0.18, 0.08), 0.6, 30.0, 0.15)
    glass = material("Shop glass", (0.12, 0.16, 0.18), metal=0.2, rough=0.05)
    lit = material("Shop interior light", (1.0, 0.86, 0.66), rough=0.5, emission=3.0)
    alu = material("Mullion aluminium", (0.18, 0.18, 0.2), metal=0.9, rough=0.3)
    wall = fd._bump_mat("Facade stone", (0.62, 0.58, 0.52), 0.75, 5.0, 0.12)
    awn = fd._bump_mat("Awning canvas", (0.1, 0.22, 0.3), 0.8, 40.0, 0.1)
    tree_m = fd._bump_mat("Plaza tree crowns", (0.07, 0.14, 0.04), 0.9, 4.0, 0.5)
    trunk_m = material("Plaza tree trunks", (0.12, 0.09, 0.06), rough=0.9)
    P = [cube("Street", (0, -40.0, -0.03), (24.0, 76.8, 0.06), asphalt),
         cube("Curb", (0, PLAZA_EDGE_Y, 0.0), (24.0, 0.2, 0.04), curb),                  # a flush curb (the car runs over it)
         cube("Plaza", (0, 5.0, -0.01), (24.0, 13.0, 0.02), pav)]
    for k in range(14):                                          # dashed centre line down the street
        P.append(cube(f"Street dash {k}", (-3.6, -6.0 - k * 6.0, 0.002), (0.12, 3.0, 0.004), paint))
    P.append(cube("Street edge left", (-7.5, -40.0, 0.002), (0.12, 76.0, 0.004), paint))
    for sx in (-1, 1):                                           # planters with shrubs and benches at the plaza's sides
        x = sx * 5.2
        P.append(cube(f"Planter {sx}", (x, 1.2, 0.3), (2.0, 1.2, 0.6), planter))
        P.append(cube(f"Planter soil {sx}", (x, 1.2, 0.58), (1.8, 1.0, 0.05), soil))
        for j in range(5):
            bpy.ops.mesh.primitive_ico_sphere_add(radius=0.32, subdivisions=2, location=(x + rng.uniform(-0.7, 0.7), 1.2 + rng.uniform(-0.3, 0.3), 0.8))
            o = bpy.context.object
            o.data.materials.append(shrub)
            P.append(o)
        P.append(cube(f"Bench seat {sx}", (sx * 4.8, 3.2, 0.45), (1.8, 0.45, 0.06), wood))
        P.append(cube(f"Bench leg a {sx}", (sx * 4.8 - 0.7, 3.2, 0.22), (0.08, 0.4, 0.44), alu))
        P.append(cube(f"Bench leg b {sx}", (sx * 4.8 + 0.7, 3.2, 0.22), (0.08, 0.4, 0.44), alu))
    for k, x in enumerate((-8.5, 8.5)):                          # trees in the plaza
        h = rng.uniform(6.0, 7.5)
        P.append(_cyl(f"Plaza tree trunk {k}", 0.15, h * 0.5, (x, 3.0, h * 0.25), trunk_m, 10))
        bpy.ops.mesh.primitive_ico_sphere_add(radius=1.0, subdivisions=3, location=(x, 3.0, h * 0.65))
        cr = bpy.context.object
        cr.scale = (2.4, 2.4, h * 0.35)
        cr.data.materials.append(tree_m)
        P.append(cr)
    # the storefront: stone facade, a long glass front with mullions, a lit interior behind, an awning
    Y = 9.0
    P.append(cube("Facade", (0, Y + 0.3, 4.0), (24.0, 0.6, 8.0), wall))
    P.append(cube("Shop glass", (0, Y - 0.02, 1.6), (14.0, 0.04, 2.9), glass))
    P.append(cube("Shop interior", (0, Y + 1.5, 1.6), (14.0, 0.1, 2.9), lit))
    for k in range(8):
        P.append(cube(f"Mullion {k}", (-7.0 + k * 2.0, Y - 0.05, 1.6), (0.08, 0.1, 2.95), alu))
    P.append(cube("Shop sill", (0, Y - 0.05, 0.08), (14.2, 0.12, 0.16), alu))
    P.append(cube("Shop head", (0, Y - 0.05, 3.1), (14.2, 0.12, 0.12), alu))
    aw = cube("Awning", (0, Y - 0.8, 3.45), (14.6, 1.6, 0.06), awn)
    aw.rotation_euler = (math.radians(-14), 0, 0)
    P.append(aw)
    for k in range(4):                                           # the upper floors' windows
        for j in range(2):
            P.append(cube(f"Upper window {k} {j}", (-6 + k * 4.0, Y - 0.01, 4.9 + j * 1.9), (2.2, 0.04, 1.3), glass))
    lamp = material("Plaza lamp", (1.0, 0.9, 0.75), rough=0.3, emission=8.0)
    for k, x in enumerate((-6.8, 6.8)):
        P.append(_cyl(f"Plaza lamp post {k}", 0.06, 4.0, (x, -0.6, 2.0), alu, 16))
        P.append(_cyl(f"Plaza lamp head {k}", 0.18, 0.3, (x, -0.6, 4.1), lamp, 16))
    return P
