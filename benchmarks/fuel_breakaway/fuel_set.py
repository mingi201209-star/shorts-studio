"""EP.60 scene (Blender, Cycles CPU): why a fuel hose snaps in two on purpose.

- The station: a fuel island under a canopy (LED panels, columns, bollards, a bin, a second island behind), a concrete pad with its
  expansion joints and stains, asphalt beyond and Poly Haven's suburban car park (HDRI, CC0) all round, a late low sun.
- The dispenser (generic: no brand, no text): a stainless lower cabinet with louvres and a kick plate, a white head with a blank dark
  display, a keypad, a card slot, two nozzle boots (one empty: its nozzle is in the car), a red crown with an LED strip; the hose
  outlets (an arm, an elbow and a swivel ball each); a second grade's hose looping to its nozzle in its boot. The cabinet hangs from a
  pivot at its front bottom edge (fuel_sim.outlet_tilt), so it can be pulled over; under it, on the island, the fuel lines (two risers
  with shear valves) that it would be torn off.
- The car: the pinned CC0 sedan (pearl white), its fuel door open (a hole cut in the quarter panel, a recessed pocket, the filler neck,
  the flap with the cap clipped inside it) and the nozzle in the neck (spout, collar, cast body, rubber grip, lever, guard, swivel).
- The hose line, rebuilt every frame from fuel_sim: the whip hose, the breakaway's two halves (machined aluminium, a red band on the
  upper collar, hex flats, crimped ferrules, a poppet nose in each throat), the main hose.
- The section studio (far off, a backdrop card that faces the camera): the breakaway cut in half: each half's body, its poppet valve,
  spring and spider, the hose stubs; the fuel drawn as a glowing fill with flowing dashes.

Parts ("part" on each mesh; render_fuel_film.clip_check): car, nozzle, upper (whip hose + upper half), lower (lower half + main hose),
dispenser, island, ground, canopy, bg, sec_* (section pieces); "fluid" and "graphic" are drawings. Every part stays clear of every
other: the halves' faces 0.6 mm apart, the poppet noses 0.05 mm, the hoses' socket ferrules ~2 mm off the swivel balls, the spout
5.5 mm inside the neck. No text anywhere in the scene."""
from __future__ import annotations

import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from benchmarks.brake_vanes import vane_set as VS
from benchmarks.doorhandle import door_real as R
from benchmarks.fuel_breakaway import fuel_geom as g
from benchmarks.reentry_shield import film_dress as fd
from benchmarks.road_safety import render_jersey_barrier as base

TEX = {"concrete_floor_02_diff": "b08a20dcb306d08ee7f4a05ec216b19b7fd37e95745998ec5f81ecedaac1f0e9",
       "concrete_floor_02_nor_gl": "ce12d18f283f884f4be6f6c110f81582376049caada1e226958659d3d5fbaae1",
       "concrete_floor_02_rough": "cb539b0f8fdc8c63241683e01c923eb040fa701ec4c60cff27b674294746ae67"}
SUN_FROM = Vector((0.55, 0.83, 0.0))              # a late sun ahead and to the right of the car: a rim on the hose
SEC = Vector((40.0, 0.0, 1.2))                    # the section studio: the breakaway's joint
PIVOT = Vector((0.5 * (g.DISP["x0"] + g.DISP["x1"]), g.DISP["y1"], g.DISP["z0"]))   # the cabinet's front bottom edge
BG_DX = 6.2                                       # the second island, behind (+x)
BALL_R = 0.020                                    # the swivel balls (outlets, nozzle)
SOCKET = 0.020                                    # a hose's socket ferrule starts this far from its ball's centre
L_NOSE = 0.00855 + g.POPPET_STROKE - g.STEM_GAP / 2     # a poppet's nose: tip to the head's face
HEAD_Z0 = 0.0085 + g.SEAT_GAP                     # the head's face when shut (just off the seat)
NOZZLE_FRAME = None                               # set by nozzle(): the nozzle's local frame in the car's frame
NOZZLE_EXIT = None                                # set by nozzle(): the hose's way out of the nozzle's swivel (the car only translates)
EXIT_DOWN = math.radians(15.0)                    # the hose leaves the handle's back end this far below the handle's line
SOCKET_PROFILE = [(0.0001, 0.0), (0.0105, 0.0), (0.0165, 0.006), (0.0165, 0.030), (0.0136, 0.032), (0.0001, 0.032)]   # a hose end's
#                                                 crimped socket (z from its ball side; the hose goes on at its far end)


def fetch() -> None:
    R._get(R.HDRI[1], R.PH / R.HDRI[0], R.HDRI[2])
    for k, sha in list(R.TEX_SHA.items())[:3] + list(TEX.items()):
        t, s = (k[:-7], "nor_gl") if k.endswith("nor_gl") else k.rsplit("_", 1)
        R._get(f"https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/{t}/{t}_{s}_2k.jpg", R.PH / "tex" / f"{t}_{s}_2k.jpg", sha)


# ---------------------------------------------------------------- small helpers

def tag(objs, part):
    for o in VS._parts_of(objs if isinstance(objs, (list, tuple, dict)) else [objs]):
        if o.type in ("MESH", "CURVE"):
            o["part"] = part
    return objs


def adopt(objs, parent):
    """Parent objects built in world coordinates, keeping where they are."""
    inv = parent.matrix_world.inverted()
    for o in VS._parts_of(objs if isinstance(objs, (list, tuple, dict)) else [objs]):
        o.parent = parent
        o.matrix_parent_inverse = inv
    return objs


def rb(name, lo, hi, mat, part, r=0.004, parent=None):
    return tag(R.rbox(name, lo, hi, mat, parent=parent, r=r), part)


def cyl(name, r, a, b, mat, part, verts=40, bevel=0.1, parent=None):
    a, b = Vector(a), Vector(b)
    o = R.cylinder(name, r, (b - a).length, (a + b) / 2, b - a, mat, parent=parent, verts=verts, bevel=bevel)
    return tag(o, part)


def ball(name, r, c, mat, part, parent=None):
    return tag(R.ball(name, r, c, mat, parent=parent), part)


def frame(origin, x_axis, z_hint) -> Matrix:
    """A matrix with its x axis along x_axis and z as close to z_hint as it can be."""
    x = Vector(x_axis).normalized()
    z = Vector(z_hint)
    z = (z - z.dot(x) * x).normalized()
    y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = Vector(origin)
    return m


def axis_frame(origin, z_axis, ref=(1.0, 0.0, 0.0)) -> Matrix:
    """A matrix whose z axis is z_axis (a lathe's axis), its x as close to ref as it can be."""
    z = Vector(z_axis).normalized()
    r = Vector(ref)
    if abs(r.dot(z)) > 0.95:
        r = Vector((0.0, 1.0, 0.0)) if abs(z.y) < 0.9 else Vector((0.0, 0.0, 1.0))
    x = (r - r.dot(z) * z).normalized()
    y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = Vector(origin)
    return m


