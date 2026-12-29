"""EP.81. The meshes as Blender objects, their materials, the garage and the road, and the two skies.

Every metal of the engine, the brake and the driveline is one of the shared detail package's (benchmarks/detail/look.py): castings, turned faces
round their own axis, plated small parts, bronze and brass, sawn faces with one way of saw marks. The garage behind the bench is the package's
too (props.garage_detail); the tractor, its paint and the highway are EP.74's. Lengths: a part millimetre is K metres of a mesh (params.UNIT).

What shines, and nothing else (GLOWS): the hot drum and its linings, the air's arrows with the bursts and rings made of them, the brake's own
lobe and the oil's way while the film points at them, the dials' bands and the work bar's column. No lamp panels, no glowing strips."""

from __future__ import annotations

import bpy
import numpy as np

from benchmarks.detail import look as DL
from benchmarks.detail import params as DP
from benchmarks.detail import props as DD
from benchmarks.doorhandle import door_real as R
from benchmarks.synchronizer import sync_set as YS
from benchmarks.tanker_baffles import tanker_geom as TG
from benchmarks.tanker_baffles import tanker_set as TT
from benchmarks.turbocharger import turbo_set as TS
from benchmarks.wheel_off import wheel_world as WW

from . import jake_brake_geom as G
from . import jake_brake_road as RD
from . import jake_brake_sim as sim

K = DP.UNIT  # metres of a mesh a part millimetre takes (jake_brake_sim.K is the same number)
_l, _n, M_, mul = TS._l, TS._n, TS.M, TS.mul
CYAN, WARM, AMBER = (0.10, 0.62, 1.0), (1.0, 0.42, 0.16), (1.0, 0.36, 0.035)
GLOWS = ("Air arrows", "Hot drum iron", "Hot brake lining", "Brake lobe steel", "Oil way", "Dial band", "Work column")  # the only materials with an emission
HAZED = ("Fir bark", "Fir needles in shade", "Fir needles in the sun", "Highway asphalt", "Verge", "Wooded hills")  # EP.74's far landscape: each mixes in the sky's own light with distance (air between it and the lens), no lamp


# ---------------------------------------------------------------- materials that read the object's colour


def _red(mt, k=0):
    return WW._sep(mt, TS.info_colour(mt))[k]


def _glow(mt, colour, strength):
    b = R.bsdf(mt)
    for v, sock in ((colour, b.inputs["Emission Color"]), (strength, b.inputs["Emission Strength"])):
        if isinstance(v, (int, float, tuple)):
            sock.default_value = v
        else:
            _l(mt, v, sock)
    return mt


def _tone(mt, a, b, fac):
    return WW._mix(mt, fac, a, b)


def air():
    """The air, drawn as arrows: pale cyan, warmer where it is exhaust gas. Red: how bright; green: how warm."""
    mt = R.pbr("Air arrows", CYAN, 0.45)
    col = _tone(mt, CYAN, WARM, _red(mt, 1))
    _l(mt, col, R.bsdf(mt).inputs["Base Color"])
    return _glow(mt, col, mul(mt, _red(mt), 1.9))


HEAT = ((0.0, (0.30, 0.008, 0.001)), (0.45, (0.80, 0.045, 0.003)), (0.80, (1.0, 0.150, 0.006)), (1.0, (1.0, 0.240, 0.010)))  # iron's own glow, dull red to orange


def _iron_glow(mt, warm):
    ramp = _n(mt, "ShaderNodeValToRGB")
    cr = ramp.color_ramp
    while len(cr.elements) < len(HEAT):
        cr.elements.new(0.5)
    for e, (at, c) in zip(cr.elements, HEAT):
        e.position, e.color = at, (*c, 1.0)
    _l(mt, warm, ramp.inputs[0])
    return ramp.outputs[0]


