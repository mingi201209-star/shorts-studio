"""EP.72. Cuts keyed to the narration's words: Andrew's measured ones once the capture is in the repo, the plan's estimate until then."""

from __future__ import annotations

import functools
import json
import math
from pathlib import Path

from . import muffler_geom as G
from . import muffler_sim as sim

FPS = 24
AUDIO_DIR = Path(__file__).resolve().parents[2] / "examples/episodes/ep72-audio"
REVEAL = "H1-reveal"
TRANS_FRAMES = 3
GAP_S, LEAD_S, TAIL_S = 0.25, 0.06, 0.30  # build_audio's own
CHAR_S, STOP_S = 0.05, 0.16  # Andrew at -10 %, measured on EP.71: seconds a letter, and a tightened pause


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
        t = c + GAP_S - LEAD_S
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
    from benchmarks.muffler_drain.build_audio import onset_words, tighten_words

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


_ease = sim.ease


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


def look(aim, az, el, width, dist):
    """A camera dist metres from aim, az degrees round from straight behind the car (+ toward its right side), el degrees up, its
    picture width metres across at the aim."""
    a, e = math.radians(az), math.radians(el)
    loc = (aim[0] + dist * math.cos(e) * math.sin(a), aim[1] - dist * math.cos(e) * math.cos(a), aim[2] + dist * math.sin(e))
    return dict(loc=tuple(round(v, 5) for v in loc), target=tuple(aim), lens=round(36 * dist / width, 4), fstop=0.0, roll=0.0)


CX, CY, CZ = G.CAR_AT
BZ = G.BENCH_AT[2]
LOW = BZ - G.B  # the sectioned can's underside
OPEN = look((0.0, CY - 0.05, 0.053), -17, 6, 0.678, 2.1)

P = dict  # (a part: its name in the records, the group it is measured on)


def shot(label, cue, stage, cam, card="", part=None, out=None, circle=None, push=0.06, close=None, card_at=None):
    return dict(label=label, cue=cue, lines=[1 if cue == 0.0 else cue[0]], stage=stage, cam=cam, card=card, card_at=card_at or cue,
                part=dict(name=part, groups=[part]) if part else None, out=out, circle=circle, push=push,
                close=bool(part) if close is None else close)


