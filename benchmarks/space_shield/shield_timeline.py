"""EP.42 film timeline (pure data), photoreal remake (owner, 2026-12-01: "존나 사실성 있게"; the opening is remade and EP.41's
teaser tail rebuilt from it, before either is uploaded). The opening's rows (frames 0-123) are what EP.41's teaser shows.

Frame 1: the whole International Space Station (NASA's model) in sunlight 420 km over the Earth (NASA imagery); a glint of junk
streaks in and, on "hits", strikes a module with a flash (slowed 250 times so it can be seen). Held until line 2 starts, then the
hit again in extreme slow motion at a stuffed Whipple shield cut away at true thickness. Every shot after that shows what its line
says. Cameras are given relative to a set's anchor ("rel"), which the renderer resolves. Simulated time t: see each row."""
from __future__ import annotations

import json
from pathlib import Path

FPS = 24
LINE1 = Path(__file__).resolve().parents[2] / "examples/episodes/ep42-audio/line1/capture.json"
GAP_S = 0.12
FROZEN_FRAMES = 124                                   # 0-123: the opening as EP.41's teaser shows it
HIT_FILM_S = 1.80                                     # the hit, on "hits"
WIDE_SLOW = 0.004                                     # the wide shot runs at 1/250 speed (the chip at 10 km/s crosses 40 m a second)


