"""EP.60 timeline: why a fuel hose snaps in two on purpose (the breakaway coupling). 30-36 s, one idea, the problem on screen from
frame 1 (a car driving off with the nozzle still in), a card from frame 0 and the voice at once, and a last shot that runs into the
first frame (the loop).

Cut the way a person edits a Short (owner, 2026-12-10: "make it look like a person edited it"): a speed ramp into slow motion as the
hose comes taut, a flash cut to an instant replay of the snap, a punch-in on "purpose", a rewind to the moment before the snap and a
freeze frame with a hand-drawn circle, a camera that shakes at each snap and drifts like a hand-held one, a zoom transition into the
cut-open coupling and whip pans between the beats, a grey what-if grade for "without it", and word-by-word captions (assembly).

Lines and shots:
1. Drive off with the nozzle still in, | and this hose snaps in two. | On purpose.
   A1 (held) behind the car, the hose from the pump to the car: the car pulls away, the hose comes taut (the ramp into slow motion),
   it snaps; a red arrow on the coupling ("WATCH THE HOSE").  A2 the replay, close and slower: the halves part.  A3 the upper half
   hanging at the pump, its valve shut: the punch-in on "purpose" ("ON PURPOSE").
2. That joint is a breakaway: | two halves that hold through normal tugs, | but let go under a hard pull.
   B1 the rewind back to the taut hose a moment before the snap; it freezes, pushes in, and a circle goes round the joint
   ("BREAKAWAY").  B2 a hand off-frame tugs twice: it holds (yellow arrows, "HOLDS").  B3 a hard pull: it lets go ("HARD PULL"),
   zooming into...
3. Each half hides a spring-loaded valve. | The moment they part, both snap shut, | so the fuel stays in the hose.
   C1 the coupling cut open, fuel flowing through both halves.  C2 the upper valve: poppet and spring ("SPRING VALVE").  C3 they
   part and both valves snap shut (the reveal, "SNAP SHUT").  C4 apart: the fuel stops at each valve ("NO SPILL").
4. Why build in a weak spot? | Without it, the car could rip the whole pump off its base, | right on top of the fuel lines.
   D1 the coupling at rest, circled ("WEAK SPOT?").  D2a-b what if (grey): a hose with no breakaway; the car drags the pump over
   ("WITHOUT IT").  D3 the tipped pump's base over the fuel lines, traced ("FUEL LINES").
5. So the hose gives way, | the pump stays standing, | and the halves can click back together | for the next driver who forgets.
   E1 the snap again from above.  E2 the pump upright, the upper half swinging ("STAYS STANDING").  E3 the halves pushed back
   together: click ("CLICK").  E4 the nozzle in the next car; the camera pulls back into the first frame.

The sim times (fuel_sim) and the section's gap are mapped from film time through knots (monotone cubic: speed ramps, a rewind, a
freeze), so the motion never jumps. Cameras are world-axed (the section studio's at SEC); a few follow a half of the coupling (its
sim position, smoothed over five frames). The hand-held drift is periodic over the film, so the loop has no seam."""
from __future__ import annotations

import functools
import json
import math
from pathlib import Path

import numpy as np

FPS = 24
ROOT = Path(__file__).resolve().parents[2]
AUDIO_DIR = ROOT / "examples/episodes/ep60-audio"
SEC = (40.0, 0.0, 1.2)                 # fuel_set.SEC, the section studio's joint (the renderer checks they agree)
# the sim's moments (fuel_sim.events() and its constants; a test checks them)
MAIN_TAUT, MAIN_SEP, TUG_SEP, WHATIF_TILT, CLICK_AT = 1.24375, 1.51806, 1.38889, 1.61528, 0.85
UPPER_L, LOWER_L = 0.080, 0.085        # fuel_geom
POPPET_STROKE = 0.006
SHUT_GAP = 2 * POPPET_STROKE           # the halves this far apart: both valves on their seats
FREEZE_ZOOM = (5.42, 5.82)             # B1: the frozen frame holds wide, then zooms in on the circled joint

