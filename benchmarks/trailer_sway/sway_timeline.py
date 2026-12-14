"""EP.64 timeline: why one box in the wrong spot can make a trailer flip the car towing it. 55.8 s, one chain (problem -> fix -> new
problem -> fix -> new problem -> fix), frame 1 at the event's peak (the camper on its side and the cherry sedan half over, both
sliding), a card from frame 0 and the voice at once, and a last shot that runs into the first frame (the loop).

Lines and shots:
1. This trailer just flipped the car towing it.  A1 (held, slow motion, then on) the trailer slamming onto its side, the car rolling
   over with it ("ONE BOX").
2. It all started with one heavy box in the wrong spot.  B1 the rig cruising, its shell turned to glass: the crate glowing at the
   back wall ("WRONG SPOT").
3. Ten seconds earlier, | it was just a little wiggle at sixty miles an hour.  C1 the crash rewound.  C2 chasing the rig: a small
   wag, its arcs drawn ("60 MPH").
4. A trailer hangs on the hitch ball | like a pendulum, and with its weight too far back, | every swing comes back bigger.
   D1 close on the coupler swinging on the ball.  D2 from above, the shell glass (the crate at the back), the swing's arcs.
   D3 the swings growing ("BIGGER").
5. Here's the box: behind the wheels, | it lifts weight off the trailer's nose, | so almost nothing presses down on the ball.
   E1 side on, the shell glass, the crate behind the axle ("BEHIND THE WHEELS").  E2 the lever drawn: the axle a pivot, the crate's
   weight down, the nose up.  E3 close on the ball, its load's arrow shrinking ("0 LB").
6. Load it ahead of the axle instead, | so about a tenth of the trailer's weight presses on the ball, | and every swing dies out.
   F1 side on: the crate slides to the front locker.  F2 the ball, the arrow pressing down ("1/10").  F3 chasing: the swings
   shrink ("DIES OUT").
7. But a passing semi shoves a wall of air | into even a well-loaded trailer.  G1 low between the lanes: the semi's nose comes up
   on the trailer.  G2 from above: its bow wave shoves the trailer ("WALL OF AIR").
8. That's why many hitches clamp the ball between friction pads: | the trailer still turns, | but every swing gets braked.
   H1 the friction-pad coupling on the ball, its pads seen through it gripping ("FRICTION PADS").  H2 a lane change, the trailer
   following.  H3 from above: the semi's shove, the swings dying fast ("BRAKED").
9. And if it sways anyway, | don't hit the car's brakes: | the trailer keeps coming and shoves the car sideways.
   I1 chasing the swaying rig.  I2 the car's brake lamps come on ("NO CAR BRAKES").  I3 from above: the trailer's push at the ball
   and the car's tail shoved aside.
10. Brake only the trailer, with the lever on the brake controller: | it drags behind like an anchor | and pulls itself straight.
   J1 the controller, its lever slid ("TRAILER BRAKES ONLY").  J2 low behind the trailer, its brake lamps lit, the pull drawn
   ("ANCHOR").  J3 from above: the trailer straightens.
11. Brake the car instead, | and the trailer wins.  K1 chasing the big sway: the car's brake lamps come on.  K2 the crash coming,
   slowing into the first frame (the loop) ("TRAILER WINS").

The runs' clocks (sway_sim: "flip", "front", "semi", "pads", "carbrake", "trailerbrake", "turn", "steady") and the cutaways' values
are mapped from film time through knots (monotone cubic: speed ramps, slow motion, holds), so nothing jumps. Road cameras ride with
the rig (frame "rig": their keys from the car's centre of mass on the road, world axes; frame "car": turned with the car's heading
too) unless a shot says "world". The hand-held drift is periodic over the film, so the loop has no seam."""
from __future__ import annotations

import functools
import json
import math
from pathlib import Path

import numpy as np

from benchmarks.trailer_sway import sway_geom as _g
from benchmarks.wheel_off.wheel_timeline import _ease, _fstop_mix, _pchip, _shake, _turn

FPS = 24
ROOT = Path(__file__).resolve().parents[2]
AUDIO_DIR = ROOT / "examples/episodes/ep64-audio"
SHUTTER = 0.5 / FPS                    # a 180-degree shutter (film s)
T_PEAK = 10.45                         # the flip run's frame 1 (a test checks: the trailer near 80 degrees over, the car near 48)
RUN_Y0 = {"flip": -700.0, "back": -700.0, "front": -60.0, "steady": -380.0, "semi": 120.0, "pads": 120.0, "carbrake": 120.0,
          "trailerbrake": 120.0, "turn": -520.0}             # world y of each run's start (EP.62's road; x: sway_sim.RUN_X)
SEMI_RUNS = ("semi", "pads", "carbrake", "trailerbrake")
CRASH_FROM = 8.0                       # the flip run from its first tip-up (the trailer onto two wheels, back, then over)
STUDIO = (0.0, 0.0, 400.0)             # the controller's studio (high over the world's origin, out of every road shot)
FRONT_Y, BACK_Y = round(_g.BOX_FRONT, 4), round(_g.BOX_BACK, 4)        # the crate's two places (sway_geom)
FRONT_LB = round(_g.trailer_mass_props(_g.BOX_FRONT)["tongue_lb"], 2)  # the ball's load with it in front (about a tenth)
BACK_LB = round(_g.trailer_mass_props(_g.BOX_BACK)["tongue_lb"], 2)    # and at the back (about nothing)
# shots whose captions sit low (assemble_hydro_film.CAPTION_MARGIN_V_LOW: the bottom at 1460 px), under what is drawn mid-frame.
# The preview's stills (run 49094661517) showed the middle captions on the crate's circle (B1), the ball's (D1), the axle's line
# (E1), the fulcrum (F1), the air (G1), the pads' circle (H1), the brake lamps' circle (I2), the knob's (J1), the drag arrows (J2).
# Not the top views with the swing's dots at the trailer's tail (low captions would land on them).
CAPTION_LOW = ("B1-box", "D1-ball", "E1-behind", "E2-lever", "E3-zero", "F1-move", "F2-tenth", "G1-semi", "H1-pads", "I2-brakes",
               "I3-shove", "J1-lever", "J2-anchor")

