"""EP.41 film timeline (pure data). The opening is made first, so it can be EP.40's teaser (owner, 2026-11-28: the teaser comes with
the first build; 2026-11-30: earlier episodes are never rebuilt), and its rows are frozen (frames 0-107: EP.40's teaser line runs
3.85 s); the rest of the film is added later without touching them.

Frame 1: an airliner cruising at night through a storm, seen from behind and above as it flies through the rain; on "lightning"
a bolt hits its nose and leaves from its tail, and the flash lights the clouds. Held until line 2 starts, then the strike again in
slow motion, close on the nose: the white-hot spot where the bolt attaches, sparks flying. Line 2 starts on that shot. Simulated
time t is seconds from the first return stroke (lightning_motion)."""
from __future__ import annotations

import json
from pathlib import Path

FPS = 24
LINE1 = Path(__file__).resolve().parents[2] / "examples/episodes/ep41-audio/line1/capture.json"
GAP_S = 0.12
FROZEN_FRAMES = 108                                   # 0-107: the opening as EP.40's teaser shows it
STRIKE_FILM_S = 1.30                                  # the first stroke, on "lightning"


def cam(loc, target, lens, fstop=11.0, rel="plane"):
    return {"rel": rel, "loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop}


A1 = cam((-26.0, -48.0, 14.0), (0.0, -6.0, 1.0), 26.0)                     # behind and above: the plane in the storm, then the bolt
A1_B = cam((-25.0, -45.0, 13.5), (0.0, -6.0, 1.0), 26.0)
A2 = cam((-4.2, 27.5, 2.6), (0.0, 22.0, 1.25), 35.0)                       # close on the nose, slow motion: where it attaches
A2_B = cam((-4.0, 27.0, 2.5), (0.0, 22.0, 1.25), 35.0)

# the rest of the film (added after the opening was frozen; it never changes frames 0-107)
PANEL = (160.0, 60.0, 90.0)                           # lightning_more.PANEL_AT
CUT = (-160.0, 60.0, 90.0)                            # lightning_more.CUT_AT
LAB = (0.0, 900.0, 60.0)                              # lightning_more.LAB_AT
LAB_TOP_Z = LAB[2] + 1.0 + 3.0 * (1 - 0.900447)       # the test panel's crown (cos 0.45)
WINDOW_Y = 2.5                                        # EP.40's window seat (bird_timeline.WINDOW_Y)


def _o(base, d):
    return tuple(a + b for a, b in zip(base, d))


B0 = cam((-7.0, 36.0, 0.2), (0.0, 22.0, 1.4), 30.0)                        # the nose from ahead and below: hit again, on "nose"
B0_B = cam((-6.0, 33.0, 0.4), (0.0, 22.0, 1.4), 30.0)
B1 = cam((-8.0, -48.0, 16.0), (-23.0, -14.0, 4.0), 26.0)                  # the left wing from behind: the bolt hits the winglet
B1_B = cam((-10.0, -46.0, 15.0), (-23.0, -14.0, 4.0), 26.0)
C1 = cam((-34.0, -4.0, 14.0), (0.0, -14.0, 1.6), 26.0)                       # the fuselage's side: the current races to the tail
C1_B = cam((-33.0, -12.0, 13.5), (0.0, -20.0, 1.6), 26.0)
C2 = cam((-15.0, -70.0, 8.0), (0.0, -52.0, 3.5), 28.0)                      # the tail: it leaves from here
C2_B = cam((-14.0, -68.0, 7.5), (0.0, -52.0, 3.5), 28.0)
D1 = cam((-13.0, 2.0, 9.0), (0.0, -9.0, 0.6), 22.0)                        # the skin as a cage, the cabin safe inside
D1_B = cam((-12.0, -4.0, 8.0), (0.0, -12.0, 0.6), 22.0)
D2 = cam((-4.6, 3.0, 1.98), (-2.95, WINDOW_Y, 1.78), 70.0)                   # Bumper at his window, the current all round it
D2_B = cam((-4.4, 2.9, 1.95), (-2.95, WINDOW_Y, 1.78), 75.0)
E1 = cam((-30.0, -28.0, 10.0), (0.0, -10.0, 1.0), 26.0)                     # a carbon-fibre airliner: black, woven
E1_B = cam((-28.0, -24.0, 9.0), (0.0, -10.0, 1.0), 26.0)
E2 = cam(_o(PANEL, (-0.7, -1.7, 1.3)), _o(PANEL, (0.5, 0.1, 0.0)), 35.0)  # the peeled ply, the copper mesh under it
E2_B = cam(_o(PANEL, (-0.3, -1.3, 1.0)), _o(PANEL, (0.55, 0.15, 0.0)), 35.0)
F1 = cam((-26.0, 4.0, 20.0), (-17.0, -6.0, 0.0), 28.0)                      # x-ray: the fuel tank inside the wing
F1_B = cam((-25.0, 2.0, 18.0), (-17.0, -6.0, 0.0), 28.0)
F2 = cam(_o(CUT, (0.6, -3.2, 0.5)), _o(CUT, (0.0, 0.0, -0.45)), 35.0)       # the cut-away: sparks outside, calm fuel inside
F2_B = cam(_o(CUT, (0.4, -2.7, 0.35)), _o(CUT, (0.0, 0.0, -0.45)), 35.0)
G1 = cam(_o(LAB, (-4.2, -6.8, 3.4)), _o(LAB, (0.0, 2.5, 2.0)), 22.0)       # the lab: panel, electrode, capacitor bank
G1_B = cam(_o(LAB, (-3.6, -6.0, 3.1)), _o(LAB, (0.0, 2.5, 2.0)), 22.0)
G2 = cam((LAB[0] - 1.3, LAB[1] - 2.6, LAB_TOP_Z + 1.0), (LAB[0], LAB[1], LAB_TOP_Z + 0.55), 35.0)   # the arc on the panel
G2_B = cam((LAB[0] - 1.0, LAB[1] - 2.2, LAB_TOP_Z + 0.9), (LAB[0], LAB[1], LAB_TOP_Z + 0.55), 35.0)
H1 = cam((-2.72, 3.75, 2.05), (-2.3, WINDOW_Y, 1.85), 22.0)                   # inside: Bumper pats his head ("my hair stood up")
H1_B = cam((-2.7, 3.6, 2.03), (-2.3, WINDOW_Y, 1.85), 22.0)
H2 = cam((-2.68, 3.25, 2.0), (-2.3, WINDOW_Y, 1.86), 28.0)                 # close: the bald yellow head ("I don't have hair")
H2_B = cam((-2.66, 3.15, 1.99), (-2.3, WINDOW_Y, 1.86), 28.0)

ROWS = [
    ("A1-storm", 0.0, [(0.0, -STRIKE_FILM_S), (1.0, 1.0 - STRIKE_FILM_S)], A1, A1_B, "plane", {}, (1,)),
    ("A2-nose", None, [(0.0, 0.0), (1.61, 0.40)], A2, A2_B, "plane", {"slow": True}, (1, 2)),
    ("B0-nose", FROZEN_FRAMES / FPS, [(0.0, -1.68), (2.33, 0.65)], B0, B0_B, "plane", {}, (2,)),
    ("B1-wingtip", (2, "or"), [(0.0, -0.30), (1.0, 0.70)], B1, B1_B, "plane", {"wing_bolt": True}, (2,)),
    ("C1-current", 3, [(0.0, 0.0), (1.5, 0.42)], C1, C1_B, "plane", {"slow": True, "beads": True}, (3,)),
    ("C2-tail", (3, "skin"), [(0.0, 0.0), (1.56, 0.42)], C2, C2_B, "plane", {"slow": True, "beads": True}, (3,)),
    ("D1-cage", 4, [(0.0, 0.0), (2.1, 0.42)], D1, D1_B, "plane", {"slow": True, "beads": True, "cage": True}, (4,)),
    ("D2-people", (4, "so"), [(0.0, 0.0), (2.55, 0.42)], D2, D2_B, "plane", {"slow": True, "beads": True, "window": True}, (4,)),
    ("E1-carbon", 5, [(0.0, -0.30), (1.32, 1.02)], E1, E1_B, "plane", {"carbon": True}, (5,)),
    ("E2-mesh", (5, "hide"), [(0.0, 0.0), (3.26, 0.42)], E2, E2_B, "panel", {"slow": True}, (5,)),
    ("F1-tank", 6, [(0.0, 0.0), (1.56, 0.42)], F1, F1_B, "plane", {"slow": True, "wing_bolt": True, "xray": True}, (6,)),
    ("F2-sealed", (6, "not"), [(0.0, 0.0), (2.79, 0.42)], F2, F2_B, "cut", {"slow": True}, (6,)),
    ("G1-lab", 7, [(0.0, -0.60), (1.8, 1.20)], G1, G1_B, "lab", {}, (7,)),
    ("G2-arc", (7, "with"), [(0.0, 0.0), (2.4, 0.42)], G2, G2_B, "lab", {"slow": True}, (7,)),
    ("H1-hair", 8, [(0.0, -0.20), (1.43, 1.23)], H1, H1_B, "plane", {"window": True, "hair": True}, (8,)),
    ("H2-bald", (8, "i"), [(0.0, -0.10), (1.09, 0.99)], H2, H2_B, "plane", {"window": True, "bald": True}, (8,)),
]
OPENING_ROWS = 2


def line1_seconds() -> float:
    w = json.loads(LINE1.read_text())["beats"][0]["words"]
    return w[-1]["end"] - w[0]["start"]


def opening_end() -> float:
    return FROZEN_FRAMES / FPS


AUDIO = Path(__file__).resolve().parents[2] / "examples/episodes/ep41-audio/audio-validation.json"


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
    opening_only = opening_only or not AUDIO.exists()          # until the rest of the film's narration is recorded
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
    return FROZEN_FRAMES if opening_only or not AUDIO.exists() else int(round(total_seconds() * FPS))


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
