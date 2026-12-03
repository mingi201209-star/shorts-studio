"""EP.44 the launch pad set (Blender only): a pad like Kennedy's 39B with a mobile launcher, a heavy rocket of NASA's SLS class
(generic, no markings), its exhaust, the steam clouds and the sound suppression water.

Layout (metres; z up; the launcher's blast deck at z = 0, the rocket's base on it at the origin):
- the pad's concrete hardstand at z = -15.2, its mound sloping to the scrub around; the flame trench cut into it under the launcher
  along +y (18 m wide, 12 m deep), the flame deflector's wedge in it; the trench opens to the north (+y);
- the mobile launcher: its base 50 x 41 x 7.6 m on six pedestals, the flame hole under the rocket, the lattice tower (12 m square,
  about 110 m over the deck) on the -x side with its crew access arm and umbilicals;
- the rocket: the orange core stage (8.4 m, 64.6 m), two white boosters (3.7 m, 54 m) on either side along y, the upper stage, Orion
  and its launch abort tower: 98 m in all;
- the water: nozzles round the flame hole and along the deck ("rainbirds") throwing arcs of water onto the deck; water pouring into the
  flame hole and over the deflector;
- the exhaust: four core plumes and two booster plumes as emission volumes running down through the flame hole; the steam: volume
  billows that grow out of the trench's mouth and round the launcher's base."""
from __future__ import annotations

import math
import random

import bpy
from mathutils import Matrix, Vector

from benchmarks.launch_deluge import launch_motion as m

PAD_Z = -15.2
BASE = (50.0, 41.0, 7.6)
HOLE = (10.0, 20.0)                  # the flame hole in the launcher's base (x, y)
TRENCH_W, TRENCH_D, TRENCH_L = 18.0, 12.0, 180.0
TOWER_X, TOWER_W, TOWER_H = -17.0, 12.0, 110.0
SRB_Y = 6.3                          # the boosters' axes either side of the core


def _mat(name, colour, rough=0.5, metal=0.0):
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    b = mt.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*colour, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return mt


def _noisy(name, colour, colour2, scale, rough=0.7, metal=0.0, bump=0.2):
    """A weathered surface: two tones mixed by noise, with a little bump."""
    mt = _mat(name, colour, rough, metal)
    nt = mt.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = 10.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (*colour, 1)
    mix.inputs["B"].default_value = (*colour2, 1)
    nt.links.new(nz.outputs["Fac"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return mt


def _box(name, centre, size, mt):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=centre)
    o = bpy.context.object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(mt)
    return o


def _cyl(name, centre, r, h, mt, verts=48, r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=centre)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=h, location=centre)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(mt)
    bpy.ops.object.shade_smooth()
    return o


