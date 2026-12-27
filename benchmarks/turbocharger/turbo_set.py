"""EP.76. The meshes of turbo_geom as Blender objects, their materials and the light.

The light and the colour rule are EP.66's: one real sky with its sun, muted worn metal, nothing painted bright. The castings read Poly
Haven's scans (turbo_assets, CC0) box-mapped in the part's own coordinates. The only things that shine by themselves are what is hot:
the turbine wheel and the scroll's skin (a gradient that follows the gas, brightest where it arrives), the embers and the small arrows."""

from __future__ import annotations

import math

import bmesh
import bpy
import numpy as np

from benchmarks.doorhandle import door_real as R
from benchmarks.wheel_off import wheel_set as WS
from benchmarks.wheel_off import wheel_world as WW

from . import turbo_assets as TA
from . import turbo_geom as G
from . import turbo_sim as sim

SUN_FROM = (-0.62, -0.78)  # over the lens's left shoulder: it looks into the sawn-open housings
K = G.MM * G.SCALE  # metres a drawn millimetre
_l, M, _n = WS._l, WW._math, WS._n


def tex(mt, name, kind, vec, size, blend=0.25):
    """A 2K scan box-mapped at size metres a tile."""
    mp = _n(mt, "ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0 / size,) * 3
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


def stretched(mt, co, scale, detail=4.0):
    mp = _n(mt, "ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    _l(mt, co, mp.inputs["Vector"])
    return WW._noise(mt, mp.outputs["Vector"], 1.0, detail)


def finish(mt, colour=None, rough=None, metallic=None, normal=None):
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


def info_colour(mt):
    return _n(mt, "ShaderNodeObjectInfo").outputs["Color"]


def attribute(mt, name):
    """A number the mesh carries at its points (0 on a mesh without it)."""
    a = _n(mt, "ShaderNodeAttribute")
    a.attribute_name = name
    return a.outputs["Fac"]


def see_through(mt, share):
    """Lets the picture behind through where share (0..1) falls short of 1."""
    nt = mt.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    mix, clear = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeBsdfTransparent")
    nt.links.new(share, mix.inputs[0])
    nt.links.new(clear.outputs[0], mix.inputs[1])
    nt.links.new(R.bsdf(mt).outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return mt


def shine(mt, colour, strength):
    b = R.bsdf(mt)
    for v, name in ((colour, "Emission Color"), (strength, "Emission Strength")):
        if isinstance(v, (int, float)):
            b.inputs[name].default_value = v
        elif isinstance(v, tuple):
            b.inputs[name].default_value = (*v, 1)
        else:
            _l(mt, v, b.inputs[name])
    return mt


# ---------------------------------------------------------------- metals


def cast(name, tone, rough=0.62, metal=0.85, rust=0.0, size=0.16, bump=0.55):
    """A sand casting: the scan's grain in the relief, soot and dust in the low spots, a little rust where there is iron."""
    mt = R.pbr(name, tone, rough, metal)
    co = WW._co(mt)
    blotch = WW._noise(mt, co, 14.0, 6.0, 0.62)
    col = WW._mix(mt, WW._ramp(mt, blotch, 0.32, 0.70), tone, tuple(0.58 * v for v in tone))
    if rust:
        k = WW._ramp(mt, WW._noise(mt, co, 19.0, 7.0, 0.68), 0.52, 0.70, 0.0, rust)
        col = WW._mix(mt, k, col, WW._hsv(mt, tex(mt, "rust_coarse_01", "diff", co, size), s=0.80, v=0.70))
    r = WW._ramp(mt, WW._bw(mt, tex(mt, "rust_coarse_01", "rough", co, size)), 0.2, 0.9, rough - 0.14, rough + 0.20)
    grain = WW._noise(mt, co, 420.0, 3.0)
    return finish(mt, col, r, None, WW._bump(mt, grain, 0.35, 0.0006, WW._normal_map(mt, tex(mt, "rust_coarse_01", "nor_gl", co, size), bump)))


def machined(name, tone, rough=0.26, lines=(420.0, 30.0, 30.0), metal=1.0, smear=0.10):
    """A milled, turned or sawn face: fine tool lines, a hand's smears from a scan."""
    mt = R.pbr(name, tone, rough, metal)
    co = WW._co(mt)
    line = stretched(mt, co, lines, 2.0)
    s = WW._bw(mt, tex(mt, "blue_metal_plate", "rough", co, 0.30))
    r = M(mt, "ADD", WW._ramp(mt, s, 0.12, 0.60, rough - smear * 0.6, rough + smear), mul(mt, M(mt, "SUBTRACT", line, 0.5), 0.16))
    col = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 9.0, 5.0), 0.35, 0.72), tone, tuple(0.80 * v for v in tone))
    return finish(mt, col, r, None, WW._bump(mt, line, 0.10, 0.0003))


