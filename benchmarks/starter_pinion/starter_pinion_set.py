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


import bmesh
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
SEEN = dict(tint=(0.80, 0.95, 1.02), saturation=1.12, value=0.92)  # the sky as the lens looks at it


def sky(sc):
    """EP.76's real sky with its one sun, which lights everything as it is. Only what the lens itself sees of it goes through a filter, as a
    photographer would have it: a clear blue, without the violet haze over the hedge."""
    light = TS.sky(sc)
    nt, bg = sc.world.node_tree, light["bg"]
    seen, deep, lens, pick = (nt.nodes.new(k) for k in ("ShaderNodeMix", "ShaderNodeHueSaturation", "ShaderNodeLightPath", "ShaderNodeMix"))
    seen.data_type = pick.data_type = "RGBA"
    seen.blend_type = "MULTIPLY"
    real = bg.inputs["Color"].links[0].from_socket
    seen.inputs["Factor"].default_value, seen.inputs[7].default_value = 1.0, (*SEEN["tint"], 1.0)
    deep.inputs["Saturation"].default_value, deep.inputs["Value"].default_value = SEEN["saturation"], SEEN["value"]
    for a, b in ((real, seen.inputs[6]), (seen.outputs[2], deep.inputs["Color"]), (lens.outputs["Is Camera Ray"], pick.inputs["Factor"]), (real, pick.inputs[6]), (deep.outputs["Color"], pick.inputs[7]), (pick.outputs[2], bg.inputs["Color"])):
        nt.links.new(a, b)
    return light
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


# the plates behind the gears fill a third of their pictures: poured in a steel die, not in sand (as sand they read as concrete)
DIE_CAST = dict(rough=0.56, metallic=0.62, wave_mm=26.0, wave_deep_mm=0.10, grain_mm=0.8, grain_deep_mm=0.022, pit_share=0.03, pit_deep_mm=0.06, dirt=0.55, edge=0.85, edge_tone=(0.62, 0.62, 0.63), edge_rough=0.28, scuff=0.42)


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
        "rubber": DL.old_rubber("Boot rubber", unit=K), "braid": DL.braided_hose_material("Cable braid", "nylon", unit=K), "cast plate": cast("Bell housing aluminium", (0.335, 0.337, 0.345), 0.0, **DIE_CAST), "zinc": sheet("Zinc", (0.52, 0.525, 0.53)),
        "tooth steel": _toothed(DL.tempered_steel("Tooth steel", axis="x", field="radial", span=(5.5, 14.5), peak=0.13, unit=K), G.ROOT1 + 0.12), "tooth haze": _haze("Teeth in a blur", (0.50, 0.485, 0.45)),
        "ring steel": _toothed(DL.tempered_steel("Ring steel", axis="x", field="radial", span=(G.ROOT2 - 5.0, G.ROOT2 + 3.0), peak=0.15, unit=K), G.ROOT2 + 0.12), "flywheel iron": lathe("Flywheel iron", (0.225, 0.225, 0.228), 0.38), "shaft steel": lathe("Shaft steel", (0.55, 0.55, 0.55), 0.26),
        "clutch steel": lathe("Clutch steel", (0.30, 0.30, 0.315), 0.32), "pocket steel": lathe("Pocket steel", (0.60, 0.60, 0.60), 0.24), "roller steel": DL.tempered_steel("Roller steel", axis="x", field="radial", span=(0.5, 3.0), peak=0.10, unit=K, tone=(0.70, 0.70, 0.705), rough=0.17), "collar steel": lathe("Collar steel", (0.40, 0.40, 0.405), 0.34), "lever steel": sheet("Lever steel", (0.36, 0.345, 0.30)),
        "plunger iron": lathe("Plunger iron", (0.50, 0.505, 0.515), 0.30), "lamination": lathe("Laminations", (0.255, 0.25, 0.245), 0.42), "lamination blur": lathe("Laminations in a blur", (0.33, 0.255, 0.215), 0.40), "planet steel": lathe("Planet steel", (0.47, 0.47, 0.475), 0.28),
        "sawn race": saw("Sawn race", (0.66, 0.61, 0.50)), "mark": _matte("Paint mark", (0.86, 0.35, 0.030), 0.52, 0.0, 0.04), "rotor plastic": _matte("Rotor plastic", (0.47, 0.44, 0.38), 0.50, 0.0, 0.06), "wire red": _matte("Red wire", (0.40, 0.024, 0.018), 0.42, 0.0, 0.08),
        "cast sweep": _swept(cast("Housing aluminium, near half", (0.40, 0.40, 0.405))), "case sweep": _swept(sheet("Case steel, near half", (0.060, 0.062, 0.068), **dark_film)), "plastic sweep": _swept(_matte("Moulded plastic, near half", (0.026, 0.026, 0.028), 0.46)),
        "block iron": cast("Block iron", (0.150, 0.152, 0.156), 0.22), "head alloy": cast("Head alloy", (0.42, 0.42, 0.425)), "cover black": _matte("Cover plastic", (0.020, 0.020, 0.022), 0.50, 0.0, 0.10, 9.0, 0.2), "pan steel": sheet("Pan steel", (0.062, 0.063, 0.066), **dark_film), "belt": _matte("Belt rubber", (0.022, 0.022, 0.022), 0.72),
        "stand paint": _matte("Stand paint", (0.030, 0.062, 0.088), 0.44, 0.0, 0.16, 7.0), "floor": floor(),
        "dial case": _matte("Dial case", (0.045, 0.047, 0.050), 0.36, 0.55), "dial black": _matte("Dial black", (0.0075, 0.0075, 0.0085), 0.72, 0.0, 0.04), "dial white": _matte("Dial white", (0.80, 0.79, 0.75), 0.62, 0.0, 0.02), "dial red": _matte("Dial red", (0.62, 0.030, 0.018), 0.60, 0.0, 0.02), "dial grey": _matte("Dial grey", (0.115, 0.117, 0.122), 0.66, 0.0, 0.03),
        "paint amber": _matte("Amber paint", (0.95, 0.38, 0.030), 0.56, 0.0, 0.02), "paint red": _matte("Red paint", (0.78, 0.045, 0.022), 0.56, 0.0, 0.02), "paint grey": cast("Load iron", (0.33, 0.335, 0.345)),
        "glow torque": _glow("Mark: torque", TORQUE, 2.1), "glow current": _glow("Mark: current", CURRENT, 2.6), "glow back": _glow("Mark: back-drive", BACK, 2.2), "glow dimension": _glow("Mark: dimension", LINE, 2.4), "glow needle": _glow("Mark: needle", NEEDLE, 2.3),
    }
    return m


