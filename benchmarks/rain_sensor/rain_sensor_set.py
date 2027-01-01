"""EP.84. The meshes of rain_sensor_geom (the cutaway) and rain_sensor_car (the street) as Blender objects, their materials, the light.

One weather for the whole street: a node group, "Weather", which every outdoor material reads: how wet it is, where the wipers are in their cycle
and where the rain is in its beat. The renderer sets those three numbers on every frame (say) and nothing else makes it rain: drops on the glass
are a layer of its own normals, held off where a blade has just been; beads on the lacquer, the film on the road, the rings in its puddles and the
haze over the houses are layers too. No particles, no fluid.

Metals, rubber and sawn faces are the shared detail package's (benchmarks/detail/look); every material's roughness is then kept on its own side by
look.steady() (the renderer's build). Light comes from the marks of the cutaway only (ALLOWED_LIGHT): nothing outdoors shines by itself."""

from __future__ import annotations

import math

import bmesh
import bpy
import numpy as np

from benchmarks.detail import look as DL
from benchmarks.detail import params as DP
from benchmarks.doorhandle import door_real as R
from benchmarks.turbocharger import turbo_set as TS
from benchmarks.wheel_off import wheel_world as WW

from . import rain_sensor_car as C
from . import rain_sensor_marks as MK

M, mul = TS.M, TS.mul

# ---------------------------------------------------------------- the weather and the sky

SUN_FROM = (-0.93, -0.36)  # the dry day's sun: from the lens's left, so that the car's side is lit and its nose turns a little away
SEEN = dict(tint=(0.80, 0.95, 1.02), saturation=1.12, value=0.92)  # the blue sky as the lens looks at it
GREY_KEY = (-0.66, -0.30, 0.69)  # where the grey sky is brightest: over the lens's left shoulder


def weather():
    """The node group every outdoor material reads."""
    g = bpy.data.node_groups.get("Weather")
    if g is None:
        g = bpy.data.node_groups.new("Weather", "ShaderNodeTree")
        out = g.nodes.new("NodeGroupOutput")
        for k in ("Wet", "Wipe", "Beat", "Flag"):
            g.interface.new_socket(k, in_out="OUTPUT", socket_type="NodeSocketFloat")
            v = g.nodes.new("ShaderNodeValue")
            v.name = k
            g.links.new(v.outputs[0], out.inputs[k])
    return g


def set_weather(wet, wipe, beat, flag=0.0):
    """flag: how far a black flag has been swung over the windscreen (the dive alone: see _glass)."""
    g = weather()
    for k, v in (("Wet", wet), ("Wipe", wipe), ("Beat", beat), ("Flag", flag)):
        if g.nodes[k].outputs[0].default_value != v:
            g.nodes[k].outputs[0].default_value = v


def _w(mt, key):
    n = mt.node_tree.nodes.new("ShaderNodeGroup")
    n.node_tree = weather()
    return n.outputs[key]


