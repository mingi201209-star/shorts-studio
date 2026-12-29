"""EP.80. The meshes of hyperflash_geom as Blender objects, their materials, the garage behind the bench, the parked car, the light.

The metals and the sky are EP.76's (turbo_set), the garage EP.77's as EP.79 built it (sync_set.garage), here a workbench's height below the
set; the car is EP.73's own coachwork (cv_boot_car), built with no car file. Only what the film is about shines: the filaments (and the LED bulb's
dies, and the parked car's lamps, which are lamps too), the green arrow, the current's light, the two reference lines, the comparator's lamp and the oscillator's
pulses. GLOWS names those materials; emitters() returns whatever else would shine, and there is nothing."""

from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from benchmarks.cv_boot import cv_boot_car as CC
from benchmarks.cv_boot import cv_boot_set as CS
from benchmarks.doorhandle import door_real as R
from benchmarks.synchronizer import sync_set as SS
from benchmarks.turbocharger import turbo_set as TS
from benchmarks.wheel_off import wheel_world as WW

from . import hyperflash_geom as G
from . import hyperflash_sim as sim
from . import hyperflash_timeline as tl

K = G.K
FLOOR = -0.92  # metres: the garage's floor under the bench's top
M, mul = TS.M, TS.mul
GLOWS = ("Filament glow", "Arrow glow", "Trace glow", "Line glow", "Lamp glow", "Pulse glow", "LED glow", "Car lamp glow")
AMBER = (1.0, 0.40, 0.045)


# ---------------------------------------------------------------- what shines


def _object_colour(mt):
    """(red, green, blue, alpha) of the object's colour: this frame's numbers for its material."""
    n = TS._n(mt, "ShaderNodeObjectInfo")
    return (*WW._sep(mt, n.outputs["Color"])[:3], n.outputs["Alpha"])


def filament():
    """Coiled tungsten: grey when it is dead, orange as it cools, amber white when it is lit (red: how hot it is)."""
    mt = R.pbr("Filament glow", (0.20, 0.20, 0.205), 0.38, 1.0)
    hot = _object_colour(mt)[0]
    return TS.shine(mt, WW._mix(mt, WW._ramp(mt, hot, 0.05, 0.95), (1.0, 0.10, 0.008), (1.0, 0.60, 0.20)), mul(mt, hot, 46.0))


def lens(name, dead, colour, strength, coat=0.6, rim=None, heart=None):
    """A lamp's own coloured body: dark plastic unlit, its colour lit (red: how much). rim: the share of its light that is left where the mesh's "away"
    is 1, for a body lit from behind its middle (None: lit alike all over); heart: its colour there in the middle, where that is another one."""
    mt = R.pbr(name, dead, 0.24, 0.0, Coat_Weight=coat, Coat_Roughness=0.04)
    level = mul(mt, _object_colour(mt)[0], strength)
    if rim is not None:
        near = WW._ramp(mt, TS.attribute(mt, "away"), 1.0, 0.0)
        level = mul(mt, level, WW._mixf(mt, near, rim, 1.0))
        colour = WW._mix(mt, near, colour, heart or colour)
    return TS.shine(mt, colour, level)


CORE = 0.50  # the share of a wire's width, as the lens sees it, that its core of light may fill
SWELL = (0.58, 1.00)  # the current's light between two swells and at the top of one: never more than twice as bright within the band