def set_tube(o, pts, radii, sides=18):
    """Rebuild o's mesh as a tube along pts (parallel-transported rings, so it never twists) with a radius per point, capped."""
    pts = np.asarray(pts, float)
    radii = np.broadcast_to(np.asarray(radii, float), (len(pts),))
    me = o.data
    me.clear_geometry()
    if len(pts) < 2:
        me.update()
        return
    V, F = [], []
    up = np.array([0.0, 0.0, 1.0])
    prev = None
    ang = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    for i, c in enumerate(pts):
        t = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        t = t / (np.linalg.norm(t) + 1e-12)
        if prev is None:
            u = np.cross(t, up if abs(t @ up) < 0.9 else np.array([1.0, 0.0, 0.0]))
        else:
            u = prev - (prev @ t) * t
        u /= np.linalg.norm(u) + 1e-12
        prev = u
        v = np.cross(t, u)
        ring = c + radii[i] * (np.cos(ang)[:, None] * u + np.sin(ang)[:, None] * v)
        V.extend(ring.tolist())
    n = len(pts)
    for i in range(n - 1):
        for k in range(sides):
            a, b = i * sides + k, i * sides + (k + 1) % sides
            F.append((a, b, b + sides, a + sides))
    F.append(tuple(range(sides))[::-1])
    F.append(tuple((n - 1) * sides + k for k in range(sides)))
    me.from_pydata(V, [], F)
    me.shade_smooth()
    me.update()


def empty_mesh(name, mat, part, parent=None):
    me = bpy.data.meshes.new(name)
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    if parent is not None:
        o.parent = parent
    o["part"] = part
    return o


def sweep(name, pts, radii, mats, part, parent=None, sides=28):
    """A closed tube of varying radius (a casting's smooth body)."""
    o = empty_mesh(name, mats[0], part, parent)
    for m in mats[1:]:
        o.data.materials.append(m)
    set_tube(o, pts, radii, sides)
    return o


# ---------------------------------------------------------------- materials

def concrete_pad():
    mt = R.textured("Station concrete", "concrete_floor_02", 2.4, (0.86, 0.85, 0.82), 1.0, 0.35)
    nt = mt.node_tree
    b = R.bsdf(mt)
    base_col = b.inputs["Base Color"].links[0].from_socket
    base_rough = b.inputs["Roughness"].links[0].from_socket
    co = R._obj_coords(mt)
    brick = nt.nodes.new("ShaderNodeTexBrick")                       # the expansion joints: a square grid, 3 m
    brick.offset, brick.squash = 0.0, 1.0
    brick.inputs["Scale"].default_value = 1.0 / 3.0
    brick.inputs["Brick Width"].default_value = 1.0
    brick.inputs["Row Height"].default_value = 1.0
    brick.inputs["Mortar Size"].default_value = 0.0035
    brick.inputs["Mortar Smooth"].default_value = 0.3
    nt.links.new(co, brick.inputs["Vector"])
    stain = nt.nodes.new("ShaderNodeTexNoise")                       # oil and tyre stains, darker and glossier
    stain.inputs["Scale"].default_value = 0.35
    stain.inputs["Detail"].default_value = 8.0
    nt.links.new(co, stain.inputs["Vector"])
    sr = nt.nodes.new("ShaderNodeMapRange")
    sr.inputs["From Min"].default_value, sr.inputs["From Max"].default_value = 0.52, 0.72
    sr.inputs["To Max"].default_value = 0.55
    nt.links.new(stain.outputs["Fac"], sr.inputs["Value"])
    dark = nt.nodes.new("ShaderNodeMix")
    dark.data_type = "RGBA"
    dark.inputs[7].default_value = (0.05, 0.048, 0.045, 1)
    nt.links.new(sr.outputs["Result"], dark.inputs[0])
    nt.links.new(base_col, dark.inputs[6])
    joint = nt.nodes.new("ShaderNodeMix")
    joint.data_type = "RGBA"
    joint.inputs[7].default_value = (0.03, 0.03, 0.03, 1)
    nt.links.new(brick.outputs["Fac"], joint.inputs[0])
    nt.links.new(dark.outputs[2], joint.inputs[6])
    nt.links.new(joint.outputs[2], b.inputs["Base Color"])
    rr = nt.nodes.new("ShaderNodeMath")
    rr.operation = "MULTIPLY_ADD"
    rr.inputs[1].default_value = -0.5
    nt.links.new(sr.outputs["Result"], rr.inputs[0])
    nt.links.new(base_rough, rr.inputs[2])
    nt.links.new(rr.outputs[0], b.inputs["Roughness"])
    return mt


def display_glass():
    """The dispenser's screen, blank: dark glass with a faint cool glow behind it, brighter at the top."""
    mt = R.pbr("Display glass", (0.01, 0.012, 0.016), 0.05, 0.0)
    b = R.bsdf(mt)
    b.inputs["Emission Color"].default_value = (0.35, 0.55, 0.75, 1)
    tc = R._new(mt, "ShaderNodeTexCoord")
    sep = R._new(mt, "ShaderNodeSeparateXYZ")
    R._link(mt, tc.outputs["Generated"], sep.inputs[0])
    mr = R._new(mt, "ShaderNodeMapRange")
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.05, 0.45
    R._link(mt, sep.outputs["Z"], mr.inputs["Value"])
    R._link(mt, mr.outputs["Result"], b.inputs["Emission Strength"])
    return mt


