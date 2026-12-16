"""EP.67 set (Blender): the rig that turns, the car that slips into the gap, and the crash (the trailer's tandem on the car's hood).

- The rig: EP.62's (wheel_off.rig: a white 53 ft van behind a red sleeper tractor), its tractor and trailer placed apart each frame
  from turn_sim (each at its own heading: the trailer pivots on the kingpin), the steer wheels turned to the path (Ackermann: each
  square to the line from the turn's centre), every wheel rolled by the distance its own contact point has travelled. A "WIDE RIGHT
  TURNS" sign on the trailer's left rear door.
- The car: the pinned CC0 sedan (scaled 0.85), deep blue metallic.
- The crash (frame 1 and the shots that lead to it): the trailer's right tandem up on the car's hood, the hood and the front end
  crushed under the duals (the sheet bent down round each tyre's tread and creased round the dent), the windshield cracked, the
  car's front pressed down on its springs, the trailer rolled onto its left duals.

Parts: car, car_wheel, glass, sign (the rest are the rig's own: trailer, tractor, glass, lamp, flap, susp, frame and the wheel ends')."""
from __future__ import annotations

import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from benchmarks.doorhandle import door_real as R
from benchmarks.fuel_breakaway import fuel_set as FS
from benchmarks.wheel_off import rig as RG
from benchmarks.wheel_off import wheel_set as S
from benchmarks.wide_turn import turn_geom as G
from benchmarks.wide_turn import turn_sim as TS

DEEP_BLUE = (0.010, 0.028, 0.095)
STEER_ENDS = ("steerL", "steerR")


def _rx(a: float) -> Matrix:
    return Matrix.Rotation(a, 4, "X")


def _rz(a: float) -> Matrix:
    return Matrix.Rotation(a, 4, "Z")


def car(source) -> dict:
    """Open the car's file (first: it replaces the scene) and paint it."""
    C = FS.car_load(source)
    paint = bpy.data.materials.get("blue")
    if paint is None:
        raise ValueError("missing the CC0 car's body material")
    b = paint.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*DEEP_BLUE, 1)
    b.inputs["Metallic"].default_value = 0.55
    b.inputs["Roughness"].default_value = 0.32
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.04
    black = bpy.data.materials.get("black")
    for o in C["root"].children_recursive:
        if o.type != "MESH":
            continue
        if o.name.startswith(("Grille bar", "Blank registration panel")) and black is not None:
            o.data.materials[0] = black
        o["part"] = "car_wheel" if o.name.startswith(("Front_", "Rear_")) else "car"
        if "glass" in o.name or "windscreen" in o.name:
            o["part"] = "glass"
    C["body"] = next(o for o in C["root"].children_recursive if o.name == "Coachwork lower body")
    C["windscreen"] = next(o for o in C["root"].children_recursive if o.name == "Front windscreen")
    return C


# ------------------------------------------------------------------------------------------------ the rig

def rig(M) -> dict:
    """EP.62's rig, its tractor and trailer under the rig's root at the origin (both placed in road coordinates each frame)."""
    r = RG.rig(M, indicators=False)
    r["root"].matrix_basis = Matrix.Identity(4)
    for e in r["ends"].values():
        e["root"].rotation_mode = "QUATERNION"
        e["spin"].rotation_mode = "QUATERNION"
        e["mb0"] = e["root"].matrix_basis.copy()
    r["trailer"]["root"].rotation_mode = "QUATERNION"
    r["tractor"]["root"].rotation_mode = "QUATERNION"
    return r


def ackermann(fl: dict, i: int) -> tuple[float, float]:
    """The left and right steer angles (radians, + to the right) at sample i: the steer axle's centre moves along the path's
    tangent, the drive tandem's centre along the tractor's heading, so the turn's centre is where the two normals meet; each wheel
    is square to the line from it."""
    h1 = fl["h1"][i]
    hp = fl["hF"][i]
    d = (hp - h1 + math.pi) % (2 * math.pi) - math.pi          # the centre's steer angle
    if abs(d) < 1e-5:
        return 0.0, 0.0
    R_rear = G.L1 / math.tan(d)                                # the turn's centre, across from the drive tandem (+: to the right)
    left = math.atan(G.L1 / (R_rear + G.STEER_X))
    right = math.atan(G.L1 / (R_rear - G.STEER_X))
    return left, right


