"""EP.44 film timeline after the frozen opening (pure data). Frames 0-127 are the opening (launch_timeline.py, rendered by
render_launch_3d.py, unchanged: EP.43's teaser shows them); every later frame is drawn by render_launch_film.py from the same pad
(pad.py), with two additions of this film's own (launch_extra.py): an Olympic pool for the water's size, and Bumper watching from
three miles away. The cuts fall on the frozen narration's words (examples/episodes/ep44-audio).

Each shot has its own simulated time: None runs with the opening (T-0 on "hits", in real time); a number starts the shot at that
many seconds from T-0 and runs in real time (line 3 goes back to twenty seconds before liftoff).

Lines:
1. What happens when a rocket's fire hits its own launch pad?   (the frozen opening)
2. Its roar is so loud, the sound alone could shake the rocket apart.
3. So twenty seconds before liftoff, | the pad floods itself.
4. Four hundred thousand gallons, | more than half an Olympic pool, in under a minute.
5. The water swallows the sound and the heat, | flashing into steam.   (the reveal: down in the flame trench)
6. Those giant white clouds aren't smoke. They're steam.
7. And the rocket climbs out of it, untouched.
8. And me? I watched from three miles away. | Still deafening. I'm fine."""
from __future__ import annotations

import json
from pathlib import Path

from benchmarks.launch_deluge import launch_timeline as op
PAD_Z = -15.2                             # pad.PAD_Z (pad.py needs Blender)

FPS = 24
AUDIO_DIR = Path(__file__).resolve().parents[2] / "examples/episodes/ep44-audio"
OPENING_FRAMES = op.FROZEN_FRAMES
LEAD_S = 0.06
POOL_AT = (-60.0, -185.0)                 # the Olympic pool, on the scrub south of the pad (off the mound)
VIEW_AT = (-3400.0, -3400.0)              # Bumper's viewing spot: three miles (4.8 km) south-west of the pad
GROUND_Z = PAD_Z - 12.0


def cam(loc, target, lens, fstop=0.0):
    return {"loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop}


VX, VY = VIEW_AT
G = GROUND_Z
# label, start, simulated time at the shot's start (None: with the opening), cam a, cam b, flags, lines
SHOTS = [
    ("B1-roar", OPENING_FRAMES / FPS, None, cam((16.0, -18.0, 5.0), (0.0, 0.0, 45.0), 22.0), cam((15.0, -17.0, 5.5), (0.0, 0.0, 52.0), 22.0),
     {"close": True, "shake": 0.6, "exposure": -1.8}, (2,)),
    ("C1-before", 3, -20.4, cam((150.0, -190.0, 30.0), (0.0, 0.0, 40.0), 38.0), cam((144.0, -182.0, 30.0), (0.0, 0.0, 40.0), 38.0), {}, (3,)),
    ("C2-floods", (3, "floods"), -13.0, cam((13.0, -15.5, 3.2), (0.0, -1.0, 0.5), 22.0), cam((12.0, -14.5, 3.0), (0.0, -1.0, 0.8), 22.0),
     {"close": True}, (3,)),
    ("D1-tower", 4, -9.0, cam((262.0, 95.0, -10.0), (205.0, 158.0, 30.0), 24.0), cam((259.0, 99.0, -10.0), (205.0, 158.0, 33.0), 24.0), {}, (4,)),
    ("D2-pool", (4, "olympic"), -6.0, cam((-36.0, -218.0, 4.0), (-50.0, -176.0, -24.0), 22.0), cam((-37.0, -215.5, 3.2), (-50.0, -176.0, -24.0), 22.0),
     {"pool": True}, (4,)),
    ("E1-trench", 5, 0.6, cam((0.0, 92.0, PAD_Z + 9.0), (0.0, 5.0, PAD_Z - 7.0), 26.0), cam((0.0, 88.0, PAD_Z + 8.4), (0.0, 5.0, PAD_Z - 7.0), 26.0),
     {"close": True, "reveal": True, "trench_light": True, "exposure": 0.6}, (5,)),
    ("E2-steam", (5, "flashing"), 2.0, cam((60.0, 150.0, 0.0), (0.0, 70.0, 5.0), 30.0), cam((57.0, 145.0, 0.5), (0.0, 70.0, 8.0), 30.0), {}, (5,)),
    ("F1-clouds", 6, 5.5, cam((460.0, -560.0, 50.0), (0.0, 40.0, 50.0), 75.0), cam((450.0, -548.0, 52.0), (0.0, 40.0, 58.0), 75.0), {}, (6,)),
    ("G1-climbs", 7, 8.0, cam((170.0, -220.0, 15.0), (0.0, 0.0, 150.0), 40.0), cam((166.0, -215.0, 15.0), (0.0, 0.0, 240.0), 40.0), {}, (7,)),
    ("H1-far", 8, 12.0, cam((VX - 3.2, VY - 4.6, G + 1.9), (0.0, 0.0, 330.0), 70.0), cam((VX - 3.05, VY - 4.4, G + 1.9), (0.0, 0.0, 400.0), 70.0),
     {"bumper": True}, (8,)),
    ("H2-fine", (8, "still"), 14.5, cam((VX + 2.4, VY + 2.0, G + 1.5), (VX, VY, G + 1.0), 50.0, 2.8), cam((VX + 2.25, VY + 1.85, G + 1.48), (VX, VY, G + 1.0), 50.0, 2.8),
     {"bumper": True}, (8,)),
]
REVEAL = "E1-trench"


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
    segs = [{"label": s["label"], "t0": s["t0"], "t1": s["t1"], "sim0": None, "film": False, "lines": s["lines"]} for s in op.segments()]
    t = [_start(r[1]) for r in SHOTS] + [total_seconds()]
    for i, (label, _, sim0, ca, cb, flags, lines) in enumerate(SHOTS):
        segs.append({"label": label, "t0": t[i], "t1": t[i + 1], "sim0": sim0, "cam_a": ca, "cam_b": cb, "flags": flags, "lines": lines,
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
         "fstop": a.get("fstop", 0.0)}
    sim = op.sim_t(t) if seg["sim0"] is None else seg["sim0"] + (t - seg["t0"])
    st = {"frame": f, "film_t": t, "segment": seg["label"], "t": sim, "cam": c, "u": u, "shot_t": t - seg["t0"], "film": True,
          "reveal": seg["reveal"]}
    st.update(seg["flags"])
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
