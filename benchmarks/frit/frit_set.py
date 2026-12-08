"""EP.56 the sets (Blender only): a windshield and its frit, the black ceramic band with its fade of dots.

The frit is drawn by the shader from the glass's own coordinates (in metres), so every dot stays crisp at any distance:
- a solid band BAND m wide all round (BAND_TOP at the top edge);
- then FADE m of dots on a PITCH grid, each dot shrinking to nothing (the "dot fade-out");
- the "third visor": a patch of dots behind the rear-view mirror, fading downward.
Each frit material has inputs (node values) the renderer drives: "Frit" (0 hides it), "Dots" (0 = a hard edge, no fade), "Heat"
(the oven's glow), and the urethane's "Age" (0 fresh black, 1 chalky and cracked by the sun).

Sets (each in its own place in the scene):
- "wind": the front of a car around its windshield: the curved glass (its frit between the plies), the painted roof, pillars and
  cowl, the pinch-weld flange under the glass edge and the bead of black urethane that glues the glass on, the rubber moulding,
  and inside the dash, the rear-view mirror and the two sun visors. The glass (with frit and moulding) hangs from "lift": the
  renderer lifts it off the bead.
- "oven": a bending furnace: firebrick walls glowing, the steel bending ring, a flat glass sheet with its frit that sags into
  shape (its vertices are moved by the renderer).
- "lens": a pane of glass in front of a striped board: with a hard frit edge the hot band warps the glass along it (a ripple of the
  outer surface, the "burn line"), which bends the stripes seen through it; with the dot fade the stripes run straight.
No text in the scene."""
from __future__ import annotations

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

from benchmarks.doorhandle import door_real as R

W, H = 1.40, 0.95                         # the windshield (m): width, height along the glass
BAND, BAND_TOP = 0.075, 0.05              # the solid band
FADE = 0.032                              # the dot fade-out beyond it
PITCH = 0.0042                            # the dot grid
RAKE = math.radians(30.0)                 # the glass leans back 30 degrees from horizontal
BOW = 0.10                                # the sides curve back this far
VISOR_W, VISOR_H = 0.40, 0.15             # the third-visor patch
BEAD_IN = 0.032                           # the urethane bead runs this far in from the glass's edge
WIND_ORIGIN = Vector((0.0, 0.0, 1.0))     # the bottom-centre of the glass, outer surface
OVEN_ORIGIN = Vector((0.0, 300.0, 0.0))
LENS_ORIGIN = Vector((0.0, -300.0, 0.0))


# ---------------------------------------------------------------- the glass's frame

def glass_frame() -> Matrix:
    """Local frame of the glass: x across, y up the glass, z out of the outer surface (toward the front and up)."""
    return Matrix.Translation(WIND_ORIGIN) @ Matrix.Rotation(RAKE, 4, "X")


def rim(inset: float, n: int = 24) -> list[tuple[float, float]]:
    """(u, v) round the glass, `inset` in from its edge: bottom left to right, up, across the top, down; closed."""
    a, b, t = -W / 2 + inset, W / 2 - inset, H - inset
    seg = lambda p, q: [(p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n) for i in range(n)]
    return seg((a, inset), (b, inset)) + seg((b, inset), (b, t)) + seg((b, t), (a, t)) + seg((a, t), (a, inset)) + [(a, inset)]


def bow(u: float) -> float:
    return -BOW * (u / (W / 2)) ** 2


def on_glass(u: float, v: float, w: float = 0.0) -> Vector:
    """A point in world space: u across (-W/2..W/2), v up the glass (0..H), w out of the outer surface."""
    return glass_frame() @ Vector((u, v, bow(u) + w))


# ---------------------------------------------------------------- materials

def _n(nt, kind, x=0, **inputs):
    nd = nt.nodes.new(kind)
    nd.location = (x, 0)
    for k, v in inputs.items():
        nd.inputs[k].default_value = v
    return nd


