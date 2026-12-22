"""EP.73. Cuts keyed to the narration's words: Andrew's measured ones once the capture is in the repo, the plan's estimate until then."""

from __future__ import annotations

import functools
import json
import math
from pathlib import Path

import numpy as np

from . import cv_boot_geom as G
from . import cv_boot_sim as sim

FPS = 24
AUDIO_DIR = Path(__file__).resolve().parents[2] / "examples/episodes/ep73-audio"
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
    from benchmarks.cv_boot.build_audio import onset_words, tighten_words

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
    """A camera dist metres from aim, az degrees round from straight behind the car (+ toward the engine side), el degrees up, its
    picture width metres across at the aim."""
    a, e = math.radians(az), math.radians(el)
    loc = (aim[0] + dist * math.cos(e) * math.sin(a), aim[1] - dist * math.cos(e) * math.cos(a), aim[2] + dist * math.sin(e))
    return dict(loc=tuple(round(v, 5) for v in loc), target=tuple(round(float(v), 5) for v in aim), lens=round(36 * dist / width, 4), fstop=0.0, roll=0.0)


def facing(cam, steer, turn_deg=0.0):
    """The wheel side's turn that points the tear at this camera, turn_deg further round."""
    v = sim.rz(-0.7 * steer) @ np.subtract(cam["loc"], cam["target"])
    return math.atan2(v[2], v[1]) + math.radians(turn_deg)


JC, JB = G.AXLE_Z, G.BENCH_Z
CAR_LOOK = look((-0.16, 0.90, 0.66), -128, 9, 2.55, 7.0)  # the front three-quarter: nose, lamp, wing, mirror and front wheel
OPEN = look((0.040, -0.012, JC - 0.014), 32, 6, 0.300, 0.95)
P = dict  # (a part: its name in the records, the group it is measured on)


def shot(label, cue, stage, cam, card="", part=None, out=None, circle=None, push=0.05, close=None, card_at=None, subject=None):
    return dict(label=label, cue=cue, lines=[1 if cue == 0.0 else cue[0]], stage=stage, cam=cam, card=card, card_at=card_at or cue, subject=subject,
                part=dict(name=part, groups=[part]) if part else None, out=out, circle=circle, push=push, close=bool(part) if close is None else close)