CARDS = [("ONE BOX", 0.0, (2,)), ("WRONG SPOT", (2, "wrong"), (3,)),
         ("60 MPH", (3, "sixty"), (4,)), ("BIGGER", (4, "bigger"), (5,)),
         ("BEHIND THE WHEELS", (5, "behind"), (5, "it")), ("0 LB", (5, "nothing"), (6,)),
         ("1/10", (6, "tenth"), (6, "and")), ("DIES OUT", (6, "dies"), (7,)),
         ("WALL OF AIR", (7, "wall"), (8,)), ("FRICTION PADS", (8, "friction"), (8, "the", 2)),
         ("BRAKED", (8, "braked"), (9,)), ("NO CAR BRAKES", (9, "don't"), (9, "the", 2)),
         ("TRAILER BRAKES ONLY", (10, "brake", 2), (10, "it")), ("ANCHOR", (10, "anchor"), (11,)),
         ("TRAILER WINS", (11, "wins"), 60.0)]
REVEAL = "E1-behind"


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


def slide(c: dict, dx=0.0, dy=0.0, dz=0.0, lens=0.0) -> dict:
    """The camera and its target moved together (a dolly)."""
    return cam(tuple(a + d for a, d in zip(c["loc"], (dx, dy, dz))), tuple(a + d for a, d in zip(c["target"], (dx, dy, dz))),
               c["lens"] + lens, c["roll"], c["fstop"])


def Su(dx, dy, dz) -> tuple:
    """A world point in the controller's studio."""
    return (STUDIO[0] + dx, STUDIO[1] + dy, STUDIO[2] + dz)


# the rig (frame "rig": x across (+ right), y along the road from the car's centre of mass, z up from the road; the ball at
# y = -2.18, the trailer's axle at -6.18, its back wall at -8.33)
CHASE_R = cam((2.8, -20.0, 4.0), (0.0, -3.6, 1.2), 40.0)
TOP = cam((0.0, -9.6, 25.0), (0.0, -4.6, 0.0), 52.0)                 # from above (its top towards the road ahead)
TOP_HI = cam((0.0, -9.0, 30.0), (0.0, -4.4, 0.0), 50.0)
XR_TOP = cam((2.6, -15.5, 9.0), (0.0, -6.2, 0.9), 34.0)              # high behind on the right: the glass shell, the crate inside
REWIND = cam((-3.5, -13.0, 7.5), (-0.5, -3.0, 0.6), 30.0)
CHASE_HI = cam((-3.4, -19.5, 7.2), (0.0, -3.8, 0.9), 40.0)            # behind on the left, high: the car seen over the trailer
CHASE_RHI = cam((3.6, -19.0, 6.5), (-0.3, -3.6, 1.0), 40.0)          # behind on the right, high (the semi passing on the left)
XR_CRATE = cam((1.6, -10.2, 2.9), (0.0, -7.97, 0.86), 42.0)           # close behind the glass shell: the crate at the back
SIDE_BOX = cam((6.5, -7.0, 2.6), (0.0, -7.0, 0.8), 34.0)              # the right side, close and a little high: crate and wheels
LEVER_34 = cam((5.5, -13.5, 5.0), (0.0, -5.0, 0.7), 30.0)            # rear three-quarter, high: the floor from ball to back wall
SEMI_VIEW = cam((-2.0, 0.6, 1.6), (-1.6, -16.0, 1.3), 32.0)          # beside the car between the lanes, looking back: the semi coming
TURN_34 = cam((6.0, 12.0, 6.0), (0.0, -3.0, 0.8), 30.0)              # ahead on the right, high: the rig round the bend
TAIL_HI = cam((1.5, -3.4, 2.0), (0.3, -2.0, 0.75), 32.0)              # (car frame) over the car's tail on the right: its lamps
WHEELS_HI = cam((3.2, -11.6, 2.4), (0.6, -6.4, 0.45), 30.0)          # behind on the right, looking down at its wheel and lamps
TOP_R = cam((1.5, -9.6, 25.0), (1.2, -4.6, 0.0), 52.0)               # TOP a little right (the semi along its left edge)
# the hitch (frame "car": turned with the car; the ball at (0, -2.18, 0.445))
BALL_CU = cam((0.95, -2.55, 0.78), (0.0, -2.25, 0.45), 40.0, fstop=5.6)   # (car frame) on the right, just behind the ball
BALL_SIDE = cam((1.05, -2.62, 0.62), (0.0, -2.30, 0.47), 40.0, fstop=5.6)
PADS_CU = cam((0.42, -2.78, 0.78), (0.0, -2.22, 0.46), 60.0, fstop=8.0)
PADS_WIDE = cam((0.85, -3.15, 1.00), (0.0, -2.26, 0.46), 42.0, fstop=5.6)   # the coupling on the ball, the car's tail over it
# the controller's studio (world)
CTRL = cam(Su(0.10, 0.36, 0.08), Su(0.0, 0.0, -0.004), 40.0, fstop=4.0)
CTRL2 = cam(Su(0.09, 0.30, 0.05), Su(0.015, 0.0, -0.012), 58.0, fstop=4.0)    # (towards the knob's end of the slot)