# ---------------------------------------------------------------- the car, its driveway and its house

PEEL = dict(scale=400.0, height=0.000024, strength=0.09)  # the lacquer's fine skin: waves a metre, metres high, how strongly it bends a reflection
SWELL = dict(scale=26.0, height=0.000075, strength=0.40)  # and the longer waves under it (4 cm), what a lens sees of an orange peel from across a yard
COAT_ROUGH, DUST = 0.05, 0.55


def _coat_normal(mt, normal):
    """The lacquer's own surface: it bends what is mirrored in it, not the colour under it."""
    TS._l(mt, normal, _steel_light(mt).inputs["Coat Normal"])
    return mt


def _paint():
    """Clear lacquer over a metallic blue. The lacquer has the skin of a sprayed one (orange peel), so what is mirrored in it swims a little; dried
    drops, fine specks and road dust lie on it, more of it low down and behind the wheels."""
    mt = R.pbr("Car paint", (0.017, 0.105, 0.235), 0.34, 0.35, coat_weight=1.0, coat_roughness=COAT_ROUGH)
    co = WW._co(mt)
    z = WW._sep(mt, co)[2]
    flake = WW._noise(mt, co, 1400.0, 1.0)
    col = WW._mix(mt, WW._ramp(mt, flake, 0.45, 0.70), (0.012, 0.084, 0.196), (0.027, 0.146, 0.305))
    grime = WW._noise(mt, co, 6.0, 5.0, 0.65)
    low = TS.mul(mt, WW._ramp(mt, z, 0.52, 0.17, 0.0, DUST), WW._ramp(mt, grime, 0.35, 0.75, 0.35, 1.0))
    # a veil on whatever looks up, and drops that dried where they stood: pale rings of a few millimetres
    up = TS.mul(mt, WW._ramp(mt, WW._sep(mt, TS._n(mt, "ShaderNodeNewGeometry").outputs["Normal"])[2], 0.55, 0.97), WW._ramp(mt, grime, 0.40, 0.72, 0.02, 0.08))
    cells = TS._n(mt, "ShaderNodeTexVoronoi", Scale=74.0)
    TS._l(mt, co, cells.inputs["Vector"])
    ring = TS.mul(mt, WW._ramp(mt, cells.outputs["Distance"], 0.16, 0.24), WW._ramp(mt, cells.outputs["Distance"], 0.34, 0.26), TS.M(mt, "GREATER_THAN", WW._sep(mt, cells.outputs["Color"])[0], 0.74))
    specks = WW._ramp(mt, WW._noise(mt, co, 150.0, 3.0, 0.75), 0.62, 0.80, 0.0, 0.22)
    dust = TS.M(mt, "MINIMUM", TS.M(mt, "ADD", TS.M(mt, "ADD", low, up), TS.M(mt, "ADD", TS.mul(mt, ring, 0.14), specks)), 0.86)
    col = WW._mix(mt, dust, col, (0.170, 0.152, 0.128))
    line = TS.mul(mt, TS._n(mt, "ShaderNodeAttribute", attribute_name="grime").outputs["Fac"], WW._ramp(mt, WW._noise(mt, co, 11.0, 5.0, 0.6), 0.25, 0.60, 0.62, 0.92))  # what rain has washed out of the shut lines
    col, dust = WW._mix(mt, line, col, (0.012, 0.0115, 0.0105)), TS.M(mt, "MAXIMUM", dust, line)
    peel = WW._bump(mt, WW._noise(mt, co, SWELL["scale"], 2.0, 0.5), SWELL["strength"], SWELL["height"])
    peel = WW._bump(mt, WW._noise(mt, co, PEEL["scale"], 2.0, 0.5), PEEL["strength"], PEEL["height"], peel)
    TS._l(mt, WW._mixf(mt, dust, COAT_ROUGH, 0.36), _steel_light(mt).inputs["Coat Roughness"])
    TS._l(mt, WW._mixf(mt, dust, 1.0, 0.45), _steel_light(mt).inputs["Coat Weight"])
    return _skin(_coat_normal(TS.finish(mt, col, WW._mixf(mt, dust, 0.34, 0.70)), peel))


