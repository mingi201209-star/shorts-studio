"""EP.74. The meshes of tanker_geom as Blender objects, their materials and the light.

The light and the colour rule are EP.66's: one real sky with its sun, muted weathered metal, nothing that glows. The surfaces read Poly
Haven's scanned maps (tanker_assets, CC0) through image nodes, box-mapped in the truck's own coordinates, and dirt is laid on where a road
puts it: along the belly, behind the wheels, down from the hatches."""

from __future__ import annotations

import math

import numpy as np

import bpy
from mathutils import Vector

from benchmarks.doorhandle import door_real as R
from benchmarks.wheel_off import wheel_set as WS
from benchmarks.wheel_off import wheel_world as WW

from . import tanker_assets as TA
from . import tanker_geom as G

SKY_TURN = math.radians(0.0)  # set in sky() so that the sun stands where SUN_FROM says
SUN_AT = [0.0, 0.0, 1.0]  # the direction to that sun, once sky() has found it in the picture (the fuel's material asks for it)
SUN_FROM = (-0.80, 0.60)  # over the driver's side, a little ahead: it rakes the cab and looks into the sawn-open tank
_l, M, _n = WS._l, WW._math, WS._n


def tex(mt, name, kind, vec, size, blend=0.25, turn=(0.0, 0.0, 0.0)):
    """A 2K scan box-mapped at size metres a tile."""
    mp = _n(mt, "ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0 / size,) * 3
    mp.inputs["Rotation"].default_value = turn
    _l(mt, vec, mp.inputs["Vector"])
    n = mt.node_tree.nodes.new("ShaderNodeTexImage")
    n.image = bpy.data.images.load(str(TA.PH / "tex" / f"{name}_{kind}_2k.jpg"), check_existing=True)
    n.projection, n.projection_blend = "BOX", blend
    if kind != "diff":
        n.image.colorspace_settings.name = "Non-Color"
    _l(mt, mp.outputs["Vector"], n.inputs["Vector"])
    return n.outputs["Color"]


def mul(mt, *v):
    out = v[0]
    for w in v[1:]:
        out = M(mt, "MULTIPLY", out, w)
    return out


def tint(mt, colour, fac):
    """A constant colour times a value."""
    return WW._mix(mt, fac, (0.0, 0.0, 0.0), colour)


def stretched(mt, co, scale, detail=4.0):
    mp = _n(mt, "ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    _l(mt, co, mp.inputs["Vector"])
    return WW._noise(mt, mp.outputs["Vector"], 1.0, detail)


def finish(mt, colour, rough, metallic=None, normal=None):
    b = R.bsdf(mt)
    for v, name in ((colour, "Base Color"), (rough, "Roughness"), (metallic, "Metallic"), (normal, "Normal")):
        if v is not None:
            if isinstance(v, (int, float)):
                b.inputs[name].default_value = v
            elif isinstance(v, tuple):
                b.inputs[name].default_value = (*v, 1)
            else:
                _l(mt, v, b.inputs[name])
    return mt


ROAD_DIRT = (0.105, 0.086, 0.066)
FUEL_STAIN = (0.040, 0.032, 0.022)


def aluminium(name, tone=(0.80, 0.80, 0.79), lo=0.15, hi=0.34, belly=1.0, streaks=1.0, brushed=(3.0, 160.0, 3.0)):
    """Brushed tank plate: a fine grain rolled round the barrel, a scan's own smears in the gloss, road film low down, fuel runs from
    the hatches and wiped seams."""
    mt = R.pbr(name, tone, 0.25, 1.0)
    co = WW._co(mt)
    xyz = WW._sep(mt, co)
    grain = stretched(mt, co, brushed, 3.0)
    smear = WW._bw(mt, tex(mt, "blue_metal_plate", "rough", co, 2.2))
    dull = WW._ramp(mt, WW._noise(mt, co, 0.8, 5.0, 0.62), 0.32, 0.70)
    r = M(mt, "ADD", WW._ramp(mt, smear, 0.12, 0.60, lo, hi), M(mt, "ADD", mul(mt, dull, 0.09), mul(mt, M(mt, "SUBTRACT", grain, 0.5), 0.16)))
    # film: thick under the belly, thin to the waist, ragged at its upper edge; heavier behind the wheels
    edge = M(mt, "ADD", xyz[2], mul(mt, M(mt, "SUBTRACT", WW._noise(mt, co, 1.6, 7.0, 0.68), 0.5), 1.1))
    film = WW._ramp(mt, edge, G.TZ + 0.18, G.TZ - 0.72, 0.0, 0.78 * belly)
    spat = WW._ramp(mt, WW._noise(mt, co, 21.0, 5.0, 0.7), 0.44, 0.66, 0.45, 1.0)
    film = mul(mt, film, spat)
    # runs: down from each hatch and each ring, broken up along their length
    run = stretched(mt, co, (0.9, 17.0, 0.55), 5.0)
    near = None
    for y in G.HATCH_YS + G.RINGS:
        d = M(mt, "ABSOLUTE", M(mt, "SUBTRACT", xyz[1], y))
        k = WW._ramp(mt, d, 0.62, 0.06)
        near = k if near is None else M(mt, "MAXIMUM", near, k)
    runs = mul(mt, WW._ramp(mt, run, 0.53, 0.68), near, WW._ramp(mt, xyz[2], G.TZ - 0.55, G.TZ + 0.55, 0.25, 1.0), 0.62 * streaks)
    col = WW._mix(mt, dull, tone, tuple(0.88 * v for v in tone))
    col = WW._mix(mt, runs, col, FUEL_STAIN)
    col = WW._mix(mt, film, col, ROAD_DIRT)
    cover = M(mt, "MAXIMUM", runs, film)
    nor = WW._normal_map(mt, tex(mt, "blue_metal_plate", "nor_gl", co, 2.2), 0.16)
    b = finish(mt, col, M(mt, "MINIMUM", M(mt, "ADD", r, mul(mt, cover, 0.42)), 0.95), M(mt, "SUBTRACT", 1.0, mul(mt, cover, 0.92)), WW._bump(mt, grain, 0.10, 0.0004, nor))
    return b


BACKING = 0.40  # how much of the plate behind the fuel turns into that pale backing


def inside(name="Tank inside plate", tone=(0.56, 0.535, 0.505), rough=0.42, stain=0.45, metal=1.0):
    """The unpolished side: mill finish, a faint tide mark and film where fuel has stood (stain: how much of them; the walls carry
    none, so that they stand off the shell). metal under 1: a chalky oxide that lies over the plate and takes light from any side."""
    mt = R.pbr(name, tone, rough, metal)
    co = WW._co(mt)
    xyz = WW._sep(mt, co)
    scan = WW._bw(mt, tex(mt, "rusty_metal_04", "rough", co, 1.7))
    cloud = WW._noise(mt, co, 1.3, 6.0, 0.62)
    lvl = M(mt, "ADD", xyz[2], mul(mt, M(mt, "SUBTRACT", WW._noise(mt, co, 2.2, 5.0), 0.5), 0.10))
    tide = WW._ramp(mt, M(mt, "ABSOLUTE", M(mt, "SUBTRACT", lvl, G.TZ + 0.21)), 0.045, 0.0, 0.0, 0.40 * stain)
    low = WW._ramp(mt, lvl, G.TZ + 0.18, G.TZ - 0.80, 0.0, 0.42 * stain)
    col = WW._mix(mt, WW._ramp(mt, cloud, 0.35, 0.70), tone, tuple(0.80 * v for v in tone))
    col = WW._mix(mt, M(mt, "MAXIMUM", tide, low), col, (0.235, 0.215, 0.185))
    grain = stretched(mt, co, (3.0, 90.0, 3.0), 3.0)
    # under fuel the plate loses its dry glints (liquid fills the brushing): seen through the fuel it is a more even backing, so the
    # body in front of it reads as a liquid and not as brass; half of its own metal and stains stay, or it would read as board
    under = mul(mt, _n(mt, "ShaderNodeLightPath").outputs["Is Transmission Ray"], BACKING)
    col = WW._mix(mt, under, col, (0.88, 0.875, 0.86))
    return finish(mt, col, M(mt, "ADD", WW._ramp(mt, scan, 0.2, 0.8, rough - 0.10, rough + 0.10), mul(mt, M(mt, "SUBTRACT", grain, 0.5), 0.12)), M(mt, "SUBTRACT", metal, mul(mt, under, metal)), WW._bump(mt, cloud, 0.10, 0.004))


def weld():
    mt = R.pbr("Weld bead", (0.62, 0.61, 0.59), 0.42, 1.0)
    co = WW._co(mt)
    heat = WW._ramp(mt, WW._noise(mt, co, 9.0, 4.0), 0.35, 0.7)
    return finish(mt, WW._mix(mt, heat, (0.66, 0.65, 0.63), (0.36, 0.335, 0.30)), WW._ramp(mt, WW._noise(mt, co, 60.0, 3.0), 0.3, 0.7, 0.32, 0.55))


def sawn():
    """The cut edge of the plate: bright, square, fine saw marks."""
    mt = R.pbr("Sawn cut face", (0.86, 0.855, 0.84), 0.34, 1.0)
    co = WW._co(mt)
    return finish(mt, None, WW._ramp(mt, stretched(mt, co, (400.0, 60.0, 60.0), 2.0), 0.3, 0.7, 0.26, 0.46))


def chassis(name="Chassis black", tone=(0.022, 0.022, 0.023), rust=0.5):
    """Black frame paint under road dust, scanned rust coming through at patches."""
    mt = R.pbr(name, tone, 0.5)
    co = WW._co(mt)
    big = WW._noise(mt, co, 2.6, 7.0, 0.66)
    dust = WW._ramp(mt, WW._noise(mt, co, 5.0, 6.0, 0.66), 0.34, 0.72, 0.10, 0.70)
    rk = WW._ramp(mt, big, 0.60, 0.70, 0.0, rust)
    col = WW._mix(mt, dust, tone, tuple(0.70 * v for v in ROAD_DIRT))
    col = WW._mix(mt, rk, col, WW._hsv(mt, tex(mt, "rust_coarse_01", "diff", co, 0.9), s=0.85, v=0.62))
    r = WW._ramp(mt, WW._bw(mt, tex(mt, "rust_coarse_01", "rough", co, 0.9)), 0.2, 0.9, 0.42, 0.88)
    return finish(mt, col, r, None, WW._bump(mt, big, 0.25, 0.002, WW._normal_map(mt, tex(mt, "rust_coarse_01", "nor_gl", co, 0.9), 0.35)))


def cast_rust():
    mt = R.pbr("Cast iron rust", (0.09, 0.05, 0.035), 0.8, 0.35)
    co = WW._co(mt)
    col = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 7.0, 5.0), 0.35, 0.65), WW._hsv(mt, tex(mt, "rust_coarse_01", "diff", co, 0.6), s=0.75, v=0.55), (0.045, 0.042, 0.040))
    return finish(mt, col, WW._ramp(mt, WW._bw(mt, tex(mt, "rust_coarse_01", "rough", co, 0.6)), 0.2, 0.9, 0.5, 0.92), None, WW._normal_map(mt, tex(mt, "rust_coarse_01", "nor_gl", co, 0.6), 0.6))


