"""EP.78. The meshes of torsen_geom as Blender objects, their materials and the light.

The light, the sky and the metals are EP.76's (turbo_set: one real sky with its sun, muted worn metal, Poly Haven scans box-mapped in the part's
own coordinates); the garage is EP.77's (torque_set.garage: a shut roller door, tyres, drums and racks, no car). This film adds the ice sheet, the
rubber on the asphalt, a friction lining, the columns' metal and a few paints. Nothing here shines by itself: no material has any emission, the
arrows are satin paint and the columns are dull metal."""

from __future__ import annotations

import math

import bpy
import numpy as np

from benchmarks.doorhandle import door_real as R
from benchmarks.torque_converter import torque_set as TQ
from benchmarks.turbocharger import turbo_set as TS
from benchmarks.wheel_off import wheel_world as WW

from . import torsen_geom as G
from . import torsen_sim as sim

K = G.K  # metres a drawn unit (2.5 mm)
sky = TS.sky
build_yard = TQ.build_yard
emitters = TQ.emitters


MIRROR = 0.30  # Cycles takes a metal under a roughness of 0.27 for a mirror and hands the denoiser what it reflects: a surface whose gloss wanders across that line comes out in patches


def own_wear(mt, amount=0.12):
    """The part's own wear: its roughness drifts in soft patches, wide ones and fine ones, with no line in it. (The shared pass would draw pale
    scratches across the part; "own" keeps it off: realism.look.wear_material.)"""
    rough = R.bsdf(mt).inputs["Roughness"]
    base = rough.links[0].from_socket if rough.is_linked else rough.default_value
    co = WW._co(mt)
    wide = WW._ramp(mt, WW._noise(mt, co, 46.0, 6.0, 0.62), 0.30, 0.70, -amount, amount)
    fine = TS.mul(mt, TS.M(mt, "SUBTRACT", WW._noise(mt, co, 620.0, 3.0), 0.5), amount)
    TS.finish(mt, None, TS.M(mt, "MINIMUM", TS.M(mt, "MAXIMUM", TS.M(mt, "ADD", base, TS.M(mt, "ADD", wide, fine)), MIRROR), 0.98))
    mt["realism_wear"] = "own"
    return mt


def friction():
    """A friction lining: dark, dry, pressed from short fibres that lie every way in its face (never one grain, as wood has), greyer where it has rubbed."""
    mt = R.pbr("Friction lining", (0.055, 0.043, 0.037), 0.88, Specular_IOR_Level=0.3)
    co = WW._co(mt)

    def lying(turn):  # (turned first, stretched after: the fibres of this layer lie `turn` degrees round in the lining's face)
        mp = TS._n(mt, "ShaderNodeMapping")
        mp.inputs["Rotation"].default_value = (math.radians(turn), 0.0, 0.0)
        TS._l(mt, co, mp.inputs["Vector"])
        return TS.stretched(mt, mp.outputs["Vector"], (900.0, 1150.0, 260.0), 2.0)

    fibre = TS.M(mt, "MAXIMUM", lying(12.0), TS.M(mt, "MAXIMUM", lying(74.0), lying(131.0)))
    col = WW._mix(mt, WW._ramp(mt, fibre, 0.52, 0.74), (0.034, 0.027, 0.023), (0.078, 0.062, 0.053))
    col = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 30.0, 6.0, 0.66), 0.42, 0.74, 0.0, 0.6), col, (0.028, 0.025, 0.023))
    return own_wear(TS.finish(mt, col, 0.86, None, WW._bump(mt, fibre, 0.45, 0.0005)), 0.10)


def ice():
    """A sheet of ice: pale blue, wet and glossy on top, cloudy with cracks inside."""
    mt = R.pbr("Ice sheet", (0.42, 0.60, 0.70), 0.10, 0.0, Coat_Weight=1.0, Coat_Roughness=0.03, IOR=1.31)
    co = WW._co(mt)
    cloud = WW._ramp(mt, WW._noise(mt, co, 7.0, 7.0, 0.68, 0.6), 0.36, 0.70)
    col = WW._mix(mt, cloud, (0.20, 0.36, 0.47), (0.62, 0.74, 0.80))
    crack = WW._ramp(mt, TS.M(mt, "ABSOLUTE", TS.M(mt, "SUBTRACT", WW._noise(mt, co, 9.0, 3.0, 0.5, 1.4), 0.5)), 0.012, 0.002)
    col = WW._mix(mt, crack, col, (0.55, 0.66, 0.72))  # (a crack is a shade paler than the ice: a white one reads as chalk)
    return TS.finish(mt, col, WW._ramp(mt, cloud, 0.0, 1.0, 0.06, 0.20), None, WW._bump(mt, WW._noise(mt, co, 16.0, 4.0), 0.10, 0.002))


