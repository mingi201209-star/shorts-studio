"""EP.52 timeline (pure data): the 1997 moose test, told as the reference channel tells a real case (the owner's pick, 2026-12-05):
what happened, why, and the fix. Andrew's narrator voice, the captions big and bold a little below the middle of the frame, two
number cards ("1997", "37 MPH"), and the forces drawn as glowing lines over the picture: the car's centre of mass (an orange dot) and
where the turn's push and the weight together meet the road (a glowing line from the dot to the road; red once it lands past the
outside wheels). Every frame is drawn by render_elk_film.py; the cuts fall on the frozen narration's words (examples/episodes/ep52-audio).

Lines:
1. In 1997, a new Mercedes | tipped over in a moose test.   (frame 0: the silver car on two wheels, low and close; then wide, behind
   the moose and the cones: it goes over onto its side)
2. The test is simple: swerve around a moose, then | swerve straight back, | at under 40 miles an hour.   (from above: the cones, the
   moose, the car swerving round it; behind the car as it swerves back; beside it at speed)
3. But the little A-Class was tall and narrow, so | its weight sat high above the wheels.   (from behind: the tall narrow car; then
   see-through, the centre of mass high above the wheels)
4. Swerving back, all that weight swung | outward, past the outside wheels, and | the inside wheels lifted off the road.   (behind it,
   see-through: the push line swinging out; then landing past the outside wheels, red; low at the front: the inside wheels in the air)
5. Mercedes recalled every | car, lowered it, | and added a computer that brakes one wheel at a time.   (a row of the cars; one from
   the side, its body coming down; see-through and blue: the computer, its lines to the four brakes, each glowing in turn)
6. The instant the car starts swinging too hard, it | brakes the outside front wheel and | pulls the car straight.   (the blue car
   swerving back, see-through, the push line inside its wheels; close at the outside front wheel, its brake glowing; from the front,
   all four wheels down)
7. That's stability control, and now every | new car in America and Europe has to have it.   (the reveal: from above, the blue car
   round the moose and on down the road; low ahead, it drives on toward us)

Each shot: the car ("1997": silver, as tested; "fixed": blue, lowered, with the computer), the model's time at its start and how fast
it runs, and the camera: "follow" (place and aim given from the car, in the car's heading at t_ref: right, forward, up; it keeps pace
with the car), "anchor" (the same, fixed where the car is at t_ref) or "world" (fixed). Overlays: "cg" (the dot and the push line),
"dims" (the car's height and its track), "arrow" (the outward push); "ghost": the body see-through; "esp": the computer and its lines
shown; "row": the recall row; "lower": the body coming down over the shot."""
from __future__ import annotations

import json
import math
from pathlib import Path

from benchmarks.elk_test import elk_motion as m

FPS = 24
AUDIO_DIR = Path(__file__).resolve().parents[2] / "examples/episodes/ep52-audio"
LEAD_S = 0.06
XM = -3.3                                 # the right lane's middle on the rural road (rollover/rural.py; the field at +x)
SHAPE = {"1997": 1.25, "fixed": 1.20}     # the body's height scale on the CC0 sedan: tall; and 5 cm lower after the fix
CARDS = [("1997", 0.0, (1, "mercedes")), ("37 MPH", (2, "at"), (3,))]


def cam(mode, loc, target, lens, t_ref=0.0):
    return {"mode": mode, "loc": tuple(loc), "target": tuple(target), "lens": lens, "t_ref": t_ref}


