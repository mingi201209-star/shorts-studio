"""EP.78. Cuts keyed to the narration's words: Andrew's measured ones once the capture is in the repo, the plan's estimate until then."""

from __future__ import annotations

import functools
import json
import math
import re
from pathlib import Path

import numpy as np

from . import torsen_geom as G
from . import torsen_sim as sim
from .build_audio import spoken_text

FPS = 24
AUDIO_DIR = Path(__file__).resolve().parents[2] / "examples/episodes/ep78-audio"
REVEAL = LOOP = "I5-payoff"  # the name, and the way back to frame 0, in one shot
TRANS_FRAMES = 3
GAP_S, LEAD_S, TAIL_S = 0.22, 0.06, 0.60  # build_audio's own
CHAR_S, STOP_S, REST_S = 0.0560, 0.04, 0.39  # (the package's estimator: seconds a letter, a pause, the rest between lines)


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
    from benchmarks.torsen_lsd.build_audio import onset_words, tighten_words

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
    if st[1:2] == ("end",):  # (just after a word is over: (line, "end", word, occurrence))
        return word_end(st[0], st[2], *st[3:4]) + 0.04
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


def to_lens(az, el):
    """From a point to the lens: az degrees round from straight in front of the cut (positive: toward the dry side), el degrees up."""
    a, e = math.radians(az), math.radians(el)
    return np.array([math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)])


def look(station, aim, az, el, width, lift=0.0, roll=0.0, away=2.6):
    """A camera on a station's point (units): az degrees round from straight in front of the cut (positive: toward the dry side), el
    degrees up, its picture width units across at the aim, standing `away` widths off; the aim sits lift of the picture's height above its
    middle (the captions take the lower third)."""
    d = to_lens(az, el)
    up = np.array([0, 0, 1.0]) - d * d[2]
    k = G.MM * G.SCALE
    at = G.world(station, aim) - up / np.linalg.norm(up) * lift * width * k * 16 / 9
    loc = at + away * width * k * d
    return dict(loc=tuple(round(float(v), 6) for v in loc), target=tuple(round(float(v), 6) for v in at), lens=round(36 * away, 4), fstop=0.0, roll=roll)


def shot(label, cue, cam, card="", part=None, push=0.05, close=True, card_at=None, card_to=None, subject=None, out=None, roll=0.0, line=None):
    return dict(label=label, cue=cue, lines=[line or (1 if cue == 0.0 else cue[0])], cam=dict(cam, roll=roll), card=card, card_at=card_at or cue, card_to=card_to, subject=subject,
                part=dict(name=part, groups=[part]) if part else None, out=out, circle=None, push=push, close=close)


OPEN_AIM, OPEN_AZ, OPEN_EL, OPEN_W, OPEN_LIFT = (-12, 0, 1), -14, 9, 180, 0.055
OPEN_MOVE = dict(push=0.05, turn=4.0, back=0.10, turn_back=-7.0)  # the opening pushes in slowly; the last shot dives to it from a little wider


def opening(tau, before, after):
    """The first shot's camera tau seconds after frame 0, and the last shot's (tau below 0): one move that stands still for the two frames
    round the seam, so that the loop is no cut."""
    g = (max(0.0, abs(tau) - 0.09) / ((after if tau > 0 else before) - 0.09)) ** 1.35
    m = OPEN_MOVE
    cam = look("unit", OPEN_AIM, OPEN_AZ + g * (m["turn"] if tau > 0 else m["turn_back"]), OPEN_EL, OPEN_W, OPEN_LIFT)
    cam["lens"] = round(cam["lens"] * (1 + (m["push"] if tau > 0 else -m["back"]) * g), 5)
    return cam


OPEN = look("unit", OPEN_AIM, OPEN_AZ, OPEN_EL, OPEN_W, OPEN_LIFT)
COLLAR = look("open", (-64, 0, 1), -34, 15, 84, 0.10)  # one view for the lock, the first time and the second
CORNER = look("corner", (118, 14, 4), 10, 50, 205, 0.09)  # one view for the scrub, the first time and when it is back
MESH_AIM = (-6, -20, 32)  # the front pair of element gears over the side gears
_n1, _t1 = G.across(G.PAIRS[0])
A1 = np.array([-G.EL_X, 0, 0]) + G.CENTRE * _n1  # the middle of the gear the close shots look at
END_A = A1 + _t1 * G.FACE  # where its end is pressed on the housing
FROM_ABOVE = (-26, 62)  # degrees round and up: from here the gap that closes lies on the picture