def _beam(name, p0, p1, th, mt):
    """A square beam of thickness th from p0 to p1 (its long axis along the line between them)."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    o = _box(name, (0.0, 0.0, 0.0), (th, th, d.length), mt)
    o.matrix_world = Matrix.Translation((p0 + p1) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    return o


def _join(objs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.object
    o.name = name
    return o


def ground():
    """The scrub and the pad's mound, the concrete hardstand, the flame trench and its deflector."""
    scrub = _noisy("Scrub", (0.03, 0.06, 0.02), (0.10, 0.11, 0.05), 0.004, rough=0.95, bump=0.4)
    concrete = _noisy("Pad concrete", (0.13, 0.125, 0.115), (0.085, 0.08, 0.075), 0.08, rough=0.85, bump=0.15)
    burnt = _noisy("Trench walls", (0.10, 0.09, 0.08), (0.28, 0.25, 0.22), 0.15, rough=0.9, bump=0.3)
    bpy.ops.mesh.primitive_plane_add(size=60000.0, location=(-28000.0, 0.0, PAD_Z - 12.0))
    land = bpy.context.object
    land.name = "Scrub"
    land.data.materials.append(scrub)
    # the mound: a truncated pyramid of concrete and grass, cut by the trench (built as slabs either side of it)
    parts = []
    half = 110.0
    for sx in (-1, 1):
        cx = sx * (TRENCH_W / 2 + (half - TRENCH_W / 2) / 2)
        parts.append(_box("Hardstand", (cx, 0.0, PAD_Z - 6.0), (half - TRENCH_W / 2, 2 * half, 12.0), concrete))
    parts.append(_box("Trench floor", (0.0, 0.0, PAD_Z - TRENCH_D - 0.5), (TRENCH_W, 2 * half, 1.0), burnt))
    for sx in (-1, 1):
        parts.append(_box("Trench wall", (sx * (TRENCH_W / 2 - 0.4), 0.0, PAD_Z - TRENCH_D / 2), (0.8, 2 * half, TRENCH_D), burnt))
    hard = _join(parts, "Pad")
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=half * 1.9, radius2=half * 1.45, depth=12.0, location=(0.0, 0.0, PAD_Z - 6.05))
    mound = bpy.context.object
    mound.name = "Mound"
    mound.rotation_euler = (0.0, 0.0, math.pi / 4)
    mound.data.materials.append(scrub)
    cut = mound.modifiers.new("Trench", "BOOLEAN")
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, PAD_Z - 4.0))
    cutter = bpy.context.object
    cutter.scale = (TRENCH_W, 2 * half * 2, 20.0)
    cutter.hide_render = True
    cut.object = cutter
    cut2 = mound.modifiers.new("Pad", "BOOLEAN")
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, PAD_Z - 4.0))
    c2 = bpy.context.object
    c2.scale = (2 * half - 0.2, 2 * half - 0.2, 20.0)
    c2.hide_render = True
    cut2.object = c2
    # the flame deflector: a wedge in the trench under the hole, sloping the exhaust north (+y)
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    d = bpy.context.object
    d.name = "Flame deflector"
    me = d.data
    for v in me.vertices:
        x, y, z = v.co
        v.co = Vector((x * (TRENCH_W - 1.6), (y + 0.5) * 22.0 - 6.0, (z + 0.5) * (TRENCH_D - 1.0) * (0.5 - y) + PAD_Z - TRENCH_D))
    d.data.materials.append(_noisy("Deflector", (0.18, 0.16, 0.14), (0.40, 0.36, 0.30), 0.3, rough=0.8, metal=0.3))
    return {"land": land, "pad": hard, "mound": mound, "deflector": d}


