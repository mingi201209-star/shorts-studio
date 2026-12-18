"""EP.68 timeline: why a trailer that breaks loose brakes itself. About 51 s, one chain (problem -> fix -> new problem -> fix), frame 1
at the event's peak (from the driver's seat of the car behind: the trailer that just broke loose sliding on its locked wheels, sparks
pouring from its dropped nose, its tractor gone into the left lane), a card from frame 0 and the voice at once, and a last shot that
slows into the first frame (the loop).

Lines and shots:
1. This trailer just broke loose from its truck, | and its brakes slammed on by themselves.  A1 the driver's view, held
   ("WHO BRAKED?").  A2 low beside the tandem, riding with it: the locked wheels sliding, smoking (slowed).  A3 the brake chamber on
   the axle, its rod out (frozen, circled).
2. Big rigs brake with air, | pumped up to about 125 psi: | press the pedal, | and air pushes the brakes on.  B1 the rig cruising
   ("AIR BRAKES").  B2 the dash's air gauge, the needles climbing to 125 ("125 PSI").  B4 the boot on the treadle.  B5 the brake
   cut open: air into the chamber, the rod out, the slack adjuster turning the S-cam, the shoes on the drum.
3. Let off, | and the air rushes out. | That's the hiss you hear from trucks in traffic.  C1 the cutaway letting go: the air out, the
   shoes back.  C2 a rig in traffic: the pedal let off, a puff of dust under the trailer ("PSSST").
4. But hoses tear and air leaks away, | and brakes that need air would just quit.  D1 the red line between the tractor and the
   trailer splitting, an air jet.  D2 the gauge falling.  D3 the cutaway: the pedal down, no air, nothing moves, the drum spins on
   ("NO AIR?").
5. So the parking and emergency brakes work backwards: | powerful springs clamp them on, | and air holds them off.  E1 the chamber
   from outside: the spring brake's can behind the service chamber ("SPRING BRAKES").  E2 cut open: the power spring.  E3 the spring
   pushing the rod out: the shoes clamp.  E4 air into the spring chamber: the spring squeezed back, the brake off.
6. That long hiss when a truck parks? | That's the driver letting the air out of the springs, | so they hold it.  F1 a rig parked in
   the lot: the long hiss, dust blowing out under its axles ("PSSSHHH").  F2 the yellow parking knob pulled out.  F3 the cutaway: the
   air out of the spring chamber, the spring out, the brake on.
7. But if the springs grab at speed, | a lightly loaded rig can skid out of control.  G1 an empty rig at speed: its tandem locks,
   smoking.  G2 from above: its trailer swinging out across the lanes ("SKID").
8. So a red light, | often with a buzzer, | warns the driver before the air drops below 55 psi, | while there's still enough to stop.
   H1 the dash: the red LOW AIR light ("LOW AIR").  H2 the needle falling.  H3 the needle at 55, frozen and circled ("55 PSI").
   H4 the rig pulling onto the shoulder and stopping, its hazards on.
9. Rip the hose out, though, | and the springs don't wait.  J1 slowed: the lines between the tractor and the trailer stretching and
   tearing.  J2 the driver's view again, slowing into the first frame.

Clocks: each shot runs one scenario on its own clock (seconds; the breakaway's 0 is the kingpin out of the jaws) through knots
(monotone cubic: slow motion, fast forward, freezes), or in real time from a zero: the shot's start, the previous shot's zero (one
drive across a cut), or the moment the shot's brake shoes meet ("brake_on") or leave ("brake_off") the drums. The cutaways ride
on a rig that is really moving: it rolls at walking pace, stops only once the shoes bite, and pulls away only once they let go; with
no air (line 4) it cruises at highway speed, the drum spinning on; parked (line 6) it stands.

Cameras stand in the world ("world") or ride with the car ("car"), the trailer ("trailer"), the tractor ("tractor") or a level frame
that follows the trailer along the road ("chase"). The hand-held drift is
periodic over the film, so the loop has no seam."""
from __future__ import annotations

import functools
import json
import math
from pathlib import Path

import numpy as np

from benchmarks.air_brake import brake_geom as bg
from benchmarks.air_brake import brake_sim as bs
from benchmarks.wheel_off.wheel_timeline import _ease, _fstop_mix, _pchip, _shake, _turn

FPS = 24
ROOT = Path(__file__).resolve().parents[2]
AUDIO_DIR = ROOT / "examples/episodes/ep68-audio"
SHUTTER = 0.5 / FPS
DRIFT = 0.20
POV_DRIFT = 0.10
EYE = bg.EYE
PEAK = bg.tau_peak()
SLOW = 0.30                                   # the opening's slow motion (the clock's rate)

REVEAL = "E2-cut"                             # the power spring cut open, under "work BACKWARDS" (the channel's sting)
CAPTION_LOW = ("A1-pov", "B2-gauge", "D2-gauge", "F2-knob", "H1-light", "H2-needle", "H3-55", "J2-loop")

CARDS = [("WHO BRAKED?", 0.0, (1, "by")), ("AIR BRAKES", (2,), (2, "pumped")), ("125 PSI", (2, "125"), (2, "press")),
         ("PSSST", (3, "hiss"), (4,)), ("NO AIR?", (4, "brakes"), (5,)), ("SPRING BRAKES", (5, "parking"), (5, "powerful")),
         ("PSSSHHH", (6, "hiss"), (6, "that's")), ("SKID", (7, "skid"), (8,)), ("LOW AIR", (8, "red"), (8, "warns")),
         ("55 PSI", (8, "55"), (8, "while"))]


