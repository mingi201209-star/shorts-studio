"""EP.82. Cuts keyed to the narration's words: Andrew's measured ones once the capture is in the repo, the plan's estimate until then.

Every shot also says what is in its picture (MANIFEST): the renderer shows those parts and hides every other one, and the test reads the same table."""

from __future__ import annotations

import functools
import json
import math
import re
from pathlib import Path

import numpy as np

from . import lift_axle_geom as G
from . import lift_axle_sim as sim
from .build_audio import spoken_text

FPS = 24
AUDIO_DIR = Path(__file__).resolve().parents[2] / "examples/episodes/ep82-audio"
HOOK, REVEAL, LOOP = "A1-hook", "J1-name", "J4-loop"  # (the reveal: the part's name, in the tenth line)
TRANS_FRAMES = 3
GAP_S, LEAD_S, TAIL_S = 0.22, 0.06, 1.10  # build_audio's own
CHAR_S, STOP_S, REST_S = 0.0560, 0.04, 0.39  # Andrew, fitted to EP.73's nine recorded lines: seconds a letter, a tightened pause, the rest between lines
FIRST_TWIST_WINDOW = (4.0, 6.0)  # the second line, the first twist, starts in here (owner, 2026-12-29)
INFO_WINDOW, INFO_MIN_SHARE, INFO_LINES = (4.0, 10.0), 0.60, (2, 3)  # and this much of these seconds is new information: the twist and its number


def estimated() -> bool:
    """Whether the film still runs on the plan's estimated words (no recording built yet)."""
    return not (AUDIO_DIR / "audio-validation.json").exists()


def measured() -> bool:
    return not estimated()


@functools.lru_cache(maxsize=None)
def _plan() -> tuple:
    """(beats, words of each line) worked out from plan.json's text alone."""
    beats, spoken, t = [], [], 0.0
    lines = [spoken_text(b["narration_en"]) for b in json.loads((AUDIO_DIR / "plan.json").read_text())["variants"][0]["beats"]]
    for text in lines:
        c, row, ws = t + LEAD_S, [], text.split()
        for i, w in enumerate(ws):
            d = CHAR_S * (len(w) + 1)
            row.append({"text": w, "start": round(c, 6), "end": round(c + d, 6)})
            c += d + (STOP_S if w[-1] in ".,!?…" and i + 1 < len(ws) else 0.0)
        beats.append({"narration_en": text, "start": round(t, 4), "end": round(c, 4)})
        spoken.append(tuple(row))
        t = c + REST_S
    return beats, spoken


@functools.lru_cache(maxsize=None)
def _audio() -> dict:
    if not estimated():
        return json.loads((AUDIO_DIR / "audio-validation.json").read_text())
    beats, _ = _plan()
    return {"beats": beats, "seconds": round(beats[-1]["end"] + TAIL_S, 3), "estimated": True}


@functools.lru_cache(maxsize=None)
def _capture() -> dict:
    return json.loads((AUDIO_DIR / "capture/capture.json").read_text())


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
    from benchmarks.lift_axle.build_audio import onset_words, tighten_words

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
    """The k-th time a line says a word: the whole word, or a piece of one as say_show counts them ("u" in "U.S.", "500" in "13,500")."""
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


def frame_count() -> int:
    return int(round(total_seconds() * FPS))


def film_seconds() -> float:
    return frame_count() / FPS


def cards() -> list[dict]:
    return [{"text": txt, "t0": at(a), "t1": min(at(e), film_seconds())} for txt, a, e in CARDS]


@functools.lru_cache(maxsize=None)
def segments() -> tuple:
    tt = [at(s["cue"]) for s in SHOTS] + [total_seconds()]
    return tuple({"label": s["label"], "t0": tt[i], "t1": tt[i + 1], "lines": s["lines"], "part": s.get("part"), "shot": s, "index": i,
                  "reveal": s["label"] == "J1-name"} for i, s in enumerate(SHOTS))


ease = sim.ease


def _fx(segs, i: int, f: int) -> dict:
    seg = segs[i]
    sh = seg["shot"]
    fx = {"flash": 0.0, "trans": None, "draw": []}
    if i + 1 < len(segs) and sh.get("out"):
        k = int(math.floor(segs[i + 1]["t0"] * FPS - 1e-9)) - f
        if 0 <= k < TRANS_FRAMES:
            fx["trans"] = {"kind": sh["out"], "side": "out", "adjacent": f + k + 1, "amount": round(1.0 - k / TRANS_FRAMES, 5)}
    if i > 0 and segs[i - 1]["shot"].get("out"):
        k = f - int(math.ceil(seg["t0"] * FPS - 1e-9))
        if 0 <= k < TRANS_FRAMES:
            fx["trans"] = {"kind": segs[i - 1]["shot"]["out"], "side": "in", "adjacent": f - k - 1, "amount": round(1.0 - k / TRANS_FRAMES, 5)}
    return fx


# ---------------------------------------------------------------- the road's clock

DASHES, BOBS = 227, 11  # of the dotted lane line's pitch, and of the raised wheels' sway: whole numbers over the film
DASH = 5.5 * 12 * G.IN  # a 2 ft dash and a 3.5 ft gap (the dotted line beside an extra lane); scenery, not a claim
BOB = 0.004  # the raised wheels sway by this share of the picture's height, up and down: about an inch
MPH = 0.44704


def road_speed() -> float:
    """Metres a second: 227 dashes over the film, 14.9 mph, so that the axle may also move while the truck rolls (at most 15 mph: OM-H754)."""
    return DASHES * DASH / film_seconds()


def road_phase(t) -> float:
    return (DASHES * t / film_seconds()) % 1.0


def bob(t) -> float:
    return math.cos(2 * math.pi * BOBS * t / film_seconds())


def clock_of(label, t) -> float:
    """Seconds since frame 0; the last three shots count down to it: their road meets the first shot's."""
    return t - film_seconds() if label in ("J2-why", "J3-loaded", LOOP) else t


# ---------------------------------------------------------------- cameras
# Every station's own axes: x to the picture's right, y away from the lens, z up. "cut" and "road" share the lift axle's middle as their
# origin (x: toward the truck's tail, y: toward its far side, z from the road's top), so that a view of one is a view of the other.


def station(name, p, travel=0.0):
    x, y, z = p
    return np.array({"cut": (sim.AT_X + x, y, z - G.SLAB[4]), "stage": (sim.AT_X + x, y, z), "road": (y, G.YL - x + travel, z)}[name], float)


def look(name, aim, az, el, width, lift=0.0, roll=0.0, away=2.6):
    """A camera on a station's point: az degrees round from straight in front (positive: toward the truck's tail), el degrees up, its picture
    width metres across at the aim, standing `away` widths off; the aim sits lift of the picture's height above its middle (the captions take
    the lower third)."""
    a, e = math.radians(az), math.radians(el)
    d = np.array([math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)])
    up = np.array([0, 0, 1.0]) - d * d[2]
    at_ = np.asarray(aim, float) - up / np.linalg.norm(up) * lift * width * 16 / 9
    loc = at_ + away * width * d
    return dict(loc=tuple(round(float(v), 6) for v in station(name, loc)), target=tuple(round(float(v), 6) for v in station(name, at_)), lens=round(36 * away, 4), fstop=0.0, roll=roll)


def shot(label, cue, cam, card="", part=None, push=0.05, close=True, card_at=None, card_to=None, subject=None, out=None, to=None):
    return dict(label=label, cue=cue, lines=[1 if cue == 0.0 else cue[0]], cam=cam, card=card, card_at=card_at or cue, card_to=card_to, subject=subject,
                part=dict(name=part, groups=[part]) if part else None, out=out, circle=None, push=push, close=close, to=to)


