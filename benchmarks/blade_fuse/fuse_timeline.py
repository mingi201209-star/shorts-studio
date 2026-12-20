"""EP.72. Cuts keyed to Andrew's measured words. X across the harness, Z up."""

from __future__ import annotations

import functools
import json
import math
from pathlib import Path

from . import fuse_sim as sim

FPS = 24
AUDIO_DIR = Path(__file__).resolve().parents[2] / "examples/episodes/ep72-audio"
REVEAL = "H1-reveal"
TRANS_FRAMES = 3


@functools.cache
def _audio() -> dict:
    return json.loads((AUDIO_DIR / "audio-validation.json").read_text())


@functools.cache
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
            out.append(
                {
                    "text": q,
                    "start": round(a + (e - a) * cc / n, 6),
                    "end": round(a + (e - a) * (cc + len(q) + 1) / n, 6),
                }
            )
            cc += len(q) + 1
    return tuple(out)


@functools.cache
def words(line: int) -> tuple:
    from benchmarks.blade_fuse.build_audio import onset_words, tighten_words

    s = line_starts()[line - 1]
    tw, _, _ = tighten_words(line, _capture()["beats"][line - 1]["words"])
    onsets = _audio().get("first_word_onsets")
    tw = onset_words(tw, onsets[line - 1] if onsets else None)
    return _split(tw, s, tw[0]["start"] - 0.06)


def first_word_s() -> float:
    return words(1)[0]["start"]


def _norm(t: str) -> str:
    return t.split()[0].lower().replace("’", "'").replace("‘", "'").strip(".,!?:;'\"“”")


def word_at(line: int, word: str, k: int = 1) -> float:
    hits = [w["start"] for w in words(line) if _norm(w["text"]) == word]
    if len(hits) < k:
        raise ValueError(f"line {line} has no word {word!r} #{k}")
    return hits[k - 1]


def word_end(line: int, word: str, k: int = 1) -> float:
    hits = [w["end"] for w in words(line) if _norm(w["text"]) == word]
    if len(hits) < k:
        raise ValueError(f"line {line} has no word {word!r} #{k}")
    return hits[k - 1]


def at(st) -> float:
    if isinstance(st, float):
        return st
    if isinstance(st, int):
        return max(0.0, line_starts()[st - 1] - 0.06)
    if len(st) == 1:
        return max(0.0, line_starts()[st[0] - 1] - 0.06)
    return word_at(*st) - 0.04


def frame_count() -> int:
    return round(total_seconds() * FPS)


def film_seconds() -> float:
    return frame_count() / FPS


def cards() -> list[dict]:
    return [{"text": txt, "t0": at(a), "t1": min(at(e), film_seconds())} for txt, a, e in CARDS]


@functools.cache
def segments() -> tuple:
    tt = [at(s["cue"]) for s in SHOTS] + [total_seconds()]
    return tuple(
        {
            "label": s["label"],
            "t0": tt[i],
            "t1": tt[i + 1],
            "lines": s["lines"],
            "part": s.get("part"),
            "shot": s,
            "index": i,
            "reveal": s["label"] == REVEAL,
        }
        for i, s in enumerate(SHOTS)
    )


# Camera centre (mm), horizontal field at the subject, azimuth and elevation.
# A narrow sensor on the borescope keeps the copper and insulation sharp together.
def shot(label, cue, stage, focus, width, z, yaw, pitch, *, x=0, out=None):
    return {
        "label": label,
        "cue": cue,
        "lines": [ord(label[0]) - 64],
        "stage": stage,
        "part": {"name": focus, "groups": [focus]},
        "width": width,
        "x": x,
        "z": z,
        "yaw": yaw,
        "pitch": pitch,
        "out": out,
    }