def W(line: int, word: str, k: int = 1, off: float = 0.0) -> tuple:
    return ("w", line, word, k, off)


def cam(loc, target, lens, roll=0.0, fstop=0.0, focus=None) -> dict:
    c = {"loc": tuple(float(v) for v in loc), "target": tuple(float(v) for v in target), "lens": float(lens), "roll": float(roll),
         "fstop": float(fstop)}
    if focus:
        c["focus"] = float(focus)
    return c


def push(c: dict, k: float = 0.08, lens: float = 3.0) -> dict:
    loc = tuple(a + (b - a) * k for a, b in zip(c["loc"], c["target"]))
    return dict(cam(loc, c["target"], c["lens"] + lens, c["roll"], c["fstop"]), **({"focus": c["focus"]} if c.get("focus") else {}))


def pull(c: dict, k: float = 0.08, lens: float = 3.0) -> dict:
    loc = tuple(a + (a - b) * k for a, b in zip(c["loc"], c["target"]))
    return dict(cam(loc, c["target"], c["lens"] - lens, c["roll"], c["fstop"]), **({"focus": c["focus"]} if c.get("focus") else {}))


def slide(c: dict, dx=0.0, dy=0.0, dz=0.0, lens=0.0) -> dict:
    return dict(cam(tuple(a + d for a, d in zip(c["loc"], (dx, dy, dz))), tuple(a + d for a, d in zip(c["target"], (dx, dy, dz))),
                    c["lens"] + lens, c["roll"], c["fstop"]), **({"focus": c["focus"]} if c.get("focus") else {}))


def _aim(eye, yaw_deg, pitch_deg, dist=30.0):
    """A target from an eye: yaw + to the right of straight ahead (+y), pitch + up."""
    y, p = math.radians(yaw_deg), math.radians(pitch_deg)
    return (eye[0] + dist * math.sin(y) * math.cos(p), eye[1] + dist * math.cos(y) * math.cos(p), eye[2] + dist * math.sin(p))


# ---------------------------------------------------------------- the cameras (their frames' coordinates)

POV = cam(EYE, _aim(EYE, 4.9, -1.8), 70.0)               # (car) the driver's eye: frame 1 (EP.66's lens: the windshield fills the
POV_IN = cam(EYE, _aim(EYE, 5.2, -1.7), 73.0)             # frame from its frit to the dash, the trailer and the tractor side by side)
TANDEM_LOW = cam((-3.05, 0.70, 0.50), (-1.10, 4.00, 0.55), 22.0)                    # (trailer) low off the left side, behind the tandem
TANDEM_LOW2 = cam((-3.30, 0.90, 0.55), (-1.10, 4.00, 0.55), 24.0)                   # (both axles' wheels whole in the picture)
CHAMBER = cam((0.05, 3.85, 0.30), (-0.40, 3.40, 0.50), 24.0)                        # (trailer) under the trailer, between the axles: the
                                                                                      # left rear chamber, its rod out (lit by a fill: in the
                                                                                      # trailer's shadow it was a silhouette, the preview)
CRUISE = cam((-6.5, -9.0, 3.2), (0.0, 9.0, 1.6), 24.0)                              # (chase) behind on the left, high-ish: the rig
CRUISE2 = cam((-6.0, -2.0, 2.8), (0.0, 12.0, 1.6), 25.0)
GAUGE = cam((-0.47, -1.62, 2.02), (-0.55, -0.985, 1.80), 30.0, fstop=2.8)           # (tractor) over the wheel: the cluster, the road
GAUGE_IN = cam((-0.55, -1.262, 1.947), (-0.55, -0.992, 1.816), 40.0, fstop=2.8)       # square on the air gauge, its lamps above it
GAUGE_MID = cam((-0.42, -1.45, 2.03), (-0.55, -0.99, 1.83), 38.0, fstop=2.8)          # from the right: the air gauge, the side ones soft
NEEDLE = cam((-0.5688, -1.1229, 1.9124), (-0.5688, -0.9792, 1.8420), 50.0, fstop=4.0)  # the needles' tips near 55, the red arc
TREADLE = cam((0.08, -1.02, 1.26), (-0.40, -0.96, 1.16), 26.0, fstop=5.6)            # the footwell from the right: boot, treadle, plunger
CUT = cam((-0.10, 3.70, 0.24), (-0.78, 3.05, 0.46), 20.0)       # (trailer) from between the axles, low: the chamber, its rod, the
CUT_WIDE = cam((0.25, 3.90, 0.30), (-0.62, 3.10, 0.48), 20.0)   # slack adjuster, the drum's glow and the tyre on the moving road
CUT_MID = cam((0.075, 3.80, 0.27), (-0.70, 3.075, 0.47), 18.0)   # halfway out to CUT_WIDE: the whole brake in the picture
CUT_CHAMBER = cam((0.10, 3.75, 0.40), (-0.32, 3.40, 0.55), 28.0)   # the spring brake chamber cut open, its spring and its air
TRAFFIC_LOW = cam((-3.8, 1.2, 0.55), (-0.6, 4.4, 0.35), 26.0)                        # (trailer) low beside the tandem, in traffic
HOSE = cam((-1.75, 16.40, 1.70), (-0.45, 16.42, 1.30), 32.0)                         # (trailer) in the gap between the box and the cab, from
                                                                                      # the left: the coiled lines across it (the box's corner
                                                                                      # and the cab's extender frame them)