def skies(sc):
    """Three worlds in one, by two values: the grey sky of a wet day (a soft gradient with slow clouds in it, brightest over the lens's left shoulder),
    the real sky with its one sun for the dry day (EP.76's scan, turned for this street), and the dim room the cutaway stands in."""
    from benchmarks.turbocharger import turbo_assets as TA

    w = bpy.data.worlds.new("Street sky")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    N, L = nt.nodes, nt.links
    N.clear()

    def node(kind, **kw):
        n = N.new(kind)
        for k, v in kw.items():
            if k in n.inputs:
                n.inputs[k].default_value = v
            else:
                setattr(n, k, v)
        return n

    def math_(op, a, b=None, clamp=False):
        n = node("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]

    def rgb(fac, a, b, blend="MIX"):
        n = node("ShaderNodeMix", data_type="RGBA", blend_type=blend)
        for i, v in ((0, fac), (6, a), (7, b)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            elif isinstance(v, tuple):
                n.inputs[i].default_value = (*v, 1.0)
            else:
                L.new(v, n.inputs[i])
        return n.outputs[2]

    co = node("ShaderNodeTexCoord").outputs["Generated"]
    sep = node("ShaderNodeSeparateXYZ")
    L.new(co, sep.inputs[0])
    z = sep.outputs[2]

    # the wet day
    up = math_("MAXIMUM", z, 0.0)
    rise = node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
    L.new(up, rise.inputs["Value"])
    rise.inputs["From Min"].default_value, rise.inputs["From Max"].default_value = 0.0, 0.62
    grey = rgb(rise.outputs[0], (0.545, 0.585, 0.630), (0.700, 0.750, 0.815))
    flat = node("ShaderNodeVectorMath", operation="DIVIDE")
    L.new(co, flat.inputs[0])
    low = node("ShaderNodeCombineXYZ")
    for i in range(3):
        L.new(math_("ADD", up, 0.16), low.inputs[i])
    L.new(low.outputs[0], flat.inputs[1])
    cloud = node("ShaderNodeTexNoise", Scale=0.55, Detail=5.0, Roughness=0.52, Distortion=0.35)
    L.new(flat.outputs[0], cloud.inputs["Vector"])
    lump = node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
    L.new(cloud.outputs["Fac"], lump.inputs["Value"])
    for k, v in (("From Min", 0.30), ("From Max", 0.72), ("To Min", 0.80), ("To Max", 1.10)):
        lump.inputs[k].default_value = v
    dot = node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    L.new(co, dot.inputs[0])
    k = np.array(GREY_KEY) / np.linalg.norm(GREY_KEY)
    dot.inputs[1].default_value = tuple(k)
    glow = math_("MULTIPLY", math_("POWER", math_("MAXIMUM", dot.outputs["Value"], 0.0), 7.0), 2.1)
    bright = math_("MULTIPLY", lump.outputs[0], math_("ADD", 1.0, glow))
    under = math_("GREATER_THAN", z, -0.02)
    wet = node("ShaderNodeBackground")
    L.new(rgb(under, (0.10, 0.11, 0.12), grey), wet.inputs["Color"])
    L.new(bright, wet.inputs["Strength"])

    # the dry day
    env = node("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(TA.PH / f"{TA.SKY}_4k.exr"), check_existing=True)
    az, el = TS.sun_in(env.image)
    turn = math.atan2(SUN_FROM[1], SUN_FROM[0]) - az
    mp = node("ShaderNodeMapping", vector_type="POINT")
    mp.inputs["Rotation"].default_value = (0.0, 0.0, -turn)
    L.new(co, mp.inputs["Vector"])
    L.new(mp.outputs["Vector"], env.inputs["Vector"])
    deep = node("ShaderNodeHueSaturation", Saturation=SEEN["saturation"], Value=SEEN["value"])
    L.new(rgb(1.0, env.outputs["Color"], SEEN["tint"], "MULTIPLY"), deep.inputs["Color"])
    sun = node("ShaderNodeBackground", Strength=0.80)
    L.new(rgb(node("ShaderNodeLightPath").outputs["Is Camera Ray"], env.outputs["Color"], deep.outputs["Color"]), sun.inputs["Color"])

    # the cutaway's room: dark, a little lighter where its softbox stands
    top = node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
    L.new(z, top.inputs["Value"])
    for key, v in (("From Min", -0.35), ("From Max", 0.95), ("To Min", 0.0), ("To Max", 1.0)):
        top.inputs[key].default_value = v
    room = node("ShaderNodeBackground", Strength=1.0)
    L.new(rgb(top.outputs[0], (0.016, 0.019, 0.024), (0.075, 0.085, 0.100)), room.inputs["Color"])

    dry, out_ = (node("ShaderNodeValue") for _ in range(2))
    dry.name, out_.name = "Dry", "Outdoors"
    day, all_ = node("ShaderNodeMixShader"), node("ShaderNodeMixShader")
    L.new(dry.outputs[0], day.inputs[0])
    L.new(wet.outputs[0], day.inputs[1])
    L.new(sun.outputs[0], day.inputs[2])
    L.new(out_.outputs[0], all_.inputs[0])
    L.new(room.outputs[0], all_.inputs[1])
    L.new(day.outputs[0], all_.inputs[2])
    last = node("ShaderNodeOutputWorld")
    L.new(all_.outputs[0], last.inputs["Surface"])
    return {"bg": wet, "dry": dry, "outdoors": out_, "sun_elevation": math.degrees(el), "turn": turn}


def set_sky(light, st) -> None:
    for k, v in (("outdoors", 1.0 if st["set"] == "street" else 0.0), ("dry", 0.0 if st["wet_day"] else 1.0)):
        if light[k].outputs[0].default_value != v:
            light[k].outputs[0].default_value = v


# ---------------------------------------------------------------- what materials are put together from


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


def _ends_in(mt):
    """(the material's output node, the socket that feeds it)."""
    out = next(n for n in mt.node_tree.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
    return out, out.inputs["Surface"].links[0].from_socket


def _clear(mt, share):
    """Lets what is behind through where share falls short of 1, whichever shader the material ends in."""
    nt = mt.node_tree
    out, was = _ends_in(mt)
    mix, through = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeBsdfTransparent")
    for a, b in ((through.outputs[0], mix.inputs[1]), (was, mix.inputs[2]), (mix.outputs[0], out.inputs["Surface"])):
        nt.links.new(a, b)
    if isinstance(share, (int, float)):
        mix.inputs[0].default_value = share
    else:
        nt.links.new(share, mix.inputs[0])
    return mt


def _fed(mt, name):
    """What an input of the Principled shader is fed with: a socket, or its own value."""
    s = _steel_light(mt).inputs[name]
    if s.is_linked:
        return s.links[0].from_socket
    return tuple(s.default_value)[:3] if hasattr(s.default_value, "__len__") else float(s.default_value)


def _soaked(mt, dark=0.58, film=0.55, smooth=0.16, gather=None):
    """What the rain does to something that stands in it: darker, as it has drunk, and under a thin film of water with a shine of its own.
    gather: a share (a socket) of how much water stands at a place."""
    wet = _w(mt, "Wet")
    b = _steel_light(mt)
    here = wet if gather is None else mul(mt, wet, gather)
    was = _fed(mt, "Base Color")
    TS._l(mt, WW._mix(mt, here, was, WW._mix(mt, 1.0, was, (dark, dark, dark * 1.02), "MULTIPLY")), b.inputs["Base Color"])
    TS._l(mt, WW._mixf(mt, here, float(b.inputs["Coat Weight"].default_value), film), b.inputs["Coat Weight"])
    b.inputs["Coat Roughness"].default_value, b.inputs["Coat IOR"].default_value = smooth, 1.33
    return mt


HAZE = dict(tone=(0.60, 0.635, 0.67), start=15.0, far=34.0, dry=0.05)


def _hazed(mt):
    """Far things fade into the falling rain: a share of their own shading gives way to an even grey that the sky lights. It gives no light."""
    nt = mt.node_tree
    out, was = _ends_in(mt)
    d = TS._n(mt, "ShaderNodeCameraData").outputs["View Distance"]
    far = M(mt, "MAXIMUM", M(mt, "SUBTRACT", d, HAZE["start"]), 0.0)
    veil = M(mt, "SUBTRACT", 1.0, M(mt, "EXPONENT", M(mt, "MULTIPLY", far, -1.0 / HAZE["far"])))
    veil = mul(mt, veil, WW._mixf(mt, _w(mt, "Wet"), HAZE["dry"], 1.0))
    grey, mix = TS._n(mt, "ShaderNodeBsdfDiffuse"), nt.nodes.new("ShaderNodeMixShader")
    grey.inputs[0].default_value = (*HAZE["tone"], 1)
    up = TS._n(mt, "ShaderNodeCombineXYZ")
    for i, v in enumerate((-0.45, -0.30, 0.84)):
        up.inputs[i].default_value = v
    nt.links.new(up.outputs[0], grey.inputs["Normal"])
    nt.links.new(veil, mix.inputs[0])
    nt.links.new(was, mix.inputs[1])
    nt.links.new(grey.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return mt


def _cells(mt, co, scale, near=0.20, far=0.42, flat=False):
    """Round drops strewn over a surface: (height 0..1 of each dome, each drop's own number 0..1). scale: how many a metre."""
    v = TS._n(mt, "ShaderNodeTexVoronoi", voronoi_dimensions="2D" if flat else "3D", Scale=scale)
    TS._l(mt, co, v.inputs["Vector"])
    own, size = WW._sep(mt, v.outputs["Color"])[:2]
    r = M(mt, "ADD", near, mul(mt, size, far - near))
    q = M(mt, "DIVIDE", v.outputs["Distance"], r)
    dome = M(mt, "SQRT", M(mt, "MAXIMUM", M(mt, "SUBTRACT", 1.0, mul(mt, q, q)), 0.0))
    return dome, own


def _held(mt, own, share):
    """1 for the drops that are there when `share` of them are."""
    return M(mt, "LESS_THAN", own, share)


# ---------------------------------------------------------------- the car

PEEL = dict(scale=400.0, height=0.000024, strength=0.09)  # the lacquer's fine skin: waves a metre, metres high, how strongly it bends a reflection
SWELL = dict(scale=26.0, height=0.000075, strength=0.40)  # and the longer waves under it (4 cm), what a lens sees of an orange peel from across a yard
COAT_ROUGH, DUST = 0.05, 0.55


def _paint():
    """Clear lacquer over a metallic blue. The lacquer has the skin of a sprayed one (orange peel), so what is mirrored in it swims a little. Dry: dried
    drops, fine specks and road dust lie on it, more of it low down and behind the wheels. Wet: beads stand on it, and the dust low down is a wet, darker film."""
    mt = R.pbr("Car paint", (0.017, 0.105, 0.235), 0.34, 0.35, coat_weight=1.0, coat_roughness=COAT_ROUGH)
    wet = _w(mt, "Wet")
    co = WW._co(mt)
    z = WW._sep(mt, co)[2]
    flake = WW._noise(mt, co, 1400.0, 1.0)
    col = WW._mix(mt, WW._ramp(mt, flake, 0.45, 0.70), (0.012, 0.084, 0.196), (0.027, 0.146, 0.305))
    grime = WW._noise(mt, co, 6.0, 5.0, 0.65)
    low = mul(mt, WW._ramp(mt, z, 0.52, 0.17, 0.0, DUST), WW._ramp(mt, grime, 0.35, 0.75, 0.35, 1.0))
    looks = WW._sep(mt, TS._n(mt, "ShaderNodeNewGeometry").outputs["Normal"])[2]
    up = mul(mt, WW._ramp(mt, looks, 0.55, 0.97), WW._ramp(mt, grime, 0.40, 0.72, 0.02, 0.08))
    cells = TS._n(mt, "ShaderNodeTexVoronoi", Scale=74.0)
    TS._l(mt, co, cells.inputs["Vector"])
    ring = mul(mt, WW._ramp(mt, cells.outputs["Distance"], 0.16, 0.24), WW._ramp(mt, cells.outputs["Distance"], 0.34, 0.26), M(mt, "GREATER_THAN", WW._sep(mt, cells.outputs["Color"])[0], 0.74))
    specks = WW._ramp(mt, WW._noise(mt, co, 150.0, 3.0, 0.75), 0.62, 0.80, 0.0, 0.22)
    lying = M(mt, "ADD", up, M(mt, "ADD", mul(mt, ring, 0.14), specks))  # (what lies on it only on a dry day)
    dust = M(mt, "MINIMUM", M(mt, "ADD", low, mul(mt, lying, WW._mixf(mt, wet, 1.0, 0.0))), 0.86)
    col = WW._mix(mt, dust, col, WW._mix(mt, wet, (0.170, 0.152, 0.128), (0.060, 0.054, 0.046)))
    line = mul(mt, TS._n(mt, "ShaderNodeAttribute", attribute_name="grime").outputs["Fac"], WW._ramp(mt, WW._noise(mt, co, 11.0, 5.0, 0.6), 0.25, 0.60, 0.62, 0.92))  # what rain has washed out of the shut lines
    col, dust = WW._mix(mt, line, col, (0.012, 0.0115, 0.0105)), M(mt, "MAXIMUM", dust, line)
    peel = WW._bump(mt, WW._noise(mt, co, SWELL["scale"], 2.0, 0.5), SWELL["strength"], SWELL["height"])
    peel = WW._bump(mt, WW._noise(mt, co, PEEL["scale"], 2.0, 0.5), PEEL["strength"], PEEL["height"], peel)
    # the beads: two sizes, thicker on what looks up, and the runs they leave on what stands upright
    thick = WW._ramp(mt, looks, -0.15, 0.55, 0.30, 0.78)
    big, a = _cells(mt, co, 62.0, 0.16, 0.34)
    small, b = _cells(mt, co, 150.0, 0.20, 0.40)
    stood = M(mt, "MAXIMUM", mul(mt, big, _held(mt, a, thick)), mul(mt, small, _held(mt, b, thick), 0.42))
    beads = WW._bump(mt, mul(mt, stood, wet), 1.0, 0.0021, peel)
    bs = _steel_light(mt)
    TS._l(mt, WW._mixf(mt, dust, COAT_ROUGH, WW._mixf(mt, wet, 0.36, 0.12)), bs.inputs["Coat Roughness"])
    TS._l(mt, WW._mixf(mt, dust, 1.0, WW._mixf(mt, wet, 0.45, 0.90)), bs.inputs["Coat Weight"])
    TS._l(mt, beads, bs.inputs["Coat Normal"])
    return TS.finish(mt, col, WW._mixf(mt, dust, 0.34, 0.70))


GLASS = dict(transmission_weight=1.0, ior=1.5)  # every pane is a slab of its own, 4.5 mm thick


def _since(mt, x, y, phase, name):
    """How long ago (in wiper cycles, 0..1) a blade last went over a place of the windscreen seen from above, and whether it ever does: the blade's own
    path (rain_sensor_car.on_glass) worked backwards. Returns (since, swept)."""
    (px, py), (s0, s1), full = C.WIPERS[name]
    X, V = M(mt, "SUBTRACT", x, px), M(mt, "DIVIDE", M(mt, "SUBTRACT", y, py), C.FLAT)
    r2 = M(mt, "ADD", mul(mt, X, X), mul(mt, V, V))
    s = M(mt, "SQRT", M(mt, "MAXIMUM", M(mt, "SUBTRACT", r2, C.ASIDE**2), 0.0))
    at = M(mt, "SUBTRACT", M(mt, "ARCTAN2", V, M(mt, "MULTIPLY", X, -1.0)), M(mt, "ARCTAN2", C.ASIDE, s))
    share = M(mt, "DIVIDE", at, math.radians(full))
    inside = mul(mt, M(mt, "GREATER_THAN", s, s0), M(mt, "LESS_THAN", s, s1), M(mt, "GREATER_THAN", share, 0.0), M(mt, "LESS_THAN", share, 1.0))
    c = M(mt, "MINIMUM", M(mt, "MAXIMUM", M(mt, "SUBTRACT", 1.0, M(mt, "MULTIPLY", share, 2.0)), -1.0), 1.0)
    half = M(mt, "DIVIDE", M(mt, "ARCCOSINE", c), 2 * math.pi)
    a, b = (M(mt, "FRACT", M(mt, "ADD", M(mt, op, phase, half), 1.0)) for op in ("SUBTRACT", "ADD"))
    return M(mt, "MINIMUM", a, b), inside


FLAGGED = 0.96  # how much of the sky a flag takes off the flat of the pane


def _lies_flat(mt, normal, lo, hi):
    """1 where a normal looks the way its mesh does, 0 where it leans off as far as the cosine lo; soft between."""
    dot = TS._n(mt, "ShaderNodeVectorMath", operation="DOT_PRODUCT")
    TS._l(mt, normal, dot.inputs[0])
    TS._l(mt, TS._n(mt, "ShaderNodeNewGeometry").outputs["Normal"], dot.inputs[1])
    return WW._ramp(mt, dot.outputs["Value"], lo, hi)


def _flag_over(mt, skin, normal, tint):
    """The pane under a black flag (weather), as a film crew holds one over a windscreen to see in: where it lies flat it mirrors black cloth, so only what
    comes through it is left; where a drop's slope leans away by a dozen degrees it looks past the cloth, and glints as before. With no flag: `skin` itself.
    (A shader of its own: the Principled one gives its clear part the whole mirror, whatever its specular level says.)"""
    nt = mt.node_tree
    bare, over = TS._n(mt, "ShaderNodeBsdfRefraction"), nt.nodes.new("ShaderNodeMixShader")
    bare.inputs["Color"].default_value = (*(math.sqrt(v) for v in tint), 1)
    bare.inputs["Roughness"].default_value, bare.inputs["IOR"].default_value = 0.0, GLASS["ior"]
    TS._l(mt, normal, bare.inputs["Normal"])
    TS._l(mt, mul(mt, _w(mt, "Flag"), FLAGGED, _lies_flat(mt, normal, 0.970, 0.998)), over.inputs[0])
    nt.links.new(skin, over.inputs[1])
    nt.links.new(bare.outputs[0], over.inputs[2])
    return over.outputs[0]


def _behind_glass(mt, share, normal=None):
    """What lies flat behind the windscreen has the same flag before it: `share` of its own mirror goes dark with the pane's, where its normal looks that way."""
    b = _steel_light(mt)
    k = mul(mt, _w(mt, "Flag"), share)
    if normal is not None:
        k = mul(mt, k, _lies_flat(mt, normal, 0.960, 0.996))
        for key in ("Normal", "Coat Normal"):
            TS._l(mt, normal, b.inputs[key])
    for key in ("Specular IOR Level", "Coat Weight"):
        was = b.inputs[key].default_value
        if was:
            TS._l(mt, mul(mt, M(mt, "SUBTRACT", 1.0, k), was), b.inputs[key])
    return mt


def _pad_window():
    """The sensor's two windows as the street sees them: dark, polished, each the face of a lens, nearly flat in the middle and falling away at the rim, so that
    under the flag the middle is black and the rim still has the sky's light in it. (The bulge is the shader's: the mesh lies flat against the glass.)"""
    mt = R.pbr("Sensor windows", (0.0045, 0.0020, 0.0030), 0.05, 0.0, coat_weight=1.0, coat_roughness=0.02)
    at, axes, _ = C.pad_frame()
    off = TS._n(mt, "ShaderNodeVectorMath", operation="SUBTRACT")
    TS._l(mt, WW._co(mt), off.inputs[0])
    off.inputs[1].default_value = tuple(at)
    along = []
    for k in (0, 1):
        dot = TS._n(mt, "ShaderNodeVectorMath", operation="DOT_PRODUCT")
        TS._l(mt, off.outputs[0], dot.inputs[0])
        dot.inputs[1].default_value = tuple(axes[:, k])
        along.append(dot.outputs["Value"])
    (x, y), (ox, a, b) = along, C.WINDOWS
    u = M(mt, "DIVIDE", M(mt, "SUBTRACT", M(mt, "ABSOLUTE", x), ox), a)
    v = M(mt, "DIVIDE", y, b)
    r2 = M(mt, "MINIMUM", M(mt, "ADD", mul(mt, u, u), mul(mt, v, v)), 1.0)
    return _behind_glass(mt, 0.97, WW._bump(mt, M(mt, "SUBTRACT", 1.0, mul(mt, r2, r2)), 1.0, 0.0007))


def _glass(name, tint=(0.88, 0.91, 0.90), dust=0.035, film=(0.30, 0.29, 0.27), rained=False):
    """Clear safety glass: what stands behind it shows through, the sky and the street lie on it, a film of dust hangs on it, more of it along the bottom.
    A shadow ray goes straight on, a little dimmed: the light reaches the seats. rained: on a wet day drops stand on its outer face, fewer where a blade has
    just been, and a thin smear runs behind the rubber. Under a flag (weather) the flat of the pane mirrors black cloth and not the sky, and what stands behind
    it comes clear; the drops' own slopes look past the cloth and go on glinting."""
    mt = R.pbr(name, tint, 0.0, 0.0, **GLASS)
    nt = mt.node_tree
    out, _ = _ends_in(mt)
    co = WW._co(mt)
    b = _steel_light(mt)
    wet = _w(mt, "Wet") if rained else None
    cloth_share = None
    if rained:
        x, y, z = WW._sep(mt, co)[:3]
        tc = TS._n(mt, "ShaderNodeTexCoord").outputs["Normal"]
        nx, ny, nz = WW._sep(mt, tc)[:3]
        outward = M(mt, "ADD", M(mt, "ADD", mul(mt, nx, x), mul(mt, ny, M(mt, "SUBTRACT", y, 0.3))), mul(mt, nz, M(mt, "SUBTRACT", z, 0.75)))
        outer = M(mt, "GREATER_THAN", outward, 0.0)
        screen = mul(mt, M(mt, "LESS_THAN", y, -0.07), M(mt, "GREATER_THAN", nz, 0.3))
        phase = _w(mt, "Wipe")
        (t1, in1), (t2, in2) = (_since(mt, x, y, phase, n) for n in C.WIPERS)
        t = M(mt, "MINIMUM", WW._mixf(mt, in1, 1.0, t1), WW._mixf(mt, in2, 1.0, t2))
        swept = mul(mt, M(mt, "MAXIMUM", in1, in2), screen)
        t = WW._mixf(mt, swept, 1.0, t)
        many = WW._mixf(mt, swept, 0.58, WW._ramp(mt, t, 0.03, 0.90, 0.015, 0.26))
        big, p = _cells(mt, co, 78.0, 0.17, 0.40)
        mid, q = _cells(mt, co, 150.0, 0.18, 0.42)
        tiny, r = _cells(mt, co, 330.0, 0.20, 0.44)
        drops = M(mt, "MAXIMUM", mul(mt, big, _held(mt, p, mul(mt, many, 0.62))), M(mt, "MAXIMUM", mul(mt, mid, _held(mt, q, many), 0.52), mul(mt, tiny, _held(mt, r, mul(mt, many, 0.6)), 0.24)))
        # the smear behind the blade: fine arcs round the spindle that close within a tenth of a cycle
        arcs = WW._noise(mt, co, 210.0, 2.0, 0.6)
        smear = mul(mt, arcs, WW._ramp(mt, t, 0.10, 0.0), swept, 0.10)
        stood = mul(mt, M(mt, "ADD", drops, smear), wet, outer)
        skin_of = WW._bump(mt, stood, 1.0, 0.0017)
        TS._l(mt, skin_of, b.inputs["Normal"])
        # the dry day: dust all over but where the blades have been, and an edge of it pushed up at the end of their way
        low = WW._ramp(mt, y, -0.52, -0.74, 0.0, 1.0)
        veil = WW._mixf(mt, swept, M(mt, "ADD", 1.9, mul(mt, low, 2.2)), 0.55)
        cloth_share = WW._mixf(mt, wet, veil, 0.35)
    skin, straight = _flag_over(mt, b.outputs[0], skin_of, tint) if rained else b.outputs[0], nt.nodes.new("ShaderNodeBsdfTransparent")
    straight.inputs[0].default_value = (*(v * v * 0.92 for v in tint), 1)
    if dust:
        cloth, over = TS._n(mt, "ShaderNodeBsdfDiffuse"), nt.nodes.new("ShaderNodeMixShader")
        cloth.inputs[0].default_value = (*film, 1)
        much = mul(mt, WW._ramp(mt, WW._noise(mt, co, 7.0, 6.0, 0.66), 0.30, 0.78, 0.35, 1.6), dust)
        TS._l(mt, much if cloth_share is None else mul(mt, much, cloth_share), over.inputs[0])
        nt.links.new(skin, over.inputs[1])
        nt.links.new(cloth.outputs[0], over.inputs[2])
        skin = over.outputs[0]
    pick, ray = nt.nodes.new("ShaderNodeMixShader"), TS._n(mt, "ShaderNodeLightPath")
    nt.links.new(ray.outputs["Is Shadow Ray"], pick.inputs[0])
    nt.links.new(skin, pick.inputs[1])
    nt.links.new(straight.outputs[0], pick.inputs[2])
    nt.links.new(pick.outputs[0], out.inputs["Surface"])
    return mt


def _rain():
    """Falling drops drawn out by the shutter: thin, soft at both ends and at both sides, as light as the sky they are lit by; none right before the lens."""
    mt = bpy.data.materials.new("Falling rain")
    mt.use_nodes = True
    nt = mt.node_tree
    nt.nodes.remove(_steel_light(mt))
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    across, along, own = (TS.attribute(mt, k) for k in ("across", "along", "own"))
    soft = M(mt, "MAXIMUM", M(mt, "SUBTRACT", 1.0, mul(mt, across, across)), 0.0)
    ends = mul(mt, WW._ramp(mt, along, 0.0, 0.30), WW._ramp(mt, along, 1.0, 0.45))
    clear_of_lens = WW._ramp(mt, TS._n(mt, "ShaderNodeCameraData").outputs["View Distance"], *C.LENS_CLEAR)
    share = mul(mt, own, soft, ends, clear_of_lens, _w(mt, "Wet"))
    a, b, both, mix, clear = (nt.nodes.new(k) for k in ("ShaderNodeBsdfDiffuse", "ShaderNodeBsdfTranslucent", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeBsdfTransparent"))
    for n in (a, b):
        n.inputs[0].default_value = (0.93, 0.96, 1.0, 1)
    both.inputs[0].default_value = 0.5
    for p, q in ((a.outputs[0], both.inputs[1]), (b.outputs[0], both.inputs[2]), (share, mix.inputs[0]), (clear.outputs[0], mix.inputs[1]), (both.outputs[0], mix.inputs[2]), (mix.outputs[0], out.inputs["Surface"])):
        nt.links.new(p, q)
    return mt


# ---------------------------------------------------------------- the street


def _ground(name, scan, size, sat=1.0, val=1.0, hue=0.5, cloud=0.30, relief=0.7, rough=None):
    mt = R.pbr(name, (0.2, 0.2, 0.2), 0.88)
    co = WW._co(mt)
    pic = WW._hsv(mt, TS.tex(mt, scan, "diff", co, size), hue, sat, val)
    col = WW._mix(mt, mul(mt, WW._ramp(mt, WW._noise(mt, co, 0.9, 6.0, 0.62), 0.35, 0.70), cloud), pic, WW._hsv(mt, pic, 0.5, 0.9, 0.45))
    rgh = WW._ramp(mt, WW._bw(mt, TS.tex(mt, scan, "rough", co, size)), 0.1, 0.9, 0.62, 0.95) if rough is None else rough
    return mt, co, col, rgh, WW._normal_map(mt, TS.tex(mt, scan, "nor_gl", co, size), relief)


def _line(mt, v, at, half, soft):
    """1 on a stripe round `at`, 0 outside it."""
    return WW._ramp(mt, M(mt, "ABSOLUTE", M(mt, "SUBTRACT", v, at)), half + soft, half)


RUTS = 0.75  # half the distance between the two tracks that tyres have worn in each lane (metres)
LANES = (0.0, 3.75, -4.6)  # the lanes' middles across the street
POOLS = (  # where water stands on a wet day: x, y, half length, half width, turn (the first four lie before the opening's lens, and the car lies in them)
    (-1.72, -2.80, 0.95, 0.46, -0.58), (-2.98, -3.42, 0.56, 0.30, -0.50), (-0.38, -2.58, 0.62, 0.28, -0.60), (-2.10, -4.46, 0.55, 0.24, -0.66),
    (2.9, -2.6, 1.35, 0.50, 0.15), (1.2, 4.4, 1.2, 0.55, 0.0), (-4.4, 0.9, 1.0, 0.45, 0.1), (3.6, 6.5, 1.5, 0.6, 1.3))
DASH = (3.0, 7.5, 0.060)  # the lane line: a dash's length, from one to the next, half its width


def _road():
    """The street: a worn scan in two sizes, the tracks that tyres have polished in each lane, a dashed line worn thin, patched joints. Wet: it has drunk and
    turned dark, a film lies on it, and where it dips water stands: there the sky and the houses lie in it, and every drop draws a ring."""
    mt, co, col, rgh, relief = _ground("Street asphalt", "asphalt_02", 2.4, 0.80, 1.20, cloud=0.50, relief=0.85)
    nt_relief = relief.node
    wet, beat = _w(mt, "Wet"), _w(mt, "Beat")
    x, y = WW._sep(mt, co)[:2]
    worn = WW._noise(mt, co, 3.1, 6.0, 0.64)
    along = TS.stretched(mt, co, (26.0, 0.9, 1.0), 4.0)
    track = None
    for lane in LANES:
        k = _line(mt, M(mt, "ABSOLUTE", M(mt, "SUBTRACT", x, lane)), RUTS, 0.09, 0.12)
        track = k if track is None else M(mt, "MAXIMUM", track, k)
    track = mul(mt, track, WW._ramp(mt, along, 0.28, 0.66, 0.30, 1.0), WW._ramp(mt, worn, 0.25, 0.60, 0.45, 1.0))
    col = WW._mix(mt, mul(mt, track, 0.45), col, (0.040, 0.040, 0.041))
    # a seam down the middle of the near lane's edge, run full of tar
    seam = _line(mt, M(mt, "ADD", x, mul(mt, WW._noise(mt, co, 1.3, 4.0, 0.6), 0.16)), -1.93, 0.0045, 0.005)
    across = _line(mt, M(mt, "ADD", y, mul(mt, WW._noise(mt, co, 1.1, 5.0, 0.62, 0.3), 0.30)), 1.35, 0.005, 0.005)
    seam = M(mt, "MAXIMUM", seam, across)
    col = WW._mix(mt, mul(mt, seam, 0.72), col, (0.016, 0.016, 0.017))
    # the line between the lanes
    long, step, half = DASH
    in_dash = M(mt, "LESS_THAN", M(mt, "FRACT", M(mt, "DIVIDE", M(mt, "ADD", y, 200.0 * step + 0.9), step)), long / step)
    paint = mul(mt, _line(mt, M(mt, "ADD", x, mul(mt, WW._noise(mt, co, 30.0, 3.0), 0.006)), C.Y.LINE_X, half, 0.004), in_dash, WW._ramp(mt, WW._noise(mt, co, 17.0, 6.0, 0.72), 0.34, 0.46, 0.05, 0.95))
    col = WW._mix(mt, paint, col, (0.66, 0.655, 0.63))
    rgh = WW._mixf(mt, track, rgh, 0.66)
    rgh = WW._mixf(mt, paint, rgh, 0.55)
    # where water stands
    edge = mul(mt, M(mt, "SUBTRACT", WW._noise(mt, co, 2.3, 6.0, 0.60, 0.25), 0.5), 0.95)
    pool = None
    for px, py, a, b, q in POOLS:
        u = M(mt, "ADD", M(mt, "MULTIPLY", M(mt, "SUBTRACT", x, px), math.cos(q) / a), M(mt, "MULTIPLY", M(mt, "SUBTRACT", y, py), math.sin(q) / a))
        v = M(mt, "SUBTRACT", M(mt, "MULTIPLY", M(mt, "SUBTRACT", y, py), math.cos(q) / b), M(mt, "MULTIPLY", M(mt, "SUBTRACT", x, px), math.sin(q) / b))
        d = M(mt, "ADD", M(mt, "SQRT", M(mt, "ADD", mul(mt, u, u), mul(mt, v, v))), edge)
        k = WW._ramp(mt, d, 1.02, 0.80)
        pool = k if pool is None else M(mt, "MAXIMUM", pool, k)
    gutter = mul(mt, WW._ramp(mt, M(mt, "ADD", x, mul(mt, edge, 0.35)), C.Y.KERB_X - 0.62, C.Y.KERB_X - 0.25), 0.9)
    loose = WW._ramp(mt, WW._noise(mt, co, 0.46, 5.0, 0.58, 0.3), 0.66, 0.72)
    pool = mul(mt, M(mt, "MAXIMUM", M(mt, "MAXIMUM", pool, gutter), loose), wet)
    drunk = WW._mix(mt, 1.0, col, (0.40, 0.405, 0.415), "MULTIPLY")
    col = WW._mix(mt, wet, col, drunk)
    col = WW._mix(mt, pool, col, WW._mix(mt, 1.0, col, (0.50, 0.50, 0.50), "MULTIPLY"))
    damp = WW._ramp(mt, WW._noise(mt, co, 2.6, 5.0, 0.6), 0.25, 0.75, 0.18, 0.25)
    rgh = WW._mixf(mt, pool, WW._mixf(mt, wet, rgh, damp), 0.025)
    # the rings
    ring = None
    for scale, shift in ((6.0, 0.0), (4.3, 0.37)):
        v = TS._n(mt, "ShaderNodeTexVoronoi", voronoi_dimensions="2D", Scale=scale)
        TS._l(mt, M_shift(mt, co, shift), v.inputs["Vector"])
        p = M(mt, "FRACT", M(mt, "ADD", beat, WW._sep(mt, v.outputs["Color"])[0]))
        d = M(mt, "DIVIDE", v.outputs["Distance"], scale)
        off = M(mt, "DIVIDE", M(mt, "SUBTRACT", d, M(mt, "ADD", 0.006, mul(mt, p, 0.070))), 0.0060)
        k = mul(mt, M(mt, "EXPONENT", mul(mt, off, off, -1.0)), M(mt, "SUBTRACT", 1.0, p))
        ring = k if ring is None else M(mt, "MAXIMUM", ring, k)
    TS._l(mt, WW._mixf(mt, wet, 0.85, WW._mixf(mt, pool, 0.20, 0.0)), nt_relief.inputs["Strength"])
    normal = WW._bump(mt, mul(mt, ring, M(mt, "POWER", pool, 6.0)), 1.0, 0.0007, WW._bump(mt, seam, -0.45, 0.005, relief))
    b = _steel_light(mt)
    b.inputs["IOR"].default_value = 1.42
    return TS.finish(mt, col, rgh, None, normal)


def M_shift(mt, co, k):
    """A place moved across a pattern, so that two of them do not lie on each other."""
    n = TS._n(mt, "ShaderNodeVectorMath", operation="ADD")
    TS._l(mt, co, n.inputs[0])
    n.inputs[1].default_value = (k, 1.7 * k, 0.0)
    return n.outputs[0]


def _drips():
    """Where water has run down the wall: (from x, to x, from z down, how far, how strong), under the ends of every sill and under the gutter's joints."""
    out = [(-7.2, 6.6, 5.35, 0.95, 0.34), (1.60, 1.90, 2.6, 2.5, 0.55), (4.95, 5.25, 5.35, 3.1, 0.60), (-0.75, -0.55, 5.35, 2.2, 0.50)]
    for a, b, c, _ in C.Y.WINDOWS:
        z = c - 0.055
        out += [(a - 0.09, a + 0.10, z, 1.15, 0.78), (b - 0.10, b + 0.09, z, 1.05, 0.72), (a, b, z, 0.55, 0.36)]
    return out


def _render(name="House render", flip=False, tone=(0.60, 0.555, 0.47), sat=0.62, val=1.06):
    """A house front's render, twenty winters old: the scan under a thin wash of its own colour, water marks under sills and gutter, hairline cracks
    from its openings, earth splashed up from the ground, one mended patch."""
    mt = R.pbr(name, (0.62, 0.58, 0.50), 0.90)
    co = WW._co(mt)
    x, _, z = WW._sep(mt, co)[:3]
    if flip:
        x = M(mt, "MULTIPLY", x, -1.0)
    pic = WW._hsv(mt, TS.tex(mt, "painted_plaster_wall", "diff", co, 2.2), 0.5, sat, val)
    col = WW._mix(mt, 0.30 if not flip else 0.62, pic, tone)
    big = WW._noise(mt, co, 0.85, 6.0, 0.62)
    col = WW._mix(mt, WW._ramp(mt, big, 0.32, 0.70, 0.0, 0.30), col, (0.395, 0.360, 0.300))
    col = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 7.5, 6.0, 0.70), 0.46, 0.80, 0.0, 0.34), col, (0.70, 0.665, 0.585))
    jag = mul(mt, M(mt, "SUBTRACT", WW._noise(mt, co, 4.6, 6.0, 0.66), 0.5), 0.62)
    mended = M(mt, "SQRT", M(mt, "ADD", *(mul(mt, d, d) for d in (mul(mt, M(mt, "SUBTRACT", x, 5.27), 0.62), M(mt, "SUBTRACT", z, 2.82)))))
    patch = WW._ramp(mt, M(mt, "ADD", mended, jag), 0.25, 0.15)
    col = WW._mix(mt, mul(mt, patch, 0.26), col, (0.640, 0.605, 0.535))
    # streaks: thin across, long down
    fine, wide = TS.stretched(mt, co, (31.0, 1.0, 0.55), 5.0), TS.stretched(mt, co, (8.0, 1.0, 0.35), 4.0)
    streak = mul(mt, WW._ramp(mt, fine, 0.34, 0.66, 0.15, 1.0), WW._ramp(mt, wide, 0.32, 0.64, 0.25, 1.0))
    wet = None
    for a, b, top, reach, strong in _drips():
        m = mul(mt, WW._ramp(mt, M(mt, "ABSOLUTE", M(mt, "SUBTRACT", x, (a + b) / 2)), (b - a) / 2 + 0.05, max(0.0, (b - a) / 2 - 0.06)), WW._ramp(mt, z, top - reach, top - 0.02), M(mt, "LESS_THAN", z, top + 0.01), strong)
        wet = m if wet is None else M(mt, "MAXIMUM", wet, m)
    wet = mul(mt, wet, streak)
    col = WW._mix(mt, wet, col, (0.150, 0.138, 0.108))
    line = lambda scale, half, dist: WW._ramp(mt, M(mt, "ABSOLUTE", M(mt, "SUBTRACT", WW._noise(mt, co, scale, 4.0, 0.52, dist), 0.5)), half, 0.35 * half)  # noqa: E731
    crack = mul(mt, M(mt, "MAXIMUM", line(0.62, 0.0022, 0.5), mul(mt, line(1.7, 0.0040, 0.3), 0.6)), WW._ramp(mt, WW._noise(mt, co, 0.52, 2.0), 0.50, 0.60))
    col = WW._mix(mt, mul(mt, crack, 0.66), col, (0.135, 0.118, 0.095))
    splash = mul(mt, WW._ramp(mt, M(mt, "ADD", z, mul(mt, M(mt, "SUBTRACT", WW._noise(mt, co, 5.0, 6.0, 0.68), 0.5), 0.55)), 0.74, 0.18), WW._ramp(mt, WW._noise(mt, co, 46.0, 3.0, 0.7), 0.30, 0.62, 0.45, 1.0))
    col = WW._mix(mt, mul(mt, splash, 0.72), col, (0.190, 0.150, 0.105))
    grain = WW._bump(mt, WW._noise(mt, co, 95.0, 5.0, 0.66), 0.42, 0.005)
    return TS.finish(mt, col, WW._mixf(mt, wet, 0.92, 0.70), None, WW._bump(mt, crack, -0.7, 0.003, WW._bump(mt, WW._noise(mt, co, 6.0, 3.0), 0.25, 0.012, grain)))


def _lawn():
    """Short grass from a little way off: the scan's own light and dark, in two greens."""
    mt = R.pbr("Lawn", (0.07, 0.12, 0.03), 0.94)
    co = WW._co(mt)
    light = WW._ramp(mt, WW._bw(mt, TS.tex(mt, "withered_grass", "diff", co, 1.7)), 0.04, 0.34)
    col = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 1.3, 5.0, 0.6), 0.36, 0.66, 0.0, 0.45), WW._mix(mt, light, (0.020, 0.044, 0.008), (0.095, 0.150, 0.034)), WW._mix(mt, light, (0.034, 0.048, 0.012), (0.150, 0.165, 0.052)))
    return TS.finish(mt, col, None, None, WW._normal_map(mt, TS.tex(mt, "withered_grass", "nor_gl", co, 1.7), 0.9))


def _leaf(name="Hedge leaves", shade=1.0):
    """Leaves: waxy, each its own green, new pale ones among them, a few gone brown."""
    mt = R.pbr(name, (0.040, 0.090, 0.020), 0.38)
    co = WW._co(mt)
    each = WW._noise(mt, co, 27.0, 1.0)
    green = WW._mix(mt, WW._ramp(mt, each, 0.28, 0.72), (0.012, 0.036, 0.007), (0.070, 0.140, 0.026))
    green = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 3.0, 4.0), 0.44, 0.74, 0.0, 0.55), green, (0.090, 0.140, 0.030))
    green = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 41.0, 1.0), 0.72, 0.78, 0.0, 0.8), green, (0.150, 0.105, 0.035))
    if shade != 1.0:
        green = WW._hsv(mt, green, 0.5, 0.86, shade)
    return TS.finish(mt, green, WW._ramp(mt, each, 0.3, 0.7, 0.34, 0.60), None)


