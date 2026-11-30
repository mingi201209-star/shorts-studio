"""EP.39 scene parts (Blender only), detailed from the start:
- the city: blocks of buildings with lit windows, streets, a river; storm clouds racing low; rain streaks; a lightning bolt;
- the tower: a stepped supertall (eight tiers with setbacks and sloped shoulders, corner fins, a crown with a spire), glass with a
  window grid that glows warm at night, its top floors open around the damper;
- inside near the top: the steel ball (stacked plates, polished gold), hanging on eight cables from a frame, eight hydraulic
  dampers between its lower ring and the floor, a snubber ring, the viewing deck's railing, Bumper at the rail.
No text anywhere."""
from __future__ import annotations

import math
import random

import bpy

from benchmarks.buffer_stop import stop_parts as sp
from benchmarks.carrier_wire import detail as cw
from benchmarks.identity import dummy
from benchmarks.road_safety import render_jersey_barrier as base
from benchmarks.tuned_damper import damper_motion as m

material, cube = base.material, base.cube
_mesh, _cyl, _sphere, _rbox, emissive = cw._mesh, cw._cyl, cw._sphere, cw._rbox, cw.emissive

H = 500.0                          # tower height to the roof
TIERS = 8
DECK_Z = 392.0                     # the damper's viewing deck floor
BALL_Z = DECK_Z + 4.2              # the ball's centre
FRAME_Z = BALL_Z + m.CABLE_L       # where the cables hang from (above the ball's centre by the cable length)


def mats():
    return {
        "glass": _tower_glass(),
        "mullion": material("Mullion", (0.20, 0.24, 0.26), metal=0.8, rough=0.35),
        "fin": material("Tower fin", (0.30, 0.38, 0.40), metal=0.7, rough=0.3),
        "city": sp.concrete("City block", (0.20, 0.20, 0.22), 2.0, 0.4),
        "street": sp.concrete("Street", (0.06, 0.06, 0.07), 3.0, 0.3),
        "river": material("River", (0.02, 0.04, 0.06), metal=0.2, rough=0.05),
        "cloud": _cloud(),
        "rain": _rain(),
        "bolt": emissive("Lightning", (0.75, 0.85, 1.0), 120.0),
        "ball": material("Damper gold", (0.95, 0.68, 0.18), metal=1.0, rough=0.18),
        "plate_line": material("Plate seam", (0.45, 0.30, 0.08), metal=1.0, rough=0.4),
        "steel": material("Deck steel", (0.12, 0.13, 0.14), metal=0.7, rough=0.4),
        "cable": material("Cable", (0.55, 0.55, 0.57), metal=0.9, rough=0.3),
        "damper": material("Damper red", (0.70, 0.08, 0.05), metal=0.4, rough=0.35),
        "chrome": material("Chrome rod", (0.9, 0.9, 0.92), metal=1.0, rough=0.08),
        "floor": material("Deck floor", (0.16, 0.16, 0.18), rough=0.6),
        "rail": material("Rail glass edge", (0.7, 0.72, 0.75), metal=0.9, rough=0.2),
        "lamp": emissive("Deck uplight", (1.0, 0.85, 0.6), 18.0),
    }