SHOTS = [
    shot("A1-fling", 0.0, "corner", OPEN, "CLICK CLICK", "torn boot", push=0.04, close=False),
    shot("A2-torn", (1, "something"), "corner", look((0.052, -0.026, JC - 0.004), 14, 12, 0.152, 0.62), part="torn boot", out="whip"),
    shot("B1-car", (2,), "car", look((-0.16, 0.70, 0.66), -128, 9, 2.95, 7.0), subject="car"),
    shot("B2-drive", (2, "spins", 1, -0.16), "corner", look((0.150, 0.0, JC), 45, 9, 0.240, 0.90), part="half shaft", close=False),
    shot("B3-shaft", (2, "that's"), "corner", look((0.190, 0.0, JC), 40, 16, 0.205, 0.80), "HALF SHAFT", "half shaft", out="zoom"),
    shot("C1-steer", (3,), "corner", look((-0.010, 0.0, JC - 0.020), 24, 14, 0.560, 1.35), subject="wheel"),
    shot("C2-bend", (3, "shaft"), "corner", look((0.052, -0.006, JC), 12, 24, 0.190, 0.74), part="boot", out="whip"),
    shot("C3-simple", (3, "and"), "ujoint", look((0.004, -0.004, JB), 10, 30, 0.126, 0.66), part="universal joint", out="zoom"),
    shot("D1-balls", (4,), "bench", look((0.002, 0.0, JB - 0.010), -26, 14, 0.106, 0.56), part="core", push=0.16),
    shot("D3-grooves", (4, "riding"), "bench", look((-0.004, -0.010, JB + 0.006), 14, 30, 0.104, 0.55), part="grooves", push=0.08),
    shot("D4-same", (4, "they"), "bench", look((0.096, -0.004, JB), 32, 22, 0.278, 1.02), part="half shaft", close=False, out="zoom"),
    shot("E1-grease", (5,), "bench", look((-0.003, -0.012, JB + 0.006), 10, 28, 0.092, 0.50), part="grease"),
    shot("E2-sleeve", (5, "so"), "bench", look((0.090, 0.0, JB), 28, 17, 0.262, 0.95), part="boot"),
    shot("E3-clamp", (5, "clamped", 1, -0.10), "bench", look((0.020, -0.010, JB + 0.010), 20, 24, 0.118, 0.55), part="clamp", out="whip"),
    shot("F1-flex", (6,), "corner", look((0.056, -0.004, JC), 6, 22, 0.172, 0.72), part="boot"),
    shot("F2-crack", (6, "with"), "corner", look((0.043, -0.030, JC + 0.004), 6, 14, 0.088, 0.50), part="tear", push=0.12, out="zoom",
         circle=(("w", 6, "between", 1, -0.02), "tear")),
    shot("G1-throw", (7,), "corner", look((0.050, -0.020, JC - 0.012), 40, 4, 0.250, 0.86), part="torn boot"),
    shot("G2-grit", (7, "water"), "corner", look((0.042, -0.028, JC - 0.002), -4, 15, 0.096, 0.52), part="tear"),
    shot("G3-wear", (7, "grooves", 1, -0.24), "bench", look((-0.002, 0.012, JB - 0.012), 26, 30, 0.084, 0.44), part="grooves", push=0.10, out="whip"),
    shot(REVEAL, (8, "that's", 1, -0.20), "bench", look((0.040, -0.004, JB), 22, 24, 0.212, 0.84), "CV JOINT", "CV joint", push=0.06),
    shot("H2-click", (8, "clicking", 1, -0.42), "bench", look((-0.003, -0.014, JB - 0.002), 8, 24, 0.082, 0.48), part="core", push=0.06),
    shot("H3-boot", (8, "torn", 1, -0.34), "corner", look((0.054, -0.022, JC - 0.002), 24, 10, 0.160, 0.66), part="torn boot", out="zoom"),
    shot("I1-fail", (9,), "bench", look((-0.002, -0.022, JB - 0.050), 12, 17, 0.150, 0.72), subject="loose balls"),
    shot("I2-dead", (9, "with"), "corner", look((0.090, -0.010, JC), 38, 11, 0.258, 0.92), part="half shaft", close=False),
    shot("I3-nowhere", (9, "leaves"), "car", CAR_LOOK, subject="car"),
    shot("I4-loop", (9, "and", 2), "corner", OPEN, part="torn boot", push=0.0, close=False),
]
CARDS = [(s["card"], s["card_at"], nxt["cue"]) for s, nxt in zip(SHOTS, SHOTS[1:]) if s["card"]]
CAPTION_LOW = tuple(s["label"] for s in SHOTS)


# ---------------------------------------------------------------- one frame

PHASE = facing(OPEN, -sim.STEER, 22)  # the tear comes up through the picture from frame 0
REST = dict(steer=0.0, phase=PHASE, roll=0.0, worn_play=0.0, stopped=None, boot=None, tear=0.0, clamps=True, shaft=True, slide=0.0, grit=0.0, pack=0.0, fling=0.0, splash=None,
            splash_s=1.0, bell=None, core=None, wear=0.0, fallen=None, car_y=0.0, wet=0.0)
TORN = dict(boot="torn", tear=1.0, grit=1.0, fling=1.0, worn_play=1.0, steer=-sim.STEER)
SLIDE_M = 0.072


