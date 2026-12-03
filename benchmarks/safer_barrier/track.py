"""EP.45 the oval's set (Blender only): the banked asphalt of a turn, the outside wall with its SAFER barrier (four white steel tubes
in 20 ft modules on pink foam blocks, 2 ft off the concrete), the catch fence above it, the grandstands behind, the infield grass,
and a generic stock car (no markings, no numbers) with its sparks, smoke and debris. Every moving thing is placed from the model
(safer_motion.py). No text anywhere.

World: the barrier's resting face is y = 0, the track on y < 0 rising toward the wall (banked), x along the wall in the car's direction,
z up; the point of contact is the origin."""
from __future__ import annotations

import math
import random

import bpy
from mathutils import Matrix, Vector

from benchmarks.lf02_moon import common as c
from benchmarks.reentry_shield import film_dress as fd
from benchmarks.safer_barrier import safer_motion as m

BANK = math.tan(math.radians(m.BANK_DEG))
X0, X1 = -320.0, 320.0
TUBE_Z = (0.33, 0.55, 0.77, 0.99)           # the four tubes' centres
TUBE_H, TUBE_D = 0.18, 0.16
SEG = 0.2                                    # a module's tubes bend at 0.2 m steps
WALL_Y0, WALL_Y1, WALL_TOP = m.STANDOFF_M, m.STANDOFF_M + 0.6, 1.25
BARE_X = -150.0                              # the barrier starts here: before it, the same wall bare (the film's comparison hits)
BARE_HIT_X = -220.0


def track_z(y: float) -> float:
    return min(0.0, y) * BANK if y > -30.0 else -30.0 * BANK


def _mesh(name, verts, faces, mt, smooth=False):
    return fd._mesh_obj(name, verts, faces, mt, smooth=smooth)


def _box(name, lo, hi, mt):
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    return _mesh(name, v, f, mt)


