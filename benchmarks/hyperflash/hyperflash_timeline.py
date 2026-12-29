"""EP.80. Cuts keyed to the narration's words: Andrew's measured ones once the capture is in the repo, the plan's estimate until then.

Two clocks, both functions of film time alone (docs/episodes/ep80-plan.md, "Decisions"): the fast one goes round CYCLES whole times over the film
and is bright for the first 40 % of a turn; the normal one is 2.2 times as slow and bright for half of it. A shot that blinks starts on the
first frame of a bright phase, so its cut is moved to the nearest one (blinks)."""

from __future__ import annotations

import functools
import json
import math
import re
from pathlib import Path

import numpy as np

from . import hyperflash_geom as G
from . import hyperflash_sim as sim
from .build_audio import GAP_S, TAIL_S, spoken_text

FPS = 24
AUDIO_DIR = Path(__file__).resolve().parents[2] / "examples/episodes/ep80-audio"
REVEAL, LOOP = "G2-relay", "G3-loop"
TRANS_FRAMES = 3
LEAD_S = 0.06
CHAR_S, STOP_S, REST_S = 0.0560, 0.04, 0.39  # Andrew, fitted to EP.73's nine recorded lines: seconds a letter, a tightened pause, the rest between lines
CYCLES = 189  # whole turns of the fast clock over the film: frame N would be frame 0 again
FAST_ON, NORM_ON = 0.40, 0.50  # the shares of a turn that are bright (the datasheet's duty cycles, a lamp out and none)


def estimated() -> bool:
    """Whether the film still runs on the plan's estimated words (no recording built yet)."""
    return not (AUDIO_DIR / "audio-validation.json").exists()


def measured() -> bool:
    """Whether every cut is timed on the recording's own words."""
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
    from benchmarks.hyperflash.build_audio import onset_words, tighten_words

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


# ---------------------------------------------------------------- the two clocks


def period(clock: str) -> float:
    """Seconds a turn of a clock takes: the fast one goes round CYCLES times over the film, the normal one is 2.2 times as slow."""
    p = film_seconds() / CYCLES
    return p if clock == "fast" else sim.FASTER * p


def phase(t: float, clock: str) -> float:
    return round(t / period(clock), 9) % 1.0


def bright(t: float, clock: str) -> bool:
    return clock == "hold" or phase(t, clock) < (FAST_ON if clock == "fast" else NORM_ON)


def since(t: float, clock: str) -> float:
    """Seconds since the lamps last switched, on or off."""
    if clock == "hold":
        return 9.0
    p, on = phase(t, clock), FAST_ON if clock == "fast" else NORM_ON
    return (p if p < on else p - on) * period(clock)


def blink_start(t: float, clock: str) -> float:
    """The start of the bright phase nearest to t."""
    return t if clock == "hold" else max(0, round(t / period(clock))) * period(clock)


def snap_time(line: int, word: str, k: int = 1) -> float:
    """The frame a filament parts on, by the word it is said on: while it is lit on the normal clock (it breaks hot), and, where the word is long
    enough for it, early in a bright phase of the fast clock that takes over, so that the other bulb is seen to stay lit."""
    a, b = word_at(line, word, k), word_end(line, word, k)
    fs = [f / FPS for f in range(math.ceil((a - 0.02) * FPS), math.floor((b + 0.18) * FPS) + 1)]
    lit = [t for t in fs if 0.03 < phase(t, "norm") < 0.44]
    return next((t for t in lit if phase(t, "fast") < 0.20), (lit or fs)[0])


# ---------------------------------------------------------------- cameras


def look(aim, az, el, width, lift=0.0, roll=0.0, away=2.6, station="unit"):
    """A camera on a point (units): az degrees round from straight in front of the cut (positive: toward the bulbs' side), el degrees up, its
    picture `width` units across at the aim, standing `away` widths off; the aim sits lift of the picture's height above its middle (the
    captions take the lower third)."""
    a, e = math.radians(az), math.radians(el)
    d = np.array([math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)])
    up = np.array([0, 0, 1.0]) - d * d[2]
    at_ = G.world(station, aim) - up / np.linalg.norm(up) * lift * width * G.K * 16 / 9
    loc = at_ + away * width * G.K * d
    return dict(loc=tuple(round(float(v), 6) for v in loc), target=tuple(round(float(v), 6) for v in at_), lens=round(36 * away, 4), fstop=0.0, roll=roll)


def shot(label, cue, cam, beat="hold", card="", part=None, push=0.05, close=None, card_from=None, card_to=None, subject=None, out=None):
    return dict(label=label, cue=cue, lines=[1 if cue == 0.0 else cue[0]], cam=cam, beat=beat, card=card, card_from=card_from or label, card_to=card_to, subject=subject,
                part=dict(name=part, groups=[part]) if part else None, out=out, circle=None, push=push, close=bool(part) if close is None else close)


U = lambda u, w, d=4.0: tuple(G.on_board(u, w, d))  # noqa: E731  (a point of the board, in the unit's frame)
SHUNT_AT, BAR_AT, COMP_AT, OSC_AT = U(27.0, G.SHUNT["w"]), U(G.BAR["u"], G.BAR["w0"] + 14.0), U(44.0, G.COMP["w"]), U(48.0, (G.OSC["w0"] + G.OSC["w1"]) / 2)
FIL_AT, LEFT_AT, RIGHT_AT = (G.BULB_A[0] + 0.4, G.BULB_A[1], G.FIL_Z), (*G.BULB_A, 40.0), (*G.BULB_B, 40.0)
ARROW_AT, CLUSTER_AT = (G.ARROW["x"], G.CLUSTER["y"], G.ARROW["z"]), (43.6, G.CLUSTER["y"], 89.0)

