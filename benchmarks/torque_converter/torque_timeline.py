"""EP.77. Cuts keyed to the narration's words: Andrew's measured ones once the capture is in the repo, the plan's estimate until then."""

from __future__ import annotations

import functools
import json
import math
import re
from pathlib import Path

import numpy as np

from . import torque_geom as G
from . import torque_sim as sim
from .build_audio import spoken_text

FPS = 24
AUDIO_DIR = Path(__file__).resolve().parents[2] / "examples/episodes/ep77-audio"
REVEAL, LOOP = "I4-reveal", "I5-loop"
TRANS_FRAMES = 3
GAP_S, LEAD_S, TAIL_S = 0.22, 0.06, 0.60  # build_audio's own
CHAR_S, STOP_S, REST_S = 0.0560, 0.04, 0.39  # Andrew, fitted to EP.73's nine recorded lines: seconds a letter, a tightened pause, the rest between lines


def estimated() -> bool:
    """Whether the film still runs on the plan's estimated words (no recording built yet)."""
    return not (AUDIO_DIR / "audio-validation.json").exists()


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
    from benchmarks.torque_converter.build_audio import onset_words, tighten_words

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
    """The k-th time a line says a word: the whole word, or a piece of one as say_show counts them ("lock" in "lock-up", "5" in "2.5")."""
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
                  "reveal": s["label"] == REVEAL} for i, s in enumerate(SHOTS))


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


ease = _ease = sim.ease


def _fx(segs, i: int, f: int) -> dict:
    seg, t = segs[i], f / FPS
    sh = seg["shot"]
    fx = {"flash": 0.0, "trans": None, "draw": []}
    spec = sh.get("circle")
    if spec:
        a = _t(spec[0], seg["t0"], seg["t1"])
        if a <= t < seg["t1"] + 1e-9:
            fx["draw"].append({"kind": "circle", "on": spec[1], "progress": round(_ease((t - a) / 0.32), 5), "age": round(t - a, 4)})
    if i + 1 < len(segs) and sh.get("out"):
        k = int(math.floor(segs[i + 1]["t0"] * FPS - 1e-9)) - f
        if 0 <= k < TRANS_FRAMES:
            fx["trans"] = {"kind": sh["out"], "side": "out", "adjacent": f + k + 1, "amount": round(1.0 - k / TRANS_FRAMES, 5)}
    if i > 0 and segs[i - 1]["shot"].get("out"):
        k = f - int(math.ceil(seg["t0"] * FPS - 1e-9))
        if 0 <= k < TRANS_FRAMES:
            fx["trans"] = {"kind": segs[i - 1]["shot"]["out"], "side": "in", "adjacent": f - k - 1, "amount": round(1.0 - k / TRANS_FRAMES, 5)}
    return fx


# ---------------------------------------------------------------- cameras


def look(station, aim, az, el, width, lift=0.0, roll=0.0, away=2.6):
    """A camera on a station's point (units): az degrees round from straight in front of the cut (positive: toward the gearbox's side), el
    degrees up, its picture width units across at the aim, standing `away` widths off; the aim sits lift of the picture's height above its
    middle (the captions take the lower third)."""
    a, e = math.radians(az), math.radians(el)
    d = np.array([math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)])
    up = np.array([0, 0, 1.0]) - d * d[2]
    k = G.MM * G.SCALE
    at = G.world(station, aim) - up / np.linalg.norm(up) * lift * width * k * 16 / 9
    loc = at + away * width * k * d
    return dict(loc=tuple(round(float(v), 6) for v in loc), target=tuple(round(float(v), 6) for v in at), lens=round(36 * away, 4), fstop=0.0, roll=roll)


def shot(label, cue, cam, card="", part=None, push=0.05, close=None, card_at=None, card_to=None, subject=None, out=None, roll=0.0):
    return dict(label=label, cue=cue, lines=[1 if cue == 0.0 else cue[0]], cam=dict(cam, roll=roll), card=card, card_at=card_at or cue, card_to=card_to, subject=subject,
                part=dict(name=part, groups=[part]) if part else None, out=out, circle=None, push=push, close=bool(part) if close is None else close)


OPEN_AIM, OPEN_AZ, OPEN_W, OPEN_LIFT = (12, 0, 0), -26, 150, 0.085  # (wide enough for the brake that holds the output, at the picture's right)
OPEN_MOVE = dict(push=0.09, turn=5.0, back=0.13, turn_back=-9.0)  # the opening pushes in slowly; the last shot dives to it from a little wider


def opening(tau, before, after):
    """The first shot's camera tau seconds after frame 0, and the last shots' (tau below 0): one move that stands still for the two frames
    round the seam, so that the loop is no cut."""
    g = (max(0.0, abs(tau) - 0.09) / ((after if tau > 0 else before) - 0.09)) ** 1.35
    m = OPEN_MOVE
    cam = look("unit", OPEN_AIM, OPEN_AZ + g * (m["turn"] if tau > 0 else m["turn_back"]), 8, OPEN_W, OPEN_LIFT)
    cam["lens"] = round(cam["lens"] * (1 + (m["push"] if tau > 0 else -m["back"]) * g), 5)
    return cam


OPEN = look("unit", OPEN_AIM, OPEN_AZ, 8, OPEN_W, OPEN_LIFT)
BY_BARS = dict(lift=0.09, away=4.0)
HELD = look("unit", (41, 0, 2), -33, 8, 134, 0.09)  # one view for the turbine that stands and the one that turns: the section and, on the turbine's shaft, the brake's slotted disc

