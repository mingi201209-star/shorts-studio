"""EP.61 timeline: why you never open a hot radiator cap. ~55 s, one chain (problem -> fix -> new problem -> fix), frame 1 at the
event's peak (the cap blown off, the coolant's geyser and its steam), a card from frame 0 and the voice at once, and a last shot that
runs into the first frame (the loop).

Cut the way a person edits a Short: the opening held in slow motion, a flash cut to an instant replay of the pop, a freeze frame with
a punch-in on "weird part", a rewind that sucks the geyser back into the neck and drops the cap back on, camera shakes at each pop, a
hand-held drift, zoom and whip transitions between the bay, the engine cut open and the cap cut in half, hand-drawn circles and amber
traces over the parts, and word-by-word captions (assembly).

Lines and shots:
1. Open this cap on a hot engine, | and boiling coolant shoots out like a geyser. | Weird part? | A second ago, it wasn't even boiling.
   A1 (held) the hood up, the green geyser and its steam ("WHY THE GEYSER?").  A2 the replay, low and close: the cap pops off.
   A3 a freeze, punching in ("WEIRD PART?").  A4 a rewind: the geyser back into the neck, the cap back on it; calm ("NOT BOILING").
2. Engines make huge heat, | so they're cooled with water: | it flows through the engine, then the radiator, | where air carries
   the heat away.
   B1 the engine cut open, firing ("HUGE HEAT").  B2 the water round the cylinder, traced ("WATER").  B3 the bay from above, the
   coolant's path traced along the hoses and the radiator.  B4 air rushing through the radiator, blue in and orange out ("AIR").
3. But water boils at 212 degrees, | and a hot engine pushes its coolant right up against that.
   C1 bubbles start on the cylinder's wall ("212°F").  C2 the engine working hard.  C3 the water seething.
4. So the cap seals it shut. | As it heats up, pressure builds, | and under pressure, water won't boil | until about 250 degrees.
   D1 the cap cut in half: its seal, circled ("SEALED").  D2 the pressure pushing up on the valve ("PRESSURE").  D3 the bubbles
   shrink away.  D4 the water hotter, still liquid ("250°F").
5. That's the trick: | it gets hotter than boiling water, yet stays liquid. | Pop the cap, the pressure's gone, | and it boils all
   at once.
   E1 the cap holding the pressure.  E2 the hot water, no bubbles ("HOTTER", "STAYS LIQUID").  E3 the cap lifts off, the pressure
   gone ("PRESSURE GONE").  E4 the reveal: the whole jacket flashes to bubbles at once.
6. Then winter brings the opposite problem: | water freezes, expands, | and can crack the engine itself.
   F1 the car in the snow ("WINTER").  F2 the water freezing in the jacket ("EXPANDS 9%").  F3 the block's wall cracks ("CRACK").
7. So the coolant is half antifreeze: | it stays liquid far below freezing, | and it raises the boiling point even more.
   G1 green antifreeze poured into the neck ("50/50").  G2 green and cold, still liquid ("-34°F").  G3 green and hot ("265°F").
8. Which is why you never open it hot. | Wait until it cools, | because this little cap is holding back a geyser.
   H1 the cap on the neck, circled ("NEVER HOT").  H2 the cap cut in half, its pressure easing as it cools ("WAIT").  H3 close on the
   cap, pulling back to the opening's view as it pops: the last frame runs into the first.

The eruption's time (cap_sim, seconds after the pop; at or below 0 the cap is on and all is calm) and the cutaways' values are mapped
from film time through knots (monotone cubic: speed ramps, a rewind, a freeze), so nothing jumps. The hand-held drift is periodic over
the film, so the loop has no seam."""
from __future__ import annotations

import functools
import json
import math
from pathlib import Path

import numpy as np

FPS = 24
ROOT = Path(__file__).resolve().parents[2]
AUDIO_DIR = ROOT / "examples/episodes/ep61-audio"
STUDIO = (30.0, 0.0, 1.0)              # cap_geom.STUDIO (the engine section: the cylinder's axis, the block's bottom)
CAPCUT = (30.0, 1.4, 1.25)             # cap_geom.CAPCUT (the cap section: the neck's axis at the seat)
NECK = (0.3575, 1.698, 0.675)          # cap_geom.NECK_C and SEAT_Z (the bay's filler neck; a test checks these against cap_geom)
JACKET = (0.0535, 0.0735, 0.108, 0.2255)   # cap_geom.LINER_RO, JACKET_RO, JACKET_Z: the water jacket's ring in the section
SHUTTER = 0.5 / FPS                    # a 180-degree shutter (film s): the droplets' streaks scale with the slow motion

WATER = (0.10, 0.42, 1.0)              # the coolant's colour in the cutaways: water, water past boiling, antifreeze
HOT = (1.0, 0.36, 0.05)
GREEN = (0.15, 0.85, 0.25)

CARDS = [("WHY THE GEYSER?", 0.0, (1, "shoots")), ("WEIRD PART?", (1, "weird"), (1, "a", 3)), ("NOT BOILING", (1, "wasn't"), (2,)),
         ("HUGE HEAT", (2, "huge"), (2, "so")), ("WATER", (2, "water"), (2, "it")), ("AIR", (2, "air"), (3,)),
         ("212°F", (3, "212"), (3, "and")), ("SEALED", (4, "seals"), (4, "as")), ("PRESSURE", (4, "pressure"), (4, "and")),
         ("250°F", (4, "250"), (5,)), ("HOTTER", (5, "hotter"), (5, "yet")), ("STAYS LIQUID", (5, "yet"), (5, "pop")),
         ("PRESSURE GONE", (5, "pressure's"), (5, "and")), ("WINTER", (6, "winter"), (6, "water")),
         ("EXPANDS 9%", (6, "expands"), (6, "and")), ("CRACK", (6, "crack"), (7,)), ("50/50", (7, "half"), (7, "it")),
         ("-34°F", (7, "far"), (7, "and")), ("265°F", (7, "boiling"), (8,)), ("NEVER HOT", (8, "never"), (8, "wait")),
         ("WAIT", (8, "wait"), (8, "because"))]
REVEAL = "E4-flash"


def W(line: int, word: str, k: int = 1, off: float = 0.0) -> tuple:
    """A moment tied to a spoken word: its start in the film (+ off seconds)."""
    return ("w", line, word, k, off)


def cam(loc, target, lens, roll=0.0, fstop=0.0) -> dict:
    return {"loc": tuple(float(v) for v in loc), "target": tuple(float(v) for v in target), "lens": float(lens), "roll": float(roll),
            "fstop": float(fstop)}


def push(c: dict, k: float = 0.08, lens: float = 3.0) -> dict:
    """The camera k of the way to its target, with a longer lens: a slow push in."""
    loc = tuple(a + (b - a) * k for a, b in zip(c["loc"], c["target"]))
    return cam(loc, c["target"], c["lens"] + lens, c["roll"], c["fstop"])


