"""EP.66 timeline: why trucks have mud flaps. 53.6 s, one chain (problem -> fix -> new problem -> fix), frame 1 at the event's
peak (the stone already in the windshield, its crack running, the glass powder bursting, seen from the driver's seat behind a
trailer with bare wheels), a card from frame 0 and the voice at once, and a last shot that slows into the first frame (the loop).

Lines and shots:
1. This truck lost its mud flaps, | and the car behind it just caught a rock with its windshield.  A1 the driver's view: the crack
   running, the stone bouncing off ("NO MUD FLAPS").  A2 low behind the bare tandem: the torn stub, the spray.  A3 outside: the hit.
2. Truck tires pick up stones | in their tread grooves | and fling them off | as the tread peels away from the road.  B1 the groove
   comes down on a stone.  B2 the stone rides up the tyre's back ("IN THE TREAD").  B3 low behind the duals: it is flung at us.  B4 very slow:
   the tread peeling off the road, the stone popping out.
3. But seen from the road, | that stone isn't thrown back at all. | It's tossed up, | and the car behind drives straight into it.
   C1 roadside: the rig whooshes past.  C2 frozen half a metre behind the hanging stone, the rig gone on: the "thrown back" arrow
   crossed out ("THROWN BACK?").  C3 unfrozen, rising with it, its trace ("TOSSED UP").  C4 the reverse: past the stone, falling
   with it as the car comes on, until the glass meets it under us.
4. That's the mud flap's job: | a heavy rubber curtain right behind the wheels | that catches the stone first.  D1 the flap unrolls
   behind the wheels ("MUD FLAP").  D2 along it.  D3 a stone hits it and drops.
5. In Arizona, a trailer's flaps | must reach within eight inches of the road.  E1 the rig parked in a lot.  E2 the gap measured
   ("8 INCHES").
6. But at highway speed, | the air rushing past | blows the flap back like a sail, | and stones shoot out underneath.  F1 at speed.
   F2 the air's streaks.  F3 the flap blown back ("LIKE A SAIL").  F4 a stone under it.
7. So many trucks bolt their flaps | to stiff anti-sail brackets, | or cut slats that let the air through | but still stop the
   stones.  G1 the bracket behind the flap.  G2 the flap held down: a stone hits it and drops ("ANTI-SAIL").  G3 the slotted flap,
   the air through it ("SLATS").  G4 a stone hits a louvre and drops.
8. Those slats even cut drag: | one slotted design | is EPA-verified | to save about one percent of the fuel.  H1 the air behind both
   flaps.  H2 the slotted flap close.  H3 the rig away ("1% LESS FUEL").
9. Lose the flaps, | and the car behind becomes the mud flap.  J1 a flap tears off and falls away.  J2 the driver's view again: the
   stone coming, slowing into the first frame (the loop).

The clock is flap_sim's (the hero stone let go at 0; it meets the glass at flap_geom.TAU_HIT); each shot names its scenario
(flap_sim.SCENARIOS) and maps film time to the clock through knots (monotone cubic: slow motion, freezes). Cameras ride with the
rig (frame "rig": its axes, from its origin on the road), with the car ("car"), with the stone in flight ("hero": from its centre,
held where it meets the glass) or stand in the world ("world"; "yard": from the parked rig's origin). The hand-held drift is periodic over the film, so the loop has no seam."""
from __future__ import annotations

import functools
import json
import math
from pathlib import Path

from benchmarks.mud_flaps import flap_geom as fg
from benchmarks.mud_flaps import flap_sim as fs
from benchmarks.wheel_off.wheel_timeline import _ease, _fstop_mix, _pchip, _shake, _turn

FPS = 24
ROOT = Path(__file__).resolve().parents[2]
AUDIO_DIR = ROOT / "examples/episodes/ep66-audio"
SHUTTER = 0.5 / FPS
YARD = (76.0, 348.0, 0.0)                   # the parked rig's origin in the lot (wheel_world.LOT)
YARD_YAW = 0.0
T0 = fg.TAU_HIT + 0.004                     # frame 0's clock: the stone 4 ms off the glass (4.5 cm), the star out, the powder bursting
A1_RATE = 1.0 / 40.0                        # the opening's slow motion
DRIFT = 0.20
POV_DRIFT = 0.12

CAPTION_LOW = ("A1-hit", "B1-pickup", "B2-groove", "B4-peel", "E2-8in", "F4-under", "G2-bracket", "G4-stop", "J2-loop")

CARDS = [("NO MUD FLAPS", 0.0, (1, "and")), ("IN THE TREAD", (2, "in"), (2, "and")), ("THROWN BACK?", (3, "that"), (3, "it's")),
         ("TOSSED UP", (3, "tossed"), (3, "drives")), ("MUD FLAP", (4, "mud"), (4, "right")), ("8 INCHES", (5, "eight"), (6,)),
         ("LIKE A SAIL", (6, "like"), (6, "shoot")), ("ANTI-SAIL", (7, "anti-sail"), (7, "or")), ("SLATS", (7, "slats"), (7, "but")),
         ("1% LESS FUEL", (8, "one", 2), (9,))]
REVEAL = "C2-back"


def W(line: int, word: str, k: int = 1, off: float = 0.0) -> tuple:
    return ("w", line, word, k, off)


def cam(loc, target, lens, roll=0.0, fstop=0.0, focus=None) -> dict:
    c = {"loc": tuple(float(v) for v in loc), "target": tuple(float(v) for v in target), "lens": float(lens), "roll": float(roll),
         "fstop": float(fstop)}
    if focus:
        c["focus"] = float(focus)
    return c


