"""EP.82. The meshes of lift_axle_sim as Blender objects, their materials, the two places they stand in and the two skies over them.

The metals, the rubber, the sawn faces, the braided hoses and the garage are the shared detail package's (benchmarks/detail: look, geom, props), at
their real size (one unit is a millimetre). The road, the truck's paint and glass and its sky are EP.74's; the garage's sky and concrete floor
are EP.76's and EP.79's. None of their files is changed.

What shines by itself is declared in GLOWS and nowhere else: the load's arrows and patches and the fills of the gauges (amber), the air's
arrows (pale blue), the dimension lines (near white) and the cap line with what goes over it (the only red)."""

from __future__ import annotations

import bpy
import numpy as np

from benchmarks.detail import geom as DG
from benchmarks.detail import look as DL
from benchmarks.detail import params as DP
from benchmarks.detail import props as DD
from benchmarks.doorhandle import door_real as R
from benchmarks.synchronizer import sync_set as SY
from benchmarks.tanker_baffles import tanker_road as TR
from benchmarks.tanker_baffles import tanker_set as TT
from benchmarks.turbocharger import turbo_set as TS
from benchmarks.wheel_off import wheel_world as WW

from . import lift_axle_geom as G
from . import lift_axle_sim as sim

U = DP.MM  # this film is drawn at its real size: a unit of the package's materials is a millimetre
M, mul, tex, finish = TS.M, TS.mul, TS.tex, TS.finish

# ---------------------------------------------------------------- what shines by itself

AMBER, AIR, LINE, CAP = (1.0, 0.22, 0.002), (0.08, 0.40, 1.0), (0.86, 0.92, 1.0), (1.0, 0.0, 0.020)
GLOWS = {"glow amber": (AMBER, 0.66), "glow air": (AIR, 1.2), "glow line": (LINE, 1.6), "glow cap line": (CAP, 0.72)}
# (the film's tone curve bleaches whatever shines more: at 1 the amber is peach and the red is pink. These were read off a sheet of swatches.)


def glow(name, colour, strength):
    """A mark of the diagram: one deep colour that shines a little, no gloss, hardly any paler in the sun."""
    mt = R.pbr(name, tuple(0.08 * v for v in colour), 0.7)
    R.bsdf(mt).inputs["Specular IOR Level"].default_value = 0.0
    return TS.shine(mt, colour, strength)


def matte(name, tone, rough=0.6):
    return R.pbr(name, tone, rough)


# ---------------------------------------------------------------- the suspension's metals (the detail package's, real size)

SAW = dict(iron=(0.330, 0.322, 0.310), steel=(0.500, 0.498, 0.490), alloy=(0.620, 0.620, 0.615), bright=(0.600, 0.600, 0.595))
BLACK_OXIDE = dict(tone=(0.050, 0.050, 0.052), film_tone=(0.030, 0.028, 0.026))


def about(mt, centre):
    """A turned part whose axis does not run through its object's origin: the material's own coordinates are taken from `centre`."""
    nt = mt.node_tree
    for tc in [n for n in nt.nodes if n.type == "TEX_COORD"]:
        ends = [ln.to_socket for ln in tc.outputs["Object"].links]
        if ends:
            sub = nt.nodes.new("ShaderNodeVectorMath")
            sub.operation = "SUBTRACT"
            nt.links.new(tc.outputs["Object"], sub.inputs[0])
            sub.inputs[1].default_value = centre
            for e in ends:
                nt.links.new(sub.outputs[0], e)
    return mt


def sawn_rubber():
    """A tyre's cut face: black, dull, the saw's drag in it, its plies a breath lighter."""
    mt = R.pbr("Sawn tyre rubber", (0.030, 0.030, 0.031), 0.62)
    co = WW._co(mt)
    drag = TS.stretched(mt, co, (4.0, 4.0, 700.0), 2.0)
    col = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 9.0, 5.0, 0.62), 0.35, 0.70), (0.021, 0.021, 0.022), (0.044, 0.043, 0.042))
    return finish(mt, col, WW._ramp(mt, drag, 0.3, 0.7, 0.52, 0.72), None, WW._bump(mt, drag, 0.25, 0.0004))


def dull(mt, specular=0.28):
    """A rubber that mirrors less of the sky than the package's tyre: a spring's skin is matt, without a tyre's worn shine."""
    R.bsdf(mt).inputs["Specular IOR Level"].default_value = specular
    return mt


