"""EP.73. The meshes of cv_boot_sim as Blender objects, their worn materials, and the light they stand in.

Three sets share one sunlit shoulder of EP.66's highway: the car's front corner seen from under the bonnet's side (the body left out
so that the sun reaches in), the joint opened on a steel rig, and the CC0 sedan. Black rubber, black grease, ground and rusty steel,
road dirt: nothing painted bright, nothing that glows, and no liquid you could see through."""

from __future__ import annotations

import math

import numpy as np

import bpy
from mathutils import Vector

from benchmarks.brake_vanes import vane_set as VS
from benchmarks.doorhandle import door_real as R
from benchmarks.muffler_drain import muffler_set as MS
from benchmarks.wheel_off import wheel_set as WS
from benchmarks.wheel_off import wheel_world as WW

from . import cv_boot_geom as G
from . import cv_boot_sim as sim

SUN_FROM, SUN_ELEV = (0.45, -0.89), 24.0  # over the lens's right shoulder in the corner and on the rig
CAR_SUN = (-0.93, 0.36)  # raking along the car's near side in the two car shots
SUN_COLOUR = (1.0, 0.76, 0.54)
SKY, SUN = 0.75, 6.0  # EP.66's light
_l = MS._l

# ---------------------------------------------------------------- what a material reads


def _attr(mt, name, out="Fac"):
    n = WS._n(mt, "ShaderNodeAttribute")
    n.attribute_name = name
    return n.outputs[out]


def _rest(mt):
    """Where this point sits on its own part: the texture rides on what turns, bends and tears."""
    return _attr(mt, "rest", "Vector")


def _tint(mt):
    """(wear, thrown grease, wet grit): cv_boot_sim.tint."""
    return WW._sep(mt, WS._n(mt, "ShaderNodeObjectInfo").outputs["Color"])


def _mul(mt, *v):
    out = v[0]
    for w in v[1:]:
        out = WW._math(mt, "MULTIPLY", out, w)
    return out


def _max(mt, a, b):
    return WW._math(mt, "MAXIMUM", a, b)


def _cells(mt, vec, scale, feature="DISTANCE_TO_EDGE"):
    n = WS._n(mt, "ShaderNodeTexVoronoi", feature=feature, Scale=scale)
    _l(mt, vec, n.inputs["Vector"])
    return n.outputs["Distance"]


def _around(mt, co):
    """Coordinates that run round the x axis: (x, angle x 45 mm, radius), for marks that follow a turned surface."""
    x, y, z = WW._sep(mt, co)
    a = WW._math(mt, "ARCTAN2", z, y)
    r = WW._math(mt, "SQRT", WW._math(mt, "ADD", _mul(mt, y, y), _mul(mt, z, z)))
    n = WS._n(mt, "ShaderNodeCombineXYZ")
    for i, v in enumerate((x, _mul(mt, a, 0.045), r)):
        _l(mt, v, n.inputs[i])
    return n.outputs[0], x, a, r


def _set(mt, colour=None, rough=None, metallic=None, normal=None):
    b = R.bsdf(mt)
    for name, v in (("Base Color", colour), ("Roughness", rough), ("Metallic", metallic), ("Normal", normal)):
        if v is not None:
            _l(mt, v, b.inputs[name])
    return mt


def _now(mt, name):
    """What feeds an input now: its link, or its number."""
    s = R.bsdf(mt).inputs[name]
    if s.is_linked:
        return s.links[0].from_socket
    v = s.default_value
    return tuple(v)[:3] if hasattr(v, "__len__") else float(v)


# ---------------------------------------------------------------- metals


def metal(name, colour, rough, grime=0.35, grain=None, bump=0.12, rust=0.0, metallic=1.0, dirt=(0.075, 0.060, 0.046), turned=False):
    """Worn bare metal: its rolled, turned or cast grain, a film of road dirt in blotches, rust starting where the dirt sits."""
    mt = R.pbr(name, colour, rough, metallic)
    co = _rest(mt)
    lay = _around(mt, co)[0] if turned else co
    fine = WW._noise(mt, MS._stretched(mt, lay, grain or (1, 1, 1)), 900.0 if grain is None else 260.0, 6.0)
    film = WW._ramp(mt, WW._noise(mt, co, 46.0, 7.0, 0.62), 0.42, 0.74, 0.0, grime)
    base = WW._mix(mt, WW._ramp(mt, fine, 0.3, 0.7, 0.0, 0.40), colour, tuple(0.58 * c for c in colour))
    base = WW._mix(mt, film, base, dirt)
    shut = film
    if rust:
        big = WW._noise(mt, co, 85.0, 9.0, 0.66)
        spots = WW._ramp(mt, big, 0.62 - 0.14 * rust, 0.76 - 0.12 * rust)
        base = WW._mix(mt, spots, base, MS._rust_colour(mt, co)[0])
        shut = _max(mt, film, spots)
    return _set(mt, base, WW._math(mt, "ADD", WW._mixf(mt, shut, rough, 0.82), WW._ramp(mt, fine, 0.3, 0.7, -0.06, 0.08), clamp=True),
                WW._mixf(mt, shut, metallic, 0.14 * metallic), WW._bump(mt, fine, bump, 0.0004))


