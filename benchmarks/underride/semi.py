"""EP.46 scene parts (Blender only), detailed from the start. No text anywhere (no logos, plates or numbers).
- a parked white 53 ft box semitrailer, its rear at y = 0 running to +y: the rear frame and sill, two swing doors with four locking
  bars, cam keepers and hinges, red-and-white reflective tape, round tail lamps, the floor's cross members and rails underneath,
  the sliding tandem (eight tyres on steel rims), mud flaps, the landing gear, and a red tractor's back at the far end;
- the rear underride guard: a steel bar under the doors on two struts and two braces, taped red and white; the bar is a mesh the
  renderer bows back by the model's bend;
- a two-lane country road in late-afternoon sun: asphalt with its lines, gravel shoulders, grass verges, a line of trees.
All lengths in metres; the trailer's rear face is the plane y = 0; the car comes from -y."""
from __future__ import annotations

import math
import random

import bpy
from mathutils import Vector

from benchmarks.reentry_shield import film_dress as fd
from benchmarks.road_safety import render_jersey_barrier as base
from benchmarks.underride import under_motion as m

material, cube = base.material, base.cube
TRAILER_L = 16.15
HALF_W = 1.3
TOP_Z = 4.1


def _cyl(name, r, depth, loc, rot, mat, verts=20):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(mat)
    o.data.shade_smooth()
    return o