def wheel_distance(fl: dict, i: int, unit: str, x: float, y: float) -> float:
    """How far the contact point at (x, y) in a unit's frame ("tractor": from the steer axle; "trailer": from the rear doors) has
    rolled by sample i (its path length, signed by the unit's heading), cached per path."""
    key = (unit, round(x, 3), round(y, 3))
    cache = fl.setdefault("_roll", {})
    if key not in cache:
        n = len(fl["s"])
        if unit == "tractor":
            P = np.array([TS.to_road(fl["F"][k], fl["h1"][k], [(x, y)])[0] for k in range(n)])
            hh = fl["h1"]
        else:
            P = np.array([TS.to_road(*TS.trailer_origin(fl, k), [(x, y)])[0] for k in range(n)])
            hh = fl["h2"]
        dP = np.diff(P, axis=0)
        fwd = np.stack([np.sin(hh[1:]), np.cos(hh[1:])], -1)
        cache[key] = np.concatenate([[0.0], np.cumsum((dP * fwd).sum(-1))])
    return float(cache[key][i])


END_SPOTS = {}                                                 # end name -> (unit, x, y) of its contact point


def _end_spot(name: str) -> tuple[str, float, float]:
    if name not in END_SPOTS:
        side = -1.0 if name.endswith("L") else 1.0
        if name.startswith("steer"):
            END_SPOTS[name] = ("tractor", side * G.STEER_X, 0.0)
        elif name.startswith("drive"):
            k = int(name[5]) - 1
            from benchmarks.wheel_off import wheel_geom as g
            END_SPOTS[name] = ("tractor", side * 0.98, g.AX_DRIVE[k])
        else:
            k = int(name[7]) - 1
            from benchmarks.wheel_off import wheel_geom as g
            END_SPOTS[name] = ("trailer", side * 0.98, sorted(g.AX_TRAILER, reverse=True)[k])
    return END_SPOTS[name]


def place_rig(r: dict, fl: dict, i: int, lift: dict | None = None) -> dict:
    """The tractor and the trailer at sample i of path fl; lift (the crash) raises and rolls the trailer and its tandem's ends:
    {"trailer": 4x4 extra transform in the trailer's frame, "ends": {name: z raise}}."""
    o2, h2 = TS.trailer_origin(fl, i)
    F, h1 = TS.tractor_origin(fl, i)
    extra = (lift or {}).get("trailer", Matrix.Identity(4))
    r["trailer"]["root"].matrix_basis = Matrix.Translation((o2[0], o2[1], 0.0)) @ _rz(-h2) @ extra
    r["tractor"]["root"].matrix_basis = Matrix.Translation((F[0], F[1], 0.0)) @ _rz(-h1)
    dl, dr = ackermann(fl, i)
    raises = (lift or {}).get("ends", {})
    for name, e in r["ends"].items():
        unit, x, y = _end_spot(name)
        dist = wheel_distance(fl, i, unit, x, y)
        roll = dist / G.R_LOADED
        e["spin"].matrix_basis = _rx(roll if name.endswith("L") else -roll)
        mb = e["mb0"]
        if name in STEER_ENDS:
            d = dl if name.endswith("L") else dr
            t = mb.to_translation()
            mb = Matrix.Translation(t) @ _rz(-d) @ Matrix.Translation(-t) @ mb
        if name in raises:
            mb = Matrix.Translation((0.0, 0.0, raises[name])) @ mb
        e["root"].matrix_basis = mb
    return {"h1": h1, "h2": h2, "steer": (dl, dr), "F": F, "o2": o2}


def place_car(C: dict, x: float, y: float, h: float, z: float = 0.0, extra: Matrix | None = None) -> None:
    """The car's reference point at road (x, y) heading h (clockwise from north)."""
    C["root"].matrix_basis = Matrix.Translation((x, y, z)) @ _rz(-h) @ (extra or Matrix.Identity(4))
