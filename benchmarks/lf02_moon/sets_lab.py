"""Long-form 2 set "lab": a dim processing hangar after the flight. The crew module back on land on its cradle, its heat shield on a
display stand (Avcoat face out): clean before flight, or charred with the char-loss spots (103 for Artemis I, 9 for Artemis II,
benchmarks/lf02_moon/shield_maps.py) and the four eroded separation-bolt sites; a work light raking across the face so every pit
throws a shadow; a scanner's line sweeping the face; two Avcoat test blocks on a bench; and Bumper (the channel's crash-test dummy),
who did not get to go."""
from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from benchmarks.identity import dummy
from benchmarks.lf02_moon import common as c
from benchmarks.lf02_moon import shield_maps as sm
from benchmarks.reentry_shield import orion

SHIELD_AT = Vector((0.0, 0.0, 2.75))
CAPSULE_AT = Vector((-9.5, 5.0, 1.1))
BUMPER_AT = Vector((-6.2, 0.4, 0.0))
BENCH_AT = Vector((5.5, -3.0, 0.0))
EXPOSURE = 0.0

CAMS = {
    "reveal": (c.cam((0.6, -17.0, 2.2), (0.0, 0.0, 2.75), 40.0), c.cam((0.4, -11.5, 2.5), (0.0, 0.0, 2.75), 40.0), {"spots": 103, "light": "rake"}),
    "shield_clean": (c.cam((7.0, -12.0, 2.4), (0.0, 0.0, 2.6), 32.0), c.cam((6.0, -10.5, 2.4), (0.0, 0.0, 2.6), 32.0), {"spots": 0, "light": "bright"}),
    "arrive": (c.cam((-1.0, -9.0, 2.6), (-9.5, 5.0, 2.2), 30.0), c.cam((-3.0, -7.5, 2.4), (-9.5, 5.0, 2.2), 30.0), {"spots": 103, "light": "bright"}),
    "pits": (c.cam((2.2, -6.0, 3.2), (0.3, 0.0, 3.1), 50.0), c.cam((1.9, -5.3, 3.15), (0.3, 0.0, 3.1), 50.0), {"spots": 103, "light": "rake"}),
    "pit_macro": (c.cam((0.0, -1.2, 0.0), (0.0, 0.0, 0.0), 60.0, 4.0), c.cam((0.0, -1.0, 0.0), (0.0, 0.0, 0.0), 60.0, 4.0), {"spots": 103, "light": "rake", "macro": True}),
    "pits_wide": (c.cam((-1.0, -10.0, 2.9), (0.0, 0.0, 2.75), 35.0), c.cam((-0.8, -9.0, 2.85), (0.0, 0.0, 2.75), 35.0), {"spots": 103, "light": "rake"}),
    "blocks": (c.cam((2.0, -3.6, 3.6), (0.4, 0.0, 3.0), 45.0, 5.6), c.cam((1.7, -3.1, 3.5), (0.4, 0.0, 3.0), 45.0, 5.6), {"spots": 0, "light": "rake"}),
    "bolts": (c.cam((0.0, -1.6, 0.0), (0.0, 0.0, 0.0), 50.0, 4.0), c.cam((0.0, -1.35, 0.0), (0.0, 0.0, 0.0), 50.0, 4.0), {"spots": 103, "light": "rake", "bolt": True}),
    "scan": (c.cam((-5.0, -8.5, 3.0), (0.0, 0.0, 2.75), 35.0), c.cam((-2.0, -9.6, 3.0), (0.0, 0.0, 2.75), 35.0), {"spots": 103, "light": "dim", "scan": True}),
    "two_blocks": (c.cam((5.5, -4.3, 1.45), (5.5, -3.0, 1.0), 50.0, 2.8), c.cam((5.45, -4.1, 1.38), (5.5, -3.0, 1.0), 50.0, 2.8), {"spots": 103, "light": "bench"}),
    "nine": (c.cam((-1.0, -10.0, 2.9), (0.0, 0.0, 2.75), 35.0), c.cam((-0.6, -8.8, 2.85), (0.0, 0.0, 2.75), 35.0), {"spots": 9, "light": "rake"}),
    "bumper_crossed": (c.cam((-4.4, -4.2, 1.55), (-6.6, 1.5, 1.25), 35.0), c.cam((-4.6, -3.8, 1.5), (-6.6, 1.5, 1.25), 35.0), {"spots": 103, "light": "bright", "bumper": "crossed"}),
    "bumper_shrug": (c.cam((-4.6, -3.6, 1.5), (-6.3, 0.6, 1.2), 40.0), c.cam((-4.8, -3.3, 1.45), (-6.3, 0.6, 1.2), 40.0), {"spots": 103, "light": "bright", "bumper": "shrug"}),
    "bumper_end": (c.cam((-3.6, -5.5, 1.3), (-7.5, 3.0, 1.8), 30.0), c.cam((-3.9, -5.0, 1.3), (-7.5, 3.0, 1.8), 30.0), {"spots": 103, "light": "bright", "bumper": "end"}),
}