def _tape_mat(name, scale=6.0):
    """Red-and-white reflective tape: alternating blocks (a wave texture's bands), a little sheen."""
    mt = material(name, (0.8, 0.8, 0.8), rough=0.35)
    nt = mt.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    mth = nt.nodes.new("ShaderNodeMath")
    mth.operation = "MULTIPLY"
    mth.inputs[1].default_value = scale
    nt.links.new(sep.outputs["X"], mth.inputs[0])
    fr = nt.nodes.new("ShaderNodeMath")
    fr.operation = "PINGPONG"
    fr.inputs[1].default_value = 0.5
    nt.links.new(mth.outputs[0], fr.inputs[0])
    st = nt.nodes.new("ShaderNodeMath")
    st.operation = "GREATER_THAN"
    st.inputs[1].default_value = 0.25
    nt.links.new(fr.outputs[0], st.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (0.75, 0.02, 0.02, 1)
    mix.inputs["B"].default_value = (0.92, 0.92, 0.9, 1)
    nt.links.new(st.outputs[0], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Coat Weight"].default_value = 0.6
    return mt


def _grimy_white():
    mt = fd._bump_mat("Trailer white", (0.78, 0.79, 0.8), 0.38, 30.0, 0.04, metal=0.2)
    nt = mt.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3.0
    nz.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    low = nt.nodes.new("ShaderNodeMapRange")                 # road grime: darker toward the bottom, streaked
    low.inputs["From Min"].default_value, low.inputs["From Max"].default_value = 2.2, 1.2
    nt.links.new(sep.outputs["Z"], low.inputs["Value"])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt.links.new(low.outputs["Result"], mul.inputs[0])
    nt.links.new(nz.outputs["Fac"], mul.inputs[1])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (0.78, 0.79, 0.8, 1)
    mix.inputs["B"].default_value = (0.34, 0.31, 0.27, 1)
    nt.links.new(mul.outputs[0], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], b.inputs["Base Color"])
    return mt


def trailer():
    white = _grimy_white()
    steel = fd._bump_mat("Trailer steel", (0.2, 0.2, 0.21), 0.5, 40.0, 0.08, metal=0.8)
    alu = material("Trailer aluminium", (0.7, 0.71, 0.72), metal=1.0, rough=0.3)
    black = material("Rubber", (0.025, 0.025, 0.025), rough=0.85)
    rim_m = material("Steel rim", (0.75, 0.75, 0.73), metal=0.9, rough=0.3)
    tape = _tape_mat("Reflective tape")
    lamp = material("Tail lamp", (0.6, 0.02, 0.01), rough=0.15, emission=3.0)
    amber = material("Marker lamp", (0.9, 0.4, 0.02), rough=0.2, emission=2.0)
    P = []
    zb = m.FLOOR_Z + 0.08
    P.append(cube("Trailer box", (0, TRAILER_L / 2 + 0.06, (zb + TOP_Z) / 2), (2 * HALF_W, TRAILER_L - 0.12, TOP_Z - zb), white))
    # the rear frame: sill, header, corner posts (aluminium/steel), the doors inside it
    P.append(cube("Rear sill", (0, 0.06, (m.SILL_Z + zb) / 2), (2 * HALF_W + 0.04, 0.14, zb - m.SILL_Z), steel))
    P.append(cube("Rear header", (0, 0.06, TOP_Z - 0.1), (2 * HALF_W + 0.04, 0.12, 0.2), alu))
    for sx in (-1, 1):
        P.append(cube(f"Corner post {sx}", (sx * (HALF_W - 0.05), 0.05, (zb + TOP_Z) / 2), (0.14, 0.12, TOP_Z - zb), alu))
    door_w = HALF_W - 0.12
    for sx in (-1, 1):
        cx = sx * (door_w / 2 + 0.02)
        P.append(cube(f"Door {sx}", (cx, 0.0, (zb + TOP_Z - 0.2) / 2), (door_w - 0.02, 0.05, TOP_Z - 0.2 - zb - 0.04), white))
        for k in range(4):                                             # hinges on the outer edge
            z = zb + 0.3 + k * (TOP_Z - zb - 0.8) / 3
            P.append(cube(f"Hinge {sx} {k}", (sx * (HALF_W - 0.17), -0.035, z), (0.2, 0.03, 0.07), steel))
        for k, f in enumerate((0.25, 0.75)):                          # two locking bars a door
            x = cx + (f - 0.5) * (door_w - 0.25)
            P.append(_cyl(f"Lock bar {sx} {k}", 0.017, TOP_Z - zb - 0.18, (x, -0.06, (zb + TOP_Z) / 2), (0, 0, 0), alu, 12))
            for z in (zb + 0.05, TOP_Z - 0.18):
                P.append(cube(f"Cam keeper {sx} {k} {z:.1f}", (x, -0.05, z), (0.08, 0.05, 0.07), steel))
            h = cube(f"Handle {sx} {k}", (x + sx * 0.12, -0.085, zb + 1.1), (0.26, 0.03, 0.035), alu)
            P.append(h)
    # tape: along the sill, up the corner posts' tops, across the header
    P.append(cube("Sill tape", (0, -0.015, m.SILL_Z + 0.08), (2 * HALF_W, 0.012, 0.05), tape))
    for sx in (-1, 1):
        t = cube(f"Corner tape {sx}", (sx * (HALF_W - 0.05), -0.015, TOP_Z - 0.45), (0.05, 0.012, 0.5), tape)
        P.append(t)
        t2 = cube(f"Side tape {sx}", (sx * (HALF_W + 0.006), TRAILER_L / 2, m.FLOOR_Z + 0.25), (0.012, TRAILER_L - 0.6, 0.05), tape)
        P.append(t2)
        for k in range(3):                                             # tail, stop and turn lamps on the sill
            x = sx * (HALF_W - 0.25 - 0.17 * k)
            P.append(_cyl(f"Tail lamp {sx} {k}", 0.055, 0.04, (x, -0.035, m.SILL_Z + 0.02), (math.pi / 2, 0, 0), lamp if k < 2 else amber, 24))
        for k in range(5):                                             # side marker lamps
            P.append(_cyl(f"Marker {sx} {k}", 0.03, 0.02, (sx * (HALF_W + 0.01), 0.5 + k * 3.7, m.FLOOR_Z + 0.35), (0, math.pi / 2, 0), amber, 12))
    # under the floor: two rails and cross members
    for sx in (-1, 1):
        P.append(cube(f"Rail {sx}", (sx * 0.5, TRAILER_L / 2, m.SILL_Z - 0.06), (0.08, TRAILER_L, 0.25), steel))
    for k in range(40):
        P.append(cube(f"Cross member {k}", (0, 0.4 + k * 0.4, m.SILL_Z + 0.03), (2 * HALF_W - 0.1, 0.06, 0.12), steel))
    # the tandem (slid forward of the rear: a car that goes under stops short of it): two axles of dual tyres, the slider box, air springs
    r_t = 0.51
    for ay in (3.1, 4.35):
        P.append(_cyl(f"Axle {ay}", 0.07, 2.2, (0, ay, r_t), (0, math.pi / 2, 0), steel, 16))
        for sx in (-1, 1):
            for xo in (0.78, 1.08):
                P.append(_cyl(f"Tyre {ay} {sx} {xo}", r_t, 0.27, (sx * xo, ay, r_t), (0, math.pi / 2, 0), black, 36))
                if xo > 1.0:
                    P.append(_cyl(f"Rim {ay} {sx}", 0.29, 0.28, (sx * xo + sx * 0.005, ay, r_t), (0, math.pi / 2, 0), rim_m, 28))
                    P.append(_cyl(f"Hub {ay} {sx}", 0.11, 0.3, (sx * xo + sx * 0.02, ay, r_t), (0, math.pi / 2, 0), steel, 16))
            P.append(_cyl(f"Air spring {ay} {sx}", 0.13, 0.3, (sx * 0.5, ay + 0.45, 0.82), (0, 0, 0), black, 18))
    P.append(cube("Slider box", (0, 3.7, 0.98), (1.1, 2.6, 0.18), steel))
    for sx in (-1, 1):
        P.append(cube(f"Mud flap {sx}", (sx * 0.93, 2.15, 0.62), (0.62, 0.012, 0.7), black))
        P.append(cube(f"Landing leg {sx}", (sx * 0.6, 11.8, 0.6), (0.1, 0.1, 1.2), steel))
        P.append(cube(f"Landing foot {sx}", (sx * 0.6, 11.8, 0.03), (0.25, 0.25, 0.06), steel))
    # the tractor's back at the far end: red cab, black fairing, a stack
    red = material("Tractor red", (0.45, 0.03, 0.02), metal=0.4, rough=0.28)
    P.append(cube("Tractor cab", (0, TRAILER_L + 1.9, 2.3), (2.4, 2.4, 2.6), red))
    P.append(cube("Tractor fairing", (0, TRAILER_L + 0.9, 3.4), (2.4, 0.6, 1.0), red))
    P.append(cube("Tractor frame", (0, TRAILER_L - 1.2, 0.9), (1.0, 6.0, 0.3), steel))
    for sx in (-1, 1):
        P.append(_cyl(f"Stack {sx}", 0.08, 2.6, (sx * 1.0, TRAILER_L + 0.55, 2.9), (0, 0, 0), alu, 16))
        for ay in (TRAILER_L - 1.5, TRAILER_L - 2.8, TRAILER_L + 3.4):
            P.append(_cyl(f"Tractor tyre {ay} {sx}", r_t, 0.55, (sx * 0.95, ay, r_t), (0, math.pi / 2, 0), black, 32))
    return {"parts": P, "tape": tape, "steel": steel}


def _bar_mesh(name, mat, tape_mat, nx=40):
    """The guard's bar: a box along x, split into nx slices so the renderer can bow it back. Its face toward the car is taped."""
    x0, x1 = -1.2, 1.2
    y0, y1 = -m.GUARD_SETBACK - 0.1, -m.GUARD_SETBACK
    z0, z1 = m.GUARD_Z
    verts, faces = [], []
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx
        verts += [(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)]
    for i in range(nx):
        a, b = 4 * i, 4 * (i + 1)
        faces += [(a, b, b + 1, a + 1), (a + 1, b + 1, b + 2, a + 2), (a + 2, b + 2, b + 3, a + 3), (a + 3, b + 3, b, a)]
    faces += [(0, 3, 2, 1), (4 * nx, 4 * nx + 1, 4 * nx + 2, 4 * nx + 3)]
    o = fd._mesh_obj(name, verts, faces, mat, smooth=False)
    o.data.materials.append(tape_mat)
    for p in o.data.polygons:                                  # the face toward the car (normal -y) is taped
        if p.normal.y < -0.9:
            p.material_index = 1
    o["base"] = verts
    return o


def guard(tr):
    steel = tr["steel"]
    bar = _bar_mesh("Guard bar", steel, tr["tape"])
    P = []
    for sx in (-1, 1):
        x = sx * 0.62
        P.append(cube(f"Guard strut {sx}", (x, -m.GUARD_SETBACK - 0.05, (m.GUARD_Z[1] + m.SILL_Z) / 2), (0.09, 0.09, m.SILL_Z - m.GUARD_Z[1] + 0.02), steel))
        br = cube(f"Guard brace {sx}", (x, 0.35, (m.GUARD_Z[1] + m.SILL_Z) / 2 + 0.02), (0.07, 0.07, 1.05), steel)
        br.rotation_euler = (math.radians(-38), 0, 0)
        P.append(br)
        P.append(cube(f"Guard gusset {sx}", (x, -m.GUARD_SETBACK - 0.05, m.GUARD_Z[1] + 0.06), (0.2, 0.1, 0.12), steel))
    return {"bar": bar, "parts": P}


def bend_guard(g, bend: float, at_x: float = 0.0):
    """Bow the bar back by `bend` (m) at at_x, tapering to nothing at the struts' far sides."""
    me = g["bar"].data
    base = g["bar"]["base"]
    for i, v in enumerate(me.vertices):
        x, y, z = base[i]
        k = max(0.0, 1.0 - abs(x - at_x) / 1.6)
        v.co = (x, y + bend * (3 * k * k - 2 * k * k * k), z)
    me.update()


def road(seed=46):
    rng = random.Random(seed)
    asphalt = material("Asphalt", (0.06, 0.06, 0.065), rough=0.8)
    base.asphalt_grain(asphalt)
    paint = material("Road paint", (0.85, 0.85, 0.82), rough=0.55)
    yellow = material("Centre line", (0.8, 0.6, 0.08), rough=0.55)
    gravel = fd._bump_mat("Shoulder gravel", (0.26, 0.24, 0.21), 0.9, 120.0, 0.3)
    grass = fd._bump_mat("Verge grass", (0.16, 0.22, 0.07), 0.85, 25.0, 0.35)
    tree_m = fd._bump_mat("Tree crowns", (0.07, 0.12, 0.04), 0.9, 4.0, 0.5)
    trunk_m = material("Tree trunks", (0.12, 0.09, 0.06), rough=0.9)
    P = [cube("Road", (1.6, 0, -0.03), (7.4, 600, 0.06), asphalt)]
    P.append(cube("Edge line R", (1.6 + 3.55, 0, 0.002), (0.12, 600, 0.004), paint))
    P.append(cube("Edge line L", (1.6 - 3.55, 0, 0.002), (0.12, 600, 0.004), paint))
    for k in range(60):                                         # the centre line: double yellow
        pass
    for xo in (-1.9, -2.05):
        P.append(cube(f"Centre {xo}", (xo, 0, 0.002), (0.1, 600, 0.004), yellow))
    for sx, x in ((1, 6.3), (-1, -3.1)):
        P.append(cube(f"Shoulder {sx}", (x, 0, -0.04), (2.2, 600, 0.06), gravel))
        g = cube(f"Verge {sx}", (x + sx * 21.0, 0, -0.12), (40.0, 600, 0.2), grass)
        P.append(g)
    for k in range(70):                                         # a line of trees each side, irregular
        sx = 1 if k % 2 else -1
        y = -120 + k * 6.0 + rng.uniform(-2, 2)
        x = (16 + rng.uniform(0, 14)) * sx + 1.6
        h = rng.uniform(6, 11)
        bpy.ops.mesh.primitive_ico_sphere_add(radius=1.0, subdivisions=3, location=(x, y, h * 0.62))
        cr = bpy.context.object
        cr.scale = (rng.uniform(2.2, 3.6), rng.uniform(2.2, 3.6), h * 0.38)
        cr.data.materials.append(tree_m)
        P.append(cr)
        P.append(_cyl(f"Trunk {k}", 0.2, h * 0.5, (x, y, h * 0.25), (0, 0, 0), trunk_m, 10))
    return P


def debris(seed=4646):
    """Lamp glass and bumper plastic flung off the car's nose at the hit: each with a direction and a speed (the renderer moves them)."""
    rng = random.Random(seed)
    glass = material("Lamp glass shards", (0.9, 0.92, 0.95), rough=0.08)
    clear = glass.node_tree.nodes["Principled BSDF"]
    clear.inputs["Transmission Weight"].default_value = 0.8
    plastic = material("Bumper plastic", (0.05, 0.05, 0.055), rough=0.55)
    out = []
    for k in range(48):
        s = rng.uniform(0.02, 0.07)
        bpy.ops.mesh.primitive_cube_add(size=1.0)
        o = bpy.context.object
        o.scale = (s, s * rng.uniform(0.4, 1.0), 0.006)
        o.data.materials.append(glass if k % 2 else plastic)
        o.hide_render = True
        side = 1 if k % 4 < 2 else -1
        o["seed"] = (side, rng.uniform(0.3, 0.9), rng.uniform(-0.5, 0.2), rng.uniform(0.6, 1.5), rng.uniform(0, 6.28), rng.uniform(3, 12), rng.uniform(0.6, 0.85))
        out.append(o)
    return out


def place_debris(pieces, t: float, nose_y: float):
    """Pieces leave the nose's corners at contact: out sideways and up, falling under gravity, sliding on the road once down."""
    for o in pieces:
        side, up, back, spd, spin, spin_rate, zx = o["seed"]
        if t <= 0.005:
            o.hide_render = True
            continue
        o.hide_render = False
        tt = t - 0.005
        v = spd * m.V * 0.35
        vx, vy, vz = side * v * 0.8, v * back, v * up
        z0 = 0.5 + 0.2 * zx
        z = z0 + vz * tt - 0.5 * m.G * tt * tt
        k = 1.0 if z > 0.01 else 0.6
        o.location = (side * 0.75 + vx * tt * k, nose_y + vy * tt, max(0.006, z))
        o.rotation_euler = (spin + spin_rate * tt, spin * 0.7 + spin_rate * 0.6 * tt, spin * 1.3)