PARK = cam((-9.0, 2.0, 1.2), (-0.8, 6.5, 0.4), 26.0)                                 # (trailer) the parked rig, low, from the left
KNOB = cam((-0.148, -1.280, 1.740), (-0.186, -1.040, 1.600), 50.0, fstop=8.0)       # (tractor) the yellow knob, a quarter turned
SKID_CHASE = cam((-5.5, -14.0, 3.5), (0.0, 8.0, 1.0), 26.0)                          # (world, follows: "chase") the empty rig at speed
SKID_TOP = cam((-4.0, 30.0, 52.0), (-4.0, 52.0, 0.0), 22.0)                          # (world) high above: the trailer swinging out
LIGHT = cam((-0.55, -1.257, 2.00), (-0.55, -0.97, 1.86), 60.0, fstop=2.8)           # (tractor) the lamps over the air gauge
SHOULDER = cam((9.5, 60.0, 4.5), (2.0, 95.0, 1.2), 24.0)                             # (world) ahead on the right: the rig onto the shoulder
RIP = cam((0.40, 16.45, 2.90), (-1.45, 16.72, 1.30), 22.0)                          # (trailer) over the gap from the right, the tractor
                                                                                      # pulling away left: the lines stretched taut, torn
CUT_FILL = (40.0, 0.35, 0.25)                         # the cutaways' work light: power (W), right of the lens, above it (m)
# the cab's fill (the same light, kept out of every reflection there): power (W), right of the lens, above it (m)
FILL_DASH, FILL_IN, FILL_MACRO, FILL_KNOB, FILL_FOOT = (6.0, 0.15, 0.10), (4.0, 0.12, 0.10), (3.0, 0.10, 0.10), (8.0, 0.10, 0.10), \
    (10.0, 0.0, 0.15)


