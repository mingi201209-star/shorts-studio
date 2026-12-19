"""EP.70 scene (Blender, Cycles CPU): why your hood has two latches.

- The car: the pinned CC0 sedan in deep blue (EP.66's dressing: its windshield clear for the driver's view, the dash, the frit band).
  Its hood is cut out of the body along the panel lines with a 3.5 mm panel gap (latch_geom.PANEL_GAP: it never touches the body)
  and hung on a hinge under its back edge; under the skin an inner panel with lightening holes and a black insulation pad, EP.61's
  engine bay under it (the radiator, the engine, the hoses, the battery...). On the radiator support's front face the latch's two
  plates; under the hood's front edge the striker (the steel loop), which rises with the hood.
- The road: EP.62's interstate through farmland at golden hour (wheel_world), the car on its right lane at highway speed.
- The studio (far off, over a dark card): the latch at full size, cut away (the front plate kept only where the hook's pin stands):
  the back plate with its throat, the fork on its pin, the pawl and its cable, the secondary catch (the hook, its pin and the lever
  tab), the striker under a piece of the hood, the radiator support behind. Beside it, the hood release by the driver's knee: a
  pull handle on a kick panel.

Parts ("part" on each mesh; render_latch_film.clip_check): car, glass, car_in, car_wheel, hood, striker, plate, the bay's (radiator,
cap, hose, engine, shroud, support, reservoir, battery, airbox, apron, firewall, splash, lampback); in the studio plate, fork, pawl,
cable, hook, striker, hoodpiece, support, kick, handle; "graphic" for the card and the air's streaks. No text anywhere."""
from __future__ import annotations

import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from benchmarks.brake_vanes import vane_set as VS
from benchmarks.doorhandle import door_real as R
from benchmarks.fuel_breakaway import fuel_set as FS
from benchmarks.hood_latch import latch_geom as L
from benchmarks.mud_flaps import flap_set as FSET
from benchmarks.radiator_cap import cap_geom as CG
from benchmarks.radiator_cap import cap_set as CS

STUDIO = Vector((0.0, -3000.0, 40.0))           # the latch's frame in the studio (beyond the road's far end: nothing else near)
HANDLE_AT = STUDIO + Vector((0.9, 0.0, 0.0))     # the release handle's hinge
rb, cyl, adopt = FS.rb, FS.cyl, FS.adopt


# ---------------------------------------------------------------- materials

def _value(mt, name, v=0.0):
    n = mt.node_tree.nodes.new("ShaderNodeValue")
    n.name = n.label = name
    n.outputs[0].default_value = v
    return n


def glowing(mt, colour=(1.0, 0.42, 0.06), gain=7.0):
    """An orange glow the renderer turns up (Value node "Glow", 0..1) to point at the part a line names."""
    b = R.bsdf(mt)
    g = _value(mt, "Glow")
    m = mt.node_tree.nodes.new("ShaderNodeMath")
    m.operation = "MULTIPLY"
    m.inputs[1].default_value = gain
    mt.node_tree.links.new(g.outputs[0], m.inputs[0])
    b.inputs["Emission Color"].default_value = (*colour, 1)
    mt.node_tree.links.new(m.outputs[0], b.inputs["Emission Strength"])
    return mt