GLASS = dict(transmission_weight=1.0, ior=1.5)  # every pane is a slab of its own, 4.5 mm thick


def _glass(name, tint=(0.88, 0.91, 0.90), dust=0.035, film=(0.30, 0.29, 0.27)):
    """Clear safety glass: what stands behind it shows through, the sky and the yard lie on it, a film of dust hangs on it. A shadow ray goes straight on,
    a little dimmed: the sun reaches the seats."""
    mt = R.pbr(name, tint, 0.0, 0.0, **GLASS)
    nt = mt.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
    co = WW._co(mt)
    skin, straight = _steel_light(mt).outputs[0], nt.nodes.new("ShaderNodeBsdfTransparent")
    straight.inputs[0].default_value = (*(v * v * 0.92 for v in tint), 1)
    if dust:
        cloth, over = TS._n(mt, "ShaderNodeBsdfDiffuse"), nt.nodes.new("ShaderNodeMixShader")
        cloth.inputs[0].default_value = (*film, 1)
        TS._l(mt, TS.mul(mt, WW._ramp(mt, WW._noise(mt, co, 7.0, 6.0, 0.66), 0.30, 0.78, 0.35, 1.6), dust), over.inputs[0])
        nt.links.new(skin, over.inputs[1])
        nt.links.new(cloth.outputs[0], over.inputs[2])
        skin = over.outputs[0]
    pick, ray = nt.nodes.new("ShaderNodeMixShader"), TS._n(mt, "ShaderNodeLightPath")
    nt.links.new(ray.outputs["Is Shadow Ray"], pick.inputs[0])
    nt.links.new(skin, pick.inputs[1])
    nt.links.new(straight.outputs[0], pick.inputs[2])
    nt.links.new(pick.outputs[0], out.inputs["Surface"])
    return mt


def _ground(name, scan, size, sat=1.0, val=1.0, hue=0.5, cloud=0.30, relief=0.7, rough=None):
    mt = R.pbr(name, (0.2, 0.2, 0.2), 0.88)
    co = WW._co(mt)
    pic = WW._hsv(mt, TS.tex(mt, scan, "diff", co, size), hue, sat, val)
    col = WW._mix(mt, TS.mul(mt, WW._ramp(mt, WW._noise(mt, co, 0.9, 6.0, 0.62), 0.35, 0.70), cloud), pic, WW._hsv(mt, pic, 0.5, 0.9, 0.45))
    rgh = WW._ramp(mt, WW._bw(mt, TS.tex(mt, scan, "rough", co, size)), 0.1, 0.9, 0.62, 0.95) if rough is None else rough
    return mt, co, col, rgh, WW._normal_map(mt, TS.tex(mt, scan, "nor_gl", co, size), relief)


def _line(mt, v, at, half, soft):
    """1 on a stripe round `at`, 0 outside it."""
    return WW._ramp(mt, TS.M(mt, "ABSOLUTE", TS.M(mt, "SUBTRACT", v, at)), half + soft, half)


