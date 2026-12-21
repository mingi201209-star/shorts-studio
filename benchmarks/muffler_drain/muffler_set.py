"""EP.72. The meshes of muffler_sim as Blender objects, their worn metal, and the road they stand on.

Two sets share one sunlit shoulder of EP.66's highway: the CC0 sedan with its exhaust underneath, and the sectioned can on two steel
saddles (the car hidden). Muted metal, rust, rubber and water only: nothing painted bright, nothing that glows."""

from __future__ import annotations

import numpy as np

import bpy
from mathutils import Matrix, Vector

from benchmarks.brake_vanes import vane_set as VS
from benchmarks.doorhandle import door_real as R
from benchmarks.fuel_breakaway import fuel_set
from benchmarks.open_diff.diff_set import mount_hubs
from benchmarks.wheel_off import wheel_set as WS
from benchmarks.wheel_off import wheel_world as WW

from . import muffler_geom as G
from . import muffler_sim as sim

SUN_FROM, SUN_ELEV = (-0.60, -0.80), 18.0  # low from behind the car's left corner, so it reaches in under the bumper
SUN_COLOUR = (1.0, 0.74, 0.50)
SKY, SUN = 0.75, 6.0  # EP.66's light
SHOULDER_X = -3.35  # the world moves over so the car stands on the paved shoulder


# ---------------------------------------------------------------- materials


def _l(mt, a, b):
    mt.node_tree.links.new(a, b)


def _info(mt):
    """The object's colour as (rust or pH, dirt, -): what muffler_sim.tint gives for the frame."""
    return WW._sep(mt, WS._n(mt, "ShaderNodeObjectInfo").outputs["Color"])


def _stretched(mt, co, scale):
    m = WS._n(mt, "ShaderNodeMapping")
    m.inputs["Scale"].default_value = scale
    _l(mt, co, m.inputs["Vector"])
    return m.outputs["Vector"]


def metal(name, colour, rough, grime=0.35, grain=None, bump=0.12, rust=0.0, metallic=1.0):
    """Worn bare metal: a rolled or brushed grain, a film of road dirt in blotches, rust starting where the dirt sits."""
    mt = R.pbr(name, colour, rough, 1.0)
    b, co = R.bsdf(mt), WW._co(mt)
    fine = WW._noise(mt, _stretched(mt, co, grain or (1, 1, 1)), 900.0 if grain is None else 260.0, 6.0)
    film = WW._ramp(mt, WW._noise(mt, co, 22.0, 7.0, 0.62), 0.42, 0.74, 0.0, grime)
    dirty = WW._mix(mt, film, WW._mix(mt, WW._ramp(mt, fine, 0.3, 0.7, 0.0, 0.35), colour, tuple(0.62 * c for c in colour)), (0.085, 0.068, 0.052))
    if rust:
        spots = WW._ramp(mt, WW._noise(mt, co, 85.0, 9.0, 0.66), 0.60 - 0.12 * rust, 0.74 - 0.12 * rust)
        dirty = WW._mix(mt, spots, dirty, (0.15, 0.066, 0.030))
        _l(mt, WW._mixf(mt, spots, metallic, 0.12), b.inputs["Metallic"])
        film = WW._math(mt, "MAXIMUM", film, spots)
    else:
        _l(mt, WW._mixf(mt, film, metallic, 0.25), b.inputs["Metallic"])
    _l(mt, dirty, b.inputs["Base Color"])
    _l(mt, WW._math(mt, "ADD", WW._mixf(mt, film, rough, 0.82), WW._ramp(mt, fine, 0.3, 0.7, -0.06, 0.08), clamp=True), b.inputs["Roughness"])
    _l(mt, WW._bump(mt, fine, bump, 0.0004), b.inputs["Normal"])
    return mt


def _rust_colour(mt, co):
    """Scale and blooms of iron oxide: near-black scale, brown body, a dull orange dust only in the youngest patches."""
    big, fine = WW._noise(mt, co, 38.0, 9.0, 0.65), WW._noise(mt, co, 420.0, 8.0, 0.7)
    c = WW._mix(mt, WW._ramp(mt, big, 0.34, 0.62), (0.032, 0.018, 0.012), (0.115, 0.052, 0.026))
    return WW._mix(mt, WW._ramp(mt, fine, 0.56, 0.78, 0.0, 0.55), c, (0.23, 0.105, 0.042)), big, fine


