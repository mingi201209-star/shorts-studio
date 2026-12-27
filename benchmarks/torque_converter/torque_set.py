"""EP.77. The meshes of torque_geom as Blender objects, their materials and the light.

The light, the sky, the scans and the metals are EP.76's own (turbo_set: one real sky with its sun, muted worn metal, Poly Haven scans box-mapped
in the part's own coordinates). Nothing here shines by itself: no material has any emission, the arrows are matt paint in daylight."""

from __future__ import annotations

import bpy
import numpy as np

from benchmarks.doorhandle import door_real as R
from benchmarks.turbocharger import turbo_set as TS
from benchmarks.wheel_off import wheel_world as WW

from . import torque_geom as G
from . import torque_sim as sim

K = G.MM * G.SCALE  # metres a drawn unit (2.5 mm)
build_yard, sky = TS.build_yard, TS.sky


def section(mt):
    """A whole wheel in the section: what has turned in front of the cut is left out of the picture (and casts no shadow)."""
    y = WW._sep(mt, TS._n(mt, "ShaderNodeNewGeometry").outputs["Position"])[1]
    return TS.see_through(mt, TS.M(mt, "GREATER_THAN", y, G.CUT_BLADES * K))


def friction():
    """Friction paper: dark, dry, with fibres in it."""
    mt = R.pbr("Friction paper", (0.24, 0.150, 0.085), 0.86)
    co = WW._co(mt)
    k = WW._ramp(mt, WW._noise(mt, co, 210.0, 5.0, 0.7), 0.35, 0.70)
    return TS.finish(mt, WW._mix(mt, k, (0.19, 0.115, 0.062), (0.33, 0.215, 0.125)), None, None, WW._bump(mt, WW._noise(mt, co, 320.0, 4.0), 0.4, 0.0006))


def tyre():
    mt = R.pbr("Tyre rubber", (0.022, 0.022, 0.023), 0.78)
    co = WW._co(mt)
    dust = WW._ramp(mt, WW._noise(mt, co, 16.0, 5.0), 0.40, 0.75, 0.0, 0.40)
    return TS.finish(mt, WW._mix(mt, dust, (0.020, 0.020, 0.021), (0.10, 0.095, 0.085)), None, None, WW._bump(mt, WW._noise(mt, co, 300.0, 3.0), 0.25, 0.0006))


OIL_SHOWS = 0.13  # how much of what is behind the oil's face it covers


def oil():
    """The oil in the cut: a still amber sheet the blades show through, deeper in slow folds. No motion of its own."""
    mt = R.pbr("Converter oil", (0.33, 0.135, 0.020), 0.10, 0.0, Coat_Weight=0.6, Coat_Roughness=0.03, IOR=1.47)
    fold = WW._noise(mt, WW._co(mt), 9.0, 3.0, 0.5, 1.2)
    TS.finish(mt, WW._mix(mt, WW._ramp(mt, fold, 0.35, 0.70), (0.44, 0.170, 0.018), (0.50, 0.205, 0.026)), None, None, WW._bump(mt, fold, 0.10, 0.003))
    share = TS._n(mt, "ShaderNodeValue")
    share.outputs[0].default_value = OIL_SHOWS
    return TS.see_through(mt, share.outputs[0])


def arrow():
    """An arrow: matt paint in the flow's own colour (the object's)."""
    mt = R.pbr("Flow arrow", (0.8, 0.8, 0.8), 0.60)
    TS._l(mt, TS.info_colour(mt), R.bsdf(mt).inputs["Base Color"])
    return mt


def paint(name, colour, rough=0.42):
    return R.pbr(name, colour, rough, 0.0, Coat_Weight=0.25, Coat_Roughness=0.2)


