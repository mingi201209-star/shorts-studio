"""EP.65 timeline: why a car "in Park" can still roll away. 55.0 s, one chain (problem -> fix -> new problem -> fix -> new problem),
frame 1 at the event's peak (the runaway red sedan's nose buried in the parked white one's tail, the lenses bursting), a card from
frame 0 and the voice at once, and a last shot that rolls into the first frame (the loop).

Lines and shots:
1. This empty car rolled down a hill and smashed into another one. | And it was in Park.  A1 (slow motion, then on) the hit from
   high on the street side, both cars whole ("IN PARK").  A2 close on the folded nose.  A3 inside: the lever in P, its lamp lit.
2. Because Park is just this: | one steel tooth | dropped into a notched wheel | inside the transmission.  B1 the red car parked, its
   body turning to glass: the engine, the gearbox and the parking gear glowing in it.  B2 the pawl, its tooth ("ONE TOOTH").
   B3 the cone pushes it down into a notch.  B4 the camera pulls back: the gearbox's case round them.
3. On a steep hill, | the car leans on that tooth | with more than half a ton of force.  C1 the street's slope, side on.  C2 the
   gear turns back onto the tooth, the contact glowing.  C3 its force drawn ("1,200 LB").
4. That's why the shifter sticks, | then clunks when you leave Park on a hill. | It's called torque lock.  D1 the lever, its button
   pressed: it will not move.  D2 the cone pulls back, the pawl stays wedged, then snaps out (the gear lurches).  D3 the wedged
   tooth again ("TORQUE LOCK").
5. And if the tooth doesn't drop all the way in, | that force shoves it out | and the car rolls.  E1 the cone binds: the tooth only
   part way in.  E2 the gear turns, its flank shoves the tooth up and out ("SHOVED OUT").  E3 the red car starts to roll.
6. Just two recalls, about six months apart, | covered over a million vehicles | that might roll away in Park.  F1 chasing the
   red car down the hill.  F2 the gear spinning under the skipping tooth ("1,000,000+").  F3 the empty cabin, the lever in P, the
   trees' shadows sliding over it.
7. The fix: set the parking brake first. | Then the brakes hold the car, | not the tooth.  G1 the hand brake pulled up ("BRAKE
   FIRST").  G2 the car's glass body, its rear brakes glowing.  G3 the tooth in its notch with room on both sides.
8. But only in that order. | Shift into Park first, | and the car has already settled onto the tooth.  H1 both controls, numbered.
   H2 the lever into P, the hand brake still down ("WRONG ORDER").  H3 the gear turns back onto the tooth.
9. So many newer cars do it for you: | the moment you shift into Park, | motors clamp the rear brakes.  I1 a newer console: a
   switch ("AUTO").  I2 P pressed, the parking-brake lamp lights.  I3 the rear caliper's motor: its gears turn, the pads clamp.
10. Skip both, | and one steel tooth | is all that holds a ton and a half of car | on a hill.  J1 the hand brake down, the lever in P.
   J2 the loaded tooth ("ONE TOOTH").  J3 the parked car's glass body, the gear glowing.  J4 the red car rolling down into the
   white one, the camera turning with it into the first frame (the loop).

The crash run's clock (pawl_sim: the red car let go at 0, its hit at 5.81 s) is mapped from film time through knots (monotone
cubic: slow motion, holds), so nothing jumps; the gear's angle, the cone's place and the controls' are knots too. Street cameras
are in the world (frame "world") or ride with the red car (frame "red": world axes from its reference point on the road); the
studio sets' cameras are in their own frames (MECH_O, CABIN_O, BRAKE_O, as pawl_mech, pawl_cabin and pawl_brake put them). The
hand-held drift is periodic over the film, so the loop has no seam."""
from __future__ import annotations

import functools
import json
import math
from pathlib import Path

from benchmarks.parking_pawl import pawl_geom as g
from benchmarks.parking_pawl import pawl_sim as ps
from benchmarks.wheel_off.wheel_timeline import _ease, _fstop_mix, _pchip, _shake, _turn

FPS = 24
ROOT = Path(__file__).resolve().parents[2]
AUDIO_DIR = ROOT / "examples/episodes/ep65-audio"
SHUTTER = 0.5 / FPS                    # a 180-degree shutter (film s)
T_PEAK = ps.deepest()                  # the crash run's frame 1: both cars at their deepest crush
MECH_O = (0.0, 0.0, -60.0)             # the sets' origins (world), as the set modules put them (the renderer checks)
CABIN_O = (0.0, 6.0, -60.0)
BRAKE_O = (0.0, 12.0, -60.0)
STUDIO_SETS = ("mech", "cabin", "brake")
SHIFT = {"P": 14.0, "R": 5.0, "N": -3.5, "D": -12.0}     # the lever's angles (pawl_cabin.SHIFT_ANGLES)

# shots whose captions sit low (the bottom at 1460 px) under what is drawn mid-frame; set from the storyboard's stills
CAPTION_LOW = ("B2-tooth", "B3-drop", "C2-lean", "C3-force", "D2-clunk", "D3-lock", "E1-half", "E2-shove", "G3-free", "H3-settle",
               "J2-tooth")

CARDS = [("IN PARK", 0.0, (2,)), ("ONE TOOTH", (2, "one"), (2, "inside")),
         ("1,200 LB", (3, "half"), (4,)), ("TORQUE LOCK", (4, "torque"), (5,)),
         ("SHOVED OUT", (5, "shoves"), (5, "and", 2)), ("1,000,000+", (6, "million"), (6, "that")),
         ("BRAKE FIRST", (7, "set"), (7, "not")), ("WRONG ORDER", (8, "shift"), (9,)),
         ("AUTO", (9, "do"), (9, "motors")), ("ONE TOOTH", (10, "one"), (10, "on"))]
REVEAL = "B4-case"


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