def old_steel():
    mt = R.pbr("Rusted through steel", (0.1, 0.05, 0.03), 0.88, 0.12)
    b, co = R.bsdf(mt), WW._co(mt)
    c, big, fine = _rust_colour(mt, co)
    bare = WW._ramp(mt, WW._noise(mt, co, 14.0, 8.0, 0.6), 0.50, 0.68, 0.0, 0.8)  # what is left of the steel's own skin
    scale = WW._ramp(mt, WW._noise(mt, co, 26, 5), 0.36, 0.63, 0.06, 0.64)
    oxide = WW._mix(mt, scale, c, (0.045, 0.038, 0.033))
    _l(mt, WW._mix(mt, bare, oxide, (0.17, 0.16, 0.15)), b.inputs["Base Color"])
    _l(mt, WW._mixf(mt, bare, 0.08, 0.85), b.inputs["Metallic"])
    _l(mt, WW._mixf(mt, bare, 0.92, 0.52), b.inputs["Roughness"])
    _l(mt, WW._bump(mt, WW._math(mt, "ADD", big, WW._math(mt, "MULTIPLY", fine, 0.5)), 0.65, 0.0022), b.inputs["Normal"])
    return mt


def can_steel():
    """Brushed stainless with a faint straw heat tint at the inlet end and road film along its lower half."""
    mt = metal("Brushed stainless can", (0.45, 0.435, 0.41), 0.34, 0.30, (60.0, 1.2, 1.2))
    b, co = R.bsdf(mt), WW._co(mt)
    x = WW._sep(mt, co)
    heat = WW._math(mt, "MULTIPLY", WW._ramp(mt, x[0], -0.05, -0.225), WW._ramp(mt, WW._noise(mt, co, 9.0, 3.0), 0.3, 0.6, 0.35, 0.75))
    src = b.inputs["Base Color"].links[0].from_socket
    tinted = WW._mix(mt, heat, src, (0.33, 0.235, 0.135))
    low = WW._math(mt, "MULTIPLY", WW._ramp(mt, x[2], 0.02, -0.06), WW._ramp(mt, WW._noise(mt, co, 30.0, 8.0, 0.65), 0.42, 0.70, 0.0, 0.5))
    _l(mt, WW._mix(mt, low, tinted, (0.12, 0.098, 0.076)), b.inputs["Base Color"])
    return mt


def inner_steel(exterior=False):
    """The sectioned can's wall: dull rolled steel, rust growing where the water stands (the mesh's own rust map against the frame's
    rust number), pits darkest in the middle."""
    mt = metal("Sectioned can steel", (0.36, 0.345, 0.32), 0.42, 0.16, (40.0, 1.0, 1.0))
    b, co = R.bsdf(mt), WW._co(mt)
    at = WS._n(mt, "ShaderNodeAttribute")
    at.attribute_name = "rust"
    n = WW._noise(mt, co, 120.0, 8.0, 0.66)
    level = WW._math(mt, "ADD", WW._math(mt, "ADD", at.outputs["Fac"], WW._math(mt, "MULTIPLY", _info(mt)[0], 1.15)),
                     WW._math(mt, "MULTIPLY", WW._math(mt, "SUBTRACT", n, 0.5), 0.55))
    mask, pits = WW._ramp(mt, level, 0.95, 1.16), WW._ramp(mt, level, 1.28, 1.62)
    c, big, fine = _rust_colour(mt, co)
    if exterior:
        # The outside is oxidised in flakes, not uniformly black like soot on the inside.
        scale = WW._ramp(mt, WW._noise(mt, co, 205.0, 6.0), 0.34, 0.68, 0.05, 0.75)
        c = WW._mix(mt, scale, c, (0.13, 0.102, 0.077))
    else:
        c = WW._mix(mt, pits, c, (0.020, 0.012, 0.009))
    col, rg, me = (b.inputs[k].links[0].from_socket for k in ("Base Color", "Roughness", "Metallic"))
    # A narrow wet line follows the water height on the inside of the shell.
    z = WW._sep(mt, co)[2]
    depth = WW._math(mt, "MULTIPLY", _info(mt)[2], 0.02)
    level_z = WW._math(mt, "ADD", depth, -G.B + G.WALL)
    delta = WW._math(mt, "SUBTRACT", z, level_z)
    wet = WW._math(mt, "MULTIPLY", WW._ramp(mt, delta, 0.002, 0.0001), WW._ramp(mt, depth, 0.0, 0.001))
    wet = WW._math(mt, "MULTIPLY", wet, WW._ramp(mt, delta, -0.002, -0.0004))
    base = WW._mix(mt, mask, col, c)
    _l(mt, WW._mix(mt, wet, base, (0.32, 0.30, 0.29), "MULTIPLY"), b.inputs["Base Color"])
    _l(mt, WW._mixf(mt, wet, WW._mixf(mt, mask, rg, 0.90), 0.12), b.inputs["Roughness"])
    _l(mt, WW._mixf(mt, mask, me, 0.06), b.inputs["Metallic"])
    _l(mt, WW._bump(mt, WW._math(mt, "MULTIPLY", mask, WW._math(mt, "ADD", big, fine)), 0.55, 0.0015), b.inputs["Normal"])
    return mt