def _img(name, arr):
    h, w = arr.shape
    im = bpy.data.images.new(name, w, h, alpha=False, float_buffer=True)
    im.colorspace_settings.name = "Non-Color"                      # before the pixels: changing it afterwards blanks a generated image
    px = np.zeros((h, w, 4), dtype=np.float32)
    px[..., 0] = px[..., 1] = px[..., 2] = arr
    px[..., 3] = 1.0
    im.pixels.foreach_set(px.ravel())
    im.update()
    im.pack()
    return im


def shield_material(name, spots: int):
    """Avcoat: clean (light grey-khaki blocks) when spots == 0; otherwise charred black with `spots` lighter, sunken patches where
    the char broke away, and the bolt sites."""
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    nt = mt.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / (2 * sm.RIM), 1 / (2 * sm.RIM), 1.0)
    mp.inputs["Location"].default_value = (0.5, 0.5, 0.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    brick = nt.nodes.new("ShaderNodeTexBrick")                     # the Avcoat blocks (about 186 of them)
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Mortar Size"].default_value = 0.0025
    brick.inputs["Brick Width"].default_value = 0.42 / (2 * sm.RIM) * 1.0
    brick.inputs["Row Height"].default_value = 0.42 / (2 * sm.RIM)
    brick.offset = 0.5
    nt.links.new(mp.outputs["Vector"], brick.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 160.0
    nz.inputs["Detail"].default_value = 8.0
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.004
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    if spots == 0:
        col = nt.nodes.new("ShaderNodeMix")
        col.data_type = "RGBA"
        nt.links.new(brick.outputs["Fac"], col.inputs["Factor"])
        col.inputs["A"].default_value = (0.40, 0.38, 0.33, 1)
        col.inputs["B"].default_value = (0.16, 0.15, 0.13, 1)
        nt.links.new(col.outputs["Result"], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = 0.7
        h = nt.nodes.new("ShaderNodeMath")
        h.operation = "MULTIPLY_ADD"
        h.inputs[1].default_value, h.inputs[2].default_value = -0.5, 0.0
        nt.links.new(brick.outputs["Fac"], h.inputs[0])
        nt.links.new(h.outputs[0], bump.inputs["Height"])
        bump.inputs["Strength"].default_value = 0.6
        return mt
    cmap = nt.nodes.new("ShaderNodeTexImage")
    cmap.image = _img(f"Char loss {spots}", sm.char_map(spots, seed=103 if spots > 20 else 9))
    cmap.extension = "CLIP"
    nt.links.new(mp.outputs["Vector"], cmap.inputs["Vector"])
    bmap = nt.nodes.new("ShaderNodeTexImage")
    bmap.image = _img(f"Bolt sites {spots}", sm.bolt_map())
    bmap.extension = "CLIP"
    nt.links.new(mp.outputs["Vector"], bmap.inputs["Vector"])
    char = nt.nodes.new("ShaderNodeMix")                           # char: near black, a little brown, mottled
    char.data_type = "RGBA"
    nt.links.new(nz.outputs["Fac"], char.inputs["Factor"])
    char.inputs["A"].default_value = (0.012, 0.011, 0.01, 1)
    char.inputs["B"].default_value = (0.035, 0.03, 0.026, 1)
    under = nt.nodes.new("ShaderNodeMix")                          # where the char broke away: the paler layer beneath
    under.data_type = "RGBA"
    nt.links.new(nz.outputs["Fac"], under.inputs["Factor"])
    under.inputs["A"].default_value = (0.20, 0.16, 0.12, 1)
    under.inputs["B"].default_value = (0.30, 0.25, 0.19, 1)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(cmap.outputs["Color"], mix.inputs["Factor"])
    nt.links.new(char.outputs["Result"], mix.inputs["A"])
    nt.links.new(under.outputs["Result"], mix.inputs["B"])
    bolt = nt.nodes.new("ShaderNodeMix")                           # the bolt sites: eroded metal, heat-tinted
    bolt.data_type = "RGBA"
    nt.links.new(bmap.outputs["Color"], bolt.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bolt.inputs["A"])
    bolt.inputs["B"].default_value = (0.32, 0.2, 0.12, 1)
    seam = nt.nodes.new("ShaderNodeMix")
    seam.data_type = "RGBA"
    nt.links.new(bolt.outputs["Result"], seam.inputs["A"])
    seam.inputs["B"].default_value = (0.012, 0.011, 0.01, 1)
    seam.clamp_factor = True
    fac = nt.nodes.new("ShaderNodeMath")                           # after flight the seams are only faintly darker
    fac.operation = "MULTIPLY"
    fac.inputs[1].default_value = 0.45
    nt.links.new(brick.outputs["Fac"], fac.inputs[0])
    nt.links.new(fac.outputs[0], seam.inputs["Factor"])
    nt.links.new(seam.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.92
    met = nt.nodes.new("ShaderNodeMath")
    met.operation = "MULTIPLY"
    met.inputs[1].default_value = 0.7
    nt.links.new(bmap.outputs["Color"], met.inputs[0])
    nt.links.new(met.outputs[0], b.inputs["Metallic"])
    hgt = nt.nodes.new("ShaderNodeMath")                           # the spots sink; the char's surface is rough
    hgt.operation = "MULTIPLY_ADD"
    hgt.inputs[1].default_value = -1.0
    nt.links.new(cmap.outputs["Color"], hgt.inputs[0])
    nzh = nt.nodes.new("ShaderNodeMath")
    nzh.operation = "MULTIPLY"
    nzh.inputs[1].default_value = 0.25
    nt.links.new(nz.outputs["Fac"], nzh.inputs[0])
    nt.links.new(nzh.outputs[0], hgt.inputs[2])
    hs = nt.nodes.new("ShaderNodeMath")
    hs.operation = "SUBTRACT"
    nt.links.new(hgt.outputs[0], hs.inputs[0])
    nt.links.new(brick.outputs["Fac"], hs.inputs[1])
    nt.links.new(hs.outputs[0], bump.inputs["Height"])
    bump.inputs["Strength"].default_value = 1.0
    bump.inputs["Distance"].default_value = 0.012
    return mt


def _shield(name, spots):
    ob = orion._lathe(name, orion.shield_profile(), uv_tile="planar")
    ob.data.materials.append(shield_material(name, spots))
    rim = orion._lathe(name + " ring", [(2.515, 0.0), (2.53, 0.02), (2.53, 0.12), (2.40, 0.14)])
    rim.data.materials.append(c.mat(name + " ring", (0.35, 0.35, 0.36), rough=0.4, metal=0.9))
    rim.parent = ob
    return ob


def _hangar():
    objs = []
    con = c.mat("Hangar floor", (0.32, 0.31, 0.3), rough=0.6)
    nt = con.node_tree
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3.0
    nz.inputs["Detail"].default_value = 10.0
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].color = (0.2, 0.2, 0.2, 1)
    cr.color_ramp.elements[1].color = (0.38, 0.37, 0.35, 1)
    nt.links.new(nz.outputs["Fac"], cr.inputs["Fac"])
    nt.links.new(cr.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    rg = nt.nodes.new("ShaderNodeMapRange")
    rg.inputs["To Min"].default_value, rg.inputs["To Max"].default_value = 0.25, 0.75
    nt.links.new(nz.outputs["Fac"], rg.inputs["Value"])
    nt.links.new(rg.outputs["Result"], nt.nodes["Principled BSDF"].inputs["Roughness"])
    bpy.ops.mesh.primitive_plane_add(size=80)
    fl = bpy.context.object
    fl.name = "Floor"
    fl.data.materials.append(con)
    objs.append(fl)
    wall = c.mat("Hangar wall", (0.18, 0.19, 0.2), rough=0.7, metal=0.2)
    wt = wall.node_tree
    wv = wt.nodes.new("ShaderNodeTexWave")
    wv.inputs["Scale"].default_value = 1.5
    wb = wt.nodes.new("ShaderNodeBump")
    wb.inputs["Strength"].default_value = 0.3
    wt.links.new(wv.outputs["Fac"], wb.inputs["Height"])
    wt.links.new(wb.outputs["Normal"], wt.nodes["Principled BSDF"].inputs["Normal"])
    for loc, sc in (((0, 22, 9), (40, 0.3, 9)), ((-22, 0, 9), (0.3, 40, 9)), ((22, 0, 9), (0.3, 40, 9)), ((0, -30, 9), (40, 0.3, 9)), ((0, 0, 18), (40, 40, 0.3))):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
        w = bpy.context.object
        w.scale = (sc[0] * 2, sc[1] * 2, sc[2] * 2) if sc[2] != 0.3 else (sc[0] * 2, sc[1] * 2, 0.6)
        w.name = "Hangar wall"
        w.data.materials.append(wall)
        objs.append(w)
    lights = []
    for ix in (-12, 0, 12):                                        # ceiling fixtures
        for iy in (-14, -2, 10):
            bpy.ops.object.light_add(type="AREA", location=(ix, iy, 16.5))
            lp = bpy.context.object
            lp.data.shape, lp.data.size, lp.data.size_y = "RECTANGLE", 3.0, 0.6
            lp.data.color = (1.0, 0.93, 0.82)
            lights.append(lp)
    stand = c.mat("Stand steel", (0.15, 0.22, 0.35), rough=0.45, metal=0.7)
    for dx in (-1.6, 1.6):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(dx, 0.6, 0.7))
        s = bpy.context.object
        s.scale = (0.25, 0.25, 1.4)
        s.data.materials.append(stand)
        objs.append(s)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0.6, 0.12))
    s = bpy.context.object
    s.scale = (4.2, 1.6, 0.24)
    s.data.materials.append(stand)
    objs.append(s)
    # the capsule's cradle
    bpy.ops.mesh.primitive_cylinder_add(radius=2.6, depth=0.9, vertices=64, location=(CAPSULE_AT.x, CAPSULE_AT.y, 0.45))
    cr2 = bpy.context.object
    cr2.data.materials.append(stand)
    objs.append(cr2)
    # the bench with two Avcoat test blocks
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(BENCH_AT.x, BENCH_AT.y, 0.45))
    bench = bpy.context.object
    bench.scale = (1.6, 0.8, 0.9)
    bench.data.materials.append(c.mat("Bench", (0.12, 0.12, 0.13), rough=0.5, metal=0.6))
    objs.append(bench)
    return objs, lights


