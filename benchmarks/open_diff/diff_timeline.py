"""EP.71. Cuts keyed to Andrew's measured words. World +Y forward, X across."""

from __future__ import annotations

import functools
import json
import math
from pathlib import Path

from . import diff_sim as sim

FPS = 24
AUDIO_DIR = Path(__file__).resolve().parents[2] / "examples/episodes/ep71-audio"
REVEAL = "I1-reveal"
TRANS_FRAMES = 3


@functools.lru_cache(maxsize=None)
def _audio() -> dict:
    return json.loads((AUDIO_DIR / "audio-validation.json").read_text())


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
            out.append(
                {
                    "text": q,
                    "start": round(a + (e - a) * cc / n, 6),
                    "end": round(a + (e - a) * (cc + len(q) + 1) / n, 6),
                }
            )
            cc += len(q) + 1
    return tuple(out)


@functools.lru_cache(maxsize=None)
def words(line: int) -> tuple:
    from benchmarks.open_diff.build_audio import onset_words, tighten_words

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
    return int(round(total_seconds() * FPS))


def film_seconds() -> float:
    return frame_count() / FPS


def cards() -> list[dict]:
    return [{"text": txt, "t0": at(a), "t1": min(at(e), film_seconds())} for txt, a, e in CARDS]


@functools.lru_cache(maxsize=None)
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


# ---------------------------------------------------------------- curves