SHOTS = [
    shot("A1-fall", 0.0, "car", OPEN, "RUSTED OFF", "old muffler", push=0.04, close=False),
    shot("A2-inside", (1, "rust"), "car", look((-0.03, CY - 0.13, 0.026), -10, 4, 0.181, 0.60), part="rust hole", out="whip"),
    shot("B1-burn", (2,), "pails", look((0.0, 0.0, 0.132), -46, 51, 0.445, 1.45)),
    shot("B2-water", (2, "about"), "pails", look((0.109, 0.0, 0.143), 29, 54, 0.257, 1.05), part="water pail"),
    shot("B3-steam", (2, "it"), "car", look((0.34, -2.15, 0.243), -40, -2, 0.225, 1.05), part="tailpipe", out="zoom"),
    shot("C1-under", (3,), "car", look((0.0, CY, 0.068), -20, 2.0, 0.655, 1.9), part="muffler", close=False),
    shot("C2-muffler", (3, "that's"), "car", look((0.0, CY, 0.215), 14, -1.5, 0.60, 1.5), "MUFFLER", "muffler"),
    shot("C3-trip", (3, "on"), "car", look((0.135, -1.89, 0.058), 31, 6, 0.516, 2.72)),
    shot("C4-cool", (3, "never"), "bench", look((0.02, -0.080, BZ + 0.039), 10, 26, 0.097, 0.62), part="dial", out="zoom"),
    shot("D1-vapour", (4,), "bench", look((-0.015, 0.0, BZ), -23, 16, 0.446, 1.7)),
    shot("D2-beads", (4, "beads"), "bench", look((0.143, 0.08, BZ - 0.002), -12, 6, 0.125, 0.62), part="drops"),
    shot("D3-trickle", (4, "they"), "bench", look((-0.143, 0.08, BZ - 0.006), 12, 9, 0.130, 0.65), part="running drops"),
    shot("D4-pool", (4, "pool"), "bench", look((0.0, 0.022, BZ - 0.043), 10, 51, 0.139, 1.1), part="puddle", out="whip"),
    shot("E1-dirty", (5,), "bench", look((0.0, 0.022, BZ - 0.042), -16, 54, 0.143, 1.05), part="puddle"),
    shot("E2-strip", (5, "gases"), "bench", look((0.030, 0.018, BZ - 0.038), 16, 13, 0.042, 0.42), "ACID", part="pH strip"),
    shot("E3-steel", (5, "it", 2), "bench", look((0.0, 0.022, BZ - 0.042), -22, 47, 0.143, 0.90), part="puddle", out="zoom"),
    shot("F1-night", (6,), "car", look((0.0, -1.80, 0.053), -22, 5, 0.532, 3.6), part="muffler", close=False),
    shot("F2-stays", (6, "and"), "bench", look((0.0, 0.022, BZ - 0.042), 4, 49, 0.137, 1.1), part="puddle"),
    shot("F3-nights", (6, "night"), "bench", look((0.139, 0.055, BZ - 0.032), 10, 27, 0.119, 0.82)),
    shot("F4-through", (6, "rusts"), "bench", look((*G.BREACH, LOW - 0.004), 178, -57, 0.055, 0.38), part="rust hole", out="whip"),
    shot("G1-add", (7,), "bench", look((0.0, 0.0, LOW - 0.030), -14, 5, 0.130, 0.62), part="drill"),
    shot("G2-lowest", (7, "right"), "bench", look((0.0, 0.0015, LOW + 0.001), 12, -50, 0.077, 0.30), part="weep hole", push=3.05,
         circle=(("w", 7, "lowest", 1, -0.02), "hole")),
    shot("G3-drip", (7, "now"), "bench", look((0.0, 0.0, LOW - 0.003), -10, -38, 0.0235, 0.20), part="weep hole"),
    shot("G4-drops", (7, "drop", 1, -0.12), "bench", look((0.0, 0.0, 0.094), 14, 22, 0.158, 0.85), part="wet patch", out="zoom"),
    shot(REVEAL, (8, "that's", 1, -0.26), "car", look((CX, CY, sim.HUNG), -16, -48, 0.060, 0.185),
         "WEEP HOLE", "weep hole", push=1.85),
    shot("H2-eighth", (8, "about"), "flip", look((0.001, 0.006, sim.FLIP_Z + G.B + 0.002), -18, 42, 0.036, 0.30), part="pencil"),
    shot("H3-pipe", (8, "tailpipe", 1, -0.12), "car", look((0.342, -2.085, 0.222), -10, 4, 0.104, 0.61), part="tailpipe mouth", out="whip", push=0.46),
    shot("I1-drips", (9,), "car", look((0.0, CY, 0.073), 17, 12, 0.117, 0.55), part="wet patch"),
    shot("I2-seal", (9, "seal", 1, -0.14), "car", look((CX + 0.004, CY, sim.HUNG), -13, -51, 0.0595, 0.182), part="putty", push=0.137),
    shot("I3-loop", (9, "and"), "car", OPEN, part="old muffler", push=0.0, close=False),
]
CARDS = [(s["card"], s["card_at"], nxt["cue"]) for s, nxt in zip(SHOTS, SHOTS[1:]) if s["card"]]
CAPTION_LOW = tuple(s["label"] for s in SHOTS)


# ---------------------------------------------------------------- one frame

REST = dict(can="new", car_y=0.0, wheel_m=0.0, tau=0.0, drip_t=None, wet=0.0, putty=0.0, steam=False, shell=0, depth=0.0, dirt=0.0, rust=0.12,
            grow=0.0, run=0.0, ph=None, drill=None, turn=0.0, leak_t=None, needle=0.10, gas_z=0.0, water_z=0.0, sun=1.0)
POOL = 0.0095


