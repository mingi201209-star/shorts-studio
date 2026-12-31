"""EP.83. The meshes of starter_pinion_geom and starter_pinion_car as Blender objects, their materials, the light and the rooms.

The metals, the braid, the rubber and the saw's faces are the shared detail package's (benchmarks/detail/look: worn where a hand or an oil
film would have been, no wear anywhere else), the workshop is its garage (benchmarks/detail/props), the sky with its one sun is EP.76's
(turbo_set.sky). The housings are really cut (starter_pinion_geom), so a cut face is a face of the mesh and its marks lie still.

What an object's colour says to its material, set by the renderer on every frame:
  red    how far the near half of the housings has gone (the edge runs along the shaft)
  green  how bright the car's headlamps are (a starter's draw dims them once)
  blue   how solid its teeth are (1: teeth; 0: a wheel too fast to be drawn tooth by tooth), or a blur's own strength
  alpha  how solid the car's skin is

Light comes from marks only: the torque, back-drive and current arrows, the dimension line, a gauge's needle; and, declared, from the car's
own headlamps. The warm side of the running engine (6th line) is a lamp the camera does not see, a diagram's glow and no combustion."""

from __future__ import annotations


import bpy
import numpy as np

from benchmarks.detail import look as DL
from benchmarks.detail import params as DP
from benchmarks.detail import props as DD
from benchmarks.doorhandle import door_real as R
from benchmarks.turbocharger import turbo_set as TS
from benchmarks.wheel_off import wheel_world as WW

from . import starter_pinion_car as C
from . import starter_pinion_geom as G
from . import starter_pinion_sim as sim

K = DP.UNIT  # metres a part's millimetre takes on the bench (the detail package's own scale, and starter_pinion_geom's)
if abs(K - G.K) > 1e-12:
    raise ValueError("the bench and the detail materials are not built to one scale")
sky = TS.sky
TORQUE, CURRENT, BACK, LINE, NEEDLE = (1.0, 0.36, 0.030), (0.045, 0.30, 1.0), (1.0, 0.045, 0.022), (1.0, 0.60, 0.16), (1.0, 0.30, 0.035)  # what an arrow's colour means, and the needle's
GLOWS = ("glow torque", "glow current", "glow back", "glow dimension", "glow needle")
CLEARS = tuple(n for n in C.BODY if n != "Car frame")  # what of the car clears away for the look inside; its frame stays, for the engine stands on it
SAWN = dict(steel=(0.60, 0.60, 0.595), cast=(0.655, 0.66, 0.665), copper=(0.86, 0.44, 0.27), brass=(0.84, 0.62, 0.28))