# the whole truck from behind its near side, a wide lens low over the road beside the raised wheel: most of the truck is in the picture, and there is
# daylight between that wheel and the road
OPEN_ROLL = 4.0
OPEN = dict(eye=(1.05, -3.019, 0.45), aim=(-1.85, 0.0, 0.75), lens=24.0)
OPEN_MOVE = dict(push=0.03, turn=1.2, back=0.03, turn_back=-1.2)  # a slow push of 3 percent, and the same coming into the seam


def open_cam(turn=0.0, zoom=1.0):
    eye, aim = (np.asarray(OPEN[k], float) for k in ("eye", "aim"))
    a = math.radians(turn)
    x, y, z = eye - aim
    eye = aim + (x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z)
    return dict(loc=tuple(round(float(v), 6) for v in station("road", eye)), target=tuple(round(float(v), 6) for v in station("road", aim)), lens=round(OPEN["lens"] * zoom, 5), fstop=0.0, roll=OPEN_ROLL)


def opening(tau, before, after):
    """The first shot's camera tau seconds after frame 0, and the last shot's (tau below 0): one move that stands still for the two frames
    round the seam, so that the loop is no cut."""
    g = (max(0.0, abs(tau) - 0.09) / ((after if tau > 0 else before) - 0.09)) ** 1.35
    m = OPEN_MOVE
    return open_cam(g * (m["turn"] if tau > 0 else m["turn_back"]), 1 + (m["push"] if tau > 0 else -m["back"]) * g)


CAPACITY, FOUR, LIMIT, FORMULA, DRAG, RIDE, LIFT, HEIGHT, NAME_CARD = ("13,500 LB CAPACITY", "≈ 4 RAV4s", "20,000 LB PER AXLE", "BRIDGE FORMULA", "DRAG + WEAR", "RIDE SPRING", "LIFT SPRING", "8.5 IN LIFT", "LIFT AXLE")
SUBLINES = {CAPACITY: "HENDRICKSON EXS13", FOUR: "3,370 LB EACH", FORMULA: "W = 500 [LN/(N−1) + 12N + 36]", HEIGHT: "HENDRICKSON EXS13 · ±1 IN"}
SHOTS = [
    shot(HOOK, 0.0, open_cam(), CAPACITY, push=0.0, subject="truck", close=False, card_to=(1, "why")),
    shot("A2-dive", (1, "in"), look("cut", (0.0, -0.94, 0.62), 24, 6, 1.95, 0.08), subject="wheel", push=0.0, to=dict(aim=(-0.08, -0.80, 0.66), az=-50, el=6, width=1.32, lift=0.09)),
    shot("B1-drop", (2,), look("cut", (-0.23, -0.62, 0.60), -16, 4, 1.96, 0.095), part="beam", push=0.04),
    shot("B2-loaded", (2, "loaded", 1, -0.06), look("cut", (-0.105, -0.80, 0.56), -46, 7, 1.50, 0.10), subject="wheel", push=0.05),
    shot("B3-share", (2, "carries"), look("cut", (-0.31, -0.98, 0.56), -13, 7, 1.86, 0.10), subject="wheel", push=0.05),
    shot("C1-13500", (3,), look("cut", (-0.655, -1.045, 0.62), -43, 6, 1.24, 0.10), CAPACITY, subject="gauge", push=0.06),
    shot("C2-rav4", (3, "about"), look("stage", (0.20, -1.90, 1.20), -8, 17, 11.0, 0.062), FOUR, subject="rav4", push=0.04),
    shot("D1-limit", (4,), look("stage", (0.03, 0.0, 0.84), -14, 6, 1.76, 0.07), subject="weight bar", push=0.05),
    shot("D2-20000", (4, "20,000"), look("stage", (-0.36, -0.10, 0.86), 17, 5, 1.14, 0.010), LIMIT, subject="weight bar", push=0.06),
    shot("D3-bridge", (4, "the"), look("stage", (0.0, 0.0, 1.22), -19, 8, 2.70, 0.088), FORMULA, subject="bridge diagram", push=0.05, card_to=(5,)),
    shot("D4-spacing", (4, "legal"), look("stage", (0.03, 0.0, 1.22), 17, 5, 2.68, 0.092), subject="bridge diagram", push=0.05),
    shot("E1-drops", (5,), look("cut", (-0.40, -0.70, 0.66), -42, 9, 2.10, 0.09), part="beam", push=0.05),
    shot("E2-spread", (5, "the"), look("cut", (-0.95, -0.40, 0.42), 40, 22, 3.00, 0.08), subject="wheel", push=0.05),
    shot("E3-span", (5, "and"), look("stage", (0.15, 0.0, 1.15), 34, 10, 2.40, 0.095), subject="bridge diagram", push=0.06),
    shot("F1-empty", (6,), look("cut", (-0.09, -0.82, 0.58), -38, 7, 1.54, 0.10), subject="wheel", push=0.05),
    shot("F2-drag", (6, "extra"), look("road", (0.40, -1.24, 0.44), 20, 5, 1.86, 0.08), DRAG, subject="wheel", push=0.05, card_to=(7,)),
    shot("F3-wear", (6, "burning"), look("stage", (0.0, -0.10, 0.52), -8, 9, 1.44, 0.08), subject="tread", push=0.05),
    shot("G1-bigtire", (7,), look("stage", (0.05, 0.0, 0.87), -10, 5, 2.34, 0.052), LIMIT, subject="tire", push=0.04),
    shot("G2-notire", (7, "not", 1, -0.10), look("stage", (0.06, -0.10, 0.92), 34, 5, 2.62, 0.045), subject="weight bar", push=0.03),
    shot("G3-takeoff", (7, "take"), look("cut", (-0.42, -0.80, 0.64), -40, 7, 2.02, 0.08), subject="wheel", push=0.05),
    shot("H1-airlift", (8,), look("cut", (-0.585, -0.47, 0.915), -14, 6, 0.60, 0.05), subject="valve", push=0.06),
    shot("H2-vent", (8, "ride"), look("cut", (0.0, -0.4025, 0.655), -72, 4, 0.54, 0.05), part="ride spring", push=0.05),
    shot("H3-ridestamp", (8, "that's"), look("cut", (0.0, -0.4025, 0.640), -106, 5, 0.50, 0.05), RIDE, part="ride spring", push=0.06),
    shot("H4-fill", (8, "lift", 2), look("cut", (-1.40, -0.4025, 0.625), -30, 3, 0.46, 0.05), part="lift spring", push=0.05),
    shot("H5-liftstamp", (8, "that's", 2), look("cut", (-1.40, -0.4025, 0.620), 16, 6, 0.40, 0.05), LIFT, part="lift spring", push=0.06),
    shot("I1-pivot", (9,), look("cut", (-0.94, -0.45, 0.60), -22, 5, 1.78, 0.08), part="beam", push=0.05),
    shot("I2-rise", (9, "and"), look("cut", (0.0, -0.96, 0.34), -48, 4, 1.24, 0.08), subject="wheel", push=0.05),
    shot("I3-clear", (9, "clear"), look("cut", (-0.08, -0.98, 0.50), -18, 5, 2.18, 0.033), HEIGHT, subject="wheel", push=0.03),
    shot("J1-name", (10,), look("cut", (-0.87, -0.62, 0.62), -52, 9, 2.72, 0.05), NAME_CARD, part="lift axle", push=0.05, card_to=(10, "because")),
    shot("J2-why", (10, "so"), open_cam(), subject="truck", push=0.03, close=False),
    shot("J3-loaded", (10, "because"), look("road", (-1.10, -0.60, 1.05), 44, 8, 4.05, 0.04, 0.0, 1.5), subject="wheel", push=0.05),
    shot(LOOP, (10, "and"), open_cam(), push=0.0, subject="truck", close=False),
]
CARDS = [(s["card"], s["card_at"], s["card_to"] or nxt["cue"]) for s, nxt in zip(SHOTS, SHOTS[1:]) if s["card"]]
CAPTION_LOW = tuple(s["label"] for s in SHOTS)
SET_OF = {s: "stage" for s in ("C2-rav4", "D1-limit", "D2-20000", "D3-bridge", "D4-spacing", "E3-span", "F3-wear", "G1-bigtire", "G2-notire")} | {s: "road" for s in (HOOK, "F2-drag", "J2-why", "J3-loaded", LOOP)}