def galvanised():
    """Spangled zinc, dull at the base from grit and oxidised along the rolled ribs."""
    mt = metal("Galvanised sheet", (0.29, 0.30, 0.31), 0.35, 0.28, (1.0, 1.0, 12.0))
    b, co = R.bsdf(mt), WW._co(mt)
    grain = WS._n(mt, "ShaderNodeTexVoronoi", Scale=195.0)
    _l(mt, co, grain.inputs["Vector"])
    flecks = WW._ramp(mt, grain.outputs["Color"], 0.2, 0.8, 0.0, 0.24)
    z = WW._sep(mt, co)[2]
    dust = WW._math(mt, "MULTIPLY", WW._ramp(mt, z, 0.105, 0.015),
                    WW._ramp(mt, WW._noise(mt, co, 56, 6), 0.33, 0.65, 0.14, 0.82))
    col, rough = (b.inputs[k].links[0].from_socket for k in ("Base Color", "Roughness"))
    zinc = WW._mix(mt, flecks, col, (0.52, 0.52, 0.50))
    _l(mt, WW._mix(mt, dust, zinc, (0.085, 0.062, 0.041)), b.inputs["Base Color"])
    _l(mt, WW._mixf(mt, dust, rough, 0.78), b.inputs["Roughness"])
    return mt


def liquid(name, clean, foul=None, rough=0.05):
    """Standing liquid with surface reflections and fine ripples. Transmitted light shows the steel below the surface."""
    mt = R.pbr(name, clean, rough, 0.0)
    b, co = R.bsdf(mt), WW._co(mt)
    b.inputs["IOR"].default_value = 1.33
    silt = WW._noise(mt, co, 46.0, 6.0, 0.6)
    if foul is None:
        _l(mt, WW._mix(mt, WW._ramp(mt, silt, 0.3, 0.7, 0.0, 0.25), clean, tuple(0.8 * c for c in clean)), b.inputs["Base Color"])
    else:
        d = WW._math(mt, "MULTIPLY", _info(mt)[1], WW._ramp(mt, silt, 0.25, 0.75, 0.82, 1.15), clamp=True)
        _l(mt, WW._mix(mt, d, clean, foul), b.inputs["Base Color"])
        _l(mt, WW._mixf(mt, d, 0.05, 0.076), b.inputs["Roughness"])
    if foul is None:
        bump = WW._bump(mt, WW._noise(mt, co, 34.0, 2.0), 0.10, 0.0012)
    else:
        bump = WW._bump(mt, WW._noise(mt, co, 68, 3), 0.08, 0.0011)
        # Keep the reflected surroundings on the exposed skin, not on the submerged return faces.
        up = WW._sep(mt, WS._n(mt, "ShaderNodeNewGeometry").outputs["Normal"])[2]
        _l(mt, WW._ramp(mt, up, 0.5, 0.98, 0, 0.82), b.inputs["Coat Weight"])
        _l(mt, bump, b.inputs["Coat Normal"])
        b.inputs["Coat IOR"].default_value = 2.15
        b.inputs["Coat Roughness"].default_value = 0.063
    _l(mt, bump, b.inputs["Normal"])
    return mt


