"""EP.42 photoreal close-up sets (Blender only), each built away from the station (the same true-scale Earth below them, the same
hard sunlight) and hidden unless its shot shows it:
- the stuffed Whipple shield at true thickness, cut away: 2 mm aluminium bumper, a crinkled MLI blanket, six layers of white
  Nextel ceramic cloth, six of yellow Kevlar, the 4.8 mm rear wall 11.4 cm behind the bumper; the junk, the hole, the molten
  spray (a cone of glowing droplets cooling from white to orange), the cloth layers bulging and holding;
- Columbus (NASA's model): its shield panels, one panel lifted on its standoff brackets so the gap to the hull shows;
- the Cupola (NASA's model) with a 7 mm chip in a window pane, Bumper inside it;
- a rifle bullet (copper jacket) and a paint fleck racing side by side;
- a spent rocket stage tumbling in orbit (tracked debris), and the station's thruster plumes.
No text anywhere."""
from __future__ import annotations

import math
import random

import bpy
from mathutils import Matrix, Vector

from benchmarks.identity import dummy
from benchmarks.space_shield import real_scene as rs
from benchmarks.space_shield import shield_motion as m

MODEL_UNIT = 0.0194                    # NASA's JSC 2011 module models: one unit (Columbus is 355 units, 6.9 m, long)
WHIPPLE_AT = Vector((0.0, 2000.0, 0.0))
COLUMBUS_AT = Vector((2000.0, 0.0, 0.0))
CUPOLA_AT = Vector((-2000.0, 0.0, 0.0))
RACE_AT = Vector((0.0, -2000.0, 0.0))
STAGE_AT = Vector((0.0, 0.0, 2000.0))
HALF = 0.20                            # the Whipple sample's half-size (m)
DROPS = 320


def _hide(obs):
    for o in obs:
        o.hide_render = True
    return obs


def _mat(name, colour, metal=0.0, rough=0.5, emit=None, strength=0.0):
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    b = mt.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*colour, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if emit is not None:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    return mt, b