def _steel_light(mt):
    return next(n for n in mt.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def _said(mt):
    """(red, green, blue, alpha) of the object's colour."""
    info = TS._n(mt, "ShaderNodeObjectInfo")
    return (*WW._sep(mt, info.outputs["Color"])[:3], info.outputs["Alpha"])


def _matte(name, tone, rough=0.5, metal=0.0, cloud=0.18, size=22.0, bump=0.0, **kw):
    """What is moulded, pressed or painted, with a hand's worth of unevenness (size: how many clouds a metre)."""
    mt = R.pbr(name, tone, rough, metal, **kw)
    co = WW._co(mt)
    k = WW._noise(mt, co, size, 5.0, 0.62)
    col = WW._mix(mt, WW._ramp(mt, k, 0.32, 0.70), tuple(v * (1 + cloud) for v in tone), tuple(v * (1 - cloud) for v in tone))
    rgh = WW._ramp(mt, k, 0.30, 0.75, max(0.03, rough - 0.07), min(1.0, rough + 0.09))
    normal = WW._bump(mt, WW._noise(mt, co, 40.0 * size, 2.0), bump, 0.0004) if bump else None
    return TS.finish(mt, col, rgh, None, normal)


def _glow(name, colour, strength):
    """A mark that shines by itself: the same colour from every side."""
    return TS.shine(R.pbr(name, (0.0, 0.0, 0.0), 0.6), colour, strength)


def _toothed(mt, root):
    """The body stays; what stands out of it past the radius `root` (mm) is as solid as the object's blue says."""
    x, y, z = WW._sep(mt, WW._co(mt))[:3]
    r = TS.M(mt, "SQRT", TS.M(mt, "ADD", TS.mul(mt, y, y), TS.mul(mt, z, z)))
    _, _, solid, body = _said(mt)
    out = TS.M(mt, "GREATER_THAN", r, root * K)
    return _clear(mt, TS.mul(mt, body, WW._mixf(mt, out, 1.0, solid)))


def _clear(mt, share):
    """Lets what is behind through where share falls short of 1, whichever shader the material ends in."""
    nt = mt.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
    was = out.inputs["Surface"].links[0].from_socket
    mix, through = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeBsdfTransparent")
    for a, b in ((share, mix.inputs[0]), (through.outputs[0], mix.inputs[1]), (was, mix.inputs[2]), (mix.outputs[0], out.inputs["Surface"])):
        nt.links.new(a, b)
    return mt


def _haze(name, tone):
    """Teeth drawn out into a disc: about as much steel as gap, so half of what is behind shows; brighter streaks run round with nothing to follow."""
    mt = R.pbr(name, tone, 0.34, 1.0)
    x, y, z = WW._sep(mt, WW._co(mt))[:3]
    r = TS.M(mt, "SQRT", TS.M(mt, "ADD", TS.mul(mt, y, y), TS.mul(mt, z, z)))
    v = TS._n(mt, "ShaderNodeCombineXYZ")
    TS._l(mt, TS.mul(mt, r, 1.0 / K), v.inputs[0])
    TS._l(mt, TS.mul(mt, x, 0.6 / K), v.inputs[1])
    rings = WW._noise(mt, v.outputs[0], 1.4, 2.0)
    TS.finish(mt, WW._mix(mt, rings, tuple(0.72 * t for t in tone), tuple(1.18 * t for t in tone)))
    return _clear(mt, TS.mul(mt, _said(mt)[2], WW._ramp(mt, rings, 0.25, 0.75, 0.46, 0.66)))


def _swept(mt, first=-262.0, last=24.0):
    """The near half of a housing: gone from its far end up to an edge that runs along the shaft with the object's red."""
    x = WW._sep(mt, WW._co(mt))[0]
    edge = TS.M(mt, "ADD", first * K, TS.mul(mt, _said(mt)[0], (last - first) * K))
    return _clear(mt, TS.M(mt, "GREATER_THAN", x, edge))


def _skin(mt):
    return _clear(mt, _said(mt)[3])


# ---------------------------------------------------------------- the starter, the engine and the bench


def floor():
    """The workshop's concrete, EP.79's: a worn scan, trowelled bays with a joint between them, dry dark blots and wet ones."""
    mt = R.pbr("Workshop floor", (0.20, 0.20, 0.19), 0.75)
    co = WW._co(mt)
    x, y = WW._sep(mt, co)[:2]
    scan = WW._hsv(mt, TS.tex(mt, "concrete_floor_worn_001", "diff", co, 1.5), s=0.55, v=1.05)
    col = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 1.3, 6.0, 0.62), 0.34, 0.70), scan, WW._hsv(mt, scan, s=1.3, v=0.55))
    col = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 5.0, 7.0, 0.70), 0.50, 0.78, 0.0, 0.30), col, (0.17, 0.160, 0.140))
    old = WW._ramp(mt, WW._noise(mt, co, 1.9, 9.0, 0.66, 0.4), 0.44, 0.72)  # soaked in long ago: no edge left
    drip = TS.mul(mt, WW._ramp(mt, WW._noise(mt, co, 3.4, 8.0, 0.62, 0.3), 0.57, 0.71), WW._ramp(mt, WW._noise(mt, co, 21.0, 5.0, 0.6), 0.25, 0.60, 0.45, 1.0))
    col = WW._mix(mt, TS.mul(mt, old, 0.62), col, (0.040, 0.035, 0.030))
    col = WW._mix(mt, TS.mul(mt, drip, 0.88), col, (0.017, 0.0140, 0.0110))
    joint = TS.M(mt, "MAXIMUM", *(WW._ramp(mt, TS.M(mt, "ABSOLUTE", TS.M(mt, "SUBTRACT", TS.M(mt, "FRACT", TS.M(mt, "ADD", TS.mul(mt, v, 1 / 2.4), k)), 0.5)), 0.0030, 0.0012) for v, k in ((x, 0.33), (y, 0.88))))
    col = WW._mix(mt, joint, col, (0.026, 0.024, 0.022))
    rgh = WW._ramp(mt, WW._bw(mt, TS.tex(mt, "concrete_floor_worn_001", "rough", co, 1.5)), 0.1, 0.9, 0.50, 0.86)
    rgh = WW._mixf(mt, drip, WW._mixf(mt, old, rgh, 0.46), 0.24)
    relief = WW._normal_map(mt, TS.tex(mt, "concrete_floor_worn_001", "nor_gl", co, 1.5), 0.55)
    return TS.finish(mt, col, rgh, None, WW._bump(mt, joint, -0.5, 0.004, relief))