def _set_state(label, t, t0, t1) -> dict:
    """What has happened by film second t in this shot (see muffler_sim.pose for what each number moves)."""
    age, u = t - t0, (t - t0) / (t1 - t0)
    s = {}
    if label in ("A1-fall", "A2-inside"):
        s.update(can="old", tau=t, wet=0.085 * _ease(t / 2.4), rust=0.9)
    elif label == "I3-loop":
        s.update(can="old", tau=t - film_seconds(), wet=0.0, rust=0.9)
    elif label in ("B1-burn", "B2-water"):
        a, e = at((2,)) + 0.35, word_at(2, "water") + 0.06
        b = min(1.0, max(0.0, (t - a) / (e - a)))
        s.update(burn=b, gas_z=G.pail_level(max(1e-6, G.GALLON_M3 * (1 - b))), water_z=G.pail_level(max(1e-6, G.WATER_M3 * b)))
    elif label == "B3-steam":
        s.update(steam=True)
    elif label == "C3-trip":
        stop = word_at(3, "trip") + 0.12  # (it brakes evenly to rest here)
        left = max(0.0, stop - t)
        s.update(car_y=-0.55 * left**2, steam=True)
    elif label == "C4-cool":
        stop = word_at(3, "fully") + 0.05
        s.update(needle=0.10 + 0.22 * (1 - (max(0.0, stop - t) / max(0.1, stop - t0)) ** 2))
    elif label == "D1-vapour":
        s.update(can="cut", steam=True, grow=0.45 * _ease(u))
    elif label == "D2-beads":
        s.update(can="cut", grow=0.40 + 0.60 * min(1.0, max(0.0, (t - t0) / max(0.1, word_at(4, "drops") + 0.06 - t0))))
    elif label == "D3-trickle":
        a = word_at(4, "trickle")
        s.update(can="cut", grow=1.0, run=max(0.0, (t - a) * 0.42), depth=0.0015 + 0.0015 * u)
    elif label == "D4-pool":
        s.update(can="cut", grow=1.0, run=0.45 + 0.25 * age,
                 depth=0.003 + (POOL - 0.003) * _ease(age * FPS / 20))
    elif label == "E1-dirty":
        e = word_at(5, "clean") + 0.10
        s.update(can="cut", grow=0.75, run=1.2, depth=POOL, dirt=0.75 * min(1.0, max(0.0, (t - t0) / (e - t0))) ** 1.4)
    elif label == "E2-strip":
        s.update(can="cut", grow=0.75, run=1.2, depth=POOL, dirt=0.45, ph=_ease((t - word_at(5, "acidic") - 0.02) / 0.30))
    elif label == "E3-steel":
        s.update(can="cut", grow=0.6, run=1.2, depth=POOL, dirt=0.85, rust=0.22 + 0.16 * u)
    elif label == "F1-night":
        s.update(sun=1.0 - 0.93 * _ease((t - word_at(6, "overnight") + 0.30) / 0.72))
    elif label == "F2-stays":
        s.update(can="cut", grow=0.5, run=1.2, depth=POOL, dirt=0.88, rust=0.38, sun=0.075 + 0.025 * u)
    elif label == "F3-nights":
        n = NIGHT_TURNS * u
        s.update(can="cut", grow=0.4, run=1.2, depth=POOL - 0.001 * u, dirt=0.92, rust=0.38 + 0.48 * u, sun=0.22 + 0.55 * 0.5 * (1 - math.cos(2 * math.pi * n)))
    elif label == "F4-through":
        a = word_at(6, "through") - 0.06
        k = 0 if t < a else min(len(sim.EATEN), 1 + int((t - a) * FPS))
        # Exterior after repeated wet cycles. Show the remaining beads at the lip, not
        # the flat cross section of the standing pool from the earlier demonstration.
        s.update(can="cut", shell=k, rust=0.955, dirt=0.95,
                 leak_t=t - a - len(sim.EATEN) / FPS if t >= a else None)
    elif label == "G1-add":
        hit = word_at(7, "hole") + 0.04  # the bit breaks through
        z = -0.016 + 0.0172 * min(1.0, max(0.0, (t - t0) / (hit - t0))) + 0.011 * _ease((t - hit) / 0.35)
        s.update(can="cut", shell="drilled" if t >= hit else 0, drill=z, turn=2 * math.pi * 3.1 * t)
    elif label == "G2-lowest":
        s.update(can="cut", shell="drilled")
    elif label in ("G3-drip", "G4-drops"):
        first = word_at(7, "drips") + 0.04  # the first drop lets go on its word
        d = max(0.0, t - first)
        s.update(can="cut", shell="drilled", depth=POOL - 0.0011 * d**1.2 if label == "G3-drip" else max(0.002, POOL - 0.0032 * d), dirt=0.30,
                 grow=0.5, run=1.2, drip_t=t - first, wet=wet_radius(d) if label == "G4-drops" else 0.0)
    elif label == "I1-drips":
        first = word_at(9, "drips") + 0.04
        s.update(drip_t=t - first, wet=0.034 + 0.006 * u)
    elif label == "I2-seal":
        # The smear reaches the bore on "shut". The blade peels away after the paste sticks.
        start, end = word_at(9, "seal") - 0.04, word_at(9, "shut")
        s.update(putty=_ease((t - start) / (end - start)), lift=_ease((t - end) / 0.30))
    return s


NIGHT_TURNS = 1