def _math(nt, op, a, b=None, clamp=False):
    nd = nt.nodes.new("ShaderNodeMath")
    nd.operation = op
    nd.use_clamp = clamp
    for i, x in enumerate((a, b)):
        if x is None:
            continue
        if isinstance(x, (int, float)):
            nd.inputs[i].default_value = x
        else:
            nt.links.new(x, nd.inputs[i])
    return nd.outputs[0]


def _value(nt, name, v):
    nd = nt.nodes.new("ShaderNodeValue")
    nd.name = name
    nd.label = name
    nd.outputs[0].default_value = v
    return nd.outputs[0]


def frit_mask(nt, size=(W, H)):
    """The frit's coverage (0..1) from the UVs (0..1 across the glass), with the node values "Frit" and "Dots"."""
    w, h = size
    uv = nt.nodes.new("ShaderNodeUVMap")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv.outputs["UV"], sep.inputs[0])
    um = _math(nt, "MULTIPLY", sep.outputs[0], w)
    vm = _math(nt, "MULTIPLY", sep.outputs[1], h)
    # distance in from the nearest edge (the top edge's band is narrower: offset it so one threshold serves)
    d_side = _math(nt, "MINIMUM", um, _math(nt, "SUBTRACT", w, um))
    d_bot = vm
    d_top = _math(nt, "ADD", _math(nt, "SUBTRACT", h, vm), BAND - BAND_TOP)
    d = _math(nt, "MINIMUM", d_side, _math(nt, "MINIMUM", d_bot, d_top))
    band = _math(nt, "LESS_THAN", d, BAND)
    # the dots: a PITCH grid; each dot's radius shrinks from touching (at the band) to nothing (FADE further in)
    k = _math(nt, "DIVIDE", _math(nt, "SUBTRACT", d, BAND), FADE)
    r_fade = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, k, clamp=True), 0.56 * PITCH)
    cu = _math(nt, "SUBTRACT", _math(nt, "FRACT", _math(nt, "DIVIDE", um, PITCH)), 0.5)
    cv = _math(nt, "SUBTRACT", _math(nt, "FRACT", _math(nt, "DIVIDE", vm, PITCH)), 0.5)
    dist = _math(nt, "MULTIPLY", _math(nt, "SQRT", _math(nt, "ADD", _math(nt, "MULTIPLY", cu, cu), _math(nt, "MULTIPLY", cv, cv))), PITCH)
    dots_on = _value(nt, "Dots", 1.0)
    in_fade = _math(nt, "MULTIPLY", _math(nt, "LESS_THAN", dist, r_fade), _math(nt, "GREATER_THAN", k, 0.0))
    dots = _math(nt, "MULTIPLY", in_fade, dots_on)
    # the third visor: under the top band at the middle, its dots shrinking downward
    du = _math(nt, "ABSOLUTE", _math(nt, "SUBTRACT", um, w / 2))
    dv = _math(nt, "SUBTRACT", _math(nt, "SUBTRACT", h, vm), BAND_TOP)
    kv = _math(nt, "DIVIDE", dv, VISOR_H)
    r_vis = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, kv, clamp=True), 0.56 * PITCH)
    in_patch = _math(nt, "MULTIPLY", _math(nt, "LESS_THAN", du, VISOR_W / 2), _math(nt, "GREATER_THAN", dv, 0.0))
    vis = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", in_patch, _math(nt, "LESS_THAN", dist, r_vis)), dots_on)
    cover = _math(nt, "MAXIMUM", band, _math(nt, "MAXIMUM", dots, vis))
    # "Paint" (0..1): how far the printing squeegee has swept across from the left edge (1: all printed)
    painted = _math(nt, "LESS_THAN", um, _math(nt, "MULTIPLY", _value(nt, "Paint", 1.0), w * 1.02))
    cover = _math(nt, "MULTIPLY", cover, painted)
    return _math(nt, "MULTIPLY", cover, _value(nt, "Frit", 1.0)), band