def launcher():
    """The mobile launcher: its base on pedestals with the flame hole, the lattice tower, the crew access arm and the umbilicals."""
    steel = _noisy("Launcher steel", (0.16, 0.165, 0.17), (0.10, 0.105, 0.11), 0.5, rough=0.55, metal=0.6, bump=0.05)
    white = _noisy("Launcher white", (0.40, 0.40, 0.39), (0.28, 0.28, 0.27), 0.4, rough=0.6, metal=0.2, bump=0.05)
    bx, by, bz = BASE
    parts = []
    hx, hy = HOLE
    # the base as four slabs round the hole (+ the tower side)
    parts.append(_box("Base", (-(bx / 2 + hx / 2) / 2 - 0.0, 0.0, -bz / 2), ((bx - hx) / 2, by, bz), steel))
    parts[-1].location.x = -(hx / 2 + (bx - hx) / 4)
    parts.append(_box("Base", (hx / 2 + (bx - hx) / 4, 0.0, -bz / 2), ((bx - hx) / 2, by, bz), steel))
    parts.append(_box("Base", (0.0, -(hy / 2 + (by - hy) / 4), -bz / 2), (hx, (by - hy) / 2, bz), steel))
    parts.append(_box("Base", (0.0, hy / 2 + (by - hy) / 4, -bz / 2), (hx, (by - hy) / 2, bz), steel))
    for x in (-20.0, 20.0):
        for y in (-15.0, 0.0, 15.0):
            if x > 0 or True:
                parts.append(_box("Pedestal", (x, y, (PAD_Z - bz) / 2 - 0.0), (3.0, 3.0, -PAD_Z - bz), white))
    # the hold-down posts and the boosters' aft-skirt plates
    for y in (-SRB_Y, SRB_Y):
        for k in range(4):
            a = k * math.pi / 2 + math.pi / 4
            parts.append(_box("Hold-down post", (1.5 * math.cos(a), y + 1.5 * math.sin(a), 0.5), (0.6, 0.6, 1.0), white))
    base = _join(parts, "Launcher base")
    # the tower: four corner legs, girders every 6 m, X bracing on each face
    legs, girders = [], []
    w = TOWER_W / 2
    for sx in (-1, 1):
        for sy in (-1, 1):
            legs.append(_box("Tower leg", (TOWER_X + sx * w, sy * w, TOWER_H / 2), (0.9, 0.9, TOWER_H), steel))
    for k in range(0, int(TOWER_H // 6) + 1):
        z = 6.0 * k
        for sx in (-1, 1):
            girders.append(_box("Girder", (TOWER_X + sx * w, 0.0, z), (0.5, TOWER_W, 0.5), steel))
        for sy in (-1, 1):
            girders.append(_box("Girder", (TOWER_X, sy * w, z), (TOWER_W, 0.5, 0.5), steel))
        if k % 3 == 1:
            girders.append(_box("Floor", (TOWER_X, 0.0, z), (TOWER_W, TOWER_W, 0.25), steel))
    brace = []
    for k in range(int(TOWER_H // 6)):
        z0, z1 = 6.0 * k, 6.0 * (k + 1)
        for sx in (-1, 1):                     # the faces at x = +-w: X braces in y-z
            x = TOWER_X + sx * w
            brace.append(_beam("Brace", (x, -w, z0), (x, w, z1), 0.3, steel))
            brace.append(_beam("Brace", (x, w, z0), (x, -w, z1), 0.3, steel))
        for sy in (-1, 1):                     # the faces at y = +-w: X braces in x-z
            y = sy * w
            brace.append(_beam("Brace", (TOWER_X - w, y, z0), (TOWER_X + w, y, z1), 0.3, steel))
            brace.append(_beam("Brace", (TOWER_X + w, y, z0), (TOWER_X - w, y, z1), 0.3, steel))
    tower = _join(legs + girders + brace, "Tower")
    # the crew access arm (to Orion's hatch) and two umbilical arms (core stage, upper stage)
    arms = []
    for z, length in ((86.0, 11.0), (60.0, 9.0), (28.0, 9.5)):
        arms.append(_box("Arm", (TOWER_X + w + length / 2, 0.0, z), (length, 2.6, 2.4), white))
        arms.append(_box("Arm truss", (TOWER_X + w + length / 2, 0.0, z - 1.6), (length, 0.3, 0.3), steel))
    arms_o = _join(arms, "Arms")
    # the water nozzles ("rainbirds") round the deck
    nozzles = []
    noz_pts = []
    for k in range(12):
        a = 2 * math.pi * k / 12 + 0.26
        p = Vector((15.0 * math.cos(a), 14.0 * math.sin(a), 0.0))
        if abs(p.x - TOWER_X) < 7.5 and abs(p.y) < 7.5:
            continue
        nozzles.append(_cyl("Rainbird", (p.x, p.y, 1.2), 0.35, 2.4, white, verts=12))
        noz_pts.append(p)
    noz = _join(nozzles, "Rainbirds")
    return {"base": base, "tower": tower, "arms": arms_o, "nozzles": noz, "nozzle_points": noz_pts}


def landmarks():
    """The pad's landmarks (as at 39B): three lightning masts round the pad, about 180 m tall, joined by catenary wires over the
    rocket; the sound suppression system's water tower beside the pad, about 88 m tall (it feeds the water)."""
    steel = _noisy("Mast steel", (0.42, 0.42, 0.42), (0.30, 0.30, 0.30), 0.6, rough=0.5, metal=0.5, bump=0.05)
    wire = _mat("Wire", (0.05, 0.05, 0.05), rough=0.6, metal=0.8)
    parts = []
    tops = []
    for a in (math.radians(160), math.radians(280), math.radians(40)):
        x, y = 150.0 * math.cos(a), 150.0 * math.sin(a)
        for k in range(6):
            r0 = 3.2 * (1 - k / 7)
            parts.append(_cyl("Mast", (x, y, PAD_Z + 15.0 * k + 7.5), r0, 15.0, steel, verts=8, r2=3.2 * (1 - (k + 1) / 7)))
        parts.append(_cyl("Mast pole", (x, y, PAD_Z + 90.0 + 45.0), 0.5, 90.0, steel, verts=8, r2=0.2))
        tops.append(Vector((x, y, PAD_Z + 178.0)))
    for i in range(3):
        p0, p1 = tops[i], tops[(i + 1) % 3]
        prev = p0
        for k in range(1, 25):
            u = k / 24
            q = p0.lerp(p1, u) - Vector((0.0, 0.0, 55.0 * 4 * u * (1 - u)))
            parts.append(_beam("Catenary", prev, q, 0.12, wire))
            prev = q
    # the water tower: a tall steel column under a rounded tank
    wx, wy = 210.0, 160.0
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        parts.append(_beam("Tower leg", (wx + 9 * math.cos(a), wy + 9 * math.sin(a), PAD_Z - 12.0), (wx + 4 * math.cos(a), wy + 4 * math.sin(a), PAD_Z + 60.0), 1.0, steel))
    parts.append(_cyl("Riser", (wx, wy, PAD_Z + 24.0), 1.5, 72.0, steel, verts=16))
    tank = _mat("Water tank", (0.55, 0.56, 0.57), rough=0.35, metal=0.3)
    parts.append(_cyl("Tank", (wx, wy, PAD_Z + 66.0), 8.5, 14.0, tank, verts=48))
    parts.append(_cyl("Tank roof", (wx, wy, PAD_Z + 75.0), 8.5, 4.0, tank, verts=48, r2=1.0))
    parts.append(_cyl("Tank bottom", (wx, wy, PAD_Z + 57.0), 2.0, 4.0, tank, verts=48, r2=8.5))
    return _join(parts, "Landmarks")


def rocket():
    """The rocket in its own frame (its base on the deck at the origin), parented to one empty that rises."""
    root = bpy.data.objects.new("Rocket", None)
    bpy.context.scene.collection.objects.link(root)
    foam = _noisy("Core foam", (0.42, 0.13, 0.025), (0.33, 0.10, 0.02), 1.2, rough=0.75, bump=0.25)
    white = _noisy("Booster white", (0.72, 0.72, 0.70), (0.62, 0.62, 0.60), 1.0, rough=0.5, bump=0.05)
    dark = _mat("Engine dark", (0.05, 0.05, 0.05), rough=0.45, metal=0.8)
    silver = _mat("Stage silver", (0.7, 0.72, 0.74), rough=0.3, metal=0.9)
    parts = []
    # core stage: engine section (darker) then the long orange tank; the four RS-25s under it
    parts.append(_cyl("Core engine section", (0.0, 0.0, 3.0 + 3.5), m.CORE_D / 2, 7.0, foam))
    parts.append(_cyl("Core", (0.0, 0.0, 6.5 + 29.0), m.CORE_D / 2, 58.0, foam))
    parts.append(_cyl("Core top", (0.0, 0.0, 64.6 + 0.6), m.CORE_D / 2, 1.2, foam, r2=m.CORE_D / 2 - 0.3))
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        parts.append(_cyl("RS-25 bell", (1.6 * math.cos(a), 1.6 * math.sin(a), 2.0), 1.2, 3.0, dark, verts=24, r2=0.5))
    parts.append(_cyl("Boattail", (0.0, 0.0, 3.4), m.CORE_D / 2, 0.8, dark, r2=m.CORE_D / 2))
    # the upper stage (ICPS, narrower), the stage adapter, Orion's service module fairings, the crew module under the abort tower
    parts.append(_cyl("Launch vehicle stage adapter", (0.0, 0.0, 65.8 + 4.5), m.CORE_D / 2 - 0.3, 9.0, white, r2=2.6))
    parts.append(_cyl("ICPS", (0.0, 0.0, 74.8 + 2.5), 2.6, 5.0, silver))
    parts.append(_cyl("Orion stage adapter", (0.0, 0.0, 79.8 + 1.0), 2.6, 2.0, white, r2=2.6))
    parts.append(_cyl("Service module fairing", (0.0, 0.0, 81.8 + 3.5), 2.6, 7.0, white))
    parts.append(_cyl("Abort fairing", (0.0, 0.0, 88.8 + 2.4), 2.6, 4.8, white, r2=0.9))
    parts.append(_cyl("Abort tower", (0.0, 0.0, 93.6 + 2.0), 0.9, 4.0, white, r2=0.5, verts=24))
    parts.append(_cyl("Abort tower tip", (0.0, 0.0, 97.6 + 0.4), 0.5, 0.8, dark, r2=0.05, verts=24))
    # the boosters: five segments with dark joint bands, nose cones, aft skirts, nozzles
    for y in (-SRB_Y, SRB_Y):
        parts.append(_cyl("Aft skirt", (0.0, y, 2.6), 2.6, 5.2, white, r2=m.SRB_D / 2))
        parts.append(_cyl("Booster", (0.0, y, 5.2 + 21.0), m.SRB_D / 2, 42.0, white))
        for zk in (13.0, 21.4, 29.8, 38.2):
            parts.append(_cyl("Booster joint", (0.0, y, zk), m.SRB_D / 2 + 0.04, 0.5, dark))
        parts.append(_cyl("Booster forward", (0.0, y, 47.2 + 1.5), m.SRB_D / 2, 3.0, white))
        parts.append(_cyl("Booster nose", (0.0, y, 50.2 + 2.0), m.SRB_D / 2, 4.0, white, r2=0.25))
        parts.append(_cyl("Booster nozzle", (0.0, y, -0.4), 1.9, 1.4, dark, verts=32, r2=1.2))
        parts.append(_box("Booster strut", (0.0, y * 0.72, 46.0), (0.6, abs(y) * 0.55, 0.6), dark))
        parts.append(_box("Booster strut", (0.0, y * 0.72, 8.0), (0.6, abs(y) * 0.55, 0.6), dark))
    r = _join(parts, "Rocket body")
    r.parent = root
    return {"root": root, "body": r}


def _volume_mat(name, colour, density, emit=None, emit_strength=0.0, noise_scale=0.08, aniso=0.3):
    """A billowing volume: density shaped by noise and fading to the object's edge (object-space sphere falloff)."""
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    nt = mt.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    out = nt.nodes["Material Output"]
    pv = nt.nodes.new("ShaderNodeVolumePrincipled")
    pv.inputs["Color"].default_value = (*colour, 1)
    pv.inputs["Anisotropy"].default_value = aniso
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = noise_scale * 10
    nz.inputs["Detail"].default_value = 8.0
    nz.inputs["Roughness"].default_value = 0.68
    nz.inputs["Distortion"].default_value = 0.35
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.name = "Drift"
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    ln = nt.nodes.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    nt.links.new(tc.outputs["Object"], ln.inputs[0])
    edge = nt.nodes.new("ShaderNodeMapRange")
    edge.inputs["From Min"].default_value, edge.inputs["From Max"].default_value = 1.0, 0.3
    nt.links.new(ln.outputs["Value"], edge.inputs["Value"])
    shape = nt.nodes.new("ShaderNodeMapRange")
    shape.inputs["From Min"].default_value, shape.inputs["From Max"].default_value = 0.42, 0.62
    nt.links.new(nz.outputs["Fac"], shape.inputs["Value"])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt.links.new(edge.outputs["Result"], mul.inputs[0])
    nt.links.new(shape.outputs["Result"], mul.inputs[1])
    dens = nt.nodes.new("ShaderNodeMath")
    dens.operation = "MULTIPLY"
    dens.name = "Density"
    dens.inputs[1].default_value = density
    nt.links.new(mul.outputs["Value"], dens.inputs[0])
    nt.links.new(dens.outputs["Value"], pv.inputs["Density"])
    if emit:
        pv.inputs["Emission Color"].default_value = (*emit, 1)
        em = nt.nodes.new("ShaderNodeMath")
        em.operation = "MULTIPLY"
        em.name = "Emission"
        em.inputs[1].default_value = emit_strength
        nt.links.new(mul.outputs["Value"], em.inputs[0])
        nt.links.new(em.outputs["Value"], pv.inputs["Emission Strength"])
    nt.links.new(pv.outputs["Volume"], out.inputs["Volume"])
    return mt


def _glow_mat(name, colour, strength):
    """Glowing gas as a surface: emission strongest where the surface faces the camera, fading to clear at the edges, streaked by
    noise that runs along the plume."""
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    nt = mt.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    out = nt.nodes["Material Output"]
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*colour, 1)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.2
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.name = "Drift"
    mp.inputs["Scale"].default_value = (1.0, 1.0, 0.25)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3.0
    nz.inputs["Detail"].default_value = 6.0
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    face = nt.nodes.new("ShaderNodeMath")
    face.operation = "SUBTRACT"
    face.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], face.inputs[1])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt.links.new(face.outputs["Value"], mul.inputs[0])
    nt.links.new(nz.outputs["Fac"], mul.inputs[1])
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 0.7
    nt.links.new(mul.outputs["Value"], pw.inputs[0])
    st = nt.nodes.new("ShaderNodeMath")
    st.operation = "MULTIPLY"
    st.name = "Strength"
    st.inputs[1].default_value = strength
    nt.links.new(pw.outputs["Value"], st.inputs[0])
    nt.links.new(st.outputs["Value"], em.inputs["Strength"])
    mix = nt.nodes.new("ShaderNodeMixShader")
    cl = nt.nodes.new("ShaderNodeMath")
    cl.operation = "MULTIPLY"
    cl.use_clamp = True
    cl.inputs[1].default_value = 2.2
    nt.links.new(pw.outputs["Value"], cl.inputs[0])
    nt.links.new(cl.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    mt.blend_method = "BLEND" if hasattr(mt, "blend_method") else None
    return mt


def plumes():
    """Exhaust: the boosters' white-hot plumes and the core's paler ones, glowing cones running down through the flame hole to the
    deflector; a glow lamp in the hole lights the deck, the steam and the rocket's base from below."""
    out = {"srb": [], "core": [], "lamps": []}
    srb_mt = _glow_mat("Booster plume", (1.0, 0.82, 0.55), 260.0)
    core_mt = _glow_mat("Core plume", (1.0, 0.7, 0.5), 25.0)
    for y in (-SRB_Y, SRB_Y):
        bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=1.0, radius2=0.45, depth=2.0)     # wide at the bottom: the plume spreads
        p = bpy.context.object
        p.name = "Booster plume"
        p.data.materials.append(srb_mt)
        p["axis_y"] = y
        bpy.ops.object.shade_smooth()
        out["srb"].append(p)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=1.0, radius2=0.6, depth=2.0)
        p = bpy.context.object
        p.name = "Core plume"
        p.data.materials.append(core_mt)
        p["off"] = (1.6 * math.cos(a), 1.6 * math.sin(a))
        bpy.ops.object.shade_smooth()
        out["core"].append(p)
    for x, y, z, e in ((0.0, 0.0, -4.0, 1.0), (0.0, 0.0, PAD_Z - 6.0, 0.8), (13.0, -11.0, 4.0, 0.12), (-4.0, 14.0, 4.0, 0.12)):
        bpy.ops.object.light_add(type="POINT", location=(x, y, z))      # in the hole, in the trench, over the deck either side (the clouds)
        lp = bpy.context.object
        lp.data.color = (1.0, 0.62, 0.3)
        lp.data.shadow_soft_size = 4.0
        lp["k"] = e
        out["lamps"].append(lp)
    return out


