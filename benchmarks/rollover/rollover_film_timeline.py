"""EP.49 film timeline after the frozen opening (pure data). Frames 0-135 are the opening (rollover_timeline.py, rendered by
render_rollover_3d.py, unchanged: EP.48's teaser shows them); every later frame is drawn by render_rollover_film.py in the same field
(rural.py). The cuts fall on the frozen narration's words (examples/episodes/ep49-audio).

Each shot gives the roll's simulated time at its start and how fast it runs (slow motion), or rest (the car on its roof after the
roll). "ghost": the body made see-through to show its steel cage; "ride": the camera fixed to the car (its position in the car's own
frame), so the world turns round it; "cut": the car's passenger side opened to look in at Bumper; "glass_out": the passenger side's
burst windows fallen out, the curtain filling the openings.

Lines:
1. What happens when a car rolls over?   (the frozen opening)
2. The roof has to hold up the whole car, every time it lands.   (the opening's replay of the first roof landing and the car at rest)
3. The pillars are the strongest steel: | good roofs hold four times the car's weight.   (the cage; the reveal: the roof landing, held)
4. Curtain airbags stay inflated for seconds, | so nobody gets thrown out.
5. And me? Upside down. | Belted in. I'm fine."""
from __future__ import annotations

import json
from pathlib import Path

from benchmarks.rollover import rollover_motion as m
from benchmarks.rollover import rollover_timeline as op

FPS = 24
AUDIO_DIR = Path(__file__).resolve().parents[2] / "examples/episodes/ep49-audio"
OPENING_FRAMES = op.FROZEN_FRAMES
LEAD_S = 0.06
REST_T = m.ROLL_S + 2.0                     # on its roof, still; the curtains still full (they hold about 6 s)


