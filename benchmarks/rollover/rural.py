"""EP.49 scene parts (Blender only), detailed from the start. No text anywhere (no signs, plates or numbers).
- a two-lane country highway along y (asphalt, a dashed yellow centre line, white edge lines), a gravel shoulder, and a wide grass field
  at +x where the car rolls (grass with colour patches and tufts), a wire fence on wooden posts, a line of utility poles across the
  road, trees, hay bales and low hills under an afternoon sky;
- what the roll leaves: yaw marks on the asphalt from the sliding tyres, gouges in the grass where the car's corners and roof hit,
  clods of earth and grass and bits of glass thrown up, a cloud of dust.
All lengths in metres; the trip line is x = 0 (asphalt at -x, field at +x); the car's long axis is along y."""
from __future__ import annotations

import math
import random

import bpy

from benchmarks.reentry_shield import film_dress as fd
from benchmarks.road_safety import render_jersey_barrier as base

material, cube = base.material, base.cube
ROAD_X = (-9.0, -1.4)                     # the asphalt (two 3.6 m lanes and a narrow paved edge)
SHOULDER_X = (-1.4, 0.0)                  # gravel; the field starts at the trip line


def _cyl(name, r, depth, loc, mat, verts=16, rot=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(mat)
    return o


def _grass():
    mt = fd._bump_mat("Field grass", (0.11, 0.17, 0.045), 0.9, 35.0, 0.6)
    nt = mt.node_tree
    b = nt.nodes["Principled BSDF"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    no = nt.nodes.new("ShaderNodeTexNoise")
    no.inputs["Scale"].default_value = 0.35
    no.inputs["Detail"].default_value = 6.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.35, 0.7
    ramp.color_ramp.elements[0].color = (0.07, 0.13, 0.03, 1)
    ramp.color_ramp.elements[1].color = (0.24, 0.24, 0.08, 1)                  # dry yellowed patches
    nt.links.new(geo.outputs["Position"], no.inputs["Vector"])
    nt.links.new(no.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    return mt


def grass_blades(rng, count=220000):
    """Real blades over the field where the camera is close (hair strands, a green-to-straw colour per strand)."""
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(14.0, 0.0, -0.005))
    o = bpy.context.object
    o.name = "Grass blades"
    o.scale = (34.0, 34.0, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bl = bpy.data.materials.new("Grass blade")
    bl.use_nodes = True
    nt = bl.node_tree
    b = nt.nodes["Principled BSDF"]
    info = nt.nodes.new("ShaderNodeHairInfo")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.035, 0.075, 0.015, 1)
    ramp.color_ramp.elements[1].color = (0.17, 0.16, 0.055, 1)
    nt.links.new(info.outputs["Random"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.6
    o.data.materials.append(bl)
    mod = o.modifiers.new("Grass", "PARTICLE_SYSTEM")
    st = mod.particle_system.settings
    st.type = "HAIR"
    st.count = count
    st.hair_length = 0.13
    st.use_advanced_hair = True
    st.normal_factor = 0.12                                   # with advanced hair the blade length is the emit velocity
    st.tangent_factor = 0.04
    st.tangent_phase = 1.0
    st.phase_factor_random = 2.0
    st.factor_random = 0.05
    st.length_random = 0.4
    st.root_radius, st.tip_radius = 1.0, 0.0
    st.radius_scale = 0.004
    st.material = 1
    mod.particle_system.seed = rng.randint(0, 9999)
    st.child_type = "INTERPOLATED"                              # a tuft of blades round each strand
    st.child_percent = 2
    st.rendered_child_count = 6
    st.child_radius = 0.05
    st.roughness_2 = 0.03
    o.show_instancer_for_render = False                         # the field's own ground shows between the blades
    return o


def field(seed=49):
    rng = random.Random(seed)
    asphalt = material("Road asphalt", (0.055, 0.055, 0.058), rough=0.7)
    base.asphalt_grain(asphalt)
    white = material("Road edge paint", (0.85, 0.85, 0.82), rough=0.45)
    yellow = material("Road centre paint", (0.85, 0.6, 0.05), rough=0.45)
    gravel = fd._bump_mat("Shoulder gravel", (0.33, 0.3, 0.26), 0.95, 90.0, 0.6)
    grass = _grass()
    tuft = fd._bump_mat("Grass tufts", (0.1, 0.16, 0.04), 0.9, 60.0, 0.6)
    wood = fd._bump_mat("Fence wood", (0.25, 0.17, 0.1), 0.85, 25.0, 0.3)
    wire = material("Fence wire", (0.5, 0.5, 0.5), metal=0.9, rough=0.4)
    tree_m = fd._bump_mat("Field tree crowns", (0.06, 0.12, 0.035), 0.9, 4.0, 0.5)
    trunk_m = material("Field tree trunks", (0.12, 0.09, 0.06), rough=0.9)
    hill_m = fd._bump_mat("Hills", (0.12, 0.15, 0.06), 0.95, 0.8, 0.3)
    hay = fd._bump_mat("Hay", (0.55, 0.42, 0.18), 0.9, 30.0, 0.5)
    pole_m = fd._bump_mat("Utility pole wood", (0.22, 0.16, 0.1), 0.85, 20.0, 0.3)
    line_m = material("Power line", (0.03, 0.03, 0.03), rough=0.6)
    P = [cube("Road", (sum(ROAD_X) / 2, 0.0, -0.02), (ROAD_X[1] - ROAD_X[0], 400.0, 0.04), asphalt),
         cube("Shoulder", (sum(SHOULDER_X) / 2, 0.0, -0.025), (SHOULDER_X[1] - SHOULDER_X[0], 400.0, 0.04), gravel),
         cube("Field", (150.0, 0.0, -0.03), (300.0, 400.0, 0.04), grass),
         cube("Far verge", (-60.0, 0.0, -0.03), (102.0, 400.0, 0.04), grass)]
    P.append(cube("Road edge line", (ROAD_X[1] + 0.15, 0.0, 0.001), (0.12, 400.0, 0.004), white))
    P.append(cube("Road far edge line", (ROAD_X[0] + 0.15, 0.0, 0.001), (0.12, 400.0, 0.004), white))
    for k in range(40):                                             # the dashed centre line
        P.append(cube(f"Centre dash {k}", (sum(ROAD_X) / 2, -120.0 + k * 6.0, 0.001), (0.12, 3.0, 0.004), yellow))
    P.append(grass_blades(rng))
    FX = 26.0                                                       # the fence along the field
    for k in range(41):
        y = -60.0 + k * 3.0
        P.append(cube(f"Fence post {k}", (FX, y, 0.6), (0.12, 0.12, 1.2), wood))
    for j, z in enumerate((0.45, 0.8, 1.1)):
        P.append(_cyl(f"Fence wire {j}", 0.006, 120.0, (FX, 0.0, z), wire, 6, (math.pi / 2, 0, 0)))
    for k in range(13):                                             # utility poles across the road and their lines
        y = -90.0 + k * 15.0
        P.append(_cyl(f"Utility pole {k}", 0.14, 10.0, (-12.0, y, 5.0), pole_m, 12))
        P.append(cube(f"Utility crossarm {k}", (-12.0, y, 9.4), (2.0, 0.12, 0.12), pole_m))
    for sx in (-0.8, 0.0, 0.8):
        P.append(_cyl(f"Power line {sx}", 0.012, 180.0, (-12.0 + sx, 0.0, 9.55), line_m, 6, (math.pi / 2, 0, 0)))
    for k in range(22):                                             # trees along the fence and across the road
        x = rng.choice((rng.uniform(28.0, 45.0), rng.uniform(-30.0, -16.0)))
        y = rng.uniform(-70.0, 70.0)
        h = rng.uniform(6.0, 11.0)
        P.append(_cyl(f"Field tree trunk {k}", 0.2, h * 0.5, (x, y, h * 0.25), trunk_m, 10))
        bpy.ops.mesh.primitive_ico_sphere_add(radius=1.0, subdivisions=3, location=(x, y, h * 0.62))
        cr = bpy.context.object
        cr.name = f"Field tree crown {k}"
        cr.scale = (h * 0.3, h * 0.3, h * 0.36)
        cr.data.materials.append(tree_m)
        P.append(cr)
    for k in range(9):                                              # round hay bales in the field
        x, y = rng.uniform(38.0, 70.0), rng.uniform(-40.0, 40.0)
        P.append(_cyl(f"Hay bale {k}", 0.75, 1.2, (x, y, 0.75), hay, 24, (math.pi / 2, 0, rng.uniform(0, math.pi))))
    for k, (x, y, r, h) in enumerate(((180, -120, 90, 22), (220, 60, 120, 30), (160, 200, 80, 18), (-160, -40, 100, 25), (-180, 160, 90, 20))):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=32, ring_count=16, location=(x, y, -h * 0.4))
        o = bpy.context.object
        o.name = f"Hill {k}"
        o.scale = (r, r, h)
        o.data.materials.append(hill_m)
        o.data.shade_smooth()
        P.append(o)
    return P


def yaw_marks(tyre_ys, x0=-14.0, x1=0.0):
    """The sliding tyres' marks across the asphalt and shoulder up to the trip line (dark rubber, a little wavy)."""
    mt = material("Yaw marks", (0.012, 0.012, 0.012), rough=0.35)
    out = []
    for k, y in enumerate(tyre_ys):
        o = cube(f"Yaw mark {k}", ((x0 + x1) / 2, y, 0.003), (x1 - x0, 0.2, 0.004), mt)
        out.append(o)
    return out


def gouge_mat():
    return fd._bump_mat("Torn turf", (0.13, 0.08, 0.045), 0.95, 18.0, 0.8)


def gouges(n: int):
    mt = gouge_mat()
    out = []
    for k in range(n):
        bpy.ops.mesh.primitive_cube_add(size=1.0)
        o = bpy.context.object
        o.name = f"Gouge {k}"
        o.data.materials.append(mt)
        o.hide_render = True
        out.append(o)
    return out


def bits(seed=491):
    """Clods of earth and turf, and bits of side-window glass, thrown up by the roll (placed by the renderer, ballistic)."""
    rng = random.Random(seed)
    soil = fd._bump_mat("Clod soil", (0.12, 0.075, 0.04), 0.95, 30.0, 0.6)
    turf = fd._bump_mat("Clod turf", (0.09, 0.15, 0.04), 0.9, 30.0, 0.6)
    glass = material("Glass bits", (0.8, 0.85, 0.88), metal=0.2, rough=0.08)
    out = []
    for k in range(90):
        kind = "glass" if k % 3 == 0 else ("soil" if k % 3 == 1 else "turf")
        if kind == "glass":
            bpy.ops.mesh.primitive_cube_add(size=1.0)
            o = bpy.context.object
            s = rng.uniform(0.012, 0.03)
            o.scale = (s, s * rng.uniform(0.6, 1.2), s * 0.4)
            o.data.materials.append(glass)
        else:
            bpy.ops.mesh.primitive_ico_sphere_add(radius=1.0, subdivisions=1)
            o = bpy.context.object
            s = rng.uniform(0.03, 0.1)
            o.scale = (s, s * rng.uniform(0.6, 1.1), s * rng.uniform(0.5, 0.9))
            o.data.materials.append(soil if kind == "soil" else turf)
        o.name = f"Roll bit {k} {kind}"
        o.hide_render = True
        out.append({"ob": o, "kind": kind, "r": rng.random(), "a": rng.uniform(0, 2 * math.pi), "b": rng.random(), "c": rng.random(),
                    "spin": (rng.uniform(-20, 20), rng.uniform(-20, 20), rng.uniform(-20, 20))})
    return out
