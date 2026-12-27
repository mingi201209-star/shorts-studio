"""EP.75. The materials, the light and how a mesh becomes a Blender object.

The light and the colour rule are EP.66's: one real sky with its sun, muted weathered metal, nothing that glows. The surfaces read Poly
Haven's scanned maps (kingpin_assets, CC0) through image nodes, box-mapped in each part's own coordinates; wear is laid on where the parts
rub (the pin's neck, the jaws' bore, the plate's top) and dirt where a road puts it."""

from __future__ import annotations

import math

import numpy as np

import bpy
from mathutils import Vector

from benchmarks.doorhandle import door_real as R
from benchmarks.wheel_off import wheel_set as WS
from benchmarks.wheel_off import wheel_world as WW

from . import kingpin_assets as TA
from . import kingpin_geom as K

SKY_TURN = math.radians(0.0)  # set in sky() so that the sun stands where SUN_FROM says
SUN_FROM = (-0.80, 0.60)  # over the driver's side, a little ahead: it rakes the cab and looks into the sawn-open coupling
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


GREASE = (0.031, 0.021, 0.012)  # old chassis grease, a dark amber brown
ROAD_DIRT = (0.105, 0.086, 0.066)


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
    mt = finish(mt, col, WW._ramp(mt, WW._bw(mt, tex(mt, "rubber_tiles", "rough", co, size)), 0.2, 0.9, 0.60, 0.86), None, WW._bump(mt, WW._noise(mt, co, 240.0, 3.0), 0.30, 0.0006))
    R.bsdf(mt).inputs["Specular IOR Level"].default_value = 0.35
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
    speck = WW._ramp(mt, WW._noise(mt, co, 14.0, 6.0, 0.7), 0.35, 0.85, 0.02, 0.16)
    foot = WW._ramp(mt, M(mt, "ADD", xyz[2], mul(mt, WW._noise(mt, co, 7.0, 5.0), 0.10)), 2.24, 2.07, 0.0, 0.22)
    dust = M(mt, "ADD", mul(mt, swept, speck), foot)
    clear, mirror = _n(mt, "ShaderNodeBsdfTransparent"), _n(mt, "ShaderNodeBsdfGlossy")
    clear.inputs["Color"].default_value = (0.70, 0.73, 0.71, 1)
    mirror.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1)
    mirror.inputs["Roughness"].default_value = 0.012
    fresnel = _n(mt, "ShaderNodeFresnel")
    fresnel.inputs["IOR"].default_value = 1.52
    both = M(mt, "MULTIPLY", fresnel.outputs[0], 1.9, True)  # (two faces)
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


def lamp_lens(name="Headlamp lens", base=(0.42, 0.43, 0.44)):
    """An unlit lamp: a fluted reflector under clear plastic gone a little yellow."""
    mt = R.pbr(name, base, 0.30, 0.65, Coat_Weight=1.0, Coat_Roughness=0.03)
    co = WW._co(mt)
    xyz = WW._sep(mt, co)
    fl = M(mt, "SINE", mul(mt, xyz[0], 210.0))
    return finish(mt, WW._mix(mt, WW._ramp(mt, fl, -0.6, 0.8), tuple(0.45 * v for v in base), base), None, None, WW._bump(mt, fl, 0.35, 0.002))




def worn_metal(name, tone, lo=0.26, hi=0.46, scale=3.0, dirt=0.35, size=0.35, metal=1.0, dirt_tone=(0.030, 0.021, 0.013), bump=0.12):
    """Bare or oiled steel: a scan's smears in its gloss, a dull cloud, old oil in patches."""
    mt = R.pbr(name, tone, lo, metal)
    co = WW._co(mt)
    smear = WW._bw(mt, tex(mt, "blue_metal_plate", "rough", co, size))
    cloud = WW._noise(mt, co, scale * 4, 5.0, 0.62)
    oil = WW._ramp(mt, WW._noise(mt, co, scale * 7, 6.0, 0.66), 0.50, 0.70, 0.0, dirt)
    col = WW._mix(mt, oil, WW._mix(mt, WW._ramp(mt, cloud, 0.3, 0.7), tone, tuple(0.62 * v for v in tone)), dirt_tone)
    r = M(mt, "ADD", WW._ramp(mt, smear, 0.12, 0.60, lo, hi), mul(mt, cloud, 0.10))
    nor = WW._normal_map(mt, tex(mt, "blue_metal_plate", "nor_gl", co, size), 0.25)
    return finish(mt, col, r, M(mt, "SUBTRACT", metal, mul(mt, oil, 0.8)), WW._bump(mt, cloud, bump, 0.0006, nor))


def sawn():
    """The section's face: bright, square, fine saw marks across it."""
    mt = R.pbr("Sawn cut face", (0.62, 0.61, 0.59), 0.34, 1.0)
    co = WW._co(mt)
    lines = stretched(mt, co, (60.0, 900.0, 60.0), 2.0)
    return finish(mt, WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 14.0, 4.0), 0.35, 0.70), (0.64, 0.63, 0.61), (0.48, 0.47, 0.45)), WW._ramp(mt, lines, 0.3, 0.7, 0.28, 0.48), None, WW._bump(mt, lines, 0.10, 0.0002))