def _set_state(label, t, t0, t1) -> dict:
    """What has happened by film second t in this shot (see cv_boot_sim.pose for what each number moves)."""
    u = (t - t0) / (t1 - t0)
    s = {"roll": sim.SPIN * t}
    cam = next(q["cam"] for q in SHOTS if q["label"] == label)

    def creep(degrees, from_deg):
        """The tear held in front of the lens while the wheel creeps round."""
        return dict(phase=facing(cam, -sim.STEER, from_deg), roll=math.radians(degrees) * u)
    if label == "A1-fling":
        s.update(TORN)
    elif label == "A2-torn":
        s.update(TORN, **creep(52, 30))
    elif label == "I4-loop":
        s.update(TORN, roll=sim.SPIN * (t - film_seconds()))
    elif label == "B1-car":
        s.update(car_y=1.5 * (t - t1))
    elif label in ("B2-drive", "B3-shaft"):
        s.update(boot="whole")
    elif label == "C1-steer":
        a, e = word_at(3, "steer") - 0.42, word_at(3, "steer") + 0.10
        s.update(boot="whole", steer=-sim.STEER * _ease((t - a) / (e - a)))
    elif label == "C2-bend":
        s.update(boot="whole", steer=-sim.STEER)
    elif label == "C3-simple":
        s.update(steer=-sim.U_ANGLE)
    elif label in ("D1-balls",):
        s.update(core="whole", steer=-sim.STEER)
    elif label in ("D3-grooves", "D4-same"):  # (the whole shaft is shot at a gentler angle: both turning ends face the lens)
        s.update(core="whole", bell="cut", steer=-sim.STEER * (1.0 if label == "D3-grooves" else 0.4))
    elif label == "E1-grease":
        a, e = word_at(5, "grease") - 0.34, word_at(5, "grease") + 0.26
        s.update(core="whole", bell="cut", steer=-0.5 * sim.STEER, pack=0.02 + 0.98 * _ease((t - a) / (e - a)))
    elif label == "E2-sleeve":
        a, e = word_at(5, "rubber"), word_at(5, "seals") + 0.10
        s.update(core="whole", bell="full", boot="whole", clamps=False, slide=SLIDE_M * (1 - _ease((t - a) / (e - a))))
    elif label == "E3-clamp":
        s.update(bell="full", core="whole", boot="whole", phase=facing(cam, 0.0, 38), roll=0.3 * sim.SPIN * (t - t0))  # (its crimped ear comes round)
    elif label == "F1-flex":
        a, e = word_at(6, "corner") - 0.10, word_at(6, "flexes") + 0.12
        s.update(boot="whole", steer=-sim.STEER * _ease((t - a) / (e - a)))
    elif label == "F2-crack":
        a = word_at(6, "cracks") - 0.02
        k = _ease((t - a) / 0.62)
        # the shaft creeps here (a parked car's wheel being turned), so the crease stays in front of the lens
        s.update(boot="whole" if t < a else "torn", tear=0.05 + 0.50 * k, steer=-sim.STEER, **creep(9, 4))
    elif label == "G1-throw":
        s.update(TORN, worn_play=0.0, grit=0.0)
    elif label == "G2-grit":
        s.update(TORN, worn_play=0.0, fling=0.0, splash=t - t0, splash_s=t1 - t0, grit=min(1.0, max(0.0, 0.70 * (t - t0 - 0.10) / (word_at(7, "get") - t0 - 0.10))),
                 **creep(16, 10))
    elif label == "G3-wear":
        a, e = word_at(7, "wear") - 0.32, word_at(7, "wear") + 0.24
        s.update(bell="cut", shaft=False, steer=-sim.STEER, roll=0.0, phase=math.radians(24), wear=_ease((t - a) / (e - a)))
    elif label == REVEAL:
        s.update(core="whole", bell="cut", boot="torn", tear=1.0, grit=1.0, wear=1.0, worn_play=1.0, steer=-0.6 * sim.STEER, clamps=False, slide=SLIDE_M,
                 phase=facing(cam, 0.0, 30), roll=0.45 * sim.SPIN * (t - t0))
    elif label == "H2-click":
        hit = word_at(8, "clicking") + 0.09  # a ball lets go on the word, at a third of the film's speed
        s.update(core="whole", bell="cut", wear=1.0, worn_play=1.0, steer=-sim.STEER, roll=sim.STEP * (4 - 0.06) + 0.34 * sim.SPIN * (t - hit), pack=0.10)
    elif label == "H3-boot":
        s.update(TORN, **creep(34, 24))
    elif label == "I1-fail":
        hit = word_at(9, "fail") + 0.02
        still = sim.SPIN * 0.45 * min(t, hit) - sim.SPIN * 0.45 * hit
        s.update(core="broken", bell="cut", wear=1.0, worn_play=0.0, steer=-sim.STEER, roll=still, phase=math.radians(-6), fallen=t - hit)
    elif label == "I2-dead":
        s.update(boot="split", tear=1.0, steer=-0.35 * sim.STEER, stopped=0.0)
    return s


def frame_state(f, segs=None):
    segs = segs or segments()
    t = f / FPS
    seg = next(s for s in reversed(segs) if s["t0"] <= t + 1e-9)
    sh, label = seg["shot"], seg["label"]
    t0, t1 = seg["t0"], seg["t1"]
    u = (t - t0) / (t1 - t0)
    st = dict(REST)
    st.update(_set_state(label, t, t0, t1))
    st["wet"] = st["grit"] * (label in ("G2-grit", "A1-fling", "A2-torn", "H3-boot", "I4-loop"))
    cam = dict(sh["cam"])
    push = sh["push"] * u
    if label == "I4-loop":  # the opening's push, run backwards to meet it at frame 0
        push = SHOTS[0]["push"] * (t - film_seconds()) / (segs[0]["t1"] - segs[0]["t0"])
    cam["lens"] = round(cam["lens"] * (1 + push), 5)
    st.update(frame=f, segment=label, t=t, film_t=t, u=u, set=sh["stage"], cam=cam, part=sh["part"], subject=(sh["subject"] or sh["part"]["name"],),
              card=None, card_age=0.0, fx=_fx(segs, seg["index"], f))
    if sh["card"] and t >= at(sh["card_at"]) - 1e-9:
        st.update(card=sh["card"], card_age=t - at(sh["card_at"]))
    st["events"] = events(st)
    return st


