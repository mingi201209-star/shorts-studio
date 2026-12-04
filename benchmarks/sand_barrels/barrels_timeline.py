"""EP.50 film timeline (pure data). The opening is made first (frames 0-135): EP.49's teaser shows it.

The opening is in slow motion (0.15 of real speed in the first shot). Frame 1: from under the overpass at the pier's face, the array of
yellow sand barrels big below us and a white car coming fast straight at them; on "hits" the nose meets the first barrel: it bursts and its
sand is thrown forward, then the next rows, a wall of sand flying ahead of the car. Then a replay from the side: the car ploughing
through the heavy back rows. Then wide from above: the car stopped in a drift of sand just short of the pier. Simulated time t is
seconds from first contact."""
from __future__ import annotations

import json
from pathlib import Path

FPS = 24
LINE1 = Path(__file__).resolve().parents[2] / "examples/episodes/ep50-audio/line1/capture.json"
GAP_S = 0.12
FROZEN_FRAMES = 136                                   # 0-135: the opening as EP.49's teaser shows it
SLOW = 0.15


def cam(loc, target, lens, fstop=0.0, roll=0.0):
    return {"loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop, "roll": roll}


# the array's first face is y = 0 and its axis x = 0; the car comes from -y; the pier stands behind the last row
A1 = cam((1.6, 7.0, 4.4), (-1.6, -2.0, 0.0), 20.0)                  # high under the overpass at the pier's face: the barrels below, the car coming
A1_B = cam((1.55, 7.0, 4.2), (-1.5, 0.5, 0.0), 20.0)
A2 = cam((4.4, 3.4, 0.75), (0.0, 4.2, 0.7), 24.0)                     # replayed from the side: through the heavy back rows
A2_B = cam((4.3, 4.0, 0.8), (0.0, 5.0, 0.7), 24.0)
A3 = cam((-4.6, -1.8, 3.6), (0.0, 4.9, 0.4), 26.0)                   # high to the side: stopped in the sand, short of the pier
A3_B = cam((-4.3, -1.2, 3.3), (0.0, 5.2, 0.4), 26.0)

ROWS = [
    ("A1-hit", 0.0, A1, A1_B, {}, (1,)),
    ("A2-plough", 2.55, A2, A2_B, {"replay": 0.12, "rate": 0.2}, (1, 2)),
    ("A3-stopped", 4.05, A3, A3_B, {"replay": 0.55, "rate": 0.55}, (1, 2)),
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
    """First contact: on "hits"."""
    return word_at("hits")


def sim_t(film_t: float) -> float:
    return (film_t - hits_at()) * SLOW


def opening_end() -> float:
    return FROZEN_FRAMES / FPS


def segments(opening_only: bool = True) -> list[dict]:
    rows = ROWS[:OPENING_ROWS]
    t = [float(r[1]) for r in rows] + [opening_end()]
    return [{"label": label, "t0": t[i], "t1": t[i + 1], "cam_a": ca, "cam_b": cb, "flags": flags, "lines": lines}
            for i, (label, _, ca, cb, flags, lines) in enumerate(rows)]


def frame_count(opening_only: bool = True) -> int:
    return FROZEN_FRAMES


def frame_state(f: int, segs: list[dict]) -> dict:
    t = f / FPS
    seg = next((s for s in segs if s["t0"] <= t < s["t1"]), segs[-1])
    u = min(1.0, max(0.0, (t - seg["t0"]) / (seg["t1"] - seg["t0"])))
    u = u * u * (3.0 - 2.0 * u) * 0.3 + u * 0.7                       # a gentle ease on the drift
    a, b = seg["cam_a"], seg["cam_b"]
    c = {"loc": tuple(x + (y - x) * u for x, y in zip(a["loc"], b["loc"])),
         "target": tuple(x + (y - x) * u for x, y in zip(a["target"], b["target"])), "lens": a["lens"] + (b["lens"] - a["lens"]) * u,
         "fstop": a.get("fstop", 0.0), "roll": a.get("roll", 0.0)}
    fl = seg["flags"]
    sim = fl["replay"] + (t - seg["t0"]) * fl.get("rate", SLOW) if "replay" in fl else sim_t(t)
    st = {"frame": f, "film_t": t, "segment": seg["label"], "t": sim, "cam": c, "u": u, "shot_t": t - seg["t0"]}
    st.update(fl)
    return st
