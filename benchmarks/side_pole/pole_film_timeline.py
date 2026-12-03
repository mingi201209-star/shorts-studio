"""EP.47 film timeline after the frozen opening (pure data). Frames 0-131 are the opening (pole_timeline.py, rendered by
render_pole_3d.py, unchanged: EP.46's teaser shows them); every later frame is drawn by render_pole_film.py on the same street
(street.py). The cuts fall on the frozen narration's words (examples/episodes/ep47-audio).

Each shot says which hit it shows ("side": sliding sideways into the pole; "front": the same pole nose first, for the comparison), its
simulated time at the start and how fast it runs (slow motion), or a pose (the car parked whole with its body see-through, showing
its steel cage; or at rest against the pole after the side hit).

Lines:
1. What happens when a car hits a pole sideways?   (the frozen opening)
2. All that force lands on one spot: the driver's door.   (the opening's replay from above and the stopped car; then the front hit)
3. The front has two feet to crumple. | The side has inches, | so it's built like a steel cage.
4. At twenty miles an hour, | the side wraps the pole, | and a curtain airbag catches the head.   (the reveal: the wrap, close)
5. And me? Driver's side. | Soft landing. I'm fine."""
from __future__ import annotations

import json
from pathlib import Path

from benchmarks.side_pole import pole_timeline as op

FPS = 24
AUDIO_DIR = Path(__file__).resolve().parents[2] / "examples/episodes/ep47-audio"
OPENING_FRAMES = op.FROZEN_FRAMES
LEAD_S = 0.06


def cam(loc, target, lens, fstop=0.0, roll=0.0):
    return {"loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop, "roll": roll}


# the pole stands at the origin; in a side hit the car comes from +x, its nose to +y; in the front hit it comes from +x nose first.
# label, start, cam a, cam b, scene, lines.  scene: hit ("side" | "front"), sim0, rate; or pose ("cage" | "rest");
# cut: the passenger side opened to see in; seat / bumper: Bumper
SHOTS = [
    ("B1-front", OPENING_FRAMES / FPS, cam((1.2, 3.6, 1.0), (1.1, 0.0, 0.6), 30.0), cam((1.15, 3.4, 0.98), (1.0, 0.0, 0.6), 30.0),
     {"hit": "front", "sim0": -0.17, "rate": 0.12}, (2, 3)),
    ("B2-side", (3, "side"), cam((-1.6, 1.9, 1.0), (0.4, 0.0, 0.75), 24.0), cam((-1.5, 1.8, 0.98), (0.4, 0.0, 0.75), 24.0),
     {"hit": "side", "sim0": -0.025, "rate": 0.04}, (3,)),
    ("C1-cage", (3, "so"), cam((-1.4, 3.6, 2.0), (1.6, 0.4, 0.7), 28.0), cam((-1.9, 2.6, 1.95), (1.6, 0.4, 0.7), 28.0),
     {"pose": "cage"}, (3,)),
    ("D1-speed", 4, cam((-6.0, -4.6, 1.1), (3.4, 0.5, 0.7), 60.0), cam((-5.9, -4.5, 1.1), (1.0, 0.3, 0.7), 55.0),
     {"hit": "side", "sim0": -0.42, "rate": 0.25}, (4,)),
    ("D2-wraps", (4, "side"), cam((-1.9, -1.7, 1.6), (0.35, 0.1, 0.8), 26.0), cam((-1.8, -1.6, 1.55), (0.35, 0.1, 0.8), 26.0),
     {"hit": "side", "sim0": -0.012, "rate": 0.05}, (4,)),
    ("D3-curtain", (4, "and"), cam((3.0, 0.4, 1.95), (0.3, 0.05, 0.95), 42.0), cam((2.9, 0.4, 1.93), (0.3, 0.05, 0.95), 42.0),
     {"hit": "side", "sim0": 0.002, "rate": 0.03, "cut": True, "seat": True}, (4,)),
    ("E1-seat", 5, cam((2.8, -0.7, 1.9), (0.3, 0.0, 0.95), 42.0), cam((2.75, -0.65, 1.88), (0.3, 0.0, 0.95), 42.0),
     {"pose": "rest", "cut": True, "seat": True}, (5,)),
    ("E2-fine", (5, "soft"), cam((-2.7, 3.8, 1.4), (-0.4, 1.0, 0.9), 32.0, 2.8), cam((-2.6, 3.7, 1.4), (-0.4, 1.0, 0.9), 32.0, 2.8),
     {"pose": "rest", "bumper": True}, (5,)),
]
REVEAL = "D2-wraps"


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
