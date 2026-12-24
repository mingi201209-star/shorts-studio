"""EP.74. Cuts keyed to the narration's words: Andrew's measured ones once the capture is in the repo, the plan's estimate until then."""

from __future__ import annotations

import functools
import json
import math
from pathlib import Path

import numpy as np

from . import tanker_geom as G
from . import tanker_sim as sim
from . import tanker_tank as K

FPS = 24
AUDIO_DIR = Path(__file__).resolve().parents[2] / "examples/episodes/ep74-audio"
REVEAL = "I2-baffle"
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
    from benchmarks.tanker_baffles.build_audio import onset_words, tighten_words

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


# ---------------------------------------------------------------- the truck's own clock

V0 = 21.0  # m/s when the brakes go on (47 mph)
LOCK_F = 15.0  # the bake's frame at which the tyres stop turning
DIVE = math.radians(1.40)  # the tractor's nose goes down this far under full braking
PRESS = math.radians(0.30)  # and this much more while the fuel stands against the front head


@functools.lru_cache(maxsize=None)
def _travel():
    """The truck's distance along the road (m) at every tenth of a bake frame, from the brake both bakes share."""
    t = np.arange(0, 400 * 10) / 240.0
    v = np.maximum(V0 - np.concatenate([[0], np.cumsum(K.decel(t[1:]) * np.diff(t))]), 0)
    return np.concatenate([[0], np.cumsum(v[:-1] * np.diff(t))])


def travel(f) -> float:
    """Where the braking truck is at a bake frame (before frame 0 it cruises)."""
    if f < 0:
        return V0 * f / K.FPS
    return float(np.interp(f * 10, np.arange(4000), _travel()))


@functools.lru_cache(maxsize=None)
def _dive(mode):
    n = sim.bake_frames(mode)
    push = np.convolve(np.pad(sim.front_height(mode), 5, mode="edge"), np.ones(11) / 11, "valid")
    a = np.convolve(np.pad(K.decel(np.arange(n) / K.FPS) / 5.0, 5, mode="edge"), np.ones(11) / 11, "valid")
    return DIVE * a + PRESS * push


def dive(mode, f) -> float:
    d = _dive(mode)
    return float(np.interp(f, np.arange(len(d)), d))


SEAM = 18.5  # the bake's frame under film frame 0: the fuel leans forward, halfway up the front head
STRIKE = 24.0  # and the one at which it has filled the head to the roof and turns over (the surface's spread leaps there: 0.81 to 1.22 m)
SLOW, SETTLE = 0.20, 0.3  # the opening's wave: its last speed against the bake's, and the frames it takes to slow to it
ROLL = 0.25  # its speed in A2, where it runs back along the roof


def held_wave(n: float) -> float:
    """Baked frames the opening's wave has run after n film frames. Full speed over the loop's seam (n <= 1), then slow motion: it leans
    on, strikes the front head on "brakes" and fills the tank's front, never slower than a fifth of the bake's own speed."""
    if n <= 1:
        return n
    return 1 + SLOW * (n - 1) + (1 - SLOW) * SETTLE * (1 - math.exp(-(n - 1) / SETTLE))


def rolling_wave(n: float) -> float:
    """The same wave n film frames after the end of A1's: no cut in the fuel's own time."""
    last = math.ceil(segments()[1]["t0"] * FPS - 1e-9) - 1
    return SEAM + held_wave(last) + ROLL * (n + segments()[1]["t0"] * FPS - last)


SQUEEZE = 0.15  # F1: the fuel's speed against the bake's
TAME = 0.60  # I4: the same; the walled tank's rise climbs the front head and the shot ends before it could reach the roof
SWING, SWING_S, DAMP = (13.0, 21.0), 1.57, 0.45  # F2: the baked frames between still and the first pulse's top, a bay's own period (s), and the pulses' decay (1/s)
GATHER = (13.0, 0.19)  # B2: the bake's frame it opens on and the fuel's speed: the front stands two thirds up the head on the word "wave"
BREAK = 0.15  # B3: the speed at which the same wave runs on, and
BACK = 0.40  # how many baked frames before B2's end it takes the wave up again: the roof is struck on "slams", not before it
SLIDE = 0.27  # C1, C2: the fuel's speed; the crest shows in C1 alone and stays whole there (it tears from the bake's frame 28 on)
ROOM = 0.38  # D4: the same, for the same reason
SLOSH = 0.15  # I3: the same; from the bake's frame 25 on the walled tank's crest shuts air in
BRIM, WARM = 0.945, 0.9905  # D1 fills to here and D2 swells from here: at 0.992 the surface would leave the pane (its top edge stands at 0.9918)
SHOVE, SHOVE_S, NOD = 0.20, 0.62, math.radians(0.14)  # A2: how far the wave's hit throws the truck forward (m), the time of one rocking (s), and how far its nose dips with it (over 1.94 degrees in all the cab would sit on its springs)