def tread_plate():
    """The scan's raised pattern as bright aluminium, dirt lying between the bars."""
    mt = R.pbr("Tread plate", (0.55, 0.55, 0.54), 0.36, 0.9)
    co = WW._co(mt)
    grey = WW._bw(mt, tex(mt, "metal_plate", "diff", co, 0.85))
    dirt = WW._ramp(mt, WW._noise(mt, co, 3.1, 6.0, 0.65), 0.38, 0.70, 0.10, 0.75)
    col = WW._mix(mt, dirt, tint(mt, (0.62, 0.62, 0.61), WW._ramp(mt, grey, 0.01, 0.10, 0.55, 1.0)), ROAD_DIRT)
    return finish(mt, col, WW._ramp(mt, WW._bw(mt, tex(mt, "metal_plate", "rough", co, 0.85)), 0.15, 0.75, 0.28, 0.66), M(mt, "SUBTRACT", 0.95, mul(mt, dirt, 0.8)), WW._normal_map(mt, tex(mt, "metal_plate", "nor_gl", co, 0.85), 0.9))


def galvanised(name="Galvanised steel", size=1.6):
    """Zinc gone chalky: the scan's stains, almost all its orange taken out."""
    mt = R.pbr(name, (0.5, 0.5, 0.5), 0.5, 0.75)
    co = WW._co(mt)
    d = tex(mt, "rusty_metal_02", "diff", co, size)
    grey = WW._ramp(mt, WW._bw(mt, d), 0.10, 0.70, 0.24, 0.52)
    rust = WW._ramp(mt, WW._noise(mt, co, 1.7, 7.0, 0.68), 0.64, 0.76, 0.0, 0.55)
    col = WW._mix(mt, rust, tint(mt, (1.0, 1.0, 0.985), grey), WW._hsv(mt, d, s=0.72, v=0.55))
    return finish(mt, col, WW._ramp(mt, WW._bw(mt, tex(mt, "rusty_metal_02", "rough", co, size)), 0.2, 0.9, 0.40, 0.72), M(mt, "SUBTRACT", 0.8, rust), WW._normal_map(mt, tex(mt, "rusty_metal_02", "nor_gl", co, size), 0.4))


