"""EP.77. The meshes of torque_geom as Blender objects, their materials and the light.

The light, the sky and the metals are EP.76's own (turbo_set: one real sky with its sun, muted worn metal, Poly Haven scans box-mapped
in the part's own coordinates). The place is this film's: a garage with its door open to the sky behind the lens (build_yard). Nothing here
shines by itself: no material has any emission, the arrows are matt paint in daylight."""

from __future__ import annotations

import math

import bpy
import numpy as np

from benchmarks.doorhandle import door_real as R
from benchmarks.turbocharger import turbo_set as TS
from benchmarks.wheel_off import wheel_world as WW

from . import torque_geom as G
from . import torque_sim as sim

K = G.MM * G.SCALE  # metres a drawn unit (2.5 mm)
sky = TS.sky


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


OIL_SHOWS = 0.04  # how much of what is behind the oil's face it covers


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
    mt = R.pbr("Flow arrow", (0.8, 0.8, 0.8), 0.86, 0.0, Specular_IOR_Level=0.15)
    TS._l(mt, TS.info_colour(mt), R.bsdf(mt).inputs["Base Color"])
    return mt


def brushed(name, tone, rough=0.34, metal=1.0):
    """A bar of brushed metal: lines along its length. (The picture stretches a bar's mesh, so the lines are read in the world.)"""
    mt = R.pbr(name, tone, rough, metal)
    at = TS._n(mt, "ShaderNodeNewGeometry").outputs["Position"]
    line = TS.stretched(mt, at, (14.0, 900.0, 900.0), 3.0)
    blotch = WW._noise(mt, at, 34.0, 5.0)
    col = WW._mix(mt, WW._ramp(mt, blotch, 0.35, 0.72), tone, tuple(0.72 * v for v in tone))
    rgh = TS.M(mt, "ADD", rough - 0.09, TS.mul(mt, line, 0.20))
    return TS.finish(mt, col, rgh, None, WW._bump(mt, line, 0.22, 0.0003))


def floor():
    """A garage's concrete: a worn scan, trowelled bays with a joint between them, dry dark blots and wet ones where oil has dripped."""
    mt = R.pbr("Garage floor", (0.20, 0.20, 0.19), 0.75)
    co = WW._co(mt)
    x, y = WW._sep(mt, co)[:2]
    scan = WW._hsv(mt, TS.tex(mt, "concrete_floor_worn_001", "diff", co, 1.5), s=0.55, v=1.05)
    cloud = WW._noise(mt, co, 1.3, 6.0, 0.62)
    col = WW._mix(mt, WW._ramp(mt, cloud, 0.34, 0.70), scan, WW._hsv(mt, scan, s=1.3, v=0.55))
    dust = WW._ramp(mt, WW._noise(mt, co, 5.0, 7.0, 0.70), 0.50, 0.78, 0.0, 0.30)
    col = WW._mix(mt, dust, col, (0.17, 0.160, 0.140))
    old = WW._ramp(mt, WW._noise(mt, co, 1.9, 9.0, 0.66, 0.4), 0.44, 0.72)  # soaked in long ago: no edge left
    drip = TS.mul(mt, WW._ramp(mt, WW._noise(mt, co, 3.4, 8.0, 0.62, 0.3), 0.57, 0.71), WW._ramp(mt, WW._noise(mt, co, 21.0, 5.0, 0.6), 0.25, 0.60, 0.45, 1.0))  # fresher, darker in its middle
    col = WW._mix(mt, TS.mul(mt, old, 0.62), col, (0.040, 0.035, 0.030))
    col = WW._mix(mt, TS.mul(mt, drip, 0.88), col, (0.017, 0.0140, 0.0110))
    joint = TS.M(mt, "MAXIMUM", *(WW._ramp(mt, TS.M(mt, "ABSOLUTE", TS.M(mt, "SUBTRACT", TS.M(mt, "FRACT", TS.M(mt, "ADD", TS.mul(mt, v, 1 / 2.4), k)), 0.5)), 0.0030, 0.0012) for v, k in ((x, 0.33), (y, 0.88))))
    col = WW._mix(mt, joint, col, (0.026, 0.024, 0.022))
    rgh = WW._ramp(mt, WW._bw(mt, TS.tex(mt, "concrete_floor_worn_001", "rough", co, 1.5)), 0.1, 0.9, 0.50, 0.86)
    rgh = WW._mixf(mt, drip, WW._mixf(mt, old, rgh, 0.46), 0.20)
    relief = WW._normal_map(mt, TS.tex(mt, "concrete_floor_worn_001", "nor_gl", co, 1.5), 0.55)
    return TS.finish(mt, col, rgh, None, WW._bump(mt, joint, -0.5, 0.004, relief))