SHOTS = [
    shot("A1-hook", 0.0, OPEN, "2.5\u00d7 TORQUE", push=0.0, subject="torque converter"),
    shot("A2-donut", (1, "this", 1, 0.12), look("unit", (0, 0, -4), -22, 8, 150, **BY_BARS), "2.5\u00d7 TORQUE", push=0.06, subject="donut"),
    shot("A3-oil", (1, "through"), look("unit", (0, 0, 52), -16, 6, 62, 0.08), subject="oil arrows", close=True),
    shot("B1-clutch", (2,), look("drive", (-16, 0, 0), 28, 8, 118, 0.09), part="plate clutch"),
    shot("B2-direct", (2, "connect"), look("drive", (31, 0, -10), -27, 9, 232, 0.09), subject="wheels"),
    shot("B3-stall", (2, "it"), look("drive", (20, 0, -4), -12, 7, 212, 0.09, away=4.0), subject="engine dial", out="whip"),
    shot("C1a-1905", (3,), look("pair", (-24, 0, 0), 10, 9, 190, 0.08), "1905", subject="guide vanes", card_at=(3, "1905"), push=0.08),
    shot("C1a2-ship", (3, "link"), look("pair", (66, 0, 0), 38, 9, 164, 0.09), subject="ship's turbine", push=0.05),
    shot("C1b-propeller", (3, "to", 2), look("pair", (-58, 0, 0), -40, 9, 150, 0.09), subject="propeller", push=-0.06),
    shot("C2-vanes", (3, "drop"), look("pair", (0, 0, 6), -7.5, 5, 96, 0.09, away=6.0), subject="guide vanes", close=True),
    shot("C3a-coupling", (3, "a", 3), look("pair", (0, 0, 0), -26, 9, 158, 0.09), subject="both wheels"),
    shot("C3b-facing", (3, "facing"), look("unit", (0, 0, 4), 24, 7, 130, 0.09), subject="oil", push=0.08),
    shot("C4-pump", (3, "engine"), look("pair", (20, 0, 0), -44, 9, 146, 0.08), part="pump"),
    shot("C5-turbine", (3, "oil", 2), look("pair", (-20, 0, 0), 44, 9, 146, 0.08), part="turbine"),
    shot("C6-idle", (3, "idle"), HELD, subject="both wheels", out="whip"),
    shot("D1-oneone", (4,), look("unit", (4, -40, -20), 8, 7, 124, **BY_BARS), subject="torque bars", close=True),
    shot("D2-nomult", (4, "it"), look("unit", (56, -80, -30), 34, 6, 96, **BY_BARS), subject="torque bars", close=True),
    shot("E1-thirdwheel", (5,), look("pair", (0, 0, 0), -9, 10, 158, 0.09), subject="stator"),
    shot("E2-oneway", (5, "held"), look("pair", (0, 0, 0), -58, 8, 58, 0.09), part="one-way clutch"),
    shot("E3-redirect", (5, "it"), look("pair", (0, 0, 0), -8, 5, 74, 0.09), part="stator blades", push=0.08),
    shot("E4-stator", (5, "that's"), look("pair", (0, 0, 0), -42, 10, 92, 0.08), "STATOR", part="stator"),
    shot("E5-add", (5, "torque"), look("unit", (4, -40, -20), -10, 7, 122, **BY_BARS), subject="torque bars", close=True),
    shot("E6-stall", (5, "up"), look("unit", (4, 0, -6), 26, 8, 152, **BY_BARS), "2.5\u00d7 TORQUE", subject="turbine"),
    shot("F1a-speed", (6,), HELD, subject="turbine"),
    shot("F1-backside", (6, "hits"), look("pair", (0, 0, 0), 7, 5, 70, 0.09), part="stator blades"),
    shot("F2-85", (6, "around"), look("pair", (-3, -23, 0), -58, 7, 112, 0.09, away=4.0), "85%", part="stator", card_at=(6, "85")),
    shot("F3-multend", (6, "multiplication"), look("unit", (4, -40, -20), 12, 7, 116, **BY_BARS), subject="torque bars", close=True),
    shot("F4-slip", (6, "but"), look("unit", (0, -80, -4), -6, 5, 124, 0.09, away=5.0), subject="dials", close=True),
    shot("F4b-in", (6, "say"), look("unit", (-27, -80, -4), -24, 6, 74, 0.09, away=5.0), subject="engine dial", close=True),
    shot("F4c-out", (6, "2,375"), look("unit", (27, -80, -4), 18, 6, 74, 0.09, away=5.0), subject="turbine dial", close=True),
    shot("F5-heat", (6, "five"), look("unit", (0, 0, 40), 22, 7, 70, 0.08), "5% SLIP", subject="oil arrows", close=True),
    shot("G1-lockup", (7,), look("unit", (-24, 0, 40), 15, 6, 48, 0.08), part="lock-up clutch", push=0.08),
    shot("G2-noslip", (7, "no", 1, -0.17), look("unit", (0, -80, -4), 7, 5, 118, 0.09, away=5.0), subject="dials", close=True),
    shot("G2b-clutch", (7, "that's"), look("unit", (-20, 0, 38), -21, 7, 66, 0.08), "LOCK-UP CLUTCH", part="lock-up clutch"),
    shot("G3-4pct", (7, "about"), look("unit", (14, -80, -14), 10, 6, 116, 0.08, away=5.0), subject="fuel bar", close=True),
    shot("G3b-cruise", (7, "at"), look("unit", (22, 0, 0), 30, 8, 150, 0.09), subject="turbine", close=True),
    shot("G4-1949", (7, "packard's"), look("unit", (-22, 0, 36), 17, 7, 58, 0.03), "1949", part="lock-up clutch", card_at=(7, "1949"), card_to=(8,)),
    shot("G4b-first", (7, "first"), look("unit", (14, 0, 0), -30, 7, 168, 0.09), subject="turbine", out="whip"),
    shot("H1-stop", (8,), look("unit", (0, -30, 2), 23, 6, 136, 0.09, away=5.0), subject="dials", close=True),
    shot("H2-13", (8, "packard's"), look("unit", (5, 0, 9), 19, 5, 95, 0.085, away=5.0), "13 MPH", subject="lock-up clutch", close=True, card_at=(8, "13")),
    shot("I1-oil", (9,), look("unit", (2, 0, 8), -27, 7, 128, 0.08), subject="oil arrows", close=True),
    shot("I2-stator", (9, "a", 1, 0.03), look("pair", (0, 0, 0), -9, 8, 66, 0.08), part="stator blades"),
    shot("I3-clutch", (9, "a", 2), look("unit", (-23, 0, 40), 12, 6, 50, 0.08), part="lock-up clutch", push=0.08),
    shot(REVEAL, (9, "that's"), OPEN, "TORQUE CONVERTER", push=0.0, subject="torque converter", card_to=(9, "end", "converter")),
    shot(LOOP, (9, "end", "converter"), OPEN, push=0.0, subject="torque converter"),
]
CARDS = [(s["card"], s["card_at"], s["card_to"] or nxt["cue"]) for s, nxt in zip(SHOTS, SHOTS[1:]) if s["card"]]
CARDS = [(CARDS[0][0], CARDS[0][1], CARDS[1][2]), *CARDS[2:]]  # (the hook's card stands through its first two shots)
CAPTION_LOW = tuple(s["label"] for s in SHOTS)
ONE_MOVE = (LOOP,)  # no cut: the reveal's own camera and motion run on after the name


# ---------------------------------------------------------------- one frame

GOLD, HEATED, WATER = sim.GOLD, sim.HEATED, sim.WATER
REST = dict(spin_t=0.0, spin_s=0.0, spin_d=0.0, spin_c=0.0, jerk=0.0, clamp=0.0, brake=0.0, plate=0.0, vanes=0.0, third=1.0, loose=0.0, torque_in=1.0, share=0.0, left=0.0, right=0.0,
            fuel=sim.FUEL_FULL, hot=0.0, reach=1.0, flows=(), props=(), hide=(), cascade=False)
