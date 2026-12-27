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


OPEN = look("turbo", (0, 0, 14), -27, 9, 176, 0.10)
CYL, RUN, TZ8 = (0, 0, 262), (-105, 0, 340), G._tz(8)

SHOTS = [
    shot("A1-hook", 0.0, OPEN, "200,000 RPM", push=0.05, subject="both wheels"),
    shot("A2-engine", (1, "that's", 1, -0.50), look("engine", (0, 10, 96), -22, 5, 190, 0.08), part="crank", out="whip"),
    shot("B1-burn", (2,), look("engine", (0, 0, 250), 16, 8, 150, 0.10), subject="cylinder"),
    shot("B2-need", (2, "and"), look("engine", (-14, 0, 300), -14, 6, 96, 0.11), part="intake valve"),
    shot("B3-atmosphere", (2, "but"), look("engine", (-128, 0, 338), -24, 10, 150, 0.10), part="runner"),
    shot("B4-empty", (2, "no"), look("engine", (0, 0, 238), -8, 7, 150, 0.11), subject="cylinder", out="whip"),
    shot("C1-waste", (3,), look("engine", (72, 0, 322), 22, 8, 160, 0.10), part="exhaust stub"),
    shot("C2-spins", (3, "hot"), look("turbo", (40, 0, 4), 30, 8, 96, 0.10), part="turbine wheel"),
    shot("C3-turbine", (3, "that's"), look("turbo", (40, 0, 2), 44, 9, 78, 0.10), part="turbine wheel"),
    shot("C4-shaft", (3, "a"), look("turbo", (0, 0, 0), -30, 14, 160, 0.10), subject="both wheels"),
    shot("C5-packs", (3, "packs"), look("turbo", (-46, 0, 6), -32, 8, 120, 0.10), part="compressor wheel"),
    shot("C6-compressor", (3, "that's", 2), look("turbo", (-42, 0, 2), -46, 9, 88, 0.10), part="compressor wheel"),
    shot("C7-more", (3, "more"), look("engine", (0, 0, 240), 12, 7, 140, 0.11), subject="cylinder", out="whip"),
    shot("D1-beside", (4,), look("turbo", (22, 0, 2), 24, 9, 104, 0.10), part="turbine wheel"),
    shot("D2-hot", (4, "at"), look("turbo", (38, 0, 8), 40, 12, 84, 0.10), "1,050°C", "turbine wheel", card_at=(4, "1,050")),
    shot("D3-oil", (4, "so"), look("turbo", (0, 0, 0), -6, 5, 48, 0.09), part="oil films"),
    shot("D4-outer", (4, "one"), look("slice", (0, 0, 0), 14, 9, 46, 0.10), part="outer film"),
    shot("D5-inner", (4, "one", 2), look("slice", (0, 0, 0), -12, 7, 33, 0.10), part="inner film"),
    shot("D6-bearing", (4, "that's"), look("slice", (0, 0, 0), -24, 12, 52, 0.10), part="journal bearing"),
    shot("D7-coke", (4, "shut"), look("slice", (0, 0, 2), 16, 8, 36, 0.10), part="inner film"),
    shot("D8-coolant", (4, "so", 2), look("turbo", (2, 0, 2), 8, 7, 64, 0.09), part="coolant"),
    shot("D9-shield", (4, "a"), look("turbo", (22, 6, 2), 42, 10, 66, 0.10), part="heat shield", out="whip"),
    shot("E1-boost", (5,), look("turbo", (-34, 0, 8), -26, 8, 132, 0.09), part="compressor"),
    shot("E2-knock", (5, "the"), look("engine", (0, 0, 262), 12, 6, 118, 0.11), subject="cylinder"),
    shot("E3-pressure", (5, "so"), look("turbo", (22, 0, 136), 18, 7, 118, 0.08), part="actuator"),
    shot("E4-flap", (5, "a", 2), look("turbo", (54, 0, 68), 34, 6, 66, 0.10), part="flap"),
    shot("E5-skips", (5, "extra"), look("turbo", (54, 0, 64), 28, 10, 70, 0.10), part="flap"),
    shot("E6-stops", (5, "boost", 2), look("turbo", (-34, 0, 4), -36, 9, 124, 0.10), part="compressor"),
    shot("E7-gate", (5, "that's"), look("turbo", (52, 0, 72), 30, 9, 100, 0.09), "WASTEGATE", "wastegate"),
    shot("E8-1962", (5, "in"), look("turbo", (46, 0, 70), 42, 12, 84, 0.10), part="wastegate", close=False),
    shot("E8-six", (5, "held"), look("turbo", (54, 0, 66), 24, 9, 68, 0.10), part="flap"),
    shot("E9-spray", (5, "and", 2), look("engine", (-134, 0, 350), -16, 9, 66, 0.09), part="nozzle", out="whip"),
    shot("F1-heats", (6,), look("turbo", (-28, 0, 48), -20, 8, 78, 0.10), part="scroll"),
    shot("F2-gain", (6, "at"), look("turbo", (-34, 0, 6), -28, 10, 150, 0.09), part="compressor"),
    shot("F3-degrees", (6, "180"), look("cooler", (-118, 20, 120), -26, 10, 170, 0.10), part="hot tank"),
    shot("F4-thin", (6, "hot", 2), look("engine", (0, 0, 246), 10, 7, 146, 0.11), subject="cylinder", out="whip"),
    shot("F5-fins", (6, "so"), look("cooler", (0, 20, TZ8 - 10), -14, 7, 130, 0.09), part="open tubes"),
    shot("F6-good", (6, "good"), look("cooler", (112, 20, 120), 24, 9, 170, 0.10), part="cool tank"),
    shot("F7-cooler", (6, "that's"), look("cooler", (0, 20, 120), -24, 10, 300, 0.09), "INTERCOOLER", "intercooler"),
    shot("G1-spins", (7,), look("turbo", (40, 0, 2), 34, 8, 88, 0.10), part="turbine wheel"),
    shot("G2-floats", (7, "oil"), look("slice", (0, 0, 0), -16, 8, 40, 0.10), part="inner film"),
    shot("G3-limits", (7, "a"), look("turbo", (54, 0, 68), 38, 8, 64, 0.10), part="flap"),
    shot("G4-cools", (7, "fins"), look("cooler", (30, 20, TZ8 - 14), 16, 8, 120, 0.09), part="open tubes"),
    shot(REVEAL, (7, "that's"), look("turbo", (0, 0, 36), 8, 11, 184, 0.09), "TURBOCHARGER", "turbocharger"),
    shot("G6-loop", (7, "and"), OPEN, push=0.0, subject="both wheels"),
]
CARDS = [(s["card"], s["card_at"], nxt["cue"]) for s, nxt in zip(SHOTS, SHOTS[1:]) if s["card"]]
CAPTION_LOW = tuple(s["label"] for s in SHOTS)


