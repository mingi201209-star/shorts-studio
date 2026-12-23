"""EP.74. The meshes of tanker_geom as Blender objects, their materials and the light.

The light and the colour rule are EP.66's: one real sky with its sun, muted weathered metal, nothing that glows. The surfaces read Poly
Haven's scanned maps (tanker_assets, CC0) through image nodes, box-mapped in the truck's own coordinates, and dirt is laid on where a road
puts it: along the belly, behind the wheels, down from the hatches."""

from __future__ import annotations

import math

import numpy as np

import bpy

from benchmarks.doorhandle import door_real as R
from benchmarks.wheel_off import wheel_set as WS
from benchmarks.wheel_off import wheel_world as WW

from . import tanker_assets as TA
from . import tanker_geom as G

SKY_TURN = math.radians(0.0)  # set in sky() so that the sun stands where SUN_FROM says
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


def inside(name="Tank inside plate", tone=(0.66, 0.665, 0.66), rough=0.36):
    """The unpolished side: mill finish, tide marks, a brown film where fuel has stood."""
    mt = R.pbr(name, tone, rough, 1.0)
    co = WW._co(mt)
    xyz = WW._sep(mt, co)
    scan = WW._bw(mt, tex(mt, "rusty_metal_04", "rough", co, 1.7))
    cloud = WW._noise(mt, co, 1.3, 6.0, 0.62)
    lvl = M(mt, "ADD", xyz[2], mul(mt, M(mt, "SUBTRACT", WW._noise(mt, co, 2.2, 5.0), 0.5), 0.10))
    tide = WW._ramp(mt, M(mt, "ABSOLUTE", M(mt, "SUBTRACT", lvl, G.TZ + 0.21)), 0.045, 0.0, 0.0, 0.40)
    low = WW._ramp(mt, lvl, G.TZ + 0.18, G.TZ - 0.80, 0.0, 0.42)
    col = WW._mix(mt, WW._ramp(mt, cloud, 0.35, 0.70), tone, tuple(0.80 * v for v in tone))
    col = WW._mix(mt, M(mt, "MAXIMUM", tide, low), col, (0.30, 0.235, 0.155))
    grain = stretched(mt, co, (3.0, 90.0, 3.0), 3.0)
    return finish(mt, col, M(mt, "ADD", WW._ramp(mt, scan, 0.2, 0.8, rough - 0.10, rough + 0.10), mul(mt, M(mt, "SUBTRACT", grain, 0.5), 0.12)), None, WW._bump(mt, cloud, 0.10, 0.004))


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
    mt = R.pbr("Cab paint oxide red", CAB, 0.30, 0.0, Coat_Weight=0.65, Coat_Roughness=0.07)
    co = WW._co(mt)
    xyz = WW._sep(mt, co)
    fade = WW._ramp(mt, WW._noise(mt, co, 1.1, 6.0, 0.62), 0.30, 0.75)
    col = WW._mix(mt, fade, CAB, tuple(0.72 * v + 0.012 for v in CAB))
    low = M(mt, "ADD", xyz[2], mul(mt, M(mt, "SUBTRACT", WW._noise(mt, co, 3.3, 7.0, 0.7), 0.5), 0.9))
    dirt = mul(mt, WW._ramp(mt, low, 1.45, 0.72, 0.0, 0.82), WW._ramp(mt, WW._noise(mt, co, 30.0, 4.0, 0.7), 0.35, 0.66, 0.55, 1.0))
    film = WW._ramp(mt, WW._bw(mt, tex(mt, "rusty_metal_04", "rough", co, 2.1)), 0.25, 0.85, 0.0, 0.09)
    k = M(mt, "MAXIMUM", dirt, film)
    finish(mt, WW._mix(mt, k, col, (0.150, 0.124, 0.096)), M(mt, "ADD", 0.27, mul(mt, k, 0.55)))
    _l(mt, M(mt, "SUBTRACT", 0.65, mul(mt, k, 0.65)), R.bsdf(mt).inputs["Coat Weight"])
    return mt


