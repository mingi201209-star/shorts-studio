"""Dimensions in mm. The section removes the front of the jacket, retaining the actual contact face underneath."""

from itertools import product

import numpy as np

from benchmarks import hook_gate

from .fuse_sim import R_CORE as R
from .fuse_sim import R_SLEEVE as J

BLADE_CENTRE = 7.2
BLADE_WIDTH = 5.0
NECK = BLADE_CENTRE - BLADE_WIDTH / 2
SPAN = 5.6
EDGE = 2.65
LAMP_Z = 33
BEAM = 24
ARC_Z = -6
MM = 0.001


def bounds(st):
    z = st["clearance"] - J + R
    x = st["offset"]
    stage = st["set"]
    if stage == "lamp":
        return {
            "lamp": (-BEAM, BEAM, -6, 0, LAMP_Z - BEAM, LAMP_Z + BEAM),
            "arc": (-28, 28, -12, -2, ARC_Z - 24, ARC_Z + 23),
        }
    if stage == "fuse":
        return {
            "fuse": (-10, 10, -2.5, 2.5, -13, 8),
            "link": (-NECK, NECK, -0.33, 0.33, -0.37 - 0.56 * st["neck"], 2.4),
        }
    return {
        "wire": (x - SPAN, x + SPAN, -R, R, z - R, z + R),
        "jacket": (x - SPAN, x + SPAN, -J, J, z - J - st["sag"], z + J),
        "edge": (-EDGE, EDGE, -2.4, 2.4, -8, -J),
    }


def marker_targets(verts):
    """Contact line and midpoint of the two tip faces, in world metres."""
    targets = {}
    if "tab" in verts:
        tab = verts["tab"]
        top = tab[tab[:, 2] >= tab[:, 2].max() - 1e-8]
        targets["contact_line"] = (top.min(axis=0) + top.max(axis=0)) / 2
    if "link1" in verts:
        tips = []
        for key in ("link-1", "link1"):
            points = verts[key]
            distance = np.abs(points[:, 0])
            tip = points[distance <= distance.min() + 1e-8]
            tips.append((tip.min(axis=0) + tip.max(axis=0)) / 2)
        targets["neck"] = (tips[0] + tips[1]) / 2
    return targets


def metric(box, visible):
    x0, x1, y0, y1 = box
    return {
        "centre": [540 * (x0 + x1), 960 * (2 - y0 - y1)],
        "size": [1080 * (x1 - x0), 1920 * (y1 - y0)],
        "inside": hook_gate.box_metrics(box)[0],
        "visible": visible,
    }


def prediction(st):
    cam = st["cam"]
    eye = np.asarray(cam["loc"])
    forward = np.subtract(cam["target"], eye)
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, [0, 0, 1])
    right /= np.linalg.norm(right)
    rotation = np.array([right, np.cross(right, forward), forward])
    result = {}
    for name, (a, b, c, d, e, f) in bounds(st).items():
        points = np.array(list(product((a, b), (c, d), (e, f)))) * MM
        xyz = (points - eye) @ rotation.T
        xy = 0.5 + xyz[:, :2] / xyz[:, 2:] * cam["lens"] / 36 * [1, 9 / 16]
        box = [float(q) for q in (xy[:, 0].min(), xy[:, 0].max(), xy[:, 1].min(), xy[:, 1].max())]
        result[name] = metric(box, None)
    return result


# Only structural fixtures can support an island without their own parent.
ANCHORS = ("apron", "rail", "socket")
SEAT_TOL = 0.00003  # 30 micrometres, smaller than two pixels in the macro view
HOT_GAIN = 0.94
CORE_GAIN = 1.12
BARRIER_GAIN = 0.63
MIN_WALL = 0.002  # mm. Keep the bevel from collapsing on the worn rim.


def loaded_seats(st):
    """Direct contact changes only once the last insulating web is gone."""
    if st["set"] == "lamp":
        return [("boot centre" if st["segment"].startswith("B") else "feed", "ear")]
    if st["set"] != "loom":
        return []
    if st["clearance"] <= 1e-7:
        return [("conductor", "tab")]
    prefix = "cover" if st["part"]["name"] == "jacket" else "cut"
    return [(prefix + str(side), "tab") for side in (-1, 1)]


# Longitudinal sampling around the base and bulb of the softened end.
RINGS = (
    0.0,
    0.045,
    0.085,
    0.13,
    0.17,
    0.21,
    0.25,
    0.29,
    0.33,
    0.37,
    0.41,
    0.46,
    0.52,
    0.6,
    0.70,
    0.85,
    1.0,
)


def jacket_point(side, angle, u, outer, wear, clearance, released=0.0):
    """One surface point in mm. The inner radius stays on the copper.

    The abrasion front travels up from below. A narrow continuous web
    carries the load on the lip until the conductor is on it. At high
    temperature a pendant lobe stretches from the same outer mesh.
    """
    import math

    dy, dz = math.cos(angle), math.sin(angle)
    loss = min(1.0, wear)
    melt = max(0.0, wear - 1.0)
    # Abrasion sweeps the lower quadrant only. A narrow web at the
    # bottom bears on the steel while the two shoulders wear away.
    # The lip slides off the tab just before it reaches its minimum thickness.
    under = max(0.0, -dz)
    footprint = max(0.0, min(1.0, (under - 0.24) / 0.46))
    front = max(0.0, min(1.0, (loss - 0.34 * (1 - under)) / 0.60))
    shoulder = min(1.0, abs(dy) / 0.26)
    shoulder *= shoulder * (3 - 2 * shoulder)
    # The residual web retracts along the bottom face.
    # At full release its lip is 1.62 mm from centre, beyond the 0.9 mm
    # half-width of the flat steel. No abraded wall grows back.
    notch = footprint * front * (0.32 + 2 * shoulder + 1.30 * released * (1 - shoulder))
    lip = notch + melt * (0.82 + 0.26 * math.cos(4 * angle + side) + 0.13 * math.sin(7 * angle))
    x = lip + (SPAN - lip) * u
    radius = R
    if outer:
        # Underside abrasion follows the axial rub track. The upper
        # surface and side walls retain their original radii.
        radius = J - (J - R - max(MIN_WALL, clearance)) * under**1.25
    y, z = dy * radius, dz * radius
    if outer and melt and dz < 0:
        # Offset the falling resin toward the viewer, away from the steel.
        centre = 0.25 if side < 0 else 0.29
        q = ((u - centre) / 0.205) ** 2 + ((dy + 0.32144) / 0.285) ** 2
        if q < 1:
            d = (1.0 - q) ** 2
            fall = (3.3 if side < 0 else 1.64) * melt
            # Resin flows from the surviving shoulder into the drop.
            z -= fall * (0.46 * d + 0.54 * d**0.28) + (J + z) * melt * d
            y -= 0.22 * melt * d
            # Surface tension rounds the bulb just below the thin stem.
            x += 0.34 * melt * (u - centre) / 0.205 * d
            y += 0.32 * melt * (dy + 0.32144) / 0.285 * d

    return side * x, y, z