OPEN_AIM, OPEN_AZ, OPEN_EL, OPEN_W, OPEN_LIFT, OPEN_ROLL = (3.8, 8.0, 56.0), -3.0, 8.0, 169.0, 0.085, 6.0
OPEN_MOVE = dict(push=0.03, turn=1.2, back=0.03, turn_back=-1.2)  # a slow push of 3 percent, and the same coming into the seam


def opening(tau, before, after):
    """The first shot's camera tau seconds after frame 0, and the last shot's (tau below 0): one move that stands still for the two frames round
    the seam, so that the loop is no cut."""
    g = (max(0.0, abs(tau) - 0.09) / ((after if tau > 0 else before) - 0.09)) ** 1.35
    m = OPEN_MOVE
    cam = look(OPEN_AIM, OPEN_AZ + g * (m["turn"] if tau > 0 else m["turn_back"]), OPEN_EL, OPEN_W, OPEN_LIFT, OPEN_ROLL)
    cam["lens"] = round(cam["lens"] * (1 + (m["push"] if tau > 0 else -m["back"]) * g), 5)
    return cam


OPEN = look(OPEN_AIM, OPEN_AZ, OPEN_EL, OPEN_W, OPEN_LIFT, OPEN_ROLL)
RATE_CARD, NAME_CARD = "2.2\u00d7 FLASH RATE", "ELECTRONIC FLASHER RELAY"
SHOTS = [
    shot("A1-hook", 0.0, OPEN, "fast", RATE_CARD, push=0.0, subject="whole unit", card_to="B1-outside"),
    shot("A2-snap", (1, "not"), look(FIL_AT, -9, 5, 26.0, 0.03), "fast", part="filament", push=0.10),
    shot("A3-tell", (1, "the"), look((42.0, 18.0, 76.0), 9, 5, 70.0, 0.06), "fast", part="arrow", push=0.06),
    shot("B1-outside", (2,), look((-40.0, 60.0, 260.0), 132, 6, 1850.0, 0.07, station="car", away=1.7), "fast", subject="car", push=0.10),
    shot("B2-arrow", (2, "all"), look((38.0, 20.0, 89.0), -7, 3, 56.0, 0.10), "fast", part="arrow", push=0.07),
    shot("B3-question", (2, "so"), look((-16.0, -20.0, 58.0), 22, 9, 122.0, 0.06), "fast", part="flasher housing", push=0.08),
    shot("C1-measure", (3,), look(U(31.0, 17.0), -12, 10, 84.0, 0.13), part="shunt", push=0.08),
    shot("C2-twobulbs", (3, "21-watt"), look((18.0, -6.0, 44.0), 7, 9, 116.0, 0.07), "norm", part="bulbs", push=0.05),
    shot("C2b-draw", (3, "volts"), look((43.5, 14.0, 62.0), -6, 6, 92.0, 0.10), "norm", part="ammeter", push=0.05),
    shot("C3-onedies", (3, "one"), look(FIL_AT, 10, 6, 28.0, 0.045), "snap", "3.5 A \u2192 1.75 A", part="filament", push=0.08, card_to="D1-shunt"),
    shot("C4-stillshines", (3, "not"), look((44.0, 6.0, 40.0), -8, 8, 69.0, 0.06), "fast", part="right bulb", push=0.06),
    shot("D1-shunt", (4,), look(SHUNT_AT, -20, 13, 72.0, 0.08), card="30 m\u03a9 SHUNT", part="shunt", push=0.10, card_to="D3-tenthvolt"),
    shot("D2-thatshunt", (4, "that's"), look(SHUNT_AT, 16, 11, 60.0, 0.08), part="shunt", push=0.08),
    shot("D3-tenthvolt", (4, "two"), look(U(24.0, 27.0), -12, 9, 62.0, 0.09), part="shunt", push=0.05),
    shot("D4-half", (4, "one"), look(U(20.0, 33.0), 9, 8, 55.0, 0.08), part="volt bar", push=0.05),
    shot("E1-trip", (5,), look(U(33.5, 44.0), -10, 8, 66.0, 0.05), card="81 mV = 2.7 A", part="comparator", push=0.07, card_to="E3-thatscomp"),
    shot("E2-middle", (5, "2.7"), look((-20.0, 0.0, 60.0), 6, 6, 88.0, 0.05), part="scale bar", push=0.05),
    shot("E3-thatscomp", (5, "that's"), look(COMP_AT, 18, 9, 58.0, 0.05), card="COMPARATOR", part="comparator", push=0.08, card_to="E4-oscillator"),
    shot("E4-oscillator", (5, "the", 4), look(OSC_AT, -8, 7, 58.0, 0.05), part="oscillator", push=0.07),
    shot("E5-arrowraces", (5, "and"), look((45.0, 18.0, 74.0), -12, 6, 68.0, 0.05), "fast", part="arrow", push=0.07),
    shot("F1-alarm", (6,), OPEN, "fast", subject="whole unit", push=0.05),
    shot("F2-nocheck", (6, "it"), look((-12.0, 8.0, 40.0), 8, 10, 106.0, 0.08), part="shunt", push=0.05),
    shot("F3-led", (6, "current", 1, 0.25), look((32.0, 6.0, 42.0), -10, 8, 45.0, 0.04), part="led bulb", push=0.06),
    shot("F4-dead", (6, "and"), look((1.5, 12.0, 70.0), 4, 7, 95.0, 0.03), "norm", "FALSE ALARM", part="comparator", push=0.05, card_from=(6, "and"), card_to="G1-recap"),
    shot("G1-recap", (7,), look(U(33.5, 42.0), -10, 9, 91.0, 0.12), subject="board", push=0.07, close=True),
    shot(REVEAL, (7, "that's"), look((-26.0, 10.0, 56.0), 14, 9, 112.0, 0.06), "fast", NAME_CARD, part="flasher housing", push=0.06, card_to=(7, "set")),
    shot(LOOP, (7, "all"), OPEN, "snap", push=0.0, subject="whole unit"),
]
CAPTION_LOW = tuple(s["label"] for s in SHOTS)
RUN_ON = ()  # (every cut is a cut)