def wet_asphalt(dry, pavement):
    """The road's own asphalt, its texture pinned to the pavement, darkened and slicked by water."""
    mt = dry.copy()
    mt.name = "Wet asphalt"
    for n in mt.node_tree.nodes:
        if n.bl_idname == "ShaderNodeTexCoord":
            n.object = pavement
    b = R.bsdf(mt)
    col = b.inputs["Base Color"].links[0].from_socket
    _l(mt, WW._mix(mt, 1.0, col, (0.55, 0.55, 0.55), "MULTIPLY"), b.inputs["Base Color"])
    for link in list(b.inputs["Roughness"].links):
        mt.node_tree.links.remove(link)
    # No sharp mirror outline. Keep the asphalt grain in road coordinates as the patch spreads.
    for node in mt.node_tree.nodes:
        if node.bl_idname == "ShaderNodeNormalMap":
            node.space = "WORLD"
            node.inputs["Strength"].default_value = 0.24
        if node.bl_idname == "ShaderNodeBump":
            node.inputs["Strength"].default_value *= 0.28
    b.inputs["Roughness"].default_value = 0.53
    b.inputs["Specular IOR Level"].default_value = 0.19
    radius = WS._n(mt, "ShaderNodeAttribute")
    radius.attribute_name = "wet_radius"
    grit = WW._noise(mt, WW._co(mt), 43, 5)
    edge = WW._math(mt, "ADD", radius.outputs["Fac"], WW._ramp(mt, grit, 0.30, 0.70, -0.055, 0.055))
    soak = WW._ramp(mt, edge, 0.97, 0.66)
    clear = WS._n(mt, "ShaderNodeBsdfTransparent")
    mix = WS._n(mt, "ShaderNodeMixShader")
    output = next(n for n in mt.node_tree.nodes if n.bl_idname == "ShaderNodeOutputMaterial" and n.is_active_output)
    _l(mt, soak, mix.inputs[0])
    _l(mt, clear.outputs[0], mix.inputs[1])
    _l(mt, b.outputs[0], mix.inputs[2])
    _l(mt, mix.outputs[0], output.inputs["Surface"])
    b.inputs["IOR"].default_value = 1.33
    return mt