def rubber(name="Tyre rubber", dust=0.7, size=1.3):
    mt = R.pbr(name, (0.022, 0.022, 0.0225), 0.72)
    co = WW._co(mt)
    d = WW._hsv(mt, tex(mt, "rubber_tiles", "diff", co, size), s=0.3, v=0.75)
    xyz = WW._sep(mt, co)
    radius = M(mt, "SQRT", M(mt, "ADD", mul(mt, xyz[1], xyz[1]), mul(mt, xyz[2], xyz[2])))
    band = WW._ramp(mt, radius, 0.40, 0.50, 0.75, 0.30) if name == "Tyre rubber" else 0.7
    k = mul(mt, WW._ramp(mt, WW._noise(mt, co, 11.0, 6.0, 0.68), 0.30, 0.72, 0.15, 0.9), band, dust)
    col = WW._mix(mt, k, WW._mix(mt, 0.55, (0.019, 0.019, 0.0195), d), (0.118, 0.104, 0.086))
    mt = finish(mt, col, WW._ramp(mt, WW._bw(mt, tex(mt, "rubber_tiles", "rough", co, size)), 0.2, 0.9, 0.62, 0.90), None, WW._bump(mt, WW._noise(mt, co, 240.0, 3.0), 0.18, 0.0005))
    R.bsdf(mt).inputs["Specular IOR Level"].default_value = 0.35
    return mt