# ---------------------------------------------------------------- what is in each picture: the one list the renderer and the test both read

_FAR = ("Lift wheel R", "Drive wheel 1R", "Drive wheel 2R")
_CUT = (*sim.BENCH, *sim.SAWN_WHEEL, *_FAR)
_DRIVES = ("Drive axles", "Drive springs", "Spring cups", "Drive wheel 1R", "Drive wheel 2R")
_AIR = (*sim.FILL, *sim.VENT)
_NEAR_PATCHES = tuple(f"Patch {i}" for i in (1, 2, 5, 6, 9, 10))  # (under the wheels that are there: the near drive wheels are left off the cutaway)
_WEIGH = ("Garage", *sim.BAR)
MANIFEST = {
    HOOK: sim.TRUCK,
    "A2-dive": (*_CUT, *sim.FRONT_WHEEL, "Lift wheel L"),
    "B1-drop": (*_CUT, *sim.LOAD[:3]),
    "B2-loaded": (*_CUT, *sim.LOAD[:3]),
    "B3-share": (*_CUT, *sim.LOAD[:4], *_NEAR_PATCHES, *sim.DIAL),
    "C1-13500": (*_CUT, *_NEAR_PATCHES, *sim.DIAL),
    "C2-rav4": ("Garage", *sim.DIAL, "Scale deck", *(f"Car {i + 1}" for i in range(4))),
    "D1-limit": (*_WEIGH, *sim.MODEL, *sim.LOAD[:2]), "D2-20000": (*_WEIGH, *sim.MODEL),
    "D3-bridge": tuple(n for n in sim.BRIDGE if n != "Count 4"), "D4-spacing": sim.BRIDGE,  # (the film's own truck, small, on a bridge)
    "E1-drops": (*_CUT, *sim.LOAD[:4]),
    "E2-spread": (*sim.BENCH, *_FAR, "Lift wheel L", "Drive wheel 1L", "Drive wheel 2L", *sim.LOAD, *sim.PATCHES),
    "E3-span": (*sim.BRIDGE, "Cargo", "L more"),
    "F1-empty": (*_CUT, *sim.LOAD[:3]),
    "F2-drag": (*sim.TRUCK, "Drag"),
    "F3-wear": ("Garage", "Fuel frame", "Fuel back", "Fuel ticks", "Fuel pump", "Fuel fill", "Wear tyre", "Wear line", "Tyre stand"),
    "G1-bigtire": (*_WEIGH, "Big tyre"), "G2-notire": (*_WEIGH, "Big tyre"),
    "G3-takeoff": (*_CUT, *sim.LOAD[:3], *sim.BAR, "Bar over"),
    "H1-airlift": (*_CUT, *_AIR), "H2-vent": (*_CUT, *sim.VENT), "H3-ridestamp": _CUT, "H4-fill": (*_CUT, *sim.FILL), "H5-liftstamp": _CUT,
    "I1-pivot": (*_CUT, "Arc arrow"), "I2-rise": (*_CUT, *sim.GAP_LINE), "I3-clear": (*_CUT, *sim.GAP_LINE),
    "J1-name": tuple(n for n in _CUT if n not in _DRIVES),  # (the one axle by itself as its name is said)
    "J2-why": sim.TRUCK,
    "J3-loaded": (*sim.TRUCK, "Cargo", *(f"Load {i + 1}" for i in range(len(sim.CARGO_AT)))),
    LOOP: sim.TRUCK,
}


# ---------------------------------------------------------------- one frame

_c = lambda x, y, z: tuple(round(float(v), 5) for v in station("cut", (x, y, z)))  # noqa: E731
_s = lambda x, y, z: tuple(round(float(v), 5) for v in station("stage", (x, y, z)))  # noqa: E731
_r = math.radians
DIALS = {"B3-share": (_c(-0.88, -1.16, 0.66), 0.250, _r(-32)), "C1-13500": (_c(-0.88, -1.16, 0.66), 0.250, _r(-32)), "C2-rav4": (_s(0.12, 2.05, 2.72), 1.10, _r(-8))}
BARS = {"D1-limit": (_s(-0.42, -0.10, 0), _r(-6), 1.0), "D2-20000": (_s(-0.42, -0.10, 0), _r(-6), 1.0), "G1-bigtire": (_s(-0.74, -0.42, 0), _r(-4), 1.0), "G2-notire": (_s(-0.74, -0.42, 0), _r(-4), 1.0), "G3-takeoff": (_c(-1.36, -1.08, 0), _r(-36), 0.78)}
MODEL_AT = (_s(0.31, 0.12, 0), _r(-34))
BIG_AT = (_s(0.36, 0.34, 0), _r(64))
REST = dict(load=0.0, gap=G.LIFT_IN, sway=0.0, ride_p=0.0, lift_p=1.0, spool=1.0, fill=0.0, vent=0.0, flow=0.0, patches=0.0, gauge=0.0, cars=0.0, bar=0.0, press=0.0, axles=3, feet=20.0, legal=51000.0, extra=0.0, fuel=1.0, wear=0.0, big=1.0, ghost=0.0, front=0.0, drag=0.0,
            sweep=0.0, measure=False, travel=0.0, roll=0.0, spin=0.0, dial=None, dial_foot=0.0, bar_at=None, model_at=MODEL_AT, big_at=BIG_AT)
ACTS = ("load", "gap", "sway", "arc", "ride_p", "lift_p", "spool", "fill", "vent", "patches", "gauge", "cars", "bar", "press", "axles", "feet", "legal", "extra", "fuel", "wear", "big", "ghost", "front", "drag", "sweep", "travel", "roll", "spin")
# (numbers in every frame's record, checked against the timeline by the assembly.) load: the arrows on the frame; gap: inches under the tyres; sway: the raised wheels' own, inches; arc: the beam's angle, degrees;
# ride_p, lift_p: the springs' air, 0..1; spool: the valve's, 0 rides, 1 lifts; fill, vent: how far each stream of air has got; gauge: pounds; bar: of the 20,000 lb cap; press: the arrows on the model axle; feet, axles, legal: the bridge formula's
# L, N and W; extra: how much of the span the lift axle adds is lit; fuel, wear: what is left, what is gone; big: the tyre's size; ghost: how far the axle has faded; front: how much of the near wheel's front half is still there; drag: the arrow; travel: metres of road

WITH_AXLE, WITHOUT = 0.86, 1.15  # of the cap: what the weight bar shows with the extra axle down and without it (a sketch, no figure)
LOAD_COMING = 0.45  # how much of the load is on the frame before the word "Loaded" (under half: the event is the word's)
FLOW = 0.40  # metres a second the air's arrows move on: under 0.3 of the way from one to the next in a frame