RUTS = (-1.44, 0.04)  # where the wheels of every car that went into the garage have run
OIL = (-0.98, -2.98)  # where one of them stood and dripped


def _drive():
    """The drive: a worn scan in big clouds; two polished tracks where tyres have always run, one old oil stain, the joints between its bays run full
    of tar, earth and moss along the kerbs, a damp patch. All of it has soaked in or dried up: nothing here mirrors the sky at a lens that comes in low."""
    mt, co, col, rgh, relief = _ground("Driveway asphalt", "asphalt_02", 2.4, 0.85, 1.24, cloud=0.55)
    x, y = WW._sep(mt, co)[:2]
    ax, wide = TS.M(mt, "ABSOLUTE", x), (RUTS[1] - RUTS[0]) / 2
    rut = TS.M(mt, "ABSOLUTE", TS.M(mt, "SUBTRACT", x, sum(RUTS) / 2))
    worn = WW._noise(mt, co, 3.1, 6.0, 0.64)
    along = TS.stretched(mt, co, (26.0, 0.9, 1.0), 4.0)
    track = TS.mul(mt, _line(mt, rut, wide, 0.070, 0.085), WW._ramp(mt, along, 0.28, 0.66, 0.30, 1.0), WW._ramp(mt, worn, 0.25, 0.60, 0.45, 1.0))
    col = WW._mix(mt, TS.mul(mt, track, 0.52), col, (0.040, 0.040, 0.041))
    stain = TS.M(mt, "SQRT", TS.M(mt, "ADD", *(TS.mul(mt, d, d) for d in (TS.M(mt, "SUBTRACT", x, OIL[0]), TS.mul(mt, TS.M(mt, "SUBTRACT", y, OIL[1]), 0.72)))))
    stain = TS.M(mt, "ADD", stain, TS.mul(mt, TS.M(mt, "SUBTRACT", WW._noise(mt, co, 5.5, 5.0, 0.62), 0.5), 0.30))
    old = TS.mul(mt, WW._ramp(mt, stain, 0.30, 0.10), WW._ramp(mt, WW._noise(mt, co, 24.0, 4.0, 0.6), 0.22, 0.60, 0.55, 1.0))
    col = WW._mix(mt, TS.mul(mt, old, 0.86), col, (0.014, 0.0125, 0.0115))
    bay = TS.M(mt, "ABSOLUTE", TS.M(mt, "SUBTRACT", TS.M(mt, "FRACT", TS.M(mt, "ADD", TS.mul(mt, TS.M(mt, "ADD", y, TS.mul(mt, worn, 0.020)), 1 / 3.0), 0.42)), 0.5))
    joint = TS.M(mt, "MAXIMUM", WW._ramp(mt, bay, 0.0042, 0.0022), _line(mt, TS.M(mt, "ADD", x, TS.mul(mt, worn, 0.024)), 1.95, 0.007, 0.006))
    col = WW._mix(mt, TS.mul(mt, joint, 0.92), col, (0.012, 0.012, 0.013))
    side = TS.mul(mt, WW._ramp(mt, ax, 2.52, 2.95), WW._ramp(mt, WW._noise(mt, co, 9.0, 6.0, 0.7), 0.30, 0.66, 0.15, 1.0))
    col = WW._mix(mt, TS.mul(mt, side, 0.70), col, WW._mix(mt, WW._noise(mt, co, 21.0, 3.0), (0.085, 0.070, 0.048), (0.050, 0.066, 0.026)))
    damp = TS.mul(mt, WW._ramp(mt, WW._noise(mt, co, 0.62, 5.0, 0.60, 0.4), 0.56, 0.68), WW._ramp(mt, y, -1.0, -3.0))
    col = WW._mix(mt, TS.mul(mt, damp, 0.42), col, WW._hsv(mt, col, 0.5, 1.10, 0.40))
    for v, r in ((track, 0.66), (damp, 0.68), (old, 0.74), (joint, 0.60)):
        rgh = WW._mixf(mt, v, rgh, r)
    return TS.finish(mt, col, rgh, None, WW._bump(mt, joint, -0.45, 0.005, relief))


def _drips():
    """Where water has run down the wall: (from x, to x, from z down, how far, how strong), under the ends of every sill and under the gutter's joints."""
    out = [(-7.2, 6.6, 5.35, 0.95, 0.34), (1.60, 1.90, 2.6, 2.5, 0.55), (4.95, 5.25, 5.35, 3.1, 0.60), (-0.75, -0.55, 5.35, 2.2, 0.50)]
    for a, b, c, _ in C.Y.WINDOWS:
        z = c - 0.055
        out += [(a - 0.09, a + 0.10, z, 1.15, 0.78), (b - 0.10, b + 0.09, z, 1.05, 0.72), (a, b, z, 0.55, 0.36)]
    return out


