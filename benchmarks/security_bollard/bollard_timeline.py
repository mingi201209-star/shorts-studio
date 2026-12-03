"""EP.48 film timeline (pure data). The opening is made first (frames 0-135): EP.47's teaser shows it.

The opening is in slow motion (a tenth of real speed: the stop is over in 90 ms). Frame 1: low on the plaza behind a row of steel
security bollards in front of a glass storefront, the car big in frame running at the middle bollard; on "hits" the bumper meets
it: the nose folds around the post, lamp glass and plastic fly, the hood buckles up; the bollard does not move. Then the hit again (a
replay) close at bumper height from the side. Then wide from behind the car: the nose wrapped round the post, steam rising, the
storefront untouched. Simulated time t is seconds from contact; film time runs ten times faster than it."""
from __future__ import annotations

import json
from pathlib import Path

FPS = 24
LINE1 = Path(__file__).resolve().parents[2] / "examples/episodes/ep48-audio/line1/capture.json"
GAP_S = 0.12
FROZEN_FRAMES = 136                                   # 0-135: the opening as EP.47's teaser shows it (its line ends at 5.51 s)
SLOW = 0.1


def cam(loc, target, lens, fstop=0.0, roll=0.0):
    return {"loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop, "roll": roll}


# the bollard stands at the origin, the car comes from -y; the plaza and the storefront are at +y
A1 = cam((0.8, 1.25, 0.66), (-0.15, -2.4, 0.62), 24.0)             # low between two posts of the row, looking back at the car coming
A1_B = cam((0.78, 1.15, 0.65), (-0.15, -2.1, 0.62), 24.0)
A2 = cam((1.55, 1.45, 1.9), (0.0, -0.6, 0.5), 26.0)                # replayed from the front and above: the nose folding round the post
A2_B = cam((1.5, 1.4, 1.85), (0.0, -0.6, 0.5), 26.0)
A3 = cam((-2.6, -7.4, 1.8), (0.0, -1.0, 0.8), 30.0)                 # wide from behind the car: nose wrapped on the post, the store untouched
A3_B = cam((-2.4, -7.0, 1.75), (0.0, -1.0, 0.8), 30.0)

ROWS = [
    ("A1-hit", 0.0, A1, A1_B, {}, (1,)),
    ("A2-replay", None, A2, A2_B, {"replay": -0.03, "rate": 0.08}, (1, 2)),
    ("A3-wrapped", 4.15, A3, A3_B, {"replay": 0.4, "rate": 0.3}, (1, 2)),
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