def running(name, colour, rough, ball=False):
    """Hardened, ground steel that the balls run on. Wear (object colour) brings the loaded lines: darker bands scored along the
    track, a few spalled pits, a thin brown stain. It stays steel: a worn ball still mirrors the sky, only softer and darker."""
    mt = R.pbr(name, colour, rough, 1.0)
    co = _rest(mt)
    lay = _around(mt, co)[0]
    wear = _tint(mt)[0]
    ground = WW._noise(mt, MS._stretched(mt, lay, (1.0, 14.0, 1.0)), 420.0, 5.0)
    scores = WW._noise(mt, MS._stretched(mt, lay, (0.7, 34.0, 1.0)), 150.0, 4.0, 0.7)
    if ball:  # the line this ball has run on since it began to wear: a dull belt round it with a wandering edge
        q = WW._sep(mt, co)
        off = WW._math(mt, "ADD", WW._math(mt, "ADD", _mul(mt, q[0], 0.62), _mul(mt, q[1], 0.50)), _mul(mt, q[2], 0.60))
        off = WW._math(mt, "ADD", off, _mul(mt, WW._math(mt, "SUBTRACT", WW._noise(mt, co, 170.0, 3.0), 0.5), 0.0034))
        belt = WW._ramp(mt, WW._math(mt, "ABSOLUTE", off), 0.0027, 0.0014)
        band = WW._math(mt, "ADD", _mul(mt, belt, 0.50), 0.50)
    else:
        band = _attr(mt, "band")
    worn = _mul(mt, band, wear)
    # spalls: flakes gone from the loaded line, in a few places only, ragged and drawn out along the rolling
    where = WW._ramp(mt, WW._noise(mt, co, 210.0 if ball else 95.0, 2.0), *((0.42, 0.50) if ball else (0.43, 0.50)))
    pits = _mul(mt, WW._ramp(mt, WW._noise(mt, co if ball else MS._stretched(mt, lay, (1.0, 0.55, 1.0)), 430.0, 4.0, 0.6), *((0.572, 0.602) if ball else (0.55, 0.585))), where, WW._ramp(mt, worn, *((0.30, 0.62) if ball else (0.18, 0.62))))
    dust = _mul(mt, WW._ramp(mt, WW._noise(mt, co, 130.0, 7.0, 0.66), 0.50, 0.72), wear, 0.16 if ball else 0.25)
    base = WW._mix(mt, WW._ramp(mt, ground, 0.3, 0.7, 0.0, 0.30), colour, tuple(0.66 * c for c in colour))
    if ball:  # (the whole ball has gone grey: it rolls on every side of itself)
        base = WW._mix(mt, _mul(mt, wear, 0.75), base, (0.25, 0.245, 0.235))
    else:  # old grease has stained the lands no ball reaches, so each groove stands out from the sphere it is cut into
        base = WW._mix(mt, _mul(mt, _attr(mt, "land"), wear, 0.80), base, (0.120, 0.112, 0.102))
    if ball:
        base = WW._mix(mt, _mul(mt, WW._ramp(mt, worn, 0.40, 0.95), WW._ramp(mt, scores, 0.36, 0.58, 0.65, 1.0)), base, (0.115, 0.108, 0.098))
    else:
        base = WW._mix(mt, _mul(mt, WW._ramp(mt, worn, 0.15, 0.70), WW._ramp(mt, scores, 0.36, 0.56, 0.55, 1.0)), base, (0.150, 0.138, 0.124))
    base = WW._mix(mt, dust, base, (0.115, 0.070, 0.044))
    base = WW._mix(mt, pits, base, (0.034, 0.029, 0.025) if ball else (0.026, 0.021, 0.017))
    dull = _max(mt, _mul(mt, worn, 0.72 if ball else 0.90), _max(mt, dust, pits))
    if not ball:
        dull = _max(mt, dull, _mul(mt, _attr(mt, "land"), wear, 0.75))
    height = WW._math(mt, "SUBTRACT", _mul(mt, ground, 0.10), WW._math(mt, "ADD", pits, _mul(mt, worn, scores, 0.20 if ball else 0.45)))
    return _set(mt, base, WW._mixf(mt, dull, WW._ramp(mt, ground, 0.3, 0.7, rough * 0.8, rough * 1.3), 0.40 if ball else 0.50),
                WW._mixf(mt, _max(mt, dust, pits), 1.0, 0.70 if ball else 0.45), WW._bump(mt, height, 0.55, 0.00025))