def materials() -> dict:
    M = {}
    M["concrete"] = concrete_pad()
    M["curb"] = R.textured("Island concrete", "concrete_floor_02", 1.1, (1.08, 1.06, 1.02), 0.95, 0.4)
    M["steel"] = R.pbr("Brushed stainless", (0.6, 0.6, 0.61), 0.26, 1.0, anisotropic=0.55)
    R.micro(M["steel"], scale=1400.0, bump=0.01, rough_var=0.2, smudge=0.35)
    M["white"] = R.pbr("Dispenser white", (0.78, 0.79, 0.8), 0.33, 0.0, coat_weight=0.35, coat_roughness=0.08)
    R.micro(M["white"], scale=500.0, bump=0.0, rough_var=0.15, smudge=0.45)
    M["accent"] = R.pbr("Dispenser red", (0.33, 0.014, 0.012), 0.3, 0.0, coat_weight=0.7, coat_roughness=0.06)
    R.micro(M["accent"], scale=500.0, bump=0.0, rough_var=0.15, smudge=0.3)
    M["kick"] = R.pbr("Kick plate", (0.035, 0.035, 0.037), 0.45, 0.7)
    R.micro(M["kick"], scale=800.0, bump=0.02, rough_var=0.3, smudge=0.6)
    M["slot"] = R.pbr("Louvre", (0.008, 0.008, 0.009), 0.7, 0.0)
    M["display"] = display_glass()
    M["bezel"] = R.pbr("Bezel", (0.02, 0.02, 0.022), 0.4, 0.0)
    M["key"] = R.pbr("Keypad steel", (0.55, 0.56, 0.58), 0.22, 1.0)
    M["boot"] = R.pbr("Boot rubber", (0.014, 0.014, 0.015), 0.62, 0.0)
    R.micro(M["boot"], scale=1500.0, bump=0.05, rough_var=0.15, smudge=0.4)
    M["led"] = VS.emitter("LED strip", (1.0, 0.97, 0.92), 9.0)
    M["panel"] = VS.emitter("Canopy LED panel", (1.0, 0.98, 0.95), 4.0)
    M["deck"] = R.pbr("Canopy deck", (0.7, 0.71, 0.72), 0.5, 0.15)
    R.micro(M["deck"], scale=200.0, bump=0.0, rough_var=0.2, smudge=0.5)
    M["column"] = R.pbr("Column paint", (0.74, 0.75, 0.76), 0.35, 0.0, coat_weight=0.3, coat_roughness=0.15)
    R.micro(M["column"], scale=400.0, bump=0.0, rough_var=0.2, smudge=0.5)
    M["yellow"] = R.pbr("Bollard yellow", (0.78, 0.5, 0.02), 0.35, 0.0, coat_weight=0.5, coat_roughness=0.1)
    R.micro(M["yellow"], scale=300.0, bump=0.02, rough_var=0.3, smudge=0.6)
    M["bin"] = R.pbr("Bin plastic", (0.03, 0.05, 0.04), 0.45, 0.0)
    R.micro(M["bin"], scale=300.0, bump=0.0, rough_var=0.2, smudge=0.5)
    M["hose"] = R.pbr("Hose rubber", (0.016, 0.016, 0.017), 0.4, 0.0, sheen_weight=0.12)
    R.micro(M["hose"], scale=2400.0, bump=0.04, rough_var=0.2, smudge=0.45)
    M["alu"] = R.pbr("Machined aluminium", (0.82, 0.82, 0.83), 0.2, 1.0, anisotropic=0.4)
    R.micro(M["alu"], scale=3000.0, bump=0.01, rough_var=0.2, smudge=0.25)
    M["alu_body"] = R.pbr("Bead-blasted aluminium", (0.55, 0.56, 0.58), 0.42, 1.0)
    R.micro(M["alu_body"], scale=4000.0, bump=0.04, rough_var=0.15, smudge=0.35)
    M["band"] = R.pbr("Anodised red band", (0.6, 0.05, 0.02), 0.26, 0.85)
    M["ferrule"] = R.pbr("Ferrule zinc", (0.58, 0.59, 0.6), 0.3, 1.0)
    R.micro(M["ferrule"], scale=2200.0, bump=0.02, rough_var=0.3, smudge=0.4)
    M["nozzle"] = R.pbr("Cast aluminium", (0.6, 0.6, 0.62), 0.38, 1.0)
    R.micro(M["nozzle"], scale=2600.0, bump=0.06, rough_var=0.2, smudge=0.5)
    M["grip"] = R.pbr("Nozzle grip", (0.02, 0.02, 0.022), 0.6, 0.0)
    R.micro(M["grip"], scale=2000.0, bump=0.1, rough_var=0.15, smudge=0.3)
    M["spout"] = R.pbr("Spout steel", (0.72, 0.72, 0.74), 0.22, 1.0)
    M["lever"] = R.pbr("Lever zinc", (0.5, 0.51, 0.53), 0.3, 1.0)
    M["cup"] = R.pbr("Filler pocket", (0.018, 0.018, 0.02), 0.55, 0.0)
    R.micro(M["cup"], scale=1200.0, bump=0.04, rough_var=0.2, smudge=0.3)
    M["neck"] = R.pbr("Filler neck", (0.1, 0.1, 0.105), 0.45, 0.85)
    M["pipe"] = R.pbr("Fuel line steel", (0.26, 0.26, 0.27), 0.42, 1.0)
    R.micro(M["pipe"], scale=900.0, bump=0.02, rough_var=0.3, smudge=0.6)
    M["valve"] = VS.cast_iron("Shear valve casting", (0.14, 0.135, 0.13), rust=0.4)
    M["fuel"] = VS.emitter("Fuel", (1.0, 0.42, 0.04), 0.9)
    M["fuel_dash"] = VS.emitter("Fuel flowing", (1.0, 0.74, 0.28), 2.6)
    M["backdrop"] = R.pbr("Studio backdrop", (0.018, 0.019, 0.021), 0.9, 0.0)
    M["cut_alu"] = R.pbr("Section face aluminium", (0.36, 0.37, 0.39), 0.5, 0.5)
    R.micro(M["cut_alu"], scale=2600.0, bump=0.03, rough_var=0.25, smudge=0.15)
    M["cut_rubber"] = R.pbr("Section face rubber", (0.03, 0.03, 0.032), 0.8, 0.0)
    M["spring"] = R.pbr("Spring steel", (0.42, 0.43, 0.45), 0.28, 1.0)
    M["poppet"] = R.pbr("Poppet brass", (0.62, 0.45, 0.17), 0.28, 1.0)
    M["cut_brass"] = R.pbr("Section face brass", (0.75, 0.58, 0.26), 0.32, 0.9)
    return M


# ---------------------------------------------------------------- the station

def station(M) -> dict:
    S = {}
    pad = bpy.data.meshes.new("Concrete pad")
    pad.from_pydata([(-9.0, -14.0, 0.0015), (13.0, -14.0, 0.0015), (13.0, 11.0, 0.0015), (-9.0, 11.0, 0.0015)], [], [(0, 1, 2, 3)])
    pad.materials.append(M["concrete"])
    po = bpy.data.objects.new("Concrete pad", pad)
    bpy.context.collection.objects.link(po)
    po["part"] = "ground"
    S["ground"] = [po] + tag(R.ground([(0.0, 0.0)], 160.0), "ground")
    I = g.ISLAND
    isl = [rb("Island curb", (I["x0"], I["y0"], 0.0), (I["x1"], I["y1"], I["h"]), M["curb"], "island", r=0.012)]
    bx = BG_DX
    isl.append(rb("Island curb (far)", (I["x0"] + bx, I["y0"], 0.0), (I["x1"] + bx, I["y1"], I["h"]), M["curb"], "bg", r=0.012))
    D = g.DISP
    isl.append(rb("Dispenser plinth", (D["x0"], D["y0"], I["h"]), (D["x1"], D["y1"], D["z0"] - 0.001), M["kick"], "island", r=0.003))
    # the fuel lines under the cabinet: two risers out of the island, a shear valve on each, a flex line up into the cabinet
    for k, y in enumerate((-1.95, -1.62)):
        x = 2.0 + (0.06 if k else -0.06)
        isl.append(cyl(f"Fuel line riser {k}", 0.024, (x, y, I["h"] - 0.05), (x, y, D["z0"] + 0.06), M["pipe"], "island", bevel=0.0))
        isl.append(rb(f"Shear valve {k}", (x - 0.045, y - 0.05, D["z0"] + 0.06), (x + 0.045, y + 0.05, D["z0"] + 0.15), M["valve"], "island",
                      r=0.008))
        isl.append(cyl(f"Shear valve stub {k}", 0.02, (x, y, D["z0"] + 0.15), (x, y, D["z0"] + 0.25), M["pipe"], "island", bevel=0.0))
        isl.append(cyl(f"Shear valve lever {k}", 0.006, (x + 0.045, y, D["z0"] + 0.12), (x + 0.14, y + 0.02, D["z0"] + 0.13), M["lever"],
                       "island", bevel=0.0))
    S["pipes"] = [o for o in isl if o.name.startswith(("Fuel line", "Shear"))]
    tag(S["pipes"], "pipes")                     # their own part: the tipping cabinet is clip-checked against them
    S["island"] = [o for o in isl if o not in S["pipes"]]
    # canopy
    can = []
    deck = rb("Canopy deck", (-5.0, -10.0, 4.8), (11.5, 7.0, 5.35), M["deck"], "canopy", r=0.02)
    can.append(deck)
    for name, lo, hi in (("Canopy fascia front", (-5.06, 7.0, 4.72), (11.56, 7.06, 5.55)),
                         ("Canopy fascia back", (-5.06, -10.06, 4.72), (11.56, -10.0, 5.55)),
                         ("Canopy fascia left", (-5.06, -10.0, 4.72), (-5.0, 7.0, 5.55)),
                         ("Canopy fascia right", (11.5, -10.0, 4.72), (11.56, 7.0, 5.55))):
        can.append(rb(name, lo, hi, M["accent"], "canopy", r=0.01))
    can.append(rb("Canopy fascia stripe", (-5.075, 7.06, 4.8), (11.575, 7.075, 4.86), M["led"], "canopy", r=0.003))
    for x in (-0.3, 4.0, 8.4):
        for y in (-6.4, -2.6, 1.2, 4.8):
            can.append(rb(f"Canopy LED panel {x:+.1f} {y:+.1f}", (x - 0.6, y - 0.3, 4.785), (x + 0.6, y + 0.3, 4.8), M["panel"], "canopy",
                          r=0.004))
    for x in (2.0, 2.0 + bx):
        for y in (-4.1, 1.9):
            can.append(cyl(f"Canopy column {x:.1f} {y:.1f}", 0.16, (x, y, I["h"]), (x, y, 4.8), M["column"], "canopy", verts=48, bevel=0.0))
            can.append(cyl(f"Column kick plate {x:.1f} {y:.1f}", 0.165, (x, y, I["h"]), (x, y, I["h"] + 0.6), M["steel"], "canopy",
                           verts=48, bevel=0.0))
    S["canopy"] = can
    bg = []
    for y in (I["y0"] + 0.22, I["y1"] - 0.22):
        for x in (2.0, 2.0 + bx):
            bg.append(cyl(f"Bollard {x:.1f} {y:.1f}", 0.085, (x, y, I["h"]), (x, y, I["h"] + 1.0), M["yellow"], "bg", verts=32, bevel=0.2))
    bg.append(cyl("Bin", 0.22, (2.0, -3.35, I["h"]), (2.0, -3.35, I["h"] + 0.85), M["bin"], "bg", verts=40, bevel=0.06))
    bg.append(cyl("Bin lid", 0.235, (2.0, -3.35, I["h"] + 0.85), (2.0, -3.35, I["h"] + 0.93), M["bin"], "bg", verts=40, bevel=0.3))
    S["bg"] = bg
    return S