CAB = (0.112, 0.0175, 0.0145)  # an old oxide red, sun-dulled


def cab_paint():
    """Old enamel under a clear coat that still holds the sky; road dust from the sills up, thrown on behind the wheel, washed down in
    streaks."""
    mt = R.pbr("Cab paint oxide red", CAB, 0.30, 0.0, Coat_Weight=1.0, Coat_Roughness=0.035)
    co = WW._co(mt)
    xyz = WW._sep(mt, co)
    fade = WW._ramp(mt, WW._noise(mt, co, 1.1, 6.0, 0.62), 0.30, 0.75)
    col = WW._mix(mt, fade, CAB, tuple(0.72 * v + 0.008 for v in CAB))
    low = M(mt, "ADD", xyz[2], mul(mt, M(mt, "SUBTRACT", WW._noise(mt, co, 3.3, 7.0, 0.7), 0.5), 0.8))
    dirt = mul(mt, WW._ramp(mt, low, 1.42, 0.74, 0.0, 0.85), WW._ramp(mt, WW._noise(mt, co, 30.0, 4.0, 0.7), 0.35, 0.66, 0.55, 1.0))
    streak = mul(mt, WW._ramp(mt, stretched(mt, co, (9.0, 9.0, 0.7), 5.0), 0.52, 0.70), WW._ramp(mt, xyz[2], 1.95, 1.05, 0.0, 0.42))
    film = WW._ramp(mt, WW._bw(mt, tex(mt, "rusty_metal_04", "rough", co, 2.1)), 0.25, 0.85, 0.0, 0.05)
    k = M(mt, "MAXIMUM", M(mt, "MAXIMUM", dirt, streak), film)
    finish(mt, WW._mix(mt, k, col, (0.150, 0.124, 0.096)), M(mt, "ADD", 0.27, mul(mt, k, 0.55)))
    _l(mt, M(mt, "SUBTRACT", 1.0, mul(mt, k, 1.1), True), R.bsdf(mt).inputs["Coat Weight"])
    return mt


def cab_glass():
    """A tinted pane as thin as it is: both its faces mirror the sky, more the flatter one looks along them, and the rest goes straight
    through to the cab behind. Dust lies outside the wipers' sweep and along the rubber."""
    mt = R.pbr("Cab glass", (0.17, 0.155, 0.13), 0.85, 0.0)
    co = WW._co(mt)
    xyz = WW._sep(mt, co)
    d = None
    for s in (-0.46, 0.46):  # two sweeps on the windscreen
        a = M(mt, "SUBTRACT", xyz[0], s)
        c = M(mt, "SUBTRACT", xyz[2], 2.07)
        q = M(mt, "SQRT", M(mt, "ADD", mul(mt, a, a), mul(mt, c, c)))
        d = q if d is None else M(mt, "MINIMUM", d, q)
    swept = WW._ramp(mt, d, 0.56, 0.63, 0.12, 1.0)
    speck = WW._ramp(mt, WW._noise(mt, co, 14.0, 6.0, 0.7), 0.35, 0.85, 0.01, 0.10)
    foot = WW._ramp(mt, M(mt, "ADD", xyz[2], mul(mt, WW._noise(mt, co, 7.0, 5.0), 0.10)), 2.24, 2.07, 0.0, 0.16)
    dust = M(mt, "ADD", mul(mt, swept, speck), foot)
    clear, mirror = _n(mt, "ShaderNodeBsdfTransparent"), _n(mt, "ShaderNodeBsdfGlossy")
    clear.inputs["Color"].default_value = (0.86, 0.89, 0.875, 1)
    mirror.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1)
    mirror.inputs["Roughness"].default_value = 0.012
    fresnel = _n(mt, "ShaderNodeFresnel")
    fresnel.inputs["IOR"].default_value = 1.52
    both = M(mt, "ADD", mul(mt, fresnel.outputs[0], 3.0), 0.05, True)  # (a laminated pane's faces, and the sky's film on them)
    pane, dusty = _n(mt, "ShaderNodeMixShader"), _n(mt, "ShaderNodeMixShader")
    for a, b in ((both, pane.inputs[0]), (clear.outputs[0], pane.inputs[1]), (mirror.outputs[0], pane.inputs[2]),
                 (dust, dusty.inputs[0]), (pane.outputs[0], dusty.inputs[1]), (R.bsdf(mt).outputs[0], dusty.inputs[2])):
        _l(mt, a, b)
    _l(mt, dusty.outputs[0], _output(mt).inputs["Surface"])
    return mt