SHOTS = [
    # 1
    dict(label="A1-pov", cue=0.0, lines=(1,), set="road", scen="break", frame="car", clock=[("start", PEAK), ("end", None)],
         cam=[("start", POV), ("end", POV_IN)], drift=POV_DRIFT, glass="pov", part=None, subject=["trailer", "tractor"],
         fx={"sparks": True, "smoke": True, "marks": True}),
    dict(label="A2-tandem", out="zoom", cue=(1, "and"), lines=(1,), set="road", scen="break", frame="trailer", clock=[("start", 2.30), ("end", 2.62)],
         cam=[("start", TANDEM_LOW), ("end", TANDEM_LOW2)], part={"name": "the locked tandem", "groups": ["tandem_L"]},
         subject=["tandem_L"], fx={"sparks": True, "smoke": True, "marks": True}),
    dict(label="A3-chamber", cue=(1, "by"), lines=(1,), set="road", scen="break", frame="trailer", clock=[("start", 2.75)],
         cam=[("start", CHAMBER), ("end", push(CHAMBER, 0.05, 2.0))], part={"name": "the rear left brake chamber", "groups": ["hero_chamber"]},
         subject=["hero_chamber"], fx={"sparks": False, "smoke": True, "marks": True, "circle": ("start", "end", "chamber")},
         brake={"spring_air": 0.0, "service": 0.0}, fill=(30.0, 0.30, 0.25)),
    # 2
    dict(label="B1-cruise", out="whip", cue=(2,), lines=(2,), set="road", scen="cruise", frame="chase", clock=[("start", 0.0), ("end", 1.5)],
         cam=[("start", CRUISE), ("end", CRUISE2)], part=None, subject=["rig"]),
    dict(label="B2-gauge", cue=(2, "pumped"), lines=(2,), set="cab", scen="cruise", frame="tractor", clock=[("start", 0.0)],
         cam=[("start", GAUGE), (W(2, "125", 1, 0.0), GAUGE_IN), ("end", push(GAUGE_IN, 0.04, 1.5))],
         part={"name": "the air gauge", "groups": ["gauge"]}, subject=["gauge"], psi=[("start", 92.0), (W(2, "125", 1, 0.35), 125.0)],
         fill=FILL_DASH),
    dict(label="B4-treadle", cue=("w_end", 2, "125", 0.06), lines=(2,), set="cab", scen="cruise", frame="tractor", clock=[("start", 0.0)],
         cam=[("start", TREADLE), ("end", push(TREADLE, 0.05, 2.0))], part={"name": "the brake treadle", "groups": ["treadle"]},
         subject=["treadle"], pedal=[("start", 0.0), (W(2, "press", 1, 0.0), 0.0), (W(2, "pedal", 1, 0.1), 1.0)], fill=FILL_FOOT),
    dict(label="B5-apply", cue=(2, "and"), lines=(2,), set="brake", scen="roll_stop", frame="trailer", clock={"zero": "brake_on"},
         cam=[("start", CUT_MID), ("end", push(CUT_MID, 0.06, 2.0))], part={"name": "the brake, cut open", "groups": ["brake"]},
         subject=["brake"], brake={"service": [("start", 0.0), (W(2, "pushes", 1, 0.05), 0.0), (W(2, "on", 1, 0.0), 1.0)],
                                   "spring_air": 1.0}, fill=CUT_FILL),
    # 3
    dict(label="C1-release", cue=(3,), lines=(3,), set="brake", scen="roll_go", frame="trailer", clock={"zero": "brake_off"},
         cam=[("start", push(CUT, 0.06, 2.0)), ("end", CUT_WIDE)], part={"name": "the brake, cut open", "groups": ["brake"]},
         subject=["brake"], brake={"service": [("start", 1.0), (W(3, "and", 1, 0.0), 1.0), (W(3, "out", 1, 0.2), 0.0)],
                                   "spring_air": 1.0}, exhaust=[(W(3, "and", 1, 0.0), 1.0), (W(3, "out", 1, 0.5), 0.0)], fill=CUT_FILL),
    dict(label="C2-traffic", out="whip", cue=(3, "that's"), lines=(3,), set="road", scen="traffic", frame="trailer",
         clock=[("start", 1.95), ("end", 3.05)], cam=[("start", TRAFFIC_LOW), ("end", push(TRAFFIC_LOW, 0.05, 2.0))], part=None,
         subject=["tandem_L"], fx={"dust": "traffic"}),
    # 4
    dict(label="D1-hose", cue=(4,), lines=(4,), set="road", scen="cruise", frame="trailer", clock=[("start", 0.0), ("end", 1.1)],
         cam=[("start", HOSE), ("end", push(HOSE, 0.06, 2.0))], part={"name": "the air lines", "groups": ["hoses"]},
         subject=["hoses"], hose={"split": W(4, "tear", 1, 0.0)}),
    dict(label="D2-gauge", cue=(4, "and"), lines=(4,), set="cab", scen="cruise", frame="tractor", clock=[("start", 0.0)],
         cam=[("start", GAUGE_MID), ("end", push(GAUGE_MID, 0.05, 2.0))], part={"name": "the air gauge", "groups": ["gauge"]},
         subject=["gauge"], psi=[("start", 118.0), ("end", 62.0)], fill=FILL_IN),
    dict(label="D3-noair", cue=(4, "and", 2), lines=(4,), set="brake", scen="cruise", frame="trailer", clock={"zero": "start"},
         cam=[("start", CUT_WIDE), ("end", push(CUT_WIDE, 0.06, 2.0))], part={"name": "the brake, cut open", "groups": ["brake"]},
         subject=["brake"], brake={"service": 0.0, "spring_air": 1.0}, noair=True, fill=CUT_FILL),
    # 5
    dict(label="E1-spring", cue=(5,), lines=(5,), set="brake", scen="roll", frame="trailer", clock={"zero": "start"},
         cam=[("start", CUT_CHAMBER), ("end", push(CUT_CHAMBER, 0.06, 2.0))],
         part={"name": "the spring brake chamber", "groups": ["chamber"]}, subject=["chamber"], brake={"service": 0.0, "spring_air": 1.0},
         cutaway=[("start", 0.0), ("end", 0.0)], fill=CUT_FILL),
    dict(label="E2-cut", cue=(5, "work"), lines=(5,), set="brake", scen="roll", frame="trailer", clock={"zero": "prev"},
         cam=[("start", push(CUT_CHAMBER, 0.06, 2.0)), ("end", push(CUT_CHAMBER, 0.12, 4.0))],
         part={"name": "the power spring", "groups": ["chamber"]}, subject=["chamber"], brake={"service": 0.0, "spring_air": 1.0},
         cutaway=[("start", 0.0), (0.45, 1.0)], fill=CUT_FILL),
    dict(label="E3-clamp", cue=(5, "powerful"), lines=(5,), set="brake", scen="roll_stop", frame="trailer", clock={"zero": "brake_on"},
         cam=[("start", CUT_MID), ("end", push(CUT_MID, 0.06, 2.0))], part={"name": "the brake, cut open", "groups": ["brake"]},
         subject=["brake"], brake={"service": 0.0, "spring_air": [("start", 1.0), (W(5, "clamp", 1, 0.0), 0.0)]}, fill=CUT_FILL),
    dict(label="E4-hold", cue=(5, "and", 2), lines=(5,), set="brake", scen="roll_go", frame="trailer", clock={"zero": "brake_off"},
         cam=[("start", CUT_CHAMBER), ("end", push(CUT_CHAMBER, 0.06, 2.0))],
         part={"name": "the spring brake chamber", "groups": ["chamber"]}, subject=["chamber"],
         brake={"service": 0.0, "spring_air": [("start", 0.0), (W(5, "holds", 1, 0.0), 0.0), (W(5, "off", 1, 0.1), 1.0)]},
         fill=CUT_FILL),
    # 6
    dict(label="F1-park", out="zoom", cue=(6,), lines=(6,), set="road", scen="park", frame="trailer", clock=[("start", 0.0), ("end", 2.0)],
         cam=[("start", PARK), ("end", push(PARK, 0.05, 2.0))], part=None, subject=["rig"], fx={"dust": "park"}),
    dict(label="F2-knob", cue=(6, "that's"), lines=(6,), set="cab", scen="park", frame="tractor", clock=[("start", 0.0)],
         cam=[("start", KNOB), ("end", push(KNOB, 0.05, 2.0))], part={"name": "the parking brake knob", "groups": ["knob"]},
         subject=["knob"], knob=[("start", 0.0), (W(6, "letting", 1, 0.0), 0.0), (W(6, "air", 1, 0.0), 1.0)], psi=125.0, fill=FILL_KNOB),
    dict(label="F3-hold", cue=(6, "out"), lines=(6,), set="brake", scen="park", frame="trailer", clock=[("start", 0.0)],
         cam=[("start", CUT_WIDE), ("end", push(CUT_WIDE, 0.06, 2.0))], part={"name": "the brake, cut open", "groups": ["brake"]},
         subject=["brake"], brake={"service": 0.0, "spring_air": [("start", 1.0), (W(6, "springs", 1, 0.0), 0.0)]}, fill=CUT_FILL),
    # 7
    dict(label="G1-grab", cue=(7,), lines=(7,), set="road", scen="skid", frame="chase", clock=[("start", -0.9), ("end", 0.9)],
         cam=[("start", SKID_CHASE), ("end", push(SKID_CHASE, 0.05, 2.0))], part=None, subject=["rig"],
         fx={"smoke": "skid", "marks": "skid"}),
    dict(label="G2-swing", out="whip", cue=(7, "a"), lines=(7,), set="road", scen="skid", frame="world", clock=[("start", 0.9), ("end", 3.1)],
         cam=[("start", SKID_TOP), ("end", push(SKID_TOP, 0.05, 1.5))], part=None, subject=["rig"], fx={"smoke": "skid", "marks": "skid"}),
    # 8
    dict(label="H1-light", cue=(8,), lines=(8,), set="cab", scen="cruise", frame="tractor", clock=[("start", 0.0)],
         cam=[("start", LIGHT), ("end", push(LIGHT, 0.05, 2.0))], part={"name": "the low air warning light", "groups": ["lamp"]},
         subject=["lamp"], psi=[("start", 60.7), (W(8, "red", 1, 0.0), 60.0), ("end", 57.8)], fill=FILL_IN),
    dict(label="H2-needle", cue=(8, "warns"), lines=(8,), set="cab", scen="cruise", frame="tractor", clock=[("start", 0.0)],
         cam=[("start", NEEDLE), ("end", push(NEEDLE, 0.06, 2.0))], part={"name": "the air gauge's needles", "groups": ["needles"]},
         subject=["gauge"], psi=[("start", 57.8), ("end", 56.0)], fill=FILL_MACRO),
    dict(label="H3-55", cue=(8, "below"), lines=(8,), set="cab", scen="cruise", frame="tractor", clock=[("start", 0.0)],
         cam=[("start", GAUGE_IN), ("end", push(GAUGE_IN, 0.04, 1.5))], part={"name": "the air gauge", "groups": ["gauge"]},
         subject=["gauge"], psi=[("start", 56.0), (W(8, "55", 1, 0.2), 55.0), ("end", 55.0)],
         fx={"circle": (W(8, "55", 1, 0.0), "end", "needle")}, fill=FILL_IN),
    dict(label="H4-shoulder", out="whip", cue=(8, "while"), lines=(8,), set="road", scen="pullover", frame="world", clock=[("start", 3.6), ("end", 10.5)],
         cam=[("start", SHOULDER), ("end", push(SHOULDER, 0.05, 2.0))], part=None, subject=["rig"]),
    # 9
    dict(label="J1-rip", cue=(9,), lines=(9,), set="road", scen="break", frame="trailer",
         clock=[("start", bg.tau_tear() - 0.22), ("end", bg.tau_tear() + 0.16)], cam=[("start", RIP), ("end", push(RIP, 0.06, 2.0))],
         part={"name": "the air lines", "groups": ["hoses"]}, subject=["hoses"], fx={"sparks": True}),
    dict(label="J2-loop", cue=(9, "and"), lines=(9,), set="road", scen="break", frame="car", loop=True,
         clock=[("start", PEAK - 1.05), (("end", -0.55), PEAK - SLOW / FPS - 0.52 * SLOW), ("last", PEAK - SLOW / FPS)],
         cam=[("start", pull(POV, 0.0, 6.0)), ("last", "opening")], drift=POV_DRIFT,
         glass="pov", part=None, subject=["trailer", "tractor"], fx={"sparks": True, "smoke": True, "marks": True}),
]