def _roof():
    """Clay tiles, each fired its own colour, grey lichen on them, streaks down the slope."""
    mt = R.pbr("Roof tiles", (0.115, 0.056, 0.040), 0.82)
    co = WW._co(mt)
    each = TS.stretched(mt, co, (3.4, 1.7, 1.7), 1.0)
    col = WW._mix(mt, WW._ramp(mt, each, 0.28, 0.72), (0.074, 0.036, 0.028), (0.200, 0.098, 0.062))
    col = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 9.0, 5.0, 0.7), 0.44, 0.72, 0.0, 0.62), col, (0.055, 0.036, 0.030))
    lichen = mul(mt, WW._ramp(mt, WW._noise(mt, co, 13.0, 6.0, 0.72), 0.55, 0.66), WW._ramp(mt, WW._noise(mt, co, 1.1, 3.0), 0.42, 0.62))
    col = WW._mix(mt, mul(mt, lichen, 0.75), col, (0.260, 0.255, 0.205))
    return TS.finish(mt, col, None, None, WW._bump(mt, WW._noise(mt, co, 60.0, 4.0, 0.6), 0.4, 0.004))


def _weathered(name, tone, rough, low=0.0, dirt=(0.150, 0.125, 0.095), cloud=0.05, size=3.0, streaks=0.18, bump=0.0, **kw):
    """Something painted or cast that stands outside: runs of dirt down it, more of it near the ground (up to `low` metres)."""
    mt = _matte(name, tone, rough, 0.0, cloud, size, bump, **kw)
    b = _steel_light(mt)
    co = WW._co(mt)
    was = b.inputs["Base Color"].links[0].from_socket
    run = mul(mt, WW._ramp(mt, TS.stretched(mt, co, (17.0, 17.0, 0.8), 4.0), 0.46, 0.78), streaks)
    if low:
        run = M(mt, "MAXIMUM", run, mul(mt, WW._ramp(mt, M(mt, "ADD", WW._sep(mt, co)[2], mul(mt, WW._noise(mt, co, 6.0, 5.0, 0.66), 0.35)), low + 0.17, 0.12), 0.68))
    TS._l(mt, WW._mix(mt, run, was, dirt), b.inputs["Base Color"])
    return mt