CARDS = [("WATCH THE HOSE", 0.0, (1, "and")), ("ON PURPOSE", (1, "on"), (2,)), ("BREAKAWAY", (2, "breakaway"), (2, "two")),
         ("HOLDS", (2, "hold"), (2, "but")), ("HARD PULL", (2, "hard"), (3,)), ("SPRING VALVE", (3, "spring-loaded"), (3, "the")),
         ("SNAP SHUT", (3, "snap"), (3, "so")), ("NO SPILL", (3, "fuel"), (4,)), ("WEAK SPOT?", (4,), (4, "without")),
         ("WITHOUT IT", (4, "without"), (4, "rip")), ("FUEL LINES", (4, "fuel"), (5,)), ("STAYS STANDING", (5, "pump"), (5, "and")),
         ("CLICK", (5, "click"), (5, "for"))]
REVEAL = "C3-part"


def W(line: int, word: str, k: int = 1, off: float = 0.0) -> tuple:
    """A moment tied to a spoken word: its start in the film (+ off seconds)."""
    return ("w", line, word, k, off)


def cam(loc, target, lens, roll=0.0, fstop=0.0) -> dict:
    return {"loc": tuple(float(v) for v in loc), "target": tuple(float(v) for v in target), "lens": float(lens), "roll": float(roll),
            "fstop": float(fstop)}


def S(dx, dy, dz) -> tuple:
    """A point in the section studio, from its joint."""
    return (SEC[0] + dx, SEC[1] + dy, SEC[2] + dz)


BREAKAWAY = {"name": "breakaway", "groups": ["upper", "lower"]}
UPPER = {"name": "upper half", "groups": ["upper"]}
VALVES = {"name": "valves", "groups": ["sec_valves"]}
VALVE_U = {"name": "valve", "groups": ["sec_valve_u"]}
PIPES = {"name": "fuel lines", "groups": ["pipes"]}

O4 = cam((1.32, -3.6, 1.2), (1.2, -0.5, 1.15), 33.0)                 # the opening: behind the car's right, eye level
NOZZLE_CU = cam((1.55, -2.35, 1.0), (0.9, -1.55, 0.76), 50.0)        # the nozzle in the car
RISERS = [[(2.0 + dx, y, 0.152), (2.0 + dx, y, 0.461)] for dx, y in ((-0.06, -1.95), (0.06, -1.62))]   # fuel_set.station
VALVE_U_OUTLINE = [S(-0.0125, 0.0, 0.0065), S(0.0125, 0.0, 0.0065), S(0.0125, 0.0, 0.0495), S(-0.0125, 0.0, 0.0495),
                   S(-0.0125, 0.0, 0.0065)]
DRIFT = 0.22                          # degrees: the hand-held camera's slow wander in the station
SEC_DRIFT = 0.08

