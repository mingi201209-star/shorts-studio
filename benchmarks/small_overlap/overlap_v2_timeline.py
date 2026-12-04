"""EP.51 v2 timeline (pure data): the channel's explainer format (the owner, 2026-12-04, after the retention numbers: the best-kept
episodes show something odd, why it has to be so, and what goes wrong the other way; Andrew's narrator voice, no mascot lines, no
teaser). Every frame is drawn by render_overlap_film.py; the cuts fall on the frozen narration's words (examples/episodes/ep51v2-audio).

Lines:
1. Crash testers hit just one corner of a car, on purpose.   (frame 0: the odd thing, low and close: the test barrier's rounded edge
   already in the blue car's front-left corner, in deep slow motion, held through the line)
2. Trees and poles hit cars like this, and the crash rails miss them completely.   (the silver car's corner in a tree; on "crash" the
   body turns see-through and the two orange rails show, passing inside the trunk)
3. Nothing stops the wheel, so it gets shoved back, right toward your feet.   (see-through from the driver's side, replayed: the trunk
   shoving the wheel back into the footwell, at the dummy's feet)
4. Older tests hit most of the front, | so cars aced them, then crumpled in real crashes like this.   (a car running at a barrier
   across its whole front; the silver car stopped on the tree, its corner crushed back to the cabin)
5. So now, cars push the wheel outward, | and the car glances off the tree.   (see-through from above: the blue car's wheel turned
   out by the trunk; the reveal: wide, the car sliding off the trunk and rolling on past it)

Each shot gives the crash's simulated time at its start (negative: before the bumper touches) and how fast it runs, the car ("old":
silver, "new": deep blue) and the scene: "barrier": "corner" (the small-overlap test's rounded edge) or "wide" (a flat barrier across the
whole front; the car only approaches it), else the tree; "ghost": the body see-through (0-1; "ghost_in": its fade on a word);
"seat": the dummy in the driver's seat (seen through the see-through body)."""
from __future__ import annotations

import json
from pathlib import Path

from benchmarks.small_overlap import overlap_motion as m

FPS = 24
AUDIO_DIR = Path(__file__).resolve().parents[2] / "examples/episodes/ep51v2-audio"
LEAD_S = 0.06
OX, OY = 1.0, 0.0                                     # the model's frame placed in the field: the trunk (or the edge) at (OX, OY)
SLOW = 0.008


