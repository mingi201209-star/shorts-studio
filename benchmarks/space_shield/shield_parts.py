"""EP.42 scene parts (Blender only), detailed from the start. Low orbit, in sunlight:
- the Earth below: oceans, land, a cloud layer, the thin blue atmosphere glowing at the limb; black space with stars;
- a station module: a 9 m cylinder (4.2 m across) wrapped in its shield panels (quilted grey, rows of rivets), gold handrails, a
  docking ring and hatch at the end, a window, a truss behind it carrying two big solar wings (dark blue cells in a silver grid) and
  white radiator panels;
- the fragment of space junk, enlarged so it can be seen, glowing as it streaks in, and the flash where it hits;
- the shield close up (its own small set, in sunlight): the thin aluminium bumper sheet, a white thermal blanket and the thick
  pressure wall 10 cm behind it, cut away so the gap shows; the fragment; the hole it punches; the hot cloud of fragments behind.
No text anywhere."""
from __future__ import annotations

import math
import random

import bpy
from mathutils import Vector

from benchmarks.carrier_wire import detail as cw
from benchmarks.road_safety import render_jersey_barrier as base
from benchmarks.space_shield import shield_motion as m

material, cube = base.material, base.cube
_mesh, _cyl, _sphere, _rbox, emissive = cw._mesh, cw._cyl, cw._sphere, cw._rbox, cw.emissive

MOD_R = 2.1                       # module radius
SHIELD_R = 2.25                   # the shield panels' radius (the bumper, scaled up for the wide shot)
MOD_L = 9.0
EARTH_R = 3000.0
EARTH_C = (0.0, 0.0, -3650.0)
HIT_PHI = math.radians(-30.0)     # around the module's axis (x), from +z: on top, turned toward the camera
HIT = (1.2, SHIELD_R * math.sin(HIT_PHI), SHIELD_R * math.cos(HIT_PHI))
INCOMING = Vector((-0.7, -0.2, -0.68)).normalized()        # the fragment's direction of flight: down from the upper right
SET_AT = Vector((0.0, 0.0, 600.0))                         # the close-up shield set (above the module, out of the wide shot)
SET_HALF = 0.22                                            # the set's plates span +-0.22 m (and y >= 0: cut away)
FRAGS = 170
EJECTA = 40


def _hide(obs):
    for ob in obs:
        ob.hide_render = True
    return obs


