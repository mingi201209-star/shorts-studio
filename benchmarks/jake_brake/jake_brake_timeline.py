"""EP.81. Cuts keyed to the narration's words (Andrew's measured ones once the capture is in the repo, the plan's estimate until then), the
cards, the cameras, and what every part does at every film second: closed forms of time, no simulation, no random numbers."""

from __future__ import annotations

import functools
import json
import math
import re
from pathlib import Path

import numpy as np

from . import jake_brake_geom as G
from . import jake_brake_motion as W
from . import jake_brake_sim as sim
from .build_audio import REST, TWIST, onset_words, spoken_text, tighten_words, twist_problems

FPS = 24
AUDIO_DIR = Path(__file__).resolve().parents[2] / "examples/episodes/ep81-audio"
LOOP = "I4-loop"
REVEAL = "I2-name"  # the shot in which the name is said, and the sting lands
TRANS_FRAMES = 3
GAP_S, LEAD_S, TAIL_S = 0.22, 0.06, 1.15  # build_audio's own
CHAR_S, STOP_S, REST_S = 0.0560, 0.04, 0.39  # Andrew, fitted to EP.73's nine recorded lines: seconds a letter, a tightened pause, the rest between lines


def estimated() -> bool:
    """Whether the film still runs on the plan's estimated words (no recording built yet)."""
    return not (AUDIO_DIR / "audio-validation.json").exists()


def measured() -> bool:
    """Whether every cut stands on a word of the recording itself."""
    return not estimated()


@functools.lru_cache(maxsize=None)
def _plan() -> tuple:
    """(beats, words of each line) worked out from plan.json's text alone."""
    beats, spoken, t = [], [], 0.0
    lines = [spoken_text(b["narration_en"]) for b in json.loads((AUDIO_DIR / "plan.json").read_text())["variants"][0]["beats"]]
    for k, text in enumerate(lines, 1):
        c, row, ws = t + LEAD_S, [], text.split()
        for i, w in enumerate(ws):
            d = CHAR_S * (len(w) + 1)
            row.append({"text": w, "start": round(c, 6), "end": round(c + d, 6)})
            c += d + (STOP_S if w[-1] in ".,!?…" and i + 1 < len(ws) else 0.0)
        beats.append({"narration_en": text, "start": round(t, 4), "end": round(c, 4)})
        spoken.append(tuple(row))
        t = c + REST_S + REST.get(k, 0.0)
    return beats, spoken


@functools.lru_cache(maxsize=None)
def _audio() -> dict:
    if measured():
        return json.loads((AUDIO_DIR / "audio-validation.json").read_text())
    beats, _ = _plan()
    return {"beats": beats, "seconds": round(beats[-1]["end"] + TAIL_S, 3), "estimated": True}


@functools.lru_cache(maxsize=None)
def _capture() -> dict:
    return json.loads((AUDIO_DIR / "capture/capture.json").read_text())


def lines() -> list[str]:
    return [b["narration_en"] for b in _audio()["beats"]]


def line_starts() -> list[float]:
    return [bt["start"] for bt in _audio()["beats"]]


def total_seconds() -> float:
    return _audio()["seconds"]


def _split(words: list, s: float, lead: float) -> tuple:
    out = []
    for w in words:
        parts = w["text"].split()
        a, e = s + w["start"] - lead, s + w["end"] - lead
        n = sum(len(q) + 1 for q in parts)
        cc = 0
        for q in parts:
            out.append({"text": q, "start": round(a + (e - a) * cc / n, 6), "end": round(a + (e - a) * (cc + len(q) + 1) / n, 6)})
            cc += len(q) + 1
    return tuple(out)


@functools.lru_cache(maxsize=None)
def words(line: int) -> tuple:
    if estimated():
        return _plan()[1][line - 1]
    s = line_starts()[line - 1]
    tw, _, _ = tighten_words(line, _capture()["beats"][line - 1]["words"])
    onsets = _audio().get("first_word_onsets")
    tw = onset_words(tw, onsets[line - 1] if onsets else None)
    return _split(tw, s, tw[0]["start"] - LEAD_S)


def first_word_s() -> float:
    return words(1)[0]["start"]


def _norm(t: str) -> str:
    return t.split()[0].lower().replace("’", "'").replace("‘", "'").strip(".,!?:;'\"“”…")


@functools.lru_cache(maxsize=None)
def _hit(line, word, k, key):
    """The k-th time a line says a word: the whole word, or a piece of one as say_show counts them ("release" in "compression-release")."""
    hits = [w[key] for w in words(line) if _norm(w["text"]) == word] or [w[key] for w in words(line) if word in re.findall(r"[\w']+", _norm(w["text"]))]
    if len(hits) < k:
        raise ValueError(f"line {line} has no word {word!r} #{k}")
    return hits[k - 1]


def word_at(line: int, word: str, k: int = 1) -> float:
    return _hit(line, word, k, "start")


def word_end(line: int, word: str, k: int = 1) -> float:
    return _hit(line, word, k, "end")


def at(st) -> float:
    if isinstance(st, float):
        return st
    if isinstance(st, int):
        return max(0.0, line_starts()[st - 1] - 0.06)
    if st[1:2] == ("end",):  # (just after a word is over: (line, "end", word))
        return word_end(st[0], st[2]) + 0.04
    if len(st) == 1:
        return max(0.0, line_starts()[st[0] - 1] - 0.06)
    return word_at(*st[:3]) + (st[3] if len(st) > 3 else -0.04)  # (line, word, occurrence, seconds from the word)


@functools.lru_cache(maxsize=None)
def frame_count() -> int:
    return int(round(total_seconds() * FPS))


def film_seconds() -> float:
    return frame_count() / FPS


@functools.lru_cache(maxsize=None)
def _cards() -> tuple:
    return tuple({"text": txt, "t0": at(a), "t1": min(at(e), film_seconds()), "sub": sub} for txt, a, e, sub in CARDS)


def cards() -> list[dict]:
    return [dict(c) for c in _cards()]


@functools.lru_cache(maxsize=None)
def segments() -> tuple:
    tt = [at(s["cue"]) for s in SHOTS] + [total_seconds()]
    return tuple({"label": s["label"], "t0": tt[i], "t1": tt[i + 1], "lines": s["lines"], "part": s.get("part"), "shot": s, "index": i,
                  "reveal": s["label"] == REVEAL} for i, s in enumerate(SHOTS))


ease = sim.ease


def _fx(segs, i: int, f: int) -> dict:
    """The edit's own marks of a frame (this film has straight cuts only)."""
    return {"flash": 0.0, "trans": None, "draw": []}


# ---------------------------------------------------------------- the crank's clocks