@functools.lru_cache(maxsize=None)
def segments() -> tuple:
    clock = {"snap": "norm"}
    tt = [0.0] + [blink_start(at(s["cue"]), clock.get(s["beat"], s["beat"])) for s in SHOTS[1:]] + [film_seconds()]
    return tuple({"label": s["label"], "t0": tt[i], "t1": tt[i + 1], "lines": s["lines"], "part": s.get("part"), "shot": s, "index": i,
                  "reveal": s["label"] == REVEAL} for i, s in enumerate(SHOTS))


def _when(ref) -> float:
    """A shot's own start by its label, or a cue."""
    return next(s["t0"] for s in segments() if s["label"] == ref) if isinstance(ref, str) else at(ref)


CARDS = [(s["card"], s["card_from"], s["card_to"]) for s in SHOTS if s["card"]]
AGAIN = (RATE_CARD, (5, "2.2"), 0.64)  # the opening's card lit up once more for this long as its number is said: the same card, no new one


@functools.lru_cache(maxsize=None)
def _cards() -> tuple:
    return tuple((txt, _when(a), min(_when(e), film_seconds())) for txt, a, e in CARDS)


def cards() -> list[dict]:
    return [{"text": txt, "t0": a, "t1": e} for txt, a, e in _cards()]


def again(t: float) -> dict | None:
    """The opening's card on its second, short showing: {text, age, left} at film second t."""
    text, cue, held = AGAIN
    age = t - at(cue)
    return dict(text=text, age=age, left=held - age) if -1e-9 <= age < held else None


ease = _ease = sim.ease


def _fx(segs, i: int, f: int) -> dict:
    """The edit's own layer: straight cuts, no drawn mark."""
    return {"flash": 0.0, "trans": None, "draw": []}


# ---------------------------------------------------------------- the instruments' places


def corner(cam, px, py, half_px, y, half, side=0):
    """An instrument that is seen at (px, py) of the 1080 x 1920 picture, `half_px` pixels to each side of its middle, standing in the plane y (units)
    and turned to the lens: (x, y, z, degrees about the upright, its size, how far its arm reaches to a post past the picture's edge: 0 on its own
    post, else toward `side`). half: its own half width in units."""
    eye, k = np.asarray(cam["loc"], float), G.K
    f = np.subtract(cam["target"], eye)
    f = f / np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1.0])
    r /= np.linalg.norm(r)
    up, a = np.cross(r, f), math.radians(cam.get("roll", 0.0))
    r, up = math.cos(a) * r + math.sin(a) * up, math.cos(a) * up - math.sin(a) * r
    lens = 1080 * cam["lens"] / 36
    d = f + (px - 540) / lens * r + (960 - py) / lens * up
    far = (y * k - eye[1]) / d[1]
    p = (eye + far * d) / k
    to = eye - (eye + far * d)
    return tuple(round(float(v), 5) for v in (*p, math.degrees(math.atan2(to[0], -to[1])), half_px * far / lens / (half * k), side and side * ((1080 - px if side > 0 else px) + 170) * far / lens / k))


PLACES = {  # shot: ((which, px, py, half its width in px, plane, the side its arm comes from: over 1 for a longer arm, past what stands beside it),)
    "C2b-draw": (("ammeter", 540, 520, 235, 58.0, 0),), "C3-onedies": (("ammeter", 880, 1400, 150, 3.2, 4.8),), "C4-stillshines": (("ammeter", 800, 330, 160, 58.0, 0),),
    "E2-middle": (("scale", 540, 640, 430, -44.0, 1),),
}


@functools.lru_cache(maxsize=None)
def props(label) -> tuple:
    cam = next(s for s in SHOTS if s["label"] == label)["cam"]
    return tuple((kind, *corner(cam, px, py, half_px, y, G.DIAL_R if kind == "ammeter" else G.SCALE_W / 2 + 5.0, side)) for kind, px, py, half_px, y, side in PLACES.get(label, ()))


# ---------------------------------------------------------------- one frame


def gained(s: float, over: float) -> float:
    """The integral of ease(s / over) from 0 to s."""
    v = max(0.0, min(1.0, s / over))
    return over * (v ** 3 - v ** 4 / 2) + max(0.0, s - over)


WITH_LED = ("module", "led", "bulb b", "wires", "cluster")
STILL = ("module", "bulb a", "bulb b", "wires")  # shots that hold the lamps lit have no arrow in them: where one stands, it blinks
SETS_OF = {"A2-snap": ("bulb a", "bulb b", "wires", "module"), "B1-outside": ("car",), "B2-arrow": ("module", "cluster"), "B3-question": ("module", "shut", "panel"), "C2-twobulbs": ("module", "bulb a", "bulb b", "wires", "battery"), "C2b-draw": ("module", "bulb a", "bulb b", "wires"), "C3-onedies": ("module", "bulb a", "bulb b", "wires"),
           "C4-stillshines": ("module", "bulb a", "bulb b", "wires"), "E2-middle": STILL, "F2-nocheck": STILL, "F3-led": ("module", "led", "clamp", "wires"), "F4-dead": WITH_LED}