def suspension() -> dict:
    iron, plated, turned, saw = DL.cast_iron, DL.plated_steel, DL.turned_steel, DL.sawn_steel
    return {
        "beam iron": iron("Lift beam iron", unit=U, tone=(0.118, 0.114, 0.108), rust=0.10, wave_mm=26.0, edge_mm=3.0, dirt_mm=14.0), "hanger iron": iron("Hanger iron", unit=U, tone=(0.074, 0.076, 0.080), rust=0.12, wave_mm=30.0, edge_mm=3.0, dirt_mm=14.0),
        "bolt steel": plated("Plated fastener steel", unit=U), "pivot steel": about(turned("Pivot turned steel", axis="x", unit=U, tone=(0.430, 0.430, 0.430)), (0.0, *G.PIVOT)), "bronze": about(DL.aged_bronze("Pivot bush bronze", axis="x", unit=U), (0.0, *G.PIVOT)),
        "axle steel": about(turned("Axle turned steel", axis="x", unit=U, tone=(0.270, 0.268, 0.262), rough=0.36, dirt=0.75), (0.0, 0.0, G.AXLE_Z)), "plate steel": plated("Spring plate black oxide", unit=U, **BLACK_OXIDE),
        # (the springs' rubber is black and dull, and so are the bands round it: bright steel hoops on a grey skin made the empty ride spring an oil drum)
        "bellows": dull(DL.old_rubber("Bellows old rubber", unit=U, tone=(0.0135, 0.0135, 0.0142), bloom=(0.026, 0.025, 0.024), dust=0.22, bloom_mm=60.0, scuff=0.10, rough=0.66)),
        "band rubber": dull(DL.old_rubber("Spring band rubber", unit=U, tone=(0.0085, 0.0085, 0.0090), bloom=(0.014, 0.0135, 0.013), dust=0.10, bloom_mm=40.0, scuff=0.0, rough=0.74)),
        "valve": DL.as_sawn(iron("Valve cast aluminium", unit=U, tone=(0.40, 0.40, 0.40), rust=0.0, wave_mm=9.0), tone=SAW["alloy"], across="y", facing="x", level_mm=1000 * G.FACE_X, unit=U),
        "spool": turned("Valve spool steel", axis="y", unit=U, tone=(0.600, 0.600, 0.605), rough=0.24), "seal": matte("Valve seal rubber", (0.012, 0.012, 0.012), 0.55), "brass": DL.aged_brass("Hose union brass", axis="z", unit=U, film=0.6),
        "braid": DL.braided_hose_material("Air hose braid", "steel", unit=U), "hose ends": plated("Hose fitting steel", unit=U),
        # the wheel, whole and sawn
        "tyre": DL.old_rubber("Tyre old rubber", unit=U, dust=0.45, bloom_mm=180.0, grain_mm=3.0, scuff=0.20), "sawn rubber": sawn_rubber(), "belt steel": plated("Tyre belt steel", unit=U, tone=(0.520, 0.400, 0.230)),
        "alloy": turned("Polished wheel aluminium", axis="x", unit=U, tone=(0.740, 0.740, 0.730), rough=0.23, feed_mm=1.4, ring=0.14, band=0.10, band_mm=16.0, aniso=0.45, smear_mm=70.0, smear=0.16, edge_mm=1.5, dirt_mm=14.0, dirt=0.70, scuff=0.30),
        "small alloy": plated("Small wheel aluminium", unit=U, tone=(0.640, 0.640, 0.630)), "sawn alloy": saw("Sawn wheel aluminium", tone=SAW["alloy"], across="z", unit=U), "hub iron": iron("Hub iron", unit=U, tone=(0.135, 0.130, 0.124), wave_mm=18.0),
        "sawn iron": saw("Sawn iron", tone=SAW["iron"], across="z", unit=U), "race steel": turned("Bearing steel", axis="x", unit=U, tone=(0.600, 0.600, 0.605)), "sawn race": saw("Sawn bearing steel", tone=SAW["bright"], across="z", unit=U), "sawn bolt": saw("Sawn stud steel", tone=SAW["steel"], across="z", unit=U),
        "drum iron": iron("Brake drum iron", unit=U, tone=(0.105, 0.088, 0.076), rust=0.34, wave_mm=22.0),
    }


# ---------------------------------------------------------------- the truck

CAB = (0.400, 0.385, 0.350)  # an old fleet white (the cap line is the only red in the film, so EP.74's oxide red would not do)


def cab_paint():
    """EP.74's enamel, dust and clear coat in this film's colour."""
    was, TT.CAB = TT.CAB, CAB
    try:
        mt = TT.cab_paint()
    finally:
        TT.CAB = was
    mt.name = "Cab paint fleet white"
    return mt


