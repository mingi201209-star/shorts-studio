"""EP.54 v2: the door set built to real shapes (see door_real.py for the why). Returns the same handles as v1's door_set, so the
timeline, the telemetry and every gate read it unchanged; the new parts sit in the same places and the same part groups."""
from __future__ import annotations

import math

import bpy
from mathutils import Matrix, Vector

from benchmarks.doorhandle import door_geom as g
from benchmarks.doorhandle import door_real as R
from benchmarks.doorhandle.door_real import ball, body_y, curve, curved_panel, cylinder, extrude, gear, helix, rbox


def empty(name, parent=None, mb=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(o)
    if parent is not None:
        o.parent = parent
        o.matrix_parent_inverse = Matrix.Identity(4)
    if mb is not None:
        o.matrix_basis = mb
    return o


def _boolean(target, cutter, live=True):
    cutter.hide_render = True
    cutter.hide_viewport = True
    bo = target.modifiers.new("Cut " + cutter.name, "BOOLEAN")
    bo.object, bo.operation, bo.solver = cutter, "DIFFERENCE", "EXACT"
    return bo


# ------------------------------------------------------------------------------------------------- the latch

def fork_outline(r=0.0165, n=120):
    """The rotary latch's claw: a disc with the throat that takes the striker (toward -x) and the step the pawl catches."""
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        deg = math.degrees(a)
        rr_ = r
        if deg < 16 or deg > 344:
            rr_ = 0.0055                                              # the throat
        elif 16 <= deg < 24:
            rr_ = 0.0055 + (r - 0.0055) * (deg - 16) / 8                # its flared lip
        elif 336 < deg <= 344:
            rr_ = 0.0055 + (r - 0.0055) * (344 - deg) / 8
        elif 62 < deg < 98:
            rr_ = r * 0.78                                            # the primary step
        pts.append((-rr_ * math.cos(a), rr_ * math.sin(a)))
    return pts


def pawl_outline():
    pts = []
    for i in range(19):                                               # the pivot boss, right half
        a = math.radians(-90 + 180 * i / 18)
        pts.append((0.0055 * math.cos(a), 0.0055 * math.sin(a)))
    pts += [(-0.006, 0.005), (-0.026, 0.0042), (-0.031, 0.0035), (-0.0345, 0.0005), (-0.0355, -0.004), (-0.033, -0.0085),
            (-0.029, -0.0062), (-0.024, -0.0052), (-0.006, -0.0052)]
    return pts


def latch(M, dfr):
    lx, ly, lz = g.LATCH
    P = []
    house = rbox("Latch housing", (lx - 0.03, ly - 0.03, lz - 0.05), (lx + 0.035, ly + 0.03, lz + 0.045), M["housing"], dfr, r=0.004)
    P.append(house)
    for k in range(4):                                               # moulded ribs on the housing's top and back
        P.append(rbox(f"Housing rib {k}", (lx - 0.026 + 0.016 * k, ly - 0.03, lz + 0.044), (lx - 0.023 + 0.016 * k, ly + 0.026, lz + 0.05),
                      M["housing"], dfr, r=0.001))
    # the yellow-zinc cover plate with the fishmouth for the striker
    o = [(-0.032, 0.0075), (-0.026, 0.0062), (-0.014, 0.0062), (-0.014, 0.05), (0.037, 0.05), (0.037, -0.052), (-0.014, -0.052),
         (-0.014, -0.0062), (-0.026, -0.0062), (-0.032, -0.0075), (-0.032, -0.052 + 0.004), (-0.032, -0.052)]
    o = [(-0.032, 0.05), (-0.032, 0.0085), (-0.027, 0.0065), (-0.013, 0.0065), (-0.013, -0.0065), (-0.027, -0.0065), (-0.032, -0.0085),
         (-0.032, -0.052), (0.037, -0.052), (0.037, 0.05)]
    plate = extrude("Latch cover plate", o, 0.0300, 0.0316, M["zinc_yellow"], dfr, 0.0004, (lx, ly, lz))
    P.append(plate)
    for k, (x, z) in enumerate(((0.03, 0.043), (0.03, -0.045), (-0.025, -0.045), (-0.025, 0.043))):
        P.append(ball(f"Plate rivet {k}", 0.0026, (lx + x, ly + 0.0316, lz + z), M["zinc"], dfr, (1, 0.45, 1)))
    # the claw (fork) and the pawl, on their own frames (they turn)
    ff = empty("Fork frame", dfr, Matrix.Translation((lx - 0.012, ly + 0.034, lz)))
    fork = extrude("Fork", fork_outline(), -0.003, 0.003, M["fork"], ff, 0.0005)
    fork_bump = extrude("Fork bumper", [(x * 0.92, z * 0.92) for x, z in fork_outline()], -0.0042, -0.003, M["rubber"], ff, 0.0003)
    fork_hub = ball("Fork rivet", 0.0042, (0.0, 0.0035, 0.0), M["zinc"], ff, (1, 0.5, 1))
    pivot = (lx + 0.016, ly + 0.034, lz + 0.022)
    pf = empty("Pawl frame", dfr, Matrix.Translation(pivot))
    pawl = [extrude("Pawl", pawl_outline(), -0.0028, 0.0028, M["pawl"], pf, 0.0005),
            ball("Pawl pivot", 0.0038, (0.0, 0.0034, 0.0), M["zinc"], pf, (1, 0.5, 1))]
    spring = helix("Pawl spring", (pivot[0], pivot[1] - 0.0045, pivot[2]), 0.0036, 0.0062, 4.5, 0.00045, M["steel"], dfr)
    leg = curve("Pawl spring leg", [(pivot[0] + 0.006, pivot[1] - 0.003, pivot[2]), (pivot[0] + 0.012, pivot[1] - 0.002, pivot[2] - 0.006),
                                    (pivot[0] + 0.014, pivot[1] - 0.001, pivot[2] - 0.014)], 0.00045, M["steel"], dfr)
    # the connector on top, and its four wires up to the harness
    P.append(rbox("Latch connector", (lx + 0.008, ly - 0.014, lz + 0.05), (lx + 0.032, ly + 0.01, lz + 0.064), M["housing"], dfr, r=0.0015))
    P.append(rbox("Connector seal", (lx + 0.009, ly - 0.013, lz + 0.064), (lx + 0.031, ly + 0.009, lz + 0.066), M["rubber"], dfr, r=0.0006))
    cols = [M["wire_black"], M["wire"], R.micro(R.pbr("Wire yellow", (0.7, 0.55, 0.02), 0.32), 2000, 0.01),
            R.micro(R.pbr("Wire green", (0.03, 0.35, 0.08), 0.32), 2000, 0.01)]
    wires = []
    for k, m in enumerate(cols):
        x = lx + 0.013 + 0.0045 * k
        wires.append(curve(f"Latch wire {k}", [(x, ly - 0.002, lz + 0.066), (x, ly - 0.002, lz + 0.085), (x - 0.01, ly - 0.01, lz + 0.11),
                                                (x - 0.06, ly - 0.03, lz + 0.125)], 0.0009, m, dfr))
    return {"parts": P + [fork, fork_bump, fork_hub] + pawl + [spring, leg] + wires, "fork": fork, "pawl": pawl, "ff": ff, "pf": pf,
            "latch": [fork, house] + pawl}


# ------------------------------------------------------------------------------------------------- the release motor

def motor(M, dfr):
    mx, my, mz = g.MOTOR
    P = []
    P.append(rbox("Actuator backplate", (mx - 0.045, my - 0.011, mz - 0.038), (mx + 0.042, my - 0.008, mz + 0.016), M["housing"], dfr, r=0.003))
    P.append(cylinder("Motor can", 0.0105, 0.030, (mx + 0.012, my, mz), (1, 0, 0), M["motor"], dfr, 64, 0.12, (1.0, 0.8)))
    P.append(cylinder("Motor end cap", 0.0098, 0.006, (mx + 0.030, my, mz), (1, 0, 0), M["housing"], dfr, 48, 0.2, (1.0, 0.8)))
    for s in (-1, 1):
        P.append(rbox(f"Motor tab {s}", (mx + 0.032, my + s * 0.0045 - 0.0012, mz - 0.003), (mx + 0.038, my + s * 0.0045 + 0.0012, mz + 0.003),
                      M["brass"], dfr, r=0.0003))
    P.append(cylinder("Motor boss", 0.004, 0.003, (mx - 0.0045, my, mz), (1, 0, 0), M["motor"], dfr, 32))
    P.append(cylinder("Motor shaft", 0.001, 0.02, (mx - 0.014, my, mz), (1, 0, 0), M["steel"], dfr, 16, 0.0))
    P.append(rbox("Motor strap", (mx + 0.006, my - 0.0105, mz - 0.0095), (mx + 0.014, my + 0.0105, mz + 0.0095), M["zinc"], dfr, r=0.0008))
    wf = empty("Worm frame", dfr, Matrix.Translation((mx - 0.014, my, mz)))
    worm = [cylinder("Worm", 0.0027, 0.022, (0.0, 0.0, 0.0), (1, 0, 0), M["steel"], wf, 24),
            helix("Worm thread", (0.0, 0.0, 0.0), 0.019, 0.0036, 7.5, 0.0011, M["steel"], wf, "X")]
    gf = empty("Gear frame", dfr, Matrix.Translation((mx - 0.017, my, mz - 0.0185)))
    wheel = [gear("Worm wheel", 0.0128, 44, 0.0045, (0.0, 0.0, 0.0), M["pom"], gf),
             cylinder("Wheel hub", 0.0035, 0.007, (0.0, 0.0, 0.0), (0, 1, 0), M["pom"], gf, 32),
             extrude("Wheel cam", [(0.003 * math.cos(a), 0.003 * math.sin(a)) for a in [2 * math.pi * i / 24 for i in range(24)]][:13] +
                     [(-0.003, 0.0), (-0.0085, -0.002), (-0.0085, 0.002)], 0.0024, 0.0042, M["pom"], gf, 0.0003)]
    return {"parts": P + worm + wheel, "wf": wf, "gf": gf, "motor": P[1:3] + worm + wheel}


# ------------------------------------------------------------------------------------------------- the microswitch

def microswitch(M, dfr):
    sx, _, sz = g.SWITCH
    P = [rbox("Microswitch", (sx - 0.0095, -0.0345, sz - 0.005), (sx + 0.0095, -0.0281, sz + 0.005), M["switch"], dfr, r=0.0008)]
    for s in (-1, 1):
        P.append(cylinder(f"Switch hole {s}", 0.0012, 0.0068, (sx + s * 0.0055, -0.0313, sz - 0.0015), (0, 1, 0), M["housing"], dfr, 16, 0.0))
    for k in (-1, 0, 1):
        P.append(rbox(f"Switch terminal {k}", (sx + 0.0065 * k - 0.0014, -0.040, sz - 0.0011), (sx + 0.0065 * k + 0.0014, -0.0343, sz + 0.0011),
                      M["brass"], dfr, r=0.0002))
    lvf = empty("Switch lever frame", dfr, Matrix.Translation((sx + 0.0085, -0.0279, sz)))
    lever = [rbox("Switch lever", (-0.017, -0.00025, -0.0022), (0.0, 0.00025, 0.0022), M["contact"], lvf, r=0.0001),
             cylinder("Switch roller", 0.0019, 0.0034, (-0.0165, 0.0021, 0.0), (0, 0, 1), M["pom"], lvf, 24)]
    lever[0].matrix_basis = Matrix.Rotation(math.radians(-14), 4, "Z")
    lever[1].matrix_basis = Matrix.Rotation(math.radians(-14), 4, "Z") @ lever[1].matrix_basis
    wires = [curve(f"Switch wire {k}", [(sx + 0.0065 * k, -0.040, sz), (sx + 0.0065 * k, -0.046, sz + 0.004), (sx - 0.02, -0.055, sz + 0.02),
                                        (sx - 0.08, -0.06, sz + 0.025)], 0.0007, (M["wire_black"] if k else M["wire"]), dfr) for k in (-1, 1)]
    return {"parts": P + lever + wires, "lvf": lvf, "switch": P[:1] + P[3:6] + lever}


# ------------------------------------------------------------------------------------------------- the 12-volt battery

def battery(M, root):
    bx, by, bz = g.BATTERY
    P = [rbox("Battery", (bx - 0.13, by - 0.09, bz - 0.09), (bx + 0.13, by + 0.09, bz + 0.07), M["battery"], root, r=0.006)]
    P.append(rbox("Battery lid", (bx - 0.133, by - 0.093, bz + 0.068), (bx + 0.133, by + 0.093, bz + 0.09), M["battery_lid"], root, r=0.004))
    for k in range(9):                                               # the case's vertical stiffening ribs
        P.append(rbox(f"Battery rib {k}", (bx - 0.12 + 0.03 * k, by + 0.089, bz - 0.085), (bx - 0.114 + 0.03 * k, by + 0.093, bz + 0.064),
                      M["battery"], root, r=0.0015))
    P.append(rbox("Battery label", (bx - 0.09, by + 0.0935, bz - 0.04), (bx + 0.09, by + 0.0945, bz + 0.045), M["label"], root, r=0.002))
    P.append(rbox("Label band", (bx - 0.09, by + 0.0947, bz + 0.02), (bx + 0.09, by + 0.0952, bz + 0.035), M["post_black"], root, r=0.0))
    for k in range(6):                                               # vent caps
        P.append(cylinder(f"Vent cap {k}", 0.009, 0.004, (bx - 0.075 + 0.03 * k, by - 0.035, bz + 0.092), (0, 0, 1), M["battery_lid"], root, 32))
    P.append(cylinder("Charge eye ring", 0.011, 0.004, (bx + 0.06, by + 0.045, bz + 0.092), (0, 0, 1), M["post_black"], root, 32))
    eye = cylinder("Charge eye", 0.007, 0.0045, (bx + 0.06, by + 0.045, bz + 0.0925), (0, 0, 1), M["eye_green"], root, 32, 0.3)
    P.append(eye)
    posts = []
    for s, cov in ((-1, M["post_red"]), (1, M["post_black"])):
        x = bx + s * 0.095
        posts.append(cylinder(f"Post {s}", 0.0085, 0.02, (x, by + 0.05, bz + 0.1), (0, 0, 1), M["lead"], root, 32))
        posts.append(rbox(f"Terminal clamp {s}", (x - 0.011, by + 0.035, bz + 0.098), (x + 0.011, by + 0.075, bz + 0.112), M["zinc"], root, r=0.002))
        posts.append(cylinder(f"Clamp bolt {s}", 0.004, 0.012, (x, by + 0.065, bz + 0.112), (0, 0, 1), M["zinc"], root, 6, 0.1))
        if s < 0:
            posts.append(rbox("Plus boot", (x - 0.016, by + 0.03, bz + 0.095), (x + 0.012, by + 0.08, bz + 0.125), cov, root, r=0.007, subsurf=1))
    cables = [curve("Battery cable plus", [(bx - 0.095, by + 0.08, bz + 0.11), (bx - 0.1, by + 0.14, bz + 0.12), (bx - 0.18, by + 0.16, bz + 0.05),
                                           (bx - 0.3, by + 0.15, bz - 0.2)], 0.0055, M["wire"], root),
              curve("Battery cable minus", [(bx + 0.095, by + 0.075, bz + 0.11), (bx + 0.12, by + 0.13, bz + 0.12), (bx + 0.2, by + 0.14, bz + 0.0),
                                            (bx + 0.25, by + 0.12, bz - 0.2)], 0.0055, M["wire_black"], root)]
    tub = [rbox("Frunk tub floor", (bx - 0.25, by - 0.25, bz - 0.11), (bx + 0.3, by + 0.2, bz - 0.09), M["plastic"], root, r=0.01),
           rbox("Frunk tub back", (bx - 0.25, by - 0.27, bz - 0.11), (bx + 0.3, by - 0.25, bz + 0.25), M["plastic"], root, r=0.01),
           rbox("Battery tray", (bx - 0.145, by - 0.105, bz - 0.095), (bx + 0.145, by + 0.105, bz - 0.088), M["zinc"], root, r=0.002),
           rbox("Battery hold-down", (bx - 0.14, by - 0.012, bz + 0.09), (bx + 0.14, by + 0.012, bz + 0.096), M["black"], root, r=0.002)]
    return {"parts": P + posts + cables + tub, "battery": P[:2] + posts[:2], "eye": eye}


# ------------------------------------------------------------------------------------------------- the child and the seat

def child(M, parent):
    """A four-year-old, sitting, made as one smooth body (skin modifier + subdivision) in clothes, a head with features and short
    hair (real strands). Facing +x; chest at CHILD."""
    cx, cy, cz = g.CHILD

    def skinned(name, verts, edges, radii, mat):
        me = bpy.data.meshes.new(name)
        me.from_pydata([Vector(v) for v in verts], edges, [])
        o = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(o)
        o.parent = parent
        o.matrix_parent_inverse = Matrix.Identity(4)
        sk = o.modifiers.new("Skin", "SKIN")
        sk.use_smooth_shade = True
        for i, r in enumerate(radii):
            me.skin_vertices[0].data[i].radius = r
        me.skin_vertices[0].data[0].use_root = True
        sd = o.modifiers.new("Subsurf", "SUBSURF")
        sd.levels = sd.render_levels = 2
        o.data.materials.append(mat)
        return o
    P = []
    # the shirt: spine, shoulders, upper arms
    v = [(cx - 0.02, cy, cz - 0.1), (cx - 0.02, cy, cz), (cx - 0.015, cy, cz + 0.09), (cx - 0.015, cy - 0.085, cz + 0.08), (cx - 0.015, cy + 0.085, cz + 0.08),
         (cx + 0.03, cy - 0.105, cz - 0.0), (cx + 0.03, cy + 0.105, cz - 0.0)]
    e = [(0, 1), (1, 2), (2, 3), (2, 4), (3, 5), (4, 6)]
    rad = [(0.085, 0.075), (0.095, 0.072), (0.08, 0.06), (0.04, 0.04), (0.04, 0.04), (0.032, 0.032), (0.032, 0.032)]
    P.append(skinned("Child shirt", v, e, rad, M["shirt"]))
    # skin: neck, forearms and hands
    v = [(cx - 0.015, cy, cz + 0.08), (cx - 0.012, cy, cz + 0.135), (cx + 0.025, cy - 0.108, cz + 0.01), (cx + 0.12, cy - 0.09, cz - 0.05),
         (cx + 0.15, cy - 0.08, cz - 0.055), (cx + 0.025, cy + 0.108, cz + 0.01), (cx + 0.12, cy + 0.09, cz - 0.05), (cx + 0.15, cy + 0.08, cz - 0.055)]
    e = [(0, 1), (2, 3), (3, 4), (5, 6), (6, 7)]
    rad = [(0.033, 0.03), (0.032, 0.03), (0.024, 0.024), (0.021, 0.02), (0.022, 0.012), (0.024, 0.024), (0.021, 0.02), (0.022, 0.012)]
    P.append(skinned("Child skin", v, e, rad, M["skin"]))
    # jeans: pelvis and legs (bent at the knee over the seat's edge)
    v = [(cx - 0.02, cy, cz - 0.12), (cx - 0.01, cy - 0.05, cz - 0.13), (cx + 0.2, cy - 0.055, cz - 0.12), (cx + 0.225, cy - 0.06, cz - 0.32),
         (cx - 0.01, cy + 0.05, cz - 0.13), (cx + 0.2, cy + 0.055, cz - 0.12), (cx + 0.225, cy + 0.06, cz - 0.32)]
    e = [(0, 1), (1, 2), (2, 3), (0, 4), (4, 5), (5, 6)]
    rad = [(0.08, 0.06), (0.05, 0.048), (0.038, 0.036), (0.03, 0.03), (0.05, 0.048), (0.038, 0.036), (0.03, 0.03)]
    P.append(skinned("Child jeans", v, e, rad, M["jeans"]))
    for s in (-1, 1):
        P.append(rbox(f"Child shoe {s}", (cx + 0.19, cy + s * 0.06 - 0.032, cz - 0.37), (cx + 0.3, cy + s * 0.06 + 0.032, cz - 0.315),
                      M["shoe"], parent, r=0.022, subsurf=1))
        P.append(rbox(f"Child sole {s}", (cx + 0.19, cy + s * 0.06 - 0.033, cz - 0.378), (cx + 0.302, cy + s * 0.06 + 0.033, cz - 0.364),
                      M["sole"], parent, r=0.005))
    hx, hz = cx - 0.008, cz + 0.215
    head = ball("Child head", 0.08, (hx, cy, hz), M["skin"], parent, (1.0, 0.9, 1.1))
    sd = head.modifiers.new("Subsurf", "SUBSURF")
    sd.levels = sd.render_levels = 1
    P.append(head)
    P.append(ball("Child cheek L", 0.03, (hx + 0.05, cy - 0.032, hz - 0.03), M["skin"], parent, (1.0, 1.0, 0.9)))
    P.append(ball("Child cheek R", 0.03, (hx + 0.05, cy + 0.032, hz - 0.03), M["skin"], parent, (1.0, 1.0, 0.9)))
    P.append(ball("Child nose", 0.011, (hx + 0.08, cy, hz - 0.008), M["skin"], parent, (1.0, 0.85, 1.1)))
    P.append(ball("Child lips", 0.012, (hx + 0.073, cy, hz - 0.042), M["lip"], parent, (0.6, 1.4, 0.5)))
    for s in (-1, 1):
        P.append(ball(f"Child eye {s}", 0.0085, (hx + 0.066, cy + s * 0.028, hz + 0.012), M["eye"], parent))
        P.append(ball(f"Child brow {s}", 0.012, (hx + 0.069, cy + s * 0.029, hz + 0.034), M["hair"], parent, (0.4, 1.4, 0.3)))
        P.append(ball(f"Child ear {s}", 0.017, (hx - 0.006, cy + s * 0.072, hz - 0.002), M["skin"], parent, (0.6, 0.4, 1.0)))
    scalp = ball("Child scalp", 0.083, (hx - 0.012, cy, hz + 0.018), M["hair"], parent, (1.0, 0.94, 1.03))
    bpy.context.view_layer.update()
    # strands: only on the top and back of the head (vertex group by height and back-ness)
    vg = scalp.vertex_groups.new(name="hair")
    for vtx in scalp.data.vertices:
        p = vtx.co
        w = 1.0 if (p.z > -0.015 and not (p.x > 0.055 and p.z < 0.04)) else 0.0
        if w:
            vg.add([vtx.index], w, "REPLACE")
    ps_mod = scalp.modifiers.new("Hair", "PARTICLE_SYSTEM")
    pset = ps_mod.particle_system.settings
    pset.type = "HAIR"
    pset.count = 3000
    pset.hair_length = 0.022
    pset.child_type = "INTERPOLATED"
    pset.rendered_child_count = 12
    pset.child_percent = 12
    pset.clump_factor = 0.3
    pset.roughness_1 = 0.004
    pset.roughness_endpoint = 0.003
    pset.root_radius = 0.0012
    pset.tip_radius = 0.0
    pset.radius_scale = 0.08
    pset.use_advanced_hair = True
    pset.normal_factor = 0.35
    pset.object_align_factor = (-0.012, 0.0, -0.01)
    ps_mod.particle_system.vertex_group_density = "hair"
    hm = bpy.data.materials.new("Child hair strands")
    hm.use_nodes = True
    nt = hm.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    hb = nt.nodes.new("ShaderNodeBsdfHairPrincipled")
    hb.parametrization = "MELANIN"
    hb.inputs["Melanin"].default_value = 0.85
    hb.inputs["Roughness"].default_value = 0.35
    nt.links.new(hb.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    scalp.data.materials.append(hm)
    pset.material = 2
    P.append(scalp)
    return P


def child_seat(M, parent):
    cx, cy, cz = g.CHILD
    P = [rbox("Child seat base", (cx - 0.17, cy - 0.21, 0.55), (cx + 0.21, cy + 0.21, cz - 0.12), M["cseat"], parent, r=0.04, subsurf=2),
         rbox("Child seat back", (cx - 0.21, cy - 0.21, 0.55), (cx - 0.11, cy + 0.21, cz + 0.37), M["cseat"], parent, r=0.04, subsurf=2),
         rbox("Child seat pad", (cx - 0.125, cy - 0.15, cz - 0.14), (cx - 0.095, cy + 0.15, cz + 0.33), M["cseat_pad"], parent, r=0.012, subsurf=2),
         rbox("Child seat cushion", (cx - 0.13, cy - 0.15, cz - 0.15), (cx + 0.18, cy + 0.15, cz - 0.12), M["cseat_pad"], parent, r=0.012, subsurf=2)]
    for s in (-1, 1):
        P.append(rbox(f"Child seat wing {s}", (cx - 0.21, cy + s * 0.21 - 0.03, cz - 0.15), (cx + 0.06, cy + s * 0.21 + 0.03, cz - 0.02),
                      M["cseat"], parent, r=0.025, subsurf=2))
        P.append(rbox(f"Child seat head wing {s}", (cx - 0.2, cy + s * 0.19 - 0.025, cz + 0.12), (cx - 0.02, cy + s * 0.19 + 0.025, cz + 0.36),
                      M["cseat"], parent, r=0.022, subsurf=2))
        P.append(rbox(f"Harness strap {s}", (cx + 0.06, cy + s * 0.05 - 0.013, cz - 0.13), (cx + 0.076, cy + s * 0.05 + 0.013, cz + 0.12),
                      M["webbing"], parent, r=0.002))
    P.append(rbox("Chest clip", (cx + 0.07, cy - 0.06, cz + 0.02), (cx + 0.085, cy + 0.06, cz + 0.05), M["post_red"], parent, r=0.006))
    P.append(cylinder("Harness buckle", 0.02, 0.012, (cx + 0.08, cy, cz - 0.08), (1, 0, 0), M["zinc"], parent, 32))
    return P


# ------------------------------------------------------------------------------------------------- the whole set

def door_set(M):
    root = empty("Door set", None, Matrix.Translation(g.SET_ORIGIN) @ Matrix.Rotation(math.pi / 2, 4, "Z"))
    P = []
    Wd = 1.86
    z0, zb, zr = 0.3, g.BELT_Z, g.ROOF_Z
    # ---- the body: curved panels with real gaps
    fender = curved_panel("Front fender", 1.005, 2.42, z0, zb, M["fender_x"], root)
    fdoor = curved_panel("Front door", 0.075, 1.0, g.SILL_Z, zb, M["paint"], root)
    quarter = curved_panel("Rear quarter", -2.15, -0.955, z0, zb, M["paint"], root)
    for o, x in ((fender, 1.55), (quarter, -1.35)):
        k = cylinder(f"Arch cutter {o.name}", 0.4, 0.4, (x, 0.0, 0.34), (0, 1, 0), M["black"], root, 96, 0.0)
        _boolean(o, k)
        P.append(cylinder(f"Arch liner {o.name}", 0.392, 0.2, (x, -0.1, 0.34), (0, 1, 0), M["plastic"], root, 96, 0.0))
    P += [fender, fdoor, quarter]
    P.append(rbox("Sill", (-0.955, -0.05, 0.24), (1.0, body_y(0, 0.36) - 0.004, g.SILL_Z - 0.006), M["gloss_black"], root, r=0.012))
    P.append(rbox("Hood", (1.0, -Wd, zb - 0.04), (2.45, body_y(1.5, zb) - 0.004, zb), M["paint"], root, r=0.03))
    P.append(rbox("Nose", (2.38, -Wd, z0), (2.48, -0.03, zb - 0.05), M["paint"], root, r=0.05))
    P.append(rbox("Trunk", (-2.2, -Wd, zb - 0.06), (-1.5, -0.01, zb + 0.06), M["paint"], root, r=0.03))
    P.append(rbox("Tail", (-2.24, -Wd, z0), (-2.13, -0.03, zb), M["paint"], root, r=0.05))
    P.append(rbox("Far side", (-2.15, -Wd, z0), (2.42, -Wd + 0.03, zb), M["paint"], root, r=0.01))
    P.append(rbox("Floor", (-2.15, -Wd, 0.24), (2.42, -0.03, 0.3), M["black"], root, r=0.0))
    P.append(rbox("Cabin floor", (-1.5, -Wd + 0.03, 0.3), (1.0, -0.14, 0.36), textured_carpet(M), root, r=0.0))
    gy = body_y(0, zb) - 0.012
    P.append(rbox("B pillar", (-0.0, gy - 0.04, zb), (0.075, gy, zr), M["gloss_black"], root, r=0.006))
    P.append(rbox("A pillar", (0.95, gy - 0.04, zb), (1.02, gy, zr - 0.02), M["gloss_black"], root, r=0.006))
    P.append(rbox("C pillar", (-1.4, gy - 0.04, zb), (-0.955, gy, zr - 0.04), M["paint"], root, r=0.012))
    P.append(rbox("Front window", (0.085, gy - 0.016, zb + 0.01), (0.94, gy - 0.008, zr - 0.04), M["glass_plain"], root, r=0.003))
    P.append(rbox("Front window frame", (0.075, gy - 0.02, zr - 0.05), (1.0, gy, zr - 0.02), M["gloss_black"], root, r=0.005))
    P.append(rbox("Roof", (-1.42, -Wd, zr - 0.02), (1.0, gy, zr + 0.02), M["roof"], root, r=0.015))
    P.append(rbox("Roof rail", (-1.42, gy - 0.03, zr - 0.04), (1.0, gy, zr), M["gloss_black"], root, r=0.008))
    P.append(rbox("Far windows", (-1.35, -Wd + 0.01, zb), (0.95, -Wd + 0.02, zr - 0.03), M["glass_plain"], root, r=0.0))
    P.append(rbox("Windscreen", (0.95, -Wd, zb), (1.35, gy, zb + 0.02), M["glass_plain"], root, r=0.0))
    P.append(rbox("Rear glass", (-1.55, -Wd, zb + 0.06), (-1.4, gy, zr - 0.02), M["glass_plain"], root, r=0.0))
    P.append(rbox("Belt seal", (-0.955, gy - 0.004, zb - 0.006), (1.0, gy + 0.006, zb + 0.008), M["rubber"], root, r=0.003))
    # the wheels: rounded tyres, five-spoke rims, lug nuts, discs and callipers
    for k, x in enumerate((1.55, -1.35)):
        P.append(cylinder(f"Tyre {k}", 0.335, 0.235, (x, -0.135, 0.335), (0, 1, 0), M["tyre"], root, 96, 0.35))
        P.append(cylinder(f"Rim {k}", 0.225, 0.2, (x, -0.13, 0.335), (0, 1, 0), M["gloss_black"], root, 96, 0.05))
        P.append(cylinder(f"Rim lip {k}", 0.232, 0.02, (x, -0.035, 0.335), (0, 1, 0), M["rim"], root, 96, 0.3))
        P.append(cylinder(f"Disc {k}", 0.17, 0.025, (x, -0.16, 0.335), (0, 1, 0), M["steel"], root, 64, 0.1))
        P.append(rbox(f"Calliper {k}", (x + 0.06, -0.15, 0.4), (x + 0.16, -0.1, 0.5), M["black"], root, r=0.015))
        for s in range(5):
            a = 2 * math.pi * s / 5
            sp = rbox(f"Spoke {k} {s}", (-0.022, -0.012, 0.03), (0.022, 0.006, 0.215), M["rim"], root, r=0.006)
            sp.matrix_basis = Matrix.Translation((x, -0.03, 0.335)) @ Matrix.Rotation(a, 4, "Y")
            P.append(sp)
            P.append(cylinder(f"Lug {k} {s}", 0.009, 0.012, (x + 0.05 * math.sin(a + 0.6), -0.03, 0.335 + 0.05 * math.cos(a + 0.6)), (0, 1, 0),
                              M["zinc"], root, 6, 0.1))
        P.append(cylinder(f"Centre cap {k}", 0.032, 0.01, (x, -0.025, 0.335), (0, 1, 0), M["gloss_black"], root, 48, 0.3))
    # inside: seats (plush, leather), the far door's trim
    P.append(rbox("Front seat back", (0.12, -0.75, 0.55), (0.3, -0.2, 1.2), M["seat"], root, r=0.06, subsurf=2))
    P.append(rbox("Front seat back 2", (0.12, -1.65, 0.55), (0.3, -1.1, 1.2), M["seat"], root, r=0.06, subsurf=2))
    P.append(rbox("Rear cushion", (-0.95, -1.75, 0.36), (-0.15, -0.22, 0.55), M["seat"], root, r=0.07, subsurf=2))
    P.append(rbox("Rear back", (-1.1, -1.75, 0.5), (-0.88, -0.16, 1.15), M["seat"], root, r=0.07, subsurf=2))
    P.append(rbox("Far door trim", (-0.95, -Wd + 0.03, 0.36), (1.0, -Wd + 0.12, zb), M["trim"], root, r=0.02))
    cs = child_seat(M, root)
    kid = child(M, root)
    P += cs + kid
    # ---- the rear door (hinged at x=0)
    dfr = empty("Door frame", root)
    skin = curved_panel("Door skin", -g.DOOR_L, -0.006, g.SILL_Z, zb, M["skin_x"], dfr, thick=0.018)
    hx, _, hz = g.HANDLE
    yb = body_y(hx, hz)
    hole = rbox("Handle hole", (hx - g.HANDLE_L / 2 - 0.007, yb - 0.03, hz - g.HANDLE_H / 2 - 0.007),
                (hx + g.HANDLE_L / 2 + 0.007, yb + 0.03, hz + g.HANDLE_H / 2 + 0.007), M["black"], dfr, r=0.012, seg=4)
    _boolean(skin, hole)
    pocket = rbox("Handle pocket", (hx - g.HANDLE_L / 2 - 0.01, yb - 0.03, hz - g.HANDLE_H / 2 - 0.01),
                  (hx + g.HANDLE_L / 2 + 0.01, yb - 0.017, hz + g.HANDLE_H / 2 + 0.01), M["pocket"], dfr, r=0.004)
    hf = empty("Handle frame", dfr, Matrix.Translation((hx + g.HANDLE_L / 2, 0.0, hz)))
    L, Hh = g.HANDLE_L, g.HANDLE_H
    outline = []
    for i in range(16):                                              # a long rounded slot
        a = math.radians(90 + 180 * i / 15)
        outline.append((-L + Hh / 2 + Hh / 2 * math.cos(a), Hh / 2 * math.sin(a)))
    for i in range(16):
        a = math.radians(-90 + 180 * i / 15)
        outline.append((-Hh / 2 + Hh / 2 * math.cos(a), Hh / 2 * math.sin(a)))
    handle = extrude("Flush handle", outline, yb - 0.013, yb + 0.0003, M["handle_x"], hf, 0.0025)
    sw = microswitch(M, dfr)
    la = latch(M, dfr)
    mo = motor(M, dfr)
    lx, ly, lz = g.LATCH
    mx, my, mz = g.MOTOR
    rod = cylinder("Release rod", 0.0011, mz - 0.025 - lz - 0.02, (lx + 0.007, ly + 0.031, (lz + 0.02 + mz - 0.025) / 2), (0, 0, 1),
                   M["zinc"], dfr, 16, 0.0)
    # the door's insides: the shut face, the inner panel (e-coat, stamped holes, foam), the window rail, the harness
    inner = []
    inner.append(rbox("Shut face", (-g.DOOR_L, -0.125, g.SILL_Z), (-g.DOOR_L + 0.012, body_y(-0.95, 0.7) - 0.004, zb), M["paint"], dfr, r=0.004))
    ip = rbox("Inner panel", (-g.DOOR_L + 0.012, -0.112, g.SILL_Z + 0.02), (-0.02, -0.108, zb - 0.02), M["ecoat"], dfr, r=0.001)
    for k, (x, z, r) in enumerate(((-0.56, 0.63, 0.1), (-0.3, 0.55, 0.075), (-0.76, 0.52, 0.06))):
        _boolean(ip, cylinder(f"Panel hole {k}", r, 0.03, (x, -0.11, z), (0, 1, 0), M["black"], dfr, 64, 0.0))
    inner.append(ip)
    inner.append(rbox("Sound foam", (-0.68, -0.116, 0.45), (-0.42, -0.113, 0.72), M["foam"], dfr, r=0.004))
    inner.append(rbox("Window rail", (-0.52, -0.075, 0.42), (-0.5, -0.055, zb - 0.01), M["zinc"], dfr, r=0.002))
    inner.append(rbox("Rail carrier", (-0.54, -0.08, 0.7), (-0.48, -0.05, 0.75), M["housing"], dfr, r=0.004))
    harness_pts = [(-0.02, -0.09, 0.93), (-0.3, -0.095, 0.935), (-0.6, -0.09, 0.93), (-0.78, -0.085, 0.92), (lx + 0.02, ly - 0.02, lz + 0.125)]
    inner.append(curve("Door harness", harness_pts, 0.0045, M["tape"], dfr))
    for k in range(5):
        x = -0.1 - 0.17 * k
        inner.append(rbox(f"Harness clip {k}", (x - 0.008, -0.1, 0.922), (x + 0.008, -0.092, 0.944), M["pom"], dfr, r=0.002))
    # the trim inside the door
    T = -g.DOOR_T
    trim = [rbox("Door trim", (-g.DOOR_L + 0.01, T - 0.012, g.SILL_Z + 0.01), (-0.012, T + 0.004, zb - 0.01), M["trim"], dfr, r=0.015),
            rbox("Trim top", (-g.DOOR_L + 0.02, T - 0.03, zb - 0.06), (-0.02, -0.03, zb + 0.01), M["trim"], dfr, r=0.015, subsurf=1),
            rbox("Armrest", (-0.85, T - 0.08, 0.78), (-0.1, T - 0.005, 0.84), M["trim_light"], dfr, r=0.02, subsurf=1),
            rbox("Window switch", (-0.2, T - 0.07, 0.84), (-0.15, T - 0.03, 0.852), M["gloss_black"], dfr, r=0.004),
            cylinder("Speaker grille", 0.075, 0.006, (-0.3, T - 0.013, 0.5), (0, 1, 0), M["speaker"], dfr, 64, 0.3),
            rbox("Trim seam", (-g.DOOR_L + 0.02, T - 0.0125, 0.735), (-0.02, T - 0.0115, 0.738), M["plastic"], dfr, r=0.0)]
    bx, by, bz = g.BUTTON
    button = rbox("Open button", (bx - 0.025, T - 0.075, 0.842), (bx + 0.012, T - 0.02, 0.856), M["button"], dfr, r=0.005)
    pz = g.POCKET[2]
    pocket_bin = [rbox("Pocket floor", (-0.7, T - 0.07, pz - 0.02), (-0.1, T - 0.005, pz), M["plastic"], dfr, r=0.004),
                  rbox("Pocket lip", (-0.7, T - 0.075, pz - 0.02), (-0.1, T - 0.065, pz + 0.04), M["trim"], dfr, r=0.006)]
    pmat = rbox("Pocket mat", (-0.69, T - 0.064, pz), (-0.11, T - 0.006, pz + 0.007), M["mat"], dfr, r=0.002)
    for k in range(18):                                              # the rubber mat's ribs
        x = -0.68 + 0.032 * k
        pocket_bin.append(rbox(f"Mat rib {k}", (x, T - 0.062, pz + 0.007), (x + 0.012, T - 0.008, pz + 0.0095), M["mat"], dfr, r=0.001))
    lpx, lpy, lpz = g.LOOP
    lf = empty("Loop frame", dfr, Matrix.Translation((lpx, lpy, lpz)))
    loop = [rbox("Release loop", (-0.032, -0.012, -0.002), (0.03, 0.012, 0.0035), M["loop"], lf, r=0.0015),
            rbox("Loop tab", (0.024, -0.013, -0.003), (0.04, 0.013, 0.0045), M["post_black"], lf, r=0.002)]
    mat_ribs = pocket_bin[2:]
    # the window (crazes when struck) and its frame
    glass = rbox("Rear door glass", (-g.DOOR_L + 0.05, gy - 0.014, zb + 0.008), (-0.05, gy - 0.008, zr - 0.06), M["glass"], dfr, r=0.002)
    P.append(rbox("Rear window frame", (-g.DOOR_L + 0.03, gy - 0.02, zr - 0.07), (-0.02, gy, zr - 0.04), M["gloss_black"], dfr, r=0.005))
    P.append(rbox("Rear window frame back", (-g.DOOR_L, gy - 0.02, zb), (-g.DOOR_L + 0.05, gy, zr - 0.04), M["gloss_black"], dfr, r=0.005))
    # the striker on the C-pillar
    sx, sy, sz = g.STRIKER
    striker = [cylinder("Striker", 0.0048, 0.03, (sx + 0.01, sy + 0.032, sz), (0, 1, 0), M["zinc"], root, 32),
               rbox("Striker plate", (sx - 0.01, sy + 0.015, sz - 0.028), (sx + 0.0, sy + 0.05, sz + 0.028), M["zinc"], root, r=0.003)]
    # the power wire from the battery to the motor (a red/black pair taped at intervals), the Bowden cables
    wire_pts = [(g.BATTERY[0] - 0.12, g.BATTERY[1] + 0.12, g.BATTERY[2] + 0.11), (1.6, -0.2, 0.42), (0.6, -0.08, 0.36), (0.04, -0.06, 0.6),
                (-0.25, -0.07, 0.86), (-0.6, -0.07, 0.88), (mx + 0.035, my, mz)]
    wire = curve("Wire", wire_pts, 0.0022, M["wire"], root)
    wire_b = curve("Wire return", [(x, y - 0.0045, z + 0.0015) for x, y, z in wire_pts], 0.0022, M["wire_black"], root)
    cable_loop_pts = [(lpx - 0.03, lpy + 0.0, lpz), (-0.4, -0.09, 0.53), (-0.7, -0.075, 0.62), (lx + 0.007, ly + 0.03, mz - 0.03)]
    cable_loop = curve("Release cable", cable_loop_pts, 0.0022, M["cable"], dfr)
    cable_handle_pts = [(hx - g.HANDLE_L / 2 + 0.02, -0.022, hz), (-0.82, -0.045, 0.88), (lx + 0.007, ly + 0.03, mz - 0.025)]
    cable_handle = curve("Handle cable", cable_handle_pts, 0.0022, M["cable"], dfr)
    ferrules = []
    for nm, pts, par in (("loop", cable_loop_pts, dfr), ("handle", cable_handle_pts, dfr)):
        for end in (0, -1):
            a, b = Vector(pts[end]), Vector(pts[1 if end == 0 else -2])
            d = (b - a).normalized()
            ferrules.append(cylinder(f"Ferrule {nm} {end}", 0.0034, 0.012, a + d * 0.006, d, M["zinc"], par, 24))
    hcab = [cable_handle] + [f for f in ferrules if "handle" in f.name]
    batt = battery(M, root)
    # lights: daylight from the HDRI; a soft fill in the cabin; a soft macro light at the cutaway; a lamp over the battery
    lights = {}
    for name, typ, loc, size, col in (("fill", "AREA", (-0.4, -0.9, 1.35), 0.8, (1.0, 0.94, 0.86)), ("macro", "AREA", (-0.8, 0.18, 1.0), 0.25, (1.0, 0.97, 0.92)),
                                      ("bat_lamp", "AREA", (g.BATTERY[0] - 0.1, 0.25, g.BATTERY[2] + 0.35), 0.3, (1.0, 0.97, 0.92)),
                                      ("pocket_lamp", "AREA", (-0.35, -0.5, 0.95), 0.4, (1.0, 0.92, 0.82))):
        bpy.ops.object.light_add(type=typ, location=g.world(loc))
        lo = bpy.context.object
        lo.name = "Lamp " + name
        lo.data.size, lo.data.energy, lo.data.color = size, 0.0, col
        lo.visible_camera = False
        lights[name] = lo
    root_loc = Vector(g.world((0, 0, 0)))
    for name, aim in (("macro", (-0.85, -0.06, 0.84)), ("bat_lamp", g.BATTERY), ("pocket_lamp", (-0.3, -0.16, 0.6)), ("fill", (-0.4, -0.3, 0.8))):
        lo = lights[name]
        d = Vector(g.world(aim)) - lo.location
        lo.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    del root_loc
    door_objs = [o for o in dfr.children_recursive if o.type in ("MESH", "CURVE")]
    allp = [o for o in root.children_recursive if o.type in ("MESH", "CURVE") and not o.name.startswith(("Arch cutter", "Handle hole", "Panel hole"))]
    return {"root": root, "M": M, "dfr": dfr, "hf": hf, "ff": la["ff"], "pf": la["pf"], "wf": mo["wf"], "gf": mo["gf"], "lvf": sw["lvf"], "lf": lf,
            "skin": skin, "handle": [handle, pocket], "switch": sw["switch"], "latch": la["latch"], "fork": la["fork"], "pawl": la["pawl"],
            "motor": mo["motor"], "rod": rod, "trim": trim + [button] + pocket_bin[:2], "button": button, "pmat": pmat, "mat_ribs": mat_ribs,
            "loop": loop, "glass": glass, "wire": wire, "wire_b": wire_b, "wire_pts": wire_pts, "cable_loop": cable_loop,
            "cable_loop_pts": cable_loop_pts, "cable_handle": cable_handle, "cable_handle_parts": hcab, "cable_handle_pts": cable_handle_pts,
            "battery": batt["battery"], "eye": batt["eye"], "child": kid, "child_seat": cs, "striker": striker, "fill": lights["fill"],
            "macro": lights["macro"], "bat_lamp": lights["bat_lamp"], "pocket_lamp": lights["pocket_lamp"], "all": allp, "door_objs": door_objs}


def textured_carpet(M):
    if "carpet" not in M:
        M["carpet"] = R.textured("Carpet", "polar_fleece", 0.25, (0.05, 0.05, 0.055), 1.0, 0.8, sheen=0.3)
    return M["carpet"]
