"""EP.43 film timeline (pure data). The opening is made first (frames 0-127): EP.42's teaser shows it.

Frame 1: Orion's crew module at true size, 95 km over the Pacific off Baja California on the day Artemis I came home (NOAA-20
imagery of 11 December 2022), already wrapped in glowing plasma, its wake streaming back; on "hits" the glow flares. Held until
"air", then the heat shield up close, its Avcoat blocks glowing through the shock layer, on "twenty-five thousand miles an hour";
after the line, from behind and above: the capsule and its long glowing wake over the ocean.
Cameras are given relative to the capsule's centre (it flies toward +y; the Earth turns beneath it)."""
from __future__ import annotations

import json
from pathlib import Path

FPS = 24
LINE1 = Path(__file__).resolve().parents[2] / "examples/episodes/ep43-audio/line1/capture.json"
GAP_S = 0.12
FROZEN_FRAMES = 128                                   # 0-127: the opening as EP.42's teaser shows it


def cam(loc, target, lens, fstop=0.0, rel="capsule"):
    return {"rel": rel, "loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop}


A1 = cam((12.0, 3.0, 3.2), (0.0, -1.8, -1.4), 26.0)                  # the capsule burning in, the curved Earth below
A1_B = cam((10.8, 2.5, 2.9), (0.0, -1.8, -1.4), 26.0)
A2 = cam((4.4, 1.5, -0.3), (0.0, 0.3, -0.5), 30.0, 5.6)               # the heat shield glowing, the gas pouring round its shoulder
A2_B = cam((4.0, 1.35, -0.3), (0.0, 0.3, -0.5), 30.0, 5.6)
A3 = cam((7.0, -30.0, 9.0), (0.0, 2.0, -1.0), 30.0)                   # from behind and above: the wake over the ocean
A3_B = cam((6.5, -27.0, 8.4), (0.0, 2.0, -1.0), 30.0)

ROWS = [
    ("A1-entry", 0.0, [(0.0, 0.0), (1.0, 1.0)], A1, A1_B, "capsule", {}, (1,)),
    ("A2-shield", (1, "at"), [(0.0, 0.0), (1.0, 1.0)], A2, A2_B, "capsule", {"close": True}, (1,)),
    ("A3-wake", None, [(0.0, 0.0), (1.0, 1.0)], A3, A3_B, "capsule", {}, (1, 2)),
]
OPENING_ROWS = 3


def _words() -> list[dict]:
    return json.loads(LINE1.read_text())["beats"][0]["words"]


def line1_seconds() -> float:
    w = _words()
    return w[-1]["end"] - w[0]["start"]


def hits_at() -> float:
    """Film time of "hits" (the line starts at film time 0)."""
    w = _words()
    return next(x["start"] for x in w if x["text"].strip(".,?!").lower() == "hits") - w[0]["start"]


def opening_end() -> float:
    return FROZEN_FRAMES / FPS


def _start(st) -> float:
    """None (after line 1), film seconds, or (1, word): when that word of line 1 starts."""
    if st is None:
        return round(line1_seconds() + GAP_S, 3)
    if isinstance(st, tuple):
        w = _words()
        return round(next(x["start"] for x in w if x["text"].strip(".,?!").lower() == st[1]) - w[0]["start"], 3)
    return float(st)


def segments(opening_only: bool = True) -> list[dict]:
    rows = ROWS[:OPENING_ROWS]
    t = [_start(r[1]) for r in rows] + [opening_end()]
    out = []
    for i, (label, _, knots, ca, cb, variant, flags, lines) in enumerate(rows):
        out.append({"label": label, "t0": t[i], "t1": t[i + 1], "knots": list(knots), "cam_a": ca, "cam_b": cb, "variant": variant,
                    "flags": flags, "lines": lines})
    return out


def frame_count(opening_only: bool = True) -> int:
    return FROZEN_FRAMES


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
         "fstop": a.get("fstop", 0.0)}
    st = {"frame": f, "film_t": t, "segment": seg["label"], "t": t, "variant": seg["variant"], "cam": c, "u": u,
          "shot_t": t - seg["t0"], "time_scale": 1.0}
    st.update(seg["flags"])
    return st