def hcam(loc, target, lens, fstop) -> dict:
    """A camera riding with the stone (frame "hero"): focused on it (it sits at the frame's origin), the road behind it soft."""
    return cam(loc, target, lens, 0.0, fstop, math.dist(loc, (0.0, 0.0, 0.0)))


def push(c: dict, k: float = 0.08, lens: float = 3.0) -> dict:
    loc = tuple(a + (b - a) * k for a, b in zip(c["loc"], c["target"]))
    return cam(loc, c["target"], c["lens"] + lens, c["roll"], c["fstop"])


def pull(c: dict, k: float = 0.08, lens: float = 3.0) -> dict:
    loc = tuple(a + (a - b) * k for a, b in zip(c["loc"], c["target"]))
    return cam(loc, c["target"], c["lens"] - lens, c["roll"], c["fstop"])


def slide(c: dict, dx=0.0, dy=0.0, dz=0.0, lens=0.0) -> dict:
    return cam(tuple(a + d for a, d in zip(c["loc"], (dx, dy, dz))), tuple(a + d for a, d in zip(c["target"], (dx, dy, dz))),
               c["lens"] + lens, c["roll"], c["fstop"])


def _aim(eye, yaw_deg, pitch_deg, dist=30.0):
    y, p = math.radians(yaw_deg), math.radians(pitch_deg)
    return (eye[0] + dist * math.sin(y) * math.cos(p), eye[1] + dist * math.cos(y) * math.cos(p), eye[2] + dist * math.sin(p))


# ---------------------------------------------------------------- the cameras (their frames' coordinates)

POV = cam(fg.EYE, _aim(fg.EYE, 1.6, -1.8), 70.0)                                     # (car) the driver's eye, through the crack
POV_WIDE = cam(fg.EYE, _aim(fg.EYE, 1.2, -0.8), 52.0)                                # (car) the same, wider: the truck coming
CAR_HIT = cam((-1.45, 2.35, 1.42), (-0.30, 0.55, 1.00), 32.0)                        # (car) outside, front left, above: the glass hit
TANDEM_LOW = cam((-1.58, 0.55, 0.30), (-0.95, 3.0, 0.42), 24.0)                      # (rig) low behind the bare tandem's left side
PICKUP = cam((-1.36, 3.98, 0.065), (-1.121, 3.214, 0.006), 45.0, fstop=8.0)          # (rig) at the road, the groove coming down
GROOVE = cam((-1.58, 2.12, 0.40), (-1.15, 2.76, 0.12), 40.0, fstop=8.0)              # (rig) the tyre's back, the stone riding up
GROOVE_UP = cam((-1.55, 2.15, 0.46), (-1.16, 2.58, 0.52), 42.0, fstop=8.0)           # (rig) tilted up with it (it stays mid-picture)
FLING = cam((-1.24, 0.95, 0.18), (-1.10, 2.9, 0.16), 26.0)                           # (rig) behind the duals, low: the stone flung at us
PEEL = cam((-1.43, 2.22, 0.075), (-1.12, 2.86, 0.03), 35.0, fstop=8.0)              # (rig) behind the patch, low: the tread lifting
ROADSIDE = cam((-6.5, 1.5, 1.15), (-1.2, 2.2, 0.80), 24.0)                           # (world) at the roadside: the rig whooshes past
BACK_FREEZE = hcam((-0.0553, -0.4461, -0.0214), (1.282, 5.343, 0.813), 32.0, 4.0)     # (hero) 45 cm behind the hanging stone
BACK_CLOSE = hcam((-0.0199, -0.1601, -0.0077), (1.308, 5.557, 0.824), 35.0, 5.6)      # (hero) the same, crept in to 16 cm
RISE_TOP = hcam((-0.10, -0.62, -0.25), (0.359, 2.278, 0.374), 32.0, 5.6)             # (hero) risen with it, below it, looking up
INTO_A = hcam((-0.17, 0.55, 0.12), (0.392, -2.341, -0.452), 35.0, 8.0)               # (hero) past the stone, back at the car coming
INTO_B = hcam((-0.20, 0.55, 0.12), (0.41, -2.32, -0.504), 32.0, 8.0)                 # (hero) falling with it, the car near
INTO_C = hcam((-0.22, 0.70, 0.42), (0.331, -1.891, -0.988), 28.0, 8.0)               # (hero) above it, over the roof: the glass arriving
FLAP_3Q = cam((-1.95, 0.75, 0.80), (-0.95, 2.3, 0.55), 28.0)                         # (rig) behind on the left: the flap, the duals
FLAP_ALONG0 = cam((-2.05, 1.25, 0.52), (-0.98, 2.1, 0.55), 30.0)                     # (rig) along the flap's back
FLAP_ALONG1 = cam((-1.62, 1.02, 0.54), (-0.98, 2.1, 0.55), 30.0)                     # (rig) round behind it: the curtain's face
CATCH = cam((-1.95, 2.95, 0.38), (-0.98, 2.09, 0.36), 30.0)                          # (rig) outside the duals' back: the flap's face
YARD_WIDE = cam((-8.5, -7.5, 2.2), (-0.5, 4.0, 1.4), 24.0)                           # (yard) the parked rig
YARD_GAP = cam((-1.75, 0.95, 0.17), (-0.98, 2.09, 0.16), 34.0)                       # (yard) the flap's bottom edge over the lot
SPEED_SIDE = cam((-3.4, 1.4, 0.75), (-1.0, 2.4, 0.55), 26.0)                         # (rig) chasing beside the tandem
AIR_VIEW = cam((-2.6, 1.0, 0.55), (-0.98, 2.0, 0.50), 30.0)                          # (rig) the flap and the air under the trailer
SAIL_SIDE = cam((-2.55, 1.85, 0.52), (-1.0, 1.85, 0.52), 32.0)                       # (rig) square to the flap's side: its angle
UNDER = cam((-2.2, 1.2, 0.25), (-1.0, 2.0, 0.25), 30.0)                              # (rig) low: under the blown-back flap
BRACKET_BACK = cam((-1.55, 0.55, 0.85), (-0.98, 2.02, 0.55), 32.0)                   # (rig) behind the flap: the bracket's arms
BRACKET_HIT = cam((-2.3, 1.9, 0.35), (-1.0, 2.2, 0.30), 34.0)                        # (rig) beside the held flap
SLATS_3Q = cam((-1.9, 0.9, 0.70), (-0.98, 2.05, 0.55), 30.0)                         # (rig) behind on the left: the louvres
SLATS_HIT = cam((-1.95, 2.95, 0.45), (-0.98, 2.09, 0.45), 30.0)                      # (rig) outside the duals' back: the louvres' face
WAKE = cam((0.0, -2.6, 0.38), (0.0, 2.1, 0.40), 30.0)                                 # (rig) low behind the trailer: both flaps, the wake
SLATS_CLOSE = cam((-1.55, 0.98, 0.52), (-0.98, 2.08, 0.47), 34.0)                     # (rig) the slotted flap close
AWAY = cam((-1.5, -9.0, 2.2), (0.0, 3.0, 1.4), 30.0)                                 # (rig) the rig going away
TEAR = cam((-2.2, -0.9, 0.40), (-0.9, 2.2, 0.62), 30.0)                              # (rig) low behind on the left: a flap tears off

