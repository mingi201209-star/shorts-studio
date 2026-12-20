"""Illustrative single headlight feed with a chassis return. Interpolate between narrated poses in slow motion."""

import math

R_CORE, R_SLEEVE = 1.35, 2.35  # mm
TRAVEL = R_SLEEVE - R_CORE
SLIT = 0.36  # mm at the first opening, before the tips pull apart


def ease(x):
    u = min(1.0, max(0.0, x))
    return u * u * (3 - 2 * u)


def pose(label, t, word):
    def cue(n, w, width=0.18, advance=0):
        return ease((t - word(n, w) + advance) / width)

    barrier = neck = 0.0
    lamp = heat = wear = gap = offset = flow = bypass = link_light = sparks = drop = 0.0
    if label in ("A1-arc", "I4-loop"):
        lamp = 1 - 0.66 * cue(1, "goes", 0.26) - 0.34 * cue(1, "dark", 0.14)
        sparks = 1 - ease((t - 0.18) / 1.45)
        wear = drop = 1.0
    elif label.startswith("B"):
        lamp = cue(2, "switch", 0.21)
        flow = cue(2, "flows")
    elif label.startswith("C"):
        # Trace the insulating wall on the actual jacket. Its seat never moves.
        barrier = cue(3, "keeps", 0.16)
    elif label.startswith("D"):
        # Jacket edges walk away from the abrasion site as strands become exposed.
        v = t - word(4, "vibration")
        offset = cue(4, "vibration", 0.12) * (0.27 + 0.28 * math.sin(23 * v)) * (1 - cue(4, "bare"))
        wear = 0.32 * cue(4, "rubs", 0.24) + 0.68 * cue(4, "rubs", 1.52)
        # An increasingly thin web still separates copper from the lip.
        breach = cue(4, "touches", 0.19, 0.135)
        drop = 0.52 * wear + 0.48 * breach
        sparks = breach * (1 - cue(4, "touches", 0.65))
    elif label.startswith("E"):
        wear = drop = 1.0
        bypass = 0.56 * cue(5, "short", 0.14) + 0.44 * cue(5, "takes", 0.16)
        flow = 1 + 1.6 * cue(5, "surges", 0.24)
    elif label.startswith("F"):
        drop = bypass = 1.0
        flow = 2.6
        heat = cue(6, "heats", 0.38)
        wear = 1 + cue(6, "melt", 0.48)
    elif label.startswith("G"):
        drop = bypass = 1.0
        flow = 2.6
        wear = 1 + (1 - cue(7, "how", 0.69))
        heat = 1 - cue(7, "how", 0.69) + cue(7, "gets", 0.5)
    elif label.startswith("H"):
        neck = cue(8, "melts", 0.30)
        # Start two frames into the lead-in. A narrow slit is already
        # visible on the nearest frame to "gap". The ends recoil on "breaks".
        gap = SLIT * cue(8, "gap", 0.125, 0.065) + (1.8 - SLIT) * cue(8, "breaks", 0.22)
        link_light = cue(8, "current", 1.3) * (1 - cue(8, "breaks", 0.14))
    elif label.startswith("I1"):
        # Pick up the last filament afterglow as the shot starts, then
        # let it go fully dark on "lose".
        lamp = 0.15 * (1 - cue(9, "lose", 0.51, 0.36))
    elif label.startswith("I2"):
        wear = drop = 1.0
        heat = 0.96 * (1 - cue(9, "save", 0.18))
    elif label.startswith("I3"):
        gap = 1.8
        neck = 1.0
    # Peel the web back while the conductor settles. The last loaded
    # frame still rests on the 0.9 mm flat. The next one clears its
    # shoulder, leaving room for a finite rim outside the contact.
    released = (
        cue(4, "touches", 1.0, 0.414)
        if label.startswith("D")
        else float(label.startswith(("E", "F", "G", "I2")))
    )
    return {
        "released": released,
        "lamp": lamp,
        "barrier": barrier,
        "sag": 3.3 * max(0.0, wear - 1),
        "neck": neck,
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
        if st["clearance"] < 0.002 and st["wear"] < 0.999:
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
