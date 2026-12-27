"""EP.76. Cuts keyed to the narration's words: Andrew's measured ones once the capture is in the repo, the plan's estimate until then."""

from __future__ import annotations

import functools
import json
import math
from pathlib import Path

import numpy as np

from . import turbo_geom as G
from . import turbo_sim as sim

FPS = 24
AUDIO_DIR = Path(__file__).resolve().parents[2] / "examples/episodes/ep76-audio"
REVEAL = "G5-reveal"
TRANS_FRAMES = 3
GAP_S, LEAD_S, TAIL_S = 0.25, 0.06, 0.30  # build_audio's own
CHAR_S, STOP_S, REST_S = 0.0560, 0.04, 0.39  # Andrew at -10 %, fitted to EP.73's nine recorded lines: seconds a letter, a tightened pause, the rest between lines


def estimated() -> bool:
    """Whether the film still runs on the plan's estimated words (no recording built yet)."""
    return not (AUDIO_DIR / "audio-validation.json").exists()


@functools.lru_cache(maxsize=None)
def _plan() -> tuple:
    """(beats, words of each line) worked out from plan.json's text alone."""
    beats, spoken, t = [], [], 0.0
    lines = [b["narration_en"] for b in json.loads((AUDIO_DIR / "plan.json").read_text())["variants"][0]["beats"]]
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
    from benchmarks.turbocharger.build_audio import onset_words, tighten_words

    s = line_starts()[line - 1]
    tw, _, _ = tighten_words(line, _capture()["beats"][line - 1]["words"])
    onsets = _audio().get("first_word_onsets")
    tw = onset_words(tw, onsets[line - 1] if onsets else None)
    return _split(tw, s, tw[0]["start"] - LEAD_S)


def first_word_s() -> float:
    return words(1)[0]["start"]


def _norm(t: str) -> str:
    return t.split()[0].lower().replace("’", "'").replace("‘", "'").strip(".,!?:;'\"“”…")


def _hit(line, word, k, key):
    hits = [w[key] for w in words(line) if _norm(w["text"]) == word]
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
    """A camera on a station's point (mm): az degrees round from straight in front of the cut (positive: toward the turbine's side), el
    degrees up, its picture width mm across at the aim, standing `away` widths off; the aim sits lift of the picture's height above its
    middle (the captions take the lower third)."""
    a, e = math.radians(az), math.radians(el)
    d = np.array([math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)])
    up = np.array([0, 0, 1.0]) - d * d[2]
    k = G.MM * G.SCALE
    at = G.world(station, aim) - up / np.linalg.norm(up) * lift * width * k * 16 / 9
    loc = at + away * width * k * d
    return dict(loc=tuple(round(float(v), 6) for v in loc), target=tuple(round(float(v), 6) for v in at), lens=round(36 * away, 4), fstop=0.0, roll=roll)


def shot(label, cue, cam, card="", part=None, out=None, push=0.05, close=None, card_at=None, subject=None):
    return dict(label=label, cue=cue, lines=[1 if cue == 0.0 else cue[0]], cam=cam, card=card, card_at=card_at or cue, subject=subject,
                part=dict(name=part, groups=[part]) if part else None, out=out, circle=None, push=push, close=bool(part) if close is None else close)


OPEN_AIM, OPEN_AZ, OPEN_W = (45, 0, -1), 40, 130
OPEN_MOVE = dict(push=0.26, turn=-14.0, back=0.42, turn_back=10.0)  # the opening pushes in and swings to the front; the last shot dives from wide and from the outlet's side


def opening(tau, before, after):
    """The first shot's camera tau seconds after frame 0, and the last shot's (tau below 0): one move that stands still for the two frames
    round the seam, so that the loop is no cut."""
    g = (max(0.0, abs(tau) - 0.09) / ((after if tau > 0 else before) - 0.09)) ** 1.35
    m = OPEN_MOVE
    cam = look("turbo", OPEN_AIM, OPEN_AZ + g * (m["turn"] if tau > 0 else m["turn_back"]), 9, OPEN_W, 0.07)
    cam["lens"] = round(cam["lens"] * (1 + (m["push"] if tau > 0 else -m["back"]) * g), 5)
    return cam


OPEN = look("turbo", OPEN_AIM, OPEN_AZ, 9, OPEN_W, 0.07)
CYL, RUN, TZ8 = (0, 0, 262), (-105, 0, 340), G._tz(8)