def _cloth(name, tone, size, rough=0.95):
    """Woven cloth: a fine weave, a little pile."""
    mt = _matte(name, tone, rough, 0.0, 0.14, size, 0.35)
    _steel_light(mt).inputs["Sheen Weight"].default_value = 0.35
    return mt


def _brick():
    """A chimney's stack: bricks with their joints."""
    mt = R.pbr("Chimney brick", (0.25, 0.10, 0.07), 0.88)
    n = TS._n(mt, "ShaderNodeTexBrick", Scale=1.0)
    for k, v in (("Brick Width", 0.225), ("Row Height", 0.075), ("Mortar Size", 0.006), ("Color1", (0.215, 0.090, 0.062, 1)), ("Color2", (0.300, 0.130, 0.085, 1)), ("Mortar", (0.30, 0.28, 0.25, 1))):
        n.inputs[k].default_value = v
    co = WW._co(mt)
    x, y, z = WW._sep(mt, co)[:3]
    v = TS._n(mt, "ShaderNodeCombineXYZ")
    TS._l(mt, M(mt, "ADD", x, y), v.inputs[0])
    TS._l(mt, z, v.inputs[1])
    TS._l(mt, v.outputs[0], n.inputs["Vector"])
    return TS.finish(mt, WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 5.0, 5.0, 0.7), 0.40, 0.75, 0.0, 0.55), n.outputs["Color"], (0.070, 0.050, 0.042)))


