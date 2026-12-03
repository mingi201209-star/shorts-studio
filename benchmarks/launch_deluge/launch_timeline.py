"""EP.44 film timeline (pure data). The opening is made first (frames 0-127): EP.43's teaser shows it.

Frame 1: the rocket on the pad seen whole from a high three-quarter view, the core stage's four engines already burning, the water
already pouring, steam rolling out of the flame trench. On "hits" the two boosters light: the fire slams down through the launcher
into the trench, the clouds explode outward and the rocket starts to rise. Held until "pad"; then the deck close up, the fire pouring
down through the flame hole into the water; then from low beside the launcher, the rocket climbing past the tower.
Simulated time t is seconds from T-0 (booster ignition), running in real time with the narration."""
from __future__ import annotations

import json
from pathlib import Path

FPS = 24
LINE1 = Path(__file__).resolve().parents[2] / "examples/episodes/ep44-audio/line1/capture.json"
GAP_S = 0.12
FROZEN_FRAMES = 128                                   # 0-127: the opening as EP.43's teaser shows it


def cam(loc, target, lens, fstop=0.0):
    return {"loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop}


A1 = cam((210.0, -255.0, 75.0), (0.0, 12.0, 42.0), 105.0)             # the whole pad and rocket, high three-quarter
A1_B = cam((204.0, -248.0, 73.0), (0.0, 12.0, 44.0), 105.0)
A2 = cam((30.0, -38.0, 46.0), (0.0, 0.0, 2.0), 32.0)                 # down on the deck: the fire into the hole, the water jets
A2_B = cam((28.0, -35.5, 43.0), (0.0, 0.0, 3.0), 32.0)
A3 = cam((78.0, -98.0, 38.0), (0.0, 0.0, 40.0), 34.0)                # beside the pad: the rocket climbing past the tower on its fire
A3_B = cam((75.0, -94.0, 40.0), (0.0, 0.0, 52.0), 34.0)

ROWS = [
    ("A1-liftoff", 0.0, A1, A1_B, {}, (1,)),
    ("A2-deck", None, A2, A2_B, {"close": True}, (1, 2)),
    ("A3-climb", 4.2, A3, A3_B, {}, (1, 2)),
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
    """Film time of "hits" (the line starts at film time 0): the boosters light, T-0."""
    return word_at("hits")


def sim_t(film_t: float) -> float:
    return film_t - hits_at()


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
    st = {"frame": f, "film_t": t, "segment": seg["label"], "t": sim_t(t), "cam": c, "u": u, "shot_t": t - seg["t0"]}
    st.update(seg["flags"])
    return st