def frit_material(name="Frit enamel"):
    """Black ceramic enamel fused to the glass: a satin black, a fine rough grain; it glows with the oven's heat ("Heat")."""
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    nt = mt.node_tree
    out = nt.nodes["Material Output"]
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.004, 0.004, 0.0045, 1)
    b.inputs["Roughness"].default_value = 0.18
    b.inputs["Specular IOR Level"].default_value = 0.25
    heat = _value(nt, "Heat", 0.0)
    b.inputs["Emission Color"].default_value = (1.0, 0.06, 0.01, 1)     # red-hot, not white: the band must still read as a band
    nt.links.new(_math(nt, "MULTIPLY", heat, 2.5), b.inputs["Emission Strength"])
    b.inputs["Roughness"].default_value = 0.6
    cover, _band = frit_mask(nt)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(cover, mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(b.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    return mt


def urethane_material():
    """The glue: glossy black urethane; with "Age" the sun turns it chalky grey and cracks it."""
    mt = bpy.data.materials.new("Urethane bead")
    mt.use_nodes = True
    nt = mt.node_tree
    b = nt.nodes["Principled BSDF"]
    age = _value(nt, "Age", 0.0)
    cells = _n(nt, "ShaderNodeTexVoronoi", Scale=180.0)
    cells.feature = "DISTANCE_TO_EDGE"
    crack = _math(nt, "LESS_THAN", cells.outputs["Distance"], 0.06)
    cr = _math(nt, "MULTIPLY", crack, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", age, 0.3, clamp=True), 1.4))
    grey = _math(nt, "ADD", 0.015, _math(nt, "MULTIPLY", age, 0.1))
    col = _math(nt, "MULTIPLY", grey, _math(nt, "SUBTRACT", 1.0, _math(nt, "MULTIPLY", cr, 0.92)))
    cc = nt.nodes.new("ShaderNodeCombineColor")
    for i in range(3):
        nt.links.new(col, cc.inputs[i])
    nt.links.new(cc.outputs[0], b.inputs["Base Color"])
    nt.links.new(_math(nt, "ADD", 0.28, _math(nt, "MULTIPLY", age, 0.6)), b.inputs["Roughness"])
    bump = _n(nt, "ShaderNodeBump", Strength=0.6, Distance=0.0006)
    nt.links.new(cr, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return mt


def materials() -> dict:
    return {
        "glass": R.glass("Windshield glass", 0.78),
        "frit": frit_material(),
        "urethane": urethane_material(),
        "paint": R.car_paint("Body paint", (0.05, 0.11, 0.22)),
        "primer": R.micro(R.pbr("Pinch weld primer", (0.08, 0.085, 0.09), 0.5, 0.2), 1500.0, 0.05),
        "rubber": R.micro(R.pbr("Moulding rubber", (0.02, 0.02, 0.022), 0.62), 2200.0, 0.1),
        "dash": R.textured("Dash", "fabric_leather_01", 0.3, (0.035, 0.035, 0.04), 1.0, 0.25),
        "plastic": R.micro(R.pbr("Mirror housing", (0.02, 0.02, 0.022), 0.42), 3000.0, 0.03),
        "mirror": R.pbr("Mirror glass", (0.9, 0.9, 0.9), 0.02, 1.0),
        "cartridge": R.pbr("Cartridge", (0.86, 0.85, 0.8), 0.45, 0.0),
        "table": R.pbr("Print table", (0.82, 0.83, 0.85), 0.6, 0.0),
        "uvray": uvray_material(),
        "visor": R.textured("Sun visor", "polar_fleece", 0.18, (0.42, 0.4, 0.36), 1.0, 0.7, sheen=0.3),
        "headliner": R.textured("Headliner", "polar_fleece", 0.25, (0.5, 0.48, 0.44), 1.0, 0.7, sheen=0.3),
        "wiper": R.micro(R.pbr("Wiper arm", (0.015, 0.015, 0.017), 0.45, 0.3), 2500.0, 0.03),
        "brick": brick_material(),
        "steel": R.micro(R.pbr("Bending ring steel", (0.35, 0.34, 0.33), 0.45, 1.0), 1800.0, 0.04, 0.3, 0.5),
        "stripes": stripes_material(),
    }


def brick_material():
    """Firebrick lining, glowing with the furnace's heat."""
    mt = bpy.data.materials.new("Firebrick")
    mt.use_nodes = True
    nt = mt.node_tree
    b = nt.nodes["Principled BSDF"]
    br = _n(nt, "ShaderNodeTexBrick", Scale=6.0)
    br.inputs["Color1"].default_value = (0.55, 0.32, 0.2, 1)
    br.inputs["Color2"].default_value = (0.45, 0.25, 0.15, 1)
    br.inputs["Mortar"].default_value = (0.25, 0.18, 0.12, 1)
    nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.9
    b.inputs["Emission Color"].default_value = (1.0, 0.36, 0.08, 1)
    glow = _value(nt, "Glow", 0.3)
    nt.links.new(_math(nt, "MULTIPLY", glow, br.outputs["Fac"]), b.inputs["Emission Strength"])
    return mt


def stripes_material():
    """A board of straight black and white stripes: what the warp bends, seen through the glass."""
    mt = bpy.data.materials.new("Stripe board")
    mt.use_nodes = True
    nt = mt.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    s = _math(nt, "GREATER_THAN", _math(nt, "FRACT", _math(nt, "MULTIPLY", sep.outputs[2], 28.0)), 0.5)
    t = _math(nt, "GREATER_THAN", _math(nt, "FRACT", _math(nt, "MULTIPLY", sep.outputs[0], 7.0)), 0.93)
    v = _math(nt, "MAXIMUM", s, t)
    c = _math(nt, "ADD", 0.03, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, v), 0.8))
    cc = nt.nodes.new("ShaderNodeCombineColor")
    for i in range(3):
        nt.links.new(c, cc.inputs[i])
    nt.links.new(cc.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.7
    return mt


def node(mt, name):
    return mt.node_tree.nodes[name].outputs[0]


# ---------------------------------------------------------------- meshes

def empty(name, parent=None, mb=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(o)
    return R.link(o, parent, mb)


def sheet(name, mat, parent, w_off=0.0, nu=56, nv=38, size=(W, H), curved=True, thick=0.0, ripple=None):
    """A sheet over the glass's outline (u -W/2..W/2, v 0..H) with UVs 0..1, at w_off off the outer surface; with thick > 0 a
    solid (inward). ripple(u, v) -> extra w for the outer surface (the lens set's warp)."""
    w, h = size
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    grid = []
    for j in range(nv + 1):
        row = []
        for i in range(nu + 1):
            u, v = -w / 2 + w * i / nu, h * j / nv
            z = (bow(u) if curved else 0.0) + w_off + (ripple(u, v) if ripple else 0.0)
            row.append(bm.verts.new((u, v, z)))
        grid.append(row)
    for j in range(nv):
        for i in range(nu):
            f = bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
            for lp, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                lp[uvl].uv = (a / nu, b / nv)
    o = R.link(R.mesh_from(name, bm), parent, mat=mat)
    o.data.shade_smooth()
    if thick > 0:
        s = o.modifiers.new("Solid", "SOLIDIFY")
        s.thickness, s.offset = thick, -1.0
    return o


def ring_curve(name, inset, w_off, r, mat, parent, flat=1.0):
    """A closed tube following the glass's outline inset from its edge (the bead, the moulding)."""
    pts = []
    n = 24
    edges = ([(-W / 2 + inset + (W - 2 * inset) * i / n, inset) for i in range(n)] +
             [(W / 2 - inset, inset + (H - 2 * inset) * i / n) for i in range(n)] +
             [(W / 2 - inset - (W - 2 * inset) * i / n, H - inset) for i in range(n)] +
             [(-W / 2 + inset, H - inset - (H - 2 * inset) * i / n) for i in range(n)])
    for u, v in edges:
        pts.append((u, v, bow(u) + w_off))
    o = R.curve(name, pts, r, mat, parent, closed=True)
    o.scale = (1.0, 1.0, 1.0)
    if flat != 1.0:
        o.data.bevel_mode = "ROUND"
    return o


def _cone(name, r_tip, r_base, length, mat, parent, cut=0.0):
    """A nozzle's cone: tip at the local origin, opening up along +Z."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=r_tip, radius2=r_base, depth=length)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0.0, 0.0, length / 2))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    o.data.materials.append(mat)
    for f in o.data.polygons:
        f.use_smooth = True
    bpy.context.scene.collection.objects.link(o)
    o.parent = parent
    return o


def _shaft(name, p0, p1, r0, r1, mat, parent):
    """A light shaft: a cone from p0 (narrow, where it lands) to p1 (wide, toward the sun)."""
    d = p1 - p0
    o = _cone(name, r0, r1, d.length, mat, parent)
    o.matrix_basis = Matrix.Translation(p0) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    o.visible_shadow = False
    return o


def uvray_material():
    mt = bpy.data.materials.new("UV ray")
    mt.use_nodes = True
    nt = mt.node_tree
    for n in list(nt.nodes):
        if n.name != "Material Output":
            nt.nodes.remove(n)
    out = nt.nodes["Material Output"]
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.62, 0.32, 1.0, 1.0)
    em.inputs["Strength"].default_value = 1.6
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    add = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(tr.outputs[0], add.inputs[0])
    nt.links.new(em.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs["Surface"])
    return mt


def wind(M) -> dict:
    root = empty("Wind set", None, glass_frame())
    lift = empty("Glass lift", root)
    glass = sheet("Windshield", M["glass"], lift, 0.0, thick=0.0052)
    frit = sheet("Frit", M["frit"], lift, -0.0023)                      # between the plies: seen from outside through the outer ply
    mould = ring_curve("Moulding", 0.002, -0.002, 0.0045, M["rubber"], lift)
    bead = ring_curve("Urethane bead", BEAD_IN, -0.0052 - 0.0055, 0.0058, M["urethane"], root)
    # the body: the pinch-weld flange under the glass edge, then the painted roof, pillars and cowl around it
    flange = []
    for nm, (u0, u1, v0, v1) in {"bottom": (-W / 2 - 0.02, W / 2 + 0.02, -0.02, 0.06), "top": (-W / 2 - 0.02, W / 2 + 0.02, H - 0.06, H + 0.02),
                                 "left": (-W / 2 - 0.02, -W / 2 + 0.06, -0.02, H + 0.02), "right": (W / 2 - 0.06, W / 2 + 0.02, -0.02, H + 0.02)}.items():
        o = sheet(f"Flange {nm}", M["paint"], root, -0.0052 - 0.0115, nu=24, nv=4, size=(u1 - u0, v1 - v0), curved=False)
        o.data.transform(Matrix.Translation(((u0 + u1) / 2, v0, 0.0)))
        for v in o.data.vertices:
            v.co.z += bow(v.co.x)
        flange.append(o)
    body = []
    for nm, (u0, u1, v0, v1, tilt) in {"cowl": (-W / 2 - 0.25, W / 2 + 0.25, -0.42, 0.012, 0.0), "roof": (-W / 2 - 0.25, W / 2 + 0.25, H - 0.012, H + 0.9, 0.0),
                                       "pillar L": (-W / 2 - 0.25, -W / 2 + 0.012, 0.0, H, 0.0), "pillar R": (W / 2 - 0.012, W / 2 + 0.25, 0.0, H, 0.0)}.items():
        o = sheet(f"Body {nm}", M["paint"], root, -0.003, nu=40, nv=20, size=(u1 - u0, v1 - v0), curved=False, thick=0.002)
        o.data.transform(Matrix.Translation(((u0 + u1) / 2, v0, 0.0)))
        for v in o.data.vertices:
            uu = max(-W / 2, min(W / 2, v.co.x))
            v.co.z += bow(uu) - 0.012 * max(0.0, abs(v.co.x) - W / 2) / 0.25
            if nm == "cowl":                                              # the cowl bends down toward the bonnet
                v.co.z -= 0.35 * max(0.0, -v.co.y - 0.06) ** 1.3
            if nm == "roof":
                v.co.z -= 0.25 * max(0.0, v.co.y - H - 0.05) ** 1.6
        body.append(o)
    # inside: the dash below the glass, the headliner above, the mirror and the two sun visors (z < 0 is inside)
    dash = R.rbox("Dash top", (-0.85, -0.06, 0.62), (0.85, 0.75, 0.93), M["dash"], None, r=0.03)
    # the cabin in world space (horizontal): the headliner running back from the glass's top edge, the sun visors hinged under it
    # and folded down against the glass, the mirror on its stem from the glass; a dark cabin and seats below; the bonnet and the
    # body's sides outside
    top = on_glass(0.0, H, -0.02)
    head = R.rbox("Headliner", (-0.85, top.y - 0.02, top.z - 0.012), (0.85, top.y + 1.4, top.z + 0.0), M["headliner"], None, r=0.0)
    visors = []
    for k, x in enumerate((-0.4, 0.4)):
        hinge = on_glass(x, H - 0.02, -0.07)
        v = R.rbox(f"Sun visor {k}", (-0.19, -0.2, -0.012), (0.19, 0.0, 0.012), M["visor"], None, r=0.012, subsurf=1)
        v.matrix_basis = Matrix.Translation(hinge) @ Matrix.Rotation(RAKE, 4, "X")
        v["down"] = [list(r) for r in v.matrix_basis]
        up = Matrix.Translation((x, top.y + 0.02, top.z - 0.035)) @ Matrix.Rotation(math.pi, 4, "X")
        v["up"] = [list(r) for r in up]
        visors.append(v)
    mount = R.rbox("Mirror mount", (-0.03, H - 0.12, -0.03), (0.03, H - 0.04, -0.004), M["plastic"], root, r=0.008)
    stem = R.rbox("Mirror stem", (-0.012, H - 0.13, -0.1), (0.012, H - 0.1, -0.02), M["plastic"], root, r=0.006)
    mhouse = R.rbox("Mirror housing", (-0.13, H - 0.2, -0.16), (0.13, H - 0.13, -0.095), M["plastic"], root, r=0.02)
    mglass = R.rbox("Mirror glass", (-0.12, H - 0.195, -0.162), (0.12, H - 0.135, -0.158), M["mirror"], root, r=0.004)
    cabin = [R.rbox("Cabin floor", (-0.85, -0.2, 0.25), (0.85, 2.2, 0.32), M["dash"], None, r=0.0),
             R.rbox("Cabin back", (-0.85, 2.1, 0.25), (0.85, 2.2, top.z), M["dash"], None, r=0.0)]
    for k, x in enumerate((-0.38, 0.38)):
        cabin.append(R.rbox(f"Seat base {k}", (x - 0.25, 1.0, 0.32), (x + 0.25, 1.55, 0.6), M["visor"], None, r=0.04, subsurf=1))
        cabin.append(R.rbox(f"Seat back {k}", (x - 0.24, 1.5, 0.6), (x + 0.24, 1.65, 1.25), M["visor"], None, r=0.04, subsurf=1))
    bonnet = sheet("Bonnet", M["paint"], None, 0.0, nu=30, nv=20, size=(1.9, 1.6), curved=False, thick=0.003)
    for v in bonnet.data.vertices:
        y = v.co.y
        v.co = Vector((v.co.x, -0.42 - y, 0.95 - 0.06 * (y / 1.6) ** 1.5 - 0.06 * (v.co.x / 0.95) ** 2))
    sides = [R.rbox(f"Body side {sx}", (sx * 0.95 - 0.03, -2.0, 0.35), (sx * 0.95 + 0.03, 2.4, 0.98), M["paint"], None, r=0.02) for sx in (-1, 1)]
    body += [bonnet] + sides
    # the bead is laid by a nozzle: the curve grows along its points ("bead" 0..1), the nozzle riding its end
    pts = [tuple(p.co[:3]) for p in bead.data.splines[0].points]
    laid = R.curve("Urethane bead laid", pts + [pts[0]], 0.0075, M["urethane"], root, closed=False)
    laid.data.splines[0].order_u = 2                                     # straight segments, so a fraction of the points is a fraction of the path
    laid.data.bevel_factor_mapping_end = "SPLINE"
    laid["pts"] = [list(p) for p in pts + [pts[0]]]
    nozzle = empty("Nozzle", root)
    tip = _cone("Nozzle tip", 0.003, 0.011, 0.07, M["plastic"], nozzle, 0.006)
    cart = R.rbox("Nozzle cartridge", (-0.028, -0.028, 0.075), (0.028, 0.028, 0.32), M["cartridge"], nozzle, r=0.012, subsurf=1)
    gun = R.rbox("Nozzle gun", (-0.012, -0.05, 0.2), (0.012, 0.0, 0.34), M["steel"], nozzle, r=0.004)
    nozzle_parts = [tip, cart, gun]
    # the sun's UV rays: glowing shafts coming down onto the bead along the bottom-left edge
    sun_dir = Vector((-0.25, 0.45, 1.0)).normalized()
    beams = []
    for k, u in enumerate((-0.66, -0.6, -0.54, -0.48, -0.42)):
        p0 = Vector((u, BEAD_IN, bow(u) - 0.004))
        beams.append(_shaft(f"UV ray {k}", p0, p0 + 1.1 * sun_dir, 0.006, 0.05, M["uvray"], root))
    bpy.ops.object.light_add(type="SPOT", location=(0, 0, 0))
    uv_lamp = bpy.context.object
    uv_lamp.name = "UV lamp"
    uv_lamp.parent = root
    uv_lamp.location = Vector((-0.54, BEAD_IN, 0.0)) + 0.6 * sun_dir
    uv_lamp.rotation_euler = (-sun_dir).to_track_quat("-Z", "Y").to_euler()
    uv_lamp.data.energy, uv_lamp.data.color, uv_lamp.data.spot_size = 0.0, (0.62, 0.38, 1.0), math.radians(30)
    uv_lamp.data.shadow_soft_size = 0.02
    uv_lamp.visible_camera = uv_lamp.visible_glossy = uv_lamp.visible_transmission = False
    return {"root": root, "lift": lift, "glass": [glass], "frit": [frit], "mould": [mould], "bead": [bead], "flange": flange,
            "laid": laid, "nozzle": nozzle, "nozzle_parts": nozzle_parts, "beams": beams, "uv_lamp": uv_lamp,
            "body": body, "inside": [dash, head, mount, stem, mhouse, mglass] + visors + cabin, "mirror": [mount, stem, mhouse, mglass],
            "visors": visors}


def oven(M) -> dict:
    root = empty("Oven set", None, Matrix.Translation(OVEN_ORIGIN))
    walls = []
    for nm, lo, hi in (("floor", (-2.5, -2.5, -0.1), (2.5, 2.5, 0.0)), ("back", (-2.5, 1.6, 0.0), (2.5, 1.8, 2.4)),
                       ("left", (-2.4, -2.5, 0.0), (-2.2, 2.5, 2.4)), ("right", (2.2, -2.5, 0.0), (2.4, 2.5, 2.4)),
                       ("roof", (-2.5, -2.5, 2.4), (2.5, 2.5, 2.6))):
        walls.append(R.rbox(f"Furnace {nm}", lo, hi, M["brick"], root, r=0.0))
    ring = []
    for k, (lo, hi) in enumerate((((-0.74, -0.52, 0.5), (0.74, -0.47, 0.56)), ((-0.74, 0.47, 0.5), (0.74, 0.52, 0.56)),
                                  ((-0.74, -0.52, 0.5), (-0.69, 0.52, 0.56)), ((0.69, -0.52, 0.5), (0.74, 0.52, 0.56)))):
        ring.append(R.rbox(f"Bending ring {k}", lo, hi, M["steel"], root, r=0.004))
    for k, (x, y) in enumerate(((-0.7, -0.5), (0.7, -0.5), (-0.7, 0.5), (0.7, 0.5))):
        ring.append(R.rbox(f"Ring leg {k}", (x - 0.025, y - 0.025, 0.0), (x + 0.025, y + 0.025, 0.5), M["steel"], root, r=0.004))
    holder = empty("Oven sheet", root, Matrix.Translation((0.0, -H / 2, 0.565)))
    glass = sheet("Oven glass", M["glass"], holder, 0.0, nu=40, nv=26, curved=False, thick=0.0052)
    frit = sheet("Oven frit", M["frit"], holder, -0.0023, nu=40, nv=26, curved=False)
    # the printing squeegee: a rubber blade across the sheet on an aluminium bar, sweeping the black enamel on ("Paint")
    table = R.rbox("Print table", (-0.85, -0.6, 0.47), (0.85, 0.6, 0.556), M["table"], root, r=0.004)
    squeegee = empty("Squeegee", holder)
    blade = R.rbox("Squeegee blade", (-0.006, -0.05, 0.0), (0.006, H + 0.05, 0.035), M["rubber"], squeegee, r=0.003)
    bar = R.rbox("Squeegee bar", (-0.025, -0.07, 0.035), (0.025, H + 0.07, 0.07), M["steel"], squeegee, r=0.006)
    grips = [R.rbox(f"Squeegee grip {k}", (-0.018, y - 0.04, 0.07), (0.018, y + 0.04, 0.16), M["plastic"], squeegee, r=0.01)
             for k, y in enumerate((0.2, H - 0.2))]
    return {"root": root, "walls": walls, "ring": ring, "holder": holder, "glass": [glass], "frit": [frit], "squeegee": squeegee,
            "squeegee_parts": [blade, bar] + grips, "table": [table]}


def lens(M) -> dict:
    """The warp: a pane (its frit band at the bottom) 0.55 m in front of a striped board; "Lens ripple" is a copy of the pane whose
    outer surface ripples along the hard band edge (the burn line)."""
    root = empty("Lens set", None, Matrix.Translation(LENS_ORIGIN) @ Matrix.Rotation(math.radians(90), 4, "X"))
    pane = sheet("Lens pane", M["glass"], root, 0.0, nu=80, nv=40, curved=False, thick=0.0052)

    def ripple(u, v):
        k = math.exp(-((v - BAND - 0.025) / 0.035) ** 2)
        return 0.009 * math.sin(u * 2 * math.pi / 0.06) * k + 0.003 * k

    warped = sheet("Lens pane warped", M["glass"], root, 0.0, nu=280, nv=120, curved=False, thick=0.0052, ripple=ripple)
    frit = sheet("Lens frit", M["frit"], root, -0.0023, nu=40, nv=20, curved=False)
    board = R.rbox("Stripe board", (-1.2, -0.3, -0.62), (1.2, 1.2, -0.6), M["stripes"], root, r=0.0)
    return {"root": root, "pane": [pane], "warped": [warped], "frit": [frit], "board": [board]}


def lamps() -> dict:
    out = {}
    for name, loc, size in (("oven_key", OVEN_ORIGIN + Vector((0.0, -1.6, 2.0)), 1.5), ("lens_key", LENS_ORIGIN + Vector((0.0, 1.2, 1.0)), 1.2),
                            ("cabin_fill", WIND_ORIGIN + Vector((0.0, 0.9, 0.1)), 0.8)):
        bpy.ops.object.light_add(type="AREA", location=loc)
        lo = bpy.context.object
        lo.name = f"Lamp {name}"
        lo.data.size = size
        lo.data.energy = 0.0
        lo.visible_camera = lo.visible_glossy = lo.visible_transmission = False
        out[name] = lo
    out["oven_key"].rotation_euler = (math.radians(50), 0, 0)
    out["lens_key"].rotation_euler = (math.radians(-60), 0, 0)
    return out


def build() -> dict:
    M = materials()
    return {"M": M, "wind": wind(M), "oven": oven(M), "lens": lens(M), "lamps": lamps()}