def _ease(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return u * u * (3.0 - 2.0 * u)


def _fx(segs, i: int, f: int) -> dict:
    seg = segs[i]
    t = f / FPS
    sh = seg["shot"]
    fx = {"flash": 0.0, "trans": None, "draw": []}
    for kind in ("circle",):
        spec = (sh.get("fx") or {}).get(kind)
        if spec:
            a, e = _t(spec[0], seg["t0"], seg["t1"]), _t(spec[1], seg["t0"], seg["t1"])
            if a <= t < e + 1e-9:
                fx["draw"].append(
                    {
                        "kind": kind,
                        "on": spec[2],
                        "progress": round(_ease((t - a) / 0.32), 5),
                        "age": round(t - a, 4),
                    }
                )
    if i + 1 < len(segs) and sh.get("out") in ("zoom", "whip"):
        n_out = int(math.floor(segs[i + 1]["t0"] * FPS - 1e-9))
        k = n_out - f
        if 0 <= k < TRANS_FRAMES:
            fx["trans"] = {
                "kind": sh["out"],
                "side": "out",
                "amount": round(1.0 - k / TRANS_FRAMES, 5),
            }
    if i > 0 and segs[i - 1]["shot"].get("out"):
        kind = segs[i - 1]["shot"]["out"]
        n_in = int(math.ceil(seg["t0"] * FPS - 1e-9))
        k = f - n_in
        if 0 <= k < TRANS_FRAMES:
            fx["trans"] = {"kind": kind, "side": "in", "amount": round(1.0 - k / TRANS_FRAMES, 5)}
    return fx


# ---------------------------------------------------------------- one frame


# Lens specified by horizontal coverage at the subject (the renderer uses horizontal fit).
def camera(loc, width, aim=(0, 0, 0)):
    return dict(loc=loc, target=aim, lens=36 * math.dist(loc, aim) / width, fstop=0.0, roll=0.0)


OPEN = camera((-2.95, -5.25, 1.49), 3.32, (-0.225, -1.10, 0.52))
LOT = camera((-3.1, -4.7, 4.9), 5.7, (0, -0.6, 0.25))
REAR = camera((-0.4, -5.2, 0.69), 2.5, (0, -1.48, 0.42))
TIRE = camera((-1.91, -2.15, 0.52), 1.12, (-0.77, -1.43, 0.24))
HALVES = camera((0.045, -0.48, 0.16), 0.32)
ASSEMBLY = camera((0.068, -0.32, 0.081), 0.218)
LEFT = camera((0.115, -0.20, 0.065), 0.148, (-0.038, 0, 0))
TOP = camera((0.015, -0.19, 0.09), 0.158, (0, 0, 0.021))
CASE = camera((-0.09, -0.35, 0.055), 0.213)
TRACK = camera((-1.2, -3.8, 6.5), 5.6, (0, 0, 0))


def shot(label, cue, stage, mode, cam, card="", part=None, out=None, circle=None):
    line = 1 if cue == 0.0 else cue[0]
    return dict(
        label=label,
        cue=cue,
        lines=[line],
        stage=stage,
        mode=mode,
        cam=cam,
        card=card,
        part=dict(name=part, groups=[part]) if part else None,
        out=out,
        fx={"circle": (0.08, "end", circle)} if circle else {},
    )


SHOTS = [
    shot("A1-hook", 0.0, "lot", "ice", OPEN, "ONLY ONE?", out="whip"),
    shot("B1-lock", (2,), "solid", "straight", HALVES, "LOCKED"),
    shot("B2-park", (2, "but"), "lot", "locked", LOT),
    shot(
        "B3-arc",
        (2, "outside"),
        "lot",
        "locked",
        camera((2.0, -3.0, 6.0), 5.0, (0, -1, 0.4)),
        "LONG WAY",
    ),
    shot("B4-scrub", (2, "now"), "lot", "locked", TIRE, "SCRUB", out="zoom"),
    shot("C1-lanes", (3,), "track", "turn", TRACK),
    shot("C2-free", (3, "so"), "lot", "free", REAR, "FREE"),
    shot("C3-drive", (3, "but"), "lot", "free", LOT, "DRIVE BOTH?", out="zoom"),
    shot("D1-split", (4,), "split", "straight", HALVES, "SPLIT"),
    shot("D2-pair", (4, "and"), "sides", "straight", ASSEMBLY),
    shot("D3-side", (4, "that's"), "sides", "straight", LEFT, "SIDE GEAR", "side gear"),
    shot("D4-gap", (4, "but"), "sides", "straight", HALVES, "CONNECT?", out="zoom"),
    shot("E1-spider", (5,), "cross", "idle", TOP, "SPIDER GEAR", "spider gear"),
    shot(
        "E2-teeth",
        (5, "its"),
        "cross",
        "idle",
        camera((0.012, -0.21, 0.037), 0.169, (0, 0, 0.01)),
        circle="mesh",
    ),
    shot("E3-orbit", (5, "but"), "cross", "idle", ASSEMBLY, "CARRY IT?"),
    shot("F1-carrier", (6,), "unit", "idle", CASE, "CARRIER", "carrier"),
    shot("F2-sweep", (6, "so"), "unit", "straight", ASSEMBLY),
    shot("F3-together", (6, "driving"), "lot", "straight", REAR, "TOGETHER"),
    shot("F4-turn", (6, "but"), "lot", "turn", LOT, "TURN?", out="zoom"),
    shot("G1-pin", (7,), "unit", "turn", TOP, "SPIN + ORBIT", "spider gear"),
    shot("G2-speeds", (7, "one"), "unit", "turn", ASSEMBLY, "FAST + SLOW", out="whip"),
    shot("H1-ice", (8,), "lot", "ice", TIRE, "ICE"),
    shot("H2-torque", (8, "both"), "unit", "ice", HALVES, "EQUAL TORQUE"),
    shot("H3-spin", (8, "one", 2), "lot", "ice", REAR, "ONE SPINS"),
    shot("H4-stuck", (8, "congratulations"), "lot", "ice", LOT, "PARKED"),
    shot(REVEAL, (9,), "unit", "ice", ASSEMBLY, "OPEN DIFF", "open differential"),
    shot("I2-loop", (9, "differential", 1), "lot", "ice", OPEN),
]
# Finish the cutaway on the stressed syllable. Leave a full 0.9 s on either side.
SHOTS[-1]["cue"] = round(word_at(9, "differential") + 0.24, 4)
CARDS = [(s["card"], s["cue"], nxt["cue"]) for s, nxt in zip(SHOTS, SHOTS[1:]) if s["card"]]
CAPTION_LOW = tuple(s["label"] for s in SHOTS)


def frame_state(f, segs=None):
    segs = segs or segments()
    t = f / FPS
    seg = next(s for s in reversed(segs) if s["t0"] <= t)
    sh, label = seg["shot"], seg["label"]
    age = t - seg["t0"]
    u = age / (seg["t1"] - seg["t0"])
    stage, mode = sh["stage"], sh["mode"]
    clock = t - film_seconds() if label == "I2-loop" else t
    if stage == "lot" and mode == "locked":
        clock = t - at((2, "but"))
    elif stage == "lot" and mode != "ice":
        clock = t - at((3, "so")) if mode == "free" else age
    elif stage != "lot":
        # Slow the spin for the cutaway. G1 rides the carrier so the pin stays vertical.
        clock = 0 if mode == "idle" else age * (0.11 if mode == "ice" else 1)
        if label == "G2-speeds":
            clock = t - at((7,))
    if label == "E2-teeth":
        clock = -0.26 * (1 - _ease(u * 2))  # rewind into a freeze
    pose = sim.motion(mode, clock)
    cam = sh["cam"].copy()
    push = 0.065 * u
    if label in ("A1-hook", "I2-loop"):
        push = 0.032 * clock
    cam["lens"] *= 1 + push
    subject = ("car",) if stage == "lot" else ("lanes",) if stage == "track" else ("hardware",)
    return dict(
        frame=f,
        segment=label,
        t=t,
        film_t=t,
        u=u,
        clock=clock,
        set=stage,
        mode=mode,
        cam=cam,
        subject=subject,
        part=sh["part"],
        card=sh["card"] or None,
        card_age=age,
        fx=_fx(segs, seg["index"], f),
        **pose,
    )


def pace(segs=None):
    from benchmarks.hook_gate import length_rule, opening_rule, script_rule

    segs = segs or segments()
    lines = [b["narration_en"] for b in _audio()["beats"]]
    seconds, starts = total_seconds(), line_starts()
    parts = ["side gear", "spider gear", "carrier", "open differential"]
    payoff = ["differential"]
    script = script_rule(lines, payoff, parts, starts, seconds)
    problems = (
        opening_rule(segs, starts[1]) + length_rule(seconds, extended=True) + script["problems"]
    )
    if not 45 <= seconds <= 55 or not 1 <= seconds - starts[-1] <= 2:
        problems.append("duration or last stamp outside the brief")
    cuts = 60 * len(segs) / seconds
    wpm = 60 * sum(len(line.split()) for line in lines) / seconds
    if not 160 <= wpm <= 200 or cuts < 18:
        problems.append("pace")
    problems.extend(s["label"] for s in segs if not 0.9 <= s["t1"] - s["t0"] <= 3.3)
    return dict(
        status="FAIL" if problems else "PASS",
        problems=problems,
        script=script,
        cuts_per_min=round(cuts, 1),
        wpm=round(wpm, 1),
        seconds=seconds,
    )


def scene_alignment(segs=None):
    segs = segs or segments()
    problems = []
    for i, t in enumerate(line_starts(), 1):
        if not any(i in s["lines"] and s["t0"] <= t + 0.06 < s["t1"] for s in segs):
            problems.append(f"wrong shot for line {i}")
    return dict(status="FAIL" if problems else "PASS", problems=problems)


def visible_action(rows=None):
    rows = rows or [frame_state(f) for f in range(frame_count())]
    by = {}
    for r in rows:
        by.setdefault(r["segment"], []).append(r)
    problems = []
    for label, stage, test in [
        ("A1-hook", "lot", lambda r: r["right"] == 0 and r["left"] < 0),
        ("B3-arc", "lot", lambda r: r["left"] == r["right"]),
        ("D3-side", "sides", lambda r: r["left"] != 0),
        ("E1-spider", "cross", lambda r: r["spider"] == 0),
        ("F2-sweep", "unit", lambda r: r["carrier"] != 0 and r["spider"] == 0),
        ("G1-pin", "unit", lambda r: r["spider"] != 0),
        ("G2-speeds", "unit", lambda r: abs(r["right"]) > abs(r["left"])),
        ("H2-torque", "unit", lambda r: r["right"] == 0 and r["left"] < 0),
        (REVEAL, "unit", lambda r: r["spider"] != 0),
        ("I2-loop", "lot", lambda r: r["left"] > 0 and r["right"] == 0),
    ]:
        if not any(r["set"] == stage and test(r) for r in by.get(label, [])):
            problems.append(label)
    return dict(status="FAIL" if problems else "PASS", problems=problems)


def loop_seam():
    a, b = frame_state(frame_count() - 1), frame_state(0)
    ok = (
        a["cam"]["loc"] == b["cam"]["loc"]
        and a["set"] == b["set"]
        and abs(a["clock"] + 1 / FPS) < 1e-6
        and abs(b["left"] - a["left"] + 13 / FPS) < 1e-6
        and not a["card"]
    )
    return dict(
        status="PASS" if ok else "FAIL", problems=[] if ok else ["spin or camera discontinuity"]
    )


def still_frames():
    return [
        (int((0.32 * s["t0"] + 0.68 * s["t1"]) * FPS), s["label"])
        for s in segments()
        if s["label"]
        in (
            "B1-lock",
            "B4-scrub",
            "C1-lanes",
            "D3-side",
            "E2-teeth",
            "F1-carrier",
            "G1-pin",
            "H2-torque",
            REVEAL,
        )
    ]


def validate():
    return {
        fn.__name__: fn()
        for fn in (sim.diff_physics, pace, scene_alignment, visible_action, loop_seam)
    }


if __name__ == "__main__":
    checks = validate()
    print(json.dumps(checks, indent=2))
    raise SystemExit(any(r["status"] != "PASS" for r in checks.values()))
