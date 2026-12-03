"""EP.43 film timeline after the frozen opening (pure data). Frames 0-127 are the opening (reentry_timeline.py, rendered by
render_reentry_3d.py, unchanged: EP.42's teaser shows them); every frame from 128 on is drawn by render_reentry_film.py from Long-form
2's photoreal sets (benchmarks/lf02_moon/sets_*.py: the same Orion, Earth, Avcoat cutaway, cabin, parachutes and ocean), framed
here for 9:16. Every shot shows what its line says; the cuts fall on the frozen narration's words
(examples/episodes/ep43-audio: line starts from audio-validation.json, words from the capture, placed as the narration build placed
them).

Lines:
1. What happens when a spacecraft hits the air at twenty-five thousand miles an hour?   (the frozen opening)
2. The air can't get out of the way, | so it piles up into a shock wave.
3. Squeezed that hard, it gets so hot it | glows: plasma.
4. The shield's face hits five thousand degrees, | half as hot as the Sun's surface.
5. It's built to burn, charring away | layer by layer and taking the heat with it.   (the reveal: the shield cut open)
6. Behind it, the cabin stays at room temperature.
7. Then eleven parachutes bring it | down into the Pacific.
8. And in the commander's seat, a dummy. | Not me. I'm fine."""
from __future__ import annotations

import json
from pathlib import Path

from benchmarks.reentry_shield import reentry_timeline as op

FPS = 24
AUDIO_DIR = Path(__file__).resolve().parents[2] / "examples/episodes/ep43-audio"
OPENING_FRAMES = op.FROZEN_FRAMES
LEAD_S = 0.06                      # the narration build keeps 0.06 s before each line's first word (curious_mechanics_audio, trim)