def shove(s: float) -> float:
    """The throw's share s seconds after the hit: forward at once, a third past its new place, back and at rest (a damped spring)."""
    if s <= 0:
        return 0.0
    w, d = 2 * math.pi / SHOVE_S, 0.32
    e = w * math.sqrt(1 - d * d)
    return 1 - math.exp(-d * w * s) * (math.cos(e * s) + d * w / e * math.sin(e * s))


def pulse(s: float) -> float:
    """The baffled bake's frame s seconds into F2, which opens on a pulse's top (F1 leaves the front high). Fuel shut in a bay
    1.83 m long and 1 m deep swings about its leaning rest once in 1.57 s (w^2 = g k tanh kh); the bake's first rise, run up and
    down at that pace and dying out, is that swing."""
    s += SWING_S / 2
    w = 1 - math.exp(-DAMP * s) * math.cos(2 * math.pi * s / SWING_S)
    top = 1 + math.exp(-DAMP * SWING_S / 2)
    return SWING[0] + (SWING[1] - SWING[0]) * w / top


# ---------------------------------------------------------------- cameras


def look(aim, az, el, width, dist, lift=0.0, roll=0.0):
    """A camera dist metres from aim (the truck's frame), az degrees round from straight ahead of the truck toward the driver's side,
    el degrees up, its picture width metres across at the aim; the aim sits lift of the picture's height above its middle (the captions
    take the lower third). roll (degrees) leans the camera: negative lets the picture's left side drop."""
    a, e = math.radians(az), math.radians(el)
    d = np.array([-math.cos(e) * math.sin(a), math.cos(e) * math.cos(a), math.sin(e)])
    up = np.array([0, 0, 1.0]) - d * d[2]
    aim = np.asarray(aim, float) - up / np.linalg.norm(up) * lift * width * 16 / 9
    loc = aim + dist * d
    return dict(loc=tuple(round(float(v), 5) for v in loc), target=tuple(round(float(v), 5) for v in aim), lens=round(36 * dist / width, 4), fstop=0.0, roll=roll)


P = dict
TZ, BAY = G.TZ, K.LENGTH / K.BAYS


def shot(label, cue, state, cam, card="", part=None, out=None, circle=None, push=0.05, close=None, card_at=None, subject=None, fixed=False):
    return dict(label=label, cue=cue, lines=[1 if cue == 0.0 else cue[0]], state=state, cam=cam, card=card, card_at=card_at or cue, subject=subject,
                part=dict(name=part, groups=[part]) if part else None, out=out, circle=circle, push=push, close=bool(part) if close is None else close, fixed=fixed)


OPEN = look((-0.40, 1.02, 2.75), 80, 9, 8.4, 9.0, 0.12, -3.5)

