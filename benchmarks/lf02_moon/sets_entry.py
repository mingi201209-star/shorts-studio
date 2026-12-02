"""Long-form 2 set "entry": Orion's crew module at true size wrapped in its plasma, over the Pacific off Baja California on the day
Artemis I came home (NOAA-20 VIIRS imagery of 11 December 2022 in NASA's Blue Marble, true-scale Earth). The EP.43 scene
(benchmarks/reentry_shield) framed for 16:9, plus a slender pointed cone for the blunt-versus-pointy comparison.

Cameras: "world" ones are relative to the capsule's centre (it flies toward +y, the Earth's centre straight down); "local" ones are in
the capsule's own axes (+z toward the docking tunnel, the shield's face toward -z), so they stay put on the shield as it tilts."""
from __future__ import annotations

import math

import bpy
from mathutils import Matrix, Vector

from benchmarks.lf02_moon import common as c
from benchmarks.reentry_shield import orion
from benchmarks.reentry_shield import reentry_motion as m
from benchmarks.reentry_shield.render_reentry_3d import NADIR, REGION, SUN_DIR, capsule_rotation
from benchmarks.space_shield import real_scene as rs

W, L = "world", "local"
# kind: (frame, cam a, cam b, glow: number | (from, to) | "refall")
CAMS = {
    "hero": (W, c.cam((17.0, 6.0, 3.4), (0.0, -3.5, -1.8), 30.0), c.cam((15.4, 5.4, 3.1), (0.0, -3.5, -1.8), 30.0), 1.0),
    "hero_end": (W, c.cam((16.0, 7.0, 1.8), (0.0, -3.0, -1.2), 30.0), c.cam((14.0, 6.2, 1.6), (0.0, -3.0, -1.2), 31.0), 1.0),
    "trail": (W, c.cam((7.0, -30.0, 9.0), (0.0, 4.0, -1.5), 28.0), c.cam((6.4, -27.0, 8.4), (0.0, 4.0, -1.5), 28.0), 1.0),
    "far": (W, c.cam((70.0, -140.0, 45.0), (0.0, -24.0, -6.0), 45.0), c.cam((66.0, -132.0, 42.0), (0.0, -24.0, -6.0), 45.0), 1.0),
    "shield": (W, c.cam((6.4, 2.6, -0.2), (0.0, 0.2, -0.6), 32.0, 5.6), c.cam((5.8, 2.35, -0.25), (0.0, 0.2, -0.6), 32.0, 5.6), 1.0),
    "flare": (W, c.cam((7.0, 3.2, 0.2), (0.0, 0.0, -0.6), 32.0, 5.6), c.cam((6.2, 2.9, 0.1), (0.0, 0.0, -0.6), 32.0, 5.6), (0.45, 1.0)),
    "ei": (W, c.cam((15.0, 3.5, 2.2), (0.0, -1.0, -1.2), 30.0), c.cam((13.5, 3.2, 2.0), (0.0, -1.0, -1.2), 30.0), 0.0),
    "profile": (W, c.cam((17.0, -1.5, 0.4), (0.0, -1.5, -0.4), 35.0), c.cam((15.5, -1.5, 0.3), (0.0, -1.5, -0.4), 35.0), 1.0),
    "cone": (W, c.cam((17.0, -1.5, 0.4), (0.0, -1.5, -0.4), 35.0), c.cam((15.5, -1.5, 0.3), (0.0, -1.5, -0.4), 35.0), 1.0),
    "shock_side": (W, c.cam((10.0, 1.0, 0.2), (0.0, 0.6, -0.4), 35.0), c.cam((9.0, 0.9, 0.1), (0.0, 0.6, -0.4), 35.0), 1.0),
    "wake": (W, c.cam((9.0, -34.0, 12.0), (0.0, 6.0, -2.0), 26.0), c.cam((8.0, -30.0, 10.5), (0.0, 6.0, -2.0), 26.0), 1.0),
    "pileup": (W, c.cam((7.5, 13.0, -2.0), (0.0, 0.0, -0.6), 30.0), c.cam((6.8, 11.8, -1.8), (0.0, 0.0, -0.6), 30.0), 1.0),
    "standoff": (L, c.cam((3.5, 0.3, -0.55), (0.0, 0.0, -0.5), 45.0, 4.0), c.cam((3.25, 0.25, -0.55), (0.0, 0.0, -0.5), 45.0, 4.0), 1.0),
    "hot": (W, c.cam((5.6, 2.2, -0.3), (0.0, 0.2, -0.6), 35.0, 5.6), c.cam((5.0, 2.0, -0.3), (0.0, 0.2, -0.6), 35.0, 5.6), (0.6, 1.0)),
    "plasma_close": (L, c.cam((3.6, -1.2, 1.6), (1.6, 0.4, 0.4), 24.0), c.cam((3.4, -1.0, 1.5), (1.6, 0.4, 0.4), 24.0), 1.0),
    "shield_face": (L, c.cam((2.4, 1.6, -7.5), (0.0, 0.0, -0.3), 32.0, 5.6), c.cam((2.1, 1.4, -6.6), (0.0, 0.0, -0.3), 32.0, 5.6), 1.0),
    "tilt": (W, c.cam((19.0, -2.0, -0.4), (0.0, -2.0, -0.4), 30.0), c.cam((17.5, -2.0, -0.4), (0.0, -2.0, -0.4), 30.0), 1.0),
    "wide2": (W, c.cam((20.0, -8.0, 7.0), (0.0, -1.0, -1.0), 30.0), c.cam((18.5, -7.4, 6.4), (0.0, -1.0, -1.0), 30.0), 1.0),
    "refall": (W, c.cam((17.0, 6.0, 3.4), (0.0, -3.5, -1.8), 30.0), c.cam((15.8, 5.6, 3.2), (0.0, -3.5, -1.8), 30.0), "refall"),
}
EI_DROP = 25_000.0                 # the "ei" shots are at 120 km: the planet sits 25 km lower