ACTS = ("spin_t", "spin_s", "spin_d", "spin_c", "jerk", "clamp", "brake", "plate", "vanes", "third", "loose", "torque_in", "share", "left", "right", "fuel", "hot", "reach", "drift")
# (numbers in every frame's record, checked against the timeline by the assembly.) spin_t, spin_s: degrees the turbine and the stator have turned; spin_d, spin_c: the plate
# clutch's engine and what its disc drives; jerk: the stator's kick against its clutch; clamp, plate: how far each clutch has closed; loose: how far the rollers have run out of
# their wedge; share: the stator's torque for an input of one; left, right: the needles; fuel: the bar's height; hot: how warm the oil's arrows are; drift: frames the oil has run

NO_STATOR = (*sim.STATOR_PARTS, "lockup")  # the coupling of line 3 and 4: two wheels and no third one, no lock-up clutch yet
PUMP_SIDE, TURBINE_SIDE = ("pump", "crank", "pump_stand"), ("turbine", "turbine_stand")
THIRD = (*sim.STATOR_PARTS, "support")
IDLE = 0.27  # where the engine's needle idles
CITY = 20.0 / G.MPH_FULL
LETS_GO = 13.0 / G.MPH_FULL
CRUISE = 30.0 / G.MPH_FULL  # a steady cruise, far past the marked 13
COUPLED = 0.85
STALL_SHARE = G.STALL_RATIO - 1.0
RPM_FROM = 1800.0  # where the input's needle starts its run up to the example's 2,500
SHUTS = {"G1-lockup": (7, "clamps", 1), "G4-1949": (7, "ultramatic", 1), "I3-clutch": (9, "locks", 1)}  # the shots in which the lock-up plate closes, and the word it closes on


@functools.lru_cache(maxsize=None)
def pump_step() -> float:
    """Degrees a film frame the pump is drawn turning: near sim.PUMP_STEP, a whole number of turns over the film (the loop)."""
    n = frame_count()
    return 360.0 * math.floor(n * sim.PUMP_STEP / 360.0) / n


def run_down(n: float, over: float) -> float:
    """Frames' worth of turning after n frames of a shaft slowed to a stop over `over` frames."""
    u = max(0.0, min(1.0, n / over))
    return over * (u - u ** 3 + u ** 4 / 2)


def gained(n: float, over: float, more: float) -> float:
    """Frames won, n frames after the pace starts to rise by `more` (a share of itself) over `over` frames."""
    v = max(0.0, min(1.0, n / over))
    return more * (over * (v ** 3 - v ** 4 / 2) + max(0.0, n - over))


def _flow(path, gap=9.6, size=0.36, speed=1.0, c0=GOLD, c1=None, reach=1.0):
    return (path, gap, size, speed, c0, c1 or c0, round(reach, 4))


def _loops(speed=1.0, c0=GOLD, c1=None):
    return tuple(_flow(p, 9.6, 0.36, speed, c0, c1) for p in ("loop top", "loop low"))


def _across(c, degs, back=True):
    return tuple(_flow(f"over {d}", 15.0, 0.60, 1.3, c) for d in degs) + (tuple(_flow(f"back {d}", 15.0, 0.60, 1.1, c) for d in (240, 270, 300)) if back else ())


def _mix(a, b, k):
    return tuple(round(x + (y - x) * k, 5) for x, y in zip(a, b))


NEAR = (0, 330, 300, 270, 240, 210, 180)  # round the rim on the lens's side


def _bars(az, x=-49.0):
    """The rack in front of the section, moved across so that it stands in the middle of a picture taken from az degrees round."""
    return (("bars", round(x + 80.0 * math.tan(math.radians(az)), 3), -80.0, 0.0),)