def ground(name, tone, size=0.7, speck=1.9):
    """The worn concrete scan, tinted: a dry slab, or dark asphalt. speck: how much brighter than the tone its grains are."""
    mt = R.pbr(name, tone, 0.85)
    co = WW._co(mt)
    scan = WW._bw(mt, TS.tex(mt, "concrete_floor_worn_001", "diff", co, size))
    grit = WW._noise(mt, co, 190.0, 4.0, 0.7)
    col = WW._mix(mt, WW._ramp(mt, scan, 0.12, 0.55), tuple(0.60 * v for v in tone), tuple(1.30 * v for v in tone))
    col = WW._mix(mt, WW._ramp(mt, grit, 0.50, 0.72, 0.0, 0.40), col, tuple(min(1.0, speck * v) for v in tone))
    return TS.finish(mt, col, 0.88, None, WW._bump(mt, grit, 0.45, 0.0012, WW._normal_map(mt, TS.tex(mt, "concrete_floor_worn_001", "nor_gl", co, size), 0.6)))


def skid():
    """Rubber rubbed into the asphalt."""
    mt = R.pbr("Skid rubber", (0.010, 0.010, 0.010), 0.62)
    return TS.finish(mt, None, None, None, WW._bump(mt, WW._noise(mt, WW._co(mt), 260.0, 3.0), 0.3, 0.0005))


def matt(name, tone, rough=0.62):
    """Matt paint with a little wear in its tone. Its pattern is read in the world: the picture stretches the columns."""
    mt = R.pbr(name, tone, rough)
    at = TS._n(mt, "ShaderNodeNewGeometry").outputs["Position"]
    return TS.finish(mt, WW._mix(mt, WW._ramp(mt, WW._noise(mt, at, 26.0, 5.0), 0.35, 0.75), tone, tuple(0.74 * v for v in tone)), rough)


def column(name, tone, rough=0.39):
    """A bar of brushed metal, metal all through, the brush's lines lying across it as a mill leaves them (standing ones read as the grain of a
    plank). They are in its gloss alone, and that never falls under MIRROR. The picture stretches a column's mesh, so its pattern is read in the
    world."""
    mt = R.pbr(name, tone, rough, 1.0)
    at = TS._n(mt, "ShaderNodeNewGeometry").outputs["Position"]
    line = TS.stretched(mt, at, (6.0, 6.0, 300.0), 1.0)
    col = WW._mix(mt, WW._ramp(mt, WW._noise(mt, at, 34.0, 5.0), 0.35, 0.72), tone, tuple(0.92 * v for v in tone))
    smear = WW._ramp(mt, WW._noise(mt, at, 11.0, 5.0, 0.62), 0.32, 0.70, -0.04, 0.06)
    return TS.finish(mt, col, TS.M(mt, "ADD", TS.M(mt, "ADD", rough - 0.04, TS.mul(mt, line, 0.08)), smear))


def arrow():
    """A load arrow: satin paint in the load's own colour (the object's) with a little grime on it. Its edges are cut in the mesh. It always lies
    flat to the lens with the sun behind it, so its gloss takes the paint's own hue: a white one washed the red out to pink."""
    mt = R.pbr("Load arrow paint", (0.8, 0.8, 0.8), 0.5, 0.0, Specular_IOR_Level=0.4)
    co, own = WW._co(mt), TS.info_colour(mt)  # (an arrow's mesh is in drawn units: seventeen long)
    hue, gloss = TS._n(mt, "ShaderNodeSeparateColor", mode="HSV"), TS._n(mt, "ShaderNodeCombineColor", mode="HSV")
    TS._l(mt, own, hue.inputs[0])
    TS._l(mt, hue.outputs[0], gloss.inputs[0])
    TS._l(mt, TS.mul(mt, hue.outputs[1], 0.85), gloss.inputs[1])
    gloss.inputs[2].default_value = 1.0
    TS._l(mt, gloss.outputs[0], R.bsdf(mt).inputs["Specular Tint"])
    grime = WW._ramp(mt, WW._noise(mt, co, 0.42, 6.0, 0.66), 0.42, 0.74)
    col = WW._mix(mt, TS.mul(mt, grime, 0.55), own, (0.46, 0.43, 0.40), "MULTIPLY")
    return TS.finish(mt, col, WW._ramp(mt, grime, 0.0, 1.0, 0.46, 0.60))