def cam(loc, target, lens, fstop=0.0, roll=0.0):
    return {"loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop, "roll": roll}


# at rest the car lies on its roof at x = 16.77 (its passenger side toward the road, -x; Bumper's side toward +x); the first roof
# landing is at x = 5.5. "ride" cameras are in the car's own frame (x across, y along, nose +y, z up from its wheels' ground).
SHOTS = [
    ("B1-cage", OPENING_FRAMES / FPS, cam((19.7, 2.0, 1.0), (16.8, 0.0, 0.5), 26.0), cam((19.5, 1.7, 0.95), (16.8, 0.0, 0.5), 26.0),
     {"sim0": REST_T, "rate": 0.0, "ghost": True}, (3,)),
    ("B2-holds", (3, "good"), cam((9.6, -1.5, 1.0), (4.2, 0.0, 0.9), 28.0), cam((9.8, -1.6, 1.0), (6.8, 0.0, 0.7), 28.0),
     {"sim0": 0.30, "rate": 0.2, "ghost": True}, (3,)),
    ("C1-curtain", 4, cam((-2.4, -0.3, 1.25), (-0.6, 0.0, 0.92), 24.0), cam((-2.25, -0.2, 1.2), (-0.6, 0.0, 0.92), 24.0),
     {"sim0": 0.02, "rate": 0.2, "ride": True}, (4,)),
    ("C2-window", (4, "so"), cam((14.2, -1.0, 0.95), (16.0, 0.05, 0.38), 32.0), cam((14.35, -0.9, 0.92), (16.0, 0.05, 0.38), 32.0),
     {"sim0": REST_T, "rate": 0.0, "glass_out": True}, (4,)),
    ("E1-hanging", 5, cam((14.7, -0.1, 0.68), (17.1, 0.35, 0.48), 36.0), cam((14.85, 0.0, 0.67), (17.1, 0.35, 0.48), 36.0),
     {"sim0": REST_T, "rate": 0.0, "cut": True, "seat": True}, (5,)),
    ("E2-fine", (5, "belted"), cam((15.5, 0.15, 0.6), (17.1, 0.4, 0.42), 48.0, 2.8),
     cam((15.6, 0.2, 0.59), (17.1, 0.4, 0.42), 48.0, 2.8), {"sim0": REST_T, "rate": 0.0, "cut": True, "seat": True, "thumb": True}, (5,)),
]
REVEAL = "B2-holds"


def _audio() -> dict:
    return json.loads((AUDIO_DIR / "audio-validation.json").read_text())


def _capture() -> dict:
    return json.loads((AUDIO_DIR / "capture/capture.json").read_text())


def line_starts() -> list[float]:
    return [b["start"] for b in _audio()["beats"]]


def total_seconds() -> float:
    return _audio()["seconds"]


def word_at(line: int, word: str, k: int = 1) -> float:
    b = _audio()["beats"][line - 1]
    words = _capture()["beats"][line - 1]["words"]
    lead = words[0]["start"] - LEAD_S
    hits = [b["start"] + w["start"] - lead for w in words if w["text"].strip(".,!?:").lower() == word]
    return hits[k - 1]


def _start(st) -> float:
    if isinstance(st, float):
        return st
    if isinstance(st, int):
        return line_starts()[st - 1]
    return word_at(*st)


def segments() -> list[dict]:
    segs = []
    for s in op.segments():
        lines = s["lines"]
        if s["label"] == "A1-trip":                        # line 2 starts 0.43 s before the cut, over the car tipping toward its roof
            lines = (*lines, 2)
        if s["label"] == "A3-rest":                        # line 3 starts 0.15 s before the cut, over the car lying on its roof
            lines = (*lines, 3)
        segs.append({"label": s["label"], "t0": s["t0"], "t1": s["t1"], "film": False, "lines": lines})
    t = [_start(r[1]) for r in SHOTS] + [total_seconds()]
    for i, (label, _, ca, cb, scene, lines) in enumerate(SHOTS):
        segs.append({"label": label, "t0": t[i], "t1": t[i + 1], "cam_a": ca, "cam_b": cb, "scene": scene, "lines": lines,
                     "film": True, "reveal": label == REVEAL})
    return segs


def frame_count() -> int:
    return int(round(total_seconds() * FPS))


def frame_state(f: int, segs: list[dict] | None = None) -> dict:
    segs = segs or segments()
    t = f / FPS
    seg = next((s for s in segs if s["t0"] <= t < s["t1"]), segs[-1])
    if not seg["film"]:
        return {**op.frame_state(f, op.segments()), "film": False}
    u = min(1.0, max(0.0, (t - seg["t0"]) / (seg["t1"] - seg["t0"])))
    a, b = seg["cam_a"], seg["cam_b"]
    c = {"loc": tuple(x + (y - x) * u for x, y in zip(a["loc"], b["loc"])),
         "target": tuple(x + (y - x) * u for x, y in zip(a["target"], b["target"])), "lens": a["lens"] + (b["lens"] - a["lens"]) * u,
         "fstop": a.get("fstop", 0.0), "roll": a.get("roll", 0.0)}
    sc = seg["scene"]
    shot_t = t - seg["t0"]
    st = {"frame": f, "film_t": t, "segment": seg["label"], "t": sc["sim0"] + sc["rate"] * shot_t, "cam": c, "u": u,
          "shot_t": shot_t, "film": True, "reveal": seg["reveal"]}
    st.update({k: v for k, v in sc.items() if k not in ("sim0", "rate")})
    return st


def pace(segs: list[dict]) -> dict:
    from benchmarks.hook_gate import opening_rule
    a = _audio()
    words = sum(len(b["narration_en"].split()) for b in a["beats"])
    secs = total_seconds()
    wpm = 60 * words / secs
    cuts = 60 * len(segs) / secs
    problems = opening_rule(op.segments(), op.line1_seconds() + op.GAP_S)
    if cuts < 18:
        problems.append(f"{cuts:.0f} cuts a minute (rule: at least 18)")
    if not 160 <= wpm <= 200:
        problems.append(f"narration at {wpm:.0f} words a minute (rule: 160-200)")
    if secs > 17.5:
        problems.append(f"narration {secs:.2f} s long (rule: at most 17.5 s, so the Short with its teaser stays 21-24 s)")
    short = [s["label"] for s in segs if s["t1"] - s["t0"] < 0.9]
    if short:
        problems.append(f"shots under 0.9 s: {short}")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "cuts_per_min": round(cuts, 1), "wpm": round(wpm), "seconds": secs}


def scene_alignment(segs: list[dict]) -> dict:
    problems, rows = [], []
    for k, st in enumerate(line_starts(), 1):
        seg = next((s for s in segs if s["t0"] <= st + 0.05 < s["t1"]), None)
        rows.append({"line": k, "cue_s": round(st, 2), "segment": seg["label"] if seg else None})
        if seg is None or k not in seg["lines"]:
            problems.append(f"line {k} at {st:.2f}s shows {seg['label'] if seg else 'nothing'}")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "lines": rows}


if __name__ == "__main__":
    s = segments()
    print(json.dumps({"frames": frame_count(), "pace": pace(s), "alignment": scene_alignment(s),
                      "shots": [(x["label"], round(x["t0"], 2), round(x["t1"], 2)) for x in s]}, indent=1))
