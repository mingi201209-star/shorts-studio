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

# the rest of the film (lines 2-8), added after the frozen opening without touching its rows
WINDOW_Y = 2.5                                         # the cabin window Bumper looks out of (left side, over the wing)
B1 = cam(_e(0.6, 1.3, -1.15), _e(0.0, 0.0, -1.4), 30.0)                    # the lower blades' tips: faster than sound (shock fronts)
B1_B = cam(_e(0.55, 1.2, -1.12), _e(0.0, 0.0, -1.4), 30.0)
B2 = cam(_e(0.25, 1.9, 1.35), _e(-0.35, 0.0, 0.85), 35.0)                     # the hit: seven blades cut through the goose
B2_B = cam(_e(0.22, 1.8, 1.32), _e(-0.35, 0.0, 0.85), 35.0)
C1 = cam(_e(0.5, 3.4, 0.4), _e(-0.1, 0.0, 0.5), 24.0)                      # the bent blades, still turning
C1_B = cam(_e(0.45, 3.2, 0.42), _e(-0.1, 0.0, 0.5), 24.0)
C2 = cam(_e(-0.3, 4.5, 1.35), _e(-0.3, 0.0, 1.45), 85.0)                     # x-ray from the front: a tip's piece flies off, the case
C2_B = cam(_e(-0.3, 4.2, 1.36), _e(-0.3, 0.0, 1.45), 85.0)                  # stops it
D1 = cam(_e(-1.6, 2.0, 2.4), _e(-0.5, 0.0, 1.5), 35.0)                     # the Kevlar belt round the case, the piece caught
D1_B = cam(_e(-1.8, 1.7, 2.5), _e(-0.5, 0.0, 1.5), 35.0)
E1 = cam(_e(7.0, 7.0, 4.5), _e(-0.5, 7.0, -0.8), 14.0)                      # the test cell: the engine at full power, the air cannon
E1_B = cam(_e(6.8, 7.3, 4.4), _e(-0.5, 7.0, -0.8), 14.0)
E2 = cam(_e(1.6, 12.0, 1.2), _e(0.0, 0.0, 0.0), 35.0)                      # along the barrel: the bird flies at the running engine
E2_B = cam(_e(1.5, 11.6, 1.15), _e(0.0, 0.0, 0.0), 35.0)
F1 = cam(_e(2.5, 5.0, 1.2), _e(-0.2, 0.0, 0.5), 28.0)                 # inside the intake: the 8 lb bird wrecks the fan
F1_B = cam(_e(2.4, 4.8, 1.18), _e(-0.2, 0.0, 0.5), 28.0)
F2 = cam(_e(4.5, 7.0, 0.5), _e(0.0, 0.0, 0.0), 30.0)                       # running down: smoke, no fire
F2_B = cam(_e(4.3, 6.6, 0.5), _e(0.0, 0.0, 0.0), 30.0)
G1 = cam(_e(3.0, 9.0, 1.0), _e(0.0, 2.0, 0.0), 26.0)                       # a flock of small birds fired at once
G1_B = cam(_e(2.8, 8.6, 1.0), _e(0.0, 2.0, 0.0), 26.0)
G2 = cam(_e(5.5, 6.0, 0.6), _e(1.5, 0.5, 0.0), 28.0)                       # the thrust: four bars, three stay lit
G2_B = cam(_e(5.3, 5.7, 0.6), _e(1.5, 0.5, 0.0), 28.0)
H = cam((-4.4, 2.9, 1.95), (-2.95, WINDOW_Y, 1.78), 75.0)                    # Bumper at the window seat
H_B = cam((-4.3, 2.85, 1.94), (-2.95, WINDOW_Y, 1.78), 75.0)

ROWS = [
    ("A1-goose", 0.0, [(0.0, -0.160), (3.066, -0.040)], A1, A1_B, "plane", {"flock": True}, (1,)),
    ("A2-fan", None, [(0.0, -0.034), (1.6, -0.002)], A2, A2_B, "plane", {"flock": True}, (1, 2)),
    ("B1-tips", 112 / 24, [(0.0, -0.0020), (1.75, -0.0008)], B1, B1_B, "plane", {"shock": True}, (2,)),
    ("B2-slice", (2, "seven"), [(0.0, -0.0006), (3.35, 0.0090)], B2, B2_B, "plane", {"slice": True}, (2,)),
    ("C1-bend", 3, [(0.0, 0.05), (1.94, 0.15)], C1, C1_B, "plane", {"bent": True, "slice": True}, (3,)),
    ("C2-contained", (3, "piece"), [(0.0, -0.0003), (2.04, 0.0022)], C2, C2_B, "cutaway", {"xray": True, "reveal": True, "frag": True, "bent": True}, (3,)),
    ("D1-kevlar", 4, [(0.0, 0.0030), (3.19, 0.0060)], D1, D1_B, "cutaway", {"xray": True, "frag": True, "belt": True, "bent": True}, (4,)),
    ("E1-cell", 5, [(0.0, -1.6), (2.44, -0.6)], E1, E1_B, "cell", {"cannon": True}, (5,)),
    ("E2-cannon", (5, "running"), [(0.0, 0.0), (1.79, 0.13)], E2, E2_B, "cell", {"cannon": True}, (5,)),
    ("F1-goose", 6, [(0.0, 0.135), (3.5, 0.24)], F1, F1_B, "cell", {"cannon": True, "wreck": True}, (6,)),
    ("F2-no-fire", (6, "must"), [(0.0, 2.0), (1.62, 6.0)], F2, F2_B, "cell", {"wreck": True, "smoke": True}, (6,)),
    ("G1-flock", 7, [(0.0, 0.06), (1.96, 0.17)], G1, G1_B, "cell", {"flock_test": True}, (7,)),
    ("G2-thrust", (7, "it"), [(0.0, 0.2), (2.37, 2.6)], G2, G2_B, "cell", {"thrust": True}, (7,)),
    ("H-window", 8, [(0.0, 1.0), (1.0, 2.0)], H, H_B, "plane", {"window": True}, (8,)),
]
OPENING_ROWS = 2


def line1_seconds() -> float:
    w = json.loads(LINE1.read_text())["beats"][0]["words"]
    return w[-1]["end"] - w[0]["start"]


def opening_end() -> float:
    return FROZEN_FRAMES / FPS


AUDIO = Path(__file__).resolve().parents[2] / "examples/episodes/ep40-audio/audio-validation.json"


def _audio() -> dict:
    return json.loads(AUDIO.read_text())


def line_starts() -> list[float]:
    return [b["start"] for b in _audio()["beats"]]


def total_seconds() -> float:
    return _audio()["seconds"]


def _start(st) -> float:
    """None (the opening's second shot, after line 1), film seconds, a line number, or (line, word[, k]): the k-th caption cue of
    that line opening with that word."""
    if st is None:
        return round(line1_seconds() + GAP_S, 3)
    if isinstance(st, float):
        return st
    if isinstance(st, int):
        return line_starts()[st - 1]
    line, word, k = (st + (1,))[:3]
    a = _audio()
    b = a["beats"][line - 1]
    hits = [c["start"] for c in a["cues"] if b["start"] - 1e-6 <= c["start"] < b["end"] and c["text"].split()[0].strip(".,!?:").lower() == word]
    return hits[k - 1]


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
    st = {"frame": f, "film_t": t, "segment": seg["label"], "t": sim_time(seg, t), "variant": seg["variant"], "cam": c, "u": u,
          "shot_t": t - seg["t0"], "time_scale": seg["time_scale"]}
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
        problems.append(f"{secs:.1f} s long, no room for the next part's teaser in 40 s")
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