def events(st) -> dict:
    """Plain facts that flip when the thing said happens (say_show's events read them off the pose's own numbers)."""
    return dict(steered=abs(st["steer"]) >= 0.80 * sim.STEER, packed=st["pack"] >= 0.60, sealed=st["boot"] == "whole" and st["slide"] < 1e-4, cracked=st["boot"] == "torn",
                gritty=st["grit"] >= 0.70, worn=st["wear"] >= 0.60, clicks=sim.clicks(st["roll"]) if st["worn_play"] else None,
                failed=st["fallen"] is not None and st["fallen"] > 0.0)


# ---------------------------------------------------------------- gates

PARTS = ["half shaft", "CV joint"]
PAYOFF = ["CV joint", "torn boot"]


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
        ("A1-fling", "the torn boot turning and throwing grease from frame 0", lambda a: a[0]["boot"] == "torn" and a[0]["fling"] == 1 and a[0]["roll"] == 0 < a[-1]["roll"]),
        ("B1-car", "the car rolling", lambda a: a[0]["car_y"] < a[-1]["car_y"] <= 0),
        ("B2-drive", "the shaft turning", lambda a: a[-1]["roll"] > a[0]["roll"] + 0.5),
        ("C1-steer", "the wheel steering", lambda a: abs(a[0]["steer"]) < 0.05 and a[-1]["events"]["steered"]),
        ("C3-simple", "the simple joint at a steep angle", lambda a: all(abs(r["steer"]) > 0.6 for r in a)),
        ("D1-balls", "six balls in their cage without the bell", lambda a: all(r["core"] == "whole" and not r["bell"] for r in a)),
        ("D3-grooves", "the balls in the bell's grooves", lambda a: all(r["bell"] == "cut" and r["core"] for r in a)),
        ("E1-grease", "the grease rising round the balls", lambda a: a[0]["pack"] < 0.1 and a[-1]["pack"] > 0.95),
        ("E2-sleeve", "the boot sliding home", lambda a: a[0]["slide"] > 0.05 and a[-1]["events"]["sealed"]),
        ("F1-flex", "the boot bending", lambda a: abs(a[0]["steer"]) < 0.05 and a[-1]["events"]["steered"]),
        ("F2-crack", "the crease opening", lambda a: a[0]["boot"] == "whole" and a[-1]["boot"] == "torn" and a[-1]["tear"] > 0.4),
        ("G1-throw", "the grease thrown", lambda a: all(r["fling"] == 1 for r in a) and a[-1]["roll"] > a[0]["roll"]),
        ("G2-grit", "water and sand arriving", lambda a: a[0]["grit"] < 0.1 and a[-1]["grit"] > 0.95 and a[-1]["splash"] > 0),
        ("G3-wear", "the grooves wearing", lambda a: a[0]["wear"] < 0.3 and a[-1]["wear"] > 0.9),
        (REVEAL, "the whole joint with its torn boot", lambda a: all(r["bell"] == "cut" and r["core"] == "whole" and r["boot"] == "torn" for r in a)),
        ("H2-click", "a ball letting go", lambda a: a[-1]["events"]["clicks"] > a[0]["events"]["clicks"]),
        ("I1-fail", "the balls falling out", lambda a: a[0]["fallen"] < 0 < a[-1]["fallen"]),
        ("I2-dead", "the shaft turning and the wheel dead", lambda a: a[-1]["roll"] > a[0]["roll"] and all(r["stopped"] == 0 for r in a)),
        ("I3-nowhere", "the car standing still", lambda a: all(r["car_y"] == 0 for r in a)),
        ("I4-loop", "the opening's turn coming round", lambda a: a[0]["roll"] < a[-1]["roll"] < 0 and a[-1]["boot"] == "torn"),
    ]:
        if not by.get(label) or not ok(by[label]):
            problems.append(f"{label} does not show {what}")
    return dict(status="FAIL" if problems else "PASS", problems=problems)


def drift_time(frame, segment):
    return (frame - frame_count() if segment == "I4-loop" else frame) / FPS