SHOTS = [
    shot("A1-hook", 0.0, OPEN, "200,000 RPM", push=0.0, subject="turbine wheel"),
    shot("A2-engine", (1, "that's", 1, -0.50), look("engine", (0, 10, 92), -12, 5, 150, 0.08), part="crank", out="whip", push=0.45),
    shot("B1-burn", (2,), look("engine", (0, 0, 250), 16, 8, 150, 0.10), subject="cylinder"),
    shot("B2-need", (2, "and"), look("engine", (-14, 0, 300), -14, 6, 96, 0.11), part="intake valve"),
    shot("B3-atmosphere", (2, "but"), look("engine", (-128, 0, 338), -24, 10, 150, 0.10), part="runner"),
    shot("B4-empty", (2, "no"), look("engine", (0, 0, 238), -8, 7, 150, 0.11), subject="cylinder", out="whip"),
    shot("C1-waste", (3,), look("engine", (72, 0, 322), 22, 8, 160, 0.10), part="exhaust stub"),
    shot("C2-spins", (3, "hot"), look("turbo", (40, 0, 4), 25, 8, 96, 0.10), part="turbine wheel"),
    shot("C3-turbine", (3, "that's"), look("turbo", (42, 0, 1), 56, 10, 78, 0.10), part="turbine wheel"),
    shot("C4-shaft", (3, "a"), look("turbo", (0, 0, 0), -30, 14, 160, 0.10), subject="both wheels"),
    shot("C5-packs", (3, "packs"), look("turbo", (-46, 0, 6), 2, 8, 108, 0.10), part="compressor wheel"),
    shot("C6-compressor", (3, "that's", 2), look("turbo", (-42, 0, 1), -63, 10, 88, 0.10), part="compressor wheel"),
    shot("C7-more", (3, "more"), look("engine", (0, 0, 240), 12, 7, 140, 0.11), subject="cylinder", out="whip"),
    shot("D1-beside", (4,), look("turbo", (22, 0, 2), 24, 9, 104, 0.10), part="turbine wheel"),
    shot("D2-hot", (4, "at"), look("turbo", (40, 0, 6), 56, 12, 84, 0.10), "1,050°C", "turbine wheel", card_at=(4, "1,050")),
    shot("D3-oil", (4, "so"), look("turbo", (0, 0, 0), -6, 5, 48, 0.09), part="oil films"),
    shot("D4-outer", (4, "one"), look("slice", (0, 0, 0), 14, 9, 46, 0.10), part="outer film"),
    shot("D5-inner", (4, "one", 2), look("slice", (0, 0, 0), -24, 20, 29, 0.10), part="inner film"),
    shot("D6-bearing", (4, "that's"), look("slice", (0, 0, 0), 12, 12, 52, 0.10), part="journal bearing"),
    shot("D7-coke", (4, "shut"), look("slice", (0, 0, 2), -18, 8, 36, 0.10), part="inner film"),
    shot("D8-coolant", (4, "so", 2), look("turbo", (2, 0, 2), 8, 7, 64, 0.09), part="coolant"),
    shot("D9-shield", (4, "a"), look("turbo", (22, 6, 2), 42, 10, 66, 0.10), part="heat shield", out="whip"),
    shot("E1-boost", (5,), look("turbo", (-36, 0, 14), -26, 8, 140, 0.09), part="compressor"),
    shot("E2-knock", (5, "the"), look("engine", (0, 0, 258), 12, 14, 108, 0.12), subject="cylinder"),
    shot("E3-pressure", (5, "so"), look("turbo", (20, 0, 140), 14, 6, 112, 0.08), part="actuator"),
    shot("E4-flap", (5, "a", 2), look("turbo", (54, 0, 68), 34, 6, 66, 0.10), part="flap"),
    shot("E5-skips", (5, "extra"), look("turbo", (52, 0, 54), -2, 9, 84, 0.10), part="flap"),
    shot("E6-stops", (5, "boost", 2), look("turbo", (-38, 0, 14), -36, 9, 134, 0.10), part="compressor"),
    shot("E7-gate", (5, "that's"), look("turbo", (52, 0, 72), 30, 9, 100, 0.09), "WASTEGATE", "wastegate"),
    # (the shot starts on "1962", not on "In": from "In" to E9 is 4.1 s, over the 3.6 s a shot may last)
    shot("E8-1962", (5, "1962"), look("turbo", (4, 0, 80), -8, 11, 180, 0.10), "1962", "gauge and wastegate", close=False),
    shot("E9-spray", (5, "and", 2), look("engine", (-134, 0, 350), -16, 9, 66, 0.09), part="nozzle", out="whip"),
    shot("F1-heats", (6,), look("turbo", (-28, 0, 48), -20, 8, 78, 0.10), part="scroll"),
    shot("F2-gain", (6, "at"), look("turbo", (-34, 0, 6), -54, 10, 150, 0.09), part="compressor"),
    shot("F3-degrees", (6, "180"), look("cooler", (-118, 20, 120), -26, 10, 170, 0.10), part="hot tank"),
    shot("F4-thin", (6, "hot", 2), look("engine", (0, 0, 246), 10, 7, 146, 0.11), subject="cylinder", out="whip"),
    shot("F5-fins", (6, "so"), look("cooler", (0, 20, TZ8 - 10), -14, 7, 130, 0.09), part="open tubes"),
    shot("F6-good", (6, "good"), look("cooler", (124, 20, 128), 18, 8, 168, 0.10), part="cool tank"),
    shot("F7-cooler", (6, "that's"), look("cooler", (0, 20, 120), -24, 10, 300, 0.09), "INTERCOOLER", "intercooler"),
    shot("G1-spins", (7,), look("turbo", (40, 0, 2), 34, 8, 88, 0.10), part="turbine wheel"),
    shot("G2-floats", (7, "oil"), look("slice", (0, 0, 0), -16, 8, 40, 0.10), part="inner film"),
    shot("G3-limits", (7, "a"), look("turbo", (54, 0, 68), 38, 8, 64, 0.10), part="flap"),
    shot("G4-cools", (7, "fins"), look("cooler", (30, 20, TZ8 - 14), 16, 8, 120, 0.09), part="open tubes"),
    shot(REVEAL, (7, "that's"), look("turbo", (0, 0, 36), 8, 11, 184, 0.09), "TURBOCHARGER", "turbocharger"),
    shot("G6-loop", (7, "and"), OPEN, push=0.0, subject="turbine wheel"),
]
CARDS = [(s["card"], s["card_at"], nxt["cue"]) for s, nxt in zip(SHOTS, SHOTS[1:]) if s["card"]]
CAPTION_LOW = tuple(s["label"] for s in SHOTS)


# ---------------------------------------------------------------- one frame

HOT, WARM, COOL, AIR = sim.HOT, sim.WARM, sim.COOL, sim.AIR
REST = dict(flap=0.0, crank=0.0, inlet=0.0, outlet=0.0, air=0.0, fire=0.0, knock=0.0, mist=0.0, baked=0.0, heat=0.0, reach=1.0, open_side=False, flows=(),
            slack=0.0, boost=0.8, hurt=0.0, melt=0.0, jolt=0.0, shock=-1.0, tank=0.0, film_out=1.0, film_in=1.0, dim=0.0, glow=1.0, ahead=0.0, coin=False)