def sawn():
    """The cutaway's face: milled steel with the cutter's arcs still on it."""
    mt = R.pbr("Milled section", (0.42, 0.41, 0.39), 0.38, 1.0)
    co = _rest(mt)
    x, y, z = WW._sep(mt, co)
    r = WW._math(mt, "SQRT", WW._math(mt, "ADD", _mul(mt, y, y), _mul(mt, z, z)))
    # (the feed was by hand: the marks crowd, open and fade, they are no draughtsman's hatching)
    drift = _mul(mt, WW._noise(mt, co, 70.0, 4.0, 0.6), 34.0)
    arcs = WW._math(mt, "SINE", WW._math(mt, "ADD", drift, WW._math(mt, "ADD", _mul(mt, x, 5200.0), _mul(mt, r, r, 90000.0))))
    fine = WW._noise(mt, co, 1100.0, 4.0)
    h = WW._math(mt, "ADD", _mul(mt, arcs, WW._ramp(mt, WW._noise(mt, co, 120.0, 3.0), 0.35, 0.65, 0.04, 0.14)), fine)
    return _set(mt, WW._mix(mt, WW._ramp(mt, fine, 0.3, 0.7), (0.43, 0.42, 0.40), (0.31, 0.30, 0.285)), WW._ramp(mt, h, 0.0, 1.3, 0.30, 0.48), normal=WW._bump(mt, h, 0.16, 0.0002))


def disc():
    """A used front disc: two swept rings turned bright by the pads, everything else brown."""
    mt = R.pbr("Used brake disc", (0.40, 0.39, 0.375), 0.30, 1.0)
    co = _rest(mt)
    lay, x, a, r = _around(mt, co)
    swept = _mul(mt, WW._ramp(mt, r, 0.0975, 0.0995), WW._ramp(mt, r, 0.1385, 0.1370))
    rings = WW._noise(mt, MS._stretched(mt, lay, (0.0, 0.25, 22.0)), 130.0, 5.0, 0.7)
    rust, big, fine = MS._rust_colour(mt, co)
    bare = WW._mix(mt, WW._ramp(mt, rings, 0.34, 0.66), (0.43, 0.42, 0.405), (0.22, 0.21, 0.20))
    return _set(mt, WW._mix(mt, swept, rust, bare), WW._mixf(mt, swept, 0.86, WW._ramp(mt, rings, 0.3, 0.7, 0.22, 0.42)), WW._mixf(mt, swept, 0.10, 1.0),
                WW._bump(mt, WW._mixf(mt, swept, fine, _mul(mt, rings, 0.35)), 0.35, 0.0005))


# ---------------------------------------------------------------- rubber, grease, dirt


GREASE = (0.0105, 0.0098, 0.0084)  # molybdenum grease: nearly black, faintly brown where it is thin


def rubber(name="Boot rubber", aged=True):
    """Matte moulded rubber: a fine grain, road dust on the ribs, hairline cracks across the creases, then the grease that came out."""
    mt = R.pbr(name, (0.021, 0.0205, 0.020), 0.70)
    R.bsdf(mt).inputs["Specular IOR Level"].default_value = 0.27
    co = _rest(mt)
    lay, x, a, r = _around(mt, co)
    _, thrown, wet = _tint(mt)
    grain = WW._noise(mt, co, 1500.0, 5.0, 0.6)
    crease, crown = _attr(mt, "crease"), _attr(mt, "crown")
    dust = _mul(mt, WW._ramp(mt, WW._noise(mt, co, 70.0, 8.0, 0.66), 0.40, 0.72), WW._ramp(mt, crease, 0.55, 0.05, 0.25, 1.0), WW._ramp(mt, crown, 0.02, 0.60, 1.0, 0.05), 0.50)
    colour = WW._mix(mt, WW._ramp(mt, grain, 0.35, 0.65), (0.0235, 0.0225, 0.0215), (0.0165, 0.016, 0.0155))
    colour = WW._mix(mt, _mul(mt, crown, 0.88), colour, (0.0080, 0.0078, 0.0076))  # (the crowns are rubbed clean and dark, the dust stays on the walls)
    colour = WW._mix(mt, dust, colour, (0.088, 0.077, 0.063))
    rough = WW._ramp(mt, grain, 0.3, 0.7, 0.62, 0.80)
    height = _mul(mt, grain, 0.22)
    if aged:
        # ozone cracks: long cells that run round the crease, only where the fold works
        lines = WW._ramp(mt, _cells(mt, MS._stretched(mt, lay, (7.0, 0.42, 0.0)), 210.0), 0.060, 0.010)
        fold = WW._ramp(mt, WW._math(mt, "ADD", crease, _mul(mt, WW._noise(mt, co, 120.0, 4.0), 0.35)), 0.55, 0.98)
        cracks = _mul(mt, lines, fold, WW._ramp(mt, WW._noise(mt, co, 240.0, 3.0), 0.42, 0.60, 0.10, 0.75))  # (fine, broken lines: no stitching)
        colour = WW._mix(mt, cracks, colour, (0.0045, 0.0042, 0.004))
        height = WW._math(mt, "SUBTRACT", height, cracks)
    film = _mul(mt, _attr(mt, "grease"), thrown)
    lumps = WW._noise(mt, co, 190.0, 6.0, 0.6)
    film = WW._ramp(mt, WW._math(mt, "ADD", film, _mul(mt, WW._math(mt, "SUBTRACT", lumps, 0.5), 0.9)), 0.40, 0.58)
    # road water: it runs round the ribs and lies in the folds, darker and a little shinier than the dust it wets
    mud = _mul(mt, WW._ramp(mt, WW._noise(mt, MS._stretched(mt, lay, (1.0, 0.30, 1.0)), 115.0, 7.0, 0.66), 0.49, 0.58), wet, 0.80)
    colour = WW._mix(mt, film, colour, GREASE)
    colour = WW._mix(mt, mud, colour, (0.040, 0.033, 0.026))
    rough = WW._mixf(mt, film, rough, WW._ramp(mt, lumps, 0.3, 0.7, 0.58, 0.72))
    rough = WW._mixf(mt, mud, rough, 0.30)
    normal = WW._bump(mt, height, 0.55, 0.00035)
    normal = WW._bump(mt, _mul(mt, WW._math(mt, "ADD", lumps, 0.6), film), 0.20, 0.0008, normal)
    return _set(mt, colour, rough, normal=normal)