def hot_wheel():
    """Cast nickel alloy: worn bright up the blades, dark with scale down at the hub. Only the outer tips glow, where the gas strikes them
    (the mesh carries where: "glow"); the object's colour (red) says how hot the wheel is, 0 with the engine off."""
    mt = cast("Hot turbine wheel", (0.40, 0.37, 0.345), 0.36, 1.0, size=0.10, bump=0.18)
    b = R.bsdf(mt)
    scale = b.inputs["Base Color"].links[0].from_socket
    finish(mt, WW._mix(mt, WW._ramp(mt, attribute(mt, "up"), 0.0, 0.75), WW._hsv(mt, scale, s=0.9, v=0.26), scale))
    spots = WW._ramp(mt, WW._noise(mt, WW._co(mt), 30.0, 4.0), 0.25, 0.75, 0.75, 1.0)
    k = mul(mt, attribute(mt, "glow"), spots, WW._sep(mt, info_colour(mt))[0])
    return shine(mt, WW._mix(mt, k, (0.50, 0.012, 0.001), (1.0, 0.085, 0.004)), mul(mt, k, HEAT["wheel"]))


def wheel_aluminium():
    """The compressor's: milled, then blasted; its hub and the floor between the blades are darker, so that each blade stands out."""
    mt = machined("Wheel aluminium", (0.74, 0.74, 0.735), 0.35, (60.0, 260.0, 260.0), smear=0.05)
    skin = R.bsdf(mt).inputs["Base Color"].links[0].from_socket
    return finish(mt, WW._mix(mt, WW._ramp(mt, attribute(mt, "up"), 0.0, 0.9), WW._hsv(mt, skin, v=0.24), skin))


def burnt_aluminium():
    """A piston after knock ("burn" on the mesh): soot round the bite, bare grey torn metal in it, a dull ember while it is still hot (the object's colour)."""
    mt = machined("Burnt aluminium", (0.86, 0.86, 0.855), 0.20, (60.0, 260.0, 260.0))
    skin, burn = R.bsdf(mt).inputs["Base Color"].links[0].from_socket, attribute(mt, "burn")
    co = WW._co(mt)
    bare = WW._ramp(mt, burn, 0.80, 0.97)
    soot = WW._ramp(mt, M(mt, "ADD", burn, mul(mt, M(mt, "SUBTRACT", WW._noise(mt, co, 40.0, 5.0), 0.5), 0.80)), 0.12, 0.62)
    lumps = WW._noise(mt, co, 90.0, 4.0, 0.6)
    col = WW._mix(mt, bare, WW._mix(mt, soot, skin, (0.018, 0.016, 0.015)), WW._mix(mt, WW._ramp(mt, lumps, 0.40, 0.62), (0.020, 0.019, 0.018), (0.21, 0.205, 0.20)))
    fine = R.bsdf(mt).inputs["Normal"].links[0].from_socket
    finish(mt, col, WW._mixf(mt, soot, 0.24, 0.62), None, WW._bump(mt, mul(mt, lumps, burn), 0.55, 0.004, fine))
    hot = WW._sep(mt, info_colour(mt))[0]
    return shine(mt, (0.55, 0.090, 0.012), mul(mt, bare, hot, WW._ramp(mt, lumps, 0.35, 0.65), HEAT["bite"]))