def _render():
    """A house front's render, twenty winters old: the scan under a thin wash of its own colour, water marks under sills and gutter, hairline cracks
    from its openings, earth splashed up from the ground, one mended patch."""
    mt = R.pbr("House render", (0.62, 0.58, 0.50), 0.90)
    co = WW._co(mt)
    x, _, z = WW._sep(mt, co)[:3]
    pic = WW._hsv(mt, TS.tex(mt, "painted_plaster_wall", "diff", co, 2.2), 0.5, 0.62, 1.06)
    col = WW._mix(mt, 0.30, pic, (0.60, 0.555, 0.47))
    big = WW._noise(mt, co, 0.85, 6.0, 0.62)
    col = WW._mix(mt, WW._ramp(mt, big, 0.32, 0.70, 0.0, 0.30), col, (0.395, 0.360, 0.300))
    col = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 7.5, 6.0, 0.70), 0.46, 0.80, 0.0, 0.34), col, (0.70, 0.665, 0.585))
    jag = TS.mul(mt, TS.M(mt, "SUBTRACT", WW._noise(mt, co, 4.6, 6.0, 0.66), 0.5), 0.62)
    mended = TS.M(mt, "SQRT", TS.M(mt, "ADD", *(TS.mul(mt, d, d) for d in (TS.mul(mt, TS.M(mt, "SUBTRACT", x, 5.27), 0.62), TS.M(mt, "SUBTRACT", z, 2.82)))))
    patch = WW._ramp(mt, TS.M(mt, "ADD", mended, jag), 0.25, 0.15)
    col = WW._mix(mt, TS.mul(mt, patch, 0.26), col, (0.640, 0.605, 0.535))
    # streaks: thin across, long down
    fine, wide = TS.stretched(mt, co, (31.0, 1.0, 0.55), 5.0), TS.stretched(mt, co, (8.0, 1.0, 0.35), 4.0)
    streak = TS.mul(mt, WW._ramp(mt, fine, 0.34, 0.66, 0.15, 1.0), WW._ramp(mt, wide, 0.32, 0.64, 0.25, 1.0))
    wet = None
    for a, b, top, reach, strong in _drips():
        m = TS.mul(mt, WW._ramp(mt, TS.M(mt, "ABSOLUTE", TS.M(mt, "SUBTRACT", x, (a + b) / 2)), (b - a) / 2 + 0.05, max(0.0, (b - a) / 2 - 0.06)), WW._ramp(mt, z, top - reach, top - 0.02), TS.M(mt, "LESS_THAN", z, top + 0.01), strong)
        wet = m if wet is None else TS.M(mt, "MAXIMUM", wet, m)
    wet = TS.mul(mt, wet, streak)
    col = WW._mix(mt, wet, col, (0.150, 0.138, 0.108))
    line = lambda scale, half, dist: WW._ramp(mt, TS.M(mt, "ABSOLUTE", TS.M(mt, "SUBTRACT", WW._noise(mt, co, scale, 4.0, 0.52, dist), 0.5)), half, 0.35 * half)  # noqa: E731
    crack = TS.mul(mt, TS.M(mt, "MAXIMUM", line(0.62, 0.0022, 0.5), TS.mul(mt, line(1.7, 0.0040, 0.3), 0.6)), WW._ramp(mt, WW._noise(mt, co, 0.52, 2.0), 0.50, 0.60))
    col = WW._mix(mt, TS.mul(mt, crack, 0.66), col, (0.135, 0.118, 0.095))
    splash = TS.mul(mt, WW._ramp(mt, TS.M(mt, "ADD", z, TS.mul(mt, TS.M(mt, "SUBTRACT", WW._noise(mt, co, 5.0, 6.0, 0.68), 0.5), 0.55)), 0.74, 0.18), WW._ramp(mt, WW._noise(mt, co, 46.0, 3.0, 0.7), 0.30, 0.62, 0.45, 1.0))
    col = WW._mix(mt, TS.mul(mt, splash, 0.72), col, (0.190, 0.150, 0.105))
    grain = WW._bump(mt, WW._noise(mt, co, 95.0, 5.0, 0.66), 0.42, 0.005)
    return TS.finish(mt, col, WW._mixf(mt, wet, 0.92, 0.70), None, WW._bump(mt, crack, -0.7, 0.003, WW._bump(mt, WW._noise(mt, co, 6.0, 3.0), 0.25, 0.012, grain)))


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