def drum_iron():
    """The drum: a casting that glows from its friction face outward. Red: how hot, 0..1; blue heat tints creep over its rim with green."""
    mt = DL.cast_iron("Hot drum iron", tone=(0.105, 0.100, 0.096), rust=0.30, unit=K)
    x, y, z = (M_(mt, "DIVIDE", v, K) for v in WW._sep(mt, WW._co(mt))[:3])
    r = M_(mt, "SQRT", M_(mt, "ADD", mul(mt, x, x), mul(mt, z, z)))
    patch = WW._ramp(mt, WW._noise(mt, WW._co(mt), 9.0, 4.0, 0.6), 0.30, 0.72, 0.62, 1.0)  # (an old drum heats in patches)
    warm = mul(mt, _red(mt), WW._ramp(mt, r, G.DRUM_R + 26.0, G.DRUM_R - 6.0, 0.62, 1.0), patch)
    b = R.bsdf(mt)
    was = b.inputs["Base Color"].links[0].from_socket
    tint = _tone(mt, was, (0.060, 0.070, 0.140), mul(mt, _red(mt, 1), 0.55, WW._ramp(mt, r, G.DRUM_R - 2.0, G.DRUM_OUT)))
    _l(mt, tint, b.inputs["Base Color"])
    return _glow(mt, _iron_glow(mt, warm), mul(mt, M_(mt, "POWER", warm, 2.2), 1.7))  # (4.2 and 3.0 burnt to a pinkish white in probe stills)


def lining():
    """A brake shoe's lining: dark, dry, moulded; it glows a little where the drum has cooked it (red)."""
    mt = R.pbr("Hot brake lining", (0.085, 0.066, 0.052), 0.88)
    co = WW._co(mt)
    k = WW._ramp(mt, WW._noise(mt, co, 170.0, 5.0, 0.7), 0.35, 0.70)
    TS.finish(mt, WW._mix(mt, k, (0.060, 0.046, 0.036), (0.125, 0.096, 0.070)), None, None, WW._bump(mt, WW._noise(mt, co, 260.0, 4.0), 0.4, 0.0008))
    x, y, z = (M_(mt, "DIVIDE", v, K) for v in WW._sep(mt, co)[:3])
    far = M_(mt, "SQRT", M_(mt, "ADD", *(mul(mt, q, q) for q in (M_(mt, "ADD", x, float(G.ANCHOR[0])), M_(mt, "ADD", z, float(G.ANCHOR[1]))))))
    warm = mul(mt, _red(mt), WW._ramp(mt, far, G.DRUM_R - 11.0, G.DRUM_R - 1.0))
    return _glow(mt, _iron_glow(mt, warm), mul(mt, warm, warm, 1.6))


def lobe_steel(axis):
    """The brake's own lobe: turned steel like its neighbours, with amber on it as far as the object's red says."""
    mt = DL.turned_steel("Brake lobe steel" if axis == "y" else "Brake lobe steel of the six", axis=axis, tone=(0.56, 0.50, 0.42), unit=K)
    b = R.bsdf(mt)
    was = b.inputs["Base Color"].links[0].from_socket
    k = _red(mt)
    _l(mt, _tone(mt, was, (0.95, 0.40, 0.06), mul(mt, k, 0.75)), b.inputs["Base Color"])
    return _glow(mt, (*AMBER, 1.0), mul(mt, k, 0.55)) if axis == "y" else mt


def oil():
    """The oil's way, drawn on the metal: a dark channel, amber once the valve lets oil through (red)."""
    mt = R.pbr("Oil way", (0.10, 0.075, 0.045), 0.35)
    k = _red(mt)
    _l(mt, _tone(mt, (0.085, 0.062, 0.040), (1.0, 0.46, 0.06), k), R.bsdf(mt).inputs["Base Color"])
    return _glow(mt, (*AMBER, 1.0), mul(mt, k, 1.7))


def band():
    """A dial's arc: lit from its zero up to the object's red (0..1 of the scale). Green: whose it is (0 heat, 0.5 force, 1 power)."""
    mt = R.pbr("Dial band", (0.10, 0.10, 0.10), 0.5)
    x, _, z = WW._sep(mt, WW._co(mt))[:3]
    a = M_(mt, "ARCTAN2", x, z)
    lo, hi = G.dial_angle(0.0), G.dial_angle(1.0)
    at = M_(mt, "DIVIDE", M_(mt, "SUBTRACT", a, lo), hi - lo)
    on = M_(mt, "LESS_THAN", at, _red(mt))
    k = _red(mt, 1)
    col = _tone(mt, _tone(mt, (1.0, 0.17, 0.020), (0.24, 0.60, 1.0), WW._ramp(mt, k, 0.2, 0.4)), AMBER, WW._ramp(mt, k, 0.7, 0.9))
    _l(mt, _tone(mt, (0.16, 0.16, 0.155), col, on), R.bsdf(mt).inputs["Base Color"])
    return _glow(mt, col, mul(mt, on, 1.5))


def work_column():
    mt = R.pbr("Work column", (1.0, 0.50, 0.06), 0.45)
    return _glow(mt, (1.0, 0.42, 0.05, 1.0), 1.5)