# --------------------------------------------------------------------------------------------------------------- materials
def _asphalt():
    mt = c.mat("Asphalt", (0.05, 0.05, 0.052), rough=0.8)
    nt = mt.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    fine = nt.nodes.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value, fine.inputs["Detail"].default_value = 60.0, 12.0
    nt.links.new(tc.outputs["Object"], fine.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.35, 0.02
    nt.links.new(fine.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    # the groove: the racing line darker and glossier with rubber, a little away from the wall
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    band = nt.nodes.new("ShaderNodeMapRange")
    band.interpolation_type = "SMOOTHSTEP"
    band.inputs["From Min"].default_value, band.inputs["From Max"].default_value = -9.0, -4.5
    nt.links.new(sep.outputs["Y"], band.inputs["Value"])
    band2 = nt.nodes.new("ShaderNodeMapRange")
    band2.interpolation_type = "SMOOTHSTEP"
    band2.inputs["From Min"].default_value, band2.inputs["From Max"].default_value = -2.2, -3.4
    nt.links.new(sep.outputs["Y"], band2.inputs["Value"])
    groove = nt.nodes.new("ShaderNodeMath")
    groove.operation = "MULTIPLY"
    nt.links.new(band.outputs["Result"], groove.inputs[0])
    nt.links.new(band2.outputs["Result"], groove.inputs[1])
    big = nt.nodes.new("ShaderNodeTexNoise")
    big.inputs["Scale"].default_value = 0.08
    nt.links.new(tc.outputs["Object"], big.inputs["Vector"])
    col = nt.nodes.new("ShaderNodeMix")
    col.data_type = "RGBA"
    col.inputs[6].default_value = (0.075, 0.074, 0.072, 1.0)
    col.inputs[7].default_value = (0.022, 0.022, 0.024, 1.0)
    nt.links.new(groove.outputs["Value"], col.inputs["Factor"])
    patch = nt.nodes.new("ShaderNodeMix")
    patch.data_type = "RGBA"
    patch.blend_type = "MULTIPLY"
    patch.inputs["Factor"].default_value = 0.35
    nt.links.new(col.outputs[2], patch.inputs[6])
    nt.links.new(big.outputs["Color"], patch.inputs[7])
    # the white line along the wall (a painted stripe 0.1 m wide, 1 m off the barrier)
    line = nt.nodes.new("ShaderNodeMapRange")
    line.interpolation_type = "STEPPED"
    stripe = nt.nodes.new("ShaderNodeMath")
    stripe.operation = "COMPARE"
    stripe.inputs[1].default_value, stripe.inputs[2].default_value = -1.05, 0.06
    nt.links.new(sep.outputs["Y"], stripe.inputs[0])
    paint = nt.nodes.new("ShaderNodeMix")
    paint.data_type = "RGBA"
    paint.inputs[7].default_value = (0.75, 0.75, 0.72, 1.0)
    nt.links.new(stripe.outputs["Value"], paint.inputs["Factor"])
    nt.links.new(patch.outputs[2], paint.inputs[6])
    nt.links.new(paint.outputs[2], b.inputs["Base Color"])
    rough = nt.nodes.new("ShaderNodeMapRange")
    rough.inputs["To Min"].default_value, rough.inputs["To Max"].default_value = 0.85, 0.55
    nt.links.new(groove.outputs["Value"], rough.inputs["Value"])
    nt.links.new(rough.outputs["Result"], b.inputs["Roughness"])
    return mt


def _paint(name, colour, coat=1.0, metal=0.3, rough=0.25):
    mt = c.mat(name, colour, rough=rough, metal=metal)
    b = mt.node_tree.nodes["Principled BSDF"]
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.03
    return mt


def _scuffed_white():
    """The barrier's white paint with black tire scuffs and rub marks along it."""
    mt = c.mat("SAFER tubes", (0.82, 0.83, 0.82), rough=0.4, metal=0.0)
    nt = mt.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.08, 1.0, 3.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 6.0, 10.0
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    rr = nt.nodes.new("ShaderNodeMapRange")
    rr.inputs["From Min"].default_value, rr.inputs["From Max"].default_value = 0.6, 0.72
    nt.links.new(nz.outputs["Fac"], rr.inputs["Value"])
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.inputs[6].default_value = (0.82, 0.83, 0.82, 1.0)
    mx.inputs[7].default_value = (0.05, 0.05, 0.05, 1.0)
    nt.links.new(rr.outputs["Result"], mx.inputs["Factor"])
    nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    return mt


def _crowd():
    """Seen from the track the crowd is a mosaic of shirts: small cells of colour, a little sparkle of movement in the noise."""
    mt = c.mat("Crowd", (0.3, 0.3, 0.3), rough=0.9)
    nt = mt.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vo = nt.nodes.new("ShaderNodeTexVoronoi")
    vo.inputs["Scale"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], vo.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].color, els[1].color = (0.6, 0.08, 0.05, 1), (0.05, 0.12, 0.45, 1)
    for pos, col in ((0.18, (0.85, 0.85, 0.8, 1)), (0.32, (0.08, 0.08, 0.08, 1)), (0.47, (0.9, 0.6, 0.1, 1)), (0.6, (0.35, 0.22, 0.15, 1)),
                     (0.74, (0.12, 0.35, 0.15, 1)), (0.86, (0.75, 0.7, 0.6, 1))):
        e = els.new(pos)
        e.color = col
    ramp.color_ramp.interpolation = "CONSTANT"
    nt.links.new(vo.outputs["Color"], ramp.inputs["Fac"])
    wave = nt.nodes.new("ShaderNodeTexWave")                 # the rows: a darker line where each row's seat backs are
    wave.wave_type, wave.bands_direction = "BANDS", "Z"
    wave.inputs["Scale"].default_value = 0.0
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    rows = nt.nodes.new("ShaderNodeMath")
    rows.operation = "PINGPONG"
    rows.inputs[1].default_value = 0.45
    nt.links.new(sep.outputs["Z"], rows.inputs[0])
    dark = nt.nodes.new("ShaderNodeMapRange")
    dark.inputs["From Min"].default_value, dark.inputs["From Max"].default_value = 0.0, 0.12
    dark.inputs["To Min"].default_value, dark.inputs["To Max"].default_value = 0.35, 1.0
    nt.links.new(rows.outputs["Value"], dark.inputs["Value"])
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0
    nt.links.new(ramp.outputs["Color"], mul.inputs[6])
    nt.links.new(dark.outputs["Result"], mul.inputs[7])
    nt.links.new(mul.outputs[2], b.inputs["Base Color"])
    return mt


def _fence_mesh():
    """Chain-link: a wave pattern cut into the alpha, so the stands show through the catch fence."""
    mt = c.mat("Fence mesh", (0.35, 0.36, 0.37), rough=0.4, metal=1.0)
    nt = mt.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (math.radians(90), 0.0, 0.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value = 18.0
    br.inputs["Mortar Size"].default_value = 0.012
    br.offset = 0.5
    nt.links.new(mp.outputs["Vector"], br.inputs["Vector"])
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "MULTIPLY"
    inv.inputs[1].default_value = 0.9
    nt.links.new(br.outputs["Fac"], inv.inputs[0])
    nt.links.new(inv.outputs["Value"], b.inputs["Alpha"])
    return mt


# --------------------------------------------------------------------------------------------------------------- the track
def track():
    asphalt = _asphalt()
    n_y = 31
    ys = [-30.0 + 30.0 * k / (n_y - 1) for k in range(n_y)]
    xs = [X0 + (X1 - X0) * k / 160 for k in range(161)]
    verts = [(x, y, track_z(y)) for x in xs for y in ys]
    faces = [(i * n_y + j, (i + 1) * n_y + j, (i + 1) * n_y + j + 1, i * n_y + j + 1) for i in range(len(xs) - 1) for j in range(n_y - 1)]
    road = _mesh("Track", verts, faces, asphalt)
    # the apron (flat, lighter) and the infield grass beyond it
    apron = _box("Apron", (X0, -42.0, -30.0 * BANK - 0.2), (X1, -30.0, -30.0 * BANK), c.mat("Apron", (0.11, 0.11, 0.105), rough=0.85))
    grass = fd._bump_mat("Infield grass", (0.07, 0.16, 0.04), 0.9, 30.0, 0.3)
    bpy.ops.mesh.primitive_plane_add(size=2000.0, location=(0.0, -1042.0, -30.0 * BANK - 0.25))
    g = bpy.context.object
    g.data.materials.append(grass)
    return {"road": road, "apron": apron, "grass": g}


def _tube_module(name, x0, x1, z, mt):
    """One tube of one module: a box subdivided along its length so it can bend; base coordinates kept for place()."""
    n = max(2, int(round((x1 - x0) / SEG)))
    verts = []
    for k in range(n + 1):
        x = x0 + (x1 - x0) * k / n
        for (yy, zz) in ((0.0, z - TUBE_H / 2), (0.0, z + TUBE_H / 2), (TUBE_D, z + TUBE_H / 2), (TUBE_D, z - TUBE_H / 2)):
            verts.append((x, yy, zz))
    faces = []
    for k in range(n):
        a, b = 4 * k, 4 * (k + 1)
        for s in range(4):
            faces.append((a + s, b + s, b + (s + 1) % 4, a + (s + 1) % 4))
    faces += [(0, 3, 2, 1), (4 * n, 4 * n + 1, 4 * n + 2, 4 * n + 3)]
    o = _mesh(name, verts, faces, mt)
    bev = o.modifiers.new("Bevel", "BEVEL")
    bev.width, bev.segments = 0.012, 2
    o["base"] = [v.co.y for v in o.data.vertices]
    return o


def barrier():
    white = _scuffed_white()
    foam_m = fd._bump_mat("Foam blocks", (0.85, 0.42, 0.5), 0.85, 25.0, 0.15)
    steel = c.mat("Galvanised steel", (0.55, 0.56, 0.57), rough=0.35, metal=1.0)
    concrete = fd._bump_mat("Wall concrete", (0.62, 0.62, 0.6), 0.85, 18.0, 0.2)
    tubes, foams = [], []
    n_mod = int((X1 - BARE_X) / m.MODULE_M)
    splices = []
    for k in range(n_mod):
        x0 = BARE_X + k * m.MODULE_M
        x1 = x0 + m.MODULE_M - 0.03
        for j, z in enumerate(TUBE_Z):
            tubes.append(_tube_module(f"Tube {k}.{j}", x0, x1, z, white))
        for xf in (x0 + 0.5, x0 + m.MODULE_M / 2):       # foam blocks at each splice and mid-module
            o = _box(f"Foam {k}", (xf - 0.45, 0.0, 0.0), (xf + 0.45, WALL_Y0 - TUBE_D, 1.08), foam_m)
            o.location.y = TUBE_D
            o["x"] = xf
            foams.append(o)
        # the splice plate where modules meet
        splices.append(_box(f"Splice {k}", (x1 - 0.18, -0.012, 0.22), (x1 + 0.21, 0.0, 1.1), steel))
    wall = _box("Concrete wall", (X0, WALL_Y0, -0.4), (X1, WALL_Y1, WALL_TOP), concrete)
    cap = _box("Wall cap", (X0, WALL_Y0 - 0.03, WALL_TOP), (X1, WALL_Y1 + 0.03, WALL_TOP + 0.06), concrete)
    # the catch fence: posts every 3 m, three cables, the chain-link
    posts = []
    for k in range(int((X1 - X0) / 3.0)):
        x = X0 + 3.0 * k
        posts.append(_box(f"Fence post {k}", (x - 0.06, WALL_Y0 + 0.15, WALL_TOP), (x + 0.06, WALL_Y0 + 0.27, WALL_TOP + 6.2), steel))
    for z in (2.0, 3.6, 5.2):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.012, depth=X1 - X0, location=(0.0, WALL_Y0 + 0.12, WALL_TOP + z), rotation=(0, math.pi / 2, 0))
        bpy.context.object.data.materials.append(steel)
    mesh = _mesh("Catch fence", [(X0, WALL_Y0 + 0.3, WALL_TOP), (X1, WALL_Y0 + 0.3, WALL_TOP), (X1, WALL_Y0 + 0.3, WALL_TOP + 6.2),
                                 (X0, WALL_Y0 + 0.3, WALL_TOP + 6.2)], [(0, 1, 2, 3)], _fence_mesh())
    return {"tubes": tubes, "foams": foams, "splices": splices, "wall": wall, "cap": cap, "posts": posts, "fence": mesh}


def stands():
    crowd = _crowd()
    concrete = fd._bump_mat("Stand concrete", (0.5, 0.5, 0.48), 0.85, 10.0, 0.15)
    roof = c.mat("Stand roof", (0.32, 0.33, 0.35), rough=0.5, metal=0.6)
    # stepped seating: 40 rows, 0.9 m up and 1.2 m back a row, starting behind a walkway past the wall
    rows = 40
    verts, faces = [], []
    y0, z0 = 9.0, 2.5
    prof = [(y0, z0)]
    for r in range(rows):
        y, z = prof[-1]
        prof += [(y, z + 0.9), (y + 1.2, z + 0.9)]
    for k, (y, z) in enumerate(prof):
        verts += [(X0, y, z), (X1, y, z)]
    for k in range(len(prof) - 1):
        faces.append((2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2))
    st = _mesh("Grandstand", verts, faces, crowd)
    back_y, top_z = prof[-1]
    _box("Stand back", (X0, back_y, 0.0), (X1, back_y + 2.0, top_z + 14.0), concrete)
    _box("Walkway", (X0, WALL_Y1, 0.0), (X1, y0, z0), concrete)
    _box("Stand roof", (X0, y0 + 14.0, top_z + 12.0), (X1, back_y + 2.0, top_z + 13.0), roof)
    for k in range(int((X1 - X0) / 24.0)):
        x = X0 + 24.0 * k
        _box(f"Roof column {k}", (x - 0.4, back_y - 4.0, top_z), (x + 0.4, back_y - 3.2, top_z + 12.0), roof)
    # light towers along the stands' top
    for k in range(int((X1 - X0) / 60.0)):
        x = X0 + 30.0 + 60.0 * k
        _box(f"Light tower {k}", (x - 0.5, back_y, top_z + 13.0), (x + 0.5, back_y + 1.0, top_z + 30.0), roof)
        _box(f"Light bank {k}", (x - 3.5, back_y - 0.4, top_z + 27.0), (x + 3.5, back_y + 0.2, top_z + 31.0), roof)
    return {"stand": st}


# --------------------------------------------------------------------------------------------------------------- the car
def _superellipse(w, h, n=4.0, k=24):
    pts = []
    for i in range(k):
        a = 2 * math.pi * i / k
        ca, sa = math.cos(a), math.sin(a)
        pts.append((w * math.copysign(abs(ca) ** (2 / n), ca), h * math.copysign(abs(sa) ** (2 / n), sa)))
    return pts


def _loft(name, sections, mt, k=24, n=4.0):
    """sections: (x, half width, z bottom, z top); a superellipse ring at each."""
    verts, faces = [], []
    for (x, w, zb, zt) in sections:
        zc, hh = (zb + zt) / 2, (zt - zb) / 2
        for (yy, zz) in _superellipse(w, hh, n, k):
            verts.append((x, yy, zc + zz))
    s = len(sections)
    for i in range(s - 1):
        for j in range(k):
            faces.append((i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j))
    faces.append(tuple(range(k))[::-1])
    faces.append(tuple((s - 1) * k + j for j in range(k)))
    o = _mesh(name, verts, faces, mt, smooth=True)
    sub = o.modifiers.new("Smooth", "SUBSURF")
    sub.levels = sub.render_levels = 1
    return o


def _livery(colour=(0.9, 0.25, 0.02)):
    """Orange with a white flash down the side and a black rocker; clear-coated. No numbers, no words."""
    mt = _paint("Car paint", colour, coat=1.0, metal=0.25, rough=0.28)
    nt = mt.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    flash = nt.nodes.new("ShaderNodeMath")                 # a diagonal white flash: z - 0.12 x within a band
    flash.operation = "MULTIPLY_ADD"
    flash.inputs[1].default_value, flash.inputs[2].default_value = -0.12, 0.0
    nt.links.new(sep.outputs["X"], flash.inputs[0])
    add = nt.nodes.new("ShaderNodeMath")
    add.operation = "ADD"
    nt.links.new(flash.outputs["Value"], add.inputs[0])
    nt.links.new(sep.outputs["Z"], add.inputs[1])
    band = nt.nodes.new("ShaderNodeMath")
    band.operation = "COMPARE"
    band.inputs[1].default_value, band.inputs[2].default_value = 0.5, 0.06
    nt.links.new(add.outputs["Value"], band.inputs[0])
    rock = nt.nodes.new("ShaderNodeMath")
    rock.operation = "LESS_THAN"
    rock.inputs[1].default_value = 0.27
    nt.links.new(sep.outputs["Z"], rock.inputs[0])
    m1 = nt.nodes.new("ShaderNodeMix")
    m1.data_type = "RGBA"
    m1.inputs[6].default_value = (*colour, 1)
    m1.inputs[7].default_value = (0.9, 0.9, 0.88, 1)
    nt.links.new(band.outputs["Value"], m1.inputs["Factor"])
    m2 = nt.nodes.new("ShaderNodeMix")
    m2.data_type = "RGBA"
    m2.inputs[7].default_value = (0.02, 0.02, 0.02, 1)
    nt.links.new(m1.outputs[2], m2.inputs[6])
    nt.links.new(rock.outputs["Value"], m2.inputs["Factor"])
    nt.links.new(m2.outputs[2], b.inputs["Base Color"])
    return mt


def _glass_roof(colour=(0.9, 0.25, 0.02)):
    """The greenhouse: dark tinted glass on the sides and screens, the roof itself painted (by the surface's facing)."""
    mt = bpy.data.materials.new("Greenhouse")
    mt.use_nodes = True
    nt = mt.node_tree
    out = nt.nodes["Material Output"]
    pb = nt.nodes["Principled BSDF"]
    pb.inputs["Base Color"].default_value = (0.01, 0.012, 0.015, 1)
    pb.inputs["Roughness"].default_value = 0.02
    pb.inputs["Coat Weight"].default_value = 1.0
    paint = nt.nodes.new("ShaderNodeBsdfPrincipled")
    paint.inputs["Base Color"].default_value = (*colour, 1)
    paint.inputs["Roughness"].default_value = 0.28
    paint.inputs["Coat Weight"].default_value = 1.0
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Normal"], sep.inputs["Vector"])
    st = nt.nodes.new("ShaderNodeMath")
    st.operation = "GREATER_THAN"
    st.inputs[1].default_value = 0.92
    nt.links.new(sep.outputs["Z"], st.inputs[0])
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(st.outputs["Value"], mx.inputs["Fac"])
    nt.links.new(pb.outputs["BSDF"], mx.inputs[1])
    nt.links.new(paint.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
    return mt


def car(colour=(0.9, 0.25, 0.02), name="Car"):
    """A generic stock car about 5.0 m x 1.95 m x 1.2 m, built in its own frame: x forward, y left, z up from the ground."""
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    L, W = m.CAR_L, m.CAR_W
    body_sec = [(-2.5, 0.92, 0.18, 0.84), (-2.42, 0.96, 0.14, 0.86), (-1.6, 0.975, 0.12, 0.86), (-0.9, 0.975, 0.12, 0.84),
                (0.2, 0.975, 0.12, 0.80), (1.2, 0.97, 0.12, 0.74), (1.9, 0.955, 0.12, 0.68), (2.3, 0.93, 0.11, 0.60), (2.46, 0.86, 0.11, 0.50),
                (2.52, 0.74, 0.14, 0.42)]
    body = _loft("Car body", body_sec, _livery(colour), k=40, n=9.0)
    gh_sec = [(-1.85, 0.66, 0.74, 0.86), (-1.5, 0.71, 0.76, 1.08), (-1.05, 0.73, 0.76, 1.17), (-0.4, 0.74, 0.76, 1.19), (0.2, 0.74, 0.76, 1.18),
              (0.65, 0.72, 0.75, 1.06), (1.05, 0.68, 0.74, 0.88), (1.25, 0.64, 0.73, 0.79)]
    gh = _loft("Greenhouse", gh_sec, _glass_roof(colour), k=32, n=7.0)
    rubber = fd._bump_mat("Tyre", (0.03, 0.03, 0.03), 0.75, 80.0, 0.05)
    rim_m = c.mat("Wheel", (0.12, 0.12, 0.13), rough=0.3, metal=1.0)
    nut = c.mat("Wheel nut", (0.7, 0.6, 0.1), rough=0.3, metal=1.0)
    parts = [body, gh]
    wheels = []
    for x in (1.45, -1.40):
        for side in (1, -1):
            bpy.ops.mesh.primitive_cylinder_add(radius=0.34, depth=0.30, vertices=40, location=(x, side * 0.83, 0.34), rotation=(math.pi / 2, 0, 0))
            t = bpy.context.object
            t.data.materials.append(rubber)
            bev = t.modifiers.new("Bevel", "BEVEL")
            bev.width, bev.segments = 0.06, 3
            bpy.ops.object.shade_smooth()
            bpy.ops.mesh.primitive_cylinder_add(radius=0.23, depth=0.02, vertices=32, location=(x, side * 0.985, 0.34), rotation=(math.pi / 2, 0, 0))
            r = bpy.context.object
            r.data.materials.append(rim_m)
            bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=0.03, vertices=16, location=(x, side * 0.995, 0.34), rotation=(math.pi / 2, 0, 0))
            n = bpy.context.object
            n.data.materials.append(nut)
            wheels += [t, r, n]
    black = c.mat("Carbon", (0.015, 0.015, 0.017), rough=0.35)
    spoiler = _box("Spoiler", (-2.52, -0.82, 0.84), (-2.47, 0.82, 1.06), black)
    splitter = _box("Splitter", (2.25, -0.93, 0.08), (2.62, 0.93, 0.11), black)
    skirts = [_box(f"Skirt {s}", (-1.1, s * 0.99 - 0.02, 0.10), (1.05, s * 0.99 + 0.02, 0.2), black) for s in (1, -1)]
    lights = c.mat("Headlight decal", (0.9, 0.85, 0.6), rough=0.2, emit=(1.0, 0.9, 0.6), strength=1.5)
    heads = [_box(f"Headlight {s}", (2.36, s * 0.62 - 0.17, 0.48), (2.46, s * 0.62 + 0.17, 0.54), lights) for s in (1, -1)]
    parts += wheels + [spoiler, splitter] + skirts + heads
    for p in parts:
        p.parent = root
    body["base"] = [tuple(v.co) for v in body.data.vertices]
    return {"root": root, "body": body, "greenhouse": gh, "parts": parts}


# --------------------------------------------------------------------------------------------------------------- sparks, smoke, debris
def effects():
    rng = random.Random(4545)
    spark_m = c.mat("Spark", (1.0, 0.6, 0.2), emit=(1.0, 0.55, 0.15), strength=60.0)
    sparks = []
    for k in range(160):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.008, depth=1.0, vertices=6)
        o = bpy.context.object
        o.data.materials.append(spark_m)
        o.visible_shadow = False
        o.hide_render = True
        o["seed"] = (rng.random(), rng.random(), rng.random(), rng.random())
        sparks.append(o)
    smoke_m = bpy.data.materials.new("Tyre smoke")
    smoke_m.use_nodes = True
    nt = smoke_m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.75, 0.75, 0.75, 1)
    vol.inputs["Density"].default_value = 0.0
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 1.6, 6.0
    rr = nt.nodes.new("ShaderNodeMapRange")
    rr.inputs["From Min"].default_value, rr.inputs["From Max"].default_value = 0.45, 0.75
    rr.inputs["To Max"].default_value = 0.45
    nt.links.new(nz.outputs["Fac"], rr.inputs["Value"])
    nt.links.new(rr.outputs["Result"], vol.inputs["Density"])
    nt.links.new(vol.outputs["Volume"], nt.nodes["Material Output"].inputs["Volume"])
    puffs = []
    for k in range(14):
        bpy.ops.mesh.primitive_ico_sphere_add(radius=1.0, subdivisions=3)
        o = bpy.context.object
        o.data.materials.append(smoke_m)
        o.hide_render = True
        o["seed"] = (rng.random(), rng.random())
        puffs.append(o)
    debris_m = c.mat("Debris", (0.05, 0.05, 0.05), rough=0.5)
    paint_m = bpy.data.materials.get("Car paint")
    debris = []
    for k in range(26):
        s = rng.uniform(0.03, 0.12)
        bpy.ops.mesh.primitive_cube_add(size=1.0)
        o = bpy.context.object
        o.scale = (s, s * rng.uniform(0.3, 1.0), 0.008)
        o.data.materials.append(paint_m if k % 3 == 0 and paint_m else debris_m)
        o.hide_render = True
        o["seed"] = (rng.random(), rng.random(), rng.random(), rng.random())
        debris.append(o)
    return {"sparks": sparks, "puffs": puffs, "debris": debris}