def vapour():
    """Thin exhaust vapour on a camera-facing card: a soft, broken disc, with a soft translucent core, lit by the sun and the sky."""
    mt = bpy.data.materials.new("Vapour fx")
    mt.use_nodes = True
    nt = mt.node_tree
    nt.nodes.clear()
    co = WS._n(mt, "ShaderNodeTexCoord").outputs["Object"]
    d = WS._n(mt, "ShaderNodeVectorMath", operation="LENGTH")
    _l(mt, co, d.inputs[0])
    rnd = WS._n(mt, "ShaderNodeObjectInfo").outputs["Random"]
    off = WS._n(mt, "ShaderNodeVectorMath", operation="ADD")
    _l(mt, co, off.inputs[0])
    _l(mt, rnd, off.inputs[1])
    edge = WW._ramp(mt, d.outputs["Value"], 0.95, 0.10)
    a = WW._math(mt, "MULTIPLY", WW._math(mt, "MULTIPLY", edge, WW._ramp(mt, WW._noise(mt, off.outputs[0], 1.9, 5.0, 0.6), 0.32, 0.64)), 0.36)
    soft, clear, mix, out = (nt.nodes.new(k) for k in ("ShaderNodeBsdfTranslucent", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeOutputMaterial"))
    soft.inputs["Color"].default_value = (0.82, 0.84, 0.86, 1)
    _l(mt, a, mix.inputs[0])
    _l(mt, clear.outputs[0], mix.inputs[1])
    diffuse = WS._n(mt, "ShaderNodeBsdfDiffuse")
    diffuse.inputs["Color"].default_value = (0.84, 0.86, 0.89, 1)
    scatter = WS._n(mt, "ShaderNodeMixShader")
    scatter.inputs[0].default_value = 0.62
    _l(mt, soft.outputs[0], scatter.inputs[1])
    _l(mt, diffuse.outputs[0], scatter.inputs[2])
    _l(mt, scatter.outputs[0], mix.inputs[2])
    _l(mt, mix.outputs[0], out.inputs["Surface"])
    return mt


def ph_pad():
    mt = R.pbr("pH paper pad", (0.5, 0.42, 0.16), 0.75)
    b = R.bsdf(mt)
    co = WW._co(mt)
    fibre = WW._noise(mt, co, 1700, 6)
    stain = WW._noise(mt, co, 290, 5)
    front = WW._math(mt, "ADD", WW._ramp(mt, WW._sep(mt, co)[2], -0.061, -0.026, 0.05, 0.83),
                     WW._ramp(mt, stain, 0.3, 0.7, -0.15, 0.15))
    wick = WW._ramp(mt, WW._math(mt, "SUBTRACT", _info(mt)[0], front), -0.09, 0.16)
    blotch = WW._mix(mt, stain, (0.20, 0.056, 0.038), (0.35, 0.134, 0.090))
    dye = WW._mix(mt, wick, (0.49, 0.40, 0.18), blotch)
    _l(mt, WW._mix(mt, fibre, dye, (0.60, 0.58, 0.55), "MULTIPLY"), b.inputs["Base Color"])
    _l(mt, WW._bump(mt, fibre, 0.2, 0.00013), b.inputs["Normal"])
    return mt


def cedar(cut):
    mt = R.pbr("Pared cedar" if cut else "Oiled pencil", (0.24, 0.13, 0.065), 0.67 if cut else 0.48)
    b = R.bsdf(mt)
    fibres = WW._noise(mt, _stretched(mt, WW._co(mt), (0.055, 1.0, 1.0)), 2300, 4)
    shades = ((0.19, 0.086, 0.035), (0.52, 0.34, 0.18)) if cut else ((0.067, 0.037, 0.022), (0.22, 0.106, 0.05))
    _l(mt, WW._mix(mt, WW._ramp(mt, fibres, 0.33, 0.68), *shades), b.inputs["Base Color"])
    _l(mt, WW._bump(mt, fibres, 0.17, 0.00014), b.inputs["Normal"])
    return mt


def rolled_stock():
    """Coarse roll marks across a sheared sheet with a finer longitudinal scratch pattern."""
    mt = R.pbr("Cold rolled gauge steel", (0.26, 0.26, 0.25), 0.34, 0.96)
    b, co = R.bsdf(mt), WW._co(mt)
    streaks = WW._noise(mt, _stretched(mt, co, (0.065, 1, 1)), 660, 4)
    scratch = WW._noise(mt, _stretched(mt, co, (0.034, 1, 1)), 2700, 3)
    wear = WW._ramp(mt, streaks, 0.28, 0.72)
    _l(mt, WW._mix(mt, wear, (0.052, 0.053, 0.052), (0.164, 0.165, 0.160)), b.inputs["Base Color"])
    _l(mt, WW._mixf(mt, wear, 0.35, 0.54), b.inputs["Roughness"])
    relief = WW._math(mt, "ADD", streaks, WW._math(mt, "MULTIPLY", scratch, 0.19))
    _l(mt, WW._bump(mt, relief, 0.20, 0.00016), b.inputs["Normal"])
    return mt


def epoxy():
    """Scored matte paste. The blade leaves long streaks in x and crumbs in the grooves."""
    mt = R.pbr("Pressed exhaust cement", (0.095, 0.092, 0.082), 0.86)
    b, co = R.bsdf(mt), WW._co(mt)
    b.inputs["Specular IOR Level"].default_value = 0.16
    lines = WW._noise(mt, _stretched(mt, co, (0.16, 1, 1)), 1580, 4)
    grooves = WW._ramp(mt, lines, 0.29, 0.69, 0.19, 0.85)
    _l(mt, WW._mix(mt, grooves, (0.043, 0.041, 0.036), (0.102, 0.096, 0.086)), b.inputs["Base Color"])
    grain = WW._math(mt, "MULTIPLY", WW._noise(mt, co, 2800, 3), 0.77)
    _l(mt, WW._bump(mt, WW._math(mt, "ADD", lines, grain), 0.36, 0.00031), b.inputs["Normal"])
    return mt


def materials(W, pavement) -> dict:
    M = {
        "can": can_steel(), "old": old_steel(), "inner": inner_steel(), "flaking": inner_steel(exterior=True),
        "ferrule": metal("Satin tool ferrule", (0.088, 0.083, 0.076), 0.68, 0.42, bump=0.16),
        "blade": metal("Scuffed spring steel", (0.27, 0.28, 0.29), 0.42, 0.26, (1.0, 14.0, 2.0)),
        "lip": metal("Carbon on outlet", (0.056, 0.052, 0.046), 0.68, 0.70, rust=0.15),
        "tear": metal("Torn sheet", (0.22, 0.17, 0.12), 0.65, 0.45, bump=0.31, rust=0.75),
        "soot": metal("Pitted carbon scale", (0.039, 0.040, 0.041), 0.77, 0.56, bump=0.29, rust=0.28, metallic=0.22),
        "pipe": metal("Aluminised pipe", (0.47, 0.465, 0.44), 0.44, 0.45, rust=0.35),
        "weld": metal("Weld bead", (0.20, 0.18, 0.155), 0.46, 0.35, rust=0.55),
        "rod": metal("Hanger steel", (0.105, 0.10, 0.095), 0.52, 0.5, rust=0.45),
        "bare": metal("Bare drilled steel", (0.62, 0.61, 0.58), 0.24, 0.06, (3.0, 3.0, 40.0)),
        "zinc": metal("Zinc plate", (0.38, 0.37, 0.335), 0.40, 0.40, rust=0.30),
        "gauge": rolled_stock(),
        "shear": metal("Exposed sheared edge", (0.48, 0.46, 0.42), 0.28, 0.13, bump=0.048),
        "alu": metal("Aluminised shield", (0.52, 0.52, 0.50), 0.40, 0.40),
        "tube": metal("Perforated tube steel", (0.33, 0.315, 0.29), 0.42, 0.25, rust=0.15),
        "stand": metal("Oxidised saddle steel", (0.13, 0.115, 0.10), 0.62, 0.55, rust=0.50),
        "bit": metal("High speed steel", (0.30, 0.29, 0.27), 0.28, 0.08),
        "chuck": metal("Worn black oxide", (0.14, 0.14, 0.14), 0.36, 0.22),
        "galv": galvanised(),
        "rubber": R.pbr("Hanger rubber", (0.022, 0.021, 0.020), 0.80),
        "dark": R.pbr("Dark recess", (0.012, 0.011, 0.010), 0.85),
        "band0": R.pbr("Cool range", (0.045, 0.119, 0.187), 0.58),
        "band1": R.pbr("Warm range", (0.32, 0.244, 0.121), 0.58),
        "band2": R.pbr("Hot range", (0.26, 0.070, 0.041), 0.58),
        "dialface": R.pbr("Dial card", (0.60, 0.57, 0.49), 0.55),
        "paper": R.pbr("pH paper", (0.64, 0.60, 0.46), 0.82), "pad": ph_pad(),
        "cedar": cedar(False), "wood": cedar(True),
        "lead": R.pbr("Graphite", (0.055, 0.055, 0.06), 0.36, 0.5), "putty": epoxy(),
        "water": liquid("Standing condensate", (0.40, 0.435, 0.445), (0.36, 0.235, 0.145)),
        "clear": liquid("Pail water", (0.092, 0.115, 0.121), rough=0.028), "gas": liquid("Pail gasoline", (0.27, 0.155, 0.049)),
        "drop": R.pbr("Water droplet", (0.97, 0.98, 0.98), 0.0, Transmission_Weight=1.0, IOR=1.33),
        "wet": wet_asphalt(W["shoulder"], pavement), "vapour": vapour(),
    }
    # Let reflections in the zinc show below the moving surface.
    for k, transmission in (("clear", 0.65), ("gas", 0.28), ("water", 0.94)):
        R.bsdf(M[k]).inputs["Transmission Weight"].default_value = transmission
    R.micro(M["rubber"], scale=520, bump=0.16, rough_var=0.2)
    return M


# ---------------------------------------------------------------- the sets


def registration_trim(car):
    """Fit a rolled frame and two recessed fasteners to the rear panel in vehicle coordinates."""
    trim = metal("Blackened plate surround", (0.048, 0.046, 0.043), 0.51, 0.42)
    steel = metal("Plate fasteners", (0.31, 0.30, 0.285), 0.46, 0.42)
    for panel in car["root"].children_recursive:
        if not panel.name.startswith("Blank registration panel") or panel.type != "MESH":
            continue
        pts = np.array([tuple(panel.matrix_world @ Vector(v)) for v in panel.bound_box])
        lo, hi = pts.min(0), pts.max(0)
        if lo[1] >= 0:
            continue
        x, z = ((lo + hi) / 2)[[0, 2]]
        y = lo[1]
        w, h = (hi - lo)[[0, 2]] / 2
        # Shallow pressings on the same backing as the two mounting studs.
        loops = []
        for inset, proud in ((0.002, -0.001), (0.002, 0.003), (0.004, 0.006), (0.010, 0.006), (0.012, 0.002), (0.012, -0.001)):
            a, b = w - inset, h - inset
            rim = G.box((-a, -b, 0), (a, b, 0.001), 0.007)[0]
            loops.append([(x+u, y-proud, z+v) for u, v, k in rim if k == 0])
        frame = G.grid(loops, close_u=True, close_v=True)
        VS.mesh_obj("Pressed registration surround", *frame, [trim], parent=car["body"], part="body")
        for side in (-1, 1):
            at = (x + side * 0.72 * w, y, z + 0.42 * h)
            washer = G.lathe([(0.010, -0.003), (0.011, -0.002), (0.011, 0.001)], axis="y")
            head = G.lathe([(0.006, -0.008), (0.007, -0.007), (0.007, -0.003)], n=6, axis="y")
            VS.mesh_obj("Bolt seat", *G.moved(washer, at), [trim], parent=car["body"], part="body")
            VS.mesh_obj("Plate bolt", *G.moved(head, at), [steel], smooth=False, parent=car["body"], part="body")


def tread(node):
    """Wheel-space grooves and staggered shoulder blocks rotate with the tyre."""
    mt = R.pbr("Dusty touring tyre", (0.044, 0.042, 0.038), 0.81)
    b = R.bsdf(mt)
    coord = WS._n(mt, "ShaderNodeTexCoord")
    coord.object = node
    co = coord.outputs["Object"]
    x, y, z = WW._sep(mt, co)
    width = WW._math(mt, "ABSOLUTE", x)
    theta = WW._math(mt, "ARCTAN2", y, z)
    phase = WW._math(mt, "ADD", WW._math(mt, "MULTIPLY", theta, 54), WW._math(mt, "MULTIPLY", width, 91))
    cross = WW._ramp(mt, WW._math(mt, "COSINE", phase), 0.55, 0.91)
    grooves = WW._math(mt, "MULTIPLY", cross, WW._ramp(mt, width, 0.016, 0.063))
    for rib in (0.019, 0.055):
        dist = WW._math(mt, "ABSOLUTE", WW._math(mt, "SUBTRACT", width, rib))
        grooves = WW._math(mt, "MAXIMUM", grooves, WW._ramp(mt, dist, 0.006, 0.0028))
    grooves = WW._math(mt, "MULTIPLY", grooves, WW._ramp(mt, width, 0.095, 0.076))
    grit = WW._noise(mt, co, 93, 4)
    rubber = WW._mix(mt, grit, (0.029, 0.028, 0.027), (0.078, 0.071, 0.060))
    _l(mt, WW._mix(mt, grooves, rubber, (0.009, 0.009, 0.009)), b.inputs["Base Color"])
    height = WW._math(mt, "SUBTRACT", WW._math(mt, "MULTIPLY", grit, 0.10), grooves)
    _l(mt, WW._bump(mt, height, 0.75, 0.005), b.inputs["Normal"])
    return mt


def sedan(source) -> dict:
    """The pinned CC0 sedan in a dull graphite, its parts tagged, its spindles seated (EP.71's mount)."""
    car = fuel_set.car_load(source)
    paint = R.pbr("Weathered graphite", (0.018, 0.026, 0.032), 0.46, 0.52, Coat_Weight=0.22, Coat_Roughness=0.29)
    R.bsdf(paint).inputs["Specular IOR Level"].default_value = 0.24
    R.micro(paint, scale=380, bump=0.035, rough_var=0.12, smudge=0.10)
    lens = R.pbr("Unlit garnet lens", (0.045, 0.018, 0.015), 0.29, Coat_Weight=0.31,
                 Coat_Roughness=0.18, Transmission_Weight=0.25, IOR=1.49)
    R.bsdf(lens).inputs["Specular IOR Level"].default_value = 0.20
    # Narrow moulded lens flutes deflect the reflection under the clear topcoat.
    grooves = _stretched(lens, WW._co(lens), (16.0, 1.0, 1.0))
    normal = WW._bump(lens, WW._noise(lens, grooves, 14.0, 2.0), 0.24, 0.001)
    _l(lens, normal, R.bsdf(lens).inputs["Normal"])
    replacements = {"blue": paint, "tail": lens, "plate": bpy.data.materials["black"]}
    for o in car["root"].children_recursive:
        if o.type == "MESH":
            o["part"] = "body"
            for slot in o.material_slots:
                if o.name.startswith("Blank registration panel"):
                    slot.material = replacements["plate"]
                elif slot.material and slot.material.name in replacements:
                    slot.material = replacements[slot.material.name]
    for key, w in car["wheels"].items():
        for o in w["node"].children_recursive:
            if o.type == "MESH":
                o["part"] = key
                if "tire" in o.name:
                    o.data = o.data.copy()
                    o.data.materials.clear()
                    o.data.materials.append(tread(w["node"]))
        w["node"].rotation_mode = "QUATERNION"
    registration_trim(car)
    mount_hubs(car)
    return car


def road():
    """EP.66's highway with its shoulder under the car, and a flat square on the same plane for the contact checks (never drawn)."""
    home = WS.empty("World offset", mb=Matrix.Translation((SHOULDER_X, 0, 0)))
    W = WW.build(parent=home, with_trees=False)
    proxy = VS.mesh_obj("Road plane", [(-8, -8, 0), (8, -8, 0), (8, 8, 0), (-8, 8, 0)], [(0, 1, 2, 3)], [W["W"]["shoulder"]], smooth=False, part="road")
    proxy.hide_render = True
    pavement = W["road"]["ours"]["pavement"]
    for o in home.children_recursive:
        if o.type == "MESH":
            o["part"] = "scenery"  # (never measured: the checks use the road plane)
    return W, pavement, proxy


def tint(objs, st) -> None:
    """The numbers the materials read off the object's colour: (rust, dirt, 0)."""
    for o in objs:
        pad = o["part"] == "ph_strip"
        o.color = (float(st["ph"] or 0.0) if pad else st["rust"], st["dirt"], st["depth"] / 0.02, 1.0)


def film_parts(M) -> dict:
    """{name: object} of every mesh in muffler_sim.parts, unparented, each with its part and its rest points."""
    out = {}
    for name, p in sim.parts().items():
        V, F = p["mesh"]
        o = VS.mesh_obj(name, V, F, [M[p["mat"]]], smooth=p["smooth"], part=p["part"])
        o.rotation_mode = "QUATERNION"
        o.hide_render = True
        if name.startswith("cut shell ") and name.split()[-1].isdigit() and name != "cut shell 0":
            # The rim joins the two skins. Leave the open cut plane and end caps alone.
            o.data.materials.append(M["tear"])
            faces = np.asarray(F)
            across = (faces.min(1) < len(V)//2) & (faces.max(1) >= len(V)//2)
            for i in np.flatnonzero(across):
                x, y, z = V[faces[i]].mean(0)
                if abs(x - G.BREACH[0]) < 0.023 and y > 0.001 and z < 0:
                    poly = o.data.polygons[int(i)]
                    poly.material_index = 1
                    poly.use_smooth = False
        if name == "Comparison tab":
            o.data.materials.append(M["shear"])
            o.data.materials.append(M["soot"])
            # Leave the drill wall dark and catch light on the sheared perimeter.
            for poly in o.data.polygons:
                section = poly.index // 96
                if section in (1, 2, 3):
                    poly.material_index = 1
                elif section in (5, 6):
                    poly.material_index = 2
        if name == "Tailpipe":
            # The last annulus joins the outer and inner sweeps. Its worn edge collects carbon.
            o.data.materials.append(M["lip"])
            for poly in o.data.polygons:
                if np.all(V[list(poly.vertices), 1] < -2.0849):
                    poly.material_index = 1
                    poly.use_smooth = False
        if p["mat"] == "wet":
            at = o.data.attributes.new("wet_radius", "FLOAT", "POINT")
            at.data.foreach_set("value", np.repeat(G.WET_RADII, len(V) // len(G.WET_RADII)).astype(np.float32))
        if p["mat"] == "inner":
            at = o.data.attributes.new("rust", "FLOAT", "POINT")
            co = np.empty(3 * len(o.data.vertices))
            o.data.vertices.foreach_get("co", co)
            co = co.reshape(-1, 3)
            # Wick corrosion up the right chamber wall above the standing water.
            x, y, z = co.T
            bloom = np.exp(-((x - 0.14) / 0.050)**2 - ((y - 0.064) / 0.033)**2)
            spread = G.rust_field(x, y) + bloom * (0.46 + 0.09 * np.sin(140*x + 31*y))
            height = np.clip((0.015 - z) / 0.025, 0, 1)
            fade = height**2 * (3 - 2 * height)
            at.data.foreach_set("value", (spread * fade).astype(np.float32))
        if p["part"] in ("fx", "wet", "putty"):
            o.visible_shadow = False
        out[name] = o
    return out


def sky(sc):
    w = WS.world(sc, Vector((*SUN_FROM, 0.0)), sun_elev_deg=SUN_ELEV, strength=SKY, sun_strength=SUN)
    w["sun"].data.color = SUN_COLOUR
    return w