def bench_materials() -> dict:
    """What starter_pinion_geom's parts are made of. A named detail material keeps its own wear; the rest get the realism layer's."""
    saw = lambda name, tone: DL.sawn_steel(name, across="z", unit=K, tone=tone)  # noqa: E731
    lathe = lambda name, tone, rough=0.30, **kw: DL.turned_steel(name, axis="x", unit=K, tone=tone, rough=rough, **kw)  # noqa: E731
    sheet = lambda name, tone, **kw: DL.plated_steel(name, unit=K, tone=tone, **kw)  # noqa: E731
    cast = lambda name, tone, rust=0.0, **kw: DL.cast_iron(name, unit=K, tone=tone, rust=rust, **kw)  # noqa: E731
    copper = lambda name, tone, film, metal=DL.aged_bronze: metal(name, axis="x", unit=K, tone=tone, film_tone=film, green=0.0)  # noqa: E731
    dark_film = dict(film_tone=(0.022, 0.021, 0.020))
    m = {
        "cast": cast("Housing aluminium", (0.40, 0.40, 0.405)), "sawn cast": saw("Sawn aluminium", SAWN["cast"]), "case steel": sheet("Case steel, black", (0.060, 0.062, 0.068), **dark_film), "sawn steel": saw("Sawn steel", SAWN["steel"]),
        "ferrite": _matte("Ferrite", (0.050, 0.050, 0.055), 0.52, 0.0, 0.12), "sawn ferrite": _matte("Sawn ferrite", (0.115, 0.115, 0.122), 0.66, 0.0, 0.06), "bearing steel": lathe("Bearing steel", (0.62, 0.62, 0.62), 0.22),
        "plastic": _matte("Moulded plastic", (0.026, 0.026, 0.028), 0.46, bump=0.12), "sawn plastic": _matte("Sawn plastic", (0.088, 0.088, 0.094), 0.70, 0.0, 0.05), "carbon": _matte("Brush carbon", (0.042, 0.040, 0.041), 0.44, 0.25, 0.10, 60.0),
        "spring steel": sheet("Spring steel", (0.43, 0.43, 0.435)), "brass": DL.aged_brass("Brass", axis="x", unit=K), "sawn brass": saw("Sawn brass", SAWN["brass"]),
        "polyamide": _matte("Ivory polyamide", (0.56, 0.515, 0.42), 0.48, 0.0, 0.06, subsurface_weight=0.0), "sawn polyamide": _matte("Sawn polyamide", (0.64, 0.60, 0.505), 0.68, 0.0, 0.04),
        "copper wire": copper("Enamelled copper", (0.66, 0.27, 0.13), (0.24, 0.085, 0.045)), "copper wire dark": copper("Enamelled copper, dark", (0.44, 0.165, 0.085), (0.15, 0.055, 0.032)), "sawn copper": saw("Sawn copper", SAWN["copper"]), "copper": copper("Bare copper", (0.80, 0.39, 0.24), (0.36, 0.15, 0.085), DL.aged_brass),
        "rubber": DL.old_rubber("Boot rubber", unit=K), "braid": DL.braided_hose_material("Cable braid", "nylon", unit=K), "cast plate": cast("Bell housing aluminium", (0.265, 0.265, 0.27), 0.0), "zinc": sheet("Zinc", (0.52, 0.525, 0.53)),
        "tooth steel": _toothed(DL.tempered_steel("Tooth steel", axis="x", field="radial", span=(5.5, 14.5), peak=0.13, unit=K), G.ROOT1 + 0.12), "tooth haze": _haze("Teeth in a blur", (0.50, 0.485, 0.45)),
        "ring steel": _toothed(DL.tempered_steel("Ring steel", axis="x", field="radial", span=(G.ROOT2 - 5.0, G.ROOT2 + 3.0), peak=0.15, unit=K), G.ROOT2 + 0.12), "flywheel iron": lathe("Flywheel iron", (0.225, 0.225, 0.228), 0.38), "shaft steel": lathe("Shaft steel", (0.55, 0.55, 0.55), 0.26),
        "clutch steel": lathe("Clutch steel", (0.30, 0.30, 0.315), 0.32), "pocket steel": lathe("Pocket steel", (0.60, 0.60, 0.60), 0.24), "roller steel": DL.tempered_steel("Roller steel", axis="x", field="radial", span=(0.5, 3.0), peak=0.10, unit=K, tone=(0.70, 0.70, 0.705), rough=0.17), "collar steel": lathe("Collar steel", (0.40, 0.40, 0.405), 0.34), "lever steel": sheet("Lever steel", (0.36, 0.345, 0.30)),
        "plunger iron": lathe("Plunger iron", (0.50, 0.505, 0.515), 0.30), "lamination": lathe("Laminations", (0.255, 0.25, 0.245), 0.42), "lamination blur": lathe("Laminations in a blur", (0.33, 0.255, 0.215), 0.40), "planet steel": lathe("Planet steel", (0.47, 0.47, 0.475), 0.28),
        "sawn race": saw("Sawn race", (0.66, 0.61, 0.50)), "mark": _matte("Paint mark", (0.86, 0.35, 0.030), 0.52, 0.0, 0.04), "rotor plastic": _matte("Rotor plastic", (0.47, 0.44, 0.38), 0.50, 0.0, 0.06), "wire red": _matte("Red wire", (0.40, 0.024, 0.018), 0.42, 0.0, 0.08),
        "cast sweep": _swept(cast("Housing aluminium, near half", (0.40, 0.40, 0.405))), "case sweep": _swept(sheet("Case steel, near half", (0.060, 0.062, 0.068), **dark_film)), "plastic sweep": _swept(_matte("Moulded plastic, near half", (0.026, 0.026, 0.028), 0.46)),
        "block iron": cast("Block iron", (0.150, 0.152, 0.156), 0.22), "head alloy": cast("Head alloy", (0.42, 0.42, 0.425)), "cover black": _matte("Cover plastic", (0.020, 0.020, 0.022), 0.50, 0.0, 0.10, 9.0, 0.2), "pan steel": sheet("Pan steel", (0.062, 0.063, 0.066), **dark_film), "belt": _matte("Belt rubber", (0.022, 0.022, 0.022), 0.72),
        "stand paint": _matte("Stand paint", (0.030, 0.062, 0.088), 0.44, 0.0, 0.16, 7.0), "floor": floor(),
        "dial case": _matte("Dial case", (0.045, 0.047, 0.050), 0.36, 0.55), "dial black": _matte("Dial black", (0.0075, 0.0075, 0.0085), 0.72, 0.0, 0.04), "dial white": _matte("Dial white", (0.80, 0.79, 0.75), 0.62, 0.0, 0.02), "dial red": _matte("Dial red", (0.62, 0.030, 0.018), 0.60, 0.0, 0.02), "dial grey": _matte("Dial grey", (0.115, 0.117, 0.122), 0.66, 0.0, 0.03),
        "paint amber": _matte("Amber paint", (0.95, 0.38, 0.030), 0.56, 0.0, 0.02), "paint red": _matte("Red paint", (0.78, 0.045, 0.022), 0.56, 0.0, 0.02), "paint grey": _matte("Load grey", (0.235, 0.238, 0.250), 0.60, 0.0, 0.03),
        "glow torque": _glow("Mark: torque", TORQUE, 2.1), "glow current": _glow("Mark: current", CURRENT, 2.6), "glow back": _glow("Mark: back-drive", BACK, 2.2), "glow dimension": _glow("Mark: dimension", LINE, 2.4), "glow needle": _glow("Mark: needle", NEEDLE, 2.3),
    }
    return m