def pull(c: dict, k: float = 0.08, lens: float = 3.0) -> dict:
    """The camera k of its distance further back, with a shorter lens: a slow pull out."""
    loc = tuple(a + (a - b) * k for a, b in zip(c["loc"], c["target"]))
    return cam(loc, c["target"], c["lens"] - lens, c["roll"], c["fstop"])


def slide(c: dict, dx=0.0, dy=0.0, dz=0.0, lens=0.0) -> dict:
    """The camera and its target moved together (a dolly)."""
    return cam(tuple(a + d for a, d in zip(c["loc"], (dx, dy, dz))), tuple(a + d for a, d in zip(c["target"], (dx, dy, dz))),
               c["lens"] + lens, c["roll"], c["fstop"])


# ---------------------------------------------------------------- the mechanism's states

@functools.lru_cache(maxsize=None)
def beta_load() -> float:
    """The gear turned back onto the tooth (the car's weight on it): as far as the notch's flank comes with the cone fully in."""
    ceil = ps.cone_ceiling(g.ROD_TIP_IN)
    lo, hi = -0.040, -0.020                                  # floor(lo) is over the cone's limit, floor(hi) is 0
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        if ps.gear_floor(mid) <= ceil:
            hi = mid
        else:
            lo = mid
    return hi


PITCH = 2 * math.pi / g.TEETH
TIP_EDGE = ps.bound_tip(0.006)         # the cone stuck with its nose on the heel's edge (the recalls): the tooth 6.4 mm in, not 10


# ---------------------------------------------------------------- cameras
# the crash: the red car's nose at its deepest crush (world)
_NOSE = ps.to_world("red", T_PEAK, (0.0, g.NOSE - ps.at(T_PEAK)["crush_red"], 0.5))
_RED0 = ps.car_world("red", 0.0)                 # the red car parked (its reference point on the road)


def N(dx, dy, dz) -> tuple:
    return (_NOSE[0] + dx, _NOSE[1] + dy, _NOSE[2] + dz)


def P0(dx, dy, dz) -> tuple:
    """A world point near the parked red car (its reference point; the road's height there)."""
    return (_RED0[0] + dx, _RED0[1] + dy, _RED0[2] + dz)


_RED_PK = ps.car_world("red", T_PEAK)          # the red car's reference point at the hit


def RN(dx, dy, dz) -> tuple:
    """N's point in the red car's frame at the hit (a camera carried with the red car: frame "red")."""
    w = N(dx, dy, dz)
    return (w[0] - _RED_PK[0], w[1] - _RED_PK[1], w[2] - _RED_PK[2])


# the hit and the slide after it: carried with the red car (the two go on down the hill together, about 9 m); the last shot's camera
# ends where the opening's was a frame before it ("opening": the loop)
A1_START = cam(RN(7.0, -5.5, 4.5), RN(-0.3, 0.0, 2.3), 28.0)          # high on the street side: both cars whole, the red nose in the tail,
                                                                       # low enough in the picture that the first caption clears them
A1_END = push(A1_START, 0.06, 1.5)                                     # a slow push in as the two slide on down together
A2_CLOSE = cam(RN(2.9, -1.9, 0.2), RN(-0.6, 0.35, 0.0), 25.0)          # low and close on "smashed": the red nose folded into the tail
A2_CLOSE_END = cam(RN(3.4, -2.7, 0.45), RN(-0.5, 0.3, -0.05), 26.0)    # easing back as the two slide on
J4_IN = cam(N(6.6, -4.8, 4.4), N(-0.3, 12.5, 1.0), 35.0)               # (world) by the opening's place, looking up the hill at the car coming

XR_FRONT = cam(P0(2.9, -4.4, 1.7), P0(0.25, -1.0, 0.45), 30.0)          # the parked red car, its front quarter (the drivetrain)
XR_GEAR = cam(P0(1.25, -2.35, 0.95), P0(0.36, -1.15, 0.45), 34.0)       # closer on the gearbox and the parking gear in it
HILL_SIDE = cam(P0(9.0, -0.4, 0.9), P0(-0.4, -0.4, 0.75), 34.0)        # level, across the street: the slope, the car side on
XR_REAR = cam(P0(2.2, 5.2, 1.4), P0(-0.2, 0.6, 0.45), 30.0)             # behind on the right: the whole car, its rear brakes
HOLD_WIDE = cam(P0(5.5, -3.5, 1.6), P0(-0.1, 0.1, 0.6), 28.0)            # the car on the hill, its glass body, the gear glowing
ROLL_START = cam(P0(3.1, -9.0, 1.0), P0(-0.4, 0.0, 0.7), 28.0)           # down the hill on the right: the car starts towards it
CHASE = cam((2.2, -5.0, 0.9), (0.0, 0.0, 0.6), 28.0)                    # (frame "red") ahead on the right, the car coming at it

MECH_MID = cam((0.36, 0.06, 0.13), (0.0, -0.005, 0.055), 60.0, fstop=16.0)     # the gear's top, the pawl across it
MECH_PAWL = cam((0.30, -0.035, 0.15), (0.0, -0.035, 0.062), 55.0, fstop=16.0)  # the pawl whole, its tooth over the notch
MECH_WIDE = cam((0.62, 0.14, 0.20), (0.0, 0.02, 0.005), 40.0, fstop=16.0)      # the case's window round it all
MECH_SPIN = cam((0.45, 0.10, 0.16), (0.0, 0.0, 0.03), 50.0, fstop=16.0)        # the gear whole under the pawl
MECH_TOOTH_IN = cam((0.106, 0.019, 0.068), (0.004, 0.0, 0.0535), 85.0, fstop=22.0)    # close: the tooth wedged in its notch
MECH_FLANK_IN = cam((0.104, 0.0216, 0.0753), (0.004, -0.002, 0.0535), 85.0, fstop=22.0)  # close: the tooth and the notch's flanks