def _output(mt):
    return next(n for n in mt.node_tree.nodes if n.type == "OUTPUT_MATERIAL")


def lining(name, tone, rough=0.75):
    """Cloth and moulded plastic inside the cab."""
    mt = R.pbr(name, tone, rough)
    co = WW._co(mt)
    k = WW._ramp(mt, WW._noise(mt, co, 6.0, 5.0), 0.3, 0.7)
    return finish(mt, WW._mix(mt, k, tone, tuple(0.7 * v for v in tone)), None, None, WW._bump(mt, WW._noise(mt, co, 180.0, 2.0), 0.2, 0.0006))


def lamp_lens(name, base):
    """An unlit marker lamp: a fluted reflector under coloured plastic."""
    mt = R.pbr(name, base, 0.30, 0.65, Coat_Weight=1.0, Coat_Roughness=0.03)
    co = WW._co(mt)
    xyz = WW._sep(mt, co)
    fl = M(mt, "SINE", mul(mt, xyz[0], 210.0))
    return finish(mt, WW._mix(mt, WW._ramp(mt, fl, -0.6, 0.8), tuple(0.45 * v for v in base), base), None, None, WW._bump(mt, fl, 0.35, 0.002))


def lamp_glass():
    """The clear cover of a headlamp: its bowls and bulbs show behind it, the sky lies on it."""
    mt = R.pbr("Headlamp cover", (0.55, 0.56, 0.56), 0.4)
    clear, mirror, fresnel, pane = _n(mt, "ShaderNodeBsdfTransparent"), _n(mt, "ShaderNodeBsdfGlossy"), _n(mt, "ShaderNodeFresnel"), _n(mt, "ShaderNodeMixShader")
    clear.inputs["Color"].default_value = (0.90, 0.91, 0.90, 1)
    mirror.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1)
    mirror.inputs["Roughness"].default_value = 0.03
    fresnel.inputs["IOR"].default_value = 1.50
    for a, b in ((M(mt, "MULTIPLY", fresnel.outputs[0], 1.8, True), pane.inputs[0]), (clear.outputs[0], pane.inputs[1]), (mirror.outputs[0], pane.inputs[2]), (pane.outputs[0], _output(mt).inputs["Surface"])):
        _l(mt, a, b)
    return mt


FUEL = {"regular": ((1.0, 0.70, 0.02), 1.35, (0.88, 0.52, 0.08), (1.0, 0.80, 0.38), (1.0, 0.96, 0.74), (1.0, 0.64, 0.18), (1.0, 0.76, 0.22)), "diesel": ((0.78, 0.44, 0.02), 1.35, (0.50, 0.21, 0.03), (0.90, 0.56, 0.24), (0.96, 0.82, 0.56), (0.86, 0.46, 0.14), (0.88, 0.52, 0.18))}  # (what a metre lets through, how strongly, the haze's own colour, the line along the pane, what light keeps near the surface and a metre down, the glow under the surface): straw-gold petrol, and a browner diesel
HAZE = 0.045  # of the light at the skin is scattered back: enough for the body to stand off the plate behind on a phone
GLOW = 0.07  # and this much more just under the surface, where the sky's light comes in; it fades with the depth
GLINT, NET = 0.95, 0.06  # the light the skin lets through to the plate behind, and the moving surface's faint net in it
STRAIGHT = 0.10  # what is left of the sky's own sun on its straight way through the fuel: the light really bends there (bent_sun stands in for it), and the straight one drew a hard bright band along the floor
MURK = 0.75  # a metre of fuel takes this much (as an exponent) of that light: the plate darkens evenly toward the bottom
SKY_TINT = (1.0, 0.92, 0.76)  # (blue on amber turns pink: the pane is a warm glass)
SHEEN, SHEEN_MAX, LEAN = 1.9, 0.048, 12.0  # the sky on the pane of the cut: its strength against bare Fresnel, its most (a slanting view would lose the fuel behind the haze), and how far (degrees) the pane leans back to find the clouds