SHOTS = [
    shot("A1-lurch", 0.0, "brake", OPEN, "SLOSH", push=0.05, subject="front fuel"),
    shot("A2-hit", (1, "lurches"), "surge", look((-0.40, 0.30, TZ), 108, 9, 4.4, 11.0, 0.13), subject="front wall", out="whip"),
    shot("B1-empty", (2,), "roll", look((-0.4, -4.6, TZ), 68, 13, 5.2, 13.0, 0.13), subject="empty bore"),
    shot("B2-wave", (2, "fuel", 1, -0.10), "wave", look((-0.4, -2.3, TZ), 118, 9, 4.4, 9.5, 0.13), part="wave"),
    shot("B3-slam", (2, "it"), "slam", look((-0.4, -0.70, TZ), 74, 5, 2.5, 6.0, 0.12), part="slam", out="whip"),
    shot("C1-ice", (2, "on"), "ice", look((-0.2, 3.5, 1.45), 38, 5, 6.2, 13.0, 0.10), subject="cab", fixed=True),
    shot("C2-cross", (2, "into"), "ice", look((0.0, 6.0, 1.3), 78, 16, 8.6, 17.0, 0.08), subject="cab", fixed=True),
    shot("C3-tip", (2, "sideways"), "tip", look((0.0, -10.2, 1.70), 135, 5, 5.2, 13.0, 0.09), subject="left wheels"),
    shot("D1-fill", (3,), "fill", look((-0.4, -2.6, TZ), 58, 13, 4.2, 9.5, 0.13), part="near fuel"),
    shot("D2-warm", (3, "fuel"), "warm", look((-0.4, -0.86, TZ + 0.81), 64, 12, 1.8, 4.6, 0.24), part="warm fuel", close=True),
    shot("D3-law", (3, "so", 2), "room", look((-0.4, -0.9, TZ + 0.45), 80, 5, 3.0, 6.5, 0.12), part="gap", circle=(("w", 3, "empty", 1, -0.04), "gap")),
    shot("D4-room", (3, "and"), "wave", look((-0.4, -2.2, TZ), 128, 12, 4.2, 9.0, 0.13), part="wave", out="whip"),
    shot("E1-walls", (4,), "walls", look((-0.1, -2.35, TZ), 46, 12, 2.95, 6.8, 0.12), part="wall one"),
    shot("E2-holes", (4, "and"), "walls", look((0.3, -BAY, TZ), 38, 5, 2.15, 4.6, 0.12), part="wall one"),
    shot("F1-squeeze", (4, "fuel"), "held", look((-0.35, -BAY + 0.15, TZ), 50, 10, 2.7, 6.0, 0.12), part="bay fuel"),
    shot("F2-pulses", (4, "but"), "held", look((-0.4, -2.35, TZ), 66, 14, 4.8, 11.0, 0.13), part="bays"),
    shot("G1-drain", (4, "and", 2), "drain", look((-0.15, -BAY, TZ - 0.50), 38, 12, 1.6, 4.2, 0.12), part="low opening", out="whip"),
    shot("H1-but", (5,), "mixed", look((0.0, -2.35, TZ), 42, 12, 2.95, 6.6, 0.12), part="wall one"),
    shot("H2-solid", (5, "some"), "mixed", look((0.35, -2 * BAY, TZ), 36, 6, 2.25, 4.8, 0.12), part="solid wall"),
    shot("H3-seal", (5, "separate", 1, -0.10), "mixed", look((-0.35, -2 * BAY, TZ), 52, 11, 2.55, 6.0, 0.12), part="solid wall"),
    shot("H4-bulkhead", (5, "that's"), "mixed", look((0.25, -2 * BAY, TZ), 48, 8, 2.35, 5.4, 0.12), "BULKHEAD", "solid wall"),
    shot("H5-hatch", (5, "each"), "park", look((0.0, -5.20, 3.10), 14, 17, 1.75, 2.6, 0.02), part="near hatch", close=True),
    shot("H6-fuels", (5, "so"), "fuels", look((-0.4, -2 * BAY, TZ - 0.05), 74, 11, 3.5, 8.0, 0.12), part="petrol side"),
    shot("H7-apart", (5, "without", 1, -0.10), "fuels", look((-0.4, -2 * BAY, TZ - 0.10), 90, 4, 1.7, 5.0, 0.12), part="diesel edge", out="zoom"),
    shot("I1-wall", (6,), "walls", look((0.0, -BAY - 0.25, TZ), 38, 9, 2.75, 5.6, 0.12), part="wall one"),
    shot(REVEAL, (6, "that's"), "walls", look((0.25, -BAY, TZ), 56, 6, 2.2, 5.0, 0.12), "BAFFLE", "wall one"),
    shot("I3-slosh", (6, "baffles"), "held", look((-0.4, -2.9, TZ), 104, 11, 4.4, 10.0, 0.13), part="bays"),
    shot("I4-tame", (6, "but"), "tamed", look((-0.40, -1.6, 1.95), 50, 10, 8.6, 17.0, 0.12), subject="front fuel"),
    shot("I5-loop", (6, "take"), "loop", OPEN, push=0.0, subject="front fuel"),
]
CARDS = [(s["card"], s["card_at"], nxt["cue"]) for s, nxt in zip(SHOTS, SHOTS[1:]) if s["card"]]
CAPTION_LOW = tuple(s["label"] for s in SHOTS)


# ---------------------------------------------------------------- one frame

REST = dict(shell="cut", walls="none", fuel=None, bake=None, bake_f=None, truck_y=0.0, pitch=0.0, roll=0.0, spin=0.0, skid=0.0, cross=False, level=None, thrown=0.0)
WHOLE = (-99.0, 99.0)
STAND = -5.35  # where the truck stands before the stop line (its bumper is 4.9 m ahead of its own zero)


def _braking(mode, f, y0, window=WHOLE):
    """The truck and its fuel at a frame of a bake: the same clock moves both."""
    lock = max(0.0, f - LOCK_F)
    skid = travel(f) - travel(LOCK_F) if lock else 0.0
    return dict(bake=mode, bake_f=f, fuel=(mode, round(f, 2), *window), truck_y=y0 + travel(f), pitch=dive(mode, f), spin=(y0 + travel(min(f, LOCK_F))) / G.TYRE_R, skid=skid)


def calm(levels, kinds=None, tilt=0.0):
    """Compartments (rear wall, front wall, share filled, fuel) standing still."""
    return ("still", tuple((y0, y1, round(K.level_z(s) if s < 0.9999 else K.B + 0.05, 4), tilt, k) for y0, y1, s, k in levels))