def E(dx, dy, dz) -> tuple:
    """A point in the engine section's studio, from the cylinder's axis at the block's bottom."""
    return (STUDIO[0] + dx, STUDIO[1] + dy, STUDIO[2] + dz)


def K(dx, dy, dz) -> tuple:
    """A point in the cap section's studio, from the neck's axis at the seat."""
    return (CAPCUT[0] + dx, CAPCUT[1] + dy, CAPCUT[2] + dz)


CAP = {"name": "radiator cap", "groups": ["cap"]}
CYL = {"name": "cylinder", "groups": ["piston", "liner"]}
JKT = {"name": "water jacket", "groups": [], "boxes": [[E(0.0, 0.0535, 0.108), E(0.012, 0.0735, 0.2255)],
                                                       [E(0.0, -0.0735, 0.108), E(0.012, -0.0535, 0.2255)]]}
RAD = {"name": "radiator and hoses", "groups": ["radiator", "hose"]}
HOSES = {"name": "upper radiator hose", "groups": [], "objects": ["Upper hose"]}   # (from above
# the radiator hides under its support, the lower hose under the engine: the upper hose carries the hot coolant to the radiator)
RADIATOR = {"name": "radiator", "groups": ["radiator"]}
POURP = {"name": "antifreeze jug and filler neck", "groups": ["jug", "neck"]}
VALVE = {"name": "pressure valve", "groups": ["valve"]}
CAPSEC = {"name": "radiator cap", "groups": ["capcut_cap"]}
# one side of the jacket (a close-up's part: the passage in the cut) and the block's wall outside it, as boxes in the studio
JKT_L = {"name": "water jacket", "groups": [], "box": [E(0.0, 0.0535, 0.108), E(0.012, 0.0735, 0.2255)]}
JKT_R = {"name": "water jacket", "groups": [], "box": [E(0.0, -0.0735, 0.108), E(0.012, -0.0535, 0.2255)]}
WALL = {"name": "engine block", "groups": [], "box": [E(0.0, 0.0735, 0.150), E(0.004, 0.104, 0.226)]}

# the bay (world: the car's frame, nose +y, its right +x)
O_A1 = cam((1.00, 2.70, 1.00), (0.40, 1.72, 1.26), 30.0)        # the opening: the front right, eye level, close: the plume fills it
A1_END = cam((0.975, 2.66, 1.0), (0.40, 1.72, 1.27), 31.0)
A2_CAM = cam((0.12, 2.42, 1.0), (0.37, 1.70, 0.93), 30.0)        # the replay: low on the left, close
A2_END = cam((0.13, 2.40, 1.0), (0.37, 1.70, 0.95), 31.0)
A3_END = cam((0.24, 2.10, 1.0), (0.37, 1.70, 0.98), 40.0)
CAP_CU = cam((0.52, 1.92, 1.02), (NECK[0], NECK[1], NECK[2] + 0.012), 100.0, fstop=8.0)   # the cap from above the front right
CAP_CU2 = cam((0.515, 1.913, 1.012), (NECK[0], NECK[1], NECK[2] + 0.011), 106.0, fstop=8.0)   # (the bay behind it soft)
TOP = cam((0.08, 2.52, 1.52), (0.0, 1.50, 0.50), 33.0)           # the bay from above the front
HOSE_CAM = cam((-0.62, 1.45, 1.30), (-0.36, 1.62, 0.62), 36.0)   # down on the upper hose from over the left fender
AIR = cam((1.05, 2.75, 1.10), (0.0, 1.85, 0.62), 30.0)           # the nose 3/4: air in at the grille, warm air up out of the bay
POUR = cam((0.04, 2.10, 1.16), (0.23, 1.60, 0.82), 27.0, fstop=5.6)   # the antifreeze into the neck, from above the front left
POUR_END = cam((0.05, 2.08, 1.14), (0.23, 1.60, 0.82), 29.0, fstop=5.6)   # (the whole jug and the neck; the prop rod off to the right)
SNOW = cam((2.2, 4.4, 1.15), (0.0, 0.4, 0.75), 30.0)             # the winter car
# the engine section (the cut faces -x: the cameras stand at x < 30 looking +x)
# each shot its own angle: the 3/4 views show the cut's depth, the close-ups the jacket's boiling; each pushes in a little
# (screen left is +y: the cameras look +x)


EB1 = cam(E(-0.42, -0.30, 0.20), E(0.0, 0.0, 0.20), 55.0)         # the cylinder from the left, low: the burn
EB2 = cam(E(-0.40, 0.30, 0.34), E(0.0, 0.02, 0.17), 55.0)         # the jacket round the cylinder, from the right, high
EC1 = cam(E(-0.17, 0.10, 0.19), E(0.0, 0.064, 0.165), 58.0)       # close on the left jacket: the first bubbles
EC2 = cam(E(-0.30, -0.18, 0.10), E(0.0, 0.0, 0.17), 50.0)         # the hot cylinder from below on the left
EC3 = cam(E(-0.40, 0.05, 0.28), E(0.0, 0.0, 0.165), 60.0)         # both jackets seething, from above the front
ED3 = cam(E(-0.17, -0.11, 0.17), E(0.0, -0.064, 0.165), 58.0)     # close on the right jacket: the boiling stops
ED4 = cam(E(-0.36, 0.26, 0.36), E(0.0, 0.0, 0.18), 55.0)          # 3/4 high from the right: the coolant turns hot
EE2 = cam(E(-0.38, -0.30, 0.08), E(0.0, 0.0, 0.17), 55.0)         # low from the left: hotter, still liquid
EE4 = cam(E(-0.55, 0.0, 0.22), E(0.0, 0.0, 0.17), 50.0)           # the reveal: square on, the whole jacket flashes
EF2 = cam(E(-0.15, 0.12, 0.30), E(0.0, 0.064, 0.17), 55.0)        # from above, close: the ice grows from the outer wall
EF3 = cam(E(-0.20, 0.17, 0.21), E(0.0, 0.088, 0.19), 70.0)        # the wall between the jacket and the outside: the crack
EG2 = cam(E(-0.40, -0.28, 0.34), E(0.0, 0.0, 0.17), 55.0)         # antifreeze, cold: high from the left
EG3 = cam(E(-0.38, 0.30, 0.10), E(0.0, 0.0, 0.17), 55.0)          # antifreeze, hot: low from the right
# the cap section (its cut faces -x)
CC_WIDE = cam(K(-0.20, -0.06, 0.03), K(0.0, 0.0, -0.012), 75.0)
CC_MID = cam(K(-0.16, -0.05, 0.03), K(0.0, 0.0, -0.010), 80.0)
CC_VALVE = cam(K(-0.12, -0.05, -0.005), K(0.0, 0.0, -0.012), 90.0)     # the valve from a little below
CC_RIGHT = cam(K(-0.19, 0.07, 0.04), K(0.0, 0.0, -0.012), 75.0)       # from the other side, higher
CC_LOW = cam(K(-0.19, -0.02, -0.01), K(0.0, 0.0, -0.006), 72.0)       # square on, low: the cap lifts off its seal
CC_TOP = cam(K(-0.15, -0.06, 0.08), K(0.0, 0.0, -0.012), 75.0)        # from above: the pressure eases