def on_the_cut(mt):
    """1 where the camera itself looks at the fuel through the pane of the saw cut."""
    geo, path = _n(mt, "ShaderNodeNewGeometry"), _n(mt, "ShaderNodeLightPath")
    facing = M(mt, "LESS_THAN", WW._sep(mt, geo.outputs["True Normal"])[0], -0.90)
    near = M(mt, "LESS_THAN", WW._sep(mt, WW._co(mt))[0], G.K.CUT_X + 0.03)
    return mul(mt, facing, near, path.outputs["Is Camera Ray"])


def fuel(kind="regular"):
    """Fuel by its physics as far as a free runner can pay for it: a clear body (IOR 1.43) that swallows blue first, then green, along
    the way the light really takes through it: straw at a thin crest, amber through the full width. The sharp sky lies on top. The
    sun reaches the plate and the walls behind it: what a path tracer without caustics would leave black in there, the skin lets
    straight through for shadow rays, less the deeper they come from, and the body still tints it. The pane of the cut mirrors the
    clouds. A little froth where the solver's surface is torn (the mesh's 'foam' value), and a bright line where the surface meets
    the pane (its 'rim')."""
    through, dense, haze, line, shallow, deep, gold = FUEL[kind]
    mt = R.pbr(f"Fuel {kind}", (1.0, 1.0, 1.0), 0.015, 0.0)
    b = R.bsdf(mt)
    b.inputs["IOR"].default_value = 1.43
    b.inputs["Transmission Weight"].default_value = 1.0
    at = {}
    for name in ("foam", "rim", "depth"):
        at[name] = _n(mt, "ShaderNodeAttribute")
        at[name].attribute_name = name
    # light from the sky dies on its way down: pale straw under the surface, amber at the bottom
    down = at["depth"].outputs["Fac"]
    _l(mt, WW._mix(mt, WW._ramp(mt, down, 0.0, 1.15), shallow, deep), b.inputs["Base Color"])
    foam = WW._ramp(mt, at["foam"].outputs["Fac"], 0.35, 1.0, 0.0, 0.30)
    rim = WW._ramp(mt, at["rim"].outputs["Fac"], 0.1, 1.0, 0.0, 0.42)
    _l(mt, M(mt, "ADD", 0.015, mul(mt, foam, 0.30)), b.inputs["Roughness"])
    milk = _n(mt, "ShaderNodeBsdfDiffuse")
    glow = WW._ramp(mt, down, 0.75, 0.0, 0.0, GLOW)
    _l(mt, WW._mix(mt, rim, WW._mix(mt, foam, WW._mix(mt, WW._ramp(mt, down, 0.0, 0.8), gold, haze), (0.80, 0.66, 0.44)), line), milk.inputs["Color"])
    body, skin, pane = (_n(mt, "ShaderNodeMixShader") for _ in range(3))
    path, clear = _n(mt, "ShaderNodeLightPath"), _n(mt, "ShaderNodeBsdfTransparent")
    # What has bounced off the plate leaves the fuel again untinted: polished metal over a lit amber bath would otherwise mirror it and
    # paint the empty space above it amber too; so would sunlight tinted on its way down to that plate. The lens's own way in tints the body.
    rebound = path.outputs["Is Reflection Ray"]  # ("Is Glossy Ray" is also set on the slightly rough way in)
    # what the moving surface does to the sun: a faint net of brighter light on the plate behind
    clock = _n(mt, "ShaderNodeValue")
    clock.name = clock.label = "Fuel clock"
    net = _n(mt, "ShaderNodeTexNoise", noise_dimensions="4D", Scale=2.2, Detail=0.0, Roughness=0.45, Distortion=0.0)  # (cheap: every shadow ray asks for it)
    _l(mt, WW._co(mt), net.inputs["Vector"])
    _l(mt, clock.outputs[0], net.inputs["W"])
    ridge = WW._ramp(mt, M(mt, "ABSOLUTE", M(mt, "SUBTRACT", net.outputs["Fac"], 0.5)), 0.22, 0.0)
    # (a shadow ray starts on the plate: its length to the skin is its way through the fuel)
    sunk = M(mt, "EXPONENT", mul(mt, M(mt, "MINIMUM", path.outputs["Ray Length"], 2.5), -MURK))
    along = _n(mt, "ShaderNodeVectorMath", operation="DOT_PRODUCT")
    _l(mt, _n(mt, "ShaderNodeNewGeometry").outputs["Incoming"], along.inputs[0])
    along.inputs[1].default_value = tuple(-v for v in SUN_AT)
    sun = WW._ramp(mt, along.outputs["Value"], math.cos(math.radians(16.0)), math.cos(math.radians(7.0)), 1.0, STRAIGHT)
    glint = mul(mt, M(mt, "ADD", GLINT, mul(mt, ridge, NET)), sunk, sun)
    _l(mt, WW._mix(mt, path.outputs["Is Shadow Ray"], (0.96, 0.96, 0.96), glint), clear.inputs["Color"])
    # the clouds on the pane of the cut: a clean gloss by Fresnel, seen by the lens alone
    gloss, fresnel, up = _n(mt, "ShaderNodeBsdfGlossy"), _n(mt, "ShaderNodeFresnel"), _n(mt, "ShaderNodeCombineXYZ")
    gloss.inputs["Color"].default_value = (*SKY_TINT, 1)
    gloss.inputs["Roughness"].default_value = 0.015
    fresnel.inputs["IOR"].default_value = 1.43
    up.inputs[0].default_value, up.inputs[2].default_value = -math.cos(math.radians(LEAN)), math.sin(math.radians(LEAN))
    _l(mt, up.outputs[0], gloss.inputs["Normal"])
    cut = on_the_cut(mt)
    sheen = mul(mt, cut, M(mt, "MINIMUM", M(mt, "MULTIPLY", fresnel.outputs[0], SHEEN), SHEEN_MAX))
    # (the body's own mirror is off there: it drew the far guardrail as a white line straight across the fuel)
    _l(mt, WW._mix(mt, cut, (1.0, 1.0, 1.0), (0.0, 0.0, 0.0)), b.inputs["Specular Tint"])
    for a, c in ((M(mt, "MAXIMUM", M(mt, "ADD", M(mt, "ADD", HAZE, glow), foam), rim), body.inputs[0]), (b.outputs[0], body.inputs[1]), (milk.outputs[0], body.inputs[2]),
                 (sheen, pane.inputs[0]), (body.outputs[0], pane.inputs[1]), (gloss.outputs[0], pane.inputs[2]),
                 (M(mt, "MAXIMUM", path.outputs["Is Shadow Ray"], rebound), skin.inputs[0]), (pane.outputs[0], skin.inputs[1]), (clear.outputs[0], skin.inputs[2])):
        _l(mt, a, c)
    _l(mt, skin.outputs[0], _output(mt).inputs["Surface"])
    soak = _n(mt, "ShaderNodeVolumeAbsorption")
    soak.inputs["Color"].default_value = (*through, 1)
    _l(mt, mul(mt, M(mt, "SUBTRACT", 1.0, M(mt, "MAXIMUM", rebound, path.outputs["Is Shadow Ray"])), dense), soak.inputs["Density"])
    _l(mt, soak.outputs[0], _output(mt).inputs["Volume"])
    return mt