# ---------------------------------------------------------------- the car, its driveway and its house


def _paint():
    """Clear coat over a blue base with fine flakes, a little dust low down."""
    mt = R.pbr("Car paint", (0.014, 0.085, 0.185), 0.36, 0.35, coat_weight=1.0, coat_roughness=0.035)
    co = WW._co(mt)
    flake = WW._noise(mt, co, 1400.0, 1.0)
    col = WW._mix(mt, WW._ramp(mt, flake, 0.45, 0.70), (0.010, 0.066, 0.150), (0.022, 0.115, 0.235))
    z = WW._sep(mt, co)[2]
    dust = TS.mul(mt, WW._ramp(mt, z, 0.50, 0.16, 0.0, 0.42), WW._ramp(mt, WW._noise(mt, co, 6.0, 5.0, 0.65), 0.35, 0.75, 0.35, 1.0))
    col = WW._mix(mt, dust, col, (0.155, 0.135, 0.110))
    return _skin(TS.finish(mt, col, WW._mixf(mt, dust, 0.36, 0.72)))


def _ground(name, scan, size, sat=1.0, val=1.0, hue=0.5, cloud=0.30, relief=0.7, rough=None):
    mt = R.pbr(name, (0.2, 0.2, 0.2), 0.88)
    co = WW._co(mt)
    pic = WW._hsv(mt, TS.tex(mt, scan, "diff", co, size), hue, sat, val)
    col = WW._mix(mt, TS.mul(mt, WW._ramp(mt, WW._noise(mt, co, 0.9, 6.0, 0.62), 0.35, 0.70), cloud), pic, WW._hsv(mt, pic, 0.5, 0.9, 0.45))
    rgh = WW._ramp(mt, WW._bw(mt, TS.tex(mt, scan, "rough", co, size)), 0.1, 0.9, 0.62, 0.95) if rough is None else rough
    return TS.finish(mt, col, rgh, None, WW._normal_map(mt, TS.tex(mt, scan, "nor_gl", co, size), relief))