def _leaf():
    """The hedge's leaves: waxy, each its own green, new pale ones among them, a few gone brown."""
    mt = R.pbr("Hedge leaves", (0.040, 0.090, 0.020), 0.38)
    co = WW._co(mt)
    each = WW._noise(mt, co, 27.0, 1.0)
    green = WW._mix(mt, WW._ramp(mt, each, 0.28, 0.72), (0.012, 0.036, 0.007), (0.070, 0.140, 0.026))
    green = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 3.0, 4.0), 0.44, 0.74, 0.0, 0.55), green, (0.090, 0.140, 0.030))
    green = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 41.0, 1.0), 0.72, 0.78, 0.0, 0.8), green, (0.150, 0.105, 0.035))
    return TS.finish(mt, green, WW._ramp(mt, each, 0.3, 0.7, 0.34, 0.60), None)


def _roof():
    """Clay tiles, each fired its own colour, grey lichen on them, streaks down the slope."""
    mt = R.pbr("Roof tiles", (0.115, 0.056, 0.040), 0.82)
    co = WW._co(mt)
    each = TS.stretched(mt, co, (3.4, 1.7, 1.7), 1.0)
    col = WW._mix(mt, WW._ramp(mt, each, 0.28, 0.72), (0.074, 0.036, 0.028), (0.200, 0.098, 0.062))
    col = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 9.0, 5.0, 0.7), 0.44, 0.72, 0.0, 0.62), col, (0.055, 0.036, 0.030))
    lichen = TS.mul(mt, WW._ramp(mt, WW._noise(mt, co, 13.0, 6.0, 0.72), 0.55, 0.66), WW._ramp(mt, WW._noise(mt, co, 1.1, 3.0), 0.42, 0.62))
    col = WW._mix(mt, TS.mul(mt, lichen, 0.75), col, (0.260, 0.255, 0.205))
    return TS.finish(mt, col, None, None, WW._bump(mt, WW._noise(mt, co, 60.0, 4.0, 0.6), 0.4, 0.004))


def _weathered(name, tone, rough, low=0.0, dirt=(0.150, 0.125, 0.095), cloud=0.05, size=3.0, streaks=0.18, bump=0.0, **kw):
    """Something painted or cast that stands outside: runs of dirt down it, more of it near the ground (up to `low` metres)."""
    mt = _matte(name, tone, rough, 0.0, cloud, size, bump, **kw)
    b = _steel_light(mt)
    co = WW._co(mt)
    was = b.inputs["Base Color"].links[0].from_socket
    run = TS.mul(mt, WW._ramp(mt, TS.stretched(mt, co, (17.0, 17.0, 0.8), 4.0), 0.46, 0.78), streaks)
    if low:
        run = TS.M(mt, "MAXIMUM", run, TS.mul(mt, WW._ramp(mt, TS.M(mt, "ADD", WW._sep(mt, co)[2], TS.mul(mt, WW._noise(mt, co, 6.0, 5.0, 0.66), 0.35)), low + 0.17, 0.12), 0.68))
    TS._l(mt, WW._mix(mt, run, was, dirt), b.inputs["Base Color"])
    return mt


def _lamp(name, tone, rough, colour, strength, rim=1.0):
    """A headlamp's lens or its daylight strip: as bright as the object's green says. A lens is brightest where it looks at you and falls to `rim` at its edge."""
    mt = R.pbr(name, tone, rough)
    v = TS.mul(mt, _said(mt)[1], strength)
    if rim < 1.0:
        v = TS.mul(mt, v, WW._ramp(mt, TS._n(mt, "ShaderNodeLayerWeight", Blend=0.5).outputs["Facing"], 0.05, 0.55, 1.0, rim))
    return _skin(TS.shine(mt, colour, v))


LAMP_LIGHT, STRIP_LIGHT = 2.5, 1.5  # how strongly the headlamps' lenses and their strips shine (the bowl, the glass and the cover round them have to be seen)


def _cloth(name, tone, size, rough=0.95):
    """Woven cloth: a fine weave, a little pile."""
    mt = _matte(name, tone, rough, 0.0, 0.14, size, 0.35)
    _steel_light(mt).inputs["Sheen Weight"].default_value = 0.35
    return mt