def space_world(scene):
    """Black space with fine stars (a Voronoi point field)."""
    scene.world = bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    nt = scene.world.node_tree
    bg = nt.nodes.get("Background")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vo = nt.nodes.new("ShaderNodeTexVoronoi")
    vo.inputs["Scale"].default_value = 420.0
    vo.feature = "F1"
    nt.links.new(tc.outputs["Generated"], vo.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.0, (1.0, 1.0, 1.0, 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.035, (0.0, 0.0, 0.0, 1)
    nt.links.new(vo.outputs["Distance"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.6


def earth():
    """The planet (scaled down: 3 km radius, 650 m below the module; the camera sees its curve), its clouds and atmosphere."""
    mt = material("Earth surface", (0.05, 0.15, 0.4), rough=0.6)
    nt = mt.node_tree
    b = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 9.0
    n.inputs["Detail"].default_value = 10.0
    n.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Generated"], n.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.5, (0.02, 0.09, 0.28, 1)
    cr.elements[1].position, cr.elements[1].color = 0.62, (0.36, 0.3, 0.16, 1)
    for pos, col in ((0.535, (0.04, 0.2, 0.36, 1)), (0.55, (0.16, 0.26, 0.09, 1)), (0.58, (0.24, 0.3, 0.12, 1))):
        cr.elements.new(pos).color = col
    nt.links.new(n.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    planet = _sphere("Earth", EARTH_R, EARTH_C, mt)
    planet.data.polygons.foreach_set("use_smooth", [True] * len(planet.data.polygons))
    cl = material("Clouds", (1.0, 1.0, 1.0), rough=0.9)
    nt = cl.node_tree
    b = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 30.0
    n.inputs["Detail"].default_value = 12.0
    nt.links.new(tc.outputs["Generated"], n.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.52, (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.68, (1, 1, 1, 1)
    nt.links.new(n.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Alpha"])
    clouds = _sphere("Earth clouds", EARTH_R + 6.0, EARTH_C, cl)
    at = bpy.data.materials.new("Atmosphere")
    at.use_nodes = True
    nt = at.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.3, 0.55, 1.0, 1)
    em.inputs["Strength"].default_value = 1.2
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.03
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], mix.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    atmo = _sphere("Atmosphere", EARTH_R + 30.0, EARTH_C, at)
    for ob in (planet, clouds, atmo):
        for p in ob.data.polygons:
            p.use_smooth = True
        sub = ob.modifiers.new("Smooth", "SUBSURF")                # a round horizon, not a faceted one
        sub.levels, sub.render_levels = 3, 3
    return {"parts": [planet, clouds, atmo]}


def _quilt(name, colour):
    """The shield panels' look: brushed grey with a faint quilted dimple."""
    mt = material(name, colour, metal=0.55, rough=0.42)
    nt = mt.node_tree
    b = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    w = nt.nodes.new("ShaderNodeTexWave")
    w.inputs["Scale"].default_value = 9.0
    w.inputs["Distortion"].default_value = 1.5
    nt.links.new(tc.outputs["Object"], w.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    nt.links.new(w.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return mt


def module():
    """The module along x: core cylinder, 12 x 4 shield panels with gaps, rivet rows, handrails, docking ring, hatch, window,
    the truss behind with two solar wings and radiators."""
    panel = _quilt("Shield panel", (0.72, 0.73, 0.74))
    dark = material("Module core", (0.2, 0.2, 0.22), metal=0.4, rough=0.5)
    gold = material("Handrail gold", (0.85, 0.6, 0.15), metal=1.0, rough=0.3)
    ring_m = material("Docking ring", (0.82, 0.83, 0.85), metal=1.0, rough=0.25)
    P = [_cyl("Module core", MOD_R, MOD_L, (0, 0, 0), dark, rot=(0, math.pi / 2, 0), verts=48)]
    n_around, n_along = 12, 4
    seg = MOD_L / n_along
    for i in range(n_along):
        for j in range(n_around):
            a0 = 2 * math.pi * j / n_around + 0.012
            a1 = 2 * math.pi * (j + 1) / n_around - 0.012
            x0, x1 = -MOD_L / 2 + i * seg + 0.03, -MOD_L / 2 + (i + 1) * seg - 0.03
            verts, faces = [], []
            k = 6
            for s in range(k + 1):
                a = a0 + (a1 - a0) * s / k
                for x in (x0, x1):
                    verts.append((x, SHIELD_R * math.sin(a), SHIELD_R * math.cos(a)))
            for s in range(k):
                faces.append((2 * s, 2 * s + 1, 2 * s + 3, 2 * s + 2))
            ob = _mesh(f"Shield panel {i} {j}", verts, faces, panel, smooth=True)
            ob.modifiers.new("Thick", "SOLIDIFY").thickness = 0.03
            P.append(ob)
    for k in range(6):                                                       # handrails along the side facing us
        a = math.radians(-70 - 18 * (k % 3))
        x = -2.5 + 5.0 * (k // 3)
        y, z = (SHIELD_R + 0.12) * math.sin(a), (SHIELD_R + 0.12) * math.cos(a)
        P.append(_cyl(f"Handrail {k}", 0.025, 1.6, (x, y, z), gold, rot=(0, math.pi / 2, 0), verts=12))
        for e in (-0.7, 0.7):
            P.append(_cyl(f"Handrail post {k} {e}", 0.02, 0.14, (x + e, (SHIELD_R + 0.06) * math.sin(a), (SHIELD_R + 0.06) * math.cos(a)), gold,
                          rot=(a, 0, 0), verts=8))
    P.append(_cyl("Docking ring", 1.0, 0.35, (MOD_L / 2 + 0.2, 0, 0), ring_m, rot=(0, math.pi / 2, 0), verts=40))
    P.append(_cyl("Hatch", 0.7, 0.1, (MOD_L / 2 + 0.4, 0, 0), dark, rot=(0, math.pi / 2, 0), verts=32))
    P.append(_cyl("End cone", MOD_R, 0.6, (-MOD_L / 2 - 0.3, 0, 0), panel, rot=(0, math.pi / 2, 0), verts=48))
    win = _cyl("Window", 0.22, 0.06, (-2.0, -SHIELD_R * math.sin(math.radians(60)), SHIELD_R * math.cos(math.radians(60))),
               material("Window glass", (0.02, 0.03, 0.05), metal=0.3, rough=0.05), rot=(math.radians(-60) + math.pi / 2, 0, 0))
    P.append(win)
    # the truss and the wings (behind the module, +y)
    truss_m = material("Truss", (0.78, 0.78, 0.8), metal=0.8, rough=0.35)
    P.append(cube("Truss", (0.0, 7.5, 0.0), (36.0, 1.2, 1.2), truss_m))
    for k in range(18):
        P.append(cube(f"Truss bay {k}", (-17.0 + 2.0 * k, 7.5, 0.0), (0.12, 1.3, 1.3), truss_m))
    P.append(cube("Truss arm", (0.0, 4.0, 0.0), (0.8, 5.6, 0.8), truss_m))
    cell = material("Solar cell", (0.03, 0.06, 0.2), metal=0.6, rough=0.18)
    nt = cell.node_tree
    b = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.03
    br.inputs["Color1"].default_value = (0.03, 0.06, 0.22, 1)
    br.inputs["Color2"].default_value = (0.05, 0.09, 0.28, 1)
    br.inputs["Mortar"].default_value = (0.7, 0.7, 0.72, 1)
    br.offset = 0.0
    nt.links.new(tc.outputs["Object"], br.inputs["Vector"])
    nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
    for sx in (-1, 1):
        for sz in (-1, 1):
            P.append(cube(f"Solar wing {sx} {sz}", (sx * 13.0, 7.5, sz * 9.5), (4.5, 0.05, 16.0), cell))
            P.append(cube(f"Solar mast {sx} {sz}", (sx * 13.0, 7.5, sz * 9.5), (0.12, 0.12, 16.4), truss_m))
    rad = material("Radiator white", (0.92, 0.92, 0.9), rough=0.5)
    for k in range(3):
        P.append(cube(f"Radiator {k}", (-4.0 + 4.0 * k, 9.5, -3.5), (3.0, 0.06, 5.0), rad))
    return {"parts": P}


def junk():
    """The fragment (enlarged: a 0.12 m glowing chip with a 3 m streak behind it) and its hit's flash on the panel."""
    hot = emissive("Junk glow", (1.0, 0.75, 0.45), 30.0)
    chip = _sphere("Junk chip", 0.06, HIT, hot)
    streak = _cyl("Junk streak", 0.03, 3.0, HIT, emissive("Junk streak glow", (1.0, 0.6, 0.35), 8.0), verts=10)
    flash = _sphere("Hit flash", 0.25, HIT, emissive("Hit flash glow", (1.0, 0.95, 0.85), 60.0))
    bpy.ops.object.light_add(type="POINT", location=Vector(HIT) - Vector((0.0, 0.4, 0.0)))
    light = bpy.context.object
    light.name = "Hit light"
    light.data.color, light.data.shadow_soft_size = (1.0, 0.85, 0.7), 0.1
    rng = random.Random(4201)
    glitter = []
    nrm = Vector((0.0, math.sin(HIT_PHI), math.cos(HIT_PHI)))
    for k in range(30):
        s = _sphere(f"Hit glitter {k}", 0.02, HIT, emissive("Glitter", (1.0, 0.8, 0.5), 25.0))
        d = (nrm + Vector((rng.uniform(-0.8, 0.8), rng.uniform(-0.8, 0.8), rng.uniform(-0.8, 0.8)))).normalized()
        s["dir"] = tuple(d)
        s["speed"] = rng.uniform(0.5, 2.0)
        glitter.append(s)
    return {"chip": chip, "streak": streak, "flash": flash, "light": light, "glitter": glitter}


def shield_set():
    """The close-up: the bumper sheet (2 mm, x = 0) and the pressure wall (x = STANDOFF) with its white blanket, cut away at y = 0
    so the gap shows; a Boolean hole in the bumper (grows after the hit); the fragment; the hot cloud of pieces; the ejecta thrown
    back out of the front; the glowing patch on the wall where the cloud lands."""
    c = SET_AT
    al = material("Bumper aluminium", (0.8, 0.81, 0.83), metal=0.6, rough=0.45)
    wall_m = material("Pressure wall", (0.66, 0.67, 0.7), metal=0.6, rough=0.45)
    mli = _quilt("Thermal blanket", (0.93, 0.93, 0.9))
    h = SET_HALF
    bumper = cube("Bumper sheet", tuple(c + Vector((m.BUMPER_T / 2, h / 2, 0.0))), (m.BUMPER_T, h, 2 * h), al)
    cutter = _sphere("Bumper hole cutter", 1.0, tuple(c), al)
    cutter.display_type = "WIRE"
    cutter.hide_render = True
    cutter.scale = (0.001, 0.001, 0.001)
    boo = bumper.modifiers.new("Hole", "BOOLEAN")
    boo.operation, boo.object, boo.solver = "DIFFERENCE", cutter, "EXACT"
    blanket = cube("Thermal blanket", tuple(c + Vector((m.STANDOFF - 0.012, h / 2, 0.0))), (0.012, h, 2 * h), mli)
    wall = cube("Pressure wall", tuple(c + Vector((m.STANDOFF + 0.0025, h / 2, 0.0))), (0.005, h, 2 * h), wall_m)
    brackets = [cube(f"Standoff bracket {k}", tuple(c + Vector((m.STANDOFF / 2, h / 2, z * 0.98))), (m.STANDOFF, h, 0.006), wall_m)
                for k, z in enumerate((-h, h))]                             # the stand-off brackets top and bottom
    chip = _sphere("Set fragment", m.D_PELLET / 2, tuple(c), material("Fragment aluminium", (0.7, 0.7, 0.72), metal=1.0, rough=0.3))
    hot = emissive("Cloud hot", (1.0, 0.7, 0.35), 25.0)
    rng = random.Random(4202)
    frags = []
    for k in range(FRAGS):
        a = m.CLOUD_HALF_ANGLE * math.sqrt(rng.random())
        th = rng.uniform(0, 2 * math.pi)
        s = _sphere(f"Cloud piece {k}", rng.uniform(0.0006, 0.0018), tuple(c), hot)
        s["dir"] = (math.cos(a), math.sin(a) * math.cos(th), math.sin(a) * math.sin(th))
        s["speed"] = rng.uniform(0.55, 1.0)
        frags.append(s)
    ej = []
    for k in range(EJECTA):
        a = rng.uniform(0.3, 1.2)
        th = rng.uniform(0, 2 * math.pi)
        s = _sphere(f"Ejecta {k}", rng.uniform(0.0006, 0.0014), tuple(c), hot)
        s["dir"] = (-math.cos(a), math.sin(a) * math.cos(th), math.sin(a) * math.sin(th))
        s["speed"] = rng.uniform(0.05, 0.2)
        ej.append(s)
    patch = _cyl("Wall patch", 1.0, 0.001, tuple(c + Vector((m.STANDOFF - 0.0125, 0, 0))), emissive("Wall patch glow", (1.0, 0.55, 0.2), 6.0),
                 rot=(0, math.pi / 2, 0), verts=40)
    patch.scale = (0.001, 0.001, 1.0)
    puff = _sphere("Hit puff", 1.0, tuple(c), emissive("Hit puff glow", (1.0, 0.9, 0.75), 40.0))
    puff.scale = (0.001, 0.001, 0.001)
    bpy.ops.object.light_add(type="POINT", location=tuple(c + Vector((0.03, -0.05, 0.0))))
    pl = bpy.context.object
    pl.name = "Set hit light"
    pl.data.shadow_soft_size, pl.data.color = 0.01, (1.0, 0.8, 0.6)
    return {"bumper": bumper, "cutter": cutter, "blanket": blanket, "wall": wall, "brackets": brackets, "chip": chip, "frags": frags,
            "ejecta": ej, "patch": patch, "puff": puff, "light": pl}