def _render():
    mt = R.pbr("House render", (0.62, 0.58, 0.50), 0.90)
    co = WW._co(mt)
    pic = WW._hsv(mt, TS.tex(mt, "painted_plaster_wall", "diff", co, 2.2), 0.5, 0.55, 1.10)
    col = WW._mix(mt, 0.55, pic, (0.60, 0.555, 0.47))
    return TS.finish(mt, col, None, None, WW._bump(mt, WW._noise(mt, co, 95.0, 5.0, 0.66), 0.32, 0.004))


def _lawn():
    """Short grass from a little way off: the scan's own light and dark, in two greens."""
    mt = R.pbr("Lawn", (0.07, 0.12, 0.03), 0.94)
    co = WW._co(mt)
    light = WW._ramp(mt, WW._bw(mt, TS.tex(mt, "withered_grass", "diff", co, 1.7)), 0.04, 0.34)
    col = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 1.3, 5.0, 0.6), 0.36, 0.66, 0.0, 0.45), WW._mix(mt, light, (0.020, 0.044, 0.008), (0.095, 0.150, 0.034)), WW._mix(mt, light, (0.034, 0.048, 0.012), (0.150, 0.165, 0.052)))
    return TS.finish(mt, col, None, None, WW._normal_map(mt, TS.tex(mt, "withered_grass", "nor_gl", co, 1.7), 0.9))


def _blades():
    mt = R.pbr("Grass blades", (0.07, 0.13, 0.025), 0.55)
    co = WW._co(mt)
    green = WW._mix(mt, WW._noise(mt, co, 210.0, 2.0, 0.5), (0.034, 0.082, 0.012), (0.125, 0.190, 0.040))
    return TS.finish(mt, WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 330.0, 1.0, 0.5), 0.66, 0.74), green, (0.260, 0.225, 0.095)), None, None)


