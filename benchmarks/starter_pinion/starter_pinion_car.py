"""EP.83. The real car of the first and last shots: a generic five-door compact, nobody's in particular (no badge, no letters, an empty plate),
its running gear, and the house and driveway it stands in front of. Plain numpy meshes in metres at their real size (no Blender).

The car's frame: x across, y along with the nose at -y (toward the lens), z up from the ground, the origin between the axles. The bodywork, its
glass, lamps and fittings are starter_pinion_body's, what is seen through the glass and what carries it starter_pinion_cabin's, the place it
stands in starter_pinion_yard's; here is the list of them, what each is made of, and how the car stands on its springs."""

from __future__ import annotations

import functools
import math

import numpy as np

from benchmarks.muffler_drain.muffler_geom import rot
from benchmarks.turbocharger.turbo_geom import plain

from . import starter_pinion_body as B
from . import starter_pinion_cabin as I
from . import starter_pinion_yard as Y

AT = (40.0, 0.0, 0.0)  # where the driveway stands (metres; the workshop is at the origin)
ENGINE_AT = I.ENGINE_AT
NOSE, TAIL, AXLES, WHEEL_R, TRACK, ARCH, HALF, SILL = B.NOSE, B.TAIL, B.AXLES, B.WHEEL_R, B.TRACK, B.ARCH, B.HALF, B.SILL
TURF, BLADES, turf, WALL_Y = Y.TURF, Y.BLADES, Y.turf, Y.WALL_Y


# ---------------------------------------------------------------- every object


def _trim():
    """What is black, bright or rubber on the body. Slots: 0 plastic, 1 mesh, 2 chrome, 3 the plate, 4 radiator, 5 reflector, 6 zinc, 7 rubber, 8 gloss black, 9 red glass."""
    return B.with_slots([B.grilles(), (*B.rubbers(), 7), (*B.pillars(), 8), (*B.frit(), 0), (*B.cowl(), 0), (*B.roof_things(), 0), *[(m[0], m[1], [7 if k else 0 for k in m[2]]) for m in [B.wipers()]], (*B.tail_lamps(), 9)])


def _outside():
    """The door mirrors and the handles. Slots: 0 paint, 1 black, 2 mirror glass, 3 amber, 4 chrome."""
    h = B.handles()
    return B.with_slots([B.mirrors(), (h[0], h[1], [4 if k == 2 else k for k in h[2]])])


@functools.lru_cache(maxsize=None)
def parts() -> dict:
    """{object: ((V, F, slots), part, materials)}, in metres."""
    P = {
        "Car body": (B.painted(), "car_body", ("car paint", "car panel", "car well", "car seam")), "Car glass": (B.glass(), "car_glass", ("car glass", "car cover")),
        "Car trim": (_trim(), "car_body", ("car black", "car mesh", "car chrome", "car plate", "car radiator", "car reflector", "car zinc", "car rubber", "car gloss", "car tail")),
        "Car lamps": (B.lamps(), "car_body", ("car lamp house", "car lens", "car strip", "car chrome", "car reflector", "car amber", "car satin")), "Car mirrors": (_outside(), "car_body", ("car paint", "car black", "car mirror", "car amber", "car chrome")),
        "Car arches": (B.arch_lips(), "car_body", ("car panel", "car well")), "Car cabin": (I.cabin(), "car_cabin", ("cabin dark", "cabin cloth", "car black", "seat cloth", "car zinc")),
        "Car wheels": (I.wheels(), "car_wheels", ("tyre", "alloy", "car well", "car zinc", "disc steel", "caliper")), "Car frame": (I.frame(), "car_frame", ("frame steel", "frame black", "boot rubber", "car zinc")),
        "Drive": (Y.ground(), "ground", ("asphalt",)), "Lawn": (Y.lawn(), "scenery", ("grass", "kerb", "blades")), "House": (Y.house(), "scenery", Y.HOUSE), "Hedge": (Y.hedge(), "scenery", ("hedge", "hedge heart", "far wall", "far roof")),
    }
    out = {k: ((m if len(m) == 3 else plain(m)), part, mats) for k, (m, part, mats) in P.items()}
    for name, low in (("Car body", 0.10), ("Car wheels", 0.0002)):  # (nothing under the sills, and a tyre stands on the ground, not in it)
        (V, F, slots), part, mats = out[name]
        V = np.array(V, float)
        V[:, 2] = np.maximum(V[:, 2], low)
        out[name] = ((V, F, slots), part, mats)
    return out


def normals(name):
    """The points' own normals where a mesh was cut out of the smooth skin (zero: the mesh's own), or None."""
    return B.normals(name)


BODY = ("Car body", "Car glass", "Car trim", "Car lamps", "Car mirrors", "Car arches", "Car cabin", "Car frame")
YARD = ("Drive", "Lawn", "House", "Hedge")


@functools.lru_cache(maxsize=None)
def verts(name) -> np.ndarray:
    return np.asarray(parts()[name][0][0], float)


def body_matrix(st) -> np.ndarray:
    """The sprung body: st["bob"] (metres up) and st["sway"] (degrees about its length) and st["nod"] (degrees about its width), round a point at axle height."""
    c = np.array([0.0, 0.0, 0.32])
    R = rot("y", math.radians(st["sway"])) @ rot("x", math.radians(st["nod"]))
    m = np.eye(4)
    m[:3, :3] = R
    m[:3, 3] = np.array(AT) + c - R @ c + (0, 0, st["bob"])
    return m


def pose(name, st) -> np.ndarray:
    if name in BODY:
        return body_matrix(st)
    m = np.eye(4)
    m[:3, 3] = AT
    return m


JOINTS = [dict(a="car_wheels", b="ground"), dict(a="car_frame", b="car_wheels", clearance=0.030, why="the suspension's travel: the body rocks on its springs"), dict(a="car_body", b="car_frame"), dict(a="car_glass", b="car_body"), dict(a="car_cabin", b="car_body"), dict(a="engine", b="car_frame"), dict(a="gearbox", b="stand")]
SEATS = [("car_frame", "car_wheels"), ("car_body", "car_wheels"), ("car_body", "car_frame"), ("car_glass", "car_body"), ("car_glass", "car_cabin"), ("car_cabin", "car_body"), ("car_cabin", "car_frame")]  # bolted, welded, bonded in, inside the arch