def rubble():
    """The load: broken concrete and earth, dry on top."""
    mt = R.pbr("Broken concrete and earth", (0.20, 0.17, 0.135), 0.94)
    co = WW._co(mt)
    stones = WW._hsv(mt, tex(mt, "gravel_floor_02", "diff", co, 1.25), s=0.65, v=0.95)
    earth = WW._mix(mt, WW._noise(mt, co, 5.0, 6.0, 0.66), (0.085, 0.060, 0.040), (0.190, 0.145, 0.100))
    col = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 2.6, 6.0, 0.64), 0.40, 0.58), stones, earth)
    return finish(mt, col, 0.95, None, WW._bump(mt, WW._noise(mt, co, 16.0, 7.0, 0.70), 0.9, 0.030))


def chunks():
    """The pieces lying in it: every piece a grey or a tan of its own, with the stones in its broken faces."""
    mt = R.pbr("Broken concrete pieces", (0.28, 0.27, 0.25), 0.95)
    co, own = WW._co(mt), WW.S._n(mt, "ShaderNodeNewGeometry").outputs["Random Per Island"]
    tone = WW._mix(mt, WW._ramp(mt, own, 0.0, 0.70), (0.150, 0.144, 0.134), (0.335, 0.322, 0.298))
    tone = WW._mix(mt, WW._ramp(mt, own, 0.80, 0.84), tone, (0.235, 0.190, 0.140))
    tone = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 34.0, 3.0, 0.55), 0.52, 0.62, 0.0, 0.55), tone, (0.110, 0.104, 0.096))
    dust = WW._mix(mt, WW._ramp(mt, WW._noise(mt, co, 3.2, 5.0, 0.62), 0.44, 0.66, 0.0, 0.45), tone, (0.300, 0.262, 0.212))
    return finish(mt, dust, 0.95, None, WW._bump(mt, WW._noise(mt, co, 26.0, 7.0, 0.68), 0.7, 0.012))


def truck() -> dict:
    paint = DL.tyre_rack
    return {
        # (EP.74's own frame paint is for a truck across the road: close up the realism module's scratches lay on it like curly hair)
        "frame": paint("Frame black paint", unit=U, tone=(0.062, 0.060, 0.056), chip=0.34, chip_mm=38.0, edge_mm=4.0, streak=0.45, rust=0.60, dirt_mm=60.0, dust=0.50, under=(0.080, 0.074, 0.064), rust_tone=(0.092, 0.040, 0.020)),
        "axle cast": DL.cast_iron("Drive axle iron", unit=U, tone=(0.088, 0.074, 0.062), rust=0.34, wave_mm=30.0, edge_mm=3.0, dirt_mm=20.0), "tread": TT.tread_plate(), "tank alloy": TT.aluminium("Fuel tank aluminium", (0.70, 0.70, 0.69), 0.20, 0.36, 0.4, 0.0, (3.0, 60.0, 3.0)), "chrome": R.pbr("Chrome", (0.72, 0.72, 0.71), 0.13, 1.0),
        "cab paint": cab_paint(), "cab glass": TT.cab_glass(), "gasket": matte("Window rubber", (0.014, 0.014, 0.014), 0.55), "grille": matte("Grille backing", (0.010, 0.010, 0.0105), 0.6), "lamp glass": TT.lamp_glass(), "bezel": R.pbr("Lamp bezel", (0.60, 0.60, 0.59), 0.2, 1.0),
        "lines": matte("Shut line black", (0.006, 0.006, 0.006), 0.8), "trim": TT.lining("Cab lining", (0.200, 0.190, 0.176)), "seat": TT.lining("Seat cloth", (0.120, 0.115, 0.110), 0.9), "mirror": R.pbr("Mirror silver", (0.86, 0.87, 0.87), 0.012, 1.0),
        "container paint": paint("Container green paint", unit=U, tone=(0.040, 0.082, 0.056), chip=0.62, chip_mm=60.0, edge_mm=4.0, streak=0.70, rust=0.90, dirt_mm=200.0, dust=0.45, under=(0.080, 0.074, 0.064), rust_tone=(0.092, 0.040, 0.020)),  # (its walls are 5 mm plate: a wider edge would be all of it)
        "container iron": paint("Container iron paint", unit=U, tone=(0.030, 0.056, 0.040), chip=0.70, chip_mm=30.0, edge_mm=4.0, streak=0.60, rust=0.90, rust_tone=(0.092, 0.040, 0.020)), "hoist paint": paint("Hoist dark paint", unit=U, tone=(0.034, 0.036, 0.040), chip=0.55, chip_mm=30.0, edge_mm=4.0, rust=0.75, rust_tone=(0.092, 0.040, 0.020)),
        "rubble": rubble(), "chunks": chunks(), "underside": R.pbr("Container underside dirt", (0.036, 0.034, 0.030), 1.0, specular_ior_level=0.0), "flap": TT.rubber("Mud flap rubber", 0.8), "lamp": TT.lamp_lens("Tail lamp smoked amber", (0.150, 0.058, 0.012)),
    }


