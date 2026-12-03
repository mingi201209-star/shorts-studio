"""EP.45 film timeline (pure data). The opening is made first (frames 0-135): EP.44's teaser shows it.

The whole opening is in slow motion (a tenth of real speed: at 180 mph the hit is over in 60 milliseconds). Frame 1: from up the
banking, the car big in frame, flat out, angling at the white barrier; the camera pans with it. On "hits" its
corner meets the steel: the tubes bow back into the foam, sparks and paint spray off, the car swings parallel. Held until "speed";
then the hit again (a replay) from just above the barrier: the tubes bowing back into the pink foam blocks under the car's corner; then wide from the infield, the car
sliding along the wall in a trail of sparks and smoke, the grandstands behind.
Simulated time t is seconds from contact; film time runs ten times faster than it."""
from __future__ import annotations

import json
from pathlib import Path

FPS = 24
LINE1 = Path(__file__).resolve().parents[2] / "examples/episodes/ep45-audio/line1/capture.json"
GAP_S = 0.12
FROZEN_FRAMES = 136                                   # 0-135: the opening as EP.44's teaser shows it (its line runs 5.4 s)
SLOW = 0.1                                            # simulated seconds per film second


def cam(loc, target, lens, fstop=0.0):
    return {"loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop}


A1 = cam((0.5, -9.5, 3.6), (-2.4, -0.4, 1.5), 32.0)                   # from the banking, over the car onto the barrier (pans with it)                 # low on the banking ahead of the hit, the car coming at it
A1_B = cam((0.0, -9.0, 3.4), (-2.4, -0.4, 1.4), 32.0)
A2 = cam((-4.2, 0.25, 2.5), (2.0, -0.2, 0.45), 28.0)                 # replayed from above the barrier: the tubes bowing into the foam
A2_B = cam((-3.8, 0.25, 2.4), (2.4, -0.2, 0.45), 28.0)
A3 = cam((9.0, -15.0, 2.6), (-2.5, -0.5, 0.9), 50.0)                  # wide from the infield: sliding along the wall (follows)
A3_B = cam((9.6, -14.4, 2.8), (-2.0, -0.5, 1.1), 50.0)

ROWS = [
    ("A1-hit", 0.0, A1, A1_B, {"pan": (0.55, 0.9)}, (1,)),
    ("A2-foam", None, A2, A2_B, {"close": True, "replay": -0.015}, (1, 2)),
    ("A3-slide", 4.2, A3, A3_B, {"follow": True}, (1, 2)),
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
    """Film time of "hits" (the line starts at film time 0): the moment of contact."""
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
    a, b = seg["cam_a"], seg["cam_b"]                       # a linear drift: never at rest
    c = {"loc": tuple(x + (y - x) * u for x, y in zip(a["loc"], b["loc"])),
         "target": tuple(x + (y - x) * u for x, y in zip(a["target"], b["target"])), "lens": a["lens"] + (b["lens"] - a["lens"]) * u,
         "fstop": a.get("fstop", 0.0)}
    sim = seg["flags"]["replay"] + (t - seg["t0"]) * SLOW if "replay" in seg["flags"] else sim_t(t)     # a replay restarts the moment
    st = {"frame": f, "film_t": t, "segment": seg["label"], "t": sim, "cam": c, "u": u, "shot_t": t - seg["t0"]}
    st.update(seg["flags"])
    return st