def _set_state(label, kind, t, t0, t1) -> dict:
    """What has happened by film second t in this shot."""
    s, n = dict(REST), (t - t0) * FPS
    if kind == "brake":
        s.update(_braking("bare", SEAM + n, -40.0))
        s.update(fuel=("bare", round(SEAM + held_wave(n), 2), *WHOLE))
    elif kind == "loop":
        s.update(_braking("bare", SEAM + (t - film_seconds()) * FPS, -40.0))
    elif kind == "surge":  # A1 goes on: truck and wave both start from where the cut left them (the truck's clock eased to 0.74, or it would outrun the bake)
        s.update(_braking("bare", SEAM + t0 * FPS + 0.74 * n, -40.0))
        s.update(fuel=("bare", round(rolling_wave(n), 2), *WHOLE))
        x = shove(t - word_at(1, "lurches"))  # the wave has struck: the truck is thrown forward under the lens and rocks to rest
        s.update(thrown=SHOVE * x, truck_y=s["truck_y"] + SHOVE * x, skid=s["skid"] + SHOVE * x, pitch=s["pitch"] + NOD * x)
    elif kind == "roll":  # the brakes go on as the shot ends
        s.update(_braking("bare", 11 + (t - t1) * FPS * 0.9, -45.0))
    elif kind == "wave":
        a, rate = GATHER if label == "B2-wave" else (9.0, ROOM)
        s.update(_braking("bare", a + n * rate, -45.0))
    elif kind == "slam":
        before = next(q for q in segments() if q["label"] == "B2-wave")
        s.update(_braking("bare", GATHER[0] + (t0 - before["t0"]) * FPS * GATHER[1] - BACK + n * BREAK, -45.0))
    elif kind == "ice":
        a = word_at(2, "shove") - 0.14
        e = a + 2.87  # (its nose crosses the line on "intersection")
        go = max(0.0, min(1.0, (t - a) / (e - a)))
        f = 14 + (t - at((2, "on"))) * FPS * SLIDE
        s.update(bake="bare", bake_f=f, fuel=("bare", round(f, 2), *WHOLE), cross=True, truck_y=STAND + 4.6 * go ** 1.6, pitch=0.35 * dive("bare", f))
    elif kind == "tip":
        a, e = word_at(2, "tip") - 0.62, word_end(2, "rig") + 0.30
        y = -30.0 + 15.0 * (t - t0)
        s.update(shell="full", truck_y=y, spin=y / G.TYRE_R, roll=math.radians(13.5) * max(0.0, min(1.0, (t - a) / (e - a))) ** 1.6)
    elif kind in ("fill", "warm", "room"):
        if kind == "fill":
            a, e = t0 + 0.10, word_end(3, "top") + 0.05
            q = K.FILL + (BRIM - K.FILL) * ease((t - a) / (e - a))
        elif kind == "warm":
            a, e = word_at(3, "expands") - 0.10, word_at(3, "warms") + 0.30
            q = BRIM + (WARM - BRIM) * ease((t - a) / (e - a))
        else:
            q = 0.90  # drawn larger than the law's 1 %, to be seen from the side
        s.update(level=round(q, 5), fuel=calm([(-99.0, 99.0, q, "regular")]))
    elif kind == "walls":
        s.update(walls="baffled")
    elif kind == "held":
        a, rate = {"F1-squeeze": (17.0, 0.60), "F2-pulses": (15.0, 1.0), "I3-slosh": (16.0, 0.62)}[label]
        s.update(_braking("baffled", a + n * rate, -45.0), walls="baffled")
        if label == "F1-squeeze":  # (the truck keeps its pace, the fuel is slowed: it ends near F2's first level instead of up on the roof)
            s.update(fuel=("baffled", round(a + SQUEEZE * n, 2), *WHOLE))
        if label == "I3-slosh":
            s.update(fuel=("baffled", round(a + SLOSH * n, 2), *WHOLE))
        if label == "F2-pulses":
            s.update(fuel=("baffled", round(pulse(t - t0), 2), *WHOLE))
    elif kind == "tamed":
        s.update(_braking("baffled", 2 + n, -40.0), walls="baffled")
        s.update(fuel=("baffled", round(2 + TAME * n, 2), *WHOLE))
    elif kind == "drain":
        a, e = t0 - 0.2, t1 + 0.6
        q = 0.39 - 0.385 * min(1.0, (t - a) / (e - a))
        s.update(walls="baffled", level=round(q, 5), fuel=calm([(-99.0, 99.0, q, "regular")], tilt=0.012))
    elif kind == "mixed":
        s.update(walls="mixed", fuel=calm([(-4 * BAY, -2 * BAY, K.FILL, "regular")]))  # one compartment holds its fuel, the next stays dry: the solid wall seals
    elif kind == "park":
        s.update(shell="full")
    elif kind == "fuels":
        s.update(walls="mixed", fuel=calm([(-2 * BAY, 99.0, 0.80, "regular"), (-4 * BAY, -2 * BAY, 0.66, "diesel"), (-99.0, -4 * BAY, 0.80, "regular")]))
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
    st = _set_state(label, sh["state"], t, t0, t1)
    cam = dict(sh["cam"])
    push = sh["push"] * u
    if label == "I5-loop":  # the opening's push, run backwards to meet it at frame 0
        push = SHOTS[0]["push"] * (t - film_seconds()) / (segs[0]["t1"] - segs[0]["t0"])
    cam["lens"] = round(cam["lens"] * (1 + push), 5)
    ride = STAND if sh["fixed"] else st["truck_y"] - st["thrown"]  # (the lens does not go along with the throw: that is what shows it)
    for k in ("loc", "target"):
        cam[k] = (cam[k][0], round(cam[k][1] + ride, 5), cam[k][2])
    st.update(frame=f, segment=label, t=t, film_t=t, u=u, set="cross" if st["cross"] else "road", cam=cam, part=sh["part"], subject=(sh["subject"] or sh["part"]["name"],),
              card=None, card_age=0.0, fx=_fx(segs, seg["index"], f))
    if sh["card"] and t >= at(sh["card_at"]) - 1e-9:
        st.update(card=sh["card"], card_age=t - at(sh["card_at"]))
    st["events"] = events(st)
    return st