def near(mt):
    """The highway's surface as it is an arm's length away: EP.74's material without the haze of its kilometres (which is an emission)."""
    new = mt.copy()
    new.name = "Road piece asphalt"
    nt = new.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
    nt.links.new(R.bsdf(new).outputs[0], out.inputs["Surface"])
    for n in [n for n in nt.nodes if n.type == "EMISSION"]:
        nt.nodes.remove(n)
    return new


def road_piece():
    """The sides of the sawn piece of road: a bound layer of dark asphalt with its cut stones, crushed stone under it."""
    mt = R.pbr("Sawn road layers", (0.08, 0.08, 0.08), 0.86)
    co = WW._co(mt)
    z = WW._sep(mt, co)[2]
    out = []
    for scale, size in ((105.0, 0.44), (58.0, 0.46)):
        v = mt.node_tree.nodes.new("ShaderNodeTexVoronoi")
        v.feature = "F1"
        v.inputs["Scale"].default_value = scale
        TS._l(mt, co, v.inputs["Vector"])
        out.append((WW._ramp(mt, v.outputs["Distance"], size, size - 0.10), WW._sep(mt, v.outputs["Color"])[0]))
    (a, ta), (b, tb) = out
    bound = WW._mix(mt, a, (0.020, 0.020, 0.021), WW._mix(mt, ta, (0.050, 0.049, 0.047), (0.125, 0.119, 0.108)))
    base = WW._mix(mt, b, (0.074, 0.064, 0.052), WW._mix(mt, tb, (0.105, 0.095, 0.082), (0.180, 0.167, 0.145)))
    edge = M(mt, "ADD", z, mul(mt, M(mt, "SUBTRACT", WW._noise(mt, co, 12.0, 4.0), 0.5), 0.012))
    return finish(mt, WW._mix(mt, WW._ramp(mt, edge, -0.052, -0.048), base, bound), 0.88, None, WW._bump(mt, a, 0.35, 0.002))


# ---------------------------------------------------------------- the props of the diagrams

CARS = ((0.300, 0.305, 0.310), (0.050, 0.095, 0.140), (0.230, 0.210, 0.170), (0.085, 0.090, 0.096))  # four small cars, muted


def concrete():
    mt = R.pbr("Model pier concrete", (0.30, 0.295, 0.28), 0.85)
    co = WW._co(mt)
    return finish(mt, WW._hsv(mt, tex(mt, "concrete_floor_worn_001", "diff", co, 0.7), s=0.6, v=1.25), 0.85, None, WW._normal_map(mt, tex(mt, "concrete_floor_worn_001", "nor_gl", co, 0.7), 0.5))


def car_paint():
    mt = R.pbr("Car paint", (0.2, 0.2, 0.2), 0.32, 0.0, Coat_Weight=0.8, Coat_Roughness=0.06)
    return finish(mt, TS.info_colour(mt), None)


def stage() -> dict:
    dark = dict(unit=U, tone=(0.044, 0.046, 0.050), chip=0.34, chip_mm=9.0, edge_mm=2.0, rust=0.25, streak=0.10, dirt_mm=18.0, dust=0.25)
    return {
        "prop": DL.tyre_rack("Prop dark paint", **dark), "deck": DL.tyre_rack("Bridge grey paint", **{**dark, "tone": (0.105, 0.112, 0.112), "chip_mm": 14.0}), "face": DL.tool_chest_paint("Gauge face enamel", unit=U, tone=(0.560, 0.550, 0.515), chip=0.10, chip_mm=7.0, edge_mm=1.5, rust=0.20, streak=0.10, dirt_mm=14.0, dust=0.10, scuff=0.25), "ink": matte("Gauge black enamel", (0.011, 0.011, 0.012), 0.42),
        "slot": matte("Gauge slot black", (0.016, 0.016, 0.018), 0.55), "tick": matte("Gauge tick enamel", (0.620, 0.610, 0.575), 0.45), "pointer": matte("Pointer enamel", (0.640, 0.630, 0.600), 0.4), "pier": concrete(),
        "arrow": matte("Matte arrow amber", (0.460, 0.092, 0.002), 0.55), "wear mark": matte("Wear mark enamel", (0.700, 0.690, 0.650), 0.5),
        "car paint": car_paint(), "car glass": R.pbr("Car glass", (0.016, 0.019, 0.022), 0.06), "cladding": matte("Car cladding plastic", (0.022, 0.022, 0.023), 0.6), "car lamp": R.pbr("Car lamp glass", (0.42, 0.42, 0.41), 0.12),
        **{k: glow(k, c, s) for k, (c, s) in GLOWS.items()},
    }