def trace():
    """The current as light on its track: one amber, as wide as the current is large, soft over the last fifth of its width, with the copper it runs on
    seen through it; a slow swell moves along it the way the current goes, no arrowheads; nothing where the light has not come yet. In a wire it is a thin
    core. The mesh says how far along a point lies, how far across, whether it is a wire's skin and how the light fades at an open end; the object's colour
    how far the swells have moved, whether there is a current, how wide it is, and how far it has come."""
    mt = R.pbr("Trace glow", (0.02, 0.008, 0.0), 0.6)
    flow, level, wide, front = _object_colour(mt)
    along, tube = TS.attribute(mt, "along"), TS.attribute(mt, "round")
    look = TS._n(mt, "ShaderNodeNewGeometry")
    facing = TS._n(mt, "ShaderNodeVectorMath")
    facing.operation = "DOT_PRODUCT"
    for a, b in (("Normal", 0), ("Incoming", 1)):
        TS._l(mt, look.outputs[a], facing.inputs[b])
    side = M(mt, "SQRT", M(mt, "MAXIMUM", M(mt, "SUBTRACT", 1.0, mul(mt, facing.outputs["Value"], facing.outputs["Value"])), 0.0))  # (0 on the wire's middle line, 1 at its edge)
    out = WW._mixf(mt, tube, M(mt, "ABSOLUTE", TS.attribute(mt, "across")), M(mt, "DIVIDE", side, CORE))
    out = M(mt, "DIVIDE", out, M(mt, "MAXIMUM", wide, 0.001))  # (0 in the band's middle, 1 at its edge)
    u = M(mt, "FRACT", M(mt, "ADD", M(mt, "SUBTRACT", M(mt, "DIVIDE", along, G.PITCH), flow), 40.0))
    swell = mul(mt, WW._ramp(mt, u, 0.0, 0.70), WW._ramp(mt, u, 1.0, 0.76))  # (it falls off ahead of itself and trails behind: which way it goes shows in a still)
    TS.shine(mt, (1.0, 0.27, 0.030), mul(mt, level, WW._mixf(mt, swell, *SWELL), WW._ramp(mt, out, 0.15, 1.0, 1.0, 0.86)))
    come = WW._ramp(mt, M(mt, "SUBTRACT", along, mul(mt, front, tl.WAY * 1.02)), 1.6, 0.0)
    come = M(mt, "MAXIMUM", come, M(mt, "GREATER_THAN", front, 0.999))
    return TS.see_through(mt, mul(mt, WW._ramp(mt, out, 1.0, 0.75), come, TS.attribute(mt, "fade"), WW._ramp(mt, level, 0.0, 0.05), M(mt, "GREATER_THAN", wide, 0.001), 0.88))


def line():
    """A reference line: one thin cool stroke (red: how bright)."""
    mt = R.pbr("Line glow", (0.02, 0.05, 0.06), 0.5)
    return TS.shine(mt, (0.24, 0.78, 1.0), mul(mt, _object_colour(mt)[0], 4.2))


def pulses():
    """The oscillator's output, drawn as it runs: a square wave, its newest edge at the right. The object's colour: how far it has run, how many pulses
    stand in the window (over 8), how bright."""
    mt = R.pbr("Pulse glow", (0.006, 0.006, 0.007), 0.35)
    scroll, dense, level, _ = _object_colour(mt)
    q, h = TS.attribute(mt, "along"), TS.attribute(mt, "across")
    n = mul(mt, dense, 8.0)
    x = M(mt, "FRACT", M(mt, "ADD", M(mt, "ADD", mul(mt, n, M(mt, "SUBTRACT", q, 1.0)), scroll), 20.0))
    duty, top, low, thick = 0.45, 0.80, 0.20, 0.075
    wide = (G.PULSE["u1"] - G.PULSE["u0"]) / (G.PULSE["w1"] - G.PULSE["w0"])  # (the window's shape: a stroke is as thick upright as lying)
    up = M(mt, "LESS_THAN", x, duty)
    bar = WW._ramp(mt, M(mt, "ABSOLUTE", M(mt, "SUBTRACT", h, WW._mixf(mt, up, low, top))), thick + 0.025, thick - 0.015)
    edge = M(mt, "MINIMUM", M(mt, "MINIMUM", x, M(mt, "SUBTRACT", 1.0, x)), M(mt, "ABSOLUTE", M(mt, "SUBTRACT", x, duty)))
    near = mul(mt, M(mt, "DIVIDE", edge, M(mt, "MAXIMUM", n, 0.01)), wide)
    wall = mul(mt, WW._ramp(mt, near, thick + 0.02, thick - 0.015), WW._ramp(mt, M(mt, "ABSOLUTE", M(mt, "SUBTRACT", h, 0.5)), 0.5 * (top - low) + thick + 0.02, 0.5 * (top - low) + thick - 0.01))
    return TS.shine(mt, (1.0, 0.44, 0.06), mul(mt, M(mt, "MAXIMUM", bar, wall), level, 5.0))


