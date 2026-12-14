"""EP.63 timeline: why a quarter cup of water can kill an engine. 47.1 s, one chain (problem -> fix -> new problem -> fix), frame 1
at the event's peak (the cherry sedan at 35 mph into the flood, a wall of brown water thrown up round it), a card from frame 0 and
the voice at once, and a last shot that runs into the first frame (the loop).

Lines and shots:
1. Less than a quarter cup of water | just killed this engine, | in a split second.
   A1 (held, slow motion) the splash ("1/4 CUP").  A2 close on the intake's slot under the left headlamp, the water over it.
   A3 the car dead in the flood, the waves rolling on ("SPLIT SECOND").
2. Engines breathe through an opening up front, | often low behind the bumper. | When water reaches it, | the engine gulps water
   instead of air.
   B1 the parked car, air drawn into the slot.  B2 close and low: the slot behind the bumper, circled ("AIR INTAKE").  B3 slow
   motion: the thrown water over the slot.  B4 the engine cut in half: water down the runner, past the open valve, into the cylinder.
3. Every cycle, the piston squeezes air | into a space ten times smaller. | But water won't squeeze at all.
   C1 the whole engine turning, the air's dots drawn in and pushed up.  C2 close: the dots crowded into the thin space at the top
   ("10X SMALLER").  C3 the water's layer riding up on the piston, as thick as ever ("WON'T SQUEEZE").
4. And the crank is still spinning, | so something has to give: | the rod. | It buckles like a straw.
   D1 the crank turning, the water nearly at the top.  D2 the reveal (the sting): the piston stops on the water, the rod bows
   ("BENT ROD").  D3 a drinking straw in a press, buckling ("LIKE A STRAW").
5. That's why off-roaders fit a snorkel, | a pipe up the windshield pillar, | so the engine breathes at roof height.
   E1 the car with a snorkel ("SNORKEL").  E2 up the pipe along the pillar.  E3 wading, air into the snorkel's head ("ROOF HEIGHT").
6. But this water was only knee-deep. | The real killer was speed: | hit it fast, | and the bow wave towers over the hood.
   F1 the dead car in the still flood, its depth bracketed ("KNEE-DEEP").  F2 a roadside camera: the car at 35 mph ("SPEED").
   F3 the bow wave over the hood, slow motion ("OVER THE HOOD").
7. So off-roaders cross at a walking pace. | The car pushes a gentle wave ahead, | and right behind it, over the engine, | the
   water dips.
   G1 the car wading ("WALKING PACE").  G2 low on the water: the gentle wave ahead.  G3 the side of the front: the water drawn down
   along it, under the slot ("WATER DIPS").
8. Go in too fast, | and a car makes its own flood.
   H1 the car racing at the water.  H2 into it, slowing into the first frame (the loop) ("ITS OWN FLOOD").

The runs' clocks (hydro_sim: "fast", "wade", "parked") and the cutaways' values are mapped from film time through knots (monotone
cubic: speed ramps, slow motion, holds), so nothing jumps. Road cameras ride with the car (their keys in its frame: x across, y along
from its reference point, z over its ground) unless a shot says "world". The hand-held drift is periodic over the film, so the loop
has no seam."""
from __future__ import annotations

import functools
import json
import math
from pathlib import Path

import numpy as np

from benchmarks.wheel_off.wheel_timeline import _ease, _fstop_mix, _pchip, _shake, _turn

FPS = 24
ROOT = Path(__file__).resolve().parents[2]
AUDIO_DIR = ROOT / "examples/episodes/ep63-audio"
STUDIO = (400.0, 0.0, 60.0)            # hydro_geom.STUDIO (a test checks): the section's root
STRAW_AT = (0.0, 0.40, 0.0)            # hydro_geom.STRAW["at"]
SHUTTER = 0.5 / FPS                    # a 180-degree shutter (film s)
EDGE_Y = -32.77                        # hydro_geom.EDGE_Y (a test checks)
LOCK = 0.9607                          # hydro_sim.lock_cycle() (a test checks): the piston meets the water
# shots whose drawn mark sits where the captions go (the slot circled, the water's bracket, the rod's bend, the dashed level): their
# captions go lower (assemble_hydro_film.CAPTION_MARGIN_V_LOW), found on the full render's stills
CAPTION_LOW = ("B2-low", "B3-reaches", "C3-water", "D2-rod", "G3-dips")