# Each shot: label, cue, lines, set ("road": a scenario, its clock as knots, the flaps' state; "yard"), the camera's frame and keys,
# values, effects, the cut out of it, the part it closes in on, the subject.
SHOTS = [
    # 1
    dict(label="A1-hit", cue=0.0, lines=(1,), set="road", scen="hero", frame="car", glass="pov", flaps=None, shutter=0.15,
         clock=[("start", T0), ("end", T0 + 0.055)], cam=[("start", POV), ("end", push(POV, 0.0, 4.0))],
         part=None, subject=["crack"], drift=POV_DRIFT),
    dict(label="A2-tires", cue=(1, "and"), lines=(1,), set="road", scen="hero", frame="rig", flaps=None, spray=True, hero=False,
         fill=[150, 0.35, 0.25],
         clock=[("start", -0.62), ("end", -0.10)], cam=[("start", TANDEM_LOW), ("end", push(TANDEM_LOW, 0.08, 2.0))],
         fx=[("circle", 0.25, "end", "stub")], part={"name": "the torn mud flap", "groups": ["hanger_L", "stub_L"]},
         subject=["duals", "hangers"]),
    dict(label="A3-replay", cue=(1, "with"), lines=(1,), set="road", scen="hero", frame="car", glass="dark", flaps=None,
         clock=[("start", fg.TAU_HIT - 0.025), ("end", fg.TAU_HIT + 0.031)], cam=[("start", CAR_HIT), ("end", push(CAR_HIT, 0.10, 4.0))],
         part={"name": "the windshield", "groups": ["glass"]}, subject=["glass"]),
    # 2
    dict(label="B1-pickup", cue=(2,), lines=(2,), set="road", scen="hero", frame="rig", flaps=None, gravel=True, ev=1.0, sun_yaw=-54,
         clock=[("start", -0.144), ("end", -0.1125)], cam=[("start", PICKUP), ("end", push(PICKUP, 0.12, 4.0))],
         part={"name": "the tread on the road", "groups": ["hero_tyre"], "region": "patch"}, subject=["hero_tyre", "hero"]),
    dict(label="B2-groove", cue=(2, "in"), lines=(2,), set="road", scen="hero", frame="rig", flaps=None, ev=1.3,
         clock=[("start", -0.1045), ("end", -0.080)], cam=[("start", GROOVE), ("end", GROOVE_UP)],
         fx=[("circle", 0.15, "end", "hero")], part={"name": "the tread grooves", "groups": ["hero_tyre"], "region": "groove"},
         subject=["hero_tyre", "hero"]),
    dict(label="B3-fling", cue=(2, "and"), lines=(2,), set="road", scen="hero", frame="rig", flaps=None, ev=0.5, sun_yaw=60,
         clock=[("start", -0.004), ("end", 0.050)], cam=[("start", FLING), ("end", push(FLING, 0.04, 2.0))],
         fx=[("circle", 0.2, "end", "hero")], part=None, subject=["duals", "hero"]),
    dict(label="B4-peel", cue=(2, "as"), lines=(2,), set="road", scen="hero", frame="rig", flaps=None, gravel=True, ev=1.3,
         sun_yaw=45,
         clock=[("start", -0.0035), ("end", 0.0045)], cam=[("start", PEEL), ("end", push(PEEL, 0.10, 5.0))],
         part={"name": "the tread", "groups": ["hero_tyre"], "region": "patch"}, subject=["hero_tyre", "hero"]),
    # 3
    dict(label="C1-road", cue=(3,), lines=(3,), set="road", scen="hero", frame="world", flaps=None, spray=True,
         clock=[("start", -0.90), ("end", 0.50)], cam=[("start", ROADSIDE), ("end", slide(ROADSIDE, dy=0.6))], part=None,
         subject=["rig"]),
    dict(label="C2-back", cue=(3, "that"), lines=(3,), set="road", scen="hero", frame="hero", flaps=None,
         clock=[("start", 0.25)], cam=[("start", BACK_FREEZE), ("end", BACK_CLOSE)],
         fx=[("xarrow", 0.15, "end", "hero")], part=None, subject=["hero"]),
    dict(label="C3-up", cue=(3, "it's"), lines=(3,), set="road", scen="hero", frame="hero", flaps=None,
         clock=[("start", 0.25), ("end", 0.80)], cam=[("start", BACK_CLOSE), ("end", RISE_TOP)],
         fx=[("trace", 0.0, "end", "hero")], part=None, subject=["hero"]),
    dict(label="C4-into", cue=(3, "and"), lines=(3,), set="road", scen="hero", frame="hero", flaps=None,
         clock=[("start", 0.80), (1.2, 1.15), (1.9, 1.255), ("end", fg.TAU_HIT + 0.008)],
         cam=[("start", INTO_A), (1.2, INTO_B), (1.9, INTO_C), ("end", INTO_C)],
         fx=[("trace", 0.0, "end", "hero", "apex")], part=None, subject=["car"]),
    # 4
    dict(label="D1-flap", cue=(4,), lines=(4,), set="road", scen="catch", frame="rig", flaps="hang", hero=False, ev=0.6,
         clock=[("start", 0.0), ("end", 1.7)], swing=0.0,
         cam=[("start", FLAP_3Q), ("end", push(FLAP_3Q, 0.12, 4.0))], out="zoom",
         part={"name": "the mud flap", "groups": ["flap_L"]}, subject=["flap_L", "duals"]),
    dict(label="D2-curtain", cue=(4, "a"), lines=(4,), set="road", scen="catch", frame="rig", flaps="hang", hero=False, ev=1.0,
         fill=[30, 0.35, 0.25],
         clock=[("start", 0.0), ("end", 2.4)], cam=[("start", FLAP_ALONG0), ("end", FLAP_ALONG1)],
         part={"name": "the mud flap", "groups": ["flap_L"]}, subject=["flap_L"]),
    dict(label="D3-catch", cue=(4, "that"), lines=(4,), set="road", scen="catch", frame="rig", flaps="hang", ev=1.0, sun_yaw=-60,
         clock=[("start", -0.03), ("end", 0.30)], cam=[("start", CATCH), ("end", push(CATCH, 0.06, 2.0))],
         part={"name": "the mud flap", "groups": ["flap_L"]}, subject=["flap_L", "hero"]),
    # 5
    dict(label="E1-arizona", cue=(5,), lines=(5,), set="yard", frame="yard",
         cam=[("start", YARD_WIDE), ("end", push(YARD_WIDE, 0.10, 3.0))], part=None, subject=["rig"]),
    dict(label="E2-8in", cue=(5, "must"), lines=(5,), set="yard", frame="yard", ev=0.7,
         cam=[("start", YARD_GAP), ("end", push(YARD_GAP, 0.08, 2.0))], fx=[("dim", 0.2, "end", "gap")],
         part={"name": "the mud flap's bottom edge", "groups": ["flap_L"], "region": "gap"}, subject=["flap_L"]),
    # 6
    dict(label="F1-speed", cue=(6,), lines=(6,), set="road", scen="sail", frame="rig", flaps="sail", hero=False, car=False,
         clock=[("start", 0.0), ("end", 1.3)], vals={"flap_k": [("start", 0.15), ("end", 1.0)]},
         cam=[("start", SPEED_SIDE), ("end", push(SPEED_SIDE, 0.10, 2.0))], part=None, subject=["duals", "flap_L"]),
    dict(label="F2-air", cue=(6, "the"), lines=(6,), set="road", scen="sail", frame="rig", flaps="sail", hero=False, car=False, ev=0.7,
         air="sail", clock=[("start", 1.3), ("end", 2.5)], cam=[("start", AIR_VIEW), ("end", push(AIR_VIEW, 0.06, 2.0))],
         part=None, subject=["flap_L"]),
    dict(label="F3-sail", cue=(6, "blows"), lines=(6,), set="road", scen="sail", frame="rig", flaps="sail", hero=False, car=False, ev=0.7,
         air="sail", clock=[("start", 2.5), ("end", 4.4)], cam=[("start", SAIL_SIDE), ("end", push(SAIL_SIDE, 0.08, 3.0))],
         fx=[("angle", 0.2, "end", "sail")], part={"name": "the mud flap", "groups": ["flap_L"]}, subject=["flap_L"]),
    dict(label="F4-under", cue=(6, "and"), lines=(6,), set="road", scen="sail", frame="rig", flaps="sail", car=False, ev=1.0,
         clock=[("start", -0.012), ("end", 0.092)], cam=[("start", UNDER), ("end", push(UNDER, 0.06, 2.0))],
         fx=[("trace", 0.0, "end", "hero")], part={"name": "the mud flap", "groups": ["flap_L"]}, subject=["flap_L", "hero"]),
    # 7
    dict(label="G1-bolt", cue=(7,), lines=(7,), set="road", scen="bracket", frame="rig", flaps="bracket", hero=False, car=False, ev=1.0,
         clock=[("start", 0.0), ("end", 1.8)], cam=[("start", BRACKET_BACK), ("end", push(BRACKET_BACK, 0.10, 3.0))],
         fx=[("circle", 0.3, "end", "bracket")], part={"name": "the anti-sail bracket", "groups": ["bracket_L", "flap_L"]},
         subject=["flap_L"]),
    dict(label="G2-bracket", cue=(7, "to"), lines=(7,), set="road", scen="bracket", frame="rig", flaps="bracket", car=False, ev=1.0,
         clock=[("start", -0.02), ("end", 0.26)], cam=[("start", BRACKET_HIT), ("end", push(BRACKET_HIT, 0.06, 2.0))],
         part={"name": "the mud flap", "groups": ["flap_L"]}, subject=["flap_L", "hero"]),
    dict(label="G3-slats", cue=(7, "or"), lines=(7,), set="road", scen="slots", frame="rig", flaps="slots", hero=False, car=False, ev=0.8,
         air="slots", clock=[("start", 0.0), ("end", 1.9)], cam=[("start", SLATS_3Q), ("end", push(SLATS_3Q, 0.10, 3.0))],
         part={"name": "the slotted flap", "groups": ["slots_L"]}, subject=["slots_L"]),
    dict(label="G4-stop", cue=(7, "but"), lines=(7,), set="road", scen="slots", frame="rig", flaps="slots", car=False, ev=1.0, sun_yaw=-60,
         clock=[("start", -0.012), ("end", 0.20)], cam=[("start", SLATS_HIT), ("end", push(SLATS_HIT, 0.06, 2.0))],
         part={"name": "the slotted flap", "groups": ["slots_L"]}, subject=["slots_L", "hero"]),
    # 8
    dict(label="H1-drag", cue=(8,), lines=(8,), set="road", scen="slots", frame="rig", flaps="slots", hero=False, car=False,
         air="slots2", clock=[("start", 0.0), ("end", 1.8)], cam=[("start", WAKE), ("end", push(WAKE, 0.06, 2.0))], part=None,
         subject=["slots_L", "slots_R"]),
    dict(label="H2-verified", cue=(8, "one"), lines=(8,), set="road", scen="slots", frame="rig", flaps="slots", hero=False, car=False,
         ev=1.0, sun_yaw=40,
         clock=[("start", 0.0), ("end", 2.5)], cam=[("start", SLATS_CLOSE), ("end", push(SLATS_CLOSE, 0.06, 2.0))],
         part={"name": "the slotted flap", "groups": ["slots_L"]}, subject=["slots_L"]),
    dict(label="H3-fuel", cue=(8, "to"), lines=(8,), set="road", scen="slots", frame="rig", flaps="slots", hero=False, car=False,
         clock=[("start", 0.0), ("end", 2.2)], cam=[("start", AWAY), ("end", slide(AWAY, dy=-1.2, dz=0.1))], part=None,
         subject=["rig"]),
    # 9
    dict(label="J1-lose", cue=(9,), lines=(9,), set="road", scen="hero", frame="rig", flaps="fall", hero=False, car=False, ev=0.8,
         clock=[("start", 0.12), ("end", 0.95)], cam=[("start", TEAR), ("end", push(TEAR, 0.06, 2.0))], part=None,
         subject=["duals", "hangers"]),
    dict(label="J2-loop", cue=(9, "and"), lines=(9,), set="road", scen="hero", frame="car", glass="pov", flaps=None, spray=True,
         clock=[("start", fg.TAU_HIT - 0.95), (0.45, fg.TAU_HIT - 0.50)], cam=[("start", POV_WIDE), (1.2, POV_WIDE), ("last", "opening")],
         loop=True, part=None, subject=["rig"], drift=POV_DRIFT),
]