CYCLES = 24  # four-stroke cycles the film's own crank clock runs through: a whole number, so that the last frame leads into the first
SLOW = 180.0 / 86.0  # degrees a frame in the first and the last shot: 2.09


def crank(f) -> float:
    """The film's crank clock at frame f (degrees, 0 .. 720): 0 at frame 0, one step short of it again at the last."""
    return (720.0 * CYCLES * f / frame_count()) % 720.0


def clock_of(label, t) -> float:
    """Frames since frame 0; the last shot counts down to it: its engine and its wheels meet the first shot's."""
    f = t * FPS
    return f - frame_count() if label == LOOP else f


def slow_crank(clock) -> float:
    return (SLOW * clock) % 720.0


def through(t, *points) -> float:
    """A smooth way through (second, value) points that never overshoots them (a monotone cubic), held still before the first and after the last."""
    X, Y = (np.array(v, float) for v in zip(*points))
    if t <= X[0] or t >= X[-1]:
        return float(Y[0] if t <= X[0] else Y[-1])
    h, d = np.diff(X), np.diff(Y) / np.diff(X)
    m = np.zeros(len(X))
    for i in range(1, len(X) - 1):
        if d[i - 1] * d[i] > 0:
            a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (a + b) / (a / d[i - 1] + b / d[i])
    m[0], m[-1] = d[0], d[-1]
    i = int(np.searchsorted(X, t, "right")) - 1
    s = (t - X[i]) / h[i]
    return float(Y[i] * (1 + 2 * s) * (1 - s) ** 2 + h[i] * m[i] * s * (1 - s) ** 2 + Y[i + 1] * s * s * (3 - 2 * s) + h[i] * m[i + 1] * s * s * (s - 1))


# ---------------------------------------------------------------- cameras


def look(station, aim, az, el, width, lift=0.0, roll=0.0, away=2.6):
    """A camera on a point of a set (its own millimetres): az degrees round from straight in front of the section (positive: toward the exhaust's
    side), el degrees up, its picture `width` mm across at the aim, standing `away` widths off; the aim sits lift of the picture's height above
    its middle (the captions take the lower part)."""
    a, e = math.radians(az), math.radians(el)
    d = np.array([math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)])
    up = np.array([0, 0, 1.0]) - d * d[2]
    k = sim.unit(station)
    at_ = sim.world(station, aim) - up / np.linalg.norm(up) * lift * width * k * 16 / 9
    loc = at_ + away * width * k * d
    return dict(loc=tuple(round(float(v), 6) for v in loc), target=tuple(round(float(v), 6) for v in at_), lens=round(36 * away, 4), fstop=0.0, roll=roll)


def shot(label, cue, set_, cam, card="", part=None, push=0.05, close=True, card_at=None, card_to=None, subject=None, sub=None, roll=0.0):
    return dict(label=label, cue=cue, set=set_, lines=[1 if cue == 0.0 else cue[0]], cam=dict(cam, roll=roll), card=card, card_at=card_at or cue, card_to=card_to, subject=subject, sub=sub,
                part=dict(name=part, groups=[part]) if part else None, out=None, circle=None, push=push, close=close)


OPEN_AIM, OPEN_AZ, OPEN_EL, OPEN_W, OPEN_LIFT, OPEN_ROLL = (0.0, 0.0, 0.0), 0.0, 0.0, 1.0, 0.0, 4.0
OPEN_PUSH = 0.03


def opening(tau, before, after):
    """The first shot's camera tau seconds after frame 0, and the last shot's (tau below 0): one slow push that stands still for the two frames
    round the seam, so that the loop is no cut."""
    g = (max(0.0, abs(tau) - 0.09) / ((after if tau > 0 else before) - 0.09)) ** 1.35
    cam = dict(sim.road_camera(), roll=OPEN_ROLL)
    cam["lens"] = round(cam["lens"] * (1 + (OPEN_PUSH if tau > 0 else -OPEN_PUSH) * g), 5)
    d = sim.road_follow(tau * FPS)  # (it drives along behind the truck, more slowly than the truck does)
    for k in ("loc", "target"):
        cam[k] = tuple(round(float(v), 6) for v in np.add(cam[k], d))
    return cam