SHOTS = [
    shot("A1-hook", 0.0, OPEN, "4:1 TORQUE", push=0.0, subject="torsen differential"),
    shot("A2-wheels", (1, "gripping"), look("axle", (-10, -10, 14), -38, 9, 350, 0.07, away=2.2), "4:1 TORQUE", subject="both wheels", close=False),
    shot("A3-bars", (1, "slipping"), look("unit", (-38, -60, 0), -36, 9, 178, 0.10), "4:1", subject="bar board"),
    shot("B1-open", (2,), look("open", (2, 0, 44), -16, 8, 186, 0.10), subject="open differential"),
    shot("B2-ice", (2, "on"), look("axle", (-20, -10, 14), -56, 11, 300, 0.07, away=2.2), subject="ice wheel", close=False),
    shot("B3-cap", (2, "at"), look("axle", (0, -85, 0), -11, 6, 100, 0.09), "2\u00d7", subject="bar board"),
    shot("C1-lock", (3,), COLLAR, part="lock collar"),
    shot("C2-scrub", (3, "turn"), CORNER, subject="corner", close=False, push=0.03),
    shot("D1-stack", (4,), look("pack", (10, 0, 0), 40, 13, 158, 0.10), subject="clutch pack", push=0.10),
    shot("D2-stamp", (4, "that's"), look("pack", (-3, 0, 0), 33, 14, 124, 0.09), "CLUTCH PACK", part="clutch pack"),
    shot("D3-wear", (4, "but"), look("pack", (-4, -38, 22), 24, 16, 62, 0.10), subject="friction plates"),
    shot("D4-preload", (4, "and"), look("pack", (4, 0, 42), -45, 8, 182, 0.10), subject="clutch pack"),
    shot("E1-swap", (5,), look("unit", (0, -20, 8), -10, 15, 176, 0.11), subject="worm gears"),
    shot("E2-stamp", (5, "that's"), look("unit", MESH_AIM, -16, 30, 96, 0.045), "WORM GEAR", part="worm gear pair"),
    shot("E3-wedge", (5, "they"), look("unit", END_A, *FROM_ABOVE, 40, 0.18), part="worm gear end", push=0.10),
    shot("E4-proportion", (5, "as"), look("unit", (18, -30, 26), 14, 20, 128, 0.10), part="worm gear pair"),
    shot("E5-four", (5, "proportion"), look("unit", (0, 0, 46), 15, 8, 214, 0.10), subject="torsen differential"),
    shot("F1-ratio", (5, "end", "torque", 2), look("unit", (0, -120, -14), 9, 6, 160, 0.0), "4:1", subject="bar board", line=6, card_at=(5, "end", "torque", 2)),
    shot("F2-compare", (6, "two"), look("unit", (0, -120, 0), -8, 6, 190, 0.0), "2.5\u00d7 MORE", subject="two axles' bars", push=0.07),
    shot("G1-multiplies", (7,), look("unit", (0, -20, 30), 0, 30, 114, 0.09), part="worm gear pair"),
    shot("G2-zero", (7, "lift"), look("axle", (-4, -10, 20), -50, 7, 350, 0.07, away=2.2), "0 \u00d7 4 = 0", subject="lifted wheel", card_at=(7, "four"), close=False),
    shot("H1-brake", (8,), look("axle", (-116, -30, G.LIFT_Z + 18), 45, 35, 60, 0.05), part="brake"),
    shot("H2-load", (8, "drag", 1, 0.02), look("unit", (-8, 0, 44), -20, 9, 206, 0.10), subject="torsen differential"),
    shot("H3-planted", (8, "and"), look("axle", (48, -4, 18), 50, 8, 372, 0.07, away=2.2), "4\u00d7", subject="planted wheel", card_at=(8, "gets"), close=False),
    shot("I1-opens", (9,), look("axle", (-12, -10, 14), -44, 13, 335, 0.07, away=2.2), subject="ice wheel", close=False),
    shot("I2-locker", (9, "beat"), COLLAR, part="lock collar"),
    shot("I3-infinite", (9, "infinite"), look("open", (-60, 0, 70), -20, 9, 215, -0.03), "INFINITE BIAS", subject="bar board"),
    shot("I4-scrub", (9, "and", 2), CORNER, subject="corner", close=False, push=0.03),
    shot(REVEAL, (9, "that's"), OPEN, "TORSEN DIFFERENTIAL", push=0.0, subject="torsen differential", card_to=(9, "end", "differential")),
]
CARDS = [(s["card"], s["card_at"], s["card_to"] or (nxt["cue"] if nxt else (9, "end", "differential"))) for s, nxt in zip(SHOTS, SHOTS[1:] + [None]) if s["card"]]
CARDS = [(CARDS[0][0], CARDS[0][1], CARDS[1][2]), *CARDS[2:]]  # (the hook's card stands through its first two shots)
CAPTION_LOW = tuple(s["label"] for s in SHOTS)


# ---------------------------------------------------------------- one frame

REST = dict(side=0.0, ice=0.0, dry=0.0, slip=0.0, seated=1.0, swapped=1.0, wedge=0.0, locked=0.0, stack=1.0, worn=0.0, preload=0.0, wave=0.0, broken_at=10 ** 6, crumbs=0.0, creep=0.0, lift=0.0, brake=0.0,
            way=0.0, roll=0.0, scrub_from=1.0, low=1.0, high=1.0, stacked=0.0, bars_from="up", bracket=0.0, tower=1.0, tower_all=1.0, resist=1.0, props=(), hide=(), loads=())
ACTS = tuple(k for k in REST if k not in ("props", "hide", "loads", "bars_from"))
# (numbers in every frame's record, checked against the timeline by the assembly.) side: degrees the left side gear has turned in its housing; ice, dry: the two wheels; slip: the hub and
# its steel plates against the friction plates; way, roll: how far the axle has come round the corner, and what its wheels have turned; low, high: the bars, in units of the ice wheel's torque
TURNS_ICE, TURNS_DRY = 21, 3  # whole turns the two wheels make over the film (the loop); the side gears turn by half their difference, one each way


def step(turns) -> float:
    """Degrees a film frame of something that makes so many whole turns in the film."""
    return 360.0 * turns / frame_count()