DRIFT = 0.20                            # degrees: the hand-held camera's slow wander outdoors
STUDIO_DRIFT = 0.05


O_A1 = cam((5.5, 10.5, 5.0), (-2.6, -0.8, 0.7), 26.0)              # (rig frame, tracking) ahead on the right, high: both going over
A1_END = cam((6.2, 12.0, 5.4), (-1.9, 2.2, 0.6), 27.0)
K2_IN = cam((7.5, 24.0, 3.4), (-0.6, -3.5, 1.1), 30.0)              # far ahead on the right: the rig swinging towards it

# Each shot: label, cue (the cut), lines, set ("road": a run of sway_sim with its clock as knots [(when, t)], cameras in the rig's
# frame unless frame says "car" or "world"; "studio": the controller, values "vals"), camera keys [(when, cam[, ease])], its
# values (xray, glow, box_y, tongue_lb, pads, clamp), its effects, the cut out of it, the part it closes in on, the subject.
SHOTS = [
    # 1
    dict(label="A1-flip", cue=0.0, lines=(1,), set="road", run="flip",
         clock=[("start", T_PEAK), (1.15, T_PEAK + 0.36), ("end", T_PEAK + 1.30)],
         cam=[("start", O_A1), ("end", A1_END)], fx=[("shake", 0.42, 0.5)], out="whip", part=None, subject=["car", "trailer"]),
    # 2
    dict(label="B1-box", cue=(2,), lines=(2,), set="road", run="steady", clock=[("start", 0.5), ("end", 3.5)],
         vals={"xray": [("start", 0.0), (W(2, "box", 1, -0.5), 0.0), (W(2, "box", 1, 0.1), 1.0)],
               "glow": [("start", 0.0), (W(2, "box", 1, 0.0), 0.0), (W(2, "wrong", 1, 0.0), 1.0)]},
         cam=[("start", XR_TOP), (W(2, "box", 1, 0.3), XR_CRATE), ("end", push(XR_CRATE, 0.05, 2.0))],
         fx=[("circle", W(2, "wrong", 1, 0.0), "end", "box")],
         part={"name": "the box", "groups": ["box"]}, subject=["trailer"]),
    # 3
    dict(label="C1-rewind", cue=(3,), lines=(3,), set="road", run="flip", clock=[("start", 11.8), ("end", 0.6)],
         cam=[("start", REWIND), ("end", push(REWIND, 0.05, 2.0))], fx=[("rewind", "start", "end", None)], part=None,
         subject=["car", "trailer"]),
    dict(label="C2-wiggle", cue=(3, "it"), lines=(3,), set="road", run="flip", clock=[("start", 0.6), ("end", 3.3)],
         cam=[("start", CHASE_HI), ("end", push(CHASE_HI, 0.06, 2.0))], fx=[("swing", W(3, "wiggle", 1, -0.2), "end", "tail")],
         part=None, subject=["car", "trailer"]),
    # 4
    dict(label="D1-ball", cue=(4,), lines=(4,), set="road", run="flip", frame="car", clock=[("start", 3.3), ("end", 5.04)],
         cam=[("start", BALL_CU), ("end", push(BALL_CU, 0.10, 4.0))], fx=[("circle", W(4, "ball", 1, 0.0), "end", "ball")],
         part={"name": "the coupler on the ball", "groups": ["coupler"]}, subject=["car", "trailer"]),
    dict(label="D2-pendulum", cue=(4, "like"), lines=(4,), set="road", run="flip", clock=[("start", 5.04), ("end", 7.0)],
         vals={"xray": [("start", 0.0), (W(4, "weight", 1, -0.3), 0.0), (W(4, "weight", 1, 0.2), 1.0)],
               "glow": [("start", 0.0), (W(4, "weight", 1, 0.0), 0.0), (W(4, "back", 1, 0.0), 1.0)]},
         cam=[("start", TOP), ("end", push(TOP, 0.05, 3.0))], fx=[("swing", "start", "end", "tail"), ("pivot", "start", "end", "ball")],
         part=None, subject=["car", "trailer"]),
    dict(label="D3-bigger", cue=(4, "every"), lines=(4,), set="road", run="flip", clock=[("start", 7.0), ("end", 8.22)],
         cam=[("start", TOP_HI), ("end", push(TOP_HI, 0.04, 2.0))], fx=[("swing", "start", "end", "tail")], out="zoom",
         part=None, subject=["car", "trailer"]),
    # 5
    dict(label="E1-behind", cue=(5,), lines=(5,), set="road", run="steady", clock=[("start", 0.5), ("end", 2.8)],
         vals={"xray": [("start", 1.0)], "glow": [("start", 0.0), (W(5, "box", 1, 0.0), 0.0), (W(5, "box", 1, 0.35), 1.0)]},
         cam=[("start", SIDE_BOX), ("end", push(SIDE_BOX, 0.05, 2.0))], fx=[("circle", W(5, "box", 1, 0.0), "end", "box"),
                                                                     ("axle", W(5, "wheels", 1, 0.0), "end", "axle")],
         part={"name": "the box behind the wheels", "groups": ["box", "wheels_tr"]}, subject=["trailer"]),
    dict(label="E2-lever", cue=(5, "it"), lines=(5,), set="road", run="steady", clock=[("start", 2.8), ("end", 4.7)],
         vals={"xray": [("start", 1.0)], "glow": [("start", 1.0)]},
         cam=[("start", LEVER_34), ("end", push(LEVER_34, 0.04, 2.0))], fx=[("lever", W(5, "lifts", 1, -0.1), "end", "back")],
         part=None, subject=["trailer"]),
    dict(label="E3-zero", cue=(5, "so"), lines=(5,), set="road", run="steady", frame="car", clock=[("start", 4.7), ("end", 7.1)],
         vals={"tongue_lb": [("start", FRONT_LB), (W(5, "nothing", 1, -0.4), FRONT_LB), (W(5, "presses", 1, 0.1), BACK_LB)]},
         cam=[("start", BALL_SIDE), ("end", push(BALL_SIDE, 0.06, 3.0))], fx=[("force", "start", "end", "ball")], out="whip",
         part={"name": "the ball", "groups": ["coupler"]}, subject=["car", "trailer"]),
    # 6
    dict(label="F1-move", cue=(6,), lines=(6,), set="road", run="steady", clock=[("start", 0.6), ("end", 2.6)],
         vals={"xray": [("start", 1.0)], "glow": [("start", 1.0)],
               "box_y": [("start", BACK_Y), (W(6, "ahead", 1, -0.05), BACK_Y), (W(6, "instead", 1, 0.0), FRONT_Y)]},
         cam=[("start", SIDE_BOX), ("end", slide(SIDE_BOX, dy=2.6, lens=-2.0))], fx=[("lever", W(6, "axle", 1, 0.0), "end", "front"),
                                                                            ("axle", "start", "end", "axle")],
         part=None, subject=["trailer"]),
    dict(label="F2-tenth", cue=(6, "so"), lines=(6,), set="road", run="steady", frame="car", box_y=FRONT_Y, clock=[("start", 2.6), ("end", 5.5)],
         vals={"tongue_lb": [("start", BACK_LB), (W(6, "tenth", 1, -0.3), BACK_LB), (W(6, "presses", 1, 0.0), FRONT_LB)]},
         cam=[("start", BALL_SIDE), ("end", push(BALL_SIDE, 0.06, 3.0))], fx=[("force", "start", "end", "ball")],
         part={"name": "the ball", "groups": ["coupler"]}, subject=["car", "trailer"]),
    dict(label="F3-dies", cue=(6, "and"), lines=(6,), set="road", run="front", clock=[("start", 0.55), ("end", 4.9)],
         cam=[("start", TOP), ("end", push(TOP, 0.04, 2.0))], fx=[("swing", "start", "end", "tail")], out="zoom", part=None,
         subject=["car", "trailer"]),
    # 7
    dict(label="G1-semi", cue=(7,), lines=(7,), set="road", run="semi", box_y=FRONT_Y, clock=[("start", -1.3), ("end", 1.0)],
         cam=[("start", SEMI_VIEW), ("end", push(SEMI_VIEW, 0.04, 2.0))], fx=[("air", W(7, "shoves", 1, 0.0), "end", "flank")],
         part=None, subject=["trailer"]),
    dict(label="G2-shove", cue=(7, "into"), lines=(7,), set="road", run="semi", box_y=FRONT_Y, clock=[("start", 1.0), ("end", 2.95)],
         cam=[("start", TOP), ("end", push(TOP, 0.04, 2.0))], fx=[("swing", "start", "end", "tail")], out="whip", part=None,
         subject=["car", "trailer"]),
    # 8
    dict(label="H1-pads", cue=(8,), lines=(8,), set="road", run="pads", frame="car", stab=True, box_y=FRONT_Y,
         clock=[("start", 3.4), ("end", 7.0)],
         vals={"xray": [("start", 0.0), (W(8, "clamp", 1, -0.1), 0.0), (W(8, "clamp", 1, 0.4), 1.0)],
               "pads": [("start", 0.0), (W(8, "friction", 1, 0.0), 0.0), (W(8, "pads", 1, 0.0), 1.0)],
               "clamp": [("start", 0.0), (W(8, "clamp", 1, 0.0), 0.0), (W(8, "clamp", 1, 0.3), 1.0)]},
         cam=[("start", PADS_WIDE), (W(8, "clamp", 1, -0.1), PADS_CU), ("end", push(PADS_CU, 0.08, 6.0))],
         fx=[("circle", W(8, "pads", 1, 0.0), "end", "pads")],
         part={"name": "the friction pads", "groups": ["pads"]}, subject=["car", "trailer"]),
    dict(label="H2-turns", cue=(8, "the", 2), lines=(8,), set="road", run="turn", stab=True, box_y=FRONT_Y,
         clock=[("start", 0.6), ("end", 4.6)], cam=[("start", TURN_34), ("end", push(TURN_34, 0.05, 2.0))], fx=[], part=None,
         subject=["car", "trailer"]),
    dict(label="H3-braked", cue=(8, "but"), lines=(8,), set="road", run="pads", stab=True, box_y=FRONT_Y,
         clock=[("start", 1.5), ("end", 5.3)],
         vals={"pads": [("start", 1.0)]},
         cam=[("start", TOP), ("end", push(TOP, 0.04, 2.0))], fx=[("swing", "start", "end", "tail"), ("pads", "start", "end", "ball")],
         part=None, subject=["car", "trailer"]),
    # 9
    dict(label="I1-sways", cue=(9,), lines=(9,), set="road", run="carbrake", box_y=FRONT_Y, clock=[("start", 1.0), ("end", 2.55)],
         cam=[("start", CHASE_RHI), ("end", push(CHASE_RHI, 0.05, 2.0))], fx=[("swing", "start", "end", "tail")], part=None,
         subject=["car", "trailer"]),
    dict(label="I2-brakes", cue=(9, "don't"), lines=(9,), set="road", run="carbrake", box_y=FRONT_Y, frame="car",
         clock=[("start", 2.45), ("end", 3.1)],
         cam=[("start", TAIL_HI), ("end", push(TAIL_HI, 0.06, 3.0))], fx=[("circle", W(9, "brakes", 1, 0.0), "end", "lamps")],
         part=None, subject=["car"]),
    dict(label="I3-shove", cue=(9, "the", 2), lines=(9,), set="road", run="carbrake", box_y=FRONT_Y, clock=[("start", 3.1), ("end", 5.6)],
         cam=[("start", TOP_R), ("end", push(TOP_R, 0.04, 2.0))], fx=[("push", W(9, "keeps", 1, 0.0), "end", "ball"),
                                                                 ("shove", W(9, "sideways", 1, 0.0), "end", "car_tail")],
         out="whip", part=None, subject=["car", "trailer"]),
    # 10
    dict(label="J1-lever", cue=(10,), lines=(10,), set="studio",
         vals={"lever": [("start", 0.0), (W(10, "lever", 1, 0.0), 0.0), (W(10, "lever", 1, 0.45), 1.0)],
               "lamp": [("start", 0.0), (W(10, "lever", 1, 0.15), 0.0), (W(10, "lever", 1, 0.5), 1.0)]},
         cam=[("start", CTRL), ("end", CTRL2)], fx=[("circle", W(10, "lever", 1, 0.2), "end", "lever")],
         part={"name": "the controller's lever", "groups": ["controller"]}, subject=["controller"]),
    dict(label="J2-anchor", cue=(10, "it"), lines=(10,), set="road", run="trailerbrake", box_y=FRONT_Y,
         clock=[("start", 2.95), ("end", 4.3)],
         cam=[("start", WHEELS_HI), ("end", push(WHEELS_HI, 0.06, 2.0))], fx=[("anchor", W(10, "drags", 1, 0.0), "end", "tail")],
         part=None, subject=["trailer"]),
    dict(label="J3-straight", cue=(10, "and"), lines=(10,), set="road", run="trailerbrake", box_y=FRONT_Y,
         clock=[("start", 4.3), ("end", 6.9)],
         cam=[("start", TOP), ("end", push(TOP, 0.04, 2.0))], fx=[("swing", "start", "end", "tail")], part=None,
         subject=["car", "trailer"]),
    # 11
    dict(label="K1-carbrake", cue=(11,), lines=(11,), set="road", run="flip", clock=[("start", 6.9), ("end", 8.6)],
         cam=[("start", CHASE_R), ("end", push(CHASE_R, 0.06, 2.0))], fx=[], part=None, subject=["car", "trailer"]),
    dict(label="K2-loop", cue=(11, "and"), lines=(11,), set="road", run="flip", loop=True,
         clock=[("start", 8.6), (W(11, "trailer", 1, 0.0), 9.75)],
         cam=[("start", K2_IN), ("end", O_A1, "out")], fx=[], part=None, subject=["car", "trailer"]),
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
    """The line's words in film seconds (the capture's timings after the build's pause cuts, the line's lead trimmed to 0.06 s)."""
    from benchmarks.trailer_sway.build_audio import tighten_words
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
    return frame_count() / FPS


def cards() -> list[dict]:
    return [{"text": txt, "t0": at(a), "t1": min(at(b), film_seconds())} for txt, a, b in CARDS]


@functools.lru_cache(maxsize=None)
def segments() -> tuple:
    tt = [at(s["cue"]) for s in SHOTS] + [total_seconds()]
    return tuple({"label": s["label"], "t0": tt[i], "t1": tt[i + 1], "lines": s["lines"], "part": s.get("part"),
                  "reveal": s["label"] == REVEAL, "shot": s, "index": i} for i, s in enumerate(SHOTS))


# ---------------------------------------------------------------- curves

def _knots(seg, pts_spec) -> tuple[list[float], list]:
    pts = [(_t(w, seg["t0"], seg["t1"]), v) for w, v in pts_spec]
    xs = [p[0] for p in pts]
    if any(b <= a for a, b in zip(xs, xs[1:])):
        raise ValueError(f"{seg['label']}: knots out of order {xs}")
    return xs, [p[1] for p in pts]


def _clock_knots(seg) -> tuple[list[float], list[float]]:
    xs, ys = _knots(seg, seg["shot"]["clock"])
    if seg["shot"].get("loop"):
        lx, ly = loop_knot()
        rate = opening_rate()
        mx = lx - 0.45
        if xs[-1] < mx - 0.2:
            xs, ys = xs + [mx], ys + [ly - rate * 0.45]
        xs, ys = xs + [lx], ys + [ly]
    return xs, ys


def opening_rate() -> float:
    """The run's clock speed (s a film second) at frame 0."""
    a1 = segments()[0]
    ax, ay = _knots(a1, a1["shot"]["clock"])
    return (_pchip(ax, ay, 0.0) - _pchip(ax, ay, -1.0 / FPS, extrapolate=True)) * FPS


def loop_knot() -> tuple[float, float]:
    """The last frame's clock: the opening's one frame before frame 0, so the film loops."""
    a1 = segments()[0]
    xs, ys = _knots(a1, a1["shot"]["clock"])
    return (frame_count() - 1) / FPS, _pchip(xs, ys, -1.0 / FPS, extrapolate=True)


def clock_at(seg, t: float) -> float | None:
    if seg["shot"].get("clock") is None:
        return None
    xs, ys = _clock_knots(seg)
    if len(xs) == 1:
        return float(ys[0])
    return _pchip(xs, ys, t, extrapolate=True)


def _value(seg, name: str, t: float, default=None):
    spec = (seg["shot"].get("vals") or {}).get(name)
    if spec is None:
        return default
    xs, ys = _knots(seg, spec)
    return _pchip(xs, ys, t)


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
    """Hand-held wander (yaw, pitch, roll in degrees): slow sines whose periods divide the film's length (no seam at the loop)."""
    T = film_seconds()
    out = []
    for ks, ph in (((7, 11, 17), (0.3, 1.7, 2.9)), ((5, 13, 19), (2.1, 0.4, 1.1)), ((3, 9, 15), (1.3, 2.2, 0.6))):
        out.append(amp * sum(math.sin(2 * math.pi * k * t / T + p) / (j + 1) for j, (k, p) in enumerate(zip(ks, ph))) / 1.83)
    return out[0], out[1], 0.4 * out[2]


# ---------------------------------------------------------------- the rig in the world

def rig_at(run: str, clock: float) -> dict:
    """sway_sim.at with the run's start put on the road (world y), and the semi's nose (world y) on the semi runs."""
    from benchmarks.trailer_sway import sway_geom as g
    from benchmarks.trailer_sway import sway_sim as ss
    s = dict(ss.at(run, clock))
    y0 = RUN_Y0[run]
    s["car_xy"] = (s["car_xy"][0], s["car_xy"][1] + y0)
    s["ball"] = (s["ball"][0], s["ball"][1] + y0)
    s["run"], s["clock"] = run, clock
    if run in SEMI_RUNS:
        b = ss.at(run, ss.T_SEMI)
        # the semi's nose passes the trailer's flank (its middle, GUST_Y behind the ball) at T_SEMI, at its own steady speed
        s["semi_nose_y"] = b["ball"][1] + y0 + ss.GUST_Y + g.SEMI_SPEED * (clock - ss.T_SEMI)
    return s


def _camera(seg, t: float) -> dict:
    """The camera at film time t: the shot's keys, the drift, the shakes; a rig camera carried with the car (frame "car": turned
    with its heading too)."""
    sh = seg["shot"]
    c = _cam_keys(seg, t)
    amp = sh.get("drift", DRIFT if sh["set"] == "road" else STUDIO_DRIFT)
    yaw, pitch, roll = _drift(t, amp)
    for e in sh.get("fx", []):
        if e[0] == "shake":
            y2, p2, r2 = _shake(t, _t(e[1], seg["t0"], seg["t1"]), e[2])
            yaw, pitch, roll = yaw + y2, pitch + p2, roll + r2
    fr = sh.get("frame", "rig")
    if sh["set"] == "road" and fr in ("rig", "car"):
        r = rig_at(sh["run"], clock_at(seg, t))
        ox, oy = r["car_xy"]
        a = r["car_yaw"] if fr == "car" else 0.0
        ca, sa = math.cos(a), math.sin(a)

        def tf(p):
            return (ox + p[0] * ca - p[1] * sa, oy + p[0] * sa + p[1] * ca, p[2])
        c = dict(c, loc=tf(c["loc"]), target=tf(c["target"]))
    return _turn(c, yaw, pitch, roll)


# ---------------------------------------------------------------- one frame

TRANS_FRAMES = 3
DRAWN = ("circle", "swing", "pivot", "axle", "lever", "force", "air", "pads", "push", "shove", "anchor")


def _fx(segs, i: int, f: int) -> dict:
    """The editing effects on frame f: the white flashes, the rewind, the cut's transition and what is drawn."""
    seg = segs[i]
    t = f / FPS
    sh = seg["shot"]
    fx = {"flash": 0.0, "rewind": 0.0, "trans": None, "draw": []}

    def flash(t0, peak):
        if t >= t0 - 1e-9:
            fx["flash"] = min(1.0, fx["flash"] + peak * math.exp(-(t - t0) / 0.06))
    for e in sh.get("fx", []):
        k = e[0]
        if k == "flash":
            flash(_t(e[1], seg["t0"], seg["t1"]), e[2] if len(e) > 2 else 0.8)
        elif k == "rewind":
            fx["rewind"] = 1.0
        elif k in DRAWN:
            a, b = _t(e[1], seg["t0"], seg["t1"]), _t(e[2], seg["t0"], seg["t1"])
            if a <= t < b + 1e-9:
                dur = {"swing": 0.3, "lever": 0.5, "air": 0.5, "anchor": 0.45, "push": 0.4, "shove": 0.4}.get(k, 0.32)
                fx["draw"].append({"kind": k, "on": e[3], "progress": round(_ease((t - a) / dur, "out"), 5), "age": round(t - a, 4)})
    if i + 1 < len(segs) and sh.get("out") in ("zoom", "whip"):
        n_out = int(math.floor(segs[i + 1]["t0"] * FPS - 1e-9))
        k = n_out - f
        if 0 <= k < TRANS_FRAMES:
            fx["trans"] = {"kind": sh["out"], "side": "out", "amount": round(1.0 - k / TRANS_FRAMES, 5)}
    if i > 0 and segs[i - 1]["shot"].get("out"):
        kind = segs[i - 1]["shot"]["out"]
        n_in = int(math.ceil(seg["t0"] * FPS - 1e-9))
        k = f - n_in
        if kind == "flash":
            flash(n_in / FPS, 0.9)
        elif 0 <= k < TRANS_FRAMES:
            fx["trans"] = {"kind": kind, "side": "in", "amount": round(1.0 - k / TRANS_FRAMES, 5)}
    fx["flash"] = round(fx["flash"], 5)
    return fx


def _brakes(run: str, clock: float) -> tuple[float, float]:
    from benchmarks.trailer_sway import sway_sim as ss
    U, _ = ss.run_inputs(run)
    return float(U.car_brake(clock)), float(U.trailer_brake(clock))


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
          "card_age": round(ft - kd["t0"], 5) if kd else None, "subject": list(sh.get("subject", [])),
          "cam": _camera(seg, ft), "cam_sh": [_camera(seg, ft - SHUTTER / 2), _camera(seg, ft + SHUTTER / 2)],
          "fx": _fx(segs, i, f)}
    if sh["set"] == "road":
        from benchmarks.trailer_sway import sway_sim as ss
        run = sh["run"]
        st["run"] = run
        st["clock"] = round(clock_at(seg, ft), 6)
        st["clock_sh"] = [round(clock_at(seg, ft - SHUTTER / 2), 6), round(clock_at(seg, ft + SHUTTER / 2), 6)]
        st["xray"] = round(float(_value(seg, "xray", ft, 0.0)), 5)
        st["glow"] = round(float(_value(seg, "glow", ft, 0.0)), 5)
        box_default = sh.get("box_y", ss.run_inputs(run)[0].box_y)
        st["box_y"] = round(float(_value(seg, "box_y", ft, box_default)), 5)
        st["tongue_lb"] = _value(seg, "tongue_lb", ft)
        st["stab"] = bool(sh.get("stab", False))
        st["pads"] = round(float(_value(seg, "pads", ft, 0.0)), 5)
        st["clamp"] = round(float(_value(seg, "clamp", ft, 1.0 if sh.get("stab") else 0.0)), 5)
        st["semi"] = run in SEMI_RUNS
        cb, tb = _brakes(run, st["clock"])
        st["car_brake"], st["trailer_brake"] = round(cb, 4), round(tb, 4)
        st["crash"] = run == "flip" and st["clock"] > CRASH_FROM
    else:
        st["studio"] = {k: round(float(_value(seg, k, ft, 0.0)), 6) for k in ("lever", "lamp")}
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