def materials() -> dict:
    cast, machined = TS.cast, TS.machined
    return {
        "cast aluminium": cast("Cast aluminium", (0.46, 0.46, 0.45), 0.48, 0.95, size=0.13, bump=0.35), "sawn aluminium": machined("Sawn aluminium", (0.83, 0.83, 0.82), 0.27),
        "pump blades": section(machined("Pump blade aluminium", (0.74, 0.74, 0.73), 0.34, (60.0, 260.0, 260.0))),
        "blued steel": machined("Blued steel", (0.115, 0.150, 0.215), 0.34, (60.0, 90.0, 90.0)), "turbine blades": section(machined("Turbine blade steel", (0.175, 0.225, 0.315), 0.32, (60.0, 200.0, 200.0))),
        "stator aluminium": machined("Stator aluminium", (0.70, 0.66, 0.56), 0.33, (90.0, 160.0, 160.0)), "stator blades": section(machined("Stator blade aluminium", (0.72, 0.67, 0.56), 0.33, (90.0, 160.0, 160.0))),
        "steel": machined("Ground steel", (0.56, 0.56, 0.565), 0.24, (240.0, 60.0, 60.0)), "sawn steel": machined("Sawn steel", (0.66, 0.66, 0.665), 0.26), "flexplate": section(machined("Flexplate steel", (0.40, 0.39, 0.37), 0.36, (30.0, 90.0, 90.0))),
        "cast iron": cast("Cast iron", (0.150, 0.142, 0.135), 0.60, 0.7, rust=0.30), "sawn iron": machined("Sawn iron", (0.47, 0.455, 0.435), 0.34), "black steel": cast("Black steel", (0.030, 0.030, 0.031), 0.52, 0.6, bump=0.30),
        "zinc": machined("Zinc plate", (0.62, 0.60, 0.53), 0.38, (30.0, 30.0, 30.0)), "milled aluminium": machined("Milled aluminium", (0.80, 0.80, 0.795), 0.24, (60.0, 60.0, 60.0)),
        "bronze": machined("Bearing bronze", (0.70, 0.49, 0.32), 0.30, (300.0, 40.0, 40.0)), "brass": machined("Brass", (0.66, 0.47, 0.19), 0.30), "friction paper": friction(), "tyre": tyre(), "oil": oil(),
        "dial case": cast("Dial case", (0.050, 0.051, 0.053), 0.46, 0.5, bump=0.12), "dial white": R.pbr("Dial white", (0.62, 0.61, 0.57), 0.45), "dial black": R.pbr("Dial black", (0.012, 0.012, 0.012), 0.45),
        "dial red": R.pbr("Dial red", (0.46, 0.022, 0.012), 0.45), "needle blue": R.pbr("Needle blue", (0.030, 0.085, 0.24), 0.42),
        "bar in": paint("Bar in", (0.055, 0.135, 0.33)), "bar stator": paint("Bar stator", (0.66, 0.27, 0.025)), "bar out": paint("Bar out", (0.52, 0.51, 0.47)), "bar fuel": paint("Bar fuel", (0.075, 0.24, 0.105)),
        "bench steel": TS.bench_steel(), "ground": TS.ground(), "arrow": arrow(),
    }


def build_parts(Mt) -> dict:
    out = {}
    for name, ((V, F, fm), _, part, mats) in G.parts().items():
        out[name] = TS.obj(name, np.asarray(V) * K, F, [Mt[m] for m in mats], part, [0] * len(F) if len(mats) == 1 else fm)
    out["Oil"].visible_shadow = False
    return out


def reshape_band(o, a, b):
    """The wedge between the two needles, as wide as they stand apart (the only mesh that changes its shape)."""
    V, _ = G.wedge(b, a)
    o.data.vertices.foreach_set("co", (np.asarray(V) * K).astype(np.float32).reshape(-1))
    o.data.update()


def build_marks(Mt) -> dict:
    V, F = G.arrow_mark()
    arrows = [TS.obj(f"Flow arrow {i:02d}", np.asarray(V), F, [Mt["arrow"]], "fx") for i in range(sim.ARROWS)]
    for o in arrows:
        o.visible_shadow = False
    return dict(arrows=arrows)


def emitters() -> list[str]:
    """The names of materials that would shine by themselves (there is none)."""
    out = []
    for mt in bpy.data.materials:
        for n in mt.node_tree.nodes if mt.use_nodes else ():
            s = n.inputs.get("Emission Strength")
            if n.type == "EMISSION" or (n.type == "BSDF_PRINCIPLED" and s is not None and (s.is_linked or s.default_value > 0)):
                out.append(mt.name)
    return out