def _keys(t, *pairs):
    """Eased from one value to the next at the times given."""
    out = pairs[0][1]
    for (a, x), (b, y) in zip(pairs, pairs[1:]):
        if t >= a:
            out = x + (y - x) * ease((t - a) / max(b - a, 1e-6))
    return out


def _set_state(label, t, t0, t1) -> dict:
    """What has happened by film second t in this shot."""
    s = dict(REST, set=SET_OF.get(label, "cut"), show=MANIFEST[label], dial=DIALS.get(label), bar_at=BARS.get(label), load_at="both" if label == "E2-spread" else "near")
    s["dial_foot"] = -G.SLAB[4] if s["set"] == "cut" else G.SCALE_TOP  # (on the sawn road, on the weighbridge)
    n = t - t0

    def go(line, word, k=1, lead=-0.05, over=0.35):
        return ease((t - word_at(line, word, k) - lead) / over)

    def down(line, word, over=0.62):
        """The valve lets the lift springs go and feeds the ride springs; the beam swings down and the tyres settle."""
        a = word_at(line, word) - 0.06
        s.update(spool=1 - ease((t - a + 0.10) / 0.12), ride_p=ease((t - a) / over), lift_p=1 - ease((t - a) / over))
        x = max(0.0, min(1.0, (t - a) / over))
        s["gap"] = G.LIFT_IN * (1 - x * x * (3 - 2 * x))

    def rolling(clock):
        s.update(travel=road_speed() * clock, roll=-math.degrees(road_speed() * clock / G.R))

    low = dict(gap=0.0, ride_p=1.0, lift_p=0.0, spool=0.0)
    if label in (HOOK, "J2-why"):
        rolling(clock_of(label, t))
        s["sway"] = sway(t)
    elif label == "A2-dive":
        s["front"] = 1 - ease((t - t0 - 0.62) / 0.42)
        s["spin"] = sim.UP_DEG  # (the whole wheel's holes stand where its two halves have them)
    elif label == "B1-drop":  # (the load comes on from "not when it's", so that the picture is never still, and presses in full at "Loaded", in the next shot)
        a = word_at(2, "not") - 0.05
        s["load"] = LOAD_COMING * (1 - (1 - min(1.0, max(0.0, (t - a) / (t1 - a)))) ** 1.7)  # (there to be seen from the word on, not a dot for a third of a second)
    elif label == "B2-loaded":
        s["load"] = LOAD_COMING + (1 - LOAD_COMING) * go(2, "loaded", 1, 0.0, 0.72)  # (it presses until the beam lets go)
        down(2, "drops")
    elif label in ("B3-share", "C1-13500"):
        a, b = word_at(2, "carries"), word_at(3, "pounds") + 0.06
        s.update(low, load=1.0, patches=ease((t - a) / 0.26), gauge=sim.CAPACITY * ease((t - a) / (b - a)))
    elif label == "C2-rav4":
        a = word_at(3, "four") - 0.06
        k = sum(max(0.0, min(1.0, (t - a - 0.30 * i) / 0.26)) for i in range(4))
        s.update(cars=k, gauge=sim.RAV4 * (math.floor(k) + ease(k % 1.0)))
    elif label in ("D1-limit", "D2-20000"):
        s["bar"] = s["press"] = _keys(t, (word_at(4, "on") - 0.05, 0.0), (word_at(4, "carry") + 0.06, 0.52), (word_at(4, "20,000") + 0.20, 1.0))
    elif label in ("D3-bridge", "D4-spacing"):
        a = word_at(4, "bridge")
        n4, far = go(4, "count", 1, 0.0, 0.34), go(4, "spacing", 1, 0.0, 0.34)
        s.update(feet=20.0 * ease((t - a + 0.10) / 0.50) + 5.0 * far, axles=4 if n4 > 0.5 else 3, gap=G.LIFT_IN * (1 - n4), ride_p=n4, lift_p=1 - n4)
        s["legal"] = 51000.0 * ease((t - a) / 0.60) + n4 * (sim.bridge_formula(20, 4) - 51000.0) + far * (58500.0 - sim.bridge_formula(20, 4))
    elif label == "E1-drops":
        s["load"] = ease((t - t0 - 0.10) / 0.40)
        down(5, "drops")
    elif label == "E2-spread":
        s.update(low, load=1.0, patches=1.0, spread=go(5, "spreads", 1, 0.0, 0.30))
    elif label == "E3-span":
        s.update(low, load=1.0, axles=4, feet=25.0, legal=58500.0, extra=go(5, "longer", 1, 0.0, 0.40))  # (as D4 left it: nothing on the board runs back)
    elif label == "F1-empty":
        s.update(low, load=1 - go(6, "empty", 1, 0.0, 0.30))
    elif label == "F2-drag":
        rolling(n - 3.0)
        s.update(low, spin=s["roll"], drag=go(6, "drag", 1, -0.02, 0.30))
    elif label == "F3-wear":
        a, b = word_at(6, "burning"), word_end(6, "fuel")
        s.update(fuel=1 - 0.62 * ease((t - a) / (b + 0.20 - a)), wear=ease((t - word_at(6, "wearing")) / (word_end(6, "tires") - 0.12 - word_at(6, "wearing"))))
    elif label in ("G1-bigtire", "G2-notire"):
        s.update(bar=1.0, big=1.0 + 0.62 * ease((t - word_at(7, "bigger")) / 0.62) + (0.25 * ease((t - t0) / (t1 - t0 - 0.10)) if label == "G2-notire" else 0.0))  # (bigger still, and the bar stays where it was)
    elif label == "G3-takeoff":
        off, on = word_at(7, "off") - 0.02, word_at(7, "need") - 0.02
        s.update(low, load=1.0, ghost=ease((t - off) / 0.24) - ease((t - on) / 0.14), bar=_keys(t, (off + 0.10, WITH_AXLE), (off + 0.36, WITHOUT), (on, WITHOUT), (on + 0.26, WITH_AXLE)))
    elif label == "H1-airlift":
        a = word_at(8, "air") - 0.02
        s.update(low, spool=ease((t - a) / 0.16), fill=ease((t - a - 0.10) / 0.50), vent=ease((t - a - 0.10) / 0.50))
    elif label == "H2-vent":
        s.update(low, spool=1.0, vent=1.0, ride_p=1 - ease((t - word_at(8, "vent") + 0.10) / 0.42))
    elif label == "H3-ridestamp":
        s.update(low, spool=1.0, ride_p=0.0)
    elif label == "H4-fill":
        s.update(low, spool=1.0, ride_p=0.0, fill=1.0, lift_p=ease((t - word_at(8, "fill") + 0.10) / 0.42))
    elif label == "H5-liftstamp":
        s.update(low, spool=1.0, ride_p=0.0, lift_p=1.0)
    elif label == "I1-pivot":
        k = ease((t - word_at(9, "pivots") + 0.02) / 0.95)
        s.update(gap=sim.gap_in(sim.UP_DEG * k), sweep=8.0 + 54.0 * k if k > 0 else 0.0)
    elif label == "I2-rise":
        a, b = word_at(9, "rise") - 0.02, word_end(9, "inches") - 0.16
        s.update(gap=G.LIFT_IN * ease((t - a) / (b - a)), measure=True)
    elif label == "I3-clear":
        s["measure"] = True
    elif label == "J3-loaded":
        rolling(clock_of(label, t))
        s.update(low, spin=s["roll"], load=1.0)
    elif label == LOOP:
        c, a = clock_of(label, t), word_at(10, "empty") - 0.02 - film_seconds()
        rolling(c)
        x = max(0.0, min(1.0, (c - a) / LOOP_LIFT_S))
        k = x * x * (3 - 2 * x)
        s.update(gap=G.LIFT_IN * k, ride_p=1 - ease((c - a) / 0.6), lift_p=ease((c - a) / 0.6), spool=ease((c - a) / 0.14), sway=sway(t) * k, spin=coast(c, a + 0.10))
    s["flow"] = FLOW * n
    return s