HEAT = {"wheel": 0.55, "scroll": 0.40, "arrow": 0.55, "bite": 0.14}  # (the piston's bite at 0.75 looked like pink flesh: review 2)


def hot_iron():
    """The turbine's casting: rusty iron outside; the scroll's skin inside dull red (the mesh carries where: "heat")."""
    mt = cast("Hot cast iron", (0.105, 0.088, 0.078), 0.70, 0.55, rust=0.75)
    a = _n(mt, "ShaderNodeAttribute")
    a.attribute_name = "heat"
    k = mul(mt, a.outputs["Fac"], WW._ramp(mt, WW._noise(mt, WW._co(mt), 26.0, 4.0), 0.25, 0.75, 0.55, 1.0), WW._sep(mt, info_colour(mt))[0])
    return shine(mt, (1.0, 0.13, 0.018), mul(mt, k, HEAT["scroll"]))


def scorched():
    """Thin stainless sheet that has been hot: straw, brown and blue temper colours in rings from its hot middle out."""
    mt = machined("Scorched stainless", (0.60, 0.53, 0.44), 0.26, (90.0, 90.0, 300.0))
    x, y, z = WW._sep(mt, WW._co(mt))[:3]
    r = M(mt, "SQRT", M(mt, "ADD", mul(mt, y, y), mul(mt, z, z)))
    r = M(mt, "ADD", r, mul(mt, M(mt, "SUBTRACT", WW._noise(mt, WW._co(mt), 26.0, 5.0), 0.5), 9.0 * K))
    col = WW._mix(mt, WW._ramp(mt, r, 9.0 * K, 17.0 * K), (0.15, 0.17, 0.27), (0.42, 0.22, 0.13))
    col = WW._mix(mt, WW._ramp(mt, r, 16.0 * K, 24.0 * K), col, (0.62, 0.47, 0.25))
    return finish(mt, WW._mix(mt, WW._ramp(mt, r, 23.0 * K, 30.0 * K), col, (0.60, 0.56, 0.50)))


DEEP, AMBER = (0.040, 0.0150, 0.0020), (0.150, 0.0560, 0.0060)