def amber_glass():
    """The bulb's thin coat of amber on glass: what is behind it stays clear, tinted; a sheen at its rim; a little of the light inside caught in the coat."""
    mt = R.pbr("Amber glass", (0.80, 0.30, 0.03), 0.06)
    nt = mt.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    clear, gloss, milk, a, b = (nt.nodes.new(k) for k in ("ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeBsdfTranslucent", "ShaderNodeMixShader", "ShaderNodeMixShader"))
    clear.inputs["Color"].default_value = (0.86, 0.54, 0.27, 1)
    gloss.inputs["Color"].default_value, gloss.inputs["Roughness"].default_value = (1.0, 0.95, 0.88, 1), 0.035
    milk.inputs["Color"].default_value = (1.0, 0.42, 0.06, 1)
    rim = nt.nodes.new("ShaderNodeLayerWeight")
    rim.inputs["Blend"].default_value = 0.17
    a.inputs[0].default_value = 0.07
    for x, y in ((clear.outputs[0], a.inputs[1]), (milk.outputs[0], a.inputs[2]), (rim.outputs["Fresnel"], b.inputs[0]), (a.outputs[0], b.inputs[1]), (gloss.outputs[0], b.inputs[2]), (b.outputs[0], out.inputs["Surface"])):
        nt.links.new(x, y)
    return mt


def clear_lens():
    """The clear cover over the arrow's well: what is behind it stays as it is, a sheen on its face, a breath of haze in it that carries the arrow's light
    past its edge."""
    mt = R.pbr("Clear lens", (0.9, 0.9, 0.9), 0.06)
    nt = mt.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    clear, gloss, haze, a, b = (nt.nodes.new(k) for k in ("ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeBsdfTranslucent", "ShaderNodeMixShader", "ShaderNodeMixShader"))
    clear.inputs["Color"].default_value = (0.97, 0.98, 0.97, 1)
    gloss.inputs["Color"].default_value, gloss.inputs["Roughness"].default_value = (1.0, 1.0, 1.0, 1), 0.08
    haze.inputs["Color"].default_value = (0.9, 0.9, 0.9, 1)
    rim = nt.nodes.new("ShaderNodeLayerWeight")
    rim.inputs["Blend"].default_value = 0.10
    a.inputs[0].default_value = HAZE
    for x, y in ((clear.outputs[0], a.inputs[1]), (haze.outputs[0], a.inputs[2]), (rim.outputs["Fresnel"], b.inputs[0]), (a.outputs[0], b.inputs[1]), (gloss.outputs[0], b.inputs[2]), (b.outputs[0], out.inputs["Surface"])):
        nt.links.new(x, y)
    return mt


HAZE = 0.05  # the share of the light the clear lens scatters


# ---------------------------------------------------------------- the rest