def _cone(rot: Matrix):
    """A slender pointed body (a rocket's nose) flying the same way, the shock hugging its tip; the comparison shot only."""
    bpy.ops.mesh.primitive_cone_add(vertices=96, radius1=0.9, radius2=0.0, depth=8.0)
    body = bpy.context.object
    body.name = "Pointed body"
    mt = c.mat("Pointed body", (0.75, 0.75, 0.74), rough=0.35, metal=0.6)
    nt = mt.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    rmp = nt.nodes.new("ShaderNodeMapRange")                     # white-hot only at the very tip (z +4 is the tip)
    rmp.inputs["From Min"].default_value, rmp.inputs["From Max"].default_value = 2.6, 4.0
    nt.links.new(sep.outputs["Z"], rmp.inputs["Value"])
    b.inputs["Emission Color"].default_value = (1.0, 0.55, 0.25, 1)
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation, mul.inputs[1].default_value = "MULTIPLY", 6.0
    nt.links.new(rmp.outputs["Result"], mul.inputs[0])
    nt.links.new(mul.outputs[0], b.inputs["Emission Strength"])
    body.data.materials.append(mt)
    bpy.ops.mesh.primitive_cone_add(vertices=96, radius1=1.02, radius2=0.0, depth=8.4, location=(0, 0, 0.1))
    sh = bpy.context.object
    sh.name = "Pointed body shock"
    vm = bpy.data.materials.new("Pointed body plasma")
    vm.use_nodes = True
    vn = vm.node_tree
    for n in list(vn.nodes):
        if n.type != "OUTPUT_MATERIAL":
            vn.nodes.remove(n)
    em = vn.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.3, 0.06, 1)
    tc2 = vn.nodes.new("ShaderNodeTexCoord")
    sp2 = vn.nodes.new("ShaderNodeSeparateXYZ")
    vn.links.new(tc2.outputs["Object"], sp2.inputs[0])
    fall = vn.nodes.new("ShaderNodeMapRange")                   # brightest near the tip, a thin sheath along the body
    fall.inputs["From Min"].default_value, fall.inputs["From Max"].default_value = -4.0, 4.2
    fall.inputs["To Min"].default_value, fall.inputs["To Max"].default_value = 0.0, 0.25
    vn.links.new(sp2.outputs["Z"], fall.inputs["Value"])
    vn.links.new(fall.outputs["Result"], em.inputs["Strength"])
    vn.links.new(em.outputs[0], vn.nodes["Material Output"].inputs["Volume"])
    sh.data.materials.append(vm)
    for o in (body, sh):
        o.matrix_world = rot @ Matrix.Rotation(math.radians(-90), 4, "X")      # the tip toward +y, along the flight
    sh.visible_shadow = sh.visible_diffuse = sh.visible_glossy = False
    return [body, sh]


PLASMA_K = 0.5                     # the EP.43 plasma at half strength: AgX turns over-bright orange into pale peach
SHIELD_K = 0.55
COLOURS = {"Plasma shock layer": ((1.0, 0.45, 0.08), (1.0, 0.25, 0.04)), "Plasma shear layer": ((1.0, 0.38, 0.06), (0.95, 0.14, 0.05)),
           "Plasma wake": ((1.0, 0.3, 0.06), (0.7, 0.1, 0.12))}