REST = dict(whole=False, droop=sim.DROP, led=0.0, led_on=0.0, amps=sim.ONE_A, cur=sim.ONE_A, cur_a=0.0, mv=sim.millivolts(sim.ONE_A), marker=sim.ONE_A, trip=1.0, osc=sim.FASTER, front=1.0, sense=0.0, spot=0.0, blinks=0)
ACTS = ("amps", "cur", "cur_a", "mv", "marker", "trip", "osc", "front", "sense", "spot", "droop", "led", "led_on", "lit", "glow_a", "glow_b", "arm", "flow", "scroll")
# (numbers in every frame's record, checked against the timeline by the assembly.) amps: the ammeter's needle; cur, cur_a: the current the board's track and the left
# lamp's wire are drawn with; mv: the voltage bar; marker: the scale's pointer, amperes; trip: the comparator's lamp; osc: the oscillator's pace, 1..2.2; front: how far the
# current's light has run along the board, 0..1; sense: the sense leads' light; spot: which block the recap points at; droop: the loose filament end; led: how far the LED bulb
# is from home; lit: arrow, wires and tracks on or off; glow_a, glow_b: the filaments, which cool behind the switch; arm: the relay's lever, degrees open; flow: the arrowheads'
# place, a share of their spacing; scroll: the pulses that have left the oscillator
PULSES = 1.8  # pulses across the oscillator's window at its own pace
COOLS = 0.055  # seconds a filament takes to fall to a third
FLOWS = 1.12  # units a film frame the arrowheads move


@functools.lru_cache(maxsize=None)
def heads() -> int:
    """Arrowheads that pass a point over the film: a whole number, so that frame N is frame 0."""
    return round(frame_count() * FLOWS / G.PITCH)


def snap_of(label) -> float | None:
    return {"C3-onedies": lambda: snap_time(3, "dies"), LOOP: lambda: snap_time(7, "is")}.get(label, lambda: None)()


def fallen(d: float) -> float:
    """How far a loose filament end has swung down d seconds after it let go: it overshoots once and hangs."""
    return 0.0 if d <= 0 else sim.DROP * (1 - math.exp(-d / 0.085) * math.cos(2 * math.pi * 3.0 * d))


def _set_state(label, t, t0, t1) -> dict:
    """What has happened by film second t in this shot."""
    s = dict(REST, sets=SETS_OF.get(label, sim.UNIT), props=props(label))
    beat = next(q["beat"] for q in SHOTS if q["label"] == label)

    def go(line, word, k=1, lead=-0.05, over=0.30):
        return ease((t - word_at(line, word, k) - lead) / over)

    clock = beat
    part = snap_of(label)
    two = dict(whole=True, cur=sim.TWO_A, cur_a=sim.ONE_A, mv=sim.millivolts(sim.TWO_A), trip=0.0, osc=1.0, amps=sim.TWO_A)
    if part is not None:  # both bulbs live on the normal clock, until the left filament parts
        clock = "norm" if t < part - 1e-9 else "fast"
        if clock == "norm":
            s.update(two)
        s["droop"] = 0.0
    if label == "A1-hook":
        s["droop"] = 0.0  # a hair's gap: the last shot's own state
    elif label == "A2-snap":  # the loose end lets go
        s["droop"] = fallen(t - word_at(1, "out") + 0.02)
    elif label == "C1-measure":
        s.update(two, front=0.04 + 0.96 * ease((t - t0 - 0.10) / (word_end(3, "current") + 0.08 - t0)))
    elif label == "C2-twobulbs":
        s.update(two)
    elif label == "C2b-draw":  # the needle sets off with the cut and lands on the word
        s.update(two, amps=sim.TWO_A * ease((t - t0 + 0.04) / (word_end(3, "draw") - 0.02 - t0)))
    elif label == "C3-onedies":
        if clock == "fast":  # (the break is seen white hot for a frame, then the loose end falls)
            s["droop"] = fallen(t - part - 1.5 / FPS)
            s["amps"] = sim.TWO_A - (sim.TWO_A - sim.ONE_A) * ease((t - part) / (word_at(3, "1.75") + 0.30 - part))
    elif label == "D1-shunt":  # the current comes up to the strip, and through it
        s.update(two, front=0.16 + 0.84 * go(4, "runs", 1, -0.02, 0.50), mv=0.0)
    elif label == "D2-thatshunt":
        s.update(two, mv=0.0, sense=ease((t - t0 - 0.10) / 0.30))
    elif label == "D3-tenthvolt":
        s.update(two, sense=1.0, mv=sim.millivolts(sim.TWO_A) * go(4, "put", 1, -0.24, 0.42))
    elif label == "D4-half":
        k = go(4, "half", 1, -0.18, 0.34)
        s.update(two, sense=1.0, cur=sim.TWO_A - sim.ONE_A * k, cur_a=sim.ONE_A * (1 - k), whole=k < 0.5, mv=sim.millivolts(sim.TWO_A - sim.ONE_A * k))
    elif label in ("E1-trip", "E2-middle", "F4-dead"):
        a, b = {"E1-trip": (word_at(5, "trips"), 0.34), "E2-middle": (word_at(5, "amps"), 0.80), "F4-dead": (word_at(6, "reads") - 0.02, 0.26)}[label]
        low = sim.ONE_A if label != "F4-dead" else sim.ONE_A + LED_A
        amps = sim.TWO_A - (sim.TWO_A - low) * ease((t - a) / b)
        s.update(cur=amps, marker=amps, mv=sim.millivolts(amps), trip=float(amps < sim.TRIP_A), osc=1.0, sense=1.0)
        if label == "F4-dead":
            s.update(cur_a=LED_A, led_on=1.0)
            clock = "fast" if s["trip"] else "norm"
            s["osc"] = sim.FASTER if s["trip"] else 1.0
    elif label == "E3-thatscomp":
        s.update(osc=1.0, sense=1.0)
    elif label == "E4-oscillator":
        s.update(osc=1.0 + (sim.FASTER - 1.0) * go(5, "runs", 1, -0.12, 0.34))
    elif label == "F2-nocheck":
        s.update(sense=1.0)
    elif label == "F3-led":
        home = word_at(6, "put") + 0.20
        s.update(led=16.0 * (1 - ease((t - t0 - 0.02) / (home - t0 - 0.02))), cur=sim.ONE_A + LED_A * (t > home), cur_a=LED_A * (t > home + 0.05), led_on=ease((t - home - 0.05) / 0.06), mv=sim.millivolts(sim.ONE_A))
        s["led"] = round(s["led"], 6)
    elif label == "G1-recap":
        s.update(sense=1.0, spot=1.0 + ease((t - word_at(7, "comparator") + 0.14) / 0.20) + ease((t - word_at(7, "oscillator") + 0.14) / 0.20), front=0.10 + 0.90 * ease((t - t0 - 0.04) / 0.45))
    on = bright(t, clock)
    gone = since(t, clock)
    lag = 1.0 if on else math.exp(-gone / COOLS)
    s.update(lit=float(on), glow_b=lag, glow_a=lag if s["whole"] else 0.0, arm=0.0 if on else G.ARM_OPEN * ease(gone / 0.045), flow=round(heads() * t / film_seconds() % 1.0, 9))
    if part is not None and clock == "fast":  # (the break itself: white hot for a frame or two, then nothing)
        s["glow_a"] = 1.6 * math.exp(-(t - part) / 0.040) if t - part < 0.25 else 0.0
    if label == "E4-oscillator":
        a = word_at(5, "runs") - 0.12
        s["scroll"] = (t + (sim.FASTER - 1.0) * gained(t - a, 0.34)) / period("norm")
    else:
        s["scroll"] = t / period("fast" if s["osc"] > 1.5 else "norm")
    s["scroll"] = round(s["scroll"] % 1.0, 9)
    s["blinks"] = _relit(t0, t, clock)
    return s


