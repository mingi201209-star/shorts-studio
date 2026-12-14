"""EP.62 timeline: why truck wheels wear little orange arrows. 48.4 s, one chain (problem -> fix -> new problem -> fix), frame 1 at
the event's peak (the dual pair in the air beside the trailer at 60 mph), a card from frame 0 and the voice at once, and a last shot
that runs into the first frame (the loop).

Cut the way a person edits a Short: the opening held in slow motion with a speed ramp into the first bounce, a roadside whoosh at full
speed, a rewind that flies the wheels and the nuts back on, a freeze with ten hand-drawn circles, zoom and whip cuts into a joint cut in
half (the stud stretching, a ghost spring, the clamp's arrows, two sheets of paper in the gap, the paint squashing, the clamp draining
away, the wheel shifting), a strobe time-lapse of the nuts working loose and the studs snapping with flashes and shakes, the yard where
the mechanic's wrench and the orange arrows come in, and a hand-held drift throughout.

Lines and shots:
1. Almost four hundred pounds of wheels just flew off this truck | at highway speed. | All that held them on? | Ten nuts.
   A1 (held) the pair in the air beside the trailer, slow motion, ramping into the first bounce ("ALMOST 400 LB").  A2 the rig
   whooshing past a roadside camera, the wheel bounding after it.  A3 a rewind: the wheels and the nuts fly back on.  A4 a freeze on
   the hub, ten circles ("10 NUTS").
2. But the nuts don't just grip. | Tighten one, and its bolt | stretches like a spring, | clamping the wheel with | fifty thousand pounds.
   B1 the joint cut in half: the nut snug on the stud.  B2 the nut turns, the stud starts to strain.  B3 a ghost spring stretches
   along the stud ("LIKE A SPRING").  B4a the clamp's arrows press the stack.  B4b the whole joint, clamped ("50,000 LB").
3. Here's the catch: | that stretch is tiny, | about two sheets of paper. | Let some paint in the joint squash flat, | and the clamp
   drains away.
   C1 a punch-in on the stud's end.  C2 macro: the stretched tip beside its ghost ("0.24 MM").  C3 two sheets of paper fill the gap
   ("2 SHEETS OF PAPER").  C4 macro: the paint between the discs squashes and squeezes out ("PAINT").  C5 the arrows shrink to
   nothing ("CLAMP GONE").
4. The nut never moved, | but now the wheel shifts with every turn, | working the nuts loose | and snapping the bolts.
   D1 the nut, circled, where it was ("NEVER MOVED").  D2 the discs slide up and down on the studs.  D3 back on the road: a strobe
   time-lapse of the hub, the nuts backing off and flying.  D4 slow motion: the studs snap, the pair slides off.
5. That's why mechanics tighten wheel nuts again | after the first fifty | to a hundred miles.
   E1 the yard: a torque wrench on a nut.  E2 the rig on the highway.  E3 the rig from high behind ("50-100 MILES").
6. But a big rig has ten hubs | and a hundred nuts. | Nobody can put a wrench on | every one, every morning.
   F1 the parked rig from low behind, its hubs circled ("10 HUBS").  F2 a dolly along the wheels ("100 NUTS").  F3 the wrench again.
   F4 pulling back over the rig ("EVERY MORNING?").
7. So the nuts wear little orange arrows, | pointed at each other. | If a nut turns, | its arrow breaks the line.
   G1 the arrows pop on ("ORANGE ARROWS").  G2 dashed lines join each pair.  G3 one nut turns.  G4 a freeze: its line breaks, circled.
8. One crooked arrow | may be the only warning, | before a wheel does this.
   H1 along the trailer's wheels.  H2 a push in on the crooked arrow ("THE ONLY WARNING").  H3 back on the highway: the studs snap,
   the pair flies, slowing into the first frame (the loop).

The failure's clock (wheel_sim's tau: 0 when the pair clears the studs) and the cut-away's values are mapped from film time through
knots (monotone cubic: speed ramps, a rewind, a freeze), so nothing jumps. The hand-held drift is periodic over the film, so the loop has
no seam. Road cameras ride with the rig (their keys in its frame) unless a shot says "world"."""
from __future__ import annotations

import functools
import json
import math
from pathlib import Path

import numpy as np

FPS = 24
ROOT = Path(__file__).resolve().parents[2]
AUDIO_DIR = ROOT / "examples/episodes/ep62-audio"
V = 60.0 * 0.44704                     # wheel_model.V (a test checks): the rig at 60 mph
HUB = (-0.965, 3.05, 0.481)            # wheel_sim.SUBJECT_C: the subject's wheel end (the trailer's rear axle, left) in the rig's frame
R_LOADED = 0.481
YARD = (76.0, 348.0, 0.0)              # the parked rig's root in the lot (wheel_world.stall_x(4), LOT_ROWS[0])
SEC = (400.0, 0.0, 60.0)               # the cut joint's origin: the top stud's axis at the inner disc's back face (wheel_section)
SHUTTER = 0.5 / FPS                    # a 180-degree shutter (film s); subframes at -1/4 and +1/4 of a frame
T_SNUG = 64.0                          # degrees the nut turns from snug to its clamp (wheel_model: the stretch plus the squeeze, 1.5 mm pitch)
SETTLE_GONE = 0.265                    # mm of settling that drains the clamp (wheel_model: stud stretch 0.241 + joint squeeze 0.024)
STROBE = 2 * math.pi * R_LOADED * FPS / V   # tau seconds a film second at which every wheel turns once a frame: a strobe time-lapse

# the cut joint's stations along the stud (m, from the inner disc's back face; wheel_geom): the hub flange's back, the drum's flange,
# the discs, the washer's top, the nut's top, the stud's tip
U_HUB0, U_DRUM0, U_DISC2, U_FACE = -0.035, -0.014, 0.0125, 0.025
U_NUT0, U_NUT1, U_TIP, U_HEAD = 0.0292, 0.0547, 0.0622, -0.043

