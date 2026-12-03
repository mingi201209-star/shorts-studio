"""EP.49 film timeline (pure data). The opening is made first (frames 0-135): EP.48's teaser shows it (its line ends at 4.06 s).

The opening is in slow motion (a quarter of real speed in the first shot). Frame 1: low in the grass field, the car big in frame sliding
sideways at us off the road, its tyres smoking; on "rolls" its leading wheels dig into the shoulder and it tips up onto its side, earth
and grass flying, the side windows bursting. Then the first time it comes down on its roof (a replay, close and low). Then wide from
above: the car tumbling on across the field and coming to rest on its roof, its gouges in the turf behind it. Simulated time t is
seconds from the trip."""
from __future__ import annotations

import json
from pathlib import Path

FPS = 24
LINE1 = Path(__file__).resolve().parents[2] / "examples/episodes/ep49-audio/line1/capture.json"
GAP_S = 0.12
FROZEN_FRAMES = 136                                   # 0-135: the opening as EP.48's teaser shows it (its line ends at 4.06 s)
SLOW = 0.25


def cam(loc, target, lens, fstop=0.0, roll=0.0):
    return {"loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop, "roll": roll}


# the trip line is x = 0 (the road at -x, the field at +x); the car slides toward +x, its nose +y, and rolls across the field
A1 = cam((3.6, -3.4, 0.55), (-1.4, 0.4, 0.95), 26.0)                 # low in the field: the car sliding at us, then tipping up
A1_B = cam((4.4, -4.0, 0.6), (1.4, 0.4, 1.3), 24.0)
A2 = cam((4.3, 3.7, 0.3), (5.3, 0.0, 0.85), 20.0)                    # replayed low by the car's nose: the first time it lands on its roof
A2_B = cam((4.5, 3.5, 0.32), (5.6, 0.0, 0.8), 20.0)
A3 = cam((22.0, -7.5, 5.0), (12.0, 0.0, 0.6), 30.0)                # wide from above: tumbling on, coming to rest on its roof
A3_B = cam((21.5, -6.8, 4.4), (14.5, 0.0, 0.5), 30.0)

ROWS = [
    ("A1-trip", 0.0, A1, A1_B, {}, (1,)),
    ("A2-roof", 2.45, A2, A2_B, {"replay": 0.36, "rate": 0.14}, (1, 2)),
    ("A3-rest", 4.15, A3, A3_B, {"replay": 1.6, "rate": 0.95}, (1, 2)),
]
OPENING_ROWS = 3


def _words() -> list[dict]:
    return json.loads(LINE1.read_text())["beats"][0]["words"]


def line1_seconds() -> float:
    w = _words()
    return w[-1]["end"] - w[0]["start"]


def word_at(word: str) -> float:
    w = _words()
    return next(x["start"] for x in w if x["text"].strip(".,?!").lower() == word) - w[0]["start"]


def hits_at() -> float:
    """The trip: on "rolls"."""
    return word_at("rolls")


def sim_t(film_t: float) -> float:
    return (film_t - hits_at()) * SLOW


def opening_end() -> float:
    return FROZEN_FRAMES / FPS


def _start(st) -> float:
    return float(st)


def segments(opening_only: bool = True) -> list[dict]:
    rows = ROWS[:OPENING_ROWS]
    t = [_start(r[1]) for r in rows] + [opening_end()]
    return [{"label": label, "t0": t[i], "t1": t[i + 1], "cam_a": ca, "cam_b": cb, "flags": flags, "lines": lines}
            for i, (label, _, ca, cb, flags, lines) in enumerate(rows)]


def frame_count(opening_only: bool = True) -> int:
    return FROZEN_FRAMES


def frame_state(f: int, segs: list[dict]) -> dict:
    t = f / FPS
    seg = next((s for s in segs if s["t0"] <= t < s["t1"]), segs[-1])
    u = min(1.0, max(0.0, (t - seg["t0"]) / (seg["t1"] - seg["t0"])))
    a, b = seg["cam_a"], seg["cam_b"]
    c = {"loc": tuple(x + (y - x) * u for x, y in zip(a["loc"], b["loc"])),
         "target": tuple(x + (y - x) * u for x, y in zip(a["target"], b["target"])), "lens": a["lens"] + (b["lens"] - a["lens"]) * u,
         "fstop": a.get("fstop", 0.0), "roll": a.get("roll", 0.0)}
    fl = seg["flags"]
    sim = fl["replay"] + (t - seg["t0"]) * fl.get("rate", SLOW) if "replay" in fl else sim_t(t)
    st = {"frame": f, "film_t": t, "segment": seg["label"], "t": sim, "cam": c, "u": u, "shot_t": t - seg["t0"]}
    st.update(fl)
    return st