CAB_DRIVER = cam((-0.40, -0.30, 1.02), (0.0, 0.10, 0.58), 30.0, fstop=2.8)     # (cabin frame) from the driver's seat
CAB_KNOB = cam((-0.24, 0.04, 0.70), (0.0, 0.19, 0.64), 50.0, fstop=2.8)        # the lever's knob, its button
CAB_LEVER = cam((-0.33, -0.05, 0.795), (0.0, 0.17, 0.645), 55.0, fstop=4.0)     # the whole lever from the driver's side, its gate
CAB_BRAKE = cam((-0.30, -0.62, 0.70), (0.0, -0.20, 0.52), 32.0, fstop=2.8)     # the hand brake from behind its grip, the lever beyond
CAB_BOTH = cam((-0.46, -0.42, 0.98), (0.0, -0.02, 0.56), 30.0, fstop=4.0)      # the hand brake and the lever together
CAB_MODERN = cam((-0.30, -0.05, 0.88), (0.02, -0.10, 0.50), 48.0, fstop=2.8)   # the newer console's switch
CAB_MODERN_BOTH = cam((-0.34, -0.40, 0.92), (0.02, 0.02, 0.50), 30.0, fstop=4.0)  # the newer console: the lever and the switch

BRAKE_MOTOR = cam((-0.40, -0.27, 0.07), (-0.12, -0.095, 0.03), 40.0, fstop=11.0)   # (brake frame) the caliper's motor, gearbox

DRIFT = 0.20                            # degrees: the hand-held camera's slow wander outdoors
STUDIO_DRIFT = 0.05