def worn_paint(name, tone, rough=0.62, dirt=0.55, under=(0.055, 0.046, 0.040)):
    """Paint on something that lives in a garage: chalked, grimy, chipped to what is under it."""
    mt = R.pbr(name, tone, rough)
    co = WW._co(mt)
    col = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 2.2, 6.0, 0.64), 0.35, 0.75, 0.0, dirt), tone, tuple(0.42 * v for v in tone))
    chips = WW._ramp(mt, WW._noise(mt, co, 11.0, 7.0, 0.72), 0.66, 0.70)
    return TS.finish(mt, WW._mix(mt, chips, col, under), rough)


def garage_wall():
    """Plaster in two paints, a dark band to chest height and a pale wall over it, dirt climbing from the floor and runs down from the top."""
    mt = R.pbr("Garage wall", (0.4, 0.4, 0.38), 0.85)
    co = WW._co(mt)
    z = WW._sep(mt, co)[2]
    skin = WW._bw(mt, TS.tex(mt, "painted_plaster_wall", "diff", co, 2.2))
    low, high = (WW._mix(mt, WW._ramp(mt, skin, 0.30, 0.52), a, b) for a, b in (((0.036, 0.046, 0.044), (0.070, 0.086, 0.081)), ((0.21, 0.205, 0.185), (0.36, 0.35, 0.32))))
    edge = TS.M(mt, "ADD", z, TS.mul(mt, TS.M(mt, "SUBTRACT", WW._noise(mt, co, 9.0, 4.0), 0.5), 0.014))
    col = WW._mix(mt, WW._ramp(mt, edge, 0.985, 0.995), low, high)
    runs = WW._ramp(mt, TS.stretched(mt, co, (5.0, 5.0, 0.35), 5.0), 0.50, 0.74, 0.0, 0.55)
    col = WW._mix(mt, runs, col, (0.070, 0.062, 0.052))
    foot = TS.M(mt, "ADD", z, TS.mul(mt, WW._noise(mt, co, 3.0, 5.0), 0.35))
    return TS.finish(mt, WW._mix(mt, WW._ramp(mt, foot, 0.50, 0.12, 0.0, 0.85), col, (0.038, 0.034, 0.029)), 0.86)


def cardboard():
    mt = R.pbr("Cardboard", (0.24, 0.165, 0.098), 0.88)
    co = WW._co(mt)
    return TS.finish(mt, WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 6.0, 5.0), 0.35, 0.75), (0.25, 0.172, 0.104), (0.135, 0.092, 0.056)), 0.88)