OWN_FINISH = ("cab paint", "tread", "tank alloy", "rubble", "chunks", "underside", "road top", "road layers", "pier", "ink", "tick", "pointer", "wear mark", "arrow", "car paint")


def materials() -> dict:
    """Every material by its key in MADE_OF. OWN_FINISH have their scan's or their own wear, or are a few centimetres of enamel: the realism
    module would add its scratches, a noise's contours, which close up look like curly hair (benchmarks/detail/look.py says the same)."""
    road = pavement()
    out = {**suspension(), **truck(), **stage(), "pavement": road, "road top": near(road), "road layers": road_piece()}
    for k in OWN_FINISH:
        out[k]["realism_wear"] = DP.WEAR_MARK
    return out


# ---------------------------------------------------------------- which part is made of what (by slot)

WHEEL_OF = ["tyre", "alloy", "bolt steel", "drum iron"]
MADE_OF = {
    "Hanger": ["hanger iron"], "Hanger bolts": ["bolt steel"], "Pivot": ["pivot steel"], "Beam": ["beam iron"], "Bushing": ["bronze"], "Axle": ["axle steel"], "Axle nuts": ["bolt steel"], "Ride top": ["plate steel"], "Ride seat": ["plate steel"], "Ride bellows": ["bellows"], "Ride hoops": ["band rubber"],
    "Lift top": ["plate steel"], "Lift bracket": ["hanger iron"], "Lift seat": ["plate steel"], "Lift bellows": ["bellows"], "Lift hoops": ["band rubber"], "Valve": ["valve"], "Spool": ["spool"], "Spool rings": ["seal"], "Fittings": ["brass"], "Valve bolts": ["bolt steel"],
    "Drive axles": ["axle cast"], "Drive springs": ["bellows"], "Steer axle": ["axle cast"], "Sawn tyre": ["tyre", "sawn rubber"], "Sawn rim": ["alloy", "sawn alloy"], "Sawn hub": ["hub iron", "sawn iron"], "Sawn bearings": ["race steel", "sawn race"], "Sawn cap": ["bolt steel", "sawn bolt"],
    "Sawn drum": ["drum iron", "sawn iron"], "Sawn nuts": ["bolt steel", "sawn bolt"], "Front tyre": ["tyre", "sawn rubber"], "Front rim": ["alloy", "sawn alloy"], "Front nuts": ["bolt steel", "sawn bolt"], "Front drum": ["drum iron", "sawn iron"], "Tyre steel": ["belt steel"],
    "Cut frame": ["frame"], "Spring cups": ["frame"], "Rail bolts": ["bolt steel"], "Slab": ["road top", "road layers"], "Stand": ["prop"], "Truck frame": ["frame"],
    "Cab paint": ["cab paint"], "Cab glass": ["cab glass"], "Cab gasket": ["gasket"], "Cab grille": ["grille"], "Cab lamp": ["lamp glass"], "Cab lampbox": ["grille"], "Cab bezel": ["bezel"], "Cab lines": ["lines"], "Cab trim": ["trim"], "Cab inside": ["trim"], "Cab seats": ["seat"], "Cab handles": ["chrome"],
    "Bumper": ["chrome"], "Side tanks": ["tank alloy"], "Steps": ["tread"], "Exhaust": ["chrome"], "Cab guard": ["hoist paint"], "Drive fenders": ["tread"], "Mirrors": ["gasket"], "Mirror glass": ["mirror"], "Hoist": ["hoist paint"], "Container": ["container paint", "underside"], "Container irons": ["container iron"],
    "Cargo": ["rubble", "chunks"], "Tail": ["hoist paint"], "Tail lamps": ["lamp"], "Mud flaps": ["flap"], "Flap irons": ["frame"],
    "Dial": ["prop", "face"], "Dial ticks": ["ink"], "Dial needle": ["ink"], "Dial band": ["glow amber"], "Dial post": ["prop"], "Bar frame": ["prop"], "Bar back": ["slot"], "Bar ticks": ["tick"], "Bar cap": ["glow cap line"], "Bar needle": ["pointer"], "Bar fill": ["glow amber"], "Bar over": ["glow cap line"],
    "Model tyres": ["tyre"], "Model rims": ["small alloy"], "Model tube": ["hanger iron"], "Bridge": ["deck"], "Piers": ["pier"], 
    "Counter": ["prop"], **{f"Count {i}": ["glow amber"] for i in range(1, 5)}, "Counter post": ["prop"], "W case": ["prop"], "W back": ["slot"], "W ticks": ["tick"], "W fill": ["glow amber"], **{n: ["glow line"] for n in ("L line", "L head 1", "L head 2", "L tick 1", "L tick 2")}, "L more": ["glow amber"],
    "Scale deck": ["deck"], **{f"Car {i}": ["car paint", "car glass", "cladding", "car lamp", "tyre", "small alloy"] for i in range(1, 5)}, "Big tyre": ["tyre"], "Fuel frame": ["prop"], "Fuel back": ["slot"], "Fuel ticks": ["tick"], "Fuel pump": ["tick"], "Fuel fill": ["glow amber"],
    "Wear tyre": ["tyre", "sawn rubber"], "Wear line": ["wear mark"], "Tyre stand": ["prop"], "Drag": ["arrow"], "Arc arrow": ["arrow"], **{n: ["glow line"] for n in sim.GAP_LINE}, **{n: ["glow amber"] for n in (*sim.LOAD, *sim.PATCHES)}, **{n: ["glow air"] for n in (*sim.FILL, *sim.VENT)},
    **{n: WHEEL_OF for n in (*sim.WHEELS, "Lift wheel L", "Lift wheel R")}, **{n: WHEEL_OF[:3] for n in ("Steer wheel L", "Steer wheel R")}, **{n: ["braid", "hose ends"] for n in ("Hose ride", "Hose lift", "Hose supply")},
}
SHARP = {"Ride bellows": 60.0, "Lift bellows": 60.0, "Cargo": 25.0, "Container": 25.0}
HOSE_DETAIL = 0.5


