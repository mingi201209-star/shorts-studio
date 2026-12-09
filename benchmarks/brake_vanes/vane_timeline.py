"""EP.59 timeline (pure data): why a brake disc is hollow (vented discs). Every shot shows what its words say; when a line explains a part
the shot closes in on it (hook_gate.part_closeup). Hook rules 3-4: a card from frame 0, the voice at once.

Lines and shots (v3, owner 2026-12-10: a chain, each fix leads to the next problem: heat -> the hollow disc -> more heat -> curved
vanes -> they spin one way -> mirror-image pairs -> why not every disc? -> solid rears):
1. This brake disc isn't solid. | It's hollow, because brakes can get | hot enough to glow.
   A0 (held) the car's front corner, wheel off, the disc glowing from hard stops and turning, hot air streaming out of its edge
   ("WHY HOLLOW?"; frame 1 is the problem, not a part at rest).  A1 the cutaway: a piece of the glowing outboard plate lifts off,
   the vanes inside.  A2 the friction face close, glowing.
2. When you brake, | the pads squeeze the disc, | and your car's speed turns into heat. | Over 80 percent soaks into the disc.
   B1 the caliper, the pressure running down the hose.  B2 the disc and the caliper cut through the caliper's middle, seen from
   above: the pads close on the turning disc (its vanes passing through the cut).  B3 the track under the pads starts to glow ("HEAT").  B4 the whole ring glowing ("80%").
3. Brake hard again and again, | and the heat builds until the pads | lose their grip. That's brake fade.
   C1 three hard stops: the pads clamp three times, the glow steps up.  C2 the caliper, its pads on the disc as the disc glows to its
   hottest (A2 already had the friction face close).  C4 the grip arrows shrink ("BRAKE FADE").
4. So the disc is hollow: two plates, | held apart by rows of vanes, | with air channels in between.
   D1 the section of a disc with a quarter cut out (its top cut face, seen from the front), the two plates traced ("2 PLATES").  D2 the vanes under the opening ("VANES").
   D3 one channel, close, the air flowing through it.
5. As it spins, | the vanes fling hot air out of the edge, | and cool air rushes in near the center, | carrying the heat away.
   E1 the disc starts turning under the opening.  E2 the edge: the air leaves hot.  E3 the inboard side: cool air dives in round the hat.
   E4 the opening's view again: the glowing disc cools as the hot air pours out of its edge, the lights coming back up ("COOLING").
6. But stopping a fast car makes even more heat. | So some use curved vanes, | like a fan's blades, to pump more air.
   F1 a fast car's corner: the curved-vane disc heating up under a red caliper ("MORE HEAT").  F2 the curved vanes under the opening
   ("CURVED").  F3 it turns: more air.
7. But curved vanes are made to spin one way, | and seen from outside, | your left and right wheels spin opposite ways. | So the discs come in pairs: mirror images.
   G1 one curved-vane disc on the bench turning its one way, its arrow ("ONE WAY").  G2 the fast car's corner from outside, the arrow
   anticlockwise.  G3 a left and a right disc on the bench, turning opposite ways.  G4 (reveal) from above: the mirror line between
   them, their vanes curving opposite ways ("MIRROR IMAGES").
8. Then why not make every disc hollow? | The rear brakes do less of the stopping, | so many cars use solid discs back there.
   H1 the plain rear disc.  H2 a front and a rear disc after a stop, one above the other: the front glows, the rear barely.  H3 the
   rear disc cut open the way D1 cut the front one, its one slab traced: no channels ("SOLID").

Camera frames (all world-axed, z up): "c" the car's corner (the hub's centre; +x the car's front, +y outboard), "k" the cutaway (the
disc's centre, same axes; the rear disc at +x REAR_X), "b" the bench top's centre (+z up, the pair at x = -/+PAIR_X)."""
from __future__ import annotations

import json
import math
from pathlib import Path

FPS = 24
AUDIO_DIR = Path(__file__).resolve().parents[2] / "examples/episodes/ep59-audio"
END = 53.72
CARDS = [("WHY HOLLOW?", 0.0, (1, "hollow")), ("HEAT", (2, "heat"), (2, "over")), ("80%", (2, "80"), (3,)),
         ("BRAKE FADE", (3, "that's"), (4,)), ("2 PLATES", (4, "two"), (4, "held")), ("VANES", (4, "vanes"), (4, "with")),
         ("COOLING", (5, "carrying"), (6,)), ("MORE HEAT", (6, "more"), (6, "so")), ("CURVED", (6, "curved"), (6, "like")),
         ("ONE WAY", (7, "one"), (7, "and")), ("MIRROR IMAGES", (7, "mirror"), (8, "why")), ("SOLID", (8, "solid"), END)]