LED_A = 0.16  # amperes the LED bulb's own hair of light is drawn with (no number is said of it: "too little")


def _relit(t0, t, clock) -> int:
    """How often the lamps have come on again since the cut."""
    return 0 if clock == "hold" else math.floor(t / period(clock) + 1e-6) - math.floor(t0 / period(clock) + 1e-6)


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
    if label in ("A1-hook", LOOP):
        cam = opening(t if label == "A1-hook" else t - film_seconds(), segs[-1]["t1"] - segs[-1]["t0"], segs[0]["t1"] - segs[0]["t0"])
    else:
        cam = dict(sh["cam"])
        cam["lens"] = round(cam["lens"] * (1 + sh["push"] * u), 5)
    st.update(set="yard" if "car" in st["sets"] else "bench", frame=f, segment=label, t=t, film_t=t, u=u, cam=cam, part=sh["part"], subject=(sh["subject"] or sh["part"]["name"],),
              card=None, card_age=0.0, again=None if shot_index is not None else again(t), fx=_fx(segs, seg["index"], f))
    for c in cards():
        if c["t0"] - 1e-9 <= t < c["t1"] - 1e-9 and shot_index is None:
            st.update(card=c["text"], card_age=t - c["t0"])
    st["events"] = events(st)
    return st


def events(st) -> dict:
    """Plain facts that flip when the thing said happens, read off the pose's own numbers."""
    parted = ("bulb a" in st["sets"]) and not st["whole"]
    return dict(bulb_out=parted and sim.gap(st["droop"]) > 1.5, relit=st["blinks"] >= 1, relit_2=st["blinks"] >= 2, relit_3=st["blinks"] >= 3, through=st["front"] > THROUGH, two_amps=st["amps"] > sim.TWO_A - 0.05,
                snap=parted, halved=st["amps"] < sim.ONE_A + 0.05, bar_full=st["mv"] > 0.97 * sim.millivolts(sim.TWO_A), bar_half=st["mv"] < sim.millivolts(sim.ONE_A) + 0.8,
                trips=st["trip"] > 0.5, crossed=st["marker"] < sim.TRIP_A, osc_22=st["osc"] > sim.FASTER - 0.05, led_in="led" in st["sets"] and st["led"] < 0.05, led_lit=st["led_on"] > 0.5,
                false_trip="led" in st["sets"] and st["trip"] > 0.5, second=st["spot"] > 1.5, third=st["spot"] > 2.5, snap_loop=parted)


WAY = G.way_end("Trace exit")  # units of light from the board's foot to its edge
THROUGH = (G.way_end("Trace strip") + 1.0) / WAY  # the current is past the shunt's strip


# ---------------------------------------------------------------- gates

PARTS = ["shunt", "comparator", "electronic flasher relay"]
PAYOFF = ["electronic flasher relay"]
KEPT = re.compile(r"\b(flasher|relay)\b", re.I)  # words nothing in the film may say before the last line
SECONDS = (55.0, 60.0)  # the brief's


