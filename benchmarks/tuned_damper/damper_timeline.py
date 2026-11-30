"""EP.39 film timeline (pure data). The opening is made first, so it can be EP.38's teaser, and its rows are frozen (frames 0-113:
EP.38's teaser line runs 4.29 s); the rest of the film is added later without touching them.

Frame 1: a supertall tower in a typhoon at night, seen near its crown: rain streaking past, storm clouds racing, a lightning bolt.
Held until line 2 starts, then inside the top floors: the giant golden ball swinging on its cables over its red dampers, Bumper
at the rail; line 2 starts on this shot. Storm time t is seconds in the steady storm (damper_motion), 1:1 with the film.

The rest of the film (lines 2-8) was added after the frozen opening without touching its rows: the ball on a giant balance against a
heap of three hundred cars, the cables measured, the crown in x-ray swaying with the ball, the wind's shove, the ball lagging, the
cables' tug, the dampers pumping and heating up, a ghost of the tower without the ball swaying wider, an office upstairs where
nobody spills a drop, the typhoon of 2015, the ball's three-foot swing over a marker, and Bumper, who was not allowed to ride it.
Outside shots exaggerate the tower's sway (SWAY_X times; the real top moves centimetres), and say so in their frame records."""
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

# the rest of the film (lines 2-8), added after the frozen opening without touching its rows
SWAY_X = 250.0                                         # outside shots: the tower's sway shown 250 x (6 cm at the top becomes 15 m;
                                                       # 60 x in the close x-ray, 400 x beside the ghost)
SC = (0.0, -1500.0, 0.0)                               # the balance stands on open ground south of the river, the tower behind it


def _s(x, y, z):
    return (SC[0] + x, SC[1] + y, SC[2] + z)


B1 = cam(_s(-2.0, -32.0, 3.5), _s(2.0, 0.0, 15.0), 22.0)                     # the ball on a giant balance against 300 cars
B1_B = cam(_s(-2.3, -30.5, 3.5), _s(2.0, 0.0, 15.0), 22.0)
C1 = cam((7.5, -8.0, 403.0), (0.3, 0.0, 403.6), 26.0, rel="tower")            # side on: a cable measured top to bottom
C1_B = cam((7.2, -7.6, 403.0), (0.3, 0.0, 403.6), 26.0, rel="tower")
C2 = cam((0.0, -26.0, 400.5), (0.0, 0.0, 401.0), 24.0)                      # x-ray: the crown sways and the ball swings in time
C2_B = cam((0.0, -24.5, 400.5), (0.0, 0.0, 401.0), 24.0)
D1 = cam((-70.0, -150.0, 300.0), (0.0, 0.0, 420.0), 24.0)                    # the gust shoves the tower (an arrow, rain sideways)
D1_B = cam((-66.0, -144.0, 302.0), (0.0, 0.0, 420.0), 24.0)
D2 = cam((0.0, -13.5, 394.8), (0.0, 0.0, 396.4), 24.0, rel="tower")           # side on: the ball lags behind
D2_B = cam((0.0, -12.8, 394.8), (0.0, 0.0, 396.4), 24.0, rel="tower")
D3 = cam((5.0, -8.5, 404.0), (0.0, 0.0, 407.5), 22.0, rel="tower")            # the cables tug the frame: the red arrow
D3_B = cam((4.7, -8.0, 404.2), (0.0, 0.0, 407.6), 22.0, rel="tower")
E1 = cam((3.0, -5.6, 392.75), (0.0, 0.0, 393.6), 18.0, rel="tower")           # low among the eight dampers, pumping
E1_B = cam((2.7, -5.2, 392.75), (0.0, 0.0, 393.6), 18.0, rel="tower")
E2 = cam((2.4, -6.4, 393.3), (0.4, -2.6, 392.9), 24.0, rel="tower")            # closer, as a thermal camera sees it: they heat up
E2_B = cam((2.2, -6.0, 393.25), (0.4, -2.6, 392.9), 24.0, rel="tower")
F1 = cam((0.0, -200.0, 400.0), (0.0, 0.0, 420.0), 35.0)                      # the tower and its ghost (no ball) swaying wider
F1_B = cam((0.0, -192.0, 400.0), (0.0, 0.0, 420.0), 35.0)
F2 = cam((0.47, -9.88, 369.885), (-0.99, -17.65, 369.95), 50.0, rel="tower")  # the office upstairs, low on the front desk: a full
F2_B = cam((0.46, -9.95, 369.885), (-0.99, -17.65, 369.95), 50.0, rel="tower") # glass of water, not a drop spilled, people at work
G1 = cam((50.0, -170.0, 240.0), (0.0, 0.0, 400.0), 24.0)                     # 2015: the typhoon, lightning, the tower swaying
G1_B = cam((47.0, -163.0, 243.0), (0.0, 0.0, 400.0), 24.0)
G2 = cam((3.6, 9.8, 400.2), (0.4, 2.2, 394.6), 24.0, rel="tower")             # from above behind the ball: its full metre (3.3 ft)
G2_B = cam((3.4, 9.4, 399.9), (0.4, 2.2, 394.6), 24.0, rel="tower")           # over a floor marker
H = cam((3.8, -9.4, 395.2), (0.9, -3.2, 394.4), 28.0, rel="tower")            # over the rail: Bumper, the ball behind him: not allowed
H_B = cam((3.65, -9.1, 395.1), (0.9, -3.2, 394.4), 28.0, rel="tower")          # to ride it