def fuel_f(st) -> float:
    """The baked frame of the fuel that is drawn. The renderer writes it into its records ("fuel_f"); in the timeline's own states it is in
    the fuel's key. (bake_f is the truck's clock: the two part in A1, A2, F1, F2, I3 and I4.)"""
    if st.get("fuel_f") is not None:
        return st["fuel_f"]
    return st["fuel"][1] if st.get("fuel") and st["fuel"][0] in sim.MODES else st["bake_f"]


def _at(measure, st) -> float:
    """A measure of the bakes (one value a baked frame) at the drawn fuel's frame."""
    h = measure(st["bake"])
    return float(np.interp(fuel_f(st), np.arange(len(h)), h))


def thrown(st) -> float:
    """How far (m) the truck stands ahead of where its lens rides: read off the two themselves (a frame's record carries both)."""
    sh = next(q for q in SHOTS if q["label"] == st["segment"])
    return 0.0 if sh["fixed"] else st["truck_y"] - (st["cam"]["loc"][1] - sh["cam"]["loc"][1])


def events(st) -> dict:
    """Plain facts that flip when the thing said happens, read off the bake and the pose's own numbers."""
    wet = _at(sim.front_height, st) if st["bake"] else 0.0
    roof = _at(sim.ceiling_share, st) if st["bake"] else 0.0
    q = st["level"]
    return dict(slammed=roof > 0.10, climbed=wet > 0.5, lurched=thrown(st) > 0.6 * SHOVE, struck=st["bake"] == "bare" and fuel_f(st) >= STRIKE, rolled=roof > 0.5, over_line=st["cross"] and st["truck_y"] + 4.9 > 1.2, tipped=st["roll"] > math.radians(3.0), filled=q is not None and q > 0.93, expanded=q is not None and q > 0.990,
                drained=q is not None and q < 0.115)


# ---------------------------------------------------------------- gates

PARTS = ["bulkhead", "baffle"]
PAYOFF = ["baffles", "baffle"]
SECONDS = (52.5, 56.0)  # aimed at 53-56 s; the interim Andrew recording runs 52.7 s, inside the original 49-54 s brief, so the floor gives 0.5 s


def pace(segs=None):
    from benchmarks.hook_gate import length_rule, opening_rule, script_rule

    segs = segs or segments()
    lines = [b["narration_en"] for b in _audio()["beats"]]
    seconds, starts = total_seconds(), line_starts()
    script = script_rule(lines, PAYOFF, PARTS, starts, seconds)
    problems = opening_rule(segs, starts[1]) + length_rule(seconds) + script["problems"]
    if not SECONDS[0] <= seconds <= SECONDS[1]:
        problems.append(f"{seconds:.1f} s, outside the brief's {SECONDS[0]:g}-{SECONDS[1]:g} s")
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
    return dict(status="FAIL" if problems else "PASS", problems=problems, script=script, cuts_per_min=round(cuts, 1), words=n, wpm=round(wpm, 1), payoff_at=round(word_at(6, "baffle") / seconds, 3),
                seconds=seconds, closeup_share=round(close, 3), words_from="the plan's estimate" if estimated() else "the recording")


def scene_alignment(segs=None):
    segs = segs or segments()
    problems = [f"wrong shot for line {i}" for i, t in enumerate(line_starts(), 1)
                if not any(i in s["lines"] and s["t0"] <= t + 0.06 < s["t1"] for s in segs)]
    return dict(status="FAIL" if problems else "PASS", problems=problems)