def pace(segs=None):
    from benchmarks.hook_gate import length_rule, opening_rule, script_rule

    segs = segs or segments()
    lines = [b["narration_en"] for b in _audio()["beats"]]
    seconds, starts = total_seconds(), line_starts()
    script = script_rule(lines, PAYOFF, PARTS, starts, seconds)
    problems = opening_rule(segs, starts[1]) + length_rule(seconds) + script["problems"]
    if not SECONDS[0] <= seconds <= SECONDS[1]:
        problems.append(f"{seconds:.1f} s, outside the brief's {SECONDS[0]:g}-{SECONDS[1]:g} s")
    if any(c in line for line in lines for c in "\u2014\u2013"):
        problems.append("a dash in the narration (it would be burned into the captions)")
    if any(KEPT.search(line) for line in lines[:-1]):
        problems.append("a line before the last gives the name away")
    if any(KEPT.search(c["text"]) and c["t0"] < max(starts[-1], 0.70 * seconds) for c in cards()):
        problems.append("a card gives the name away before the last line")
    problems += [f"line {i}: a comma right after its first word" for i, line in enumerate(lines, 1) if line.split()[0].endswith(",")]
    cuts = 60 * len(segs) / seconds
    n = sum(len(line.split()) for line in lines)
    wpm = 60 * n / seconds
    if not 150 <= wpm <= 215 or cuts < 18:
        problems.append(f"pace: {wpm:.0f} words and {cuts:.0f} cuts a minute")
    problems += [f"{s['label']} lasts {s['t1'] - s['t0']:.2f} s" for s in segs if not 0.9 <= s["t1"] - s["t0"] <= 3.6]
    close = sum(s["t1"] - s["t0"] for s in segs if s["shot"]["close"]) / seconds
    if close < 0.65:
        problems.append(f"part close-ups fill {close:.0%} of the film (at least 65 %)")
    return dict(status="FAIL" if problems else "PASS", problems=problems, script=script, shots=len(segs), cuts_per_min=round(cuts, 1), words=n, wpm=round(wpm, 1),
                payoff_at=round(word_at(7, "electronic") / seconds, 3), seconds=seconds, closeup_share=round(close, 3), words_from="the plan's estimate" if estimated() else "the recording")


def scene_alignment(segs=None):
    """Each line starts in a shot of its own (a cut may stand up to half a normal blink from its word: it waits for the light)."""
    segs = segs or segments()
    slack = period("norm") / 2 + 0.06
    problems = [f"wrong shot for line {i}" for i, t in enumerate(line_starts(), 1)
                if not any(i in s["lines"] and s["t0"] - slack <= t + 0.06 < s["t1"] for s in segs)]
    late = {s["label"]: round(s["t0"] - at(s["shot"]["cue"]), 3) for s in segs}
    problems += [f"{k}: its cut stands {v:+.2f} s from its word" for k, v in late.items() if abs(v) > period("norm") / 2 + 1e-6]
    return dict(status="FAIL" if problems else "PASS", problems=problems, cut_after_word_s=late)