def cam(loc, target, lens, fstop=0.0, roll=0.0):
    return {"loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop, "roll": roll}


SHOTS = [
    ("A1-test", 0.0, cam((OX + 2.7, OY + 1.5, 2.1), (OX + 0.45, OY - 1.1, 0.5), 26.0),
     cam((OX + 2.55, OY + 1.4, 2.0), (OX + 0.45, OY - 1.1, 0.5), 26.0),
     {"sim0": 0.006, "rate": SLOW, "kind": "new", "barrier": "corner"}, (1,)),
    ("A2-tree", 2, cam((OX + 2.3, OY + 2.2, 1.3), (OX + 0.35, OY - 0.55, 0.62), 26.0),
     cam((OX + 2.0, OY + 2.0, 2.3), (OX + 0.45, OY - 0.7, 0.4), 26.0),
     {"sim0": 0.008, "rate": SLOW, "kind": "old", "ghost_in": (2, "crash")}, (2,)),
    ("A3-wheel", 3, cam((OX - 1.7, OY - 1.7, 1.05), (OX + 0.45, OY - 0.35, 0.6), 30.0),
     cam((OX - 1.55, OY - 1.6, 1.0), (OX + 0.45, OY - 0.45, 0.6), 30.0),
     {"sim0": 0.016, "rate": 0.014, "kind": "old", "ghost": 1.0, "seat": True}, (3,)),
    ("B1-old-test", 4, cam((OX + 3.4, OY - 6.5, 2.4), (OX + 0.4, OY - 1.0, 0.6), 30.0),
     cam((OX + 3.2, OY - 6.0, 2.4), (OX + 0.4, OY - 0.9, 0.6), 30.0),
     {"sim0": -0.1, "rate": 0.028, "kind": "old", "barrier": "wide"}, (4,)),
    ("B2-crumpled", (4, "then"), cam((OX - 1.3, OY + 1.9, 1.15), (OX + 0.55, OY - 1.0, 0.55), 28.0),
     cam((OX - 1.2, OY + 1.75, 1.1), (OX + 0.55, OY - 1.0, 0.55), 28.0),
     {"sim0": 1.0, "rate": 0.0, "kind": "old"}, (4,)),
    ("C1-outward", 5, cam((OX + 1.9, OY + 1.4, 2.7), (OX + 0.05, OY - 1.0, 0.35), 26.0),
     cam((OX + 1.8, OY + 1.3, 2.6), (OX + 0.1, OY - 0.9, 0.35), 26.0),
     {"sim0": 0.012, "rate": 0.026, "kind": "new", "ghost": 1.0}, (5,)),
    ("C2-glances", (5, "and"), cam((OX - 2.6, OY + 8.5, 1.7), (OX + 0.8, OY - 0.6, 0.6), 44.0),
     cam((OX + 0.2, OY + 10.2, 1.8), (OX + 5.6, OY + 5.2, 0.6), 36.0),
     {"sim0": 0.04, "rate": 0.34, "kind": "new"}, (5,)),
]
REVEAL = "C2-glances"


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
        return line_starts()[st - 1] - 0.06                  # the cut just ahead of the line's first word
    return word_at(*st) - 0.04


def segments() -> list[dict]:
    t = [_start(r[1]) for r in SHOTS] + [total_seconds()]
    return [{"label": label, "t0": t[i], "t1": t[i + 1], "cam_a": ca, "cam_b": cb, "scene": scene, "lines": lines,
             "film": True, "reveal": label == REVEAL, "flags": scene}
            for i, (label, _, ca, cb, scene, lines) in enumerate(SHOTS)]


def frame_count() -> int:
    return int(round(total_seconds() * FPS))


def frame_state(f: int, segs: list[dict] | None = None) -> dict:
    segs = segs or segments()
    t = f / FPS
    seg = next((s for s in segs if s["t0"] <= t < s["t1"]), segs[-1])
    u = min(1.0, max(0.0, (t - seg["t0"]) / (seg["t1"] - seg["t0"])))
    sc = seg["scene"]
    a, b = seg["cam_a"], seg["cam_b"]
    g = float(sc.get("ghost", 0.0))
    uc = u
    if "ghost_in" in sc:                                     # the see-through fades in on its word, the camera rising with it
        g0 = word_at(*sc["ghost_in"]) - 0.1
        g = min(1.0, max(0.0, (t - g0) / 0.5))
        uc = g * g * (3.0 - 2.0 * g)
    c = {"loc": tuple(x + (y - x) * uc for x, y in zip(a["loc"], b["loc"])),
         "target": tuple(x + (y - x) * uc for x, y in zip(a["target"], b["target"])), "lens": a["lens"] + (b["lens"] - a["lens"]) * uc,
         "fstop": a.get("fstop", 0.0), "roll": a.get("roll", 0.0)}
    shot_t = t - seg["t0"]
    st = {"frame": f, "film_t": t, "segment": seg["label"], "t": min(m.DURATION - 0.01, sc["sim0"] + sc["rate"] * shot_t), "cam": c,
          "u": u, "shot_t": shot_t, "film": True, "reveal": seg["reveal"], "ghost": round(g, 4)}
    st.update({k: v for k, v in sc.items() if k not in ("sim0", "rate", "ghost", "ghost_in")})
    return st


def pace(segs: list[dict]) -> dict:
    from benchmarks.hook_gate import opening_rule
    a = _audio()
    words = sum(len(b["narration_en"].split()) for b in a["beats"])
    secs = total_seconds()
    wpm = 60 * words / secs
    cuts = 60 * len(segs) / secs
    problems = opening_rule(segs, line_starts()[1])
    if cuts < 18:
        problems.append(f"{cuts:.0f} cuts a minute (rule: at least 18)")
    if not 150 <= wpm <= 200:
        problems.append(f"narration at {wpm:.0f} words a minute (rule: 150-200)")
    if secs > 30.0:
        problems.append(f"narration {secs:.2f} s long (rule: at most 30 s)")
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
