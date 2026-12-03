"""EP.47 film timeline (pure data). The opening is made first (frames 0-131): EP.46's teaser shows it.

The opening is in slow motion (a tenth of real speed: the stop is over in 80 ms). Frame 1: low on the sidewalk behind a street-light
pole at dusk, the car big in frame sliding sideways at it, driver's door first; on "hits" the door meets the pole: the side folds in
around it, the side windows burst, the curtain airbag drops down inside. Then the hit again (a replay) from straight above: the side
wrapping around the pole. Then wide from the road: the car stopped against the pole, glass on the road, the pole untouched.
Simulated time t is seconds from contact; film time runs ten times faster than it."""
from __future__ import annotations

import json
from pathlib import Path

FPS = 24
LINE1 = Path(__file__).resolve().parents[2] / "examples/episodes/ep47-audio/line1/capture.json"
GAP_S = 0.12
FROZEN_FRAMES = 132                                   # 0-131: the opening as EP.46's teaser shows it (its line ends at 5.42 s)
SLOW = 0.1


def cam(loc, target, lens, fstop=0.0, roll=0.0):
    return {"loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop, "roll": roll}


# the pole stands at the origin; the car slides toward -x, its nose to +y, its driver's side (left, -x) first
A1 = cam((-2.7, -2.3, 2.05), (0.9, 0.35, 0.72), 26.0)               # on the sidewalk behind the pole, above the roof line, off the car's rear
A1_B = cam((-2.5, -2.1, 1.95), (0.9, 0.4, 0.72), 26.0)
A2 = cam((1.35, 0.25, 4.0), (1.0, 0.25, 0.0), 22.0, roll=90.0)        # replayed from above, under the lantern: the side wrapping round the pole
A2_B = cam((1.3, 0.25, 3.7), (1.0, 0.25, 0.0), 22.0, roll=90.0)
A3 = cam((-3.0, 3.8, 2.7), (0.6, -0.2, 0.6), 30.0)                  # wide from the sidewalk ahead, looking down: the car stopped, wrapped on the pole
A3_B = cam((-2.8, 3.55, 2.6), (0.6, -0.2, 0.6), 30.0)

ROWS = [
    ("A1-hit", 0.0, A1, A1_B, {}, (1,)),
    ("A2-above", None, A2, A2_B, {"replay": -0.03, "rate": 0.08}, (1, 2)),
    ("A3-stopped", 4.1, A3, A3_B, {"replay": 0.4, "rate": 0.3}, (1, 2)),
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
    return word_at("hits")


def sim_t(film_t: float) -> float:
    return (film_t - hits_at()) * SLOW


def opening_end() -> float:
    return FROZEN_FRAMES / FPS


def _start(st) -> float:
    if st is None:
        return round(line1_seconds() + GAP_S, 3)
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