def materials():
    chrome = R.pbr("Chrome", (0.72, 0.72, 0.71), 0.13, 1.0)
    return {"plate": aluminium("Tank plate brushed"), "inside": inside(), "weld": weld(), "sawn": sawn(), "wall": inside("Perforated wall plate", (0.80, 0.80, 0.79), 0.38, 0.0, 0.60),
            "solid": inside("Solid wall plate", (0.66, 0.675, 0.69), 0.40, 0.0, 0.60), "bore": R.pbr("Opening's inside", (0.055, 0.055, 0.057), 0.6, 0.4), "frame": chassis(), "cast": cast_rust(), "tread": tread_plate(), "galv": galvanised(), "rubber": rubber(),
            "flap": rubber("Mud flap rubber", 0.8), "alloy": aluminium("Polished wheel", (0.78, 0.78, 0.77), 0.14, 0.30, 0.0, 0.0, (60.0, 3.0, 3.0)),
            "fitting": aluminium("Cast fitting", (0.62, 0.62, 0.61), 0.30, 0.48, 0.5, 0.0, (5.0, 5.0, 5.0)), "paint": cab_paint(), "glass": cab_glass(), "gasket": R.pbr("Window rubber", (0.014, 0.014, 0.014), 0.55),
            "lines": R.pbr("Shut line shadow", (0.006, 0.006, 0.006), 0.8), "grille": R.pbr("Grille backing", (0.010, 0.010, 0.0105), 0.6), "lamp_glass": lamp_glass(), "reflector": R.pbr("Lamp reflector", (0.84, 0.84, 0.83), 0.10, 1.0), "bulb": R.pbr("Lamp bulb", (0.62, 0.63, 0.63), 0.12, Coat_Weight=1.0),
            "valance": R.pbr("Black valance plastic", (0.020, 0.020, 0.021), 0.58), "chrome": chrome,
            "mirror": R.pbr("Mirror silver", (0.86, 0.87, 0.87), 0.012, 1.0), "trim": lining("Cab lining", (0.340, 0.325, 0.300)), "seat": lining("Seat cloth", (0.260, 0.250, 0.240), 0.9), "amber": lamp_lens("Roof marker lens", (0.290, 0.130, 0.032)),
            "marker": lamp_lens("Tail marker lens", (0.110, 0.010, 0.009)), "hose": R.pbr("Brake hose", (0.020, 0.021, 0.024), 0.42), "regular": fuel("regular"), "diesel": fuel("diesel")}