def materials() -> dict:
    cast, machined, pbr = TS.cast, TS.machined, R.pbr
    fine, round_ = (300.0, 60.0, 60.0), (30.0, 30.0, 300.0)
    black = lambda name, v=0.012, rough=0.5, **kw: pbr(name, (v, v, 1.04 * v), rough, **kw)  # noqa: E731
    return {
        "can": machined("Can zinc", (0.33, 0.335, 0.34), 0.40, (40.0, 40.0, 40.0)), "sawn can": machined("Sawn can", (0.82, 0.815, 0.80), 0.24, fine), "can inside": machined("Can inside", (0.24, 0.245, 0.25), 0.46, (40.0, 40.0, 40.0)),
        "board": pbr("Solder mask", (0.0085, 0.0125, 0.0115), 0.34, Coat_Weight=0.35, Coat_Roughness=0.12), "tinned": machined("Bare gold plate", (0.74, 0.52, 0.22), 0.30), "silk": pbr("Silk print", (0.46, 0.46, 0.44), 0.6),
        "manganin": machined("Manganin strip", (0.50, 0.355, 0.235), 0.40, (30.0, 420.0, 420.0)), "sawn manganin": machined("Sawn manganin", (0.86, 0.66, 0.46), 0.22, (420.0, 30.0, 30.0)), "bronze": machined("Shunt bronze", (0.52, 0.37, 0.175), 0.34, fine),
        "bolt steel": machined("Bolt steel", (0.60, 0.60, 0.605), 0.24, fine), "lead": pbr("Lead insulation", (0.085, 0.080, 0.072), 0.50), "instrument": black("Instrument case", 0.050, 0.45), "volt paint": pbr("Column paint", (0.78, 0.50, 0.075), 0.48),
        "comparator": machined("Comparator block", (0.150, 0.205, 0.262), 0.40, (60.0, 60.0, 60.0)), "bright alloy": machined("Bright alloy", (0.80, 0.80, 0.79), 0.26, fine), "epoxy": black("Chip epoxy", 0.013, 0.50), "sleeve": pbr("Capacitor sleeve", (0.020, 0.030, 0.052), 0.34),
        "relay iron": machined("Relay iron", (0.38, 0.375, 0.365), 0.36, fine), "copper": machined("Coil copper", (0.66, 0.265, 0.115), 0.27, (30.0, 30.0, 600.0)), "brass": machined("Brass", (0.66, 0.47, 0.19), 0.30), "silver": machined("Contact silver", (0.88, 0.88, 0.87), 0.18, fine),
        "bakelite": pbr("Bakelite", (0.021, 0.017, 0.015), 0.36), "cable": black("Cable", 0.016, 0.46), "cluster": black("Cluster face", 0.0065, 0.62), "cluster rim": black("Cluster rim", 0.022, 0.40), "gauge": black("Gauge face", 0.010, 0.55),
        "black steel": cast("Black steel", (0.030, 0.030, 0.031), 0.52, 0.6, bump=0.30), "nickel": machined("Nickel cap", (0.64, 0.62, 0.58), 0.25, round_), "reflector": machined("Pressed reflector", (0.84, 0.84, 0.835), 0.20, (30.0, 30.0, 30.0), smear=0.05),
        "rail steel": machined("Rail steel", (0.60, 0.60, 0.60), 0.24, round_), "case": black("Battery case", 0.014, 0.52), "case lid": black("Battery lid", 0.070, 0.50), "lead metal": machined("Battery lead", (0.30, 0.30, 0.31), 0.46),
        "panel": black("Dash moulding", 0.017, 0.66), "panel rib": black("Dash rib", 0.011, 0.50), "fuse a": pbr("Fuse red", (0.070, 0.020, 0.016), 0.42), "fuse b": pbr("Fuse ochre", (0.075, 0.052, 0.018), 0.42), "fuse c": pbr("Fuse blue", (0.016, 0.028, 0.046), 0.42),
        "dial white": pbr("Dial white", (0.62, 0.61, 0.57), 0.45), "dial black": black("Dial black", 0.012, 0.45), "dial red": pbr("Dial red", (0.420, 0.050, 0.026), 0.55), "bench": TS.bench_steel(), "floor": SS.floor(),
        "amber glass": amber_glass(), "press": pbr("Press glass", (0.42, 0.44, 0.44), 0.10, Coat_Weight=0.8), "filament": filament(), "trace": trace(), "line": line(), "pulse": pulses(),
        "arrow": lens("Arrow glow", (0.006, 0.060, 0.018), (0.004, 1.0, 0.09), 1.5, rim=0.22, heart=(0.035, 1.0, 0.16)), "lamp": lens("Lamp glow", (0.075, 0.007, 0.005), (1.0, 0.022, 0.004), 1.3), "led": lens("LED glow", (0.42, 0.19, 0.022), (1.0, 0.22, 0.004), 7.0, coat=0.2, rim=0.20, heart=(1.0, 0.50, 0.13)),
        "arrow well": pbr("Arrow well", (0.014, 0.16, 0.036), 0.55), "clear lens": clear_lens(), "led board": pbr("LED substrate", (0.50, 0.49, 0.47), 0.48), "solder": pbr("Solder tin", (0.70, 0.70, 0.69), 0.42, 0.45),
    }


def build_parts(Mt) -> dict:
    out = {}
    for name, ((V, F, fm), part, mats) in G.parts().items():
        if name == "Car body":
            continue
        out[name] = TS.obj(name, np.asarray(V) * K, F, [Mt[m] for m in mats], part, [0] * len(F) if len(mats) == 1 else fm)
    for name, (_, _, marks) in G.traces().items():
        for mark, values in marks.items():
            TS.points_carry(out[name], mark, values)
    for name, away in (("Arrow glyph", G._glyph()[2]), ("LED dies", G._dies()[2])):
        TS.points_carry(out[name], "away", away)
    TS.points_carry(out["Pulse face"], "along", (0.0, 1.0, 1.0, 0.0))
    TS.points_carry(out["Pulse face"], "across", (0.0, 0.0, 1.0, 1.0))
    for n in ("Glass A", "Glass B", "Arrow lens"):
        out[n].visible_shadow = False
    return out


# ---------------------------------------------------------------- light