def _steam_mat(name, colour, sss_radius):
    """Steam and smoke as a surface: soft, light-scattering (subsurface), matte."""
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    b = mt.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*colour, 1)
    b.inputs["Roughness"].default_value = 1.0
    b.inputs["Subsurface Weight"].default_value = 1.0
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.95, 0.9)
    b.inputs["Subsurface Scale"].default_value = sss_radius
    b.inputs["Sheen Weight"].default_value = 0.4
    nt = mt.node_tree                                       # fine cauliflower detail on every billow
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 9.0
    nz.inputs["Detail"].default_value = 12.0
    nz.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.8
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    ao = nt.nodes.new("ShaderNodeMix")                      # darker in the creases
    ao.data_type = "RGBA"
    ao.inputs["A"].default_value = (colour[0] * 0.55, colour[1] * 0.55, colour[2] * 0.58, 1)
    ao.inputs["B"].default_value = (*colour, 1)
    rr = nt.nodes.new("ShaderNodeMapRange")
    rr.inputs["From Min"].default_value, rr.inputs["From Max"].default_value = 0.3, 0.7
    nt.links.new(nz.outputs["Fac"], rr.inputs["Value"])
    nt.links.new(rr.outputs["Result"], ao.inputs["Factor"])
    nt.links.new(ao.outputs["Result"], b.inputs["Base Color"])
    return mt


