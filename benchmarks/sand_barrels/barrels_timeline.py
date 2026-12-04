"""EP.50 film timeline: the opening (pure data). The opening is made first (frames 0-137): EP.49's teaser shows it.

v2 (the owner's view numbers, 2026-12-04): the impact is on screen from the first frame and the first line is a fact, not a question.
Frame 0: from high under the overpass at the pier's face, the white car's nose is already at the first sand barrel; in slow motion
(0.15 of real speed) the rows burst one after another, a wall of sand thrown ahead of the car, held through the whole first line
("Fifty-six miles an hour, stopped by barrels of sand."). Line 2 ("Each barrel is just plastic, full of sand."): close from the side,
replayed, the heavy back rows' plastic shells splitting and their sand thrown out. Simulated time t is seconds from first contact."""
from __future__ import annotations

import json
from pathlib import Path

FPS = 24
AUDIO_DIR = Path(__file__).resolve().parents[2] / "examples/episodes/ep50-audio"
GAP_S = 0.12
FROZEN_FRAMES = 138                                   # 0-137: the opening as EP.49's teaser shows it (to line 3's start)
SLOW = 0.15
SIM0 = -0.01                                          # frame 0: the nose a centimetre and a half from the first barrel


def cam(loc, target, lens, fstop=0.0, roll=0.0):
    return {"loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop, "roll": roll}


# the array's first face is y = 0 and its axis x = 0; the car comes from -y; the pier stands behind the last row
A1 = cam((3.2, 4.8, 2.5), (0.0, 0.0, 0.3), 30.0)                     # beside the array, looking back at the car: its nose in the first barrels
A1_B = cam((3.5, 5.6, 2.5), (0.0, 2.6, 0.3), 26.0)
A2 = cam((-3.6, 3.7, 0.95), (0.0, 5.0, 0.6), 26.0)                    # replayed, low from the other side: the heavy back rows splitting
A2_B = cam((-3.5, 4.2, 0.95), (0.0, 5.6, 0.6), 26.0)

ROWS = [
    ("A1-hit", 0, A1, A1_B, {}, (1,)),
    ("A2-burst", 2, A2, A2_B, {"replay": 0.28, "rate": 0.2}, (2,)),
]
OPENING_ROWS = 2


def _audio() -> dict:
    return json.loads((AUDIO_DIR / "audio-validation.json").read_text())


def _words(line: int = 1) -> list[dict]:
    return json.loads((AUDIO_DIR / "capture/capture.json").read_text())["beats"][line - 1]["words"]


def line_starts() -> list[float]:
    return [b["start"] for b in _audio()["beats"]]


def line1_seconds() -> float:
    w = _words()
    return w[-1]["end"] - w[0]["start"]


def sim_t(film_t: float) -> float:
    return SIM0 + film_t * SLOW


def opening_end() -> float:
    return FROZEN_FRAMES / FPS


def segments(opening_only: bool = True) -> list[dict]:
    rows = ROWS[:OPENING_ROWS]
    t = [line_starts()[r[1] - 1] if isinstance(r[1], int) and r[1] > 0 else 0.0 for r in rows] + [opening_end()]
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