ROWS = [
    ("A1-storm", 0.0, [(0.0, 0.0), (1.0, 1.0)], A1, A1_B, "storm", {}, (1,)),
    ("A2-ball", None, [(0.0, 0.6), (1.0, 1.6)], A2, A2_B, "inside", {}, (1, 2)),
    ("B1-cars", 4.75, [(0.0, 0.0), (1.0, 1.0)], B1, B1_B, "scale", {"scale": True}, (2,)),
    ("C1-cables", 3, [(0.0, 3.0), (1.0, 4.0)], C1, C1_B, "inside", {"measure": True}, (3,)),
    ("C2-in-time", (3, "swings"), [(0.0, 5.2), (1.0, 6.2)], C2, C2_B, "storm", {"xray": True, "reveal": True, "sway": 60.0}, (3,)),
    ("D1-wind", 4, [(0.0, 0.0), (1.0, 1.0)], D1, D1_B, "storm", {"sway": SWAY_X, "gust": True}, (4,)),
    ("D2-lags", (4, "the"), [(0.0, 1.6), (1.0, 2.6)], D2, D2_B, "inside", {}, (4,)),
    ("D3-tug", (4, "cables"), [(0.0, 3.6), (1.0, 4.6)], D3, D3_B, "inside", {"pull": True}, (4,)),
    ("E1-dampers", 5, [(0.0, 5.0), (1.0, 6.0)], E1, E1_B, "inside", {}, (5,)),
    ("E2-heat", (5, "turn"), [(0.0, 7.0), (1.0, 8.0)], E2, E2_B, "inside", {"xray": True, "thermal": True}, (5,)),
    ("F1-third", 6, [(0.0, 0.5), (1.0, 1.5)], F1, F1_B, "storm", {"sway": 400.0, "ghost": True}, (6,)),
    ("F2-seasick", (6, "people"), [(0.0, 3.0), (1.0, 4.0)], F2, F2_B, "office", {"office": True}, (6,)),
    ("G1-typhoon", 7, [(0.0, 0.2), (1.0, 1.2)], G1, G1_B, "storm", {"sway": SWAY_X, "bolts": ((0.35, 0.6), (1.9, 2.05))}, (7,)),
    ("G2-three-feet", (7, "real"), [(0.0, 2.2), (1.0, 3.2)], G2, G2_B, "inside", {"marker": True}, (7,)),
    ("H-not-allowed", 8, [(0.0, 4.0), (1.0, 5.0)], H, H_B, "inside", {"shrug": True}, (8,)),
]
OPENING_ROWS = 2


def line1_seconds() -> float:
    w = json.loads(LINE1.read_text())["beats"][0]["words"]
    return w[-1]["end"] - w[0]["start"]


def opening_end() -> float:
    return FROZEN_FRAMES / FPS


AUDIO = Path(__file__).resolve().parents[2] / "examples/episodes/ep39-audio/audio-validation.json"


def _audio() -> dict:
    return json.loads(AUDIO.read_text())


def line_starts() -> list[float]:
    return [b["start"] for b in _audio()["beats"]]


def total_seconds() -> float:
    return _audio()["seconds"]


def _t0(r) -> float:
    return r[1] if r[1] is not None else round(line1_seconds() + GAP_S, 3)


def _start(st) -> float:
    """A row's start: None (the opening's second shot, after line 1), film seconds, a line number, or (line, word[, k]): the k-th
    caption cue of that line opening with that word."""
    if st is None or isinstance(st, float):
        return _t0((None, st))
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
        out.append(seg)
    return out


def frame_count(opening_only: bool = False) -> int:
    return FROZEN_FRAMES if opening_only else int(round(total_seconds() * FPS))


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
    st["shot_t"] = t - seg["t0"]
    if "bolts" in seg["flags"]:                        # later storm shots: their own flashes, in seconds from the cut
        st["lightning"] = any(a <= t - seg["t0"] < b for a, b in seg["flags"]["bolts"])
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