DRIFT = 0.22                            # degrees: the hand-held camera's slow wander in the bay
STUDIO_DRIFT = 0.07
JACKET_OUTLINE = [[E(-0.001, s * JACKET[0], JACKET[2]), E(-0.001, s * JACKET[1], JACKET[2]), E(-0.001, s * JACKET[1], JACKET[3]),
                   E(-0.001, s * JACKET[0], JACKET[3]), E(-0.001, s * JACKET[0], JACKET[2])] for s in (-1, 1)]
AIR_IN = [[(x, 2.75 - 0.67 * u, z + 0.03 * math.sin(math.pi * u)) for u in np.linspace(0.0, 1.0, 9)]
          for x, z in ((-0.24, 0.40), (0.0, 0.50), (0.24, 0.42))]
AIR_OUT = [[(x + 0.04 * u, 1.55 - 0.32 * u * u, 0.80 + 0.45 * u) for u in np.linspace(0.0, 1.0, 9)] for x in (-0.20, 0.05, 0.30)]
CAP_LR = [(NECK[0] + 0.045, NECK[1] - 0.02, NECK[2] + 0.004), (NECK[0] - 0.045, NECK[1] + 0.02, NECK[2] + 0.004)]
CRACK_LINE = [[E(-0.001, y, z) for y, z in ((0.104, 0.162), (0.0975, 0.17), (0.1, 0.18), (0.0915, 0.188), (0.095, 0.196),
                                              (0.0865, 0.203), (0.089, 0.211), (0.0805, 0.218), (0.0735, 0.221))]]

