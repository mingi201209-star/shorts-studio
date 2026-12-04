"""EP.51 film timeline: the opening (pure data). The opening is made first (frames 0-175): EP.50's teaser shows it.

Frame 0 (the owner's rules: the crash on screen from the first frame; the first 0.4 s is the crash's own sound, then the voice): from
in front and to the left, low, a silver car's front-left corner already buried in a tree trunk, in deep slow motion, held through the
whole first line ("Hit a tree with one corner, and your car's crash rails miss it."); on "crash rails" the body turns see-through and
the two crash rails show (orange), passing inside the trunk. Line 2 ("So the wheel gets shoved back, toward your feet."): from the
driver's side, see-through, replayed: the trunk reaching the front wheel and shoving it back into the footwell, at Bumper's feet.
Simulated time t is seconds from the bumper's first touch (overlap_motion.py, the "old" car)."""
from __future__ import annotations

import json
from pathlib import Path

FPS = 24
AUDIO_DIR = Path(__file__).resolve().parents[2] / "examples/episodes/ep51-audio"
GAP_S = 0.06
LEAD_S = 0.06
FROZEN_FRAMES = 176                                   # 0-175: the opening as EP.50's teaser shows it (to line 3's start)
SLOW = 0.008
SIM0 = 0.008                                          # frame 0: the corner already in the trunk
OX, OY = 1.0, 0.0                                     # the model's frame placed in the field, the trunk at (OX, OY)
FIRST_CUT = 3.4                                       # the opening shot held to here (line 2 starts at 3.46 s)
GHOST_IN = (2.0, 2.5)                                 # on "crash rails": the body turns see-through


def cam(loc, target, lens, fstop=0.0, roll=0.0):
    return {"loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop, "roll": roll}


# world: the trunk at (OX, OY); the car drives +y with its centre line about 0.6 m to the trunk's right (+x)
A1 = cam((OX + 2.3, OY + 2.2, 1.3), (OX + 0.35, OY - 0.55, 0.62), 26.0)     # ahead and to the right: the corner buried in the trunk
A1_B = cam((OX + 2.0, OY + 2.0, 2.3), (OX + 0.45, OY - 0.7, 0.4), 26.0)     # rising to look down on the rails as the body clears
A2 = cam((OX - 1.7, OY - 1.7, 1.05), (OX + 0.45, OY - 0.35, 0.6), 30.0)      # the driver's side from behind, see-through: the wheel
A2_B = cam((OX - 1.55, OY - 1.6, 1.0), (OX + 0.45, OY - 0.45, 0.6), 30.0)      # shoved back, the trunk ahead of it

ROWS = [
    ("A1-corner", 0, A1, A1_B, {"ghost_in": GHOST_IN}, (1,)),
    ("A2-wheel", FIRST_CUT, A2, A2_B, {"replay": 0.018, "rate": 0.016, "ghost": 1.0, "seat": True}, (2,)),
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
    fl = seg["flags"]
    if "ghost_in" in fl:                                   # the camera rises with the see-through
        g0, g1 = fl["ghost_in"]
        g = min(1.0, max(0.0, (t - g0) / (g1 - g0)))
        uc = g * g * (3.0 - 2.0 * g)
    else:
        g, uc = fl.get("ghost", 0.0), u
    c = {"loc": tuple(x + (y - x) * uc for x, y in zip(a["loc"], b["loc"])),
         "target": tuple(x + (y - x) * uc for x, y in zip(a["target"], b["target"])), "lens": a["lens"] + (b["lens"] - a["lens"]) * uc,
         "fstop": a.get("fstop", 0.0), "roll": a.get("roll", 0.0)}
    sim = fl["replay"] + (t - seg["t0"]) * fl.get("rate", SLOW) if "replay" in fl else sim_t(t)
    st = {"frame": f, "film_t": t, "segment": seg["label"], "t": sim, "cam": c, "u": u, "shot_t": t - seg["t0"], "ghost": round(g, 4),
          "kind": "old", "seat": bool(fl.get("seat"))}
    return st
