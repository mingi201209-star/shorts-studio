"""EP.51 film timeline after the frozen opening (pure data). Frames 0-175 are the opening (overlap_timeline.py, rendered by
render_overlap_3d.py, unchanged: EP.50's teaser shows them); every later frame is drawn by render_overlap_film.py in the same field.
The cuts fall on the frozen narration's words (examples/episodes/ep51-audio).

Each shot gives the crash's simulated time at its start (negative: before the bumper touches) and how fast it runs, and the car
("old": silver, "new": deep blue). "barrier": the tree is replaced by the crash test's rigid barrier with its rounded edge, on a concrete
test pad; "ghost": the body see-through (the rails and wheel show); "car_cam": the camera's place and aim given in the car's frame from
the driver's seat (x right of the car's middle, y forward from the seat, z up from the road); "seat": Bumper in the driver's seat with
his door cut away; "airbag": his airbag out in front of his face; "thumb": his thumb up on "I'm".

Lines:
1. Hit a tree with one corner, and your car's crash rails miss it.   (the frozen opening)
2. So the wheel gets shoved back, toward your feet.                  (the frozen opening)
3. Crash tests now | hit just that corner.   (a car driving at the test barrier, only its corner in line; low, the corner meeting the
   rounded edge)
4. Now the wheel gets pushed outward, | and the car glances off the tree.   (see-through from above: the blue car's wheel turned out
   by the trunk; the reveal: wide, the car sliding off the trunk and rolling on past it)
5. And me? | Airbag to the face. I'm fine.   (Bumper in his seat behind the airbag; closer, his thumb up)"""
from __future__ import annotations

import json

from benchmarks.small_overlap import overlap_motion as m
from benchmarks.small_overlap import overlap_timeline as op

FPS = 24
AUDIO_DIR = op.AUDIO_DIR
OPENING_FRAMES = op.FROZEN_FRAMES
LEAD_S = 0.06
REST_T = 1.99                               # the new car rolled on and all but stopped (the model's clock runs to 2.0 s)
OX, OY = op.OX, op.OY


def cam(loc, target, lens, fstop=0.0, roll=0.0):
    return {"loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop, "roll": roll}


# world frame as the opening's: the trunk (or the barrier's rounded edge) at (OX, OY), the car driving +y with its centre line 0.6 m
# to the trunk's right
SHOTS = [
    ("C1-test", OPENING_FRAMES / FPS, cam((OX + 3.4, OY - 6.5, 2.4), (OX + 0.1, OY - 1.0, 0.6), 30.0),
     cam((OX + 3.2, OY - 6.0, 2.4), (OX + 0.1, OY - 0.9, 0.6), 30.0),
     {"sim0": -0.075, "rate": 0.06, "kind": "new", "barrier": True}, (3,)),
    ("C2-corner", (3, "hit"), cam((OX + 1.9, OY + 1.3, 0.75), (OX + 0.1, OY - 0.6, 0.55), 28.0),
     cam((OX + 1.8, OY + 1.2, 0.75), (OX + 0.1, OY - 0.6, 0.55), 28.0),
     {"sim0": -0.004, "rate": 0.012, "kind": "new", "barrier": True}, (3,)),
    ("D1-outward", 4, cam((OX + 1.9, OY + 1.4, 2.7), (OX + 0.05, OY - 1.0, 0.35), 26.0),
     cam((OX + 1.8, OY + 1.3, 2.6), (OX + 0.1, OY - 0.9, 0.35), 26.0),
     {"sim0": 0.012, "rate": 0.026, "kind": "new", "ghost": 1.0}, (4,)),
    ("D2-glances", (4, "and"), cam((OX - 2.6, OY + 8.5, 1.7), (OX + 0.8, OY - 0.6, 0.6), 36.0),
     cam((OX - 2.8, OY + 8.7, 1.7), (OX + 2.9, OY + 2.6, 0.6), 34.0),
     {"sim0": 0.04, "rate": 0.34, "kind": "new"}, (4,)),
    ("E1-me", 5, cam((-2.0, 0.45, 1.12), (-0.3, 0.0, 0.95), 32.0), cam((-1.9, 0.42, 1.12), (-0.3, 0.0, 0.95), 32.0),
     {"sim0": REST_T, "rate": 0.0, "kind": "new", "car_cam": True, "seat": True, "airbag": True}, (5,)),
    ("E2-fine", (5, "airbag"), cam((-1.9, 1.15, 1.6), (-0.3, 0.2, 1.02), 38.0), cam((-1.85, 1.1, 1.58), (-0.3, 0.2, 1.02), 38.0),
     {"sim0": REST_T, "rate": 0.0, "kind": "new", "car_cam": True, "seat": True, "airbag": True, "thumb": True}, (5,)),
]
REVEAL = "D2-glances"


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
    st = {"frame": f, "film_t": t, "segment": seg["label"], "t": min(m.DURATION - 0.01, sc["sim0"] + sc["rate"] * shot_t), "cam": c,
          "u": u, "shot_t": shot_t, "film": True, "reveal": seg["reveal"]}
    st.update({k: v for k, v in sc.items() if k not in ("sim0", "rate")})
    return st


def pace(segs: list[dict]) -> dict:
    from benchmarks.hook_gate import opening_rule
    a = _audio()
    words = sum(len(b["narration_en"].split()) for b in a["beats"])
    secs = total_seconds()
    wpm = 60 * words / secs
    cuts = 60 * len(segs) / secs
    problems = opening_rule(op.segments(), line_starts()[1])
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
