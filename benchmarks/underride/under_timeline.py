"""EP.46 film timeline (pure data). The opening is made first (frames 0-119): EP.45's teaser shows it.

The opening is in slow motion (a tenth of real speed: the guarded stop is over in 65 ms). Frame 1: low beside the trailer's corner looking back down the
road, the car big in frame running at the back of a parked white semitrailer, its red-and-white striped guard bar hanging under the doors; on "hits"
the bumper meets the bar: the nose folds, lamp glass and plastic fly, the bar bows a little, the car stops short of the trailer's
floor. Then the hit again (a replay) close at bumper height from the side: the hood sliding toward the sill and stopping under it.
Then wide from behind the car: the crumpled nose pinned at the bar, steam rising, the trailer untouched.
Simulated time t is seconds from contact; film time runs ten times faster than it."""
from __future__ import annotations

import json
from pathlib import Path

FPS = 24
LINE1 = Path(__file__).resolve().parents[2] / "examples/episodes/ep46-audio/line1/capture.json"
GAP_S = 0.12
FROZEN_FRAMES = 120                                   # 0-119: the opening as EP.45's teaser shows it (its line ends at 4.75 s)
SLOW = 0.1


def cam(loc, target, lens, fstop=0.0):
    return {"loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop}


# the trailer's rear face is y = 0, the car comes from -y; the camera's x > 0 is the car's right side
A1 = cam((3.0, 1.2, 0.9), (0.0, -2.6, 0.72), 28.0)                    # low beside the trailer's corner, looking back at the car coming
A1_B = cam((2.85, 1.0, 0.86), (0.0, -2.2, 0.72), 28.0)
A2 = cam((1.9, 0.7, 1.35), (0.15, -0.9, 0.62), 24.0)                  # replayed from under the trailer's corner: the nose folding at the bar
A2_B = cam((1.8, 0.6, 1.3), (0.15, -0.85, 0.62), 24.0)
A3 = cam((-3.2, -7.0, 2.0), (0.0, -1.0, 0.8), 30.0)                   # wide from behind the car's left: the nose pinned, the trailer whole
A3_B = cam((-2.95, -6.6, 1.95), (0.0, -1.0, 0.8), 30.0)

ROWS = [
    ("A1-hit", 0.0, A1, A1_B, {}, (1,)),
    ("A2-replay", None, A2, A2_B, {"replay": -0.025, "rate": 0.08}, (1, 2)),
    ("A3-pinned", 3.95, A3, A3_B, {"replay": 0.35, "rate": 0.3}, (1, 2)),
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
         "fstop": a.get("fstop", 0.0)}
    fl = seg["flags"]
    sim = fl["replay"] + (t - seg["t0"]) * fl.get("rate", SLOW) if "replay" in fl else sim_t(t)
    st = {"frame": f, "film_t": t, "segment": seg["label"], "t": sim, "cam": c, "u": u, "shot_t": t - seg["t0"]}
    st.update(fl)
    return st