def _slab():
    """Paving slabs, each cast a little lighter or darker, worn and stained."""
    mt = _weathered("Paving slabs", (0.335, 0.325, 0.305), 0.86, 0.0, (0.120, 0.112, 0.090), 0.16, 2.3, 0.12, 0.5)
    return mt


# ---------------------------------------------------------------- every outdoor material


def street_materials() -> dict:
    m = {
        "car paint": _paint(), "car glass": _glass("Car glass", rained=True), "car cover": _glass("Lamp cover", (0.95, 0.955, 0.955), 0.020),
        "car black": _matte("Car trim", (0.017, 0.017, 0.018), 0.54, 0.0, 0.12, 30.0, 0.10), "car gloss": R.pbr("Window pillars", (0.008, 0.008, 0.009), 0.14, 0.0, coat_weight=0.5, coat_roughness=0.05),
        "car panel": _weathered("Car lower trim", (0.030, 0.030, 0.032), 0.60, 0.22, (0.110, 0.096, 0.076), 0.12, 9.0, 0.10, 0.25), "car seam": R.pbr("Panel gap", (0.0025, 0.0025, 0.0028), 0.90), "car well": R.pbr("Wheel well", (0.010, 0.010, 0.010), 0.92),
        "car mesh": _matte("Grille mesh", (0.014, 0.014, 0.015), 0.32, 0.0, 0.10, 20.0), "car chrome": _matte("Car chrome", (0.66, 0.67, 0.68), 0.09, 1.0, 0.05, 30.0), "car plate": _weathered("Blank plate", (0.60, 0.60, 0.575), 0.34, 0.0, (0.30, 0.27, 0.22), 0.05, 12.0, 0.22),
        "car radiator": _matte("Radiator", (0.045, 0.046, 0.048), 0.52, 0.6, 0.10, 40.0), "car reflector": _matte("Lamp reflector", (0.80, 0.81, 0.82), 0.07, 1.0, 0.02, 60.0), "car zinc": DL.plated_steel("Plated steel, car", unit=DP.MM),
        "car rubber": _matte("Window rubber", (0.0105, 0.0105, 0.0110), 0.62, 0.0, 0.16, 18.0, 0.12), "car tail": R.pbr("Tail lamp glass", (0.20, 0.006, 0.007), 0.10, 0.0, coat_weight=1.0, coat_roughness=0.03),
        "car lamp house": _matte("Lamp house", (0.020, 0.020, 0.022), 0.30, 0.2, 0.08, 40.0), "car satin": _matte("Lamp shroud", (0.115, 0.118, 0.125), 0.28, 0.9, 0.06, 40.0), "car amber": R.pbr("Turn signal", (0.62, 0.185, 0.012), 0.12, 0.0, coat_weight=1.0, coat_roughness=0.03),
        "car lens": R.pbr("Car headlamp", (0.050, 0.055, 0.064), 0.06), "car strip": R.pbr("Car light strip", (0.30, 0.30, 0.31), 0.30), "car mirror": R.pbr("Mirror glass", (0.80, 0.81, 0.82), 0.015, 1.0),
        "cabin dark": _matte("Cabin plastic", (0.032, 0.032, 0.034), 0.62, 0.0, 0.10, 26.0, 0.25), "cabin cloth": _cloth("Headlining", (0.36, 0.35, 0.33), 40.0), "seat cloth": _cloth("Seat cloth", (0.215, 0.218, 0.225), 34.0),
        "tyre": DL.old_rubber("Car tyre", unit=DP.MM), "alloy": _matte("Alloy wheel", (0.50, 0.51, 0.53), 0.27, 1.0, 0.05, 18.0), "disc steel": _matte("Brake disc", (0.36, 0.35, 0.34), 0.34, 1.0, 0.16, 50.0), "caliper": _matte("Brake caliper", (0.165, 0.160, 0.155), 0.55, 0.5, 0.20, 40.0, 0.4),
        "frame steel": _weathered("Frame steel, primed", (0.104, 0.107, 0.111), 0.52, 0.62, (0.150, 0.126, 0.095), 0.34, 15.0, 0.46, 0.30), "frame black": _matte("Frame parts, black", (0.026, 0.026, 0.028), 0.38, 0.2, 0.12, 14.0), "boot rubber": _matte("Shaft boot rubber", (0.018, 0.018, 0.018), 0.60, 0.0, 0.12, 22.0),
        "blade rubber": DL.old_rubber("Wiper blade rubber", unit=DP.MM), "wiper black": _matte("Wiper arm", (0.062, 0.061, 0.058), 0.46, 0.0, 0.16, 30.0, 0.10), "pad black": _behind_glass(_matte("Sensor housing, on the glass", (0.0115, 0.0115, 0.0125), 0.46, 0.0, 0.10, 90.0), 0.60), "pad window": _pad_window(),
        "rain": _rain(), "asphalt": _road(),
    }
    yard = {
        "grass": _lawn(), "kerb": _weathered("Kerb stone", (0.34, 0.33, 0.31), 0.90, 0.05, (0.110, 0.105, 0.070), 0.20, 14.0, 0.30, 0.5), "slab": _slab(), "sand": _matte("Joint sand", (0.105, 0.098, 0.083), 0.95, 0.0, 0.2, 30.0),
        "render": _render(), "render b": _render("House render, grey", True, (0.50, 0.515, 0.52), 0.18, 1.0), "plinth": _weathered("House plinth", (0.170, 0.165, 0.155), 0.88, 0.16, (0.105, 0.085, 0.060), 0.18, 6.0, 0.35, 0.5), "brick": _brick(),
        "door paint": _weathered("Garage door paint", (0.47, 0.485, 0.49), 0.42, 0.30, (0.200, 0.175, 0.140), 0.05, 3.0, 0.20), "door paint b": _weathered("Garage door paint, dark", (0.060, 0.072, 0.078), 0.42, 0.30, (0.140, 0.125, 0.100), 0.06, 3.0, 0.20),
        "frame white": _weathered("White frames", (0.70, 0.695, 0.67), 0.36, 0.0, (0.260, 0.235, 0.190), 0.05, 6.0, 0.26), "gutter": _weathered("Gutter and pipe", (0.56, 0.555, 0.535), 0.40, 0.35, (0.180, 0.160, 0.125), 0.08, 5.0, 0.38), "stone": _weathered("Sills and step", (0.40, 0.385, 0.355), 0.84, 0.10, (0.125, 0.110, 0.085), 0.18, 8.0, 0.42, 0.4),
        "house glass": _glass("House window", (0.90, 0.925, 0.92), 0.05), "curtain": _cloth("Curtain linen", (0.62, 0.595, 0.54), 30.0), "room": R.pbr("Dark room", (0.040, 0.036, 0.031), 0.95), "rubber black": _matte("Door and pane rubber", (0.014, 0.014, 0.014), 0.72), "roof": _roof(),
        "door dark": _weathered("House door", (0.022, 0.066, 0.048), 0.30, 0.22, (0.105, 0.090, 0.066), 0.10, 5.0, 0.12, coat_weight=0.4, coat_roughness=0.12), "door dark b": _weathered("House door, red", (0.160, 0.026, 0.020), 0.30, 0.22, (0.105, 0.090, 0.066), 0.10, 5.0, 0.12, coat_weight=0.4, coat_roughness=0.12),
        "ironware": _matte("Wrought iron", (0.022, 0.022, 0.024), 0.46, 0.4, 0.14, 30.0, 0.3), "bright metal": _matte("Door furniture", (0.62, 0.60, 0.55), 0.26, 1.0, 0.12, 40.0), "lamp glass": _glass("Wall lamp glass", (0.93, 0.93, 0.90), 0.10),
        "hedge": _leaf(), "tree leaves": _leaf("Tree leaves", 0.80), "hedge heart": R.pbr("Hedge heart", (0.012, 0.018, 0.007), 0.95), "bark": _weathered("Bark", (0.115, 0.090, 0.066), 0.92, 0.0, (0.050, 0.055, 0.034), 0.30, 12.0, 0.40, 0.8),
        "far wall": _matte("Houses further off", (0.46, 0.41, 0.34), 0.90, 0.0, 0.20, 0.8), "far roof": _matte("Roofs further off", (0.10, 0.060, 0.046), 0.85, 0.0, 0.20, 2.0),
    }
    for k, mt in yard.items():
        if k not in ("house glass", "lamp glass", "room", "curtain"):
            _soaked(mt, *dict(roof=(0.52, 0.75, 0.10), kerb=(0.55, 0.60, 0.14), slab=(0.50, 0.70, 0.10)).get(k, (0.66, 0.35, 0.22) if k in ("hedge", "tree leaves", "grass") else (0.72, 0.25, 0.25)))
        _hazed(mt)
    for k, how in (("tyre", (0.55, 0.45, 0.20)), ("car panel", (0.70, 0.45, 0.16)), ("car black", (0.85, 0.35, 0.16)), ("alloy", (0.92, 0.45, 0.08)), ("car plate", (0.92, 0.50, 0.08)), ("car rubber", (0.85, 0.40, 0.16)), ("blade rubber", (0.80, 0.50, 0.12)), ("wiper black", (0.26, 0.35, 0.16))):  # (the wipers' black paint is grey with dust on the dry day, and reads against the dark cabin)
        _soaked(m[k], *how)
    return {**m, **yard}