def _set_state(label, t, t0, t1) -> dict:
    """What has happened by film second t in this shot."""
    s, u = dict(REST), (t - t0) / (t1 - t0)
    n, step = (t - t0) * FPS, pump_step()

    def go(line, word, k=1, lead=-0.05, over=0.35):
        return ease((t - word_at(line, word, k) - lead) / over)

    def since(line, word, k=1, lead=0.0):
        return (t - word_at(line, word, k) - lead) * FPS

    set_ = "drive" if label[0] == "B" else "pair" if label in ("C1a-1905", "C1a2-ship", "C1b-propeller", "C2-vanes", "C3a-coupling", "C4-pump", "C5-turbine", "E1-thirdwheel", "E2-oneway", "E3-redirect", "E4-stator", "F1-backside", "F2-85", "I2-stator") else "unit"
    s["set"] = set_
    if set_ == "unit":
        s["flows"] = _loops()
    if label in ("A1-hook", REVEAL, LOOP):
        pass  # (idling in gear: the pump turns, the turbine is held by the brakes)
    elif label == "A2-donut":
        s.update(props=_bars(-22), share=STALL_SHARE * ease((t - word_at(1, "multiplies") + 0.10) / (word_at(1, "times") - word_at(1, "multiplies") + 0.10)))
    elif label == "B1-clutch":
        first = since(2, "clutch", 1, -0.05)
        s.update(spin_d=n * step, clamp=go(2, "clutch", 1, -0.12, 0.22), spin_c=gained(first, 6.0, step))
    elif label == "B2-direct":
        s.update(spin_d=n * step, spin_c=n * step, clamp=1.0)
    elif label == "B3-stall":  # the shoe is on the tyre: engine and wheels, one piece, shudder to a stop together
        first = since(2, "stalls", 1, -0.22)
        turn = step * (min(n, n - first) + run_down(first, 11.0)) if first > 0 else step * n
        shake = 1.6 * math.sin(2.4 * n) * ease(first / 3) * (1 - ease((first - 7) / 7))
        s.update(spin_d=turn + shake, spin_c=turn + shake, clamp=1.0, brake=ease(n / 7.0), left=IDLE * (1 - ease(first / 11.0)), props=(("rev", -10.0, -80.0, 0.0),))
    elif label in ("C1a-1905", "C1a2-ship", "C1b-propeller", "C2-vanes"):
        w = go(3, "drop", 1, -0.10, 1.10) if label == "C2-vanes" else 0.0
        if label != "C2-vanes":
            s.update(props=(("propeller", 0.0, 0.0, 0.0), ("ship", 0.0, 0.0, 0.0)))  # (a ship's: a steam turbine turns the pump, not a crank)
        s.update(hide=THIRD if label == "C2-vanes" else (*THIRD, "crank"), spin_t=0.8 * step * n, vanes=w, flows=_across(WATER, NEAR if label == "C2-vanes" else (0, 180), back=False) + (tuple(_flow(f"vane {k}", 13.0, 0.60, 1.1, WATER) for k in sim.VANE_WAYS) if label != "C2-vanes" else ()))
    elif label == "C3a-coupling":
        s.update(hide=(*THIRD, "guide_vanes"), spin_t=0.8 * step * n, flows=_across(GOLD, NEAR))
    elif label == "C3b-facing":
        s.update(hide=NO_STATOR, spin_t=0.8 * step * n)
    elif label == "C4-pump":
        s.update(hide=(*THIRD, *TURBINE_SIDE, "guide_vanes"), flows=_across(GOLD, sim.OVER, back=False))
    elif label == "C5-turbine":  # (the oil strikes it, and it starts to turn)
        s.update(hide=(*THIRD, *PUMP_SIDE, "guide_vanes"), spin_t=gained(since(3, "oil", 2, 0.03), 9.0, 0.88 * step), flows=_across(GOLD, sim.OVER, back=False))
    elif label == "C6-idle":
        s.update(hide=NO_STATOR)
    elif label == "D1-oneone":
        s.update(hide=NO_STATOR, props=_bars(8))
    elif label == "D2-nomult":
        s.update(hide=NO_STATOR, props=_bars(34, -36.0))
    elif label == "E1-thirdwheel":
        s.update(hide=("guide_vanes",), third=ease((t - t0 - 0.05) / (word_at(5, "third") + 0.42 - t0)), flows=_across(GOLD, (0, 180), back=False))
    elif label == "E2-oneway":  # the oil tries to push it backward: it gives a little, the rollers run into their wedge, and it stands
        w = go(5, "held", 1, 0.0, 0.26)
        s.update(hide=("guide_vanes", *PUMP_SIDE, *TURBINE_SIDE), loose=1.0 - w, jerk=G.FREE_DEG * (1.0 - w))
    elif label in ("E3-redirect", "I2-stator"):
        r = 1.0 if label == "I2-stator" else 0.30 + 0.70 * go(5, "throws", 1, -0.10, 0.45)
        s.update(hide=("guide_vanes",), cascade=True, reach=r, flows=tuple(_flow(f"guided {k}", 13.0, 0.52, 1.0, GOLD, None, r) for k in sim.CASCADE))
    elif label == "E4-stator":
        s.update(hide=("guide_vanes", *PUMP_SIDE, *TURBINE_SIDE))
    elif label == "E5-add":
        s.update(props=_bars(-10, -34.0), share=STALL_SHARE * go(5, "plus", 1, 0.05, 0.75))
    elif label == "E6-stall":
        s.update(props=_bars(26), share=STALL_SHARE, flows=_loops(1.25))
    elif label == "F1-backside":  # the turbine nearly keeps up now: the oil comes back whirling forward, onto the blades' other side
        r = 0.25 + 0.75 * go(6, "hits", 1, 0.0, 0.32)
        s.update(hide=("guide_vanes",), cascade=True, spin_t=COUPLED * step * n, reach=r, flows=tuple(_flow(f"strike {k}", 11.0, 0.52, 0.9, GOLD, None, r) for k in sim.CASCADE))
    elif label == "F1a-speed":
        s.update(spin_t=COUPLED * step * n)
    elif label == "F2-85":
        first = since(6, "spins", 1, -0.16)
        s.update(hide=("guide_vanes", *PUMP_SIDE, *TURBINE_SIDE), left=0.55 + (COUPLED - 0.55) * go(6, "speed", 2, -0.35, 0.55), props=(("ratio", -20.0, -58.0, -58.0),),
                 loose=ease(first / 3.0), spin_s=gained(first, 7.0, sim.STATOR_STEP))
    elif label == "F3-multend":
        s.update(props=_bars(12), share=0.8 * (1 - go(6, "multiplication", 1, 0.0, 0.62)), spin_t=COUPLED * step * n, spin_s=0.6 * step * n)
    elif label in ("F4-slip", "F4b-in", "F4c-out", "G2-noslip"):
        a, b = sim.RPM_IN / G.REV_FULL, sim.RPM_OUT / G.REV_FULL
        w = go(6, "slip", 1, -0.06, 0.24) if label[0] == "F" else 1.0 - go(7, "slip", 1, -0.14, 0.24)
        if label == "F4b-in":  # (the dial runs up to the example's speed as it is said, and stays there)
            a = (RPM_FROM + (sim.RPM_IN - RPM_FROM) * ease((n - 1.0) / (0.50 * FPS))) / G.REV_FULL
            b = a * sim.RPM_OUT / sim.RPM_IN
        s.update(props=(("revs", 0.0, -80.0, 0.0),), left=a, right=a + (b - a) * w, plate=float(label == "G2-noslip"), spin_t=(1.0 if label == "G2-noslip" else 0.95) * step * n, spin_s=0.7 * step * n)
    elif label == "F5-heat":
        w = go(6, "lost", 1, -0.06, 0.40)
        s.update(hot=w, spin_t=0.95 * step * n, spin_s=0.7 * step * n, flows=_loops(0.8, _mix(GOLD, HEATED, w)))
    elif label in SHUTS:
        cue = SHUTS[label]
        shut = since(*cue, 0.0)
        s.update(plate=go(*cue, -0.12, 0.26), spin_t=0.95 * step * n + gained(shut, 6.0, 0.05 * step), spin_s=0.7 * step * n)
    elif label in ("G2b-clutch", "G3-4pct", "G3b-cruise", "G4b-first"):
        s.update(plate=1.0, spin_t=n * step, spin_s=0.7 * step * n)
        if label == "G3-4pct":
            s.update(props=(("fuel", 14.0, -84.0, 0.0),), fuel=sim.FUEL_FULL * (1 - 0.04 * go(7, "4", 1, 0.0, 0.50)))
        if label == "G3b-cruise":  # (the road speed, high and steady)
            s.update(left=CRUISE, right=CRUISE, props=(("speed", 84.0, -50.0, 30.0),))
    elif label == "H1-stop":  # locked, engine and wheels are one piece: the car stops, and the engine with it
        last = (word_at(8, "stalls") + 0.05 - t0 - 0.15) / 0.68  # (the needle is as good as down on the word)
        w, first, over = ease((t - t0 - 0.15) / last), n - 0.15 * FPS, last * FPS
        turn = step * (min(n, 0.15 * FPS) + (run_down(first, over) if first > 0 else 0.0))
        s.update(plate=1.0, spin_t=turn, spin_s=0.7 * turn, slowed=turn, left=0.40 * (1 - w), right=0.36 * (1 - w), props=(("rev speed", 4.0, -80.0, 0.0),))
    elif label == "H2-13":
        go_at = word_at(8, "go")
        mph = CITY + (LETS_GO - CITY) * (t - t0) / (go_at - t0)  # (a steady slowing: the needle crosses the mark as the plate lets go)
        s.update(plate=1.0 - go(8, "go", 1, -0.02, 0.18), right=max(mph, 0.06), left=max(mph, 0.06), spin_t=step * n * 0.8, spin_s=0.0, props=(("speed", 36.0, -80.0, 0.0),))
    drift = clock_of(label, t) if label not in (*SHUTS, "G2-noslip", "G2b-clutch", "G3-4pct", "G3b-cruise", "G4b-first", "H1-stop") else 0.12 * n
    if label in SHUTS:  # (locked, both wheels turn as one: the oil hardly goes round any more)
        first = since(*SHUTS[label])
        drift = n if first <= 0 else n - first + run_down(first, 10.0) + 0.12 * max(0.0, first - 10.0)
    s["drift"] = round(drift, 5)
    return s