def cast(name="Cast steel", grime=0.75):
    """Sand-cast steel with scanned rust through its paint, black with road oil."""
    mt = R.pbr(name, (0.09, 0.05, 0.035), 0.8, 0.35)
    co = WW._co(mt)
    d1, d2 = WW._hsv(mt, tex(mt, "rust_coarse_01", "diff", co, 0.45), s=0.62, v=0.50), WW._hsv(mt, tex(mt, "rusty_metal_02", "diff", co, 0.8), s=0.50, v=0.42)
    col = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 7.0, 5.0), 0.35, 0.65), d1, d2)
    col = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 11.0, 6.0, 0.66), 0.30, 0.62, 0.15, grime), col, (0.020, 0.018, 0.016))
    r = WW._ramp(mt, WW._bw(mt, tex(mt, "rust_coarse_01", "rough", co, 0.45)), 0.2, 0.9, 0.42, 0.88)
    return finish(mt, col, r, None, WW._bump(mt, WW._noise(mt, co, 420.0, 3.0), 0.22, 0.0005, WW._normal_map(mt, tex(mt, "rust_coarse_01", "nor_gl", co, 0.45), 0.55)))


def greased_plate():
    """The fifth wheel: rough casting below, and on top years of chassis grease: a sticky brown-black film, wet where it was smeared
    last and dull where dust has dried into it, amber and thick in the cut grooves and round the pin. A turning trailer has scraped
    only thin, broken arcs through it, down to dull steel."""
    mt = R.pbr("Greased fifth wheel", (0.045, 0.034, 0.026), 0.8, 0.35, Coat_Roughness=0.16)  # (dark wet chassis grease, not varnished brown)
    co = WW._co(mt)
    xyz = WW._sep(mt, co)
    nz = WW._sep(mt, _n(mt, "ShaderNodeTexCoord").outputs["Normal"])[2]
    under = mul(mt, WW._ramp(mt, nz, 0.90, 0.975), WW._ramp(mt, xyz[2], -0.070, -0.062))  # 1 on the top face and its ramps
    d1 = WW._hsv(mt, tex(mt, "rust_coarse_01", "diff", co, 0.45), s=0.62, v=0.50)
    rust = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 9.0, 6.0, 0.66), 0.30, 0.62, 0.15, 0.80), d1, (0.020, 0.018, 0.016))
    rust_r = WW._ramp(mt, WW._bw(mt, tex(mt, "rust_coarse_01", "rough", co, 0.45)), 0.2, 0.9, 0.42, 0.88)
    r = M(mt, "SQRT", M(mt, "ADD", mul(mt, xyz[0], xyz[0]), mul(mt, xyz[1], xyz[1])))
    groove = None
    for q in (0.165, 0.245, 0.325, 0.405):
        g = WW._ramp(mt, M(mt, "ABSOLUTE", M(mt, "SUBTRACT", r, q)), 0.0062, 0.0040)
        groove = g if groove is None else M(mt, "MAXIMUM", groove, g)
    broad = WW._noise(mt, co, 5.0, 3.0, 0.55)
    gobs = WW._noise(mt, co, 26.0, 3.0, 0.45)  # smooth heaps a finger wide: no grain, nothing that runs one way
    fine = WW._noise(mt, co, 120.0, 4.0, 0.60)

    def swept(per_m, along, warp):
        """Noise drawn out in long arcs round the pin, the way a turning trailer drags over the plate; warped, so that no ring closes."""
        q = _n(mt, "ShaderNodeCombineXYZ")
        for k, v in enumerate((mul(mt, M(mt, "ADD", r, mul(mt, broad, warp)), per_m), mul(mt, M(mt, "DIVIDE", xyz[0], r), along), mul(mt, M(mt, "DIVIDE", xyz[1], r), along))):
            _l(mt, v, q.inputs[k])
        return WW._noise(mt, q.outputs[0], 1.0, 2.0, 0.5)
    collar = WW._ramp(mt, r, 0.135, 0.060)  # (pushed up round the pin)
    film = M(mt, "ADD", mul(mt, gobs, 0.55), mul(mt, broad, 0.45))
    thick = M(mt, "MAXIMUM", WW._ramp(mt, film, 0.43, 0.60), M(mt, "MAXIMUM", groove, mul(mt, collar, 0.8)))
    rubbed = mul(mt, WW._ramp(mt, broad, 0.52, 0.40), WW._ramp(mt, r, 0.52, 0.36), M(mt, "SUBTRACT", 1.0, thick))  # where the film is thin
    bare = mul(mt, WW._ramp(mt, swept(330.0, 1.1, 0.02), 0.62, 0.70), rubbed, 0.60)
    amber = M(mt, "MAXIMUM", mul(mt, groove, 0.9), mul(mt, collar, 0.5))
    grease = WW._mix(mt, WW._ramp(mt, film, 0.36, 0.64), (0.0085, 0.0060, 0.0039), (0.0142, 0.0096, 0.0056))
    grease = WW._mix(mt, amber, grease, (0.0145, 0.0094, 0.0050))
    top = WW._mix(mt, bare, grease, WW._mix(mt, WW._ramp(mt, fine, 0.35, 0.65), (0.150, 0.140, 0.124), (0.080, 0.072, 0.062)))
    smear = swept(38.0, 2.2, 0.10)  # (wiped round by the last trailer: soft, wide, never a hard edge)
    wet = M(mt, "MAXIMUM", WW._ramp(mt, M(mt, "ADD", M(mt, "ADD", mul(mt, broad, 0.35), mul(mt, smear, 0.40)), mul(mt, fine, 0.25)), 0.38, 0.64), mul(mt, amber, 0.8))
    top_r = M(mt, "ADD", WW._ramp(mt, wet, 0.0, 1.0, 0.44, 0.20), mul(mt, M(mt, "SUBTRACT", fine, 0.5), 0.30))
    h = M(mt, "ADD", M(mt, "ADD", mul(mt, thick, WW._ramp(mt, gobs, 0.3, 0.75, 0.30, 0.85)), mul(mt, fine, 0.12)), mul(mt, groove, -1.2))
    nor = _n(mt, "ShaderNodeMix", data_type="VECTOR")
    a = WW._bump(mt, WW._noise(mt, co, 420.0, 3.0), 0.22, 0.0005, WW._normal_map(mt, tex(mt, "rust_coarse_01", "nor_gl", co, 0.45), 0.55))
    b = WW._bump(mt, h, 0.34, 0.0015)  # (a grease film, not a rock face: soft, shallow relief)
    for sock, v in ((nor.inputs[0], under), (nor.inputs[4], a), (nor.inputs[5], b)):
        _l(mt, v, sock)
    finish(mt, WW._mix(mt, under, rust, top), WW._mixf(mt, under, rust_r, top_r), WW._mixf(mt, under, 0.35, mul(mt, bare, 0.95)), nor.outputs[1])
    _l(mt, mul(mt, under, M(mt, "SUBTRACT", 1.0, bare), wet, 0.12), R.bsdf(mt).inputs["Coat Weight"])
    _l(mt, WW._mixf(mt, under, 0.5, WW._mixf(mt, wet, 0.17, 0.44)), R.bsdf(mt).inputs["Specular IOR Level"])  # (dull grease drinks the sky, wet grease shows it)
    _l(mt, WW._mix(mt, under, (1.0, 1.0, 1.0), (1.0, 0.95, 0.88)), R.bsdf(mt).inputs["Specular Tint"])
    return mt