def oil(name="Engine oil", ring=False):
    """Fresh engine oil in a gap: dark and wet, amber only where it stands thick, with streaks along its flow. The object's colour says how far
    it has baked (red), how much of the gap is filled, from the feed at the top down both sides (green), and whether it is put back so
    that the other film leads (blue). ring: a film of the end-on slice, thin and dark at its two metal walls."""
    mt = R.pbr(name, AMBER, 0.07, 0.0, Coat_Weight=1.0, Coat_Roughness=0.02, IOR=1.48)
    co = WW._co(mt)
    baked, full, back = WW._sep(mt, info_colour(mt))[:3]
    x, y, z = WW._sep(mt, co)[:3]
    streak = stretched(mt, co, (46.0, 46.0, 9.0), 1.5)  # (long folds down the passage: blotches read as rust)
    thick = WW._ramp(mt, streak, 0.25, 0.80)
    dry = None
    if ring:
        r = M(mt, "SQRT", M(mt, "ADD", mul(mt, x, x), mul(mt, z, z)))
        off = lambda a, b: M(mt, "ABSOLUTE", M(mt, "SUBTRACT", r, (a + b) / 2 * G.SL * K))  # noqa: E731
        wall = M(mt, "MINIMUM", off(G.SHAFT_R, G.FILM_IN), off(G.BEARING_OUT, G.BORE))
        way = M(mt, "DIVIDE", M(mt, "ARCCOSINE", M(mt, "MULTIPLY", M(mt, "DIVIDE", z, r), 0.9999)), math.pi)  # 0 at the feed, 1 at the bottom
        vec = _n(mt, "ShaderNodeCombineXYZ")
        for v, sock in ((mul(mt, way, 5.0), "X"), (mul(mt, r, 160.0), "Y"), (M(mt, "SIGN", x), "Z")):
            _l(mt, v, vec.inputs[sock])
        thick = mul(mt, WW._ramp(mt, wall, 0.60 * K, 0.12 * K), WW._ramp(mt, WW._noise(mt, vec.outputs[0], 1.6, 4.0, 0.6, 0.8), 0.30, 0.62, 0.35, 1.0))
        dry = WW._ramp(mt, M(mt, "SUBTRACT", way, mul(mt, full, 1.04)), -0.03, 0.0)
    fresh = WW._mix(mt, thick, DEEP, AMBER)
    fresh = WW._mix(mt, mul(mt, back, 0.80), fresh, (0.012, 0.0085, 0.006))
    col, rough = WW._mix(mt, baked, fresh, (0.012, 0.009, 0.007)), WW._mixf(mt, baked, 0.07, 0.75)
    if ring:
        col, rough = WW._mix(mt, dry, col, (0.008, 0.008, 0.008)), WW._mixf(mt, dry, rough, 0.85)
        b = R.bsdf(mt)
        _l(mt, M(mt, "SUBTRACT", 1.0, dry), b.inputs["Coat Weight"])
    return finish(mt, col, rough, None, WW._bump(mt, streak, 0.10, 0.0012))


def coolant():
    """Water with antifreeze in cast iron: a dull grey green, deeper at its walls, light lying in slow folds. (0.030, 0.17, 0.145) was paper."""
    mt = R.pbr("Coolant", (0.06, 0.08, 0.075), 0.07, 0.0, Coat_Weight=1.0, Coat_Roughness=0.02, IOR=1.33)
    co = WW._co(mt)
    x, y, z = WW._sep(mt, co)[:3]
    r = M(mt, "SQRT", M(mt, "ADD", mul(mt, y, y), mul(mt, z, z)))
    deep = mul(mt, WW._ramp(mt, r, 11.5 * K, 15.0 * K), WW._ramp(mt, r, 22.5 * K, 18.0 * K, 0.25, 1.0))
    fold = WW._noise(mt, co, 26.0, 3.0, 0.5, 2.2)
    light = mul(mt, WW._ramp(mt, fold, 0.44, 0.60), WW._ramp(mt, fold, 0.76, 0.60))
    col = WW._mix(mt, deep, (0.014, 0.020, 0.0195), (0.060, 0.082, 0.078))
    return finish(mt, WW._mix(mt, mul(mt, light, 0.55), col, (0.150, 0.185, 0.178)), None, None, WW._bump(mt, fold, 0.22, 0.004))


def carbon():
    mt = R.pbr("Baked carbon", (0.011, 0.010, 0.009), 0.85)
    co = WW._co(mt)
    return finish(mt, WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 160.0, 5.0), 0.45, 0.70), (0.010, 0.009, 0.008), (0.045, 0.034, 0.026)), None, None, WW._bump(mt, WW._noise(mt, co, 260.0, 5.0, 0.7), 0.9, 0.0012))


def rubber():
    mt = R.pbr("Rubber hose", (0.020, 0.020, 0.021), 0.66)
    co = WW._co(mt)
    dust = WW._ramp(mt, WW._noise(mt, co, 22.0, 5.0), 0.40, 0.75, 0.0, 0.35)
    return finish(mt, WW._mix(mt, dust, (0.019, 0.019, 0.020), (0.11, 0.10, 0.088)), None, None, WW._bump(mt, WW._noise(mt, co, 380.0, 2.0), 0.2, 0.0004))