def _sts(segs, label):
    s = next(x for x in segs if x["label"] == label)
    return [frame_state(f, segs) for f in range(int(math.ceil(s["t0"] * FPS)), int(math.ceil(s["t1"] * FPS)))]


def semi_gap() -> dict:
    """The closest the passing semi's side comes to the rig on the semi runs (m): the car's and the trailer's outer corners on its
    side, while they are alongside it."""
    from benchmarks.trailer_sway import sway_geom as g
    from benchmarks.trailer_sway import sway_sim as ss
    right = g.SEMI_LANE_X + g.SEMI_HALF_W
    car = [(sx * (g.HALF_W + 0.10), fy) for sx in (-1, 1) for fy in (g.NOSE, -g.TAIL)]       # (its mirrors)
    trailer = [(sx * g.BODY_W / 2, fy) for sx in (-1, 1) for fy in (g.BODY_Y0, g.BODY_Y1)]
    best = {"metres": math.inf, "run": None, "clock": None}
    for run in SEMI_RUNS:
        t_end = float(ss.table(run)["t"][-1])
        for k in range(int(t_end / 0.02) + 1):
            r = rig_at(run, k * 0.02)
            nose = r["semi_nose_y"]
            for (ox, oy), yaw, pts in ((r["car_xy"], r["car_yaw"], car), (r["ball"], r["trailer_yaw"], trailer)):
                c, s = math.cos(yaw), math.sin(yaw)
                w = [(ox + x * c - y * s, oy + x * s + y * c) for x, y in pts]
                if max(q[1] for q in w) > nose - g.SEMI_LEN and min(q[1] for q in w) < nose:
                    gap = min(q[0] for q in w) - right
                    if gap < best["metres"]:
                        best = {"metres": round(gap, 3), "run": run, "clock": round(k * 0.02, 2)}
    return best


