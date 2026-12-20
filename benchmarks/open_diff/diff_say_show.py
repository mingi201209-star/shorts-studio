"""Read-only EP.71 prediction. Wheel centres are approximate. No visibility guesses."""

from __future__ import annotations

import json
import math

import numpy as np

from benchmarks.say_show import claim, drawn_rate, project, say_show

from . import diff_geom as G
from . import diff_timeline as tl

LINES = [b["narration_en"] for b in tl._audio()["beats"]]
WHEELS = ("left", "right")
GEARS = ("right gear", "left gear")
SPIDER = ("spider",)
TRACKING = {"G1-pin", "G2-speeds", "H2-torque"}

# Freeze the stage-one diagnostic and its controls. Report other script gaps separately
# through coverage, including the empty running-track analogy.
CLAIMS = [
    claim(1, "driving", "contrast", WHEELS, stopped=True),
    claim(1, "spinning", "contrast", WHEELS, stopped=True, card="ONLY ONE?"),
    claim(2, "together", "visible", ("coupling",), card="LOCKED"),
    claim(2, "travels", "trail_compare", ("outside", "inside"), card="LONG WAY"),
    claim(2, "farther", "trail_compare", ("outside", "inside")),
    claim(2, "scrub", "slip", ("left",), card="SCRUB"),
    claim(3, "turn", "contrast", ("right", "left"), card="FREE"),
    claim(3, "drive", "exempt", (), why="Question introducing the cutaway"),
    claim(4, "split", "event", ("axle",), key="gap_m", card="SPLIT"),
    claim(4, "gear", "visible", ("left gear",), k=2, card="SIDE GEAR"),
    claim(4, "connects", "visible", ("axle",), card="CONNECT?"),
    claim(5, "spider", "visible", SPIDER, card="SPIDER GEAR"),
    claim(5, "mesh", "mark", GEARS, mark="ring"),
    claim(5, "both", "mark", GEARS, mark="ring"),
    claim(5, "carry", "orbit", SPIDER, card="CARRY IT?"),
    claim(6, "carrier", "visible", ("cage",), card="CARRIER"),
    claim(6, "sweeps", "orbit", SPIDER),
    claim(6, "driving", "together", WHEELS, card="TOGETHER"),
    claim(6, "together", "together", WHEELS),
    claim(6, "turn", "exempt", (), why="Question leading to the turning case"),
    claim(7, "spins", "spin", SPIDER, frame="carrier", card="SPIN + ORBIT"),
    claim(7, "spins", "orbit", SPIDER, card="SPIN + ORBIT"),
    claim(7, "speeds", "rate_change", GEARS, card="FAST + SLOW"),
    claim(7, "speeds", "truth", GEARS),
    claim(7, "slows", "rate_change", GEARS),
    claim(8, "ice", "visible", ("left",), card="ICE"),
    claim(8, "same", "truth", GEARS),
    claim(8, "tiny", "mark", GEARS, mark="arrow"),
    claim(8, "torque", "mark", GEARS, mark="arrow", card="EQUAL TORQUE"),
    claim(8, "spins", "contrast", WHEELS, stopped=True, card="ONE SPINS"),
    claim(8, "parked", "stuck", ("left",), card="PARKED"),
    claim(9, "open", "visible", ("cage",), card="OPEN DIFF"),
]


def _disc(cam, centre, normal, radius, depth=0):
    # Minor and major diameter of the projected face. Include the barrel for solid hardware.
    v = np.subtract(cam["loc"], centre)
    distance = np.linalg.norm(v)
    face = abs(float(np.dot(v, normal))) / distance
    scale = 30 * cam["lens"] / distance
    x, y = project(cam, centre)
    w, h = (
        scale * (2 * radius * face + depth * math.sqrt(max(0.0, 1 - face**2))),
        scale * 2 * radius,
    )
    return _bounds((x, y), w, h, face)


def _bounds(centre, w, h, face):
    x, y = centre

    def share(p, length, limit):
        return max(0, min(p + length / 2, limit) - max(p - length / 2, 0)) / length

    return {
        "centre": (x, y),
        "size": (w, h),
        "face": face,
        "visible": None,
        "inside": share(x, w, 1080) * share(y, h, 1920),
    }


def _tracked(s):
    return s["carrier"] if s["segment"] in TRACKING else 0.0


def _pose(s, side):
    # diff_set.orient rotates the whole support about X before spinning the pinion about local Z.
    return s[side] - _tracked(s)


def _rotation(angle, axis):
    c, s = math.cos(angle), math.sin(angle)
    if axis == "X":
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def _paths(s, row):
    # diff_set.lot builds both full strips once. Their material length never changes.
    for sign, name in ((1, "outside"), (-1, "inside")):
        r = G.TURN + sign * G.TRACK / 2
        row["objects"][name] = row["objects"]["right" if sign == 1 else "left"]
        row["trails"][name] = {
            "m": r * 1.19,
            "px": r * 1.19 * 30 * s["cam"]["lens"] / math.dist(s["cam"]["loc"], s["cam"]["target"]),
        }