# ---------------------------------------------------------------- the narration's clock

def _plan_beats() -> list:
    return json.loads((AUDIO_DIR / "plan.json").read_text())["variants"][0]["beats"]


@functools.lru_cache(maxsize=None)
def _audio() -> dict:
    p = AUDIO_DIR / "audio-validation.json"
    if p.exists():
        return json.loads(p.read_text())
    beats = _plan_beats()
    return {"beats": [{"narration_en": b["narration_en"], "start": b["start"]} for b in beats], "seconds": beats[-1]["end"] + 0.6,
            "provisional": True}


def provisional() -> bool:
    return bool(_audio().get("provisional"))


@functools.lru_cache(maxsize=None)
def _capture() -> dict:
    return json.loads((AUDIO_DIR / "capture/capture.json").read_text())


def line_starts() -> list[float]:
    return [b["start"] for b in _audio()["beats"]]


def total_seconds() -> float:
    return _audio()["seconds"]


def _split(words: list, s: float, lead: float) -> tuple:
    out = []
    for w in words:
        parts = w["text"].split()
        a, b = s + w["start"] - lead, s + w["end"] - lead
        n = sum(len(q) + 1 for q in parts)
        c = 0
        for q in parts:
            out.append({"text": q, "start": round(a + (b - a) * c / n, 6), "end": round(a + (b - a) * (c + len(q) + 1) / n, 6)})
            c += len(q) + 1
    return tuple(out)


@functools.lru_cache(maxsize=None)
def words(line: int) -> tuple:
    s = line_starts()[line - 1]
    if provisional():
        b = _plan_beats()[line - 1]
        ws = b["narration_en"].split()
        n = sum(len(w) + 1 for w in ws)
        a, e = b["start"], b["end"]
        out, c = [], 0
        for w in ws:
            out.append({"text": w, "start": a + (e - a) * c / n, "end": a + (e - a) * (c + len(w) + 1) / n})
            c += len(w) + 1
        return tuple(out)
    from benchmarks.air_brake.build_audio import onset_words, tighten_words
    tw, _, _ = tighten_words(line, _capture()["beats"][line - 1]["words"])
    onsets = _audio().get("first_word_onsets")
    tw = onset_words(tw, onsets[line - 1] if onsets else None)
    return _split(tw, s, tw[0]["start"] - 0.06)