# Each shot: label, cue (the cut), lines, set, the eruption's knots [(when, t after the pop)] (bay) or the cutaway's values
# {name: [(when, value)]} with the engine turning (start cycle, cycles a second; None: stopped), camera keys [(when, cam[, ease])],
# its effects, the cut out of it, the part it closes in on.
SHOTS = [
    # 1
    dict(label="A1-geyser", cue=0.0, lines=(1,), set="bay", erupt=[("start", 0.75), ("end", 1.35)], subject=["geyser"],
         cam=[("start", O_A1), ("end", A1_END)], fx=[], out="flash", part=None),
    dict(label="A2-replay", cue=(1, "shoots"), lines=(1,), set="bay", erupt=[("start", -0.12), (W(1, "out", 1, 0.02), 0.0), ("end", 0.30)],
         cam=[("start", A2_CAM), ("end", A2_END)], fx=[("shake", W(1, "out", 1, 0.02), 1.0), ("flash", W(1, "out", 1, 0.02), 0.45),
                                                        ("ring", W(1, "out", 1, 0.02), "neck")], part=None),
    dict(label="A3-weird", cue=(1, "weird"), lines=(1,), set="bay", erupt=[("start", 0.30), ("end", 0.30)],
         cam=[("start", A2_END), (W(1, "part", 1, 0.05), A3_END, "out"), ("end", A3_END)],
         fx=[("freeze", "start", "end")], part=None),
    dict(label="A4-rewind", cue=(1, "a", 3), lines=(1,), set="bay", erupt=[("start", 0.30), (6.15, -0.20), ("end", -0.20)],
         cam=[("start", A3_END), (6.15, CAP_CU), ("end", CAP_CU2)], fx=[("rewind", "start", 6.15)], out="zoom", part=CAP,
         subject=["cap", "neck"]),
    # 2
    dict(label="B1-heat", cue=(2,), lines=(2,), set="eng", engine=(0.40, 1.25),
         vals={"flame": [("start", 1.0)], "hot": [("start", 0.55), ("end", 1.0)], "tint": [("start", WATER)], "glow": [("start", 1.0)]},
         cam=[("start", EB1), ("end", push(EB1))], fx=[], part=CYL),
    dict(label="B2-water", cue=(2, "so"), lines=(2,), set="eng", engine=(0.40, 1.25),
         vals={"flame": [("start", 1.0)], "hot": [("start", 1.0)], "tint": [("start", WATER)],
               "glow": [("start", 1.0), (W(2, "water"), 1.0), ("end", 1.8)]},
         cam=[("start", EB2), ("end", push(EB2))],
         fx=[("trace", W(2, "water", 1, -0.1), "end", "jacket")], out="whip", part=JKT),
    dict(label="B3-flows", cue=(2, "it"), lines=(2,), set="bay", erupt=None,
         cam=[("start", HOSE_CAM), ("end", push(HOSE_CAM, 0.06, 2.0))],
         fx=[("trace", W(2, "flows", 1, -0.05), "end", "flow")], part=HOSES, subject=["radiator", "hose"]),
    dict(label="B4-air", cue=(2, "where"), lines=(2,), set="bay", erupt=None,
         cam=[("start", AIR), ("end", push(AIR, 0.06, 2.0))], fx=[("airflow", "start", "end", "air")], out="zoom", part=None,
         subject=["radiator"]),
    # 3
    dict(label="C1-212", cue=(3,), lines=(3,), set="eng", engine=(0.10, 1.25),
         vals={"flame": [("start", 1.0)], "hot": [("start", 1.0)], "tint": [("start", WATER)], "glow": [("start", 1.2)],
               "boil": [("start", 0.0), (W(3, "boils"), 0.15), ("end", 0.55)]},
         cam=[("start", EC1), ("end", push(EC1, 0.06, 2.0))], fx=[], part=JKT_L),
    dict(label="C2-hard", cue=(3, "and"), lines=(3,), set="eng", engine=(0.60, 1.6),
         vals={"flame": [("start", 1.0)], "hot": [("start", 1.0)], "tint": [("start", WATER)], "glow": [("start", 1.2)],
               "boil": [("start", 0.55), ("end", 0.7)]},
         cam=[("start", EC2), ("end", push(EC2))], fx=[], part=CYL),
    dict(label="C3-seethe", cue=(3, "pushes"), lines=(3,), set="eng", engine=(0.20, 1.6),
         vals={"flame": [("start", 1.0)], "hot": [("start", 1.0)], "tint": [("start", WATER)], "glow": [("start", 1.25)],
               "boil": [("start", 0.7), (W(3, "against"), 1.0), ("end", 1.0)]},
         cam=[("start", EC3), ("end", push(EC3))], fx=[], out="whip", part=JKT),
    # 4
    dict(label="D1-sealed", cue=(4,), lines=(4,), set="capcut",
         vals={"pressure": [("start", 0.0), ("end", 0.12)], "tint": [("start", WATER)], "glow": [("start", 1.0)], "lift": [("start", 0.0)]},
         cam=[("start", CC_WIDE), ("end", CC_MID)], fx=[("circle", W(4, "seals", 1, -0.05), "end", "seal")], part=CAPSEC),
    dict(label="D2-pressure", cue=(4, "as"), lines=(4,), set="capcut",
         vals={"pressure": [("start", 0.12), (W(4, "builds"), 0.55), ("end", 1.0)], "tint": [("start", WATER), ("end", (0.55, 0.40, 0.55))],
               "glow": [("start", 1.0), ("end", 1.3)], "lift": [("start", 0.0)]},
         cam=[("start", CC_VALVE), ("end", push(CC_VALVE, 0.06, 4.0))], fx=[], out="whip", part=VALVE),
    dict(label="D3-noboil", cue=(4, "and"), lines=(4,), set="eng", engine=(0.30, 1.6),
         vals={"flame": [("start", 1.0)], "hot": [("start", 1.0)], "tint": [("start", WATER), ("end", (0.40, 0.40, 0.70))],
               "glow": [("start", 1.25), ("end", 1.4)],
               "boil": [("start", 1.0), (W(4, "won't"), 0.55), (W(4, "boil", 1, 0.05), 0.0), ("end", 0.0)]},   # (gone on "boil", still to the cut)
         cam=[("start", ED3), ("end", push(ED3, 0.06, 2.0))], fx=[], part=JKT_R),
    dict(label="D4-250", cue=(4, "until"), lines=(4,), set="eng", engine=(0.85, 1.6),
         vals={"flame": [("start", 1.0)], "hot": [("start", 1.0)], "tint": [("start", (0.40, 0.40, 0.70)), (W(4, "250"), HOT), ("end", HOT)],
               "glow": [("start", 1.4), ("end", 1.8)], "boil": [("start", 0.0)]},
         cam=[("start", ED4), ("end", push(ED4))], fx=[], part=JKT),
    # 5
    dict(label="E1-trick", cue=(5,), lines=(5,), set="capcut",
         vals={"pressure": [("start", 1.0)], "tint": [("start", HOT)], "glow": [("start", 1.5)], "lift": [("start", 0.0)]},
         cam=[("start", CC_RIGHT), ("end", push(CC_RIGHT, 0.06, 3.0))], fx=[], out="zoom", part=CAPSEC),
    dict(label="E2-hotter", cue=(5, "it"), lines=(5,), set="eng", engine=(0.55, 1.6),
         vals={"flame": [("start", 1.0)], "hot": [("start", 1.0)], "tint": [("start", HOT)], "glow": [("start", 1.8), ("end", 2.0)],
               "boil": [("start", 0.0)]},
         cam=[("start", EE2), ("end", push(EE2))],
         fx=[("trace", W(5, "hotter", 1, -0.1), "end", "jacket")], out="whip", part=JKT),
    dict(label="E3-pop", cue=(5, "pop"), lines=(5,), set="capcut",
         vals={"pressure": [("start", 1.0), (W(5, "cap"), 1.0), (W(5, "gone"), 0.0), ("end", 0.0)], "tint": [("start", HOT)],
               "glow": [("start", 1.5)], "lift": [("start", 0.0), (W(5, "cap", 1, -0.05), 0.0), (W(5, "cap", 1, 0.25), 0.014), ("end", 0.016)]},
         cam=[("start", CC_LOW), ("end", push(CC_LOW, 0.05, 2.0))],
         fx=[("shake", W(5, "cap", 1, 0.05), 0.6), ("ring", W(5, "cap", 1, 0.05), "seal")], out="zoom", part=CAPSEC),
    dict(label="E4-flash", cue=(5, "and"), lines=(5,), set="eng", engine=None, piston=0.3,
         vals={"flame": [("start", 0.0)], "hot": [("start", 1.0)], "tint": [("start", HOT)], "glow": [("start", 2.0)],
               "boil": [("start", 0.0), (W(5, "boils", 1, -0.04), 0.0), (W(5, "boils", 1, 0.10), 1.0), ("end", 1.0)],
               "flash": [("start", 0.0), (W(5, "boils", 1, -0.04), 0.0), (W(5, "boils", 1, 0.10), 1.0), ("end", 1.0)]},
         cam=[("start", EE4), (W(5, "boils"), push(EE4, 0.02, 1.0)), ("end", push(EE4, 0.14, 5.0), "out")],
         fx=[("flash", W(5, "boils"), 0.6), ("shake", W(5, "boils"), 0.9)], out="whip", part=JKT),
    # 6
    dict(label="F1-winter", cue=(6,), lines=(6,), set="winter", erupt=None,
         cam=[("start", SNOW), ("end", cam((2.1, 4.25, 1.12), (0.0, 0.4, 0.75), 31.5))], fx=[], part=None, subject=["car"]),
    dict(label="F2-freeze", cue=(6, "water"), lines=(6,), set="eng", engine=None, piston=0.3,
         vals={"flame": [("start", 0.0)], "hot": [("start", 0.0)], "tint": [("start", WATER)], "glow": [("start", 0.9)],
               "ice": [("start", 0.0), (W(6, "freezes"), 0.05), (W(6, "expands", 1, 0.3), 1.0), ("end", 1.0)]},
         cam=[("start", EF2), ("end", push(EF2, 0.06, 2.0))], fx=[], part=JKT_L),
    dict(label="F3-crack", cue=(6, "and"), lines=(6,), set="eng", engine=None, piston=0.3,
         vals={"flame": [("start", 0.0)], "hot": [("start", 0.0)], "tint": [("start", WATER)], "glow": [("start", 0.9)],
               "ice": [("start", 1.0)], "crack": [("start", 0.0), (W(6, "crack", 1, -0.04), 0.0), (W(6, "crack", 1, 0.28), 1.0), ("end", 1.0)]},
         cam=[("start", EF3), ("end", push(EF3, 0.06, 2.0))],
         fx=[("shake", W(6, "crack"), 0.8), ("trace", W(6, "crack", 1, 0.3), "end", "crack")], out="whip", part=WALL),
    # 7
    dict(label="G1-pour", cue=(7,), lines=(7,), set="bay", erupt=None, cap="off",
         pour=[("start", 0.55), (W(7, "so", 1, 0.30), 1.0), ("end", 1.0)],
         cam=[("start", POUR), ("end", POUR_END)], fx=[], out="zoom", part=POURP, subject=["neck", "jug"]),
    dict(label="G2-cold", cue=(7, "it"), lines=(7,), set="eng", engine=None, piston=0.3,
         vals={"flame": [("start", 0.0)], "hot": [("start", 0.0)], "tint": [("start", GREEN)], "glow": [("start", 1.1)],
               "ice": [("start", 0.0)]},
         cam=[("start", EG2), ("end", push(EG2))], fx=[], part=JKT),
    dict(label="G3-hot", cue=(7, "and"), lines=(7,), set="eng", engine=(0.25, 1.6),
         vals={"flame": [("start", 1.0)], "hot": [("start", 0.5), ("end", 1.0)], "tint": [("start", GREEN)], "glow": [("start", 1.4)],
               "boil": [("start", 0.0)]},
         cam=[("start", EG3), ("end", push(EG3))],
         fx=[("trace", W(7, "boiling", 1, -0.1), "end", "jacket")], out="whip", part=JKT),
    # 8
    dict(label="H1-never", cue=(8,), lines=(8,), set="bay", erupt=None,
         cam=[("start", CAP_CU), ("end", CAP_CU2)], fx=[("circle", W(8, "never", 1, -0.05), "end", "cap_lr")], part=CAP,
         subject=["cap", "neck"]),
    dict(label="H2-wait", cue=(8, "wait"), lines=(8,), set="capcut",
         vals={"pressure": [("start", 1.0), ("end", 0.05)], "tint": [("start", HOT), ("end", GREEN)], "glow": [("start", 1.5), ("end", 1.0)],
               "lift": [("start", 0.0)]},
         cam=[("start", CC_TOP), ("end", push(CC_TOP, 0.06, 3.0))], fx=[], part=CAPSEC),
    dict(label="H3-loop", cue=(8, "because"), lines=(8,), set="bay", erupt=[("start", -1.0), (W(8, "geyser", 1, 0.02), 0.0)], loop=True,
         cam=[("start", CAP_CU2), (52.70, cam((0.53, 1.94, 1.03), (NECK[0], NECK[1], NECK[2] + 0.02), 80.0)), (54.70, O_A1, "out")],
         fx=[("shake", W(8, "geyser", 1, 0.02), 0.9), ("ring", W(8, "geyser", 1, 0.02), "neck")], part=None),
]