def car_materials() -> dict:
    clears = {  # what clears away for the look inside
        "car paint": _paint(), "car glass": _skin(_glass("Car glass")), "car cover": _skin(_glass("Lamp cover", (0.95, 0.955, 0.955), 0.020)),
        "car black": _skin(_matte("Car trim", (0.017, 0.017, 0.018), 0.54, 0.0, 0.12, 30.0, 0.10)), "car gloss": _skin(R.pbr("Window pillars", (0.008, 0.008, 0.009), 0.14, 0.0, coat_weight=0.5, coat_roughness=0.05)),
        "car panel": _skin(_weathered("Car lower trim", (0.030, 0.030, 0.032), 0.60, 0.22, (0.110, 0.096, 0.076), 0.12, 9.0, 0.10, 0.25)), "car seam": _skin(R.pbr("Panel gap", (0.0025, 0.0025, 0.0028), 0.90)), "car well": _skin(R.pbr("Wheel well", (0.010, 0.010, 0.010), 0.92)),
        "car mesh": _skin(_matte("Grille mesh", (0.014, 0.014, 0.015), 0.32, 0.0, 0.10, 20.0)), "car chrome": _skin(_matte("Car chrome", (0.66, 0.67, 0.68), 0.09, 1.0, 0.05, 30.0)), "car plate": _skin(_weathered("Blank plate", (0.60, 0.60, 0.575), 0.34, 0.0, (0.30, 0.27, 0.22), 0.05, 12.0, 0.22)),
        "car radiator": _skin(_matte("Radiator", (0.045, 0.046, 0.048), 0.52, 0.6, 0.10, 40.0)), "car reflector": _skin(_matte("Lamp reflector", (0.80, 0.81, 0.82), 0.07, 1.0, 0.02, 60.0)), "car zinc": _skin(_matte("Plated steel, car", (0.46, 0.465, 0.47), 0.36, 1.0, 0.10, 40.0)),
        "car rubber": _skin(_matte("Window rubber", (0.0105, 0.0105, 0.0110), 0.62, 0.0, 0.16, 18.0, 0.12)), "car tail": _skin(R.pbr("Tail lamp glass", (0.20, 0.006, 0.007), 0.10, 0.0, coat_weight=1.0, coat_roughness=0.03)),
        "car lamp house": _skin(_matte("Lamp house", (0.020, 0.020, 0.022), 0.30, 0.2, 0.08, 40.0)), "car satin": _skin(_matte("Lamp shroud", (0.115, 0.118, 0.125), 0.28, 0.9, 0.06, 40.0)), "car amber": _skin(R.pbr("Turn signal", (0.62, 0.185, 0.012), 0.12, 0.0, coat_weight=1.0, coat_roughness=0.03)),
        "car lens": _lamp("Car headlamp", (0.050, 0.055, 0.064), 0.06, (1.0, 0.95, 0.86), LAMP_LIGHT, 0.18), "car strip": _lamp("Car light strip", (0.12, 0.12, 0.125), 0.30, (1.0, 0.98, 0.94), STRIP_LIGHT), "car mirror": _skin(R.pbr("Mirror glass", (0.80, 0.81, 0.82), 0.015, 1.0)),
        "cabin dark": _skin(_matte("Cabin plastic", (0.032, 0.032, 0.034), 0.62, 0.0, 0.10, 26.0, 0.25)), "cabin cloth": _skin(_cloth("Headlining", (0.36, 0.35, 0.33), 40.0)), "seat cloth": _skin(_cloth("Seat cloth", (0.062, 0.064, 0.070), 34.0)),
        "tyre": _skin(DL.old_rubber("Car tyre", unit=DP.MM)), "alloy": _skin(_matte("Alloy wheel", (0.50, 0.51, 0.53), 0.27, 1.0, 0.05, 18.0)), "disc steel": _skin(_matte("Brake disc", (0.36, 0.35, 0.34), 0.34, 1.0, 0.16, 50.0)), "caliper": _skin(_matte("Brake caliper", (0.165, 0.160, 0.155), 0.55, 0.5, 0.20, 40.0, 0.4)),
    }
    return {
        **clears,
        "frame steel": _weathered("Frame steel, primed", (0.104, 0.107, 0.111), 0.52, 0.62, (0.150, 0.126, 0.095), 0.34, 15.0, 0.46, 0.30), "frame black": _matte("Frame parts, black", (0.026, 0.026, 0.028), 0.38, 0.2, 0.12, 14.0), "boot rubber": _matte("Shaft boot rubber", (0.018, 0.018, 0.018), 0.60, 0.0, 0.12, 22.0),
        "asphalt": _drive(), "grass": _lawn(), "blades": _blades(), "kerb": _weathered("Kerb stone", (0.34, 0.33, 0.31), 0.90, 0.05, (0.110, 0.105, 0.070), 0.20, 14.0, 0.30, 0.5),
        "render": _render(), "plinth": _weathered("House plinth", (0.170, 0.165, 0.155), 0.88, 0.16, (0.105, 0.085, 0.060), 0.18, 6.0, 0.35, 0.5), "door paint": _weathered("Garage door paint", (0.47, 0.485, 0.49), 0.42, 0.30, (0.200, 0.175, 0.140), 0.05, 3.0, 0.20),
        "frame white": _weathered("White frames", (0.70, 0.695, 0.67), 0.36, 0.0, (0.260, 0.235, 0.190), 0.05, 6.0, 0.26), "gutter": _weathered("Gutter and pipe", (0.56, 0.555, 0.535), 0.40, 0.35, (0.180, 0.160, 0.125), 0.08, 5.0, 0.38), "stone": _weathered("Sills and step", (0.40, 0.385, 0.355), 0.84, 0.10, (0.125, 0.110, 0.085), 0.18, 8.0, 0.42, 0.4),
        "house glass": _glass("House window", (0.90, 0.925, 0.92), 0.05), "curtain": _cloth("Curtain linen", (0.62, 0.595, 0.54), 30.0), "room": R.pbr("Dark room", (0.040, 0.036, 0.031), 0.95), "rubber black": _matte("Door and pane rubber", (0.014, 0.014, 0.014), 0.72), "roof": _roof(),
        "door dark": _weathered("House door", (0.022, 0.066, 0.048), 0.30, 0.22, (0.105, 0.090, 0.066), 0.10, 5.0, 0.12, coat_weight=0.4, coat_roughness=0.12), "ironware": _matte("Wrought iron", (0.022, 0.022, 0.024), 0.46, 0.4, 0.14, 30.0, 0.3), "bright metal": _matte("Door furniture", (0.62, 0.60, 0.55), 0.26, 1.0, 0.12, 40.0),
        "lamp glass": _glass("Wall lamp glass", (0.93, 0.93, 0.90), 0.10), "hedge": _leaf(), "hedge heart": R.pbr("Hedge heart", (0.012, 0.018, 0.007), 0.95), "far wall": _matte("Houses opposite", (0.46, 0.41, 0.34), 0.90, 0.0, 0.20, 0.8), "far roof": _matte("Roofs opposite", (0.10, 0.060, 0.046), 0.85, 0.0, 0.20, 2.0),
    }