# ---------------------------------------------------------------- objects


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


LOOSE = ("Hedge", "Trees", "Beyond", *C.RAIN)  # thousands of separate leaves and cards: their faces stay as they were made (turning them outward one island at a time took minutes)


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


def cabin_light(sc):
    """The light that a car's cabin gets from all its panes, a tenth of what is outside: a soft lamp under the roof that no lens sees."""
    data = bpy.data.lights.new("Cabin light", "AREA")
    data.shape, data.size, data.size_y, data.color, data.energy = "RECTANGLE", 0.95, 1.30, (0.93, 0.97, 1.0), 0.0
    o = bpy.data.objects.new("Cabin light", data)
    o.location = np.array(C.AT) + (0.0, 0.42, 1.345)
    for k in ("visible_camera", "visible_glossy", "visible_transmission"):
        setattr(o, k, False)
    sc.collection.objects.link(o)
    return o


CABIN_W = {True: 1.6, False: 3.0}  # watts, on a wet day and in the sun


def build_street(Mt) -> dict:
    """{name: object} of everything outdoors, at the scene's origin until the renderer poses it."""
    out = {}
    for name, ((V, F, slots), part, mats) in C.parts().items():
        ms = [Mt[m] for m in mats]
        out[name] = _loose(name, V, F, ms, part, slots) if name in LOOSE else TS.obj(name, V, F, ms, part, slots, sharp=26.0)
        if (N := C.normals(name)) is not None:
            _own_normals(out[name], N)
        if name in C.RAIN:
            across, along, own = C.rain_uv(name)
            for k, v in (("across", across), ("along", along), ("own", own * C.LAYERS[name][5])):
                out[name].data.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", np.asarray(v, np.float32))
            for k in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_volume_scatter"):
                setattr(out[name], k, False)
    return out


# ================================================================ the cutaway

UNIT = MK.G.K  # metres a part's millimetre takes on the bench
AMBER, EDGE, ORANGE, RED, PANE = (1.0, 0.40, 0.012), (1.0, 0.50, 0.060), (1.0, 0.205, 0.008), (1.0, 0.030, 0.014), (0.34, 0.80, 1.0)  # the lamp's light, its angles, the sun's photons, a fault, the chip's windows in time


def _bare(name):
    """A material with nothing in it but what light a mark gives: (material, its nodes' maker, its three numbers, the object's four)."""
    mt = R.pbr(name, (0.0, 0.0, 0.0), 0.6)
    a = [TS.attribute(mt, k) for k in ("share", "across", "mm")]
    return mt, a, _said(mt)


VEIL = (0.66, 0.40, 0.16)  # what a strong light leaves of the picture behind it: its amber would pale on a light face otherwise


def _alight(mt, colour, strength, veil=None):
    """The mark adds its own light to the picture behind it, and with `veil` (0..1, a node's output) takes some of that picture's blue and green away:
    nothing of it is solid, and it throws no light on anything (see build_bench)."""
    nt = mt.node_tree
    out, _ = _ends_in(mt)
    add, glow, through = (nt.nodes.new(k) for k in ("ShaderNodeAddShader", "ShaderNodeEmission", "ShaderNodeBsdfTransparent"))
    if veil is not None:
        nt.links.new(WW._mix(mt, M(mt, "MINIMUM", 1.0, veil), (1.0, 1.0, 1.0), VEIL), through.inputs["Color"])
    if isinstance(colour, tuple):
        glow.inputs["Color"].default_value = (*colour, 1)
    else:
        nt.links.new(colour, glow.inputs["Color"])
    nt.links.new(strength, glow.inputs["Strength"])
    nt.links.new(glow.outputs[0], add.inputs[0])
    nt.links.new(through.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs["Surface"])
    return mt


def _bell(mt, v, wide):
    """1 in the middle, soft to 0 at `wide`."""
    return WW._ramp(mt, M(mt, "ABSOLUTE", v), wide, 0.0)


def _beam(name, colour=AMBER, core=2.7, halo=0.62, thin=0.20, soft_end=0.0, lead=0.025, blunt=0.0):
    """A band of light: a bright thread in a soft body, small arrowheads of more light running along it. Object's red: how far it has come (share),
    green: how bright, blue: where the arrowheads are (0..1 of their spacing). lead: the share over which its head comes up to full light; soft_end:
    from there on it fades out to its end (0: it runs on at full light); blunt: the share by which the thread ends before the body does (an end that is
    round and soft, no needle)."""
    mt, (share, across, mm), (r, g, b, _) = _bare(name)
    far = M(mt, "ABSOLUTE", across)
    thread, body = _bell(mt, across, thin), M(mt, "SUBTRACT", 1.0, mul(mt, far, far))
    run = M(mt, "FRACT", M(mt, "SUBTRACT", mul(mt, M(mt, "ADD", mm, mul(mt, far, 0.85)), 1 / 2.6), b))
    head = WW._ramp(mt, M(mt, "ABSOLUTE", M(mt, "SUBTRACT", run, 0.5)), 0.24, 0.10)
    if blunt:
        thread = mul(mt, thread, WW._ramp(mt, M(mt, "SUBTRACT", share, r), -blunt, -blunt - lead), WW._ramp(mt, share, 1.0 - 2 * blunt, max(soft_end - 2 * blunt, 0.0)))
    lit = M(mt, "ADD", mul(mt, thread, core, M(mt, "ADD", 0.72, mul(mt, head, 0.55))), mul(mt, body, halo, M(mt, "ADD", 0.62, mul(mt, head, 0.95))))
    there = WW._ramp(mt, M(mt, "SUBTRACT", share, r), 0.0, -lead)
    if soft_end:
        there = mul(mt, there, WW._ramp(mt, share, 1.0, soft_end))
    light = mul(mt, lit, there, g)
    return _alight(mt, colour, light, mul(mt, light, 0.85))


def _blob(name, colour, strength, tight=0.0):
    """Light that lands: brightest in its middle. Object's green: how bright."""
    mt, (_, across, _), (_, g, _, _) = _bare(name)
    k = WW._ramp(mt, across, 1.0, 0.0)
    k = mul(mt, k, k)
    if tight:
        k = M(mt, "ADD", mul(mt, k, 0.45), mul(mt, WW._ramp(mt, across, tight, 0.0), 0.9))
    return _alight(mt, colour, mul(mt, k, strength, g))


def _drawn(name, colour, strength):
    """A drawn line: red: how much of it, green: how bright."""
    mt, (share, across, _), (r, g, _, _) = _bare(name)
    return _alight(mt, colour, mul(mt, WW._ramp(mt, M(mt, "ABSOLUTE", across), 1.0, 0.45), M(mt, "LESS_THAN", share, r), g, strength))


def _plain_light(name, colour, strength, veil=0.0):
    mt, _, (_, g, _, _) = _bare(name)
    return _alight(mt, colour, mul(mt, g, strength), mul(mt, g, veil) if veil else None)


def _astray():
    """Light thrown about: fades along its way. Red: how far, green: how bright."""
    mt, (share, across, _), (r, g, _, _) = _bare("Mark: light astray")
    fade = WW._ramp(mt, share, 1.0, 0.0)
    return _alight(mt, AMBER, mul(mt, fade, fade, _bell(mt, across, 1.0), WW._ramp(mt, M(mt, "SUBTRACT", share, r), 0.0, -0.15), g, 2.2))


def _photon():
    """The sun's photons: soft round dots. Red: how far down their way they have come, green: how bright, blue: how long the way is (mm in the picture's frame, by share)."""
    mt, (u, v, own), (r, g, _, _) = _bare("Mark: sun photon")
    d = M(mt, "SQRT", M(mt, "ADD", mul(mt, u, u), mul(mt, v, v)))
    k = WW._ramp(mt, d, 1.0, 0.10)
    here = TS.attribute(mt, "way")
    light = mul(mt, k, M(mt, "LESS_THAN", here, r), M(mt, "ADD", 0.7, mul(mt, own, 0.6)), g)
    return _alight(mt, ORANGE, mul(mt, light, 1.9), mul(mt, light, 0.9))