# ---------------------------------------------------------------- the narration's timing

@functools.lru_cache(maxsize=None)
def _audio() -> dict:
    return json.loads((AUDIO_DIR / "audio-validation.json").read_text())


@functools.lru_cache(maxsize=None)
def _capture() -> dict:
    return json.loads((AUDIO_DIR / "capture/capture.json").read_text())


def line_starts() -> list[float]:
    return [b["start"] for b in _audio()["beats"]]


def total_seconds() -> float:
    return _audio()["seconds"]


@functools.lru_cache(maxsize=None)
def words(line: int) -> tuple:
    """The line's words in film seconds: the capture's timings after the build's pause cuts (build_audio.tighten_words), with the
    line's leading silence trimmed to 0.06 s, as the narration build does."""
    from benchmarks.radiator_cap.build_audio import tighten_words
    tw, _, _ = tighten_words(line, _capture()["beats"][line - 1]["words"])
    lead = tw[0]["start"] - 0.06
    s = line_starts()[line - 1]
    out = []
    for w in tw:
        # the voice times a number and its unit as one word ("212 degrees"): split it so each caption word has its own time,
        # sharing the span by length
        parts = w["text"].split()
        a, b = s + w["start"] - lead, s + w["end"] - lead
        n = sum(len(q) + 1 for q in parts)
        c = 0
        for q in parts:
            out.append({"text": q, "start": round(a + (b - a) * c / n, 6), "end": round(a + (b - a) * (c + len(q) + 1) / n, 6)})
            c += len(q) + 1
    return tuple(out)


def first_word_s() -> float:
    return words(1)[0]["start"]


def word_at(line: int, word: str, k: int = 1) -> float:
    hits = [w["start"] for w in words(line) if w["text"].split()[0].strip(".,!?:").lower() == word]
    return hits[k - 1]


def at(st) -> float:
    """A cut: a float as is, a line (int or (line,)) just before its first word, a word just before it."""
    if isinstance(st, float):
        return st
    if isinstance(st, int):
        return max(0.0, line_starts()[st - 1] - 0.06)
    if len(st) == 1:
        return max(0.0, line_starts()[st[0] - 1] - 0.06)
    return word_at(*st) - 0.04


def _t(ref, t0: float, t1: float) -> float:
    if ref == "start":
        return t0
    if ref == "end":
        return t1
    if isinstance(ref, tuple) and ref and ref[0] == "w":
        return word_at(ref[1], ref[2], ref[3]) + ref[4]
    return float(ref)


def frame_count() -> int:
    return int(round(total_seconds() * FPS))


def film_seconds() -> float:
    """The loop's period: the film's length in whole frames."""
    return frame_count() / FPS


def cards() -> list[dict]:
    return [{"text": txt, "t0": at(a), "t1": at(b)} for txt, a, b in CARDS]


@functools.lru_cache(maxsize=None)
def segments() -> tuple:
    tt = [at(s["cue"]) for s in SHOTS] + [total_seconds()]
    return tuple({"label": s["label"], "t0": tt[i], "t1": tt[i + 1], "lines": s["lines"], "part": s.get("part"), "reveal": s["label"] == REVEAL,
                  "shot": s, "index": i} for i, s in enumerate(SHOTS))


# ---------------------------------------------------------------- curves

def _pchip(xs, ys, x: float, extrapolate: bool = False) -> float:
    """Monotone cubic through the knots (Fritsch-Carlson): no overshoot, flat where two knots hold the same value (a freeze)."""
    n = len(xs)
    if n == 1:
        return float(ys[0])
    h = [xs[i + 1] - xs[i] for i in range(n - 1)]
    d = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [0.0] * n
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, n - 1):
        if d[i - 1] * d[i] <= 0:
            m[i] = 0.0
        else:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    if x <= xs[0]:
        return float(ys[0] + (m[0] * (x - xs[0]) if extrapolate else 0.0))
    if x >= xs[-1]:
        return float(ys[-1] + (m[-1] * (x - xs[-1]) if extrapolate else 0.0))
    i = max(0, min(n - 2, int(np.searchsorted(xs, x)) - 1))
    s = (x - xs[i]) / h[i]
    h00, h10, h01, h11 = 2 * s ** 3 - 3 * s ** 2 + 1, s ** 3 - 2 * s ** 2 + s, -2 * s ** 3 + 3 * s ** 2, s ** 3 - s ** 2
    return float(h00 * ys[i] + h10 * h[i] * m[i] + h01 * ys[i + 1] + h11 * h[i] * m[i + 1])