def _weave(name, colour, scale, rough=0.75, sheen=0.0):
    """A woven cloth: a fine checker of over/under threads with a wave bump."""
    mt, b = _mat(name, colour, rough=rough)
    nt = mt.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    w1 = nt.nodes.new("ShaderNodeTexWave")
    w1.inputs["Scale"].default_value = scale
    w1.bands_direction = "X"
    w2 = nt.nodes.new("ShaderNodeTexWave")
    w2.inputs["Scale"].default_value = scale
    w2.bands_direction = "Y"
    for w in (w1, w2):
        nt.links.new(tc.outputs["Object"], w.inputs["Vector"])
    mx = nt.nodes.new("ShaderNodeMath")
    mx.operation = "MAXIMUM"
    nt.links.new(w1.outputs["Fac"], mx.inputs[0])
    nt.links.new(w2.outputs["Fac"], mx.inputs[1])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.5
    nt.links.new(mx.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    if sheen:
        b.inputs["Sheen Weight"].default_value = sheen
    return mt


def _grid(name, size_y, size_z, nx, ny, mat, at):
    """A subdivided square in the y-z plane (its vertices are moved each frame to bulge), centre at `at`, cut at y >= 0."""
    verts, faces = [], []
    for i in range(nx + 1):
        for j in range(ny + 1):
            verts.append((0.0, size_y * i / nx, -size_z / 2 + size_z * j / ny))
    for i in range(nx):
        for j in range(ny):
            a = i * (ny + 1) + j
            faces.append((a, a + 1, a + ny + 2, a + ny + 1))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    ob.location = at
    ob.data.materials.append(mat)
    ob["rest"] = [c for v in verts for c in v]
    return ob


def _box(name, centre, size, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=centre)
    ob = bpy.context.object
    ob.name = name
    ob.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.data.materials.append(mat)
    return ob


def _ico(name, r, at, mat, sub=2):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=at)
    ob = bpy.context.object
    ob.name = name
    ob.data.materials.append(mat)
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def whipple():
    """The shield sample (impact axis +x, the bumper's outer face at x = 0, the sample cut away at y = 0 so the layers show)."""
    c = WHIPPLE_AT
    al, _ = _mat("Whipple aluminium", (0.78, 0.79, 0.81), metal=1.0, rough=0.32)
    cut, _ = _mat("Whipple cut face", (0.9, 0.9, 0.92), metal=1.0, rough=0.18)
    foil = _weave("MLI foil", (0.86, 0.72, 0.38), 400.0, rough=0.25)
    nb = foil.node_tree.nodes.get("Principled BSDF")
    nb.inputs["Metallic"].default_value = 0.9
    nextel = _weave("Nextel cloth", (0.92, 0.9, 0.84), 900.0, rough=0.85, sheen=0.3)
    kevlar = _weave("Kevlar cloth", (0.95, 0.75, 0.2), 900.0, rough=0.7, sheen=0.4)
    P = []
    bumper = _box("Whipple bumper", tuple(c + Vector((m.BUMPER_T / 2, HALF / 2, 0.0))), (m.BUMPER_T, HALF, 2 * HALF), al)
    cutter = _ico("Whipple hole cutter", 1.0, tuple(c), al)
    cutter.hide_render = True
    cutter.display_type = "WIRE"
    cutter.scale = (1e-4,) * 3
    boo = bumper.modifiers.new("Hole", "BOOLEAN")
    boo.operation, boo.object, boo.solver = "DIFFERENCE", cutter, "EXACT"
    P.append(bumper)
    wall = _box("Whipple rear wall", tuple(c + Vector((m.STANDOFF - m.WALL_T / 2, HALF / 2, 0.0))), (m.WALL_T, HALF, 2 * HALF), al)
    P.append(wall)
    layers = []
    mli = _grid("Whipple MLI", HALF, 2 * HALF, 40, 80, foil, tuple(c + Vector((m.MLI_X, 0.0, 0.0))))
    mli.modifiers.new("Thick", "SOLIDIFY").thickness = 0.004
    layers.append(mli)
    for k in range(m.N_NEXTEL):
        g = _grid(f"Whipple Nextel {k}", HALF, 2 * HALF, 40, 80, nextel, tuple(c + Vector((m.STUFF_X + 0.0016 * k, 0.0, 0.0))))
        g.modifiers.new("Thick", "SOLIDIFY").thickness = 0.0012
        layers.append(g)
    for k in range(m.N_KEVLAR):
        x = m.STUFF_X + 0.0016 * m.N_NEXTEL + 0.002 + 0.0016 * k
        g = _grid(f"Whipple Kevlar {k}", HALF, 2 * HALF, 40, 80, kevlar, tuple(c + Vector((x, 0.0, 0.0))))
        g.modifiers.new("Thick", "SOLIDIFY").thickness = 0.0012
        layers.append(g)
    P += layers
    for k, z in enumerate((-HALF, HALF)):                                   # the standoff brackets top and bottom
        P.append(_box(f"Whipple bracket {k}", tuple(c + Vector((m.STANDOFF / 2, HALF / 2, z * 0.985))), (m.STANDOFF, HALF, 0.004), cut))
    frag, _ = _mat("Junk aluminium", (0.6, 0.6, 0.62), metal=1.0, rough=0.4)
    junk = _ico("Whipple junk", m.D_PELLET / 2, tuple(c), frag, sub=1)
    junk.scale = (1.0, 0.9, 1.1)
    hot, hb = _mat("Molten spray", (1.0, 0.6, 0.25), emit=(1.0, 0.62, 0.28), strength=30.0)
    rng = random.Random(4250)
    drops = []
    for k in range(DROPS):
        a = m.CLOUD_HALF_ANGLE * math.sqrt(rng.random())
        th = rng.uniform(0, 2 * math.pi)
        d = _ico(f"Spray drop {k}", rng.uniform(0.0004, 0.0013), tuple(c), hot, sub=1)
        d["dir"] = (math.cos(a), math.sin(a) * math.cos(th), math.sin(a) * math.sin(th))
        d["speed"] = rng.uniform(0.6, 1.0)
        drops.append(d)
    back = []
    for k in range(60):                                                     # ejecta thrown back out of the bumper's face
        a = rng.uniform(0.25, 1.25)
        th = rng.uniform(0, 2 * math.pi)
        d = _ico(f"Ejecta {k}", rng.uniform(0.0004, 0.001), tuple(c), hot, sub=1)
        d["dir"] = (-math.cos(a), math.sin(a) * math.cos(th), math.sin(a) * math.sin(th))
        d["speed"] = rng.uniform(0.04, 0.15)
        back.append(d)
    flash_m, _ = _mat("Impact flash", (1, 1, 1), emit=(1.0, 0.92, 0.8), strength=60.0)
    flash = _ico("Impact flash", 1.0, tuple(c), flash_m)
    bpy.ops.object.light_add(type="POINT", location=tuple(c + Vector((0.03, 0.04, 0.0))))
    glow = bpy.context.object
    glow.name = "Spray light"
    glow.data.color, glow.data.shadow_soft_size = (1.0, 0.65, 0.35), 0.01
    every = P + [junk, flash, glow] + drops + back
    return {"all": _hide(every), "bumper": bumper, "cutter": cutter, "layers": layers, "junk": junk, "drops": drops, "back": back,
            "flash": flash, "glow": glow, "hot": hb}