HOOK_CARD, HOOK_SUB = "600 BRAKING HP", "CUMMINS X15 · 2,100 RPM"
OPEN = dict(sim.road_camera(), roll=OPEN_ROLL)
SHOTS = [
    shot("A1-hook", 0.0, "road", OPEN, HOOK_CARD, subject=("truck",), push=0.0, close=False, card_to=(2,), sub=HOOK_SUB, roll=OPEN_ROLL),
    shot("A2-brake", (1, "touching"), "drum", look("drum", (0, 0, 0), -13, 8, 690, 0.035), part="brake drum"),
    shot("B1-heat", (2,), "drum", look("drum", (0, 0, 0), 12, 9, 680, 0.035), part="brake drum", push=0.05),
    shot("B2-fade", (2, "overheat"), "drum", look("drum", (0, 0, 0), -14, 10, 670, 0.030), "BRAKE FADE", part="brake drum", card_to=(3, "so")),
    shot("B3-heat", (3,), "drum", look("drum", (0, 0, 0), 15, 11, 650, 0.030), part="brake drum", push=0.04),
    shot("C1-eng", (3, "so"), "engine", look("engine", (10, 30, 10), -9, 9, 1290, 0.10), subject=("engine",), push=0.08),
    shot("C2-hp", (3, "up"), "engine", look("engine", (236, 264, 402), 10, 8, 860, 0.172), subject=("gauges",), push=0.05),
    shot("D1-drive", (4,), "line", look("line", (640, 0, -330), -52, 24, 1800, 0.0), subject=("wheels", "engine"), push=0.04),
    shot("D2-piston", (4, "each"), "cyl", look("cyl", (0, -31, -90), -12, 8, 338, 0.13), part="piston", push=0.06),
    shot("D3-work", (4, "squeezing"), "cyl", look("cyl", (-28, -31, -84), 7, 7, 360, 0.13), subject=("work bar",), push=0.05),
    shot("E1-perfect", (5,), "cyl", look("cyl", (-22, -31, -50), -9, 8, 330, 0.12), subject=("work bar",), push=0.05),
    shot("E2-spring", (5, "compressed"), "cyl", look("cyl", (0, -31, -14), 9, 5, 158, 0.06), "SPRING BACK", part="air", card_to=(5, "returns"), push=0.07),
    shot("E3-return", (5, "on"), "cyl", look("cyl", (0, -31, -44), -13, 8, 236, 0.11), part="piston", push=0.05),
    shot("E4-allback", (5, "returns"), "cyl", look("cyl", (-60, -31, -100), 12, 7, 316, 0.11), subject=("work bar",), push=0.05),
    shot("F1-valve", (6,), "cyl", look("cyl", (32, -31, 48), -11, 7, 258, 0.12), part="exhaust valve", push=0.09),
    shot("F2-stamp", (6, "that's"), "cyl", look("cyl", (33, -31, 40), 13, 6, 150, 0.05), "EXHAUST VALVE", part="exhaust valve", card_to=(6, "almost"), push=0.08),
    shot("F3-escape", (6, "the", 4), "cyl", look("cyl", (92, -31, 36), -8, 9, 236, 0.06), part="exhaust port", push=0.07),
    shot("F4-noreturn", (6, "almost"), "cyl", look("cyl", (-30, -31, -88), 10, 7, 366, 0.09), "NET LOSS", subject=("work bar",), push=0.05),
    shot("G1-timing", (7,), "chart", look("chart", (0, 0, 10), -7, 5, 590, 0.12), part="valve-lift chart", push=0.05),
    shot("G2-cam", (7, "not"), "cyl", look("cyl", (128, -12, 176), 40, 20, 212, 0.11), part="camshaft", push=0.06),
    shot("G3-stamp", (7, "that's"), "cyl", look("cyl", (136, -32, 172), 17, 9, 134, 0.06), "DEDICATED CAM LOBE", part="dedicated cam lobe", push=0.07),
    shot("H1-twice", (8,), "chart", look("chart", (-6, 0, 14), 8, 6, 580, 0.12), part="valve-lift chart", push=0.05),
    shot("H2-precharge", (8, "pre-charge"), "cyl", look("cyl", (12, -31, -20), -11, 7, 262, 0.08), "PRE-CHARGE", part="exhaust valve", card_to=(8, "release"), push=0.06),
    shot("H3-release", (8, "release"), "cyl", look("cyl", (40, -31, 40), 9, 7, 220, 0.12), part="exhaust valve", push=0.09),
    shot("H4-switch", (8, "only"), "dash", look("dash", (28, -110, 116), -7, 9, 470, 0.08), "3 BRAKING STAGES", subject=("dash switch",), push=0.05),
    shot("I1-recap", (9,), "cyl", look("cyl", (82, -31, 92), -9, 9, 266, 0.12), part="exhaust valve", push=0.08),
    shot("I2-name", (9, "that's"), "cyl", look("cyl", (56, -31, 98), 11, 10, 346, 0.07), "COMPRESSION-RELEASE ENGINE BRAKE", part="cylinder", push=0.07),
    shot("I3-jake", (9, "it's"), "engine", look("engine", (10, 30, 10), -6, 10, 1330, 0.075), "JAKE BRAKE", subject=("engine",), card_to=(9, "the"), push=0.05),
    shot(LOOP, (9, "and"), "road", OPEN, subject=("truck",), push=0.0, close=False, roll=OPEN_ROLL),
]
CARDS = [(s["card"], s["card_at"], s["card_to"] or nxt["cue"], s["sub"]) for s, nxt in zip(SHOTS, SHOTS[1:]) if s["card"]]
FLASH = (HOOK_CARD, (3, "up"), (4,), HOOK_SUB)  # the hook's card once more, over the dial that reaches its mark: a highlight, not a new card
CARDS = sorted(CARDS + [FLASH], key=lambda c: at(c[1]))
CAPTION_LOW = tuple(s["label"] for s in SHOTS)
ONE_MOVE = ()
SET_OF = {s["label"]: s["set"] for s in SHOTS}

# ---------------------------------------------------------------- one frame

REST_STATE = dict(theta=0.0, brake=True, fitted=0.0, work=None, air=0.0, up=1.0, glow=1.0, gone=None, span=0.5, coil=0.0, warm=0.0, temp=0.0, blue=0.0, heat=0.0, force=0.0, press=0.0, wheel=0.0, power=0.0,
                  chevrons=0.0, front=0.0, cursor=None, bumps=(0.0, 0.0), switch=0.0, oil=0.0, mark=(0.0, 0.0, 0.0), road=0.0, stage=None)
ACTS = ("theta", "fitted", "air", "up", "coil", "temp", "blue", "heat", "force", "press", "wheel", "power", "chevrons", "front", "switch", "oil", "road")
# (numbers in every frame's record, checked against the timeline by the assembly.) theta: the crank's degrees after the top of compression; fitted: how far the brake's
# own lobe has come onto the shaft; air: the arrows' size, up: which way they point, coil: how far they stand as a spring; temp, blue: the drum's glow and its temper colour; heat,
# force, power: the three dials; press: the shoes on the drum; wheel: the wheel's degrees; chevrons: how far they have run, front: how far along the first of them is; switch: the lever's stage; road: metres driven

DRUM_STEP = 2.6  # degrees a frame the drum turns
LINE_STEP = 2.4  # degrees a frame the drive wheels turn; the shaft and the engine at AXLE times that
AXLE = 3.0


def work_in(theta) -> float:
    """How much of the stroke's work stands in the air at theta (0 .. 1): what it takes to press it that far (no heat lost, the gap drawn)."""
    v = lambda th: -float(W.crown_z(th))  # noqa: E731
    k = 0.35
    return ((v(180.0) / v(theta)) ** k - 1) / ((v(180.0) / v(0.0)) ** k - 1)


LEFT_OVER = 0.07  # the thin rest that does not come back (drawn; the script says "almost all", and no number)
G2_WAIT = 0.28  # G2-cam: how far the brake's own lobe (and the rocker, roller and small piston with it) rests onto the shaft's end from the shot's first
# frame: whole thickness (wide is 1 from 0.25) and 17.3 mm off its lane, on the shaft, before "gets an extra lobe" slides it home