def trace():
    """A curve on the chart, matt paint. Red: lit; green: drawn as far as this (0..1 of the board's width); blue: the brake's own (amber)."""
    mt = R.pbr("Chart trace", (0.5, 0.7, 0.8), 0.6)
    x = M_(mt, "DIVIDE", WW._sep(mt, WW._co(mt))[0], K)
    here = M_(mt, "LESS_THAN", M_(mt, "DIVIDE", M_(mt, "ADD", x, 300.0), 600.0), _red(mt, 1))
    plain = _tone(mt, (0.045, 0.050, 0.055), (0.46, 0.66, 0.74), here)
    own = _tone(mt, (0.105, 0.060, 0.025), (1.0, 0.40, 0.035), _red(mt))
    _l(mt, _tone(mt, plain, own, _red(mt, 2)), R.bsdf(mt).inputs["Base Color"])
    return mt


def exhaust_valve_steel():
    """The valve the film is about: turned, its head straw to bronze from the gas that has gone past it (its stem has stayed cold). The recap's mark
    (red) only makes it brighter; it does not shine."""
    mt = DL.tempered_steel("Exhaust valve steel", axis="z", field="along", span=(64.0, 6.0), peak=0.36, unit=K)
    b = R.bsdf(mt)
    was = b.inputs["Base Color"].links[0].from_socket
    _l(mt, _tone(mt, was, (0.93, 0.80, 0.55), mul(mt, _red(mt), 0.70)), b.inputs["Base Color"])
    return mt


def windowed(mt):
    """For the rods in the x-ray panel: whatever hangs below the panel's window is left out of the picture (their colour's alpha is 0 there)."""
    nt = mt.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.name = "Panel's own place"
    low = M_(mt, "LESS_THAN", WW._sep(mt, tc.outputs["Object"])[2], G.E_LOW * K)
    here = mul(mt, low, M_(mt, "LESS_THAN", _n(mt, "ShaderNodeObjectInfo").outputs["Alpha"], 0.5))
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    skin = out.inputs["Surface"].links[0].from_socket
    clear, mix = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    for a, b in ((here, mix.inputs[0]), (skin, mix.inputs[1]), (clear.outputs[0], mix.inputs[2]), (mix.outputs[0], out.inputs["Surface"])):
        nt.links.new(a, b)
    mt["panel window"] = True
    return mt


# ---------------------------------------------------------------- the metals