def steam(seed: int = 7):
    """The clouds: billows of steam and smoke, each a sphere puffed out by noise (cauliflower edges, as launch clouds have). Each has
    a home (where it is born: the trench's mouth, round the base, rising past the deck), a birth time and a speed; place_steam()
    grows and drifts them."""
    rnd = random.Random(seed)
    mt_w = _steam_mat("Steam", (0.82, 0.82, 0.83), 3.0)
    mt_g = _steam_mat("Smoke", (0.42, 0.40, 0.38), 1.5)
    tex = bpy.data.textures.new("Billow", "CLOUDS")
    tex.noise_scale = 0.32
    tex.noise_depth = 4
    tex2 = bpy.data.textures.new("Billow fine", "CLOUDS")
    tex2.noise_scale = 0.09
    tex2.noise_depth = 2
    billows = []
    for k in range(150):
        kind = rnd.choice(["mouth"] * 4 + ["base"] * 6 + ["rise"] * 2 + ["core"] * 2)
        if kind == "mouth":                    # out of the trench's north end, rolling north and up (from the core's lighting on)
            home = Vector((rnd.uniform(-7, 7), 100.0 + rnd.uniform(0, 10), PAD_Z - 6.0))
            a = rnd.uniform(-0.9, 0.9)
            vel = Vector((math.sin(a) * 30, math.cos(a) * 34, rnd.uniform(4, 14)))
            born = rnd.uniform(m.CORE_IGNITION_T, 2.5)
            r0 = rnd.uniform(5, 10)
        elif kind == "base":                   # bursting out from under the launcher when the boosters light
            a = rnd.uniform(0, 2 * math.pi)
            home = Vector((14.0 * math.cos(a), 12.0 * math.sin(a), PAD_Z + rnd.uniform(1.0, 6.0)))
            vel = Vector((math.cos(a), math.sin(a), 0.0)) * rnd.uniform(30, 55) + Vector((0, 0, rnd.uniform(2, 12)))
            born = 0.03 + 2.2 * rnd.random() ** 2.2               # most burst out in the first half second
            r0 = rnd.uniform(4, 8)
        elif kind == "core":                   # the core engines' steam (from T-6.4 s), welling up round the launcher's base
            a = rnd.uniform(0, 2 * math.pi)
            home = Vector((18.0 * math.cos(a), 16.0 * math.sin(a), PAD_Z + rnd.uniform(0.0, 4.0)))
            vel = Vector((math.cos(a), math.sin(a), 0.0)) * rnd.uniform(4, 9) + Vector((0, 0, rnd.uniform(1, 4)))
            born = rnd.uniform(m.CORE_IGNITION_T, -0.5)
            r0 = rnd.uniform(3.0, 5.5)
        else:                                  # climbing beside the launcher, off the rocket's line
            a = rnd.uniform(0, 2 * math.pi)
            home = Vector((26.0 * math.cos(a), 24.0 * math.sin(a), rnd.uniform(-8, -2)))
            vel = Vector((math.cos(a) * 10, math.sin(a) * 10, rnd.uniform(2, 5)))
            born = rnd.uniform(0.4, 2.8)
            r0 = rnd.uniform(4, 7)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=1.0)
        o = bpy.context.object
        o.name = f"Billow {k}"
        for tx, st in ((tex, 0.45), (tex2, 0.05)):
            d = o.modifiers.new("Puff", "DISPLACE")
            d.texture = tx
            d.texture_coords = "LOCAL"
            d.strength = st
            d.mid_level = 0.45
        bpy.ops.object.shade_smooth()
        o.data.materials.append(mt_g if rnd.random() < 0.22 else mt_w)
        billows.append({"obj": o, "home": home, "vel": vel, "born": born, "r0": r0, "kind": kind,
                        "spin": rnd.uniform(-0.2, 0.2), "seed": rnd.uniform(0, 100)})
    return billows