def forged_pin():
    """The kingpin: dark through-hardened forging, faint turning rings, the neck rubbed bright by the jaws, a rim of wear on the head,
    a smear of grease left in the corners."""
    mt = R.pbr("Forged kingpin", (0.15, 0.145, 0.14), 0.36, 1.0)
    co = WW._co(mt)
    xyz = WW._sep(mt, co)
    z = xyz[2]
    a, b = K.NECK_Z
    ragged = M(mt, "ADD", z, mul(mt, M(mt, "SUBTRACT", WW._noise(mt, co, 90.0, 5.0, 0.6), 0.5), 0.006))
    band = mul(mt, WW._ramp(mt, ragged, b + 0.0015, b + 0.0050), WW._ramp(mt, ragged, a - 0.0015, a - 0.0050))
    foot = mul(mt, WW._ramp(mt, M(mt, "ABSOLUTE", M(mt, "SUBTRACT", ragged, -K.PIN_H + 0.0040)), 0.0040, 0.0008), 0.65)
    r = M(mt, "SQRT", M(mt, "ADD", mul(mt, xyz[0], xyz[0]), mul(mt, xyz[1], xyz[1])))
    bright = M(mt, "MAXIMUM", band, mul(mt, foot, WW._ramp(mt, r, 0.030, 0.035)))
    rings = M(mt, "SINE", mul(mt, z, 9200.0))
    scale = WW._noise(mt, co, 46.0, 6.0, 0.64)
    forged = WW._mix(mt, WW._ramp(mt, scale, 0.36, 0.66), (0.105, 0.102, 0.100), (0.205, 0.192, 0.178))
    forged = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 19.0, 6.0, 0.7), 0.60, 0.74, 0.0, 0.55), forged, WW._hsv(mt, tex(mt, "rusty_metal_04", "diff", co, 0.25), s=0.8, v=0.55))
    scratch = stretched(mt, co, (24.0, 24.0, 620.0), 3.0)
    polish = WW._mix(mt, WW._ramp(mt, scratch, 0.35, 0.70), (0.66, 0.645, 0.62), (0.46, 0.445, 0.425))
    corner = M(mt, "MAXIMUM", WW._ramp(mt, M(mt, "ABSOLUTE", M(mt, "SUBTRACT", z, a)), 0.0034, 0.0004), WW._ramp(mt, M(mt, "ABSOLUTE", M(mt, "SUBTRACT", z, b)), 0.0034, 0.0004))
    smear = mul(mt, corner, WW._ramp(mt, WW._noise(mt, co, 60.0, 5.0), 0.40, 0.62), 0.80)
    col = WW._mix(mt, smear, WW._mix(mt, bright, forged, polish), GREASE)
    rough = WW._mixf(mt, bright, WW._ramp(mt, WW._bw(mt, tex(mt, "blue_metal_plate", "rough", co, 0.22)), 0.12, 0.60, 0.30, 0.52), WW._ramp(mt, scratch, 0.3, 0.7, 0.14, 0.27))
    nor = WW._normal_map(mt, tex(mt, "blue_metal_plate", "nor_gl", co, 0.22), 0.35)
    h = M(mt, "ADD", mul(mt, scale, M(mt, "SUBTRACT", 1.0, bright), 1.0), mul(mt, rings, 0.10))
    return finish(mt, col, rough, M(mt, "SUBTRACT", 1.0, smear), WW._bump(mt, h, 0.30, 0.0004, nor))