def drawn(r) -> dict:
    """The state a frame's record was drawn from: the timeline's at that frame, under the record's own camera and numbers."""
    return {**frame_state(r["frame"]), **{k: r[k] for k in ("cam", *ACTS)}}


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

    def has(*sets):
        return lambda a: all(set(sets) <= set(r["sets"]) for r in a)

    def lit_first(a):
        return a[0]["lit"] == 1.0

    def steady(a):
        return all(r["lit"] == 1.0 for r in a)

    def switches(a):
        """Frames on which the lamps come on, counted from the first."""
        return [r["frame"] for p, r in zip(a, a[1:]) if r["lit"] > p["lit"]]

    def racing(a):
        """Lit and dark by the fast clock on every frame, the lever with it, and at least twice on again."""
        return lit_first(a) and all(r["lit"] == float(bright(r["t"], "fast")) and (r["arm"] == 0.0) == bool(r["lit"]) for r in a) and len(switches(a)) >= 2

    def calm(a):
        return lit_first(a) and all(r["lit"] == float(bright(r["t"], "norm")) for r in a) and len(switches(a)) >= 1

    def dead_left(a):
        return all(r["glow_a"] == 0 and not r["whole"] for r in a) and max(r["glow_b"] for r in a) == 1.0

    def parts_hot(a):
        """The left filament is whole and lit on the frame before it parts, and dark a quarter of a second after; the lamps race from then on."""
        k = next((i for i, r in enumerate(a) if not r["whole"]), None)
        return bool(k) and a[k - 1]["glow_a"] == 1.0 and a[-1]["glow_a"] == 0.0 and lit_first(a) and all(r["lit"] == float(bright(r["t"], "fast" if i >= k else "norm")) for i, r in enumerate(a))

    def falls(key, top, low):
        return lambda a: abs(a[0][key] - top) < 1e-6 and abs(a[-1][key] - low) < 1e-6 and all(q[key] <= p[key] + 1e-9 for p, q in zip(a, a[1:]))

    def rises(key, top):
        return lambda a: a[0][key] < 0.35 * top and abs(a[-1][key] - top) < 1e-6 and all(q[key] >= p[key] - 1e-9 for p, q in zip(a, a[1:]))

    def by_its_threshold(a):
        """The lamp is on exactly on the frames whose voltage is under 81 millivolts."""
        return all((r["trip"] > 0.5) == (r["mv"] < G.REF_MV) for r in a)

    def tripped_on_led(a):
        """The LED bulb is lit all through; the lamps go by the normal clock until the comparator trips, and race from then on."""
        return lit_first(a) and all(r["led_on"] == 1.0 and r["lit"] == float(bright(r["t"], "fast" if r["trip"] > 0.5 else "norm")) for r in a)

    def droops(a):
        return a[0]["droop"] == 0.0 and abs(a[-1]["droop"] - sim.DROP) < 3.0

    def denser(a):
        return a[0]["osc"] == 1.0 and abs(a[-1]["osc"] - sim.FASTER) < 1e-9

    def same_as_opening(a):
        o, z = by["A1-hook"][0], a[-1]
        return all(z[k] == o[k] for k in ACTS if k not in ("lit", "glow_b", "arm", "flow", "scroll")) and not z["whole"] and z["sets"] == o["sets"]

    two, one = sim.TWO_A, sim.ONE_A
    for label, what, ok in [
        ("A1-hook", "arrow and right bulb racing from frame 0, the left bulb dead, the card up", all_of(racing, dead_left, lambda a: a[0]["card"] == RATE_CARD and a[0]["glow_b"] == 1.0 and a[0]["droop"] == 0.0)), ("A2-snap", "the parted coil's loose end letting go", all_of(droops, ev("bulb_out"), dead_left)),
        ("A3-tell", "the arrow and the live bulb in one fast rhythm", all_of(racing, has("cluster", "bulb b"))), ("B1-outside", "the car's lamps outside, one of them racing", all_of(racing, has("car"))), ("B2-arrow", "the arrow alone, racing", racing), ("B3-question", "the module shut, light running from it", all_of(racing, has("shut", "panel"))),
        ("C1-measure", "the current's light running through the shunt", all_of(steady, rises("front", 1.0), ev("through"))), ("C2-twobulbs", "both bulbs on the normal clock beside the battery", all_of(calm, holds("snap", False), has("battery"), lambda a: a[0]["glow_a"] == a[0]["glow_b"] == 1.0)), ("C2b-draw", "the needle climbing to 3.5 A over both bulbs", all_of(calm, rises("amps", two), holds("snap", False), ev("two_amps"))),
        ("C3-onedies", "the left filament parting while it is lit, and the needle falling to half", all_of(parts_hot, falls("amps", two, one), ev("snap"))), ("C4-stillshines", "the right bulb lit beside the dead one, the needle at half", all_of(racing, dead_left, holds("halved"))),
        ("D1-shunt", "the current coming through the strip", all_of(steady, ev("through"))), ("D2-thatshunt", "the sense leads picking up", rises("sense", 1.0)), ("D3-tenthvolt", "the bar filling to 105 millivolts", all_of(rises("mv", sim.millivolts(two)), ev("bar_full"))), ("D4-half", "the bar falling to half, below the line", all_of(falls("mv", sim.millivolts(two), sim.millivolts(one)), ev("bar_half"))),
        ("E1-trip", "the voltage sinking under the line and the lamp coming on with it", all_of(ev("trips"), by_its_threshold)), ("E2-middle", "the marker sliding past 2.7 A", all_of(ev("crossed"), falls("marker", two, one))), ("E3-thatscomp", "the comparator, its lamp lit", holds("trips")), ("E4-oscillator", "the pulses drawing together 2.2 times", all_of(denser, ev("osc_22"))),
        ("E5-arrowraces", "the arrow and the live bulb racing", all_of(racing, has("cluster", "bulb b"))), ("F1-alarm", "the whole bench racing on", all_of(racing, dead_left)), ("F2-nocheck", "the leads' light on the shunt, the bulb dark beside it", all_of(steady, lambda a: all(r["sense"] == 1.0 for r in a), holds("snap"))),
        ("F3-led", "the LED bulb going home and lighting", all_of(ev("led_in"), ev("led_lit"), has("led", "clamp"))), ("F4-dead", "the comparator tripping on a good bulb, and the arrow racing", all_of(ev("false_trip"), by_its_threshold, tripped_on_led)),
        ("G1-recap", "each block in its turn", all_of(ev("second"), ev("third"))), (REVEAL, "the open module, its contact clacking", all_of(racing, has("module"))), (LOOP, "both bulbs calm, the left one parting, then frame 0's own state", all_of(parts_hot, ev("snap_loop"), same_as_opening, lambda a: not a[-1]["card"])),
    ]:
        if not by.get(label) or not ok(by[label]):
            problems.append(f"{label} does not show {what}")
    return dict(status="FAIL" if problems else "PASS", problems=problems)


def pulse(segs=None):
    """The clocks: CYCLES whole turns over the film; every shot that blinks starts lit; no shorter light than two frames."""
    segs, n = segs or segments(), frame_count()
    problems = []
    if abs(film_seconds() / period("fast") - CYCLES) > 1e-6 or phase(film_seconds(), "fast") > 1e-6:
        problems.append("the fast clock does not close over the film")
    if abs(period("norm") / period("fast") - sim.FASTER) > 1e-9:
        problems.append("the two clocks do not stand 2.2 to 1")
    for s in segs:
        if s["shot"]["beat"] != "hold":
            f = _frames(s)[0]
            clock = "fast" if s["shot"]["beat"] == "fast" else "norm"
            if phase(f / FPS, clock) > 1.0 / (period(clock) * FPS) + 1e-6 or not bright(f / FPS, clock):
                problems.append(f"{s['label']} opens at phase {phase(f / FPS, clock):.2f} of its clock")
    frames = {c: period(c) * FPS * on for c, on in (("fast", FAST_ON), ("norm", NORM_ON))}
    if min(frames.values()) < 2.0:
        problems.append(f"a light of {min(frames.values()):.1f} frames")
    return dict(status="FAIL" if problems else "PASS", problems=problems, frames=n, cycles=CYCLES, fast_s=round(period("fast"), 5), norm_s=round(period("norm"), 5), bright_frames={k: round(v, 2) for k, v in frames.items()})


STEP_SHARE = 0.4  # of a repeating thing's spacing: the most it is drawn moving in a frame


def no_strobe():
    """No row of arrowheads and no row of pulses moves by more than STEP_SHARE of its own spacing between two frames."""
    share = {"arrowheads": heads() / frame_count(), "pulses, normal": 1.0 / (period("norm") * FPS), "pulses, fast": 1.0 / (period("fast") * FPS)}
    problems = [f"{k} move {v:.2f} of their spacing in a frame" for k, v in share.items() if v > STEP_SHARE]
    return dict(status="FAIL" if problems else "PASS", problems=problems, share={k: round(v, 3) for k, v in share.items()})


