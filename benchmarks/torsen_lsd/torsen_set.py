"""EP.78. The meshes of torsen_geom as Blender objects, their materials and the light.

The light, the sky and the metals are EP.76's (turbo_set: one real sky with its sun, muted worn metal, Poly Haven scans box-mapped in the part's
own coordinates); the garage is EP.77's (torque_set.garage: a shut roller door, tyres, drums and racks, no car). This film adds the ice sheet, the
rubber on the asphalt and a few paints. Nothing here shines by itself: no material has any emission, the arrows and the bars are matt paint."""

from __future__ import annotations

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


def ice():
    """A sheet of ice: pale blue, wet and glossy on top, cloudy with cracks inside."""
    mt = R.pbr("Ice sheet", (0.42, 0.60, 0.70), 0.10, 0.0, Coat_Weight=1.0, Coat_Roughness=0.03, IOR=1.31)
    co = WW._co(mt)
    cloud = WW._ramp(mt, WW._noise(mt, co, 7.0, 7.0, 0.68, 0.6), 0.36, 0.70)
    col = WW._mix(mt, cloud, (0.20, 0.36, 0.47), (0.62, 0.74, 0.80))
    crack = WW._ramp(mt, TS.M(mt, "ABSOLUTE", TS.M(mt, "SUBTRACT", WW._noise(mt, co, 9.0, 3.0, 0.5, 1.4), 0.5)), 0.012, 0.002)
    col = WW._mix(mt, crack, col, (0.86, 0.91, 0.93))
    return TS.finish(mt, col, WW._ramp(mt, cloud, 0.0, 1.0, 0.06, 0.20), None, WW._bump(mt, WW._noise(mt, co, 16.0, 4.0), 0.10, 0.002))


def ground(name, tone, size=0.7):
    """The worn concrete scan, tinted: a dry slab, or dark asphalt."""
    mt = R.pbr(name, tone, 0.85)
    co = WW._co(mt)
    scan = WW._bw(mt, TS.tex(mt, "concrete_floor_worn_001", "diff", co, size))
    grit = WW._noise(mt, co, 190.0, 4.0, 0.7)
    col = WW._mix(mt, WW._ramp(mt, scan, 0.12, 0.55), tuple(0.60 * v for v in tone), tuple(1.30 * v for v in tone))
    col = WW._mix(mt, WW._ramp(mt, grit, 0.50, 0.72, 0.0, 0.40), col, tuple(min(1.0, 1.9 * v) for v in tone))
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


def column(name, tone, rough=0.42):
    """A brushed metal column, its lines standing. (The picture stretches a column's mesh, so they are read in the world.)"""
    mt = R.pbr(name, tone, rough, 0.75)
    at = TS._n(mt, "ShaderNodeNewGeometry").outputs["Position"]
    line = TS.stretched(mt, at, (700.0, 700.0, 12.0), 3.0)
    col = WW._mix(mt, WW._ramp(mt, WW._noise(mt, at, 34.0, 5.0), 0.35, 0.72), tone, tuple(0.72 * v for v in tone))
    return TS.finish(mt, col, TS.M(mt, "ADD", rough - 0.08, TS.mul(mt, line, 0.18)), None, WW._bump(mt, line, 0.2, 0.0003))


def materials() -> dict:
    cast, machined = TS.cast, TS.machined
    return {
        "cast iron": cast("Cast iron", (0.170, 0.160, 0.150), 0.58, 0.7, rust=0.42), "sawn iron": machined("Sawn iron", (0.60, 0.585, 0.56), 0.30), "ring steel": machined("Ring gear steel", (0.36, 0.355, 0.35), 0.34, (60.0, 90.0, 90.0)),
        "sawn steel": machined("Sawn steel", (0.68, 0.68, 0.685), 0.26), "gear steel": machined("Ground gear steel", (0.58, 0.585, 0.60), 0.23, (240.0, 60.0, 60.0)), "element steel": machined("Hardened gear steel", (0.62, 0.50, 0.33), 0.27, (200.0, 60.0, 60.0)),
        "spur steel": machined("Spur gear steel", (0.36, 0.30, 0.22), 0.42, (60.0, 90.0, 90.0)),
        "steel": machined("Ground steel", (0.54, 0.54, 0.545), 0.26, (240.0, 60.0, 60.0)), "collar steel": machined("Blued collar", (0.105, 0.165, 0.290), 0.34, (60.0, 90.0, 90.0)), "spring steel": machined("Spring steel", (0.30, 0.29, 0.31), 0.30, (40.0, 90.0, 90.0)),
        "cast aluminium": cast("Cast aluminium", (0.46, 0.46, 0.45), 0.48, 0.95, size=0.13, bump=0.35), "sawn aluminium": machined("Sawn aluminium", (0.83, 0.83, 0.82), 0.27), "milled aluminium": machined("Milled aluminium", (0.74, 0.74, 0.735), 0.27, (60.0, 60.0, 60.0)),
        "bronze": machined("Washer bronze", (0.70, 0.46, 0.26), 0.30, (300.0, 40.0, 40.0)), "zinc": machined("Zinc plate", (0.62, 0.60, 0.53), 0.38, (30.0, 30.0, 30.0)), "disc iron": machined("Disc iron", (0.50, 0.49, 0.48), 0.30, (30.0, 220.0, 220.0)),
        "black steel": cast("Black steel", (0.030, 0.030, 0.031), 0.52, 0.6, bump=0.30), "black plastic": R.pbr("Black plastic", (0.016, 0.016, 0.017), 0.50), "caliper paint": TQ.worn_paint("Caliper paint", (0.210, 0.036, 0.026), 0.46, 0.45),
        "friction paper": TQ.friction(), "tyre": TQ.tyre(), "ice": ice(), "concrete": ground("Dry concrete", (0.27, 0.255, 0.225)), "asphalt": ground("Asphalt", (0.085, 0.085, 0.088), 1.1), "skid rubber": skid(), "line paint": matt("Road paint", (0.60, 0.59, 0.54), 0.75),
        "dial case": cast("Board case", (0.050, 0.051, 0.053), 0.50, 0.4, bump=0.12), "dial white": R.pbr("Board white", (0.60, 0.59, 0.55), 0.55), "needle blue": matt("Wave blue", (0.050, 0.150, 0.30), 0.55),
        "bar low": column("Blued column", (0.105, 0.190, 0.300)), "bar high": column("Brass column", (0.480, 0.300, 0.105)), "bar resist": column("Rust red column", (0.200, 0.048, 0.030)), "floor": TQ.floor(), "arrow": TQ.arrow(),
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