def _set_state(label, t, t0, t1) -> dict:
    """What has happened by film second t in this shot."""
    s = dict(REST_STATE, set=SET_OF[label])
    n = (t - t0) * FPS
    f = t * FPS

    def go(line, word, k=1, lead=-0.05, over=0.35):
        return ease((t - word_at(line, word, k) - lead) / over)

    def pressed(theta, **kw):
        s.update(theta=theta, air=1.0, up=1.0, glow=0.55 + 0.75 * float(W.squeezed(theta)) ** 2, **kw)

    if label in ("A1-hook", LOOP):
        c = clock_of(label, t)
        s.update(theta=slow_crank(c), road=sim.ROAD_STEP * c, wheel=math.degrees(sim.ROAD_STEP * c / sim.TYRE_R), fitted=1.0)
    elif label == "A2-brake":
        s.update(wheel=DRUM_STEP * f, heat=0.07 + 0.01 * math.sin(2.0 * t), force=0.05, temp=0.0)
    elif label in ("B1-heat", "B2-fade", "B3-heat"):
        a, b = word_at(2, "lean") - 0.02, word_at(2, "overheat")
        hot = 0.80 * ease((t - a - 0.10) / (b - a)) + 0.20 * ease((t - b + 0.05) / 0.35)
        fade = ease((t - word_at(2, "fade") + 0.24) / 0.44)
        slow = sim.eased_distance(f, a * FPS, word_at(2, "fade") * FPS)  # (the drum is braked a little, and then runs on)
        s.update(wheel=DRUM_STEP * slow, press=ease((t - a) / 0.22), temp=hot, blue=fade, heat=0.07 + 0.93 * hot, force=0.05 + 0.87 * ease((t - a) / 0.26) - 0.72 * fade)
        if label == "B3-heat":
            s.update(heat=1.0 + 0.012 * math.sin(2 * math.pi * 3.0 * (t - t0)))
    elif label in ("C1-eng", "C2-hp"):
        a = word_at(3, "600") + 0.10
        s.update(theta=crank(f), fitted=1.0, power=0.30 * ease((t - word_at(3, "slowing")) / 0.8) + 0.70 * ease((t - word_at(3, "up") + 0.05) / (a + 0.35 - word_at(3, "up"))))
    elif label == "D1-drive":
        run = 0.62 * n / FPS  # (shares of their way a second; those already under way when the shot opens are led by the one that arrives on "drive")
        s.update(wheel=LINE_STEP * n, theta=(AXLE * LINE_STEP * n) % 720.0, chevrons=run, front=min(1.0, 1.0 - 0.62 * (word_at(4, "drive") + 0.04 - t0) + run))
    elif label in ("D2-piston", "D3-work"):
        th = through(t, (word_at(4, "each") - 0.1, 556.0), (word_at(4, "squeezes"), 590.0), (word_at(4, "cylinder"), 640.0), (word_at(4, "squeezing"), 646.0), (word_at(4, "takes"), 686.0), (word_at(4, "work") + 0.16, 717.0), (word_end(4, "work") + 0.10, 720.0))
        pressed(th, work=work_in(th) if label == "D3-work" else None)
    elif label == "E1-perfect":
        th = through(t, (word_at(5, "not"), 720.0), (word_end(5, "quite"), 728.0))
        pressed(th, work=work_in(th))
    elif label == "E2-spring":  # the pressed air holds the piston like a spring: down, and up again, less each time
        x = t - t0
        th = 720.0 + 42.4 * (1 - math.exp(-7.0 * x)) + 20.0 * math.exp(-0.4 * x) * math.sin(2 * math.pi * 1.9 * x)
        pressed(th, coil=ease((t - (word_at(5, "compressed") + 0.09)) / (word_at(5, "spring") - 0.05 - (word_at(5, "compressed") + 0.09))))
        s["glow"] = 1.25
    elif label in ("E3-return", "E4-allback"):
        th = through(t, (t0 if label == "E3-return" else word_at(5, "on") - 0.04, 754.0), (word_at(5, "back"), 762.0), (word_at(5, "pushes"), 771.0), (word_at(5, "piston"), 779.5), (word_at(5, "returns"), 791.0), (word_at(5, "almost"), 803.0), (word_at(5, "that"), 815.0), (word_at(5, "work") + 0.10, 826.0), (word_end(5, "work") + 0.10, 874.0))
        pressed(th, work=LEFT_OVER + (1 - LEFT_OVER) * work_in(th))
        s.update(up=-1.0 if label == "E4-allback" else 1.0 - 2.0 * ease((t - word_at(5, "pushes") + 0.13) / 0.26))
        if label == "E3-return":  # (the coil the pressed air wound itself into unwinds on the way back: the arrows stand up again before they push)
            s["coil"] = 1.0 - ease((t - t0) / (word_at(5, "pushes") - 0.08 - t0))
    elif label in ("F1-valve", "F2-stamp", "F3-escape", "F4-noreturn"):
        crack = word_at(6, "opens")
        way = [(word_at(6, "unless"), 618.0), (word_at(6, "exhaust"), 652.0), (crack, 709.0), (word_at(6, "top"), 725.0), (word_end(6, "compression"), 739.0), (word_at(6, "exhaust", 2), 752.0), (word_end(6, "valve", 2), 764.0), (word_at(6, "escapes"), 778.0),
               (word_at(6, "almost"), 800.0), (word_at(6, "none"), 820.0), (word_at(6, "comes"), 862.0), (word_end(6, "back"), 888.0)]
        th = through(t, *way)
        gone = max(0.0, t - crack - 0.16)
        pressed(th, brake=True, fitted=1.0, gone=gone, span=word_at(6, "almost") - crack - 0.30)
        s["glow"] = 0.55 + 0.75 * float(W.squeezed(min(th, 720.0))) ** 2
        s["work"] = None if label in ("F2-stamp", "F3-escape") else work_in(th) if th < 712.0 else max(0.0, 1.0 - gone / 0.9) * work_in(712.0)
    elif label == "G1-timing":
        s["cursor"] = through(t, (t0, 560.0), (word_at(7, "normally"), 616.0), (word_at(7, "opens"), 712.0), (word_at(7, "after"), 772.0), (word_at(7, "power"), 842.0), (word_at(7, "stroke"), 912.0), (word_at(7, "stroke") + 0.30, 978.0), (t1, 996.0))
    elif label in ("G2-cam", "G3-stamp"):
        home = word_at(7, "lobe") + 0.04
        s.update(theta=(2.6 * (f - at((7, "not")) * FPS) + 300.0) % 720.0 if label == "G2-cam" else through(t, (t0, 664.0), (word_at(7, "dedicated"), 730.0), (word_at(7, "lobe", 2), 770.0), (t1, 800.0)),
                 fitted=G2_WAIT + (1.0 - G2_WAIT) * ease((t - word_at(7, "gets") - 0.05) / (home - word_at(7, "gets") - 0.05)) if label == "G2-cam" else 1.0, stage="cam")
        s["mark"] = (0.0, ease((t - word_at(7, "extra") + 0.05) / 0.3) if label == "G2-cam" else 1.0, 0.0)
    elif label == "H1-twice":
        cur = through(t, (t0, 420.0), (word_at(8, "opens"), 470.0), (word_at(8, "valve"), 560.0), (word_at(8, "twice"), 706.0), (word_at(8, "twice") + 0.32, 764.0), (t1, 850.0))
        s.update(cursor=cur, bumps=(ease((cur - W.PRECHARGE[0]) / 40.0), ease((cur - W.RELEASE[0]) / 40.0)))
    elif label == "H2-precharge":  # on the way down with the inlet open, the brake's lobe opens the exhaust valve too: gas comes back in from the pipe
        th = through(t, (t0, 418.0), (word_at(8, "pre-charge"), 430.0), (word_at(8, "on"), 470.0), (word_end(8, "intake"), 499.0), (t1, 505.0))
        s.update(theta=th, fitted=1.0, brake=True, air=1.0, up=-1.0, glow=0.7, warm=1.0, gone=None, stage="fill", drawn=max(0.0, t - word_at(8, "pre-charge") - 0.10))
    elif label == "H3-release":
        a = word_at(8, "release")
        th = through(t, (t0, 694.0), (a + 0.10, 708.0), (word_at(8, "top"), 742.0), (t1, 762.0))
        pressed(th, brake=True, fitted=1.0, gone=max(0.0, t - a - 0.26), span=0.62)
    elif label == "H4-switch":
        w = [word_at(8, "when") - 0.02, word_at(8, "brake") - 0.02, word_at(8, "on", 2) - 0.04]
        s.update(theta=740.0, fitted=1.0, switch=sum(ease((t - q) / 0.10) for q in w), oil=ease((t - w[2] - 0.10) / 0.20), stage="dash")
    elif label == "I1-recap":
        th = through(t, (t0, 690.0), (word_at(9, "exhaust") + 0.10, 712.0), (word_at(9, "valve"), 730.0), (word_at(9, "extra"), 742.0), (word_at(9, "air"), 752.0), (t1, 790.0))
        pressed(th, brake=True, fitted=1.0, gone=max(0.0, t - word_at(9, "air") + 0.02), span=0.75)
        on = lambda word, k=1: ease((t - word_at(9, word, k) + 0.08) / 0.18)  # noqa: E731
        s["mark"] = (on("exhaust") * (1 - on("extra")), on("extra") * (1 - 0.6 * on("air")), on("air"))
    elif label == "I2-name":
        th = through(t, (t0, 668.0), (word_at(9, "compression-release"), 700.0), (word_at(9, "engine"), 742.0), (word_end(9, "brake"), 775.0), (t1, 790.0))
        pressed(th, brake=True, fitted=1.0, gone=max(0.0, t - word_at(9, "compression-release") - 0.30), span=0.85)
        s["mark"] = (0.0, 0.8, 0.0)
    elif label == "I3-jake":
        s.update(theta=(2.0 * crank(f)) % 720.0, fitted=1.0, power=1.0)
    return s