AIR = 0.01  # I3: the most air (m2 of the pane) that the fuel may shut in
CALM = 0.05  # F2: the most of the front six metres' roof that fuel may touch (the still tank: 0; the bare tank's wave: 1.0)


def visible_action(rows=None):
    """What is said is what happens in its shot, read from the frames' own numbers."""
    rows = rows or [frame_state(f) for f in range(frame_count())]
    by = {}
    for r in rows:
        by.setdefault(r["segment"], []).append(r)
    problems = []

    def ev(name):
        return lambda a: not a[0]["events"][name] and a[-1]["events"][name]

    def roof(r):
        return _at(sim.ceiling_share, r)

    def rises(v, least):
        """How often a curve climbs by at least that much from a low point before it falls back."""
        n, low, high, up = 0, v[0], v[0], False
        for x in v:
            if up:
                high = max(high, x)
                if x < high - least / 2:
                    up, low = False, x
            else:
                low = min(low, x)
                if x > low + least:
                    n, up, high = n + 1, True, x
        return n

    def brakes(a):
        """The truck skids on; the fuel starts leaning, off the roof, strikes on "brakes" and never stops or runs back."""
        w, hit = [fuel_f(r) for r in a], next((r["t"] for r in a if r["events"]["struck"]), -9.0)
        n = (len(a) - 1) / max((a[-1]["t"] - a[0]["t"]) * FPS, 1e-9)  # (every frame, or a sample of them)
        steady = all(y - x >= 0.19 / n for x, y in zip(w, w[1:]))
        return (steady and a[0]["truck_y"] + 15 < a[-1]["truck_y"] and a[0]["spin"] == a[-1]["spin"] and roof(a[0]) < 0.02 and roof(a[-1]) > 0.30
                and abs(hit - word_at(1, "brakes")) < 0.25)

    def runs_on(a):
        """A2 opens on the fuel's next moment (no rewind over the cut), then the wave closes half of the tank's front roof; and on
        "lurches" the truck itself is thrown forward under the lens, its nose dipping, and stays there."""
        last = by.get("A1-lurch", [None])[-1]
        gap = fuel_f(a[0]) - fuel_f(last) if last else -1.0
        on = [r for r in a if thrown(r) > 0.6 * SHOVE]
        lurch = (bool(on) and abs(thrown(a[0])) < 0.02 and word_at(1, "lurches") <= on[0]["t"] <= word_end(1, "lurches") and on == a[-len(on):]
                 and max(thrown(r) for r in a) > 0.15 and max(r["pitch"] for r in a) - a[0]["pitch"] > math.radians(0.15))
        return 0 < gap <= 1.0 and ev("rolled")(a) and lurch

    def gathers(a):
        """One giant wave: the bare tank's surface leans over its whole length by the end, and stands two thirds up the head on the word."""
        said = next((r for r in a if r["t"] >= word_at(2, "wave") - 1e-6), a[-1])
        return sim.surface_spread("bare")[min(int(fuel_f(a[-1])), 160)] > 0.45 and _at(sim.front_height, said) >= 0.65

    def slams(a):
        """It strikes the roof on the word, and more of the roof than the walled tank's slosh ever does: the giant one is the bare one."""
        return ev("slammed")(a) and bool(by.get("I3-slosh")) and max(roof(r) for r in a) > max(roof(r) for r in by["I3-slosh"])

    def sloshes(a):
        """Fuel rises to the roof behind the walls too, less of it than without them, and shuts no air in (it was a hole in the pane)."""
        return (roof(a[0]) < 0.05 and 0.10 < max(roof(r) for r in a) < 0.90 * sim.ceiling_share("bare").max()
                and max(sim.trapped_air(r["bake"], fuel_f(r)) for r in a) <= AIR)

    def pulses(a):
        """Two swings one can see, and never more than a twentieth of the front roof touched: the bare tank's wave runs along all of it."""
        wet = [_at(sim.front_height, r) for r in a]
        return rises(wet, 0.15) >= 2 and max(wet) - min(wet) > 0.30 and max(roof(r) for r in a) <= CALM < 0.1 * sim.ceiling_share("bare").max()

    def tamed(a):
        """The walled truck brakes, its fuel visibly climbs the front head, and the roof stays all but dry."""
        wet = [_at(sim.front_height, r) for r in a]
        return (all(r["bake"] == "baffled" and r["walls"] == "baffled" for r in a) and a[-1]["pitch"] > a[0]["pitch"]
                and max(roof(r) for r in a) <= CALM and wet[-1] - wet[0] > 0.30)
    for label, what, ok in [
        ("A1-lurch", "the braking truck skidding on while its fuel leans forward and strikes the front head on the word", brakes),
        ("A2-hit", "the same wave running on along the roof while the truck is thrown forward on the word", runs_on),
        ("B3-slam", "the wave hitting the front head and more of the roof than the walled tank's slosh", slams),
        ("B1-empty", "a bare tank, its fuel still level", lambda a: all(r["walls"] == "none" for r in a) and a[0]["bake_f"] < 7),
        ("B2-wave", "the wave building in one length, high up the head as it is named", gathers),
        ("C1-ice", "the standing truck starting to slide, its wheels still", lambda a: a[0]["truck_y"] == STAND < a[-1]["truck_y"] and all(r["spin"] == 0 for r in a)),
        ("C2-cross", "the nose over the line", lambda a: a[-1]["events"]["over_line"]), ("C3-tip", "the left-hand wheels leaving the road", ev("tipped")),
        ("D1-fill", "the tank filling", ev("filled")), ("D2-warm", "the fuel swelling to the roof", ev("expanded")), ("D3-law", "room left at the top", lambda a: all(0.85 < r["level"] < 0.95 for r in a)),
        ("E1-walls", "walls across the tank", lambda a: all(r["walls"] == "baffled" for r in a)),
        ("F2-pulses", "short pulses that stay off the roof", pulses),
        ("I3-slosh", "fuel still sloshing up to the roof, less of it than without walls, with no air shut in under it", sloshes),
        ("G1-drain", "the level falling past the low opening", ev("drained")), ("H2-solid", "a wall without holes", lambda a: all("Bulkhead 2" in sim.pose(r) for r in a[:1] + a[-1:])),
        ("H5-hatch", "the closed tank's hatches", lambda a: all(r["shell"] == "full" for r in a)), ("H6-fuels", "two fuels in one tank", lambda a: len({c[4] for c in a[0]["fuel"][1]}) == 2),
        (REVEAL, "the perforated wall as it is named", lambda a: all("Baffle 1" in sim.pose(r) for r in a[:1] + a[-1:])),
        ("I4-tame", "the walled truck braking while its fuel climbs the front head and stays off the roof", tamed),
        ("I5-loop", "the walls gone and the wave on its way", lambda a: all(r["walls"] == "none" for r in a) and a[0]["bake_f"] < a[-1]["bake_f"] < SEAM),
    ]:
        if not by.get(label) or not ok(by[label]):
            problems.append(f"{label} does not show {what}")
    return dict(status="FAIL" if problems else "PASS", problems=problems)