def materials() -> dict:
    cast, machined = TS.cast, TS.machined
    return {
        "cast aluminium": cast("Cast aluminium", (0.46, 0.46, 0.45), 0.48, 0.95, size=0.13, bump=0.35), "sawn aluminium": machined("Sawn aluminium", (0.83, 0.83, 0.82), 0.27),
        "pump blades": section(machined("Pump blade aluminium", (0.74, 0.74, 0.73), 0.34, (60.0, 260.0, 260.0))),
        "blued steel": machined("Blued steel", (0.100, 0.155, 0.275), 0.34, (60.0, 90.0, 90.0)), "turbine blades": section(machined("Turbine blade steel", (0.150, 0.360, 0.800), 0.38, (60.0, 200.0, 200.0), metal=0.20)),
        "sawn blued steel": machined("Sawn blued steel", (0.135, 0.255, 0.520), 0.30), "propeller bronze": bronze_casting(), "steam turbine": machined("Turbine rotor steel", (0.44, 0.43, 0.41), 0.34, (60.0, 160.0, 160.0)),
        "stator aluminium": machined("Stator aluminium", (0.70, 0.66, 0.56), 0.33, (90.0, 160.0, 160.0)), "stator blades": section(machined("Stator blade aluminium", (0.72, 0.67, 0.56), 0.33, (90.0, 160.0, 160.0))),
        "steel": machined("Ground steel", (0.56, 0.56, 0.565), 0.24, (240.0, 60.0, 60.0)), "sawn steel": machined("Sawn steel", (0.66, 0.66, 0.665), 0.26), "flexplate": section(machined("Flexplate steel", (0.40, 0.39, 0.37), 0.36, (30.0, 90.0, 90.0))),
        "cast iron": cast("Cast iron", (0.150, 0.142, 0.135), 0.60, 0.7, rust=0.30), "sawn iron": machined("Sawn iron", (0.47, 0.455, 0.435), 0.34), "black steel": cast("Black steel", (0.030, 0.030, 0.031), 0.52, 0.6, bump=0.30),
        "zinc": machined("Zinc plate", (0.62, 0.60, 0.53), 0.38, (30.0, 30.0, 30.0)), "milled aluminium": machined("Milled aluminium", (0.80, 0.80, 0.795), 0.24, (60.0, 60.0, 60.0)),
        "bronze": machined("Bearing bronze", (0.70, 0.49, 0.32), 0.30, (300.0, 40.0, 40.0)), "brass": machined("Brass", (0.66, 0.47, 0.19), 0.30), "friction paper": friction(), "tyre": tyre(), "oil": oil(),
        "dial case": cast("Dial case", (0.050, 0.051, 0.053), 0.46, 0.5, bump=0.12), "dial white": R.pbr("Dial white", (0.62, 0.61, 0.57), 0.45), "dial black": R.pbr("Dial black", (0.012, 0.012, 0.012), 0.45),
        "dial red": R.pbr("Oxide red", (0.200, 0.046, 0.030), 0.72), "needle blue": R.pbr("Needle steel", (0.052, 0.066, 0.090), 0.46, 0.4),
        "bar in": brushed("Bar in", (0.050, 0.053, 0.060), 0.42, 0.85), "bar stator": brushed("Bar stator", (0.54, 0.395, 0.185), 0.36), "bar out": brushed("Bar out", (0.70, 0.70, 0.69), 0.30),
        "bar fuel": brushed("Bar fuel", (0.060, 0.064, 0.072), 0.46, 0.8), "gauge back": R.pbr("Gauge back", (0.40, 0.385, 0.345), 0.62), "floor": floor(), "arrow": arrow(),
    }


def bronze_casting():
    """A propeller's bronze: polished where the water ran, brown and a little green where it did not."""
    mt = TS.machined("Propeller bronze", (0.40, 0.265, 0.130), 0.38, (40.0, 40.0, 40.0))
    co = WW._co(mt)
    skin = R.bsdf(mt).inputs["Base Color"].links[0].from_socket
    old = WW._ramp(mt, WW._noise(mt, co, 24.0, 6.0, 0.66), 0.44, 0.68, 0.0, 0.85)
    col = WW._mix(mt, old, skin, (0.120, 0.082, 0.044))
    green = WW._ramp(mt, WW._noise(mt, co, 41.0, 5.0, 0.7), 0.60, 0.72, 0.0, 0.45)
    return TS.finish(mt, WW._mix(mt, green, col, (0.085, 0.125, 0.098)), WW._mixf(mt, old, 0.30, 0.56))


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


# ---------------------------------------------------------------- the garage (metres; the floor at z = 0, its open door behind the lens)


BACK, LEFT, RIGHT, HIGH, ROOF = 4.30, -4.2, 7.9, 3.1, 2.75  # (the roof covers the back of it only: the sky lights the rest)
CAR_AT = (3.55, 2.95)  # where the parked car's middle stands


def _box(x0, y0, z0, x1, y1, z1, bevel=0.0):
    return G.box((x0, y0, z0), (x1, y1, z1), bevel)