def _own_normals(o, N):
    """Gives a mesh that was cut out of a smooth skin the skin's normals at its points (zero: the mesh's own), its faces turned the way they look.
    What a normal is longer than 1 becomes the point's dirt."""
    long = np.linalg.norm(N, axis=1)
    N = np.asarray(N, float) / np.maximum(long, 1.0)[:, None]
    if long.max() > 1.001:
        o.data.attributes.new("grime", "FLOAT", "POINT").data.foreach_set("value", np.clip(long - 1.0, 0.0, 1.0).astype(np.float32))
    me = o.data
    n, m = len(me.vertices), len(me.polygons)
    look, ends = np.zeros(3 * m, np.float32), np.zeros(len(me.loops), np.int32)
    me.polygons.foreach_get("normal", look)
    me.loops.foreach_get("vertex_index", ends)
    size = np.zeros(m, np.int32)
    me.polygons.foreach_get("loop_total", size)
    want = np.add.reduceat(np.asarray(N, float)[ends], np.concatenate([[0], np.cumsum(size)[:-1]]))
    wrong = set(np.where((want * look.reshape(-1, 3)).sum(1) < 0)[0].tolist())
    if wrong:
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        bmesh.ops.reverse_faces(bm, faces=[bm.faces[i] for i in wrong])
        bm.to_mesh(me)
        bm.free()
    if n != len(N):
        raise ValueError(f"{o.name}: {len(N)} normals for {n} points")
    me.normals_split_custom_set_from_vertices(np.asarray(N, float).tolist())


LOOSE = ("Lawn", "Hedge")  # thousands of separate blades and leaves: their faces stay as they were made (turning them outward one island at a time took minutes)


def _loose(name, V, F, mats, part, slots):
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(V, float).tolist(), [], [tuple(int(i) for i in f) for f in F])
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", np.asarray(slots, np.int32))
    o = bpy.data.objects.new(name, me)
    o.rotation_mode = "QUATERNION"
    o["part"] = part
    bpy.context.scene.collection.objects.link(o)
    return o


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
        ms = [Mt[m] for m in mats]
        out[name] = _loose(name, V, F, ms, part, slots) if name in LOOSE else TS.obj(name, V, F, ms, part, slots, sharp=26.0)
        if (N := C.normals(name)) is not None:
            _own_normals(out[name], N)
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