REVEAL = "G4-mirror"

R_OUT, THICK = 0.148, 0.028     # vane_geom.FRONT (repeated so the timeline stays pure data)
REAR_X, PAIR_X = 0.33, 0.205    # vane_set
WINDOW = (math.radians(-110), math.radians(-10))
WEDGE_FACE = math.radians(-95)  # the cut face that shows the section (the wedge runs -95 .. -5 degrees, between vanes): the top one
CALIPER_PHI = math.pi


def cam(mode, loc, target, lens, fstop=0.0, roll=0.0):
    return {"mode": mode, "loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop, "roll": roll}


def c(*a, **k):
    return cam("c", *a, **k)


def k(*a, **kw):
    return cam("k", *a, **kw)


def b(*a, **kw):
    return cam("b", *a, **kw)


def part(name, mode, lo, hi):
    return {"name": name, "mode": mode, "pts": [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]}


def sector(name, mode, r0, r1, a0, a1, z0, z1, centre=(0.0, 0.0, 0.0), n=5):
    """A piece of the disc (radii r0..r1, angles a0..a1 in the disc frame, z0..z1 along the axle) as points in the world-axed frame
    (disc x -> x, disc y -> -z, disc z -> y)."""
    pts = []
    for j in range(n):
        a = a0 + (a1 - a0) * j / (n - 1)
        for r in (r0, r1):
            for z in (z0, z1):
                pts.append((centre[0] + r * math.cos(a), centre[1] + z, centre[2] - r * math.sin(a)))
    return {"name": name, "mode": mode, "pts": pts}


DISC = part("disc", "c", (-R_OUT, 0.0, -R_OUT), (R_OUT, 0.05, R_OUT))
CALIPER = part("caliper", "c", (-0.178, -0.07, -0.065), (-0.098, 0.06, 0.065))
PADS = part("pads", "k", (-0.148, -0.021, -0.03), (-0.098, 0.049, 0.0))     # the section's half pads
TRACK = sector("pad track", "c", 0.098, R_OUT, CALIPER_PHI - 0.75, CALIPER_PHI + 0.2, THICK, THICK)
GRIP = sector("grip", "c", 0.098, 0.18, CALIPER_PHI - 0.45, CALIPER_PHI + 0.45, 0.0, 0.06)
WIN = sector("vanes", "k", 0.098, R_OUT, WINDOW[0], WINDOW[1], 0.0085, THICK)
EDGE = sector("edge", "k", 0.118, 0.19, WINDOW[0] + 0.25, WINDOW[1], 0.0085, 0.0195)
INLET = sector("inlet", "k", 0.084, 0.10, WINDOW[0], WINDOW[1], -0.045, 0.0)
CHANNEL = sector("channel", "k", 0.10, R_OUT, math.radians(-68), math.radians(-52), 0.0085, 0.0195)
SECTION = sector("plates", "k", 0.098, R_OUT, WEDGE_FACE, WEDGE_FACE, 0.0, THICK, n=2)
ARROW = part("disc and arrow", "c", (-0.23, 0.0, -0.23), (0.23, 0.1, 0.23))
ONE = part("one disc", "b", (-PAIR_X - R_OUT, 0.02 - R_OUT, 0.0), (-PAIR_X + R_OUT, 0.02 + R_OUT, 0.06))   # the bench's left disc
PAIR = part("pair", "b", (-PAIR_X - R_OUT, -0.15, 0.0), (PAIR_X + R_OUT, 0.19, 0.06))
BOTH = part("front and rear", "k", (-R_OUT, 0.0, -R_OUT), (REAR_X + 0.139, 0.028, R_OUT))
REAR = part("rear disc", "k", (REAR_X - 0.139, 0.0, -0.139), (REAR_X + 0.139, 0.05, 0.139))
SOLID_SECTION = sector("solid section", "k", 0.090, 0.139, WEDGE_FACE, WEDGE_FACE, 0.0, 0.010, centre=(REAR_X, 0.0, 0.0), n=2)

CORNER = dict(set="corner", disc="front", caliper="whole", paint="black")
CUT = dict(set="cut")
SECTION_LIGHT = {"cut_key": 26.0, "cut_rim": 22.0, "cut_fill": 5.0}   # the cut faces are light: half the light, so they keep their shading
BENCH = dict(set="bench")
W = 1.6                         # rad/s: the disc turning slowly enough to follow a vane
A1_HEAT = 0.75                  # the opened disc still glowing from the opening (A0), the lights not so low that the vanes go dark

SHOTS = [
    # 1
    ("A0-hook", 0.0, c((0.30, 0.33, 0.085), (0.015, 0.015, 0.0), 40.0, 16.0), c((0.285, 0.315, 0.08), (0.015, 0.015, 0.0), 42.0, 16.0),
     dict(CORNER, spin=(0.0, 2.26 * W), air=1.0, heat=1.0, warm=True), (1,), DISC),
    ("A1-hollow", (1, "hollow"), k((0.21, 0.36, 0.25), (0.05, 0.02, 0.07), 47.0), k((0.2, 0.34, 0.24), (0.05, 0.02, 0.07), 49.0),
     dict(CUT, disc="window", lid=(0.0, 1.0), heat=A1_HEAT), (1,), WIN),
    ("A2-glow", (1, "hot"), c((0.03, 0.215, 0.075), (-0.085, 0.028, 0.03), 46.0, 20.0), c((0.026, 0.205, 0.072), (-0.085, 0.028, 0.03), 47.0, 20.0),
     dict(CORNER, spin=(0.0, 1.1 * W), heat=1.0), (1,), TRACK),
    # 2
    ("B1-brake", 2, c((-0.30, 0.26, 0.16), (-0.125, 0.0, 0.03), 40.0, 16.0), c((-0.29, 0.25, 0.155), (-0.125, 0.0, 0.03), 41.0, 16.0),
     dict(CORNER, spin=(0.0, 1.1 * W), overlay="pressure"), (2,), CALIPER),
    ("B2-squeeze", (2, "pads"), k((-0.012, -0.02, 0.262), (-0.112, 0.004, 0.0), 66.0), k((-0.015, -0.02, 0.255), (-0.112, 0.004, 0.0), 68.0),
     dict(CUT, disc="section", spin=(0.0, 1.0 * W), squeeze=(0.0, 1.0), overlay="force", light=SECTION_LIGHT), (2,), PADS),
    ("B3-heat", (2, "and"), c((-0.075, 0.215, 0.115), (-0.105, 0.025, 0.012), 42.0, 18.0), c((-0.076, 0.205, 0.11), (-0.105, 0.025, 0.012), 43.0, 18.0),
     dict(CORNER, spin=(0.0, 2.0 * W), squeeze=1.0, heat=(0.0, 0.42)), (2,), TRACK),
    ("B4-soak", (2, "over"), c((0.20, 0.47, 0.05), (-0.01, 0.015, 0.0), 38.0, 14.0), c((0.19, 0.45, 0.048), (-0.01, 0.015, 0.0), 39.0, 14.0),
     dict(CORNER, spin=(0.0, 2.1 * W), squeeze=1.0, heat=(0.42, 0.58)), (2,), DISC),
    # 3
    ("C1-again", 3, c((0.33, 0.36, -0.06), (-0.01, 0.015, 0.01), 40.0, 14.0), c((0.32, 0.35, -0.058), (-0.01, 0.015, 0.01), 41.0, 14.0),
     dict(CORNER, spin=(0.0, 1.9 * W), pulses=3, heat=(0.58, 0.82)), (3,), DISC),
    ("C2-builds", (3, "and", 2), c((-0.32, 0.20, 0.03), (-0.125, 0.0, 0.0), 45.0, 16.0), c((-0.31, 0.19, 0.03), (-0.125, 0.0, 0.0), 46.0, 16.0),
     dict(CORNER, spin=(0.0, 1.6 * W), squeeze=1.0, heat=(0.82, 1.0)), (3,), CALIPER),
    ("C4-fade", (3, "lose"), c((-0.18, 0.34, 0.07), (-0.10, 0.02, 0.0), 42.0, 16.0), c((-0.175, 0.33, 0.068), (-0.10, 0.02, 0.0), 43.0, 16.0),
     dict(CORNER, spin=(0.0, 2.04 * W), squeeze=1.0, heat=1.0, grip=(1.0, 0.25), overlay="grip"), (3,), GRIP),
    # 4
    ("D1-plates", 4, k((0.13, 0.05, 0.145), (-0.011, 0.014, 0.1225), 70.0), k((0.126, 0.048, 0.143), (-0.011, 0.014, 0.1225), 72.0),
     dict(CUT, disc="wedge", overlay="plates", light=SECTION_LIGHT), (4,), SECTION),
    ("D2-vanes", (4, "held"), k((0.15, 0.28, 0.20), (0.06, 0.02, 0.10), 42.0), k((0.145, 0.27, 0.195), (0.06, 0.02, 0.10), 43.0),
     dict(CUT, disc="window"), (4,), WIN),
    ("D3-channels", (4, "with"), k((0.10, 0.13, 0.19), (0.065, 0.018, 0.11), 50.0), k((0.098, 0.125, 0.185), (0.065, 0.018, 0.11), 52.0),
     dict(CUT, disc="window", air=1.0), (4,), CHANNEL),
    # 5
    ("E1-spins", 5, k((0.24, 0.36, 0.20), (0.04, 0.02, 0.06), 47.0), k((0.235, 0.35, 0.195), (0.04, 0.02, 0.06), 48.0),
     dict(CUT, disc="window", spin=(0.0, 0.6 * W), spin_up=True, air=1.0), (5,), WIN),
    ("E2-out", (5, "the"), k((0.32, 0.20, 0.24), (0.10, 0.015, 0.09), 42.0), k((0.31, 0.195, 0.235), (0.10, 0.015, 0.09), 43.0),
     dict(CUT, disc="window", spin=(0.0, 2.26 * W), air=1.0, warm=True), (5,), EDGE),
    ("E3-in", (5, "and"), k((0.12, -0.30, 0.16), (0.035, -0.02, 0.04), 42.0), k((0.118, -0.29, 0.155), (0.035, -0.02, 0.04), 43.0),
     dict(CUT, disc="window", spin=(0.0, 1.98 * W), air=1.0, warm=True, light={"cut_back": 40.0}), (5,), INLET),
    ("E4-cools", (5, "carrying"), c((0.29, 0.32, 0.083), (0.015, 0.015, 0.0), 41.0, 16.0), c((0.275, 0.305, 0.078), (0.015, 0.015, 0.0), 43.0, 16.0),
     dict(CORNER, spin=(0.0, 1.5 * W), air=1.0, warm=True, heat=(1.0, 0.5)), (5,), DISC),
    # 6
    ("F1-fast", 6, c((-0.24, 0.30, 0.12), (-0.11, 0.015, 0.0), 40.0, 16.0), c((-0.235, 0.29, 0.117), (-0.11, 0.015, 0.0), 41.0, 16.0),
     dict(CORNER, disc="curved", paint="red", spin=(0.0, 1.49 * W), squeeze=1.0, heat=(0.55, 1.0)), (6,), CALIPER),
    ("F2-curved", (6, "so"), k((0.15, 0.28, 0.20), (0.06, 0.02, 0.10), 42.0), k((0.145, 0.27, 0.195), (0.06, 0.02, 0.10), 43.0),
     dict(CUT, disc="curved"), (6,), WIN),
    ("F3-pump", (6, "like"), k((0.25, 0.34, 0.22), (0.05, 0.02, 0.06), 40.0), k((0.24, 0.33, 0.21), (0.05, 0.02, 0.06), 41.0),
     dict(CUT, disc="curved", spin=(0.0, 2.35 * W), air=1.0, warm=True), (6,), WIN),
    # 7
    ("G1-oneway", 7, b((-PAIR_X, -0.15, 0.40), (-PAIR_X, 0.02, 0.01), 40.0, 11.0), b((-PAIR_X, -0.145, 0.385), (-PAIR_X, 0.02, 0.01), 41.0, 11.0),
     dict(BENCH, spin=(0.0, 2.6 * W), arrows=True), (7,), ONE),
    ("G2-outside", (7, "and"), c((0.02, 0.78, 0.03), (0.0, 0.0, 0.0), 40.0, 11.0), c((0.02, 0.75, 0.03), (0.0, 0.0, 0.0), 41.0, 11.0),
     dict(CORNER, disc="curved", paint="red", spin=(0.0, 1.2 * W), arrow=True), (7,), ARROW),
    ("G3-opposite", (7, "your"), b((0.0, -0.30, 0.62), (0.0, 0.02, 0.01), 44.0, 11.0, roll=90.0),
     b((0.0, -0.28, 0.60), (0.0, 0.02, 0.01), 45.0, 11.0, roll=90.0),
     dict(BENCH, spin=(0.0, 2.82 * W), arrows=True), (7,), PAIR),
    ("G4-mirror", (7, "so"), b((0.0, -0.06, 0.50), (0.0, 0.02, 0.0), 34.0, roll=90.0), b((0.0, -0.055, 0.48), (0.0, 0.02, 0.0), 35.0, roll=90.0),
     dict(BENCH, spin=(0.0, 3.36 * W), arrows=True, mirror=(0.0, 1.0)), (7,), PAIR),
    # 8
    ("H1-whynot", 8, k((REAR_X + 0.16, 0.30, 0.16), (REAR_X, 0.01, 0.0), 40.0), k((REAR_X + 0.155, 0.29, 0.155), (REAR_X, 0.01, 0.0), 41.0),
     dict(CUT, disc="rear"), (8,), REAR),
    ("H2-rear", (8, "the"), k((0.16, 0.50, 0.17), (0.16, 0.01, 0.0), 42.0, roll=90.0), k((0.16, 0.49, 0.165), (0.16, 0.01, 0.0), 43.0, roll=90.0),
     dict(CUT, disc="pair", heat=0.6, heat_rear=0.3), (8,), BOTH),
    ("H3-solid", (8, "so"), k((REAR_X + 0.131, 0.04, 0.137), (REAR_X - 0.01, 0.005, 0.114), 70.0),
     k((REAR_X + 0.127, 0.038, 0.135), (REAR_X - 0.01, 0.005, 0.114), 72.0), dict(CUT, disc="rear_wedge", overlay="solid", light=SECTION_LIGHT), (8,),
     SOLID_SECTION),
]


def _audio():
    return json.loads((AUDIO_DIR / "audio-validation.json").read_text())


def _capture():
    return json.loads((AUDIO_DIR / "capture/capture.json").read_text())


def line_starts() -> list[float]:
    return [b["start"] for b in _audio()["beats"]]


def total_seconds() -> float:
    return _audio()["seconds"]


def first_word_s() -> float:
    """When the narrator's first word starts in the film (the capture's own offset into line 1)."""
    return line_starts()[0] + _capture()["beats"][0]["words"][0]["start"] - _lead(1)


def _lead(line: int) -> float:
    """How much of the capture's leading silence the build trimmed off (it keeps 0.06 s before the first word)."""
    return _capture()["beats"][line - 1]["words"][0]["start"] - 0.06


def word_at(line: int, word: str, k: int = 1) -> float:
    b = _audio()["beats"][line - 1]
    words = _capture()["beats"][line - 1]["words"]
    lead = _lead(line)
    hits = [b["start"] + w["start"] - lead for w in words if w["text"].split()[0].strip(".,!?:").lower() == word]
    return hits[k - 1]


def at(st) -> float:
    if isinstance(st, float):
        return st
    if isinstance(st, int):
        return max(0.0, line_starts()[st - 1] - 0.06)
    if len(st) == 1:
        return max(0.0, line_starts()[st[0] - 1] - 0.06)
    return word_at(*st) - 0.04


def segments() -> list[dict]:
    tt = [at(r[1]) for r in SHOTS] + [total_seconds()]
    return [{"label": label, "t0": tt[i], "t1": tt[i + 1], "cam_a": ca, "cam_b": cb, "scene": scene, "lines": lines, "part": pt,
             "reveal": label == REVEAL} for i, (label, _, ca, cb, scene, lines, pt) in enumerate(SHOTS)]


def frame_count() -> int:
    return int(round(total_seconds() * FPS))


def cards() -> list[dict]:
    return [{"text": txt, "t0": at(a), "t1": at(b)} for txt, a, b in CARDS]


def _ease(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return u * u * (3.0 - 2.0 * u)


def _ramp(val, u: float, linear=False) -> float:
    if isinstance(val, tuple):
        k = min(1.0, max(0.0, u)) if linear else _ease((u - 0.08) / 0.8)
        return val[0] + (val[1] - val[0]) * k
    return float(val)


def _pulses(n: int, u: float) -> tuple[float, float]:
    """n hard stops in the shot: (squeeze, how many stops are done, smoothly) - each stop clamps for 60 % of its slot."""
    x = min(n - 1e-9, max(0.0, u * n))
    i, f = int(x), x - int(x)
    sq = _ease(f / 0.12) * (1.0 - _ease((f - 0.6) / 0.12))
    return round(sq, 5), i + _ease((f - 0.05) / 0.55)


def spin_angle(sc: dict, u: float, t: float) -> float:
    """The disc's angle: linear through the shot, or (spin_up) starting from rest and gathering speed (angle ~ u^2)."""
    val = sc.get("spin", 0.0)
    if not isinstance(val, tuple):
        return float(val)
    if sc.get("spin_up"):
        return val[0] + (val[1] - val[0]) * u * u
    return val[0] + (val[1] - val[0]) * u


def frame_state(f: int, segs: list[dict] | None = None) -> dict:
    segs = segs or segments()
    ft = f / FPS
    seg = next((x for x in segs if x["t0"] <= ft < x["t1"]), segs[-1])
    u = min(1.0, max(0.0, (ft - seg["t0"]) / (seg["t1"] - seg["t0"])))
    sc = seg["scene"]
    a, b_ = seg["cam_a"], seg["cam_b"]
    ue = _ease(u)
    cm = {"mode": a["mode"], "loc": tuple(x + (y - x) * ue for x, y in zip(a["loc"], b_["loc"])),
          "target": tuple(x + (y - x) * ue for x, y in zip(a["target"], b_["target"])), "lens": a["lens"] + (b_["lens"] - a["lens"]) * ue,
          "fstop": a["fstop"], "roll": a["roll"] + (b_["roll"] - a["roll"]) * ue}
    sm = lambda key, d: round(_ramp(sc.get(key, d), u), 5)
    squeeze, heat = sm("squeeze", 0.0), sm("heat", 0.0)
    if sc.get("pulses"):
        squeeze, done = _pulses(sc["pulses"], u)
        h = sc["heat"]
        heat = round(h[0] + (h[1] - h[0]) * done / sc["pulses"], 5)
    return {"frame": f, "film_t": ft, "segment": seg["label"], "set": sc["set"], "disc": sc.get("disc"), "caliper": sc.get("caliper"),
            "paint": sc.get("paint"), "cam": cm, "u": round(u, 5), "t": round(ft - seg["t0"], 5), "reveal": seg["reveal"],
            "overlay": sc.get("overlay"), "part": seg["part"],
            "card": next((k_["text"] for k_ in cards() if k_["t0"] <= ft < k_["t1"]), None),
            "spin": round(spin_angle(sc, u, ft - seg["t0"]), 5), "squeeze": squeeze, "heat": heat, "heat_rear": sm("heat_rear", 0.0),
            "lid": sm("lid", 0.0), "lid_on": "lid" in sc, "mirror": sm("mirror", 0.0), "grip": sm("grip", 1.0), "air": float(sc.get("air", 0.0)),
            "warm": bool(sc.get("warm", False)), "arrow": bool(sc.get("arrow", False)), "arrows": bool(sc.get("arrows", False)),
            "light": dict(sc.get("light", {}))}


def pace(segs: list[dict]) -> dict:
    from benchmarks.hook_gate import opening_rule
    a = _audio()
    words = sum(len(b["narration_en"].split()) for b in a["beats"])
    secs = total_seconds()
    wpm = 60 * words / secs
    cuts = 60 * len(segs) / secs
    problems = opening_rule(segs, line_starts()[1])
    if cuts < 18:
        problems.append(f"{cuts:.0f} cuts a minute (rule: at least 18)")
    if not 150 <= wpm <= 200:
        problems.append(f"narration at {wpm:.0f} words a minute (rule: 150-200)")
    if secs > 60.0:
        problems.append(f"narration {secs:.2f} s long (this format: at most 60 s)")
    short = [x["label"] for x in segs if x["t1"] - x["t0"] < 0.9]
    if short:
        problems.append(f"shots under 0.9 s: {short}")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "cuts_per_min": round(cuts, 1), "wpm": round(wpm),
            "seconds": secs}


def scene_alignment(segs: list[dict]) -> dict:
    problems, rows = [], []
    for k_, st in enumerate(line_starts(), 1):
        seg = next((x for x in segs if x["t0"] <= st + 0.05 < x["t1"]), None)
        rows.append({"line": k_, "cue_s": round(st, 2), "segment": seg["label"] if seg else None})
        if seg is None or k_ not in seg["lines"]:
            problems.append(f"line {k_} at {st:.2f}s shows {seg['label'] if seg else 'nothing'}")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "lines": rows}


if __name__ == "__main__":
    sg = segments()
    print(json.dumps({"frames": frame_count(), "first_word_s": round(first_word_s(), 3), "pace": pace(sg), "alignment": scene_alignment(sg),
                      "cards": [(k_["text"], round(k_["t0"], 2), round(k_["t1"], 2)) for k_ in cards()],
                      "shots": [(x["label"], round(x["t0"], 2), round(x["t1"] - x["t0"], 2)) for x in sg]}, indent=None))