LOOP_LIFT_S = 1.40  # the beam swings back up in the last shot
COAST_S = 1.55  # and the wheel, off the road, turns on for this long: it stands still well before the first frame


def coast(c, off) -> float:
    """Degrees the lift wheel still has to turn at c seconds before the seam (c below 0): it rolls until it leaves the road at `off`, runs down
    evenly over COAST_S and ends where frame 0 has it."""
    rate = math.degrees(road_speed() / G.R)
    x = (c - off) / COAST_S
    return rate * (COAST_S / 2 + off - c) if x < 0 else rate * COAST_S * (1 - min(x, 1.0)) ** 2 / 2


_open_height = None


def sway(t) -> float:
    """The raised wheels' own slow sway, inches: BOB of the picture's height at their distance in the first shot."""
    global _open_height
    if _open_height is None:
        cam = open_cam()
        eye = np.array(cam["loc"])
        way = np.subtract(cam["target"], eye)
        d = (station("road", (0.0, -G.OUTER_X, G.AXLE_Z)) - eye) @ way / np.linalg.norm(way)
        _open_height = float(d) * 36 / cam["lens"] * 16 / 9
    return BOB * _open_height / G.IN * bob(t)


def beside(f, g, segs=None) -> tuple:
    """(frame, shot's index) that motion blur reads for g = f - 1 or f + 1: this shot's own motion run on past its cut, and the film's
    last frame beside its first (they are one motion: loop_seam)."""
    segs = segs or segments()
    n = frame_count()
    if not 0 <= g < n:
        return g % n, None
    return g, next(s["index"] for s in reversed(segs) if s["t0"] <= f / FPS + 1e-9)


ARRIVES = ("C2-rav4",)  # its subject comes in piece by piece


def settled(label) -> dict:
    """A shot's last frame: where what arrives in it stands in the end."""
    return frame_state(math.ceil(next(s["t1"] for s in segments() if s["label"] == label) * FPS - 1e-9) - 1)


def _moving_cam(sh, u):
    """The dive's camera: from its first view to its last (both looks), eased."""
    a, b, k = DIVE_FROM, sh["to"], ease(u / 0.80)
    m = {q: (np.asarray(a[q]) * (1 - k) + np.asarray(b[q]) * k) for q in ("aim", "az", "el", "width", "lift")}
    return look("cut", tuple(m["aim"]), float(m["az"]), float(m["el"]), float(m["width"]), float(m["lift"]))


DIVE_FROM = dict(aim=(0.0, -0.94, 0.62), az=24, el=6, width=1.95, lift=0.08)


def frame_state(f, segs=None, shot_index=None):
    """The film at frame f; shot_index holds a shot on past its own cut (its state is a closed form of time)."""
    segs = segs or segments()
    t = f / FPS
    seg = segs[shot_index] if shot_index is not None else next(s for s in reversed(segs) if s["t0"] <= t + 1e-9)
    sh, label = seg["shot"], seg["label"]
    t0, t1 = seg["t0"], seg["t1"]
    u = (t - t0) / (t1 - t0)
    st = _set_state(label, t, t0, t1)
    st["arc"] = sim.arc_for(st["gap"] + st["sway"])
    st.setdefault("spread", 1.0)
    clock = round(clock_of(label, t), 6)
    if label in (HOOK, LOOP):
        cam = opening(clock, segs[-1]["t1"] - segs[-1]["t0"], segs[0]["t1"] - segs[0]["t0"])
    elif sh["to"]:
        cam = _moving_cam(sh, u)
    else:
        cam = dict(sh["cam"])
        cam["lens"] = round(cam["lens"] * (1 + sh["push"] * u), 5)
    if st["set"] == "road":  # (the lens rides along)
        cam.update({k: (cam[k][0], round(cam[k][1] + st["travel"], 6), cam[k][2]) for k in ("loc", "target")})
    st.update(frame=f, clock=clock, segment=label, t=t, film_t=t, u=u, cam=cam, part=sh["part"], subject=(sh["subject"] or sh["part"]["name"],),
              card=None, card_age=0.0, fx=_fx(segs, seg["index"], f))
    for c in cards():
        if c["t0"] - 1e-9 <= t < c["t1"] - 1e-9 and shot_index is None:
            st.update(card=c["text"], card_age=t - c["t0"])
    st["events"] = events(st)
    return st


def events(st) -> dict:
    """Plain facts that flip when the thing said happens, read off the pose's own numbers."""
    return dict(drop=st["gap"] < 0.80 * G.LIFT_IN, down=st["gap"] < 0.02, raised=st["gap"] > G.LIFT_IN - 0.02, arc=st["arc"] > 1.0, gap=st["gap"] > 0.5, loaded=st["load"] > 0.5, load_on_axle=st["load"] > 0.5 and st["patches"] > 0.5, full=st["gauge"] >= sim.CAPACITY - 1,
                four_cars=st["cars"] >= 3.98, filling=st["bar"] > 0.52, at_cap=abs(st["bar"] - 1.0) < 1e-6, over=st["bar"] > 1.05, four_axles=st["axles"] == 4, longer=st["feet"] > 24.9, extended=st["extra"] > 0.5, spread=st["spread"] > 0.5, drag=st["drag"] > 0.5, burning=st["fuel"] < 0.85, worn=st["wear"] > 0.12,
                swollen=st["big"] > 1.30, off=st["ghost"] > 0.5, shifted=st["spool"] > 0.5, ride_p=st["ride_p"] < 0.5, lift_p=st["lift_p"] > 0.5)


# ---------------------------------------------------------------- gates

PARTS = ["ride spring", "lift spring", "lift axle"]
PAYOFF = ["lift axle"]
HIDDEN = ("spring", "lift", "axle", "beam", "pivot", "bridge", "bellows")  # not in the first line
SECONDS = (55.0, 60.0)


STILL_MAX = 8  # frames: a third of a second


def longest_still(lo, hi) -> int:
    """The longest run of frames in these film seconds on which nothing in the picture moves (a camera's push does not count)."""
    rows, run, best = [frame_state(f) for f in range(math.ceil(lo * FPS), math.floor(hi * FPS) + 1)], 0, 0
    for a, b in zip(rows, rows[1:]):
        run = run + 1 if a["segment"] == b["segment"] and all(a[k] == b[k] for k in ACTS) else 0
        best = max(best, run)
    return best


def first_twist() -> dict:
    """The second line, which turns the first one over, starts 4.0 to 6.0 s in: measured on the recording, never on the estimate. The picture turns
    over with it: something in it moves all through those two seconds."""
    t, (lo, hi) = line_starts()[1], FIRST_TWIST_WINDOW
    problems = [] if lo <= t <= hi else [f"the first twist starts at {t:.3f} s, outside {lo:g}-{hi:g} s"]
    still = longest_still(lo, hi)
    if still > STILL_MAX:
        problems.append(f"the picture stands still for {still} frames of the first twist (at most {STILL_MAX})")
    if estimated():
        problems.append("no recording: the twist's time is only an estimate")
    return dict(status="FAIL" if problems else "PASS", problems=problems, line_2_starts=t, loaded_at=round(word_at(2, "loaded"), 3), drops_at=round(word_at(2, "drops"), 3), still_frames=still, measured=measured())