def cab_glass():
    """Dark cab behind clean-wiped glass: the sky lies on it, dust outside the wipers' sweep."""
    mt = R.pbr("Cab glass", (0.010, 0.012, 0.013), 0.03, 0.0, Coat_Weight=1.0, Coat_Roughness=0.01)
    co = WW._co(mt)
    xyz = WW._sep(mt, co)
    d = None
    for s in (-0.46, 0.46):  # two sweeps on the windscreen
        a = M(mt, "SUBTRACT", xyz[0], s)
        c = M(mt, "SUBTRACT", xyz[2], 2.07)
        q = M(mt, "SQRT", M(mt, "ADD", mul(mt, a, a), mul(mt, c, c)))
        d = q if d is None else M(mt, "MINIMUM", d, q)
    dust = mul(mt, WW._ramp(mt, d, 0.56, 0.63, 0.05, 1.0), WW._ramp(mt, WW._noise(mt, co, 14.0, 6.0, 0.7), 0.35, 0.8, 0.05, 0.30))
    return finish(mt, WW._mix(mt, dust, (0.010, 0.012, 0.013), (0.20, 0.18, 0.15)), M(mt, "ADD", 0.03, mul(mt, dust, 0.8)))


def lamp_lens(name="Headlamp lens", base=(0.42, 0.43, 0.44)):
    """An unlit lamp: a fluted reflector under clear plastic gone a little yellow."""
    mt = R.pbr(name, base, 0.30, 0.65, Coat_Weight=1.0, Coat_Roughness=0.03)
    co = WW._co(mt)
    xyz = WW._sep(mt, co)
    fl = M(mt, "SINE", mul(mt, xyz[0], 210.0))
    return finish(mt, WW._mix(mt, WW._ramp(mt, fl, -0.6, 0.8), tuple(0.45 * v for v in base), base), None, None, WW._bump(mt, fl, 0.35, 0.002))


FUEL = {"regular": ((0.50, 0.215, 0.030), (0.93, 0.64, 0.23)), "diesel": ((0.20, 0.050, 0.008), (0.52, 0.20, 0.045))}  # (deep, thin): amber petrol, and a browner diesel


def fuel(kind="regular"):
    """Fuel by its physics as far as a free runner can pay for it: a refracting body (IOR 1.43, straw to amber) with light scattered
    back from inside, darker with depth under the surface, a sharp sky on top; froth where the solver's surface is torn (the mesh's
    'foam' value)."""
    deep, thin = FUEL[kind]
    mt = R.pbr(f"Fuel {kind}", deep, 0.035, 0.0)
    b = R.bsdf(mt)
    b.inputs["IOR"].default_value = 1.43
    at = {}
    for name in ("foam", "depth"):
        n = _n(mt, "ShaderNodeAttribute")
        n.attribute_name = name
        at[name] = n.outputs["Fac"]
    d = WW._ramp(mt, at["depth"], 0.0, 0.95)
    foam = WW._ramp(mt, at["foam"], 0.25, 0.85, 0.0, 0.80)
    col = WW._mix(mt, d, thin, deep)
    _l(mt, WW._mix(mt, foam, col, (0.80, 0.66, 0.44)), b.inputs["Base Color"])
    _l(mt, M(mt, "SUBTRACT", 0.86, mul(mt, foam, 0.75)), b.inputs["Transmission Weight"])
    _l(mt, M(mt, "ADD", 0.035, mul(mt, foam, 0.35)), b.inputs["Roughness"])
    co = WW._co(mt)
    _l(mt, WW._bump(mt, WW._noise(mt, co, 9.0, 4.0, 0.6), 0.16, 0.012), b.inputs["Normal"])
    return mt


def materials():
    chrome = R.pbr("Chrome", (0.72, 0.72, 0.71), 0.13, 1.0)
    return {"plate": aluminium("Tank plate brushed"), "inside": inside(), "weld": weld(), "sawn": sawn(), "wall": inside("Perforated wall plate", (0.74, 0.74, 0.73), 0.33),
            "solid": inside("Solid wall plate", (0.41, 0.43, 0.46), 0.44), "frame": chassis(), "cast": cast_rust(), "tread": tread_plate(), "galv": galvanised(), "rubber": rubber(),
            "flap": rubber("Mud flap rubber", 0.8), "alloy": aluminium("Polished wheel", (0.78, 0.78, 0.77), 0.14, 0.30, 0.0, 0.0, (60.0, 3.0, 3.0)),
            "fitting": aluminium("Cast fitting", (0.62, 0.62, 0.61), 0.30, 0.48, 0.5, 0.0, (5.0, 5.0, 5.0)), "paint": cab_paint(), "glass": cab_glass(), "gasket": R.pbr("Window rubber", (0.014, 0.014, 0.014), 0.55),
            "lines": R.pbr("Shut line shadow", (0.006, 0.006, 0.006), 0.8), "grille": R.pbr("Grille backing", (0.010, 0.010, 0.0105), 0.6), "lens": lamp_lens(), "chrome": chrome,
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