def _knots(seg, pts_spec) -> tuple[list[float], list]:
    pts = [(_t(w, seg["t0"], seg["t1"]), v) for w, v in pts_spec]
    xs = [p[0] for p in pts]
    if any(b <= a for a, b in zip(xs, xs[1:])):
        raise ValueError(f"{seg['label']}: knots out of order {xs}")
    return xs, [p[1] for p in pts]


def _erupt_knots(seg) -> tuple[list[float], list[float]]:
    xs, ys = _knots(seg, seg["shot"]["erupt"])
    if seg["shot"].get("loop"):
        # the last second runs at the opening's own speed (so the seam does not jump), then the frame before frame 0
        lx, ly = loop_knot()
        a1 = segments()[0]
        ax, ay = _knots(a1, a1["shot"]["erupt"])
        rate = (_pchip(ax, ay, 0.0) - _pchip(ax, ay, -1.0 / FPS, extrapolate=True)) * FPS
        mx = lx - 0.9
        if xs[-1] < mx - 0.3:
            xs, ys = xs + [mx], ys + [ly - rate * 0.9]
        xs, ys = xs + [lx], ys + [ly]
    return xs, ys


def loop_knot() -> tuple[float, float]:
    """The last frame's eruption time: the opening's, one frame before frame 0 (its map run backwards), so the film loops."""
    a1 = segments()[0]
    xs, ys = _knots(a1, a1["shot"]["erupt"])
    t_last = (frame_count() - 1) / FPS
    return t_last, _pchip(xs, ys, -1.0 / FPS, extrapolate=True)


def erupt_time(seg, t: float) -> float | None:
    if seg["shot"].get("erupt") is None:
        return None
    xs, ys = _erupt_knots(seg)
    return _pchip(xs, ys, t)


def _value(seg, name: str, t: float):
    """A cutaway's value at film time t: numbers through the monotone cubic, colours eased channel by channel between their knots."""
    spec = seg["shot"]["vals"][name]
    xs, ys = _knots(seg, spec)
    if isinstance(ys[0], tuple):
        if t <= xs[0] or len(xs) == 1:
            return tuple(float(v) for v in ys[0])
        if t >= xs[-1]:
            return tuple(float(v) for v in ys[-1])
        i = max(0, min(len(xs) - 2, int(np.searchsorted(xs, t)) - 1))
        u = _ease((t - xs[i]) / (xs[i + 1] - xs[i]))
        return tuple(float(a + (b - a) * u) for a, b in zip(ys[i], ys[i + 1]))
    return _pchip(xs, ys, t)


def _ease(u: float, kind: str = "io") -> float:
    u = min(1.0, max(0.0, u))
    if kind == "lin":
        return u
    if kind == "out":
        return 1 - (1 - u) ** 3
    if kind == "in":
        return u ** 3
    return u * u * (3 - 2 * u)


def _cam_keys(seg, t: float) -> dict:
    keys = [(_t(k[0], seg["t0"], seg["t1"]), k[1], k[2] if len(k) > 2 else "io") for k in seg["shot"]["cam"]]
    if t <= keys[0][0]:
        return dict(keys[0][1])
    for (ta, ca, _), (tb, cb, ease) in zip(keys, keys[1:]):
        if t <= tb:
            u = _ease((t - ta) / (tb - ta), ease)
            return {"loc": tuple(a + (b - a) * u for a, b in zip(ca["loc"], cb["loc"])),
                    "target": tuple(a + (b - a) * u for a, b in zip(ca["target"], cb["target"])),
                    "lens": ca["lens"] + (cb["lens"] - ca["lens"]) * u, "roll": ca["roll"] + (cb["roll"] - ca["roll"]) * u,
                    "fstop": cb["fstop"] if u > 0.5 else ca["fstop"]}
    return dict(keys[-1][1])


def _drift(t: float, amp: float) -> tuple[float, float, float]:
    """Hand-held wander (yaw, pitch, roll in degrees): slow sines whose periods divide the film's length, so frame n runs into
    frame 0 without a jump."""
    T = film_seconds()
    out = []
    for ks, ph in (((7, 11, 17), (0.3, 1.7, 2.9)), ((5, 13, 19), (2.1, 0.4, 1.1)), ((3, 9, 15), (1.3, 2.2, 0.6))):
        out.append(amp * sum(math.sin(2 * math.pi * k * t / T + p) / (j + 1) for j, (k, p) in enumerate(zip(ks, ph))) / 1.83)
    return out[0], out[1], 0.4 * out[2]


def _shake(t: float, t0: float, amp: float, tau: float = 0.22) -> tuple[float, float, float]:
    """A jolt at t0 dying away (degrees)."""
    if t < t0:
        return 0.0, 0.0, 0.0
    e = amp * math.exp(-(t - t0) / tau)
    x = t - t0
    return e * math.sin(2 * math.pi * 8.3 * x + 0.4), e * math.sin(2 * math.pi * 9.7 * x + 1.9), 0.5 * e * math.sin(2 * math.pi * 7.1 * x + 2.6)


def _turn(c: dict, yaw: float, pitch: float, roll: float) -> dict:
    """The camera turned about its own position (degrees)."""
    loc = np.array(c["loc"])
    d = np.array(c["target"]) - loc
    a = math.radians(yaw)
    d = np.array([d[0] * math.cos(a) - d[1] * math.sin(a), d[0] * math.sin(a) + d[1] * math.cos(a), d[2]])
    right = np.cross(d, [0.0, 0.0, 1.0])
    right /= np.linalg.norm(right) + 1e-12
    b = math.radians(pitch)
    d = d * math.cos(b) + np.cross(right, d) * math.sin(b) + right * np.dot(right, d) * (1 - math.cos(b))
    return dict(c, target=tuple(float(v) for v in loc + d), roll=c["roll"] + roll)


def _camera(seg, f: int) -> dict:
    t = f / FPS
    sh = seg["shot"]
    c = _cam_keys(seg, t)
    amp = sh.get("drift", DRIFT if sh["set"] in ("bay", "winter") else STUDIO_DRIFT)
    yaw, pitch, roll = _drift(t, amp)
    for e in sh.get("fx", []):
        if e[0] == "shake":
            y2, p2, r2 = _shake(t, _t(e[1], seg["t0"], seg["t1"]), e[2])
            yaw, pitch, roll = yaw + y2, pitch + p2, roll + r2
    return _turn(c, yaw, pitch, roll)


# ---------------------------------------------------------------- one frame

TRANS_FRAMES = 3                       # a zoom or whip cut spans the outgoing shot's last frames and the incoming's first ones