def _hose(name, Mt):
    """An air line woven by the package: its sleeve and its two crimped fittings as one object, so that a shot's list of parts names all of it."""
    way = G.hose_ways()[name.split()[1]]
    parts = DG.braided_hose_parts(way, G.HOSE_D, detail=HOSE_DETAIL)
    (V, F), (W, E) = parts["hose"], parts["fittings"]
    uv = np.concatenate([np.asarray(DG.braided_hose_uv(way, G.HOSE_D, detail=HOSE_DETAIL), float), np.zeros((sum(map(len, E)), 2))])
    return DL.obj(name, (np.concatenate([V, W]), [*F, *(tuple(i + len(V) for i in f) for f in E)]), [Mt[k] for k in MADE_OF[name]], unit=U, slots=[0] * len(F) + [1] * len(E), uv=uv, sharp=40.0, part="hoses")


def build_parts(Mt) -> dict:
    """Every part of the film by its name in lift_axle_sim.PARTS; equal parts share one mesh. All stand at the origin until they are posed."""
    out, meshes = {}, {}
    for name, (make, _, part) in sim.PARTS.items():
        mats = [Mt[k] for k in MADE_OF[name]]
        if name.startswith("Hose "):
            out[name] = _hose(name, Mt)
            continue
        key = (make, tuple(MADE_OF[name])) if make in (sim.dual, sim.single, sim.steer, sim.car, G.arrow, G.patch, G.chevron, G.rod, G.cone, G.unit_box, G.counter_lamp) else name
        if key in meshes:
            o = bpy.data.objects.new(name, meshes[key])
            o.rotation_mode = "QUATERNION"
            o["part"] = part
            bpy.context.scene.collection.objects.link(o)
        elif name.startswith("Cab ") and name.split()[1] in sim.CAB:
            V, F, N = G.TG.cab()[name.split()[1]]
            o = TT.obj(name, V, F, mats, part, normals=N)
            o.rotation_mode = "QUATERNION"
        elif part == "cars":  # (one mesh for the four, its skin's own normals: a painted door shows every ripple)
            V, F, slots, N = G.suv()
            o = TT.obj(name, V, F, mats, part, slots, normals=N)
            o.rotation_mode = "QUATERNION"
        else:
            V, F, slots = sim.mesh(name)
            if name == "Slab":  # (its top is the road itself)
                slots = [0 if all(abs(V[i][2]) < 1e-9 for i in f) else 1 for f in F]
            o = TS.obj(name, V, F, mats, part, slots if len(mats) > 1 else None, SHARP.get(name, 32.0))
        meshes[key] = o.data
        if part == "graphic":  # a mark in the air: no shadow, and no light of its own on the parts round it
            o.visible_shadow = o.visible_diffuse = False
        out[name] = o
    for i, tone in enumerate(CARS):
        out[f"Car {i + 1}"].color = (*tone, 1.0)
    return out