def jaw_steel():
    """The jaws: a machined casting, its bore polished by the pin, dirt and grease on the flats."""
    mt = R.pbr("Jaw steel", (0.30, 0.29, 0.275), 0.38, 1.0)
    co = WW._co(mt)
    xyz = WW._sep(mt, co)
    r = M(mt, "SQRT", M(mt, "ADD", mul(mt, xyz[0], xyz[0]), mul(mt, xyz[1], xyz[1])))
    bore = WW._ramp(mt, r, 0.0285, 0.0262)
    n = WW._noise(mt, co, 40.0, 6.0, 0.64)
    flat = WW._mix(mt, WW._ramp(mt, n, 0.34, 0.68), (0.50, 0.485, 0.46), (0.33, 0.315, 0.29))
    oil = mul(mt, WW._ramp(mt, WW._noise(mt, co, 23.0, 6.0, 0.68), 0.58, 0.72), M(mt, "SUBTRACT", 1.0, bore), 0.60)
    col = WW._mix(mt, oil, WW._mix(mt, bore, flat, (0.62, 0.605, 0.58)), tuple(0.7 * v for v in GREASE))
    mill = M(mt, "SINE", mul(mt, M(mt, "ADD", xyz[0], mul(mt, xyz[1], 0.6)), 1900.0))
    rough = WW._mixf(mt, bore, WW._ramp(mt, WW._bw(mt, tex(mt, "blue_metal_plate", "rough", co, 0.25)), 0.12, 0.60, 0.26, 0.48), 0.17)
    return finish(mt, col, rough, M(mt, "SUBTRACT", 1.0, mul(mt, oil, 0.9)), WW._bump(mt, M(mt, "ADD", n, mul(mt, mill, 0.12)), 0.20, 0.0004))


def painted(name, tone, wear=0.35, rough=0.42, size=0.5, chip=(0.30, 0.29, 0.275)):
    """Shop paint worn through to steel and rust on what a hand or a shoe reaches."""
    mt = R.pbr(name, tone, rough, 0.0)
    co = WW._co(mt)
    n = WW._noise(mt, co, 26.0, 7.0, 0.70)
    worn = WW._ramp(mt, n, 0.60, 0.68, 0.0, 1.0)
    col = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 6.0, 5.0), 0.35, 0.75, 0.0, 0.5), tone, tuple(0.5 * v + 0.012 for v in tone))
    col = WW._mix(mt, mul(mt, worn, wear * 2), col, WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 50.0, 3.0), 0.4, 0.6), chip, WW._hsv(mt, tex(mt, "rusty_metal_04", "diff", co, size), s=0.8, v=0.7)))
    r = WW._ramp(mt, WW._bw(mt, tex(mt, "rusty_metal_04", "rough", co, size)), 0.2, 0.9, rough - 0.10, rough + 0.28)
    return finish(mt, col, r, mul(mt, worn, 0.7), WW._bump(mt, mul(mt, worn, -1.0), 0.35, 0.0003))


def van_paint():
    """White fleet paint after a few winters: chalky, washed in vertical streaks, grey film rising from the road, rubs along the posts."""
    mt = R.pbr("Van white", (0.56, 0.56, 0.545), 0.36, 0.0, Coat_Weight=0.35, Coat_Roughness=0.12)
    co = WW._co(mt)
    xyz = WW._sep(mt, co)
    fade = WW._ramp(mt, WW._noise(mt, co, 0.7, 6.0, 0.62), 0.30, 0.75)
    col = WW._mix(mt, fade, (0.60, 0.60, 0.585), (0.49, 0.49, 0.47))
    run = stretched(mt, co, (11.0, 11.0, 0.45), 6.0)
    streak = mul(mt, WW._ramp(mt, run, 0.50, 0.72), WW._ramp(mt, xyz[2], 0.2, 2.6, 0.62, 0.20))
    low = M(mt, "ADD", xyz[2], mul(mt, M(mt, "SUBTRACT", WW._noise(mt, co, 2.2, 7.0, 0.7), 0.5), 0.9))
    film = mul(mt, WW._ramp(mt, low, 1.05, 0.05, 0.0, 0.62), WW._ramp(mt, WW._noise(mt, co, 24.0, 4.0, 0.7), 0.32, 0.66, 0.5, 1.0))
    k = M(mt, "MAXIMUM", streak, film)
    rust = mul(mt, WW._ramp(mt, stretched(mt, co, (6.0, 6.0, 0.9), 7.0), 0.665, 0.74), WW._ramp(mt, xyz[2], 1.6, 0.2, 0.15, 0.75))
    col = WW._mix(mt, rust, WW._mix(mt, k, col, (0.170, 0.150, 0.125)), WW._hsv(mt, tex(mt, "rusty_metal_04", "diff", co, 0.8), s=0.75, v=0.70))
    r = M(mt, "ADD", WW._ramp(mt, WW._bw(mt, tex(mt, "rusty_metal_04", "rough", co, 2.1)), 0.25, 0.85, 0.30, 0.46), mul(mt, k, 0.35))
    ripple = WW._noise(mt, co, 1.7, 2.0)  # thin sheet, never quite flat
    finish(mt, col, r, None, WW._bump(mt, ripple, 0.25, 0.010))
    _l(mt, M(mt, "SUBTRACT", 0.35, mul(mt, k, 0.5), True), R.bsdf(mt).inputs["Coat Weight"])
    return mt