def visible_action(segs=None) -> dict:
    """What each line says is happening is on screen while it is said: the rollover from frame 0 (line 1), the crate at the back
    (2), the wiggle at 60 mph (3), the swings growing (4), the crate behind the axle and the ball's load gone (5), the crate moved
    forward, the load back and the swings dying (6), the semi's shove (7), the pads and the faster dying (8), the car's brakes and
    the push (9), the controller's lever, the trailer's brakes and the straightening (10), the car's brakes and the crash (11)."""
    from benchmarks.trailer_sway import sway_geom as g
    from benchmarks.trailer_sway import sway_sim as ss
    segs = segs or segments()
    problems = []
    a1 = _sts(segs, "A1-flip")
    r0 = rig_at("flip", a1[0]["clock"])
    if not (math.degrees(r0["trailer_roll"]) > 60 and math.degrees(r0["car_roll"]) > 35):
        problems.append("A1 does not open on the rollover (the trailer over and the car going over: the event's peak)")
    if not all(x["clock"] >= T_PEAK - 1e-6 for x in a1):
        problems.append("A1 runs back from the peak")
    b1 = _sts(segs, "B1-box")
    if not (b1[-1]["xray"] > 0.99 and b1[-1]["glow"] > 0.99 and abs(b1[-1]["box_y"] - g.BOX_BACK) < 1e-3):
        problems.append("line 2: the crate at the back wall does not show")
    c2 = _sts(segs, "C2-wiggle")
    if not all(55.0 < rig_at("flip", x["clock"])["speed"] / g.MPH < 62.0 for x in c2):
        problems.append("line 3: the rig is not at 60 mph")
    pk = [abs(h) for t_, h in ss.swing_peaks("flip", 0.3, 8.3)]
    if not all(b > a for a, b in zip(pk, pk[1:])):
        problems.append("line 4: the flip run's swings do not grow one after another")
    e1 = _sts(segs, "E1-behind")
    if not all(x["box_y"] < -g.AXLE_E for x in e1):
        problems.append("line 5: the crate is not behind the axle")
    e3 = _sts(segs, "E3-zero")
    if not (e3[0]["tongue_lb"] > 150 and abs(e3[-1]["tongue_lb"] - g.trailer_mass_props(g.BOX_BACK)["tongue_lb"]) < 1.0):
        problems.append("line 5: the ball's load does not drop to the box-at-the-back value")
    f1 = _sts(segs, "F1-move")
    if not (f1[0]["box_y"] < -5.0 and abs(f1[-1]["box_y"] - g.BOX_FRONT) < 1e-3):
        problems.append("line 6: the crate does not move to the front locker")
    if abs(_sts(segs, "F2-tenth")[-1]["tongue_lb"] - g.trailer_mass_props(g.BOX_FRONT)["tongue_lb"]) > 1.0:
        problems.append("line 6: the ball's load does not come back to a tenth")
    if ss.growth_per_swing("front") > 0.85:
        problems.append("line 6: the front run's swings do not die out")
    g1 = _sts(segs, "G1-semi") + _sts(segs, "G2-shove")
    if not all(x["semi"] for x in g1):
        problems.append("line 7: no semi")
    gap = semi_gap()
    if gap["metres"] < 0.25:
        problems.append(f"line 7: the semi comes within {gap['metres']:.2f} m of the rig ({gap['run']} at {gap['clock']:.2f} s)")
    if not ss.growth_per_swing("pads") < ss.growth_per_swing("semi") - 0.1:
        problems.append("line 8: the pads do not damp the swings faster")
    if not all(x["stab"] for lab in ("H1-pads", "H2-turns", "H3-braked") for x in _sts(segs, lab)):
        problems.append("line 8: the friction-pad coupling is not on")
    i2 = _sts(segs, "I2-brakes")
    if not (i2[0]["car_brake"] < 0.05 and i2[-1]["car_brake"] > 0.5):
        problems.append("line 9: the car's brakes do not come on in I2")
    cb, se = ss.swing_peaks("carbrake"), ss.swing_peaks("semi")
    if not abs(cb[2][1]) > abs(se[2][1]) + 1.0:
        problems.append("line 9: braking the car does not make the next swing bigger")
    i3 = [x for x in _sts(segs, "I3-shove") if any(d["kind"] == "shove" for d in x["fx"]["draw"])]
    sides = {math.copysign(1.0, math.sin(r["trailer_yaw"] - r["car_yaw"])) for r in (rig_at(x["run"], x["clock"]) for x in i3)}
    if len(sides) != 1:                                         # the arrow would jump from one side of the car to the other
        problems.append("line 9: the trailer's sideways push changes side while the shove arrow is drawn")
    j1 = [x["studio"] for x in _sts(segs, "J1-lever")]
    if not (j1[0]["lever"] < 0.01 and j1[-1]["lever"] > 0.99):
        problems.append("line 10: the controller's lever does not slide")
    j2 = _sts(segs, "J2-anchor")
    if not all(x["trailer_brake"] > 0.2 and x["car_brake"] < 0.01 for x in j2):
        problems.append("line 10: the trailer is not braked alone in J2")
    tb = ss.swing_peaks("trailerbrake")
    if not abs(tb[2][1]) < abs(se[2][1]) - 0.5:
        problems.append("line 10: the trailer's brakes do not straighten it faster")
    k1 = _sts(segs, "K1-carbrake")
    if not (k1[0]["car_brake"] < 0.01 and k1[-1]["car_brake"] > 0.5):
        problems.append("line 11: the car's brakes do not come on in K1")
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def loop_seam() -> dict:
    """The last frame is the frame before frame 0: the same camera (world) and the opening's clock one frame earlier, at the same
    speed."""
    n = frame_count()
    a, z = frame_state(0), frame_state(n - 1)
    zz = frame_state(n - 2)
    a1 = segments()[0]
    xs, ys = _knots(a1, a1["shot"]["clock"])
    before = _pchip(xs, ys, -1.0 / FPS, extrapolate=True)
    cam0 = _camera(dict(a1), -1.0 / FPS)
    problems = []
    if z["segment"] != SHOTS[-1]["label"] or z["set"] != a["set"] or z["run"] != a["run"]:
        problems.append("the last shot is not the opening's scene")
    if abs(z["clock"] - before) > 1e-4:
        problems.append(f"the last frame's clock {z['clock']:.4f} is not the one before frame 0 ({before:.4f})")
    v_end, v_0 = (z["clock"] - zz["clock"]) * FPS, (frame_state(1)["clock"] - a["clock"]) * FPS
    if abs(v_end - v_0) > 0.02:
        problems.append(f"the clock runs at {v_end:.3f}x into the seam and {v_0:.3f}x out of it")
    d = max(max(abs(p - q) for p, q in zip(z["cam"]["loc"], cam0["loc"])), max(abs(p - q) for p, q in zip(z["cam"]["target"], cam0["target"])),
            abs(z["cam"]["lens"] - cam0["lens"]) / 100)
    if d > 5e-3:
        problems.append(f"the last frame's camera is {d:.4f} off the opening's")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "clock_end": round(z["clock"], 4),
            "clock_before_0": round(before, 4), "speed_in": round(v_end, 4), "speed_out": round(v_0, 4)}


def every_frame(segs=None) -> dict:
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
    print(json.dumps({"frames": frame_count(), "every_frame": every_frame(sg), "first_second": first_second(cards(), first_word_s()),
                      "pace": pace(sg), "alignment": scene_alignment(sg), "action": visible_action(sg), "loop": loop_seam(),
                      "cards": [(k_["text"], round(k_["t0"], 2), round(k_["t1"], 2)) for k_ in cards()],
                      "shots": [(x["label"], round(x["t0"], 3), round(x["t1"] - x["t0"], 2)) for x in sg]}, indent=None))
