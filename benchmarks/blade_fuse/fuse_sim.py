"""Illustrative single headlight feed with a chassis return. Interpolate between narrated poses in slow motion."""

import math

R_CORE, R_SLEEVE = 1.35, 2.35  # mm
TRAVEL = R_SLEEVE - R_CORE


def ease(x):
    u = min(1.0, max(0.0, x))
    return u * u * (3 - 2 * u)


def pose(label, t, word):
    def cue(n, w, width=0.18, advance=0):
        return ease((t - word(n, w) + advance) / width)

    lamp = heat = wear = gap = offset = flow = bypass = link_light = sparks = drop = 0.0
    if label in ("A1-arc", "I4-loop"):
        lamp = 1 - 0.66 * cue(1, "goes", 0.26) - 0.34 * cue(1, "dark", 0.14)
        sparks = 1 - ease((t - 0.18) / 1.45)
        wear = drop = 1.0
    elif label.startswith("B"):
        lamp = cue(2, "switch", 0.21)
        flow = cue(2, "flows")
    elif label.startswith("C"):
        # Settle on the lip without bringing the conductor into contact.
        drop = -0.94 * (1 - cue(3, "keeps", 0.17))
    elif label.startswith("D"):
        # Jacket edges walk away from the abrasion site as strands become exposed.
        v = t - word(4, "vibration")
        offset = cue(4, "vibration", 0.12) * (0.27 + 0.23 * math.sin(23 * v)) * (1 - cue(4, "bare"))
        wear = 0.32 * cue(4, "rubs", 0.24) + 0.68 * cue(4, "rubs", 1.52)
        drop = cue(4, "touches", 0.29, 0.22)
        sparks = drop * (1 - cue(4, "touches", 0.65))
    elif label.startswith("E"):
        wear = drop = 1.0
        bypass = cue(5, "takes")
        flow = 1 + 1.6 * cue(5, "surges", 0.24)
    elif label.startswith("F"):
        drop = 1.0
        heat = cue(6, "heats", 0.38)
        wear = 1 + cue(6, "melt", 0.62)
    elif label.startswith("G"):
        drop = 1.0
        wear = 1 + (1 - cue(7, "how", 0.69))
        heat = 1 - cue(7, "how", 0.69) + cue(7, "gets", 0.5)
    elif label.startswith("H"):
        gap = 1.8 * cue(8, "melts", 0.58)
        link_light = cue(8, "current", 1.3) * (1 - cue(8, "breaks", 0.14))
    elif label.startswith("I1"):
        lamp = 1 - cue(9, "lose", 0.14)
    elif label.startswith("I2"):
        wear = drop = 1.0
        heat = 0.27 * (1 - cue(9, "save", 0.18))
    elif label.startswith("I3"):
        gap = 1.8
    return {
        "lamp": lamp,
        "wear": wear,
        "heat": heat,
        "gap": gap,
        "flow": flow,
        "bypass": bypass,
        "link_light": link_light,
        "offset": offset,
        "clearance": TRAVEL * (1 - drop),
        "sparks": sparks,
    }


def fuse_physics():
    # Example only, not a manufacturer's trip curve. Resistances in ohms.
    source, lead, bulb, fault = 12.0, 0.045, 2.9, 0.025
    normal = source / (lead + bulb)
    short = source / (lead + 1 / (1 / bulb + 1 / fault))
    ratio = (short / normal) ** 2
    problems = []
    if not (short > normal and bulb / (fault + bulb) > 0.5 and ratio > 1):
        problems.append("fault path must dominate, raising feed losses")
    from . import fuse_timeline as tl

    for f in range(tl.frame_count()):
        st = tl.frame_state(f)
        if st["clearance"] < TRAVEL and st["wear"] < 0.999:
            problems.append(f"{f} exposed conductor required before contact")
        if st["gap"] > 1.81 or min(st["gap"], st["clearance"]) < 0:
            problems.append(f"{f} impossible metal separation")
    return {
        "status": "FAIL" if problems else "PASS",
        "problems": problems,
        "normal_A": normal,
        "short_A": short,
        "lead_heat_ratio": ratio,
    }