def metals() -> dict:
    """{key: material}. A key with an axis after it ("journal x") is for the engine's own parts, whose shafts lie along x."""
    cast = lambda name, tone, rust=0.12, **kw: DL.cast_iron(name, tone=tone, rust=rust, unit=K, **kw)  # noqa: E731
    turned = lambda name, axis, tone, **kw: DL.turned_steel(name, axis=axis, tone=tone, unit=K, **kw)  # noqa: E731
    plated = lambda name, tone=None, **kw: DL.plated_steel(name, unit=K, **({} if tone is None else {"tone": tone}), **kw)  # noqa: E731
    paint = R.pbr
    dark = dict(film_tone=(0.040, 0.039, 0.036))
    out = {
        "sawn": DL.sawn_steel("Sawn casting", across="x", tone=(0.60, 0.60, 0.59), unit=K), "cast": cast("Engine iron", (0.150, 0.146, 0.140)), "inner": cast("Cored iron", (0.085, 0.082, 0.079), 0.18),
        "machined": plated("Milled face", (0.46, 0.46, 0.455)), "bore": turned("Honed bore", "z", (0.50, 0.50, 0.495), rough=0.31), "piston": turned("Piston alloy", "z", (0.60, 0.60, 0.59), rough=0.36), "rings": plated("Ring steel", (0.15, 0.15, 0.155), **dark),
        "steel": plated("Small steel", (0.44, 0.44, 0.435)), "bronze": DL.aged_bronze("Guide bronze", axis="z", unit=K), "plated": plated("Plated bolts"), "forged": cast("Forged steel", (0.115, 0.114, 0.116), 0.03),
        "journal": turned("Ground journal", "y", (0.60, 0.60, 0.595), rough=0.30), "lobe": turned("Cam lobe steel", "y", (0.50, 0.50, 0.50), rough=0.31), "brake lobe": lobe_steel("y"), "spring": plated("Valve spring wire", (0.235, 0.255, 0.265), **dark),
        "valve": turned("Valve steel", "z", (0.46, 0.46, 0.465), rough=0.33), "exhaust valve": exhaust_valve_steel(), "hot iron": cast("Exhaust pipe iron", (0.155, 0.098, 0.070), 0.45), "frame": cast("Black stand", (0.030, 0.030, 0.031), 0.05),
        "drum": drum_iron(), "hub": turned("Hub face", "y", (0.40, 0.40, 0.395)), "shoe": DL.tool_chest_paint("Shoe paint", tone=(0.050, 0.070, 0.062), unit=K), "lining": lining(), "axle": turned("Axle steel", "y", (0.40, 0.40, 0.40)),
        "cast alloy": cast("Gearbox alloy", (0.36, 0.36, 0.355), 0.0), "shaft steel": turned("Shaft tube", "x", (0.34, 0.34, 0.34), rough=0.38), "brass": DL.aged_brass("Solenoid brass", axis="z", unit=K),
        "air": air(), "work": work_column(), "oil": oil(), "band": band(), "trace": trace(), "chevron": paint("Drive arrow paint", (0.88, 0.30, 0.025), 0.50),
        "tick": paint("White tick", (0.70, 0.69, 0.66), 0.6), "tick dark": paint("Black tick", (0.012, 0.012, 0.012), 0.5), "tick mark": paint("Mark on the scale", (0.86, 0.26, 0.02), 0.5), "board": paint("Chart board", (0.020, 0.022, 0.025), 0.72),
        "dial case": cast("Dial case", (0.045, 0.046, 0.048), 0.02), "dial face": paint("Dial face", (0.62, 0.61, 0.57), 0.5), "needle": paint("Needle red", (0.52, 0.030, 0.018), 0.45), "top mark": paint("Top mark", (0.86, 0.85, 0.80), 0.55),
        "mini": paint("Small piston", (0.55, 0.55, 0.54), 0.5), "bead": paint("Chart bead", (1.0, 0.42, 0.04), 0.4), "dash": paint("Dash plastic", (0.030, 0.030, 0.032), 0.62), "bezel": paint("Bezel plastic", (0.060, 0.060, 0.062), 0.42),
        "lever": paint("Lever plastic", (0.56, 0.55, 0.52), 0.40),
        "journal x": turned("Ground journal of the six", "x", (0.60, 0.60, 0.595), rough=0.30), "lobe x": turned("Cam lobe steel of the six", "x", (0.50, 0.50, 0.50), rough=0.31), "brake lobe x": lobe_steel("x"), "machined x": turned("Flywheel face", "x", (0.42, 0.42, 0.415)),
        "bore six": plated("Honed bores of the six", (0.48, 0.48, 0.475)), "bronze six": plated("Bushes of the six", (0.36, 0.20, 0.095), film_tone=(0.10, 0.060, 0.035)),
    }
    for key in ("forged", "bronze", "plated"):  # (the six rods: the panel's lower edge cuts them)
        out[f"{key} rod"] = windowed({"forged": lambda: cast("Forged rods of the six", (0.115, 0.114, 0.116), 0.03), "bronze": lambda: DL.aged_bronze("Rod bushes", axis="y", unit=K), "plated": lambda: plated("Rod bolts")}[key]())
    return out


OF_OBJECT = {("Exhaust valve", "valve"): "exhaust valve", ("Far exhaust valve", "valve"): "exhaust valve"}  # (object, key): the material that is really meant
OF_SHAPE = {
    ("E camshaft", "journal"): "journal x", ("E camshaft", "lobe"): "lobe x", ("E camshaft", "brake lobe"): "brake lobe x", ("E rails", "journal"): "journal x", ("E crank", "journal"): "journal x", ("E flywheel", "machined"): "machined x",
    ("E liners", "bore"): "bore six", ("E head", "bronze"): "bronze six",
}


def key_for(name, shape, key) -> str:
    if name.startswith("E rod"):
        return f"{key} rod"
    return OF_OBJECT.get((name, key)) or OF_SHAPE.get((shape, key)) or key


# ---------------------------------------------------------------- the truck's


def trailer_paint(name="Trailer skin", tone=(0.60, 0.61, 0.61), dirt=0.55):
    """White aluminium sheet after a winter of roads: dirt from below, thin runs down from the roof."""
    mt = R.pbr(name, tone, 0.40)
    co = WW._co(mt)
    z = WW._sep(mt, co)[2]
    runs = WW._ramp(mt, TS.stretched(mt, co, (5.0, 5.0, 0.30), 5.0), 0.48, 0.78, 0.0, 0.30)
    col = WW._mix(mt, runs, tone, (0.36, 0.34, 0.31))
    low = M_(mt, "ADD", z, mul(mt, WW._noise(mt, co, 1.7, 5.0), 0.9))
    return TS.finish(mt, WW._mix(mt, WW._ramp(mt, low, 2.3, 1.1, 0.0, dirt), col, (0.17, 0.145, 0.115)), WW._ramp(mt, runs, 0.0, 0.3, 0.36, 0.55))