OVER_THE_WHEELS = ("Container", "Container irons", "Hoist", "Truck frame", "Cargo")
ON_THE_SCALE = tuple(f"Car {i + 1}" for i in range(4))  # (it stands over the four cars' roofs and burned a white patch on the nearest)


def spare(lamp, objs):
    """The realism module's lamp behind the hero stands right under the truck's box when that hero is a wheel on the road, and burned a white
    spot on it (0, 1323): it lights everything but what hangs over the wheels."""
    dark = bpy.data.collections.new("Not lit from behind")
    for n in (*OVER_THE_WHEELS, *ON_THE_SCALE):
        dark.objects.link(objs[n])
    for link in dark.collection_objects:
        link.light_linking.link_state = "EXCLUDE"
    lamp.light_linking.receiver_collection = dark
    return [o.name for o in dark.objects]


# ---------------------------------------------------------------- the two places


DASH_HALF = 0.5 * 5.5 * 12 * G.IN  # half of the dotted line's pitch (lift_axle_timeline.DASH)
PAINT_HALF = 0.5 * 24 * G.IN  # and half of its paint


def pavement():
    """EP.74's highway with a dotted lane line in place of its long dashes: 2 ft of paint, 3.5 ft of gap, as beside an extra lane."""
    mt = TR.pavement()
    mt.name = "Highway asphalt dotted"
    nodes = mt.node_tree.nodes
    ramp = next(n for n in nodes if n.type == "MAP_RANGE" and abs(n.inputs["From Min"].default_value - 1.55) < 1e-6 and abs(n.inputs["From Max"].default_value - 1.50) < 1e-6)
    ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = PAINT_HALF + 0.02, PAINT_HALF - 0.02
    fold = ramp.inputs["Value"].links[0].from_node
    fold.inputs[1].default_value = DASH_HALF
    return mt


def build_road(Mt, trees=True) -> list:
    """EP.74's highway (without its sign gantry, its crossroads and its skid marks): the pavement, the verge, both guardrails, grass, hills, poles and, unless
    left out for a quick look, the woods."""
    out = [WW.rects_obj("Highway", [(TR.PAVED[0], TR.PAVED[1], TR.Y0, TR.Y1)], 0.0, [Mt["pavement"]], "road")]
    xs = np.concatenate([np.linspace(-620, -60, 22), np.linspace(-56, TR.PAVED[0], 24)]), np.concatenate([np.linspace(TR.PAVED[1], 24, 34), np.linspace(27, 60, 12), np.linspace(75, 1600, 26)])
    ys = np.concatenate([np.linspace(-1800, -430, 10), np.linspace(-420, 900, 190), np.linspace(920, 4200, 16)])
    verge = TR.verge_mat()
    for i, x in enumerate(xs):
        X, Y = np.meshgrid(x, ys)
        out.append(WW.grid_obj(f"Verge {i}", X, Y, TR.ground_z(X, Y) - 0.004, [verge], "scenery"))
    galv = {"galv": TT.galvanised()}
    TR.guardrail(galv, out)
    TR.guardrail(galv, out, TR.PAVED[0] - 0.3, flip=True)
    TR.tufts(out)
    if trees:
        TR.trees(out)
    TR.hills(out)
    TR.poles(out)
    return out


def build_garage() -> list:
    """The shared package's garage (its walls, bench, chest, drums, tyres, shelves), and EP.79's concrete under it."""
    floor = WW.rects_obj("Garage floor", [(DD.LEFT - 3.0, DD.RIGHT + 3.0, -30.0, DD.BACK)], 0.0, [SY.floor()], "floor")
    mats = DD.garage_detail_materials()  # (its red tins and its red chest in quieter colours: the cap line is the only red in the picture)
    mats["tin"], mats["chest"] = DL.oil_can_tin("Detail umber tin", tone=(0.088, 0.066, 0.044)), DL.tool_chest_paint("Detail slate chest", tone=(0.034, 0.058, 0.070))
    return [floor, *DD.build(part="scenery", materials=mats)]