def rusting(mt):
    """Rust that grows over the part (Value node "Rust", 0..1): orange-brown, rough, flaky (a noise mask that spreads from its
    blotches), and white salt crust in the hollows."""
    nt = mt.node_tree
    b = R.bsdf(mt)
    base = tuple(b.inputs["Base Color"].default_value)
    r0 = b.inputs["Roughness"].default_value
    amt = _value(mt, "Rust")
    co = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 220.0
    nz.inputs["Detail"].default_value = 3.0
    nz.inputs["Roughness"].default_value = 0.65
    nt.links.new(co.outputs["Object"], nz.inputs["Vector"])
    lo = nt.nodes.new("ShaderNodeMath")                            # the mask's threshold falls as the rust grows: 0.75 -> 0.25
    lo.operation = "MULTIPLY_ADD"
    nt.links.new(amt.outputs[0], lo.inputs[0])
    lo.inputs[1].default_value, lo.inputs[2].default_value = -0.5, 0.75
    hi = nt.nodes.new("ShaderNodeMath")
    hi.operation = "ADD"
    nt.links.new(lo.outputs[0], hi.inputs[0])
    hi.inputs[1].default_value = 0.08
    mr = nt.nodes.new("ShaderNodeMapRange")
    nt.links.new(nz.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(lo.outputs[0], mr.inputs["From Min"])
    nt.links.new(hi.outputs[0], mr.inputs["From Max"])
    mask = nt.nodes.new("ShaderNodeMath")
    mask.operation = "MULTIPLY"
    nt.links.new(mr.outputs["Result"], mask.inputs[0])
    nt.links.new(amt.outputs[0], mask.inputs[1])
    rust_c = nt.nodes.new("ShaderNodeMix")
    rust_c.data_type = "RGBA"
    nz2 = nt.nodes.new("ShaderNodeTexNoise")
    nz2.inputs["Scale"].default_value = 900.0
    nt.links.new(co.outputs["Object"], nz2.inputs["Vector"])
    nt.links.new(nz2.outputs["Fac"], rust_c.inputs["Factor"])
    rust_c.inputs["A"].default_value = (0.20, 0.065, 0.018, 1)
    rust_c.inputs["B"].default_value = (0.42, 0.16, 0.04, 1)
    col = nt.nodes.new("ShaderNodeMix")
    col.data_type = "RGBA"
    nt.links.new(mask.outputs[0], col.inputs["Factor"])
    col.inputs["A"].default_value = base
    nt.links.new(rust_c.outputs["Result"], col.inputs["B"])
    nt.links.new(col.outputs["Result"], b.inputs["Base Color"])
    rr = nt.nodes.new("ShaderNodeMapRange")
    nt.links.new(mask.outputs[0], rr.inputs["Value"])
    rr.inputs["To Min"].default_value, rr.inputs["To Max"].default_value = r0, 0.9
    nt.links.new(rr.outputs["Result"], b.inputs["Roughness"])
    mm = nt.nodes.new("ShaderNodeMapRange")
    nt.links.new(mask.outputs[0], mm.inputs["Value"])
    mm.inputs["To Min"].default_value, mm.inputs["To Max"].default_value = b.inputs["Metallic"].default_value, 0.0
    nt.links.new(mm.outputs["Result"], b.inputs["Metallic"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Distance"].default_value = 0.0004
    nt.links.new(mask.outputs[0], bp.inputs["Strength"])
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return mt


def materials(C) -> dict:
    M = {}
    paint = bpy.data.materials["blue"]
    M["paint"] = paint
    M["bay_paint"] = R.pbr("Bay paint", (0.006, 0.017, 0.060), 0.36, 0.25, coat_weight=0.5, coat_roughness=0.2)
    R.micro(M["bay_paint"], scale=900.0, bump=0.03, rough_var=0.25, smudge=0.55)
    M["insulation"] = R.pbr("Hood insulation", (0.028, 0.028, 0.03), 0.95, 0.0)
    R.micro(M["insulation"], scale=1200.0, bump=0.6, rough_var=0.05, smudge=0.2)
    # EP.61's engine bay
    M["black"] = R.pbr("Black plastic", (0.017, 0.017, 0.018), 0.55, 0.0)
    R.micro(M["black"], scale=2600.0, bump=0.25, rough_var=0.15, smudge=0.35)
    M["cover"] = R.pbr("Engine cover", (0.022, 0.022, 0.024), 0.42, 0.0, coat_weight=0.2, coat_roughness=0.3)
    M["nylon"] = R.pbr("Radiator tank nylon", (0.021, 0.021, 0.022), 0.36, 0.0)
    M["fins"] = CS._fins(R.pbr("Radiator core", (0.36, 0.36, 0.37), 0.42, 1.0))
    M["alu"] = R.pbr("Cast aluminium", (0.42, 0.42, 0.43), 0.5, 1.0)
    R.micro(M["alu"], scale=1800.0, bump=0.3, rough_var=0.3, smudge=0.6)
    M["block"] = VS.cast_iron("Engine block", (0.16, 0.16, 0.165), rust=0.05)
    M["zinc"] = R.pbr("Zinc plated steel", (0.62, 0.62, 0.64), 0.27, 1.0)
    R.micro(M["zinc"], scale=1600.0, bump=0.02, rough_var=0.3, smudge=0.3)
    M["steel_black"] = VS.painted_casting("Black painted steel", (0.02, 0.02, 0.022), 0.45, 0.3)
    M["rubber"] = R.pbr("Hose rubber", (0.014, 0.014, 0.015), 0.58, 0.0, sheen_weight=0.2)
    M["res"] = R.pbr("Reservoir plastic", (0.82, 0.80, 0.74), 0.35, 0.0, Transmission_Weight=0.55, Subsurface_Weight=0.25)
    M["coolant"] = CS._liquid("Coolant", (0.18, 0.85, 0.22))
    M["red"] = R.pbr("Red terminal cover", (0.42, 0.012, 0.012), 0.4, 0.0)
    M["yellow"] = R.pbr("Yellow plastic", (0.75, 0.48, 0.02), 0.4, 0.0)
    M["shield"] = R.pbr("Heat shield", (0.66, 0.66, 0.68), 0.33, 1.0)
    # the latch
    M["plate"] = R.pbr("Latch plate zinc", (0.44, 0.45, 0.43), 0.40, 1.0)
    R.micro(M["plate"], scale=2200.0, bump=0.08, rough_var=0.3, smudge=0.5)
    M["fork"] = glowing(R.pbr("Fork steel", (0.66, 0.62, 0.48), 0.30, 1.0))       # yellow zinc
    R.micro(M["fork"], scale=2600.0, bump=0.03, rough_var=0.25, smudge=0.35)
    M["pawl"] = R.pbr("Pawl steel", (0.13, 0.13, 0.14), 0.42, 0.7)
    R.micro(M["pawl"], scale=2600.0, bump=0.05, rough_var=0.25, smudge=0.3)
    M["hook"] = glowing(rusting(R.pbr("Safety hook steel", (0.03, 0.03, 0.033), 0.38, 0.35, coat_weight=0.3, coat_roughness=0.2)))
    M["lever"] = glowing(rusting(R.pbr("Safety lever steel", (0.03, 0.03, 0.033), 0.38, 0.35, coat_weight=0.3, coat_roughness=0.2)))
    M["striker"] = glowing(R.pbr("Striker steel", (0.58, 0.58, 0.60), 0.28, 1.0))
    R.micro(M["striker"], scale=2000.0, bump=0.03, rough_var=0.3, smudge=0.4)
    M["cable"] = R.pbr("Cable sheath", (0.012, 0.012, 0.013), 0.5, 0.0)
    M["wire"] = R.pbr("Cable wire", (0.55, 0.55, 0.56), 0.3, 1.0)
    M["kick"] = R.pbr("Kick panel", (0.035, 0.035, 0.038), 0.7, 0.0)
    R.micro(M["kick"], scale=700.0, bump=0.3, rough_var=0.1, smudge=0.2)
    M["handle"] = glowing(R.pbr("Release handle", (0.02, 0.02, 0.022), 0.45, 0.0))
    M["backdrop"] = R.pbr("Studio backdrop", (0.018, 0.019, 0.021), 0.9, 0.0)
    return M


# ---------------------------------------------------------------- meshes from the 2D profiles

def prism(name, poly, w0, w1, mat, part, parent=None, origin=(0.0, 0.0)):
    """A plate of the (u, v) polygon from w0 to w1, in an object whose origin is the latch frame's point `origin` (object axes: x = u,
    y = w, z = v). Its caps are triangulated (the polygons are concave)."""
    ox, oy = origin
    from mathutils.geometry import tessellate_polygon
    tris = tessellate_polygon([[Vector((u, v, 0.0)) for u, v in poly]])        # (ear clipping that holds for concave outlines)
    bm = bmesh.new()
    lo = [bm.verts.new((u - ox, w0, v - oy)) for u, v in poly]
    hi = [bm.verts.new((u - ox, w1, v - oy)) for u, v in poly]
    for a, b, c_ in tris:
        bm.faces.new((lo[a], lo[b], lo[c_]))
        bm.faces.new((hi[a], hi[b], hi[c_]))
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    if parent is not None:
        o.parent = parent
    o.location = (ox, 0.0, oy)
    o["part"] = part
    return o


def rod(name, a, b, r, mat, part, parent=None, verts=32):
    """A round bar between two points of the latch frame given as (u, w, v) object coordinates."""
    return cyl(name, r, Vector(a), Vector(b), mat, part, verts=verts, bevel=0.2, parent=parent)


def _local(objs, parent):
    for o in objs:
        o.parent = parent


# ---------------------------------------------------------------- the latch

def latch(M, root, studio: bool) -> dict:
    """One latch under `root` (an empty at the latch frame's origin; its axes x = u, y = w, z = v). The studio's is cut away and has
    every moving part; the car's has its two plates only (the rest is hidden behind them at the car's distances)."""
    X = {"root": root}
    plate = L.plate_profile()
    back = prism("Latch back plate", plate, *L.PLATE_BACK_W, M["plate"], "plate", root)
    if studio:
        front = prism("Latch front bracket", [(0.016, -0.004), (0.060, -0.004), (0.060, 0.020), (0.016, 0.020)], *L.PLATE_FRONT_W,
                      M["plate"], "plate", root)
    else:
        front = prism("Latch front plate", plate, *L.PLATE_FRONT_W, M["plate"], "plate", root)
    spacers = []
    for k, (u, v) in enumerate(((0.052, 0.012), (-0.036, 0.012), (-0.036, -0.066), (0.050, -0.066))):
        spacers.append(rod(f"Latch spacer {k}", (u, L.PLATE_BACK_W[1], v), (u, L.PLATE_FRONT_W[0], v), 0.0035, M["plate"], "plate",
                           root))
        if studio and k:
            continue                       # (the cut-away front plate: the spacers' rivet heads only where it stands)
        spacers.append(rod(f"Latch rivet {k}", (u, L.PLATE_FRONT_W[1], v), (u, L.PLATE_FRONT_W[1] + 0.0012, v), 0.0048, M["plate"],
                           "plate", root))
    X["plates"] = [back, front] + spacers
    if not studio:
        return X
    w0, w1 = L.PLATE_BACK_W[1] + 0.0002, L.PLATE_FRONT_W[0] - 0.0002
    fork = prism("Latch fork", L.fork_local(), *L.MID_W, M["fork"], "fork", root)
    fork.location = (L.FORK_C[0], 0.0, L.FORK_C[1])
    fork_pin = rod("Latch fork pin", (0, w0, 0), (0, w1, 0), L.PIN_R, M["plate"], "fork", fork)
    X["fork"] = fork
    X["fork_objs"] = [fork, fork_pin]
    pc = L.PAWL_C
    pawl = prism("Latch pawl", [(u - pc[0], v - pc[1]) for u, v in L.pawl_profile(0.0)], *L.MID_W, M["pawl"], "pawl", root)
    pawl.location = (pc[0], 0.0, pc[1])
    pawl_pin = rod("Latch pawl pin", (0, w0, 0), (0, w1, 0), L.PIN_R, M["plate"], "pawl", pawl)
    X["pawl"] = pawl
    X["pawl_objs"] = [pawl, pawl_pin]
    hc = L.HOOK_C
    hook = prism("Safety hook", L.hook_local(), *L.HOOK_W, M["hook"], "hook", root)
    hook.location = (hc[0], 0.0, hc[1])
    hook_pin = rod("Safety hook pin", (0, L.PLATE_FRONT_W[1] + 0.0002, 0), (0, L.HOOK_W[1] + 0.0015, 0), L.PIN_R, M["plate"], "hook", hook)
    head = rod("Safety hook pin head", (0, L.HOOK_W[1] + 0.0002, 0), (0, L.HOOK_W[1] + 0.0016, 0), 0.0058, M["plate"], "hook", hook)
    lever = prism("Safety hook lever", [(u - hc[0], v - hc[1]) for u, v in L.lever_profile(0.0)], *L.LEVER_W, M["lever"], "hook", hook,
                  origin=(0.0, 0.0))
    lever.location = (0.0, 0.0, 0.0)
    pad = rod("Safety hook lever pad", (0.0045, L.LEVER_W[1] - 0.006, 0.5 * sum(L.LEVER_V)), (0.0045, L.LEVER_W[1], 0.5 * sum(L.LEVER_V)),
              0.0068, M["lever"], "hook", hook)
    X["hook"] = hook
    X["hook_objs"] = [hook, hook_pin, head, lever, pad]
    X["lever_objs"] = [lever, pad]
    # the cable: its sheath fixed under the plates, its wire from the sheath's end up to the pawl's elbow (stretched per frame)
    a0 = Vector((L.FORK_C[0] + L.PAWL_ELBOW_R * math.cos(L._PAWL_AM), 0.5 * sum(L.MID_W), L.FORK_C[1] + L.PAWL_ELBOW_R * math.sin(L._PAWL_AM)))
    X["cable_at"] = a0
    sheath_top = Vector((a0.x, a0.y, -0.092))
    X["sheath_top"] = sheath_top
    sheath = VS.tube("Release cable sheath", [tuple(sheath_top), (a0.x, a0.y, -0.16), (a0.x + 0.03, a0.y - 0.06, -0.24),
                                               (a0.x + 0.05, a0.y - 0.20, -0.30)], 0.0034, [M["cable"]], parent=root, part="cable", sides=16)
    wire = R.cylinder("Release cable wire", 0.0009, 1.0, (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), M["wire"], parent=root, verts=12, bevel=0.0)
    wire["part"] = "cable"
    eye = rod("Release cable eye", (0, -0.0024, 0), (0, 0.0024, 0), 0.0021, M["wire"], "pawl", pawl)
    eye.location = (a0.x - pc[0], a0.y, a0.z - pc[1])
    X["wire"], X["sheath"] = wire, sheath
    X["pawl_objs"].append(eye)
    # the radiator support behind (its front face 0.3 mm behind the back plate)
    sup = R.rbox("Studio radiator support", (-0.14, -0.070, -0.10), (0.14, L.PLATE_BACK_W[0] - 0.0003, -0.045), M["steel_black"], parent=root,
                 r=0.004)
    sup["part"] = "support"
    X["support"] = [sup]
    return X


def striker(M, parent, studio: bool, at=(0.0, 0.0, 0.0)) -> list:
    """The hood's steel loop: the bar across the slot (along w), its two legs up to a bracket under the hood. Built about the bar's
    shut centre (`at`, in the parent's axes)."""
    ax, ay, az = at
    wa, wb = L.BAR_W if studio else L.BAR_W_CAR
    lh = L.LEG_H if studio else L.LEG_H_CAR
    r = L.BAR_R
    o = []
    o.append(rod("Striker bar", (ax, ay + wa, az), (ax, ay + wb, az), r, M["striker"], "striker", parent))
    for k, w in enumerate((wa, wb)):
        o.append(rod(f"Striker leg {k}", (ax, ay + w, az), (ax, ay + w, az + lh), r, M["striker"], "striker", parent))
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=r)
        me = bpy.data.meshes.new(f"Striker bend {k}")
        bm.to_mesh(me)
        bm.free()
        me.materials.append(M["striker"])
        for p in me.polygons:
            p.use_smooth = True
        s = bpy.data.objects.new(f"Striker bend {k}", me)
        bpy.context.collection.objects.link(s)
        s.parent = parent
        s.location = (ax, ay + w, az)
        s["part"] = "striker"
        o.append(s)
    fm = 0.009 if studio else 0.003                      # (the car's stops short of the body's flange at the nose)
    br = R.rbox("Striker bracket", (ax - 0.018, ay + wa - 0.009, az + lh), (ax + 0.018, ay + wb + fm, az + lh + 0.0028), M["striker"],
                parent=parent, r=0.0008)
    br["part"] = "striker"
    o.append(br)
    return o


def studio_hood(M, parent) -> list:
    """The piece of the hood over the studio's striker: the skin (paint) on its inner panel, cut off square (a section)."""
    lh = L.LEG_H + 0.0028
    z0 = lh + 0.0003                                     # (the parent stands at the bar's centre)
    inner = R.rbox("Studio hood inner panel", (-0.11, -0.085, z0), (0.11, 0.070, z0 + 0.0012), M["bay_paint"], parent=parent, r=0.0003)
    skin = R.rbox("Studio hood skin", (-0.11, -0.085, z0 + 0.0122), (0.11, 0.075, z0 + 0.0132), M["paint"], parent=parent, r=0.0003)
    hem = R.rbox("Studio hood hem", (-0.11, 0.0735, z0 + 0.0013), (0.11, 0.075, z0 + 0.0121), M["paint"], parent=parent, r=0.0002)
    for o in (inner, skin, hem):
        o["part"] = "hoodpiece"
    return [inner, skin, hem]


def release_handle(M) -> dict:
    """The hood release by the driver's knee: a black pull handle hinged along its top edge on the kick panel, its cable into the
    panel behind it."""
    root = VS.empty("Release handle studio")
    root.location = HANDLE_AT
    kick = R.rbox("Kick panel", (-0.16, -0.012, -0.16), (0.16, 0.0, 0.10), M["kick"], parent=root, r=0.004)
    kick["part"] = "kick"
    recess = R.rbox("Kick panel recess", (-0.058, 0.0, -0.062), (0.058, 0.004, 0.012), M["kick"], parent=root, r=0.003)
    recess["part"] = "kick"
    hinge = VS.empty("Release handle hinge", parent=root)
    hinge.location = (0.0, 0.0108, 0.0)
    grip = R.rbox("Release handle grip", (-0.050, -0.0058, -0.052), (0.050, 0.0058, 0.0), M["handle"], parent=hinge, r=0.004)
    lip = R.rbox("Release handle lip", (-0.050, 0.0058, -0.052), (0.050, 0.016, -0.043), M["handle"], parent=hinge, r=0.0035)
    for o in (grip, lip):
        o["part"] = "handle"
    return {"root": root, "hinge": hinge, "objs": [kick, recess, grip, lip], "handle": [grip, lip]}


# ---------------------------------------------------------------- the car's hood (cap_set's, with a panel gap)

def _cut_hood(ob):
    """Split the body along the hood's panel lines and the gap's inner lines; return the hood's faces (world) and delete the gap's
    strip from the body; the body's new edges fold down into flanges."""
    X0, Y0, Y1, gp = L.HOOD_X, L.HOOD_Y0, L.HOOD_Y1, L.PANEL_GAP
    mw = ob.matrix_world.copy()
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.transform(mw)
    for co, no in (((X0, 0, 0), (1, 0, 0)), ((-X0, 0, 0), (1, 0, 0)), ((0, Y0, 0), (0, 1, 0)), ((0, Y1, 0), (0, 1, 0)),
                   ((X0 - gp, 0, 0), (1, 0, 0)), ((-X0 + gp, 0, 0), (1, 0, 0)), ((0, Y0 + gp, 0), (0, 1, 0)), ((0, Y1 - gp, 0), (0, 1, 0))):
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, dist=1e-6)

    def zone(f, x0, y0, y1):
        c = f.calc_center_median()
        return abs(c.x) < x0 and y0 < c.y < y1 and c.z > 0.66 and f.normal.z > 0.25
    hood = [f for f in bm.faces if zone(f, X0 - gp, Y0 + gp, Y1 - gp)]
    gap = [f for f in bm.faces if zone(f, X0, Y0, Y1) and f not in set(hood)]
    V, F, FM, vmap = [], [], [], {}
    for f in hood:
        idx = []
        for v in f.verts:
            if v.index not in vmap:
                vmap[v.index] = len(V)
                V.append(tuple(v.co))
            idx.append(vmap[v.index])
        F.append(tuple(idx))
        FM.append(f.material_index)
    bmesh.ops.delete(bm, geom=hood + gap, context="FACES")
    rim = [e for e in bm.edges if len(e.link_faces) == 1 and all(abs(v.co.x) <= X0 + 1e-4 and Y0 - 1e-4 <= v.co.y <= Y1 + 1e-4
                                                                    and v.co.z > 0.66 for v in e.verts)]
    ext = bmesh.ops.extrude_edge_only(bm, edges=rim)
    for v in [v for v in ext["geom"] if isinstance(v, bmesh.types.BMVert)]:
        v.co.z -= 0.028
    bm.transform(mw.inverted())
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()
    return V, F, FM


def hood(C, M) -> dict:
    ob = bpy.data.objects["Coachwork lower body"]
    V, F, FM = _cut_hood(ob)
    if len(F) < 8:
        raise ValueError(f"the hood cut found only {len(F)} faces")
    skin = VS.mesh_obj("Hood skin", V, F, list(ob.data.materials), FM, smooth=True, part="hood")
    bm = bmesh.new()
    bm.from_mesh(skin.data)
    back = L.HOOD_Y0 + L.PANEL_GAP + 0.002
    rim = [e for e in bm.edges if len(e.link_faces) == 1 and not all(v.co.y < back for v in e.verts)]
    ext = bmesh.ops.extrude_edge_only(bm, edges=rim)
    for v in [v for v in ext["geom"] if isinstance(v, bmesh.types.BMVert)]:
        v.co.z -= 0.012                                          # the hemmed edge (not at the back: it turns about the hinge there)
    bm.to_mesh(skin.data)
    bm.free()
    skin.data.update()
    hinge = VS.empty("Hood hinge")
    hinge.location = L.HINGE
    bpy.context.view_layer.update()
    parts = [skin]
    x0, x1, y0, y1 = -0.60, 0.60, 0.955, 1.775            # (inside the fender aprons)
    holes = [(-0.47, -0.17, 1.03, 1.26), (0.17, 0.47, 1.03, 1.26), (-0.47, -0.17, 1.42, 1.66), (0.17, 0.47, 1.42, 1.66)]
    xs = sorted({x0, x1} | {h[0] for h in holes} | {h[1] for h in holes})
    ys = sorted({y0, y1} | {h[2] for h in holes} | {h[3] for h in holes})
    VV, FF = [], []
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            cx, cy = 0.5 * (xs[i] + xs[i + 1]), 0.5 * (ys[j] + ys[j + 1])
            if any(h[0] < cx < h[1] and h[2] < cy < h[3] for h in holes):
                continue
            b = len(VV)
            for (px, py) in ((xs[i], ys[j]), (xs[i + 1], ys[j]), (xs[i + 1], ys[j + 1]), (xs[i], ys[j + 1])):
                VV.append((px, py, CG.hood_skin_z(py) - 0.030))
            FF.append((b, b + 1, b + 2, b + 3))
    inner = VS.mesh_obj("Hood inner panel", VV, FF, [M["bay_paint"]], smooth=False, part="hood")
    bm = bmesh.new()
    bm.from_mesh(inner.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bm.to_mesh(inner.data)
    bm.free()
    sol = inner.modifiers.new("Sheet", "SOLIDIFY")
    sol.thickness, sol.offset = 0.0015, 0.0
    parts.append(inner)
    pad = rb("Hood insulation pad", (-0.50, 1.00, 0.0), (0.50, 1.70, 0.012), M["insulation"], "hood", r=0.004)
    for v in pad.data.vertices:
        v.co.z = CG.hood_skin_z(v.co.y) - 0.026 + (0.012 if v.co.z > 0.006 else 0.0)
    parts.append(pad)
    # the striker under the front edge (shut: its bar in the latch's throat)
    lc = L.LATCH_CAR
    st = striker(M, None, False, at=(lc[0], lc[1], lc[2] + L.BAR_V0))
    parts += st
    adopt(parts, hinge)
    return {"hinge": hinge, "objs": parts, "skin": skin, "striker": st}


LEDGE_END = 1.735                                        # (cap_set's ledges end here; ours 6 cm sooner)


def bay(M) -> dict:
    B = CS.bay(M)
    gone = {"Hood latch", "Hood latch striker plate"}
    for o in [o for o in B["support"] if o.name in gone]:
        B["support"].remove(o)
        bpy.data.objects.remove(o, do_unlink=True)
    for o in B["apron"]:                                 # the fender ledges stop short of the hood's side edges where they dip at the nose
        if o.name.startswith("Fender ledge"):
            mw = o.matrix_world
            inv = mw.inverted()
            for v in o.data.vertices:
                w = mw @ v.co
                if w.y > LEDGE_END - 0.01:
                    w.y -= 0.06
                    v.co = inv @ w
            o.data.update()
    return B


def car(source) -> dict:
    C = FSET.car(source)                     # (opens the car's file: first)
    for o in C["root"].children_recursive:
        if o.type == "MESH" and o.name.startswith(("Front_", "Rear_")):
            o["part"] = "car_wheel"
    return C


# ---------------------------------------------------------------- the air (line 4)

def air_lines(n: int = 16, seed: int = 3) -> list:
    """Streamlines in the car's frame at speed: from ahead of the nose back over it; the low ones meet the nose's face, run up it and
    turn under the hood's front edge (the lift the line speaks of), the high ones run over the hood."""
    rng = np.random.default_rng(seed)
    out = []
    for k in range(n):
        x = -0.55 + 1.1 * (k + 0.5) / n + rng.uniform(-0.02, 0.02)
        z0 = 0.60 + 0.16 * ((k * 7) % n) / n
        pts = []
        for i in range(40):
            y = 3.4 - i * 0.045
            if y > 1.95:
                z = z0
            else:
                s = (1.95 - y) / 0.25
                z = z0 + (0.775 - z0) * min(1.0, s) ** 1.6 + max(0.0, s - 1.0) * 0.03
                y = max(y, 1.84 - 0.6 * max(0.0, s - 1.0) * 0.08)
            pts.append((x, y, z))
        out.append(pts)
    return out