def run_down(n: float, over: float) -> float:
    """Frames' worth of turning after n frames of something slowed to a stop over `over` frames."""
    u = max(0.0, min(1.0, n / over))
    return over * (u - u ** 3 + u ** 4 / 2)


def gained(n: float, over: float, more: float = 1.0) -> float:
    """Frames won, n frames after a start from rest that takes `over` frames."""
    v = max(0.0, min(1.0, n / over))
    return more * (over * (v ** 3 - v ** 4 / 2) + max(0.0, n - over))


BARS_FRONT = lambda x, y, turn=0.0: (("bars", x, y, turn),)  # noqa: E731  (beside the axle the board is turned to the lens)
OVER_UNIT, OVER_OPEN = (("tall bars", -28.0, 104.0, 0.0),), (("tall bars", 0.0, 80.0, 0.0),)
OVER_UNIT_LEFT = (("tall bars", -44.0, 104.0, 0.0),)  # (its long column clear of the ring gear's rim as E5 sees them)


FAR = 1.4  # (E5 and H2 stand twice as far off as E2: an arrow drawn at the close shots' size would be 70 px long there)


def pressing(k, big=1.0):
    """The load arrows of a pressed gear: along it onto the housing's face, and off the side gear's teeth into the housing's bore."""
    out = [(END_A - _t1 * 31.0 + _n1 * 17.0, _t1, 14.0 * k * big, sim.RED), (A1 + _n1 * 34.0 + _t1 * 4.0, _n1, 11.0 * k * big, sim.RED)]
    return tuple(o for o in out if o[2] > 1.5)


def pushing(k):
    """The one of them that lies on the picture when the pressed end is seen from above: over the worm, its tip behind the end that goes home
    (the gap and the face stay free), its tail over the captions."""
    return ((END_A - _t1 * 8.5 + to_lens(*FROM_ABOVE) * 14.0, _t1, 11.0 * k, sim.RED),) if k > 0.14 else ()