def beside(f, g, segs=None) -> tuple:
    """(frame, shot's index) that motion blur reads for g = f - 1 or f + 1: this shot's own motion run on past its cut, and the film's
    last frame beside its first (they are one motion: loop_seam)."""
    segs = segs or segments()
    n = frame_count()
    if not 0 <= g < n:
        return g % n, None
    return g, next(s["index"] for s in reversed(segs) if s["t0"] <= f / FPS + 1e-9)


def frame_state(f, segs=None, shot_index=None):
    """The film at frame f; shot_index holds a shot on past its own cut (its state is a closed form of time)."""
    segs = segs or segments()
    t = f / FPS
    seg = segs[shot_index] if shot_index is not None else next(s for s in reversed(segs) if s["t0"] <= t + 1e-9)
    sh, label = seg["shot"], seg["label"]
    t0, t1 = seg["t0"], seg["t1"]
    u = (t - t0) / (t1 - t0)
    st = _set_state(label, t, t0, t1)
    clock = round(clock_of(label, t), 6)
    if label in ("A1-hook", LOOP):
        cam = opening(clock / FPS, segs[-1]["t1"] - segs[-1]["t0"], segs[0]["t1"] - segs[0]["t0"])
    else:
        cam = dict(sh["cam"])
        cam["lens"] = round(cam["lens"] * (1 + sh["push"] * u), 5)
    st.update(frame=f, clock=clock, segment=label, t=t, film_t=t, u=u, cam=cam, part=sh["part"], subject=(sh["subject"] or (sh["part"]["name"],)),
              card=None, card_sub=None, card_age=0.0, fx=_fx(segs, seg["index"], f))
    for c in cards():
        if c["t0"] - 1e-9 <= t < c["t1"] - 1e-9 and shot_index is None:
            st.update(card=c["text"], card_sub=c["sub"], card_age=t - c["t0"])
    st["events"] = events(st)
    return st


def near_lift(st) -> float:
    """How far the front exhaust valve stands open (mm)."""
    th = st["theta"]
    return max(float(W.lift_exhaust(th)), float(W.lift_brake(th)) if st["brake"] and st["fitted"] >= 1 else 0.0)


def events(st) -> dict:
    """Plain facts that flip when the thing said happens, read off the pose's own numbers."""
    th, cyl = st["theta"] % 720.0, st["set"] in ("cyl", "dash")
    lift = near_lift(st) if cyl else 0.0
    cur = st["cursor"]
    return dict(pressed=st["press"] > 0.5, hot=st["temp"] > 0.90, fade=st["force"] < 0.45 and st["blue"] > 0.5, pinned=st["heat"] > 0.95, braking=st["power"] > 0.02, at_600=st["power"] > 0.97, overrun=st["front"] >= 1.0, rolled=st["set"] == "road" and st["wheel"] >= 360.0,
                squeezed=cyl and float(W.squeezed(th)) > 0.9 and st["gone"] in (None, 0.0), sprung=st["coil"] >= 1.0, pushing=st["up"] < -0.5 and st["air"] > 0 and st["stage"] is None, full=st["work"] is not None and st["work"] > 0.95, drained=st["work"] is not None and st["work"] < 0.15, escaped=st["gone"] is not None and st["gone"] > 0.875 * st["span"],
                crack=cyl and lift > 1.0 and (th > 700 or th < 120), blowdown=st["gone"] is not None and st["gone"] > 0.05 and lift > 0.5, no_push=st["work"] is not None and st["work"] < 0.01,
                late=cur is not None and cur > 720.0 + W.EXHAUST[0] + 30.0, two_bumps=min(st["bumps"]) > 0.9, fitted=st["fitted"] >= 1.0, precharge=cyl and float(W.lift_precharge(th)) > 1.0 and st["brake"],
                release=cyl and float(W.lift_release(th)) > 1.0 and st["brake"], switch_on=st["switch"] > 2.9, oil_on=st["oil"] > 0.5, loop_reset=st["segment"] == LOOP and th > 630.0)


# ---------------------------------------------------------------- gates

PARTS = ["exhaust valve", "dedicated cam lobe", "compression-release engine brake", "jake brake"]
PAYOFF = ["compression-release engine brake", "jake brake"]
SECONDS = (55.0, 60.0)  # the brief's
SECRET = ("jake", "compression-release", "engine brake")  # not said, captioned, carded or drawn before the last line