def first_word_s() -> float:
    return words(1)[0]["start"]


def _norm(t: str) -> str:
    return t.split()[0].lower().replace("’", "'").replace("‘", "'").strip(".,!?:;'\"“”")


def word_at(line: int, word: str, k: int = 1) -> float:
    hits = [w["start"] for w in words(line) if _norm(w["text"]) == word]
    if len(hits) < k:
        raise ValueError(f"line {line} has no word {word!r} #{k}")
    return hits[k - 1]


def at(st) -> float:
    if isinstance(st, float):
        return st
    if isinstance(st, int):
        return max(0.0, line_starts()[st - 1] - 0.06)
    if len(st) == 1:
        return max(0.0, line_starts()[st[0] - 1] - 0.06)
    if st[0] == "w_end":
        return word_end(st[1], st[2]) + st[3]
    return word_at(*st) - 0.04


def word_end(line: int, word: str, k: int = 1) -> float:
    hits = [w["end"] for w in words(line) if _norm(w["text"]) == word]
    if len(hits) < k:
        raise ValueError(f"line {line} has no word {word!r} #{k}")
    return hits[k - 1]


def _t(ref, t0: float, t1: float) -> float:
    if ref == "start":
        return t0
    if ref == "end":
        return t1
    if ref == "last":
        return (frame_count() - 1) / FPS
    if isinstance(ref, tuple) and ref and ref[0] == "w":
        return word_at(ref[1], ref[2], ref[3]) + ref[4]
    if isinstance(ref, tuple) and ref and ref[0] == "end":
        return t1 + ref[1]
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
    return tuple({"label": s["label"], "t0": tt[i], "t1": tt[i + 1], "lines": s["lines"], "part": s.get("part"), "shot": s, "index": i}
                 for i, s in enumerate(SHOTS))


def blink_hz() -> float:
    """1.5 flashes a second, nudged so a whole number of them fills the film."""
    T = film_seconds()
    return max(1, round(1.5 * T)) / T


# ---------------------------------------------------------------- curves

def _knots(seg, pts_spec) -> tuple[list[float], list]:
    pts = [(_t(w, seg["t0"], seg["t1"]), float(v)) for w, v in pts_spec]
    xs = [p[0] for p in pts]
    if any(b <= a for a, b in zip(xs, xs[1:])):
        raise ValueError(f"{seg['label']}: knots out of order {xs}")
    return xs, [p[1] for p in pts]


def _curve(seg, spec, t: float, default: float = 0.0) -> float:
    """A shot's value at film time t: a constant, or knots (monotone cubic, held flat past the ends)."""
    if spec is None:
        return default
    if isinstance(spec, (int, float)):
        return float(spec)
    xs, ys = _knots(seg, spec)
    if len(xs) == 1:
        return float(ys[0])
    return _pchip(xs, ys, min(max(t, xs[0]), xs[-1]))


_ZEROS: dict = {}


def zero_time(seg, zero: str) -> float:
    """A real-time clock's zero (film time): the shot's start, the previous shot's zero, or the first moment the shot's brake shoes
    meet ("brake_on") or leave ("brake_off") the drums (its rod's stroke through the clearance's share, found to 2 ms)."""
    if zero == "start":
        return seg["t0"]
    if zero == "prev":
        prev = segments()[seg["index"] - 1]
        return zero_time(prev, prev["shot"]["clock"]["zero"])
    key = (seg["label"], round(seg["t0"], 6), round(seg["t1"], 6), zero)
    if key not in _ZEROS:
        contact = bg.CONTACT_FRAC * bg.STROKE_WORK
        ts = np.arange(seg["t0"] - 0.5, seg["t1"] + 0.5, 0.002)
        on = np.array([_brake(seg, float(x))["stroke"] >= contact for x in ts])
        want = zero == "brake_on"
        hits = np.nonzero((on[1:] == want) & (on[:-1] != want))[0]
        if not len(hits):
            raise ValueError(f"{seg['label']}: its shoes never {'meet' if want else 'leave'} the drums")
        _ZEROS[key] = float(ts[hits[0] + 1])
    return _ZEROS[key]


def clock_at(seg, t: float) -> float:
    sh = seg["shot"]
    spec = sh["clock"]
    if sh["label"] == "A1-pov":                          # the opening: from the peak on, slowed (SLOW)
        return PEAK + SLOW * (t - seg["t0"])
    if isinstance(spec, dict):                           # real time from a zero (plus "at": the clock's value there)
        return t - (zero_time(seg, spec["zero"]) + spec.get("lag", 0.0)) + spec.get("at", 0.0)
    spec = [(w, v) for w, v in spec if v is not None]
    xs, ys = _knots(seg, spec)
    if len(xs) == 1:
        return float(ys[0])
    return _pchip(xs, ys, t, extrapolate=True)


# ---------------------------------------------------------------- the camera's frames

def _pose(scen: str, tau: float) -> dict:
    return bs.pose(scen, tau)


def _frame_matrix(seg, t: float) -> np.ndarray:
    sh = seg["shot"]
    fr = sh.get("frame", "world")
    if fr == "world":
        return np.eye(4)
    tau = clock_at(seg, t)
    if fr == "car":
        return bg.car_matrix(tau)
    p = _pose(sh["scen"], tau)
    if fr == "trailer":
        return p["trailer"]
    if fr == "tractor":
        return p["tractor"]
    if fr == "chase":                                    # level, following the trailer's doors along the road
        M = np.eye(4)
        M[1, 3] = p["trailer"][1, 3]
        return M
    raise ValueError(fr)