def _set_state(label, t, t0, t1) -> dict:
    """What has happened by film second t in this shot."""
    s = dict(REST)
    n, ice, dry = (t - t0) * FPS, step(TURNS_ICE), step(TURNS_DRY)
    side = (ice - dry) / 2
    clock = clock_of(label, t)

    def go(line, word, k=1, lead=-0.05, over=0.30):
        return ease((t - word_at(line, word, k) - lead) / over)

    def since(line, word, k=1, lead=0.0):
        return (t - word_at(line, word, k) - lead) * FPS

    s["set"] = "unit" if label[:2] in ("A1", "A3", "E1", "E2", "E3", "E4", "E5", "F1", "F2", "G1", "H2", "I5") else "open" if label[:2] in ("B1", "C1", "I2", "I3") else "pack" if label[0] == "D" else "corner" if label[:2] in ("C2", "I4") else "axle"
    s.update(side=side * clock, ice=ice * clock, dry=dry * clock)
    if label == "A2-wheels":
        g = go(1, "four", 1, -0.12, 0.42)
        s.update(high=1.0 + 3.0 * g, props=BARS_FRONT(-78.0, -100.0, -32.0), dry=dry * n, creep=math.radians(dry * n) * G.WHEEL_R)
    elif label == "A3-bars":  # (the short bar shivers with the slipping wheel; four times it, the long one)
        low = 1.0 + 0.035 * math.sin(2.1 * n)
        s.update(low=low, high=4.0 * low, props=BARS_FRONT(-34.0, -116.0, -20.0))
    elif label == "B1-open":  # one column of two parts into two of the same height
        s.update(props=OVER_OPEN, stacked=1.0 - go(2, "splits", 1, 0.05, 0.40), bars_from="side")
    elif label == "B2-ice":
        shrink = go(2, "caps", 1, -0.10, 0.45)
        s.update(low=2.2 - 1.2 * shrink, high=2.2 - 1.2 * shrink, props=BARS_FRONT(-60.0, -112.0, -46.0), ice=ice * n, dry=0.0)
    elif label == "B3-cap":
        s.update(stacked=ease((t - t0 - 0.02) / 0.42), bracket=go(2, "ice", 2, -0.12, 0.16), props=BARS_FRONT(0.0, -85.0), dry=0.0)
    elif label in ("C1-lock", "I2-locker"):  # the dogs find their gaps, then the collar goes home
        first, home = ((3, "lock"), (3, "solid")) if label[0] == "C" else ((9, "with"), (9, "locker"))
        touch = since(*first, 1, 0.02)
        s.update(side=side * min(0.0, touch), locked=0.46 * go(*first, 1, -0.04, 0.20) + 0.54 * go(*home, 1, 0.0, 0.12))
    elif label in ("C2-scrub", "I4-scrub"):
        a, b, line = (0.0, 1.0, 3) if label[0] == "C" else (0.38, 0.94, 9)
        start = 0.12 * FPS if label[0] == "C" else 0.0
        run = gained(n - start, 4.0) if label[0] == "C" else n
        whole = gained((t1 - t0) * FPS - start, 4.0) if label[0] == "C" else (t1 - t0) * FPS
        way = lambda q: a + (b - a) * q / whole  # noqa: E731
        q0 = (word_at(line, "scrub") + 0.02 - t0) * FPS
        s.update(way=way(run), roll=(way(run) - a) * (G.PATH[1] - G.PATH[0]) * G.RIN / G.CW_R, locked=1.0,
                 scrub_from=way(gained(q0 - start, 4.0) if label[0] == "C" else q0) if label[0] == "C" or t >= word_at(line, "scrub") else 1.0)
        if t < word_at(line, "scrub") + 0.02:
            s["scrub_from"] = 1.0
    elif label == "D1-stack":
        s.update(stack=0.0 + go(4, "stack", 1, -0.05, 0.55), slip=SLIP * gained(since(4, "slip", 1, -0.22), 4.0))
    elif label == "D2-stamp":
        s.update(slip=SLIP * n)
    elif label == "D3-wear":
        w = go(4, "wears", 1, -0.45, 0.85)
        s.update(slip=SLIP * n, worn=w, crumbs=max(0.0, since(4, "wears", 1, 0.02)), props=(("crumbs", 0.0, 0.0, 0.0),))
    elif label == "D4-preload":
        p = go(4, "preload", 1, 0.0, 0.25)
        first = word_at(4, "fights") + 0.04
        s.update(worn=0.0, preload=p, slip=SLIP * n, wave=0.5 * n, broken_at=math.floor(0.5 * (first - t0) * FPS + G.TRACE_N - 3), props=(("abs", 0.0, 0.0, 0.0),),
                 loads=tuple(((-32.0, -6.0 - 24.0 * math.sin(q), 40.0 * math.cos(q)), (1.0, 0, 0), 30.0 * p, sim.RED) for q in (0.35, 1.25)))
    elif label == "E1-swap":
        out = go(5, "swap", 1, 0.0, 0.62)
        s.update(swapped=out, seated=go(5, "for", 1, -0.05, 0.34))
        s["side"] = side * gained(since(5, "gears", 1, 0.10), 5.0)
    elif label == "E3-wedge":
        w = go(5, "wedge", 1, 0.0, 0.22)
        s.update(wedge=w, side=side * (0.45 * n), loads=pushing(w))
    elif label == "E4-proportion":  # a small torque, a small wedge; a big one, a big wedge: the bar and the arrows keep the same proportion
        a, b = go(5, "torque", 1, -0.05, 0.25), go(5, "resisting", 1, 0.0, 0.35)
        q = 0.30 * a + 0.70 * b
        s.update(wedge=q, resist=0.12 + 2.6 * q, side=side * 0.4 * n, loads=pressing(0.35 * a + 0.65 * b, 1.25), props=(("meter", 45.5, -78.0, 0.0),))
    elif label == "E5-four":
        g = ease((t - t0) / 0.55)
        s.update(wedge=1.0, low=1.0, high=1.0 + 3.0 * g, props=OVER_UNIT_LEFT, loads=pressing(1.0, FAR))
    elif label == "F1-ratio":
        s.update(high=3.35 + 0.65 * go(6, "four", 1, -0.10, 0.14), wedge=1.0, props=BARS_FRONT(0.0, -120.0))
    elif label == "F2-compare":
        s.update(tower_all=0.35 + 0.65 * ease((t - t0) / 0.40), tower=0.25 + 0.50 * go(6, "half", 1, -0.05, 0.60) + 0.25 * go(6, "pull", 1, -0.02, 0.24), wedge=1.0, props=(("towers", 0.0, -120.0, 0.0),))
    elif label == "G1-multiplies":  # one goes in, four come out: the ratio, drawn without a word
        a, b = ease((t - t0 - 0.02) / 0.20), go(7, "multiplies", 1, -0.08, 0.30)
        beat = 1.0 + 0.10 * math.sin(math.pi * go(7, "multiplies", 1, 0.25, 0.40))
        s.update(wedge=0.6, loads=((((-31.0, -36.0, 24.0), (1.0, 0.0, 0.0), 21.0 * a, sim.STEEL_BLUE),) + tuple(((50.0, -40.0 + 2.0 * k, 5.0 + 13.0 * k), (1.0, 0, 0), 21.0 * b * beat, sim.AMBER) for k in range(4))))
    elif label == "G2-zero":
        z = go(7, "four", 1, 0.10, 0.45)
        s.update(lift=go(7, "lift", 1, 0.0, 0.42), low=1.0 - z, high=4.0 * (1.0 - z), props=BARS_FRONT(-66.0, -106.0, -42.0), ice=ice * n, dry=0.0)
    elif label == "H1-brake":
        first = since(8, "brake", 1, 0.07)  # (the pads are on their way for four frames; the wheel slows from the moment they touch)
        s.update(lift=1.0, brake=go(8, "brake", 1, -0.05, 0.18), ice=ice * (min(n, n - first) + (run_down(first, 12.0) if first > 0 else 0.0)), dry=0.0)
    elif label == "H2-load":
        d, w = go(8, "drag", 1, 0.05, 0.25), go(8, "load", 1, -0.05, 0.28)
        slow = 0.35 * run_down(n, 36.0)  # the lifted wheel, in the air (its ice is away), dragged to a stop
        s.update(low=d, high=1.6 * w, wedge=w, side=side * slow, ice=ice * slow, dry=0.0, hide=("ice", "ice_base"), props=OVER_UNIT, loads=(((-80.0, -77.0, -6.0), (0.0, 0.0, -1.0), 40.0 * d, sim.STEEL_BLUE), *pressing(w, FAR)))
    elif label == "H3-planted":
        first = gained(since(8, "gets", 1, 0.02), 5.0)
        s.update(lift=1.0, brake=1.0, low=1.0, high=1.6 + 2.4 * go(8, "planted", 1, 0.0, 0.45), ice=0.0, dry=CRAWL * first, creep=math.radians(CRAWL * first) * G.WHEEL_R, props=BARS_FRONT(81.0, -112.0, 42.0))
    elif label == "I1-opens":  # the ice gives less than a quarter of what the dry side asks: it opens, and the dry side falls back to four times the little that is left
        less, opened = go(9, "pass", 1, 0.05, 0.55), go(9, "opens", 1, 0.0, 0.35)
        s.update(low=1.0 - 0.45 * less, high=4.0 - 1.8 * opened, ice=ice * gained(since(9, "opens", 1, 0.0), 6.0), dry=0.0, props=BARS_FRONT(-60.0, -110.0, -38.0))
    elif label == "I3-infinite":
        s.update(side=0.0, locked=1.0, low=1.0 - ease((t - t0 - 0.06) / 0.30), high=4.0, props=(("tall bars", -62.0, 70.0, 0.0),))  # (all there is goes to the wheel that grips)
    return s