def outlet(name, at, M, part="dispenser"):
    """An outlet on the cabinet's car-side face: a flange, an arm out, an elbow down, a swivel ball at the hose line's first node."""
    x, y, z = at
    face = g.DISP["x0"]
    out = [cyl(f"{name} flange", 0.034, (face - 0.007, y, z + 0.045), (face - 0.001, y, z + 0.045), M["steel"], part, bevel=0.2)]
    out.append(cyl(f"{name} arm", 0.015, (face - 0.006, y, z + 0.045), (x, y, z + 0.045), M["steel"], part, bevel=0.0))
    out.append(ball(f"{name} elbow", 0.017, (x, y, z + 0.045), M["steel"], part))
    out.append(cyl(f"{name} drop", 0.014, (x, y, z + 0.045), (x, y, z + 0.012), M["steel"], part, bevel=0.0))
    out.append(ball(f"{name} swivel", BALL_R, (x, y, z), M["alu"], part))
    return out


def open_box(o, top=False):
    """A rounded box without its floor (and its lid): a dispenser is a hollow cabinet standing over its fuel lines."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    zs = [v.co.z for v in bm.verts]
    lo, hi = min(zs), max(zs)
    kill = [f for f in bm.faces if abs(f.normal.z) > 0.99 and (abs(f.calc_center_median().z - lo) < 1e-6 or (top and abs(f.calc_center_median().z - hi) < 1e-6))]
    bmesh.ops.delete(bm, geom=kill, context="FACES_ONLY")
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    return o


def dispenser(M) -> dict:
    """The cabinet in world coordinates at rest; everything that tips is then hung from the pivot."""
    D, P = g.DISP, {}
    x0, x1, y0, y1, z0 = D["x0"], D["x1"], D["y0"], D["y1"], D["z0"]
    objs = [open_box(rb("Cabinet kick plate", (x0, y0, z0), (x1, y1, z0 + 0.09), M["kick"], "dispenser", r=0.004), top=True),
            open_box(rb("Cabinet lower", (x0, y0, z0 + 0.09), (x1, y1, 1.05), M["steel"], "dispenser", r=0.008)),
            rb("Cabinet trim", (x0 - 0.004, y0 - 0.004, 1.05), (x1 + 0.004, y1 + 0.004, 1.13), M["accent"], "dispenser", r=0.01),
            rb("Cabinet head", (x0, y0, 1.13), (x1, y1, 2.05), M["white"], "dispenser", r=0.012),
            rb("Cabinet crown", (x0 - 0.01, y0 - 0.01, 2.05), (x1 + 0.01, y1 + 0.01, D["top"]), M["accent"], "dispenser", r=0.015),
            rb("Crown LED strip", (x0 - 0.0125, y0 + 0.05, 2.12), (x0 - 0.009, y1 - 0.05, 2.15), M["led"], "dispenser", r=0.001)]
    # the car-side face (x0): a door panel with louvres, the display, keypad, card slot, nozzle boots
    objs.append(rb("Door panel", (x0 - 0.003, y0 + 0.06, z0 + 0.14), (x0 + 0.01, y1 - 0.06, 0.98), M["steel"], "dispenser", r=0.004))
    for k in range(7):
        z = z0 + 0.22 + 0.055 * k
        objs.append(rb(f"Louvre {k}", (x0 - 0.0045, y0 + 0.16, z), (x0, y0 + 0.46, z + 0.018), M["slot"], "dispenser", r=0.002))
    objs.append(rb("Display bezel", (x0 - 0.006, -2.13, 1.52), (x0 + 0.01, -1.67, 1.88), M["bezel"], "dispenser", r=0.006))
    objs.append(rb("Display", (x0 - 0.0075, -2.11, 1.54), (x0 - 0.004, -1.69, 1.86), M["display"], "dispenser", r=0.002))
    for i in range(3):
        for j in range(4):
            y, z = -2.07 + 0.034 * i, 1.33 + 0.034 * j
            objs.append(rb(f"Key {i}{j}", (x0 - 0.009, y, z), (x0 + 0.002, y + 0.026, z + 0.026), M["key"], "dispenser", r=0.003))
    objs.append(rb("Card slot", (x0 - 0.02, -1.92, 1.34), (x0 + 0.002, -1.80, 1.44), M["bezel"], "dispenser", r=0.006))
    objs.append(rb("Card slot mouth", (x0 - 0.0205, -1.90, 1.385), (x0 - 0.018, -1.82, 1.392), M["slot"], "dispenser", r=0.0005))
    for name, y in (("Nozzle boot (empty)", -1.74), ("Nozzle boot", -2.02)):
        objs.append(rb(name, (x0 - 0.11, y - 0.055, 1.13), (x0 + 0.005, y + 0.055, 1.27), M["boot"], "dispenser", r=0.02))
        objs.append(rb(f"{name} mouth", (x0 - 0.1105, y - 0.035, 1.19), (x0 - 0.06, y + 0.035, 1.271), M["slot"], "dispenser", r=0.01))
    objs += outlet("Outlet", g.OUTLET, M) + outlet("Outlet 2", g.OUTLET2, M)
    P["cabinet"] = objs
    return P


def holstered(M, nozzle_meshes, at_y, outlet_at, name="Hose 2") -> list:
    """A second grade's hose from its outlet down in a loop to its nozzle, the nozzle resting in its boot (the spout into the boot,
    the handle out, the hose dropping from its back end)."""
    x0 = g.DISP["x0"]
    ox, oy, oz = outlet_at
    tip = Vector((x0 - 0.05, at_y, 1.20))
    d_in = Vector((0.949, 0.0, 0.316))
    m = frame(tip, d_in, (0.0, 0.0, 1.0))
    noz = []
    for me, _ in nozzle_meshes:
        o = bpy.data.objects.new(me.name + f" ({name})", me)
        bpy.context.collection.objects.link(o)
        o.matrix_world = m
        o["part"] = "dispenser"
        noz.append(o)
    sw = m @ Vector(NOZZLE_SWIVEL)
    out_dir = (sw - m @ Vector((-0.15, 0.0, -0.01))).normalized()
    pts = [Vector((ox, oy, oz - SOCKET)), Vector((ox - 0.012, oy, oz - 0.4)), Vector((ox - 0.06, oy + 0.01, 1.0)),
           Vector((1.50, (oy + at_y) / 2, 0.47)), Vector((1.395, at_y, 0.66)), Vector((1.39, at_y, 0.95)), sw + out_dir * 0.07,
           sw + out_dir * SOCKET]
    pts = catmull(pts, 10)
    h = empty_mesh(name, M["hose"], "dispenser")
    radii = np.full(len(pts), g.HOSE_R)
    radii[-4:] = np.linspace(g.HOSE_R, 0.0105, 4)
    set_tube(h, pts, radii)
    return noz + [h]


def catmull(pts, n=8):
    """A Catmull-Rom curve through the points, n samples per span."""
    P = [np.asarray(p, float) for p in pts]
    P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2])
    return np.array(out)


# ---------------------------------------------------------------- the car

def car_load(source) -> dict:
    root, body, wheels, geom = base.load_source_car(source)
    return {"root": root, "body": body, "wheels": wheels, "geom": geom}


def car_dress(C, M) -> dict:
    root = C["root"]
    for o in root.children_recursive:
        if o.type == "MESH":
            o["part"] = "car"
    paint = bpy.data.materials.get("blue")
    if paint is None:
        raise ValueError("missing the CC0 car's body material")
    ps = paint.node_tree.nodes.get("Principled BSDF")
    ps.inputs["Base Color"].default_value = (0.8, 0.8, 0.78, 1)          # pearl white
    ps.inputs["Metallic"].default_value = 0.12
    ps.inputs["Roughness"].default_value = 0.24
    ps.inputs["Coat Weight"].default_value = 1.0
    ps.inputs["Coat Roughness"].default_value = 0.03
    tail = bpy.data.materials.get("tail")
    C["tail"] = tail.node_tree.nodes.get("Principled BSDF") if tail and tail.use_nodes else None
    if C["tail"] is not None:
        C["tail"].inputs["Emission Color"].default_value = (1.0, 0.02, 0.01, 1)
        C["tail"].inputs["Emission Strength"].default_value = 0.0
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    hit, loc, nor, idx, ob, mw = bpy.context.scene.ray_cast(dg, Vector((3.0, g.FUEL_DOOR[1], g.FUEL_DOOR[2])), Vector((-1.0, 0.0, 0.0)))
    if not hit:
        raise ValueError("no quarter panel at the fuel door")
    C["panel"], C["panel_x"] = ob.name, round(loc.x, 4)
    _fuel_door_hole(ob)
    C["pocket"] = tag(_pocket(M, root), "car")
    C["nozzle"], C["nozzle_meshes"] = nozzle(M, root)
    return C


def _rounded_square(cy, cz, half, rr, n=6):
    pts = []
    for (sy, sz), a0 in (((1, 1), 0.0), ((-1, 1), 90.0), ((-1, -1), 180.0), ((1, -1), 270.0)):
        c = (cy + sy * (half - rr), cz + sz * (half - rr))
        for k in range(n + 1):
            a = math.radians(a0 + 90.0 * k / n)
            pts.append((c[0] + rr * math.cos(a), c[1] + rr * math.sin(a)))
    return pts


DOOR_HALF = 0.0765                                 # the hole in the panel (the pocket's rim sits 2 mm inside it)
POCKET_HALF = 0.0745


def _fuel_door_hole(ob):
    """Cut the fuel door's opening through the quarter panel (exact boolean, baked)."""
    outline = _rounded_square(g.FUEL_DOOR[1], g.FUEL_DOOR[2], DOOR_HALF, 0.018)
    m = len(outline)
    V = [(x, y, z) for x in (0.62, 0.95) for y, z in outline]
    F = [(j, (j + 1) % m, m + (j + 1) % m, m + j) for j in range(m)] + [tuple(range(m))[::-1], tuple(m + j for j in range(m))]
    me = bpy.data.meshes.new("Fuel door cutter")
    me.from_pydata(V, [], F)
    me.validate()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    cu = bpy.data.objects.new("Fuel door cutter", me)
    bpy.context.collection.objects.link(cu)
    md = ob.modifiers.new("Fuel door", "BOOLEAN")
    md.operation, md.solver, md.object = "DIFFERENCE", "EXACT", cu
    md.use_hole_tolerant = True
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    new = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    old = ob.data
    ob.modifiers.clear()
    for mod in list(ob.modifiers):
        ob.modifiers.remove(mod)
    ob.data = new
    if old.users == 0:
        bpy.data.meshes.remove(old)
    bpy.data.objects.remove(cu)