def _hedge():
    mt = R.pbr("Hedge", (0.030, 0.075, 0.016), 0.72)
    co = WW._co(mt)
    leaf = WW._noise(mt, co, 42.0, 3.0, 0.70)
    col = WW._mix(mt, WW._ramp(mt, leaf, 0.40, 0.62), (0.008, 0.020, 0.006), WW._mix(mt, WW._noise(mt, co, 7.0, 3.0), (0.030, 0.085, 0.014), (0.075, 0.130, 0.026)))
    return TS.finish(mt, col, None, None, WW._bump(mt, leaf, 1.0, 0.030))


def _roof():
    mt = R.pbr("Roof tiles", (0.115, 0.056, 0.040), 0.82)
    co = WW._co(mt)
    row = TS.M(mt, "FRACT", TS.mul(mt, WW._sep(mt, co)[2], 1 / 0.17))
    col = WW._mix(mt, WW._noise(mt, co, 9.0, 5.0, 0.7), (0.080, 0.040, 0.031), (0.165, 0.080, 0.052))
    return TS.finish(mt, WW._mix(mt, WW._ramp(mt, row, 0.10, 0.0), col, (0.020, 0.012, 0.010)), None, None, WW._bump(mt, row, 0.6, 0.012))


def _lamp(name, tone, rough, colour, strength):
    """A headlamp's glass or its daylight strip: as bright as the object's green says."""
    mt = R.pbr(name, tone, rough)
    return _skin(TS.shine(mt, colour, TS.mul(mt, _said(mt)[1], strength)))


def car_materials() -> dict:
    return {
        "car paint": _paint(), "car glass": _skin(R.pbr("Car glass", (0.010, 0.012, 0.014), 0.05, 0.0, coat_weight=0.6, coat_roughness=0.02)), "car black": _skin(_matte("Car trim", (0.013, 0.013, 0.014), 0.52, 0.0, 0.10, 30.0)), "car slat": _skin(_matte("Grille slats", (0.030, 0.030, 0.032), 0.34)),
        "car panel": _skin(_matte("Car lower trim", (0.045, 0.045, 0.047), 0.56)), "car seam": _skin(R.pbr("Panel gap", (0.003, 0.003, 0.003), 0.85)), "car lamp house": _skin(R.pbr("Lamp house", (0.045, 0.046, 0.050), 0.16, 0.8)),
        "car lens": _lamp("Car headlamp", (0.55, 0.58, 0.62), 0.10, (1.0, 0.95, 0.86), 9.0), "car strip": _lamp("Car light strip", (0.70, 0.71, 0.72), 0.25, (1.0, 0.98, 0.94), 5.0), "car well": _skin(R.pbr("Wheel well", (0.010, 0.010, 0.010), 0.92)),
        "tyre": _skin(DL.old_rubber("Car tyre", unit=DP.MM)), "alloy": _skin(_matte("Alloy wheel", (0.50, 0.51, 0.53), 0.27, 1.0, 0.05, 18.0)),
        "asphalt": _ground("Driveway asphalt", "asphalt_02", 2.4, 0.85, 1.00, cloud=0.35), "grass": _lawn(), "blades": _blades(), "kerb": _matte("Kerb stone", (0.34, 0.33, 0.31), 0.90, 0.0, 0.16, 14.0, 0.5),
        "render": _render(), "door paint": _matte("Garage door paint", (0.47, 0.485, 0.49), 0.46, 0.0, 0.05, 3.0), "frame white": _matte("White frames", (0.72, 0.715, 0.69), 0.42, 0.0, 0.05, 6.0), "window": R.pbr("House window", (0.020, 0.025, 0.030), 0.04), "roof": _roof(), "door dark": _matte("House door", (0.024, 0.062, 0.045), 0.38, 0.0, 0.08, 5.0), "hedge": _hedge(),
    }


def build_parts(Mt) -> dict:
    """{name: object} of every part of both modules, at the scene's origin until the renderer poses it."""
    out = {}
    for name, ((V, F, slots), part, mats) in G.parts().items():
        ms = [Mt[m] for m in mats]
        if name == "Cable":  # (its weave runs along it: the mesh says where)
            out[name] = DL.obj(name, (V, F), ms, unit=K, slots=slots, uv=G.cable_uv(), part=part)
        else:
            out[name] = TS.obj(name, np.asarray(V, float) * K, F, ms, part, slots)
    for name, ((V, F, slots), part, mats) in C.parts().items():
        out[name] = TS.obj(name, V, F, [Mt[m] for m in mats], part, slots, sharp=26.0)
    return out