CARDS = [("ALMOST 400 LB", 0.0, (1, "flew")), ("10 NUTS", (1, "ten"), (2,)),
         ("LIKE A SPRING", (2, "stretches"), (2, "clamping")), ("50,000 LB", (2, "fifty"), (3,)),
         ("0.24 MM", (3, "tiny"), (3, "about")), ("2 SHEETS OF PAPER", (3, "two"), (3, "let")),
         ("PAINT", (3, "paint"), (3, "and")), ("CLAMP GONE", (3, "drains"), (4,)),
         ("NEVER MOVED", (4, "never"), (4, "but")), ("50-100 MILES", (5, "fifty"), (6,)),
         ("10 HUBS", (6, "ten"), (6, "and")), ("100 NUTS", (6, "hundred"), (6, "nobody")),
         ("EVERY MORNING?", (6, "every", 2), (7,)), ("ORANGE ARROWS", (7, "orange"), (7, "pointed")),
         ("THE ONLY WARNING", (8, "only"), (8, "before"))]
REVEAL = "D4-snap"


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


def Rg(dx, dy, dz) -> tuple:
    """A point in the rig's frame, from the subject's hub (the drum flange's outer face on the axle)."""
    return (HUB[0] + dx, HUB[1] + dy, HUB[2] + dz)


def Yd(dx, dy, dz) -> tuple:
    """A world point in the yard, from the parked rig's subject hub."""
    return (YARD[0] + HUB[0] + dx, YARD[1] + HUB[1] + dy, HUB[2] + dz)


def Yr(dx, dy, dz) -> tuple:
    """A world point in the yard, from the parked rig's root (its centre line at the rear doors, on the lot)."""
    return (YARD[0] + dx, YARD[1] + dy, dz)


def Sc(dx, dy, dz) -> tuple:
    """A world point in the cut joint's studio: x along the stud (outboard), z away from the axle, the cut face at y = 0 (the solid
    at y > 0: the cameras stand at y < 0)."""
    return (SEC[0] + dx, SEC[1] + dy, SEC[2] + dz)


# the road (rig frame unless "world")
O_A1 = cam(Rg(-4.0, -2.6, 0.55), Rg(-0.85, 0.15, 0.37), 24.0, roll=-2.0, fstop=5.6)  # the opening: close and low, rear left: the pair
A1_END = cam(Rg(-4.1, -2.7, 0.55), Rg(-2.0, 0.3, 0.42), 24.0, roll=-1.5, fstop=5.6)  # in the air, coming at the camera; the pan follows
A2_CAM = cam(Rg(-6.6, 4.2, 1.10), Rg(-4.0, -0.9, 0.25), 28.0, fstop=5.6)          # a camera car ahead on the left, low: the pair
A2_END = cam(Rg(-7.0, 3.8, 1.05), Rg(-5.0, -1.4, 0.22), 30.0, fstop=5.6)           # tumbling at 60 mph, the road streaking under it
A3_CAM = cam(Rg(-7.0, -6.0, 1.8), Rg(-2.4, 0.4, 0.3), 24.0)                         # the rewind: from wide to the hub
HUB_CU = cam(Rg(-1.55, -0.86, 0.27), Rg(-0.06, 0.0, 0.0), 45.0, fstop=4.0)          # the hub's face, its ten nuts (aimed at the
HUB_CU2 = cam(Rg(-1.35, -0.74, 0.25), Rg(-0.06, 0.0, 0.0), 50.0, fstop=4.0)         # nuts' ring: they were 26 % of the picture)
D3_CAM = cam(Rg(-1.03, -0.655, 0.226), Rg(-0.05, 0.0, 0.0), 45.0, fstop=5.6)        # the strobe time-lapse, close on the nuts
D4_CAM = cam(Rg(-2.4, -1.5, 0.20), Rg(-0.35, 0.1, 0.05), 30.0, fstop=4.0)           # the snap, low
D4_END = cam(Rg(-3.1, -2.2, 0.35), Rg(-0.6, 0.2, 0.15), 28.0, fstop=4.0)
E2_CAM = cam(Rg(-9.5, -1.0, 1.7), Rg(0.0, 7.0, 1.3), 24.0)                          # the rig at speed, the camera car beside it
E3_CAM = cam(Rg(-12.0, -24.0, 8.5), Rg(-0.5, 9.0, 0.5), 32.0)                       # high behind: the road ahead, the hills
H3_CAM = cam(Rg(-2.5, -1.6, 0.28), Rg(-0.35, 0.1, 0.05), 30.0, fstop=4.0)           # the loop: close, then out to the opening's view
# the yard (world)
WRENCH_CU = cam(Yd(-0.95, -0.62, 0.42), Yd(-0.12, 0.0, 0.10), 38.0, fstop=4.0)      # the wrench on the top nut
WRENCH_CU2 = cam(Yd(-0.88, -0.56, 0.40), Yd(-0.12, 0.0, 0.10), 41.0, fstop=4.0)
HUBS_CAM = cam(Yr(-6.5, -9.5, 0.95), Yr(-0.4, 8.0, 0.55), 26.0)                     # low behind the rig: the hubs on both sides
HUBS_END = cam(Yr(-6.2, -8.9, 0.92), Yr(-0.4, 8.0, 0.55), 27.5)
DOLLY = cam(Yd(-1.45, -1.9, 0.02), Yd(0.1, 3.0, 0.05), 26.0, fstop=4.0)             # low along the wheels
DOLLY_END = cam(Yd(-1.45, 0.6, 0.02), Yd(0.1, 5.5, 0.05), 26.0, fstop=4.0)
WIDE_END = cam(Yr(-24.0, -16.0, 9.0), Yr(0.0, 9.0, 1.0), 28.0)                      # pulling back over the parked rig
ARROWS = cam(Yd(-1.05, -0.50, 0.22), Yd(-0.08, 0.0, 0.02), 46.0, fstop=4.0)         # the hub's face, square-ish: the arrows
ARROWS2 = cam(Yd(-0.78, -0.30, 0.24), Yd(-0.08, 0.0, 0.08), 52.0, fstop=4.0)        # two pairs, closer
TURN_CU = cam(Yd(-0.60, -0.05, 0.40), Yd(-0.06, 0.042, 0.13), 72.0, fstop=4.0)      # the top nut and its partner, close
WALK = cam(Yd(-2.1, -3.2, 1.15), Yd(-0.6, 1.5, 0.35), 30.0)                         # eye level, walking along the wheels
WALK_END = cam(Yd(-2.0, -1.6, 1.10), Yd(-0.5, 1.8, 0.35), 32.0)
CROOK = cam(Yd(-0.85, -0.45, 0.55), Yd(-0.05, 0.04, 0.13), 56.0, fstop=4.0)          # the crooked pair at the top
# the cut joint (world)
SB1_WIDE = cam(Sc(0.62, -1.30, 0.30), Sc(0.02, 0.0, -0.15), 35.0, fstop=8.0)   # the whole dual wheel cut in half, 3/4 from outboard
SB1 = cam(Sc(0.13, -0.30, 0.10), Sc(0.012, 0.0, -0.004), 50.0, fstop=11.0)       # the joint: the stud through the stack, the nut
SB2 = cam(Sc(0.13, -0.17, 0.075), Sc(0.042, 0.0, 0.002), 50.0, fstop=11.0)       # the nut, from outboard above: it turns
SB3 = cam(Sc(0.012, -0.31, 0.05), Sc(0.010, 0.0, 0.0), 45.0, fstop=11.0)         # the stud along its length: the spring
SB4 = cam(Sc(0.03, -0.40, 0.14), Sc(0.005, 0.0, -0.02), 47.0, fstop=11.0)        # the clamp's arrows on the stack
SB5 = cam(Sc(0.25, -0.75, 0.10), Sc(0.0, 0.0, -0.05), 36.0, fstop=11.0)          # wider: the joint in its wheel
SC1 = cam(Sc(0.115, -0.13, 0.05), Sc(0.058, 0.0, 0.003), 60.0, fstop=11.0)       # the stud's end past the nut
SC2 = cam(Sc(0.0750, -0.062, 0.0100), Sc(U_TIP - 0.0020, 0.0, 0.0040), 100.0, fstop=16.0)   # macro: the tip's top corner, its
SC2_END = cam(Sc(0.0690, -0.034, 0.0120), Sc(U_TIP + 0.0002, 0.0, 0.0085), 100.0, fstop=22.0)  # crests and its ghost (3 mm across)
SC3 = cam(Sc(0.0712, -0.029, 0.0150), Sc(U_TIP + 0.0005, 0.0, 0.0105), 100.0, fstop=22.0)  # the papers, a little from above
SC4_WIDE = cam(Sc(0.020, -0.20, 0.010), Sc(0.014, 0.0, 0.006), 60.0, fstop=11.0)    # the stack edge on: the paint's seams glow
SC4 = cam(Sc(U_DISC2, -0.058, 0.0195), Sc(U_DISC2, 0.0, 0.0190), 100.0, fstop=16.0)  # the stack over the hole, square on: the layers edge on
SC5 = cam(Sc(0.03, -0.38, 0.12), Sc(0.008, 0.0, -0.012), 44.0, fstop=11.0)
SD1 = cam(Sc(0.12, -0.20, 0.08), Sc(0.040, 0.0, 0.004), 50.0, fstop=11.0)        # the nut where it was
SD2 = cam(Sc(0.022, -0.26, 0.004), Sc(0.022, 0.0, 0.0), 70.0, fstop=11.0)        # square on: the stud through the discs' holes, the play
# parts that are a region of a big part (the stack round the top stud, not the whole half discs): world boxes (lo, hi)
STACK_BOX = (Sc(U_HUB0, 0.0, -0.03), Sc(U_FACE + 0.002, 0.03, 0.03))
STUD_END_BOX = (Sc(U_NUT1 - 0.008, 0.0, -0.012), Sc(U_TIP + 0.001, 0.012, 0.012))
HOLE_EDGE_BOX = (Sc(-0.002, 0.0, 0.006), Sc(U_FACE + 0.002, 0.01, 0.024))