def drift_time(frame, segment):
    return (frame - frame_count() if segment == "I5-loop" else frame) / FPS


def drift_pixels(st):
    """Points of the truck and the guardrail through the same local translation and XYZ drift as RL.organic."""
    from benchmarks.realism import params as rp

    c = st["cam"]
    eye = np.asarray(c["loc"])
    z = eye - c["target"]
    z /= np.linalg.norm(z)
    x = np.cross((0, 0, 1), z)
    x /= np.linalg.norm(x)
    basis = np.stack([x, np.cross(z, x), z], axis=1) @ _rz(math.radians(c["roll"]))
    R = rp.QUALITY
    k = rp.organic_offset(drift_time(st["frame"], st["segment"]), 0, R.organic_deg, R.organic_pos, R.organic_hz)
    rot = np.linalg.multi_dot([_rz(math.radians(k["roll"])), sim.ry(math.radians(k["yaw"])), sim.rx(math.radians(k["pitch"]))])
    y = st["truck_y"]
    points = np.array([(-0.4, y - 3, 2.1), (-1.0, y + 2, 2.4), (0.0, y + 4.8, 1.2), (0.3, y - 1, 2.9)])
    dist = np.linalg.norm(points.mean(0) - eye)
    local = ((points - eye) @ basis - dist * np.array([k["dx"], k["dy"], k["dz"]])) @ rot
    return (540 * c["lens"] / 36) * local[:, :2] / -local[:, 2:]


def _rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def loop_seam():
    """The last frame is one frame before frame 0: the same camera on the truck, the same skid, the bake one frame earlier."""
    a, b, c = frame_state(frame_count() - 1), frame_state(0), frame_state(1)
    problems = []
    rel = [np.subtract(s["cam"]["loc"], (0, s["truck_y"], 0)) for s in (a, b)]
    if np.abs(rel[0] - rel[1]).max() > 1e-4 or abs(a["cam"]["lens"] / b["cam"]["lens"] - 1) > 0.004:
        problems.append("the camera jumps")
    if any(a[k] != b[k] for k in ("set", "shell", "walls", "bake", "roll", "spin")) or a["card"]:
        problems.append("the opening's scene is not the last one")
    steps = [b["bake_f"] - a["bake_f"], c["bake_f"] - b["bake_f"]]
    if any(abs(s - 1) > 0.02 for s in steps):
        problems.append(f"the fuel runs {steps[0]:.2f} and {steps[1]:.2f} baked frames round the seam, not 1")
    road = [b["truck_y"] - a["truck_y"], c["truck_y"] - b["truck_y"]]
    if abs(road[0] - road[1]) > 0.03:
        problems.append(f"the truck covers {road[0]:.2f} and {road[1]:.2f} m round the seam")
    if abs(a["pitch"] - b["pitch"]) > math.radians(0.08):
        problems.append("the truck's nose jumps")
    shift = float(np.linalg.norm(drift_pixels(a) - drift_pixels(b), axis=1).max())
    if shift >= 1.5:
        problems.append(f"the picture jumps {shift:.2f} px at the 540 px seam")
    return dict(status="FAIL" if problems else "PASS", problems=problems, baked_frames=[round(s, 3) for s in steps], road_m=[round(v, 3) for v in road], drift_px=round(shift, 3))