def drift_time(frame, segment):
    return (frame - frame_count() if segment == LOOP else frame) / FPS


def loop_seam():
    """The last frame is one frame before frame 0: the same camera and state; the fast clock, the arrowheads and the pulses one step back."""
    from .hyperflash_say_show import project

    a, b, c = frame_state(frame_count() - 1), frame_state(0), frame_state(1)
    problems = []
    if a["cam"]["loc"] != b["cam"]["loc"] or a["cam"]["target"] != b["cam"]["target"] or abs(a["cam"]["lens"] / b["cam"]["lens"] - 1) > 0.002:
        problems.append("the camera jumps")
    clocked = ("lit", "glow_b", "arm", "flow", "scroll")
    if any(a[k] != b[k] for k in ("sets", "whole", "props", *(k for k in ACTS if k not in clocked))) or a["card"]:
        problems.append("the opening's scene is not the last one")
    for k in ("flow", "scroll"):
        steps = [(q[k] - p[k]) % 1.0 for p, q in ((a, b), (b, c))]
        if abs(steps[0] - steps[1]) > 1e-6:
            problems.append(f"{k} steps {steps} round the seam")
    if a["lit"] or not b["lit"]:
        problems.append("the seam is not a dark frame before a bright one")
    pts = [project(s["cam"], G.verts("Can") + sim.pose(s)["Can"][:3, 3])[0] for s in (a, b)]
    shift_ = float(np.linalg.norm(pts[0] - pts[1], axis=1).max()) / 2
    if shift_ >= 1.5:
        problems.append(f"the picture jumps {shift_:.2f} px at the 540 px seam")
    return dict(status="FAIL" if problems else "PASS", problems=problems, last_phase=round(phase((frame_count() - 1) / FPS, "fast"), 3), camera_px=round(shift_, 3))


def opening_rows(frames=None) -> list[dict]:
    """The opening frames' records for hook_gate.opening_hook, from the predicted picture (the assembly uses the rendered ones)."""
    from .hyperflash_say_show import box01

    return [{"frame": f, "segment": st["segment"], "parts": [{"subject_box": box01(st, st["subject"][0])}]}
            for f in frames or range(FPS) for st in [frame_state(f)]]


def opening_hook():
    from benchmarks import hook_gate

    return hook_gate.opening_hook(opening_rows(range(int(segments()[0]["t1"] * FPS) + 2)), segments(), line_starts()[1], FPS)


def _frames(s):
    return [f for f in range(math.ceil(s["t0"] * FPS - 1e-9), math.ceil(s["t1"] * FPS - 1e-9)) if f < frame_count()]


def part_closeup():
    from benchmarks import hook_gate

    from .hyperflash_say_show import box01

    shots = []
    for s in segments():
        if s["shot"]["part"]:
            fs = _frames(s)
            fs = sorted({fs[0], fs[len(fs) // 2], fs[-1]} | set(fs[len(fs) // 2:][::6]))
            shots.append({"label": s["label"], "part": s["shot"]["part"]["name"], "boxes": [box01(frame_state(f), s["shot"]["part"]["name"]) for f in fs]})
    return hook_gate.part_closeup(shots)


def caption_clear():
    """The subject of every shot stands above the captions: at least 60 % of its height in the picture is over the band's top."""
    from .hyperflash_say_show import box01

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


# the moment a shot is looked at: a word and seconds after its start (every other shot: 62 % of the way through, moved to the nearest lit frame)
MOMENTS = {"A2-snap": ("out", 1, 0.30), "C1-measure": ("current", 1, 0.20), "C2-twobulbs": ("bulbs", 1, 0.05), "C2b-draw": ("3.5", 1, 0.55), "C3-onedies": ("1.75", 1, 0.30), "D1-shunt": ("30-milliohm", 1, 0.40), "D3-tenthvolt": ("tenth", 1, 0.20), "D4-half": ("half", 1, 0.20),
           "E1-trip": ("81", 1, 0.20), "E2-middle": ("right", 1, 0.10), "E4-oscillator": ("faster", 1, 0.15), "F3-led": ("led", 1, 0.40), "F4-dead": ("dead", 1, 0.20), "G1-recap": ("comparator", 1, 0.30)}


def still_frames():
    """(frame, label): frame 1's picture, each moment something opens, falls or trips, one look at every other shot, the last frame."""
    out = []
    for s in segments():
        fs, m = _frames(s), MOMENTS.get(s["label"])
        f = round((word_at(s["lines"][0], m[0], m[1]) + m[2]) * FPS) if m else fs[int(0.62 * len(fs))]
        f = min(max(f, fs[0]), fs[-1])
        if s["label"] not in ("A1-hook", LOOP):  # (a dark frame says little: the nearest lit one of the shot)
            lit = [g for g in fs if frame_state(g)["lit"] and (not m or g >= f - 2)] or [f]
            f = min(lit, key=lambda g: abs(g - f))
        out.append((0 if s["label"] == "A1-hook" else frame_count() - 1 if s["label"] == LOOP else f, s["label"]))
    return out


def validate():
    return {fn.__name__: fn() for fn in (pace, opening_hook, first_second, part_closeup, caption_clear, scene_alignment, visible_action, pulse, no_strobe, loop_seam)}


if __name__ == "__main__":
    from . import hyperflash_say_show

    checks = validate()
    said = hyperflash_say_show.predict()
    checks["say_show (level A: predicted, visibility not measured)"] = {"status": said["status"], "problems": said["problems"], "claims": len(hyperflash_say_show.CLAIMS)}
    print(json.dumps(checks, indent=2))
    raise SystemExit(any(r["status"] != "PASS" for r in checks.values()))