def wet_radius(elapsed):
    """One spreading splash per impact. Each new drop adds area to the existing footprint."""
    since = elapsed - sim.fall_seconds(LOW)
    if since < 0:
        return 0.0
    hits, age = divmod(since, sim.DRIP_S)
    return 0.037 * math.sqrt(hits + _ease(age / 0.19))


def frame_state(f, segs=None):
    segs = segs or segments()
    t = f / FPS
    seg = next(s for s in reversed(segs) if s["t0"] <= t + 1e-9)
    sh, label = seg["shot"], seg["label"]
    t0, t1 = seg["t0"], seg["t1"]
    u = (t - t0) / (t1 - t0)
    st = dict(REST)
    st.update(_set_state(label, t, t0, t1))
    cam = dict(sh["cam"])
    push = sh["push"] * u
    if label == "I3-loop":  # the opening's push, run backwards to meet it at frame 0
        push = SHOTS[0]["push"] * (t - film_seconds()) / (segs[0]["t1"] - segs[0]["t0"])
    if label == "G2-lowest":
        push = sh["push"] * _ease(u / 0.68)
    if label == "I2-seal":
        push = sh["push"] * _ease(u / 0.53)
    if label == REVEAL:
        push = sh["push"] * _ease(u / 0.59)  # start in context and hold a macro of the lip
    cam["lens"] = round(cam["lens"] * (1 + push), 5)
    st.update(frame=f, segment=label, t=t, film_t=t, u=u, set=sh["stage"], cam=cam, part=sh["part"], subject=(_subject(label, sh),),
              card=None, card_age=0.0, fx=_fx(segs, seg["index"], f))
    if sh["card"] and t >= at(sh["card_at"]) - 1e-9:
        st.update(card=sh["card"], card_age=t - at(sh["card_at"]))
    st["events"] = events(st, label, t)
    return st


def _subject(label, sh):
    return sh["part"]["name"] if sh["part"] else {"car": "muffler", "bench": "cut muffler", "pails": "pails", "flip": "muffler"}[sh["stage"]]


def events(st, label, t) -> dict:
    """Plain facts that flip when the thing said happens (say_show's events read them off the pose's own numbers)."""
    # "pool" marks a continuous layer beyond the 3 mm trickle. It keeps filling for the rest of the rise.
    return dict(water_full=st.get("burn", 0.0) >= 1.0, moving=st["car_y"] < -1e-4 and label == "C3-trip", needle=round(st["needle"], 3) >= 0.32,
                beaded=st["grow"] >= 0.999, running=st["run"] > 0, pooling=st["depth"] >= 0.004, pooled=st["depth"] >= 0.97 * POOL, dirty=st["dirt"] >= 0.74,
                acid=(st["ph"] or 0.0) >= 0.5, night=st["sun"] <= 0.5 if label in ("F1-night", "F3-nights") else None,
                through=st["shell"] in range(1, len(sim.EATEN) + 1), drilled=st["shell"] == "drilled", drips=0 if st["drip_t"] is None else int(math.floor(st["drip_t"] / sim.DRIP_S)) + 1,
                sealed=st["putty"] >= 0.999)


# ---------------------------------------------------------------- gates

PARTS = ["muffler", "weep hole"]
PAYOFF = ["weep hole"]