def _to_world(p, M) -> tuple:
    q = M[:3, :3] @ np.asarray(p, float) + M[:3, 3]
    return tuple(float(v) for v in q)


@functools.lru_cache(maxsize=None)
def _opening_cam() -> dict:
    a1 = segments()[0]
    return _cam_keys(a1, a1["t0"])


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
    for e in sh.get("shake", []):
        y2, p2, r2 = _shake(t, _t(e[0], seg["t0"], seg["t1"]), e[1])
        yaw, pitch, roll = yaw + y2, pitch + p2, roll + r2
    M = _frame_matrix(seg, t)
    c = dict(c, loc=_to_world(c["loc"], M), target=_to_world(c["target"], M))
    return _turn(c, yaw, pitch, roll)


# ---------------------------------------------------------------- one frame

TRANS_FRAMES = 3


def _fx(segs, i: int, f: int) -> dict:
    seg = segs[i]
    t = f / FPS
    sh = seg["shot"]
    fx = {"flash": 0.0, "trans": None, "draw": []}
    circ = (sh.get("fx") or {}).get("circle")
    if circ:
        a, b = _t(circ[0], seg["t0"], seg["t1"]), _t(circ[1], seg["t0"], seg["t1"])
        if a <= t < b + 1e-9:
            fx["draw"].append({"kind": "circle", "on": circ[2], "progress": round(_ease((t - a) / 0.32, "out"), 5), "age": round(t - a, 4)})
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
    sh = seg["shot"]
    if sh.get("loop"):
        a = SHOTS[0].get("shutter", 0.5)
        u = min(1.0, max(0.0, (t - (seg["t1"] - 0.6)) / 0.6))
        return 0.5 + (a - 0.5) * _ease(u, "io")
    return sh.get("shutter", 0.5)


def _brake(seg, t: float) -> dict | None:
    b = seg["shot"].get("brake")
    if b is None:
        return None
    service = _curve(seg, b.get("service"), t)
    spring_air = _curve(seg, b.get("spring_air"), t, 1.0)
    st = bg.brake_state(service, spring_air)
    return {"service": round(service, 5), "spring_air": round(spring_air, 5), **{k: round(float(v), 6) for k, v in st.items()}}