def _block(name, at, cracked):
    """An Avcoat test block (charred on top), cracked from the inside or whole."""
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=at)
    bl = bpy.context.object
    bl.name = name
    bl.scale = (0.3, 0.3, 0.09)
    bpy.ops.object.transform_apply(scale=True)
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    nt = mt.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    top = nt.nodes.new("ShaderNodeMapRange")                       # char on top, pyrolysis band, pale virgin Avcoat below
    top.inputs["From Min"].default_value, top.inputs["From Max"].default_value = -0.01, 0.04
    nt.links.new(sep.outputs["Z"], top.inputs["Value"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.42, 0.39, 0.33, 1)
    ramp.color_ramp.elements[1].color = (0.025, 0.022, 0.02, 1)
    ramp.color_ramp.elements[1].position = 0.7
    nt.links.new(top.outputs["Result"], ramp.inputs["Fac"])
    b.inputs["Roughness"].default_value = 0.9
    if cracked:
        vo = nt.nodes.new("ShaderNodeTexVoronoi")
        vo.feature = "DISTANCE_TO_EDGE"
        vo.inputs["Scale"].default_value = 9.0
        nt.links.new(tc.outputs["Object"], vo.inputs["Vector"])
        cr = nt.nodes.new("ShaderNodeMapRange")
        cr.inputs["From Min"].default_value, cr.inputs["From Max"].default_value = 0.0, 0.03
        cr.inputs["To Min"].default_value, cr.inputs["To Max"].default_value = 0.0, 1.0
        nt.links.new(vo.outputs["Distance"], cr.inputs["Value"])
        mul = nt.nodes.new("ShaderNodeMix")
        mul.data_type = "RGBA"
        mul.blend_type = "MULTIPLY"
        mul.inputs["Factor"].default_value = 1.0
        nt.links.new(ramp.outputs["Color"], mul.inputs["A"])
        nt.links.new(cr.outputs["Result"], mul.inputs["B"])
        nt.links.new(mul.outputs["Result"], b.inputs["Base Color"])
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = 0.8
        nt.links.new(cr.outputs["Result"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    else:
        nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    bl.data.materials.append(mt)
    return bl


def _tiny_parachute():
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.16, segments=24, ring_count=12)
    p = bpy.context.object
    p.name = "Tiny parachute"
    p.scale = (1.0, 1.0, 0.55)
    bpy.ops.object.transform_apply(scale=True)
    mt = c.mat("Tiny parachute", (0.9, 0.35, 0.05), rough=0.6)
    nt = mt.node_tree
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type = "RINGS"
    wv.rings_direction = "Z"
    wv.inputs["Scale"].default_value = 0.0
    gr = nt.nodes.new("ShaderNodeTexGradient")
    gr.gradient_type = "RADIAL"
    mx = nt.nodes.new("ShaderNodeMath")
    mx.operation = "SNAP"
    mx.inputs[1].default_value = 0.125
    tco = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(tco.outputs["Object"], gr.inputs["Vector"])
    nt.links.new(gr.outputs["Fac"], mx.inputs[0])
    md = nt.nodes.new("ShaderNodeMath")
    md.operation = "PINGPONG"
    md.inputs[1].default_value = 0.125
    nt.links.new(mx.outputs[0], md.inputs[0])
    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.06
    nt.links.new(md.outputs[0], gt.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(gt.outputs[0], mix.inputs["Factor"])
    mix.inputs["A"].default_value = (0.92, 0.92, 0.9, 1)
    mix.inputs["B"].default_value = (0.9, 0.3, 0.04, 1)
    nt.links.new(mix.outputs["Result"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    p.data.materials.append(mt)
    return p


def build(sc, camob):
    sc.world = bpy.data.worlds.new("Hangar air")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.01, 0.011, 0.012, 1)
    hangar, ceiling = _hangar()
    shields = {n: _shield(f"Heat shield {n}", n) for n in (0, 9, 103)}
    for sh in shields.values():
        sh.matrix_world = Matrix.Translation(SHIELD_AT) @ Matrix.Rotation(math.radians(-90), 4, "X")
    cap = orion.build()
    for o in cap["shells"] + cap["lamps"]:
        o.hide_render = True
    cap["shield_glow"].outputs[0].default_value = 0.0
    cap["root"].location = CAPSULE_AT
    blocks = [_block("Avcoat block cracked", BENCH_AT + Vector((-0.22, 0.0, 0.945)), True),
              _block("Avcoat block whole", BENCH_AT + Vector((0.22, 0.0, 0.945)), False)]
    bum = dummy.build("Bumper")
    dummy.pose(bum, seated=False)
    bum["root"].location = BUMPER_AT + Vector((0, 0, 0.93))
    para = _tiny_parachute()
    bpy.ops.object.light_add(type="SPOT", location=(-6.5, -2.5, 3.2))      # the raking work light, low from the left
    rake = bpy.context.object
    rake.data.spot_size, rake.data.spot_blend, rake.data.shadow_soft_size = math.radians(55), 0.4, 0.05
    rake.data.color = (1.0, 0.9, 0.78)
    bpy.ops.object.light_add(type="SPOT", location=(5.5, -3.0, 3.0))
    bench_l = bpy.context.object
    bench_l.data.spot_size, bench_l.data.energy, bench_l.data.shadow_soft_size = math.radians(40), 250.0, 0.1
    bench_l.rotation_euler = Vector((0, 0, -1)).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.mesh.primitive_cube_add(size=1.0)                       # the scanner's line of light
    scan = bpy.context.object
    scan.name = "Scanner line"
    scan.scale = (0.012, 0.01, 5.2)
    scan.data.materials.append(c.mat("Scanner line", (0, 0, 0), emit=(1.0, 0.08, 0.05), strength=60.0))
    scan.visible_shadow = False
    c.bloom(sc, threshold=1.2, strength=0.25, size=0.5)
    return {"cam": camob, "shields": shields, "cap": cap, "blocks": blocks, "bum": bum, "para": para, "rake": rake, "bench": bench_l,
            "ceiling": ceiling, "scan": scan}


def _pose_bumper(b, mode, t):
    dummy.pose(b, seated=False)
    if mode == "crossed":                                          # arms folded, head turned to the capsule, a small huff
        for side, sx in (("L", -1), ("R", 1)):
            b[f"shoulder_{side}"].rotation_euler = (0.55, 0.0, sx * 0.15)
            b[f"elbow_{side}"].rotation_euler = (1.45, 0.0, -sx * 1.1)
        b["head"].rotation_euler = (0.05 + 0.04 * math.sin(2.0 * t), 0.0, 0.5)
    elif mode == "shrug":
        u = min(1.0, max(0.0, (t - 1.2) / 0.5))
        b["shoulder_R"].rotation_euler = (0.9, 0.0, 0.25)
        b["elbow_R"].rotation_euler = (1.3, 0.0, 0.0)
        b["shoulder_L"].rotation_euler = (0.2 + 0.6 * u, 0.0, -0.5 * u)
        b["elbow_L"].rotation_euler = (0.4 + 1.1 * u, 0.0, 0.0)
        b["torso"].rotation_euler = (0.0, 0.0, 0.0)
        b["head"].rotation_euler = (-0.1 * u, 0.2 * u, 0.0)
    else:                                                          # looking up at the capsule, holding the tiny parachute up
        b["shoulder_R"].rotation_euler = (1.6, 0.0, 0.2)
        b["elbow_R"].rotation_euler = (0.5, 0.0, 0.0)
        b["head"].rotation_euler = (-0.35, 0.0, 0.6)


def place(ctx, st):
    kind = st["kind"]
    ca, cb, ex = CAMS[kind]
    t, u = st["shot_t"], st["u"]
    spots = ex["spots"]
    for n, sh in ctx["shields"].items():
        c.show([sh] + list(sh.children), n == spots)
    light = ex["light"]
    for lp in ctx["ceiling"]:
        lp.data.energy = {"rake": 25.0, "bright": 350.0, "dim": 60.0, "bench": 40.0}[light]
    rk = ctx["rake"]
    rk.data.energy = {"rake": 2500.0, "bright": 500.0, "dim": 400.0, "bench": 0.0}[light]
    rk.rotation_euler = (SHIELD_AT + Vector((0.5, 0, 0.2)) - rk.location).to_track_quat("-Z", "Y").to_euler()
    ctx["bench"].data.energy = 250.0 if light == "bench" else 0.0
    ctx["scan"].hide_render = not ex.get("scan")
    if ex.get("scan"):
        x = -2.4 + 4.8 * u
        ctx["scan"].location = SHIELD_AT + Vector((x, -0.42, 0.0))
    b = ctx["bum"]
    c.show(b["parts"], bool(ex.get("bumper")))
    ctx["para"].hide_render = not ex.get("bumper") or ex.get("bumper") == "crossed"
    if ex.get("bumper"):
        _pose_bumper(b, ex["bumper"], t)
        b["root"].rotation_euler = (0, 0, math.radians({"crossed": 200, "shrug": 205, "end": 150}[ex["bumper"]]))
        bpy.context.view_layer.update()
        hand = b["elbow_R"].matrix_world @ Vector((0, 0, -0.34))
        ctx["para"].location = hand + Vector((0, 0, 0.12))
    cm = c.lerp_cam(ca, cb, u)
    if ex.get("macro") or ex.get("bolt"):                          # close on one spot, or on a bolt site, on the stand's face
        if ex.get("bolt"):
            a, r = sm.BOLTS[0]
            px, py = r * math.cos(a), r * math.sin(a)
        else:
            px, py, _ = max(sm.spots(103, 103), key=lambda s: s[2] - 0.02 * math.hypot(s[0], s[1]))
        rr = math.hypot(px, py)
        depth = 6.036 - math.sqrt(6.036 ** 2 - rr * rr)               # the cap's depth at that radius (the face is at local z = depth)
        p = SHIELD_AT + Vector((px, depth, -py))                   # the stand turns local z to world y and local y to world -z
        cm = dict(cm, loc=tuple(p + Vector(cm["loc"]) + Vector((0.12, 0, 0.08))), target=tuple(p + Vector(cm["target"])))
    c.apply_cam(ctx["cam"], cm, clip=(0.01, 400.0))
    return {"spots": spots, "light": light}
