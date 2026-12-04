"""EP.50 film timeline: the opening (pure data). The opening is made first (frames 0-137): EP.49's teaser shows it.

Frame 0 (the owner's rules 2026-12-04: the crash on screen from the first frame; the first 0.4 s is the crash's own sound, then the
voice): from beside the road, ahead of the car, the red car's bumper is already at the moose's legs, the moose's body standing higher
than the hood. In deep slow motion (0.018 of real speed) the legs are swept from under it and the body starts to come over the hood,
held through the whole first line ("A moose weighs half a ton, and its body sits above your hood."). Line 2 ("So the bumper only hits
its legs."): close and low at the bumper, replayed: the legs folding. Simulated time t is seconds from the bumper's first touch."""
from __future__ import annotations

import json
from pathlib import Path

FPS = 24
AUDIO_DIR = Path(__file__).resolve().parents[2] / "examples/episodes/ep50-moose-audio"
GAP_S = 0.06
FROZEN_FRAMES = 138                                   # 0-137: the opening as EP.49's teaser shows it (to line 3's start)
SLOW = 0.018
SIM0 = 0.0                                            # frame 0: the bumper touching the near legs
XM = -3.3                                             # the lane's middle (rural.py: the road along y, the field at +x)
FIRST_CUT = 3.6                                       # the opening shot held to here (the hook rule's longest), line 2 starts 3.76 s


def cam(loc, target, lens, fstop=0.0, roll=0.0):
    return {"loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop, "roll": roll}


# world: the car drives +y in the lane at x = XM, its nose at y = 0 at t = 0; the moose broadside across the lane at y = 0
A1 = cam((XM - 2.6, 2.5, 1.2), (XM + 0.15, -0.45, 1.1), 26.0)              # from the other lane, ahead: the nose at the legs, the body above
A1_B = cam((XM - 2.45, 2.2, 1.25), (XM + 0.15, -0.2, 1.15), 26.0)
A2 = cam((XM - 1.6, 1.5, 0.42), (XM - 0.2, -0.3, 0.6), 22.0)               # replayed, low at the bumper: the legs folding
A2_B = cam((XM - 1.5, 1.35, 0.45), (XM - 0.2, -0.2, 0.65), 22.0)

ROWS = [
    ("A1-hit", 0, A1, A1_B, {}, (1,)),
    ("A2-legs", FIRST_CUT, A2, A2_B, {"replay": -0.004, "rate": 0.022}, (2,)),
]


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
    t = [0.0 if r[1] == 0 else float(r[1]) for r in ROWS] + [opening_end()]
    return [{"label": label, "t0": t[i], "t1": t[i + 1], "cam_a": ca, "cam_b": cb, "flags": flags, "lines": lines}
            for i, (label, _, ca, cb, flags, lines) in enumerate(ROWS)]


def frame_count(opening_only: bool = True) -> int:
    return FROZEN_FRAMES


def frame_state(f: int, segs: list[dict]) -> dict:
    t = f / FPS
    seg = next((s for s in segs if s["t0"] <= t < s["t1"]), segs[-1])
    u = min(1.0, max(0.0, (t - seg["t0"]) / (seg["t1"] - seg["t0"])))
    u = u * u * (3.0 - 2.0 * u) * 0.3 + u * 0.7
    a, b = seg["cam_a"], seg["cam_b"]
    c = {"loc": tuple(x + (y - x) * u for x, y in zip(a["loc"], b["loc"])),
         "target": tuple(x + (y - x) * u for x, y in zip(a["target"], b["target"])), "lens": a["lens"] + (b["lens"] - a["lens"]) * u,
         "fstop": a.get("fstop", 0.0), "roll": a.get("roll", 0.0)}
    fl = seg["flags"]
    sim = fl["replay"] + (t - seg["t0"]) * fl.get("rate", SLOW) if "replay" in fl else sim_t(t)
    st = {"frame": f, "film_t": t, "segment": seg["label"], "t": sim, "cam": c, "u": u, "shot_t": t - seg["t0"]}
    st.update(fl)
    return st