# --------------------------------------------------------------------------------------------------------------- placing a moment
def car_pose(t: float, safer: bool = True, x0: float = 0.0) -> Matrix:
    """The car's frame at time t: its wall-side extreme at into_wall(t), its yaw, its contact corner at x0 + x_along(t)."""
    psi = math.radians(m.yaw_deg(t, safer))
    L2, W2 = m.CAR_L / 2, m.CAR_W / 2
    cx, sy = math.cos(psi), math.sin(psi)
    # the uncrushed corner leads while the car is angled in (its crush is drawn on the body); once parallel the side leads
    lead = min(1.0, max(0.0, m.yaw_deg(t, safer) / m.ANGLE_DEG))
    tau = m.pulse_s(safer)
    extreme = m.into_wall(t, safer) if t <= tau else m.into_wall(t, safer) - m.car_crush(tau, safer) * (1.0 - lead)
    py = extreme - (L2 * max(0.0, sy) + W2 * cx)
    px = x0 + m.x_along(t, safer) - (L2 * cx - W2 * sy)
    z = track_z(py) + 0.0
    return Matrix.Translation((px, py, z)) @ Matrix.Rotation(psi, 4, "Z") @ Matrix.Rotation(math.atan(BANK), 4, "X")


def place_barrier_out(ctx, out: float):
    """The barrier coming out of the wall (out 0: inside the concrete, unseen; 1: in place)."""
    dy = (1.0 - out) * (WALL_Y0 + 0.02)
    for o in ctx["barrier"]["tubes"] + ctx["barrier"]["splices"]:
        o.location.y = dy
        o.hide_render = out <= 0.0
    for f in ctx["barrier"]["foams"]:
        f.hide_render = out <= 0.0