def _import(path, at, unit=MODEL_UNIT, rot=Matrix.Identity(4)):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    new = [o for o in bpy.data.objects if o not in before]
    for im in bpy.data.images:
        if im.size[0] == 0 and "gen-module-side" in im.name:
            im.filepath = str(rs.ASSETS / "columbus/gen-module-side-c.png")
            im.reload()
    for o in new:
        if o.parent is None:
            o.matrix_world = Matrix.Translation(at) @ rot @ Matrix.Scale(unit, 4) @ o.matrix_world
    bpy.context.view_layer.update()
    return new


def _bbox(obs):
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in obs:
        if o.type != "MESH":
            continue
        for cc in o.bound_box:
            w = o.matrix_world @ Vector(cc)
            lo, hi = Vector(map(min, lo, w)), Vector(map(max, hi, w))
    return lo, hi


def columbus():
    """Columbus, its axis along y, and a shield panel lifted 11.4 cm on four brackets above its side (+x side) to show the gap."""
    new = _import(rs.ASSETS / "columbus/columbus.glb", COLUMBUS_AT, rot=Matrix.Rotation(math.pi / 2, 4, "Z"))
    cloth = bpy.data.materials.get("ISS beta cloth")                   # the station's white beta-cloth (real_scene), smooth-shaded
    for o in new:
        if o.type == "MESH":
            bpy.context.view_layer.objects.active = o
            o.select_set(True)
            if o.data.has_custom_normals:
                bpy.ops.mesh.customdata_custom_splitnormals_clear()
            o.select_set(False)
            for p in o.data.polygons:
                p.use_smooth = True
            for sl in o.material_slots:
                if cloth and sl.material and sl.material.name.split(".")[0] not in ("foil", "gray-payload", "hatchmetal"):
                    sl.material = cloth
    lo, hi = _bbox(new)
    al, _ = _mat("Lifted panel", (0.8, 0.8, 0.8), metal=0.85, rough=0.35)
    br, _ = _mat("Panel bracket", (0.3, 0.3, 0.32), metal=0.9, rough=0.4)
    hull, _ = _mat("Columbus hull", (0.7, 0.71, 0.73), metal=0.9, rough=0.3)
    mid_y = (lo.y + hi.y) / 2 + 0.4
    top = hi.z                                                         # the sunlit top of the module
    panel = _box("Lifted shield panel", (COLUMBUS_AT.x, mid_y, top + 0.03), (0.9, 1.0, 0.006), al)
    gap = []
    for k, (dx, dy) in enumerate(((-0.4, -0.45), (0.4, -0.45), (-0.4, 0.45), (0.4, 0.45))):
        gap.append(_box(f"Standoff bracket {k}", (COLUMBUS_AT.x + dx, mid_y + dy, top - m.STANDOFF / 2 + 0.03), (0.03, 0.03, m.STANDOFF), br))
    patch = _box("Exposed hull", (COLUMBUS_AT.x, mid_y, top - m.STANDOFF + 0.03), (0.9, 1.0, 0.01), hull)
    r_out = top - COLUMBUS_AT.z
    every = new + [panel, patch] + gap
    return {"all": _hide(every), "panel": panel, "box": (lo, hi), "mid_y": mid_y, "r": r_out, "lift_z": top}