CARDS = [("1/4 CUP", 0.0, (1, "killed")), ("SPLIT SECOND", (1, "split"), (2,)),
         ("AIR INTAKE", (2, "opening"), (2, "when")),
         ("10X SMALLER", (3, "ten"), (3, "but")), ("WON'T SQUEEZE", (3, "won't"), (4,)),
         ("BENT ROD", (4, "rod"), (4, "it")), ("LIKE A STRAW", (4, "like"), (5,)),
         ("SNORKEL", (5, "snorkel"), (5, "a", 2)), ("ROOF HEIGHT", (5, "roof"), (6,)),
         ("KNEE-DEEP", (6, "knee-deep"), (6, "the")), ("SPEED", (6, "speed"), (6, "hit")),
         ("OVER THE HOOD", (6, "towers"), (7,)), ("WALKING PACE", (7, "walking"), (7, "the")),
         ("WATER DIPS", (7, "water", 1), (8,)), ("ITS OWN FLOOD", (8, "own"), 47.0)]
REVEAL = "D2-rod"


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


def Sc(dx, dy, dz) -> tuple:
    """A world point in the engine's studio: y across the cut face, z up from the block's bottom, the cut at x = 0 (the solid at
    x > 0: the cameras stand at x < 0)."""
    return (STUDIO[0] + dx, STUDIO[1] + dy, STUDIO[2] + dz)


def St(dx, dy, dz) -> tuple:
    """A world point by the straw (its foot)."""
    return (STUDIO[0] + STRAW_AT[0] + dx, STUDIO[1] + STRAW_AT[1] + dy, STUDIO[2] + STRAW_AT[2] + dz)