# Each shot: label, cue (the cut), lines, set, kind (the sim) with its time knots [(when, sim_t)] or the section's gap knots
# [(when, sep)], camera keys [(when, cam[, ease])], what it follows, its effects, the cut out of it, the part it closes in on.
SHOTS = [
    # 1
    dict(label="A1-driveoff", cue=0.0, lines=(1,), set="station", kind="main",
         sim=[("start", 0.55), (0.45, 1.0), (0.75, 1.17), (2.30, MAIN_SEP), ("end", 1.575)],
         cam=[("start", O4), (2.30, cam((1.33, -3.47, 1.2), (1.21, -0.5, 1.16), 35.5))],
         fx=[("arrow", 0.12, W(1, "and"), "joint"), ("shake", 2.30, 1.1)], out="flash", part=None),
    dict(label="A2-replay", cue=(1, "snaps"), lines=(1,), set="station", kind="main",
         sim=[("start", 1.488), (2.72, MAIN_SEP), (3.05, 1.548), ("end", 1.68)],
         cam=[("start", cam((1.0, -1.36, 1.58), (1.61, -1.28, 1.615), 110.0)), ("end", cam((1.02, -1.355, 1.585), (1.61, -1.28, 1.61), 118.0))],
         track=("upper", 0.7), drift=0.12, fx=[], part=None),        # the lower half leaves the frame: no part box
    dict(label="A3-purpose", cue=(1, "on"), lines=(1,), set="station", kind="main",
         sim=[("start", 2.25), ("end", 2.70)],
         cam=[("start", cam((0.98, -1.62, 1.52), (1.70, -1.47, 1.66), 55.0)), (W(1, "purpose", 1, -0.06), cam((0.99, -1.62, 1.525), (1.70, -1.47, 1.66), 57.0)),
              (W(1, "purpose", 1, 0.07), cam((1.30, -1.58, 1.56), (1.70, -1.47, 1.66), 100.0), "out")],
         track=("upper", 0.9), fx=[("shake", W(1, "purpose", 1, 0.03), 0.45)], part=UPPER),
    # 2
    dict(label="B1-rewind", cue=(2,), lines=(2,), set="station", kind="main",
         sim=[("start", 2.70), (5.30, 1.50), ("end", 1.50)],
         cam=[("start", cam((1.26, -1.59, 1.56), (1.70, -1.47, 1.66), 90.0)), (5.30, cam((0.85, -2.0, 1.75), (1.60, -1.31, 1.635), 45.0), "out"),
              (FREEZE_ZOOM[0], cam((0.852, -1.998, 1.75), (1.60, -1.31, 1.635), 46.0)),
              (FREEZE_ZOOM[1], cam((1.10, -1.80, 1.71), (1.625, -1.318, 1.645), 85.0)),       # the freeze's snap zoom onto the joint
              ("end", cam((1.15, -1.75, 1.70), (1.625, -1.318, 1.645), 100.0))],
         fx=[("rewind", "start", 5.30), ("freeze", 5.30, "end"), ("circle", W(2, "joint", 1, 0.02), "end", "joint")], part=BREAKAWAY),
    dict(label="B2-tugs", cue=(2, "two"), lines=(2,), set="station", kind="tug",
         sim=[("start", 0.0), ("end", 1.25)],
         cam=[("start", cam((1.15, -0.85, 1.72), (1.59, -1.32, 1.625), 85.0)), ("end", cam((1.16, -0.87, 1.715), (1.59, -1.32, 1.625), 90.0))],
         track=("joint", 0.6, (0.0, 0.0, 0.07)), fx=[("tug",)], part=BREAKAWAY),
    dict(label="B3-pull", cue=(2, "but"), lines=(2,), set="station", kind="tug",
         sim=[("start", 1.25), (W(2, "hard"), 1.30), (W(2, "pull"), TUG_SEP), ("end", 1.52)],
         cam=[("start", cam((1.02, -1.62, 1.55), (1.64, -1.38, 1.62), 100.0)), ("end", cam((1.04, -1.61, 1.555), (1.65, -1.40, 1.625), 108.0))],
         track=("upper", 0.5), fx=[("pull", W(2, "hard")), ("shake", W(2, "pull"), 0.9), ("flash", W(2, "pull"), 0.35)], out="zoom", part=None),
    # 3
    dict(label="C1-inside", cue=(3,), lines=(3,), set="sec", flow=True, sep=[("start", 0.0), ("end", 0.0)],
         cam=[("start", cam(S(-0.075, -0.13, 0.045), S(0.0, 0.0, 0.0), 52.0)), ("end", cam(S(-0.07, -0.122, 0.042), S(0.0, 0.0, 0.002), 56.0))],
         drift=SEC_DRIFT, fx=[], part=VALVES),
    dict(label="C2-valve", cue=(3, "valve"), lines=(3,), set="sec", flow=True, sep=[("start", 0.0), ("end", 0.0)],
         cam=[("start", cam(S(-0.05, -0.085, 0.06), S(0.0, 0.0, 0.028), 66.0)), ("end", cam(S(-0.047, -0.08, 0.058), S(0.0, 0.0, 0.028), 70.0))],
         drift=SEC_DRIFT, fx=[("trace", "start", "end", "valve_u")], part=VALVE_U),
    dict(label="C3-part", cue=(3, "part"), lines=(3,), set="sec", flow=True,
         sep=[("start", 0.0), (14.45, 0.003), (W(3, "snap"), SHUT_GAP + 0.0005), ("end", 0.045)],
         cam=[("start", cam(S(-0.06, -0.105, 0.02), S(0.0, 0.0, 0.0), 55.0)), ("end", cam(S(-0.068, -0.118, 0.022), S(0.0, 0.0, 0.0), 55.0))],
         drift=SEC_DRIFT, fx=[("flash", W(3, "snap"), 0.45), ("shake", W(3, "snap"), 0.5)], part=VALVES),
    dict(label="C4-stays", cue=(3, "so"), lines=(3,), set="sec", flow=False, sep=[("start", 0.045), ("end", 0.06)],
         cam=[("start", cam(S(-0.085, -0.15, 0.03), S(0.0, 0.0, 0.0), 50.0)), ("end", cam(S(-0.095, -0.165, 0.032), S(0.0, 0.0, 0.0), 50.0))],
         drift=SEC_DRIFT, fx=[], out="whip", part=VALVES),
    # 4
    dict(label="D1-weak", cue=(4,), lines=(4,), set="station", kind="main", sim=[("start", -1.0), ("end", -0.62)],
         cam=[("start", cam((1.2, -1.15, 1.25), (1.66, -1.40, 1.66), 68.0)), ("end", cam((1.24, -1.17, 1.28), (1.66, -1.40, 1.655), 82.0))],
         fx=[("circle", W(4, "weak", 1, -0.12), "end", "joint")], part=BREAKAWAY),
    dict(label="D2a-without", cue=(4, "without"), lines=(4,), set="station", kind="whatif", sim=[("start", 0.30), ("end", 1.58)],
         cam=[("start", cam((-1.2, -5.0, 1.8), (1.6, -1.0, 1.3), 30.0)), ("end", cam((-1.1, -4.8, 1.78), (1.6, -1.0, 1.3), 32.0))],
         fx=[("grade", "whatif")], part=None),
    dict(label="D2b-rip", cue=(4, "rip"), lines=(4,), set="station", kind="whatif", sim=[("start", 1.58), ("end", 2.35)],
         cam=[("start", cam((-0.3, -0.2, 1.4), (1.9, -1.6, 1.15), 28.0)), ("end", cam((-0.28, -0.26, 1.38), (1.9, -1.6, 1.12), 29.0))],
         fx=[("grade", "whatif"), ("shake", 20.66, 0.8), ("shake", 21.99, 0.6)], part=None),
    dict(label="D3-lines", cue=(4, "right"), lines=(4,), set="station", kind="whatif", sim=[("start", 2.6), ("end", 3.2)],
         cam=[("start", cam((2.68, -2.48, 0.56), (2.0, -1.80, 0.32), 38.0)), ("end", cam((2.62, -2.42, 0.54), (2.0, -1.80, 0.32), 42.0))],
         fx=[("grade", "whatif"), ("trace", W(4, "fuel", 1, -0.15), "end", "pipes")], out="whip", part=PIPES),
    # 5
    dict(label="E1-gives", cue=(5,), lines=(5,), set="station", kind="main",
         sim=[("start", 1.38), (W(5, "gives"), MAIN_SEP), ("end", 1.80)],
         cam=[("start", cam((0.95, -1.55, 2.30), (1.62, -1.33, 1.60), 60.0)), ("end", cam((0.96, -1.53, 2.29), (1.62, -1.33, 1.59), 62.0))],
         fx=[("flash", W(5, "gives"), 0.5), ("shake", W(5, "gives"), 1.0)], part=None),     # high, from the nozzle side: the hose pulls the coupling apart
    dict(label="E2-standing", cue=(5, "the", 2), lines=(5,), set="station", kind="main", sim=[("start", 2.0), ("end", 3.4)],
         cam=[("start", cam((1.05, 0.15, 0.55), (1.95, -1.65, 1.35), 26.0)), ("end", cam((1.08, 0.05, 0.56), (1.95, -1.65, 1.38), 28.0))],
         fx=[], part=None),
    dict(label="E3-click", cue=(5, "and"), lines=(5,), set="station", kind="click", car=False,
         sim=[("start", 0.20), (W(5, "click"), CLICK_AT), ("end", 1.85)],
         cam=[("start", cam((1.12, -1.75, 1.52), (1.675, -1.40, 1.61), 92.0)), ("end", cam((1.13, -1.74, 1.525), (1.675, -1.40, 1.615), 98.0))],
         fx=[("ring", W(5, "click"), "joint"), ("shake", W(5, "click"), 0.35)], part=BREAKAWAY),
    dict(label="E4-loop", cue=(5, "for"), lines=(5,), set="station", kind="main", loop=True,
         sim=[("start", -1.0), (31.49, 0.0)],          # + the knot at the last frame that runs into frame 0 (loop_knot)
         cam=[("start", NOZZLE_CU), (31.55, O4, "out")], fx=[], part=None),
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
    from benchmarks.fuel_breakaway.build_audio import tighten_words
    tw, _, _ = tighten_words(line, _capture()["beats"][line - 1]["words"])
    lead = tw[0]["start"] - 0.06
    s = line_starts()[line - 1]
    return tuple({"text": w["text"], "start": round(s + w["start"] - lead, 6), "end": round(s + w["end"] - lead, 6)} for w in tw)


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


def _knots(seg, key="sim") -> tuple[list[float], list[float]]:
    sh = seg["shot"]
    pts = [(_t(w, seg["t0"], seg["t1"]), v) for w, v in sh[key]]
    if key == "sim" and sh.get("loop"):
        pts.append(loop_knot())
    xs, ys = zip(*pts)
    if any(b <= a for a, b in zip(xs, xs[1:])):
        raise ValueError(f"{seg['label']}: {key} knots out of order {xs}")
    return list(xs), list(ys)


def loop_knot() -> tuple[float, float]:
    """The last frame's sim time: the opening's, one frame before frame 0 (its map run backwards), so the film loops."""
    a1 = segments()[0]
    xs, ys = _knots(a1)
    t_last = (frame_count() - 1) / FPS
    return t_last, _pchip(xs, ys, -1.0 / FPS, extrapolate=True)


def sim_time(seg, t: float) -> float:
    xs, ys = _knots(seg, "sim" if seg["shot"]["set"] == "station" else "sep")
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


@functools.lru_cache(maxsize=None)
def _node(kind: str, which: str, sim_t: float) -> tuple:
    """A point of the coupling in the sim (the upper half's middle, the joint or the lower half's middle)."""
    from benchmarks.fuel_breakaway import fuel_sim as sim
    r = sim.run(kind)
    P = sim.state(kind, sim_t)["P"]
    c0, c1u, c1l, c2 = (P[i] for i in r["c"])
    p = {"upper": 0.5 * (c0 + c1u), "joint": 0.5 * (c1u + c1l), "lower": 0.5 * (c1l + c2)}[which]
    return tuple(float(v) for v in p)


def _camera(seg, f: int) -> dict:
    t = f / FPS
    sh = seg["shot"]
    c = _cam_keys(seg, t)
    if sh.get("track"):
        which, k = sh["track"][:2]
        off = np.array(sh["track"][2]) if len(sh["track"]) > 2 else np.zeros(3)
        acc, wsum = np.zeros(3), 0.0
        for j, w in zip(range(-2, 3), (1, 2, 3, 2, 1)):
            tj = min(seg["t1"] - 1e-6, max(seg["t0"], (f + j) / FPS))
            acc += w * np.array(_node(sh["kind"], which, round(sim_time(seg, tj), 6)))
            wsum += w
        p = acc / wsum + off
        c = dict(c, target=tuple(float(a + (b - a) * k) for a, b in zip(c["target"], p)))
    amp = sh.get("drift", DRIFT if sh["set"] == "station" else SEC_DRIFT)
    yaw, pitch, roll = _drift(t, amp)
    for e in sh.get("fx", []):
        if e[0] == "shake":
            y2, p2, r2 = _shake(t, _t(e[1], seg["t0"], seg["t1"]), e[2])
            yaw, pitch, roll = yaw + y2, pitch + p2, roll + r2
    return _turn(c, yaw, pitch, roll)


# ---------------------------------------------------------------- one frame

TRANS_FRAMES = 3                       # a zoom or whip cut spans the outgoing shot's last frames and the incoming's first ones


def _fx(segs, i: int, f: int) -> dict:
    """The editing effects on frame f: the white flashes, the rewind, the freeze, the grade, the cut's transition and what is drawn."""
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
        elif k == "grade":
            fx["grade"] = e[1]
            fx["grade_k"] = 1.0
        elif k in ("arrow", "circle", "trace"):
            a, b = _t(e[1], seg["t0"], seg["t1"]), _t(e[2], seg["t0"], seg["t1"])
            if a <= t < b + 1e-9:
                fx["draw"].append({"kind": k, "on": e[3], "progress": round(_ease((t - a) / 0.32, "out"), 5),
                                   "fade": round(1.0 - _ease((t - (b - 0.12)) / 0.12), 5) if k == "arrow" else 1.0})
        elif k == "ring":
            a = _t(e[1], seg["t0"], seg["t1"])
            if a <= t < a + 0.5:
                fx["draw"].append({"kind": "ring", "on": e[2], "progress": round((t - a) / 0.5, 5)})
        elif k == "tug":
            from benchmarks.fuel_breakaway import fuel_sim as sim
            amt = float(np.linalg.norm(sim.hand(sim_time(seg, t)))) / sim.TUG_LEN
            fx["draw"].append({"kind": "tug", "on": "lower", "progress": round(min(1.0, amt), 5)})
        elif k == "pull":
            a = _t(e[1], seg["t0"], seg["t1"])
            if t >= a:
                fx["draw"].append({"kind": "pull", "on": "lower", "progress": round(_ease((t - a) / 0.3, "out"), 5)})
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
    """World points the drawn layer needs (the renderer adds the coupling's own: joint, halves, ends)."""
    want = {d[3] if d[0] in ("arrow", "circle", "trace") else None for d in seg["shot"].get("fx", [])}
    out = {}
    if "pipes" in want:
        out["pipes"] = RISERS
    if "valve_u" in want:
        out["valve_u"] = [VALVE_U_OUTLINE]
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
    if sh["set"] == "station":
        st.update(kind=sh["kind"], sim_t=round(sim_time(seg, ft), 6), car=sh.get("car", sh["kind"] in ("main", "whatif")))
    else:
        st.update(sep=round(max(0.0, sim_time(seg, ft)), 7), flow=bool(sh.get("flow", True)), fuel=True)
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


def loop_seam() -> dict:
    """The last frame is the frame before frame 0: the same camera (the drift is periodic) and the opening's sim one frame earlier,
    moving at the same speed."""
    n = frame_count()
    a, z = frame_state(0), frame_state(n - 1)
    zz = frame_state(n - 2)
    a1 = segments()[0]
    xs, ys = _knots(a1)
    before = _pchip(xs, ys, -1.0 / FPS, extrapolate=True)
    cam0 = _camera(dict(a1), -1)                      # the opening's camera one frame before frame 0
    problems = []
    if z["segment"] != SHOTS[-1]["label"] or z["kind"] != a["kind"]:
        problems.append("the last shot is not the opening's scene")
    if abs(z["sim_t"] - before) > 1e-4:
        problems.append(f"the last frame's sim time {z['sim_t']:.4f} is not the one before frame 0 ({before:.4f})")
    v_end, v_0 = (z["sim_t"] - zz["sim_t"]) * FPS, (frame_state(1)["sim_t"] - a["sim_t"]) * FPS
    if abs(v_end - v_0) > 0.15:
        problems.append(f"the sim runs at {v_end:.2f}x into the seam and {v_0:.2f}x out of it")
    d = max(max(abs(p - q) for p, q in zip(z["cam"]["loc"], cam0["loc"])), max(abs(p - q) for p, q in zip(z["cam"]["target"], cam0["target"])),
            abs(z["cam"]["lens"] - cam0["lens"]) / 100)
    if d > 2e-3:
        problems.append(f"the last frame's camera is {d:.4f} off the opening's")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "sim_end": round(z["sim_t"], 4), "sim_before_0": round(before, 4),
            "speed_in": round(v_end, 3), "speed_out": round(v_0, 3)}


if __name__ == "__main__":
    sg = segments()
    print(json.dumps({"frames": frame_count(), "first_word_s": round(first_word_s(), 3), "pace": pace(sg), "alignment": scene_alignment(sg),
                      "loop": loop_seam(), "cards": [(k_["text"], round(k_["t0"], 2), round(k_["t1"], 2)) for k_ in cards()],
                      "shots": [(x["label"], round(x["t0"], 3), round(x["t1"] - x["t0"], 2)) for x in sg]}, indent=None))