ACTS = ("slack", "boost", "hurt", "melt", "jolt", "shock", "tank", "film_out", "film_in", "dim", "glow", "ahead")  # (numbers in every frame's record, checked against the timeline by the assembly)
# slack: how far the rod has come down in its slot; boost: bar on the gauge; hurt, melt: the piston's damage and its heat; jolt, shock: a knock's
# blow (turbo_sim.blow); tank: the share of the opened tank's air that has cooled; film_out, film_in: how full the slice's two films are, dim: the
# outer one put back; glow: how hot the turbine's side is; ahead: frames the arrows have gained


@functools.lru_cache(maxsize=None)
def wheel_step() -> float:
    """Degrees a film frame the wheels are drawn turning: near sim.WHEEL_STEP, a whole number of turns over the film (the loop)."""
    n = frame_count()
    return 360.0 * round(n * sim.WHEEL_STEP / 360.0) / n


def run_down(n: float, over: float) -> float:
    """Frames' worth of turning after n frames of a shaft slowed to a stop over `over` frames."""
    u = max(0.0, min(1.0, n / over))
    return over * (u - u ** 3 + u ** 4 / 2)


def gained(n: float, over: float, more: float) -> float:
    """Frames won, n frames after the pace starts to rise by `more` (a share of itself) over `over` frames."""
    v = max(0.0, min(1.0, n / over))
    return more * (over * (v ** 3 - v ** 4 / 2) + max(0.0, n - over))


def _flow(path, gap=15.0, size=0.62, speed=1.1, c0=AIR, c1=None, reach=1.0):
    return (path, gap, size, speed, c0, c1 or c0, reach)


EXHAUST = (_flow("scroll top", 13, 0.62, 1.2, HOT), _flow("scroll low", 13, 0.50, 1.2, HOT), _flow("tail", 17, 0.62, 1.2, WARM), _flow("tail low", 17, 0.62, 1.2, WARM))
BREATH = (_flow("breath", 19, 0.72, 1.3), _flow("breath low", 19, 0.72, 1.3), _flow("breath top", 19, 0.72, 1.3))
# the wastegate open: most of the gas goes round the wheel, some still turns it (Garrett: it lets exhaust bypass the turbine, it does not cut it off)
AROUND = _flow("bypass", 17, 0.60, 1.1, HOT, WARM)
THROUGH = (_flow("scroll top", 15, 0.43, 1.2, HOT), _flow("scroll low", 15, 0.36, 1.2, HOT), _flow("tail", 26, 0.48, 1.2, WARM), _flow("tail low", 26, 0.48, 1.2, WARM))
COOLED = 0.75  # what a good intercooler takes of the heat: the middle of Hot Rod's 70 to 80 percent


def _packed(c=AIR, gap=14.5, size=0.52, speed=1.0):
    return (_flow("packed top", gap, size, speed, c), _flow("packed low", gap, 0.9 * size, speed, c))