def drift_pixels(st):
    """Project static liner and road landmarks through the same local translation and XYZ drift as RL.organic."""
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
    dist = np.linalg.norm(sim.origin(st) - eye)
    points = np.array([(u, v, h) for u in (-0.05, 0.05, 0.15) for v, h in ((0.36, 0.40), (0.60, 0))])
    local = ((points - eye) @ basis - dist * np.array([k["dx"], k["dy"], k["dz"]])) @ rot
    return (540 * c["lens"] / 36) * local[:, :2] / -local[:, 2:]


def loop_seam():
    """The last frame is one frame before frame 0: same camera, the joint one step of its turn earlier."""

    a, b, c = frame_state(frame_count() - 1), frame_state(0), frame_state(1)
    problems = []
    if a["cam"]["loc"] != b["cam"]["loc"] or abs(a["cam"]["lens"] / b["cam"]["lens"] - 1) > 0.004:
        problems.append("the camera jumps")
    keys = ("set", "steer", "phase", "boot", "tear", "grit", "fling", "worn_play")
    if any(a[k] != b[k] for k in keys) or a["card"]:
        problems.append("the opening's scene is not the last one")
    turn = [math.degrees(sim.wheel_angle(s)) for s in (a, b, c)]
    steps = [turn[0] - turn[1], turn[1] - turn[2]]
    full = math.degrees(sim.SPIN / FPS)
    if any(abs(s - full) > 1.5 for s in steps):
        problems.append(f"the joint turns {steps[0]:.1f} and {steps[1]:.1f} degrees round the seam, not {full:.1f}")
    drops = [sim.morph(s)["Grease drops"].reshape(sim.N_DROPS, -1, 3).mean(1) for s in (a, b)]
    moved = np.sort(np.linalg.norm(drops[0] - drops[1], axis=1))[: sim.N_DROPS // 2]
    if moved.max() > 0.05:
        problems.append("the thrown grease jumps")
    shift = float(np.linalg.norm(drift_pixels(a) - drift_pixels(b), axis=1).max())
    if shift >= 1:
        problems.append(f"background drift at the 540 px seam is {shift:.2f} px")
    return dict(status="FAIL" if problems else "PASS", problems=problems, seam_step_deg=round(steps[0], 2), drift_px=round(shift, 3))


def opening_rows(frames=None) -> list[dict]:
    """The opening frames' records for hook_gate.opening_hook, from the predicted picture (the assembly uses the rendered ones)."""
    from .cv_boot_say_show import box01

    return [{"frame": f, "segment": st["segment"], "parts": [{"subject_box": box01(st, "torn boot")}]}
            for f in frames or range(FPS) for st in [frame_state(f)]]


def opening_hook():
    from benchmarks import hook_gate

    return hook_gate.opening_hook(opening_rows(range(int(segments()[0]["t1"] * FPS) + 2)), segments(), line_starts()[1], FPS)


def part_closeup():
    from benchmarks import hook_gate

    from .cv_boot_say_show import box01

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
        t = {"A1-fling": 0.0, "C1-steer": word_at(3, "steer") + 0.12, "E1-grease": word_at(5, "grease") + 0.16, "E2-sleeve": word_at(5, "seals") + 0.12,
             "F1-flex": word_at(6, "flexes") + 0.14, "F2-crack": word_at(6, "cracks") + 0.62, "G2-grit": word_at(7, "get") + 0.12, "G3-wear": word_at(7, "wear") + 0.12,
             "H2-click": word_at(8, "clicking") + 0.12, "I1-fail": word_at(9, "fail") + 0.30, "I4-loop": (frame_count() - 1) / FPS}.get(s["label"], a + 0.62 * (e - a))
        t = min(t, e - 1.5 / FPS) if s["label"] != "I4-loop" else t
        out.append((max(math.ceil(a * FPS - 1e-9), int(t * FPS)), s["label"]))
    return out


def validate():
    return {fn.__name__: fn() for fn in (sim.cv_boot_physics, pace, opening_hook, first_second, part_closeup, scene_alignment, visible_action, loop_seam)}


if __name__ == "__main__":
    from . import cv_boot_say_show

    checks = validate()
    said = cv_boot_say_show.predict()
    checks["say_show (level A: predicted, visibility not measured)"] = {"status": said["status"], "problems": said["problems"], "claims": len(cv_boot_say_show.CLAIMS)}
    print(json.dumps(checks, indent=2))
    raise SystemExit(any(r["status"] != "PASS" for r in checks.values()))
