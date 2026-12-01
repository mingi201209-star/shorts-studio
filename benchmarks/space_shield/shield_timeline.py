"""EP.42 film timeline (pure data). The opening is made first, so it can be EP.41's teaser (owner, 2026-11-28: the teaser comes with
the first build; 2026-11-30: earlier episodes are never rebuilt), and its rows are frozen (frames 0-123: EP.41's teaser line runs
4.6 s); the rest of the film is added later without touching them.

Frame 1: a space station module in sunlight over the Earth, its solar wings behind; a glowing chip of space junk streaks in and,
on "hits", strikes the shield with a flash (slowed 250 times so it can be seen). Held until line 2 starts, then the hit again in
extreme slow motion, close on the shield cut away: the fragment punches the thin bumper sheet and bursts into a hot cloud that
spreads before it reaches the wall. Line 2 starts on that shot. Simulated time t is seconds from the fragment touching the bumper
(shield_motion)."""
from __future__ import annotations

import json
from pathlib import Path

FPS = 24
LINE1 = Path(__file__).resolve().parents[2] / "examples/episodes/ep42-audio/line1/capture.json"
GAP_S = 0.12
FROZEN_FRAMES = 124                                   # 0-123: the opening as EP.41's teaser shows it
HIT_FILM_S = 1.80                                     # the hit, on "hits"
WIDE_SLOW = 0.004                                     # the wide shot runs at 1/250 speed (the chip at 10 km/s crosses 40 m a second)


def cam(loc, target, lens, fstop=11.0, rel="plane"):
    return {"rel": rel, "loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop}


A1 = cam((-6.5, -13.0, 3.6), (0.6, 0.0, -0.6), 30.0)                       # the module over the Earth, the chip streaking in
A1_B = cam((-6.0, -12.0, 3.3), (0.8, 0.0, -0.6), 30.0)
SET = (0.0, 0.0, 600.0)                                                     # shield_parts.SET_AT
A2 = cam((SET[0] - 0.03, SET[1] - 0.36, SET[2] + 0.07), (SET[0] + 0.05, SET[1], SET[2]), 35.0, rel="set")   # the cut-away, slowed
A2_B = cam((SET[0] - 0.01, SET[1] - 0.32, SET[2] + 0.06), (SET[0] + 0.05, SET[1], SET[2]), 35.0, rel="set")

ROWS = [
    ("A1-orbit", 0.0, [(0.0, -HIT_FILM_S * WIDE_SLOW), (1.0, (1.0 - HIT_FILM_S) * WIDE_SLOW)], A1, A1_B, "station", {}, (1,)),
    ("A2-burst", None, [(0.0, -12e-6), (2.27, 26e-6)], A2, A2_B, "set", {"slow": True}, (1, 2)),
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