def cupola():
    """The Cupola turned to face the Earth (its top window down, -z, as on the station), a 7 mm chip with fine radial cracks in the
    top window's pane (as in Tim Peake's 2016 photo), Bumper floating inside."""
    new = _import(rs.ASSETS / "cupola_open.glb", CUPOLA_AT, rot=Matrix.Rotation(math.pi / 2, 4, "X"))
    lo, hi = _bbox(new)
    ctr = (lo + hi) / 2
    for o in new:
        if o.parent is None:
            o.matrix_world = Matrix.Translation(CUPOLA_AT - ctr) @ o.matrix_world
    bpy.context.view_layer.update()
    lo, hi = _bbox(new)
    pts = []
    for o in new:
        if o.type != "MESH":
            continue
        for s in o.material_slots:
            if s.material and "glass" in s.material.name:
                mt = s.material
                mt.use_nodes = True
                b = mt.node_tree.nodes.get("Principled BSDF")
                b.inputs["Base Color"].default_value = (0.9, 0.94, 0.97, 1)
                b.inputs["Transmission Weight"].default_value = 1.0
                b.inputs["Roughness"].default_value = 0.0
                b.inputs["IOR"].default_value = 1.46
        mw = o.matrix_world
        n3 = mw.to_3x3().normalized()
        for p in o.data.polygons:
            sl = o.material_slots[p.material_index].material if o.material_slots else None
            if sl and "glass" in sl.name and (n3 @ p.normal).z < -0.9:
                pts.append(mw @ p.center)
    top = sum(pts, Vector()) / len(pts) if pts else Vector((CUPOLA_AT.x, CUPOLA_AT.y, lo.z + 0.05))
    chip_at = Vector((top.x + 0.12, top.y - 0.08, min(p.z for p in pts) if pts else top.z))
    chip_m, _ = _mat("Chip", (0.97, 0.98, 1.0), rough=0.85, emit=(0.6, 0.65, 0.7), strength=0.6)
    chip = _ico("Window chip", 0.0035, tuple(chip_at), chip_m, sub=3)
    chip.scale = (1.0, 1.0, 0.25)
    cracks = []
    rng = random.Random(4251)
    for k in range(9):
        a = 2 * math.pi * k / 9 + rng.uniform(-0.2, 0.2)
        L = rng.uniform(0.004, 0.009)
        cr = _box(f"Chip crack {k}", tuple(chip_at + Vector((math.cos(a) * L / 2, math.sin(a) * L / 2, 0.0004))), (L, 0.0002, 0.0003), chip_m)
        cr.rotation_euler = (0.0, 0.0, a)
        cracks.append(cr)
    bum = dummy.build("Bumper")
    dummy.pose(bum, seated=False)
    every = new + [chip] + cracks + bum["parts"]
    return {"all": _hide(every), "chip": chip, "chip_at": chip_at, "cracks": cracks, "bumper": bum, "box": (lo, hi), "top": top,
            "glass_faces": len(pts)}