CAB = (0.026, 0.043, 0.050)  # a slate blue-green gone flat in the sun


def cab_paint():
    """Old enamel under a clear coat that still holds the sky; road dust from the sills up, washed down in streaks."""
    mt = R.pbr("Cab paint slate", CAB, 0.30, 0.0, Coat_Weight=1.0, Coat_Roughness=0.035)
    co = WW._co(mt)
    xyz = WW._sep(mt, co)
    fade = WW._ramp(mt, WW._noise(mt, co, 1.1, 6.0, 0.62), 0.30, 0.75)
    col = WW._mix(mt, fade, CAB, tuple(0.72 * v + 0.008 for v in CAB))
    low = M(mt, "ADD", xyz[2], mul(mt, M(mt, "SUBTRACT", WW._noise(mt, co, 3.3, 7.0, 0.7), 0.5), 0.8))
    dirt = mul(mt, WW._ramp(mt, low, 1.42, 0.74, 0.0, 0.85), WW._ramp(mt, WW._noise(mt, co, 30.0, 4.0, 0.7), 0.35, 0.66, 0.55, 1.0))
    streak = mul(mt, WW._ramp(mt, stretched(mt, co, (9.0, 9.0, 0.7), 5.0), 0.52, 0.70), WW._ramp(mt, xyz[2], 1.95, 1.05, 0.0, 0.42))
    k = M(mt, "MAXIMUM", dirt, streak)
    finish(mt, WW._mix(mt, k, col, (0.150, 0.124, 0.096)), M(mt, "ADD", 0.27, mul(mt, k, 0.55)))
    _l(mt, M(mt, "SUBTRACT", 1.0, mul(mt, k, 1.1), True), R.bsdf(mt).inputs["Coat Weight"])
    return mt


def wood(name, light, dark, along="y", size=1.0, grime=0.3):
    """Sawn timber: grain drawn out along the board, knots of dirt."""
    mt = R.pbr(name, light, 0.75)
    co = WW._co(mt)
    s = {"y": (38.0 * size, 2.0, 38.0 * size), "x": (2.0, 38.0 * size, 38.0 * size)}[along]
    g = stretched(mt, co, s, 6.0)
    col = WW._mix(mt, WW._ramp(mt, g, 0.32, 0.68), light, dark)
    col = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 3.0, 6.0, 0.66), 0.45, 0.75, 0.0, grime), col, (0.045, 0.036, 0.027))
    return finish(mt, col, WW._ramp(mt, g, 0.3, 0.7, 0.62, 0.86), None, WW._bump(mt, g, 0.25, 0.0010))


def carton():
    mt = R.pbr("Corrugated carton", (0.265, 0.180, 0.105), 0.85)
    co = WW._co(mt)
    n = WW._noise(mt, co, 2.3, 5.0, 0.6)
    col = WW._mix(mt, WW._ramp(mt, n, 0.3, 0.7), (0.285, 0.196, 0.118), (0.205, 0.138, 0.080))
    flute = M(mt, "SINE", mul(mt, WW._sep(mt, co)[1], 900.0))
    return finish(mt, col, 0.84, None, WW._bump(mt, flute, 0.10, 0.0006))


def ceramic():
    """A plain diner mug: thick off-white glaze, a coffee tide on the lip, a dull foot."""
    mt = R.pbr("Diner mug glaze", (0.60, 0.575, 0.52), 0.12, 0.0, Coat_Weight=0.6, Coat_Roughness=0.04)
    co = WW._co(mt)
    z = WW._sep(mt, co)[2]
    band = mul(mt, WW._ramp(mt, M(mt, "ABSOLUTE", M(mt, "SUBTRACT", z, 0.0795)), 0.0020, 0.0014), 0.75)
    col = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 14.0, 4.0), 0.35, 0.7), (0.62, 0.595, 0.54), (0.55, 0.52, 0.46))
    col = WW._mix(mt, band, col, (0.060, 0.075, 0.070))
    foot = WW._ramp(mt, z, 0.0016, 0.0006)
    return finish(mt, WW._mix(mt, foot, col, (0.42, 0.36, 0.28)), WW._mixf(mt, foot, WW._ramp(mt, WW._noise(mt, co, 30.0, 4.0), 0.3, 0.7, 0.08, 0.20), 0.8), None, WW._bump(mt, WW._noise(mt, co, 22.0, 2.0), 0.05, 0.0010))