def _tool(kind, x, y, z):
    """A tool hung on the board, its outline flat against it."""
    s = 0.012
    if kind == "spanner":
        out = [(-0.012, -0.12), (0.012, -0.12), (0.016, 0.07), (0.036, 0.10), (0.030, 0.145), (0.010, 0.115), (-0.010, 0.115), (-0.030, 0.145), (-0.036, 0.10), (-0.016, 0.07)]
    elif kind == "hammer":
        out = [(-0.013, -0.17), (0.013, -0.17), (0.013, 0.09), (0.085, 0.09), (0.085, 0.135), (-0.055, 0.135), (-0.085, 0.10), (-0.013, 0.09)]
    elif kind == "saw":
        out = [(-0.21, -0.02), (-0.20, 0.035), (0.10, 0.075), (0.21, 0.080), (0.21, -0.055), (0.12, -0.050)]
    elif kind == "pliers":
        out = [(-0.045, -0.11), (-0.028, -0.115), (0.0, -0.01), (0.028, -0.115), (0.045, -0.11), (0.020, 0.03), (0.016, 0.10), (-0.016, 0.10), (-0.020, 0.03)]
    else:  # a screwdriver
        out = [(-0.016, 0.02), (0.016, 0.02), (0.016, 0.12), (-0.016, 0.12), (-0.016, 0.02), (-0.004, 0.02), (-0.004, -0.13), (0.004, -0.13), (0.004, 0.02)]
        return G.shift(G.join(G.xprism(out[:4], -s, 0.0), G.xprism([(-0.004, -0.13), (0.004, -0.13), (0.004, 0.03), (-0.004, 0.03)], -s, 0.0)), (x, y, z))
    return G.shift(G.xprism(out, -s, 0.0), (x, y, z))


def _tyre(x, y, z, lying=True):
    t = G.ring([(0.19, -0.095), (0.29, -0.105), (0.315, -0.075), (0.315, 0.075), (0.29, 0.105), (0.19, 0.095)], 48, "z" if lying else "y")
    ribs = [G.ring([(0.306, a), (0.322, a), (0.322, a + 0.026), (0.306, a + 0.026)], 48, "z" if lying else "y") for a in (-0.070, -0.031, 0.008, 0.047)]
    return G.shift(G.join(t, *ribs), (x, y, z))


def _can(x, y, z, r, h):
    return G.moved(G.lathe([(0.0, 0.0), (r, 0.0), (r, 0.33 * h), (r + 0.006, 0.34 * h), (r, 0.35 * h), (r, 0.66 * h), (r + 0.006, 0.67 * h), (r, 0.68 * h), (r, h), (r - 0.012, h), (r - 0.012, h - 0.012), (0.0, h - 0.012)], 36), (x, y, z))


