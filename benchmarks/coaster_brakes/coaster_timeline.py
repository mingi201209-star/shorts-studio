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

# the rest of the film (lines 2-8), added after the frozen opening without touching its rows
B1 = cam((1.7, 0.4, -0.45), (0.0, -0.6, -0.62), 24.0, rel="train")             # x-ray beside the lead car's fin: fins between magnets
B1_B = cam((1.55, 0.1, -0.45), (0.0, -0.6, -0.62), 24.0, rel="train")
C1 = cam((0.62, 0.55, -0.5), (0.0, 0.0, -0.62), 30.0, rel="train")             # close on the fin: the eddy currents swirl
C1_B = cam((0.56, 0.45, -0.52), (0.0, 0.0, -0.62), 30.0, rel="train")
C2 = cam((1.15, 0.6, -0.35), (0.0, -0.7, -0.62), 26.0, rel="train")            # ... and push back (the arrow)
C2_B = cam((1.1, 0.4, -0.37), (0.0, -0.7, -0.62), 26.0, rel="train")
D1 = cam((7.5, 2.0, 3.6), (0.0, -3.0, 3.2), 24.0, rel="follow")                # tracking beside the train as it slows
D1_B = cam((7.2, 1.0, 3.5), (0.0, -3.5, 3.2), 24.0, rel="follow")
D2 = cam((0.45, 2.75, 2.35), (-0.1, -1.1, 0.85), 18.0, fstop=16.0, rel="train")   # the riders lean gently forward
D2_B = cam((0.4, 2.6, 2.3), (-0.1, -1.2, 0.85), 18.0, fstop=16.0, rel="train")
E1 = cam((5.0, 44.0, 5.0), (0.0, 53.0, 3.4), 22.0)                              # the park's lamps dark, the train braking anyway
E1_B = cam((4.8, 45.0, 4.9), (0.0, 54.0, 3.4), 22.0)
E2 = cam((0.0, 30.0, 2.33), (0.0, 25.0, 2.3), 50.0, fstop=22.0)                # in the magnet slot, looking at the oncoming fin:
E2_B = cam((0.0, 30.0, 2.33), (0.0, 25.0, 2.3), 52.0, fstop=22.0)              # light through the gaps either side, no contact
F = cam((7.0, 22.0, 24.0), (0.0, 27.0, 3.0), 24.0)                              # overhead: the brake run marked every ten feet
F_B = cam((6.5, 23.0, 23.0), (0.0, 28.0, 3.0), 24.0)
G1 = cam((-3.6, 55.0, 4.4), (0.0, 64.0, 3.4), 22.0)                             # the platform: the train rolls in under the canopy
G1_B = cam((-3.5, 56.0, 4.3), (0.0, 64.5, 3.4), 22.0)
G2 = cam((1.0, 63.2, 2.55), (0.0, 64.9, 2.4), 36.0)                             # the station's tyres squeeze the fin
G2_B = cam((0.95, 63.4, 2.55), (0.0, 64.9, 2.4), 36.0)
H = cam((0.15, 2.25, 1.95), (-0.36, 0.5, 1.4), 24.0, rel="train")             # Bumper in the front row: thumbs up
H_B = cam((0.12, 2.05, 1.9), (-0.36, 0.5, 1.4), 24.0, rel="train")

ROWS = [
    ("A1-dive", 0.0, [(0.0, -0.95), (3.0, -0.12)], A1, A1_B, "train", {}, (1,)),
    ("A2-fin", 3.0, [(0.0, -0.10), (1.5, 0.18)], A2, A2_B, "train", {"fin": True}, (1, 2)),
    ("B1-fins-xray", 4.5, [(0.0, 0.25), (3.53, 1.0)], B1, B1_B, "train", {"xray": True, "reveal": True}, (2,)),
    ("C1-eddies", 3, [(0.0, 1.0), (3.62, 1.45)], C1, C1_B, "train", {"xray": True, "eddy": True}, (3,)),
    ("C2-push", (3, "they"), [(0.0, 1.45), (1.08, 1.6)], C2, C2_B, "train", {"xray": True, "eddy": True, "arrow": True}, (3,)),
    ("D1-slows", 4, [(0.0, 1.6), (2.62, 3.4)], D1, D1_B, "train", {}, (4,)),
    ("D2-smooth", (4, "the", 2), [(0.0, 3.4), (2.18, 4.2)], D2, D2_B, "train", {}, (4,)),
    ("E1-no-power", 5, [(0.0, 4.2), (2.47, 4.9)], E1, E1_B, "train", {}, (5,)),
    ("E2-no-contact", (5, "and"), [(0.0, 1.18), (1.63, 1.33)], E2, E2_B, "train", {}, (5,)),
    ("F-ten-feet", 6, [(0.0, 0.0), (4.45, 5.9)], F, F_B, "train", {"marker": True}, (6,)),
    ("G1-station", 7, [(0.0, 5.75), (3.35, 6.6)], G1, G1_B, "train", {}, (7,)),
    ("G2-tyres", (7, "at"), [(0.0, 6.6), (2.76, 7.4)], G2, G2_B, "train", {}, (7,)),
    ("H-front-row", 8, [(0.0, 7.4), (2.8, 9.4)], H, H_B, "train", {"thumbs": True}, (8,)),
]
OPENING_ROWS = 2