# ---------------------------------------------------------------- objects


def obj(name, V, F, mats, part, fmat=None, sharp=32.0, normals=None):
    o = WW.quads_obj(name, V, F, mats, part, fmat=fmat)
    if normals is not None:
        o.data.normals_split_custom_set_from_vertices(np.asarray(normals, np.float32))
    elif sharp:
        o.data.set_sharp_from_angle(angle=math.radians(sharp))
    return o


# ---------------------------------------------------------------- the sky


def sun_in(env) -> tuple:
    """(azimuth, elevation) of the brightest spot of the sky's picture, in Blender's own mapping of it."""
    w, h = env.size
    px = np.empty(w * h * env.channels, np.float32)
    env.pixels.foreach_get(px)
    lum = px.reshape(h, w, -1)[:, :, :3].sum(2)
    small = lum[: h // 8 * 8, : w // 8 * 8].reshape(h // 8, 8, w // 8, 8).mean((1, 3))
    j, i = np.unravel_index(np.argmax(small), small.shape)
    u, v = (i + 0.5) / small.shape[1], (j + 0.5) / small.shape[0]
    return (0.5 - u) * 2 * math.pi, (v - 0.5) * math.pi


def bent_sun(sc, elevation, insides, strength=1.5):
    """The sun as it runs on inside the fuel. Its light bends at the clear pane of the cut (by the fuel's 1.43) and so reaches the far
    wall, which straight shadow rays never do: a second, weaker sun along the bent direction that falls on the tank's insides only."""
    e = math.radians(elevation)
    k = math.hypot(*SUN_FROM)
    y, z = SUN_FROM[1] / k * math.cos(e) / 1.43, math.sin(e) / 1.43
    d = bpy.data.lights.new("Sun in the fuel", "SUN")
    d.energy, d.angle, d.color = strength, math.radians(16.0), (1.0, 0.985, 0.965)
    o = bpy.data.objects.new(d.name, d)
    sc.collection.objects.link(o)
    o.rotation_euler = Vector((-math.sqrt(1 - y * y - z * z), y, z)).to_track_quat("Z", "Y").to_euler()
    o["part"] = "fx"
    only_on(o, "Lit through the fuel", insides)
    return o


def only_on(lamp, name, objs):
    """Links a lamp to these objects alone."""
    on = bpy.data.collections.new(name)
    for q in objs:
        on.objects.link(q)
    lamp.light_linking.receiver_collection = on


def sky(sc, strength=0.80):
    """The pinned 4K sky as the world: it lights the set, the lens sees its clouds, and its own sun is the only sun."""
    w = bpy.data.worlds.new("Highway sky")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(TA.PH / f"{TA.SKY}_4k.exr"), check_existing=True)
    az, el = sun_in(env.image)
    turn = math.atan2(SUN_FROM[1], SUN_FROM[0]) - az
    k = math.cos(el) / math.hypot(*SUN_FROM)
    SUN_AT[:] = k * SUN_FROM[0], k * SUN_FROM[1], math.sin(el)
    tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    mp.vector_type = "POINT"
    mp.inputs["Rotation"].default_value = (0.0, 0.0, -turn)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    bg = nt.nodes["Background"]
    bg.inputs["Strength"].default_value = strength
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    return {"bg": bg, "sun_elevation": math.degrees(el), "turn": turn}