DRIFT = 0.20                            # degrees: the hand-held camera's slow wander outdoors
STUDIO_DRIFT = 0.06

SPRING_ON = [("start", 0.0), ("end", 1.0)]

# Each shot: label, cue (the cut), lines, set ("road": wheel_sim's clock "tau" as knots [(when, tau)], cameras in the rig's frame
# unless frame="world"; "yard": the parked rig, values "vals"; "sec": the cut joint, values "vals"), camera keys [(when, cam[,
# ease])], its effects, the cut out of it, the part it closes in on, the subject (the opening's box).
SHOTS = [
    # 1
    dict(label="A1-flight", cue=0.0, lines=(1,), set="road", tau=[("start", 0.40), (1.75, 0.47), (2.85, 0.763), ("end", 0.98)],
         cam=[("start", O_A1), ("end", A1_END)], fx=[("shake", 2.86, 0.5)], out="whip", part=None, subject=["pair"]),
    dict(label="A2-speed", cue=(1, "at"), lines=(1,), set="road", tau=[("start", 0.98), ("end", 1.95)],
         cam=[("start", A2_CAM), ("end", A2_END)], fx=[], part=None, subject=["rig", "pair"]),
    dict(label="A3-rewind", cue=(1, "all"), lines=(1,), set="road", tau=[("start", 1.95), (W(1, "on", 1, 0.32), -3.2), ("end", -3.2)],
         cam=[("start", A3_CAM), (W(1, "on", 1, 0.32), HUB_CU, "out"), ("end", HUB_CU)],
         fx=[("rewind", "start", W(1, "on", 1, 0.32))], part=None, subject=["hub", "pair"]),
    dict(label="A4-ten", cue=(1, "ten"), lines=(1,), set="road", tau=[("start", -3.2), ("end", -3.2)],
         cam=[("start", HUB_CU), ("end", HUB_CU2)], fx=[("freeze", "start", "end"), ("circles", W(1, "ten", 1, 0.05), "end", "nuts")],
         out="zoom", part={"name": "the ten nuts", "groups": ["nuts"]}, subject=["hub"]),
    # 2
    dict(label="B1-grip", cue=(2,), lines=(2,), set="sec", vals={"turn": [("start", 0.0)], "settle": [("start", 0.0)]},
         cam=[("start", SB1_WIDE), (W(2, "just", 1, -0.05), push(SB1_WIDE, 0.05, 1.0), "lin"), ("end", SB1, "io")],
         fx=[("trace", W(2, "grip", 1, -0.10), "end", "threads")], part=None, subject=["sec_nut", "sec_stud"]),
    dict(label="B2-tighten", cue=(2, "tighten"), lines=(2,), set="sec",
         vals={"turn": [("start", 0.0), (W(2, "one", 1, 0.05), 0.0), (W(2, "bolt", 1, 0.15), T_SNUG), ("end", T_SNUG)],
               "settle": [("start", 0.0)]},
         cam=[("start", SB2), ("end", push(SB2, 0.06, 3.0))], fx=[("torque", W(2, "one", 1, 0.0), W(2, "bolt", 1, 0.15), "nut")],
         out="whip", part={"name": "the nut", "groups": ["sec_nut"]}, subject=["sec_nut"]),
    dict(label="B3-spring", cue=(2, "stretches"), lines=(2,), set="sec",
         vals={"turn": [("start", T_SNUG)], "settle": [("start", 0.0)], "spring": [("start", 0.0), (W(2, "like"), 1.0), ("end", 1.0)],
               "spring_ext": [("start", 0.0), (W(2, "spring", 1, 0.3), 1.0), ("end", 1.0)]},
         cam=[("start", SB3), ("end", push(SB3, 0.05, 2.0))], fx=[],
         part={"name": "the stud", "groups": ["sec_stud"]}, subject=["sec_stud"]),
    dict(label="B4a-clamp", cue=(2, "clamping"), lines=(2,), set="sec",
         vals={"turn": [("start", T_SNUG)], "settle": [("start", 0.0)], "arrows": [("start", 0.0), (W(2, "the", 2, 0.25), 1.0), ("end", 1.0)]},
         cam=[("start", SB4), ("end", push(SB4, 0.05, 2.0))], fx=[], out="zoom",
         part={"name": "the clamped stack", "box": STACK_BOX}, subject=["sec_disc", "sec_drum"]),
    dict(label="B4b-50k", cue=(2, "fifty"), lines=(2,), set="sec",
         vals={"turn": [("start", T_SNUG)], "settle": [("start", 0.0)], "arrows": [("start", 1.0)]},
         cam=[("start", SB5), ("end", push(SB5, 0.07, 3.0))], fx=[("shake", W(2, "pounds", 1, 0.0), 0.35)], out="whip",
         part=None, subject=["sec_all"]),
    # 3
    dict(label="C1-catch", cue=(3,), lines=(3,), set="sec",
         vals={"turn": [("start", T_SNUG)], "settle": [("start", 0.0)], "arrows": [("start", 1.0)]},
         cam=[("start", SC1), (W(3, "catch", 1, 0.1), push(SC1, 0.25, 12.0), "out"), ("end", push(SC1, 0.27, 13.0))],
         fx=[("flash", W(3, "catch", 1, 0.0), 0.35)], out="zoom",
         part={"name": "the stud's end", "box": STUD_END_BOX}, subject=["sec_stud"]),
    dict(label="C2-tiny", cue=(3, "that"), lines=(3,), set="sec",
         vals={"turn": [("start", T_SNUG)], "settle": [("start", 0.0)], "ghost": [("start", 0.0), (W(3, "stretch", 1, 0.2), 1.0), ("end", 1.0)]},
         cam=[("start", SC2), ("end", SC2_END)], fx=[("bracket", W(3, "tiny", 1, -0.05), "end", "gap")],
         part=None, subject=["sec_stud"]),
    dict(label="C3-paper", cue=(3, "about"), lines=(3,), set="sec",
         vals={"turn": [("start", T_SNUG)], "settle": [("start", 0.0)], "ghost": [("start", 1.0)],
               "paper": [("start", 0.0), (W(3, "two", 1, -0.05), 0.0), (W(3, "paper", 1, 0.25), 1.0), ("end", 1.0)]},
         cam=[("start", SC3), ("end", push(SC3, 0.10, 6.0))], fx=[], out="whip", part=None, subject=["sec_stud"]),
    dict(label="C4-paint", cue=(3, "let"), lines=(3,), set="sec",
         vals={"turn": [("start", T_SNUG)], "settle": [("start", 0.0), (W(3, "squash", 1, -0.1), 0.0), (W(3, "flat", 1, 0.25), 0.10),
                                                       ("end", 0.10)], "paint_glow": [("start", 0.0), (W(3, "paint"), 1.0), ("end", 1.0)]},
         cam=[("start", SC4_WIDE), (W(3, "squash", 1, -0.25), SC4, "io"), ("end", push(SC4, 0.10, 8.0))], fx=[],
         part=None, subject=["sec_disc"]),
    dict(label="C5-drain", cue=(3, "and"), lines=(3,), set="sec",
         vals={"turn": [("start", T_SNUG)], "settle": [("start", 0.10), (W(3, "drains", 1, -0.05), 0.12), (W(3, "away", 1, 0.25), 0.30),
                                                       ("end", 0.30)], "arrows": [("start", 1.0)]},
         cam=[("start", SC5), ("end", push(SC5, 0.05, 2.0))], fx=[], out="zoom",
         part={"name": "the clamped stack", "box": STACK_BOX}, subject=["sec_all"]),
    # 4
    dict(label="D1-never", cue=(4,), lines=(4,), set="sec",
         vals={"turn": [("start", T_SNUG)], "settle": [("start", 0.30)], "arrows": [("start", 1.0)]},
         cam=[("start", SD1), ("end", push(SD1, 0.06, 3.0))], fx=[("circle", W(4, "nut", 1, 0.0), "end", "nut_lr")],
         part={"name": "the nut", "groups": ["sec_nut"]}, subject=["sec_nut"]),
    dict(label="D2-shifts", cue=(4, "but"), lines=(4,), set="sec",
         vals={"turn": [("start", T_SNUG)], "settle": [("start", 0.30)], "arrows": [("start", 1.0)],
               "shift": [("start", 0.0), (W(4, "shifts", 1, -0.1), 0.0), (W(4, "shifts", 1, 0.25), 1.0), ("end", 1.0)]},
         cam=[("start", SD2), ("end", push(SD2, 0.08, 4.0))], fx=[("updown", W(4, "shifts", 1, 0.0), "end", "discs")], out="whip",
         part={"name": "the wheels' discs", "box": HOLE_EDGE_BOX}, subject=["sec_disc"]),
    dict(label="D3-loose", cue=(4, "working"), lines=(4,), set="road", shutter=0.01 / FPS, strobe=-3.4, tau=[], cam=[("start", D3_CAM), ("end", push(D3_CAM, 0.05, 2.0))], fx=[],
         part={"name": "the nuts", "groups": ["nuts"]}, subject=["hub"]),
    dict(label="D4-snap", cue=(4, "and"), lines=(4,), set="road",
         tau=[("start", -0.24), (W(4, "snapping", 1, 0.06), -0.15), (W(4, "bolts", 1, 0.05), -0.05), ("end", 0.16)],
         cam=[("start", D4_CAM), (W(4, "bolts", 1, 0.05), D4_CAM), ("end", D4_END, "out")],
         fx=[("shake", W(4, "snapping", 1, 0.06), 0.6), ("flash", W(4, "snapping", 1, 0.06), 0.45), ("shake", W(4, "bolts", 1, 0.05), 0.8),
             ("flash", W(4, "bolts", 1, 0.05), 0.55)], out="flash", part=None, subject=["hub", "pair"]),
    # 5
    dict(label="E1-wrench", cue=(5,), lines=(5,), set="yard",
         vals={"ind": [("start", 0.0)], "wrench": [("start", 1.0)],
               "wrench_turn": [("start", 0.0), (W(5, "tighten", 1, 0.0), 0.0), (W(5, "nuts", 1, 0.1), 1.0), ("end", 1.0)]},
         cam=[("start", WRENCH_CU), ("end", WRENCH_CU2)], fx=[], out="whip",
         part={"name": "the wrench on a nut", "groups": ["wrench_drive", "nut_top"]}, subject=["wrench"]),
    dict(label="E2-miles", cue=(5, "after"), lines=(5,), set="road", intact=True, tau=[("start", -30.0), ("end", -28.8)],
         cam=[("start", E2_CAM), ("end", push(E2_CAM, 0.04, 1.0))], fx=[], part=None, subject=["rig"]),
    dict(label="E3-hundred", cue=(5, "to"), lines=(5,), set="road", intact=True, tau=[("start", -28.8), ("end", -27.4)],
         cam=[("start", E3_CAM), ("end", push(E3_CAM, 0.05, 2.0))], fx=[], out="zoom", part=None, subject=["rig"]),
    # 6
    dict(label="F1-hubs", cue=(6,), lines=(6,), set="yard", vals={"ind": [("start", 0.0)], "wrench": [("start", 0.0)]},
         cam=[("start", HUBS_CAM), ("end", HUBS_END)], fx=[("circles", W(6, "ten", 1, -0.05), "end", "hubs")], part=None,
         subject=["rig"]),
    dict(label="F2-nuts", cue=(6, "and"), lines=(6,), set="yard", vals={"ind": [("start", 0.0)], "wrench": [("start", 0.0)]},
         cam=[("start", DOLLY), ("end", DOLLY_END, "lin")], fx=[], part=None, subject=["wheels"]),
    dict(label="F3-wrench", cue=(6, "nobody"), lines=(6,), set="yard",
         vals={"ind": [("start", 0.0)], "wrench": [("start", 1.0)],
               "wrench_turn": [("start", 0.0), (W(6, "wrench", 1, 0.0), 0.0), ("end", 1.0)]},
         cam=[("start", push(WRENCH_CU, -0.25, -4.0)), ("end", WRENCH_CU)], fx=[], part=None, subject=["wrench"]),
    dict(label="F4-morning", cue=(6, "every", 1), lines=(6,), set="yard", vals={"ind": [("start", 0.0)], "wrench": [("start", 1.0)]},
         cam=[("start", push(WRENCH_CU, -0.6, -12.0)), ("end", WIDE_END, "io")], fx=[], out="zoom", part=None, subject=["rig"]),
    # 7
    dict(label="G1-arrows", cue=(7,), lines=(7,), set="yard",
         vals={"ind": [("start", 0.0), (W(7, "little", 1, -0.1), 0.0), (W(7, "arrows", 1, 0.2), 1.0), ("end", 1.0)], "wrench": [("start", 0.0)]},
         cam=[("start", ARROWS), ("end", push(ARROWS, 0.05, 3.0))], fx=[],
         part={"name": "the hub's face", "groups": ["nuts", "inds"]}, subject=["hub"]),
    dict(label="G2-pairs", cue=(7, "pointed"), lines=(7,), set="yard", vals={"ind": [("start", 1.0)], "wrench": [("start", 0.0)]},
         cam=[("start", ARROWS2), ("end", push(ARROWS2, 0.05, 3.0))], fx=[("pairs", W(7, "pointed", 1, 0.05), "end", "pairs")],
         part={"name": "two nuts' arrows", "groups": ["ind_pair"]}, subject=["hub"]),
    dict(label="G3-turns", cue=(7, "if"), lines=(7,), set="yard",
         vals={"ind": [("start", 1.0)], "wrench": [("start", 0.0)],
               "crook": [("start", 0.0), (W(7, "turns", 1, -0.05), 0.0), (W(7, "turns", 1, 0.40), 1.0), ("end", 1.0)]},
         cam=[("start", TURN_CU), ("end", push(TURN_CU, 0.05, 3.0))], fx=[("pairs", "start", "end", "pairs")],
         part={"name": "the turning nut", "groups": ["ind_pair"]}, subject=["hub"]),
    dict(label="G4-breaks", cue=(7, "its"), lines=(7,), set="yard", vals={"ind": [("start", 1.0)], "wrench": [("start", 0.0)], "crook": [("start", 1.0)]},
         cam=[("start", push(TURN_CU, 0.05, 3.0)), ("end", push(TURN_CU, 0.16, 9.0))],
         fx=[("freeze", "start", "end"), ("pairs", "start", "end", "pairs"), ("break", W(7, "breaks", 1, 0.0), "end", "pairs"),
             ("circle", W(7, "breaks", 1, 0.1), "end", "crook_lr")], out="whip",
         part={"name": "the crooked arrow", "groups": ["ind_pair"]}, subject=["hub"]),
    # 8
    dict(label="H1-walk", cue=(8,), lines=(8,), set="yard", vals={"ind": [("start", 1.0)], "wrench": [("start", 0.0)], "crook": [("start", 1.0)]},
         cam=[("start", WALK), ("end", WALK_END, "lin")], fx=[], part=None, subject=["wheels"]),
    dict(label="H2-warning", cue=(8, "may"), lines=(8,), set="yard",
         vals={"ind": [("start", 1.0)], "wrench": [("start", 0.0)], "crook": [("start", 1.0)]},
         cam=[("start", CROOK), ("end", push(CROOK, 0.30, 16.0), "in")], fx=[("circle", W(8, "warning", 1, -0.1), "end", "crook_lr")],
         out="zoom", part={"name": "the crooked arrow", "groups": ["ind_pair"]}, subject=["hub"]),
    dict(label="H3-loop", cue=(8, "before"), lines=(8,), set="road", loop=True,
         tau=[("start", -0.30), (W(8, "wheel", 1, 0.0), -0.15), (W(8, "this", 1, 0.0), 0.05), (47.75, 0.30)],
         cam=[("start", H3_CAM), (W(8, "this", 1, 0.0), cam(Rg(-3.4, -2.6, 0.55), Rg(-0.6, 0.4, 0.2), 26.0, fstop=5.6)),
              (48.30, O_A1, "out")],
         fx=[("shake", W(8, "wheel", 1, 0.0), 0.45), ("shake", W(8, "this", 1, 0.0), 0.6)], part=None, subject=["pair"]),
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
    from benchmarks.wheel_off.build_audio import tighten_words
    tw, _, _ = tighten_words(line, _capture()["beats"][line - 1]["words"])
    lead = tw[0]["start"] - 0.06
    s = line_starts()[line - 1]
    out = []
    for w in tw:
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
    hits = [w["start"] for w in words(line) if w["text"].split()[0].strip(".,!?:").lower().replace("’", "'") == word]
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


def _tau_knots(seg) -> tuple[list[float], list[float]]:
    if seg["shot"].get("strobe") is not None:              # one turn of the wheels a frame from the given tau (a straight line)
        tau0 = seg["shot"]["strobe"]
        return [seg["t0"], seg["t1"]], [tau0, tau0 + STROBE * (seg["t1"] - seg["t0"])]
    xs, ys = _knots(seg, seg["shot"]["tau"])
    if seg["shot"].get("loop"):
        # the last second runs at the opening's own speed (so the seam does not jump), then the frame before frame 0
        lx, ly = loop_knot()
        rate = opening_rate()
        mx = lx - 0.45
        if xs[-1] < mx - 0.2:
            xs, ys = xs + [mx], ys + [ly - rate * 0.45]
        xs, ys = xs + [lx], ys + [ly]
    return xs, ys


def opening_rate() -> float:
    """The clock's speed (tau seconds a film second) at frame 0."""
    a1 = segments()[0]
    ax, ay = _knots(a1, a1["shot"]["tau"])
    return (_pchip(ax, ay, 0.0) - _pchip(ax, ay, -1.0 / FPS, extrapolate=True)) * FPS


def loop_knot() -> tuple[float, float]:
    """The last frame's clock: the opening's, one frame before frame 0 (its map run backwards), so the film loops."""
    a1 = segments()[0]
    xs, ys = _knots(a1, a1["shot"]["tau"])
    t_last = (frame_count() - 1) / FPS
    return t_last, _pchip(xs, ys, -1.0 / FPS, extrapolate=True)


def tau_at(seg, t: float) -> float | None:
    if seg["shot"].get("tau") is None:
        return None
    xs, ys = _tau_knots(seg)
    return _pchip(xs, ys, t, extrapolate=True)       # (the shutter's subframes and the frame before frame 0 run on past the knots)


def _value(seg, name: str, t: float):
    """A cutaway's value at film time t through the monotone cubic."""
    spec = seg["shot"]["vals"][name]
    xs, ys = _knots(seg, spec)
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


def _fstop_mix(fa: float, fb: float, u: float) -> float:
    """Between two f-numbers the aperture (1/f) moves, not the f-number: no depth of field (0) is an aperture of nothing, so a key
    with none and one at f/4 pass through f/8 halfway (a straight blend of the numbers went through f/0.4: all blur)."""
    a = (1.0 / fa if fa > 0 else 0.0) * (1.0 - u) + (1.0 / fb if fb > 0 else 0.0) * u
    return 1.0 / a if a > 1e-6 else 0.0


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
                    "fstop": _fstop_mix(ca["fstop"], cb["fstop"], u)}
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