def _pocket(M, root) -> list:
    """The recessed pocket behind the open fuel door (open to the outside), the filler neck along the spout's line, the flap hinged
    at its front edge and swung open, the cap clipped inside the flap. Built in the car's frame (root at rest is the world)."""
    fx, fy, fz = g.FUEL_DOOR
    rim = fx + 0.002
    back = fx - g.POCKET_DEPTH
    t = 0.0025
    outer = _rounded_square(fy, fz, POCKET_HALF, 0.016)
    inner = _rounded_square(fy, fz, POCKET_HALF - t, 0.0135)
    m = len(outer)
    V = [(rim, y, z) for y, z in outer] + [(rim, y, z) for y, z in inner] + [(back + t, y, z) for y, z in inner] + \
        [(back, y, z) for y, z in outer]
    F = [(j, (j + 1) % m, m + (j + 1) % m, m + j) for j in range(m)]                    # the rim's lip
    F += [(m + j, m + (j + 1) % m, 2 * m + (j + 1) % m, 2 * m + j) for j in range(m)]  # inside wall
    F += [(3 * m + j, 3 * m + (j + 1) % m, (j + 1) % m, j) for j in range(m)]          # outside wall
    walls = VS.mesh_obj("Fuel pocket walls", V, F, [M["cup"]], smooth=True, sharp=50.0)
    # the back wall: from the outline in to the neck's hole (centred on the pocket)
    hole_r = 0.0205
    ang = [math.atan2(z - fz, y - fy) for y, z in inner]
    circ = [(fy + hole_r * math.cos(a), fz + hole_r * math.sin(a)) for a in ang]
    V = [(back + t, y, z) for y, z in inner] + [(back + t, y, z) for y, z in circ] + [(back, y, z) for y, z in outer] + \
        [(back, y, z) for y, z in circ]
    F = [(j, (j + 1) % m, m + (j + 1) % m, m + j) for j in range(m)]
    F += [(2 * m + j, 3 * m + j, 3 * m + (j + 1) % m, 2 * m + (j + 1) % m) for j in range(m)]
    F += [(m + j, m + (j + 1) % m, 3 * m + (j + 1) % m, 3 * m + j) for j in range(m)]
    backw = VS.mesh_obj("Fuel pocket back", V, F, [M["cup"]], smooth=True, sharp=50.0)
    # the filler neck: a tube (wall 4.5 mm) from the back wall in along the spout's line, a lip at its mouth
    d = Vector(g.D_IN)
    mouth = Vector(g.MOUTH)
    neck = VS.lathe("Filler neck", [(0.016, -0.004), (0.0205, -0.004), (0.0205, 0.14), (0.016, 0.14)], [M["neck"]], n=48)
    neck.matrix_world = axis_frame(mouth, d)
    lip = VS.lathe("Filler neck lip", [(0.016, -0.006), (0.0235, -0.006), (0.0235, 0.0), (0.016, 0.0)], [M["neck"]], n=48)
    lip.matrix_world = axis_frame(mouth, d)
    # the flap: hinged at the pocket's front edge (toward the nose), swung open 95 degrees about a vertical axis; built in a frame
    # with the hinge on its z axis and the flap reaching back along -y, its outer face at x = 0
    hw = DOOR_HALF + 0.004
    fl = _rounded_square(-hw, 0.0, hw, 0.02)
    mf = len(fl)
    Vf = [(0.0, y, z) for y, z in fl] + [(-0.003, y, z) for y, z in fl]
    Ff = [(j, (j + 1) % mf, mf + (j + 1) % mf, mf + j) for j in range(mf)] + [tuple(range(mf))[::-1], tuple(mf + j for j in range(mf))]
    flap = VS.mesh_obj("Fuel door flap", Vf, Ff, [bpy.data.materials["blue"]], smooth=True, sharp=40.0)
    hinge = Vector((rim + 0.004, fy + DOOR_HALF + 0.002, fz))
    flap.matrix_world = Matrix.Translation(hinge) @ Matrix.Rotation(math.radians(95.0), 4, "Z")
    cap = VS.lathe("Fuel cap", [(0.0001, 0.0), (0.028, 0.0), (0.03, 0.004), (0.03, 0.022), (0.026, 0.026), (0.0001, 0.026)], [M["cup"]],
                   n=48)
    cap.matrix_world = flap.matrix_world @ Matrix.Translation((-0.004, -hw, 0.0)) @ Matrix.Rotation(-math.pi / 2, 4, "Y")
    out = [walls, backw, neck, lip, flap, cap]
    adopt(out, root)
    return out