# ---------------------------------------------------------------- the narration's clock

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
    from benchmarks.mud_flaps.build_audio import tighten_words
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
    if ref == "last":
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

def _knots(seg, pts_spec) -> tuple[list[float], list]:
    pts = [(_t(w, seg["t0"], seg["t1"]), float(v)) for w, v in pts_spec]
    xs = [p[0] for p in pts]
    if any(b <= a for a, b in zip(xs, xs[1:])):
        raise ValueError(f"{seg['label']}: knots out of order {xs}")
    return xs, [p[1] for p in pts]


def opening_rate() -> float:
    a1 = segments()[0]
    ax, ay = _knots(a1, a1["shot"]["clock"])
    return (_pchip(ax, ay, 0.0) - _pchip(ax, ay, -1.0 / FPS, extrapolate=True)) * FPS


def loop_knot() -> tuple[float, float]:
    a1 = segments()[0]
    xs, ys = _knots(a1, a1["shot"]["clock"])
    return (frame_count() - 1) / FPS, _pchip(xs, ys, -1.0 / FPS, extrapolate=True)


def _clock_knots(seg) -> tuple[list[float], list[float]]:
    xs, ys = _knots(seg, seg["shot"]["clock"])
    if seg["shot"].get("loop"):
        lx, ly = loop_knot()
        rate = opening_rate()
        for lead, k in ((0.9, 6.0), (0.45, 2.2), (0.2, 1.0)):       # slowing into the opening's slow motion
            mx = lx - lead
            if xs[-1] < mx - 0.1:
                xs, ys = xs + [mx], ys + [ly - rate * k * lead]
        xs, ys = xs + [lx], ys + [ly]
    return xs, ys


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


