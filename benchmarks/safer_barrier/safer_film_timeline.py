"""EP.45 film timeline after the frozen opening (pure data). Frames 0-135 are the opening (safer_timeline.py, rendered by
render_safer_3d.py, unchanged: EP.44's teaser shows them); every later frame is drawn by render_safer_film.py on the same oval
(track.py). The cuts fall on the frozen narration's words (examples/episodes/ep45-audio).

Each shot says which hit it shows (SAFER at x = 0, or the same car into the bare concrete stretch before the barrier starts), its
simulated time at the start and how fast it runs (slow motion: 0.05-0.1 simulated seconds a film second).

Lines:
1. What happens when a race car hits a wall at full speed?   (the frozen opening)
2. Against bare concrete, the car stops in a flash. So does the driver.
3. So in 2002, engineers in Nebraska | gave the wall a second wall.
4. Four steel tubes, | welded into twenty-foot panels, | standing out on blocks of pink foam.
5. On a hit, the steel bends back and crushes the foam, | spreading the blow down the wall.   (the reveal: from straight above)
6. The stop takes twice as long, | so the hit lands less than half as hard.
7. Then the steel springs back, | ready for the next car.
8. And me? I was driving. | A little dizzy. I'm fine."""
from __future__ import annotations

import json
from pathlib import Path

from benchmarks.safer_barrier import safer_timeline as op

FPS = 24
AUDIO_DIR = Path(__file__).resolve().parents[2] / "examples/episodes/ep45-audio"
OPENING_FRAMES = op.FROZEN_FRAMES
LEAD_S = 0.06
BARE_X = -150.0                           # track.BARE_X (track.py needs Blender)
BARE_HIT_X = -220.0
PARK = (60.0, -3.6, -4.0)                 # where the car came to rest, on the banking (x, y, yaw degrees)
MODULE_X = (-150.0 + 25 * 6.1, -150.0 + 26 * 6.1)       # one module, 2.5 m to 8.6 m (a car parked beside it)


def cam(loc, target, lens, fstop=0.0, roll=0.0):
    return {"loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop, "roll": roll}


px, py, _ = PARK
mx = (MODULE_X[0] + MODULE_X[1]) / 2
B = BARE_HIT_X
# label, start, cam a, cam b, scene, lines.  scene: hit ("safer" | "bare" | None), sim0, rate (sim s per film s), out (barrier 0..1, or
# (a, b) over the shot), car_cam (cameras in the car's frame), extras
SHOTS = [
    ("B1-driver", OPENING_FRAMES / FPS, cam((0.9, -1.5, 2.6), (-0.4, 0.3, 0.7), 32.0), cam((0.85, -1.45, 2.55), (-0.4, 0.3, 0.7), 32.0),
     {"hit": "bare", "sim0": -0.03, "rate": 0.06, "car_cam": True, "cutaway": True}, (2,)),
    ("C1-bare", 3, cam((30.0, -16.0, 4.0), (5.0, 0.3, 1.0), 30.0), cam((28.0, -15.0, 3.8), (5.0, 0.3, 1.0), 30.0), {"out": 0.0}, (3,)),
    ("C2-closer", (3, "engineers"), cam((9.0, -6.5, 1.7), (-6.0, 0.3, 0.6), 28.0), cam((8.2, -6.0, 1.6), (-6.0, 0.3, 0.6), 28.0), {"out": 0.0}, (3,)),
    ("C3-second", (3, "wall", 1), cam((8.2, -6.0, 1.6), (-6.0, 0.3, 0.6), 28.0), cam((7.6, -5.6, 1.5), (-6.0, 0.3, 0.6), 28.0),
     {"out": (0.0, 1.0)}, (3,)),
    ("D1-tubes", 4, cam((BARE_X - 1.3, -0.95, 0.75), (BARE_X + 3.0, 0.12, 0.62), 28.0), cam((BARE_X - 1.1, -0.9, 0.72), (BARE_X + 3.0, 0.12, 0.62), 28.0),
     {}, (4,)),
    ("D2-panel", (4, "welded"), cam((mx, -10.5, 1.8), (mx, 0.0, 0.7), 35.0), cam((mx + 0.6, -10.2, 1.8), (mx + 0.2, 0.0, 0.7), 35.0),
     {"parked_beside": True}, (4,)),
    ("D3-foam", (4, "standing"), cam((mx - 2.5, 0.33, 3.0), (mx + 0.5, 0.36, 0.3), 24.0), cam((mx - 2.2, 0.33, 2.9), (mx + 0.8, 0.36, 0.3), 24.0),
     {}, (4,)),
    ("E1-above", 5, cam((1.0, -0.6, 8.5), (1.0, -0.55, 0.0), 30.0, roll=90.0), cam((1.4, -0.6, 7.9), (1.4, -0.55, 0.0), 30.0, roll=90.0),
     {"hit": "safer", "sim0": -0.035, "rate": 0.05}, (5,)),
    ("E2-spread", (5, "spreading"), cam((4.0, -0.6, 17.0), (4.0, -0.55, 0.0), 30.0, roll=90.0), cam((4.5, -0.6, 16.0), (4.5, -0.55, 0.0), 30.0, roll=90.0),
     {"hit": "safer", "sim0": 0.03, "rate": 0.03}, (5,)),
    ("F1-bare", 6, cam((B + 1.0, -0.6, 8.5), (B + 1.0, -0.55, 0.0), 30.0, roll=90.0), cam((B + 1.4, -0.6, 7.9), (B + 1.4, -0.55, 0.0), 30.0, roll=90.0),
     {"hit": "bare", "sim0": -0.03, "rate": 0.05}, (6,)),
    ("F2-safer", (6, "so"), cam((1.0, -0.6, 8.5), (1.0, -0.55, 0.0), 30.0, roll=90.0), cam((1.4, -0.6, 7.9), (1.4, -0.55, 0.0), 30.0, roll=90.0),
     {"hit": "safer", "sim0": -0.03, "rate": 0.05}, (6,)),
    ("G1-springs", 7, cam((-6.0, -2.2, 0.9), (4.0, 0.1, 0.5), 30.0), cam((-5.6, -2.1, 0.88), (4.0, 0.1, 0.5), 30.0),
     {"hit": "safer", "sim0": 0.06, "rate": 0.4}, (7,)),
    ("G2-next", (7, "ready"), cam((2.0, -2.0, 0.7), (-12.0, -5.5, 0.9), 26.0), cam((2.2, -2.1, 0.72), (-10.0, -5.6, 0.9), 26.0),
     {"next_car": True}, (7,)),
    ("H1-dizzy", 8, cam((px - 4.5, -12.5, 1.6), (px - 1.0, -4.8, 1.0), 40.0), cam((px - 4.0, -12.2, 1.6), (px - 1.0, -4.8, 1.0), 40.0),
     {"parked": True, "bumper": True}, (8,)),
    ("H2-fine", (8, "dizzy"), cam((px - 2.6, -9.6, 1.45), (px - 1.5, -5.9, 1.25), 50.0, 2.8), cam((px - 2.5, -9.4, 1.44), (px - 1.5, -5.9, 1.25), 50.0, 2.8),
     {"parked": True, "bumper": True}, (8,)),
]
REVEAL = "E1-above"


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