# Each shot: label, cue (the cut), lines, set ("street": the crash run's clock as knots [(when, t)] (none: parked), cameras in the
# world unless frame says "red"; "mech", "cabin", "brake": their values as knots), camera keys [(when, cam[, ease])], values, its
# effects, the cut out of it, the part it closes in on, the subject.
SHOTS = [
    # 1
    dict(label="A1-crash", cue=0.0, lines=(1,), set="street", frame="red",
         clock=[("start", T_PEAK), (1.0, T_PEAK + 0.22), ("end", T_PEAK + 0.95)],
         cam=[("start", A1_START), ("end", A1_END)], fx=[("shake", 0.0, 0.35)], part=None, subject=["red", "white"]),
    dict(label="A2-wreck", cue=(1, "smashed"), lines=(1,), set="street", frame="red", clock=[("start", T_PEAK + 0.95), ("end", T_PEAK + 2.6)],
         cam=[("start", A2_CLOSE), ("end", A2_CLOSE_END)], part=None, subject=["red", "white"]),
    dict(label="A3-park", cue=(1, "and", 2), lines=(1,), set="cabin",
         vals={"shift": [("start", SHIFT["P"])], "lamp_pulse": [("start", 0.0), (W(1, "park", 1, -0.05), 0.0), (W(1, "park", 1, 0.2), 1.0)]},
         cam=[("start", pull(CAB_LEVER, 0.10, 3.0)), ("end", CAB_LEVER)], part={"name": "the shift lever", "groups": ["shift_lever"]},
         subject=["shifter"]),
    # 2
    dict(label="B1-xray", cue=(2,), lines=(2,), set="street", clock=None,
         vals={"xray": [("start", 0.0), (0.25, 0.0), (0.85, 1.0)], "gear_glow": [("start", 0.0), (W(2, "this", 1, -0.1), 0.0),
                                                                                  (W(2, "this", 1, 0.3), 1.0)]},
         cam=[("start", XR_FRONT), ("end", XR_GEAR)], out="zoom", part=None, subject=["red"]),
    dict(label="B2-tooth", cue=(2, "one"), lines=(2,), set="mech",
         vals={"beta": [("start", 0.0)], "rod": [("start", g.ROD_TIP_OUT)],
               "load": [("start", 0.0), (W(2, "tooth", 1, -0.2), 0.0), (W(2, "tooth", 1, 0.15), 0.7)]},
         cam=[("start", MECH_PAWL), ("end", push(MECH_PAWL, 0.10, 4.0))], fx=[("circle", W(2, "tooth", 1, -0.1), "end", "tooth")],
         part={"name": "the pawl", "groups": ["pawl"]}, subject=["pawl"]),
    dict(label="B3-drop", cue=(2, "dropped"), lines=(2,), set="mech",
         vals={"beta": [("start", 0.0)], "rod": [("start", g.ROD_TIP_OUT), (0.10, g.ROD_TIP_OUT), (0.55, g.ROD_TIP_IN)],
               "load": [("start", 0.7), (0.3, 0.0)]},
         cam=[("start", MECH_MID), ("end", push(MECH_MID, 0.06, 3.0))], part={"name": "the pawl", "groups": ["pawl"]},
         subject=["pawl", "gear"]),
    dict(label="B4-case", cue=(2, "inside"), lines=(2,), set="mech", vals={"beta": [("start", 0.0)], "rod": [("start", g.ROD_TIP_IN)]},
         cam=[("start", MECH_MID), ("end", MECH_WIDE)], part=None, subject=["gear", "pawl", "case"]),
    # 3
    dict(label="C1-hill", cue=(3,), lines=(3,), set="street", clock=None, cam=[("start", HILL_SIDE), ("end", push(HILL_SIDE, 0.05, 2.0))],
         part=None, subject=["red"]),
    dict(label="C2-lean", cue=(3, "the"), lines=(3,), set="mech",
         vals={"beta": [("start", 0.0), (W(3, "leans", 1, -0.05), 0.0), (W(3, "tooth", 1, 0.0), "LOAD")], "rod": [("start", g.ROD_TIP_IN)],
               "load": [("start", 0.0), (W(3, "leans", 1, 0.15), 0.0), (W(3, "tooth", 1, 0.2), 1.0)]},
         cam=[("start", MECH_FLANK_IN), ("end", push(MECH_FLANK_IN, 0.10, 3.0))], part={"name": "the pawl's tooth", "groups": ["pawl_tooth"]},
         subject=["pawl", "gear"]),
    dict(label="C3-force", cue=(3, "with"), lines=(3,), set="mech",
         vals={"beta": [("start", "LOAD")], "rod": [("start", g.ROD_TIP_IN)], "load": [("start", 1.0)]},
         cam=[("start", MECH_MID), ("end", push(MECH_MID, 0.10, 4.0))], fx=[("force", W(3, "more", 1, -0.1), "end", "tooth")],
         part={"name": "the pawl", "groups": ["pawl"]}, subject=["pawl", "gear"]),
    # 4
    dict(label="D1-stick", cue=(4,), lines=(4,), set="cabin",
         vals={"shift": [("start", SHIFT["P"]), (W(4, "sticks", 1, -0.3), SHIFT["P"]), (W(4, "sticks", 1, -0.1), SHIFT["P"] - 1.4),
                         (W(4, "sticks", 1, 0.1), SHIFT["P"] - 0.6), (W(4, "sticks", 1, 0.3), SHIFT["P"] - 1.5),
                         (W(4, "sticks", 1, 0.55), SHIFT["P"] - 0.9)],
               "button": [("start", 0.0), (W(4, "shifter", 1, -0.1), 0.0), (W(4, "shifter", 1, 0.15), 1.0)]},
         cam=[("start", CAB_KNOB), ("end", push(CAB_KNOB, 0.06, 3.0))], fx=[("shake", W(4, "sticks", 1, -0.1), 0.12)],
         part={"name": "the shift lever's knob", "groups": ["shift_knob"]}, subject=["shifter"]),
    dict(label="D2-clunk", cue=(4, "then"), lines=(4,), set="mech",
         vals={"beta": [("start", "LOAD"), (W(4, "clunks", 1, 0.06), "LOAD"), (W(4, "clunks", 1, 0.30), "LOAD-0.07")],
               "rod": [("start", g.ROD_TIP_IN), (0.04, g.ROD_TIP_IN), (0.15, g.ROD_TIP_OUT)],
               "alpha": [("start", 0.0), (W(4, "clunks", 1, 0.0), 0.0), (W(4, "clunks", 1, 0.08), g.PAWL_UP)],
               "load": [("start", 1.0), (W(4, "clunks", 1, 0.0), 1.0), (W(4, "clunks", 1, 0.12), 0.0)]},
         cam=[("start", MECH_MID), ("end", push(MECH_MID, 0.05, 2.0))], fx=[("shake", W(4, "clunks", 1, 0.02), 0.5)],
         part={"name": "the pawl", "groups": ["pawl"]}, subject=["pawl", "gear"]),
    dict(label="D3-lock", cue=(4, "it's"), lines=(4,), set="mech",
         vals={"beta": [("start", "LOAD")], "rod": [("start", g.ROD_TIP_IN)], "load": [("start", 1.0)]},
         cam=[("start", MECH_TOOTH_IN), ("end", push(MECH_TOOTH_IN, 0.10, 3.0))], part={"name": "the pawl's tooth", "groups": ["pawl_tooth"]},
         subject=["pawl", "gear"]),
    # 5
    dict(label="E1-half", cue=(5,), lines=(5,), set="mech",
         vals={"beta": [("start", 0.0)], "rod": [("start", g.ROD_TIP_OUT), (W(5, "drop", 1, -0.1), g.ROD_TIP_OUT),
                                                 (W(5, "drop", 1, 0.35), TIP_EDGE)]},
         cam=[("start", MECH_PAWL), ("end", push(MECH_PAWL, 0.08, 4.0))], fx=[("circle", W(5, "way", 1, 0.0), "end", "tooth")],
         part={"name": "the pawl", "groups": ["pawl"]}, subject=["pawl", "gear"]),
    dict(label="E2-shove", cue=(5, "that"), lines=(5,), set="mech",
         vals={"beta": [("start", 0.0), (W(5, "force", 1, 0.1), "LOAD"), (W(5, "shoves", 1, 0.0), -0.06),
                        (W(5, "out", 1, 0.1), -0.20), ("end", -0.62)],
               "rod": [("start", TIP_EDGE)], "load": [("start", 0.0), (W(5, "force", 1, 0.1), 0.8), (W(5, "out", 1, 0.0), 0.0)]},
         cam=[("start", MECH_MID), ("end", pull(MECH_MID, 0.10, 4.0))], out="whip", part={"name": "the pawl", "groups": ["pawl"]},
         subject=["pawl", "gear"]),
    dict(label="E3-rolls", cue=(5, "and", 2), lines=(5,), set="street", clock=[("start", 0.0), ("end", 1.2)],
         cam=[("start", ROLL_START), ("end", push(ROLL_START, 0.06, 2.0))], part=None, subject=["red"]),
    # 6
    dict(label="F1-roll", cue=(6,), lines=(6,), set="street", frame="red", clock=[("start", 1.2), ("end", 4.0)],
         cam=[("start", CHASE), ("end", slide(CHASE, 0.0, 0.0, 0.25, 2.0))], out="zoom", part=None, subject=["red"]),
    dict(label="F2-spin", cue=(6, "covered"), lines=(6,), set="mech",
         vals={"beta": [("start", -0.70), ("end", -0.70 - 1.25 * 1.8)], "rod": [("start", TIP_EDGE)]},
         cam=[("start", MECH_SPIN), ("end", push(MECH_SPIN, 0.06, 3.0))], part=None, subject=["pawl", "gear"]),
    dict(label="F3-shifter", cue=(6, "that"), lines=(6,), set="cabin",
         vals={"shift": [("start", SHIFT["P"])], "gobo": [("start", 0.0), ("end", 2.6)]},
         cam=[("start", CAB_DRIVER), ("end", push(CAB_DRIVER, 0.08, 2.0))], part=None, subject=["shifter"]),
    # 7
    dict(label="G1-lever", cue=(7,), lines=(7,), set="cabin",
         vals={"shift": [("start", SHIFT["P"])], "brake": [("start", 0.0), (W(7, "set", 1, -0.05), 0.0), (W(7, "brake", 1, 0.1), 1.0)],
               "brake_button": [("start", 0.0), (W(7, "set", 1, -0.2), 0.0), (W(7, "set", 1, 0.0), 1.0), (W(7, "brake", 1, 0.15), 1.0),
                                (W(7, "brake", 1, 0.35), 0.0)]},
         cam=[("start", CAB_BRAKE), ("end", push(CAB_BRAKE, 0.06, 2.0))], part={"name": "the hand brake", "groups": ["brake_lever"]},
         subject=["brake_lever"]),
    dict(label="G2-brakes", cue=(7, "then"), lines=(7,), set="street", clock=None,
         vals={"xray": [("start", 1.0)], "brake_glow": [("start", 0.0), (W(7, "brakes", 1, -0.1), 0.0), (W(7, "brakes", 1, 0.3), 1.0)]},
         cam=[("start", XR_REAR), ("end", push(XR_REAR, 0.06, 2.0))], part=None, subject=["red"]),
    dict(label="G3-free", cue=(7, "not"), lines=(7,), set="mech", vals={"beta": [("start", 0.0)], "rod": [("start", g.ROD_TIP_IN)]},
         cam=[("start", MECH_FLANK_IN), ("end", push(MECH_FLANK_IN, 0.08, 2.0))], part={"name": "the pawl's tooth", "groups": ["pawl_tooth"]},
         subject=["pawl", "gear"]),
    # 8
    dict(label="H1-order", cue=(8,), lines=(8,), set="cabin", vals={"shift": [("start", SHIFT["P"])], "brake": [("start", 1.0)]},
         cam=[("start", CAB_BOTH), ("end", push(CAB_BOTH, 0.05, 2.0))],
         fx=[("step", W(8, "only", 1, 0.0), "end", "brake_lever", 1), ("step", W(8, "order", 1, -0.1), "end", "shifter", 2)],
         part=None, subject=["shifter", "brake_lever"]),
    dict(label="H2-shift", cue=(8, "shift"), lines=(8,), set="cabin",
         vals={"shift": [("start", SHIFT["D"]), (W(8, "into", 1, -0.1), SHIFT["D"]), (W(8, "park", 1, 0.05), SHIFT["P"])],
               "button": [("start", 0.0), (W(8, "shift", 1, 0.15), 1.0), (W(8, "park", 1, 0.1), 1.0), (W(8, "park", 1, 0.3), 0.0)],
               "brake": [("start", 0.0)]},
         cam=[("start", CAB_LEVER), ("end", push(CAB_LEVER, 0.06, 2.0))], part={"name": "the shift lever", "groups": ["shift_lever"]},
         subject=["shifter"]),
    dict(label="H3-settle", cue=(8, "and"), lines=(8,), set="mech",
         vals={"beta": [("start", 0.0), (W(8, "settled", 1, -0.15), 0.0), (W(8, "tooth", 1, 0.0), "LOAD")], "rod": [("start", g.ROD_TIP_IN)],
               "load": [("start", 0.0), (W(8, "settled", 1, 0.1), 0.0), (W(8, "tooth", 1, 0.2), 1.0)]},
         cam=[("start", MECH_FLANK_IN), ("end", push(MECH_FLANK_IN, 0.10, 3.0))], part={"name": "the pawl's tooth", "groups": ["pawl_tooth"]},
         subject=["pawl", "gear"]),
    # 9
    dict(label="I1-newer", cue=(9,), lines=(9,), set="cabin", modern=True, vals={"shift": [("start", SHIFT["D"])]},
         cam=[("start", pull(CAB_MODERN, 0.15, 4.0)), ("end", CAB_MODERN)], part={"name": "the switch", "groups": ["switch"]},
         subject=["switch"]),
    dict(label="I2-shift", cue=(9, "the"), lines=(9,), set="cabin", modern=True,
         vals={"shift": [("start", SHIFT["D"]), (W(9, "park", 1, -0.1), SHIFT["D"]), (W(9, "park", 1, 0.15), SHIFT["P"])],
               "epb": [("start", 0.0), (W(9, "park", 1, 0.2), 0.0), (W(9, "park", 1, 0.45), 1.0)]},
         cam=[("start", CAB_MODERN_BOTH), ("end", push(CAB_MODERN_BOTH, 0.06, 3.0))],
         part={"name": "the shift lever and the switch", "groups": ["shift_lever", "switch"]},
         subject=["shifter", "switch"]),
    dict(label="I3-motor", cue=(9, "motors"), lines=(9,), set="brake",
         vals={"xray": [("start", 0.0), (0.12, 0.0), (0.40, 1.0)], "motor_turns": [("start", 0.0), (0.15, 0.0), (W(9, "rear", 1, 0.1), 3.4)],
               "squeeze": [("start", 0.0), (W(9, "clamp", 1, 0.0), 0.0), (W(9, "rear", 1, 0.1), 1.0)],
               "glow": [("start", 0.0), (W(9, "rear", 1, 0.0), 0.0), (W(9, "brakes", 1, 0.2), 1.0)]},
         cam=[("start", BRAKE_MOTOR), ("end", push(BRAKE_MOTOR, 0.08, 3.0))],
         part={"name": "the caliper's motor", "groups": ["motor"]}, subject=["motor", "caliper"]),
    # 10
    dict(label="J1-skip", cue=(10,), lines=(10,), set="cabin", vals={"shift": [("start", SHIFT["P"])], "brake": [("start", 0.0)]},
         cam=[("start", CAB_BOTH), ("end", push(CAB_BOTH, 0.06, 2.0))], part=None, subject=["shifter", "brake_lever"]),
    dict(label="J2-tooth", cue=(10, "and"), lines=(10,), set="mech",
         vals={"beta": [("start", "LOAD")], "rod": [("start", g.ROD_TIP_IN)], "load": [("start", 0.6), (W(10, "tooth", 1, 0.0), 1.0)]},
         cam=[("start", MECH_TOOTH_IN), ("end", push(MECH_TOOTH_IN, 0.10, 3.0))], part={"name": "the pawl's tooth", "groups": ["pawl_tooth"]},
         subject=["pawl", "gear"]),
    dict(label="J3-holds", cue=(10, "holds"), lines=(10,), set="street", clock=None,
         vals={"xray": [("start", 1.0)], "gear_glow": [("start", 1.0)]},
         cam=[("start", XR_GEAR), ("end", HOLD_WIDE)], part=None, subject=["red"]),
    dict(label="J4-loop", cue=(10, "on"), lines=(10,), set="street", loop=True, clock=[("start", T_PEAK - 1.30)],
         cam=[("start", J4_IN), ("last", "opening")], part=None, subject=["red", "white"]),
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
    from benchmarks.parking_pawl.build_audio import tighten_words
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
    if ref == "last":                                            # the film's last frame (the loop's seam)
        return (frame_count() - 1) / FPS
    if isinstance(ref, tuple) and ref and ref[0] == "w":
        return word_at(ref[1], ref[2], ref[3]) + ref[4]
    return t0 + float(ref)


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

def _val(v):
    """A knot's value: a number, or "LOAD" (the gear turned onto the tooth) with an optional offset ("LOAD-0.07")."""
    if isinstance(v, str):
        return beta_load() + (float(v[4:]) if len(v) > 4 else 0.0)
    return float(v)


def _knots(seg, pts_spec) -> tuple[list[float], list]:
    pts = [(_t(w, seg["t0"], seg["t1"]), _val(v)) for w, v in pts_spec]
    xs = [p[0] for p in pts]
    if any(b <= a for a, b in zip(xs, xs[1:])):
        raise ValueError(f"{seg['label']}: knots out of order {xs}")
    return xs, [p[1] for p in pts]


def _clock_knots(seg) -> tuple[list[float], list[float]]:
    xs, ys = _knots(seg, seg["shot"]["clock"])
    if seg["shot"].get("loop"):
        lx, ly = loop_knot()
        rate = opening_rate()
        for lead, k in ((0.55, 2.2), (0.25, 1.0)):              # slowing into the opening's slow motion
            mx = lx - lead
            if xs[-1] < mx - 0.1:
                xs, ys = xs + [mx], ys + [ly - rate * k * lead]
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
    if len(xs) == 1:
        return ys[0]
    return _pchip(xs, ys, t)


@functools.lru_cache(maxsize=None)
def _opening_cam() -> dict:
    """The opening's camera (world, without its wander) a frame before frame 0: where the last shot's camera ends (the loop)."""
    a1 = segments()[0]
    c = _cam_keys(a1, -1.0 / FPS)
    if a1["shot"].get("frame") == "red":
        o = ps.car_world("red", clock_at(a1, -1.0 / FPS))
        c = dict(c, loc=tuple(a + b for a, b in zip(c["loc"], o)), target=tuple(a + b for a, b in zip(c["target"], o)))
    return c


def _cam_keys(seg, t: float) -> dict:
    keys = [(_t(k[0], seg["t0"], seg["t1"]), _opening_cam() if k[1] == "opening" else k[1], k[2] if len(k) > 2 else "io")
            for k in seg["shot"]["cam"]]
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


def set_origin(name: str) -> tuple:
    return {"mech": MECH_O, "cabin": CABIN_O, "brake": BRAKE_O}.get(name, (0.0, 0.0, 0.0))


def _camera(seg, t: float) -> dict:
    """The camera at film time t: the shot's keys, the drift, the shakes; a studio camera in its set's frame, a "red" one carried
    with the red car."""
    sh = seg["shot"]
    c = _cam_keys(seg, t)
    amp = sh.get("drift", DRIFT if sh["set"] == "street" else STUDIO_DRIFT)
    yaw, pitch, roll = _drift(t, amp)
    for e in sh.get("fx", []):
        if e[0] == "shake":
            y2, p2, r2 = _shake(t, _t(e[1], seg["t0"], seg["t1"]), e[2])
            yaw, pitch, roll = yaw + y2, pitch + p2, roll + r2
    o = None
    if sh["set"] in STUDIO_SETS:
        o = set_origin(sh["set"])
    elif sh.get("frame") == "red":
        o = ps.car_world("red", clock_at(seg, t))
    if o is not None:
        c = dict(c, loc=tuple(a + b for a, b in zip(c["loc"], o)), target=tuple(a + b for a, b in zip(c["target"], o)))
    return _turn(c, yaw, pitch, roll)


# ---------------------------------------------------------------- one frame

TRANS_FRAMES = 3
DRAWN = ("circle", "force", "step")


def _fx(segs, i: int, f: int) -> dict:
    """The editing effects on frame f: the white flashes, the cut's transition and what is drawn."""
    seg = segs[i]
    t = f / FPS
    sh = seg["shot"]
    fx = {"flash": 0.0, "trans": None, "draw": []}

    def flash(t0, peak):
        if t >= t0 - 1e-9:
            fx["flash"] = min(1.0, fx["flash"] + peak * math.exp(-(t - t0) / 0.06))
    for e in sh.get("fx", []):
        k = e[0]
        if k == "flash":
            flash(_t(e[1], seg["t0"], seg["t1"]), e[2] if len(e) > 2 else 0.8)
        elif k in DRAWN:
            a, b = _t(e[1], seg["t0"], seg["t1"]), _t(e[2], seg["t0"], seg["t1"])
            if a <= t < b + 1e-9:
                dur = {"force": 0.4}.get(k, 0.32)
                d = {"kind": k, "on": e[3], "progress": round(_ease((t - a) / dur, "out"), 5), "age": round(t - a, 4)}
                if k == "step":
                    d["step"] = e[4]
                fx["draw"].append(d)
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


def mech_state(seg, t: float) -> dict:
    """The gear's angle, the rod's command and what the mechanism settles to (pawl_sim.mechanism); a shot may hold the pawl down
    (torque lock: wedged by the load) with an "alpha" curve, never under what the gear's teeth allow."""
    beta = float(_value(seg, "beta", t, 0.0))
    rod = float(_value(seg, "rod", t, g.ROD_TIP_IN))
    m = ps.mechanism(beta, rod)
    alpha, tip = m["alpha"], m["tip"]
    hold = _value(seg, "alpha", t)
    if hold is not None:
        alpha = max(float(hold), m["floor"])
        tip = max(rod, ps.cone_stop(alpha))
    return {"beta": round(beta, 7), "rod": round(rod, 7), "alpha": round(alpha, 7), "tip": round(tip, 7),
            "load": round(float(_value(seg, "load", t, 0.0)), 5), "floor": round(m["floor"], 7)}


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
    s = sh["set"]
    if s == "street":
        c = clock_at(seg, ft)
        st["clock"] = None if c is None else round(c, 6)
        st["clock_sh"] = None if c is None else [round(clock_at(seg, ft - SHUTTER / 2), 6), round(clock_at(seg, ft + SHUTTER / 2), 6)]
        for k in ("xray", "gear_glow", "brake_glow"):
            st[k] = round(float(_value(seg, k, ft, 0.0)), 5)
    elif s == "mech":
        st["mech"] = mech_state(seg, ft)
        st["mech_sh"] = [mech_state(seg, ft - SHUTTER / 2), mech_state(seg, ft + SHUTTER / 2)]
    elif s == "cabin":
        shift = float(_value(seg, "shift", ft, SHIFT["P"]))
        lamp = min(SHIFT, key=lambda k_: abs(SHIFT[k_] - shift))
        st["cabin"] = {"shift": round(shift, 5), "button": round(float(_value(seg, "button", ft, 0.0)), 5),
                       "brake": round(float(_value(seg, "brake", ft, 0.0)), 5),
                       "brake_button": round(float(_value(seg, "brake_button", ft, 0.0)), 5), "modern": bool(sh.get("modern", False)),
                       "epb": round(float(_value(seg, "epb", ft, 0.0)), 5), "gear_lamp": lamp,
                       "lamp_pulse": round(float(_value(seg, "lamp_pulse", ft, 0.0)), 5),
                       "gobo": round(float(_value(seg, "gobo", ft, 0.0)), 5)}
    else:
        st["brake"] = {k: round(float(_value(seg, k, ft, 0.0)), 5) for k in ("squeeze", "motor_turns", "xray", "glow")}
    return st


# ---------------------------------------------------------------- the still check's key frames

SEATED = math.radians(0.5)              # the pawl's tooth counts as in its notch below this


def still_frames() -> list[tuple[int, str]]:
    """The moments two parts meet, for the still check (benchmarks/still_check.py adds frame 1 and the last frame): the red car's
    nose reaching the pearl car's tail on the way into the loop, and in the gearbox the first time the pawl's tooth drops into its
    notch, the first time the gear's tooth comes onto it and the first time the tooth is pushed back out."""
    segs = segments()
    fc, out, seen = ps.first_contact(), [], set()
    for s in segs:
        kind = s["shot"]["set"]
        if kind not in ("street", "mech"):
            continue
        fr = list(range(int(math.ceil(s["t0"] * FPS)), int(math.ceil(s["t1"] * FPS))))
        vals = [clock_at(s, f / FPS) if kind == "street" else mech_state(s, f / FPS) for f in fr]
        for f, a, b in zip(fr[1:], vals, vals[1:]):
            if kind == "street":
                events = [("crash", "the red car's nose meets the pearl car's tail")] if a is not None and b is not None and a < fc <= b else []
            else:
                events = [(k, what) for k, what, ok in (
                    ("seated", "the pawl's tooth drops into its notch", a["alpha"] >= SEATED > b["alpha"]),
                    ("loaded", "the gear's tooth comes onto the pawl's", a["load"] < 0.99 <= b["load"]),
                    ("out", "the pawl's tooth is pushed out of its notch", a["alpha"] < SEATED <= b["alpha"])) if ok]
            for k, what in events:
                if k not in seen:
                    seen.add(k)
                    out.append((f, f"{s['label']}: {what}"))
    return out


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


def visible_action(segs=None) -> dict:
    """What each line says is happening is on screen while it is said: the hit from frame 0 and the lever in P (line 1), the tooth
    dropping into the notch (2), the gear leaning on it (3), the lever stuck, then the tooth snapping out (4), the tooth part way in
    shoved out and the car rolling (5), the car rolling down the hill (6), the hand brake up, the brakes holding and the tooth free
    (7), the lever into P with the hand brake down and the gear settling onto the tooth (8), the newer switch, P lighting the
    parking brake and the caliper clamping (9), both controls off, the loaded tooth, the parked car (10)."""
    segs = segs or segments()
    problems = []

    def need(ok, what):
        if not ok:
            problems.append(what)
    a1 = _sts(segs, "A1-crash")
    need(abs(a1[0]["clock"] - T_PEAK) < 1e-6 and ps.at(T_PEAK)["crush_red"] > 0.15, "A1 does not open on the hit at its deepest")
    need(all(x["clock"] >= T_PEAK - 1e-6 for x in a1), "A1 runs back from the peak")
    need(all(x["cabin"]["gear_lamp"] == "P" for x in _sts(segs, "A3-park")), "line 1: the lever is not in P")
    b3 = [x["mech"] for x in _sts(segs, "B3-drop")]
    need(b3[0]["alpha"] > g.PAWL_UP - 1e-3 and b3[-1]["alpha"] < math.radians(0.5), "line 2: the tooth does not drop into the notch")
    need(ps.tooth_depth(b3[-1]["alpha"]) > 0.009, "line 2: the tooth is not all the way in")
    c2 = [x["mech"] for x in _sts(segs, "C2-lean")]
    need(abs(c2[0]["beta"]) < 1e-6 and abs(c2[-1]["beta"] - beta_load()) < 1e-6 and c2[-1]["load"] > 0.99,
         "line 3: the gear does not lean onto the tooth")
    need(round(g.TOOTH_LBF, -2) == 1200 and g.TOOTH_LBF > 1000, "line 3: the tooth's force is not more than half a ton (1,200 lb)")
    d1 = [x["cabin"] for x in _sts(segs, "D1-stick")]
    need(d1[-1]["button"] > 0.99 and all(x["gear_lamp"] == "P" for x in d1), "line 4: the lever moves out of P")
    d2 = [x["mech"] for x in _sts(segs, "D2-clunk")]
    tc = word_at(4, "clunks")
    held = [x["mech"] for x in _sts(segs, "D2-clunk") if x["film_t"] < tc - 0.02]
    need(all(m["alpha"] < math.radians(0.5) for m in held) and any(m["rod"] > g.ROD_TIP_OUT - 1e-4 for m in held),
         "line 4: the tooth is not held wedged while the cone pulls back")
    need(d2[-1]["alpha"] > g.PAWL_UP - 1e-3, "line 4: the tooth does not snap out")
    e1 = [x["mech"] for x in _sts(segs, "E1-half")]
    need(0.003 < ps.tooth_depth(e1[-1]["alpha"]) < 0.008, "line 5: the tooth is not part way in")
    e2 = [x["mech"] for x in _sts(segs, "E2-shove")]
    need(max(m["alpha"] for m in e2) > math.radians(7.5) and e2[-1]["beta"] < -PITCH, "line 5: the gear does not shove the tooth out")
    e3 = _sts(segs, "E3-rolls")
    need(e3[0]["clock"] < 0.05 and ps.at(e3[-1]["clock"])["s1"] > 0.5, "line 5: the car does not start to roll")
    f1 = _sts(segs, "F1-roll")
    need(all(ps.at(x["clock"])["v1"] > 2.0 for x in f1), "line 6: the car is not rolling down the hill")
    need(all(ps.at(x["clock"])["s1"] < 25.0 for x in f1), "line 6: the car reaches the white car while it is chased")
    f2 = [x["mech"] for x in _sts(segs, "F2-spin")]
    need(f2[-1]["beta"] < f2[0]["beta"] - 5 * PITCH, "line 6: the gear does not spin under the tooth")
    g1 = [x["cabin"] for x in _sts(segs, "G1-lever")]
    need(g1[0]["brake"] < 0.01 and g1[-1]["brake"] > 0.99, "line 7: the hand brake does not come up")
    g2 = _sts(segs, "G2-brakes")
    need(all(x["clock"] is None for x in g2) and g2[-1]["brake_glow"] > 0.99 and g2[-1]["xray"] > 0.99,
         "line 7: the parked car's brakes do not show holding")
    g3 = [x["mech"] for x in _sts(segs, "G3-free")]
    need(all(abs(m["beta"]) < g.flank_clear() - 0.01 and m["load"] < 0.01 for m in g3), "line 7: the tooth is not free in its notch")
    h2 = [x["cabin"] for x in _sts(segs, "H2-shift")]
    need(h2[0]["gear_lamp"] == "D" and h2[-1]["gear_lamp"] == "P" and all(x["brake"] < 0.01 for x in h2),
         "line 8: the lever does not go into P with the hand brake down")
    h3 = [x["mech"] for x in _sts(segs, "H3-settle")]
    need(abs(h3[-1]["beta"] - beta_load()) < 1e-6 and h3[-1]["load"] > 0.99, "line 8: the gear does not settle onto the tooth")
    i1 = [x["cabin"] for x in _sts(segs, "I1-newer")]
    need(all(x["modern"] for x in i1), "line 9: no newer console")
    i2 = [x["cabin"] for x in _sts(segs, "I2-shift")]
    need(i2[-1]["gear_lamp"] == "P" and i2[-1]["epb"] > 0.99 and i2[0]["epb"] < 0.01, "line 9: P does not set the parking brake")
    i3 = [x["brake"] for x in _sts(segs, "I3-motor")]
    need(i3[-1]["squeeze"] > 0.99 and i3[-1]["motor_turns"] > 2.0 and i3[0]["squeeze"] < 0.01, "line 9: the motor does not clamp")
    j1 = [x["cabin"] for x in _sts(segs, "J1-skip")]
    need(all(x["brake"] < 0.01 and not x["modern"] and x["gear_lamp"] == "P" for x in j1), "line 10: the hand brake is not off")
    j2 = [x["mech"] for x in _sts(segs, "J2-tooth")]
    need(all(abs(m["beta"] - beta_load()) < 1e-6 for m in j2), "line 10: the tooth is not loaded")
    j3 = _sts(segs, "J3-holds")
    need(all(x["clock"] is None and x["gear_glow"] > 0.99 for x in j3), "line 10: the parked car's gear does not show holding")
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
    if z["segment"] != SHOTS[-1]["label"] or z["set"] != a["set"]:
        problems.append("the last shot is not the opening's scene")
    if abs(z["clock"] - before) > 1e-4:
        problems.append(f"the last frame's clock {z['clock']:.4f} is not the one before frame 0 ({before:.4f})")
    v_end, v_0 = (z["clock"] - zz["clock"]) * FPS, (frame_state(1)["clock"] - a["clock"]) * FPS
    if abs(v_end - v_0) > 0.03:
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