def _restyle(cap):
    """Hotter, more saturated plasma colours (orange-yellow at the shield, deep red down the wake); a hotter shield glow."""
    for ob in cap["shells"]:
        for nd in ob.data.materials[0].node_tree.nodes:
            if nd.type == "VALTORGB":
                a, b = COLOURS[ob.name]
                nd.color_ramp.elements[0].color = (*a, 1)
                nd.color_ramp.elements[1].color = (*b, 1)
    for nd in cap["shield"].data.materials[0].node_tree.nodes:
        if nd.type == "BLACKBODY":
            nd.inputs["Temperature"].default_value = 1550.0


def set_glow(cap, g, flow):
    orion.set_glow(cap, g * PLASMA_K, flow)
    cap["shield_glow"].outputs[0].default_value = 1.1 * g * SHIELD_K
    for lp in cap["lamps"]:
        lp.data.energy = 900.0 * g


def build(sc, camob):
    c.bloom(sc, threshold=0.9, strength=0.45, size=0.65)
    rs.world(sc, stars=0.35)
    earth = rs.earth(NADIR[0], NADIR[1], region=REGION, alt=m.ALT_OPENING)
    rest = {o.name: o.matrix_world.copy() for o in earth["parts"]}
    cap = orion.build()
    _restyle(cap)
    rot = capsule_rotation()
    cap["root"].matrix_world = rot
    s1 = rs.sun("Sun earth", direction=SUN_DIR, energy=4.0)
    s2 = rs.sun("Sun near", direction=SUN_DIR, energy=5.0)
    rs.link_light(s1, earth["parts"][:2], "Lit by the earth sun")
    cone = _cone(Matrix.Rotation(0.0, 4, "X"))
    col_near = rs.link_light(s2, cap["parts"] + [cone[0]], "Lit by the near sun")
    bpy.ops.object.light_add(type="SUN")
    es = bpy.context.object
    es.name = "Earthshine"
    es.data.energy, es.data.angle, es.data.color = 1.2, math.radians(60), (0.55, 0.7, 1.0)
    es.rotation_euler = Vector((0.0, 0.0, 1.0)).to_track_quat("-Z", "Y").to_euler()
    es.light_linking.receiver_collection = col_near
    es.light_linking.blocker_collection = col_near
    rs.link_light(cap["lamps"][0], cap["back"], "Lit by the plasma")
    for lp in cap["lamps"][1:]:
        lp.light_linking.receiver_collection = cap["lamps"][0].light_linking.receiver_collection
    return {"earth": earth, "rest": rest, "cap": cap, "rot": rot, "cone": cone, "cam": camob,
            "earth_c": Vector((0.0, 0.0, -(rs.R_EARTH + m.ALT_OPENING)))}


def _glow(spec, st) -> float:
    u = st["u"]
    if spec == "refall":                                   # the skip: the glow fades as it coasts, then flares as it falls back
        return 1.0 - 0.7 * math.sin(math.pi * min(1.0, u / 0.75)) if u < 0.75 else 0.3 + 0.7 * min(1.0, (u - 0.75) / 0.2)
    if isinstance(spec, tuple):
        return spec[0] + (spec[1] - spec[0]) * c.smooth(u)
    return float(spec)


def place(ctx, st):
    kind = st["kind"]
    frame, ca, cb, gspec = CAMS[kind]
    if kind == "ei" and st["params"].get("glow") == "rise":
        gspec = (0.0, 0.35)
    t = st["film_t"]
    flown, _ = m.flight(t)
    ang = flown / (rs.R_EARTH + m.ALT_OPENING)
    drop = Matrix.Translation((0.0, 0.0, -EI_DROP)) if kind == "ei" else Matrix.Identity(4)
    turn = drop @ Matrix.Translation(ctx["earth_c"]) @ Matrix.Rotation(-ang, 4, "X") @ Matrix.Translation(-ctx["earth_c"])
    for o in ctx["earth"]["parts"]:
        o.matrix_world = turn @ ctx["rest"][o.name]
    g = _glow(gspec, st)
    cone = kind == "cone"
    c.show([o for o in ctx["cap"]["all"]], not cone)
    c.show(ctx["cone"], cone)
    set_glow(ctx["cap"], g, -3.2 * t)
    cm = c.lerp_cam(ca, cb, st["u"])
    if frame == L:
        r = ctx["rot"]
        cm = dict(cm, loc=tuple(r @ Vector(cm["loc"])), target=tuple(r @ Vector(cm["target"])))
    close = kind in ("shield", "flare", "standoff", "hot", "shield_face", "plasma_close")
    c.apply_cam(ctx["cam"], cm, clip=(0.05, 2.0e7), shake=c.jitter(t, (0.01 if close else 0.025) * (0.4 + g)))
    return {"glow": round(g, 4), "flown_km": round(flown / 1000.0, 3), "alt_km": (m.ALT_OPENING + (EI_DROP if kind == "ei" else 0)) / 1000.0}