def pace(segs=None):
    from benchmarks.hook_gate import length_rule, opening_rule, script_rule

    segs = segs or segments()
    lines = [b["narration_en"] for b in _audio()["beats"]]
    seconds, starts = total_seconds(), line_starts()
    script = script_rule(lines, PAYOFF, PARTS, starts, seconds)
    problems = opening_rule(segs, starts[1]) + length_rule(seconds) + script["problems"]
    if not 45 <= seconds <= 55:
        problems.append(f"{seconds:.1f} s, outside the brief's 45-55 s")
    cuts = 60 * len(segs) / seconds
    n = sum(len(line.split()) for line in lines)
    wpm = 60 * n / seconds
    if not 150 <= wpm <= 215 or cuts < 18:
        problems.append(f"pace: {wpm:.0f} words and {cuts:.0f} cuts a minute")
    problems += [f"{s['label']} lasts {s['t1'] - s['t0']:.2f} s" for s in segs if not 0.9 <= s["t1"] - s["t0"] <= 3.6]
    close = sum(s["t1"] - s["t0"] for s in segs if s["shot"]["close"]) / seconds
    if close < 0.35:
        problems.append(f"part close-ups fill {close:.0%} of the film (at least 35 %)")
    return dict(status="FAIL" if problems else "PASS", problems=problems, script=script, cuts_per_min=round(cuts, 1), words=n, wpm=round(wpm, 1),
                seconds=seconds, closeup_share=round(close, 3), words_from="the plan's estimate" if estimated() else "the recording")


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
    for label, what, ok in [
        ("A1-fall", "the rotted can on the road from frame 0", lambda a: a[0]["can"] == "old" and a[0]["tau"] == 0 and a[-1]["tau"] > sim.SETTLED),
        ("B2-water", "the water rising to a full gallon", lambda a: a[0]["water_z"] < a[-1]["water_z"] and a[-1]["events"]["water_full"]),
        ("C3-trip", "the car rolling to a stop", lambda a: a[0]["car_y"] < -0.1 and a[-1]["car_y"] == 0),
        ("C4-cool", "the needle stopping low", lambda a: a[0]["needle"] < a[-1]["needle"] < 0.35),
        ("D2-beads", "the drops growing", lambda a: a[0]["grow"] < a[-1]["grow"]),
        ("D3-trickle", "the drops running down", lambda a: a[0]["run"] == 0 < a[-1]["run"]),
        ("D4-pool", "the puddle filling", lambda a: a[0]["depth"] < a[-1]["depth"] and a[-1]["events"]["pooled"]),
        ("E1-dirty", "the puddle fouling", lambda a: a[0]["dirt"] < 0.1 < 0.7 < a[-1]["dirt"]),
        ("E2-strip", "the strip changing", lambda a: a[0]["ph"] == 0 and a[-1]["ph"] > 0.95),
        ("F1-night", "the light going", lambda a: a[0]["sun"] > 0.9 and a[-1]["sun"] < 0.2),
        ("F3-nights", "the rust spreading over the nights", lambda a: a[0]["rust"] + 0.2 < a[-1]["rust"]),
        ("F4-through", "the wall opening", lambda a: a[0]["shell"] == 0 and a[-1]["shell"] == len(sim.EATEN)),
        ("G1-add", "the bit breaking through", lambda a: a[0]["shell"] == 0 and a[-1]["shell"] == "drilled" and a[-1]["drill"] > 0),
        ("G3-drip", "the first drop letting go", lambda a: (a[0]["drip_t"] or 0) < 0 < (a[-1]["drip_t"] or 0)),
        ("G4-drops", "the water going down", lambda a: a[0]["depth"] > a[-1]["depth"]),
        (REVEAL, "the can with its hole under the car", lambda a: all(r["can"] == "new" and r["set"] == "car" for r in a)),
        ("I2-seal", "the hole sealed", lambda a: a[0]["putty"] < 0.5 and a[-1]["putty"] > 0.99),
        ("I3-loop", "the can coming down", lambda a: a[0]["tau"] < a[-1]["tau"] < 0),
    ]:
        if not by.get(label) or not ok(by[label]):
            problems.append(f"{label} does not show {what}")
    return dict(status="FAIL" if problems else "PASS", problems=problems)


def drift_time(frame, segment):
    return (frame - frame_count() if segment == "I3-loop" else frame) / FPS


def drift_pixels(st):
    """Project static rear-body and road landmarks through the same local translation and XYZ drift as RL.organic."""
    import numpy as np
    from benchmarks.realism import params as rp

    c = st["cam"]
    eye = np.asarray(c["loc"])
    z = eye - c["target"]
    z /= np.linalg.norm(z)
    x = np.cross((0, 0, 1), z)
    x /= np.linalg.norm(x)
    basis = np.stack([x, np.cross(z, x), z], axis=1)
    R = rp.QUALITY
    k = rp.organic_offset(drift_time(st["frame"], st["segment"]), 0, R.organic_deg, R.organic_pos, R.organic_hz)
    rot = G.rot("z", math.radians(k["roll"])) @ G.rot("y", math.radians(k["yaw"])) @ G.rot("x", math.radians(k["pitch"]))
    dist = np.linalg.norm(sim.fall(st["tau"])[:3, 3] - eye)
    points = np.array([(u, v, h) for u in (-0.18, 0, 0.18) for v, h in ((-2.03, 0.39), (-2.3, 0))])
    local = ((points - eye) @ basis - dist * np.array([k["dx"], k["dy"], k["dz"]])) @ rot
    return (540 * c["lens"] / 36) * local[:, :2] / -local[:, 2:]