SHOTS = [
    shot("A1-arc", 1, "lamp", "lamp", 116, 20, -11, 9),
    shot("B1-light", 2, "lamp", "lamp", 88, 31, 18, 6, out="zoom"),
    shot("B2-feed", (2, "and"), "loom", "wire", 16, 0, -14, 13),
    shot("B3-bulb", (2, "wire"), "lamp", "lamp", 81, 33, -20, 5),
    shot("C1-edge", 3, "loom", "edge", 14, -2, 24, 10),
    shot("C2-sleeve", (3, "that's"), "loom", "jacket", 15, 0, -13, -14),
    shot("C3-cut", (3, "it"), "loom", "jacket", 14, -1, 9, 3),
    shot("D1-rub", 4, "loom", "jacket", 15, -1, -10, 3),
    shot("D2-hit", (4, "eventually"), "loom", "wire", 14, -1, 5, -5),
    shot("E1-short", 5, "loom", "wire", 17, -2, -19, 8),
    shot("E2-path", (5, "most"), "loom", "edge", 14, -2, 6, -12),
    shot("E3-rise", (5, "and"), "loom", "wire", 16, -1, -12, 6),
    shot("F1-heat", 6, "loom", "wire", 15, -1, 10, 9),
    shot("F2-melt", (6, "the", 2), "loom", "jacket", 17, -2.5, -7, 5),
    shot("F3-toast", (6, "congratulations"), "loom", "wire", 21, -1, 29, 14, out="whip"),
    shot("G1-rewind", 7, "loom", "wire", 16, -1, -14, 6),
    shot("G2-risk", (7, "before"), "loom", "wire", 14, -1, 9, -9, out="zoom"),
    shot(REVEAL, 8, "fuse", "fuse", 37, -3, 13, 8),
    shot("H2-filament", (8, "too"), "fuse", "link", 12.3, 1, -8, 11),
    shot("H3-open", (8, "the", 3), "fuse", "link", 11.8, 0, 8, -9),
    shot("I1-black", (9, "you"), "lamp", "lamp", 90, 30, 13, 9),
    shot("I2-spared", (9, "and"), "loom", "wire", 14, -1, -12, 8),
    shot("I3-stamp", (9, "that's"), "fuse", "fuse", 37, -3, -10, 8),
    shot("I4-loop", 0.0, "lamp", "lamp", 116, 20, -11, 9),
]
SHOTS[-1]["cue"] = film_seconds() - 0.96
SHOTS[-4]["cue"] = word_at(9, "you") - 0.26
SHOTS[-3]["cue"] = word_at(9, "and") - 0.17
SHOTS[2]["cue"] = word_at(2, "and") - 0.09
SHOTS[3]["cue"] = word_at(2, "wire") + 0.12
SHOTS[18]["cue"] = word_at(8, "much") - 0.03
SHOTS[14]["cue"] = word_at(6, "congratulations") + 0.06
SHOTS[13]["cue"] = word_at(6, "the", 2) - 0.10
CAPTION_LOW = {s["label"] for s in SHOTS}
CARDS = [
    ("ONE SPARK?", 1, 2),
    ("POWER ON", (2, "and"), (2, "wire")),
    ("BARRIER", (3, "that's"), (3, "clear")),
    ("FRICTION", 4, (4, "eventually")),
    ("CONTACT", (4, "eventually"), 5),
    ("SHORT CIRCUIT", 5, (5, "most")),
    ("OVERLOAD", (5, "and"), 6),
    ("NO PROTECTION", 6, (6, "congratulations")),
    ("BLADE FUSE", 8, (8, "too")),
    ("MELTDOWN", (8, "long"), (8, "the", 3)),
    ("OPEN CIRCUIT", (8, "the", 3), 9),
]


def frame_state(f, segs=None):
    t = f / FPS
    s = next(s for s in (segs or segments()) if s["t0"] <= t < s["t1"])
    label, sh = s["label"], s["shot"]
    u = (t - s["t0"]) / (s["t1"] - s["t0"])
    loop = label == "I4-loop"
    phase = (t - film_seconds()) if loop else t
    # Let the same very slow explosion straddle the seam.
    motion = sim.pose(label, phase, word_at)
    if loop:
        motion["sparks"] = sim.ease((phase + 0.56) / 0.5)
    push = phase * 0.036 if loop or label == "A1-arc" else u * 0.085
    theta = math.radians(sh["yaw"] + push * 62)
    tilt = math.radians(sh["pitch"])
    span = sh["width"] * 0.001 * (1 - push)
    lens = 55
    d = span * lens / 36
    target = (sh["x"] * 0.001, 0, sh["z"] * 0.001 - 0.235 * span)
    eye = tuple(
        a + d * b
        for a, b in zip(
            target,
            (math.sin(theta) * math.cos(tilt), -math.cos(theta) * math.cos(tilt), math.sin(tilt)),
        )
    )
    card = next((c for c in cards() if c["t0"] <= t < c["t1"]), None)
    fx = {}
    if sh["out"] and s["t1"] - t < 0.12:
        fx["trans"] = {"kind": sh["out"], "amount": 1 - (s["t1"] - t) / 0.12, "side": "out"}
    return dict(
        frame=f,
        t=t,
        film_t=t,
        phase=phase,
        segment=label,
        set=sh["stage"],
        mode=sh["stage"],
        part=sh["part"],
        subject=sh["part"]["groups"],
        cam={"loc": eye, "target": target, "lens": lens},
        fx=fx,
        card=card["text"] if card else None,
        card_age=t - card["t0"] if card else 0,
        **motion,
    )