def _tower_glass():
    """Blue-green glass with a window grid; some windows glow warm (offices lit in the storm)."""
    mt = material("Tower glass", (0.08, 0.16, 0.16), metal=0.6, rough=0.08)
    nt = mt.node_tree
    b = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / 1.5, 1 / 1.5, 1 / 4.2)          # a window every 1.5 m across, a floor every 4.2 m
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    cell = nt.nodes.new("ShaderNodeTexWhiteNoise")
    cell.noise_dimensions = "3D"
    fl = nt.nodes.new("ShaderNodeVectorMath")
    fl.operation = "FLOOR"
    nt.links.new(mp.outputs["Vector"], fl.inputs[0])
    nt.links.new(fl.outputs["Vector"], cell.inputs["Vector"])
    lit = nt.nodes.new("ShaderNodeMath")
    lit.operation = "GREATER_THAN"
    lit.inputs[1].default_value = 0.86
    nt.links.new(cell.outputs["Value"], lit.inputs[0])
    k = nt.nodes.new("ShaderNodeMath")
    k.operation = "MULTIPLY"
    k.inputs[1].default_value = 1.1
    nt.links.new(lit.outputs[0], k.inputs[0])
    # mullions and floor lines: dark where the fractional cell position is near an edge
    fr = nt.nodes.new("ShaderNodeVectorMath")
    fr.operation = "FRACTION"
    nt.links.new(mp.outputs["Vector"], fr.inputs[0])
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(fr.outputs["Vector"], sep.inputs["Vector"])
    edge = None
    for ax in ("X", "Y", "Z"):
        a1 = nt.nodes.new("ShaderNodeMath"); a1.operation = "SUBTRACT"; a1.inputs[1].default_value = 0.5
        nt.links.new(sep.outputs[ax], a1.inputs[0])
        a2 = nt.nodes.new("ShaderNodeMath"); a2.operation = "ABSOLUTE"
        nt.links.new(a1.outputs[0], a2.inputs[0])
        a3 = nt.nodes.new("ShaderNodeMath"); a3.operation = "GREATER_THAN"; a3.inputs[1].default_value = 0.44
        nt.links.new(a2.outputs[0], a3.inputs[0])
        if edge is None:
            edge = a3
        else:
            mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "MAXIMUM"
            nt.links.new(edge.outputs[0], mx.inputs[0]); nt.links.new(a3.outputs[0], mx.inputs[1]); edge = mx
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    nt.links.new(edge.outputs[0], inv.inputs[1])
    k2 = nt.nodes.new("ShaderNodeMath"); k2.operation = "MULTIPLY"
    nt.links.new(k.outputs[0], k2.inputs[0]); nt.links.new(inv.outputs[0], k2.inputs[1])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
    nt.links.new(edge.outputs[0], mix.inputs["Factor"])
    mix.inputs["A"].default_value = (0.08, 0.16, 0.16, 1)
    mix.inputs["B"].default_value = (0.03, 0.035, 0.04, 1)
    nt.links.new(mix.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Emission Color"].default_value = (1.0, 0.72, 0.38, 1)
    nt.links.new(k2.outputs[0], b.inputs["Emission Strength"])
    return mt


def _cloud():
    mt = bpy.data.materials.new("Storm cloud")
    mt.use_nodes = True
    nt = mt.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.32, 0.34, 0.38, 1)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 1.6
    n.inputs["Detail"].default_value = 6
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    r = nt.nodes.new("ShaderNodeVectorMath")
    r.operation = "LENGTH"
    nt.links.new(tc.outputs["Object"], r.inputs[0])
    rim = nt.nodes.new("ShaderNodeMapRange")
    rim.interpolation_type = "SMOOTHSTEP"
    rim.inputs["From Min"].default_value, rim.inputs["From Max"].default_value = 1.0, 0.4
    nt.links.new(r.outputs["Value"], rim.inputs["Value"])
    cl = nt.nodes.new("ShaderNodeMapRange")
    cl.inputs["From Min"].default_value, cl.inputs["From Max"].default_value = 0.4, 0.7
    cl.inputs["To Min"].default_value, cl.inputs["To Max"].default_value = 0.0, 0.08
    nt.links.new(n.outputs["Fac"], cl.inputs["Value"])
    d = nt.nodes.new("ShaderNodeMath")
    d.operation = "MULTIPLY"
    nt.links.new(rim.outputs["Result"], d.inputs[0])
    nt.links.new(cl.outputs["Result"], d.inputs[1])
    nt.links.new(d.outputs[0], vol.inputs["Density"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mt


def _rain():
    mt = bpy.data.materials.new("Rain")
    mt.use_nodes = True
    nt = mt.node_tree
    b = nt.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (0.75, 0.82, 0.9, 1)
    b.inputs["Alpha"].default_value = 0.35
    b.inputs["Roughness"].default_value = 0.1
    b.inputs["Emission Color"].default_value = (0.6, 0.7, 0.8, 1)
    b.inputs["Emission Strength"].default_value = 0.4
    return mt


def tower(mt):
    """The tower (root at its base), and its parts. Eight tiers: a plinth, then seven flared 'pagoda' segments, then the crown."""
    root = bpy.data.objects.new("Tower root", None)
    bpy.context.collection.objects.link(root)
    P = []
    P.append(_rbox("Tower plinth", (0, 0, 45.0), (64.0, 64.0, 90.0), mt["glass"], 1.0))
    z = 90.0
    seg_h = (DECK_Z - 2.0 - 90.0) / (TIERS - 1)
    for k in range(TIERS - 1):                               # each tier flares outward toward its top
        w0, w1 = 46.0, 54.0
        v = [(-w0 / 2, -w0 / 2, z), (w0 / 2, -w0 / 2, z), (w0 / 2, w0 / 2, z), (-w0 / 2, w0 / 2, z),
             (-w1 / 2, -w1 / 2, z + seg_h), (w1 / 2, -w1 / 2, z + seg_h), (w1 / 2, w1 / 2, z + seg_h), (-w1 / 2, w1 / 2, z + seg_h)]
        P.append(_mesh(f"Tier {k}", v, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], mt["glass"]))
        P.append(cube(f"Tier {k} band", (0, 0, z + seg_h + 0.4), (w1 + 1.0, w1 + 1.0, 0.8), mt["fin"]))
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            f = cube(f"Tier {k} fin {sx} {sy}", (sx * (w0 + w1) / 4, sy * (w0 + w1) / 4, z + seg_h / 2), (1.2, 1.2, seg_h), mt["fin"])
            f.rotation_euler = (sy * -0.07, sx * 0.07, 0)
            P.append(f)
        z += seg_h
    # the damper floors: a glass box with the deck inside (the camera goes in)
    P.append(cube("Deck slab", (0, 0, DECK_Z - 0.3), (44.0, 44.0, 0.6), mt["floor"]))
    for sx in (-1, 1):
        P.append(cube(f"Deck glass {sx}", (sx * 22.0, 0, DECK_Z + 12.0), (0.2, 44.0, 24.0), mt["glass"]))
        P.append(cube(f"Deck glass y {sx}", (0, sx * 22.0, DECK_Z + 12.0), (44.0, 0.2, 24.0), mt["glass"]))
    P.append(cube("Deck roof slab", (0, 0, DECK_Z + 24.3), (44.0, 44.0, 0.6), mt["floor"]))
    z = DECK_Z + 24.6
    for k, w in enumerate((38.0, 30.0, 22.0)):
        P.append(_rbox(f"Crown {k}", (0, 0, z + 6.0), (w, w, 12.0), mt["glass"], 0.5))
        P.append(cube(f"Crown band {k}", (0, 0, z + 12.2), (w + 0.8, w + 0.8, 0.5), mt["fin"]))
        z += 12.5
    P.append(_cyl("Spire", 0.9, 60.0, (0, 0, z + 30.0), mt["fin"], verts=16))
    P.append(_sphere("Spire beacon", 0.8, (0, 0, z + 60.5), emissive("Beacon red", (1.0, 0.05, 0.03), 40.0)))
    for ob in P:
        ob.parent = root
    return {"root": root, "parts": P}


def damper(mt):
    """The ball and its rig, in the tower's frame. Returns the ball root (the renderer swings it), cables, dampers' rods."""
    obs = []
    zc = BALL_Z
    ball = bpy.data.objects.new("Ball root", None)
    bpy.context.collection.objects.link(ball)
    ball.location = (0, 0, zc)
    bp = [_sphere("Damper ball", m.BALL_R, (0, 0, 0), mt["ball"], scale=(1, 1, 1))]
    for k in range(-9, 10):                                   # the welded plates' seams
        zz = k * m.BALL_R / 10
        rr = math.sqrt(max(0.0, m.BALL_R ** 2 - zz ** 2)) + 0.005
        if rr < 0.3:
            continue
        bpy.ops.mesh.primitive_torus_add(major_radius=rr, minor_radius=0.015, major_segments=64, minor_segments=6, location=(0, 0, zz))
        t = bpy.context.object
        t.name = f"Plate seam {k}"
        t.data.materials.append(mt["plate_line"])
        bp.append(t)
    bp.append(_cyl("Ball lower ring", 1.6, 0.4, (0, 0, -m.BALL_R + 0.2), mt["steel"], verts=40))
    bp.append(_cyl("Ball hitch", 0.6, 0.5, (0, 0, m.BALL_R + 0.2), mt["steel"], verts=24))
    for ob in bp:
        ob.parent = ball
    # cables: 4 pairs from the frame above to the hitch (stretched by the renderer as the ball swings)
    cables = []
    for k in range(8):
        a = (k // 2) * math.pi / 2 + (0.12 if k % 2 else -0.12)
        c = _cyl(f"Cable {k}", 0.06, 1.0, (0, 0, 0), mt["cable"], verts=10)
        c["a"] = a
        cables.append(c)
    frame = [cube("Cable frame", (0, 0, FRAME_Z + 0.5), (8.0, 8.0, 1.0), mt["steel"])]
    for sx in (-1, 1):
        frame.append(cube(f"Frame beam {sx}", (sx * 4.0, 0, FRAME_Z + 0.5), (0.8, 30.0, 1.2), mt["steel"]))
    # dampers: 8 hydraulic cylinders from the floor ring up to the ball's lower ring
    dampers = []
    for k in range(8):
        a = k * math.pi / 4
        body = _cyl(f"Damper body {k}", 0.22, 2.2, (0, 0, 0), mt["damper"], verts=20)
        rod = _cyl(f"Damper rod {k}", 0.09, 1.6, (0, 0, 0), mt["chrome"], verts=16)
        foot = _rbox(f"Damper foot {k}", (4.6 * math.cos(a), 4.6 * math.sin(a), DECK_Z + 0.3), (0.8, 0.8, 0.6), mt["steel"], 0.04)
        dampers.append({"a": a, "body": body, "rod": rod})
        obs.append(foot)
    obs.append(_cyl("Snubber ring", 4.0, 0.5, (0, 0, zc - m.BALL_R - 0.6), mt["steel"], verts=48))
    obs.append(cube("Pit floor", (0, 0, DECK_Z - 0.25), (14.0, 14.0, 0.1), mt["floor"]))
    # viewing deck railing (glass panels with a steel top rail) around a 7 m radius, open toward the camera side
    for k in range(20):
        a = k * 2 * math.pi / 20
        x, y = 7.5 * math.cos(a), 7.5 * math.sin(a)
        post = cube(f"Rail post {k}", (x, y, DECK_Z + 0.55), (0.06, 0.06, 1.1), mt["rail"])
        obs.append(post)
        pan = cube(f"Rail panel {k}", (x, y, DECK_Z + 0.55), (0.03, 2.3, 1.0), cw.canopy_glass("Deck glass panel"))
        pan.rotation_euler = (0, 0, a)
        obs.append(pan)
    for k in range(12):
        a = k * 2 * math.pi / 12
        obs.append(_sphere(f"Uplight {k}", 0.15, (6.8 * math.cos(a), 6.8 * math.sin(a), DECK_Z + 0.08), mt["lamp"], scale=(1, 1, 0.3)))
    bum = dummy.build("Bumper")
    bum["root"].location = (1.6, -7.0, DECK_Z + 0.95)
    bum["root"].rotation_euler = (0, 0, 0.35)
    dummy.pose(bum, seated=False)
    return {"ball": ball, "cables": cables, "frame": frame, "dampers": dampers, "static": obs, "bumper": bum}


def city(mt, seed=39):
    rng = random.Random(seed)
    obs = [cube("Ground", (0, 0, -0.5), (6000.0, 6000.0, 1.0), mt["street"]),
           cube("River", (0, -900.0, -0.3), (6000.0, 260.0, 0.2), mt["river"])]
    for i in range(-12, 13):
        for j in range(-6, 14):
            if abs(i) < 2 and abs(j) < 2:
                continue
            x, y = i * 90.0 + rng.uniform(-10, 10), j * 90.0 + rng.uniform(-10, 10)
            h = rng.choice((20, 30, 45, 60, 80, 120)) * rng.uniform(0.7, 1.3)
            w = rng.uniform(30, 60)
            obs.append(_rbox(f"Block {i} {j}", (x, y, h / 2), (w, w * rng.uniform(0.7, 1.3), h), mt["glass"] if h > 70 else mt["city"], 0.5))
    return obs


def clouds(mt, seed=3939):
    rng = random.Random(seed)
    out = []
    for k in range(14):
        ob = _sphere(f"Cloud {k}", 1.0, (0, 0, 0), mt["cloud"], scale=(1, 1, 0.45))
        ob["at"] = (rng.uniform(-500, 500), rng.uniform(-300, 700), rng.uniform(430, 620))
        ob["r"] = rng.uniform(90, 180)
        ob["v"] = rng.uniform(18, 30)
        out.append(ob)
    return out


def rain(mt, n=500, seed=3940):
    """Rain streaks in a box the renderer keeps around the camera."""
    rng = random.Random(seed)
    out = []
    for k in range(n):
        ob = cube(f"Rain {k}", (0, 0, 0), (0.012, 0.012, 0.9), mt["rain"])
        ob["u"] = (rng.random(), rng.random(), rng.random())
        out.append(ob)
    return out


def bolt(mt, seed=3941):
    rng = random.Random(seed)
    pts = [(0.0, 0.0, 0.0)]
    for k in range(14):
        x, y, z = pts[-1]
        pts.append((x + rng.uniform(-12, 12), y + rng.uniform(-6, 6), z - rng.uniform(18, 30)))
    cu = bpy.data.curves.new("Lightning", "CURVE")
    cu.dimensions, cu.bevel_depth = "3D", 0.8
    spl = cu.splines.new("POLY")
    spl.points.add(len(pts) - 1)
    for p, q in zip(spl.points, pts):
        p.co = (*q, 1.0)
    ob = bpy.data.objects.new("Lightning", cu)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mt["bolt"])
    return ob
