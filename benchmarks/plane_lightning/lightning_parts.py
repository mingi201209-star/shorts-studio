"""EP.41 scene parts (Blender only), detailed from the start. The airliner is EP.40's (bird_parts), cruising at night through a
storm:
- the bolt: a jagged channel with forks from the cloud above down to the nose, and on from the tail to the cloud below; a hot
  white spot where it attaches, with sparks;
- the storm: a dark cloud deck below (lit from inside by the flash), cloud towers either side, a ceiling of cloud above, rain
  streaking past.
No text anywhere."""
from __future__ import annotations

import random

import bpy
from mathutils import Vector

from benchmarks.carrier_wire import detail as cw
from benchmarks.plane_lightning import lightning_motion as m
from benchmarks.road_safety import render_jersey_barrier as base

material, cube = base.material, base.cube
_sphere, emissive = cw._sphere, cw.emissive


def _jagged(a, b, n, rough, rng):
    a, b = Vector(a), Vector(b)
    pts = [a]
    side = (b - a).orthogonal().normalized()
    up = (b - a).cross(side).normalized()
    for k in range(1, n):
        p = a.lerp(b, k / n) + side * rng.uniform(-rough, rough) + up * rng.uniform(-rough, rough)
        pts.append(p)
    pts.append(b)
    return pts


def _curve(name, pts, mat, width):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth = "3D", width
    spl = cu.splines.new("POLY")
    spl.points.add(len(pts) - 1)
    for p, q in zip(spl.points, pts):
        p.co = (*q, 1.0)
    ob = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob


def bolt(seed=4141):
    """The channel: in from the cloud above to the nose, out from the tail to the cloud below, with a few forks. One emissive
    material whose strength the renderer flickers with the strokes."""
    rng = random.Random(seed)
    mt = emissive("Bolt", (0.78, 0.86, 1.0), 60.0)
    obs = []
    top = Vector((-30.0, 150.0, 170.0))
    pin = _jagged(top, m.NOSE, 26, 7.0, rng)
    obs.append(_curve("Bolt in", pin, mt, 0.07))
    bot = Vector((25.0, -190.0, -160.0))
    pout = _jagged(m.TAIL, bot, 26, 7.0, rng)
    obs.append(_curve("Bolt out", pout, mt, 0.07))
    for k, (pts, i) in enumerate(((pin, 6), (pin, 12), (pin, 17), (pout, 8), (pout, 15))):
        a = pts[i]
        b = a + Vector((rng.uniform(-40, 40), rng.uniform(-30, 30), rng.uniform(-45, -15)))
        obs.append(_curve(f"Bolt fork {k}", _jagged(a, b, 9, 4.0, rng), mt, 0.07))
    spot = _sphere("Attachment glow", 0.18, m.NOSE, emissive("Attachment", (0.9, 0.95, 1.0), 120.0))
    spot2 = _sphere("Exit glow", 0.18, m.TAIL, emissive("Exit", (0.9, 0.95, 1.0), 120.0))
    sparks = []
    for k in range(40):
        s = _sphere(f"Spark {k}", 0.025, m.NOSE, emissive("Spark", (1.0, 0.85, 0.5), 40.0))
        s["dir"] = tuple(Vector((rng.uniform(-1, 1), rng.uniform(0.0, 1.0), rng.uniform(-1, 1))).normalized())
        s["speed"] = rng.uniform(2.0, 9.0)
        sparks.append(s)
    return {"channel": obs, "material": mt, "spot": spot, "exit": spot2, "sparks": sparks}


def _cloud_mat(name, colour):
    mt = material(name, colour, rough=1.0)
    nt = mt.node_tree
    b = nt.nodes.get("Principled BSDF")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 0.012
    n.inputs["Detail"].default_value = 8.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (colour[0] * 0.4, colour[1] * 0.4, colour[2] * 0.4, 1)
    ramp.color_ramp.elements[1].color = (*colour, 1)
    nt.links.new(n.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.6
    nt.links.new(n.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return mt


def storm(seed=4142):
    """Cloud deck below, ceiling above, towers either side (lumpy spheres), and rain streaks."""
    rng = random.Random(seed)
    deck = _cloud_mat("Cloud deck", (0.42, 0.45, 0.52))
    root = bpy.data.objects.new("Storm root", None)
    bpy.context.collection.objects.link(root)
    P = [cube("Cloud deck below", (0, 0, -150.0), (8000.0, 8000.0, 40.0), deck),
         cube("Cloud ceiling", (0, 0, 230.0), (8000.0, 8000.0, 40.0), deck)]
    for k in range(60):
        x = rng.choice((-1, 1)) * rng.uniform(140, 900)
        y = rng.uniform(-2500, 2500)
        r = rng.uniform(60, 160)
        P.append(_sphere(f"Cloud tower {k}", r, (x, y, rng.uniform(-140, -60)), deck, scale=(1.0, 1.3, 0.45)))
    for ob in P:
        ob.parent = root
    rain_mt = material("Rain", (0.7, 0.78, 0.88), rough=0.1, emission=0.25)
    rain = []
    for k in range(450):
        ob = cube(f"Rain {k}", (0, 0, 0), (0.012, 0.8, 0.012), rain_mt)
        ob["u"] = (rng.random(), rng.random(), rng.random())
        rain.append(ob)
    return {"root": root, "parts": P, "rain": rain}