def leather():
    """A dark mechanic's work glove: a matte charcoal knit back and cuff, a darker matte nitrile palm and fingers (no coat, no
    sheen), a ribbed cuff band in its own dull olive-grey webbing, soft scuffs at the knuckles."""
    back_t, palm_t, worn_t, band_t = (0.030, 0.031, 0.033), (0.021, 0.021, 0.023), (0.070, 0.070, 0.070), (0.052, 0.047, 0.036)
    mt = R.pbr("Work glove", back_t, 0.88)
    co = WW._co(mt)
    x, y, z = WW._sep(mt, co)
    n = WW._noise(mt, co, 42.0, 6.0, 0.66)
    knit = WW._mix(mt, WW._ramp(mt, n, 0.30, 0.70), tuple(0.80 * v for v in back_t), tuple(1.16 * v for v in back_t))
    grip = WW._ramp(mt, x, -0.072, -0.032)  # the coated palm and fingers from the knuckles forward
    knuckle = mul(mt, WW._ramp(mt, x, -0.080, -0.050), WW._ramp(mt, x, -0.008, -0.038))
    scuff = mul(mt, WW._ramp(mt, WW._noise(mt, co, 68.0, 5.0, 0.62), 0.56, 0.72), knuckle, 0.15)
    col = WW._mix(mt, grip, knit, palm_t)
    col = WW._mix(mt, scuff, col, worn_t)
    rough = WW._mixf(mt, grip, 0.88, 0.78)
    # the ribbed cuff band (glove x -0.2025 .. -0.1935): a dull olive-grey webbing, matte
    off = M(mt, "ABSOLUTE", M(mt, "ADD", x, 0.198))
    band = WW._ramp(mt, off, 0.0052, 0.0042)
    col = WW._mix(mt, band, col, band_t)
    rough = WW._mixf(mt, band, rough, 0.94)
    nor = WW._bump(mt, WW._noise(mt, co, 340.0, 3.0, 0.6), 0.22, 0.0004, WW._bump(mt, n, 0.28, 0.0014))
    return finish(mt, col, rough, None, nor)


def grease_lump():
    mt = R.pbr("Grease", tuple(1.5 * v for v in GREASE), 0.20, 0.0, Coat_Weight=0.8, Coat_Roughness=0.08, Subsurface_Weight=0.12, Subsurface_Radius=(0.004, 0.002, 0.001))
    co = WW._co(mt)
    n = WW._noise(mt, co, 95.0, 5.0, 0.6)
    return finish(mt, WW._mix(mt, WW._ramp(mt, n, 0.3, 0.7), tuple(0.6 * v for v in GREASE), tuple(1.25 * v for v in GREASE)), WW._ramp(mt, n, 0.3, 0.7, 0.14, 0.34), None, WW._bump(mt, n, 0.35, 0.0025))


def lip_grease_mat():
    """The old grease squeezed flat on the jaws' lip: dark, dry and matte, so a torch leaves a dull brown line and no golden glare."""
    mt = R.pbr("Lip grease", tuple(0.95 * v for v in GREASE), 0.60, 0.0)
    co = WW._co(mt)
    n = WW._noise(mt, co, 95.0, 5.0, 0.6)
    return finish(mt, WW._mix(mt, WW._ramp(mt, n, 0.3, 0.7), tuple(0.55 * v for v in GREASE), tuple(1.0 * v for v in GREASE)), WW._ramp(mt, n, 0.3, 0.7, 0.52, 0.82), None, WW._bump(mt, n, 0.35, 0.0025))


def grease_smear():
    """The plate's own brown-black grease dragged flat over it: at the plate's tone (0.30 of what it read before, when it stood out 55
    against the plate's 30), matte, no coat and low specular so the sky does not turn it grey."""
    mt = R.pbr("Grease smear", tuple(0.30 * v for v in GREASE), 0.72, 0.0, Coat_Weight=0.0, Coat_Roughness=0.50, Specular_IOR_Level=0.22)
    co = WW._co(mt)
    n = WW._noise(mt, co, 62.0, 5.0, 0.62)
    return finish(mt, WW._mix(mt, WW._ramp(mt, n, 0.32, 0.68), tuple(0.20 * v for v in GREASE), tuple(0.36 * v for v in GREASE)), WW._ramp(mt, n, 0.3, 0.7, 0.62, 0.84), None, WW._bump(mt, n, 0.26, 0.0010))