def _fx(segs, i: int, f: int) -> dict:
    """The editing effects on frame f: the white flashes, the rewind, the freeze, the cut's transition and what is drawn."""
    seg = segs[i]
    t = f / FPS
    sh = seg["shot"]
    fx = {"flash": 0.0, "rewind": 0.0, "freeze": 0.0, "grade": None, "grade_k": 0.0, "trans": None, "draw": []}

    def flash(t0, peak):
        if t >= t0 - 1e-9:
            fx["flash"] = min(1.0, fx["flash"] + peak * math.exp(-(t - t0) / 0.06))
    for e in sh.get("fx", []):
        k = e[0]
        if k == "flash":
            flash(_t(e[1], seg["t0"], seg["t1"]), e[2] if len(e) > 2 else 0.8)
        elif k == "rewind":
            a, b = _t(e[1], seg["t0"], seg["t1"]), _t(e[2], seg["t0"], seg["t1"])
            if a <= t < b:
                fx["rewind"] = 1.0
        elif k == "freeze":
            a, b = _t(e[1], seg["t0"], seg["t1"]), _t(e[2], seg["t0"], seg["t1"])
            if a <= t < b + 1e-9:
                fx["freeze"] = round(_ease((t - a) / 0.12), 5)
            flash(a, 0.35)
        elif k in ("arrow", "circle", "trace"):
            a, b = _t(e[1], seg["t0"], seg["t1"]), _t(e[2], seg["t0"], seg["t1"])
            if a <= t < b + 1e-9:
                fx["draw"].append({"kind": k, "on": e[3], "progress": round(_ease((t - a) / (0.32 if k != "trace" else 0.6), "out"), 5)})
        elif k == "airflow":
            a, b = _t(e[1], seg["t0"], seg["t1"]), _t(e[2], seg["t0"], seg["t1"])
            if a <= t < b + 1e-9:
                fx["draw"].append({"kind": "airflow", "on": e[3], "progress": round((t - a) / (b - a), 5)})
        elif k == "ring":
            a = _t(e[1], seg["t0"], seg["t1"])
            if a <= t < a + 0.5:
                fx["draw"].append({"kind": "ring", "on": e[2], "progress": round((t - a) / 0.5, 5)})
    # the cut in or out: a zoom or a whip blurs the frames on each side, a flash cut whitens the first frames in
    if i + 1 < len(segs) and sh.get("out") in ("zoom", "whip"):
        n_out = int(math.floor(segs[i + 1]["t0"] * FPS - 1e-9))     # the outgoing shot's last frame
        k = n_out - f
        if 0 <= k < TRANS_FRAMES:
            fx["trans"] = {"kind": sh["out"], "side": "out", "amount": round(1.0 - k / TRANS_FRAMES, 5)}
    if i > 0 and segs[i - 1]["shot"].get("out"):
        kind = segs[i - 1]["shot"]["out"]
        n_in = int(math.ceil(seg["t0"] * FPS - 1e-9))               # the incoming shot's first frame
        k = f - n_in
        if kind == "flash":
            flash(n_in / FPS, 0.9)
        elif 0 <= k < TRANS_FRAMES:
            fx["trans"] = {"kind": kind, "side": "in", "amount": round(1.0 - k / TRANS_FRAMES, 5)}
    fx["flash"] = round(fx["flash"], 5)
    return fx


def _points3(seg) -> dict:
    """World points the drawn layer needs (the renderer adds its own: the neck, the cap, the flow's path, the seal's ends)."""
    want = {d[3] if d[0] in ("arrow", "circle", "trace", "airflow") else None for d in seg["shot"].get("fx", [])}
    out = {}
    if "jacket" in want:
        out["jacket"] = JACKET_OUTLINE
    if "cap_lr" in want:
        out["cap_lr"] = CAP_LR
    if "crack" in want:
        out["crack"] = CRACK_LINE
    if "air" in want:
        out["air_in"], out["air_out"] = AIR_IN, AIR_OUT
    return out


def frame_state(f: int, segs=None) -> dict:
    segs = segs or segments()
    ft = f / FPS
    i = next((j for j, x in enumerate(segs) if x["t0"] <= ft < x["t1"]), len(segs) - 1)
    seg = segs[i]
    sh = seg["shot"]
    u = min(1.0, max(0.0, (ft - seg["t0"]) / (seg["t1"] - seg["t0"])))
    kd = next((k for k in cards() if k["t0"] <= ft < k["t1"]), None)
    st = {"frame": f, "film_t": ft, "segment": seg["label"], "set": sh["set"], "u": round(u, 5), "t": round(ft - seg["t0"], 5),
          "reveal": seg["reveal"], "part": sh.get("part"), "card": kd["text"] if kd else None,
          "card_age": round(ft - kd["t0"], 5) if kd else None,
          "cam": _camera(seg, f), "fx": _fx(segs, i, f), "points3": _points3(seg)}
    if sh["set"] in ("bay", "winter"):
        e = erupt_time(seg, ft)
        st["erupt"] = None if e is None else round(e, 6)
        if e is not None:
            speed = abs(erupt_time(seg, ft + 0.5 / FPS) - erupt_time(seg, ft - 0.5 / FPS)) * FPS
            if speed < 1e-6 and i > 0 and segs[i - 1]["shot"]["set"] == "bay":
                # a freeze frame is a frame of the footage before it, so it keeps that frame's motion blur
                pt = segs[i - 1]["t1"] - 1.0 / FPS
                speed = abs(erupt_time(segs[i - 1], pt + 0.5 / FPS) - erupt_time(segs[i - 1], pt - 0.5 / FPS)) * FPS
            st["blur"] = round(SHUTTER * speed, 6)
        st["cap"] = sh.get("cap", "flight" if e is not None else "neck")
        if sh.get("pour"):
            xs, ys = _knots(seg, sh["pour"])
            st["pour"] = round(_pchip(xs, ys, ft), 5)
        if sh.get("streaks"):
            st["streaks"] = round(ft, 5)
        if sh["set"] == "winter":
            st["hood"] = 0.0
        if sh.get("subject"):
            st["subject"] = list(sh["subject"])
    else:
        v = {k: _value(seg, k, ft) for k in sh["vals"]}
        if sh["set"] == "eng":
            if sh.get("engine"):
                c0, rate = sh["engine"]
                v["piston"] = round((c0 + rate * (ft - seg["t0"])) % 1.0, 6)
            else:
                v["piston"] = sh.get("piston", 0.0)
            v["t"] = round(ft, 5)
            v.setdefault("boil", 0.0)
            st["eng"] = {k: (round(x, 5) if isinstance(x, float) else x) for k, x in v.items()}
        else:
            st["capcut"] = {k: (round(x, 6) if isinstance(x, float) else x) for k, x in v.items()}
    return st


# ---------------------------------------------------------------- gates decided from the timeline alone