def place(ctx, t: float, safer: bool = True, x0: float = 0.0, car=None, fx=None) -> dict:
    car_ = car or ctx["car"]
    car_["root"].matrix_world = car_pose(t, safer, x0)
    # the car's own crush at its front-left corner (car frame: +x forward, +y left)
    tau = m.pulse_s(safer)
    crush = m.car_crush(t, safer) if t <= tau else m.car_crush(tau, safer)
    body = car_["body"]
    for v, (x, y, z) in zip(body.data.vertices, body["base"]):
        if y > 0.3 and x > 0.6:
            f = min(1.0, (x - 0.6) / 1.6) * min(1.0, (y - 0.3) / 0.6)
            v.co = (x - 0.25 * crush * f, y - crush * f, z - 0.05 * crush * f)
        else:
            v.co = (x, y, z)
    body.data.update()
    # the barrier's bend, module by module (only those near the hit move)
    dp = m.deflection_params(t) if safer and x0 == 0.0 else (0.0, 0.0, 0.0)
    lo, hi = dp[1] - 3 * m.SPREAD_M, max(dp[1], dp[2]) + 3 * m.SPREAD_M
    for o in ctx["barrier"]["tubes"]:
        vs = o.data.vertices
        x0, x1 = vs[0].co.x, vs[len(vs) - 1].co.x
        if x1 < lo or x0 > hi:
            if o.get("bent"):
                for v, y0 in zip(vs, o["base"]):
                    v.co.y = y0
                o.data.update()
                o["bent"] = False
            continue
        for v, y0 in zip(vs, o["base"]):
            v.co.y = y0 + m.deflection_from(dp, v.co.x)
        o.data.update()
        o["bent"] = True
    for f in ctx["barrier"]["foams"]:
        d = m.deflection_from(dp, f["x"])
        span = m.STANDOFF_M - TUBE_D
        f.location.y = TUBE_D + d
        f.scale.y = max(0.05, (span - d) / span)
    # sparks: streaks thrown forward and up from the scrape, each living 0.15 s, re-born along the contact
    fx = fx or ctx["fx"]
    on = m.sparks_on(t)
    vt = m.speed_along(t, safer) if t > 0 else 0.0
    n_lit = 0
    for k, o in enumerate(fx["sparks"]):
        a, b, cc, dd = o["seed"]
        life = 0.15
        age = (t + a * life) % life
        born = t - age
        if not on or born < 0:
            o.hide_render = True
            continue
        v0 = Vector((vt * (0.5 + 0.5 * b), -2.0 - 10.0 * cc, 1.5 + 7.0 * dd))
        p0 = Vector((x0 + m.x_along(born, safer) - 0.4 - 1.6 * a, -0.05, 0.25 + 0.6 * dd))
        p = p0 + v0 * age + Vector((0, 0, -0.5 * m.G * age * age))
        vel = v0 + Vector((0, 0, -m.G * age))
        o.location = p
        o.rotation_euler = vel.to_track_quat("Z", "Y").to_euler()
        o.scale = (1.0, 1.0, min(1.2, vel.length * 0.012 + 0.05))
        o.hide_render = False
        n_lit += 1
    # smoke rolling off the scrape and the tyres, growing as it falls behind
    for k, o in enumerate(fx["puffs"]):
        a, b = o["seed"]
        born = 0.012 + k * 0.03
        age = t - born
        if age <= 0:
            o.hide_render = True
            continue
        x = x0 + m.x_along(born, safer) - 1.0 - 2.0 * a
        r = 0.3 + 1.2 * min(1.0, age / 0.5) + 0.3 * b
        o.location = (x, -0.4 - r * 0.5, track_z(-0.4) + r * 0.6)
        o.scale = (r * 1.4, r, r * 0.8)
        o.hide_render = False
    # debris: bits of bodywork and tube paint, thrown off at the hit
    for k, o in enumerate(fx["debris"]):
        a, b, cc, dd = o["seed"]
        if t <= 0.004:
            o.hide_render = True
            continue
        age = t - 0.004
        v0 = Vector((vt * (0.4 + 0.5 * a), -3.0 - 9.0 * b, 2.0 + 6.0 * cc))
        p = Vector((x0 + 0.6 * dd, -0.1, 0.5)) + v0 * age + Vector((0, 0, -0.5 * m.G * age * age))
        p.z = max(p.z, track_z(p.y) + 0.01)
        o.location = p
        o.rotation_euler = (age * 30 * a, age * 25 * b, age * 40 * cc)
        o.hide_render = False
    return {"into_wall_m": round(m.into_wall(t, safer), 4), "barrier_give_m": round(m.barrier_give(t, safer), 4), "car_crush_m": round(crush, 4),
            "yaw_deg": round(m.yaw_deg(t, safer), 3), "x_along_m": round(m.x_along(t, safer), 3), "sparks": n_lit, "safer": safer}