def loop_seam():
    """The last frame is one frame before frame 0: same camera, the can one step of its fall above its first touch."""
    import numpy as np

    a, b, c = frame_state(frame_count() - 1), frame_state(0), frame_state(1)
    problems = []
    if a["cam"]["loc"] != b["cam"]["loc"] or abs(a["cam"]["lens"] / b["cam"]["lens"] - 1) > 0.004:
        problems.append("the camera jumps")
    if abs(a["tau"] + 1 / FPS) > 1e-6 or b["tau"] != 0 or a["set"] != b["set"] or a["card"]:
        problems.append("the fall does not run on into frame 0")
    end = np.array([G.HALF, 0, -G.B, 1])
    p = [(sim.fall(s["tau"]) @ end)[:3] for s in (a, b, c)]
    step = float(np.linalg.norm(p[1] - p[0]))
    if not 0.002 < step < 0.035:
        problems.append(f"the can moves {step * 1000:.0f} mm over the seam")
    shift = float(np.linalg.norm(drift_pixels(a) - drift_pixels(b), axis=1).max())
    if shift >= 1:
        problems.append(f"background drift at the 540 px seam is {shift:.2f} px")
    if np.linalg.norm(p[2] - p[1]) >= 0.035:
        problems.append("the striking end jumps after impact")
    return dict(status="FAIL" if problems else "PASS", problems=problems, seam_step_mm=round(step * 1000, 1),
                drift_px=round(shift, 3))


def opening_rows(frames=None) -> list[dict]:
    """The opening frames' records for hook_gate.opening_hook, from the predicted picture (the assembly uses the rendered ones)."""
    from .muffler_say_show import box01

    return [{"frame": f, "segment": st["segment"], "parts": [{"subject_box": box01(st, "old muffler")}]}
            for f in frames or range(FPS) for st in [frame_state(f)]]


def opening_hook():
    from benchmarks import hook_gate

    return hook_gate.opening_hook(opening_rows(range(int(segments()[0]["t1"] * FPS) + 2)), segments(), line_starts()[1], FPS)


def part_closeup():
    from benchmarks import hook_gate

    from .muffler_say_show import box01

    shots = []
    for i, s in enumerate(segments()):
        if s["shot"]["part"]:
            fs = range(math.ceil(s["t0"] * FPS - 1e-9), math.ceil(s["t1"] * FPS - 1e-9))
            shots.append({"label": s["label"], "part": s["shot"]["part"]["name"],
                          "boxes": [box01(frame_state(f), s["shot"]["part"]["name"]) for f in fs if f < frame_count()]})
    return hook_gate.part_closeup(shots)


def first_second():
    from benchmarks import hook_gate

    return hook_gate.first_second(cards(), first_word_s())


def still_frames():
    """(frame, label): frame 1's picture, each moment something touches or lets go, one look at every other shot, the last frame."""
    out = []
    for s in segments():
        a, e = s["t0"], s["t1"]
        t = {"A1-fall": 0.0, "B1-burn": word_at(2, "gas") + 0.12, "C1-under": word_at(3, "can"),
             "D3-trickle": word_at(4, "trickle") + 0.42, "F2-stays": word_at(6, "stays") + 0.12,
             "B2-water": word_at(2, "water") + 0.15, "C3-trip": word_at(3, "trip") + 0.20, "C4-cool": word_at(3, "fully") + 0.10,
             "E2-strip": word_at(5, "acidic") + 0.36, "F4-through": word_at(6, "through") + 0.45, "G1-add": word_at(7, "hole") + 0.22,
             "G3-drip": word_at(7, "drips") + 0.16, "I2-seal": word_at(9, "shut") + 0.02,
             "I3-loop": (frame_count() - 1) / FPS}.get(s["label"], a + 0.68 * (e - a))
        t = min(t, e - 1.5 / FPS) if s["label"] != "I3-loop" else t
        out.append((max(math.ceil(a * FPS - 1e-9), int(t * FPS)), s["label"]))
    return out


def validate():
    return {fn.__name__: fn() for fn in (sim.muffler_physics, pace, opening_hook, first_second, part_closeup, scene_alignment, visible_action, loop_seam)}


if __name__ == "__main__":
    from . import muffler_say_show

    checks = validate()
    said = muffler_say_show.predict()
    checks["say_show (level A: predicted, visibility not measured)"] = {"status": said["status"], "problems": said["problems"], "claims": len(muffler_say_show.CLAIMS)}
    print(json.dumps(checks, indent=2))
    raise SystemExit(any(r["status"] != "PASS" for r in checks.values()))