def _frame_origin(seg, t: float) -> tuple:
    sh = seg["shot"]
    fr = sh.get("frame", "world")
    if fr == "yard":
        return YARD
    if fr == "world":
        return (0.0, 0.0, 0.0)
    tau = clock_at(seg, t)
    v = fs.SCENARIOS[sh["scen"]]["v"]
    if fr == "rig":
        return (0.0, v * tau, 0.0)
    if fr == "car":
        return (fg.CAR_X, fg.car_y(tau), 0.0)
    if fr == "hero":                         # with the stone in flight (held where it meets the glass)
        return tuple(float(v) for v in fs._flight_road(min(max(tau, 0.0), fg.TAU_HIT)))
    raise ValueError(fr)


@functools.lru_cache(maxsize=None)
def _opening_cam() -> dict:
    """The opening's camera in its own frame (the car's) a frame before frame 0 (the last shot ends there: the loop)."""
    a1 = segments()[0]
    return _cam_keys(a1, -1.0 / FPS)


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
                    "fstop": _fstop_mix(ca["fstop"], cb["fstop"], u),
                    "focus": (ca["focus"] + (cb["focus"] - ca["focus"]) * u) if ca.get("focus") and cb.get("focus") else None}
    return dict(keys[-1][1])


def _drift(t: float, amp: float) -> tuple[float, float, float]:
    T = film_seconds()
    out = []
    for ks, ph in (((7, 11, 17), (0.3, 1.7, 2.9)), ((5, 13, 19), (2.1, 0.4, 1.1)), ((3, 9, 15), (1.3, 2.2, 0.6))):
        out.append(amp * sum(math.sin(2 * math.pi * k * t / T + p) / (j + 1) for j, (k, p) in enumerate(zip(ks, ph))) / 1.83)
    return out[0], out[1], 0.4 * out[2]