def fibre():
    """Where the rubber gave way: a torn, matte grey-black section with short threads of its cord."""
    mt = R.pbr("Torn rubber section", (0.028, 0.026, 0.024), 0.94)
    co = _rest(mt)
    pull = WW._noise(mt, MS._stretched(mt, co, (1.0, 5.0, 5.0)), 520.0, 6.0, 0.7)
    return _set(mt, WW._mix(mt, WW._ramp(mt, pull, 0.36, 0.68), (0.016, 0.0155, 0.015), (0.052, 0.047, 0.041)), normal=WW._bump(mt, pull, 0.9, 0.0006))


def grease():
    """Molybdenum grease: an opaque, near-black paste. It is dull between its crests, dragged into fine oily strings and gritty close
    up; only wet spots on the crests catch a small highlight, and it goes faintly brown or blue-grey where it is thin."""
    mt = R.pbr("Black joint grease", GREASE, 0.50, Coat_Weight=0.2, Coat_Roughness=0.17)
    b = R.bsdf(mt)
    b.inputs["Specular IOR Level"].default_value = 0.17
    co = _rest(mt)
    lay = _around(mt, co)[0]
    lobes = WW._noise(mt, co, 150.0, 3.0, 0.5, 0.5)
    strings = WW._noise(mt, MS._stretched(mt, lay, (1.0, 0.14, 0.4)), 480.0, 4.0, 0.55, 0.6)
    fine = WW._noise(mt, co, 2600.0, 4.0)
    wet = _mul(mt, WW._ramp(mt, WW._noise(mt, co, 420.0, 3.0), 0.52, 0.64), WW._ramp(mt, lobes, 0.42, 0.60))
    worn = _tint(mt)[0]
    colour = WW._mix(mt, WW._ramp(mt, lobes, 0.50, 0.76), (0.0070, 0.0068, 0.0064), (0.0150, 0.0122, 0.0092))
    colour = WW._mix(mt, WW._ramp(mt, strings, 0.55, 0.72, 0.0, 0.5), colour, (0.0118, 0.0124, 0.0135))
    colour = WW._mix(mt, _mul(mt, worn, WW._ramp(mt, fine, 0.58, 0.66)), colour, (0.13, 0.10, 0.075))
    _l(mt, _mul(mt, wet, 0.75), b.inputs["Coat Weight"])
    height = WW._math(mt, "ADD", WW._math(mt, "ADD", lobes, _mul(mt, strings, 0.40)), _mul(mt, fine, 0.06))
    return _set(mt, colour, WW._ramp(mt, strings, 0.3, 0.7, 0.44, 0.62), normal=WW._bump(mt, height, 0.60, 0.0011))


def grit(name, a, b, rough, bump=0.5):
    mt = R.pbr(name, a, rough)
    co = _rest(mt)
    n = WW._noise(mt, co, 700.0, 5.0)
    return _set(mt, WW._mix(mt, WW._ramp(mt, n, 0.35, 0.65), a, b), normal=WW._bump(mt, n, bump, 0.0002))


