"""EP.46 film timeline after the frozen opening (pure data). Frames 0-119 are the opening (under_timeline.py, rendered by
render_under_3d.py, unchanged: EP.45's teaser shows them); every later frame is drawn by render_under_film.py on the same road
(semi.py). The cuts fall on the frozen narration's words (examples/episodes/ep46-audio).

Each shot says which hit it shows ("guard": the bar holds; "none": no guard, the car goes under), its simulated time at the start and
how fast it runs (slow motion), or a pose (the car parked behind the trailer, or at rest against the bar after the hit).

Lines:
1. What happens when a car hits the back of a truck?   (the frozen opening)
2. A trailer sits higher than a car's hood. With no guard, the car slides under, | into the windshield.
3. So trucks hang a steel bar | low across the back. | It catches the bumper instead.   (the reveal: the bar holding, close)
4. At thirty-five miles an hour, | a good guard stops the car in two feet.
5. And me? Front seat. | Roof still on. I'm fine."""
from __future__ import annotations

import json
from pathlib import Path

from benchmarks.underride import under_timeline as op

FPS = 24
AUDIO_DIR = Path(__file__).resolve().parents[2] / "examples/episodes/ep46-audio"
OPENING_FRAMES = op.FROZEN_FRAMES
LEAD_S = 0.06


def cam(loc, target, lens, fstop=0.0, roll=0.0):
    return {"loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop, "roll": roll}


# label, start, cam a, cam b, scene, lines.  scene: hit ("guard" | "none"), sim0, rate; or pose ("behind" | "rest" | "away");
# car_cam: the camera rides in the car's frame; guard: False hides the bar; seat / bumper: Bumper in the car or standing by it
SHOTS = [
    ("B1-under", OPENING_FRAMES / FPS, cam((3.6, -2.4, 1.0), (0.0, -0.9, 0.9), 28.0), cam((3.4, -2.0, 1.0), (0.0, -0.6, 0.9), 28.0),
     {"hit": "none", "sim0": -0.04, "rate": 0.05, "guard": False}, (2,)),
    ("B2-glass", (2, "into"), cam((3.4, 0.2, 1.25), (0.0, 0.2, 1.0), 32.0), cam((3.3, 0.25, 1.25), (0.0, 0.25, 1.0), 32.0),
     {"hit": "none", "sim0": 0.07, "rate": 0.06, "guard": False}, (2,)),
    ("C1-bar", 3, cam((2.0, -2.4, 0.75), (0.0, -0.2, 0.5), 28.0), cam((1.8, -2.3, 0.72), (0.0, -0.2, 0.5), 28.0),
     {"pose": "away"}, (3,)),
    ("C1-low", (3, "low"), cam((1.6, -1.4, 0.55), (-0.6, -0.2, 0.47), 30.0), cam((0.9, -1.5, 0.55), (-1.2, -0.2, 0.47), 30.0),
     {"pose": "away"}, (3,)),
    ("C2-catches", (3, "catches"), cam((2.4, -0.7, 0.6), (0.0, -0.45, 0.62), 26.0), cam((2.3, -0.6, 0.6), (0.0, -0.4, 0.62), 26.0),
     {"hit": "guard", "sim0": -0.02, "rate": 0.05}, (3,)),
    ("D1-speed", 4, cam((2.6, 2.6, 0.9), (0.0, 1.0, 0.6), 28.0), cam((2.6, 2.4, 0.9), (0.0, 1.0, 0.6), 28.0),
     {"hit": "guard", "sim0": -0.45, "rate": 0.25, "car_cam": True}, (4,)),
    ("D2-stop", (4, "good"), cam((0.6, -1.0, 7.5), (0.0, -1.0, 0.0), 30.0, roll=0.0), cam((0.6, -1.0, 7.0), (0.0, -1.0, 0.0), 30.0),
     {"hit": "guard", "sim0": -0.04, "rate": 0.05}, (4,)),
    ("E1-seat", 5, cam((-1.9, -1.75, 1.15), (-0.3, -1.05, 0.98), 30.0), cam((-1.85, -1.68, 1.14), (-0.3, -1.05, 0.98), 30.0),
     {"pose": "rest", "seat": True}, (5,)),
    ("E2-fine", (5, "roof"), cam((-4.6, -6.2, 1.5), (-0.9, -1.6, 0.9), 32.0, 2.8), cam((-4.4, -6.0, 1.5), (-0.9, -1.6, 0.9), 32.0, 2.8),
     {"pose": "rest", "bumper": True}, (5,)),
]
REVEAL = "C2-catches"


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
    segs = [{"label": s["label"], "t0": s["t0"], "t1": s["t1"], "film": False, "lines": s["lines"]} for s in op.segments()]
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
    sim = sc["sim0"] + sc["rate"] * shot_t if sc.get("hit") else None
    out = sc.get("out", 1.0)
    if isinstance(out, tuple):
        k = min(1.0, max(0.0, u * 1.25))
        out = out[0] + (out[1] - out[0]) * (3 * k * k - 2 * k * k * k)
    st = {"frame": f, "film_t": t, "segment": seg["label"], "t": sim, "cam": c, "u": u, "shot_t": shot_t, "film": True,
          "reveal": seg["reveal"], "out": out}
    st.update({k: v for k, v in sc.items() if k not in ("out",)})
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
    if secs > 35.3:
        problems.append(f"{secs:.1f} s long, no room for the next part's teaser in 40 s")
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
