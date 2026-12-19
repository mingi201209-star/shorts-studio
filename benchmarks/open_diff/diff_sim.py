"""The mean of the two wheel rates drives the case. Illustrative slow motion."""

from math import isclose

from . import diff_geom as G


def motion(mode, t):
    rate = 1.65
    bias = G.TRACK / (2 * G.TURN)
    if mode == "ice":
        # The left rear sprays slush. The body stays put against resistance.
        left, right = -13 * t, 0.0
    elif mode in ("turn", "free"):
        left, right = -rate * t * (1 - bias), -rate * t * (1 + bias)
    else:
        left = right = -rate * t
    return dict(left=left, right=right, carrier=(left + right) / 2, spider=(left - right) / 2)


def diff_physics():
    problems = []
    for mode in ("ice", "turn", "straight"):
        p = motion(mode, 1)
        if not isclose(p["carrier"] + p["spider"], p["left"]) or not isclose(
            p["carrier"] - p["spider"], p["right"]
        ):
            problems.append(mode + " lost tooth phase")
    p = motion("turn", 1)
    if not isclose(p["right"] / p["left"], (G.TURN + G.TRACK / 2) / (G.TURN - G.TRACK / 2)):
        problems.append("turn radii")
    lo, hi = G.flank_clearance()
    if not 0 < lo <= hi < 0.0005:
        problems.append("gear flanks cross or lose mesh")
    return {
        "status": "FAIL" if problems else "PASS",
        "problems": problems,
        "min_flank_mm": round(1000 * lo, 3),
        "max_nearest_mm": round(1000 * hi, 3),
    }