def gate(problems, **kw):
    return dict(status="FAIL" if problems else "PASS", problems=problems, **kw)


def pace(segs=None):
    from benchmarks import hook_gate

    from .fuse_say_show import LINES

    segs = segs or segments()
    seconds = total_seconds()
    result = hook_gate.script_rule(
        LINES,
        ["blade", "fuse"],
        ["insulation", "short circuit", "blade fuse"],
        line_starts(),
        seconds,
    )
    problems = (
        hook_gate.length_rule(seconds)
        + hook_gate.opening_rule(segs, line_starts()[1])
        + result["problems"]
    )
    wpm = 60 * sum(len(l.split()) for l in LINES) / seconds
    cpm = 60 * (len(segs) - 1) / seconds
    if not (45 <= seconds <= 55 and cpm >= 18 and 160 <= wpm <= 200):
        problems.append("outside the short cut or narration budget")
    for s in segs:
        if s["t1"] - s["t0"] > 3.3:
            problems.append("long shot " + s["label"])
        if s["t1"] - s["t0"] < 0.9:
            problems.append("short shot " + s["label"])
    return gate(problems, seconds=seconds, wpm=wpm, cuts_per_minute=cpm, script=result)


def scene_alignment(segs=None):
    problems = []
    for i, s in enumerate(line_starts(), 1):
        seg = next(a for a in (segs or segments()) if a["t0"] <= s + 0.1 < a["t1"])
        if i not in seg["lines"]:
            problems.append(f"wrong shot for line {i}")
    return gate(problems)


def visible_action(rows):
    problems = []
    if rows[0]["sparks"] < 0.99:
        problems.append("opening before discharge")
    slit, snap = word_at(8, "gap"), word_at(8, "breaks")
    if any(r["gap"] > 1e-5 and r["t"] < slit - 0.08 for r in rows):
        problems.append("premature opening")
    if any(r["gap"] > sim.SLIT + 1e-5 and r["t"] < snap for r in rows):
        problems.append("premature separation")
    if not any(0.12 <= r["gap"] <= sim.SLIT + 1e-5 and slit <= r["t"] < snap for r in rows):
        problems.append("missing first opening")
    if not any(r["gap"] >= 1.7 and snap <= r["t"] <= snap + 0.27 for r in rows):
        problems.append("missing recoil on breaks")
    for key, limit in [("gap", 1.7), ("heat", 0.9), ("wear", 1.9), ("bypass", 0.9)]:
        if max(r[key] for r in rows) < limit:
            problems.append(f"missing {key}")
    return gate(problems)


def loop_seam():
    a, b = frame_state(frame_count() - 1), frame_state(0)
    return gate(
        [k for k in ("set", "lamp", "sparks", "clearance", "wear") if a[k] != b[k]]
        + (["camera jump"] if math.dist(a["cam"]["loc"], b["cam"]["loc"]) > 0.001 else [])
    )


def still_frames():
    return [
        (round(word_at(i, w) * FPS) + j, w)
        for i, w, j in [
            (1, "dark", 6),
            (2, "flows", 8),
            (3, "edge", 6),
            (3, "insulation", 6),
            (3, "keeps", 7),
            (4, "rubs", 8),
            (4, "touches", -1),
            (4, "touches", 1),
            (4, "touches", 2),
            (4, "touches", 5),
            (5, "short", 5),
            (5, "surges", 6),
            (6, "melt", -6),
            (6, "melt", 0),
            (6, "melt", 2),
            (6, "melt", 10),
            (7, "cut", 2),
            (8, "blade", 9),
            (8, "melts", 3),
            (8, "gap", -6),
            (8, "gap", 0),
            (8, "breaks", 6),
            (9, "lose", -7),
            (9, "lose", -6),
            (9, "save", 6),
            (9, "blade", 3),
        ]
    ]


if __name__ == "__main__":
    from .fuse_say_show import prediction

    reports = [
        pace(),
        scene_alignment(),
        loop_seam(),
        sim.fuse_physics(),
        visible_action([frame_state(i) for i in range(frame_count())]),
        prediction(),
    ]
    for r in reports:
        print(r["status"], r["problems"])
    raise SystemExit(any(r["status"] != "PASS" for r in reports))