def tyre():
    """Dusty road tyre: brown grit in the tread, paler scuffs round the shoulder, a sidewall with fine moulded rings."""
    mt = R.pbr("Road tyre", (0.030, 0.029, 0.027), 0.82)
    co = _rest(mt)
    lay, x, a, r = _around(mt, co)
    grain = WW._noise(mt, co, 260.0, 7.0, 0.65)
    side = WW._ramp(mt, r, 0.300, 0.288)
    rings = _mul(mt, WW._math(mt, "SINE", _mul(mt, r, 1900.0)), side)
    dust = WW._ramp(mt, WW._noise(mt, co, 17.0, 8.0, 0.66), 0.40, 0.70, 0.10, 0.45)
    c = WW._mix(mt, WW._ramp(mt, grain, 0.35, 0.65), (0.036, 0.034, 0.032), (0.020, 0.0195, 0.019))
    return _set(mt, WW._mix(mt, dust, c, (0.082, 0.072, 0.058)), WW._ramp(mt, grain, 0.3, 0.7, 0.72, 0.92),
                normal=WW._bump(mt, WW._math(mt, "ADD", _mul(mt, rings, 0.35), grain), 0.45, 0.0007))


def plastic(name, colour, rough, dust=0.6):
    mt = R.pbr(name, colour, rough)
    co = _rest(mt)
    fine, film = WW._noise(mt, co, 800.0, 5.0), WW._ramp(mt, WW._noise(mt, co, 13.0, 9.0, 0.66), 0.40, 0.70, 0.05, dust)
    return _set(mt, WW._mix(mt, film, colour, (0.105, 0.090, 0.070)), WW._mixf(mt, film, rough, 0.90), normal=WW._bump(mt, fine, 0.30, 0.0004))


def splattered(mt, amount=1.0, x0=0.040, width=0.055):
    """Grease thrown square to the shaft lies in a belt round the joint: short radial streaks and spots over whatever is there."""
    co = _rest(mt)
    lay, x, a, r = _around(mt, co)
    d = WW._math(mt, "DIVIDE", WW._math(mt, "SUBTRACT", x, x0), width)
    belt = WW._math(mt, "EXPONENT", _mul(mt, d, d, -1.0))
    streak = WW._noise(mt, MS._stretched(mt, lay, (1.0, 0.30, 0.16)), 150.0, 5.0, 0.62)
    spots = WW._ramp(mt, _cells(mt, co, 95.0, "F1"), 0.30, 0.10)
    mark = _max(mt, WW._ramp(mt, streak, 0.555, 0.60), _mul(mt, spots, WW._ramp(mt, WW._noise(mt, co, 30.0, 3.0), 0.50, 0.58)))
    on = _mul(mt, mark, WW._ramp(mt, belt, 0.10, 0.65), _tint(mt)[1], amount)
    normal = R.bsdf(mt).inputs["Normal"]
    before = normal.links[0].from_socket if normal.is_linked else None
    return _set(mt, WW._mix(mt, on, _now(mt, "Base Color"), GREASE), WW._mixf(mt, on, _now(mt, "Roughness"), 0.27), WW._mixf(mt, on, _now(mt, "Metallic"), 0.0),
                WW._bump(mt, on, 0.8, 0.0007, before))


# ---------------------------------------------------------------- the car


