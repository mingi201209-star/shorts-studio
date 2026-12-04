"""EP.50 film timeline after the frozen opening (pure data). Frames 0-137 are the opening (moose_timeline.py, rendered by
render_moose_3d.py, unchanged: EP.49's teaser shows them); every later frame is drawn by render_moose_film.py on the same road. The
cuts fall on the frozen narration's words (examples/episodes/ep50-moose-audio).

Each shot gives the crash's simulated time at its start and how fast it runs (slow motion). "follow": the camera keeps pace with the car (its place and aim given from the car's origin, y along the road); "car_cam": the camera's place and aim are
given in the car's frame from the driver's seat (x across from the car's middle, y along from the seat, nose +y, z up from the road;
the car has stopped); "seat": Bumper in the driver's seat, his window down; "thumb": his thumb up on "I'm".

Lines:
1. A moose weighs half a ton, and its body sits above your hood.   (the frozen opening: the bumper at the legs from the first frame)
2. So the bumper only hits its legs.   (the opening's replay, low at the bumper)
3. They fold, | and the body comes over, at the windshield.   (low beside the legs as they fold; the body landing on the glass)
4. The pillars and roof are built for this: | they hold, and the moose rolls over.   (the body on the pillars and roof; the reveal:
   wide, the roof holding as the moose rolls over it and drops on the road behind)
5. And me? | Cracked windshield. I'm fine."""
from __future__ import annotations

import json

from benchmarks.moose import moose_motion as m
from benchmarks.moose import moose_timeline as op

FPS = 24
AUDIO_DIR = op.AUDIO_DIR
OPENING_FRAMES = op.FROZEN_FRAMES
LEAD_S = 0.06
REST_T = 2.95                               # the car stopped (the model's clock runs to 3.0 s)
XM = op.XM


def cam(loc, target, lens, fstop=0.0, roll=0.0):
    return {"loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop, "roll": roll}


# world frame as the opening's: the car drives +y in the lane at x = XM (its origin at y = -1.926 when the bumper touches), the moose
# broadside across the lane at y = 0, the other lane at -x
SHOTS = [
    ("B1-fold", OPENING_FRAMES / FPS, cam((XM - 1.9, 3.3, 0.7), (XM + 0.1, -0.1, 0.85), 24.0),
     cam((XM - 1.8, 3.1, 0.72), (XM + 0.1, 0.0, 0.9), 24.0), {"sim0": 0.024, "rate": 0.021}, (3,)),
    ("B2-windshield", (3, "and"), cam((XM - 3.1, 1.2, 1.75), (XM + 0.1, -0.35, 1.2), 26.0),
     cam((XM - 2.8, 1.0, 1.75), (XM + 0.1, -0.3, 1.2), 26.0), {"sim0": 0.045, "rate": 0.02}, (3,)),
    ("C1-pillars", 4, cam((XM - 2.6, 2.4, 1.95), (XM - 0.2, 0.2, 1.3), 28.0), cam((XM - 2.5, 2.7, 2.0), (XM - 0.2, 0.7, 1.35), 28.0),
     {"sim0": 0.08, "rate": 0.04}, (4,)),
    ("C2-rolls", (4, "they"), cam((XM - 3.2, 4.5, 1.6), (XM, -1.2, 1.5), 24.0), cam((XM - 3.4, 5.0, 1.5), (XM, -4.8, 1.0), 24.0),
     {"sim0": 0.17, "rate": 0.45, "follow": True}, (4,)),
    ("E1-me", 5, cam((-2.0, 0.45, 1.12), (-0.3, 0.0, 0.95), 32.0), cam((-1.9, 0.42, 1.12), (-0.3, 0.0, 0.95), 32.0),
     {"sim0": REST_T, "rate": 0.0, "car_cam": True, "seat": True}, (5,)),
    ("E2-fine", (5, "cracked"), cam((-1.9, 1.15, 1.6), (-0.3, 0.2, 1.02), 38.0), cam((-1.85, 1.1, 1.58), (-0.3, 0.2, 1.02), 38.0),
     {"sim0": REST_T, "rate": 0.0, "car_cam": True, "seat": True, "thumb": True}, (5,)),
]
REVEAL = "C2-rolls"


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
    print(m.summary())