SLIP = 2.6  # degrees a film frame the plates slip by (the ring for the sensor has a tooth every 7.5)
CRAWL = 2.2  # degrees a film frame the planted wheel turns as the axle creeps on


def clock_of(label, t) -> float:
    """Frames since frame 0; the last shot counts down to it: its gears and wheels meet the first shot's."""
    f = t * FPS
    return f - frame_count() if label == LOOP else f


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
    st.update(frame=f, clock=clock, segment=label, t=t, film_t=t, u=u, cam=cam, part=sh["part"], subject=(sh["subject"] or sh["part"]["name"],),
              card=None, card_age=0.0, fx=_fx(segs, seg["index"], f))
    for c in cards():
        if c["t0"] - 1e-9 <= t < c["t1"] - 1e-9 and shot_index is None:
            st.update(card=c["text"], card_age=t - c["t0"])
    st["events"] = events(st)
    return st


def events(st) -> dict:
    """Plain facts that flip when the thing said happens, read off the pose's own numbers."""
    return dict(growing=st["high"] > 1.1, split=st["stacked"] < 0.5, shrunk=st["low"] < 1.5, capped=st["bracket"] > 0.5, dogs=st["locked"] > 0.4, locked=st["locked"] > 0.95, turning=st["roll"] > 0.5,
                scrubbing=st["scrub_from"] < 1.0, stacked=st["stack"] > 0.5, worn=st["worn"] > 0.5, pressed=st["preload"] > 0.5, spoiled=st["wave"] + G.TRACE_N - 3 >= st["broken_at"], swapped=st["swapped"] > 0.5, seated=st["seated"] > 0.98,
                wedged=st["wedge"] > 0.5, full=st["high"] > 3.9, taller=st["tower"] > 0.9, zero=st["high"] < 0.2, lifted=st["lift"] > 0.5, biting=st["brake"] > 0.5, dragged=st["low"] > 0.5, creeping=st["creep"] > 0.5, opened=st["high"] < 3.1)


# ---------------------------------------------------------------- gates

PARTS = ["clutch pack", "worm gear", "torsen differential"]
PAYOFF = ["torsen"]
SECONDS = (55.0, 65.0)  # the brief's


def pace(segs=None):
    from benchmarks.hook_gate import length_rule, opening_rule, script_rule

    segs = segs or segments()
    lines = [b["narration_en"] for b in _audio()["beats"]]
    seconds, starts = total_seconds(), line_starts()
    script = script_rule(lines, PAYOFF, PARTS, starts, seconds)
    problems = opening_rule(segs, starts[1]) + length_rule(seconds, extended=seconds > 60.0) + script["problems"]
    if not SECONDS[0] <= seconds <= SECONDS[1]:
        problems.append(f"{seconds:.1f} s, outside the brief's {SECONDS[0]:g}-{SECONDS[1]:g} s")
    if any(c in spoken_text(line) for line in lines for c in "\u2014\u2013"):
        problems.append("a dash would be burned into the captions")
    if any("TORSEN" in c["text"] and c["t0"] < 0.70 * seconds for c in cards()):
        problems.append("a card gives the name away before the last 30 %")
    problems += [f"line {i}: a comma right after its first word" for i, line in enumerate(lines, 1) if line.split()[0].endswith(",")]
    cuts = 60 * (len(segs) - 1) / seconds
    n = sum(len(line.split()) for line in lines)
    wpm = 60 * n / seconds
    if not 150 <= wpm <= 215 or cuts < 18:
        problems.append(f"pace: {wpm:.0f} words and {cuts:.0f} cuts a minute")
    problems += [f"{s['label']} lasts {s['t1'] - s['t0']:.2f} s" for s in segs if not 0.9 <= s["t1"] - s["t0"] <= 3.6]
    close = sum(s["t1"] - s["t0"] for s in segs if s["shot"]["close"]) / seconds
    if close < 0.65:
        problems.append(f"part close-ups fill {close:.0%} of the film (at least 65 %)")
    return dict(status="FAIL" if problems else "PASS", problems=problems, script=script, shots=len(segs), cuts_per_min=round(cuts, 1), words=n, wpm=round(wpm, 1),
                payoff_at=round(line_starts()[8] / seconds, 3), seconds=seconds, closeup_share=round(close, 3), words_from="the plan's estimate" if estimated() else "the recording")


