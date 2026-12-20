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
            "link": (-NECK, NECK, -0.33, 0.33, -0.37, 2.4),
        }
    return {
        "wire": (x - SPAN, x + SPAN, -R, R, z - R, z + R),
        "jacket": (x - SPAN, x + SPAN, -J, J, z - J, z + J),
        "edge": (-EDGE, EDGE, -2.4, 2.4, -8, -J),
    }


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
