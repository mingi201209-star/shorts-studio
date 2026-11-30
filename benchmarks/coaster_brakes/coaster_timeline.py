"""EP.38 film timeline (pure data). The opening is made first, so it can be EP.37's teaser (owner, 2026-11-28: the teaser comes
with the first build; 2026-11-30: earlier episodes are never rebuilt), and its rows are frozen; the rest of the film is added later
without touching them.

Frame 1: a coaster train full of crash-test dummies, arms up, Bumper in the front row, already diving off the last drop at 60 mph
toward the camera; the park's lamps go out as it passes (line 1: "...when the power goes out?"). Held until 3.0 s, then a close
look at a copper fin sliding between the magnet rows, which line 2 starts on (frames 0-107 are frozen: EP.37's teaser runs past
line 1). Simulated time t is seconds after the first fin meets the first magnets (coaster_motion)."""
from __future__ import annotations

import json
from pathlib import Path

FPS = 24
LINE1 = Path(__file__).resolve().parents[2] / "examples/episodes/ep38-audio/line1/capture.json"
GAP_S = 0.12
FROZEN_FRAMES = 108                                   # 0-107: the opening as EP.37's teaser shows it
POWER_OFF_T = -0.55                                   # sim time the park's lamps go out


def cam(loc, target, lens, fstop=11.0, rel="world"):
    """rel "train": loc and target in the lead car's frame (x across, y forward, z up from the rail tops), riding with it."""
    return {"rel": rel, "loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop}


A1 = cam((0.45, 2.75, 2.35), (-0.1, -1.1, 0.85), 18.0, fstop=16.0, rel="train")   # riding just ahead of the lead car, looking back:
A1_B = cam((0.35, 2.55, 2.25), (-0.1, -1.3, 0.85), 18.0, fstop=16.0, rel="train")  # Bumper and the riders, arms up, down the drop
A2 = cam((1.7, 4.6, 2.62), (0.0, 0.1, 2.38), 34.0, fstop=16.0)          # low by the magnet row: a fin slides in between the magnets
A2_B = cam((1.65, 4.75, 2.6), (0.0, 0.5, 2.38), 34.0, fstop=16.0)

ROWS = [
    ("A1-dive", 0.0, [(0.0, -0.95), (3.0, -0.12)], A1, A1_B, "train", {}, (1,)),
    ("A2-fin", 3.0, [(0.0, -0.10), (1.5, 0.18)], A2, A2_B, "train", {"fin": True}, (1, 2)),
]
OPENING_ROWS = 2


def line1_seconds() -> float:
    w = json.loads(LINE1.read_text())["beats"][0]["words"]
    return w[-1]["end"] - w[0]["start"]


def opening_end() -> float:
    return FROZEN_FRAMES / FPS


def segments(opening_only: bool = True) -> list[dict]:
    rows = ROWS[:OPENING_ROWS] if opening_only else ROWS
    t = [r[1] for r in rows] + [opening_end()]
    out = []
    for i, (label, _, knots, ca, cb, variant, flags, lines) in enumerate(rows):
        seg = {"label": label, "t0": t[i], "t1": t[i + 1], "knots": list(knots), "cam_a": ca, "cam_b": cb, "variant": variant,
               "flags": flags, "lines": lines}
        seg["sim0"], seg["sim1"] = sim_time(seg, t[i]), sim_time(seg, t[i + 1] - 1e-6)
        out.append(seg)
    return out


def frame_count() -> int:
    return FROZEN_FRAMES


def sim_time(seg: dict, film_t: float) -> float:
    tau = film_t - seg["t0"]
    k = seg["knots"]
    if tau <= k[0][0]:
        return k[0][1]
    for (a, sa), (b, sb) in zip(k[:-1], k[1:]):
        if tau <= b:
            return sa + (sb - sa) * (tau - a) / (b - a)
    (a, sa), (b, sb) = k[-2], k[-1]
    return sb + (sb - sa) / (b - a) * (tau - b)


def _smooth(u):
    return 0.5 * u + 0.5 * u * u * (3 - 2 * u)


def frame_state(f: int, segs: list[dict]) -> dict:
    t = f / FPS
    seg = next((s for s in segs if s["t0"] <= t < s["t1"]), segs[-1])
    u = min(1.0, max(0.0, (t - seg["t0"]) / (seg["t1"] - seg["t0"])))
    uc = _smooth(u)
    a, b = seg["cam_a"], seg["cam_b"]
    c = {"rel": a["rel"], "loc": tuple(x + (y - x) * uc for x, y in zip(a["loc"], b["loc"])),
         "target": tuple(x + (y - x) * uc for x, y in zip(a["target"], b["target"])), "lens": a["lens"] + (b["lens"] - a["lens"]) * uc,
         "fstop": a.get("fstop", 8.0)}
    st = {"frame": f, "film_t": t, "segment": seg["label"], "t": sim_time(seg, t), "variant": seg["variant"], "cam": c, "u": u}
    st.update(seg["flags"])
    return st