def lamps(sc) -> dict:
    """The light the filaments give: one small lamp in each bulb (the lens sees the coil, never the lamp), one before the car's lit lamp, and the soft
    one the recap points with."""
    out = {}
    for name, size, colour in (("Bulb A light", 0.012, AMBER), ("Bulb B light", 0.012, AMBER), ("LED light", 0.014, AMBER), ("LED spill", 0.030, AMBER), ("Car lamp light", 0.05, AMBER), ("Pointer", 0.05, (1.0, 0.95, 0.88))):
        d = bpy.data.lights.new(name, "POINT")
        d.shadow_soft_size, d.color, d.energy = size, colour, 0.0
        o = bpy.data.objects.new(name, d)
        o.visible_camera = False
        sc.collection.objects.link(o)
        out[name] = o
    for name, at in (("Bulb A light", G.BULB_A), ("Bulb B light", G.BULB_B)):
        out[name].location = (at[0] * K, (at[1] - 1.0) * K, (G.FIL_Z + 0.4) * K)
    out["LED light"].location = (G.BULB_A[0] * K, (G.BULB_A[1] - 18.0) * K, 36.0 * K)  # (well before the dies: it is their light on what stands round them)
    out["LED spill"].location = (G.BULB_A[0] * K, (G.BULB_A[1] - 15.0) * K, 43.0 * K)  # (and this, much weaker, what they scatter over their own white boards)
    return out


def linked(lamp, objs, only=False):
    """Keeps a lamp's light off these parts, and off nothing else (only: off everything but them)."""
    group = bpy.data.collections.new(f"{lamp.name} links")
    for o in objs:
        group.objects.link(o)
    lamp.light_linking.receiver_collection = group
    for entry in group.collection_objects:
        entry.light_linking.link_state = "INCLUDE" if only else "EXCLUDE"


BULB_W, LED_W, SPILL_W, CAR_W, POINT_W = 0.55, 0.10, 0.012, 22.0, 0.30
CAR_LAMP_OFF = (0.10, 0.24, -0.04)  # metres from the car's lit turn lamp to the light it throws on its bumper and the ground
POINT_AT = {1: G.on_board(27.0, G.SHUNT["w"], 26.0), 2: G.on_board(42.0, G.COMP["w"], 26.0), 3: G.on_board(48.0, 72.0, 26.0)}


def light(ctx, st):
    """This frame's light and every shining object's own numbers (its colour): how hot, how wide, how far."""
    L, objs = ctx["lamps"], ctx["objs"]
    unit = "car" not in st["sets"]
    L["Bulb A light"].data.energy = BULB_W * min(st["glow_a"], 1.2) if unit and "bulb a" in st["sets"] else 0.0
    L["Bulb B light"].data.energy = BULB_W * st["glow_b"] if unit and "bulb b" in st["sets"] else 0.0
    for name, watts in (("LED light", LED_W), ("LED spill", SPILL_W)):
        L[name].data.energy = watts * st["led_on"] * (st["lit"] if "cluster" in st["sets"] else 1.0) if "led" in st["sets"] else 0.0
    L["Car lamp light"].data.energy = 0.0 if unit else CAR_W * st["glow_b"]
    k = st["spot"]
    L["Pointer"].data.energy = POINT_W if k > 0 else 0.0
    if k > 0:
        a = int(min(3, max(1, math.floor(k))))
        b = min(3, a + 1)
        L["Pointer"].location = Vector(POINT_AT[a] * K).lerp(Vector(POINT_AT[b] * K), k - a)
    for o in L.values():
        o.hide_render = o.data.energy <= 0.0
    flow, lit = st["flow"], st["lit"]
    colours = {
        "Filament A": (st["glow_a"], 0, 0, 1), "Filament left": (st["glow_a"], 0, 0, 1), "Filament right": (st["glow_a"], 0, 0, 1), "Filament B": (st["glow_b"], 0, 0, 1), "Arrow glyph": (lit, 0, 0, 1), "Comparator lamp": (st["trip"], 0, 0, 1),
        "LED dies": (st["led_on"] * (lit if "cluster" in st["sets"] else 1.0), 0, 0, 1), "Reference line": (1.0, 0, 0, 1), "Scale line": (1.0, 0, 0, 1), "Pulse face": (st["scroll"], tl.PULSES * st["osc"] / 8.0, 1.0, 1),
    }
    for name in ("Trace in", "Trace strip", "Trace out", "Trace exit"):
        colours[name] = (flow, lit, st["cur"] / sim.TWO_A, st["front"])
    colours["Trace a"], colours["Trace b"] = (flow, lit * (st["cur_a"] > 0), max(0.16, st["cur_a"] / sim.ONE_A), 1.0), (flow, lit, 1.0, 1.0)
    for name in ("Trace loom a", "Trace loom b"):
        colours[name] = (flow, lit * (name[-1] == "b"), 1.0, 1.0)
    for name in ("Trace sense a", "Trace sense b"):
        colours[name] = (flow, st["sense"], 0.8, 1.0)
    for name, c in colours.items():
        objs[name].color = c
    for o in ctx["car_lamps"]:
        o.color = (st["glow_b"], 0, 0, 1)
    dusk = not unit
    ctx["light"]["bg"].inputs["Strength"].default_value = SKY[dusk][0]
    ctx["light"]["tint"].default_value = (*SKY[dusk][1], 1)


