"""EP.48 film timeline after the frozen opening (pure data). Frames 0-135 are the opening (bollard_timeline.py, rendered by
render_bollard_3d.py, unchanged: EP.47's teaser shows them); every later frame is drawn by render_bollard_film.py on the same plaza
(plaza.py, film_parts.py). The cuts fall on the frozen narration's words (examples/episodes/ep48-audio).

Each shot says which hit it shows ("car": the opening's car into the middle post; "truck": the crash-rating test's truck into it), its
simulated time at the start and how fast it runs (slow motion), or a pose (the ground cut open to show the buried post and its footing;
or the car at rest against the post after its hit).

Lines:
1. What happens when a car hits a security bollard?   (the frozen opening)
2. It's a steel pipe filled with concrete, and it doesn't budge.   (the opening's replay and the wrapped car; then the section)
3. Most of it is hidden: | it goes almost four feet down, | into a concrete footing.
4. Crash-rated ones must stop a fifteen-thousand-pound truck | at fifty miles an hour.   (the reveal: the truck stopped, the post holding)
5. And me? Seatbelt on. | Airbag out. I'm fine."""
from __future__ import annotations

import json
from pathlib import Path

from benchmarks.security_bollard import bollard_timeline as op

FPS = 24
AUDIO_DIR = Path(__file__).resolve().parents[2] / "examples/episodes/ep48-audio"
OPENING_FRAMES = op.FROZEN_FRAMES
LEAD_S = 0.06


def cam(loc, target, lens, fstop=0.0, roll=0.0):
    return {"loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop, "roll": roll}


# the middle post stands at the origin; cars and the truck come from -y; the trench is cut along the row (film_parts.TRENCH_Y)
# label, start, cam a, cam b, scene, lines.  scene: hit ("car" | "truck"), sim0, rate; or pose ("section" | "rest");
# cut: the car's passenger side opened to see in; seat / bumper: Bumper in the car or standing by it
SHOTS = [
    ("B1-section", OPENING_FRAMES / FPS, cam((1.3, -3.4, 0.7), (0.0, 0.2, -0.55), 24.0), cam((1.2, -3.1, 0.65), (0.0, 0.2, -0.6), 24.0),
     {"pose": "section"}, (2, 3)),
    ("B2-footing", (3, "into"), cam((0.9, -1.6, -0.5), (0.0, 0.1, -0.85), 22.0), cam((0.85, -1.5, -0.55), (0.0, 0.1, -0.9), 22.0),
     {"pose": "section"}, (3,)),
    ("C1-truck", 4, cam((5.6, -6.0, 1.6), (0.0, -3.0, 1.2), 30.0), cam((5.6, -6.0, 1.6), (0.0, -1.5, 1.2), 30.0),
     {"hit": "truck", "sim0": -0.2, "rate": 0.1}, (4,)),
    ("C2-holds", (4, "fifty"), cam((2.3, 2.6, 1.7), (0.0, -1.1, 1.0), 26.0), cam((2.2, 2.5, 1.68), (0.0, -1.1, 1.0), 26.0),
     {"hit": "truck", "sim0": 0.075, "rate": 0.08}, (4,)),
    ("E1-seat", 5, cam((2.4, -1.8, 1.9), (0.0, -1.3, 0.95), 40.0), cam((2.35, -1.75, 1.88), (0.0, -1.3, 0.95), 40.0),
     {"pose": "rest", "cut": True, "seat": True}, (5,)),
    ("E2-fine", (5, "airbag"), cam((2.9, -4.4, 1.5), (0.6, -1.6, 0.9), 32.0, 2.8), cam((2.75, -4.2, 1.5), (0.6, -1.6, 0.9), 32.0, 2.8),
     {"pose": "rest", "bumper": True}, (5,)),
]
REVEAL = "C2-holds"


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