# ---------------------------------------------------------------- the nozzle (its own frame: x into the car, z up across it)

NOZZLE_SWIVEL = None


def nozzle_parts(M) -> list:
    """The nozzle's pieces in its own frame (origin at the filler's mouth, +x along the spout into the car). Returns
    [(mesh, mats)] so a second nozzle can share them."""
    global NOZZLE_SWIVEL
    d = Vector(g.D_IN)
    up = Vector((-math.sin(g.SPOUT_DOWN), 0.0, math.cos(g.SPOUT_DOWN)))
    na = Vector(g.N_ATTACH) - Vector(g.MOUTH)
    sw = (na.dot(d), 0.0, na.dot(up))                                   # the swivel's centre in the nozzle frame
    NOZZLE_SWIVEL = sw
    parts = []
    spout = VS.lathe("Nozzle spout", [(0.0001, g.SPOUT_IN), (0.0095, g.SPOUT_IN), (0.0105, g.SPOUT_IN - 0.002), (0.0105, -0.055),
                                      (0.0001, -0.055)], [M["spout"]], n=40)
    ring = VS.lathe("Spout ring", [(0.0106, 0.040), (0.0122, 0.042), (0.0122, 0.048), (0.0106, 0.050)], [M["spout"]], n=40)
    collar = VS.lathe("Spout collar", [(0.0001, -0.050), (0.0165, -0.050), (0.0172, -0.054), (0.0172, -0.066), (0.0001, -0.066)],
                      [M["nozzle"]], n=6)
    for o in (spout, ring, collar):
        o.matrix_world = Matrix.Rotation(math.pi / 2, 4, "Y")           # lathe z -> nozzle +x
    path = [(-0.062, 0.0, 0.0), (-0.09, 0.0, 0.006), (-0.13, 0.0, 0.009), (-0.17, 0.0, 0.004), (sw[0] + 0.022, 0.0, sw[2] + 0.004),
            (sw[0] + 0.004, 0.0, sw[2])]
    pts = catmull(path, 6)
    radii = np.interp(np.linspace(0, 1, len(pts)), [0, 0.2, 0.55, 0.85, 1.0], [0.019, 0.024, 0.026, 0.022, 0.017])
    bodyo = sweep("Nozzle body", pts, radii, [M["nozzle"]], "nozzle", sides=32)
    gp = [p for p in pts if -0.205 < p[0] < -0.105]
    grip = sweep("Nozzle grip", gp, np.full(len(gp), 0.0) + np.interp([p[0] for p in gp], [-0.205, -0.105], [0.0245, 0.0285]),
                 [M["grip"]], "nozzle", sides=32)
    swb = R.ball("Nozzle swivel", BALL_R, sw, M["alu"])
    # the lever under the body and the guard round it
    lev = [(-0.188, -0.024), (-0.17, -0.036), (-0.14, -0.046), (-0.11, -0.05), (-0.088, -0.047)]
    lever = VS.prism("Nozzle lever", [(x, z) for x, z in lev] + [(x, z - 0.006) for x, z in lev[::-1]], -0.009, 0.009, [M["lever"]])
    lever.matrix_world = Matrix.Rotation(math.pi / 2, 4, "X")           # prism (x, y=z_nozzle) extruded along nozzle y
    guard_pts = catmull([(-0.068, 0.0, -0.016), (-0.07, 0.0, -0.05), (-0.09, 0.0, -0.078), (-0.15, 0.0, -0.084), (-0.19, 0.0, -0.068),
                         (-0.207, 0.0, -0.036), (-0.205, 0.0, -0.02)], 8)
    guard = sweep("Nozzle guard", guard_pts, np.full(len(guard_pts), 0.0055), [M["nozzle"]], "nozzle", sides=16)
    for o in (spout, ring, collar, bodyo, grip, swb, lever, guard):
        o["part"] = "nozzle"
        bpy.context.view_layer.update()
        o.data.transform(o.matrix_world)                                 # bake each piece into the nozzle frame
        o.matrix_world = Matrix.Identity(4)
        parts.append((o.data, None))
        bpy.data.objects.remove(o)
    return parts


def nozzle(M, root) -> list:
    """The nozzle in the filler neck, in the car's frame (moves with the car)."""
    global NOZZLE_FRAME
    d = Vector(g.D_IN)
    up = Vector((-math.sin(g.SPOUT_DOWN), 0.0, math.cos(g.SPOUT_DOWN)))
    m = frame(Vector(g.MOUTH), d, up)
    NOZZLE_FRAME = m
    global NOZZLE_EXIT
    NOZZLE_EXIT = (m.to_3x3() @ Vector((-math.cos(EXIT_DOWN), 0.0, -math.sin(EXIT_DOWN)))).normalized()
    meshes = nozzle_parts(M)
    out = []
    for me, _ in meshes:
        o = bpy.data.objects.new(me.name, me)
        bpy.context.collection.objects.link(o)
        o.matrix_world = m
        o["part"] = "nozzle"
        out.append(o)
    adopt(out, root)
    return out, meshes


# ---------------------------------------------------------------- the breakaway (outside)

UPPER = [(0.0085, 0.0003), (0.0255, 0.0003), (0.027, 0.0018), (0.027, 0.0100), (0.024, 0.0125), (0.024, 0.0560), (0.015, 0.0600),
         (0.015, 0.0670), (0.0001, 0.0670), (0.0001, 0.0085), (0.0085, 0.0085)]