def frame_state(f: int, segs=None) -> dict:
    segs = segs or segments()
    ft = f / FPS
    i = next((j for j, x in enumerate(segs) if x["t0"] <= ft < x["t1"]), len(segs) - 1)
    seg = segs[i]
    sh = seg["shot"]
    u = min(1.0, max(0.0, (ft - seg["t0"]) / (seg["t1"] - seg["t0"])))
    kd = next((k for k in cards() if k["t0"] <= ft < k["t1"]), None)
    scen = sh["scen"]
    tau = clock_at(seg, ft)
    taus = [clock_at(seg, ft - SHUTTER / 2), clock_at(seg, ft + SHUTTER / 2)]
    st = {"frame": f, "film_t": ft, "segment": seg["label"], "u": round(u, 5), "t": round(ft - seg["t0"], 5), "set": sh["set"],
          "part": sh.get("part"), "card": kd["text"] if kd else None, "card_age": round(ft - kd["t0"], 5) if kd else None,
          "subject": list(sh.get("subject", [])), "cam": _camera(seg, ft),
          "cam_sh": [_camera(seg, ft - SHUTTER / 2), _camera(seg, ft + SHUTTER / 2)], "fx": _fx(segs, i, f),
          "caption_low": seg["label"] in CAPTION_LOW, "shutter": _shutter(seg, ft),
          "light": {"ev": float(sh.get("ev", 0.0)), "sun_yaw": float(sh.get("sun_yaw", 0.0)), "fill": sh.get("fill")},
          "v": round(float(bs.pose(scen, tau)["v_trailer"]), 4) if sh["set"] in ("brake", "cab") else None,
          "scen": scen, "tau": round(tau, 7), "tau_sh": [round(x, 7) for x in taus], "glass": sh.get("glass", "dark"),
          "scene_fx": dict(sh.get("fx") or {}), "car": sh.get("car", scen == "break"),
          "blink": (ft * blink_hz()) % 1.0 < 0.5, "brake": _brake(seg, ft),
          "psi": None if sh.get("psi") is None else round(_curve(seg, sh.get("psi"), ft), 4),
          "pedal": round(_curve(seg, sh.get("pedal"), ft), 5), "knob": round(_curve(seg, sh.get("knob"), ft), 5),
          "lamp": bool(sh.get("lamp")) or (sh.get("psi") is not None and _curve(seg, sh.get("psi"), ft) < bg.WARN_ON),
          "exhaust": round(_curve(seg, sh.get("exhaust"), ft), 5), "cutaway": round(_curve(seg, sh.get("cutaway"), ft, 1.0), 5),
          "noair": bool(sh.get("noair")), "hose": sh.get("hose"),
          "hose_dt": None if not sh.get("hose") else round(ft - _t(sh["hose"]["split"], seg["t0"], seg["t1"]), 5)}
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
    """What each line says is on screen while it is said."""
    segs = segs or segments()
    problems = []

    def need(ok, what):
        if not ok:
            problems.append(what)
    a1 = _sts(segs, "A1-pov")
    need(all(x["tau"] >= bg.tau_lock() + 0.3 and bg.gap(x["tau"]) > 3.0 for x in a1),
         "line 1: the opening is not the trailer loose and locked, the tractor away")
    a2 = _sts(segs, "A2-tandem")
    need(all(bg.locked(x["tau"]) for x in a2), "line 1: the tandem is not locked in A2")
    b5 = _sts(segs, "B5-apply")
    need(b5[0]["brake"]["press"] < 0.05 and b5[-1]["brake"]["press"] > 0.9, "line 2: the cutaway's brake does not go on")
    need(b5[0]["v"] > 2.5 and b5[-1]["v"] == 0.0, "line 2: the cutaway's rig is not rolling, then stopped by its brakes")
    need(all(x["v"] >= bs.ROLL["v"] - 1e-6 for x in b5 if x["brake"]["shoe_gap"] > 0.0),
         "line 2: the rig slows before its shoes touch the drums")
    c1 = _sts(segs, "C1-release")
    need(c1[0]["brake"]["press"] > 0.9 and c1[-1]["brake"]["press"] < 0.05, "line 3: the cutaway's brake does not let go")
    need(all(x["v"] == 0.0 for x in c1 if x["brake"]["shoe_gap"] == 0.0) and c1[-1]["v"] > 0.2,
         "line 3: the rig moves with its shoes on the drums, or never pulls away")
    d3 = _sts(segs, "D3-noair")
    need(all(x["brake"]["press"] < 0.01 and x["noair"] for x in d3), "line 4: the brake moves without air")
    need(all(x["v"] > 20.0 for x in d3), "line 4: the drum does not spin on at speed")
    e12 = _sts(segs, "E1-spring") + _sts(segs, "E2-cut")
    need(all(abs(x["v"] - bs.ROLL["v"]) < 1e-6 for x in e12), "line 5: the rig is not rolling while the chamber is shown")
    need(abs((e12[len(_sts(segs, "E1-spring"))]["tau"] - e12[len(_sts(segs, "E1-spring")) - 1]["tau"]) - 1 / FPS) < 1e-4,
         "line 5: the road jumps between E1 and E2")
    e3 = _sts(segs, "E3-clamp")
    need(e3[0]["brake"]["press"] < 0.05 and e3[-1]["brake"]["press"] > 0.9, "line 5: the spring does not clamp")
    need(e3[0]["v"] > 2.5 and e3[-1]["v"] == 0.0, "line 5: the spring brake does not stop the rolling rig")
    e4 = _sts(segs, "E4-hold")
    need(e4[0]["brake"]["press"] > 0.9 and e4[-1]["brake"]["press"] < 0.05, "line 5: the air does not hold the spring off")
    need(all(x["v"] == 0.0 for x in e4 if x["brake"]["shoe_gap"] == 0.0) and e4[-1]["v"] > 0.2,
         "line 5: the rig moves with the spring on, or never pulls away once air holds it off")
    f3 = _sts(segs, "F3-hold")
    need(f3[-1]["brake"]["press"] > 0.9, "line 6: the springs do not hold the parked brake")
    need(all(x["v"] == 0.0 for x in f3), "line 6: the parked rig moves")
    g2 = _sts(segs, "G2-swing")
    need(abs(bs.skid_psi(g2[-1]["tau"])) > math.radians(18), "line 7: the empty trailer does not swing out")
    h3 = _sts(segs, "H3-55")
    need(min(x["psi"] for x in h3) <= 55.5, "line 8: the needle does not reach 55")
    j1 = _sts(segs, "J1-rip")
    need(j1[0]["tau"] < bg.tau_tear() < j1[-1]["tau"], "line 9: the lines do not tear in J1")
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def loop_seam() -> dict:
    n = frame_count()
    a, z = frame_state(0), frame_state(n - 1)
    problems = []
    if z["segment"] != SHOTS[-1]["label"]:
        problems.append("the last shot is not the loop")
    cam0 = _camera(segments()[0], -1.0 / FPS)
    d = max(max(abs(p - q) for p, q in zip(z["cam"]["loc"], cam0["loc"])), max(abs(p - q) for p, q in zip(z["cam"]["target"], cam0["target"])),
            abs(z["cam"]["lens"] - cam0["lens"]) / 100)
    if d > 5e-3:
        problems.append(f"the last frame's camera is {d:.3f} off the opening's")
    dt = a["tau"] - z["tau"]
    if abs(dt - SLOW / FPS) > 0.004:
        problems.append(f"the clock jumps {dt:+.3f} s at the seam")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "camera_off": round(d, 4), "clock_step": round(dt, 4)}


def every_frame(segs=None) -> dict:
    segs = segs or segments()
    problems = []
    for f in range(frame_count()):
        try:
            frame_state(f, segs)
        except Exception as e:                                   # noqa: BLE001 (every failure is reported, with its frame)
            problems.append(f"frame {f}: {e}")
    return {"status": "FAIL" if problems else "PASS", "problems": problems[:10], "failed": len(problems)}


def points(st, ctx=None) -> dict:
    """The overlay's world points (the circles' targets), from the renderer's context."""
    return {k: tuple(v) for k, v in ((ctx or {}).get("points") or {}).items()}


if __name__ == "__main__":
    sg = segments()
    from benchmarks.hook_gate import first_second
    print(json.dumps({"provisional": provisional(), "frames": frame_count(), "every_frame": every_frame(sg),
                      "first_second": first_second(cards(), first_word_s()), "pace": pace(sg), "alignment": scene_alignment(sg),
                      "action": visible_action(sg), "loop": loop_seam(),
                      "cards": [(k_["text"], round(k_["t0"], 2), round(k_["t1"], 2)) for k_ in cards()],
                      "shots": [(x["label"], round(x["t0"], 3), round(x["t1"] - x["t0"], 2)) for x in sg]}, indent=None))