def opening_rows(frames=None) -> list[dict]:
    """The opening frames' records for hook_gate.opening_hook, from the predicted picture (the assembly uses the rendered ones)."""
    from .tanker_say_show import box01

    return [{"frame": f, "segment": st["segment"], "parts": [{"subject_box": box01(st, "front fuel")}]}
            for f in frames or range(FPS) for st in [frame_state(f)]]


def opening_hook():
    from benchmarks import hook_gate

    return hook_gate.opening_hook(opening_rows(range(int(segments()[0]["t1"] * FPS) + 2)), segments(), line_starts()[1], FPS)


def part_closeup():
    from benchmarks import hook_gate

    from .tanker_say_show import box01

    shots = []
    for s in segments():
        if s["shot"]["part"]:
            fs = [f for f in range(math.ceil(s["t0"] * FPS - 1e-9), math.ceil(s["t1"] * FPS - 1e-9)) if f < frame_count()]
            fs = sorted({fs[0], fs[len(fs) // 2], fs[-1]} | set(fs[len(fs) // 2:][::6]))  # (a fuel surface takes a while to build)
            shots.append({"label": s["label"], "part": s["shot"]["part"]["name"], "boxes": [box01(frame_state(f), s["shot"]["part"]["name"]) for f in fs]})
    return hook_gate.part_closeup(shots)


def caption_clear():
    """The subject of every shot stands above the captions: at least 60 % of its height in the picture is over the band's top."""
    from .tanker_say_show import box01

    top, problems, out = 1 - 1160 / 1920, [], {}
    for s in segments():
        name = s["shot"]["subject"] or s["shot"]["part"]["name"]
        b = box01(frame_state(math.ceil((s["t0"] + 0.6 * (s["t1"] - s["t0"])) * FPS)), name)
        lo, hi = max(0.0, b[2]), min(1.0, b[3])
        share = 1.0 if lo >= top else max(0.0, (hi - top) / max(hi - lo, 1e-6))
        out[s["label"]] = round(share, 2)
        if share < 0.60:
            problems.append(f"{s['label']}: only {share:.0%} of the {name} is above the captions")
    return dict(status="FAIL" if problems else "PASS", problems=problems, above=out)


def first_second():
    from benchmarks import hook_gate

    return hook_gate.first_second(cards(), first_word_s())


def still_frames():
    """(frame, label): frame 1's picture, each moment something hits, slides or lifts, one look at every other shot, the last frame."""
    out = []
    for s in segments():
        a, e = s["t0"], s["t1"]
        t = {"A1-lurch": 0.0, "A2-hit": word_at(1, "lurches") + 0.40, "B3-slam": word_at(2, "slams") + 0.28, "C2-cross": word_end(2, "intersection"), "C3-tip": word_end(2, "rig") - 0.05,
             "D1-fill": word_at(3, "top") + 0.10, "D2-warm": word_at(3, "warms") + 0.06, "D3-law": word_at(3, "empty") + 0.30, "G1-drain": word_at(4, "drain") + 0.12, "I5-loop": (frame_count() - 1) / FPS}.get(s["label"], a + 0.62 * (e - a))
        t = min(t, e - 1.5 / FPS) if s["label"] != "I5-loop" else t
        out.append((max(math.ceil(a * FPS - 1e-9), int(round(t * FPS, 6))), s["label"]))
    return out


def validate():
    return {fn.__name__: fn() for fn in (sim.tanker_physics, pace, opening_hook, first_second, part_closeup, caption_clear, scene_alignment, visible_action, loop_seam)}


if __name__ == "__main__":
    from . import tanker_say_show

    checks = validate()
    said = tanker_say_show.predict()
    checks["say_show (level A: predicted, visibility not measured)"] = {"status": said["status"], "problems": said["problems"], "claims": len(tanker_say_show.CLAIMS)}
    print(json.dumps(checks, indent=2))
    raise SystemExit(any(r["status"] != "PASS" for r in checks.values()))
