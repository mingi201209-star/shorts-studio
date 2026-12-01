"""EP.40 film timeline (pure data). The opening is made first, so it can be EP.39's teaser (owner, 2026-11-28: the teaser comes with
the first build; 2026-11-30: earlier episodes are never rebuilt), and its rows are frozen (frames 0-111: EP.39's teaser line runs
4.13 s); the rest of the film is added later without touching them.

Frame 1: an airliner climbing out at full power, seen from just ahead of its left engine through a long lens: a Canada goose, its
back to us, flies straight at the engine's intake, its flock scattering past (all in slow motion). Held until line 2 starts, then
inside the intake: the fan's 22 blades turning (slow enough to see) and the goose coming in at them, a hair before it hits. Line 2
starts on that shot. Simulated time t is seconds from the moment the goose reaches the fan's face (bird_motion)."""
from __future__ import annotations

import json
from pathlib import Path

from benchmarks.bird_strike import bird_motion as m

FPS = 24
LINE1 = Path(__file__).resolve().parents[2] / "examples/episodes/ep40-audio/line1/capture.json"
GAP_S = 0.12
FROZEN_FRAMES = 112                                   # 0-111: the opening as EP.39's teaser shows it


def _e(x, y, z):
    """A point in the left engine's frame (its fan face's centre), in the plane's frame."""
    return (m.ENGINE[0] + x, m.ENGINE[1] + y, m.ENGINE[2] + z)


def cam(loc, target, lens, fstop=11.0, rel="plane"):
    return {"rel": rel, "loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop}


A1 = cam(_e(-0.6, 30.0, 7.5), _e(0.0, 0.0, 0.2), 100.0)                   # a long lens from ahead and above: the goose's back and
A1_B = cam(_e(-0.55, 28.6, 7.15), _e(0.0, 0.0, 0.2), 100.0)                # spread wings as it flies at the intake
A2 = cam(_e(0.85, 2.2, -0.75), _e(-0.25, 0.0, 0.45), 20.0)                 # inside the intake, low: the fan turning, then the goose
A2_B = cam(_e(0.82, 2.1, -0.72), _e(-0.25, 0.0, 0.45), 20.0)               # sweeping in past us at the upper blades

ROWS = [
    ("A1-goose", 0.0, [(0.0, -0.160), (3.066, -0.040)], A1, A1_B, "plane", {"flock": True}, (1,)),
    ("A2-fan", None, [(0.0, -0.034), (1.6, -0.002)], A2, A2_B, "plane", {"flock": True}, (1, 2)),
]
OPENING_ROWS = 2


def line1_seconds() -> float:
    w = json.loads(LINE1.read_text())["beats"][0]["words"]
    return w[-1]["end"] - w[0]["start"]


def opening_end() -> float:
    return FROZEN_FRAMES / FPS


def _start(st) -> float:
    if st is None:
        return round(line1_seconds() + GAP_S, 3)
    return float(st)


def segments(opening_only: bool = True) -> list[dict]:
    rows = ROWS[:OPENING_ROWS] if opening_only else ROWS
    t = [_start(r[1]) for r in rows] + [opening_end()]
    out = []
    for i, (label, _, knots, ca, cb, variant, flags, lines) in enumerate(rows):
        seg = {"label": label, "t0": t[i], "t1": t[i + 1], "knots": list(knots), "cam_a": ca, "cam_b": cb, "variant": variant,
               "flags": flags, "lines": lines}
        seg["sim0"], seg["sim1"] = sim_time(seg, t[i]), sim_time(seg, t[i + 1] - 1e-6)
        seg["time_scale"] = round((seg["sim1"] - seg["sim0"]) / (t[i + 1] - t[i]), 6)
        out.append(seg)
    return out


def frame_count(opening_only: bool = True) -> int:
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
    st = {"frame": f, "film_t": t, "segment": seg["label"], "t": sim_time(seg, t), "variant": seg["variant"], "cam": c, "u": u,
          "shot_t": t - seg["t0"], "time_scale": seg["time_scale"]}
    st.update(seg["flags"])
    return st