SKY = {False: (0.42, (1.0, 0.985, 0.96)), True: (0.30, (1.0, 0.70, 0.50))}  # (how strong, what colour) the same sky lights the bench by day and the yard at dusk


def sky(sc):
    """EP.76's sky, with a tint before its strength: the yard's shot sees it late and low, the bench by day."""
    out = TS.sky(sc, SKY[False][0])
    nt = sc.world.node_tree
    bg = out["bg"]
    env = bg.inputs["Color"].links[0].from_socket
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.inputs[0].default_value = 1.0
    nt.links.new(env, mix.inputs[6])
    nt.links.new(mix.outputs[2], bg.inputs["Color"])
    return dict(out, tint=mix.inputs[7])


# ---------------------------------------------------------------- the garage behind, the car outside


def build_yard(Mt) -> list:
    """The garage round the bench (EP.77's walls and what stands along them), its floor. All of it is scenery: out of focus, never measured."""
    Gm = SS.garage_materials()
    out = [TS.obj(f"Garage {name}", V, F, [Gm[name]], "scenery") for name, (V, F) in SS.garage().items()]
    out.append(TS.obj("Garage floor", np.array([(-12.0, -14.0, 0.0), (12.0, -14.0, 0.0), (12.0, 4.75, 0.0), (-12.0, 4.75, 0.0)]), [(0, 1, 2, 3)], [Mt["floor"]], "scenery"))
    for o in out:
        o.location.z = FLOOR
    return out


def build_car(sc) -> tuple[list, list, Vector]:
    """The parked car, a hatchback of no make (cv_boot_car's coachwork on hubs where its own car had them; no car file is opened): (its objects, its lit lamps,
    where the lit one is in the world).
    The turn lamps of its right side are cut out as objects of their own: the front one works, the rear one is the dead one."""
    at = Vector(G.world("car"))

    def empty(name, loc=(0, 0, 0), parent=None):
        o = bpy.data.objects.new(name, None)
        sc.collection.objects.link(o)
        o.location, o.parent = loc, parent
        return o

    root = empty("Car root", at)
    wheels = {f"{end}_{side}": {"node": empty(f"Hub {end} {side}", (s * CC.HUB_X, y, CC.HUB_Z), root)} for side, s in (("left", -1), ("right", 1)) for end, y in (("front", CC.FRONT_Y), ("rear", CC.REAR_Y))}
    bpy.context.view_layer.update()
    made = CC.build({"root": root, "wheels": wheels, "geom": {}}, CS.car_materials(), CS.car_tyre)["coachwork"]
    glow = lens("Car lamp glow", (0.20, 0.075, 0.015), (1.0, 0.36, 0.03), 60.0)
    lit = []
    for o in made:
        o["part"] = "car"
    amber = next(o for o in made if o.name.startswith("Headlamp amber"))
    amber.data.materials.append(glow)
    right = np.array([p.center.x > 0 for p in amber.data.polygons])
    amber.data.polygons.foreach_set("material_index", right.astype(np.int32))
    lit.append(amber)
    centre = np.array([tuple(p.center) for p in amber.data.polygons])[right].mean(0)
    bpy.context.view_layer.update()  # (until then a new object's world matrix is not its own yet)
    return made, lit, amber.matrix_world @ Vector(centre)


def emitters() -> list[str]:
    """The names of materials that would shine by themselves and are not one of the film's own lights (GLOWS): there is none."""
    out = []
    for mt in bpy.data.materials:
        if mt.name.split(".")[0] in GLOWS:
            continue
        for n in mt.node_tree.nodes if mt.use_nodes else ():
            s = n.inputs.get("Emission Strength")
            if n.type == "EMISSION" or (n.type == "BSDF_PRINCIPLED" and s is not None and (s.is_linked or s.default_value > 0)):
                out.append(mt.name)
    return out
