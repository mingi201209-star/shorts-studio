"""EP.74. The tractor, the trailer and the fuel as Blender objects: tanker_geom's meshes with tanker_set's materials.

Every part is there twice when the saw cut changes it: whole, for the road, and with the driver's side sawn off, to look inside."""

from __future__ import annotations

import numpy as np

import bpy

from . import tanker_geom as G
from . import tanker_set as TS
from . import tanker_sim as sim
from . import tanker_tank as K

# name: (geometry, material, part, sharp angle)
SIMPLE = {
    "Weld seams": (lambda: G.beads(False), "weld", "tank", 60), "Weld seams cut": (lambda: G.merged(G.beads(True), G.beads(True, True)), "weld", "tank", 60),
    "Ring stiffeners": (lambda: G.rings(False), "plate", "tank", 25), "Ring stiffeners cut": (lambda: G.rings(True), "plate", "tank", 25),
    "Hatches": (G.hatches, "fitting", "hatches", 30), "Overturn rails": (G.overturn_rails, "fitting", "overturn_rails", 30), "Overturn rails cut": (lambda: G.overturn_rails(True), "fitting", "overturn_rails", 30), "Walkway": (G.walkway, "tread", "walkway", 30),
    "Vapour line": (G.vapour_line, "fitting", "vapour_line", 30), "Ladder": (G.ladder, "fitting", "ladder", 40), "Trailer frame": (G.trailer_frame, "frame", "trailer_frame", 30),
    "Saddle bolts": (G.u_bolts, "cast", "saddle_bolts", 30), "Landing gear": (G.landing_gear, "frame", "landing_gear", 30), "Outlet valves": (G.valves, "fitting", "valves", 30),
    "Trailer fenders": (G.trailer_fenders, "tread", "trailer_fenders", 30), "Mud flaps": (lambda: G.mud_flaps((G.TRAILER_YS[1] - 0.598,)), "flap", "mud_flaps", 30), "Drive mud flaps": (lambda: G.mud_flaps((G.DRIVE_YS[1] - 0.603,)), "flap", "mud_flaps", 30), "Marker lamps": (G.lamps, "marker", "lamps", 30),
    "Axles": (G.axles, "cast", "axles", 35), "Springs": (G.springs, "flap", "springs", 35), "Tractor frame": (G.tractor_frame, "frame", "tractor_frame", 30),
    "Fifth wheel": (G.fifth_wheel, "cast", "fifth_wheel", 30), "Grille bars": (G.grille_bars, "chrome", "cab", 40), "Bumper": (G.bumper, "chrome", "bumper", 30), "Valance": (G.valance, "valance", "bumper", 30),
    "Lamp bowls": (G.lamp_bowls, "reflector", "cab", 60), "Lamp bulbs": (G.lamp_bulbs, "bulb", "cab", 40), "Lamp rims": (G.lamp_rims, "grille", "cab", 30), "Cab visors": (G.visors, "seat", "cab", 35),
    "Mirrors": (G.mirrors, "gasket", "mirrors", 40), "Mirror glass": (G.mirror_glass, "mirror", "mirrors", 30), "Diesel tanks": (G.side_tanks, "alloy", "side_tanks", 30),
    "Cab inside": (G.cab_inside, "trim", "cab", 35), "Cab seats": (G.seats, "seat", "cab", 35), "Door handles": (G.door_handles, "chrome", "cab", 40), "Wipers": (G.wipers, "gasket", "cab", 40), "Roof markers": (G.roof_lamps, "amber", "cab", 40),
    "Cab steps": (G.steps, "tread", "steps", 30), "Exhaust stack": (G.exhaust, "chrome", "exhaust", 40), "Cab guard": (G.cab_guard, "fitting", "cab_guard", 30),
    "Air lines": (G.air_lines, "hose", "air_lines", 40), "Drive fenders": (G.drive_fenders, "tread", "drive_fenders", 30),
}