def water(nozzle_points):
    """The sound suppression water: an arc of water from each rainbird toward the flame hole, and sheets pouring into the hole."""
    mt = bpy.data.materials.new("Water spray")
    mt.use_nodes = True
    nt = mt.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.85, 0.9, 0.95, 1)
    b.inputs["Roughness"].default_value = 0.25
    b.inputs["Transmission Weight"].default_value = 0.3
    b.inputs["Subsurface Weight"].default_value = 0.6
    jets = []
    for p in nozzle_points:
        d = (Vector((0.0, 0.0, 0.0)) - p)
        d.z = 0.0
        d.normalize()
        pts = []
        for i in range(24):
            s = i / 23
            q = p + d * (s * 11.0) + Vector((0.0, 0.0, 2.4 + 9.0 * s * (1 - s) * 1.6 - 1.5 * s))
            pts.append(q)
        cu = bpy.data.curves.new("Rainbird jet", "CURVE")
        cu.dimensions = "3D"
        sp = cu.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for i, q in enumerate(pts):
            s = i / 23
            sp.points[i].co = (q.x, q.y, q.z, 1.0)
            sp.points[i].radius = 0.5 + 2.2 * s
        cu.bevel_depth = 0.45
        cu.bevel_resolution = 3
        o = bpy.data.objects.new("Rainbird jet", cu)
        bpy.context.scene.collection.objects.link(o)
        o.data.materials.append(mt)
        jets.append(o)
    # the falls into the flame hole: four sheets of water down the hole's walls
    falls = []
    hx, hy = HOLE
    for sx, sy, w, dpt in ((-1, 0, hy, 0.6), (1, 0, hy, 0.6), (0, -1, hx, 0.6), (0, 1, hx, 0.6)):
        o = _box("Water fall", (sx * (hx / 2 - 0.4), sy * (hy / 2 - 0.4), -BASE[2] / 2 - 2.0),
                 (dpt if sx else w * 0.9, dpt if sy else w * 0.9, BASE[2] + 4.0), mt)
        falls.append(o)
    return {"jets": jets, "falls": falls}