def cam(loc, target, lens, fstop=0.0, rel="iss"):
    return {"rel": rel, "loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop}


A1 = cam((-48.0, -16.0, 16.0), (0.0, 2.0, -5.0), 26.0, rel="iss")               # the station over the Earth, junk streaking in
A1_B = cam((-45.0, -14.0, 15.0), (0.0, 2.0, -5.0), 26.0, rel="iss")
A2 = cam((0.05, -0.42, 0.07), (0.06, 0.0, 0.0), 40.0, 4.0, rel="whipple")       # the shield cut away, extreme slow motion
A2_B = cam((0.055, -0.38, 0.065), (0.06, 0.0, 0.0), 40.0, 4.0, rel="whipple")
B1 = cam((-0.16, -0.03, 0.035), (0.0, 0.0, 0.0), 50.0, 5.6, rel="bullet")          # a paint fleck and a bullet, side by side
B1_B = cam((-0.15, -0.02, 0.03), (0.0, 0.0, 0.0), 50.0, 5.6, rel="bullet")
C1 = cam((7.0, -8.5, 2.6), (0.0, -3.2, 0.0), 30.0, rel="columbus")             # Columbus: its walls wear shield panels
C1_B = cam((6.0, -7.2, 2.2), (0.3, -3.2, 0.0), 30.0, rel="columbus")
C2 = cam((1.3, -1.1, 0.12), (0.2, -0.2, -0.03), 30.0, 5.6, rel="panel")     # one panel lifted: the gap to the hull
C2_B = cam((1.15, -0.95, 0.1), (0.2, -0.2, -0.03), 30.0, 5.6, rel="panel")
D1 = cam((-0.30, -0.24, 0.12), (0.0, 0.03, 0.0), 50.0, 4.0, rel="whipple")      # the junk punches the bumper
D1_B = cam((-0.27, -0.22, 0.11), (0.0, 0.03, 0.0), 50.0, 4.0, rel="whipple")
D2 = cam((0.03, -0.26, 0.04), (0.035, 0.0, 0.0), 40.0, 4.0, rel="whipple")      # behind it: the molten spray
D2_B = cam((0.032, -0.23, 0.035), (0.035, 0.0, 0.0), 40.0, 4.0, rel="whipple")
E1 = cam((0.075, -0.22, 0.05), (0.07, 0.0, 0.0), 45.0, 4.0, rel="whipple")      # the cloth layers catch it
E1_B = cam((0.078, -0.2, 0.045), (0.07, 0.0, 0.0), 45.0, 4.0, rel="whipple")
E2 = cam((0.2, -0.2, 0.06), (0.09, 0.0, 0.0), 40.0, 4.0, rel="whipple")         # the wall behind: untouched
E2_B = cam((0.19, -0.18, 0.055), (0.09, 0.0, 0.0), 40.0, 4.0, rel="whipple")
F1 = cam((2.4, -2.0, -2.2), (0.0, 0.0, -0.2), 35.0, rel="cupola")              # the Cupola, its windows on the Earth
F1_B = cam((1.9, -1.6, -1.8), (0.0, 0.0, -0.3), 35.0, rel="cupola")
F2 = cam((0.06, 0.04, 0.16), (0.0, 0.0, -0.02), 45.0, 8.0, rel="chip")          # inside, at the window: the chip, the Earth beyond
F2_B = cam((0.05, 0.03, 0.13), (0.0, 0.0, -0.02), 45.0, 8.0, rel="chip")
G1 = cam((16.0, -20.0, 5.0), (0.0, 0.0, 0.0), 35.0, rel="stage")               # tracked: a dead rocket stage tumbling
G1_B = cam((14.0, -18.0, 4.6), (0.0, 0.0, 0.0), 35.0, rel="stage")
G2 = cam((-56.0, -18.0, 9.0), (0.0, 2.0, -12.0), 24.0, rel="iss")              # the station fires its thrusters and moves
G2_B = cam((-53.0, -17.0, 9.0), (0.0, 2.0, -10.0), 24.0, rel="iss")
H1 = cam((0.5, -0.35, -1.7), (0.0, 0.1, -0.35), 32.0, rel="cupola")             # Bumper in the Cupola, looking down at us
H1_B = cam((0.4, -0.3, -1.45), (0.0, 0.1, -0.35), 32.0, rel="cupola")
H2 = cam((0.22, -0.12, -1.05), (0.0, 0.25, -0.3), 40.0, rel="cupola")
H2_B = cam((0.2, -0.1, -0.95), (0.0, 0.25, -0.3), 40.0, rel="cupola")

ROWS = [
    ("A1-orbit", 0.0, [(0.0, -HIT_FILM_S * WIDE_SLOW), (1.0, (1.0 - HIT_FILM_S) * WIDE_SLOW)], A1, A1_B, "iss", {}, (1,)),
    ("A2-burst", None, [(0.0, -12e-6), (2.2, 40e-6)], A2, A2_B, "whipple", {"slow": True}, (1, 2)),
    ("B1-race", FROZEN_FRAMES / FPS, [(0.0, 0.0), (3.29, 66e-6)], B1, B1_B, "race", {}, (2,)),
    ("C1-panels", 3, [(0.0, 0.0), (1.0, 1.0)], C1, C1_B, "columbus", {}, (3,)),
    ("C2-gap", (3, "a"), [(0.0, 0.0), (1.0, 1.0)], C2, C2_B, "columbus", {"lift": True}, (3,)),
    ("D1-punch", 4, [(0.0, -9e-6), (1.72, 8e-6)], D1, D1_B, "whipple", {"slow": True}, (4,)),
    ("D2-spray", (4, "into"), [(0.0, 1e-6), (1.9, 7e-6)], D2, D2_B, "whipple", {"slow": True}, (4,)),
    ("E1-cloth", 5, [(0.0, 5e-6), (2.95, 40e-6)], E1, E1_B, "whipple", {"slow": True}, (5,)),
    ("E2-wall", (5, "before"), [(0.0, 40e-6), (1.4, 60e-6)], E2, E2_B, "whipple", {"slow": True}, (5,)),
    ("F1-cupola", 6, [(0.0, 0.0), (1.0, 1.0)], F1, F1_B, "cupola", {}, (6,)),
    ("F2-chip", (6, "salt"), [(0.0, 0.0), (1.0, 1.0)], F2, F2_B, "cupola", {"chip": True}, (6,)),
    ("G1-tracked", 7, [(0.0, 0.0), (1.0, 1.0)], G1, G1_B, "stage", {}, (7,)),
    ("G2-dodge", (7, "station"), [(0.0, 0.0), (1.0, 1.0)], G2, G2_B, "iss", {"burn": True}, (7,)),
    ("H1-bumper", 8, [(0.0, 0.0), (1.0, 1.0)], H1, H1_B, "cupola", {"bumper": True}, (8,)),
    ("H2-shrug", (8, "no"), [(0.0, 0.0), (1.0, 1.0)], H2, H2_B, "cupola", {"bumper": True, "shrug": True}, (8,)),
]
OPENING_ROWS = 2


def line1_seconds() -> float:
    w = json.loads(LINE1.read_text())["beats"][0]["words"]
    return w[-1]["end"] - w[0]["start"]


def opening_end() -> float:
    return FROZEN_FRAMES / FPS


AUDIO = Path(__file__).resolve().parents[2] / "examples/episodes/ep42-audio/audio-validation.json"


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
         "fstop": a.get("fstop", 0.0)}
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