def first_twist() -> dict:
    """The film's first turn is line 2: it starts 4.0 to 6.0 s in, measured on the recording (owner's retention rule of 2026-12-29)."""
    s = line_starts()[1]
    cut = segments()[2]["t0"]
    problems = twist_problems(s) + ([] if TWIST[0] - 1e-6 <= cut <= TWIST[1] else [f"the twist's cut falls at {cut:.2f} s"])
    if estimated():
        problems.append("the words are the plan's estimate: the window is only passed on the recording")
    return dict(status="FAIL" if problems else "PASS", problems=problems, line2_start=round(s, 3), cut=round(cut, 3), overheat=round(word_at(2, "overheat"), 3), fade=round(word_at(2, "fade"), 3), window=list(TWIST), measured=measured())


def kept_secret() -> dict:
    """The device's names are held back until line 9: in the narration and so in the captions, and on the cards."""
    problems = [f"line {i} says {w!r}" for i, line in enumerate(lines()[:-1], 1) for w in SECRET if w in line.lower()]
    start = line_starts()[-1]
    problems += [f"the card {c['text']} comes at {c['t0']:.1f} s" for c in cards() if c["t0"] < start and any(w in c["text"].lower() for w in SECRET)]
    return dict(status="FAIL" if problems else "PASS", problems=problems)


def pace(segs=None):
    from benchmarks.hook_gate import length_rule, opening_rule, script_rule

    segs = segs or segments()
    said = lines()
    seconds, starts = total_seconds(), line_starts()
    script = script_rule(said, PAYOFF, PARTS, starts, seconds)
    problems = opening_rule(segs, starts[1]) + length_rule(seconds) + script["problems"]
    if not SECONDS[0] <= seconds <= SECONDS[1]:
        problems.append(f"{seconds:.1f} s, outside the brief's {SECONDS[0]:g}-{SECONDS[1]:g} s")
    if any(c in line for line in said for c in "\u2014\u2013"):
        problems.append("a dash in the captions' text")
    if any(any(p.upper() in c["text"] for p in PAYOFF) and c["t0"] < 0.70 * seconds for c in cards()):
        problems.append("a card gives the name away before the last 30 %")
    cuts = 60 * (len(segs) - len(ONE_MOVE)) / seconds
    n = sum(len(line.split()) for line in said)
    wpm = 60 * n / seconds
    if not 150 <= wpm <= 215 or cuts < 18:
        problems.append(f"pace: {wpm:.0f} words and {cuts:.0f} cuts a minute")
    problems += [f"{s['label']} lasts {s['t1'] - s['t0']:.2f} s" for s in segs if s["label"] not in ONE_MOVE and not 0.9 <= s["t1"] - s["t0"] <= 3.6]
    close = sum(s["t1"] - s["t0"] for s in segs if s["shot"]["close"]) / seconds
    if close < 0.65:
        problems.append(f"close-ups fill {close:.0%} of the film (at least 65 %)")
    return dict(status="FAIL" if problems else "PASS", problems=problems, script=script, shots=len(segs), cuts_per_min=round(cuts, 1), words=n, wpm=round(wpm, 1),
                payoff_at=[round(word_at(9, w) / seconds, 3) for w in ("compression-release", "jake")], seconds=seconds, closeup_share=round(close, 3), words_from="the plan's estimate" if estimated() else "the recording")


def scene_alignment(segs=None):
    segs = segs or segments()
    problems = [f"wrong shot for line {i}" for i, t in enumerate(line_starts(), 1)
                if not any(i in s["lines"] and s["t0"] <= t + 0.06 < s["t1"] for s in segs)]
    return dict(status="FAIL" if problems else "PASS", problems=problems)


def drawn(r) -> dict:
    """The state a frame's record was drawn from: the timeline's at that frame, under the record's own camera and numbers."""
    return {**frame_state(r["frame"]), **{k: r[k] for k in ("cam", *ACTS) if k in r}}