UPPER_MAT = [0, 0, 2, 0, 1, 0, 0, 0, 0, 0, 0]
LOWER = [(0.0085, 0.0003), (0.024, 0.0003), (0.024, 0.0060), (0.022, 0.0080), (0.022, 0.0530), (0.015, 0.0570), (0.015, 0.0715),
         (0.0001, 0.0715), (0.0001, 0.0085), (0.0085, 0.0085)]
LOWER_MAT = [0, 0, 0, 1, 0, 0, 0, 0, 0, 0]


def _hex(z0, z1):
    return [(0.0172, z0), (0.0185, z0 + 0.001), (0.0185, z1 - 0.001), (0.0172, z1), (0.0001, z1), (0.0001, z0)]


def _ferrule(z0, z1):
    return [(0.0136, z0), (0.0168, z0), (0.0172, z0 + 0.0008), (0.0172, z1 - 0.001), (0.0164, z1), (0.0136, z1)]


def _nose():
    return [(0.0001, 0.0), (0.0052, 0.0), (0.006, 0.0008), (0.006, L_NOSE), (0.0001, L_NOSE)]


def breakaway(M) -> dict:
    """The two halves, each under its own empty (local z from the joint toward its own hose), with its poppet nose on an empty that
    slides along z."""
    B = {}
    mats = [M["alu"], M["alu_body"], M["band"]]
    for key, prof, pm, hex_z, fer_z in (("upper", UPPER, UPPER_MAT, (0.066, 0.080), (g.UPPER_L, g.UPPER_L + 0.025)),
                                        ("lower", LOWER, LOWER_MAT, (0.0705, 0.085), (g.LOWER_L, g.LOWER_L + 0.025))):
        e = VS.empty(f"Breakaway {key} half")
        body = VS.lathe(f"Breakaway {key} body", prof, mats, seg_mat=pm, n=72, parent=e, part=key)
        hx = VS.lathe(f"Breakaway {key} hex", _hex(*hex_z), [M["alu"]], n=6, parent=e, part=key, sharp=30.0)
        fr = VS.lathe(f"Breakaway {key} ferrule", _ferrule(*fer_z), [M["ferrule"]], n=8, parent=e, part=key, sharp=30.0)
        pe = VS.empty(f"Breakaway {key} poppet", parent=e)
        nose = VS.lathe(f"Breakaway {key} poppet nose", _nose(), [M["poppet"]], n=40, parent=pe, part=key)
        B[key] = {"empty": e, "poppet": pe, "objs": [body, hx, fr, nose]}
    return B


def nose_z(open_k: float) -> float:
    """Where a poppet's nose tip sits (half frame, from the joint face plane) when it is open_k open."""
    return HEAD_Z0 + g.POPPET_STROKE * open_k - L_NOSE


# ---------------------------------------------------------------- the breakaway cut in half (section studio)

SEC_UPPER = [(0.0085, 0.0003), (0.0255, 0.0003), (0.027, 0.0018), (0.027, 0.0100), (0.024, 0.0125), (0.024, 0.0560), (0.015, 0.0600),
             (0.015, 0.0660), (0.017, 0.0660), (0.017, 0.0800), (0.0172, 0.0800), (0.0172, 0.1050), (0.0136, 0.1050), (0.0136, 0.0810),
             (0.009, 0.0810), (0.009, 0.0500), (0.013, 0.0500), (0.013, 0.0085), (0.0085, 0.0085)]
SEC_UPPER_MAT = [0, 0, 2, 0, 1, 0, 0, 0, 0, 0, 3, 3, 3, 0, 0, 0, 0, 0, 0]
SEC_LOWER = [(0.0085, 0.0003), (0.024, 0.0003), (0.024, 0.0060), (0.022, 0.0080), (0.022, 0.0530), (0.015, 0.0570), (0.015, 0.0705),
             (0.017, 0.0705), (0.017, 0.0850), (0.0172, 0.0850), (0.0172, 0.1100), (0.0136, 0.1100), (0.0136, 0.0860), (0.009, 0.0860),
             (0.009, 0.0500), (0.013, 0.0500), (0.013, 0.0085), (0.0085, 0.0085)]
SEC_LOWER_MAT = [0, 0, 0, 1, 0, 0, 0, 0, 0, 3, 3, 3, 0, 0, 0, 0, 0, 0]
POPPET = [(0.0001, -L_NOSE), (0.0052, -L_NOSE), (0.006, -L_NOSE + 0.0008), (0.006, 0.0), (0.011, 0.0), (0.011, 0.0024), (0.0102, 0.003),
          (0.003, 0.003), (0.003, 0.045), (0.0001, 0.045)]
SPRING_R, SPRING_WIRE, SPRING_TURNS = 0.0080, 0.0008, 5
SPRING_TOP = 0.048 - 0.0003 - SPRING_WIRE


def spring_pts(z0: float, z1: float, n_per_half: int = 18) -> list:
    """The spring's wire as arcs: only the halves of each turn behind the cut (y >= 0), each from y = 0 to y = 0."""
    arcs = []
    for t in range(SPRING_TURNS):
        a = np.linspace(0.0, math.pi, n_per_half)
        s = (t + a / (2 * math.pi)) / SPRING_TURNS
        arcs.append(np.stack([SPRING_R * np.cos(a), SPRING_R * np.sin(a), z0 + (z1 - z0) * s], 1))
    return arcs


def section(M) -> dict:
    X = {}
    mats_u = [M["alu"], M["alu_body"], M["band"], M["ferrule"]]
    for key, prof, pm, z_hose in (("upper", SEC_UPPER, SEC_UPPER_MAT, 0.0815), ("lower", SEC_LOWER, SEC_LOWER_MAT, 0.0865)):
        e = VS.empty(f"Section {key} half")
        body = VS.lathe(f"Section {key} body", prof, mats_u + [M["cut_alu"]], seg_mat=pm, n=64, a0=0.0, a1=math.pi, cap_mat=4, parent=e,
                        part=f"sec_{key}_body")
        hub = VS.lathe(f"Section {key} spider hub", [(0.0035, 0.048), (0.0055, 0.048), (0.0055, 0.050), (0.0035, 0.050)],
                       [M["alu"], M["cut_alu"]], n=32, a0=0.0, a1=math.pi, cap_mat=1, parent=e, part=f"sec_{key}_body")
        arms = []
        for k, a in enumerate((math.radians(35), math.radians(145))):
            ca, sa = math.cos(a), math.sin(a)
            w = 0.0008
            pts = [(0.0054 * ca - w * sa, 0.0054 * sa + w * ca), (0.0129 * ca - w * sa, 0.0129 * sa + w * ca),
                   (0.0129 * ca + w * sa, 0.0129 * sa - w * ca), (0.0054 * ca + w * sa, 0.0054 * sa - w * ca)]
            arms.append(VS.prism(f"Section {key} spider arm {k}", pts, 0.0482, 0.0498, [M["alu"]], parent=e, part=f"sec_{key}_body"))
        hose = VS.lathe(f"Section {key} hose", [(0.0095, z_hose), (0.013, z_hose), (0.013, 0.42), (0.0095, 0.42)], [M["hose"],
                        M["cut_rubber"]], n=48, a0=0.0, a1=math.pi, cap_mat=1, parent=e, part=f"sec_{key}_hose")
        pe = VS.empty(f"Section {key} poppet", parent=e)
        pop = VS.lathe(f"Section {key} poppet", POPPET, [M["poppet"], M["cut_brass"]], n=48, a0=0.0, a1=math.pi, cap_mat=1, parent=pe,
                       part=f"sec_{key}_poppet")
        spr = empty_mesh(f"Section {key} spring", M["spring"], f"sec_{key}_spring", parent=e)
        X[key] = {"empty": e, "poppet": pe, "spring": spr, "objs": [body, hub, *arms, hose, pop, spr]}
    X["fuel"] = empty_mesh("Section fuel", M["fuel"], "fluid")
    X["flow"] = empty_mesh("Section fuel flowing", M["fuel_dash"], "fluid")
    return X