def garage() -> dict:
    """{material: mesh} of what stands along the walls: a rack, a tool chest, a bench under its tool board, tyres, a drum, a jack."""
    out = {}

    def add(mat, *meshes):
        out.setdefault(mat, []).extend(meshes)

    rng = np.random.default_rng(77)
    b, w = BACK, 0.16
    add("wall", _box(LEFT - w, b, 0.0, RIGHT + w, b + w, HIGH), _box(LEFT - w, 0.6, 0.0, LEFT, b, HIGH), _box(RIGHT, 0.6, 0.0, RIGHT + w, b, HIGH))
    add("roof", _box(LEFT - w, ROOF, HIGH, RIGHT + w, b + w, HIGH + 0.14))
    for x in np.arange(LEFT + 0.7, RIGHT, 1.45):  # its joists
        add("roof", _box(x - 0.05, ROOF, HIGH - 0.20, x + 0.05, b, HIGH))
    for x in (LEFT + 1.55, 2.02, RIGHT - 1.7):  # posts let into the back wall, a pipe beside each
        add("wall post", _box(x - 0.11, b - 0.10, 0.0, x + 0.11, b, HIGH))
        add("dark steel", G.moved(G.lathe([(0.0, 0.0), (0.024, 0.0), (0.024, HIGH), (0.0, HIGH)], 14), (x + 0.20, b - 0.05, 0.0)))
    # the rack: five shelves of boxes, cans and an old gearbox
    x0, x1, y0, y1 = -3.95, -2.05, b - 0.56, b - 0.06
    for x in (x0, (x0 + x1) / 2, x1):
        for y in (y0, y1):
            add("dark steel", _box(x - 0.022, y - 0.022, 0.0, x + 0.022, y + 0.022, 2.1))
    for z in (0.12, 0.56, 1.00, 1.44, 1.88):
        add("dark steel", _box(x0 - 0.02, y0 - 0.02, z - 0.030, x1 + 0.02, y1 + 0.02, z))
        x = x0 + 0.05
        while x < x1 - 0.28:
            d = float(rng.uniform(0.16, 0.34))
            h = float(rng.uniform(0.14, 0.33))
            kind = rng.integers(0, 6)
            if kind < 3:
                add(("cardboard", "crate", "cardboard")[kind], _box(x, y0 + 0.02 + 0.05 * float(rng.random()), z, x + d, y1 - 0.06, z + h))
            elif kind < 5:
                add(("tin", "tin grey")[kind - 3], _can(x + d / 2, y0 + 0.14, z, min(0.095, d / 2 - 0.01), min(h, 0.26)), _can(x + d / 2 + 0.02, y0 + 0.36, z, min(0.095, d / 2 - 0.01), min(h, 0.24)))
            else:
                add("tin grey", _box(x, y0 + 0.06, z, x + d, y1 - 0.12, z + 0.6 * h, 0.03))
            x += d + float(rng.uniform(0.02, 0.09))
    # the tool chest on its castors
    x0, x1, y0, y1 = -1.80, -1.02, b - 0.62, b - 0.10
    add("chest", _box(x0, y0, 0.13, x1, y1, 0.96, 0.02), _box(x0 + 0.03, y0 + 0.03, 0.965, x1 - 0.03, y1 - 0.03, 1.36, 0.02))
    for z, h in ((0.17, 0.22), (0.41, 0.16), (0.59, 0.16), (0.77, 0.16), (1.00, 0.10), (1.12, 0.09), (1.23, 0.09)):
        k = 0.0 if z < 0.97 else 0.03
        add("chest", _box(x0 + 0.03 + k, y0 - 0.014 + k, z, x1 - 0.03 - k, y0 + 0.01 + k, z + h - 0.02))
        add("bright steel", _box(x0 + 0.12, y0 - 0.034 + k, z + h - 0.055, x1 - 0.12, y0 - 0.012 + k, z + h - 0.035))
    for x in (x0 + 0.08, x1 - 0.08):
        for y in (y0 + 0.08, y1 - 0.08):
            add("rubber", G.shift(G.lathe([(0.0, -0.02), (0.06, -0.02), (0.06, 0.02), (0.0, 0.02)], 24, "y"), (x, y, 0.06)), _box(x - 0.025, y - 0.03, 0.06, x + 0.025, y + 0.03, 0.14))
    # the workbench, a vice on it, the tool board over it
    x0, x1, y0, y1 = -0.72, 1.62, b - 0.74, b - 0.06
    add("bench wood", _box(x0, y0, 0.82, x1, y1, 0.89), _box(x0 + 0.06, y0 + 0.08, 0.20, x1 - 0.06, y1, 0.235))
    for x in (x0 + 0.08, (x0 + x1) / 2, x1 - 0.08):
        for y in (y0 + 0.07, y1 - 0.05):
            add("dark steel", _box(x - 0.035, y - 0.035, 0.0, x + 0.035, y + 0.035, 0.82))
    add("dark steel", _box(x0 + 0.08, y0 + 0.05, 0.70, x1 - 0.08, y0 + 0.08, 0.82))
    add("chest", _box(x0 + 0.14, y0 + 0.02, 0.62, x0 + 0.72, y1 - 0.1, 0.815), _box(x0 + 0.20, y0 + 0.16, 0.235, x0 + 0.74, y1 - 0.1, 0.50))
    add("cardboard", _box(x0 + 0.95, y0 + 0.16, 0.235, x0 + 1.33, y1 - 0.08, 0.52), _box(x0 + 1.62, y0 + 0.13, 0.235, x0 + 2.1, y1 - 0.12, 0.46))
    vx = x0 + 0.52
    add("vice", _box(vx - 0.09, y0 + 0.02, 0.89, vx + 0.09, y0 + 0.24, 0.93), _box(vx - 0.05, y0 + 0.03, 0.93, vx + 0.05, y0 + 0.20, 1.01), _box(vx - 0.085, y0 + 0.10, 1.00, vx + 0.085, y0 + 0.145, 1.085), _box(vx - 0.085, y0 - 0.02, 1.00, vx + 0.085, y0 + 0.03, 1.085))
    add("bright steel", G.shift(G.lathe([(0.0, -0.20), (0.013, -0.20), (0.013, 0.06), (0.0, 0.06)], 14, "y"), (vx, y0, 0.985)), _box(vx - 0.10, y0 - 0.19, 0.978, vx + 0.10, y0 - 0.176, 0.992))
    for x, r, h, m in ((0.15, 0.055, 0.17, "tin"), (0.29, 0.045, 0.13, "tin grey"), (0.40, 0.050, 0.22, "crate"), (1.32, 0.085, 0.24, "tin grey"), (1.50, 0.060, 0.17, "tin")):
        add(m, _can(x, b - 0.24, 0.89, r, h))
    add("cardboard", _box(0.62, b - 0.44, 0.89, 0.98, b - 0.16, 1.08))
    add("board", _box(x0 + 0.05, b - 0.030, 1.08, x1 - 0.05, b - 0.004, 1.98))
    kinds = ("spanner", "hammer", "spanner", "pliers", "driver", "spanner", "saw", "hammer", "driver", "pliers", "spanner")
    for row, z in enumerate((1.30, 1.70)):
        for i, x in enumerate(np.linspace(x0 + 0.22, x1 - 0.26, 9)):
            add("bright steel" if (i + row) % 3 else "vice", _tool(kinds[(i * 3 + row * 5) % len(kinds)], float(x), b - 0.030, z))
    # tyres, a drum, a trolley jack, cans on the floor
    for k in range(3):
        add("rubber", _tyre(-0.98 + 0.02 * k, b - 1.02, 0.105 + 0.212 * k))
    add("tin", _can(6.95, b - 0.55, 0.0, 0.29, 0.88))
    add("tin grey", _can(7.45, b - 0.42, 0.0, 0.29, 0.88), _can(-2.02, b - 0.98, 0.0, 0.14, 0.34))
    for k in range(4):
        add("rubber", _tyre(6.55 + 0.02 * (k % 2), b - 1.35, 0.105 + 0.212 * k))
    add("chest", _box(6.05, 3.92, 0.0, 6.42, b - 0.02, 1.62, 0.02))
    add("vice", _box(-0.35, b - 1.30, 0.06, 0.32, b - 1.08, 0.13, 0.03), _box(-0.35, b - 1.26, 0.12, -0.18, b - 1.12, 0.22))
    add("dark steel", G.sweep([(0.28, b - 1.19, 0.11), (0.55, b - 1.19, 0.40), (0.82, b - 1.19, 0.72)], 0.016, 12))
    # the back wall's right half: a roller door, shut
    for k in range(26):
        z = 0.05 + 0.098 * k
        add("shutter", G.shift(G.xprism([(2.42, 0.0), (6.0, 0.0), (6.0, 0.086), (2.42, 0.086)], -0.035, 0.0), (0, b, z)), G.shift(G.xprism([(2.42, 0.086), (6.0, 0.086), (6.0, 0.098), (2.42, 0.098)], -0.014, 0.0), (0, b, z)))
    add("dark steel", _box(2.34, b - 0.09, 0.0, 2.43, b, 2.62), _box(5.99, b - 0.09, 0.0, 6.02, b, 2.62), _box(2.34, b - 0.30, 2.58, 6.02, b, 2.92))
    return {m: G.join(*meshes) for m, meshes in out.items()}