def build_garage() -> list:
    """The workshop round the bench, the detail package's own: scenery, out of focus, never measured. (Without its trolley jack: the bright
    handle leaned across the second line of G1's card.)"""
    kit = DD.Kit()
    for name, prop in DD.garage_props():
        if name != "jack":
            kit.put(prop)
    return DD.build(kit=kit)


def warm_lamp(sc):
    """The running engine's warm side (a diagram's glow): a disc of lamp light behind the flywheel that the camera does not see."""
    data = bpy.data.lights.new("Engine glow", "AREA")
    data.shape, data.size, data.color, data.energy = "DISK", 200.0 * K, (1.0, 0.44, 0.14), 0.0
    o = bpy.data.objects.new("Engine glow", data)
    o.visible_camera = o.visible_glossy = False
    sc.collection.objects.link(o)
    return o


GLOW_W = 26.0  # watts at full glow


def aim_warm_lamp(o, st):
    """It stands on the engine's side of the ring gear, above the shaft's line, and looks back at the starter."""
    from mathutils import Vector

    at, to = sim.world("unit", (62.0, -95.0, 96.0)), sim.world("unit", (4.0, 0.0, 36.0))
    o.location = at
    o.rotation_euler = Vector(np.subtract(to, at)).to_track_quat("-Z", "Y").to_euler()
    o.data.energy = GLOW_W * st["glow"]
    o.hide_render = st["glow"] <= 0.0 or st["set"] != "unit"


def reshape(objs, st) -> tuple:
    """The meshes whose shape follows the state (starter_pinion_sim.SHAPES). Each is made again only when its own numbers have changed; returns those."""
    out = []
    for name in st["parts"]:
        if name not in sim.SHAPES:
            continue
        o, args = objs[name], sim.SHAPES[name][0](st)
        said = " ".join(f"{v:.5f}" for v in args)
        if o.get("shape") == said:
            continue
        o.data.vertices.foreach_set("co", sim.points_of(st, name).astype(np.float32).reshape(-1))
        o.data.update()
        o["shape"] = said
        out.append(name)
    return tuple(out)


def say(objs, st) -> None:
    """Every shown object's colour, what its material reads (see the module's own words above)."""
    both = "Ring blur" in st["parts"] and "Ring gear" in st["parts"]  # (the shot in which the teeth go)
    for name in st["parts"]:
        solid = 1.0
        if both and name in ("Pinion", "Ring gear"):
            solid = 1.0 - st["haze"]
        elif both and name in ("Pinion blur", "Ring blur"):
            solid = st["haze"]
        skin = 1.0 - st["xray"] if name in CLEARS else 0.0 if both and name in ("Pinion blur", "Ring blur") else 1.0  # (two bodies in one place: the wheel's own stays)
        objs[name].color = (st["sweep"], st["lamp"], solid, skin)


def seen_through(st) -> set:
    """What a ray passes in this state: the car's cleared skin, the housings' near half once its edge has run past, wheels that are a blur."""
    out = set(CLEARS) if st["xray"] > 0.5 else set()
    if st["sweep"] > 0.5:
        out.add("Front half")
    if "Ring blur" in st["parts"] and "Ring gear" in st["parts"]:
        out |= {"Pinion blur", "Ring blur"} if st["haze"] < 0.5 else {"Pinion", "Ring gear"}
    return out & set(st["parts"])


def emitters() -> list[str]:
    """The names of materials that shine by themselves."""
    out = []
    for mt in bpy.data.materials:
        for n in mt.node_tree.nodes if mt.use_nodes else ():
            s = n.inputs.get("Emission Strength")
            if n.type == "EMISSION" or (n.type == "BSDF_PRINCIPLED" and s is not None and (s.is_linked or s.default_value > 0)):
                out.append(mt.name)
    return out


ALLOWED_LIGHT = ("Mark: torque", "Mark: current", "Mark: back-drive", "Mark: dimension", "Mark: needle", "Car headlamp", "Car light strip")