def new_info() -> dict:
    """How much of 4 to 10 s the twist and its number cover (lines 2 and 3, first word to last)."""
    lo, hi = INFO_WINDOW
    share = sum(max(0.0, min(words(i)[-1]["end"], hi) - max(words(i)[0]["start"], lo)) for i in INFO_LINES) / (hi - lo)
    problems = [] if share >= INFO_MIN_SHARE else [f"new information fills {share:.0%} of {lo:g}-{hi:g} s (at least {INFO_MIN_SHARE:.0%})"]
    return dict(status="FAIL" if problems else "PASS", problems=problems, share=round(share, 3), measured=measured())


def pace(segs=None):
    from benchmarks.hook_gate import length_rule, opening_rule, script_rule

    segs = segs or segments()
    lines = [b["narration_en"] for b in _audio()["beats"]]
    seconds, starts = total_seconds(), line_starts()
    script = script_rule(lines, PAYOFF, PARTS, starts, seconds)
    problems = opening_rule(segs, starts[1]) + length_rule(seconds) + script["problems"]
    if not SECONDS[0] <= seconds <= SECONDS[1]:
        problems.append(f"{seconds:.1f} s, outside {SECONDS[0]:g}-{SECONDS[1]:g} s")
    if any(c in line for line in lines for c in "\u2014\u2013"):
        problems.append("a dash in the narration (it would be burned into the captions)")
    if any(re.search(rf"\b{w}", lines[0].lower()) for w in HIDDEN):
        problems.append("the first line gives a part away")
    if any("lift axle" in line.lower() for line in lines[:-1]) or any("LIFT AXLE" in c["text"] and c["t0"] < at((10,)) - 1e-9 for c in cards()):
        problems.append("the name comes before the last line")
    problems += [f"line {i}: a comma right after its first word" for i, line in enumerate(lines, 1) if line.split()[0].endswith(",") and line.split()[0] != "Empty,"]
    cuts = 60 * len(segs) / seconds
    n = sum(len(line.split()) for line in lines)
    wpm = 60 * n / seconds
    if not 150 <= wpm <= 215 or cuts < 18:
        problems.append(f"pace: {wpm:.0f} words and {cuts:.0f} cuts a minute")
    problems += [f"{s['label']} lasts {s['t1'] - s['t0']:.2f} s" for s in segs if not 0.9 <= s["t1"] - s["t0"] <= 3.6]
    close = sum(s["t1"] - s["t0"] for s in segs if s["shot"]["close"]) / seconds
    if close < 0.65:
        problems.append(f"close-ups fill {close:.0%} of the film (at least 65 %)")
    return dict(status="FAIL" if problems else "PASS", problems=problems, script=script, shots=len(segs), cuts_per_min=round(cuts, 1), words=n, wpm=round(wpm, 1),
                payoff_at=round(word_at(10, "lift") / seconds, 3), seconds=seconds, closeup_share=round(close, 3), words_from="the plan's estimate" if estimated() else "the recording")


def scene_alignment(segs=None):
    segs = segs or segments()
    problems = [f"wrong shot for line {i}" for i, t in enumerate(line_starts(), 1)
                if not any(i in s["lines"] and s["t0"] <= t + 0.06 < s["t1"] for s in segs)]
    return dict(status="FAIL" if problems else "PASS", problems=problems)


GAP_MIN_PX = 58  # 3 % of the picture's height


def light_under_the_wheel(st) -> float:
    """Pixels between the raised near tyre's foot and the road right under it."""
    from .lift_axle_say_show import project

    V = sim.group_points(st, "wheel")
    foot = V[np.argmin(V[:, 2])]
    px, _ = project(st["cam"], [foot, (foot[0], foot[1], 0.0)])
    return float(px[1, 1] - px[0, 1])


def real_truck_first() -> dict:
    """Frame 0 is the real truck on its road, wide, its raised wheel standing still over the road with daylight under it; the cutaway comes second."""
    a, b, st = SHOTS[0], SHOTS[1], frame_state(0)
    light = light_under_the_wheel(st)
    problems = [] if light >= GAP_MIN_PX else [f"only {light:.0f} px of daylight under the raised wheel (at least {GAP_MIN_PX})"]
    if a["subject"] != "truck" or a["close"] or st["set"] != "road" or not {"Cab paint", "Container", "Lift wheel L", "Road scenery"} <= set(st["show"]):
        problems.append("the film does not open on the whole truck on its road")
    if st["gap"] != G.LIFT_IN or frame_state(1)["spin"] != st["spin"]:
        problems.append("the wheel is not hanging still at frame 0")
    if st["card"] != CAPACITY:
        problems.append("no card at frame 0")
    if SET_OF.get(b["label"], "cut") != "cut" or not b["close"]:
        problems.append("the second shot is not the cutaway")
    return dict(status="FAIL" if problems else "PASS", problems=problems, light_px=round(light, 1))