def mark():
    """An arrow: a matt body in the flow's own colour, just bright enough to stay that colour in shade."""
    mt = R.pbr("Flow arrow", (0.8, 0.8, 0.8), 0.55)
    c = info_colour(mt)
    _l(mt, c, R.bsdf(mt).inputs["Base Color"])
    return shine(mt, c, HEAT["arrow"])


def mote(name, k, flare=None):
    """A speck, not a bead: solid only in its middle, gone at its edge. flare: (colour, strength) of a grain that has flared up ("flare" on the mesh)."""
    mt = R.pbr(name, (0.8, 0.8, 0.8), 0.9)
    c = info_colour(mt)
    _l(mt, c, R.bsdf(mt).inputs["Base Color"])
    if flare:
        up = attribute(mt, "flare")
        shine(mt, WW._mix(mt, up, c, flare[0]), WW._mixf(mt, up, k, flare[1]))
    else:
        shine(mt, c, k)
    edge = _n(mt, "ShaderNodeLayerWeight", Blend=0.5).outputs["Facing"]
    return see_through(mt, WW._ramp(mt, edge, 0.20, 0.85, 1.0, 0.0))


def front():
    """The knock's own flame front: a soft sheet, brightest and most orange just behind its leading edge, redder and dimmer behind it ("front"
    on the mesh, by the millimetre: turbo_sim.shock_sheet). The object's colour carries this frame's floor and how much of the front shines
    (turbo_sim.shock_colour)."""
    mt = R.pbr("Shock fx", (0.0, 0.0, 0.0), 1.0)
    k = attribute(mt, "front")
    floor, left = WW._sep(mt, info_colour(mt))[:2]
    shine(mt, WW._mix(mt, k, (0.90, 0.045, 0.002), (1.0, 0.19, 0.016)), mul(mt, k, sim.SHOCK_EMIT))
    x, _, z = WW._sep(mt, _n(mt, "ShaderNodeNewGeometry").outputs["Position"])[:3]
    # it stays in the chamber (turbo_sim.shock_room): the head's sawn ports would show it above, it runs out past the barrel, and under the piston
    # it lit the open crankcase (review 2)
    room = mul(mt, M(mt, "LESS_THAN", z, G.HEAD_Z * K), M(mt, "LESS_THAN", M(mt, "ABSOLUTE", M(mt, "SUBTRACT", x, G.STATIONS["engine"][0] * K)), G.BORE_R * K),
               WW._ramp(mt, M(mt, "SUBTRACT", z, floor), 0.0, sim.SHOCK_SOFT * K))
    return see_through(mt, mul(mt, WW._ramp(mt, k, 0.0, sim.SHOCK_COVER[0], 0.0, sim.SHOCK_COVER[1]), left, room))


def sawn_rubber():
    return finish(R.pbr("Sawn rubber", (0.085, 0.083, 0.080), 0.80))


def nickel():
    """A coin's: worn cupronickel, dirt in its low places."""
    mt = machined("Coin nickel", (0.66, 0.62, 0.56), 0.30, (30.0, 30.0, 30.0), smear=0.06)
    skin = R.bsdf(mt).inputs["Base Color"].links[0].from_socket
    ao = _n(mt, "ShaderNodeAmbientOcclusion", Distance=0.004)
    return finish(mt, WW._mix(mt, WW._ramp(mt, ao.outputs["AO"], 0.35, 0.95), (0.055, 0.048, 0.040), skin))