def _camera(seg, t: float) -> dict:
    sh = seg["shot"]
    c = _cam_keys(seg, t)
    yaw, pitch, roll = _drift(t, sh.get("drift", DRIFT))
    for e in sh.get("fx", []):
        if e[0] == "shake":
            y2, p2, r2 = _shake(t, _t(e[1], seg["t0"], seg["t1"]), e[2])
            yaw, pitch, roll = yaw + y2, pitch + p2, roll + r2
    o = _frame_origin(seg, t)
    c = dict(c, loc=tuple(a + b for a, b in zip(c["loc"], o)), target=tuple(a + b for a, b in zip(c["target"], o)))
    return _turn(c, yaw, pitch, roll)


# ---------------------------------------------------------------- one frame

TRANS_FRAMES = 3
DRAWN = ("circle", "xarrow", "trace", "dim", "angle")


def _fx(segs, i: int, f: int) -> dict:
    seg = segs[i]
    t = f / FPS
    sh = seg["shot"]
    fx = {"flash": 0.0, "trans": None, "draw": []}
    for e in sh.get("fx", []):
        if e[0] in DRAWN:
            a, b = _t(e[1], seg["t0"], seg["t1"]), _t(e[2], seg["t0"], seg["t1"])
            if a <= t < b + 1e-9:
                fx["draw"].append({"kind": e[0], "on": e[3], "progress": round(_ease((t - a) / 0.32, "out"), 5),
                                   "age": round(t - a, 4), "from": e[4] if len(e) > 4 else None})
    if i + 1 < len(segs) and sh.get("out") in ("zoom", "whip"):
        n_out = int(math.floor(segs[i + 1]["t0"] * FPS - 1e-9))
        k = n_out - f
        if 0 <= k < TRANS_FRAMES:
            fx["trans"] = {"kind": sh["out"], "side": "out", "amount": round(1.0 - k / TRANS_FRAMES, 5)}
    if i > 0 and segs[i - 1]["shot"].get("out"):
        kind = segs[i - 1]["shot"]["out"]
        n_in = int(math.ceil(seg["t0"] * FPS - 1e-9))
        k = f - n_in
        if 0 <= k < TRANS_FRAMES:
            fx["trans"] = {"kind": kind, "side": "in", "amount": round(1.0 - k / TRANS_FRAMES, 5)}
    return fx


def _shutter(seg, t: float) -> float:
    """The shot's shutter (frames); the loop's last shot closes down to the opening's over its last 0.6 s (no change at the seam)."""
    sh = seg["shot"]
    if sh.get("loop"):
        a = SHOTS[0].get("shutter", 0.5)
        u = min(1.0, max(0.0, (t - (seg["t1"] - 0.6)) / 0.6))
        return 0.5 + (a - 0.5) * _ease(u, "io")
    return sh.get("shutter", 0.5)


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
          "fx": _fx(segs, i, f), "caption_low": seg["label"] in CAPTION_LOW, "shutter": _shutter(seg, ft),
          "light": {"ev": float(sh.get("ev", 0.0)), "sun_yaw": float(sh.get("sun_yaw", 0.0)), "fill": sh.get("fill")}}
    if sh["set"] == "road":
        tau = clock_at(seg, ft)
        st.update({"scen": sh["scen"], "tau": round(tau, 7),
                   "tau_sh": [round(clock_at(seg, ft - SHUTTER / 2), 7), round(clock_at(seg, ft + SHUTTER / 2), 7)],
                   "glass": sh.get("glass", "dark"), "flaps": sh.get("flaps"), "hero": sh.get("hero", True),
                   "car": sh.get("car", sh["scen"] in ("hero", "sail")),
                   "scene_fx": {"spray": bool(sh.get("spray")), "gravel": bool(sh.get("gravel")), "air": sh.get("air") or None},
                   "flap_k": round(float(_value(seg, "flap_k", ft, 1.0)), 5),
                   "swing": None if sh.get("swing") is None else round(fs.swing_angle(ft - seg["t0"] - sh["swing"]), 6),
                   "tear_dt": round(tau - fs.TEAR_TAU, 6) if sh.get("flaps") == "fall" else None,
                   "air_phase": round(2.4 * ft, 5)})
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