# ---------------------------------------------------------------- one frame

HOT, WARM, COOL, AIR = sim.HOT, sim.WARM, sim.COOL, sim.AIR
REST = dict(flap=0.0, crank=0.0, inlet=0.0, outlet=0.0, air=0.0, fire=0.0, knock=0.0, mist=0.0, baked=0.0, heat=0.0, reach=1.0, open_side=False, flows=())


@functools.lru_cache(maxsize=None)
def wheel_step() -> float:
    """Degrees a film frame the wheels are drawn turning: near sim.WHEEL_STEP, a whole number of turns over the film (the loop)."""
    n = frame_count()
    return 360.0 * round(n * sim.WHEEL_STEP / 360.0) / n


def run_down(n: float, over: float) -> float:
    """Frames' worth of turning after n frames of a shaft slowed to a stop over `over` frames."""
    u = max(0.0, min(1.0, n / over))
    return over * (u - u ** 3 + u ** 4 / 2)


def _flow(path, gap=15.0, size=0.62, speed=1.1, c0=AIR, c1=None, reach=1.0):
    return (path, gap, size, speed, c0, c1 or c0, reach)


EXHAUST = (_flow("scroll top", 13, 0.62, 1.2, HOT), _flow("scroll low", 13, 0.50, 1.2, HOT), _flow("tail", 17, 0.62, 1.2, WARM), _flow("tail low", 17, 0.62, 1.2, WARM))
BREATH = (_flow("breath", 19, 0.72, 1.3), _flow("breath low", 19, 0.72, 1.3), _flow("breath top", 19, 0.72, 1.3))