def _facing(mt, out, inside):
    """One look outside and another on the back of the same sheet."""
    nt = mt.node_tree
    mix = WS._n(mt, "ShaderNodeMixShader")
    _l(mt, WS._n(mt, "ShaderNodeNewGeometry").outputs["Backfacing"], mix.inputs[0])
    _l(mt, out, mix.inputs[1])
    _l(mt, inside, mix.inputs[2])
    _l(mt, mix.outputs[0], next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL").inputs["Surface"])
    return mt


def _dark(mt, colour=(0.012, 0.012, 0.0125)):
    n = WS._n(mt, "ShaderNodeBsdfDiffuse")
    n.inputs["Color"].default_value = (*colour, 1)
    return n.outputs[0]


def car_paint(name="Graphite blue metallic", base=(0.011, 0.024, 0.043), glint=(0.036, 0.062, 0.092)):
    """Metallic base coat under clear lacquer: flakes that glint, a little road film low on the doors, dark inside."""
    mt = R.pbr(name, base, 0.33, 0.72, Coat_Weight=1.0, Coat_Roughness=0.012)
    co = WW._co(mt)
    flake = _cells(mt, co, 1400.0, "F1")
    layer = WS._n(mt, "ShaderNodeLayerWeight", Blend=0.35).outputs["Facing"]
    colour = WW._mix(mt, WW._ramp(mt, layer, 0.05, 0.85), glint, tuple(0.55 * c for c in base))
    colour = WW._mix(mt, WW._ramp(mt, flake, 0.20, 0.55, 0.0, 0.35), colour, base)
    z = WW._sep(mt, co)[2]
    film = _mul(mt, WW._ramp(mt, z, 0.52, 0.22), WW._ramp(mt, WW._noise(mt, co, 9.0, 7.0, 0.65), 0.30, 0.75), 0.30)
    colour = WW._mix(mt, film, colour, (0.105, 0.092, 0.074))
    _set(mt, colour, WW._mixf(mt, film, 0.36, 0.75), WW._mixf(mt, film, 0.72, 0.05))
    b = R.bsdf(mt)
    _l(mt, WW._mixf(mt, film, 0.012, 0.40), b.inputs["Coat Roughness"])
    _l(mt, WW._bump(mt, WW._noise(mt, co, 260.0, 2.0), 0.006, 0.0006), b.inputs["Coat Normal"])  # (the lacquer's faint orange peel)
    return _facing(mt, b.outputs[0], _dark(mt))


def car_tyre(node):
    """The hatchback's road tyre in its wheel's own frame: sipes and shoulder slots in the tread, moulded rings and a rim protector on
    the sidewall, grey road dust."""
    mt = R.pbr("Hatchback tyre", (0.026, 0.0255, 0.025), 0.80)
    tc = WS._n(mt, "ShaderNodeTexCoord")
    tc.object = node
    co = tc.outputs["Object"]
    lay, x, a, r = _around(mt, co)
    w = WW._math(mt, "ABSOLUTE", x)
    tread = _mul(mt, WW._ramp(mt, r, 0.2655, 0.2700), WW._ramp(mt, w, 0.0860, 0.0800))
    slots = WW._ramp(mt, WW._math(mt, "COSINE", WW._math(mt, "ADD", _mul(mt, a, 68.0), _mul(mt, w, 60.0))), 0.62, 0.90)
    slots = _mul(mt, slots, tread, WW._ramp(mt, w, 0.026, 0.036))
    side = WW._ramp(mt, r, 0.262, 0.257)
    rings = _mul(mt, WW._ramp(mt, WW._math(mt, "SINE", _mul(mt, r, 1250.0)), 0.2, 0.9), side, WW._ramp(mt, WW._math(mt, "ABSOLUTE", WW._math(mt, "SUBTRACT", r, 0.2440)), 0.0065, 0.0085))
    letters = _mul(mt, WW._ramp(mt, WW._noise(mt, MS._stretched(mt, lay, (0.0, 1.0, 0.25)), 330.0, 1.0), 0.50, 0.53), WW._ramp(mt, WW._math(mt, "ABSOLUTE", WW._math(mt, "SUBTRACT", r, 0.2345)), 0.0052, 0.0046),
                   WW._ramp(mt, WW._math(mt, "SINE", _mul(mt, a, 2.0)), 0.55, 0.62))
    grit = WW._noise(mt, co, 240.0, 6.0, 0.62)
    dust = _mul(mt, WW._ramp(mt, WW._noise(mt, co, 14.0, 7.0, 0.65), 0.36, 0.70, 0.12, 0.60), WW._mixf(mt, tread, 0.55, 1.0))
    colour = WW._mix(mt, WW._ramp(mt, grit, 0.35, 0.65), (0.029, 0.0285, 0.028), (0.018, 0.0178, 0.0175))
    colour = WW._mix(mt, dust, colour, (0.072, 0.066, 0.057))
    colour = WW._mix(mt, slots, colour, (0.006, 0.006, 0.006))
    height = WW._math(mt, "SUBTRACT", WW._math(mt, "ADD", _mul(mt, grit, 0.10), WW._math(mt, "ADD", _mul(mt, rings, 0.18), _mul(mt, letters, 0.25))), slots)
    return _set(mt, colour, WW._ramp(mt, grit, 0.3, 0.7, 0.66, 0.86), normal=WW._bump(mt, height, 0.7, 0.0035))


def clear(name, tint, through, rough=0.004, ior=1.5):
    """Thin glass: the sky and road mirrored by angle, and what lies behind it seen through its tint."""
    mt = R.pbr(name, tint, rough)
    fres = WS._n(mt, "ShaderNodeFresnel")
    fres.inputs["IOR"].default_value = ior
    gloss = WS._n(mt, "ShaderNodeBsdfAnisotropic")
    gloss.inputs["Roughness"].default_value = rough
    see = WS._n(mt, "ShaderNodeBsdfTransparent")
    see.inputs["Color"].default_value = (*(through * c for c in tint), 1)
    mix = WS._n(mt, "ShaderNodeMixShader")
    _l(mt, WW._math(mt, "ADD", _mul(mt, fres.outputs[0], 1.55), 0.01, clamp=True), mix.inputs[0])
    _l(mt, see.outputs[0], mix.inputs[1])
    _l(mt, gloss.outputs[0], mix.inputs[2])
    return _facing(mt, mix.outputs[0], see.outputs[0])


def car_materials() -> dict:
    """What the hatchback is made of (cv_boot_car): nothing of it glows, the lamps are off."""
    black = R.pbr("Hollow black", (0.0095, 0.0095, 0.0095), 0.85)
    trim = plastic("Grained bumper plastic", (0.023, 0.023, 0.0235), 0.58, 0.28)
    return {
        "paint": car_paint(), "satin_paint": car_paint("Graphite blue sensor"), "black": black, "plastic": trim,
        "gloss": R.pbr("Gloss black trim", (0.0075, 0.0075, 0.008), 0.09, Coat_Weight=0.6, Coat_Roughness=0.04),
        "frit": R.pbr("Black glass edge", (0.006, 0.006, 0.0065), 0.035), "rubber": R.pbr("Window rubber", (0.014, 0.014, 0.014), 0.62),
        "glass": clear("Tinted window glass", (0.80, 0.88, 0.86), 0.62), "lens": clear("Clear lamp lens", (0.96, 0.97, 0.98), 0.97),
        "bezel": R.pbr("Black lamp bezel", (0.020, 0.020, 0.021), 0.26), "chrome": R.pbr("Lamp reflector", (0.72, 0.72, 0.71), 0.09, 1.0),
        "projector": R.pbr("Projector lens", (0.030, 0.036, 0.044), 0.02, Coat_Weight=1.0, Coat_Roughness=0.01),
        "drl": R.pbr("Unlit light guide", (0.56, 0.57, 0.57), 0.22, Coat_Weight=0.6, Coat_Roughness=0.05), "amber": R.pbr("Unlit amber lens", (0.23, 0.085, 0.018), 0.20, Coat_Weight=0.5),
        "tail": R.pbr("Unlit tail lens", (0.085, 0.008, 0.007), 0.12, Coat_Weight=1.0, Coat_Roughness=0.03), "satin": R.pbr("Satin metal trim", (0.40, 0.40, 0.395), 0.30, 1.0),
        "cloth": R.pbr("Dark cabin cloth", (0.030, 0.030, 0.032), 0.85), "liner": R.pbr("Wheel arch felt", (0.013, 0.013, 0.013), 0.93),
        "alloy": R.pbr("Cast alloy wheel", (0.42, 0.425, 0.43), 0.31, 1.0, Coat_Weight=0.45, Coat_Roughness=0.10),
        "disc": R.pbr("Swept disc", (0.34, 0.33, 0.32), 0.34, 1.0), "cast": R.pbr("Cast brake iron", (0.055, 0.047, 0.041), 0.72, 0.4),
    }


def materials() -> dict:
    M = {
        "forged": metal("Forged and turned steel", (0.27, 0.26, 0.245), 0.40, 0.34, (1.0, 0.12, 1.0), 0.12, 0.34, turned=True),
        "track": running("Ground ball track", (0.50, 0.49, 0.47), 0.17), "ball": running("Bearing ball", (0.57, 0.565, 0.555), 0.075, ball=True),
        "sawn": sawn(), "cage": metal("Phosphated cage", (0.155, 0.150, 0.142), 0.40, 0.14, (1.0, 0.14, 1.0), 0.09, turned=True),
        "bar": metal("Oiled black shaft", (0.074, 0.071, 0.067), 0.46, 0.42, (1.0, 0.10, 1.0), 0.13, 0.40, 0.85, turned=True),
        "paint": grit("Worn paint dab", (0.42, 0.36, 0.20), (0.29, 0.245, 0.135), 0.66),
        "rubber": rubber(), "fibre": fibre(), "grease": grease(),
        "stainless": metal("Stainless band", (0.52, 0.51, 0.49), 0.27, 0.22, (14.0, 0.10, 1.0), 0.07, turned=True),
        "sand": grit("Road sand", (0.118, 0.099, 0.076), (0.060, 0.050, 0.039), 0.94),
        "mud": R.pbr("Muddy water", (0.064, 0.060, 0.054), 0.22, Coat_Weight=0.8, Coat_Roughness=0.10),
        "tyre": tyre(), "alloy": metal("Dusty cast alloy", (0.44, 0.435, 0.42), 0.40, 0.62, bump=0.10, dirt=(0.058, 0.046, 0.037)),
        "disc": disc(), "cast": metal("Cast knuckle", (0.115, 0.104, 0.094), 0.68, 0.48, bump=0.42, rust=0.72, metallic=0.75),
        "zinc": metal("Dull zinc plate", (0.33, 0.32, 0.295), 0.44, 0.46, bump=0.14, rust=0.30), "pad": grit("Pad lining", (0.052, 0.047, 0.043), (0.110, 0.094, 0.078), 0.92),
        "strut": metal("Painted strut", (0.030, 0.030, 0.031), 0.42, 0.50, bump=0.10, rust=0.22, metallic=0.25), "hose": plastic("Hose rubber", (0.020, 0.0195, 0.019), 0.66, 0.42),
        "arm": metal("Pressed arm", (0.044, 0.042, 0.040), 0.50, 0.55, bump=0.14, rust=0.46, metallic=0.40),
        "alucast": metal("Cast gearbox case", (0.33, 0.33, 0.32), 0.55, 0.58, bump=0.40), "liner": plastic("Arch liner", (0.021, 0.0205, 0.020), 0.74, 0.66),
        "paintwork": plastic("Weathered graphite wing", (0.020, 0.027, 0.033), 0.36, 0.36), "rig": metal("Oxidised rig steel", (0.125, 0.112, 0.098), 0.56, 0.42, bump=0.18, rust=0.42),
    }
    for k, much in (("arm", 1.0), ("cast", 0.9), ("strut", 0.7), ("liner", 1.0), ("hose", 0.8), ("alloy", 0.6)):
        splattered(M[k], much, x0=0.045 if k != "alloy" else -0.02, width=0.060 if k != "arm" else 0.085)
    M["hidden rubber"] = rubber("Inner boot rubber", aged=False)
    M["rig"]["realism_wear"] = True  # (worn already: the look layer's bright scratches drew lightning on its tall faces)
    return M


# ---------------------------------------------------------------- the sets


def _write(me, name, values, kind="FLOAT"):
    at = me.attributes.get(name) or me.attributes.new(name, kind, "POINT")
    at.data.foreach_set("vector" if kind == "FLOAT_VECTOR" else "value", np.asarray(values, np.float32).ravel())


def film_parts(M) -> dict:
    """{name: object} of every mesh in cv_boot_sim.parts, unparented, each with its part, its rest points and its fields."""
    out = {}
    for name, p in sim.parts().items():
        V, F = p["mesh"]
        mats = [M["hidden rubber" if name == "Inner boot" else k] for k in p["mats"]]
        o = VS.mesh_obj(name, V, F, mats, fmat=p["fmat"], smooth=p["smooth"], part=p["part"], sharp=75.0 if name.startswith("Boot ") else 35.0)  # (moulded rubber has no hard edge but its torn section)
        if p["fmat"] is not None and len({q.material_index for q in o.data.polygons}) != len(set(p["fmat"])):
            raise ValueError(f"{name}: the mesh lost faces, its materials do not fit")
        if len(o.data.vertices) != len(V):
            raise ValueError(f"{name}: {len(o.data.vertices)} of {len(V)} points")
        _write(o.data, "rest", V, "FLOAT_VECTOR")
        for k, v in p["attr"].items():
            _write(o.data, k, v)
        o.rotation_mode = "QUATERNION"
        o.hide_render = True
        out[name] = o
    return out


def update(film, st) -> None:
    """The points that move in their part and what rides over them, for one frame."""
    for name, V in sim.morph(st).items():
        me = film[name].data
        me.vertices.foreach_set("co", np.asarray(V, np.float32).ravel())
        me.update()
        if name == "Sectioned bell":  # its grooves turn through the mesh, so the hard edges are found again where they are now
            me.set_sharp_from_angle(angle=math.radians(35.0))
    for name, fields in sim.fields(st).items():
        for k, v in fields.items():
            _write(film[name].data, k, v, "FLOAT_VECTOR" if k == "rest" else "FLOAT")
        film[name].data.update()
    c = (*sim.tint(st), 1.0)
    for o in film.values():
        o.color = c


def sky(sc):
    w = WS.world(sc, Vector((*SUN_FROM, 0.0)), sun_elev_deg=SUN_ELEV, strength=SKY, sun_strength=SUN)
    w["sun"].data.color = SUN_COLOUR
    return w


def sky_turns(sc, rot):
    """(the sky's rotation socket, its angle by set): the sky turns with the sun, so its bright side is where the light comes from."""
    turn = next(n for n in sc.world.node_tree.nodes if n.type == "MAPPING").inputs["Rotation"]

    def bearing(d):
        return float(np.arctan2(d[1], -d[0]))
    return turn, {"bench": rot, "car": rot + bearing(SUN_FROM) - bearing(CAR_SUN)}


def sky_colour(sc):
    """The saturation and the brightness of the sky's picture, sockets the renderer sets for each set: over the whole car its evening
    clouds glow too orange beside the close-ups' plain daylight (and a paler sky is a brighter one, so it is dimmed by as much)."""
    nt = sc.world.node_tree
    env = next(n for n in nt.nodes if n.type == "TEX_ENVIRONMENT")
    tone = nt.nodes.new("ShaderNodeHueSaturation")
    to = [k.to_socket for k in env.outputs["Color"].links]
    nt.links.new(env.outputs["Color"], tone.inputs["Color"])
    for s in to:
        nt.links.new(tone.outputs["Color"], s)
    return tone.inputs["Saturation"], tone.inputs["Value"]