SHOTS = [
    ("A1-two-wheels", 0.0, cam("follow", (3.3, 2.2, 0.5), (0.0, 0.1, 0.8), 30.0, 3.8),
     cam("follow", (3.0, 1.7, 0.45), (0.0, 0.1, 0.8), 30.0, 3.8), {"car": "1997", "sim0": 3.72, "rate": 0.1}, (1,)),
    ("A2-over", (1, "mercedes"), cam("world", (XM + 10.0, 30.0, 1.7), (XM + 4.0, 20.0, 0.6), 55.0),
     cam("world", (XM + 10.0, 29.6, 1.6), (XM + 5.2, 21.0, 0.5), 55.0), {"car": "1997", "sim0": 3.9, "rate": 0.45}, (1,)),
    ("B1-course", 2, cam("world", (XM - 1.8, -24.0, 13.0), (XM - 1.8, -6.0, 0.0), 26.0),
     cam("world", (XM - 1.8, -21.0, 12.5), (XM - 1.8, -3.0, 0.0), 26.0), {"car": "1997", "sim0": 0.9, "rate": 0.62}, (2,)),
    ("B2-back", (2, "swerve", 2), cam("follow", (-1.0, -7.5, 2.2), (0.0, 2.0, 0.7), 30.0, 2.6),
     cam("follow", (-0.8, -7.0, 2.0), (0.0, 2.0, 0.7), 30.0, 2.6), {"car": "1997", "sim0": 2.5, "rate": 0.2}, (2,)),
    ("B3-speed", (2, "at"), cam("follow", (3.6, 1.2, 0.7), (0.0, 0.6, 0.6), 28.0, 0.5),
     cam("follow", (3.4, 0.4, 0.7), (0.0, 0.4, 0.6), 28.0, 0.5), {"car": "1997", "sim0": 0.2, "rate": 1.0}, (2,)),
    ("C1-tall", 3, cam("anchor", (0.0, -5.2, 0.95), (0.0, 0.0, 0.85), 35.0, 0.0),
     cam("anchor", (0.0, -4.7, 0.9), (0.0, 0.0, 0.85), 35.0, 0.0), {"car": "1997", "sim0": 0.0, "rate": 0.0, "overlay": "dims"}, (3,)),
    ("C2-cg", (3, "its"), cam("anchor", (0.6, -4.8, 0.95), (0.0, 0.0, 0.8), 35.0, 0.0),
     cam("anchor", (0.4, -4.4, 0.9), (0.0, 0.0, 0.8), 35.0, 0.0), {"car": "1997", "sim0": 0.0, "rate": 0.0, "ghost": 0.85, "overlay": "cg"},
     (3,)),
    ("D1-swing", 4, cam("follow", (0.0, -6.2, 1.35), (0.0, 0.5, 0.75), 30.0, 2.4),
     cam("follow", (0.0, -5.8, 1.3), (0.0, 0.5, 0.75), 30.0, 2.4),
     {"car": "1997", "sim0": 2.2, "rate": 0.2, "ghost": 0.8, "overlay": "arrow"}, (4,)),
    ("D2-past", (4, "outward"), cam("follow", (0.3, -5.2, 1.0), (0.0, 0.3, 0.7), 32.0, 3.0),
     cam("follow", (0.3, -4.9, 0.95), (0.0, 0.3, 0.7), 32.0, 3.0), {"car": "1997", "sim0": 2.58, "rate": 0.4, "ghost": 0.8, "overlay": "cg"},
     (4,)),
    ("D3-lift", (4, "the", 2), cam("follow", (3.6, 3.0, 0.35), (0.0, 0.0, 0.6), 24.0, 3.9),
     cam("follow", (3.3, 2.4, 0.3), (0.0, 0.0, 0.55), 24.0, 3.9), {"car": "1997", "sim0": 3.54, "rate": 0.45}, (4,)),
    ("E1-recall", 5, cam("world", (XM + 0.6, 128.6, 1.6), (XM - 1.2, 120.0, 0.7), 38.0),
     cam("world", (XM + 0.4, 127.8, 1.55), (XM - 1.2, 120.0, 0.7), 38.0), {"car": "1997", "sim0": 0.0, "rate": 0.0, "row": True}, (5,)),
    ("E2-lowered", (5, "car"), cam("anchor", (5.0, 0.3, 0.75), (0.0, 0.1, 0.65), 32.0, 0.0),
     cam("anchor", (4.8, 0.3, 0.72), (0.0, 0.1, 0.65), 32.0, 0.0),
     {"car": "1997", "sim0": 0.0, "rate": 0.0, "lower": True, "overlay": "cg", "ghost": 0.45}, (5,)),
    ("E3-computer", (5, "and"), cam("anchor", (-3.3, 3.9, 3.0), (0.0, 0.2, 0.45), 30.0, 0.0),
     cam("anchor", (-3.7, 3.0, 2.9), (0.0, 0.2, 0.45), 30.0, 0.0), {"car": "fixed", "sim0": 0.0, "rate": 0.0, "ghost": 0.8, "esp": True},
     (5,)),
    ("F1-swing", 6, cam("follow", (0.0, -6.2, 1.35), (0.0, 0.5, 0.75), 30.0, 2.5),
     cam("follow", (0.0, -5.8, 1.3), (0.0, 0.5, 0.75), 30.0, 2.5),
     {"car": "fixed", "sim0": 2.3, "rate": 0.25, "ghost": 0.8, "overlay": "cg"}, (6,)),
    ("F2-brake", (6, "brakes"), cam("follow", (-2.3, 2.7, 0.5), (-0.7, 0.95, 0.33), 35.0, 2.8),
     cam("follow", (-2.1, 2.4, 0.48), (-0.7, 0.95, 0.33), 35.0, 2.8), {"car": "fixed", "sim0": 2.6, "rate": 0.25}, (6,)),
    ("F3-straight", (6, "pulls"), cam("follow", (0.8, 7.5, 0.6), (0.0, 0.0, 0.6), 30.0, 3.5),
     cam("follow", (0.7, 7.0, 0.6), (0.0, 0.0, 0.6), 30.0, 3.5), {"car": "fixed", "sim0": 3.2, "rate": 0.5}, (6,)),
    ("G1-reveal", 7, cam("world", (XM - 1.2, -11.0, 5.0), (XM - 1.6, 2.0, 0.3), 28.0),
     cam("world", (XM - 0.6, -7.0, 4.6), (XM - 0.6, 10.0, 0.3), 28.0), {"car": "fixed", "sim0": 1.6, "rate": 1.25}, (7,)),
    ("G2-every", (7, "new"), cam("world", (XM + 2.4, 57.0, 1.1), (XM, 38.0, 0.7), 34.0),
     cam("world", (XM + 2.4, 57.0, 1.1), (XM + 0.4, 46.0, 0.75), 34.0), {"car": "fixed", "sim0": 4.0, "rate": 1.0}, (7,)),
]
REVEAL = "G1-reveal"