def bench_steel():
    """The bench's plate: hot-rolled, oiled and scratched, rust at its edges."""
    mt = R.pbr("Bench steel", (0.16, 0.155, 0.15), 0.46, 0.8)
    co = WW._co(mt)
    d = tex(mt, "rusty_metal_04", "diff", co, 1.3)
    big = WW._noise(mt, co, 1.6, 7.0, 0.66)
    col = WW._mix(mt, WW._ramp(mt, big, 0.50, 0.74, 0.15, 0.62), (0.150, 0.145, 0.140), WW._hsv(mt, d, s=0.55, v=0.55))
    r = WW._ramp(mt, WW._bw(mt, tex(mt, "rusty_metal_04", "rough", co, 1.3)), 0.2, 0.9, 0.34, 0.74)
    return finish(mt, col, r, None, WW._normal_map(mt, tex(mt, "blue_metal_plate", "nor_gl", co, 0.9), 0.35))


def ground():
    mt = R.pbr("Yard asphalt", (0.10, 0.10, 0.10), 0.85)
    co = WW._co(mt)
    return finish(mt, WW._hsv(mt, tex(mt, "asphalt_02", "diff", co, 2.6), s=0.9, v=1.7), WW._bw(mt, tex(mt, "asphalt_02", "rough", co, 2.6)), None, WW._normal_map(mt, tex(mt, "asphalt_02", "nor_gl", co, 2.6), 0.8))


def materials() -> dict:
    return {
        "cast iron": cast("Cast iron", (0.150, 0.142, 0.135), 0.60, 0.7, rust=0.30), "hot iron": hot_iron(), "sawn iron": machined("Sawn iron", (0.47, 0.455, 0.435), 0.34),
        "cast aluminium": cast("Cast aluminium", (0.46, 0.46, 0.45), 0.48, 0.95, size=0.13, bump=0.35), "sawn aluminium": machined("Sawn aluminium", (0.83, 0.83, 0.82), 0.27),
        "milled aluminium": machined("Milled aluminium", (0.86, 0.86, 0.855), 0.20, (60.0, 260.0, 260.0)), "stainless": machined("Stainless steel", (0.55, 0.52, 0.48), 0.32, (90.0, 90.0, 300.0)), "scorched": scorched(),
        "steel": machined("Ground steel", (0.56, 0.56, 0.565), 0.24, (240.0, 60.0, 60.0)), "zinc": machined("Zinc plate", (0.62, 0.60, 0.53), 0.38, (30.0, 30.0, 30.0)), "black steel": cast("Black steel", (0.030, 0.030, 0.031), 0.50, 0.6, rust=0.15),
        "bronze": machined("Bearing bronze", (0.70, 0.49, 0.32), 0.30, (300.0, 40.0, 40.0)), "brass": machined("Brass", (0.66, 0.47, 0.19), 0.30), "oil": oil(), "film oil": oil("Film oil", ring=True), "coolant": coolant(), "carbon": carbon(), "rubber hose": rubber(),
        "hot wheel": hot_wheel(), "brazed aluminium": machined("Brazed aluminium", (0.40, 0.40, 0.395), 0.42), "fin foil": machined("Fin foil", (0.46, 0.455, 0.445), 0.40), "bench steel": bench_steel(),
        "arrow": mark(), "air mote": mote("Air fx", 0.22), "ember": mote("Ember fx", sim.HEAT["ember"], (sim.EMBER_FLARE, sim.HEAT["flare"])), "ground": ground(),
        "wheel aluminium": wheel_aluminium(), "burnt aluminium": burnt_aluminium(), "sawn rubber": sawn_rubber(), "shock": front(), "coin nickel": nickel(),
        "dial white": R.pbr("Dial white", (0.62, 0.61, 0.57), 0.45), "dial black": R.pbr("Dial black", (0.012, 0.012, 0.012), 0.45), "dial red": R.pbr("Dial red", (0.42, 0.020, 0.012), 0.45),
    }


# ---------------------------------------------------------------- objects


def obj(name, V, F, mats, part, fmat=None, sharp=32.0):
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(V, float).tolist(), [], [tuple(int(i) for i in f) for f in F])
    for m in mats:
        me.materials.append(m)
    if fmat is not None:
        me.polygons.foreach_set("material_index", np.asarray(fmat, np.int32))
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(sharp))
    o = bpy.data.objects.new(name, me)
    o.rotation_mode = "QUATERNION"
    o["part"] = part
    bpy.context.scene.collection.objects.link(o)
    return o