def visible_action(rows=None):
    """What is said is what happens in its shot, read from the frames' own numbers."""
    rows = rows or [frame_state(f) for f in range(frame_count())]
    by = {}
    for r in rows:
        by.setdefault(r["segment"], []).append(r)
    problems = []

    def ev(name):
        return lambda a: not a[0]["events"][name] and a[-1]["events"][name]

    def all_of(*tests):
        return lambda a: all(t(a) for t in tests)

    def holds(name, value=True):
        return lambda a: all(r["events"][name] == value for r in a)

    def values(a, key):
        return [r[key] for r in a]

    def rising(key, by_=0.0):
        return lambda a: all(y >= x - 1e-9 for x, y in zip(values(a, key), values(a, key)[1:])) and values(a, key)[-1] - values(a, key)[0] > by_

    def falling(key, by_=0.0):
        return lambda a: all(y <= x + 1e-9 for x, y in zip(values(a, key), values(a, key)[1:])) and values(a, key)[0] - values(a, key)[-1] > by_

    def turned(key, least):
        return lambda a: sum((y - x) % 360.0 for x, y in zip(values(a, key), values(a, key)[1:])) > least

    def crowns(a):
        return [float(W.crown_z(r["theta"])) for r in a]

    def climbs(a):
        z = crowns(a)
        return z[-1] - z[0] > 20 and all(q >= p - 1e-6 for p, q in zip(z, z[1:]))

    def falls(a):
        z = crowns(a)
        return z[0] - z[-1] > 20 and all(q <= p + 1e-6 for p, q in zip(z, z[1:]))

    def shut(a):
        return all(near_lift(r) < 0.05 and float(W.lift_intake(r["theta"])) < 0.8 for r in a)

    def tops(a, least):
        """How many cylinders come to the top of their compression in the shot."""
        n = 0
        for late in G.FIRE:
            q = [(r["theta"] - late) % 720.0 for r in a]
            n += any(y < x for x, y in zip(q, q[1:])) or q[0] < 25
        return n >= least

    def bounces(a):
        """The piston is held by the air like a mass on a spring: down, and back up at least twice."""
        z = crowns(a)
        return sum(1 for p, q, r in zip(z, z[1:], z[2:]) if q < p - 1e-4 and r > q + 1e-4) >= 2

    seam = by.get("A1-hook", [{}])[0]
    for label, what, ok in [
        ("A1-hook", "the card, the first cylinder at the top with its valve cracking, from frame 0, and the truck rolling", all_of(lambda a: a[0]["card"] == HOOK_CARD and a[0]["theta"] == 0 and float(W.lift_brake(a[0]["theta"])) > 0.8, rising("road", 1.0), rising("theta", 90))),
        ("A2-brake", "a dark drum turning with its shoes off it", all_of(lambda a: all(r["temp"] == 0 and r["press"] == 0 and r["heat"] < 0.12 for r in a), turned("wheel", 40))),
        ("B1-heat", "the shoes going on and the drum starting to glow", all_of(ev("pressed"), rising("temp", 0.5), rising("heat", 0.5))), ("B2-fade", "the brake's force dropping on a hot drum", all_of(ev("fade"), falling("force", 0.5), lambda a: a[-1]["temp"] > 0.95)),
        ("B3-heat", "the drum glowing, the heat at its end", all_of(holds("pinned"), holds("hot"), turned("wheel", 30))), ("C1-eng", "cylinders letting go one after another, the needle starting up", all_of(lambda a: tops(a, 3), rising("power", 0.1))),
        ("C2-hp", "the needle reaching its mark", all_of(ev("at_600"), rising("power", 0.5), lambda a: tops(a, 3), lambda a: a[-1]["card"] == HOOK_CARD)), ("D1-drive", "the wheel, the shaft and the engine turning, the arrows running to the engine", all_of(turned("wheel", 80), rising("chevrons", 0.5), ev("overrun"), turned("theta", 200))),
        ("D2-piston", "the piston climbing with every valve shut", all_of(climbs, shut, lambda a: all(r["air"] == 1 and r["up"] == 1 for r in a))), ("D3-work", "the bar filling as the piston climbs", all_of(climbs, shut, rising("work", 0.6), lambda a: a[-1]["work"] > 0.98)),
        ("E1-perfect", "the piston at the top, the bar full, and the first give", all_of(shut, lambda a: a[0]["theta"] == 720 and a[-1]["theta"] > 724 and min(values(a, "work")) > 0.85)), ("E2-spring", "the piston bouncing on the pressed air, the arrows standing as a coil", all_of(bounces, shut, ev("sprung"))),
        ("E3-return", "the arrows turned round and pushing the piston down", all_of(falls, shut, ev("pushing"), falling("work", 0.3))), ("E4-allback", "the bar drained to a thin rest", all_of(falls, holds("pushing"), falling("work", 0.2), ev("drained"), lambda a: a[-1]["work"] > 0.03)),
        ("F1-valve", "the valve cracking as the piston comes to the top", all_of(climbs_to_top, ev("crack"), ev("blowdown"))), ("F2-stamp", "the valve standing open", all_of(holds("crack"), lambda a: near_lift(a[-1]) > 5.0)),
        ("F3-escape", "the air leaving through the port", all_of(holds("blowdown"), lambda a: a[0]["gone"] < a[0]["span"] < a[-1]["gone"] + 0.2)), ("F4-noreturn", "the piston going down with nothing pushing it, the bar empty", all_of(falls, holds("no_push"), lambda a: near_lift(a[-1]) == 0)),
        ("G1-timing", "the bead reaching the valve's bump long after the marker", all_of(ev("late"), rising("cursor", 300), lambda a: a[0]["cursor"] < 720)), ("G2-cam", "the extra lobe sliding onto the turning shaft", all_of(ev("fitted"), rising("fitted", 0.9 * (1.0 - G2_WAIT)), turned("theta", 90))),
        ("G3-stamp", "the lobe lifting its roller", all_of(holds("fitted"), lambda a: float(W.lift_brake(a[0]["theta"])) < 0.1 and max(float(W.lift_brake(r["theta"])) for r in a) > 7)), ("H1-twice", "two bumps lighting one after the other", all_of(ev("two_bumps"), lambda a: a[0]["bumps"][0] < 0.5)),
        ("H2-precharge", "the exhaust valve opening while the inlet is open", all_of(ev("precharge"), lambda a: all(float(W.lift_intake(r["theta"])) > 4 for r in a), falls)), ("H3-release", "the valve opening again at the top", all_of(ev("release"), ev("blowdown"))),
        ("H4-switch", "the lever going up three stages and the oil's way lighting", all_of(ev("switch_on"), ev("oil_on"), rising("switch", 2.9))), ("I1-recap", "valve, lobe and air marked one after the other", lambda a: all(max(r["mark"][k] for r in a) > 0.9 for k in range(3)) and [next(i for i, r in enumerate(a) if r["mark"][k] > 0.5) for k in range(3)] == sorted(next(i for i, r in enumerate(a) if r["mark"][k] > 0.5) for k in range(3))),
        ("I2-name", "the whole brake at work once more", all_of(ev("crack"), ev("blowdown"))), ("I3-jake", "all six cylinders letting go", lambda a: tops(a, 6)),
        (LOOP, "the piston climbing to the top again, no card but the name's end, and the first frame's own state one step on", all_of(ev("loop_reset"), lambda a: a[-1]["card"] is None and abs(a[-1]["theta"] + SLOW - 720.0) < 1e-6 and abs(a[-1]["road"] + sim.ROAD_STEP - seam.get("road", 0.0)) < 1e-9)),
    ]:
        if not by.get(label) or not ok(by[label]):
            problems.append(f"{label} does not show {what}")
    return dict(status="FAIL" if problems else "PASS", problems=problems)


def climbs_to_top(a) -> bool:
    """The piston comes up, and passes the top within the shot."""
    th = [r["theta"] for r in a]
    return th[0] < 660 and th[-1] > 720 and all(q >= p - 1e-9 for p, q in zip(th, th[1:]))


PITCHES = {"crank": 120.0, "wheel": sim.HOLE_PITCH}  # degrees between two like marks: the crank's throws; the holes in a wheel's disc
STEP_SHARE = 0.4  # of that pitch: the most anything is drawn turning in a frame


def no_strobe(rows=None):
    """Nothing round is drawn turning by more than STEP_SHARE of the way from one of its marks to the next between two frames of a shot."""
    rows = rows or [frame_state(f) for f in range(frame_count())]
    worst = dict.fromkeys(PITCHES, 0.0)
    for a, b in zip(rows, rows[1:]):
        if a["segment"] != b["segment"]:
            continue
        for k, key in (("crank", "theta"), ("wheel", "wheel")):
            if key == "theta" and a["set"] not in ("road", "engine", "line", "cyl", "dash"):
                continue
            d = (b[key] - a[key]) % (720.0 if key == "theta" else 1e9)
            worst[k] = max(worst[k], min(d, 720.0 - d) if key == "theta" else d)
    share = {k: v / PITCHES[k] for k, v in worst.items()}
    problems = [f"the {k} turns {v:.2f} of its pitch in a frame" for k, v in share.items() if v > STEP_SHARE]
    return dict(status="FAIL" if problems else "PASS", problems=problems, share={k: round(v, 3) for k, v in share.items()})


def drift_time(frame, segment):
    return (frame - frame_count() if segment == LOOP else frame) / FPS