def _camera(seg, t: float) -> dict:
    """The camera at film time t (the shot's keys, the drift, the shakes; a rig-frame road camera carried along the road with the
    rig's clock)."""
    sh = seg["shot"]
    c = _cam_keys(seg, t)
    amp = sh.get("drift", DRIFT if sh["set"] in ("road", "yard") else STUDIO_DRIFT)
    yaw, pitch, roll = _drift(t, amp)
    for e in sh.get("fx", []):
        if e[0] == "shake":
            y2, p2, r2 = _shake(t, _t(e[1], seg["t0"], seg["t1"]), e[2])
            yaw, pitch, roll = yaw + y2, pitch + p2, roll + r2
    c = _turn(c, yaw, pitch, roll)
    if sh["set"] == "road" and sh.get("frame", "rig") == "rig":
        dy = V * tau_at(seg, t)
        c = dict(c, loc=(c["loc"][0], c["loc"][1] + dy, c["loc"][2]), target=(c["target"][0], c["target"][1] + dy, c["target"][2]))
    return c


# ---------------------------------------------------------------- one frame

TRANS_FRAMES = 3                       # a zoom or whip cut spans the outgoing shot's last frames and the incoming's first ones
CIRCLE_STAGGER = 0.07                  # s between one circle of a row and the next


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
        elif k in ("arrow", "circle", "trace", "torque", "bracket", "updown", "pairs", "break"):
            a, b = _t(e[1], seg["t0"], seg["t1"]), _t(e[2], seg["t0"], seg["t1"])
            if a <= t < b + 1e-9:
                dur = {"trace": 0.6, "pairs": 0.45, "torque": max(0.3, b - a), "updown": 0.4}.get(k, 0.32)
                d = {"kind": k, "on": e[3], "progress": round(_ease((t - a) / dur, "out" if k != "torque" else "io"), 5),
                     "age": round(t - a, 4)}
                fx["draw"].append(d)
        elif k == "circles":
            a, b = _t(e[1], seg["t0"], seg["t1"]), _t(e[2], seg["t0"], seg["t1"])
            if a <= t < b + 1e-9:
                fx["draw"].append({"kind": "circles", "on": e[3], "age": round(t - a, 4), "stagger": CIRCLE_STAGGER, "dur": 0.28})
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