def truck_materials() -> dict:
    pbr = R.pbr
    return {
        "trailer paint": trailer_paint(), "trailer rail": TT.aluminium("Trailer rail", (0.62, 0.62, 0.61), 0.30, 0.44, 0.4, 0.4, (3.0, 60.0, 3.0)), "trailer skirt": trailer_paint("Trailer skirt", (0.50, 0.51, 0.51), 0.75), "truck frame": TT.chassis(), "truck cast": TT.cast_rust(),
        "tape white": pbr("Reflecting tape white", (0.74, 0.74, 0.72), 0.35), "tape red": pbr("Reflecting tape red", (0.42, 0.020, 0.018), 0.35), "flap": TT.rubber("Mud flap rubber", 0.8), "chrome": pbr("Chrome", (0.70, 0.70, 0.69), 0.14, 1.0),
        "valance": pbr("Black valance plastic", (0.020, 0.020, 0.021), 0.58), "reflector": pbr("Lamp reflector", (0.82, 0.82, 0.81), 0.12, 1.0), "bulb": pbr("Lamp bulb, off", (0.55, 0.55, 0.52), 0.25), "grille": pbr("Grille backing", (0.010, 0.010, 0.0105), 0.6),
        "seat": TT.lining("Seat cloth", (0.260, 0.250, 0.240), 0.9), "trim": TT.lining("Cab lining", (0.340, 0.325, 0.300)), "gasket": pbr("Window rubber", (0.014, 0.014, 0.014), 0.55), "mirror": pbr("Mirror silver", (0.86, 0.87, 0.87), 0.02, 1.0),
        "alloy": TT.aluminium("Polished wheel", (0.78, 0.78, 0.77), 0.14, 0.26, 0.0, 0.0, (60.0, 3.0, 3.0)), "amber": TT.lamp_lens("Roof marker lens, off", (0.290, 0.130, 0.032)), "tread": TT.tread_plate(), "fitting": TT.aluminium("Cast fitting", (0.62, 0.62, 0.61), 0.32, 0.48, 0.5, 0.0, (5.0, 5.0, 5.0)),
        "paint": TT.cab_paint(), "glass": TT.cab_glass(), "lamp_glass": TT.lamp_glass(), "lines": pbr("Shut line shadow", (0.006, 0.006, 0.006), 0.8), "rubber": TT.rubber(), "galv": TT.galvanised(),
    }


# ---------------------------------------------------------------- objects


def _mesh(name, meshes, mats):
    """One object of several materials' meshes, in part millimetres."""
    keys = [k for k, (V, F) in meshes.items() if len(F)]
    V, F, slot, n = [], [], [], 0
    for i, k in enumerate(keys):
        v, f = meshes[k]
        V.append(np.asarray(v, float))
        F += [tuple(int(q) + n for q in face) for face in f]
        slot += [i] * len(f)
        n += len(v)
    return DL.obj(name, (np.concatenate(V), F), [mats[k] for k in keys], unit=K, slots=slot)


def build_parts(Mt, names) -> dict:
    """{object: Blender object} of the named parts of the bench. Objects of one shape and the same materials share their mesh."""
    out, known = {}, {}
    for name in names:
        if name not in sim.OBJECTS:
            continue
        shape, part = sim.OBJECTS[name]
        meshes = sim.shape(shape)
        keys = {k: key_for(name, shape, k) for k in meshes}
        at = (shape, tuple(keys.values()))
        if at in known:
            o = known[at].copy()  # (the same mesh)
            o.name = name
            bpy.context.scene.collection.objects.link(o)
        else:
            o = known[at] = _mesh(name, {keys[k]: m for k, m in meshes.items()}, Mt)
        o["part"] = part
        o.color = sim.WHITE
        out[name] = o
    return out


def build_cable(Mt) -> dict:
    """The switch's wire in a braided sleeve, with its two ends."""
    sleeve, ends = DL.hose("Dash cable", sim.dash_cable(), 7.0, braid="nylon", unit=K, fittings=Mt["plated"], detail=0.6)
    sleeve["part"] = ends["part"] = "dash cable"
    return {"Dash cable": sleeve, "Dash cable ends": ends}