def _audio() -> dict:
    return json.loads((AUDIO_DIR / "audio-validation.json").read_text())


def _capture() -> dict:
    return json.loads((AUDIO_DIR / "capture/capture.json").read_text())


def line_starts() -> list[float]:
    return [b["start"] for b in _audio()["beats"]]


def total_seconds() -> float:
    return _audio()["seconds"]


def word_at(line: int, word: str, k: int = 1) -> float:
    """The start of the k-th time a word is spoken in a line (the service's own timing; "In 1997" and "40 miles" are one timed unit
    each, matched by their first word)."""
    b = _audio()["beats"][line - 1]
    words = _capture()["beats"][line - 1]["words"]
    lead = words[0]["start"] - LEAD_S
    hits = [b["start"] + w["start"] - lead for w in words if w["text"].split()[0].strip(".,!?:").lower() == word]
    return hits[k - 1]


def at(st) -> float:
    if isinstance(st, float):
        return st
    if isinstance(st, int):
        return line_starts()[st - 1] - 0.06                 # the cut just ahead of the line's first word
    if len(st) == 1:
        return line_starts()[st[0] - 1] - 0.06
    return word_at(*st) - 0.04


def segments() -> list[dict]:
    t = [at(r[1]) for r in SHOTS] + [total_seconds()]
    return [{"label": label, "t0": t[i], "t1": t[i + 1], "cam_a": ca, "cam_b": cb, "scene": scene, "lines": lines,
             "reveal": label == REVEAL}
            for i, (label, _, ca, cb, scene, lines) in enumerate(SHOTS)]