def set_spring(o, z0, z1):
    """The spring between the poppet's head (z0) and the spider (z1), as cut arcs (one tube per half turn)."""
    me = o.data
    me.clear_geometry()
    V, F = [], []
    sides = 10
    for arc in spring_pts(z0, z1):
        tmp_v = []
        n = len(arc)
        prev = None
        for i, c in enumerate(arc):
            t = arc[min(i + 1, n - 1)] - arc[max(i - 1, 0)]
            t = t / np.linalg.norm(t)
            u = np.cross(t, [0.0, 0.0, 1.0]) if prev is None else prev - (prev @ t) * t
            u /= np.linalg.norm(u)
            prev = u
            v = np.cross(t, u)
            for k in range(sides):
                a = 2 * math.pi * k / sides
                tmp_v.append(c + SPRING_WIRE * (math.cos(a) * u + math.sin(a) * v))
        b0 = len(V)
        V += tmp_v
        for i in range(n - 1):
            for k in range(sides):
                a, b = b0 + i * sides + k, b0 + i * sides + (k + 1) % sides
                F.append((a, b, b + sides, a + sides))
        F.append(tuple(b0 + k for k in range(sides))[::-1])
        F.append(tuple(b0 + (n - 1) * sides + k for k in range(sides)))
    me.from_pydata([tuple(map(float, v)) for v in V], [], F)
    me.shade_smooth()
    me.update()


# ---------------------------------------------------------------- lights and world

def lamps() -> dict:
    L = {}

    def area(name, loc, target, size, colour=(1.0, 0.97, 0.93), size_y=None):
        d = bpy.data.lights.new(name, "AREA")
        d.size, d.color, d.energy = size, colour, 0.0
        d.shape = "RECTANGLE"
        d.size_y = size_y if size_y else size * 0.6
        o = bpy.data.objects.new(name, d)
        bpy.context.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        L[name] = o
        return o
    for x in (-0.3, 4.0, 8.4):
        for y in (-6.4, -2.6, 1.2, 4.8):
            area(f"canopy {x:+.1f} {y:+.1f}", (x, y, 4.77), (x, y, 0.0), 1.2, (1.0, 0.98, 0.95), 0.6)
    s = SEC
    area("sec_key", s + Vector((-0.35, -0.55, 0.35)), s, 0.6)
    area("sec_rim", s + Vector((0.45, 0.35, 0.3)), s, 0.5, (0.85, 0.9, 1.0))
    area("sec_fill", s + Vector((0.5, -0.5, -0.25)), s, 0.8)
    return L


def world(sc, strength=1.0):
    rot = R.world(sc, SUN_FROM, strength)
    env = next(n for n in sc.world.node_tree.nodes if n.type == "TEX_ENVIRONMENT")
    _lon, lat = fd._hdri_sun(env.image)
    h = Vector((SUN_FROM.x, SUN_FROM.y, 0.0)).normalized()
    sun_dir = Vector((h.x * math.cos(lat), h.y * math.cos(lat), math.sin(lat)))
    bpy.ops.object.light_add(type="SUN")
    sun = bpy.context.object
    sun.name = "Sun"
    fd._aim_sun(sun, sun_dir, 3.2)
    sun.data.color = (1.0, 0.88, 0.74)
    bg = sc.world.node_tree.nodes["Background"]
    return {"bg": bg, "sun": sun, "sun_dir": sun_dir, "rot": rot}


# ---------------------------------------------------------------- everything

def build(source, samples: int) -> dict:
    fetch()
    C = car_load(source)                                                   # opens the car's .blend as the scene: first
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.02
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    sc.cycles.max_bounces = 8
    sc.cycles.blur_glossy = 0.5
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = 0.0
    sc.render.use_persistent_data = True
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    M = materials()
    car_dress(C, M)
    S = station(M)
    P = dispenser(M)
    piv = VS.empty("Dispenser pivot")
    piv.location = PIVOT
    bpy.context.view_layer.update()
    adopt(P["cabinet"], piv)
    P["hose2"] = holstered(M, C["nozzle_meshes"], -2.02, g.OUTLET2)
    adopt(P["hose2"], piv)
    P["pivot"] = piv
    # these dispensers serve both lanes: the far (+x) face carries the same display, keypad, boots, outlets and two holstered hoses,
    # mirrored across the cabinet's middle (the hose in the near face's empty boot exists only there)
    hose1 = holstered(M, C["nozzle_meshes"], -1.74, g.OUTLET, name="Hose 1 (far face)")
    mir = Matrix.Translation((2.0 * PIVOT.x, 0.0, 0.0)) @ Matrix.Scale(-1.0, 4, (1.0, 0.0, 0.0))
    shell = {"Cabinet kick plate", "Cabinet lower", "Cabinet trim", "Cabinet head", "Cabinet crown"}
    far_face = []
    for o in P["cabinet"] + P["hose2"]:
        if o.name in shell:
            continue
        c2 = o.copy()
        bpy.context.collection.objects.link(c2)
        c2.parent = None
        c2.matrix_world = mir @ o.matrix_world
        c2.name = o.name + " (far face)"
        far_face.append(c2)
    for o in hose1:
        o.matrix_world = mir @ o.matrix_world
        far_face.append(o)
    adopt(far_face, piv)
    P["cabinet"] = P["cabinet"] + far_face
    # the second island's dispenser: the same meshes, moved across
    far = []
    for o in P["cabinet"] + P["hose2"]:
        c2 = o.copy()
        bpy.context.collection.objects.link(c2)
        c2.parent = None
        c2.matrix_world = Matrix.Translation((BG_DX, 0.0, 0.0)) @ o.matrix_world
        c2["part"] = "bg"
        far.append(c2)
    S["far"] = far
    B = breakaway(M)
    H = {"whip": empty_mesh("Whip hose", M["hose"], "upper"), "main": empty_mesh("Main hose", M["hose"], "lower"),
         "line": empty_mesh("Hose (no breakaway)", M["hose"], "lower")}
    sock = VS.lathe("Hose socket", SOCKET_PROFILE, [M["ferrule"]], n=40, sharp=30.0)
    for key, part in (("sock_whip", "upper"), ("sock_main", "lower"), ("sock_line_a", "lower"), ("sock_line_b", "lower")):
        o = sock.copy()
        bpy.context.collection.objects.link(o)
        o.name = f"Hose socket ({key})"
        o["part"] = part
        H[key] = o
    bpy.data.objects.remove(sock)
    X = section(M)
    me = bpy.data.meshes.new("Section backdrop card")
    me.from_pydata([(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)], [], [(0, 1, 2, 3)])
    me.materials.append(M["backdrop"])
    card = bpy.data.objects.new("Section backdrop card", me)
    bpy.context.collection.objects.link(card)
    card["part"] = "graphic"
    X["card"] = card
    L = lamps()
    Wd = world(sc)
    fd.grade(sc, bloom=(1.0, 0.1, 0.45), dispersion=0.002)            # the vignette is drawn in post (the overlay)
    return {"sc": sc, "cam": cam, "M": M, "C": C, "S": S, "P": P, "B": B, "H": H, "X": X, "L": L, "W": Wd}