def garage_materials() -> dict:
    return {
        "wall": garage_wall(), "wall post": worn_paint("Wall post", (0.23, 0.225, 0.205), 0.85), "roof": worn_paint("Roof", (0.105, 0.085, 0.064), 0.9), "dark steel": worn_paint("Dark steel", (0.040, 0.041, 0.043), 0.5),
        "cardboard": cardboard(), "crate": worn_paint("Crate", (0.060, 0.078, 0.092), 0.6), "tin": worn_paint("Tin", (0.150, 0.056, 0.038), 0.5), "tin grey": worn_paint("Grey tin", (0.205, 0.205, 0.195), 0.45),
        "chest": worn_paint("Tool chest", (0.155, 0.034, 0.026), 0.42, 0.5), "bright steel": TS.machined("Hand tools", (0.52, 0.52, 0.51), 0.34), "bench wood": worn_paint("Bench wood", (0.165, 0.105, 0.058), 0.8, 0.8),
        "vice": worn_paint("Vice", (0.055, 0.072, 0.082), 0.5), "board": worn_paint("Tool board", (0.21, 0.165, 0.110), 0.85), "rubber": tyre(), "shutter": worn_paint("Shutter", (0.185, 0.195, 0.190), 0.55, 0.65),
    }


CAR_ROOT = "CC0 detailed sedan animated as a rigid car"


