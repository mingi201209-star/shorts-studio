"""EP.39 film timeline (pure data). The opening is made first, so it can be EP.38's teaser, and its rows are frozen (frames 0-113:
EP.38's teaser line runs 4.29 s); the rest of the film is added later without touching them.

Frame 1: a supertall tower in a typhoon at night, seen near its crown: rain streaking past, storm clouds racing, a lightning bolt.
Held until line 2 starts, then inside the top floors: the giant golden ball swinging on its cables over its red dampers, Bumper
at the rail; line 2 starts on this shot. Storm time t is seconds in the steady storm (damper_motion), 1:1 with the film."""
from __future__ import annotations

import json
from pathlib import Path

FPS = 24
LINE1 = Path(__file__).resolve().parents[2] / "examples/episodes/ep39-audio/line1/capture.json"
GAP_S = 0.12
FROZEN_FRAMES = 114
LIGHTNING = (1.05, 1.30)                              # film seconds of the bolt in A1


def cam(loc, target, lens, fstop=11.0, rel="world"):
    """rel "tower": loc and target in the tower's frame (it sways)."""
    return {"rel": rel, "loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop}


A1 = cam((34.0, -78.0, 380.0), (0.0, 0.0, 450.0), 22.0)                       # outside near the crown, looking up at it in the storm
A1_B = cam((30.0, -72.0, 384.0), (0.0, 0.0, 452.0), 22.0)
A2 = cam((3.2, -8.6, 394.6), (0.0, 0.0, 396.9), 20.0, rel="tower")          # inside: the ball swinging, Bumper at the rail
A2_B = cam((2.9, -8.1, 394.6), (0.0, 0.0, 396.9), 20.0, rel="tower")

ROWS = [
    ("A1-storm", 0.0, [(0.0, 0.0), (1.0, 1.0)], A1, A1_B, "storm", {}, (1,)),
    ("A2-ball", None, [(0.0, 0.6), (1.0, 1.6)], A2, A2_B, "inside", {}, (1, 2)),
]
OPENING_ROWS = 2


def line1_seconds() -> float:
    w = json.loads(LINE1.read_text())["beats"][0]["words"]
    return w[-1]["end"] - w[0]["start"]


def opening_end() -> float:
    return FROZEN_FRAMES / FPS


def _t0(r) -> float:
    return r[1] if r[1] is not None else round(line1_seconds() + GAP_S, 3)


def segments(opening_only: bool = True) -> list[dict]:
    rows = ROWS[:OPENING_ROWS] if opening_only else ROWS
    t = [_t0(r) for r in rows] + [opening_end()]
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
    """Storm time runs 1:1 with the film from the shot's first knot (knots give the slope: one second per second)."""
    tau = film_t - seg["t0"]
    (a, sa), (b, sb) = seg["knots"][0], seg["knots"][-1]
    return sa + (sb - sa) / (b - a) * (tau - a)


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
          "lightning": LIGHTNING[0] <= t < LIGHTNING[1]}
    st.update(seg["flags"])
    return st