def drilled(o, cutters, slot=0, sharp=32.0):
    """Takes solids (V, F in the part's own metres) out of a part; the walls they leave get material slot `slot`."""
    for i, (V, F) in enumerate(cutters):
        c = obj(f"cutter {i}", V, F, list(o.data.materials), "fx", [slot] * len(F))
        m = o.modifiers.new("drill", "BOOLEAN")
        m.operation, m.solver, m.object = "DIFFERENCE", "EXACT", c
        bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        o.modifiers.remove(m)
        o.data = me
        bpy.data.objects.remove(c)
    o.data.shade_smooth()
    o.data.set_sharp_from_angle(angle=math.radians(sharp))
    return o


def heat_attribute(o):
    """Where the turbine's casting is hot: the scroll's own skin, less along the bore the gas leaves by."""
    T = G.TURBINE
    co = np.empty(3 * len(o.data.vertices), np.float32)
    o.data.vertices.foreach_get("co", co)
    x, y, z = (co.reshape(-1, 3) / K).T
    r = np.hypot(y, z)
    a = np.arctan2(np.maximum(y, 0), z)
    c = T["a0"] + (T["a1"] - T["a0"]) * a / math.pi
    skin = np.hypot(x - T["xm"], r - T["rv"]) < c + 0.4
    port = np.hypot(y, z - T["rv"]) < G.PORT_R + 0.4
    bore = (r < T["tip"] + 3.2) & (x > T["back"] - 0.5)
    heat = np.maximum(np.where((skin | port) & (y < 60), 1.0, 0.0), np.where(bore, 0.55 * np.clip((62 - x) / 30, 0, 1), 0.0))
    at = o.data.attributes.new("heat", "FLOAT", "POINT")
    at.data.foreach_set("value", heat.astype(np.float32))


def points_carry(o, name, values):
    """Gives a mesh a number at each of its points (the order is turbo_geom's own)."""
    o.data.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", np.asarray(values, np.float32))


def build_parts(Mt) -> dict:
    out = {}
    for name, ((V, F, fm), _, part, mats) in G.parts().items():
        slots = [Mt[m] for m in mats]
        if len(slots) == 1:
            fm = [0] * len(F)
        o = out[name] = obj(name, np.asarray(V) * K, F, slots, part, fm)
        if name in ("Turbine wheel", "Compressor wheel"):
            points_carry(o, "up", G.wheel_marks(name)[0])
        if name == "Turbine wheel":
            points_carry(o, "glow", G.wheel_glow())
        if name == "Piston damaged":
            points_carry(o, "burn", G.piston_burn())
        if name == "Turbine housing":
            drilled(o, [(np.asarray(v) * K, f) for v, f in [G.port_cutter()]])
            heat_attribute(o)
        if name == "Coolant":
            drilled(o, [(np.asarray(v) * K, f) for v, f in G.boss_cutters()])
        if name == "Head":
            drilled(o, [(np.asarray(v) * K, f) for v, f in G.port_cutters()])
            for p in o.data.polygons:  # (the sawn front of the block)
                p.material_index = 1 if p.normal.y < -0.99 and p.center.y < 1e-4 else 0
    return out