def visible_action(segs=None) -> dict:
    """What each line says is on screen while it is said: the stone already in the glass at frame 0 behind bare wheels (line 1),
    a groove taking a stone in, carrying it and letting it go at the patch's back (2), the stone going up, not back, in the road's
    frame and the car meeting it (3), a flap catching a stone (4), the flap's bottom within 8 in (5), the blown-back flap letting
    a stone under (6), the bracket and the louvres stopping stones (7), the fuel card (8), a flap lost and the loop (9)."""
    segs = segs or segments()
    problems = []

    def need(ok, what):
        if not ok:
            problems.append(what)
    a1 = _sts(segs, "A1-hit")
    need(0.0 < a1[0]["tau"] - fg.TAU_HIT < 0.008 and fs.crack_growth(a1[0]["tau"]) > 0.99 and
         fs.hero(a1[0]["tau"])["phase"] == "bounced" and a1[0]["flaps"] is None,
         "line 1: frame 0 is not the stone just off the cracked glass behind bare wheels")
    need(all(x["glass"] == "pov" for x in a1), "line 1: the opening is not the driver's view")
    b1 = _sts(segs, "B1-pickup")
    need(b1[0]["tau"] < fs.TAU_CAP < b1[-1]["tau"], "line 2: the groove does not come down on the stone")
    b2 = _sts(segs, "B2-groove")
    need(all(fs.hero(x["tau"])["phase"] == "groove" for x in b2), "line 2: the stone is not riding in its groove")
    b4 = _sts(segs, "B4-peel")
    need(b4[0]["tau"] < 0.0 < b4[-1]["tau"], "line 2: the tread does not let the stone go")
    c1 = _sts(segs, "C1-road")
    need(c1[0]["tau"] < 0.0 < c1[-1]["tau"], "line 3: the roadside shot misses the release")
    vy, vz = fg.release_velocity(fg.PSI_HERO)[1:]
    need(vz > 5 * abs(vy), "line 3: in the road's frame the stone is not mostly going up")
    c4 = _sts(segs, "C4-into")
    need(c4[0]["tau"] < fg.TAU_HIT < c4[-1]["tau"], "line 3: the car does not meet the stone")
    d3 = _sts(segs, "D3-catch")
    hit = fs.flap_stone("catch", 0.1)["hit"]
    need(hit is not None and d3[0]["tau"] < hit["t"] < d3[-1]["tau"] and all(x["flaps"] == "hang" for x in d3),
         "line 4: the flap does not catch the stone")
    need(fg.FLAP_BOTTOM / fg.INCH <= fg.ARIZONA_IN, "line 5: the flap's bottom is above 8 in")
    f3 = _sts(segs, "F3-sail")
    need(all(x["flaps"] == "sail" and math.degrees(fs.sail_theta(fg.V)) > 40 for x in f3), "line 6: the flap is not blown back")
    f4 = _sts(segs, "F4-under")
    need(fs.stone_meets_flap("sail", fs.PSI_SAIL, fg.V) is None and f4[0]["tau"] < 0.047 < f4[-1]["tau"],
         "line 6: the stone does not go under the flap")
    g2 = _sts(segs, "G2-bracket")
    hb = fs.flap_stone("bracket", 0.1)["hit"]
    need(hb is not None and g2[0]["tau"] < hb["t"] < g2[-1]["tau"], "line 7: the bracketed flap does not stop the stone")
    g4 = _sts(segs, "G4-stop")
    hs = fs.flap_stone("slots", 0.1)["hit"]
    need(hs is not None and g4[0]["tau"] < hs["t"] < g4[-1]["tau"], "line 7: the louvres do not stop the stone")
    need(fg.slats_overlap() > 0, "line 7: there is a straight way through the louvres")
    h3 = _sts(segs, "H3-fuel")
    need(any(x["card"] == "1% LESS FUEL" for x in h3), "line 8: no fuel card")
    j1 = _sts(segs, "J1-lose")
    need(j1[0]["tear_dt"] < -0.1 and j1[-1]["tear_dt"] > 0.4, "line 9: no flap lost")
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def loop_seam() -> dict:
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
    if abs(z["tau"] - before) > 1e-4:
        problems.append(f"the last frame's clock {z['tau']:.4f} is not the one before frame 0 ({before:.4f})")
    v_end, v_0 = (z["tau"] - zz["tau"]) * FPS, (frame_state(1)["tau"] - a["tau"]) * FPS
    if abs(v_end - v_0) > 0.03:
        problems.append(f"the clock runs at {v_end:.3f}x into the seam and {v_0:.3f}x out of it")
    d = max(max(abs(p - q) for p, q in zip(z["cam"]["loc"], cam0["loc"])), max(abs(p - q) for p, q in zip(z["cam"]["target"], cam0["target"])),
            abs(z["cam"]["lens"] - cam0["lens"]) / 100)
    if d > 5e-3:
        problems.append(f"the last frame's camera is {d:.4f} off the opening's")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "clock_end": round(z["tau"], 5),
            "clock_before_0": round(before, 5), "speed_in": round(v_end, 4), "speed_out": round(v_0, 4)}


def every_frame(segs=None) -> dict:
    segs = segs or segments()
    problems = []
    for f in range(frame_count()):
        try:
            frame_state(f, segs)
        except Exception as e:                                   # noqa: BLE001 (every failure is reported, with its frame)
            problems.append(f"frame {f}: {e}")
    return {"status": "FAIL" if problems else "PASS", "problems": problems[:10], "failed": len(problems)}


TRACE_N = 48


@functools.lru_cache(maxsize=None)
def apex_tau() -> float:
    """The clock when the hero stone is highest (the top of its arc, road frame)."""
    qs = [fg.TAU_HIT * k / 2000 for k in range(2001)]
    return max(qs, key=lambda q: float(fs.hero(q)["M"][2, 3]))