# the road (the car's frame: x across (+ right), y along from its reference point (the nose at +1.93), z over its ground)
O_A1 = cam((-7.8, 2.0, 1.7), (0.0, 0.6, 1.0), 30.0)                  # the opening: square on the car's left side, the splash rising
#                                                                      white against the hills
A1_END = cam((-7.6, 1.95, 1.68), (0.0, 0.6, 1.02), 31.0)
SLOT_CU = cam((-1.75, 3.05, 0.62), (-0.48, 1.86, 0.56), 34.0, fstop=4.0)    # the slot, close, from the front left
SLOT_CU2 = cam((-1.55, 2.85, 0.60), (-0.48, 1.86, 0.56), 38.0, fstop=4.0)
DEAD_WIDE = cam((-7.5, -5.5, 3.6), (0.0, 1.2, 0.4), 30.0)               # the car dead in the flood, from high behind on the left
PARK_Q = cam((-2.3, 4.7, 1.05), (-0.25, 1.5, 0.55), 30.0)              # the parked car's nose, 3/4
SLOT_LOW = cam((-0.84, 2.51, 0.465), (-0.47, 1.86, 0.52), 45.0, fstop=4.0)   # low on the slot, the bumper under it
SLOT_HIT = cam((-2.3, 3.9, 1.25), (-0.4, 1.8, 0.5), 32.0)              # the water arriving at the slot, from ahead on the left
NOSE_SIDE = cam((-4.4, 3.3, 1.2), (0.0, 1.4, 0.6), 30.0)              # the nose buried in the water, from ahead on its left, back
SNORK_Q = cam((3.2, 4.2, 1.45), (0.3, 0.6, 1.0), 32.0)               # the snorkel car, 3/4 front right (lower: less road behind it)
PIPE_LO = cam((1.75, 2.2, 0.95), (0.80, 1.05, 0.82), 36.0, fstop=4.0)    # up the pipe: from its foot...
PIPE_HI = cam((1.75, 2.1, 1.55), (0.66, 0.62, 1.38), 36.0, fstop=4.0)    # ...to its head
WADE_SNK = cam((3.0, 5.2, 1.5), (0.25, 0.9, 0.95), 30.0)              # wading, the snorkel's head over the roof
KNEE = cam((-4.3, 0.6, 0.62), (0.0, 0.5, 0.42), 32.0)                 # the dead car, square on its side, low over the still water
F3_SIDE = cam((8.5, 3.6, 1.7), (0.0, 0.5, 0.95), 30.0)               # the bow wave over the hood: ahead on the right, the whole car, the spray lit through
WALK_Q = cam((-3.3, 5.0, 1.25), (0.0, 1.2, 0.55), 30.0)               # wading, 3/4 front left
WAVE_LOW = cam((-3.2, 5.6, 3.4), (0.25, 1.3, 0.3), 26.0)             # from high ahead on the left: the V of the wave the bumper pushes
DIP_SIDE = cam((-3.0, 1.85, 1.15), (0.0, 1.45, 0.30), 30.0)           # the front's side from a little above: the waterline over the dashed still level at the bumper, under it at the wheel
CHASE = cam((-2.6, -7.5, 1.35), (0.0, 3.0, 0.65), 28.0)               # behind on the left, chasing
H2_MID = cam((-3.6, 3.6, 1.05), (0.0, 1.0, 0.85), 22.0)
# the road, fixed in the world
ROADSIDE = cam((-4.6, EDGE_Y - 1.5, 0.55), (0.0, EDGE_Y - 1.926 - 15.6 * 1.55, 0.6), 40.0)   # at the water's edge, the car racing at
ROADSIDE_END = cam((-4.6, EDGE_Y - 1.5, 0.55), (0.0, EDGE_Y - 1.926 - 15.6 * 0.05, 0.55), 24.0)  # it, the pan following it past
# the engine (world: the studio)
ENG_ALL = cam(Sc(-0.66, -0.12, 0.23), Sc(0.0, 0.02, 0.19), 50.0, fstop=11.0)          # the whole section, 3/4 from the left
ENG_ALL2 = cam(Sc(-0.60, -0.10, 0.24), Sc(0.0, 0.02, 0.19), 52.0, fstop=11.0)
PORT = cam(Sc(-0.484, 0.20, 0.359), Sc(0.0, 0.046, 0.245), 50.0, fstop=11.0)          # the runner, the port, the valve, from above right
PORT2 = cam(Sc(-0.437, 0.186, 0.348), Sc(0.0, 0.046, 0.245), 50.0, fstop=11.0)
TOP_CU = cam(Sc(-0.27, -0.06, 0.27), Sc(0.0, 0.0, 0.228), 55.0, fstop=11.0)           # the cylinder's top: the air, the water
TOP_CU2 = cam(Sc(-0.24, -0.05, 0.265), Sc(0.0, 0.0, 0.228), 60.0, fstop=11.0)
CRANK = cam(Sc(-0.36, -0.14, 0.04), Sc(0.0, 0.0, 0.10), 48.0, fstop=11.0)              # low: the crank and the rod's big end
ROD = cam(Sc(-0.48, 0.10, 0.20), Sc(0.0, 0.0, 0.165), 48.0, fstop=11.0)               # the rod, square-ish, the piston over it
ROD2 = cam(Sc(-0.42, 0.08, 0.19), Sc(0.0, 0.0, 0.16), 52.0, fstop=11.0)
STRAW = cam(St(-0.40, -0.12, 0.16), St(0.0, 0.0, 0.10), 50.0, fstop=8.0)              # the straw in its press
STRAW2 = cam(St(-0.36, -0.10, 0.15), St(0.0, 0.0, 0.10), 54.0, fstop=8.0)

DRIFT = 0.22                            # degrees: the hand-held camera's slow wander outdoors
STUDIO_DRIFT = 0.06