def show_state(f):
    s = tl.frame_state(f)
    # One-sided differences never cross a cut. Angles in the timeline are unwrapped radians.
    g = f - 1 if f and tl.frame_state(f - 1)["segment"] == s["segment"] else f + 1
    prev = tl.frame_state(g)

    def rate(a, b):
        return math.degrees(a - b) * tl.FPS / (f - g)

    cam, stage = s["cam"], s["set"]
    row = {k: s[k] for k in ("frame", "t", "segment")}
    objects = {}
    row.update(objects=objects, trails={}, state={}, marks=[])
    if stage == "track":
        return row
    if stage == "solid":
        objects["coupling"] = _disc(cam, (0, 0, 0), (1, 0, 0), 0.05, 0.072)
        return row
    if stage in ("split", "sides"):
        # The paired assembly includes its seated bevels in sides, bare shafts in split.
        radius = G.OUTER / math.sqrt(2) if stage == "sides" else G.SHAFT
        objects["axle"] = _disc(cam, (0, 0, 0), (1, 0, 0), radius, 0.23)
        row["state"]["gap_m"] = 2 * 0.025  # turned journals already start 25 mm off centre
        if stage == "split":
            return row
    wheel = stage == "lot"
    for sign, side in ((-1, "left"), (1, "right")):
        # In the lot the camera rides the car. Work in its local frame.
        centre = (sign * G.TRACK / 2, -1.45, G.RADIUS) if wheel else (sign * 0.042, 0, 0)
        radius = G.RADIUS if wheel else G.OUTER / math.sqrt(2)
        theta = _pose(s, side)
        obj = _disc(cam, centre, (1, 0, 0), radius, 0 if wheel else G.BACK - 0.032)
        if wheel:
            # Axis-aligned extent of the rim, including foreshortening on a high view.
            points = [
                project(
                    cam,
                    (
                        centre[0],
                        centre[1] + radius * math.cos(j * math.pi / 12),
                        centre[2] + radius * math.sin(j * math.pi / 12),
                    ),
                )
                for j in range(24)
            ]
            obj = _bounds(obj["centre"], *np.ptp(points, axis=0), obj["face"])
        r = radius * 0.75
        obj.update(
            marker=project(
                cam, (centre[0], centre[1] + r * math.cos(theta), centre[2] + r * math.sin(theta))
            ),
            drawn_rate=drawn_rate(
                _rotation(_pose(prev, side), "X"),
                _rotation(theta, "X"),
                (1, 0, 0),
                tl.FPS / (f - g),
            ),
            true_rate=rate(s[side], prev[side]),
        )
        objects[side if wheel else side + " gear"] = obj
    if wheel:
        if s["mode"] == "locked":
            _paths(s, row)
            row["state"]["slip"] = G.TRACK / (2 * G.TURN)
        if s["mode"] == "ice":
            row["state"]["body_px_s"] = 0.0
        return row
    if stage in ("unit", "cross"):
        a = _pose(s, "carrier")
        normal = np.array([0, -math.sin(a), math.cos(a)])
        centre = 0.044 * normal
        spider = _disc(cam, centre, normal, G.OUTER / math.sqrt(2), G.BACK - 0.032)
        b = s["spider"] + G.PITCH / 2
        radial = np.array([math.cos(b), math.sin(b) * math.cos(a), math.sin(b) * math.sin(a)])
        old = _rotation(_pose(prev, "carrier"), "X")
        new = _rotation(a, "X")
        spider.update(
            axis=project(cam, (0, 0, 0)),
            marker=project(cam, centre + 0.035 * radial),
            drawn_rate=drawn_rate(
                old @ _rotation(prev["spider"] + G.PITCH / 2, "Z"),
                new @ _rotation(b, "Z"),
                (0, 0, 1),
                tl.FPS / (f - g),
                parent_previous=old,
                parent_current=new,
            ),
            true_rate=rate(s["spider"], prev["spider"]),
        )
        objects["spider"] = spider
        if stage == "unit" and s["segment"] != "G1-pin":
            objects["cage"] = _disc(cam, (0, 0, 0), (1, 0, 0), 0.063, 2 * G.BACK)
    for it in s["fx"]["draw"]:
        if it["on"] == "mesh" and it["progress"]:
            row["marks"].append(
                {"kind": "ring", "on": "right gear", "since": s["t"] - it["age"], "size": 228}
            )
    if s["segment"] == "H2-torque":
        row["marks"] = [
            {"kind": "arrow", "on": name, "since": s["t"] - s["card_age"], "size": 206}
            for name in GEARS
        ]
    return row


def rows():
    return [show_state(f) for f in range(tl.frame_count())]


def predict():
    return say_show(CLAIMS, rows(), tl, LINES, tl.cards(), tl.FPS)


if __name__ == "__main__":
    print(json.dumps(predict(), indent=2))