def line1_seconds() -> float:
    w = json.loads(LINE1.read_text())["beats"][0]["words"]
    return w[-1]["end"] - w[0]["start"]


AUDIO = Path(__file__).resolve().parents[2] / "examples/episodes/ep38-audio/audio-validation.json"


def _audio() -> dict:
    return json.loads(AUDIO.read_text())


def line_starts() -> list[float]:
    return [b["start"] for b in _audio()["beats"]]


def total_seconds() -> float:
    return _audio()["seconds"]


def _start(st) -> float:
    """A row's start: film seconds (the frozen opening), a line number, or (line, word[, k]): the k-th cue opening with that word."""
    if isinstance(st, float):
        return st
    if isinstance(st, int):
        return line_starts()[st - 1]
    line, word, k = (st + (1,))[:3]
    a = _audio()
    b = a["beats"][line - 1]
    hits = [c["start"] for c in a["cues"] if b["start"] - 1e-6 <= c["start"] < b["end"] and c["text"].split()[0].strip(".,!?:").lower() == word]
    return hits[k - 1]


def opening_end() -> float:
    return FROZEN_FRAMES / FPS


def segments(opening_only: bool = False) -> list[dict]:
    rows = ROWS[:OPENING_ROWS] if opening_only else ROWS
    t = [_start(r[1]) for r in rows] + [opening_end() if opening_only else total_seconds()]
    out = []
    for i, (label, _, knots, ca, cb, variant, flags, lines) in enumerate(rows):
        seg = {"label": label, "t0": t[i], "t1": t[i + 1], "knots": list(knots), "cam_a": ca, "cam_b": cb, "variant": variant,
               "flags": flags, "lines": lines}
        seg["sim0"], seg["sim1"] = sim_time(seg, t[i]), sim_time(seg, t[i + 1] - 1e-6)
        seg["time_scale"] = round((seg["sim1"] - seg["sim0"]) / (t[i + 1] - t[i]), 6)
        out.append(seg)
    return out


def frame_count(opening_only: bool = False) -> int:
    return FROZEN_FRAMES if opening_only else int(round(total_seconds() * FPS))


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


def pace(segs: list[dict]) -> dict:
    from benchmarks.hook_gate import opening_rule
    a = _audio()
    words = sum(len(b["narration_en"].split()) for b in a["beats"])
    secs = total_seconds()
    wpm = 60 * words / a["seconds"]
    cuts = 60 * len(segs) / secs
    problems = opening_rule(segs, line_starts()[1])
    if cuts < 18:
        problems.append(f"{cuts:.0f} cuts a minute (rule: at least 18)")
    if not 160 <= wpm <= 200:
        problems.append(f"narration at {wpm:.0f} words a minute (rule: 160-200)")
    if secs > 35.3:
        problems.append(f"{secs:.1f} s long, no room for the 4.75 s teaser in 40 s")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "first_cut_s": round(segs[1]["t0"], 2), "cuts_per_min": round(cuts, 1),
            "wpm": round(wpm), "seconds": secs}


def scene_alignment(segs: list[dict]) -> dict:
    problems, rows = [], []
    for k, st in enumerate(line_starts(), 1):
        seg = next((s for s in segs if s["t0"] <= st + 0.05 < s["t1"]), None)
        rows.append({"line": k, "cue_s": round(st, 2), "segment": seg["label"] if seg else None})
        if seg is None or k not in seg["lines"]:
            problems.append(f"line {k} at {st:.2f}s shows {seg['label'] if seg else 'nothing'}")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "lines": rows}
