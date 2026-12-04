"""EP.50 film timeline after the frozen opening (pure data). Frames 0-137 are the opening (barrels_timeline.py, rendered by
render_barrels_3d.py, unchanged: EP.49's teaser shows them); every later frame is drawn by render_barrels_film.py in the same gore
(gore.py). The cuts fall on the frozen narration's words (examples/episodes/ep50-audio).

Each shot gives the crash's simulated time at its start and how fast it runs (slow motion). "ghost": the barrels' plastic made
see-through so the sand inside shows (little in the front rows, a lot at the back); "no_car": the array before the crash, no car;
"car_cam": the camera's place and aim are given from the driver's seat (the car has stopped: x across, y along, z up from the road);
"seat": Bumper in the driver's seat, his window down; "thumb": his thumb up on "I'm".

Lines:
1. Fifty-six miles an hour, stopped by barrels of sand.   (the frozen opening: the impact from the first frame, held)
2. Each barrel is just plastic, full of sand.   (the opening's replay: the heavy back rows' shells splitting)
3. Light ones in front, | heavy ones in back.   (the barrels see-through: the sand in them, low in front, high at the back)
4. The car hands its speed to the sand, row by row, | and stops in twenty feet.   (the reveal: ploughing through, slowed; stopped)
5. And me? | Sand everywhere. I'm fine."""
from __future__ import annotations

import json
from pathlib import Path

from benchmarks.sand_barrels import barrels_motion as m
from benchmarks.sand_barrels import barrels_timeline as op

FPS = 24
AUDIO_DIR = op.AUDIO_DIR
OPENING_FRAMES = op.FROZEN_FRAMES
LEAD_S = 0.06
REST_T = 2.0                                # stopped, the sand settled (the model's clock runs to 2.4 s)


def cam(loc, target, lens, fstop=0.0, roll=0.0):
    return {"loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop, "roll": roll}


# world frame: the array's first face y = 0, its axis x = 0, the car from -y; "car_cam" shots are measured from the driver's seat
# (x across from the car's middle, y along from the seat, nose +y, z up from the road): the driver (left-hand drive) sits at x = -0.3.
SHOTS = [
    ("B1-light", OPENING_FRAMES / FPS, cam((2.6, -1.6, 2.0), (0.0, 1.3, 0.3), 30.0), cam((2.6, -1.2, 1.95), (0.0, 1.8, 0.3), 30.0),
     {"sim0": -0.3, "rate": 0.0, "ghost": True, "no_car": True}, (3,)),
    ("B2-heavy", (3, "heavy"), cam((3.4, 3.4, 2.1), (0.0, 5.3, 0.35), 30.0), cam((3.4, 3.8, 2.05), (0.0, 5.7, 0.35), 30.0),
     {"sim0": -0.3, "rate": 0.0, "ghost": True, "no_car": True}, (3,)),
    ("C1-plough", 4, cam((-3.7, -2.2, 1.0), (0.0, 1.8, 0.6), 24.0), cam((-3.9, 1.8, 1.05), (0.0, 5.0, 0.6), 24.0),
     {"sim0": -0.02, "rate": 0.16}, (4,)),
    ("C2-stopped", (4, "and"), cam((-4.6, -1.8, 3.6), (0.0, 4.9, 0.4), 26.0), cam((-4.3, -1.2, 3.3), (0.0, 5.2, 0.4), 26.0),
     {"sim0": 0.72, "rate": 0.5}, (4,)),
    ("E1-me", 5, cam((-1.7, 2.9, 1.85), (-0.3, -0.05, 0.95), 30.0), cam((-1.6, 2.75, 1.8), (-0.3, -0.05, 0.95), 30.0),
     {"sim0": REST_T, "rate": 0.0, "car_cam": True, "seat": True}, (5,)),
    ("E2-fine", (5, "sand"), cam((-0.75, 1.3, 1.32), (-0.3, 0.0, 0.95), 36.0, 2.8),
     cam((-0.73, 1.22, 1.31), (-0.3, 0.0, 0.95), 36.0, 2.8), {"sim0": REST_T, "rate": 0.0, "car_cam": True, "seat": True, "thumb": True}, (5,)),
]
REVEAL = "C1-plough"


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
        problems.append(f"narration {secs:.2f} s long (rule: at most 17.5 s, so the Short with its teaser stays short)")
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
    print(m.stop())