def clock_of(label, t) -> float:
    """Frames since frame 0; the last two shots count down to it: their arrows and wheels meet the first shot's."""
    f = t * FPS
    return f - frame_count() if label in (REVEAL, LOOP) else f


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
    turned = st.pop("slowed", None)
    st.update(spin=clock * pump_step() if turned is None else turned)
    if label in ("A1-hook", REVEAL, LOOP):
        cam = opening(clock / FPS, segs[-1]["t1"] - segs[-2]["t0"], segs[0]["t1"] - segs[0]["t0"])
    else:
        cam = dict(sh["cam"])
        cam["lens"] = round(cam["lens"] * (1 + sh["push"] * u), 5)
    st.update(frame=f, clock=clock, segment=label, t=t, film_t=t, u=u, cam=cam, part=sh["part"], subject=(sh["subject"] or sh["part"]["name"],),
              card=None, card_age=0.0, fx=_fx(segs, seg["index"], f))
    for c in cards():
        if c["t0"] - 1e-9 <= t < c["t1"] - 1e-9 and shot_index is None:
            st.update(card=c["text"], card_age=t - c["t0"])
    st["events"] = events(st)
    return st


def events(st) -> dict:
    """Plain facts that flip when the thing said happens, read off the pose's own numbers."""
    return dict(clamped=st["clamp"] > 0.5, stalled=bool(st["left"] < 0.09 and (st["set"] == "drive" or st["segment"] == "H1-stop")), removed=st["vanes"] > 0.05, third_in=st["third"] > 0.5,
                wedged=st["loose"] < 0.5, redirected=st["reach"] > 0.6, growing=st["share"] > 0.1, full=st["share"] > 0.95 * STALL_SHARE, flat=st["share"] < 0.05,
                coupled=st["segment"] == "F2-85" and st["left"] > 0.80, slipping=st["left"] - st["right"] > 0.02, equal=abs(st["left"] - st["right"]) < 0.02, hot=st["hot"] > 0.5, locked=st["plate"] > 0.5, saved=st["fuel"] < 0.98 * sim.FUEL_FULL)


# ---------------------------------------------------------------- gates

PARTS = ["pump", "turbine", "stator", "lock-up clutch"]
PAYOFF = ["torque converter", "torque converters"]
SECONDS = (60.0, 85.0)  # the brief's: the domino format


def pace(segs=None):
    from benchmarks.hook_gate import length_rule, opening_rule, script_rule

    segs = segs or segments()
    lines = [b["narration_en"] for b in _audio()["beats"]]
    seconds, starts = total_seconds(), line_starts()
    script = script_rule(lines, PAYOFF, PARTS, starts, seconds)
    problems = opening_rule(segs, starts[1]) + length_rule(seconds, extended=True) + script["problems"]
    if not SECONDS[0] <= seconds <= SECONDS[1]:
        problems.append(f"{seconds:.1f} s, outside the brief's {SECONDS[0]:g}-{SECONDS[1]:g} s")
    if any(c in line for line in lines for c in "\u2014\u2013"):
        problems.append("a dash in the narration (it would be burned into the captions)")
    if any("CONVERTER" in c["text"] and c["t0"] < 0.70 * seconds for c in cards()):
        problems.append("a card gives the name away before the last 30 %")
    problems += [f"line {i}: a comma right after its first word" for i, line in enumerate(lines, 1) if line.split()[0].endswith(",")]
    cuts = 60 * (len(segs) - len(ONE_MOVE)) / seconds
    n = sum(len(line.split()) for line in lines)
    wpm = 60 * n / seconds
    if not 150 <= wpm <= 215 or cuts < 18:
        problems.append(f"pace: {wpm:.0f} words and {cuts:.0f} cuts a minute")
    problems += [f"{s['label']} lasts {s['t1'] - s['t0']:.2f} s" for s in segs if s["label"] not in ONE_MOVE and not 0.9 <= s["t1"] - s["t0"] <= 3.6]
    close = sum(s["t1"] - s["t0"] for s in segs if s["shot"]["close"]) / seconds
    if close < 0.35:
        problems.append(f"part close-ups fill {close:.0%} of the film (at least 35 %)")
    return dict(status="FAIL" if problems else "PASS", problems=problems, script=script, shots=len(segs), cuts_per_min=round(cuts, 1), words=n, wpm=round(wpm, 1),
                payoff_at=round(word_at(9, "torque") / seconds, 3), seconds=seconds, closeup_share=round(close, 3), words_from="the plan's estimate" if estimated() else "the recording")


def scene_alignment(segs=None):
    segs = segs or segments()
    problems = [f"wrong shot for line {i}" for i, t in enumerate(line_starts(), 1)
                if not any(i in s["lines"] and s["t0"] <= t + 0.06 < s["t1"] for s in segs)]
    return dict(status="FAIL" if problems else "PASS", problems=problems)


def drawn(r) -> dict:
    """The state a frame's record was drawn from: the timeline's at that frame, under the record's own camera and numbers."""
    return {**frame_state(r["frame"]), **{k: r[k] for k in ("cam", "spin", *ACTS)}, "flows": r["flows"]}


def _round_from(st) -> float:
    """How far round from straight in front a frame's lens stands, in degrees (positive: toward the gearbox)."""
    d = np.subtract(st["cam"]["loc"], st["cam"]["target"])
    return math.degrees(math.atan2(d[0], -d[1]))


def bar_lengths(st) -> dict:
    """The torque bars as they are drawn, in lengths of the input's, off the pose's own matrices."""
    P, k = sim.pose(st), G.UNIT_LEN * G.MM * G.SCALE
    return {b: round((np.linalg.norm(P[f"Bar {b}"][:3, 0]) + 10.0 * np.linalg.norm(P[f"Head {b}"][:3, 0])) * G.MM * G.SCALE / k, 4) if f"Bar {b}" in P else 0.0 for b in ("in", "stator", "out")}