def _sec_values(v: dict) -> dict:
    """The cut joint's state from the shot's values: the nut's turn past snug (degrees), the settling (mm of paint squashed flat),
    the stud's stretch and the clamp that follow from them (wheel_model: the stretch is 0.241 mm at the full clamp; settling by the
    stretch plus the joint's own squeeze, 0.265 mm, drains it all)."""
    turn = v.get("turn", 0.0)
    settle = v.get("settle", 0.0)
    snug = min(1.0, max(0.0, turn / T_SNUG))
    clamp = max(0.0, snug - settle / SETTLE_GONE)
    out = {"turn": round(turn, 4), "settle": round(settle, 5), "clamp": round(clamp, 5), "stretch_mm": round(0.241 * clamp, 5),
           "gap_mm": round(max(0.0, settle - SETTLE_GONE * snug), 5)}
    for k in ("spring", "spring_ext", "arrows", "ghost", "paper", "paint_glow", "shift"):
        out[k] = round(v.get(k, 0.0), 5)
    out["arrows"] = round(out["arrows"] * clamp, 5)            # the arrows show the clamp that is left
    return out


def frame_state(f: int, segs=None) -> dict:
    segs = segs or segments()
    ft = f / FPS
    i = next((j for j, x in enumerate(segs) if x["t0"] <= ft < x["t1"]), len(segs) - 1)
    seg = segs[i]
    sh = seg["shot"]
    u = min(1.0, max(0.0, (ft - seg["t0"]) / (seg["t1"] - seg["t0"])))
    kd = next((k for k in cards() if k["t0"] <= ft < k["t1"]), None)
    shutter = sh.get("shutter", SHUTTER)
    st = {"frame": f, "film_t": ft, "segment": seg["label"], "set": sh["set"], "u": round(u, 5), "t": round(ft - seg["t0"], 5),
          "reveal": seg["reveal"], "part": sh.get("part"), "card": kd["text"] if kd else None,
          "card_age": round(ft - kd["t0"], 5) if kd else None, "subject": list(sh.get("subject", [])),
          "cam": _camera(seg, ft), "cam_sh": [_camera(seg, ft - shutter / 2), _camera(seg, ft + shutter / 2)],
          "fx": _fx(segs, i, f)}
    if sh["set"] == "road":
        tau = tau_at(seg, ft)
        st["tau"] = round(tau, 6)
        frozen = any(e[0] == "freeze" for e in sh.get("fx", []))
        st["tau_sh"] = [round(tau, 6)] * 2 if frozen else [round(tau_at(seg, ft - shutter / 2), 6), round(tau_at(seg, ft + shutter / 2), 6)]
        st["intact"] = bool(sh.get("intact", False))
        st["indicators"] = False
        st["strobe"] = sh.get("strobe") is not None
    elif sh["set"] == "yard":
        v = {k: _value(seg, k, ft) for k in sh["vals"]}
        st["yard"] = {k: round(x, 5) for k, x in v.items()}
    else:
        v = {k: _value(seg, k, ft) for k in sh["vals"]}
        if "shift" in v:
            v["shift"] = v["shift"] * math.sin(2 * math.pi * 2.2 * (ft - seg["t0"]))     # up and down with each turn of the wheel
        st["sec"] = _sec_values(v)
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
    """What each line says is happening is on screen while it is said: the pair in the air from frame 0 and the wheels flying back
    on (line 1), the nut turning and the stretch, the clamp (2), the stretch beside its ghost, the papers, the paint squashing, the
    clamp draining (3), the nut where it was, the stack shifting, the nuts working off, the studs snapping (4), the wrench turning
    (5), the hubs circled (6), the arrows coming on, a nut turning (7), and the pair flying again at the end (8)."""
    from benchmarks.wheel_off import wheel_sim as ws
    segs = segs or segments()
    problems = []

    def sts(label):
        s = next(x for x in segs if x["label"] == label)
        return [frame_state(f, segs) for f in range(int(math.ceil(s["t0"] * FPS)), int(math.ceil(s["t1"] * FPS)))]

    a1 = sts("A1-flight")
    if not all(x["tau"] > 0.3 and ws.wheel_state(0, x["tau"])["c"][2] > R_LOADED + 0.25 for x in a1[:FPS * 2]):
        problems.append("A1 does not open on the pair in the air (the event's peak) for its first two seconds")
    a3 = [x["tau"] for x in sts("A3-rewind")]
    if not (a3[0] > 1.0 and a3[-1] <= -3.0 and all(b <= a + 1e-9 for a, b in zip(a3, a3[1:]))):
        problems.append("the rewind does not fly the wheels and all ten nuts back on")
    b2 = [x["sec"] for x in sts("B2-tighten")]
    if not (b2[0]["clamp"] < 0.01 and b2[-1]["clamp"] > 0.99):
        problems.append("line 2: the nut is not tightened into its clamp")
    if max(x["sec"]["spring"] for x in sts("B3-spring")) < 0.99:
        problems.append("line 2: no spring")
    if max(x["sec"]["arrows"] for x in sts("B4a-clamp")) < 0.99:
        problems.append("line 2: the clamp's arrows do not come on")
    if max(x["sec"]["ghost"] for x in sts("C2-tiny")) < 0.99 or max(x["sec"]["paper"] for x in sts("C3-paper")) < 0.99:
        problems.append("line 3: the stretch beside its ghost or the two papers are not shown")
    c4 = [x["sec"]["settle"] for x in sts("C4-paint")]
    if not (c4[0] < 1e-6 and c4[-1] > 0.09):
        problems.append("line 3: the paint does not squash")
    c5 = [x["sec"]["arrows"] for x in sts("C5-drain")]
    if not (c5[0] > 0.5 and c5[-1] < 1e-6):
        problems.append("line 3: the clamp does not drain away")
    d1 = sts("D1-never")
    if not all(abs(x["sec"]["turn"] - T_SNUG) < 1e-6 for x in d1):
        problems.append("line 4: the nut moved")
    if max(abs(x["sec"]["shift"]) for x in sts("D2-shifts")) < 0.9:
        problems.append("line 4: the wheel does not shift")
    d3 = [x["tau"] for x in sts("D3-loose")]
    gone = [k for k, t in zip(ws.GONE, ws.T_GONE) if d3[0] < t < d3[-1]]
    if len(gone) < 4:
        problems.append(f"line 4: only {len(gone)} nuts work loose in D3")
    d4 = [x["tau"] for x in sts("D4-snap")]
    if not (d4[0] < min(ws.T_SNAP) and d4[-1] > 0.0):
        problems.append("line 4: the studs do not snap and the pair does not come off")
    if max(x["yard"]["wrench_turn"] for x in sts("E1-wrench")) < 0.99:
        problems.append("line 5: the wrench does not turn")
    if not any(d["kind"] == "circles" and d["on"] == "hubs" for x in sts("F1-hubs") for d in x["fx"]["draw"]):
        problems.append("line 6: the hubs are not circled")
    g1 = [x["yard"]["ind"] for x in sts("G1-arrows")]
    if not (g1[0] < 0.01 and g1[-1] > 0.99):
        problems.append("line 7: the arrows do not come on")
    if max(x["yard"]["crook"] for x in sts("G3-turns")) < 0.99:
        problems.append("line 7: no nut turns")
    h3 = [x["tau"] for x in sts("H3-loop")]
    if not (h3[0] < min(ws.T_SNAP) and h3[-1] > 0.3):
        problems.append("line 8 does not end on the pair flying off")
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def loop_seam() -> dict:
    """The last frame is the frame before frame 0: the same camera (the drift is periodic, the rig-frame keys carried by the same
    clock) and the opening's clock one frame earlier, running at the same speed."""
    n = frame_count()
    a, z = frame_state(0), frame_state(n - 1)
    zz = frame_state(n - 2)
    a1 = segments()[0]
    xs, ys = _knots(a1, a1["shot"]["tau"])
    before = _pchip(xs, ys, -1.0 / FPS, extrapolate=True)
    cam0 = _camera(dict(a1), -1.0 / FPS)                        # the opening's camera one frame before frame 0
    problems = []
    if z["segment"] != SHOTS[-1]["label"] or z["set"] != a["set"]:
        problems.append("the last shot is not the opening's scene")
    if abs(z["tau"] - before) > 1e-4:
        problems.append(f"the last frame's clock {z['tau']:.4f} is not the one before frame 0 ({before:.4f})")
    v_end, v_0 = (z["tau"] - zz["tau"]) * FPS, (frame_state(1)["tau"] - a["tau"]) * FPS
    if abs(v_end - v_0) > 0.02:
        problems.append(f"the clock runs at {v_end:.3f}x into the seam and {v_0:.3f}x out of it")
    d = max(max(abs(p - q) for p, q in zip(z["cam"]["loc"], cam0["loc"])), max(abs(p - q) for p, q in zip(z["cam"]["target"], cam0["target"])),
            abs(z["cam"]["lens"] - cam0["lens"]) / 100)
    if d > 2e-3:
        problems.append(f"the last frame's camera is {d:.4f} off the opening's")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "tau_end": round(z["tau"], 4),
            "tau_before_0": round(before, 4), "speed_in": round(v_end, 4), "speed_out": round(v_0, 4)}


def every_frame(segs=None) -> dict:
    """Every frame's state evaluates (a knot past its shot's end, a missing value... fail here in seconds, not in the renderer)."""
    segs = segs or segments()
    problems = []
    for f in range(frame_count()):
        try:
            frame_state(f, segs)
        except Exception as e:                                   # noqa: BLE001 (every failure is reported, with its frame)
            problems.append(f"frame {f}: {e}")
    return {"status": "FAIL" if problems else "PASS", "problems": problems[:10], "failed": len(problems)}


if __name__ == "__main__":
    sg = segments()
    from benchmarks.hook_gate import first_second
    print(json.dumps({"frames": frame_count(), "every_frame": every_frame(sg), "first_second": first_second(cards(), first_word_s()), "pace": pace(sg),
                      "alignment": scene_alignment(sg), "action": visible_action(sg), "loop": loop_seam(),
                      "cards": [(k_["text"], round(k_["t0"], 2), round(k_["t1"], 2)) for k_ in cards()],
                      "shots": [(x["label"], round(x["t0"], 3), round(x["t1"] - x["t0"], 2)) for x in sg]}, indent=None))