def manifest_check(frames=None) -> dict:
    """Every shot's list of parts is declared, and what the pose puts in the picture is that list: nothing more on any frame, and nothing on
    it that never comes. The renderer hides whatever is not in the pose."""
    problems, seen = [], {}
    for s in SHOTS:
        if not MANIFEST.get(s["label"]):
            problems.append(f"{s['label']} declares no parts")
    if set(MANIFEST) != {s["label"] for s in SHOTS}:
        problems.append("the table and the shots differ")
    known = set(sim.PARTS) | set(sim.SCENERY)
    problems += [f"{k}: unknown parts {sorted(set(v) - known)}" for k, v in MANIFEST.items() if set(v) - known]
    problems += [f"{k}: a part twice" for k, v in MANIFEST.items() if len(set(v)) != len(v)]
    for f in frames or range(frame_count()):
        st = frame_state(f)
        there = set(sim.pose(st))
        seen.setdefault(st["segment"], set()).update(there)
        extra = there - set(MANIFEST[st["segment"]])
        if extra:
            problems.append(f"frame {f} ({st['segment']}): not declared {sorted(extra)}")
    if frames is None:
        problems += [f"{k}: declared but never there {sorted(set(MANIFEST[k]) - v)}" for k, v in seen.items() if set(MANIFEST[k]) - v]
    return dict(status="FAIL" if problems else "PASS", problems=problems[:20], shots=len(MANIFEST), parts={k: len(v) for k, v in MANIFEST.items()})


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

    def holds(key, value):
        return lambda a: all(abs(r[key] - value) < 1e-9 for r in a)

    def falls(key):
        return lambda a: a[0][key] > a[-1][key] + 1e-6 and all(y[key] <= x[key] + 1e-9 for x, y in zip(a, a[1:]))

    def rises(key):
        return lambda a: a[0][key] < a[-1][key] - 1e-6 and all(y[key] >= x[key] - 1e-9 for x, y in zip(a, a[1:]))

    def ends(key, value, eps=1e-6):
        return lambda a: abs(a[-1][key] - value) <= eps

    def has(*names):
        return lambda a: all(set(names) <= set(sim.pose(a[len(a) // 2])) for _ in (0,))

    still = lambda a: len({r["travel"] for r in a}) == 1  # noqa: E731
    moves = lambda a: float(np.diff([r["travel"] for r in a]).min()) > 0  # noqa: E731
    hung = all_of(holds("gap", G.LIFT_IN), holds("lift_p", 1.0), holds("ride_p", 0.0))
    hangs_still = lambda a: len({r["spin"] for r in a}) == 1  # noqa: E731

    def over_then_back(a):
        b = [r["bar"] for r in a]
        g = [r["ghost"] for r in a]
        return b[0] < 1 and max(b) > 1.1 and b[-1] < 1 and max(g) > 0.95 and g[0] == g[-1] == 0 and "Bar over" in sim.pose(a[int(np.argmax(b))])

    def back_to_the_start(a):
        """Down and empty, then up; the last frame is one before frame 0's own state."""
        o = by[HOOK][0]
        return a[0]["gap"] == 0 and a[-1]["gap"] == o["gap"] and abs(a[-1]["arc"] - o["arc"]) < 0.02 and a[-1]["spin"] == o["spin"] and a[-1]["lift_p"] == o["lift_p"] and a[-1]["ride_p"] == o["ride_p"] and not any(r["card"] for r in a)

    slow = lambda a: float(np.diff([r["travel"] for r in a]).max()) * FPS <= 15 * MPH + 1e-9  # noqa: E731
    for label, what, ok in [
        (HOOK, "the real truck rolling, its wheels hanging still, the card on", all_of(moves, hung, hangs_still, lambda a: a[0]["card"] == CAPACITY)),
        ("A2-dive", "the wheel's front half going away", all_of(falls("front"), ends("front", 0.0), hung)), ("B1-drop", "the load coming on while the wheel still hangs", all_of(hung, still, rises("load"), has("Load 1"), lambda a: a[-1]["load"] < 0.5)),
        ("B2-loaded", "the load coming on, then the beam down and the tyres on the road", all_of(ev("loaded"), ev("drop"), ev("down"), falls("gap"), still)), ("B3-share", "the load going down through the extra axle, the gauge rising", all_of(ev("load_on_axle"), rises("gauge"), has("Patch 1", "Dial needle"))),
        ("C1-13500", "the needle stopping at 13,500", all_of(rises("gauge"), ends("gauge", sim.CAPACITY), ev("full"))), ("C2-rav4", "four cars coming one by one, 13,480 lb on the gauge", all_of(rises("cars"), ends("cars", 4.0), ends("gauge", 4 * sim.RAV4), ev("four_cars"))),
        ("D1-limit", "the load coming onto one axle, the bar rising toward the cap", all_of(rises("bar"), rises("press"), has("Load 1", "Load 2"), ev("filling"), lambda a: a[-1]["bar"] < 1)), ("D2-20000", "the bar stopping at the cap", all_of(rises("bar"), ev("at_cap"))),
        ("D3-bridge", "the truck on three axles, its fourth up, twenty feet, 51,000 lb", all_of(ends("feet", 20.0), ends("legal", 51000.0), holds("axles", 3), hung, has("Container", "Lift wheel L"))),
        ("D4-spacing", "the fourth axle coming down, then five feet more, 58,500 lb", all_of(ev("four_axles"), falls("gap"), ev("down"), ev("longer"), ends("feet", 25.0), ends("legal", 58500.0), rises("legal"), has("Container", "Lift wheel L"))),
        ("E1-drops", "the beam swinging down under load", all_of(ev("drop"), ev("down"), falls("gap"), still, lambda a: a[-1]["load"] == 1)), ("E2-spread", "the load going into more wheels", all_of(ev("spread"), has(*sim.PATCHES), holds("gap", 0.0))),
        ("E3-span", "the loaded truck on four axles, the span its extra one adds lighting up", all_of(ev("extended"), rises("extra"), holds("feet", 25.0), holds("axles", 4), holds("legal", 58500.0), holds("gap", 0.0), holds("load", 1.0), has("Cargo"))), ("F1-empty", "the load gone, the wheel still down", all_of(falls("load"), ends("load", 0.0), holds("gap", 0.0))),
        ("F2-drag", "the empty wheel rolling along, a drag arrow growing against it", all_of(moves, ev("drag"), holds("gap", 0.0), lambda a: a[0]["spin"] > a[-1]["spin"], slow)), ("F3-wear", "the fuel going down, then the tread", all_of(falls("fuel"), rises("wear"), ends("wear", 1.0))),
        ("G1-bigtire", "the tyre growing, the bar at its cap", all_of(ev("swollen"), rises("big"), holds("bar", 1.0))), ("G2-notire", "the tyre bigger still, the bar where it was", all_of(holds("bar", 1.0), rises("big"))), ("G3-takeoff", "the axle gone, the bar over the cap, the axle back", over_then_back),
        ("H1-airlift", "the spool sliding over, air running both ways", all_of(ev("shifted"), rises("fill"), rises("vent"), still)), ("H2-vent", "the ride spring going limp", all_of(ev("ride_p"), falls("ride_p"), ends("ride_p", 0.0), still)), ("H3-ridestamp", "the ride spring by itself, empty", all_of(holds("ride_p", 0.0), holds("gap", 0.0))),
        ("H4-fill", "the lift spring filling", all_of(ev("lift_p"), rises("lift_p"), ends("lift_p", 1.0), still)), ("H5-liftstamp", "the lift spring, full", all_of(holds("lift_p", 1.0), holds("gap", 0.0))),
        ("I1-pivot", "the beam turning up on its hanger", all_of(ev("arc"), rises("arc"), ends("arc", sim.UP_DEG, 1e-4), rises("sweep"), still)), ("I2-rise", "the wheels leaving the road by 8.5 in", all_of(ev("gap"), rises("gap"), ends("gap", G.LIFT_IN), still, lambda a: "Gap line" in sim.pose(a[-1]))),
        ("I3-clear", "the gap measured", all_of(holds("gap", G.LIFT_IN), has(*sim.GAP_LINE))), ("J1-name", "the whole axle, up", hung), ("J2-why", "the opening's truck again", all_of(moves, hung, hangs_still, lambda a: a[0]["set"] == "road")),
        ("J3-loaded", "the loaded truck rolling on its extra axle", all_of(moves, holds("gap", 0.0), holds("load", 1.0), has("Cargo"), lambda a: a[0]["spin"] > a[-1]["spin"])), (LOOP, "the empty truck's axle going back up, at 15 mph at most, into the first frame", all_of(rises("gap"), back_to_the_start, slow)),
    ]:
        if not by.get(label) or not ok(by[label]):
            problems.append(f"{label} does not show {what}")
    return dict(status="FAIL" if problems else "PASS", problems=problems)


def no_strobe(rows=None):
    """What repeats moves on by less than 0.3 of its pitch a frame: the road's dashes and the air's arrows. (A rolling wheel's ten hand holes go by at 0.85 of
    theirs: the renderer blurs those over one whole pitch, so that the wheel cannot seem to turn backward.)"""
    dash = road_speed() / FPS / DASH
    ways = [sim.along(p, 0.0)[2] for p in sim.air_paths()]
    air = max(FLOW / FPS / (w / sim.AIR) for w in ways)
    problems = [f"{k} move on by {v:.2f} of their pitch a frame" for k, v in (("the dashes", dash), ("the air's arrows", air)) if v >= 0.3]
    return dict(status="FAIL" if problems else "PASS", problems=problems, dash=round(dash, 4), air=round(air, 3), mph=round(road_speed() / MPH, 2))


def drift_time(frame, segment):
    return (frame - frame_count() if segment == LOOP else frame) / FPS


def loop_seam():
    """The last frame is one frame before frame 0: the same camera riding along, the road and the wheels one step back, the axle up."""
    from .lift_axle_say_show import project

    a, b, c = frame_state(frame_count() - 1), frame_state(0), frame_state(1)
    problems = []
    rel = [[np.subtract(s["cam"][k], (0, s["travel"], 0)) for k in ("loc", "target")] for s in (a, b)]
    if np.abs(np.subtract(rel[0], rel[1])).max() > 2e-3 or abs(a["cam"]["lens"] / b["cam"]["lens"] - 1) > 0.002:
        problems.append("the camera jumps")
    if a["show"] != b["show"] or any(a[k] != b[k] for k in ACTS if k not in ("travel", "roll", "sway", "arc")) or a["card"]:
        problems.append("the opening's scene is not the last one")
    steps = [[q[k] - p[k] for p, q in ((a, b), (b, c))] for k in ("travel", "roll")]
    if any(abs(x - y) > 1e-6 for x, y in steps):
        problems.append(f"the road moves on by {steps} round the seam")
    wheel = [project(s["cam"], sim.pose(s)["Lift wheel L"][:3, 3] - (0, 0, 0))[0][0] for s in (a, b)]
    shift = float(np.linalg.norm(wheel[0] - wheel[1])) / 2
    if shift >= 1.5:
        problems.append(f"the picture jumps {shift:.2f} px at the 540 px seam")
    return dict(status="FAIL" if problems else "PASS", problems=problems, road_m=[round(v, 4) for v in steps[0]], camera_px=round(shift, 3))


def opening_rows(frames=None) -> list[dict]:
    """The opening frames' records for hook_gate.opening_hook, from the predicted picture (the assembly uses the rendered ones)."""
    from .lift_axle_say_show import box01

    return [{"frame": f, "segment": st["segment"], "parts": [{"subject_box": box01(st, st["subject"][0])}]}
            for f in frames or range(FPS) for st in [frame_state(f)]]


def opening_hook():
    from benchmarks import hook_gate

    return hook_gate.opening_hook(opening_rows(range(int(segments()[0]["t1"] * FPS) + 2)), segments(), line_starts()[1], FPS)


def _frames(s):
    return [f for f in range(math.ceil(s["t0"] * FPS - 1e-9), math.ceil(s["t1"] * FPS - 1e-9)) if f < frame_count()]


def part_closeup():
    from benchmarks import hook_gate

    from .lift_axle_say_show import box01

    shots = []
    for s in segments():
        if s["shot"]["part"]:
            fs = _frames(s)
            fs = sorted({fs[0], fs[len(fs) // 2], fs[-1]} | set(fs[len(fs) // 2:][::6]))
            shots.append({"label": s["label"], "part": s["shot"]["part"]["name"], "boxes": [box01(frame_state(f), s["shot"]["part"]["name"]) for f in fs]})
    return hook_gate.part_closeup(shots)


def caption_clear():
    """The subject of every shot stands above the captions: at least 60 % of its height in the picture is over the band's top."""
    from .lift_axle_say_show import box01

    top, problems, out = 1 - 1160 / 1920, [], {}
    for s in segments():
        name = s["shot"]["subject"] or s["shot"]["part"]["name"]
        fs = _frames(s)
        b = box01(frame_state(fs[int(0.6 * len(fs))]), name)
        lo, hi = max(0.0, b[2]), min(1.0, b[3])
        share = 1.0 if lo >= top else max(0.0, (hi - top) / max(hi - lo, 1e-6))
        out[s["label"]] = round(share, 2)
        if share < 0.60:
            problems.append(f"{s['label']}: only {share:.0%} of the {name} is above the captions")
    return dict(status="FAIL" if problems else "PASS", problems=problems, above=out)


# the marks a shot's sentence points at: its card must not stand on them
CARD_OFF = {"C1-13500": ("Dial", "Sawn tyre"), "C2-rav4": ("Dial",), "D2-20000": ("Bar cap",), "D3-bridge": sim.COUNTS, "D4-spacing": sim.COUNTS, "F2-drag": ("Drag",), "F3-wear": ("Fuel fill", "Wear line"), "G1-bigtire": ("Bar cap", "Bar frame"),
            "H3-ridestamp": ("Ride bellows",), "H5-liftstamp": ("Lift bellows",), "I3-clear": (*sim.GAP_LINE, "Sawn tyre")}


def cards_clear():
    """No card and no small line under one stands on the marks its shot is about (the gauge's face, the cap line, the lamps, the dimension line)."""
    from .lift_axle_overlay import card_boxes
    from .lift_axle_say_show import project

    problems, room = [], {}
    for s in segments():
        for c in cards():
            for f in _frames(s)[::3] if s["label"] in CARD_OFF else ():
                if not c["t0"] <= f / FPS < c["t1"]:
                    continue
                st = frame_state(f)
                P = sim.pose(st)
                for n in CARD_OFF[s["label"]]:
                    if n not in P:
                        continue
                    px, _ = project(st["cam"], sim.verts(n, st) @ P[n][:3, :3].T + P[n][:3, 3])
                    for size, y, wide in card_boxes(c["text"]).values():
                        if px[:, 0].max() > 540 - wide / 2 and px[:, 0].min() < 540 + wide / 2 and px[:, 1].max() > y - 0.40 * size:
                            room[s["label"]] = min(room.get(s["label"], 1e9), round(float(px[:, 1].min() - y - 0.40 * size)))
    problems = [f"{k}: the card stands on the shot's marks by {-v} px" for k, v in room.items() if v < 0]
    return dict(status="FAIL" if problems else "PASS", problems=problems, room_px=room)


def first_second():
    from benchmarks import hook_gate

    return hook_gate.first_second(cards(), first_word_s())


# the moment a shot is looked at: a word and seconds after its start (every other shot: 62 % of the way through)
MOMENTS = {"A2-dive": ("air", 1, 0.25), "B2-loaded": ("drops", 1, 0.22), "B3-share": ("share", 1, 0.10), "C1-13500": ("pounds", 1, 0.10), "C2-rav4": ("rav4s", 1, 0.40), "D1-limit": ("only", 1, 0.10), "D2-20000": ("pounds", 1, 0.0), "D3-bridge": ("ties", 1, 0.0), "D4-spacing": ("spacing", 1, 0.40),
           "E1-drops": ("drops", 1, 0.30), "E2-spread": ("wheels", 1, 0.0), "E3-span": ("span", 1, 0.20), "F1-empty": ("empty", 1, 0.12), "F2-drag": ("drag", 1, 0.40), "F3-wear": ("tires", 1, 0.10), "G1-bigtire": ("axle", 1, 0.0), "G3-takeoff": ("off", 1, 0.40), "H1-airlift": ("lift", 1, 0.10),
           "H2-vent": ("vent", 1, 0.15), "H4-fill": ("fill", 1, 0.25), "I1-pivot": ("up", 1, 0.45), "I2-rise": ("half", 1, 0.20), "J3-loaded": ("needs", 1, 0.0)}


def still_frames():
    """(frame, label): frame 1's picture, each moment something opens, closes or stops, one look at every other shot, the last frame."""
    out = []
    for s in segments():
        fs, m = _frames(s), MOMENTS.get(s["label"])
        f = round((word_at(s["lines"][0], m[0], m[1]) + m[2]) * FPS) if m else fs[int(0.62 * len(fs))]
        f = 0 if s["label"] == HOOK else frame_count() - 1 if s["label"] == LOOP else f
        out.append((min(max(f, fs[0]), fs[-1]), s["label"]))
    return out


def validate():
    return {fn.__name__: fn() for fn in (first_twist, new_info, pace, real_truck_first, opening_hook, first_second, part_closeup, caption_clear, cards_clear, scene_alignment, manifest_check, visible_action, no_strobe, loop_seam)}


if __name__ == "__main__":
    from . import lift_axle_say_show

    checks = validate()
    said = lift_axle_say_show.predict()
    checks["say_show (level A: predicted, visibility not measured)"] = {"status": said["status"], "problems": said["problems"], "claims": len(lift_axle_say_show.CLAIMS)}
    print(json.dumps(checks, indent=2))
    raise SystemExit(any(r["status"] != "PASS" for r in checks.values()))