def _hull(P):
    """The convex outline of points on the picture, round one way."""
    P = sorted(map(tuple, np.unique(np.round(P, 3), axis=0)))
    out = []
    for run in (P, P[::-1]):
        side = []
        for p in run:
            while len(side) > 1 and (side[-1][0] - side[-2][0]) * (p[1] - side[-2][1]) - (side[-1][1] - side[-2][1]) * (p[0] - side[-2][0]) <= 0:
                side.pop()
            side.append(p)
        out += side[:-1]
    return np.array(out)


def left_in_sight(st, name="guide vanes") -> float:
    """The share of a part's points that can still be seen: in the picture, and not behind one of the pulled-apart wheels' bowls or stands (their
    outlines from this lens are convex)."""
    from .torque_say_show import project

    V = sim.group_points(st, name)
    if not len(V):
        return 0.0
    P = sim.pose(st)
    px, far = project(st["cam"], V)
    seen = np.all((px >= 0) & (px <= (1080, 1920)), axis=1)
    for thing, keep in (("Turbine wheel", lambda v: np.abs(v[:, 0]) < 20.0), ("Pump wheel", lambda v: np.abs(v[:, 0]) < 20.0), ("Turbine stand", lambda v: v[:, 2] < 17.0), ("Pump stand", lambda v: v[:, 2] < 17.0)):
        if thing not in P:
            continue
        W = G.verts(thing)
        W = W[keep(W / sim.K)]
        qx, near = project(st["cam"], W @ P[thing][:3, :3].T + P[thing][:3, 3])
        H = _hull(qx)
        a, b = H, np.roll(H, -1, axis=0)
        inside = np.all((b[:, 0] - a[:, 0]) * (px[:, None, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (px[:, None, 0] - a[:, 0]) >= 0, axis=1)
        seen &= ~(inside & (far > near.max()))
    return float(seen.mean())


def visible_action(rows=None):
    """What is said is what happens in its shot, read from the frames' own numbers."""
    rows = rows or [frame_state(f) for f in range(frame_count())]
    by = {}
    for r in rows:
        by.setdefault(r["segment"], []).append(r)
    problems = []

    def ev(name):
        return lambda a: not a[0]["events"][name] and a[-1]["events"][name]

    def flows(path):
        return lambda a: all(any(fl[0].startswith(path) for fl in r["flows"]) for r in a)

    def still(key):
        return lambda a: max(r[key] for r in a) - min(r[key] for r in a) < 1e-6

    def turns(key, least=1.0):
        """It turns forward on every frame, at least so many degrees each on the whole, and never too fast for its blades."""
        def ok(a):
            d = np.diff([r[key] for r in a])
            return len(d) > 0 and d.min() > -1e-6 and d.mean() >= least and d.max() <= 6.0 + 1e-6
        return ok

    def adds_up(a):
        """Out is in and the stator's share, end to end, on every frame."""
        return all(abs(b["out"] - b["in"] - b["stator"]) < 0.01 for b in (bar_lengths(drawn(r)) for r in a))

    def ends_at(ratio):
        return lambda a: adds_up(a) and abs(bar_lengths(drawn(a[-1]))["out"] - ratio) < 0.02

    def grows(a):
        v = [bar_lengths(drawn(r))["out"] for r in a]
        return adds_up(a) and v[0] < 1.02 and v[-1] > 0.98 * G.STALL_RATIO and all(y >= x - 1e-6 for x, y in zip(v, v[1:]))

    def equal_bars(a):
        return all(b["stator"] == 0 and abs(b["in"] - b["out"]) < 1e-6 for b in (bar_lengths(drawn(r)) for r in a))

    def side_by_side(a):
        """Both bars whole in the picture on every frame, one over the other, and seen from another side than the shot before."""
        from .torque_say_show import box01

        for r in (a[0], a[-1]):
            b = [box01(r, n) for n in ("input bar", "output bar")]
            if any(q[0] < 0 or q[1] > 1 or q[1] - q[0] < 0.25 for q in b) or b[0][2] < b[1][3]:
                return False
        return equal_bars(a) and abs(_round_from(a[0]) - _round_from(by["D1-oneone"][0])) >= 25

    def runs_up(a):
        """The needle climbs to the example's 2,500, never falls back, and stands there for the rest of the shot (a second at least)."""
        v = [rpm(r, "left") for r in a]
        top = next((i for i, x in enumerate(v) if abs(x - 2500) < 1), None)
        return top is not None and v[0] < 2000 and all(y >= x - 1e-9 for x, y in zip(v, v[1:])) and max(v) < 2501 and abs(v[-1] - 2500) < 1 and len(v) - top >= FPS

    def held_view(a):
        """The shared view of the turbine that stands and the one that turns: the same lens in both shots, the brake's disc whole and large in it."""
        from .torque_say_show import box01

        b = box01(a[len(a) // 2], "brake disc")
        lens = [by[k][0]["cam"] for k in ("C6-idle", "F1a-speed") if by.get(k)]
        return len(lens) == 2 and all(lens[0][k] == lens[1][k] for k in ("loc", "target")) and min(b[0], 1 - b[1]) > 0 and b[3] - b[2] > 0.15 and b[1] - b[0] > 0.10

    def out_of_sight(a):
        """The vanes leave, and on the last frame nothing of them is left in the picture, nor of the foot they stand on."""
        return ev("removed")(a) and left_in_sight(drawn(a[0])) > 0.5 and left_in_sight(drawn(a[-1]), "guide vanes and their stand") == 0.0

    def shuts_and_holds(a):
        """The plate goes from open to shut inside the shot, and then pump and turbine turn as one piece."""
        shut = [r for r in a if r["plate"] == 1][6:]
        return a[0]["plate"] == 0 and ev("locked")(a) and len(shut) >= 6 and one_piece(shut)

    def rpm(r, side):
        return r[side] * G.REV_FULL

    def five_percent(a):
        return ev("slipping")(a) and abs(rpm(a[-1], "left") - 2500) < 1 and abs(rpm(a[-1], "right") - 2375) < 1

    def stalls(a):
        """The needle falls to nothing and never rises, and what it stands for stops turning."""
        key = "spin_d" if a[0]["segment"] == "B3-stall" else "spin"
        v = [r["left"] for r in a]
        return ev("stalled")(a) and all(y <= x + 1e-9 for x, y in zip(v, v[1:])) and abs(a[-1][key] - a[-2][key]) < 0.05

    def one_piece(a):
        """Locked: pump and turbine turn by the same angle, frame by frame."""
        d = [np.diff([r[k] for r in a]) for k in ("spin", "spin_t")]
        return all(r["plate"] == 1 for r in a) and float(np.abs(d[0] - d[1]).max()) < 1e-6

    def thirteen(a):
        """The needle crosses the marked stroke as the plate lets go, not a frame's worth of speed sooner or later than a fifth of a second."""
        cross = next((r["t"] for r in a if r["right"] <= LETS_GO), None)
        off = next((r["t"] for r in a if not r["events"]["locked"]), None)
        return cross is not None and off is not None and abs(cross - off) <= 0.20 and a[0]["events"]["locked"]

    def cruises(a):
        """Locked, and the road-speed needle stands still in the dial's upper half, well past the 13 it lets go at."""
        return one_piece(a) and all(any(p[0] == "speed" for p in r["props"]) and r["right"] >= 0.5 for r in a) and still("right")(a)

    def four_percent(a):
        return ev("saved")(a) and abs(a[-1]["fuel"] / a[0]["fuel"] - 0.96) < 1e-6

    def freed(a):
        """The rollers leave their wedge first, and only then the stator turns, forward."""
        go = next((i for i, r in enumerate(a) if r["spin_s"] > 0.2), None)
        return go is not None and a[0]["spin_s"] == 0 and a[go]["loose"] > 0.2 and a[-1]["spin_s"] > 20

    for label, what, ok in [
        ("A1-hook", "the pump turning and the turbine held, oil on the move, from frame 0", lambda a: turns("spin", 5.0)(a) and still("spin_t")(a) and flows("loop")(a) and a[0]["card"] == SHOTS[0]["card"]),
        ("A2-donut", "the output bar growing to 2.5 times the input's", grows), ("A3-oil", "oil crossing between the wheels", flows("loop top")),
        ("B1-clutch", "the plate clutch closing", ev("clamped")), ("B2-direct", "engine and wheels turning as one", lambda a: all(r["spin_d"] == r["spin_c"] for r in a) and turns("spin_c", 5.0)(a)),
        ("B3-stall", "the engine stopping with the wheels", stalls), ("C1a-1905", "guide vanes between the wheels", lambda a: all(r["vanes"] == 0 and "guide_vanes" not in r["hide"] for r in a) and flows("vane")(a)),
        ("C1a2-ship", "the ship's turbine turning the pump", lambda a: turns("spin", 5.0)(a) and all("Steam turbine" in sim.pose(drawn(r)) for r in (a[0], a[-1]))), ("C1b-propeller", "the propeller on the turbine wheel's shaft, turning with it", lambda a: turns("spin", 5.0)(a) and turns("spin_t", 4.0)(a) and all("Propeller" in sim.pose(drawn(r)) for r in (a[0], a[-1]))), ("C2-vanes", "the vanes leaving, until none is in sight", out_of_sight),
        ("C3a-coupling", "two wheels and nothing between them", lambda a: all("guide_vanes" in r["hide"] and "stator" in r["hide"] for r in a)), ("C3b-facing", "two wheels in oil without a stator", lambda a: all("stator" in r["hide"] for r in a) and flows("loop")(a)),
        ("C4-pump", "the pump turning", turns("spin", 5.0)), ("C5-turbine", "the turbine starting to turn", lambda a: a[0]["spin_t"] == 0 and a[-1]["spin_t"] > 20 and turns("spin_t")(a)),
        ("C6-idle", "the pump turning and the turbine held", lambda a: turns("spin", 5.0)(a) and still("spin_t")(a) and held_view(a)), ("D1-oneone", "two bars of one length", equal_bars), ("D2-nomult", "what goes in and what comes out side by side, the same", lambda a: all("stator" in r["hide"] for r in a) and side_by_side(a)),
        ("E1-thirdwheel", "the third wheel coming in", ev("third_in")), ("E2-oneway", "the rollers wedging, and the stator standing", lambda a: ev("wedged")(a) and a[-1]["jerk"] == 0 and a[-1]["spin_s"] == 0),
        ("E3-redirect", "the oil bent by the stator's blades", lambda a: ev("redirected")(a) and flows("guided")(a) and still("spin_s")(a)), ("E5-add", "in and the stator's share making out", lambda a: grows(a)),
        ("E6-stall", "2.5 times at stall: the bar long, the turbine held", lambda a: all(ends_at(G.STALL_RATIO)([r]) for r in a) and still("spin_t")(a) and turns("spin", 5.0)(a)),
        ("F1a-speed", "the turbine turning too, in the view it stood still in", lambda a: turns("spin_t", 4.0)(a) and held_view(a)), ("F1-backside", "the oil striking the blades' backs with the turbine turning", lambda a: ev("redirected")(a) and flows("strike")(a) and turns("spin_t", 4.0)(a)), ("F2-85", "the needle at 85 percent, the rollers letting go, the stator turning", lambda a: freed(a) and abs(a[-1]["left"] - 0.85) < 1e-6),
        ("F3-multend", "the output bar falling back to the input's", lambda a: ev("flat")(a) and ends_at(1.0)(a)), ("F4-slip", "2,500 on one dial and 2,375 on the other", five_percent), ("F4b-in", "the needle running up to 2,500 and staying", runs_up), ("F4c-out", "2,375", lambda a: all(abs(rpm(r, "right") - 2375) < 1 for r in a)), ("F5-heat", "the oil's arrows warming", ev("hot")),
        ("G1-lockup", "the plate closing on the cover", ev("locked")), ("G2-noslip", "the needles meeting, both wheels as one", lambda a: ev("equal")(a) and one_piece(a)), ("G2b-clutch", "the plate shut, both wheels as one", one_piece),
        ("G3-4pct", "the fuel bar 4 percent lower", four_percent), ("G3b-cruise", "both wheels as one at a steady cruising speed", cruises), ("G4-1949", "the plate closing, then both wheels as one", shuts_and_holds), ("G4b-first", "both wheels as one", one_piece),
        ("H1-stop", "engine and wheels stopping as one, still locked", lambda a: stalls(a) and all(r["plate"] == 1 for r in a)), ("H2-13", "the plate letting go as the needle crosses 13", thirteen),
        ("I1-oil", "oil going round", flows("loop")), ("I2-stator", "the oil bent by a standing stator", lambda a: flows("guided")(a) and still("spin_s")(a)), ("I3-clutch", "the plate closing", ev("locked")),
        (REVEAL, "the opening's own state", lambda a: all(r["flows"] == by["A1-hook"][0]["flows"] and r["plate"] == 0 for r in a) and still("spin_t")(a)), (LOOP, "the opening's own state, no card", lambda a: all(r["flows"] == by["A1-hook"][0]["flows"] and not r["card"] for r in a)),
    ]:
        if not by.get(label) or not ok(by[label]):
            problems.append(f"{label} does not show {what}")
    return dict(status="FAIL" if problems else "PASS", problems=problems)


def no_strobe(rows=None):
    """No bladed wheel is drawn turning by more than sim.STEP_SHARE of the way from one blade to the next between two frames of a shot."""
    rows = rows or [frame_state(f) for f in range(frame_count())]
    worst = {k: 0.0 for k in ("spin", "spin_t", "spin_s")}
    for a, b in zip(rows, rows[1:]):
        if a["segment"] == b["segment"]:
            for k in worst:
                worst[k] = max(worst[k], abs(b[k] - a[k]))
    share = {k: worst[k] / (360.0 / n) for k, n in (("spin", G.PUMP_BLADES), ("spin_t", G.TURBINE_BLADES), ("spin_s", G.STATOR_BLADES))}
    problems = [f"{k} turns {v:.2f} of a blade's spacing in a frame" for k, v in share.items() if v > sim.STEP_SHARE]
    return dict(status="FAIL" if problems else "PASS", problems=problems, share={k: round(v, 3) for k, v in share.items()})


def drift_time(frame, segment):
    return (frame - frame_count() if segment in (REVEAL, LOOP) else frame) / FPS


def loop_seam():
    """The last frame is one frame before frame 0: the same camera and state, the wheels and the oil one step back."""
    from .torque_say_show import project

    a, b, c = frame_state(frame_count() - 1), frame_state(0), frame_state(1)
    problems = []
    if a["cam"]["loc"] != b["cam"]["loc"] or a["cam"]["target"] != b["cam"]["target"] or abs(a["cam"]["lens"] / b["cam"]["lens"] - 1) > 0.002:
        problems.append("the camera jumps")
    if any(a[k] != b[k] for k in ("set", "flows", "props", "hide", *(k for k in ACTS if k != "drift"))) or a["card"]:
        problems.append("the opening's scene is not the last one")
    steps = [b["spin"] - a["spin"], c["spin"] - b["spin"]]
    turns = frame_count() * pump_step() / 360
    if abs(steps[0] - steps[1]) > 1e-6 or abs(turns - round(turns)) > 1e-9 or b["drift"] - a["drift"] != 1:
        problems.append(f"the wheels turn {steps[0]:.2f} and {steps[1]:.2f} degrees round the seam")
    moves = [(len(sim.arrows(p)), len(sim.arrows(q))) for p, q in ((a, b), (b, c))]
    if moves[0][0] != moves[0][1]:
        problems.append(f"arrows appear at the seam: {moves[0]}")
    pts = [project(s["cam"], sim.group_points(s, "torque converter"))[0] for s in (a, b)]
    shift = float(np.linalg.norm(pts[0] - pts[1], axis=1).max()) / 2
    if shift >= 1.5:
        problems.append(f"the picture jumps {shift:.2f} px at the 540 px seam")
    return dict(status="FAIL" if problems else "PASS", problems=problems, wheel_deg=[round(s, 3) for s in steps], arrows=moves, camera_px=round(shift, 3))


def opening_rows(frames=None) -> list[dict]:
    """The opening frames' records for hook_gate.opening_hook, from the predicted picture (the assembly uses the rendered ones)."""
    from .torque_say_show import box01

    return [{"frame": f, "segment": st["segment"], "parts": [{"subject_box": box01(st, st["subject"][0])}]}
            for f in frames or range(FPS) for st in [frame_state(f)]]


def opening_hook():
    from benchmarks import hook_gate

    return hook_gate.opening_hook(opening_rows(range(int(segments()[0]["t1"] * FPS) + 2)), segments(), line_starts()[1], FPS)


def _frames(s):
    return [f for f in range(math.ceil(s["t0"] * FPS - 1e-9), math.ceil(s["t1"] * FPS - 1e-9)) if f < frame_count()]


def part_closeup():
    from benchmarks import hook_gate

    from .torque_say_show import box01

    shots = []
    for s in segments():
        if s["shot"]["part"]:
            fs = _frames(s)
            fs = sorted({fs[0], fs[len(fs) // 2], fs[-1]} | set(fs[len(fs) // 2:][::6]))
            shots.append({"label": s["label"], "part": s["shot"]["part"]["name"], "boxes": [box01(frame_state(f), s["shot"]["part"]["name"]) for f in fs]})
    return hook_gate.part_closeup(shots)


def caption_clear():
    """The subject of every shot stands above the captions: at least 60 % of its height in the picture is over the band's top."""
    from .torque_say_show import box01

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


def first_second():
    from benchmarks import hook_gate

    return hook_gate.first_second(cards(), first_word_s())


# the moment a shot is looked at: a word and seconds after its start (every other shot: 62 % of the way through)
MOMENTS = {"A2-donut": ("times", 1, 0.10), "B1-clutch": ("clutch", 1, 0.20), "B3-stall": ("stop", 1, 0.15), "C2-vanes": ("drop", 1, 0.30), "E1-thirdwheel": ("third", 1, 0.05), "E2-oneway": ("held", 1, 0.35), "E3-redirect": ("throws", 1, 0.60),
           "E5-add": ("share", 1, 0.25), "F1-backside": ("back", 1, 0.20), "F2-85": ("free", 1, 0.10), "F3-multend": ("ends", 1, 0.25), "F4-slip": ("stays", 1, 0.10), "F5-heat": ("heat", 1, 0.10), "G1-lockup": ("clamps", 1, 0.35),
           "G2-noslip": ("slip", 1, 0.25), "G3-4pct": ("better", 1, 0.20), "G4-1949": ("ultramatic", 1, 0.45), "H1-stop": ("stalls", 1, 0.30), "H2-13": ("go", 1, 0.30), "I3-clutch": ("locks", 1, 0.20)}


def still_frames():
    """(frame, label): frame 1's picture, each moment something opens, closes or stops, one look at every other shot, the last frame."""
    out = []
    for s in segments():
        fs, m = _frames(s), MOMENTS.get(s["label"])
        f = round((word_at(s["lines"][0], m[0], m[1]) + m[2]) * FPS) if m else fs[int(0.62 * len(fs))]
        f = 0 if s["label"] == "A1-hook" else frame_count() - 1 if s["label"] == LOOP else f
        out.append((min(max(f, fs[0]), fs[-1]), s["label"]))
    return out


def validate():
    return {fn.__name__: fn() for fn in (pace, opening_hook, first_second, part_closeup, caption_clear, scene_alignment, visible_action, no_strobe, loop_seam)}


if __name__ == "__main__":
    from . import torque_say_show

    checks = validate()
    said = torque_say_show.predict()
    checks["say_show (level A: predicted, visibility not measured)"] = {"status": said["status"], "problems": said["problems"], "claims": len(torque_say_show.CLAIMS)}
    print(json.dumps(checks, indent=2))
    raise SystemExit(any(r["status"] != "PASS" for r in checks.values()))