def _lens_glow(mt, strength):
    """Warm white glow seen by the camera only, driven by the timeline's Lens glow value (0 off, 1 on): the torch's lens rim and glass
    read as lit from the click on, while the BSDF stays the dark anodised metal to every other ray (no light spills on the trailer's underside)."""
    b = R.bsdf(mt)
    em = _n(mt, "ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.90, 0.72, 1.0)
    v = _n(mt, "ShaderNodeValue")
    v.name = v.label = "Lens glow"
    v.outputs[0].default_value = 0.0
    _l(mt, M(mt, "MULTIPLY", v.outputs[0], strength), em.inputs["Strength"])
    lp, mix = _n(mt, "ShaderNodeLightPath"), _n(mt, "ShaderNodeMixShader")
    _l(mt, lp.outputs["Is Camera Ray"], mix.inputs[0])
    _l(mt, b.outputs[0], mix.inputs[1])
    _l(mt, em.outputs[0], mix.inputs[2])
    _l(mt, mix.outputs[0], _output(mt).inputs["Surface"])
    return mt


def torch_lens():
    """The flashlight's glass: a clear coated lens, brighter than the unlit truck lamps it would otherwise share; its warm white
    emission comes up at the torch's click (Lens glow, E7) and is dark otherwise."""
    return _lens_glow(R.pbr("Torch lens glass", (0.60, 0.575, 0.53), 0.08, 0.0, Coat_Weight=0.85, Coat_Roughness=0.04), 16.0)


def torch_rim():
    """The torch's lens rim (the bezel's front 9 mm): the same anodised aluminium as its body while off; at E7's click the rim
    lights warm white with the lens (Lens glow)."""
    mt = painted("Torch rim", (0.018, 0.018, 0.020), 0.22, 0.34, 0.2, (0.42, 0.42, 0.41))
    return _lens_glow(mt, 20.0)


def see_through(mt, clear, name=None):
    """Lets a share of every ray straight through (clear: a socket). name: a value node driven from the timeline."""
    out = _output(mt)
    link = out.inputs["Surface"].links[0]
    surface = link.from_socket
    mix, gone = _n(mt, "ShaderNodeMixShader"), _n(mt, "ShaderNodeBsdfTransparent")
    if name:
        v = _n(mt, "ShaderNodeValue")
        v.name = v.label = name
        v.outputs[0].default_value = 0.0
        clear = mul(mt, v.outputs[0], clear)
    _l(mt, clear, mix.inputs[0])
    _l(mt, surface, mix.inputs[1])
    _l(mt, gone.outputs[0], mix.inputs[2])
    _l(mt, mix.outputs[0], out.inputs["Surface"])
    return mt


def edge_on(mt, lo, hi, power_from=0.35, power_to=0.95):
    """lo where a surface faces the lens, hi where it turns away from it."""
    w = _n(mt, "ShaderNodeLayerWeight")
    w.inputs["Blend"].default_value = 0.5
    return WW._ramp(mt, w.outputs["Facing"], power_from, power_to, lo, hi)


def ghostly(mt):
    """An x-ray of itself on demand: faces clear almost wholly, edges keep a trace of their paint."""
    mine = M(mt, "SUBTRACT", 1.0, _n(mt, "ShaderNodeObjectInfo").outputs["Object Index"], True)  # (index 1: another truck's part)
    return see_through(mt, mul(mt, edge_on(mt, 0.975, 0.70), mine), "Ghost")


def plain_ghost(mt):
    """The same clearing without its scans: once a part is mostly gone nobody sees them, and every layer a ray crosses would read them
    again. It still throws its shadow (render_kingpin_film decides which shots keep that)."""
    b = R.bsdf(mt)
    tone = tuple(b.inputs["Base Color"].default_value)[:3]
    q = R.pbr(mt.name + " ghost", tone, 0.35, b.inputs["Metallic"].default_value)
    lit = M(q, "SUBTRACT", 1.0, _n(q, "ShaderNodeLightPath").outputs["Is Shadow Ray"])
    return see_through(q, mul(q, edge_on(q, 0.975, 0.70), lit), "Ghost")


def ghost_mug():
    mt = R.pbr("Ghost mug", (0.70, 0.68, 0.63), 0.25, 0.0)
    v = _n(mt, "ShaderNodeValue")
    v.name = v.label = "Mug"
    keep = mul(mt, v.outputs[0], edge_on(mt, 0.18, 0.70))  # (reads as a clear glass coffee mug: the pin hangs in plain sight inside it)
    return see_through(mt, M(mt, "SUBTRACT", 1.0, keep))


def column():
    """The weight's shade: a soft grey-blue, densest on the plate, gone two metres up."""
    mt = R.pbr("Load column", (0.150, 0.185, 0.225), 0.9)
    co = WW._co(mt)
    z = WW._sep(mt, co)[2]
    v = _n(mt, "ShaderNodeValue")
    v.name = v.label = "Load"
    keep = mul(mt, v.outputs[0], WW._ramp(mt, z, 1.55, 0.0, 0.0, 0.52), WW._ramp(mt, stretched(mt, co, (1.0, 9.0, 0.5), 3.0), 0.25, 0.75, 0.7, 1.0))
    return see_through(mt, M(mt, "SUBTRACT", 1.0, keep))


def thin_air(name, tone, driven, most, scale=9.0):
    """Lit dust: seen only where a lamp or the sun falls on it."""
    mt = R.pbr(name, tone, 1.0)
    co = WW._co(mt)
    v = _n(mt, "ShaderNodeValue")
    v.name = v.label = driven
    keep = mul(mt, v.outputs[0], edge_on(mt, most, 0.0, 0.15, 0.85), WW._ramp(mt, WW._noise(mt, co, scale, 5.0, 0.62), 0.30, 0.72, 0.25, 1.0))
    return see_through(mt, M(mt, "SUBTRACT", 1.0, keep))


GHOSTS = ("frame", "cast", "tread", "galv", "rubber", "flap", "alloy", "fitting", "paint", "glass", "gasket", "lines", "grille", "lens", "chrome", "mirror", "trim", "seat", "amber", "marker", "hose", "van", "rail", "oak", "tape_red", "tape_grey", "skid", "bar", "latch")


def materials():
    steel = (0.42, 0.41, 0.39)
    out = {"frame": chassis(), "cradle": chassis("Cut frame black", rust=0.55), "cast": cast("Cast iron rust"), "bracket": cast("Bracket casting", 0.85), "plate": greased_plate(), "sawn": sawn(), "pin": forged_pin(), "jaw": jaw_steel(), "weld": worn_metal("Weld bead", (0.34, 0.32, 0.29), 0.34, 0.55, 9.0, 0.45, 0.10),
           "machined": worn_metal("Ground steel", (0.52, 0.51, 0.49), 0.20, 0.38, 6.0, 0.35, 0.25), "spring": worn_metal("Spring steel", (0.22, 0.225, 0.235), 0.28, 0.46, 9.0, 0.30, 0.18), "skid": worn_metal("Skid plate", (0.36, 0.33, 0.29), 0.28, 0.50, 2.0, 0.70, 0.6),
           "bar": painted("Release bar paint", (0.235, 0.080, 0.030), 0.42, 0.40, 0.3), "latch": painted("Latch paint", (0.225, 0.165, 0.045), 0.40, 0.45, 0.3), "tread": tread_plate(), "galv": galvanised(), "rubber": rubber(), "flap": rubber("Mud flap rubber", 0.8),
           "alloy": worn_metal("Polished wheel", (0.70, 0.70, 0.69), 0.16, 0.32, 1.2, 0.35, 0.8, dirt_tone=ROAD_DIRT, bump=0.04), "fitting": worn_metal("Cast fitting", (0.56, 0.56, 0.55), 0.30, 0.48, 1.0, 0.45, 0.9, dirt_tone=ROAD_DIRT), "paint": cab_paint(), "glass": cab_glass(),
           "gasket": R.pbr("Window rubber", (0.014, 0.014, 0.014), 0.55), "lines": R.pbr("Shut line shadow", (0.006, 0.006, 0.006), 0.8), "grille": R.pbr("Grille backing", (0.010, 0.010, 0.0105), 0.6), "lens": lamp_lens(), "chrome": R.pbr("Chrome", (0.60, 0.60, 0.59), 0.30, 1.0),
           "mirror": R.pbr("Mirror silver", (0.86, 0.87, 0.87), 0.012, 1.0), "torchlens": torch_lens(), "torchrim": torch_rim(), "trim": lining("Cab lining", (0.085, 0.080, 0.073)), "seat": lining("Seat cloth", (0.060, 0.056, 0.054), 0.9), "amber": lamp_lens("Roof marker lens", (0.290, 0.130, 0.032)),
           "marker": lamp_lens("Tail marker lens", (0.110, 0.010, 0.009)), "hose": R.pbr("Brake hose", (0.020, 0.021, 0.024), 0.42), "van": van_paint(), "rail": worn_metal("Van rail aluminium", (0.50, 0.50, 0.49), 0.30, 0.50, 0.8, 0.55, 1.1, dirt_tone=ROAD_DIRT),
           "tape_red": painted("Conspicuity red", (0.190, 0.022, 0.018), 0.10, 0.34), "tape_grey": painted("Conspicuity grey", (0.42, 0.42, 0.41), 0.10, 0.34), "oak": wood("Oak deck", (0.300, 0.190, 0.095), (0.165, 0.098, 0.047)),
           "pallet": wood("Pallet pine", (0.330, 0.235, 0.135), (0.190, 0.127, 0.070), "x"), "carton": carton(), "carton_tape": R.pbr("Carton tape", (0.290, 0.225, 0.150), 0.32), "ceramic": ceramic(), "ghost_mug": ghost_mug(), "ink": R.pbr("Rule ink", (0.012, 0.012, 0.013), 0.5),
           "leather": leather(), "cloth": lining("Coverall sleeve", (0.040, 0.050, 0.066), 0.92), "anodised": painted("Black anodising", (0.018, 0.018, 0.020), 0.22, 0.34, 0.2, (0.42, 0.42, 0.41)), "grease": grease_lump(), "smear": grease_smear(), "lipgrease": lip_grease_mat(), "chalk": R.pbr("Chalk white", (0.60, 0.585, 0.535), 0.85), "column": column(),
           "beam": thin_air("Dust in the light", (0.62, 0.59, 0.52), "Beam", 0.055, 14.0), "dust": thin_air("Concrete dust", (0.42, 0.385, 0.33), "Dust", 0.10, 11.0)}
    for name in GHOSTS:
        out[name + " ghost"] = plain_ghost(out[name])
        ghostly(out[name])
    return out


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
    tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    mp.vector_type = "POINT"
    mp.inputs["Rotation"].default_value = (0.0, 0.0, -turn)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    bg = nt.nodes["Background"]
    bg.inputs["Strength"].default_value = strength
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    return {"bg": bg, "sun_elevation": math.degrees(el), "turn": turn}