def cam(loc, target, lens, fstop=0.0, roll=0.0):
    return {"loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop, "roll": roll}


# set, kind (the set's own CAMS entry this shot defines), the shot's cameras (in the set's own frame), extra (the set's options)
SHOTS = [
    ("B1-pileup", OPENING_FRAMES / FPS, "entry", "v_pileup", ("world", cam((6.0, 11.5, -1.0), (0.0, 0.0, -0.8), 24.0),
                                                                cam((5.4, 10.5, -0.9), (0.0, 0.0, -0.8), 24.0), 1.0), (2,)),
    ("B2-shock", (2, "piles"), "entry", "v_standoff", ("local", cam((4.6, 0.35, -0.6), (0.0, 0.0, -0.6), 30.0, 4.0),
                                                     cam((4.2, 0.3, -0.6), (0.0, 0.0, -0.6), 30.0, 4.0), 1.0), (2,)),
    ("C1-squeeze", 3, "entry", "v_shock_side", ("world", cam((8.5, 1.0, 0.4), (0.0, 0.4, -0.6), 22.0),
                                                cam((7.6, 0.9, 0.3), (0.0, 0.4, -0.6), 22.0), (0.55, 0.8)), (3,)),
    ("C2-plasma", (3, "glows"), "entry", "v_plasma", ("world", cam((4.6, 2.0, -0.2), (0.0, 0.2, -0.6), 24.0, 5.6),
                                                     cam((4.1, 1.8, -0.25), (0.0, 0.2, -0.6), 24.0, 5.6), (0.8, 1.0)), (3,)),
    ("D1-face", 4, "entry", "v_face", ("local", cam((2.0, 1.3, -6.8), (0.0, 0.0, -0.3), 24.0, 5.6),
                                       cam((1.8, 1.15, -6.0), (0.0, 0.0, -0.3), 24.0, 5.6), 1.0), (4,)),
    ("D2-sun", (4, "half"), "entry", "v_sun", ("world", cam((-32.63, -10.88, -20.72), (-1.15, -0.38, 1.62), 200.0),     # long lens: the Sun 6.5 deg above it
                                               cam((-31.33, -10.44, -19.9), (-1.1, -0.37, 1.54), 200.0), 1.0), (4,)),
    ("E1-burn", 5, "cut", "v_avcoat", (cam((0.03, -0.2, 0.2), (0.0, 0.02, -0.01), 28.0, 4.0), cam((0.025, -0.185, 0.185), (0.0, 0.02, -0.01), 28.0, 4.0),
                                       {"mode": "burn"}), (5,)),
    ("E2-layers", (5, "layer"), "cut", "v_layers", (cam((0.0, -0.22, 0.01), (0.0, 0.0, -0.022), 30.0, 5.6), cam((0.0, -0.2, 0.01), (0.0, 0.0, -0.022), 30.0, 5.6),
                                                    {"mode": "burn"}), (5,)),
    ("F1-cabin", 6, "cabin", "v_calm", (cam((0.75, 1.0, 1.55), (-0.5, 0.25, 0.95), 16.0), cam((0.66, 0.92, 1.5), (-0.5, 0.25, 0.95), 16.0),
                                        {"manikin": False, "out": "plasma", "shake": 0.003}), (6,)),
    ("G1-chutes", 7, "chutes", "v_mains", (cam((14.0, -22.0, 8.0), (0.0, 0.0, 22.0), 30.0), cam((13.2, -20.8, 8.0), (0.0, 0.0, 22.0), 30.0),
                                           {"seq": "mains", "fall": 8.0}), (7,)),
    ("G2-splash", (7, "down"), "ocean", "v_splash", (cam((12.0, -22.0, 2.5), (0.0, 0.0, 3.0), 26.0), cam((11.5, -21.0, 2.4), (0.0, 0.0, 3.0), 26.0),
                                                    {"phase": "splash"}), (7,)),
    ("H1-manikin", 8, "cabin", "v_manikin", (cam((0.8, 1.05, 1.6), (-0.5, 0.3, 1.0), 18.0), cam((0.72, 0.97, 1.56), (-0.5, 0.3, 1.0), 18.0),
                                             {"manikin": True, "out": "space"}), (8,)),
    ("H2-bumper", (8, "not"), "ocean", "v_bumper", (cam((4.6, -10.2, 1.5), (1.6, -6.5, 1.1), 35.0), cam((4.4, -9.9, 1.48), (1.6, -6.5, 1.1), 35.0),
                                                   {"phase": "float", "boats": True, "bumper": True}), (8,)),
]
REVEAL = "E1-burn"                     # the signature reveal: the shield cut open, glowing (the channel's sting)


def _audio() -> dict:
    return json.loads((AUDIO_DIR / "audio-validation.json").read_text())


def _capture() -> dict:
    return json.loads((AUDIO_DIR / "capture/capture.json").read_text())


def line_starts() -> list[float]:
    return [b["start"] for b in _audio()["beats"]]


def total_seconds() -> float:
    return _audio()["seconds"]


def word_at(line: int, word: str, k: int = 1) -> float:
    """Film time of the k-th time `word` starts in that line, as the narration build placed it."""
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
    """The whole film: the opening's three rows (to the frozen frames' end), then the shots."""
    segs = []
    opening = op.segments(opening_only=True)
    for s in opening:
        segs.append({"label": s["label"], "t0": s["t0"], "t1": s["t1"], "set": "opening", "kind": None, "lines": s["lines"]})
    t = [_start(r[1]) for r in SHOTS] + [total_seconds()]
    for i, (label, _, set_name, kind, cams, lines) in enumerate(SHOTS):
        segs.append({"label": label, "t0": t[i], "t1": t[i + 1], "set": set_name, "kind": kind, "cams": cams, "lines": lines,
                     "reveal": label == REVEAL})
    return segs


def frame_count() -> int:
    return int(round(total_seconds() * FPS))


def frame_state(f: int, segs: list[dict] | None = None) -> dict:
    segs = segs or segments()
    t = f / FPS
    seg = next((s for s in segs if s["t0"] <= t < s["t1"]), segs[-1])
    u = min(1.0, max(0.0, (t - seg["t0"]) / max(1e-6, seg["t1"] - seg["t0"])))
    return {"frame": f, "film_t": t, "segment": seg["label"], "set": seg["set"], "kind": seg["kind"], "u": u, "shot_t": t - seg["t0"],
            "shot_len": seg["t1"] - seg["t0"], "params": {}, "reveal": seg.get("reveal", False)}


def pace(segs: list[dict]) -> dict:
    from benchmarks.hook_gate import opening_rule
    a = _audio()
    words = sum(len(b["narration_en"].split()) for b in a["beats"])
    secs = total_seconds()
    wpm = 60 * words / secs
    cuts = 60 * len(segs) / secs
    problems = opening_rule(op.segments(opening_only=True), op.line1_seconds() + op.GAP_S)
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
    print(json.dumps({"frames": frame_count(), "pace": pace(s), "alignment": scene_alignment(s)["status"],
                      "shots": [(x["label"], round(x["t0"], 2), round(x["t1"], 2)) for x in s]}, indent=1))