def materials() -> dict:
    cast, machined = TS.cast, TS.machined
    return {
        "cast iron": cast("Cast iron", (0.170, 0.160, 0.150), 0.58, 0.7, rust=0.42), "sawn iron": machined("Sawn iron", (0.60, 0.585, 0.56), 0.30), "ring steel": machined("Ring gear steel", (0.36, 0.355, 0.35), 0.34, (60.0, 90.0, 90.0)),
        "sawn steel": machined("Sawn steel", (0.68, 0.68, 0.685), 0.26), "gear steel": machined("Ground gear steel", (0.58, 0.585, 0.60), 0.23, (240.0, 60.0, 60.0)), "element steel": machined("Hardened gear steel", (0.62, 0.50, 0.33), 0.27, (200.0, 60.0, 60.0)),
        "spur steel": machined("Spur gear steel", (0.36, 0.30, 0.22), 0.42, (60.0, 90.0, 90.0)),
        "steel": machined("Ground steel", (0.54, 0.54, 0.545), 0.26, (240.0, 60.0, 60.0)), "collar steel": own_wear(machined("Blued collar", (0.105, 0.165, 0.290), 0.34, (60.0, 90.0, 90.0))), "spring steel": machined("Spring steel", (0.30, 0.29, 0.31), 0.30, (40.0, 90.0, 90.0)),
        "cast aluminium": cast("Cast aluminium", (0.46, 0.46, 0.45), 0.48, 0.95, size=0.13, bump=0.35), "sawn aluminium": machined("Sawn aluminium", (0.83, 0.83, 0.82), 0.27), "milled aluminium": own_wear(machined("Milled aluminium", (0.74, 0.74, 0.735), 0.31, (60.0, 60.0, 60.0))),
        "bronze": machined("Washer bronze", (0.70, 0.46, 0.26), 0.30, (300.0, 40.0, 40.0)), "zinc": machined("Zinc plate", (0.62, 0.60, 0.53), 0.38, (30.0, 30.0, 30.0)), "disc iron": machined("Disc iron", (0.50, 0.49, 0.48), 0.30, (30.0, 220.0, 220.0)),
        "black steel": cast("Black steel", (0.030, 0.030, 0.031), 0.52, 0.6, bump=0.30), "black plastic": R.pbr("Black plastic", (0.016, 0.016, 0.017), 0.50), "caliper iron": own_wear(cast("Caliper iron", (0.170, 0.165, 0.160), 0.58, 0.7, rust=0.42)),
        "plate steel": own_wear(machined("Clutch plate steel", (0.54, 0.54, 0.545), 0.30, (240.0, 60.0, 60.0))), "friction paper": friction(), "tyre": TQ.tyre(), "ice": ice(), "concrete": ground("Dry concrete", (0.27, 0.255, 0.225)), "asphalt": ground("Asphalt", (0.085, 0.085, 0.088), 1.1, 1.25), "skid rubber": skid(), "line paint": matt("Road paint", (0.60, 0.59, 0.54), 0.75),
        "dial case": cast("Board case", (0.050, 0.051, 0.053), 0.50, 0.4, bump=0.12), "dial white": R.pbr("Board white", (0.60, 0.59, 0.55), 0.55), "wave ink": matt("Wave ink", (0.012, 0.013, 0.015), 0.55),
        "bar low": column("Blued column", (0.1908, 0.2384, 0.3000)), "bar high": column("Brass column", (0.4800, 0.3792, 0.2700)), "bar resist": column("Rust red column", (0.1150, 0.0696, 0.0640)), "floor": TQ.floor(), "arrow": arrow(),
    }


def build_parts(Mt) -> dict:
    out = {}
    for name, ((V, F, fm), _, part, mats) in G.parts().items():
        out[name] = TS.obj(name, np.asarray(V) * K, F, [Mt[m] for m in mats], part, [0] * len(F) if len(mats) == 1 else fm)
    return out


def build_marks(Mt) -> dict:
    V, F = G.arrow_mark()
    arrows = [TS.obj(f"Load arrow {i:02d}", np.asarray(V), F, [Mt["arrow"]], "fx") for i in range(sim.ARROWS)]
    for o in arrows:
        o.visible_shadow = False
    return dict(arrows=arrows)


def texts() -> list[str]:
    """Written things in the scene (there is none: the cards and the captions are laid over the picture)."""
    return [o.name for o in bpy.data.objects if o.type == "FONT"]