def build_truck(Mt) -> dict:
    """Every part of the truck by name. Meshes are in the truck's own frame (wheels in their hub's)."""
    out = {}
    for name, (make, mat, part, sharp) in SIMPLE.items():
        V, F = make()
        out[name] = TS.obj(name, V, F, [Mt[mat]], part, sharp=sharp)
    for cut in (False, True):
        tail = " cut" if cut else ""
        V, F = G.barrel(cut)
        n = 120 if cut else 180
        ring = np.repeat(np.arange(134), n)
        fm = np.where(ring < 66, 1, np.where((ring == 66) | (ring == 133), 2, 0))
        fm = np.concatenate([fm, np.full(len(F) - len(fm), 2)])
        out["Barrel" + tail] = TS.obj("Barrel" + tail, V, F, [Mt["plate"], Mt["inside"], Mt["sawn"]], "tank", fm, 25)
        for front in (True, False):
            V, F = G.head(front, cut)
            name = ("Front head" if front else "Rear head") + tail
            per = (len(V) // (2 * (n + cut)) - 1) * n  # (the strips between a skin's rings: the saw needs more of them)
            fm = np.full(len(F), 2)
            fm[:per], fm[per:2 * per], fm[2 * per], fm[2 * per + 1] = 1, 0, 1, 0
            out[name] = TS.obj(name, V, F, [Mt["plate"], Mt["inside"], Mt["sawn"]], "tank", fm, 30)
    for k in range(1, K.BAYS):
        out[f"Baffle {k}"] = TS.obj(f"Baffle {k}", *G.wall(k, True), [Mt["wall"]], "baffles", sharp=35)
        out[f"Baffle {k} bores"] = TS.obj(f"Baffle {k} bores", *G.bores(k), [Mt["bore"]], "baffles", sharp=35)
        if k in K.SOLID:
            out[f"Bulkhead {k}"] = TS.obj(f"Bulkhead {k}", *G.wall(k, False), [Mt["solid"]], "bulkheads", sharp=35)
    for piece, mat in (("paint", "paint"), ("glass", "glass"), ("gasket", "gasket"), ("grille", "grille"), ("lamp", "lamp_glass"), ("lampbox", "grille"), ("bezel", "chrome"), ("lines", "lines"), ("trim", "trim")):
        V, F, N = G.cab()[piece]
        out["Cab " + piece] = TS.obj("Cab " + piece, V, F, [Mt[mat]], "cab", normals=N)
    meshes = {}
    for key, (_, _, side, dual) in G.WHEELS.items():
        for piece, mat in (("tyre", "rubber"), ("rim", "alloy"), ("nuts", "chrome")):
            name = f"Wheel {key} {piece}" if piece != "nuts" else f"Wheel {key} lug nuts"
            at = (dual, side, piece)
            if at not in meshes:
                V, F = G.wheel_pieces(dual)[piece]
                if side < 0:
                    V, F = V * (-1, 1, 1), [f[::-1] for f in F]
                o = TS.obj(name, V, F, [Mt[mat]], "wheel_" + key.replace(" ", "_"), sharp=30)
                meshes[at] = o.data
            else:
                o = bpy.data.objects.new(name, meshes[at])
                bpy.context.collection.objects.link(o)
                o["part"] = "wheel_" + key.replace(" ", "_")
            out[name] = o
    for o in out.values():
        o.rotation_mode = "QUATERNION"
    return out


class Fuel:
    """The one mesh that changes with every frame: refilled in place from tanker_sim."""

    def __init__(self, Mt, name="Fuel"):
        me = bpy.data.meshes.new(name)
        for m in ("regular", "diesel"):
            me.materials.append(Mt[m])
        self.obj = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(self.obj)
        self.obj["part"] = "fx"
        self.obj.rotation_mode = "QUATERNION"
        self.key = None

    def set(self, key, mesh):
        if key == self.key:
            return
        self.key = key
        for m in self.obj.data.materials:  # the light's net on the plate moves with the bake (and so runs on round the loop's seam)
            m.node_tree.nodes["Fuel clock"].outputs[0].default_value = key[1] / 24 * 0.9 if key[0] != "still" else 0.0
        me = self.obj.data
        me.clear_geometry()
        V, F = mesh["V"], mesh["F"]
        if not len(F):
            return
        me.vertices.add(len(V))
        me.vertices.foreach_set("co", np.asarray(V, np.float32).ravel())
        me.loops.add(4 * len(F))
        me.loops.foreach_set("vertex_index", np.asarray(F, np.int32).ravel())
        me.polygons.add(len(F))
        me.polygons.foreach_set("loop_start", np.arange(0, 4 * len(F), 4, dtype=np.int32))
        me.polygons.foreach_set("material_index", np.asarray(mesh["mat"], np.int32))
        me.update(calc_edges=True)
        for name in sim.ON_SKIN:
            me.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", np.asarray(mesh[name], np.float32))
        me.shade_smooth()
        me.normals_split_custom_set_from_vertices(np.asarray(mesh["N"], np.float32))