def scene_alignment(segs=None):
    segs = segs or segments()
    problems = [f"wrong shot for line {i}" for i, t in enumerate(line_starts(), 1)
                if not any(i in s["lines"] and s["t0"] <= t + 0.06 < s["t1"] for s in segs)]
    return dict(status="FAIL" if problems else "PASS", problems=problems)


def drawn(r) -> dict:
    """The state a frame's record was drawn from: the timeline's at that frame, under the record's own camera and numbers."""
    return {**frame_state(r["frame"]), **{k: r[k] for k in ("cam", *ACTS)}}


def bar_heights(st) -> dict:
    """The columns as they are drawn, in units of the ice wheel's torque, off the pose's own matrices."""
    P = sim.pose(st)
    return {n: round(float(np.linalg.norm(P[n][:3, 2])) / G.UNIT, 4) if n in P else 0.0 for n in ("Bar low", "Bar high", "Tower open low", "Tower open high", "Tower torsen low", "Tower torsen high", "Meter bar")}


def visible_action(rows=None):
    """What is said is what happens in its shot, read from the frames' own numbers."""
    rows = rows or [frame_state(f) for f in range(frame_count())]
    by = {}
    for r in rows:
        by.setdefault(r["segment"], []).append(r)
    problems = []

    def ev(name):
        return lambda a: not a[0]["events"][name] and a[-1]["events"][name]

    def still(key):
        return lambda a: max(r[key] for r in a) - min(r[key] for r in a) < 1e-6

    def turns(key, least=0.5):
        def ok(a):
            d = np.diff([r[key] for r in a])
            return len(d) > 0 and d.min() > -1e-6 and d.mean() >= least
        return ok

    def arrows(r):
        """How many load arrows are drawn: the renderer records their number, the timeline's own state carries the loads."""
        return r["loads"] if isinstance(r["loads"], int) else len(sim.arrows(r))

    def ratio(a, k):
        """High over low as drawn, on every frame."""
        return all(abs(h["Bar high"] / max(h["Bar low"], 1e-6) - k) < 0.01 for h in (bar_heights(drawn(r)) for r in a))

    def ends(a, low, high):
        h = bar_heights(drawn(a[-1]))
        return abs(h["Bar low"] - low) < 0.01 and abs(h["Bar high"] - high) < 0.01

    def compare(a):
        """Two units against five at the end: two and a half times."""
        h = bar_heights(drawn(a[-1]))
        two, five = h["Tower open low"] + h["Tower open high"], h["Tower torsen low"] + h["Tower torsen high"]
        return abs(two - 2) < 0.01 and abs(five / two - 2.5) < 0.01

    def in_proportion(a):
        """The resistance grows with the press: small, then big, on one straight line."""
        w, m = np.array([r["wedge"] for r in a]), np.array([bar_heights(drawn(r))["Meter bar"] for r in a])
        return w[-1] > 0.99 and 0.2 < w[len(w) // 3] < 0.45 and np.abs(m - (0.12 + 2.6 * w)).max() < 0.01

    def slams(a):
        """The dogs find their gaps, wait, and go home; from then on the gears stand still in their housing."""
        v = [r["locked"] for r in a]
        held = [r for r in a if r["locked"] > 0.4]
        return v[0] < 0.2 and v[-1] == 1.0 and any(0.44 < x < 0.48 for x in v) and still("side")(held)

    def scrubs(a):
        """Both wheels turn by one angle; the inner one rolls its way off exactly, the outer one's way is longer, and rubber stays behind it."""
        d = math.radians(a[-1]["roll"] - a[0]["roll"]) * G.CW_R
        way = math.radians((a[-1]["way"] - a[0]["way"]) * (G.PATH[1] - G.PATH[0]))
        return ev("scrubbing")(a) and abs(d - way * G.RIN) < 0.01 * d and way * G.ROUT > 1.5 * d and "Skid 03" in sim.pose(drawn(a[-1])) and "Skid 00" not in sim.pose(drawn(a[0]))

    def rolls(a):
        """The axle goes on by as much as the planted wheel turns."""
        return all(abs(r["creep"] - math.radians(r["dry"]) * G.WHEEL_R) < 1e-3 for r in a) and a[-1]["creep"] > 5

    for label, what, ok in [
        ("A1-hook", "the ice wheel spinning faster than the dry one from frame 0, under the number", lambda a: turns("ice", 3.0)(a) and a[-1]["ice"] > 4 * a[-1]["dry"] > 0 and a[0]["card"] == SHOTS[0]["card"]),
        ("A2-wheels", "one bar beside one, growing to four, and the axle creeping on its dry wheel", lambda a: ends(a, 1.0, 4.0) and ev("growing")(a) and rolls(a)), ("A3-bars", "four times the short bar on every frame, the ice wheel slipping", lambda a: ratio(a, 4.0) and turns("ice", 3.0)(a)),
        ("B1-open", "one column parted into two equal ones", lambda a: ev("split")(a) and ratio(a, 1.0)), ("B2-ice", "both bars down to one unit together, the ice wheel spinning", lambda a: ends(a, 1.0, 1.0) and ratio(a, 1.0) and turns("ice", 3.0)(a) and still("dry")(a)),
        ("B3-cap", "one on one in a bracket", lambda a: ev("capped")(a) and a[-1]["stacked"] == 1 and ends(a, 1.0, 1.0)), ("C1-lock", "the collar locking the axle", slams), ("C2-scrub", "the outer tyre scrubbing", lambda a: ev("turning")(a) and scrubs(a)),
        ("D1-stack", "the plates closing up, then slipping", lambda a: ev("stacked")(a) and a[0]["slip"] == 0 and a[-1]["slip"] > 15), ("D2-stamp", "the pack working", turns("slip", 1.0)), ("D3-wear", "the paper wearing thin", ev("worn")), ("D4-preload", "the plates pressed together, then the sensor's wave spoiled", lambda a: ev("pressed")(a) and ev("spoiled")(a)),
        ("E1-swap", "the plates leaving and the gears seating", lambda a: ev("swapped")(a) and ev("seated")(a)), ("E2-stamp", "the worm gears turning", turns("side", 1.0)), ("E3-wedge", "the gear pressed on the housing", ev("wedged")), ("E4-proportion", "the resistance in proportion to the torque", in_proportion),
        ("E5-four", "one against four", lambda a: ends(a, 1.0, 4.0)), ("F1-ratio", "the bar locking at four", lambda a: ev("full")(a) and ends(a, 1.0, 4.0)), ("F2-compare", "five units against two", compare), ("G1-multiplies", "one arrow in and four out", lambda a: arrows(a[-1]) == 5 and arrows(a[0]) <= 1 if "loads" in a[0] else True),
        ("G2-zero", "the wheel off the ground, both bars gone", lambda a: ev("lifted")(a) and ev("zero")(a) and ends(a, 0.0, 0.0) and turns("ice", 3.0)(a) and still("dry")(a)), ("H1-brake", "the pads biting and the wheel stopping", lambda a: ev("biting")(a) and a[-1]["ice"] - a[-2]["ice"] < 0.6),
        ("H2-load", "one unit of drag, and the gears pressed", lambda a: ev("dragged")(a) and ev("wedged")(a)), ("H3-planted", "four times that, and the axle creeping", lambda a: ends(a, 1.0, 4.0) and ev("creeping")(a) and rolls(a)),
        ("I1-opens", "less than a quarter of the dry side's, then the ice wheel running away", lambda a: ev("opened")(a) and any(r["low"] < 0.9 and r["high"] > 3.99 for r in a) and ratio(a[-2:], 4.0) and a[0]["ice"] == 0 and a[-1]["ice"] > 20),
        ("I2-locker", "the collar locking the axle", slams), ("I3-infinite", "four at the gripping wheel and none at the slipping one, the axle locked", lambda a: ends(a, 0.0, 4.0) and all(r["locked"] == 1 for r in a)), ("I4-scrub", "the outer tyre scrubbing again", scrubs),
        (LOOP, "the opening's own state", lambda a: turns("ice", 3.0)(a) and all(r["wedge"] == 0 and r["seated"] == 1 for r in a) and not a[-1]["card"]),
    ]:
        if not by.get(label) or not ok(by[label]):
            problems.append(f"{label} does not show {what}")
    if {(s["cam"]["loc"], s["cam"]["target"]) for s in SHOTS if s["label"] in ("C2-scrub", "I4-scrub")}.__len__() != 1 or {(s["cam"]["loc"], s["cam"]["target"]) for s in SHOTS if s["label"] in ("C1-lock", "I2-locker")}.__len__() != 1:
        problems.append("a view that comes back is not the same view")
    return dict(status="FAIL" if problems else "PASS", problems=problems)


# what turns, and how far apart its teeth stand (an element gear turns four times its side gear; the plates' hub carries the sensor's 48 teeth)
PITCH = {"side": min(360.0 / G.SIDE_Z, 360.0 / G.ELEMENT_Z / 4, 360.0 / G.SPUR_Z / 4), "ice": 360.0 / G.TREAD, "dry": 360.0 / G.TREAD, "slip": 7.5, "roll": 360.0 / G.TREAD}


def no_strobe(rows=None):
    """Nothing toothed is drawn turning by more than sim.STEP_SHARE of the way from one tooth to the next between two frames of a shot."""
    rows = rows or [frame_state(f) for f in range(frame_count())]
    worst = dict.fromkeys(PITCH, 0.0)
    for a, b in zip(rows, rows[1:]):
        if a["segment"] == b["segment"]:
            for k in worst:
                worst[k] = max(worst[k], abs(b[k] - a[k]))
    share = {k: worst[k] / p for k, p in PITCH.items()}
    problems = [f"{k} turns {v:.2f} of a tooth's spacing in a frame" for k, v in share.items() if v > sim.STEP_SHARE]
    return dict(status="FAIL" if problems else "PASS", problems=problems, share={k: round(v, 3) for k, v in share.items()})


def drift_time(frame, segment):
    return (frame - frame_count() if segment == LOOP else frame) / FPS


def loop_seam():
    """The last frame is one frame before frame 0: the same camera and state, the gears and the wheels one step back."""
    from .torsen_say_show import project

    a, b, c = frame_state(frame_count() - 1), frame_state(0), frame_state(1)
    problems = []
    if a["cam"]["loc"] != b["cam"]["loc"] or a["cam"]["target"] != b["cam"]["target"] or abs(a["cam"]["lens"] / b["cam"]["lens"] - 1) > 0.002:
        problems.append("the camera jumps")
    if any(a[k] != b[k] for k in ("set", "props", "hide", "loads", *(k for k in ACTS if k not in ("side", "ice", "dry")))) or a["card"]:
        problems.append("the opening's scene is not the last one")
    steps = {k: [b[k] - a[k], c[k] - b[k]] for k in ("side", "ice", "dry")}
    whole = {k: frame_count() * steps[k][0] / pitch for k, pitch in (("side", 360.0 / G.SIDE_Z), ("ice", 360.0), ("dry", 360.0))}
    if any(abs(p - q) > 1e-6 for p, q in steps.values()) or any(abs(v - round(v)) > 1e-6 for v in whole.values()):
        problems.append(f"the gears do not close: {whole}")
    pts = [project(s["cam"], sim.group_points(s, "torsen differential"))[0] for s in (a, b)]
    shift = float(np.linalg.norm(pts[0] - pts[1], axis=1).max()) / 2
    if shift >= 1.5:
        problems.append(f"the picture jumps {shift:.2f} px at the 540 px seam")
    return dict(status="FAIL" if problems else "PASS", problems=problems, step_deg={k: round(v[0], 3) for k, v in steps.items()}, whole={k: round(v, 6) for k, v in whole.items()}, camera_px=round(shift, 3))


def opening_rows(frames=None) -> list[dict]:
    """The opening frames' records for hook_gate.opening_hook, from the predicted picture (the assembly uses the rendered ones)."""
    from .torsen_say_show import box01

    return [{"frame": f, "segment": st["segment"], "parts": [{"subject_box": box01(st, st["subject"][0])}]}
            for f in frames or range(FPS) for st in [frame_state(f)]]


def opening_hook():
    from benchmarks import hook_gate

    return hook_gate.opening_hook(opening_rows(range(int(segments()[0]["t1"] * FPS) + 2)), segments(), line_starts()[1], FPS)


def _frames(s):
    return [f for f in range(math.ceil(s["t0"] * FPS - 1e-9), math.ceil(s["t1"] * FPS - 1e-9)) if f < frame_count()]


def part_closeup():
    from benchmarks import hook_gate

    from .torsen_say_show import box01

    shots = []
    for s in segments():
        if s["shot"]["part"]:
            fs = _frames(s)
            fs = sorted({fs[0], fs[len(fs) // 2], fs[-1]} | set(fs[len(fs) // 2:][::6]))
            shots.append({"label": s["label"], "part": s["shot"]["part"]["name"], "boxes": [box01(frame_state(f), s["shot"]["part"]["name"]) for f in fs]})
    return hook_gate.part_closeup(shots)


def caption_clear():
    """The subject of every shot stands above the captions: at least 60 % of its height in the picture is over the band's top."""
    from .torsen_say_show import box01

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
MOMENTS = {"A2-wheels": ("times", 1, 0.20), "B1-open": ("evenly", 1, 0.10), "B2-ice": ("whole", 1, 0.15), "B3-cap": ("wheel's", 1, 0.15), "C1-lock": ("solid", 1, 0.30), "C2-scrub": ("scrub", 1, 0.45), "D1-stack": ("slip", 1, 0.25), "D3-wear": ("wears", 1, 0.45),
           "D4-preload": ("abs", 1, 0.35), "E1-swap": ("gears", 1, 0.45), "E3-wedge": ("against", 1, 0.20), "E4-proportion": ("resisting", 1, 0.45), "F1-ratio": ("one", 1, 0.10), "F2-compare": ("open", 1, 0.10), "G1-multiplies": ("multiplies", 1, 0.35),
           "G2-zero": ("zero", 1, 0.25), "H1-brake": ("brake", 1, 0.25), "H2-load": ("load", 1, 0.25), "H3-planted": ("times", 1, 0.30), "I1-opens": ("again", 1, 0.15), "I2-locker": ("locker", 1, 0.40), "I4-scrub": ("back", 1, 0.25)}
MORE = {"E1-swap": (("plates", 1, -0.05), ("for", 1, 0.06)), "C2-scrub": (("turn", 1, 0.30), ("corner", 1, 0.20)), "E4-proportion": (("torque", 1, 0.35),), "G2-zero": (("lift", 1, 0.35),), "D1-stack": (("stack", 1, 0.05),), "B1-open": (("differential", 1, 0.10),)}  # second looks


def still_frames():
    """(frame, label): frame 1's picture, each moment something opens, closes or stops, one look at every other shot, the last frame."""
    out = []
    for s in segments():
        fs, m = _frames(s), MOMENTS.get(s["label"])
        f = round((word_at(s["lines"][0], m[0], m[1]) + m[2]) * FPS) if m else fs[int(0.62 * len(fs))]
        f = 0 if s["label"] == "A1-hook" else f
        out.append((min(max(f, fs[0]), fs[-1]), s["label"]))
        for word, k, after in MORE.get(s["label"], ()):
            out.append((min(max(round((word_at(s["lines"][0], word, k) + after) * FPS), fs[0]), fs[-1]), s["label"] + " (on its way)"))
    out.append((frame_count() - 1, "last frame"))
    return sorted(dict(out[::-1]).items())


def validate():
    return {fn.__name__: fn() for fn in (pace, opening_hook, first_second, part_closeup, caption_clear, scene_alignment, visible_action, no_strobe, loop_seam)}


if __name__ == "__main__":
    from . import torsen_say_show

    checks = validate()
    said = torsen_say_show.predict()
    checks["say_show (level A: predicted, visibility not measured)"] = {"status": said["status"], "problems": said["problems"], "claims": len(torsen_say_show.CLAIMS)}
    print(json.dumps(checks, indent=2))
    raise SystemExit(any(r["status"] != "PASS" for r in checks.values()))