def _packed(c=AIR, gap=12.0):
    return (_flow("packed top", gap, 0.52, 1.0, c), _flow("packed low", gap, 0.46, 1.0, c))


def _mix(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def _set_state(label, t, t0, t1) -> dict:
    """What has happened by film second t in this shot."""
    s, u = dict(REST), (t - t0) / (t1 - t0)

    def go(line, word, k=1, lead=-0.05, over=0.35):
        return ease((t - word_at(line, word, k) - lead) / over)

    def turn(a, b):
        return a + (b - a) * u

    if label in ("A1-hook", "G6-loop"):
        s.update(flows=EXHAUST + BREATH)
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
    elif label == "D8-coolant":
        s.update(flows=(_flow("jacket", 9, 0.40, 0.35, COOL), _flow("jacket low", 9, 0.40, 0.35, COOL)))
    elif label == "D9-shield":
        s.update(open_side=True, flows=tuple(_flow(p, 13, 0.62, 0.5, HOT) for p in ("glare", "glare low", "glare top")))
    elif label == "D7-coke":
        s.update(baked=go(4, "bake", 1, -0.10, 0.70))
    elif label == "E1-boost":
        s.update(flows=BREATH + _packed(gap=8.5))
    elif label == "E2-knock":
        s.update(crank=turn(28, 62), fire=0.95, knock=go(5, "knock", 1, -0.06, 0.12))
    elif label == "E3-pressure":
        s.update(flap=0.0, flows=EXHAUST[:1])
    elif label == "E4-flap":
        s.update(flap=G.OPEN_DEG * go(5, "opens", 1, -0.08, 0.30), flows=EXHAUST[:1])
    elif label in ("E5-skips", "E7-gate"):
        s.update(flap=G.OPEN_DEG, flows=(_flow("bypass", 14, 0.66, 1.3, HOT, WARM),))
    elif label == "E6-stops":
        s.update(flap=G.OPEN_DEG, flows=BREATH[:2] + _packed(gap=16))
    elif label in ("E8-1962", "E8-six"):
        s.update(flap=0.7 * G.OPEN_DEG, flows=(_flow("bypass", 16, 0.62, 1.1, HOT, WARM),) + EXHAUST[1:2])
    elif label == "E9-spray":
        s.update(crank=turn(60, 130), inlet=1.0, mist=go(5, "sprayed", 1, -0.10, 0.40), flows=(_flow("intake", 40, 0.8, 1.6),))
    elif label == "F1-heats":
        w = go(6, "gets", 1, -0.06, 0.40)
        s.update(heat=w, flows=_packed(_mix(AIR, HOT, w), 9))
    elif label == "F2-gain":
        s.update(heat=1.0, flows=BREATH + _packed(HOT, 9))
    elif label == "F3-degrees":
        s.update(heat=1.0, flows=(_flow("in pipe", 20, 1.25, 1.6, HOT),) + tuple(_flow(f"tube {i}", 21, 0.56, 1.5, HOT, WARM) for i in G.OPEN_TUBES))
    elif label == "F4-thin":
        s.update(crank=turn(176, 184), heat=1.0, air=0.30, fire=0.0)
    elif label == "F5-fins":
        w = min(1.05, 0.56 * max(0.0, t - t0) / max(word_at(6, "through") + 0.05 - t0, 0.2))  # (half way across on the word)
        s.update(reach=round(w, 4), flows=tuple(_flow(f"tube {i}", 21, 0.56, 1.5, HOT, COOL, w) for i in G.OPEN_TUBES))
    elif label in ("F6-good", "F7-cooler", "G4-cools"):
        s.update(flows=(_flow("out pipe", 20, 1.25, 1.6, COOL),) + (() if label == "F6-good" else (_flow("in pipe", 20, 1.25, 1.6, HOT),)) + tuple(_flow(f"tube {i}", 21, 0.56, 1.5, HOT, COOL) for i in G.OPEN_TUBES))
    elif label == "G3-limits":
        s.update(flap=G.OPEN_DEG * go(7, "limits", 1, -0.10, 0.25), flows=(_flow("bypass", 14, 0.62, 1.3, HOT, WARM, 0.35 + 0.65 * go(7, "limits", 1, -0.05, 0.3)),))
    elif label == REVEAL:
        s.update(flap=0.0, flows=EXHAUST + BREATH[:2])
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
    cam = dict(sh["cam"])
    push = sh["push"] * u
    if label == "G6-loop":  # the opening's push, run backwards to meet it at frame 0
        push = SHOTS[0]["push"] * (t - film_seconds()) / (segs[0]["t1"] - segs[0]["t0"])
    cam["lens"] = round(cam["lens"] * (1 + push), 5)
    st.update(frame=f, clock=clock, segment=label, t=t, film_t=t, u=u, set="bench", cam=cam, part=sh["part"], subject=(sh["subject"] or sh["part"]["name"],),
              card=None, card_age=0.0, fx=_fx(segs, seg["index"], f))
    if sh["card"] and t >= at(sh["card_at"]) - 1e-9:
        st.update(card=sh["card"], card_age=t - at(sh["card_at"]))
    st["events"] = events(st)
    return st


def events(st) -> dict:
    """Plain facts that flip when the thing said happens, read off the pose's own numbers."""
    return dict(burning=st["fire"] > 0.4, inlet_open=st["inlet"] > 0.5, packed=st["air"] > 0.6, baked=st["baked"] > 0.5, knocking=st["knock"] > 0.5, open=st["flap"] > 0.5 * G.OPEN_DEG,
                sprayed=st["mist"] > 0.3, heated=st["heat"] > 0.5, through=st["reach"] > 0.55)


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

    for label, what, ok in [
        ("A1-hook", "both wheels turning with gas and air on the move from frame 0", lambda a: a[-1]["spin"] - a[0]["spin"] > 360 and len(a[0]["flows"]) == 7),
        ("A2-engine", "the crank turning at a 25th of the wheel's pace", ratio),
        ("B1-burn", "the fuel catching", ev("burning")), ("B2-need", "the inlet valve opening", ev("inlet_open")),
        ("B3-atmosphere", "air drifting in through the open runner", flows("intake")), ("B4-empty", "a thinly filled cylinder", lambda a: all(0 < r["air"] < 0.2 for r in a)),
        ("C1-waste", "hot gas leaving by the exhaust valve", lambda a: flows("exhaust")(a) and all(r["outlet"] == 1 for r in a)), ("C2-spins", "gas reaching the turbine wheel", flows("scroll top")),
        ("C5-packs", "air going into the compressor and out to its scroll", lambda a: flows("breath")(a) and flows("packed top")(a)), ("C7-more", "the cylinder filling with far more air", ev("packed")),
        ("D7-coke", "the shaft stopping and the oil baking black", lambda a: ev("baked")(a) and a[-1]["shaft"] == a[-2]["shaft"]), ("D8-coolant", "water moving in the jacket", flows("jacket")),
        ("E2-knock", "the burn turning into knock", ev("knocking")), ("E3-pressure", "the flap still shut", lambda a: all(r["flap"] == 0 for r in a)), ("E4-flap", "the flap opening", ev("open")),
        ("E5-skips", "exhaust going round the wheel, none through it", lambda a: flows("bypass")(a) and not flows("scroll top")(a)), ("E9-spray", "the mist starting", ev("sprayed")),
        ("F1-heats", "the squeezed air turning hot", ev("heated")), ("F5-fins", "the hot air crossing the core", ev("through")), ("F6-good", "cooler air leaving", flows("out pipe")),
        ("G3-limits", "the flap opening again", ev("open")), ("G6-loop", "the opening's own state", lambda a: all(r["flows"] == by["A1-hook"][0]["flows"] and r["flap"] == 0 for r in a)),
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
    if any(a[k] != b[k] for k in ("set", "flap", "flows", "crank", "inlet", "outlet", "air", "fire", "mist", "baked")) or a["card"]:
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
MOMENTS = {"B1-burn": ("burning", 1, 0.45), "B2-need": ("air", 1, 0.25), "C7-more": ("air", 2, 0.40), "D2-hot": ("1,050", 1, 0.45), "D7-coke": ("carbon", 1, 0.10), "E2-knock": ("knock", 1, 0.20),
           "E4-flap": ("opens", 1, 0.30), "E9-spray": ("sprayed", 1, 0.40), "F1-heats": ("hot", 1, 0.20), "G3-limits": ("limits", 1, 0.25)}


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