def race():
    """A 5.56 mm-ish rifle bullet (copper jacket, lead tip) and a white paint fleck, flying along +y side by side."""
    cu, _ = _mat("Bullet copper", (0.85, 0.48, 0.3), metal=1.0, rough=0.22)
    prof = [(0.0, 0.0), (0.004, 0.0018), (0.010, 0.0026), (0.017, 0.0028), (0.023, 0.0028), (0.024, 0.0022), (0.0245, 0.0)]
    verts, faces = [], []
    n = 32
    for (y, r) in prof:
        for k in range(n):
            a = 2 * math.pi * k / n
            verts.append((r * math.cos(a), -y, r * math.sin(a)))
    for i in range(len(prof) - 1):
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            faces.append((a, b, b + n, a + n))
    me = bpy.data.meshes.new("Bullet")
    me.from_pydata(verts, [], faces)
    for p in me.polygons:
        p.use_smooth = True
    bullet = bpy.data.objects.new("Bullet", me)
    bpy.context.collection.objects.link(bullet)
    bullet.data.materials.append(cu)
    paint, _ = _mat("Paint fleck", (0.92, 0.92, 0.9), rough=0.6)
    fleck = _box("Paint fleck", tuple(RACE_AT), (0.003, 0.0035, 0.0006), paint)
    trail_m, _ = _mat("Fleck trail", (1, 1, 1), emit=(0.85, 0.9, 1.0), strength=3.0)
    trail = _box("Fleck trail", tuple(RACE_AT), (0.0006, 0.4, 0.0006), trail_m)
    btrail = _box("Bullet trail", tuple(RACE_AT), (0.0008, 0.04, 0.0008), trail_m)
    every = [bullet, fleck, trail, btrail]
    return {"all": _hide(every), "bullet": bullet, "fleck": fleck, "trail": trail, "btrail": btrail}


def rocket_stage():
    """A spent upper stage (11 m, 3.9 m across, a faded white and orange-brown body, a nozzle), tumbling slowly."""
    body, _ = _mat("Stage body", (0.5, 0.48, 0.44), metal=0.3, rough=0.6)
    band, _ = _mat("Stage band", (0.45, 0.25, 0.12), metal=0.2, rough=0.7)
    noz, _ = _mat("Stage nozzle", (0.18, 0.17, 0.16), metal=0.9, rough=0.45)
    root = bpy.data.objects.new("Stage root", None)
    bpy.context.collection.objects.link(root)
    root.location = STAGE_AT
    P = []
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=1.95, depth=9.0, location=(0, 0, 0))
    P.append(bpy.context.object)
    P[-1].data.materials.append(body)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=1.97, depth=1.2, location=(0, 0, 2.6))
    P.append(bpy.context.object)
    P[-1].data.materials.append(band)
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=1.2, radius2=0.45, depth=1.8, location=(0, 0, -5.4))
    P.append(bpy.context.object)
    P[-1].data.materials.append(noz)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1.95, location=(0, 0, 4.5))
    P.append(bpy.context.object)
    P[-1].scale = (1, 1, 0.45)
    P[-1].data.materials.append(body)
    for o in P:
        for p in o.data.polygons:
            p.use_smooth = True
        o.parent = root
    return {"all": _hide(P), "root": root}


def plumes(iss_box):
    """Thruster plumes at the station's aft end (the Russian segment, -y): faint glowing cones (in vacuum they are nearly
    invisible; a soft blue-white glow is shown)."""
    lo, hi = iss_box
    mt = bpy.data.materials.new("Plume")
    mt.use_nodes = True
    nt = mt.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.75, 0.82, 1.0, 1)
    em.inputs["Strength"].default_value = 6.0
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.4
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], mix.inputs["Fac"])
    nt.links.new(em.outputs["Emission"], mix.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    P = []
    for k, dx in enumerate((-0.8, 0.8)):
        bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=1.6, radius2=0.12, depth=7.0, location=(dx, lo.y - 3.5, 0.0), rotation=(-math.pi / 2, 0, 0))
        o = bpy.context.object
        o.name = f"Thruster plume {k}"
        o.data.materials.append(mt)
        P.append(o)
    return {"all": _hide(P), "material": em}