def skies(sc) -> dict:
    """The same pinned sky twice: turned so that its sun rakes the truck from the driver's side, and so that it looks over the lens's shoulder into
    the garage. A frame takes the one of its place (sc.world)."""
    TT.sky(sc)
    road = sc.world
    TS.sky(sc)
    return {"road": road, "garage": sc.world}


# ---------------------------------------------------------------- what fades, and what changes its shape


def fading(mt):
    """A copy that lets the picture behind through by the object's own alpha (sim.share_shown)."""
    new = mt.copy()
    new.name = mt.name + " fading"
    nt = new.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
    skin = out.inputs["Surface"].links[0].from_socket
    mix, clear, info = (nt.nodes.new(k) for k in ("ShaderNodeMixShader", "ShaderNodeBsdfTransparent", "ShaderNodeObjectInfo"))
    for a, b in ((info.outputs["Alpha"], mix.inputs[0]), (clear.outputs[0], mix.inputs[1]), (skin, mix.inputs[2]), (mix.outputs[0], out.inputs["Surface"])):
        nt.links.new(a, b)
    return new


def rays(objs, pairs) -> list:
    """[(node, metres)]: how far the truck's paints (and the copies of them that fade) look round themselves for the edges they are worn at and
    the corners that hold dirt."""
    mine = {m for n in (*sim.TRUCK, "Cargo") if n in objs for m in objs[n].data.materials if m} | {thin for mats in pairs.values() for _, thin in mats}
    others = {m for n in ("Bridge", "Piers", "Counter", "W case", "Scale deck") for m in objs[n].data.materials if m}  # (these are never made smaller)
    return [(n, n.inputs["Distance"].default_value) for m in sorted(mine - others, key=lambda m: m.name) for n in m.node_tree.nodes if n.type == "AMBIENT_OCCLUSION"]


def to_size(rays, st):
    """On the bridge the truck is TRUCK_K of its size, and so is its wear: at full reach every wall of its box was all edge, chipped to the brown underneath."""
    k = G.TRUCK_K if st["set"] == "stage" else 1.0
    for node, far in rays:
        if abs(node.inputs["Distance"].default_value - far * k) > 1e-7:
            node.inputs["Distance"].default_value = far * k


def fades(objs) -> dict:
    """{object's name: [(its material, the copy that fades)]} of everything that fades somewhere: only those shots pay for the see-through."""
    new = {}
    for name in (*sim.FRONT_WHEEL, *sim.GHOSTS):
        for slot in objs[name].material_slots:
            if slot.material.name not in new:
                new[slot.material.name] = (slot.material, fading(slot.material))
    out = {}
    for name in (*sim.FRONT_WHEEL, *sim.GHOSTS):
        out[name] = [new[slot.material.name] for slot in objs[name].material_slots]
        for slot, (whole, _) in zip(objs[name].material_slots, out[name]):
            slot.link = "OBJECT"  # (the wheel's mesh is shared with five others, which do not fade)
            slot.material = whole
    return out


def fade(objs, pairs, st) -> None:
    for name, mats in pairs.items():
        k = sim.share_shown(st, name)
        on = k < 0.999
        for slot, (whole, thin) in zip(objs[name].material_slots, mats):
            if slot.material != (thin if on else whole):
                slot.material = thin if on else whole
        objs[name].color = (*objs[name].color[:3], k if on else 1.0)


def reshape(objs, st) -> tuple:
    """The parts that change their shape (sim.SHAPES), each made again only when its own numbers have changed; returns those."""
    out = []
    for name in sim.SHAPES:
        o = objs[name]
        said = " ".join(f"{v:.4f}" for v in sim.shape_key(st, name))
        if o.hide_render or o.get("shape") == said:
            continue
        o.data.vertices.foreach_set("co", np.asarray(sim.verts(name, st), np.float32).reshape(-1))
        o.data.update()
        o["shape"] = said
        out.append(name)
    return tuple(out)


def emitters(objs) -> list[str]:
    """The names of the materials that shine by themselves on these objects: GLOWS, and nothing else, on every part and in the garage. (The
    far road's materials carry EP.74's haze, which is the air's own light over kilometres: they are asked about apart.)"""
    lit = set(SY.emitters())
    return sorted({s.material.name for o in objs for s in o.material_slots if s.material and s.material.name in lit})