def _shaft():
    """The sun's light as one body, softest at its edges. Red: how far, green: how bright."""
    mt, (share, across, mm), (r, g, _, _) = _bare("Mark: sun shaft")
    far = M(mt, "ABSOLUTE", across)
    return _alight(mt, ORANGE, mul(mt, WW._ramp(mt, far, 1.0, 0.15), WW._ramp(mt, M(mt, "SUBTRACT", share, r), 0.0, -0.06), WW._ramp(mt, mm, 2.0, 22.0), g, 0.85))


def _gap():
    """The red of a fault in the air gap: brightest where the light meets it. Green: how bright."""
    mt, (_, across, mm), (_, g, _, _) = _bare("Mark: fault, air gap")
    near = WW._ramp(mt, M(mt, "ABSOLUTE", M(mt, "SUBTRACT", mm, float(MK.G.UNDER[0]))), 15.0, 1.0, 0.16, 1.0)
    return _alight(mt, RED, mul(mt, near, M(mt, "SUBTRACT", 1.0, mul(mt, across, across, 0.35)), g, 2.3))


def _bead(name, colour, strength):
    """A bead of the counter: glass over a dark seat until its number is called (red: how many are lit)."""
    mt = R.pbr(name, tuple(0.10 * v + 0.012 for v in colour), 0.16, 0.0, coat_weight=1.0, coat_roughness=0.04)
    at = TS.attribute(mt, "share")
    lit = WW._ramp(mt, M(mt, "SUBTRACT", at, _said(mt)[0]), 0.0, -0.8)
    face = WW._ramp(mt, TS._n(mt, "ShaderNodeLayerWeight", Blend=0.5).outputs["Facing"], 0.0, 0.9, 1.0, 0.45)
    return TS.shine(mt, colour, mul(mt, lit, face, strength))


def _trace():
    """The chart's line: a bright thread with a little bloom, brightest at the pen (its right end). Green: how bright."""
    mt, (share, across, _), (_, g, _, _) = _bare("Mark: chart line")
    far = M(mt, "ABSOLUTE", across)
    k = M(mt, "ADD", mul(mt, WW._ramp(mt, far, 0.46, 0.20), 2.3), mul(mt, WW._ramp(mt, far, 1.0, 0.1), 0.30))
    return _alight(mt, AMBER, mul(mt, k, WW._ramp(mt, share, 0.0, 0.55, 0.42, 1.0), g))


def _sheet():
    """What lies under the sun's level on the chart. Green: how bright."""
    mt, (_, across, _), (_, g, _, _) = _bare("Mark: chart wash")
    return _alight(mt, ORANGE, mul(mt, WW._ramp(mt, across, -1.0, 1.0, 0.16, 0.62), g))


def _clear_solid(name, tint, ior, rough=0.0, milk=0.0, milk_tone=(0.8, 0.85, 0.88), shadow=0.86):
    """Something one looks through: bends what is behind it, lets a shadow ray straight on (a little dimmed), and with `milk` is not quite clear."""
    mt = R.pbr(name, tint, rough, 0.0, transmission_weight=1.0, ior=ior)
    nt = mt.node_tree
    out, skin = _ends_in(mt)
    if milk:
        cloth, over = TS._n(mt, "ShaderNodeBsdfDiffuse"), nt.nodes.new("ShaderNodeMixShader")
        cloth.inputs[0].default_value, over.inputs[0].default_value = (*milk_tone, 1), milk
        nt.links.new(skin, over.inputs[1])
        nt.links.new(cloth.outputs[0], over.inputs[2])
        skin = over.outputs[0]
    pick, ray, straight = nt.nodes.new("ShaderNodeMixShader"), TS._n(mt, "ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent")
    straight.inputs[0].default_value = (*(shadow * v for v in tint), 1)
    for a, b in ((ray.outputs["Is Shadow Ray"], pick.inputs[0]), (skin, pick.inputs[1]), (straight.outputs[0], pick.inputs[2]), (pick.outputs[0], out.inputs["Surface"])):
        nt.links.new(a, b)
    return mt


def _ground_face(name, tone, solid, rough=0.55, grain=1.0, sheen=0.30):
    """A sawn and ground face of something clear: no metal, pale and matt, fine strokes one way, a soft cloud of its own colour; `solid` of it hides
    what is behind, the rest lets the body's depth through."""
    mt = R.pbr(name, tone, rough, 0.0, specular_ior_level=sheen)
    co = WW._co(mt)
    strokes = TS.stretched(mt, co, (9.0 / UNIT * 0.01, 1.0 / UNIT * 0.01, 260.0 / UNIT * 0.01), 3.0)
    cloud = WW._noise(mt, co, 9.0, 4.0, 0.6)
    col = WW._mix(mt, WW._ramp(mt, strokes, 0.30, 0.70), tuple(0.86 * v for v in tone), tuple(1.12 * v for v in tone))
    col = WW._mix(mt, WW._ramp(mt, cloud, 0.30, 0.72, 0.0, 0.34), col, tuple(0.74 * v for v in tone))
    TS.finish(mt, col, WW._ramp(mt, cloud, 0.3, 0.7, rough - 0.08, rough + 0.10), None, WW._bump(mt, strokes, 0.10 * grain, 0.0006))
    return _clear(mt, solid) if solid < 1.0 else mt


def _air():
    """A bubble in the gel, as it looks in there: a dark rim (light does not get through it there), a pale middle, a small bright reflection."""
    mt = R.pbr("Air bubble", (0.5, 0.5, 0.5), 0.05, 0.0, coat_weight=1.0, coat_roughness=0.02)
    facing = TS._n(mt, "ShaderNodeLayerWeight", Blend=0.5).outputs["Facing"]
    rim = WW._ramp(mt, facing, 0.16, 0.46)
    TS._l(mt, WW._mix(mt, rim, (0.62, 0.68, 0.72), (0.012, 0.016, 0.020)), R.bsdf(mt).inputs["Base Color"])
    return _clear(mt, WW._mixf(mt, rim, 0.34, 0.94))


def _sweep(mt, first=-24.4, last=24.4):
    """The housing's near half: gone from the left up to an edge that runs across with the object's red."""
    x = WW._sep(mt, WW._co(mt))[0]
    return _clear(mt, M(mt, "GREATER_THAN", x, M(mt, "ADD", first * UNIT, mul(mt, _said(mt)[0], (last - first) * UNIT))))


def _lacquer():
    """The board's dark green lacquer with the copper it covers: tracks along x with turns, a shade lighter where there is metal below."""
    mt = R.pbr("Circuit lacquer", (0.008, 0.052, 0.030), 0.28, 0.0, coat_weight=0.5, coat_roughness=0.10)
    co = WW._co(mt)
    x, y = WW._sep(mt, co)[:2]
    lane = M(mt, "FRACT", mul(mt, M(mt, "ADD", y, mul(mt, M(mt, "SUBTRACT", WW._ramp(mt, M(mt, "FRACT", mul(mt, x, 1 / (9.0 * UNIT))), 0.47, 0.53), 0.5), 0.9 * UNIT)), 1 / (1.15 * UNIT)))
    track = WW._ramp(mt, M(mt, "ABSOLUTE", M(mt, "SUBTRACT", lane, 0.5)), 0.24, 0.19)
    some = WW._ramp(mt, WW._noise(mt, co, 2.2 / UNIT * 0.1, 2.0), 0.44, 0.50)
    col = WW._mix(mt, mul(mt, track, some), (0.007, 0.046, 0.027), (0.018, 0.105, 0.052))
    return TS.finish(mt, col, None, None, WW._bump(mt, mul(mt, track, some), 0.25, 0.0005))