def parked_car(source):
    """The pinned CC0 sedan the workflows hand to every renderer, parked across the back of the garage: one still mesh, in dull dark paint."""
    with bpy.data.libraries.load(str(source), link=False) as (have, take):
        take.objects = list(have.objects)
    got = [o for o in take.objects if o is not None]
    parts = [o for o in got if o.type == "MESH" and o.parent is not None and o.parent.name == CAR_ROOT]
    if not parts:
        raise ValueError(f"no {CAR_ROOT!r} in {source}")
    paint = R.pbr("Car paint", (0.040, 0.047, 0.053), 0.30, 0.35, Coat_Weight=0.8, Coat_Roughness=0.06)
    skin = {"blue": paint, "glass": R.pbr("Car window", (0.010, 0.012, 0.013), 0.06), "rubber": tyre(), "chrome": R.pbr("Car chrome", (0.62, 0.62, 0.62), 0.20, 1.0), "steel": R.pbr("Car steel", (0.30, 0.30, 0.30), 0.35, 1.0),
            "lamp": R.pbr("Car lamp", (0.085, 0.088, 0.090), 0.10), "tail": R.pbr("Car tail lamp", (0.16, 0.012, 0.010), 0.15), "white": R.pbr("Car plate", (0.35, 0.35, 0.33), 0.5)}
    dark = R.pbr("Car black", (0.014, 0.014, 0.015), 0.5)
    V, F, slot, mats = [], [], [], [dark, *skin.values()]
    where = {None: 0, **{k: i for i, k in enumerate(skin, 1)}}
    n = 0
    for o in parts:
        m = np.array(o.matrix_parent_inverse @ o.matrix_basis)
        co = np.empty(3 * len(o.data.vertices), np.float32)
        o.data.vertices.foreach_get("co", co)
        V.append(co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
        names = [(q.name.split(".")[0] if q else "") for q in o.data.materials]
        for p in o.data.polygons:
            F.append(tuple(i + n for i in p.vertices))
            slot.append(where.get(names[p.material_index] if p.material_index < len(names) else "", 0))
        n += len(o.data.vertices)
    V = np.concatenate(V)
    V = np.stack([-V[:, 1], V[:, 0], V[:, 2] - V[:, 2].min()], 1)  # (it lies along y, its nose at -y: turned to lie along x, nose at +x)
    V[:, 0] *= -1  # (nose at -x, toward the picture's middle)
    V[:, 1] *= -1
    for o in got:
        bpy.data.objects.remove(o)
    return TS.obj("Parked car", V + (*CAR_AT, 0.0), F, mats, "scenery", slot)


def build_yard(Mt, source) -> list:
    """The garage round the set: walls, roof, what stands along them, and the parked car. All of it is scenery: out of focus, never measured."""
    Gm = garage_materials()
    out = [TS.obj(f"Garage {name}", V, F, [Gm[name]], "scenery") for name, (V, F) in garage().items()]
    return out + [parked_car(source)]


def emitters() -> list[str]:
    """The names of materials that would shine by themselves (there is none)."""
    out = []
    for mt in bpy.data.materials:
        for n in mt.node_tree.nodes if mt.use_nodes else ():
            s = n.inputs.get("Emission Strength")
            if n.type == "EMISSION" or (n.type == "BSDF_PRINCIPLED" and s is not None and (s.is_linked or s.default_value > 0)):
                out.append(mt.name)
    return out