def pace(segs=None) -> dict:
    from benchmarks.hook_gate import length_rule, opening_rule
    segs = segs or segments()
    a = _audio()
    n_words = sum(len(b["narration_en"].split()) for b in a["beats"])
    secs = total_seconds()
    wpm = 60 * n_words / secs
    cuts = 60 * len(segs) / secs
    problems = opening_rule(segs, line_starts()[1]) + length_rule(secs)
    if cuts < 18:
        problems.append(f"{cuts:.0f} cuts a minute (rule: at least 18)")
    if not 150 <= wpm <= 200:
        problems.append(f"narration at {wpm:.0f} words a minute (rule: 150-200)")
    short = [x["label"] for x in segs if x["t1"] - x["t0"] < 0.9]
    if short:
        problems.append(f"shots under 0.9 s: {short}")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "cuts_per_min": round(cuts, 1), "wpm": round(wpm),
            "seconds": secs}


def scene_alignment(segs=None) -> dict:
    segs = segs or segments()
    problems, rows = [], []
    for k_, st in enumerate(line_starts(), 1):
        seg = next((x for x in segs if x["t0"] <= st + 0.05 < x["t1"]), None)
        rows.append({"line": k_, "cue_s": round(st, 2), "segment": seg["label"] if seg else None})
        if seg is None or k_ not in seg["lines"]:
            problems.append(f"line {k_} at {st:.2f}s shows {seg['label'] if seg else 'nothing'}")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "lines": rows}


def visible_action(segs=None) -> dict:
    """What each line says is happening is on screen while it is said: the geyser and its pop (line 1), the coolant's path traced
    (2), bubbles as it nears boiling (3), the seal and the pressure, then no bubbles (4), the cap lifting and the flash boil (5), the
    ice and the crack (6), green coolant cold and hot (7), the pop again at the end (8)."""
    segs = segs or segments()
    problems = []

    def sts(label):
        s = next(x for x in segs if x["label"] == label)
        return [frame_state(f, segs) for f in range(int(math.ceil(s["t0"] * FPS)), int(math.ceil(s["t1"] * FPS)))]

    a1 = sts("A1-geyser")
    if not all(x["erupt"] is not None and 0.3 < x["erupt"] < 1.4 for x in a1):
        problems.append("A1 is not the geyser at full height (the event's peak) throughout")
    a2 = [x["erupt"] for x in sts("A2-replay")]
    if not (a2[0] < 0.0 < a2[-1]):
        problems.append("the replay does not show the pop")
    a4 = [x["erupt"] for x in sts("A4-rewind")]
    if not (a4[0] > 0.0 and a4[-1] <= 0.0 and all(b <= a + 1e-9 for a, b in zip(a4, a4[1:]))):
        problems.append("the rewind does not run the geyser back to the capped neck")
    if not any(d["kind"] == "trace" and d["on"] == "flow" for x in sts("B3-flows") for d in x["fx"]["draw"]):
        problems.append("line 2's path through the engine and the radiator is not traced")
    if not any(d["kind"] == "airflow" for x in sts("B4-air") for d in x["fx"]["draw"]):
        problems.append("line 2's air through the radiator is not drawn")
    if max(x["eng"]["boil"] for x in sts("C3-seethe")) < 0.95:
        problems.append("line 3: the water is not seething")
    d3 = [x["eng"]["boil"] for x in sts("D3-noboil")]
    if not (d3[0] > 0.9 and d3[-1] < 0.02):
        problems.append("line 4: the bubbles do not vanish under pressure")
    if max(x["capcut"]["pressure"] for x in sts("D2-pressure")) < 0.95:
        problems.append("line 4: the pressure does not build")
    e3 = sts("E3-pop")
    if not (e3[0]["capcut"]["lift"] < 1e-4 and e3[-1]["capcut"]["lift"] > 0.01 and e3[-1]["capcut"]["pressure"] < 0.02):
        problems.append("line 5: the cap does not lift and let the pressure go")
    e4 = sts("E4-flash")
    if not (e4[0]["eng"]["flash"] < 0.02 and e4[-1]["eng"]["flash"] > 0.98):
        problems.append("line 5's reveal: the water does not boil all at once")
    if max(x["eng"].get("ice", 0.0) for x in sts("F2-freeze")) < 0.98 or max(x["eng"].get("crack", 0.0) for x in sts("F3-crack")) < 0.98:
        problems.append("line 6: the ice or the crack is not shown")
    if not all(x["eng"]["tint"] == GREEN and x["eng"].get("ice", 0.0) == 0.0 for x in sts("G2-cold")):
        problems.append("line 7: the antifreeze is not shown green and liquid in the cold")
    h3 = [x["erupt"] for x in sts("H3-loop")]
    if not (h3[0] < 0.0 < h3[-1]):
        problems.append("line 8 does not end on the pop")
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def loop_seam() -> dict:
    """The last frame is the frame before frame 0: the same camera (the drift is periodic) and the opening's eruption one frame
    earlier, moving at the same speed."""
    n = frame_count()
    a, z = frame_state(0), frame_state(n - 1)
    zz = frame_state(n - 2)
    a1 = segments()[0]
    xs, ys = _knots(a1, a1["shot"]["erupt"])
    before = _pchip(xs, ys, -1.0 / FPS, extrapolate=True)
    cam0 = _camera(dict(a1), -1)                      # the opening's camera one frame before frame 0
    problems = []
    if z["segment"] != SHOTS[-1]["label"] or z["set"] != a["set"]:
        problems.append("the last shot is not the opening's scene")
    if abs(z["erupt"] - before) > 1e-4:
        problems.append(f"the last frame's eruption time {z['erupt']:.4f} is not the one before frame 0 ({before:.4f})")
    v_end, v_0 = (z["erupt"] - zz["erupt"]) * FPS, (frame_state(1)["erupt"] - a["erupt"]) * FPS
    if abs(v_end - v_0) > 0.15:
        problems.append(f"the eruption runs at {v_end:.2f}x into the seam and {v_0:.2f}x out of it")
    d = max(max(abs(p - q) for p, q in zip(z["cam"]["loc"], cam0["loc"])), max(abs(p - q) for p, q in zip(z["cam"]["target"], cam0["target"])),
            abs(z["cam"]["lens"] - cam0["lens"]) / 100)
    if d > 2e-3:
        problems.append(f"the last frame's camera is {d:.4f} off the opening's")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "erupt_end": round(z["erupt"], 4),
            "erupt_before_0": round(before, 4), "speed_in": round(v_end, 3), "speed_out": round(v_0, 3)}


if __name__ == "__main__":
    sg = segments()
    from benchmarks.hook_gate import first_second
    print(json.dumps({"frames": frame_count(), "first_second": first_second(cards(), first_word_s()), "pace": pace(sg),
                      "alignment": scene_alignment(sg), "action": visible_action(sg), "loop": loop_seam(),
                      "cards": [(k_["text"], round(k_["t0"], 2), round(k_["t1"], 2)) for k_ in cards()],
                      "shots": [(x["label"], round(x["t0"], 3), round(x["t1"] - x["t0"], 2)) for x in sg]}, indent=None))