def frame_count() -> int:
    return int(round(total_seconds() * FPS))


def cards() -> list[dict]:
    return [{"text": txt, "t0": at(a), "t1": at(b)} for txt, a, b in CARDS]


def _ease(u: float) -> float:
    return u * u * (3.0 - 2.0 * u)


def car_place(car: str, t: float) -> dict:
    s = m.state(car, max(0.0, min(m.T_END, t)))
    return {"x": XM + s["x"], "y": s["y"], "psi": s["psi"]}


def resolve_cam(c: dict, car: str, t: float) -> dict:
    """World place and aim of a camera spec at model time t."""
    if c["mode"] == "world":
        return {"loc": c["loc"], "target": c["target"], "lens": c["lens"]}
    ref = car_place(car, c["t_ref"])
    pos = ref if c["mode"] == "anchor" else car_place(car, t)
    ps = ref["psi"]
    rx, ry = math.cos(ps), math.sin(ps)                   # the car's right, in the world
    fx, fy = -math.sin(ps), math.cos(ps)                  # its forward

    def w(p):
        return (pos["x"] + p[0] * rx + p[1] * fx, pos["y"] + p[0] * ry + p[1] * fy, p[2])
    return {"loc": w(c["loc"]), "target": w(c["target"]), "lens": c["lens"]}


def frame_state(f: int, segs: list[dict] | None = None) -> dict:
    segs = segs or segments()
    ft = f / FPS
    seg = next((s for s in segs if s["t0"] <= ft < s["t1"]), segs[-1])
    u = min(1.0, max(0.0, (ft - seg["t0"]) / (seg["t1"] - seg["t0"])))
    sc = seg["scene"]
    shot_t = ft - seg["t0"]
    t = min(m.T_END - 0.01, sc["sim0"] + sc["rate"] * shot_t)
    a, b = resolve_cam(seg["cam_a"], sc["car"], t), resolve_cam(seg["cam_b"], sc["car"], t)
    ue = _ease(u)
    c = {"loc": tuple(x + (y - x) * ue for x, y in zip(a["loc"], b["loc"])),
         "target": tuple(x + (y - x) * ue for x, y in zip(a["target"], b["target"])), "lens": a["lens"] + (b["lens"] - a["lens"]) * ue,
         "fstop": 0.0, "roll": 0.0}
    shape = SHAPE[sc["car"]]
    if sc.get("lower"):
        shape = SHAPE["1997"] + (SHAPE["fixed"] - SHAPE["1997"]) * _ease(min(1.0, max(0.0, (u - 0.15) / 0.6)))
    card = next((k["text"] for k in cards() if k["t0"] <= ft < k["t1"]), None)
    return {"frame": f, "film_t": ft, "segment": seg["label"], "t": t, "cam": c, "u": round(u, 5), "shot_t": shot_t,
            "reveal": seg["reveal"], "car": sc["car"], "ghost": float(sc.get("ghost", 0.0)), "overlay": sc.get("overlay"),
            "esp": bool(sc.get("esp")), "row": bool(sc.get("row")), "shape": shape, "card": card}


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
    if secs > 45.0:
        problems.append(f"narration {secs:.2f} s long (the real-case format: at most 45 s)")
    short = [s["label"] for s in segs if s["t1"] - s["t0"] < 0.9]
    if short:
        problems.append(f"shots under 0.9 s: {short}")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "cuts_per_min": round(cuts, 1), "wpm": round(wpm),
            "seconds": secs}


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
    print(json.dumps({"frames": frame_count(), "pace": pace(s), "alignment": scene_alignment(s), "cards": cards(),
                      "shots": [(x["label"], round(x["t0"], 2), round(x["t1"], 2), round(x["t1"] - x["t0"], 2),
                                 round(x["scene"]["sim0"], 2), round(x["scene"]["sim0"] + x["scene"]["rate"] * (x["t1"] - x["t0"]), 2))
                                for x in s]}, indent=1))