def place_rocket(rk, h: float):
    rk["root"].matrix_world = Matrix.Translation((0.0, 0.0, h))


def place_plumes(pl, t: float, h: float):
    """Plume size and brightness from the model's flame strength; the plumes stretch from the nozzles down to the deflector."""
    f = m.flame(t)
    core_on = t >= m.CORE_IGNITION_T
    srb_on = t >= 0
    z_top = h - 0.5
    z_bot = PAD_Z - TRENCH_D + 2.0
    length = z_top - z_bot
    for p in pl["srb"]:
        p.hide_render = not srb_on
        if srb_on:
            k = min(1.0, t / 0.12 + 0.15)
            p.location = (0.0, p["axis_y"] * 0.85, z_top - length * 0.5 * k)
            p.scale = (2.6 + 2.6 * k, 2.6 + 2.6 * k, length * 0.5 * k)
            mt = p.data.materials[0].node_tree.nodes
            mt["Drift"].inputs["Location"].default_value = (0.0, 0.0, 40.0 * t)
    for p in pl["core"]:
        p.hide_render = not core_on
        if core_on:
            ox, oy = p["off"]
            k = min(1.0, (t - m.CORE_IGNITION_T) / 1.5)
            p.location = (ox, oy, z_top + 1.0 - length * 0.45 * k)
            p.scale = (1.4, 1.4, max(0.5, length * 0.45 * k))
            mt = p.data.materials[0].node_tree.nodes
            mt["Drift"].inputs["Location"].default_value = (0.0, 0.0, 30.0 * t)
    flash = 0.0 if t < 0 else 1.0 + 2.5 * math.exp(-t / 0.35)              # the boosters' ignition flash
    for lp in pl["lamps"]:
        lp.data.energy = 4.0e7 * f * lp["k"] * (flash if lp.location.z > 0 else 1.0)
        if lp.location.z > 0:
            lp.location.z = 4.0 + 0.5 * h
    return f


def place_steam(billows, t: float, keep_clear=()):
    """Each billow is born at its time, swells and drifts; the faster the exhaust, the faster it runs."""
    shown = 0
    for b in billows:
        age = t - b["born"]
        o = b["obj"]
        if age <= 0:
            o.hide_render = True
            continue
        o.hide_render = False
        shown += 1
        tau = 1.6                                              # air drag: the burst slows as it spreads
        drift = b["vel"] * tau * (1 - math.exp(-age / tau))
        r = b["r0"] * (1.0 + 0.9 * age) ** 0.75
        pos = b["home"] + drift
        if any((pos - Vector(cp)).length < r + 18.0 for cp in keep_clear):
            o.hide_render = True                               # never over a camera
            shown -= 1
            continue
        o.location = pos
        o.scale = (r * 1.15, r, r * 0.9)
        o.rotation_euler = (b["seed"], 0.5 * b["seed"], b["seed"] * 1.7 + b["spin"] * age)       # each billow shows its own part of the noise
    return shown


def place_water(wt, t: float, f: float):
    on = m.water_on(t)
    for o in wt["jets"] + wt["falls"]:
        o.hide_render = not on