def _mix(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


END = _mix(HOT, COOL, COOLED)


def _set_state(label, t, t0, t1) -> dict:
    """What has happened by film second t in this shot."""
    s, u = dict(REST), (t - t0) / (t1 - t0)

    def go(line, word, k=1, lead=-0.05, over=0.35):
        return ease((t - word_at(line, word, k) - lead) / over)

    def turn(a, b):
        return a + (b - a) * u

    def knocking(line, word):
        age = t - word_at(line, word) + 0.02
        shock, jolt = sim.blow(age)
        return dict(knock=float(ease((age + 0.04) / 0.12)), shock=round(shock, 4), jolt=round(jolt, 4))

    if label in ("A1-hook", "G6-loop"):
        s.update(flows=EXHAUST + BREATH, coin=True)
    elif label == "A2-engine":
        s.update(crank=130.0 + (t - t0) * FPS * wheel_step() / sim.RATIO)
    elif label == "B1-burn":
        s.update(crank=turn(8, 96), fire=0.85 * go(2, "burning", 1, -0.05, 0.25))
    elif label == "B2-need":
        w = go(2, "air", 1, -0.12, 0.30)
        s.update(crank=turn(20, 96), inlet=w, air=0.03 + 0.09 * w * u, flows=(_flow("intake", 34, 0.9, 1.6, AIR, None, 0.4 + 0.6 * w),))
    elif label == "B3-atmosphere":
        s.update(crank=turn(70, 130), inlet=1.0, air=0.13, flows=(_flow("intake", 46, 1.0, 1.0),))
    elif label == "B4-empty":
        s.update(crank=turn(140, 182), inlet=1 - ease(u * 2), air=0.14)
    elif label == "C1-waste":
        s.update(crank=turn(215, 318), outlet=1.0, fire=0.45 * (1 - 0.7 * u), flows=(_flow("exhaust", 22, 0.95, 2.0, HOT, WARM),))
    elif label in ("C2-spins", "C3-turbine", "D1-beside", "D2-hot", "G1-spins"):
        s.update(flows=EXHAUST)
    elif label == "C4-shaft":
        s.update(flows=EXHAUST + BREATH[:2])
    elif label in ("C5-packs", "C6-compressor"):
        s.update(flows=BREATH + _packed())
    elif label == "C7-more":
        w = go(3, "air", 2, -0.12, 0.40)
        s.update(crank=turn(120, 200), inlet=1.0 - ease(3 * u - 1.6), air=0.14 + 0.86 * w)
    elif label == "D4-outer":  # (the feed fills the outside first)
        s.update(film_in=0.0, film_out=go(4, "outside", 1, -0.28, 0.62))
    elif label == "D5-inner":
        s.update(film_in=go(4, "inside", 1, -0.28, 0.62), dim=1.0)
    elif label == "D8-coolant":  # (the engine is shut off: nothing glows)
        s.update(glow=0.0, boost=0.0, flows=(_flow("jacket", 5.6, 0.30, 0.42, COOL), _flow("jacket low", 5.6, 0.30, 0.42, COOL)))
    elif label == "D9-shield":
        s.update(open_side=True, glow=0.0, boost=0.0, flows=tuple(_flow(p, 13, 0.62, 0.5, HOT) for p in ("glare", "glare low", "glare top")))
    elif label == "D7-coke":
        s.update(baked=go(4, "bake", 1, -0.10, 0.70))
    elif label == "E1-boost":  # more arrows, bigger, and faster from "too" on; the needle runs into the red
        first = word_at(5, "too")
        s.update(boost=0.8 + 0.95 * go(5, "too", 1, 0.05, 0.95), ahead=gained((t - first) * FPS, 14.0, 0.9),
                 flows=tuple(_flow(p, 14.5, 0.84, 1.7) for p in ("breath", "breath low", "breath top")) + _packed(size=0.66, speed=1.6))
    elif label == "E2-knock":
        done = word_at(5, "damaged") + 0.08
        s.update(crank=turn(28, 62), fire=0.95, hurt=float(t >= done), melt=round(max(0.0, 1.0 - (t - done) / 1.0), 4) if t >= done else 0.0, **knocking(5, "knock"))
    elif label == "E3-pressure":  # the pressure runs up the hose; on "one bar" the plate and the rod start down, the flap still shut
        s.update(boost=0.8 + 0.2 * go(5, "set", 1, 0.0, 1.2), slack=go(5, "one", 1, -0.05, 0.50), flows=EXHAUST[:1] + (_flow("pressure", 17, 0.50, 1.7, AIR, None, round(0.02 + 0.98 * go(5, "so", 1, 0.10, 1.35), 4)),))
    elif label == "E4-flap":
        s.update(boost=1.0, slack=1.0, flap=G.OPEN_DEG * go(5, "opens", 1, -0.08, 0.30), flows=EXHAUST[:1])
    elif label in ("E5-skips", "E7-gate"):
        s.update(boost=1.0, flap=G.OPEN_DEG, flows=(AROUND,) + THROUGH)
    elif label == "E6-stops":  # the needle climbs, and stops on the word
        w = ease((t - t0) / (word_at(5, "stops") + 0.10 - t0))
        s.update(boost=0.45 + 0.55 * w, flap=G.OPEN_DEG, flows=BREATH[:2] + tuple((*f[:6], round(0.45 + 0.55 * w, 4)) for f in _packed()))
    elif label == "E8-1962":
        s.update(boost=SIX_PSI, flap=0.7 * G.OPEN_DEG, flows=(AROUND,) + THROUGH)
    elif label == "E9-spray":
        s.update(crank=turn(60, 130), inlet=1.0, mist=go(5, "sprayed", 1, -0.10, 0.40), flows=(_flow("intake", 40, 0.8, 1.6),))
    elif label == "F1-heats":
        w = go(6, "gets", 1, -0.06, 0.40)
        s.update(heat=w, boost=1.03, flows=_packed(_mix(AIR, HOT, w)))
    elif label == "F2-gain":
        s.update(heat=1.0, boost=1.03, flows=BREATH + _packed(HOT))
    elif label == "F3-degrees":
        s.update(heat=1.0, flows=(_flow("in pipe", 20, 1.25, 1.6, HOT),) + tuple(_flow(f"tube {i}", 21, 0.56, 1.5, HOT, WARM) for i in G.OPEN_TUBES))
    elif label == "F4-thin":  # the full cylinder thins out in front of us; squeezed, it knocks before the piston is up
        thin, up = ease((t - t0 - 0.10) / (word_end(6, "thinner") - t0 - 0.10)), ease((t - word_at(6, "and") + 0.10) / (word_at(6, "knocks") - word_at(6, "and") + 0.25))
        k = knocking(6, "knocks")
        s.update(crank=222.0 + 8.0 * u + 92.0 * up, heat=1.0, air=1.0 - 0.7 * thin, fire=0.36 * k["knock"], **k)
    elif label == "F5-fins":
        w = min(1.05, 0.56 * max(0.0, t - t0) / max(word_at(6, "through") + 0.05 - t0, 0.2))  # (half way across on the word)
        s.update(reach=round(w, 4), flows=tuple(_flow(f"tube {i}", 21, 0.56, 1.5, HOT, END, w) for i in G.OPEN_TUBES))
    elif label in ("F6-good", "F7-cooler", "G4-cools"):
        filled = COOLED if label != "F6-good" else 0.04 + (COOLED - 0.04) * go(6, "70", 1, -0.10, 0.95)
        now = _mix(HOT, COOL, filled)  # (what comes out of the tubes and leaves is as cool as the tank it crosses, on every frame: review 2)
        s.update(tank=round(filled, 4), flows=(_flow("out pipe", 26, 1.25, 1.6, now),) + (() if label == "F6-good" else (_flow("in pipe", 20, 1.25, 1.6, HOT),)) + tuple(_flow(f"tube {i}", 21, 0.56, 1.5, HOT, now) for i in G.OPEN_TUBES))
    elif label == "G3-limits":
        s.update(boost=1.0, slack=go(7, "limits", 1, -0.22, 0.20), flap=G.OPEN_DEG * go(7, "limits", 1, -0.10, 0.25), flows=(AROUND[:6] + (0.25 + 0.75 * go(7, "limits", 1, -0.05, 0.3),),) + THROUGH)
    elif label == REVEAL:
        s.update(flap=0.0, flows=EXHAUST + BREATH[:2])
    if s["flap"] > 0:
        s["slack"] = 1.0  # (the slot is used up before the lever moves)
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
    clock = f - frame_count() if label == "G6-loop" else f  # (the last shot counts down to frame 0: its arrows and wheels meet the first's)
    step = wheel_step()
    st.update(spin=clock * step, shaft=clock * step)
    if label == "D7-coke":  # the engine is shut off: the shaft runs down over half a second
        first = t0 * FPS
        st.update(shaft=first * step + step * run_down(f - first, 12.0))
    if label in ("D8-coolant", "D9-shield"):  # (and the wheels stand)
        st.update(spin=round(next(s["t0"] for s in segs if s["label"] == "D7-coke") * FPS) * step)
    if label in ("A1-hook", "G6-loop"):
        cam = opening(clock / FPS, segs[-1]["t1"] - segs[-1]["t0"], segs[0]["t1"] - segs[0]["t0"])
    else:
        cam = dict(sh["cam"])
        cam["lens"] = round(cam["lens"] * (1 + sh["push"] * u), 5)
    if st["jolt"]:  # (the blow shakes the lens a little too)
        for key in ("loc", "target"):
            cam[key] = (*cam[key][:2], round(cam[key][2] + 0.45 * st["jolt"] * G.MM * G.SCALE, 6))
    st.update(frame=f, clock=clock, segment=label, t=t, film_t=t, u=u, set="bench", cam=cam, part=sh["part"], subject=(sh["subject"] or sh["part"]["name"],),
              card=None, card_age=0.0, fx=_fx(segs, seg["index"], f))
    if sh["card"] and t >= at(sh["card_at"]) - 1e-9:
        st.update(card=sh["card"], card_age=t - at(sh["card_at"]))
    st["events"] = events(st)
    return st


def events(st) -> dict:
    """Plain facts that flip when the thing said happens, read off the pose's own numbers."""
    return dict(burning=st["fire"] > 0.4, inlet_open=st["inlet"] > 0.5, packed=st["air"] > 0.6, baked=st["baked"] > 0.5, knocking=st["knock"] > 0.5, open=st["flap"] > 0.5 * G.OPEN_DEG,
                sprayed=st["mist"] > 0.3, heated=st["heat"] > 0.5, through=st["reach"] > 0.55, damaged=st["hurt"] > 0.5, pressed=st["slack"] > 0.25, overboost=st["boost"] > G.GAUGE_RED,
                outer=st["film_out"] > 0.5, inner=st["film_in"] > 0.5, cooled=st["tank"] > 0.5)


# ---------------------------------------------------------------- gates

PARTS = ["turbine", "compressor", "journal bearing", "wastegate", "intercooler", "turbocharger"]
PAYOFF = ["turbocharger", "turbochargers", "turbo"]
SECONDS = (60.0, 90.0)  # the brief's: the domino format, seven links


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
    if any("TURBO" in c["text"] and c["t0"] < 0.70 * seconds for c in cards()):
        problems.append("a card gives the name away before the last 30 %")
    problems += [f"line {i}: a comma right after its first word" for i, line in enumerate(lines, 1) if line.split()[0].endswith(",")]
    cuts = 60 * len(segs) / seconds
    n = sum(len(line.split()) for line in lines)
    wpm = 60 * n / seconds
    if not 150 <= wpm <= 215 or cuts < 18:
        problems.append(f"pace: {wpm:.0f} words and {cuts:.0f} cuts a minute")
    problems += [f"{s['label']} lasts {s['t1'] - s['t0']:.2f} s" for s in segs if not 0.9 <= s["t1"] - s["t0"] <= 3.6]
    close = sum(s["t1"] - s["t0"] for s in segs if s["shot"]["close"]) / seconds
    if close < 0.35:
        problems.append(f"part close-ups fill {close:.0%} of the film (at least 35 %)")
    return dict(status="FAIL" if problems else "PASS", problems=problems, script=script, cuts=len(segs), cuts_per_min=round(cuts, 1), words=n, wpm=round(wpm, 1),
                payoff_at=round(word_at(7, "turbocharger") / seconds, 3), seconds=seconds, closeup_share=round(close, 3), words_from="the plan's estimate" if estimated() else "the recording")


def scene_alignment(segs=None):
    segs = segs or segments()
    problems = [f"wrong shot for line {i}" for i, t in enumerate(line_starts(), 1)
                if not any(i in s["lines"] and s["t0"] <= t + 0.06 < s["t1"] for s in segs)]
    return dict(status="FAIL" if problems else "PASS", problems=problems)


def drawn(r) -> dict:
    """The state a frame's record was drawn from: the timeline's at that frame, under the record's own camera and numbers."""
    return {**frame_state(r["frame"]), **{k: r[k] for k in ("cam", "spin", "shaft", "crank", "flap", "inlet", "outlet", "air", *ACTS)}, "flows": r["flows"]}


def above_the_piston(a) -> bool:
    """The knock's light and every ember stay in the chamber: over the piston's rim as it stands on that frame, under the head."""
    for r in a:
        st = drawn(r)
        rim = sim.crown_at(st) + sim.RIM
        P = sim.shock_lit(st)
        C, R = sim.motes(st)
        low = C[:, 2] / (G.MM * G.SCALE) - sim.EMBER_TALL * R / (G.MM * G.SCALE)
        if (len(P) and not (P[:, 2].min() >= rim + 0.5 and P[:, 2].max() <= G.HEAD_Z)) or low[R > 0].min(initial=1e9) < rim:
            return False
    return True


FRONT_WIDE, FRONT_WOBBLE = (5.0, 9.0), 0.5  # mm that shine at least half as bright as the front's brightest; the edge's straying, in such widths
FRONT_GROWN = 25.0  # mm: a front that has run less far is a pocket of fire in its corner


def soft_front(a) -> bool:
    """The knock's front is a soft sheet of flame, measured off its drawn points on every frame it shines: wide for its edge's teeth (review 3:
    a thin torn line was a wire loop, then lightning) and no pillar (review 2), filled while it is small, come up and not popped in, and the
    embers it runs through flare."""
    shapes = []
    for r in (r for r in a if r["shock"] >= 0):
        st = drawn(r)
        m = sim.shock_shape(st)
        if m is None or m["peak"] < 0.02:  # (its edge has run into the far wall, or it has not come up yet)
            continue
        shapes.append((r["shock"], m["peak"]))
        grown = sim.shock_radius(st) >= FRONT_GROWN
        if m["width"] < FRONT_WIDE[0] or m["wobble"] > FRONT_WOBBLE * m["width"] or (grown and m["width"] > FRONT_WIDE[1]) or (not grown and m["hollow"] > 0.65):
            return False
        near, far = ember_light(st)
        if grown and not near > 1.4 * far:
            return False
    top = max((peak for _, peak in shapes), default=0.0)
    return len(shapes) >= 0.7 * sum(r["shock"] >= 0 for r in a) > 0 and all(peak <= 0.5 * top for p, peak in shapes if p < 0.10)


def ember_light(st) -> tuple[float, float]:
    """(just behind the front's edge, well ahead of it) the light the embers there give: the mean of a grain's face times its glow and its colour's brightness."""
    P, (_, R), up = sim._grains(st), sim.motes(st), sim.flare(st)
    seen = lambda c: float(np.dot(c, (0.2126, 0.7152, 0.0722)))  # noqa: E731
    glow = seen(sim.ember_colour(st)) * (1 - up) + seen(sim.EMBER_FLARE) * up
    light = (R / (G.MM * G.SCALE)) ** 2 * glow * (sim.HEAT["ember"] * (1 - up) + sim.HEAT["flare"] * up)
    d, on = sim.shock_behind(st, P[:, 0], P[:, 2]), np.arange(sim.MOTES) < 0.95 * sim.MOTES * st["fire"]
    return tuple(float(light[on & where].mean()) if (on & where).any() else 0.0 for where in ((d > 0) & (d < 8), d < -8))


SIX_PSI = 0.41  # bar


def six_psi(a) -> bool:
    """The gauge and the wastegate's flap are both whole in the picture on every frame, over the captions and big enough to read, and the needle holds 6 psi."""
    from .turbo_say_show import project

    for r in a:
        st = drawn(r)
        for name, size in (("gauge", 0.17), ("wastegate", 0.20)):
            px = project(st["cam"], sim.group_points(st, name))[0] / (1080, 1920)
            lo, hi = px.min(0), px.max(0)
            if lo.min() < 0.02 or hi[0] > 0.98 or hi[1] > 1160 / 1920 or hi[0] - lo[0] < size:
                return False
        if abs(r["boost"] - SIX_PSI) > 0.01:
            return False
    return any(r["t"] >= word_at(5, "six") for r in a)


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
        return lambda a: all(any(fl[0] == path for fl in r["flows"]) for r in a)

    def ratio(a):
        """The crank is drawn at a 25th of the pace the wheel has in the film: the hook's own number."""
        n = a[-1]["frame"] - a[0]["frame"]
        return abs((a[-1]["crank"] - a[0]["crank"]) / n * sim.RATIO / wheel_step() - 1) < 0.01

    def amount(r, *paths):
        """How much gas the arrows of these paths stand for (sim.drawn_rate)."""
        return sum(sim.drawn_rate(f) for f in r["flows"] if f[0] in paths)

    def split(a):
        """Partly round the wheel: more than half of the drawn gas by the flap, and the wheel's own stream still there but thinner than with the flap shut."""
        full = amount(by["E4-flap"][0], "scroll top") if by.get("E4-flap") else sim.drawn_rate(EXHAUST[0])
        return all(0.5 < (sim.bypass_share(r["flows"]) or 0.0) < 0.85 and 0.15 * full < amount(r, "scroll top") < 0.70 * full for r in a)

    def rising(a, key, still=0):
        """The value climbs all the way (to the last `still` frames) and never falls."""
        v = [r[key] for r in a]
        n = len(v) - still
        return v[n - 1] > v[0] and all(y >= x - 1e-9 for x, y in zip(v, v[1:]))

    def blows(a):
        """The knock itself: a front that crosses the chamber from its corner and a jolt of the crank, on the frames after the word and none before."""
        k = next((i for i, r in enumerate(a) if r["events"]["knocking"]), None)
        if k is None:
            return False
        fronts = [r["shock"] for r in a[k:]]
        crossing = any(0 <= x < y < z for x, y, z in zip(fronts, fronts[1:], fronts[2:]))
        return crossing and max(abs(r["jolt"]) for r in a[k:]) > 0.5 * sim.JOLT_DEG and all(r["shock"] < 0 and r["jolt"] == 0 for r in a[:max(k - 2, 0)])

    def knocks(a):
        return ev("knocking")(a) and ev("damaged")(a) and blows(a) and next(r["t"] for r in a if r["events"]["knocking"]) < next(r["t"] for r in a if r["events"]["damaged"])

    def presses(a):
        """The pressure goes up the hose, then the rod starts down, and the flap has not moved."""
        came = [next((f[6] for f in r["flows"] if f[0] == "pressure"), 0.0) for r in a]
        start = next((i for i, r in enumerate(a) if r["slack"] > 0.02), None)
        return start is not None and all(r["flap"] == 0 for r in a) and a[0]["slack"] == 0 and a[-1]["slack"] > 0.9 and came[0] < 0.2 and came[start] > 0.8

    def too_much(a):
        """Half as much air again as in C5, and the needle in the red."""
        air = ("breath", "breath low", "breath top", "packed top", "packed low")
        usual = amount(by["C5-packs"][0], *air) if by.get("C5-packs") else 1e9
        return ev("overboost")(a) and rising(a, "boost") and all(amount(r, *air) > 1.5 * usual for r in a)

    def stops(a):
        """The needle climbs a good way, then stands for the shot's second half (a climb that runs on fails, and so does a needle that never moved)."""
        v = [r["boost"] for r in a]
        half = v[len(v) // 2:]
        return v[len(v) // 2] - v[0] > 0.3 and max(half) - min(half) < 0.005 and max(v) <= 1.0 + 1e-9 and rising(a, "boost", len(half)) and all(r["flap"] > 0 for r in a)

    def fills(key, other, level):
        """One film runs from empty to full while the other stands at `level`."""
        return lambda a: a[0][key] < 0.05 and a[-1][key] > 0.95 and rising(a, key) and all(r[other] == level for r in a)

    def thins(a):
        """The cylinder empties to a third in front of us, and then it knocks."""
        k = next((i for i, r in enumerate(a) if r["events"]["knocking"]), 0)
        v = [r["air"] for r in a]
        return k > 0 and v[0] > 0.9 and v[k] < 0.4 and all(y <= x + 1e-9 for x, y in zip(v, v[1:])) and blows(a)

    def three_quarters(a):
        """The tank's cooled share rises to 70 to 80 percent, and the arrows that leave have lost as much of their colour's way from hot to cool:
        on the last frame, and on every frame before it as much as the tank they cross."""
        def lost(colour):
            return [(c - h) / (k - h) for c, h, k in zip(colour, HOT, COOL)]

        def together(r):
            out = [f for f in r["flows"] if f[0] == "out pipe"]
            seen = [x for f in out for c in (f[4], f[5]) for x in lost(c)] + [x for f in r["flows"] if f[0].startswith("tube") for x in lost(f[5])]
            return bool(out) and all(abs(x - r["tank"]) <= 0.05 for x in seen)

        end = [x for f in a[-1]["flows"] if f[0] == "out pipe" for x in lost(f[5])]
        return a[0]["tank"] < 0.1 and rising(a, "tank") and 0.70 <= a[-1]["tank"] <= 0.80 and bool(end) and all(0.70 <= x <= 0.80 for x in end) and all(together(r) for r in a)

    def in_water(a):
        return flows("jacket")(a) and all(sim.in_jacket(sim.jacket_marks(drawn(r)), 0.1).all() for r in a) and all(r["glow"] == 0 for r in a)

    def whole_arrows(a):
        """No coolant arrow is seen edge-on or cut off by the water's face, and at least three stand whole in it on every frame."""
        for r in a:
            marks = sim.jacket_arrows(drawn(r))
            full = 0.6 * max(f[2] for f in r["flows"] if f[0].startswith("jacket"))
            if any(turn > 50.0 or P[:, 1].max() > 0.3 for P, turn, _ in marks) or sum(size >= full for _, _, size in marks) < 3:
                return False
        return True

    for label, what, ok in [
        ("A1-hook", "both wheels turning with gas and air on the move from frame 0", lambda a: a[-1]["spin"] - a[0]["spin"] > 360 and len(a[0]["flows"]) == 7),
        ("A2-engine", "the crank turning at a 25th of the wheel's pace", ratio),
        ("B1-burn", "the fuel catching", ev("burning")), ("B2-need", "the inlet valve opening", ev("inlet_open")),
        ("B3-atmosphere", "air drifting in through the open runner", flows("intake")), ("B4-empty", "a thinly filled cylinder", lambda a: all(0 < r["air"] < 0.2 for r in a)),
        ("C1-waste", "hot gas leaving by the exhaust valve", lambda a: flows("exhaust")(a) and all(r["outlet"] == 1 for r in a)), ("C2-spins", "gas reaching the turbine wheel", flows("scroll top")),
        ("C5-packs", "air going into the compressor and out to its scroll", lambda a: flows("breath")(a) and flows("packed top")(a)), ("C7-more", "the cylinder filling with far more air", ev("packed")),
        ("D4-outer", "the outer film filling, the inner one dry", fills("film_out", "film_in", 0.0)), ("D5-inner", "the inner film filling, the outer one full", fills("film_in", "film_out", 1.0)),
        ("D7-coke", "the shaft stopping and the oil baking black", lambda a: ev("baked")(a) and a[-1]["shaft"] == a[-2]["shaft"]), ("D8-coolant", "water moving in the jacket, inside its walls, beside a wheel gone cold", in_water), ("D8-coolant", "whole arrows, none edge-on", whole_arrows),
        ("E1-boost", "more air than the compressor gave before, the needle in the red", too_much), ("E2-knock", "the burn turning into knock, a blow, and a damaged piston", knocks), ("E2-knock", "the flame between the piston and the head", above_the_piston), ("E2-knock", "a soft sheet of flame for the knock's front", soft_front),
        ("E3-pressure", "the pressure reaching the can and the rod starting down, the flap still shut", presses), ("E4-flap", "the flap opening", ev("open")),
        ("E5-skips", "part of the exhaust going round the wheel, part still through it", split), ("E6-stops", "the boost climbing, then standing", stops), ("E7-gate", "the same split", split), ("E8-1962", "the same split", split), ("E8-1962", "the needle at 6 psi and the flap, both in the picture", six_psi),
        ("E9-spray", "the mist starting", ev("sprayed")),
        ("F1-heats", "the squeezed air turning hot", ev("heated")), ("F4-thin", "the air thinning out, then the knock", thins), ("F4-thin", "the flame between the piston and the head", above_the_piston), ("F4-thin", "a soft sheet of flame for the knock's front", soft_front), ("F5-fins", "the hot air crossing the core", ev("through")),
        ("F6-good", "three quarters of the heat gone", three_quarters),
        ("G3-limits", "the flap opening again", lambda a: ev("open")(a) and amount(a[0], "scroll top") > 0),
        ("G6-loop", "the opening's own state", lambda a: all(r["flows"] == by["A1-hook"][0]["flows"] and r["flap"] == 0 for r in a)),
    ]:
        if not by.get(label) or not ok(by[label]):
            problems.append(f"{label} does not show {what}")
    return dict(status="FAIL" if problems else "PASS", problems=problems)


def drift_time(frame, segment):
    return (frame - frame_count() if segment == "G6-loop" else frame) / FPS


def loop_seam():
    """The last frame is one frame before frame 0: the same camera and state, the wheels one step back, the arrows one step back."""
    from .turbo_say_show import project

    a, b, c = frame_state(frame_count() - 1), frame_state(0), frame_state(1)
    problems = []
    if a["cam"]["loc"] != b["cam"]["loc"] or a["cam"]["target"] != b["cam"]["target"] or abs(a["cam"]["lens"] / b["cam"]["lens"] - 1) > 0.002:
        problems.append("the camera jumps")
    if any(a[k] != b[k] for k in ("set", "flap", "flows", "crank", "inlet", "outlet", "air", "fire", "mist", "baked", "slack", "boost", "glow", "coin", "hurt")) or a["card"]:
        problems.append("the opening's scene is not the last one")
    steps = [b["spin"] - a["spin"], c["spin"] - b["spin"]]
    if abs(steps[0] - steps[1]) > 1e-6 or abs(frame_count() * wheel_step() / 360 - round(frame_count() * wheel_step() / 360)) > 1e-9:
        problems.append(f"the wheels turn {steps[0]:.2f} and {steps[1]:.2f} degrees round the seam")
    moves = []
    for p, q in ((a, b), (b, c)):
        A, B = sim.arrows(p), sim.arrows(q)
        moves.append((len(A), len(B)))
    if abs(moves[0][0] - moves[0][1]) > 2:
        problems.append(f"arrows appear at the seam: {moves[0]}")
    pts = [project(s["cam"], sim.group_points(s, "turbocharger"))[0] for s in (a, b)]
    shift = float(np.linalg.norm(pts[0] - pts[1], axis=1).max()) / 2
    if shift >= 1.5:
        problems.append(f"the picture jumps {shift:.2f} px at the 540 px seam")
    return dict(status="FAIL" if problems else "PASS", problems=problems, wheel_deg=[round(s, 3) for s in steps], arrows=moves, camera_px=round(shift, 3))


def opening_rows(frames=None) -> list[dict]:
    """The opening frames' records for hook_gate.opening_hook, from the predicted picture (the assembly uses the rendered ones)."""
    from .turbo_say_show import box01

    return [{"frame": f, "segment": st["segment"], "parts": [{"subject_box": box01(st, st["subject"][0])}]}
            for f in frames or range(FPS) for st in [frame_state(f)]]


def opening_hook():
    from benchmarks import hook_gate

    return hook_gate.opening_hook(opening_rows(range(int(segments()[0]["t1"] * FPS) + 2)), segments(), line_starts()[1], FPS)


def _frames(s):
    return [f for f in range(math.ceil(s["t0"] * FPS - 1e-9), math.ceil(s["t1"] * FPS - 1e-9)) if f < frame_count()]


def part_closeup():
    from benchmarks import hook_gate

    from .turbo_say_show import box01

    shots = []
    for s in segments():
        if s["shot"]["part"]:
            fs = _frames(s)
            fs = sorted({fs[0], fs[len(fs) // 2], fs[-1]} | set(fs[len(fs) // 2:][::6]))
            shots.append({"label": s["label"], "part": s["shot"]["part"]["name"], "boxes": [box01(frame_state(f), s["shot"]["part"]["name"]) for f in fs]})
    return hook_gate.part_closeup(shots)


def caption_clear():
    """The subject of every shot stands above the captions: at least 60 % of its height in the picture is over the band's top."""
    from .turbo_say_show import box01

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
MOMENTS = {"B1-burn": ("burning", 1, 0.45), "B2-need": ("air", 1, 0.25), "C7-more": ("air", 2, 0.40), "D2-hot": ("1,050", 1, 0.45), "D4-outer": ("outside", 1, 0.40), "D5-inner": ("inside", 1, 0.45), "D7-coke": ("carbon", 1, 0.10),
           "E1-boost": ("boost", 1, 0.35), "E2-knock": ("damaged", 1, 0.40), "E3-pressure": ("bar", 1, 0.25), "E4-flap": ("opens", 1, 0.30), "E6-stops": ("climbing", 1, 0.10), "E9-spray": ("sprayed", 1, 0.40), "F1-heats": ("hot", 1, 0.20),
           "F4-thin": ("knocks", 1, 0.12), "F6-good": ("effective", 1, 0.10), "G3-limits": ("limits", 1, 0.25)}


def still_frames():
    """(frame, label): frame 1's picture, each moment something opens, burns or bakes, one look at every other shot, the last frame."""
    out = []
    for s in segments():
        fs, m = _frames(s), MOMENTS.get(s["label"])
        f = round((word_at(s["lines"][0], m[0], m[1]) + m[2]) * FPS) if m else fs[int(0.62 * len(fs))]
        f = 0 if s["label"] == "A1-hook" else frame_count() - 1 if s["label"] == "G6-loop" else f
        out.append((min(max(f, fs[0]), fs[-1]) if s["label"] not in ("G6-loop",) else f, s["label"]))
    return out


def validate():
    return {fn.__name__: fn() for fn in (pace, opening_hook, first_second, part_closeup, caption_clear, scene_alignment, visible_action, loop_seam)}


if __name__ == "__main__":
    from . import turbo_say_show

    checks = validate()
    said = turbo_say_show.predict()
    checks["say_show (level A: predicted, visibility not measured)"] = {"status": said["status"], "problems": said["problems"], "claims": len(turbo_say_show.CLAIMS)}
    print(json.dumps(checks, indent=2))
    raise SystemExit(any(r["status"] != "PASS" for r in checks.values()))