def bench_materials() -> dict:
    """What the cutaway is made of. Metals and rubber are the detail package's (they keep their own wear); what is clear has the index it has."""
    turned = lambda name, tone, **kw: DL.turned_steel(name, axis="z", unit=UNIT, tone=tone, **kw)  # noqa: E731
    plated = lambda name, tone, **kw: DL.plated_steel(name, unit=UNIT, tone=tone, **kw)  # noqa: E731
    near = {"housing sweep": ((0.0125, 0.0125, 0.0135), 0.44), "housing cut sweep": ((0.050, 0.050, 0.054), 0.66)}
    return {
        "glass clear": _clear_solid("Windscreen glass", (0.955, 0.985, 0.972), MK.G.N_GLASS), "glass cut": _ground_face("Windscreen glass, sawn", (0.082, 0.150, 0.136), 0.90),
        "gel": _clear_solid("Clear silicone gel", (0.985, 0.985, 0.975), MK.G.N_GEL, 0.05, 0.05), "gel cut": _ground_face("Clear silicone gel, cut", (0.190, 0.220, 0.240), 0.78, 0.62, 0.4, 0.14),
        "lens clear": _clear_solid("Clear polycarbonate", (0.975, 0.98, 0.985), MK.G.N_LENS, 0.02), "lens cut": _ground_face("Clear polycarbonate, sawn", (0.070, 0.082, 0.104), 0.80, 0.50),
        "resin": _clear_solid("Lamp resin", (0.97, 0.965, 0.95), 1.52, 0.01), "resin cut": _ground_face("Lamp resin, sawn", (0.20, 0.195, 0.185), 0.52, 0.45, 0.5),
        "bright steel": plated("Lead frame", (0.66, 0.65, 0.62)), "crystal": _matte("Crystal", (0.115, 0.085, 0.100), 0.20, 0.4, 0.06, 60.0), "gold": DL.aged_brass("Gold plate", axis="z", unit=UNIT, tone=(0.86, 0.62, 0.26), green=0.0, film=0.10), "solder": plated("Solder", (0.66, 0.665, 0.67)),
        "can steel": turned("Detector can", (0.56, 0.56, 0.565)), "can cut": DL.sawn_steel("Detector can, sawn", across="x", unit=UNIT), "window": _clear_solid("Detector window", (0.90, 0.93, 0.96), 1.5), "silicon": R.pbr("Silicon", (0.016, 0.022, 0.048), 0.10, 0.25, coat_weight=1.0, coat_roughness=0.04), "silicon rim": _matte("Die paste", (0.62, 0.60, 0.56), 0.40, 0.8, 0.10, 60.0),
        "housing": _matte("Sensor housing", (0.0125, 0.0125, 0.0135), 0.44, 0.0, 0.10, 14.0, 0.30), "housing cut": _ground_face("Sensor housing, sawn", (0.050, 0.050, 0.054), 1.0, 0.66), **{k: _sweep(_matte(k.capitalize(), tone, rough, 0.0, 0.10, 14.0)) for k, (tone, rough) in near.items()},
        "lacquer": _lacquer(), "board cut": _ground_face("Circuit board, sawn", (0.215, 0.225, 0.130), 1.0, 0.70), "package": _matte("Chip package", (0.016, 0.016, 0.018), 0.46, 0.0, 0.10, 40.0, 0.25), "ceramic": _matte("Ceramic parts", (0.42, 0.34, 0.25), 0.50, 0.0, 0.08, 40.0),
        "zinc": plated("Zinc, small screws", (0.50, 0.505, 0.51)), "spring steel": DL.tempered_steel("Spring steel", axis="y", field="along", span=(0.0, 40.0), peak=0.16, unit=UNIT, tone=(0.52, 0.52, 0.525)), "tape": _matte("Bonding tape", (0.055, 0.055, 0.058), 0.80, 0.0, 0.10, 30.0),
        "stand paint": _matte("Stand, painted", (0.040, 0.044, 0.050), 0.42, 0.0, 0.12, 6.0, 0.15), "stand rubber": DL.old_rubber("Stand rubber", unit=UNIT), "post steel": turned("Post steel", (0.42, 0.42, 0.425)), "bench top": _matte("Bench top", (0.060, 0.066, 0.074), 0.42, 0.0, 0.16, 2.2, 0.10), "backdrop": _matte("Backdrop", (0.085, 0.100, 0.118), 0.90, 0.0, 0.08, 0.7),
        
        "water": _clear_solid("Water", (0.93, 0.975, 0.995), MK.G.N_WATER), "water cut": _clear(R.pbr("Water, cut", (0.070, 0.205, 0.300), 0.05, 0.0, coat_weight=1.0, coat_roughness=0.02), 0.46), "air": _air(),
        "dial case": _matte("Chart case", (0.030, 0.032, 0.035), 0.38, 0.2, 0.10, 10.0), "dial rim": plated("Chart rim", (0.40, 0.405, 0.41)), "dial black": _matte("Chart black", (0.0055, 0.0055, 0.0065), 0.34, 0.0, 0.04), "dial rule": _matte("Chart rule", (0.070, 0.074, 0.080), 0.60, 0.0, 0.02),
        "enamel": _matte("White enamel", (0.74, 0.74, 0.71), 0.26, 0.0, 0.03, 10.0, coat_weight=0.6, coat_roughness=0.06), "sign black": _matte("Sign black", (0.012, 0.012, 0.013), 0.40, 0.0, 0.03), "sign red": _matte("Sign red", (0.60, 0.016, 0.012), 0.34, 0.0, 0.04), "mark pale": _matte("Drawn line", (0.80, 0.80, 0.77), 0.70, 0.0, 0.02),
        "glow beam": _beam("Mark: lamp light"), "glow leak": _beam("Mark: leaking light", halo=0.85, soft_end=0.55, lead=0.15, blunt=0.05), "glow ray": _beam("Mark: one ray", core=2.3, halo=0.0, thin=1.0, soft_end=0.66), "glow pulse": _pulse(), "glow spot": _blob("Mark: where it lands", AMBER, 3.2, 0.45), "glow arc": _drawn("Mark: 45 degrees", EDGE, 2.2),
        "glow sector": _plain_light("Mark: ways out", AMBER, 0.30, 0.55), "glow slice": _plain_light("Mark: 45 degrees, its slice", AMBER, 0.13, 0.30), "glow edge": _plain_light("Mark: ways out, edge", EDGE, 2.1), "glow astray": _astray(), "glow gap": _gap(), "glow fault": _blob("Mark: fault", RED, 1.9), "glow photon": _photon(), "glow shaft": _shaft(),
        "glow trace": _trace(), "glow wash": _sheet(), "glow window": _plain_light("Mark: listening window", PANE, 1.7), "glow window pane": _plain_light("Mark: listening window, pane", PANE, 0.13), "glow sun bead": _bead("Mark: sun bead", ORANGE, 1.5), "glow lamp bead": _bead("Mark: lamp bead", (1.0, 0.50, 0.03), 2.2),
    }


def _pulse():
    """A short piece of light on its way: bright in the middle, tapering to both ends. Green: how bright."""
    mt, (share, across, _), (_, g, _, _) = _bare("Mark: lamp pulse")
    k = mul(mt, _bell(mt, share, 1.0), M(mt, "ADD", mul(mt, _bell(mt, across, 0.30), 2.8), mul(mt, M(mt, "SUBTRACT", 1.0, mul(mt, across, across)), 1.1)))
    return _alight(mt, AMBER, mul(mt, k, g), mul(mt, k, g, 0.6))


def build_bench(Mt) -> dict:
    """{name: object} of the cutaway, at the scene's origin until the renderer poses it. The marks are seen by the lens only, and light nothing."""
    out = {}
    for name, ((V, F, slots), part, mats) in MK.parts().items():
        o = TS.obj(name, np.asarray(V, float) * UNIT, F, [Mt[m] for m in mats], part, slots)
        for k, v in (MK.said(name) or {}).items():
            o.data.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", np.asarray(v, np.float32))
        if name == "Photons":
            o.data.attributes.new("way", "FLOAT", "POINT")
        if part == "graphic":
            for k in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"):
                setattr(o, k, False)
        out[name] = o
    for mt in bpy.data.materials:
        if mt.name.startswith("Mark: "):
            mt.cycles.emission_sampling = "NONE"
    return out


# (place, what it looks at, size across and up, colour, watts) in the cutaway's millimetres
LAMPS = {
    "Softbox": ((-70.0, -95.0, 120.0), (0.0, 10.0, -8.0), (120.0, 80.0), (1.0, 0.97, 0.93), 46.0),
    "Strip": ((60.0, 120.0, 62.0), (0.0, 20.0, 0.0), (150.0, 16.0), (0.86, 0.93, 1.0), 34.0),
    "Low fill": ((40.0, -120.0, -40.0), (4.0, 0.0, -14.0), (70.0, 60.0), (0.90, 0.95, 1.0), 9.0),
    "Wall wash": ((0.0, 150.0, -60.0), (0.0, 300.0, 40.0), (200.0, 40.0), (0.80, 0.90, 1.0), 9.0),
}


def bench_lamps(sc, objs=None) -> dict:
    """The dark studio's lamps, none of them seen by the lens: a softbox over its left shoulder, a strip behind that draws the glass's and the drops'
    edges, a low fill for what stands in the housing, a wash on the backdrop; and the strip that runs across in the names' shots. That one is for the
    housing, the pins and the stand: in the slab's flat top it would be a white box, so the clear parts do not take its light."""
    from mathutils import Vector

    out = {}
    for name, (at, to, (w, h), tone, watts) in {**LAMPS, "Runner": ((0.0, 60.0, 46.0), (0.0, 20.0, 0.0), (10.0, 90.0), (1.0, 0.96, 0.90), 0.0)}.items():
        data = bpy.data.lights.new(name, "AREA")
        data.shape, data.size, data.size_y, data.color, data.energy = "RECTANGLE", w * UNIT, h * UNIT, tone, watts
        o = bpy.data.objects.new(name, data)
        o.location = np.array(at) * UNIT
        o.rotation_mode = "QUATERNION"
        o.rotation_quaternion = Vector(np.subtract(to, at)).to_track_quat("-Z", "Y")
        o.visible_camera = False
        o.visible_transmission = name in ("Strip", "Runner")  # (the softbox lights the clear parts and lies on their faces; its picture turned over inside the slab is only a white patch)
        sc.collection.objects.link(o)
        out[name] = o
    spared = bpy.data.collections.new("Clear parts")
    for n in CLEARS if objs else ():
        spared.objects.link(objs[n])
    for member in spared.collection_objects:
        member.light_linking.link_state = "EXCLUDE"
    out["Runner"].light_linking.receiver_collection = spared
    return out


RUNNER_W = 26.0


def set_lamps(lamps, cabin, st) -> None:
    """The studio's lamps burn on the bench, the cabin's in the street; the runner goes from left to right as the state says."""
    bench = st["set"] == "bench"
    for name, o in lamps.items():
        o.hide_render = not bench or (name == "Runner" and st["glint"] <= 0.0)
    if bench and st["glint"] > 0.0:
        from mathutils import Vector

        x = -95.0 + 190.0 * st["glint"]
        o = lamps["Runner"]
        o.location = np.array((x, 52.0, 44.0)) * UNIT
        o.rotation_quaternion = Vector((-0.45 * x, -30.0, -44.0)).to_track_quat("-Z", "Y")
        o.data.energy = RUNNER_W * math.sin(math.pi * st["glint"]) ** 0.5
    cabin.hide_render = bench
    cabin.data.energy = CABIN_W[st["wet_day"]]


def reshape(objs, st, sim) -> tuple:
    """The meshes whose shape follows the state (rain_sensor_sim.SHAPES). Each is made again only when its own numbers have changed; returns those."""
    out = []
    for name in st["parts"]:
        if name not in sim.SHAPES and name not in C.SHAPES:  # (the bench's, and the street's: the rain and the blades)
            continue
        o = objs[name]
        said = sim.shape_key(st, name)
        if o.get("shape") == said:
            continue
        o.data.vertices.foreach_set("co", sim.points_of(st, name).astype(np.float32).reshape(-1))
        if name == "Photons":
            o.data.attributes["way"].data.foreach_set("value", np.repeat(MK.photon_places(st["sun_phase"]), 4).astype(np.float32))
        o.data.update()
        o["shape"] = said
        out.append(name)
    return tuple(out)


def say(objs, st, sim) -> None:
    """Every shown object's colour, what its material reads: a mark's reach, strength and phase; how far the near half has gone; beads lit."""
    for name in st["parts"]:
        if name in C.parts():
            continue
        objs[name].color = sim.colour(st, name)


CLEARS = ("Glass", "Pad", "Lenses", "Drop 1", "Drop 2", "Drop 3", "Shown drop", "Bubble", "Bubbles")


def seen_through(st) -> set:
    """What one looks through in this state: the car's panes, whatever of the cutaway is clear, the housing's near half once it has gone."""
    return {n for n in (*CLEARS, "Car glass") if n in st["parts"]} | gone(st)


def gone(st) -> set:
    """What has no body left in this state."""
    return {"Near case"} & set(st["parts"]) if st["sweep"] > 0.5 else set()


def emitters() -> list[str]:
    """The names of materials that shine by themselves."""
    out = []
    for mt in bpy.data.materials:
        for n in mt.node_tree.nodes if mt.use_nodes else ():
            s = n.inputs.get("Emission Strength")
            if n.type == "EMISSION" or (n.type == "BSDF_PRINCIPLED" and s is not None and (s.is_linked or s.default_value > 0)):
                out.append(mt.name)
    return sorted(set(out))


ALLOWED_LIGHT = ("Mark: lamp light", "Mark: leaking light", "Mark: one ray", "Mark: lamp pulse", "Mark: where it lands", "Mark: 45 degrees", "Mark: 45 degrees, its slice", "Mark: ways out", "Mark: ways out, edge", "Mark: light astray", "Mark: fault, air gap", "Mark: fault", "Mark: sun photon", "Mark: sun shaft", "Mark: chart line", "Mark: chart wash",
                 "Mark: listening window", "Mark: listening window, pane", "Mark: sun bead", "Mark: lamp bead")  # the lamp's amber light and its angles, the sun's orange photons, a fault's red, the chip's windows: nothing else shines