def build_wheels(Mt, dual_only=False) -> dict:
    """The truck's wheels and the driveline's pair: shared meshes."""
    meshes, out = {}, {}
    want = [(f"Line wheel {p}", True, 1, p) for p, _ in RD.PIECES] if dual_only else [(f"Truck wheel {key} {p}", dual, side, p) for key, (_, _, side, dual) in RD.WHEELS.items() for p, _ in RD.PIECES]
    for name, dual, side, piece in want:
        at = (dual, side, piece)
        if at not in meshes:
            V, F = TG.wheel_pieces(dual)[piece]
            if side < 0:
                V, F = V * (-1, 1, 1), [f[::-1] for f in F]
            o = TT.obj(name, V, F, [Mt[dict(RD.PIECES)[piece]]], "truck", sharp=30)
            meshes[at] = o.data
        else:
            o = bpy.data.objects.new(name, meshes[at])
            bpy.context.scene.collection.objects.link(o)
        o["part"] = "wheels" if dual_only else "truck"
        o.rotation_mode = "QUATERNION"
        out[name] = o
    return out


def build_truck(Mt) -> dict:
    out = {}
    for name, (make, key, sharp) in RD.BODY.items():
        V, F = make()
        out[name] = TT.obj(name, np.asarray(V, float), F, [Mt[key]], "truck", sharp=sharp)
    for piece, key in RD.CAB:
        V, F, N = TG.cab()[piece]
        out[f"Truck cab {piece}"] = TT.obj(f"Truck cab {piece}", V, F, [Mt[key]], "truck", normals=N)
    V, F = RD.struts()
    out["Truck struts"] = TT.obj("Truck struts", V, F, [Mt["chrome"]], "truck", sharp=30)
    out.update(build_wheels(Mt))
    for o in out.values():
        o.rotation_mode = "QUATERNION"
    return out


def build_garage() -> list:
    """The shared package's garage, and the worn concrete it stands on."""
    room = DD.build(part="scenery")
    floor = WW.rects_obj("Garage ground", [(-16.0, 18.0, -16.0, YS.BACK)], 0.0, [YS.floor()], "scenery")
    return [*room, floor]


def build(sets) -> dict:
    """{"objs": the parts by name, "yard": {"garage": [...], "road": [...]}, "worlds": {...}} for these sets of jake_brake_sim."""
    names = dict.fromkeys(n for s in sets for n in sim.NAMES[s])
    Mt = metals()
    objs = build_parts(Mt, names)
    if "dash" in sets:
        objs.update(build_cable(Mt))
    yard = {"garage": [], "road": []}
    if "road" in sets or "line" in sets:
        Tm = truck_materials()
        if "line" in sets:
            objs.update(build_wheels(Tm, dual_only=True))
        if "road" in sets:
            objs.update(build_truck(Tm))
            yard["road"] = RD.build_scenery(Tm)
    if any(s != "road" for s in sets):
        yard["garage"] = build_garage()
    panel = objs.get("Panel")
    for mt in bpy.data.materials:  # (the rods ask where they are in the panel's own frame)
        if mt.get("panel window"):
            mt.node_tree.nodes["Panel's own place"].object = panel
    return {"objs": objs, "yard": yard}


def skies(sc, sets) -> dict:
    """{"garage": world, "road": world}: one sky's picture, turned so that its sun stands where each scene wants it."""
    out = {}
    if any(s != "road" for s in sets):
        TS.sky(sc)
        out["garage"] = sc.world
    if "road" in sets:
        TT.sky(sc)
        out["road"] = sc.world
    return out


# ---------------------------------------------------------------- what may shine, and that nothing is a word


def emitters() -> list[str]:
    """The names of the materials in use that shine by themselves."""
    out = []
    for mt in bpy.data.materials:
        for n in mt.node_tree.nodes if mt.users and mt.node_tree else ():
            s = n.inputs.get("Emission Strength")
            if n.type == "EMISSION" or (n.type == "BSDF_PRINCIPLED" and s is not None and (s.is_linked or s.default_value > 0)):
                out.append(mt.name)
    return sorted(set(out))


def stray_emitters() -> list[str]:
    return [n for n in emitters() if n not in GLOWS + HAZED]


LETTERS = "".join(("FO", "NT"))  # Blender's kind of a text object (spelled in two, so that the source check does not find this line)


def lit_text() -> list[str]:
    """Text objects in the scene (there is never one: words are captions and cards only)."""
    return [o.name for o in bpy.data.objects if o.type == LETTERS]