# Each shot: label, cue (the cut), lines, set ("road": a run of hydro_sim with its clock as knots [(when, t)], cameras in the
# car's frame unless frame="world"; "sec": the engine, values "vals" (cycle, water, stream, air; locked: the water stops the
# piston); "straw": the straw, "push"), camera keys [(when, cam[, ease])], its effects, the cut out of it, the part it closes in
# on, the subject (the opening's box).
SHOTS = [
    # 1
    dict(label="A1-splash", cue=0.0, lines=(1,), set="road", run="fast", clock=[("start", 0.47), (1.5, 0.545), ("end", 0.66)],
         cam=[("start", O_A1), ("end", A1_END)], fx=[], out="whip", part=None, subject=["car", "spray"]),
    dict(label="A2-nose", cue=2.05, lines=(1,), set="road", run="fast", clock=[("start", 0.12), ("end", 0.34)],
         cam=[("start", NOSE_SIDE), ("end", push(NOSE_SIDE, 0.06, 2.0))], fx=[], part=None, subject=["car"]),
    dict(label="A3-dead", cue=(1, "split"), lines=(1,), set="road", run="fast", clock=[("start", 2.4), ("end", 3.6)],
         cam=[("start", DEAD_WIDE), ("end", push(DEAD_WIDE, 0.05, 2.0))], fx=[], out="zoom", part=None, subject=["car"]),
    # 2
    dict(label="B1-breathe", cue=(2,), lines=(2,), set="road", run="parked", clock=[("start", 0.0)],
         cam=[("start", PARK_Q), ("end", push(PARK_Q, 0.06, 2.0))], fx=[("airflow", W(2, "breathe", 1, 0.0), "end", "slot")],
         part=None, subject=["car"]),
    dict(label="B2-low", cue=(2, "often"), lines=(2,), set="road", run="parked", clock=[("start", 0.0)],
         cam=[("start", SLOT_LOW), ("end", push(SLOT_LOW, 0.08, 3.0))], fx=[("circle", W(2, "low", 1, 0.0), "end", "slot")],
         out="whip", part={"name": "the intake's slot", "groups": ["slot"]}, subject=["car"]),
    dict(label="B3-reaches", cue=(2, "when"), lines=(2,), set="road", run="fast", clock=[("start", 0.12), ("end", 0.30)],
         cam=[("start", SLOT_HIT), ("end", push(SLOT_HIT, 0.06, 2.0))], fx=[("circle", W(2, "reaches", 1, 0.0), "end", "slot")], out="zoom", part=None, subject=["car"]),
    dict(label="B4-gulps", cue=(2, "the", 2), lines=(2,), set="sec",
         vals={"cycle": [("start", 0.52), ("end", 0.74)], "stream": [("start", 0.0), (W(2, "gulps", 1, 0.1), 0.35), ("end", 1.0)],
               "water": [("start", 0.0), (W(2, "water", 2, 0.0), 0.0), ("end", 1.0)], "air": [("start", 0.35)]},
         cam=[("start", PORT), ("end", PORT2)], fx=[], out="whip",
         part={"name": "the port and the cylinder's top", "box": (Sc(0.0, -0.042, 0.19), Sc(0.0, 0.135, 0.29))}, subject=["sec_all"]),
    # 3
    dict(label="C1-cycle", cue=(3,), lines=(3,), set="sec",
         vals={"cycle": [("start", 0.58), ("end", 0.80)], "water": [("start", 0.0)], "air": [("start", 1.0)]},
         cam=[("start", ENG_ALL), ("end", ENG_ALL2)], fx=[], part=None, subject=["sec_all"]),
    dict(label="C2-ten", cue=(3, "ten"), lines=(3,), set="sec",
         vals={"cycle": [("start", 0.86), (W(3, "smaller", 1, 0.2), 1.0), ("end", 1.0)], "water": [("start", 0.0)], "air": [("start", 1.0)]},
         cam=[("start", TOP_CU), ("end", TOP_CU2)], fx=[("bracket", W(3, "times", 1, 0.0), "end", "gas")], out="zoom",
         part={"name": "the space over the piston", "box": (Sc(0.0, -0.042, 0.215), Sc(0.0, 0.042, 0.245))}, subject=["sec_all"]),
    dict(label="C3-water", cue=(3, "but"), lines=(3,), set="sec",
         vals={"cycle": [("start", 0.80), ("end", 0.93)], "water": [("start", 1.0)], "air": [("start", 1.0)]},
         cam=[("start", TOP_CU), ("end", TOP_CU2)], fx=[("bracket", W(3, "squeeze", 1, 0.0), "end", "water")], out="whip",
         part={"name": "the water on the piston", "box": (Sc(0.0, -0.042, 0.19), Sc(0.0, 0.042, 0.245))}, subject=["sec_all"]),
    # 4
    dict(label="D1-crank", cue=(4,), lines=(4,), set="sec", locked=True,
         vals={"cycle": [("start", 0.885), ("end", 0.953)], "water": [("start", 1.0)], "air": [("start", 1.0)]},
         cam=[("start", CRANK), ("end", push(CRANK, 0.05, 2.0))], fx=[("spin", W(4, "spinning", 1, 0.0), "end", "crank")],
         part={"name": "the crank", "groups": ["crank"]}, subject=["sec_all"]),
    dict(label="D2-rod", cue=(4, "to"), lines=(4,), set="sec", locked=True,
         vals={"cycle": [("start", 0.953), (W(4, "rod", 1, 0.0), LOCK), (W(4, "rod", 1, 0.30), 1.0), ("end", 1.0)],
               "water": [("start", 1.0)], "air": [("start", 1.0)]},
         cam=[("start", ROD), ("end", ROD2)],
         fx=[("shake", W(4, "rod", 1, 0.0), 0.9), ("flash", W(4, "rod", 1, 0.0), 0.6), ("circle", W(4, "rod", 1, 0.35), "end", "rod")],
         out="zoom", part={"name": "the rod", "groups": ["rod"]}, subject=["sec_all"]),
    dict(label="D3-straw", cue=(4, "it"), lines=(4,), set="straw",
         vals={"push": [("start", 0.0), (W(4, "buckles", 1, -0.05), 0.0), (W(4, "straw", 1, 0.2), 1.0), ("end", 1.0)]},
         cam=[("start", STRAW), ("end", STRAW2)], fx=[], out="whip",
         part={"name": "the straw", "groups": ["straw"]}, subject=["straw"]),
    # 5
    dict(label="E1-snorkel", cue=(5,), lines=(5,), set="road", run="parked", snorkel=True, clock=[("start", 0.0)],
         cam=[("start", SNORK_Q), ("end", push(SNORK_Q, 0.06, 2.0))], fx=[], part=None, subject=["car"]),
    dict(label="E2-pillar", cue=(5, "a", 2), lines=(5,), set="road", run="parked", snorkel=True, clock=[("start", 0.0)],
         cam=[("start", PIPE_LO), ("end", PIPE_HI, "io")], fx=[("trace", W(5, "pipe", 1, 0.0), "end", "pipe")],
         part={"name": "the snorkel", "groups": ["snorkel"]}, subject=["car"]),
    dict(label="E3-roof", cue=(5, "so"), lines=(5,), set="road", run="wade", snorkel=True, clock=[("start", -1.0), ("end", 1.0)],
         cam=[("start", WADE_SNK), ("end", push(WADE_SNK, 0.06, 2.0))], fx=[("airflow", W(5, "breathes", 1, 0.0), "end", "head")],
         out="zoom", part=None, subject=["car"]),
    # 6
    dict(label="F1-knee", cue=(6,), lines=(6,), set="road", run="fast", clock=[("start", 5.0), ("end", 7.2)],
         cam=[("start", KNEE), ("end", push(KNEE, 0.06, 2.0))], fx=[("depth", W(6, "only", 1, 0.0), "end", "depth")],
         part=None, subject=["car"]),
    dict(label="F2-speed", cue=(6, "the"), lines=(6,), set="road", run="fast", frame="world", clock=[("start", -1.55), ("end", -0.05)],
         cam=[("start", ROADSIDE), ("end", ROADSIDE_END, "lin")], fx=[], part=None, subject=["car"]),
    dict(label="F3-bow", cue=(6, "hit"), lines=(6,), set="road", run="fast",
         clock=[("start", 0.02), (W(6, "bow", 1, 0.0), 0.26), ("end", 0.62)],
         cam=[("start", F3_SIDE), ("end", push(F3_SIDE, 0.06, 2.0))], fx=[], out="whip", part=None, subject=["car", "spray"]),
    # 7
    dict(label="G1-walk", cue=(7,), lines=(7,), set="road", run="wade", clock=[("start", -1.6), ("end", 0.9)],
         cam=[("start", WALK_Q), ("end", push(WALK_Q, 0.06, 2.0))], fx=[], part=None, subject=["car"]),
    dict(label="G2-wave", cue=(7, "the"), lines=(7,), set="road", run="wade", clock=[("start", 0.9), ("end", 3.3)],
         cam=[("start", WAVE_LOW), ("end", push(WAVE_LOW, 0.05, 2.0))], fx=[("wave", W(7, "gentle", 1, 0.0), "end", "crest_line"), ("arrow", W(7, "wave", 1, 0.0), "end", "crest")],
         part=None, subject=["car"]),
    dict(label="G3-dips", cue=(7, "behind"), lines=(7,), set="road", run="wade", clock=[("start", 3.3), ("end", 5.95)],
         cam=[("start", DIP_SIDE), ("end", push(DIP_SIDE, 0.05, 2.0))], fx=[("level", W(7, "over", 1, 0.0), "end", "dip")],
         out="whip", part=None, subject=["car"]),
    # 8
    dict(label="H1-fast", cue=(8,), lines=(8,), set="road", run="fast", clock=[("start", -1.25), ("end", -0.12)],
         cam=[("start", CHASE), ("end", push(CHASE, 0.08, 2.0))], fx=[], part=None, subject=["car"]),
    dict(label="H2-loop", cue=(8, "car"), lines=(8,), set="road", run="fast", loop=True,
         clock=[("start", -0.12), (W(8, "makes", 1, 0.2), 0.20), (46.1, 0.40)],
         cam=[("start", H2_MID), (46.1, O_A1, "out")],
         fx=[("shake", W(8, "makes", 1, 0.0), 0.5)], part=None, subject=["car", "spray"]),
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
    from benchmarks.hydrolock.build_audio import tighten_words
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


def _value(seg, name: str, t: float):
    xs, ys = _knots(seg, seg["shot"]["vals"][name])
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


def car_at(seg, t: float) -> dict:
    from benchmarks.hydrolock import hydro_sim as hs
    return hs.car(seg["shot"]["run"], clock_at(seg, t))


def _camera(seg, t: float) -> dict:
    """The camera at film time t: the shot's keys, the drift, the shakes; a road camera in the car's frame carried with the car."""
    sh = seg["shot"]
    c = _cam_keys(seg, t)
    amp = sh.get("drift", DRIFT if sh["set"] == "road" else STUDIO_DRIFT)
    yaw, pitch, roll = _drift(t, amp)
    for e in sh.get("fx", []):
        if e[0] == "shake":
            y2, p2, r2 = _shake(t, _t(e[1], seg["t0"], seg["t1"]), e[2])
            yaw, pitch, roll = yaw + y2, pitch + p2, roll + r2
    if sh["set"] == "road" and sh.get("frame", "car") == "car":
        cr = car_at(seg, t)
        c = dict(c, loc=(c["loc"][0], c["loc"][1] + cr["y"], c["loc"][2] + cr["z"]),
                 target=(c["target"][0], c["target"][1] + cr["y"], c["target"][2] + cr["z"]))
    return _turn(c, yaw, pitch, roll)


# ---------------------------------------------------------------- one frame

TRANS_FRAMES = 3


def _fx(segs, i: int, f: int) -> dict:
    """The editing effects on frame f: the white flashes, the cut's transition and what is drawn."""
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
        elif k in ("circle", "trace", "bracket", "airflow", "spin", "depth", "arrow", "level", "wave"):
            a, b = _t(e[1], seg["t0"], seg["t1"]), _t(e[2], seg["t0"], seg["t1"])
            if a <= t < b + 1e-9:
                dur = {"trace": 0.6, "airflow": 0.5, "depth": 0.4, "level": 0.45, "wave": 0.45}.get(k, 0.32)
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
        st["run"] = sh["run"]
        st["clock"] = round(clock_at(seg, ft), 6)
        st["clock_sh"] = [round(clock_at(seg, ft - SHUTTER / 2), 6), round(clock_at(seg, ft + SHUTTER / 2), 6)]
        st["snorkel"] = bool(sh.get("snorkel", False))
        # the spray's exposure: the clock's own seconds a half frame lasts (slow motion: short streaks)
        st["shutter"] = round(abs(st["clock_sh"][1] - st["clock_sh"][0]), 6)
    elif sh["set"] == "sec":
        v = {k: round(_value(seg, k, ft), 6) for k in sh["vals"]}
        v["locked"] = bool(sh.get("locked", False))
        st["sec"] = v
    else:
        st["straw"] = {k: round(_value(seg, k, ft), 6) for k in sh["vals"]}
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
    """What each line says is happening is on screen while it is said: the splash from frame 0 (line 1), water over the slot and
    into the cylinder (2), the air squeezed and the water riding up (3), the piston stopped and the rod bent, the straw buckled (4),
    the snorkel (5), the dead car in the still water and the fast entry (6), the wade with its trough (7), the splash again at the
    end (8)."""
    from benchmarks.hydrolock import hydro_sim as hs
    segs = segs or segments()
    problems = []

    def sts(label):
        s = next(x for x in segs if x["label"] == label)
        return [frame_state(f, segs) for f in range(int(math.ceil(s["t0"] * FPS)), int(math.ceil(s["t1"] * FPS)))]

    a1 = sts("A1-splash")
    if not all(0.4 < x["clock"] < 1.0 and len(hs.spray(x["clock"], 0.002)["c"]) > 5000 for x in a1[:FPS * 2]):
        problems.append("A1 does not open on the splash (the event's peak) for its first two seconds")
    if not all(hs.car("fast", x["clock"])["u"] < 0.5 for x in sts("A3-dead")[-5:]):
        problems.append("line 1: the car is not dead in the water by the end of A3")
    b4 = [x["sec"] for x in sts("B4-gulps")]
    if not (b4[0]["water"] < 0.01 and b4[-1]["water"] > 0.99 and max(x["stream"] for x in b4) > 0.99):
        problems.append("line 2: the water does not run in and fill the cylinder's floor")
    c2 = [x["sec"]["cycle"] for x in sts("C2-ten")]
    if not (c2[0] < 0.9 and abs(c2[-1] - 1.0) < 1e-3):
        problems.append("line 3: the air is not squeezed to the top")
    if not all(x["sec"]["water"] > 0.99 for x in sts("C3-water")):
        problems.append("line 3: no water on the piston in C3")
    d2 = [x["sec"] for x in sts("D2-rod")]
    if not (d2[0]["cycle"] < LOCK and abs(d2[-1]["cycle"] - 1.0) < 1e-3 and all(x["locked"] for x in d2)):
        problems.append("line 4: the piston does not stop on the water with the crank going on (the rod's bend)")
    s3 = [x["straw"]["push"] for x in sts("D3-straw")]
    if not (s3[0] < 0.01 and s3[-1] > 0.99):
        problems.append("line 4: the straw does not buckle")
    if not all(x["snorkel"] for lab in ("E1-snorkel", "E2-pillar", "E3-roof") for x in sts(lab)):
        problems.append("line 5: no snorkel")
    if not all(hs.car("fast", x["clock"])["u"] < 0.05 for x in sts("F1-knee")):
        problems.append("line 6: the car is not standing dead in the still water in F1")
    f3 = [x["clock"] for x in sts("F3-bow")]
    if not (f3[0] < 0.1 and f3[-1] > 0.4):
        problems.append("line 6: the bow wave does not rise in F3")
    if not all(x["run"] == "wade" for lab in ("G1-walk", "G2-wave", "G3-dips") for x in sts(lab)):
        problems.append("line 7: the car is not wading")
    h2 = [x["clock"] for x in sts("H2-loop")]
    if not (h2[0] < 0.0 and h2[-1] > 0.4):
        problems.append("line 8 does not end in the splash")
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def loop_seam() -> dict:
    """The last frame is the frame before frame 0: the same camera (in the car's frame on the same clock) and the opening's clock
    one frame earlier, at the same speed."""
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