def _trace(scen: str, tau: float, frame: str, start: float = 0.0) -> list:
    """The hero stone's path from where the tyre lets it go (or from start) to now (the overlay's glowing line): where it was in the
    road's frame, or, for a camera riding with the rig, where it was against the rig (each past point carried on as far as the rig has
    gone since), so the line is the path the picture shows."""
    v = fs.SCENARIOS[scen]["v"]
    top = min(tau, fg.TAU_HIT)
    if top <= start:
        return []
    out = []
    for q in [start + (top - start) * k / (TRACE_N - 1) for k in range(TRACE_N)]:
        r = fs.hero(q) if scen in ("hero", "sail") else fs.flap_stone(scen, q)
        x, y, z = (float(c) for c in r["M"][:3, 3])
        if frame == "rig":
            y += v * (tau - q)
        out.append((x, y, z))
    return [out]


def part_region(st) -> list[tuple]:
    """World points outlining a part that is a region of a mesh, not a whole one (part_closeup measures their box in the picture):
    "patch": the hero tyre's tread where it lies on the road (its flat, the tread blocks' height up); "groove": the tread band round
    the stone (20 deg either side of it) as it rides up the tyre's back; "gap": the parked flap's bottom edge (its lowest 20 cm) and
    the gap under it down to the lot."""
    kind = st["part"]["region"]
    xc, hw = fg.HERO_SIDE * fg.OUTER_C, fg.TYRE_HALF_W
    if kind == "gap":
        X, Y, Z = YARD
        x0, x1 = fg.HERO_SIDE * fg.FLAP_X - fg.FLAP_W / 2, fg.HERO_SIDE * fg.FLAP_X + fg.FLAP_W / 2
        return [(X + x, Y + y, Z + z) for x in (x0, x1) for y in (fg.FLAP_Y - fg.FLAP_T, fg.FLAP_Y) for z in (0.0, fg.FLAP_BOTTOM + 0.20)]
    tau = st["tau"]
    oy = fs.SCENARIOS[st["scen"]]["v"] * tau
    if kind == "patch":
        return [(x, oy + y, z) for x in (xc - hw, xc + hw) for y in (fg.AXLE - fg.PATCH_HALF, fg.AXLE + fg.PATCH_HALF)
                for z in (0.0, 0.03)]
    if kind == "groove":
        phi = fs.roll(tau) - fs.roll(fs.TAU_CAP) - fs.PATCH_PHI          # the stone's angle behind the bottom (it rides one turn)
        out = []
        for th in (phi + math.radians(5.0 * k) for k in range(-4, 5)):
            y, z = fg.AXLE - fg.R_TIRE * math.sin(th), max(0.0, fg.R_LOADED - fg.R_TIRE * math.cos(th))
            out += [(xc - hw, oy + y, z), (xc + hw, oy + y, z)]
        return out
    raise ValueError(kind)


def points(st, ctx=None) -> dict:
    """The overlay's world points for this frame: the hero stone and its trace, the stub, the bracket; the crossed-out arrow (C2: from
    the duals' back to the hanging stone: the throw back the truck's driver would think he saw); the gap under the parked flap (E2:
    its bottom edge, the lot under it); the sail's angle (F3: the clamp, straight down from it, the blown-back bottom edge)."""
    out = {}
    seg = next((g for g in segments() if g["label"] == st["segment"]), None)
    frame = seg["shot"].get("frame", "world") if seg else "world"
    hx = fg.HERO_SIDE * fg.FLAP_X
    if st["set"] == "road":
        scen, tau = st["scen"], st["tau"]
        v = fs.SCENARIOS[scen]["v"]
        r = fs.hero(tau) if scen in ("hero", "sail") else fs.flap_stone(scen, tau)
        out["hero"] = tuple(float(x) for x in r["M"][:3, 3])
        tr = next((d for d in (st.get("fx") or {}).get("draw", []) if d["kind"] == "trace"), None)
        out["trace"] = _trace(scen, tau, frame, apex_tau() if tr and tr.get("from") == "apex" else 0.0)
        out["stub"] = (hx, v * tau + fg.FLAP_Y - 0.01, fg.FLAP_TOP - 0.03)
        out["bracket"] = (hx, v * tau + fg.FLAP_Y - fg.FLAP_T - 0.026, fg.FLAP_TOP - 0.55 * fg.FLAP_L + 0.02)   # its cross bar
        out["xarrow"] = [(fg.HERO_X, v * tau + fg.TYRE_BACK - 0.05, 0.42), out["hero"]]
        if st.get("flaps") in ("sail", "hang", "bracket", "slots"):
            state = st["flaps"]
            c = fs.flap_curve(state, tau, -1, v, st.get("flap_k", 1.0) if state == "sail" else 1.0)
            top = (hx, v * tau + float(c[0, 0]), float(c[0, 1]))
            out["sail"] = [top, (hx, top[1], top[2] - fg.FLAP_L), (hx, v * tau + float(c[-1, 0]), float(c[-1, 1]))]
    else:
        X, Y, Z = YARD
        out["gap"] = [(X + hx, Y + fg.FLAP_Y - 0.02, Z + fg.FLAP_BOTTOM), (X + hx, Y + fg.FLAP_Y - 0.02, Z + 0.002)]
    return out


if __name__ == "__main__":
    sg = segments()
    from benchmarks.hook_gate import first_second
    print(json.dumps({"frames": frame_count(), "every_frame": every_frame(sg), "first_second": first_second(cards(), first_word_s()),
                      "pace": pace(sg), "alignment": scene_alignment(sg), "action": visible_action(sg), "loop": loop_seam(),
                      "cards": [(k_["text"], round(k_["t0"], 2), round(k_["t1"], 2)) for k_ in cards()],
                      "shots": [(x["label"], round(x["t0"], 3), round(x["t1"] - x["t0"], 2)) for x in sg]}, indent=None))