def _ico(fine):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=fine, radius=1.0)
    out = np.array([v.co for v in bm.verts]), [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    return out


class Cloud:
    """A fixed number of small round grains; set() moves and sizes them (radius 0: gone). tall: how far they are drawn out upward (sparks)."""

    def __init__(self, name, n, mat, fine=2, tall=1.0):
        V, F = _ico(fine)
        V = V * (1.0, 1.0, tall)
        self.n, self.V = n, V
        faces = [tuple(i + k * len(V) for i in f) for k in range(n) for f in F]
        self.obj = obj(name, np.zeros((n * len(V), 3)), faces, [mat], "fx")
        self.obj.data.shade_smooth()

    def carry(self, name, each):
        """A number for every grain, on all of its points."""
        self.obj.data.attributes[name].data.foreach_set("value", np.repeat(np.asarray(each, np.float32), len(self.V)))

    def set(self, C, r):
        P = (C[:, None, :] + self.V[None] * r[:, None, None]).astype(np.float32)
        self.obj.data.vertices.foreach_set("co", P.reshape(-1))
        self.obj.data.update()
        self.obj.hide_render = not np.any(r > 0)


class Sheet:
    """The knock's front: a flat sheet facing the lens, shaped afresh on every frame (turbo_sim.shock_sheet)."""

    def __init__(self, name, mat):
        n = 240
        V, F = G.grid(np.zeros((n, len(sim.SHOCK_ROWS), 3)), close_u=True)
        self.obj = obj(name, V, F, [mat], "fx")
        points_carry(self.obj, "front", np.zeros(len(V)))

    def set(self, st):
        P, k = sim.shock_sheet(st)
        me = self.obj.data
        me.vertices.foreach_set("co", ((P + np.asarray(G.STATIONS["engine"])) * K).astype(np.float32).reshape(-1))
        me.attributes["front"].data.foreach_set("value", k.astype(np.float32).reshape(-1))
        me.update()
        self.obj.color = (*sim.shock_colour(st), 1)


def build_marks(Mt) -> dict:
    V, F = G.arrow_mark()
    arrows = [obj(f"Flow arrow {i:02d}", np.asarray(V), F, [Mt["arrow"]], "fx") for i in range(sim.ARROWS)]
    for o in arrows:
        o.visible_shadow = False
    air, fire = Cloud("Air fx", sim.MOTES, Mt["air mote"]), Cloud("Ember fx", sim.MOTES, Mt["ember"], tall=sim.EMBER_TALL)
    mist = Cloud("Mist fx", sim.MIST, Mt["air mote"], fine=1)
    cooled, hot = Cloud("Tank cool fx", sim.TANK, Mt["air mote"], fine=1), Cloud("Tank hot fx", sim.TANK, Mt["air mote"], fine=1)
    points_carry(fire.obj, "flare", np.zeros(len(fire.obj.data.vertices)))
    shock = Sheet("Shock fx", Mt["shock"])
    for o in (air.obj, fire.obj, mist.obj, cooled.obj, hot.obj, shock.obj):
        o.visible_shadow = False
    return dict(arrows=arrows, air=air, fire=fire, mist=mist, cooled=cooled, hot=hot, shock=shock)


def build_yard(Mt):
    s = 60.0
    return obj("Yard", [(-s, -s, -2.2), (s, -s, -2.2), (s, s, -2.2), (-s, s, -2.2)], [(0, 1, 2, 3)], [Mt["ground"]], "scenery")


# ---------------------------------------------------------------- the sky


def sun_in(env) -> tuple:
    """Where the picture's own sun stands: (azimuth, elevation) of its brightest spot."""
    w, h = env.size
    px = np.empty(w * h * env.channels, np.float32)
    env.pixels.foreach_get(px)
    lum = px.reshape(h, w, -1)[..., :3].sum(-1)
    b = 16
    small = lum[: h // b * b, : w // b * b].reshape(h // b, b, w // b, b).mean((1, 3))
    j, i = np.unravel_index(int(np.argmax(small)), small.shape)
    return math.pi - 2 * math.pi * (i + 0.5) * b / w, math.pi * ((j + 0.5) * b / h - 0.5)


def sky(sc, strength=0.80):
    """The pinned 4K sky as the world: it lights the set, the lens sees its clouds, and its own sun is the only sun."""
    w = bpy.data.worlds.new("Yard sky")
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