def loop_seam():
    """The last frame is one frame before frame 0: the same scene, and the camera, the engine, the wheels and the truck one step back."""
    a, b, c = frame_state(frame_count() - 1), frame_state(0), frame_state(1)
    problems = []
    if any(np.abs(np.subtract(q["cam"][k], p["cam"][k]) - sim.road_follow(1)).max() > 3e-6 for p, q in ((a, b), (b, c)) for k in ("loc", "target")) or abs(a["cam"]["lens"] / b["cam"]["lens"] - 1) > 0.002:
        problems.append("the camera jumps")
    if any(a[k] != b[k] for k in ("set", "fitted", "brake", "air", "stage", *(k for k in ACTS if k not in ("theta", "road", "wheel")))) or a["card"]:
        problems.append("the opening's scene is not the last one")
    steps = {k: [q[k] - p[k] for p, q in ((a, b), (b, c))] for k in ("theta", "road", "wheel")}
    steps["theta"] = [d % 720.0 for d in steps["theta"]]
    if any(abs(x - y) > 1e-6 for x, y in steps.values()):
        problems.append(f"the seam's steps differ: {steps}")
    if abs(steps["theta"][0] - SLOW) > 1e-6 or crank(0) != 0 or abs((crank(frame_count() - 1) + 720.0 * CYCLES / frame_count()) % 720.0) > 1e-6 and abs((crank(frame_count() - 1) + 720.0 * CYCLES / frame_count()) % 720.0 - 720.0) > 1e-6:
        problems.append("a crank clock does not close")
    return dict(status="FAIL" if problems else "PASS", problems=problems, crank_deg=[round(v, 3) for v in steps["theta"]], last_theta=round(a["theta"], 3), cycles=CYCLES)


def opening_rows(frames=None) -> list[dict]:
    """The opening frames' records for hook_gate.opening_hook, from the predicted picture (the assembly uses the rendered ones)."""
    from .jake_brake_say_show import box01

    return [{"frame": f, "segment": st["segment"], "parts": [{"subject_box": box01(st, st["subject"][0])}]}
            for f in frames or range(FPS) for st in [frame_state(f)]]


def opening_hook():
    from benchmarks import hook_gate

    return hook_gate.opening_hook(opening_rows(range(0, int(segments()[0]["t1"] * FPS) + 2, 3)), segments(), line_starts()[1], FPS)


def _frames(s):
    return [f for f in range(math.ceil(s["t0"] * FPS - 1e-9), math.ceil(s["t1"] * FPS - 1e-9)) if f < frame_count()]


def part_closeup():
    from benchmarks import hook_gate

    from .jake_brake_say_show import box01

    shots = []
    for s in segments():
        if s["shot"]["part"]:
            fs = _frames(s)  # (every frame of the last half, as the rendered film's own gate reads them: EP.79's every sixth had missed two)
            last = [box01(frame_state(f), s["shot"]["part"]["name"]) for f in fs[len(fs) // 2:]]
            shots.append({"label": s["label"], "part": s["shot"]["part"]["name"], "boxes": last[:1] * (len(fs) // 2) + last})
    return hook_gate.part_closeup(shots)


def caption_clear():
    """The subject of every shot stands above the captions: at least 60 % of its height in the picture is over the band's top."""
    from .jake_brake_say_show import box01

    top, problems, out = 1 - 1160 / 1920, [], {}
    for s in segments():
        name = s["shot"]["subject"][0] if s["shot"]["subject"] else s["shot"]["part"]["name"]
        fs = _frames(s)
        b = box01(frame_state(fs[int(0.6 * len(fs))]), name)
        lo, hi = max(0.0, b[2]), min(1.0, b[3])
        share = 1.0 if lo >= top else max(0.0, (hi - top) / max(hi - lo, 1e-6))
        out[s["label"]] = round(share, 2)
        if share < 0.60:
            problems.append(f"{s['label']}: only {share:.0%} of the {name} is above the captions")
    return dict(status="FAIL" if problems else "PASS", problems=problems, above=out)


def first_second():
    from benchmarks import hook_gate

    return hook_gate.first_second(cards(), first_word_s())


MOMENTS = {  # shot: the film second its still is taken at (the thing said, happening)
    "A1-hook": 1.0 / FPS, "B1-heat": ("w", 2, "they", 1, 0.0), "B2-fade": ("w", 2, "fade", 1, 0.25), "C2-hp": ("w", 3, "horsepower", 1, 0.2), "D3-work": ("w", 4, "work", 1, 0.2), "E2-spring": ("w", 5, "spring", 1, 0.15), "F1-valve": ("w", 6, "compression", 1, 0.25),
    "F2-stamp": ("w", 6, "valve", 2, 0.05), "G1-timing": ("w", 7, "stroke", 1, 0.15), "G2-cam": ("w", 7, "lobe", 1, 0.2), "H1-twice": ("w", 8, "twice", 1, 0.4), "H2-precharge": ("w", 8, "intake", 1, 0.1), "H3-release": ("w", 8, "top", 1, 0.1), "H4-switch": ("w", 8, "on", 2, 0.25),
    "I1-recap": ("w", 9, "out", 1, 0.2), "I2-name": ("w", 9, "engine", 1, 0.2),
}


def still_frames() -> list:
    """[(frame, shot)], as benchmarks/still_check.py reads it: one still for each shot, at the moment its words are about; frame 0 and the last frame beside them."""
    out = [(0, segments()[0]["label"])]
    for s in segments():
        fs = _frames(s)
        m = MOMENTS.get(s["label"])
        t = m if isinstance(m, float) else word_at(*m[1:4]) + m[4] if m else None
        f = fs[int(0.62 * len(fs))] if t is None else int(round(t * FPS))
        out.append((max(fs[0], min(fs[-1], f)), s["label"]))
    out.append((frame_count() - 1, LOOP))
    return sorted(set(out))


def validate() -> dict:
    rows = [frame_state(f) for f in range(frame_count())]
    out = {"pace": pace(), "first_twist": first_twist(), "kept_secret": kept_secret(), "first_second": first_second(), "scene_alignment": scene_alignment(), "visible_action": visible_action(rows), "no_strobe": no_strobe(rows), "loop_seam": loop_seam(),
           "opening_hook": opening_hook(), "part_closeup": part_closeup(), "caption_clear": caption_clear()}
    out["status"] = "PASS" if all(v["status"] == "PASS" for v in out.values()) else "FAIL"
    return out


if __name__ == "__main__":
    import sys

    res = validate()
    print(json.dumps({"frames": frame_count(), "seconds": total_seconds(), "measured": measured(), "segments": [[s["label"], round(s["t0"], 2), round(s["t1"] - s["t0"], 2)] for s in segments()], "cards": [[c["text"], round(c["t0"], 2), round(c["t1"], 2)] for c in cards()],
                      "stills": still_frames(), **res}, indent=1))
    sys.exit(0 if res["status"] == "PASS" else 1)
